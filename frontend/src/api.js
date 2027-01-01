// The one way the frontend talks to the backend (research.md §15).
// - Adds "Authorization: Bearer <token>" when a token is stored.
// - Turns every error into an ApiError {status, code, message, fields}.
// - On any 401 (except a failed login), clears the token and goes to /login,
//   passing the message for session_expired / session_ended. Only if the token the request
//   was sent with is still the stored one (2026-12-23, research.md §18 (c), (f) 5): a late 401
//   of an old login never ends a new one. This also holds for a request sent without a
//   token: its 401 is handled only if still no token is stored.

export const TOKEN_KEY = 'tecnos_crm_token' // exported for the storage event in auth.jsx
const LOGIN_MESSAGE_KEY = 'tecnos_crm_login_message'
const LOGIN_PATH = '/auth/login'
const GENERAL_ERROR_MESSAGE = 'Something went wrong, please try again.'

// 401 codes whose message is shown on the login page; not_authenticated shows none.
const MESSAGE_ON_LOGIN_PAGE = new Set(['session_expired', 'session_ended'])

export function getToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token) {
  localStorage.setItem(TOKEN_KEY, token)
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY)
}

// The message to show once on the login page (after expiry or a logout by an administrator).
export function takeLoginMessage() {
  const message = sessionStorage.getItem(LOGIN_MESSAGE_KEY)
  sessionStorage.removeItem(LOGIN_MESSAGE_KEY)
  return message
}

export class ApiError extends Error {
  constructor({ status, code, message, fields, matches = null }) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.fields = fields
    // 004 (T063): only 409 possible_duplicate has it ({records, hidden_account}); else null.
    this.matches = matches
  }
}

// Clear the token and load /login, showing the message there once. Used for 401s below, and
// by the Users pages after administrators change their own password or email.
export function goToLogin(message) {
  clearToken()
  if (message) {
    sessionStorage.setItem(LOGIN_MESSAGE_KEY, message)
  }
  // A full page load also resets everything kept in memory for the old login.
  if (window.location.pathname !== '/login') {
    window.location.assign('/login')
  }
}

async function readJson(response) {
  const text = await response.text()
  if (!text) return null
  try {
    return JSON.parse(text)
  } catch {
    return null
  }
}

// signal (optional): stops the request, also while the body is read (008 research.md §2, §12).
export async function apiFetch(path, { method = 'GET', body, signal } = {}) {
  const headers = { Accept: 'application/json' }
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`

  let response
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal,
      cache: 'no-store', // the browser keeps no copy of customer data (010 FR-027)
    })
  } catch {
    // The server could not be reached at all.
    throw new ApiError({ status: 0, code: 'network_error', message: GENERAL_ERROR_MESSAGE, fields: {} })
  }

  const data = await readJson(response)
  if (response.ok) return data

  const error = data?.error ?? {}
  const apiError = new ApiError({
    status: response.status,
    code: error.code ?? 'internal_error',
    message: error.message ?? GENERAL_ERROR_MESSAGE,
    fields: error.fields ?? {},
    matches: error.matches ?? null,
  })

  const isLoginAttempt = method === 'POST' && path === LOGIN_PATH
  const sameLoginAsSent = getToken() === token
  if (response.status === 401 && !isLoginAttempt && sameLoginAsSent) {
    goToLogin(MESSAGE_ON_LOGIN_PAGE.has(apiError.code) ? apiError.message : null)
  }
  throw apiError
}

export const api = {
  get: (path) => apiFetch(path),
  post: (path, body, options) => apiFetch(path, { method: 'POST', body, ...options }),
  put: (path, body) => apiFetch(path, { method: 'PUT', body }),
  patch: (path, body) => apiFetch(path, { method: 'PATCH', body }),
  // DELETE answers 204 with an empty body: readJson gives null for it.
  del: (path) => apiFetch(path, { method: 'DELETE' }),
}
