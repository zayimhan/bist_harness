"""eval/prompts: sistem istemi kuralları (docs/evaluation.md)."""

from __future__ import annotations

import re
from pathlib import Path

from bist import config

PROMPTS = Path(__file__).resolve().parents[1] / "eval" / "prompts"
DEFAULT = PROMPTS / "system_v2.txt"
LABELS = {a.value for a in config.Action}
NOT_CODES = {"BIST", "YYYY", "MM", "DD"}


def test_default_prompt_lists_only_final_labels():
    """Hata/uyarı/gate kodları istemde geçmez; etiket gibi kullanılmasın (base_v1 bulgusu)."""
    text = DEFAULT.read_text(encoding="utf-8")
    codes = set(re.findall(r"\b[A-Z][A-Z_]{1,}\b", text)) - NOT_CODES
    assert codes == LABELS, codes ^ LABELS


def test_default_prompt_error_rule():
    text = DEFAULT.read_text(encoding="utf-8")
    assert "Araç hata döndürürse etiket yerine hata kodu yazma" in text
    assert "bir kez tekrar dene" in text


def test_eval_script_defaults_to_current_prompt():
    script = (PROMPTS.parent / "run_model_eval.py").read_text(encoding="utf-8")
    assert '"system_v2.txt"' in script
