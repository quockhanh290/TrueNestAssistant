"""RAWDESC3 acceptance harness (08/11/2026). Spec: .coord/rawdesc3/spec.md

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only (codex_rules R21).

Design under test (owner 08/11, "AI trích, máy kiểm"): the AI returns features, each with a VERBATIM quote
from the post; the machine keeps a feature only when its quote really is in the post, then builds the
Mô tả text itself from the kept features (no free sentence from the AI reaches the listing).

* Every test gets its OWN temporary SQLite file; config.DB_PATH is pointed there and checked.
* No real AI call: urllib.request.urlopen is replaced by FakeAnthropic, real HTTPS connections are refused.
* The test post below is synthetic (written for this folder). It is NOT taken from measure-50, holdout-1,
  holdout-2 or any future holdout set.
"""
from contextlib import closing
import http.client
import importlib
import json
import pathlib
import re
import sqlite3
import sys
import urllib.request

import pytest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

BROKER = 7311
FAKE_KEY = "sk-ant-RAWDESC3-FAKE-KEY-never-real"
REAL_DB = str((pathlib.Path(r"D:\TrueNest\TrueNestAssistant") / "broker_bot.db").resolve()).lower()

# Synthetic forwarded post. Note the double space and capitals in the pool line, the comma/& list,
# the one-word "Elevator" line, the "pool table" trap, the contact lines and the known street/district/price.
RAW = (
    "🌊 RIVERSIDE 2BR APARTMENT | SON TRA | 14M 🌿\n"
    "📍 Bach Dang street, near Dragon Bridge\n\n"
    "✅ Rooftop  SWIMMING pool with city view\n"
    "✅ Gym, Sauna & Jacuzzi\n"
    "✅ Elevator\n"
    "✅ Basement parking for cars\n"
    "✨ Big balcony facing the Han river, bathtub in master bedroom.\n"
    "🛒 5 minutes walk to Han market\n"
    "🎱 Big pool table in the lobby\n"
    "💰 14M VND/month, includes management fee\n"
    "👀 Message PT to arrange a viewing.\n"
    "📲 Zalo / WhatsApp: +84 796 795 542 (PT)\n"
)

PARSED = {
    "price_vnd": 14_000_000, "primary_phone": "0796795542", "street": "Bạch Đằng", "district": "Sơn Trà",
    "bedrooms": 2, "bathrooms": 2, "property_type": "apartment", "furnishing": "full",
}

# Real features: every quote below is in RAW (some differ in case / spacing / punctuation only).
POOL = {"vi": "hồ bơi trên sân thượng nhìn ra thành phố", "quote": "Rooftop swimming POOL with city view"}
GYM = {"vi": "phòng gym", "quote": "Gym"}
SAUNA = {"vi": "phòng xông hơi", "quote": "sauna"}
ELEVATOR = {"vi": "thang máy", "quote": "elevator"}
PARKING = {"vi": "hầm đậu ô tô", "quote": "basement parking for cars"}
BALCONY = {"vi": "ban công rộng nhìn ra sông Hàn", "quote": "big balcony facing the Han river"}
BATHTUB = {"vi": "bồn tắm trong phòng ngủ chính", "quote": "bathtub in master bedroom"}
MARKET = {"vi": "5 phút đi bộ ra chợ Hàn", "quote": "5 minutes walk to Han market"}

VI_MARKS = "ăâêôơưđàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ"


def need(module, attr=None):
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        pytest.fail(f"{module} chưa có (RAWDESC3 spec): {exc}")
    if attr is None:
        return mod
    if not hasattr(mod, attr):
        pytest.fail(f"{module}.{attr} chưa có (RAWDESC3 spec)")
    return getattr(mod, attr)


class _Resp:
    def __init__(self, payload):
        self._raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    def read(self, *a):
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class FakeAnthropic:
    """Stands in for api.anthropic.com. ``reply``: a list of feature dicts (sent as {"features": [...]}),
    a dict (sent as JSON as is), a raw string (the model text), or an Exception to raise."""

    def __init__(self):
        self.reply = [POOL, BALCONY]
        self.calls = []

    def __call__(self, req, *args, **kwargs):
        url = req.full_url if hasattr(req, "full_url") else str(req)
        assert "anthropic.com" in url, url
        self.calls.append(json.loads(req.data.decode("utf-8")))
        reply = self.reply
        if isinstance(reply, Exception):
            raise reply
        if isinstance(reply, list):
            text = json.dumps({"features": reply}, ensure_ascii=False)
        elif isinstance(reply, dict):
            text = json.dumps(reply, ensure_ascii=False)
        else:
            text = reply
        return _Resp({"content": [{"type": "text", "text": text}],
                      "usage": {"input_tokens": 1100, "output_tokens": 180}})


class World:
    def __init__(self, monkeypatch, path):
        from core import config
        import db
        self.mp, self.path, self.db = monkeypatch, path, db
        monkeypatch.setattr(config, "DB_PATH", path)
        monkeypatch.setattr(config, "UNLIMITED_TELEGRAM_IDS", frozenset(), raising=False)
        assert str(pathlib.Path(config.DB_PATH).resolve()).lower() != REAL_DB
        monkeypatch.delenv("DESC_AI_DAILY_CAP", raising=False)
        monkeypatch.setenv("DESC_AI", "1")
        monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_KEY)
        monkeypatch.delenv("ANTHROPIC_WORKSPACE_ID", raising=False)
        monkeypatch.setenv("LISTING_AI", "0")
        monkeypatch.setenv("TRANSLATION_ENABLED", "0")
        # RAWDESC4 (08/11): English posts now take the machine road. These tests check the AI road with an
        # English test post, so the road is forced to AI here; the road choice itself is tested in rawdesc4/.
        import db.rawdesc as _rawdesc
        monkeypatch.setattr(_rawdesc, "is_vietnamese", lambda source: True, raising=False)
        self.ai = FakeAnthropic()
        monkeypatch.setattr(urllib.request, "urlopen", self.ai)

        def _no_network(*a, **k):
            raise AssertionError("RAWDESC3 tests must never open a real HTTPS connection")
        monkeypatch.setattr(http.client.HTTPSConnection, "connect", _no_network)
        db.init_db(path)
        db.get_or_create_broker(BROKER, username="rawdesc3", display_name="Rawdesc3", path=path)
        try:
            from db import settings
            settings._invalidate(path)
        except Exception:
            pass

    def listing(self, raw=RAW, parsed=None):
        p = dict(PARSED if parsed is None else parsed)
        p["description"] = ""
        lid = self.db.create_listing(BROKER, raw_text=raw, photo_file_ids=["AgADfileRAWDESC3"],
                                     parsed=p, status="submitted", path=self.path)
        return self.db.get_listing(lid, self.path)

    def draft(self, features, raw=RAW, parsed=None):
        """Run THE shared function once with the fake AI answering ``features``."""
        rawdesc = need("db.rawdesc", "draft_from_source")
        self.ai.reply = features
        listing = self.listing(raw=raw, parsed=parsed)
        out = need("db.rawdesc").draft_from_source(listing, door="rewrite", path=self.path)
        assert isinstance(out, dict) and {"ok", "kind", "text"} <= set(out), out
        return out

    def last_call_row(self):
        with closing(sqlite3.connect(self.path)) as conn, conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute("SELECT * FROM desc_ai_calls ORDER BY id DESC LIMIT 1").fetchone()
        assert row is not None, "draft_from_source must write one desc_ai_calls row per AI call"
        return dict(row)


@pytest.fixture
def world(monkeypatch, tmp_path):
    return World(monkeypatch, str(tmp_path / "rawdesc3.db"))


def sentences(text):
    """Sentence count the way a reader sees it: '.', '!' or '?' followed by a space or the end."""
    return [s for s in re.split(r"(?<=[.!?])(?:\s+|$)", text.strip()) if s.strip()]


def has_vi_mark(text):
    return any(ch in VI_MARKS for ch in text.lower())
