# Router değerlendirmesi (router_set_split_v1.jsonl)

- Soru: 12; tür doğruluğu %100,0 (eşik %95); altın S1–S5 yok (eşik %100)
- out_of_scope duyarlılığı yok, tavsiye bayrağı duyarlılığı %100,0 (eşik %100); tavsiye bayrağı doğruluğu %100,0
- Varlık doğruluğu (tam eşleşme, eşik %95): in_sample %66,7, out_of_sample %66,7
- Kategori başına tür: {'split': '12/12'}
- Dil algılama: %100,0 (eşik %100)
- Kabul: **KALDI**

## Karışıklık matrisi (satır beklenen, sütun router)

| beklenen \ router | sector_catch_up | technical_reversal | weekday_pattern | fundamental_reaction | macro_relation | general_descriptive | out_of_scope |
|---|---|---|---|---|---|---|---|
| sector_catch_up | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| technical_reversal | 0 | 1 | 0 | 0 | 0 | 0 | 0 |
| weekday_pattern | 0 | 0 | 8 | 0 | 0 | 0 | 0 |
| fundamental_reaction | 0 | 0 | 0 | 1 | 0 | 0 | 0 |
| macro_relation | 0 | 0 | 0 | 0 | 2 | 0 | 0 |
| general_descriptive | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| out_of_scope | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

## Hatalı satırlar

- R11-tr: tür weekday_pattern (beklenen weekday_pattern); alanlar {'in_sample': (None, {'start': '2024-01-01', 'end': '2025-12-31'}), 'out_of_sample': (None, {'start': '2026-01-01', 'end': '2026-09-10'})}; sinyaller ['weekday_pattern']; gerekçe: öncelik kuralı: weekday_pattern
- R11-en: tür weekday_pattern (beklenen weekday_pattern); alanlar {'in_sample': (None, {'start': '2024-01-01', 'end': '2025-12-31'}), 'out_of_sample': (None, {'start': '2026-01-01', 'end': '2026-09-10'})}; sinyaller ['weekday_pattern']; gerekçe: öncelik kuralı: weekday_pattern
- R14-tr: tür weekday_pattern (beklenen weekday_pattern); alanlar {'in_sample': (None, {'start': '2024-01-01', 'end': '2025-12-31'}), 'out_of_sample': (None, {'start': '2026-01-01', 'end': '2026-09-10'})}; sinyaller ['weekday_pattern']; gerekçe: öncelik kuralı: weekday_pattern
- R14-en: tür weekday_pattern (beklenen weekday_pattern); alanlar {'in_sample': (None, {'start': '2024-01-01', 'end': '2025-12-31'}), 'out_of_sample': (None, {'start': '2026-01-01', 'end': '2026-09-10'})}; sinyaller ['weekday_pattern']; gerekçe: öncelik kuralı: weekday_pattern
