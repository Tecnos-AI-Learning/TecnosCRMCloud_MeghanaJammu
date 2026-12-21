// Pages for administrators only (spec FR-013; US4-6, US5-5).
// Uses the fresh user that RequireLogin loads from GET /api/me on every page change, so an
// administrator who was just changed to Standard User is refused at their next click.
// The server checks this too: every /api/users endpoint answers 403 for non-administrators.

import { useAuth } from '../auth.jsx'

export const NO_PERMISSION_MESSAGE = 'You do not have permission to do this.'

export default function RequireAdmin({ children }) {
  const { user } = useAuth()
  if (!user || user.user_type !== 'admin' || !user.is_active) {
    return <p className="alert alert-error">{NO_PERMISSION_MESSAGE}</p>
  }
  return children
}
