import Link from "next/link";

export function Header() {
  return (
    <header className="border-b border-zinc-800/80 bg-zinc-950/90 backdrop-blur">
      <div className="mx-auto flex max-w-5xl items-center justify-between px-4 py-4 sm:px-6">
        <Link href="/" className="flex items-center gap-2.5 group">
          <span className="flex h-8 w-8 items-center justify-center rounded-md border border-emerald-500/40 bg-emerald-500/10 font-mono text-sm font-bold text-emerald-400">
            MP
          </span>
          <span className="text-lg font-semibold tracking-tight text-zinc-100 group-hover:text-white">
            ModelPit
          </span>
          <span className="hidden rounded-full border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 font-mono text-[10px] font-medium uppercase tracking-wider text-amber-300 sm:inline-block">
            Paper
          </span>
        </Link>

        <nav className="flex items-center gap-1 text-sm sm:gap-2">
          <Link
            href="/"
            className="rounded-md px-3 py-1.5 text-zinc-300 transition hover:bg-zinc-900 hover:text-white"
          >
            Home
          </Link>
          <Link
            href="/admin/snapshots"
            className="rounded-md px-3 py-1.5 text-zinc-300 transition hover:bg-zinc-900 hover:text-white"
          >
            Snapshots
          </Link>
          <Link
            href="/admin/decisions"
            className="rounded-md px-3 py-1.5 text-zinc-300 transition hover:bg-zinc-900 hover:text-white"
          >
            Decisions
          </Link>
        </nav>
      </div>
    </header>
  );
}
