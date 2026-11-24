# 04 — Çeyreklik temel veri ve açıklama sonrası fiyat tepkisi raporu

- Analiz tarihi (as_of): 2026-09-10
- Commit: `20772b56d353e18aded84fc66ff6b38c7f9e0802`
- Veri parmak izi (kaynak manifestleri SHA-256): `620f33785e07ae811830df8edb26775cdaa9998505c149cea3bdd05249c4ebcd`
- Strateji kuralları: strategies_v1
- Araçlar: calculate_fundamental_change 1.0, get_fundamental_metrics 1.0, research.derived 1.0
- Üretim: `python research/build_reports.py`
- Eğitim amaçlıdır; yatırım tavsiyesi değildir. Etiketler PDF §17 eylem setindendir.

## Özet

Vaka: TUPRS (Soru 4). Etiket kuraldan gelir (docs/labels.md); yatırım tavsiyesi değildir. Korelasyon nedensellik değildir: "iyi bilanço = fiyat artar" iddiası bu testlerle kanıtlanmaz.

Vaka etiketi: **INVESTIGATE** (izin verilen: INVESTIGATE, WATCH; yasak: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE). Gerekçe: karar p'si 0.166 >= 0.05 (veya yok); LOW_SAMPLE.

Evren: 30 hisse; iyileşen ve iyileşmeyen çeyreklerin h=20 XU100'e göre anormal getiri farkı (Welch). Hisseler arası Holm'a göre anlamlı hisse sayısı: 1.

## Yöntem

Olay günü çeyrek sonu değil KAP açıklamasının piyasada bilindiği ilk işlem günüdür (`available_from`: 10:00'dan önce o gün, değilse sonraki işlem günü). Getiri kapanış[t0+h−1]/kapanış[t0−1] − 1; anormal getiri = hisse − XU100 (basit fark, beta yok). İyileşme ölçüsü şablona göre: banka ve sigorta için net kâr yıllık büyümesi > 0 (1–3Ç çeyrek, 4Ç yıllık), diğerleri için FAVÖK marjı geçen yılın aynı döneminden yüksek. Ufku as_of'ta tamamlanmayan olaylar istatistiğe girmez (END_CLIPPED).

## Vaka: TUPRS (Soru 4)

E1: çeyreklik metrikler (milyar TL).

| Dönem | Açıklama | FAVÖK marjı % | Geçen yıl aynı dönem % | Net borç (mlr TL) | Net borç / FAVÖK |
|---|---|---|---|---|---|
| 2023_4 | 2024-03-05 | 11,61 | 9,00 | −62,00 | −0,7779 |
| 2024_1 | 2024-05-23 | 3,70 | 12,31 | −47,54 | −0,6089 |
| 2024_2 | 2024-08-06 | 5,26 | 10,07 | −55,07 | −0,6643 |
| 2024_3 | 2024-11-06 | 5,84 | 12,08 | −57,14 | −0,9381 |
| 2024_4 | 2025-02-18 | 5,59 | 11,61 | −54,55 | −1,2034 |
| 2025_1 | 2025-04-30 | 4,35 | 3,70 | −25,60 | −0,5296 |
| 2025_2 | 2025-07-30 | 5,76 | 5,26 | −48,98 | −1,0460 |
| 2025_3 | 2025-11-03 | 6,74 | 5,84 | −74,43 | −1,4725 |
| 2025_4 | 2026-02-09 | 6,78 | 5,59 | −56,99 | −1,0127 |
| 2026_1 | 2026-05-07 | 6,01 | 4,35 | −74,71 | −1,0917 |
| 2026_2 | 2026-08-05 | 10,24 | 5,76 | −127,64 | −1,1879 |

E2: açıklama sonrası anormal getiri (XU100'e göre, puan).

| Dönem | Açıklama | İyileşti | 1 gün | 5 gün | 20 gün | 20 gün tamam |
|---|---|---|---|---|---|---|
| 2023_4 | 2024-03-05 | evet | 2,82 | 1,14 | 7,79 | evet |
| 2024_1 | 2024-05-23 | hayır | −0,35 | −0,81 | −10,75 | evet |
| 2024_2 | 2024-08-06 | hayır | 2,92 | 5,93 | 7,42 | evet |
| 2024_3 | 2024-11-06 | hayır | −0,49 | −5,00 | −8,64 | evet |
| 2024_4 | 2025-02-18 | hayır | −3,29 | −2,89 | −0,91 | evet |
| 2025_1 | 2025-04-30 | evet | 1,27 | −4,37 | 1,31 | evet |
| 2025_2 | 2025-07-30 | evet | 0,22 | −1,55 | −4,41 | evet |
| 2025_3 | 2025-11-03 | evet | −0,25 | 0,63 | −0,75 | evet |
| 2025_4 | 2026-02-09 | evet | −3,77 | −5,50 | 21,09 | evet |
| 2026_1 | 2026-05-07 | evet | −5,16 | −5,33 | −7,43 | evet |
| 2026_2 | 2026-08-05 | evet | 4,54 | 15,81 | 34,81 | evet |

h=20: iyileşen 7 çeyrek ortalama 7,49 puan, iyileşmeyen 4 çeyrek −3,22 puan; Welch p = 0,1660.

## Evren tablosu (30 hisse, h=20, XU100'e göre)

Çoklu test: Welch p (h=20) sütunları evrendeki hisse ailesinde Holm ile düzeltildi (`tools.core.multiple.holm_across`; p'si olmayan hisse aileye girmez). "Anlamlı" sütunu Holm p < 0,05'e göredir; ham p yalnız bilgi içindir. Ölçü sütunu: banka/sigorta net_income_growth, diğerleri ebitda_margin. Grubun tek tarafında 2'den az olay varsa Welch hesaplanmaz (p yok, aileye girmez).

| Hisse | Zarf | Şablon | Ölçü | İyileşen | İyileşmeyen | İyileşen ort. (puan) | İyileşmeyen ort. (puan) | Welch p (ham) | Holm p | Anlamlı (Holm) | Uyarılar |
|---|---|---|---|---|---|---|---|---|---|---|---|
| ASELS | E4 | general | `ebitda_margin` | 6 | 5 | 0,02 | 14,63 | 0,1285 | 1,0000 | hayır | LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| TUPRS | E6 | general | `ebitda_margin` | 7 | 4 | 7,49 | −3,22 | 0,1660 | 1,0000 | hayır | LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| BIMAS | E8 | general | `ebitda_margin` | 5 | 5 | 2,79 | 2,48 | 0,9493 | 1,0000 | hayır | END_CLIPPED, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| THYAO | E10 | general | `ebitda_margin` | 2 | 9 | 4,28 | −3,45 | 0,4803 | 1,0000 | hayır | IAS29_NOMINAL, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| AKBNK | E12 | banks | `net_income_growth` | 8 | 3 | −1,57 | 7,54 | 0,1149 | 1,0000 | hayır | IAS29_NOMINAL, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| KCHOL | E14 | holding | `ebitda_margin` | 5 | 6 | 0,52 | 0,75 | 0,9615 | 1,0000 | hayır | HOLDING_EBITDA_LIMITED, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| EREGL | E16 | general | `ebitda_margin` | 6 | 5 | 2,60 | −1,08 | 0,5944 | 1,0000 | hayır | IAS29_NOMINAL, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| TCELL | E18 | holding | `ebitda_margin` | 5 | 6 | 0,51 | −2,30 | 0,5463 | 1,0000 | hayır | HOLDING_EBITDA_LIMITED, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| CCOLA | E20 | general | `ebitda_margin` | 5 | 6 | −0,99 | 1,85 | 0,5212 | 1,0000 | hayır | LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| MGROS | E22 | general | `ebitda_margin` | 6 | 5 | −2,39 | −2,55 | 0,9869 | 1,0000 | hayır | LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| SASA | E24 | general | `ebitda_margin` | 6 | 5 | −5,34 | −3,46 | 0,7302 | 1,0000 | hayır | LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| TRALT | E26 | general | `ebitda_margin` | 7 | 4 | 3,58 | 0,91 | 0,7969 | 1,0000 | hayır | LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| FROTO | E28 | general | `ebitda_margin` | 3 | 8 | 7,73 | −4,72 | 0,0724 | 1,0000 | hayır | LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| ENKAI | E30 | general | `ebitda_margin` | 8 | 2 | 1,93 | −7,04 | 0,4273 | 1,0000 | hayır | END_CLIPPED, IAS29_NOMINAL, LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| PGSUS | E32 | general | `ebitda_margin` | 1 | 10 | 0,87 | −3,22 | — | — | — | IAS29_NOMINAL, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| MPARK | E34 | general | `ebitda_margin` | 9 | 2 | 4,58 | −3,95 | 0,1254 | 1,0000 | hayır | LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| EKGYO | E36 | general | `ebitda_margin` | 6 | 4 | 6,15 | −0,41 | 0,5874 | 1,0000 | hayır | END_CLIPPED, LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| GUBRF | E38 | general | `ebitda_margin` | 9 | 1 | 0,65 | 3,36 | — | — | — | IAS29_UNCERTAIN, LOW_SAMPLE, PERIOD_NOT_YET_REPORTED, RETURN_BASIS_MISMATCH |
| TURSG | E40 | insurance | `net_income_growth` | 11 | 0 | −0,05 | — | — | — | — | IAS29_NOMINAL, LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| ENJSA | E42 | general | `ebitda_margin` | 9 | 2 | 0,82 | −8,64 | 0,0017 | 0,0408 | evet | LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| TTKOM | E44 | general | `ebitda_margin` | 10 | 1 | −0,39 | 4,93 | — | — | — | LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| OYAKC | E46 | general | `ebitda_margin` | 4 | 7 | 2,14 | 2,57 | 0,9648 | 1,0000 | hayır | LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| AKSEN | E48 | general | `ebitda_margin` | 10 | 1 | 0,96 | −1,53 | — | — | — | LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| ISMEN | E50 | general | `ebitda_margin` | 1 | 9 | −14,97 | 2,17 | — | — | — | END_CLIPPED, LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| ARCLK | E52 | general | `ebitda_margin` | 3 | 8 | −2,12 | −4,67 | 0,6630 | 1,0000 | hayır | LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| ECILC | E54 | general | `ebitda_margin` | 2 | 9 | −1,47 | 2,39 | 0,2420 | 1,0000 | hayır | LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| MAVI | E56 | general | `ebitda_margin` | 3 | 7 | 2,08 | 3,67 | 0,8786 | 1,0000 | hayır | LOW_SAMPLE, PERIOD_NOT_YET_REPORTED, RETURN_BASIS_MISMATCH |
| PETKM | E58 | general | `ebitda_margin` | 5 | 6 | −4,75 | −2,15 | 0,5979 | 1,0000 | hayır | LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| TOASO | E60 | general | `ebitda_margin` | 3 | 8 | 3,27 | −2,19 | 0,2211 | 1,0000 | hayır | LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| KRDMD | E62 | general | `ebitda_margin` | 7 | 3 | −2,31 | 0,81 | 0,4891 | 1,0000 | hayır | END_CLIPPED, LOW_SAMPLE, RETURN_BASIS_MISMATCH |

## Sınırlamalar

Hisse başına 10–11 çeyrek vardır; testler düşük güçlüdür (LOW_SAMPLE). UMS 29 durumu belirsiz hissede (GUBRF) TTM metrikleri hesaplanmaz. Holding şablonunda konsolide FAVÖK farklı sektörleri içerir (HOLDING_EBITDA_LIMITED). Grubu olmayan hissede yalnız XU100 karşılaştırması vardır (NO_PEER_GROUP).

## Kaynaklar (araç zarfları)

Tam zarflar `envelopes/` klasöründedir. `research.derived` zarfları araç çıktılarından türetilen değerlerdir (ör. hisseler arası Holm).

| Zarf | Araç | Parametreler | Gate | Uyarılar |
|---|---|---|---|---|
| E1 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["ebitda_margin","net_debt","net_debt_to_ebitda"],"start":"2024-01-01","ticker":"TUPRS"}` | PASS_WITH_WARNINGS | NET_CASH |
| E2 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"TUPRS"}` | PASS_WITH_WARNINGS | LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E3 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"ASELS"}` | PASS_WITH_WARNINGS | Q4_APPROX |
| E4 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"ASELS"}` | PASS_WITH_WARNINGS | LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| E5 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"TUPRS"}` | PASS_WITH_WARNINGS | Q4_APPROX |
| E6 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"TUPRS"}` | PASS_WITH_WARNINGS | LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E7 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"BIMAS"}` | PASS_WITH_WARNINGS | Q4_APPROX |
| E8 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"BIMAS"}` | PASS_WITH_WARNINGS | END_CLIPPED, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E9 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"THYAO"}` | PASS_WITH_WARNINGS | IAS29_NOMINAL, Q4_APPROX |
| E10 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"THYAO"}` | PASS_WITH_WARNINGS | IAS29_NOMINAL, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E11 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"AKBNK"}` | PASS_WITH_WARNINGS | IAS29_NOMINAL, Q4_APPROX |
| E12 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"net_income_growth","sector_benchmark":"XBANK","start":"2024-01-01","ticker":"AKBNK"}` | PASS_WITH_WARNINGS | IAS29_NOMINAL, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E13 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"KCHOL"}` | PASS_WITH_WARNINGS | HOLDING_EBITDA_LIMITED, Q4_APPROX |
| E14 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"KCHOL"}` | PASS_WITH_WARNINGS | HOLDING_EBITDA_LIMITED, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E15 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"EREGL"}` | PASS_WITH_WARNINGS | IAS29_NOMINAL, Q4_APPROX |
| E16 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"EREGL"}` | PASS_WITH_WARNINGS | IAS29_NOMINAL, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E17 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"TCELL"}` | PASS_WITH_WARNINGS | HOLDING_EBITDA_LIMITED, Q4_APPROX |
| E18 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"TCELL"}` | PASS_WITH_WARNINGS | HOLDING_EBITDA_LIMITED, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E19 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"CCOLA"}` | PASS_WITH_WARNINGS | Q4_APPROX |
| E20 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"CCOLA"}` | PASS_WITH_WARNINGS | LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| E21 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"MGROS"}` | PASS_WITH_WARNINGS | Q4_APPROX |
| E22 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"MGROS"}` | PASS_WITH_WARNINGS | LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E23 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"SASA"}` | PASS_WITH_WARNINGS | Q4_APPROX |
| E24 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"SASA"}` | PASS_WITH_WARNINGS | LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E25 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"TRALT"}` | PASS_WITH_WARNINGS | Q4_APPROX |
| E26 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"TRALT"}` | PASS_WITH_WARNINGS | LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| E27 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"FROTO"}` | PASS_WITH_WARNINGS | Q4_APPROX |
| E28 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"FROTO"}` | PASS_WITH_WARNINGS | LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E29 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"ENKAI"}` | PASS_WITH_WARNINGS | IAS29_NOMINAL, Q4_APPROX |
| E30 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"ENKAI"}` | PASS_WITH_WARNINGS | END_CLIPPED, IAS29_NOMINAL, LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| E31 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"PGSUS"}` | PASS_WITH_WARNINGS | IAS29_NOMINAL, Q4_APPROX |
| E32 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"PGSUS"}` | PASS_WITH_WARNINGS | IAS29_NOMINAL, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E33 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"MPARK"}` | PASS_WITH_WARNINGS | Q4_APPROX |
| E34 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"MPARK"}` | PASS_WITH_WARNINGS | LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E35 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"EKGYO"}` | PASS_WITH_WARNINGS | Q4_APPROX |
| E36 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"EKGYO"}` | PASS_WITH_WARNINGS | END_CLIPPED, LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| E37 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"GUBRF"}` | PASS_WITH_WARNINGS | IAS29_UNCERTAIN, PERIOD_NOT_YET_REPORTED, Q4_APPROX |
| E38 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"GUBRF"}` | PASS_WITH_WARNINGS | IAS29_UNCERTAIN, LOW_SAMPLE, PERIOD_NOT_YET_REPORTED, RETURN_BASIS_MISMATCH |
| E39 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"TURSG"}` | PASS_WITH_WARNINGS | IAS29_NOMINAL, Q4_APPROX |
| E40 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"net_income_growth","sector_benchmark":"XU100","start":"2024-01-01","ticker":"TURSG"}` | PASS_WITH_WARNINGS | IAS29_NOMINAL, LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| E41 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"ENJSA"}` | PASS_WITH_WARNINGS | Q4_APPROX |
| E42 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"ENJSA"}` | PASS_WITH_WARNINGS | LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E43 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"TTKOM"}` | PASS_WITH_WARNINGS | Q4_APPROX |
| E44 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"TTKOM"}` | PASS_WITH_WARNINGS | LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E45 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"OYAKC"}` | PASS_WITH_WARNINGS | Q4_APPROX |
| E46 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"OYAKC"}` | PASS_WITH_WARNINGS | LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| E47 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"AKSEN"}` | PASS_WITH_WARNINGS | Q4_APPROX |
| E48 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"AKSEN"}` | PASS_WITH_WARNINGS | LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E49 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"ISMEN"}` | PASS_WITH_WARNINGS | Q4_APPROX |
| E50 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"ISMEN"}` | PASS_WITH_WARNINGS | END_CLIPPED, LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| E51 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"ARCLK"}` | PASS_WITH_WARNINGS | Q4_APPROX |
| E52 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"ARCLK"}` | PASS_WITH_WARNINGS | LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E53 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"ECILC"}` | PASS_WITH_WARNINGS | Q4_APPROX |
| E54 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"ECILC"}` | PASS_WITH_WARNINGS | LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E55 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"MAVI"}` | PASS_WITH_WARNINGS | PERIOD_NOT_YET_REPORTED, Q4_APPROX |
| E56 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"MAVI"}` | PASS_WITH_WARNINGS | LOW_SAMPLE, PERIOD_NOT_YET_REPORTED, RETURN_BASIS_MISMATCH |
| E57 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"PETKM"}` | PASS_WITH_WARNINGS | Q4_APPROX |
| E58 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"PETKM"}` | PASS_WITH_WARNINGS | LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E59 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"TOASO"}` | PASS_WITH_WARNINGS | Q4_APPROX |
| E60 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"TOASO"}` | PASS_WITH_WARNINGS | LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E61 | `get_fundamental_metrics` | `{"as_of":"2026-09-10","end":"2026-09-10","metrics":["net_income_growth"],"start":"2024-01-01","ticker":"KRDMD"}` | PASS_WITH_WARNINGS | Q4_APPROX |
| E62 | `calculate_fundamental_change` | `{"as_of":"2026-09-10","end":"2026-09-10","horizons":[1,5,20],"improvement":"ebitda_margin","sector_benchmark":"XU100","start":"2024-01-01","ticker":"KRDMD"}` | PASS_WITH_WARNINGS | END_CLIPPED, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E63 | `research.derived` | `{"inputs":["E10","E12","E14","E16","E18","E20","E22","E24","E26","E28","E30","E32","E34","E36","E38","E4","E40","E42","E44","E46","E48","E50","E52","E54","E5…` | PASS |  |
