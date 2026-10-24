"""HOIAN acceptance: the bot and the mini app give the same outcome for the same text.

Written by the gate (round 0, base f01dfb2). Codex must not edit this file (R21).
Outcome = ("saved", district, ward) or ("refused", Vietnamese text shown).
The bot path is the real paste flow (bot.on_callback / bot.on_text); the web
path is POST /api/clients/parse then POST /api/clients through the real server.
Bot = mini app (owner rule): the decision lives in one shared function, so the
two outcomes, including the refusal sentence, must be identical.
"""
import pytest

import db
from hoian_harness import UID, bot_paste, client_text, fresh_db, web_parse_then_create

WEB_UID = UID + 77


def _bot_outcome(uid, place, monkeypatch):
    db.get_or_create_broker(uid, "hb%d" % uid, "Hoi An Bot")
    _confirm, reply, _errors, rows = bot_paste(uid, client_text(place), monkeypatch)
    if rows:
        return ("saved", rows[0].get("district"), rows[0].get("ward"))
    return ("refused", reply)


def _web_outcome(uid, place):
    db.get_or_create_broker(uid, "hw%d" % uid, "Hoi An Web")
    _req, status, created = web_parse_then_create(uid, client_text(place))
    if status in (200, 201):
        client = created["client"]
        return ("saved", client.get("district"), client.get("ward"))
    return ("refused", created.get("error_vi"))


@pytest.mark.parametrize("place", ["Hội An", "Điện Bàn"])
def test_hoian_bot_and_web_same_outcome_for_the_same_text(place, fresh_db, monkeypatch):
    bot = _bot_outcome(UID, place, monkeypatch)
    web = _web_outcome(WEB_UID, place)
    # Today: bot "Thông tin này chưa đúng, anh nhập lại giúp em nhé."
    # (feat_clients.py:81) vs web "Thông tin này chưa đúng định dạng, anh nhập
    # lại giúp em nhé." (db/client_rules.py:89).
    assert bot == web  # PINNED: red on f01dfb2
    # R17 guard: an inner-city place keeps the same saved area on both (green today).
    inner_bot = _bot_outcome(UID + 5, "Sơn Trà", monkeypatch)
    inner_web = _web_outcome(WEB_UID + 5, "Sơn Trà")
    # Gate round 4, owner ruling 24/10 (name clash): district only, no ward (was the
    # ward "Sơn Trà" too); the match set is unchanged.
    assert inner_bot == inner_web == ("saved", "Sơn Trà", None)
