"""PRONOUN acceptance: everyday bot screens, read in full, never use another
broker's word (spec section 3.6, the long tail of the inventory).

Each case runs a real command or a real intake for three brokers (anh, chị,
never chose) who own one listing, one client and one viewing, and reads every
message the broker got. No message may hold one of the two other words or
the anh/chị pair; across the case the broker's own word must appear.

Cases that are clean at 2d7f582 are kept as plain tests (they must stay
clean); the others are strict xfail.
"""
import pytest

import bot
import db
from broker_clients import feat_clients
from broker_clients import feat_deals
from listings import feat_listings
from reminders import feat_notify
from account import feat_premium
from account import feat_referral
from broker_clients import feat_shares
from broker_clients import feat_viewings
from pron_harness import (
    Harness, KINDS, assert_no_wrong_address, bare, fake_post, plain, run, word_for,
    _NOT_ADDRESS_RE)

XFAIL = pytest.mark.xfail(strict=True, raises=AssertionError,
                          reason="PRONOUN not built yet (gate round 0)")


def _seed(uid):
    lid = db.create_listing(uid, raw_text=fake_post(f"sw{uid}"), status="submitted",
                            photo_file_ids=[f"sw-{uid}"],
                            parsed={"district": "Sơn Trà", "price_vnd": 12000000,
                                    "bedrooms": 2})
    cid = db.create_client(uid, name="Khách Lan", phone="0905999888", status="new")
    db.create_viewing(uid, client_name="Khách Lan", client_id=cid, listing_ids=[lid],
                      scheduled_at=1893456000)
    return lid, cid


async def _cmd(h, uid, handler, text, args=None):
    await h.call(handler, uid, text=text, args=args or [])


async def _intake(h, uid):
    await h.text(uid, fake_post(f"in{uid}"))
    await h.photo(uid, f"in-{uid}-1")
    await h.settle(uid)


CASES = {
    "menu": lambda h, uid: _cmd(h, uid, bot.cmd_menu, "/menu"),
    "help": lambda h, uid: _cmd(h, uid, bot.cmd_help, "/help"),
    "phone": lambda h, uid: _cmd(h, uid, bot.cmd_phone, "/phone"),
    "edit": lambda h, uid: _cmd(h, uid, feat_listings.cmd_edit, "/edit"),
    "clients": lambda h, uid: _cmd(h, uid, feat_clients.cmd_clients, "/clients"),
    "viewings": lambda h, uid: _cmd(h, uid, feat_viewings.cmd_viewings, "/viewings"),
    "commission": lambda h, uid: _cmd(h, uid, feat_deals.cmd_commission, "/commission"),
    "premium": lambda h, uid: _cmd(h, uid, feat_premium.cmd_premium, "/premium"),
    "shares": lambda h, uid: _cmd(h, uid, feat_shares.cmd_shares, "/shares"),
    "moi": lambda h, uid: _cmd(h, uid, feat_referral.cmd_moi, "/moi"),
    "thongbao": lambda h, uid: _cmd(h, uid, feat_notify.cmd_thongbao, "/thongbao"),
    "intake": _intake,
    # refreshed on 3d84d4a: the same two commands for a Pro broker, so the real
    # screen is read and not only the Pro gate sentence
    "commission_pro": lambda h, uid: _pro_cmd(h, uid, feat_deals.cmd_commission, "/commission"),
    "viewings_pro": lambda h, uid: _pro_cmd(h, uid, feat_viewings.cmd_viewings, "/viewings"),
}


async def _pro_cmd(h, uid, handler, text):
    db.set_tier(uid, "pro")
    await _cmd(h, uid, handler, text)


# measured at 2d7f582 with --runxfail (spec section 3.6)
# Refreshed on 3d84d4a: "commission" and "viewings" are clean on main and are
# GUARD cases now. The three free brokers get the Pro gate sentence ("... là
# tính năng Pro 💎 (99k/tháng). Anh / Chị / Bạn nâng cấp để dùng nhé"), which
# an earlier lane routed through the broker's word; at 2d7f582 it said "Anh"
# to everyone. With the Pro tier the two screens ("Lịch xem (1): ...",
# "THÁNG 10/2026 — Hoa hồng (0): ...") hold no pronoun at all (measured on
# 3d84d4a), so the "_pro" cases are GUARD too.
CLEAN_AT_BASE = {"clients", "menu", "premium", "shares",
                 "commission", "viewings", "commission_pro", "viewings_pro"}


def _sweep(monkeypatch, tmp_path, name):
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(8600)
    for uid in ids.values():
        _seed(uid)
    bad = []

    async def go():
        for p, uid in ids.items():
            since = len(h.outbox)
            await CASES[name](h, uid)
            seen = h.texts_to(uid, since)
            assert seen, (name, p, "no message")
            for t in seen:
                try:
                    assert_no_wrong_address(t, p, name)
                except AssertionError as e:
                    bad.append(e.args[0])
            joined = _NOT_ADDRESS_RE.sub(" ", plain(" \n ".join(seen)))
            if not bare(word_for(p)).search(joined) and bare("anh").search(
                    _NOT_ADDRESS_RE.sub(" ", plain(" ".join(h.texts_to(ids["anh"]))))):
                bad.append((name, word_for(p), "never says its own word"))
    run(go())
    h.close()
    assert not bad, bad


@pytest.mark.parametrize("name", sorted(n for n in CASES if n not in CLEAN_AT_BASE))
def test_bot_screen_uses_only_the_brokers_word(monkeypatch, tmp_path, name):
    _sweep(monkeypatch, tmp_path, name)


@pytest.mark.parametrize("name", sorted(CLEAN_AT_BASE) or ["none"])
def test_bot_screen_clean_at_base_stays_clean(monkeypatch, tmp_path, name):
    if name == "none":
        pytest.skip("no screen is clean at base")
    _sweep(monkeypatch, tmp_path, name)
