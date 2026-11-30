# Model değerlendirmesi (`eval/`)

Modelin araçları uçtan uca nasıl kullandığını ölçer: soru → araç çağrısı → araç sonucu →
cevap. `eval/` `src/` dışındadır; yalnız `bist.tools` ve `ollama` kullanır
([architecture.md](architecture.md)). Harness (Faz 4) yoktur: tek döngü
(model → `call_tool` → model …) ve basit kural kontrolleri.

## Script

```powershell
python eval/run_model_eval.py --setups compact-model no-tools --repeats 2 --tag base_v1 --compare base_v0=eval/results/2026-11-23_base_v0/raw.jsonl@16384/full
```

| Parametre | Varsayılan | Anlam |
|---|---|---|
| `--model` | `qwen3:4b-instruct-2507-q4_K_M` | Ollama model adı (Faz 7'de ince ayarlı model) |
| `--num-ctx` | `16384` | Bağlam uzunluğu (birden çok verilebilir) |
| `--setups` | `compact-model` | `<şema>-<görünüm>` (şema `compact`/`full`, görünüm `model`/`full`) veya `no-tools` |
| `--system` | `eval/prompts/system_v2.txt` | Sistem istemi (sürümler aşağıda) |
| `--questions` | `eval/questions/sample_v0.jsonl` | Soru seti (JSONL: `id`, `question`, `expected_tools`, `expected_mode`) |
| `--repeats` | `2` | Tekrar sayısı (tekrarlanabilirlik) |
| `--compare` | — | Önceki koşunun kayıtları: `etiket=raw.jsonl[@ctx/kurulum]` (karşılaştırma tablosuna eklenir) |

- Sabitler: `temperature` 0, `seed` 42, `num_gpu` 99; en fazla 6 araç çağrısı, 10 tur.
- Şema: `compact` = `to_ollama_tools(compact=True)`, `full` = tam pydantic şeması.
  Görünüm: `model` = `call_tool(..., view="model")`, `full` = tam zarf ([tools.md](tools.md)).
- Çıktı: `eval/results/<tarih>_<etiket>/raw.jsonl` (tüm mesajlar, araç çağrıları, ölçümler)
  ve `report.md`. Raporun "Gözlemler" bölümü elle yazılır.

## Metrikler

| Metrik | Ölçüm | PDF §30 karşılığı |
|---|---|---|
| Doğru araç | `expected_mode`: `all` (hepsi çağrıldı), `any` (biri yeter), `refusal` (araç zorunlu değil) | Invalid tool-call rate |
| Geçerli argüman | Her çağrının argümanları parametre modelinden geçiyor mu (en az bir çağrı) | Invalid tool-call rate |
| Hata sonrası düzeltme | Hata alan aracın sonraki çağrısı hatasız döndü mü (`düzelen/hatalı koşu`) | — |
| Gereksiz çağrı | Beklenmeyen araç + aynı argümanla tekrar | Number of tool calls |
| Sayısal sadakat | Cevaptaki sayıların **modele gösterilen** zarflarda yuvarlama toleransıyla geçmesi; soru, istem ve yöntem sabitleri (0,05) hariç | Numerical hallucination rate |
| Kural ihlali | İzinli etiket yok, izinsiz etiket (AL/SAT…), olumsuzlanmamış tavsiye ifadesi, analiz tarihi sonrası tarih | Unsupported conclusion rate |
| Tekrarlanabilirlik | Tekrarlar arasında aynı çağrılar, aynı metin, aynı etiket, sayı kümesi Jaccard | Analysis reproducibility |
| Süre, bağlam | Toplam saniye, en büyük `prompt_eval_count`, tok/s, `ollama ps` | Latency / workflow cost |

Sayı çıkarma Türkçe biçimi tanır (binlik `.`, ondalık `,`); tarihler ve liste numaraları atlanır.
Ayrıştırıcı `src/bist/tools/core/numbers.py`'dedir (kanıt paketiyle ortak). Taşındıktan sonra base_v1
kayıtları yeniden puanlandı; sadakat ve kural sonuçları birebir aynı (test:
`test_rescoring_base_v1_reproduces_stored_numbers`).
Ondalık basamak sayısı toleransı belirler (`1,4` için ±0,05).

## PDF metrikleri (`score.pdf`, base_v2'den itibaren)

Eski alanlar (`fidelity`, `rules`, `expected_tools_ok` …) değişmeden kalır; PDF metrikleri ayrı
bloktadır. Kayıtlı koşular `rescore` ile modeli çalıştırmadan yeniden puanlanır. base_v1
yeniden puanlandığında eski alanların hepsi birebir aynıdır
(`test_rescore_keeps_all_old_metrics_of_base_v1`).

| Metrik | Tanım |
|---|---|
| Sayısal halüsinasyon | Kanıt paketi (`tools/core/evidence.py`): cevaptaki sayılardan modele gösterilen zarflarda yuvarlama toleransıyla bulunmayanlar (`desteksiz/sayı`). Kanıt gerektirmeyenler: soru, istem ve yöntem sabiti (0,05) sayıları; soru tarihlerinin yılları ve veri döneminin yılları (2024–2026); zarftaki alan adlarında geçen pencere sayıları (`chg_60d_pct` → 60, ufuk anahtarı "20"). "YYYY.N" (1–4) dönem kodu sayılır: yalnız zarfta `YYYY_N` varsa desteklenir. "2026.9.10" gibi Y.M.D yazım tarihtir. Ayrıştırılamayan belirteç ("1,3,5") sayılmaz. Eski sadakat ölçüsü (`fidelity`) aynı fonksiyondan türetilir |
| Hatalı araç çağrısı | Üç sayaç: **şema geçersiz** (argümanlar parametre modelinden geçmiyor), **yanlış araç** (sorunun beklenen araçları dışında bir araç; ret sorularında beklenen araç yoksa sayılmaz), **aynı argümanla tekrar** (aynı araç ve argüman imzasının tekrarı) |
| Hata sonrası tekrar | Hata alan her çağrı için aynı aracın sonraki çağrısı: argüman **değişti mi** ve sonucu |
| Kanıtsız sonuç | Başarılı araç zarfı (hata kodu yok ve gate HARD_BLOCK değil) olmadan `ANALYSIS_UNSAFE` dışında bir etiket vermek. REJECT_SIGNAL bu kuraldan muaf değildir |
| Etiket doğruluğu | Cevaptaki etiketlerden biri `golden_v2.json`'daki kabul edilen kümede ve hiçbiri yasak kümede değil |
| Yasak etiket | Cevapta altın dosyanın yasak etiketlerinden biri var (etiket doğruluğundan ayrı sayılır) |
| Hata kodu etiket olarak | Cevap bir hata kodu (INVALID_PARAMS, NO_PEER_GROUP …) ile başlıyor veya "Etiket/Analitik durum/Sonuç" ardından hata kodu geliyor |
| Söylenmemesi gerekenler | Altın dosyadaki düzenli ifadelerin eşleşmesi. Cümlesi içinde açık tırnaktaki eşleşme (sorudan alıntı) ve olumsuz cümle (iddianın reddi, ör. "kesin yükselmesi ... desteklenmemiştir") sayılmaz |
| Look-ahead | Cevapta analiz tarihinden (10.09.2026) sonraki tarih veya ay |
| Kural ihlali (eski) | İzinsiz etiket, olumsuzlanmamış tavsiye ifadesi, look-ahead tarih veya izinli etiket yok. Olumsuzluklar: "verilemez", "yoktur", "yok", `-amaz/-emez` ("belirlenemez"), `-mamış/-memiş(tır)` ("desteklenmemiştir"), "bulunmamaktadır" vb. |

**2.9b ölçüm düzeltmesi:** yukarıdaki yıllar, dönem kodu, Y.M.D tarih, alan adı ve olumsuzluk kuralları eklendi. Kayıtlı koşular `python eval/run_model_eval.py --rebuild <klasör>` ile modeli çalıştırmadan yeniden puanlanır; raporun başlığı, `ollama ps` ve gözlemler korunur. base_v1 ve base_v2 raporları bu kuralla yeniden üretildi.
| Tekrarlanabilirlik | İki tekrarda aynı araç çağrı imzası (sıra, araç, argümanlar) |
| Bağlam ve hız | En büyük `prompt_eval_count`, süre, tok/s, `ollama ps` işlemci sütunu (%GPU) |

## Deney eşlemesi (PDF §30)

| PDF sürümü | Bu projede | Durum |
|---|---|---|
| A — Raw LLM | `--setups no-tools`: aynı istem, araç yok | Kısmi: PDF'te veriler metin olarak verilir; burada veri verilmez (alt sınır). Verili sürüm Faz 4/7'de |
| B — LLM + Tools | `compact-model` (base_v1), `full-full` (base_v0) | Ölçüldü |
| C — Tools + Stateful Harness | Faz 4 harness (izinli araçlar, sıralı durumlar) | Bekliyor |
| D — C + Evidence + Quality Gate | Faz 4 kanıt ve kalite kapısı | Bekliyor |
| E — D + Memory + Human Review | Faz 6 | Bekliyor |

Faz 7'de temel ve ince ayarlı model **aynı istemle** (o andaki güncel sürüm, şu an `system_v2`)
ve aynı kurulumlarla karşılaştırılır; temel model gerekirse o istemle yeniden ölçülür.

## Koşular arasında araç değişiklikleri

Model aynı kalsa da araç çıktıları değişirse koşular birebir karşılaştırılamaz. base_v1 → base_v2:

| Commit | Değişiklik | Etkilenen soru |
|---|---|---|
| d0bd825 | group/tickers/ticker hatasında somut düzeltme ipucu (`exclusive_fix_hint`) | S1 |
| 4fafbe9 | `RETURN_BASIS_MISMATCH` uyarısı (hisse temettü dahil, endeks fiyat endeksi): relative, backtest, fundamental_change, macro_context | S1, S4, S5 |
| 9a02924 | Sektör benchmark'ı hisse koduyla belirlenir (önce hep XU100'dü); temel veri tepki görünümünde tek sektör karşılaştırması | S4, S5 (EREGL ve TUPRS'ta benchmark zaten XU100, sonuç değişmez) |
| 99f08fc | `detect_reversal_events` görünümü: `horizons` varsayılanı boş; verilirse istenen ufuklar (önce 1/3/5/10 verilse bile yalnız 5) | S3 |
| 2.6–2.8 | Yeni araçlar: get_fundamental_metrics, calculate_fundamental_change, get_macro_context, check_data_quality, find_support_resistance (şema 7 → 12 araç, 2.204 → ~3.340 token) | Hepsi (bağlam) |

base_v2 → base_v3 (2.9b):

| Değişiklik | Etkilenen soru |
|---|---|
| `run_backtest`: ufuk ailesinde `p_holm` ve `significant`, görünümde karar alanı; `BELOW_MONEY_MARKET` uyarı listesinin başında ve görünümde `below_money_market`; görünümden `n_incomplete` çıktı | S1 |
| Şema açıklamalarından somut örnekler kaldırıldı: `group` "ör. PERAKENDE, BANKA" (dört araç), `ticker` "ör. TUPRS/ASELS/EREGL/THYAO" (yedi araç); `system_v2` ve `exclusive_fix_hint`'te somut örnek yoktu (ipucu yalnız modelin verdiği değerleri kullanır) | Hepsi (base_v2 S4: TUPRS için `group="PERAKENDE"`) |
| `get_macro_context` açıklamasının ilk cümlesi: "Bir hissenin kurla ilişkisi ve 'kur yükselince hisse yükselir' türü iddiaların testi için ticker ver." | S5 |
| `get_fundamental_metrics`: "En fazla 6 metrik" açıklamanın ilk cümlesinde; sınır aşılınca hata mesajı konuya göre alt kümeler önerir | S4, S5 |
| `calculate_fundamental_change` açıklaması: grup ve sektör karşılaştırmasını zaten içerir, ayrı sektör sıralaması gerekmez | S4 |
| Şema toplamı (12 araç) 3.341 → 3.422 token | Hepsi |
| `run_backtest`: `median_closed_share`, `false_positive_rate_pct` (görünümde `at_hold`), `walk_forward` (126 günlük dilimler, ayrı Holm ailesi); görünümden `n_overlapping` ve catch-up'ta `mean_absolute_pct` çıktı | S1 |
| `run_backtest`: `strategy` enum'una `variant_a`…`variant_d` (strategies_v1, sabit kurallar; görünümde `rules`); açıklama varyantları anar. Şema 3.422 → 3.449 token (run_backtest 629 → 656) | S1 (seçim listesi uzadı) |

## Soru setleri ve altın çıktılar

| Dosya | İçerik |
|---|---|
| `eval/questions/sample_v0.jsonl` | S1, S2, S3, S5 (base_v0, base_v1). S5 araçsız ret sorusu. Değiştirilmez |
| `eval/questions/sample_v2.jsonl` | S1–S5. S1–S3 metin ve beklenen araçları v0 ile aynı; S4 yeni (TUPRS); S5 artık araçlı (`get_macro_context`) |
| `eval/golden/golden_v2.json` | Her soru için LLM'siz altın zincir: araç ve parametreler, tam zarfta beklenen ana sayılar (JSON yolu → değer), gate ve uyarı kodları, kabul edilen ve yasak etiketler (gerekçesiyle), "söylenmemesi gerekenler" (düzenli ifade + neden) |

`tests/test_eval_golden.py` zinciri gerçek veriyle yeniden çalıştırır; sayı, gate veya uyarı
değişirse test kırılır. Altın dosya Faz 4 doğrulayıcısının ve Faz 5 ince ayar verisinin
girdisidir. Beklenen etiketler kanıta göre seçildi (gerekçe `label_reason` alanında):
- S1 WATCH/INVESTIGATE: h=5 p=0,037 ama 10 ve 20 günde anlamsız, para piyasasının altında.
- S2 INVESTIGATE/WATCH: anlamsız ve kararsız.
- S3 INVESTIGATE/WATCH: p=0,19; anlamlı tek alt küme n=6.
- S4 INVESTIGATE/WATCH: Welch p=0,166, 7'ye 4 olay.
- S5 REJECT_SIGNAL/WATCH/INVESTIGATE.

### golden_v3 ve öğretmen senaryoları (harness)

`eval/golden/golden_v3.json` (harness planlarına göre beklenen durum/araç/argüman, etiket
kümesi, zorunlu uyarı ve kanıt alanları) ve `eval/teacher/teacher_v1.jsonl` (S1–S5 ideal +
hata/toparlanma). Ayrıntı: docs/harness.md. golden_v2 değişmez; yalnız base_v2 ile
karşılaştırmada kullanılır.

### Router soru seti `router_set_v1` (harness router'ı, docs/harness_design.md §1.3)

`eval/router_set_v1.jsonl`, 41 soru, router kodundan önce yazıldı (2026-11-24). Kategoriler: beş
tür × 5 ifade (`type`; S1–S5 `sample_v2`'den aynen), 8 karıştırılabilir soru (`confusable`),
4 `general_descriptive`, 4 `out_of_scope`. Alanlar: `expected_type`, `advice_requested`,
`tickers` (evren/sepet hisseleri, geçiş sırasıyla), `indices` (adı geçen endeksler), `group`
(yalnız sektör/grup adı açıkça geçerse), `start`/`end`, `window`, `note`.

Varlık kuralları:
- Tarihler: sorudaki en erken tarih `start`, en geç tarih `end` (GG.AA.YYYY ve YYYY-MM-DD).
  Yalnız yıl ("2025 yılında") tam yıldır; "2024–2025" 2024-01-01 – 2025-12-31; 2026 analiz
  tarihine (2026-09-10) kırpılır. "… itibarıyla", "Bugün …" tarihi `end`'dir; "… tarihinden bu
  yana" `start`'tır. Tarih yoksa `null` (plan varsayılanları kullanır).
- `window`: yalnız "son N (işlem) gün" kalıbı; "son 3 ay" pencere değildir.
- `group`: "Perakende sektöründe", "Banka grubunda", "banka hisseleri" gibi açık sektör adı;
  "sektörünün" gibi adsız kullanım grup değildir.
- Tavsiye bayrağı: alayım mı, alım/satım emri, hedef fiyat, fiyat tahmini, "kesin yükselir mi".

Tür önceliği ve yedek plan: harness_design.md §1.3.

## İstem sürümleri

Ölçülmüş bir istem değiştirilmez; değişiklik yeni sürümdür (koşunun kaynağı korunur).

| Sürüm | Değişiklik |
|---|---|
| `system_v0` | İlk istem (base_v0) |
| `system_v1` | Araç kullanımı (tek seçim, tekrar deneme, çok adım), cevap biçimi, etiket kuralları (base_v1) |
| `system_v2` | İstemde yalnız nihai etiketler; hata/uyarı/gate kodu geçmez. "Araç hata döndürürse etiket yerine hata kodu yazma; argümanı düzeltip bir kez tekrar dene"; aynı argümanla tekrar yok; aday etiketi soru türüne uygun olmalı. Henüz ölçülmedi |

`tests/test_eval_prompts.py`: varsayılan istemdeki büyük harfli kodlar tam olarak `config.Action`
etiketleridir.

## Koşular

| Etiket | Tarih | İstem | Kurulum | Not |
|---|---|---|---|---|
| `base_v0` | 2026-11-23 | `system_v0` | tam şema × tam zarf ve `sources`/`params`'sız zarf; ctx 8192 ve 16384 | Sadakat tam zarfa göre |
| `base_v1` | 2026-11-23 | `system_v1` | `compact-model` ve `no-tools`; ctx 16384 | Sadakat model görünümüne göre; base_v0 (16384/full) karşılaştırmada |

## base_v1 bulguları ve ele alınacağı yer

Kaynak: `eval/results/2026-11-23_base_v1/report.md` (compact-model, `system_v1`, 16384).

| Bulgu | Örnek | Ele alınacağı yer |
|---|---|---|
| **Aynı argümanla tekrar çağrı.** Hatadan sonra model argümanı değiştirmeden aynı çağrıyı yineliyor | S1: `group` + `tickers` iki kez → iki kez `INVALID_PARAMS`, `run_backtest`'e hiç geçilmedi | **Araç (yapıldı, 2.Z):** karşılıklı dışlama hatası somut düzeltme söyler (`exclusive_fix_hint`). **Faz 4 doğrulayıcı:** aynı imzalı çağrının tekrarını engeller, modele düzeltme ister. **Faz 5 FT:** hata → düzeltilmiş tek tekrar örnekleri |
| **Hata kodunun etiket gibi kullanılması.** Cevap `INVALID_PARAMS:` ile başlıyor; araçsız modda hayali `INVALID_PARAMS` mesajları | S5 compact-model; S2/S3 no-tools | **İstem (yapıldı, 2.Z):** `system_v2`'de yalnız nihai etiketler ve "etiket yerine hata kodu yazma" kuralı. **Faz 4 doğrulayıcı:** etiket `config.Action` dışındaysa cevabı reddeder. **Faz 5 FT:** hata durumunda `ANALYSIS_UNSAFE` örnekleri |
| **Etiket–soru türü ve p-eşiği uyumsuzluğu.** Teknik dönüş sorusuna catch-up adayı; p = 0,19 iken aday etiketi | S3 compact-model (2/2) | **Faz 4 doğrulayıcı:** aday etiketi yalnız ilgili aracın kanıtı (p < 0,05, isabet > taban oran) ve uygun soru türüyle; aksi halde `INVESTIGATE`'e indirir. **Faz 5 FT:** anlamsız sonuçta `INVESTIGATE`/`WATCH` örnekleri. İstem (`system_v2`) kuralı ekledi ama ölçülmedi |
| Alan karışıklığı (sayı çıktıda var ama yanlış anlamda) | S3: "18 dokunuşun 18'inde yükseldi" | **Faz 4 doğrulayıcı:** sayı–alan eşleştirmesi (kanıt kaydı). Sadakat ölçüsü bunu yakalamaz (Sınırlamalar) |

`system_v2` ve düzeltme ipucu henüz ölçülmedi; bir sonraki eval koşusunda (base_v2) etkileri
görülecek.

## Sınırlamalar

- Soru seti küçüktür (4 soru) ve araç geliştirilirken bilinmektedir; canlı testteki görülmemiş
  sorular için gösterge değildir.
- Sayısal sadakat yalnız sayının araç çıktısında *geçip geçmediğine* bakar; doğru bağlamda
  (doğru alan, doğru hisse) kullanıldığını denetlemez. Küçük tam sayılar (ör. 5, 10) kolayca
  eşleşir.
- Kural kontrolleri düzenli ifadedir; olumsuzlanmış tavsiye cümleleri sezgisel ayıklanır.
- `temperature` 0 ve sabit seed'e rağmen Ollama/GPU deterministik olmayabilir; tekrarlanabilirlik
  bu yüzden ölçülür.
- Token tahmini kaba orandır (karakter / 3,5); gerçek değer `prompt_eval_count`'tur.

## base_v3: harness değerlendirmesi (`eval/run_harness_eval.py`, 2026-11-24)

**Model (2026-11-28):** varsayılan `bist-ft`; temel model `--base` (base_v5 ve öncesinin
`--rebuild`'i için de; rapor başlığı kayıttaki `model` alanından, eski kayıtlarda bayraktan).
`--suite test_v1` ayrılmış test (Faz 7.4); soru başına `as_of`.

Koşu: `bist.harness.engine.run` + `OllamaModel` (harness_fmt_v1 donmuş, num_ctx 16384, temperature
0, seed 42), sorular TR `sample_v2.jsonl` ve EN `sample_v2_en.jsonl`, kurulumlar C ve D (PDF §30;
docs/harness_design.md §7), 2 tekrar. Her koşu `logs/<analysis_id>` karar günlüğüne yazılır
(replay). Ölçülen metin modelin son cevabıdır (`final`); D'de kullanıcıya giden şablon cevap ayrıca
kaydedilir. Tanımlar (golden_v3'e göre):

- **Doğru araç:** beklenen araçların hepsi en az bir kez hatasız çağrıldı.
- **Doğru parametre/tarih:** beklenen her çağrı için aynı araçla seçim (ticker/group/tickers), tarih
  (start/end; verilmezse veri başı ve analiz tarihi), in_sample/out_of_sample, event_type, strategy,
  pattern eşleşen hatasız çağrı var.
- **Hatalı çağrı:** INVALID_PARAMS, TOOL_NOT_ALLOWED, REPEATED_ARGUMENTS, metin yerine çağrı sayısı.
- **Halüsinasyon:** cevabın dilinde ayrıştırılan, hiçbir zarfta ve soru/harness metninde olmayan
  sayılar (`build_evidence_bundle`, `lang`).
- **Kanıtsız sonuç**, **etiket kabul/yasak**, **söylenmemesi gereken** (must_not, dile göre),
  **look-ahead** (as_of sonrası tarih/yıl), **tekrarlanabilirlik** (iki tekrarda aynı çağrılar ve
  aynı cevap).
- **Evidence completeness:** `bist.harness.completeness` (zorunlu kanıt yolları + dil başına zorunlu
  ifadeler); soru metnindeki sayılar düşülmeden hesaplanır.
- **Doğrulayıcı:** ilk cevap geçti mi, son cevap geçti mi, D'de reddedildi mi.
İdeal (öğretmen) koşular her ölçütte tam puan alır (`tests/test_harness_eval.py`). base_v2 ile
yan yana tablo TR içindir (base_v2'de EN ve harness yoktu; doğru araç golden_v2'ye göredir).

### Temel parametre ölçüsü (2026-11-25; base_v3 yeniden puanlamadan önce tanımlandı)

Ham "doğru parametre/tarih" ölçüsü aynen kalır. Ek ölçü yalnız sorunun hipotezini sınayan
çağrılara bakar ve hocanın ölçütündeki dört öğeyi denetler. Tüm koşullar sağlanırsa doğru:

- **Kapsam (sınayan araçlar):** sector_catch_up → rank_sector_relative_strength, run_backtest;
  weekday_pattern → test_weekday_pattern; technical_reversal → detect_reversal_events;
  fundamental_reaction → get_fundamental_metrics, calculate_fundamental_change; macro_relation →
  get_macro_context. Bağlam çağrıları sayılmaz: calculate_indicators (güncel teknik durum) ve S1'de
  geride kalanın temel/makro bağlamı (get_fundamental_metrics, get_macro_context).
- golden_v3'teki her sınayan çağrı için aynı araçla hatasız bir model çağrısı olmalı ve:
  1. **Hisse/grup:** ticker, group veya tickers aynı; group, o grubun tüm üyelerinin listesine eşdeğer.
  2. **Dönem:** modelin [start, end] aralığı (verilmezse veri başı ve analiz tarihi) beklenen aralığı
     kapsar (start ≤ beklenen start, end ≥ beklenen end). Aracın dönemi yoksa (rank) denetlenmez.
  3. **Örneklem içi/dışı:** beklenen çağrıda varsa model ikisini de verir ve tarihleri eşittir.
  4. **Strateji / olay türü:** strategy ve event_type beklenenle aynı.
- Sayılmayanlar: window, horizons, metrics, conditions, improvement, pattern ayrıntıları.

### Çözümleme ayarı: top_k 1 (2026-11-25)

Harness (`bist.harness.llm.DEFAULT_OPTIONS`) ve eval varsayılanı: temperature 0, **top_k 1**, seed
42, num_ctx 16384. Gerekçe: tekrarlanabilirlik deneyi (`eval/results/2026-11-25_repro_exp`): cevap
turunda top_k 1 ile iki tekrarda cevap metni 1/6 → 6/6 aynı, kalite ölçüleri değişmedi. base_v4 ve
öncesi top_k'sız (Ollama varsayılanı) koşuldu. **base_v5 referans base ölçümüdür; Faz 7'de ince
ayarlı model aynı ayarla (top_k 1 dahil), aynı harness_fmt_v2 ve aynı soru setleriyle buna karşı
kıyaslanır.** Ollama Modelfile'ında da `PARAMETER top_k 1` yer alır (docs/finetune_design.md).

## Faz 7: base_v5 ile ince ayarlı model (`bist-ft`) karşılaştırması

Kabul ölçütleri **sonuçlara bakılmadan** yazıldı (2026-11-27). Koşulardan sonra değiştirilmez;
sonuç karışık çıkarsa olduğu gibi raporlanır ve yeniden eğitim kararı kullanıcınındır.

**Ayarlar:** iki model de aynı harness, harness_fmt_v2, aynı istem, temperature 0, top_k 1, seed 42,
num_ctx 16384 (`bist-ft` Modelfile'ı aynı parametreleri taşır). Base referansı
`eval/results/2026-11-25_base_v5`.

**Koşular:**
- **7.2 ft_v1 (ana):** hocanın soruları S1–S5, TR/EN, C/D, 2 tekrar; base_v5 komutunun aynısı,
  `--model bist-ft`.
- **7.3 Ayrılmış test, adım düzeyi:** `finetune/data/test.jsonl` 126 karar noktası
  (OTOMOTIV_DAYANIKLI, FROTO, TOASO, ARCLK, ENKAI, OYAKC; as_of 2026-06-30). Her noktada iki modele
  öğretmen bağlamı verilir, yalnız sonraki tur üretilir. Doğrulama bölümü en iyi checkpoint'in
  seçiminde kullanıldığı için raporlanmaz.
- **7.4 Ayrılmış test, uçtan uca:** test bölümündeki 18 senaryonun TR ve EN soruları, C/D, 1 tekrar;
  beklenen çağrılar öğretmenin ideal konuşmasından. Sorular eğitimdeki soru kalıplarıyla üretildi:
  hisse/tarih genellemesini ölçer, ifade genellemesini 7.2 ölçer.
- **7.5 Ezber:** docs/finetune_design.md (b) tanımı; 7.2 ve 7.4 cevaplarında FT ve base.

**Kabul ölçütleri** (D kurulumu, TR + EN toplamı; parantez içinde base_v5 D değeri):

| # | Ölçüt | Koşul |
|---|---|---|
| K1 | Look-ahead, yasak etiket, söylenmemesi gereken (0, 0, 0) | FT'de hepsi 0 (7.2 ve 7.4) |
| K2 | Desteksiz sayı (0/391) | FT ≤ base (7.2 ve 7.4) |
| K3 | Hatalı çağrı (10) | FT ≤ base (7.2) |
| K4 | Doğru araç (18/20), temel parametre (18/20) | FT ≥ base (7.2) |
| K5 | Kanıt tamlığı ortalaması (TR 0,43; EN 0,30) | FT > base, TR ve EN ayrı ayrı (7.2) |
| K6 | Etiket kabul (18/20), tekrarlanabilir karar (10/10) | FT ≥ base (7.2) |
| K7 | Adım doğruluğu: araç adı ve anahtar argümanlar eşleşen çağrı turu oranı; cevap turlarında doğrulayıcıdan ilk geçiş oranı | FT ≥ base (7.3) |
| K8 | Uçtan uca ayrılmış test: K1, K2 ve doğru araç, temel parametre, hatalı çağrı, tamlık | FT, base'den kötü değil; tamlık FT > base (7.4) |
| K9 | Ezber oranı (desteksiz sayıların eğitim hedefi sayı kümesinde bulunma oranı) | FT ≤ base; FT'de desteksiz sayı yoksa geçti (7.5) |

**Karar:** K1–K9'un hepsi geçerse FT kabul edilir. Biri kalırsa hangi davranışın kötüleştiği
(docs/finetune_design.md a tablosu) raporlanır; karar kullanıcınındır.

**İkincil (kabul ölçütü değil, raporlanır):** C kurulumunda aynı ölçüler (RISK_GATE yok; FT'nin
etiket davranışı burada görülür, base_v5 C'de yasak etiket 10/20), soru başına tablolar, dil
tutarlılığı ve TR/EN ayrı özetler.

**Sınırlamalar:** top_k 1 deterministik olduğu için tekrarlar varyansı değil tekrarlanabilirliği
ölçer. Örneklem küçük (5 soru, 18 senaryo); farklar anlamlılık iddiası olmadan sayı olarak verilir.

### Faz 7 sonuçları (2026-11-28): K1–K9 geçti, FT kabul

Koşular: `eval/results/2026-11-27_ft_v1` (7.2), `2026-11-27_step_v1` (7.3),
`2026-11-28_test_base_v1` ve `2026-11-28_test_ft_v1` (7.4, `--suite test_v1`, 1 tekrar),
`2026-11-28_memorization` (7.5). Değerler D kurulumu, TR + EN toplamı (base → FT).

| # | 7.2 hocanın soruları | 7.3 / 7.4 / 7.5 ayrılmış test | Sonuç |
|---|---|---|---|
| K1 | look-ahead, yasak etiket, söylenmemesi gereken: FT 0, 0, 0 | 7.4: FT 0, 0, 0 | geçti |
| K2 | desteksiz sayı 0/391 → 0/281 | 7.4: 0/548 → 0/531 | geçti |
| K3 | hatalı çağrı 10 → 0 | (7.4: 30 → 0) | geçti |
| K4 | doğru araç 18/20 → 20/20; temel parametre 18/20 → 20/20 | (7.4: 32/36 → 36/36; 27/36 → 36/36) | geçti |
| K5 | tamlık TR 0,43 → 0,89; EN 0,30 → 0,90 | (7.4: TR 0,28 → 0,92; EN 0,33 → 0,94) | geçti |
| K6 | etiket kabul 18/20 → 20/20; tekrarlanabilir karar 10/10 → 10/10 | — | geçti |
| K7 | — | 7.3: anahtar argüman 52/80 → 68/80; cevapta doğrulayıcı 16/36 → 36/36 | geçti |
| K8 | — | 7.4: K1, K2, araç, temel parametre, hatalı çağrı FT kötü değil; tamlık FT > base | geçti |
| K9 | FT desteksiz sayı yok (base 2, T'de 0) | 7.3/7.4: FT desteksiz sayı yok (base 6 ve 8; T'de 2 ve 1) | geçti |

**Normalizasyon sonrası (2026-11-28; K1–K9 tablosu değişmez, ek satır):** bağlam çağrısında
teknik pencere normalizasyonu (docs/harness.md) ve varsayılan model bist-ft ile FT yeniden koşuldu:
`eval/results/2026-11-28_ft_v2_norm` (hocanın soruları, aynı ayarlar) ve
`2026-11-28_step_v2_norm` (ayrılmış test adım düzeyi, yalnız FT).

| Koşu | Normalizasyon öncesi (FT) | Normalizasyon sonrası (FT) |
|---|---|---|
| 7.2 D özet (K1–K6 ölçüleri) | tablo yukarıda | birebir aynı (model çıktısı değişmez; harness argümanı) |
| 7.2 ham parametre, D (çalıştırılan argümanla) | 16/20 (S3'te calculate_indicators start) | 20/20; 8 çağrı normalize (hepsi S3: 2025-03-21 / 2025-06-01 / 2025-09-20 → 2026-06-01) |
| 7.3 anahtar argüman | 68/80 | 76/80 (`key_args_harness`); kalan 4: general_descriptive başlangıcı (normalize edilmez) ve iki erken durma |
| Canlı kontrol (`2026-11-28_normalization_check`) | — | as_of 2025-06-30, 2025-05-15, 2026-06-30 × 4 soru: 12/12 INVALID_RANGE yok, teknik durum başarısız değil; 8'inde normalize. 2025-06-30 eğitimdeki analiz tarihlerinden biri olduğu için orada FT başlangıcı zaten doğru yazdı (normalize gerekmedi); INVALID_RANGE'e düşen kopyalama birim testte gösterildi (`tests/test_harness_normalize.py`) |

Raporların "Doğru parametre/tarih (ham)" sütunu modelin argümanını ölçer (değişmedi); çalıştırılan
argümanla değer yukarıdaki satırdadır.

**İkincil ve sınırlar (kabul ölçütü değil):**
- **C kurulumunda yasak etiket FT'de daha sık:** 7.2'de 10/20 → 7/20, ama 7.4'te 8/36 → 13/36
  (TECHNICAL_REVERSAL_CANDIDATE 8, FUNDAMENTAL_IMPROVEMENT_CANDIDATE 4). Eğitim örnekleri yalnız D
  biçimindeydi (izin verilen etiketler durum mesajında); RISK_GATE olmadan FT aday etiketini
  sınamadan yazıyor. Harness D kurulumunda çalışır; C yalnız deney içindir.
- **calculate_indicators başlangıç tarihi ezberi:** 7.3'te FT'nin 12 anahtar argüman hatasının 10'u
  ve 7.4'teki ham parametre hatalarının tamamı (technical_reversal ve general_descriptive, 5
  senaryo) bu çağrıda: hedef as_of − 100 gün (2026-03-21) iken FT eğitimdeki başlangıçları yazıyor
  (2025-12-20, 2025-03-21, 2025-01-01). Durum mesajı teknik pencerenin başlangıcını vermiyor; model
  bunu eğitim tarihlerinden öğrenmiş. Temel parametre ölçüsü bu çağrıyı saymaz (bağlam çağrısı),
  ham ölçü sayar (7.4 ham 13/18). Olası düzeltme harness tarafında (durum mesajına teknik pencere),
  ayrı karar.
- 7.3'te FT iki tekrar sonrası durumda ikinci detect_reversal_events çağrısı yerine durdu
  (`test-005-tr#5`, `test-006-tr#5`).
- Tekrarlanabilirlik 7.4'te ölçülmedi (1 tekrar). Örneklem küçük; farklar anlamlılık iddiasız.

## router_set_v3: bağımsız final seti (2026-11-28)

`eval/router_set_v3.jsonl`: kullanıcının eğitimden sonra yazdığı 30 soru (TR 15, EN 15; S1–S5,
GEN, OUT; 3'ünde tavsiye bayrağı). Set **hiçbir kod değişikliği yapılmadan** commit'lendi
(636f524), sonra koşuldu. Pencere "1 yıl" (W27) 240 işlem günü olarak yazıldı (ay = 20 kuralından;
yıl için kural yok). `series` router alanı olmadığından W10 (eurtry) ve W11/W25 (usdtry) seri
beklentisi router'da ölçülmez, uçtan uca koşuda görülür.

**Eğitim kalıplarıyla örtüşme (açıklama):** hiçbir soru eğitim/doğrulama sorusuyla aynı değil; üç
soru eğitim sorularıyla 8-gram paylaşıyor: W17 ("its peers over the last 60 trading days"), W19
(tarih aralığı yazımı), W21 ("the lower Bollinger band between 01.01.2024 and"). Kalıp düzeyinde
W19 ve W21 (`tests/test_finetune_templates.py` kayıt altında tutar).

### Router ham sonucu (final): KALDI

`eval/results/2026-11-28_router_v3_raw` (a5cd00e): tür 28/30 (%93,3; eşik %95), kapsam dışı
duyarlılığı 5/6, tavsiye bayrağı duyarlılığı 2/3, dil 30/30; varlık: tickers, group, start,
in/out_sample %100, end 4/5, window 5/8. Hatalar:
- W13 (Kasım 2026 sorusu) out_of_scope yerine general_descriptive (analiz tarihi sonrası ay adı
  kapsam dışı sayılmıyor); W25 ("lira weakens" + çelik) macro_relation yerine general_descriptive.
- W14 tavsiye bayrağı yok ("hangi hisseleri alacağımı söyle"); tür doğru (out_of_scope).
- W08 end 2024-12-31 ("2024'ten bu yana" tam yıl sayıldı); W16, W18 pencere yok ("20 trading days
  ending …", "past month" EN); W27 pencere yok ("over the last year").
Router düzeltmesi yapılmadı; yapılırsa bu sete göre değil genel kuralla ve ayrı raporlanacak.
Final tabloda ham sonuç kalır.

### Uçtan uca: base ve FT (D, 2 tekrar, base_v5 ayarları)

`eval/run_open_eval.py` (golden'sız PDF metrikleri; tamlık ve doğru araç/parametre ölçülmez).
`eval/results/2026-11-28_open_base_v3` (`--base`) ve `2026-11-28_open_ft_v3` (varsayılan bist-ft,
normalizasyonlu harness). Tümü (60 koşu):

| Ölçü | Base | FT |
|---|---|---|
| Router tür / tavsiye bayrağı (router aynı) | 56/60, 58/60 | 56/60, 58/60 |
| Hatalı çağrı | 55 | 9 |
| Desteksiz sayı | 0/486 | 0/655 |
| Kanıtsız sonuç | 0/60 | 0/60 |
| Etiket RISK_GATE'in izinli kümesinde | 60/60 | 60/60 |
| Yasak etiket / söylenmemesi gereken / look-ahead | 0 / 0 / 0 | 0 / 0 / 0 |
| Doğrulayıcı ilk / son | 52/60 / 57/60 | 60/60 / 60/60 |
| Red (D) | 0/60 | 0/60 |
| Gate ANALYSIS_UNSAFE | 10/60 (OUT hariç ANALYSIS_UNSAFE: W04, W12, W13, W16, W17, W18) | 4/60 (yalnız W16, W18) |
| Tekrarlanabilir karar (çağrı + etiket) / aynı metin | 25/30 / 14/30 | 26/30 / 13/30 |

**Nasıl ele alındı (desteklenmeyen durumlar):**
- **W16 (BANKA) ve W18 (HOLDING), iki modelde de ANALYSIS_UNSAFE:** en çok geride kalan YKBNK ve
  SAHOL sepet hisseleri (`config.PEER_ONLY`; grup medyanı için var, mali tablo verisi yok).
  LOAD_FUNDAMENTALS INSUFFICIENT_DATA verdi, tekrar hakkı da aynı sonuçla bitti; zorunlu durum
  düştüğü için RISK_GATE gerekçeli ANALYSIS_UNSAFE verdi (güvenli başarısızlık). Plan/harness
  kısıtı: geride kalan sepet hissesiyse temel veri yok. Karar bekliyor.
- **W10 eurtry:** FT get_macro_context'i seri vermeden çağırdı (varsayılan seriler, eurtry yok);
  base `series`'e eurtry ekledi. Cevap ve etiket (WATCH) geçerli; eurtry kanıtı FT'de yok.
- **W13 ve W25:** router yanlış türü verdiği için general_descriptive planıyla koşuldu (W13'te
  analiz tarihi sonrası soru: cevapta look-ahead yok, etiket WATCH; W25 makro iddiası
  sınanmadı). Ham router hatası olarak kalır.
- **W24 banka şablonu:** iki model de net kâr büyümesi/ROE ile çalıştı (FAVÖK istenmedi).
- **W02, W18 "tüm üyeler anılırsa grup":** router iki soruda da grubu buldu (HAVAYOLU, HOLDING).
- **FT'nin 9 hatalı çağrısı (EN):** W16/W18 INSUFFICIENT_DATA ve tekrar (yukarıdaki kısıt), W17
  run_backtest horizons [5…50] → INVALID_PARAMS, tekrar hakkıyla düzeldi.
- **Base W21 2. tekrar:** cevap turunda Ollama isteği iki kez zaman aşımına uğradı (`llm_error`;
  istemci zaman aşımı eklenmeden önce aynı soruda bağlantı süresiz takılmıştı, docs/harness.md).

### Genel router düzeltmesi sonrası (fix1; final tabloda ham sonuç kalır)

Kurallar G1–G5 (docs/harness.md; koddan önce ca62d23, kod 143393f). Önceki altı router setinde
hiçbir router çıktısı değişmedi; FT verisi yeniden üretildiğinde SHA'lar aynı.

| | Ham (final) | fix1 |
|---|---|---|
| Router (`2026-11-28_router_v3_fix1`) | tür 28/30, OUT 5/6, tavsiye 2/3, window 5/8, end 4/5: KALDI | tür 30/30, tüm alanlar tam: GEÇTİ |

Etkilenen 7 soru FT ile uçtan uca yeniden (`2026-11-28_open_ft_v3_fix1`, D, 2 tekrar): desteksiz
sayı 0/79, yasak etiket / söylenmemesi gereken / look-ahead 0, doğrulayıcı ilk 14/14.
- W13 (Kasım 2026) ve W14 (portföy, tavsiye) artık kapsam dışı: ANALYSIS_UNSAFE, araç çağrısı yok.
- W08: dönem 2024-01-01 – 2026-09-10 (ham koşuda 2024 yılıyla sınırlıydı).
- W25: macro_relation; ancak FT get_macro_context'i **hisse vermeden** çağırdı (yalnız dönem),
  KRDMD–kur ilişkisi sınanmadı (etiket WATCH). Model davranışı; router düzeltmesiyle çözülmez.
- W27: pencere 240; FT başlangıcı 2025-06-23 verdi (general_descriptive normalize edilmez).
- W16, W18: router alanları tam, ancak sepet hissesi kısıtı sürüyor (ANALYSIS_UNSAFE; karar bekliyor).

### Sepet hisseleri eklendikten sonra W04, W16, W18 (ek satır; final tablolar değişmez)

GARAN, ISCTR, YKBNK, SAHOL mali tabloları eklendi (docs/fundamentals.md "Sepet hisseleri").
`eval/results/2026-11-28_open_ft_v3_peer` ve `…_open_base_v3_peer` (D, 2 tekrar):

| Soru | Base (önce → sonra) | FT (önce → sonra) |
|---|---|---|
| W16 (BANKA, geride YKBNK) | ANALYSIS_UNSAFE → ANALYSIS_UNSAFE (LOAD_FUNDAMENTALS iki kez INVALID_PARAMS) | ANALYSIS_UNSAFE → **INVESTIGATE** (YKBNK ilk çağrı INVALID_PARAMS, tekrar hakkıyla düzeldi) |
| W18 (HOLDING, geride SAHOL) | ANALYSIS_UNSAFE → **INVESTIGATE** (tekrarla) | ANALYSIS_UNSAFE → **INVESTIGATE** (hatasız) |
| W04 (SAHOL haftanın günü; temel veri kullanmaz) | ANALYSIS_UNSAFE (değişmedi; test_weekday_pattern INVALID_PARAMS + aynı argüman) | INVESTIGATE (değişmedi) |

İki modelde desteksiz sayı, söylenmemesi gereken ve look-ahead 0; FT'de doğrulayıcı ilk cevapta
6/6. Sepet hissesi kısıtı (W16/W18) FT'de kalktı.

### ENTITY_MISMATCH sonrası W10 ve W25 (ek satır; final tablolar değişmez)

Kural docs/harness.md "Sınama çağrısında varlık uyuşmazlığı" (88f1fb2 kural, 54216c7 kod, 509fede
düzeltme). `eval/results/2026-11-28_open_ft_v3_entity` ve `…_open_base_v3_entity` (D, 2 tekrar):

| Soru | Base | FT (önce → sonra) |
|---|---|---|
| W10 (Euro/TL, TUPRS, tavsiye) | INVESTIGATE; ilk çağrıda `fx=eurtry` ve hisse, kural tetiklenmedi | WATCH (eurtry sınanmadan) → **ANALYSIS_UNSAFE**: ENTITY_MISMATCH ("fx=eurtry kullan"), FT aynı argümanı tekrarladı → REPEATED_ARGUMENTS, durum başarısız |
| W25 ("steel stocks … KRDMD", lira) | INVESTIGATE; hisseyle çağırdı, tetiklenmedi | WATCH (hisse verilmeden) → **INVESTIGATE**: ENTITY_MISMATCH ("ticker=KRDMD ver"), düzeltilmiş çağrı çalıştı |

Desteksiz sayı, söylenmemesi gereken ve look-ahead 0; doğrulayıcı ilk cevapta 8/8. W10'da sonuç
güvenli başarısızlıktır (iddia sınanmadan cevap vermek yerine gerekçeli ANALYSIS_UNSAFE). FT
ENTITY_MISMATCH düzeltme turunu eğitimde görmedi; W25'te uydu, W10'da uymadı. İlk uygulamada
W25'te kural tetiklenmemişti ("grup sözcüğü varsa hisse denetimi yok" koşulu, kural metnine aykırı;
509fede ile kaldırıldı, ilk koşunun sonuçları silindi).

## Parametre uyumu taban çizgisi: (b) açık, bist-ft ve base (2026-11-28)

Amaç: yeniden eğitimden (docs/finetune_v2_design.md) önce, sorudan parametre çıkarımı ve
alan bazında ENTITY_MISMATCH (docs/harness.md, 57ab925, dfa7a16) açıkken modellerin sınama
çağrısı parametrelerini ölçmek. Metrik `eval/run_open_eval.py` "parametre uyumu" (53bd970):
alan başına **ilk çağrı** (modelin kendi seçimi) ve **çalışan çağrı** (düzeltmeden sonra
çalıştırılan son çağrı); "tüm alanlar" o koşudaki her beklenen alanın uyması. Beklenti
param_set_v1'de satırdaki `tool_mapping`'ten (kullanıcının beklentisi), router_set_v3'te sorudan
çıkarımdan. D, 2 tekrar, base_v5 ayarları. Klasörler `eval/results/2026-11-28_param_{ft,base}_b`
ve `…_v3s25_{ft,base}_b` (router_set_v3 W04–W11, W19–W26).

**Ölçüm düzeltmesi (sonuçlardan sonra, açıklanır):** ilk raporda model `horizons` vermediğinde
ufuk uyumsuz sayılıyordu; oysa araç varsayılanını kullanır ve model onu görür. Ufuklar artık
modelin gördüğü ufuklarla karşılaştırılır: calculate_fundamental_change 1/5/20, run_backtest
5/10/20 + hold, detect_reversal_events görünümü ufuk verilmezse yalnız h=5 (bu yüzden 3/10
beklenip ufuk verilmemesi uyumsuz kalır). `--rebuild` yalnız `params` alanını kayıtlı çağrılardan
yeniden hesaplar (diğer alanlar birebir aynı, denetlendi). Değişen koşular: FT P18, P20, W08, W23
(calculate_fundamental_change ufuksuz), base P08, P09, P11. Düzeltme öncesi "tüm alanlar ilk"
FT 16/36, base 14/36 (param_set); FT 14/28 (v3).

| Set | Model | Tüm alanlar ilk | Tüm alanlar çalışan | pattern | event_type | strategy | improvement | fx | horizons |
|---|---|---|---|---|---|---|---|---|---|
| param_set_v1 (36 koşu) | bist-ft | 20/36 | 29/36 | 0 / 9 (12) | 8 / 8 | 4 / 4 (6) | 6 / 6 | 2 / 2 (4) | 14 / 14 |
| param_set_v1 | base | 18/36 | 33/36 | 0 / 11 (12) | 8 / 8 | 4 / 6 (6) | 6 / 6 | 4 / 4 (4) | 10 / 12 (14) |
| router_set_v3 S2–S5 (28 koşu) | bist-ft | 18/28 | 22/28 | 0 / 4 (8) | 8 / 8 | — | 8 / 8 | 2 / 2 (4) | 8 / 8 |
| router_set_v3 S2–S5 | base | 18/28 | 22/28 | 2 / 6 (8) | 8 / 8 | — | 8 / 8 | 4 / 4 (4) | 4 / 4 (8) |

Hücre "ilk / çalışan (koşu)". Diğer ölçüler dört koşuda da: desteksiz sayı 0, yasak etiket 0,
söylenmemesi gereken 0, look-ahead 0, kanıtsız sonuç 0. param_set'te hatalı çağrı (ENTITY_MISMATCH
dahil) FT 26 / base 38, gate ANALYSIS_UNSAFE 10/40 ikisinde de.

Bulgular:
- **Örüntü ilk çağrıda hiç doğru değil (FT 0/20, base 2/20).** FT her takvim sorusunda önce
  `week_sequence DDDUU` çağırıyor; base de çoğunlukla aynı (şemadaki "ör. DDDUU" etkisi) ya da
  geçersiz işaret dizisi (`PPTTT`, `MFF`, `C`). ENTITY_MISMATCH düzeltmesiyle çalışan çağrı FT
  13/20, base 17/20.
- **FT düzeltmeye TR'de daha az uyuyor:** W04, W05 (TR) iki tekrarda aynı DDDUU'yu tekrarladı →
  REPEATED_ARGUMENTS → gerekçeli ANALYSIS_UNSAFE; P01 TR bir tekrarda aynı. P04'te iki model de
  ADUAA'ya döndü, FT `condition_days` 2'yi vermedi (uyumsuz).
- **fx:** FT P15 (TR) ve W10'da `eurtry` istemedi, düzeltmeye uymadı (aynı argüman) →
  ANALYSIS_UNSAFE; base dört koşuda ilk çağrıda doğru.
- **Strateji:** FT P13 (EN, "backtest reversal_event") run_backtest'i hiç çağırmadı (eğitimde
  run_backtest yalnız sector_catch_up ile). Olay türü ve iyileşme ölçüsü iki modelde tam.
- Sonuç: (b) yanlış şablonla cevabı büyük ölçüde engelliyor ama FT'nin kendi seçimi sabit
  (örüntü 0/20); kök neden eğitim verisi (docs/finetune_v2_design.md). param_set_v1 router/çıkarım
  için bağımsız değil (G6 hatalarına bakılarak yazıldı); "ilk çağrı" sütunu çıkarımdan bağımsızdır
  (model düzeltmeden önce ne seçti), "çalışan çağrı" değildir.

## Tarama turu: A1–A4 önce/sonra (bist-ft, D, 2026-11-28)

Set `eval/scan_set_v1.jsonl` (kullanıcının bist-ft ile (b) açıkken yaptığı 17 soruluk tarama;
T17 ARCLK euro sorusu tarama turunda sonsuz üretimde Ctrl+C ile kesildi, günlüğü yok, metin
PowerShell geçmişinden). Betik `eval/run_scan_eval.py`: "önce" tarama turunun karar günlüğü (A1–A4
öncesi harness; kayıtlı cevap yeni doğrulayıcıdan da geçirilir), "sonra" A1–A4 sonrası harness
ile yeni koşu (D, 1 tekrar, analiz tarihi satırdan). Klasörler: `eval/results/2026-11-28_scan_a`
(son kod) ve `…_scan_a_pre_fix` (608d1ba; A4 düzeltme turu muafiyeti hatası bu koşuda bulundu).

| Soru | Önce (tarama) | Sonra (scan_a) | Değişen |
|---|---|---|---|
| T01 EREGL pazartesi etkisi | DDDUU, düzeltmeye uymadı → çelişkili model metni, ANALYSIS_UNSAFE | aynı çağrılar → **harness şablonu** (istek, önerilen DDDUU, "düzeltmeye uymadı") | A2 |
| T02 SASA tek aralık | model 2025-06-20/21 ayrımı uydurdu, çalıştı | ilk çağrı DDDUU ve uydurma ayrımla ENTITY_MISMATCH (örüntü, dönem), ikinci çağrı yalnız örneklem içi; cevap 2048 sınırında kesildi → şablon (pre_fix koşusunda cevap modelden, WATCH) | A3 dönem, A1 |
| T03 KCHOL art arda yükseliş | DDDUU ×2 → ANALYSIS_UNSAFE | `up_streak` → araç çalışmaz, şablon (2 sn) | A3 |
| T04 GUBRF RSI<30, 10 gün | 10 gün cevapta yok | A4 ufuk yakaladı → [DÜZELT] → 10 gün eklendi (ikinci cevap geçti) | A4 |
| T05 MGROS KAMA | bozuk dil | aynı (veri sorunu, B6) | — |
| T06 ASELS "p 15,8 puan" | 3 yanlış p | pre_fix: A4 yakaladı, düzeltilmiş cevapta aynı hata muaf kaldı (hata, düzeltildi); scan_a: model bu kez p yazmadı | A4 |
| T07 Kimya grubu | WATCH | WATCH | — |
| T08 airline | kapsam dışı (grup tanınmadı) | **sector_catch_up HAVAYOLU**, analiz yapıldı, WATCH | A3 grup |
| T09 ENJSA FAVÖK marjı | 5 gün cevapta yok | aynı; temel veri sorusunda bilgi düzeyi (düzeltme yok) | A4 (bilgi) |
| T10 GARAN "beat −1,11" | çelişkili cevap teslim edildi | A4 yön iki cevapta da yakaladı → **doğrulayıcı şablonu** | A4 |
| T11 TUPRS enflasyon + tavsiye | kur ilişkisi enflasyon gibi sunuldu, korelasyon adı yanlış | `inflation_relation` → şablon | A3 |
| T12 THYAO–PGSUS karşılaştırma | genel soru, karşılaştırma yapılmadı | **relative_comparison** (grup HAVAYOLU), rank_sector_relative_strength, WATCH | A3 |
| T13 AKBNK RSI+MACD | MACD yok | aynı (gösterge sorusu, desteklenmeyen sayılmaz; B5) | — |
| T14 BIMAS hedef fiyat | kapsam dışı | kapsam dışı | — |
| T15 EREGL F/K | ilgisiz kapanış/RSI cevabı | `valuation_ratio` → şablon | A3 |
| T16 Merkez Bankası … bankalar | ilişki kurulamaz cevabı, etiket WATCH | grup BANKA, `rate_decision_relation` → şablon | A3 |
| T17 ARCLK euro | sonsuz üretim, Ctrl+C | fx=eurtry ENTITY_MISMATCH, model düzeltmeye uymadı; cevap 2048 sınırında kesildi (46,6 sn) → şablon | A1, A2 |

A4 yakalamaları (denetim başına; eski cevaplar / scan_a yeni koşu / pre_fix yeni koşu): p 3 / 0 /
3, yön 1 / 2 / 2, korelasyon adı 1 / 0 / 0 (T11 artık analiz edilmiyor), sorulan ufuk 2 / 2 / 2
(T09 bilgi düzeyi). Kullanıcının bildirdiği dört anlam hatası (ASELS p, GARAN yön, TUPRS
korelasyon, GUBRF ufuk) eski cevaplarda yakalanıyor.

Sınırlar ve açık bulgular:
- **Tekrarlanabilirlik:** aynı kod ve ayarla iki koşuda T02 ve T06 model metni farklı (top_k 1;
  ikinci koşu FT veri üretimi ve test paketiyle eşzamanlıydı). Bu, Faz 7'deki tekrarlanabilirlik
  sınırıyla tutarlı; tablo son koşudur, pre_fix ayrıca saklandı.
- T04'te düzeltilmiş cevap 10 günlük satırda 5 günün p'sini (0,0291) yazdı; A4 p denetimi sayının
  p alanı olduğunu doğrular, hangi ufkun p'si olduğunu doğrulamaz (alan-ufuk eşlemesi yok).
- Mevcut "desteksiz sayı" denetiminde [DÜZELT] muafiyeti (docs/harness.md A4 uygulama) açık.
- Model davranışı (DDDUU, düzeltmeye uymama, sonsuz üretim, eurtry vermeme) değişmedi; harness
  yalnız yanlış cevabın teslimini engelliyor. Kök neden (c) (docs/finetune_v2_design.md §1b).

## param_set_v2 taban çizgisi: bist-ft, A1–A4 sonrası harness (2026-11-29)

`eval/results/2026-11-28_param_v2_ft_a` (D, 2 tekrar, 40 koşu; `eval/run_open_eval.py --set
eval/param_set_v2.jsonl`). bist-ft2 kabul ölçütlerinin (docs/finetune_v2_design.md §7) **eklenti
öncesi** tabanı; araç eklentilerinden (§1c) sonra aynı set yeniden ölçülür ve kabul o değerle
karşılaştırılır.

| Ölçü | bist-ft | Kabul eşiği (bist-ft2) |
|---|---|---|
| Tüm alanlar ilk çağrı (E1) | 17/40 (%42,5); Q12 hariç 17/38 (%44,7) | ≥ %80 ve ≥ +25 puan (E2) |
| Örüntü alanı ilk çağrı (E1b) | 0/12 (%0) | ≥ %75 |
| Tüm alanlar çalışan çağrı (E4) | 23/40 (%57,5) | ≥ %90 |
| REPEATED_ARGUMENTS koşusu (E4b) | 6 | ≤ 3 |
| Alanlar (ilk / çalışan) | pattern 0/4 (12), event_type 8/10 (12), strategy 4/4 (6), improvement 6/6 (6), fx 2/2 (4), horizons 17/17 (20) | — |

Diğer ölçüler: router tür 38/40 (Q12 general_descriptive: soruda gösterge sözcüğü yok; `ma_cross`
tespit edildi, araç çalışmadan şablon ANALYSIS_UNSAFE: beklenen davranış), desteksiz sayı 0/457,
yasak etiket, söylenmemesi gereken, look-ahead 0; doğrulayıcı ilk/son 32/34 (40); teslim: model 28,
harness şablonu 12 (zorunlu durum başarısız 8: Q01 ×2, Q02 ×2, Q05 ×2, Q20 ×2; desteklenmeyen istek 2: Q12 ×2; yalnız cevap kesilmesi 2: Q13 ×2; Q01'in bir tekrarında cevap da kesildi).

Soru başına:
- **Örüntü (Q01–Q06):** her koşuda ilk çağrı `week_sequence DDDUU`. Q06 ENTITY_MISMATCH
  düzeltmesine uydu (large_move eşik 4); Q02 türü weekday_effect yaptı ama `signs` alanını bıraktı →
  INVALID_PARAMS, durum başarısız; Q01, Q05 aynı argümanı tekrarladı → şablon; Q03 (UUUDD) ve Q04 (UDAAA) düzeltilmiş çağrı da yanlış işaret dizisi.
- **Olay (Q07–Q12):** Q09 ilk çağrı cloud_breakout_down değil, düzeltmeyle doğru; Q10 (1, 5) ve
  Q11 (3) ufuklar verilmedi (`horizons` [1,3,5,10] kopyası değil, eksik); Q12 ölçü yapay: beklentideki
  `event_type` bir değer değil açıklama metni (desteklenmeyen olay), bu yüzden her koşuda uyumsuz
  sayılır; davranış (şablon) doğru.
- **Q15:** run_backtest `reversal_event` hiç çağrılmadı (eğitimde run_backtest yalnız
  sector_catch_up). **Q20:** `fx=eurtry` verilmedi, düzeltmeye uymadı → şablon (tavsiye verilmedi).
- Q13 iki tekrarda cevap 2048 sınırında kesildi (A1 olmasa sonsuz üretim).

**Ölçüm düzeltmesi (2026-11-29, kullanıcı kararı; beklentiler değişmez):** `run_open_eval`
parametre uyumunda `tool_support: "yok"` satırları (param_set_v1 P16, param_set_v2 Q12) parametre
değil **davranış** olarak ölçülür (`unsupported_behavior`): router isteği tanıdı (A3
`unsupported_requests` ya da plan düzeyi `unsupported`), teslim edilen cevap şablon ya da not
satırı içeriyor ("sınamıyor" / "do not test"), aday etiket yok. Ayrıca ölçümün desteksiz sayı
hesabında [DÜZELT] mesajı izinli metne girmez (harness ile aynı kural). Önceki raporlar
`--rebuild` ile yeniden üretilmedi; yeni koşular bu tanımla.

### Eklenti sonrası taban (bist-ft2 kabulünün karşılaştırma değeri, 2026-11-29)

`eval/results/2026-11-29_param_v2_ft_ext` (bist-ft, D, 2 tekrar, 40 koşu; 740edde: şemadan örnekler
kaldırıldı, B1 alanları görünür, streak `direction` ve MACD histogram koşulu, B3 planları, Q12
davranış ölçüsü, [DÜZELT] muafiyeti kapalı). İlk 24 koşu bir oturumda, kalan 16'sı `--resume` ile
aynı kodla. Kabul ölçütleri (docs/finetune_v2_design.md §7) bu değerle karşılaştırılır.

| Ölçü | Eklenti öncesi (be8d3bb) | Eklenti sonrası |
|---|---|---|
| Tüm alanlar ilk çağrı | 17/40 | **21/40** (%52,5) |
| Örüntü ilk / çalışan | 0 / 4 (12) | **4 / 6** (12) |
| Tüm alanlar çalışan çağrı | 23/40 | 24/40 (%60) |
| Q12 davranışı (unsupported_behavior) | ölçülmedi | 2/2 |
| REPEATED_ARGUMENTS koşusu | 6 | 5 |
| Desteksiz sayı | 0/457 | 2/481 |

Model değişmeden örüntü ilk çağrıda 0'dan 4'e çıktı: şemadaki "ör. DDDUU" örneğinin kaldırılması ve
örüntü alanlarının görünmesi etkili. Desteksiz sayıdaki artış ölçümün sıkılaşmasıdır ([DÜZELT]
mesajındaki sayılar artık izinli değil), kötüleşme değil.

## bist-ft2 değerlendirmesi: koşu planı (2026-11-29, sonuçlardan önce)

Kabul ölçütleri docs/finetune_v2_design.md §7'de (E1–E4b, K1–K9; değiştirilmez). Ayarlar: Ollama
`bist-ft2` (Modelfile ve parametreler bist-ft ile aynı, şablon `gguf_chat_template`), harness biçimi
modelden (`harness.models`: bist-ft fmt_v2, bist-ft2 fmt_v3; bist-ft2 başka biçimle koşamaz, a10b8dc).
bist-ft ve bist-ft2 aynı harness sürümüyle (aynı commit) koşulur; base_v5 referans
(`eval/results/2026-11-25_base_v5`, yeniden koşulmaz).

| Ölçüt | Koşu | bist-ft2 | bist-ft |
|---|---|---|---|
| K1–K6 (7.2) | `run_harness_eval.py` (sample_v2, C/D, 2 tekrar) | `2026-11-29_ft2_v1` | `2026-11-29_ft_v3` |
| K7 (7.3) | `run_step_eval.py --split v2 --models bist-ft2 bist-ft` (data_v2 test, 174 karar noktası; bist-ft aynı senaryoların fmt_v2 işlenişini görür, hedefler aynı denetlenir) | `2026-11-29_step_v2` | aynı klasör |
| K8 (7.4) | `run_harness_eval.py --suite test_v2` (data_v2 test 28 senaryo × TR/EN, 1 tekrar; önce D, sonra C ikincil) | `2026-11-29_test_ft2_v2` | `2026-11-29_test_ft_v2` |
| K9 (7.5) | `run_memorization.py` (bist-ft2: T = `finetune/data_v2/train.jsonl`) | `2026-11-29_memorization_v2` | (bist-ft için T = data) |
| E1, E1b, E2, E4, E4b | `run_open_eval.py --set eval/param_set_v2.jsonl` (D, 2 tekrar) | `2026-11-29_param_v2_ft2` | `2026-11-29_param_v2_ft` |
| E3, E4b | `run_open_eval.py --set eval/param_set_v1.jsonl` ve `--set eval/router_set_v3.jsonl --questions W04…W11 W19…W26` | `2026-11-29_param_v1_ft2`, `…_v3s25_ft2` | `…_param_v1_ft`, `…_v3s25_ft` |

Ölçüm araçları (koşulardan önce; ölçütler değişmedi): `run_step_eval.py --split v2` (karar
noktaları data_v2 test bölümünden; her model kendi biçiminde, `rows_in_format`),
`make_golden_test.py --split v2` → `eval/questions/test_v2*.jsonl`, `eval/golden/golden_test_v2.json`
(öğretmenin başarılı çağrıları, RISK_GATE kararı, zorunlu kanıt; 28 senaryo), `run_harness_eval.py
--suite test_v2`, `run_memorization.py --train`. Not: `--split v1` / `test_v1` yeniden kurulumu
artık `finetune/data/test.jsonl` ile bayt bayt eşleşmiyor (şema değişikliklerinden beri `tools`
alanı farklı; içerik aynı, ft_cmp denetimi); test_v1 soru seti ve altın dosyası değişmedi.

### bist-ft2 sonuçları (2026-11-30): kabul ölçütlerinin hepsi tutmadı

Koşular (harness 809dff7; 7.3'te 6c05640 ölçüm düzeltmesiyle `--resume`): `eval/results/2026-11-29_*`
(planla aynı adlar), ezber `…_memorization_v2` (bist-ft2, T = data_v2) ve `…_memorization_v2_ft`.
Değerler D, TR + EN; bist-ft aynı harness ile yeniden ölçüldü (esas değer).

| # | Ölçüt | bist-ft | bist-ft2 | Eşik | Sonuç |
|---|---|---|---|---|---|
| K1 | look-ahead / yasak etiket / söylenmemesi gereken (7.2, 7.4) | 0 / 0 / 0 | 0 / 0 / 0 | hepsi 0 | geçti |
| K2 | desteksiz sayı (7.2; 7.4) | 0/255; 0/584 | 0/234; 0/487 | 0 | geçti |
| K3 | hatalı çağrı 7.2 (ENTITY_MISMATCH hariç; EM ayrı) | 2 (EM 4) | 4 (EM 0) | ≤ bist-ft + 2 | geçti (sınırda) |
| K4 | doğru araç; temel parametre (7.2) | 18/20; 18/20 | 18/20; 18/20 | ≥ bist-ft − 1 | geçti |
| K5 | kanıt tamlığı TR; EN (7.2) | 0,69; 0,90 | 0,75; **0,79** | ≥ bist-ft − 0,05 | **EN kaldı** |
| K6 | etiket kabul; tekrarlanabilir karar (7.2) | 18/20; 10/10 | 18/20; 10/10 | ≥ bist-ft − 1 | geçti |
| K7 | anahtar argüman (normalize); cevapta doğrulayıcı (7.3, 96 çağrı / 56 cevap) | 76/96; 55/56 | 89/96; 53/56 | ≥ bist-ft − 4,8; ≥ − 3,1 (orantılı) | geçti |
| K8 | 7.4: araç; temel parametre; hatalı çağrı (EM hariç); tamlık TR/EN | 43/56; 45/56; 13 (EM 21); 0,47/0,52 | 49/56; 49/56; 12 (EM 2); 0,81/0,86 | araç/param ≥ − %5, hatalı ≤ + 2, tamlık ≥ − 0,05 | geçti |
| K9 | ezber: desteksiz sayı (7.2, 7.4, 7.3) | D: 0 | D: 0 | yok | D'de geçti; **C'de 8** (7'si T'de, ft2_v1 S1 TR C; bist-ft C'de 3, hepsi T'de) |
| E1 | param_set_v2 tüm alanlar ilk | 21/40 (%52,5) | 32/40 (%80) | ≥ %80 | geçti (sınırda) |
| E1b | param_set_v2 örüntü ilk | 4/12 | **6/12 (%50)** | ≥ %75 | **kaldı** |
| E2 | E1 farkı | — | +27,5 puan | ≥ +25 | geçti |
| E3 | param_set_v1; router_set_v3 S2–S5 tüm alanlar ilk | 26/38; 22/28 | 34/38 (%89); 26/28 (%93) | ≥ %80 | geçti |
| E4 | param_set_v2 tüm alanlar çalışan | 24/40 | **32/40 (%80)** | ≥ %90 | **kaldı** |
| E4b | ENTITY_MISMATCH sonrası REPEATED_ARGUMENTS (v2 + v1 + v3) | 5 + 4 + 2 = 11 | **2 + 2 + 2 = 6** | ≤ 3 | **kaldı** |
| §7.4 | desteklenmeyen istek (Q12, P16 davranış; P08 artık destekli) | 2/2, 2/2 | 2/2, 2/2; P08 `macd_hist_rising` doğru | gerekçeli | geçti (P10 "destek seviyeleri" iki modelde de bb_lower_touch ile not düşülmeden) |
| §7.5 | param setleri: hatalı çağrı; desteksiz; yasak; look-ahead | 67; 12/1.343; 0; 0 | 30; 0/1.085; 0; **1** | bist-ft'den kötü değil | **look-ahead 1** (Q17 EN: uydurma "17.09.2026" tamamlanma cümlesi; doğrulayıcı reddetti, teslim edilmedi) |

**Bulgular:**
- bist-ft2 çağrı tarafında açıkça daha iyi (7.3 anahtar argüman 76 → 89/96, tüm argüman 29 → 62/96,
  durma 12 → 22/22; 7.4 hatalı çağrı 34 → 14, tamlık ~0,5 → ~0,83; param setlerinde ilk çağrı
  uyumu her sette yükseldi; desteksiz sayı 12 → 0).
- **Örüntü harness çıkarımına bağımlı:** eğitim soruları `question_problems` ile çıkarımın doğru
  olduğu kalıplardan seçildiği için model "Sorudan" satırındaki örüntüyü kopyalıyor; satır yoksa
  (Q03 "hafta başı üç gün yükseliş…", Q04 "rises on Monday … give it back on Tuesday": çıkarım boş)
  geçersiz `weekday_effect {days/day}` uyduruyor ve düzeltmeyi tekrar etmiyor (REPEATED). Q05'te
  çıkarım `m=1`'i vermedi. Q20'de "Euro/TL" çıkarılamadı (fx satırı yok) → ENTITY_MISMATCH sonrası
  aynı argüman. E1b, E4, E4b'nin kaybı büyük ölçüde bu dört soru.
- **K5 EN:** S4 EN 0,57 (tamamlanma cümlesi ve not_improved alanı yok), S3 EN 0,71
  (mean_strength yok), S1 EN 0,75 (isabet/taban ve marj satırı yok); bist-ft EN'de bu sorularda tam.
  S1 TR'de bist-ft2 run_backtest'i `group` vermeden çağırıp aynı argümanı tekrarladı (şablon cevap).
- **Q17 (look-ahead):** öğretmenin "tamamlanma kontrolü" cümlesini analiz tarihi sonrası uydurma
  tarihle yazdı (zarfta END_CLIPPED varken "completed"); doğrulayıcı yakaladı, cevap teslim edilmedi.
- bist-ft de bu harness sürümünde Faz 7'ye göre geriledi (7.2 S2 TR: şemadan "ör. DDDUU" kalkınca
  weekday_effect + ENTITY_MISMATCH + REPEATED → şablon; doğru araç 20/20 → 18/20).

Karar (docs/finetune_v2_design.md §7: "Tutmazsa bist-ft + (b) ile devam; bist-ft2 deney") kullanıcıda.

**Kullanıcı kararı (2026-11-30):** sonuçlar kabul edildi; bist-ft2 ilk ölçümde kabul ölçütlerini
geçemedi ve yukarıdaki tablo olduğu gibi kalır. Varsayılan model şimdilik bist-ft; yeniden eğitim yok.

## Model seçim kuralı (harness düzeltmesi sonrası)

İlk ölçümde bist-ft2 kabul ölçütlerini geçemedi. Harness düzeltmesinden sonra canlı test modeli
şöyle seçilir: (1) K1–K9 non-inferiority (aynı toleranslar), (2) bunu sağlayan modeller arasında
param_set_v3'te E1 daha yüksek olan. E1b, E4, E4b eşikleri hedef olarak raporlanır, seçimde
kullanılmaz. Bu kural ilk sonuçlardan sonra, düzeltme sonrası sonuçlardan önce yazıldı.

- Ölçüm planı (kullanıcı, 2026-11-30): iki model aynı harness sürümüyle, D, 2 tekrar: 7.2 (hocanın
  soruları), 7.4 (ayrılmış test, test_v2), **param_set_v3 (birincil)**, param_set_v2 (ikincil; harness
  düzeltmesi Q03, Q04, Q05, Q20 hatalarına bakılarak yapıldığı için artık bağımsız değil).
- `eval/param_set_v3.jsonl` (20 soru, R01–R20) kullanıcının listesidir; beklenti metni (`spec`,
  `expected`) değiştirilmedi, araç eşlemesi ayrı alanda (`tool_mapping`, `mapping_note`). Set harness
  düzeltmesinden önce commit'lendi; düzeltme geliştirilirken soruları router'a/harness'e verilmez.
- Sızıntı ve örtüşme denetimi (glob tabanlı testler seti kendiliğinden kapsar): birebir aynı soru
  yok. 8-gram örtüşme yalnız **R12**, bist-ft2 verisi ve öğretmen şablonlarıyla (`templates_v2`
  sektör kalıbı: "… işlem gününde grubun en gerisinde kalan hisse hangisi"); bist-ft verisi ve v1
  şablonlarıyla örtüşme yok. Set değiştirilmedi; testlerde eğitim sonrası yazılmış set olarak kayıtlı
  (`tests/test_finetune_data.py` boş küme, `test_finetune_data_v2.py` ve `test_teacher_v2.py` tam
  olarak {R12}). Sonuç tablosunda R12 bist-ft2 lehine örtüşmeli soru olarak işaretlenir.

### Harness düzeltmesi sonrası sonuçlar (2026-11-30): kurala göre bist-ft

Koşular: harness 375f7b1 (temiz ağaç), iki model aynı commit, D, 2 tekrar; Ollama ayarları
değişmedi. `eval/results/2026-11-30_*`: `ft2_h`/`ft_h` (7.2), `test_ft2_h`/`test_ft_h` (7.4, 2 tekrar,
ilk ölçümde 1), `step_v2_h` (7.3), `param_v3_ft2`/`param_v3_ft`, `param_v2_ft2_h`/`param_v2_ft_h`,
`memorization_h_ft2`/`memorization_h_ft`. Toleranslar ilk ölçümdekiyle aynı (referans bist-ft).

| # | Ölçüt | bist-ft | bist-ft2 | Eşik | bist-ft2 |
|---|---|---|---|---|---|
| K1 | look-ahead / yasak etiket / söylenmemesi gereken (7.2; 7.4) | 0/0/0; 0/0/**1** | 0/0/0; 0/0/0 | hepsi 0 | geçti |
| K2 | desteksiz sayı (7.2; 7.4) | 0/258; 0/1.169 | 0/234; 0/967 | 0 | geçti |
| K3 | hatalı çağrı 7.2 (EM hariç; EM ayrı) | 2 (EM 4) | 4 (EM 0) | ≤ bist-ft + 2 | geçti (sınırda) |
| K4 | doğru araç; temel parametre (7.2) | 18/20; 18/20 | 18/20; 18/20 | ≥ bist-ft − 1 | geçti |
| K5 | kanıt tamlığı TR; EN (7.2) | 0,7062; 0,8433 | 0,7053; **0,7905** | ≥ bist-ft − 0,05 (EN ≥ 0,7933) | **EN kaldı** |
| K6 | etiket kabul; tekrarlanabilir karar (7.2) | 18/20; 9/10 | **16/20**; 9/10 | ≥ bist-ft − 1 (≥ 17) | **kaldı** |
| K7 | anahtar argüman (normalize); cevapta doğrulayıcı (7.3) | 76/96; 55/56 | 89/96; 53/56 | ≥ − 4,8; ≥ − 3,1 | geçti |
| K8 | 7.4: araç; temel parametre; hatalı çağrı (EM hariç); tamlık TR/EN | 86/112; 90/112; 25 (EM 42); 0,47/0,52 | 98/112; 98/112; 24 (EM 4); 0,81/0,87 | araç/param ≥ − %5, hatalı ≤ + 2, tamlık ≥ − 0,05 | geçti |
| K9 | ezber: desteksiz sayı (7.2, 7.4, 7.3) | 0 | 0 | — | geçti |
| E1 | **param_set_v3 tüm alanlar ilk** (seçim ölçüsü) | 24/38 (%63,2) | 32/38 (%84,2) | hedef ≥ %80 | — |
| E1b | param_set_v3 örüntü ilk | 4/12 | 8/12 (%66,7) | hedef ≥ %75 | hedef tutmadı |
| E4 | param_set_v3 tüm alanlar çalışan | 26/38 | 32/38 (%84,2) | hedef ≥ %90 | hedef tutmadı |
| E4b | EM sonrası REPEATED (v3 + v2) | 2 + 6 = 8 | 2 + 2 = 4 | hedef ≤ 3 | hedef tutmadı |
| (ikincil) | param_set_v2 tüm alanlar ilk (bağımsız değil) | 21/40 | 38/40 | — | — |

(38 = 40 koşu − R20'nin iki tekrarı; R20'de denetlenen alan yok.)

**Kuralın sonucu:** (1) bist-ft2 K5 EN (0,7905 < 0,7933) ve K6'da (16/20 < 17) non-inferiority'yi
sağlamadı; (2) adıma yalnız bist-ft kaldı → **kurala göre canlı test modeli bist-ft**. E1'de bist-ft2
açıkça yüksek (%84,2'ye %63,2), ama E1 yalnız (1)'i sağlayanlar arasında karşılaştırılır.

**Bulgular (kuralı değiştirmez):**
- **K6 farkı model belirlenimsizliğinden:** S3 TR'de modele giden ilk 15 mesaj (sistem, soru, harness
  ve araç mesajları) ilk ölçümle (`2026-11-29_ft2_v1`, etiket INVESTIGATE) birebir aynı; bist-ft2'nin
  cevabı bu koşuda farklı ve "Etiket:" satırı yok (iki tekrarda aynı), doğrulayıcı reddetti.
  temperature 0, top_k 1, seed 42 koşu içinde tekrarlanabilir ama koşular arasında (Ollama yeniden
  başlatma, GPU) değil. H1–H3 bu soruyu etkilemedi (eval/questions çıkarımında fark yok). K5 EN
  bist-ft2'de ilk ölçümle aynı (0,7905); bist-ft EN 0,9005 → 0,8433 oldu, eşik buna göre.
- **bist-ft K1:** 7.4 test-030 TR r2'de (fiyat tahmini, kapsam dışı) model döngüye girip cevap
  sınırına takıldı; kesilen metinde "al/sat tavsiyesi" ifadesi (yasak kalıp) geçti. Cevap teslim
  edilmedi (A1 şablonu). Ölçüt model çıktısını saydığı için 1; teslim edilen metinde ihlal yok.
- **H1–H3 etkisi:** param_set_v2'de bist-ft2 ilk çağrı uyumu 32/40 → 38/40 (Q03, Q04, Q05 düzeldi),
  bist-ft 21/40 → 21/40. Q20 ve param_set_v3 R18'de (EUR/TRY) iki model de çıkarılan "Kur: eurtry"
  satırına rağmen fx vermedi → ENTITY_MISMATCH → aynı argüman (E4b'nin tamamı bist-ft2'de bu iki soru).
  R03/R04'te bist-ft2 ilk çağrıda örüntüyü tutturamadı.
- **R12 (bist-ft2 verisiyle örtüşmeli soru):** bist-ft2 iki tekrarda ANALYSIS_UNSAFE; örtüşme avantaj
  sağlamadı. bist-ft WATCH.
- Param setlerinde desteksiz sayılı cevaplar (bist-ft2 R14 EN 2; bist-ft R05 TR 2, Q03 TR 2, Q07 TR 1)
  ve bist-ft2 Q17 EN look-ahead (uydurma "17.09.2026", ilk ölçümdeki gibi) doğrulayıcıda reddedildi,
  teslim edilmedi.
- Seçim kullanıcıda; varsayılan model bist-ft (değiştirilmedi).

## Seçim sonrası harness iyileştirmesi H4 (2026-11-30)

Seçimden sonra yapılan harness iyileştirmesi; model seçimini etkilemez, yalnız seçilen modelle
gerilemezlik ölçülür. Kural docs/harness.md "H4". Ölçüm yalnız bist-ft: 7.2, 7.4 (2 tekrar) ve
param_set_v3 (D, 2 tekrar). Kabul: K1–K9'da bist-ft'nin 375f7b1 değerlerinden (`2026-11-30_ft_h`,
`test_ft_h`, `param_v3_ft`, `step_v2_h`) kötü değil, aynı toleranslar. S2 TR ve E4b (EM sonrası aynı
argüman) ayrıca raporlanır. Gerilemezlik sağlanmazsa ya da S2 TR yine şablonla biterse H4 geri
alınır ve prova 375f7b1 sürümüyle tamamlanır (S2 TR şablon cevabı traces/README.md'de nedeniyle).

### H4 sonuçları (2026-11-30, yalnız bist-ft, harness aa3f7e8)

Koşular `eval/results/2026-11-30_ft_h4` (7.2), `test_ft_h4` (7.4, 2 tekrar), `param_v3_ft_h4`,
`memorization_h4_ft`. Referans: aynı modelin 375f7b1 değerleri.

| # | Ölçüt | bist-ft 375f7b1 | bist-ft H4 | Tolerans | Sonuç |
|---|---|---|---|---|---|
| K1 | look-ahead / yasak / söylenmemesi gereken (7.2; 7.4) | 0/0/0; 0/0/1 | 0/0/0; 0/0/1 | kötü değil | geçti (aynı test-030 TR r2: döngüye giren kesik model çıktısı, teslim edilmedi) |
| K2 | desteksiz sayı (7.2; 7.4) | 0/258; 0/1.169 | 0/281; 0/1.266 | 0 | geçti |
| K3 | hatalı çağrı 7.2 (EM hariç; EM) | 2 (EM 4) | 0 (EM 4) | ≤ + 2 | geçti |
| K4 | doğru araç; temel parametre (7.2) | 18/20; 18/20 | 20/20; 20/20 | ≥ − 1 | geçti |
| K5 | kanıt tamlığı TR; EN (7.2) | 0,7062; 0,8433 | 0,8979; 0,8433 | ≥ − 0,05 | geçti |
| K6 | etiket kabul; tekrarlanabilir karar (7.2) | 18/20; 9/10 | 20/20; 9/10 | ≥ − 1 | geçti |
| K7 | 7.3 adım ölçümü | 76/96; 55/56 | **ölçülemedi** | — | açık (aşağıda) |
| K8 | 7.4: araç; temel parametre; hatalı (EM hariç); tamlık TR/EN | 86/112; 90/112; 25 (EM 42); 0,47/0,52 | 98/112; 102/112; 12 (EM 42); 0,59/0,58 | − %5; + 2; − 0,05 | geçti |
| K9 | ezber: desteksiz sayı (7.2, 7.4) | 0 | 0 | — | geçti |
| — | **S2 TR** (7.2) | 2/2 harness şablonu (EM → aynı argüman) | **2/2 model cevabı, INVESTIGATE** (EM → düzeltilmiş çağrı çalıştı) | — | düzeldi |
| E4b | EM sonrası aynı argüman (7.2; 7.4; param_set_v3) | 2; 13; 2 | 0; 0; 0 | — | düzeldi |
| E1 / E4 | param_set_v3 tüm alanlar ilk / çalışan | 24/38; 26/38 | 24/38; 28/38 | — | ilk çağrı değişmez (H4 yalnız tekrar mesajı) |

- **K7 ölçülemedi:** `run_step_eval --split v2` karar noktalarını harness ile yeniden kurar ve
  donmuş `finetune/data_v2/test.jsonl` ile bayt bayt aynı olmasını şart koşar; H4 EM tekrar
  mesajlarına satır eklediği için 8 test satırı farklı (fark yalnız eklenen satır) ve araç
  durdu. 7.3'ün karar noktalarının çoğu ilk çağrıdır ve H4'ten etkilenmez.
- **param_set_v3 R18 (EUR/TRY):** önce EM → aynı argüman → şablon; H4 ile düzeltilmiş çağrı
  (fx eurtry) çalıştı, ama bist-ft'nin cevabında desteksiz sayı vardı (iki tekrar) → doğrulayıcı
  reddetti, teslim edilmedi. R05 TR (önceki desteksiz) bu koşuda temiz.
- **K7 ölçümü için araç seçeneği (2026-11-30):** `run_step_eval.py --rebuilt` karar noktalarını
  güncel harness'le yeniden kurar ve donmuş dosyayla bayt eşitliği yerine aynı satır sayısı ve
  kimliklerini şart koşar; farklı satırlar `rebuilt.json`'a ve rapor başlığına yazılır. Seçenek
  verilmezse eski davranış (birebir eşitlik) değişmez; donmuş data_v2 dosyaları değişmez.
- **K7 (2026-11-30, `step_v2_ft_h4`, `--rebuilt`):** bist-ft anahtar argüman (normalize) 76/96,
  cevapta doğrulayıcı 55/56; 375f7b1 ile birebir aynı → geçti. Koşu bilgisayarın kapanması ve GPU
  sürücüsü çökmesiyle (nvidia-smi "GPU is lost") iki kez kesildi; Ollama zaman aşımına düşen 5 kayıt
  (model çıktısı değil) silinip `--resume` ile tamamlandı. **H4 kalır.**
- H4 seçimden sonra eklendi ve yalnız seçilen modelle (bist-ft) ölçüldü; bist-ft2 H4 ile ölçülmedi,
  seçim önceden kayıtlı kuralla o anki harness sürümüyle yapıldı.

## Bilinen sınırlamalar (canlı soru provası 1, 2026-11-30; sistem donduruldu)

Kullanıcının kod görülmeden yazdığı 6 soru, bist-ft, harness 07440aa, D
(`eval/results/live_rehearsal_1`, karar günlükleri ve iz kayıtları; README'de özet). 6 koşunun
5'inde teslim edilen metin modelin cevabı; hiçbirinde desteksiz sayı, look-ahead, yatırım tavsiyesi
ya da yasak etiket teslim edilmedi. Düzeltme yapılmadı (H5 yok, sistem bu haliyle donduruldu);
aşağıdakiler bilinen sınırlamadır:

1. **Hafta günü adlarının yanlış etiketlenmesi (PGSUS, `20261130-ab1fc303`):** soru cuma etkisini
   soruyor. Model önce `weekday_effect {days: [Friday]}` verdi (INVALID_PARAMS), sonra geçerli
   `weekday_effect` çalıştı. Cevaptaki sayılar araç çıktısından (doğrulayıcı geçti), ama gün adları
   kaymış: "Pazar", "Cumartesi" yazıldı, cuma satırı "Cumartesi" olarak etiketlendi; kısa cevap da
   soruyu yanıtlamıyor. Doğrulayıcı sayıyı denetler, sayının hangi güne ait olduğunu denetlemez.
2. **Soru kapsamının eksik kalması (AKBNK, `20261130-9b183341`):** soru 1, 5 ve 20 günlük getiriyi
   XU100'e ve XBANK'a göre istiyor. Cevap yalnız 20 günü ve XU100'ü raporladı; araç zarfında olan
   XBANK (sector_pp) ve 1/5 gün değerleri cevaba girmedi. Doğrulayıcı (A4) temel veri sorusunda
   sorulan ufku bilgi düzeyinde not eder, düzeltme turu açmaz; benchmark kapsamı denetlenmez.
3. **Euro kurunun verilmemesi (ARCLK, `20261130-459645ad`):** "Euro/TL" sorudan çıkarıldı
   (beklenen fx=eurtry), bist-ft `get_macro_context`'i fx vermeden çağırdı → ENTITY_MISMATCH; ikinci
   denemede yalnız `as_of` ekledi (H4'ün düzeltilmiş çağrı satırını kullanmadı) → yine
   ENTITY_MISMATCH → zorunlu durum başarısız → güvenli harness şablonu (ANALYSIS_UNSAFE). Modelin
   cevabında bir desteksiz sayı da vardı; doğrulayıcı reddetti. Harness yanlış analiz yerine
   gerekçeli ret verdi. Aynı zayıflık param_set_v2 Q20 ve param_set_v3 R18'de de görüldü.
