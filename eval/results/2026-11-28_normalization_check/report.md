# 2026-11-28_normalization_check: teknik pencere normalizasyonu, model bist-ft

D kurulumu, uçtan uca; ölçüt: CALCULATE_TECHNICALS'taki calculate_indicators hatasız (INVALID_RANGE yok) ve durum başarısız değil. Tanım: docs/harness.md "Bağlam çağrısında teknik pencere normalizasyonu". 2025-06-30 eğitim verisinin analiz tarihlerinden biridir; 2025-05-15 ve 2026-06-30 (ayrılmış test) eğitimde yoktur.

Sonuç: **GEÇTİ**

| as_of | Soru | Dil | Tür | Modelin start'ı | Çalıştırılan start | Kod | Normalize edildi | Teknik durum başarısız | Gate | Etiket | analysis_id |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2025-06-30 | N1 | tr | technical_reversal | 2025-03-21 | 2025-03-21 | — | hayır | hayır | PASS_WITH_WARNINGS | INVESTIGATE | `20261128-7bfe6486` |
| 2025-06-30 | N2 | tr | technical_reversal | 2025-03-21 | 2025-03-21 | — | hayır | hayır | PASS_WITH_WARNINGS | INVESTIGATE | `20261128-47b4d7b8` |
| 2025-06-30 | N3 | en | technical_reversal | 2025-03-21 | 2025-03-21 | — | hayır | hayır | INVESTIGATE | INVESTIGATE | `20261128-a93d6ac9` |
| 2025-06-30 | N4 | en | technical_reversal | 2025-03-21 | 2025-03-21 | — | hayır | hayır | INVESTIGATE | INVESTIGATE | `20261128-a7ac7dba` |
| 2025-05-15 | N1 | tr | technical_reversal | 2025-03-21 | 2025-02-03 | — | evet | hayır | PASS_WITH_WARNINGS | INVESTIGATE | `20261128-9071834f` |
| 2025-05-15 | N2 | tr | technical_reversal | 2025-03-21 | 2025-02-03 | — | evet | hayır | INVESTIGATE | INVESTIGATE | `20261128-97d81e55` |
| 2025-05-15 | N3 | en | technical_reversal | 2025-03-21 | 2025-02-03 | — | evet | hayır | INVESTIGATE | INVESTIGATE | `20261128-c5300bbd` |
| 2025-05-15 | N4 | en | technical_reversal | 2025-01-01 | 2025-02-03 | — | evet | hayır | INVESTIGATE | INVESTIGATE | `20261128-97962ac8` |
| 2026-06-30 | N1 | tr | technical_reversal | 2025-01-01 | 2026-03-21 | — | evet | hayır | PASS_WITH_WARNINGS | INVESTIGATE | `20261128-7a2007b4` |
| 2026-06-30 | N2 | tr | technical_reversal | 2025-12-20 | 2026-03-21 | — | evet | hayır | PASS_WITH_WARNINGS | INVESTIGATE | `20261128-75e95d6c` |
| 2026-06-30 | N3 | en | technical_reversal | 2025-12-20 | 2026-03-21 | — | evet | hayır | PASS_WITH_WARNINGS | INVESTIGATE | `20261128-8caefb8a` |
| 2026-06-30 | N4 | en | technical_reversal | 2025-12-20 | 2026-03-21 | — | evet | hayır | INVESTIGATE | INVESTIGATE | `20261128-d95db549` |
