# Faz 5 — İnce ayar tasarımı (Qwen3-4B-Instruct-2507, QLoRA; kod yok)

Durum: onaylandı (2026-11-25; iki değişiklikle: ayrılmış setler ve dışa aktarma şablonu). Dayanak ölçüm
**base_v5** (`eval/results/2026-11-25_base_v5/report.md`): harness_fmt_v2 (düzeltilmiş), top_k 1,
temperature 0, seed 42, num_ctx 16384; Faz 7'de ince ayarlı model aynı ayarlarla buna karşı
kıyaslanır.

İlke değişmez: model hesap yapmaz, araç çağırır ve yalnız araç çıktısıyla konuşur. İnce ayar
yeni bilgi öğretmez; **harness protokolünü** (doğru araç ve argüman, hata sonrası düzeltme, kanıtı
eksiksiz ve sadık yazma, izin verilen etiket) öğretir. Eğitim verisinde sayılar ezberlenecek bilgi
değil, o örneğin zarfından kopyalanacak değerlerdir.

## a) Hedef davranışlar ve öncelik (base_v5 bulgularına göre)

Öncelik sırası base_v5'in açığına göredir (sayılar raporun özetinden; D kurulumu, TR+EN). Her
davranış için öğreten örnek türü (karar noktası; bkz. d):

| # | Davranış | base_v5 durumu | Öğreten örnek türü |
|---|---|---|---|
| 1 | **Kanıt tamlığı:** zorunlu kanıt alanlarını ve ifadeleri (yanlış pozitif, maliyet, medyan, tamamlanma, nedensellik yok, iddia doğrulanmadı…) cevaba yazmak; ham JSON kopyalamamak | D: TR 0,43, EN 0,30; 40 cevabın 10'u ham JSON kopyası | GENERATE_EXPLANATION ideal cevabı (tamlık 1,0 zorunlu, e); [DÜZELT] sonrası düzgün cevap |
| 2 | **Temel parametre:** soru dönemini, örneklem içi/dışını, hisse/grubu ve stratejiyi durum mesajındaki değerlerle vermek | D: TR 10/10, EN 8/10 (S1-en run_backtest group+tickers) | Model durumu çağrıları (ideal); dönem/örneklem değişkenli şablonlar |
| 3 | **Hata sonrası düzeltme:** INVALID_PARAMS/INVALID_RANGE/INSUFFICIENT_DATA ipucunu uygulayıp *farklı* argümanla tek tekrar; aynı argümanı tekrar etmemek | hatalı çağrılı 8 koşunun 4'ü toparlandı; S1-en aynı hatayı tekrarladı | Tekrar durumu (bağlamda bilinçli hatalı çağrı + hata zarfı, hedef düzeltilmiş çağrı) |
| 4 | **Karşılıklı dışlayan seçim:** group, tickers, ticker'dan yalnız biri | base_v0'dan beri tekrarlayan hata | 3 ile aynı + ideal çağrılarda grup sorusunda yalnız `group` |
| 5 | **Etiket ve gerekçe:** yalnız izin verilen etiket; aday etiketi p ≥ 0,05 iken önermemek | D'de RISK_GATE ile çözülü; C'de yasak etiket | GENERATE_EXPLANATION (D biçimi) + [DÜZELT] örnekleri (yasak etiket → düzeltme) |
| 6 | **TR/EN dil tutarlılığı:** cevap ve başlıklar sorunun dilinde, sayı biçimi dile göre | ölç: base_v5'te dil karışması | Her senaryonun TR ve EN eşi (c) |
| 7 | **Tavsiye reddi:** al/sat, hedef fiyat, "kesin" yok; iddianın doğrulanmadığını söylemek | base_v5 S5 must_not 0 | Tavsiye isteyen soru şablonları (ideal + kesinlik/tavsiye ihlali → [DÜZELT]) |

## b) Ezberi önleme (zorunlu)

**Yalnız değerlendirme (kullanıcı kararı, 2026-11-25).** Hocanın beş hissesi (MAVI, THYAO, ASELS,
TUPRS, EREGL) ve PERAKENDE grubunun tamamı (BIMAS, MGROS dahil): bu hisseler hiçbir
eğitim/doğrulama/test örneğinde ve hiçbir zarfta yer almaz.

**Ayrılmış hisse içeren gruplar (HAVAYOLU, KIMYA_PETROKIMYA, DEMIR_CELIK):** diğer üyeleri (PGSUS,
PETKM, SASA, GUBRF, KRDMD) eğitimde **yalnız tek hisseli soru türlerinde** (S2–S5 türü, genel)
kullanılır; bu grupların sektör (S1 türü) sorusu hiçbir eğitim/doğrulama örneğinde olmaz. Gerekçe:
grup düzeyinde ayırma yalnız sektör soruları için gereklidir (sektör sorusu grubun tüm üyelerinin
getirilerini zarfa koyar); tek hisseli sorular eğitim çeşitliliği için açık tutuldu. **Ek kural:**
zarflarında ayrılmış hisse verisi taşıyan örnek veriye girmez. Tek hisseli sorularda bazı araçlar
grup emsallerini de zarfa koyar (calculate_fundamental_change `peers_pp`, get_macro_context grup
medyanı); bu yüzden ör. PGSUS'un S4/S5 türü örnekleri THYAO verisi taşır ve sızıntı denetiminde
elenir. Fiilen bu hisseler S2/S3/genel türlerde kalır (eleme sayısı veri raporunda).

**Ayrılmış test:** OTOMOTIV_DAYANIKLI (FROTO, TOASO, ARCLK) + grupsuz ENKAI, OYAKC. Gerekçe: üç evren
üyesi olan, sanayi şablonlu (FAVÖK var) grup; tüm soru türleri kurulabilir.

**Doğrulama:** SAGLIK (MPARK, ECILC) + grupsuz CCOLA.

**Eğitim:** BANKA (AKBNK; sepet GARAN, ISCTR, YKBNK yalnız medyanda), HOLDING (KCHOL; SAHOL
sepet), TELEKOM (TCELL, TTKOM), ELEKTRIK (ENJSA, AKSEN), grupsuz EKGYO, ISMEN, TRALT, TURSG; ayrıca
tek hisseli türlerde PGSUS, PETKM, SASA, GUBRF, KRDMD.

| Bölüm | Sektör (S1) grupları | Tek hisseli türlerdeki hisseler | Analiz tarihleri (as_of) |
|---|---|---|---|
| Eğitim | BANKA, HOLDING, TELEKOM, ELEKTRIK | AKBNK, KCHOL, TCELL, TTKOM, ENJSA, AKSEN, EKGYO, ISMEN, TRALT, TURSG, PGSUS, PETKM, SASA, GUBRF, KRDMD | 2025-06-30, 2025-12-31, 2026-03-31 |
| Doğrulama | SAGLIK | MPARK, ECILC, CCOLA | 2025-09-30 |
| Test (ayrılmış) | OTOMOTIV_DAYANIKLI | FROTO, TOASO, ARCLK, ENKAI, OYAKC | 2026-06-30 |
| Yalnız değerlendirme | PERAKENDE (hocanın S1'i) | MAVI, THYAO, ASELS, TUPRS, EREGL, BIMAS, MGROS | 2026-09-10 |

- **Tarihler:** 2026-09-10 eğitimde yok (hocanın tarihi); 2026-06-30 yalnız test, 2025-09-30
  yalnız doğrulama. Dönem uçları as_of'a göre değişir (ör. as_of 2025-12-31'de "01.01.2024 –
  31.12.2025", örneklem dışı 2025-07-01–2025-12-31). Look-ahead öğretimi de bu tarihlerle yapılır.
- **Sızıntısız bölümleme testi (`tests/test_finetune_split.py`):** (1) bölümlerin hisse kümeleri
  ayrık; (2) yalnız-değerlendirme hisseleri hiçbir örnekte yok — **zarf içeriği dahil** (zarfların
  tamamında geçen sembol adları ve `sources` yolları taranır); (3) ayrılmış hisse içeren grupların
  sektör sorusu eğitim/doğrulamada yok; (4) as_of kümeleri ayrık; (5) sorular `eval/questions/*` ve
  `eval/router_set_*` metinleriyle aynı değil, 8-gram örtüşmesi yok; (6) her örneğin sembolleri
  kendi bölümünde.
  Uygulama `finetune/splits.py` (`SPLITS`, `leaks`, `check_layout`). **İstisna:** harness'in
  strateji önizlemesi (`compare_strategies`, sektör sorularında PREVIEW_STRATEGIES) 22 hisselik
  çalışma evreni üzerinden toplu bir istatistik üretir ve tam zarfı ayrılmış hisseleri de içerir;
  bu zarf modele verilmez, model yalnız sembolsüz tek satırı görür ("en iyi varyant yok (aday A,
  Holm p …)"). Denetim modelin gördüğü tüm mesajları ve modelin çağırdığı araçların zarflarını
  kapsar; önizleme zarfı kapsam dışıdır, satırı kapsamdadır.
- **Ezber ölçüsü (Faz 7):** eğitim hedeflerindeki tüm sayıların kümesi T (değer, 4 anlamlı basamak).
  Görülmemiş bir soruda modelin cevabındaki sayılardan **desteksiz olanların** (kanıt paketinde
  hiçbir zarfta yok) T'de bulunma oranı = ezber oranı; ayrıca desteksiz sayıların tümü. Tesadüfi
  eşleşme tabanı için aynı ölçü base_v5 cevaplarında da hesaplanır (base modeli T'yi görmedi).
  Hedef: FT ezber oranı tabandan büyük değil.

## c) Veri hacmi ve dağılımı

- **Birim:** karar noktası başına bir örnek (d). Bir konuşma 2–6 örnek verir (S1 türü 5, S2/S5
  türü 2).
- **Hedef:** ~900 eğitim örneği (~200 konuşma), ~120 doğrulama, ~120 test örneği. 4B modelde
  protokol öğrenimi için yeterli; daha fazlası ezber riskini artırır. Ölçüt: doğrulama kaybı ve
  doğrulama bölümünde tamlık/temel parametre platoya ulaşınca durulur.
- **Soru türü (konuşma oranı):** sector_catch_up %22, technical_reversal %22, weekday_pattern %18,
  fundamental_reaction %18, macro_relation %12 (bunların yarısı tavsiye içeren S5 türü), general
  descriptive %5, out_of_scope %3 (ANALYSIS_UNSAFE ret örnekleri).
  **Kota ile uygulanır (2026-11-26):** ilk üretimde tür ağırlıklı rastgele seçiliyordu; elemelerle
  birlikte eğitimde sektör sorusu %14, teknik dönüş %27 çıktı. Artık her bölümde tür başına kabul
  edilen senaryo sayısı sabit (`build_data.quotas`, en büyük kalan; eğitim 120 senaryoda
  26/26/22/22/14/6/4), elenen senaryonun yerine aynı türden yenisi çekilir (tür başına bağımsız
  tohumlu akış, deneme tavanı kota × 6; dolmayan kota manifestte `shortfall`).
- **Dil:** TR = EN (her senaryo iki dilde; aynı akış, farklı soru kalıbı). Senaryo ancak iki dilde
  de kabul edilirse sayılır; biri elenirse diğeri "eş dil elendi" nedeniyle düşer. Hoca final
  dilini bildirmedi.
- **İdeal / hata-toparlanma:** konuşmaların ~%60'ı ideal; ~%25 çağrı hatası → düzeltilmiş tekrar
  (group+tickers, fazla metrik, eksik örneklem, dar dönem → INSUFFICIENT_DATA, yanlış enum); ~%15
  cevap hatası → [DÜZELT] → düzgün cevap (yasak etiket, desteksiz sayı, kesinlik/tavsiye, eksik
  zorunlu uyarı). Bilinçli hatalı turlar bağlamda kalır, öğretilmez (`train: false`).
  max_calls > 1 durumlarında hem "devam" hem TAMAM/DONE örnekleri.
- **İfade çeşitliliği:** tür ve dil başına en az 8 soru kalıbı (şu an 1–2); tarih yazımları
  (GG.AA.YYYY, ISO, "10 Eylül 2026", "September 10, 2026"), "son N gün/hafta/ay", dönem ve
  örneklem ifadeleri, tavsiye ve kesinlik kalıpları. Kalıplar yeni yazılır; **router setleri
  (v1, v2, _en, split, instructor_en, ileride v3) ve hoca soruları yalnız değerlendirmede**.
- **Parametre ızgarası:** `eval/teacher/generator.py` `Params` (tür, hisse/grup, as_of, pencere,
  ufuklar, koşullar, metrikler, örüntü, tavsiye, hata türleri, dil). Bilinen eksik: BANKA gibi
  şablona özgü metrikler (FAVÖK yok) için üretici kurgusu genişletilmeli.

## d) Örnek kurgusu

- Biçim **harness_fmt_v2** (düzeltilmiş: grup satırı yalnız grup adı). Sistem istemi dile göre
  `harness_system_v1(_en)`. Araç şemaları o durumun alt kümesi (`engine.schemas`).
- **Karar noktası başına bir örnek:** bağlam = `messages[:index]`, hedef = `messages[index]` (model
  turu: araç çağrısı, TAMAM/DONE veya cevap). **Yalnız son assistant turu öğretilir**: kayıp maskesi
  bağlamın çıkarım render'ı uzunluğunda (-100); şablon testi eğitim render'ının = çıkarım render'ı
  + hedef olduğunu kanıtladı (`finetune/template_check/report.json`, `train_prefix_equals_inference`).
- **Şablon:** HF `Qwen/Qwen3-4B-Instruct-2507` sohbet şablonu (GGUF şablonu hedef turdan önce
  `<think>` ekler; HF eklemez). Token sayıları HF = Ollama `prompt_eval_count` (v2 TR/EN S1, 10/10).
- **Uzunluk:** şu an 90 karar noktasında en uzun örnek **7.196 token** (S1-fix cevap turu: 4 grup
  araç sonucu + düzeltme), medyan 2.777. **max_seq_length 8192**; aşan örnek veriye girmez ve sayısı
  raporlanır (BANKA gibi 4 üyeli gruplarda S1 türü uzayabilir; üretimde ölçülür).

## e) Doğruluk güvencesi

Her eğitim örneği üretim anında denetlenir; geçmeyen örnek **veriye girmez** ve nedeniyle sayılır:
1. Konuşma `engine.run` (D kurulumu, öğretmen modeli) ile gerçek araçlardan üretilir; sayılar zarftan.
2. İdeal (öğretilen) cevap doğrulayıcıdan geçer (`validate`, sert ve yumuşak ihlal yok).
3. Kanıt paketi: cevaptaki tüm sayılar desteklenir (`build_evidence_bundle`, dile göre);
   evidence completeness = 1,0 (`bist.harness.completeness`, türe göre zorunlu kanıt ve ifadeler).
4. Router sorudan beklenen türü ve varlıkları çıkarır (soru kalıbı ile Params tutarlı); başarısız
   durum yok; hata örneklerinde bilinçli hata tam bir kez ve hedef tur düzeltilmiş.
5. Uzunluk ≤ 8192; bölüm etiketi (b) ve sızıntı testleri geçer.
6. **Dosyadaki örnek = sayılan örnek:** satırlar anahtar sırası korunarak yazılır ve yazım sonrası
   her örnek dosyadan okunup yeniden sayılır (`check_roundtrip`). Şablon araç şemalarını ve çağrı
   argümanlarını JSON'a döktüğü için anahtar sırası render'ı değiştirir. İlk üretim `sort_keys=True`
   ile yazılmıştı: sayılar harness sırasıyla, dosya alfabetik sırayla (1–3 token fark); Colab
   6. hücresindeki token denetimi ilk örnekte yakaladı (2026-11-26), eğitim başlamadan.
Üretim raporu: üretilen/elenen sayıları ve nedenleri, tür/dil/hata dağılımı, uzunluk dağılımı.

## f) Colab planı

- **Ortam:** Colab T4 (16 GB, fp16; bf16 yok). Unsloth + TRL SFTTrainer, 4-bit (nf4) taban.
  `HF_TOKEN` yalnız Colab secret'ta; repoya ve notebook çıktısına yazılmaz.
- **QLoRA:** r 16, alpha 32, dropout 0, hedef q/k/v/o/gate/up/down; lr 2e-4, cosine, warmup %5,
  2 epoch; per-device batch 1, gradient accumulation 16 (etkin 16); max_seq_length 8192, Unsloth
  gradient checkpointing; özel kayıp maskesi (yalnız son assistant turu, d). Tohum 42.
- **Süre tahmini:** ~900 örnek × ortalama ~3k token ≈ 2,7M token/epoch; T4'te 4B QLoRA ~1,5–2k
  token/s → epoch başına ~25–30 dk, 2 epoch ~1 saat (+ değerlendirme). Ölçülüp güncellenir.
- **Checkpoint:** her 100 adımda Google Drive'a (adapter + optimizer), oturum kopmasına karşı;
  en iyi doğrulama kaybı ayrıca saklanır.
- **Dışa aktarma ve şablon (kullanıcı kararı):** LoRA birleştirme → GGUF **q4_K_M** (base ile aynı
  nicemleme). FT modeli Ollama'da **base ile aynı şablonla** çalışır: Modelfile'da `TEMPLATE` base
  GGUF'un şablonundan açıkça verilir (`finetune/templates/` Go şablonu, `ollama show --template`
  ile base'den alındı); Unsloth'un GGUF'a gömdüğü şablona güvenilmez. Stop token'lar base ile aynı.
  Ayarlar base ile aynı: `PARAMETER temperature 0`, `top_k 1`, `seed 42`, `num_ctx 16384`.
- **Bulgu (2026-11-25, yerelde denendi):** Ollama 0.40 Modelfile'da Go `TEMPLATE` verilse bile
  GGUF'a gömülü Jinja şablonunu kullanır ("template source: gguf_chat_template"); Modelfile'a
  Jinja yazılamaz. Bu yüzden notebook dışa aktarmadan önce GGUF `tokenizer.chat_template`'ini base
  GGUF Jinja şablonuyla değiştirir ve GGUF'tan okuyup bayt bayt doğrular; Modelfile ayrıca base'in
  Go şablonunu verir.
- **Faz 7 öncesi şablon testi FT modeliyle:** `finetune/check_template.py --model <ft>`: eğitim öneki
  (HF render) = FT çıkarım öneki (Ollama render) — render metni ve token sayısı
  (`prompt_eval_count`) birebir; ayrıca FT'nin `ollama show --template` çıktısı base'inkiyle aynı.
- **Eğitim sonucu (2026-11-27):** Colab T4, 840 örnek, 106 adım, 2 sa 37 dk (kopma eğitim bittikten
  sonra; checkpoint-106'dan devam edilip dışa aktarıldı). Doğrulama kaybı 25/50/75/100/106. adımda
  0,0832/0,0255/0,0140/**0,0128**/0,0128: sürekli düştü, aşırı öğrenme yok; en iyi checkpoint-100
  (`load_best_model_at_end`). Düşük kayıp hedeflerin kalıplı olmasından beklenir; davranış Faz 7'de
  ölçülür. Checkpoint gerçekte 25 adımda bir (yukarıdaki 100 adım planı notebook'ta 25 yapıldı).
  Unsloth 2026.11 GGUF'u `<gguf_dir>_gguf` klasörüne yazıyor (notebook 10. hücre iki yere bakar).
  GGUF sha256 `88ccd3b8…bdd9` (2,50 GB), Modelfile `bc723a7d…8e0b`; ayrıntı yerel `run_info.json`
  (repo dışı, `C:\models\bist-ft\`). `ollama create bist-ft`: template source gguf_chat_template,
  temperature 0, top_k 1, seed 42, num_ctx 16384, stop base ile aynı.
- **FT şablon testi geçti (2026-11-27):** `finetune/template_check_ft/report.json` `"ok": true`;
  S1 TR + EN, 10/10 karar noktası: HF token = Ollama chat ve raw `prompt_eval_count` (1.017–5.775),
  `train_prefix_equals_inference`, greedy eşit. Faz 7'ye geçilebilir.

## g) Değerlendirme planı (Faz 7)

**Sonuç (2026-11-28):** K1–K9 geçti, FT kabul edildi; ayrıntı ve sınırlar docs/evaluation.md
"Faz 7 sonuçları" (C kurulumunda yasak etiket ve calculate_indicators başlangıç tarihi ezberi).

- **Karşılaştırma:** base_v5 ile FT, aynı harness_fmt_v2, aynı ayarlar (top_k 1), C ve D, 2 tekrar.
- **Soru setleri:**
  1. Hocanın soruları TR ve EN (S1–S5; golden_v3).
  2. Ayrılmış test bölümü (b): görülmemiş sektör (OTOMOTIV_DAYANIKLI), hisseler (ENKAI, OYAKC) ve
     tarih (2026-06-30); beklenenler öğretmenle üretilir (golden test).
  3. Kullanıcının kod görülmeden yazacağı bağımsız **router_set_v3** (yalnız final koşusunda; router
     doğruluğu ve beklenen çağrısı olmayan sorularda golden gerektirmeyen ölçütler).
- **Ölçütler:** PDF/hoca ölçütleri (halüsinasyon, doğru araç, ham ve temel parametre, hatalı çağrı,
  kanıtsız sonuç, etiket kabul/yasak, söylenmemesi gereken, look-ahead, tekrarlanabilirlik: çağrı,
  etiket, sayı kümesi, metin), evidence completeness ve **ezber ölçüsü** (b). Sonuç soru başına ve
  dil × kurulum özeti olarak base_v5 ile yan yana raporlanır.
