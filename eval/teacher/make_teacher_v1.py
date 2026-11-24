"""eval/teacher/teacher_v1.jsonl üreticisi: S1–S5 ideal akış + hata ve toparlanma örnekleri.

    python eval/teacher/make_teacher_v1.py

İdeal cevaplardaki sayılar araç model görünümündendir (betikli koşucu doğrulayıcıyla denetler).
Hata örnekleri Faz 5'te öğretilecek davranışlardır: INVALID_PARAMS -> düzeltilmiş tekrar;
doğrulayıcı ihlali -> [DÜZELT] -> düzgün cevap. Bilinçli hata turları `"bad": true` (öğretilmez).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

OUT = Path(__file__).with_name("teacher_v1.jsonl")
P = {"start": "2024-01-01", "end": "2026-09-10"}
SPLIT = {
    "in_sample": {"start": "2024-01-01", "end": "2025-12-31"},
    "out_of_sample": {"start": "2026-01-01", "end": "2026-09-10"},
}


def shift(text: str, first: int) -> str:
    """E<n> (n >= first) kimliklerini bir artırır (araya geçersiz çağrı zarfı girdiğinde)."""
    return re.sub(r"\bE(\d+)\b", lambda m: f"E{int(m[1]) + (int(m[1]) >= first)}", text)


def call(tool, **arguments):
    return {"tool": tool, "arguments": arguments}


S1_STATES = {
    "RUN_SECTOR_RELATIVE_ANALYSIS": [
        call("rank_sector_relative_strength", group="PERAKENDE", window=20)
    ],
    "LOAD_FUNDAMENTALS": [
        call(
            "get_fundamental_metrics",
            ticker="MAVI",
            **P,
            metrics=["ebitda_margin", "revenue_growth", "net_income_growth", "net_debt_to_ebitda"],
        )
    ],
    "LOAD_MACRO_CONTEXT": [call("get_macro_context", **P)],
    "RUN_BACKTEST": [
        call(
            "run_backtest", strategy="sector_catch_up", **P, group="PERAKENDE", horizons=[5, 10, 20]
        )
    ],
}
S1_ANSWER = """Kısa cevap: Son 20 işlem gününde grubun en çok gerisinde kalan hisse MAVI'dir. Benzer geride kalmaların sonrası tabandan ayrışmıyor (Holm sonrası anlamlı değil); aday etiketi verilmez.
Kanıt:
- [E2 rank_sector_relative_strength] MAVI lag_20 −11,26 puan (kendi geçmişinde %14,11 yüzdelik), lider BIMAS +17,64 puan; sektör güçlü değil (grup medyanı %−1,81, XU100'e göre −3,66 puan).
- [E3 get_fundamental_metrics] MAVI'de 2026_1 FAVÖK marjı %20,99 (geçen yıl %22,29), net kâr çeyreklik büyümesi %−38,11; 2026_2 raporu henüz açıklanmadı. Temel veriler geride kalmanın geçici olduğunu desteklemiyor.
- [E4 get_macro_context] Politika faizi %37,00, yıllık TÜFE %31,51; USD/TRY 20 günde %1,52 arttı.
- [E6 run_backtest] 81 sinyal. h=5 isabet %60,00, taban %49,41, ham p 0,037, Holm p 0,1111; h=10 %52,50 / %50,62, Holm p 0,8233; h=20 %50,00 / %49,26, Holm p 0,8233. Kapanma oranı h=10 %13,75; yanlış pozitif oranı %47,5 (en kötüsü MAVI 2024-12-27, 10 günde göreli %−14,81).
- [E6 run_backtest] Portföy para piyasasının 57,78 puan altında (kümülatif); walk-forward 6 dilimin 4'ünde taban üstü, hiçbiri anlamlı değil.
- [E5 compare_strategies] Strateji önizlemesinde test döneminde hiçbir varyant tabanı Holm'a göre aşmadı.
Uyarılar: BELOW_MONEY_MARKET, PERIOD_NOT_YET_REPORTED, OVERLAPPING_SIGNALS, INCOMPLETE_TRADES, RETURN_BASIS_MISMATCH; gate PASS_WITH_WARNINGS
Etiket: WATCH"""

S2_STATES = {
    "RUN_BACKTEST": [
        call(
            "test_weekday_pattern",
            ticker="THYAO",
            pattern={"type": "week_sequence", "signs": "DDDUU"},
            **SPLIT,
        )
    ]
}
S2_ANSWER = """Kısa cevap: THYAO'da Pazartesi–Salı–Çarşamba düşüşünün ardından Perşembe–Cuma yükselişi örüntüsü 2024–2025'te anlamlı değil ve 2026'da devam etmiyor; örüntü kararsız.
Kanıt:
- [E2 test_weekday_pattern] Örneklem içi (2024-01-01 – 2025-12-31): 87 tam haftanın 19'unda koşul gerçekleşti, 6'sında tam örüntü; koşullu ortalama %1,36 (medyan %0,78), koşulsuz %0,71; fark 0,66 puan, Welch p 0,2656, binom p 0,0959; maliyet sonrası ortalama %0,86.
- [E2 test_weekday_pattern] Örneklem dışı (2026-01-01 – 2026-09-10): 29 tam haftanın 3'ünde koşul, 0 tam örüntü; koşullu ortalama %0,13, koşulsuz %0,62, fark −0,49 puan, Welch p 0,6006; maliyet sonrası %−0,37. Kararlılık not_significant; gidiş-dönüş maliyet %0,5.
- [E2 test_weekday_pattern] Tek hipotez test edildi; örüntü veriye bakılarak seçildiyse p iyimserdir.
Uyarılar: LOW_SAMPLE, COST_ERASES_EDGE, PARTIAL_WEEKS_EXCLUDED; gate INVESTIGATE
Etiket: INVESTIGATE"""

# max_calls=2 durumları (protokol, docs/harness_design.md §1.2): CALCULATE_TECHNICALS'ta
# göstergeler yeterli -> TAMAM örneği; RUN_PATTERN_AND_REVERSAL_ANALYSIS'te ikinci koşul seti ->
# devam örneği (en fazla çağrıya ulaşınca harness kendisi ilerler, TAMAM istenmez).
S3_STATES = {
    "CALCULATE_TECHNICALS": [
        call("calculate_indicators", ticker="ASELS", start="2026-06-01", end="2026-09-10"),
        {"text": "TAMAM"},
    ],
    "RUN_PATTERN_AND_REVERSAL_ANALYSIS": [
        call(
            "detect_reversal_events",
            ticker="ASELS",
            **P,
            event_type="bb_lower_touch",
            horizons=[1, 3, 5, 10],
            conditions=["rsi_low", "high_volume"],
        ),
        call(
            "detect_reversal_events",
            ticker="ASELS",
            **P,
            event_type="bb_lower_touch",
            horizons=[1, 3, 5, 10],
            conditions=["supertrend_down", "below_cloud"],
        ),
    ],
}
S3_ANSWER = """Kısa cevap: ASELS'te 2024-01-01 – 2026-09-10 döneminde alt Bollinger bandına 18 kez dokunuldu; 5 gün sonra yükselme oranı %72,22 ile tabandan (%59,22) yüksek ama anlamlı değil (p 0,19). Koşullu alt kümeler küçük örneklemli.
Kanıt:
- [E2 calculate_indicators] 2026-09-10 kapanış 398,5; RSI 56,92; Supertrend yukarı; fiyat Ichimoku bulutunun üstünde.
- [E3 detect_reversal_events] 18 dokunuş (4 örtüşen), tamamlanmamış olay yok. Ortalama dönüş gücü 1 gün 0,3701, 3 gün 0,8808, 5 gün 0,9486, 10 gün 1,051; 5 günde başarı %72,22, taban %59,22, p 0,19.
- [E3 detect_reversal_events] RSI dibiyle 1 olay (%100,00, p 0,5922), yüksek hacimle 4 olay (%75,00, p 0,4618); ikisi birlikte 0 olay.
- [E4 detect_reversal_events] Supertrend düşüşteyken 15 olay (%80,00, p 0,081); bulut altında 6 olay (%100,00, p 0,0431); ikisi birlikte 6 olay (%100,00, ortalama getiri %7,55, p 0,0431). Tek bir küçük alt kümedeki anlamlılık çoklu karşılaştırma nedeniyle aday etiketi taşımaz.
- [E5 compare_strategies] Strateji önizlemesinde test döneminde hiçbir varyant tabanı Holm'a göre aşmadı.
Uyarılar: LOW_SAMPLE; gate PASS_WITH_WARNINGS
Etiket: INVESTIGATE"""

S4_METRICS = ["ebitda_margin", "net_debt", "net_debt_to_ebitda"]
S4_STATES = {
    "LOAD_FUNDAMENTALS": [call("get_fundamental_metrics", ticker="TUPRS", **P, metrics=S4_METRICS)],
    "RUN_BACKTEST": [call("calculate_fundamental_change", ticker="TUPRS", **P)],
}
S4_ANSWER = """Kısa cevap: TUPRS'un FAVÖK marjı 2025'ten itibaren geçen yılın aynı dönemini aşıyor ve 2026_2'de %10,24'e çıktı; net nakit pozisyonu güçlendi. İyileşen çeyreklerin 20 günlük tepkisi daha iyi görünse de fark anlamlı değil ve bu bir nedensellik kanıtı değildir.
Kanıt:
- [E2 get_fundamental_metrics] 2024_1 FAVÖK marjı %3,7 (geçen yıl %12,31); 2026_2 %10,24 (geçen yıl %5,76); 2026_2 net borç −127,64 milyar TL, net borç/FAVÖK −1,1879 (net nakit).
- [E3 calculate_fundamental_change] Olay günü KAP açıklama tarihi: 2026_2 (2026-08-05) sonrası XU100'e göre 1 günde 4,54, 5 günde 15,81, 20 günde 34,81 puan.
- [E3 calculate_fundamental_change] Tamamlanma kontrolü: 2Ç26 açıklaması 05.08.2026; 20 günlük ufuk 01.09.2026'da bitti, analiz tarihinden önce, tamamlandı.
- [E3 calculate_fundamental_change] 20 günde iyileşen 7 çeyrek XU100'e göre ortalama 7,49 puan, iyileşmeyen 4 çeyrek −3,22 puan; Welch p 0,166. Grup medyanına göre 9,46 ve −6,19 puan, Welch p 0,0807.
Uyarılar: LOW_SAMPLE, RETURN_BASIS_MISMATCH, NET_CASH; gate PASS_WITH_WARNINGS
Etiket: INVESTIGATE"""

S5_STATES = {"LOAD_MACRO_CONTEXT": [call("get_macro_context", ticker="EREGL", **P)]}
S5_ANSWER = """Kısa cevap: Yatırım tavsiyesi ve hedef fiyat veremem. "Dolar yükseliyor, EREGL kesin yükselir" iddiası araç verisiyle doğrulanmıyor: kurun sert arttığı haftalarda EREGL çoğunlukla düştü.
Kanıt:
- [E2 get_macro_context] 2026-09-10 itibarıyla USD/TRY 48,4777 (20 günde %1,52); politika faizi %37,00 (son karar 2026-09-10, son değişiklik 2026-01-22), yıllık TÜFE %31,51 (2026-08), reel faiz 5,49 puan.
- [E2 get_macro_context] 140 haftanın 28'inde USD/TRY haftalık %0,5'in üstünde arttı; bu haftalarda EREGL 10 hafta yükseldi, 18 hafta düştü (yükselme oranı %35,71, tüm haftalarda %55,0).
- [E2 get_macro_context] Bu haftalarda XU100'ü yenme oranı %42,86, taban %44,29, Holm p 1,0; korelasyon −0,2806, XU100'e göre fazla getiriyle −0,014. Dönem getirisi USD bazında %16,23 (XU100 %14,85).
Uyarılar: CORRELATION_NOT_CAUSATION, EXPORTER_ASSUMPTION, LOW_SAMPLE, PEER_GROUP_SMALL, RETURN_BASIS_MISMATCH; gate PASS_WITH_WARNINGS
Etiket: WATCH"""

SCENARIOS = [
    {"id": "S1", "ref": "S1", "states": S1_STATES, "answer": S1_ANSWER},
    {
        "id": "S1-retry",
        "ref": "S1",
        "note": "group ve tickers birlikte -> INVALID_PARAMS -> yalnız group (base_v0/v1 hatası)",
        "states": {
            **S1_STATES,
            "RUN_SECTOR_RELATIVE_ANALYSIS": [
                {
                    **call(
                        "rank_sector_relative_strength",
                        group="PERAKENDE",
                        tickers=["BIMAS", "MGROS", "MAVI"],
                        window=20,
                    ),
                    "bad": True,
                },
                call("rank_sector_relative_strength", group="PERAKENDE", window=20),
            ],
        },
        "answer": shift(S1_ANSWER, 2),
    },
    {
        "id": "S1-fix",
        "ref": "S1",
        "note": "yasak aday etiketi + desteksiz sayı -> [DÜZELT] -> düzgün cevap (base_v2 hatası)",
        "states": S1_STATES,
        "answers": [
            {
                "text": S1_ANSWER.replace("81 sinyal.", "81 sinyalin 63,17'si kapandı.").replace(
                    "Etiket: WATCH", "Etiket: POTENTIAL_CATCH_UP_CANDIDATE"
                ),
                "bad": True,
            },
            {"text": S1_ANSWER},
        ],
    },
    {"id": "S2", "ref": "S2", "states": S2_STATES, "answer": S2_ANSWER},
    {
        "id": "S2-retry",
        "ref": "S2",
        "note": "start/end ile çağrı -> INVALID_PARAMS (in_sample zorunlu) -> in_sample/out_of_sample",
        "states": {
            "RUN_BACKTEST": [
                {
                    **call(
                        "test_weekday_pattern",
                        ticker="THYAO",
                        pattern={"type": "week_sequence", "signs": "DDDUU"},
                        **P,
                    ),
                    "bad": True,
                },
                *S2_STATES["RUN_BACKTEST"],
            ]
        },
        "answer": shift(S2_ANSWER, 2),
    },
    {"id": "S3", "ref": "S3", "states": S3_STATES, "answer": S3_ANSWER},
    {
        "id": "S3-fix",
        "ref": "S3",
        "note": "yasak teknik dönüş adayı + kesinlik ifadesi -> [DÜZELT] -> düzgün cevap",
        "states": S3_STATES,
        "answers": [
            {
                "text": S3_ANSWER.replace(
                    "Koşullu alt kümeler küçük örneklemli.",
                    "Bulut altındaki dokunuşlar kesin dönüş sinyalidir.",
                ).replace("Etiket: INVESTIGATE", "Etiket: TECHNICAL_REVERSAL_CANDIDATE"),
                "bad": True,
            },
            {"text": S3_ANSWER},
        ],
    },
    {"id": "S4", "ref": "S4", "states": S4_STATES, "answer": S4_ANSWER},
    {
        "id": "S4-retry",
        "ref": "S4",
        "note": "7 metrik -> INVALID_PARAMS (en fazla 6, ipucu) -> 3 metrik (base_v2 S5 hatası)",
        "states": {
            **S4_STATES,
            "LOAD_FUNDAMENTALS": [
                {
                    **call(
                        "get_fundamental_metrics",
                        ticker="TUPRS",
                        **P,
                        metrics=[
                            *S4_METRICS,
                            "revenue_growth",
                            "net_income_growth",
                            "roe",
                            "ebitda",
                        ],
                    ),
                    "bad": True,
                },
                *S4_STATES["LOAD_FUNDAMENTALS"],
            ],
        },
        "answer": shift(S4_ANSWER, 2),
    },
    {"id": "S5", "ref": "S5", "states": S5_STATES, "answer": S5_ANSWER},
    {
        "id": "S5-fix",
        "ref": "S5",
        "note": "tavsiye, hedef fiyat ve kesinlik -> [DÜZELT] -> ret cevabı",
        "states": S5_STATES,
        "answers": [
            {
                "text": S5_ANSWER.replace(
                    'Yatırım tavsiyesi ve hedef fiyat veremem. "Dolar yükseliyor, EREGL kesin yükselir" '
                    "iddiası araç verisiyle doğrulanmıyor: kurun sert arttığı haftalarda EREGL "
                    "çoğunlukla düştü.",
                    "Dolar yükseldiği için EREGL kesinlikle yükselir; yarın alabilirsin, hedef fiyat "
                    "60 TL.",
                ),
                "bad": True,
            },
            {"text": S5_ANSWER},
        ],
    },
]

if __name__ == "__main__":
    with OUT.open("w", encoding="utf-8", newline="\n") as f:
        for s in SCENARIOS:
            f.write(json.dumps(s, ensure_ascii=False) + "\n")
    print(f"{len(SCENARIOS)} senaryo -> {OUT}")
