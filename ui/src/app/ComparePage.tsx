// 6. Yan yana: aynı soru iki modelle (ör. temel model ve ince ayarlı model). Sütunlar ana ekranın
// bileşenleri (yeni bileşen yok); her sütunun başında cevap kartı (kısa cevap, etiket, cevabı veren)
// yan yana okunur; koşular sunucuda sırayla (tek GPU). Model listesi veriden.
import { SegmentedControl } from "@/components/atoms/SegmentedControl";

import { Section } from "../components/custom";
import AnswerCard from "./AnswerCard";
import type { Health } from "../data/types";
import { T } from "./i18n";
import LiveStream from "./LiveStream";
import ResultView from "./ResultView";
import type { useRun } from "./useRun";

type Run = ReturnType<typeof useRun>;

function Column({ title, run, onOpenEnvelope }: { title: string; run: Run; onOpenEnvelope: (load: () => Promise<unknown>, eid: string) => void }) {
  const open = (eid: string) => onOpenEnvelope(() => run.envelope(eid), eid);
  return (
    <div className="flex min-w-0 flex-col gap-4">
      <Section title={title} aside={run.live?.result?.view.header.format ?? undefined}>
        <p className="text-[12px] text-ink-3">{run.live ? (run.live.running ? T.compareRunning : T.compareDone) : T.compareIdle}</p>
      </Section>
      {run.live && <AnswerCard live={run.live} />}
      {run.live && <LiveStream live={run.live} onOpenEnvelope={open} />}
      {run.live?.result && <ResultView view={run.live.result.view} onOpenEnvelope={open} />}
    </div>
  );
}

export default function ComparePage({
  health,
  modelA,
  modelB,
  onModelB,
  runA,
  runB,
  onOpenEnvelope,
}: {
  health: Health | null;
  modelA: string;
  modelB: string;
  onModelB: (m: string) => void;
  runA: Run;
  runB: Run;
  onOpenEnvelope: (load: () => Promise<unknown>, eid: string) => void;
}) {
  // ikinci model listesinde birinci model yok (kendisiyle karşılaştırma anlamsız)
  const usable = (health?.models ?? []).filter((m) => m.format && m.name !== modelA).map((m) => m.name);
  return (
    <div className="flex flex-col gap-4">
      <Section title={T.compare}>
        <p className="mb-2 text-[12px] leading-relaxed text-ink-2">{T.compareHelp}</p>
        <div className="flex flex-wrap items-center gap-3 text-[12.5px] text-ink-2">
          <span className="font-medium">{T.compareSecond}</span>
          {usable.length > 0 && <SegmentedControl options={usable} value={usable.includes(modelB) ? modelB : usable[0]} onChange={onModelB} />}
        </div>
      </Section>
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <Column title={modelA || "—"} run={runA} onOpenEnvelope={onOpenEnvelope} />
        <Column title={(usable.includes(modelB) ? modelB : usable[0]) || "—"} run={runB} onOpenEnvelope={onOpenEnvelope} />
      </div>
    </div>
  );
}
