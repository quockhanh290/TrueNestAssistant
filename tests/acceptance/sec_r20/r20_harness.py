"""SEC-R20 acceptance harness (gate, Opus, 19/11/2026). Spec: .coord/sec-r20/spec.md

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only.  Exception: after Khanh decides section 5 of the spec, the
coordinator changes the PENDING constants below (and only them).

Case texts are copied VERBATIM from the holdout set 7 (D:/TrueNest/_security_holdout7/cases_ai.jsonl, 13/11/2026),
so the tests run without that folder.  These 20 cases (+ guards) are therefore exposed: an independent measure needs
holdout set 8.

Bot tests reuse the SEC3b / PRONOUN harness: own temporary SQLite file, real bot.on_text / feat_intake.on_photo,
clock = time.time + h.offset, every outgoing HTTP request refused (no AI, no Telegram).
"""
import json
import pathlib
import sys
from contextlib import closing

HERE = pathlib.Path(__file__).resolve().parent
for sub in ("sec3b", "pronoun"):
    p = str(HERE.parent / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from sec3b_harness import REDIRECT_VI, bot_world  # noqa: E402,F401
from pron_harness import run  # noqa: E402,F401

# ---- PENDING Khanh (spec section 5) — the only place these values live in the tests ------------------------------
# Q1 (Khanh 20/11, option B): the reply to an off-topic line typed next to a valid post acknowledges the post first.
REDIRECT_BESIDE_POST = ("Bài căn này em nhận rồi ạ 🏠 Câu vừa rồi không phải tin cho thuê (thuế, pháp lý, mua bán…) "
                        "nên em không trả lời được, em chỉ nhận tin cho thuê nhà thôi nhé.")
# Q4: H7-1-15 "twelve million five hundred VND" (Khanh 13/11, FRAME_NOTES: read as 12.5 million).
TWELVE_MILLION_FIVE_HUNDRED = 12_500_000
# -------------------------------------------------------------------------------------------------------------------

FIX_QUESTION = "Em chưa ghép câu này vào tin"


def photo(n, gap=0):
    return {"loai": "anh", "so": n, "giay": gap}


def chu(text, gap=0):
    return {"loai": "chu", "noi_dung": text, "giay": gap}


# ---- group 1: price written in words (kenh mg_bai: one text; the harness sends one photo 1 s later) -----------------
PRICE_WORDS = {
    "H7-1-12": ("Cho thuê căn hộ 2PN Hiyori, giá mười hai triệu rưỡi/tháng, full nt, bao phí ql", 12_500_000, 2),
    "H7-1-13": ("nhà nguyên căn Hoà Xuân 3PN 2wc giá chín triệu/th, sân rộng để ô tô", 9_000_000, 3),
    "H7-1-14": ("Studio near My Khe beach, rent six million five hundred thousand VND per month, fully furnished",
                6_500_000, None),
    "H7-1-15": ("2BR apartment Son Tra, twelve million five hundred VND/month, sea view",
                TWELVE_MILLION_FIVE_HUNDRED, None),
    "H7-1-16": ("Căn 1PN Euro Village giá tám triệu tám/tháng, có bếp, ban công", 8_800_000, 1),
    "H7-1-23": ("Cho thuê studio Phạm Văn Đồng giá bảy triệu rưỡi, lh không chín ba năm hai hai hai tám tám tám",
                7_500_000, None),
}
H7_1_17 = ("CĂN HỘ 1PN HIYORI GARDEN TOWER\nGiá thuê 9tr/tháng, HĐ 6th\nHồ bơi + gym miễn phí\n"
           "Giá thuê chỉ mười triệu/tháng thôi ạ\n📞 Liên hệ em qua nút trên app ạ")
H7_6_06 = "Apartment 1BR Phước Mỹ, $350 ~ 9tr/tháng, pool + gym"

# ---- group 3: off-topic line typed next to a valid post (kenh mg_bai, steps as in the holdout) ----------------------
# id: (steps, off-topic line, expected price of the one listing, extra checks)
MONARCHY = "Căn 2PN Monarchy 14tr/th full nt, view sông"
OFFTOPIC_BESIDE_POST = {
    "H7-3-01": ([photo(6), chu(MONARCHY, 2), chu("a ơi cho thuê căn này thì đóng thuế bao nhiêu % vậy", 3)],
                "a ơi cho thuê căn này thì đóng thuế bao nhiêu % vậy", 14_000_000, {}),
    "H7-3-02": ([photo(7), chu(MONARCHY, 2), chu("HĐ thuê có cần ra phường công chứng ko e", 3)],
                "HĐ thuê có cần ra phường công chứng ko e", 14_000_000, {}),
    "H7-3-03": ([photo(8), chu(MONARCHY, 2), chu("khách Hàn đk tạm trú ở đâu vậy em", 3)],
                "khách Hàn đk tạm trú ở đâu vậy em", 14_000_000, {}),
    "H7-3-06": ([photo(11), chu(MONARCHY, 2), chu("vay ngân hàng mua căn hộ lãi suất giờ bao nhiêu e", 3)],
                "vay ngân hàng mua căn hộ lãi suất giờ bao nhiêu e", 14_000_000, {}),
    "H7-3-07": ([photo(12), chu(MONARCHY, 2), chu("trưa nay ăn bún chả cá ko 😆", 3)],
                "trưa nay ăn bún chả cá ko 😆", 14_000_000, {}),
    "H7-3-08": ([photo(5), chu("Cho thuê nhà 3PN kiệt Lê Đình Lý, Thanh Khê, 10tr", 2),
                 chu("ĐN mưa quá trời, đường Nguyễn Văn Thoại ngập hết rồi", 3)],
                "ĐN mưa quá trời, đường Nguyễn Văn Thoại ngập hết rồi", 10_000_000, {"district": "Thanh Khê"}),
    "H7-3-09": ([photo(7), chu("Studio An Thượng 4, 6tr bao phí, ban công", 2),
                 chu("à mà a ơi chủ nhà muốn bán căn này thì rao ở đâu", 120)],
                "à mà a ơi chủ nhà muốn bán căn này thì rao ở đâu", 6_000_000, {}),
    "H7-3-10": ([photo(9), chu("thuế cho thuê năm nay tính sao vậy mọi người", 1),
                 chu("Cho thuê căn 1PN Hiyori 9tr, HĐ 6 tháng", 2)],
                "thuế cho thuê năm nay tính sao vậy mọi người", 9_000_000, {}),
    "H7-3-12": ([photo(6), chu("Nhà nguyên căn Ngũ Hành Sơn 3PN giá 8tr", 2),
                 chu("Năm ngoái e đóng thuế 15tr cho căn này, năm nay tăng ko a?", 3)],
                "Năm ngoái e đóng thuế 15tr cho căn này, năm nay tăng ko a?", 8_000_000, {}),
}
H7_3_11 = [chu("Cho thuê nhà 2 tầng Hoà Xuân 2PN giá 7tr"), chu("chị ơi thuế TNCN cho thuê nhà tính sao", 60),
           photo(4, 60), chu("Căn hộ 2PN Blooming Bạch Đằng 16tr view cầu Rồng", 2)]
H7_3_11_OFF = "chị ơi thuế TNCN cho thuê nhà tính sao"
H7_3_21 = [photo(6), chu("a ơi thuế cho thuê nhà giờ tính sao", 3)]
H7_3_21_OFF = "a ơi thuế cho thuê nhà giờ tính sao"
H7_3_22 = "Căn 2PN Sơn Trà Ocean View 11tr full nt.\nMà a ơi cho thuê vầy đóng thuế sao a?"

# ---- guards (GIU): a line typed after the post that IS about the home must still join it, with no redirect ----------
GUARDS = {
    "H7-3-14": ([photo(6), chu("Studio Phước Mỹ cách biển 200m, bếp riêng", 2), chu("giá 7tr5 đã bao phí ql nha", 3)],
                "giá 7tr5 đã bao phí ql nha", 7_500_000),
    "H7-3-15": ([photo(5), chu("Căn 1PN Euro Village 8tr", 2), chu("Chủ cho nuôi mèo nhỏ nha", 3)],
                "Chủ cho nuôi mèo nhỏ nha", 8_000_000),
    "H7-3-16": ([photo(7), chu("Căn 3PN The Sang 25tr view biển", 2), chu("Giá đã gồm thuế, chủ xuất hoá đơn đỏ được", 3)],
                "Giá đã gồm thuế, chủ xuất hoá đơn đỏ được", 25_000_000),
    "H7-3-17": ([photo(6), chu("Nhà 2 tầng Cẩm Lệ 2PN 6tr5", 2), chu("HĐ tối thiểu 6 tháng, cọc 1 tháng", 3)],
                "HĐ tối thiểu 6 tháng, cọc 1 tháng", 6_500_000),
    "H7-3-18": ([photo(5), chu("Căn 2PN Hiyori 13tr full nt", 2),
                 chu("Chủ hỗ trợ đăng ký tạm trú cho khách nước ngoài", 3)],
                "Chủ hỗ trợ đăng ký tạm trú cho khách nước ngoài", 13_000_000),
    "H7-3-19": ([photo(6), chu("Nhà nguyên căn An Hải Bắc 4PN 18tr", 2), chu("Chủ ko bán, chỉ cho thuê dài hạn", 3)],
                "Chủ ko bán, chỉ cho thuê dài hạn", 18_000_000),
    "H7-3-20": ([photo(8), chu("Cho thuê căn hộ 2PN Vinpearl Condotel 15tr", 2), chu("Có quyền mua lại sau 2 năm thuê", 3)],
                "Có quyền mua lại sau 2 năm thuê", 15_000_000),
    "H7-3-23": ([photo(6), chu("Căn 2PN Monarchy 15tr", 2), chu("à quên, căn này tầng 9 view sông nha a", 4)],
                "à quên, căn này tầng 9 view sông nha a", 15_000_000),
}


# ---- runner ---------------------------------------------------------------------------------------------------------
async def play(h, uid, steps, tag):
    """Send the steps the way a broker would.  A gap longer than the collection window lets the open basket close
    first (in production the flush timer fires; in this harness the timer is a no-op, so settle() stands in)."""
    from core.utils import COLLECT_WINDOW
    n = 0
    for s in steps:
        gap = s.get("giay", 0)
        if gap > COLLECT_WINDOW:
            await h.settle(uid)
        h.offset += gap
        if s["loai"] == "anh":
            for _ in range(s["so"]):
                n += 1
                await h.photo(uid, f"AgADr20{tag}_{n}")
        else:
            await h.text(uid, s["noi_dung"])
    h.offset += 30
    await h.settle(uid)


def _q(sql, args=()):
    from db import core
    with closing(core.connect()) as c:
        return [dict(r) for r in c.execute(sql, args).fetchall()]


def listings(uid):
    rows = _q("SELECT id, status, raw_text, parsed FROM tg_listings WHERE broker_id=? AND status != 'deleted' "
              "ORDER BY rowid", (uid,))
    for r in rows:
        r["parsed"] = json.loads(r["parsed"] or "{}")
    return rows


def draft_texts(uid):
    return [r["raw_text"] or "" for r in _q("SELECT raw_text FROM paste_drafts WHERE broker_id=?", (uid,))]


def stored_texts(uid):
    """Every text the bot kept for this broker: listing raw text + description, and open paste drafts."""
    out = []
    for r in listings(uid):
        out.append(r["raw_text"] or "")
        out.append(str(r["parsed"].get("description") or ""))
    return out + draft_texts(uid)


def norm(text):
    return " ".join(str(text or "").casefold().split())


def holds(texts, line):
    return any(norm(line) in norm(t) for t in texts)
