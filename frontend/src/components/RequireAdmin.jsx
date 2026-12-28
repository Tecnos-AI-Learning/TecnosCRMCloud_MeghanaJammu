// The Users pages: only for users who may manage users (001 FR-013; 005 FR-004, FR-027).
// The server says who that is (user.allowed.manage_users); no role is named here. The user is
// the fresh one that RequireLogin loads from GET /api/me on every page change, so someone who
// has just lost this right is refused at their next click.
// The server checks this too: every /api/users endpoint answers 403 for everyone else.
// Without the right: NoPermission with a link to Home (005 FR-028).

import { useAuth } from '../auth.jsx'
import NoPermission from './NoPermission.jsx'

export default function RequireAdmin({ children }) {
  const { user } = useAuth()
  if (!user?.allowed?.manage_users) return <NoPermission backTo="/" backLabel="Home" />
  return children
}
