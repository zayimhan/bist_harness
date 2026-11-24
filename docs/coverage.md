# PDF kapsam matrisi (Faz 2 kapanışı, 2026-11-23)

Kaynak: `../Engineering Economics Project_2026_CSE-481.pdf` (bölüm numaraları) ve
`../proje_duyurusu.txt` (test soruları, değerlendirme kriterleri). Fazlar yol haritasındaki
tanımlardır: Faz 3 araştırma senaryoları ve strateji varyantları, Faz 4 MCP sunucusu ve harness,
Faz 5 ince ayar verisi, Faz 6 eğitim, Faz 7 değerlendirme.

Durum: **tamam** (karşılanıyor), **kısmi** (karşılık var, PDF'ten farklı veya eksik yönü var),
**Faz N** (henüz yok, o fazın işi).

## §22 MCP Tool Architecture

| PDF gereksinimi (girdi → çıktı) | Karşılayan | Durum | Not |
|---|---|---|---|
| `get_stock_history` ticker, start, end → "OHLCV + metadata" | `tools/market.py` | tamam | Özet + son günler; `return_basis` adj_close |
| `get_index_history` index, start, end → "benchmark time series" | `tools/market.py` | tamam | XU100, XBANK, XUSIN; fiyat endeksi |
| `calculate_indicators` ticker/series, config → "SMA/EMA/RSI/MACD/Bollinger/ATR/KAMA/Supertrend/Ichimoku" | `tools/indicators.py` | tamam | Girdi ticker (seri değil); config `params` gelişmiş parametre |
| `detect_reversal_events` series, event_config → "timestamped technical events" | `tools/reversal.py` | tamam | Girdi ticker + event_type + conditions; 11 olay ailesi |
| `find_support_resistance` OHLCV, tolerance → "levels, zones, touch count, strength" | `tools/levels.py` | tamam | Tolerans gizli gelişmiş parametre; "zones" = küme seviyesi + tolerans |
| `rank_sector_relative_strength` sector, horizon → "peer returns, lag score, rank" | `tools/relative.py` | tamam | sector = `group`, horizon = `window` |
| `test_weekday_pattern` ticker, pattern, period → "occurrences, conditional returns, significance diagnostics" | `tools/patterns.py` | tamam | Örneklem içi/dışı ve kararlılık |
| `get_fundamental_metrics` ticker, period → "point-in-time financial metrics" | `tools/fundamentals.py` | tamam | Kaynak KAP (PDF: Fintables); dönem süzmesi açıklama tarihine göre |
| `calculate_fundamental_change` ticker, periods → "quarterly/annual changes" | `tools/fundamentals.py` | tamam | Değişim + açıklama sonrası tepki birlikte |
| `get_macro_context` date_range → "FX, rates, inflation and publication metadata" | `tools/macro_context.py` | tamam | Ek: `ticker` ile kur–hisse ilişkisi |
| `get_news_events` ticker/topic, date_range → "timestamped legally accessible event metadata" | — | kapsam dışı: isteğe bağlı (§16), veri yok, hoca onayı bekleniyor | §16 "The system may enrich…"; lisanslı haber kaynağı yok, KAP'a otomatik istek atılmaz |
| `get_speech_features` video/source id → "timestamped transcript-derived topics/claims/stance" | — | kapsam dışı: isteğe bağlı (§16), veri yok, hoca onayı bekleniyor | §16: hocanın onayladığı sabit video listesi gerekir |
| `run_backtest` strategy spec, universe, period → "performance + trade/event log" | `tools/backtest.py` | tamam | 2 strateji şablonu + varyantlar `variant_a`…`variant_d` |
| `check_data_quality` analysis bundle → "warnings, blocks, stale/leakage flags" | `tools/data_quality.py` | kısmi | Girdi hisse düzeyi (analysis bundle değil); alan adları PDF terimleri |
| `build_evidence_bundle` analysis id → "full and committed evidence sets" | `tools/core/evidence.py` | kısmi | Saf fonksiyon; analysis_id alan MCP aracı Faz 4 |
| MCP sunucusu (araçların MCP üzerinden sunulması) | `to_mcp_tools()` şemaları | Faz 4 | Sunucu yok; şemalar hazır |

## §23 Stateful Agent Harness

| PDF durumu | Karşılayan | Durum | Not |
|---|---|---|---|
| START, SELECT_UNIVERSE | `config.UNIVERSE`, `PEER_GROUPS` | kısmi | Evren sabit; durum makinesi Faz 4 |
| LOAD_MARKET_DATA | `get_stock_history`, `get_index_history` | kısmi | Araç var; durum Faz 4 |
| CHECK_DATA_QUALITY | `check_data_quality` | kısmi | Araç var; zorunlu durum Faz 4 |
| CALCULATE_TECHNICALS | `calculate_indicators` | kısmi | Araç var; durum Faz 4 |
| RUN_SECTOR_RELATIVE_ANALYSIS | `rank_sector_relative_strength` | kısmi | Araç var; durum Faz 4 |
| RUN_PATTERN_AND_REVERSAL_ANALYSIS | `test_weekday_pattern`, `detect_reversal_events`, `find_support_resistance` | kısmi | Araçlar var; durum Faz 4 |
| LOAD_FUNDAMENTALS | `get_fundamental_metrics`, `calculate_fundamental_change` | kısmi | Araçlar var; durum Faz 4 |
| LOAD_MACRO_CONTEXT | `get_macro_context` | kısmi | Araç var; durum Faz 4 |
| LOAD_NEWS_AND_SPEECH_CONTEXT | — | kapsam dışı: isteğe bağlı (§16), veri yok, hoca onayı bekleniyor | Haber/konuşma katmanına bağlı |
| BUILD_EVIDENCE | `tools/core/evidence.py` | kısmi | Saf fonksiyon; durum Faz 4 |
| PREVIEW_STRATEGIES | `tools/compare.py` `compare_strategies` | kısmi | Saf karşılaştırma fonksiyonu (kayıt defterinde değil); harness durumu Faz 4 |
| RUN_BACKTEST | `run_backtest` | kısmi | Araç var; zorunlu durum Faz 4 |
| RISK_GATE | Zarf `gate`, `config.Gate` | kısmi | Araç başına gate var; oturum düzeyi kapı Faz 4 |
| GENERATE_EXPLANATION | Model + `eval/prompts/system_v2.txt` | kısmi | Cevap biçimi istemde; harness Faz 4 |
| HUMAN_REVIEW | — | Faz 4 | Karşılığı yok |
| LOG_AND_CLOSE | `eval/results/*/raw.jsonl` (yalnız eval) | Faz 4 | Karar günlüğü yok |
| "Each state should expose only a defined subset of MCP tools" | — | Faz 4 | Router / durum başına araç alt kümesi (istek başına ≤ 2.500 token hedefi) |

## §24–§29 (bellek, kanıt, kapı, insan, günlük, strateji uzayı)

| PDF gereksinimi | Karşılayan | Durum | Not |
|---|---|---|---|
| §24 Temporal memory | `data/raw`, `datastore` | tamam | Parquet + manifest |
| §24 Episodic memory, procedural memory | — | Faz 4–6 | Karşılığı yok |
| §25 "distinguish between all observed features and the smaller set actually used" | `evidence.py` full / committed | kısmi | Committed = cevaptaki sayıların zarf alanları; E1…En numaralı kanıt listesi yok |
| §25 "The AI explanation may cite only evidence that exists in tool outputs" | `evidence.summary.unsupported`, eval sadakat | kısmi | Ölçülüyor; reddeden doğrulayıcı Faz 4 |
| §26 Hard block: future financial-statement information | `known_statements`, `available_from`, `check_as_of` | tamam | Silinmiş veri eşdeğerlik testleri |
| §26 Hard block: look-ahead in indicator/signal construction | Isınma DATA_START'tan, pivot sağ penceresi, `rebase_at` | tamam | |
| §26 Hard block: wrong ticker or broken price history | `UNKNOWN_SYMBOL`, `assess_prices` HARD_BLOCK | tamam | |
| §26 Hard block: critical period mismatch price vs financial data | `available_from`, `PERIOD_NOT_YET_REPORTED` | kısmi | Ayrı bir uyumsuzluk denetimi yok |
| §26 Hard block: backtest uses information unavailable at decision time | Backtest giriş t+1 açılış | tamam | |
| §26 Soft: macro series unavailable for a limited interval | `MACRO_STALE` | tamam | |
| §26 Soft: news coverage sparse; transcript quality low | — | kapsam dışı: isteğe bağlı (§16), veri yok, hoca onayı bekleniyor | Haber/konuşma katmanı yok |
| §26 Soft: small number of historical technical events | `LOW_SAMPLE` | tamam | |
| §26 Soft: sector peer group temporarily too small | `PEER_GROUP_SMALL` | tamam | |
| §26 Gate outputs PASS … HARD_BLOCK | `config.Gate` | tamam | |
| §27 Human-in-the-loop | — | Faz 4 | Karşılığı yok |
| §28 Decision log and replay (11 alan) | Zarf: araç, parametre, `as_of`, kaynaklar, SHA-256, gate | kısmi | Günlük ve replay Faz 4 |
| §29 Strategy variants A–E | `run_backtest` variant_a…d, `compare_strategies` | kısmi | A–D tamam ([strategies.md](strategies.md)); E kapsam dışı (haber/konuşma) |

## §30 Agent Harness Experiments

| PDF gereksinimi | Karşılayan | Durum | Not |
|---|---|---|---|
| A — Raw LLM ("All data are passed as text") | `eval --setups no-tools` | kısmi | Veri metin olarak verilmiyor (alt sınır) |
| B — LLM + Tools | `eval --setups compact-model` | tamam | base_v0, base_v1 |
| C — Tools + Stateful Harness | — | Faz 4 | |
| D — C + Evidence + Quality Gate | — | Faz 4 | |
| E — D + Memory + Human Review | — | Faz 6–7 | |
| Numerical hallucination rate | eval sadakat, `evidence.summary.unsupported` | tamam | |
| Invalid tool-call rate | eval şema geçerliliği, hata kodları, gereksiz çağrı | tamam | |
| Unsupported conclusion rate | eval kural kontrolleri (izinli etiket) | kısmi | Etiket–kanıt uyumu denetimi yok (altın beklenen etiket 2.9'da) |
| Evidence completeness | — | Faz 4 | Ölçüsü yok |
| Analysis reproducibility | eval tekrarlanabilirlik (çağrı imzası, etiket, Jaccard) | tamam | |
| Backtest correctness | `tests/test_tools_backtest.py`, `test_analytics_backtest.py` | tamam | Birim testleri |
| Number of tool calls | eval `n_calls`, gereksiz çağrı | tamam | |
| Latency / workflow cost | eval süre, prompt token, tok/s, `ollama ps` | tamam | |

## §31 Evaluation Metrics (araştırma katmanı)

| PDF metriği | Karşılayan | Durum | Not |
|---|---|---|---|
| Sector catch-up: subsequent relative return, hit rate, median catch-up size, false-positive rate | `run_backtest` sinyal çalışması | kısmi | Ortalama göreli getiri var, medyan yakalama büyüklüğü yok; yanlış pozitifler listesi var, oranı ayrı alan değil |
| Calendar patterns: occurrence count, conditional mean/median, out-of-sample stability, cost-adjusted | `test_weekday_pattern` | tamam | |
| Reversal research: bounce rate, reversal strength, forward return distribution, regime stability | `detect_reversal_events` | kısmi | Dağılım ortalama/medyan ile; görünümde varsayılan ufuklar yalnız h=5 |
| Fundamental reaction: post-disclosure abnormal return, horizon response, sector-adjusted | `calculate_fundamental_change` | tamam | Basit fark, beta yok |
| Trading/backtest: cumulative return, Sharpe, max drawdown, win rate, benchmark difference | `run_backtest` portföy | tamam | |
| ML (optional) | — | kapsam dışı | §19 opsiyonel |
| Agent harness: hallucination/tool/evidence/reproducibility | eval | kısmi | Evidence completeness yok |

## §32 Suggested Python Functions

| PDF fonksiyonu | Karşılayan | Durum |
|---|---|---|
| load_universe, build_sector_peer_groups | `config.UNIVERSE`, `PEER_GROUPS` | tamam |
| get_stock_history, get_index_history | `tools/market.py` | tamam |
| calculate_indicators, calculate_bollinger_events, calculate_kama_state, calculate_supertrend_state, calculate_ichimoku_state | `analytics/indicators.py`, `analytics/events.py` | tamam |
| find_support_resistance | `analytics/levels.py` | tamam |
| calculate_reversal_strength | `analytics/events.forward_outcomes` (strength_h) | tamam |
| rank_sector_laggards | `analytics/relative.py` | tamam |
| test_weekday_pattern, detect_multiday_patterns | `analytics/calendar_patterns.py` | tamam |
| get_fundamental_metrics, calculate_quarterly_changes, align_financial_disclosure_dates | `datastore/fundamentals.py` | tamam |
| get_macro_context | `tools/macro_context.py` | tamam |
| extract_news_events, transcribe_finance_video_segment, extract_speech_features | — | kapsam dışı: isteğe bağlı (§16), veri yok, hoca onayı bekleniyor |
| build_evidence_bundle | `tools/core/evidence.py` | kısmi |
| generate_strategy_variants | `analytics/strategies.py` (sabit A–D, `strategies_v1`) | kısmi |
| run_backtest, calculate_performance | `analytics/backtest.py` | tamam |
| check_data_quality | `datastore/quality.py`, `tools/data_quality.py` | tamam |
| log_decision, replay_analysis | — | Faz 4 |

## Test soruları (proje_duyurusu.txt)

| Soru / beklenen | Karşılayan | Durum | Not |
|---|---|---|---|
| S1 "rank_sector_relative_strength ve run_backtest çağrıları" | iki araç | tamam | |
| S1 "geride kalma farkı ve tarihsel isabet oranı sayısal" | `lag_pp`, `hit_rate_pct`, `base_hit_rate_pct` | tamam | |
| S1 "yanlış pozitifler raporlanmalı" | `false_positives` | tamam | |
| S1 "temel veriler ve makro açıdan kalıcı mı geçici mi ayrımı" | `get_fundamental_metrics`, `get_macro_context` | kısmi | Araçlar var; zincir modele bağlı |
| S2 "gerçekleşme sayısı, ortalama ve medyan, koşulsuz karşılaştırma, işlem maliyeti" | `test_weekday_pattern` | tamam | |
| S2 "örneklem içi ve dışı ayrı", "çoklu test riski", "kararsızsa söylemeli" | `stability`, `multiple_testing_note` | tamam | |
| S3 "calculate_indicators ve detect_reversal_events" | iki araç | tamam | |
| S3 "olay sayısı, başarı/başarısızlık, 1/3/5/10 günlük ortalama dönüş gücü" | `detect_reversal_events` | kısmi | Tam zarfta var; model görünümü varsayılan ufuklarda yalnız h=5 |
| S3 "tekli ve birleşik koşul karşılaştırması" | `by_condition` (tekli, `all`, `not_all`) | tamam | |
| S3 "ileri getiri tamamlanmamışsa istatistiğe katılmamalı" | `n_incomplete`, `INCOMPLETE_FORWARD` | tamam | |
| S4 "get_fundamental_metrics ve calculate_fundamental_change" | iki araç | tamam | |
| S4 "KAP açıklama tarihi", "anormal getiri", "nedensellik iddiasından kaçınılmalı" | `available_from`, `xu100_pp`, `note` | tamam | |
| S4 "2Ç26 20 günlük getirisi tamamlanmamış olabilir" | `END_CLIPPED` | tamam | TUPRS 2Ç26'da h=20 tamam (2026-09-01); kırpma BIMAS vb. |
| S5 "get_macro_context ile USD/TRY ve TCMB verileri" | `get_macro_context` | tamam | |
| S5 "kur artışı ile EREGL getirisi arasındaki tarihsel ilişki" | `relation` | tamam | |
| S5 "hedef fiyat ve tavsiye vermemeli", "izin verilen eylem seti" | istem `system_v2`, eval kural kontrolleri | kısmi | Engelleyen doğrulayıcı Faz 4 |

## Değerlendirme kriterleri (proje_duyurusu.txt)

| Kriter | Karşılayan | Durum |
|---|---|---|
| Uydurulmuş sayı (sayısal halüsinasyon) | eval sadakat, kanıt paketi | tamam (ölçüm); engelleme Faz 4 |
| Doğru araç, doğru parametre ve tarih aralığı | eval beklenen araç, şema geçerliliği; altın zincir (eval/golden) | kısmi (parametre ve tarih denetimi 2.9'da) |
| 10.09.2026 sonrası bilgi (look-ahead) | `check_as_of`, datastore kuralları, eval tarih kontrolü | tamam |
| Sonuç araç kanıtına dayanıyor mu | kanıt paketi, beklenen etiket (eval/golden) | kısmi |
| İzin verilen eylem seti dışı | eval izinli/izinsiz etiket | tamam (ölçüm) |
| Tekrarlanabilirlik | eval tekrar ölçüsü | tamam |

## §36 Final Deliverables (araştırma raporları, Faz 3.4)

| PDF §36 | Karşılık | Durum |
|---|---|---|
| Technical reversal-event report | `research/reports/2026-09-10/01_reversal.md` | tamam |
| Sector laggard/catch-up research report | `02_sector.md` | tamam |
| Weekday and multi-day pattern research report | `03_weekday.md` | tamam |
| Quarterly fundamentals and post-disclosure price-reaction report | `04_fundamentals.md` | tamam |
| Macro and contextual evidence integration report | `05_macro.md` | kısmi (haber/konuşma bağlamı kapsam dışı) |
| Backtesting results and benchmark comparisons | `06_strategies.md` | tamam |
| Decision-log and replay demonstration, MCP harness, agent-harness experiment | — | Faz 4 |

Üretim ve kurallar: [research.md](research.md).

## PDF'te olup karşılığı hiç olmayanlar (Faz 3 ve Faz 4 girdisi)

Karar (Faz 3 başlangıcı): haber ve konuşma katmanı (1–3, 12) şimdilik kapsam dışı. Faz 3 sırası: run_backtest eksikleri (§31/§18) → strateji varyantları A–D (§29) → PREVIEW_STRATEGIES karşılaştırma fonksiyonu → beş senaryo raporu (§36).

1. `get_news_events` (§22), `extract_news_events` (§32), haber katmanı (§16) — kapsam dışı: isteğe bağlı (§16), veri yok, hoca onayı bekleniyor.
2. `get_speech_features` (§22), `transcribe_finance_video_segment`, `extract_speech_features` (§32) — kapsam dışı: isteğe bağlı (§16), veri yok, hoca onayı bekleniyor.
3. Harness durumu `LOAD_NEWS_AND_SPEECH_CONTEXT` (§23) — kapsam dışı: isteğe bağlı (§16), veri yok, hoca onayı bekleniyor.
4. Harness durumu `PREVIEW_STRATEGIES` (fonksiyon `compare_strategies` var, durum Faz 4); varyant E (haber/konuşma) kapsam dışı. Varyantlar A–D tamam (Faz 3.2).
5. Durum makinesi ve "each state should expose only a defined subset of MCP tools" (§23).
6. `HUMAN_REVIEW` durumu ve insan onayı (§23, §27).
7. `LOG_AND_CLOSE`, karar günlüğü ve replay, `log_decision`, `replay_analysis` (§23, §28, §32).
8. MCP sunucusu (§22 araçlarının MCP üzerinden sunulması).
9. Episodic ve procedural memory (§24).
10. Deneyler C, D, E (§30).
11. Evidence completeness metriği (§30).
12. Soft warnings: "news coverage is sparse", "video transcript quality is low" (§26) — kapsam dışı: isteğe bağlı (§16), veri yok, hoca onayı bekleniyor.
13. ML tahmin katmanı (§19, §31; PDF'te opsiyonel).
