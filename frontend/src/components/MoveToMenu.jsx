// The "Move to…" button of a board card and its list of stages (003 US2-7, US2-8, FR-023;
// research.md §13 (b), (e)).
// - A real button that opens a small list of STAGE BUTTONS (every other stage), not a <select>:
//   arrow keys in a select would move the card by accident. Nothing moves until a stage
//   button is pressed (Enter, Space or a click).
// - The list opens INSIDE the card, in the normal page flow (not a floating box), because the
//   board's overflow-x: auto would cut a floating box off.
// - The board decides which list is open (`open`), so only one list is open at a time.
// - A second press of the button, or Escape (on the button or in the list), closes the list and
//   leaves the focus on the button.
// - The stages come from the board answer (`stages`), never from a list kept in the frontend.
// - The board renders it only for a card the user may move (card.allowed.edit, 005 FR-026).
// - `disabled` while any card is moving or a view loads; `moving` shows "Moving…" on this card.
// - The board finds this button again after a reload by the card's id (the card has
//   data-card-id, the button the class move-to__button), never through a saved element.
// - 015: `stages` and onChoose keep the English stage; only the shown word goes through tw.
//
// e.g. <MoveToMenu cardName={c.name} stages={['Discovery', …]} open={open} disabled={busy}
//        moving={false} onToggle={…} onClose={…} onChoose={(stage) => …} />

import { useId, useRef } from 'react'
import { useLanguage } from '../i18n/language.jsx'

export default function MoveToMenu({
  cardName,
  stages,
  open,
  disabled,
  moving,
  onToggle,
  onClose,
  onChoose,
}) {
  const { t, tw } = useLanguage()
  const listId = useId()
  const buttonRef = useRef(null)

  function handleKeyDown(event) {
    if (event.key === 'Escape' && open) {
      event.preventDefault()
      event.stopPropagation()
      onClose()
      buttonRef.current?.focus()
    }
  }

  return (
    <div className="move-to" onKeyDown={handleKeyDown}>
      <button
        type="button"
        ref={buttonRef}
        className="btn move-to__button"
        aria-expanded={open}
        aria-controls={open ? listId : undefined}
        disabled={disabled}
        onClick={onToggle}
      >
        {moving ? t('Moving…') : t('Move to…')}
      </button>
      {open && (
        <ul id={listId} className="move-to__list" aria-label={t('Move {name} to', { name: cardName })}>
          {stages.map((stage) => (
            <li key={stage}>
              <button type="button" className="move-to__stage" onClick={() => onChoose(stage)}>
                {tw('opportunity_stages', stage)}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
