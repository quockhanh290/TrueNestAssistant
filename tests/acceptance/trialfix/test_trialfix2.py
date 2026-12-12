"""ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail anything here.

TRIALFIX vòng 2 (4/11): lỗi từ lần thử Telegram thật lần 2 (.coord/tgtrial/run2) + quyết định của chủ dự án.
Kiểm ý, không so nguyên câu. AI tắt (LISTING_AI=0), mô phỏng chạy trong tiến trình con (fixture như test_trialfix.py).
Chạy từ gốc cây:  PYTHONUTF8=1 python -m pytest tests/acceptance/trialfix -q -p no:cacheprovider

Đặc tả ngắn từng mục (nguyên nhân: .coord/trialfix/rootcause.md mục "Vòng 2"):
 1. c2  Thẻ đã có giá trị mà tin bổ sung (vuốt-trả lời HOẶC gõ thường khi thẻ mở) ghi giá trị KHÁC, không nói rõ là sửa:
        không ghi DB, bot hỏi lại kèm hai nút có chữ "Đổi" và "Giữ"; bấm Đổi thì ghi, Giữ thì không. Trường đang thiếu
        trong cùng tin (vd cọc) vẫn được điền ngay. Câu nói rõ sửa ("sửa giá 8tr", "nhầm, 2PN") ghi luôn và phần chữ
        đứng trước thẻ nói đổi trường nào. (Hiện bot chưa có cơ chế nhận "sửa rõ": cần thêm; test chỉ ép hai câu này.)
 2. f1  "không chọn nên em giữ bài chờ ảnh" và "đã bỏ bài cũ nhất" nêu được bài (loại nhà / đường / giá, có cái nào ghi cái đó).
 3. N1  Thẻ A chờ xác nhận, bài B xếp hàng. Bấm "Đúng rồi" ở A mà A còn trường thiếu:
        - A chuyển sang form web (nhiều trường thiếu): A không còn nằm trong chat nên thẻ B hiện NGAY sau tin của A.
        - A hỏi từng trường bằng nút (ít trường thiếu): thẻ B hiện chậm nhất khi A trả lời xong (đối chứng, đang xanh).
 4. N2  Hạn mức tin/giờ: chữ + ảnh của cùng một bài (cách nhau vài giây) tính tối đa 1 lần phạt; tin cảnh báo 1/3 (chưa khoá)
        không được hẹn "gửi lại sau 1 giờ/24 giờ". Quyết định ERR1 23/10 Q7/Q8/Q9: một thao tác = một lần phạt.
        CHƯA CÓ QUYẾT ĐỊNH (không test): bản nháp chưa lưu có tính vào hạn mức 10 tin/giờ không (count_recent_listings đếm cả draft).
 5. N3  Câu "ghép ảnh vào bài nào" chỉ liệt kê bài đang chờ ảnh thật (không gồm duplicate_hold đang chờ trả lời câu hỏi trùng).
 6. N4  Một bài chữ chờ ảnh không nhận hai tin mâu thuẫn ("gửi ảnh trong 5s" rồi "giữ 3 ngày").
 7.     Thẻ tóm tắt sau vuốt-trả lời "khách đang thuê tới 15/12" có dòng "Trống từ ... 15/12".
 8. L1  Bản EN tự dịch lại sau khi sửa tiếng Việt: giá do CODE chèn, dạng "12,000,000 VND/month" như lúc tạo (AI giả cố tình
        viết "d/thang").
 9. N6  mini app: chữ "Ảnh Telegram chưa có URL web" không bị nút × đè (CSS); moneyHint(raw, tenTruong) nói "nghìn" cho phí quản lý
        và "triệu" cho giá thuê (tham số thứ hai MỚI = tên trường; mọi chỗ gọi moneyHint trong forms.js phải truyền nó).
10. REPLYLOG (Khanh duyệt 4/11) Bảng MỚI `card_reply_log` (db/reply_log.py, xuất qua `db`):
        cột broker_id, listing_id (thẻ đang mở), awaiting_field (trường thẻ đang hỏi, có thể NULL), text_masked, intent, fields (JSON
        các trường bot hiểu), button (nút môi giới bấm sau đó, NULL nếu chưa), created_at.
        db.reply_log.mask_phones(text) -> chuỗi >= 9 chữ số liền, hoặc chữ số cách nhau bằng dấu cách/chấm/gạch (tổng >= 9) bị che.
        db.reply_log.record_reply(broker_id, listing_id, text, *, awaiting_field=None, intent=None, fields=None, now=None) -> id
        db.reply_log.attach_button(broker_id, listing_id, button, now=None)  (gắn vào dòng mới nhất của thẻ đó chưa có nút)
        db.reply_log.list_replies(broker_id) -> list[dict] theo cột trên (fields đã là dict)
        db.reply_log.purge_old(days=180, now=None) -> số dòng xóa
        Bot ghi một dòng cho mỗi câu vuốt-trả lời HOẶC gõ thường vào thẻ đang mở; không ghi số điện thoại hay văn bản gốc vào log.
11. Ảnh đơn (không album, không forward): chỉ một căn mở/chờ thì vào căn đó như cũ; từ 2 căn trở lên (thẻ A mở + B xếp hàng, hoặc
        B là bài chữ chờ ảnh) thì bot hỏi "căn/bài nào", mỗi nút nêu căn (đường hoặc giá), phần chữ liệt kê từng căn, KHÔNG nhét lặng lẽ
        vào A; bấm nút nào thì ảnh vào đúng căn đó. (Khanh quyết 4/11)
        FIX5 (Khanh 29/11, thắng luật 20/11 "hỏi ngay"): ảnh không chữ lúc có từ 2 căn được giữ im 5 phút chờ chữ (chỉ tin
        báo đã nhận ảnh), hết 5 phút mới hỏi câu trên (thẻ tóm tắt đang chờ thì kèm nút Căn mới).
12. TRÍCH TIN (Khanh quyết 4/11): (a) câu hỏi về tin/ảnh vừa gửi reply_to đúng tin/ảnh đó; (b) câu nói về một căn (Căn còn thiếu,
        Em cập nhật rồi, hỏi lại c2) reply_to một thẻ tóm tắt của căn đó; (c) nút chọn giữa nhiều căn ghi nhãn căn (không "Bài 1" trơn),
        chữ câu hỏi liệt kê từng căn; (e) tin có reply_to phải kèm allow_sending_without_reply (hoặc ReplyParameters tương đương).
        Test lấy reply_to từ bot giả đã vá trong tiến trình con (mt_harness chưa ghi reply_to; vá ở DRIVER, không sửa tệp chung).
        Trong chat riêng, message.reply_text KHÔNG tự trích (PTB: quote mặc định chỉ ở nhóm) nên phải truyền reply_to_message_id
        hoặc reply_parameters rõ ràng. Nếu chỗ gửi buộc đi qua bot.py/db/send_queue.py: báo, không ép.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

import pytest

ROOT = os.path.abspath(os.environ.get("TF_ROOT") or os.getcwd())
_TMP = tempfile.mkdtemp(prefix="trialfix2_")

DRIVER = r'''
import json, os, sys, sqlite3
ROOT = sys.argv[1]; P = json.loads(sys.argv[2])
sys.path.insert(0, ROOT); os.chdir(ROOT)
os.environ["LISTING_AI"] = "0"
from scripts.e2e import runner
runner.safety_check()
runner.load_corpus = lambda *a, **k: {}
import db; from intake import feat_intake; import bot as botmod; from core import config
from scripts.e2e import fake_telegram as ft
from scripts.e2e.scenarios import q
import mt_harness as mh

def _rt(kw):
    if kw.get("reply_to_message_id"):
        return kw["reply_to_message_id"], bool(kw.get("allow_sending_without_reply"))
    rp = kw.get("reply_parameters")
    if rp is not None and getattr(rp, "message_id", None):
        return rp.message_id, bool(getattr(rp, "allow_sending_without_reply", False))
    return None, False

_orig_reply = mh.FakeMessage.reply_text
async def _reply_text(self, text, reply_markup=None, **kw):
    res = await _orig_reply(self, text, reply_markup, **kw)
    it = self._h.outbox[-1]
    rt, allow = _rt(kw)
    if rt is None and kw.get("quote") is True:
        rt, allow = self.message_id, True
    it["reply_to"], it["allow"] = rt, allow
    return res
mh.FakeMessage.reply_text = _reply_text
_orig_send = mh.FakeBot.send_message
async def _send_message(self, chat_id, text, reply_markup=None, **kw):
    res = await _orig_send(self, chat_id, text, reply_markup, **kw)
    it = self._h.outbox[-1]
    it["reply_to"], it["allow"] = _rt(kw)
    return res
mh.FakeBot.send_message = _send_message

USER_MSGS = []
_orig_message = ft.BotLayer.message
def _message(self, uid, text=None, forward_origin=None, **kw):
    m = _orig_message(self, uid, text=text, forward_origin=forward_origin, **kw)
    USER_MSGS.append({"id": m.message_id, "photo": bool(kw.get("photo")), "text": text})
    return m
ft.BotLayer.message = _message

sim = runner.Simulation()
r = q._rig(sim, 881700); r.broker("free")
NOPRICE = "Cho thuê studio gần biển Mỹ Khê, đường Hồ Nghinh, có bếp, máy giặt, ban công. Trống ngay."
STUDIO = NOPRICE + " Giá 5,9tr"
FULLNP = "Cho thuê 2PN 2WC đường Võ Văn Kiệt, Sơn Trà, full nội thất, trống ngay, cọc 1 tháng, thuê tối thiểu 6 tháng, cho nuôi thú cưng"
POSTS = [
 "Cho thuê studio đường Hồ Nghinh, Sơn Trà, giá 5,9tr, full nội thất, trống ngay",
 "Cho thuê 2PN đường Võ Văn Kiệt, Sơn Trà, giá 12tr, trống ngay, cọc 1 tháng",
 "Cho thuê 1PN đường Ngô Quyền, Sơn Trà, giá 8,5tr, trống ngay, cọc 1 tháng",
 "Cho thuê nhà nguyên căn đường Lê Duẩn, Hải Châu, giá 20tr, trống ngay",
 "Cho thuê căn hộ 3PN đường Nguyễn Văn Thoại, Sơn Trà, giá 15tr, trống ngay",
 "Cho thuê phòng trọ đường Trần Phú, Hải Châu, giá 3tr, trống ngay",
]
out = {}

def card_ids(lid):
    from contextlib import closing
    from db.core import connect
    with closing(connect()) as c:
        return [x[0] for x in c.execute("select message_id from summary_card_listing_links where broker_id=? and listing_id=?", (r.uid, lid)).fetchall()]

def last_card_mid():
    from contextlib import closing
    from db.core import connect
    with closing(connect()) as c:
        row = c.execute("select message_id from summary_card_listing_links where broker_id=? order by linked_at desc limit 1", (r.uid,)).fetchone()
    return row[0] if row else None

def swipe(text):
    msg = r.bot.message(r.uid, text=text)
    ref = ft.FakeMessage(r.bot, ft.FakeChat(r.uid), ft.FakeUser(0), text="card")
    ref.message_id = last_card_mid()
    msg.reply_to_message = ref
    return r.bot.run(botmod.on_text(ft.MessageUpdate(msg), r.bot.ctx(r.uid)))

def parsed(lid):
    l = db.get_listing(lid) or {}
    return {k: v for k, v in (l.get("parsed") or {}).items() if k != "description"}

def msgs(mark):
    res = []
    for it in r.bot.outbox[mark:]:
        btns = [b.text for row in (getattr(it.get("markup"), "inline_keyboard", None) or []) for b in row]
        res.append({"text": it.get("text") or "", "buttons": btns, "reply_to": it.get("reply_to"),
                    "allow": it.get("allow"), "kind": it.get("kind")})
    return res

def tap_containing(sub):
    for it in reversed(r.bot.outbox):
        for row in (getattr(it.get("markup"), "inline_keyboard", None) or []):
            for b in row:
                if sub in b.text:
                    r.bot.tap(r.uid, b.callback_data); return True
    return False

def keep(text):
    r.bot.text(r.uid, text); r.bot.flush_buffers(r.uid)

def listings():
    res = []
    for l in r.ls(statuses=None):
        p = l.get("parsed") or {}
        res.append({"id": l["id"], "street": p.get("street"), "photos": r.photos(l)})
    return res

def drafts():
    return [{"source": d["source"], "raw": (d.get("raw_text") or "")[:40], "photos": d.get("photo_file_ids")} for d in db.list_paste_drafts(r.uid)]

with r.bot.session():
    r.watch_loop()
    kind = P["kind"]
    if kind == "c2":
        base = {"studio": STUDIO, "p75": STUDIO.replace("5,9tr", "7,5tr")}[P["base"]]
        r.hand(base, ("s0",), save=False)
        lid = r.ls(statuses=None)[0]["id"]
        out["cards_before"] = card_ids(lid)
        b = parsed(lid); mark = len(r.bot.outbox)
        if P["mode"] == "swipe": swipe(P["text"])
        else: r.bot.text(r.uid, P["text"])
        out["after_send"] = parsed(lid); out["before"] = b; out["msgs_send"] = msgs(mark)
        if P.get("tap"):
            mark = len(r.bot.outbox)
            out["tapped"] = tap_containing(P["tap"])
            out["after_tap"] = parsed(lid); out["msgs_tap"] = msgs(mark)
    elif kind == "n1h":
        from db import listing_defaults as _ld
        _ld.mark_onboarding(r.uid, "asked")   # DEFAULTS1: this scenario is not about the first-save defaults question
        r.hand(NOPRICE, ("a1",), save=False)
        lid = r.ls(statuses=None)[0]["id"]
        r.hand(POSTS[1], ("b1",), save=False)
        mark = len(r.bot.outbox)
        out["saved"] = r.save()
        # CHATFIX Q-A2: the missing price is asked alone first; answer it so the rest moves to the web form.
        r.bot.text(r.uid, "7tr")
        out["msgs"] = msgs(mark); out["cards_a"] = card_ids(lid)
    elif kind == "n1b":
        r.hand(FULLNP, ("a1",), save=False)
        r.hand(POSTS[0], ("b1",), save=False)
        mark = len(r.bot.outbox)
        out["saved"] = r.save()
        out["msgs_save"] = msgs(mark)
        mark = len(r.bot.outbox)
        r.bot.text(r.uid, "7tr")
        out["msgs_price"] = msgs(mark)
        mark = len(r.bot.outbox)
        out["tapped"] = r.tap_like("Căn hộ")
        out["msgs_end"] = msgs(mark)
    elif kind == "photo_route":
        mode = P["mode"]
        if mode == "pending_dup":
            r.hand(POSTS[0], ("a1",), save=True)
            r.bot.text(r.uid, POSTS[0])
            keep(POSTS[1]); keep(POSTS[2])
        else:
            r.hand(POSTS[0], ("a1",), save=False)
            if mode == "queued": r.hand(POSTS[1], ("b1",), save=False)
            elif mode == "kept": keep(POSTS[1])
        out["drafts_before"] = drafts()
        if mode in ("pending_dup", "queued", "kept"):
            # LATEPHOTO-2 5/11 + 86d39475 (Khanh 01/12): a photo within 10 minutes of the latest post goes into that post
            # without a question; the which-post question exists only past the 10-minute auto-attach window.
            from db.paste_drafts import LATE_PHOTO_AUTO_WINDOW
            r.bot.clock.advance(seconds=LATE_PHOTO_AUTO_WINDOW + 1)   # clock only: the duplicate-hold timer must not fire
        mark = len(r.bot.outbox)
        r.bot.photo(r.uid, "zz"); r.bot.flush_buffers(r.uid); r.bot.advance(6)
        if P.get("expire"):
            # FIX5/FIX5b (Khanh 29/11): a photo without text while the card waits (or with a kept post) is held
            # quietly for 5 minutes; the old question comes only when that window ends. Snapshot the quiet part,
            # then let the hold's own timer fire on the simulated clock.
            out["msgs_quiet"] = msgs(mark); out["listings_quiet"] = listings()
            held = feat_intake._quiet_photos.get(r.uid)
            out["held"] = list(held["photos"]) if held else None
            r.bot.advance(feat_intake.QUIET_PHOTO_WINDOW + 1); r.bot.drain()
            out["held_after"] = r.uid in feat_intake._quiet_photos
        out["msgs"] = msgs(mark); out["photo_ids"] = [m["id"] for m in USER_MSGS if m["photo"]]
        out["listings_before_tap"] = listings()
        if P.get("tap"):
            out["tapped"] = tap_containing(P["tap"]); r.bot.advance(6)
            out["listings"] = listings(); out["drafts"] = drafts()
    elif kind == "f1_dropped":
        # paste_drafts are ordered by created_at then a random id: posts kept in the same clock tick would make 'oldest'
        # arbitrary (real posts are seconds apart), so each post gets its own second.
        for p in POSTS[:5]:
            keep(p); r.bot.advance(1)
        mark = len(r.bot.outbox); keep(POSTS[5]); out["msgs"] = msgs(mark)
    elif kind == "f1_timeout":
        r.hand(POSTS[0], ("a1",), save=True)
        r.bot.text(r.uid, POSTS[0])
        # DUPUPDATE (5/11): no auto-create; one reminder after 10 min.
        n_before = len(r.ls(statuses=None))
        mark = len(r.bot.outbox); r.bot.advance(605); out["msgs"] = msgs(mark)
        out["new_rows"] = len(r.ls(statuses=None)) - n_before
    elif kind in ("n4", "kept_reply"):
        mark = len(r.bot.outbox); keep(POSTS[1]); out["msgs"] = msgs(mark)
        out["user_ids"] = [m["id"] for m in USER_MSGS if not m["photo"]]
    elif kind == "n2":
        config.RATE_LIMITS_PER_HOUR["free"] = 1
        r.hand(POSTS[0], ("a1",), save=True)
        out["strikes_before"] = r.strikes()
        mark = len(r.bot.outbox)
        r.bot.text(r.uid, POSTS[1]); r.bot.advance(2); r.bot.photo(r.uid, "b1"); r.bot.flush_buffers(r.uid); r.bot.advance(6)
        out["msgs"] = msgs(mark); out["strikes"] = r.strikes()
    elif kind == "d7":
        r.hand("Cho thuê studio đường Hồ Nghinh, Sơn Trà, giá 5,9tr, full nội thất", ("s0",), save=False)
        lid = r.ls(statuses=None)[0]["id"]
        mark = len(r.bot.outbox)
        swipe("khách đang thuê tới 15/12")
        out["msgs"] = msgs(mark); out["parsed"] = parsed(lid)
    elif kind == "replylog":
        r.hand(NOPRICE, ("s0",), save=False)
        lid = r.ls(statuses=None)[0]["id"]
        swipe("Giá 5,9tr, gọi 0905 123 456")
        r.bot.text(r.uid, "có máy lạnh, zalo 0905123456")
        out["tapped"] = r.save()
        from contextlib import closing
        from db.core import connect
        with closing(connect()) as c:
            c.row_factory = sqlite3.Row
            try:
                out["rows"] = [dict(x) for x in c.execute("select * from card_reply_log order by created_at, rowid").fetchall()]
            except Exception as exc:
                out["rows_error"] = repr(exc)
        out["lid"] = lid
    elif kind == "replylog_unit":
        try:
            from db import reply_log as rl
        except Exception as exc:
            out["import_error"] = repr(exc)
        else:
            now = 1_800_000_000.0
            out["mask"] = {t: rl.mask_phones(t) for t in P["texts"]}
            rl.record_reply(r.uid, "tg:x", "giá 6tr", intent="supplement", fields={"price_vnd": 6e6}, now=now - 181 * 86400)
            rl.record_reply(r.uid, "tg:x", "cọc 1 tháng, gọi 0905123456", awaiting_field="deposit_months",
                            intent="supplement", fields={"deposit_months": 1}, now=now - 5 * 86400)
            rl.attach_button(r.uid, "tg:x", "Đúng rồi, lưu tin", now=now - 5 * 86400 + 60)
            out["before"] = rl.list_replies(r.uid)
            out["deleted"] = rl.purge_old(180, now=now)
            out["after"] = rl.list_replies(r.uid)
    out["bg_errors"] = r.bg_errors
print("RESULT=" + json.dumps(out, ensure_ascii=False, default=str))
'''

_cache = {}


def run_sim(**params):
    key = json.dumps(params, sort_keys=True)
    if key not in _cache:
        path = os.path.join(_TMP, "driver2.py")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(DRIVER)
        env = {k: v for k, v in os.environ.items() if k != "BOT_DB_PATH"}
        env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8", LISTING_AI="0")
        p = subprocess.run([sys.executable, path, ROOT, key], cwd=ROOT, env=env,
                           capture_output=True, text=True, encoding="utf-8")
        line = next((x for x in p.stdout.splitlines() if x.startswith("RESULT=")), None)
        assert line, "driver không chạy được: " + (p.stderr or p.stdout)[-1500:]
        _cache[key] = json.loads(line[len("RESULT="):])
    return _cache[key]


def texts(msgs):
    return [m["text"] for m in msgs]


def claims_update(msgs):
    return any("cập nhật rồi" in m["text"].lower() for m in msgs)


def has_choice(msgs):
    """Một tin có cả nút chữ "Đổi" và nút chữ "Giữ"."""
    return any(any("Đổi" in b for b in m["buttons"]) and any("Giữ" in b for b in m["buttons"]) for m in msgs)


def prefix_before_card(msg_text):
    return msg_text.split("Em tóm tắt lại", 1)[0]


# ------------------------------------------------------------------ 1. c2
C2_CASES = [
    ("studio", "swipe", "2 phòng ngủ", "bedrooms", 0, 2),
    ("studio", "plain", "2 phòng ngủ", "bedrooms", 0, 2),
    ("p75", "swipe", "12tr cọc 1 tháng", "price_vnd", 7500000, 12000000),
    ("p75", "plain", "12tr cọc 1 tháng", "price_vnd", 7500000, 12000000),
]
C2_IDS = [f"{c[0]}-{c[1]}" for c in C2_CASES]


@pytest.mark.parametrize("base,mode,text,field,old,new", C2_CASES, ids=C2_IDS)
def test_c2_conflicting_value_is_not_written_and_bot_asks_change_or_keep(base, mode, text, field, old, new):
    res = run_sim(kind="c2", base=base, mode=mode, text=text)
    assert float(res["before"][field]) == old, ("điều kiện thử sai", res["before"])
    assert float(res["after_send"][field]) == old, ("đã ghi đè lặng lẽ", res["after_send"])
    assert has_choice(res["msgs_send"]), ("không hỏi lại với nút Đổi / Giữ", res["msgs_send"])
    assert not claims_update([m for m in res["msgs_send"] if any("Đổi" in b for b in m["buttons"])]), res["msgs_send"]
    assert res["bg_errors"] == []


@pytest.mark.parametrize("base,mode,text,field,old,new", C2_CASES, ids=C2_IDS)
def test_c2_tap_change_writes_the_new_value(base, mode, text, field, old, new):
    res = run_sim(kind="c2", base=base, mode=mode, text=text, tap="Đổi")
    assert res.get("tapped"), ("không có nút Đổi để bấm", res["msgs_send"])
    assert float(res["after_tap"][field]) == new, res["after_tap"]


@pytest.mark.parametrize("base,mode,text,field,old,new", C2_CASES, ids=C2_IDS)
def test_c2_tap_keep_leaves_the_card_unchanged(base, mode, text, field, old, new):
    res = run_sim(kind="c2", base=base, mode=mode, text=text, tap="Giữ")
    assert res.get("tapped"), ("không có nút Giữ để bấm", res["msgs_send"])
    assert float(res["after_tap"][field]) == old, res["after_tap"]
    assert float(res["after_send"][field]) == old


@pytest.mark.parametrize("mode", ["swipe", "plain"])
def test_c2_missing_deposit_is_still_filled_while_only_the_price_is_asked(mode):
    """"12tr cọc 1 tháng" vào thẻ giá 7,5tr chưa có cọc: cọc điền ngay, chỉ giá phải hỏi."""
    res = run_sim(kind="c2", base="p75", mode=mode, text="12tr cọc 1 tháng")
    assert float(res["after_send"]["price_vnd"]) == 7500000, res["after_send"]
    assert float(res["after_send"].get("deposit_months") or 0) == 1, res["after_send"]


@pytest.mark.parametrize("base,mode,text,field,old,new", [
    ("p75", "swipe", "sửa giá 8tr", "price_vnd", 7500000, 8000000),
    ("p75", "plain", "sửa giá 8tr", "price_vnd", 7500000, 8000000),
    ("studio", "plain", "nhầm, 2PN", "bedrooms", 0, 2),
    ("studio", "swipe", "nhầm, 2PN", "bedrooms", 0, 2),
], ids=["fixprice-swipe", "fixprice-plain", "fixbed-plain", "fixbed-swipe"])
def test_c2_explicit_correction_asks_before_writing(base, mode, text, field, old, new):
    # đổi theo quyết định Khanh 4/11: sửa/nhầm vẫn hỏi Đổi/Giữ
    res = run_sim(kind="c2", base=base, mode=mode, text=text, tap="Đổi")
    assert float(res["after_send"][field]) == old, res["after_send"]
    assert has_choice(res["msgs_send"]), ("không hỏi lại với nút Đổi / Giữ", res["msgs_send"])
    assert res.get("tapped"), ("không có nút Đổi để bấm", res["msgs_send"])
    assert float(res["after_tap"][field]) == new, res["after_tap"]


# ------------------------------------------------------------------ 2. f1
POST1_TOKENS = r"Hồ Nghinh|5[.,]9|studio"


def test_f1_timeout_notice_names_the_post():
    # Owner popup 06/11: the 10-minute duplicate reminder (DUPUPDATE replaced
    # the 60 s auto-create) names the waiting post; nothing is created.
    res = run_sim(kind="f1_timeout")
    note = [t for t in texts(res["msgs"]) if "tin trùng" in t]
    assert note, res["msgs"]
    assert res["new_rows"] == 0, res
    assert re.search(POST1_TOKENS, note[0], re.I), ("không nêu bài", note[0])


def test_f1_dropped_oldest_notice_names_the_dropped_post():
    res = run_sim(kind="f1_dropped")
    note = [t for t in texts(res["msgs"]) if "bỏ bài cũ nhất" in t]
    assert note, res["msgs"]
    assert re.search(POST1_TOKENS, note[0], re.I), ("không nêu bài bị bỏ (bài đầu: studio Hồ Nghinh 5,9tr)", note[0])


# ------------------------------------------------------------------ 3. N1
def b_card_shown(msgs, token):
    return any(token in m["text"] and any("Đúng rồi" in b for b in m["buttons"]) for m in msgs)


def test_n1_queued_card_shows_when_first_card_moves_to_web_form():
    res = run_sim(kind="n1h")
    assert res["saved"], res
    assert any("còn thiếu" in t for t in texts(res["msgs"])), ("điều kiện thử sai: A không báo thiếu", res["msgs"])
    assert b_card_shown(res["msgs"], "Võ Văn Kiệt"), ("thẻ B kẹt, không hiện", texts(res["msgs"]))


def test_n1_control_queued_card_shows_after_first_card_questions_finish():
    res = run_sim(kind="n1b")
    assert res["saved"] and res["tapped"], res
    shown = (b_card_shown(res["msgs_save"], "Hồ Nghinh") or b_card_shown(res["msgs_price"], "Hồ Nghinh")
             or b_card_shown(res["msgs_end"], "Hồ Nghinh"))
    assert shown, "thẻ B phải hiện chậm nhất khi A trả lời xong"


# ------------------------------------------------------------------ 4. N2
def test_n2_text_plus_photo_of_one_post_costs_at_most_one_strike():
    res = run_sim(kind="n2")
    assert res["strikes_before"] == 0
    assert res["strikes"] <= 1, ("một bài chữ + ảnh bị phạt hơn 1 lần", res["strikes"], texts(res["msgs"]))


def test_n2_first_warning_does_not_promise_a_lock_it_has_not_applied():
    res = run_sim(kind="n2")
    first = [t for t in texts(res["msgs"]) if "cảnh báo 1/3" in t]
    assert first, texts(res["msgs"])
    assert not re.search(r"sau\s+(1|24)\s*giờ", first[0]), first[0]


# ------------------------------------------------------------------ 5. N3 + 11 + 12(c)
PHOTO_RECEIPT = "Đã nhận ảnh"   # PHOTOACK (5/11): receipt within 2 s, never a question


def quiet_photo_route(mode, tap=None):
    """FIX5/FIX5b (Khanh 29/11): two homes (card + queued post, or card + kept post) and a photo without text: the
    photo is held quietly 5 minutes, the question comes only when the window ends (driver lets the hold timer fire).
    Before that: photo held, nothing sent but the photo receipt, the photo is in no home.
    STALETESTS2 12/12: since 86d39475 (Khanh 01/12) a photo sent within 10 minutes of the latest post goes into that
    post at once, so these routes (photo11 x5, quote12a) only reach the question when the photo comes past
    LATE_PHOTO_AUTO_WINDOW; run_sim moves the simulated clock past it before the photo for queued/kept/pending_dup."""
    params = {"kind": "photo_route", "mode": mode, "expire": True}
    if tap:
        params["tap"] = tap
    res = run_sim(**params)
    assert res["held"] == ["zz"], ("ảnh không được giữ im 5 phút", res["held"], texts(res["msgs_quiet"]))
    quiet = res["msgs_quiet"]
    assert all(PHOTO_RECEIPT in m["text"] and not m["buttons"] for m in quiet) and len(quiet) <= 1, (
        "trước khi hết 5 phút bot không được gửi gì ngoài tin báo đã nhận ảnh", quiet)
    assert not any("zz" in l["photos"] for l in res["listings_quiet"]), ("ảnh vào căn khi đang giữ", res["listings_quiet"])
    assert not res["held_after"], "hết 5 phút mà ảnh vẫn bị giữ"
    return res


def ask_msgs(msgs):
    return [m for m in msgs if len(m["buttons"]) >= 2 and re.search(r"(căn|bài) nào", m["text"])]


def test_n3_photo_question_lists_only_real_waiting_posts_and_names_each():
    res = quiet_photo_route("pending_dup")
    assert [d["source"] for d in res["drafts_before"]].count("duplicate_hold") == 1, ("điều kiện thử sai", res["drafts_before"])
    ask = ask_msgs(res["msgs"])
    assert ask, ("không hỏi bài nào", res["msgs"])
    labels = " | ".join(ask[0]["buttons"])
    assert re.search(r"Võ Văn Kiệt|12", labels) and re.search(r"Ngô Quyền|8[.,]5", labels), labels
    assert not re.search(r"Hồ Nghinh|5[.,]9", labels), ("bài duplicate_hold lọt vào nút", labels)
    assert not re.search(r"Hồ Nghinh|5[.,]9", ask[0]["text"]), ("bài duplicate_hold lọt vào chữ", ask[0]["text"])
    assert len([b for b in ask[0]["buttons"] if not re.search(r"mới|Hủy|hủy", b)]) == 2, labels


def test_photo11_single_open_listing_still_takes_the_photo_without_asking():
    res = run_sim(kind="photo_route", mode="single")
    assert not ask_msgs(res["msgs"]), res["msgs"]
    assert any("zz" in l["photos"] for l in res["listings_before_tap"]), res["listings_before_tap"]


@pytest.mark.parametrize("mode", ["queued", "kept"])
def test_photo11_two_homes_ask_which_one_with_named_buttons(mode):
    res = quiet_photo_route(mode)
    if mode == "kept":
        assert len(res["drafts_before"]) == 1, ("điều kiện thử sai: B phải là bài chữ chờ ảnh", res["drafts_before"])
    ask = ask_msgs(res["msgs"])
    assert ask, ("ảnh bị nhét lặng lẽ, không hỏi", texts(res["msgs"]))
    assert not any("zz" in l["photos"] for l in res["listings_before_tap"]), "ảnh đã vào một căn trước khi môi giới chọn"
    labels = list(ask[0]["buttons"])
    assert any(re.search(r"Hồ Nghinh|5[.,]9", b) for b in labels), labels
    assert any(re.search(r"Võ Văn Kiệt|12", b) for b in labels), labels
    body = ask[0]["text"]
    assert re.search(r"Hồ Nghinh|5[.,]9", body) and re.search(r"Võ Văn Kiệt|12", body), ("chữ câu hỏi phải liệt kê từng căn", body)


def test_photo11_tap_first_home_puts_photo_there():
    res = quiet_photo_route("queued", tap="Hồ Nghinh")
    assert res.get("tapped"), texts(res["msgs"])
    by = {l["street"]: l["photos"] for l in res["listings"]}
    assert "zz" in by.get("Hồ Nghinh", []) and "zz" not in by.get("Võ Văn Kiệt", []), by


def test_photo11_tap_second_home_puts_photo_there():
    res = quiet_photo_route("queued", tap="Võ Văn Kiệt")
    assert res.get("tapped"), texts(res["msgs"])
    by = {l["street"]: l["photos"] for l in res["listings"]}
    assert "zz" in by.get("Võ Văn Kiệt", []) and "zz" not in by.get("Hồ Nghinh", []), by


def test_photo11_tap_waiting_text_post_gives_it_the_photo():
    res = quiet_photo_route("kept", tap="Võ Văn Kiệt")
    assert res.get("tapped"), texts(res["msgs"])
    by = {l["street"]: l["photos"] for l in res["listings"]}
    assert "zz" in by.get("Võ Văn Kiệt", []) and "zz" not in by.get("Hồ Nghinh", []), (by, res["drafts"])


# ------------------------------------------------------------------ 6. N4
def test_n4_text_only_post_gets_one_consistent_message():
    res = run_sim(kind="n4")
    all_text = texts(res["msgs"])
    wait5 = [t for t in all_text if re.search(r"\b5\s*(s|giây)\b", t)]
    keep3 = [t for t in all_text if "5 ngày" in t]
    assert keep3, ("điều kiện thử sai: không có tin giữ bài", all_text)
    assert not (wait5 and keep3), ("hai tin mâu thuẫn cho một bài", all_text)


# ------------------------------------------------------------------ 7. dòng ngày trống
def test_summary_card_shows_free_from_date_after_swipe_reply():
    res = run_sim(kind="d7")
    assert res["parsed"].get("available_from") == "2026-12-15", res["parsed"]
    card = [t for t in texts(res["msgs"]) if "tóm tắt" in t]
    assert card, res["msgs"]
    assert re.search(r"Trống từ[^\n]*15/12", card[-1]), card[-1]


# ------------------------------------------------------------------ 8. L1
L1_CODE = r'''
import json, os, sys
ROOT = sys.argv[1]; sys.path.insert(0, ROOT); os.chdir(ROOT)
os.environ["LISTING_AI"] = "0"
from scripts.e2e import runner
runner.safety_check(); runner.load_corpus = lambda *a, **k: {}
import db; from ai import translate
from db.post_build import build_post_for_listing
from db.listing_rules import post_meta
from scripts.e2e.scenarios import q
sim = runner.Simulation(); r = q._rig(sim, 881700); r.broker("free")
with r.bot.session():
    r.hand("Cho thuê 2PN đường Võ Văn Kiệt, Sơn Trà, giá 12tr, trống ngay, cọc 1 tháng", ("a1",), save=True)
    l = r.ls(statuses=None)[0]; lid = l["id"]; st = db.get_post_settings(r.uid)
    vi = build_post_for_listing(db.get_listing(lid), "vi", st, use_translation=False)
    en = build_post_for_listing(db.get_listing(lid), "en", st, use_translation=False)
    db.save_post(lid, vi, "vi", meta=post_meta(l["parsed"], st, vi))
    db.save_post(lid, en, "en", meta=post_meta(l["parsed"], st, en))
    def fake_ai(text, lang, source_lang="vi", force=False):
        out = text
        for a, b in [("12.000.000đ/tháng", "12.000.000d/thang"), ("cọc 1 tháng", "deposit 1 month"), ("Cho thuê 2PN", "2BR for rent"),
                     ("Võ Văn Kiệt", "Vo Van Kiet"), ("Sơn Trà", "Son Tra"), ("Điều kiện: vào ở từ", "Terms: available from"),
                     ("Ghi chú thêm: gần biển", "Note: near the sea")]:
            out = out.replace(a, b)
        return out
    translate.translate = fake_ai
    vi2 = vi + "\nGhi chú thêm: gần biển"
    db.save_post(lid, vi2, "vi", meta=post_meta(l["parsed"], st, vi2))
    res = translate.retranslate_posts(lid, ["en"])
    print("RESULT=" + json.dumps({"res": res, "en0": en, "en": db.get_saved_post(lid, "en")}, ensure_ascii=False))
'''


def _run_code(code, name, *args):
    path = os.path.join(_TMP, name)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(code)
    env = {k: v for k, v in os.environ.items() if k != "BOT_DB_PATH"}
    env.update(PYTHONUTF8="1", PYTHONIOENCODING="utf-8", LISTING_AI="0")
    return subprocess.run([sys.executable, path, ROOT, *args], cwd=ROOT, env=env,
                          capture_output=True, text=True, encoding="utf-8")


def test_l1_retranslated_english_post_keeps_price_form_written_by_code():
    p = _run_code(L1_CODE, "l1.py")
    line = next((x for x in p.stdout.splitlines() if x.startswith("RESULT=")), None)
    assert line, (p.stderr or p.stdout)[-1500:]
    out = json.loads(line[7:])
    assert out["res"]["translated"] == ["en"], out["res"]
    assert "near the sea" in out["en"], ("bản EN không được dịch lại", out["en"])
    assert "12,000,000 VND/month" in out["en0"] and "12,000,000 VND/month" in out["en"], out["en"]
    assert not re.search(r"d/thang|đ/tháng", out["en"]), out["en"]


# ------------------------------------------------------------------ 9. N6 mini app
def _read(*parts):
    with open(os.path.join(ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


def test_n6_photo_placeholder_text_is_not_covered_by_the_remove_button():
    css = _read("webapp", "static", "v2", "app2.css")
    rules = re.findall(r"([^{}]*tn-photo-picker__placeholder[^{}]*)\{([^}]*)\}", css)
    assert rules, "chưa có CSS cho .tn-photo-picker__placeholder: chữ nằm dưới nút ×"
    body = ";".join(b for _, b in rules)

    def px(v):
        m = re.match(r"\s*(-?[\d.]+)(px|rem|em)?", v)
        if not m:
            return 0
        n = float(m.group(1))
        return n * 16 if m.group(2) in ("rem", "em") else n
    pr = pt = 0
    m = re.search(r"padding-right\s*:\s*([^;]+)", body)
    if m:
        pr = px(m.group(1))
    m = re.search(r"(?<![-\w])padding\s*:\s*([^;]+)", body)
    if m and not pr:
        parts = m.group(1).split()
        pr = px(parts[1] if len(parts) >= 2 else parts[0])
    m = re.search(r"padding-top\s*:\s*([^;]+)", body)
    if m:
        pt = px(m.group(1))
    assert pr >= 40 or pt >= 40, ("chữ vẫn chạy dưới nút × 32px đặt ở right:4px", body)


NODE_HINT = r'''
const fs=require('fs'),vm=require('vm');
const root={}; root.window=root;
root.TrueNestUI={ICON:{},esc:x=>String(x),address:()=>'bạn'};
root.TrueNestAPI={};root.TrueNestApp={};root.TrueNestPlatform={};
root.document={addEventListener(){},querySelector(){return null}};
vm.createContext(root);
vm.runInContext(fs.readFileSync(process.argv[1],'utf8'),root);
console.log("OUT="+JSON.stringify(root.TrueNestForms.moneyHint(process.argv[2],process.argv[3])));
'''


def _node_money_hint(raw, field):
    p = subprocess.run(["node", "-e", NODE_HINT, os.path.join(ROOT, "webapp", "static", "v2", "forms.js"), raw, field],
                       capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
    line = next((x for x in p.stdout.splitlines() if x.startswith("OUT=")), None)
    assert line, (p.stderr or p.stdout)[-800:]
    return json.loads(line[4:])


def test_n6_management_fee_hint_speaks_thousands():
    hint = _node_money_hint("500", "management_fee")
    assert "nghìn" in hint and "triệu" not in hint, hint


def test_n6_rent_hint_still_speaks_millions():
    hint = _node_money_hint("8", "price_vnd")
    assert "triệu" in hint, hint


def test_n6_every_moneyhint_call_passes_the_field_name():
    src = _read("webapp", "static", "v2", "forms.js")
    calls = [m.group(1) for m in re.finditer(r"(?<![\w.:])moneyHint\(([^()]*(?:\([^()]*\))?[^()]*)\)", src)]
    calls = [c for c in calls if c.strip() != "raw"]  # bỏ dòng định nghĩa function moneyHint(raw)
    assert calls, "không tìm thấy chỗ gọi moneyHint"
    assert all("," in c for c in calls), calls


# ------------------------------------------------------------------ 10. REPLYLOG
PHONE_CASES = ["0905123456", "0905 123 456", "0905.123.456", "+84 905 123 456", "gọi 0905-123-456 nhé"]
KEEP_CASES = ["giá 12tr cọc 1 tháng", "2 phòng ngủ 68m2", "thuê tới 15/12/2026", "giá 12.500.000đ"]


def test_replylog_mask_phones_hides_every_phone_shape_and_keeps_prices():
    res = run_sim(kind="replylog_unit", texts=PHONE_CASES + KEEP_CASES)
    assert "import_error" not in res, res.get("import_error")
    for t in PHONE_CASES:
        assert "905" not in res["mask"][t], (t, res["mask"][t])
    for t in KEEP_CASES:
        assert res["mask"][t] == t, (t, res["mask"][t])


def test_replylog_record_attach_and_purge_after_180_days():
    res = run_sim(kind="replylog_unit", texts=[])
    assert "import_error" not in res, res.get("import_error")
    assert len(res["before"]) == 2, res["before"]
    assert res["deleted"] == 1, res
    assert len(res["after"]) == 1, res["after"]
    row = res["after"][0]
    assert row["listing_id"] == "tg:x" and row["awaiting_field"] == "deposit_months", row
    assert row["button"] == "Đúng rồi, lưu tin", row
    assert row["intent"] and row["fields"] == {"deposit_months": 1}, row
    assert "0905123456" not in json.dumps(row, ensure_ascii=False), row


def test_replylog_bot_writes_one_masked_row_per_reply_and_the_button():
    res = run_sim(kind="replylog")
    assert "rows" in res, ("chưa có bảng card_reply_log", res.get("rows_error"))
    rows = res["rows"]
    assert len(rows) == 2, rows
    assert all(r["listing_id"] == res["lid"] for r in rows), rows
    assert "5,9" in rows[0]["text_masked"] or "5.9" in rows[0]["text_masked"], rows[0]
    blob = json.dumps(rows, ensure_ascii=False)
    assert "0905" not in blob and "123 456" not in blob, blob
    assert "price_vnd" in (rows[0]["fields"] or ""), rows[0]
    assert all(r["intent"] for r in rows), rows
    assert any("Đúng rồi" in (r["button"] or "") for r in rows), ("nút bấm sau đó không được ghi", rows)


LOG_CODE = r'''
import logging, os, sys, io
ROOT = sys.argv[1]; sys.path.insert(0, ROOT); os.chdir(ROOT)
os.environ["LISTING_AI"] = "0"
from scripts.e2e import runner
runner.safety_check()
import db
from db import reply_log as rl
buf = io.StringIO(); h = logging.StreamHandler(buf); logging.getLogger().addHandler(h); logging.getLogger().setLevel(1)
rl.record_reply(1, "tg:x", "gọi 0905123456", intent="x", fields={})
print("LOG=" + ("LEAK" if "0905123456" in buf.getvalue() else "OK"))
'''


def test_replylog_never_writes_the_raw_phone_to_the_log():
    p = _run_code(LOG_CODE, "rl_log.py")
    assert "LOG=OK" in p.stdout, (p.stdout + p.stderr)[-800:]


# ------------------------------------------------------------------ 12. TRÍCH TIN
def test_quote12a_kept_post_notice_replies_to_the_posts_own_message():
    res = run_sim(kind="kept_reply")
    note = [m for m in res["msgs"] if "giữ bài" in m["text"]]
    assert note, res["msgs"]
    # V4 (51831bc4): the kept notice EDITS the receipt "Em nhận bài..." instead of sending a second message. The meaning
    # of the quote is kept: the notice is either that edit of a receipt which is itself a reply (quote) to the post,
    # or - when the edit failed - a new message that replies to the post's own message.
    assert len(note) == 1, ("exactly one kept notice, not a second message", res["msgs"])
    if note[0]["kind"] == "edit":
        receipts = [m for m in res["msgs"] if m["kind"] == "reply" and "nhận bài" in m["text"]]
        assert receipts, ("the edited receipt must be a reply quoting the post", res["msgs"])
    else:
        assert note[0]["reply_to"] in res["user_ids"], ("không reply_to tin của bài", note[0])


def test_quote12a_photo_question_replies_to_the_photo():
    res = quiet_photo_route("queued")
    ask = ask_msgs(res["msgs"])
    assert ask, texts(res["msgs"])
    assert ask[0]["reply_to"] in res["photo_ids"], ("không reply_to ảnh vừa gửi", ask[0])


def test_quote12a_photo_question_with_waiting_posts_replies_to_the_photo():
    res = quiet_photo_route("pending_dup")
    ask = ask_msgs(res["msgs"])
    assert ask and ask[0]["reply_to"] in res["photo_ids"], ask


def test_quote12b_missing_list_replies_to_a_card_of_that_home():
    res = run_sim(kind="n1h")
    miss = [m for m in res["msgs"] if "còn thiếu" in m["text"]]
    assert miss, res["msgs"]
    assert miss[0]["reply_to"] in res["cards_a"], ("không reply_to thẻ của căn", miss[0], res["cards_a"])


@pytest.mark.parametrize("mode", ["swipe", "plain"])
def test_quote12b_update_notice_replies_to_the_card(mode):
    res = run_sim(kind="c2", base="p75", mode=mode, text="có máy lạnh, thang máy, cọc 1 tháng")
    said = [m for m in res["msgs_send"] if "tóm tắt" in m["text"] or any("Đổi" in b for b in m["buttons"])]
    assert said, res["msgs_send"]
    assert said[0]["reply_to"] in res["cards_before"], ("không reply_to thẻ của căn", said[0], res["cards_before"])


@pytest.mark.parametrize("mode", ["swipe", "plain"])
def test_quote12b_conflict_question_replies_to_the_card(mode):
    res = run_sim(kind="c2", base="studio", mode=mode, text="2 phòng ngủ")
    ask = [m for m in res["msgs_send"] if any("Đổi" in b for b in m["buttons"])]
    assert ask, res["msgs_send"]
    assert ask[0]["reply_to"] in res["cards_before"], ask[0]


def test_quote12e_every_quoted_message_survives_a_deleted_original():
    allres = [run_sim(kind="photo_route", mode="queued")["msgs"],
              run_sim(kind="kept_reply")["msgs"],
              run_sim(kind="n1h")["msgs"]]
    quoted = [m for ms in allres for m in ms if m["reply_to"]]
    assert quoted, "không có tin nào dùng reply_to (xem các test 12a/12b)"
    assert all(m["allow"] for m in quoted), [m["text"][:50] for m in quoted if not m["allow"]]
