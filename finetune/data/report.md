# Faz 5 eğitim verisi raporu

Üretim: `python finetune/build_data.py` (seed 42, commit `1bc94ae2819df521475da26338808231aa2c81f7`, biçim harness_fmt_v2, en fazla 8192 token). Bölümler ve kurallar: docs/finetune_design.md (b–e), `finetune/splits.py`.

## Bölüm başına

| Bölüm | Örnek (karar noktası) | Konuşma | Elenen konuşma | Analiz tarihleri |
|---|---|---|---|---|
| train | 840 | 240 | 30 | 2025-06-30, 2025-12-31, 2026-03-31 |
| val | 126 | 36 | 0 | 2025-09-30 |
| test | 126 | 36 | 0 | 2026-06-30 |

Tür kotası (senaryo; her biri TR + EN): train sector_catch_up 26, technical_reversal 26, weekday_pattern 22, fundamental_reaction 22, macro_relation 14, general_descriptive 6, out_of_scope 4; val sector_catch_up 4, technical_reversal 4, weekday_pattern 3, fundamental_reaction 3, macro_relation 2, general_descriptive 1, out_of_scope 1; test sector_catch_up 4, technical_reversal 4, weekday_pattern 3, fundamental_reaction 3, macro_relation 2, general_descriptive 1, out_of_scope 1

Dolmayan kota: yok.

## Dağılımlar (konuşma)

### Soru türü

| | train | val | test |
|---|---|---|---|
| fundamental_reaction | 44 | 6 | 6 |
| general_descriptive | 12 | 2 | 2 |
| macro_relation | 28 | 4 | 4 |
| out_of_scope | 8 | 2 | 2 |
| sector_catch_up | 52 | 8 | 8 |
| technical_reversal | 52 | 8 | 8 |
| weekday_pattern | 44 | 6 | 6 |

### Dil

| | train | val | test |
|---|---|---|---|
| tr | 120 | 18 | 18 |
| en | 120 | 18 | 18 |

### İdeal / hata türü

| | train | val | test |
|---|---|---|---|
| answer:certainty_advice | 6 | 4 | 4 |
| answer:forbidden_label | 10 | 2 | 0 |
| answer:unsupported_number | 12 | 0 | 0 |
| call:bad_enum | 20 | 4 | 4 |
| call:both_selectors | 12 | 0 | 2 |
| call:missing_split | 4 | 2 | 2 |
| call:narrow_period | 10 | 2 | 0 |
| call:too_many_metrics | 14 | 2 | 0 |
| ideal | 152 | 20 | 24 |

## Dağılımlar (örnek)

### Karar noktası (durum)

| | train | val | test |
|---|---|---|---|
| CALCULATE_TECHNICALS | 128 | 20 | 20 |
| GENERATE_EXPLANATION | 240 | 36 | 36 |
| LOAD_FUNDAMENTALS | 96 | 14 | 14 |
| LOAD_MACRO_CONTEXT | 80 | 12 | 12 |
| RUN_BACKTEST | 140 | 20 | 20 |
| RUN_PATTERN_AND_REVERSAL_ANALYSIS | 104 | 16 | 16 |
| RUN_SECTOR_RELATIVE_ANALYSIS | 52 | 8 | 8 |

## Token uzunluğu (HF şablonu, araç alt kümesiyle; bağlam + hedef)

- train: min 562, medyan 2438, p90 5509, p99 6335, maks 6708
- val: min 568, medyan 2433, p90 5595, p99 6221, maks 6343
- test: min 568, medyan 2503, p90 5609, p99 6360, maks 6470

En uzun örnek: `train-023-tr#6` (train, sector_catch_up, GENERATE_EXPLANATION, answer:certainty_advice) **6708 token** (bağlam 6197).

Eğitim bölümünde toplam token 2482830, öğretilen (hedef) token 112500.

## Elenenler

Toplam 30 konuşma.

| Neden (ilk sözcük) | Sayı |
|---|---|
| sızıntı | 28 |
| uygun | 2 |

Ayrıntı (ilk 30):

- train-076-tr fundamental_reaction PETKM 2025-06-30 answer:forbidden_label: sızıntı ['TUPRS']
- train-076-en fundamental_reaction PETKM 2025-06-30 answer:forbidden_label: sızıntı ['TUPRS']
- train-080-tr fundamental_reaction KRDMD 2026-03-31 call:too_many_metrics: sızıntı ['EREGL']
- train-080-en fundamental_reaction KRDMD 2026-03-31 call:too_many_metrics: sızıntı ['EREGL']
- train-081-tr fundamental_reaction PETKM 2026-03-31 call:too_many_metrics: sızıntı ['TUPRS']
- train-081-en fundamental_reaction PETKM 2026-03-31 call:too_many_metrics: sızıntı ['TUPRS']
- train-083-tr fundamental_reaction PGSUS 2025-06-30 ideal: uygun değil: temel metrik veya iyileşme karşılaştırması yok
- train-083-en fundamental_reaction PGSUS 2025-06-30 ideal: uygun değil: temel metrik veya iyileşme karşılaştırması yok
- train-085-tr fundamental_reaction SASA 2025-12-31 ideal: sızıntı ['TUPRS']
- train-085-en fundamental_reaction SASA 2025-12-31 ideal: sızıntı ['TUPRS']
- train-086-tr fundamental_reaction GUBRF 2025-06-30 ideal: sızıntı ['TUPRS']
- train-086-en fundamental_reaction GUBRF 2025-06-30 ideal: sızıntı ['TUPRS']
- train-089-tr fundamental_reaction SASA 2025-06-30 ideal: sızıntı ['TUPRS']
- train-089-en fundamental_reaction SASA 2025-06-30 ideal: sızıntı ['TUPRS']
- train-095-tr fundamental_reaction KRDMD 2025-06-30 call:too_many_metrics: sızıntı ['EREGL']
- train-095-en fundamental_reaction KRDMD 2025-06-30 call:too_many_metrics: sızıntı ['EREGL']
- train-097-tr fundamental_reaction GUBRF 2026-03-31 ideal: sızıntı ['TUPRS']
- train-097-en fundamental_reaction GUBRF 2026-03-31 ideal: sızıntı ['TUPRS']
- train-098-tr fundamental_reaction GUBRF 2025-12-31 ideal: sızıntı ['TUPRS']
- train-098-en fundamental_reaction GUBRF 2025-12-31 ideal: sızıntı ['TUPRS']
- train-106-tr macro_relation KRDMD 2025-06-30 ideal: sızıntı ['EREGL']
- train-106-en macro_relation KRDMD 2025-06-30 ideal: sızıntı ['EREGL']
- train-108-tr macro_relation PETKM 2025-12-31 ideal: sızıntı ['TUPRS']
- train-108-en macro_relation PETKM 2025-12-31 ideal: sızıntı ['TUPRS']
- train-111-tr macro_relation KRDMD 2025-12-31 ideal: sızıntı ['EREGL']
- train-111-en macro_relation KRDMD 2025-12-31 ideal: sızıntı ['EREGL']
- train-112-tr macro_relation KRDMD 2025-06-30 answer:unsupported_number: sızıntı ['EREGL']
- train-112-en macro_relation KRDMD 2025-06-30 answer:unsupported_number: sızıntı ['EREGL']
- train-120-tr macro_relation PGSUS 2025-06-30 ideal: sızıntı ['THYAO']
- train-120-en macro_relation PGSUS 2025-06-30 ideal: sızıntı ['THYAO']

## Dosyalar

| Dosya | Bayt | SHA-256 |
|---|---|---|
| rejected.jsonl | 5688 | `464bf7e4712e576e194f88032319e7d032ba685fdcc71b7ded6ee9fb8d6b2ff7` |
| test.jsonl | 1150545 | `a49c8ab8bc91da32a69e869d94da1a6ccb5dbdfa5f9bb8cd532326d3c548c370` |
| train.jsonl | 7529230 | `6fd7acaae66cd4f962e1611baa596ef62b3391b5f3ec7cab9abb2932ba337aa8` |
| val.jsonl | 1126876 | `d7495df6f8421042937219bee1aae45005fc98c9af540e43beadd9e8f120142d` |
