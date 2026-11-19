"""PRODFIX 19/11 (bot khach truoc prod): dung chung harness bot khach cua tests/acceptance/clientbot."""
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
for _sub in ("clientbot", "groupe"):
    _p = str(_HERE.parent / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cb_harness import env  # noqa: E402,F401
