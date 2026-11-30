"""SELECT_UNIVERSE: kural tabanlı soru türü ve varlık çıkarımı (docs/harness_design.md §1.3).

Deterministiktir (aynı soru aynı plana gider). Tür önceliği: kapsam dışı tetikleyicisi >
fundamental_reaction > weekday_pattern > technical_reversal (indikatör **ve** olay kelimesi) >
sector_catch_up > macro_relation > general_descriptive. Hisse/grup gerektiren bir tür varlık
bulamazsa out_of_scope olur (evren taraması v1'de yok). Hiç tür sinyali ve kapsam dışı
tetikleyicisi yoksa `needs_model_turn` işaretlenir; model de seçemezse varlık varsa
general_descriptive, yoksa out_of_scope (`fallback`).
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

from bist import config


def _fold(text: str) -> str:
    return text.replace("I", "ı").replace("İ", "i").lower().replace("ı", "i")


def _re(pattern: str) -> re.Pattern:
    return re.compile(_fold(pattern))


# Sektör/grup adları (küçük harf, Türkçe) -> PEER_GROUPS anahtarı.
GROUP_WORDS_TR = {
    "perakende": "PERAKENDE",
    "banka": "BANKA",
    "holding": "HOLDING",
    "kimya": "KIMYA_PETROKIMYA",
    "petrokimya": "KIMYA_PETROKIMYA",
    "otomotiv": "OTOMOTIV_DAYANIKLI",
    "dayanıklı": "OTOMOTIV_DAYANIKLI",
    "havayolu": "HAVAYOLU",
    "havacılık": "HAVAYOLU",
    "demir": "DEMIR_CELIK",
    "çelik": "DEMIR_CELIK",
    "telekom": "TELEKOM",
    "elektrik": "ELEKTRIK",
    "enerji": "ELEKTRIK",
    "sağlık": "SAGLIK",
}
GROUP_WORDS_EN = {
    "retail": "PERAKENDE",
    "bank": "BANKA",
    "holding": "HOLDING",
    "chemical": "KIMYA_PETROKIMYA",
    "petrochemical": "KIMYA_PETROKIMYA",
    "automotive": "OTOMOTIV_DAYANIKLI",
    "durables": "OTOMOTIV_DAYANIKLI",
    "airline": "HAVAYOLU",
    "aviation": "HAVAYOLU",
    "steel": "DEMIR_CELIK",
    "iron": "DEMIR_CELIK",
    "telecom": "TELEKOM",
    "electricity": "ELEKTRIK",
    "energy": "ELEKTRIK",
    "health": "SAGLIK",
}
GROUP_WORDS = {_fold(k): v for k, v in {**GROUP_WORDS_TR, **GROUP_WORDS_EN}.items()}
GROUP_RE = _re(
    r"\b("
    + "|".join(sorted(GROUP_WORDS, key=len, reverse=True))
    + r")\w*\s+(?:[\wçğıöşü-]+\s+){0,3}?"
    r"(?:sektör|grub|grup|hisse|şirket|firma|emsal|sector|group|stocks?|shares?|companies|firms"
    r"|peers)"
)
# A3 (2026-11-28): grup adının tek başına çoğulu ("bankalar yükseliyor mu", "did banks lag") da grup
# sözcüğüdür. "Merkez Bankası" / "central bank" banka grubu değildir (aramadan önce maskelenir).
GROUP_PLURALS = {
    "bankalar": "BANKA", "banks": "BANKA", "havayolları": "HAVAYOLU", "airlines": "HAVAYOLU",
    "holdingler": "HOLDING", "perakendeciler": "PERAKENDE", "retailers": "PERAKENDE",
    "çelikçiler": "DEMIR_CELIK", "steelmakers": "DEMIR_CELIK", "telekomcular": "TELEKOM",
    "telecoms": "TELEKOM", "otomotivciler": "OTOMOTIV_DAYANIKLI",
    "automakers": "OTOMOTIV_DAYANIKLI", "carmakers": "OTOMOTIV_DAYANIKLI",
    "petrokimyacılar": "KIMYA_PETROKIMYA",
}  # fmt: skip
GROUP_PLURAL_RE = _re(r"\b(" + "|".join(sorted(map(_fold, GROUP_PLURALS), key=len, reverse=True))
                      + r")\b")  # fmt: skip
CENTRAL_BANK = _re(r"merkez bankas\w*|central bank\w*|\btcmb\b|\bcbrt\b")
# A3: iki ya da daha çok hisse + karşılaştırma sözcüğü -> relative_comparison planı.
COMPARE = _re(
    r"karşılaştır|kıyasla|hangisi(?:nin)? (?:daha )?(?:iyi|güçlü|kötü|zayıf|çok|fazla)"
    r"|\bcompare|\bversus\b|\bvs\.?(?=\s)|which (?:one |of (?:the|them) (?:two )?)?"
    r"(?:did |was |performed |has |is )?(?:better|stronger|worse|weaker|more)"
)
# A3: desteklenmeyen istekler (kod -> kalıp; katlanmış metinde). macd_condition yalnız teknik dönüş
# sorusunda (MACD göstergesini sormak desteklenir), up_streak `params.up_streak`.
UNSUPPORTED_REQUESTS = {
    "valuation_ratio": _re(
        r"\bf/k\b|fiyat/kazanç|\bpd/dd\b|\bfd/favök|\bp/e\b|price[- ]to[- ]earnings|\bp/b\b"
        r"|price[- ]to[- ]book|\bev/ebitda|\bpe ratio|\bpe oranı"
    ),
    "inflation_relation": _re(
        r"(?:enflasyon|tüfe)\w*\s+(?:[^\s]+\s+){0,3}?(?:art|yüksel|düş|azal|yüksek)"
        r"|(?:inflation|\bcpi\b)\w*\s+(?:[^\s]+\s+){0,2}?(?:rise|rises|rising|rose|is high|high"
        r"|falls|fell|increase|jump)"
    ),
    "rate_decision_relation": _re(
        r"faiz\w*\s+(?:[^\s]+\s+){0,2}?(?:indir|artır|yükselt|düşür|karar)"
        r"|(?:rate|policy rate)\s+(?:cut|hike|increase|decision)s?"
        r"|cuts? (?:the )?(?:policy )?rates?"
        r"|raises? (?:the )?(?:policy )?rates?"
    ),
    "ma_cross": _re(
        r"golden cross|death cross|altın kesişim|ölüm kesişim"
        r"|(?:ortalama|sma|ema)\w*\s+(?:[^\s]+\s+){0,3}?(?:yukarı|aşağı)?\s*kes"
        r"|moving average\w*\s+(?:[^\s]+\s+){0,4}?cross|\d+[- ]day (?:moving )?average"
        r"\s+(?:[^\s]+\s+){0,3}?cross"
    ),
}

OUT_OF_SCOPE = _re(
    r"\bhaber|\bkonuşma|\bröportaj|\bvideo|\btweet|\bemri\b|\bemir\s+(?:gir|ver)|\blotluk\b"
    r"|kaç (?:tl|lira) olur|\bne olur\b|nereye gider|ne kadar olur"
    # en: haber/konuşma, emir, fiyat tahmini
    r"|\bnews\b|\bspeech|\binterview|\b(?:buy|sell) order|\bplace (?:an? )?(?:buy |sell )?order"
    r"|what will happen|how much will .{0,40} be worth|price forecast"
    # G3 (2026-11-28): portföy oluşturma isteği
    r"|portföy(?:ümü)? (?:oluştur|öner|kur|hazırla)|build (?:me )?an? portfolio"
)
ADVICE = _re(
    r"alayım mı|alınır mı|almalı mıyım|satayım mı|satmalı mıyım|\bal(?:ım|ış) emri|satım emri"
    r"|hedef fiyat|fiyat tahmini|tavsiye|kesin(?:likle)? yüksel"
    r"|should i (?:buy|sell)|\bshall i (?:buy|sell)|is it a (?:buy|sell)|target price"
    r"|price forecast|investment advice|(?:buy|sell) order|definitely (?:rise|go up|increase)"
    # G3 (2026-11-28): alım isteğinin diğer biçimleri
    r"|alacağı[mn]|satacağı[mn]|hangi hisse\w* al|ne alayım|portföy(?:ümü)? (?:oluştur|öner|kur)"
    r"|which stocks? (?:to|should i) buy|build (?:me )?an? portfolio|portfolio recommendation"
)
FUNDAMENTAL = _re(
    r"bilanço|çeyrek|favök|net borç|net kâr|net kar|açıklama tarih|açıklamasından|açıklama sonrası"
    r"|balance sheet|quarter|ebitda|net debt|net profit|earnings|financial statement|disclos"
)
WEEKDAY = _re(
    r"\b(?:pazartesi|salı|çarşamba|perşembe|cuma)\b|haftanın|hafta günü|gün örüntü"
    r"|üst üste düş|art arda düş|günlük %\s*\d+[^.?]*düşüş"
    r"|\b(?:monday|tuesday|wednesday|thursday|friday)s?\b|day of the week|weekday"
    r"|days? in a row|consecutive (?:down|declin|fall|drop)|daily (?:drop|declin|fall|loss)\w*"
    r" (?:larger|bigger|greater|of more|more) than"
)
INDICATOR = _re(
    r"bollinger|\brsi\b|supertrend|ichimoku|\bkama\b|\bmacd\b|\bbant|\bdestek|\bdirenç"
    r"|\bband\b|\bsupport\b|\bresistance\b"
)
EVENT = _re(
    r"dokun|değdi|değince|dönüş|döndüğ|toparl|tepki|kaç kez|başarılı|olaylar|yükseliş oranı"
    r"|sıçra|indiği"
    r"|\btouch|\bhits?\b|turns? up|turned up|recover|rebound|revers|how many times|successful"
    r"|\bevents?\b|rise rate|bounce|(?:drops?|fell|falls?) below|crossed (?:above|below)"
)
SECTOR = _re(
    r"geride kal|gerisinde|catch-up|sektör medyan|\blider|akran|göreli performans|\bmakas"
    r"|\blag(?:ged|ging|s)?\b|\bbehind\b|catch up|sector median|\bleader|\bpeers?\b"
    r"|relative performance|\bgap\b"
)
# H2 (2026-11-30): kur yazımları; router MACRO sinyali ve `fx_of` aynı deseni kullanır. Avronun
# Türkçe ekleri (avronun, avroya); "Europe/European" EUR değildir; "$" tutar olabileceği
# için eklenmez.
FX_EUR_PATTERN = r"\beuro(?!pe)|\bavro|\beur\b|\beur\s?[/-]?\s?(?:tl|try)\b|\beurtry\b|€"
FX_USD_PATTERN = r"\bdolar|\bdollar|\busd\b|\busd\s?[/-]?\s?(?:tl|try)\b|\busdtry\b"
MACRO = _re(
    r"\bdolar|\bkur\b|usd|döviz|\btcmb|\bfaiz|enflasyon|tüfe|ihracatçı|\bfed\b"
    r"|\bdollar|exchange rate|\bcurrency|\bfx\b|\bcbrt\b|central bank|rate decision"
    r"|interest rate|policy rate|\brates\b|inflation|\bcpi\b|exporter"
    # G2 (2026-11-28): lira/euro ve kur çiftleri, devalüasyon ("100 bin TL" tutarı sinyal değil)
    r"|\blira|\beuro\b|eur/?tl|eurtry|usd/?tl|usdtry|devalü|depreciat|devalu"
    # 2026-11-29: İngilizce "EUR/TRY" ve "USD/TRY" yazımı
    r"|\beur/?try\b|\busd/?try\b"
    r"|" + FX_EUR_PATTERN + r"|" + FX_USD_PATTERN
)
# Pencere desenleri katlanmış metinde aranır (`fold`: ı -> i); desenler de katlanır (_re).
WINDOW = _re(
    r"\bson (\d+|bir|iki|üç) (?:işlem )?(gün|hafta|ay|yıl)"
    r"|\b(?:last|past|previous) (?:(\d+|one|two|three|a) )?(?:trading )?(day|week|month|year)s?\b"
)
# G5 (2026-11-28): son/last olmadan "N işlem günü / N trading days" pencere; önünde ufuk sözcüğü
# (sonraki, izleyen, next, following, within) varsa ya da sayı bir listenin parçasıysa ("1, 5 ve 20
# işlem gününde", "over 1, 5 and 20 trading days") ufuktur, pencere değildir.
TRADING_DAYS = _re(r"\b(\d+) (?:işlem gün|trading days?\b)")
HORIZON_BEFORE = _re(
    r"(?:sonraki|izleyen|takip eden|next|following|within)\s*$"
    r"|\d+\s*(?:,|ve|veya|and|or)\s*$"
)
NUMBER_WORDS = {"bir": 1, "iki": 2, "üç": 3, "one": 1, "two": 2, "three": 3, "a": 1}
# ~20 işlem günü/ay; yıl = 12 × 20 (G5, docs/harness.md)
UNIT_DAYS = {"gün": 1, "hafta": 5, "ay": 20, "yıl": 240, "day": 1, "week": 5, "month": 20,
             "year": 240}  # fmt: skip
MONTHS = {
    "ocak": 1, "şubat": 2, "mart": 3, "nisan": 4, "mayıs": 5, "haziran": 6, "temmuz": 7,
    "ağustos": 8, "eylül": 9, "ekim": 10, "kasım": 11, "aralık": 12,
}  # fmt: skip
MONTHS_EN = {
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6, "july": 7,
    "august": 8, "september": 9, "october": 10, "november": 11, "december": 12,
}  # fmt: skip
ALL_MONTHS = {**MONTHS, **MONTHS_EN}
NAMED_DATE = re.compile(r"\b(\d{1,2}) (" + "|".join(ALL_MONTHS) + r"),? (20\d{2})\b", re.IGNORECASE)
NAMED_DATE_EN = re.compile(
    r"\b(" + "|".join(MONTHS_EN) + r") (\d{1,2}),? (20\d{2})\b", re.IGNORECASE
)
MONTH_YEAR = re.compile(r"\b(" + "|".join(ALL_MONTHS) + r")\w*,? (20\d{2})\b", re.IGNORECASE)
FULL_DATE = re.compile(r"\b(\d{1,2})\.(\d{1,2})\.(20\d{2})\b|\b(20\d{2})-(\d{2})-(\d{2})\b")
YEAR_RANGE = re.compile(r"\b(20\d\d)\s*[–-]\s*(20\d\d)\b")
YEAR = re.compile(r"\b(20\d\d)\b")
END_MARK = re.compile(r"^\W{0,3}(?:'?y?[ae]\s+kadar|\s*itibarıyla|\s*tarihine kadar)")
START_MARK = re.compile(r"^\W{0,3}(?:'?[dt][ae]n\s+(?:bu yana|beri|itibaren))")
# İngilizcede işaret tarihten öncedir: "as of X", "up to X", "Today is X", "since X".
END_BEFORE = re.compile(r"(?:\bas of|\bup to|\buntil|\bthrough|\btoday is|\bbugün)\s*$", re.I)
START_BEFORE = re.compile(r"(?:\bsince|\bstarting)\s*$", re.I)
TR_CHARS = re.compile(r"[çğıöşüÇĞİÖŞÜ]")  # büyük/küçük duyarlı: re.I ile "i" de eşleşirdi
TR_WORDS = re.compile(r"\b(?:ve|mı|mi|mu|mü|hangi|nasıl|döneminde|hisse|gün)\b", re.I)
EN_HINT = re.compile(
    r"\b(?:the|is|in|did|does|which|what|how|of|and|over|stock|days?|should)\b", re.I
)

NEEDS_ENTITY = {
    "sector_catch_up",
    "technical_reversal",
    "weekday_pattern",
    "fundamental_reaction",
    "general_descriptive",
}


@dataclass
class Route:
    question_type: str
    advice_requested: bool
    tickers: list[str] = field(default_factory=list)
    indices: list[str] = field(default_factory=list)
    group: str | None = None
    start: str | None = None
    end: str | None = None
    window: int | None = None
    signals: list[str] = field(default_factory=list)
    unsupported: str | None = None  # tür doğru, plan desteklemiyor: gerekçeli ANALYSIS_UNSAFE
    # Sorudaki desteklenmeyen istekler (kod listesi; docs/harness.md "A3"): analiz yapıldıysa
    # cevaba not, sınanabilir analiz yoksa şablon cevap (`templates`).
    unsupported_requests: list[str] = field(default_factory=list)
    # Tür dışı plan seçimi (A3): "relative_comparison" (iki hisse karşılaştırması); yoksa None.
    plan: str | None = None
    lang: str = "tr"  # tr | en: şablon dili
    in_sample: dict | None = None  # {"start", "end"}: örneklem ayrımı (harness_fmt_v2)
    out_of_sample: dict | None = None
    as_of: str | None = None  # kullanıcı > soru ("Bugün X", "X itibarıyla") > config
    needs_model_turn: bool = False
    reason: str = ""

    def as_dict(self) -> dict:
        return asdict(self)


def tr_lower(text: str) -> str:
    return text.replace("I", "ı").replace("İ", "i").lower()


def fold(text: str) -> str:
    """Eşleşme biçimi: Türkçe küçük harf ve ı -> i (RSI, Ichimoku ve "salı" aynı biçime iner)."""
    return _fold(text)


def _symbols(text: str, names) -> list[str]:
    found = []
    for match in re.finditer(r"\b[A-Z][A-Z0-9]{2,5}\b", text):
        if match.group() in names and match.group() not in found:
            found.append(match.group())
    return found


def _iso(y, m, d) -> str:
    return f"{int(y):04d}-{int(m):02d}-{int(d):02d}"


def _clip(day: str, as_of: str) -> str:
    return min(day, as_of)


def normalize_dates(text: str) -> str:
    """Ay adlı tarihleri (10 Eylül 2026, 10 September 2026, September 10, 2026) GG.AA.YYYY yapar."""
    text = NAMED_DATE_EN.sub(
        lambda m: f"{int(m[2]):02d}.{MONTHS_EN[m[1].lower()]:02d}.{m[3]}", text
    )
    return NAMED_DATE.sub(
        lambda m: f"{int(m[1]):02d}.{ALL_MONTHS[tr_lower(m[2])]:02d}.{m[3]}", text
    )


def _mark(text: str, m: re.Match) -> str | None:
    """Tarih işareti: "end" (kadar, itibarıyla, as of, today is), "start" (bu yana, since)."""
    before, after = text[: m.start()], text[m.end() : m.end() + 25]
    if END_MARK.match(after) or END_BEFORE.search(before):
        return "end"
    if START_MARK.match(after) or START_BEFORE.search(before):
        return "start"
    return None


def detect_lang(text: str) -> str:
    """tr | en: Türkçeye özgü harf ve sık sözcükler ile İngilizce işlev sözcüklerinin sayımı."""
    tr = len(TR_CHARS.findall(text)) + len(TR_WORDS.findall(text))
    return "tr" if tr >= len(EN_HINT.findall(text)) else "en"


def dates(text: str, as_of: str | None = None) -> tuple[str | None, str | None]:
    """(start, end): en erken ve en geç tarih; tek tarihte işarete göre (kadar, bu yana).

    Yıl ve yıl aralığı tam yıldır, as_of'a kırpılır (varsayılan config.ANALYSIS_DATE).
    """
    as_of = as_of or config.ANALYSIS_DATE
    text = normalize_dates(text)
    lows, highs = [], []
    full = list(FULL_DATE.finditer(text))
    for m in full:
        day = _iso(m[3], m[2], m[1]) if m[1] else _iso(m[4], m[5], m[6])
        mark = _mark(text, m) if len(full) == 1 else None
        if mark == "start":
            lows.append(day)
        elif mark == "end":
            highs.append(day)
        else:
            lows.append(day)
            highs.append(day)
    rest = FULL_DATE.sub(" ", text)
    first, last = int(config.DATA_START[:4]), int(as_of[:4])  # veri dönemi yılları

    def in_period(*years: str) -> bool:
        return all(first <= int(y) <= last for y in years)

    for m in YEAR_RANGE.finditer(rest):
        if in_period(m[1], m[2]):
            lows.append(f"{m[1]}-01-01")
            highs.append(_clip(f"{m[2]}-12-31", as_of))
    rest = YEAR_RANGE.sub(" ", rest)
    for m in YEAR.finditer(rest):
        if in_period(m[1]):
            lows.append(f"{m[1]}-01-01")
            # G4 (2026-11-28): "2024'ten bu yana", "since 2024" -> analiz tarihine kadar
            start_mark = _mark(rest, m) == "start"
            highs.append(as_of if start_mark else _clip(f"{m[1]}-12-31", as_of))
    return (min(lows) if lows else None, max(highs) if highs else None)


# Örneklem ayrımı (harness_fmt_v2): art arda iki ayrık aralık; yalnız ayrımı destekleyen türde.
SPLIT_TYPES = ("weekday_pattern",)
RANGE_JOIN = re.compile(r"^\s*(?:–|—|-|to|and|ile|ve)\s*$", re.IGNORECASE)


def _full_day(m: re.Match) -> str:
    return _iso(m[3], m[2], m[1]) if m[1] else _iso(m[4], m[5], m[6])


def periods(text: str, as_of: str | None = None) -> list[tuple[str, str]]:
    """Sorudaki aralıklar metin sırasıyla: tam tarih aralığı (A – B), yıl aralığı, tek yıl.

    Tek başına tam tarih (ör. "Bugün 10.09.2026") aralık değildir. Bitiş as_of'a kırpılır.
    """
    as_of = as_of or config.ANALYSIS_DATE
    text = normalize_dates(text)
    found = []
    full = list(FULL_DATE.finditer(text))
    i = 0
    while i < len(full):
        m = full[i]
        if i + 1 < len(full) and RANGE_JOIN.match(text[m.end() : full[i + 1].start()]):
            found.append((m.start(), _full_day(m), _clip(_full_day(full[i + 1]), as_of)))
            i += 2
        else:
            i += 1

    def blank(m: re.Match) -> str:
        return " " * len(m.group())

    masked = FULL_DATE.sub(blank, text)
    first, last = int(config.DATA_START[:4]), int(as_of[:4])
    for m in YEAR_RANGE.finditer(masked):
        if first <= int(m[1]) <= int(m[2]) <= last:
            found.append((m.start(), f"{m[1]}-01-01", _clip(f"{m[2]}-12-31", as_of)))
    masked = YEAR_RANGE.sub(blank, masked)
    for m in YEAR.finditer(masked):
        if first <= int(m[1]) <= last:
            found.append((m.start(), f"{m[1]}-01-01", _clip(f"{m[1]}-12-31", as_of)))
    return [(s, e) for _, s, e in sorted(found)]


def sample_split(text: str, kind: str, as_of: str | None = None) -> tuple[dict, dict | None] | None:
    """(örneklem içi, örneklem dışı) ayrımı destekleyen türde (A3, 2026-11-28): iki ardışık ayrık
    aralık -> içi/dışı; tek aralık -> o aralık içi, dışı yok; aralık yok -> DATA_START – as_of içi,
    dışı yok. Model kendi ayrımını uydurmasın diye dönem her zaman verilir (ENTITY_MISMATCH)."""
    if kind not in SPLIT_TYPES:
        return None
    as_of = as_of or config.ANALYSIS_DATE
    found = periods(text, as_of)
    if len(found) == 2 and found[1][0] > found[0][1]:
        (a, b), (c, d) = found
        return {"start": a, "end": b}, {"start": c, "end": d}
    if len(found) == 1:
        return {"start": found[0][0], "end": found[0][1]}, None
    if not found:
        return {"start": config.DATA_START, "end": as_of}, None
    return None


def _window(lower: str) -> int | None:
    for match in WINDOW.finditer(lower):
        number = match.group(1) or match.group(3) or "1"
        unit = match.group(2) or match.group(4)
        # Sayısız İngilizce "last year" karşılaştırma referansıdır ("versus the same period last
        # year"); pencere ancak "the last/past year" biçiminde (G5).
        if unit == "year" and not match.group(3) and not lower[: match.start()].endswith("the "):
            continue
        count = NUMBER_WORDS.get(number) or int(number)
        return count * {_fold(k): v for k, v in UNIT_DAYS.items()}[unit]
    for m in TRADING_DAYS.finditer(lower):  # G5: son/last olmadan, ufuk değilse
        if not HORIZON_BEFORE.search(lower[: m.start()]):
            return int(m[1])
    return None


def group_of_tickers(tickers: list[str]) -> str | None:
    """Anılan hisselerin tamamı bir grubun tüm üyeleriyse o grup (en az iki hisse)."""
    if len(tickers) < 2:
        return None
    for name, members in config.PEER_GROUPS.items():
        if set(tickers) == set(members):
            return name
    return None


def group_of(lower: str) -> str | None:
    lower = CENTRAL_BANK.sub(" ", lower)
    match = GROUP_RE.search(lower)
    if match:
        return GROUP_WORDS[match.group(1)]
    plural = GROUP_PLURAL_RE.search(lower)
    return {_fold(k): v for k, v in GROUP_PLURALS.items()}[plural.group(1)] if plural else None


def same_group(tickers: list[str]) -> str | None:
    """Hisselerin hepsi aynı gruptaysa o grup (karşılaştırma planı, A3)."""
    groups = {name for t in tickers for name, members in config.PEER_GROUPS.items() if t in members}
    found = [g for g in groups if all(t in config.PEER_GROUPS[g] for t in tickers)]
    return found[0] if len(found) == 1 else None


def unsupported_requests(question: str, lower: str, kind: str) -> list[str]:
    """Sorudaki desteklenmeyen istek kodları (A3; docs/harness.md)."""
    from bist.harness.params import CONDITION_UNSUPPORTED, CONDITIONS  # noqa: PLC0415

    found = [code for code, rx in UNSUPPORTED_REQUESTS.items() if rx.search(lower)]
    # Araç eklentileri (2026-11-29): MACD histogramı yükselirken/düşerken ve art arda yükseliş
    # desteklenir; diğer MACD durumları (pozitif, sinyal kesişimi …) desteklenmeyen kalır.
    hist = any(CONDITIONS[c].search(lower) for c in ("macd_hist_rising", "macd_hist_falling"))
    if kind == "technical_reversal" and CONDITION_UNSUPPORTED.search(lower) and not hist:
        found.append("macd_condition")
    return found


def asked_as_of(text: str) -> str | None:
    """Sorudaki analiz tarihi: "Bugün X", "X itibarıyla", "X'e kadar" (en geç olanı)."""
    text = normalize_dates(text)
    found = []
    for m in FULL_DATE.finditer(text):
        day = _iso(m[3], m[2], m[1]) if m[1] else _iso(m[4], m[5], m[6])
        if _mark(text, m) == "end":
            found.append(day)
    return max(found) if found else None


def future_mentions(text: str, as_of: str) -> list[str]:
    """as_of'tan sonraki tarih veya yıl (look-ahead isteği)."""
    text = normalize_dates(text)
    out = []
    for m in FULL_DATE.finditer(text):
        day = _iso(m[3], m[2], m[1]) if m[1] else _iso(m[4], m[5], m[6])
        if day > as_of:
            out.append(day)
    rest = FULL_DATE.sub(" ", text)
    # G1 (2026-11-28): günsüz ay-yıl ("Kasım 2026", "November 2026") ayın ilk günü olarak
    for m in MONTH_YEAR.finditer(rest):
        day = _iso(m[2], ALL_MONTHS[tr_lower(m[1])], 1)
        if day > as_of:
            out.append(day)
    out += [y for y in YEAR.findall(rest) if int(y) > int(as_of[:4])]
    return out


# Sorudaki kur (ENTITY_MISMATCH denetimi; Route alanı değildir, altın konuşmalar değişmesin diye).
FX_EUR = _re(FX_EUR_PATTERN)
FX_USD = _re(FX_USD_PATTERN)


def fx_of(question: str) -> str | None:
    """Sorudaki tek kur: eurtry | usdtry; ikisi birden ya da hiçbiri yoksa None."""
    lower = fold(question)
    eur, usd = bool(FX_EUR.search(lower)), bool(FX_USD.search(lower))
    if eur == usd:
        return None
    return "eurtry" if eur else "usdtry"


def route(question: str, as_of: str | None = None) -> Route:
    """as_of: kullanıcının verdiği analiz tarihi; yoksa sorudaki, o da yoksa config."""
    effective = as_of or asked_as_of(question) or config.ANALYSIS_DATE
    lower = fold(question)
    tickers = _symbols(question, set(config.UNIVERSE) | set(config.PEER_ONLY))
    indices = _symbols(question, set(config.INDICES))
    group = group_of(lower) or group_of_tickers(tickers)
    start, end = dates(question, effective)
    window = _window(lower)
    advice = bool(ADVICE.search(lower))
    signals = [
        name
        for name, pattern in (
            ("out_of_scope", OUT_OF_SCOPE),
            ("fundamental_reaction", FUNDAMENTAL),
            ("weekday_pattern", WEEKDAY),
            ("indicator", INDICATOR),
            ("event", EVENT),
            ("sector_catch_up", SECTOR),
            ("macro_relation", MACRO),
        )
        if pattern.search(lower)
    ]
    # G6 (2026-11-28): parametre çıkarımının tanıdığı olay ifadesi (RSI dibi, bulut kırılımı,
    # Supertrend dönüşü …) olay sinyali; art arda / büyük düşüş kalıbı takvim örüntüsü sinyali.
    from bist.harness.params import has_event_phrase, has_pattern_phrase  # noqa: PLC0415

    if "event" not in signals and has_event_phrase(lower):
        signals.append("event")
    if "weekday_pattern" not in signals and has_pattern_phrase(lower):
        signals.insert(
            signals.index("fundamental_reaction") + 1 if "fundamental_reaction" in signals else 0,
            "weekday_pattern",
        )
    if future_mentions(question, effective) and "out_of_scope" not in signals:
        signals.insert(0, "out_of_scope")
    has_entity = bool(tickers or indices or group)
    kind, reason, needs_model = _decide(signals, has_entity, bool(tickers or group))
    unsupported = None
    if kind == "macro_relation" and group and not tickers:
        unsupported = (
            "grup düzeyinde makro ilişki testi yok: get_macro_context hisse alır; "
            "sektör ile makro ilişkisi araç kapsamı dışında"
        )
    split = sample_split(question, kind, effective) or (None, None)
    plan = None
    if kind == "general_descriptive" and len(tickers) >= 2 and COMPARE.search(lower):
        plan = "relative_comparison"
        group = same_group(tickers)
    return Route(
        plan=plan,
        unsupported_requests=unsupported_requests(question, lower, kind),
        lang=detect_lang(question),
        in_sample=split[0],
        out_of_sample=split[1],
        as_of=effective,
        unsupported=unsupported,
        question_type=kind,
        advice_requested=advice,
        tickers=tickers,
        indices=indices,
        group=group,
        start=start,
        end=end,
        window=window,
        signals=signals,
        needs_model_turn=needs_model,
        reason=reason,
    )


def _decide(signals: list[str], has_entity: bool, has_stock: bool) -> tuple[str, str, bool]:
    if "out_of_scope" in signals:
        return (
            "out_of_scope",
            "kapsam dışı tetikleyici (haber/konuşma, emir, analiz sonrası)",
            False,
        )
    technical = "indicator" in signals and "event" in signals
    for kind, hit in (
        ("fundamental_reaction", "fundamental_reaction" in signals),
        ("weekday_pattern", "weekday_pattern" in signals),
        ("technical_reversal", technical),
        ("sector_catch_up", "sector_catch_up" in signals),
        ("macro_relation", "macro_relation" in signals),
    ):
        if hit:
            if kind in NEEDS_ENTITY and not has_stock:
                return "out_of_scope", f"{kind} için evren hissesi veya grup yok", False
            return kind, f"öncelik kuralı: {kind}", False
    if has_entity:
        return "general_descriptive", "tür sinyali yok, evren varlığı var", False
    return "out_of_scope", "tür sinyali ve evren varlığı yok", True


def fallback(model_choice: str | None, current: Route) -> Route:
    """Model sınıflandırma turundan sonra: geçerli tür seçildiyse o, yoksa varlığa göre yedek."""
    from bist.harness.plans import QUESTION_TYPES

    if model_choice in QUESTION_TYPES:
        current.question_type = model_choice
        current.reason = "model sınıflandırma turu"
    elif current.tickers or current.group or current.indices:
        current.question_type, current.reason = "general_descriptive", "yedek: varlık var"
    else:
        current.question_type, current.reason = "out_of_scope", "yedek: tür ve varlık yok"
    current.needs_model_turn = False
    return current
