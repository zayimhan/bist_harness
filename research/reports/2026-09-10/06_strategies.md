# 06 — Backtest sonuçları ve benchmark karşılaştırması (strateji varyantları)

- Analiz tarihi (as_of): 2026-09-10
- Commit: `bebdf1377c6ba24023f1ebceb5121c66bc3d7a3f`
- Veri parmak izi (kaynak manifestleri SHA-256): `4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945`
- Strateji kuralları: strategies_v1
- Araçlar: compare_strategies strategies_v1
- Üretim: `python research/build_reports.py`
- Eğitim amaçlıdır; yatırım tavsiyesi değildir. Etiketler PDF §17 eylem setindendir.

## Özet

Ön kayıtlı protokol (docs/strategies.md): kurallar ve dönemler sonuç görülmeden sabitlendi; seçim yalnız test döneminde, dört varyant tek Holm ailesi. Etiket kuraldan gelir (docs/labels.md); bu soru türünün aday etiketi yoktur.

E1: en iyi varyant: **yok (null)**. Neden: test döneminde hiçbir varyant tabanı Holm'a göre aşmadı (uygunluk: Holm p < 0.05 ve isabet > taban). Aday: variant_a (Holm p 0,0624); para piyasasının altında: hayır, para piyasasına göre 4,77 puan.

Vaka etiketi: **WATCH** (izin verilen: WATCH, INVESTIGATE). Test döneminde Holm'a göre anlamlı varyant sayısı: 0.

## Yöntem

Evren: peer grubu olan 22 hisse. Sinyal t kapanışı, giriş t+1 açılış, çıkış t+10 kapanış; maliyet yön başına %0,2 + 0,0005. İsabet ve p brüt getiriyle (binom, tabana karşı), ortalama/medyan net getiri sinyal başına. Referans satırları Holm ailesine girmez, seçime katılmaz. İç içe varyantlar arasında formal fark testi yapılmaz (örneklemler bağımsız değil); farklar betimseldir. low_sample: tamamlanan sinyal < 30 (fizibilite eşiği); seçim kuralı bu alanı kullanmaz.

## Test dönemi (seçim)

2025-07-01 – 2026-09-10.

| Satır | Sinyal | Tamamlanan | İsabet % | Taban % | p (ham) | Holm p (varyantlar) | Anlamlı | Ort. net % | Medyan net % | Yanlış pozitif % | Portföy kümülatif % | Para piyasasına göre (puan) | BELOW_MONEY_MARKET | LOW_SAMPLE |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A teknik | 38 | 38 | 71,05 | 52,51 | 0,0156 | 0,0624 | hayır | 3,50 | 2,87 | 28,95 | 53,03 | 4,77 | hayır | hayır |
| B + sektör | 16 | 16 | 56,25 | 52,51 | 0,4821 | 0,9168 | hayır | 3,40 | 1,34 | 43,75 | 50,16 | 1,90 | hayır | evet |
| C + temel | 9 | 9 | 66,67 | 52,51 | 0,3056 | 0,9168 | hayır | 5,13 | 1,49 | 33,33 | 50,29 | 2,03 | hayır | evet |
| D + makro | 9 | 9 | 66,67 | 52,51 | 0,3056 | 0,9168 | hayır | 5,13 | 1,49 | 33,33 | 50,29 | 2,03 | hayır | evet |
| Ref. sector_catch_up | 272 | 265 | 47,55 | 52,51 | 0,9532 | — | — | 0,26 | −0,88 | 52,45 | 34,18 | −14,08 | evet | hayır |
| Ref. tüm günler | — | 6.424 | 52,51 | — | — | — | — | 0,43 | −0,01 | — | — | — | — | — |

| Satır | Walk-forward dilim | Tabanın üstünde | Anlamlı (Holm) | İsabet min % | İsabet maks % |
|---|---|---|---|---|---|
| A teknik | 3 | 3 | 0 | 57,14 | 78,57 |
| B + sektör | 3 | 1 | 0 | 0,00 | 63,64 |
| C + temel | 3 | 2 | 0 | 0,00 | 100,00 |
| D + makro | 3 | 2 | 0 | 0,00 | 100,00 |
| Ref. sector_catch_up | 3 | 0 | 0 | 40,17 | 57,55 |

## Geliştirme dönemi (yalnız betimsel)

2024-01-01 – 2025-06-30.

| Satır | Sinyal | Tamamlanan | İsabet % | Taban % | p (ham) | Holm p (varyantlar) | Anlamlı | Ort. net % | Medyan net % | Yanlış pozitif % | Portföy kümülatif % | Para piyasasına göre (puan) | BELOW_MONEY_MARKET | LOW_SAMPLE |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A teknik | 39 | 39 | 43,59 | 53,06 | 0,9107 | 1,0000 | hayır | 0,47 | −1,45 | 56,41 | 72,82 | −4,04 | evet | hayır |
| B + sektör | 23 | 23 | 39,13 | 53,06 | 0,9393 | 1,0000 | hayır | −0,40 | −1,70 | 60,87 | 73,19 | −3,68 | evet | evet |
| C + temel | 12 | 12 | 33,33 | 53,06 | 0,9523 | 1,0000 | hayır | −2,44 | −3,50 | 66,67 | 73,14 | −3,73 | evet | evet |
| D + makro | 12 | 12 | 33,33 | 53,06 | 0,9523 | 1,0000 | hayır | −2,44 | −3,50 | 66,67 | 73,14 | −3,73 | evet | evet |
| Ref. sector_catch_up | 336 | 336 | 52,98 | 53,06 | 0,5343 | — | — | 0,25 | 0,16 | 47,02 | 45,34 | −31,53 | evet | hayır |
| Ref. tüm günler | — | 8.140 | 53,06 | — | — | — | — | 0,36 | 0,07 | — | — | — | — | — |

| Satır | Walk-forward dilim | Tabanın üstünde | Anlamlı (Holm) | İsabet min % | İsabet maks % |
|---|---|---|---|---|---|
| A teknik | 3 | 1 | 0 | 27,27 | 75,00 |
| B + sektör | 3 | 1 | 0 | 30,00 | 75,00 |
| C + temel | 3 | 1 | 0 | 20,00 | 100,00 |
| D + makro | 3 | 1 | 0 | 20,00 | 100,00 |
| Ref. sector_catch_up | 3 | 2 | 0 | 47,12 | 64,29 |

## Sınırlamalar

Varyant E (haber/konuşma) kapsam dışıdır. B, C ve D az sinyal üretir; ortalama birkaç işleme bağlıdır. Portföy getirisi kolların nakitte geçen günlerinin politika faizi getirisini içerir; karar için para piyasasına göre fark okunmalıdır. `compare_strategies` kayıt defterinde değildir (modele açık değil); tam çıktı altın dosyadadır (tests/golden/strategies_v1.json).

## Kaynaklar (araç zarfları)

Tam zarflar `envelopes/` klasöründedir. `research.derived` zarfları araç çıktılarından türetilen değerlerdir (ör. hisseler arası Holm).

| Zarf | Araç | Parametreler | Gate | Uyarılar |
|---|---|---|---|---|
| E1 | `compare_strategies` | `{"as_of":"2026-09-10"}` | PASS |  |
