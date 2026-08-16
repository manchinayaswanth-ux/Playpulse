// About page — static project description for PeddieHacks 2026.
// No external data, no API calls.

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
  purple: '#bc8cff',
  cyan: '#39d2c0',
}

function TechBadge({ label, color }) {
  return (
    <span style={{
      fontSize: '11px',
      fontWeight: 500,
      padding: '3px 10px',
      borderRadius: '4px',
      background: `${color}18`,
      color,
      border: `1px solid ${color}40`,
    }}>
      {label}
    </span>
  )
}

export default function AboutPage() {
  return (
    <div>
      {/* Header */}
      <div style={{ marginBottom: '32px' }}>
        <h2 style={{
          fontSize: '24px',
          fontWeight: 700,
          color: c.textPrimary,
          marginBottom: '8px',
          letterSpacing: '-0.02em',
        }}>
          PlayPulse
        </h2>
        <p style={{
          fontSize: '15px',
          color: c.accent,
          fontWeight: 600,
          marginBottom: '12px',
        }}>
          Football Intelligence &amp; Match Analysis
        </p>
        <p style={{
          fontSize: '13px',
          color: c.textSecondary,
          lineHeight: 1.7,
          maxWidth: '680px',
        }}>
          PlayPulse is a football analytics platform built for PeddieHacks 2026.
          It transforms raw event data from StatsBomb Open Data into actionable
          match insights through a deterministic analytics pipeline — no machine
          learning, no LLMs, just transparent statistical analysis.
        </p>
      </div>

      <div style={{
        display: 'grid',
        gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))',
        gap: '16px',
        marginBottom: '24px',
      }}>
        {/* What it does */}
        <div style={{
          background: c.bgCard,
          border: `1px solid ${c.border}`,
          borderRadius: '8px',
          padding: '24px',
        }}>
          <h3 style={{
            fontSize: '13px',
            fontWeight: 600,
            textTransform: 'uppercase',
            letterSpacing: '0.06em',
            color: c.textSecondary,
            marginBottom: '14px',
          }}>
            Analytics Pipeline
          </h3>
          <ul style={{
            paddingLeft: '18px',
            margin: 0,
            fontSize: '13px',
            color: c.textSecondary,
            lineHeight: 1.8,
          }}>
            <li>Analyzes StatsBomb Open Data match events</li>
            <li>Calculates match-level performance metrics per team</li>
            <li>Breaks down performance by 15-minute time periods</li>
            <li>Detects anomalous periods using z-score analysis</li>
            <li>Scores period impact based on goal threat</li>
            <li>Combines anomaly and impact into a final criticality score</li>
            <li>Extracts event-level evidence for critical periods</li>
            <li>Generates deterministic Match Insights from computed data</li>
          </ul>
        </div>

        {/* Technology */}
        <div style={{
          background: c.bgCard,
          border: `1px solid ${c.border}`,
          borderRadius: '8px',
          padding: '24px',
        }}>
          <h3 style={{
            fontSize: '13px',
            fontWeight: 600,
            textTransform: 'uppercase',
            letterSpacing: '0.06em',
            color: c.textSecondary,
            marginBottom: '14px',
          }}>
            Technology
          </h3>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            {/* Frontend */}
            <div>
              <span style={{ fontSize: '11px', color: c.textMuted, textTransform: 'uppercase', letterSpacing: '0.06em' }}>
                Frontend
              </span>
              <div style={{ display: 'flex', gap: '6px', marginTop: '6px', flexWrap: 'wrap' }}>
                <TechBadge label="React" color={c.accent} />
                <TechBadge label="Vite" color={c.purple} />
                <TechBadge label="Recharts" color={c.orange} />
              </div>
            </div>

            {/* Backend */}
            <div>
              <span style={{ fontSize: '11px', color: c.textMuted, textTransform: 'uppercase', letterSpacing: '0.06em' }}>
                Backend
              </span>
              <div style={{ display: 'flex', gap: '6px', marginTop: '6px', flexWrap: 'wrap' }}>
                <TechBadge label="FastAPI" color={c.green} />
                <TechBadge label="Python" color={c.cyan} />
              </div>
            </div>

            {/* Data */}
            <div>
              <span style={{ fontSize: '11px', color: c.textMuted, textTransform: 'uppercase', letterSpacing: '0.06em' }}>
                Data Source
              </span>
              <div style={{ display: 'flex', gap: '6px', marginTop: '6px', flexWrap: 'wrap' }}>
                <TechBadge label="StatsBomb Open Data" color={c.green} />
              </div>
            </div>

            {/* Analytics */}
            <div>
              <span style={{ fontSize: '11px', color: c.textMuted, textTransform: 'uppercase', letterSpacing: '0.06em' }}>
                Analytics
              </span>
              <div style={{ display: 'flex', gap: '6px', marginTop: '6px', flexWrap: 'wrap' }}>
                <TechBadge label="Python" color={c.cyan} />
                <TechBadge label="pandas" color={c.accent} />
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Features */}
      <div style={{
        background: c.bgCard,
        border: `1px solid ${c.border}`,
        borderRadius: '8px',
        padding: '24px',
      }}>
        <h3 style={{
          fontSize: '13px',
          fontWeight: 600,
          textTransform: 'uppercase',
          letterSpacing: '0.06em',
          color: c.textSecondary,
          marginBottom: '14px',
        }}>
          Features
        </h3>
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))',
          gap: '12px',
        }}>
          {[
            { label: 'Match Overview', desc: 'Per-team stats: goals, shots, xG, passes, pressures' },
            { label: 'Match Insights', desc: 'Deterministic turning-point and style analysis' },
            { label: 'Performance Timeline', desc: 'xG and metrics broken down by 15-minute periods' },
            { label: 'Critical Periods', desc: 'Anomaly + impact scoring to find decisive moments' },
            { label: 'Event Evidence', desc: 'Goal, shot, and defensive event details for key periods' },
            { label: 'Multi-Match Support', desc: 'Analyse any available StatsBomb match instantly' },
          ].map((f) => (
            <div
              key={f.label}
              style={{
                background: c.bgSurface,
                border: `1px solid ${c.border}`,
                borderRadius: '6px',
                padding: '14px 16px',
              }}
            >
              <div style={{ fontSize: '13px', fontWeight: 600, color: c.textPrimary, marginBottom: '4px' }}>
                {f.label}
              </div>
              <div style={{ fontSize: '11px', color: c.textMuted, lineHeight: 1.5 }}>
                {f.desc}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Footer note */}
      <div style={{
        marginTop: '24px',
        padding: '16px 20px',
        borderRadius: '6px',
        background: c.bgSurface,
        border: `1px solid ${c.border}`,
        fontSize: '12px',
        color: c.textMuted,
        lineHeight: 1.6,
      }}>
        Built for PeddieHacks 2026. Data provided by StatsBomb under their open data license.
        All analytics are deterministic — no AI, LLM, or external APIs are used.
      </div>
    </div>
  )
}
