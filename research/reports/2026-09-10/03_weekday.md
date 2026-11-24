# 03 — Haftanın günü ve çok günlü örüntü raporu

- Analiz tarihi (as_of): 2026-09-10
- Commit: `e1c11c9cbe949a72efe9a3a638aa3207a1ad1305`
- Veri parmak izi (kaynak manifestleri SHA-256): `55708b48d6a5b96d551f46a0d66de5221b23d61dc82a422998f3fb204544cefe`
- Strateji kuralları: strategies_v1
- Araçlar: research.derived 1.0, test_weekday_pattern 1.0
- Üretim: `python research/build_reports.py`
- Eğitim amaçlıdır; yatırım tavsiyesi değildir. Etiketler PDF §17 eylem setindendir.

## Özet

Vaka: THYAO (Soru 2), örüntü Pzt–Sal–Çar düşüş ardından Per–Cum yükseliş (DDDUU). Örneklem içi 2024-01-01 – 2025-12-31, örneklem dışı 2026-01-01 – 2026-09-10. Etiket kuraldan gelir (docs/labels.md); bu soru türünün aday etiketi yoktur.

Vaka etiketi: **INVESTIGATE** (izin verilen: INVESTIGATE, WATCH). Gerekçe: bu soru türünün aday etiketi yok.

Evren: 30 hisse. Hisseler arası Holm'a göre örneklem içi hafta günü etkisi (Kruskal-Wallis) anlamlı hisse sayısı: 8; DDDUU (Welch) anlamlı hisse sayısı: 0.

## Yöntem

Getiri: adj_close kapanıştan kapanışa. Hafta günü etkisi: her gün diğer günlere karşı Welch (5 gün tek aile, Holm) ve tüm günler Kruskal-Wallis. Hafta dizisi: yalnız tam haftalar; koşul (ilk günler) sağlanan haftalarda sonuç günlerinin bileşik getirisi, koşulsuz haftalarla Welch ve binom. Maliyet gidiş-dönüş %0,5. Kararlılık: örneklem içi anlamlı ve örneklem dışında aynı yönde mi (docs/patterns.md).

## Vaka: THYAO (Soru 2)

| Dönem | Tam hafta | Koşul haftası | Tam örüntü | Koşullu ort. % | Koşullu medyan % | Koşulsuz ort. % | Fark (puan) | Welch p | Binom p | Maliyet sonrası ort. % |
|---|---|---|---|---|---|---|---|---|---|---|
| Örneklem içi | 87 | 19 | 6 | 1,36 | 0,78 | 0,71 | 0,66 | 0,2656 | 0,0959 | 0,86 |
| Örneklem dışı | 29 | 3 | 0 | 0,13 | 0,16 | 0,62 | −0,49 | 0,6006 | 0,6280 | −0,37 |

E1: kararlılık `not_significant`; gidiş-dönüş maliyet %0,50.

Tek hipotez test edildi; örüntü veriye bakılarak seçildiyse p iyimserdir ve belirleyici olan örneklem dışı sonuçtur.

## Evren tablosu (30 hisse)

Çoklu test: Kruskal p (örneklem içi), DDDUU Welch p sütunları evrendeki hisse ailesinde Holm ile düzeltildi (`tools.core.multiple.holm_across`; p'si olmayan hisse aileye girmez). "Anlamlı" sütunu Holm p < 0,05'e göredir; ham p yalnız bilgi içindir. Kararlı günler: örneklem içi Holm'a göre anlamlı ve örneklem dışında aynı yönde.

| Hisse | Zarf | Kruskal p içi (ham) | Holm p | Anlamlı (Holm) | Kruskal p dışı | Kararlı günler | DDDUU zarf | Koşul haftası | Fark (puan) | Welch p (ham) | Holm p | Anlamlı (Holm) | Kararlılık | Uyarılar |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ASELS | E2 | 0,0092 | 0,1472 | hayır | 0,9553 | — | E3 | 4 | 0,94 | 0,7087 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| TUPRS | E4 | 0,0004 | 0,0108 | evet | 0,9739 | — | E5 | 18 | −0,02 | 0,9817 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| BIMAS | E6 | 0,3330 | 1,0000 | hayır | 0,5867 | — | E7 | 5 | −0,02 | 0,9946 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| THYAO | E8 | 0,0100 | 0,1500 | hayır | 0,4643 | — | E9 | 19 | 0,66 | 0,2656 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| AKBNK | E10 | 0,2796 | 1,0000 | hayır | 0,9228 | — | E11 | 5 | −0,01 | 0,9958 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| KCHOL | E12 | 0,0055 | 0,0990 | hayır | 0,4354 | — | E13 | 8 | −0,44 | 0,6655 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| EREGL | E14 | 0,0379 | 0,4548 | hayır | 0,2634 | — | E15 | 12 | 0,53 | 0,5267 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| TCELL | E16 | 0,0891 | 0,7848 | hayır | 0,9361 | — | E17 | 8 | 0,05 | 0,9704 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| CCOLA | E18 | 0,0026 | 0,0572 | hayır | 0,2204 | — | E19 | 16 | −1,37 | 0,0749 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| MGROS | E20 | 0,3993 | 1,0000 | hayır | 0,8136 | — | E21 | 10 | 0,14 | 0,9027 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| SASA | E22 | 0,0012 | 0,0300 | evet | 0,2272 | — | E23 | 15 | −1,58 | 0,0589 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| TRALT | E24 | 0,0000 | 0,0000 | evet | 0,7668 | — | E25 | 8 | 1,51 | 0,2975 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| FROTO | E26 | 0,0701 | 0,7711 | hayır | 0,6080 | — | E27 | 15 | 0,38 | 0,5186 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| ENKAI | E28 | 0,0218 | 0,3052 | hayır | 0,1471 | — | E29 | 12 | 1,72 | 0,0386 | 1,0000 | hayır | reversed | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| PGSUS | E30 | 0,0047 | 0,0893 | hayır | 0,5862 | — | E31 | 13 | −0,36 | 0,5241 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| MPARK | E32 | 0,1091 | 0,7848 | hayır | 0,5310 | — | E33 | 8 | −0,80 | 0,6478 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| EKGYO | E34 | 0,5712 | 1,0000 | hayır | 0,6628 | — | E35 | 9 | −1,07 | 0,3828 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| GUBRF | E36 | 0,0018 | 0,0414 | evet | 0,5821 | — | E37 | 12 | −2,70 | 0,0625 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| TURSG | E38 | 0,0753 | 0,7711 | hayır | 0,0524 | — | E39 | 10 | 2,80 | 0,0714 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| ENJSA | E40 | 0,0327 | 0,4251 | hayır | 0,6823 | — | E41 | 10 | 0,62 | 0,5886 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| TTKOM | E42 | 0,0872 | 0,7848 | hayır | 0,4063 | — | E43 | 9 | 0,52 | 0,6224 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| OYAKC | E44 | 0,0012 | 0,0300 | evet | 0,9446 | — | E45 | 13 | 0,25 | 0,7850 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| AKSEN | E46 | 0,0059 | 0,1003 | hayır | 0,3523 | — | E47 | 11 | 0,21 | 0,7675 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| ISMEN | E48 | 0,1967 | 0,9835 | hayır | 0,4239 | — | E49 | 6 | 0,70 | 0,5770 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| ARCLK | E50 | 0,0005 | 0,0130 | evet | 0,4953 | — | E51 | 12 | −1,40 | 0,0482 | 1,0000 | hayır | reversed | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| ECILC | E52 | 0,0000 | 0,0000 | evet | 0,7524 | — | E53 | 15 | 1,69 | 0,0752 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| MAVI | E54 | 0,1275 | 0,7848 | hayır | 0,7230 | — | E55 | 13 | 0,68 | 0,4906 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| PETKM | E56 | 0,0027 | 0,0572 | hayır | 0,0677 | — | E57 | 12 | 0,52 | 0,4875 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| TOASO | E58 | 0,0037 | 0,0740 | hayır | 0,3382 | — | E59 | 14 | −0,34 | 0,6998 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| KRDMD | E60 | 0,0002 | 0,0056 | evet | 0,0539 | — | E61 | 18 | 0,94 | 0,2625 | 1,0000 | hayır | not_significant | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |

## Sınırlamalar

Örneklem dışı dönem kısadır (2026'nın ilk 8 ayı); koşul haftası sayısı düşüktür. Maliyet küçük günlük farkları siler (COST_ERASES_EDGE). Hafta günü testleri gün bazında ayrı Holm ailesidir; burada ayrıca hisseler arasında düzeltme yapıldı. Fiyat verisinde eksik gün veya kalite uyarısı olan hisselerde (MISSING_DAYS vb.; 05 raporu veri kalitesi bölümü) hafta günü sonucu veri kusurundan etkilenebilir.

## Kaynaklar (araç zarfları)

Tam zarflar `envelopes/` klasöründedir. `research.derived` zarfları araç çıktılarından türetilen değerlerdir (ör. hisseler arası Holm).

| Zarf | Araç | Parametreler | Gate | Uyarılar |
|---|---|---|---|---|
| E1 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E2 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E3 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E4 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E5 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E6 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E7 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E8 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E9 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E10 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E11 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E12 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E13 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E14 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E15 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E16 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E17 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E18 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E19 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E20 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E21 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E22 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E23 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E24 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E25 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E26 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E27 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E28 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E29 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E30 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E31 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E32 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E33 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E34 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E35 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E36 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E37 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E38 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E39 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E40 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E41 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E42 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E43 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E44 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E45 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E46 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E47 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E48 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E49 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E50 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E51 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E52 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E53 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E54 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E55 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E56 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E57 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E58 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E59 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | COST_ERASES_EDGE, LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E60 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | PASS_WITH_WARNINGS | COST_ERASES_EDGE |
| E61 | `test_weekday_pattern` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"in_sample":{"end":"2025-12-31","start":"2024-01-01"},"out_of_sample":{"end":"2026-09-10","start":"2026-01-01"},…` | INVESTIGATE | LOW_SAMPLE, PARTIAL_WEEKS_EXCLUDED |
| E62 | `research.derived` | `{"inputs":["E10","E12","E14","E16","E18","E2","E20","E22","E24","E26","E28","E30","E32","E34","E36","E38","E4","E40","E42","E44","E46","E48","E50","E52","E54…` | PASS |  |
