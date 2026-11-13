"""Dua cac thu muc chu de (xem .coord/reorg/mapping.json) vao sys.path.

Cac module van import bang ten cu (`import feat_intake`); chi vi tri tep thay doi.
Thu muc chu de dat SAU goc repo de db/ (package) van che db.py (shim cu) nhu truoc.
Dat them PYTHONPATH de tien trinh con (subprocess) cung thay.
"""
import os
import sys
from pathlib import Path

ROOT = os.path.dirname(os.path.abspath(__file__))
TOPIC_DIRS = ('core', 'tgkit', 'ai', 'geo', 'media', 'intake', 'moderation', 'listings', 'broker_clients', 'reminders', 'account', 'renter')
PATHS = [os.path.join(ROOT, d) for d in TOPIC_DIRS]


def _install():
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)
    for p in PATHS:
        if p not in sys.path:
            sys.path.append(p)
    env = [p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p]
    want = [ROOT] + PATHS
    if env[:len(want)] != want:
        os.environ["PYTHONPATH"] = os.pathsep.join(want + [p for p in env if p not in want])


def root_py(root=None, pattern="*.py"):
    """Thay cho root.glob("*.py"): tep o goc + moi thu muc chu de (cung thu tu on dinh)."""
    base = Path(root) if root is not None else Path(ROOT)
    out = sorted(base.glob(pattern))
    for d in TOPIC_DIRS:
        out.extend(sorted((base / d).glob(pattern)))
    return out


_install()
