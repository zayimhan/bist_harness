# Faz 5 eğitim verisi raporu

Üretim: `python finetune/build_data.py` (seed 42, commit `23facee3605d248023ea533dab3f8120551e315c`, biçim harness_fmt_v2, en fazla 8192 token). Bölümler ve kurallar: docs/finetune_design.md (b–e), `finetune/splits.py`.

## Bölüm başına

| Bölüm | Örnek (karar noktası) | Konuşma | Elenen konuşma | Analiz tarihleri |
|---|---|---|---|---|
| train | 744 | 218 | 22 | 2025-06-30, 2025-12-31, 2026-03-31 |
| val | 102 | 36 | 0 | 2025-09-30 |
| test | 116 | 36 | 0 | 2026-06-30 |

## Dağılımlar (konuşma)

### Soru türü

| | train | val | test |
|---|---|---|---|
| fundamental_reaction | 38 | 2 | 8 |
| general_descriptive | 14 | 10 | 2 |
| macro_relation | 24 | 8 | 6 |
| out_of_scope | 8 | 6 | 2 |
| sector_catch_up | 30 | 4 | 4 |
| technical_reversal | 58 | 4 | 8 |
| weekday_pattern | 46 | 2 | 6 |

### Dil

| | train | val | test |
|---|---|---|---|
| tr | 109 | 18 | 18 |
| en | 109 | 18 | 18 |

### İdeal / hata türü

| | train | val | test |
|---|---|---|---|
| answer:certainty_advice | 30 | 2 | 2 |
| answer:forbidden_label | 14 | 4 | 6 |
| answer:unsupported_number | 18 | 8 | 2 |
| call:bad_enum | 12 | 2 | 2 |
| call:missing_split | 4 | 0 | 4 |
| call:narrow_period | 4 | 2 | 4 |
| call:too_many_metrics | 12 | 0 | 2 |
| ideal | 124 | 18 | 14 |

## Dağılımlar (örnek)

### Karar noktası (durum)

| | train | val | test |
|---|---|---|---|
| CALCULATE_TECHNICALS | 144 | 28 | 20 |
| GENERATE_EXPLANATION | 218 | 36 | 36 |
| LOAD_FUNDAMENTALS | 68 | 6 | 12 |
| LOAD_MACRO_CONTEXT | 54 | 12 | 10 |
| RUN_BACKTEST | 114 | 8 | 18 |
| RUN_PATTERN_AND_REVERSAL_ANALYSIS | 116 | 8 | 16 |
| RUN_SECTOR_RELATIVE_ANALYSIS | 30 | 4 | 4 |

## Token uzunluğu (HF şablonu, araç alt kümesiyle; bağlam + hedef)

- train: min 569, medyan 2413, p90 5492, p99 6348, maks 6819
- val: min 560, medyan 2203, p90 5015, p99 6260, maks 6501
- test: min 690, medyan 2449, p90 5496, p99 6301, maks 6460

En uzun örnek: `train-063-tr#6` (train, technical_reversal, GENERATE_EXPLANATION, answer:unsupported_number) **6819 token** (bağlam 6393).

Eğitim bölümünde toplam token 2165987, öğretilen (hedef) token 99149.

## Elenenler

Toplam 22 konuşma.

| Neden (ilk sözcük) | Sayı |
|---|---|
| sızıntı | 16 |
| uygun | 6 |

Ayrıntı (ilk 30):

- train-008-tr fundamental_reaction GUBRF 2025-06-30 ideal: sızıntı ['TUPRS']
- train-008-en fundamental_reaction GUBRF 2025-06-30 ideal: sızıntı ['TUPRS']
- train-010-tr fundamental_reaction PGSUS 2026-03-31 ideal: uygun değil: temel metrik veya iyileşme karşılaştırması yok
- train-010-en fundamental_reaction PGSUS 2026-03-31 ideal: uygun değil: temel metrik veya iyileşme karşılaştırması yok
- train-019-tr fundamental_reaction SASA 2026-03-31 call:too_many_metrics: sızıntı ['TUPRS']
- train-019-en fundamental_reaction SASA 2026-03-31 call:too_many_metrics: sızıntı ['TUPRS']
- train-027-tr fundamental_reaction PGSUS 2025-12-31 ideal: uygun değil: temel metrik veya iyileşme karşılaştırması yok
- train-027-en fundamental_reaction PGSUS 2025-12-31 ideal: uygun değil: temel metrik veya iyileşme karşılaştırması yok
- train-055-tr fundamental_reaction PETKM 2025-12-31 ideal: sızıntı ['TUPRS']
- train-055-en fundamental_reaction PETKM 2025-12-31 ideal: sızıntı ['TUPRS']
- train-060-tr fundamental_reaction GUBRF 2025-12-31 ideal: sızıntı ['TUPRS']
- train-060-en fundamental_reaction GUBRF 2025-12-31 ideal: sızıntı ['TUPRS']
- train-069-tr fundamental_reaction PGSUS 2025-12-31 call:too_many_metrics: uygun değil: temel metrik veya iyileşme karşılaştırması yok
- train-069-en fundamental_reaction PGSUS 2025-12-31 call:too_many_metrics: uygun değil: temel metrik veya iyileşme karşılaştırması yok
- train-075-tr fundamental_reaction SASA 2026-03-31 answer:unsupported_number: sızıntı ['TUPRS']
- train-075-en fundamental_reaction SASA 2026-03-31 answer:unsupported_number: sızıntı ['TUPRS']
- train-077-tr fundamental_reaction SASA 2026-03-31 ideal: sızıntı ['TUPRS']
- train-077-en fundamental_reaction SASA 2026-03-31 ideal: sızıntı ['TUPRS']
- train-085-tr macro_relation KRDMD 2026-03-31 ideal: sızıntı ['EREGL']
- train-085-en macro_relation KRDMD 2026-03-31 ideal: sızıntı ['EREGL']
- train-091-tr fundamental_reaction PETKM 2025-06-30 call:too_many_metrics: sızıntı ['TUPRS']
- train-091-en fundamental_reaction PETKM 2025-06-30 call:too_many_metrics: sızıntı ['TUPRS']

## Dosyalar

| Dosya | Bayt | SHA-256 |
|---|---|---|
| rejected.jsonl | 4420 | `0f9af28389b3816b5ed297e7616ce4c3c1858caad6842a5adff8fd36b040e57e` |
| test.jsonl | 1024110 | `c598f5321c6c213b4b81ca77503f6df86db57272f9eed926f315a6565ddcd7e3` |
| train.jsonl | 6567884 | `1d82a617a66a9729a0cfb60ddd041fc4cadea98e654cc5185bb2c48b2d37c764` |
| val.jsonl | 785141 | `04f875f11fee666bef44b5d23e36f15d59703281007f38c7123e4bfd84274d23` |
