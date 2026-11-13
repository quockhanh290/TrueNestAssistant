"""Phép kiểm E2E cho 5 kịch bản forward rủi ro cao nhất (Sonnet viết, Codex chỉ dựng hạ tầng).

Chạy:  python .coord/fwdfix/sim/checks.py [FW1 FW2 ...]
Chỉ dùng DB trong C:\\tmp\\e2e_run (runner.safety_check). Không gọi mạng (LISTING_AI=0).
Không sửa scripts/e2e. Phần "dựng" nằm ngay đây (Rig) vì BotLayer chưa có:
  - forward_origin thật (MessageOriginChannel) cho text và ảnh,
  - một vòng asyncio chung để tác vụ gom album (MEDIA_GROUP_WINDOW) chạy được.
Khi Codex đưa hai thứ đó vào fake_telegram.py thì thay Rig bằng BotLayer.fwd_* (xem plan.md mục B).

Mỗi phép kiểm trả danh sách bước (tên, đạt?, thực tế). Một bước ĐỎ có nghĩa sản phẩm lệch
đặc tả; ngoại lệ của chính hạ tầng được gắn nhãn HẠ_TẦNG, không tính đạt.
"""
import asyncio
import datetime
import json
import os
import sys
import traceback
from pathlib import Path

ROOT = Path(r"D:\TrueNest\TrueNestAssistant")
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
os.environ["LISTING_AI"] = "0"          # luật phân tích, không gọi mô hình

CORPUS = {o["n"]: o["text"] for o in json.load(open(HERE / "corpus.json", encoding="utf-8"))}
SAVE_LABEL = "✅ Đúng rồi, lưu tin"   # đo 30/10 từ tóm tắt xác nhận
NOT_RENTAL = 9          # bán xe máy lẫn trong kho RID
ALBUM_WINDOW = 0.05     # thay cho MEDIA_GROUP_WINDOW = 2 giây


# --------------------------------------------------------------------------- dựng
class Rig:
    """Một Simulation + vòng asyncio chung + gửi tin forward thật hình dạng PTB 21.6."""

    def __init__(self):
        from scripts.e2e import runner
        runner.safety_check()
        self.sim = runner.Simulation()
        import feat_intake
        self._old_window = feat_intake.MEDIA_GROUP_WINDOW
        feat_intake.MEDIA_GROUP_WINDOW = ALBUM_WINDOW
        import random
        self._uniform = random.uniform
        random.uniform = lambda a, b: 0.0    # _process_buffer ngủ 1-1.5 giây giả vờ gõ; bỏ để chạy nhanh
        self.bot = self.sim.bot

    def close(self):
        import feat_intake
        feat_intake.MEDIA_GROUP_WINDOW = self._old_window
        import random
        random.uniform = self._uniform

    @staticmethod
    def channel(title="Kênh Cho Thuê Đà Nẵng", msg_id=7):
        from telegram import Chat, MessageOriginChannel
        now = datetime.datetime.now(datetime.timezone.utc)
        return MessageOriginChannel(now, Chat(-1001234567, "channel", title=title), msg_id)

    def _msg(self, uid, text=None, caption=None, photo=None, mg=None, origin=None):
        from scripts.e2e.fake_telegram import FakeMessage, FakeChat, FakeUser
        photos = [type("Photo", (), {"file_id": photo})()] if photo else []
        msg = FakeMessage(self.bot, FakeChat(uid), FakeUser(uid), text=text,
                          photo=photos, media_group_id=mg, caption=caption)
        msg.forward_origin = origin      # PTB 21.6 chỉ có forward_origin; các trường cũ vắng
        from scripts.e2e.fake_telegram import MessageUpdate
        return MessageUpdate(msg)

    async def fwd_text(self, uid, text, origin=None):
        import bot
        self.bot.typed.append((uid, text))
        await bot.on_text(self._msg(uid, text=text, origin=origin or self.channel()),
                          self.bot.ctx(uid))

    async def fwd_photo(self, uid, file_id, caption=None, mg=None, origin=None):
        import feat_intake
        await feat_intake.on_photo(
            self._msg(uid, photo=file_id, caption=caption, mg=mg, origin=origin or self.channel()),
            self.bot.ctx(uid))

    async def tap_label(self, uid, label):
        """Bản async của BotLayer.tap_label (bản gốc dùng asyncio.run nên không gọi được trong vòng chung)."""
        import bot
        for item in reversed(self.bot.outbox):
            for row in getattr(item.get("markup"), "inline_keyboard", None) or []:
                for b in row:
                    if b.text == label:
                        self.bot.taps.append((uid, b.callback_data))
                        await bot.on_callback(self.bot.callback(uid, b.callback_data), self.bot.ctx(uid))
                        return True
        return False

    def labels(self):
        return [b.text for it in self.bot.outbox
                for row in (getattr(it.get("markup"), "inline_keyboard", None) or []) for b in row]

    async def settle(self, seconds=0.4):
        await asyncio.sleep(seconds)     # để tác vụ gom album và _flush_after chạy

    def run(self, coro_fn):
        return asyncio.run(coro_fn())

    # ---- đo
    def listings(self, uid):
        import db
        return db.list_broker_listings(uid, limit=100)

    def drafts(self, uid):
        import db
        return db.list_paste_drafts(uid)

    def texts(self):
        return self.bot.texts()

    def strikes(self, uid):
        import db
        return db.get_spam_status(uid).get("strikes", 0)


def make_broker(uid, tier):
    import db
    db.get_or_create_broker(uid, f"sim-{uid}", f"Sim {uid}")
    db.update_broker(uid, tier=tier, pronoun="anh")
    db.set_broker_phone(uid, "0900000001")


def photos_of(listing):
    for key in ("photo_file_ids", "photos"):
        value = listing.get(key)
        if isinstance(value, str):
            try:
                value = json.loads(value)
            except ValueError:
                value = None
        if value:
            return list(value)
    return []


class Steps(list):
    def ok(self, name, cond, actual):
        self.append((name, bool(cond), actual))


# --------------------------------------------------------------------------- 5 phép kiểm
def fw1_album_with_caption(rig):
    """FW1  Forward album 4 ảnh + chú thích từ channel -> đúng 1 căn, đủ 4 ảnh, 1 lần tính hạn mức.
    Nguồn: feat_intake._flush_media_group (album forward xử lý ngay), listing_rules.listing_rate_limit_attempt
    (album_key = media_group_id: cả album chỉ một lượt)."""
    uid = 880101
    make_broker(uid, "free")
    s = Steps()

    async def go():
        for i in range(1, 5):
            await rig.fwd_photo(uid, f"fw1-p{i}", caption=CORPUS[3] if i == 1 else None, mg="album-A")
        await rig.settle()
    rig.run(go)
    ls = rig.listings(uid)
    s.ok("1 căn được tạo", len(ls) == 1, f"{len(ls)} căn, {len(rig.drafts(uid))} nháp chờ ảnh")
    if ls:
        s.ok("đủ 4 ảnh trong album", len(photos_of(ls[0])) == 4, photos_of(ls[0]))
        s.ok("giá 7.000.000 từ chú thích", (ls[0].get("parsed") or {}).get("price_vnd") == 7_000_000,
             (ls[0].get("parsed") or {}).get("price_vnd"))
    s.ok("không phạt hạn mức", rig.strikes(uid) == 0, rig.strikes(uid))
    s.ok("tóm tắt nêu nguồn forward", any("Kênh Cho Thuê Đà Nẵng" in t for t in rig.texts()),
         rig.texts()[-3:])
    s.ok("không còn nháp chờ ảnh mồ côi", len(rig.drafts(uid)) == 0, len(rig.drafts(uid)))
    return s


def fw2_text_then_photo(rig):
    """FW2  Forward chữ rồi forward 1 ảnh (hai tin, cùng channel) -> ghép thành 1 căn, không mồ côi.
    Nguồn: docs/design/paste-no-photo-2026-10-21.md mục 4.5 (ảnh tới ghép với nháp chờ ảnh);
    chủ dự án 19/10: không ảnh thì không lưu căn."""
    uid = 880102
    make_broker(uid, "free")
    s = Steps()

    async def go():
        await rig.fwd_text(uid, CORPUS[22])
        await rig.settle(0.2)
        s.ok("sau tin chữ: chưa tạo căn", len(rig.listings(uid)) == 0, len(rig.listings(uid)))
        s.ok("sau tin chữ: bài được giữ (nháp chờ ảnh)", len(rig.drafts(uid)) == 1, len(rig.drafts(uid)))
        await rig.fwd_photo(uid, "fw2-p1")
        await rig.settle(0.6)
    rig.run(go)
    ls = rig.listings(uid)
    s.ok("kết quả đúng 1 căn", len(ls) == 1, f"{len(ls)} căn")
    if ls:
        s.ok("căn có ảnh", len(photos_of(ls[0])) == 1, photos_of(ls[0]))
        s.ok("căn mang giá 5tr9 của bài forward", (ls[0].get("parsed") or {}).get("price_vnd") == 5_900_000,
             (ls[0].get("parsed") or {}).get("price_vnd"))
    s.ok("nháp chờ ảnh đã dùng hết", len(rig.drafts(uid)) == 0, f"{len(rig.drafts(uid))} nháp còn")
    s.ok("không hỏi 'ghép vào bài nào' khi chỉ có 1 nháp",
         not any("ghép ảnh này vào bài nào" in t for t in rig.texts()), rig.texts()[-3:])
    return s


def fw3_forward_not_a_rental(rig):
    """FW3  Forward bài không phải cho thuê (bán xe máy, corpus #9) -> không tạo căn, không giữ nháp.
    Nguồn: đường dán tay có kiểm 'liên quan thuê' trước khi tạo bộ đệm (bot.py on_text, bước 2);
    CHƯA có quyết định riêng cho forward -> phép kiểm này nhãn 'thiếu quyết định'."""
    uid = 880103
    make_broker(uid, "free")
    s = Steps()

    async def go():
        await rig.fwd_photo(uid, "fw3-p1", caption=CORPUS[NOT_RENTAL], origin=rig.channel("Kênh Chợ Xe"))
        await rig.settle(0.4)
    rig.run(go)
    ls = rig.listings(uid)
    s.ok("không tạo căn từ bài bán xe", len(ls) == 0, f"{len(ls)} căn: " + "; ".join(
        (l.get("raw_text") or "")[:40] for l in ls))
    s.ok("không giữ nháp", len(rig.drafts(uid)) == 0, len(rig.drafts(uid)))
    s.ok("bot nói rõ đây không phải bài cho thuê (và không đưa tóm tắt xác nhận)",
         any("không phải" in t.lower() for t in rig.texts())
         and not any("Đúng hết chưa" in t for t in rig.texts()), rig.texts()[-2:])
    return s


def fw4_free_hourly_limit(rig):
    """FW4  Người mới gói Free forward dồn: 10 căn đầu lưu, album 3 ảnh thứ 11 bị từ chối đúng 1 cảnh báo.
    Nguồn: config.RATE_LIMITS_PER_HOUR free=10; listing_rate_limit_attempt (album_key: một album một lần phạt,
    'Đây là cảnh báo 1/3'); project-tier-decisions-30-10 (Free giữ 10/giờ ở đường nhập)."""
    uid = 880104
    make_broker(uid, "free")
    s = Steps()
    rentals = [n for n in sorted(CORPUS) if n != NOT_RENTAL and n >= 13][:10]

    async def go():
        for i, n in enumerate(rentals):
            await rig.fwd_photo(uid, f"fw4-s{i}", caption=CORPUS[n],
                                origin=rig.channel(msg_id=100 + i))
            await rig.settle(0.1)
            # lưu xong căn đang xác nhận để các tin sau không bị xếp hàng
            if not await rig.tap_label(uid, SAVE_LABEL):
                s.ok(f"HẠ_TẦNG: không thấy nút lưu ở căn {i+1}", False, rig.labels()[-6:])
                return
        before = len(rig.listings(uid))
        s.ok("10 căn đầu đã vào DB", before == 10, before)
        for k in range(1, 4):
            await rig.fwd_photo(uid, f"fw4-x{k}", caption=CORPUS[13] if k == 1 else None, mg="album-B")
        await rig.settle(0.5)
    rig.run(go)
    ls = rig.listings(uid)
    s.ok("căn thứ 11 không được lưu", len(ls) == 10, len(ls))
    s.ok("đúng 1 cảnh báo cho cả album 3 ảnh", rig.strikes(uid) == 1, rig.strikes(uid))
    s.ok("tin từ chối nêu 'đã gửi đủ 10 tin'", any("đủ 10 tin" in t for t in rig.texts()), rig.texts()[-2:])
    return s


def fw5_interleaved_albums(rig):
    """FW5  Môi giới bận forward hai album xen kẽ (A1,B1,A2,B2) -> hai căn riêng, mỗi căn đúng 2 ảnh của nó.
    Nguồn: feat_intake._handle_album_photo (khoá theo media_group_id); chủ dự án 17/10: mỗi forward = một căn."""
    uid = 880105
    make_broker(uid, "premium")
    s = Steps()

    async def go():
        await rig.fwd_photo(uid, "A1", caption=CORPUS[15], mg="mgA", origin=rig.channel("Kênh A", 1))
        await rig.fwd_photo(uid, "B1", caption=CORPUS[20], mg="mgB", origin=rig.channel("Kênh B", 2))
        await rig.fwd_photo(uid, "A2", mg="mgA", origin=rig.channel("Kênh A", 1))
        await rig.fwd_photo(uid, "B2", mg="mgB", origin=rig.channel("Kênh B", 2))
        await rig.settle(0.6)
    rig.run(go)
    ls = rig.listings(uid)
    s.ok("hai căn", len(ls) == 2, f"{len(ls)} căn")
    sets = sorted(sorted(photos_of(l)) for l in ls)
    s.ok("ảnh không lẫn giữa hai album", sets == [["A1", "A2"], ["B1", "B2"]], sets)
    return s


CHECKS = {"FW1": fw1_album_with_caption, "FW2": fw2_text_then_photo, "FW3": fw3_forward_not_a_rental,
          "FW4": fw4_free_hourly_limit, "FW5": fw5_interleaved_albums}


def main(argv):
    wanted = argv or list(CHECKS)
    bad = 0
    for code in wanted:
        rig = Rig()
        try:
            steps = CHECKS[code](rig)
            tag = "ĐẠT" if all(ok for _, ok, _ in steps) else "ĐỎ"
        except Exception:                                    # lỗi của hạ tầng hoặc mã sản phẩm văng
            steps, tag = [("HẠ_TẦNG ngoại lệ", False, traceback.format_exc()[-600:])], "HẠ_TẦNG"
        finally:
            rig.close()
        bad += tag != "ĐẠT"
        print(f"[{tag}] {code} {CHECKS[code].__doc__.splitlines()[0]}")
        for name, ok, actual in steps:
            print(f"    {'ok ' if ok else 'ĐỎ '} {name} | thực tế: {actual}")
    print(f"tổng: {len(wanted)} phép, không đạt {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
