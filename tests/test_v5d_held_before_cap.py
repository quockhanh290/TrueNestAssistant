"""V5d (staging 17/11 lượt 3): a post the broker already holds is not a new post - check it BEFORE the 5-post cap."""
import asyncio
import time

import bot
import db
from core import config
from core.utils import _buffers
from intake import feat_intake
from test_flows import MockChat, MockContext, MockMessage, MockUpdate, MockUser

POSTS = [
    "Cho thuê căn 2PN An Hải Bắc giá 11tr, 60m2, nội thất đầy đủ, ban công, liên hệ 0905123451",
    "Cho thuê căn 2PN Mỹ An giá 12tr, 62m2, nội thất đầy đủ, ban công, liên hệ 0905123452",
    "Cho thuê căn hộ 2 phòng ngủ 2 phòng tắm, hồ bơi, sân thượng, full nội thất, 25tr/tháng. Liên hệ 0905123453 Zalo.",
    "Cho thuê căn 3PN Hòa Xuân giá 14tr, 80m2, nội thất đầy đủ, ban công, liên hệ 0905123454",
    "Cho thuê căn 1PN Sơn Trà giá 9tr, 40m2, nội thất đầy đủ, ban công, liên hệ 0905123455",
]
EDITED_THIRD = ("Cho thuê ngay căn hộ 2PN 2WC, hồ bơi, tầng thượng, full nội thất, "
                "25tr/tháng. Liên hệ 0905123453 Zalo/WhatsApp.")


def _setup(tmp_path, monkeypatch, name, uid, n):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / f"{name}.sqlite"))
    db.init_db()
    db.get_or_create_broker(uid, name, "Anh " + name)
    db.update_broker(uid, pronoun="anh")
    t0 = time.time() - 1000
    for i in range(n):
        db.create_paste_draft(uid, uid, POSTS[i], [], source="text", now=t0 + i)
    outbox = []
    return MockContext(outbox), outbox


def _flush_paste(uid, text, ctx, outbox):
    """The real path: text arrives, the 5 s window closes, _flush_after_inner keeps it."""
    msg = MockMessage(outbox, MockChat(uid), MockUser(uid), text=text)

    async def go():
        await bot.on_text(MockUpdate(message=msg), ctx)
        _buffers[uid]["deadline"] = 0
        await feat_intake._flush_after_inner(uid, ctx)

    asyncio.run(go())


def _pending(uid):
    import sqlite3
    con = sqlite3.connect(config.DB_PATH)
    try:
        return con.execute("SELECT COUNT(*) FROM paste_drafts WHERE broker_id=? AND source LIKE 'cap_pending:%'",
                           (uid,)).fetchone()[0]
    finally:
        con.close()


def test_full_house_repasting_a_held_post_says_already_held_not_cap(tmp_path, monkeypatch):
    uid = 886001
    ctx, outbox = _setup(tmp_path, monkeypatch, "d1", uid, 5)
    before = [r["id"] for r in db.list_paste_drafts(uid)]
    _flush_paste(uid, EDITED_THIRD, ctx, outbox)
    text = ctx.bot.edits[-1][0]
    assert text.startswith("Bài này em đang giữ rồi:"), text
    assert "đang có 5 bài chờ ảnh" not in text
    assert _pending(uid) == 0
    assert [r["id"] for r in db.list_paste_drafts(uid)] == before


def test_below_cap_repasting_a_held_post_makes_no_second_draft_on_the_real_path(tmp_path, monkeypatch):
    uid = 886002
    ctx, outbox = _setup(tmp_path, monkeypatch, "d2", uid, 3)
    _flush_paste(uid, EDITED_THIRD, ctx, outbox)
    assert len(db.list_paste_drafts(uid)) == 3, "dán lại bài đang giữ không được tạo bài thứ tư"
    assert ctx.bot.edits[-1][0].startswith("Bài này em đang giữ rồi:")


def test_full_house_a_really_new_post_still_asks(tmp_path, monkeypatch):
    uid = 886003
    ctx, outbox = _setup(tmp_path, monkeypatch, "d3", uid, 5)
    _flush_paste(uid, "Cho thuê nhà 3PN Hòa Xuân giá 40tr, diện tích 120m2, liên hệ 0905123499", ctx, outbox)
    assert ctx.bot.edits[-1][0].startswith("Anh đang có 5 bài chờ ảnh rồi")
    assert _pending(uid) == 1


# ---- staging 17/11: "Khách ..., cần căn 1 phòng ngủ ..." was kept as a rental post ----
def test_client_request_with_spelled_out_bedrooms_is_a_renter_request():
    from intake import parser
    text = ("Khách Minh Thử Một, cần căn 1 phòng ngủ khu An Thượng hoặc Hải Châu, ngân sách 12 triệu/tháng, "
            "dọn vào đầu tháng 12, thuê 6 tháng. Zalo 0900025101")
    assert parser.intake_verdict(text)[0] == "renter_request"
    assert parser.intake_verdict("Khách Hà cần căn 2 phòng ngủ Sơn Trà dưới 10tr, Zalo 0905222961")[0] == "renter_request"


def test_offers_with_bedrooms_are_still_listings():
    from intake import parser
    for t in ("Cho thuê căn 1 phòng ngủ khu An Thượng, 12tr/tháng, full nội thất, liên hệ 0905123456",
              "Căn 2 phòng ngủ Sơn Trà 15tr, ban công, nội thất đầy đủ. Zalo 0905123457"):
        assert parser.intake_verdict(t)[0] == "listing", t


# ---- staging 17/11: after "Có, bỏ" the confirm button must not stay on the message ----
def _tap(uid, data, ctx, outbox, text="Bài đang giữ"):
    from test_flows import MockCallbackQuery
    msg = MockMessage(outbox, MockChat(uid), MockUser(uid), text=text)
    q = MockCallbackQuery(outbox, data, MockUser(uid), msg)
    asyncio.run(feat_intake.kept_paste_callback(MockUpdate(callback_query=q), ctx))
    return [o for o in outbox if o.get("kind") == "edit"][-1]


def _no_buttons(edit):
    m = edit.get("markup")
    return m is None or not any(m.inline_keyboard)


def test_cancelyes_leaves_no_buttons_on_the_message(tmp_path, monkeypatch):
    uid = 886010
    ctx, outbox = _setup(tmp_path, monkeypatch, "d10", uid, 2)
    pid = db.list_paste_drafts(uid)[0]["id"]
    ask = _tap(uid, f"paste:cancel:{pid}", ctx, outbox)
    assert any(b.text == "Có, bỏ" for r in ask["markup"].inline_keyboard for b in r)
    done = _tap(uid, f"paste:cancelyes:{pid}", ctx, outbox)
    assert done["text"] == "Đã hủy bài này rồi nhé."
    assert _no_buttons(done), done
    again = _tap(uid, f"paste:cancelyes:{pid}", ctx, outbox)
    assert _no_buttons(again), "bấm lại cũng không được hiện nút"


# ---- staging 17/11 V6.5: "Khách ..., cần căn 1PN 8tr" must read as a client request ----
def test_client_request_with_cần_căn_nPN_or_studio_is_a_renter_request():
    from intake import parser
    for t in ("Khách Minh Thử Bảy, cần căn 1PN 8tr, Sơn Trà hoặc An Thượng",
              "Khách Lan cần căn 2PN dưới 12tr khu Hải Châu, Zalo 0905222962",
              "Khách Hùng cần căn studio 7tr Sơn Trà, Zalo 0905222963"):
        assert parser.intake_verdict(t)[0] == "renter_request", t
    for t in ("Cho thuê căn 1PN Sơn Trà 8tr, full nội thất, liên hệ 0905123458",
              "Căn studio Sơn Trà 7tr, ban công, nội thất đầy đủ. Zalo 0905123459"):
        assert parser.intake_verdict(t)[0] == "listing", t


# ---- V6.5: a client who accepts several areas keeps them when the broker saves without touching the area ----
def test_saving_the_client_form_without_touching_the_area_keeps_accepted_areas(tmp_path, monkeypatch):
    from webapp import api_clients_deals
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "areas.sqlite"))
    db.init_db()
    uid = 886020
    db.get_or_create_broker(uid, "areas", "Anh areas")
    cid = db.create_client(uid, name="Khach Nhieu Khu", phone="0905222964")
    db.update_client(cid, broker_id=uid, accepted_areas=["Sơn Trà", "Hải Châu"])
    for fields in ({"name": "Khach Nhieu Khu 2"}, {"budget_max": 9000000}, {"pets": "1 mèo"}):
        api_clients_deals._update_client(uid, cid, fields)
        assert db.get_client(cid)["accepted_areas"] == ["Sơn Trà", "Hải Châu"], fields
    # choosing a single district on purpose does replace the list (that is the documented behaviour)
    api_clients_deals._update_client(uid, cid, {"district": "Sơn Trà"})
    assert db.get_client(cid)["accepted_areas"] == ["Sơn Trà"]


def test_client_edit_form_shows_the_accepted_areas_instead_of_choose_a_district():
    import os
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            "webapp", "static", "v2", "pages-forms.js"), encoding="utf-8").read()
    assert "districtField.placeholder = areas.join(', ')" in src and "Đang nhận các khu: " in src
