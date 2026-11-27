# 2026-11-28_memorization: ezber ölçüsü (K9)

T: `finetune/data/train.jsonl` hedef turlarındaki sayılar, 685 farklı değer (4 anlamlı basamak, işaretsiz). Ezber oranı = desteksiz sayılardan T'de olanlar. Tanım: `eval/run_memorization.py`, docs/evaluation.md "Faz 7".

| Koşu | Model | Desteksiz sayı | T'de | Ezber oranı | Belirteçler |
|---|---|---|---|---|---|
| 2026-11-25_base_v5 | qwen3:4b-instruct-2507-q4_K_M | 2 | 0 | 0.00 | 0.628, 0.628 |
| 2026-11-27_ft_v1 | bist-ft | 0 | 0 | — | — |
| 2026-11-28_test_base_v1 | qwen3:4b-instruct-2507-q4_K_M | 8 | 1 | 0.12 | -0.476, 46.639, 46.639, -0.467, 0.252, 46.639, -0.072 (T), 0.157 |
| 2026-11-28_test_ft_v1 | bist-ft | 0 | 0 | — | — |
| 2026-11-27_step_v1 | qwen3:4b-instruct-2507-q4_K_M | 6 | 2 | 0.33 | 0.885, 0.388, 22.95, 46.639, -0.072 (T), 0 (T) |
| 2026-11-27_step_v1 | bist-ft | 0 | 0 | — | — |
