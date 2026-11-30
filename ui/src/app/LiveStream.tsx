// 2. Canlı akış: ThinkingState (router + harness satırları, düzeltme), TaskRows (durumlar),
// ToolChips (araç çağrıları; harness müdahale kodları chip'te), LoadingState (model turu).
import LoadingState from "@/components/primitives/LoadingState";
import TaskRows, { type TaskRow } from "@/components/primitives/TaskRows";
import ThinkingState from "@/components/primitives/ThinkingState";
import ToolChips, { type ToolStep } from "@/components/primitives/ToolChips";

import { KeyValue, Section } from "../components/custom";
import type { LiveCall, LiveState } from "../data/live";
import type { Json } from "../data/types";
import { T } from "./i18n";

export function argLines(args: Json): { text: string }[] {
  if (!args || typeof args !== "object" || Array.isArray(args)) return [{ text: JSON.stringify(args) }];
  return Object.entries(args).map(([k, v]) => ({ text: `${k}: ${typeof v === "string" ? v : JSON.stringify(v)}` }));
}

export function callSteps(calls: LiveCall[]): ToolStep[] {
  return calls.map((c) => ({
    icon: c.eid ? "run" : "think",
    label: `${c.n}. ${c.tool}`,
    chip: c.eid ?? c.code ?? "…",
    mono: true,
    detailMono: true,
    detail: c.code && !c.eid ? [{ text: `${c.code}: ${T.notExecuted}` }, ...argLines(c.arguments)] : argLines(c.arguments),
  }));
}

export function stateRows(states: string[], calls: LiveCall[], current: string | null, running: boolean, failed: string[]): TaskRow[] {
  return states.map((name, i) => {
    const mine = calls.filter((c) => c.state === name);
    return {
      key: name,
      label: name,
      amount: T.calls_in_state(mine.length),
      status: failed.includes(name) ? "failed" : running && name === current ? "running" : "done",
      step: i + 1,
      details: mine.map((c) => ({ label: `${c.n}. ${c.tool}`, meta: c.eid ?? c.code ?? "…" })),
    };
  });
}

export default function LiveStream({ live, onOpenEnvelope }: { live: LiveState; onOpenEnvelope: (eid: string) => void }) {
  const failed = live.result?.view.failed_states ?? [];
  return (
    <div className="flex flex-col gap-4">
      <Section title={T.routerTitle}>
        <ThinkingState
          variant="Steps"
          working={live.running && live.calls.length === 0}
          active={T.routerWorking}
          done={T.routerDone}
          rows={live.harnessLines.map((line) => ({ primary: line }))}
        />
        {live.route && (
          <div className="mt-2">
            <KeyValue data={live.route} />
          </div>
        )}
      </Section>
      {live.states.length > 0 && (
        <Section title={T.states}>
          <TaskRows variant="List" rows={stateRows(live.states, live.calls, live.current, live.running, failed)} labels={{ completed: T.ok, failed: T.failed }} />
        </Section>
      )}
      {live.calls.length > 0 && (
        <Section title={T.calls}>
          <ToolChips
            instant
            steps={callSteps(live.calls)}
            diffs={[]}
            labels={{ header: T.callsHeader(live.calls.length) }}
            onSelect={(label) => {
              const call = live.calls.find((c) => `${c.n}. ${c.tool}` === label);
              if (call?.eid) onOpenEnvelope(call.eid);
            }}
          />
        </Section>
      )}
      {live.corrections.length > 0 && (
        <Section title={T.corrections}>
          <ThinkingState variant="Reasoning" working={false} done={T.corrections} rows={live.corrections.flatMap((c) => c.split("\n").filter(Boolean).map((primary) => ({ primary })))} />
        </Section>
      )}
      {live.running && live.waiting && <LoadingState variant="Dots" label={`${T.waiting} · ${live.current ?? ""}`} />}
      {live.other.length > 0 && (
        <Section title={T.other}>
          {live.other.map((e) => (
            <KeyValue key={e.seq} data={e as unknown as Record<string, Json>} />
          ))}
        </Section>
      )}
    </div>
  );
}
