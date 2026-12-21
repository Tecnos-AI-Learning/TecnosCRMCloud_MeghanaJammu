import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './auth.jsx'
import Layout from './components/Layout.jsx'
import RequireLogin from './components/RequireLogin.jsx'
import HomePage from './pages/HomePage.jsx'
import LoginPage from './pages/LoginPage.jsx'
import NotFoundPage from './pages/NotFoundPage.jsx'

// Routes. Later phases add theirs inside the RequireLogin + Layout route:
//   US5: /users, /users/new, /users/:id (administrators only)
//   US6: /my-password
export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route
            element={
              <RequireLogin>
                <Layout />
              </RequireLogin>
            }
          >
            <Route index element={<HomePage />} />
            {/* Catch-all inside RequireLogin: a logged-out visit to any unknown address goes
                to /login (quickstart M2); a logged-in one shows "Page not found" inside the
                layout (M4). */}
            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}
