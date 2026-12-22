"use client";

import { useCallback, useEffect, useState } from "react";
import { apiFetch, SnapshotsResponse } from "@/lib/api";

function formatUsd(value: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: value < 10 ? 4 : 2,
    maximumFractionDigits: value < 10 ? 4 : 2,
  }).format(value);
}

function formatCompactUsd(value: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    notation: "compact",
    maximumFractionDigits: 2,
  }).format(value);
}

export default function SnapshotsAdminPage() {
  const [data, setData] = useState<SnapshotsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [fetching, setFetching] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadSnapshots = useCallback(async () => {
    setError(null);
    try {
      const response = await apiFetch<SnapshotsResponse>(
        "/api/admin/snapshots?limit=60"
      );
      setData(response);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Failed to load snapshots from backend."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    apiFetch<SnapshotsResponse>("/api/admin/snapshots?limit=60")
      .then((response) => {
        if (active) {
          setData(response);
          setError(null);
        }
      })
      .catch((err) => {
        if (active) {
          setError(
            err instanceof Error
              ? err.message
              : "Failed to load snapshots from backend."
          );
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  async function handleFetchNow() {
    setFetching(true);
    setError(null);
    try {
      await apiFetch("/api/cron/snapshot", { method: "POST" });
      await loadSnapshots();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to capture snapshot."
      );
    } finally {
      setFetching(false);
    }
  }

  return (
    <div className="space-y-8">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div className="space-y-1.5">
          <p className="font-mono text-xs uppercase tracking-wider text-emerald-400">
            Day 2 · Admin Check
          </p>
          <h1 className="text-3xl font-bold tracking-tight text-white">
            Market Snapshots
          </h1>
          <p className="text-sm text-zinc-400">
            One identical timestamped snapshot saved every 4 hours for all AI
            models.
          </p>
        </div>

        <button
          type="button"
          onClick={handleFetchNow}
          disabled={fetching}
          className="inline-flex items-center justify-center rounded-lg bg-emerald-500 px-4 py-2 text-sm font-semibold text-zinc-950 transition hover:bg-emerald-400 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {fetching ? "Fetching..." : "Fetch Snapshot Now"}
        </button>
      </div>

      {data && (
        <div className="grid gap-3 sm:grid-cols-3">
          <div className="rounded-xl border border-zinc-800 bg-zinc-900/50 p-4">
            <p className="text-xs text-zinc-400">Saved snapshot batches</p>
            <p className="mt-1 font-mono text-2xl font-bold text-white">
              {data.batch_count}
            </p>
          </div>
          <div className="rounded-xl border border-zinc-800 bg-zinc-900/50 p-4">
            <p className="text-xs text-zinc-400">Rows shown</p>
            <p className="mt-1 font-mono text-2xl font-bold text-white">
              {data.rows.length}
            </p>
          </div>
          <div className="rounded-xl border border-zinc-800 bg-zinc-900/50 p-4">
            <p className="text-xs text-zinc-400">Day 2 gate (2+ snapshots)</p>
            <p
              className={`mt-1 font-mono text-sm font-semibold ${
                data.batch_count >= 2 ? "text-emerald-400" : "text-amber-300"
              }`}
            >
              {data.batch_count >= 2
                ? "PASSED"
                : `${data.batch_count} / 2 saved`}
            </p>
          </div>
        </div>
      )}

      {error && (
        <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
          {error}
        </div>
      )}

      <div className="overflow-x-auto rounded-xl border border-zinc-800 bg-zinc-900/40">
        <table className="min-w-full divide-y divide-zinc-800 text-left text-sm">
          <thead className="bg-zinc-900/80 text-xs uppercase tracking-wider text-zinc-400">
            <tr>
              <th className="px-4 py-3">ID</th>
              <th className="px-4 py-3">Time (UTC)</th>
              <th className="px-4 py-3">Token</th>
              <th className="px-4 py-3 text-right">Price</th>
              <th className="px-4 py-3 text-right">24h Change</th>
              <th className="px-4 py-3 text-right">24h Volume</th>
              <th className="px-4 py-3">Batch</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-zinc-800/70">
            {loading ? (
              <tr>
                <td colSpan={7} className="px-4 py-8 text-center text-zinc-400">
                  Loading snapshots...
                </td>
              </tr>
            ) : !data || data.rows.length === 0 ? (
              <tr>
                <td colSpan={7} className="px-4 py-8 text-center text-zinc-400">
                  No snapshots saved yet. Click &ldquo;Fetch Snapshot Now&rdquo;
                  to record your first market snapshot.
                </td>
              </tr>
            ) : (
              data.rows.map((row) => (
                <tr key={row.id} className="hover:bg-zinc-900/60">
                  <td className="px-4 py-3 font-mono text-xs text-zinc-500">
                    {row.id}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 font-mono text-xs text-zinc-300">
                    {new Date(row.time).toISOString().replace("T", " ").slice(0, 19)}
                  </td>
                  <td className="px-4 py-3 font-semibold text-white">
                    {row.token}
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-zinc-100">
                    {formatUsd(row.price)}
                  </td>
                  <td
                    className={`px-4 py-3 text-right font-mono ${
                      row.change_24h >= 0 ? "text-emerald-400" : "text-rose-400"
                    }`}
                  >
                    {row.change_24h >= 0 ? "+" : ""}
                    {row.change_24h.toFixed(2)}%
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-zinc-300">
                    {formatCompactUsd(row.volume)}
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-zinc-500">
                    {row.batch_id}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
