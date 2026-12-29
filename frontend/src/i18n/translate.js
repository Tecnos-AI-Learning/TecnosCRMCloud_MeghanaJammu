// The rules of the translation (015 research.md §1, §3, §5), without React, so Node can test them
// (`npm run texts:prove`). The English text in the code is the key; the Japanese is in ja.json.
// Pages use t, tm and tw from useLanguage() (language.jsx). Which one is for what:
// specs/015-japanese/contracts/texts.md.

// Marks an English text that is kept in a constant, in the state of a page or in the login storage. It returns
// the English text; t or tm translates it where it is shown. The check needs it to see the text.
export function mark(text) {
  return text
}

const isLanguage = (value) => value === 'en' || value === 'ja'

// The language before the first display (FR-004): the remembered choice, else Japanese only when the FIRST
// language of the browser is Japanese. `readChoice` may throw: the browser can block its storage.
export function firstLanguage(readChoice, browserLanguages) {
  try {
    const choice = readChoice()
    if (isLanguage(choice)) return choice
  } catch {
    // Storage blocked: as if nobody had chosen.
  }
  return /^ja(-|$)/i.test(browserLanguages[0] ?? '') ? 'ja' : 'en'
}

const PLACE = /\{(\w+)\}/g

// Fills all places in ONE step, so a name such as "{count}" or "$&" stays exactly as typed.
function fill(text, values = {}) {
  return text.replace(PLACE, (place, name) => (Object.hasOwn(values, name) ? String(values[name]) : place))
}

// The Japanese of a text, or undefined. An empty one counts as missing, so no place is ever empty (FR-018).
function find(section, text) {
  return (section && Object.hasOwn(section, text) && section[text]) || undefined
}

// The messages with places, as patterns for the WHOLE message: {label} is one of the known field labels, every other
// place is a number such as 15 or 1,000.
function messagePatterns(server, labels) {
  const escape = (text) => text.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
  const label = Object.keys(labels).map(escape).join('|')
  return Object.entries(server)
    .filter(([english]) => english.search(PLACE) >= 0)
    .map(([english, japanese]) => {
      // split() with a group gives text, name, text, name, ... text.
      const parts = english.split(PLACE)
      const pattern = parts.map((part, i) => {
        if (i % 2 === 0) return escape(part)
        return part === 'label' ? `(?<label>${label})` : `(?<${part}>[0-9][0-9,]*)`
      })
      return { pattern: new RegExp(`^${pattern.join('')}$`), japanese }
    })
}

export function createTranslator(language, dictionary) {
  const { texts, server, labels, lists, contexts } = dictionary
  if (language !== 'ja') {
    return { t: fill, tm: (message) => message, tw: (list, word) => word }
  }
  const patterns = messagePatterns(server, labels)

  // A text of the frontend. A name is only a value and is never looked up.
  function t(text, values) {
    return fill(find(texts, text) ?? text, values)
  }

  // A message that came from the server or is kept in the state.
  function tm(message) {
    const whole = find(server, message) ?? find(texts, message)
    if (whole) return whole
    for (const { pattern, japanese } of patterns) {
      const values = pattern.exec(message)?.groups
      if (values && japanese) {
        return fill(japanese, values.label ? { ...values, label: find(labels, values.label) ?? values.label } : values)
      }
    }
    return message
  }

  // A word of a fixed list, or a word with a context: looked up only there.
  function tw(list, word) {
    return find(lists[list], word) ?? find(contexts[list], word) ?? word
  }

  return { t, tm, tw }
}
