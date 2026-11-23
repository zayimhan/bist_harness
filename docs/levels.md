# Destek ve direnç (`find_support_resistance`)

Araç: `src/bist/tools/levels.py`. Hesap: `bist.analytics.levels` (saf). PDF §22: girdi "OHLCV,
tolerance", çıktı "levels, zones, touch count, strength".

## Parametreler

| Parametre | Değerler | Varsayılan |
|---|---|---|
| `ticker` | Evren hissesi | — |
| `window` | `6m` (126), `1y` (252), `2y` (504 işlem günü) | `1y` |
| `as_of` | Analiz tarihi | `2026-09-10` |
| `tolerance_atr` | Küme toleransı, ATR(14) katı. **Gelişmiş:** sunucu kabul eder, modelin şemasında yoktur | `0.5` |

## Tanımlar (sabit)

- **Pivot:** high (low), [t−5, t+5] penceresindeki en yüksek (en düşük) değerdir. Pivot dipler
  destek, pivot tepeler direnç dokunuşudur (dokunuş anındaki rol).
- **Tolerans:** 0,5 × ATR(14). ATR, `as_of`'taki değerdir.
- **Küme:** pivotlar fiyata göre sıralanır. Pivot, kümenin **ortalamasına** tolerans içindeyse
  kümeye girer, değilse yeni küme açar. Zincirleme (en yakın komşuya) katılım seviyeyi
  kaydırırdı; taslakta THYAO'nun 2 yıllık penceresinde 39 dokunuşlu tek bir küme oluşmuştu.
- **Seviye:** en az 2 dokunuşlu kümenin ortalaması.
- **Dokunuş = kümeye giren pivot.** Pivot olmayan yakın günler (seviyeye yaklaşıp dönmeyen veya
  pencerenin en ucu olmayan günler) sayılmaz.
- **Güç (işaretli):** dokunuştan sonraki 5 günlük kapanış getirisi. Destek dokunuşunda
  (pivot dip) getiri, direnç dokunuşunda (pivot tepe) getirinin eksisi. **Pozitif = seviye
  çalıştı.** Ortalamanın yanında `strength_n` (ufku `as_of`'ta tamamlanmış dokunuş sayısı)
  verilir. Görünen seviyelerden birinde `strength_n` < 3 ise `LOW_SAMPLE`.
- **Rol değişimi:** kırılmış eski bir destek artık fiyatın üstündeyse direnç olarak gösterilir.
  Rol `as_of` kapanışına göre belirlenir; fiyatın altındakiler destek, üstündekiler direnç.
- **Çıktı:** fiyata en yakın 3 destek ve 3 direnç (seviye, dokunuş, son dokunuş, fiyata uzaklık %,
  güç ve n). Tüm seviyeler ve dokunuş tarihleri tam zarftadır (`all_levels`, `touch_dates`).

## Point-in-time

- **Pivotun sağ penceresi `as_of`'ta kesilir:** son 5 gün pivot olamaz, yani pivot ancak 5 gün
  sonra onaylanır. Seviyeler gelecekteki tepe ve diplerden etkilenmez. Test: `as_of`'tan sonraki
  satırlar silinmiş veriyle sonuç birebir aynı.
- **Fiyat esası:** seviyeler TL cinsindendir. `adj_close` analiz tarihinde bazlıdır; `as_of`'tan
  sonraki temettüler geçmiş tüm seviyeleri aynı oranla ölçekler (look-ahead). Bu yüzden seri
  `as_of`'taki gerçek kapanışa yeniden bazlanır: `load_prices(..., rebase_at=as_of)`
  (`adj_close[as_of] = close[as_of]`). High, low ve open aynı `adj_close / close` oranıyla
  düzeltilir (`adjusted_ohlc`). Yalnız `as_of`'a kadarki temettü ve bölünmeler seriye yansır.
  `rebase_at` datastore'dadır; fiyat seviyesi kullanan başka araçlar da kullanabilir.
- Test (gerçek veri): TUPRS 16.03.2026'da 10,38 TL temettü dağıttı. `as_of` = 13.03.2026
  seviyeleri, ham dosya `as_of`'ta kesilmiş haliyle aynıdır. Fiyat (`close`), o günkü gerçek
  kapanıştır. Bazlama olmasaydı `adj_close` kapanışın %97'sinin altında kalırdı.

## `detect_reversal_events` ile ilişki

- `detect_reversal_events` **hareketli** seviyelerle çalışır (Bollinger bandı, KAMA, Ichimoku
  bulutu, Supertrend). Dokunuş bandın veya çizginin kesilmesidir.
- `find_support_resistance` geçmiş dönüş noktalarından **sabit yatay** seviyeler çıkarır.
  Dokunuş bir pivottur.
- Dokunuş tanımları farklı olduğu için ortak tutulmaz. Ortak olan olay sonrası getiri hesabıdır:
  güç `analytics.events.forward_outcomes` ile hesaplanır (aynı ufuk ve tamamlanma kuralı).

## Model görünümü

Tarih, kapanış, pencere, ATR, tolerans (%), seviye sayısı ve en yakın 3 destek ve 3 direnç
(dokunuş tarihleri hariç). Ölçüm: EREGL 1y 299, THYAO 2y 325, SASA 2y 357 token.

## Elle doğrulama

EREGL, 1y, `as_of` = 10.09.2026, kapanış 38,98, tolerans %1,65:
- Destek 36,28: dokunuşlar 12.08.2026 (low 36,24) ve 03.09.2026 (low 36,32). Fiyat dosyasında
  ikisi de ±5 günün en düşük low değeridir.
  - 12.08 için pencere 05.08–19.08.
  - 03.09 için pencere 27.08–10.09; sağ pencere tam `as_of`'ta tamamlanır.
- Ortalama (36,24 + 36,32) / 2 = 36,28, fiyata uzaklık −%6,93.
