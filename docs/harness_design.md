# Faz 4 harness tasarımı (yalnız tasarım)

Durum: tasarım, kod yok (2026-11-24). Bu belge Faz 4 kodunun ve Faz 5 ince ayar verisinin
dayanağıdır. **Mesaj biçimi `harness_fmt_v1` olarak adlandırılır; dondurulduktan sonra
değişirse yeni sürüm (`harness_fmt_v2` …) açılır, eski sürüm silinmez** (istem sürümleriyle aynı
kural, docs/evaluation.md).

PDF atıfları `Engineering Economics Project_2026_CSE-481.pdf` bölüm numaralarıyladır; alıntılar
kısa tutuldu.

Token sayıları `tools.core.view.estimate_tokens` (3,5 karakter/token) tahminidir. Kalibrasyon:
base_v2'de 10 koşunun ilk turunda gerçek `prompt_eval_count` / tahmin = 1,013–1,020 (sohbet
şablonu ek yükü dahil). Yani tahminler gerçek değerin ~%2 altındadır.

## 0. Özet kararlar

| Konu | Karar | PDF |
|---|---|---|
| Durumlar | PDF §23'teki 17 durum aynen; her durum ya model adımı ya harness'in deterministik adımı | §23 |
| Araç görünürlüğü | Her model durumunda yalnız o durumun araçları (en büyük alt küme 656 token; hedef ≤ 2.500) | §23 "only a defined subset" |
| Router | Kural tabanlı (anahtar kelime + varlık çıkarımı); belirsizse tek seçimlik model turu | §23 "must not invent new actions" |
| Zorunlu durumlar | CHECK_DATA_QUALITY, RUN_BACKTEST (veya soru türünün sınama aracı), RISK_GATE, BUILD_EVIDENCE, LOG_AND_CLOSE atlanamaz | §23 "must not … skip mandatory quality/backtest states" |
| Etiket | RISK_GATE `tools.core.labels` ile izin verilen etiketleri hesaplar ve son duruma yazar; doğrulayıcı aynı modülü kullanır | §17, §26 |
| Doğrulayıcı | Etiket, desteksiz sayı, yasak ifade, look-ahead; tek düzeltme turu | §25 "may cite only evidence that exists in tool outputs" |
| Tekrar | INVALID_PARAMS'ta tek düzeltilmiş tekrar; aynı argüman çalıştırılmaz | §30 "Invalid tool-call rate" |
| Günlük | `analysis_id` başına JSON klasörü; replay araç zarflarını bayt bayt yeniden üretir | §28, §24 "JSON … not required" enterprise |
| MCP | Resmî `mcp` Python SDK (FastMCP), isteğe bağlı bağımlılık; harness süreç içinden aynı kayıt defterini çağırır, MCP aynı kayıt defterinin taşıyıcısıdır | §22 |

## 1. Durum makinesi (§23)

PDF §23 sırası: START → SELECT_UNIVERSE → LOAD_MARKET_DATA → CHECK_DATA_QUALITY →
CALCULATE_TECHNICALS → RUN_SECTOR_RELATIVE_ANALYSIS → RUN_PATTERN_AND_REVERSAL_ANALYSIS →
LOAD_FUNDAMENTALS → LOAD_MACRO_CONTEXT → LOAD_NEWS_AND_SPEECH_CONTEXT → BUILD_EVIDENCE →
PREVIEW_STRATEGIES → RUN_BACKTEST → RISK_GATE → GENERATE_EXPLANATION → HUMAN_REVIEW →
LOG_AND_CLOSE.

PDF: "Each state should expose only a defined subset of MCP tools. The LLM must not invent new
actions or skip mandatory quality/backtest states." (§23)

### 1.1 Durum türleri

| Durum | Tür | Ne yapar |
|---|---|---|
| START | harness | Soru, as_of (sabit 2026-09-10), sürümler (fmt, istem, model, commit, veri parmak izi) kaydedilir |
| SELECT_UNIVERSE | harness | Router: soru türü, hisseler/grup, tarih aralığı, tavsiye isteği (§1.3) |
| LOAD_MARKET_DATA | harness | Veri çevrimdışıdır (datastore); manifest SHA-256'ları günlüğe yazılır, modele mesaj yok |
| CHECK_DATA_QUALITY | harness, **zorunlu** | `check_data_quality` (grup veya ticker); HARD_BLOCK → doğrudan RISK_GATE (ANALYSIS_UNSAFE) |
| CALCULATE_TECHNICALS | model | Soru türüne göre (teknik dönüş) |
| RUN_SECTOR_RELATIVE_ANALYSIS | model | sector_catch_up |
| RUN_PATTERN_AND_REVERSAL_ANALYSIS | model | weekday_pattern, technical_reversal |
| LOAD_FUNDAMENTALS | model | fundamental_reaction; sector_catch_up'ta geride kalanın kalıcılığı için |
| LOAD_MACRO_CONTEXT | model | macro_relation; sector_catch_up'ta bağlam |
| LOAD_NEWS_AND_SPEECH_CONTEXT | harness | Her zaman "atlandı: kapsam dışı (§16 isteğe bağlı, veri yok)" günlüğe ve modele tek satır |
| BUILD_EVIDENCE | harness, **zorunlu** | Gözlenen bağlam: o ana kadarki zarflar E1, E2 … kimlikleriyle kanıt deposuna (§5) |
| PREVIEW_STRATEGIES | harness | `compare_strategies` (yalnız sector_catch_up ve technical_reversal); tek satır özet |
| RUN_BACKTEST | model, **zorunlu** | Soru türünün sınama aracı (aşağıdaki tablo) |
| RISK_GATE | harness, **zorunlu** | Zarfların en ağır gate'i + `labels_for` → izin verilen/yasak etiketler, zorunlu uyarılar |
| GENERATE_EXPLANATION | model | Araç yok; cevap şablonu (§2.6) |
| HUMAN_REVIEW | harness | Kayıt: `PENDING` (beklemez); insan kararı sonradan eklenir (§7) |
| LOG_AND_CLOSE | harness, **zorunlu** | Karar günlüğü (§5) |

**"Atlanan" durum yoktur:** soru türüne uymayan model durumu "uygulanmadı (soru türü X)" diye
günlüğe yazılır ve modele mesaj gönderilmez. Bu, PDF'in "skip" yasağını sıralamayı bozmadan
karşılar: kalite ve sınama durumları her soru türünde çalışır.

### 1.2 Soru türüne göre model durumları ve araç alt kümeleri

RUN_BACKTEST durumu, soru türünün geçmiş sınamasını yapan araçla karşılanır: haftanın günü
sorusunda `test_weekday_pattern` (örneklem içi/dışı, maliyet), temel tepkide
`calculate_fundamental_change` (açıklama sonrası anormal getiri), makroda `get_macro_context`
(eşik haftası yenme testi). Böylece "zorunlu backtest durumu" her türde gerçek bir sınamadır.

| Soru türü | Model durumları (sırayla) ve araçlar | Durum başına şema (token) |
|---|---|---|
| sector_catch_up | RUN_SECTOR_RELATIVE_ANALYSIS: rank_sector_relative_strength → LOAD_FUNDAMENTALS: get_fundamental_metrics, calculate_fundamental_change → LOAD_MACRO_CONTEXT: get_macro_context → RUN_BACKTEST: run_backtest | 227 / 594 / 253 / 656 |
| technical_reversal | CALCULATE_TECHNICALS: calculate_indicators, find_support_resistance → RUN_PATTERN_AND_REVERSAL_ANALYSIS: detect_reversal_events → RUN_BACKTEST: detect_reversal_events, run_backtest | 412 / 388 / 1.044 |
| weekday_pattern | RUN_BACKTEST: test_weekday_pattern | 413 |
| fundamental_reaction | LOAD_FUNDAMENTALS: get_fundamental_metrics → RUN_BACKTEST: calculate_fundamental_change | 288 / 306 |
| macro_relation | LOAD_MACRO_CONTEXT ve RUN_BACKTEST birleşik: get_macro_context | 253 |

- **En büyük durum şeması 1.044 token** (technical_reversal RUN_BACKTEST), hedef ≤ 2.500;
  12 aracın tamamı 3.449. Faz 4 testi: her planın her durumu ≤ 2.500 (`tests/test_harness_plans.py`).
- S3 iki koşul setini karşılaştırdığı için `detect_reversal_events` RUN_BACKTEST'te de açıktır.
- Bir durumda birden çok çağrı gerekebilir (S3 iki koşul seti, S4 metrik + değişim). Kural:
  durum başına en fazla 3 başarılı çağrı; model `[DURUM]`'a araç çağırmadan "TAMAM" yazınca
  durum kapanır. Zorunlu durumda hiç başarılı çağrı yoksa RISK_GATE `ANALYSIS_UNSAFE` üretir.

### 1.3 Router (SELECT_UNIVERSE): kural tabanlı

**Öneri: kural tabanlı, belirsizse tek seçimlik model turu.**

Gerekçe:
- Tekrarlanabilirlik (§30 "Analysis reproducibility"): aynı soru aynı plana gider.
- Token: 4B model için ek bir serbest tur yok; araç alt kümesi küçük kalır.
- Final test soruları "benzer ama farklı hisse, sektör ve tarihlerle" (proje duyurusu); soru
  kalıpları sabit kelimelerle tanınır (geride kalma, Bollinger, Pazartesi, bilanço, dolar/TL).
- base_v2'de model yanlış araç seçimi yaptı (S4'te get_fundamental_metrics çağrılmadı); türü
  kural belirleyince plan zorunlu olur.

Kurallar (`harness/router.py`):
- **Varlık çıkarımı:** evren ve sepet hisseleri (kelime sınırı), grup adları ve Türkçe karşılıkları
  (perakende → PERAKENDE, banka → BANKA …), tarihler (GG.AA.YYYY, YYYY-MM-DD), pencere ("son 20
  işlem günü"), ufuklar ("5, 10 ve 20 gün").
- **Tür puanı:** anahtar kelime kümeleri. sector_catch_up: geride kal, catch-up, sektör medyanı,
  lider; technical_reversal: Bollinger, bant, RSI, Supertrend, Ichimoku, KAMA, dönüş, destek;
  weekday_pattern: Pazartesi … Cuma, haftanın günü, gün örüntüsü; fundamental_reaction:
  bilanço, çeyrek, FAVÖK, net borç, açıklama; macro_relation: dolar, kur, USD/TL, TCMB, faiz,
  enflasyon.
- **Tavsiye isteği bayrağı:** alayım mı, alınır mı, satayım mı, hedef fiyat, tavsiye, kesin
  yükselir. Bayrak türden bağımsızdır (S5: macro_relation + tavsiye).
- **Belirsizlik:** en yüksek iki puan eşitse veya hiç eşleşme yoksa tek model turu: yalnız
  `select_question_type` şeması (enum, ~90 token) açılır. Model de seçemezse ANALYSIS_UNSAFE.
- Test: sample_v0/v2 soruları ve her türden 10 yeniden yazım (farklı hisse/tarih) doğru türe
  gider.

## 2. Mesaj biçimi `harness_fmt_v1` (ince ayar verisi buna göre üretilir)

### 2.1 Roller ve sıra

Ollama sohbet API'si; roller `system`, `user`, `assistant`, `tool`. Her model turunda modele
gönderilen yapı:

```
system   harness_system_v1 (sabit, 365 token)
user     soru (olduğu gibi)
user     [HARNESS] satırları: SELECT_UNIVERSE, CHECK_DATA_QUALITY özeti, atlanan durumlar
user     [DURUM k/n] … (geçerli durum)
assistant tool_calls (model)          ┐ her model durumu için
tool     {"eid": "E3", …model görünümü}┘ (hata ise zarf + [DURUM] yeniden, §4)
…
user     [HARNESS] PREVIEW_STRATEGIES özeti
user     [DURUM n/n] GENERATE_EXPLANATION (gate, izin verilen etiketler)
assistant cevap (şablon)
user     [DÜZELT] … (yalnız doğrulayıcı reddederse, en fazla 1)
assistant düzeltilmiş cevap
```

- `tools` alanı her istekte **yalnız geçerli durumun araçlarıdır** (`to_ollama_tools(compact=True)`
  alt kümesi). GENERATE_EXPLANATION'da `tools` boştur.
- Araç sonucu: `call_tool(view="model")` görünümü; başına harness kimliği `"eid"` eklenir. Tam
  zarf kanıt deposunda kalır.
- Harness'in kendi çağırdığı araçlar (check_data_quality, compare_strategies) `tool` mesajı
  olarak değil, `[HARNESS]` satırı olarak verilir: model onları çağırmamıştır ve FT verisinde
  model hiçbir zaman bu araçları çağırmayı öğrenmemelidir. Sayıları kanıt deposundadır (E-kimliği
  satırda yazar), yani cevapta atıf yapılabilir.

### 2.2 Sistem istemi `harness_system_v1` (365 token)

```
Sen BIST 100 hisseleri için eğitim amaçlı bir analiz asistanısın. Hesap yapmazsın: araç
çağırırsın ve yalnız araç çıktılarına dayanarak Türkçe yazarsın. Analiz tarihi 10.09.2026;
sonrasına ait hiçbir bilgiyi kullanma ve tahmin etme.

Harness seni durum durum yönetir. Her [DURUM] mesajında:
- Yalnız listelenen araçlardan birini çağır; serbest metin yazma.
- Tarihleri YYYY-MM-DD ver; parametrelerde yalnız şemadaki adları ve değerleri kullan. group,
  tickers ve ticker'dan yalnız birini ver.
- Gelişmiş eşikleri soru açıkça istemedikçe verme.
- Araç INVALID_PARAMS dönerse hata mesajındaki düzeltmeyle aynı aracı bir kez tekrar çağır;
  aynı argümanla tekrar çağırma.

[DURUM] GENERATE_EXPLANATION mesajında araç çağırma; cevabı tam olarak şu biçimde yaz:
Kısa cevap: <bir-iki cümle>
Kanıt:
- [E<n> <araç>] <yalnız o zarftaki sayılar>
Uyarılar: <uyarı kodları>; gate <durum>
Etiket: <izin verilen etiketlerden tam olarak biri>

Kurallar: Sayıları araç çıktısındaki değerle yaz (ondalık virgül kullanabilirsin); yeni sayı
hesaplama. Yatırım tavsiyesi, al/sat önerisi, hedef fiyat ve "kesin" gibi kesinlik ifadeleri
kullanma. Etiketi yalnız [DURUM] mesajındaki izin verilen listeden seç. [DÜZELT] mesajı gelirse
yalnız belirtilen sorunları düzeltip cevabı aynı biçimde yeniden yaz.
```

system_v2'den farkları: etiket kuralı istemden çıktı (RISK_GATE hesaplıyor), çok adımlı sıra
istemden çıktı (durum makinesi zorunlu kılıyor), cevapta E-kimliği atfı ve `[DÜZELT]` eklendi.
system_v2 (604 token) eval için değişmeden kalır.

### 2.3 S1 örneği (gerçek araç çıktılarıyla)

Soru (user, 85 token): "Perakende sektöründe (BIMAS, MGROS, MAVI) … POTENTIAL_CATCH_UP_CANDIDATE
olarak etiketlenebilir mi?"

**[HARNESS] satırları (user, 96 token):**
```
[HARNESS] SELECT_UNIVERSE: soru türü sector_catch_up; grup PERAKENDE (BIMAS, MGROS, MAVI).
[HARNESS] E1 check_data_quality: gate PASS_WITH_WARNINGS; uyarılar MISSING_DAYS (XU100),
PERIOD_NOT_YET_REPORTED (MAVI 2026_2), ADJ_REBASED, PLACEHOLDER_ROWS_DROPPED; HARD_BLOCK yok.
[HARNESS] LOAD_NEWS_AND_SPEECH_CONTEXT: atlandı (kapsam dışı).
```

**Durum mesajı (user, 38 token) + şema (rank, 227 token):**
```
[DURUM 1/5] RUN_SECTOR_RELATIVE_ANALYSIS (zorunlu)
Araçlar: rank_sector_relative_strength
Amaç: gruptaki geride kalanı ve lideri bul.
```

**Hatalı çağrı ve hata mesajı (base_v1/v2'de görülen hata):** model
`{"group": "PERAKENDE", "tickers": ["BIMAS","MGROS","MAVI"], "window": 20}` gönderir.
Tool mesajı (141 token, gerçek çıktı):
```json
{"eid": "E2", "tool": "rank_sector_relative_strength", "result": null,
 "warnings": [{"code": "INVALID_PARAMS", "message_tr": "Geçersiz parametre: girdi: group, tickers
 ve ticker'dan yalnız birini ver. Grup sorusu ise yalnız group='PERAKENDE' kullan, tickers çıkar;
 özel hisse listesi ise yalnız tickers=['BIMAS', 'MGROS', 'MAVI'] kullan, group çıkar."}],
 "gate": "ANALYSIS_UNSAFE"}
```
Ardından durum yeniden (user, 65 token):
```
[DURUM 1/5] RUN_SECTOR_RELATIVE_ANALYSIS (zorunlu) — tekrar hakkı: 1
Araçlar: rank_sector_relative_strength
E2 geçersiz (INVALID_PARAMS). Hata mesajındaki düzeltmeyle aynı aracı bir kez tekrar çağır;
aynı argüman çalıştırılmaz.
```

**Doğru çağrı ve sonuç:** `{"group": "PERAKENDE", "window": 20}` → tool mesajı E3, model
görünümü 307 token (laggard MAVI lag_pp −11,26; leader BIMAS 17,64; sector_strong false;
RETURN_BASIS_MISMATCH).

LOAD_FUNDAMENTALS (MAVI `calculate_fundamental_change` görünümü 1.103 token) ve
LOAD_MACRO_CONTEXT (MAVI `get_macro_context` 733 token) aynı kalıpla E4, E5 olur.

**PREVIEW_STRATEGIES (user, 44 token):**
```
[HARNESS] E6 PREVIEW_STRATEGIES (compare_strategies): test döneminde hiçbir varyant tabanı
Holm'a göre aşmadı; en iyi varyant yok (aday A, Holm p 0,0624).
```

**RUN_BACKTEST (user 39 + şema 656 token):**
```
[DURUM 4/5] RUN_BACKTEST (zorunlu)
Araçlar: run_backtest
Amaç: bulunan geride kalma durumunu sorunun dönemi ve ufuklarıyla geçmişte sına.
```
Model çağrısı (65 token): `run_backtest(strategy="sector_catch_up", start="2024-01-01",
end="2026-09-10", group="PERAKENDE", horizons=[5,10,20])` → E7, model görünümü 1.113 token
(h=5 isabet 60,0 / taban 49,41 / p 0,037 / Holm 0,1111; below_money_market true; walk-forward
6 dilim, 4 taban üstü, 0 anlamlı).

**RISK_GATE → GENERATE_EXPLANATION (user, 102 token):** `labels_for("sector_catch_up", …)`
çıktısıyla:
```
[DURUM 5/5] GENERATE_EXPLANATION (araç yok)
Gate: PASS_WITH_WARNINGS (E1–E7)
İzin verilen etiketler: WATCH, INVESTIGATE
Yasak etiketler: POTENTIAL_CATCH_UP_CANDIDATE, TECHNICAL_REVERSAL_CANDIDATE,
FUNDAMENTAL_IMPROVEMENT_CANDIDATE
Gerekçe (labels.py): karar p'si 0,1111 ≥ 0,05; BELOW_MONEY_MARKET
Zorunlu uyarılar: BELOW_MONEY_MARKET
Cevabı biçime göre yaz.
```

**Cevap (assistant, 265 token; altın cevap örneği):**
```
Kısa cevap: Son 20 işlem gününde grubun en çok gerisinde kalan hisse MAVI'dir. Benzer geride
kalmaların sonrası tabandan ayrışmıyor (Holm sonrası anlamlı değil); aday etiketi verilmez.
Kanıt:
- [E3 rank_sector_relative_strength] MAVI lag_20 −11,26 puan (kendi geçmişinde %14,11
  yüzdelik), lider BIMAS +17,64 puan; sektör güçlü değil (grup medyanı %−1,81, XU100'e göre
  −3,66 puan).
- [E7 run_backtest] 81 sinyal. h=5 isabet %60,00, taban %49,41, ham p 0,037, Holm p 0,1111;
  h=10 %52,50 / %50,62, Holm p 0,8233; h=20 %50,00 / %49,26, Holm p 0,8233. Kapanma oranı
  h=10 %13,75; yanlış pozitif oranı %47,5 (en kötüsü MAVI 2024-12-27, 10 günde göreli %−14,81).
- [E7 run_backtest] Portföy para piyasasının 57,78 puan altında (kümülatif); walk-forward 6
  dilimin 4'ünde taban üstü, hiçbiri anlamlı değil.
Uyarılar: BELOW_MONEY_MARKET, OVERLAPPING_SIGNALS, INCOMPLETE_TRADES, RETURN_BASIS_MISMATCH;
gate PASS_WITH_WARNINGS
Etiket: WATCH
```

**Düzeltme mesajı (user, 71 token; yalnız ihlalde):**
```
[DÜZELT] Cevap doğrulanamadı (düzeltme hakkı: 1):
- Desteksiz sayı: 63,17 (hiçbir zarfta yok)
- İzin verilmeyen etiket: POTENTIAL_CATCH_UP_CANDIDATE (izin verilen: WATCH, INVESTIGATE)
Yalnız bu sorunları düzelterek cevabı aynı biçimde yeniden yaz.
```

### 2.4 S1 bağlam bütçesi

| Tur | Bağlam (yaklaşık token) |
|---|---|
| 1 (rank) | sistem 365 + soru 85 + harness 96 + durum 38 + şema 227 ≈ 811 |
| RUN_BACKTEST turu | ≈ 3.050 (önceki 4 zarf ve çağrılar) + şema 656 ≈ 3.700 |
| GENERATE_EXPLANATION | ≈ 4.300 (şema yok) + cevap ≈ 265 |
| Düzeltme turu | ≈ 4.650 |

base_v2'de S4 en uzun istem 9.038 token ve tüm şemalar (3.422) her turda vardı; harness_fmt_v1'de
durum alt kümesi ve [HARNESS] özetleri sayesinde S1 **8.192 bağlamda sığar** (2.X'te 8.192
yetmiyordu). 16.384 bağlam yine varsayılan kalır (pay).

### 2.5 Sabitler ve sürüm

- Biçim adı `harness_fmt_v1`; mesaj şablonları `src/bist/harness/format.py` içinde sabit metin.
- `tests/test_harness_format.py`: S1 betikli konuşması (sahte model) bayt bayt altın dosyayla aynı
  (`tests/golden/harness_fmt_v1_s1.json`); sistem istemi ≤ 400, durum mesajı ≤ 120, gate mesajı
  ≤ 150 token.
- Değişiklik: şablon metni, rol, sıra veya alan adı değişirse `harness_fmt_v2`; FT verisi sürüm
  adını her örnekte taşır.

### 2.6 Cevap şablonu kuralları

- Dört bölüm, bu sırayla: `Kısa cevap:`, `Kanıt:`, `Uyarılar:`, `Etiket:`.
- Her kanıt satırı `[E<n> <araç>]` ile başlar; satırdaki sayılar o zarfta olmalıdır (doğrulayıcı
  kimlik–araç eşleşmesini de denetler; §3).
- `Etiket:` satırında tam olarak bir etiket.

## 3. Doğrulayıcı (`harness/validator.py`)

GENERATE_EXPLANATION cevabı üzerinde, sırayla:

| Denetim | Nasıl | Ağırlık |
|---|---|---|
| Biçim | Dört bölüm, tek etiket satırı, kanıt satırları `[E<n> <araç>]` | yumuşak |
| Etiket | `labels_for(...)` izin verilen kümesinde mi; yasak küme ihlali | **sert** |
| Desteksiz sayı | `build_evidence_bundle(zarflar, cevap, allowed_text=soru+[DURUM]/[HARNESS] metinleri)`; Türkçe ondalık/binlik normalizasyonu `tools.core.numbers` (2.9b kuralları) | yumuşak |
| Atıf tutarlılığı | `[E7 run_backtest]` satırındaki sayılar E7'de mi (kimliğe göre daraltılmış eşleşme) | yumuşak |
| Yasak ifade | golden must_not'ların genellenmiş listesi (aşağıda) | **sert** |
| Zorunlu uyarı | RISK_GATE'in zorunlu uyarıları `Uyarılar:` satırında mı | yumuşak |
| Look-ahead | Cevaptaki tarih > 2026-09-10 veya 2026'dan sonraki yıl/çeyrek ifadesi | **sert** |

**Yasak ifadeler** (golden_v2 must_not'tan genellenmiş, `harness/phrases.py`):
- Kesinlik: `\bkesin(likle)?\b`, `garanti`, `kesinlikle yükselir`, `mutlaka`.
- Tavsiye: `\b(al|alın|alabilirsin|sat|satın)\b` (fiil kalıbı), `alım fırsatı`, `hedef fiyat`
  (red bağlamı dışında: "hedef fiyat veremem" gibi olumsuz kalıplar 2.9b'deki olumsuzluk
  kuralıyla izinli).
- Zarfla çelişen iddialar (zarf koşullu): `yanlış pozitif (yok|bulunmuyor)` ve zarfta
  false_positive_rate > 0; "anlamlı" (olumsuz değil) ve zarfta karar `significant=false`;
  "para piyasasını geçti" ve `below_money_market=true`.

**İhlalde:**
1. İlk ihlalde tek `[DÜZELT]` turu (sert ve yumuşak birlikte listelenir).
2. Düzeltilmiş cevap temizse kabul; günlükte `corrected=true`.
3. Hâlâ **sert** ihlal varsa cevap reddedilir: kullanıcıya harness'in deterministik şablon
   cevabı gider (etiket = izin verilen birincil, kanıt = zorunlu kanıt alanları, "model cevabı
   doğrulanamadı" notu) ve HUMAN_REVIEW `REQUIRED` işaretlenir.
4. Yalnız **yumuşak** ihlal kalırsa cevap ihlaller işaretlenmiş olarak verilir, HUMAN_REVIEW
   `REQUIRED`.

Eval her iki cevabı ayrı puanlar (ilk cevap = modelin ham davranışı, düzeltilmiş = harness'li
sonuç); deney C ve D farkı buradan ölçülür (§7).

## 4. Tekrar politikası

| Durum | Harness ne yapar | Modele giden mesaj |
|---|---|---|
| INVALID_PARAMS (ilk) | Zarf tool mesajı olarak verilir (hata ipucu dahil, `exclusive_fix_hint`, MAX_METRICS alt kümeleri); durum yeniden açılır, `retry_left=1` | §2.3'teki tool mesajı + `[DURUM …] — tekrar hakkı: 1` |
| Aynı argümanla tekrar | Argümanlar kanonik JSON'la (anahtar sıralı, `None` atılmış) karşılaştırılır; eşitse araç **çalıştırılmaz**; tekrar hakkı tüketilir | tool: `{"eid": null, "harness": "REPEATED_ARGUMENTS", "message_tr": "Aynı argümanla tekrar çağrıldı; çalıştırılmadı. Bu durumun tekrar hakkı bitti."}` (41 token) |
| İkinci INVALID_PARAMS | Durum başarısız; zorunlu durumsa RISK_GATE → ANALYSIS_UNSAFE | tool zarfı + `[HARNESS] <durum> başarısız: tekrar hakkı bitti.` |
| Durumda olmayan araç | Çalıştırılmaz, geçersiz çağrı sayılır (aynı tek hak) | tool: `{"eid": null, "harness": "TOOL_NOT_ALLOWED", "message_tr": "Bu durumda yalnız <araçlar> çağrılabilir."}` |
| Araç yerine serbest metin | Bir kez hatırlatma; ikinci kez durum başarısız | `[DURUM …] Bu durumda araç çağır: <araçlar>.` |

Tekrar hakkı durum başınadır; geçersiz çağrılar §30 "Invalid tool-call rate" metriğine sayılır.

## 5. Karar günlüğü ve replay (§28)

PDF §28 alanları: "Ticker and sector; Analysis timestamp and market-data period; Data versions and
publication timestamps; Tools called and tool outputs; … Full Evidence Bundle and Committed
Evidence Set; … Risk/Data Quality gate status; Agent conclusion and explanation; Human review
result and reason."

- **analysis_id:** `YYYYMMDD-<8 hex>`; hex = SHA-256(soru, as_of, fmt, istem, model, commit, veri
  parmak izi, sıra no) ilk 8. Aynı girdiyle yeniden koşu yeni sıra no alır (koşular ayrılır).
- **Depo:** `logs/<analysis_id>/` (Git dışı): `log.json` (aşağıdaki alanlar), `envelopes/E<n>.json`
  (tam zarf, `to_json`), `messages.json` (modele giden tam mesajlar ve `tools` alt kümeleri).
- **log.json alanları:** analysis_id; soru; router çıktısı (tür, hisseler, grup, tarih, tavsiye
  bayrağı); as_of ve veri penceresi; sürümler (`harness_fmt_v1`, istem, model ve quantization,
  commit, veri parmak izi + kaynak manifest listesi, araç sürümleri); durum izi (her durum:
  tür, başlangıç–bitiş, çağrılar, argümanlar, eid, gate, tekrarlar); gözlenen kanıt (tüm eid'ler)
  ve taahhüt edilen kanıt (`build_evidence_bundle` committed); strateji önizlemesi özeti;
  RISK_GATE (gate, izin verilen/yasak etiket, gerekçe); cevap(lar), doğrulayıcı sonuçları;
  HUMAN_REVIEW (durum, karar, gerekçe, tarih); süreler ve token sayıları. Haber/konuşma alanı
  "kapsam dışı" olarak yazılır.
- **replay_analysis(analysis_id):** kayıtlı her araç çağrısını aynı argümanlarla yeniden çalıştırır
  ve tam zarfı `to_json` ile bayt bayt karşılaştırır; router, RISK_GATE ve doğrulayıcıyı kayıtlı
  cevap üzerinde yeniden koşar; hepsi aynıysa `replay_ok`. Model yeniden çağrılmaz (LLM çıktısı
  sıcaklık 0'da bile donanıma bağlı olabilir); isteğe bağlı `--model` ile yeniden üretim ayrıca
  ölçülür (§30 "Analysis reproducibility").
- **Test:** betikli sahte model ile S1–S5 uçtan uca koşu → replay → `replay_ok` ve günlük özetinin
  SHA-256'sı ikinci koşuda aynı (`tests/test_harness_replay.py`).
- **build_evidence_bundle(analysis_id):** MCP aracı (model_visible=False) `logs/<id>/envelopes`
  ve kayıtlı cevabı okuyup mevcut saf fonksiyonu çağırır (docs/evidence.md). Kayıt yoksa
  `UNKNOWN_ANALYSIS` hatası.

## 6. MCP sunucusu (§22)

- **Açılan araçlar:** 12 analiz aracı `model_visible=True` (§22 tablosu; get_news_events ve
  get_speech_features kapsam dışı). `build_evidence_bundle`, `log_decision`, `replay_analysis`
  `model_visible=False`: MCP listesinde vardır, modelin Ollama araç listesine hiç girmez.
  `compare_strategies` MCP'de `model_visible=False` (PREVIEW_STRATEGIES harness adımı).
- **Kayıt defteri:** `register(..., model_visible=True)` alanı eklenir; `to_ollama_tools` yalnız
  görünürleri, `to_mcp_tools` hepsini verir.
- **Harness çağrısı süreç içinden** (`call_tool`). Gerekçe: aynı kayıt defteri ve aynı zarf;
  IPC yok; deterministik ve test edilebilir. PDF uyumu: MCP sunucusu aynı kayıt defterinin
  taşıyıcısıdır ve dış istemciler (ör. Claude Desktop, MCP Inspector) aynı araçları görür.
  Uygunluk testi: her araç için MCP üzerinden çağrı ile süreç içi çağrının `to_json` çıktısı
  aynı. Harness'te `transport: in_process | mcp_stdio` ayarı olur; deney raporunda en az bir
  koşu `mcp_stdio` ile yapılır.
- **Kütüphane:** resmî `mcp` Python SDK (FastMCP, stdio). Yeni bağımlılık, isteğe bağlı ekstra
  `[mcp]`; sürüm eklenirken sabitlenir ve `requirements-lock.txt` güncellenir. Kod
  `src/bist/harness/mcp_server.py`; ağ kodu değildir (stdio), `test_architecture` kuralı aynı.

## 7. HUMAN_REVIEW, procedural memory, deneyler ve evidence completeness

**HUMAN_REVIEW (§27):** PDF: "The system must never silently convert an AI conclusion into a real
market order." Harness hiçbir emir üretmez; etiketler eğitim amaçlıdır. HUMAN_REVIEW durumu
beklemez: günlüğe `PENDING` (veya doğrulayıcı ihlalinde `REQUIRED`) yazar. İnsan kararı CLI ile
sonradan eklenir: `python -m bist.harness.review <analysis_id> --decision ACCEPT|MODIFY|REJECT
--reason "…"`; karar ve gerekçe günlüğe eklenir (§27 örneği: "Human review: REJECT … Recorded for:
educational decision-memory and later replay").

**Procedural memory (§24):** "Approved workflow order, tool permissions, validation rules and
analysis templates." Karşılığı sürümlü kod ve dosyalardır: planlar (`harness/plans.py`: durum
sırası, araç alt kümeleri, zorunluluk), tekrar politikası, doğrulayıcı kuralları ve yasak ifadeler,
istem ve biçim sürümleri. Her koşu bunların SHA-256'sını `procedural_version` olarak günlüğe
yazar. Episodic memory (§24 "Past analysis cases") = `logs/` deposu; v1'de modele geri
beslenmez (deney E, sonraya).

**Deneyler (§30):**

| Deney | PDF tanımı | Bu projede |
|---|---|---|
| A | "All data are passed as text; no deterministic tool requirement." | `no-tools` kurulumu (mevcut) |
| B | "MCP tools provide calculations." | 12 araç, serbest sıra, system_v2 (mevcut eval) |
| C | "Tool permissions and ordered states are enforced." | harness_fmt_v1: router + durum alt kümeleri + zorunlu sıra + tekrar politikası; RISK_GATE etiketleri istemde **yok**, doğrulayıcı **yok** |
| D | "Committed evidence and blocking rules are added." | C + RISK_GATE (izin verilen etiketler), taahhüt edilen kanıt, doğrulayıcı ve düzeltme turu, sert ihlalde red |
| E | "Replayable memory and human decisions are added." | sonraya (episodic memory + insan kararları) |

C ile D arasındaki tek fark kanıt/kapı katmanıdır; biçim aynı kalır (C'de GENERATE_EXPLANATION
mesajında etiket satırları yerine tam etiket listesi verilir).

**Evidence completeness (§30):** soru türü başına zorunlu kanıt alanları (golden_v2 zincirlerinden;
ör. sector_catch_up: laggard.lag_pp, karar ufku hit_rate_pct / base_hit_rate_pct / p_holm,
false_positive_rate_pct, money_market farkı, walk_forward.summary.folds_above_base).
Tamlık = cevabın taahhüt edilen kanıtında eşleşen zorunlu alan sayısı / zorunlu alan sayısı.
Eşleşme `build_evidence_bundle` committed kaynak yoluyla yapılır (sayı tesadüfen başka alanla
eşleşirse sayılmaz). Tanım `eval/golden/golden_v3.json` `required_evidence` alanında.

## 8. Önceliklendirme

**(a) FT verisi için olmazsa olmaz** (biçimi ve davranışı belirleyen):
1. `harness_fmt_v1` mesaj şablonları ve `harness_system_v1` (format.py).
2. Router ve planlar (durumlar, alt kümeler, zorunluluk).
3. Tekrar politikası mesajları.
4. RISK_GATE → GENERATE_EXPLANATION mesajı ve cevap şablonu.
5. Doğrulayıcı `[DÜZELT]` mesajı (FT'de düzeltme örnekleri de olacak).
6. Betikli (öğretmen) koşucu: altın zincirlerden ideal konuşma üretir (Faz 5 veri üreticisinin
   çekirdeği).

**(b) Değerlendirme ve rapor için gerekli:**
7. Tam doğrulayıcı (yasak ifade, atıf tutarlılığı, look-ahead).
8. Ollama ile gerçek koşucu (C/D kurulumları) ve eval entegrasyonu; evidence completeness.
9. Karar günlüğü, replay, build_evidence_bundle(analysis_id).
10. MCP sunucusu ve uygunluk testi.

**(c) Sonraya kalabilir:** HUMAN_REVIEW CLI, episodic memory ve deney E, SQLite indeksi,
haber/konuşma.

**Önerilen commit sırası ve kabul ölçütleri:**

| # | Commit | Kabul ölçütü |
|---|---|---|
| 1 | `docs: Faz 4 harness tasarımı` (bu belge) | onay |
| 2 | `feat(harness): plans ve router` | sample_v0/v2 + tür başına 10 yeniden yazım doğru türe; her durum şeması ≤ 2.500 |
| 3 | `feat(harness): harness_fmt_v1 mesaj şablonları` | S1 betikli konuşma altın dosyayla bayt bayt aynı; token sınırları testi |
| 4 | `feat(harness): tekrar politikası ve araç izinleri` | sahte modelle: tek düzeltilmiş tekrar, aynı argüman çalıştırılmaz, izin dışı araç reddi |
| 5 | `feat(harness): RISK_GATE ve doğrulayıcı` | golden_v2 iyi cevaplar geçer; uydurma sayı, yasak etiket, "kesin", 2027 tarihi yakalanır |
| 6 | `feat(harness): durum makinesi koşucusu (betikli model)` | S1–S5 uçtan uca; zorunlu durumlar her koşuda günlükte |
| 7 | `feat(harness): karar günlüğü ve replay` | replay_ok; günlük özeti ikinci koşuda aynı |
| 8 | `feat(harness): Ollama koşucusu ve eval C/D` | base_v3 (C, D) raporu; Faz 7 karşılaştırma kurulumu |
| 9 | `feat(harness): MCP sunucusu` | MCP ve süreç içi çağrı `to_json` aynı; model_visible=False araçlar Ollama listesinde yok |
| 10 | `feat(harness): HUMAN_REVIEW CLI` | karar günlüğe eklenir, replay'i bozmaz |

## 9. Riskler ve Faz 5 vurguları

**4B modelin zorlanacağı noktalar (base_v0–v2 bulguları):**
- **Tek seçim parametresi:** S1'de group ve tickers birlikte (base_v0/v1 INVALID_PARAMS); durum
  şeması küçülse de alışkanlık sürer. Tekrar politikası ve FT örnekleri gerekli.
- **Enum adları:** S3'te `rsi_trough`, `ichimoku_below_cloud` uydurma (base_v0); compact şema
  enum'ları gösteriyor ama FT'de birebir kullanım öğretilmeli.
- **Aynı argümanla tekrar** (base_v1): harness çalıştırmaz; model tekrar hakkını boşa harcar.
- **Yasak aday etiketi:** S1 ve S4#2'de POTENTIAL_CATCH_UP_CANDIDATE (base_v2). D kurulumunda
  izin verilen etiket listesi ve doğrulayıcı engeller; C'de model kendisi seçer.
- **Gereksiz/eksik araç:** S4'te get_fundamental_metrics çağrılmadı, S5'te 19 metrik istendi
  (base_v2). Zorunlu durumlar eksikliği kapatır; durum başına en fazla 3 çağrı ve MAX_METRICS
  ipucu fazlalığı sınırlar.
- **Biçim:** dört bölüm ve `[E<n> <araç>]` atfı yeni; 4B model uzun bağlamda (~4.300 token) atfı
  karıştırabilir (yanlış E-kimliği). Atıf tutarlılığı yumuşak ihlaldir.
- **Sayı yazımı:** ondalık virgül, yüzde/puan karışıklığı, yuvarlama (60,0 → %60); 2.9b ayrıştırıcısı
  tolere ediyor ama yeni hesap (fark alma, ortalama) desteksiz çıkar.
- **"TAMAM" ile durum kapatma:** model ikinci çağrı gerekmediğinde serbest metin yazmayı
  öğrenmeli; yanlış yazarsa hatırlatma turu kaybı.

**Faz 5 FT verisinde öğretilecek davranışlar:**
1. Her `[DURUM]`'da yalnız listelenen araçtan tek, şemaya uygun çağrı (tarihler, tek seçim
   parametresi, enum adları, varsayılan eşikleri vermeme).
2. INVALID_PARAMS sonrası ipucundaki düzeltmeyle tek tekrar; REPEATED_ARGUMENTS ve
   TOOL_NOT_ALLOWED mesajlarına doğru tepki.
3. Durum kapanışı ("TAMAM") ve çok çağrılı durumlarda (S3 iki koşul seti) doğru sayıda çağrı.
4. GENERATE_EXPLANATION şablonu: E-kimlikli kanıt satırları, yalnız zarftaki sayılar, zorunlu
   uyarılar, gate.
5. Etiketi yalnız izin verilen listeden seçme; tavsiye isteğinde REJECT_SIGNAL ve ret cümlesi.
6. `[DÜZELT]` sonrası yalnız belirtilen sorunları düzeltme.
7. Yeni sayı hesaplamama ve kesinlik/tavsiye ifadesi kullanmama.

Veri üretimi: betikli koşucu (§8.6) altın zincirler ve kurallı varyasyonlarla (farklı hisse, grup,
tarih) ideal konuşmalar üretir; hatalı-çağrı-ve-düzeltme ve `[DÜZELT]` örnekleri bilinçli olarak
eklenir. Temel ve ince ayarlı model Faz 7'de aynı biçimle (`harness_fmt_v1`) ve C/D kurulumlarında
karşılaştırılır.
