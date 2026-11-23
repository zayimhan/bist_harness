# Sektör-göreli güç

- **Hesap:** `bist.analytics.relative`. Saf fonksiyonlardır.
- **Araç:** `rank_sector_relative_strength` ([tools.md](tools.md)).
- **Peer grupları ve benchmark kuralı:** `config.PEER_GROUPS`, `config.benchmark_of`
  ([data_dictionary.md](data_dictionary.md)).

## Tanımlar (pencere w işlem günü, t = as_of'taki son işlem günü)

| Ölçü | Tanım |
|---|---|
| `ret_w` | C_t / C_{t−w} − 1. C = düzeltilmiş kapanış (`adj_close`); w ortak işlem takviminin gün sayısıdır |
| `lag_w` | ret_w(hisse) − medyan(ret_w(grubun **diğer** üyeleri)), yüzde puan (`lags_pp`) |
| `group_median_pct` | Tüm üyelerin ret_w medyanı (bilgi amaçlı) |
| `sector_benchmark` | Göreli/anormal getiri için: `config.benchmark_of` (BANKA → XBANK, diğerleri XU100) |
| `market` | Her zaman XU100 |
| `sector_return` | Sektör endeksi varsa onun ret_w'si (`source: sector_index`), yoksa grup medyanı (`source: group_median`) |
| `sector_vs_market_pp` | sector_return − XU100 ret_w |
| `sector_strong` | Ana pencerede sector_vs_market > 0 |
| `leader` / `laggard` | Ana pencerede en yüksek ve en düşük lag |
| `gap_pp` | ret_w(lider) − ret_w(en geride kalan) |
| `rank` | lag'e göre azalan (1 = lider); eşitlikte alfabetik |

**Takvim ve eksik günler:**
- Takvim `datastore.trading_calendar`'dır (evren hisselerinin en az yarısının işlem gördüğü günler).
- Bir üyenin t veya t−w gününde verisi yoksa, o güne kadarki son kapanışı kullanılır. Seriye sahte
  gün eklenmez.
- Pencerelerdeki eksik günler `MISSING_DAYS` uyarısıyla raporlanır.

## Kendini dışlama

Hisse, kendi grubunun medyanına girmez.
- Grup medyanına hissenin kendisi dahil edilirse, medyan hissenin getirisine doğru çekilir ve geride
  kalma olduğundan küçük görünür.
- Bu etki küçük gruplarda büyüktür. 2 üyeli bir grupta "kendi dahil medyan" iki getirinin ortalamasıdır;
  böylece lag gerçek farkın yarısı kadar çıkar.
- Kendini dışlayan tanımda 2 üyeli grupta lag doğrudan iki hisse arasındaki farktır.
- Bilgi için tüm üyelerin medyanı da ayrıca verilir (`group_median_pct`).

## Sektör benchmark'ı ve piyasa

İki farklı soru vardır:
- **Hisse sektörüne göre ne yaptı (göreli/anormal getiri)?** Bunun ölçütü sektör benchmark'ıdır.
- **Sektör piyasaya göre güçlü mü?** Bu soru her zaman piyasaya, yani XU100'e göre sorulur.

Sektör endeksi olan grupta (BANKA → XBANK) sektörün getirisi endeksin getirisidir. Sektör endeksi
olmayan grupta sektörün getirisi grup medyanıdır. Bu ayrım yapılmazsa, sektör endeksi olan bir grupta
"sektör gücü" sektörün kendisiyle karşılaştırılmış olur. Örnek, 2026-09-10, 20 gün:
- **BANKA:** XBANK %6,49, XU100 %1,85 → sector_vs_market +4,64 puan, sektör güçlü.
- **PERAKENDE:** Sektör endeksi yok; grup medyanı %−1,81 → −3,66 puan, sektör zayıf.

Sektör benchmark'ının seçimi:

| Durum | Benchmark |
|---|---|
| `group` veya `ticker` ile | Grubun sektör endeksi (`config.GROUP_BENCHMARKS`; şu an yalnız BANKA → XBANK), yoksa XU100 |
| `tickers` (özel liste), üyelerin hepsi aynı grupta | O grubun kuralı |
| `tickers`, üyeler farklı gruplarda veya grupsuz | XU100 |

Seçilen sektör benchmark'ı ve gerekçesi zarfta `result.sector_benchmark.rule` alanında, sektör getirisinin kaynağı `result.sector_return.source` alanında açıkça yazar. Endeksler
fiyat endeksidir (temettü içermez), hisse getirileri `adj_close` iledir. Bu yüzden
`sector_vs_market` temettü verimi kadar hisseler lehine sapabilir.

## Tarihsel bağlam: "belirgin şekilde geride mi?"

Tek bir lag değeri (ör. −8 puan), hissenin her zamanki oynaklığına göre büyük ya da küçük olabilir.
Bu yüzden hissenin kendi geçmişi kullanılır:
- **Geçmiş:** DATA_START'tan as_of'a kadar, ana pencere için hesaplanabilen tüm günlerin lag_w
  değerleri. Yalnız t' ≤ as_of; geleceğe bakılmaz.
- **`lag_percentile_pct`:** Geçmişte güncel lag'e eşit ya da ondan küçük gözlemlerin payı.
  Örneğin %5, son iki yılın en geride günlerinden biri demektir.
- **`lag_zscore`:** (güncel lag − geçmiş ortalama) / geçmiş standart sapma.
- **Kısa geçmiş:** Geçmişte 60'tan az gözlem varsa (`MIN_HISTORY`) iki değer de `null` olur ve
  `SHORT_HISTORY` uyarısı verilir.

Bu değerler tanımlayıcıdır. Geride kalmanın kapanıp kapanmadığı (catch-up) ayrıca, olay çalışması
ve backtest ile test edilmelidir (Senaryo 1).

## Uyarılar

| Kod | Durum |
|---|---|
| `PEER_GROUP_SMALL` | Grupta `MIN_PEER_GROUP_SIZE`'dan (3) az üye var: medyan tek hisseye dayanır |
| `PEER_ONLY_IN_GROUP` | Sıralamada sepet hissesi var (GARAN, ISCTR, YKBNK, SAHOL); en geride kalan sepet hissesiyse ayrıca belirtilir |
| `MISSING_DAYS` | Pencerelerde bir üyenin eksik günü var (önceki kapanış kullanıldı) |
| `SHORT_HISTORY` | Yüzdelik dilim ve z-skoru için geçmiş yetersiz |
| `NO_PEER_GROUP` (hata) | `ticker`'ın grubu yok (8 hisse); benchmark'a göre göreli getiri için `get_stock_history` + `get_index_history` önerilir |
