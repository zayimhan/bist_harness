// 5. Günlük ve replay (PDF §28): RecordsTable (salt okunur, analiz açar), kayıtlı analiz canlı
// akışla aynı bileşenlerle (LiveStream, ResultView, ReviewPanel), replay TaskRows ile.
import { useEffect, useState } from "react";

import { Button } from "@/components/atoms/Button";
import RecordsTable from "@/components/primitives/RecordsTable";
import TaskRows from "@/components/primitives/TaskRows";

import { ErrorNotice, Section } from "../components/custom";
import { StatusPill } from "@/components/atoms/StatusPill";
import { SegmentedControl } from "@/components/atoms/SegmentedControl";
import { ValuePill } from "@/components/atoms/ValuePill";

import { getAnalyses, getAnalysis, getPrepared, postReplay, type PreparedRow, type ReplayResult, type Summary, traceUrl } from "../data/api";
import { liveFromView, type LiveState } from "../data/live";
import AnswerCard from "./AnswerCard";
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
          <AnswerCard live={live} />
          <LiveStream live={live} onOpenEnvelope={onOpenEnvelope} />
          <ResultView view={live.result.view} onOpenEnvelope={onOpenEnvelope} />
          <ReviewPanel aid={aid} view={live.result.view} decisions={decisions} onUpdated={(view) => setLive((s) => (s?.result ? { ...s, result: { ...s.result, view } } : s))} />
          <ReplayPanel aid={aid} />
        </>
      )}
    </div>
  );
}

function duration(a: string | null, b: string | null): string {
  if (!a || !b) return "";
  const d = (Date.parse(b) - Date.parse(a)) / 1000;
  return Number.isFinite(d) ? `${d.toFixed(1)} s` : "";
}

/** Sunum için hazır soru-cevap örnekleri: senaryo başına kart; her koşu açılır, iz kaydı indirilir. */
export function PreparedList({ onOpen }: { onOpen: (aid: string) => void }) {
  const [rows, setRows] = useState<PreparedRow[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    getPrepared()
      .then((r) => setRows(r.rows))
      .catch((e) => setError(String(e)));
  }, []);
  if (error) return <ErrorNotice title={T.error}>{error}</ErrorNotice>;
  if (!rows) return null;
  if (!rows.length) return <Section title={T.prepared}><p className="text-[12.5px] text-ink-3">{T.preparedEmpty}</p></Section>;
  const scenarios = [...new Set(rows.map((r) => r.scenario))];
  const first = rows[0];
  return (
    <div className="flex flex-col gap-4">
      <p className="text-[12.5px] leading-relaxed text-ink-2">
        {T.preparedHelp(rows.length, first.model ?? "—", String(first.temperature ?? "—"), String(first.seed ?? "—"))}
      </p>
      {scenarios.map((sc, i) => {
        const group = rows.filter((r) => r.scenario === sc);
        const tr = group.find((r) => r.lang === "tr") ?? group[0];
        const en = group.find((r) => r.lang === "en");
        return (
          <section key={sc} className="rounded-[18px] bg-surface p-4 shadow-card">
            <div className="flex flex-wrap items-baseline gap-2">
              <StatusPill tone="accent">{sc}</StatusPill>
              <span className="text-[14px] font-semibold text-ink">{T.capabilities[i]?.title ?? sc}</span>
            </div>
            <p className="mt-2 text-[12.5px] leading-relaxed text-ink-2">{tr.question}</p>
            {en && en !== tr && <p className="mt-1 text-[12px] italic leading-relaxed text-ink-3">{en.question}</p>}
            <div className="mt-3 flex flex-col divide-y divide-line">
              {group.map((r) => (
                <div key={r.analysis_id} className="flex flex-wrap items-center gap-2 py-1.5 text-[12px]">
                  <span className="w-16 font-mono text-ink-3">
                    {r.lang.toUpperCase()} · r{r.repeat}
                  </span>
                  <ValuePill tone="accent">{r.label ?? "—"}</ValuePill>
                  <ValuePill tone={r.delivered_by === "model" ? "neutral" : "orange"}>{r.delivered_by ?? "—"}</ValuePill>
                  <span className="font-mono text-ink-3">{duration(r.started_at, r.finished_at)}</span>
                  <span className="ml-auto flex items-center gap-3">
                    {r.in_logs && (
                      <button type="button" onClick={() => onOpen(r.analysis_id)} className="font-mono text-accent-ink underline">
                        {r.analysis_id}
                      </button>
                    )}
                    <a href={traceUrl(r.analysis_id)} download className="text-ink-2 underline hover:text-ink">
                      {T.traceJson}
                    </a>
                  </span>
                </div>
              ))}
            </div>
          </section>
        );
      })}
    </div>
  );
}

/** Geçmiş sekmesi: hazır örnekler (5 senaryo) ve tüm analizler. */
export function HistoryTabs({ onOpen, initial = "prepared" }: { onOpen: (aid: string) => void; initial?: "prepared" | "all" }) {
  const [tab, setTab] = useState<"prepared" | "all">(initial);
  const labels = { prepared: T.prepared, all: T.allAnalyses };
  return (
    <div className="flex flex-col gap-4">
      <SegmentedControl
        className="self-start"
        options={[labels.prepared, labels.all]}
        value={labels[tab]}
        onChange={(v) => setTab(v === labels.all ? "all" : "prepared")}
      />
      {tab === "prepared" ? <PreparedList onOpen={onOpen} /> : <HistoryList onOpen={onOpen} />}
    </div>
  );
}
