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
      <Section title={T.result} aside={view.header.analysis_id ?? undefined}>
        {view.answer.parsed ? (
          <StreamingText instant fill loop={false} content={answerTokens(view)} sources={sources} followUps={[]} labels={{ sources: T.sources(sources.length) }} onSource={(i) => onOpenEnvelope(view.envelopes[i].eid)} />
        ) : (
          <CodeBlock lines={view.answer.raw.split("\n")} filename={T.raw} />
        )}
        <div className="mt-3 flex flex-wrap items-center gap-1.5 text-[12px] text-ink-2">
          <span className="font-medium">{T.gate}</span>
          <StatusPill tone={gateTone(String(gate.gate ?? ""))}>{String(gate.gate ?? "—")}</StatusPill>
          <span className="ml-2 font-medium">{T.label}</span>
          <ValuePill tone="accent">{String(labels.primary ?? view.answer.label ?? "—")}</ValuePill>
          <span className="ml-2 font-medium">{T.deliveredBy}</span>
          <ValuePill>{view.delivered_by}</ValuePill>
          <span className="ml-2 font-medium">{T.review}</span>
          <ValuePill tone="orange">{view.review.status}</ValuePill>
        </div>
        {warnings.length > 0 && (
          <div className="mt-2 flex flex-wrap items-center gap-1 text-[12px] text-ink-2">
            <span className="font-medium">{T.warnings}</span>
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
      {Object.keys(view.extra).length > 0 && (
        <Section title={T.extra}>
          <KeyValue data={view.extra as Record<string, Json>} />
        </Section>
      )}
    </div>
  );
}
