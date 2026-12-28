// The four types of an Activity, in the order of the form (009 FR-003). A small fixed list here
// instead of a request, so the form opens at once and also when the section could not be loaded
// (009 research.md §8). The server checks the type (ACTIVITY_TYPES in
// backend/app/models/activity.py): change both together.
export const ACTIVITY_TYPES = ['Call', 'Visit', 'Email', 'Note']

// The type already chosen in a new form.
export const DEFAULT_ACTIVITY_TYPE = 'Call'
