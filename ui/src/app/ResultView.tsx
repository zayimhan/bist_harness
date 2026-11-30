// 3. Sonuç: StreamingText (kısa cevap + kanıt; E-kimliği chip'i zarfı açar), StatusPill/ValuePill
// (RISK_GATE, etiket, uyarılar), TaskRows (doğrulayıcı), RateBars (zarftaki oranlar). Tüm adlar
// ve sayılar görünüm modelinden (zarflardan).
import { StatusPill } from "@/components/atoms/StatusPill";
import { ValuePill } from "@/components/atoms/ValuePill";
import CodeBlock from "@/components/primitives/CodeBlock";
import StreamingText, { type StreamingSource, type StreamingToken } from "@/components/primitives/StreamingText";
import TaskRows from "@/components/primitives/TaskRows";

import { KeyValue, RateBars, Section } from "../components/custom";
import type { AnalysisView, Dict, Json } from "../data/types";
import { T } from "./i18n";

type Tone = "neutral" | "green" | "orange" | "red" | "accent";

/** Kapı değerinden genel ton (ad listesi yok; değerdeki ifadeye göre, bilinmeyen: nötr). */
export function gateTone(gate: string | null | undefined): Tone {
  const g = (gate ?? "").toUpperCase();
  if (/UNSAFE|BLOCK|REJECT/.test(g)) return "red";
  if (/WARN/.test(g)) return "orange";
  if (/PASS/.test(g)) return "green";
  return "neutral";
}

function monogram(text: string): string {
  const letter = (text.match(/[A-Za-z0-9]/)?.[0] ?? "?").toUpperCase();
  const svg = `<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'><rect width='64' height='64' rx='16' fill='#6b6b78'/><text x='32' y='42' font-size='30' text-anchor='middle' fill='#fff' font-family='monospace'>${letter}</text></svg>`;
  return `data:image/svg+xml,${encodeURIComponent(svg)}`;
}

function seconds(a: string | null, b: string | null): string {
  if (!a || !b) return "—";
  const d = (Date.parse(b) - Date.parse(a)) / 1000;
  return Number.isFinite(d) ? `${d.toFixed(1)} s` : "—";
}

/** İz bilgisi: sunum duyurusunun istediği alanlar (model ve sürümü, temperature, seed, zaman
 *  damgaları, sistem istemi). Değerler günlükten; yoksa "—". */
function RunInfo({ view }: { view: AnalysisView }) {
  const run = view.run!;
  const opt = (run.options?.tool_turns ?? {}) as Dict;
  const ans = (run.options?.answer_turn ?? {}) as Dict;
  const v = (x: unknown) => (x === null || x === undefined || x === "" ? "—" : String(x));
  const items: [string, string][] = [
    [T.model, v(view.header.model)],
    [T.format, v(view.header.format)],
    [T.setup, v(view.header.setup)],
    [T.asOf, v(view.header.as_of)],
    ["temperature", v(opt.temperature)],
    ["top_k", v(opt.top_k)],
    ["seed", v(opt.seed)],
    ["num_ctx", v(opt.num_ctx)],
    ["num_predict", v(ans.num_predict)],
    [T.startedAt, v(run.started_at)],
    [T.finishedAt, v(run.finished_at)],
    [T.duration, seconds(run.started_at, run.finished_at)],
    ["harness commit", v(run.commit ? String(run.commit).slice(0, 12) : null)],
  ];
  return (
    <Section title={T.runInfo} aside={view.header.analysis_id ?? undefined}>
      <div className="grid grid-cols-2 gap-x-6 gap-y-2 md:grid-cols-4">
        {items.map(([k, val]) => (
          <div key={k} className="flex flex-col">
            <span className="text-[11px] font-medium text-ink-3">{k}</span>
            <span className="break-all font-mono text-[12px] text-ink">{val}</span>
          </div>
        ))}
      </div>
      {run.system_prompt && (
        <details className="mt-3 rounded-[10px] bg-inset px-3 py-2">
          <summary className="cursor-pointer text-[12px] font-medium text-ink-2">{T.systemPrompt}</summary>
          <pre className="mt-2 whitespace-pre-wrap font-mono text-[11.5px] leading-relaxed text-ink-2">{run.system_prompt}</pre>
        </details>
      )}
    </Section>
  );
}

/** Kanıt satırının başı: "[E2 araç_adı] …" (araç adı veriden, sabit değil). */
const EVIDENCE_HEAD = /^\[(E\d+)\s+([^\]]+)\]\s*/;

function Fact({ name, children }: { name: string; children: React.ReactNode }) {
  return (
    <div className="flex flex-col items-start gap-1">
      <span className="text-[11px] font-medium text-ink-3">{name}</span>
      {children}
    </div>
  );
}

export function answerTokens(view: AnalysisView): StreamingToken[] {
  const index = new Map(view.envelopes.map((e, i) => [e.eid, i]));
  const words = (text: string) => text.split(/\s+/).filter(Boolean).map((w) => ({ text: w }));
  const tokens: StreamingToken[] = view.answer.short ? words(view.answer.short) : [];
  for (const line of view.answer.evidence) {
    tokens.push({ text: "·" }, ...words(line.text));
    for (const eid of line.eids) if (index.has(eid)) tokens.push({ text: "", cite: true, source: index.get(eid) });
  }
  return tokens;
}

export default function ResultView({ view, onOpenEnvelope }: { view: AnalysisView; onOpenEnvelope: (eid: string) => void }) {
  const gate = (view.gate ?? {}) as Dict;
  const labels = (gate.labels ?? {}) as Dict;
  const required = Array.isArray(gate.required_warnings) ? (gate.required_warnings as string[]) : [];
  const warnings = [...new Set([...required, ...view.envelopes.flatMap((e) => e.warnings)])];
  const sources: StreamingSource[] = view.envelopes.map((e) => ({ name: e.tool ?? e.eid, domain: e.eid, href: "", image: monogram(e.tool ?? e.eid) }));
  return (
    <div className="flex flex-col gap-4">
      <Section title={T.evidence} aside={view.header.analysis_id ?? undefined}>
        {view.answer.parsed ? (
          <ul className="flex flex-col divide-y divide-line">
            {view.answer.evidence.map((line, k) => {
              const m = line.text.match(EVIDENCE_HEAD);
              const text = m ? line.text.slice(m[0].length) : line.text;
              return (
                <li key={`${k}${line.text}`} className="flex gap-3 py-2 first:pt-0 last:pb-0">
                  <span className="flex shrink-0 flex-wrap items-start gap-1 pt-0.5">
                    {(line.eids.length ? line.eids : m ? [m[1]] : []).map((eid) => (
                      <button
                        key={eid}
                        type="button"
                        onClick={() => onOpenEnvelope(eid)}
                        className="rounded-md bg-accent-tint px-1.5 py-0.5 font-mono text-[11.5px] text-accent-ink hover:brightness-95"
                        title={T.envelope}
                      >
                        {eid}
                      </button>
                    ))}
                    {m?.[2] && <span className="pt-0.5 font-mono text-[11px] text-ink-3">{m[2]}</span>}
                  </span>
                  <span className="text-[13px] leading-relaxed text-ink">{text}</span>
                </li>
              );
            })}
          </ul>
        ) : (
          <CodeBlock lines={view.answer.raw.split("\n")} filename={T.raw} />
        )}
        <div className="mt-4 grid grid-cols-2 gap-2 border-t border-line pt-3 text-[12px] md:grid-cols-4">
          <Fact name={T.gate}>
            <StatusPill tone={gateTone(String(gate.gate ?? ""))}>{String(gate.gate ?? "—")}</StatusPill>
          </Fact>
          <Fact name={T.label}>
            <StatusPill tone="accent">{String(labels.primary ?? view.answer.label ?? "—")}</StatusPill>
          </Fact>
          <Fact name={T.deliveredBy}>
            <ValuePill tone={view.delivered_by === "model" ? "neutral" : "orange"}>{view.delivered_by}</ValuePill>
          </Fact>
          <Fact name={T.review}>
            <ValuePill tone="orange">{view.review.status}</ValuePill>
          </Fact>
        </div>
        {warnings.length > 0 && (
          <div className="mt-3 flex flex-wrap items-center gap-1 text-[12px] text-ink-2">
            <span className="mr-1 font-medium">{T.warnings}</span>
            {warnings.map((w) => (
              <ValuePill key={w}>{w}</ValuePill>
            ))}
          </div>
        )}
      </Section>
      {view.validations.length > 0 && (
        <Section title={T.validator}>
          <TaskRows
            variant="List"
            labels={{ completed: T.ok, failed: T.failed }}
            rows={view.validations.map((v, i) => ({
              key: `v${i}`,
              label: T.validation(i + 1),
              amount: v.label ?? "",
              status: v.ok ? "done" : "failed",
              details: [...v.hard.map((h) => ({ label: h, meta: "hard" })), ...v.soft.map((s) => ({ label: s, meta: "soft" })), ...(v.info ?? []).map((s) => ({ label: s, meta: "info" }))],
            }))}
          />
        </Section>
      )}
      {view.charts.length > 0 && (
        <Section title={T.chart}>
          <div className="flex flex-col gap-2">
            {view.charts.slice(0, 4).map((c) => (
              <RateBars key={`${c.eid}${c.path}`} bars={c.bars} caption={`${c.eid} ${c.tool ?? ""} ${c.path}`} onOpen={() => onOpenEnvelope(c.eid)} />
            ))}
          </div>
        </Section>
      )}
      {view.run && <RunInfo view={view} />}
      {Object.keys(view.extra).length > 0 && (
        <Section title={T.extra}>
          <KeyValue data={view.extra as Record<string, Json>} />
        </Section>
      )}
    </div>
  );
}
