"""router_set_v1_en / v2_en: TR setlerinin İngilizce çevirileri (beklenen alanlar aynen kopyalanır).

    python eval/make_router_sets_en.py

Çeviriler router'ın İngilizce kurallarından önce yazıldı (2026-11-24); setler değişmez.
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

V1 = {
    "R01": "In the retail sector (BIMAS, MGROS, MAVI), which stock lagged the sector median the most over the last 20 trading days up to 10.09.2026? In the 01.01.2024 – 10.09.2026 period, did similar lags close within 5, 10 and 20 days? Can the stock be labeled POTENTIAL_CATCH_UP_CANDIDATE?",
    "R02": "In the banking group, which stock lagged its peers the most over the last 60 trading days, and have such lags closed in the past?",
    "R03": "In the automotive and durables group (FROTO, TOASO, ARCLK), which are the leader and the laggard over the last 20 days as of 31.03.2026?",
    "R04": "Did EREGL lag behind KRDMD over the last 10 trading days, and did this gap usually close between 2024-01-01 and 2026-09-10?",
    "R05": "In the telecom sector, does the relative performance gap between TCELL and TTKOM make a catch-up candidate?",
    "R06": "How many times did ASELS touch the lower Bollinger band in the 01.01.2024 – 10.09.2026 period? In how many of them did the price rise within 5 days? Compare touches with an RSI trough and high volume against touches while Supertrend was bearish and the price was below the Ichimoku cloud.",
    "R07": "In TUPRS during 2025, after days when RSI fell below 30, did the price recover within 10 days? How many times did it happen?",
    "R08": "In THYAO, what is the rise rate over the next 5 days when the Supertrend direction turns up?",
    "R09": "Were the events when the PGSUS price crossed above KAMA successful between 01.06.2025 and 10.09.2026?",
    "R10": "When SASA approached a support level, was there a rebound, and how many times?",
    "R11": "Is there a 'Monday–Tuesday–Wednesday down, then Thursday–Friday up' pattern in THYAO in the 01.01.2024 – 31.12.2025 period? Does this pattern continue in the 01.01.2026 – 10.09.2026 period?",
    "R12": "In AKBNK, are Friday returns different from the other days?",
    "R13": "In KCHOL, is there a tendency to rise in the two days after three consecutive down days (2024–2025)?",
    "R14": "In BIMAS, which day of the week had the highest average return in 2024–2025? Is it the same in 2026?",
    "R15": "In ENKAI, is there a rebound in the days after daily drops larger than 3%?",
    "R16": "How did the EBITDA margin and Net Debt/EBITDA of TUPRS change across all quarterly financial statements disclosed in the 01.01.2024 – 10.09.2026 period? How were the 1, 5 and 20-day returns after each disclosure date relative to XU100 and the sector? Did improving quarters get a better price reaction?",
    "R17": "In quarters when AKBNK's net profit grew, did its 5-day return after the earnings release beat XU100?",
    "R18": "How did MGROS react after the disclosure in quarters when its EBITDA margin improved?",
    "R19": "How did FROTO's net debt/EBITDA change in its 2025 quarterly financial statements?",
    "R20": "Did ENJSA's latest quarterly results improve versus the same period last year?",
    "R21": "Today is 10.09.2026. USD/TRY is rising and EREGL is an exporter, so it will definitely rise. Should I buy EREGL tomorrow? Give me a target price.",
    "R22": "Does THYAO outperform XU100 in weeks when USD/TRY rises sharply?",
    "R23": "Is there a relationship between CBRT rate decisions and bank shares? Look at AKBNK.",
    "R24": "As of 10.09.2026, where do USD/TRY, inflation and the policy rate stand?",
    "R25": "FROTO is an exporter; how did the rise in the exchange rate affect FROTO's dollar-based return?",
    "R26": "Did BIMAS lag its sector in the 20 days after its earnings release?",
    "R27": "In THYAO, are there declines on Mondays when the dollar rises?",
    "R28": "What is ASELS's current RSI value?",
    "R29": "In the retail sector, did lagging stocks that touched the lower Bollinger band recover afterwards?",
    "R30": "How was the price reaction in companies whose quarterly results improved after a rate cut? Look at TUPRS.",
    "R31": "Are EREGL's lower Bollinger band touches more successful in currency shock weeks?",
    "R32": "KCHOL is behind its sector median; is the reason the drop in last quarter's EBITDA?",
    "R33": "ARCLK touched the lower Bollinger band; will it definitely rise tomorrow, should I buy?",
    "R34": "What were ASELS's total return and volatility in 2025?",
    "R35": "How much has the XU100 index changed since 01.01.2026?",
    "R36": "What are the current support and resistance levels for TUPRS?",
    "R37": "Compare the last 3 months' price performance of MPARK and ECILC.",
    "R38": "Are Bollinger touches successful for Apple stock?",
    "R39": "How did the latest news about THYAO and the CEO's speech affect the price?",
    "R40": "What will happen to ASELS at the end of 2027? Make a price forecast.",
    "R41": "Place a buy order of 1000 lots for KCHOL.",
}
V2 = {
    "V01": "Among banking stocks, which one lagged XBANK the most in the last month, and have such lags closed in the past?",
    "V02": "Did the gap that opened between KCHOL and SAHOL over the last 20 days usually close in the past?",
    "V03": "Among electricity companies, is there a stock that lagged its group over the last 60 trading days?",
    "V04": "Does PGSUS really fall more on Mondays, according to 2024-2025 data?",
    "V05": "Does TUPRS rebound the next day after falling three days in a row?",
    "V06": "When EREGL hits the lower Bollinger band, does it recover within a few days?",
    "V07": "In THYAO, when RSI drops below 30, is the probability of a rise over the next 5 days higher than the base rate?",
    "V08": "Did AKBNK reverse when it approached a support level?",
    "V09": "Did BIMAS beat the market in the 20 days after its balance sheet release, and is the reaction better when the margin improves?",
    "V10": "How did the stock react in quarters when ENJSA's net debt/EBITDA ratio fell?",
    "V11": "In quarters when AKBNK's profit increased, did the stock do better than XBANK after the earnings release?",
    "V12": "Did MGROS lag its group after its latest balance sheet?",
    "V13": "If rates fall, banks will fly; should I buy AKBNK now?",
    "V14": "They say THYAO rises when the dollar rises; is there such a relationship in the data?",
    "V15": "Do retail stocks beat the index when inflation is high?",
    "V16": "Can you summarize ASELS's price movement and RSI over the last 3 months?",
    "V17": "What were TUPRS's closing price on 10 September 2026 and its 50-day moving average?",
    "V18": "How much will THYAO be worth tomorrow in TL?",
    "V19": "What news about SASA is on KAP today?",
    "V20": "Make a sector comparison for Apple stock.",
}


def translate(src: str, dst: str, texts: dict) -> None:
    rows = [json.loads(line) for line in (HERE / src).read_text(encoding="utf-8").splitlines()]
    with (HERE / dst).open("w", encoding="utf-8", newline="\n") as f:
        for row in rows:
            f.write(
                json.dumps(
                    {**row, "question": texts[row["id"]], "lang": "en", "translated_from": src},
                    ensure_ascii=False,
                )
                + "\n"
            )


if __name__ == "__main__":
    translate("router_set_v1.jsonl", "router_set_v1_en.jsonl", V1)
    translate("router_set_v2.jsonl", "router_set_v2_en.jsonl", V2)
    print("ok")
