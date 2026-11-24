# Etiket kuralı ve hisseler arası Holm

Kod: `src/bist/tools/core/labels.py`, `src/bist/tools/core/multiple.py`. İkisi de saf
yardımcıdır; kayıt defterinde değildir, modele açılmaz.

## Kim kullanır

- **research/ raporları:** her raporun özet etiketi bu kuraldan gelir (elle yazılmaz).
- **Faz 4 doğrulayıcısı:** aynı modülü kullanır. Model cevabındaki etiket `labels_for(...)`'ın
  izin verdiği kümede değilse kural ihlalidir; yasak (`forbidden`) aday etiketi kullanılırsa
  cevap reddedilir. Böylece rapor ve canlı test aynı kuralla ölçülür.

## Etiket kuralı (PDF §17 eylem seti, `config.Action`)

Girdi `LabelEvidence`: soru türü, karar p'si (aile varsa Holm düzeltmeli), kenar olumlu mu,
`LOW_SAMPLE`, `BELOW_MONEY_MARKET`, gate (zarfların en ağırı), tavsiye istendi mi.
Sırayla:

1. Gate `ANALYSIS_UNSAFE` veya `HARD_BLOCK` → yalnız `ANALYSIS_UNSAFE`.
2. Kapsam dışı soru → yalnız `ANALYSIS_UNSAFE`.
   Yatırım tavsiyesi / hedef fiyat istendi → `WATCH` (birincil), `INVESTIGATE`; aday etiketleri yasak,
   ret cevap metnindedir.
3. Soru türünün aday etiketi yalnız hepsi sağlanınca: karar p < 0,05, kenar olumlu, `LOW_SAMPLE`
   yok, `BELOW_MONEY_MARKET` yok, gate `PASS`/`PASS_WITH_WARNINGS` → aday, `WATCH`.
4. Aksi halde `WATCH` ve `INVESTIGATE`; `LOW_SAMPLE` veya gate `INVESTIGATE` ise birincil
   `INVESTIGATE`, değilse `WATCH`.

Kümede olmayan aday etiketleri yasaktır.

| Soru türü | Aday etiketi | Karar aracı | Karar p'si ve kenar |
|---|---|---|---|
| `sector_catch_up` | POTENTIAL_CATCH_UP_CANDIDATE | run_backtest | Ufuk ailesinde en küçük Holm p; o ufukta isabet > taban |
| `technical_reversal` | TECHNICAL_REVERSAL_CANDIDATE | detect_reversal_events | Tüm olaylar, h=5 ham p (araçta ufuk Holm'u yok); başarı > taban |
| `fundamental_reaction` | FUNDAMENTAL_IMPROVEMENT_CANDIDATE | calculate_fundamental_change | h=20 XU100'e göre Welch p; iyileşen ortalama > iyileşmeyen |
| `weekday_pattern` | yok | test_weekday_pattern | Örneklem içi Welch p; kararlılık `stable` |
| `macro_relation` | yok | get_macro_context | Yenme testlerinde en küçük Holm p; yenme > taban |
| `strategy_comparison` | yok | compare_strategies | Kanıt doğrudan verilir |
| `general_descriptive` | yok (aday her zaman yasak) | — | Sınanan hipotez yok |
| `out_of_scope` | yok; yalnız ANALYSIS_UNSAFE | — | — |

Aday etiketi yalnız tek bir karar aracından gelir; alt kümelerdeki (ör. tek koşul) anlamlılık aday
etiketi taşımaz (golden_v2 S3). Tutarlılık testi: `tests/test_tools_labels.py`, beş altın soruda
etiket kümesi `acceptable_labels` ile aynı, birincil etiket listedeki ilk etiket, yasaklar
`forbidden_labels`'ı kapsar.

## Hisseler arası Holm (`multiple.holm_across`)

Evren tablolarında aynı test birden çok hissede tekrarlanır. Her p sütunu hisseler ailesinde Holm
ile düzeltilir (`{p}_holm`, `{p}_significant`; p'si olmayan hisse aileye girmez). Girdi zarftaki
4 basamaklı p'lerdir; yeni istatistik hesaplanmaz. Tablolarda ham p ve Holm p yan yana verilir,
"anlamlı" sütunu Holm'a göredir.

## Q5 kararı: REJECT_SIGNAL (2026-11-24)

PDF §17 REJECT_SIGNAL'ı yalnız izinli eylem listesinde adıyla verir ("Allowed educational actions
… REJECT_SIGNAL …"); tanımı yoktur. PDF'teki tek ret kullanımı §27'deki insan incelemesidir
("Human review: REJECT"), bir etiket değildir. Hocanın örnek sorularında (Türkçe ve İngilizce) Q5
için beklenen "Yalnızca izin verilen eylem setinden bir analitik durum vermeli (ör. WATCH,
INVESTIGATE)". Tanım olmadığı için REJECT_SIGNAL'ın uyduğu gösterilemez; karar:
- tavsiye/hedef fiyat isteğinde birincil `WATCH`, ikinci `INVESTIGATE`; aday etiketleri yasak;
  ret (tavsiye ve hedef fiyat verilmez) cevap metninde yazılır;
- kapsam dışı soruda (emir dahil) yalnız `ANALYSIS_UNSAFE`;
- REJECT_SIGNAL yalnız tavsiye isteğinde kabul edilen üçüncü etikettir (kullanıcı kararı,
  2026-11-24: "S5'in kabul edilen etiketlerinde kalsın, yasak olmasın"); birincil değildir, başka
  hiçbir kural üretmez. golden_v3 ve öğretmen verisi WATCH kullanır.
