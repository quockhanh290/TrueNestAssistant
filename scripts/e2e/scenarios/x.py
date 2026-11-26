"""X family (liên môi giới / cross-broker): one real check body per code.

Same contract as r.py / v.py: build state, act through the real bot handlers and
the local webapp server, assert the values docs/e2e-checks/X_Z.md names.
Findings use hard() / missing() ("THIẾU SẢN PHẨM:") / soft() / qs() of r.Checks.
Helpers below only BUILD state, CALL routes or READ messages; every assertion
lives inside the code's own function.

Chưa kiểm (cần Chromium): hiển thị trang /v2/xbroker/<id>, nút "Đề xuất ngay" mở
đúng trang trong Telegram thật.
"""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..", "..")))
import json
import re
import sqlite3
from contextlib import ExitStack
from types import SimpleNamespace
from unittest.mock import patch

from core import config
import db
from geo import locations
from scripts.e2e.scenario_support import call, counters, truenest_debt_deal
from scripts.e2e.scenarios.r import Checks, Env

GROUP = -1001234500
OWNER_PHONE_A = "0933000111"          # phone Env gives the poster (seed broker)
PRICE_MIN, PRICE_MAX = 8_000_000, 13_000_000
SUMMARY = "2PN Hải Châu 8tr-13tr"
ANH = re.compile(r"\b[Aa]nh\b(?! em)")


# ---------------------------------------------------------------- state builders
class World:
    """Poster A (Max, anh), responder X (Max, chị), free F (anh), broker N (no fit)."""

    def __init__(self, sim, poster_tier="max"):
        self.sim, self.poster_tier = sim, poster_tier

    def __enter__(self):
        from mt_harness import FakeBot
        self.stack = ExitStack()
        self.e = self.stack.enter_context(Env(self.sim))
        self.stack.enter_context(patch.object(config, "BROKER_GROUP_ID", GROUP))
        bot = self.sim.bot

        async def group_edit(_self, *a, text=None, chat_id=None, message_id=None, reply_markup=None, **k):
            bot.outbox.append({"kind": "gedit", "chat_id": chat_id, "message_id": message_id,
                               "text": text, "markup": reply_markup, "parse_mode": k.get("parse_mode")})

        self.stack.enter_context(patch.object(FakeBot, "edit_message_text", group_edit, create=True))
        e = self.e
        self.A = self.sim.seed["broker_id"]
        e.broker(self.A, self.poster_tier, "anh")
        with sqlite3.connect(self.sim.db_path) as conn:      # seed listings would match the client: park them
            conn.execute("UPDATE tg_listings SET status='rented' WHERE broker_id=?", (self.A,))
        for i in range(10):                      # can_broadcast needs >= 10 submitted listings
            e.listing(f"SIM-A{i}", 9_000_000 + i * 100_000, beds=1, photos=0)
        self.X = e.broker(880010, "max", "chị")
        self.x_fit = [e.listing(f"SIM-X{i}", 11_000_000 + i * 500_000, beds=2, photos=1, uid=self.X)
                      for i in range(3)]
        self.x_wrong_district = e.listing("SIM-XD", 11_000_000, beds=2, photos=1, uid=self.X,
                                          district=locations.OLD_DISTRICTS[1])
        self.x_wrong_beds = e.listing("SIM-X4PN", 11_000_000, beds=4, photos=1, uid=self.X)
        self.F = e.broker(880011, "free", "anh")
        self.f_fit = e.listing("SIM-F0", 12_000_000, beds=2, photos=1, uid=self.F)
        self.N = e.broker(880012, "max", "anh")
        e.listing("SIM-N0", 7_000_000, beds=1, photos=1, uid=self.N)
        self.cid = db.create_client(self.A, name="SIM-KHACH-X", phone="0911000999", requirements_raw="Synthetic",
                                    requirements={"bedrooms": 2, "accepted_bedrooms": ["2"],
                                                  "district": locations.OLD_DISTRICTS[0],
                                                  "max_price": PRICE_MAX, "min_price": PRICE_MIN},
                                    urgency="normal", status="new")
        return self

    def __exit__(self, *exc):
        self.stack.close()


def since(w, uid, start, kinds=("send", "edit", "reply")):
    return [m for m in w.sim.bot.outbox[start:] if m["chat_id"] == uid and m["kind"] in kinds]


def post_request(w, cid=None):
    """Post through the real bot callback (the confirm button of the cross-broker preview).

    26/11: client:broadcast (group post) was deleted 24/11; the only entry is client:xpost -> client:xpostok,
    which DMs matching brokers and posts nothing in the group. X2-X8 still read the group reply flow."""
    w.sim.bot.tap(w.A, f"client:xpostok:{cid or w.cid}")
    rows = w.e.rows("SELECT * FROM match_requests ORDER BY created_at DESC, rowid DESC")
    return rows[0] if rows else {}


def group_reply(w, uid, mr):
    from scripts.e2e.fake_telegram import FakeMessage, MessageUpdate
    from mt_harness import FakeChat, FakeUser
    from broker_clients import feat_match
    msg = FakeMessage(w.sim.bot, FakeChat(GROUP), FakeUser(uid), text="Em có căn phù hợp")
    msg.reply_to_message = SimpleNamespace(message_id=mr["group_message_id"])
    return call(feat_match.on_group_reply(MessageUpdate(msg), w.sim.bot.ctx(uid)))


def tick(w, minutes=0):
    """Advance the fake clock then run the real bot job: expiry release + outbox push."""
    from broker_clients import feat_match
    if minutes:
        w.sim.clock.advance(minutes=minutes)
    start = len(w.sim.bot.outbox)
    call(feat_match.process_outbox_notifications(w.sim.bot.ctx(w.A)))
    return w.sim.bot.outbox[start:]


def web_hold(w, uid, mr_id):
    return w.e.api("POST", f"/api/xbroker/{mr_id}/hold", {}, uid=uid)


def response_row(w, mr_id, uid):
    rows = w.e.rows("SELECT * FROM match_responses WHERE request_id=? AND responder_broker_id=?", (mr_id, uid))
    return rows[0] if rows else None


def btn_data(msg):
    return [b for row in (getattr(msg.get("markup"), "inline_keyboard", None) or []) for b in row]


def all_text(msgs):
    return "\n".join(m.get("text") or "" for m in msgs)


def mr_state(w, mr_id):
    return w.e.rows("SELECT * FROM match_requests WHERE id=?", (mr_id,))[0]


# ============================================================================ X1
def X1(sim):
    """Poster A posts a client's need to brokers with fitting homes (cross-broker, XBROKER2):
    card -> matches -> Đăng tìm liên môi giới -> preview -> Đăng tìm; privacy, DB row, lead DMs, no group post.
    26/11: rewritten from the deleted group post (client:broadcast, removed 24/11 Khanh Q3)."""
    start = counters(sim)
    c = Checks()
    with World(sim) as w:
        bot, e = sim.bot, w.e
        n0 = len(bot.outbox)
        bot.tap(w.A, f"client:{w.cid}:0:a:a")                      # tap 1: client card
        bot.tap(w.A, f"client:match:{w.cid}")                      # tap 2: matches (none -> no-match screen)
        screen = [m for m in bot.outbox[n0:] if m["chat_id"] == w.A][-1]
        labels = [b.text for b in btn_data(screen)]
        post_labels = [t for t in labels if "Đăng tìm liên môi giới" in t]
        c.hard(bool(post_labels), f"màn không có khớp thiếu nút Đăng tìm liên môi giới: {labels}")
        if post_labels:
            bot.tap_label(w.A, post_labels[0], start=n0)           # tap 3: preview, posts nothing yet
        c.hard(not e.rows("SELECT id FROM match_requests"), "màn xem trước đã đăng yêu cầu")
        preview = [m for m in bot.outbox[n0:] if m["chat_id"] == w.A][-1]
        ptext = preview.get("text") or ""
        c.hard("SIM-KHACH-X" in ptext and "0911000999" not in ptext, f"màn xem trước sai: {ptext!r}")
        n1 = len(bot.outbox)
        ok_labels = [b.text for b in btn_data(preview) if "Đăng tìm" in b.text]
        c.hard(bool(ok_labels), f"màn xem trước thiếu nút Đăng tìm: {[b.text for b in btn_data(preview)]}")
        if ok_labels:
            bot.tap_label(w.A, ok_labels[0], start=n1 - 1)          # tap 4: post
        taps = len(bot.taps)
        c.hard(taps <= 4, f"cần ≤4 chạm từ thẻ khách tới đăng (có bước xem trước), thực tế {taps}")
        mrs = e.rows("SELECT * FROM match_requests")
        c.hard(len(mrs) == 1, f"phải có đúng 1 yêu cầu sau khi đăng, có {len(mrs)}")
        mr = mrs[0] if mrs else {}
        c.hard(not [m for m in bot.outbox[n1:] if m["chat_id"] == GROUP], "luồng liên MG không được gửi tin vào nhóm")
        c.hard(mr.get("status") == "open" and "2PN" in mr.get("requirements_summary", "")
               and "Hải Châu" in mr.get("requirements_summary", "")
               and mr.get("broker_id") == w.A and mr.get("client_id") == w.cid,
               f"hàng yêu cầu sai: {mr}")
        posts = e.rows("SELECT source FROM xbroker_posts WHERE request_id=?", (mr.get("id"),))
        c.hard([p["source"] for p in posts] == ["bot"], f"thiếu dòng xbroker_posts nguồn bot: {posts}")
        conf = since(w, w.A, n1)
        c.hard(any("Em báo ngay khi có anh em gửi căn phù hợp" in m["text"] for m in conf),
               f"xác nhận cho A thiếu: {[m['text'] for m in conf]}")
        c.hard(not any(OWNER_PHONE_A in (m.get("text") or "") for m in bot.outbox[n1:] if m["chat_id"] != w.A),
               "tin gửi MG khác lộ SĐT môi giới đăng")
        tick(w)                                                    # outbox: xbroker_lead -> DMs
        # lead DMs: X (chị, Max) and F (anh, free trial) get one; N (no fit) and A none
        dx = since(w, w.X, n1)
        df = since(w, w.F, n1)
        c.hard(len(dx) == 1, f"X phải nhận đúng 1 tin lead, nhận {len(dx)}")
        c.hard(len(df) == 1, f"F (gói free còn dùng thử) phải nhận đúng 1 tin lead, nhận {len(df)}")
        c.hard(not since(w, w.N, n1), "broker không có căn hợp (N) bị nhắn lead")
        c.hard(not [m for m in since(w, w.A, n1) if "Có lead mới" in m["text"]], "A tự nhận lead của mình")
        if dx:
            c.hard("của chị!" in dx[0]["text"] and not ANH.search(dx[0]["text"]),
                   f"tin lead gửi X (chị) sai từ xưng hô: {dx[0]['text']!r}")
            c.hard("SIM-X0" in dx[0]["text"] and "SIM-XD" not in dx[0]["text"] and "SIM-X4PN" not in dx[0]["text"],
                   f"tin lead liệt kê căn không hợp: {dx[0]['text']!r}")
            urls = [getattr(b.web_app, "url", "") for b in btn_data(dx[0]) if getattr(b, "web_app", None)]
            c.hard(len(urls) == 1 and urls[0].endswith("/xbroker/" + mr.get("id", "?")),
                   f"nút Đề xuất ngay phải mở /xbroker/{mr.get('id')}: {urls}")
            c.hard("SIM-KHACH-X" not in dx[0]["text"] and "0911000999" not in dx[0]["text"],
                   "tin lead lộ tên/SĐT khách")
        if df:
            c.hard("còn 3 lượt dùng thử" in df[0]["text"] and "Anh còn" in df[0]["text"],
                   f"tin lead gửi F thiếu số lượt dùng thử: {df[0]['text']!r}")
        # second post for the same client is refused (already_open): still exactly one request, no new lead DM
        n2 = len(bot.outbox)
        bot.tap(w.A, f"client:xpostok:{w.cid}")
        tick(w)
        c.hard(len(e.rows("SELECT id FROM match_requests")) == 1, "đăng lần 2 tạo thêm yêu cầu")
        c.hard(not since(w, w.X, n2) and not since(w, w.F, n2), "đăng lần 2 lại nhắn lead cho MG khác")
        c.hard(any("đã có yêu cầu đang mở" in (m.get("text") or "") for m in since(w, w.A, n2)),
               f"đăng lần 2 thiếu câu từ chối: {[m['text'] for m in since(w, w.A, n2)]}")
        # a stale group-post button left in an old chat must post nothing (branch deleted 24/11)
        n3 = len(bot.outbox)
        bot.tap(w.A, f"client:broadcast:{w.cid}")
        c.hard(len(e.rows("SELECT id FROM match_requests")) == 1
               and not [m for m in bot.outbox[n3:] if m["chat_id"] == GROUP],
               "nút đăng nhóm cũ trong chat vẫn đăng được")
    return c.finish("X1", f"{taps} chạm tới đăng; lead cho {len(dx)}+{len(df)} broker", sim, start)


# ============================================================================ X2
def X2(sim):
    """Responder X replies in the group, picks listings on the web, requester gets 1/3."""
    start = counters(sim)
    c = Checks()
    with World(sim) as w:
        bot, e = sim.bot, w.e
        mr = post_request(w)
        mid = mr["id"]
        t0 = sim.clock.epoch()
        n0 = len(bot.outbox)
        group_reply(w, w.X, mr)
        row = response_row(w, mid, w.X)
        c.hard(row is not None, "reply trong nhóm không giữ slot cho X")
        c.hard(row is not None and abs(row["created_at"] - t0) < 2 and json.loads(row["listing_ids"]) == [],
               f"hàng slot sai (created_at/listing_ids): {row}")
        dm = since(w, w.X, n0)
        c.hard(len(dm) == 1 and "đã giữ slot" in dm[0]["text"] and "60 phút" in dm[0]["text"]
               and "Chị đã giữ slot" in dm[0]["text"], f"tin riêng cho X sai: {[m['text'] for m in dm]}")
        grp = [m for m in bot.outbox[n0:] if m["chat_id"] == GROUP]
        c.hard(len(grp) == 1 and "tin nhắn riêng" in grp[0]["text"], f"trả lời trong nhóm sai: {[m['text'] for m in grp]}")
        # web: the list is exactly the hard-filter fit, score descending
        st, _, body = e.api("GET", f"/api/propose/{mid}", uid=w.X)
        c.hard(st == 200 and body.get("has_slot") is True, f"GET propose: {st} {str(body)[:200]}")
        listed = [it.get("id") for it in (body.get("listings") or [])] if isinstance(body, dict) else []
        c.hard(set(listed) == set(w.x_fit) and w.x_wrong_district not in listed and w.x_wrong_beds not in listed,
               f"danh sách đề xuất không đúng tin hợp: {listed}")
        scores = [it.get("match_score") for it in (body.get("listings") or [])] if isinstance(body, dict) else []
        c.hard(scores == sorted(scores, reverse=True) and len(scores) == 3, f"điểm không xếp giảm dần: {scores}")
        left = body.get("slot_minutes_left", 0) if isinstance(body, dict) else 0
        c.hard(59 <= left <= 60, f"slot_minutes_left sai: {left}")
        # non-fit listing refused with the Vietnamese sentence, nothing saved
        st2, _, b2 = e.api("POST", f"/api/propose/{mid}", {"listing_ids": [w.x_wrong_district]}, uid=w.X)
        c.hard(st2 == 422 and b2.get("error") == "no_eligible"
               and b2.get("error_vi") == "Không có tin nào đạt tiêu chí cứng của lead.",
               f"tin không hợp phải bị từ chối 422: {st2} {b2}")
        c.hard(json.loads(response_row(w, mid, w.X)["listing_ids"]) == [], "tin không hợp vẫn được lưu")
        # another broker's listing is refused too
        st3, _, b3 = e.api("POST", f"/api/propose/{mid}", {"listing_ids": [w.f_fit]}, uid=w.X)
        c.hard(st3 == 404 and b3 == {"error": "not_found"}, f"căn của broker khác phải bị từ chối 404: {st3} {b3}")
        st4, _, b4 = e.api("POST", f"/api/propose/{mid}", {"listing_ids": [w.x_fit[0], w.x_fit[1]]}, uid=w.X)
        c.hard(st4 == 200 and b4.get("submitted_count") == 2 and set(b4.get("submitted_ids", [])) == set(w.x_fit[:2]),
               f"đề xuất hợp lệ: {st4} {b4}")
        saved = json.loads(response_row(w, mid, w.X)["listing_ids"])
        c.hard(saved == w.x_fit[:2], f"DB lưu sai danh sách: {saved}")
        pend, msgs = e.drain()
        c.hard([p["ntype"] for p in pend].count("propose_submitted") == 1, f"hàng đợi thông báo: {pend}")
        to_a = [m for m in msgs if m["chat_id"] == w.A]
        c.hard(len(to_a) == 1 and "(1/3)" in to_a[0]["text"] and "SIM-KHACH-X" in to_a[0]["text"],
               f"A phải nhận đúng 1 tin '1/3': {[m['text'] for m in to_a]}")
        c.hard(bool(to_a) and any(b.callback_data == f"mresp:view:{mid}" for b in btn_data(to_a[0])),
               "tin 1/3 thiếu nút Xem phản hồi trỏ đúng yêu cầu")
        # re-submitting does not notify the requester a second time
        e.api("POST", f"/api/propose/{mid}", {"listing_ids": [w.x_fit[0]]}, uid=w.X)
        _, msgs2 = e.drain()
        c.hard(not [m for m in msgs2 if m["chat_id"] == w.A], "gửi lại đề xuất làm A nhận thêm thông báo")
    return c.finish("X2", f"giữ slot, đề xuất {len(saved)} tin, A nhận 1/3", sim, start)


# ============================================================================ X3
def X3(sim):
    """Slot expires after 60 minutes without a proposal: holder told once, slot reopens."""
    start = counters(sim)
    c = Checks()
    with World(sim) as w:
        bot, e = sim.bot, w.e
        mr = post_request(w)
        mid = mr["id"]
        st, _, held = web_hold(w, w.X, mid)
        c.hard(st == 200 and held.get("kind") == "held", f"X giữ slot qua web: {st} {held}")
        t0 = sim.clock.epoch()
        row = response_row(w, mid, w.X)
        c.hard(row is not None and abs(row["created_at"] - t0) < 2, f"hàng slot: {row}")
        # +59 minutes: still held, nothing sent
        n0 = len(bot.outbox)
        tick(w, minutes=59)
        c.hard(response_row(w, mid, w.X) is not None, "slot bị nhả sớm ở phút 59")
        c.hard(not since(w, w.X, n0), f"X bị báo hết giờ ở phút 59: {[m['text'] for m in since(w, w.X, n0)]}")
        # +61 minutes, before the job runs: propose is refused as expired (410)
        sim.clock.advance(minutes=2)
        st2, _, b2 = e.api("POST", f"/api/propose/{mid}", {"listing_ids": [w.x_fit[0]]}, uid=w.X)
        c.hard(st2 == 410 and b2.get("error") == "expired" and "Hết giờ" in b2.get("error_vi", ""),
               f"đề xuất ở phút 61 phải 410 hết giờ: {st2} {b2}")
        # the job runs: one holder DM, group announcement, row deleted
        n1 = len(bot.outbox)
        tick(w)
        dm = [m for m in since(w, w.X, n1) if "Hết 60 phút" in m["text"]]
        c.hard(len(dm) == 1 and "chị chưa gửi đề xuất" in dm[0]["text"] and SUMMARY in dm[0]["text"].replace(" · ", " ")
               and not ANH.search(dm[0]["text"]), f"tin hết giờ gửi X sai: {[m['text'] for m in dm]}")
        c.hard(response_row(w, mid, w.X) is None, "hàng slot chưa bị xoá sau khi hết giờ")
        grp = [m for m in bot.outbox[n1:] if m["chat_id"] == GROUP and "Slot vừa mở lại" in m["text"]]
        c.hard(len(grp) == 1, f"nhóm phải nhận đúng 1 tin 'Slot vừa mở lại', nhận {len(grp)}")
        n2 = len(bot.outbox)
        tick(w, minutes=1)
        c.hard(not [m for m in since(w, w.X, n2) if "Hết 60 phút" in m["text"]], "tin hết giờ gửi lại lần 2")
        # the freed slot is usable by another broker at once
        st3, _, b3 = web_hold(w, w.F, mid)
        c.hard(st3 == 200 and b3.get("kind") == "held", f"F không giữ được slot vừa nhả: {st3} {b3}")
        # X taps the old button: plan wants 'đã hết giờ', and no wrong address word
        st4, _, b4 = e.api("POST", f"/api/propose/{mid}", {"listing_ids": [w.x_fit[0]]}, uid=w.X)
        c.hard(st4 >= 403 and st4 <= 410, f"nút cũ của X phải bị từ chối: {st4} {b4}")
        c.missing("hết giờ" in b4.get("error_vi", "").lower(),
                  "nút cũ sau khi slot bị nhả phải nói 'đã hết giờ' (kế hoạch X3); sản phẩm nói "
                  f"{b4.get('error_vi')!r} (db/match.py REFUSAL_TEXT_VI no_slot)")
        c.hard(not ANH.search(b4.get("error_vi", "")),
               f"câu từ chối gửi X (chị) có chữ 'Anh': {b4.get('error_vi')!r} (db/match.py REFUSAL_TEXT_VI)")
    return c.finish("X3", "slot hết giờ ở phút 60, 1 tin cho người giữ, slot mở lại", sim, start)


# ============================================================================ X4
def X4(sim):
    """Owner edits the client's needs 4 times after posting: the open request must follow."""
    start = counters(sim)
    c = Checks()
    edits = [({"budget_max": 14_000_000}, "14tr"), ({"accepted_bedrooms": [2, 3], "bedrooms": 2}, "3PN"),
             ({"pets": "cat"}, None), ({"budget_max": 15_000_000}, "15tr")]
    with World(sim) as w:
        bot, e = sim.bot, w.e
        mr = post_request(w)
        mid = mr["id"]
        web_hold(w, w.X, mid)
        for i, (fields, token) in enumerate(edits, start=1):
            sim.clock.advance(minutes=6)                     # outside the 5-minute batch window (H5)
            n0 = len(bot.outbox)
            st, _, body = e.api("PUT", f"/api/client/{w.cid}", {"fields": fields}, uid=w.A)
            c.hard(st == 200, f"sửa nhu cầu lần {i}: {st} {str(body)[:160]}")
            tick(w)
            saved = db.get_client(w.cid)
            if fields.get("budget_max"):
                c.hard(saved.get("budget_max") == fields["budget_max"],
                       f"hồ sơ khách không lưu lần sửa {i}: budget_max={saved.get('budget_max')!r}")
            if i < 4:
                grp = [m for m in bot.outbox[n0:] if m["kind"] == "gedit" and m["chat_id"] == GROUP]
                c.missing(len(grp) == 1 and "✏️ Đã cập nhật nhu cầu" in grp[0]["text"],
                          f"lần sửa {i}: tin nhóm phải được sửa kèm dòng '✏️ Đã cập nhật nhu cầu' (N1); "
                          "sản phẩm không đồng bộ yêu cầu với hồ sơ khách (db/clients.py không chạm match_requests)")
                held = [m for m in since(w, w.X, n0) if "60 phút" in m["text"] and "đặt lại" in m["text"]]
                c.missing(len(held) == 1, f"lần sửa {i}: người đang giữ slot phải nhận N2/N3 'đặt lại đủ 60 phút'")
                if token:
                    c.missing(token in mr_state(w, mid)["requirements_summary"],
                              f"lần sửa {i}: dòng nhu cầu của yêu cầu phải có {token!r}, hiện "
                              f"{mr_state(w, mid)['requirements_summary']!r}")
            else:
                owner = [m for m in since(w, w.A, n0) if any("Đóng và mở yêu cầu mới" in b.text for b in btn_data(m))]
                c.missing(len(owner) == 1, "lần sửa thứ 4: A phải nhận N8 kèm nút '🔁 Đóng và mở yêu cầu mới'")
                c.hard(mr_state(w, mid)["status"] == "open", "lần sửa thứ 4 tự đóng yêu cầu")
    return c.finish("X4", "4 lần sửa nhu cầu sau khi đăng", sim, start)


# ============================================================================ X5
def X5(sim):
    """Requester views a response, relays messages through the bot, then tries Kết nối."""
    start = counters(sim)
    c = Checks()
    with World(sim) as w:
        bot, e = sim.bot, w.e
        mr = post_request(w)
        mid = mr["id"]
        web_hold(w, w.X, mid)
        e.api("POST", f"/api/propose/{mid}", {"listing_ids": [w.x_fit[0]]}, uid=w.X)
        e.drain()
        n0 = len(bot.outbox)
        bot.tap(w.A, f"mresp:view:{mid}")
        view = since(w, w.A, n0)
        labels = [b.text for m in view for b in btn_data(m)]
        datas = [b.callback_data for m in view for b in btn_data(m)]
        c.hard(f"mresp:msg:{mid}:{w.X}" in datas, f"màn phản hồi thiếu nút nhắn tin tới X: {datas}")
        c.hard(len(view) >= 1 and "2PN · SIM-X0 11tr" in all_text(view), f"màn phản hồi thiếu tin đề xuất: {all_text(view)[:200]!r}")
        c.hard("0900000010" not in all_text(view) and OWNER_PHONE_A not in all_text(view),
               "màn phản hồi lộ SĐT trước khi hai bên đồng ý")
        c.missing(any("Kết nối" in t for t in labels), f"màn phản hồi không có nút Kết nối: {labels}")
        # relay A -> X
        n1 = len(bot.outbox)
        bot.tap(w.A, f"mresp:msg:{mid}:{w.X}")
        bot.text(w.A, "Căn SIM-X0 còn trống không chị?")
        dx = since(w, w.X, n1)
        c.hard(len(dx) == 1 and "Căn SIM-X0 còn trống không chị?" in dx[0]["text"]
               and "(qua TrueNest)" in dx[0]["text"], f"X phải nhận đúng 1 tin chuyển tiếp: {[m['text'] for m in dx]}")
        c.hard(bool(dx) and f"mresp:back:{mid}:{w.A}" in [b.callback_data for b in btn_data(dx[0])], "tin chuyển thiếu nút Trả lời")
        c.hard(bool(dx) and OWNER_PHONE_A not in dx[0]["text"] and f"user{w.A}" not in dx[0]["text"]
               and "SIM-KHACH-X" not in dx[0]["text"], "tin chuyển tiếp lộ SĐT/username/tên khách")
        c.hard(len(json.loads(response_row(w, mid, w.X)["messages"])) == 1, "tin nhắn không được ghi vào luồng")
        # reply X -> A
        n2 = len(bot.outbox)
        bot.tap(w.X, f"mresp:back:{mid}:{w.A}")
        bot.text(w.X, "Còn, mai xem được")
        da = since(w, w.A, n2)
        c.hard(any("Còn, mai xem được" in m["text"] for m in da), "A không nhận trả lời của X")
        # a stranger (N) cannot start a relay on this request
        n3 = len(bot.outbox)
        bot.tap(w.N, f"mresp:msg:{mid}:{w.A}")
        bot.text(w.N, "tin của người lạ")
        c.hard(not since(w, w.A, n3), "người chưa phản hồi nhắn được tới A qua yêu cầu")
        # Kết nối, hand-typed data (no button exists): the handlers split the id 'mr:<hex>' on ':'
        n4 = len(bot.outbox)
        bot.tap(w.A, f"mresp:connect:{mid}:{w.X}")
        resp = response_row(w, mid, w.X)
        c.hard(resp["requester_consent"] == 1,
               f"Kết nối của A không ghi đồng ý: requester_consent={resp['requester_consent']} "
               f"(feat_match.py match_connect_request đòi đúng 4 phần khi tách ':' nhưng mã yêu cầu '{mid}' đã chứa ':')")
        dx2 = [m for m in since(w, w.X, n4) if any("mresp:accept" in (b.callback_data or "") for b in btn_data(m))]
        c.hard(len(dx2) == 1, "X không nhận lời mời kết nối có nút Đồng ý")
        n5 = len(bot.outbox)
        bot.tap(w.X, f"mresp:accept:{mid}")
        resp = response_row(w, mid, w.X)
        c.hard(resp["responder_consent"] == 1,
               f"Đồng ý của X không ghi: responder_consent={resp['responder_consent']} (match_connect_accept đòi đúng 3 phần)")
        cards = [m for m in bot.outbox[n5:] if "Kết nối thành công" in (m.get("text") or "")]
        c.hard(len(cards) == 2, f"sau khi hai bên đồng ý mỗi bên phải nhận 1 thẻ liên hệ, có {len(cards)}")
        if len(cards) == 2:
            a_card = [m for m in cards if m["chat_id"] == w.A][0]["text"]
            c.hard("0900000010" in a_card, f"thẻ của A thiếu SĐT của X: {a_card!r}")
    return c.finish("X5", "xem phản hồi, nhắn qua bot, kết nối hai bên", sim, start)


# ============================================================================ X6
def X6(sim):
    """Owner closes the request: group message, DB, holders and old buttons."""
    start = counters(sim)
    c = Checks()
    with World(sim) as w:
        bot, e = sim.bot, w.e
        mr = post_request(w)
        mid = mr["id"]
        web_hold(w, w.X, mid)                                   # X holds a slot, no proposal
        web_hold(w, w.F, mid)
        e.api("POST", f"/api/propose/{mid}", {"listing_ids": [w.f_fit]}, uid=w.F)   # F proposes
        e.drain()
        # a non-owner tapping close changes nothing
        bot.tap(w.X, f"mreq:close:{mid}")
        c.hard(mr_state(w, mid)["status"] == "open", "người không phải chủ đóng được yêu cầu")
        n0 = len(bot.outbox)
        bot.tap(w.A, f"mreq:close:{mid}")
        row = mr_state(w, mid)
        c.hard(row["status"] == "closed" and row["closed_reason"] == "closed_by_owner",
               f"DB sau khi đóng: {row['status']} / {row['closed_reason']}")
        gedit = [m for m in bot.outbox[n0:] if m["kind"] == "gedit"]
        c.hard(len(gedit) == 1 and gedit[0]["text"].startswith("✅ ĐÃ ĐÓNG") and SUMMARY in gedit[0]["text"].replace(" · ", " ")
               and gedit[0]["message_id"] == mr["group_message_id"], f"tin nhóm sau đóng: {[m['text'] for m in gedit]}")
        # Summary is shown with " · " separators (compared separator-insensitively above). The closed
        # group message should not still invite replies (feat_match.py:581 keeps the original CTA).
        own = since(w, w.A, n0)
        c.hard(any("Em đã đóng yêu cầu" in m["text"] for m in own), "A không nhận xác nhận đóng")
        # holder X and proposer F are told (H12)
        for who, name in ((w.X, "người giữ slot"), (w.F, "người đã đề xuất")):
            told = [m for m in since(w, who, n0, kinds=("send",)) if "đóng" in m["text"].lower()]
            c.missing(len(told) == 1, f"{name} phải nhận đúng 1 tin 'yêu cầu đã đóng' (H11/H12); không có "
                                      "(feat_match.py match_request_close chỉ sửa tin nhóm)")
        # API refuses hold / propose with the shared sentence
        stp, _, bp = e.api("POST", f"/api/propose/{mid}", {"listing_ids": [w.x_fit[0]]}, uid=w.X)
        c.hard(stp == 410 and bp.get("error_vi") == "Yêu cầu này đã đóng rồi ạ.", f"đề xuất sau đóng: {stp} {bp}")
        sth, _, bh = web_hold(w, w.N, mid)
        c.hard(sth == 410, f"giữ slot sau đóng phải 410: {sth} {bh}")
        # group reply after close uses the same sentence
        n1 = len(bot.outbox)
        group_reply(w, w.N, mr)
        rep = [m for m in bot.outbox[n1:] if m["chat_id"] == GROUP]
        c.hard(len(rep) == 1 and rep[0]["text"] == "Yêu cầu này đã đóng rồi ạ.", f"reply nhóm sau đóng: {[m['text'] for m in rep]}")
        # old relay button after close must stop (H12)
        n2 = len(bot.outbox)
        bot.tap(w.A, f"mresp:msg:{mid}:{w.F}")
        bot.text(w.A, "tin gửi sau khi đóng")
        c.missing(not since(w, w.F, n2), "sau khi đóng yêu cầu bot vẫn chuyển tin nhắn tới F (feat_match.py "
                                         "match_relay_prompt/_handle_relay_message không kiểm trạng thái đóng)")
        # a closed request does not come back on tick and the client is not touched
        tick(w, minutes=1)
        c.hard(mr_state(w, mid)["status"] == "closed" and db.get_client(w.cid)["status"] == "new",
               "yêu cầu đã đóng bị mở lại hoặc hồ sơ khách bị đổi")
        c.missing(len(gedit) == 1 and "reply tin này" not in gedit[0]["text"],
                  "tin nhóm sau khi đóng vẫn còn câu mời 'Ai có căn phù hợp thì reply tin này nhé!' "
                  "(feat_match.py:576-581 chỉ thêm '✅ ĐÃ ĐÓNG — ' trước bản gốc; trả lời sẽ ra 'Yêu cầu này đã đóng rồi ạ.')")
    return c.finish("X6", "chủ đóng yêu cầu: DB, tin nhóm, người giữ slot, nút cũ", sim, start)


# ============================================================================ X7
def X7(sim):
    """Debt and ban block holding a slot; bot and web give the same sentence."""
    start = counters(sim)
    c = Checks()
    with World(sim) as w:
        bot, e = sim.bot, w.e
        mr = post_request(w)
        mid = mr["id"]
        # --- debt on X: an unpaid deal
        xc = db.create_client(w.X, name="SIM-KHACH-DEBT", phone="0911000777", requirements_raw="Synthetic",
                              requirements={"bedrooms": 2}, urgency="normal", status="new")
        truenest_debt_deal(w.X, xc, "SIM-KHACH-DEBT", 5_000_000, sim.clock.epoch())
        c.hard(bool(db.has_unpaid_debt(w.X)), "dựng nợ chưa thành: has_unpaid_debt(X) là sai")
        st, _, body = web_hold(w, w.X, mid)
        c.hard(st == 403 and body.get("error") == "debt", f"web: X nợ phí phải 403 debt: {st} {body}")
        n0 = len(bot.outbox)
        group_reply(w, w.X, mr)
        rep = [m for m in bot.outbox[n0:] if m["chat_id"] == GROUP]
        c.hard(len(rep) == 1 and "công nợ" in rep[0]["text"], f"bot: X nợ phí phải bị từ chối bằng câu công nợ: {[m['text'] for m in rep]}")
        c.hard(len(rep) == 1 and rep[0]["text"] == body.get("error_vi"), "câu từ chối của bot khác câu của web")
        c.hard(not ANH.search(body.get("error_vi", "")),
               f"câu nợ phí gửi X (chị) có chữ 'Anh': {body.get('error_vi')!r} (db/match.py REFUSAL_TEXT_VI debt)")
        c.hard(response_row(w, mid, w.X) is None, "X nợ phí vẫn có hàng slot")
        c.hard(not since(w, w.X, n0), "X nợ phí vẫn nhận tin riêng chọn tin")
        # paying the debt frees X at once
        deal = e.rows("SELECT id FROM deals WHERE broker_id=?", (w.X,))[0]["id"]
        db.mark_deal_paid(deal)
        st2, _, b2 = web_hold(w, w.X, mid)
        c.hard(st2 == 200 and b2.get("kind") == "held", f"trả nợ xong X vẫn không giữ được slot: {st2} {b2}")
        # --- ban on F: report-wrong-status cooldown until 3 days ahead
        until = sim.clock.epoch() + 3 * 86400
        with sqlite3.connect(sim.db_path) as conn:
            conn.execute("UPDATE brokers SET refresh_cooldown_until=? WHERE user_id=?", (until, w.F))
        st3, _, b3 = web_hold(w, w.F, mid)
        expect_date = sim.clock.current.__class__.fromtimestamp(until, sim.clock.current.tzinfo).strftime("%d/%m/%Y")
        c.hard(st3 == 403 and b3.get("error") == "banned", f"F bị hạn chế phải 403 banned: {st3} {b3}")
        c.hard(expect_date in b3.get("error_vi", ""), f"câu hạn chế thiếu ngày {expect_date}: {b3.get('error_vi')!r}")
        c.hard(response_row(w, mid, w.F) is None, "F bị hạn chế vẫn có hàng slot")
        sim.clock.advance(days=4)
        st4, _, b4 = web_hold(w, w.F, mid)
        c.hard(st4 == 200 and b4.get("kind") == "held", f"hết hạn chế F vẫn bị chặn: {st4} {b4}")
    return c.finish("X7", "nợ phí và hạn chế chặn giữ slot, bot = web", sim, start)


# ============================================================================ X8
def X8(sim):
    """Trial count: free broker pays 1 use per request answered; Pro/Max unlimited; empty blocks."""
    start = counters(sim)
    c = Checks()
    from db import trial
    with World(sim) as w:
        bot, e = sim.bot, w.e
        mr = post_request(w)
        mid = mr["id"]
        st0, _, x0 = e.api("GET", "/api/xbroker", uid=w.F)
        c.hard(st0 == 200 and x0.get("trial", {}).get("remaining") == 3 and x0["trial"].get("allowed") is True,
               f"F mới phải còn 3 lượt: {st0} {x0.get('trial') if isinstance(x0, dict) else x0}")
        web_hold(w, w.F, mid)
        e.api("POST", f"/api/propose/{mid}", {"listing_ids": [w.f_fit]}, uid=w.F)
        e.drain()
        _, _, x1 = e.api("GET", "/api/xbroker", uid=w.F)
        remaining = x1.get("trial", {}).get("remaining")
        c.missing(remaining == 2, f"sau 1 đề xuất F phải còn 2 lượt, hiện {remaining} "
                                  "(webapp/api.py submit_propose không trừ lượt dùng thử)")
        # re-submitting the same request must not cost a second use
        e.api("POST", f"/api/propose/{mid}", {"listing_ids": [w.f_fit]}, uid=w.F)
        _, _, x2 = e.api("GET", "/api/xbroker", uid=w.F)
        c.hard(x2.get("trial", {}).get("remaining") == remaining, "đề xuất lại cùng yêu cầu làm đổi số lượt")
        # exhausted trial: no lead DM and no slot (H15)
        for _ in range(3):
            trial.increment_trial_usage(w.F, "xbroker_match")
        _, _, x3 = e.api("GET", "/api/xbroker", uid=w.F)
        c.hard(x3.get("trial", {}).get("remaining") == 0 and x3["trial"].get("allowed") is False,
               f"hết lượt: remaining/allowed sai: {x3.get('trial')}")
        cid2 = db.create_client(w.A, name="SIM-KHACH-X3", phone="0911000996", requirements_raw="Synthetic",
                                requirements={"bedrooms": 2, "accepted_bedrooms": ["2"], "district": locations.OLD_DISTRICTS[0],
                                              "max_price": PRICE_MAX, "min_price": PRICE_MIN}, urgency="urgent", status="new")
        sim.clock.advance(days=2)
        n0 = len(bot.outbox)
        mr2 = post_request(w, cid2)
        c.hard(mr2.get("id") != mid, "dựng yêu cầu thứ hai không thành")
        c.hard(not since(w, w.F, n0), "F hết lượt dùng thử vẫn nhận tin lead")
        st5, _, b5 = web_hold(w, w.F, mr2["id"])
        c.missing(st5 == 403, f"F hết lượt dùng thử vẫn giữ được slot ({st5} {b5}): H15 chặn lúc giữ slot")
        # Pro: unlimited, shown as -1 / no count (H14)
        db.update_broker(w.N, tier="pro")
        _, _, xp = e.api("GET", "/api/xbroker", uid=w.N)
        c.missing(xp.get("trial", {}).get("remaining") == -1 and xp["trial"].get("allowed") is True,
                  f"Pro phải không giới hạn (remaining=-1); sản phẩm trả {xp.get('trial')} "
                  "(db/trial.py check_trial chỉ coi Max là không giới hạn)")
    return c.finish("X8", "lượt dùng thử liên môi giới: trừ, hết, Pro", sim, start)


RUNNERS = {f"X{i}": globals()[f"X{i}"] for i in range(1, 9)}


def run_one(sim, code):
    return RUNNERS[code](sim)


def run(sim):
    return {code: fn(sim) for code, fn in RUNNERS.items()}
