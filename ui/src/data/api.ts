// Yerel API istemcisi (yalnız aynı köken; CSP connect-src 'self').
import type { AnalysisView, Health, RunEvent } from "./types";

async function json<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let detail = `${response.status}`;
    try {
      const body = await response.json();
      detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail ?? body);
    } catch {
      /* gövde JSON değil */
    }
    throw new Error(detail);
  }
  return response.json() as Promise<T>;
}

export const getHealth = () => fetch("/api/health").then((r) => json<Health>(r));

export const getAnalysis = (aid: string) =>
  fetch(`/api/analyses/${encodeURIComponent(aid)}`).then((r) => json<AnalysisView>(r));

export type Summary = {
  analysis_id: string;
  question: string;
  as_of: string | null;
  model: string;
  format: string | null;
  setup: string | null;
  lang: string | null;
  gate: string | null;
  label: string | null;
  delivered_by: string;
  review: string;
  source: string | null;
  written: number;
};

export const getAnalyses = (limit = 200, offset = 0, q = "") =>
  fetch(`/api/analyses?limit=${limit}&offset=${offset}&q=${encodeURIComponent(q)}`).then((r) =>
    json<{ total: number; rows: Summary[] }>(r),
  );

export type PreparedRow = {
  analysis_id: string;
  scenario: string;
  lang: string;
  repeat: number;
  question: string | null;
  label: string | null;
  delivered_by: string | null;
  model: string | null;
  started_at: string | null;
  finished_at: string | null;
  temperature: number | null;
  seed: number | null;
  in_logs: boolean;
};

/** Sunum için hazır soru-cevap örnekleri (traces/index.json + iz kayıtları). */
export const getPrepared = () => fetch("/api/prepared").then((r) => json<{ rows: PreparedRow[] }>(r));

/** İz kaydı JSON dosyası (indirme bağlantısı). */
export const traceUrl = (aid: string) => `/api/traces/${encodeURIComponent(aid)}`;

export type ReplayResult = {
  analysis_id: string;
  replay_ok: boolean;
  mismatches: string[];
  rows: { key: string; label: string; ok: boolean; detail: string[] }[];
};

export const postReplay = (aid: string) =>
  fetch(`/api/analyses/${encodeURIComponent(aid)}/replay`, { method: "POST" }).then((r) => json<ReplayResult>(r));

export const getEnvelope = (aid: string, eid: string) =>
  fetch(`/api/analyses/${encodeURIComponent(aid)}/envelopes/${encodeURIComponent(eid)}`).then((r) =>
    json<Record<string, unknown>>(r),
  );

export const postReview = (aid: string, decision: string | null, note: string) =>
  fetch(`/api/analyses/${encodeURIComponent(aid)}/review`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ decision, note }),
  }).then((r) => json<{ entry: Record<string, unknown>; view: AnalysisView }>(r));

export type RunRequest = { question: string; model: string; setup: string; as_of: string | null };

export const startRun = (req: RunRequest) =>
  fetch("/api/runs", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(req),
  }).then((r) => json<{ run_id: string }>(r));

/** SSE akışını fetch ile okur: her olay türü (bilinmeyenler dahil) tek geri çağrıya gelir. */
export async function streamRun(runId: string, onEvent: (event: RunEvent) => void, signal?: AbortSignal) {
  const response = await fetch(`/api/runs/${encodeURIComponent(runId)}/events`, { signal });
  if (!response.ok || !response.body) throw new Error(`akış açılamadı (${response.status})`);
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let cut: number;
    while ((cut = buffer.indexOf("\n\n")) >= 0) {
      const block = buffer.slice(0, cut);
      buffer = buffer.slice(cut + 2);
      const data = block
        .split("\n")
        .filter((line) => line.startsWith("data: "))
        .map((line) => line.slice(6))
        .join("\n");
      const type = block.split("\n").find((line) => line.startsWith("event: "))?.slice(7);
      if (!data || type === "end") continue;
      onEvent(JSON.parse(data) as RunEvent);
    }
  }
}
