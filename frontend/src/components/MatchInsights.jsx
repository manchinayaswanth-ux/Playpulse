import React from 'react';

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

export default function MatchInsights({ 
  overviewStatus, overviewData, 
  criticalStatus, criticalData, 
  evidenceStatus, evidenceData 
}) {
  const isIdle = overviewStatus === 'idle' || criticalStatus === 'idle' || evidenceStatus === 'idle';
  const isLoading = overviewStatus === 'loading' || criticalStatus === 'loading' || evidenceStatus === 'loading';
  const isError = overviewStatus === 'error' || criticalStatus === 'error' || evidenceStatus === 'error';

  if (isIdle) {
    return (
      <Card>
        <SectionHeader label="Match Insights" />
        <Placeholder height={140} label="No match selected." />
      </Card>
    );
  }

  if (isLoading) {
    return (
      <Card>
        <SectionHeader label="Match Insights" />
        <StatusMessage text="Generating insights..." type="loading" />
      </Card>
    );
  }

  if (isError) {
    return (
      <Card>
        <SectionHeader label="Match Insights" />
        <StatusMessage text="Unable to load insights due to an error fetching data." type="error" />
      </Card>
    );
  }

  // 1. Key Turning Point
  const topPeriod = criticalData?.critical_periods?.[0];
  let turningPointText = "";
  if (topPeriod) {
    const goalsTxt = topPeriod.goals > 0 ? `scored ${topPeriod.goals} goals from ${topPeriod.shots} shots and generated` : `produced ${topPeriod.shots} shots and`;
    turningPointText = `${topPeriod.team}'s most critical period came between ${topPeriod.period_label}, where they ${goalsTxt} ${topPeriod.total_xg.toFixed(2)} xG.`;
  }

  // 2. Match Style Comparison
  let styleInsights = [];
  if (overviewData?.teams?.length === 2) {
    const [teamA, teamB] = overviewData.teams;
    
    // Passing
    if (teamA.total_passes > teamB.total_passes * 1.2) {
      styleInsights.push(`${teamA.team} recorded more possession activity, completing considerably more passing actions than ${teamB.team}.`);
    } else if (teamB.total_passes > teamA.total_passes * 1.2) {
      styleInsights.push(`${teamB.team} recorded more possession activity, completing considerably more passing actions than ${teamA.team}.`);
    }

    // Pressure
    if (teamA.pressure_events > teamB.pressure_events * 1.2) {
      styleInsights.push(`${teamA.team} recorded substantially more pressure events.`);
    } else if (teamB.pressure_events > teamA.pressure_events * 1.2) {
      styleInsights.push(`${teamB.team} recorded substantially more pressure events.`);
    }

    // xG
    if (teamA.total_xg > teamB.total_xg * 1.2) {
      styleInsights.push(`${teamA.team} generated the higher-quality scoring opportunities based on xG.`);
    } else if (teamB.total_xg > teamA.total_xg * 1.2) {
      styleInsights.push(`${teamB.team} generated the higher-quality scoring opportunities based on xG.`);
    }
  }

  // 3. Result vs Chance Quality
  let finishingInsights = [];
  if (overviewData?.teams) {
    overviewData.teams.forEach(team => {
      const diff = team.goals - team.total_xg;
      if (diff > 0.5) {
        finishingInsights.push(`${team.team} scored ${team.goals} goals from ${team.total_xg.toFixed(2)} xG, finishing above their expected goal output.`);
      } else if (diff < -0.5) {
        finishingInsights.push(`${team.team} scored ${team.goals} goals from ${team.total_xg.toFixed(2)} xG, finishing below their expected goal output.`);
      } else {
        finishingInsights.push(`${team.team} scored ${team.goals} goals from ${team.total_xg.toFixed(2)} xG, finishing in line with their expected goal output.`);
      }
    });
  }

  // 4. Supporting Events
  let supportingEvents = [];
  if (topPeriod && evidenceData?.periods) {
    const periodEvidence = evidenceData.periods.find(
      p => p.team === topPeriod.team && p.period_label === topPeriod.period_label
    );
    if (periodEvidence && periodEvidence.events) {
      const events = periodEvidence.events;
      const prioritySort = (a, b) => {
        const pA = getEventPriority(a);
        const pB = getEventPriority(b);
        if (pA !== pB) return pA - pB;
        return a.minute - b.minute;
      };

      const getEventPriority = (ev) => {
        if (ev.event_type === 'Goal') return 1;
        if (ev.outcome === 'Goal Assist' || ev.description?.includes('assist')) return 2;
        if (ev.event_type === 'Shot') return 3;
        if (ev.event_type === 'Interception' || ev.event_type === 'Ball Recovery') return 4;
        if (ev.event_type === 'Counterpress' || ev.event_type === 'Pressure') return 5;
        return 6;
      };

      supportingEvents = [...events].sort(prioritySort).slice(0, 5);
    }
  }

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
      <SectionHeader label="Match Insights" />
      
      <div style={{ display: 'grid', gridTemplateColumns: '1fr', gap: '20px' }}>
        
        {/* Key Turning Point */}
        {topPeriod && (
          <div style={{ background: c.bgSurface, border: `1px solid ${c.border}`, borderRadius: '6px', padding: '20px' }}>
            <h3 style={{ fontSize: '14px', fontWeight: 600, color: c.orange, marginBottom: '12px', display: 'flex', alignItems: 'center', gap: '6px' }}>
              🔥 KEY TURNING POINT
            </h3>
            <div style={{ fontSize: '16px', fontWeight: 600, color: c.textPrimary, marginBottom: '8px' }}>
              {topPeriod.team} • {topPeriod.period_label}
            </div>
            <p style={{ fontSize: '14px', color: c.textSecondary, marginBottom: '16px', lineHeight: 1.6 }}>
              {turningPointText}
            </p>
            <div style={{ display: 'flex', gap: '16px', flexWrap: 'wrap', borderTop: `1px solid ${c.border}`, paddingTop: '12px' }}>
              <span style={{ fontSize: '13px', color: c.textPrimary }}>Criticality <strong style={{color: c.accent}}>{Math.round(topPeriod.final_criticality * 100)}%</strong></span>
              <span style={{ fontSize: '13px', color: c.textMuted }}>•</span>
              <span style={{ fontSize: '13px', color: c.textPrimary }}>{topPeriod.goals} Goals</span>
              <span style={{ fontSize: '13px', color: c.textMuted }}>•</span>
              <span style={{ fontSize: '13px', color: c.textPrimary }}>{topPeriod.shots} Shots</span>
              <span style={{ fontSize: '13px', color: c.textMuted }}>•</span>
              <span style={{ fontSize: '13px', color: c.textPrimary }}>{topPeriod.total_xg.toFixed(2)} xG</span>
            </div>
          </div>
        )}

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(300px, 1fr))', gap: '20px' }}>
          {/* Match Style */}
          <div style={{ background: c.bgSurface, border: `1px solid ${c.border}`, borderRadius: '6px', padding: '20px' }}>
            <h3 style={{ fontSize: '13px', fontWeight: 600, color: c.textPrimary, marginBottom: '12px', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
              Match Style
            </h3>
            <ul style={{ paddingLeft: '20px', margin: 0, fontSize: '13px', color: c.textSecondary, lineHeight: 1.6 }}>
              {styleInsights.length > 0 ? styleInsights.map((insight, i) => (
                <li key={i} style={{ marginBottom: '8px' }}>{insight}</li>
              )) : (
                <li>The match exhibited balanced characteristics between the two teams.</li>
              )}
            </ul>
          </div>

          {/* Finishing vs xG */}
          <div style={{ background: c.bgSurface, border: `1px solid ${c.border}`, borderRadius: '6px', padding: '20px' }}>
            <h3 style={{ fontSize: '13px', fontWeight: 600, color: c.textPrimary, marginBottom: '12px', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
              Finishing vs xG
            </h3>
            <ul style={{ paddingLeft: '20px', margin: 0, fontSize: '13px', color: c.textSecondary, lineHeight: 1.6 }}>
              {finishingInsights.map((insight, i) => (
                <li key={i} style={{ marginBottom: '8px' }}>{insight}</li>
              ))}
            </ul>
          </div>
        </div>

        {/* Supporting Events */}
        {supportingEvents.length > 0 && (
          <div style={{ background: c.bgSurface, border: `1px solid ${c.border}`, borderRadius: '6px', padding: '20px' }}>
            <h3 style={{ fontSize: '13px', fontWeight: 600, color: c.textPrimary, marginBottom: '12px', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
              Supporting Events ({topPeriod.team} • {topPeriod.period_label})
            </h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {supportingEvents.map((ev, i) => (
                <div key={i} style={{ display: 'flex', alignItems: 'center', gap: '12px', fontSize: '12px', padding: '8px', border: `1px solid ${c.border}`, borderRadius: '4px', background: c.bgCard }}>
                  <span style={{ fontWeight: 600, color: c.textPrimary, width: '30px' }}>{ev.minute}'</span>
                  <span style={{
                    fontSize: '10px',
                    fontWeight: 500,
                    padding: '2px 6px',
                    borderRadius: '3px',
                    background: `${eventColor(ev.event_type)}18`,
                    color: eventColor(ev.event_type),
                    border: `1px solid ${eventColor(ev.event_type)}40`,
                    whiteSpace: 'nowrap',
                  }}>
                    {ev.event_type}
                  </span>
                  <span style={{ color: c.textSecondary, flex: 1 }}>{ev.description || '—'}</span>
                </div>
              ))}
            </div>
          </div>
        )}

      </div>
    </Card>
  )
}
