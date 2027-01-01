// Does every text of the screens have Japanese? (specs/015-japanese FR-018 to FR-021, SC-002, US5; research.md
// §7; the rules for new texts: contracts/texts.md.) The messages and fixed lists of the server are checked by
// backend/tests/test_texts.py. No package: Vite's own parser reads the code.
//
//   npm run texts:check   the check; also runs before every `npm run build`
//   npm run texts:prove   shows that the check and the translation really work
//   npm run texts:list    writes specs/015-japanese/word-list.md for the developer
//
// The check turns the question around: EVERY text with a letter is an error, unless it goes through t, tm, tw or
// mark, or stands in one of the lists of exceptions below, each with its reason. In the same way every VALUE that is
// shown is an error, unless it goes through t, tm or tw or is named below. When the check is not sure, it reports.
// An exception that nothing needs any more is an error too, so the lists stay short.

import { readdirSync, readFileSync, writeFileSync } from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'
import { parseSync } from 'vite'

const FRONTEND = fileURLToPath(new URL('..', import.meta.url))
const SRC = path.join(FRONTEND, 'src')
const JA_FILE = path.join(SRC, 'i18n', 'ja.json')
const LIST_FILE = path.join(FRONTEND, '..', 'specs', '015-japanese', 'word-list.md')

// ---------------------------------------------------------------------------------------------------------------
// Exceptions by place: what stands there is never read by a user as a text.

const NOT_SHOWN_ATTRIBUTES = {
  className: 'class names',
  id: 'an id in the page',
  htmlFor: 'an id in the page',
  'aria-controls': 'an id in the page',
  'aria-describedby': 'an id in the page',
  'aria-labelledby': 'an id in the page',
  name: 'the technical name of a field',
  type: 'the kind of a field or button',
  role: 'a role for screen readers, fixed words of HTML',
  'aria-live': 'fixed words of HTML',
  'aria-hidden': 'fixed words of HTML',
  autoComplete: 'fixed words of HTML',
  inputMode: 'fixed words of HTML',
  scope: 'fixed words of HTML',
  target: 'fixed words of HTML',
  rel: 'fixed words of HTML',
  lang: 'the code of a language',
  focusable: 'fixed words of SVG',
  xmlns: 'fixed words of SVG',
  to: 'a path',
  path: 'a path',
  backTo: 'a path',
  backLabel: 'finds the whole sentence "← Back to ..." in NoPermission.jsx, which has the translation',
  kind: 'the kind of a record, compared in the component',
}

// The first argument of these calls is a key, a path or a name inside the browser.
const NOT_SHOWN_FIRST_ARGUMENTS = {
  'api.get': 'a path of the server',
  'api.post': 'a path of the server',
  'api.put': 'a path of the server',
  'api.patch': 'a path of the server',
  'api.del': 'a path of the server',
  navigate: 'a path',
  addEventListener: 'the name of an event',
  removeEventListener: 'the name of an event',
  getElementById: 'an id in the page',
  querySelector: 'a selector',
  closest: 'a selector',
  'Intl.DateTimeFormat': 'the code of a format',
  'Intl.NumberFormat': 'the code of a format',
}

// These attributes are read by a user: the value must be a text that goes through t, tm or tw.
const TEXT_ATTRIBUTES = new Set([
  'aria-label', 'aria-description', 'aria-roledescription', 'aria-valuetext', 'title', 'placeholder', 'alt',
  'data-label', 'label', 'menuLabel', 'confirmLabel', 'hint',
])

// The value of a form field is never a shown text: it is a stored or a typed value, so it is never translated either.
// The value of <Detail> is shown as it is, so it is checked where a page gives it.
const FORM_FIELDS = new Set(['input', 'select', 'option', 'textarea'])
const SHOWS_ITS_VALUE = 'Detail'
const REQUESTS = new Set(['api.get', 'api.post', 'api.put', 'api.patch', 'api.del'])

// Values that are shown as they are. Only names that can mean nothing else; every other value is named in
// CONFIG.shown, one by one.
const TYPED_FIELDS = {
  full_name: 'the name of a user, as typed (FR-014)',
  company: 'typed (FR-012)',
  email: 'typed (FR-012)',
  phone: 'typed (FR-012)',
  job_title: 'typed (FR-012)',
  length: 'a number',
  children: 'checked where it is written, in the calling component',
}
const SAFE_FUNCTIONS = {
  formatDate: 'from useLanguage(): follows the language',
  formatDateTime: 'from useLanguage(): follows the language',
  formatMonth: 'from useLanguage(): follows the language',
  personName: 'from useLanguage(): follows the language',
  formatYen: 'the same in both languages',
}

// A typed field must never be given to t, tm or tw (contracts/texts.md, rule 2).
const NEVER_TRANSLATED = new Set([
  'name', 'full_name', 'first_name', 'last_name', 'company', 'text', 'note', 'description', 'email', 'phone', 'city',
  'next_action', 'lost_note', 'not_a_fit_note', 'website', 'job_title', 'street', 'prefecture_state', 'postal_code',
  'country',
])
const TYPED_NAME_FUNCTIONS = new Set(['personName', 'contactFullName'])

// Names of messages: error, loadError, x.message, ... And of objects with a message for each field: fields.email,
// fieldErrors.phone, rowErrors[id], ... Both need tm.
const MESSAGE_NAME = /(error|message)$/i
const ERRORS_NAME = /(fields|errors)$/i

// The links back: every `backLabel` is a key of this constant, otherwise the page would crash.
const BACK_FILE = 'components/NoPermission.jsx'
const BACK_CONSTANT = 'BACK_SENTENCES'

const FIXED_LIST_FIELDS = new Set([
  'stage', 'role', 'source', 'industry', 'lost_reason', 'not_a_fit_reason', 'type',
  'forecast',
])
// These functions keep dates and names in English; a finished file takes them from useLanguage().
const ONLY_FOR_LANGUAGE_FILE = new Set(['formatDate', 'formatDateTime', 'formatMonth', 'contactFullName'])
const LANGUAGE_FILE = 'i18n/language.jsx'

const FORBIDDEN_WORDS = ['取引先責任者', '取引先', 'リード', '取引開始'] // FR-017
const SAME_IN_JAPANESE = new Set(['CEO']) // the word table

// ---------------------------------------------------------------------------------------------------------------
// Exceptions one by one.

export const CONFIG = {
  // A text that may stand in the code as it is: { file, text, reason }.
  texts: [
    {
      file: 'api.js',
      text: 'Something went wrong, please try again.',
      reason: '015 does not change api.js; the text reaches the pages only as err.message, which tm translates',
    },
    { file: 'components/Header.jsx', text: 'Tecnos CRM Cloud', reason: 'the app name (FR-012)' },
    { file: 'pages/LoginPage.jsx', text: 'Tecnos CRM Cloud', reason: 'the app name (FR-012)' },
    { file: 'components/LanguageSwitch.jsx', text: 'EN', reason: 'the same in both languages (FR-001)' },
    { file: 'components/LanguageSwitch.jsx', text: '日本語', reason: 'the same in both languages (FR-001)' },
    { file: 'dates.js', text: '{} JST', reason: 'JST stays in both languages (US2-7)' },
    {
      file: 'auth.jsx',
      text: 'useAuth must be used inside <AuthProvider>.',
      reason: 'an error for programmers; no screen shows it',
    },
    {
      file: 'i18n/language.jsx',
      text: 'useLanguage must be used inside <LanguageProvider>.',
      reason: 'an error for programmers; no screen shows it',
    },
  ],

  // Stored values and other words that only the code reads: { file, values, reason }. They never count where a
  // text is shown.
  values: [
    {
      file: 'activityTypes.js',
      values: ['Call', 'Visit', 'Email', 'Note'],
      reason: 'stored values; ActivityForm.jsx shows them with tw',
    },
    {
      file: 'forecasts.js',
      values: ['By stage', 'Commit', 'Not counted'],
      reason: 'stored values; the pages show them with tw',
    },
    { file: 'api.js', values: ['tecnos_crm_token', 'tecnos_crm_login_message'], reason: 'keys of the browser storage' },
    {
      file: 'api.js',
      values: ['session_expired', 'session_ended', 'network_error', 'internal_error', 'ApiError'],
      reason: 'codes of errors, never shown',
    },
    {
      file: 'api.js',
      values: ['GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'application/json', 'Bearer {}', 'no-store'],
      reason: 'fixed words of HTTP',
    },
    {
      file: 'components/Layout.jsx',
      values: ['tecnos_crm_menu_hidden', 'true', 'false'],
      reason: 'the key and the values of the remembered menu',
    },
    {
      file: 'components/Layout.jsx',
      values: ['app-shell', 'app-shell--menu-hidden', 'app-shell--phone-menu-open'],
      reason: 'class names',
    },
    {
      file: 'components/QuietPanel.jsx',
      values: ['tecnos_crm_quiet_panel_small', 'true', 'false'],
      reason: 'the key and the values of the remembered choice',
    },
    {
      file: 'components/QuietPanel.jsx',
      values: ['--quiet-panel-space', '--quiet-panel-scroll', '{}px', '0px'],
      reason: 'names and values of the styles',
    },
    {
      file: 'components/QuietPanel.jsx',
      values: ['tecnos_crm_quiet_panel_place', 'left', 'right'],
      reason: 'the key and the values of the remembered place',
    },
    { file: 'panelPlace.js', values: ['left', 'right'], reason: 'the saved names of the two bottom corners' },
    { file: 'components/QuietPanel.jsx', values: ['tabindex'], reason: 'the name of an attribute of HTML' },
    { file: 'components/Logo.jsx', values: ['#A61C4B', '#fff', '#FBAE40'], reason: 'colours' },
    {
      file: 'dates.js',
      values: ['Asia/Tokyo', 'UTC', 'medium', 'short', 'long', 'numeric', '2-digit'],
      reason: 'settings of the date format',
    },
    {
      file: 'pages/MyPasswordPage.jsx',
      values: ['current_password', 'new_password', 'new_password_confirm'],
      reason: 'the technical names of the fields',
    },
    {
      file: 'pages/UserFormPage.jsx',
      values: ['full_name', 'email', 'password', 'password_confirm'],
      reason: 'the technical names of the fields',
    },
    { file: 'pages/UserFormPage.jsx', values: ['text'], reason: 'the kind of a field (type="text")' },
    { file: 'nav.js', values: ['manage_users'], reason: 'the name of a right in the answer of the server' },
    { file: 'screen.js', values: ['(max-width: 767.98px)'], reason: 'a rule for the width of the window' },
    { file: 'useDelayedDelete.js', values: ['idle', 'waiting', 'sending'], reason: 'the states of the wait' },
    {
      file: 'roughNote.js',
      values: ['type', 'activity_date', 'text', 'next_action', 'due_date'],
      reason: 'the technical names of the fields',
    },
    { file: 'components/RoughNote.jsx', values: ['{}-error'], reason: 'an id in the page' },
    { file: 'components/StageBar.jsx', values: ['step'], reason: 'a fixed word of HTML (aria-current)' },
    {
      file: 'components/ExpectedRevenue.jsx',
      values: ['won', 'commit', 'by_stage'],
      reason: 'the technical names of the parts in the answer; partName shows them with tw',
    },
    {
      file: 'components/OpportunityFilters.jsx',
      values: ['owner', 'account'],
      reason: 'the names of fields in a record',
    },
    {
      file: 'components/OpportunityFilters.jsx',
      values: ['amountFrom', 'amountTo', 'dateFrom', 'dateTo'],
      reason: 'the names of the limits',
    },
    { file: 'components/OpportunityFilters.jsx', values: ['{}-{}-error'], reason: 'an id in the page' },
    {
      file: 'components/OpportunityFilters.jsx',
      values: ['default', 'navigation'],
      reason: 'the name of the first entry in React Router, and a list of the browser about how the page was opened',
    },
    {
      file: 'opportunityFilters.js',
      values: ['date_first', 'date_last', 'amount_high', 'amount_low'],
      reason: 'the codes of the sort orders; OpportunityFilters.jsx shows them with t(choice.label)',
    },
    {
      file: 'opportunityFilters.js',
      values: ['owner', 'account'],
      reason: 'the names of fields in a record',
    },
    { file: 'opportunityFilters.js', values: ['all', 'mine'], reason: 'the views of the board, as in its request' },
    {
      file: 'pages/OpportunitiesPage.jsx',
      values: ['list'],
      reason: 'the name of the page in the kept values, never shown',
    },
    {
      file: 'opportunityFilters.js',
      values: ['NFKC', 'ja'],
      reason: 'the name of a Unicode form (full-width digits), and the language of the order of names',
    },
    { file: 'i18n/translate.js', values: ['en', 'ja'], reason: 'the codes of the languages' },
    { file: 'i18n/translate.js', values: ['(?<label>{})'], reason: 'a part of a search pattern' },
    { file: 'i18n/language.jsx', values: ['tecnos_crm_language'], reason: 'the key of the browser storage' },
    { file: 'i18n/language.jsx', values: ['en', 'ja'], reason: 'the codes of the languages' },
    { file: 'components/LanguageSwitch.jsx', values: ['en', 'ja'], reason: 'the codes of the languages' },
    {
      file: 'pages/AccountFormPage.jsx',
      values: ['name', 'industry', 'phone', 'website', 'street', 'city', 'prefecture_state', 'postal_code', 'country', 'description', 'owner_id'],
      reason: 'the technical names of the fields',
    },
    {
      file: 'pages/AccountFormPage.jsx',
      values: ['tel', 'text'],
      reason: 'kinds of a field (type="tel")',
    },
    {
      file: 'pages/ContactFormPage.jsx',
      values: ['first_name', 'last_name', 'job_title', 'email', 'phone', 'account_id', 'owner_id'],
      reason: 'the technical names of the fields',
    },
    {
      file: 'pages/ContactFormPage.jsx',
      values: ['tel', 'text'],
      reason: 'kinds of a field (type="tel")',
    },
    {
      file: 'pages/ContactFormPage.jsx',
      values: ['not-available'],
      reason: 'the value of the entry "Account not available", never sent',
    },
    {
      file: 'pages/ContactFormPage.jsx',
      values: ['new-{}'],
      reason: 'the key of a new form',
    },
    {
      file: 'pages/ContactFormPage.jsx',
      values: ['accountId'],
      reason: 'a part of an address',
    },
    {
      file: 'pages/LeadFormPage.jsx',
      values: ['first_name', 'last_name', 'company', 'job_title', 'email', 'phone', 'source', 'description'],
      reason: 'the technical names of the fields',
    },
    {
      file: 'pages/LeadFormPage.jsx',
      values: ['tel', 'text', 'off'],
      reason: 'kinds of a field and fixed words of HTML',
    },
    {
      file: 'pages/LeadFormPage.jsx',
      values: ['new'],
      reason: 'the key of a new form',
    },
    {
      file: 'pages/LeadFormPage.jsx',
      values: ['lead_converted', 'lead_not_a_fit', 'lead_reopened_by_someone_else'],
      reason: 'codes of errors, never shown',
    },
    {
      file: 'pages/LeadsPage.jsx',
      values: ['open', 'not_a_fit', 'converted', 'all', 'q'],
      reason: 'the groups and the search in the address of the request',
    },
    {
      file: 'pages/LeadDetailPage.jsx',
      values: ['not-a-fit', 'reopen'],
      reason: 'the names of the dialogs and of their addresses',
    },
    {
      file: 'pages/LeadDetailPage.jsx',
      values: ['mailto:{}'],
      reason: 'the start of an address',
    },
    {
      file: 'pages/ContactDetailPage.jsx',
      values: ['mailto:{}'],
      reason: 'the start of an address',
    },
    {
      file: 'pages/LeadConvertPage.jsx',
      values: ['account_choice', 'account_id', 'contact_choice', 'contact_id', 'opportunity.name', 'opportunity.expected_close_date', 'opportunity.amount', 'name', 'expected_close_date', 'amount'],
      reason: 'the technical names of the fields',
    },
    {
      file: 'pages/LeadConvertPage.jsx',
      values: ['convert-account-id', 'convert-contact-id', 'convert-opportunity-name', 'convert-expected-close-date', 'convert-amount'],
      reason: 'ids in the page',
    },
    {
      file: 'pages/LeadConvertPage.jsx',
      values: ['new', 'list', 'match-', 'existing'],
      reason: 'the values of the choices',
    },
    {
      file: 'pages/LeadConvertPage.jsx',
      values: ['waiting', 'loading', 'failed', 'refused', 'ready'],
      reason: 'the states of the Contact part',
    },
    {
      file: 'pages/LeadConvertPage.jsx',
      values: ['lead_already_converted', 'lead_reopen_before_convert'],
      reason: 'codes of errors, never shown',
    },
    {
      file: 'pages/LeadConvertPage.jsx',
      values: ['?account_id={}'],
      reason: 'a part of an address',
    },
    {
      file: 'components/ActivitiesSection.jsx',
      values: ['heading', 'mark', 'delete', 'log', 'activity'],
      reason: 'the places that can get the focus, and data-button',
    },
    {
      file: 'components/ActivitiesSection.jsx',
      values: ['{}_id'],
      reason: 'the technical name of a field',
    },
    {
      file: 'components/VisitSummary.jsx',
      values: ['{}_id'],
      reason: 'the technical name of a field',
    },
    {
      file: 'components/ActivitiesSection.jsx',
      values: ['nearest'],
      reason: 'a fixed word of the browser for scrolling',
    },
    {
      file: 'pages/HomePage.jsx',
      values: ['mark', 'row', 'lost'],
      reason: 'the places that can get the focus, and data-button',
    },
    { file: 'pages/HomePage.jsx', values: ['nearest'], reason: 'a fixed word of the browser for scrolling' },
    { file: 'pages/HomePage.jsx', values: ['follow-up-{}'], reason: 'an id in the page' },
    {
      file: 'pages/ActivitiesPage.jsx',
      values: ['all', 'mine', 'type', 'after'],
      reason: 'the filters and the place in the list, in the address of the request',
    },
    {
      file: 'components/ActivityForm.jsx',
      values: ['type', 'activity_date', 'text', 'next_action', 'due_date'],
      reason: 'the technical names of the fields',
    },
    {
      file: 'components/ActivityForm.jsx',
      values: ['nearest'],
      reason: 'a fixed word of the browser for scrolling',
    },
    {
      file: 'pages/OpportunityBoardPage.jsx',
      values: ['all', 'mine'],
      reason: 'the views in the address of the request',
    },
    {
      file: 'pages/OpportunityBoardPage.jsx',
      values: ['board'],
      reason: 'the name of the page in the kept values, never shown',
    },
    {
      file: 'pages/OpportunityBoardPage.jsx',
      values: ['New'],
      reason: 'the stored stage that a phone shows first',
    },
    {
      file: 'pages/OpportunityBoardPage.jsx',
      values: ['not_found', 'already_closed', 'already_won', 'already_lost', 'already_open', 'reopen_before_won', 'reopen_before_lost'],
      reason: 'codes of errors, never shown',
    },
    {
      file: 'pages/OpportunityBoardPage.jsx',
      values: ['application/x-tecnos-opportunity', 'move'],
      reason: 'fixed words of drag and drop',
    },
    {
      file: 'pages/OpportunityBoardPage.jsx',
      values: ['nearest'],
      reason: 'a fixed word of the browser for scrolling',
    },
    {
      file: 'pages/OpportunityBoardPage.jsx',
      values: ['--board-message-space', '{}px'],
      reason: 'a name and a value of the styles',
    },
    {
      file: 'pages/OpportunityBoardPage.jsx',
      values: ['lost', 'reopen'],
      reason: 'the names of the dialogs and of their addresses',
    },
    {
      file: 'pages/OpportunityDetailPage.jsx',
      values: ['lost', 'reopen'],
      reason: 'the names of the dialogs and of their addresses',
    },
    {
      file: 'pages/OpportunityFormPage.jsx',
      values: ['name', 'amount', 'expected_close_date', 'description'],
      reason: 'the technical names of the fields',
    },
    {
      file: 'pages/OpportunityFormPage.jsx',
      values: ['not-available'],
      reason: 'the value of the entry "Account not available", never sent',
    },
    {
      file: 'pages/OpportunityFormPage.jsx',
      values: ['already_closed', 'reopened_by_someone_else'],
      reason: 'codes of errors, never shown',
    },
    {
      file: 'pages/OpportunityFormPage.jsx',
      values: ['accountId'],
      reason: 'a part of an address',
    },
    {
      file: 'pages/OpportunityFormPage.jsx',
      values: ['new-{}'],
      reason: 'the key of a new form',
    },
    {
      file: 'pages/OpportunityFormPage.jsx',
      values: ['New'],
      reason: 'the stored stage of a new Opportunity',
    },
  ],

  // Values shown without t, tm or tw: { file, expression, reason }.
  shown: [
    { file: 'components/Header.jsx', expression: 'menuLabel', reason: 'Layout.jsx translates it' },
    { file: 'components/SearchBox.jsx', expression: 'label', reason: 'the calling page translates it' },
    { file: 'components/OwnerSelect.jsx', expression: 'o.label', reason: 'the name of a user, as typed (FR-014)' },
    { file: 'pages/MyPasswordPage.jsx', expression: 'label', reason: 'MyPasswordPage translates it' },
    { file: 'pages/UserFormPage.jsx', expression: 'label', reason: 'NewUser and EditUser translate it' },
    {
      file: 'pages/UserFormPage.jsx',
      expression: "tw('roles', option.name)",
      reason: 'the name of a role from the server, not a typed name',
    },
    { file: 'pages/UserFormPage.jsx', expression: 'beforeStatus', reason: 'a part of a sentence that went through t' },
    { file: 'pages/UserFormPage.jsx', expression: 'afterStatus', reason: 'a part of a sentence that went through t' },
    { file: 'pages/AccessOverviewPage.jsx', expression: 'title', reason: 'Teams translates it' },
    { file: 'components/ActionDialog.jsx', expression: 'title', reason: 'the calling dialog translates it' },
    { file: 'components/ActionDialog.jsx', expression: 'confirmLabel', reason: 'the calling dialog translates it' },
    {
      file: 'components/ActionDialog.jsx',
      expression: 'children({ fieldErrors, busy })',
      reason: 'checked where it is written, in the calling dialog',
    },
    {
      file: 'components/DuplicateWarning.jsx',
      expression: 'record.name',
      reason: 'the name of an Account, typed (FR-012)',
    },
    {
      file: 'components/DuplicateWarning.jsx',
      expression: 'record.account.name',
      reason: 'the name of an Account, typed (FR-012)',
    },
    { file: 'pages/AccountsPage.jsx', expression: 'a.name', reason: 'typed (FR-012)' },
    { file: 'pages/AccountsPage.jsx', expression: 'a.city', reason: 'typed (FR-012)' },
    { file: 'pages/AccountFormPage.jsx', expression: 'label', reason: 'AccountForm translates it' },
    { file: 'pages/AccountFormPage.jsx', expression: 'hint', reason: 'AccountForm translates it' },
    { file: 'pages/AccountDetailPage.jsx', expression: 'account.name', reason: 'typed (FR-012)' },
    { file: 'pages/AccountDetailPage.jsx', expression: 'account.website', reason: 'typed (FR-012)' },
    { file: 'pages/AccountDetailPage.jsx', expression: 'account.description', reason: 'typed (FR-012)' },
    {
      file: 'pages/AccountDetailPage.jsx',
      expression: 'o.name',
      reason: 'the name of an Opportunity, typed (FR-012)',
    },
    { file: 'pages/AccountDetailPage.jsx', expression: 'label', reason: 'a text of Detail: the page translates it' },
    {
      file: 'pages/AccountDetailPage.jsx',
      expression: 'value',
      reason: 'a value of Detail: checked where the page gives it',
    },
    { file: 'pages/ContactDetailPage.jsx', expression: 'label', reason: 'a text of Detail: the page translates it' },
    {
      file: 'pages/ContactDetailPage.jsx',
      expression: 'value',
      reason: 'a value of Detail: checked where the page gives it',
    },
    { file: 'pages/LeadDetailPage.jsx', expression: 'label', reason: 'a text of Detail: the page translates it' },
    {
      file: 'pages/LeadDetailPage.jsx',
      expression: 'value',
      reason: 'a value of Detail: checked where the page gives it',
    },
    ...['street', 'city', 'prefecture_state', 'postal_code', 'country'].map((field) => ({
      file: 'pages/AccountDetailPage.jsx',
      expression: `account.${field}`,
      reason: 'typed (FR-012), given to Detail',
    })),
    ...['first_name', 'last_name'].map((field) => ({
      file: 'pages/ContactDetailPage.jsx',
      expression: `contact.${field}`,
      reason: 'typed (FR-012), given to Detail alone, so there is no order of names',
    })),
    { file: 'pages/OpportunityDetailPage.jsx', expression: 'o.probability', reason: 'a number, given to Detail' },
    {
      file: 'pages/UserFormPage.jsx',
      expression: 't(notice.message, notice.values)',
      reason: 'a text of the page kept with its values, because tm fills no name (research.md §2)',
    },
    {
      file: 'pages/ContactsPage.jsx',
      expression: 'c.account.name',
      reason: 'the name of an Account, typed (FR-012)',
    },
    { file: 'pages/ContactFormPage.jsx', expression: 'label', reason: 'ContactForm translates it' },
    { file: 'pages/ContactFormPage.jsx', expression: 'a.name', reason: 'the name of an Account, typed (FR-012)' },
    {
      file: 'pages/ContactDetailPage.jsx',
      expression: 'contact.account.name',
      reason: 'the name of an Account, typed (FR-012)',
    },
    { file: 'pages/LeadFormPage.jsx', expression: 'label', reason: 'LeadForm translates it' },
    { file: 'pages/LeadDetailPage.jsx', expression: 'lead.description', reason: 'typed (FR-012)' },
    { file: 'pages/LeadDetailPage.jsx', expression: 'lead.not_a_fit_note', reason: 'typed (FR-012)' },
    {
      file: 'pages/LeadDetailPage.jsx',
      expression: 'link.name',
      reason: 'the name of an Account or an Opportunity, typed (FR-012)',
    },
    {
      file: 'components/ContactLink.jsx',
      expression: 'link.name',
      reason: 'the name of a Contact as the server sends it: English, or Japanese after a failed request (FR-014b)',
    },
    { file: 'pages/LeadConvertPage.jsx', expression: 'match.name', reason: 'the name of an Account, typed (FR-012)' },
    { file: 'pages/LeadConvertPage.jsx', expression: 'a.name', reason: 'the name of an Account, typed (FR-012)' },
    {
      file: 'pages/LeadConvertPage.jsx',
      expression: 'c.account.name',
      reason: 'the name of an Account, typed (FR-012)',
    },
    {
      file: 'components/ActivityCard.jsx',
      expression: 'activity.record.name',
      reason: 'the name of an Account or an Opportunity, typed (FR-012)',
    },
    {
      file: 'components/ActivityCard.jsx',
      expression: 'activity.text',
      reason: 'typed (FR-012)',
    },
    {
      file: 'components/ActivityCard.jsx',
      expression: 'activity.next_action',
      reason: 'typed (FR-012)',
    },
    { file: 'pages/HomePage.jsx', expression: 'heading', reason: 'HomePage translates it' },
    { file: 'pages/HomePage.jsx', expression: 'emptyText', reason: 'HomePage translates it' },
    { file: 'pages/HomePage.jsx', expression: 'count', reason: 'a number' },
    { file: 'pages/HomePage.jsx', expression: 'followUp.next_action', reason: 'typed (FR-012)' },
    {
      file: 'pages/HomePage.jsx',
      expression: 'followUp.record.name',
      reason: 'the name of an Account or an Opportunity, typed (FR-012)',
    },
    { file: 'pages/HomePage.jsx', expression: 'deal.name', reason: 'the name of an Opportunity, typed (FR-012)' },
    { file: 'pages/HomePage.jsx', expression: 'account.name', reason: 'the name of an Account, typed (FR-012)' },
    {
      file: 'components/QuietPanel.jsx',
      expression: 'deal.name',
      reason: 'the name of an Opportunity, typed (FR-012)',
    },
    ...['situation', 'last_events', 'suggestions'].map((part) => ({
      file: 'components/VisitSummary.jsx',
      expression: `summary.${part}`,
      reason: 'written by the AI; it stays in the language of the click (008 FR-039, D11)',
    })),
    {
      file: 'components/VisitSummary.jsx',
      expression: 'action.next_action',
      reason: 'a next action, typed by a user, never translated (008 FR-039, D22)',
    },
    {
      file: 'components/VisitSummary.jsx',
      expression: 'action.opportunity',
      reason: 'the name of an Opportunity, typed (FR-012), at an open next action of an Account (008 FR-046)',
    },
    {
      file: 'pages/OpportunitiesPage.jsx',
      expression: 'o.name',
      reason: 'the name of an Opportunity, typed (FR-012)',
    },
    {
      file: 'pages/OpportunitiesPage.jsx',
      expression: 'o.account.name',
      reason: 'the name of an Account, typed (FR-012)',
    },
    { file: 'components/OpportunityFilters.jsx', expression: 'label', reason: 'OpportunityFilters translates it' },
    { file: 'components/OpportunityFilters.jsx', expression: 'all', reason: 'OpportunityFilters translates it' },
    {
      file: 'components/OpportunityFilters.jsx',
      expression: 'choice.name',
      reason: 'the name of an owner (FR-014) or an Account (FR-012), as typed',
    },
    {
      file: 'pages/OpportunityFormPage.jsx',
      expression: 'a.label',
      reason: 'the name of an Account, typed; only "Account not available" goes through t, where the choices are made',
    },
    {
      file: 'pages/OpportunityDetailPage.jsx',
      expression: 'o.name',
      reason: 'the name of an Opportunity, typed (FR-012)',
    },
    {
      file: 'pages/OpportunityDetailPage.jsx',
      expression: 'o.account.name',
      reason: 'the name of an Account, typed (FR-012)',
    },
    {
      file: 'pages/OpportunityDetailPage.jsx',
      expression: 'o.lost_note',
      reason: 'typed (FR-012)',
    },
    {
      file: 'pages/OpportunityDetailPage.jsx',
      expression: 'o.description',
      reason: 'typed (FR-012)',
    },
    {
      file: 'pages/OpportunityDetailPage.jsx',
      expression: 'label',
      reason: 'a text of Detail: the page translates it',
    },
    {
      file: 'pages/OpportunityDetailPage.jsx',
      expression: 'value',
      reason: 'a value of Detail: checked where the page gives it',
    },
    {
      file: 'pages/OpportunityBoardPage.jsx',
      expression: 'card.name',
      reason: 'the name of an Opportunity, typed (FR-012)',
    },
    {
      file: 'pages/OpportunityBoardPage.jsx',
      expression: 'card.account.name',
      reason: 'the name of an Account, typed (FR-012)',
    },
    {
      file: 'pages/OpportunityBoardPage.jsx',
      expression: 'c.count',
      reason: 'a number',
    },
    {
      file: 'pages/OpportunityBoardPage.jsx',
      expression: 'column.probability',
      reason: 'a number',
    },
  ],
}

// ---------------------------------------------------------------------------------------------------------------
// Reading the code

const LETTER = /\p{L}/u
const PLACE = /\{(\w+)\}/g
const JAPANESE = /[\u3040-\u30ff\u3400-\u9fff]/

const isString = (node) => node?.type === 'Literal' && typeof node.value === 'string'
const isFunction = (node) => /^(ArrowFunctionExpression|FunctionExpression|FunctionDeclaration)$/.test(node?.type)
const placesOf = (text) => [...text.matchAll(PLACE)].map((match) => match[1]).sort()
const oneLine = (text) => text.replace(/\s+/g, ' ').trim()

function childrenOf(node) {
  return Object.values(node)
    .flat()
    .filter((value) => value && typeof value === 'object' && typeof value.type === 'string')
}

function walk(node, visitor) {
  visitor(node)
  for (const child of childrenOf(node)) walk(child, visitor)
}

// The names a pattern declares: x, { a, b: c }, [d], ...rest.
function namesIn(pattern) {
  if (!pattern) return []
  if (pattern.type === 'Identifier') return [pattern.name]
  if (pattern.type === 'Property') return namesIn(pattern.value)
  if (pattern.type === 'AssignmentPattern') return namesIn(pattern.left)
  return childrenOf(pattern).flatMap(namesIn)
}

// The name of a field: x.name, x['name'].
const fieldOf = (node) => node.property.name ?? node.property.value

// The message of one field in an object with errors: fields.email, x.fieldErrors?.phone, rowErrors[id].
function isFieldMessage(node) {
  if (node?.type === 'ChainExpression') return isFieldMessage(node.expression)
  if (node?.type !== 'MemberExpression' || (!node.computed && node.property.name === 'length')) return false
  return ERRORS_NAME.test(node.object.name ?? node.object.property?.name ?? '')
}

// Something a user typed: c.name, personName(c), and a call on it such as c.name.trim().
function isTyped(node) {
  switch (node?.type) {
    case 'ChainExpression':
      return isTyped(node.expression)
    case 'Identifier':
      return NEVER_TRANSLATED.has(node.name)
    case 'MemberExpression':
      return NEVER_TRANSLATED.has(fieldOf(node)) || (node.computed && isTyped(node.object))
    case 'CallExpression':
      if (TYPED_NAME_FUNCTIONS.has(node.callee.name ?? node.callee.property?.name)) return true
      return node.callee.type === 'MemberExpression' && isTyped(node.callee.object)
    case 'LogicalExpression':
      return isTyped(node.left) || isTyped(node.right)
    default:
      return false
  }
}

// The code of one file, with what the rules need to know about it. The proof checks the same files hundreds of times,
// so the same code is read only once; no rule changes the result.
const alreadyRead = new Map() // file name and code -> the result

function readFile(file, source) {
  const key = `${file}\n${source}`
  if (!alreadyRead.has(key)) alreadyRead.set(key, parseFile(file, source))
  return alreadyRead.get(key)
}

function parseFile(file, source) {
  const { program, errors } = parseSync(file, source, { preserveParens: false })
  if (errors.length > 0) throw new Error(`${file} cannot be read: ${errors[0].message}`)
  const declared = new Map() // name -> how often it is declared in the file
  const constants = new Map() // name -> what a `const name = ...` holds
  const holds = new Map() // name -> what EVERY `const name = ...` of the file holds, e.g. two functions with a `body`
  const imports = new Map() // name -> { from, imported }
  const functions = new Map() // name -> the function declared with it
  const count = (name) => declared.set(name, (declared.get(name) ?? 0) + 1)
  walk(program, (node) => {
    if (node.type === 'VariableDeclaration') {
      for (const { id, init } of node.declarations) {
        namesIn(id).forEach(count)
        if (node.kind === 'const' && id.type === 'Identifier' && init) {
          constants.set(id.name, init)
          holds.set(id.name, [...(holds.get(id.name) ?? []), init])
        }
      }
    } else if (isFunction(node)) {
      if (node.id) {
        count(node.id.name)
        functions.set(node.id.name, node)
      }
      node.params.flatMap(namesIn).forEach(count)
    } else if (node.type === 'ImportDeclaration') {
      const from = node.source.value.startsWith('.')
        ? path.posix.join(path.posix.dirname(file), node.source.value)
        : node.source.value
      for (const specifier of node.specifiers) {
        count(specifier.local.name)
        imports.set(specifier.local.name, { from, imported: specifier.imported?.name ?? 'default' })
      }
    }
  })
  return { file, source, program, declared, constants, holds, imports, functions }
}

const isMark = (node) =>
  node?.type === 'CallExpression' && node.callee.name === 'mark' && isString(node.arguments[0])

// ---------------------------------------------------------------------------------------------------------------
// The rules for one file

function checkFile(info, { files, ja, config, uses }) {
  const { file, source, program, declared, constants, holds, imports, functions } = info
  const findings = []
  const sourceOf = (node) => oneLine(source.slice(node.start, node.end))
  const report = (node, problem) => {
    const line = source.slice(0, node.start).split('\n').length
    if (findings.some((finding) => finding.line === line && finding.problem === problem)) return
    findings.push({ file, line, problem })
  }
  const inTexts = (text) => Boolean(ja.texts[text])
  const inServer = (text) => Boolean(ja.server[text])

  // The text of a marked constant, also of an imported one; null when the name is not one.
  function markedText(name) {
    if (declared.get(name) !== 1) return null
    const imported = imports.get(name)
    const init = imported
      ? files.get(imported.from)?.constants.get(imported.imported)
      : constants.get(name)
    return isMark(init) ? init.arguments[0].value : null
  }

  // Is there an exception of this kind for this file? It is noted as used.
  function excepted(list, matches) {
    const entry = list.find((item) => item.file === file && matches(item))
    if (entry) uses.exceptions.add(entry)
    return Boolean(entry)
  }

  // A text in the code that went through none of the functions.
  function plainText(node, text, { notShown, shown }) {
    if (!LETTER.test(text)) return
    if (notShown) {
      uses.places.add(notShown)
      return
    }
    if (excepted(config.texts, (item) => item.text === text)) return
    if (!shown) {
      if (/^\.{0,2}\/\S*$/.test(text)) return // a path
      if (excepted(config.values, (item) => item.values.includes(text))) {
        uses.values.add(`${file}: ${text}`)
        return
      }
    }
    report(node, `text without t, tm, tw or mark: ${text}`)
  }

  // ---- t, tm, tw, mark

  function useText(node, name, text) {
    if (!uses.texts.has(text)) uses.texts.set(text, new Set())
    uses.texts.get(text).add(file)
    if (inTexts(text)) return
    if (name === 't' && inServer(text)) report(node, `a message of the server: use tm, not t: ${text}`)
    else if (name === 't' || !inServer(text)) report(node, `no Japanese: ${text}`)
  }

  function checkPlaces(node, text, values) {
    const places = placesOf(text)
    const plainObject = values?.type === 'ObjectExpression' && values.properties.every((p) => p.type === 'Property')
    if (values && !plainObject) return report(node, `the values are not a plain { ... }: ${text}`)
    const given = values ? values.properties.map((p) => p.key.name ?? p.key.value).sort() : []
    if (places.join() !== given.join() && !excepted(config.texts, (item) => item.text === text)) {
      report(node, `the places and the values differ: ${text}`)
    }
  }

  // The first argument of t and tm, the second one of tw, the only one of mark.
  function translated(node, name, call, use) {
    if (node?.type === 'ConditionalExpression') {
      visit(node.test)
      translated(node.consequent, name, call, use)
      translated(node.alternate, name, call, use)
    } else if (node?.type === 'LogicalExpression') {
      translated(node.left, name, call, use)
      translated(node.right, name, call, use)
    } else if (isString(node)) {
      use(node, node.value)
    } else if (!node || /^(TemplateLiteral|BinaryExpression)$/.test(node.type) || name === 'mark') {
      report(call, `${name} needs one whole text, never a joined one: ${sourceOf(call)}`)
    } else {
      const inner = node.type === 'ChainExpression' ? node.expression : node
      const field = inner.type === 'MemberExpression' ? fieldOf(inner) : inner.name
      const marked = inner.type === 'Identifier' ? markedText(inner.name) : null
      const allowed = () => excepted(config.shown, (item) => item.expression === sourceOf(call))
      if (isFieldMessage(inner) || (marked === null && MESSAGE_NAME.test(field ?? ''))) {
        if (name !== 'tm' && !allowed()) report(call, `a message needs tm: ${sourceOf(call)}`)
      } else if (isTyped(inner) && !allowed()) {
        report(call, `can be something a user typed, never translate it: ${sourceOf(call)}`)
      }
      if (marked !== null && name !== 'tw') useText(call, name, marked)
      visit(inner)
    }
  }

  function translateCall(call) {
    const name = call.callee.name
    const [first, second] = call.arguments
    if (!imports.has(name === 'mark' ? 'mark' : 'useLanguage')) {
      report(call, `${name} is not the one of i18n: ${sourceOf(call)}`)
    }
    if (name === 'tw') {
      if (!isString(first)) return report(call, `tw needs the name of the list as a text: ${sourceOf(call)}`)
      const context = ja.contexts[first.value]
      const group = ja.lists[first.value] ?? context
      if (!group) return report(call, `no such list or context: ${first.value}`)
      return translated(second, name, call, (node, word) => {
        if (context) uses.contexts.add(`${first.value}: ${word}`)
        if (!group[word]) report(node, `no Japanese in ${first.value}: ${word}`)
      })
    }
    translated(first, name, call, (node, text) => {
      useText(node, name, text)
      if (name === 't') checkPlaces(node, text, second)
    })
    if (second) visit(second)
  }

  // ---- Values that are shown

  // The results of a function, for example of the one given to map().
  function resultsOf(fn) {
    if (fn.body.type !== 'BlockStatement') return [fn.body]
    const results = []
    const search = (node) => {
      if (isFunction(node)) return
      if (node.type === 'ReturnStatement') results.push(node.argument)
      childrenOf(node).forEach(search)
    }
    search(fn.body)
    return results
  }

  // Every value inside a shown expression goes through t, tm or tw, or has an exception. The texts written
  // directly in it are found by visit(); in a constant that is looked up, they are checked here.
  function checkShown(node, lookedUp = []) {
    const next = (inner) => checkShown(inner, lookedUp)
    if (!node) return
    switch (node.type) {
      case 'Literal':
        if (lookedUp.length > 0 && isString(node)) plainText(node, node.value, { shown: true })
        return
      case 'JSXElement': // its children are visited anyway
      case 'JSXFragment':
      case 'JSXEmptyExpression':
      case 'UnaryExpression': // !x: never shown
        return
      case 'TemplateLiteral':
        return node.expressions.forEach(next)
      case 'ConditionalExpression':
        next(node.consequent)
        return next(node.alternate)
      case 'LogicalExpression':
        if (node.operator !== '&&') next(node.left)
        return next(node.right)
      case 'BinaryExpression':
        if (node.operator !== '+') return // a number or yes / no
        next(node.left)
        return next(node.right)
      case 'ChainExpression':
        return next(node.expression)
      case 'ArrowFunctionExpression': // given as children, e.g. to ActionDialog: what it returns is shown
        return resultsOf(node).forEach(next)
      default:
    }
    if (excepted(config.shown, (item) => item.expression === sourceOf(node))) return
    if (node.type === 'CallExpression') {
      const name = node.callee.name ?? node.callee.property?.name
      if (node.callee.type === 'Identifier' && ['t', 'tm', 'tw'].includes(name)) return
      if (Object.hasOwn(SAFE_FUNCTIONS, name)) return
      if (name === 'map' && isFunction(node.arguments[0])) return resultsOf(node.arguments[0]).forEach(next)
      // A function declared only once in this file: what it returns counts.
      if (node.callee.type === 'Identifier' && declared.get(name) === 1 && functions.has(name)) {
        if (lookedUp.includes(name)) return
        return resultsOf(functions.get(name)).forEach((result) => checkShown(result, [...lookedUp, name]))
      }
    }
    if (isFieldMessage(node)) return report(node, `a message shown without tm: ${sourceOf(node)}`)
    if (node.type === 'MemberExpression' && !node.computed) {
      const field = node.property.name
      if (Object.hasOwn(TYPED_FIELDS, field)) return
      if (field === 'message') return report(node, `a message shown without tm: ${sourceOf(node)}`)
      if (FIXED_LIST_FIELDS.has(field)) {
        return report(node, `a word of a fixed list shown without tw: ${sourceOf(node)}`)
      }
    }
    if (node.type === 'Identifier') {
      const { name } = node
      if (name === 'undefined' || name === 'children') return
      if (markedText(name) !== null) return report(node, `a marked constant shown without t or tm: ${name}`)
      // A constant that is declared only once in the file: what it holds counts.
      if (declared.get(name) === 1 && constants.has(name) && !lookedUp.includes(name)) {
        return checkShown(constants.get(name), [...lookedUp, name])
      }
    }
    report(node, `a value shown without t, tm or tw: ${sourceOf(node)}`)
  }

  // A place that a user reads.
  function shownPlace(node) {
    checkShown(node)
    visit(node, { shown: true })
  }

  // ---- Every node of the file

  // Does this part of the code (not a function inside it) call t, tm or tw?
  function hasTranslation(node) {
    if (isFunction(node)) return false
    if (node.type === 'CallExpression' && ['t', 'tm', 'tw'].includes(node.callee.name)) return true
    return childrenOf(node).some(hasTranslation)
  }

  // Is a translated word in this value? Also inside a constant, such as the `body` of a request; when the
  // file has several with this name, each one counts. A function inside counts only with `functions`.
  function isTranslated(node, { functions = false, lookedUp = [] } = {}) {
    const next = (inner, names = lookedUp) => isTranslated(inner, { functions, lookedUp: names })
    if (isFunction(node)) return functions && next(node.body)
    switch (node.type) {
      case 'Identifier':
        return (
          !lookedUp.includes(node.name) &&
          (holds.get(node.name) ?? []).some((held) => next(held, [...lookedUp, node.name]))
        )
      case 'Property':
        return next(node.value)
      case 'MemberExpression': // link.to: another field of `link` may be translated
        return node.object.type !== 'Identifier' && next(node.object)
      case 'CallExpression':
        if (['t', 'tm', 'tw'].includes(node.callee.name)) return true
        return [node.callee, ...node.arguments].some((part) => next(part))
      default:
        return childrenOf(node).some((child) => next(child))
    }
  }

  // The name of a call as the lists of exceptions write it: "api.get", "navigate", "getElementById".
  function callName(callee) {
    const whole = sourceOf(callee)
    if (Object.hasOwn(NOT_SHOWN_FIRST_ARGUMENTS, whole)) return whole
    return callee.type === 'MemberExpression' ? callee.property.name : callee.name
  }

  // where: { shown } = a place that a user reads; { notShown } = the name of an exception by place.
  function visit(node, where = {}) {
    if (!node) return
    const inside = (inner) => visit(inner, where)
    switch (node.type) {
      case 'ImportDeclaration':
      case 'ExportAllDeclaration':
        return
      case 'Literal':
        if (isString(node)) plainText(node, node.value, where)
        return
      case 'TemplateLiteral': {
        const whole = node.quasis.map((part) => part.value.cooked).join('{}')
        if (LETTER.test(whole.replaceAll('{}', ''))) plainText(node, whole, where)
        return node.expressions.forEach(inside)
      }
      case 'ConditionalExpression':
        visit(node.test)
        inside(node.consequent)
        return inside(node.alternate)
      case 'LogicalExpression':
        inside(node.left)
        return inside(node.right)
      case 'BinaryExpression':
        if (/^[!=]==?$/.test(node.operator)) {
          // Compared with a stored value: never shown.
          if ([node.left, node.right].some((side) => isTranslated(side))) {
            report(node, `a comparison needs the stored value, never t, tm or tw: ${sourceOf(node)}`)
          }
          return [node.left, node.right].filter((side) => !isString(side)).forEach((side) => visit(side))
        }
        inside(node.left)
        return inside(node.right)
      case 'SwitchCase':
        if (!isString(node.test)) visit(node.test)
        return node.consequent.forEach((statement) => visit(statement))
      case 'Property':
        if (node.computed) visit(node.key)
        return visit(node.value, { notShown: where.notShown })
      case 'MemberExpression':
        visit(node.object, { notShown: where.notShown })
        if (node.computed && !isString(node.property)) visit(node.property)
        return
      case 'AssignmentExpression':
        visit(node.left)
        return sourceOf(node.left) === 'document.title' ? shownPlace(node.right) : visit(node.right)
      case 'NewExpression':
      case 'CallExpression':
        return visitCall(node, where)
      case 'JSXText':
        return plainText(node, oneLine(node.value), { shown: true })
      case 'JSXElement':
      case 'JSXFragment':
        node.openingElement?.attributes.forEach((attribute) => visitAttribute(attribute, node.openingElement.name.name))
        return node.children.forEach((child) =>
          child.type === 'JSXExpressionContainer' ? shownPlace(child.expression) : visit(child),
        )
      default:
        // A function or a statement starts again; only the parts of one value keep `notShown`.
        childrenOf(node).forEach((child) =>
          visit(child, isFunction(node) ? {} : { notShown: where.notShown }),
        )
    }
  }

  function visitCall(node, where) {
    if (node.callee.type === 'Identifier' && ['t', 'tm', 'tw', 'mark'].includes(node.callee.name)) {
      return translateCall(node)
    }
    const name = callName(node.callee)
    visit(node.callee, { notShown: where.notShown })
    if (/^(confirm|alert|prompt)$/.test(name)) return node.arguments.forEach(shownPlace)
    if (/^(set[A-Z]\w*|goToLogin)$/.test(name) && node.arguments.some(hasTranslation)) {
      report(node, `the state and the storage keep English: use mark, and t or tm where it is shown: ${sourceOf(node)}`)
    }
    if (REQUESTS.has(name) && node.arguments.some((argument) => isTranslated(argument))) {
      report(node, `a request keeps English, never t, tm or tw: ${sourceOf(node)}`)
    }
    if (name === 'useState' && node.arguments[0] && isTranslated(node.arguments[0], { functions: true })) {
      report(node, `the state keeps English: use mark, and t or tm where it is shown: ${sourceOf(node)}`)
    }
    node.arguments.forEach((argument, index) => {
      const firstOf = index === 0 && Object.hasOwn(NOT_SHOWN_FIRST_ARGUMENTS, name)
      visit(argument, { notShown: firstOf ? name : where.notShown })
    })
  }

  // Is there a sentence for this link back?
  function checkBackLabel(attribute, value) {
    if (!isString(value)) {
      return report(attribute, `backLabel must be a plain text: ${value ? sourceOf(value) : sourceOf(attribute)}`)
    }
    const sentences = files.get(BACK_FILE)?.constants.get(BACK_CONSTANT)?.properties ?? []
    if (!sentences.some(({ key }) => (key.name ?? key.value) === value.value)) {
      report(attribute, `no sentence in ${BACK_CONSTANT} (NoPermission.jsx) for backLabel: ${value.value}`)
    }
  }

  function visitAttribute(attribute, element) {
    if (attribute.type === 'JSXSpreadAttribute') return visit(attribute.argument)
    const { name } = attribute.name
    const value = attribute.value?.type === 'JSXExpressionContainer' ? attribute.value.expression : attribute.value
    if (TEXT_ATTRIBUTES.has(name) || (name === 'value' && element === SHOWS_ITS_VALUE)) return shownPlace(value)
    if (name === 'value' && FORM_FIELDS.has(element) && value && isTranslated(value)) {
      report(attribute, `the value of <${element}> keeps English, never t, tm or tw: ${sourceOf(value)}`)
    }
    if (name === 'backLabel') checkBackLabel(attribute, value)
    visit(value, { notShown: Object.hasOwn(NOT_SHOWN_ATTRIBUTES, name) ? name : undefined })
  }

  visit(program)
  for (const { imported } of imports.values()) {
    if (ONLY_FOR_LANGUAGE_FILE.has(imported) && file !== LANGUAGE_FILE) {
      findings.push({ file, line: 1, problem: `imports ${imported} directly: take it from useLanguage()` })
    }
  }
  return findings
}

// ---------------------------------------------------------------------------------------------------------------
// The rules for ja.json

const SECTIONS = ['texts', 'server', 'labels', 'lists', 'contexts', 'technical']

function checkDictionary(raw, ja) {
  const problems = []
  if (Object.keys(ja).join() !== SECTIONS.join()) problems.push(`the sections must be: ${SECTIONS.join(', ')}`)
  // JSON.parse keeps only the last of two equal keys, so the file is also read as code.
  walk(parseSync('ja.js', `export default ${raw}`).program, (node) => {
    if (node.type !== 'ObjectExpression') return
    const keys = node.properties.map((property) => property.key.value)
    for (const key of new Set(keys.filter((k, i) => keys.indexOf(k) !== i))) problems.push(`twice: ${key}`)
  })
  const groups = [ja.texts, ja.server, ja.labels, ...Object.values(ja.lists), ...Object.values(ja.contexts)]
  for (const [english, japanese] of groups.flatMap(Object.entries)) {
    if (typeof japanese !== 'string' || !japanese.trim()) {
      problems.push(`no Japanese: ${english}`)
      continue
    }
    if (placesOf(english).join() !== placesOf(japanese).join()) problems.push(`other places in Japanese: ${english}`)
    const word = FORBIDDEN_WORDS.find((forbidden) => japanese.includes(forbidden))
    if (word) problems.push(`the word ${word} is not used (FR-017): ${english}`)
    if (!JAPANESE.test(japanese) && !SAME_IN_JAPANESE.has(english)) problems.push(`not Japanese: ${english}`)
  }
  for (const text of Object.keys(ja.texts)) {
    if (Object.hasOwn(ja.server, text)) problems.push(`in "texts" and in "server": ${text}`)
  }
  return problems.map((problem) => ({ file: 'i18n/ja.json', problem }))
}

// ---------------------------------------------------------------------------------------------------------------
// The whole check. `sources`: file name -> code. Nothing is read or written here, so the proof can use it.

export function check({ sources, css = '', raw, config }) {
  const ja = JSON.parse(raw)
  const files = new Map(Object.entries(sources).map(([file, source]) => [file, readFile(file, source)]))
  const uses = {
    texts: new Map(), // text -> the files with t or mark
    contexts: new Set(),
    exceptions: new Set(),
    values: new Set(),
    places: new Set(),
  }
  const errors = checkDictionary(raw, ja)

  for (const info of files.values()) errors.push(...checkFile(info, { files, ja, config, uses }))
  for (const [, text] of css.matchAll(/content:\s*["']([^"']*)["']/g)) {
    if (LETTER.test(text)) errors.push({ file: 'styles.css', problem: `text in the styles: ${text}` })
  }

  // Nothing is left over: entries and exceptions that nothing uses.
  for (const text of Object.keys(ja.texts)) {
    if (!uses.texts.has(text)) errors.push({ file: 'i18n/ja.json', problem: `nobody uses: ${text}` })
  }
  for (const [context, words] of Object.entries(ja.contexts)) {
    for (const word of Object.keys(words)) {
      if (!uses.contexts.has(`${context}: ${word}`)) {
        errors.push({ file: 'i18n/ja.json', problem: `nobody uses, in ${context}: ${word}` })
      }
    }
  }
  for (const entry of [...config.texts, ...config.values, ...config.shown]) {
    const what = entry.text ?? entry.expression ?? entry.values.join(', ')
    if (!entry.reason) errors.push({ file: entry.file, problem: `exception without a reason: ${what}` })
    if (!uses.exceptions.has(entry)) errors.push({ file: entry.file, problem: `exception that nothing needs: ${what}` })
    for (const value of entry.values ?? []) {
      if (!uses.values.has(`${entry.file}: ${value}`)) {
        errors.push({ file: entry.file, problem: `exception that nothing needs: ${value}` })
      }
    }
  }
  return { errors, uses, ja, files }
}

export function readProject() {
  const names = readdirSync(SRC, { recursive: true }).map((name) => name.replaceAll('\\', '/'))
  const sources = Object.fromEntries(
    names
      .filter((name) => /\.jsx?$/.test(name))
      .sort()
      .map((name) => [name, readFileSync(path.join(SRC, name), 'utf8')]),
  )
  return {
    sources,
    css: readFileSync(path.join(SRC, 'styles.css'), 'utf8'),
    raw: readFileSync(JA_FILE, 'utf8'),
    config: CONFIG,
  }
}

// The exceptions by place that no code needs any more. Only for the real project, not for the small samples.
function unusedPlaces(uses) {
  return [...Object.keys(NOT_SHOWN_ATTRIBUTES), ...Object.keys(NOT_SHOWN_FIRST_ARGUMENTS)]
    .filter((name) => !uses.places.has(name))
    .map((name) => ({ file: 'scripts/texts.mjs', problem: `exception by place that nothing needs: ${name}` }))
}

export const show = ({ file, line, problem }) => `  ${file}${line ? `:${line}` : ''}  ${problem}`

// ---------------------------------------------------------------------------------------------------------------
// The list for the developer (FR-020)

export function wordList({ uses, ja }) {
  const cell = (text) => text.replaceAll('|', '\\|')
  const table = (rows, head = ['English', 'Japanese']) =>
    [head, head.map(() => '---'), ...rows.map((row) => row.map(cell))].map((row) => `| ${row.join(' | ')} |`).join('\n')
  const byFile = new Map()
  const several = []
  for (const [english, japanese] of Object.entries(ja.texts)) {
    const files = [...(uses.texts.get(english) ?? [])]
    if (files.length === 1) byFile.set(files[0], [...(byFile.get(files[0]) ?? []), [english, japanese]])
    else several.push([english, japanese])
  }
  const parts = [
    '# Word list: English and Japanese (015)',
    'Written by `npm run texts:list`. Never edit it by hand: corrections go into `frontend/src/i18n/ja.json`.',
    '## Texts by page',
    ...[...byFile].sort().flatMap(([file, rows]) => [`### ${file}`, table(rows)]),
    '## Texts on several pages',
    table(several),
    '## Messages of the server',
    table(Object.entries(ja.server)),
    '## Field labels in the message about the length',
    table(Object.entries(ja.labels)),
    '## Fixed lists',
    ...Object.entries(ja.lists).flatMap(([group, words]) => [`### ${group}`, table(Object.entries(words))]),
    '## The same English word with another meaning',
    ...Object.entries(ja.contexts).flatMap(([group, words]) => [`### ${group}`, table(Object.entries(words))]),
    '## Technical messages that stay English',
    table(Object.entries(ja.technical), ['English', 'Why no screen can cause it']),
  ]
  return `${parts.join('\n\n')}\n`
}

// ---------------------------------------------------------------------------------------------------------------
// The proof (SC-002, US5-2): the check names what is missing, and the translation follows its rules. Everything
// happens in memory.

const EMPTY_JA = { texts: {}, server: {}, labels: {}, lists: {}, contexts: {}, technical: {} }
const EMPTY_CONFIG = { texts: [], values: [], shown: [] }

const USE = "import { useLanguage } from './i18n/language.jsx'\nimport { mark } from './i18n/translate.js'\n"

// What the check says about small files. `body` is what a component shows.
function problemsOf({ body = 'null', before = '', others = {}, ja = {}, config = {}, css = '', raw }) {
  const source = `${USE}${before}\nexport default function A({ x, lead }) {\n  const { t, tm, tw } = useLanguage()\n  return ${body}\n}`
  return check({
    sources: { 'A.jsx': source, ...others },
    css,
    raw: raw ?? JSON.stringify({ ...EMPTY_JA, ...ja }),
    config: { ...EMPTY_CONFIG, ...config },
  }).errors.map(({ problem }) => problem)
}

const KNOWN = { ja: { texts: { Known: '既知' } } }
const DELETE = { ja: { texts: { 'Delete {name}?': '{name}を削除しますか？' } } }

// A page and the file with the sentences for its link back (`backLabel`).
const BACK = {
  ...KNOWN,
  others: {
    'components/NoPermission.jsx':
      "import { mark } from '../i18n/translate.js'\nexport const BACK_SENTENCES = { Home: mark('Known') }",
  },
}

// [what is forgotten, the sample, what the check must say]. Each sample has exactly this one problem.
const FORGOTTEN = [
  ['a text on the page', { body: '<p>Forgotten</p>' }, 'mark: Forgotten'],
  ['a text over two lines', { body: '<p>\n  Forgotten\n  text\n</p>' }, 'mark: Forgotten text'],
  ...['aria-label', 'title', 'placeholder', 'alt', 'data-label', 'label', 'empty'].map((name) => [
    `the attribute ${name}`,
    { body: `<X ${name}="Forgotten" />` },
    'mark: Forgotten',
  ]),
  ['a question of the browser', { before: "const ask = () => window.confirm('Forgotten')" }, 'mark: Forgotten'],
  ['the title of the page', { before: "document.title = 'Forgotten'" }, 'mark: Forgotten'],
  ['a constant', { before: "const A1 = 'Forgotten'" }, 'mark: Forgotten'],
  ['a helper file', { others: { 'b.js': "export const b = { label: 'Forgotten' }" } }, 'mark: Forgotten'],
  ['a text with ${...}', { before: 'const ask = (n) => window.confirm(`Forgotten ${n.company}?`)' }, 'mark: Forgotten {}?'],
  ['one of two texts', { body: "<p>{x ? 'Forgotten' : t('Known')}</p>", ...KNOWN }, 'mark: Forgotten'],
  ['a text in brackets', { body: '<p>{x && (<b>Forgotten</b>)}</p>' }, 'mark: Forgotten'],
  ['a text in a list', { body: "<p>{x.map((y) => 'Forgotten')}</p>" }, 'mark: Forgotten'],
  ['a text in the styles', { css: 'p::before { content: "Forgotten"; }' }, 'Forgotten'],
  ['a message without tm', { body: '<p>{x.message}</p>' }, 'without tm: x.message'],
  ['a value nobody knows', { body: '<p>{x}</p>' }, 'without t, tm or tw: x'],
  ['a value from a function as children', { body: '<X>{() => (<b>{x}</b>)}</X>' }, 'without t, tm or tw: x'],
  ['a value returned by a function as children', { body: '<X>{() => x}</X>' }, 'without t, tm or tw: x'],
  [
    'a value from a function of the file',
    { before: 'function f(y) {\n  if (y > 3) return y.name\n  return null\n}', body: '<p>{f(x)}</p>' },
    'without t, tm or tw: y.name',
  ],
  ['a value in an attribute', { body: '<b title={x} />' }, 'without t, tm or tw: x'],
  ...[...FIXED_LIST_FIELDS].map((field) => [
    `${field} without tw`,
    { body: `<p>{lead.${field}}</p>` },
    `without tw: lead.${field}`,
  ]),
  [
    'a marked constant, shown without t',
    { before: "const A1 = mark('Known')", body: '<p>{A1}</p>', ...KNOWN },
    'a marked constant shown without t or tm: A1',
  ],
  [
    'a marked constant of another file',
    {
      before: "import { B1 } from './b.js'",
      body: '<p>{B1}</p>',
      others: { 'b.js': "import { mark } from './i18n/translate.js'\nexport const B1 = mark('Known')" },
      ...KNOWN,
    },
    'a marked constant shown without t or tm: B1',
  ],
  ...[...ONLY_FOR_LANGUAGE_FILE].map((name) => [
    `${name}, imported directly`,
    { before: `import { ${name} } from './b.js'` },
    `imports ${name} directly`,
  ]),
  ['t without Japanese', { body: "<p>{t('Missing')}</p>" }, 'no Japanese: Missing'],
  ['tm without Japanese', { body: "<p>{tm('Missing')}</p>" }, 'no Japanese: Missing'],
  ['mark without Japanese', { before: "const A1 = mark('Missing')" }, 'no Japanese: Missing'],
  ['tw without Japanese', { body: "<p>{tw('c', 'Missing')}</p>", ja: { lists: { c: { New: '新規' } } } }, 'no Japanese in c: Missing'],
  ['tw with an unknown list', { body: "<p>{tw('zzz', x)}</p>" }, 'no such list or context: zzz'],
  ['t for a message of the server', { body: "<p>{t('Known')}</p>", ja: { server: { Known: '既知' } } }, 'use tm, not t: Known'],
  ['a joined text', { body: '<p>{t(`Known ${x}`)}</p>' }, 't needs one whole text'],
  ['a missing value', { body: "<p>{t('Delete {name}?')}</p>", ...DELETE }, 'the places and the values differ'],
  ['another value', { body: "<p>{t('Delete {name}?', { nme: x })}</p>", ...DELETE }, 'the places and the values differ'],
  ...['t(x.name)', 'tm(x.note)', "tw('c', x.company)"].map((call) => [
    `a typed name: ${call}`,
    { body: `<p>{${call}}</p>`, ja: { lists: { c: {} } } },
    'can be something a user typed',
  ]),
  ['Japanese in the state', { before: "const f = (setError, t) => setError(t('Known'))", ...KNOWN }, 'the state and the storage keep English'],
  ['a t that is not ours', { others: { 'b.js': "export const f = (t) => t('Known')" }, body: "<p>{t('Known')}</p>", ...KNOWN }, 't is not the one of i18n'],
  // ja.json
  ['an entry that nobody uses', { ...KNOWN }, 'nobody uses: Known'],
  ['a context that nobody uses', { ja: { contexts: { c: { Known: '既知' } } } }, 'nobody uses, in c: Known'],
  ['other places in Japanese', { body: "<p>{t('Delete {name}?', { name: x })}</p>", ja: { texts: { 'Delete {name}?': '{nme}を削除' } } }, 'other places in Japanese'],
  ...FORBIDDEN_WORDS.map((word) => [`the word ${word}`, { ja: { server: { Known: `この${word}` } } }, 'is not used (FR-017): Known']),
  ['an English text as Japanese', { ja: { server: { Known: 'Known' } } }, 'not Japanese: Known'],
  ['a text in two sections', { body: "<p>{t('Known')}</p>", ja: { texts: { Known: '既知' }, server: { Known: '既知' } } }, 'in "texts" and in "server": Known'],
  ['the same key twice', { raw: JSON.stringify({ ...EMPTY_JA, server: { Known: '既知' } }).replace('"Known"', '"Known":"別","Known"') }, 'twice: Known'],
  // Exceptions
  ['an exception without a reason', { body: '<p>EN</p>', config: { texts: [{ file: 'A.jsx', text: 'EN' }] } }, 'without a reason: EN'],
  ['an exception that nothing needs', { config: { texts: [{ file: 'A.jsx', text: 'EN', reason: 'r' }] } }, 'nothing needs: EN'],
  ['a stored value that is shown', { before: "const A1 = 'New'", body: '<p>New</p>', config: { values: [{ file: 'A.jsx', values: ['New'], reason: 'r' }] } }, 'mark: New'],
  // After /code-review (T077). 1: what a page gives to <Detail>, and a hint
  ['a stage in <Detail>', { body: '<Detail value={lead.stage} />' }, 'without tw: lead.stage'],
  ['a message in <Detail>', { body: '<Detail value={x.message} />' }, 'without tm: x.message'],
  ['a value in <Detail>', { body: '<Detail value={x && x.city} />' }, 'without t, tm or tw: x.city'],
  [
    'a stored value in <Detail>',
    { before: "const A1 = 'New'", body: '<Detail value="New" />', config: { values: [{ file: 'A.jsx', values: ['New'], reason: 'r' }] } },
    'mark: New',
  ],
  ['a value as hint', { body: '<X hint={x} />' }, 'without t, tm or tw: x'],
  // 2: a message through t
  ...['t(error)', 't(loadError)', 't(x.message)', 't(x.message, x.values)', "t(x ?? x?.message)"].map((call) => [
    `a message through t: ${call}`,
    { before: 'let error, loadError', body: `<p>{${call}}</p>` },
    `a message needs tm: ${call}`,
  ]),
  // 4: a translated word where the code needs the stored one
  ...['input', 'select', 'option', 'textarea'].flatMap((name) =>
    ["t('Known')", "tm('Known')", "tw('c', 'Known')"].map((call) => [
      `${call} as the value of <${name}>`,
      { before: "const A1 = mark('Known')", body: `<${name} value={${call}} />`, ja: { ...KNOWN.ja, lists: { c: { Known: '既知' } } } },
      `the value of <${name}> keeps English`,
    ]),
  ),
  ...['get', 'post', 'put', 'patch', 'del'].map((method) => [
    `t in api.${method}`,
    { before: `const f = (api, t) => api.${method}('/x', { stage: t('Known') })`, ...KNOWN },
    'a request keeps English',
  ]),
  [
    'tw in the address of a request',
    { before: 'const f = (api, tw, stage) => api.get(`/x?stage=${tw(\'c\', stage)}`)', ja: { lists: { c: {} } } },
    'a request keeps English',
  ],
  [
    't in a constant that is sent',
    { before: "const f = (api, t) => {\n  const body = { stage: t('Known') }\n  api.post('/x', body)\n}", ...KNOWN },
    'a request keeps English',
  ],
  [
    't in one of two constants with the same name',
    {
      before: "const f = (api, t) => {\n  const body = { stage: t('Known') }\n  api.post('/x', body)\n}\nconst g = () => {\n  const body = {}\n  return body\n}",
      ...KNOWN,
    },
    'a request keeps English',
  ],
  ...["useState(t('Known'))", "useState(() => t('Known'))", "useState({ stage: t('Known') })"].map((call) => [
    `the first value of a state: ${call}`,
    { before: `const useA = (useState, t) => ${call}`, ...KNOWN },
    'the state keeps English',
  ]),
  ...["t('Known') === x", "x === t('Known')", "t('Known') !== x", "x !== t('Known')"].map((compared) => [
    `a comparison: ${compared}`,
    { body: `<p>{${compared} && null}</p>`, ...KNOWN },
    'a comparison needs the stored value',
  ]),
  // 5: the messages next to the fields
  ...['fields.email', 'x.fieldErrors.phone', 'x.fieldErrors?.company', 'rowErrors[x.id]', "fields['full_name']"].map((value) => [
    `the message of a field: ${value}`,
    { before: 'let fields, rowErrors', body: `<p>{${value}}</p>` },
    `without tm: ${value}`,
  ]),
  ...['t(fields.email)', "tw('c', fields.email)", 't(rowErrors[x.id])'].map((call) => [
    `the message of a field: ${call}`,
    { before: 'let fields, rowErrors', body: `<p>{${call}}</p>`, ja: { lists: { c: {} } } },
    `a message needs tm: ${call}`,
  ]),
  // 6: more that a user typed
  ...['next_action', 'lost_note', 'not_a_fit_note', 'website', 'job_title', 'street', 'prefecture_state', 'postal_code', 'country'].map(
    (field) => [`a typed field: ${field}`, { body: `<p>{t(x.${field})}</p>` }, 'can be something a user typed'],
  ),
  ...[
    't(personName(x))', 'tm(personName(x))', "tw('c', personName(x))",
    't(x.name.trim())', 'tm(x.name.trim())', "tw('c', x.name.trim())", 't(x.company?.trim().toUpperCase())',
  ].map((call) => [
    `a typed name: ${call}`,
    { body: `<p>{${call}}</p>`, ja: { lists: { c: {} } } },
    'can be something a user typed',
  ]),
  // 7: a link back without its sentence
  ['a backLabel without a sentence', { body: '<X backLabel="Nowhere" />', ...BACK }, 'no sentence in BACK_SENTENCES (NoPermission.jsx) for backLabel: Nowhere'],
  ['a backLabel that is no plain text', { body: '<X backLabel={x} />', ...BACK }, 'backLabel must be a plain text: x'],
]

// Right code: no problem at all.
const RIGHT = {
  before: "const A1 = mark('Known')\nconst A2 = mark('From the server')\nconst save = (setError, err) => setError(err.message)",
  body: `<section className="a" aria-label={t('Known')}>
    {x ? t('Delete {name}?', { name: x.name }) : t(A1)} {tm(x.message)} {tm(A2)} {tw('lead_stages', lead.stage)}
    {lead.owner.full_name} {x === 'New' && <b>{formatYen(3)}</b>} {tw('dates', 'Converted')} — ({x.length})
  </section>`,
  ja: {
    texts: { Known: '既知', 'Delete {name}?': '{name}を削除しますか？' },
    server: { 'From the server': 'サーバーから' },
    lists: { lead_stages: { New: '新規' } },
    contexts: { dates: { Converted: '変換日時' } },
  },
}

// More right code, where a rule could report too much: [what, the sample].
const ALSO_RIGHT = [
  [
    'what <Detail> shows',
    {
      body: `<dl><Detail value={tw('c', lead.stage)} /><Detail value={x.phone} /><Detail value={formatYen(3)} />
        <Detail value={x.email && <a href={x.email}>{x.email}</a>} /></dl>`,
      ja: { lists: { c: {} } },
    },
  ],
  [
    'the values of form fields',
    {
      body: `<form><input value={x.name} /><textarea value={x} /><select value={lead.stage}>
        <option value={lead.stage}>{tw('c', lead.stage)}</option></select></form>`,
      ja: { lists: { c: {} } },
    },
  ],
  ['a hint through t', { body: '<X hint={x.hint && t(x.hint)} />' }],
  ['a message through tm', { before: 'let error', body: '<p>{tm(error)} {tm(x.message)}</p>' }],
  [
    'a notice with its values, with an exception',
    {
      body: '<p>{t(x.message, x.values)}</p>',
      config: { shown: [{ file: 'A.jsx', expression: 't(x.message, x.values)', reason: 'r' }] },
    },
  ],
  ['a marked text named ..._MESSAGE', { before: "const A_MESSAGE = mark('Known')", body: '<p>{t(A_MESSAGE)}</p>', ...KNOWN }],
  [
    'stored values in a request, in the state and in a comparison',
    {
      before: `const useA = (api, useState, stage, t) => {
  useState(mark('Known'))
  const link = { to: '/x', text: t('Known') }
  api.get(link.to).then(() => window.confirm(t('Known')))
  api.post('/x', { stage, text: stage })
}`,
      body: "<p>{lead.stage === 'New' ? t('Known') : null}</p>",
      ...KNOWN,
    },
  ],
  [
    'the messages of the fields',
    { before: 'let fields, rowErrors', body: '<p>{tm(fields.email)} {tm(rowErrors[x.id])} {fields.length}<FieldError message={fields.name} /></p>' },
  ],
  ['a label', { body: '<p>{t(x.label)}</p>' }],
  ['a function of a typed value', { body: '<p>{t(x.titleFor(x.name))}</p>' }],
  ['a backLabel with its sentence', { body: '<X backLabel="Home" />', ...BACK }],
]

// The rules of translate.js: [what, the result, what is expected]. `make` = createTranslator.
function translationCases({ createTranslator: make, firstLanguage, mark }) {
  const dictionary = {
    ...EMPTY_JA,
    texts: { Save: '保存', 'Delete {name}?': '{name}を削除しますか？', '{a} of {b}': '{b}件中{a}件', Empty: '' },
    server: {
      'Please log in.': 'ログインしてください。',
      '{label} must be at most {count} characters.': '{label}は{count}文字以内で入力してください。',
      'Blocked for {minutes} minutes.': '{minutes}分間ブロックされています。',
    },
    labels: { Phone: '電話番号' },
    lists: { opportunity_stages: { Won: '受注' }, activity_types: { Email: 'メール' } },
    contexts: { dates: { Converted: '変換日時' } },
  }
  const ja = make('ja', dictionary)
  const en = make('en', dictionary)
  const blocked = () => {
    throw new Error('blocked')
  }
  return [
    ['t', ja.t('Save'), '保存'],
    ['t in English', en.t('Save'), 'Save'],
    ['the other order of the places', ja.t('{a} of {b}', { a: 2, b: 5 }), '5件中2件'],
    ['a missing text gives English', ja.t('Unknown'), 'Unknown'],
    ['a missing text with a value', ja.t('Move {name}', { name: 'A' }), 'Move A'],
    ['an empty Japanese text gives English', ja.t('Empty'), 'Empty'],
    ['t without values keeps the place', ja.t('Delete {name}?'), '{name}を削除しますか？'],
    ...['Won', '{count}', '{name}', '$&', "$'", 'Save'].flatMap((name) => [
      [`the name ${name} stays`, ja.t('Delete {name}?', { name }), `${name}を削除しますか？`],
      [`the name ${name} stays in English`, en.t('Delete {name}?', { name }), `Delete ${name}?`],
    ]),
    ['tm', ja.tm('Please log in.'), 'ログインしてください。'],
    ['tm in English', en.tm('Please log in.'), 'Please log in.'],
    ['tm finds a text of the pages', ja.tm('Save'), '保存'],
    ['tm, an unknown message', ja.tm('Something new.'), 'Something new.'],
    ['tm, no message', ja.tm(null), null],
    ['15 minutes', ja.tm('Blocked for 15 minutes.'), '15分間ブロックされています。'],
    ['another number', ja.tm('Blocked for 7 minutes.'), '7分間ブロックされています。'],
    ['not a number', ja.tm('Blocked for ever minutes.'), 'Blocked for ever minutes.'],
    ['the label is translated', ja.tm('Phone must be at most 40 characters.'), '電話番号は40文字以内で入力してください。'],
    ['1,000 stays', ja.tm('Phone must be at most 1,000 characters.'), '電話番号は1,000文字以内で入力してください。'],
    ['an unknown label', ja.tm('Fax must be at most 40 characters.'), 'Fax must be at most 40 characters.'],
    ['only the whole message', ja.tm('Blocked for 15 minutes. More.'), 'Blocked for 15 minutes. More.'],
    ['a length message in English', en.tm('Phone must be at most 40 characters.'), 'Phone must be at most 40 characters.'],
    ['tw', ja.tw('opportunity_stages', 'Won'), '受注'],
    ['tw in English', en.tw('opportunity_stages', 'Won'), 'Won'],
    ['tw looks only in its list', ja.tw('activity_types', 'Won'), 'Won'],
    ['tw with a context', ja.tw('dates', 'Converted'), '変換日時'],
    ['tw without a value', ja.tw('opportunity_stages', null), null],
    ['a word of JavaScript is no entry', [ja.t('constructor'), ja.tm('constructor'), ja.tw('lists', 'constructor')].join(), 'constructor,constructor,constructor'],
    ['mark keeps English', mark('Save'), 'Save'],
    // The first language (FR-004, US1-6, US1-8)
    ['first language ja', firstLanguage(() => null, ['ja']), 'ja'],
    ['first language ja-JP', firstLanguage(() => null, ['ja-JP', 'en-US']), 'ja'],
    ['English first, Japanese second', firstLanguage(() => null, ['en-US', 'ja']), 'en'],
    ['another language', firstLanguage(() => null, ['jav', 'ja']), 'en'],
    ['no language', firstLanguage(() => null, []), 'en'],
    ['remembered en, Japanese browser', firstLanguage(() => 'en', ['ja']), 'en'],
    ['remembered ja, English browser', firstLanguage(() => 'ja', ['en']), 'ja'],
    ['an unknown remembered value', firstLanguage(() => 'fr', ['ja']), 'ja'],
    ['the storage is blocked', firstLanguage(blocked, ['ja']), 'ja'],
  ]
}

// Dates, times and amounts in both languages (FR-015, US2-7): [what, the result, what is expected]. Without a
// language they are English, so a page that is not opened yet stays as it is.
function formatCases({ formatDate, formatDateTime }, { formatYen }) {
  const morning = '2026-12-22T01:00:00Z'
  const afterMidnight = '2026-12-21T15:05:00Z'
  return [
    ['a date', formatDate('2026-12-25', 'ja'), '2026/12/25'],
    ['a date with one digit', formatDate('2027-01-05', 'ja'), '2027/01/05'],
    ['a time', formatDateTime(morning, 'ja'), '2026/12/22 10:00 JST'],
    ['a time after midnight', formatDateTime(afterMidnight, 'ja'), '2026/12/22 00:05 JST'],
    ...['en', undefined].flatMap((language) => [
      [`a date, language ${language}`, formatDate('2026-12-25', language), '25 Dec 2026'],
      [`a date with one digit, language ${language}`, formatDate('2027-01-05', language), '5 Jan 2027'],
      [`a time, language ${language}`, formatDateTime(morning, language), '22 Dec 2026, 10:00 JST'],
      [`a time after midnight, language ${language}`, formatDateTime(afterMidnight, language), '22 Dec 2026, 00:05 JST'],
    ]),
    ...['en', 'ja'].flatMap((language) =>
      [null, undefined, '', 'x'].flatMap((value) => [
        [`no date (${value}), ${language}`, formatDate(value, language), ''],
        [`no time (${value}), ${language}`, formatDateTime(value, language), ''],
      ]),
    ),
    ['an amount', formatYen(1200000), '¥1,200,000'],
    ['the amount 0', formatYen(0), '¥0'],
    ['no amount', formatYen(null), '—'],
  ]
}

// The name of a Contact or a Lead in both languages, alone and inside the real sentences of ja.json (FR-014, US2-10,
// US2-11, US3-5): [what, the result, what is expected]. Without a language it is English, as before.
function nameCases({ contactFullName }, { createTranslator: make }, dictionary) {
  const ken = { first_name: '健', last_name: '佐藤' }
  const cases = [
    ['a name', contactFullName(ken, 'ja'), '佐藤 健'],
    ['a name in English', contactFullName(ken, 'en'), '健 佐藤'],
    ['a name without a language', contactFullName(ken), '健 佐藤'],
  ]
  for (const first_name of [null, '']) {
    for (const language of ['ja', 'en']) {
      const only = contactFullName({ first_name, last_name: '鈴木' }, language)
      cases.push([`no first name (${first_name}), ${language}`, only, '鈴木'])
    }
  }
  const sentence = (language, text) =>
    make(language, dictionary).t(text, { name: contactFullName(ken, language) })
  return [
    ...cases,
    ['the question for deleting', sentence('ja', 'Delete {name}?'), '佐藤 健を削除しますか？'],
    ['the question for deleting in English', sentence('en', 'Delete {name}?'), 'Delete 健 佐藤?'],
    ['the "Deleting" bar', sentence('ja', 'Deleting {name}…'), '佐藤 健を削除中…'],
    ['the "Deleting" bar in English', sentence('en', 'Deleting {name}…'), 'Deleting 健 佐藤…'],
  ]
}

// Sentences of the board and the dialogs, and one English word with several meanings, with the real ja.json (FR-011,
// FR-013, US2-6): [what, the result, what is expected].
function sentenceCases({ createTranslator: make }, dictionary) {
  const ja = make('ja', dictionary)
  const en = make('en', dictionary)
  const won = 'Reopen this Opportunity in {stage}? Its closed date will be cleared.'
  const lost = 'Reopen this Opportunity in {stage}? Its closed date, lost reason and note will be cleared.'
  const stage = (translator) => ({ stage: translator.tw('opportunity_stages', 'Discovery') })
  return [
    ['one Opportunity', ja.t('1 Opportunity'), '商談1件'],
    ['several Opportunities', ja.t('{count} Opportunities', { count: 12 }), '商談12件'],
    ['no Opportunity', ja.t('{count} Opportunities', { count: 0 }), '商談0件'],
    ['one Opportunity in English', en.t('1 Opportunity'), '1 Opportunity'],
    ['several Opportunities in English', en.t('{count} Opportunities', { count: 12 }), '12 Opportunities'],
    ['reopen a Won one', ja.t(won, stage(ja)), 'この商談を「ヒアリング」で再開しますか？完了日は消去されます。'],
    ['reopen a Lost one', ja.t(lost, stage(ja)), 'この商談を「ヒアリング」で再開しますか？完了日、失注理由、メモは消去されます。'],
    ['reopen a Won one in English', en.t(won, stage(en)), 'Reopen this Opportunity in Discovery? Its closed date will be cleared.'],
    [
      'reopen a Lost one in English',
      en.t(lost, stage(en)),
      'Reopen this Opportunity in Discovery? Its closed date, lost reason and note will be cleared.',
    ],
    ['"Email" as a field', ja.t('Email'), 'メールアドレス'],
    ['"Email" as an Activity type', ja.tw('activity_types', 'Email'), 'メール'],
    ['"Email" as a Lead source', ja.tw('lead_sources', 'Email'), 'メール'],
  ]
}

async function prove() {
  const failed = []
  let passed = 0
  const expect = (what, ok, got) => {
    if (ok) passed += 1
    else failed.push(`  ${what}: ${got}`)
  }

  for (const [what, sample, said] of FORGOTTEN) {
    const problems = problemsOf(sample)
    expect(`forgotten: ${what}`, problems.length === 1 && problems[0].includes(said), JSON.stringify(problems))
  }
  expect('right code has no problem', problemsOf(RIGHT).length === 0, JSON.stringify(problemsOf(RIGHT)))
  for (const [what, sample] of ALSO_RIGHT) {
    const problems = problemsOf(sample)
    expect(`right: ${what}`, problems.length === 0, JSON.stringify(problems))
  }

  // Every entry of the real ja.json, taken away or emptied: exactly this text is named.
  const project = readProject()
  const before = check(project).errors
  if (before.length > 0) {
    console.error(`texts: first make texts:check pass; it has ${before.length} problems.`)
    process.exitCode = 1
    return
  }
  const ja = JSON.parse(project.raw)
  const sections = [ja.texts, ...Object.values(ja.contexts)]
  let entries = 0
  for (const section of sections) {
    for (const [english, japanese] of Object.entries(section)) {
      entries += 1
      for (const change of [() => delete section[english], () => (section[english] = '')]) {
        change()
        const { errors } = check({ ...project, raw: JSON.stringify(ja) })
        const named = errors.length > 0 && errors.every(({ problem }) => problem.endsWith(`: ${english}`))
        expect(`taken away: ${english}`, named, errors.map(show).join('\n') || 'not named')
        section[english] = japanese
      }
    }
  }
  expect('ja.json has texts', entries > 0, 'it is empty')
  const list = wordList(check(project))
  const missing = Object.entries(ja.texts).filter(([english, japanese]) => !list.includes(`| ${english} | ${japanese} |`))
  expect('the word list has every text', missing.length === 0, JSON.stringify(missing))

  try {
    const translate = await import('../src/i18n/translate.js')
    for (const [what, got, expected] of translationCases(translate)) expect(`translation: ${what}`, got === expected, got)
  } catch (error) {
    expect('translate.js', false, error.message)
  }
  const formats = formatCases(await import('../src/dates.js'), await import('../src/money.js'))
  for (const [what, got, expected] of formats) expect(`format: ${what}`, got === expected, got)
  const names = nameCases(await import('../src/contactName.js'), await import('../src/i18n/translate.js'), ja)
  for (const [what, got, expected] of names) expect(`name: ${what}`, got === expected, got)
  const sentences = sentenceCases(await import('../src/i18n/translate.js'), ja)
  for (const [what, got, expected] of sentences) expect(`sentence: ${what}`, got === expected, got)

  if (failed.length > 0) {
    console.error(`texts: ${failed.length} proofs failed, ${passed} passed\n${failed.join('\n')}`)
    process.exitCode = 1
  } else {
    console.log(`texts: OK. ${passed} proofs; ${entries} texts taken away one by one, each one named.`)
  }
}

// ---------------------------------------------------------------------------------------------------------------

function main(command) {
  if (command === 'prove') return prove()
  const result = check(readProject())
  const errors = [...result.errors, ...unusedPlaces(result.uses)]
  if (errors.length > 0) {
    console.error(`texts: ${errors.length} problems\n${errors.map(show).join('\n')}`)
    process.exitCode = 1
    return
  }
  if (command === 'list') {
    writeFileSync(LIST_FILE, wordList(result))
    console.log(`texts: written ${path.relative(process.cwd(), LIST_FILE)}`)
    return
  }
  const { texts, server } = result.ja
  console.log(
    `texts: OK. ${result.files.size} files; ` +
      `${Object.keys(texts).length} texts and ${Object.keys(server).length} messages of the server with Japanese.`,
  )
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main(process.argv[2] ?? 'check')
}
