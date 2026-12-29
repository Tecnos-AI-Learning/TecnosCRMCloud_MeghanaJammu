// Shown inside the layout instead of a page that the user has no right to open (005 FR-028,
// US5-5, US5-6): the API's 403 message and one link. The page asks the server's `allowed`; no
// right and no role is decided here. A hidden record is RecordNotFound, never this.
// e.g. <NoPermission backTo="/accounts" backLabel="Accounts" />
//      <NoPermission backTo={`/accounts/${id}`} backLabel="the Account" />

import { Link } from 'react-router-dom'

// The only place of this sentence in the frontend.
const NO_PERMISSION_MESSAGE = 'You do not have permission to do this.'

export default function NoPermission({ backTo, backLabel }) {
  return (
    <section>
      <p className="alert alert-error">{NO_PERMISSION_MESSAGE}</p>
      <p>
        <Link to={backTo}>← Back to {backLabel}</Link>
      </p>
    </section>
  )
}
