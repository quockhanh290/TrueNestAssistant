"""RAWDESC4 acceptance harness (08/11/2026). Spec: .coord/rawdesc4/spec.md

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only (codex_rules R21).

Design under test (owner 08/11, "Bỏ dịch, máy nhận tiện ích"):
* A Vietnamese post keeps the RAWDESC3 road: the AI lists features with verbatim quotes, the machine checks them
  and composes the labelled text.
* Any other post (English, or Vietnamese without enough accented words) NEVER reaches the AI. The machine finds
  amenities with the ONE alias table (data/listing_aliases.json through listing_codes.match_field) and writes
  fixed Vietnamese labels in the same "Tiện ích: … Trong căn: … Ngoài ra: …" form. No translation, no API call.

* Every test gets its OWN temporary SQLite file; config.DB_PATH is pointed there and checked.
* No real AI call: urllib.request.urlopen is replaced by FakeAnthropic (it counts calls), real HTTPS is refused.
* The synthetic posts below were written for this folder. ``holdout3_sources.jsonl`` holds the 60 holdout-3
  posts (phones, links, handles, contact lines and contact names removed) with the salient amenities the
  holdout-3 verdict counted (.coord/rawdesc/holdout-3/amen.py, copied rules). Holdout-3 is now a SEEN set:
  numbers on it are a development check, not a blind gate.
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

BROKER = 7411
FAKE_KEY = "sk-ant-RAWDESC4-FAKE-KEY-never-real"
REAL_DB = str((pathlib.Path(r"D:\TrueNest\TrueNestAssistant") / "broker_bot.db").resolve()).lower()

# ----------------------------------------------------------------------------- the label table (spec §3)
# Written here independently of the product so a wrong label in the product is caught. Group label -> the
# ONLY phrases the machine road may write under it.
ALLOWED = {
    "Tiện ích": {"hồ bơi", "gym", "xông hơi", "jacuzzi", "spa", "thang máy", "chỗ đậu xe", "khu BBQ",
                 "sân thượng", "sân vườn", "sân", "an ninh", "bảo vệ", "camera an ninh"},
    "Trong căn": {"ban công", "bồn tắm", "máy giặt", "máy sấy", "nội thất đầy đủ", "nội thất cơ bản"},
    "Ngoài ra": {"view biển", "view sông", "view thành phố", "view núi", "view cầu", "view công viên/cây xanh",
                 "view hồ bơi", "view hồ", "view đường phố", "view toàn cảnh",
                 "cho nuôi thú cưng", "dọn phòng", "dịch vụ giặt"},
}
GROUP_ORDER = ["Tiện ích", "Trong căn", "Ngoài ra"]

# Synthetic English post. Traps: "Rooftop swimming pool" (rooftop is the pool's place, not a separate
# rooftop), "dishwasher" (not a washing machine), "pool table", contact line with a name.
RAW_EN = (
    "✨ MODERN 2BR APARTMENT | AN THUONG | 15M ✨\n"
    "📍 An Thuong 4 street, Ngu Hanh Son\n"
    "✅ Rooftop swimming pool & gym\n"
    "✅ Elevator, basement parking\n"
    "✅ Big balcony, washing machine and dishwasher\n"
    "🎱 Pool table in the lobby\n"
    "🐾 Pet-friendly\n"
    "🧹 Weekly cleaning included\n"
    "💰 15M VND/month\n"
    "📲 Zalo: +84 905 123 456 (Ms. Lan)\n"
)
EXPECTED_EN = ("Tiện ích: hồ bơi, gym, thang máy, chỗ đậu xe. Trong căn: ban công, máy giặt. "
               "Ngoài ra: cho nuôi thú cưng, dọn phòng.")

# English post with nothing the table knows.
RAW_EN_PLAIN = (
    "1BR APARTMENT FOR RENT IN SON TRA\n"
    "Cozy and bright apartment, quiet neighbourhood, good for a single person or a couple.\n"
    "Available from next week. 8M VND/month.\n"
)

# Vietnamese post (AI road). The quote below is in it verbatim.
RAW_VI = (
    "🏡 Cho thuê căn hộ 2 phòng ngủ đường Hà Bổng, Sơn Trà\n"
    "✅ Có hồ bơi vô cực trên tầng thượng, phòng gym\n"
    "✅ Thang máy, hầm để xe rộng\n"
    "✅ Ban công lớn nhìn ra biển\n"
    "💰 Giá 12 triệu/tháng, liên hệ chính chủ\n"
)
VI_POOL = {"vi": "hồ bơi vô cực", "quote": "hồ bơi vô cực trên tầng thượng"}

PARSED = {"price_vnd": 15_000_000, "bedrooms": 2, "property_type": "apartment", "district": "Ngũ Hành Sơn"}


def need(module, attr=None):
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        pytest.fail(f"{module} chưa có (RAWDESC4 spec): {exc}")
    if attr is None:
        return mod
    if not hasattr(mod, attr):
        pytest.fail(f"{module}.{attr} chưa có (RAWDESC4 spec)")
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
    def __init__(self):
        self.reply = [VI_POOL]
        self.calls = []

    def __call__(self, req, *args, **kwargs):
        url = req.full_url if hasattr(req, "full_url") else str(req)
        assert "anthropic.com" in url, url
        self.calls.append(json.loads(req.data.decode("utf-8")))
        text = json.dumps({"features": self.reply}, ensure_ascii=False)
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
        self.ai = FakeAnthropic()
        monkeypatch.setattr(urllib.request, "urlopen", self.ai)

        def _no_network(*a, **k):
            raise AssertionError("RAWDESC4 tests must never open a real HTTPS connection")
        monkeypatch.setattr(http.client.HTTPSConnection, "connect", _no_network)
        db.init_db(path)
        db.get_or_create_broker(BROKER, username="rawdesc4", display_name="Rawdesc4", path=path)
        self.settings_reset()

    def settings_reset(self):
        try:
            from db import settings
            settings._invalidate(self.path)
        except Exception:
            pass

    def listing(self, raw=RAW_EN, parsed=None):
        p = dict(PARSED if parsed is None else parsed)
        p["description"] = ""
        lid = self.db.create_listing(BROKER, raw_text=raw, photo_file_ids=["AgADfileRAWDESC4"],
                                     parsed=p, status="submitted", path=self.path)
        return self.db.get_listing(lid, self.path)

    def draft(self, raw=RAW_EN, parsed=None, reply=None):
        need("db.rawdesc", "draft_from_source")
        if reply is not None:
            self.ai.reply = reply
        listing = self.listing(raw=raw, parsed=parsed)
        out = need("db.rawdesc").draft_from_source(listing, door="rewrite", path=self.path)
        assert isinstance(out, dict) and {"ok", "kind", "text"} <= set(out), out
        return out

    def call_rows(self):
        with closing(sqlite3.connect(self.path)) as conn, conn:
            try:
                return conn.execute("SELECT COUNT(*) FROM desc_ai_calls").fetchone()[0]
            except sqlite3.OperationalError:
                return 0


@pytest.fixture
def world(monkeypatch, tmp_path):
    return World(monkeypatch, str(tmp_path / "rawdesc4.db"))


def parse_labelled(text):
    """'Tiện ích: a, b. Trong căn: c.' -> [("Tiện ích", ["a", "b"]), ("Trong căn", ["c"])]; fails on any other shape."""
    out = []
    rest = (text or "").strip()
    rx = re.compile(r"(Tiện ích|Trong căn|Ngoài ra): ([^.]+)\.(?:\s+|$)")
    while rest:
        m = rx.match(rest)
        assert m, f"not the labelled form at: {rest!r} (full text {text!r})"
        out.append((m.group(1), [p.strip() for p in m.group(2).split(",")]))
        rest = rest[m.end():]
    return out


def foreign_phrases(text):
    """Every phrase that is not in the allowed set of its group, or sits under a wrong / repeated / out-of-order label."""
    bad = []
    seen_groups = []
    for label, parts in parse_labelled(text):
        if label in seen_groups or (seen_groups and GROUP_ORDER.index(label) < GROUP_ORDER.index(seen_groups[-1])):
            bad.append(("label_order", label))
        seen_groups.append(label)
        for p in parts:
            if p not in ALLOWED[label]:
                bad.append((label, p))
    return bad


def load_holdout3():
    with open(HERE / "holdout3_sources.jsonl", encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


# The holdout-3 verdict's own output check (amen.py: amenity -> what the Vietnamese text must contain).
KEPT_RX = {
    "pool": r"hồ bơi|bể bơi", "gym": r"gym|phòng tập|thể hình", "sauna": r"xông hơi|sauna",
    "jacuzzi": r"jacuzzi|bồn sục", "elevator": r"thang máy", "rooftop": r"sân thượng", "bbq": r"bbq|nướng",
    "pet": r"thú cưng|nuôi", "balcony": r"ban công", "parking": r"đậu|đỗ|gara|xe", "garden": r"vườn",
}
