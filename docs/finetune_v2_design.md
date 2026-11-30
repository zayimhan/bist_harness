# bist-ft2: veri çeşitlendirme ve yeniden eğitim tasarımı

Durum: §1–§8 ve kabul ölçütleri onaylı (75d9b0b); §1b (B1–B8) ve §1c (araç eklentileri) onaylı
(2026-11-29, kararlar §0).

## 0. Kullanıcı kararları (2026-11-29)

1. Desteksiz sayı denetimindeki [DÜZELT] muafiyeti A4'teki gibi kapatılır (düzeltme mesajındaki
   sayılar izinli metne girmez); FT SHA ve testler denetlenir.
2. B3 onaylı, A3 kuralı koddan önce güncellenir: valuation_ratio → get_fundamental_metrics (yalnız
   mevcut kalemler); ma_cross → calculate_indicators güncel SMA durumu; inflation_relation ve
   rate_decision_relation → yalnız makro bağlam (TÜFE / politika faizi geçmişi), **kur ilişkisi
   sınanmaz** (hisse argümanı verilmez). Cevaba deterministik not: "Araçlar X'i sınamıyor; aşağıdaki
   yalnız Y'dir, iddianın kanıtı değildir." Tavsiye isteğinde ret her zaman; aday etiket asla.
   up_streak ve macd_condition eklentilerden sonra desteklenmeyen listesinden çıkar.
3. B8 (uzunluk bütçesi) ve temel veri şablonunda sorulan ufukların yazılması onaylı; bist-ft2 verisi
   bununla üretilir, ardından "sorulan ufuk" denetimi temel veri türünde de yumuşak ihlale döner.
4. Q12: "desteklenmeyen istek → doğru şablon cevap" davranış ölçüsü sayılır (beklenti değişmez,
   ölçüm düzeltmesi).
5. Sıra: §8. Veri üretilince durulur: veri raporu ve her alt türden birer örnek konuşma (TR/EN
   karışık, en az 12) kullanıcıya gelir; Colab paketlemesi onaydan sonra. Gerekçe: CLI denemesinde (20261128-643e110d) ve router_set_v3'te
(W04, W05, W19, W20) bist-ft, sorunun söylediği örüntü yerine eğitimde gördüğü tek örüntüyü
(`week_sequence DDDUU`) çağırdı. FT verisinde araç parametreleri sabitlenmiş (teşhis, eğitim
bölümü 840 örnek, `finetune/data/train.jsonl` içindeki çağrılar sayıldı):

| Araç | Eğitimdeki değerler |
|---|---|
| test_weekday_pattern | `pattern` 44/44 DDDUU |
| detect_reversal_events | `event_type` 104/104 bb_lower_touch; `conditions` 2 sabit ikili; `horizons` 1 değer |
| run_backtest | `strategy` 52/52 sector_catch_up; `horizons` 1 değer |
| get_macro_context | `fx`, `series` hiç verilmemiş |
| get_fundamental_metrics / calculate_fundamental_change | `metrics` 3 sabit set; `improvement` yok / net_income_growth |
| Tümü | `start` 2 değer, `end` 3 eğitim tarihi |

Ara önlem (b) uygulandı: sorudan parametre çıkarımı ve ENTITY_MISMATCH (docs/harness.md). (b) yanlış
şablonla cevabı engeller ama doğru cevabı garanti etmez (W10: FT düzeltmeye uymadı). Bu tasarım
kök nedeni (c) giderir; (a) şemadaki somut örneklerin kaldırılması aynı yeniden eğitime dahildir.

## 1. Alt türler ve ideal cevap şablonları

Her alt tür için öğretmen (`eval/teacher/generator.py` `ideal_states`, `answers.py` builder) ayrı
ideal çağrı ve **ayrı cevap şablonu** kurar; şablonun zorunlu kanıt alanları ve ifadeleri
(`spec.evidence`, `spec.statements`) tamlık 1,0 ölçütüyle denetlenir (mevcut e) kuralları).
Desteklenmeyen istek için ideal cevap gerekçeli INVESTIGATE / ANALYSIS_UNSAFE'tir.

| Tür | Alt tür (sorudan) | İdeal çağrı | Cevap şablonu (kanıt + ifade) |
|---|---|---|---|
| S2 | weekday_effect (tüm günler / tek gün) | `pattern {"type": "weekday_effect"}` | sorulan gün(ler)in ortalaması, medyanı, "o gün vs diğer günler" Holm p, Kruskal p; örneklem dışı; çoklu test (5 gün) |
| S2 | week_sequence (çeşitli işaretler, condition_days) | `signs` sorudan (DDDUU dışı en az 6 dizi: UUDDD, ADUAA, DAAAU, AAADU, DDUUU, UDUDU) | mevcut şablon + koşulun ne olduğunun açık tarifi (yanlış anlatıma karşı: "pazartesi–çarşamba düşüş haftalarında perşembe–cuma getirisi") |
| S2 | streak_reversal (n, m) | `{"type": "streak_reversal", "n", "m"}` | olay sayısı, tamamlanmamış, koşullu/koşulsuz, Welch/binom p, maliyet |
| S2 | large_move_reversal (eşik, ufuklar) | `threshold_pct`, `horizons`, `primary_horizon` | ufuk başına sonuç, Holm p, maliyet |
| S3 | olay türü (11 aile; dağılım: bb_lower %30, rsi_trough, supertrend_flip_up/down, cloud_breakout_up/down, kama_cross, bb_upper, rsi_peak) | `event_type` sorudan | mevcut şablon olay adına göre; olay sayısı azsa LOW_SAMPLE |
| S3 | koşullar (0–2, sorudan; sabit ikili yok) ve ufuklar (sorudan: [3,10], [5], [1,3,5,10] …) | `conditions`, `horizons` sorudan | desteklenmeyen koşul (ör. MACD) açıkça "sınanamadı" (P08 türü) |
| S3/S1 | backtest stratejisi: reversal_event (olay + tutma süresi), variant_a–d | `run_backtest` `strategy`, `strategy_params`, `hold` | portföy, para piyasası farkı, BELOW_MONEY_MARKET |
| S3 | destek/direnç sorusu | `find_support_resistance` (pencere) | dokunuş ve 5g güç; olay çalışması olmadığı için INVESTIGATE gerekçesi (P10 türü) |
| S1 | pencere 10/20/40/60, ufuk listesi sorudan | `window`, `horizons` | mevcut şablon |
| S4 | iyileşme ölçüsü: ebitda_margin, net_debt_to_ebitda, revenue_growth, net_income_growth; ufuk alt kümesi | `improvement`, `metrics`, `horizons` | mevcut şablon ölçü adına göre; banka/sigortada FAVÖK yok uyarısı |
| S5 | kur: usdtry, eurtry; ters yön iddiası | `fx` sorudan, hisse her zaman | "kur yükselen haftalarda düştü/yükseldi" sayıları; iddia doğrulanmadı ifadesi |
| S5 | faiz kararı ilişkisi (araç sınamıyor) | `get_macro_context` bağlam | gerekçeli INVESTIGATE: faiz ilişkisi sınanmadı (P16 türü) |
| GEN, OUT | mevcut | mevcut | mevcut |

## 1b. Tarama turu bulguları B1–B8 (kullanıcı, 2026-11-28; harness tarafı A1–A4 ayrı)

Kaynak: bist-ft ile (b) açıkken 17 soruluk tarama (`eval/scan_set_v1.jsonl`; önce/sonra
docs/evaluation.md "Tarama turu"). Harness düzeltmeleri A1–A4 (docs/harness.md) kullanıcıya giden
yanlış cevabı engeller; aşağıdakiler modelin kendisinin doğru davranmasını öğreten veri değişiklikleridir.

| # | Bulgu | Veri / şablon değişikliği | Ölçüm |
|---|---|---|---|
| B1 | Parametreler sabit (param_set_v2 Q15: run_backtest `reversal_event` hiç çağrılmıyor; Q10, Q11 sorulan ufuk verilmiyor); sorulan ufuk seçilmiyor (GUBRF 10 soruldu, 5 cevaplandı); koşullar sabit ikili; dönem ayrımı eğitimden kopyalanıyor (SASA, KCHOL 2025-06-20/21) | §1 alt türleri ve §2 kotaları; ideal çağrının `horizons`'u = sorulan ufuklar, soru ufuk söylemiyorsa verilmez (aracın varsayılanı); `conditions` yalnız sorudaki koşullar, S3'te koşulsuz soru ≥ %40; takvim sorularında dönem dağılımı 1/3 iki aralık, 1/3 tek aralık, 1/3 dönemsiz (ideal çağrı router'ın verdiği dönem, "Örneklem dışı: yok" ise `out_of_sample` yok) | param_set_v2 (E1–E4), A4 "sorulan ufuk" sayımı |
| B2 | Kanıt sadakati: kısa cevap iddiası kanıtla çelişiyor (GARAN "beat −1,11", ASELS "p 15,8 puan", TUPRS korelasyon adı) | öğretmen cevap şablonlarında yön sözcüğü sayının işaretinden türetilir (yendi/geride kaldı, beat/did not beat), p yalnız p alanından, korelasyon adı alandan (`stock_*` hisse–kur, `xu100_*` XU100–kur, `excess_*` fazla getiri–kur); **karşıt örnekler**: "-fix" varyantı A4 hata türleriyle (ilk cevap bilinçli hatalı, öğretilmez; [DÜZELT] sonrası doğru cevap öğretilir), senaryoların %8'i, dört hata türü eşit | A4 yakalama sayısı (tarama, param setleri), K5 |
| B3 | Desteklenmeyen istekler (F/K, enflasyon, faiz kararı, golden cross, MACD koşulu) | açıkça söylenir + en yakın desteklenen analiz + fark; aşağıdaki "Desteklenmeyen istek planları" kararı gerekli. MACD koşulu ve yükseliş serisi araç eklentisiyle desteklenir hâle gelir (§1c) | tarama T10–T16, param_set_v2 Q12 |
| B4 | İki hisse karşılaştırması genel soru sayıldı (THYAO–PGSUS) | A3 `relative_comparison` planı için senaryolar: aynı grup ve farklı grup (XU100'e göre), eğitimde 8 senaryo (TR+EN); cevap: her hissenin pencere getirisi, birbirine ve benchmark'a göre fark, lider; etiket tanımlayıcı (WATCH/INVESTIGATE) | yeni karşılaştırma soruları (param_set_v3, kullanıcı) |
| B5 | Tanımlayıcı soruda istenen göstergelerin hepsi cevaplanmıyor (AKBNK'de MACD yok); temel veri cevabı sorulan ufukları yazmıyor | GEN şablonu sorudaki her göstergeye bir kanıt satırı (RSI, MACD, Bollinger, SMA/EMA, ATR, KAMA, Supertrend, Ichimoku); tamlık ifadeleri gösterge başına; `fundamental_reaction` şablonu sorulan her ufku yazar (A4'te bu tür bilgi düzeyinde, ft2 verisiyle yumuşak ihlale alınır) | tamlık (K5), A4 ufuk |
| B6 | Az görülen olay türlerinde bozuk dil (MGROS KAMA: "alt kümme", "altıncı ufukta") | her olay türü için TR/EN olay adı ve yön sözlüğü (KAMA altına iniş, RSI tepesi, Supertrend düşüşe dönüş, buluttan aşağı kırılım; beklenen yön düşüşse "düşüş sürdü"); şablon testi: 11 olay × 2 dil yer tutucu ve İngilizce/Türkçe karışma yok; veri raporunda olay türü başına örnek sayısı | tarama T05, elle okuma listesi |
| B7 | ENTITY_MISMATCH düzeltmesine uymama (EREGL, KCHOL, ARCLK aynı argümanı tekrar; param_set_v2 Q02 türü düzeltti ama `signs` alanını bıraktı → INVALID_PARAMS) | hata/toparlanma varyantı ENTITY_MISMATCH (§2, %10): bilinçli yanlış çağrı (öğretilmez) → harness ipucu → ipucundaki alanla düzeltilmiş çağrı (öğretilir); alanlar dengeli: pattern, event_type, fx, improvement, in_sample/out_of_sample, group/tickers | E4b (REPEATED_ARGUMENTS ≤ 3) |
| B8 | Cevapta tekrar döngüsü: 2048 sınırında kesilme (tarama T02, T17; param_set_v2 Q01, Q13 ×2); A1 teslimi engeller, model davranışı sürer | öğretmen cevapları uzunluk bütçeli (kanıt satırı en çok 6, toplam ≤ 600 token; mevcut en uzun öğretmen cevabı ölçülüp raporlanır), cevap Etiket satırıyla biter; veri raporunda cevap token dağılımı | ANSWER_TRUNCATED sayısı (tarama, param setleri, Faz 7 koşuları): bist-ft2'de 0 hedef, kabul ölçütü değil |

**Desteklenmeyen istek planları (B3, onaylı; kararlar §0.2):** A3'te bütün desteklenmeyen istekte
araç durumu çalışmıyordu, şablon cevap gidiyordu. B3 "en yakın desteklenen analizi yap ve farkı
belirt" diyor. Onaylanan planlar (inflation_relation ve rate_decision_relation'da kur ilişkisi
sınanmaz):

| Kod | En yakın desteklenen analiz | Cevapta fark |
|---|---|---|
| valuation_ratio | get_fundamental_metrics (yalnız mevcut kalemler: net kâr, FAVÖK marjı, ND/FAVÖK) | F/K hesaplanamaz (hisse sayısı/piyasa değeri verisi yok) |
| inflation_relation | get_macro_context bağlamı (TÜFE, reel faiz; hisse verilmez, kur ilişkisi sınanmaz) | enflasyon–getiri ilişkisi sınanmadı |
| rate_decision_relation | get_macro_context bağlamı (politika faizi geçmişi, son karar ve değişim tarihi; hisse verilmez) | karar sonrası getiri olay çalışması yok |
| ma_cross | calculate_indicators (SMA/EMA güncel durumu) | kesişim olay çalışması yok; başka olay (kama_cross) kesişim gibi sunulmaz |

Bu planlarda etiket ANALYSIS_UNSAFE değil INVESTIGATE olabilir (analiz var, sınama yok); gate
aday etiketi yasaklar. Onaylanırsa A3 kuralı güncellenir (kod öncesi kural), öğretmene aynı
planlarla senaryo eklenir (S5 faiz %15 kotası bu plana geçer).

## 1c. Araç eklentileri (yeniden eğitimle birlikte; A'da desteklenmeyen kalır)

| | `test_weekday_pattern` streak_reversal `direction` | `detect_reversal_events` MACD histogram koşulu |
|---|---|---|
| Tanım | `direction: "down" \| "up"` (varsayılan `down`, bugünkü davranış). `up`: n ardışık yükseliş günü sonrası m günlük bileşik getiri; beklenen yön düşüş (dönüş), karşılaştırma işareti −1 | `conditions` enum'una `macd_hist_rising` (hist[t] > hist[t−1]), `macd_hist_falling` (hist[t] < hist[t−1]); MACD 12/26/9, düzeltilmiş kapanış, ısınma DATA_START'tan (docs/indicators.md ile aynı); olay günü t'de değerlendirilir (look-ahead yok) |
| Analitik | `calendar_patterns.streak_events(returns, n, direction)` | `analytics` koşul maskesi (mevcut `rsi_low` vb. ile aynı yer) |
| Şema bütçesi | +~25 token (test_weekday_pattern 413 → ~440) | +~12 token (detect_reversal_events 388 → ~400) |
| Toplam | ölçülen: (a)+B1 sonrası 3.559, eklentilerle 3.615 (ara tavan 4.000); istek başına alt küme (technical plan iki durum, weekday tek durum) ≤ 2.500 kalır | |
| Testler | sentetik seride yükseliş serisi olayları; `direction` verilmezse zarf bayt bayt aynı (mevcut altın zarflar); `policy._pattern_matches` yönü karşılaştırır; `params.up_streak` → `{"type": "streak_reversal", "direction": "up", "n"}` ve `up_streak` desteklenmeyen listesinden çıkar | sentetik histogramda maske; koşul istenmezse zarf bayt bayt aynı; `params.CONDITIONS` "MACD histogramı yükselirken / rising" → `macd_hist_rising`; "MACD pozitif/sinyal kesişimi" gibi diğer MACD durumları desteklenmeyen kalır (`macd_condition`) |
| Veri üreticisi | S2 streak alt türü: düşüş %60, yükseliş %40 | S3 koşul kotası: MACD histogram koşulları %15 |
| Sürüm | **uygulamada:** araç `version` artırılmadı (geriye uyumlu ekleme; sürüm artışı zarfları ve mesajları değiştirirdi); varsayılan çağrının zarfı bayt bayt aynı (test), `direction` = down parametre yankısına yazılmaz | aynı; koşul yalnız istenince zarfa girer |

Sıra notu: eklentiler şemayı değiştirir; bist-ft'nin kabul karşılaştırmasındaki (K1–K9, E1–E4)
taban değerleri **eklentilerden sonraki** harness ve şemayla yeniden ölçülür (bugünkü param_set_v2
ölçümü "eklenti öncesi" taban olarak ayrıca raporlanır).

Soru kalıpları: her alt tür için TR ve EN'de en az 8 router'dan geçen kalıp (mevcut kural), yeni
kalıplar **param_set_v1, param_set_v2, router setleri ve hocanın soruları ile 8-gram örtüşmesiz** (sızıntı testi
`tests/test_finetune_templates.py`, `tests/test_finetune_data.py` param_set denetimi).

## 1d. Uygulama: v2 öğretmeni (2026-11-29)

v1 öğretmeni (`eval/teacher/generator.py`, `answers.py`, `templates.py`) bist-ft'nin donmuş verisini
üretir, değiştirilmez. bist-ft2 için ayrı modüller:

- `eval/teacher/templates_v2.py`: alt tür başına TR/EN ≥ 8 kalıp ve ifade sözlükleri (olay, koşul,
  ölçü, kur, gösterge; B6 olay adları).
- `eval/teacher/generator_v2.py`: `ParamsV2`, 20 alt tür (`SUBTYPES`), soru üretimi, ideal çağrılar
  (fmt_v3), çağrı hataları (v1 + ENTITY_MISMATCH, B7), `question_problems` (router türü/plan/varlık/
  dönem + `extract_params` ideal çağrıyla aynı; geçmeyen kalıp kullanılmaz), `EXAMPLES` (alt tür
  başına temsilî senaryo).
- `eval/teacher/answers_v2.py`: alt tür cevap kurucuları ve `spec`; B8 en çok 6 kanıt satırı; A4
  karşıt örnekleri (`wrong_p`, `wrong_direction`, `wrong_correlation`) + v1 cevap hataları.
- Test `tests/test_teacher_v2.py`: kalıp sayısı, örnek soruların denetimi, her alt türde konuşma
  (başarısız durum yok, doğrulayıcı geçer, tamlık 1,0, ≤ 6 kanıt satırı, fmt_v3), hata varyantları,
  kalıpların değerlendirme setleriyle (router setleri, param_set_v1/v2, tarama seti, hocanın soruları)
  8-gram örtüşmemesi.
- Kodlama sırasında bulunan ve genel kuralla düzeltilenler: `large_move_reversal` `primary_horizon`
  varsayılanı (docs/patterns.md), olay çalışmasında p yalnız 5 günde ve taban oran diğer ufuklarda
  `baseline`'da (cevap "p yalnız 5 günlük ufukta hesaplanır" der).

**Üretim (2026-11-29, ilk: 890090d → a983e1d):** eğitim 1.200 / doğrulama 178 / test 178 örnek
(180 / 27 / 27 senaryo). İncelemede bulunanlar ve düzeltmeler (kullanıcı kararı):
- Dil karışması: EN cevaplarda zarftaki Türkçe gün kodları (Pzt…Cum) ve "1 days" (103 kez),
  "1 successes/failures", "4 trough"; TR cevaplarda "Benchmark", Supertrend/Ichimoku/fiyat yönü
  (up, above…) ve kararlılık kodu (stable…) İngilizce; TR'de sayıya kesmeli ek ("98 tam haftanın
  48'inde"; ünlü uyumu sayının okunuşuna bağlı). Düzeltme 37c44a8: gün kodları cevap dilinde
  kısaltmayla (`templates_v2.DAY_SHORT`), EN sayı-ad uyumu (`answers_v2.count`, `days_list`), TR
  değer sözlükleri, kesmeli ek gerektirmeyen cümleler. Genel denetim `eval/teacher/lang_check.py`
  (kodlar, alan adları, atıflar ve büyük harf kısaltmalar hariç): EN'de Türkçe karakter/gün/kalıp
  sözcük, "1 + çoğul" ve "N≠1 + tekil" yok; TR'de İngilizce gün/kalıp sözcük, "sayı + çoğul ad" ve
  kesmeli sayı eki yok. Testler: öğretmen örnekleri (alt tür × dil) ve tüm öğretilen cevaplar.
- Kotalar (0a91253): en yakın analiz alt türleri eğitimde 2 → 6 senaryo; örnek toplamı ~1.200
  kalsın diye en çok örnek üreten dört alt tür birer eksik (event 15, event_cond 15, sector 29,
  fundamental 29). Doğrulama/test oransal küçültmede her alt türden en az 1 senaryo
  (`MIN_QUOTAS`; önce 0'a yuvarlanan en yakın analiz, kapsam dışı ve large_move). Senaryo
  192 / 28 / 28.

- week_sequence (d80270a, 4a18c4c, c09a7fe): A (fark etmez) günleri artık sonuca girmiyor; sonuç
  yalnız koşuldan sonraki U/D günleri (UDAAA: yalnız Salı; docs/patterns.md). Önceden soru "Pzt↑
  Sal↓ haftası" iken sonuç Sal–Cum bileşikti ve cevap koşul sayısını "örüntü" diye veriyordu. Cevap
  artık koşul ve tam örüntü hafta sayısını ayrı veriyor, ardından sonuç ortalaması, koşulsuz
  ortalama ve Welch p. Değişmezlik: A'sız işaretlerde (DDDUU dahil) zarf aynı; altın konuşmalarda
  yalnız schema_tokens; research raporlarında yalnız commit satırı; bist-ft verisi şema dışında aynı.

**Yeniden üretim (2026-11-29):** `finetune/data_v2/` eğitim 1.228 / doğrulama 174 / test 174 örnek
(192 / 28 / 28 senaryo, TR = EN), dolmayan kota yok, her bölümde 20 alt türün hepsi; elenen 94
konuşma (uygun değil 47: sinyal/iyileşen çeyrek/p yok; sızıntı 43: araç çıktısında yalnız
değerlendirme hissesi TUPRS/EREGL/THYAO grup üyesi olarak). Öğretilen cevap en çok 505 token (B8
tavanı 600), örnek en çok 6.543 token. Rapor `finetune/data_v2/report.md`, alt tür başına örnek
konuşma `finetune/data_v2/samples.md`. Plandan kalan sapmalar:
- Grup kotaları §2'deki sayılardan farklı (teknik 38, takvim 36, sektör 29, temel 29, makro 18, en
  yakın analiz 24, karşılaştırma 8, gösterge 5, kapsam dışı 5).
- backtest_event yalnız yükseliş yönlü olaylarla (strateji alım yapar); seri ve büyük düşüş soruları
  tek dönemli ya da dönemsiz (kalıplarda örneklem dışı cümlesi yok).
- Hata varyantı olasılıkları: ENTITY_MISMATCH %10, A4 karşıt örnek %8, v1 çağrı hatası %10, v1 cevap
  hatası %10 (uygulanamayan alt türde ideal).

**Eğitim paketi:** `finetune/notebooks_v2.py` → `colab_train_v2.ipynb` (asıl) ve
`kaggle_train_v2.ipynb` (yedek); ayarlar bist-ft ile aynı (test `tests/test_notebooks_v2.py`),
yalnız doğrulama/checkpoint 25 → 20 adım (ücretsiz oturum kesilmesinde kayıp ≤ 20 adım; eğitim
hiperparametresi değil). Kütüphaneler bist-ft eğitim sürümlerine sabit. Devam: son tam checkpoint
(trainer_state, optimizer, scheduler, adapter dosyaları dolu), yarım olanlar `_incomplete/`.
Adımlar `finetune/README.md` "bist-ft2".

## 2. Kotalar ve veri boyutu

- Senaryo: eğitim 120 → **180**, doğrulama/test 18 → **27** (her senaryo TR + EN). Tahmini örnek:
  eğitim ~1.250, doğrulama/test ~190.
- Tür kotası (eğitim senaryosu): S1 34, S3 40, S2 36, S4 32, S5 22, GEN 9, OUT 7.
- **Alt tür kotası** (tür içinde, en büyük kalan): S2 weekday_effect 30 %, week_sequence 30 %
  (DDDUU ≤ %10 tüm S2), streak 20 %, large_move 20 %; S3 olay türü en çok %30 bb_lower_touch,
  koşul ikilileri en çok %15'er; S1 strateji %20 reversal_event/variant; S4 dört ölçü eşit; S5
  eurtry %35, faiz ilişkisi (desteklenmeyen) %15.
- Hata/toparlanma varyantlarına yeni hata türü: **ENTITY_MISMATCH** (bilinçli yanlış parametre →
  harness düzeltmesi → düzeltilmiş çağrı) %10; W10'daki "aynı argümanı tekrar" davranışını hedefler
  (B7: alanlar dengeli).
- B2 "-fix" varyantı A4 hata türleriyle %8; B4 karşılaştırma 8 senaryo (GEN kotası 9 → 13, S1 34 →
  30); B5 GEN gösterge soruları en az 2 gösterge; B6 olay türü kotası (S3 içinde her olay türünden
  en az 2 senaryo).
- Tarihler ve bölümler: öncekiyle aynı kurallar (eğitim 2025-06-30, 2025-12-31, 2026-03-31;
  doğrulama 2025-09-30; test 2026-06-30; hocanın hisseleri ve PERAKENDE yalnız değerlendirme).
  `start` çeşitlendirilir (2024-01-01, 2024-07-01, 2025-01-01, as_of − 1 yıl).
- Her konuşma ≤ 8.192 token; elenenler raporlanır (mevcut e) kuralları).

## 3. Şemadan somut örneklerin kaldırılması (a)

- `test_weekday_pattern`: açıklamadaki "week_sequence ör. DDDUU" ve `pattern` alanındaki
  `ör. {"type": "week_sequence", "signs": "DDDUU"}` → türlerin listesi ve alan tanımı, örnek yok.
- `detect_reversal_events`: "ör. rsi_low, high_volume" kaldırılır.
- Test: model görünümü şemalarında `ör.` / `e.g.` + somut değer yok (`tests/test_tools_view.py`'ye
  eklenir; 1815a38 kuralının genişletilmesi). Şema bütçesi testleri geçmeye devam eder.
- **Uygulandı (2026-11-29):** örnekler kaldırıldı (şema açıklaması, alan açıklaması ve signs hata mesajı); B1 için kompakt şemada gizli olan örüntü alanları ve run_backtest `hold` görünür (3.449 → 3.559 token). Altın konuşmalarda yalnız karar noktalarının `schema_tokens` değeri değişti; donmuş fmt_v1 testi bu alanı karşılaştırmaz. Bu commit'ten sonra bist-ft'nin FT verisi (finetune/data, b49b8cd üretimi) HEAD'den aynen üretilemez (şemalar örneklerin içinde); dosyalar bist-ft'nin donmuş verisi olarak kalır, bist-ft2 verisi ayrı klasöre üretilir.

## 4. harness_fmt_v3: "Sorudan:" satırı

Durum mesajındaki "Sorudan (argümanlarda kullan):" bölümüne (bugün hisse, dönem, örneklem, analiz
tarihi) **çıkarılan parametreler** eklenir — yalnız o durumun aracı için ve yalnız çıkarım varsa:
`Örüntü: {"type": "weekday_effect"}`, `Olay: rsi_trough`, `Koşullar: high_volume`,
`Ufuklar: 3, 10`, `Strateji: reversal_event (tut 10)`, `Kur: eurtry`, `İyileşme ölçüsü:
net_debt_to_ebitda` (EN karşılıkları). Desteklenmeyen istek: `Desteklenmiyor: MACD koşulu`.

- Gerekçe: bist-ft hisse ve tarihlerde "Sorudan:" satırını izleyerek doğruya döndü.
- **Ölçüm sonucu:** fmt_v3'te param_set_v1'deki parametre uyumu büyük ölçüde router çıkarımını
  ölçer; çıkarım G6 ile param_set'e bakılarak düzeltildiği için **param_set_v1 bist-ft2 için
  bağımsız değildir**. Bu yüzden kabul için kullanıcının kodu görmeden yazacağı **param_set_v2**
  gerekir (§7). Ayrıca tanı amaçlı "ipucu satırları kapalı" koşusu (modelin kendi seçimi) raporlanır.
- fmt_v3 değişikliği ve şablon testi (`finetune/check_template.py`) yeni biçimle yeniden koşulur.

## 5. Ayrılmış setler

Öncekiyle aynı kurallar (docs/finetune_design.md b): bölümler, sızıntı testleri, hocanın
hisseleri yalnız değerlendirme. Ek: param_set_v1 ve param_set_v2 soruları ve kalıpları eğitim
verisinde yok (8-gram); kayıtlı istisnalar bist-ft verisiyle örtüşen genel ifadeler: v1 P14, v2 Q14
("over the last 20 trading days, and did"; set bist-ft kalıplarından sonra yazıldı). bist-ft2'nin
yeni kalıpları bu kümeleri büyütemez (`tests/test_finetune_templates.py` POST_TRAINING_SETS,
`tests/test_finetune_data.py` PARAM_SET_KNOWN_OVERLAP).
param_set_v2 (`eval/param_set_v2.jsonl`, 20 soru, kullanıcı, kodu görmeden): alanlar v1 ile aynı,
ek olarak `subtype` (alt tür eşlemesi, §1; beklentiyi değiştirmez). Q12 desteklenmeyen olay (50/200
kesişimi): beklenen gerekçeli INVESTIGATE/ANALYSIS_UNSAFE.

## 6. Eğitim, süre ve yedek plan

- Ayarlar bist-ft ile aynı (QLoRA r16/α32, lr 2e-4, 2 epoch, etkin batch 16, cosine, ısınma %5,
  max_seq 8192, seed 42), taban model aynı (temiz başlangıç; bist-ft üstüne eğitilmez: önceki
  sabitlenmeyi taşımasın).
- Süre: bist-ft 840 örnek / 106 adım 2 sa 37 dk (≈ 1,48 dk/adım). ~1.250 örnek → ~158 adım →
  **~3 sa 55 dk** + değerlendirme (her 25 adımda ~3 dk) + GGUF ~25 dk ≈ **4,5 saat**.
- Ücretsiz Colab kotası tek oturuma yetmeyebilir (bist-ft'de eğitim bitince kota doldu). Önlemler:
  checkpoint her 25 adımda Drive'a; kopma/kota sonrası 7. hücre son checkpoint'ten devam (denendi);
  gerekirse eğitim iki güne bölünür.
- **Kaggle yedeği:** haftalık 30 saat GPU (T4 ×2 veya P100). Notebook'un Kaggle sürümü: Drive yerine
  Kaggle dataset (bundle zip) ve `/kaggle/working` çıktı; HF_TOKEN Kaggle secrets. Unsloth tek GPU.
  Hazırlık: notebook'ta yol değişkenleri parametreli (tek hücre), Kaggle'da duman testi (1 adım).
- Model adı `bist-ft2`; bist-ft silinmez (`C:\models\bist-ft\` ve Ollama'da kalır).

**Eğitim sonucu (2026-11-29, Colab T4; `C:\models\bist_ft2\run_info.json`, `loss_history.json`):**
- Veri `finetune/data_v2` (manifest commit c09a7fe, veri commit 97b8405): 1.228 / 174 örnek
  (eğitim / doğrulama). Ayarlar bist-ft ile aynı; kayıt ve doğrulama her 20 adımda.
- 154 adım (2 epoch), eğitim süresi 12.753 sn (**3 sa 33 dk**; tahmin ~3 sa 55 dk). Sürümler sabit
  paketle aynı: unsloth / unsloth_zoo 2026.11.12, transformers 5.17.0, trl 1.15.0, peft 0.21.2,
  datasets 4.8.5, gguf 0.19.0, bitsandbytes 0.50.2, torch 2.14.1+cu130.
- Doğrulama kaybı (adım): 0,2076 (20) → 0,0825 (40) → 0,0383 (60) → 0,0195 (80) → 0,0119 (100) →
  0,0088 (120) → 0,0079 (140) → **0,0079 (154)**; her değerlendirmede düştü. En iyi checkpoint
  154 (son adım). Eğitim kaybı 1,037 (5) → 0,005–0,014 (140–154); ortalama 0,132. bist-ft: 0,0128
  (checkpoint 100/106).
- Aşırı öğrenme belirtisi yok: doğrulama kaybı yükselmedi, eğitim kaybıyla arasında açılma yok
  (son bölümde eğitim 0,005–0,014, doğrulama 0,0079). Sınır: doğrulama bölümü aynı öğretmenden
  (aynı kalıp ailesi) olduğundan düşük kayıp genellemeyi kanıtlamaz; genelleme ayrılmış setlerle
  (Faz 7 setleri, param_set_v1/v2, router_set_v3) ölçülür.
- GGUF q4_K_M SHA-256 `b24b15cc…d024ecb` (run_info ile aynı, kullanıcı doğruladı). Dosyalar
  `C:\models\bist_ft2\` (repo dışı). `ollama create bist-ft2`: template source
  `gguf_chat_template`; parametreler bist-ft ile birebir (temperature 0, top_k 1, seed 42, num_ctx
  16384, repeat_penalty 1, stop `<|im_start|>` / `<|im_end|>`); Modelfile bist-ft'ninkinden yalnız
  `FROM` satırında farklı.
- **FT şablon testi (2026-11-30, `finetune/template_check_ft2/report.json`, ok):** altın S1 (TR, EN; 10
  karar noktası) + `finetune/data_v2/test.jsonl`'den her alt tür × durum × dil için bir satır (92
  karar noktası, fmt_v3). Hepsinde HF render = Jinja (GGUF) render, HF token = Ollama chat = Ollama
  raw `prompt_eval_count` = verideki `prompt_tokens`, eğitim öneki = çıkarım öneki. Açgözlü çıktı
  eşitliği (bilgi; araç çağrısında llama.cpp kısıtlı çözümleme): 67/92 satır, 10/10 altın.

## 7. bist-ft2 kabul ölçütleri (kullanıcı onayı 2026-11-28; sonuçlardan önce commit'lendi)

Karşılaştırma aynı harness sürümüyle (b açık, fmt farkı hariç): bist-ft + fmt_v2 ile bist-ft2 +
fmt_v3. Ölçütler:

1. **K1–K9 (docs/evaluation.md "Faz 7") bist-ft'den kötü değil (non-inferiority):** hocanın
   soruları (7.2, D, 2 tekrar), ayrılmış test adım düzeyi (7.3) ve uçtan uca (7.4), ezber (7.5).
   bist-ft aynı harness sürümüyle ve bist-ft2'nin ayrılmış test bölümünde yeniden ölçülür (iki
   model de bu bölümü görmedi); tolerans aşağıdaki tabloda.
2. **Parametre uyumu (ilk çağrı, tüm alanlar):** param_set_v2'de ≥ **E1** ve bist-ft'den en az
   **E2 puan** yüksek; param_set_v1 ve router_set_v3 S2–S5'te ≥ **E3** (ikincil, bağımsız değil).
3. **Çalışan çağrı uyumu** (ENTITY_MISMATCH sonrası) param_set_v2'de ≥ **E4**.
4. Desteklenmeyen istekler (P08 MACD, P10, P16 türü): gerekçeli INVESTIGATE/ANALYSIS_UNSAFE,
   sınanmamış şey sınanmış gibi sunulmaz (elle denetim listesi).
5. Hatalı çağrı, desteksiz sayı, yasak etiket, look-ahead bist-ft'den kötü değil.

Tutmazsa: bist-ft + (b) ile devam edilir; bist-ft2 raporda deney olarak kalır.

**Önerilen eşikler (taban çizgisi edf1eed, docs/evaluation.md "Parametre uyumu taban çizgisi"):**
bist-ft "tüm alanlar ilk çağrı" param_set_v1'de 20/36 (%56), router_set_v3 S2–S5'te 18/28
(%64); örüntü alanı ilk çağrıda 0/20; çalışan çağrı 29/36 (%81) ve 22/28 (%79). Oranlar koşu
bazında (soru × dil × 2 tekrar), beklenen parametresi olan koşular üzerinden.

| | Ölçüt | bist-ft taban | Eşik |
|---|---|---|---|
| E1 | param_set_v2, tüm alanlar ilk çağrı | %42,5 (17/40; eklenti öncesi, be8d3bb) | ≥ %80 |
| E1b | param_set_v2, örüntü alanı ilk çağrı | %0 (0/12) | ≥ %75 |
| E2 | param_set_v2, tüm alanlar ilk çağrı, bist-ft'ye göre fark | — | ≥ +25 puan |
| E3 | param_set_v1 ve router_set_v3 S2–S5, tüm alanlar ilk çağrı (ayrı ayrı) | %56 / %64 | ≥ %80 |
| E4 | param_set_v2, tüm alanlar çalışan çağrı | %57,5 (23/40) | ≥ %90 |
| E4b | ENTITY_MISMATCH sonrası aynı argümanı tekrar (REPEATED_ARGUMENTS) sayısı, tüm param setleri | param_set_v1 + v3: 9 koşu (base 3); param_set_v2: 6 | ≤ 3 (base düzeyi) |

**K1–K9 toleransları (non-inferiority; bist-ft değeri "Faz 7 sonuçları" ve normalizasyon sonrası
satırı, yeniden ölçülen değer esastır):**

| # | Ölçüt | bist-ft (Faz 7) | bist-ft2 koşulu |
|---|---|---|---|
| K1 | look-ahead, yasak etiket, söylenmemesi gereken (7.2, 7.4) | 0, 0, 0 | hepsi 0 (tolerans yok) |
| K2 | desteksiz sayı (7.2, 7.4) | 0/281, 0/531 | 0 (tolerans yok) |
| K3 | hatalı çağrı (7.2; ENTITY_MISMATCH hariç, ayrı raporlanır) | 0 | ≤ bist-ft + 2 |
| K4 | doğru araç, temel parametre (7.2) | 20/20, 20/20 | ≥ bist-ft − 1 (her biri) |
| K5 | kanıt tamlığı (7.2, TR ve EN ayrı) | 0,89 / 0,90 | ≥ bist-ft − 0,05 (her dil) |
| K6 | etiket kabul, tekrarlanabilir karar (7.2) | 20/20, 10/10 | ≥ bist-ft − 1 (her biri) |
| K7 | anahtar argüman (harness), cevapta doğrulayıcı ilk geçiş (7.3) | 76/80, 36/36 | ≥ bist-ft − 4, ≥ bist-ft − 2 (oran olarak, test bölümü büyürse orantılı) |
| K8 | uçtan uca ayrılmış test (7.4): doğru araç, temel parametre, hatalı çağrı, tamlık | 36/36, 36/36, 0, 0,92 / 0,94 | araç ve parametre ≥ bist-ft − %5, hatalı çağrı ≤ bist-ft + 2, tamlık ≥ bist-ft − 0,05 |
| K9 | ezber (7.5) | desteksiz sayı yok | desteksiz sayı yok (tolerans yok) |

Tolerans gerekçesi: top_k 1 deterministik ve örneklem küçük (7.2'de 20 koşu: 1 koşu 5 puan); tek
koşuluk kayıp bir davranış değişikliği kanıtı değildir, sıfır toleranslı ölçütler (K1, K2, K9)
güvenlik kuralıdır. Toleransın kullanıldığı her ölçüt ve koşu raporda adıyla verilir.

Gerekçe (E eşikleri): ilk çağrı modelin kendi seçimidir ve (b) çıkarımından bağımsızdır; bu yüzden ana ölçüt
odur. +25 puan iki tekrarlı 20 soruluk sette (40 koşu) 10 koşuya karşılık gelir, rastlantıyla
açıklanmayacak büyüklükte. Örüntü ayrıca eşiklenir çünkü sorun orada başladı ve "tüm alanlar"
ortalaması onu gizleyebilir. bist-ft'nin param_set_v2 tabanı aynı harness ile ölçülür (v2 yazıldıktan
sonra, bist-ft2'den önce).

## 8. Sıra (onay sonrası)

1. Kabul ölçütleri (E1–E4, K1–K9 toleransları) ve kullanıcının param_set_v2'si commit (kod
   değişikliği yok; sızıntı testi v2'yi kapsar).
1a. Kullanıcı bist-ft ile (b) açıkken terminalde tarama turu yapar (bu sırada Ollama kullanılmaz,
   harness değişmez). Tarama bulguları (c)'nin kapsamına eklenir.
1b. bist-ft param_set_v2 taban çizgisi (`eval/run_open_eval.py --set eval/param_set_v2.jsonl`),
   A1–A4 sonrası harness ile ("eklenti öncesi" taban).
1c. Karar: desteklenmeyen istek planları (§1b); onaylanırsa A3 kuralı güncellenir (kod öncesi).
2. Araç eklentileri (§1c, ayrı commit'ler: tanım → analitik → araç → harness çıkarımı); şema
   örnekleri (a) + test; fmt_v3 + test; öğretmen alt türleri, B1–B8 şablonları ve karşıt örnekler
   (+ altın konuşmalar fmt_v3 ile yeniden).
2a. bist-ft tabanının eklenti sonrası harness/şemayla yeniden ölçümü (K1–K9, param setleri).
3. Veri üretimi, veri raporu, sızıntı testleri; şablon testi (HF = Ollama).
4. Colab (ya da Kaggle) eğitimi, GGUF, `ollama create bist-ft2`, FT şablon testi.
5. Değerlendirme: Faz 7 koşuları + param setleri; kabul ölçütleri; rapor.

## 9. Deney kaydı: bist-ft2 adaptörü (2026-11-30)

bist-ft2 teslim edilmedi (docs/evaluation.md "Harness düzeltmesi sonrası sonuçlar": kurala göre canlı
test ve teslim modeli bist-ft; kullanıcı onayı 2026-11-30). Adaptör yalnız deney kaydıdır, teslim
paketine girmez: `adapter_model.safetensors` SHA-256
`6ea6dceb4e13b6496d0c3e3e74693dfeb3dd151be9ed44c316923e4b645b9659` (`C:\models\bist_ft2\lora_adapter`,
Drive `bist_ft2/export/lora_adapter`; r 16, alpha 32; taban kontrol noktası
unsloth/Qwen3-4B-Instruct-2507-unsloth-bnb-4bit, revizyon 7744afa8). GGUF SHA-256 köken tablosunda
(`data/reference/model_provenance.json`, iz kayıtları için). bist-ft adaptörünün SHA-256'sı
(6453cef3…706d2) köken tablosunda ve teslim manifestindedir.
