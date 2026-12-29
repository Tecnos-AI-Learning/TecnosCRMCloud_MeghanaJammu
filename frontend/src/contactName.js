// The full name of a Contact or a Lead. The first name may be empty.
// 015 (FR-014): `language` 'ja' puts the last name first; without it "First Last", as before. Pages take
// personName from useLanguage(), which gives the language by itself (015 contracts/texts.md, rule 9).
// e.g. contactFullName({ first_name: '健', last_name: '佐藤' }, 'ja') -> '佐藤 健'
export function contactFullName(contact, language) {
  const names = [contact.first_name, contact.last_name]
  if (language === 'ja') names.reverse()
  return names.filter(Boolean).join(' ')
}
