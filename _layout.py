"""Tien ich bo cuc (KHONG con dung sys.path / PYTHONPATH).

Cac thu muc chu de (xem .coord/reorg/mapping.json) la package that: `from intake import feat_intake`.
File nay chi con giu TOPIC_DIRS + root_py() cho test/script can quet toan bo *.py cua ma nguon
(thay cho `root.glob("*.py")` vi tep da nam trong thu muc chu de).
"""
from pathlib import Path

ROOT = str(Path(__file__).resolve().parent)
TOPIC_DIRS = ('core', 'tgkit', 'ai', 'geo', 'media', 'intake', 'moderation', 'listings', 'broker_clients', 'reminders', 'account', 'renter')


def root_py(root=None, pattern="*.py"):
    """Thay cho root.glob("*.py"): tep o goc + moi thu muc chu de (cung thu tu on dinh)."""
    base = Path(root) if root is not None else Path(ROOT)
    out = sorted(base.glob(pattern))
    for d in TOPIC_DIRS:
        out.extend(sorted((base / d).glob(pattern)))
    return out
