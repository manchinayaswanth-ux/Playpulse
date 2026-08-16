// Placeholder match selector for Step 15A.
// Not wired to the API yet — that happens in a later step.
export default function MatchSelector() {
  return (
    <section className="rounded-xl border border-slate-800 bg-slate-900/40 p-5">
      <label className="mb-2 block text-xs font-medium uppercase tracking-wide text-slate-500">
        Select Match
      </label>
      <div
        className="flex w-full max-w-sm items-center justify-between rounded-lg border border-slate-700 bg-slate-900 px-4 py-2.5 text-sm text-slate-300"
        aria-disabled="true"
      >
        <span>Japan vs Spain</span>
        <span className="text-slate-500">▾</span>
      </div>
      <p className="mt-2 text-xs text-slate-600">
        Match data will be connected to the PlayPulse API in a later step.
      </p>
    </section>
  )
}
