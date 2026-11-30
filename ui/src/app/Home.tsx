// Ana ekran (soru sorulmadan önce): üstte başlık + geniş PromptBar, altta harness akışı (Flowchart,
// sürüklenebilir kartlar) ve sorulabilecek analiz türleri (araç adları veriden gelir, burada yok). Örnek soru metni yok:
// değerlendirme sorularıyla karışmasın (dürüstlük testi), yalnız tür açıklamaları.
import { StatusPill } from "@/components/atoms/StatusPill";

import type { Health } from "../data/types";
import { StaticFlow } from "./Flow";
import Insights from "./Insights";
import { T } from "./i18n";
import { type Options, QuestionComposer } from "./QuestionPanel";

export default function Home({
  health,
  options,
  onOptions,
  onAsk,
  running,
  onOpenHistory,
}: {
  health: Health | null;
  options: Options;
  onOptions: (o: Options) => void;
  onAsk: (question: string) => void;
  running: boolean;
  onOpenHistory: (tab: "prepared" | "all") => void;
}) {
  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-col gap-3 pt-2">
        <div className="flex flex-wrap items-center gap-2">
          <StatusPill tone="accent">{T.homeBadge}</StatusPill>
          {health?.analysis_date && <StatusPill tone="neutral">{T.homeDate(health.analysis_date)}</StatusPill>}
        </div>
        <h1 className="text-[26px] font-semibold leading-tight tracking-[-0.01em] text-ink">{T.homeTitle}</h1>
        <p className="max-w-[760px] text-[13.5px] leading-relaxed text-ink-2">{T.homeSubtitle}</p>
      </div>
      <QuestionComposer health={health} options={options} onOptions={onOptions} onAsk={onAsk} running={running} hero />
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-[minmax(0,1fr)_minmax(0,1fr)]">
        <section className="flex flex-col gap-2.5">
          <div className="flex items-baseline justify-between">
            <h2 className="text-[14px] font-semibold text-ink">{T.introTitle}</h2>
            <span className="hidden text-[11.5px] text-ink-3 sm:inline">{T.flowHint}</span>
          </div>
          <StaticFlow />
        </section>
        <section className="flex flex-col gap-2.5">
          <Insights onOpen={onOpenHistory} />
          <h2 className="pt-2 text-[14px] font-semibold text-ink">{T.capTitle}</h2>
          <div className="flex flex-col gap-2.5">
            {T.capabilities.map((c) => (
              <div key={c.title} className="rounded-[14px] bg-surface p-3.5 shadow-card transition-shadow duration-150 hover:shadow-raised">
                <div className="text-[13px] font-semibold text-ink">{c.title}</div>
                <p className="mt-1 text-[12.5px] leading-relaxed text-ink-2">{c.text}</p>
              </div>
            ))}
          </div>
          <p className="pt-1 text-[11.5px] leading-relaxed text-ink-3">{T.homeFooter}</p>
        </section>
      </div>
    </div>
  );
}
