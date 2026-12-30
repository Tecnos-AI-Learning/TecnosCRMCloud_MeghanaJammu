// How a user's status is shown on screen (001 data-model.md users). A role needs no label: the
// server sends the name that is shown (005 FR-001).
// 015: English, translated where it is shown: t(statusLabel(user.is_active)).

import { mark } from './i18n/translate.js'

export function statusLabel(isActive) {
  return isActive ? mark('Active') : mark('Inactive')
}
