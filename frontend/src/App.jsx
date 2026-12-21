import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './auth.jsx'
import Layout from './components/Layout.jsx'
import RequireAdmin from './components/RequireAdmin.jsx'
import RequireLogin from './components/RequireLogin.jsx'
import HomePage from './pages/HomePage.jsx'
import LoginPage from './pages/LoginPage.jsx'
import MyPasswordPage from './pages/MyPasswordPage.jsx'
import NotFoundPage from './pages/NotFoundPage.jsx'
import UserFormPage from './pages/UserFormPage.jsx'
import UsersPage from './pages/UsersPage.jsx'

// Routes. Later features add theirs inside the RequireLogin + Layout route.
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
            {/* US5: administrators only (FR-013) */}
            <Route
              path="users"
              element={
                <RequireAdmin>
                  <UsersPage />
                </RequireAdmin>
              }
            />
            <Route
              path="users/new"
              element={
                <RequireAdmin>
                  <UserFormPage />
                </RequireAdmin>
              }
            />
            <Route
              path="users/:id"
              element={
                <RequireAdmin>
                  <UserFormPage />
                </RequireAdmin>
              }
            />
            {/* US6: every logged-in user (FR-016) */}
            <Route path="my-password" element={<MyPasswordPage />} />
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
