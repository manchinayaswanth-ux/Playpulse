// Endpoint-specific functions for the existing PlayPulse FastAPI backend.
// Each function maps 1:1 to a real route in backend/app/main.py — no new
// backend endpoints, no assumed routes.

import { apiGet } from './client'

// GET /api/matches -> { matches: [{ match_id, teams: [...] }] }
export function getMatches() {
  return apiGet('/api/matches')
}

// GET /api/matches/{match_id} -> { match_id, teams: [{ team, shots, goals, ... }] }
export function getMatchOverview(matchId) {
  return apiGet(`/api/matches/${matchId}`)
}

// GET /api/matches/{match_id}/periods -> { match_id, periods: [...] }
export function getPeriodMetrics(matchId) {
  return apiGet(`/api/matches/${matchId}/periods`)
}

// GET /api/matches/{match_id}/critical-periods -> { match_id, critical_periods: [...] }
export function getCriticalPeriods(matchId) {
  return apiGet(`/api/matches/${matchId}/critical-periods`)
}

// GET /api/matches/{match_id}/evidence -> { match_id, periods: [{ team, period_label, events: [...] }] }
export function getEventEvidence(matchId) {
  return apiGet(`/api/matches/${matchId}/evidence`)
}

// GET /api/matches/{match_id}/critical-summary -> { match_id, teams: [...], critical_periods: [...] }
export function getCriticalSummary(matchId) {
  return apiGet(`/api/matches/${matchId}/critical-summary`)
}
