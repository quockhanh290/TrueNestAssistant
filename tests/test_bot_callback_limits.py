"""Telegram callback-size and chat-type button contracts for BOT1."""
import _layout  # reorg: topic dirs on sys.path
import ast
import asyncio
import tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from core import config
import db
from listings import feat_listings
from broker_clients import feat_match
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


def _callbacks(*markups):
    return [button.callback_data for markup in markups if markup
            for row in markup.inline_keyboard for button in row
            if button.callback_data]


def test_listing_keyboard_callbacks_are_at_most_64_utf8_bytes(tmp_path, monkeypatch):
    """Every reachable listing keyboard fits with max id/filter/page inputs."""
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "bot1.sqlite"))
    db.init_db()
    user_id = 90101
    db.get_or_create_broker(user_id, "bot1", "BOT1")
    listing_id = db.create_listing(
        user_id, status="submitted",
        parsed={"bedrooms": 4, "price_vnd": 12_000_000,
                "district": "Ngũ Hành Sơn"},
    )
    assert len(listing_id) == 15
    legacy_filters = "s:a,br:4,pr:1220,di:nhs"

    # Red before the compact encoding: this is the longest old callback the
    # edit screen could construct for an actual 12-hex-character listing id.
    old_lengths = [len(
        f"editval:{listing_id}:pet_friendly:empty:0:{legacy_filters}".encode("utf-8"))]
    assert max(old_lengths) == 68
    assert max(old_lengths) > 64

    for _ in range(60):
        db.create_listing(user_id, status="submitted",
                          parsed={"bedrooms": 4, "price_vnd": 12_000_000,
                                  "district": "Ngũ Hành Sơn"})
    list_query = _Query(f"menu:list:12:{legacy_filters}", user_id)
    edit_query = _Query("", user_id)
    pet_query = _Query("", user_id)
    furnishing_query = _Query("", user_id)
    electricity_query = _Query("", user_id)
    filter_queries = [_Query(f"flt:{kind}:12:{legacy_filters}", user_id)
                      for kind in ("br", "pr", "di")]
    delete_query = _Query(f"delete:{listing_id}:12:{legacy_filters}", user_id)
    edit_command_message = SimpleNamespace(calls=[])
    async def reply_text(text, **kwargs):
        edit_command_message.calls.append((text, kwargs.get("reply_markup")))
    edit_command_message.reply_text = reply_text
    update = SimpleNamespace(callback_query=list_query)
    context = SimpleNamespace(user_data={})
    with patch.object(feat_listings, "natural_delay", new=AsyncMock()):
        asyncio.run(feat_listings.show_my_listings(update, context))
        for query in filter_queries:
            asyncio.run(feat_listings.show_filter_picker(
                SimpleNamespace(callback_query=query), context))
        asyncio.run(feat_listings.delete_listing(
            SimpleNamespace(callback_query=delete_query), context))
        asyncio.run(feat_listings.cmd_edit(
            SimpleNamespace(effective_user=SimpleNamespace(
                id=user_id, username="bot1", full_name="BOT1"),
                            message=edit_command_message), context))
    asyncio.run(feat_listings._show_edit_picker(
        edit_query, listing_id, "12", legacy_filters))
    asyncio.run(feat_listings._prompt_edit_field(
        pet_query, listing_id, "pet_friendly", "12", legacy_filters, context))
    asyncio.run(feat_listings._prompt_edit_field(
        furnishing_query, listing_id, "furnishing", "12", legacy_filters, context))
    asyncio.run(feat_listings._prompt_edit_field(
        electricity_query, listing_id, "electricity_unit", "12", legacy_filters, context))

    listing = db.get_listing(listing_id)
    _, detail_markup = feat_listings._detail_content(listing, "12", legacy_filters)
    markups = [list_query.calls[-1][1], detail_markup, delete_query.calls[-1][1],
               edit_query.calls[-1][1], pet_query.calls[-1][1],
               furnishing_query.calls[-1][1], electricity_query.calls[-1][1],
               edit_command_message.calls[-1][1],
               *(query.calls[-1][1] for query in filter_queries)]
    callbacks = _callbacks(*markups)
    lengths = [len(callback.encode("utf-8")) for callback in callbacks]
    assert callbacks
    assert max(lengths) == 61
    assert max(lengths) <= 64
    for markup in (pet_query.calls[-1][1], furnishing_query.calls[-1][1],
                   electricity_query.calls[-1][1]):
        assert sum(len(row) for row in markup.inline_keyboard) <= 6
        assert all(len(row) <= 3 for row in markup.inline_keyboard)

    # Legacy callbacks are still parsed and the next screen has compact data.
    parsed = feat_listings.parse_edit_cb(
        f"editfield:{listing_id}:available_from:0:{legacy_filters}", "editfield")
    assert parsed["lid"] == listing_id
    assert parsed["filt"].startswith("f")


def test_callback_data_literals_do_not_have_a_fixed_part_over_64_bytes():
    """Static guard for literal/f-string callback_data fixed parts."""
    root = Path(__file__).resolve().parents[1]
    offenders = []
    for path in _layout.root_py(root, "*.py"):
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


def test_full_slot_group_reply_uses_x_deep_link_not_web_app(monkeypatch):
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
        effective_chat=SimpleNamespace(id=-100123),
    )
    request = {"id": "mr:test", "client_id": "cli:test"}
    with patch.object(feat_match.db.match, "request_by_group_message", return_value=request), \
         patch.object(feat_match.db.match, "hold_slot", return_value={"kind": "full"}), \
         patch.object(feat_match.db, "get_client", return_value={"name": "A"}):
        monkeypatch.setattr(config, "BOT_USERNAME", "TrueNestBot")
        asyncio.run(feat_match.on_group_reply(group_update, SimpleNamespace()))
    group_button = group_message.calls[-1][1].inline_keyboard[0][0]
    assert group_button.web_app is None
    assert group_button.url == "https://t.me/TrueNestBot?startapp=x"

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

    # A missing configured username deliberately sends the text without a
    # button; it must never fall back to a web_app button in the group.
    no_username_message = GroupMessage()
    no_username_update = SimpleNamespace(
        effective_message=no_username_message,
        effective_user=SimpleNamespace(id=55, username="broker"),
        effective_chat=SimpleNamespace(id=-100123),
    )
    with patch.object(feat_match.db.match, "request_by_group_message", return_value=request), \
         patch.object(feat_match.db.match, "hold_slot", return_value={"kind": "full"}), \
         patch.object(feat_match.db, "get_client", return_value={"name": "A"}), \
         patch.object(config, "BOT_USERNAME", ""):
        asyncio.run(feat_match.on_group_reply(no_username_update, SimpleNamespace()))
    assert no_username_message.calls[-1][1] is None


def test_mutation_compact_filter_encoder_turns_callback_limit_test_red():
    """In-process mutation proof for the compact callback-size rule."""
    mutation = pytest.MonkeyPatch()
    try:
        mutation.setattr(feat_listings, "_filter_callback", lambda value: value)
        with tempfile.TemporaryDirectory() as temp_dir, pytest.raises(AssertionError):
            # This is the production contract test that turns red when the
            # compact wire spelling is replaced in-process by the old one.
            test_listing_keyboard_callbacks_are_at_most_64_utf8_bytes(
                Path(temp_dir), mutation)
    finally:
        mutation.undo()


def test_mutation_group_deep_link_turns_contract_red(monkeypatch):
    """In-process mutation proof: the previous direct app URL is rejected."""
    mutation = pytest.MonkeyPatch()
    try:
        mutation.setattr(feat_match, "_group_xbroker_url",
                         lambda: feat_match.webapp_url("/xbroker"))
        with pytest.raises(AssertionError):
            test_full_slot_group_reply_uses_x_deep_link_not_web_app(mutation)
    finally:
        mutation.undo()
