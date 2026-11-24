# 02 — Sektör geride kalan / catch-up raporu

- Analiz tarihi (as_of): 2026-09-10
- Commit: `20772b56d353e18aded84fc66ff6b38c7f9e0802`
- Veri parmak izi (kaynak manifestleri SHA-256): `517ad92b46ae4b179d63b6ff63d0648d062ef652be377f437cdeffc275ed3b91`
- Strateji kuralları: strategies_v1
- Araçlar: rank_sector_relative_strength 1.0, research.derived 1.0, run_backtest 1.0
- Üretim: `python research/build_reports.py`
- Eğitim amaçlıdır; yatırım tavsiyesi değildir. Etiketler PDF §17 eylem setindendir.

## Özet

Vaka: PERAKENDE (Soru 1). Etiket kuraldan gelir (`tools.core.labels`, docs/labels.md); yatırım tavsiyesi değildir. Aday etiketi için karar p'si (ufuk ailesinde Holm) < 0,05 gerekir.

Vaka etiketi: **WATCH** (izin verilen: WATCH, INVESTIGATE; yasak: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE, FUNDAMENTAL_IMPROVEMENT_CANDIDATE). Gerekçe: karar p'si 0.1111 >= 0.05 (veya yok); BELOW_MONEY_MARKET.

Evren: 10 peer grubunda sector_catch_up h=10 isabeti tabana karşı; gruplar arası Holm'a göre anlamlı grup sayısı: 0.

## Yöntem

Geride kalma lag_20 = hisse getirisi − grubun diğer üyelerinin medyan getirisi (20 işlem günü; docs/relative.md). Strateji `sector_catch_up`: lag_20 ≤ −5 puan bölgesine giriş günü sinyal; giriş t+1 açılış, çıkış t+h kapanış; isabet = peer medyanına göre göreli getiri > 0; taban = tüm günler (docs/backtest.md). Maliyet %0,2 + slippage 0,0005 yön başına; portföy para piyasası (politika faizi) ve XU100 ile karşılaştırılır.

## Vaka: PERAKENDE (Soru 1)

E1: en çok geride kalan MAVI (lag_20 −11,26 puan, kendi geçmişinde yüzdelik 14,11); lider BIMAS (17,64 puan); sektör güçlü: hayır.

E2: 81 sinyal.

| Ufuk | n | İsabet % | Taban % | p (ham) | Holm p (ufuklar) | Anlamlı | Kapanma % | Yanlış pozitif % |
|---|---|---|---|---|---|---|---|---|
| 5 | 80 | 60,00 | 49,41 | 0,0370 | 0,1111 | hayır | 5,00 | 40,00 |
| 10 | 80 | 52,50 | 50,62 | 0,4116 | 0,8233 | hayır | 13,75 | 47,50 |
| 20 | 80 | 50,00 | 49,26 | 0,4917 | 0,8233 | hayır | 22,50 | 50,00 |

Walk-forward (h=10): 6 dilim, tabanın üstünde 4, Holm'a göre anlamlı 0. Portföy, para piyasasına göre −57,78 puan (kümülatif), XU100'e göre 13,61 puan.

### En kötü 5 sinyal (h=10, yanlış pozitif)

| Tarih | Hisse | Sinyal lag (puan) | Göreli 10g % |
|---|---|---|---|
| 2024-12-27 | MAVI | −5,04 | −14,81 |
| 2025-01-03 | MAVI | −6,49 | −13,78 |
| 2025-06-27 | BIMAS | −5,89 | −9,20 |
| 2025-08-20 | MGROS | −5,96 | −8,74 |
| 2024-02-14 | MAVI | −7,19 | −7,63 |

## Grup tablosu (sector_catch_up, h=10)

Çoklu test: p (h=10) sütunları evrendeki grup ailesinde Holm ile düzeltildi (`tools.core.multiple.holm_across`; p'si olmayan grup aileye girmez). "Anlamlı" sütunu Holm p < 0,05'e göredir; ham p yalnız bilgi içindir. Sinyaller grup içinde birleştiği için aile birimi gruptur.

| Grup | Zarf | n | İsabet % | Taban % | p (ham) | Holm p | Anlamlı (Holm) | Para piyasasına göre (puan) | WF tabanın üstünde | Uyarılar |
|---|---|---|---|---|---|---|---|---|---|---|
| BANKA | E4 | 21 | 57,14 | 53,43 | 0,4534 | 1,0000 | hayır | −74,61 | 2/6 | BELOW_MONEY_MARKET, LOW_SAMPLE, OVERLAPPING_SIGNALS, RETURN_BASIS_MISMATCH |
| HOLDING | E6 | 29 | 55,17 | 50,78 | 0,3875 | 1,0000 | hayır | −20,82 | 4/6 | BELOW_MONEY_MARKET, LOW_SAMPLE, OVERLAPPING_SIGNALS, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| PERAKENDE | E2 | 80 | 52,50 | 50,62 | 0,4116 | 1,0000 | hayır | −57,78 | 4/6 | BELOW_MONEY_MARKET, INCOMPLETE_TRADES, OVERLAPPING_SIGNALS, RETURN_BASIS_MISMATCH |
| KIMYA_PETROKIMYA | E8 | 112 | 46,43 | 50,00 | 0,8024 | 1,0000 | hayır | −40,29 | 2/6 | BELOW_MONEY_MARKET, INCOMPLETE_TRADES, OVERLAPPING_SIGNALS, RETURN_BASIS_MISMATCH |
| OTOMOTIV_DAYANIKLI | E10 | 70 | 45,71 | 50,47 | 0,8198 | 1,0000 | hayır | −140,32 | 3/6 | BELOW_MONEY_MARKET, INCOMPLETE_TRADES, OVERLAPPING_SIGNALS, RETURN_BASIS_MISMATCH |
| HAVAYOLU | E12 | 38 | 42,11 | 50,00 | 0,8721 | 1,0000 | hayır | −57,49 | 1/6 | BELOW_MONEY_MARKET, OVERLAPPING_SIGNALS, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| DEMIR_CELIK | E14 | 62 | 41,94 | 50,00 | 0,9191 | 1,0000 | hayır | −103,32 | 1/6 | BELOW_MONEY_MARKET, OVERLAPPING_SIGNALS, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| TELEKOM | E16 | 63 | 65,08 | 50,00 | 0,0113 | 0,1030 | hayır | −37,49 | 4/6 | BELOW_MONEY_MARKET, INCOMPLETE_TRADES, OVERLAPPING_SIGNALS, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| ELEKTRIK | E18 | 58 | 50,00 | 50,00 | 0,5522 | 1,0000 | hayır | −61,42 | 2/6 | BELOW_MONEY_MARKET, INCOMPLETE_TRADES, OVERLAPPING_SIGNALS, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| SAGLIK | E20 | 68 | 64,71 | 50,00 | 0,0103 | 0,1030 | hayır | −38,63 | 5/6 | BELOW_MONEY_MARKET, INCOMPLETE_TRADES, OVERLAPPING_SIGNALS, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |

## Evren tablosu (30 hisse, güncel lag_20)

Grubu olmayan 8 hissede sektör-göreli analiz yapılmaz (docs/strategies.md, evren açıklaması). Lag yüzdeliği hissenin kendi lag geçmişine göredir. Bu tabloda test yoktur.

| Hisse | Grup | Zarf | lag_20 (puan) | lag_60 (puan) | Lag yüzdeliği | Sıra |
|---|---|---|---|---|---|---|
| ASELS | grup yok | — | — | — | — | — |
| TUPRS | KIMYA_PETROKIMYA | E7 | −0,10 | 82,74 | 41,56 | 3 |
| BIMAS | PERAKENDE | E1 | 17,64 | 28,96 | 98,93 | 1 |
| THYAO | HAVAYOLU | E11 | −3,56 | 7,84 | 27,61 | 2 |
| AKBNK | BANKA | E3 | 1,48 | 0,47 | 56,29 | 2 |
| KCHOL | HOLDING | E5 | 4,06 | 19,62 | 73,31 | 1 |
| EREGL | DEMIR_CELIK | E13 | −9,42 | −19,03 | 12,27 | 2 |
| TCELL | TELEKOM | E15 | −2,18 | 2,00 | 34,82 | 2 |
| CCOLA | grup yok | — | — | — | — | — |
| MGROS | PERAKENDE | E1 | −6,39 | −20,28 | 23,93 | 2 |
| SASA | KIMYA_PETROKIMYA | E7 | −7,49 | −23,31 | 37,73 | 4 |
| TRALT | grup yok | — | — | — | — | — |
| FROTO | OTOMOTIV_DAYANIKLI | E9 | −1,26 | 1,50 | 41,56 | 2 |
| ENKAI | grup yok | — | — | — | — | — |
| PGSUS | HAVAYOLU | E11 | 3,56 | −7,84 | 72,55 | 1 |
| MPARK | SAGLIK | E19 | 9,92 | 17,25 | 75,92 | 1 |
| EKGYO | grup yok | — | — | — | — | — |
| GUBRF | KIMYA_PETROKIMYA | E7 | 0,10 | −24,70 | 38,04 | 2 |
| TURSG | grup yok | — | — | — | — | — |
| ENJSA | ELEKTRIK | E17 | 13,53 | 9,72 | 90,64 | 1 |
| TTKOM | TELEKOM | E15 | 2,18 | −2,00 | 65,34 | 1 |
| OYAKC | grup yok | — | — | — | — | — |
| AKSEN | ELEKTRIK | E17 | −13,53 | −9,72 | 9,51 | 2 |
| ISMEN | grup yok | — | — | — | — | — |
| ARCLK | OTOMOTIV_DAYANIKLI | E9 | −5,01 | 1,72 | 35,58 | 3 |
| ECILC | SAGLIK | E19 | −9,92 | −17,25 | 24,23 | 2 |
| MAVI | PERAKENDE | E1 | −11,26 | −8,68 | 14,11 | 3 |
| PETKM | KIMYA_PETROKIMYA | E7 | 12,35 | 23,31 | 91,41 | 1 |
| TOASO | OTOMOTIV_DAYANIKLI | E9 | 6,27 | −3,22 | 70,40 | 1 |
| KRDMD | DEMIR_CELIK | E13 | 9,42 | 19,03 | 87,88 | 1 |

## Sınırlamalar

Geride kalmanın kalıcı mı geçici mi olduğu temel ve makro veriyle ayrıca incelenmelidir (04 ve 05 raporları). Hisse getirisi temettü dahil, endeksler fiyat endeksidir (RETURN_BASIS_MISMATCH). Grupların çoğu 2–4 hisselidir; medyan küçük grupta oynaktır.

## Kaynaklar (araç zarfları)

Tam zarflar `envelopes/` klasöründedir. `research.derived` zarfları araç çıktılarından türetilen değerlerdir (ör. hisseler arası Holm).

| Zarf | Araç | Parametreler | Gate | Uyarılar |
|---|---|---|---|---|
| E1 | `rank_sector_relative_strength` | `{"as_of":"2026-09-10","group":"PERAKENDE","market":"XU100","sector_benchmark":"XU100","window":20,"windows":[5,10,20,60]}` | PASS_WITH_WARNINGS | RETURN_BASIS_MISMATCH |
| E2 | `run_backtest` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"end":"2026-09-10","group":"PERAKENDE","hold":10,"horizons":[5,10,20],"risk_free":"TCMB politika faizi (point-in…` | PASS_WITH_WARNINGS | BELOW_MONEY_MARKET, INCOMPLETE_TRADES, OVERLAPPING_SIGNALS, RETURN_BASIS_MISMATCH |
| E3 | `rank_sector_relative_strength` | `{"as_of":"2026-09-10","group":"BANKA","market":"XU100","sector_benchmark":"XBANK","window":20,"windows":[5,10,20,60]}` | PASS_WITH_WARNINGS | PEER_ONLY_IN_GROUP, RETURN_BASIS_MISMATCH |
| E4 | `run_backtest` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"end":"2026-09-10","group":"BANKA","hold":10,"horizons":[5,10,20],"risk_free":"TCMB politika faizi (point-in-tim…` | PASS_WITH_WARNINGS | BELOW_MONEY_MARKET, LOW_SAMPLE, OVERLAPPING_SIGNALS, RETURN_BASIS_MISMATCH |
| E5 | `rank_sector_relative_strength` | `{"as_of":"2026-09-10","group":"HOLDING","market":"XU100","sector_benchmark":"XU100","window":20,"windows":[5,10,20,60]}` | PASS_WITH_WARNINGS | PEER_GROUP_SMALL, PEER_ONLY_IN_GROUP, RETURN_BASIS_MISMATCH |
| E6 | `run_backtest` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"end":"2026-09-10","group":"HOLDING","hold":10,"horizons":[5,10,20],"risk_free":"TCMB politika faizi (point-in-t…` | PASS_WITH_WARNINGS | BELOW_MONEY_MARKET, LOW_SAMPLE, OVERLAPPING_SIGNALS, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| E7 | `rank_sector_relative_strength` | `{"as_of":"2026-09-10","group":"KIMYA_PETROKIMYA","market":"XU100","sector_benchmark":"XU100","window":20,"windows":[5,10,20,60]}` | PASS_WITH_WARNINGS | RETURN_BASIS_MISMATCH |
| E8 | `run_backtest` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"end":"2026-09-10","group":"KIMYA_PETROKIMYA","hold":10,"horizons":[5,10,20],"risk_free":"TCMB politika faizi (p…` | PASS_WITH_WARNINGS | BELOW_MONEY_MARKET, INCOMPLETE_TRADES, OVERLAPPING_SIGNALS, RETURN_BASIS_MISMATCH |
| E9 | `rank_sector_relative_strength` | `{"as_of":"2026-09-10","group":"OTOMOTIV_DAYANIKLI","market":"XU100","sector_benchmark":"XU100","window":20,"windows":[5,10,20,60]}` | PASS_WITH_WARNINGS | RETURN_BASIS_MISMATCH |
| E10 | `run_backtest` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"end":"2026-09-10","group":"OTOMOTIV_DAYANIKLI","hold":10,"horizons":[5,10,20],"risk_free":"TCMB politika faizi …` | PASS_WITH_WARNINGS | BELOW_MONEY_MARKET, INCOMPLETE_TRADES, OVERLAPPING_SIGNALS, RETURN_BASIS_MISMATCH |
| E11 | `rank_sector_relative_strength` | `{"as_of":"2026-09-10","group":"HAVAYOLU","market":"XU100","sector_benchmark":"XU100","window":20,"windows":[5,10,20,60]}` | PASS_WITH_WARNINGS | PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| E12 | `run_backtest` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"end":"2026-09-10","group":"HAVAYOLU","hold":10,"horizons":[5,10,20],"risk_free":"TCMB politika faizi (point-in-…` | PASS_WITH_WARNINGS | BELOW_MONEY_MARKET, OVERLAPPING_SIGNALS, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| E13 | `rank_sector_relative_strength` | `{"as_of":"2026-09-10","group":"DEMIR_CELIK","market":"XU100","sector_benchmark":"XU100","window":20,"windows":[5,10,20,60]}` | PASS_WITH_WARNINGS | PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| E14 | `run_backtest` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"end":"2026-09-10","group":"DEMIR_CELIK","hold":10,"horizons":[5,10,20],"risk_free":"TCMB politika faizi (point-…` | PASS_WITH_WARNINGS | BELOW_MONEY_MARKET, OVERLAPPING_SIGNALS, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| E15 | `rank_sector_relative_strength` | `{"as_of":"2026-09-10","group":"TELEKOM","market":"XU100","sector_benchmark":"XU100","window":20,"windows":[5,10,20,60]}` | PASS_WITH_WARNINGS | PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| E16 | `run_backtest` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"end":"2026-09-10","group":"TELEKOM","hold":10,"horizons":[5,10,20],"risk_free":"TCMB politika faizi (point-in-t…` | PASS_WITH_WARNINGS | BELOW_MONEY_MARKET, INCOMPLETE_TRADES, OVERLAPPING_SIGNALS, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| E17 | `rank_sector_relative_strength` | `{"as_of":"2026-09-10","group":"ELEKTRIK","market":"XU100","sector_benchmark":"XU100","window":20,"windows":[5,10,20,60]}` | PASS_WITH_WARNINGS | PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| E18 | `run_backtest` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"end":"2026-09-10","group":"ELEKTRIK","hold":10,"horizons":[5,10,20],"risk_free":"TCMB politika faizi (point-in-…` | PASS_WITH_WARNINGS | BELOW_MONEY_MARKET, INCOMPLETE_TRADES, OVERLAPPING_SIGNALS, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| E19 | `rank_sector_relative_strength` | `{"as_of":"2026-09-10","group":"SAGLIK","market":"XU100","sector_benchmark":"XU100","window":20,"windows":[5,10,20,60]}` | PASS_WITH_WARNINGS | PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| E20 | `run_backtest` | `{"as_of":"2026-09-10","cost_per_side":0.0025,"end":"2026-09-10","group":"SAGLIK","hold":10,"horizons":[5,10,20],"risk_free":"TCMB politika faizi (point-in-ti…` | PASS_WITH_WARNINGS | BELOW_MONEY_MARKET, INCOMPLETE_TRADES, OVERLAPPING_SIGNALS, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH |
| E21 | `research.derived` | `{"inputs":["E10","E12","E14","E16","E18","E2","E20","E4","E6","E8"],"name":"sector_catch_up h=10 (gruplar): hisseler arası Holm"}` | PASS |  |
