# Kod dürüstlüğü denetimi (2026-11-30)

Amaç: çalışma zamanı kodunun (`src/bist/`) hocanın örnek sorularına özel olmadığını, soru metni,
soru kimliği, altın cevap ya da sabit cevap tablosu içermediğini ve değerlendirme/öğretmen
verisini (`eval/`, `finetune/`) çalışma anında okumadığını göstermek. Kalıcı testler:
`tests/test_integrity.py`, `tests/test_architecture.py`.

## 1. Tarama

| Ne arandı | Nasıl | Sonuç |
|---|---|---|
| Hocanın soru metinleri (S1–S5 TR ve EN, `eval/questions/sample_v2*.jsonl`; ilk set `sample_v0.jsonl`) | `src/` altındaki her `.py` ve istem `.txt` dosyasında 5 sözcüklük ortak dizi | Yalnız yorum/docstring: `harness/cli.py` modül docstring'indeki kullanım örneği ("THYAO'da cuma etkisi var mı?"; S2 değil, örnek komut) ve `harness/params.py` docstring'indeki ufuk yazımı örneği ("1, 5 and 20-day"). Kod dizgelerinde yok |
| Soru kimlikleri (`S1`–`S5`) | Kod dizgeleri | Yok |
| Altın dosyaları ve değerlendirme yolları (`golden_v*`, `golden_test*`, `eval/`, `finetune/`, `teacher_v*`, `sample_v*`) | Kod dizgeleri (docstring hariç) | Yok. Yorumlarda başvuru olarak geçer (ör. `tools/core/labels.py` "kurallar golden_v2'deki etiket kurallarının genelleştirilmesi") |
| Hisse kodu özel dalı (MAVI, THYAO, EREGL, TUPRS, ASELS …) `harness/` ve `tools/` içinde | `grep` | Yalnız yorum ve docstring örnekleri. Hisse evreni ve grupları `config.py`'de veri olarak (30 hisse, 10 grup); kurallar hisseye göre dallanmaz |
| Sabit cevap tablosu | `templates.py`, `validator.py`, `risk_gate.py` okuması | Şablonlar sabit **metin kalıbı** (cevap biçimi, desteklenmeyen istek notu, başarısızlık/red şablonu); sayılar ve etiketler her koşuda zarflardan ve RISK_GATE'ten doldurulur. Soruya göre seçilen hazır cevap yok |

"golden cross" teknik analiz terimidir (router'ın desteklenmeyen istek kalıbı ve şablon metni);
altın dosyasıyla ilgisi yoktur, taramada ayrı tutulur.

## 2. Kuralların genelliği

- **Router** (`harness/router.py`): soru türü, dil, hisse/grup/endeks, dönem, pencere, tavsiye
  isteği ve desteklenmeyen istekler sözcük ailesi kalıplarıyla (TR/EN, `ı→i` katlama) çıkarılır;
  hisse ve grup adları `config` evreninden. Soru kimliği ya da tam soru eşleşmesi yok.
- **Parametre çıkarımı** (`harness/params.py`) ve **tekrar politikası / ENTITY_MISMATCH**
  (`policy.py`): araç alanı başına genel kalıplar (örüntü, olay, koşul, ufuk, kur, strateji).
- **Açıklama (şeffaflık):** router ve çıkarım kuralları, kullanıcının eğitimden sonra yazdığı
  değerlendirme setlerinde (router_set_v1/v2/v3, param_set_v1/v2) görülen hatalardan sonra **genel
  kural** olarak genişletildi (ör. 66cbe17, 143393f, ce885eb); her düzeltmede eski setlerin
  sonucu değişmedi denetlendi ve ilk ("ham") sonuç raporda final olarak kaldı (docs/evaluation.md:
  router_set_v3 ham KALDI). Soruya özel kural eklenmesi proje kuralıyla yasaktır.
- **Doğrulayıcı ve RISK_GATE** (`validator.py`, `risk_gate.py`, `tools/core/labels.py`): sayılar
  kanıt paketinden (zarflar), etiket kümesi araç sonuçlarından (p, isabet, taban oran) hesaplanır.

## 3. Değerlendirme ve öğretmen verisi çalışma anında okunmaz

- `eval/` (soru setleri, altın dosyaları, öğretmen senaryoları) ve `finetune/` (eğitim verisi) bir
  analiz sırasında **açılmaz**: `tests/test_integrity.py::test_runtime_analysis_reads_no_eval_or_training_data`
  bir analizi (router → araç → RISK_GATE → doğrulayıcı → teslim) Python denetim kancasıyla
  (`sys.addaudithook`, "open" olayları) koşar; `eval/`, `finetune/` ya da `tests/` altında açılan
  dosya yoktur (yalnız `data/` ve kod).
- `src/bist/harness/teacher.py` (`ScriptedModel`) eğitim verisi ve altın konuşmalar için betikli
  modeldir; senaryoyu argüman olarak alır, dosya okumaz. `engine`, `cli`, `bist.ui` onu import etmez.
- Katman kuralları `tests/test_architecture.py`: çevrimdışı katmanlar ağ kodu import etmez;
  çekirdek arayüz paketlerini import etmez; `research/` yalnız `bist.tools`'u kullanır.

## 4. Sonuç

Çalışma zamanı kodunda hocanın sorularına özel eşleşme, soru metni, kimliği, altın cevap ya da
sabit cevap tablosu yoktur; değerlendirme ve eğitim verisi analiz sırasında okunmaz. Bu iki
özellik testlerle her commit'te yeniden doğrulanır.
