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
    def __init__(self, rw, uid=UID, code="vi"):
        self.rw, self.out, self.answers, self.ud, self.uid, self.code = rw, [], [], {}, uid, code

    def _run(self, fn, update, args=()):
        self.rw.bind()
        ctx = types.SimpleNamespace(bot=TgBot(self), user_data=self.ud, chat_data={}, application=None,
                                    args=list(args), job_queue=None)
        start = len(self.out)
        asyncio.run(getattr(prod("renter.feat_renter"), fn)(update, ctx))
        return self.out[start:]

    def start(self, *args):
        user, ch = FakeUser(self.uid, self.code), FakeChat(self.uid)
        return self._run("on_start", FakeUpdate(user, ch, message=FakeMessage(self, ch, user, text="/start")), args)

    def tap(self, data):
        user, ch = FakeUser(self.uid, self.code), FakeChat(self.uid)
        msg = FakeMessage(self, ch, user, text="x")
        return self._run("on_callback", FakeUpdate(user, ch, query=FakeQuery(self, data, user, msg)))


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


def test_no_open_request_prefills_and_one_tap_makes_one_request_with_the_home_pinned(rw):
    seed(rw)
    env = Env(rw, code="en")
    out = env.start(CODE)
    assert len(out) == 1 and "Hải Châu" in out[0]["text"]
    ok = next(d for d in datas(out) if d.startswith("rb:ok:"))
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
    env = Env(rw, code="en")
    out = env.start(CODE)
    assert sorted(datas(out)) == sorted(["rb:kp:" + CODE, "rb:kn:" + CODE])
    assert not pins(rw) and len(requests_of(rw)) == 1
    env.tap("rb:kp:" + CODE)
    env.tap("rb:kp:" + CODE)         # twice: still one pin, one request
    assert [r["target"] for r in pins(rw)] == ["kho:" + LID] and len(requests_of(rw)) == 1
    pinned = prod("renter.renter_stock").stock_units(prod("db.renter").get_active_request(UID))
    assert [u["rep"]["id"] for u in pinned] == [LID]


def test_new_request_button_does_not_open_a_second_request_for_a_normal_renter(rw):
    seed(rw)
    rw.request(tg=UID, lang="en", bridge=False)
    env = Env(rw, code="en")
    env.start(CODE)
    out = env.tap("rb:kn:" + CODE)
    env.tap("rb:kn:" + CODE)
    assert "open request" in out[-1]["text"] and len(requests_of(rw)) == 1 and not pins(rw)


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
