// 4. İnsan incelemesi (PDF §27): ApprovalCard (karar + not); geçmiş ThinkingState satırları.
// Karar kodları sunucudan (harness.log.add_review'ın kabul ettikleri); kayıt yalnız ekleme.
import { useState } from "react";

import ApprovalCard from "@/components/primitives/ApprovalCard";
import ThinkingState from "@/components/primitives/ThinkingState";

import { ErrorNotice, Section } from "../components/custom";
import { postReview } from "../data/api";
import type { AnalysisView } from "../data/types";
import { T } from "./i18n";

export default function ReviewPanel({
  aid,
  view,
  decisions,
  onUpdated,
}: {
  aid: string;
  view: AnalysisView;
  decisions: string[];
  onUpdated: (view: AnalysisView) => void;
}) {
  const [error, setError] = useState<string | null>(null);
  const [round, setRound] = useState(0); // gönderimden sonra kart yeniden açılır
  const options = [...decisions.map((d) => T.decision(d)), T.noteOnly];
  const submit = async (answers: Record<number, number[]>, custom: Record<number, string>) => {
    const picked = answers[0]?.[0];
    const decision = picked !== undefined && picked < decisions.length ? decisions[picked] : null;
    const note = [custom[0], custom[1]].filter((x) => x?.trim()).join(" — ");
    setError(null);
    try {
      onUpdated((await postReview(aid, decision, note)).view);
      setRound((r) => r + 1);
    } catch (e) {
      setError(String(e));
    }
  };
  const history = view.review.history;
  return (
    <Section title={T.review} aside={view.review.status}>
      <ApprovalCard
        key={round}
        resettable={false}
        questions={[
          { q: T.reviewQuestion, type: "radio", options },
          { q: T.reviewNote, type: "check", options: [] },
        ]}
        labels={{ skip: T.skip, continue: T.continue, send: T.send, customPlaceholder: T.notePlaceholder, sentMessage: T.saved }}
        onSubmitted={submit}
      />
      {error && <ErrorNotice title={T.error}>{error}</ErrorNotice>}
      {history.length > 0 && (
        <div className="mt-3">
          <ThinkingState
            variant="Steps"
            working={false}
            done={T.reviewHistory(history.length)}
            rows={history.map((h) => ({
              primary: `${h.decision ? T.decision(String(h.decision)) : T.noteOnly}${h.note ? ` — ${h.note}` : ""}`,
              secondary: String(h.at ?? ""),
            }))}
          />
        </div>
      )}
    </Section>
  );
}
