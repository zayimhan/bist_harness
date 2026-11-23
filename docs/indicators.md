# Teknik indikatörler

- **Hesap:** `bist.analytics.indicators`. Saf fonksiyonlardır, veri okumaz.
- **Araç:** `calculate_indicators` ([tools.md](tools.md)).
- **Varsayılanlar:** Tek yerdedir, `IndicatorParams` / `DEFAULTS`.

## Fiyat tabanı: düzeltilmiş OHLC

Tüm indikatörler düzeltilmiş OHLC ile hesaplanır:

```
k = adj_close / close
open', high', low', close' = open·k, high·k, low·k, close·k
```

**Gerekçe:**
- Temettü hak kullanım günü ham fiyat temettü kadar düşer. Bu ekonomik bir kayıp değildir.
- Ham fiyatla hesaplanan Bollinger, RSI ve Supertrend bu boşluğu düşüş sanır ve sahte sinyal üretir.
  Örnek: ham fiyatla alt banda dokunuş görünür, düzeltilmiş fiyatla görünmez
  (`test_dividend_gap_does_not_touch_band_on_adjusted_prices`).
- Bölünmeler zaten `datastore` düzeltmeleriyle yansıtılır.

Araç, sonuçta hem düzeltilmiş (`close`) hem ham (`close_unadjusted`) kapanışı verir.

## Varsayılanlar ve formüller

| İndikatör | Varsayılan | Formül | İlk değer için gereken gün |
|---|---|---|---|
| SMA | 20, 50 | n günlük basit ortalama | n (en uzun: 50) |
| EMA | 20 | α = 2/(n+1); ilk değer ilk n günün SMA'sı | n |
| RSI | 14, Wilder | Kazanç ve kayıp Wilder ortalaması (α = 1/n, SMA tohumlu); RSI = 100 − 100/(1 + kazanç/kayıp); kayıp 0 ise 100 | n + 1 |
| MACD | 12, 26, 9 | EMA12 − EMA26; sinyal = MACD'nin EMA9'u; histogram = MACD − sinyal | 26 + 9 − 1 = 34 |
| Bollinger | 20, 2σ, ddof=0 | Orta = SMA20; bantlar orta ± 2·σ (popülasyon); %b = (fiyat − alt)/(üst − alt); bant genişliği = (üst − alt)/orta | 20 |
| ATR | 14, Wilder | Gerçek aralık = max(H−L, \|H−Cₜ₋₁\|, \|L−Cₜ₋₁\|), ilk gün H−L; Wilder ortalaması | n |
| KAMA | 10, 2, 30 | ER = \|Cₜ − Cₜ₋ₙ\| / Σ\|ΔC\|; sc = (ER·(2/3 − 2/31) + 2/31)²; KAMAₜ = KAMAₜ₋₁ + sc·(Cₜ − KAMAₜ₋₁); tohum KAMAₙ₋₁ = Cₙ₋₁ | n |
| Supertrend | 10, 3; ATR Wilder | Temel bantlar (H+L)/2 ± 3·ATR; nihai bantlar standart özyineleme; kapanış önceki üst bandı aşarsa yön yukarı, önceki alt bandın altına inerse aşağı | n |
| Ichimoku | 9, 26, 52 | Tenkan = (en yüksek₉ + en düşük₉)/2; Kijun aynı 26 ile; Senkou A = (Tenkan + Kijun)/2, 26 gün ileri; Senkou B = 52 günlük orta nokta, 26 gün ileri | 52 + 26 = 78 |

## Ichimoku ve look-ahead

- **Bulut nedenseldir.** t günündeki bulut (Senkou A/B), t−26 gününe kadarki veriyle
  hesaplanmış değerdir: seri 26 gün ileri kaydırılır, t günü için geleceğe bakılmaz.
- **Chikou span kullanılmaz.** t günündeki değeri t+26 gününün kapanışıdır, yani geleceği
  kullanır. Ne hesaplanır ne raporlanır.

Tüm indikatörler için şu özellik test edilir: t sonrasındaki fiyatlar rastgele değiştirildiğinde
t ve öncesindeki değerler değişmez (`test_no_indicator_uses_future_prices`).

## Isınma (warm-up)

- Araç, `start`'tan önceki geçmişi `config.DATA_START`'tan (2024-01-01) itibaren okur. Hesap
  `end`'de kesilir.
- Pencere başında hâlâ değeri olmayan indikatörler `result.warmup` alanında raporlanır
  (`first_valid_date`, `nan_in_window`, `bars_required`) ve `WARMUP_INSUFFICIENT` uyarısı verilir.
- `end` tarihinde değeri olmayan indikatör `INDICATOR_UNAVAILABLE` uyarısı alır ve gate
  `INVESTIGATE` olur.
- Örnek: 2024 Mart başında Ichimoku bulutu ve SMA50 henüz yoktur.
- 2024 Nisan sonundan itibaren tüm indikatörlerin tam değeri vardır.

## Durum yorumları (`calculate_indicators`)

| İndikatör | Durum alanları |
|---|---|
| SMA / EMA | `value`, `price_vs` (above/below), `distance_pct` = fiyat/ortalama − 1 |
| KAMA | yukarıdakiler + `slope_5d_pct` (5 gün), `slope_direction` (rising/falling; \|eğim\| < %0,05 ise flat) |
| RSI | `value` (0–100), `zone`: `oversold` (< 30), `neutral` (30–70), `overbought` (> 70) |
| MACD | `macd`, `signal`, `histogram`, `histogram_sign`, `last_cross` {date, type: bullish/bearish} (histogramın son işaret değişimi) |
| Bollinger | `middle`, `upper`, `lower`, `percent_b`, `bandwidth_pct`, `position` (below_lower/inside/above_upper) |
| ATR | `value` (TL), `atr_pct` = ATR / fiyat |
| Supertrend | `value`, `direction` (up/down), `since` (bu yöne geçiş tarihi) |
| Ichimoku | `tenkan`, `kijun`, `senkou_a`, `senkou_b`, `cloud_top`, `cloud_bottom`, `price_vs_cloud` (above/inside/below), `cloud_color` (green: A ≥ B), `tenkan_vs_kijun` |

Bu durumlar tanımlayıcıdır; al/sat sinyali değildir. Yorumlama ve karar kuralları
harness'in (Faz 4) işidir.
