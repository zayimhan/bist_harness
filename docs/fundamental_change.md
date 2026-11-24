# Temel veri araçları ve açıklama sonrası fiyat tepkisi

Araçlar: `get_fundamental_metrics`, `calculate_fundamental_change` (`src/bist/tools/fundamentals.py`).
Hesap: `bist.analytics.fundamental_change` (saf). Veri: `datastore.fundamental_metrics`
([fundamentals.md](fundamentals.md)). Hedef soru: PDF Soru 4 (TUPRS çeyreklik bilançolar ve
fiyat tepkisi).

## Point-in-time ve look-ahead

- Yalnız `available_from <= as_of` olan raporlar kullanılır. `available_from`: KAP gönderimi
  işlem günü 10:00'dan önceyse o gün, değilse sonraki işlem günü.
- Yayın zamanı `as_of` gününden sonra olan satırlar **hiç işlenmez** (`known_statements`).
  Gelecekteki raporların varlığı veya sayısı da bildirilmez.
- **`PERIOD_NOT_YET_REPORTED`:** Bilinen son raporun dönem sonundan 3'er ay ilerlenir. Dönem
  sonu `as_of`'a kadar geçmiş ama raporu bilinmeyen çeyrekler listelenir. Yalnız takvime
  bakılır. Örnek: GUBRF 2026_2 (dönem sonu 30.06.2026, rapor analiz tarihinden sonra).
- `as_of` analiz tarihinden sonraysa `LOOK_AHEAD` (HARD_BLOCK).
- Test: `as_of`'tan sonra yayımlanan satırlar silinmiş veriyle iki araç da birebir aynı zarfı
  döndürür (sentetik ve gerçek veri).

## get_fundamental_metrics

Parametreler: `ticker`, `start`/`end` (açıklama tarihine göre süzme), `as_of`, `metrics`
(seçim listesi, en fazla 6; verilmezse şablonun ana metrikleri).

| Metrik | Alanlar | Şablon |
|---|---|---|
| `revenue` | `revenue_ytd_bn_try`, `revenue_q_bn_try`, `revenue_ttm_bn_try` | sanayi, holding |
| `revenue_growth` | `revenue_growth_q_pct`, `revenue_growth_ytd_pct` | sanayi, holding |
| `ebitda` | `ebitda_ytd_bn_try`, `ebitda_ttm_bn_try` | sanayi, holding |
| `ebitda_margin` | `ebitda_margin_pct`, `ebitda_margin_prev_year_pct`, `margin_basis` | sanayi, holding |
| `net_income`, `net_income_growth` | `_ytd`, `_q`, `_ttm`; büyüme `_q`, `_ytd` | hepsi |
| `net_debt` | `net_debt_bn_try` (kiralama dahil) | sanayi, holding |
| `net_debt_to_ebitda` | oran (4 ondalık); FAVÖK (TTM) ≤ 0 ise `null` | sanayi, holding |
| `net_debt_ex_leases` | `net_debt_ex_leases_bn_try`, `lease_liabilities_bn_try` (yalnız seviye, oran yok) | sanayi, holding |
| `roe` | `roe_ttm_pct` | hepsi |
| `nii`, `nii_growth`, `loans`, `deposits`, `loan_to_deposit`, `equity` | banka | banka |
| `gwp`, `gwp_growth`, `equity`, `cash` | sigorta | sigorta |

- Tutarlar **milyar TL**, 2 ondalık (`_bn_try`); oranlar yüzde (`_pct`) veya çarpan.
- Şablonda olmayan metrik `INVALID_PARAMS` olur ve mesajda geçerli liste yer alır.
- 6'dan fazla metrik `INVALID_PARAMS` olur; mesaj konuya göre alt kümeler önerir (FAVÖK ve
  borçluluk: `ebitda_margin`, `net_debt_to_ebitda`, `net_debt`; kârlılık; büyüme; banka).
- **FAVÖK marjı esası:** amortisman nakit akış tablosundan gelir ve yalnız kümülatif
  raporlanır (hiçbir şirkette 3 aylık sütun yok). Bu yüzden marj 1. çeyrekte çeyrek, 2–3.
  çeyrekte yıl başından, 4. çeyrekte yıllıktır. Satırda `margin_basis`, sonucun üstünde tek
  satırlık `margin_basis_note` (model görünümünde de) bu eşlemeyi ve karşılaştırmanın aynı
  raporun önceki yılı olduğunu söyler.

Uyarılar: `IAS29_UNCERTAIN` (GUBRF: TTM, ROE, net borç/FAVÖK NaN), `IAS29_NOMINAL`
(THYAO, PGSUS, EREGL, ENKAI, AKBNK, TURSG: nominal TL, büyüme enflasyonu içerir),
`HOLDING_EBITDA_LIMITED`, `Q4_APPROX`, `NET_CASH` (negatif net borç ve oran
net nakittir), `EBITDA_NON_POSITIVE`, `LEASES_NOT_REPORTED`, `PERIOD_NOT_YET_REPORTED`.

## calculate_fundamental_change

Parametreler: `ticker`, `start`/`end`, `as_of`, `improvement` (`ebitda_margin` varsayılan,
`net_debt_to_ebitda`, `revenue_growth`, `net_income_growth`), `horizons` (1, 5, 20'den seçim).

**Getiri:**
- Açıklama günü `t0 = available_from`.
- `h` günlük getiri = `kapanış[t0 + h − 1] / kapanış[t0 − 1] − 1` (`adj_close`). h = 1 açıklama
  günüdür; baz, açıklamadan önceki son kapanıştır.
- Her olay ve ufuk hücresinde `complete` ve `end_date` (ufkun son işlem günü) vardır. Ufkun son
  günü `as_of`'tan sonraysa hücre `{"complete": false, "end_date": null, "days_observed": n}`
  (açıklamadan as_of'a kadarki işlem günü), uyarı `END_CLIPPED`. Analiz tarihinden sonraki fiyat
  kullanılmaz.
- **Model görünümünde `latest_completion`** (Q4 tamamlanma kontrolü): en son açıklamanın dönemi,
  açıklama tarihi, ufuk başına `hN_end_date` (1 günlük ufuk açıklama günüdür, yazılmaz;
  tamamlanmadıysa `hN_days_observed`) ve `complete`. TUPRS 2Ç26: açıklama 2026-08-05,
  `h20_end_date` 2026-09-01, `complete: true`. Bütçe için görünümden `comparison_note` çıktı,
  `improvement_basis` kısaldı, peer listesi yalnız grup medyanı karşılaştırmasında (tam zarfta
  hepsi var); 30 hisse × iki ölçüde en büyük görünüm 1.195 token.

**Piyasaya göre düzeltilmiş getiri (basit fark, beta yok):** `hisse getirisi − karşılaştırma
getirisi`. Küçük örneklemde (≈11 açıklama) beta tahmini ek gürültü ve ek tahmin penceresi
gerektirdiği için kullanılmadı.

| Alan | Karşılaştırma |
|---|---|
| `xu100_pp` | XU100 (piyasa, her zaman) |
| `sector_pp` | Grubun sektör endeksi (`GROUP_BENCHMARKS`, ör. BANKA → XBANK); yalnız XU100'den farklıysa |
| `peers_pp` | Grubun diğer üyelerinin medyanı (hisse hariç) |

- Grubun benchmark'ı XU100 ise sektör alanı üretilmez. Sonuçta not yer alır: "Grup
  benchmark'ı XU100; sektör karşılaştırması grup medyanıdır."
- Grupsuz hissede yalnız XU100 kullanılır ve `NO_PEER_GROUP` uyarısı verilir (hata değil).

**İyileşme (geçen yılın aynı dönemine göre):**

| Ölçüt | Karşılaştırma | `basis` |
|---|---|---|
| `ebitda_margin` | Aynı raporun cari ve önceki yıl sütunu. Amortisman yalnız kümülatif olduğundan 1Ç çeyrek, 2–3Ç yıl başından (`cari` / `onceki`), 4Ç yıllık | `quarter` / `ytd` / `annual` |
| `revenue_growth`, `net_income_growth` | Büyüme > 0: 1–3Ç `cari_3a` / `onceki_3a`, 4Ç yıllık `cari` / `onceki` | `quarter` / `annual` |
| `net_debt_to_ebitda` | Geçen yılın aynı dönem raporundaki oran; **düşüş iyileşmedir**; FAVÖK ≤ 0 veya önceki rapor yoksa `null` | `same_period_prior_year_report` |

İyileşme hesaplanamayan dönemler `IMPROVEMENT_UNDEFINED` ile bildirilir ve karşılaştırmaya
girmez.

**Özet (ufuk başına):**
- `n_improved` ve `n_not_improved`.
- Her karşılaştırma için iyileşen ve iyileşmeyen ortalama (pp) ve Welch t p-değeri
  (`analytics.calendar_patterns.welch_p`).
- Her grupta 20'den az olay varsa `LOW_SAMPLE` uyarısı verilir.
- Not: "Olay çalışmasıdır, nedensellik değildir."

## Model görünümü

- **Metrikler:** dönem satırları kalır. Dönem sonu, `flags`, `margin_basis`, TTM tutarları ve
  1. çeyrekte çeyrek tutarı çıkar. Büyüme 1–3Ç'de çeyrek, 4Ç'de yıllık gösterilir.
- **Tepki:** olay başına `period`, `announced`, iyileşme (`change`, `improved`) ve ufuk başına
  `xu100_pp` ile **tek** sektör karşılaştırması: sektör endeksi varsa `sector_pp` (ör. AKBNK →
  XBANK, `sector_comparison`), yoksa grup medyanı `peers_pp` (relative aracındaki sektör getirisi
  kuralı; diğeri tam zarfta). Özet de aynı iki karşılaştırmayı taşır; `improvement_basis` bir kez; özet; notun ilk cümlesi.
  Ham getiriler ve önceki değer tam zarfta kalır.
- Uyarı metinleri anlam ilk cümlede olacak şekilde yazılır; model görünümü ilk cümleyi tutar.

## Altın test: Soru 4 (TUPRS)

`tests/test_tools_fundamentals_real.py`, beklenen çıktı `tests/golden/q4_tuprs.json`.

- 11 açıklama: 2023_4 (2024-03-05) … 2026_2 (2026-08-05).
- **2Ç26'da 20 günlük ufuk tamamdır:** `t0` = 2026-08-05, 20. gün 2026-09-01; analiz
  tarihine kadar 27 işlem günü var. `END_CLIPPED` yoktur.
- `END_CLIPPED` ayrı testte BIMAS 2Ç26 ile doğrulanır (`available_from` 2026-08-18,
  18 işlem günü). Aynı çeyrekte ENKAI, EKGYO, ISMEN ve KRDMD'de de h=20 kırpılır.

**Elle doğrulanan değerler** (kaynak: KAP'tan indirilen ham dosyalar, birim 1.000 TL, ve fiyat
dosyası):

| Değer | Elle hesap | Araç |
|---|---|---|
| 2025_4 FAVÖK marjı | (41.646.897 + 14.625.862) / 830.356.131 = %6,7769 (`TUPRS_1554106_2025_4.xls`) | 6.78 |
| 2025_4 önceki yıl marjı | (46.741.489 + 12.586.719) / 1.060.729.904 = %5,5931 | 5.59 |
| 2025_4 net borç | 8.957.100 + 12.863.610 + 28.428.775 − 107.237.211 = −56.987.726 bin TL | −56.99 |
| 2026_2 FAVÖK marjı (yıl başından) | (59.025.244 + 8.872.312) / 662.788.010 = %10,2442 (`TUPRS_1643116_2026_2.xls`) | 10.24 |
| 2026_2 net borç | 17.579.248 + 14.178.331 + 36.443.100 − 195.840.940 = −127.640.261 bin TL | −127.64 |
| 2026_2 açıklama günü | KAP gönderimi 2026-08-04 18:24 → 2026-08-05 | 2026-08-05 |
| 2026_2 h=20 getiri | TUPRS 285,14 (2026-08-04) → 395,66 (2026-09-01) = %38,76; XU100 13.687,90 → 14.229,00 = %3,95 | 38.76 / 3.95 / `xu100_pp` 34.81 |

2025 hasılatı (830,36 mlr TL) kamuya açık haberle de doğrulandı ([fundamentals.md](fundamentals.md)).

## Sınırlamalar

- Basit fark beta farkını düzeltmez: TUPRS'un piyasaya duyarlılığı 1'den farklıysa düzeltilmiş
  getiri piyasa hareketini kısmen taşır.
- 11 açıklamalık örneklemde Welch testi güçsüzdür (`LOW_SAMPLE`). Sonuç keşif amaçlıdır.
- Açıklama penceresi aynı gün açıklanan başka haberleri ayırt etmez.
- 2–3. çeyrek FAVÖK marjı yıl başından kümülatiftir. Çeyreğin kendi marjı aynı rapordan
  hesaplanamaz.
