"""Rapor çerçevesi: araç çağrı kaydı, Türkçe sayı biçimi, Markdown, kanıt denetimi.

Kurallar (docs/research.md):
- Sayılar yalnız araç zarflarından gelir. Zarf dışı her değer (hisseler arası Holm, sayımlar)
  `Run.derived` ile türetilmiş bir zarfa yazılır ve onunla birlikte saklanır.
- Rapor gövdesi `build_evidence_bundle` ile denetlenir: desteksiz sayı varsa üretim durur.
  Sabit metindeki sayılar (ufuk, eşik, tarih) `Doc.text`/başlıklar üzerinden izinlidir.
- research/ yalnız `bist.tools` import eder (tests/test_architecture.py).
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any

from bist.tools import call_tool, to_json
from bist.tools.core.evidence import build_evidence_bundle

MINUS = "−"


class ReportError(RuntimeError):
    """Üretim durdu: geçersiz araç çağrısı veya desteksiz sayı."""


# --- Sayı biçimi (Türkçe: ondalık virgül, binlik nokta) -----------------------------------
def num(value: Any, digits: int = 2) -> str:
    if value is None:
        return "—"
    if isinstance(value, bool):
        return "evet" if value else "hayır"
    if isinstance(value, int):
        text = f"{abs(value):,}".replace(",", ".")
    else:
        text = f"{abs(value):,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{MINUS}{text}" if value < 0 else text


def p(value: Any) -> str:
    return num(value, 4)


def yesno(value: bool | None) -> str:
    return "—" if value is None else ("evet" if value else "hayır")


def get(node: Any, path: str, default: Any = None) -> Any:
    """Noktalı yol: 'summary.5.p_value', 'beat_tests[0].p_holm'."""
    for part in path.replace("]", "").replace("[", ".").split("."):
        if node is None:
            return default
        if isinstance(node, list):
            index = int(part)
            node = node[index] if index < len(node) else None
        else:
            node = node.get(part)
    return default if node is None else node


# --- Araç çağrıları ------------------------------------------------------------------------
@dataclass
class Call:
    eid: str
    envelope: dict


@dataclass
class Run:
    """Bir raporun araç çağrıları; zarf kimlikleri rapor içinde E1, E2, … sırasıyla."""

    report: str
    calls: list[Call] = field(default_factory=list)

    def call(self, tool: str, arguments: dict, allow_unsafe: bool = False) -> Call:
        envelope = call_tool(tool, arguments)
        codes = [w["code"] for w in envelope.get("warnings", [])]
        if "INVALID_PARAMS" in codes and not allow_unsafe:
            raise ReportError(f"{self.report}: {tool} {arguments} -> {envelope['warnings']}")
        return self._add(envelope)

    def record(self, tool: str, version: str, params: dict, result: dict) -> Call:
        """Kayıt defterinde olmayan saf tools fonksiyonunun çıktısı (ör. compare_strategies)."""
        envelope = {
            "tool": tool,
            "version": version,
            "params": params,
            "result": result,
            "warnings": [],
            "gate": "PASS",
        }
        return self._add(json.loads(to_json(envelope)))

    def derived(self, name: str, result: dict, inputs: list[str]) -> Call:
        """Zarf dışı türetilmiş değerler (ör. hisseler arası Holm): kaynak zarflarıyla saklanır."""
        envelope = {
            "tool": "research.derived",
            "version": "1.0",
            "params": {"name": name, "inputs": inputs},
            "result": result,
            "warnings": [],
            "gate": "PASS",
        }
        return self._add(json.loads(to_json(envelope)))

    def _add(self, envelope: dict) -> Call:
        item = Call(f"E{len(self.calls) + 1}", envelope)
        self.calls.append(item)
        return item

    @property
    def envelopes(self) -> list[dict]:
        return [c.envelope for c in self.calls]


# --- Markdown belge ------------------------------------------------------------------------
@dataclass
class Doc:
    """Gövde parçaları; `static` sabit metindir (sayıları kanıt gerektirmez)."""

    parts: list[str] = field(default_factory=list)
    static: list[str] = field(default_factory=list)

    def text(self, value: str) -> None:
        """Sabit metin (şablon): içindeki sayılar izinlidir. Veri sayısı buraya yazılmaz."""
        self.parts.append(value)
        self.static.append(value)

    def h(self, level: int, title: str) -> None:
        self.text(f"{'#' * level} {title}")

    def data(self, value: str) -> None:
        """Veri içeren cümle: sayıları kanıt denetiminden geçer."""
        self.parts.append(value)

    def table(self, headers: list[str], rows: list[list[str]]) -> None:
        head = "| " + " | ".join(headers) + " |"
        self.static.append(head)
        lines = [head, "|" + "---|" * len(headers)]
        lines += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
        self.parts.append("\n".join(lines))

    def render(self) -> str:
        return "\n\n".join(self.parts) + "\n"


def check_evidence(run: Run, body: str, static: list[str]) -> dict:
    """Gövdedeki her sayı bir zarf alanına dayanmalı; değilse ReportError."""
    bundle = build_evidence_bundle(run.envelopes, body, "\n".join(static))
    missing = bundle["summary"]["unsupported"]
    if missing:
        raise ReportError(f"{run.report}: desteksiz sayılar {missing[:20]}")
    return bundle["summary"]


def sources_section(doc: Doc, run: Run) -> None:
    """Kaynak tablosu: zarf kimliği, araç, parametreler, gate, uyarı kodları."""
    doc.h(2, "Kaynaklar (araç zarfları)")
    doc.text(
        "Tam zarflar `envelopes/` klasöründedir. `research.derived` zarfları araç çıktılarından "
        "türetilen değerlerdir (ör. hisseler arası Holm)."
    )
    rows = []
    for c in run.calls:
        env = c.envelope
        params = {k: v for k, v in (env.get("params") or {}).items() if v is not None}
        codes = sorted({w["code"] for w in env.get("warnings", [])})
        rows.append(
            [
                c.eid,
                f"`{env['tool']}`",
                f"`{_short(params)}`",
                env.get("gate", ""),
                ", ".join(codes),
            ]
        )
    # Parametre ve uyarı sütunları zarfın kendisidir; sayıları zarftan gelir.
    doc.table(["Zarf", "Araç", "Parametreler", "Gate", "Uyarılar"], rows)


def _short(params: dict) -> str:
    text = json.dumps(params, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return text if len(text) <= 160 else text[:157] + "…"


def sources_fingerprint(envelopes: list[dict]) -> tuple[str, list[dict]]:
    """Kullanılan veri kaynakları (tekil, sıralı) ve SHA-256 parmak izi."""
    seen = {
        (s["dataset"], s["key"], s.get("manifest_sha256"))
        for env in envelopes
        for s in env.get("sources") or []
    }
    rows = [
        {"dataset": d, "key": k, "manifest_sha256": h}
        for d, k, h in sorted(seen, key=lambda x: (x[0], x[1], x[2] or ""))
    ]
    digest = hashlib.sha256(
        json.dumps(rows, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return digest, rows
