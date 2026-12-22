export const API_URL = (
  process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000"
).replace(/\/$/, "");

export interface SnapshotRow {
  id: number;
  batch_id: string;
  time: string;
  token: string;
  price: number;
  change_24h: number;
  volume: number;
  source: string;
}

export interface SnapshotsResponse {
  batch_count: number;
  latest_batch: {
    batchId: string;
    timestamp: string;
    tokens: {
      token: string;
      priceUsd: number;
      change24hPct: number;
      volume24hUsd: number;
    }[];
  } | null;
  rows: SnapshotRow[];
}

export interface DecisionRow {
  id: number;
  model_id: string;
  model_version: string;
  snapshot_batch_id: string;
  action: "buy" | "sell" | "hold";
  token: string;
  percent_of_wallet: number;
  explanation: string;
  latency_ms: number;
  is_paper: boolean;
  created_at: string;
}

export interface DecisionErrorRow {
  id: number;
  model_id: string;
  snapshot_batch_id: string | null;
  error_type: string;
  message: string;
  raw_response: string | null;
  latency_ms: number;
  created_at: string;
}

export interface DecisionsResponse {
  count: number;
  decisions: DecisionRow[];
}

export interface ErrorsResponse {
  count: number;
  errors: DecisionErrorRow[];
}

export async function apiFetch<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers || {}),
    },
    cache: "no-store",
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      if (typeof data?.detail === "string") {
        message = data.detail;
      } else if (typeof data?.detail?.message === "string") {
        message = data.detail.message;
      }
    } catch {
      // keep default error text
    }
    throw new Error(message);
  }

  return res.json() as Promise<T>;
}
