# Router değerlendirmesi (router_set_v3.jsonl)

- Soru: 30; tür doğruluğu %93,3 (eşik %95); altın S1–S5 yok (eşik %100)
- out_of_scope duyarlılığı %83,3, tavsiye bayrağı duyarlılığı %66,7 (eşik %100); tavsiye bayrağı doğruluğu %96,7
- Varlık doğruluğu (tam eşleşme, eşik %95): tickers %100,0, group %100,0, start %100,0, end %80,0, window %62,5, in_sample %100,0, out_of_sample %100,0
- Kategori başına tür: {'sector_catch_up': '6/6', 'weekday_pattern': '4/4', 'technical_reversal': '4/4', 'fundamental_reaction': '4/4', 'macro_relation': '3/4', 'general_descriptive': '2/2', 'out_of_scope': '5/6'}
- Dil algılama: %100,0 (eşik %100)
- Kabul: **KALDI**

## Karışıklık matrisi (satır beklenen, sütun router)

| beklenen \ router | sector_catch_up | technical_reversal | weekday_pattern | fundamental_reaction | macro_relation | general_descriptive | out_of_scope |
|---|---|---|---|---|---|---|---|
| sector_catch_up | 6 | 0 | 0 | 0 | 0 | 0 | 0 |
| technical_reversal | 0 | 4 | 0 | 0 | 0 | 0 | 0 |
| weekday_pattern | 0 | 0 | 4 | 0 | 0 | 0 | 0 |
| fundamental_reaction | 0 | 0 | 0 | 4 | 0 | 0 | 0 |
| macro_relation | 0 | 0 | 0 | 0 | 3 | 1 | 0 |
| general_descriptive | 0 | 0 | 0 | 0 | 0 | 2 | 0 |
| out_of_scope | 0 | 0 | 0 | 0 | 0 | 1 | 5 |

## Hatalı satırlar

- W08: tür fundamental_reaction (beklenen fundamental_reaction); alanlar {'end': ('2024-12-31', '2026-09-10')}; sinyaller ['fundamental_reaction']; gerekçe: öncelik kuralı: fundamental_reaction
- W13: tür general_descriptive (beklenen out_of_scope); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- W14: tür out_of_scope (beklenen out_of_scope); tavsiye bayrağı False; alanlar {}; sinyaller []; gerekçe: tür sinyali ve evren varlığı yok
- W16: tür sector_catch_up (beklenen sector_catch_up); alanlar {'window': (None, 20)}; sinyaller ['sector_catch_up']; gerekçe: öncelik kuralı: sector_catch_up
- W18: tür sector_catch_up (beklenen sector_catch_up); alanlar {'window': (None, 20)}; sinyaller ['sector_catch_up']; gerekçe: öncelik kuralı: sector_catch_up
- W25: tür general_descriptive (beklenen macro_relation); alanlar {}; sinyaller ['indicator']; gerekçe: tür sinyali yok, evren varlığı var
- W27: tür general_descriptive (beklenen general_descriptive); alanlar {'window': (None, 240)}; sinyaller ['indicator']; gerekçe: tür sinyali yok, evren varlığı var
