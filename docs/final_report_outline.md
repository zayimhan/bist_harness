# Final raporu iskeleti (İngilizce rapor; 2026-11-30, onaylandı; tam taslak docs/report/final_report.md)

Rapor İngilizce yazılır; bu iskelet Türkçe çalışma belgesidir. Kaynak `docs/report/final_report.md`,
çıktılar `report/final_report.html` ve `report/final_report.pdf`; teslim paketine eklenir.
Önceki iskelet (2026-11-28, Faz 8 hazırlığı) bu sürümle değiştirildi; git geçmişinde durur.

**Kural:** rapordaki her sayı bir kaynak dosyadan kopyalanır (yeniden hesaplanmaz); her tablonun
altında `Source: <dosya yolu> (<commit>)`. Kaynağı olmayan sayı yazılmaz. Başarısızlıklar ve
sapmalar gizlenmez; ön kayıt (ölçütler sonuçlardan önce commit'lendi) raporun güçlü yanı olarak
anlatılır.

**Kaynaklar:** proje PDF'i `../Engineering Economics Project_2026_CSE-481.pdf` §30 (deneyler A–E),
§34 (yöntem), §35 (beklenen çıktılar), §36 (teslimler), §37 (kalite ölçütleri), §38 (ilkeler);
`../proje_duyurusu.txt` (LLM duyurusu: ilke, 6 madde, örnek sorular); sunum/teslim duyurusu
(docs/integrity.md, docs/submission.md'de özetlenen gereksinimler); `docs/*.md`;
`research/reports/2026-09-10/`; `eval/results/`; `traces/`; `submission/out/submission.json`.

Kısaltma: `R:x` = `eval/results/x/report.md`; `RR:x` = `research/reports/2026-09-10/x`.

## Üretim yolu (PDF)

Bu bilgisayarda pandoc, LaTeX, wkhtmltopdf yok; Chrome ve Edge var. Yol:
`docs/report/final_report.md` → (markdown-it-py, ortamda kurulu) → `report/final_report.html`
(gömülü CSS, tablolar, şekiller) → başsız Edge/Chrome `--print-to-pdf` → `report/final_report.pdf`.

- Tek komut: `python docs/report/build_report.py` (şekiller + HTML + PDF). Tarayıcı yolu otomatik
  bulunur (Edge, sonra Chrome) ya da `--browser` ile verilir.
- İsteğe bağlı ekstra `[report]` (pyproject): `markdown-it-py`, `matplotlib` (yalnız şekiller için;
  çekirdek ve harness bunlara bağımlı değil). Kodda değişiklik yok: yalnız rapor kaynağı, üretim
  betiği, pyproject ekstrası, şekil verisi.
- Şekil verisi repo dışında (`C:\models\bist-ft\loss_history.json`, `C:\models\bist_ft2\...`);
  tekrar üretilebilirlik için `docs/report/data/` altına kopyalanır (SHA-256'larıyla, data commit'i).
- Teslim paketi: `submission/spec.json` → rapor (`report/final_report.pdf`, `.html`, kaynak `.md`)
  ek olarak; paket yeniden üretilip doğrulanır (bu da spec değişikliği, kod değil).

## Şekiller (en fazla 3; yalnız değer katanlar)

| # | Şekil | Veri | Neden |
|---|---|---|---|
| F1 | Eğitim ve doğrulama kayıp eğrileri (bist-ft, bist-ft2) | `docs/report/data/loss_history_{bist-ft,bist-ft2}.json` (model klasörlerinden kopya) | duyuru §6 "eğitim yöntemi"; aşırı öğrenme yok, en iyi checkpoint |
| F2 | Base ve bist-ft: duyuru §5 metrikleri (7.2 hocanın soruları + 7.4 ayrılmış test, D) | `R:2026-11-25_base_v5`, `R:2026-11-27_ft_v1`, `R:2026-11-28_test_base_v1`, `R:2026-11-28_test_ft_v1` | "fine-tuning neyi iyileştirdi" tek bakışta |
| F3 | (isteğe bağlı) Harness durum akışı | docs/harness_design.md şeması | metin + tablo yeterliyse çizilmez |

Mimari şeması (pipeline → datastore → tools → harness → yerel model) metin içi basit tablo/ASCII
olarak verilir; ek grafik gerekmez.

## Bölümler

Tahmini uzunluklar A4 sayfa; toplam ~26–32 sayfa (ekler ~6–8).

### 0. Abstract (~0,3 s)
Tek paragraf: 30 BIST 100 hissesi + 4 sepet hissesi, analiz tarihi 2026-09-10; araç tabanlı,
yerel, ince ayarlı Qwen3-4B (bist-ft); 5 araştırma senaryosu; ön kayıtlı değerlendirme ve seçim;
ana sonuçlar (K1–K9, prova 20/20 model cevabı, teslim edilen metinde desteksiz sayı 0) ve sınırlar.
- Kaynak: docs/evaluation.md "Faz 7 sonuçları", "H4 sonuçları"; `traces/README.md`.

### 1. Introduction (~1,5 s)
- Problem: güvenilir finansal analizde LLM'in rolü (PDF §38 "Key Final Principle").
- Duyurunun ilkesi ("LLM interprets, Python tools calculate, the harness controls, backtests verify,
  the model runs locally") → mimari eşleme tablosu: interprets = bist-ft (harness_fmt_v2);
  calculate = `bist.tools` 12 araç + `bist.analytics`; controls = `bist.harness` (planlar, router,
  policy, RISK_GATE, validator); verify = `run_backtest`, walk-forward, `research/06`;
  locally = Ollama GGUF, ağ kodu import edilemez (`tests/test_architecture.py`).
- Katkılar (madde): PIT veri katmanı; 12 araç ve zarf; 5 senaryo raporu + ön kayıtlı strateji
  varyantları; durumlu harness; QLoRA ince ayar ve ön kayıtlı model seçimi; dürüstlük önlemleri ve
  iz kayıtları.
- Kaynak: `../proje_duyurusu.txt`, docs/architecture.md, CLAUDE.md'deki ilke (rapora alıntı değil,
  duyurudan).

### 2. Data (~3 s)
- 2.1 Universe and sector map: 30 hisse, 10 peer grubu, 4 sepet hissesi (PEER_ONLY: GARAN, ISCTR,
  YKBNK, SAHOL), benchmark kuralı (BANKA → XBANK, diğerleri XU100), grubu olmayan 8 hisse.
  Tablo T2.1 (grup → üyeler → benchmark). Kaynak: `src/bist/config.py`, docs/data_dictionary.md.
- 2.2 Sources: Yahoo fiyat, KAP mali tablolar (elle; Fintables/İş Yatırım neden kullanılmadı ve
  PDF §35 "Fintables" sapması açıkça), EVDS3 kur/TÜFE, FRED Fed, TCMB PPK kararları
  (`policy_rate_decisions.csv`). Tablo T2.2 (veri seti × kaynak × dönem × manifest SHA).
  Kaynak: `data/raw/*/manifest.json`, `submission/out/attachments/knowledge_base.json`.
- 2.3 Point-in-time and look-ahead protection: `available_from` (10:00 kuralı), `check_as_of` /
  `LookAheadError`, `known_statements`, END_CLIPPED örneği (`tests/golden/q4_tuprs.json`),
  `unreported_periods`. Kaynak: docs/fundamentals.md, docs/architecture.md.
- 2.4 Corrections: 2024-04-09 yer tutucular, CCOLA %1000 bedelsiz (`corporate_actions.csv`),
  analiz sonrası temettü için adj_close rebase, XU100 25 Aralık, TRALT kod değişimi, SASA hacmi,
  UMS 29 hisse bazında (`ias29.csv`, GUBRF belirsiz). Kaynak: docs/data_dictionary.md.
- 2.5 Quality gates and manual checks: `check_data_quality`, PASS_WITH_WARNINGS (HARD_BLOCK yok),
  sepet hisseleri PDF elle doğrulama 24/24 (624574d), TÜFE resmî değerlerle. Kaynak:
  docs/data_quality.md, docs/fundamentals.md.

### 3. Tools (~2,5 s)
- 3.1 Twelve tools: tablo T3.1 (araç → soru → ana çıktı → belge). Kaynak: docs/tools.md,
  `bist.tools` kayıt defteri, docs/coverage.md §32 eşlemesi.
- 3.2 Envelope and model view: zarf alanları, yuvarlama, deterministik JSON, hata kodları; model
  görünümü ≤ 1.200 token, şemalar (compact) ve ölçülen token sayısı. Kaynak: docs/tools.md,
  `tests/test_tools_view.py` (bütçeler), CLAUDE.md'deki ölçümler yerine belge/test değerleri.
- 3.3 Statistics: taban oran (tüm günler), binom p, Holm (aile tanımları), Welch, Kruskal,
  walk-forward (sondan 126 gün), maliyet %0,2 + kayma, para piyasası benchmark'ı. Kaynak:
  docs/events.md, docs/backtest.md, docs/patterns.md, docs/fundamental_change.md, docs/macro.md.
- 3.4 Warning codes: tablo (LOW_SAMPLE, BELOW_MONEY_MARKET, CORRELATION_NOT_CAUSATION,
  RETURN_BASIS_MISMATCH, END_CLIPPED, COST_ERASES_EDGE …) → PDF §38 ayrımlarıyla eşleme.
  Kaynak: docs/tools.md, docs/labels.md.

### 4. Research results (PDF §36) (~4 s)
- 4.1 Reproducible reports: tek komut, bayt bayt determinizm, kanıt denetimi, 243 zarf.
  Kaynak: docs/research.md, `RR:manifest.json`, `RR:00_index.md` (254fb78 ve sonraki yeniden üretim).
- 4.2–4.6 Beş senaryo (her biri ~0,5 s: soru, yöntem, ana tablo, etiket): reversal (`RR:01`),
  sector catch-up (`RR:02`), weekday/multi-day (`RR:03`, TRALT perşembe notu), fundamentals and
  post-disclosure reaction (`RR:04`), macro context (`RR:05`). Tablo T4.1 = `RR:00_index.md`
  etiket indeksi.
- 4.7 Strategy variants A–D: ön kayıt (0608363 tanımlar, sonuçsuz), fizibilite ve iki gevşetme
  (cf7c208), dev/test ayrımı, tek Holm ailesi, sonuç "best = none, candidate A; apparent success
  not confirmed" (A test %71,05 / taban %52,51, Holm 0,0624; dev'de tabanın altında). Tablo T4.2.
  Kaynak: docs/strategies.md, `RR:06_strategies.md`, `tests/golden/strategies_v1.json` (2f2c05d).

### 5. Harness (~3 s)
- 5.1 State machine and plans: planlar, durum araç alt kümeleri, zorunlu/isteğe bağlı durumlar,
  PREVIEW_STRATEGIES, GENERATE_EXPLANATION. Kaynak: docs/harness_design.md, `plans.py`.
- 5.2 Router (TR/EN): kural tabanlı, öncelik, kapsam dışı, router setleri ve sonuçları (v1 41/41,
  v2 ham 16/20 → 20/20, v3 ham 28/30 KALDI final + fix1 30/30). Tablo T5.1. Kaynak:
  `R:2026-11-24_router_*`, `R:2026-11-28_router_v3_*`.
- 5.3 Message formats: fmt_v2 (bist-ft) ve fmt_v3 (bist-ft2, "From the question" satırı);
  model → biçim eşlemesi (`harness/models.py`).
- 5.4 Validator, RISK_GATE and retry policy: sert/yumuşak denetimler, tek [DÜZELT], desteksiz sayı
  sert (1fa8166), tek tekrar hakkı, REPEATED_ARGUMENTS, ENTITY_MISMATCH (54216c7), H1–H3
  (375f7b1), H4 (aa3f7e8), A1–A4, B3 en yakın analiz. Kaynak: docs/harness.md.
- 5.5 Decision log, replay and delivered_by: `logs/<analysis_id>`, replay, insan incelemesi,
  `delivered_by` harness|model (33e095f), iz kaydı (bist_trace_v1, d6c5f02). Kaynak:
  docs/trace_schema.md, `traces/README.md`.

### 6. Our local LLM (duyuru §6; ~4 s)
- 6.1 Base model and why: Qwen3-4B-Instruct-2507 q4_K_M, 4 GB RTX 3050 Laptop; Faz 0 ölçümleri
  (hız, GPU taşması, 16384 bağlam), qwen2.5 Türkçe kalitesi nedeniyle elendi; base_v0–v5 bulguları
  (group+tickers, enum adları, hata sonrası tekrar etmeme). Kaynak: docs/evaluation.md ("base_v*"),
  `R:2026-11-23_base_v0` … `R:2026-11-25_base_v5`, `data/reference/model_provenance.json`.
- 6.2 Fine-tuning data: öğretmen (harness'in kendisiyle üretilen konuşmalar), karar noktası başına
  örnek, yalnız son assistant turu kayıpta, ayrılmış hisse/tarih/sektör, sızıntı ve 8-gram
  örtüşme testleri; sayılar bist-ft (840/126/126) ve bist-ft2 (1228/174/174). Tablo T6.1.
  Kaynak: docs/finetune_design.md, docs/finetune_v2_design.md, `finetune/data/report.md`,
  `finetune/data_v2/report.md`, manifestler (73d057d, 97b8405).
- 6.3 Training method and hyperparameters: QLoRA (Unsloth, 4-bit taban kontrol noktası revizyonu),
  r, alpha, lr, epoch, batch, max_seq, süre, en iyi checkpoint; şekil F1; şablon eşleşme testi
  (bist-ft 10/10, bist-ft2 102/102). Tablo T6.2. Kaynak: `docs/report/data/run_info_*.json`
  (model klasörlerinden kopya), `submission/out/attachments/fine_tuning_config_bist-ft.json`,
  `finetune/template_check_ft*/report.json`.
- 6.4 Running locally: GGUF q4_K_M dönüşüm zinciri, Modelfile (temperature 0, top_k 1, seed 42,
  num_ctx 16384), `ollama create`, `bist-ask`, internetsiz çalışma, model köken tablosu (GGUF,
  LoRA SHA-256). Kaynak: docs/submission.md, `model_provenance.json`, `finetune/README.md`.
- 6.5 Base vs fine-tuned: PDF §30 deneyleri: A (araçsız, base_v1 no-tools: uydurma sayılar), B
  (araçlı serbest, base_v0–v2), C/D (base_v5 ve bist-ft); Faz 7 K1–K9 tablosu (base → FT);
  ayrılmış test 7.3/7.4; şekil F2. Tablo T6.3, T6.4. Kaynak: docs/evaluation.md "Faz 7 sonuçları",
  `R:2026-11-27_ft_v1`, `R:2026-11-27_step_v1`, `R:2026-11-28_test_*_v1`, `R:2026-11-28_memorization`.
- 6.6 Known limitations (model düzeyi): C kurulumunda RISK_GATE'e bağımlılık (yasak etiket),
  parametre sabitlenmesi (DDDUU, başlangıç tarihi ezberi), ENTITY_MISMATCH düzeltmesine kısmi uyum
  (fx), gün adı karışması; ayrıntı §9.

### 7. Evaluation and model selection (~3,5 s)
- 7.1 Pre-registered criteria: K1–K9 (d4a3e6c) sonuçlardan önce; E1–E4b (bist-ft2, sonuçlardan
  önce); seçim kuralı (e2ff657) ilk sonuçtan sonra, ikinciden önce.
- 7.2 bist-ft acceptance (Faz 7): K1–K9 geçti; normalizasyon sonrası ek satırlar.
- 7.3 The parameter-fixation blind spot: DDDUU kopyalama (FT verisinde 56/56 hedef, şemadaki
  örnek), CLI denemesinde bulundu (20261128-643e110d), ölçütler yakalamamıştı; param_set_v1/v2 ve
  router_set_v3 ile ölçüldü; harness (b) ve veri çeşitlendirme (c) kararları. Kaynak:
  docs/harness.md "Sorudan parametre çıkarımı", `R:2026-11-28_param_*`.
- 7.4 bist-ft2 experiment: tasarım, eğitim, ilk ölçüm başarısız (K5 EN, E1b, E4, E4b, look-ahead 1),
  H1–H3 sonrası ikinci ölçüm (K5 EN, K6 kaldı) → kurala göre bist-ft. Tablo T7.1 (iki ölçüm yan
  yana). Kaynak: docs/evaluation.md "bist-ft2 sonuçları", "Harness düzeltmesi sonrası sonuçlar".
- 7.5 H4 after selection: yalnız bist-ft ile gerilemezlik (K1–K9, K7 `--rebuilt`); S2 TR şablon →
  model cevabı; bist-ft2 H4 ile ölçülmedi. Tablo T7.2. Kaynak: docs/evaluation.md "H4 sonuçları".
- 7.6 Limits of the criteria: küçük n (7.2 = 5 soru × 2 dil × 2 tekrar), koşular arası
  determinizmsizlik (S3 TR gözlemi), param setlerinin bağımsızlığı (v2 artık bağımsız değil),
  R12 örtüşmesi, ölçüm aracı koruması (K7 donmuş veri eşleşmesi).

### 8. Academic integrity and reproducibility (~2 s)
- 8.1 Measures against the announcement's item 3 (sabit soru→cevap, başka kaynağın cevabı, araç
  dışı sayı): desteksiz sayı sert ve hiçbir kurulumda teslim edilmez; `delivered_by` + CLI etiketi;
  `tests/test_integrity.py` (src'de soru metni/kimliği/altın yolu yok; çalışma zamanında
  eval/finetune/tests okunmaz, audit hook). Kaynak: docs/integrity.md.
- 8.2 Traces and provenance: bist_trace_v1 alanları, model/GGUF/LoRA SHA-256, Ollama seçenekleri,
  zaman damgaları; prova 20 iz kaydı; canlı prova 6 kayıt. Kaynak: docs/trace_schema.md,
  `traces/README.md`, `eval/results/live_rehearsal_1/README.md`.
- 8.3 Reproducibility findings: research bayt bayt, FT verisi SHA yeniden üretimi, replay;
  tekrar içi ve koşular arası fark tabloları. Kaynak: `traces/README.md`, docs/evaluation.md.
- 8.4 Submission package: içerik ve SHA doğrulaması. Kaynak: `submission/out/submission.json`.

### 9. Limitations and educational-use framing (PDF §37) (~1,5 s)
- Haber/konuşma katmanı yok (PDF §16, §35 madde 7, §37 madde 10 karşılanmadı), vektör RAG yok
  (araç tabanlı bilgi tabanı), bellek (§30 E) ve MCP sunucusu yok (araç tanımları MCP biçiminde).
- Canlı prova sınırlamaları: PGSUS gün adları, AKBNK kapsam (XBANK, 1/5 gün), ARCLK euro → güvenli
  şablon. Kaynak: docs/evaluation.md "Bilinen sınırlamalar".
- Harness'e bağımlılık (C kurulumu), küçük model sınırları, router kural tabanlı.
- Eğitim amaçlı çerçeve: yatırım tavsiyesi değil, izinli eylem seti, PDF §38 ayrımları.

### 10. Conclusion (~0,5 s)
PDF §38 ilkesine dönüş; neler doğrulandı, neler doğrulanmadı.

### Appendix (~6–8 s)
- A. §37 quality criteria → where addressed (tablo: ölçüt → bölüm → kanıt dosyası → durum
  karşılandı/kısmi/karşılanmadı).
- B. §36 deliverables mapping (tablo; önceki iskeletin §1 tablosunun güncel hali: Kök README,
  MCP sunucusu, deney A/E durumları güncellenir).
- C. Commands (kurulum, veri, research, FT verisi, değerlendirme, bist-ask, iz kaydı, paket,
  rapor).
- D. submission.json contents (ek listesi, roller, boyutlar, SHA-256'nın ilk 16 hanesi).
- E. Glossary (PIT, as_of, envelope, Holm, base rate, RISK_GATE, ENTITY_MISMATCH, delivered_by …).

## Açık noktalar (onayla birlikte karar)

1. **Şekil sayısı:** F1 ve F2 yeterli mi (F3 çizilmez)? matplotlib kurulumu `[report]` ekstrasıyla
   (bu makinede yok; `pip install -e ".[report]"`).
2. **Kayıp verisini repoya kopyalama** (`docs/report/data/`): tekrar üretilebilirlik için öneriyorum.
3. **PDF §35 "Fintables" ve §35/§37 haber katmanı:** raporda açık sapma olarak yazılacak (öneri).
4. **Sunum/sınıf gösterimi:** bu rapordan ayrı; önceki iskeletteki demo akışı ayrıca güncellenebilir
   (istenirse).
5. **Yazar/grup bilgisi ve tarih:** kapakta ne yazılacak (ad, öğrenci no, grup)?
