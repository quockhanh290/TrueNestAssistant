"""Telegram callback-size and chat-type button contracts for BOT1."""
import ast
import asyncio
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import config
import db
import feat_listings
import feat_match
import pytest


class _Query:
    def __init__(self, data, user_id):
        self.data = data
        self.from_user = SimpleNamespace(id=user_id)
        self.calls = []

    async def answer(self, *args, **kwargs):
        return None

    async def edit_message_text(self, text, **kwargs):
        self.calls.append((text, kwargs.get("reply_markup")))


def _callback_bytes(markup):
    return [len(button.callback_data.encode("utf-8"))
            for row in markup.inline_keyboard for button in row
            if button.callback_data]


def test_listing_list_and_edit_buttons_are_at_most_64_utf8_bytes(tmp_path, monkeypatch):
    """Every listing-list/edit button remains valid with every filter active."""
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "bot1.sqlite"))
    db.init_db()
    user_id = 90101
    db.get_or_create_broker(user_id, "bot1", "BOT1")
    listing_id = db.create_listing(
        user_id, status="submitted",
        parsed={"price_vnd": 12_000_000, "district": "Sơn Trà"},
    )
    legacy_filters = "s:a,br:4,pr:1220,di:nhs"

    # Red before the compact encoding: this is the longest old callback the
    # edit screen could construct for an actual 12-hex-character listing id.
    old_lengths = [len(
        f"editval:{listing_id}:pet_friendly:empty:0:{legacy_filters}".encode("utf-8"))]
    assert max(old_lengths) == 68
    assert max(old_lengths) > 64

    list_query = _Query(f"menu:list:0:{legacy_filters}", user_id)
    edit_query = _Query("", user_id)
    pet_query = _Query("", user_id)
    furnishing_query = _Query("", user_id)
    update = SimpleNamespace(callback_query=list_query)
    context = SimpleNamespace(user_data={})
    with patch.object(feat_listings, "natural_delay", new=AsyncMock()):
        asyncio.run(feat_listings.show_my_listings(update, context))
    asyncio.run(feat_listings._show_edit_picker(
        edit_query, listing_id, "0", legacy_filters))
    asyncio.run(feat_listings._prompt_edit_field(
        pet_query, listing_id, "pet_friendly", "0", legacy_filters, context))
    asyncio.run(feat_listings._prompt_edit_field(
        furnishing_query, listing_id, "furnishing", "0", legacy_filters, context))

    markups = [list_query.calls[-1][1], edit_query.calls[-1][1],
               pet_query.calls[-1][1], furnishing_query.calls[-1][1]]
    lengths = [size for markup in markups for size in _callback_bytes(markup)]
    assert lengths
    assert max(lengths) == 48
    assert max(lengths) <= 64

    # Legacy callbacks are still parsed and the next screen has compact data.
    parsed = feat_listings.parse_edit_cb(
        f"editfield:{listing_id}:available_from:0:{legacy_filters}", "editfield")
    assert parsed["lid"] == listing_id
    assert parsed["filt"].startswith("f")


def test_callback_data_literals_do_not_have_a_fixed_part_over_64_bytes():
    """Static guard for literal/f-string callback_data fixed parts."""
    root = Path(__file__).resolve().parents[1]
    offenders = []
    for path in root.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            for keyword in node.keywords:
                if keyword.arg != "callback_data":
                    continue
                value = keyword.value
                if isinstance(value, ast.Constant) and isinstance(value.value, str):
                    fixed = value.value
                elif isinstance(value, ast.JoinedStr):
                    fixed = "".join(part.value for part in value.values
                                    if isinstance(part, ast.Constant)
                                    and isinstance(part.value, str))
                else:
                    continue
                if len(fixed.encode("utf-8")) > 64:
                    offenders.append(f"{path.name}:{node.lineno}")
    assert not offenders, offenders


def test_group_match_link_is_url_but_private_picker_keeps_web_app():
    class GroupMessage:
        reply_to_message = SimpleNamespace(message_id=7001)

        def __init__(self):
            self.calls = []

        async def reply_text(self, text, **kwargs):
            self.calls.append((text, kwargs["reply_markup"]))

    group_message = GroupMessage()
    group_update = SimpleNamespace(
        effective_message=group_message,
        effective_user=SimpleNamespace(id=55, username="broker"),
    )
    request = {"id": "mr:test", "client_id": "cli:test"}
    with patch.object(feat_match.db.match, "request_by_group_message", return_value=request), \
         patch.object(feat_match.db.match, "hold_slot", return_value={"kind": "full"}), \
         patch.object(feat_match.db, "get_client", return_value={"name": "A"}):
        asyncio.run(feat_match.on_group_reply(group_update, SimpleNamespace()))
    group_button = group_message.calls[-1][1].inline_keyboard[0][0]
    assert group_button.web_app is None
    assert group_button.url == feat_match.webapp_url("/xbroker")

    class Bot:
        def __init__(self):
            self.calls = []

        async def send_message(self, **kwargs):
            self.calls.append(kwargs)

    bot = Bot()
    asyncio.run(feat_match._send_picker_dm(
        SimpleNamespace(bot=bot), 55,
        {"id": "mr:test", "requirements_summary": "2PN"}, []))
    private_button = bot.calls[-1]["reply_markup"].inline_keyboard[0][0]
    assert private_button.web_app is not None
    assert private_button.url is None


def test_mutation_compact_filter_encoder_turns_callback_limit_test_red():
    """In-process mutation proof for the compact callback-size rule."""
    mutation = pytest.MonkeyPatch()
    try:
        mutation.setattr(feat_listings, "_filter_callback", lambda value: value)
        with tempfile.TemporaryDirectory() as temp_dir, pytest.raises(AssertionError):
            # This is the production contract test that turns red when the
            # compact wire spelling is replaced in-process by the old one.
            test_listing_list_and_edit_buttons_are_at_most_64_utf8_bytes(
                Path(temp_dir), mutation)
    finally:
        mutation.undo()
