// 5. Günlük ve replay (PDF §28): RecordsTable (salt okunur, analiz açar), kayıtlı analiz canlı
// akışla aynı bileşenlerle (LiveStream, ResultView, ReviewPanel), replay TaskRows ile.
import { useEffect, useState } from "react";

import { Button } from "@/components/atoms/Button";
import RecordsTable from "@/components/primitives/RecordsTable";
import TaskRows from "@/components/primitives/TaskRows";

import { ErrorNotice, Section } from "../components/custom";
import { getAnalyses, getAnalysis, postReplay, type ReplayResult, type Summary } from "../data/api";
import { liveFromView, type LiveState } from "../data/live";
import { T } from "./i18n";
import LiveStream from "./LiveStream";
import ResultView from "./ResultView";
import ReviewPanel from "./ReviewPanel";

const STRENGTH: Record<string, "strong" | "weak" | "veryweak" | "none"> = { ACCEPT: "strong", MODIFY: "weak", REJECT: "veryweak" };

function stamp(seconds: number): string {
  const d = new Date(seconds * 1000);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

/** limit: soru sayfasında son birkaç analiz, Geçmiş sekmesinde 300. */
export function HistoryList({ onOpen, limit = 300 }: { onOpen: (aid: string) => void; limit?: number }) {
  const [rows, setRows] = useState<Summary[] | null>(null);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    getAnalyses(limit)
      .then((r) => {
        setRows(r.rows);
        setTotal(r.total);
      })
      .catch((e) => setError(String(e)));
  }, [limit]);
  if (error) return <ErrorNotice title={T.error}>{error}</ErrorNotice>;
  return (
    <Section title={T.history} aside={rows ? T.historyCount(rows.length, total) : undefined}>
      {rows && (
        <RecordsTable
          fill
          readOnly
          defaultSort={{ key: "last", dir: -1 }}
          onOpen={onOpen}
          labels={T.historyColumns}
          strengthLabels={T.reviewStrength}
          rows={rows.map((r) => ({
            id: r.analysis_id,
            name: r.question || r.analysis_id,
            tags: [r.model, r.setup, r.label, r.delivered_by, r.review].filter((x): x is string => !!x),
            last: `${stamp(r.written)} · ${r.as_of ?? "—"}`,
            strength: STRENGTH[r.review] ?? "none",
            website: r.analysis_id,
          }))}
        />
      )}
    </Section>
  );
}

function ReplayPanel({ aid }: { aid: string }) {
  const [result, setResult] = useState<ReplayResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const run = async () => {
    setBusy(true);
    setError(null);
    try {
      setResult(await postReplay(aid));
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  };
  return (
    <Section title={T.replay} aside={result ? (result.replay_ok ? T.replaySame : T.replayDifferent) : undefined}>
      <p className="mb-2 text-[12px] leading-relaxed text-ink-2">{T.replayHelp}</p>
      <Button size="sm" onClick={run} disabled={busy}>
        {busy ? T.replayRunning : T.replayRun}
      </Button>
      {error && <ErrorNotice title={T.error}>{error}</ErrorNotice>}
      {result && (
        <div className="mt-3">
          <TaskRows
            variant="List"
            labels={{ completed: T.same, failed: T.different }}
            rows={result.rows.map((r) => ({
              key: r.key,
              label: r.label,
              amount: "",
              status: r.ok ? "done" : "failed",
              details: r.detail.map((d) => ({ label: d, meta: "" })),
            }))}
          />
        </div>
      )}
    </Section>
  );
}

export function useAnalysis(aid: string | null) {
  const [live, setLive] = useState<LiveState | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    if (!aid) return;
    setLive(null);
    getAnalysis(aid)
      .then((view) => setLive(liveFromView(aid, view)))
      .catch((e) => setError(String(e)));
  }, [aid]);
  return { live, setLive, error };
}

export function SavedAnalysis({
  aid,
  decisions,
  onBack,
  onOpenEnvelope,
}: {
  aid: string;
  decisions: string[];
  onBack: () => void;
  onOpenEnvelope: (eid: string) => void;
}) {
  const { live, setLive, error } = useAnalysis(aid);
  return (
    <div className="flex flex-col gap-4">
      <div>
        <Button size="sm" variant="ghost" onClick={onBack}>
          ← {T.history}
        </Button>
      </div>
      {error && <ErrorNotice title={T.error}>{error}</ErrorNotice>}
      {live?.result && (
        <>
          <Section title={T.question} aside={live.result.view.header.model}>
            <p className="text-[13px] text-ink">{live.result.view.header.question}</p>
          </Section>
          <LiveStream live={live} onOpenEnvelope={onOpenEnvelope} />
          <ResultView view={live.result.view} onOpenEnvelope={onOpenEnvelope} />
          <ReviewPanel aid={aid} view={live.result.view} decisions={decisions} onUpdated={(view) => setLive((s) => (s?.result ? { ...s, result: { ...s.result, view } } : s))} />
          <ReplayPanel aid={aid} />
        </>
      )}
    </div>
  );
}
