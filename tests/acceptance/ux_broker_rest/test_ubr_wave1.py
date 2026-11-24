"""UX-BROKER-REST wave 1: items 4, 8a, 16, 17, 18, 19, 20, 21, 22b (spec .coord/ux-broker-rest/spec.md).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or xfail these tests.
RED = fails on main 01afd585 for the reason in the assert message; GUARD = passes today and must keep passing.
"""
import re

import db
from db.match import add_match_response, create_match_request, get_match_request, request_summary_line
from tgkit.keyboard_policy import ROW_LABEL_LIMIT
from ubr_harness import (GROUP_ID, OTHER, OWNER, THIRD, Question, buttons, cbs, edits, h, kb_rows,  # noqa: F401
                         label_of, new_msgs, plain, rows, sends, tap_on, texts)

SUMMARY = "2PN Hải Châu 8tr-13tr"


def _request(h, n_responders=2):
    h.broker(THIRD, "anh", "pro")
    cid = db.create_client(OWNER, name="Khách UBR", phone="0911000777",
                           requirements={"bedrooms": 2, "district": "Hải Châu",
                                         "min_price": 8_000_000, "max_price": 13_000_000})
    rid = create_match_request(OWNER, cid, SUMMARY)
    for mg in (OTHER, THIRD)[:n_responders]:
        add_match_response(rid, mg, listing_ids=[h.listing(mg)])
    return rid, cid


def _shown_list(h, rid):
    q = Question(h, OWNER)
    shown = edits(tap_on(h, q, f"mresp:view:{rid}"))
    assert shown and "Môi giới 1" in shown[-1]["text"] and "Môi giới 2" in shown[-1]["text"], "setup: no list"
    return q


# ---------------------------------------------------------------- item 4

def test_i4_connect_keeps_the_list_and_marks_the_tapped_broker(h):          # RED
    rid, _ = _request(h)
    q = _shown_list(h, rid)
    out = tap_on(h, q, f"mresp:connect:{rid}:{OTHER}")
    assert len(new_msgs(out, OTHER)) == 1, "setup: no invitation sent"
    ed = edits(out)
    assert ed, "item 4: the list message was not re-drawn"
    last = ed[-1]
    assert "Môi giới 1" in last["text"] and "Môi giới 2" in last["text"], \
        f"item 4: Connect turned the responder list into one line: {last['text']!r}"
    assert f"mresp:connect:{rid}:{THIRD}" in cbs(last), "item 4: the other broker's Connect button is gone"
    assert f"mresp:msg:{rid}:{THIRD}" in cbs(last), "item 4: the other broker's Message button is gone"
    assert label_of(last, f"mresp:connect:{rid}:{OTHER}") == "⏳ Đã gửi lời mời", \
        f"item 4: tapped button label is {label_of(last, f'mresp:connect:{rid}:{OTHER}')!r}"


def test_i4_reopened_list_still_shows_the_sent_invitation(h):              # RED
    rid, _ = _request(h)
    tap_on(h, _shown_list(h, rid), f"mresp:connect:{rid}:{OTHER}")
    again = edits(tap_on(h, Question(h, OWNER), f"mresp:view:{rid}"))[-1]
    assert label_of(again, f"mresp:connect:{rid}:{OTHER}") == "⏳ Đã gửi lời mời"
    assert label_of(again, f"mresp:connect:{rid}:{THIRD}") != "⏳ Đã gửi lời mời"


def test_i4_second_connect_tap_only_answers(h):                            # RED
    rid, _ = _request(h)
    q = _shown_list(h, rid)
    tap_on(h, q, f"mresp:connect:{rid}:{OTHER}")
    out = tap_on(h, q, f"mresp:connect:{rid}:{OTHER}")
    assert sends(out, OTHER) == [], "item 4/P3: second tap re-sent the invitation"
    assert edits(out) == [], f"item 4: second tap overwrote the list: {texts(edits(out))!r}"
    assert any(a.get("show_alert") and "đã gửi rồi" in (a.get("text") or "") for a in h.last_query.answers), \
        h.last_query.answers


def test_i4_message_prompt_is_a_new_message(h):                            # RED
    rid, _ = _request(h)
    q = _shown_list(h, rid)
    out = tap_on(h, q, f"mresp:msg:{rid}:{OTHER}")
    assert edits(out) == [], f"item 4: Message overwrote the list: {texts(edits(out))!r}"
    assert any("muốn nhắn gì tới" in (e.get("text") or "") for e in new_msgs(out, OWNER)), texts(out)


def test_i4_open_requests_screen_has_view_responses(h):                    # RED
    rid, cid = _request(h)
    for data in ("menu:match", f"client:reqs:{cid}"):
        screen = edits(h.tap(OWNER, data))[-1]
        label = label_of(screen, f"mresp:view:{rid}")
        assert label and "Xem phản hồi" in label, f"item 4: {data} has no 👀 Xem phản hồi: {cbs(screen)}"
        assert f"mreq:close:{rid}" in cbs(screen), "close button must stay"
        assert len(buttons(screen)) <= 6


# ---------------------------------------------------------------- item 8a

def _xclient(h):
    return h.client(OWNER, name="chị Lan", gender="female")


def test_i8_broadcast_branch_is_deleted(h):                               # RED
    from broker_clients import feat_match
    assert not hasattr(feat_match, "match_broadcast_send"), "item 8: dead client:broadcast handler still present"
    cid = _xclient(h)
    before = len(rows(h, "SELECT id FROM match_requests"))
    out = h.tap(OWNER, f"client:broadcast:{cid}")
    assert len(rows(h, "SELECT id FROM match_requests")) == before, "item 8: a stale broadcast button still posts"
    assert sends(out, GROUP_ID) == []


def test_i8_xpost_shows_a_preview_and_posts_nothing(h):                   # RED
    cid = _xclient(h)
    out = h.tap(OWNER, f"client:xpost:{cid}")
    assert rows(h, "SELECT id FROM match_requests") == [], "item 8: xpost posted with one tap, no preview"
    want = ("📣 Đăng tìm liên môi giới cho chị Lan?\n"
            "Em sẽ gửi nhu cầu này tới các môi giới có căn khớp:\n"
            f"💰 {request_summary_line({'client_id': cid})}\n"
            "Chỉ hiện nhu cầu, không lộ tên và SĐT khách.")
    screen = edits(out)[-1]
    assert plain(screen["text"]) == want, plain(screen["text"])
    assert label_of(screen, f"client:xpostok:{cid}") == "📣 Đăng tìm"
    assert f"client:{cid}:0:a:a" in cbs(screen)


def test_i8_xpostok_posts_once_and_links_the_request(h):                  # RED
    cid = _xclient(h)
    q = Question(h, OWNER)
    out = tap_on(h, q, f"client:xpostok:{cid}")
    assert len(rows(h, "SELECT id FROM match_requests")) == 1, "item 8: confirm did not post"
    screen = edits(out)[-1]
    # BTNLOCK r2 kind G (24/11): the lock keyboard replaces the handler's, only "✓ Đã gửi HH:MM" (Vietnam time) is left
    labels = [b.text for b in buttons(screen)]
    assert len(labels) == 1 and re.fullmatch(r"✓ Đã gửi \d\d:\d\d", labels[0]), labels
    dms = len(sends(out, OTHER))
    again = tap_on(h, q, f"client:xpostok:{cid}")
    assert len(rows(h, "SELECT id FROM match_requests")) == 1, "item 8: second confirm posted again"
    assert sends(again, OTHER) == [] and sends(again, GROUP_ID) == [], f"item 8: second confirm sent again (first: {dms})"


# ---------------------------------------------------------------- item 16

def test_i16_feedback_reminder_two_rows_of_two(h):                        # RED
    from reminders import feat_remind_viewings
    vid = "vw:test-ubr"
    kb = feat_remind_viewings._feedback_markup(vid).inline_keyboard
    labels = [[b.text for b in r] for r in kb]
    assert labels[0] == ["✅ Đã xem", "👍 Khách thích"], labels
    assert labels[1] == ["🚫 Không đến", "❌ Hủy lịch"], labels
    assert [[b.callback_data for b in r] for r in kb[:2]] == [
        ["vw:seen:" + vid, "vw:liked:" + vid], ["vw:noshow:" + vid, "vw:cancelrem:" + vid]]
    for r in kb:
        for b in r:
            assert len(b.text) <= ROW_LABEL_LIMIT[len(r)], f"item 16: {b.text!r} cut in a row of {len(r)}"


# ---------------------------------------------------------------- items 17, 18

def test_i17_invitation_wording(h):                                       # RED
    rid, _ = _request(h, 1)
    out = tap_on(h, Question(h, OWNER), f"mresp:connect:{rid}:{OTHER}")
    inv = new_msgs(out, OTHER)
    assert len(inv) == 1
    assert plain(inv[0]["text"]) == (
        f"🤝 Môi giới đang tìm căn [{SUMMARY}] muốn kết nối trực tiếp với chị. "
        "Liên hệ chỉ hiện khi cả hai bên đồng ý. Chị đồng ý không ạ?"), plain(inv[0]["text"])


def test_i18_decline_wording(h):                                          # RED
    rid, _ = _request(h, 1)
    tap_on(h, Question(h, OWNER), f"mresp:connect:{rid}:{OTHER}")
    out = h.tap(OTHER, f"mresp:decline:{rid}")
    told = new_msgs(out, OWNER)
    assert [plain(e["text"]) for e in told] == ["Môi giới bên kia chưa muốn kết nối lúc này ạ."], texts(told)


# ---------------------------------------------------------------- item 19

def test_i19_after_sending_wording_and_button(h):                         # RED
    cid = _xclient(h)
    lids = [h.listing(OWNER), h.listing(OWNER)]
    h.ctx(OWNER).user_data["send2client"] = {"client_id": cid, "selected": lids, "cands": lids, "page": 0,
                                             "auto": False, "template": "greet"}
    out = h.tap(OWNER, "send2client:sent")
    screen = edits(out)[-1]
    first = plain(screen["text"]).splitlines()[0]
    assert first == ("Em đã ghi gửi 2 căn cho chị Lan ✓. Khi chị ấy trả lời, anh bấm [Khách đã chọn căn]. "
                     "Em sẽ nhắc lại sau 2 ngày."), first
    assert label_of(screen, f"send2client:followup:{cid}") == "Khách đã chọn căn", cbs(screen)
    assert "menu:back" in cbs(screen)


# ---------------------------------------------------------------- item 20

def test_i20_summary_card_says_you_can_type_to_fix(h):                    # RED
    from core import utils
    lid = h.listing(OWNER)
    text, _kb = utils._confirm_summary(db.get_listing(lid), "anh")
    assert "Đúng hết chưa anh? Chỗ nào chưa đúng anh gõ lại luôn (vd: 2PN, giá 13tr)." in plain(text), plain(text)


# ---------------------------------------------------------------- item 21

def test_i21_empty_overview_names_real_buttons(h):                        # RED
    screen = edits(h.tap(OWNER, "menu:match"))[-1]
    body = plain(screen["text"])
    assert "Nhờ broker khác tìm" not in body and "lên nhóm" not in body, body
    assert ("Mở 👥 Khách hàng → chọn khách → 🏠 Gợi ý tin → 📣 Đăng tìm liên môi giới "
            "để nhờ môi giới khác tìm căn nhé.") in body, body


def test_i21_named_buttons_exist(h):                                      # GUARD
    cid = h.client(OWNER, name="Khách không khớp", district="Liên Chiểu", max_price=3_000_000)
    card = h.tap(OWNER, f"client:{cid}:0:a:a")
    assert any(b.text == "🏠 Gợi ý tin" for e in card for b in buttons(e)), "client card lost 🏠 Gợi ý tin"
    match = h.tap(OWNER, f"client:match:{cid}")
    assert any(b.text == "📣 Đăng tìm liên môi giới" for e in match for b in buttons(e)), texts(match)


# ---------------------------------------------------------------- item 22b

def test_i22b_close_asks_first(h):                                        # RED
    rid, cid = _request(h, 1)
    out = tap_on(h, Question(h, OWNER), f"mreq:close:{rid}")
    assert get_match_request(rid)["status"] in ("open", "matched"), "item 22: closed with one tap"
    assert sends(out, OTHER) == [], "item 22: proposers told before the broker confirmed"
    screen = edits(out)[-1]
    assert plain(screen["text"]) == "Đóng yêu cầu này? Có 1 môi giới đã đề xuất, em sẽ báo họ.", screen["text"]
    assert label_of(screen, f"mreq:closeyes:{rid}") == "Đóng"
    assert label_of(screen, f"client:reqs:{cid}") == "Giữ lại"


def test_i22b_close_without_responders_asks_short(h):                     # RED
    rid, _ = _request(h, 0)
    screen = edits(tap_on(h, Question(h, OWNER), f"mreq:close:{rid}"))[-1]
    assert plain(screen["text"]) == "Đóng yêu cầu này?", screen["text"]


def test_i22b_yes_closes_once_and_locks(h):                               # RED
    rid, _ = _request(h, 1)
    q = Question(h, OWNER)
    out = tap_on(h, q, f"mreq:closeyes:{rid}")
    assert get_match_request(rid)["status"] == "closed"
    assert len(sends(out, OTHER)) == 1, "proposer must be told once"
    screen = edits(out)[-1]
    assert plain(screen["text"]).startswith("Em đã đóng yêu cầu rồi nhé ✓")
    assert [b.text for b in buttons(screen)] == ["✓ Đã đóng"], [b.text for b in buttons(screen)]   # BTNLOCK r2 kind K
    again = tap_on(h, q, f"mreq:closeyes:{rid}")
    assert sends(again, OTHER) == [] and sends(again, GROUP_ID) == [], "item 22: second yes notified again"
