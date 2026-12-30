// The pipeline board (/opportunities; 003 US2, US9-4..US9-7, FR-020..FR-026, FR-038;
// research.md §13, §14, §16).
// - GET /api/opportunities/board?view=all|mine: six columns in stage order, each with its stage,
//   probability, "N Opportunities", total and (Won, Lost) "Closed in the last 30 days"; the
//   counts and totals are calculated from exactly the shown cards (011, filterBoard).
// - "All" / "My Opportunities" (aria-pressed; "All" when the board opens, except after Back, Forward or a
//   refresh, see 011 below), "New Opportunity" (only when the user may create one, 005 FR-026) and a link to the list.
// - Rights (005 FR-026): only a card with allowed.edit has "Move to…" and can be dragged. The board
//   does not load again after a 403, so the button goes away with the next load. The server decides.
// - Cards: name (link), Account or "Account not available", amount or "—", expected close date,
//   "Overdue", owner, and "Move to…" (MoveToMenu; the list opens inside the card and only one
//   list is open at a time; its stages come from the board answer).
// - EVERY move goes through requestMove(card, targetStage), from "Move to…" and from a drop:
//   open -> open: POST …/move; open -> Won: window.confirm, then POST …/won; open -> Lost: the
//   shared LostDialog; closed -> open: the shared ReopenDialog with that stage chosen;
//   Won <-> Lost: "Reopen this Opportunity before marking it as …" at once, no request.
// - Drag and drop with a mouse (T070, research.md §13 (c)–(f)), the browser's own events:
//   a card can be dragged only when it may be moved, no move runs, no view loads and the screen is
//   not a phone.
//   dragstart keeps the card's id in dragRef (and calls setData, some browsers start no drag
//   without it). One dragover listener for the page finds the column under the pointer: only
//   while dragRef is set (so files, text and links from elsewhere are ignored) and not for the
//   card's own column does it accept the drop (preventDefault) and mark that column; working
//   from the element under the pointer, the mark does not flicker over the cards. dragend
//   always clears the mark and dragRef (also after Escape or a drop outside the board). The
//   drop finds the card by its id on the board now shown and calls requestMove just after the
//   drop event has ended (a question or dialog opened during a drop can leave the browser's
//   drag unfinished); nothing happens if the page was left meanwhile, or if the card now shown
//   may not be moved any more. No move rule is copied.
// - The message area stays visible while the page scrolls (sticky, research.md §13 (a)). The
//   board's focusable elements keep a top scroll margin of its height (--board-message-space),
//   and the board's own focus moves scroll the element into view with it, so the message never
//   covers the element that gets the focus.
// - No optimistic move. One move at a time: from the start of a request until its answer, and
//   until the end of the reload if there is one, every "Move to…" and the view buttons are
//   disabled; only the moving card shows "Moving…". After a success the board is loaded again.
//   After a refusal it is loaded again only for the error codes in RELOAD_CODES, and for
//   amount_required_for_won only when the card showed an amount (decided by error code, never
//   by message text). 403, 422, 409 try_again and a lost connection only show the message (in an
//   open Lost or Reopen question try_again is shown there, and the question stays open).
// - Loading: each load gets a number and an answer older than the newest request is ignored.
//   The old board stays visible while a reload runs; if it fails, the old board stays and the
//   message is added. Only the first load shows "Loading…" (or, if it fails, the message
//   without a board). A reload always asks for the view chosen at that moment (viewRef).
//   While a view change loads, "Move to…" is disabled but the view buttons still work; if it
//   fails, the old board stays, the message is shown and the pressed button goes back to the
//   view of the board shown.
// - One message area at the top (role="alert"): kept through a reload, cleared when the next
//   move or view change starts, or another page opens (not by choosing a stage on a phone).
// - Focus (research.md §13 (f)): after any reload the card is found again BY ITS ID on the
//   board now shown: its "Move to…" button; a card without that button (005: no right any more):
//   the heading of its column; a card that is gone: the heading of the target column (after a
//   reopen, the stage in the saved answer). Set only after the buttons are enabled again. On
//   a phone after a reload: the heading of the shown stage. After a cancel or a refusal
//   without reload: the card's "Move to…". A dialog's returnFocus is that button too.
// - Phone (useIsPhone): one column at a time, chosen with stage buttons with counts, starting
//   with New and kept through every reload.
// - 011 (specs/011-opportunity-filters/research.md §6): the filters and "Sort by", all in the browser.
//   The state keeps the FULL board, as the server sent it; filterBoard makes the SHOWN one.
//   - Full: boardRef, findCard at a drop, the closed stages in requestMove, the stages of "Move to…",
//     the view after a failed change, the choices for owner and Account.
//   - Shown: the cards, the counts and totals, the counts of the stage buttons, "No Opportunities", and
//     the open "Move to…" list, which closes when its card is not shown any more.
//   - "No Opportunities match the filters." only when the full board has cards. No stage filter here.
//   - The controls are disabled while a move runs, as the view buttons are. They stay in the page, so
//     nothing that is typed is lost. While a view loads they work.
//   - A typed amount that is not applied yet (§4): OpportunityFilters.jsx stops the drag of a card that
//     does not match it; otherwise it applies just after this page has handled the drop, or at dragend,
//     and before requestMove starts. So no card moves in the page during a drag.
//   - After a SAVED move with a good reload: when the fresh board has the card but the filters hide it, one
//     neutral notice in the message area says so (§7). Never after a refusal, and never when the card is
//     not in the answer (that would hint at a hidden record). The newest filters decide (filtersRef),
//     because an amount can apply between the drop and the move. The notice belongs to the filters it was
//     made with, so any change of them removes it; the next move and another view do too.
//   - One role="status" in the message area, there from the first board on: the notice and, visually
//     hidden, the number of all columns or the message for no match, so both are read together, once.
//   - Every mousedown ends a drag too: the browser sends none during a drag, so none is running.
//   - After Back, Forward and a refresh (011 §3, D10): the board opens with the view, filters, order and open or
//     closed "Filters" it was left with; the first request already asks for that view. The first good answer puts a kept
//     owner or Account that is not on the board back to "All" (D11), and always a kept stage: there is no stage filter
//     here, so it would hide cards invisibly. The stage on a phone starts with New.
//   - OpportunityBoardPage is only the outer part: a jump to another entry of the board mounts OpportunityBoard again,
//     so a request, a move or an open question of the old one is ignored as when the page is left (`mounted`).
// - 015: only the shown words are translated. phoneStage, dropStage, every data- attribute, the ids of
//   the headings, the comparisons and the requests keep the English stage.

import { useEffect, useLayoutEffect, useMemo, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api.js'
import { useAuth } from '../auth.jsx'
import { NewIcon } from '../components/Icons.jsx'
import LostDialog from '../components/LostDialog.jsx'
import MoveToMenu from '../components/MoveToMenu.jsx'
import OpportunityCount from '../components/OpportunityCount.jsx'
import OpportunityFilters, {
  ClearFiltersButton,
  useOpening,
  useOpportunityFilters,
} from '../components/OpportunityFilters.jsx'
import ReopenDialog from '../components/ReopenDialog.jsx'
import { useLanguage } from '../i18n/language.jsx'
import { mark } from '../i18n/translate.js'
import { formatYen } from '../money.js'
import { filterBoard, movedCardIsHidden } from '../opportunityFilters.js'
import { useIsPhone } from '../screen.js'

const VIEWS = [
  { value: 'all', label: mark('All') },
  { value: 'mine', label: mark('My Opportunities') },
]

// Refusals after which the board is loaded again: someone else deleted, closed or reopened the
// Opportunity since the board was shown (FR-024, research.md §13).
const RELOAD_CODES = new Set([
  'not_found',
  'already_closed',
  'already_won',
  'already_lost',
  'already_open',
  'reopen_before_won',
  'reopen_before_lost',
])

function shouldReload(card, error) {
  if (RELOAD_CODES.has(error.code)) return true
  // The card showed an amount, so someone else emptied it: show the current state.
  return error.code === 'amount_required_for_won' && card.amount !== null
}

// The data type a dragged card carries. Our own type, so a card dropped into another program
// or a text field gives it no text.
const DRAG_TYPE = 'application/x-tecnos-opportunity'

function findCard(board, cardId) {
  for (const column of board?.columns ?? []) {
    const card = column.cards.find((c) => c.id === cardId)
    if (card) return card
  }
  return null
}

// Sets the focus without the browser's own scrolling, then scrolls the element into view with
// its scroll-margin-top, so the sticky message area does not cover it (research.md §13 (a)).
function focusWithRoom(element) {
  element.focus({ preventScroll: true })
  element.scrollIntoView({ block: 'nearest', inline: 'nearest' })
}

export default function OpportunityBoardPage() {
  const opening = useOpening('board')
  return <OpportunityBoard key={opening.number} opening={opening} />
}

function OpportunityBoard({ opening }) {
  const { user } = useAuth()
  const { t, tm, tw, formatDate } = useLanguage()
  const isPhone = useIsPhone()
  const [board, setBoard] = useState(null) // the full board, as the server sent it
  const [firstLoadError, setFirstLoadError] = useState(null)
  const [view, setView] = useState(opening.values.view) // the pressed view button
  const [loadingView, setLoadingView] = useState(false)
  const [movingId, setMovingId] = useState(null) // the card whose move (and reload) runs
  const [messages, setMessages] = useState([]) // the top message area
  const [notice, setNotice] = useState(null) // { stage, filters }: the moved card that these filters hide
  const [openMenuId, setOpenMenuId] = useState(null) // the one card whose list is open
  const [dialog, setDialog] = useState(null) // { kind: 'lost' | 'reopen', card, target, returnFocus }
  const [phoneStage, setPhoneStage] = useState('New')
  const [pendingFocus, setPendingFocus] = useState(null) // { cardId, target?, reloaded? }
  const [dropStage, setDropStage] = useState(null) // the column marked as the drop target

  const viewRef = useRef(view) // the chosen view, read when a load starts
  const boardRef = useRef(null) // the board shown, for answers that arrive later
  const loadNumber = useRef(0)
  const mounted = useRef(true)
  const pageRef = useRef(null)
  const messageAreaRef = useRef(null)
  const dragRef = useRef(null) // { id, stage } of OUR card being dragged, else null
  const dropTimer = useRef(null) // the requestMove that starts just after a drop

  const controls = useOpportunityFilters(opening, { view })
  const { filters, sort } = controls
  const filtersRef = useRef(filters) // the newest filters, for a move that started earlier
  useLayoutEffect(() => {
    filtersRef.current = filters
  }, [filters])
  const shownBoard = useMemo(
    () => board && filterBoard(board, filters, sort),
    [board, filters, sort],
  )
  const loadedCards = useMemo(() => board?.columns.flatMap((c) => c.cards) ?? [], [board])

  function showBoard(fresh) {
    boardRef.current = fresh
    setBoard(fresh)
  }

  // One load of the board, in the view chosen NOW. `stale`: a newer load was started since
  // (or the page is gone), so the answer must be ignored.
  async function fetchBoard() {
    const number = ++loadNumber.current
    const isStale = () => number !== loadNumber.current || !mounted.current
    try {
      const fresh = await api.get(`/opportunities/board?view=${viewRef.current}`)
      return { stale: isStale(), fresh }
    } catch (error) {
      return { stale: isStale(), error }
    }
  }

  useEffect(() => {
    mounted.current = true
    fetchBoard().then(({ stale, fresh, error }) => {
      if (stale) return
      if (error) {
        setFirstLoadError(error.message)
        return
      }
      showBoard(fresh)
      controls.checkFirstAnswer(fresh.columns.flatMap((c) => c.cards), []) // [] = no stage filter
    })
    return () => {
      mounted.current = false
      clearTimeout(dropTimer.current)
    }
    // Runs once: the first load of the page.
  }, [])

  // The height of the sticky message area (0 when empty), kept in --board-message-space for
  // the scroll-margin-top of the board's focusable elements (research.md §13 (a)).
  function updateMessageSpace() {
    const page = pageRef.current
    const area = messageAreaRef.current
    if (page && area) page.style.setProperty('--board-message-space', `${area.offsetHeight}px`)
  }

  useEffect(() => {
    const observer = new ResizeObserver(updateMessageSpace)
    observer.observe(messageAreaRef.current)
    return () => observer.disconnect()
  }, [])

  // Drag and drop: one dragover listener for the page (research.md §13 (d), (e)). It accepts a
  // drop (preventDefault) and marks the column only while one of our cards is dragged and the
  // pointer is over another column than the card's own. The column is found from the element
  // under the pointer at every dragover, so passing over the cards inside it does not flicker.
  useEffect(() => {
    function handleDragOver(event) {
      const dragged = dragRef.current
      if (!dragged) return // not our card: files, text and links are ignored
      const column = event.target instanceof Element
        ? event.target.closest('[data-drop-stage]')
        : null
      const stage = column && pageRef.current?.contains(column) ? column.dataset.dropStage : null
      if (stage && stage !== dragged.stage) {
        event.preventDefault()
        event.dataTransfer.dropEffect = 'move'
        setDropStage(stage)
      } else {
        setDropStage(null)
      }
    }
    document.addEventListener('dragover', handleDragOver)
    return () => document.removeEventListener('dragover', handleDragOver)
  }, [])

  // A drag whose dragend never came (011 research.md §4): a mousedown proves that no drag is running.
  useEffect(() => {
    document.addEventListener('mousedown', endDrag, true)
    return () => document.removeEventListener('mousedown', endDrag, true)
  }, [])

  // Focus after a move, a refusal or a cancel, once nothing runs and the buttons are enabled.
  useEffect(() => {
    if (!pendingFocus || movingId !== null || loadingView) return
    setPendingFocus(null)
    const root = pageRef.current
    if (!root) return
    updateMessageSpace() // the message may have just appeared
    const heading = (stage) => root.querySelector(`[data-stage-heading="${CSS.escape(stage)}"]`)
    const focusHeading = (stage) => {
      const element = heading(stage)
      if (element) focusWithRoom(element)
      return element
    }
    const { cardId, target, reloaded } = pendingFocus
    if (isPhone && reloaded) {
      focusHeading(phoneStage)
      return
    }
    const button = root.querySelector(`[data-card-id="${cardId}"] .move-to__button`)
    if (button && !button.disabled) {
      focusWithRoom(button)
      return
    }
    // No button: the column the card is in, else the target column, else a column that is shown.
    const ownStage = root
      .querySelector(`[data-card-id="${cardId}"]`)
      ?.closest('[data-drop-stage]').dataset.dropStage
    if (ownStage && focusHeading(ownStage)) return
    if (target && focusHeading(target)) return
    focusHeading(phoneStage)
  }, [pendingFocus, movingId, loadingView, isPhone, phoneStage])

  // An open "Move to…" list closes when its card is not shown any more; otherwise it would be open
  // when the card comes back (011).
  useEffect(() => {
    if (openMenuId !== null && shownBoard && !findCard(shownBoard, openMenuId)) setOpenMenuId(null)
  }, [shownBoard, openMenuId])

  function moveButtonOf(cardId) {
    return pageRef.current?.querySelector(`[data-card-id="${cardId}"] .move-to__button`) ?? null
  }

  // ---- Views ------------------------------------------------------------------------------

  function chooseView(next) {
    if (movingId !== null || next === viewRef.current) return
    setMessages([])
    setNotice(null)
    setOpenMenuId(null)
    viewRef.current = next
    setView(next)
    setLoadingView(true)
    fetchBoard().then(({ stale, fresh, error }) => {
      if (stale) return // a newer view was chosen meanwhile
      setLoadingView(false)
      if (error) {
        // The board shown stays; the pressed button goes back to its view (FR-025).
        setMessages([error.message])
        viewRef.current = boardRef.current.view
        setView(boardRef.current.view)
      } else {
        showBoard(fresh)
      }
    })
  }

  // ---- Moves ------------------------------------------------------------------------------

  // The one entry point for every move: "Move to…" and a drop.
  function requestMove(card, targetStage) {
    if (movingId !== null || loadingView || !boardRef.current) return
    if (!card.allowed?.edit) return // a drop: the card on the board NOW shown (005 FR-026)
    if (targetStage === card.stage) return // its own column: nothing changes (US2-17)
    setMessages([])
    setNotice(null)
    setOpenMenuId(null)
    const closed = new Set(boardRef.current.columns.filter((c) => c.is_closed).map((c) => c.stage))
    const fromClosed = closed.has(card.stage)
    const toClosed = closed.has(targetStage)
    const base = `/opportunities/${card.id}`

    if (!fromClosed && !toClosed) {
      runMove(card, targetStage, () => api.post(`${base}/move`, { stage: targetStage }))
    } else if (!fromClosed && targetStage === 'Won') {
      if (window.confirm(t('Mark this Opportunity as Won?'))) {
        runMove(card, targetStage, () => api.post(`${base}/won`))
      } else {
        setPendingFocus({ cardId: card.id }) // Cancel: nothing changes
      }
    } else if (!fromClosed) {
      setDialog({ kind: 'lost', card, target: targetStage, returnFocus: moveButtonOf(card.id) })
    } else if (!toClosed) {
      setDialog({ kind: 'reopen', card, target: targetStage, returnFocus: moveButtonOf(card.id) })
    } else {
      // Won <-> Lost: refused at once, without a question or a request (US2-12).
      setMessages([
        targetStage === 'Won'
          ? mark('Reopen this Opportunity before marking it as Won.')
          : mark('Reopen this Opportunity before marking it as Lost.'),
      ])
      setPendingFocus({ cardId: card.id })
    }
  }

  async function runMove(card, target, request) {
    setMovingId(card.id)
    let saved
    try {
      saved = await request()
    } catch (error) {
      await handleRefusal(card, target, error)
      return
    }
    await reloadAfterMove(card.id, saved.stage, true)
  }

  // Load the board again after a move (`saved`, or refused). The old board stays visible
  // meanwhile; if the load fails it stays, and the message is added. Only a saved move can give
  // the notice that the filters hide the card.
  async function reloadAfterMove(cardId, target, saved) {
    const { stale, fresh, error } = await fetchBoard()
    if (!mounted.current) return
    if (!stale) {
      if (error) setMessages((current) => [...current, error.message])
      else showBoard(fresh)
      const newest = filtersRef.current
      if (saved && fresh && movedCardIsHidden(fresh, cardId, newest)) {
        setNotice({ stage: target, filters: newest })
      }
    }
    setMovingId(null)
    setPendingFocus({ cardId, target, reloaded: !error })
  }

  async function handleRefusal(card, target, error) {
    setMessages([error.message])
    if (shouldReload(card, error)) {
      await reloadAfterMove(card.id, target, false)
    } else {
      // The card stays where it was; counts and totals as before.
      setMovingId(null)
      setPendingFocus({ cardId: card.id })
    }
  }

  // The request of a Lost or Reopen dialog. The board is busy while it runs; when the dialog
  // stays open after a failure (422, try_again, lost connection, 500 or above) the board is free
  // again.
  function dialogRequest(action) {
    const card = dialog.card
    return async (body) => {
      setMovingId(card.id)
      try {
        return await api.post(`/opportunities/${card.id}/${action}`, body)
      } catch (error) {
        setMovingId(null)
        throw error
      }
    }
  }

  // The dialog closed: saved, refused (403, 404, 409 but not try_again) or cancelled.
  function handleDialogClose({ result, error }) {
    const { card, target } = dialog
    setDialog(null)
    if (result) {
      setMovingId(card.id)
      reloadAfterMove(card.id, result.stage, true) // after a reopen: the stage in the saved answer
    } else if (error) {
      setMovingId(card.id)
      handleRefusal(card, target, error)
    }
    // Cancelled: the dialog put the focus back on the card's "Move to…" button.
  }

  // ---- Drag and drop (mouse; research.md §13 (c)–(f)) ---------------------------------------

  function handleDragStart(event, card) {
    if (!canDragCard(card)) {
      event.preventDefault()
      return
    }
    dragRef.current = { id: card.id, stage: card.stage }
    event.dataTransfer.effectAllowed = 'move'
    event.dataTransfer.setData(DRAG_TYPE, String(card.id))
  }

  // At the end of every drag (after a drop, Escape, or a drop outside the board) and at every mousedown.
  function endDrag() {
    dragRef.current = null
    setDropStage(null)
  }

  function handleDrop(event, stage) {
    const dragged = dragRef.current
    if (!dragged) return
    event.preventDefault() // the browser must not open the dropped data itself
    dragRef.current = null
    setDropStage(null)
    if (stage === dragged.stage) return // its own column: nothing (not accepted anyway)
    // Start just after the drop event has ended: a question or dialog opened during a drop
    // can leave the browser's drag unfinished.
    clearTimeout(dropTimer.current)
    dropTimer.current = setTimeout(() => {
      dropTimer.current = null
      if (!mounted.current) return // the page was left meanwhile
      const card = findCard(boardRef.current, dragged.id) // on the board now shown
      if (card) requestMove(card, stage)
    }, 0)
  }

  // ---- Page -------------------------------------------------------------------------------

  const busy = movingId !== null
  const canDragCard = (card) =>
    !busy && !loadingView && !isPhone && Boolean(card.allowed?.edit)
  const stages = board?.columns.map((c) => c.stage) ?? []
  const columns = shownBoard?.columns ?? []
  const shownColumns = isPhone ? columns.filter((c) => c.stage === phoneStage) : columns
  const shownCount = columns.reduce((sum, c) => sum + c.count, 0) // of all columns, also on a phone
  const noMatch = loadedCards.length > 0 && shownCount === 0

  function renderCard(card) {
    const moving = movingId === card.id
    return (
      <li key={card.id} className={`board-card${moving ? ' board-card--moving' : ''}`}
        data-card-id={card.id} aria-busy={moving || undefined}
        draggable={canDragCard(card)}
        onDragStart={(event) => handleDragStart(event, card)}
        onDragEnd={endDrag}>
        {/* draggable={false}: browsers drag a link by themselves, instead of the card. */}
        <Link to={`/opportunities/${card.id}`} className="board-card__name" draggable={false}>
          {card.name}
        </Link>
        <p className="board-card__line">
          <span className="visually-hidden">{t('Account: ')}</span>
          {card.account ? (
            card.account.name
          ) : (
            <span className="muted">{t('Account not available')}</span>
          )}
        </p>
        <p className="board-card__line board-card__amount">
          <span className="visually-hidden">{t('Amount: ')}</span>
          {formatYen(card.amount)}
        </p>
        <p className="board-card__line">
          <span className="visually-hidden">{t('Expected close date: ')}</span>
          <span className="cell-nowrap">{formatDate(card.expected_close_date)}</span>
          {card.is_overdue && <span className="overdue-mark">{t('Overdue')}</span>}
        </p>
        <p className="board-card__line muted">
          <span className="visually-hidden">{t('Owner: ')}</span>
          {card.owner.full_name}
        </p>
        {card.allowed?.edit && (
          <MoveToMenu
            cardName={card.name}
            stages={stages.filter((stage) => stage !== card.stage)}
            open={openMenuId === card.id}
            disabled={busy || loadingView}
            moving={moving}
            onToggle={() => setOpenMenuId((current) => (current === card.id ? null : card.id))}
            onClose={() => setOpenMenuId(null)}
            onChoose={(stage) => requestMove(card, stage)}
          />
        )}
      </li>
    )
  }

  return (
    <section ref={pageRef} className="board-page">
      <div className="page-header">
        <h1>{t('Pipeline board')}</h1>
        {user?.allowed?.create?.opportunity && (
          <Link to="/opportunities/new" className="btn btn-primary">
            <NewIcon />
            {t('New Opportunity')}
          </Link>
        )}
      </div>

      {/* Sticky: stays visible while the page scrolls (research.md §13 (a)). Always present,
          so its height can be measured; 0 px high when there is no message and no notice (the
          hidden number for screen readers takes no height). */}
      <div className="board-message-area" ref={messageAreaRef}>
        {messages.length > 0 && (
          <div className="alert alert-error top-message" role="alert">
            {messages.map((message, i) => (
              <p key={i} className="alert-line">
                {tm(message)}
              </p>
            ))}
          </div>
        )}
        {board && (
          <div role="status" aria-atomic={true}>
            {notice?.filters === filters && (
              <p className="alert alert-notice top-message">
                {t(
                  'Moved to {stage}. The Opportunity is not shown because it does not match the filters.',
                  { stage: tw('opportunity_stages', notice.stage) },
                )}
              </p>
            )}
            <span className="visually-hidden">
              {noMatch ? (
                t('No Opportunities match the filters.')
              ) : (
                <OpportunityCount count={shownCount} />
              )}
            </span>
          </div>
        )}
      </div>

      <div className="board-toolbar">
        {board && (
          <div className="board-views" role="group" aria-label={t('Which Opportunities')}>
            {VIEWS.map((v) => (
              <button key={v.value} type="button" className="btn board-view-button"
                aria-pressed={view === v.value} disabled={busy}
                onClick={() => chooseView(v.value)}>
                {t(v.label)}
              </button>
            ))}
          </div>
        )}
        <Link to="/opportunities/list" className="board-toolbar__link">
          {t('Show as list')}
        </Link>
      </div>

      {!board && firstLoadError && <p className="alert alert-error">{tm(firstLoadError)}</p>}
      {!board && !firstLoadError && <p className="muted">{t('Loading…')}</p>}

      {board && <OpportunityFilters controls={controls} records={loadedCards} disabled={busy} />}
      {noMatch && (
        <p className="muted">
          {t('No Opportunities match the filters.')}{' '}
          <ClearFiltersButton controls={controls} className="link-button" disabled={busy} />
        </p>
      )}

      {board && isPhone && (
        <div className="board-stage-chooser" role="group" aria-label={t('Stage')}>
          {columns.map((c) => (
            <button key={c.stage} type="button" className="btn board-stage-button"
              aria-pressed={c.stage === phoneStage}
              onClick={() => {
                setOpenMenuId(null)
                setPhoneStage(c.stage)
              }}>
              {tw('opportunity_stages', c.stage)}{' '}
              <span className="board-stage-button__count">{c.count}</span>
            </button>
          ))}
        </div>
      )}

      {board && (
        <div className={isPhone ? 'board-box board-box--phone' : 'board-box'}>
          <div className="board-columns">
            {shownColumns.map((column) => (
              <section key={column.stage}
                className={`board-column${dropStage === column.stage ? ' board-column--drop-target' : ''}`}
                aria-labelledby={`board-heading-${column.stage}`}
                data-drop-stage={column.stage}
                onDrop={(event) => handleDrop(event, column.stage)}>
                <div className="board-column__header">
                  <h2 id={`board-heading-${column.stage}`} className="board-column__heading"
                    tabIndex={-1} data-stage-heading={column.stage}>
                    {tw('opportunity_stages', column.stage)}{' '}
                    <span className="board-column__probability">{column.probability}%</span>
                  </h2>
                  <p className="board-column__summary">
                    <OpportunityCount count={column.count} /> · {formatYen(column.total)}
                  </p>
                  {column.is_closed && (
                    <p className="board-column__note">{t('Closed in the last 30 days')}</p>
                  )}
                </div>
                {column.cards.length === 0 ? (
                  <p className="board-column__empty muted">{t('No Opportunities')}</p>
                ) : (
                  <ul className="board-cards">{column.cards.map((card) => renderCard(card))}</ul>
                )}
              </section>
            ))}
          </div>
        </div>
      )}

      {dialog?.kind === 'lost' && (
        <LostDialog
          onConfirm={dialogRequest('lost')}
          onClose={handleDialogClose}
          returnFocus={dialog.returnFocus}
        />
      )}
      {dialog?.kind === 'reopen' && (
        <ReopenDialog
          closedStage={dialog.card.stage}
          initialStage={dialog.target}
          onConfirm={dialogRequest('reopen')}
          onClose={handleDialogClose}
          returnFocus={dialog.returnFocus}
        />
      )}
    </section>
  )
}
