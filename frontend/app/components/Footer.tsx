export function Footer() {
  return (
    <footer className="mt-auto border-t border-zinc-800/80 bg-zinc-950">
      <div className="mx-auto flex max-w-5xl flex-col gap-2 px-4 py-6 text-xs text-zinc-400 sm:flex-row sm:items-center sm:justify-between sm:px-6">
        <p>
          An experiment with the team&apos;s own money. Not financial advice. AIs
          often lose money.
        </p>
        <p className="font-mono text-zinc-500">@modelpit_io · Base</p>
      </div>
    </footer>
  );
}
