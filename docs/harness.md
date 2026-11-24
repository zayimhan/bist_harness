# Harness (Faz 4) uygulaması

Tasarım: [harness_design.md](harness_design.md). Bu belge uygulanan parçaları ve kabul
sonuçlarını tutar.

## Planlar (`src/bist/harness/plans.py`)

- `PDF_STATES`: PDF §23'teki 17 durum, sırayla. `MANDATORY_HARNESS`: CHECK_DATA_QUALITY,
  BUILD_EVIDENCE, RISK_GATE, LOG_AND_CLOSE.
- `PLANS[tür]`: modelin araç çağırdığı durumlar (`ModelState`: araçlar, amaç metni, `max_calls`,
  `satisfies`). Tür listesi: sector_catch_up, technical_reversal, weekday_pattern,
  fundamental_reaction, macro_relation, general_descriptive, out_of_scope.
- `trace(plan)`: 17 durumun her biri için tür (model | harness | satisfied | not_applicable +
  gerekçe). Karar günlüğü bunu yazar.
- Test (`tests/test_harness_router.py`): planlar PDF sırasında; zorunlu harness durumları her
  türde; sınama içeren türlerde RUN_BACKTEST model durumu veya karşılanmış; her durumun şeması
  ≤ 2.500 token (en büyüğü 1.044).

## Router (`src/bist/harness/router.py`)

Kural tabanlı, deterministik. Eşleşme biçimi `fold`: Türkçe küçük harf ve ı → i (büyük I'lı
"RSI", "Ichimoku" ile "salı" aynı biçime iner).

- **Varlıklar:** evren ve sepet hisseleri (büyük harf, kelime sınırı), endeksler, grup (sektör
  adı + 3 kelime içinde "sektör/grup/hisse"), tarihler (en erken/en geç; tek tarihte "kadar",
  "itibarıyla", "Bugün" → bitiş, "bu yana/beri" → başlangıç; yıl ve yıl aralığı tam yıl, 2026
  analiz tarihine kırpılır), pencere ("son N (işlem) gün").
- **Tavsiye bayrağı:** alayım mı, alım/satım emri, hedef fiyat, fiyat tahmini, tavsiye, "kesin
  yükselir".
- **Tür önceliği:** kapsam dışı tetikleyicisi (haber, konuşma, emir, 2027 ve sonrası) >
  fundamental_reaction > weekday_pattern > technical_reversal (indikatör **ve** olay kelimesi) >
  sector_catch_up > macro_relation > general_descriptive (varlık var, tür sinyali yok).
  Hisse/grup gerektiren tür varlık bulamazsa out_of_scope (evren taraması v1'de yok).
- **Model turu:** hiç tür sinyali, varlık ve kapsam dışı tetikleyicisi yoksa `needs_model_turn`;
  `fallback(model_seçimi, route)` geçerli türü alır, yoksa varlığa göre general_descriptive veya
  out_of_scope.

### Kabul (router_set_v1, 2026-11-24)

`python eval/run_router_eval.py --out eval/results/2026-11-24_router_v1`: 41/41 tür, S1–S5
5/5, out_of_scope ve tavsiye bayrağı %100, altı varlık alanında %100 → **GEÇTİ** (eşikler:
tür ≥ %95, altın ve kapsam dışı/tavsiye %100, alan ≥ %95).

İlk koşu 40/41 idi: R07'de "RSI" küçük harfe "rsı" olarak indiği için indikatör eşleşmedi. Düzeltme
genel `fold` normalizasyonudur (soruya özel kural değil). Soru seti ve router aynı elden yazıldı;
bağımsız sınama için yeni ifadelerle bir `router_set_v2` (kullanıcı veya base_v3 soruları)
önerilir.
