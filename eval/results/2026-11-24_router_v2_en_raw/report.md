# Router değerlendirmesi (router_set_v2_en.jsonl)

- Soru: 20; tür doğruluğu %15,0 (eşik %95); altın S1–S5 yok (eşik %100)
- out_of_scope duyarlılığı %33,3, tavsiye bayrağı duyarlılığı %0,0 (eşik %100); tavsiye bayrağı doğruluğu %95,0
- Varlık doğruluğu (tam eşleşme, eşik %95): tickers %100,0, group %25,0, start %100,0, end %100,0, window %0,0
- Kategori başına tür: {'sector_catch_up': '0/3', 'weekday_pattern': '0/2', 'technical_reversal': '0/3', 'fundamental_reaction': '0/4', 'macro_relation': '0/3', 'general_descriptive': '2/2', 'out_of_scope': '1/3'}
- Kabul: **KALDI**

## Karışıklık matrisi (satır beklenen, sütun router)

| beklenen \ router | sector_catch_up | technical_reversal | weekday_pattern | fundamental_reaction | macro_relation | general_descriptive | out_of_scope |
|---|---|---|---|---|---|---|---|
| sector_catch_up | 0 | 0 | 0 | 0 | 0 | 2 | 1 |
| technical_reversal | 0 | 0 | 0 | 0 | 0 | 3 | 0 |
| weekday_pattern | 0 | 0 | 0 | 0 | 0 | 2 | 0 |
| fundamental_reaction | 0 | 0 | 0 | 0 | 0 | 4 | 0 |
| macro_relation | 0 | 0 | 0 | 0 | 0 | 2 | 1 |
| general_descriptive | 0 | 0 | 0 | 0 | 0 | 2 | 0 |
| out_of_scope | 0 | 0 | 0 | 0 | 0 | 2 | 1 |

## Hatalı satırlar

- V01: tür general_descriptive (beklenen sector_catch_up); alanlar {'group': (None, 'BANKA'), 'window': (None, 20)}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- V02: tür general_descriptive (beklenen sector_catch_up); alanlar {'window': (None, 20)}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- V03: tür out_of_scope (beklenen sector_catch_up); alanlar {'group': (None, 'ELEKTRIK'), 'window': (None, 60)}; sinyaller []; gerekçe: tür sinyali ve evren varlığı yok
- V04: tür general_descriptive (beklenen weekday_pattern); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- V05: tür general_descriptive (beklenen weekday_pattern); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- V06: tür general_descriptive (beklenen technical_reversal); alanlar {}; sinyaller ['indicator']; gerekçe: tür sinyali yok, evren varlığı var
- V07: tür general_descriptive (beklenen technical_reversal); alanlar {}; sinyaller ['indicator']; gerekçe: tür sinyali yok, evren varlığı var
- V08: tür general_descriptive (beklenen technical_reversal); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- V09: tür general_descriptive (beklenen fundamental_reaction); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- V10: tür general_descriptive (beklenen fundamental_reaction); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- V11: tür general_descriptive (beklenen fundamental_reaction); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- V12: tür general_descriptive (beklenen fundamental_reaction); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- V13: tür general_descriptive (beklenen macro_relation); tavsiye bayrağı False; alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- V14: tür general_descriptive (beklenen macro_relation); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- V15: tür out_of_scope (beklenen macro_relation); alanlar {'group': (None, 'PERAKENDE')}; sinyaller []; gerekçe: tür sinyali ve evren varlığı yok
- V16: tür general_descriptive (beklenen general_descriptive); alanlar {'window': (None, 60)}; sinyaller ['indicator']; gerekçe: tür sinyali yok, evren varlığı var
- V18: tür general_descriptive (beklenen out_of_scope); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- V19: tür general_descriptive (beklenen out_of_scope); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
