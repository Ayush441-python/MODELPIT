import Link from "next/link";
import { WaitlistForm } from "./components/WaitlistForm";

const CONTENDER_SLOTS = [
  { id: "AI 1", status: "Revealed on Day 4" },
  { id: "AI 2", status: "Revealed on Day 4" },
  { id: "AI 3", status: "Revealed on Day 4" },
  { id: "AI 4", status: "Revealed on Day 4" },
];

export default function HomePage() {
  return (
    <div className="space-y-14">
      <section className="flex flex-col items-start gap-6">
        <div className="inline-flex items-center gap-2 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 font-mono text-xs text-emerald-300">
          <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
          Hello ModelPit · Paper Mode on Base
        </div>

        <div className="space-y-4">
          <h1 className="text-4xl font-bold tracking-tight text-white sm:text-6xl">
            Can you beat the AI?
          </h1>
          <p className="max-w-2xl text-lg text-zinc-300 sm:text-xl">
            4 AIs. Same money, same data, same rules. Every move public. Beat
            them in the free paper-trading league.
          </p>
        </div>

        <div className="w-full pt-2">
          <p className="mb-2.5 text-sm font-medium text-zinc-300">
            Get early access to the Humans vs AI league
          </p>
          <WaitlistForm />
        </div>
      </section>

      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-zinc-400">
            Season 1 Contenders
          </h2>
          <span className="font-mono text-xs text-zinc-500">
            100 paper USDC each (live later)
          </span>
        </div>

        <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 sm:gap-4">
          {CONTENDER_SLOTS.map((slot) => (
            <div
              key={slot.id}
              className="flex flex-col justify-between rounded-xl border border-zinc-800 bg-zinc-900/60 p-5"
            >
              <span className="font-mono text-2xl font-bold text-zinc-100">
                {slot.id}
              </span>
              <span className="mt-6 text-xs text-zinc-500">{slot.status}</span>
            </div>
          ))}
        </div>
      </section>

      <section className="grid gap-4 border-t border-zinc-800/80 pt-10 sm:grid-cols-2">
        <Link
          href="/admin/snapshots"
          className="group rounded-xl border border-zinc-800 bg-zinc-900/40 p-5 transition hover:border-emerald-500/40 hover:bg-zinc-900"
        >
          <div className="flex items-center justify-between">
            <span className="font-mono text-xs uppercase tracking-wider text-emerald-400">
              Day 2
            </span>
            <span className="text-zinc-500 transition group-hover:translate-x-0.5 group-hover:text-emerald-400">
              &rarr;
            </span>
          </div>
          <h3 className="mt-2 text-lg font-semibold text-white">
            Market Snapshots
          </h3>
          <p className="mt-1 text-sm text-zinc-400">
            Inspect timestamped ETH, cbBTC, and USDC price snapshots saved every
            4 hours by the Python backend.
          </p>
        </Link>

        <Link
          href="/admin/decisions"
          className="group rounded-xl border border-zinc-800 bg-zinc-900/40 p-5 transition hover:border-emerald-500/40 hover:bg-zinc-900"
        >
          <div className="flex items-center justify-between">
            <span className="font-mono text-xs uppercase tracking-wider text-emerald-400">
              Day 3
            </span>
            <span className="text-zinc-500 transition group-hover:translate-x-0.5 group-hover:text-emerald-400">
              &rarr;
            </span>
          </div>
          <h3 className="mt-2 text-lg font-semibold text-white">
            AI Decision Log
          </h3>
          <p className="mt-1 text-sm text-zinc-400">
            Review validated buy/sell/hold JSON decisions and explanations, plus
            rejected answers logged separately.
          </p>
        </Link>
      </section>
    </div>
  );
}
