# bist-ft2: veri çeşitlendirme ve yeniden eğitim tasarımı (taslak, onay bekliyor)

Durum: **tasarım; kod yok**. Gerekçe: CLI denemesinde (20261128-643e110d) ve router_set_v3'te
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

Soru kalıpları: her alt tür için TR ve EN'de en az 8 router'dan geçen kalıp (mevcut kural), yeni
kalıplar **param_set_v1, param_set_v2, router setleri ve hocanın soruları ile 8-gram örtüşmesiz** (sızıntı testi
`tests/test_finetune_templates.py`, `tests/test_finetune_data.py` param_set denetimi).

## 2. Kotalar ve veri boyutu

- Senaryo: eğitim 120 → **180**, doğrulama/test 18 → **27** (her senaryo TR + EN). Tahmini örnek:
  eğitim ~1.250, doğrulama/test ~190.
- Tür kotası (eğitim senaryosu): S1 34, S3 40, S2 36, S4 32, S5 22, GEN 9, OUT 7.
- **Alt tür kotası** (tür içinde, en büyük kalan): S2 weekday_effect 30 %, week_sequence 30 %
  (DDDUU ≤ %10 tüm S2), streak 20 %, large_move 20 %; S3 olay türü en çok %30 bb_lower_touch,
  koşul ikilileri en çok %15'er; S1 strateji %20 reversal_event/variant; S4 dört ölçü eşit; S5
  eurtry %35, faiz ilişkisi (desteklenmeyen) %15.
- Hata/toparlanma varyantlarına yeni hata türü: **ENTITY_MISMATCH** (bilinçli yanlış parametre →
  harness düzeltmesi → düzeltilmiş çağrı) %10; W10'daki "aynı argümanı tekrar" davranışını hedefler.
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
| E1 | param_set_v2, tüm alanlar ilk çağrı | (v2'de ölçülür) | ≥ %80 |
| E1b | param_set_v2, örüntü alanı ilk çağrı | (v2'de ölçülür) | ≥ %75 |
| E2 | param_set_v2, tüm alanlar ilk çağrı, bist-ft'ye göre fark | — | ≥ +25 puan |
| E3 | param_set_v1 ve router_set_v3 S2–S5, tüm alanlar ilk çağrı (ayrı ayrı) | %56 / %64 | ≥ %80 |
| E4 | param_set_v2, tüm alanlar çalışan çağrı | (v2'de ölçülür) | ≥ %90 |
| E4b | ENTITY_MISMATCH sonrası aynı argümanı tekrar (REPEATED_ARGUMENTS) sayısı, tüm param setleri | param_set_v1 + v3: 9 koşu (base 3) | ≤ 3 (base düzeyi) |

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
1b. bist-ft param_set_v2 taban çizgisi (`eval/run_open_eval.py --set eval/param_set_v2.jsonl`).
2. Şema örnekleri (a) + test; fmt_v3 + test; öğretmen alt türleri ve cevap şablonları (+ altın
   konuşmalar fmt_v3 ile yeniden).
3. Veri üretimi, veri raporu, sızıntı testleri; şablon testi (HF = Ollama).
4. Colab (ya da Kaggle) eğitimi, GGUF, `ollama create bist-ft2`, FT şablon testi.
5. Değerlendirme: Faz 7 koşuları + param setleri; kabul ölçütleri; rapor.
