import { BrowserRouter, Routes } from 'react-router-dom'
import { AuthProvider } from './auth.jsx'

// Route skeleton. The user-story phases add their routes inside <Routes>:
//   US1: /login and the protected / (inside Layout)
//   US3: Home and the catch-all "Page not found"
//   US5: /users, /users/new, /users/:id (administrators only)
//   US6: /my-password
export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes></Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}
