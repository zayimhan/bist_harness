"""Öğretilen cevaplarda dil karışması ve sayı-ad uyumu denetimi (bist-ft2 verisi).

    problems(text, lang) -> list[str]   # boş liste = temiz

Kodlar ve alan adları denetlenmez: kanıt atıfları (`[E3 araç_adı]`), alt çizgili adlar
(`high_volume`, `LOW_SAMPLE`), tümü büyük harf kısaltmalar ve hisse kodları (`XU100`, `RSI`, `TÜFE`).
EN cevapta: Türkçe karakter (ş ğ ı ç ö ü), Türkçe gün kısaltması/adı ve Türkçe kalıp sözcük yok;
"1 day" tekil, 1 dışındaki sayıyla sayılabilir ad çoğul. TR cevapta: İngilizce gün adı ve İngilizce
kalıp sözcük yok; sayıdan sonra ad tekil ("5 gün", "5 günler" değil) ve sayıya kesme işaretiyle
ek yok (ünlü uyumu sayının okunuşuna bağlı, kalıp cümle onu gerektirmeyecek biçimde kurulur).
"""

from __future__ import annotations

import re

CITATION = re.compile(r"\[E\d+ [a-z_]+\]")
CODE = re.compile(r"\b\w*_\w*\b|\b[A-ZÇĞİÖŞÜ0-9]{2,}\b")
WORD = re.compile(r"[A-Za-zÇĞİÖŞÜçğıöşü]+")
TR_CHARS = re.compile(r"[şğıçöüŞĞİÇÖÜ]")

TR_DAYS = {"Pzt", "Sal", "Çar", "Per", "Cum", "Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma"}
EN_DAYS = {"Mon", "Tue", "Wed", "Thu", "Fri", "Monday", "Tuesday", "Wednesday", "Thursday",
           "Friday", "Mondays", "Tuesdays", "Wednesdays", "Thursdays", "Fridays"}  # fmt: skip
TR_WORDS = {"puan", "gün", "günde", "günlük", "başarı", "başarılı", "başarısız", "taban", "hafta",
            "haftada", "ortalama", "ortalaması", "fark", "kez", "hisse", "hissesinde", "çeyrek",
            "sinyal", "işlem", "ve", "için", "değil", "yok", "sonra", "göre", "kapanış", "oran",
            "koşul", "dönem", "uyarı", "etiket", "kanıt"}  # fmt: skip
EN_WORDS = {"the", "and", "of", "with", "day", "days", "week", "weeks", "success", "successes",
            "failure", "failures", "base", "rate", "mean", "difference", "benchmark", "cloud",
            "above", "below", "inside", "price", "close", "signal", "signals", "trade", "trades",
            "event", "events", "quarter", "quarters", "stable", "weakened", "reversed", "up",
            "down", "short", "answer", "evidence", "warnings", "label", "not", "is"}  # fmt: skip
EN_NOUNS = ("day", "week", "signal", "event", "quarter", "success", "failure", "trade", "time",
            "drop", "touch", "trough", "peak", "flip", "cross", "breakout", "test", "hypothesis",
            "other")  # fmt: skip
EN_ONE_PLURAL = re.compile(r"(?<![\d.,−-])\b1 ([a-z]*[a-rt-z]s)\b")  # "success" (ss) tekil
EN_SINGULAR = re.compile(r"(?<![\d.,−-])\b(\d+) (" + "|".join(EN_NOUNS) + r")\b(?!-)")
TR_PLURAL = re.compile(r"\b\d+ (\w+(?:ler|lar))\b")
TR_SUFFIX = re.compile(r"\d'(?:i|ı|u|ü|si|sı|su|sü|n|in|ın|un|ün)(?:nde|nda)\b")
EN_NOT_PLURAL = {"is", "was", "has", "does", "hypothesis", "basis"}


def _plain(text: str) -> str:
    return CODE.sub(" ", CITATION.sub(" ", text))


def problems(text: str, lang: str) -> list[str]:
    out = []
    plain = _plain(text)
    words = WORD.findall(plain)
    if lang == "en":
        out += [f"Türkçe karakter: {w}" for w in words if TR_CHARS.search(w)]
        out += [f"Türkçe gün: {w}" for w in words if w in TR_DAYS]
        out += [f"Türkçe sözcük: {w}" for w in words if w.lower() in TR_WORDS]
        out += [f"çoğul: 1 {m}" for m in EN_ONE_PLURAL.findall(plain) if m not in EN_NOT_PLURAL]
        out += [f"tekil: {k} {w}" for k, w in EN_SINGULAR.findall(plain) if k != "1"]
    else:
        out += [f"İngilizce gün: {w}" for w in words if w in EN_DAYS]
        out += [f"İngilizce sözcük: {w}" for w in words if w.lower() in EN_WORDS]
        out += [f"sayıdan sonra çoğul: {w}" for w in TR_PLURAL.findall(plain)]
        out += [f"sayıya kesmeli ek: {m}" for m in TR_SUFFIX.findall(plain)]
    return out
