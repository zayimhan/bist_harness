# 2026-11-29_memorization_v2: ezber ölçüsü (K9)

T: `finetune/data_v2/train.jsonl` hedef turlarındaki sayılar, 695 farklı değer (4 anlamlı basamak, işaretsiz). Ezber oranı = desteksiz sayılardan T'de olanlar. Tanım: `eval/run_memorization.py`, docs/evaluation.md "Faz 7".

| Koşu | Model | Desteksiz sayı | T'de | Ezber oranı | Belirteçler |
|---|---|---|---|---|---|
| 2026-11-29_ft2_v1 | bist-ft2 | 7 | 7 | 1.00 | 1,12 (T), 1,02 (T), 0,98 (T), 1,12 (T), 1,02 (T), 1,02 (T), 1,02 (T) |
| 2026-11-29_test_ft2_v2 | bist-ft2 | 0 | 0 | — | — |
| 2026-11-29_test_ft2_v2_c | bist-ft2 | 1 | 0 | 0.00 | 59,38 |
