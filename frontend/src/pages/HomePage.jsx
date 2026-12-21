// The home page (FR-019): a welcome that greets the user by name.

import { useAuth } from '../auth.jsx'

export default function HomePage() {
  const { user } = useAuth()

  return (
    <section>
      <h1>Welcome, {user?.full_name}</h1>
      <p className="muted">This is Tecnos CRM Cloud. Use the menu on the left to get started.</p>
    </section>
  )
}
