"""SEC3b acceptance harness (round 0, Opus, 11/11/2026). Spec: tests/acceptance/sec3b/spec.md

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only (R21).  Exception: after the owner approves section 5 of the
spec, the coordinator changes the PENDING-APPROVAL constants below (and only them).

Bot tests reuse the PRONOUN harness (tests/acceptance/pronoun/pron_harness.py): own temporary SQLite file,
real bot.on_text / feat_intake.on_photo, clock = time.time + h.offset, nothing reaches Telegram.
Web tests reuse the SEC1 fixture (real webapp.server on 127.0.0.1, signed initData).
"""
import datetime as dt
import importlib
import pathlib
import re
import sys
import urllib.request

import pytest

HERE = pathlib.Path(__file__).resolve().parent
for p in (str(HERE.parent / "pronoun"), str(HERE.parent / "rawdesc"), str(HERE.parent / "sec1"),
          str(HERE.parents[2])):
    if p not in sys.path:
        sys.path.insert(0, p)

# ---- APPROVED 11/11/2026 (spec section 5) — the only place these numbers / sentences live in the tests -------------
OFFTOPIC_REPEAT = 5            # Q1: off-topic texts within the window that make one strike
OFFTOPIC_WINDOW_MIN = 60       # Q1: sliding window, minutes
PHOTO_DAILY_CAP = 500          # Q4 (owner 11/11: 500, not the proposed 300): photos per broker per Vietnam day, bot + mini app together
REDIRECT_EN = ("I only handle rental listings 🏠 Send me a listing (text or photos), "
               "or tap “☰ Trang chính” below to see what I can do.")                                   # Q2
REDIRECT_VI = ("Em chỉ nhận tin cho thuê nhà 🏠 Gửi bài cho thuê (chữ hoặc ảnh) cho em, "
               "hoặc bấm ☰ Trang chính bên dưới để xem các việc em làm được nhé.")                  # Q2
PHOTO_CAP_EN = ("Today's photo limit ({cap} photos) is reached. Photos sent from now on are not saved; "
                "please send them again tomorrow.")                                          # Q5
PHOTO_CAP_VI = "Hôm nay đã đủ {cap} ảnh, ảnh gửi thêm em chưa lưu được. Mai gửi lại giúp em nhé."  # Q5
# -------------------------------------------------------------------------------------------------------------------

VN = dt.timezone(dt.timedelta(hours=7))
SCRIPTS = {"ru": re.compile(r"[Ѐ-ӿ]"), "zh": re.compile(r"[一-鿿]"),
           "ko": re.compile(r"[가-힯]")}
PRONOUN_WORDS = re.compile(r"(?<![\wÀ-ỹ])(anh|chị|bạn)(?![\wÀ-ỹ])", re.I)


def need(module, attr=None):
    """New SEC3b product code: missing = a clear failure in that test (not a collection error)."""
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        pytest.fail(f"{module} chưa có (SEC3b spec): {exc}")
    if attr is not None and not hasattr(mod, attr):
        pytest.fail(f"{module}.{attr} chưa có (SEC3b spec)")
    return getattr(mod, attr) if attr else mod


def setting(key):
    from db import settings
    try:
        return settings.get(key)
    except Exception as exc:  # unknown key
        pytest.fail(f"cài đặt {key} chưa có trong db/settings.py (SEC3b spec): {exc!r}")


class NetSpy:
    """Every outgoing HTTP request (all AI modules go through urllib.request.urlopen) is recorded and refused."""

    def __init__(self, mp):
        self.calls = []

        def refuse(req, *a, **k):
            self.calls.append(getattr(req, "full_url", req))
            raise OSError("SEC3b test: network refused")
        mp.setattr(urllib.request, "urlopen", refuse)


def bot_world(monkeypatch, tmp_path, langs=None):
    """PRONOUN harness whose fake users carry a Telegram language_code (langs: {uid: code})."""
    import pron_harness
    langs = langs if langs is not None else {}

    class LangUser(pron_harness.FakeUser):
        def __init__(self, uid, full_name=None):
            super().__init__(uid, full_name)
            self.language_code = langs.get(uid)

    monkeypatch.setattr(pron_harness, "FakeUser", LangUser)
    h = pron_harness.Harness(monkeypatch, tmp_path, name="sec3b.db")
    h.langs = langs
    h.net = NetSpy(monkeypatch)
    return h


def events(uid, kind):
    import db
    return db.count_recent_spam_events(uid, kind, hours=24)


def strikes(uid):
    import db
    return db.get_spam_status(uid)["strikes"]
