"""RUIFIX7 acceptance harness (Opus round 0, 10/11/2026). Spec: _spec_ruifix7.md (worktree root).

R21: the coder must not edit, rename, skip or xfail anything in this folder. If a test looks wrong, stop and report.
Worlds are borrowed, not rebuilt:
- matchcode (fresh temp DB per test, real create_listing / create_client / matching),
- renterui6 (temp SQLite, fake bots, fixed clock, real threaded server, Phone = mini app at 390x844).
"""
import pathlib
import re
import sys

_HERE = pathlib.Path(__file__).resolve().parent
for sub in ("matchcode", "renterui6", "renterui5", "renterui2", "s9one", "s9", "c2", "viewdone", "s5s12", "cb3",
            "contactlog", "clientbot", "compare"):
    p = str(_HERE.parent / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

ROOT = _HERE.parent.parent.parent
V2 = ROOT / "webapp" / "static" / "v2"
LANGS = ("en", "vi", "ru", "zh", "ko")

SCRIPT = {
    "ru": re.compile(r"[Ѐ-ӿ]"),
    "zh": re.compile(r"[一-鿿]"),
    "ko": re.compile(r"[가-힯]"),
    "vi": re.compile(r"[ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữựỳỵỷỹ]", re.I),
}


def written_in(lang, text):
    """True when ``text`` is visibly in ``lang`` (script check; en = plain ASCII letters, no other script)."""
    text = str(text or "")
    if lang == "en":
        return bool(re.search(r"[A-Za-z]", text)) and not any(p.search(text) for p in SCRIPT.values())
    return bool(SCRIPT[lang].search(text))


def ru_form(n, one, few, many):
    """Reference Russian count form (1/21 one, 2-4/22 few, 0/5-20/11-14 many) for expectations only."""
    if n % 10 == 1 and n % 100 != 11:
        return one
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14):
        return few
    return many
