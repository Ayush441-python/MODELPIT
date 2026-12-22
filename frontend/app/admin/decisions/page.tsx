"use client";

import { useCallback, useEffect, useState } from "react";
import { apiFetch, DecisionsResponse, ErrorsResponse } from "@/lib/api";

const ACTION_STYLES: Record<string, string> = {
  buy: "border-emerald-500/40 bg-emerald-500/10 text-emerald-300",
  sell: "border-rose-500/40 bg-rose-500/10 text-rose-300",
  hold: "border-zinc-600 bg-zinc-800 text-zinc-200",
};

export default function DecisionsAdminPage() {
  const [decisions, setDecisions] = useState<DecisionsResponse | null>(null);
  const [errors, setErrors] = useState<ErrorsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [banner, setBanner] = useState<{
    type: "success" | "error";
    message: string;
  } | null>(null);

  const loadData = useCallback(async () => {
    try {
      const [decRes, errRes] = await Promise.all([
        apiFetch<DecisionsResponse>("/api/admin/decisions?limit=50"),
        apiFetch<ErrorsResponse>("/api/admin/errors?limit=50"),
      ]);
      setDecisions(decRes);
      setErrors(errRes);
    } catch (err) {
      setBanner({
        type: "error",
        message:
          err instanceof Error
            ? err.message
            : "Failed to load decisions from backend.",
      });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    Promise.all([
      apiFetch<DecisionsResponse>("/api/admin/decisions?limit=50"),
      apiFetch<ErrorsResponse>("/api/admin/errors?limit=50"),
    ])
      .then(([decRes, errRes]) => {
        if (active) {
          setDecisions(decRes);
          setErrors(errRes);
        }
      })
      .catch((err) => {
        if (active) {
          setBanner({
            type: "error",
            message:
              err instanceof Error
                ? err.message
                : "Failed to load decisions from backend.",
          });
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  async function handleRunDecision() {
    setRunning(true);
    setBanner(null);
    try {
      await apiFetch("/api/agents/decide", {
        method: "POST",
        body: JSON.stringify({ model_id: "model-a" }),
      });
      setBanner({
        type: "success",
        message: "Valid paper decision saved from model-a.",
      });
    } catch (err) {
      setBanner({
        type: "error",
        message:
          err instanceof Error
            ? `Rejected/logged: ${err.message}`
            : "Decision failed and was logged.",
      });
    } finally {
      await loadData();
      setRunning(false);
    }
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div className="space-y-1.5">
          <div className="flex items-center gap-2">
            <p className="font-mono text-xs uppercase tracking-wider text-emerald-400">
              Day 3 · Admin Check
            </p>
            <span className="rounded border border-amber-500/30 bg-amber-500/10 px-1.5 py-0.5 font-mono text-[10px] uppercase text-amber-300">
              Paper
            </span>
          </div>
          <h1 className="text-3xl font-bold tracking-tight text-white">
            AI Decisions
          </h1>
          <p className="text-sm text-zinc-400">
            Validated JSON decisions appear below. Invalid answers and API
            errors are logged separately and never executed.
          </p>
        </div>

        <button
          type="button"
          onClick={handleRunDecision}
          disabled={running}
          className="inline-flex items-center justify-center rounded-lg bg-emerald-500 px-4 py-2 text-sm font-semibold text-zinc-950 transition hover:bg-emerald-400 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {running ? "Running model-a..." : "Run Decision (model-a)"}
        </button>
      </div>

      {banner && (
        <div
          className={`rounded-lg border px-4 py-3 text-sm ${
            banner.type === "success"
              ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
              : "border-rose-500/30 bg-rose-500/10 text-rose-300"
          }`}
        >
          {banner.message}
        </div>
      )}

      <section className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold text-white">
            Valid Decisions ({decisions?.count ?? 0})
          </h2>
        </div>

        {loading ? (
          <div className="rounded-xl border border-zinc-800 bg-zinc-900/40 p-6 text-sm text-zinc-400">
            Loading decisions...
          </div>
        ) : !decisions || decisions.decisions.length === 0 ? (
          <div className="rounded-xl border border-zinc-800 bg-zinc-900/40 p-6 text-sm text-zinc-400">
            No valid decisions yet. Make sure a market snapshot exists and{" "}
            <code className="rounded bg-zinc-800 px-1.5 py-0.5 text-zinc-200">
              GROQ_API_KEY
            </code>{" "}
            is set in{" "}
            <code className="rounded bg-zinc-800 px-1.5 py-0.5 text-zinc-200">
              .env
            </code>
            , then click &ldquo;Run Decision&rdquo;.
          </div>
        ) : (
          <div className="space-y-3">
            {decisions.decisions.map((d) => (
              <article
                key={d.id}
                className="rounded-xl border border-zinc-800 bg-zinc-900/50 p-5 space-y-3"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-sm font-semibold text-white">
                      {d.model_id}
                    </span>
                    <span className="font-mono text-xs text-zinc-500">
                      ({d.model_version})
                    </span>
                    <span
                      className={`rounded-md border px-2 py-0.5 font-mono text-xs font-semibold uppercase ${
                        ACTION_STYLES[d.action] || ACTION_STYLES.hold
                      }`}
                    >
                      {d.action}
                    </span>
                    <span className="font-mono text-sm font-semibold text-zinc-100">
                      {d.token}
                    </span>
                    <span className="font-mono text-xs text-zinc-400">
                      {d.percent_of_wallet}% of wallet
                    </span>
                  </div>

                  <span className="font-mono text-xs text-zinc-500">
                    {new Date(d.created_at)
                      .toISOString()
                      .replace("T", " ")
                      .slice(0, 19)}{" "}
                    UTC · {d.latency_ms}ms
                  </span>
                </div>

                <p className="text-sm leading-relaxed text-zinc-200">
                  &ldquo;{d.explanation}&rdquo;
                </p>

                <p className="font-mono text-[11px] text-zinc-500">
                  Snapshot: {d.snapshot_batch_id} · Mode: Paper · Decision #
                  {d.id}
                </p>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="space-y-3 border-t border-zinc-800/80 pt-8">
        <h2 className="text-lg font-semibold text-white">
          Rejected &amp; Error Log ({errors?.count ?? 0})
        </h2>
        <p className="text-xs text-zinc-400">
          Every malformed JSON response, schema violation (e.g. &gt;25% trade
          size or disallowed token), or failed API call is recorded here and
          never executed.
        </p>

        {!errors || errors.errors.length === 0 ? (
          <div className="rounded-xl border border-zinc-800 bg-zinc-900/30 p-5 text-sm text-zinc-500">
            No rejected decisions or errors logged yet.
          </div>
        ) : (
          <div className="space-y-3">
            {errors.errors.map((e) => (
              <div
                key={e.id}
                className="rounded-xl border border-rose-500/25 bg-rose-500/5 p-4 space-y-2"
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="rounded border border-rose-500/40 bg-rose-500/10 px-2 py-0.5 font-mono text-[11px] font-semibold text-rose-300">
                      {e.error_type}
                    </span>
                    <span className="font-mono text-xs text-zinc-300">
                      {e.model_id}
                    </span>
                  </div>
                  <span className="font-mono text-xs text-zinc-500">
                    {new Date(e.created_at)
                      .toISOString()
                      .replace("T", " ")
                      .slice(0, 19)}{" "}
                    UTC · {e.latency_ms}ms
                  </span>
                </div>
                <p className="text-xs text-rose-200">{e.message}</p>
                {e.raw_response && (
                  <pre className="overflow-x-auto rounded-lg border border-zinc-800 bg-zinc-950 p-3 font-mono text-xs text-zinc-400">
                    {e.raw_response}
                  </pre>
                )}
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
