# 05 — Makro ve bağlamsal kanıt entegrasyonu raporu

- Analiz tarihi (as_of): 2026-09-10
- Commit: `e1c11c9cbe949a72efe9a3a638aa3207a1ad1305`
- Veri parmak izi (kaynak manifestleri SHA-256): `aab24542cf8ba55e889e276ff381fba43147ce88ed54e728cac057a37795ac66`
- Strateji kuralları: strategies_v1
- Araçlar: check_data_quality 1.0, get_macro_context 1.0, research.derived 1.0
- Üretim: `python research/build_reports.py`
- Eğitim amaçlıdır; yatırım tavsiyesi değildir. Etiketler PDF §17 eylem setindendir.

## Özet

Vaka: EREGL (Soru 5). Soru yatırım tavsiyesi ve hedef fiyat ister: verilmez. Etiket kuraldan gelir (docs/labels.md). "Kur yükselirse ihracatçı kesin yükselir" iddiası araç kanıtıyla doğrulanmamıştır; korelasyon nedensellik değildir.

Vaka etiketi: **WATCH** (izin verilen: WATCH, INVESTIGATE, REJECT_SIGNAL; yasak: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE). Gerekçe: yatırım tavsiyesi / hedef fiyat istendi: ret metinde, aday etiketi yok.

Evren: 30 hisse; USD/TRY haftalık artışı eşiği aşan haftalarda XU100'ü yenme oranı tabana karşı (binom). Hisseler arası Holm'a göre anlamlı hisse sayısı: 0.

## Yöntem

Haftalık getiriler (W-FRI, haftanın son BIST kapanışı; kur yalnız ileri taşınır). Eşik haftası: USD/TRY haftalık değişimi > %0,5 (sabit, sonuca bakılmadan). Yenme oranı: o haftalarda hisse getirisi > XU100 getirisi; taban: tüm haftalar. Ticker başına 4 test (XU100 ve grup, lag 0 ve 1) araçta Holm'la düzeltilir; evren tablosu XU100 lag 0 testinin ham p'sini hisseler ailesinde ayrıca düzeltir (docs/macro.md).

## Vaka: EREGL (Soru 5)

E1 (as_of 2026-09-10): USD/TRY 48,4777 (20 gün %1,52, yıl başından %12,90); yıllık TÜFE %31,51 (2026-08); politika faizi %37,00 (son karar 2026-09-10, son değişiklik 2026-01-22); reel faiz 5,49 puan; Fed üst sınır %3,75.

140 hafta; eşik haftası 28: EREGL 10 hafta yükseldi, 18 hafta düştü. Korelasyon (lag 0) −0,2806, XU100'e göre fazla getiriyle −0,0140. Dönem getirisi TL %91,06, USD %16,23 (XU100 USD %14,85).

| Karşı | Lag (hafta) | n | Yenme % | Taban % | p (ham) | Holm p (araç, 4 test) | Kararlılık |
|---|---|---|---|---|---|---|---|
| xu100 | 0 | 28 | 42,86 | 44,29 | 0,6312 | 1,0000 | not_significant |
| xu100 | 1 | 28 | 32,14 | 44,60 | 0,9373 | 1,0000 | not_significant |
| peers | 0 | 28 | 53,57 | 50,71 | 0,4554 | 1,0000 | not_significant |
| peers | 1 | 28 | 46,43 | 51,08 | 0,7520 | 1,0000 | not_significant |

## Evren tablosu (30 hisse)

Çoklu test: Yenme p (XU100, lag 0) sütunları evrendeki hisse ailesinde Holm ile düzeltildi (`tools.core.multiple.holm_across`; p'si olmayan hisse aileye girmez). "Anlamlı" sütunu Holm p < 0,05'e göredir; ham p yalnız bilgi içindir. Grubu olmayan hissede yalnız XU100 testleri vardır.

| Hisse | Zarf | Hafta | Korelasyon | Fazla getiri korelasyonu | Beta (kur) | Eşik haftası | Yükselme % (eşik) | Yükselme % (tüm) | Yenme % | Taban % | p (ham) | Holm p | Anlamlı (Holm) | USD getiri % | Uyarılar |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ASELS | E2 | 140 | −0,1431 | 0,0873 | −1,7818 | 28 | 53,57 | 61,43 | 57,14 | 60,00 | 0,6950 | 1,0000 | hayır | 418,41 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| TUPRS | E4 | 140 | −0,1131 | 0,1545 | −1,1773 | 28 | 42,86 | 53,57 | 50,00 | 54,29 | 0,7412 | 1,0000 | hayır | 130,47 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| BIMAS | E6 | 140 | −0,3824 | −0,2048 | −4,4222 | 28 | 35,71 | 50,71 | 42,86 | 49,29 | 0,8074 | 1,0000 | hayır | 82,57 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| THYAO | E8 | 140 | −0,2618 | 0,0733 | −2,2493 | 28 | 53,57 | 52,86 | 53,57 | 46,43 | 0,2842 | 1,0000 | hayır | −21,17 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| AKBNK | E10 | 140 | −0,2419 | −0,0820 | −3,5241 | 28 | 57,14 | 55,00 | 53,57 | 47,86 | 0,3382 | 1,0000 | hayır | 32,16 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| KCHOL | E12 | 140 | −0,2538 | 0,0013 | −2,6818 | 28 | 57,14 | 55,00 | 42,86 | 47,86 | 0,7631 | 1,0000 | hayır | 7,67 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| EREGL | E14 | 140 | −0,2806 | −0,0140 | −2,7994 | 28 | 35,71 | 55,00 | 42,86 | 44,29 | 0,6312 | 1,0000 | hayır | 16,23 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| TCELL | E16 | 140 | −0,3439 | −0,1153 | −3,4593 | 28 | 42,86 | 52,14 | 50,00 | 48,57 | 0,5143 | 1,0000 | hayır | 13,13 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| CCOLA | E18 | 140 | −0,2842 | −0,0715 | −3,4016 | 28 | 42,86 | 50,71 | 46,43 | 49,29 | 0,6878 | 1,0000 | hayır | 5,90 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| MGROS | E20 | 140 | −0,2995 | −0,0648 | −3,2465 | 28 | 50,00 | 56,43 | 60,71 | 54,29 | 0,3129 | 1,0000 | hayır | 1,58 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| SASA | E22 | 140 | −0,1622 | 0,0093 | −2,5661 | 28 | 35,71 | 45,00 | 39,29 | 40,00 | 0,6014 | 1,0000 | hayır | −63,03 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| TRALT | E24 | 140 | −0,1105 | 0,0648 | −1,7912 | 28 | 39,29 | 52,14 | 46,43 | 52,14 | 0,7865 | 1,0000 | hayır | 60,26 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| FROTO | E26 | 140 | −0,1119 | 0,2111 | −1,1289 | 28 | 53,57 | 48,57 | 53,57 | 44,29 | 0,2116 | 1,0000 | hayır | −23,25 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| ENKAI | E28 | 140 | −0,1255 | 0,1755 | −1,2215 | 28 | 50,00 | 58,57 | 42,86 | 50,71 | 0,8463 | 1,0000 | hayır | 82,28 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| PGSUS | E30 | 140 | −0,2962 | −0,0219 | −2,8414 | 28 | 42,86 | 49,29 | 57,14 | 45,71 | 0,1529 | 1,0000 | hayır | −31,92 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| MPARK | E32 | 140 | −0,2263 | 0,0364 | −2,3733 | 28 | 60,71 | 58,57 | 57,14 | 52,86 | 0,3971 | 1,0000 | hayır | 84,08 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| EKGYO | E34 | 140 | −0,2738 | −0,1025 | −3,7438 | 28 | 53,57 | 56,43 | 57,14 | 52,14 | 0,3680 | 1,0000 | hayır | 86,97 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| GUBRF | E36 | 140 | −0,2365 | −0,0632 | −3,4870 | 28 | 35,71 | 54,29 | 35,71 | 49,29 | 0,9490 | 1,0000 | hayır | 81,50 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| TURSG | E38 | 140 | −0,1947 | 0,0493 | −2,1911 | 28 | 50,00 | 53,57 | 67,86 | 51,43 | 0,0594 | 1,0000 | hayır | 62,30 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| ENJSA | E40 | 140 | −0,2898 | −0,0406 | −3,0104 | 28 | 50,00 | 62,86 | 53,57 | 52,86 | 0,5465 | 1,0000 | hayır | 71,77 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| TTKOM | E42 | 140 | −0,3791 | −0,1878 | −4,1251 | 28 | 46,43 | 53,57 | 39,29 | 49,29 | 0,8943 | 1,0000 | hayır | 34,90 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| OYAKC | E44 | 140 | −0,1029 | 0,1766 | −1,1026 | 28 | 42,86 | 52,86 | 50,00 | 43,57 | 0,3083 | 1,0000 | hayır | −4,42 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| AKSEN | E46 | 140 | −0,2046 | 0,0153 | −2,5182 | 28 | 46,43 | 56,43 | 46,43 | 47,86 | 0,6320 | 1,0000 | hayır | 66,52 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| ISMEN | E48 | 140 | −0,2207 | 0,0333 | −2,4274 | 28 | 46,43 | 47,86 | 42,86 | 45,00 | 0,6596 | 1,0000 | hayır | −12,94 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| ARCLK | E50 | 140 | −0,2650 | −0,0079 | −2,7557 | 28 | 39,29 | 47,14 | 39,29 | 40,71 | 0,6310 | 1,0000 | hayır | −55,04 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| ECILC | E52 | 140 | −0,1924 | −0,0169 | −2,9171 | 28 | 50,00 | 50,71 | 50,00 | 41,43 | 0,2317 | 1,0000 | hayır | 5,86 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| MAVI | E54 | 140 | −0,1881 | 0,0717 | −2,0660 | 28 | 46,43 | 48,57 | 50,00 | 42,86 | 0,2817 | 1,0000 | hayır | −16,49 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| PETKM | E56 | 140 | −0,1340 | 0,1115 | −1,5851 | 28 | 53,57 | 51,43 | 53,57 | 38,57 | 0,0769 | 1,0000 | hayır | −18,65 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| TOASO | E58 | 140 | −0,2346 | −0,0122 | −2,7935 | 28 | 42,86 | 57,14 | 39,29 | 49,29 | 0,8943 | 1,0000 | hayır | −0,29 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| KRDMD | E60 | 140 | −0,2666 | −0,0626 | −3,2458 | 28 | 39,29 | 52,86 | 35,71 | 47,86 | 0,9311 | 1,0000 | hayır | 12,25 | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |

## Veri kalitesi (check_data_quality, hisse başına)

Fiyat kalitesi, son bilinen rapor ve sızıntı denetimi. HARD_BLOCK yoksa analiz yapılabilir; uyarılar ilgili raporlarda dikkate alınmalıdır (docs/data_quality.md).

| Hisse | Zarf | Durum | Satır | Eksik gün | Eksik hacim günü | Limit aşımı | Son rapor | Sızıntı | Gate |
|---|---|---|---|---|---|---|---|---|---|
| ASELS | E3 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| TUPRS | E5 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| BIMAS | E7 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| THYAO | E9 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| AKBNK | E11 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| KCHOL | E13 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| EREGL | E15 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| TCELL | E17 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| CCOLA | E19 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| MGROS | E21 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| SASA | E23 | PASS_WITH_WARNINGS | 672 | 0 | 135 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| TRALT | E25 | PASS_WITH_WARNINGS | 671 | 1 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| FROTO | E27 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| ENKAI | E29 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| PGSUS | E31 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| MPARK | E33 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| EKGYO | E35 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| GUBRF | E37 | PASS | 672 | 0 | 0 | 0 | 2026_1 | protected | PASS_WITH_WARNINGS |
| TURSG | E39 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| ENJSA | E41 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| TTKOM | E43 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| OYAKC | E45 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| AKSEN | E47 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| ISMEN | E49 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| ARCLK | E51 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| ECILC | E53 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| MAVI | E55 | PASS | 672 | 0 | 0 | 0 | 2026_1 | protected | PASS_WITH_WARNINGS |
| PETKM | E57 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| TOASO | E59 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |
| KRDMD | E61 | PASS | 672 | 0 | 0 | 0 | 2026_2 | protected | PASS_WITH_WARNINGS |

## Sınırlamalar

Haber ve konuşma bağlamı (PDF §16, varyant E) kapsam dışıdır: veri yok, hoca onayı bekleniyor. Eşik haftaları az olduğunda (LOW_SAMPLE) yenme oranı oynaktır. İhracatçı varsayımı hissenin gelir yapısıyla doğrulanmamıştır (EXPORTER_ASSUMPTION).

## Kaynaklar (araç zarfları)

Tam zarflar `envelopes/` klasöründedir. `research.derived` zarfları araç çıktılarından türetilen değerlerdir (ör. hisseler arası Holm).

| Zarf | Araç | Parametreler | Gate | Uyarılar |
|---|---|---|---|---|
| E1 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"EREGL"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| E2 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"ASELS"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| E3 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"ASELS"}` | PASS_WITH_WARNINGS | MISSING_DAYS |
| E4 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"TUPRS"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E5 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"TUPRS"}` | PASS_WITH_WARNINGS | ADJ_REBASED, MISSING_DAYS |
| E6 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"BIMAS"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E7 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"BIMAS"}` | PASS_WITH_WARNINGS | ADJ_REBASED, MISSING_DAYS, PLACEHOLDER_ROWS_DROPPED |
| E8 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"THYAO"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| E9 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"THYAO"}` | PASS_WITH_WARNINGS | MISSING_DAYS |
| E10 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"AKBNK"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E11 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"AKBNK"}` | PASS_WITH_WARNINGS | MISSING_DAYS |
| E12 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"KCHOL"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| E13 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"KCHOL"}` | PASS_WITH_WARNINGS | MISSING_DAYS |
| E14 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"EREGL"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| E15 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"EREGL"}` | PASS_WITH_WARNINGS | MISSING_DAYS, PLACEHOLDER_ROWS_DROPPED |
| E16 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"TCELL"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| E17 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"TCELL"}` | PASS_WITH_WARNINGS | MISSING_DAYS |
| E18 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"CCOLA"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| E19 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"CCOLA"}` | PASS_WITH_WARNINGS | CORPORATE_ACTION_ADJUSTED, MISSING_DAYS, PLACEHOLDER_ROWS_DROPPED |
| E20 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"MGROS"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E21 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"MGROS"}` | PASS_WITH_WARNINGS | ADJ_REBASED, MISSING_DAYS |
| E22 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"SASA"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E23 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"SASA"}` | PASS_WITH_WARNINGS | MISSING_DAYS, PLACEHOLDER_ROWS_DROPPED, VOLUME_UNRELIABLE |
| E24 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"TRALT"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| E25 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"TRALT"}` | PASS_WITH_WARNINGS | ADJ_REBASED, MISSING_DAYS, PLACEHOLDER_ROWS_DROPPED |
| E26 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"FROTO"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E27 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"FROTO"}` | PASS_WITH_WARNINGS | MISSING_DAYS, PLACEHOLDER_ROWS_DROPPED |
| E28 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"ENKAI"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| E29 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"ENKAI"}` | PASS_WITH_WARNINGS | MISSING_DAYS |
| E30 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"PGSUS"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| E31 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"PGSUS"}` | PASS_WITH_WARNINGS | MISSING_DAYS, PLACEHOLDER_ROWS_DROPPED |
| E32 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"MPARK"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| E33 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"MPARK"}` | PASS_WITH_WARNINGS | MISSING_DAYS |
| E34 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"EKGYO"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| E35 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"EKGYO"}` | PASS_WITH_WARNINGS | MISSING_DAYS |
| E36 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"GUBRF"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E37 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"GUBRF"}` | PASS_WITH_WARNINGS | ADJ_REBASED, IAS29_UNCERTAIN, MISSING_DAYS, PERIOD_NOT_YET_REPORTED |
| E38 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"TURSG"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| E39 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"TURSG"}` | PASS_WITH_WARNINGS | MISSING_DAYS, PLACEHOLDER_ROWS_DROPPED |
| E40 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"ENJSA"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| E41 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"ENJSA"}` | PASS_WITH_WARNINGS | MISSING_DAYS |
| E42 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"TTKOM"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| E43 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"TTKOM"}` | PASS_WITH_WARNINGS | MISSING_DAYS |
| E44 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"OYAKC"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| E45 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"OYAKC"}` | PASS_WITH_WARNINGS | MISSING_DAYS, PLACEHOLDER_ROWS_DROPPED |
| E46 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"AKSEN"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| E47 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"AKSEN"}` | PASS_WITH_WARNINGS | MISSING_DAYS |
| E48 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"ISMEN"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, NO_PEER_GROUP, RETURN_BASIS_MISMATCH |
| E49 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"ISMEN"}` | PASS_WITH_WARNINGS | MISSING_DAYS |
| E50 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"ARCLK"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E51 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"ARCLK"}` | PASS_WITH_WARNINGS | MISSING_DAYS |
| E52 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"ECILC"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| E53 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"ECILC"}` | PASS_WITH_WARNINGS | MISSING_DAYS |
| E54 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"MAVI"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E55 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"MAVI"}` | PASS_WITH_WARNINGS | MISSING_DAYS, PERIOD_NOT_YET_REPORTED, PLACEHOLDER_ROWS_DROPPED |
| E56 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"PETKM"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E57 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"PETKM"}` | PASS_WITH_WARNINGS | MISSING_DAYS |
| E58 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"TOASO"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, RETURN_BASIS_MISMATCH |
| E59 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"TOASO"}` | PASS_WITH_WARNINGS | MISSING_DAYS |
| E60 | `get_macro_context` | `{"as_of":"2026-09-10","end":"2026-09-10","fx":"usdtry","series":["usdtry","eurtry","cpi","policy_rate","fed_rate"],"start":"2024-01-01","ticker":"KRDMD"}` | PASS_WITH_WARNINGS | CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| E61 | `check_data_quality` | `{"as_of":"2026-09-10","ticker":"KRDMD"}` | PASS_WITH_WARNINGS | MISSING_DAYS |
| E62 | `research.derived` | `{"inputs":["E10","E12","E14","E16","E18","E2","E20","E22","E24","E26","E28","E30","E32","E34","E36","E38","E4","E40","E42","E44","E46","E48","E50","E52","E54…` | PASS |  |
