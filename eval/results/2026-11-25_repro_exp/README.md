# Tekrarlanabilirlik deneyi (2026-11-25)

Soru: base_v3'te iki tekrarda çağrılar ve etiket aynı, cevap metni çoğunlukla farklıydı
(temperature 0, seed 42). Cevap turunda (GENERATE_EXPLANATION) `top_k 1` ve önbelleksiz istek
(cevaptan önce model boşaltılır, keep_alive 0) metin eşleşmesini değiştiriyor mu?

Kurulum: S1, S4, S5 × TR/EN × D × 2 tekrar; harness_fmt_v1, genişletilmiş tekrar politikası
(ad9b9d2), num_ctx 16384. Üç koşul aynı kodla art arda: `base` (seçenek yok), `topk1`
(`--answer-top-k 1`), `topk1_fresh` (`--answer-top-k 1 --fresh-answer`). Raporlar alt klasörlerde.

| Koşul | Aynı çağrılar | Aynı etiket | Aynı sayı kümesi | Aynı cevap metni | Süre (S1 ort., s) |
|---|---|---|---|---|---|
| base | 5/6 | 5/6 | 2/6 | 1/6 | 27,5 / 36,7 |
| topk1 | 6/6 | 6/6 | 6/6 | 6/6 | 21,6 / 33,3 |
| topk1_fresh | 6/6 | 6/6 | 6/6 | 6/6 | 36,2 / 40,1 |

Kalite (etiket kabul, desteksiz sayı, tamlık, temel parametre) koşullar arasında aynı aralıkta:
TR etiket kabul 4/6 her koşulda, EN 6/6; desteksiz sayı 0; tamlık TR 0,20–0,23, EN 0,31.

**Sonuç:** cevap turunda `top_k 1` metni tekrarlanabilir kılıyor (6/6); önbelleksiz istek ek kazanç
sağlamıyor, yalnız yavaşlatıyor. base'deki tek çağrı farkı (S1-en, S5-en) araç turlarında; deney
yalnız cevap turunu değiştirdi. **Öneri (karar bekliyor):** tüm turlarda `top_k 1` (açgözlü
çözümleme) varsayılan olsun; base_v4 karşılaştırma için base_v3 ayarlarıyla koşuldu.
