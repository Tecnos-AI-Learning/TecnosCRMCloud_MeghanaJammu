// Shown inside the layout for any unknown address after login (US3-6).
// Logged-out visitors never see it: the route sits behind RequireLogin, so they go to /login.

import { Link } from 'react-router-dom'

export default function NotFoundPage() {
  return (
    <section>
      <h1>Page not found</h1>
      <p className="muted">There is no page at this address.</p>
      <p>
        <Link to="/">Go to Home</Link>
      </p>
    </section>
  )
}
