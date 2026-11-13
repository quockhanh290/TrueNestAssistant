"""Regression tests for user text interpolated into Telegram HTML."""
import asyncio
import html
from html.parser import HTMLParser

from core import config
import db
import pytest

from broker_clients import feat_deals
from intake import feat_intake
from listings import feat_listings
from broker_clients import feat_match
from reminders import feat_notify
from account import feat_payment
from account import feat_premium
from listings import feat_templates
from broker_clients import feat_viewings
from listings import feat_write
from core.utils import _confirm_summary, listing_line


PAYLOAD = "Sun & Moon D'Lux <b>X</b>"
ESCAPED = html.escape(PAYLOAD)


@pytest.fixture(autouse=True)
def isolated_db(monkeypatch, tmp_path):
    """Shared ownership/premium rules need real rows, not old path stubs."""
    path = str(tmp_path / "html_escape.sqlite")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()


def seeded_listing():
    db.get_or_create_broker(1, "html", "HTML")
    return db.create_listing(
        1, status="submitted", parsed={"building_name": PAYLOAD, "bedrooms": 2})


class TelegramHTML(HTMLParser):
    allowed = {"b", "i", "code", "a", "u", "s", "tg-spoiler", "pre", "blockquote"}
    def __init__(self):
        super().__init__()
        self.stack = []
    def handle_starttag(self, tag, attrs):
        assert tag in self.allowed
        self.stack.append(tag)
    def handle_endtag(self, tag):
        assert self.stack.pop() == tag
    def finish(self):
        self.close()
        assert not self.stack


def assert_telegram_html(text):
    parser = TelegramHTML()
    parser.feed(text)
    parser.finish()


def listing(payload=PAYLOAD):
    return {"parsed": {"building_name": payload, "bedrooms": 2},
            "status": "submitted", "view_count": 0, "confirmed_at": 0,
            "created_at": 0, "photo_file_ids": [], "id": "tg:test"}


def test_shared_listing_builders_keep_plain_text_raw():
    text = listing_line(listing())
    confirm, _ = _confirm_summary(listing())
    assert PAYLOAD in text
    assert PAYLOAD in confirm
    assert "&amp;" not in text + confirm
    assert "&#x27;" not in text + confirm


def test_delete_confirmation_keeps_listing_line_raw(monkeypatch):
    q = CaptureQuery()
    q.data = f"delete:{seeded_listing()}:0:s:a"
    asyncio.run(feat_listings.delete_listing(type("U", (), {"callback_query": q})(), None))
    assert PAYLOAD in q.text
    assert "&amp;" not in q.text
    assert "&#x27;" not in q.text


def test_client_html_listing_site_has_exactly_one_escape_layer():
    from broker_clients.feat_clients import client_html
    text = f"<b>{client_html(listing_line(listing()).splitlines()[0])}</b>"
    assert html.escape(PAYLOAD, quote=False) in text
    assert "&amp;amp;" not in text
    assert_telegram_html(text)


def test_deals_listing_short_escapes_parsed_title():
    text = feat_deals._listing_short(listing())
    assert ESCAPED in text
    assert_telegram_html(f"<b>{text}</b>")


class CaptureQuery:
    data = "qdetail:tg:test:0"
    class User: id = 1
    from_user = User()
    async def answer(self): pass
    async def edit_message_text(self, text, **kwargs):
        self.text, self.kwargs = text, kwargs


def test_listings_html_sites_escape_listing_line_and_filters(monkeypatch):
    q = CaptureQuery()
    monkeypatch.setattr(feat_listings, "usable_listing", lambda *_: listing())
    asyncio.run(feat_listings.show_query_detail(type("U", (), {"callback_query": q})(), None))
    assert ESCAPED in q.text
    assert_telegram_html(q.text)
    text, _ = feat_listings._detail_content(listing(), "0", "s:a")
    assert ESCAPED in text
    assert_telegram_html(text)
    assert "&lt;" in html.escape(feat_listings._describe_filters({"district": PAYLOAD}))


def test_write_html_listing_prompt_escapes(monkeypatch):
    q = CaptureQuery()
    q.data = f"write:{seeded_listing()}"
    async def no_delay(_): pass
    monkeypatch.setattr(feat_write, "natural_delay", no_delay)
    asyncio.run(feat_write.on_write_lang(type("U", (), {"callback_query": q})(), None))
    assert ESCAPED in q.text
    assert_telegram_html(q.text)


def test_templates_fill_raw_and_html_send_escapes(monkeypatch):
    assert feat_templates._fill_tpl("Hi {client_name} & it's ready", {},
                                    {"name": PAYLOAD}) == f"Hi {PAYLOAD} & it's ready"
    q = CaptureQuery()
    q.data = "tpl:use:custom@c"
    monkeypatch.setattr(feat_templates.db, "get_broker", lambda _: {})
    monkeypatch.setattr(feat_templates.db, "get_client", lambda _: {"broker_id": 1, "name": PAYLOAD})
    monkeypatch.setattr(feat_templates.db, "get_template",
                        lambda _: {"broker_id": 1, "name": "A & B's", 
                                   "content": "Hi {client_name} & it's ready"})
    asyncio.run(feat_templates.tpl_use(type("U", (), {"callback_query": q})(), None))
    assert ESCAPED in q.text
    assert "&amp;amp;" not in q.text
    assert_telegram_html(q.text)


def test_intake_html_notices_escape_locations(monkeypatch):
    sent = []
    class Bot:
        async def send_message(self, *args, **kwargs): sent.append((args, kwargs))
    ctx = type("C", (), {"bot": Bot(), "user_data": {}})()
    old = listing()
    old["id"] = "old"
    asyncio.run(feat_intake._ask_duplicate_confirm(lambda *_: None, ctx, "draft", old,
                                                    "anh", 1, 1, reply_to_message_id=9))
    text = sent[-1][0][1]
    assert ESCAPED in text
    assert_telegram_html(text)
    asyncio.run(feat_intake._ask_image_dup_confirm(ctx, 1, 1, "anh", "new", old))
    assert ESCAPED in sent[-1][0][1]
    assert_telegram_html(sent[-1][0][1])


def test_notify_html_title_escapes(monkeypatch):
    sent = []
    class Bot:
        async def send_message(self, *args, **kwargs): sent.append((args, kwargs))
    ctx = type("C", (), {"bot": Bot()})()
    monkeypatch.setattr(feat_notify.db, "get_listing", lambda _: listing())
    monkeypatch.setattr(feat_notify.db, "flag_false_refresh", lambda _: {"false_count": 1})
    from core import utils
    monkeypatch.setattr(utils, "broker_profile_score", lambda _: {"score": 10})
    monkeypatch.setattr(utils, "get_pronoun", lambda _: "anh")
    asyncio.run(feat_notify.penalize_false_amenity(ctx, "x"))
    assert ESCAPED in sent[-1][0][1]
    assert_telegram_html(sent[-1][0][1])


def test_match_html_requirement_summary_escapes(monkeypatch):
    q = CaptureQuery()
    q.data = "mresp:connect:req:2"
    sent = []
    class Bot:
        async def send_message(self, *args, **kwargs): sent.append((args, kwargs))
    ctx = type("C", (), {"bot": Bot()})()
    monkeypatch.setattr(feat_match.db, "set_match_consent", lambda *args, **kwargs: ({"id": "x"}, False))
    monkeypatch.setattr(feat_match.db, "get_match_request", lambda _: {"requirements_summary": PAYLOAD})
    asyncio.run(feat_match.match_connect_request(type("U", (), {"callback_query": q})(), ctx))
    assert sent and ESCAPED in sent[-1][1]["text"]
    assert_telegram_html(sent[-1][1]["text"])


def test_match_html_requirement_summary_escapes_real_request_id(monkeypatch):
    db.get_or_create_broker(1, "owner", "Owner")
    db.get_or_create_broker(2, "responder", "Responder")
    cid = db.create_client(1, name="Lan", requirements={"bedrooms": 2})
    req_id = db.match.create_match_request(1, cid, PAYLOAD)
    db.match.add_match_response(req_id, 2, listing_ids=["tg:one"])
    q = CaptureQuery(); q.data = f"mresp:connect:{req_id}:2"
    sent = []
    class Bot:
        async def send_message(self, *args, **kwargs): sent.append((args, kwargs))
    ctx = type("C", (), {"bot": Bot()})()
    asyncio.run(feat_match.match_connect_request(type("U", (), {"callback_query": q})(), ctx))
    assert sent and ESCAPED in sent[-1][1]["text"]
    assert_telegram_html(sent[-1][1]["text"])


def test_premium_html_display_name_escapes(monkeypatch):
    q = CaptureQuery()
    q.data = "premium:paid:pro"
    sent = []
    class Bot:
        async def send_message(self, *args, **kwargs): sent.append((args, kwargs))
    ctx = type("C", (), {"bot": Bot(), "user_data": {}})()
    monkeypatch.setattr(feat_premium, "get_pronoun", lambda _: "anh")
    db.get_or_create_broker(1, "html", PAYLOAD)
    db.update_broker(1, display_name=PAYLOAD)
    monkeypatch.setattr(feat_premium.config, "ADMIN_TELEGRAM_ID", 9)
    asyncio.run(feat_premium.premium_paid_cb(type("U", (), {"callback_query": q})(), ctx))
    assert ESCAPED in sent[-1][0][1]
    assert_telegram_html(sent[-1][0][1])


def test_match_response_summary_keeps_user_values_safe(monkeypatch):
    monkeypatch.setattr(feat_match.db, "get_client", lambda _: {"name": PAYLOAD})
    monkeypatch.setattr(feat_match.db, "get_listing", lambda _: listing())
    text, _ = feat_match._responses_text_kb(
        {"client_id": "c", "id": "req"}, [{"listing_ids": '["l"]', "match_scores": '{}',
                            "responder_broker_id": 1, "id": "r"}])
    assert html.escape(PAYLOAD, quote=False) in text
    assert_telegram_html(text)


def test_payment_receipt_caption_escapes_broker_and_deal(monkeypatch):
    class Bot:
        async def send_photo(self, **kwargs): self.caption = kwargs["caption"]
    class Ctx: bot = Bot()
    monkeypatch.setattr(feat_payment.config, "ADMIN_TELEGRAM_ID", 1)
    monkeypatch.setattr(feat_payment.db, "get_broker", lambda _: {"display_name": PAYLOAD})
    monkeypatch.setattr(feat_payment, "deal_label", lambda _: PAYLOAD)
    ctx = Ctx()
    asyncio.run(feat_payment.forward_receipt_to_admin(ctx, 2, {"id": "d", "commission_vnd": 1}, "f"))
    assert ctx.bot.caption.count(ESCAPED) == 2
    assert_telegram_html(ctx.bot.caption)
