// Görünüm modeli (src/bist/ui/view.py ile aynı sözleşme; docs/ui_design.md §5).
// Bilinmeyen alanlar `unknown` kalır ve genel görünümle çizilir; hiçbir ad sabit kodlanmaz.

export type Json = null | boolean | number | string | Json[] | { [key: string]: Json };
export type Dict = { [key: string]: Json };

export type TimelineItem = {
  kind: string; // system | question | harness | state | call | tool_result | harness_tool_message | correction | text | generic | …
  index: number;
  role?: string;
  content?: string;
  state?: string;
  step?: number;
  steps?: number;
  tool?: string;
  arguments?: Json;
  eid?: string | null;
  code?: string;
};

export type EnvelopeSummary = { eid: string; tool: string | null; gate: string | null; warnings: string[] };

export type EvidenceLine = { text: string; eids: string[] };

export type AnswerView = {
  raw: string;
  short: string | null;
  evidence: EvidenceLine[];
  warnings: string | null;
  label: string | null;
  parsed: boolean;
  eids_in_text: string[];
};

export type Validation = { ok: boolean; hard: string[]; soft: string[]; label?: string | null; info?: string[] };

export type ChartBar = { key: string; value: number };
export type ChartView = { eid: string; tool: string | null; path: string; bars: ChartBar[] };

export type CallRecord = {
  state?: string;
  name?: string | null;
  arguments?: Json;
  model_arguments?: Json;
  eid?: string | null;
  code?: string | null;
  gate?: string | null;
  [key: string]: Json | undefined;
};

export type AnalysisView = {
  header: {
    analysis_id: string | null;
    question: string | null;
    as_of: string | null;
    model: string;
    format: string | null;
    setup: string | null;
    lang: string;
    source: string | null;
  };
  route: Dict;
  timeline: TimelineItem[];
  decisions: Dict[];
  turns: Dict[];
  calls: CallRecord[];
  harness_calls: Dict[];
  envelopes: EnvelopeSummary[];
  gate: Dict | null;
  failed_states: string[];
  invalid_calls: Json[];
  validations: Validation[];
  answers: string[];
  answer: AnswerView;
  delivered_by: string;
  flags: { rejected: boolean; truncated: boolean; interrupted: boolean };
  review: { status: string; current: Json; history: Dict[] };
  charts: ChartView[];
  meta: Dict;
  /** İz bilgisi: Ollama seçenekleri, zaman damgaları, sistem istemi, harness sürümü (eski günlükte null). */
  run?: {
    options: { tool_turns?: Dict | null; answer_turn?: Dict | null } | null;
    started_at: string | null;
    finished_at: string | null;
    tool_timing: { eid: string; started_at: string | null; finished_at: string | null }[];
    system_prompt: string | null;
    commit: string | null;
    procedural_version: string | null;
  };
  extra: Dict;
};

export type ModelRow = { name: string; format: string | null; error: string | null };

export type Health = {
  ok: boolean;
  analysis_date: string;
  default_model: string;
  setups: string[];
  ollama_error: string | null;
  models: ModelRow[];
  review_decisions: string[];
};

// Canlı koşu olayı (src/bist/ui/events.py, runs.py): `type` bilinmiyorsa genel olay.
export type RunEvent = { seq: number; t: number; type: string; [key: string]: unknown };
