# Kanıt paketi (`build_evidence_bundle`)

Kod: `src/bist/tools/core/evidence.py` (saf fonksiyon). Sayı ayrıştırıcı:
`src/bist/tools/core/numbers.py` (eval sadakat ölçüsüyle ortak).

## PDF karşılığı

- §22 "MCP Tool Architecture": `build_evidence_bundle`, girdi "analysis id", çıktı "full and
  committed evidence sets".
- §23 harness durumu `BUILD_EVIDENCE`.
- §33: "Evidence Builder separates observed context from committed evidence."

PDF bunu MCP araç tablosunda listeliyor. Ancak girdisi bir analiz (oturum) kimliğidir ve oturum
deposu Faz 4 harness'iyle gelir. Bu yüzden şimdilik kayıt defterinde değildir: oturum deposu
olmadan her çağrıda hata döndüren bir araç, geçici bir çözüm olurdu.

## Fonksiyon

`build_evidence_bundle(envelopes, answer, allowed_text="")`

| Bölüm | İçerik |
|---|---|
| `full` | Kullanılan her zarfın üst verisi: araç, sürüm, `as_of`, parametreler, veri penceresi, kaynaklar ve SHA-256, uyarılar, gate |
| `committed` | Cevaptaki her sayı (`token`) ve eşleştiği zarf alanları: zarf sırası, araç, JSON yolu (`result.relation.beat_tests[0].beat_rate_pct`, `warnings[2].message_tr` …), değer |
| `summary` | Araçlar, sayı sayısı, desteklenen sayı, **desteksiz sayılar** (`unsupported`), en ağır gate, uyarı kodları |

Kurallar eval sadakat ölçüsüyle aynıdır:
- Türkçe ve İngilizce sayı biçimleri tanınır; tarihler ve liste numaraları sayı sayılmaz.
- Tolerans son basamağın yarısıdır (`%91,1` → 91,06 eşleşir).
- İşaret yok sayılır ("−%6,93 uzaklık" ile "%6,93 aşağıda" aynı sayıdır).
- Soru ve istemde geçen sayılar kanıt gerektirmez.
- Zarfın tamamına bakılır; uyarı metninden alıntılanan sayı ("en az 20 önerilir") desteklidir.

Sınırlama: eşleşme değer düzeyindedir. Sayının doğru alanla anlatıldığını (ör. "18 dokunuşun
18'i") denetlemez. Bu Faz 4 doğrulayıcısının işidir ve `committed` bu denetimin girdisidir.

## Faz 4 planı

1. Harness her oturuma bir `analysis_id` verir. Modele gösterilen zarflar ve tam zarflar
   karar günlüğüne yazılır.
2. Yalnız `analysis_id` alan ince bir araç `build_evidence_bundle(analysis_id)` kaydedilir. Araç
   oturumun zarflarını ve son cevabı depodan alıp bu fonksiyonu çağırır.
3. Kayıt defterine `model_visible=False` bayrağı eklenir. Araç MCP listesinde
   (`to_mcp_tools`) yer alır, modelin Ollama listesinde (`to_ollama_tools`) yer almaz. Paketi
   harness kurar; model çağırmaz. Şema bütçesine etkisi yoktur (modele açık olsaydı ~88 token).
4. Doğrulayıcı `summary.unsupported` boş değilse cevabı reddeder veya düzeltme ister.
   `committed` ile sayı–alan uyumunu denetler.

## Testler

- `tests/test_tools_evidence.py`: alan eşlemesi, tolerans, soru sayıları, kayıt defteri dışında
  olduğu.
- base_v1'in 16 koşusunda paketin desteksiz sayıları eval sadakatiyle aynıdır.
- `tests/test_eval_metrics.py::test_rescoring_base_v1_reproduces_stored_numbers`: ayrıştırıcı
  taşındıktan sonra kayıtlı sadakat ve kural sonuçları birebir yeniden üretilir.
