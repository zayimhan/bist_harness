# Faz 5 — İnce ayar tasarımı (Qwen3-4B-Instruct-2507, QLoRA; kod yok)

Durum: tasarım (2026-11-25). Bu belge onaylanmadan veri üretim kodu yazılmaz. Dayanak ölçüm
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

**Değerlendirmeye ayrılanlar (eğitimde hiç yok).** Hocanın beş sorusunun hisse/sektörleri ve
bunların gruplarının tümü: PERAKENDE (BIMAS, MGROS, MAVI), HAVAYOLU (THYAO, PGSUS),
KIMYA_PETROKIMYA (TUPRS, PETKM, SASA, GUBRF), DEMIR_CELIK (EREGL, KRDMD) ve ASELS (grupsuz). Grup
düzeyinde ayırma gerekir: bir hissenin sektör sorusunda grubun diğer üyelerinin getirileri de zarfa
girer (ör. PGSUS'un grup sorusu THYAO sayılarını taşır). 12 hisse.

**Ayrılmış test sektörü (öneri): OTOMOTIV_DAYANIKLI** (FROTO, TOASO, ARCLK). Gerekçe: üç evren
üyesi olan, sanayi şablonlu (FAVÖK var) tek kalan grup; sektör sorusu, teknik, haftanın günü,
temel ve makro sorularının hepsi kurulabilir. Ayrıca iki grupsuz hisse teste: **ENKAI, OYAKC**.

**Doğrulama bölümü:** SAGLIK (MPARK, ECILC) + grupsuz **CCOLA**.

**Eğitim:** BANKA (AKBNK; sepet GARAN, ISCTR, YKBNK yalnız medyanda), HOLDING (KCHOL; SAHOL
sepet), TELEKOM (TCELL, TTKOM), ELEKTRIK (ENJSA, AKSEN) ve grupsuz EKGYO, ISMEN, TRALT, TURSG
(10 evren hissesi; banka/sigorta şablonları da var, metrik çeşitliliği sağlar).

| Bölüm | Gruplar | Grupsuz hisseler | Analiz tarihleri (as_of) |
|---|---|---|---|
| Eğitim | BANKA, HOLDING, TELEKOM, ELEKTRIK | EKGYO, ISMEN, TRALT, TURSG | 2025-06-30, 2025-12-31, 2026-03-31 |
| Doğrulama | SAGLIK | CCOLA | 2025-09-30 |
| Test (ayrılmış) | OTOMOTIV_DAYANIKLI | ENKAI, OYAKC | 2026-06-30 |
| Hoca (yalnız değerlendirme) | PERAKENDE, HAVAYOLU, KIMYA_PETROKIMYA, DEMIR_CELIK | ASELS | 2026-09-10 |

- **Tarihler:** 2026-09-10 eğitimde yok (hocanın tarihi); 2026-06-30 yalnız test, 2025-09-30
  yalnız doğrulama. Dönem uçları as_of'a göre değişir (ör. as_of 2025-12-31'de "01.01.2024 –
  31.12.2025", örneklem dışı 2025-07-01–2025-12-31). Look-ahead öğretimi de bu tarihlerle yapılır.
- **Sızıntısız bölümleme testi (Faz 5 kodu, `tests/test_finetune_split.py`):** (1) her bölümün
  hisse kümesi (sepet hisseleri dahil, zarflardaki `universe_tickers`/`peers` alanlarından)
  ayrık; (2) hoca hisseleri ve grupları eğitim/doğrulamada yok; (3) as_of kümeleri ayrık; (4) eğitim
  sorularının hiçbiri `eval/questions/*`, `eval/router_set_*` metinleriyle aynı değil ve 8-gram
  örtüşmesi yok (soru kalıpları ayrı yazılır); (5) her örneğin zarf `sources` manifest
  parmak izleri yalnız kendi bölümünün sembollerinden.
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
- **Dil:** TR ≈ EN (her senaryo iki dilde; aynı akış, farklı soru kalıbı). Hoca final dilini
  bildirmedi.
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
- **Dışa aktarma:** LoRA birleştirme → GGUF **q4_K_M** (base ile aynı nicemleme). Ollama
  Modelfile: base ile aynı şablon (`finetune/templates/` Go şablonu), aynı stop token'ları ve
  `PARAMETER temperature 0`, `top_k 1`, `seed 42`, `num_ctx 16384`. Yerelde şablon eşleşme testi
  FT modeliyle yeniden koşulur.

## g) Değerlendirme planı (Faz 7)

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
