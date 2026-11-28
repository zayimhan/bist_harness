# Final raporu ve sunum: taslak iskelet (Faz 8 hazırlığı, 2026-11-28)

Kaynaklar: proje PDF'i §34 (yöntem), §36 (teslimler), §37 (kalite ölçütleri), §38 (ilkeler);
`../proje_duyurusu.txt` §5 (canlı test metrikleri) ve §6 (raporda açıkça yazılacaklar). Bu belge
yalnız iskelettir: her bölümün **hangi kanıttan** (rapor, tablo, commit) besleneceğini yazar. Sayılar
raporda kanıt dosyasından kopyalanır, yeniden hesaplanmaz. Kod yok.

Kısaltmalar: `eval/results/…` = `eval/results/<koşu>/report.md`; `research/…` =
`research/reports/2026-09-10/…`; commit kısa hash'leri `git log`'tan.

## 1. §36 teslim eşlemesi

| §36 teslimi | Kanıt / yer | Durum |
|---|---|---|
| Python kaynak kodu / notebook ve ortam talimatları | `src/bist/`, `eval/`, `research/`, `finetune/colab_train.ipynb`, `pyproject.toml`, `requirements-lock.txt`, `finetune/README.md` | kısmi: kök `README.md` ortam ve uçtan uca çalıştırma talimatlarıyla güncellenmeli |
| Sabit BIST 100 çalışma evreni ve sektör haritası | `src/bist/config.py` (`UNIVERSE`, `PEER_GROUPS`, `PEER_ONLY`, `GROUP_BENCHMARKS`), docs/data_dictionary.md "Peer grupları" | hazır |
| Veri sözlüğü | docs/data_dictionary.md, docs/fundamentals.md, docs/macro.md, docs/data_quality.md | hazır (haber/konuşma yok: kapsam dışı) |
| Teknik dönüş olayı raporu | `research/01_reversal.md`, docs/events.md | hazır |
| Sektör geride kalma / catch-up raporu | `research/02_sector.md`, docs/relative.md | hazır |
| Haftanın günü ve çok günlü örüntü raporu | `research/03_weekday.md`, docs/patterns.md | hazır |
| Çeyreklik temel veri ve açıklama sonrası fiyat tepkisi raporu | `research/04_fundamentals.md`, docs/fundamental_change.md | hazır (sepet hisseleri sonrası yeniden üretimde sayılar aynı) |
| Makro ve bağlamsal kanıt entegrasyonu raporu | `research/05_macro.md`, docs/macro.md | kısmi: haber/konuşma bağlamı kapsam dışı (coverage.md "karşılığı olmayanlar" 1–3) |
| MCP araç tanımları ve durumlu harness | `bist.tools` kayıt defteri + `to_mcp_tools`, `src/bist/harness/` (plans, router, policy, engine, risk_gate, validator), docs/harness.md, docs/harness_design.md | kısmi: araç tanımları MCP biçiminde üretilir; çalışan bir MCP **sunucusu** yok (karar gerekli, §4) |
| Karar günlüğü ve replay gösterimi | `bist.harness.log` (`write`, `replay`, `evidence`, `add_review`), `logs/<analysis_id>`, `tests/test_harness_log.py` | hazır (sunumda canlı replay, §3) |
| Backtest sonuçları ve benchmark karşılaştırmaları | `research/06_strategies.md`, docs/strategies.md, docs/backtest.md, `tests/golden/strategies_v1.json` | hazır |
| Agent-harness deney karşılaştırması | `eval/results/…_base_v5` (C/D), `…_ft_v1`, docs/evaluation.md "Faz 7" | kısmi: §30 A ve E deneyleri yok (§4) |
| Final teknik rapor ve sınıf gösterimi | bu iskelet (§2, §3) | taslak |

## 2. Final teknik rapor iskeleti

Her bölümde: kısa metin, en fazla bir-iki tablo, kanıt dosyasına bağlantı. Duyuru §6'nın istediği
beş madde (temel model, FT verisi, eğitim, yerel çalışma, base–FT karşılaştırması, sınırlamalar)
ayrı başlıklardır (2.8–2.11).

### 2.1 Özet (1 sayfa)
- Ne: 30 BIST 100 hissesi için yerel çalışan, araç çağıran, yalnız kanıtla konuşan ince ayarlı
  asistan. İlke: "LLM yorumlar, araçlar hesaplar, harness kontrol eder, backtest doğrular, insan
  karar verir" (CLAUDE.md "Proje", PDF §38).
- Ana sonuçlar: Faz 7 K1–K9 geçti (docs/evaluation.md "Faz 7 sonuçları"); router_set_v3 final ham
  sonuç (`eval/results/2026-11-28_router_v3_raw`) ve uçtan uca base/FT tablosu
  (`…_open_base_v3`, `…_open_ft_v3`).

### 2.2 Problem, kapsam ve ilkeler
- Analiz tarihi 2026-09-10, veri dönemi, eğitim amaçlı çerçeve, izinli eylem seti
  (`config.Action`, docs/labels.md).
- Kapsam dışı: haber/konuşma katmanı, ML tahmini (docs/coverage.md "karşılığı olmayanlar").
- PDF §38 ayrımları (tahmin ≠ kârlı strateji, korelasyon ≠ nedensellik …) ve sistemde nerede
  uygulandıkları (uyarı kodları: CORRELATION_NOT_CAUSATION, LOW_SAMPLE, BELOW_MONEY_MARKET;
  doğrulayıcı kalıpları).

### 2.3 Veri ve point-in-time hizalama (PDF §34.1–3, §37 madde 1)
- Kaynaklar ve dondurma: `pipeline/` + manifestler (SHA-256), docs/data_dictionary.md.
- KAP mali tabloları elle indirildi; İş Yatırım neden kullanılmadı (docs/fundamentals.md "Kaynak").
  Sepet hisseleri eki (f513864, docs/fundamentals.md "Sepet hisseleri": 77 dosya, UMS 29 kanıtı,
  PDF ile 24/24 elle doğrulama).
- `available_from` kuralı, `check_as_of` / `LookAheadError`, `known_statements` (as_of sonrası
  satır işlenmez) — testler: `tests/test_datastore_*`, `tests/golden/q4_tuprs.json` (END_CLIPPED).
- Veri kalitesi: docs/data_quality.md, `python -m bist.pipeline.quality` (PASS_WITH_WARNINGS),
  bulgular (CCOLA bedelsiz, TRALT kod değişimi, SASA hacmi, XU100 25 Aralık).
- Tablo: veri seti × kaynak × dönem × PIT kuralı.

### 2.4 Araç katmanı (MCP araç tanımları)
- 12 araç, zarf biçimi, yuvarlama, deterministik `to_json`, `call_tool` hata kodları
  (docs/tools.md), model görünümü ≤ 1.200 token, şema bütçesi (`tests/test_tools_view.py`).
- Tablo: araç → sorduğu soru → temel çıktı → doküman (indicators, events, relative, backtest,
  patterns, fundamental_change, macro, levels, data_quality, evidence).
- PDF §32 fonksiyon adları eşlemesi: docs/coverage.md §32.

### 2.5 Araştırma raporları (PDF §36, §31)
- Beş senaryo + strateji raporu: `research/00_index.md` … `06_strategies.md`; üretim tek komut
  (`python research/build_reports.py`), bayt bayt determinizm, kanıt denetimi (docs/research.md).
- Her rapor için bir paragraf + indeks tablosundaki etiket (01 INVESTIGATE … 06 WATCH).
- PDF §31 metrikleri: isabet, medyan catch-up, yanlış pozitif oranı, örneklem dışı kararlılık,
  maliyet sonrası sonuç (docs/backtest.md, docs/patterns.md).

### 2.6 Strateji varyantları ve backtest (PDF §29, §34.7–8, §37 madde 5)
- Tanımlar sonuçlardan önce (0608363, docs/strategies.md `strategies_v1`), fizibilite ve gevşetme
  (cf7c208), test dönemi sonuçları ve Holm (2f2c05d, `tests/golden/strategies_v1.json`):
  best = yok, aday A.
- Zamanlama (t+1 açılış), maliyet + kayma, para piyasası benchmark'ı, walk-forward (0fa35bd).
- Tablo: varyant × sinyal × isabet × taban × p / Holm p × para piyasasına fark.

### 2.7 Durumlu harness (PDF §23–28, §37 madde 6–9)
- Durum planları ve araç alt kümeleri (`plans.py`), kural tabanlı router (`router.py`,
  router setleri v1/v2/split/instructor_en, G1–G5), tek tekrar politikası (`policy.py`),
  RISK_GATE ve etiketler, doğrulayıcı + tek [DÜZELT], güvenli başarısızlık (ANALYSIS_UNSAFE).
- Faz 7 sonrası harness kuralları: bağlam çağrısında teknik pencere normalizasyonu (c1a838b),
  sınama çağrısında ENTITY_MISMATCH (54216c7, 509fede), Ollama zaman aşımı (5e5a04f).
- Kanıt paketi ve evidence completeness (docs/evidence.md, `bist.harness.completeness`).
- Karar günlüğü, replay, insan kararı (`log.py`; §3 demosu).
- Şekil: durum makinesi akışı (docs/harness_design.md şemasından).

### 2.8 Temel model ve seçim gerekçesi (duyuru §6 madde 1)
- Qwen3-4B-Instruct-2507 (`qwen3:4b-instruct-2507-q4_K_M`), 4 GB RTX 3050'de 16384 bağlam
  %100 GPU; qwen2.5 ailesinin Türkçe kalitesi nedeniyle elenmesi (CLAUDE.md "Durum", Faz 0).
- Base ölçümleri: base_v0 → base_v5 (`eval/results/2026-11-2[3-5]_base_v*`), docs/evaluation.md
  bulguları (group+tickers, enum adları, tekrar etmeme).

### 2.9 İnce ayar verisi (duyuru §6 madde 2)
- Tasarım: docs/finetune_design.md (a hedef davranışlar, b ezberi önleme ve bölümler, c hacim ve
  tür kotası, d örnek kurgusu: karar noktası başına, yalnız son assistant turu, e doğruluk güvencesi).
- Sayılar: `finetune/data/report.md` + manifest (73d057d): eğitim 840 / doğrulama 126 / test 126
  örnek, 240/36/36 konuşma, 30 elenen (sızıntı 28), TR = EN, tür kotaları.
- Ayrılmış hisse/tarih/sektör: hocanın hisseleri ve PERAKENDE hiç görülmedi; test = OTOMOTIV +
  ENKAI/OYAKC, 2026-06-30 (`tests/test_finetune_split.py`).

### 2.10 Eğitim yöntemi ve yerel çalıştırma (duyuru §6 madde 3–4)
- QLoRA, Unsloth, Colab T4: r16, alpha32, lr 2e-4, 2 epoch, etkin batch 16, cosine, ısınma 6
  adım, max_seq 8192; 106 adım 2 sa 37 dk; doğrulama kaybı 0,0832 → 0,0128, en iyi
  checkpoint-100 (docs/finetune_design.md "Eğitim sonucu"; `C:\models\bist-ft\run_info.json`,
  `loss_history.json` repo dışı, rapora tablo olarak alınır).
- Şablon eşleşmesi: eğitim render'ı = Ollama çıkarım render'ı (ab0efba,
  `finetune/template_check_ft/report.json`, 10/10).
- Yerel çalıştırma: GGUF q4_K_M + Modelfile, `ollama create bist-ft`, internet gerektirmeyen
  çalışma (bulut API çağrısı yok; `tests/test_architecture.py` ağ kodunu harness'ten dışlar),
  varsayılan model bist-ft, temel model `--base` (5ed6846).

### 2.11 Değerlendirme: temel model ile ince ayarlı model (duyuru §5, §6 madde 5; PDF §30)
- Önceden kayıtlı kabul ölçütleri K1–K9 (d4a3e6c) ve sonuç tablosu (docs/evaluation.md "Faz 7
  sonuçları"): hocanın soruları (`…_ft_v1` vs `…_base_v5`), ayrılmış test adım düzeyi (`…_step_v1`)
  ve uçtan uca (`…_test_base_v1`, `…_test_ft_v1`), ezber (`…_memorization`).
- Ek satırlar (final tabloları değiştirmez): normalizasyon sonrası (`…_ft_v2_norm`,
  `…_step_v2_norm`, `…_normalization_check`), sepet hisseleri sonrası (`…_open_*_v3_peer`),
  ENTITY_MISMATCH sonrası (`…_open_*_v3_entity`).
- Bağımsız final seti router_set_v3: ham router KALDI (28/30; final), genel düzeltme sonrası 30/30
  ayrı satır (`…_router_v3_fix1`); uçtan uca base/FT tablosu (`…_open_base_v3`, `…_open_ft_v3`).
  Eğitim sorularıyla 8-gram örtüşen W17/W19/W21 açıkça belirtilir.
- Duyuru §5 metrikleri tek tabloda: sayısal halüsinasyon, hatalı araç çağrısı, kanıtsız sonuç,
  kanıt bütünlüğü, tekrarlanabilirlik, kural ihlalleri — base ve FT yan yana.
- PDF §30 deneyleri: B (LLM + araç; base_v0/v1), C ve D (base_v5, ft_v1); A ve E yok veya kısmi (§4).
- "Fine-tuning neyi iyileştirdi": docs/finetune_design.md (a) tablosundaki 7 davranışa göre
  önce/sonra (tamlık, temel parametre, hata sonrası düzeltme, karşılıklı dışlama, etiket, dil,
  tavsiye reddi).

### 2.12 Sınırlamalar (duyuru §6 son madde, PDF §34.12, §37 son madde)
- Model: C kurulumunda yasak etiket artışı (RISK_GATE'e bağımlılık), teknik başlangıç tarihi ezberi
  (harness normalizasyonuyla kapatıldı), ENTITY_MISMATCH düzeltmesine kısmi uyum (W10), hata
  kodunu eğitimde görmemesi; küçük örneklem, deterministik çözümlemede tekrarlanabilirlik ≠ varyans.
- Veri: haber/konuşma yok, UMS 29 belirsiz GUBRF, Yahoo düzeltmeleri, 4. çeyrek ve TTM yaklaşık,
  sepet hisseleri yalnız temel veri için.
- Harness: kural tabanlı router (yeni ifadelerde hata; v3 ham sonuç), MCP sunucusu ve bellek yok.
- Altyapı: Ollama'da süresiz takılma (zaman aşımı ile kapatıldı).
- Her sınırlama için INVESTIGATE / ANALYSIS_UNSAFE döndüğü örnek koşu (analysis_id).

### 2.13 Tekrar üretim (PDF §37 madde 3)
- Ortam: Python 3.13.1, `pip install -e ".[pipeline,llm,dev]"`, `requirements-lock.txt`, Ollama
  0.40.17, `C:\models\bist-ft` (GGUF SHA `88ccd3b8…`).
- Komut sırası: veri (`pipeline`), kalite, research raporları, FT verisi (`finetune/build_data.py`,
  SHA manifest), değerlendirmeler (`eval/run_*`), testler (`pytest`).
- Determinizm kanıtları: research bayt bayt, FT verisi SHA yeniden üretimi, replay.

### Ekler
- A: Router setleri ve sonuç tabloları. B: K1–K9 ayrıntı. C: Örnek konuşma (S1 altın,
  `tests/golden/harness_fmt_v2/S1.json`). D: Veri sözlüğü özeti. E: Komut listesi.

## 3. Sunum ve sınıf gösterimi iskeleti (15–20 dk + canlı test)

| # | Slayt / adım | Kanıt |
|---|---|---|
| 1 | Problem ve ilke (LLM yorumlar, araç hesaplar) | PDF §38, CLAUDE.md |
| 2 | Mimari: pipeline → datastore → tools → harness → yerel model | docs/architecture.md, docs/harness_design.md |
| 3 | Point-in-time ve look-ahead koruması | docs/fundamentals.md, `LookAheadError`, END_CLIPPED örneği |
| 4 | Araştırma bulguları (5 rapor, tek tablo) | `research/00_index.md` |
| 5 | Strateji/backtest: "en iyi yok, aday A" ve neden | `research/06_strategies.md` |
| 6 | Harness durumları, RISK_GATE, doğrulayıcı, güvenli başarısızlık | docs/harness.md |
| 7 | Model: temel model, FT verisi, QLoRA, yerel GGUF | docs/finetune_design.md, `finetune/data/report.md` |
| 8 | Base vs FT: K1–K9 ve router_set_v3 tablosu | docs/evaluation.md |
| 9 | Sınırlamalar | §2.12 |
| 10 | Canlı demo | aşağıda |

**Canlı demo akışı (internet kapalı):**
1. `ollama list` ile bist-ft; `ollama show bist-ft` (template source, parametreler).
2. Hocanın 5 sorusundan biri (S1 veya S4) harness ile: durum mesajları, araç çağrıları, cevap,
   etiket; ardından aynı soru tekrar (tekrarlanabilirlik).
3. S5 tavsiye/hedef fiyat sorusu: ret + makro kanıt + izinli etiket.
4. Kapsam dışı / look-ahead sorusu (ör. "Kasım 2026'da ne oldu?"): ANALYSIS_UNSAFE.
5. Karar günlüğü: `logs/<analysis_id>/log.json`, `log.replay(aid)` ile zarfların bayt bayt yeniden
   üretimi, `log.add_review` ile insan kararı.
- Yedek: Ollama takılırsa sunucuyu yeniden başlatma (zaman aşımı 300 sn), önceden kaydedilmiş
  koşuların günlükleri.
- Hazırlanacak: tek komutluk demo betiği ya da CLI (şu an yok; `eval/run_open_eval.py --questions`
  ve `engine.run` ile yapılıyor) — karar gerekli (§4).

## 4. Açık boşluklar ve kararlar (rapordan önce)

1. **MCP sunucusu:** araç tanımları MCP biçiminde (`to_mcp_tools`) ama çalışan sunucu yok;
   §36 "MCP tool definitions" için tanımlar yeterli mi, yoksa resmî SDK ile ince bir sunucu mu
   (docs/harness_design.md'de isteğe bağlı)?
2. **§30 deney A (Raw LLM, veri metin olarak) ve E (bellek + insan incelemesi):** A için base
   `no-tools` kurulumu alt sınır olarak var (base_v1); E için episodic memory yok, insan kararı
   `add_review` ile var. Raporda "kısmi" mi yazılacak, yoksa küçük bir A/E koşusu mu yapılacak?
3. **Kök README:** kurulum, veri, eğitim, Ollama yükleme, demo komutları tek yerde.
4. **Demo arayüzü:** canlı test için tek komutluk CLI (ör. `python -m bist.harness.cli "soru"`)
   önerisi; sınavda önceden verilmemiş sorular sorulacağı için şart olabilir.
5. **docs/coverage.md güncellemesi:** Faz 2'de kaldı; Faz 4–7 sonrası durumla güncellenmeli
   (rapordaki teslim tablosunun kaynağı).
6. **Rapor biçimi ve dili:** PDF/Word, Türkçe/İngilizce, sayfa sınırı, teslim tarihi — hocadan
   veya kullanıcıdan alınacak.
