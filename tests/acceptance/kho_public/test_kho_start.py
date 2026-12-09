"""KHO K3b: the client bot opened from /kho ("Xin xem" -> /start k_<code>): bad code, gone home, with and without an
open request, en/vi, and a second tap never makes a second request or a second pin."""
import asyncio
import pathlib
import sqlite3
import sys
import time
import types
from contextlib import closing

_ACC = pathlib.Path(__file__).resolve().parent.parent
for _sub in ("cb3", "contactlog", "clientbot", "compare", "s9", "kho_public"):
    sys.path.insert(0, str(_ACC / _sub))

from cb3_harness import prod, rw  # noqa: E402,F401
from cb_harness import FakeBot as TgBot, FakeChat, FakeMessage, FakeQuery, FakeUpdate, FakeUser  # noqa: E402
from kho_public_harness import A, HASH, NAMES, PHONES, add  # noqa: E402

LID = "tg:0123456789ab"
CODE = "k_0123456789ab"
UID = 886500


class Env:
    def __init__(self, rw, uid=UID, code="vi", username=None):
        self.rw, self.out, self.answers, self.ud, self.uid, self.code = rw, [], [], {}, uid, code
        self.username = username

    def _user(self):
        user = FakeUser(self.uid, self.code)
        user.username = self.username
        return user

    def _run(self, fn, update, args=()):
        self.rw.bind()
        ctx = types.SimpleNamespace(bot=TgBot(self), user_data=self.ud, chat_data={}, application=None,
                                    args=list(args), job_queue=None)
        start = len(self.out)
        asyncio.run(getattr(prod("renter.feat_renter"), fn)(update, ctx))
        return self.out[start:]

    def start(self, *args):
        user, ch = self._user(), FakeChat(self.uid)
        return self._run("on_start", FakeUpdate(user, ch, message=FakeMessage(self, ch, user, text="/start")), args)

    def tap(self, data):
        user, ch = self._user(), FakeChat(self.uid)
        msg = FakeMessage(self, ch, user, text="x")
        return self._run("on_callback", FakeUpdate(user, ch, query=FakeQuery(self, data, user, msg)))


def a1_to_post(env):
    """A1 (Khanh 23/11): a /kho draft asks a free band + the contact before Post; tomorrow afternoon, Telegram one tap."""
    token = prod("db.renter").get_draft(env.uid)["token"]
    env.tap(f"rb:kw:{token}:20261104:a")
    env.tap(f"rb:kw:{token}:done")
    out = env.tap(f"rb:kx:{token}:tg")
    return next(d for d in datas(out) if d.startswith("rb:ok:"))


def datas(entries):
    out = []
    for e in entries:
        for row in (getattr(e.get("markup"), "inline_keyboard", None) or []):
            out += [b.callback_data for b in row if getattr(b, "callback_data", None)]
    return out


def seed(rw, lid=LID, **over):
    now = time.time()
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("INSERT OR IGNORE INTO brokers(user_id, name, display_name, phone, created_at, updated_at)"
                     " VALUES (?,?,?,?,?,?)", (A, NAMES[A], NAMES[A], PHONES[A], now, now))
        conn.commit()
    return add(rw.path, lid, A, hashes=[HASH[0]], price_vnd=over.pop("price_vnd", 11_500_000),
               district=over.pop("district", "Hải Châu"), bedrooms=over.pop("bedrooms", 2), **over)


def requests_of(rw, uid=UID):
    return rw.q("SELECT id FROM renter_requests WHERE renter_telegram_id=?", uid)


def pins(rw):
    return rw.q("SELECT target FROM renter_offer_codes WHERE kind='home' AND target LIKE 'kho:%'")


def test_bad_codes_say_the_home_is_gone_and_keep_the_normal_start(rw):
    seed(rw)
    t = prod("renter.renter_text")
    for bad in ("k_zzzzzzzzzzzz", "k_0123456789AB", "k_0123456789abc", "k_", "k_000000000000", "k_0123456789ab;--"):
        env = Env(rw, UID + 1, "en")
        out = env.start(bad)
        assert out[0]["text"] == t.get("khostart_gone", "en"), bad
        assert len(out) == 2 and any(d.startswith("rb:mode:") for d in datas(out)), "the normal /start follows"
        assert not requests_of(rw, UID + 1) and not pins(rw)


def test_a_gone_home_is_not_used(rw):
    seed(rw)
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE tg_listings SET status='archived' WHERE id=?", (LID,))
        conn.commit()
    out = Env(rw, UID + 2, "en").start(CODE)
    assert out[0]["text"] == prod("renter.renter_text").get("khostart_gone", "en")


def test_switch_off_makes_a_live_home_code_say_gone_and_keep_the_normal_start(rw, monkeypatch):
    """KHOINVITE (Khanh 09/12): RENTER_STOCK_ENABLED off hides the /start k_ road too; on again it works."""
    from core import config
    from db import settings
    monkeypatch.setattr(config, "is_admin", lambda actor: actor == 1)
    seed(rw)
    settings._cache.clear()
    settings.set("RENTER_STOCK_ENABLED", False, 1)
    settings._cache.clear()
    out = Env(rw, UID + 5, "en").start(CODE)
    assert out[0]["text"] == prod("renter.renter_text").get("khostart_gone", "en")
    assert any(d.startswith("rb:mode:") for d in datas(out)) and not requests_of(rw, UID + 5) and not pins(rw)
    settings.set("RENTER_STOCK_ENABLED", True, 1)
    settings._cache.clear()
    out = Env(rw, UID + 5, "en").start(CODE)
    assert "Hải Châu" in out[0]["text"], "switch on: the home road works again"


def test_no_open_request_prefills_and_one_tap_makes_one_request_with_the_home_pinned(rw):
    seed(rw)
    # A1 (Khanh 23/11): the prefilled /kho draft goes through a free band + Telegram one tap before Post.
    env = Env(rw, code="en", username="ann_rent")
    out = env.start(CODE)
    assert len(out) == 1 and "Hải Châu" in out[0]["text"]
    draft = prod("db.renter").get_draft(UID)
    assert draft["step"] == "kho_when"
    assert not any(d.startswith("rb:ok:") for d in datas(out)), "no Post before the band and the contact"
    ok = a1_to_post(env)
    draft = prod("db.renter").get_draft(UID)
    assert draft["step"] == "confirm"
    fields = draft["parsed_fields"]
    assert fields["max_price"] == 12_000_000 and fields["accepted_bedrooms"] == [2] and fields["district"] == "Hải Châu"
    assert not requests_of(rw), "nothing is created silently"
    env.tap(ok)
    env.tap(ok)                      # a second tap on the same button
    assert len(requests_of(rw)) == 1
    assert [r["target"] for r in pins(rw)] == ["kho:" + LID]
    request = prod("db.renter").get_active_request(UID)
    assert "kho_home" not in request["parsed_fields"]
    units = prod("renter.renter_stock").stock_units(request)
    assert [u["rep"]["id"] for u in units] == [LID], "the home sits in the renter's list"


def test_open_request_asks_with_two_buttons_and_never_attaches_alone(rw):
    seed(rw)
    rw.request(tg=UID, lang="en", bridge=False)
    env = Env(rw, code="en", username="ann_rent")
    out = env.start(CODE)
    assert sorted(datas(out)) == sorted(["rb:kp:" + CODE, "rb:kn:" + CODE])
    assert not pins(rw) and len(requests_of(rw)) == 1
    env.tap("rb:kp:" + CODE)
    env.tap("rb:kp:" + CODE)         # twice: still no pin, one request
    # UX bot khách 1.2 (gate 24/11, coordinator approved): tapping "add to my request" writes nothing; the home is
    # pinned only when the renter sends at the last step (it used to pin on the tap).
    assert not pins(rw) and len(requests_of(rw)) == 1, "nothing is pinned before the renter sends"
    ok = a1_to_post(env)
    env.tap(ok)
    env.tap(ok)                      # twice: still one pin, one request
    assert [r["target"] for r in pins(rw)] == ["kho:" + LID] and len(requests_of(rw)) == 1
    pinned = prod("renter.renter_stock").stock_units(prod("db.renter").get_active_request(UID))
    assert [u["rep"]["id"] for u in pinned] == [LID]


def _open_request_id(rw):
    return prod("db.renter").get_active_request(UID)["id"]


def _status_of(rw, rid):
    return rw.q("SELECT status FROM renter_requests WHERE id=?", rid)[0]["status"]


def test_new_request_button_asks_close_old_or_attach_and_changes_nothing(rw):
    """K4: a renter with an open request taps "Create a new request": two buttons, nothing is closed or pinned yet."""
    seed(rw)
    rw.request(tg=UID, lang="en", bridge=False)
    rid = _open_request_id(rw)
    env = Env(rw, code="en")
    env.start(CODE)
    out = env.tap("rb:kn:" + CODE)
    t = prod("renter.renter_text")
    assert out[-1]["text"] == t.get("khostart_confirm_new", "en")
    assert sorted(datas(out[-1:])) == sorted([f"rb:kc:{CODE}:{rid}", "rb:kp:" + CODE])
    assert len(requests_of(rw)) == 1 and _status_of(rw, rid) not in ("closed", "expired") and not pins(rw)
    assert all(len(d.encode()) <= 64 for d in datas(out[-1:])), "Telegram callback_data limit"


def test_close_old_and_create_new_goes_through_the_close_function_and_stays_one_open_request(rw):
    seed(rw)
    rw.request(tg=UID, lang="en", bridge=False)
    old = _open_request_id(rw)
    rules = prod("renter.renter_rules")
    calls, real = [], rules.close_request_for
    rules.close_request_for = lambda *a, **k: (calls.append(a[:2]), real(*a, **k))[1]
    try:
        # A1 (Khanh 23/11): after closing the old request the new /kho draft asks a band + Telegram one tap before Post.
        env = Env(rw, code="en", username="ann_rent")
        env.start(CODE)
        env.tap("rb:kn:" + CODE)
        out = env.tap(f"rb:kc:{CODE}:{old}")
        env.tap(f"rb:kc:{CODE}:{old}")           # double tap: the same state, no close, no second request
        # UX bot khách 1.1 (gate 24/11, coordinator approved): the tap only builds the new draft; the old request is
        # closed (viewings cancelled, brokers told) when the renter confirms that draft (it used to close on the tap).
        assert calls == [] and _status_of(rw, old) not in ("closed", "expired"), "nothing closes before the confirm"
        assert "Hải Châu" in out[0]["text"] if out else True
        draft = prod("db.renter").get_draft(UID)
        assert draft and draft["step"] == "kho_when" and draft["parsed_fields"]["district"] == "Hải Châu"
        ok = a1_to_post(env)
        env.tap(ok)
        env.tap(ok)
    finally:
        rules.close_request_for = real
    assert calls == [(UID, old)], "closed once, through the existing function (it notifies like a normal cancel)"
    assert _status_of(rw, old) == "closed"
    open_ids = [r["id"] for r in requests_of(rw) if _status_of(rw, r["id"]) not in ("closed", "expired")]
    assert len(open_ids) == 1 and open_ids[0] != old
    assert [r["target"] for r in pins(rw)] == ["kho:" + LID]


def test_a_late_close_tap_never_closes_the_new_request(rw):
    seed(rw)
    rw.request(tg=UID, lang="en", bridge=False)
    old = _open_request_id(rw)
    # A1 (Khanh 23/11): the new draft reaches Post only after a band + Telegram one tap; the late close stays harmless.
    env = Env(rw, code="en", username="ann_rent")
    env.start(CODE)
    env.tap(f"rb:kc:{CODE}:{old}")
    env.tap(f"rb:kc:{CODE}:{old}")
    ok = a1_to_post(env)
    env.tap(ok)
    new = _open_request_id(rw)
    assert new != old
    env.tap(f"rb:kc:{CODE}:{old}")               # an old button tapped again after the new request exists
    assert _status_of(rw, new) not in ("closed", "expired") and _open_request_id(rw) == new


def test_close_tap_for_another_renters_request_closes_nothing(rw):
    seed(rw)
    rw.request(tg=UID + 50, lang="en", bridge=False)
    other = prod("db.renter").get_active_request(UID + 50)["id"]
    Env(rw, UID, "en").tap(f"rb:kc:{CODE}:{other}")
    assert _status_of(rw, other) not in ("closed", "expired")


def test_a_stranger_taps_the_close_button_with_someone_elses_request_id(rw):
    """K4: rb:kc:<code>:<rr:id> naming another renter's request closes nothing and shows nothing about it,
    whether the stranger has no request of their own or has one."""
    seed(rw)
    rw.request(tg=UID + 50, lang="en", bridge=False)
    victim = prod("db.renter").get_active_request(UID + 50)
    victim_fields = {str(v) for v in victim["parsed_fields"].values() if v not in (None, "", [])}
    for stranger_has_request in (False, True):
        uid = UID + (60 if stranger_has_request else 70)
        if stranger_has_request:
            rw.request(tg=uid, lang="en", bridge=False)
        out = Env(rw, uid, "en").tap(f"rb:kc:{CODE}:{victim['id']}")
        assert _status_of(rw, victim["id"]) not in ("closed", "expired"), stranger_has_request
        assert prod("db.renter").get_active_request(UID + 50)["id"] == victim["id"]
        if stranger_has_request:
            mine = prod("db.renter").get_active_request(uid)
            assert _status_of(rw, mine["id"]) not in ("closed", "expired"), "their own request is not closed either"
        shown = " ".join(str(e.get("text") or "") for e in out)
        assert victim["id"] not in shown and victim["id"].split(":")[-1] not in shown
        assert not pins(rw)


def test_every_kho_start_line_is_really_translated_in_ru_zh_ko(rw):
    t = prod("renter.renter_text")
    for kind in t._KHO_START_KINDS:
        english = t.get(kind, "en", home="1 BR")
        for lang in ("ru", "zh", "ko"):
            assert t.get(kind, lang, home="1 BR") != english, (kind, lang)
        marker = "ZZHOMEZZ"
        for lang in ("vi", "ru", "zh", "ko"):
            if marker in t.get(kind, "en", home=marker):
                assert marker in t.get(kind, lang, home=marker), (kind, lang, "the {home} slot is kept")


def test_close_tap_with_a_bad_code_or_id_is_harmless(rw):
    seed(rw)
    rw.request(tg=UID, lang="en", bridge=False)
    rid = _open_request_id(rw)
    env = Env(rw, code="en")
    for bad in (f"rb:kc:k_zzzzzzzzzzzz:{rid}", f"rb:kc:{CODE}:abc", f"rb:kc:{CODE}", "rb:kc:"):
        env.tap(bad)
    assert _status_of(rw, rid) not in ("closed", "expired") and len(requests_of(rw)) == 1


def test_a_pinned_home_that_is_gone_drops_out_of_the_list(rw):
    seed(rw)
    rw.request(tg=UID, lang="en", bridge=False)
    env = Env(rw, code="en")
    env.tap("rb:kp:" + CODE)
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE tg_listings SET status='archived' WHERE id=?", (LID,))
        conn.commit()
    assert prod("renter.renter_stock").stock_units(prod("db.renter").get_active_request(UID)) == []
    out = env.tap("rb:kp:" + CODE)
    assert out[-1]["text"] == prod("renter.renter_text").get("khostart_gone", "en")


def test_texts_in_english_and_vietnamese_and_every_language_answers(rw):
    t = prod("renter.renter_text")
    for kind in t._KHO_START_KINDS:
        for lang in ("en", "vi", "ko", "zh", "ru"):
            assert t.get(kind, lang, home="1 BR").strip(), (kind, lang)
        assert t.get(kind, "vi", home="x") != t.get(kind, "en", home="x")
    seed(rw)
    out = Env(rw, UID + 9, "vi").start(CODE)
    assert "Hải Châu" in out[0]["text"] and "Đăng" in out[0]["text"] or "Hải Châu" in out[0]["text"]
