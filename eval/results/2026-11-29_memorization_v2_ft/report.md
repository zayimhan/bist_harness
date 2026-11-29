# 2026-11-29_memorization_v2_ft: ezber ölçüsü (K9)

T: `finetune/data/train.jsonl` hedef turlarındaki sayılar, 685 farklı değer (4 anlamlı basamak, işaretsiz). Ezber oranı = desteksiz sayılardan T'de olanlar. Tanım: `eval/run_memorization.py`, docs/evaluation.md "Faz 7".

| Koşu | Model | Desteksiz sayı | T'de | Ezber oranı | Belirteçler |
|---|---|---|---|---|---|
| 2026-11-29_ft_v3 | bist-ft | 0 | 0 | — | — |
| 2026-11-29_test_ft_v2 | bist-ft | 0 | 0 | — | — |
| 2026-11-29_test_ft_v2_c | bist-ft | 3 | 3 | 1.00 | 13 (T), 13 (T), 12 (T) |
