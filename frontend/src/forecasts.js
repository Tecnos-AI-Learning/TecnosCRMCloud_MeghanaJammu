// The three choices of the field Forecast, in the order of the form (007 FR-001). A small fixed list here instead
// of a request (007 research.md §2), as activityTypes.js. The server checks the value (FORECASTS in
// backend/app/models/opportunity.py): change both together.
export const FORECASTS = ['By stage', 'Commit', 'Not counted']

// The choice in the form of a new Opportunity.
export const DEFAULT_FORECAST = 'By stage'
