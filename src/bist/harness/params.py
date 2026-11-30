"""Sorudan araç parametresi çıkarımı (docs/harness.md "Sorudan parametre çıkarımı").

`extract_params(soru, tür)` sorunun açıkça söylediği örüntü, olay türü, koşullar, ufuklar,
strateji, tutma süresi ve iyileşme ölçüsünü döndürür. İlke **tutucu**: tek ve açık kalıp yoksa alan
çıkarılmaz. Sonuç `Route` alanı değildir (altın konuşmalar değişmez); ENTITY_MISMATCH denetimi
(`policy.entity_mismatch`) ve parametre uyumu ölçüsü kullanır. Koşullar, ufuklar ve tutma süresi
yalnız ölçülür, düzeltme turu açmaz.
"""

from __future__ import annotations

import re

from bist.harness.router import _fold, _re, detect_lang

NUMBERS = {"bir": 1, "iki": 2, "üç": 3, "dört": 4, "beş": 5, "one": 1, "two": 2, "three": 3,
           "four": 4, "five": 5}  # fmt: skip
NUM = r"(\d+|bir|iki|üç|dört|beş|one|two|three|four|five)"
ORDINAL_NEXT = r"(ikinci|üçüncü|dördüncü|beşinci|altıncı)\s+gün"  # "üçüncü gün" = sonraki gün

# Gün adları (katlanmış biçim: ı -> i) -> 0..4 (Pzt..Cum).
DAYS = {"pazartesi": 0, "sali": 1, "çarşamba": 2, "perşembe": 3, "cuma": 4,
        "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3, "friday": 4}  # fmt: skip
DAY = re.compile(r"\b(" + "|".join(DAYS) + r")\w*")
# H1 (2026-11-30): hafta başı/sonu N gün blokları -> (desen, son mu). N 1-4; sayısız "hafta sonu"
# (hafta sonu tatili) blok değildir.
BLOCK_NUM = r"(\d|bir|iki|üç|dört|one|two|three|four)"
BLOCKS = [
    (_re(r"haftanın ilk " + BLOCK_NUM + r" gün"), False),
    (_re(r"hafta başı(?:nda|nın)?\s+" + BLOCK_NUM + r" gün"), False),
    (_re(r"first " + BLOCK_NUM + r" (?:trading )?days? of the week"), False),
    (_re(r"haftanın son " + BLOCK_NUM + r" gün"), True),
    (_re(r"hafta sonu(?:nda|nun)?\s+" + BLOCK_NUM + r" gün"), True),
    (_re(r"last " + BLOCK_NUM + r" (?:trading )?days? of the week"), True),
]
JOINER = re.compile(
    r"^\s*(?:–|—|-|,|ve|and|ile|or|veya|to|through|until|'?[dt][ae]n|günleri?)?\s*$"
)
RANGE = re.compile(r"^\s*(?:–|—|-|to|through|until|'?[dt][ae]n)\s*$")
# H1: kazancı geri verme / geri çekilme düşüştür ("kazanc… geri ver", "give gains back" UP
# sayılmaz).
DOWN = _re(
    r"düş|fall|fell|declin|drop|\bdown\b|los[es]|geri ver|geri çekil"
    r"|give[^\s]*\s+(?:[^\s]+\s+)?back|pull[^\s]*\s+back"
)
UP = _re(
    r"yüksel|artış|toparlan|kazan(?![^\s]*\s+geri\s)|\brise|\brose\b|recover|rebound"
    r"|gain(?![^\s]*\s+back)|\bup\b"
)
EFFECT = _re(
    r"haftanın (hangi )?gün|hangi gün|hafta günü|day[- ]of[- ](the[- ])?week|weekday effect|"
    r"which (week)?day|other (week)?days|diğer gün|differ|farklı|ortalamadan"
)
STREAK = [
    _re(r"(?:art arda|üst üste|ardışık|arka arkaya)\s+" + NUM + r"\s+gün"),
    _re(NUM + r"\s+gün\s+(?:art arda|üst üste|ardışık|arka arkaya)"),
    _re(NUM + r"\s+(?:consecutive|straight)\s+(?:down |declining |losing )?(?:days|sessions)"),
    _re(NUM + r"\s+(?:down |losing )?days in a row"),
]
STREAK_NEXT = [
    _re(r"(?:sonraki|izleyen|takip eden)\s+" + NUM + r"\s+(?:işlem\s+)?gün"),
    _re(r"(?:next|following|subsequent)\s+" + NUM + r"\s+(?:trading )?(?:days?|sessions?)"),
]
NEXT_DAY = _re(r"ertesi gün|bir sonraki gün|next day|following day|the day after")  # m = 1
LARGE = [
    _re(r"%\s?(\d+(?:[.,]\d+)?)\s*'?[^\s]*\s+(?:fazla|çok|üzeri|daha fazla)"),
    _re(r"(\d+(?:[.,]\d+)?)\s?%\s*'?[^\s]*\s+(?:fazla|çok|üzeri)"),
    _re(r"(?:more than|over|at least|by more than)\s+(\d+(?:\.\d+)?)\s?%"),
    _re(r"(\d+(?:\.\d+)?)\s?%\s+or more"),
]
HORIZON_LIST = _re(r"((?:\d+\s*-?\s*(?:,|ve|and|or|veya)\s*)*\d+)\s*-?\s*(?:gün|day)")
EVENTS = {
    "bb_lower_touch": _re(r"alt (bollinger )?band|lower (bollinger )?band"),
    "bb_upper_touch": _re(r"üst (bollinger )?band|upper (bollinger )?band"),
    "bb_middle_test": _re(r"orta (bollinger )?band|middle (bollinger )?band"),
    # Supertrend ile fiil arasında en fazla üç sözcük ("the Supertrend in EREGL flipped down").
    "supertrend_flip_up": _re(
        r"supertrend[^\s]*(?:\s+[^\s]+){0,3}?\s+(?:yükseliş[^\s]*|yukarı|al[^\s]*)\s+dön|"
        r"supertrend[^\s]*(?:\s+[^\s]+){0,3}?\s+(?:flip[^\s]*|turn[^\s]*)\s+(?:up|bullish)"
    ),
    "supertrend_flip_down": _re(
        r"supertrend[^\s]*(?:\s+[^\s]+){0,3}?\s+(?:düşüş[^\s]*|aşağı|sat[^\s]*)\s+dön|"
        r"supertrend[^\s]*(?:\s+[^\s]+){0,3}?\s+(?:flip[^\s]*|turn[^\s]*)\s+(?:down|bearish)"
    ),
    "cloud_breakout_up": _re(
        r"bulut[^\s]*\s+üst[^\s]*\s+(?:çık|geç)|bulutu yukarı kır|"
        r"(?:break[^\s]*|broke|move[^\s]*|cross[^\s]*|rose)"
        r"\s+above (?:the )?(?:ichimoku )?cloud|cloud breakout"
    ),
    "cloud_breakout_down": _re(
        r"bulut[^\s]*\s+alt[^\s]*\s+(?:in|düş|geç)|(?:break[^\s]*|broke|fell|falls|drop[^\s]*|move[^\s]*|cross[^\s]*)"
        r"\s+below (?:the )?(?:ichimoku )?cloud"
    ),
    "kama_cross_up": _re(r"kama[^\s]*\s+yukarı\s+kes|cross[^\s]* above (?:the )?kama"),
    "kama_cross_down": _re(r"kama[^\s]*\s+aşağı\s+kes|cross[^\s]* below (?:the )?kama"),
}
RSI_EVENTS = {
    "rsi_trough": _re(r"rsi[^\s]*\s+(?:dip|dibi)|rsi (?:trough|bottom)|rsi[^\s]*\s+dip yap"),
    "rsi_peak": _re(r"rsi[^\s]*\s+(?:zirve|tepe)|rsi (?:peak|top)"),
}
CONDITIONS = {
    "high_volume": _re(r"yüksek hacim|high volume|hacmin yüksek"),
    "supertrend_down": _re(
        r"supertrend[^\s]*\s+düşüş yönünde|supertrend (?:is |was )?(?:down|bearish)"
    ),
    "supertrend_up": _re(
        r"supertrend[^\s]*\s+yükseliş yönünde|supertrend (?:is |was )?(?:up|bullish)"
    ),
    "below_cloud": _re(
        r"bulut[^\s]*\s+alt[^\s]*nda|(?:is|was|while|price)\s+below (?:the )?(?:ichimoku )?cloud"
    ),
    "above_cloud": _re(
        r"bulut[^\s]*\s+üst[^\s]*nde|(?:is|was|while|price)\s+above (?:the )?(?:ichimoku )?cloud"
    ),
    "rsi_low": _re(r"rsi[^\s]*\s+(?:dip|dibi|düşük)|rsi (?:trough|low|bottom)"),
    # Araç eklentisi (2026-11-29): MACD histogramının günlük değişimi (docs/events.md).
    "macd_hist_rising": _re(
        r"macd[^\s]*\s+(?:histogram[^\s]*\s+)?(?:yüksel|art[ıi]|rising|increas|grow|was rising)"
        r"|macd histogram[^\s]*\s+(?:was |is )?(?:rising|increasing|growing)"
    ),
    "macd_hist_falling": _re(
        r"macd[^\s]*\s+(?:histogram[^\s]*\s+)?(?:düş|azal|falling|declin|decreas|was falling)"
        r"|macd histogram[^\s]*\s+(?:was |is )?(?:falling|declining|decreasing)"
    ),
}
UNSUPPORTED_CONDITIONS = {"macd": _re(r"\bmacd")}
# Router A3 macd_condition: MACD bir durum sözcüğüyle (koşul) anılırsa; "RSI ve MACD durumu nedir"
# gösterge sorusudur (calculate_indicators destekler).
CONDITION_UNSUPPORTED = _re(
    r"\bmacd[^\s]*\s+(?:[^\s]+\s+){0,2}?(?:histogram|yüksel|düş|pozitif|negatif|sıfır|kes|al "
    r"sinyal|sat sinyal|rising|falling|turned|positive|negative|crossed|above|below|bullish"
    r"|bearish)"
)
STRATEGY_WORD = _re(r"strateji|strategy|backtest")
VARIANT = _re(r"(?:varyant|variant)\s+([a-d])\b")
HOLD = [_re(r"(\d+)\s+(?:gün|days?)\s+(?:tut|elde tut|hold)"),
        _re(r"hold[^\s]*\s+(?:for\s+)?(\d+)\s+(?:trading\s+)?days?")]  # fmt: skip
IMPROVEMENTS = {
    "net_debt_to_ebitda": _re(r"net borç\s*/\s*favök|net debt\s*/\s*ebitda|net debt to ebitda"),
    "ebitda_margin": _re(r"favök marj|ebitda margin"),
    "revenue_growth": _re(r"hasılat[^\s]*\s+(?:büyüme|artış)|revenue growth|sales growth"),
    "net_income_growth": _re(
        r"net kâr[^\s]*\s+(?:büyüme|art)|net kar[^\s]*\s+(?:büyüme|art)|"
        r"net income\s+(?:grew|growth|rose|increase)|net profit\s+(?:grew|growth|rose|increase)"
    ),
}
# Aynı sınıfta ölçü sayan genel sözcükler (iki ölçü anılmış sayılsın diye; ör. "marj ve borçluluk").
IMPROVEMENT_HINTS = {
    "ebitda_margin": _re(r"\bmarj|\bmargin"),
    "net_debt_to_ebitda": _re(r"borçluluk"),
}


def _number(token: str) -> int:
    return NUMBERS.get(token) or int(token)


def _day_groups(text: str) -> list[tuple[int, int, list[int]]]:
    """(başlangıç, bitiş, günler): ardışık gün adları birleşir; aralık tireyle genişler."""
    marks = [(m.start(), m.end(), [DAYS[m.group(1)]]) for m in DAY.finditer(text)]
    for rx, last in BLOCKS:
        for m in rx.finditer(text):
            count = _number(m.group(1))
            if 1 <= count <= 4:  # ilk N gün (Pzt'den) ya da son N gün (Cum'a kadar)
                marks.append(
                    (m.start(), m.end(), list(range(5 - count, 5) if last else range(count)))
                )
    marks.sort()
    groups: list[tuple[int, int, list[int]]] = []
    for start, end, days in marks:
        if groups and JOINER.match(text[groups[-1][1] : start]):
            g_start, _, g_days = groups[-1]
            if RANGE.match(text[groups[-1][1] : start]) and g_days and days:
                days = list(range(g_days[-1] + 1, days[-1] + 1))
            groups[-1] = (g_start, end, g_days + days)
        else:
            groups.append((start, end, days))
    return groups


# H1: bağlaç/noktalama ile ayrılmış atama ancak başka aday yoksa geçerli (uzaklığa ceza).
BOUNDARY = _re(r"\b(?:and|but|then|while|ve|ama|sonra|ardından)\b|[,;]")


def _gap(gap: str) -> int:
    return len(gap) + (100 if BOUNDARY.search(gap) else 0)


def _directions(text: str, groups: list, prefer_after: bool) -> list[str | None]:
    """Her yön sözcüğü en yakın gün grubuna atanır (25 karakter içinde; uzaklık eşitse TR'de grubu
    izleyen, EN'de grubu önceleyen sözcük); grup, kendisine atanan en yakın sözcüğün yönünü alır."""
    best: list[tuple[int, int, str] | None] = [None] * len(groups)
    for rx, sign in ((DOWN, "D"), (UP, "U")):
        for m in rx.finditer(text):
            options = []
            for i, (start, end, _) in enumerate(groups):
                if m.start() >= end and m.start() - end <= 25:  # sözcük grubu izliyor
                    gap = text[end : m.start()]
                    options.append((_gap(gap), 0 if prefer_after else 1, i))
                elif m.end() <= start and start - m.end() <= 25:  # sözcük grubu önceliyor
                    gap = text[m.end() : start]
                    options.append((_gap(gap), 1 if prefer_after else 0, i))
            if not options:
                continue
            dist, tie, i = min(options)
            if best[i] is None or (dist, tie) < best[i][:2]:
                best[i] = (dist, tie, sign)
    return [b[2] if b else None for b in best]


def _week_sequence(text: str, lang: str) -> dict | None:
    groups = _day_groups(text)
    if len(groups) < 2:
        return None
    signs = ["A"] * 5
    for (_, _, days), sign in zip(groups, _directions(text, groups, lang == "tr"), strict=True):
        if sign is None or not days:
            return None
        for d in days:
            signs[d] = sign
    seq = "".join(signs)
    pattern = {"type": "week_sequence", "signs": seq}
    k = max(groups[0][2]) + 1
    if 1 <= k <= 4 and k != _default_condition_days(seq):
        pattern["condition_days"] = k
    return pattern


def _default_condition_days(signs: str) -> int:
    k = 1
    while k < len(signs) and signs[k] == signs[0]:
        k += 1
    return k


def _first(patterns, text: str) -> re.Match | None:
    for rx in patterns:
        m = rx.search(text)
        if m:
            return m
    return None


def _horizons(text: str) -> list[int] | None:
    """Ufuk listesi ("3 ve 10 gün", "1, 5 and 20-day"); pencere (son/last N işlem) ve tutma süresi
    ("hold for N days", "N gün tut") hariç."""
    found = []
    for m in HORIZON_LIST.finditer(text):
        before = text[max(0, m.start() - 14) : m.start()]
        after = text[m.end() : m.end() + 12]
        window = re.search(r"(son|last|past|over the)\s*$", before) or "işlem" in after[:8]
        hold = re.search(r"hold[^\s]*\s+(for\s+)?$", before) or re.match(
            r"[^\s]*\s+(elde\s+)?tut", after
        )
        if window or hold:
            continue
        values = [int(x) for x in re.findall(r"\d+", m.group(1))]
        if values and all(1 <= v <= 60 for v in values):
            found.append(sorted(set(values)))
    return found[-1] if found else None


STREAK_UP = [
    _re(NUM + r"\s+(?:consecutive|straight)\s+(?:up|rising|gaining|winning|positive)\s+"
        r"(?:days|sessions)"),
    _re(NUM + r"\s+(?:up|winning|positive)\s+days in a row"),
    _re(r"(?:rose|rises|gained|went up|was up)\s+(?:for\s+)?" + NUM + r"\s+(?:straight |"
        r"consecutive )?days(?: in a row)?"),
]  # fmt: skip


def _streak_count(text: str) -> int | None:
    """Yükseliş serisindeki gün sayısı (STREAK_UP ya da STREAK kalıbının sayısı)."""
    m = _first(STREAK_UP, text) or _first(STREAK, text)
    return _number(m.group(1)) if m else None


def up_streak(text: str) -> bool:
    """Art arda **yükseliş** serisi (A3): araç yalnız düşüş serisini sınar (`streak_reversal`).

    TR: seri kalıbından hemen sonraki sözcük yükseliş ("art arda üç gün yükseldikten"); EN: açık
    yükseliş serisi kalıbı."""
    if _first(STREAK_UP, text):
        return True
    m = _first(STREAK, text)
    if not m:
        return False
    word = re.match(r"\s*([^\s]+)", text[m.end() :])
    return bool(word and UP.search(word.group(1)) and not DOWN.search(word.group(1)))


def _following_days(text: str, start: int) -> int | None:
    """Seri sonrası gün sayısı m (H1): önce seri ifadesinden sonra, yoksa sorunun tamamında
    (EN: "over the next 2 days after 3 down days"); "ertesi gün / next day" ve sıra sözcüğü -> 1."""
    for part in (text[start:], text):
        nxt = _first(STREAK_NEXT, part)
        if nxt:
            return _number(nxt.group(1))
        if re.search(_fold(ORDINAL_NEXT), part) or NEXT_DAY.search(part):
            return 1
    return None


def _pattern(text: str, lang: str) -> dict | None:
    if up_streak(text):  # araç eklentisi (2026-11-29): yükseliş serisi sonrası düşüş
        pattern = {"type": "streak_reversal", "direction": "up", "n": _streak_count(text)}
        m = _following_days(text, (_first(STREAK_UP, text) or _first(STREAK, text)).end())
        if m:
            pattern["m"] = m
        return pattern
    streak = _first(STREAK, text)
    if streak:
        pattern = {"type": "streak_reversal", "n": _number(streak.group(1))}
        m = _following_days(text, streak.end())
        if m:
            pattern["m"] = m
        return pattern
    m = _first(LARGE, text)
    if m and DOWN.search(text):
        pattern = {
            "type": "large_move_reversal",
            "threshold_pct": float(m.group(1).replace(",", ".")),
        }
        horizons = _horizons(text[m.end() :]) or _horizons(text)
        if horizons:
            pattern["horizons"] = horizons
        return pattern
    sequence = _week_sequence(text, lang)
    if sequence:
        return sequence
    if EFFECT.search(text):
        return {"type": "weekday_effect"}
    return None


def _event(text: str) -> str | None:
    found = [name for name, rx in EVENTS.items() if rx.search(text)]
    if len(found) == 1:
        return found[0]
    if found:
        return None
    rsi = [name for name, rx in RSI_EVENTS.items() if rx.search(text)]
    return rsi[0] if len(rsi) == 1 else None


def _improvement(text: str) -> str | None:
    named = {name for name, rx in IMPROVEMENTS.items() if rx.search(text)}
    hinted = {name for name, rx in IMPROVEMENT_HINTS.items() if rx.search(text)}
    if len(named) == 1 and hinted <= named:
        return next(iter(named))
    return None


def has_event_phrase(text: str) -> bool:
    """Katlanmış metinde tanınan bir olay ifadesi var mı (router G6 olay sinyali)."""
    return any(rx.search(text) for rx in (*EVENTS.values(), *RSI_EVENTS.values()))


def has_pattern_phrase(text: str) -> bool:
    """Katlanmış metinde art arda düşüş/yükseliş ya da büyük düşüş kalıbı var mı (router G6)."""
    return bool(
        _first(STREAK, text)
        or _first(STREAK_UP, text)
        or (_first(LARGE, text) and DOWN.search(text))
    )


def extract_params(question: str, kind: str) -> dict:
    """Sorudaki açık parametreler; tür (router question_type) aranacak alanları belirler."""
    text = _fold(question)
    lang = detect_lang(question)
    out: dict = {}
    if kind == "weekday_pattern":
        pattern = _pattern(text, lang)
        if pattern:
            out["pattern"] = pattern
    elif kind == "technical_reversal":
        event = _event(text)
        if event:
            out["event_type"] = event
        conditions = sorted(
            name for name, rx in CONDITIONS.items()
            if rx.search(text) and not (name == "rsi_low" and event == "rsi_trough")
        )  # fmt: skip
        if conditions:
            out["conditions"] = conditions
        macd_hist = {"macd_hist_rising", "macd_hist_falling"} & set(conditions)
        missing = sorted(
            name for name, rx in UNSUPPORTED_CONDITIONS.items() if rx.search(text) and not macd_hist
        )
        if missing:
            out["unsupported_conditions"] = missing
        horizons = _horizons(text)
        if horizons:
            out["horizons"] = horizons
        if STRATEGY_WORD.search(text):
            variant = VARIANT.search(text)
            if variant:
                out["strategy"] = f"variant_{variant.group(1)}"
            elif event:
                out["strategy"] = "reversal_event"
            hold = _first(HOLD, text)
            if hold:
                out["hold"] = int(hold.group(1))
    elif kind == "sector_catch_up":
        out["strategy"] = "sector_catch_up"
        horizons = _horizons(text)
        if horizons:
            out["horizons"] = horizons
    elif kind == "fundamental_reaction":
        improvement = _improvement(text)
        if improvement:
            out["improvement"] = improvement
        horizons = _horizons(text)
        if horizons and set(horizons) <= {1, 5, 20}:
            out["horizons"] = horizons
    return out
