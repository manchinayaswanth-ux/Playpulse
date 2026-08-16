// Base fetch wrapper for the PlayPulse FastAPI backend.
//
// Discovered from backend/app/main.py (Step 14) — actual routes only,
// nothing assumed:
//   GET /
//   GET /api/matches
//   GET /api/matches/{match_id}
//   GET /api/matches/{match_id}/periods
//   GET /api/matches/{match_id}/critical-periods
//   GET /api/matches/{match_id}/evidence
//   GET /api/matches/{match_id}/critical-summary
//
// Backend is NOT modified by this file — it only calls the endpoints
// exactly as they already exist.

// Use relative URLs — Vite's dev-server proxy (vite.config.js) forwards
// /api/* to http://127.0.0.1:8000, so we never make cross-origin requests
// and CORS is never an issue regardless of which port Vite uses.
export const API_BASE_URL = ''

// FastAPI returns 404 errors as { "detail": "..." } (see main.py's
// _require_known_match). This wrapper surfaces that message, or falls
// back to the HTTP status text, and never lets a failed request pass
// silently.
export async function apiGet(path) {
  let response
  try {
    response = await fetch(`${API_BASE_URL}${path}`)
  } catch (networkError) {
    // Typically: backend not running, or a CORS rejection (which
    // surfaces here as a generic "Failed to fetch" TypeError — the
    // real reason is visible in the browser console/network tab).
    throw new Error(
      `Could not reach PlayPulse API at ${API_BASE_URL}${path}: ${networkError.message}`
    )
  }

  if (!response.ok) {
    let detail = response.statusText
    try {
      const body = await response.json()
      if (body?.detail) detail = body.detail
    } catch {
      // response body wasn't JSON — fall back to statusText above
    }
    throw new Error(detail)
  }

  return response.json()
}
