// The fields of a form that saves (005 US8-5, FR-039, research.md §8 "Locked while saving"): the
// Lead, Account, Contact, Opportunity and user forms, and My Password. The Activity form and the
// Convert page have their own fieldset and their own focus rules.
// - locked: a save is running. One <fieldset disabled>, so no field can be changed and nothing typed
//   is lost. The duplicate warning and the buttons stay outside: the links of the warning keep
//   working, and each button has its own rule.
// - The focus: a disabled field loses it. After a save that leaves the form open, it goes back to the
//   field it was in. Not when the user has moved it meanwhile (to a link, for example).
// - The first wrong field and the duplicate warning win (useDuplicateWarning): their effects belong to
//   the page around this component, and React runs those after the ones here.
// e.g. <FormFields locked={saving}> ...the fields... </FormFields>

import { useEffect, useLayoutEffect, useRef } from 'react'

export default function FormFields({ locked, children }) {
  const fieldsetRef = useRef(null)
  const lastFieldRef = useRef(null) // the field that had the focus when the save started

  // A layout effect, so it runs before the browser takes the focus away from the disabled field.
  useLayoutEffect(() => {
    if (!locked) return
    const active = document.activeElement
    lastFieldRef.current = fieldsetRef.current.contains(active) ? active : null
  }, [locked])

  // After the render: the field is enabled again, and only then can it get the focus.
  useEffect(() => {
    const field = lastFieldRef.current
    if (locked || !field) return
    lastFieldRef.current = null
    const active = document.activeElement
    if (!active || active === document.body) field.focus({ preventScroll: true })
  }, [locked])

  return (
    <fieldset className="form-fields" disabled={locked} ref={fieldsetRef}>
      {children}
    </fieldset>
  )
}
