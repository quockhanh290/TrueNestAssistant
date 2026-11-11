"""RUIFIX8 acceptance harness (Opus round 0, 11/11/2026). Spec: _spec_ruifix8.md (worktree root).

R21: the coder must not edit, rename, skip or xfail anything in this folder. If a test looks wrong, stop and report.
Worlds are borrowed, not rebuilt: deal30 (groupb fake bots + temp DB), renterui6 / s9one (CB3 world, Phone at 390 px),
matchcode (fresh temp DB). Missing product functions are reached with getattr so they fail as AssertionError.
"""
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
for sub in ("ruifix7", "matchcode", "renterui6", "renterui5", "renterui2", "s9one", "s9", "c2", "viewdone", "s5s12",
            "cb3", "contactlog", "clientbot", "compare", "deal30", "groupb"):
    p = str(_HERE.parent / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

ROOT = _HERE.parent.parent.parent
V2 = ROOT / "webapp" / "static" / "v2"
LANGS = ("en", "vi", "ru", "zh", "ko")


def need(module, name):
    import importlib
    mod = importlib.import_module(module)
    fn = getattr(mod, name, None)
    assert fn is not None, f"RUIFIX8: {module}.{name} is missing"
    return fn
