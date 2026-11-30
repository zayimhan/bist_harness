<div class="cover">

# BIST Harness: A Locally Fine-Tuned, Tool-Calling Financial Analysis Assistant for 30 BIST 100 Stocks

<p><b>Final Technical Report</b></p>
<p>zayimhan korkmaz — Student No. 20220808055</p>
<p>CSE-481 Engineering Economics — Fall 2026</p>
<p>30.11.2026</p>
<p>Analysis date of the study: 10.09.2026 · Data period: 01.01.2024 – 10.09.2026</p>
<p>Repository: github.com/zayimhan/bist_harness</p>

</div>

# Abstract

This project builds a financial analysis assistant for a fixed universe of 30 BIST 100 stocks (plus 4 basket stocks used only for sector medians) whose analysis date is 10.09.2026 and which must never use later information. Following the course announcement's principle — the LLM interprets, Python tools calculate, the harness controls, backtests verify, the model runs locally — every number in an answer comes from one of 12 deterministic tools that read frozen, SHA-256-manifested data under point-in-time rules. A stateful harness routes each question to a plan, restricts which tools the model may call in each state, checks every call against the entities in the question, gates the allowed labels (RISK_GATE) and validates the final answer; an answer that contains a number not present in any tool output is never delivered. The model is Qwen3-4B-Instruct-2507 fine-tuned with QLoRA on 840 decision points produced by the harness itself ("bist-ft"), quantized to GGUF q4_K_M and served by Ollama without internet access. Acceptance criteria were committed before results were seen; bist-ft passed all nine (K1–K9) against the base model. A second fine-tune (bist-ft2) was trained and, under a selection rule written before its second measurement, was not selected. Five reproducible research reports and four pre-registered strategy variants are included; no variant's apparent success survived multiple-testing correction. In the final rehearsal of the instructor's five questions (TR/EN, two repeats), all 20 answers were delivered by the model, with zero unsupported numbers. Known limitations — no news/speech layer, no vector RAG, a small model that still mislabels weekdays or omits requested comparisons — are documented with the runs that show them.

# 1. Introduction

## 1.1 Problem

A financial AI system is not valuable because it produces a confident sentence; it is valuable when its data are correctly timed, its calculations are reproducible, its actions are constrained and its evidence can be inspected and challenged (project PDF §38). Small language models are fluent but unreliable calculators: in our first measurement the base model, asked the sector catch-up question without tools, produced 24 numbers, none of which was supported by any data (Section 6.5). The project therefore separates the roles: the model only decides *which* deterministic analysis to run and *explains* its output.

## 1.2 The announcement's principle and our architecture

The course announcement states: *"LLM interprets and explains. Python tools calculate. The harness controls. Backtests verify. The model runs locally."* Table 1.1 maps each clause to a component.

| Principle | Component | Where |
|---|---|---|
| LLM interprets and explains | bist-ft (Qwen3-4B-Instruct-2507 + QLoRA), message format `harness_fmt_v2` | `src/bist/harness/llm.py`, `harness/format.py`, `data/reference/model_provenance.json` |
| Python tools calculate | 12 tools returning a standard envelope; pure computations in `bist.analytics` | `src/bist/tools/`, `src/bist/analytics/`, docs/tools.md |
| The harness controls | router, state plans, per-state tool permissions, retry policy, ENTITY_MISMATCH, RISK_GATE, validator, decision log | `src/bist/harness/`, docs/harness.md, docs/harness_design.md |
| Backtests verify | `run_backtest` (timing, costs, money-market benchmark, walk-forward), strategy variants with Holm correction | docs/backtest.md, docs/strategies.md, `research/` |
| The model runs locally | GGUF q4_K_M served by Ollama; analysis code cannot import network code | `tests/test_architecture.py`, docs/submission.md |

Source: `../proje_duyurusu.txt`; docs/architecture.md (commit 8a42440).

The data flow is one-directional: `pipeline` (the only network code) downloads and freezes raw data with SHA-256 manifests → `datastore` reads it offline and applies corrections and publication-time rules at read time → `tools` compute → `harness` orchestrates the model → the decision log and trace record everything.

## 1.3 Contributions

1. A point-in-time data layer for prices, KAP financial statements, FX/CPI and policy-rate decisions, with look-ahead blocked in code (`LookAheadError`) and tested.
2. Twelve deterministic tools with a common envelope, a compact model view and warning codes that encode the PDF §38 distinctions.
3. Five reproducible research reports (§36) and four strategy variants whose rules and periods were fixed before results were seen.
4. A stateful harness with explicit states, per-state tool permissions, entity checks against the question, a risk gate and a validator that refuses unsupported numbers.
5. A QLoRA fine-tune trained on harness-generated decision points, evaluated against pre-registered criteria, and a pre-registered model-selection rule applied to a second fine-tune.
6. Integrity and reproducibility measures: delivered-text provenance, code checks against hard-coded answers, full traces with model/data SHA-256 values, and a verified submission package.

# 2. Data

## 2.1 Universe and sector map

The universe is fixed at 30 BIST 100 stocks. Ten peer groups provide sector-relative analyses; four basket stocks (GARAN, ISCTR, YKBNK, SAHOL) are *not* in the universe but enter group medians and fundamental comparisons. Eight stocks have no peer group, so sector-relative analysis is not available for them (the tools return `NO_PEER_GROUP`).

| Group | Members (basket stocks in italics) | Sector benchmark |
|---|---|---|
| BANKA | AKBNK, *GARAN*, *ISCTR*, *YKBNK* | XBANK |
| HOLDING | KCHOL, *SAHOL* | XU100 |
| PERAKENDE | BIMAS, MGROS, MAVI | XU100 |
| KIMYA_PETROKIMYA | TUPRS, PETKM, SASA, GUBRF | XU100 |
| OTOMOTIV_DAYANIKLI | FROTO, TOASO, ARCLK | XU100 |
| HAVAYOLU | THYAO, PGSUS | XU100 |
| DEMIR_CELIK | EREGL, KRDMD | XU100 |
| TELEKOM | TCELL, TTKOM | XU100 |
| ELEKTRIK | ENJSA, AKSEN | XU100 |
| SAGLIK | MPARK, ECILC | XU100 |
| (no group) | ASELS, CCOLA, TRALT, ENKAI, EKGYO, TURSG, OYAKC, ISMEN | — |

Source: `src/bist/config.py` (`UNIVERSE`, `PEER_GROUPS`, `PEER_ONLY`, `GROUP_BENCHMARKS`), docs/data_dictionary.md (commit 8a42440).

Indices XU100, XBANK and XUSIN are also downloaded. The trading calendar is built from the universe stocks, because XU100 on Yahoo misses 25 December days.

## 2.2 Sources

| Dataset | Source and method | Period | Point-in-time rule |
|---|---|---|---|
| Prices (OHLCV, adj. close) | Yahoo Finance via `yfinance`, downloaded once and frozen | 2024-01-01 → | rows after `as_of` dropped at read time |
| Corporate actions | Yahoo dividends/splits + manual table `data/reference/corporate_actions.csv` | same | applied at read time |
| Quarterly financial statements | KAP "Finansal Tablolar" files, downloaded **manually** and imported with `python -m bist.pipeline.kap_import` | filings 2024–2026 | visible from `available_from` |
| FX (USD/TRY, EUR/TRY), CPI | TCMB EVDS3 | 2024 → | release dates; CPI chained across two base years |
| Policy-rate decisions | TCMB announcements, `data/reference/policy_rate_decisions.csv` (29 decisions incl. holds) | 2023-12-21 → | visible on the decision date (14:00) |
| Fed funds target range | FRED | 2024 → | announcement date |

Source: docs/data_dictionary.md, docs/fundamentals.md, docs/macro.md; manifests `data/raw/*/manifest.json`; inventory `submission/out/attachments/knowledge_base.json` (commit 8f1b746).

**Deviation from PDF §35 (Fintables).** The project PDF expects quarterly data from Fintables. We used KAP instead: KAP is the primary official disclosure source and carries the disclosure timestamp needed for point-in-time alignment. Files were downloaded manually; no automated scraping was performed, in line with the sites' terms of use. Secondary aggregators were not used because they are not point-in-time (their pages show restated figures without the original disclosure time).

## 2.3 Point-in-time alignment and look-ahead protection

- **Analysis date as a hard limit.** Every tool call carries `as_of`; `check_as_of` raises `LookAheadError` for any date after 2026-09-10, and the harness overwrites the model's `as_of` with the run's own (the model cannot move it).
- **Publication time for fundamentals.** A statement becomes visible at `available_from`: the same trading day if disclosed before 10:00, otherwise the next trading day. `known_statements` never processes rows published after `as_of`; a test checks that the output is identical to a run in which those rows were deleted.
- **Unfinished horizons.** Forward returns whose horizon ends after `as_of` are reported as incomplete (`END_CLIPPED`, `INCOMPLETE_FORWARD`) and excluded from statistics. The golden test `tests/golden/q4_tuprs.json` fixes the TUPRS 2026 Q2 20-day reaction (complete on 2026-09-01) and a clipped BIMAS case.
- **Reporting calendar.** Periods whose filing deadline passed but which were not yet disclosed are flagged `PERIOD_NOT_YET_REPORTED` from the calendar alone.

Source: docs/architecture.md, docs/fundamentals.md, docs/fundamental_change.md, `tests/test_datastore_*`.

## 2.4 Corrections

| Issue | Treatment |
|---|---|
| Placeholder rows on 2024-04-09 (Yahoo) | dropped (`PLACEHOLDER_ROWS_DROPPED`) |
| CCOLA 1000% bonus issue missing in Yahoo adjustment | corrected manually (`corporate_actions.csv`) |
| Dividends after the analysis date already folded into Yahoo `adj_close` | `adj_close` re-based so post-`as_of` events have no effect (5 stocks) |
| SASA volume recorded as 0 on 135 days | `volume = NaN`; SASA volume flagged unreliable |
| TRALT ticker change (KOZAL → TRALT, 2025-11-24) placeholder row | single missing day; no split |
| IAS 29 (inflation accounting) varies by company | per-company flag `data/reference/ias29.csv`; GUBRF uncertain → TTM values NaN |
| Q4 values | annual − 9-month, flagged `Q4_APPROX` |

Source: docs/data_dictionary.md, docs/fundamentals.md.

## 2.5 Quality gates and manual checks

`check_data_quality` and `python -m bist.pipeline.quality` (same functions) report warnings, blocks, staleness and leakage per dataset; the overall status is `PASS_WITH_WARNINGS` with no `HARD_BLOCK`. Manual checks: CPI values against official TÜİK releases; basket-stock statements (77 KAP files) checked against the PDF filings, 24/24 line items matching (commit 624574d); the import method reproduced AKBNK and KCHOL metrics exactly. Source: docs/data_quality.md, docs/fundamentals.md "Sepet hisseleri".

# 3. Tools

## 3.1 Twelve tools

| Tool | Question it answers | Main output | Doc |
|---|---|---|---|
| `get_stock_history`, `get_index_history` | price path in a window | OHLCV summary | tools.md |
| `calculate_indicators` | current technical state | SMA/EMA/RSI/MACD/Bollinger/ATR/KAMA/Supertrend/Ichimoku | indicators.md |
| `detect_reversal_events` | did an event family (11) lead to a move? | events, success rate vs base rate, binomial p, conditions | events.md |
| `find_support_resistance` | where are the levels? | pivot clusters, touches, strength | levels.md |
| `rank_sector_relative_strength` | who lags the group? | lag vs peer median, percentile, leader/laggard | relative.md |
| `run_backtest` | did the signal work historically? | signal study (hit vs base, Holm), portfolio vs money market, walk-forward | backtest.md |
| `test_weekday_pattern` | weekday / multi-day patterns | weekday effect, week sequence, streak and large-move reversal, stability | patterns.md |
| `get_fundamental_metrics` | how did the statements change? | margins, growth, leverage per quarter | fundamentals.md |
| `calculate_fundamental_change` | did improving quarters get a better reaction? | abnormal returns at 1/5/20 days vs XU100, sector, peers; Welch | fundamental_change.md |
| `get_macro_context` | FX/rates context and a stock's FX relation | levels, changes, correlation, beat rate in FX-up weeks | macro.md |
| `check_data_quality` | can the data be trusted? | gate, warnings, blocks | data_quality.md |

Source: `bist.tools` registry; docs/tools.md, docs/coverage.md §32 (commit 8a42440).

## 3.2 Envelope, model view and budgets

Every tool returns an envelope: `tool`, `version`, `as_of`, `data_window`, `params`, `result`, `n_observations`, `warnings[]`, `gate`, `sources[]` (dataset, key, manifest SHA-256). Rounding is fixed (percentages 2 decimals, prices 2, ratios 4) and serialization is deterministic. `call_tool` never raises: errors become codes (`INVALID_PARAMS`, `INVALID_RANGE`, `INSUFFICIENT_DATA`, `LOOK_AHEAD` → `HARD_BLOCK`). The model sees a shortened *model view* (≤ 1,200 tokens per result, `sources`/`params` removed); the full envelope stays in the decision log. The compact schema of all 12 tools is about 3,849 tokens (estimate), under the 4,000-token budget enforced by `tests/test_tools_view.py`.

## 3.3 Statistics

| Concept | Rule |
|---|---|
| Base rate | the same stock's success rate over all days (not 50%) |
| Event test | one-sided binomial vs base rate (h = 5 decision horizon) |
| Multiple testing | Holm within a declared family (horizons, weekdays, variants, stocks across the universe) |
| Fundamental reaction | Welch t-test, improving vs non-improving quarters; abnormal return = stock − benchmark (simple difference, no beta) |
| Weekday effect | per-day Welch (Holm over 5 days) and Kruskal–Wallis; in-/out-of-sample stability |
| Backtest | signal at t close, entry t+1 open, exit t+h close; 0.2% cost + slippage per side; money-market (policy rate) benchmark; walk-forward folds of 126 days |

Source: docs/events.md, docs/backtest.md, docs/patterns.md, docs/fundamental_change.md, docs/macro.md.

## 3.4 Warning codes and the PDF §38 distinctions

| PDF §38 distinction | Code / mechanism |
|---|---|
| Correlation ≠ causation | `CORRELATION_NOT_CAUSATION`; fundamental tool's causality note |
| Backtest ≠ future guarantee | `BELOW_MONEY_MARKET`, walk-forward folds, `LOW_SAMPLE` |
| Prediction ≠ profitable strategy | costs in every backtest; `COST_ERASES_EDGE` |
| Historical evidence ≠ investment advice | allowed label set (`config.Action`), advice refusal, validator patterns |
| LLM confidence ≠ probability | labels from a deterministic rule (`tools/core/labels.py`), not from the model |
| Fundamental strength ≠ price increase | `calculate_fundamental_change` with Welch p and `LOW_SAMPLE` |
| Expert commentary ≠ fact | not covered (no news/speech layer, Section 9) |

Source: docs/tools.md, docs/labels.md.

# 4. Research results (PDF §36)

## 4.1 Reproducible reports

All reports are generated by one command, `python research/build_reports.py`, and are byte-for-byte deterministic. Each number in a report is taken from a tool envelope stored next to it (243 envelopes); a check fails the build if a number is not found. Each report records the analysis date, commit, data fingerprint and tool versions. Case labels come from the same deterministic rule the harness uses.

| Report | Case | Case label | Universe test | Significant after Holm |
|---|---|---|---|---|
| 01 Technical reversal events | ASELS (Q3) | INVESTIGATE | `bb_lower_touch` h=5, 30 stocks | 0 |
| 02 Sector laggard / catch-up | PERAKENDE (Q1) | WATCH | `sector_catch_up` h=10, 10 groups | 0 |
| 03 Weekday and multi-day patterns | THYAO (Q2) | INVESTIGATE | weekday effect (Kruskal, in-sample) | 8 |
| 04 Fundamentals and post-disclosure reaction | TUPRS (Q4) | INVESTIGATE | improvement reaction h=20 (Welch) | 1 |
| 05 Macro and contextual evidence | EREGL (Q5) | WATCH | beat rate in USD/TRY-up weeks | 0 |
| 06 Strategy variants A–D | strategies_v1 | WATCH | variants in test period (Holm) | 0 |

Source: `research/reports/2026-09-10/00_index.md` (report commit 2e658a1).

## 4.2 Technical reversal (ASELS)

ASELS touched the lower Bollinger Band 18 times. The 5-day success rate was 72.22% against a base rate of 59.22% (one-sided binomial p = 0.19), so the evidence is not significant and the sample is small (`LOW_SAMPLE`). The condition subsets the instructor asked about are tiny: RSI trough with high volume never co-occurred (n = 0); "Supertrend down and below cloud" had n = 6 (100%, raw p 0.0431) — a multiple comparison on a very small subset, which by rule cannot carry a candidate label. Across the 30-stock universe no stock remained significant after Holm.

Source: `research/reports/2026-09-10/01_reversal.md`.

## 4.3 Sector laggard / catch-up (PERAKENDE)

As of 2026-09-10, MAVI lagged its peer median most over 20 trading days (−11.26 points; 14th percentile of its own history); BIMAS led (+17.64 points). Historically, entries into a lag of −5 points or worse (81 signals) had hit rates of 60.00% / 52.50% / 50.00% at 5 / 10 / 20 days against base rates of 49.41% / 50.62% / 49.26%; the Holm-adjusted p-values over the three horizons were 0.1111 / 0.8233 / 0.8233. The strategy portfolio ended 57.78 points below the money market. None of the 10 groups was significant after Holm (TELEKOM and SAGLIK had raw p ≈ 0.01, Holm 0.1030).

Source: `research/reports/2026-09-10/02_sector.md`.

## 4.4 Weekday and multi-day patterns (THYAO)

The instructor's "Monday–Wednesday down, then Thursday–Friday up" (DDDUU) pattern occurred fully in 6 of 87 complete in-sample weeks (2024–2025); weeks meeting the condition (19) had a Thursday–Friday mean of 1.36% versus 0.71% otherwise (Welch p 0.2656). Out of sample (2026) only 3 condition weeks occurred and the difference reversed (−0.49 points). Stability: `not_significant`. Across the universe, 8 stocks show an in-sample weekday effect after Holm (Kruskal–Wallis) — notably TRALT, whose effect comes from Thursdays and holds in 2024 and 2025 separately — but no stock's DDDUU pattern is significant.

Source: `research/reports/2026-09-10/03_weekday.md`; TRALT diagnosis in docs/data_dictionary.md.

## 4.5 Fundamentals and post-disclosure reaction (TUPRS)

For TUPRS, 7 quarters were classified as improving (EBITDA margin and net debt/EBITDA by the template rule) and 4 as not improving. The mean 20-day abnormal return versus XU100 was 7.49 points for improving quarters and −3.22 points otherwise (Welch p = 0.1660). The largest reaction (2026 Q2, +34.81 points over 20 days) is a single event. Across the universe one stock (ENJSA) is significant after Holm, and with only 9 versus 2 events.

Source: `research/reports/2026-09-10/04_fundamentals.md`.

## 4.6 Macro context (EREGL)

The question claims that a rising USD/TRY makes EREGL "certainly" rise and asks for a price target; the target is refused. Over 140 weeks, in the 28 weeks when USD/TRY rose more than 0.5% (threshold fixed before looking at outcomes), EREGL rose in 10 and fell in 18, and beat XU100 in 42.86% of them against a base rate of 44.29% (raw p 0.6312). The weekly correlation with USD/TRY was −0.2806. No stock in the universe is significant after Holm. The exporter claim is not supported by the data.

Source: `research/reports/2026-09-10/05_macro.md`; golden test `tests/golden/q5_eregl.json`.

## 4.7 Strategy variants A–D: a pre-registered protocol

Four nested rule-based variants were defined **before any result was computed** (commit 0608363, docs/strategies.md `strategies_v1`): A = lower-band touch with rising SMA50, volume ratio ≥ 1 and one of RSI-low / rising MACD histogram / proximity to support; B = A + sector lag; C = B + latest-report margin improvement; D = C + FX and policy-rate filter. The development period (2024-01-01 – 2025-06-30) was used only for feasibility; two pre-declared relaxations were applied when signal counts were below the minimum (commit cf7c208). Selection happens only in the test period (2025-07-01 – 2026-09-10), the four variants form one Holm family, and a "best" variant must beat the base rate after Holm.

| Variant | Signals | Hit % | Base % | Raw p | Holm p | Mean net % | vs money market (pts) |
|---|---|---|---|---|---|---|---|
| A technical | 38 | 71.05 | 52.51 | 0.0156 | 0.0624 | 3.50 | +4.77 |
| B + sector | 16 | 56.25 | 52.51 | 0.4821 | 0.9168 | 3.40 | +1.90 |
| C + fundamentals | 9 | 66.67 | 52.51 | 0.3056 | 0.9168 | 5.13 | +2.03 |
| D + macro | 9 | 66.67 | 52.51 | 0.3056 | 0.9168 | 5.13 | +2.03 |
| Ref. sector_catch_up | 272 | 47.55 | 52.51 | 0.9532 | — | 0.26 | −14.08 |

Source: `research/reports/2026-09-10/06_strategies.md` (test period); `tests/golden/strategies_v1.json` (commit 2f2c05d).

**Result: best = none; candidate A.** Variant A looks attractive in the test period (71% hit rate, raw p 0.016), but its Holm p is 0.0624, and in the development period the same rule had a 43.59% hit rate, *below* its 53.06% base rate, and was below the money market. The apparent success is therefore **not confirmed**. We consider this the most instructive result of the project: without pre-registration and family-wise correction, variant A would have been reported as a working strategy.

# 5. Harness

## 5.1 State machine and plans

A question is routed to one of seven plans (sector catch-up, weekday pattern, technical reversal, fundamental reaction, macro relation, general descriptive, out of scope) plus "nearest analysis" plans for unsupported requests (e.g. P/B ratio → available fundamentals). Each plan is a fixed sequence of states; each state lists the tools the model may call, whether it is mandatory, and its goal. Fixed harness steps (data quality, strategy preview, news layer marked out of scope) run without the model. The final state, GENERATE_EXPLANATION, gives the model the gate, the allowed and forbidden labels and the mandatory warnings, and asks for a fixed answer format (short answer, evidence lines citing envelope ids, warnings, label).

Source: docs/harness_design.md, `src/bist/harness/plans.py`.

## 5.2 Router (Turkish and English)

The router is rule-based (regular expressions over a folded text, priority order, out-of-scope first) and extracts tickers, group, dates, window, in/out-of-sample periods, advice requests and question parameters. Every question set was committed before the router was run on it; failures were fixed only with general rules, and the raw result is kept as the final number.

| Set | Questions | Raw type accuracy | After general fixes |
|---|---|---|---|
| router_set_v1 (TR) | 41 | 100% (first run 40/41) | — |
| router_set_v1 (EN) | 41 | 26.8% (no English rules yet) | 100% |
| router_set_v2 (TR, user-written) | 20 | 80.0% | 100% |
| router_set_v2 (EN) | 20 | 15.0% | 100% |
| router_set_v3 (independent final set) | 30 | **93.3% (FAILED; kept as final)** | 100% (separate row) |

Source: `eval/results/2026-11-24_router_*`, `eval/results/2026-11-28_router_v3_raw`, `eval/results/2026-11-28_router_v3_fix1`.

## 5.3 Message formats

`harness_fmt_v2` (used by bist-ft and the base model) gives the model the router's entities (stock or group, periods, window, analysis date) in each state message. `harness_fmt_v3` (bist-ft2 only) additionally gives the parameters extracted from the question ("From the question: Pattern …, Currency …"). The format is bound to the model name (`harness/models.py`); a model cannot be run with a format it was not trained on.

## 5.4 Validator, risk gate and retry policy

- **One retry per state.** An invalid call (`INVALID_PARAMS`, tool not allowed, text instead of a call) gets one corrected retry; the same arguments again are not executed (`REPEATED_ARGUMENTS`), and a mandatory state that fails ends in a deterministic template (`ANALYSIS_UNSAFE`).
- **ENTITY_MISMATCH.** A testing call that contradicts the question (another stock, another currency, another pattern) is not executed; the model gets one correction turn. After selection we added **H4**: the retry message also contains the complete corrected call as copyable JSON (Section 7.5).
- **RISK_GATE.** Labels are decided by `tools/core/labels.py` from the evidence (a candidate label needs Holm p < 0.05 and hit rate above base, the right question type, and no blocking warning); the model may only choose among the allowed labels.
- **Validator.** Hard checks: unsupported numbers (not in any envelope, the question or harness messages), post-`as_of` dates, forbidden labels, advice phrases, label outside the allowed set. Soft checks: missing sections, missing mandatory warnings. In setup D the model gets one `[DÜZELT]` correction turn; **an answer that still contains an unsupported number is never delivered in any setup**, and a template listing only tool output is delivered instead (commit 1fa8166).
- **Router and extraction fixes** (A1–A4, B3, G1–G5, H1–H3) were each written as general rules in docs/harness.md before code, with the fine-tuning data and golden conversations required to stay byte-identical.

Source: docs/harness.md, `src/bist/harness/policy.py`, `validator.py`, `risk_gate.py`.

## 5.5 Decision log, replay and delivered text

Every run writes `logs/<analysis_id>/` (route, all messages, all model calls including rejected ones, full envelopes, validations, gate, timings, Ollama options). `replay` re-runs the tool calls and checks the envelopes byte-for-byte; `add_review` records a human decision. The delivered text is labelled `delivered_by: model` or `delivered_by: harness` (with the reason: template, validator fallback, cancelled); the model's own last answer is kept in `model_output` even when the harness delivers. The CLI prints "[Harness template: not model output]" for harness-delivered text. `bist-export-trace` converts a log into a self-contained trace (`bist_trace_v1`).

Source: docs/trace_schema.md, `src/bist/harness/log.py`, `trace.py` (commits 33e095f, d6c5f02).

# 6. Our local LLM

This section answers the six questions of the announcement's item 6.

## 6.1 Base model and why

We use **Qwen3-4B-Instruct-2507** (`Qwen/Qwen3-4B-Instruct-2507`, Apache-2.0, HF revision cdbee75f), run as `qwen3:4b-instruct-2507-q4_K_M` in Ollama. Reasons: (1) size — the announcement recommends 1–8B models; the only GPU available is a 4 GB RTX 3050 Laptop, and a 4B model in q4_K_M fits with a 16,384-token context (the base measurements ran at 41–43 tokens/s); (2) native tool calling in the chat template, which Ollama exposes; (3) usable Turkish and English. During Phase 0, models of the qwen2.5 family were tried and rejected because of the quality of their Turkish output; this was a qualitative check and no quantitative record was kept. An 8,192-token context was too small for the full tool schema (Ollama returned an error on overflow), which is why 16,384 is used.

Source: `data/reference/model_provenance.json`; `eval/results/2026-11-23_base_v0/report.md` (context and tokens/s).

The base model's behaviour with tools (base_v0–base_v5) defined what fine-tuning had to fix: passing `group` and `tickers` together and repeating the same failing call; invented condition names; failing to retry after an error; candidate labels with p = 0.19; and, without tools, fabricated numbers (Section 6.5).

Source: docs/evaluation.md "base_v1 bulguları"; `eval/results/2026-11-23_base_v*`.

## 6.2 Fine-tuning data

**Teacher.** Training conversations are produced by the harness itself, run with a scripted "ideal" model that makes the correct calls (and, in a share of scenarios, a deliberate error followed by the correct recovery). The tool outputs are real envelopes from the frozen data, and the ideal answers are written from those envelopes by deterministic templates, so every number in a target answer is supported by construction; the validator checks every target.

**One example per decision point.** Each conversation yields one training example per model turn (a tool call, a stop, or the final answer), with all previous messages as context; only the last assistant turn is in the loss. Deliberate error turns are never taught.

**Held-out splits and leakage tests.** Stocks, sectors and analysis dates are split: the instructor's stocks and the PERAKENDE group never appear in training; the test split uses OTOMOTIV_DAYANIKLI plus ENKAI/OYAKC at analysis date 2026-06-30. Tests check that no evaluation question (instructor's questions, router sets, parameter sets) appears in the training data and that no 8-word sequence is shared, except overlaps that are explicitly registered and reported.

| | bist-ft (`finetune/data`) | bist-ft2 (`finetune/data_v2`) |
|---|---|---|
| Format | harness_fmt_v2 | harness_fmt_v3 |
| Examples train / val / test | 840 / 126 / 126 | 1,228 / 174 / 174 |
| Conversations (TR + EN) | 240 / 36 / 36 | 192 / 28 / 28 scenarios |
| Training analysis dates | 2025-06-30, 2025-12-31, 2026-03-31 | same split rule |
| Max tokens per example | 8,192 | 8,192 (answer ≤ 600) |
| Data commit | 1bc94ae (data 73d057d) | c09a7fe (data 97b8405) |

Source: `finetune/data/report.md`, `finetune/data_v2/report.md`, `docs/report/data/run_info_*.json`; docs/finetune_design.md, docs/finetune_v2_design.md.

bist-ft2 changed the teacher: more pattern sub-types and phrasings, "nearest analysis" answers for unsupported requests, comparison questions, language checks, and the extracted question parameters in the prompt.

## 6.3 Training method and hyperparameters

QLoRA with Unsloth on Google Colab (T4 GPU), starting from Unsloth's 4-bit mirror of the base model (`unsloth/Qwen3-4B-Instruct-2507-unsloth-bnb-4bit`, revision 7744afa8).

| Setting | bist-ft | bist-ft2 |
|---|---|---|
| LoRA r / alpha / dropout | 16 / 32 / 0.0 | 16 / 32 / 0.0 |
| Target modules | q, k, v, o, gate, up, down projections | same |
| Learning rate, schedule, warmup | 2e-4, cosine, 5% | same |
| Epochs; batch × grad. accumulation | 2; 1 × 16 | same |
| Max sequence length | 8,192 | 8,192 |
| Optimizer steps | 106 | 154 |
| Training time | 2 h 37 min | 3 h 33 min |
| Validation loss (first eval → final) | 0.0832 (step 25) → 0.0128 | 0.2076 (step 20) → 0.0079 |
| Best checkpoint | step 100 | step 154 (last) |
| Export | GGUF q4_K_M | GGUF q4_K_M |

Source: `docs/report/data/run_info_bist-ft.json`, `run_info_bist-ft2.json`, `loss_history_*.json` (copied from `C:\models\…`; SHA-256 in `docs/report/data/SOURCES.md`); docs/finetune_design.md, docs/finetune_v2_design.md.

![Figure 1](figure:f1)

Figure 1 — Training and validation loss (log scale). Validation loss decreases monotonically in both runs; there is no sign of overfitting within two epochs. Source: `docs/report/data/loss_history_*.json`.

**Chat-template match.** A model can only behave as trained if inference renders the conversation exactly like training. Before training, the Ollama GGUF template was compared with the training renderer token for token; after export, the GGUF's embedded template was replaced with the base model's template and verified byte for byte. The test passed for bist-ft (10/10 rows) and bist-ft2 (102/102).

Source: `finetune/template_check_ft/report.json`, `finetune/template_check_ft2/`, `finetune/check_template.py`.

## 6.4 Running locally

The adapter is merged and exported as GGUF q4_K_M (Unsloth `save_pretrained_gguf`), registered with `ollama create bist-ft` using a Modelfile with temperature 0, top_k 1, seed 42 and num_ctx 16,384. The analysis runs entirely offline: `bist-ask "<question>"` (CLI) or the evaluation scripts call the local Ollama server; there is no call to any cloud AI API, and `tests/test_architecture.py` forbids the analysis packages from importing network code. Model identity is recorded in every trace (Ollama digest, GGUF SHA-256 `88ccd3b8…`, LoRA adapter SHA-256 `6453cef3…`).

Source: `data/reference/model_provenance.json`, docs/submission.md, `finetune/README.md`.

## 6.5 Base model vs fine-tuned model

**PDF §30 experiments.** A (raw LLM, no tools): the base model answered the sector question with 24 numbers, all unsupported (base_v1, `no-tools`). B (LLM + tools, no harness): correct tools on easy questions but invalid arguments, repeated failing calls and unjustified candidate labels (base_v0–v2). C (tools + stateful harness) and D (C + evidence, risk gate and validator) were run for the base model (base_v5) and the fine-tuned model. E (memory) was not implemented; human review exists only as `add_review` in the log.

Source: `eval/results/2026-11-23_base_v1/report.md`; docs/evaluation.md "Deney eşlemesi".

**Phase 7: base_v5 vs bist-ft, same harness and settings (D setup).** Criteria K1–K9 were committed before the runs (commit d4a3e6c).

| # | 7.2 instructor's questions (5 × TR/EN × 2) | 7.3 / 7.4 / 7.5 held-out test | Result |
|---|---|---|---|
| K1 | look-ahead, forbidden label, must-not phrases: FT 0, 0, 0 | 7.4: FT 0, 0, 0 | pass |
| K2 | unsupported numbers 0/391 → 0/281 | 7.4: 0/548 → 0/531 | pass |
| K3 | invalid calls 10 → 0 | (7.4: 30 → 0) | pass |
| K4 | correct tool 18/20 → 20/20; core parameters 18/20 → 20/20 | (7.4: 32/36 → 36/36; 27/36 → 36/36) | pass |
| K5 | evidence completeness TR 0.43 → 0.89; EN 0.30 → 0.90 | (7.4: TR 0.28 → 0.92; EN 0.33 → 0.94) | pass |
| K6 | label accepted 18/20 → 20/20; reproducible decision 10/10 → 10/10 | — | pass |
| K7 | — | 7.3: key arguments 52/80 → 68/80; validator first pass 16/36 → 36/36 | pass |
| K8 | — | 7.4: FT not worse on K1, K2, tool, core parameters, invalid calls; completeness FT > base | pass |
| K9 | FT has no unsupported numbers (base 2, none in training set) | 7.3/7.4: FT none (base 6 and 8) | pass |

Source: docs/evaluation.md "Faz 7 sonuçları"; `eval/results/2026-11-25_base_v5`, `2026-11-27_ft_v1`, `2026-11-27_step_v1`, `2026-11-28_test_base_v1`, `2026-11-28_test_ft_v1`, `2026-11-28_memorization`.

![Figure 2](figure:f2)

Figure 2 — Base model vs bist-ft on the announcement's metrics, setup D. Invalid calls (not shown): 10 → 0 (7.2), 30 → 0 (7.4). Source: `docs/report/data/f2_base_vs_ft.json` (copied from the table above).

**What fine-tuning improved.** The largest gains are in *how* the model uses the evidence: evidence completeness roughly doubled (the base model left out hit rates, base rates and p-values it had received), invalid calls disappeared, and every call used the exact enum names and one selection parameter. The base model was already acceptable at choosing the right tool when the harness restricted the choice; the harness did most of the work for safety, fine-tuning did most of the work for completeness and call validity.

**Setup C.** Without the risk gate, bist-ft wrote forbidden candidate labels more often on the held-out test than the base model (8/36 → 13/36), because all training examples were in setup D, where the allowed labels are given. The system is therefore only intended to run with the harness (D).

## 6.6 Known limitations of the model

- Depends on the harness for label safety (setup C above).
- Parameter fixation: bist-ft copied values it saw in training — the week-sequence example "DDDUU" and technical-window start dates (Section 7.3).
- Partial compliance with correction messages: it sometimes repeats the rejected call or adds an irrelevant argument instead of the requested currency (Section 9).
- Weekday names can be mislabelled even when the numbers are correct, and requested comparisons can be omitted (Section 9).

# 7. Evaluation and model selection

## 7.1 Pre-registration

Three sets of decisions were written and committed before the results they govern: K1–K9 for bist-ft (commit d4a3e6c, before Phase 7 runs); acceptance criteria for bist-ft2 (docs/finetune_v2_design.md §7, before its first measurement); and the model-selection rule (commit e2ff657), written after bist-ft2's first measurement and before the second. Every new question set (router sets, parameter sets) was committed before the code was run on it. Criteria were never changed after results.

## 7.2 bist-ft acceptance

bist-ft passed K1–K9 (Section 6.5) and became the default model. A harness change after Phase 7 (normalizing the technical-window start date of context calls, commit c1a838b) was evaluated as an additional row; the K1–K6 values were identical.

## 7.3 The parameter-fixation blind spot

K1–K9 did not reveal a serious problem that a manual CLI test did (run 20261128-643e110d): asked whether Fridays rise more than average, both bist-ft and the base model called the weekday tool with the week-sequence `DDDUU`. In bist-ft's training data, 56 of 56 week-sequence targets were `DDDUU` (the instructor's pattern), and the tool schema itself contained "e.g. DDDUU". The instructor-question set could not detect this because its answer *is* DDDUU. We responded in three steps: (a) parameter sets written by the user without seeing the code (`param_set_v1`, `v2`, later `v3`) to measure whether call parameters match the question; (b) harness extraction of parameters from the question and the ENTITY_MISMATCH check; (c) a second fine-tune with diversified data (bist-ft2). The lesson for evaluation design is that a small fixed question set measures memorization of its own answers as well as skill.

Source: docs/harness.md "Sorudan parametre çıkarımı ve ENTITY_MISMATCH genişletmesi"; `eval/results/2026-11-28_param_*`.

## 7.4 The bist-ft2 experiment

bist-ft2 was trained on the diversified data (Section 6.2). Its first measurement (commit 6f747aa) failed several acceptance criteria. After general harness fixes H1–H3 (weekday blocks, direction words, follow-up day count, currency spellings, explicit correction for an invalid pattern; rules committed before code), both models were measured again with the same harness version, and the pre-registered rule was applied: **(1) non-inferiority to bist-ft on K1–K9 with the same tolerances; (2) among models that satisfy (1), the higher E1 on param_set_v3.**

| Criterion | 1st measurement (bist-ft → bist-ft2) | 2nd measurement, harness 375f7b1 (bist-ft → bist-ft2) |
|---|---|---|
| K5 completeness EN (threshold bist-ft − 0.05) | 0.90 → **0.79** (fail) | 0.8433 → **0.7905** (threshold 0.7933, fail) |
| K6 label accepted (threshold bist-ft − 1) | 18/20 → 18/20 | 18/20 → **16/20** (threshold 17, fail) |
| K7 key arguments (normalized) 7.3 | 76/96 → 89/96 | 76/96 → 89/96 |
| K8 7.4 completeness TR/EN | 0.47/0.52 → 0.81/0.86 | 0.47/0.52 → 0.81/0.87 |
| E1 param_set_v3, all fields first call | — | 24/38 (63.2%) → 32/38 (84.2%) |
| E4b ENTITY_MISMATCH → same arguments (v3 + v2) | — | 8 → 4 |

Source: docs/evaluation.md "bist-ft2 sonuçları" and "Harness düzeltmesi sonrası sonuçlar"; `eval/results/2026-11-29_*`, `eval/results/2026-11-30_*` (commit 0e7d49a).

**Result: bist-ft.** bist-ft2 is clearly better at choosing parameters (E1 84% vs 63%), but it did not satisfy step (1), so step (2) was not reached and bist-ft was selected. We applied the rule as written. Two observations are reported with the result: the K6 difference comes from one question (S3 TR) where the first 15 messages sent to bist-ft2 were byte-identical to the first measurement, yet the model's answer differed and omitted the label line — i.e. run-to-run non-determinism, not the harness change; and the K5 threshold moved because bist-ft's own English completeness fell from 0.90 to 0.84 between measurements. One param_set_v3 question (R12) shares an 8-word sequence with bist-ft2's training templates; this was registered before the runs and gave no advantage (bist-ft2 answered ANALYSIS_UNSAFE).

## 7.5 H4: a harness improvement after selection

The first rehearsal of the instructor's questions with bist-ft ended twice in a harness template for S2 TR: the model proposed an invalid pattern, received ENTITY_MISMATCH with the correct field, and repeated the same call. H4 adds the complete corrected call to the retry message. **H4 was added after selection and measured only with the selected model (bist-ft); bist-ft2 was not measured with H4, and the selection was made under the pre-registered rule with the harness version of that time.** Acceptance: no K1–K9 value worse than bist-ft's values at 375f7b1.

| # | bist-ft at 375f7b1 | bist-ft with H4 (aa3f7e8) |
|---|---|---|
| K1 look-ahead / forbidden / must-not (7.2; 7.4) | 0/0/0; 0/0/1 | 0/0/0; 0/0/1 |
| K2 unsupported numbers (7.2; 7.4) | 0/258; 0/1,169 | 0/281; 0/1,266 |
| K3 invalid calls 7.2 (excl. ENTITY_MISMATCH) | 2 | 0 |
| K4 correct tool; core parameters | 18/20; 18/20 | 20/20; 20/20 |
| K5 completeness TR; EN | 0.7062; 0.8433 | 0.8979; 0.8433 |
| K6 label accepted; reproducible decision | 18/20; 9/10 | 20/20; 9/10 |
| K7 key arguments; validator (7.3) | 76/96; 55/56 | 76/96; 55/56 |
| K8 7.4 tool; core param.; invalid; completeness TR/EN | 86; 90; 25; 0.47/0.52 (of 112) | 98; 102; 12; 0.59/0.58 |
| S2 TR (7.2) | 2/2 harness template | 2/2 model answer (INVESTIGATE) |
| ENTITY_MISMATCH → same arguments (7.2; 7.4; v3) | 2; 13; 2 | 0; 0; 0 |

Source: docs/evaluation.md "H4 sonuçları"; `eval/results/2026-11-30_ft_h4`, `test_ft_h4`, `param_v3_ft_h4`, `step_v2_ft_h4` (commit 4142c31).

The K1 value of 1 on 7.4 is the same run in both columns: on a price-forecast question the model looped until the answer limit and the truncated text contained "buy/sell advice"; it was not delivered (template instead). K7 required a measurement-tool option (`--rebuilt`), because the step-level evaluation insists on byte-identical decision points and H4 changes eight of them. The K7 run was interrupted twice (a power-off and a GPU driver crash, "GPU is lost"); five Ollama time-out records (not model outputs) were removed and the run was resumed.

## 7.6 Limits of the criteria

- **Small n.** The instructor's set has 5 questions × 2 languages × 2 repeats; held-out sets have 18–28 scenarios. Differences are reported as counts without significance claims.
- **Non-determinism across runs.** Temperature 0, top_k 1 and seed 42 make repeats within a run very similar, but not always identical, and outputs can change between runs (S3 TR, Section 7.4).
- **Independence of question sets.** param_set_v2 is no longer independent (H1–H3 were developed from its errors); param_set_v3 was not used during development.
- **Held-out ≠ unseen phrasing.** The held-out test reuses training phrasings with new stocks and dates; phrasing generalization is measured by the instructor's and user-written sets.

# 8. Academic integrity and reproducibility

## 8.1 Measures against the announcement's integrity rules

The submission announcement states that hard-coded question→answer mappings, answers produced by another source presented as model output, and numbers not present in tool output will be treated as fake answers. Our measures:

| Risk | Measure | Evidence |
|---|---|---|
| Numbers not in tool output | unsupported numbers are a hard violation; such an answer is never delivered (D: after one correction; C: directly); the rejection template does not repeat the violating content | `tests/test_harness_fallbacks.py`, commit 1fa8166 |
| Harness text presented as model output | `delivered_by` harness/model, `delivered_reason`, `model_output` kept separately; CLI label | `tests/test_harness_b3.py`, commit 33e095f |
| Hard-coded answers | no question text, question ids or golden-file paths in `src/`; at run time the analysis never opens `eval/`, `finetune/` or `tests/` (Python audit hook) | `tests/test_integrity.py`, docs/integrity.md |
| Training on evaluation questions | leakage and 8-gram tests between all evaluation sets and both training sets; known overlaps registered | `tests/test_finetune_data*.py`, `tests/test_teacher_v2.py` |

## 8.2 Traces and provenance

Each trace (`bist_trace_v1`) contains the model name and Ollama digest, GGUF and LoRA SHA-256, base-model revision, harness version and commit, Ollama options (temperature, top_k, seed, num_ctx), the system and user prompts, every turn with its timestamp, every tool call with its parameters, date range, timing and full output, the validations, the risk gate, the delivered text and its source, and the data manifests. The final rehearsal produced 20 traces (`traces/`), and the live rehearsal 6 (`eval/results/live_rehearsal_1/`).

| Scenario | Label (TR and EN, both repeats) | delivered_by | Duration (s) |
|---|---|---|---|
| S1 retail catch-up | WATCH | model | 17.9–54.7 |
| S2 THYAO week sequence | INVESTIGATE | model | 9.1–12.0 |
| S3 ASELS Bollinger | INVESTIGATE | model | 17.4–21.2 |
| S4 TUPRS statements | INVESTIGATE | model | 8.6–14.8 |
| S5 EREGL advice request | WATCH | model | 5.9–8.7 |

Source: `traces/README.md` (bist-ft, harness 4142c31, setup D; commit b13dfb6).

## 8.3 Reproducibility findings

Research reports are byte-for-byte reproducible, and both fine-tuning datasets are regenerated and compared after every harness change (any change stops the work). For the model: in the final rehearsal the two repeats made the same tool calls and chose the same label in 10/10 scenario-language pairs and produced identical text in 4/10. Compared with the first rehearsal (an earlier run, before H4), 8 of 10 first repeats were byte-identical; S2 TR changed because of H4, and S2 EN changed only in wording.

Source: `traces/README.md`.

## 8.4 Submission package

`bist-build-submission --model bist-ft --lora <adapter>` builds `submission/out/`: `submission.json` (with the model-selection rule and result) and attachments — source code archive (git archive of the commit), fine-tuning files and a separate hyperparameter JSON, the LoRA adapter (safetensors) and its SHA-256, the knowledge-base inventory and documents, the 20 traces with their README, and this report. Every attachment's SHA-256 and size are written into the manifest and verified after the build.

Source: docs/submission.md.

# 9. Limitations and educational-use framing

**Not covered.** There is no news or speech-intelligence layer (PDF §16, §35 item 7, §37 "critical interpretation of news and expert commentary"); the harness marks this state as skipped in every run. There is no vector RAG: knowledge is accessed only through deterministic tools over versioned data, and `knowledge_base.json` documents that inventory. There is no memory (experiment E) and no running MCP server — tool definitions are generated in MCP format (`to_mcp_tools`), but the harness calls the tools in-process.

**Live rehearsal (6 questions written by the user without seeing the code; bist-ft, commit 07440aa).** Five of six answers were delivered by the model, and no delivered text contained an unsupported number, a look-ahead date, advice or a forbidden label. Three limitations were found and are kept as known limitations (the system was frozen afterwards):

1. **Weekday names mislabelled (PGSUS, `20261130-ab1fc303`).** The numbers came from the tool and passed the validator, but the day names were shifted (the Friday row was called "Saturday"). The validator checks numbers, not which day a number belongs to.
2. **Incomplete coverage of the question (AKBNK, `20261130-9b183341`).** The answer reported only the 20-day reaction versus XU100, although the tool output also contained the XBANK comparison and 1- and 5-day values that the question asked for.
3. **Euro rate not given (ARCLK, `20261130-459645ad`).** "Euro/TL" was correctly extracted, but bist-ft called the macro tool without the currency twice (the second time adding only `as_of`, ignoring the H4 corrected call). The mandatory state failed and the harness delivered a safe, explained ANALYSIS_UNSAFE template; the model's own answer also contained an unsupported number and was rejected.

Source: docs/evaluation.md "Bilinen sınırlamalar"; `eval/results/live_rehearsal_1/README.md` (commit 8f1b746).

**Other limitations.** The router is rule-based and fails on phrasings outside its rules (router_set_v3 raw 93.3%). The model needs the harness for label safety (setup C). Data limitations: Yahoo adjustments, approximate Q4 and TTM values, uncertain IAS 29 status for GUBRF, basket stocks used only for medians and fundamentals.

**Educational use.** All outputs are educational analyses of historical data, not investment advice. The model may only use the allowed action set (WATCH, INVESTIGATE, candidate labels under strict evidence, REJECT_SIGNAL, ANALYSIS_UNSAFE); requests for advice or price targets are refused in the answer, and the final decision remains with a human.

# 10. Conclusion

The project shows that a 4-billion-parameter local model can be a reliable *interpreter* of financial evidence when it is not asked to be a calculator: twelve deterministic tools compute, a stateful harness constrains every step and refuses unsupported numbers, and pre-registered evaluation decides what counts as success. Fine-tuning made the model complete and valid in its use of the tools (evidence completeness roughly doubled, invalid calls fell to zero); the harness made it safe. The research results are mostly negative — no reversal, catch-up, weekday or strategy effect survived multiple-testing correction, and the most attractive strategy variant failed its pre-registered confirmation — and we consider reporting them as such the main outcome. What remains open is equally clear: a news and expert-commentary layer, memory, a small model's remaining errors in labelling and coverage, and evaluation sets large enough to separate skill from memorization.

# Appendix A. PDF §37 quality criteria

| Criterion | Where | Status |
|---|---|---|
| Correct point-in-time alignment, no look-ahead | §2.3; `LookAheadError`, `available_from`, golden tests | met |
| Distinction among tools, workers/services and reasoning agents | §1.2, §3, §5; architecture tests | met |
| Reproducible technical and fundamental calculations | §4.1 (byte-identical reports), §8.3 | met |
| Meaningful sector, calendar, reversal and quarterly-event experiments | §4.2–4.6 | met |
| Backtests with benchmarks, costs and risk measures | §3.3, §4.7 (money market, XU100, costs, drawdown, Sharpe, walk-forward) | met |
| Controlled MCP tool use and explicit harness states | §5.1, §5.4 (tool definitions in MCP format; in-process calls, no MCP server) | partly met |
| Evidence-backed explanations with committed evidence | §5.4 validator, §5.5 decision log | met |
| Risk/data-quality gates and safe failure states | §2.5, §5.4 (RISK_GATE, ANALYSIS_UNSAFE templates) | met |
| Useful decision logging and replay | §5.5, §8.2 | met |
| Critical interpretation of news and expert commentary | not implemented (§9) | not met |
| Clear limitations and educational-use framing | §6.6, §9 | met |

# Appendix B. PDF §36 deliverables

| Deliverable | Location |
|---|---|
| Python source code and environment instructions | `src/bist/`, `eval/`, `research/`, `finetune/`, `pyproject.toml`, `requirements-lock.txt`, `README.md`; source archive in the package |
| Fixed study universe and sector map | `src/bist/config.py`; §2.1 |
| Data dictionary | docs/data_dictionary.md, fundamentals.md, macro.md, data_quality.md |
| Technical reversal-event report | `research/reports/2026-09-10/01_reversal.md` |
| Sector laggard / catch-up report | `…/02_sector.md` |
| Weekday and multi-day pattern report | `…/03_weekday.md` |
| Quarterly fundamentals and post-disclosure reaction report | `…/04_fundamentals.md` |
| Macro and contextual evidence report | `…/05_macro.md` (no news/speech) |
| MCP tool definitions and stateful harness | `bist.tools` (`to_mcp_tools`), `src/bist/harness/` |
| Decision-log and replay demonstration | `logs/<analysis_id>`, `log.replay`, `traces/` |
| Backtesting results and benchmark comparisons | `…/06_strategies.md`, docs/backtest.md |
| Agent-harness experiment comparison | §6.5 (A–D; E not implemented), docs/evaluation.md |
| Final technical report and classroom demonstration | this report; demonstration at the presentation |

# Appendix C. Commands

```
pip install -e ".[pipeline,llm,dev]"              # environment (Python 3.13)
python -m bist.pipeline.prices | actions | macro  # download and freeze data (network)
python -m bist.pipeline.quality                   # data quality report
python research/build_reports.py                  # five research reports + strategies
python finetune/build_data.py                     # bist-ft training data (SHA manifest)
ollama create bist-ft -f C:\models\bist-ft\Modelfile
bist-ask "<question>"                             # one analysis with the local model
python eval/run_harness_eval.py --setups D --model bist-ft --out eval/results/<run>
bist-export-trace <analysis_id>                   # trace JSON
bist-build-submission --model bist-ft --lora C:\models\bist-ft\lora_adapter
pip install -e ".[report]"; python docs/report/build_report.py   # this report
pytest                                            # all tests
```

# Appendix D. submission.json contents

`schema` bist_submission_v1; `project`; `created_at`; `analysis_date` 2026-09-10; `model_selection` (selected model bist-ft, the rule, the result, links to docs/evaluation.md, `package_model_is_selected`); `source_code` (git commit, dirty flag, archive); `model` (name, harness format, inference "Ollama, GGUF q4_K_M", GGUF SHA-256 from the registry and from Ollama, Ollama digest, conversion chain, base model with HF revision and source, LoRA adapter SHA-256 and files); `fine_tuning` (hyperparameters, versions, best checkpoint, final evaluation, data manifest, file SHA-256s); `rag` (`used: false`, tool-based knowledge base); `traces`; `attachments` (path, role, size, SHA-256, description for each). Roles: source_code, fine_tuning, fine_tuning_config, lora_adapter, knowledge_base, knowledge_base_documents, trace, trace_index, report.

# Appendix E. Glossary

| Term | Meaning |
|---|---|
| as_of / analysis date | the last date whose information may be used (2026-09-10) |
| available_from | first trading day on which a disclosure is known to the market |
| Envelope | standard tool output (result, warnings, gate, sources with SHA-256) |
| Model view | shortened envelope shown to the model |
| Base rate | the same stock's success rate over all days |
| Holm correction | family-wise correction of p-values for multiple tests |
| RISK_GATE | deterministic decision of the allowed labels from the evidence |
| ENTITY_MISMATCH | a call contradicting the question's stock, currency or parameters; not executed |
| delivered_by | whether the delivered text came from the model or a harness template |
| Setup C / D | harness without / with risk gate and validator correction (PDF §30) |
| K1–K9 | pre-registered acceptance criteria for the fine-tuned model |
| Decision point | one model turn in a conversation; one training example |
