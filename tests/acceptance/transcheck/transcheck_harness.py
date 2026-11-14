"""Harness for TRANSCHECK acceptance (Opus round 0, 12/11/2026). Rule R21: Codex/Sonnet must not edit.

Spec: .coord/transcheck/spec.md. Reuses the TRANSFIX harness (tests/acceptance/transfix/transfix_harness.py):
temporary DB per test, no network, the REAL translate._anthropic with only urllib.request.urlopen replaced.

ScriptedAI answers with fixed texts (the real answers of the 12/11 measurement, real_answers.json), one per
call; the last answer repeats when the product asks again. A callable answer gets (source, lang, call_no).
"""
import json
import pathlib
import re
import sys

_HERE = pathlib.Path(__file__).resolve().parent
_TF = _HERE.parent / "transfix"
if str(_TF) not in sys.path:
    sys.path.insert(0, str(_TF))

import transfix_harness as T  # noqa: E402
import slang_harness as S  # noqa: E402
from transfix_harness import Harness, set_vn_clock, setup_broker, _Resp  # noqa: E402,F401

from ai import translate  # noqa: E402

REAL = json.loads((_HERE / "real_answers.json").read_text(encoding="utf-8"))["answers"]


def real(rid_tail, lang, defect=None, clean=False):
    """The first real answer of listing *rid_tail* in *lang* with *defect* (or with no defect when clean)."""
    for item in REAL:
        if not item["rid"].endswith(rid_tail) or item["lang"] != lang:
            continue
        if clean and not item["defects"]:
            return item
        if defect and defect in item["defects"]:
            return item
    raise LookupError(f"harness: no real answer {rid_tail} {lang} {defect or 'clean'}")


class ScriptedAI:
    """Stands in for api.anthropic.com: returns answers[i] on call i (last one repeats)."""

    def __init__(self, answers):
        self.answers = list(answers)
        self.requests = []

    def __call__(self, req, timeout=None):
        payload = json.loads(req.data.decode("utf-8"))
        lang = re.search(r"into (\w+)\.", payload["system"]).group(1)
        user = payload["messages"][0]["content"]
        source = user.split("\n\n", 1)[1].rsplit("\n</source>", 1)[0]
        self.requests.append((source, lang))
        answer = self.answers[min(len(self.requests), len(self.answers)) - 1]
        if callable(answer):
            answer = answer(source, lang, len(self.requests))
        return _Resp(json.dumps({
            "content": [{"type": "text", "text": answer}],
            "usage": {"input_tokens": 500, "output_tokens": 300}}).encode("utf-8"))


def ask(monkeypatch, text, lang, answers, source_lang="vi"):
    """One translation through the public translate.translate (post path and every AI call share
    translate._anthropic). Returns (result or None, fake)."""
    fake = ScriptedAI(answers)
    T.install(monkeypatch, fake)
    out = translate.translate(text, lang, source_lang=source_lang, force=True)
    return out, fake


def ask_listing(monkeypatch, text, lang, answers):
    """Same check inside the listing path (translate_listing sets the listing mode)."""
    fake = ScriptedAI(answers)
    T.install(monkeypatch, fake)
    mode = translate._listing_mode.set(True)
    try:
        out = translate.translate(text, lang, force=True)
    finally:
        translate._listing_mode.reset(mode)
    return out, fake


def nonempty(text):
    return [line for line in str(text or "").splitlines() if line.strip()]


def map_answer(real_item):
    """An answer callable that hands back the real AI answer, but with the real answer's lines laid over the
    source the product actually sent (same non-empty line count is asserted): used when the stored listing
    differs from the measured one only in the removed phone line."""
    def answer(source, lang, call_no):
        want = nonempty(real_item["sent"])
        got = nonempty(source)
        assert len(got) == len(want), f"harness: sent {len(got)} non-empty lines, measured {len(want)}"
        return real_item["ai"]
    return answer
