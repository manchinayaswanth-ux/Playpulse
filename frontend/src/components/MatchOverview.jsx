// Renders GET /api/matches/{match_id} data exactly as the backend
// returns it — every stat shown below is a real field from that
// response (metrics.py, Step 9). Nothing here is calculated in the
// frontend; fields not provided by the API are simply not shown.

const STAT_FIELDS = [
  { key: 'goals', label: 'Goals', format: (v) => v },
  { key: 'shots', label: 'Shots', format: (v) => v },
  { key: 'total_xg', label: 'Total xG', format: (v) => v.toFixed(2) },
  { key: 'average_xg_per_shot', label: 'xG / Shot', format: (v) => v.toFixed(2) },
  { key: 'total_passes', label: 'Passes', format: (v) => v },
  { key: 'successful_passes', label: 'Successful Passes', format: (v) => v },
  { key: 'pass_accuracy', label: 'Pass Accuracy', format: (v) => `${v.toFixed(1)}%` },
  { key: 'carries', label: 'Carries', format: (v) => v },
  { key: 'pressure_events', label: 'Pressure Events', format: (v) => v },
  { key: 'pressure_duration', label: 'Pressure Duration', format: (v) => `${v.toFixed(1)}s` },
  { key: 'counterpressures', label: 'Counterpressures', format: (v) => v },
  { key: 'interceptions', label: 'Interceptions', format: (v) => v },
  { key: 'ball_recoveries', label: 'Ball Recoveries', format: (v) => v },
  { key: 'clearances', label: 'Clearances', format: (v) => v },
]

function TeamCard({ team }) {
  return (
    <div className="rounded-lg border border-slate-800 bg-slate-950/60 p-4">
      <h3 className="mb-3 text-sm font-semibold text-slate-100">{team.team}</h3>
      <dl className="grid grid-cols-2 gap-x-4 gap-y-2 sm:grid-cols-3">
        {STAT_FIELDS.filter(({ key }) => team[key] !== undefined).map(({ key, label, format }) => (
          <div key={key}>
            <dt className="text-[11px] uppercase tracking-wide text-slate-500">{label}</dt>
            <dd className="text-sm font-medium text-slate-200">{format(team[key])}</dd>
          </div>
        ))}
      </dl>
    </div>
  )
}

export default function MatchOverview({ status, data, errorMessage }) {
  return (
    <section className="rounded-xl border border-slate-800 bg-slate-900/40 p-5">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-300">
        Match Overview
      </h2>
      <p className="mt-1 text-xs text-slate-500">
        Goals, xG, passing, and other team-level stats for the selected match.
      </p>

      <div className="mt-4">
        {status === 'idle' && (
          <div className="flex min-h-40 items-center justify-center rounded-lg border border-dashed border-slate-800 text-xs text-slate-600">
            No match selected.
          </div>
        )}

        {status === 'loading' && (
          <div className="flex min-h-40 items-center justify-center rounded-lg border border-dashed border-slate-800 text-xs text-slate-500">
            Loading match data...
          </div>
        )}

        {status === 'error' && (
          <div className="flex min-h-40 flex-col items-center justify-center gap-1 rounded-lg border border-dashed border-rose-900/60 text-xs text-rose-400">
            <span>Unable to load match data.</span>
            {errorMessage && <span className="text-rose-500/80">{errorMessage}</span>}
          </div>
        )}

        {status === 'success' && data && (
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {data.teams.map((team) => (
              <TeamCard key={team.team} team={team} />
            ))}
          </div>
        )}
      </div>
    </section>
  )
}
