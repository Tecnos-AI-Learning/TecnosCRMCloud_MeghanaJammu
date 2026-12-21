// How user type and status are shown on screen (data-model.md users).

export const USER_TYPE_OPTIONS = [
  { value: 'standard', label: 'Standard User' },
  { value: 'admin', label: 'Administrator' },
]

export function userTypeLabel(userType) {
  return userType === 'admin' ? 'Administrator' : 'Standard User'
}

export function statusLabel(isActive) {
  return isActive ? 'Active' : 'Inactive'
}
