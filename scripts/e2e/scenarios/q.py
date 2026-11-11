"""Q family (kiểu môi giới, đường nhập căn): 35 kịch bản của .coord/fwdfix/sim/plan.md.

Mỗi mã Q1..Q35 ứng với một mã trong plan.md (xem PLAN). Bài thật lấy từ corpus.json
(sim.corpus, key = trường "n"). Sim chạy LISTING_AI=0: chỉ đo bộ đọc luật.
Hạ tầng dùng BotLayer.session()/fwd_text/fwd_photo; phần dựng nằm ở Rig, phép kiểm nằm
trong thân từng mã. Nhãn đỏ:
  "THIẾU FWDFIX:"      quyết định 31/10 (_decisions.md) mà FWDFIX chưa làm, được phép đỏ;
  "THIẾU SẢN PHẨM:"    đặc tả đã có mà sản phẩm chưa có;
  còn lại              lệch đặc tả/lỗi sản phẩm. Ca chưa có quyết định chỉ ghi hiện trạng (qs).
Chưa kiểm được: xem mục C của plan.md (độ trễ album thật, Update thật, AI đọc bài...).
"""
import os
import sqlite3
import time
import uuid

import config
import db
from db import gate
from scripts.e2e.fake_telegram import (MessageUpdate, origin_channel,
                                       origin_chat, origin_hidden, origin_user)
from scripts.e2e.scenario_support import (button_labels, check, counters,
                                          message_texts, result,
                                          send_forward_album)
from scripts.e2e.scenarios.r import Checks

SAVE = "✅ Đúng rồi, lưu tin"
NOT_RENTAL = 9
FULL = "\nTrống ngay. Cho nuôi thú cưng. 2 WC. Cọc 1 tháng. Thuê tối thiểu 6 tháng. Full nội thất. 2 phòng ngủ."   # các mục bài #25 còn thiếu (ngày trống, thú cưng, phòng tắm) để căn đủ thông tin và thành submitted
PLAN = {
    "Q1": "N1", "Q2": "N2", "Q3": "N3", "Q4": "N5", "Q5": "B1", "Q6": "B3",
    "Q7": "B4", "Q8": "B5", "Q9": "B6", "Q10": "T1", "Q11": "T2", "Q12": "T3",
    "Q13": "T4", "Q14": "T5", "Q15": "L1", "Q16": "L2", "Q17": "L3", "Q18": "L4",
    "Q19": "F1", "Q20": "F4", "Q21": "F5", "Q22": "F6", "Q23": "F8", "Q24": "F9",
    "Q25": "F10", "Q26": "C1", "Q27": "C2", "Q28": "C3", "Q29": "C4", "Q30": "W1",
    "Q31": "W2", "Q32": "W3", "Q33": "E1", "Q34": "E2", "Q35": "E3",
    "Q36": "REAL-A", "Q37": "REAL-B", "Q38": "REAL-A1", "Q39": "REAL-C",
    "Q40": "REAL-D", "Q41": "REAL-ADDR",
}


class QChecks(Checks):
    def fwd(self, ok, msg):
        if not ok:
            self.fails.append("THIẾU FWDFIX: " + msg)


# ------------------------------------------------------------------ dựng
class Rig:
    def __init__(self, sim, uid=880500):
        self.sim, self.bot, self.uid = sim, sim.bot, uid
        self.C = sim.corpus
        self.ck = QChecks()
        self.bg_errors = []
        self.start = counters(sim)

    def broker(self, tier="free", uid=None, **fields):
        uid = uid or self.uid
        db.get_or_create_broker(uid, f"sim-{uid}", f"Sim {uid}")
        db.update_broker(uid, tier=tier, pronoun="anh", **fields)
        db.set_broker_phone(uid, "0900000001")
        return uid

    def watch_loop(self):
        """Ghi lại ngoại lệ của tác vụ nền trong vòng sống của session."""
        self.bot._runner.get_loop().set_exception_handler(
            lambda _loop, ctx: self.bg_errors.append(repr(ctx.get("exception") or ctx.get("message"))))

    @staticmethod
    def chan(title="Kênh Cho Thuê Đà Nẵng", mid=7):
        return origin_channel(title, mid)

    def ls(self, uid=None, statuses=None):
        rows = db.list_broker_listings(uid or self.uid, limit=200, statuses=statuses) if statuses else \
            db.list_broker_listings(uid or self.uid, limit=200)
        return [x for x in rows if x.get("status") != "deleted"]

    def drafts(self, uid=None):
        return db.list_paste_drafts(uid or self.uid)

    def strikes(self, uid=None):
        return db.get_spam_status(uid or self.uid).get("strikes", 0)

    def parsed(self, row):
        return row.get("parsed") or {}

    def photos(self, row):
        import json as _json
        for key in ("photo_file_ids", "photos"):
            value = row.get(key)
            if isinstance(value, str):
                try:
                    value = _json.loads(value)
                except ValueError:
                    value = None
            if value:
                return list(value)
        return []

    def texts(self, start=0):
        return message_texts(self.sim, start)

    def said(self, phrase, start=0):
        return any(phrase.casefold() in t.casefold() for t in self.texts(start))

    def save(self, uid=None):
        try:
            self.bot.tap_label(uid or self.uid, SAVE)
            return True
        except AssertionError:
            return False

    def tap_like(self, sub, uid=None):
        for item in reversed(self.bot.outbox):
            for row in getattr(item.get("markup"), "inline_keyboard", None) or []:
                hits = [b for b in row if sub in b.text]
                if hits:
                    self.bot.tap(uid or self.uid, hits[0].callback_data)
                    return True
        return False

    def hand(self, text, photos=("hp-1",), uid=None, save=True):
        """Dán tay: chữ rồi ảnh rồi hết 5 giây (bấm đệm), rồi lưu."""
        uid = uid or self.uid
        self.bot.text(uid, text)
        for p in photos:
            self.bot.photo(uid, p)
        self.bot.flush_buffers(uid)
        if button_labels(self.sim).count("✅ Đủ rồi, xử lý đi"):
            self.bot.tap_label(uid, "✅ Đủ rồi, xử lý đi")
        return self.save(uid) if save else False

    def fwd_one(self, text, fid, title="Kênh Cho Thuê Đà Nẵng", mid=7, uid=None, save=True):
        uid = uid or self.uid
        self.bot.fwd_photo(uid, fid, caption=text, origin=self.chan(title, mid))
        self.bot.advance(0.3)
        return self.save(uid) if save else False

    def album(self, fids, caption, mg=None, title="Kênh Cho Thuê Đà Nẵng", mid=7, uid=None):
        uid = uid or self.uid
        mg = mg or f"mg-{uuid.uuid4().hex[:8]}"
        for i, fid in enumerate(fids):
            self.bot.fwd_photo(uid, fid, caption=caption if i == 0 else None,
                               media_group_id=mg, origin=self.chan(title, mid))
        return mg

    def finish(self, code):
        self.ck.hard(not self.bg_errors, f"tác vụ nền văng ngoại lệ: {self.bg_errors[:2]}")
        return self.ck.finish(code, [f"{code}={PLAN[code]}"], self.sim, self.start)


def _rig(sim, uid=880500):
    r = Rig(sim, uid)
    return r


# ------------------------------------------------------------------ N: người mới, gói Free
def Q1(sim):
    """N1  /start, chọn xưng hô, khai SĐT, dán #13 + 1 ảnh, lưu: một căn, SĐT hồ sơ tự điền."""
    r = _rig(sim, 880501)
    import bot as botmod
    with r.bot.session():
        r.watch_loop()
        upd = r.bot.update(r.uid, "/start")
        ctx = r.bot.ctx(r.uid)
        ctx.args = []
        r.bot.run(botmod.cmd_start(upd, ctx))
        r.bot.tap(r.uid, "onboard2:pronoun:anh")
        r.bot.text(r.uid, "0905123456")
        r.ck.hard((db.get_broker(r.uid) or {}).get("phone") is not None, "SĐT khai ở onboarding không được lưu vào hồ sơ")
        saved = r.hand(r.C[13], ("n1-p1",))
        rows = r.ls()
        r.ck.hard(saved and len(rows) == 1, f"phải lưu đúng 1 căn sau onboarding; có {len(rows)} căn, đã bấm lưu={saved}")
        if rows:
            r.ck.qs("trạng thái sau Lưu (bài thiếu số phòng nên là nháp)", rows[0].get("status"))
            r.ck.hard(rows[0].get("status") in ["submitted", "draft"], f"trạng thái lạ {rows[0].get('status')!r}")
            r.ck.hard(r.parsed(rows[0]).get("primary_phone") == "0905123456",
                      f"SĐT căn {r.parsed(rows[0]).get('primary_phone')!r} khác SĐT hồ sơ 0905123456")
    return r.finish("Q1")


def Q2(sim):
    """N2  Người mới đang dở onboarding forward album 4 ảnh: bị chặn có lời, sau onboarding gửi lại thì xong."""
    r = _rig(sim, 880502)
    import bot as botmod
    with r.bot.session():
        r.watch_loop()
        upd = r.bot.update(r.uid, "/start")
        ctx = r.bot.ctx(r.uid)
        ctx.args = []
        r.bot.run(botmod.cmd_start(upd, ctx))
        r.bot.tap(r.uid, "onboard2:pronoun:chi")
        mark = len(r.bot.outbox)
        r.album([f"n2-a{i}" for i in range(4)], r.C[3], mg="n2-first")
        r.bot.advance(3.0)
        first = r.ls()
        blocked = len(first) == 0 and len(r.texts(mark)) >= 1
        kept = len(first) == 1 and len(r.photos(first[0])) == 4
        r.ck.qs("album lúc đang onboarding", "bị chặn có lời" if blocked else ("vẫn nhận 1 căn 4 ảnh" if kept else f"{len(first)} căn"))
        r.ck.hard(blocked or kept, f"album 4 ảnh lúc onboarding bị mất/tách: {len(first)} căn, lời={r.texts(mark)[-1:]}")
        r.ck.qs("luồng onboarding2 chặn ảnh", blocked)
        r.bot.text(r.uid, "0905000111")
        r.ck.hard((db.get_broker(r.uid) or {}).get("phone") == "0905000111", "khai SĐT sau album bị nuốt")
        before = len(r.ls())
        r.album([f"n2-b{i}" for i in range(4)], r.C[3], mg="n2-second")
        r.bot.advance(3.0)
        if kept:
            r.ck.hard(r.tap_like("Vẫn tạo tin mới"), "không có màn hỏi trùng")
            r.save()
        rows = r.ls()
        r.ck.hard(len(rows) - before == 1, f"gửi lại sau onboarding phải thêm 1 căn; thêm {len(rows) - before}")
        newest = [x for x in rows if "n2-b0" in r.photos(x)]
        r.ck.hard(len(newest) == 1 and len(r.photos(newest[0])) == 4, f"căn gửi lại có {[len(r.photos(x)) for x in newest]} ảnh thay vì 4")
    return r.finish("Q2")


def Q3(sim):
    """N3  Dán #22 không ảnh, hết 5 giây: không có căn, bài giữ thành nháp, có câu 'Em đã giữ bài'."""
    r = _rig(sim, 880503)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        r.bot.text(r.uid, r.C[22])
        r.bot.flush_buffers(r.uid)
        r.bot.advance(0.2)
        r.ck.hard(len(r.ls()) == 0, f"không ảnh mà lưu {len(r.ls())} căn")
        drafts = r.drafts()
        r.ck.hard(len(drafts) == 1, f"phải có 1 nháp chờ ảnh; có {len(drafts)}")
        r.ck.hard(r.said("Em đã giữ bài"), f"thiếu câu 'Em đã giữ bài'; actual={r.texts()[-2:]}")
        if drafts:
            r.ck.hard("5,9" in (drafts[0].get("raw_text") or "") or "5tr9" in (drafts[0].get("raw_text") or ""),
                      "nháp không giữ nội dung bài #22")
    return r.finish("Q3")


def Q4(sim):
    """N5  Ảnh trước, 8 giây sau mới gửi chữ (tay): chưa có quyết định, đo hiện trạng, không được mất ảnh im lặng."""
    r = _rig(sim, 880504)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        r.bot.photo(r.uid, "n5-photo")
        r.bot.advance(8.0)
        mid = len(r.bot.outbox)
        r.bot.text(r.uid, r.C[22])
        r.bot.flush_buffers(r.uid)
        r.bot.advance(0.3)
        rows, drafts = r.ls(), r.drafts()
        r.ck.qs("số căn", len(rows))
        r.ck.qs("số nháp", len(drafts))
        r.ck.qs("giá căn", [r.parsed(x).get("price_vnd") for x in rows])
        r.ck.qs("lời bot sau 8 giây", [t[:70] for t in r.texts()])
        kept = any("n5-photo" in r.photos(x) for x in rows) or any("n5-photo" in (d.get("photo_file_ids") or "") for d in drafts)
        r.ck.hard(kept or len(r.texts()) > 0, "ảnh gửi trước biến mất, bot không nói gì")
        r.ck.hard(len(rows) + len(drafts) >= 1, "gửi ảnh rồi chữ mà không có căn và không có nháp")
    return r.finish("Q4")


# ------------------------------------------------------------------ B: gửi dồn
def Q5(sim):
    """B1  Forward liên tiếp 3 căn (1 ảnh + chú thích) từ cùng channel: không trộn ảnh/giá giữa các căn."""
    r = _rig(sim, 880505)
    r.broker("free")
    posts = [13, 15, 20]
    with r.bot.session():
        r.watch_loop()
        for i, n in enumerate(posts):
            r.fwd_one(r.C[n], f"b1-p{i}", "Kênh A", 10 + i, save=False)
        rows = r.ls()
        r.ck.hard(len(rows) == 3, f"3 forward phải ra 3 căn (chờ xác nhận hoặc hàng đợi); có {len(rows)}")
        by_photo = {tuple(r.photos(x)): x for x in rows}
        for i, n in enumerate(posts):
            row = by_photo.get((f"b1-p{i}",))
            r.ck.hard(row is not None, f"không có căn mang đúng ảnh b1-p{i} (ảnh bị gộp hoặc chuyển)")
            if row:
                r.ck.hard(r.C[n][:25] in (row.get("raw_text") or ""),
                          f"căn ảnh b1-p{i} mang nội dung khác: {(row.get('raw_text') or '')[:40]!r}")
        r.ck.hard(by_photo.get(("b1-p0",), {}).get("parsed", {}).get("price_vnd") == 22_000_000,
                  "căn #13 mất giá 22tr (giá lẫn từ căn khác?)")
        r.ck.hard(sum(1 for t in r.texts() if "lưu nháp" in t) == 2,
                  f"căn thứ 2 và 3 phải được báo xếp hàng; thực tế {sum(1 for t in r.texts() if 'lưu nháp' in t)}")
    return r.finish("Q5")


def Q6(sim):
    """B3  Premium forward 31 căn trong giờ: lưu đúng 30, căn 31 bị từ chối với 1 cảnh báo."""
    r = _rig(sim, 880506)
    r.broker("premium")
    with r.bot.session():
        r.watch_loop()
        # Kho mẫu chỉ có 24 bài <600 ký tự; lặp lại bài cũ bị lớp kiểm trùng chặn trước trần 30 tin/giờ.
        # Bổ sung bài tổng hợp khác hẳn nhau (toà, đường, giá, diện tích, tầng, SĐT đều khác) cho đủ 31 bài riêng biệt.
        pool_posts = [r.C[n] for n in sorted(r.C) if n != NOT_RENTAL and len(r.C[n]) < 600]
        towers = ["Alpha", "Bravo", "Cosmo", "Delta", "Echo", "Fuji", "Gamma", "Helio", "Iris", "Jade", "Kobe", "Luna"]
        streets = ["Võ Nguyên Giáp", "Trần Hưng Đạo", "Nguyễn Văn Thoại", "Ngô Quyền", "Lê Duẩn", "Phạm Văn Đồng",
                   "Hoàng Sa", "Nguyễn Tri Phương", "Điện Biên Phủ", "Núi Thành", "Bạch Đằng", "Hải Phòng"]
        synth = [f"Cho thuê căn hộ {towers[k % 12]} Tower {k}, đường {streets[(k * 5) % 12]}, Sơn Trà, {1 + k % 3} phòng ngủ, "
                 f"{8 + k}tr/tháng, diện tích {40 + 3 * k}m2, tầng {2 + k}, nội thất đầy đủ, liên hệ 09{k:02d}7{k:02d}5{k:02d}1"
                 for k in range(12)]
        posts = pool_posts + synth
        r.ck.hard(len(set(posts)) >= 31, f"kho mẫu chỉ có {len(set(posts))} bài khác nhau, cần >= 31")
        for i in range(30):
            r.fwd_one(posts[i] + f"\nMã tin {i}", f"b3-{i}", "Kênh B", 100 + i)
        count30 = len(r.ls())
        r.ck.hard(count30 == 30, f"30 forward đầu phải lưu đủ 30; có {count30}")
        mark = len(r.bot.outbox)
        r.fwd_one(posts[30] + "\nMã tin 31", "b3-31", "Kênh B", 131)
        r.ck.hard(len(r.ls()) == 30, f"căn thứ 31 vẫn được lưu: {len(r.ls())} căn")
        r.ck.hard(r.strikes() == 1, f"strikes={r.strikes()} thay vì 1")
        r.ck.hard(r.said("30 tin", mark), f"thiếu câu nêu hạn 30 tin; actual={r.texts(mark)[-2:]}")
    return r.finish("Q6")


def Q7(sim):
    """B4  Forward cùng bài #25 hai lần (file_id ảnh khác nhau): lần hai bị nhận ra giống và hỏi; chọn Cập nhật căn cũ thì căn cũ nhận ảnh mới, không tạo căn thứ hai (DUPUPDATE)."""
    r = _rig(sim, 880507)
    r.broker("premium")
    with r.bot.session():
        r.watch_loop()
        r.fwd_one(r.C[25] + FULL, "b4-first", "Kênh A", 1)
        after_first = len(r.ls())
        mark = len(r.bot.outbox)
        r.fwd_one(r.C[25] + FULL, "b4-second", "Kênh A", 2, save=False)
        r.ck.hard(after_first == 1, f"lần một phải ra 1 căn; có {after_first}")
        r.ck.hard(r.said("có vẻ giống", mark), f"không hỏi trùng khi forward lại cùng bài; actual={r.texts(mark)[-2:]}")
        # DUPUPDATE (04/11): nút gộp được thay bằng "🔄 Cập nhật căn cũ"; không bao giờ tự tạo căn mới.
        r.ck.hard(sum(1 for x in button_labels(r.sim, mark) if x.startswith("🔄 Cập nhật căn cũ")) == 1,
                  f"thiếu nút Cập nhật căn cũ; nút={button_labels(r.sim, mark)}")
        r.ck.hard("🔗 Gộp vào tin cũ" not in button_labels(r.sim, mark), "nút gộp cũ còn xuất hiện")
        r.ck.hard(r.tap_like("Cập nhật căn cũ"), "không bấm được nút Cập nhật căn cũ")
        rows = r.ls()
        r.ck.hard(r.said("cập nhật căn cũ", mark), f"bot không xác nhận lựa chọn cập nhật; actual={r.texts(mark)[-2:]}")
        r.ck.hard(len(rows) == 1, f"cập nhật căn cũ không được tạo hay mất căn: {len(rows)} căn")
        only = rows[0] if rows else {}
        r.ck.hard("b4-first" in r.photos(only) and "b4-second" in r.photos(only),
                  f"căn cũ phải nhận thêm ảnh của lần forward sau; ảnh={r.photos(only) if only else None}")
        r.ck.hard(only.get("duplicate_of") is None, f"căn cũ bị đánh dấu trùng: {only.get('duplicate_of')!r}")
        r.ck.hard(r.strikes() == 0, f"forward trùng bị phạt strikes={r.strikes()}")
    return r.finish("Q7")


def Q8(sim):
    """B5  3 căn đã lưu + 1 đang xác nhận, rồi /start: căn đã lưu còn; căn đang dở không được mất im lặng."""
    r = _rig(sim, 880508)
    r.broker("free")
    import bot as botmod
    with r.bot.session():
        r.watch_loop()
        for i in range(3):
            r.fwd_one(r.C[[20, 25, 13][i]] + FULL, f"b5-p{i}", "Kênh A", 30 + i)
        r.fwd_one(r.C[26] + FULL, "b5-p3", "Kênh A", 33, save=False)
        saved = [x for x in r.ls() if x.get("status") == "submitted"]
        mark = len(r.bot.outbox)
        upd = r.bot.update(r.uid, "/start")
        ctx = r.bot.ctx(r.uid)
        ctx.args = []
        r.bot.run(botmod.cmd_start(upd, ctx))
        r.bot.advance(0.2)
        still = [x for x in r.ls() if x.get("status") == "submitted"]
        r.ck.hard(len(saved) == 3 and len(still) == 3, f"căn đã lưu: trước {len(saved)}, sau /start {len(still)}")
        pending_kept = any("b5-p3" in r.photos(x) for x in r.ls()) or bool(r.drafts())
        r.ck.qs("căn đang dở còn trong DB", pending_kept)
        r.ck.hard(pending_kept or len(r.texts(mark)) > 1, "căn đang dở biến mất mà bot không báo gì")
    return r.finish("Q8")


def Q9(sim):
    """B6  Forward 3 căn, lưu từng căn, bấm 'Xong' ở màn hàng loạt: tóm tắt đúng 3 căn, liên kết web có 3 id."""
    r = _rig(sim, 880509)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        for i in range(3):
            r.fwd_one(r.C[[20, 25, 13][i]] + FULL, f"b6-p{i}", "Kênh A", 40 + i)
        labels = button_labels(r.sim)
        r.ck.hard("✅ Xong" in labels, f"màn hàng loạt không có nút Xong; nút={labels[-6:]}")
        mark = len(r.bot.outbox)
        try:
            r.bot.tap(r.uid, "batch:done")
        except Exception as exc:
            r.ck.hard(False, f"bấm Xong văng ngoại lệ {exc!r}")
        texts = r.texts(mark)
        r.ck.hard(any("Đã nhập 3 căn" in t for t in texts), f"tóm tắt không nêu 3 căn; actual={texts[-2:]}")
        urls = [getattr(b, "web_app", None) for item in r.bot.outbox[mark:]
                for row in (getattr(item.get("markup"), "inline_keyboard", None) or []) for b in row]
        ids = []
        for w in urls:
            if w is not None:
                query = str(w.url).split("ids=")[-1].split("&")[0]
                ids = [x for x in query.replace("%2C", ",").split(",") if x]
        saved_ids = sorted(x["id"] for x in r.ls() if x.get("status") == "submitted")
        r.ck.hard(len(ids) == 3, f"liên kết web mang {len(ids)} id thay vì 3: {ids}")
        r.ck.hard(len(saved_ids) == 3, f"DB có {len(saved_ids)} căn đã lưu thay vì 3")
    return r.finish("Q9")


# ------------------------------------------------------------------ T: gõ tắt (bộ đọc luật)
def Q10(sim):
    """T1  Dán #1 'Price 6mlm/month' + ảnh: giá 6.000.000 hoặc hỏi lại, không ra giá sai im lặng."""
    r = _rig(sim, 880510)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        r.hand(r.C[1], ("t1-p1",))
        rows = r.ls()
        r.ck.hard(len(rows) == 1, f"phải có 1 căn; có {len(rows)}")
        price = r.parsed(rows[0]).get("price_vnd") if rows else "không có căn"
        r.ck.qs("giá", price)
        r.ck.hard(price == 6_000_000 or price is None, f"giá đọc sai im lặng: {price!r}")
        r.ck.hard(price == 6_000_000 or r.said("giá"), "giá None mà bot không hỏi lại giá ở lượt nào")
        r.ck.missing(price == 6_000_000, f"'6mlm' chưa đọc được thành 6tr (giá={price!r}); khách tiếng Anh viết kiểu này")
    return r.finish("Q10")


def Q11(sim):
    """T2  Dán #22 '5tr9/tháng': giá 5.900.000."""
    r = _rig(sim, 880511)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        r.hand(r.C[22], ("t2-p1",))
        rows = r.ls()
        price = r.parsed(rows[0]).get("price_vnd") if rows else None
        r.ck.hard(len(rows) == 1, f"phải có 1 căn; có {len(rows)}")
        r.ck.hard(price == 5_900_000, f"giá {price!r} thay vì 5.900.000")
        r.ck.hard(any("5,9tr" in t for t in r.texts()), "tóm tắt không nêu 5,9tr")
    return r.finish("Q11")


def Q12(sim):
    """T3  Dán #26 '6TR7 - 20/8 nhận khách': giá 6.700.000; 20/8 là ngày trống không phải giá."""
    r = _rig(sim, 880512)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        r.hand(r.C[26], ("t3-p1",))
        rows = r.ls()
        p = r.parsed(rows[0]) if rows else {}
        r.ck.hard(len(rows) == 1, f"phải có 1 căn; có {len(rows)}")
        r.ck.hard(p.get("price_vnd") == 6_700_000, f"giá {p.get('price_vnd')!r} thay vì 6.700.000")
        note = " ".join(str(p.get(k) or "") for k in ("available_from", "availability_note"))
        r.ck.qs("trường ngày trống", note)
        r.ck.missing("20/8" in note or "20" in note or r.said("ngày trống") or r.said("trống từ"),
                     f"ngày trống 20/8 không được ghi và không được hỏi lại (parsed={sorted(k for k in p)})")
    return r.finish("Q12")


def Q13(sim):
    """T4  Dán #13 '2 phòng ngũ - 2 wc, giá 22 triệu': 2PN và 22.000.000 dù sai chính tả 'ngũ'."""
    r = _rig(sim, 880513)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        r.hand(r.C[13], ("t4-p1",))
        rows = r.ls()
        p = r.parsed(rows[0]) if rows else {}
        r.ck.hard(len(rows) == 1, f"phải có 1 căn; có {len(rows)}")
        r.ck.hard(p.get("price_vnd") == 22_000_000, f"giá {p.get('price_vnd')!r} thay vì 22.000.000")
        r.ck.hard(p.get("bedrooms") == 2, f"phòng ngủ {p.get('bedrooms')!r} thay vì 2 (bài viết '2 phòng ngũ')")
    return r.finish("Q13")


def Q14(sim):
    """T5  Dán #24 '4TR8 ... Giảm sâu ... P301': giá 4.800.000, P301 không thành giá hay quận."""
    r = _rig(sim, 880514)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        r.hand(r.C[24], ("t5-p1",))
        rows = r.ls()
        p = r.parsed(rows[0]) if rows else {}
        r.ck.hard(len(rows) == 1, f"phải có 1 căn; có {len(rows)}")
        r.ck.hard(p.get("price_vnd") == 4_800_000, f"giá {p.get('price_vnd')!r} thay vì 4.800.000")
        r.ck.hard(p.get("district") in [None, ""], f"district={p.get('district')!r}: 'P301' bị đọc thành khu vực")
        r.ck.hard(p.get("floor_number") in [None, 3], f"tầng={p.get('floor_number')!r} từ P301")
    return r.finish("Q14")


# ------------------------------------------------------------------ L: bài dài
def Q15(sim):
    """L1  Dán #30 (1967 ký tự song ngữ) + 3 ảnh: một căn, giá khởi điểm 6.500.000."""
    r = _rig(sim, 880515)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        r.hand(r.C[30], ("l1-p1", "l1-p2", "l1-p3"))
        rows = r.ls()
        r.ck.hard(len(rows) == 1, f"bài 1 căn mà ra {len(rows)} căn")
        if rows:
            r.ck.hard(r.parsed(rows[0]).get("price_vnd") == 6_500_000,
                      f"giá {r.parsed(rows[0]).get('price_vnd')!r} thay vì 6.500.000 (giá 'từ')")
            r.ck.hard(len(r.photos(rows[0])) == 3, f"{len(r.photos(rows[0]))} ảnh thay vì 3")
    return r.finish("Q15")


def Q16(sim):
    """L2  Dán #12 (1385 ký tự, SAM Towers) + 2 ảnh: 2PN, 92 m², giá 37tr; header ₫37,000-55 là nhiễu."""
    r = _rig(sim, 880516)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        r.hand(r.C[12], ("l2-p1", "l2-p2"))
        rows = r.ls()
        p = r.parsed(rows[0]) if rows else {}
        r.ck.hard(len(rows) == 1, f"phải có 1 căn; có {len(rows)}")
        r.ck.hard(p.get("bedrooms") == 2, f"phòng ngủ {p.get('bedrooms')!r} thay vì 2")
        r.ck.hard(p.get("area_m2") == 92, f"diện tích {p.get('area_m2')!r} thay vì 92")
        r.ck.hard(p.get("price_vnd") == 37_000_000, f"giá {p.get('price_vnd')!r} thay vì 37.000.000")
    return r.finish("Q16")


def Q17(sim):
    """L3  Dán #29 (một nhà chi tiết + danh sách 8 nhà): CHƯA CÓ QUYẾT ĐỊNH tách hay chọn; đo hiện trạng."""
    r = _rig(sim, 880517)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        r.hand(r.C[29], ("l3-p1",))
        rows = r.ls()
        r.ck.qs("số căn tạo ra", len(rows))
        r.ck.qs("giá/diện tích", [(r.parsed(x).get("price_vnd"), r.parsed(x).get("area_m2")) for x in rows])
        r.ck.qs("lời bot", [t[:80] for t in r.texts()[-2:]])
        r.ck.hard(len(rows) >= 1 or r.drafts() or len(r.texts()) > 1, "bài nhiều nhà bị bỏ im lặng")
        prices = [r.parsed(x).get("price_vnd") for x in rows]
        r.ck.hard(all(v in [None, 20_000_000, 25_000_000, 30_000_000, 35_000_000, 45_000_000] for v in prices),
                  f"giá {prices} không nằm trong các giá có thật trong bài")
    return r.finish("Q17")


def Q18(sim):
    """L4  Dán #21 (studio + 2PN, 40-44-70 m²): CHƯA CÓ QUYẾT ĐỊNH; ít nhất không lưu giá/diện tích sai im lặng."""
    r = _rig(sim, 880518)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        r.hand(r.C[21], ("l4-p1",))
        rows = r.ls()
        p = r.parsed(rows[0]) if rows else {}
        r.ck.qs("số căn", len(rows))
        r.ck.qs("parsed", {k: p.get(k) for k in ("price_vnd", "area_m2", "bedrooms", "property_type")})
        r.ck.hard(len(rows) <= 1, f"một bài mà ra {len(rows)} căn")
        r.ck.hard(p.get("area_m2") in [None, 40, 44, 70], f"diện tích {p.get('area_m2')!r} không có trong bài (40-44-70)")
        r.ck.hard(p.get("price_vnd") is None, f"bài không có giá mà lưu giá {p.get('price_vnd')!r}")
    return r.finish("Q18")


# ------------------------------------------------------------------ F: forward từ channel
def Q19(sim):
    """F1  Forward 1 ảnh có chú thích #13: tạo ngay (không chờ 5 giây), tóm tắt nêu nguồn forward."""
    r = _rig(sim, 880519)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        t0 = time.time()
        r.bot.fwd_photo(r.uid, "f1-p1", caption=r.C[13], origin=r.chan("Kênh Cho Thuê Đà Nẵng", 7))
        r.bot.advance(0.3)
        took = time.time() - t0
        rows = r.ls()
        r.ck.hard(len(rows) == 1, f"phải có 1 căn ngay sau forward; có {len(rows)}")
        r.ck.hard(took < 4.0, f"đợi {took:.1f}s (phải tạo ngay, không chờ cửa sổ 5 giây)")
        r.ck.hard(any("chuyển tiếp từ Kênh Cho Thuê Đà Nẵng" in t for t in r.texts()), f"tóm tắt không nêu nguồn; actual={r.texts()[-1:]}")
        r.ck.hard(r.strikes() == 0, f"strikes={r.strikes()}")
    return r.finish("Q19")


def Q20(sim):
    """F4  Forward ảnh trước (không chú thích), 10 giây sau forward chữ: FWDFIX quyết 1 và 3."""
    r = _rig(sim, 880520)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        o = r.chan("Kênh Cho Thuê Đà Nẵng", 8)
        r.bot.fwd_photo(r.uid, "f4-p1", origin=o)
        r.bot.advance(0.4)
        after_photo = len(r.ls())
        r.ck.qs("căn ngay sau ảnh trơn", after_photo)
        r.ck.fwd(after_photo == 0, f"ảnh trơn forward tạo ngay {after_photo} căn không dữ liệu (quyết định 3: giữ chờ chữ, không tạo căn)")
        r.bot.advance(10.0)
        mark = len(r.bot.outbox)
        r.bot.fwd_text(r.uid, r.C[22], o)
        r.bot.advance(0.6)
        rows = r.ls()
        r.ck.qs("lời bot sau chữ", [t[:90] for t in r.texts(mark)])
        r.ck.qs("căn", [(r.photos(x), r.parsed(x).get("price_vnd")) for x in rows])
        merged = [x for x in rows if "f4-p1" in r.photos(x) and r.parsed(x).get("price_vnd") == 5_900_000]
        asked = any("Ảnh này" in lbl or "ghép" in lbl.lower() for lbl in button_labels(r.sim, mark)) or r.said("ảnh này", mark)
        r.ck.hard(len(rows) + len(r.drafts()) >= 1 and (r.photos(rows[0]) if rows else True) != [] or r.drafts(),
                  "ảnh trơn và chữ gửi lần lượt mà mất cả hai")
        r.ck.fwd(len(merged) == 1 or asked,
                 f"quá cửa sổ 5s phải hỏi một chạm, hiện: ghép {len(merged)} căn, hỏi={asked}, căn={len(rows)}")
    return r.finish("Q20")


def Q21(sim):
    """F5  Forward album không chú thích rồi forward chữ: FWDFIX quyết 3 (giữ chờ chữ, không tạo căn rỗng)."""
    r = _rig(sim, 880521)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        o = r.chan("Kênh Cho Thuê Đà Nẵng", 9)
        r.album(["f5-a1", "f5-a2", "f5-a3"], None, mg="f5-mg", mid=9)
        r.bot.advance(3.0)
        rows0 = r.ls()
        r.ck.qs("căn sau album trơn", [(r.photos(x), r.parsed(x).get("price_vnd")) for x in rows0])
        r.ck.fwd(len(rows0) == 0, f"album không chú thích tạo ngay {len(rows0)} căn rỗng (quyết định 3: giữ chờ chữ)")
        mark = len(r.bot.outbox)
        r.bot.fwd_text(r.uid, r.C[22], o)
        r.bot.advance(0.6)
        rows = r.ls()
        got = [x for x in rows if len(r.photos(x)) == 3 and r.parsed(x).get("price_vnd") == 5_900_000]
        r.ck.qs("lời bot sau chữ", [t[:90] for t in r.texts(mark)])
        r.ck.hard(len(rows) + len(r.drafts()) >= 1, "album trơn rồi chữ mà không còn căn lẫn nháp")
        r.ck.fwd(len(got) == 1, f"chữ phải ghép với album 3 ảnh thành 1 căn có giá 5,9tr; có {len(got)} căn khớp trên {len(rows)} căn")
    return r.finish("Q21")


def Q22(sim):
    """F6  Forward 3 album liên tiếp, mỗi album 3 ảnh + chú thích: 3 căn, 9 ảnh, mỗi căn đúng 3 ảnh của nó."""
    r = _rig(sim, 880522)
    r.broker("premium")
    with r.bot.session():
        r.watch_loop()
        for k, n in enumerate([15, 20, 24]):
            r.album([f"f6-{k}-{i}" for i in range(3)], r.C[n], mg=f"f6-mg{k}", title=f"Kênh {k}", mid=50 + k)
            r.bot.advance(3.0)
        rows = r.ls()
        r.ck.hard(len(rows) == 3, f"3 album phải ra 3 căn; có {len(rows)}")
        sets = sorted(sorted(r.photos(x)) for x in rows)
        want = [[f"f6-{k}-{i}" for i in range(3)] for k in range(3)]
        r.ck.hard(sets == want, f"tập ảnh theo căn {sets} khác {want}")
        r.ck.hard(sum(len(r.photos(x)) for x in rows) == 9, f"tổng ảnh {sum(len(r.photos(x)) for x in rows)} thay vì 9")
        r.ck.hard(r.strikes() == 0, f"strikes={r.strikes()}")
    return r.finish("Q22")


def Q23(sim):
    """F8  Forward từ người ẩn danh (hidden_user): không lỗi, nhãn nguồn là tên chuỗi."""
    r = _rig(sim, 880523)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        r.bot.fwd_photo(r.uid, "f8-p1", caption=r.C[13], origin=origin_hidden("Môi giới Bí Ẩn"))
        r.bot.advance(0.3)
        rows = r.ls()
        r.ck.hard(len(rows) == 1, f"forward ẩn danh phải ra 1 căn; có {len(rows)}")
        r.ck.hard(any("chuyển tiếp từ Môi giới Bí Ẩn" in t for t in r.texts()), f"tóm tắt không nêu tên ẩn danh; actual={r.texts()[-1:]}")
        r.ck.hard(r.strikes() == 0, f"forward ẩn danh bị phạt strikes={r.strikes()}")
    return r.finish("Q23")


def Q24(sim):
    """F9  Forward chữ có chân trang channel (@kênh, t.me): nháp không giữ chân trang."""
    r = _rig(sim, 880524)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        body = r.C[13]
        r.bot.fwd_text(r.uid, body + "\n\n👉 @kenhchothue\nhttps://t.me/kenhchothue", r.chan())
        r.bot.advance(0.3)
        drafts = r.drafts()
        r.ck.hard(len(drafts) == 1, f"phải giữ 1 nháp; có {len(drafts)}")
        raw = (drafts[0].get("raw_text") or "") if drafts else ""
        r.ck.hard("t.me" not in raw and "@kenhchothue" not in raw, f"nháp còn chân trang: {raw[-60:]!r}")
        r.ck.hard("22" in raw, f"nháp mất thân bài: {raw[:50]!r}")
    return r.finish("Q24")


def Q25(sim):
    """F10  Forward chữ chỉ còn chân trang sau khi cắt nhiễu: 'Tin forward này trống', không căn, không nháp."""
    r = _rig(sim, 880525)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        r.bot.fwd_text(r.uid, "@kenhchothue\nhttps://t.me/kenhchothue", r.chan())
        r.bot.advance(0.3)
        r.ck.hard(len(r.ls()) == 0, f"tin rỗng tạo {len(r.ls())} căn")
        r.ck.hard(len(r.drafts()) == 0, f"tin rỗng tạo {len(r.drafts())} nháp")
        r.ck.hard(r.said("trống"), f"thiếu câu 'trống'; actual={r.texts()}")
        r.ck.hard(r.strikes() == 0, f"tin rỗng bị phạt strikes={r.strikes()}")
    return r.finish("Q25")


# ------------------------------------------------------------------ C: đổi ý giữa chừng
def Q26(sim):
    """C1  Forward album, trong cửa sổ gom bấm /huy: không căn nào, không ngoại lệ ở tác vụ nền."""
    r = _rig(sim, 880526)
    r.broker("free")
    import feat_listings
    with r.bot.session():
        r.watch_loop()
        r.album(["c1-p1", "c1-p2"], r.C[13], mg="c1-mg")
        upd = r.bot.update(r.uid, "/huy")
        r.bot.run(feat_listings.cmd_cancel_addphoto(upd, r.bot.ctx(r.uid)))
        r.bot.advance(1.0)
        r.ck.hard(len(r.ls()) == 0, f"/huy trong cửa sổ gom mà vẫn tạo {len(r.ls())} căn")
        r.ck.hard(len(r.drafts()) == 0, f"/huy mà còn {len(r.drafts())} nháp")
        r.ck.hard(r.said("hủy") or r.said("huỷ"), f"/huy không được xác nhận; actual={r.texts()[-2:]}")
    return r.finish("Q26")


def Q27(sim):
    """C2  Lưu căn, bấm Sửa, chọn Giá, nhập 'abc' rồi '13tr': từ chối abc, nhận 13.000.000."""
    r = _rig(sim, 880527)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        r.fwd_one(r.C[13], "c2-p1", "Kênh A", 1, save=False)
        r.ck.hard(r.tap_like("Sửa"), f"không thấy nút Sửa; nút={button_labels(r.sim)[-5:]}")
        r.ck.hard(r.tap_like("Giá thuê"), f"không thấy nút Giá thuê; nút={button_labels(r.sim)[-8:]}")
        mark = len(r.bot.outbox)
        r.bot.text(r.uid, "abc")
        r.ck.hard(len(r.texts(mark)) >= 1, "nhập 'abc' vào ô giá mà bot im lặng")
        rows = r.ls()
        r.ck.hard(r.parsed(rows[0]).get("price_vnd") == 22_000_000, f"'abc' làm đổi giá thành {r.parsed(rows[0]).get('price_vnd')!r}")
        r.bot.text(r.uid, "13tr")
        rows = r.ls()
        r.ck.hard(r.parsed(rows[0]).get("price_vnd") == 13_000_000, f"giá sau '13tr' là {r.parsed(rows[0]).get('price_vnd')!r}")
    return r.finish("Q27")


def Q28(sim):
    """C3  Forward chữ (giữ nháp), 4 ngày sau gửi ảnh: nháp quá hạn không ghép nhầm."""
    r = _rig(sim, 880528)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        r.bot.fwd_text(r.uid, r.C[22], r.chan())
        r.bot.advance(0.3)
        r.ck.hard(len(r.drafts()) == 1, f"phải có 1 nháp trước khi quá hạn; có {len(r.drafts())}")
        old = time.time() - 4 * 86400
        with sqlite3.connect(os.environ["BOT_DB_PATH"]) as conn:
            conn.execute("UPDATE paste_drafts SET created_at=?, expires_at=?", (old, old + 3 * 86400))
        r.ck.hard(len(r.drafts()) == 0, "nháp 4 ngày tuổi vẫn còn sống")
        mark = len(r.bot.outbox)
        r.bot.photo(r.uid, "c3-late")
        r.bot.flush_buffers(r.uid)
        r.bot.advance(0.4)
        rows = r.ls()
        r.ck.qs("lời bot", [t[:90] for t in r.texts(mark)])
        r.ck.qs("căn", [(r.photos(x), r.parsed(x).get("price_vnd")) for x in rows])
        r.ck.hard(all(r.parsed(x).get("price_vnd") != 5_900_000 for x in rows), "ảnh mới bị ghép với bài đã quá hạn 3 ngày (giá 5,9tr)")
        r.ck.hard(all("5tr9" not in (d.get("raw_text") or "") for d in r.drafts()), "nháp quá hạn vẫn còn sống sau khi ảnh tới")
        r.ck.hard(len(r.texts(mark)) >= 1, "ảnh sau 4 ngày bị bỏ im lặng")
    return r.finish("Q28")


def Q29(sim):
    """C4  Lưu căn rồi xoá: hỏi xác nhận, xoá thì status=deleted và hạn mức giờ vẫn tính."""
    r = _rig(sim, 880529)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        r.fwd_one(r.C[13], "c4-p1", "Kênh A", 1)
        row = r.ls()[0]
        lid = row["id"]
        before = db.count_recent_listings(r.uid)
        r.bot.tap(r.uid, f"detail:{lid}:0:s:a")
        asked = r.tap_like("Xoá") or r.tap_like("Xóa")
        r.ck.hard(asked, f"không thấy nút xoá ở chi tiết căn; nút={button_labels(r.sim)[-8:]}")
        r.ck.hard(db.get_listing(lid).get("status") != "deleted", "bấm Xoá lần đầu đã xoá luôn, không hỏi xác nhận")
        r.ck.hard(r.tap_like("Xoá") or r.tap_like("Xóa") or r.tap_like("Đồng ý"), f"không có nút xác nhận; nút={button_labels(r.sim)[-6:]}")
        r.ck.hard(db.get_listing(lid).get("status") == "deleted", f"status sau xác nhận = {db.get_listing(lid).get('status')!r}")
        after = db.count_recent_listings(r.uid)
        r.ck.hard(after >= before and after == 1, f"hạn mức giờ: trước {before}, sau {after} (xoá không được giảm đếm)")
    return r.finish("Q29")


# ------------------------------------------------------------------ W: bot và app
def Q30(sim):
    """W1  Tạo bằng forward trên bot, đọc lại qua API web: cùng giá, ảnh, trạng thái."""
    r = _rig(sim, 880530)
    r.broker("free")
    from scripts.e2e.scenario_support import api_json, run_server, stop_server
    with r.bot.session():
        r.watch_loop()
        r.fwd_one(r.C[13], "w1-p1", "Kênh Cho Thuê Đà Nẵng", 1)
        row = r.ls()[0]
        srv, thread, base = run_server()
        try:
            status, body = api_json(base, "GET", "/api/listings", None, r.uid)
        finally:
            stop_server(srv, thread)
        r.ck.hard(status == 200, f"/api/listings trả {status}: {str(body)[:80]}")
        items = body.get("items") or body.get("listings") or [] if isinstance(body, dict) else []
        mine = [x for x in items if str(x.get("id")) == str(row["id"])]
        r.ck.hard(len(mine) == 1, f"API không trả căn bot vừa tạo (ids={[x.get('id') for x in items][:4]})")
        if mine:
            it = mine[0]
            r.ck.hard(it.get("price_vnd") == r.parsed(row).get("price_vnd"),
                      f"giá web {it.get('price_vnd')!r} khác DB {r.parsed(row).get('price_vnd')!r}")
            r.ck.hard(it.get("photo_count") == len(r.photos(row)), f"ảnh web {it.get('photo_count')!r} khác DB {len(r.photos(row))}")
            r.ck.hard(it.get("status") == row.get("status"), f"trạng thái web {it.get('status')!r} khác DB {row.get('status')!r}")
    return r.finish("Q30")


def Q31(sim):
    """W2  Mở căn thiếu ảnh từ web (/start photos_<id>), gửi album thường: ảnh vào đúng căn đó."""
    r = _rig(sim, 880531)
    r.broker("free")
    import bot as botmod
    lid = db.create_listing(r.uid, status="submitted", photo_file_ids=["w2-old"], raw_text="Căn thiếu ảnh",
                            parsed={"price_vnd": 9_000_000, "district": "Hải Châu", "primary_phone": "0900000001"},
                            missing_fields=["photos"])
    with r.bot.session():
        r.watch_loop()
        upd = r.bot.update(r.uid, "/start")
        ctx = r.bot.ctx(r.uid)
        ctx.args = ["photos_" + lid.replace(":", "_")]
        r.bot.run(botmod.cmd_start(upd, ctx))
        before = len(r.photos(db.get_listing(lid)))
        mg = "w2-mg"
        for i in range(3):
            r.bot.photo(r.uid, f"w2-new{i}", media_group_id=mg)
        r.bot.advance(3.0)
        r.bot.flush_buffers(r.uid)
        r.bot.advance(0.3)
        after = r.photos(db.get_listing(lid))
        r.ck.hard(len(after) - before == 3, f"căn có {before} ảnh, sau khi gửi 3 ảnh còn {len(after)}")
        r.ck.hard(all(f"w2-new{i}" in after for i in range(3)), f"ảnh mới không vào đúng căn: {after}")
        r.ck.hard(len(r.ls()) == 1, f"gửi ảnh vào căn có sẵn mà sinh thêm căn: {len(r.ls())}")
    return r.finish("Q31")


def Q32(sim):
    """W3  W2 còn hiệu lực rồi forward một bài khác: forward luôn là bài mới, căn đang nhận ảnh không đổi."""
    r = _rig(sim, 880532)
    r.broker("free")
    import bot as botmod
    lid = db.create_listing(r.uid, status="submitted", photo_file_ids=["w3-old"], raw_text="Căn thiếu ảnh",
                            parsed={"price_vnd": 9_000_000, "district": "Hải Châu", "primary_phone": "0900000001"},
                            missing_fields=["photos"])
    with r.bot.session():
        r.watch_loop()
        upd = r.bot.update(r.uid, "/start")
        ctx = r.bot.ctx(r.uid)
        ctx.args = ["photos_" + lid.replace(":", "_")]
        r.bot.run(botmod.cmd_start(upd, ctx))
        before = r.photos(db.get_listing(lid))
        r.bot.fwd_photo(r.uid, "w3-fwd", caption=r.C[15], origin=r.chan("Kênh W", 5))
        r.bot.advance(0.6)
        r.bot.flush_buffers(r.uid)
        r.bot.advance(0.3)
        after = r.photos(db.get_listing(lid))
        rows = r.ls()
        r.ck.hard(after == before, f"căn đang nhận ảnh bị đổi từ {before} sang {after}")
        r.ck.hard(len(rows) == 2, f"forward phải sinh 1 căn mới; tổng {len(rows)} căn")
        r.ck.hard(any("w3-fwd" in r.photos(x) and x["id"] != lid for x in rows), "ảnh forward không nằm ở căn mới")
    return r.finish("Q32")


# ------------------------------------------------------------------ E: hết dùng thử / đổi gói
def Q33(sim):
    """E1  Hết hạn dùng thử cá nhân, đã có 12 căn: về Free, giữ dữ liệu, căn mới vẫn lưu khi đủ chỗ trong giờ."""
    r = _rig(sim, 880533)
    r.broker("free", trial_ends_at=time.time() - 3600)
    for i in range(12):
        db.create_listing(r.uid, status="submitted", photo_file_ids=[f"e1-old{i}"], raw_text=f"Căn cũ {i}",
                          parsed={"price_vnd": 8_000_000 + i, "district": "Hải Châu", "primary_phone": "0900000001"},
                          missing_fields=[])
    with sqlite3.connect(os.environ["BOT_DB_PATH"]) as conn:
        conn.execute("UPDATE tg_listings SET created_at = created_at - 18000 WHERE broker_id=?", (r.uid,))
    with r.bot.session():
        r.watch_loop()
        r.ck.hard(gate.effective_tier(r.uid) == "free", f"hết thử mà tier={gate.effective_tier(r.uid)!r}")
        r.ck.hard(len(r.ls()) == 12, f"mất dữ liệu: còn {len(r.ls())} thay vì 12")
        r.fwd_one(r.C[13], "e1-new", "Kênh A", 1)
        r.ck.hard(len(r.ls()) == 13, f"căn mới sau hết thử không lưu được: {len(r.ls())} căn")
        r.ck.hard(r.strikes() == 0, f"strikes={r.strikes()}")
    return r.finish("Q33")


def Q34(sim):
    """E2  Gói hết hạn giữa lúc đang gom album: album vẫn thành một căn đủ ảnh, không văng."""
    r = _rig(sim, 880534)
    r.broker("premium", tier_expires_at=time.time() + 86400)
    with r.bot.session():
        r.watch_loop()
        mg = "e2-mg"
        o = r.chan("Kênh A", 1)
        r.bot.fwd_photo(r.uid, "e2-p1", caption=r.C[15], media_group_id=mg, origin=o)
        db.update_broker(r.uid, tier_expires_at=time.time() - 60)   # đồng hồ sim đứng yên: cho hết hạn bằng cách đặt hạn quá khứ
        r.bot.fwd_photo(r.uid, "e2-p2", media_group_id=mg, origin=o)
        r.bot.advance(3.0)
        r.ck.hard(gate.effective_tier(r.uid) == "free", f"gói chưa hết hạn trong phép thử: {gate.effective_tier(r.uid)!r}")
        rows = r.ls()
        r.ck.qs("căn", [(r.photos(x), x.get("status")) for x in rows])
        r.ck.hard(len(rows) >= 1, "hết gói giữa lúc gom album và mất toàn bộ album")
        r.ck.hard(sum(len(r.photos(x)) for x in rows) == 2, f"tổng ảnh {sum(len(r.photos(x)) for x in rows)} thay vì 2")
    return r.finish("Q34")


def Q35(sim):
    """E3  Admin tắt đợt thử chung khi môi giới có 9 căn trong giờ: một tin duy nhất kèm nút 14 ngày; căn 11 bị từ chối."""
    r = _rig(sim, 880535)
    r.broker("free")
    admin = 990001
    old_admin = config.ADMIN_TELEGRAM_ID
    config.ADMIN_TELEGRAM_ID = admin
    try:
        with r.bot.session():
            r.watch_loop()
            on = gate.set_pilot_mode(admin, True)
            r.ck.hard(on.get("kind") == "ok", f"bật đợt thử: {on}")
            r.ck.hard(gate.effective_tier(r.uid) == "premium", "đang đợt thử mà không có quyền Premium")
            gate.note_bot_use(r.uid)
            pool = [n for n in sorted(r.C) if n != NOT_RENTAL and len(r.C[n]) < 600]
            for i in range(9):
                r.fwd_one(r.C[pool[i]] + f"\nMã {i}", f"e3-{i}", "Kênh A", 70 + i)
            off = gate.set_pilot_mode(admin, False)
            r.ck.hard(off.get("kind") == "ok" and off.get("changed"), f"tắt đợt thử: {off}")
            with sqlite3.connect(os.environ["BOT_DB_PATH"]) as conn:
                rows = conn.execute("SELECT id, ntype FROM outbox_notifications WHERE ntype='pilot_ended' AND request_id=?",
                                    (str(r.uid),)).fetchall()
            r.ck.hard(len(rows) == 1, f"phải có đúng 1 tin pilot_ended; có {len(rows)}")
            r.ck.hard(gate.effective_tier(r.uid) == "free", f"tắt đợt thử mà tier={gate.effective_tier(r.uid)!r}")
            import feat_match
            mark = len(r.bot.outbox)
            r.bot.run(feat_match.process_outbox_notifications(r.bot.ctx(r.uid)))
            ended = [t for t in r.texts(mark) if "Chế độ dùng thử đã kết thúc" in t]
            r.ck.hard(len(ended) == 1, f"phải gửi đúng 1 tin kết thúc đợt thử; gửi {len(ended)}")
            r.ck.hard(button_labels(r.sim, mark).count("🎁 Dùng thử 14 ngày") == 1, f"tin kết thúc thiếu nút Dùng thử 14 ngày; nút={button_labels(r.sim, mark)}")
            r.fwd_one(r.C[pool[9]] + "\nMã 9", "e3-9", "Kênh A", 80)
            r.ck.hard(len(r.ls()) == 10, f"căn thứ 10 phải vào được; có {len(r.ls())}")
            mark = len(r.bot.outbox)
            r.fwd_one(r.C[pool[10]] + "\nMã 10", "e3-10", "Kênh A", 81)
            r.ck.hard(len(r.ls()) == 10, f"căn thứ 11 vẫn được lưu: {len(r.ls())}")
            r.ck.hard(r.said("10 tin", mark), f"thiếu câu nêu hạn 10 tin; actual={r.texts(mark)[-2:]}")
    finally:
        config.ADMIN_TELEGRAM_ID = old_admin
    return r.finish("Q35")


# ------------------------------------------------------------------ REAL: hình dạng tin thật ghi từ điện thoại 3/11
def _user_album(r, fids, caption, mg, gap=0.3, uid=None, origin=None):
    """Album forward từ NGƯỜI (forward_origin user): caption chỉ ở ảnh đầu, ảnh cách nhau `gap` giây.
    Thật và sim: ảnh cách 0,3 s trong cửa sổ album 2 s."""
    from scripts.e2e.fake_telegram import origin_user
    uid = uid or r.uid
    origin = origin or origin_user()
    for i, fid in enumerate(fids):
        r.bot.fwd_photo(uid, fid, caption=caption if i == 0 else None, media_group_id=mg, origin=origin)
        r.bot.advance(gap)
    return origin


def _taps_to_join(r, mark):
    """Bấm nút ghép ảnh nếu bot hỏi; trả số chạm."""
    for sub in ("Ảnh này", "ghép", "Ghép", "Đúng", "Lưu"):
        if r.tap_like(sub):
            return 1
    return 0


def Q36(sim):
    """REAL-A  Forward album từ người: 8 ảnh, chú thích chỉ ở ảnh đầu, cách nhau 0,3 s: 1 căn 8 ảnh."""
    r = _rig(sim, 880536)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        fids = [f"ra-{i}" for i in range(8)]
        send_forward_album(sim, r.uid, fids, r.C[13], origin_user())
        r.bot.advance(3.0)
        rows = r.ls()
        r.ck.qs("căn", [(r.photos(x), r.parsed(x).get("price_vnd")) for x in rows])
        r.ck.hard(len(rows) == 1, f"album 8 ảnh có chú thích phải ra 1 căn; có {len(rows)} căn, {len(r.drafts())} nháp")
        r.ck.hard(bool(rows) and sorted(r.photos(rows[0])) == sorted(fids), f"căn phải có đủ 8 ảnh; có {r.photos(rows[0]) if rows else None}")
        r.ck.hard(r.strikes() == 0, f"strikes={r.strikes()}")
    return r.finish("Q36")


def Q37(sim):
    """REAL-B  Album người 10 ảnh không chú thích, 13 s sau chữ forward cùng người: 1 căn 10 ảnh + chữ."""
    r = _rig(sim, 880537)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        fids = [f"rb-{i}" for i in range(10)]
        o = _user_album(r, fids, None, "rb-mg")
        r.bot.advance(13.0)
        r.ck.qs("căn sau album trơn", len(r.ls()))
        mark = len(r.bot.outbox)
        r.bot.fwd_text(r.uid, r.C[22], o)
        r.bot.advance(0.6)
        taps = 0
        if len(r.ls()) == 0:
            taps = _taps_to_join(r, mark)
            r.bot.advance(0.6)
        rows = r.ls()
        r.ck.qs("số chạm để ghép", taps)
        r.ck.qs("lời bot sau chữ", [t[:90] for t in r.texts(mark)])
        r.ck.qs("căn", [(len(r.photos(x)), r.parsed(x).get("price_vnd")) for x in rows])
        got = [x for x in rows if sorted(r.photos(x)) == sorted(fids) and r.parsed(x).get("price_vnd") == 5_900_000]
        r.ck.hard(len(got) == 1, f"phải có 1 căn 10 ảnh + giá 5,9tr (sau {taps} chạm); căn={len(rows)}, nháp={len(r.drafts())}, khớp={len(got)}")
        r.ck.hard(len(rows) == 1, f"không được ra nhiều hơn 1 căn; có {len(rows)}")
    return r.finish("Q37")


def Q38(sim):
    """REAL-A1  Có căn <2 giờ từ channel; forward album người 10 ảnh trơn, 4,5 s sau ảnh cuối forward chữ: 1 căn MỚI 10 ảnh + chữ."""
    r = _rig(sim, 880538)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        r.bot.fwd_photo(r.uid, "a1-old", caption=r.C[13], origin=r.chan("Kênh Cho Thuê Đà Nẵng", 7))
        r.bot.advance(0.3)
        old = r.ls()
        r.ck.hard(len(old) == 1, f"dựng sẵn: phải có 1 căn cũ; có {len(old)}")
        old_id = old[0]["id"] if old else None
        fids = [f"a1-n{i}" for i in range(10)]
        o = _user_album(r, fids, None, "a1-mg")
        r.bot.advance(4.5)   # album đã xả qua cửa sổ 2 s trước khi chữ đến, như ca thật
        mark = len(r.bot.outbox)
        r.bot.fwd_text(r.uid, r.C[22], o)
        r.bot.advance(0.6)
        rows = r.ls()
        new = [x for x in rows if x["id"] != old_id]
        r.ck.qs("lời bot", [t[:90] for t in r.texts(mark)])
        r.ck.qs("căn", [(x["id"] == old_id, len(r.photos(x)), r.parsed(x).get("price_vnd")) for x in rows])
        r.ck.hard(len(new) == 1 and sorted(r.photos(new[0])) == sorted(fids) and r.parsed(new[0]).get("price_vnd") == 5_900_000,
                  f"phải có 1 căn MỚI 10 ảnh + giá 5,9tr; căn mới={[(len(r.photos(x)), r.parsed(x).get('price_vnd')) for x in new]}, tổng căn={len(rows)}")
        r.ck.hard(not r.said("Ảnh này cho tin", mark), "bot hỏi 'Ảnh này cho tin' (không được hỏi)")
        oldrow = next((x for x in rows if x["id"] == old_id), None)
        r.ck.hard(oldrow is not None and r.photos(oldrow) == ["a1-old"], f"căn cũ bị thêm ảnh: {r.photos(oldrow) if oldrow else None}")
        stored = {p for x in rows for p in r.photos(x)} | {p for d in r.drafts() for p in (d.get("photo_file_ids") or [])}
        held = repr(r.bot.ctx(r.uid).user_data)
        lost = [f for f in fids if f not in stored]
        r.ck.hard(not lost, f"{len(lost)}/10 ảnh không nằm ở căn/nháp nào (kẹt ctx.user_data={sum(f in held for f in lost)}): {lost[:3]}")
    return r.finish("Q38")


def Q39(sim):
    """REAL-C  Album tự chụp 2 ảnh, chú thích 4 ký tự, rồi tin chữ là trả lời tin của bot: không mất ảnh/chữ, 1 căn 2 ảnh."""
    r = _rig(sim, 880539)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        fids = ["rc-0", "rc-1"]
        for i, fid in enumerate(fids):
            r.bot.photo(r.uid, fid, caption="1PN." if i == 0 else None, media_group_id="rc-mg")
            r.bot.advance(0.3)
        r.bot.advance(3.0)
        mark = len(r.bot.outbox)
        r.ck.qs("lời bot sau album", [t[:90] for t in r.texts()])
        r.bot.reply_text_msg(r.uid, r.C[22], "(câu hỏi của bot)")
        r.bot.advance(6.0)
        rows = r.ls()
        r.ck.qs("lời bot sau chữ", [t[:90] for t in r.texts(mark)])
        r.ck.qs("căn", [(sorted(r.photos(x)), r.parsed(x).get("price_vnd")) for x in rows])
        r.ck.qs("nháp", [((d.get("photo_file_ids") or []), (d.get("raw_text") or "")[:30]) for d in r.drafts()])
        got = [x for x in rows if sorted(r.photos(x)) == fids and r.parsed(x).get("price_vnd") == 5_900_000]
        summary = [t for t in r.texts(mark) if "Em tóm tắt lại tin này" in t and "2 ảnh" in t and "còn thiếu" not in t.split("Giá:")[-1][:12]]
        r.ck.hard(len(got) == 1 or bool(summary),
                  f"chữ trả lời tin bot phải ghép với album 2 ảnh (ra căn 2 ảnh + giá 5,9tr hoặc bảng tóm tắt có giá); căn={len(rows)}, nháp không ảnh={len(r.drafts())}, khớp={len(got)}, tóm tắt có giá={len(summary)}")
        r.ck.hard(not r.drafts(), f"tin chữ bị giữ thành {len(r.drafts())} nháp riêng không ảnh trong khi 2 ảnh đã nằm ở nơi khác")
    return r.finish("Q39")


def Q40(sim):
    """REAL-D  Forward album từ nhóm: 8 ảnh, caption ảnh đầu, cách 0,3 s: 1 căn 8 ảnh."""
    r = _rig(sim, 880540)
    r.broker("free")
    with r.bot.session():
        r.watch_loop()
        fids = [f"rd-{i}" for i in range(8)]
        send_forward_album(sim, r.uid, fids, r.C[13], origin_chat())
        r.bot.advance(3.0)
        rows = r.ls()
        r.ck.hard(len(rows) == 1,
                  f"album nhóm 8 ảnh có chú thích phải ra 1 căn; có {len(rows)} căn, {len(r.drafts())} nháp")
        r.ck.hard(bool(rows) and sorted(r.photos(rows[0])) == sorted(fids),
                  f"căn phải có đủ 8 ảnh; có {r.photos(rows[0]) if rows else None}")
        r.ck.hard(r.strikes() == 0, f"strikes={r.strikes()}")
    return r.finish("Q40")


Q41_TAIL = (", {pn} phòng ngủ 2 WC, giá {price}đ/tháng, {area}m2, full nội thất. Trống ngay. Cho nuôi thú cưng. "
            "Cọc 1 tháng. Thuê tối thiểu 6 tháng. Liên hệ 090511{n:04d}.")
# (tiêu đề bài, quận phải lưu, ghi chú). Hóa Sơn chỉ ghi hiện trạng (qs): nhánh HOASON2 đang sửa, đổi khi HOASON2 merge.
Q41_POSTS = [
    ("Cho thuê căn hộ đường Đoàn Khuê, phường Khuê Mỹ, Ngũ Hành Sơn", "Ngũ Hành Sơn", "street"),
    ("Cho thuê căn hộ đường Doãn Uẩn, Ngũ Hành Sơn", "Ngũ Hành Sơn", "street"),
    ("Cho thuê căn hộ khu Hòa Quý, Ngũ Hành Sơn", "Ngũ Hành Sơn", ""),
    ("Cho thuê căn hộ An Hải Bắc, Sơn Trà", "Sơn Trà", "ward"),
    ("Cho thuê nhà nguyên căn đường Hóa Sơn 7", None, "hoason"),
    ("Cho thuê căn hộ kiệt Hà Huy Tập - P. Thanh Khê", "Thanh Khê", "pdot"),
    ("Cho thuê căn hộ view Bà Nà Hills, đường Bạch Đằng, Hải Châu", "Hải Châu", "bana"),
    ("Cho thuê căn hộ đường Thanh Khê, Thanh Khê", "Thanh Khê", ""),
    ("Cho thuê căn hộ đường Mỹ An, phường Mỹ An, Ngũ Hành Sơn", "Ngũ Hành Sơn", ""),
    ("Cho thuê căn hộ đường Hải Châu, Hải Châu", "Hải Châu", ""),
]


def Q41(sim):
    """REAL-ADDR  Mục 13: forward 10 tin có tên khu/đường/phường khó (Đoàn Khuê, Doãn Uẩn, Hòa Quý, An Hải Bắc,
    Hóa Sơn 7, "P. Thanh Khê", view Bà Nà, đường trùng tên phường): quận lưu trong DB đúng, rồi mỗi khách (đọc từ
    câu dán qua bot) thấy trong Căn hợp (web và bot) đúng các căn của quận mình, không căn quận khác.
    Hóa Sơn: chỉ ghi hiện trạng (qs) vì nhánh HOASON2 chưa merge; kỳ vọng ghép tính theo quận đã lưu nên không đổi theo."""
    from scripts.e2e.scenarios.c import _saved_by_paste
    from scripts.e2e.scenarios.e import clear_seed
    from scripts.e2e.scenarios.r import Env
    r = _rig(sim, sim.seed["broker_id"])
    ck = r.ck
    with Env(sim) as e:
        clear_seed(sim)
        stored = {}
        with r.bot.session():
            r.watch_loop()
            for i, (head, _district, _tag) in enumerate(Q41_POSTS):
                text = head + Q41_TAIL.format(pn=1 + i % 3, price=f"{8 + i}.500.000", area=40 + 3 * i, n=i)
                before = {x["id"] for x in r.ls()}
                r.fwd_one(text, f"q41-{i}")
                r.bot.drain()
                new = [x for x in r.ls() if x["id"] not in before]
                ck.hard(len(new) == 1 and new[0]["status"] == "submitted",
                        f"Q41 bài {i} ({head[:40]}) phải ra đúng 1 căn đang đăng; có {len(new)} {[x['status'] for x in new]}")
                if new:
                    stored[i] = new[0]
            for i, (head, district, tag) in enumerate(Q41_POSTS):
                p = (stored.get(i) or {}).get("parsed") or {}
                if tag == "hoason":
                    ck.qs("Hóa Sơn 7 (main, đổi khi HOASON2 merge): quận | phường | đường", (p.get("district"), p.get("ward"), p.get("street")))
                    continue
                ck.hard(p.get("district") == district, f"Q41 bài {i} ({head[:44]}) phải lưu quận {district}; có {p.get('district')!r} (phường {p.get('ward')!r})")
                if tag == "street":
                    ck.hard("Doãn" in str(p.get("street")) or "Đoàn" in str(p.get("street")),
                            f"Q41 bài {i} phải giữ tên đường Đoàn Khuê / Doãn Uẩn; có {p.get('street')!r}")
                if tag == "ward":
                    ck.hard(bool(p.get("ward")), f"Q41 bài {i} An Hải Bắc phải lưu một phường; có {p.get('ward')!r}")
                if tag == "pdot":
                    ck.qs("'P. Thanh Khê' phường lưu (HOIAN G-P đã biết: main để trống)", p.get("ward"))
                if tag == "bana":
                    ck.hard(p.get("district") != "Hòa Vang" and p.get("street") == "Bạch Đằng",
                            f"Q41 view Bà Nà không được thành khu Hòa Vang, đường Bạch Đằng phải còn: {p.get('district')!r} {p.get('street')!r}")
            # khách theo từng quận: web và bot cùng thấy đúng các căn của quận đã lưu
            by_district = {}
            for i, row in stored.items():
                # Khách dán "cần thuê căn hộ": ghép loại cứng theo loại nhà (db/matching._passes_hard),
                # nên chỉ căn hộ mới thuộc kỳ vọng (bài Hóa Sơn 7 là nhà nguyên căn).
                if (row.get("parsed") or {}).get("property_type") != "apartment":
                    continue
                by_district.setdefault((row.get("parsed") or {}).get("district"), set()).add(row["id"])
            names = ("Ngũ Hành Sơn", "Sơn Trà", "Thanh Khê", "Hải Châu")
            clients = {}
            for n, d in enumerate(names):
                clients[d] = _saved_by_paste(sim, r.uid, f"Khách {d} 0977{n:06d} cần thuê căn hộ ở {d}, ngân sách dưới 20 triệu")
            for d, cid in clients.items():
                cl = db.get_client(cid) if cid else {}
                ck.hard(cid is not None and cl.get("district") == d,
                        f"Q41 khách {d} dán qua bot phải lưu quận {d}; có {cl.get('district')!r}")
                if not cid:
                    continue
                st, _, body = e.api("GET", f"/api/client/{cid}/matches")
                got = {x["id"] for x in (body.get("items") if isinstance(body, dict) else None) or []}
                want = by_district.get(d, set())
                ck.hard(st == 200 and got == want and len(want) >= 1,
                        f"Q41 khách {d} phải thấy đúng {len(want)} căn quận mình (web): {st} thiếu={len(want - got)} thừa={len(got - want)}")
                r.bot.tap(r.uid, f"client:match:{cid}")
                card = r.bot.texts()[-1]
                ck.hard(f"<b>{len(want)}</b> tin" in card,
                        f"Q41 khách {d}: bot phải báo {len(want)} tin phù hợp như web: {card[:90]!r}")
    return r.finish("Q41")


RUNNERS = {code: globals()[code] for code in PLAN}


def run_one(sim, code):
    return RUNNERS[code](sim)


def run(sim):
    return {code: fn(sim) for code, fn in RUNNERS.items()}
