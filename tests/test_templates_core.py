import asyncio
import html

from core import config
import db
from listings import feat_templates
from listings import templates_core
from test_flows import MockCallbackQuery, MockUpdate, MockUser


BROKER_A, BROKER_B = 810001, 810002


def setup_db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "templates.db"))
    db.init_db()
    db.get_or_create_broker(BROKER_A, "a", "An")
    db.get_or_create_broker(BROKER_B, "b", "Bình")


def test_render_is_one_pass_and_capitalizes_default_pronoun():
    result = templates_core.render(
        "Chào {client_name}. {client_name} xem giá {price}.",
        {"display_name": "Môi giới"}, {"name": "Mai {price}"},
        {"parsed": {"price_vnd": 12000000}},
    )
    assert result == "Chào Mai {price}. Mai {price} xem giá 12tr."
    assert templates_core.render("Xong. {client_name}", {}, None, None) == "Xong. Anh/chị"


def test_resolve_context_skips_deleted_and_other_broker_viewed_listings(tmp_path, monkeypatch):
    setup_db(tmp_path, monkeypatch)
    client = db.create_client(BROKER_A, name="Mai")
    deleted = db.create_listing(BROKER_A, parsed={"district": "Sơn Trà"}, status="deleted")
    foreign = db.create_listing(BROKER_B, parsed={"district": "Hải Châu"})
    usable = db.create_listing(BROKER_A, parsed={"district": "Ngũ Hành Sơn"})
    db.link_listing(client, usable, broker_id=BROKER_A)
    db.link_listing(client, foreign, broker_id=BROKER_A)
    db.link_listing(client, deleted, broker_id=BROKER_A)
    _, listing, source = templates_core.resolve_context(BROKER_A, client)
    assert listing["id"] == usable
    assert source == "last_viewed"


def test_find_and_delete_do_not_cross_template_owner(tmp_path, monkeypatch):
    setup_db(tmp_path, monkeypatch)
    key = db.create_template(BROKER_A, "A", "Chào")
    assert templates_core.find(BROKER_B, key) is None
    assert db.delete_template(key, BROKER_B) is False
    assert db.get_template(key, BROKER_A)["id"] == key
    assert db.delete_template(key, BROKER_A) is True


def test_validate_reports_each_template_rule():
    assert ("name", "Không được để trống.") in templates_core.validate(" ", "ok", 0)
    assert ("name", "Tối đa 60 ký tự.") in templates_core.validate("x" * 61, "ok", 0)
    assert ("content", "Tối đa 2.000 ký tự.") in templates_core.validate("ok", "x" * 2001, 0)
    assert ("content", "Chỗ trống không hợp lệ: {client_phone}") in templates_core.validate(
        "ok", "Gọi {client_phone}", 0)
    assert ("templates", "Tối đa 50 mẫu riêng.") in templates_core.validate("ok", "Nội dung", 50)


def test_bot_rejects_long_content_and_keeps_adding_step(tmp_path, monkeypatch):
    setup_db(tmp_path, monkeypatch)
    sent = []
    class Message:
        async def reply_text(self, text, **kwargs):
            sent.append(text)
    update = type("Update", (), {
        "effective_user": MockUser(BROKER_A),
        "message": Message(),
    })()
    ctx = type("Context", (), {"user_data": {}})()
    at = {"step": "content", "name": "Theo dõi"}
    asyncio.run(feat_templates._handle_add_template(update, ctx, at, "x" * 2001))
    assert at["step"] == "content"
    assert "Tối đa 2.000 ký tự." in sent[-1]
    assert db.count_templates(BROKER_A) == 0


def test_bot_text_equals_shared_render_for_same_template_and_context(tmp_path, monkeypatch):
    setup_db(tmp_path, monkeypatch)
    client = db.create_client(BROKER_A, name="Mai")
    listing = db.create_listing(BROKER_A, parsed={"price_vnd": 12000000, "bedrooms": 2.0,
                                                   "district": "Sơn Trà"})
    db.link_listing(client, listing, broker_id=BROKER_A)
    outbox = []
    q = MockCallbackQuery(outbox, f"tpl:use:baogia@{client}", MockUser(BROKER_A), None)
    asyncio.run(feat_templates.tpl_use(MockUpdate(callback_query=q), None))
    sent = outbox[-1]["text"]
    label = templates_core.BUILTINS["baogia"]["label"]
    raw = html.unescape(sent[len(html.escape(label)) + 3:sent.index("\n\n<i>")])
    broker = db.get_broker(BROKER_A)
    resolved_client, resolved_listing, _ = templates_core.resolve_context(BROKER_A, client)
    assert raw == templates_core.render(templates_core.BUILTINS["baogia"]["content"], broker,
                                        resolved_client, resolved_listing)
