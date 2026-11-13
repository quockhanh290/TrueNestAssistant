"""Shared harness for TRANSFIX acceptance (Opus round 0, 12/11/2026). Rule R21: Codex/Sonnet must not edit.

Spec: .coord/_spec_transfix.md. Reuses the SLANG harness (tests/acceptance/slang/slang_harness.py ->
RENTERUI1 rui_harness -> mt_harness.Harness: temporary DB per test, never broker_bot.db).

No network, ever. Unlike SLANG (which replaces translate._anthropic), these tests keep the REAL
translate._anthropic so its checks (shape, number check, added-money check, and the Vietnamese
leftover checks this lane adds) run; only the HTTP call below it (urllib.request.urlopen) is
replaced by FakeHTTPAI, which answers like the AI did in the 12/11 measurement
(TrueNestAssistant/.coord/slang/d21c-measure-2026-11-12.md):
  mode "obey"   - keeps every price exactly as written ("25 trieu/thang" stays; prompt translate.py:257)
  mode "native" - writes prices the local way (ko 2,500만 ₫ / zh 2500万 ₫ / ru 25 млн ₫ / en 25M ₫)
  mode "spaced" - ru only: full amount with space groups (10 500 000 ₫)
  sloppy        - leaves two short Vietnamese bits with their marks (a person name, a gloss in brackets)
  stale_title   - set of call numbers (1-based) on which the first line comes back untranslated
The fake reads the source text the way translate._anthropic frames it (translate.py:266-271: the text
starts after the first blank line of the user message and ends at the line </source>) and the target
language from the system prompt ("into <lang>.", translate.py:255). Anything the product put in place of
a price (a placeholder) is copied through unchanged, as the AI does with codes it does not know.
"""
import json
import pathlib
import re
import sys

_HERE = pathlib.Path(__file__).resolve().parent
_SLANG = _HERE.parent / "slang"
if str(_SLANG) not in sys.path:
    sys.path.insert(0, str(_SLANG))

import slang_harness as S  # noqa: E402
from slang_harness import Harness, set_vn_clock, setup_broker  # noqa: E402,F401

from ai import translate  # noqa: E402

REAL_ANTHROPIC = translate._anthropic          # captured before any test patches it
FOREIGN = ("en", "ko", "zh", "ru")

# Vietnamese letters with marks (same set as the SLANG harness).
VI_MARKED = S.VI
VI_WORD = S.VI_WORD

# Words the fake does not know are replaced by a marker in the target script (no digits, so the fake
# never adds a number of its own).
PREFIX = {"en": "tx", "ko": "번역", "zh": "译", "ru": "пер"}
MONTH = {"en": "/month", "ko": "/월", "zh": "/月", "ru": "/мес"}

# Vietnamese money the way brokers write it, optionally followed by "/tháng".
_MONEY = re.compile(
    r"(?P<num>\d+(?:[.,]\d+)?)\s*triệu(?P<per>/tháng)?"
    r"|(?P<grp>\d{1,3}(?:[.,]\d{3}){2,})\s*(?:VND|đ)?(?P<per2>/tháng)?")
SLOPPY_KEEP = ("Tấn Thiện", "Mặt tiền")


def native(vnd, lang):
    """The local way /s/ writes a rent-size amount (owner 09/11 SLANG2 + 12/11 TRANSFIX):
    webapp/share_text.py:434 money(..., kind="rent"). Returned with its own spacing."""
    from webapp import share_text
    number, unit = share_text.money(vnd, lang, kind="rent")
    return f"{number} {unit}" if lang == "ru" else f"{number}{unit}"


def compact(text):
    return re.sub(r"\s+", "", str(text or ""))


def spaced(vnd):
    return f"{int(vnd):,}".replace(",", " ")


def _money_value(m):
    if m.group("num"):
        return int(round(float(m.group("num").replace(",", ".")) * 1_000_000))
    return int(re.sub(r"[.,]", "", m.group("grp")))


class _Resp:
    status = 200

    def __init__(self, body):
        self._body = body

    def read(self):
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeHTTPAI:
    """Stands in for api.anthropic.com. Records every request's (source text, lang)."""

    def __init__(self, mode="obey", sloppy=False, stale_title=(), edit=None):
        self.mode = mode
        self.sloppy = sloppy
        self.stale_title = set(stale_title)
        self.edit = edit                 # optional f(output, lang) -> output: a wrong AI
        self.requests = []

    # -- the AI's work ------------------------------------------------------------------
    def _money(self, line, lang):
        def repl(m):
            per = m.group("per") or m.group("per2")
            if self.mode == "obey":
                return m.group(0)
            value = _money_value(m)
            if self.mode == "spaced" and lang == "ru":
                out = spaced(value) + " ₫"
            else:
                out = native(value, lang)
            return out + (MONTH[lang] if per else "")
        return _MONEY.sub(repl, line)

    def _line(self, line, lang):
        keep = {}
        def stash(text):
            key = f"\x00{len(keep)}\x00"
            keep[key] = text
            return key
        line = _MONEY.sub(lambda m: stash(self._money(m.group(0), lang)), line)
        if self.sloppy:
            for bit in SLOPPY_KEEP:
                line = line.replace(bit, stash(bit))
        line = line.replace("tháng", MONTH[lang].lstrip("/"))
        line = VI_WORD.sub(lambda m: PREFIX[lang], line)
        for key, text in keep.items():
            line = line.replace(key, text)
        return line

    def translate(self, source, lang, call_no):
        out = []
        first = True
        for line in source.split("\n"):
            if line.strip() and first:
                first = False
                if call_no in self.stale_title:
                    out.append(line)
                    continue
            out.append(self._line(line, lang) if line.strip() else line)
        result = "\n".join(out)
        return self.edit(result, lang) if self.edit else result

    # -- the HTTP surface (urllib.request.urlopen) ----------------------------------------
    def __call__(self, req, timeout=None):
        payload = json.loads(req.data.decode("utf-8"))
        lang = re.search(r"into (\w+)\.", payload["system"]).group(1)
        user = payload["messages"][0]["content"]
        body = user.split("\n\n", 1)[1]
        source = body.rsplit("\n</source>", 1)[0]
        self.requests.append((source, lang))
        text = self.translate(source, lang, len(self.requests))
        return _Resp(json.dumps({
            "content": [{"type": "text", "text": text}],
            "usage": {"input_tokens": 500, "output_tokens": 300}}).encode("utf-8"))


def install(monkeypatch, fake):
    """Real translate._anthropic, fake HTTP below it, translation on, caches empty."""
    import urllib.request
    S.no_network(monkeypatch)                       # translation on, keys removed, caches cleared
    monkeypatch.setattr(translate, "_anthropic", REAL_ANTHROPIC)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key-not-real")
    monkeypatch.setattr(urllib.request, "urlopen", fake)
    monkeypatch.setattr(translate, "_sleep", lambda s: None)
    translate.clear_cache()
    return fake


def stored(lid, lang):
    """The saved AI translation of the description, or None when nothing was saved."""
    from db import translations
    row = translations.get_content_translation(lid, lang)
    if not row or row.get("provider") != "ai":
        return None
    return row["text"]


def run(lid, lang):
    """The function the background thread runs after a send (translate.py:517)."""
    return translate.translate_listing(lid, lang, include_extras=True)
