// Ana ekran özetleri: Beautiful UI InsightCards (sayfalı kart). Veri hazır örneklerden
// (/api/prepared) ve karar günlüğünden (/api/analyses); etiket ve kaynak adları veriden okunur.
import { useEffect, useState } from "react";

import InsightCards, { type InsightPage } from "@/components/primitives/InsightCards";

import { getAnalyses, getPrepared, type PreparedRow, type Summary } from "../data/api";
import { T } from "./i18n";

type Bar = { key: string; value: number; text: string };

/** Kütüphanenin yüzey/çizgi belirteçleriyle küçük yatay çubuklar (değerler 0–1 oran). */
function Bars({ bars }: { bars: Bar[] }) {
  return (
    <div className="flex flex-col gap-1.5 rounded-[12px] bg-inset p-3 shadow-hairline">
      {bars.map((b) => (
        <div key={b.key} className="grid grid-cols-[minmax(90px,auto)_1fr_64px] items-center gap-2">
          <span className="truncate font-mono text-[11px] text-ink-2">{b.key}</span>
          <span className="h-2 overflow-hidden rounded-full bg-field">
            <span className="block h-full rounded-full bg-accent" style={{ width: `${Math.round(b.value * 100)}%` }} />
          </span>
          <span className="text-right font-mono text-[11px] tabular-nums text-ink">{b.text}</span>
        </div>
      ))}
    </div>
  );
}

function counts(values: (string | null)[]): Bar[] {
  const n = values.length || 1;
  const map = new Map<string, number>();
  for (const v of values) map.set(v ?? "—", (map.get(v ?? "—") ?? 0) + 1);
  return [...map.entries()]
    .sort((a, b) => b[1] - a[1])
    .map(([key, c]) => ({ key, value: c / n, text: `${c} · ${Math.round((c / n) * 100)}%` }));
}

const secs = (r: PreparedRow) => (r.started_at && r.finished_at ? (Date.parse(r.finished_at) - Date.parse(r.started_at)) / 1000 : NaN);

export default function Insights({ onOpen }: { onOpen: (tab: "prepared" | "all") => void }) {
  const [prepared, setPrepared] = useState<PreparedRow[] | null>(null);
  const [log, setLog] = useState<Summary[] | null>(null);
  useEffect(() => {
    getPrepared().then((r) => setPrepared(r.rows)).catch(() => setPrepared([]));
    getAnalyses(300).then((r) => setLog(r.rows)).catch(() => setLog([]));
  }, []);
  if (!prepared || !log) return null;

  const pages: InsightPage[] = [];
  if (prepared.length) {
    const labels = counts(prepared.map((r) => r.label));
    pages.push({ key: "labels", prose: T.insightLabels(prepared.length, labels[0].key, labels[0].text.split(" · ")[1]), Card: () => <Bars bars={labels} />, pill: T.insightOpenPrepared });
    const delivered = counts(prepared.map((r) => r.delivered_by));
    const model = prepared.filter((r) => r.delivered_by === "model").length;
    pages.push({ key: "delivered", prose: T.insightDelivered(model, prepared.length), Card: () => <Bars bars={delivered} />, pill: T.insightOpenPrepared });
    const scenarios = [...new Set(prepared.map((r) => r.scenario))];
    const means = scenarios.map((s) => {
      const xs = prepared.filter((r) => r.scenario === s).map(secs).filter(Number.isFinite);
      return { s, m: xs.reduce((a, b) => a + b, 0) / (xs.length || 1) };
    });
    const max = Math.max(...means.map((x) => x.m), 1);
    const all = prepared.map(secs).filter(Number.isFinite);
    const avg = (all.reduce((a, b) => a + b, 0) / (all.length || 1)).toFixed(1);
    pages.push({
      key: "duration",
      prose: T.insightDuration(avg),
      Card: () => <Bars bars={means.map((x, i) => ({ key: `${x.s} · ${T.capabilities[i]?.title ?? ""}`, value: x.m / max, text: `${x.m.toFixed(1)} s` }))} />,
      pill: T.insightOpenPrepared,
    });
  }
  if (log.length) {
    const labels = counts(log.map((r) => r.label));
    pages.push({ key: "log", prose: T.insightLog(log.length), Card: () => <Bars bars={labels.slice(0, 6)} />, pill: T.insightOpenHistory });
  }
  if (!pages.length) return null;
  return (
    <div className="rounded-[18px] bg-surface p-4 shadow-card">
      <InsightCards fill pages={pages} labels={{ title: T.insightsTitle }} onPill={(key) => onOpen(key === "log" ? "all" : "prepared")} />
    </div>
  );
}
