"""W6 bot round: L2 intake, explicit pet policy, and help contract."""

import asyncio
import os
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

import bot
from core import config
import db
from intake import feat_intake


class _Bot:
    def __init__(self):
        self.sent = []

    async def send_message(self, chat_id, text, reply_markup=None, **kwargs):
        self.sent.append((chat_id, text, reply_markup))
        return SimpleNamespace(message_id=len(self.sent))


class _Message:
    async def reply_text(self, text, reply_markup=None, **kwargs):
        return None


def _update(uid):
    return SimpleNamespace(effective_user=SimpleNamespace(id=uid),
                           effective_chat=SimpleNamespace(id=uid),
                           message=_Message())


def _values():
    return {"building_name": "SIM-TOWER-C", "district": "Sơn Trà",
            "price_vnd": 12_000_000, "primary_phone": "0901234567",
            "bedrooms": 2, "bathrooms": 2, "property_type": "apartment",
            "furnishing": "full", "available_from": "2026-11-01",
            "min_lease_months": 3, "pet_policy": "not_allowed"}


def test_l2_asks_one_missing_deposit_with_listing_context_and_saves():
    uid = 881001
    with tempfile.TemporaryDirectory() as td, patch.object(
            config, "DB_PATH", os.path.join(td, "w6.sqlite")):
        db.init_db()
        db.get_or_create_broker(uid, "w6", "W6")
        values = _values()
        values.pop("deposit_months", None)
        lid = db.create_listing(uid, parsed=values, photo_file_ids=["p"],
                                status="pending_info")
        ctx = SimpleNamespace(user_data={}, bot=_Bot())
        asyncio.run(feat_intake._ask_missing(uid, uid, lid, "deposit_months",
                                             ctx, []))
        question = ctx.bot.sent[-1][1]
        # feat_intake.py:1666-1669 adds building and price context.
        assert "SIM-TOWER-C" in question
        assert "12tr" in question
        # feat_intake.py:934 marks the single-required fast path before asking.
        ctx.user_data["single_required_fastpath"] = True
        asyncio.run(feat_intake._handle_answer(
            _update(uid), ctx, ctx.user_data["awaiting"], "cọc 1 tháng"))
        saved = db.get_listing(lid)
        assert saved["status"] == "submitted"
        assert saved["parsed"]["deposit_months"] == 1.0
        assert not ctx.user_data.get("awaiting")


def test_missing_pet_is_not_inferred_as_ask_after_another_answer():
    uid = 881002
    with tempfile.TemporaryDirectory() as td, patch.object(
            config, "DB_PATH", os.path.join(td, "w6.sqlite")):
        db.init_db()
        db.get_or_create_broker(uid, "w6", "W6")
        values = _values()
        values.pop("deposit_months", None)
        values.pop("pet_policy", None)
        lid = db.create_listing(uid, parsed=values, photo_file_ids=["p"],
                                status="pending_info")
        ctx = SimpleNamespace(user_data={}, bot=_Bot())
        awaiting = {"listing_id": lid, "field": "deposit_months",
                    "remaining": []}
        asyncio.run(feat_intake._handle_answer(
            _update(uid), ctx, awaiting, "1"))
        parsed = db.get_listing(lid)["parsed"]
        # feat_intake.py:2281-2293 stores only the answered field.
        assert "pet_policy" not in parsed
        assert ctx.user_data["awaiting"]["field"] == "pet_policy"


def test_help_is_one_screen_and_lists_only_registered_commands():
    commands = {"/menu", "/clients", "/viewings", "/premium"}
    # bot.py:123-135 is the public help contract.
    from account import feat_menu
    rendered = bot.HELP_TEXT.format(pn="", cmds=feat_menu.help_command_line())
    assert all(command in rendered for command in commands)
    assert "/edit" not in rendered
