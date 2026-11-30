// Harness akış şeması (Beautiful UI Flowchart): ana ekranda durağan, koşu sırasında canlı.
// Canlı durum yalnız olaylardan türetilir (router sonucu, durum mesajlarının k/n adımı, çağrılar,
// zarflar, sonuç); durum, araç ve model adları kodda sabit değildir.
import { ChatBubbleQuestion, CheckCircle, DatabaseCheck, GitFork, Journal, ShieldCheck, Tools } from "iconoir-react";

import Flowchart, { type StepNode, type StepStatus } from "@/components/primitives/Flowchart";

import type { LiveState } from "../data/live";
import type { Dict } from "../data/types";
import { T } from "./i18n";

const HUE = { input: "#9a5cff", harness: "#3b82f6", tools: "#16a34a", gate: "#f09a2f", output: "#64748b" };
const ICON = { width: 15, height: 15, strokeWidth: 1.8 };

type FlowId = keyof typeof T.flow;

const LAYOUT: { id: FlowId; row: number; x: number; hue: string; icon: React.ReactNode; w?: number }[] = [
  { id: "question", row: 0, x: 0.5, hue: HUE.input, icon: <ChatBubbleQuestion {...ICON} />, w: 240 },
  { id: "router", row: 1, x: 0.26, hue: HUE.harness, icon: <GitFork {...ICON} /> },
  { id: "quality", row: 1, x: 0.74, hue: HUE.harness, icon: <DatabaseCheck {...ICON} /> },
  { id: "tools", row: 2, x: 0.5, hue: HUE.tools, icon: <Tools {...ICON} />, w: 250 },
  { id: "gate", row: 3, x: 0.26, hue: HUE.gate, icon: <ShieldCheck {...ICON} /> },
  { id: "validator", row: 3, x: 0.74, hue: HUE.gate, icon: <CheckCircle {...ICON} /> },
  { id: "answer", row: 4, x: 0.5, hue: HUE.output, icon: <Journal {...ICON} />, w: 250 },
];

export const FLOW_EDGES = [
  { from: "question", to: "router" },
  { from: "question", to: "quality" },
  { from: "router", to: "tools" },
  { from: "quality", to: "tools" },
  { from: "tools", to: "gate" },
  { from: "tools", to: "validator" },
  { from: "gate", to: "answer" },
  { from: "validator", to: "answer" },
];

export function flowSteps(captions: Partial<Record<FlowId, string>> = {}): StepNode[] {
  return LAYOUT.map(({ id, row, x, hue, icon, w }) => ({
    id,
    row,
    x,
    w: w ?? 210,
    hue,
    icon,
    kind: { label: T.flow[id].kind, hue },
    title: T.flow[id].title,
    caption: captions[id] ?? T.flow[id].caption,
  }));
}

/** Durağan akış (ana ekran). */
export function StaticFlow() {
  return <Flowchart compact steps={flowSteps()} edges={FLOW_EDGES} />;
}

const str = (v: unknown) => (v === null || v === undefined ? "" : Array.isArray(v) ? v.join(", ") : String(v));

/** Canlı akış: düğüm durumları ve açıklamaları koşu olaylarından. */
export function liveFlow(live: LiveState): { status: Record<FlowId, StepStatus>; captions: Partial<Record<FlowId, string>> } {
  const view = live.result?.view;
  const states = live.messages.filter((m) => m.kind === "state");
  const last = states[states.length - 1];
  const finalState = !!last && !!last.step && last.step === last.steps; // son durum: açıklama turu
  const answered = finalState && live.messages.slice(live.messages.indexOf(last)).some((m) => m.role === "assistant" && m.kind !== "call");
  const route = live.route as Dict | null;
  const done = !!view;
  const failed = !!live.error;

  const status: Record<FlowId, StepStatus> = {
    question: "done",
    router: route ? "done" : failed ? "failed" : "active",
    quality: !route ? "idle" : states.length || done ? "done" : failed ? "failed" : "active",
    tools: !states.length && !done ? "idle" : finalState || done ? (view?.failed_states.length ? "failed" : "done") : failed ? "failed" : "active",
    gate: !finalState && !done ? "idle" : done || answered ? "done" : "active",
    validator: !answered && !done ? "idle" : done ? (view?.validations.at(-1)?.ok === false || view?.flags.rejected ? "failed" : "done") : "active",
    answer: !done ? (failed ? "failed" : "idle") : view?.delivered_by === "model" ? "done" : "failed",
  };

  const gate = (view?.gate ?? {}) as Dict;
  const labels = (gate.labels ?? {}) as Dict;
  const captions: Partial<Record<FlowId, string>> = {};
  if (route) captions.router = [str(route.question_type), str(route.group) || str(route.tickers)].filter(Boolean).join(" · ");
  if (states.length || done) {
    const current = !done && live.current ? `${live.current} · ` : "";
    captions.tools = `${current}${T.callsHeader(live.calls.length)} · ${T.sources(live.envelopes.length)}`;
  }
  if (done) {
    captions.gate = [...new Set([str(gate.gate), str(labels.primary)].filter(Boolean))].join(" → "); // aynıysa tek
    const v = view.validations.at(-1);
    if (v) captions.validator = `${v.ok ? T.ok : T.failed}${view.validations.length > 1 ? ` · ${T.validation(view.validations.length)}` : ""}`;
    captions.answer = `${T.deliveredBy}: ${view.delivered_by}`;
  }
  return { status, captions };
}

export function LiveFlow({ live }: { live: LiveState }) {
  const { status, captions } = liveFlow(live);
  return <Flowchart compact steps={flowSteps(captions)} edges={FLOW_EDGES} status={status} />;
}
