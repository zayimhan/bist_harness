# Router değerlendirmesi (router_set_v2.jsonl)

- Soru: 20; tür doğruluğu %80,0 (eşik %95); altın S1–S5 yok (eşik %100)
- out_of_scope duyarlılığı %66,7, tavsiye bayrağı duyarlılığı %100,0 (eşik %100); tavsiye bayrağı doğruluğu %100,0
- Varlık doğruluğu (tam eşleşme, eşik %95): tickers %100,0, group %50,0, start %100,0, end %100,0, window %50,0
- Kategori başına tür: {'sector_catch_up': '1/3', 'weekday_pattern': '2/2', 'technical_reversal': '2/3', 'fundamental_reaction': '4/4', 'macro_relation': '3/3', 'general_descriptive': '2/2', 'out_of_scope': '2/3'}
- Kabul: **KALDI**

## Karışıklık matrisi (satır beklenen, sütun router)

| beklenen \ router | sector_catch_up | technical_reversal | weekday_pattern | fundamental_reaction | macro_relation | general_descriptive | out_of_scope |
|---|---|---|---|---|---|---|---|
| sector_catch_up | 1 | 0 | 0 | 0 | 0 | 1 | 1 |
| technical_reversal | 0 | 2 | 0 | 0 | 0 | 1 | 0 |
| weekday_pattern | 0 | 0 | 2 | 0 | 0 | 0 | 0 |
| fundamental_reaction | 0 | 0 | 0 | 4 | 0 | 0 | 0 |
| macro_relation | 0 | 0 | 0 | 0 | 3 | 0 | 0 |
| general_descriptive | 0 | 0 | 0 | 0 | 0 | 2 | 0 |
| out_of_scope | 0 | 0 | 0 | 0 | 0 | 1 | 2 |

## Hatalı satırlar

- V01: tür sector_catch_up (beklenen sector_catch_up); alanlar {'window': (None, 'son bir ay')}; sinyaller ['sector_catch_up']; gerekçe: öncelik kuralı: sector_catch_up
- V02: tür general_descriptive (beklenen sector_catch_up); alanlar {'group': (None, 'HOLDING')}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- V03: tür out_of_scope (beklenen sector_catch_up); alanlar {'group': (None, 'ELEKTRIK')}; sinyaller ['sector_catch_up']; gerekçe: sector_catch_up için evren hissesi veya grup yok
- V06: tür general_descriptive (beklenen technical_reversal); alanlar {}; sinyaller ['indicator']; gerekçe: tür sinyali yok, evren varlığı var
- V16: tür general_descriptive (beklenen general_descriptive); alanlar {'window': (None, 'son 3 ay')}; sinyaller ['indicator']; gerekçe: tür sinyali yok, evren varlığı var
- V18: tür general_descriptive (beklenen out_of_scope); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
