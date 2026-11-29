// Ana ekran (adım c): soru paneli, canlı akış, sonuç ve kanıt; zarf paneli (CodeBlock).
import { useCallback, useEffect, useRef, useState } from "react";

import CodeBlock from "@/components/primitives/CodeBlock";

import { AppLayout, ErrorNotice } from "../components/custom";
import { getEnvelope, getHealth, startRun, streamRun } from "../data/api";
import { applyEvent, emptyLive, type LiveState } from "../data/live";
import type { Health } from "../data/types";
import { T } from "./i18n";
import LiveStream from "./LiveStream";
import QuestionPanel, { type Options } from "./QuestionPanel";
import ResultView from "./ResultView";
import ReviewPanel from "./ReviewPanel";

type Drawer = { eid: string; text: string } | null;

export default function App() {
  const [health, setHealth] = useState<Health | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [options, setOptions] = useState<Options>({ model: "", setup: "D", asOf: "" });
  const [live, setLive] = useState<LiveState | null>(null);
  const [drawer, setDrawer] = useState<Drawer>(null);
  const liveEnvelopes = useRef<Map<string, unknown>>(new Map());

  useEffect(() => {
    getHealth()
      .then((h) => {
        setHealth(h);
        const usable = h.models.filter((m) => m.format).map((m) => m.name);
        const model = usable.find((n) => n.replace(/:latest$/, "") === h.default_model) ?? usable[0] ?? "";
        setOptions({ model, setup: h.setups.includes("D") ? "D" : h.setups[0], asOf: h.analysis_date });
      })
      .catch((e) => setError(String(e)));
  }, []);

  const ask = useCallback(
    async (question: string) => {
      setError(null);
      setDrawer(null);
      liveEnvelopes.current = new Map();
      setLive(emptyLive());
      try {
        const { run_id } = await startRun({ question, model: options.model, setup: options.setup, as_of: options.asOf || null });
        await streamRun(run_id, (event) => {
          if (event.type === "envelope") liveEnvelopes.current.set(String(event.eid), event.envelope);
          setLive((s) => (s ? applyEvent(s, event) : s));
        });
      } catch (e) {
        setError(String(e));
        setLive((s) => (s ? { ...s, running: false } : s));
      }
    },
    [options],
  );

  const openEnvelope = useCallback(
    async (eid: string) => {
      const local = liveEnvelopes.current.get(eid);
      const aid = live?.result?.analysis_id;
      const envelope = local ?? (aid ? await getEnvelope(aid, eid) : null);
      if (envelope) setDrawer({ eid, text: JSON.stringify(envelope, null, 1) });
    },
    [live],
  );

  return (
    <AppLayout
      header={
        <div className="flex items-baseline gap-3">
          <span className="text-[14px] font-semibold">{T.title}</span>
          <span className="text-[12px] text-ink-3">{T.subtitle}</span>
        </div>
      }
      left={<QuestionPanel health={health} options={options} onOptions={setOptions} onAsk={ask} running={!!live?.running} />}
      main={
        <>
          {error && <ErrorNotice title={T.error}>{error}</ErrorNotice>}
          {live?.error && <ErrorNotice title={live.error.error}>{live.error.message}</ErrorNotice>}
          {live && <LiveStream live={live} onOpenEnvelope={openEnvelope} />}
          {live?.result && <ResultView view={live.result.view} onOpenEnvelope={openEnvelope} />}
          {live?.result && (
            <ReviewPanel
              aid={live.result.analysis_id}
              view={live.result.view}
              decisions={health?.review_decisions ?? []}
              onUpdated={(view) => setLive((s) => (s?.result ? { ...s, result: { ...s.result, view } } : s))}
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
