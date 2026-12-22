// Shown inside the layout when a record does not exist (or the user may not see it):
// the API's 404 message and a link back to the list (spec Edge Cases).
// e.g. <RecordNotFound backTo="/accounts" backLabel="Accounts" />

import { Link } from 'react-router-dom'

export const NOT_FOUND_MESSAGE = 'The requested item was not found.'

export default function RecordNotFound({ backTo, backLabel }) {
  return (
    <section>
      <p className="alert alert-error">{NOT_FOUND_MESSAGE}</p>
      <p>
        <Link to={backTo}>← Back to {backLabel}</Link>
      </p>
    </section>
  )
}
