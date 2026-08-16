// Generic placeholder shell for a dashboard section. Step 15A only
// establishes structure/layout — no data, no charts, no API calls yet.
export default function SectionPlaceholder({ title, description, minHeight = 'min-h-40' }) {
  return (
    <section className="rounded-xl border border-slate-800 bg-slate-900/40 p-5">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-300">
        {title}
      </h2>
      {description && (
        <p className="mt-1 text-xs text-slate-500">{description}</p>
      )}
      <div
        className={`mt-4 flex ${minHeight} items-center justify-center rounded-lg border border-dashed border-slate-800 text-xs text-slate-600`}
      >
        Coming soon
      </div>
    </section>
  )
}
