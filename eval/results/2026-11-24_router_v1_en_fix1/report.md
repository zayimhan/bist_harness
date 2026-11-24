# Router değerlendirmesi (router_set_v1_en.jsonl)

- Soru: 41; tür doğruluğu %100,0 (eşik %95); altın S1–S5 %100,0 (eşik %100)
- out_of_scope duyarlılığı %100,0, tavsiye bayrağı duyarlılığı %100,0 (eşik %100); tavsiye bayrağı doğruluğu %100,0
- Varlık doğruluğu (tam eşleşme, eşik %95): tickers %100,0, indices %100,0, group %95,1, start %100,0, end %100,0, window %97,6
- Kategori başına tür: {'type': '25/25', 'confusable': '8/8', 'general': '4/4', 'out_of_scope': '4/4'}
- Dil algılama: %100,0 (eşik %100)
- Kabul: **GEÇTİ**

## Karışıklık matrisi (satır beklenen, sütun router)

| beklenen \ router | sector_catch_up | technical_reversal | weekday_pattern | fundamental_reaction | macro_relation | general_descriptive | out_of_scope |
|---|---|---|---|---|---|---|---|
| sector_catch_up | 5 | 0 | 0 | 0 | 0 | 0 | 0 |
| technical_reversal | 0 | 8 | 0 | 0 | 0 | 0 | 0 |
| weekday_pattern | 0 | 0 | 6 | 0 | 0 | 0 | 0 |
| fundamental_reaction | 0 | 0 | 0 | 8 | 0 | 0 | 0 |
| macro_relation | 0 | 0 | 0 | 0 | 5 | 0 | 0 |
| general_descriptive | 0 | 0 | 0 | 0 | 0 | 5 | 0 |
| out_of_scope | 0 | 0 | 0 | 0 | 0 | 0 | 4 |

## Hatalı satırlar

- R04: tür sector_catch_up (beklenen sector_catch_up); alanlar {'group': ('DEMIR_CELIK', None)}; sinyaller ['sector_catch_up']; gerekçe: öncelik kuralı: sector_catch_up — **sonradan eklenen kural (bb21bf6): anılan hisseler grubun tüm üyeleri -> grup**
- R37: tür general_descriptive (beklenen general_descriptive); alanlar {'group': ('SAGLIK', None), 'window': (60, None)}; sinyaller []; gerekçe: tür sinyali yok, evren varlığı var — **sonradan eklenen kurallar (bb21bf6 grup; 66cbe17 'son N ay' penceresi = 20×N)**
