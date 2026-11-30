// Cevap kartı: soru kutusunun hemen altında, büyük. Koşu sürerken Shimmer ile şu anki adım; bitince
// kısa cevap, etiket, risk kapısı ve cevabı veren (harness şablonuysa açıkça). Tüm değerler görünüm
// modelinden (zarflar ve günlük); ayrıntılar aşağıdaki bölümlerde.
import { ProgressRing } from "@/components/atoms/ProgressRing";
import { Shimmer } from "@/components/atoms/Shimmer";
import { StatusPill } from "@/components/atoms/StatusPill";
import { ValuePill } from "@/components/atoms/ValuePill";

import type { LiveState } from "../data/live";
import type { Dict } from "../data/types";
import { T } from "./i18n";
import { gateTone } from "./ResultView";

export default function AnswerCard({ live }: { live: LiveState }) {
  const view = live.result?.view;
  if (!view) {
    if (live.error) return null;
    const step = live.waiting ? T.waiting : live.current ?? (live.route ? T.routerDone : T.routerWorking);
    // Durum ilerlemesi: son durum mesajının k/n adımı (veriden); durum yokken router aşaması.
    const states = live.messages.filter((m) => m.kind === "state");
    const last = states[states.length - 1];
    const k = last?.step ?? 0;
    const n = last?.steps ?? 0;
    return (
      <div className="flex items-center gap-4 rounded-[18px] bg-surface p-5 shadow-card">
        <ProgressRing progress={n ? Math.max(0.08, (k - (live.waiting ? 0.5 : 0)) / n) : 0.08} tone="accent" size={46}>
          <span className="font-mono text-[11px] text-ink-2">{n ? `${k}/${n}` : "…"}</span>
        </ProgressRing>
        <div className="min-w-0">
          <div className="text-[12px] font-medium text-ink-3">{T.answerTitle}</div>
          <div className="mt-1 text-[17px] font-semibold">
            <Shimmer>{T.running}</Shimmer>
          </div>
          <div className="mt-0.5 truncate font-mono text-[12px] text-ink-3">{step}</div>
        </div>
      </div>
    );
  }
  const gate = (view.gate ?? {}) as Dict;
  const labels = (gate.labels ?? {}) as Dict;
  const label = String(labels.primary ?? view.answer.label ?? "—");
  const short = view.answer.short ?? view.answer.raw.split("\n").find((l) => l.trim()) ?? "";
  const harness = view.delivered_by !== "model";
  return (
    <div className={`rounded-[18px] bg-surface p-5 shadow-card ${harness ? "shadow-[0_0_0_1.5px_var(--orange)]" : ""}`}>
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-[12px] font-medium text-ink-3">{T.answerTitle}</span>
        <span className="ml-auto flex flex-wrap items-center gap-1.5">
          <StatusPill tone="accent">
            {T.label}: {label}
          </StatusPill>
          {gate.gate && String(gate.gate) !== label && (
            <StatusPill tone={gateTone(String(gate.gate))}>
              {T.gate}: {String(gate.gate)}
            </StatusPill>
          )}
          <ValuePill tone={harness ? "orange" : "neutral"}>
            {T.deliveredBy}: {view.delivered_by}
          </ValuePill>
        </span>
      </div>
      <p className="mt-3 text-[17px] font-medium leading-relaxed text-ink">{short}</p>
      {harness && <p className="mt-2 text-[12.5px] text-orange">{T.harnessDelivered}</p>}
      <div className="mt-3 font-mono text-[11.5px] text-ink-3">
        {view.header.analysis_id ? `analysis_id ${String(view.header.analysis_id)}` : ""}
      </div>
    </div>
  );
}
