// How a user's status is shown on screen (001 data-model.md users). A role needs no label: the
// server sends the name that is shown (005 FR-001).

export function statusLabel(isActive) {
  return isActive ? 'Active' : 'Inactive'
}
