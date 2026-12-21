import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './auth.jsx'
import Layout from './components/Layout.jsx'
import RequireLogin from './components/RequireLogin.jsx'
import LoginPage from './pages/LoginPage.jsx'

// Routes. Later phases add theirs:
//   US3: HomePage at / and the catch-all "Page not found"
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
            {/* Temporary until US3 (T038) adds HomePage. */}
            <Route index element={<p>Welcome to Tecnos CRM Cloud.</p>} />
          </Route>
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}
