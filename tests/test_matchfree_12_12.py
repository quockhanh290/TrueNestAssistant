"""MATCHFREE 12/12/2026 (Khanh): match_notice is open to the Free plan; the old wording is gone."""
import os
import shutil
import tempfile
from pathlib import Path
from unittest.mock import patch

import pytest

from core import config
import db
from db import gate

ROOT = Path(__file__).resolve().parents[1]

OLD_PHRASES = [
    "thông báo match", "match alerts", "Cảnh báo ngay khi có nguồn nhà mới phù hợp",
    "thông báo khi có căn mới phù hợp với khách", "alerts when a new home matches a client",
    "alerts when a new listing matches a client", "new-match alerts",
]


@pytest.fixture
def db_path():
    directory = tempfile.mkdtemp(prefix="tn_matchfree_")
    path = os.path.join(directory, "gate.db")
    with patch.object(config, "DB_PATH", path):
        db.init_db()
        yield path
    shutil.rmtree(directory, ignore_errors=True)


def test_free_broker_is_not_refused_match_notice(db_path):
    uid = 7101
    db.get_or_create_broker(uid, "free", "Free")
    db.set_tier(uid, "free")
    assert gate.FEATURE_TIER["match_notice"] == "free"
    assert gate.feature_refusal(uid, "match_notice") is None


def _files():
    for rel in ["bot.py", "db/brokers.py", "webapp/premium_page.py", "landing/src/strings.json"]:
        yield ROOT / rel
    for d in ["core", "docs/legal/current"]:
        for p in sorted((ROOT / d).rglob("*")):
            if p.is_file() and p.suffix in {".py", ".json", ".md"}:
                yield p


def test_old_wording_is_gone():
    hits = []
    for p in _files():
        low = p.read_text(encoding="utf-8").lower()
        for ph in OLD_PHRASES:
            if ph.lower() in low:
                hits.append((str(p.relative_to(ROOT)), ph))
    assert not hits, hits
