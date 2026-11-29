// Bir harness koşusunu başlatıp olaylarını canlı duruma indirger (ana ekran ve yan yana ekran).
import { useCallback, useRef, useState } from "react";

import { getEnvelope, startRun, streamRun } from "../data/api";
import { applyEvent, emptyLive, type LiveState } from "../data/live";

export type RunOptions = { model: string; setup: string; asOf: string };

export function useRun() {
  const [live, setLive] = useState<LiveState | null>(null);
  const envelopes = useRef<Map<string, unknown>>(new Map());

  const run = useCallback(async (question: string, o: RunOptions) => {
    envelopes.current = new Map();
    setLive(emptyLive());
    try {
      const { run_id } = await startRun({ question, model: o.model, setup: o.setup, as_of: o.asOf || null });
      await streamRun(run_id, (event) => {
        if (event.type === "envelope") envelopes.current.set(String(event.eid), event.envelope);
        setLive((s) => (s ? applyEvent(s, event) : s));
      });
    } catch (e) {
      setLive((s) => ({ ...(s ?? emptyLive()), running: false, error: { error: "Error", message: String(e) } }));
    }
  }, []);

  /** Zarf: canlı akıştan, yoksa kayıtlı analizden. */
  const envelope = useCallback(
    async (eid: string) => {
      const local = envelopes.current.get(eid);
      if (local) return local;
      const aid = live?.result?.analysis_id;
      return aid ? getEnvelope(aid, eid) : null;
    },
    [live],
  );

  return { live, setLive, run, envelope };
}
