// Matches page — lists all available matches from the existing /api/matches data.
// Clicking "Analyse" navigates to Dashboard and triggers analysis for that match.

const c = {
  bgBase: '#0d1117',
  bgSurface: '#161b22',
  bgCard: '#1c2128',
  bgCardHover: '#21262d',
  border: '#30363d',
  textPrimary: '#e6edf3',
  textSecondary: '#8b949e',
  textMuted: '#484f58',
  accent: '#58a6ff',
  accentMuted: '#1f6feb',
  accentDim: 'rgba(88,166,255,0.1)',
  green: '#3fb950',
  orange: '#d29922',
  red: '#f85149',
  purple: '#bc8cff',
  cyan: '#39d2c0',
}

export default function MatchesPage({ matches, matchesStatus, matchesError, onAnalyseMatch }) {
  return (
    <div>
      {/* Page header */}
      <div style={{ marginBottom: '24px' }}>
        <h2 style={{
          fontSize: '20px',
          fontWeight: 700,
          color: c.textPrimary,
          marginBottom: '6px',
        }}>
          Available Matches
        </h2>
        <p style={{ fontSize: '13px', color: c.textSecondary, lineHeight: 1.5 }}>
          World Cup 2022 matches available for analysis via StatsBomb Open Data.
        </p>
      </div>

      {/* Loading state */}
      {matchesStatus === 'loading' && (
        <div style={{
          padding: '40px',
          borderRadius: '8px',
          background: c.bgCard,
          border: `1px solid ${c.border}`,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          gap: '8px',
          color: c.accent,
          fontSize: '13px',
        }}>
          <span style={{
            display: 'inline-block',
            width: '14px',
            height: '14px',
            border: `2px solid ${c.border}`,
            borderTopColor: c.accent,
            borderRadius: '50%',
            animation: 'spin 0.8s linear infinite',
          }} />
          Loading matches...
        </div>
      )}

      {/* Error state */}
      {matchesStatus === 'error' && (
        <div style={{
          padding: '40px',
          borderRadius: '8px',
          background: c.bgCard,
          border: `1px solid ${c.border}`,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          color: c.red,
          fontSize: '13px',
        }}>
          {matchesError || 'Unable to load matches.'}
        </div>
      )}

      {/* Match cards */}
      {matchesStatus === 'success' && (
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))',
          gap: '16px',
        }}>
          {matches.map((match) => {
            const teamA = match.teams[0] || 'Team A'
            const teamB = match.teams[1] || 'Team B'

            return (
              <div
                key={match.match_id}
                style={{
                  background: c.bgCard,
                  border: `1px solid ${c.border}`,
                  borderRadius: '8px',
                  padding: '24px',
                  display: 'flex',
                  flexDirection: 'column',
                  gap: '16px',
                }}
              >
                {/* Teams */}
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '12px' }}>
                  <span style={{ fontSize: '18px', fontWeight: 700, color: c.accent }}>{teamA}</span>
                  <span style={{
                    fontSize: '12px',
                    fontWeight: 600,
                    color: c.textMuted,
                    background: c.bgSurface,
                    padding: '2px 10px',
                    borderRadius: '4px',
                    border: `1px solid ${c.border}`,
                  }}>
                    vs
                  </span>
                  <span style={{ fontSize: '18px', fontWeight: 700, color: c.orange }}>{teamB}</span>
                </div>

                {/* Match ID */}
                <div style={{ textAlign: 'center' }}>
                  <span style={{ fontSize: '11px', color: c.textMuted }}>
                    Match ID: {match.match_id}
                  </span>
                </div>

                {/* Data source badge */}
                <div style={{ display: 'flex', justifyContent: 'center' }}>
                  <span style={{
                    fontSize: '10px',
                    fontWeight: 500,
                    padding: '2px 8px',
                    borderRadius: '3px',
                    background: `${c.green}18`,
                    color: c.green,
                    border: `1px solid ${c.green}40`,
                  }}>
                    StatsBomb Open Data
                  </span>
                </div>

                {/* Analyse button */}
                <button
                  onClick={() => onAnalyseMatch && onAnalyseMatch(match.match_id)}
                  style={{
                    width: '100%',
                    padding: '10px 16px',
                    borderRadius: '6px',
                    border: 'none',
                    background: c.accentMuted,
                    color: '#fff',
                    fontSize: '13px',
                    fontWeight: 600,
                    cursor: 'pointer',
                    transition: 'background 0.15s ease',
                  }}
                  onMouseEnter={(e) => e.target.style.background = c.accent}
                  onMouseLeave={(e) => e.target.style.background = c.accentMuted}
                >
                  Analyse Match →
                </button>
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
