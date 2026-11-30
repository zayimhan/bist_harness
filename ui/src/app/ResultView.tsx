// 3. Sonuç: kanıt listesi (E-kimliği zarfı açar; kısa cevap üstteki AnswerCard'da), StatusPill/ValuePill
// (RISK_GATE, etiket, uyarılar), TaskRows (doğrulayıcı), RateBars (zarftaki oranlar). Tüm adlar
// ve sayılar görünüm modelinden (zarflardan).
import { StatusPill } from "@/components/atoms/StatusPill";
import { ValuePill } from "@/components/atoms/ValuePill";
import CodeBlock from "@/components/primitives/CodeBlock";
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


/** Zaman damgası okunur biçimde (etiket zaten UTC der): "2026-11-30 18:01:19"; ayrıştırılamazsa aynen. */
function utc(x: string | null): string | null {
  const m = x?.match(/^(\d{4}-\d{2}-\d{2})T(\d{2}:\d{2}:\d{2})/);
  return m ? `${m[1]} ${m[2]}` : x;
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
    [T.startedAt, v(utc(run.started_at))],
    [T.finishedAt, v(utc(run.finished_at))],
    [T.duration, seconds(run.started_at, run.finished_at)],
    ["harness commit", v(run.commit ? String(run.commit).slice(0, 12) : null)],
  ];
  return (
    <Section title={T.runInfo} aside={view.header.analysis_id ?? undefined}>
      <div className="grid grid-cols-2 gap-x-6 gap-y-2 md:grid-cols-4">
        {items.map(([k, val]) => (
          <div key={k} className="flex flex-col">
            <span className="text-[11px] font-medium text-ink-3">{k}</span>
            <span className="break-words font-mono text-[12px] text-ink">{val}</span>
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


export default function ResultView({ view, onOpenEnvelope }: { view: AnalysisView; onOpenEnvelope: (eid: string) => void }) {
  const gate = (view.gate ?? {}) as Dict;
  const labels = (gate.labels ?? {}) as Dict;
  const required = Array.isArray(gate.required_warnings) ? (gate.required_warnings as string[]) : [];
  const warnings = [...new Set([...required, ...view.envelopes.flatMap((e) => e.warnings)])];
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
        {/* sabit sütun yerine sarma: dar sütunda (yan yana) uzun kapı adı kesilmez */}
        <div className="mt-4 flex flex-wrap gap-x-8 gap-y-2 border-t border-line pt-3 text-[12px]">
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
