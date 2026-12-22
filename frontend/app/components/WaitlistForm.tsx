"use client";

import { FormEvent, useState } from "react";
import { apiFetch } from "@/lib/api";

interface WaitlistResponse {
  ok: boolean;
  already_joined: boolean;
  message: string;
  email: string;
}

export function WaitlistForm() {
  const [email, setEmail] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [status, setStatus] = useState<{
    type: "success" | "error";
    message: string;
  } | null>(null);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = email.trim();
    if (!trimmed) return;

    setSubmitting(true);
    setStatus(null);
    try {
      const data = await apiFetch<WaitlistResponse>("/api/waitlist", {
        method: "POST",
        body: JSON.stringify({ email: trimmed }),
      });
      setStatus({ type: "success", message: data.message });
      if (!data.already_joined) {
        setEmail("");
      }
    } catch (err) {
      setStatus({
        type: "error",
        message:
          err instanceof Error
            ? err.message
            : "Could not join waitlist right now. Please try again.",
      });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={handleSubmit} className="w-full max-w-md space-y-3">
      <div className="flex flex-col gap-2 sm:flex-row">
        <label htmlFor="waitlist-email" className="sr-only">
          Email address
        </label>
        <input
          id="waitlist-email"
          type="email"
          required
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="you@example.com"
          className="flex-1 rounded-lg border border-zinc-700 bg-zinc-900 px-4 py-2.5 text-sm text-zinc-100 placeholder-zinc-500 outline-none transition focus:border-emerald-500 focus:ring-2 focus:ring-emerald-500/20"
        />
        <button
          type="submit"
          disabled={submitting}
          className="rounded-lg bg-emerald-500 px-5 py-2.5 text-sm font-semibold text-zinc-950 transition hover:bg-emerald-400 disabled:cursor-not-allowed disabled:opacity-60"
        >
          {submitting ? "Joining..." : "Join waitlist"}
        </button>
      </div>

      {status && (
        <p
          role="status"
          className={`text-sm ${
            status.type === "success" ? "text-emerald-400" : "text-rose-400"
          }`}
        >
          {status.message}
        </p>
      )}
    </form>
  );
}
