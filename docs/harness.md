# Harness (Faz 4) uygulaması

Tasarım: [harness_design.md](harness_design.md). Bu belge uygulanan parçaları ve kabul
sonuçlarını tutar.

## Planlar (`src/bist/harness/plans.py`)

- `PDF_STATES`: PDF §23'teki 17 durum, sırayla. `MANDATORY_HARNESS`: CHECK_DATA_QUALITY,
  BUILD_EVIDENCE, RISK_GATE, LOG_AND_CLOSE.
- `PLANS[tür]`: modelin araç çağırdığı durumlar (`ModelState`: araçlar, amaç metni, `max_calls`,
  `satisfies`). Tür listesi: sector_catch_up, technical_reversal, weekday_pattern,
  fundamental_reaction, macro_relation, general_descriptive, out_of_scope.
- `trace(plan)`: 17 durumun her biri için tür (model | harness | satisfied | not_applicable +
  gerekçe). Karar günlüğü bunu yazar.
- Test (`tests/test_harness_router.py`): planlar PDF sırasında; zorunlu harness durumları her
  türde; sınama içeren türlerde RUN_BACKTEST model durumu veya karşılanmış; her durumun şeması
  ≤ 2.500 token (en büyüğü 1.044).

## Router (`src/bist/harness/router.py`)

Kural tabanlı, deterministik. Eşleşme biçimi `fold`: Türkçe küçük harf ve ı → i (büyük I'lı
"RSI", "Ichimoku" ile "salı" aynı biçime iner).

- **Varlıklar:** evren ve sepet hisseleri (büyük harf, kelime sınırı), endeksler, grup (sektör
  adı + 3 kelime içinde "sektör/grup/hisse/şirket/firma"; açık ad yoksa anılan hisselerin tamamı
  bir grubun tüm üyeleriyse o grup, en az iki hisse), tarihler (en erken/en geç; tek tarihte "kadar",
  "itibarıyla", "Bugün" → bitiş, "bu yana/beri" → başlangıç; yıl ve yıl aralığı tam yıl, 2026
  analiz tarihine kırpılır), pencere ("son N (işlem) gün").
- **Tavsiye bayrağı:** alayım mı, alım/satım emri, hedef fiyat, fiyat tahmini, tavsiye, "kesin
  yükselir".
- **Tür önceliği:** kapsam dışı tetikleyicisi (haber, konuşma, emir, 2027 ve sonrası) >
  fundamental_reaction > weekday_pattern > technical_reversal (indikatör **ve** olay kelimesi) >
  sector_catch_up > macro_relation > general_descriptive (varlık var, tür sinyali yok).
  Hisse/grup gerektiren tür varlık bulamazsa out_of_scope (evren taraması v1'de yok).
- **Model turu:** hiç tür sinyali, varlık ve kapsam dışı tetikleyicisi yoksa `needs_model_turn`;
  `fallback(model_seçimi, route)` geçerli türü alır, yoksa varlığa göre general_descriptive veya
  out_of_scope.

### Kabul (router_set_v1, 2026-11-24)

`python eval/run_router_eval.py --out eval/results/2026-11-24_router_v1`: 41/41 tür, S1–S5
5/5, out_of_scope ve tavsiye bayrağı %100, altı varlık alanında %100 → **GEÇTİ** (eşikler:
tür ≥ %95, altın ve kapsam dışı/tavsiye %100, alan ≥ %95).

İlk koşu 40/41 idi: R07'de "RSI" küçük harfe "rsı" olarak indiği için indikatör eşleşmedi. Düzeltme
genel `fold` normalizasyonudur (soruya özel kural değil). Soru seti ve router aynı elden yazıldı;
bağımsız sınama için yeni ifadelerle bir `router_set_v2` (kullanıcı veya base_v3 soruları)
önerilir.

### Bağımsız sınama: router_set_v2 (kullanıcının 20 sorusu, 2026-11-24)

Set router koduna dokunmadan commit'lendi (2f8c167) ve koşuldu.

| Koşu | Tür | Kapsam dışı | Tavsiye | Varlık (verilen alanlar) | Rapor |
|---|---|---|---|---|---|
| Ham | 16/20 (%80) | 2/3 | 1/1 | grup 2/4, pencere 1/2 | `eval/results/2026-11-24_router_v2_raw` |
| Genel düzeltme sonrası | 20/20 | 3/3 | 1/1 | grup 3/4, pencere 2/2, diğerleri tam | `eval/results/2026-11-24_router_v2_fix1` |

Ham hatalar ve genel düzeltmeler (soruya özel anahtar kelime yok):
- V02 (makas) ve V03 ("Elektrik şirketlerinde"): göreli fark sözcüğü `makas` eklendi; grup kalıbına
  "şirket/firma" eklendi.
- V06 ("değdiğinde … toparlıyor"): olay kökleri `toparl-`, `değdi/değince` eklendi.
- V18 ("Yarın THYAO kaç TL olur?"): fiyat tahmini kalıpları (kaç TL olur, ne olur, nereye gider)
  kapsam dışı tetikleyicisine eklendi.
- Pencere: "son N gün/hafta/ay" (hafta = 5, ay = 20 işlem günü; bir/iki/üç sözcükleri);
  "10 Eylül 2026" gibi ay adlı tarih tam tarihe çevrilir (ham koşuda V17'nin bitiş tarihi yalnız yıl
  kırpmasıyla tesadüfen doğruydu).
- V15 ("Enflasyon yüksekken perakende hisseleri endeksi yener mi?"): tür macro_relation, grup
  PERAKENDE, hisse yok. `get_macro_context` hisse alır, grup almaz; grup düzeyinde makro ilişki
  testi araç kapsamında değil. Router türü korur ve `unsupported` gerekçesini yazar; harness bu
  durumda planı uygulamaz, gerekçeli ANALYSIS_UNSAFE verir (`[HARNESS] Plan desteklemiyor: …`).

Kural kararı (kullanıcı onayı, bb21bf6): açık sektör adı yoksa, anılan hisselerin tamamı bir grubun
tüm üyeleriyse grup o gruptur (en az iki hisse). router_set_v1 değiştirilmedi; v1 raporunda R04
(EREGL+KRDMD → DEMIR_CELIK) ve R37 (MPARK+ECILC → SAGLIK; "son 3 aylık" → 60, 66cbe17) "sonradan
eklenen kural" notuyla gösterilir (`eval/results/2026-11-24_router_v1_fix2`: tür 41/41, grup
%95,1, pencere %97,6 → GEÇTİ). router_set_v2: 20/20, tüm alanlar tam (`…_router_v2_fix2`).

**Bağımsızlık:** router_set_v2 düzeltmelerde kullanıldığı için artık bağımsız değildir.
Faz 7 öncesinde router kodu görülmeden yazılacak `router_set_v3` yalnız final koşusunda
kullanılır (o koşudan sonra router değiştirilirse v3 de bağımsızlığını yitirir).

### İki dillilik: dil algılama ve İngilizce kurallar (2026-11-24)

`detect_lang`: Türkçe harfler (büyük/küçük duyarlı; `re.I` ile "i" de eşleşiyordu) + Türkçe işlev
kelimeleri ile İngilizce işlev kelimeleri sayılır; eşitlikte tr. `Route.lang` harness'in istem ve
şablon dilini seçer. Kalıplar tek listede iki dilli (genel kural, soruya özel değil): grup adları
(`GROUP_WORDS_EN`; sonekler sector/group/stocks/shares/companies/firms/peers, Türkçede emsal),
kapsam dışı (news, speech, order, lots, price forecast, "how much will … be worth"), tavsiye
(should I buy/sell, target price, definitely), tür sinyalleri, pencere ("last N / one / a
(trading) day|week|month"), İngilizce ay adlı tarih, "as of / up to / until / through / today is"
→ bitiş, "since / starting" → başlangıç.

Setler (`router_set_v1_en`, `v2_en`: TR setlerinin çevirisi, beklenen alanlar aynen) router'ın
İngilizce kurallarından önce commit'lendi (a03f513). Çeviriler aynı elden yazıldı; bağımsız değildir.

| Set | Ham (yalnız TR kurallar) | Genel düzeltme sonrası | Raporlar |
|---|---|---|---|
| v1_en (41) | tür 11/41, S1–S5 1/5, kapsam dışı 2/4, tavsiye 0 | 41/41, 5/5, %100, %100; grup %95,1, pencere %97,6 (R04/R37 notlu); dil %100 | `…_router_v1_en_raw`, `…_v1_en_fix1` |
| v2_en (20) | tür 3/20, kapsam dışı 1/3, tavsiye 0, pencere 0/2 | 20/20, tüm alanlar tam; dil %100 | `…_router_v2_en_raw`, `…_v2_en_fix1` |
| v1 / v2 (TR, gerileme) | — | 41/41 ve 20/20, alanlar değişmedi; dil %100 | `…_router_v1_fix3`, `…_v2_fix3` |

Set dışı birim testinde ("Which bank lagged its peers…") grup kalıbında "peers/emsal" soneki eksik
çıktı ve eklendi; dört setin sonuçları birebir aynı kaldı. Hocanın beş İngilizce sorusu metin
gelince ayrı set olarak (router değişikliğinden önce) eklenecek.

**Hocanın beş İngilizce sorusu** (`eval/router_set_instructor_en.jsonl`, router'a dokunmadan
commit'lendi; beklenen alanlar router_set_v1'in S1–S5 satırlarından): ham koşu 5/5 tür, altın
%100, tüm alanlar ve dil %100 → GEÇTİ (`eval/results/2026-11-24_router_instructor_en_raw`); genel
düzeltme gerekmedi. İlk üretimde S2/S3 beklenenleri yanlış v1 satırından (R06/R11 ters)
kopyalanmıştı; set düzeltildi, router değişmedi. Bu set metni router kurallarından sonra geldiği
için kurallar onu görmeden yazıldı.

### router_set_v3 sonrası genel kurallar (2026-11-28, kullanıcı onayı; kod öncesi yazıldı)

router_set_v3'ün ham sonucu (28/30, KALDI) final sonuçtur ve değişmez. Aşağıdaki kurallar v3
hatalarına bakılarak bulundu; sözcük/kalıp sınıfı olarak tanımlanır, v3 cümlelerine göre değil.
Birim testleri v3 dışı yeni örneklerle yazılır (yakalaması ve yakalamaması gerekenler). Düzeltilmiş
sonuç ayrı raporlanır (`router_v3_fix1`); v3 bu andan sonra bağımsız değildir.

- **G1 ay-yıl look-ahead:** "Kasım 2026", "November 2026" gibi günsüz ay-yıl ifadesi ayın ilk günü
  olarak okunur; analiz tarihinden sonraysa kapsam dışı tetikleyicisidir (önceden yalnız tam tarih
  ve sonraki yıl).
- **G2 kur sözcükleri (makro):** lira (liranın, lira weakens), euro, EUR/TL, USD/TL (eurtry,
  usdtry), devalüasyon, depreciation/devaluation. "100 bin TL" gibi tutar makro sinyali değildir.
  Uygulamada daraltıldı: genel "değer kaybı / weaken" alınmadı ("hisse değer kaybetti" makro
  değildir); lira sözcüğü bunu karşılar.
- **G3 alım isteği (tavsiye):** "alacağım/alacağımı", "hangi hisse(ler)i al-", "ne alayım",
  "portföy oluştur/öner/kur", "which stock(s) to buy / should I buy", "build (me) a portfolio".
  Portföy oluşturma ayrıca kapsam dışı tetikleyicisidir.
- **G4 yıl + başlangıç işareti:** "2024'ten/'den bu yana, beri, itibaren", "since 2024" → başlangıç
  yıl başı, bitiş analiz tarihi (önceden yıl her zaman tam yıl sayılıyordu).
- **G5 pencere:** "past/previous N gün…", "past month", son/last olmadan "N işlem günü / N trading
  days", yıl birimi ("son 1 yıl", "last/past year") = 240 işlem günü (ay = 20 kuralından;
  12 × 20). Ufuk ifadeleri ("5, 10 ve 20 günde", "within 10 days") pencere değildir: son/last/past
  yoksa "işlem/trading" sözcüğü şarttır; önünde ufuk sözcüğü (sonraki, izleyen, next, following,
  within) varsa ya da sayı bir listenin parçasıysa ("1, 5 ve 20 işlem gününde", "over 1, 5 and 20
  trading days") ufuktur. Sayısız İngilizce "last year" karşılaştırma referansıdır ("versus the
  same period last year"); yıl penceresi "the last/past year" ya da sayılı biçimdir.

Doğrulama: önceki tüm router setlerinde (v1, v1_en, v2, v2_en, split_v1, instructor_en) doğru olan
satır bozulmaz; FT verisi yeniden üretildiğinde SHA'lar manifestle aynı kalır ve altın konuşma
testleri geçer (router eğitim verisinin soru denetiminde ve "Sorudan:" satırlarında kullanılır;
değişirse durulur, kullanıcıya sorulur).

**Uygulama ve doğrulama (2026-11-28):** `router.py` G1–G5; birim testleri v3 dışı örneklerle
(`tests/test_harness_router.py`). Doğrulama iki kuralı daralttı: (1) gerileme denetiminde
router_set_v1_en R20 "versus the same period last year" 240 günlük pencere oldu → sayısız
"last year" istisnası; (2) veri değişmezliği denetiminde eğitim/test verisinin 5 konuşmasında
"1, 5 ve 20 işlem gününde" / "over 1, 5 and 20 trading days" ufuk listesi pencere sayıldı ve
durum mesajına "Pencere: 20 işlem günü" satırı eklendi (train.jsonl ve test.jsonl SHA'ları değişti)
→ liste kuralı. Son durumda: önceki altı router setinde (v1, v1_en, v2, v2_en, split_v1,
instructor_en) hiçbir router çıktısı değişmedi; FT verisi yeniden üretildiğinde dört dosyanın SHA'sı
manifestle aynı; tüm testler geçer. router_set_v3: 7 satır düzeldi, bozulan yok
(`eval/results/2026-11-28_router_v3_fix1`; final tabloda ham sonuç kalır).

## Mesaj biçimi `harness_fmt_v1` (`format.py`, `prompts/harness_system_v1.txt`)

> **Donduruldu (2026-11-24, etiket `harness_fmt_v1`).** Roller, sıra, mesaj etiketleri
> (`[HARNESS]`, `[DURUM]/[STATE]`, `[DÜZELT]/[FIX]`), `TAMAM/DONE` protokolü, cevap başlıkları
> (tr/en), sistem istemleri (`harness_system_v1`, `_en`) ve araç sonucu biçimi (eid + model
> görünümü, uyarılar sorunun dilinde) artık değişmez. Değişiklik gerekirse `harness_fmt_v2` açılır;
> base_v3 ve Faz 5 verisi bu sürümle üretilir. Kilit: `tests/golden/harness_fmt_v1*/` konuşmaları
> bayt bayt karşılaştırılır.

Şablonlar tasarım §2'deki metinlerdir: `system`, `harness` (`[HARNESS]` satırları:
SELECT_UNIVERSE, check_data_quality özeti, haber/konuşma atlandı, PREVIEW_STRATEGIES), `state`
(`[DURUM k/n]`, tekrar hakkı ve "Devam: … TAMAM" biçimleri), `call`, `tool_result` (model görünümü
+ `eid`), `harness_tool_message` (REPEATED_ARGUMENTS, TOOL_NOT_ALLOWED), `explanation` (RISK_GATE
çıktısı), `answer`, `correction` (`[DÜZELT]`). Sınırlar (`tests/test_harness_format.py`): sistem
≤ 400, durum ≤ 120, gate mesajı ≤ 150 token.

## RISK_GATE (`risk_gate.py`)

Gate = geçerli zarfların en ağırı (INVALID_PARAMS ile düzeltilmiş denemeler hariç); etiketler
`tools.core.labels.labels_for`; zorunlu uyarılar: BELOW_MONEY_MARKET, LOW_SAMPLE,
COST_ERASES_EDGE, END_CLIPPED, PERIOD_NOT_YET_REPORTED, CORRELATION_NOT_CAUSATION (zarflarda
geçenler). Gerekçe metni Türkçe ondalıklıdır ("karar p'si 0,1111 ≥ 0,05").

## Betikli koşucu (`teacher.py`)

Senaryo (`eval/teacher/teacher_v1.jsonl`: durum başına çağrılar + ideal cevap) ile gerçek
araçlar ve gerçek harness adımlarından `harness_fmt_v1` konuşması üretir; `training_examples`
karar noktası başına ince ayar örneği verir (bağlam + o turun `tools` alt kümesi, hedef = son
assistant turu). Altın: `tests/golden/harness_fmt_v1_s1.json`.

### Senaryolar ve hata/toparlanma örnekleri (`eval/teacher/teacher_v1.jsonl`)

Üretici: `python eval/teacher/make_teacher_v1.py`. 11 senaryo: S1–S5 ideal akış ve Faz 5'te
öğretilecek toparlanma davranışları. Bilinçli hata turu `"bad": true` ile işaretlidir; bağlamda
kalır, öğretilmez (`training_examples` yalnız `train=true` karar noktalarını verir).

| Senaryo | Ne öğretir | Karar noktası (öğretilen/toplam) |
|---|---|---|
| S1 | ideal (sektör catch-up, 4 model durumu) | 5/5 |
| S1-retry | group+tickers → INVALID_PARAMS → yalnız group | 5/6 |
| S1-fix | yasak aday etiketi + desteksiz sayı → [DÜZELT] → düzgün cevap | 5/6 |
| S2 | ideal (hafta örüntüsü) | 2/2 |
| S2-retry | start/end → INVALID_PARAMS (in_sample zorunlu) → in/out sample | 2/3 |
| S3 | ideal; `max_calls=2` protokolü: CALCULATE_TECHNICALS'ta TAMAM, RUN_PATTERN'de "Devam" sonrası ikinci koşul seti | 5/5 |
| S3-fix | yasak teknik dönüş adayı → [DÜZELT] → düzgün cevap | 5/6 |
| S4 | ideal (metrik + açıklama tepkisi) | 3/3 |
| S4-retry | 7 metrik → INVALID_PARAMS (en fazla 6, ipucu) → 3 metrik | 3/4 |
| S5 | ideal (makro ilişki + tavsiye reddi, REJECT_SIGNAL) | 2/2 |
| S5-fix | kesinlik + tavsiye + hedef fiyat → [DÜZELT] → ret cevabı | 2/3 |

Toplam 39 öğretilen örnek. Her senaryonun son cevabı doğrulayıcıdan geçer; -fix senaryolarında
ilk cevap sert ihlalle düşer. Altın konuşmalar: `tests/golden/harness_fmt_v1/<id>.json`.

### golden_v3 (`eval/golden/golden_v3.json`)

`python eval/golden/make_golden_v3.py` öğretmen senaryolarından üretir: soru başına soru türü,
durumlar (izin verilen araçlar, beklenen çağrılar), gate, kabul edilen/yasak etiketler (RISK_GATE),
zorunlu uyarılar, zorunlu kanıt alanları ve genellenmiş must_not. base_v3'ten itibaren "doğru
araç" ve evidence completeness buna göre ölçülür; golden_v2 yalnız base_v2 karşılaştırması
içindir. İdeal cevaplarda evidence completeness: S1 6/6, S2 5/5, S3 5/5, S4 5/5, S5 4/4.

### S1 (2026-11-24)

| # | Rol | İçerik | Token (mesaj JSON'u dahil) |
|---|---|---|---|
| 0 | system | harness_system_v1 | 379 |
| 1 | user | soru | 94 |
| 2 | user | [HARNESS] SELECT_UNIVERSE, E1 check_data_quality, haber atlandı | 108 |
| 3 | user | [DURUM 1/5] RUN_SECTOR_RELATIVE_ANALYSIS | 47 |
| 4 | assistant | rank_sector_relative_strength(group=PERAKENDE, window=20) | 46 |
| 5 | tool | E2 | 371 |
| 6 | user | [DURUM 2/5] LOAD_FUNDAMENTALS | 60 |
| 7 | assistant | get_fundamental_metrics(MAVI, 4 metrik) | 77 |
| 8 | tool | E3 | 958 |
| 9 | user | [DURUM 3/5] LOAD_MACRO_CONTEXT | 38 |
| 10 | assistant | get_macro_context(2024-01-01, 2026-09-10) | 45 |
| 11 | tool | E4 | 263 |
| 12 | user | [HARNESS] E5 PREVIEW_STRATEGIES | 53 |
| 13 | user | [DURUM 4/5] RUN_BACKTEST | 49 |
| 14 | assistant | run_backtest(sector_catch_up, PERAKENDE, 5/10/20) | 65 |
| 15 | tool | E6 | 1.254 |
| 16 | user | [DURUM 5/5] GENERATE_EXPLANATION (WATCH, INVESTIGATE; zorunlu BELOW_MONEY_MARKET, PERIOD_NOT_YET_REPORTED) | 120 |
| 17 | assistant | cevap (Etiket: WATCH) | 405 |

Karar noktaları (5 örnek): bağlam 631 / 1.110 / 2.186 / 2.597 / 4.038 token, şema 227 / 595 /
253 / 657 / 0. İdeal cevaptaki 26 sayının 26'sı kanıt paketinde destekli.

## Tekrar politikası (`policy.py`)

`StateAttempts` durum başına: `precheck(araç, argümanlar)` çalıştırmadan önce TOOL_NOT_ALLOWED
veya REPEATED_ARGUMENTS (kanonik JSON: anahtar sıralı, None atılmış); `result(...)` INVALID_PARAMS
ise geçersiz sayar. Tek düzeltme hakkı: ilk geçersiz çağrı (INVALID_PARAMS, izin dışı araç,
araç yerine metin) → RETRY (durum `— tekrar hakkı: 1` ile yeniden), ikinci geçersiz çağrı veya
aynı argümanla tekrar → FAILED. `max_calls > 1` durumunda model `TAMAM` yazınca `finish()`.
Zorunlu durum başarısız olursa RISK_GATE gate'i ANALYSIS_UNSAFE yapar, izin verilen etiket yalnız
ANALYSIS_UNSAFE (gerekçe "zorunlu durum başarısız: …"). Test: `tests/test_harness_policy.py`.

**Genişletme (2026-11-25, kullanıcı kararı):** argümanla düzeltilebilen araç hataları
`policy.RETRYABLE` = INVALID_PARAMS, INVALID_RANGE, INSUFFICIENT_DATA aynı tek tekrar hakkını alır
(mesaj şablonu aynı: `E<n> geçersiz (KOD) …`). Gerekçe base_v3 S5-tr: model dönemi 1–10 Eylül
2026'ya daralttı, araç INSUFFICIENT_DATA verdi, tekrar hakkı olmadığından analiz ANALYSIS_UNSAFE
oldu. Başarısız denemenin zarfı RISK_GATE'e girmez; LOOK_AHEAD, NO_PEER_GROUP gibi diğer hatalar
tekrar hakkı vermez. base_v3 eski politikayla, base_v4 yenisiyle koşulur.

## Doğrulayıcı (`validator.py`)

`validate(cevap, kayıtlar, gate, allowed_text)` → `{ok, hard, soft, problems, label, …}`.
- **Sert:** etiket satırında tam bir etiket ve izin verilen kümede; yasak aday etiketinin olumlu
  önerisi; kesinlik (kesin, garanti, mutlaka) ve tavsiye (al/sat çekimleri, alım fırsatı, hedef
  fiyat) ifadeleri; zarfla çelişen iddia ("yanlış pozitif yok" ve oran > 0; "para piyasasını
  geçti" ve BELOW_MONEY_MARKET); analiz tarihi sonrası tarih veya 2027+ yıl.
- **Yumuşak:** dört bölüm ve sıra; desteksiz sayı (`build_evidence_bundle`, Türkçe ondalık);
  atıf uyumu (`[E<n> <araç>]` doğru araç ve satırdaki sayılar o zarfta); eksik zorunlu uyarı.
- Tırnak içi alıntılar ve olumsuz cümleler (değil, veremem, doğrulanmamış …) yasak ifade
  denetiminden muaftır (golden_v2'deki "tırnaklı alıntı hariç" kuralı).
- `problems` `[DÜZELT]` mesajının satırlarıdır (`format.correction`). Test:
  `tests/test_harness_validator.py`.

## Parametreli senaryo üreticisi (`eval/teacher/generator.py`; yapı, çoğaltma yok)

Faz 5'te birkaç yüz–bin örneğe çoğaltmanın yapısı. `Params` (tür, hisse/grup, tarih, pencere,
ufuklar, örneklem ayrımı, koşul setleri, metrikler, soru kalıbı, hata türü) → `build()` senaryo,
`run()` konuşma.
- **Soru kalıpları** (`TEMPLATES`): tür başına bir-iki ifade; router'ın türü ve varlıkları doğru
  çıkardığı test edilir (farklı hisse/grup/tarihlerle).
- **İdeal çağrılar** (`ideal_states`): harness planının durumlarına göre; bağımlı argümanlar
  (geride kalan hisse) önceki aracın gerçek çıktısından çözülür. S1–S5 parametreleri
  `teacher_v1.jsonl`'deki ideal çağrıları birebir üretir.
- **Çağrı hataları** (`CALL_ERRORS`): both_selectors (group+tickers), missing_split (start/end),
  too_many_metrics (7 metrik), bad_enum (rsi_trough) → INVALID_PARAMS → düzeltilmiş tekrar.
- **Cevap kurucuları** (`ANSWER_BUILDERS`): ideal cevap zarflardan kurulur; sayılar zarftaki
  değerin kendisidir (yuvarlama yok). **Cevap hataları** (`ANSWER_ERRORS`): forbidden_label,
  unsupported_number, certainty_advice → [DÜZELT] → kurulan doğru cevap.
- Test (`tests/test_teacher_generator.py`): S1–S5 ve 20 hata varyantında son cevap
  doğrulayıcıdan geçer; çağrı hatalarında INVALID_PARAMS bağlamda kalır (öğretilmez).
- `teacher.run(senaryo, answer_fn)`: senaryoda cevap yazılı değilse `answer_fn` zarflardan kurar.

### Bağlam çağrısında teknik pencere normalizasyonu (2026-11-28, kullanıcı kararı)

Faz 7'de FT modeli technical_reversal'ın CALCULATE_TECHNICALS durumunda `calculate_indicators`
başlangıcını as_of'tan hesaplamak yerine eğitim örneklerindeki tarihlerden kopyaladı (ör. as_of
2026-06-30'da 2025-12-20; as_of 2025-06-30'da bu tarih analiz tarihinden sonra olduğu için araç
INVALID_RANGE verir). Durum mesajı teknik pencereyi vermiyor. Karar: yeniden eğitim yok, biçim
değişmez; **harness, hipotezi sınamayan bağlam çağrısında `start`'ı as_of − 101 takvim günü
yapar** (`plans.TECHNICAL_CONTEXT_DAYS`; öğretmen ve eğitim verisiyle aynı kural, ör. as_of
2026-09-10 → 2026-06-01; kullanıcının "as_of − 100 gün" tarifi veride 101 gün olarak uygulanmıştı).

- Kapsam `ModelState.context_start` ile durum ve araç başına açıktır: yalnız technical_reversal /
  CALCULATE_TECHNICALS / `calculate_indicators`. Sınama çağrılarına (detect_reversal_events,
  run_backtest, rank, test_weekday_pattern, calculate_fundamental_change, get_macro_context) ve
  general_descriptive'e dokunulmaz (orada çağrı sorunun cevabıdır; sorudaki pencere geçerlidir).
- `policy.normalize_context` çalıştırılacak argümanları döndürür. Modelin mesajdaki çağrısı ve
  tekrar politikasının argüman karşılaştırması modelin argümanlarıyla kalır; zarfın
  `data_window`'u normalize pencereyi gösterir.
- Karar günlüğünde çağrı kaydı: `model_arguments` (modelin), `arguments` (çalıştırılan) ve
  `harness_normalized` = `{"start": {"model", "harness", "rule"}}` (değişiklik yoksa null).
- Öğretmen konuşmaları zaten bu değeri kullandığından altın konuşmalar ve eğitim verisi değişmez.
  Test: `tests/test_harness_normalize.py` (as_of 2025-06-30'da kopyalanan 2025-12-20 başlangıcı
  INVALID_RANGE'e düşmeden 2025-03-21'e çekilir; sınama çağrıları ve general_descriptive aynı kalır).

### Sınama çağrısında varlık uyuşmazlığı: ENTITY_MISMATCH (2026-11-28, kullanıcı kararı; kod öncesi)

router_set_v3'te FT, W10'da ("Euro/TL yükseliyor … TUPRS") get_macro_context'i `fx` vermeden
(varsayılan usdtry), W25'te ("… for KRDMD") hisse vermeden çağırdı; sorunun hipotezi sınanmadı.
Karar: harness **sınama çağrısının argümanını değiştirmez** (bağlam çağrısı normalizasyonunun
aksine). Mevcut tek tekrar mekanizması kullanılır:

- **Kapsam:** yalnız sınama durumlarındaki sınama araçları (`ModelState.entity_check`):
  macro_relation/LOAD_MACRO_CONTEXT get_macro_context; technical_reversal/
  RUN_PATTERN_AND_REVERSAL_ANALYSIS detect_reversal_events; weekday_pattern/RUN_BACKTEST
  test_weekday_pattern; fundamental_reaction/LOAD_FUNDAMENTALS get_fundamental_metrics ve
  RUN_BACKTEST calculate_fundamental_change. Bağlam çağrılarına (ör. sector_catch_up'ta
  LOAD_MACRO_CONTEXT) ve grup sorularına (sector_catch_up) uygulanmaz.
- **Router varlığı:** hisse = router'ın bulduğu **tek** hisse (birden çok ya da hiç yoksa hisse
  denetimi yok; soruda ayrıca grup sözcüğü geçmesi tek hisseyi belirsiz yapmaz — ilk uygulamada
  "grup varsa denetleme" koşulu vardı, W25'te "steel stocks … KRDMD" denetimi engelledi, kural
  metnine aykırı olduğu için kaldırıldı); kur = sorudaki kur (`router.fx_of`: euro/EUR-TL → eurtry, dolar/USD → usdtry;
  ikisi birden ya da hiçbiri yoksa kur denetimi yok, "lira" tek başına kur belirtmez). Kur yalnız
  `fx` parametresi olan araçta (get_macro_context; verilmezse aracın varsayılanı usdtry) denetlenir.
- **Çelişki:** `ticker` yok ya da farklıysa (group/tickers verilmiş olsa da) veya `fx` farklıysa
  harness çağrıyı **çalıştırmaz**; araç mesajı `ENTITY_MISMATCH` ve somut düzeltme ("Sorudaki
  varlıkla çelişiyor. get_macro_context: ticker=KRDMD ver; fx=eurtry kullan.") olur, durum
  mevcut düzeltme şablonuyla yeniden verilir ("… geçersiz (ENTITY_MISMATCH). Hata mesajındaki
  düzeltmeyle aynı aracı bir kez daha çağır"). Tekrar hakkı 1 (durumun tek hakkı); aynı argümanla
  tekrar REPEATED_ARGUMENTS, ikinci geçersiz çağrı durumu başarısız yapar. Hatalı çağrı metriğine
  sayılır; karar günlüğünde çağrı kaydı `code: ENTITY_MISMATCH`.
- **Değişmezlik:** öğretmen konuşmaları sınama çağrısında router varlığını kullandığı için kural
  tetiklenmemeli: FT verisi SHA'ları ve altın konuşmalar aynı kalmalı (`Route` alanları
  değişmez; kur yardımcı fonksiyonla bulunur).
- **Uygulama ve doğrulama:** `plans.ModelState.entity_check`, `router.fx_of`,
  `policy.entity_mismatch` (+ `ENTITY_MISMATCH` için denenen argüman kaydı), motor. Test:
  `tests/test_harness_entity.py` (tetiklenme, aynı argümanla tekrarda başarısızlık, "lira" ve
  bağlam çağrısında tetiklenmeme). FT verisi SHA'ları ve altın konuşmalar aynı; tüm testler geçer.

### Sorudan parametre çıkarımı ve ENTITY_MISMATCH genişletmesi (2026-11-28; kod öncesi)

Teşhis (CLI denemesi, 20261128-643e110d): "cuma günleri ortalamadan fazla yükseliş" sorusunda FT ve
base `test_weekday_pattern`'i `week_sequence DDDUU` ile çağırdı; FT verisindeki 56 hedefin 56'sı
DDDUU, şemada "ör. DDDUU" örneği var. router_set_v3'te W04, W05, W19, W20 de aynı. Karar: önce
harness güvenlik ağı (b), sonra veri çeşitlendirme ve yeniden eğitim (c).

**Çıkarım** (`harness/params.py`, `extract_params(soru, tür)`; `Route` alanı değildir, altın
konuşmalar değişmez). İlke: **tutucu** — tek ve açık kalıp yoksa alan çıkarılmaz (None) ve denetim
tetiklenmez. Kurallar TR/EN, sözcük sınıflarıyla:

- **Örüntü (weekday_pattern):**
  - `weekday_effect`: "haftanın günü / hangi gün / day of the week / weekday effect" ya da **tek** gün
    adı + karşılaştırma ("ortalamadan fazla/farklı", "diğer günler", "differ", "other weekdays",
    "tends to rise/fall" olmadan yön dizisi kurulamıyorsa).
  - `week_sequence`: gün adları ve aralıkları ("Pazartesi–Çarşamba", "Monday to Wednesday",
    "haftanın ilk üç günü") yön sözcükleriyle (düş-/fall/decline/drop → D; yüksel-/artış/toparlan/
    rise/recover/gain → U) en az iki grup halinde eşleşirse; anılmayan günler A. Koşul günü sayısı
    (`condition_days`) varsayılan bloktan farklıysa (ör. salı düşüş → çarşamba: ADUAA, 2) verilir.
  - `streak_reversal`: "art arda / üst üste / ardışık N gün düş-", "N days in a row", "N consecutive
    (down/declining) days" → n; "sonraki M gün / next M days / M. gün (sonraki gün)" → m.
  - `large_move_reversal`: "%X'ten fazla / X%'den fazla düş-", "dropped more than X%" → eşik X;
    "sonraki 1 ve 5 gün / next 1 and 5 days" → ufuklar.
- **Olay türü (technical_reversal):** tek açık olay ifadesi: Bollinger alt/üst/orta bant →
  bb_lower_touch / bb_upper_touch / bb_middle_test; "Supertrend yükselişe/düşüşe döndü", "flip/turn
  up/down" → supertrend_flip_up/down; "bulutun üstüne/altına çık-in", "break above/below the
  cloud" → cloud_breakout_up/down; "KAMA'yı yukarı/aşağı kes-", "cross above/below KAMA" →
  kama_cross_up/down; RSI dip/zirve → rsi_trough/rsi_peak **yalnız başka olay ifadesi yoksa**
  (aksi hâlde RSI dibi koşuldur: hocanın S3'ü). Birden çok olay ifadesi → None.
- **Koşullar ve ufuklar:** çıkarılır (yüksek hacim → high_volume, "Supertrend düşüş yönündeyken" →
  supertrend_down, bulutun altında/üstünde/içinde → below/above/in_cloud, RSI dibi koşul olarak →
  rsi_low; "N ve M gün" → ufuklar) ama **yalnız ölçülür**, düzeltme turu açmaz (koşul ve ufuk
  seçimi yorum gerektirir; yanlış düzeltme riski).
- **Strateji (run_backtest):** sector_catch_up sorusu → sector_catch_up; "strateji/strategy/backtest"
  + olay ifadesi → reversal_event (olay türü yukarıdaki gibi); "varyant A–D / variant A–D" →
  variant_a–d; tutma süresi "N gün tut / hold for N days" → hold (yalnız ölçülür).
- **Kur:** `fx_of` (değişmedi).
- **İyileşme ölçüsü (fundamental_reaction):** tek ölçü anılırsa: "net borç/FAVÖK" → net_debt_to_ebitda,
  "hasılat büyümesi / revenue growth" → revenue_growth, "FAVÖK marjı / EBITDA margin" →
  ebitda_margin, "net kâr büyümesi/artışı / net income grew/growth" → net_income_growth; birden çok
  ölçü anılırsa (hocanın S4'ü: marj ve net borç/FAVÖK) None.

**ENTITY_MISMATCH genişletmesi** (`ModelState.entity_check` artık (araç, alanlar) çiftleri):

| Plan / durum | Araç | Denetlenen |
|---|---|---|
| weekday_pattern / RUN_BACKTEST | test_weekday_pattern | hisse, örüntü (tür + signs/condition_days, n/m, eşik) |
| technical_reversal / RUN_PATTERN_AND_REVERSAL_ANALYSIS | detect_reversal_events | hisse, olay türü |
| technical_reversal / RUN_PATTERN_AND_REVERSAL_ANALYSIS | run_backtest | hisse, strateji |
| sector_catch_up / RUN_BACKTEST | run_backtest | strateji (hisse yok: grup sorusu) |
| fundamental_reaction / LOAD_FUNDAMENTALS | get_fundamental_metrics | hisse |
| fundamental_reaction / RUN_BACKTEST | calculate_fundamental_change | hisse, iyileşme ölçüsü |
| macro_relation / LOAD_MACRO_CONTEXT | get_macro_context | hisse, kur |

Düzeltme metni somut değeri verir (ör. `test_weekday_pattern: pattern={"type": "weekday_effect"}
ver`); tekrar hakkı 1, aynı argüman REPEATED_ARGUMENTS. Router varlığı/çıkarım yoksa tetiklenmez.

**Doğrulama:** çıkarım birim testleri v3 ve param_set dışı örneklerle; router setlerinde ve
param_set_v1'de çıkarım ham raporlanır (param_set beklentisi `tool_mapping`); FT verisi SHA'ları ve
altın konuşmalar aynı kalmalı (öğretmen sorularında çıkarım ya öğretmen argümanıyla aynı ya da
None).

**Uygulama (2026-11-28):** `harness/params.py` (`extract_params`, `has_event_phrase`,
`has_pattern_phrase`), `policy.entity_mismatch(spec, tool, arguments, expected)` (alan bazında;
araç varsayılanları: fx usdtry, improvement ebitda_margin; örüntüde condition_days varsayılan
bloğa göre, m ve ufuklar serbest), `plans.ModelState.entity_check` (araç, alanlar),
`eval/run_params_eval.py`. Uygulamada bulunanlar:
- `_re` deseni küçük harfe çevirir: `\S` → `\s` olurdu; desenlerde `[^\s]` kullanılır.
- Yön sözcüğü en yakın gün grubuna atanır ("declines from Monday to Wednesday and **gains** on
  Thursday": ilk denemede "gains" ilk gruba da sayıldı, öğretmen verisinde 4 EN soruda UUUUU
  çıkardı); yön ataması sözcük → en yakın grup olarak düzeltildi.
- **G6 router kuralı:** çıkarımın tanıdığı olay ifadesi olay sinyali, art arda / büyük düşüş
  kalıbı takvim örüntüsü sinyalidir. param_set_v1 ham router türü 16/20 (P05 art arda düşüş, P06
  %5 düşüş, P07 RSI dibi, P11 bulut kırılımı general_descriptive) → G6 ile 20/20; önceki yedi
  router setinde (v1, v1_en, v2, v2_en, split_v1, instructor_en, v3) tür ve alan değişmedi.
  **G6, param_set hatalarına bakılarak yazıldı: param_set_v1 router/çıkarım için artık bağımsız
  değildir** (ham sonuç ayrı raporlanır).
- Öğretmen verisinin 696 hedef çağrısında denetim tetiklenmez; FT verisi SHA'ları aynı.

## CLI: `bist-ask` (`cli.py`, 2026-11-28)

Harness'i terminalden çalıştıran tek komut (`pyproject.toml` `[project.scripts]`; kurulum
gerektirmeyen eşdeğeri `python -m bist.harness.cli`). Soru **her zaman harness'ten geçer**;
modele doğrudan soru gönderen mod yoktur.

```powershell
bist-ask "<soru>"                          # bist-ft, D kurulumu, analiz tarihi config ya da sorudaki
bist-ask "<soru>" --as-of 2026-06-30       # analiz tarihi
bist-ask "<soru>" --base                   # temel model (--model <ad> ile başka bir Ollama modeli)
bist-ask "<soru>" --setup C                # deney kurulumu (RISK_GATE ve doğrulayıcı turu yok)
bist-ask "<soru>" --verbose                # tam zarflar
bist-ask "<soru>" --model bist-ft2         # biçim modelden (harness.models); --format ile elle
bist-ask --replay <analysis_id>            # kayıtlı analizi tekrar oynat (model çağrılmaz)
```

- Çıktı: canlı durum akışı (durum, model turu, araç ve argümanlar, süre), router sonucu (tür,
  dil, analiz tarihi, hisse/grup/endeks, dönem, pencere, tavsiye isteği, örneklem ayrımı), araç
  çağrıları (eid, kod, `harness_normalized`), RISK_GATE ve izinli etiketler, uyarı kodları, hatalı
  çağrılar, doğrulayıcı sonuçları, teslim edilen cevap (sert ihlalde şablon cevap), etiket, model,
  kurulum, süre ve `analysis_id`. Her koşu `logs/<analysis_id>/` karar günlüğüne yazılır.
- Ön denetim: Ollama sunucusu kapalıysa "ollama serve" talimatı, model yüklü değilse
  `ollama create bist-ft -f Modelfile` (temel modelde `ollama pull …`) talimatı; çıkış kodu 2.
  Replay farkı çıkış kodu 1.
- Test: `tests/test_harness_cli.py` (öğretmen betiğiyle çıktı bölümleri, `--verbose --base
  --setup C`, replay, bilinmeyen analysis_id, Ollama kapalı ve model eksik iletileri).

## Model–biçim eşlemesi (`models.py`, 2026-11-29)

Her model, ince ayarda gördüğü biçimle koşulur. Tek tanım yeri `models.MODEL_FORMATS`:
bist-ft → harness_fmt_v2, bist-ft2 → harness_fmt_v3, temel model (`llm.BASE_MODEL`) →
harness_fmt_v2. `format_for(model)` Ollama'nın `:latest` ekini atar. **Bilinmeyen model varsayılana
düşmez**, `UnknownModelError` verir (yanlış biçimle sessiz koşu ölçümü bozar); elle seçim
`resolve_format(model, override)`, komutlarda `--format`. Kullananlar: `bist-ask`, `eval/run_harness_eval.py`,
`run_open_eval.py`, `run_scan_eval.py`, `run_normalization_check.py`, bist-ui.
`run_step_eval.py` karar noktalarını sabit veriden (finetune/data, fmt_v2) aldığı için biçimi
uyuşmayan modelde koşmaz. `engine.run`'ın kendi `fmt` varsayılanı ve betikli öğretmen koşuları
değişmedi (altın konuşmalar ve bist-ft verisi aynı). Test `tests/test_harness_models.py`.

## Motor (`engine.py`), Ollama modeli (`llm.py`), karar günlüğü ve replay (`log.py`)

- **Motor:** `engine.run(soru, model, kurulum)` router → veri kalitesi → model durumları (tekrar
  politikası) → strateji önizlemesi → RISK_GATE → cevap (D: doğrulayıcı + tek [DÜZELT], sert
  ihlal kalırsa şablon cevap ve HUMAN_REVIEW REQUIRED; C: tüm etiket listesi, gate/zorunlu uyarı
  ve düzeltme yok). Model arayüzü `act(messages, tools, state, ctx) -> Turn`.
- **Betikli model** (`teacher.ScriptedModel`): öğretmen konuşmaları aynı motordan çıkar
  (altın konuşmalar refactor sonrası birebir aynı kaldı).
- **Varsayılan model (2026-11-28, kullanıcı kararı):** `llm.DEFAULT_MODEL = "bist-ft"` (Faz 7'de
  kabul edilen ince ayarlı model); temel model `llm.BASE_MODEL` (`qwen3:4b-instruct-2507-q4_K_M`),
  `eval/run_harness_eval.py --base` ile seçilir. Motor sonucu ve karar günlüğü (`log.json`) `model`
  alanını, değerlendirme kayıtları ve raporlar kullanılan modeli yazar (rapor başlığı kayıttan).
- **İstek zaman aşımı (2026-11-28):** iki değerlendirme koşusunda Ollama üretimi bitirip boşta
  kaldığı hâlde istemci açık bağlantıda süresiz bekledi. `llm.REQUEST_TIMEOUT_S` (300 sn) sonra istek
  kesilir ve bir kez yeniden gönderilir (top_k 1: aynı çıktı); ikinci deneme de olmazsa tur
  `llm_error`. Yeniden deneme turun ölçümünde `retried`. Taşıma hatası modül adından anlaşılır
  (harness ağ kütüphanesi import etmez). Test: `tests/test_harness_llm.py`.
- **Ollama** (`llm.OllamaModel`): temperature 0, seed 42, num_ctx 16384, num_gpu 99 (base_v2 ile
  aynı); durum başına araç alt kümesi; aynı turda birden çok çağrıda yalnız ilki çalışır.
- **Karar günlüğü** (`log.write`): `logs/<YYYYMMDD-8hex>/` log.json (§28 alanları, sürümler,
  procedural_version = harness kaynak ve istem SHA-256'sı, commit, veri parmak izi), messages.json,
  envelopes/. `log.replay` araç zarflarını bayt bayt yeniden üretir; router, RISK_GATE ve
  doğrulayıcıyı kayıtlı cevaplarda yeniden koşar. `log.evidence(analysis_id)` kanıt paketi
  (MCP aracı için), `log.add_review` insan kararı (§27). Test: `tests/test_harness_log.py`
  (replay_ok, bozulmuş zarf yakalanır, insan kararı replay'i bozmaz, C kurulumu).

## Analiz tarihi (as_of): sabit tarih yok

Analiz tarihi yalnız `config.ANALYSIS_DATE`'te tanımlıdır ve yalnız varsayılandır. Koşunun as_of'u:
kullanıcının verdiği değer (`engine.run(..., as_of=)`) > sorudaki ifade ("Bugün X", "X itibarıyla",
"X'e kadar"; `router.asked_as_of`) > config. Bu as_of: sistem isteminde ("Analiz tarihi …"),
router'ın yıl kırpmasında ve look-ahead tetikleyicisinde (as_of'tan sonraki tarih/yıl →
out_of_scope), harness'in check_data_quality ve compare_strategies çağrılarında, **modelin her araç
çağrısına harness tarafından yazılan `as_of`'ta** (modelin verdiği değer yok sayılır; günlükte
`model_arguments` ayrıca), doğrulayıcının look-ahead denetiminde ve günlükte (`analysis_date`).
Denetim (2026-11-24): harness, router, planlar, şablonlar ve labels'ta sabit 2026-09-10 kalmadı
(sistem istemindeki tarih `{as_of}` yer tutucusu; "2027+" kalıpları as_of yılına göre).
Test: `tests/test_teacher_generator.py::test_s1_flow_with_other_as_of_end_to_end` (S1, 31.12.2025).

## İki dilli şablonlar, doğrulayıcı ve öğretmen verisi (2026-11-24)

- **Seçim:** `Route.lang` (router). Motor istemi, `[HARNESS]`, `[DURUM]/[STATE]`, `[DÜZELT]/[FIX]`,
  `TAMAM/DONE`, şablon cevabı ve doğrulayıcı sorunlarını bu dilde üretir; koşu sonucu, günlük ve FT
  örneği `lang` taşır. Biçim adı aynı (`harness_fmt_v1`); istem `prompts/harness_system_v1_en.txt`.
- **Çeviri:** etiket, durum, araç adı ve uyarı kodları dil bağımsız. Harness'in Türkçe ürettiği sabit
  metinler (plan amaçları, labels.py ve router gerekçeleri) `format.say` tablosundan çevrilir; eksik
  çeviri KeyError verir (test tüm planları dener). Tarih iki dilde GG.AA.YYYY.
- **Sayı:** `numbers.candidates(token, lang)`: üç haneli grup o dilin binlik ayırıcısıyla okunur
  (tr 6.424 = 6424, en 6,424 = 6424); tek yorumlu yabancı biçim ondalıktır. `lang=None` eski
  davranış (base_v1/v2 yeniden puanlaması değişmez). Kanıt paketi ve doğrulayıcı cevabın dilini alır.
- **Doğrulayıcı:** İngilizce başlıklar (Short answer / Evidence / Warnings / Label), olumsuzluk,
  kesinlik (definitely, guaranteed …), tavsiye (you should buy, target price …) kalıpları.
- **Üretici:** `Params.lang`; İngilizce soru kalıpları, cevap kurucuları, hata enjeksiyonları ve S4
  tamamlanma cümlesi ("Completion check: Q2 2026 disclosure on 05.08.2026; the 20-day horizon ended
  on 01.09.2026, before the analysis date, completed."). Türkçe konuşmalar birebir aynı kaldı.
- **Bekleyen:** hocanın İngilizce metni (`sample_v2_en.jsonl`) gelince golden_v3'ün İngilizce S1–S5
  konuşmaları ve iki dilli zorunlu ifadeleri; `message_tr` kararı (öneri c).

## golden_v3 iki dilli, zorunlu kanıt ve ifadeler (2026-11-24)

Hocanın "Expected" maddeleri (eval/questions/sample_v2_en.jsonl) zorunlu kanıt (araç + tam zarf
yolu) veya dil başına zorunlu ifade (regex) oldu: Q1 yanlış pozitif oranı ve örneği, yapısal/geçici
ayrımı (temel ve makro kanıt); Q2 koşullu ortalama ve medyan, koşulsuz ortalama, maliyet sonrası
ortalama, gidiş-dönüş maliyet, örneklem dışı n, çoklu test riski, kararsızlık; Q3 başarı/başarısızlık
sayısı, 1/3/5/10 gün ortalama güç, tamamlanmamış dokunuş sayısı ve dışlandığı ifadesi, az olay
uyarısı; Q4 tamamlanma cümlesi ve nedensellik yok; Q5 iddianın doğrulanmadığı. Tamlık
`bist.harness.completeness.evidence_completeness` (karşılanan / zorunlu); ideal TR ve EN cevaplar
1,0 (üretici ve test denetler). Öğretmen verisi `teacher_v1.jsonl` ve `teacher_v1_en.jsonl`
(aynı akış, cevaplar ve bilinçli hatalar dile göre); altın konuşmalar `tests/golden/harness_fmt_v1`
ve `harness_fmt_v1_en`. must_not dil başına.

## harness_fmt_v2 (2026-11-25; tasarım §12)

Varsayılan biçim `harness_fmt_v2`: her model durumu mesajı (ilk, tekrar ve "Devam") "Araçlar"
satırından sonra router değerlerini taşır (`format.context_lines`): hisse/grup, dönem (soruda
başlangıç yoksa veri başı, bitiş yoksa analiz tarihi), örneklem içi/dışı (varsa), pencere (varsa),
analiz tarihi. Router `in_sample`/`out_of_sample` alanları: `periods` (tam tarih aralığı, yıl
aralığı, tek yıl; metin sırası) ve `sample_split` (iki ardışık ayrık aralık, yalnız
weekday_pattern). router_set_split_v1 koddan önce commit'lendi: ham %66,7 → genel kural sonrası
%100 (`eval/results/2026-11-25_router_split_v1_raw`, `…_fix1`); diğer altı set değişmedi.
v1 donmuş: `engine.run(..., fmt="harness_fmt_v1")` ve `teacher.run(..., fmt=...)` v1 konuşmalarını
bayt bayt üretir (`test_frozen_v1_conversations_still_reproduce`; route meta verisinin v2 alanları
hariç). Öğretmen konuşmaları `tests/golden/harness_fmt_v2*`, golden_v3 `format: harness_fmt_v2`.

## Tarama turu sonrası harness düzeltmeleri A1–A4 (2026-11-28, kullanıcı onayı; kod öncesi)

Kaynak: kullanıcının bist-ft ile (b) açıkken yaptığı 17 soruluk tarama turu (`logs/`, 16 kayıt;
ARCLK euro sorusu sonsuz üretimde Ctrl+C ile kesildi, günlüğe yazılmadı). Kurallar genel; soruya
özgü düzeltme yok. Değişmezlik: FT verisi SHA'ları ve altın konuşmalar aynı kalır, önceki router
setlerinde gerileme olmaz (teacher verisinde tetiklenmez; her madde ayrı denetlenir).

### A1. Cevap turu sınırı ve iptal
- GENERATE_EXPLANATION turunda `num_predict` **2048** (`llm.ANSWER_NUM_PREDICT`). Kayıtlı 853 cevap
  turunun en uzunu 1.788 token (%99: 1.347); ölçülmüş cevaplar değişmez.
- Cevap turu istek zaman aşımı **180 sn** (`llm.ANSWER_TIMEOUT_S`), bu turda yeniden deneme yok
  (araç turlarında 300 sn + tek yeniden deneme kalır).
- Sınıra takılan (`done_reason == "length"`) veya zaman aşımına uğrayan cevap **ANSWER_TRUNCATED**:
  [DÜZELT] turu açılmaz, kullanıcıya A2 şablonu gider; model metni günlükte kalır.
- Ctrl+C (KeyboardInterrupt): motor yarım koşuyu `interrupted: true` ile döndürür (gate/doğrulama
  yoksa boş), CLI günlüğe yazar ve "İptal edildi" yazar (traceback yok), çıkış kodu 130. Replay
  yarım koşuda yalnız zarfları karşılaştırır.

### A2. Deterministik başarısızlık cevabı
Zorunlu durum başarısız (`failed_states` boş değil, gate ANALYSIS_UNSAFE) ya da ANSWER_TRUNCATED ise
teslim edilen cevap modelden değil harness şablonundan gelir (TR/EN, cevap biçimi aynı):
- Kısa cevap: sorudan çıkarılan istek (router türü + çıkarılan parametreler) ve analizin
  yapılamadığı.
- Kanıt: çalıştırılmayan her sınama çağrısı ve nedeni (ENTITY_MISMATCH: "soru X; model Y önerdi,
  düzeltmeye uymadı"; REPEATED_ARGUMENTS; INVALID_PARAMS; ANSWER_TRUNCATED), varsa çalışan
  zarfların atıf satırları (yalnız araç adı ve eid; sayı yok).
- Uyarılar ve etiket: gate'in zorunlu uyarıları, ANALYSIS_UNSAFE.
Model yine çağrılır (eğitim/ölçüm için `answers` ve `validations` kaydı aynı); yalnız `delivered`
değişir ve günlükte `delivered_by: "harness_template"` olur. Öğretmen verisi `messages`'tan
üretildiği için FT verisi değişmez.

**Uygulama (A1, A2):** `llm.py` (cevap turu `answer_client`, `num_predict`, `truncated`),
`templates.py` (`failure_answer`, `unsupported_note`, `CANCELLED`), `engine.py` (`delivered_by`:
model | harness_template | validator_fallback | cancelled; `truncated`, `interrupted`; şablon
cevapta HUMAN_REVIEW REQUIRED), `policy.mismatched_fields` (ENTITY_MISMATCH ile şablon aynı alan
karşılaştırmasını kullanır), `cli.py` (çıkış 130), `log.replay` (yarım koşu). `Route`
`unsupported_requests` alanı (A3 doldurur). Denetim: FT verisi 4 dosyada SHA aynı; altın konuşmalar
yalnız `route.unsupported_requests: []` satırıyla yeniden yazıldı (mesajlar, kararlar ve diğer
alanlar birebir aynı). Test: `tests/test_harness_fallbacks.py`.

### A3. Router
- **Grup eş anlamlıları:** her grup için TR/EN tekil ve çoğul (bankalar/banks, çelik/steel,
  havayolu/airline(s) …); grup kalıbı tekil "stock/share" ve tek başına çoğul grup adını da kabul
  eder ("bankalar yükseliyor mu", "airline stock"). "Merkez Bankası" / "central bank" banka grubu
  değildir.
- **Karşılaştırma:** iki (ya da daha çok) evren hissesi ve karşılaştırma sözcüğü (karşılaştır,
  hangisi daha iyi, kıyasla, compare, which … better, versus/vs) → tür `general_descriptive` kalır
  (etiketler tanımlayıcı), plan **`relative_comparison`**: tek durum RUN_SECTOR_RELATIVE_ANALYSIS,
  `rank_sector_relative_strength`; hisseler aynı gruptaysa `group=<grup>`, değilse
  `tickers=[...]` (sektör benchmark'ı XU100, araç kuralı). ENTITY_MISMATCH grup/hisse listesini
  denetler. Pencere sorudan (yoksa aracın varsayılanı).
- **Desteklenmeyen istek tespiti** (`Route.unsupported_requests`, kod listesi; mevcut
  `unsupported` plan-düzeyi gerekçe ayrı kalır): `valuation_ratio` (F/K, PD/DD, FD/FAVÖK, P/E,
  P/B, EV/EBITDA), `inflation_relation` (enflasyon/TÜFE ile hisse ilişkisi), `rate_decision_relation`
  (faiz kararı/indirimi/artırımı ile hisse ilişkisi), `ma_cross` (golden/death cross, hareketli
  ortalama kesişimi), `macd_condition` (MACD koşullu olay), `up_streak` (art arda yükseliş
  sonrası). Tespit edilince: analiz yapıldıysa cevaba deterministik not satırı eklenir ("Not:
  araçlar X'i sınamıyor; yapılan analiz Y."), sınanabilir analiz yoksa (tanımlayıcı plan veya
  tek desteklenmeyen istek) A2 şablonu. Durum mesajına da aynı not girer (model sınanmamışı
  sınanmış gibi sunmasın). `up_streak` sorusunda çıkarım `streak_reversal` üretmez.
- **Dönem ayrımı (ikisi birlikte):** takvim örüntüsü sorusunda router dönemi her zaman verir:
  iki aralık → örneklem içi/dışı; tek aralık → o aralık örneklem içi, dışı yok; aralık yok →
  DATA_START – as_of örneklem içi, dışı yok. Durum mesajında "Örneklem içi … / Örneklem dışı: yok"
  satırı. ENTITY_MISMATCH `test_weekday_pattern` için `in_sample` ve `out_of_sample` alanlarını
  denetler (model kendi ayrımını uyduramaz).

**Uygulama (A3):** `router.py` (`GROUP_PLURALS`, tekil stock/share, `CENTRAL_BANK` maskesi,
`COMPARE` + `same_group` -> `Route.plan = "relative_comparison"`, `UNSUPPORTED_REQUESTS`,
`sample_split` tek dönem / dönemsiz), `params.py` (`up_streak`, `CONDITION_UNSUPPORTED`),
`plans.py` (`relative_comparison`, takvim planında `in_sample`/`out_of_sample` denetimi),
`policy.mismatched_fields` (dönem alanları, `tickers` küme olarak, "out_of_sample verme" ipucu),
`templates.PARTIAL_UNSUPPORTED`, `format.context_lines` ("Örneklem dışı: yok"). Ayrıntılar:
- **Kısmi ve bütün istek:** yalnız `macd_condition` kısmidir (desteklenen olay yine sınanır, cevaba
  not). Diğer kodlarda isteğin kendisi desteklenmez: plan `out_of_scope` (araç durumu çalışmaz),
  [HARNESS] mesajında "Desteklenmiyor: …" satırı, teslim edilen cevap şablon.
- **MACD koşulu:** MACD ancak bir durum sözcüğüyle anılırsa koşuldur (histogram, yükselirken,
  pozitif, kesti; rising, turned, crossed …); "RSI ve MACD durumu nedir" gösterge sorusudur, işaret
  edilmez (tarama turunda AKBNK sorusuyla görülen yanlış pozitif kod öncesi giderildi).
- **Dönem denetimi** yalnız model `in_sample` verdiyse çalışır; hiç vermezse araç INVALID_PARAMS
  döndürür (mevcut tekrar politikası; öğretmenin bilinçli hata örneği değişmez).
- **Router setleri:** yedi sette tür doğruluğu %100 ve diğer varlık alanları önceki raporlarla
  aynı. Tek fark `router_set_split_v1`: tek aralıklı ya da aralıksız 4 soruda (V04-tr, V04-en,
  R12-tr, R13-tr) set "ayrım yok" (in_sample None) bekliyordu; A3 kuralıyla bu sorularda dönem
  örneklem içi verilir (kullanıcı kararıyla kural değişikliği; set değiştirilmedi, ham sonuç
  in_sample %66,7 olarak kalır).
- **Tarama soruları (model çağrılmadan):** airline -> sector_catch_up HAVAYOLU; THYAO–PGSUS ->
  relative_comparison (grup HAVAYOLU); KCHOL art arda yükseliş -> up_streak; SASA tek aralık ->
  örneklem içi 2024-01-01 – 2025-12-31, dışı yok; EREGL F/K -> valuation_ratio; TUPRS enflasyon ->
  inflation_relation; "Merkez Bankası … bankalar" -> grup BANKA, rate_decision_relation.

### A4. Doğrulayıcı anlam denetimleri
Kanıt paketinin sayı → alan eşlemesiyle (`committed[].sources[].path`):

| Denetim | Kural | İhlal |
|---|---|---|
| p sayısı | "p", "p-değeri", "Holm p", "p value" ile yazılan sayının kaynaklarından en az biri p alanı (son anahtar `p`, `p_value`, `*_p`, `p_*`) | **sert** |
| Yön | olumlu yön sözcüğü (yendi, geçti, aştı, daha iyi, yükseldi, arttı; beat, outperformed, exceeded, rose, gained) ile aynı yan cümlede ilk sayı negatif (metinde eksi ya da tüm kaynak değerleri negatif) ve yan cümlede olumsuzluk yok ("did not beat −1,11", "yenemedi", "geride kaldı" doğru kabul) | **sert** |
| Korelasyon adı | "korelasyon/correlation" cümlesindeki sayı bir korelasyon alanındaysa ad alanla uyuşur: `stock_*` hisse–kur (XU100 adı yok), `xu100_*` XU100–kur (hisse adı yok), `excess_vs_xu100_*` fazla getiri–kur (fazla/göreli/excess adı var) | yumuşak |
| Sorulan ufuk | sorudan çıkarılan ufukların her biri cevap gövdesinde (Kısa cevap + Kanıt) "N gün / N-day / N days / h=N" olarak geçer | yumuşak |

Sert ihlal mevcut [DÜZELT] turunu açar; düzeltmede sürerse cevap reddedilir (şablon). Öğretmen
cevapları bu denetimleri tetiklemez (test). Sonuç: 17 tarama sorusu bist-ft ile yeniden (D, 1
tekrar), denetim başına yakalama sayısı ve önce/sonra tablosu docs/evaluation.md'de.

**Uygulama (A4):** `validator.semantic_checks` (validate'e `asked_horizons`; motor
`extract_params` ufuklarını, `log.replay` aynısını geçirir). Kod sırasında iki ayar (sonuç
görülmeden, öğretmen taramasıyla):
- **Sorulan ufuk** Kısa cevap yerine cevabın **gövdesinde** (Kısa cevap + Kanıt; Uyarılar sayılmaz)
  aranır: öğretmenin ideal cevapları ufukları Kanıt satırlarında verir; yalnız Kısa cevap
  denetlenseydi 24 öğretmen cevabı tetiklenir ve FT verisi değişirdi. Tarama turundaki GUBRF örneği
  (10 gün soruldu, cevapta 10 gün hiç yok) yine yakalanır.
- **Temel veri tepkisi sorusunda sorulan ufuk bilgi düzeyinde** (onaylanan plandan sapma, FT verisi
  koruması): gövde kuralıyla da FT verisi üretiminde 24 öğretmen cevabı (hepsi
  `fundamental_reaction`; öğretmen şablonu yalnız ana ufku yazar) doğrulayıcıdan kalıyor, senaryo
  elenip yerine başkası çekildiği için train/val/rejected SHA'ları değişiyordu. Bu türde bulgu
  `validations[].info` ve raporlarda sayılır, [DÜZELT] açmaz; diğer türlerde yumuşak ihlal kalır.
  Öğretmen şablonunun eksiği (c) kapsamındadır (docs/finetune_v2_design.md B5).
- **Yan cümle sınırı** virgül/iki noktadan sonra boşluk ister (Türkçe ondalık virgülü "−1,11"
  bölünmez).
- `log.replay` A3 planını (bütün desteklenmeyen istek -> out_of_scope, `relative_comparison`)
  RISK_GATE yeniden hesabında kullanır (A3 commit'inde eksikti).
- **Düzeltme turu muafiyeti (tarama koşusunda bulundu, 608d1ba sonrası):** motor [DÜZELT]
  mesajını izinli metne ekler; mesaj işaretlenen sayıyı içerdiği için düzeltilmiş cevapta aynı
  hata "sorudaki sayı" sayılıp muaf kalıyordu (T06 ASELS "p 15,8 puan" ikinci cevapta geçti). A4
  kaynakları artık yalnız zarflardan aranır (`validator._sources`). Aynı muafiyet "desteksiz sayı"
  denetiminde de vardı; 2026-11-29 kullanıcı kararıyla kapatıldı: [DÜZELT]/[FIX] mesajı izinli
  metne girmez (`engine`, `log.allowed_before_answer`, `log.evidence`; `format.is_correction`).
  FT SHA ve altınlar aynı; test `test_correction_numbers_do_not_become_allowed`.
Test: `tests/test_harness_validator_a4.py` (her denetimde yakalanan ve yakalanmayan örnekler;
olumsuzluk kalıpları "did not beat", "lagged", "yenemedi", "geride kaldı").

## B3: desteklenmeyen istekte en yakın desteklenen analiz (2026-11-29, kullanıcı kararı; kod öncesi)

A3'te bütün desteklenmeyen istekte (`whole`) araç durumu çalışmıyor, şablon cevap gidiyordu. B3
kararıyla bu kodlar için **en yakın desteklenen analiz planı** çalışır, cevaba deterministik not
eklenir. Tür etiketleri tanımlayıcıdır (`general_descriptive` gate'i): aday etiket asla verilmez;
tavsiye isteğinde ret her zaman geçerli (mevcut RISK_GATE ve doğrulayıcı).

| Kod | Plan | Durum ve araç | ENTITY_MISMATCH | Not (Y) |
|---|---|---|---|---|
| valuation_ratio | `nearest_fundamentals` | LOAD_FUNDAMENTALS: get_fundamental_metrics | ticker | mevcut temel metrikler (yalnız tablolardaki kalemler) |
| ma_cross | `nearest_indicators` | CALCULATE_TECHNICALS: calculate_indicators (bağlam penceresi as_of − 101 gün) | ticker | güncel SMA/EMA durumu |
| inflation_relation | `nearest_macro` | LOAD_MACRO_CONTEXT: get_macro_context | **ticker verilmez** (kur ilişkisi sınanmaz) | makro bağlam (TÜFE, reel faiz) |
| rate_decision_relation | `nearest_macro` | LOAD_MACRO_CONTEXT: get_macro_context | **ticker verilmez** | makro bağlam (politika faizi geçmişi) |

- **Not satırı** Kanıt başlığının hemen altına: TR "- Not: Araçlar X'i sınamıyor; aşağıdaki yalnız
  Y'dir, iddianın kanıtı değildir." EN "- Note: The tools do not test X; what follows is only Y, not
  evidence for the claim." [HARNESS] mesajında da aynı bilgi ("Desteklenmiyor: …; sınanmış gibi
  sunma").
- **"Verilmez" denetimi:** `get_macro_context` çağrısında `ticker` (ve `fx`) verilirse
  ENTITY_MISMATCH, ipucu "ticker verme" / "omit ticker" (dönem alanlarındaki `{}` kuralının
  genellemesi). Tek düzeltme turu ve tekrar politikası aynı.
- Plan seçimi: birden çok kod varsa sıra valuation_ratio > ma_cross > rate_decision_relation >
  inflation_relation. `up_streak` (ve kısmi `macd_condition`) araç eklentilerine kadar A3
  davranışında kalır (şablon / not), eklentilerden sonra desteklenmeyen listesinden çıkar.
- Zorunlu durum başarısız olursa A2 şablonu; analiz yapılırsa model cevabı + not satırı.
- Değişmezlik: öğretmen verisinde bu kodlar tetiklenmiyor (A3 denetimi); FT SHA ve altınlar
  denetlenir. Tarama T11, T15, T16 ve param_set_v2 Q12 bu planlarla çalışır.

**Uygulama (B3):** `plans.py` (`nearest_fundamentals`, `nearest_indicators` — bağlam penceresi
normalizasyonu —, `nearest_macro`), `templates.choose_plan` (motor ve `log.replay` aynı seçim;
B3 planı plan düzeyindeki `unsupported` gerekçesinden önce gelir: "Merkez Bankası … bankalar"
grup makro testi yok ama politika faizi bağlamı var), `templates.nearest_note` +
`insert_after_evidence_head`, `policy.mismatched_fields` `{}` = "verme" genellemesi (dönem
alanlarındaki kuralın aynısı). Test: `tests/test_harness_b3.py`. A3 testindeki "bütün desteklenmeyen
istek → şablon" örneği F/K yerine art arda yükseliş sorusuna alındı (F/K artık B3 planında).

**Araç eklentileri sonrası (2026-11-29):** `params` art arda yükseliş kalıbını
`{"type": "streak_reversal", "direction": "up", "n", "m"}` olarak çıkarır ("ertesi gün" → m = 1);
"MACD histogramı yükselirken/düşerken" → `macd_hist_rising/falling` koşulu. Router'da `up_streak`
desteklenmeyen listesinden çıktı; `macd_condition` yalnız histogram dışındaki MACD durumlarında
(pozitif, sinyal kesişimi …) kalır. `policy._pattern_matches` seri yönünü karşılaştırır. Değişmezlik
denetimi bu noktadan sonra SHA değil **şema dışı içerik**: araç şeması eğitim örneklerine gömülü
olduğundan (`tools`, `prompt_tokens`, `tokens`) bunlar hariç her örnek eski FT verisiyle aynı.
Ölçülen: train/val/test'te 84 örnek farklı, hepsinde fark yalnız öğretmenin bilinçli hatalı koşul çağrısına dönen INVALID_PARAMS mesajındaki geçerli koşul listesi (iki yeni MACD koşulu); başka fark yok.

### bist-ft2 kalıp denetiminde bulunan iki genel açık (2026-11-29; kod öncesi)

- **"EUR/TRY" ve "USD/TRY" yazımı:** router kur sinyali (`MACRO`) ve `fx_of` "eur/tl", "eurtry"
  ve "euro"yu tanıyor, İngilizce "EUR/TRY"yi tanımıyordu (soru genel soru sayılıyordu). Kur kalıbına
  `eur/?try` ve `usd/?try` eklenir.
- **Ufuk ifadesinin konumu:** `params` seri sonrası gün sayısını (`m`, "next N days") ve büyük
  düşüş ufuklarını yalnız olay ifadesinden **sonra** arıyordu; İngilizcede doğal sıra "over the next
  2 days after 3 consecutive up days" (önce ufuk). Sonrasında bulunmazsa sorunun tamamında aranır
  (pencere ve tutma ifadeleri hariç kuralı aynı).

## Dürüstlük sertleştirmesi (2026-11-30, kullanıcı kararı)

**(a) Desteksiz sayı sert ihlal (teslim kuralı).** Desteksiz sayı (hiçbir zarfta olmayan, soruda
ve harness mesajlarında da geçmeyen; [DÜZELT] metni izinli değildir) içeren cevap **hiçbir
kurulumda teslim edilmez**: D'de tek [DÜZELT] turundan sonra hâlâ varsa, C'de (düzeltme turu yok)
doğrudan. D'de sert ihlal kalan cevap da teslim edilmez (önceki kural). Yerine
`templates.rejected_answer` gider: yalnız çalışan araçların kimlikleri, gate, zorunlu uyarılar ve
RISK_GATE'in birincil etiketi; ihlalin içeriği (desteksiz sayı, analiz sonrası tarih, yasak ifade)
tekrar edilmez, yalnız türü ve sayısı ("1 desteksiz sayı", "1 sert ihlal"). Önceki şablon
(`engine.fallback_answer`) ihlal metnini, dolayısıyla desteksiz sayıyı ve analiz sonrası tarihi
olduğu gibi yazıyordu; kaldırıldı. `rejected` ve `human_review: REQUIRED` bu durumda işaretlenir.
Doğrulayıcının sert/yumuşak listeleri ve [DÜZELT] metni değişmedi (öğretmen konuşmaları ve FT
verisi aynı kalır; sınıflama değil teslim kuralı değişti). Test `tests/test_harness_fallbacks.py`.

**(b) Harness metni model çıktısından ayrı.** Sonuçta ve günlükte (`log.json`):
`delivered_by` artık yalnız `"harness"` ya da `"model"`; harness ise neden `delivered_reason`:
`template` (A2/A3: analiz yapılamadı), `validator_fallback` (doğrulayıcı reddetti), `cancelled`.
`model_output`: modelin son cevabı, harness teslim ettiğinde de saklanır (yoksa null).
`harness_notes`: model cevabına harness'in eklediği satırlar (B3 en yakın analiz notu, A3
desteklenmeyen istek notu) ayrıca; `delivered` bunların birleşimidir. CLI teslim edilen metnin
başına `[Harness şablonu: model çıktısı değildir]`, not satırlarına `[Harness notu, model çıktısı
değildir]` yazar. İz kaydı için ayrıca: `model_options` (Ollama seçenekleri: araç turları ve cevap
turu, `OllamaModel.run_options`) ve her turun `started_at` zaman damgası (`turns`). Koşu ve araç çağrısı zamanları (2026-11-30, duyuru: zaman damgaları): sonuçta `_timing` (altın konuşmaların dışında, saat değeri deterministik değil), günlükte `timing`: koşunun `started_at`/`finished_at`'i ve her zarfın (eid) çalıştırma başlangıç/bitişi; iz kaydında `timing` ve `tool_calls[].started_at/finished_at`. Eski günlükler
(`delivered_by` = harness_template / validator_fallback / cancelled, alan yok) okunurken korunur.

## Harness düzeltmesi H1–H3: örüntü ve kur çıkarımı, geçersiz örüntüde düzeltme turu (2026-11-30, kullanıcı kararı; kod öncesi)

Kaynak: bist-ft2 param_set_v2 koşusu (`eval/results/2026-11-29_param_v2_ft2`) Q03, Q04, Q05, Q20
hataları. **param_set_v3 geliştirmede kullanılmaz** (sorular router'a/harness'e verilmez; set bu
kurallardan önce commit'lendi). Not: param_set_v3'ün metni kullanıcının mesajında bana ulaştı; o
yüzden yeni sözcük kuralları yalnız (1) bu dört sorudan, (2) kullanıcının saydığı biçimlerden
("hafta başı/sonu N gün", gün aralığı + yön dizileri, sonraki gün sayısı m, Euro/TL, EUR/TL, EUR/TRY,
avro) ve (3) önceden var olan sözcük dağarcığından (öğretmen şablonları `templates_v2`, router)
alınır; v3'e özgü kalıp eklenmez. Kurallar soruya değil sözcük sınıflarına bağlıdır.

Teşhis (günlüklerden):

| Soru | Çıkarım (Sorudan satırı) | Model | Sonuç |
|---|---|---|---|
| Q03 "hafta başı üç gün yükseliş, perşembe ve cuma düşüş" | örüntü yok ("hafta başı N gün" tanınmıyor) | `weekday_effect {days:[3]}` → INVALID_PARAMS, sonra `weekday_effect` | yanlış örüntü çalıştı |
| Q04 "rises on Monday … give it back on Tuesday" | örüntü yok ("give it back" yön sözcüğü değil) | `weekday_effect {day:"Mon"}` → INVALID_PARAMS, aynı argüman | REPEATED → şablon |
| Q05 "iki gün üst üste düştüğünde ertesi gün" | `streak_reversal n=2`, m yok ("ertesi gün" yalnız yükseliş serisi dalında) | m'siz (araç varsayılanı 2) | m yanlış |
| Q20 "Euro/TL yükseliyor" | **Kur: eurtry çıkarıldı** (satır vardı) | fx vermedi → ENTITY_MISMATCH, aynı argüman | REPEATED → ANALYSIS_UNSAFE |

Q20'de çıkarım doğruydu (önceki özetteki "Euro/TL çıkarılamıyor" yanlıştı); hata modelin "Kur"
satırını argümana koymaması. H2 yazım çeşitlerini genişletir ama Q20'nin kendisini düzeltmez.

**H1. Örüntü çıkarımı (`harness/params.py`).**
- **Hafta başı/sonu N gün:** "hafta başı N gün", "haftanın ilk N günü" → ilk N gün (Pzt'den);
  "hafta sonu N gün", "haftanın son N günü" → son N gün (Cum'a kadar); EN "first N days of the week",
  "last N days of the week". N 1–4 (bir–dört / one–four; "hafta sonu" sayısız ise hafta sonu tatili
  anlamına gelebilir, gün grubu sayılmaz).
- **Gün aralığı + yön dizileri:** gün adları, aralıklar ("Pazartesi–Çarşamba", "Monday to
  Wednesday") ve yukarıdaki bloklar yön sözcükleriyle eşleşir (mevcut en yakın grup kuralı). Yön
  sözcüğü sınıfı genişler: geri ver-, geri çekil-, "give (it/them/gains) back", "pull back" → D
  (öğretmen şablonlarındaki "kazancı geri veriyor", "geri çekilme" ve Q04'ten). Bağlaçla ayrılmış atama: yön sözcüğü ile gün grubu arasındaki metinde bağlaç ya da
  noktalama varsa (and, but, then, while, ve, ama, sonra, ardından, virgül, noktalı virgül) o atama
  ancak başka aday yoksa geçerli olur ("rise in the first three days of the week and fall in the
  last two days": "fall" ilk gruba değil ikinciye). Yön alamayan grup
  varsa örüntü çıkarılmaz (tutucu ilke değişmez).
- **Sonraki gün sayısı m (seri):** düşüş ve yükseliş serisinde aynı kural: "sonraki / izleyen /
  takip eden M gün", "next / following M (trading) days" → M; "ertesi gün", "bir sonraki gün", "next
  day", "following day", sıra sözcüğü ("üçüncü gün") → 1. Önce seri ifadesinden sonra, yoksa sorunun
  tamamında aranır (pencere ve tutma ifadeleri hariç kuralı aynı).

**H2. Kur yazımları (`router.FX_EUR`, `FX_USD`; router `MACRO` sinyali ve `fx_of` aynı deseni
kullanır).** EUR: euro, avro (Türkçe ekleriyle: avronun, avroya), EUR/TL, EUR/TRY, EUR-TRY, EURTRY,
EUR TL, €. USD: dolar, dollar, USD/TL, USD/TRY, USD-TRY, USDTRY, $ yalnız kur bağlamında değil
(tutar olabilir) → eklenmez. "European", "Europe" EUR sayılmaz.

**H3. Sorudan örüntü yokken geçersiz örüntü: açık düzeltme turu.** Koşul: durumun aracı
`test_weekday_pattern`, sorudan örüntü çıkarılmamış (`expected["pattern"]` yok, dolayısıyla
ENTITY_MISMATCH denetlenemez) ve araç zarfı INVALID_PARAMS hatası `pattern` alanında. Bu durumda
tekrar mesajı genel "hata mesajındaki düzeltmeyle" satırının yerine açık düzeltme satırı taşır:
geçersiz alan (zarftaki hata metni) ve şemadaki geçerli biçimler, yer tutucularla (somut değer
yok; şemadan örnek kaldırma kararı korunur):
`weekday_effect` (alan yok; tüm günler raporlanır, soru tek gün sorsa da) | `week_sequence` signs
(Pzt..Cum 5 harf U/D/A), condition_days (1–4) | `streak_reversal` n, m, direction (down/up) |
`large_move_reversal` threshold_pct, horizons. Tekrar hakkı 1 (değişmedi); ikinci çağrı da geçersiz
ya da aynıysa durum başarısız olur ve A2 deterministik şablonu gider (mevcut yol). Örüntü
çıkarılmışsa (Sorudan satırı dolu) davranış değişmez (ENTITY_MISMATCH somut değeri verir).

**Doğrulama:** çıkarım birim testleri yalnız param_set_v2 Q03/Q04/Q05/Q20 ve kural başına sentetik
cümlelerle (v3 cümlesi kullanılmaz); FT verisi SHA'ları (bist-ft `ft_cmp`, data_v2 `cmp`) ve altın
konuşmalar aynı kalmalı, değişirse durulur ve kullanıcıya sorulur. Önceki router/param setlerinde
çıkarım ham raporlanır (`run_params_eval`); gerileme varsa bildirilir.

## H4: ENTITY_MISMATCH sonrası tam düzeltilmiş çağrı (2026-11-30, seçim sonrası; kod öncesi)

Seçimden sonra yapılan harness iyileştirmesi; model seçimini etkilemez (bist-ft), yalnız seçilen
modelle gerilemezlik ölçülür (docs/evaluation.md). Kaynak: sunum provası (e935f16) 7.2 S2 TR'de
bist-ft `weekday_effect {days: [...]}` önerdi; ENTITY_MISMATCH mesajı yalnız hatalı alanı verdi
(`pattern={"type": "week_sequence", "signs": "DDDUU"} ver`), model aynı argümanı tekrarladı → A2.

**Kural:** ENTITY_MISMATCH sonrası tekrar [DURUM] mesajı, genel tekrar satırına ek olarak düzeltilmiş
çağrının **tamamını** kopyalanabilir tek satır JSON olarak verir: modelin önerdiği argümanlar,
çelişen alanlar sorudaki değerle değiştirilmiş (örüntüde tüm `pattern` nesnesi; verilmemesi gereken
alan — soruda olmayan örneklem dışı dönem, B3'te ticker/fx — çıkarılmış), diğer argümanlar modelin
verdiği gibi (`as_of` harness'indir, satıra yazılmaz). Biçim: `Düzeltilmiş çağrı (aynen kullan):
<araç> <JSON>` / `Corrected call (use as is): <tool> <JSON>`. ENTITY_MISMATCH araç mesajı (hatalı
alanın düzeltme metni) değişmez; satır yalnız eklenir. Genel kural: tüm planlar ve denetlenen
alanlar, soruya özel değil. Tekrar hakkı 1 değişmez; aynı argüman yine REPEATED_ARGUMENTS → A2.

**Değişmezlik:** bist-ft'nin FT verisinde (fmt_v2, finetune/data) ve altın konuşmalarda
ENTITY_MISMATCH geçmiyor (denetlendi); bunlar aynı kalmalı. bist-ft2 verisi (data_v2) EM turları
içerir: yeniden üretimde bu satırlar fark eder; donmuş data_v2 dosyaları ve bist-ft2 ölçümleri
değişmez (bist-ft2 deneydir, yeniden eğitim yok).
