import { useState, useEffect } from 'react'
import {
  getMatches,
  getMatchOverview,
  getPeriodMetrics,
  getCriticalPeriods,
  getEventEvidence,
} from './api/playpulse'
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
} from 'recharts'
import MatchInsights from './components/MatchInsights'
import MatchesPage from './components/MatchesPage'
import TeamsPage from './components/TeamsPage'
import AboutPage from './components/AboutPage'
import './App.css'

// ─── Colour tokens ─────────────────────────────────────────────────────────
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

// Team colours for chart differentiation
const TEAM_COLORS = [c.accent, c.orange]

// ─── Reusable primitives ───────────────────────────────────────────────────
function Card({ children }) {
  return (
    <div
      style={{
        background: c.bgCard,
        border: `1px solid ${c.border}`,
        borderRadius: '8px',
        padding: '20px 24px',
      }}
    >
      {children}
    </div>
  )
}

function SectionHeader({ label, badge }) {
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '16px' }}>
      <h2
        style={{
          fontSize: '13px',
          fontWeight: 600,
          letterSpacing: '0.08em',
          textTransform: 'uppercase',
          color: c.textSecondary,
          margin: 0,
        }}
      >
        {label}
      </h2>
      {badge && (
        <span
          style={{
            fontSize: '11px',
            fontWeight: 500,
            background: c.accentDim,
            color: c.accent,
            border: `1px solid ${c.accentMuted}`,
            borderRadius: '4px',
            padding: '1px 7px',
          }}
        >
          {badge}
        </span>
      )}
    </div>
  )
}

function Placeholder({ height = 120, label }) {
  return (
    <div
      style={{
        height,
        borderRadius: '6px',
        background: c.bgSurface,
        border: `1px dashed ${c.border}`,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        color: c.textMuted,
        fontSize: '13px',
        fontStyle: 'italic',
      }}
    >
      {label}
    </div>
  )
}

function StatPill({ label, value, color }) {
  return (
    <div
      style={{
        background: c.bgSurface,
        border: `1px solid ${c.border}`,
        borderRadius: '6px',
        padding: '12px 16px',
        display: 'flex',
        flexDirection: 'column',
        gap: '4px',
      }}
    >
      <span style={{ fontSize: '11px', color: c.textMuted, textTransform: 'uppercase', letterSpacing: '0.06em' }}>
        {label}
      </span>
      <span style={{ fontSize: '22px', fontWeight: 700, color: color || c.textPrimary }}>
        {value}
      </span>
    </div>
  )
}

function StatusMessage({ text, type = 'info' }) {
  const colorMap = { info: c.textMuted, loading: c.accent, error: c.red }
  return (
    <div
      style={{
        padding: '24px',
        borderRadius: '6px',
        background: c.bgSurface,
        border: `1px dashed ${c.border}`,
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        gap: '8px',
        color: colorMap[type] || c.textMuted,
        fontSize: '13px',
      }}
    >
      {type === 'loading' && (
        <span
          style={{
            display: 'inline-block',
            width: '14px',
            height: '14px',
            border: `2px solid ${c.border}`,
            borderTopColor: c.accent,
            borderRadius: '50%',
            animation: 'spin 0.8s linear infinite',
          }}
        />
      )}
      {text}
    </div>
  )
}

// ─── Header ────────────────────────────────────────────────────────────────
function Header({ activeTab, onTabChange }) {
  return (
    <header
      style={{
        background: c.bgSurface,
        borderBottom: `1px solid ${c.border}`,
        padding: '0 32px',
        height: '58px',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        position: 'sticky',
        top: 0,
        zIndex: 100,
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
        <div
          style={{
            width: '30px',
            height: '30px',
            borderRadius: '6px',
            background: `linear-gradient(135deg, ${c.accent} 0%, ${c.accentMuted} 100%)`,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontSize: '14px',
            fontWeight: 800,
            color: '#fff',
          }}
        >
          P
        </div>
        <span style={{ fontSize: '17px', fontWeight: 700, color: c.textPrimary, letterSpacing: '-0.02em' }}>
          PlayPulse
        </span>
      </div>

      <nav style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
        {['Dashboard', 'Matches', 'Teams', 'About'].map((item) => (
          <button
            key={item}
            onClick={() => onTabChange && onTabChange(item)}
            style={{
              background: 'none',
              border: 'none',
              padding: '6px 12px',
              borderRadius: '6px',
              fontSize: '13px',
              fontWeight: 500,
              color: item === (activeTab || 'Dashboard') ? c.textPrimary : c.textSecondary,
              cursor: 'pointer',
              backgroundColor: item === (activeTab || 'Dashboard') ? c.bgCardHover : 'transparent',
            }}
          >
            {item}
          </button>
        ))}
      </nav>
    </header>
  )
}

// ─── Match Selector (live API) ─────────────────────────────────────────────
function MatchSelector({ matches, matchesStatus, matchesError, selectedMatchId, onSelect, onAnalyse }) {
  const selectStyle = {
    width: '100%',
    padding: '9px 12px',
    background: c.bgSurface,
    border: `1px solid ${c.border}`,
    borderRadius: '6px',
    color: c.textPrimary,
    fontSize: '13px',
    cursor: 'pointer',
    outline: 'none',
  }

  return (
    <Card>
      <SectionHeader label="Match Selector" badge="Live" />

      {matchesStatus === 'loading' && (
        <StatusMessage text="Loading available matches..." type="loading" />
      )}

      {matchesStatus === 'error' && (
        <StatusMessage text={matchesError || 'Unable to load matches.'} type="error" />
      )}

      {matchesStatus === 'success' && (
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))',
            gap: '12px',
          }}
        >
          <div>
            <label
              style={{
                fontSize: '11px',
                color: c.textMuted,
                display: 'block',
                marginBottom: '6px',
                letterSpacing: '0.05em',
                textTransform: 'uppercase',
              }}
            >
              Match
            </label>
            <select
              value={selectedMatchId}
              onChange={(e) => onSelect(e.target.value)}
              style={selectStyle}
            >
              <option value="">— select a match —</option>
              {matches.map((m) => (
                <option key={m.match_id} value={m.match_id}>
                  {m.teams.join(' vs ')} (ID: {m.match_id})
                </option>
              ))}
            </select>
          </div>

          <div style={{ display: 'flex', alignItems: 'flex-end' }}>
            <button
              disabled={!selectedMatchId}
              onClick={onAnalyse}
              style={{
                width: '100%',
                padding: '9px 12px',
                background: selectedMatchId ? c.accentMuted : c.accentDim,
                border: `1px solid ${c.accentMuted}`,
                borderRadius: '6px',
                color: selectedMatchId ? '#fff' : c.accent,
                fontSize: '13px',
                fontWeight: 600,
                cursor: selectedMatchId ? 'pointer' : 'not-allowed',
                opacity: selectedMatchId ? 1 : 0.5,
                transition: 'all 0.15s ease',
              }}
            >
              Analyse Match →
            </button>
          </div>
        </div>
      )}
    </Card>
  )
}

// ─── Match Overview (real data) ────────────────────────────────────────────
function MatchOverview({ status, data, errorMessage }) {
  return (
    <Card>
      <SectionHeader label="Match Overview" />

      {status === 'idle' && (
        <Placeholder height={80} label="No match selected." />
      )}

      {status === 'loading' && (
        <StatusMessage text="Loading match data..." type="loading" />
      )}

      {status === 'error' && (
        <StatusMessage text={errorMessage || 'Unable to load match data.'} type="error" />
      )}

      {status === 'success' && data && (
        <div>
          {data.teams.map((team) => (
            <div key={team.team} style={{ marginBottom: '20px' }}>
              <h3
                style={{
                  fontSize: '14px',
                  fontWeight: 600,
                  color: c.textPrimary,
                  marginBottom: '10px',
                  paddingBottom: '6px',
                  borderBottom: `1px solid ${c.border}`,
                }}
              >
                {team.team}
              </h3>
              <div
                style={{
                  display: 'grid',
                  gridTemplateColumns: 'repeat(auto-fit, minmax(120px, 1fr))',
                  gap: '8px',
                }}
              >
                <StatPill label="Goals" value={team.goals} color={team.goals > 0 ? c.green : c.textPrimary} />
                <StatPill label="Shots" value={team.shots} />
                <StatPill label="Total xG" value={typeof team.total_xg === 'number' ? team.total_xg.toFixed(2) : '—'} color={c.accent} />
                <StatPill label="xG / Shot" value={typeof team.average_xg_per_shot === 'number' ? team.average_xg_per_shot.toFixed(3) : '—'} />
                <StatPill label="Passes" value={team.total_passes} />
                <StatPill label="Pass Accuracy" value={typeof team.pass_accuracy === 'number' ? `${team.pass_accuracy.toFixed(1)}%` : '—'} />
                <StatPill label="Carries" value={team.carries} />
                <StatPill label="Pressures" value={team.pressure_events} />
                <StatPill label="Interceptions" value={team.interceptions} />
                <StatPill label="Ball Recoveries" value={team.ball_recoveries} />
                <StatPill label="Clearances" value={team.clearances} />
                <StatPill label="Counterpresses" value={team.counterpressures} />
              </div>
            </div>
          ))}
        </div>
      )}
    </Card>
  )
}

// ─── Custom Recharts tooltip ───────────────────────────────────────────────
function ChartTooltip({ active, payload, label }) {
  if (!active || !payload?.length) return null
  return (
    <div
      style={{
        background: c.bgCard,
        border: `1px solid ${c.border}`,
        borderRadius: '6px',
        padding: '10px 14px',
        fontSize: '12px',
        lineHeight: 1.5,
      }}
    >
      <div style={{ fontWeight: 600, marginBottom: '4px', color: c.textPrimary }}>{label}</div>
      {payload.map((entry) => (
        <div key={entry.dataKey} style={{ color: entry.color }}>
          {entry.name}: {typeof entry.value === 'number' ? entry.value.toFixed(2) : entry.value}
        </div>
      ))}
    </div>
  )
}

// ─── Performance Timeline (Recharts, real data) ────────────────────────────
function PerformanceTimeline({ status, data, errorMessage }) {
  // Transform period data: pivot so each period_label row has both teams' xG
  const chartData = []
  if (status === 'success' && data?.periods) {
    // Discover teams and ordered period labels
    const teams = [...new Set(data.periods.map((p) => p.team))]
    const periodOrder = {}
    data.periods.forEach((p) => { periodOrder[p.period_label] = p.period_number })
    const periodLabels = [...new Set(data.periods.map((p) => p.period_label))]
      .sort((a, b) => periodOrder[a] - periodOrder[b])

    for (const label of periodLabels) {
      const row = { period: label }
      for (const team of teams) {
        const match = data.periods.find((p) => p.period_label === label && p.team === team)
        row[`${team} xG`] = match ? match.total_xg : 0
        row[`${team} Shots`] = match ? match.shots : 0
        row[`${team} Goals`] = match ? match.goals : 0
      }
      chartData.push(row)
    }
  }

  // Shorten long period labels for chart axis
  function shortLabel(label) {
    return label.replace(' (incl. stoppage)', '+')
  }

  return (
    <Card>
      <SectionHeader label="Performance Timeline" badge="Recharts" />

      {status === 'idle' && (
        <Placeholder height={200} label="No match selected." />
      )}

      {status === 'loading' && (
        <StatusMessage text="Loading period metrics..." type="loading" />
      )}

      {status === 'error' && (
        <StatusMessage text={errorMessage || 'Unable to load period metrics.'} type="error" />
      )}

      {status === 'success' && data?.periods && (
        <div>
          {/* xG by period chart */}
          <p style={{ fontSize: '12px', color: c.textSecondary, marginBottom: '12px' }}>
            xG contribution per 15-minute period
          </p>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={chartData} margin={{ top: 4, right: 16, left: 0, bottom: 4 }}>
              <CartesianGrid strokeDasharray="3 3" stroke={c.border} />
              <XAxis
                dataKey="period"
                tickFormatter={shortLabel}
                tick={{ fill: c.textMuted, fontSize: 11 }}
                stroke={c.border}
              />
              <YAxis
                tick={{ fill: c.textMuted, fontSize: 11 }}
                stroke={c.border}
                allowDecimals
              />
              <Tooltip content={<ChartTooltip />} />
              <Legend
                wrapperStyle={{ fontSize: '11px', color: c.textSecondary }}
              />
              {[...new Set(data.periods.map((p) => p.team))].map((team, i) => (
                <Bar
                  key={team}
                  dataKey={`${team} xG`}
                  fill={TEAM_COLORS[i % TEAM_COLORS.length]}
                  radius={[3, 3, 0, 0]}
                  maxBarSize={28}
                />
              ))}
            </BarChart>
          </ResponsiveContainer>

          {/* Period details table */}
          <div style={{ marginTop: '20px', overflowX: 'auto' }}>
            <p style={{ fontSize: '12px', color: c.textSecondary, marginBottom: '8px' }}>
              Detailed period metrics
            </p>
            <table
              style={{
                width: '100%',
                borderCollapse: 'collapse',
                fontSize: '12px',
                color: c.textPrimary,
              }}
            >
              <thead>
                <tr style={{ borderBottom: `1px solid ${c.border}` }}>
                  {['Period', 'Team', 'Goals', 'Shots', 'xG', 'Passes', 'Pass Acc.', 'Carries', 'Pressures'].map((h) => (
                    <th
                      key={h}
                      style={{
                        padding: '6px 8px',
                        textAlign: 'left',
                        fontWeight: 600,
                        color: c.textSecondary,
                        fontSize: '11px',
                        textTransform: 'uppercase',
                        letterSpacing: '0.04em',
                        whiteSpace: 'nowrap',
                      }}
                    >
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {data.periods
                  .slice()
                  .sort((a, b) => a.period_number - b.period_number || a.team.localeCompare(b.team))
                  .map((p, i) => (
                    <tr
                      key={`${p.period_label}-${p.team}`}
                      style={{
                        borderBottom: `1px solid ${c.border}`,
                        background: i % 2 === 0 ? 'transparent' : c.bgSurface,
                      }}
                    >
                      <td style={{ padding: '6px 8px', whiteSpace: 'nowrap' }}>{p.period_label}</td>
                      <td style={{ padding: '6px 8px' }}>{p.team}</td>
                      <td style={{ padding: '6px 8px', color: p.goals > 0 ? c.green : c.textPrimary }}>{p.goals}</td>
                      <td style={{ padding: '6px 8px' }}>{p.shots}</td>
                      <td style={{ padding: '6px 8px', color: c.accent }}>{p.total_xg.toFixed(2)}</td>
                      <td style={{ padding: '6px 8px' }}>{p.total_passes}</td>
                      <td style={{ padding: '6px 8px' }}>{p.pass_accuracy.toFixed(1)}%</td>
                      <td style={{ padding: '6px 8px' }}>{p.carries}</td>
                      <td style={{ padding: '6px 8px' }}>{p.pressure_events}</td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </Card>
  )
}

// ─── Criticality bar — visual representation ───────────────────────────────
function CriticalityBar({ value }) {
  // value is 0–1 (final_criticality)
  const pct = Math.round((value || 0) * 100)
  let barColor = c.green
  if (pct >= 60) barColor = c.red
  else if (pct >= 30) barColor = c.orange
  return (
    <div style={{ display: 'flex', alignItems: 'center', gap: '8px', width: '100%' }}>
      <div
        style={{
          flex: 1,
          height: '6px',
          borderRadius: '3px',
          background: c.bgSurface,
          overflow: 'hidden',
        }}
      >
        <div
          style={{
            width: `${pct}%`,
            height: '100%',
            borderRadius: '3px',
            background: barColor,
            transition: 'width 0.3s ease',
          }}
        />
      </div>
      <span style={{ fontSize: '12px', fontWeight: 600, color: barColor, minWidth: '36px', textAlign: 'right' }}>
        {pct}%
      </span>
    </div>
  )
}

// ─── Critical Periods (real data) ──────────────────────────────────────────
function CriticalPeriods({ status, data, errorMessage }) {
  return (
    <Card>
      <SectionHeader label="Critical Periods" badge="Criticality" />

      {status === 'idle' && (
        <Placeholder height={140} label="No match selected." />
      )}

      {status === 'loading' && (
        <StatusMessage text="Loading critical periods..." type="loading" />
      )}

      {status === 'error' && (
        <StatusMessage text={errorMessage || 'Unable to load critical periods.'} type="error" />
      )}

      {status === 'success' && data?.critical_periods && (
        <div>
          <p style={{ fontSize: '13px', color: c.textSecondary, marginBottom: '16px', lineHeight: 1.5 }}>
            Periods ranked by <strong style={{ color: c.textPrimary }}>final criticality</strong> — a composite of anomaly score (momentum shift) and impact score (goal threat).
          </p>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '12px' }}>
            {data.critical_periods.map((cp) => {
              // Determine accent by criticality level
              let borderAccent = c.border
              if (cp.final_criticality >= 0.6) borderAccent = c.red
              else if (cp.final_criticality >= 0.3) borderAccent = c.orange

              return (
                <div
                  key={`${cp.team}-${cp.period_label}`}
                  style={{
                    background: c.bgSurface,
                    border: `1px solid ${borderAccent}`,
                    borderRadius: '6px',
                    padding: '14px 16px',
                    display: 'flex',
                    flexDirection: 'column',
                    gap: '8px',
                  }}
                >
                  {/* Header row */}
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ fontSize: '13px', fontWeight: 600, color: c.textPrimary }}>
                      {cp.team}
                    </span>
                    <span style={{ fontSize: '11px', color: c.textMuted, background: c.bgCard, padding: '2px 8px', borderRadius: '4px' }}>
                      {cp.period_label}
                    </span>
                  </div>

                  {/* Criticality bar */}
                  <CriticalityBar value={cp.final_criticality} />

                  {/* Scores */}
                  <div style={{ display: 'flex', gap: '12px', fontSize: '11px', color: c.textSecondary }}>
                    <span>Anomaly: <strong style={{ color: c.textPrimary }}>{cp.anomaly_score.toFixed(2)}</strong></span>
                    <span>Impact: <strong style={{ color: c.textPrimary }}>{cp.impact_score.toFixed(2)}</strong></span>
                  </div>

                  {/* Details */}
                  <div style={{ display: 'flex', gap: '10px', fontSize: '11px', color: c.textMuted, flexWrap: 'wrap' }}>
                    <span>Goals: <strong style={{ color: cp.goals > 0 ? c.green : c.textPrimary }}>{cp.goals}</strong></span>
                    <span>Shots: <strong style={{ color: c.textPrimary }}>{cp.shots}</strong></span>
                    <span>xG: <strong style={{ color: c.accent }}>{cp.total_xg.toFixed(2)}</strong></span>
                  </div>

                  {/* Category badges */}
                  <div style={{ display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                    <span
                      style={{
                        fontSize: '10px',
                        fontWeight: 500,
                        padding: '2px 7px',
                        borderRadius: '3px',
                        background: c.accentDim,
                        color: c.accent,
                        border: `1px solid ${c.accentMuted}`,
                      }}
                    >
                      {cp.impact_category}
                    </span>
                    <span
                      style={{
                        fontSize: '10px',
                        fontWeight: 500,
                        padding: '2px 7px',
                        borderRadius: '3px',
                        background: `${c.purple}18`,
                        color: c.purple,
                        border: `1px solid ${c.purple}40`,
                      }}
                    >
                      {cp.criticality_type}
                    </span>
                  </div>
                </div>
              )
            })}
          </div>
        </div>
      )}
    </Card>
  )
}

// ─── Event Evidence (real data) ────────────────────────────────────────────
function EventEvidence({ status, data, errorMessage }) {
  // Colour for event types
  function eventColor(eventType) {
    switch (eventType) {
      case 'Goal': return c.green
      case 'Shot': return c.orange
      case 'Interception': return c.cyan
      case 'Clearance': return c.purple
      case 'Ball Recovery': return c.textSecondary
      case 'Counterpress': return c.accentMuted
      case 'Pressure': return c.textMuted
      case 'Pass': return c.accent
      default: return c.textSecondary
    }
  }

  return (
    <Card>
      <SectionHeader label="Event Evidence" />

      {status === 'idle' && (
        <Placeholder height={140} label="No match selected." />
      )}

      {status === 'loading' && (
        <StatusMessage text="Loading event evidence..." type="loading" />
      )}

      {status === 'error' && (
        <StatusMessage text={errorMessage || 'Unable to load event evidence.'} type="error" />
      )}

      {status === 'success' && data?.periods && (
        <div>
          <p style={{ fontSize: '13px', color: c.textSecondary, marginBottom: '16px', lineHeight: 1.5 }}>
            Key events from the top critical periods — extracted from StatsBomb data by the PlayPulse analytics engine.
          </p>

          {data.periods.map((period) => (
            <div key={`${period.team}-${period.period_label}`} style={{ marginBottom: '20px' }}>
              {/* Period header */}
              <div
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '8px',
                  marginBottom: '10px',
                  paddingBottom: '6px',
                  borderBottom: `1px solid ${c.border}`,
                }}
              >
                <span style={{ fontSize: '13px', fontWeight: 600, color: c.textPrimary }}>
                  {period.team}
                </span>
                <span style={{
                  fontSize: '11px',
                  color: c.textMuted,
                  background: c.bgSurface,
                  padding: '2px 8px',
                  borderRadius: '4px',
                  border: `1px solid ${c.border}`,
                }}>
                  {period.period_label}
                </span>
                <span style={{ fontSize: '11px', color: c.textMuted }}>
                  {period.events.length} events
                </span>
              </div>

              {/* Events table */}
              <div style={{ overflowX: 'auto' }}>
                <table
                  style={{
                    width: '100%',
                    borderCollapse: 'collapse',
                    fontSize: '12px',
                    color: c.textPrimary,
                  }}
                >
                  <thead>
                    <tr style={{ borderBottom: `1px solid ${c.border}` }}>
                      {["Min'", 'Type', 'Player', 'xG', 'Outcome', 'Description'].map((h) => (
                        <th
                          key={h}
                          style={{
                            padding: '5px 8px',
                            textAlign: 'left',
                            fontWeight: 600,
                            color: c.textSecondary,
                            fontSize: '10px',
                            textTransform: 'uppercase',
                            letterSpacing: '0.04em',
                            whiteSpace: 'nowrap',
                          }}
                        >
                          {h}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {period.events.map((ev, i) => (
                      <tr
                        key={i}
                        style={{
                          borderBottom: `1px solid ${c.border}`,
                          background: i % 2 === 0 ? 'transparent' : c.bgSurface,
                        }}
                      >
                        <td style={{ padding: '5px 8px', fontWeight: 600, whiteSpace: 'nowrap' }}>{ev.minute}'</td>
                        <td style={{ padding: '5px 8px' }}>
                          <span
                            style={{
                              fontSize: '10px',
                              fontWeight: 500,
                              padding: '1px 6px',
                              borderRadius: '3px',
                              background: `${eventColor(ev.event_type)}18`,
                              color: eventColor(ev.event_type),
                              border: `1px solid ${eventColor(ev.event_type)}40`,
                              whiteSpace: 'nowrap',
                            }}
                          >
                            {ev.event_type}
                          </span>
                        </td>
                        <td style={{ padding: '5px 8px', whiteSpace: 'nowrap' }}>{ev.player || '—'}</td>
                        <td style={{ padding: '5px 8px', color: ev.xg ? c.accent : c.textMuted }}>
                          {ev.xg != null ? ev.xg.toFixed(2) : '—'}
                        </td>
                        <td style={{ padding: '5px 8px', color: ev.outcome === 'Goal' ? c.green : c.textSecondary }}>
                          {ev.outcome || '—'}
                        </td>
                        <td style={{ padding: '5px 8px', color: c.textSecondary, maxWidth: '300px' }}>
                          {ev.description || '—'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          ))}
        </div>
      )}
    </Card>
  )
}

// ─── Root App ──────────────────────────────────────────────────────────────
export default function App() {
  // ── Navigation state ──
  const [activeTab, setActiveTab] = useState('Dashboard')

  // ── Matches list state ──
  const [matches, setMatches] = useState([])
  const [matchesStatus, setMatchesStatus] = useState('loading')
  const [matchesError, setMatchesError] = useState('')

  // ── Selected match state ──
  const [selectedMatchId, setSelectedMatchId] = useState('')

  // ── Match overview state ──
  const [overviewStatus, setOverviewStatus] = useState('idle')
  const [overviewData, setOverviewData] = useState(null)
  const [overviewError, setOverviewError] = useState('')

  // ── Period metrics state ──
  const [periodsStatus, setPeriodsStatus] = useState('idle')
  const [periodsData, setPeriodsData] = useState(null)
  const [periodsError, setPeriodsError] = useState('')

  // ── Critical periods state ──
  const [criticalStatus, setCriticalStatus] = useState('idle')
  const [criticalData, setCriticalData] = useState(null)
  const [criticalError, setCriticalError] = useState('')

  // ── Event evidence state ──
  const [evidenceStatus, setEvidenceStatus] = useState('idle')
  const [evidenceData, setEvidenceData] = useState(null)
  const [evidenceError, setEvidenceError] = useState('')

  // ── Load available matches on mount ──
  useEffect(() => {
    let cancelled = false

    async function fetchMatches() {
      try {
        setMatchesStatus('loading')
        const data = await getMatches()
        if (!cancelled) {
          setMatches(data.matches || [])
          setMatchesStatus('success')
        }
      } catch (err) {
        if (!cancelled) {
          setMatchesError(err.message)
          setMatchesStatus('error')
        }
      }
    }

    fetchMatches()
    return () => { cancelled = true }
  }, [])

  // ── Analyse handler — fetches ALL data for the selected match ──
  async function handleAnalyse(matchIdOverride) {
    const id = matchIdOverride || selectedMatchId
    if (!id) return

    // Reset all sections to loading, clear stale data
    setOverviewStatus('loading')
    setOverviewError('')
    setOverviewData(null)

    setPeriodsStatus('loading')
    setPeriodsError('')
    setPeriodsData(null)

    setCriticalStatus('loading')
    setCriticalError('')
    setCriticalData(null)

    setEvidenceStatus('loading')
    setEvidenceError('')
    setEvidenceData(null)

    // Fetch all endpoints concurrently
    const fetchOverview = getMatchOverview(id)
      .then((data) => { setOverviewData(data); setOverviewStatus('success') })
      .catch((err) => { setOverviewError(err.message); setOverviewStatus('error') })

    const fetchPeriods = getPeriodMetrics(id)
      .then((data) => { setPeriodsData(data); setPeriodsStatus('success') })
      .catch((err) => { setPeriodsError(err.message); setPeriodsStatus('error') })

    const fetchCritical = getCriticalPeriods(id)
      .then((data) => { setCriticalData(data); setCriticalStatus('success') })
      .catch((err) => { setCriticalError(err.message); setCriticalStatus('error') })

    const fetchEvidence = getEventEvidence(id)
      .then((data) => { setEvidenceData(data); setEvidenceStatus('success') })
      .catch((err) => { setEvidenceError(err.message); setEvidenceStatus('error') })

    await Promise.allSettled([fetchOverview, fetchPeriods, fetchCritical, fetchEvidence])
  }

  // Determine API connection status
  const apiConnected = matchesStatus === 'success'

  return (
    <div style={{ minHeight: '100vh', background: c.bgBase, display: 'flex', flexDirection: 'column' }}>
      {/* Spinner keyframes */}
      <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>

      <Header activeTab={activeTab} onTabChange={setActiveTab} />

      {/* Hero */}
      <div
        style={{
          padding: '40px 32px 28px',
          borderBottom: `1px solid ${c.border}`,
          background: c.bgSurface,
        }}
      >
        <h1
          style={{
            fontSize: '26px',
            fontWeight: 700,
            color: c.textPrimary,
            letterSpacing: '-0.03em',
            marginBottom: '6px',
          }}
        >
          Football Intelligence &amp; Match Analysis
        </h1>
        <p style={{ fontSize: '14px', color: c.textSecondary, maxWidth: '560px', lineHeight: 1.6 }}>
          Select a match below to load StatsBomb event data, performance metrics, and critical period analysis powered by the PlayPulse analytics engine.
        </p>

        {/* Status badges */}
        <div style={{ display: 'flex', gap: '8px', marginTop: '16px', flexWrap: 'wrap' }}>
          {[
            { label: 'FastAPI', color: apiConnected ? c.green : c.red },
            { label: 'StatsBomb Open Data', color: c.green },
            { label: 'Frontend', color: c.green },
            { label: 'API Connection', color: apiConnected ? c.green : c.orange },
          ].map(({ label, color }) => (
            <span
              key={label}
              style={{
                fontSize: '11px',
                fontWeight: 500,
                padding: '3px 9px',
                borderRadius: '12px',
                background: `${color}18`,
                border: `1px solid ${color}40`,
                color,
              }}
            >
              {label}
            </span>
          ))}
        </div>
      </div>

      {/* Main content */}
      <main
        style={{
          flex: 1,
          padding: '28px 32px',
          display: 'grid',
          gridTemplateColumns: '1fr',
          gap: '20px',
          maxWidth: '1280px',
          width: '100%',
          margin: '0 auto',
          boxSizing: 'border-box',
        }}
      >
        {activeTab === 'Dashboard' ? (
          <>
            <MatchSelector
              matches={matches}
              matchesStatus={matchesStatus}
              matchesError={matchesError}
              selectedMatchId={selectedMatchId}
              onSelect={setSelectedMatchId}
              onAnalyse={handleAnalyse}
            />
            <MatchOverview
              status={overviewStatus}
              data={overviewData}
              errorMessage={overviewError}
            />
            <MatchInsights
              overviewStatus={overviewStatus}
              overviewData={overviewData}
              criticalStatus={criticalStatus}
              criticalData={criticalData}
              evidenceStatus={evidenceStatus}
              evidenceData={evidenceData}
            />
            <PerformanceTimeline
              status={periodsStatus}
              data={periodsData}
              errorMessage={periodsError}
            />
            <CriticalPeriods
              status={criticalStatus}
              data={criticalData}
              errorMessage={criticalError}
            />
            <EventEvidence
              status={evidenceStatus}
              data={evidenceData}
              errorMessage={evidenceError}
            />
          </>
        ) : activeTab === 'Matches' ? (
          <MatchesPage
            matches={matches}
            matchesStatus={matchesStatus}
            matchesError={matchesError}
            onAnalyseMatch={(matchId) => {
              setSelectedMatchId(matchId)
              setActiveTab('Dashboard')
              handleAnalyse(matchId)
            }}
          />
        ) : activeTab === 'Teams' ? (
          <TeamsPage
            matches={matches}
            matchesStatus={matchesStatus}
          />
        ) : activeTab === 'About' ? (
          <AboutPage />
        ) : (
          <div style={{ padding: '60px 0' }}>
            <Placeholder height={300} label={`${activeTab} page is coming soon in a future update.`} />
          </div>
        )}
      </main>

      {/* Footer */}
      <footer
        style={{
          padding: '16px 32px',
          borderTop: `1px solid ${c.border}`,
          background: c.bgSurface,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          flexWrap: 'wrap',
          gap: '8px',
        }}
      >
        <span style={{ fontSize: '12px', color: c.textMuted }}>
          PlayPulse · PeddieHacks 2026 · StatsBomb Open Data
        </span>
        <span style={{ fontSize: '12px', color: c.textMuted }}>
          Backend: http://127.0.0.1:8000
        </span>
      </footer>
    </div>
  )
}
