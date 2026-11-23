# Araçlar (Faz 2)

Model sayı üretmez, araç çağırır. Araçlar deterministiktir, veriye yalnız `bist.datastore`
üzerinden erişir (ağ ve `bist.pipeline` yasak; `tests/test_architecture.py`) ve her zaman
aynı biçimde bir **zarf** döndürür.

```
src/bist/tools/
  core/envelope.py   zarf, yuvarlama, deterministik JSON, hata kodları
  core/registry.py   kayıt defteri, şema çeviricileri, call_tool
  core/quality.py    veri kalitesi -> uyarılar ve gate
  core/window.py     ortak start/end/as_of parametreleri, sembol kontrolü
  market.py          get_stock_history, get_index_history
  indicators.py      calculate_indicators (hesap: bist.analytics.indicators)
  reversal.py        detect_reversal_events (hesap: bist.analytics.events)
  relative.py        rank_sector_relative_strength (hesap: bist.analytics.relative)
  backtest.py        run_backtest (hesap: bist.analytics.backtest)
  patterns.py        test_weekday_pattern (hesap: bist.analytics.calendar_patterns)
  core/universe.py   group | tickers | ticker seçimi ve sektör benchmark kuralı
```

## Zarf

```json
{
  "tool": "get_stock_history",
  "version": "1.0",
  "as_of": "2026-09-10",
  "params": {"ticker": "THYAO", "start": "2026-06-01", "end": "2026-09-10", "as_of": "2026-09-10"},
  "data_window": {"start": "2026-06-01", "end": "2026-09-10"},
  "result": {"...": "araca özgü, birimler alan adında"},
  "n_observations": 73,
  "incomplete": {"count": 0, "reason": null},
  "warnings": [{"code": "VOLUME_UNRELIABLE", "message_tr": "..."}],
  "gate": "PASS",
  "sources": [{"dataset": "prices", "key": "THYAO", "manifest_sha256": "..."}]
}
```

| Alan | Anlamı |
|---|---|
| `params` | Doğrulanmış ve normalize edilmiş parametreler (ör. `thyao.IS` → `THYAO`, varsayılanlar dolu) |
| `data_window` | Gerçekte kullanılan ilk ve son gözlem tarihi |
| `result` | Sonuç; hata durumunda `null` |
| `incomplete` | Eksik gözlem sayısı ve nedeni (ör. işlem takviminde olup seride olmayan günler) |
| `warnings` | Kod + Türkçe açıklama. Hata zarfında hatanın kendisi de buradadır |
| `gate` | `config.Gate`; harness kapı kararında kullanır |
| `sources` | Kullanılan dondurulmuş dosyaların manifest SHA-256 özetleri (yoksa `null`) |

## Yuvarlama ve JSON

Yuvarlama tek yerdedir (`core/envelope.py`). Alan adları birimi taşır: `total_return_pct`,
`volatility_ann_pct`, `max_drawdown_pct`; fiyat özetlerinde `currency: "TRY"`.

| Tür | Ondalık | Örnek | Gerekçe |
|---|---|---|---|
| Yüzde (`*_pct`) | 2 | `12.35` = %12,35 | Baz puan düzeyi yeterli; daha fazlası sahte kesinlik |
| Fiyat | 2 | `299.25` | BIST fiyat adımı kuruştur |
| Oran (çarpan) | 4 | `0.8838` | Kredi/mevduat, net borç/FAVÖK, MACD, %b gibi oranlar küçük farkları taşır |
| Puan (0–100) | 2 | `56.92` | RSI gibi ölçekli göstergeler; 100 ile çarpılmaz |
| Hacim, sayı | tam sayı | `48692450` | |

- `NaN` ve sonsuz değerler `null` olur. Tarihler ISO (`YYYY-MM-DD`).
- `to_json(zarf)` deterministik metin üretir: anahtarlar sıralı (`sort_keys`), sabit ayırıcılar
  (`,` ve `:`, boşluksuz), Türkçe karakterler korunur (`ensure_ascii=False`). Aynı çağrı aynı
  metni üretir; bu tekrarlanabilirlik testiyle denetlenir.
- **JSON'da ondalık ayırıcı noktadır** (`12.35`). Model cevabında Türkçe yazımla `%12,35`
  görülebilir. Faz 4 doğrulayıcısı, model cevabındaki sayıları araç çıktısıyla karşılaştırmadan
  önce Türkçe biçimi (binlik `.`, ondalık `,`) normalize etmelidir.
- Model yalnız gördüğü basamakları kullanabilir; yuvarlama burada yapıldığı için modelin
  ek basamak "uydurması" doğrulayıcıda yakalanır.

## Hatalar ve uyarılar

İki çağrı yolu vardır:
- **Doğrudan Python** (`get_stock_history(...)`): Hatalar `ToolError(code, message_tr)` olarak,
  analiz tarihi sonrası istekler `LookAheadError` olarak fırlatılır.
- **`call_tool(name, arguments)`** (model ve harness yolu): Hiçbir zaman istisna fırlatmaz,
  her durumda zarf döndürür.

| Kod | Tür | `call_tool` gate | Durum |
|---|---|---|---|
| `INVALID_PARAMS` | hata | ANALYSIS_UNSAFE | Şemaya uymayan veya fazladan parametre (pydantic) |
| `UNKNOWN_TOOL` | hata | ANALYSIS_UNSAFE | Kayıtlı olmayan araç adı |
| `UNKNOWN_SYMBOL` | hata | ANALYSIS_UNSAFE | Evrende ve sepette olmayan hisse ya da bilinmeyen endeks |
| `WRONG_SYMBOL_TYPE` | hata | ANALYSIS_UNSAFE | Hisse aracına endeks verilmesi veya tersi |
| `INVALID_RANGE` | hata | ANALYSIS_UNSAFE | Başlangıç bitişten sonra |
| `INSUFFICIENT_DATA` | hata | ANALYSIS_UNSAFE | Pencerede 2'den az gözlem |
| `LOOK_AHEAD` | hata | **HARD_BLOCK** | `as_of` analiz tarihinden (2026-09-10) sonra |
| `END_CLIPPED` | uyarı | — | `end > as_of`: pencere as_of'ta kesildi |
| `PEER_ONLY_STOCK` | uyarı | — | Sepet hissesi (GARAN, ISCTR, YKBNK, SAHOL), analiz evreni dışında |
| `MISSING_DAYS` | uyarı | — | İşlem takviminde olup seride olmayan günler (`incomplete` alanına da yazılır) |
| `VOLUME_UNRELIABLE` | uyarı | — | Tüm seride `config.VOLUME_UNRELIABLE_DAYS`'ten (20) fazla eksik hacim (SASA). `detect_reversal_events`'te `high_volume` koşulu ve `volume_ratio` null olur |
| `VOLUME_MISSING_DAYS` | uyarı | — | Pencerede eksik hacim günü var |
| `CORPORATE_ACTION_ADJUSTED` | uyarı | — | Pencere elle düzeltilmiş bir kurumsal işlemi kapsıyor (CCOLA) |
| `PLACEHOLDER_ROWS_DROPPED` | uyarı | — | Pencerede atılan yer tutucu satır var |
| `POST_ANALYSIS_SPLIT_REVERSED` | uyarı | — | Analiz sonrası bölünmenin geçmişe etkisi geri alındı |
| `ADJ_REBASED` | uyarı | — | `adj_close` seviyesi yeniden bazlandı; getiriler değişmez |
| `WARMUP_INSUFFICIENT` | uyarı | — | Veri başlangıcı nedeniyle pencere başında değeri olmayan indikatörler (`result.warmup`) |
| `INDICATOR_UNAVAILABLE` | uyarı | INVESTIGATE | `end` tarihinde değeri hesaplanamayan indikatör |
| `NO_EVENTS` | uyarı | — | Pencerede istenen olay yok |
| `INCOMPLETE_FORWARD` | uyarı | — | Bazı olayların ileri getirisi as_of'ta henüz tamamlanmadı; istatistiğe girmedi |
| `LOW_SAMPLE` | uyarı | INVESTIGATE (özet n < 10 ise) | Bir hücrede h=5 için n < 10 |
| `NO_PEER_GROUP` | hata | ANALYSIS_UNSAFE | `ticker`'ın peer grubu yok ([relative.md](relative.md)) |
| `PEER_GROUP_SMALL` | uyarı | — | Grupta 3'ten az üye |
| `PEER_ONLY_IN_GROUP` | uyarı | — | Sıralamada sepet hissesi var |
| `SHORT_HISTORY` | uyarı | — | Lag yüzdelik dilimi/z-skoru için geçmiş yetersiz |
| `NO_UNIVERSE_MEMBER` | hata | ANALYSIS_UNSAFE | Backtest seçiminde evren hissesi yok |
| `PARTIAL_WEEKS_EXCLUDED`, `COST_ERASES_EDGE` | uyarı | — | Takvim örüntüsü uyarıları ([patterns.md](patterns.md)) |
| `INCOMPLETE_TRADES`, `OVERLAPPING_SIGNALS`, `FEW_SIGNALS_HIGH_RETURN`, `BELOW_MONEY_MARKET`, `NOT_APPLICABLE_SHORT` | uyarı | — | Backtest uyarıları ([backtest.md](backtest.md)) |

**Gate kuralı:**
- Uyarı yoksa `PASS`, uyarı varsa `PASS_WITH_WARNINGS`.
- Eksik gün, pencerede beklenen günlerin %10'unu aşarsa `INVESTIGATE`.
- Hatalar yukarıdaki tablodaki gibi.

## Kayıt defteri

Araçlar `@register(name, version, description_tr, ParamsModel)` ile kaydedilir. Parametre
modelleri pydantic'tir (`extra="forbid"`); JSON şeması modelden üretilir.

| Fonksiyon | Çıktı |
|---|---|
| `list_tools()` | Kayıtlı `ToolSpec` listesi (ada göre sıralı) |
| `json_schemas()` | Araç adı → parametre JSON şeması |
| `to_ollama_tools()` | `[{"type": "function", "function": {name, description, parameters}}]` (Ollama `tools`) |
| `to_mcp_tools()` | `[{"name", "description", "inputSchema"}]` (MCP `tools/list`) |
| `call_tool(name, arguments)` | Zarf (hiç istisna fırlatmaz) |

## Araç listesi

| Araç | Sürüm | Durum | Açıklama |
|---|---|---|---|
| `get_stock_history(ticker, start, end=None, as_of=None)` | 1.0 | hazır | Hisse fiyat özeti. `UNIVERSE ∪ PEER_ONLY` |
| `get_index_history(index, start, end=None, as_of=None)` | 1.0 | hazır | Endeks fiyat özeti (XU100, XBANK, XUSIN) |
| `calculate_indicators(ticker, start, end=None, as_of=None, indicators=None, params=None, tail_days=5, tail_columns=None)` | 1.0 | hazır | İndikatörlerin `end` tarihindeki durumu ([indicators.md](indicators.md)) |
| `detect_reversal_events(ticker, start, end=None, as_of=None, event_type="bb_lower_touch", horizons=[1,3,5,10], conditions=None)` | 1.0 | hazır | Olay çalışması ([events.md](events.md)) |
| `rank_sector_relative_strength(group=None, tickers=None, ticker=None, window=20, windows=[5,10,20,60], as_of=None)` | 1.0 | hazır | Grup içi göreli getiri, lag, lider/geride kalan ([relative.md](relative.md)) |
| `run_backtest(strategy, start, end=None, as_of=None, group=None, tickers=None, ticker=None, strategy_params=None, horizons=[5,10,20], hold=10, slippage=0.0005, split_date=None)` | 1.0 | hazır | Sinyal çalışması + portföy ([backtest.md](backtest.md)) |
| `test_weekday_pattern(ticker, pattern, in_sample, out_of_sample=None, pattern_params=None, as_of=None, slippage=0.0005)` | 1.0 | hazır | Takvim örüntüsü, örneklem içi/dışı ve kararlılık ([patterns.md](patterns.md)) |

`get_*_history` sonucu (`result`):
- **Seviyeler:** `first` ve `last` (`date`, `close`, `adj_close`), `high_close` ve `low_close`
  (`close` ile), `currency`.
- **Getiri ve risk:** `total_return_pct` ve `volatility_ann_pct` (`adj_close` günlük basit
  getirilerinin standart sapması × √252), `drawdown` (`max_drawdown_pct`, `peak_date`,
  `trough_date`; `adj_close` ile).
- **Hacim:** `avg_volume`, `median_volume`, `volume_days` (endekste hacim yoksa `null`).
- **Diğer:** `trading_days`, `last_days` (son 5 günün OHLCV'si).
- **`return_basis`:** `adj_close` (hisse: temettü ve bölünme düzeltmeli) veya `price_index`
  (endeks: temettü içermez; hisse-endeks karşılaştırmasında hisse lehine sapma beklenir).

`calculate_indicators` sonucu (`result`):
- **Fiyat:** `date`, `close` (düzeltilmiş), `close_unadjusted`, `price_basis` = `adjusted_ohlc`.
- **`indicators`:** Seçilen her indikatörün durumu (alanlar: [indicators.md](indicators.md)).
- **`series_tail`:** Pencerenin son `tail_days` günü (varsayılan 5, en fazla 20).
  - Varsayılan kolonlar: `close`, `rsi`, `macd_hist`, `bb_percent_b`, `supertrend_direction`
    (seçili indikatörlerde olanlar).
  - Diğer kolonlar `tail_columns` ile istenir (ör. `["sma_20", "kama", "ichimoku_kijun"]`);
    hesaplanmamış bir kolon `INVALID_PARAMS` olur.
  - Supertrend yönü her yerde `"up"` / `"down"`.
- **`warmup`:** Yalnız pencere başında değeri olmayan indikatör varsa.
- **Parametreler:** `indicators` (varsayılan hepsi) ve `params` (varsayılanların üzerine yazılır;
  ör. `{"rsi_period": 7}`). Kullanılan değerlerin tamamı zarfın `params.params` alanında görünür.
  Tutarsız parametreler (`macd_fast >= macd_slow` gibi) `INVALID_PARAMS` olur.

`detect_reversal_events` sonucu (`result`):
- **Sayılar:** `event_type`, `expected_direction` (up/down/per_event), `n_events`
  (`n_events_up` / `n_events_down`), `n_overlapping` (h=5 ufku önceki olayla çakışan olaylar).
- **Hücre biçimi** (ufuk başına `"1"`, `"3"`, `"5"`, `"10"`): `n`, `n_incomplete`,
  `success_ret` / `success_rate_ret_pct` (varsayılan başarı),
  `success_mfe` / `success_rate_mfe_pct`, `mean_return_pct` / `median_return_pct`,
  `mean_strength` / `median_strength`. Yalnız h=5'te ayrıca `base_rate_pct` ve `p_value`
  (tek taraflı binom testi).
- **Bölümler:**
  - `summary`: tüm olaylar.
  - `baseline`: ufuk başına tüm günlerin başarı oranı ve ortalama getirisi, olay − taban farkları.
  - `by_condition`: her koşul tek başına; birden fazla koşul verilmişse `all` (hepsi) ve `not_all`.
  - `by_regime`: `market_up`, `market_down`, `high_vol`, `low_vol`.
  - `events`: son 10 olay; tarih, yön, durum kaydı, ufuk başına `ret_pct`, `mfe_pct`, `strength`,
    `complete`.
- **Parametreler:** `horizons` 1–20 işlem günü; 5 her zaman eklenir. `conditions` en fazla 4,
  sözlükten. Kullanılan `event_params` ve `indicator_params` zarfın `params` alanında görünür.

`rank_sector_relative_strength` sonucu (`result`):
- **Giriş:** `group`, `tickers` ve `ticker`'dan tam olarak biri verilir; aksi halde `INVALID_PARAMS`.
- **Üst bilgi:** `mode`, `group`, `focus_ticker`, `main_window`, `date`, `return_basis` = `adj_close`.
- **`members`** (sıralı): `ticker`, `rank`, `peer_only`, `returns_pct` ve `lags_pp` (pencere başına),
  `lag_percentile_pct` ve `lag_zscore` (ana pencere).
- **Grup ve piyasa:** `group_median_pct`, `sector_benchmark` {`symbol`, `rule`, `returns_pct`},
  `market` {XU100, `returns_pct`}, `sector_return` {`source`: sector_index / group_median, `symbol`,
  `returns_pct`}, `sector_vs_market_pp` (sektör getirisi − XU100), `sector_strong`.
- **Uçlar:** `leader`, `laggard` (`lag_percentile_pct`, `lag_zscore`, `history_n`, `peer_only`), `gap_pp`.

`run_backtest` sonucu (`result`):
- **Üst bilgi:** `strategy`, `mode`, `group`, `universe_tickers`, `peer_only_tickers`,
  `sector_benchmark`, `timing`.
- **`signal_study`:** `measure`, `n_signals`, `signals_by_ticker` ve ufuk başına (`horizons`) şu
  alanlar: `n`, `n_incomplete`, `hits`, `hit_rate_pct`, `base_hit_rate_pct`, `p_value`, `closed`,
  `closing_rate_pct`, `mean_closed_share`, ortalama/medyan göreli ve mutlak getiri, `n_overlapping`.
  Ayrıca `false_positives`.
- **`portfolio`:** `period`, `hold_days`, `cost_per_side_pct`, `n_sleeves`, `trades`, `strategy`
  {kümülatif, yıllık, Sharpe, maks. düşüş}, `exposure_pct`, `return_from_positions_pct`,
  `return_from_cash_pct`, `benchmarks`, `excess_vs`.
- **`split`:** `split_date` verilirse `in_sample` ve `out_of_sample` için aynı iki bölüm.
- **Parametre biçimi:** `strategy_params` şablona göre tiplidir
  (`{"window": 20, "threshold_pp": 5}` veya `{"event_type": "bb_lower_touch", "conditions": [...]}`).

`test_weekday_pattern` sonucu (`result`):
- **Giriş:** `pattern` bir şablon adı ya da `{"type": ..., parametreler}`. `pattern_params`
  verilirse şablonla birleştirilir. `in_sample` / `out_of_sample` = `{start, end}`; örneklem dışı
  dönem, içi bittikten sonra başlamalıdır.
- **Dönem sonuçları:** `in_sample` ve `out_of_sample` için `period` ve şablona özgü tablo:
  - `weekday_effect`: `days`, `kruskal_p`.
  - `week_sequence`: `n_full_weeks`, `n_partial_weeks_excluded`, `n_condition`, `n_full_pattern`.
  - Olay şablonları: `n_events`.
  - Hepsinde `conditional` ve `unconditional` ({n, mean_pct, median_pct, up_rate_pct}),
    `mean_diff_pp`, `welch_p`, `binomial_p`, `cost_adjusted_mean_pct`.
- **Ortak alanlar:** `stability`, `n_tests_in_family`, `multiple_testing_note`, `cost_round_trip_pct`.
