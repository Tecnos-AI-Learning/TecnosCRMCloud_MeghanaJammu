// A Contact's full name: first name + last name. The first name may be empty.
export function contactFullName(contact) {
  return [contact.first_name, contact.last_name].filter(Boolean).join(' ')
}
