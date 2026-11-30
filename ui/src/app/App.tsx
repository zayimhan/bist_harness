// Uygulama: Soru (canlı akış, sonuç, inceleme), Geçmiş (günlük, replay), Yan yana (iki model).
import { useCallback, useEffect, useState } from "react";

import { SegmentedControl } from "@/components/atoms/SegmentedControl";
import CodeBlock from "@/components/primitives/CodeBlock";

import { AppLayout, ErrorNotice, Section } from "../components/custom";
import { getEnvelope, getHealth } from "../data/api";
import type { Health } from "../data/types";
import ComparePage from "./ComparePage";
import { HistoryList, SavedAnalysis } from "./HistoryPage";
import { T } from "./i18n";
import LiveStream from "./LiveStream";
import QuestionPanel, { type Options } from "./QuestionPanel";
import ResultView from "./ResultView";
import ReviewPanel from "./ReviewPanel";
import { useRun } from "./useRun";

type Drawer = { eid: string; text: string } | null;

export default function App() {
  const [health, setHealth] = useState<Health | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [options, setOptions] = useState<Options>({ model: "", setup: "D", asOf: "" });
  const [drawer, setDrawer] = useState<Drawer>(null);
  const [page, setPage] = useState<string>(T.pageAsk);
  const [opened, setOpened] = useState<string | null>(null);
  const [modelB, setModelB] = useState("");
  const main = useRun();
  const runA = useRun();
  const runB = useRun();

  useEffect(() => {
    getHealth()
      .then((h) => {
        setHealth(h);
        const usable = h.models.filter((m) => m.format).map((m) => m.name);
        const model = usable.find((n) => n.replace(/:latest$/, "") === h.default_model) ?? usable[0] ?? "";
        setOptions({ model, setup: h.setups.includes("D") ? "D" : h.setups[0], asOf: h.analysis_date });
        setModelB(usable.find((n) => n !== model) ?? model);
      })
      .catch((e) => setError(String(e)));
  }, []);

  const ask = useCallback(
    (question: string) => {
      setError(null);
      setDrawer(null);
      if (page === T.pageCompare) {
        // İki koşu da hemen gönderilir; sunucu tek GPU için sırayla koşar.
        runA.run(question, options);
        runB.run(question, { ...options, model: modelB });
        return;
      }
      setPage(T.pageAsk);
      main.run(question, options);
    },
    [page, options, modelB, main, runA, runB],
  );

  const showEnvelope = useCallback(async (load: () => Promise<unknown>, eid: string) => {
    try {
      const envelope = await load();
      if (envelope) setDrawer({ eid, text: JSON.stringify(envelope, null, 1) });
    } catch (e) {
      setError(String(e));
    }
  }, []);

  const running = !!(main.live?.running || runA.live?.running || runB.live?.running);
  const pages = [T.pageAsk, T.pageHistory, T.pageCompare];
  return (
    <AppLayout
      header={
        <div className="flex items-baseline gap-3">
          <span className="text-[14px] font-semibold">{T.title}</span>
          <span className="text-[12px] text-ink-3">{T.subtitle}</span>
          <SegmentedControl className="ml-auto" options={pages} value={page} onChange={(p) => { setPage(p); setDrawer(null); }} />
        </div>
      }
      left={<QuestionPanel health={health} options={options} onOptions={setOptions} onAsk={ask} running={running} />}
      main={
        <>
          {error && <ErrorNotice title={T.error}>{error}</ErrorNotice>}
          {page === T.pageAsk && main.live?.error && <ErrorNotice title={main.live.error.error}>{main.live.error.message}</ErrorNotice>}
          {page === T.pageHistory && !opened && <HistoryList onOpen={setOpened} />}
          {page === T.pageHistory && opened && (
            <SavedAnalysis
              aid={opened}
              decisions={health?.review_decisions ?? []}
              onBack={() => setOpened(null)}
              onOpenEnvelope={(eid) => showEnvelope(() => getEnvelope(opened, eid), eid)}
            />
          )}
          {page === T.pageCompare && (
            <ComparePage health={health} modelA={options.model} modelB={modelB} onModelB={setModelB} runA={runA} runB={runB} onOpenEnvelope={showEnvelope} />
          )}
          {page === T.pageAsk && !main.live && (
            <>
              <Section title={T.introTitle}>
                <ol className="list-decimal space-y-1.5 pl-5 text-[12.5px] leading-relaxed text-ink-2">
                  {T.introSteps.map((s) => (
                    <li key={s}>{s}</li>
                  ))}
                </ol>
                <p className="mt-3 text-[12px] text-ink-3">{T.introHint}</p>
              </Section>
              <HistoryList
                onOpen={(aid) => {
                  setOpened(aid);
                  setPage(T.pageHistory);
                }}
              />
            </>
          )}
          {page === T.pageAsk && main.live && <LiveStream live={main.live} onOpenEnvelope={(eid) => showEnvelope(() => main.envelope(eid), eid)} />}
          {page === T.pageAsk && main.live?.result && (
            <ResultView view={main.live.result.view} onOpenEnvelope={(eid) => showEnvelope(() => main.envelope(eid), eid)} />
          )}
          {page === T.pageAsk && main.live?.result && (
            <ReviewPanel
              aid={main.live.result.analysis_id}
              view={main.live.result.view}
              decisions={health?.review_decisions ?? []}
              onUpdated={(view) => main.setLive((s) => (s?.result ? { ...s, result: { ...s.result, view } } : s))}
            />
          )}
          {drawer && (
            <div className="fixed inset-y-0 right-0 z-40 w-full max-w-[460px] overflow-y-auto bg-canvas p-4 shadow-overlay">
              <div className="mb-2 flex items-center justify-between">
                <span className="text-[13px] font-semibold">
                  {T.envelope} {drawer.eid}
                </span>
                <button type="button" onClick={() => setDrawer(null)} className="rounded-control px-2 py-1 text-[12px] text-ink-2 hover:bg-hover">
                  {T.close}
                </button>
              </div>
              <CodeBlock lines={drawer.text.split("\n")} code={drawer.text} filename={`${drawer.eid}.json`} />
            </div>
          )}
        </>
      }
    />
  );
}
