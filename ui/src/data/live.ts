// Canlı koşu durumu: olaylardan türetilir. Durum, araç, kod adları olaylardan okunur.
import type { AnalysisView, Dict, Json, RunEvent, TimelineItem } from "./types";

export type LiveCall = {
  n: number;
  state: string | null;
  tool: string;
  arguments: Json;
  eid: string | null; // çalıştıysa zarf kimliği
  code: string | null; // harness müdahalesi (çalıştırılmadı)
};

export type LiveState = {
  running: boolean;
  route: Dict | null;
  states: string[]; // sırayla görülen durumlar
  current: string | null;
  waiting: boolean; // model turu bekleniyor
  harnessLines: string[];
  corrections: string[];
  calls: LiveCall[];
  envelopes: { eid: string; envelope: Dict }[];
  messages: TimelineItem[];
  other: RunEvent[]; // tanınmayan olaylar (genel görünüm)
  result: { analysis_id: string; view: AnalysisView } | null;
  error: { error: string; message: string } | null;
};

export const emptyLive = (): LiveState => ({
  running: true,
  route: null,
  states: [],
  current: null,
  waiting: false,
  harnessLines: [],
  corrections: [],
  calls: [],
  envelopes: [],
  messages: [],
  other: [],
  result: null,
  error: null,
});

const HARNESS_PREFIX = /^\[[A-Z]+\]\s?/; // "[HARNESS] …" gibi satır öneki (ad sabit değil)

export function applyEvent(s: LiveState, e: RunEvent): LiveState {
  switch (e.type) {
    case "route":
      return { ...s, route: (e.route as Dict) ?? null };
    case "state": {
      const name = String(e.state);
      return { ...s, current: name, states: s.states.includes(name) ? s.states : [...s.states, name] };
    }
    case "turn_started":
      return { ...s, waiting: true };
    case "turn":
      return { ...s, waiting: false };
    case "envelope":
      return { ...s, envelopes: [...s.envelopes, { eid: String(e.eid), envelope: e.envelope as Dict }] };
    case "message": {
      const item = { ...(e as unknown as TimelineItem), content: String((e.message as Dict)?.content ?? "") };
      const next = { ...s, messages: [...s.messages, item] };
      if (item.kind === "harness")
        next.harnessLines = [
          ...s.harnessLines,
          ...(item.content ?? "").split("\n").map((l) => l.replace(HARNESS_PREFIX, "")).filter(Boolean),
        ];
      if (item.kind === "correction") next.corrections = [...s.corrections, item.content ?? ""];
      if (item.kind === "call")
        next.calls = [
          ...s.calls,
          { n: s.calls.length + 1, state: s.current, tool: String(item.tool ?? "?"), arguments: item.arguments ?? null, eid: null, code: null },
        ];
      if ((item.kind === "tool_result" || item.kind === "harness_tool_message") && s.calls.length) {
        const calls = [...s.calls];
        const last = { ...calls[calls.length - 1] };
        if (item.kind === "tool_result") last.eid = item.eid ?? null;
        else last.code = item.code ?? null;
        calls[calls.length - 1] = last;
        next.calls = calls;
      }
      return next;
    }
    case "result":
      return { ...s, running: false, waiting: false, result: { analysis_id: String(e.analysis_id), view: e.view as AnalysisView } };
    case "error":
      return { ...s, running: false, waiting: false, error: { error: String(e.error), message: String(e.message) } };
    case "queued":
    case "started":
      return s;
    default:
      return { ...s, other: [...s.other, e] };
  }
}

/** Kayıtlı analizden aynı akış görünümü: zaman çizelgesi olaylara çevrilip aynı indirgeyiciden
 *  geçer (canlı ve kayıtlı görünüm tek kod yolu). */
export function liveFromView(aid: string, view: AnalysisView): LiveState {
  let s: LiveState = { ...emptyLive(), route: view.route };
  let seq = 0;
  for (const item of view.timeline) {
    if (item.kind === "state" && item.state) s = applyEvent(s, { seq: seq++, t: 0, type: "state", state: item.state });
    s = applyEvent(s, { seq: seq++, t: 0, type: "message", ...item, message: { content: item.content ?? "" } });
  }
  return { ...s, running: false, waiting: false, result: { analysis_id: aid, view } };
}
