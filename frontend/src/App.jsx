import { BrowserRouter, Route, Routes } from 'react-router-dom'
import { AuthProvider } from './auth.jsx'
import Layout from './components/Layout.jsx'
import RequireAdmin from './components/RequireAdmin.jsx'
import RequireLogin from './components/RequireLogin.jsx'
import AccessOverviewPage from './pages/AccessOverviewPage.jsx'
import AccountDetailPage from './pages/AccountDetailPage.jsx'
import AccountFormPage from './pages/AccountFormPage.jsx'
import AccountsPage from './pages/AccountsPage.jsx'
import ActivitiesPage from './pages/ActivitiesPage.jsx'
import ContactDetailPage from './pages/ContactDetailPage.jsx'
import ContactFormPage from './pages/ContactFormPage.jsx'
import ContactsPage from './pages/ContactsPage.jsx'
import HomePage from './pages/HomePage.jsx'
import LeadConvertPage from './pages/LeadConvertPage.jsx'
import LeadDetailPage from './pages/LeadDetailPage.jsx'
import LeadFormPage from './pages/LeadFormPage.jsx'
import LeadsPage from './pages/LeadsPage.jsx'
import LoginPage from './pages/LoginPage.jsx'
import MyPasswordPage from './pages/MyPasswordPage.jsx'
import NotFoundPage from './pages/NotFoundPage.jsx'
import OpportunitiesPage from './pages/OpportunitiesPage.jsx'
import OpportunityBoardPage from './pages/OpportunityBoardPage.jsx'
import OpportunityDetailPage from './pages/OpportunityDetailPage.jsx'
import OpportunityFormPage from './pages/OpportunityFormPage.jsx'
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
            {/* 004: Leads, every logged-in user (the API asks the permission check), with the
                Convert page (phase 4c). "Leads" is marked in the sidebar on all of them. */}
            <Route path="leads" element={<LeadsPage />} />
            <Route path="leads/new" element={<LeadFormPage />} />
            <Route path="leads/:id" element={<LeadDetailPage />} />
            <Route path="leads/:id/edit" element={<LeadFormPage />} />
            <Route path="leads/:id/convert" element={<LeadConvertPage />} />
            {/* 002: Accounts, every logged-in user (the API asks the permission check) */}
            <Route path="accounts" element={<AccountsPage />} />
            <Route path="accounts/new" element={<AccountFormPage />} />
            <Route path="accounts/:id" element={<AccountDetailPage />} />
            <Route path="accounts/:id/edit" element={<AccountFormPage />} />
            {/* 002: Contacts, every logged-in user (the API asks the permission check) */}
            <Route path="contacts" element={<ContactsPage />} />
            <Route path="contacts/new" element={<ContactFormPage />} />
            <Route path="contacts/:id" element={<ContactDetailPage />} />
            <Route path="contacts/:id/edit" element={<ContactFormPage />} />
            {/* 003: Opportunities, every logged-in user (the API asks the permission check).
                /opportunities is the board (phase 4); the board and the list link to each
                other. */}
            <Route path="opportunities" element={<OpportunityBoardPage />} />
            <Route path="opportunities/list" element={<OpportunitiesPage />} />
            <Route path="opportunities/new" element={<OpportunityFormPage />} />
            <Route path="opportunities/:id" element={<OpportunityDetailPage />} />
            <Route path="opportunities/:id/edit" element={<OpportunityFormPage />} />
            {/* 013: Activities, every logged-in user (the API asks the permission check) */}
            <Route path="activities" element={<ActivitiesPage />} />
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
            {/* 005: "Who can do what", before users/:id */}
            <Route
              path="users/access-overview"
              element={
                <RequireAdmin>
                  <AccessOverviewPage />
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
