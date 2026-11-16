"""DESCFIX acceptance harness (09/11/2026). Owner-approved spec D1/D2 (09/11), see the coordinator's brief.

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only (codex_rules R21). The strict xfail markers
(reason "DESCFIX chưa code") are removed by the gate once the code lands.

THE FUNCTION THE CODER MUST PROVIDE
    db.rawdesc.filtered_source(raw_text: str) -> str
        The ONLY text the description AI receives for a post (draft_from_source passes it to
        desc_ai.call_model on the AI road) and the text has_source() measures:
          has_source(listing) == (letters in filtered_source(listing["raw_text"]) >= MIN_SOURCE_LETTERS).
        It is the post with every contact piece cut out, cut by SENTENCE/SEGMENT around the contact word,
        never by whole line: segments are separated by sentence ends, new lines, " - ", "|", ",", "–", "—",
        emoji/bullets, and a segment with no separator before the contact word keeps the words before it.
        It must contain no phone number (any grouping), no zalo/whatsapp/telegram/viber word, no link, no
        @handle and none of contact_names(raw_text). The describing words of the post stay.

DATA
* ``holdout4_items.jsonl`` = the 60 holdout-4 posts (.coord/rawdesc/holdout-4/items.jsonl, a SEEN set: it was
  used to tune RAWDESC4, so numbers on it are a development check, not a blind gate). Every phone number's
  digits after the first three and every @handle / t.me link were replaced by fake ones with the SAME shape
  (grouping, separators, +84/0 prefix), so has_source, the language rule and contact_names behave as on the
  original (checked when the file was made: same no-source list, same 40 posts with a phone).
* Measured on main 808f005 (09/11): has_source is False for 23 posts
  (#2,3,8,16,19,22,23,27,29,30,32,34,36,37,41,42,43,50,51,54,55,56,60). The grader's "empty 3 times" list has 24:
  the extra #53 has a source but goes down the machine road and finds no amenity ("Available now", "No pets").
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

BROKER = 7509
FAKE_KEY = "sk-ant-DESCFIX-FAKE-KEY-never-real"
REAL_DB = str((pathlib.Path(r"D:\TrueNest\TrueNestAssistant") / "broker_bot.db").resolve()).lower()
TODO = "DESCFIX chưa code"

# The grader's list (grade/notes.md): empty description in all three runs.
EMPTY_24 = (2, 3, 8, 16, 19, 22, 23, 27, 29, 30, 32, 34, 36, 37, 41, 42, 43, 50, 51, 53, 54, 55, 56, 60)
# What main 808f005 really does: has_source False (measured 09/11).
NO_SOURCE_ON_MAIN = tuple(n for n in EMPTY_24 if n != 53)


def need(module, attr=None):
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        pytest.fail(f"{module} chưa có (DESCFIX): {exc}")
    if attr is None:
        return mod
    if not hasattr(mod, attr):
        pytest.fail(f"{module}.{attr} chưa có (DESCFIX)")
    return getattr(mod, attr)


def load_items():
    with open(HERE / "holdout4_items.jsonl", encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    assert len(rows) == 60 and [r["n"] for r in rows] == list(range(1, 61))
    return {r["n"]: r for r in rows}


# ----------------------------------------------------------------------------- the test's own leak detectors
# Written here, independent of the product regexes, so a hole shared by the product's regexes is still caught.
_RUN = re.compile(r"\+?\d+(?:[\s.\-()]{1,3}\d+)*")


def vn_phones(text):
    """Every Vietnamese phone number in ``text``, any grouping: consecutive digit groups (joined by up to three
    spaces/dots/dashes/brackets) whose digits make 9-11 digits starting 0[1-9] or 84.
    Catches 0905123456, 0905 123 456, 09.05.12.34.56, +84 905 123 456, +84 7666 17590, 84 89 822 00 37."""
    found = []
    for m in _RUN.finditer(text or ""):
        groups = list(re.finditer(r"\d+", m.group(0)))
        for i in range(len(groups)):
            acc = ""
            for j in range(i, len(groups)):
                acc += groups[j].group(0)
                if len(acc) > 11:
                    break
                if 9 <= len(acc) <= 11 and re.match(r"0[1-9]|84", acc):
                    found.append(m.group(0)[groups[i].start():groups[j].end()])
    return found


_APPS = re.compile(r"zalo|whats\s?app|telegram|viber", re.I)
_LINK = re.compile(r"https?://|www\.|t\.me/|wa\.me/|\b[\w-]+\.(?:com|vn|net|org|homes|gl|ly)\b", re.I)
_HANDLE = re.compile(r"(?<![\w.])@\w")


def leaks(filtered, raw):
    """List of what must not be in the filtered source (empty list = clean)."""
    rawdesc = need("db.rawdesc")
    bad = []
    if rawdesc._PHONE_RUN.search(filtered):
        bad.append(("_PHONE_RUN", rawdesc._PHONE_RUN.search(filtered).group(0)))
    bad += [("phone", p) for p in vn_phones(filtered)]
    bad += [("app", m.group(0)) for m in _APPS.finditer(filtered)]
    bad += [("link", m.group(0)) for m in _LINK.finditer(filtered)]
    bad += [("handle", m.group(0)) for m in _HANDLE.finditer(filtered)]
    for name in rawdesc.contact_names(raw):
        flags = 0 if len(name) <= 3 else re.I
        if re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", filtered, flags):
            bad.append(("name", name))
    return bad


def letters(text):
    return sum(1 for ch in text or "" if ch.isalpha())


# ----------------------------------------------------------------------------- the draft world (no network)
# Same English post and expected machine text as tests/acceptance/rawdesc4 (machine road must not change).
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

# A Vietnamese post written as ONE line (the RID shape that made has_source False).
RAW_VI_ONE_LINE = (
    "🏡 Cho thuê căn hộ 2 phòng ngủ đường Hà Bổng, Sơn Trà, có hồ bơi vô cực trên tầng thượng, phòng gym, "
    "ban công lớn nhìn ra biển. 💰 Giá 12 triệu/tháng 📞 Liên hệ Zalo chị Hạnh 0905 123 456 để xem nhà"
)
PARSED = {"price_vnd": 12_000_000, "bedrooms": 2, "property_type": "apartment", "district": "Sơn Trà"}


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

        def _no_urlopen(*a, **k):
            raise AssertionError("DESCFIX tests must never call the real API")
        monkeypatch.setattr(urllib.request, "urlopen", _no_urlopen)

        def _no_network(*a, **k):
            raise AssertionError("DESCFIX tests must never open a real HTTPS connection")
        monkeypatch.setattr(http.client.HTTPSConnection, "connect", _no_network)
        from ai import desc_ai
        self.calls = []
        self.reply = []

        def fake_call_model(source, known, *a, **k):
            self.calls.append({"source": source, "known": known})
            return list(self.reply)
        monkeypatch.setattr(desc_ai, "call_model", fake_call_model)
        monkeypatch.setattr(desc_ai, "last_cost_usd", lambda: 0.0)
        db.init_db(path)
        db.get_or_create_broker(BROKER, username="descfix", display_name="Descfix", path=path)
        try:
            from db import settings
            settings._invalidate(path)
        except Exception:
            pass

    def draft(self, raw, parsed=None, reply=None):
        if reply is not None:
            self.reply = reply
        p = dict(PARSED if parsed is None else parsed)
        p["description"] = ""
        lid = self.db.create_listing(BROKER, raw_text=raw, photo_file_ids=["AgADfileDESCFIX"],
                                     parsed=p, status="submitted", path=self.path)
        listing = self.db.get_listing(lid, self.path)
        out = need("db.rawdesc", "draft_from_source")(listing, door="rewrite", path=self.path)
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
    return World(monkeypatch, str(tmp_path / "descfix.db"))
