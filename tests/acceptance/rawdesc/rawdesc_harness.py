"""RAWDESC acceptance harness (08/11/2026). Spec: .coord/rawdesc/code-spec.md

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only (codex_rules R21).

* Every test gets its OWN temporary SQLite file; config.DB_PATH is pointed there and checked, so no test can
  touch broker_bot.db.
* No real AI call can happen: urllib.request.urlopen is replaced by FakeAnthropic, and every real HTTPS
  connection is refused.  The fake records each request body so tests can check what is sent to the AI.
* New product code (desc_ai, db.rawdesc, the DESC_AI settings) is reached through need(): missing = a clear
  failure in that test, not a collection error for the folder.
"""
import http.client
import importlib
import io
import json
import pathlib
import sys
import urllib.error
import urllib.request
from types import SimpleNamespace

import pytest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

BROKER = 7301
OTHER = 7302
ADMIN = 7300
FAKE_KEY = "sk-ant-RAWDESC-FAKE-KEY-never-real"
REAL_DB = str((pathlib.Path(r"D:\TrueNest\TrueNestAssistant") / "broker_bot.db").resolve()).lower()

# A realistic forwarded post (shape of measure-50 #30, words changed).  Contact handle "PT", phone, @handle.
RAW_EN = (
    "🔥🏡 PREMIUM 2BR | HOA XUAN | FULLY FURNISHED | 14M 🌿\n"
    "📍 Con Dau 18 – Hoa Xuan, Da Nang\n\n"
    "✨ Quiet street, big balcony facing the river and a private bathtub.\n"
    "🛏️ 2 Bedrooms\n"
    "⚡ Electric vehicles welcome\n"
    "💰 14M VND/month\n\n"
    "👀 Viewing available — message PT to arrange a viewing.\n"
    "📲 Zalo / WhatsApp / Telegram: +84 796 795 542 (PT)\n"
    "💬 Telegram: @PTproperty\n"
)
RAW_SHORT = "2PN 12tr 0905123456"          # no letters worth describing -> AI is never called

PARSED_FULL = {
    "price_vnd": 14_000_000, "primary_phone": "0796795542", "district": "Cẩm Lệ", "ward": "Hòa Xuân",
    "building_name": "Con Dau 18", "bedrooms": 2, "bathrooms": 2, "property_type": "house",
    "furnishing": "full", "available_from": "2026-12-01", "min_lease_months": 6, "deposit_months": 1,
    "pet_policy": "not_allowed",
}

# RAWDESC3 (owner 08/11, .coord/rawdesc3/spec.md): the AI answers {"features": [{vi, quote}]}; every quote
# below is verbatim in RAW_EN, so the machine check keeps both.  GOOD = the vi phrases the composed Mô tả
# must contain (the machine builds the sentence; tests check the phrases, not the template).
GOOD_FEATURES = [
    {"vi": "ban công rộng nhìn ra sông", "quote": "big balcony facing the river"},
    {"vi": "bồn tắm riêng", "quote": "a private bathtub"},
]
GOOD = [f["vi"] for f in GOOD_FEATURES]


def need(module, attr=None):
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        pytest.fail(f"{module} chưa có (RAWDESC code-spec): {exc}")
    if attr is None:
        return mod
    if not hasattr(mod, attr):
        pytest.fail(f"{module}.{attr} chưa có (RAWDESC code-spec)")
    return getattr(mod, attr)


class _Resp:
    def __init__(self, payload, status=200):
        self.status = status
        self._raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")

    def read(self, *a):
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


class FakeAnthropic:
    """Stands in for api.anthropic.com.  ``reply`` is a list of feature dicts (sent as {"features": [...]}),
    a raw string (model text), an Exception instance to raise, or a callable(body) returning one of those."""

    def __init__(self):
        self.reply = [dict(f) for f in GOOD_FEATURES]
        self.calls = []          # parsed JSON request bodies
        self.headers = []

    def __call__(self, req, *args, **kwargs):
        url = req.full_url if hasattr(req, "full_url") else str(req)
        assert "anthropic.com" in url, url
        body = json.loads(req.data.decode("utf-8"))
        self.calls.append(body)
        self.headers.append(dict(req.header_items()))
        reply = self.reply(body) if callable(self.reply) else self.reply
        if isinstance(reply, Exception):
            raise reply
        text = reply if isinstance(reply, str) else json.dumps({"features": reply}, ensure_ascii=False)
        return _Resp({"content": [{"type": "text", "text": text}],
                      "usage": {"input_tokens": 1500, "output_tokens": 90}})

    def sent_text(self, i=-1):
        """Everything the app sent to the model in call i (system + messages), as one string."""
        body = self.calls[i]
        parts = [json.dumps(body.get("system", ""), ensure_ascii=False)]
        parts += [json.dumps(m, ensure_ascii=False) for m in body.get("messages", [])]
        return "\n".join(parts)


def http_error(code):
    return urllib.error.HTTPError("https://api.anthropic.com/v1/messages", code, "err", {}, io.BytesIO(b"{}"))


class World:
    def __init__(self, monkeypatch, path):
        from core import config
        import db
        self.mp, self.path, self.config, self.db = monkeypatch, path, config, db
        monkeypatch.setattr(config, "DB_PATH", path)
        monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
        monkeypatch.setattr(config, "UNLIMITED_TELEGRAM_IDS", frozenset(), raising=False)
        assert str(pathlib.Path(config.DB_PATH).resolve()).lower() != REAL_DB
        for key in ("DESC_AI", "DESC_AI_DAILY_CAP"):
            monkeypatch.delenv(key, raising=False)
        monkeypatch.setenv("DESC_AI", "1")              # the feature flag ON unless a test turns it off
        monkeypatch.setenv("ANTHROPIC_API_KEY", FAKE_KEY)
        monkeypatch.delenv("ANTHROPIC_WORKSPACE_ID", raising=False)
        monkeypatch.setenv("LISTING_AI", "0")           # the parser AI never runs here
        monkeypatch.setenv("TRANSLATION_ENABLED", "0")
        # RAWDESC4 (08/11): English posts now take the machine road. These tests check the AI road with an
        # English test post, so the road is forced to AI here; the road choice itself is tested in rawdesc4/.
        import db.rawdesc as _rawdesc
        monkeypatch.setattr(_rawdesc, "is_vietnamese", lambda source: True, raising=False)
        self.ai = FakeAnthropic()
        monkeypatch.setattr(urllib.request, "urlopen", self.ai)

        def _no_network(*a, **k):
            raise AssertionError("RAWDESC tests must never open a real HTTPS connection")
        monkeypatch.setattr(http.client.HTTPSConnection, "connect", _no_network)
        db.init_db(path)
        db.get_or_create_broker(BROKER, username="rawdesc", display_name="Rawdesc", path=path)
        db.get_or_create_broker(OTHER, username="other", display_name="Other", path=path)
        try:
            from db import settings
            settings._invalidate(path)
        except Exception:
            pass

    # --- helpers -------------------------------------------------------------------------------------------
    def inline_spawn(self):
        """Background work of db.rawdesc runs inline, so a test sees its effect when the call returns."""
        rawdesc = need("db.rawdesc")
        if not hasattr(rawdesc, "_spawn"):
            pytest.fail("db.rawdesc._spawn chưa có (code-spec 3.3: the only thread starter)")
        self.mp.setattr(rawdesc, "_spawn", lambda fn, *a, **k: fn(*a, **k))
        return rawdesc

    def listing(self, raw=RAW_EN, parsed=None, description="", status="submitted", broker=BROKER):
        p = dict(PARSED_FULL if parsed is None else parsed)
        if description is not None:
            p["description"] = description
        return self.db.create_listing(broker, raw_text=raw, photo_file_ids=["AgADfileRAWDESC"],
                                      parsed=p, status=status, path=self.path)

    def draft(self, raw=RAW_EN, parsed=None):
        return self.listing(raw=raw, parsed=parsed, description=None, status="draft")

    def desc(self, lid):
        return ((self.db.get_listing(lid) or {}).get("parsed") or {}).get("description") or ""


@pytest.fixture
def world(monkeypatch, tmp_path):
    return World(monkeypatch, str(tmp_path / "rawdesc.db"))


# --- bot fakes (same shape as tests/test_descbtn.py) -------------------------------------------------------
class Query:
    def __init__(self, uid, data):
        self.from_user = SimpleNamespace(id=uid)
        self.data = data
        self.text = None
        self.reply_markup = None
        self.message = SimpleNamespace(chat_id=uid, message_id=1)

    async def answer(self, *args, **kwargs):
        pass

    async def edit_message_text(self, text, reply_markup=None, **kwargs):
        self.text, self.reply_markup = text, reply_markup


def buttons(markup):
    if markup is None:
        return []
    return [(b.text, b.callback_data) for row in markup.inline_keyboard for b in row]


def has_vi_mark(text):
    return any(ch in "ăâêôơưđàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ" for ch in text.lower())
