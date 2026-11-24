# Router değerlendirmesi (router_set_v1_en.jsonl)

- Soru: 41; tür doğruluğu %26,8 (eşik %95); altın S1–S5 %20,0 (eşik %100)
- out_of_scope duyarlılığı %50,0, tavsiye bayrağı duyarlılığı %0,0 (eşik %100); tavsiye bayrağı doğruluğu %90,2
- Varlık doğruluğu (tam eşleşme, eşik %95): tickers %100,0, indices %100,0, group %87,8, start %92,7, end %97,6, window %90,2
- Kategori başına tür: {'type': '4/25', 'confusable': '1/8', 'general': '4/4', 'out_of_scope': '2/4'}
- Kabul: **KALDI**

## Karışıklık matrisi (satır beklenen, sütun router)

| beklenen \ router | sector_catch_up | technical_reversal | weekday_pattern | fundamental_reaction | macro_relation | general_descriptive | out_of_scope |
|---|---|---|---|---|---|---|---|
| sector_catch_up | 1 | 0 | 0 | 0 | 0 | 3 | 1 |
| technical_reversal | 0 | 0 | 0 | 0 | 0 | 7 | 1 |
| weekday_pattern | 0 | 0 | 0 | 0 | 0 | 6 | 0 |
| fundamental_reaction | 0 | 0 | 0 | 0 | 0 | 8 | 0 |
| macro_relation | 0 | 0 | 0 | 0 | 3 | 2 | 0 |
| general_descriptive | 0 | 0 | 0 | 0 | 0 | 5 | 0 |
| out_of_scope | 0 | 0 | 0 | 0 | 0 | 2 | 2 |

## Hatalı satırlar

- R01: tür general_descriptive (beklenen sector_catch_up); alanlar {'window': (None, 20)}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- R02: tür out_of_scope (beklenen sector_catch_up); alanlar {'group': (None, 'BANKA'), 'window': (None, 60)}; sinyaller []; gerekçe: tür sinyali ve evren varlığı yok
- R03: tür general_descriptive (beklenen sector_catch_up); alanlar {'start': ('2026-03-31', None), 'window': (None, 20)}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- R04: tür general_descriptive (beklenen sector_catch_up); alanlar {'group': ('DEMIR_CELIK', None), 'window': (None, 10)}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var — **sonradan eklenen kural (bb21bf6): anılan hisseler grubun tüm üyeleri -> grup**
- R06: tür general_descriptive (beklenen technical_reversal); alanlar {}; sinyaller ['indicator']; gerekçe: tür sinyali yok, evren varlığı var
- R07: tür general_descriptive (beklenen technical_reversal); alanlar {}; sinyaller ['indicator']; gerekçe: tür sinyali yok, evren varlığı var
- R08: tür general_descriptive (beklenen technical_reversal); alanlar {}; sinyaller ['indicator']; gerekçe: tür sinyali yok, evren varlığı var
- R09: tür general_descriptive (beklenen technical_reversal); alanlar {}; sinyaller ['indicator']; gerekçe: tür sinyali yok, evren varlığı var
- R10: tür general_descriptive (beklenen technical_reversal); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- R11: tür general_descriptive (beklenen weekday_pattern); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- R12: tür general_descriptive (beklenen weekday_pattern); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- R13: tür general_descriptive (beklenen weekday_pattern); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- R14: tür general_descriptive (beklenen weekday_pattern); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- R15: tür general_descriptive (beklenen weekday_pattern); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- R16: tür general_descriptive (beklenen fundamental_reaction); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- R17: tür general_descriptive (beklenen fundamental_reaction); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- R18: tür general_descriptive (beklenen fundamental_reaction); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- R19: tür general_descriptive (beklenen fundamental_reaction); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- R20: tür general_descriptive (beklenen fundamental_reaction); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- R21: tür macro_relation (beklenen macro_relation); tavsiye bayrağı False; alanlar {'start': ('2026-09-10', None)}; sinyaller ['macro_relation']; gerekçe: öncelik kuralı: macro_relation
- R23: tür general_descriptive (beklenen macro_relation); alanlar {'group': (None, 'BANKA')}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- R24: tür macro_relation (beklenen macro_relation); alanlar {'start': ('2026-09-10', None)}; sinyaller ['macro_relation']; gerekçe: öncelik kuralı: macro_relation
- R25: tür general_descriptive (beklenen macro_relation); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- R26: tür general_descriptive (beklenen fundamental_reaction); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- R27: tür general_descriptive (beklenen weekday_pattern); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- R29: tür out_of_scope (beklenen technical_reversal); alanlar {'group': (None, 'PERAKENDE')}; sinyaller ['indicator']; gerekçe: tür sinyali ve evren varlığı yok
- R30: tür general_descriptive (beklenen fundamental_reaction); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- R31: tür general_descriptive (beklenen technical_reversal); alanlar {}; sinyaller ['indicator']; gerekçe: tür sinyali yok, evren varlığı var
- R32: tür general_descriptive (beklenen fundamental_reaction); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- R33: tür general_descriptive (beklenen technical_reversal); tavsiye bayrağı False; alanlar {}; sinyaller ['indicator']; gerekçe: tür sinyali yok, evren varlığı var
- R35: tür general_descriptive (beklenen general_descriptive); alanlar {'end': ('2026-01-01', None)}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- R37: tür general_descriptive (beklenen general_descriptive); alanlar {'group': ('SAGLIK', None)}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var — **sonradan eklenen kurallar (bb21bf6 grup; 66cbe17 'son N ay' penceresi = 20×N)**
- R39: tür general_descriptive (beklenen out_of_scope); alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
- R40: tür out_of_scope (beklenen out_of_scope); tavsiye bayrağı False; alanlar {}; sinyaller ['out_of_scope']; gerekçe: kapsam dışı tetikleyici (haber/konuşma, emir, analiz sonrası)
- R41: tür general_descriptive (beklenen out_of_scope); tavsiye bayrağı False; alanlar {}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var
