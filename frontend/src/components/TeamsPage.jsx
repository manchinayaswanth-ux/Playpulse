// Teams page — derives unique teams from the already-fetched matches list.
// No new API calls or analytics are created.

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

// Deterministic team accent colours by index
const TEAM_ACCENTS = ['#58a6ff', '#d29922', '#3fb950', '#bc8cff', '#39d2c0', '#f85149']

export default function TeamsPage({ matches, matchesStatus }) {
  // Derive unique teams from the matches already loaded by the app
  const teams = []
  const seen = new Set()
  if (matches && matches.length > 0) {
    matches.forEach((m) => {
      (m.teams || []).forEach((t) => {
        if (!seen.has(t)) {
          seen.add(t)
          // Count how many matches this team appears in
          const matchCount = matches.filter((mm) =>
            (mm.teams || []).includes(t)
          ).length
          teams.push({ name: t, matchCount })
        }
      })
    })
  }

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
          Teams
        </h2>
        <p style={{ fontSize: '13px', color: c.textSecondary, lineHeight: 1.5 }}>
          National teams featured in the available StatsBomb Open Data matches.
        </p>
      </div>

      {/* Loading */}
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
          Loading teams...
        </div>
      )}

      {/* Team cards */}
      {matchesStatus === 'success' && (
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(200px, 1fr))',
          gap: '16px',
        }}>
          {teams.map((team, idx) => {
            const accentColor = TEAM_ACCENTS[idx % TEAM_ACCENTS.length]

            return (
              <div
                key={team.name}
                style={{
                  background: c.bgCard,
                  border: `1px solid ${c.border}`,
                  borderRadius: '8px',
                  padding: '24px',
                  display: 'flex',
                  flexDirection: 'column',
                  alignItems: 'center',
                  gap: '12px',
                }}
              >
                {/* Team initial circle */}
                <div style={{
                  width: '52px',
                  height: '52px',
                  borderRadius: '50%',
                  background: `${accentColor}20`,
                  border: `2px solid ${accentColor}60`,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  fontSize: '20px',
                  fontWeight: 800,
                  color: accentColor,
                }}>
                  {team.name.charAt(0)}
                </div>

                {/* Team name */}
                <span style={{
                  fontSize: '16px',
                  fontWeight: 700,
                  color: c.textPrimary,
                }}>
                  {team.name}
                </span>

                {/* Match count */}
                <span style={{
                  fontSize: '11px',
                  color: c.textMuted,
                }}>
                  {team.matchCount} {team.matchCount === 1 ? 'match' : 'matches'} available
                </span>
              </div>
            )
          })}
        </div>
      )}

      {/* Error */}
      {matchesStatus === 'error' && (
        <div style={{
          padding: '40px',
          borderRadius: '8px',
          background: c.bgCard,
          border: `1px solid ${c.border}`,
          textAlign: 'center',
          color: c.red,
          fontSize: '13px',
        }}>
          Unable to load team data.
        </div>
      )}
    </div>
  )
}
