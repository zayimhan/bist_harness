# Strateji varyantları A–D (`strategies_v1`)

Bu dosya **sonuç görülmeden** yazıldı (Faz 3.2). Varyantların kuralları, kullanılan alanlar,
point-in-time kuralları ve değerlendirme protokolü burada sabitlenir. Sonuçlara bakarak tanım
değiştirilmez. Değişirse yeni sürüm adı (`strategies_v2` …) ve gerekçesi bu dosyaya eklenir,
eski sürüm silinmez.

## PDF karşılığı

PDF §29 "Previewable Strategy Space":

| PDF varyantı | PDF "Evidence Used" | Bu projede |
|---|---|---|
| A — Technical Only | "Trend, RSI/MACD, Bollinger, support/resistance, volume" | `variant_a` |
| B — Technical + Sector Relative | "A + peer lag/leader state" | `variant_b` |
| C — Technical + Sector + Fundamental | "B + quarterly financial quality/change" | `variant_c` |
| D — Full Structured | "C + macro context" | `variant_d` |
| E — Full Contextual | "D + verified news/speech context" | kapsam dışı (haber/konuşma verisi yok) |

"Every variant should be previewed through the same backtesting metrics and data-quality rules."
Dört varyant aynı motor, aynı maliyet ve aynı metriklerle değerlendirilir.

## Ortak kurallar

- **Yön:** yalnız uzun (yükseliş beklentisi). Açığa satış yok.
- **Evren:** peer grubu olan evren hisseleri (`config.PEER_GROUPS` üyeleri; sepet hisseleri
  GARAN, ISCTR, YKBNK, SAHOL sinyal üretmez, yalnız grup medyanına girer). B–D grup gerektirdiği
  için A da aynı evrende değerlendirilir (karşılaştırılabilirlik).
- **Sinyal günü:** t (kapanış). **Giriş:** t+1 açılış (düzeltilmiş). **Çıkış:** t+`hold` kapanış,
  `hold` = 10 işlem günü. Durdurma (stop) kuralı yok.
- **Maliyet:** `config.TRANSACTION_COST` (%0,2 tek yön) + slippage 0,0005 (`run_backtest` ile aynı).
- **Pozisyon:** hissede pozisyon açıkken gelen sinyal atlanır; portföy kuralları `run_backtest`
  ile aynı (eşit kol, nakit politika faizinden getiri; [backtest.md](backtest.md)).
- **Sinyal çalışması ölçüsü:** yönlü mutlak getiri (`directional_absolute`). İsabet = t+1 açılıştan
  t+h kapanışa getiri > 0. Taban oran: penceredeki her (hisse, gün) çifti sahte uzun sinyal.
- **Varyantlar iç içedir:** A ⊇ B ⊇ C ⊇ D (her varyant bir öncekinin sinyallerine bir kanıt
  katmanı ekler; sinyal kümesi daralır).

## Varyant tanımları

### A — Teknik (`variant_a`)

t gününde **hepsi**:

1. **Bollinger alt bant dokunuşu:** `bb_lower_touch` olayı (L_t ≤ BB_alt_t; ardışık dokunuşlarda
   ilk gün; [events.md](events.md)). BB(20, 2).
2. **Trend:** SMA(50) yükseliyor: SMA50_t > SMA50_{t−5}.
3. **Hacim:** `volume_ratio` = hacim_t / medyan(hacim_{t−20..t−1}) ≥ 1,0 (hacim ortalamanın
   altında değil). Hacim eksikse (ör. SASA'nın eksik günleri) koşul sağlanmaz.
4. **Teyit (en az biri):**
   - `rsi_low`: RSI(14)_t son 5 günün en düşüğü ve ≤ 35 ([events.md](events.md));
   - **MACD:** MACD histogramı yükseliyor: hist_t > hist_{t−1} (MACD 12/26/9);
   - **Destek:** kapanış en yakın destek seviyesine tolerans içinde: close_t ≤ destek × (1 + tol),
     tol = 0,5 × ATR(14)_t / close_t. Destek, `find_support_resistance` tanımıyla t gününde bilinen
     seviyelerdir: 1 yıllık pencere, onaylanmış pivotlar (sağ pencere t'de kesilir), en az 2 dokunuş
     ([levels.md](levels.md)).

### B — Teknik + sektör göreli (`variant_b`)

A **ve** t gününde:

5. **Peer lag:** 20 günlük göreli geride kalma lag_20 ≤ −5 puan (hisse getirisi − grubun **diğer**
   üyelerinin medyan getirisi; `rank_sector_relative_strength` ve `sector_catch_up` ile aynı tanım
   ve eşik, [relative.md](relative.md)). Bölge girişi şartı yok: t'de koşulun geçerli olması yeter.

### C — Teknik + sektör + temel (`variant_c`)

B **ve** t gününde bilinen son rapora göre:

6. **Temel iyileşme:** `available_from` ≤ t olan en son raporda
   - sanayi ve holding: FAVÖK marjı geçen yılın aynı döneminden yüksek
     (`ebitda_margin` > `ebitda_margin_prev_year`, aynı raporun sütunları;
     [fundamental_change.md](fundamental_change.md));
   - banka ve sigorta: net kâr yıllık büyümesi > 0 (1–3Ç çeyreklik `net_income_growth_q`,
     4Ç yıllık `net_income_growth_ytd`).
   Bilinen rapor yoksa veya değer hesaplanamıyorsa koşul sağlanmaz.

### D — Tam yapısal (`variant_d`)

C **ve** t gününde makro risk yok:

7. **Kur şoku yok:** USD/TRY'nin son 5 işlem günlük değişimi ≤ +%2 (t günü kuru dahil).
8. **Faiz artışı yok:** son 20 işlem günü içinde (t dahil) açıklanmış bir PPK faiz artırımı yok
   (`change_bp` > 0 olan karar, `decision_date` ∈ [t−19, t]).

## Point-in-time kuralları

| Veri | Kural |
|---|---|
| Fiyat ve indikatörler | Yalnız t ve öncesi; ısınma `DATA_START`'tan ([indicators.md](indicators.md)). RSI, Bollinger %b, MACD, hacim oranı ve destek uzaklığı ölçek bağımsızdır; `adj_close` yeniden bazlaması sonucu değiştirmez |
| Destek seviyeleri | t gününde onaylanmış pivotlar (pivot ancak 5 gün sonra onaylanır) |
| Peer lag | Getiriler t kapanışına kadar |
| Temel veri | `available_from` ≤ t (KAP gönderimi işlem günü 10:00'dan önceyse o gün, değilse sonraki işlem günü; [fundamentals.md](fundamentals.md)) |
| Kur | TCMB satış kuru t günü ~15:30'da açıklanır, BIST kapanışı 18:00: t günü kuru t sinyalinde kullanılabilir |
| PPK | Karar 14:00'te açıklanır: `decision_date` ≤ t olan kararlar t'de bilinir |

## Değerlendirme protokolü

- **Dönemler (sabit):**
  - geliştirme: 2024-01-01 – 2025-06-30;
  - **test (ayrılmış): 2025-07-01 – 2026-09-10.**
  Kurallar veriden öğrenilmez; geliştirme dönemi yalnız bilgi amaçlı raporlanır, seçimde kullanılmaz.
- **Aile:** dört varyant tek ailedir. Her dönemde, `hold` ufkunda isabet oranının taban orana karşı
  tek taraflı binom p-değerleri Holm ile düzeltilir.
- **"En iyi varyant" yalnız test döneminde söylenir:**
  1. Uygun varyant: test döneminde Holm düzeltmeli p < 0,05 ve isabet > taban oran.
  2. Uygun varyantlar arasında test dönemi ortalama net işlem getirisi en yüksek olan seçilir;
     eşitlikte daha basit varyant (A < B < C < D).
  3. Uygun varyant yoksa sonuç "test döneminde hiçbir varyant tabanı Holm'a göre aşmadı" olur;
     en iyi varyant ilan edilmez.
- **Raporlanan metrikler (varyant başına, yan yana):** sinyal sayısı, isabet, taban oran, ham p,
  Holm p, `significant`, yanlış pozitif oranı, ortalama ve medyan getiri; portföy için kümülatif ve
  yıllık getiri, Sharpe, maksimum düşüş, XU100 ve para piyasasına göre fark; walk-forward özeti
  ([backtest.md](backtest.md)).
- **Uyarılar:** `run_backtest` ile aynı (`LOW_SAMPLE`, `OVERLAPPING_SIGNALS`, `BELOW_MONEY_MARKET`,
  `RETURN_BASIS_MISMATCH` …). C ve D az sinyal üretebilir; bu bir bulgudur, kural gevşetilmez.

## Sürüm geçmişi

| Sürüm | Tarih | Değişiklik |
|---|---|---|
| `strategies_v1` | 2026-11-23 | İlk tanım (sonuç görülmeden) |
