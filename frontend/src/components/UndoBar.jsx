// The line shown during the five-second wait of a delete (004 User Story 8, FR-037, FR-038;
// research.md §13): "Deleting <name>…" and an "Undo" button. Placed directly below the page
// heading and its buttons, so it is seen without scrolling. The button's description is the
// text, so a screen reader reads "Deleting <name>…" together with "Undo" when the focus goes
// there (useDelayedDelete puts it there). A long name wraps inside the bar and never widens the
// page.

import { useId } from 'react'

export default function UndoBar({ name, onUndo, buttonRef }) {
  const textId = useId()
  return (
    <div className="undo-bar">
      <p id={textId} className="undo-bar-text">
        Deleting {name}…
      </p>
      <button
        type="button"
        className="btn"
        ref={buttonRef}
        onClick={onUndo}
        aria-describedby={textId}
      >
        Undo
      </button>
    </div>
  )
}
