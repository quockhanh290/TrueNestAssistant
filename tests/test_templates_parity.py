"""Pins what the Telegram bot sends today when a broker taps a message template.

Lượt 0 of docs/design/templates-marketing-2026-10-18.md (section 4.2, 6).
Test only: no source file is changed here. Each expected text below was captured
by running the real handler feat_templates.tpl_use on the code as it was when
this file was written, then stripping the title line and the instruction line
and undoing HTML escaping (html.unescape), as section 4.2 says.

Intentional round-1 changes (section 4.2): deleted listings are skipped,
placeholder filling is one pass, and the default pronoun after a sentence end
is capitalized.
"""
import asyncio
import html

import pytest

from core import config
import db
from listings import feat_templates
from listings.feat_templates import TPL_BUILTINS
from test_flows import MockCallbackQuery, MockUpdate, MockUser


BROKER_A = 710001
BROKER_B = 710002
CUSTOM_NAME = "Mẫu riêng"
CUSTOM_CONTENT = ("Chào {client_name}, em {broker_name} gửi giá {price}/tháng, "
                  "căn {bedrooms} ở {district}. {time} {date} nhé {client_name} & {broker_name}")
REJECT_TEXT = "Mẫu này không còn nữa."

CONTEXTS = ("no_client", "client_without_viewed_listing",
            "client_with_viewed_listing", "client_of_other_broker")
TEMPLATES = ("chao", "baogia", "hen", "thuongluong", "custom", "custom_other")
BEHAVIOUR_NAME = {
    "chao": "greeting", "baogia": "quote", "hen": "viewing_appointment",
    "thuongluong": "negotiation", "custom": "custom_own",
    "custom_other": "custom_other_broker",
}


def run_case(template, ctx):
    """Run the real tpl_use handler once on the DB at config.DB_PATH.

    Returns the text the bot sent, stripped as section 4.2 says.
    """
    db.init_db()
    db.get_or_create_broker(BROKER_A, "broker_a", "Hùng")
    db.get_or_create_broker(BROKER_B, "broker_b", "Lan")
    listing_id = db.create_listing(
        BROKER_A, raw_text="Căn test",
        parsed={"price_vnd": 12000000, "bedrooms": 2.0, "district": "Hải Châu"})
    client_a = db.create_client(BROKER_A, name="Minh & Thảo")
    client_b = db.create_client(BROKER_B, name="Khách của Lan")

    if template == "custom":
        key = db.create_template(BROKER_A, CUSTOM_NAME, CUSTOM_CONTENT)
        label = CUSTOM_NAME
    elif template == "custom_other":
        key = db.create_template(BROKER_B, CUSTOM_NAME, CUSTOM_CONTENT)
        label = CUSTOM_NAME
    else:
        key = template
        label = TPL_BUILTINS[template][0]

    if ctx == "no_client":
        client_id = "-"
    elif ctx == "client_without_viewed_listing":
        client_id = client_a
    elif ctx == "client_with_viewed_listing":
        db.link_listing(client_a, listing_id, broker_id=BROKER_A)
        client_id = client_a
    elif ctx == "client_of_other_broker":
        client_id = client_b
    else:
        raise ValueError(ctx)

    outbox = []
    q = MockCallbackQuery(outbox, f"tpl:use:{key}@{client_id}",
                          MockUser(BROKER_A), None)
    asyncio.run(feat_templates.tpl_use(MockUpdate(callback_query=q), None))
    raw = outbox[-1]["text"]

    head = html.escape(label) + ":\n\n"
    # BWFIX2 E (28/11): the tail is now a blank hint and the Sao chép note, both in <i>; the
    # filled text is everything up to the first italic block.
    cut = raw.find("<i>", len(head))
    if raw.startswith(head) and cut > 0 and raw[:cut].endswith("\n\n"):
        return html.unescape(raw[len(head):cut - 2])
    return raw


# (template, context, text the bot sends today). Generated from a real run.
CASES = [
    ('chao', 'no_client',
     'Chào anh/chị! Em là Hùng, môi giới nhà cho thuê ở Đà Nẵng. Anh/chị đang tìm căn như thế nào ạ? Cho em xin số phòng ngủ, khu vực và ngân sách khoảng bao nhiêu để em lọc căn hợp nhé.'),
    ('chao', 'client_without_viewed_listing',
     'Chào Minh & Thảo! Em là Hùng, môi giới nhà cho thuê ở Đà Nẵng. Minh & Thảo đang tìm căn như thế nào ạ? Cho em xin số phòng ngủ, khu vực và ngân sách khoảng bao nhiêu để em lọc căn hợp nhé.'),
    ('chao', 'client_with_viewed_listing',
     'Chào Minh & Thảo! Em là Hùng, môi giới nhà cho thuê ở Đà Nẵng. Minh & Thảo đang tìm căn như thế nào ạ? Cho em xin số phòng ngủ, khu vực và ngân sách khoảng bao nhiêu để em lọc căn hợp nhé.'),
    ('chao', 'client_of_other_broker',
     'Chào anh/chị! Em là Hùng, môi giới nhà cho thuê ở Đà Nẵng. Anh/chị đang tìm căn như thế nào ạ? Cho em xin số phòng ngủ, khu vực và ngân sách khoảng bao nhiêu để em lọc căn hợp nhé.'),
    ('baogia', 'no_client',
     'Dạ căn [số phòng] ở [khu vực] giá [giá]/tháng ạ. Anh/chị muốn đi xem lúc nào để em hẹn chủ nhà ạ?'),
    ('baogia', 'client_without_viewed_listing',
     'Dạ căn [số phòng] ở [khu vực] giá [giá]/tháng ạ. Minh & Thảo muốn đi xem lúc nào để em hẹn chủ nhà ạ?'),
    ('baogia', 'client_with_viewed_listing',
     'Dạ căn 2PN ở Hải Châu giá 12tr/tháng ạ. Minh & Thảo muốn đi xem lúc nào để em hẹn chủ nhà ạ?'),
    ('baogia', 'client_of_other_broker',
     'Dạ căn [số phòng] ở [khu vực] giá [giá]/tháng ạ. Anh/chị muốn đi xem lúc nào để em hẹn chủ nhà ạ?'),
    ('hen', 'no_client',
     'Dạ em dẫn anh/chị đi xem căn ở [khu vực] vào [giờ] ngày [ngày] được không ạ? Nếu giờ này chưa tiện, anh/chị cho em xin giờ khác nhé.'),
    ('hen', 'client_without_viewed_listing',
     'Dạ em dẫn Minh & Thảo đi xem căn ở [khu vực] vào [giờ] ngày [ngày] được không ạ? Nếu giờ này chưa tiện, Minh & Thảo cho em xin giờ khác nhé.'),
    ('hen', 'client_with_viewed_listing',
     'Dạ em dẫn Minh & Thảo đi xem căn ở Hải Châu vào [giờ] ngày [ngày] được không ạ? Nếu giờ này chưa tiện, Minh & Thảo cho em xin giờ khác nhé.'),
    ('hen', 'client_of_other_broker',
     'Dạ em dẫn anh/chị đi xem căn ở [khu vực] vào [giờ] ngày [ngày] được không ạ? Nếu giờ này chưa tiện, anh/chị cho em xin giờ khác nhé.'),
    ('thuongluong', 'no_client',
     'Dạ giá chủ nhà đang đưa ra là [giá]/tháng ạ. Em sẽ trao đổi lại với chủ để xin mức tốt hơn cho anh/chị, có kết quả em báo ngay nhé.'),
    ('thuongluong', 'client_without_viewed_listing',
     'Dạ giá chủ nhà đang đưa ra là [giá]/tháng ạ. Em sẽ trao đổi lại với chủ để xin mức tốt hơn cho Minh & Thảo, có kết quả em báo ngay nhé.'),
    ('thuongluong', 'client_with_viewed_listing',
     'Dạ giá chủ nhà đang đưa ra là 12tr/tháng ạ. Em sẽ trao đổi lại với chủ để xin mức tốt hơn cho Minh & Thảo, có kết quả em báo ngay nhé.'),
    ('thuongluong', 'client_of_other_broker',
     'Dạ giá chủ nhà đang đưa ra là [giá]/tháng ạ. Em sẽ trao đổi lại với chủ để xin mức tốt hơn cho anh/chị, có kết quả em báo ngay nhé.'),
    ('custom', 'no_client',
     'Chào anh/chị, em Hùng gửi giá [giá]/tháng, căn [số phòng] ở [khu vực]. [giờ] [ngày] nhé anh/chị & Hùng'),
    ('custom', 'client_without_viewed_listing',
     'Chào Minh & Thảo, em Hùng gửi giá [giá]/tháng, căn [số phòng] ở [khu vực]. [giờ] [ngày] nhé Minh & Thảo & Hùng'),
    ('custom', 'client_with_viewed_listing',
     'Chào Minh & Thảo, em Hùng gửi giá 12tr/tháng, căn 2PN ở Hải Châu. [giờ] [ngày] nhé Minh & Thảo & Hùng'),
    ('custom', 'client_of_other_broker',
     'Chào anh/chị, em Hùng gửi giá [giá]/tháng, căn [số phòng] ở [khu vực]. [giờ] [ngày] nhé anh/chị & Hùng'),
    ('custom_other', 'client_with_viewed_listing',
     'Mẫu này không còn nữa.'),
]

CASE_IDS = [f"{BEHAVIOUR_NAME[t]}-{c}" for t, c, _ in CASES]


@pytest.fixture
def tpl_db(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "tpl_parity.db"))
    return config.DB_PATH


def test_case_list_is_not_empty():
    assert CASES, "no pinned cases: the parity list must not be empty"
    assert len(CASES) == 21
    assert {t for t, _, _ in CASES} == set(TEMPLATES)


@pytest.mark.parametrize("template,ctx,expected", CASES, ids=CASE_IDS)
def test_template_text_matches_bot_today(template, ctx, expected, tpl_db):
    assert run_case(template, ctx) == expected
