export default function Header() {
  return (
    <header className="border-b border-slate-800/80 bg-[#0b0d12]/80 backdrop-blur">
      <div className="mx-auto flex max-w-6xl flex-col gap-1 px-6 py-6">
        <div className="flex items-center gap-2">
          <span className="inline-block h-2.5 w-2.5 rounded-full bg-emerald-400" />
          <h1 className="text-2xl font-semibold tracking-tight text-slate-50">
            PlayPulse
          </h1>
        </div>
        <p className="text-sm text-slate-400">
          Football Intelligence &amp; Match Analysis
        </p>
      </div>
    </header>
  )
}
