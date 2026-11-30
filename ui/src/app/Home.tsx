// Ana ekran (soru sorulmadan önce): üstte başlık + geniş PromptBar, altta harness akışı (Flowchart,
// sürüklenebilir kartlar) ve sorulabilecek analiz türleri (araç adlarıyla). Örnek soru metni yok:
// değerlendirme sorularıyla karışmasın (dürüstlük testi), yalnız tür açıklamaları.
import { ChatBubbleQuestion, CheckCircle, DatabaseCheck, GitFork, Journal, ShieldCheck, Tools } from "iconoir-react";

import { Chip } from "@/components/atoms/Chip";
import { StatusPill } from "@/components/atoms/StatusPill";
import Flowchart, { type StepNode } from "@/components/primitives/Flowchart";

import type { Health } from "../data/types";
import { T } from "./i18n";
import { type Options, QuestionComposer } from "./QuestionPanel";

const HUE = { input: "#9a5cff", harness: "#3b82f6", tools: "#16a34a", gate: "#f09a2f", output: "#64748b" };
const ICON = { width: 18, height: 18, strokeWidth: 1.8 };

function steps(): StepNode[] {
  const f = T.flow;
  const node = (id: keyof typeof f, row: number, x: number, hue: string, icon: React.ReactNode, w = 250): StepNode => ({
    id,
    row,
    x,
    w,
    hue,
    icon,
    kind: { label: f[id].kind, hue },
    title: f[id].title,
    caption: f[id].caption,
  });
  return [
    node("question", 0, 0.5, HUE.input, <ChatBubbleQuestion {...ICON} />, 280),
    node("router", 1, 0.26, HUE.harness, <GitFork {...ICON} />),
    node("quality", 1, 0.74, HUE.harness, <DatabaseCheck {...ICON} />),
    node("tools", 2, 0.5, HUE.tools, <Tools {...ICON} />, 300),
    node("gate", 3, 0.26, HUE.gate, <ShieldCheck {...ICON} />),
    node("validator", 3, 0.74, HUE.gate, <CheckCircle {...ICON} />),
    node("answer", 4, 0.5, HUE.output, <Journal {...ICON} />, 300),
  ];
}

const EDGES = [
  { from: "question", to: "router" },
  { from: "question", to: "quality" },
  { from: "router", to: "tools" },
  { from: "quality", to: "tools" },
  { from: "tools", to: "gate" },
  { from: "tools", to: "validator" },
  { from: "gate", to: "answer" },
  { from: "validator", to: "answer" },
];

export default function Home({
  health,
  options,
  onOptions,
  onAsk,
  running,
}: {
  health: Health | null;
  options: Options;
  onOptions: (o: Options) => void;
  onAsk: (question: string) => void;
  running: boolean;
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
      <div className="grid grid-cols-1 gap-5 2xl:grid-cols-[minmax(0,1.15fr)_minmax(0,1fr)]">
        <section className="flex flex-col gap-2.5">
          <div className="flex items-baseline justify-between">
            <h2 className="text-[14px] font-semibold text-ink">{T.introTitle}</h2>
            <span className="text-[11.5px] text-ink-3">{T.flowHint}</span>
          </div>
          <Flowchart steps={steps()} edges={EDGES} />
        </section>
        <section className="flex flex-col gap-2.5">
          <h2 className="text-[14px] font-semibold text-ink">{T.capTitle}</h2>
          <div className="flex flex-col gap-2.5">
            {T.capabilities.map((c) => (
              <div key={c.title} className="rounded-[14px] bg-surface p-3.5 shadow-card transition-shadow duration-150 hover:shadow-raised">
                <div className="text-[13px] font-semibold text-ink">{c.title}</div>
                <p className="mt-1 text-[12.5px] leading-relaxed text-ink-2">{c.text}</p>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  {c.tools.map((t) => (
                    <Chip key={t}>{t}</Chip>
                  ))}
                </div>
              </div>
            ))}
          </div>
          <p className="pt-1 text-[11.5px] leading-relaxed text-ink-3">{T.homeFooter}</p>
        </section>
      </div>
    </div>
  );
}
