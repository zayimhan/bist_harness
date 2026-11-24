# Backtest

- **Hesap:** `bist.analytics.backtest`. Saf fonksiyonlardır.
- **Araç:** `run_backtest` ([tools.md](tools.md)).
- **Sinyaller:** `analytics.relative` ([relative.md](relative.md)) ve `analytics.events`
  ([events.md](events.md)) ile üretilir.

## Strateji şablonları (sabit sözlük, serbest DSL yok)

| Şablon | Sinyal (t günü) | Parametreler |
|---|---|---|
| `sector_catch_up` | lag_w ≤ −threshold (grubun **diğer** üyelerinin medyanına göre), isteğe bağlı filtrelerle birlikte. Sinyal bu koşul bölgesine **giriş** günüdür: t−1'de koşul yoktur, t'de vardır. Bölgeden çıkıp tekrar girince yeni sinyal oluşur | `window` (20), `threshold_pp` (5), `require_sector_strong` (sektör getirisi − XU100 > 0), `technical_confirm`: `close_above_kama` \| `supertrend_up` |
| `reversal_event` | Olay günü ve verilen koşulların hepsi t'de doğru | `event_type`, `conditions` ([events.md](events.md)) |
| `variant_a` … `variant_d` | Strateji varyantları A–D (`strategies_v1`, fizibilite sonrası `V1_PARAMS`): A teknik, B + peer lag, C + temel iyileşme, D + makro risk yok; iç içe (D ⊆ C ⊆ B ⊆ A). Seçimin (grup) üyelerine göre lag; girdiler as_of'a göre point-in-time ([strategies.md](strategies.md)) | yok (sabit; `strategy_params` verilirse INVALID_PARAMS) |

- Sinyal yalnız **UNIVERSE** hisselerinde üretilir. Sepet hisseleri (GARAN, ISCTR, YKBNK, SAHOL)
  yalnız medyan hesabına girer.
- Temel ve makro filtreler varyant C ve D'dedir (eski `fundamental_filter`/`macro_filter` iç
  kancaları kaldırıldı). Varyantların ölçüsü yönlü mutlak getiridir (`directional_absolute`, yalnız
  uzun); sonuçta `variant_rules` (sürüm ve parametreler), görünümde `rules` alanı vardır. Ek
  kaynaklar: C ve D için `kap/statements.parquet`, D için `macro/usdtry`.

## Zamanlama ve maliyet

- **Sinyal** t kapanışında oluşur; t'ye kadarki veriyle.
- **Giriş** t+1 açılışında, düzeltilmiş açılış fiyatıyla: O' = open × adj_close / close.
- **Çıkış** t+h kapanışında (adj_close).
- **Maliyet:** Yön başına c = `config.TRANSACTION_COST` (%0,2) + `slippage` (varsayılan %0,05).
  Net getiri = (1 − c) · C_{t+h} / O'_{t+1} · (1 − c) − 1 ≈ brüt − 2c.
- **Tamamlanmamış işlem:** t+h, as_of'taki son günden sonraysa (ya da portföyde dönem sonundan
  sonraysa) işlem tamamlanmamıştır. İstatistiğe girmez, ayrıca sayılır (`INCOMPLETE_TRADES`).

## A) Sinyal çalışması (`signal_study`)

Sinyalin kendisini ölçer. Getiriler **brüt**tür (maliyetsiz). Ufuk başına (`horizons`, varsayılan 5/10/20):

| Ölçü | `sector_catch_up` | `reversal_event` |
|---|---|---|
| Getiri | Göreli: hissenin O'_{t+1} → C_{t+h} getirisi − aynı aralıkta grubun diğer üyelerinin medyanı | Mutlak getiri, olayın yönünde |
| İsabet | Göreli getiri > 0 | Yönlü getiri > 0 |
| Kapanma | Göreli getiri ≥ \|lag_t\|: sinyal anındaki açığın tamamı ufuk içinde kapandı. `mean_closed_share` = ortalama(göreli getiri / \|lag_t\|), kısmi kapanma için | — |

- **Taban:** Penceredeki her (evren hissesi, gün) çifti sahte sinyal sayılır; aynı zamanlama ve aynı
  ölçüyle hesaplanır. `p_value`, isabet oranının bu tabana karşı tek taraflı binom testidir.
- **Çoklu ufuk (Holm):** test edilen ufuklar (`holm_family`, ör. 5/10/20) tek ailedir. Her ufukta
  `p_holm` (Holm düzeltmeli, yuvarlanmamış ham p'lerden) ve `significant` (`p_holm` < 0,05) verilir.
  Model görünümünde karar alanı `significant`tır; ham `p_value` yanında kalır. Split dönemlerinin
  her biri kendi ailesidir. Örnek PERAKENDE catch-up: 5 günde ham p 0,037, Holm 0,1111,
  `significant=false`.
- **Median catch-up size ve false-positive rate (§31):** PDF §31 catch-up metrikleri "Subsequent
  relative return, hit rate, median catch-up size, false-positive rate".
  - `median_closed_share`: tamamlanmış sinyallerde `göreli getiri_h / |lag_t|` medyanı. 1 = açık
    tam kapandı, 0,5 = yarısı, > 1 = geçti, < 0 = açık büyüdü. Puan cinsinden büyüklük
    `median_relative_pct`. Dönüş stratejisinde `null`.
  - `false_positive_rate_pct`: beklenen yönde getirisi olmayan tamamlanmış sinyallerin payı
    (catch-up: göreli getiri ≤ 0; dönüş: yön × mutlak getiri ≤ 0). **İsabet oranının tümleyenidir**
    (100 − `hit_rate_pct`); PDF terimi olduğu için ayrı alan. Ayrı bir "ciddi yanlış pozitif" eşiği
    yoktur. `false_positives` listesi (en kötü sinyaller) ayrıdır.
  - Görünümde yalnız `hold` ufkunda (`signal_study.at_hold`); tüm ufuklar tam zarfta.
- **Para piyasası:** `BELOW_MONEY_MARKET` uyarısı listenin başındadır; model görünümünün en üstünde
  `below_money_market` alanı yer alır.
  `n_overlapping`: aynı hissede önceki sinyalle ufku çakışan sinyal sayısıdır. Çakışan sinyaller
  bağımsız olmadığından p-değerleri iyimser olabilir.
- **`false_positives`:** `hold` ufkunda sonucu en kötü 10 sinyal (tarih, hisse, sinyal anındaki lag,
  göreli ve mutlak getiri).

## B) Portföy (`portfolio`)

Getiriler **net**tir (maliyetli). Yalnız long çalışır; düşüş yönlü olaylarda portföy uygulanmaz
(`NOT_APPLICABLE_SHORT`).

**Kurgu:**
- Evrendeki N hissenin her birine eşit bir kol (1/N) ayrılır.
- Bir hissede pozisyon açıkken gelen sinyaller atlanır (`skipped_signals`).
- Elde tutma süresi `hold` gündür (varsayılan 10).
- Pozisyon yokken kolun nakdi **politika faizinden** getiri kazanır. Oran point-in-time'dır:
  t'de yürürlükteki karar (`effective_date`: karar gününden sonraki iş günü),
  `data/reference/policy_rate_decisions.csv`. Günlük oran
  (1 + oran)^(1/252) − 1.

**Günlük getiri serisi:**
- Giriş günü: (1 − c) · C/O' − 1.
- Ara günler: kapanıştan kapanışa getiri.
- Çıkış günü: (1 + kapanıştan kapanışa getiri) · (1 − c) − 1.
- Nakitteki kol: günlük politika faizi.
- Portföyün günlük getirisi kolların ortalamasıdır.
- Dönem sonunda açık işlem son kapanışla değerlenir.

**Basitleştirme, günlük yeniden dengeleme:** Kollar her gün eşit ağırlığa döner. Gerçek bir hesapta
kazanan kolun ağırlığı artar; burada artmaz. Bu varsayım hesabı şeffaf tutar, ama getiri birkaç
kolda yoğunlaşıyorsa sonucu bir miktar değiştirebilir.

**Ölçüler:**

| Ölçü | Tanım |
|---|---|
| `cumulative_pct`, `annual_pct` | Π(1 + r) − 1; (1 + kümülatif)^(252/gün) − 1 |
| `sharpe` | ortalama(r − r_f) / std(r − r_f) · √252 (r_f: günlük politika faizi) |
| `max_drawdown_pct` | Özsermaye eğrisinin tepeden en büyük düşüşü |
| `exposure_pct` | Kolların pozisyonda geçirdiği zamanın ortalama payı |
| `return_from_positions_pct` / `return_from_cash_pct` | Günlük katkıların **aritmetik toplamı**: pozisyondaki kollar / nakitteki kollar. İkisinin toplamı kümülatif getiriye eşit değildir (bileşik etki dahil değil); kaynak dağılımını gösterir |
| `trades` | İşlem sayısı (tamamlanan / tamamlanmayan), isabet (net > 0), ortalama net getiri, ortalama elde tutma, atlanan sinyaller |

**Benchmark'lar** (aynı dönem; `excess_vs` stratejiden farkı puan olarak verir):

| Benchmark | Tanım |
|---|---|
| `buy_and_hold` | Aynı evren hisseleri eşit ağırlıkla; ilk gün açılışta al, son gün kapanışta sat (maliyet bir kez) |
| `XU100` | Piyasa (fiyat endeksi) |
| Sektör endeksi | Varsa (BANKA → XBANK) |
| `money_market` | Tamamen nakit, politika faizi (point-in-time) |

## Nominal TL ve yüksek faiz ortamı

- **Getiriler nominal TL'dir.** 2024–2026 döneminde yıllık enflasyon %30–65, politika faizi
  %35–50 aralığındaydı. Bu ortamda yüksek nominal getiri reel kazanç anlamına gelmeyebilir.
- **Doğru kıyas çoğu zaman para piyasasıdır.** Riski olmayan nakit yılda %40'ın üstünde getirdi.
  Bir strateji XU100'ü geçip para piyasasının altında kalabilir; bu durumda **`BELOW_MONEY_MARKET`**
  uyarısı verilir.
- **Sharpe bu yüzden negatif olabilir.** Sharpe fazla getiriyi (r − r_f) ölçtüğü için, pozitif nominal
  getiriye rağmen negatif çıkması bu dönemde olağandır.
- **Düşük maruziyetli strateji getirisinin çoğunu nakitten alır.** `exposure_pct` ve
  `return_from_cash_pct` bunu gösterir. Getirinin büyük kısmı nakitten geliyorsa strateji
  "sinyal" sayesinde değil faiz sayesinde kazanmıştır.

## Uyarılar ve örneklem

| Kod | Durum |
|---|---|
| `LOW_SAMPLE` | Tamamlanmış işlem veya sinyal (h = hold) < 20; özet hücresinde ayrıca gate `INVESTIGATE` |
| `INCOMPLETE_TRADES` | Ufku tamamlanmamış sinyal veya işlem var |
| `OVERLAPPING_SIGNALS` | Aynı hissede çakışan sinyaller (bağımsız değil) |
| `FEW_SIGNALS_HIGH_RETURN` | 30'dan az tamamlanmış işlemle XU100'e göre yıllık fark > 20 puan (PDF §18): sonuç birkaç işleme bağlı olabilir |
| `BELOW_MONEY_MARKET` | Strateji kümülatif getirisi para piyasasının altında |
| `NOT_APPLICABLE_SHORT` | Düşüş yönlü olay; portföy uygulanmadı |
| `PEER_GROUP_SMALL` | Grupta 3'ten az üye |

**`split_date`:** Sinyal çalışması ve portföy, örneklem içi (t < split_date) ve dışı
(t ≥ split_date) için ayrı ayrı raporlanır (`result.split`). Şablonlarda öğrenilen parametre yoktur;
split yalnız sonucun dönemden döneme kararlılığını gösterir.

**Çoklu test riski:** Çok sayıda şablon × parametre × grup denendiğinde bazı iyi sonuçlar şansla
çıkar. Parametreleri sonuçlara bakarak seçmek örneklem içi aşırı uyuma yol açar.

## Walk-forward (`walk_forward`)

Kurallar sabittir, eğitim adımı yoktur; walk_forward sabit kuralın ardışık örtüşmeyen dönemlerdeki
örneklem dışı tutarlılığını ölçer (§18).

- PDF §18: "Use train/validation/test or rolling walk-forward periods for data-mined rules."
- **Dilimler (sabit, parametre değil):** 126 işlem günlük (≈ 6 ay) örtüşmeyen dilimler, pencere
  sonundan (`end`, en çok `as_of`) geriye doğru kurulur. En yeni dilim pencerenin son gününde biter
  ve tam uzunluktadır; kısa dilim (`partial: true`) en eskiye düşer. Dilimler kronolojik sırada
  verilir. Pencere iki dilimden kısaysa `walk_forward: null` ve `WALK_FORWARD_SHORT` uyarısı.
- **Dilim başına (`hold` ufkunda):** sinyal sayısı `n`, isabet, taban oran (dilimin günleriyle,
  tüm dönemle aynı tanım), binom `p_value`, ortalama göreli getiri (dönüşte mutlak).
- **Holm:** dilimler kendi ailesidir (ufuk ailesinden ayrı): `p_holm`, `significant`.
- **Özet:** dilim sayısı, kısa dilim sayısı, isabeti tabanın üstünde olan dilim sayısı (kısa dilim
  dahil), Holm'a göre anlamlı dilim sayısı, isabetin en düşük ve en yüksek değeri.
- **Point-in-time:** dilim sınırı bir karar anı değildir. Dilim sonuna yakın bir sinyalin ileri
  getirisi sonraki günlere taşabilir; `as_of`'a kadar tamamlanmışsa sayılır, değilse tamamlanmamış.
- **Sınırlama:** dilim içi sinyaller örtüşebilir, binom p bağımsızlık varsayar. Bu, mevcut
  `OVERLAPPING_SIGNALS` uyarısıyla aynı sınırlamadır.
- **Model görünümü:** özet her zaman; dilim satırları (başlangıç, kısa mı, n, isabet, taban,
  `p_holm`) yalnız `split_date` verilmediğinde. Bütçe için görünümden çıkanlar (tam zarfta kalır):
  dilim uzunluğu ve ufuk, kısa dilim sayısı, ufuk başına `n_overlapping`, catch-up'ta
  `mean_absolute_pct`, split dönemlerinde `measure` ve `holm_family`. En ağır senaryo (split + 5
  ufuk, BANKA) 1.181 token.
- Örnek PERAKENDE catch-up (`hold` 10): 6 dilim (1 kısa), 4'ünde isabet tabanın üstünde, Holm'a göre
  anlamlı dilim yok.

