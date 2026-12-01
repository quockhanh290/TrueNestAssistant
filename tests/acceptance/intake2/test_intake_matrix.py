"""INTAKE matrix: one table of (state x input x time), one engine, every cell through the real handlers.

The table below is the only place expectations live; .coord/intake2/matrix/matrix.md is printed from it:
    python test_intake_matrix.py --dump-md <matrix.md> [--results <log.jsonl>]
Place next to test_intake2_r3.py, then:
    LISTING_AI=0 BOT_DB_PATH=<temp file> MATRIX_LOG=<log.jsonl> python -m pytest test_intake_matrix.py -k "<batch>"
Per rules G10-G12 no sentence is pinned: a cell checks records, photos, buttons and strike counts.
Since 1/11 every cell carries a result from the owner's seven rules, spec in .coord/intake2/matrix/spec_r4.md.
"""
import asyncio
import json
import logging
import os
import re
import sys
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from typing import Optional
from unittest.mock import patch

_HERE = Path(__file__).resolve().parent
DUMP = __name__ == "__main__" and "--dump-md" in sys.argv
if not DUMP:
    if str(_HERE) not in sys.path:
        sys.path.insert(0, str(_HERE))
    from test_intake2_r3 import R3, db, feat_intake, tf, MAX_PHOTOS, _buffers  # noqa: E402
    from listings import feat_listings  # noqa: E402
    from account import feat_premium  # noqa: E402

TEXT_A = "Cho thuê 2PN 12tr/tháng An Thượng liên hệ 0905123456"
TEXT_B = "Cho thuê 3PN 18tr/tháng Sơn Trà liên hệ 0905123457"
A_MARK, B_MARK = "0905123456", "0905123457"


def full(phone, place="Thanh Khê"):
    return f"Cho thuê 1PN 9tr/tháng {place} liên hệ {phone}"


def sale(phone):
    return f"Bán căn hộ 2PN Sơn Trà giá 2,9 tỷ, sổ hồng chính chủ. LH {phone}"


def renter(phone):
    return f"Em cần tìm căn hộ 2PN ở Sơn Trà, ngân sách 10-12tr, dọn vào đầu tháng sau. LH {phone}"


JUNK = "Thu mua laptop cũ giá cao, gọi ngay {} để được báo giá tốt nhất nhé"
JUNK_LONG = ("Vay tiền nhanh lãi thấp không cần thế chấp, giải ngân trong ngày, gọi ngay {} để được "
             "tư vấn miễn phí nhé, hỗ trợ toàn quốc, thủ tục đơn giản")


@dataclass
class In:
    title: str
    kind: str              # text | photo | album | cmd
    text: Optional[str] = None
    forward: bool = False
    cls: str = "plain"     # plain | full | sale | renter | junk
    mark: Optional[str] = None
    photos: tuple = ()


INPUTS = OrderedDict([
    ("t_corr", In("câu sửa ngắn", "text", "giá 13tr", mark="giá 13tr")),
    ("t_search", In("câu tìm kiếm ngắn", "text", "xem tin studio 7tr", mark="xem tin studio")),
    ("t_full", In("bài đầy đủ gõ tay", "text", full("0905123459"), cls="full", mark="0905123459")),
    ("t_sale", In("tin bán đầy đủ", "text", sale("0905111224"), cls="sale", mark="0905111224")),
    ("t_sale_short", In("tin bán ngắn", "text", "Bán nhà 3 tỷ", cls="sale", mark="Bán nhà 3 tỷ")),
    ("t_renter", In("tin cầu thuê", "text", renter("0905111222"), cls="renter", mark="0905111222")),
    ("t_junk", In("rác dài vừa có giá và số", "text", JUNK.format("0905123460"), cls="junk", mark="0905123460")),
    ("t_junk_long", In("rác dài", "text", JUNK_LONG.format("0905123461"), cls="junk", mark="0905123461")),
    ("t_junk_short", In("rác ngắn", "text", "alo em ơi", mark="alo em ơi")),
    ("t_nof", In("tin dài không đọc ra trường nào", "text",
                 "Mấy hôm nay trời mưa quá, mai mình đi cà phê nói chuyện nhé anh ơi", cls="junk", mark="trời mưa quá")),
    ("p_none", In("ảnh đơn không chú thích", "photo", photos=("x1",))),
    ("p_short", In("ảnh chú thích ngắn", "photo", "view biển đẹp nha", mark="view biển", photos=("x1",))),
    ("p_full", In("ảnh chú thích đầy đủ", "photo", full("0905123462"), cls="full", mark="0905123462", photos=("x1",))),
    ("p_sale", In("ảnh chú thích bán", "photo", sale("0905111225"), cls="sale", mark="0905111225", photos=("x1",))),
    ("p_renter", In("ảnh chú thích cầu thuê", "photo", renter("0905111226"), cls="renter", mark="0905111226",
                    photos=("x1",))),
    ("a_none", In("album không chú thích", "album", photos=("x1", "x2"))),
    ("a_short", In("album chú thích ngắn", "album", "view biển đẹp nha", mark="view biển", photos=("x1", "x2"))),
    ("a_full", In("album chú thích đầy đủ", "album", full("0905123463"), cls="full", mark="0905123463",
                  photos=("x1", "x2"))),
    ("a_sale", In("album chú thích bán", "album", sale("0905111227"), cls="sale", mark="0905111227",
                  photos=("x1", "x2"))),
    ("a_renter", In("album chú thích cầu thuê", "album", renter("0905111228"), cls="renter", mark="0905111228",
                    photos=("x1", "x2"))),
    ("f_text", In("forward chữ", "text", full("0905123464"), True, "full", "0905123464")),
    ("f_sale", In("forward chữ tin bán", "text", sale("0905111229"), True, "sale", "0905111229")),
    ("f_renter", In("forward chữ cầu thuê", "text", renter("0905111230"), True, "renter", "0905111230")),
    ("f_photo", In("forward ảnh không chú thích", "photo", forward=True, photos=("x1",))),
    ("f_photo_full", In("forward ảnh chú thích đầy đủ", "photo", full("0905123465"), True, "full", "0905123465",
                        ("x1",))),
    ("f_album", In("forward album không chú thích", "album", forward=True, photos=("x1", "x2"))),
    ("f_album_full", In("forward album chú thích đầy đủ", "album", full("0905123466"), True, "full", "0905123466",
                        ("x1", "x2"))),
    ("c_huy", In("lệnh /huy", "cmd", "/huy")),
    ("c_menu", In("lệnh khác (/menu)", "cmd", "/menu")),
])
PHONE_MARKS = [A_MARK, B_MARK] + [i.mark for i in INPUTS.values() if i.mark and i.mark[:4] == "0905"]
BASE = list(INPUTS)
T_HL = "Căn góc thoáng mát, gần chợ và trường học, nội thất mới tinh"
assert len(T_HL) >= 40
T_LL = "Căn này cho thuê 13tr/tháng nhé anh, nhờ anh sửa lại giúp em"
T39 = "Hôm nay trời đẹp quá anh ơi, đi cà phê."
T40 = "Hôm nay trời đẹp quá anh ơi, đi cà phê e"
assert len(T39) == 39 and len(T40) == 40
INPUTS.update([
    ("t_39", In("39 ký tự, không đọc ra trường", "text", T39, mark="trời đẹp quá")),
    ("t_40", In("40 ký tự, không đọc ra trường", "text", T40, cls="junk", mark="trời đẹp quá")),
    ("t_lc", In("câu sửa dài có trường", "text", "đổi giá thành 13tr và cọc 1 tháng giúp em nhé anh ơi cảm ơn",
                mark="đổi giá thành")),
    ("t_lp", In("câu sửa dài chỉ có số điện thoại", "text",
                "sđt mới của chủ nhà là 0905123499 nhé anh, nhờ anh sửa giúp em", mark="sđt mới")),
    ("t_a", In("gửi lại đúng bài A", "text", TEXT_A)),
    ("t_b", In("gửi lại đúng bài B", "text", TEXT_B)),
    ("t_big", In("trả lời giá vượt trần", "text", "300tr", mark="300tr")),
    ("t_hl", In("câu trả lời điểm nổi bật từ 40 ký tự", "text", T_HL, mark="trường học")),
    ("t_ll", In("câu sửa dài đọc ra listing", "text", T_LL, mark="nhờ anh sửa lại")),
])
# MATRIX_MUTATE 16/11: a real RID post (another home, full post) while a basket is open. Read from the RID
# corpus file, never retyped here.
_RID_ID = "rid:grp:28694532490200286"
_RID_FILE = _HERE.parent / "secfix" / "data" / "parsegold_posts.json"
T_RID = next(x["text"] for x in json.loads(_RID_FILE.read_text(encoding="utf-8")) if x["id"] == _RID_ID)
assert "FPT plaza" in T_RID and A_MARK not in T_RID
INPUTS.update([
    ("t_rid", In("bài RID thật của căn khác, gõ chữ", "text", T_RID, cls="full", mark="FPT plaza")),
    ("p_rid", In("bài RID thật của căn khác, chú thích ảnh", "photo", T_RID, cls="full", mark="FPT plaza",
                 photos=("x1",))),
])


@dataclass
class E:
    code: str
    src: str
    to: Optional[str] = None       # A, B or L: the post this input must land on
    allow: tuple = ()              # protected posts this input may change
    extra: tuple = ()              # photos that must end up with the input's record
    loss_ok: bool = False          # /huy may drop an open basket, it says so
    n: int = 1                     # rep cells: copies of the post that must exist
    stop: bool = False             # rule 6: the guided flow stops here, its answers must be in the DB
    answer: bool = False           # field stage, 1/11: the text is an answer, taken as the stage takes it


@dataclass
class NR:
    q: str


@dataclass
class IMP:
    why: str


SHOW = {
    "new": "thành tin hoặc nháp riêng, đúng chữ và đúng ảnh của nó", "to": "vào căn {to}",
    "join": "gộp vào bài {to}", "photo_wait": "giữ ảnh chờ chữ, không tạo tin",
    "ask": "hỏi một lần ảnh của bài nào", "ask_stray": "hỏi có phải ảnh của căn gần nhất",
    "ask_any": "hỏi một lần ảnh của bài nào", "refuse": "từ chối, không tạo gì, tính lỗi spam",
    "refuse0": "từ chối, không tạo gì, không tính lỗi spam", "suggest": "gợi ý thêm khách có nút, không tính lỗi",
    "search": "tìm kiếm, không tạo gì", "flow": "luồng đang mở trả lời, không tạo tin",
    "blocked": "báo đang bị khoá, không tạo gì", "limit": "báo hết hạn mức, không tạo gì",
    "cap": "báo đầy ảnh, căn giữ nguyên", "cmd": "lệnh chạy, có phản hồi, không mất bài",
    "receipt": "hỏi có phải biên lai", "guided_photo": "vào bước ảnh của luồng từng bước",
    "inv": "chỉ các bất biến chung", "rep": "còn đúng {n} bản, có phản hồi, không tính lỗi",
    "fixask": "chưa vào căn, không tạo gì, không tính lỗi, hỏi kèm nút đây là câu sửa",
    "hl": "nhận làm điểm nổi bật, không hiện nút câu sửa, không tính lỗi",
    "dupask": "đi màn hỏi trùng có sẵn, không tạo im lặng, không tính lỗi",
    "conflict": "hỏi Đổi/Giữ, chưa đổi trường trên căn {to}",
    "ask_pending": "hỏi ảnh vào căn/bài nào và giữ ảnh chờ lựa chọn",
    "latest": "vào ngay bài mới nhất {to}, không hỏi, không giữ im 5 phút",
}
JK = "luật 1 chốt 1/11: not_rental từ 40 ký tự, căn chờ hoặc giỏ mở"


def idle_row():
    m, o, d1, d7, k = "hành vi main", "đề thứ tự + cấm", "đề 2", "đề 7", "1/11 chủ dự án"
    r = OrderedDict()
    r["t_corr"] = E("refuse", "bot.py bước 5, hành vi main")
    r["t_search"] = E("search", "1/11: dưới 40 ký tự là tìm kiếm")
    r["t_full"] = E("new", "main: bài chưa ảnh thành nháp giữ")
    r["t_sale"] = E("refuse", d1 + ", " + d7)
    r["t_sale_short"] = E("refuse", d1 + ", " + d7)
    r["t_renter"] = E("suggest", d1 + ", " + d7)
    r["t_junk"] = E("refuse", "main: bot.py bước 5")
    r["t_junk_long"] = E("refuse", "main: bot.py bước 5")
    r["t_junk_short"] = E("refuse", "bot.py bước 5, hành vi main")
    r["p_none"] = E("photo_wait", m)
    r["p_short"] = E("new", "FWDFIX: ghi chú ngắn kèm ảnh vẫn thành nháp")
    r["p_full"] = E("new", m)
    r["p_sale"] = E("refuse", k + ": ảnh bị từ chối vẫn tính lỗi")
    r["p_renter"] = E("suggest", o)
    r["a_none"] = E("photo_wait", m)
    r["a_short"] = E("new", "FWDFIX")
    r["a_full"] = E("new", m)
    r["a_sale"] = E("refuse", k)
    r["a_renter"] = E("suggest", o)
    r["f_text"] = E("new", "main: forward chữ thành nháp giữ")
    r["f_sale"] = E("refuse0", "đề 8: forward không tính lỗi")
    r["f_renter"] = E("suggest", "đề 8")
    r["f_photo"] = E("photo_wait", "FWDFIX: không có căn gần đây thì giữ chờ chữ")
    r["f_photo_full"] = E("new", "main")
    r["f_album"] = E("photo_wait", "FWDFIX")
    r["f_album_full"] = E("new", "main")
    r["c_huy"] = E("cmd", "luật 4: trả lời một câu")
    r["c_menu"] = E("cmd", "đề bài: không bài nào mất im lặng")
    return r


def over(row, **kw):
    r = OrderedDict(row)
    r.update(kw)
    return r


def recent_row():
    fw = "FWDFIX: có căn dưới 2 giờ thì hỏi một lần"
    return over(idle_row(), p_none=E("ask_stray", "luật 2, FWDFIX"), p_short=E("ask_stray", "luật 2, FWDFIX"),
                p_full=E("new", "luật 2"), p_sale=E("refuse", "luật 2, 1/11"), p_renter=E("suggest", "luật 2"),
                f_photo=E("ask_stray", fw), f_album=E("ask_stray", fw))


def verdict_photos(a="đề 2, 6"):
    return dict(p_sale=E("refuse", a + ", 1/11"), p_renter=E("suggest", a),
                a_sale=E("refuse", a + ", 1/11"), a_renter=E("suggest", a))


def basket_text_row():
    j = "đề 6, vòng 3 mục 3: chú thích ngắn gộp"
    return over(idle_row(), t_junk=E("fixask", JK), p_none=E("join", "main: ảnh vào giỏ", to="A"),
                a_none=E("join", "main", to="A"),
                p_short=E("join", j, to="A"), a_short=E("join", j, to="A"),
                p_full=E("new", "vòng 3 mục 3"), a_full=E("new", "vòng 3 mục 3"), **verdict_photos(),
                f_photo=E("photo_wait", "luật 7"), f_album=E("photo_wait", "luật 7"),
                c_huy=E("cmd", "main: giỏ chữ giữ lại và báo"), c_menu=E("cmd", "main: giỏ chữ giữ lại và báo"))


def basket_full_row():
    j = "đề 5: chữ ngắn gộp giỏ"
    return over(basket_text_row(), t_corr=E("join", j, to="A"), t_search=E("join", j, to="A"),
                t_junk_short=E("join", j, to="A"),
                t_junk=E("fixask", JK),
                t_full=E("new", "đề 5"), t_sale=E("refuse", "đề 5"), t_sale_short=E("refuse", "đề 5"),
                t_renter=E("suggest", "đề 5"),
                c_huy=E("cmd", "main: /huy bỏ giỏ và báo", loss_ok=True),
                c_menu=E("cmd", "đề bài: không mất im lặng"))


def basket_photo_row():
    j = "main: chữ ghép với ảnh đang chờ"
    pa = ("pa",)
    return over(idle_row(), t_corr=E("new", j, extra=pa), t_search=E("search", "luật 5", extra=pa),
                t_junk=E("fixask", JK), t_junk_short=E("new", j, extra=pa), t_full=E("new", j, extra=pa),
                p_none=E("photo_wait", "main", extra=pa), a_none=E("photo_wait", "main", extra=pa),
                p_short=E("new", j, extra=pa), a_short=E("new", j, extra=pa),
                p_full=E("new", j, extra=pa), a_full=E("new", j, extra=pa), **verdict_photos(),
                f_text=E("new", "luật 7"), f_photo=E("photo_wait", "luật 7"), f_album=E("photo_wait", "luật 7"),
                c_huy=E("cmd", "main", loss_ok=True))


def summary_row():
    a = "đề 1"
    fw = "FWDFIX: ảnh forward không chú thích hỏi một lần"
    return OrderedDict([
        ("t_corr", E("to", a, to="A")), ("t_search", E("search", "luật 5")),
        ("t_full", E("new", a)), ("t_sale", E("refuse", a)), ("t_sale_short", E("refuse", a)),
        ("t_renter", E("suggest", a)),
        ("t_junk", E("fixask", JK)),
        ("t_junk_long", E("fixask", "BF2 Q5 2/11: not_rental từ 120 ký tự lúc căn chờ, không tính lỗi")),
        ("t_junk_short", E("flow", "đề 1: câu sửa không đổi gì")),
        ("p_none", E("to", "main, đề 2", to="A")), ("p_short", E("to", "đề 2 nhánh cuối", to="A")),
        ("p_full", E("new", "đề 2")), ("p_sale", E("refuse", "đề 2")), ("p_renter", E("suggest", "đề 2")),
        ("a_none", E("to", "main, đề 3", to="A")), ("a_short", E("to", "đề 3", to="A")),
        ("a_full", E("new", "đề 3")), ("a_sale", E("refuse", "đề 3")), ("a_renter", E("suggest", "đề 3")),
        ("f_text", E("new", "main")), ("f_sale", E("refuse0", "đề 8")), ("f_renter", E("suggest", "đề 8")),
        ("f_photo", E("ask_any", fw)), ("f_photo_full", E("new", "đề 8")),
        ("f_album", E("ask_any", fw)), ("f_album_full", E("new", "đề 8")),
        ("c_huy", E("cmd", "đề bài: có phản hồi, căn vẫn còn")), ("c_menu", E("cmd", "main: giữ tóm tắt")),
    ])


def summary_basket_row():
    j = "đề 4, vòng 3 mục 2: ảnh vào bài B"
    return over(summary_row(), p_none=E("join", j, to="B"), p_short=E("join", j, to="B"),
                a_none=E("join", j, to="B"), a_short=E("join", j, to="B"))


def asked_row():
    a = "đề 9"
    sf = summary_row()
    return over(recent_row(), t_corr=E("flow", a + ": câu trả lời ngắn", allow=("A",)),
                t_search=E("search", "luật 5"), t_full=E("new", a), t_sale=E("refuse", a),
                t_sale_short=E("refuse", a), t_renter=E("suggest", a),
                t_junk=E("flow", "đề 9: câu trả lời, không phải bài; căn không đổi"),
                t_junk_long=E("refuse", "đề thứ tự"), t_junk_short=E("flow", a),
                p_full=E("new", a + ": ảnh chú thích đầy đủ"), a_full=E("new", a),
                p_sale=E("refuse", a), p_renter=E("suggest", a), a_sale=E("refuse", a), a_renter=E("suggest", a),
                c_huy=sf["c_huy"], c_menu=sf["c_menu"])


def add_photo_row():
    a = "main + FWDFIX: ảnh vào căn đang thêm ảnh"
    text = E("flow", "đề dòng 24: luồng mở giữ thứ tự cũ; main nhắc gửi ảnh")
    r = over(idle_row(), **{k: text for k in BASE if k[0] == "t"})
    return over(r, p_none=E("to", a, to="L"), p_short=E("to", a, to="L"), a_none=E("to", a, to="L"),
                a_short=E("to", a, to="L"), f_photo=E("to", a, to="L"), f_album=E("to", a, to="L"),
                p_full=E("new", "cấm: không căn nào giữ chữ hai bài"), a_full=E("new", "cấm"),
                **verdict_photos("cấm + đề thứ tự mọi cửa"))


def flow_row(base_row, allow=()):
    text = E("flow", "đề dòng 24: luồng khác giữ thứ tự cũ", allow=allow)
    return over(base_row, **{k: text for k in BASE if k[0] == "t"})


def guided_row(photo_step=False):
    q = "luật 6: xử lý như tin mới, luồng dở giữ lại"
    i = idle_row()
    r = over(i, **{k: E("flow", "luật 6: câu trả lời vẫn là trả lời") for k in BASE if k[0] == "t"})
    q = "luật 6: xử lý như tin mới, luồng dở ghi thành nháp DB ngay lúc dừng"
    for k in ("t_full", "t_sale", "t_sale_short", "t_renter", "p_full", "p_sale", "p_renter",
              "a_full", "a_sale", "a_renter"):
        r[k] = E(i[k].code, q, stop=True)
    if photo_step:
        for k in ("p_none", "a_none", "p_short", "a_short"):
            r[k] = E("guided_photo", "main; luật 6 chốt 1/11: ở bước ảnh, ảnh kèm chữ ngắn là câu trả lời")
    else:
        for k in ("p_none", "a_none"):
            r[k] = E("flow", "main: bước này chưa nhận ảnh")
        r["p_short"], r["a_short"] = E("new", q, stop=True), E("new", q, stop=True)
    return r


def limit_row():
    lim = E("limit", "vòng 3 mục 5, mục 8: như không có căn chờ")
    return over(recent_row(), t_full=lim, f_text=lim, f_photo=lim, f_album=lim, f_photo_full=lim, f_album_full=lim,
                p_none=lim, p_short=lim, p_full=lim, p_sale=lim, p_renter=lim,
                a_none=lim, a_short=lim, a_full=lim, a_sale=lim, a_renter=lim)


def summary_limit_row():
    lim = E("limit", "vòng 3 mục 5: như khi không có căn chờ, tức hàng S25")
    return over(summary_row(), t_full=lim, p_full=lim, a_full=lim, f_text=lim, f_photo_full=lim, f_album_full=lim,
                f_photo=lim, f_album=lim)


def cap_row():
    c = E("cap", "main: giới hạn ảnh")
    return over(summary_row(), p_none=c, p_short=c, a_none=c, a_short=c)


def muted_row():
    r = OrderedDict()
    for k in BASE:
        r[k] = E("cmd", "đề bài") if INPUTS[k].kind == "cmd" else E("blocked", "main: chặn trước mọi nhánh")
    return r


def receipt_row():
    # DEBTGATE 52effc52 (Khanh 01/12): the photo flow no longer offers the bill button; a photo while in debt goes on
    # as if there were no debt (judge adds "no pay button" for every S30 cell).  Old rule: vòng 3 mục 8 receipt question.
    return idle_row()


def kept_photo_row():
    j = "main: chữ ghép nháp ảnh đang chờ"
    pa = ("pa",)
    return over(idle_row(), t_corr=E("new", j, extra=pa), t_search=E("search", "luật 5", extra=pa),
                t_junk_short=E("new", j, extra=pa), t_full=E("new", j, extra=pa),
                p_none=E("photo_wait", "main", extra=pa), a_none=E("photo_wait", "main", extra=pa),
                f_text=E("new", "FWDFIX: giữ riêng, có nút ghép paste:merge"))


def kept_text_row():
    j = "main (test_pnp_r4): ảnh ghép nháp chữ"
    return over(idle_row(), p_none=E("join", j, to="A"), a_none=E("join", j, to="A"),
                f_photo=E("ask_any", "FWDFIX: có nháp chữ thì hỏi"), f_album=E("ask_any", "FWDFIX"))


def field_price_row():
    a = "đề 9: nhánh giá giữ nguyên"
    return over(asked_row(), t_corr=E("to", a, to="A"), t_sale_short=E("refuse", "đề 2 + cấm: tin bán không vào căn"),
                t_junk=E("flow", "đề bài: rác không đổi giá căn chờ"),
                p_full=E("new", "luật 2"), a_full=E("new", "main"))


def field_photo_row():
    t = "main: bot đang hỏi ảnh"
    return over(asked_row(), t_corr=E("flow", t), p_none=E("to", t, to="A"), p_short=E("to", t, to="A"),
                a_none=E("to", t, to="A"), a_short=E("to", t, to="A"), f_photo=E("to", "FWDFIX", to="A"),
                f_album=E("to", "FWDFIX", to="A"))


def stage_row():
    s = "đề 1: câu ngắn vào bước đang mở"
    a = "chốt 1/11: đang hỏi trường, nhận được thì nhận, không thì hỏi lại, không nút câu sửa"
    return over(summary_row(), t_corr=E("flow", s, allow=("A",)), t_junk_short=E("flow", s, allow=("A",)),
                t_junk=E("flow", a, allow=("A",), answer=True), t_nof=E("flow", a, allow=("A",), answer=True))


STATES = OrderedDict([
    ("S01", ("rảnh", "st_idle", idle_row)),
    ("S02", ("rảnh, có căn dưới 2 giờ", "st_recent", recent_row)),
    ("S03", ("giỏ chữ chưa ảnh (dưới 5 giây)", "st_b_text", basket_text_row)),
    ("S04", ("giỏ chữ + ảnh (dưới 5 giây)", "st_b_full", basket_full_row)),
    ("S05", ("giỏ chỉ có ảnh (dưới 5 giây)", "st_b_photo", basket_photo_row)),
    ("S06", ("tóm tắt chờ", "st_summary", summary_row)),
    ("S07", ("tóm tắt chờ + giỏ B chữ", "st_sum_b", summary_basket_row)),
    ("S08", ("tóm tắt chờ + giỏ B chữ + ảnh", "st_sum_bp",
             lambda: over(summary_basket_row(), c_huy=E("cmd", "main: /huy bỏ giỏ và báo", loss_ok=True)))),
    ("S09", ("tóm tắt chờ + hàng đợi B", "st_sum_queue", summary_row)),
    ("S10", ("tóm tắt chờ + nháp giữ sau A", "st_sum_kept_after",
             lambda: over(summary_row(), p_none=E("ask", "đề 10"), a_none=E("ask", "đề 10")))),
    ("S11", ("tóm tắt chờ + nháp giữ trước A", "st_sum_kept_before", summary_row)),
    ("S12", ("tóm tắt chờ bước diện tích", "st_sum_area", stage_row)),
    ("S13", ("tóm tắt chờ bước điểm nổi bật", "st_sum_hl",
             lambda: over(stage_row(), t_junk=E("fixask", "BF2 Q4 2/11: bước điểm nổi bật, từ 40 ký tự có SĐT hoặc giá, không ghi gì, không tính lỗi")))),
    ("S14", ("bot hỏi diện tích", "st_asked_area", asked_row)),
    ("S15", ("bot hỏi giá", "st_asked_price", field_price_row)),
    ("S16", ("bot hỏi ảnh", "st_asked_photos", field_photo_row)),
    ("S17", ("bot hỏi trường + tóm tắt chờ", "st_asked_sum", lambda: over(
        summary_row(), t_junk=E("flow", "chốt 1/11: đang hỏi trường, không nhận được thì hỏi lại, căn không đổi"),
        t_nof=E("flow", "chốt 1/11: đang hỏi trường, không nhận được thì hỏi lại, căn không đổi")))),
    ("S18", ("nháp chờ bổ sung qua mini app", "st_asked_web", asked_row)),
    ("S19", ("đang thêm ảnh", "st_add_photos", add_photo_row)),
    ("S20", ("đang chờ ảnh từ mini app", "st_web_target",
             lambda: over(add_photo_row(), t_nof=E("refuse", "main: như rảnh"),
                          **{k: v for k, v in recent_row().items() if k[0] == "t"}))),
    ("S21", ("đang nhập khách (luồng khách)", "st_client", lambda: flow_row(idle_row()))),
    ("S22", ("đang sửa một trường của căn", "st_editing", lambda: over(flow_row(recent_row(), allow=("L",)),
                                                                  t_full=E("new", "main: feat_listings.py:1330 thoát khi là bài mới"),
                                                                  t_sale=E("refuse", "main: như trên, rồi bước 5 từ chối")))),
    ("S23", ("luồng từng bước, bước chữ", "st_guided", guided_row)),
    ("S24", ("luồng từng bước, bước ảnh", "st_guided_photo", lambda: guided_row(True))),
    ("S25", ("hết hạn mức", "st_limit", limit_row)),
    ("S26", ("hết hạn mức + tóm tắt chờ", "st_limit_sum", summary_limit_row)),
    ("S27", ("tóm tắt chờ, căn đầy ảnh", "st_cap", cap_row)),
    ("S28", ("tài khoản đang bị khoá", "st_muted", muted_row)),
    ("S29", ("sát ngưỡng lỗi spam (2 lần trong giờ)", "st_strike", idle_row)),
    ("S30", ("đang nợ phí, ảnh đi như khi không nợ (DEBTGATE 01/12)", "st_debt", receipt_row)),
    ("S31", ("nháp ảnh chờ chữ", "st_kept_photo", kept_photo_row)),
    ("S32", ("nháp chữ chờ ảnh", "st_kept_text", kept_text_row)),
    ("S33", ("tài khoản bị khoá + tóm tắt chờ", "st_mute_sum", muted_row)),
    ("S35", ("bot hỏi giá, giá vừa điền ở mini app", "st_asked_web_price", lambda: {})),
    ("S34", ("hết hạn mức + bot hỏi trường", "st_limit_asked", lambda: over(
        limit_row(), **{k: asked_row()[k] for k in ("t_corr", "t_search", "t_junk", "t_junk_short", "t_junk_long",
                                                    "c_huy", "c_menu")},
        **{k: E("limit", "chốt 1/11: trần mỗi giờ kiểm trước nội dung, khớp main và S25")
           for k in ("p_sale", "a_sale")}))),
])
BASKETS = OrderedDict([("S03", "S32"), ("S04", "S06"), ("S05", "S31"), ("S07", "S10"), ("S08", "S09")])
TIME_INPUTS = ["t_corr", "t_full", "t_sale", "t_renter", "p_none", "p_full", "a_none", "a_full"]
REPEAT_INPUTS = ["t_full", "p_full", "a_full", "f_text", "f_photo_full", "f_album_full"]
SAME_TIME = ("bot.py:1612 dựng Application không có concurrent_updates, handler không có block=False: "
             "PTB chạy tuần tự từng update, hai handler không chạy chồng nhau; chỉ hẹn giờ và tác vụ album "
             "chen được, các trục hẹn giờ phủ phần đó")
BUTTONS = OrderedDict([
    ("B01", ("nút đây là câu sửa, bấm một lần", "chạy câu sửa cho căn A, đúng căn đó", "1/11")),
    ("B02", ("nút đây là câu sửa, bấm hai lần", "lần hai không làm gì", "1/11")),
    ("B03", ("nút câu sửa sau khi A đã xác nhận", "báo hết hạn, A không đổi", "1/11")),
    ("B04", ("nút câu sửa lúc căn đang ở bước điểm nổi bật", "không lỗi, có phản hồi", "đề bài")),
    ("B05", ("nút ảnh này của căn đang chờ, bấm muộn sau khi căn đã lưu", "hỏi Có/Không, căn chưa đổi", "Khanh 01/12")),
    ("B06", ("nút ảnh này của căn đang chờ, sau khi căn khác thay A", "ảnh không vào căn khác", "gate ghi chú")),
    ("B07", ("nút ảnh này của căn đang chờ, khi A đã đầy ảnh", "ảnh không mất im lặng", "gate ghi chú")),
    ("B08", ("nút chọn bài sau khi nháp đã bị hủy", "không lỗi, có phản hồi", "đề bài")),
    ("B09", ("nút chọn bài bấm hai lần", "không trùng ảnh", "đề bài")),
    ("B10", ("nút chọn bài lúc hết hạn mức", "ảnh giữ không mất im lặng", "đề bài")),
    ("B11", ("nút tin mới bấm hai lần", "một nháp", "đề bài")),
    ("B12", ("nút hủy bấm hai lần", "không lỗi, có phản hồi", "đề bài")),
    ("B13", ("nút thêm khách khi bài đã mất", "báo ngắn, không tạo gì", "đề mục gợi ý")),
    ("B14", ("nút thêm khách bấm hai lần", "không lỗi, chưa tạo khách", "đề mục gợi ý")),
    ("B15", ("nút thêm khách lúc tóm tắt chờ", "A không đổi", "đề mục gợi ý")),
    ("B16", ("ảnh chú thích đầy đủ lúc có căn gần: không còn câu hỏi", "thành bài mới, không vào căn cũ", "luật 2")),
    ("B17", ("nút hỏi ảnh căn gần nhất đã hết", "không lỗi, có phản hồi", "đề bài")),
    ("B18", ("nút xong khi giỏ đã đóng", "không lỗi, có phản hồi", "đề bài")),
    ("B19", ("đang nợ, ảnh có chú thích đầy đủ: không có nút biên lai", "chú thích không mất", "DEBTGATE 01/12")),
    ("B20", ("đang nợ, ảnh không chú thích: không có nút biên lai", "ảnh không mất", "DEBTGATE 01/12")),
    ("B21", ("nút đây là câu sửa lúc căn chờ", "chạy câu sửa cho đúng căn", "luật 1 chốt 1/11")),
    ("B22", ("nút đây là câu sửa lúc giỏ mở", "câu vào bài trong giỏ, không tính lỗi", "luật 1 chốt 1/11")),
])


def build_cells():
    cells = OrderedDict()
    for sid, (_, _, rowf) in STATES.items():
        if sid == "S35":
            continue
        row = rowf()
        tj = row["t_junk"]
        row.setdefault("t_nof", E(tj.code, tj.src, allow=tj.allow))
        assert set(row) == set(BASE), (sid, set(BASE) ^ set(row))
        for key in BASE:
            cells[f"{sid}__{key}"] = ("co", sid, key, row[key])
    for sid, after in BASKETS.items():
        row_in, row_after = STATES[sid][2](), STATES[after][2]()
        for key in TIME_INPUTS:
            cells[f"T5_{sid}__{key}"] = ("t5", sid, key, row_after[key])
            cells[f"TW_{sid}__{key}"] = ("tw", sid, key, row_in[key])
    for key in TIME_INPUTS:
        cells[f"TP_S04__{key}"] = ("tp", "S04", key, E("inv", "đề bài: bất biến chung"))
    for sid in ("S01", "S04", "S06"):
        for key in REPEAT_INPUTS:
            cells[f"RE_{sid}__{key}"] = ("re", sid, key, E("rep", "luật 3"))
    for key in ("t_full", "p_full", "f_text"):
        cells[f"RM_599__{key}"] = ("rm599", "S01", key, E("rep", "luật 3: trong 10 phút"))
        # V5 (f923dc2c, 6cd4be44): a text-only post the broker still holds (t_full, f_text: kept waiting for photos; p_full has photos so stays a new post) is NOT a
        # new post when pasted again, however much later: the bot says "đang giữ rồi" and keeps one copy.
        cells[f"RM_601__{key}"] = ("rm601", "S01", key, E(
            "rep", "luật 3: sau 10 phút là bài mới" if key == "p_full" else "V5: bài đang giữ chỉ chữ, dán lại không tạo bài thứ hai",
            n=2 if key == "p_full" else 1))
    cells["RN_S01__t_full"] = ("rn", "S01", "t_full", E("rep", "luật 3: so nội dung đã chuẩn hoá"))
    cells["RO_S01__t_full"] = ("ro", "S01", "t_full", E("rep", "luật 3: cùng môi giới mới tính"))
    cells["RA_S06__t_a"] = ("co", "S06", "t_a", E("rep", "luật 3", to="A"))
    cells["RA_S03__t_a"] = ("co", "S03", "t_a", E("rep", "luật 3", to="A"))
    cells["RA_S32__t_a"] = ("co", "S32", "t_a", E("rep", "luật 3, kể cả nháp", to="A"))
    cells["RA_S07__t_b"] = ("co", "S07", "t_b", E("rep", "luật 3", to="B"))
    cells["L1_S06__t_39"] = ("co", "S06", "t_39", E("flow", "luật 1: dưới 40 vẫn là câu sửa"))
    cells["L1_S06__t_40"] = ("co", "S06", "t_40", E("fixask", JK))
    cells["L1_S04__t_39"] = ("co", "S04", "t_39", E("join", "luật 1, đề 5", to="A"))
    cells["L1_S04__t_40"] = ("co", "S04", "t_40", E("fixask", JK))
    cells["L1_S05__t_39"] = ("co", "S05", "t_39", E("new", "luật 1, main", extra=("pa",)))
    cells["L1_S05__t_40"] = ("co", "S05", "t_40", E("fixask", JK))
    cells["L1_S06__t_lc"] = ("co", "S06", "t_lc", E("fixask", JK + ": câu sửa thật cũng phải qua nút"))
    cells["L1_S06__t_lp"] = ("co", "S06", "t_lp", E("fixask", JK + ": câu sửa thật cũng phải qua nút"))
    cells["L1_S13__t_hl"] = ("co", "S13", "t_hl", E("hl", "chốt 1/11: câu trả lời điểm nổi bật", allow=("A",)))
    cells["L1_S06__t_ll"] = ("co", "S06", "t_ll", E("to", "luật 1: câu đọc ra listing đi đường cũ", to="A"))
    # MATRIX_MUTATE 16/11: basket open (A text + photo) and a real RID post of another home arrives
    for key in ("t_rid", "p_rid"):
        cells[f"NB_S04__{key}"] = ("co", "S04", key, E("new", "giỏ mở + bài thật của căn khác: tách thành bài riêng"))
    for key in ("t_full", "p_full"):
        cells[f"RT_S01__{key}"] = ("rt", "S01", key, E("rep", "luật 3: lần ba trong 10 phút vẫn báo đã nhận"))
        cells[f"RP_S01__{key}"] = ("rp", "S01", key, E("dupask", "luật 3: cùng chữ, ảnh khác"))
    cells["RS_S01__t_full"] = ("rs", "S01", "t_full", E(
        "rep", "V5 (f923dc2c): gửi lặp bài chữ đang giữ -> báo đang giữ rồi, một bản, không bao giờ tính lỗi", n=1))
    guided = {"S23": guided_row(), "S24": guided_row(True)}
    for sid, key in (("S23", "t_full"), ("S23", "t_sale"), ("S23", "p_short"), ("S24", "p_full"), ("S24", "t_renter")):
        cells[f"RST_{sid}__{key}"] = ("rst", sid, key, guided[sid][key])
    cells["G5__t_sale_short"] = ("co", "S35", "t_sale_short", E("refuse", "nhóm 5: giá đang có không được mất"))
    cells["G5__t_junk_long"] = ("co", "S35", "t_junk_long", E("refuse", "nhóm 5: giá đang có không được mất"))
    cells["G5__t_big"] = ("co", "S35", "t_big", E("flow", "nhóm 5: giá đang có không được mất"))
    # đổi theo quyết định Khanh 4/11: câu giá khác luôn hỏi Đổi/Giữ, chưa đổi giá DB.
    for cid in (
            "S06__t_corr", "S07__t_corr", "S08__t_corr", "S09__t_corr",
            "S10__t_corr", "S11__t_corr", "S17__t_corr", "S26__t_corr",
            "S27__t_corr", "T5_S04__t_corr", "T5_S07__t_corr",
            "T5_S08__t_corr", "TW_S07__t_corr", "TW_S08__t_corr",
            "L1_S06__t_ll"):
        axis, sid, key, _old = cells[cid]
        cells[cid] = (axis, sid, key, E(
            "conflict", "Khanh 4/11", to="A", allow=("A",)))
    # đổi theo quyết định Khanh 5/11: có căn/bài khác thì ảnh được giữ và bot hỏi đích.
    for cid in (
            "S09__a_none", "S09__p_none", "S11__a_none", "S11__p_none",
            "T5_S08__a_none", "T5_S08__p_none"):
        axis, sid, key, _old = cells[cid]
        cells[cid] = (axis, sid, key, E("ask_pending", "Khanh 5/11"))
    # đổi theo quyết định Khanh 20/11 (SEC-R20 Q1 + Q4 + Q5, spec .coord/sec-r20/spec.md mục 5b): câu phiếm gõ tay
    # ("trời mưa... đi cà phê") lúc đang có bài vừa gửi (giỏ, ảnh chờ chữ, thẻ tóm tắt, nháp giữ) là câu lạc đề cạnh
    # bài: không ghép, không tính lỗi, trả câu Q1 thay cho nút "đây là câu sửa". Hàng rảnh (S01/S02) và hàng đang hỏi
    # trường (S12/S13/S17...) không đổi.
    for sid in ("S03", "S04", "S05", "S06", "S07", "S08", "S09", "S10", "S11", "S26", "S27", "S31", "S32"):
        axis, _sid, key, _old = cells[f"{sid}__t_nof"]
        cells[f"{sid}__t_nof"] = (axis, sid, key, E("beside", "Khanh 20/11 SEC-R20 Q1+Q4+Q5"))
    # đổi theo quyết định Khanh 01/12 (docs/design/photo-latest-post-2026-12-01.md): ảnh không chữ tới trong 10 phút
    # sau bài mới nhất thì vào ngay bài đó, kể cả khi thẻ tóm tắt đang chờ (thay "hỏi" 5/11 và "giữ im 5 phút" FIX5b).
    # S09/T5_S08: B trong hàng đợi sau A; S10/T5_S07: B nháp giữ sau A -> B.  S11: B giữ trước A -> A mới nhất.
    for cid, to in (("S09__p_none", "B"), ("S09__a_none", "B"), ("S10__p_none", "B"), ("S10__a_none", "B"),
                    ("S11__p_none", "A"), ("S11__a_none", "A"), ("T5_S07__p_none", "B"), ("T5_S07__a_none", "B"),
                    ("T5_S08__p_none", "B"), ("T5_S08__a_none", "B")):
        axis, sid, key, _old = cells[cid]
        cells[cid] = (axis, sid, key, E("latest", "Khanh 01/12", to=to))
    for sid in ("S04", "S06", "S07"):
        cells[f"HH_{sid}__two"] = ("hh", sid, "t_full", IMP(SAME_TIME))
    cells["S25b__idle_no_recent"] = ("co", "S25", "t_full", IMP(
        "listing_create_gate chỉ hết hạn mức khi count_recent_listings >= limit (db/listing_rules.py:405), "
        "mà limit dương (config.py:17), nên hết hạn mức luôn kéo theo có căn dưới 1 giờ"))
    for bid in BUTTONS:
        cells[bid] = ("bt", bid, None, E("inv", BUTTONS[bid][2]))
    return cells


CELLS = build_cells()


def describe(e):
    if isinstance(e, NR):
        return "CHƯA CÓ LUẬT", e.q
    if isinstance(e, IMP):
        return "BẤT KHẢ THI", e.why
    s = SHOW[e.code].format(to=e.to, n=e.n)
    return s + (f" (kèm ảnh {', '.join(e.extra)})" if e.extra else ""), e.src


def dump_md(path, results):
    res = {}
    if results and Path(results).exists():
        for line in Path(results).read_text(encoding="utf-8").splitlines():
            r = json.loads(line)
            res[r["cell"]] = r
    n = {"run": 0, "nr": 0, "imp": 0}
    for c in CELLS.values():
        n["nr" if isinstance(c[3], NR) else "imp" if isinstance(c[3], IMP) else "run"] += 1
    o = ["# Bảng cửa nhận tin của môi giới", "",
         f"Sinh từ `test_intake_matrix.py`, không sửa tay. Tổng {len(CELLS)} ô: {n['run']} có kết quả đúng, "
         f"{n['nr']} chưa có luật, {n['imp']} bất khả thi.",
         "Nguồn \"đề N\" là mục N phần ENTRY POINTS của `_task_intake2.md`, \"cấm\" là MUST NOT HAPPEN, \"vòng 3\" "
         "là `codex_prompt_r3.md`, \"1/11\" là quyết định chủ dự án, \"main\" là hành vi đã có trước INTAKE2, "
         "\"đề bài\" là bất biến chung điều phối giao.",
         "Cột Đo ghi kết quả lần chạy; I1 đến I10 là bất biến bị phạm, R là kết quả riêng của ô.", ""]
    groups = OrderedDict()
    for cid, c in CELLS.items():
        ax, sid = c[0], c[1]
        title = {"co": "Biên luật 1 và 3" if cid[:2] in ("L1", "RA") else f"{sid}: {STATES.get(sid, ('',))[0]}",
                 "t5": "Ngoài 5 giây: hẹn giờ đóng giỏ trước khi tin tới",
                 "tw": "Hẹn giờ thức giữa lúc handler đang xử lý", "tp": "Tin tới giữa lúc giỏ đang xử lý",
                 "re": "Lặp cùng tin", "rm599": "Biên 10 phút", "rm601": "Biên 10 phút", "rn": "Biên 10 phút",
                 "ro": "Biên 10 phút", "rt": "Gửi lặp nhiều lần", "rs": "Gửi lặp nhiều lần",
                 "rp": "Cùng chữ, ảnh khác", "rst": "Luồng dở sau khi bot khởi động lại", "hh": "Hai tin cùng lúc", "bt": "Bấm nút cũ"}[ax]
        groups.setdefault(title, []).append((cid, c))
    for title, rows in groups.items():
        o += [f"## {title}", "", "| Ô | Đầu vào | Kết quả đúng | Nguồn | Đo |", "|---|---|---|---|---|"]
        for cid, c in rows:
            what = BUTTONS[c[1]][0] if c[0] == "bt" else INPUTS[c[2]].title
            d, s = describe(c[3])
            if c[0] == "bt":
                d = BUTTONS[c[1]][1]
            m = res.get(cid, {})
            st = m.get("status", "")
            if m.get("fails"):
                st += " " + ", ".join(sorted({f.split(" ")[0].rstrip(":") for f in m["fails"]}))
            o.append(f"| {cid} | {what} | {d} | {s} | {st} |")
        o.append("")
    Path(path).write_text("\n".join(o), encoding="utf-8")


if DUMP:
    a = sys.argv
    dump_md(a[a.index("--dump-md") + 1], a[a.index("--results") + 1] if "--results" in a else None)
    sys.exit(0)


class _Errors(logging.Handler):
    def __init__(self):
        super().__init__(logging.ERROR)
        self.seen = []

    def emit(self, record):
        self.seen.append(record.getMessage()[:200])


class Hook:
    """Calls fn once at the first point the handler yields to the bot: where a real timer can wake."""

    def __init__(self, fn, skip_photoack=False):
        self.fn, self.fired = fn, False
        self.skip_photoack = skip_photoack
        self.ps = []

    def __enter__(self):
        real_reply, real_send = tf.MockMessage.reply_text, tf.MockBot.send_message
        hook = self

        async def run(text):
            # đổi theo PHOTOACK 5/11: for the named weak timing cells, the
            # receipt is not the business message that wakes the old basket.
            if self.skip_photoack and (text or "").startswith("Đã nhận ảnh"):
                return
            if not hook.fired:
                hook.fired = True
                await hook.fn()

        async def reply(s, text, *a, **k):
            await run(text)
            return await real_reply(s, text, *a, **k)

        async def send(s, chat_id, text, *a, **k):
            await run(text)
            return await real_send(s, chat_id, text, *a, **k)

        self.ps = [patch.object(tf.MockMessage, "reply_text", reply), patch.object(tf.MockBot, "send_message", send)]
        for p in self.ps:
            p.start()
        return self

    def __exit__(self, *exc):
        for p in self.ps:
            p.stop()


class Matrix(R3):
    def _setupAsyncioRunner(self):
        # The stdlib default is asyncio debug mode: every coroutine records its call stack and stat()s each
        # source file on it (linecache.checkcache), ~25% of a cell on this disk. The matrix verdict reads
        # records, buttons and messages, never asyncio's debug warnings.
        assert self._asyncioRunner is None, 'asyncio runner is already initialized'
        self._asyncioRunner = asyncio.Runner(debug=False)

    async def asyncSetUp(self):
        await super().asyncSetUp()
        # ~1.150 cells each open hundreds of short SQLite connections and commit with an fsync. The cells check
        # what the bot sends and stores, not durability: run each one inside the product's own connection pool
        # (db.core.reuse_connections, as the bot does) and with synchronous=OFF on the few connections it opens.
        import sqlite3
        from db import core as _core
        _real_connect = sqlite3.connect

        def _fast_connect(*a, **k):
            conn = _real_connect(*a, **k)
            conn.execute("PRAGMA synchronous=OFF")
            return conn
        _p = patch.object(sqlite3, "connect", _fast_connect)
        _p.start()
        self.addCleanup(_p.stop)
        _scope = _core.reuse_connections()
        _scope.__enter__()
        self.addCleanup(_scope.__exit__, None, None, None)
        # Proof the table can go red: in-process mutations, chosen by env, never on disk.
        self.searches = []
        for mod, name in ((feat_premium, "send_gate"), (feat_listings, "_handle_query")):
            real = getattr(mod, name)

            def spy(real=real, name=name):
                async def f(*a, **k):
                    if name == "_handle_query" or (len(a) > 1 and a[1] == "natural_query"):
                        self.searches.append(name)
                    return await real(*a, **k)
                return f
            p = patch.object(mod, name, spy())
            p.start()
            self.addCleanup(p.stop)
        # .coord/matrix-mutate/REPORT.md (16/11): patching the intake_route wrapper left 0 red cells, because
        # feat_intake/review_queue/paste_drafts also call intake.parser.intake_verdict directly. Break the
        # verdict itself. conftest.py next to this file fails the run when a mutation leaves every cell green.
        which = os.environ.get("MATRIX_MUTATE")
        pd = sys.modules["db.paste_drafts"]
        verdict_mod = sys.modules["intake.parser"]
        if which == "route":      # the verdict is gone: every text is a listing
            p = patch.object(verdict_mod, "intake_verdict", lambda text, *, photo_context=False: ("listing", ""))
        elif which == "renter":   # every text is a renter request
            p = patch.object(verdict_mod, "intake_verdict",
                             lambda text, *, photo_context=False: ("renter_request", "là nhu cầu tìm thuê nhà"))
        # "join" (next_post_action always "join") was dropped 16/11: an equivalent mutation, the real function
        # returned "join" 753/753 times over the whole matrix, so the gate would stay red forever.
        elif which == "split":    # the basket never joins: every text starts a new post
            p = patch.object(pd, "next_post_action", lambda *a, **k: ("new_post", ""))
        elif which:
            raise ValueError(f"MATRIX_MUTATE={which!r} is not a known mutation")
        else:
            return
        p.start()
        self.addCleanup(p.stop)

    # -- states ---------------------------------------------------------------------------
    def stored(self, uid, text=TEXT_A, photos=("pa",), status="submitted"):
        lid = self.listing(uid, status=status)["id"]
        db.update_listing(lid, raw_text=text, photo_file_ids=list(photos))
        return lid

    async def st_idle(self, w):
        pass

    async def st_recent(self, w):
        w["prot"]["L"] = w["prot"]["A"] = self.stored(w["uid"])
        w["posts"]["A"] = A_MARK

    async def st_b_text(self, w):
        await self.text(w["uid"], TEXT_A)
        w["posts"]["A"] = A_MARK
        self.clock.advance(1)

    async def st_b_full(self, w):
        await self.open_basket(w["uid"])
        w["posts"]["A"] = A_MARK

    async def st_b_photo(self, w):
        await self.photo(w["uid"], "pa")
        self.clock.advance(1)

    async def st_summary(self, w):
        w["prot"]["A"] = await self.summary_waiting(w["uid"])
        w["posts"]["A"] = A_MARK
        self.clock.advance(1)

    async def st_sum_b(self, w):
        await self.st_summary(w)
        await self.text(w["uid"], TEXT_B)
        w["posts"]["B"] = B_MARK
        self.clock.advance(1)

    async def st_sum_bp(self, w):
        await self.st_sum_b(w)
        await self.photo(w["uid"], "pb")
        self.clock.advance(1)

    async def st_sum_queue(self, w):
        await self.st_sum_bp(w)
        await self.fire_flush(w["uid"])
        assert self.ud(w["uid"]).get("confirming_queue"), self.shape(w["uid"])
        self.clock.advance(1)

    async def st_sum_kept_after(self, w):
        await self.st_sum_b(w)
        await self.fire_flush(w["uid"])
        assert self.kept(w["uid"]), self.shape(w["uid"])
        self.clock.advance(1)

    async def st_sum_kept_before(self, w):
        await self.hand_text(w["uid"], TEXT_B)
        assert self.kept(w["uid"]), self.shape(w["uid"])
        w["posts"]["B"] = B_MARK
        self.clock.advance(10)
        await self.st_summary(w)

    async def st_sum_area(self, w):
        await self.st_summary(w)
        self.ud(w["uid"])["confirming"]["awaiting_area"] = True

    async def st_sum_hl(self, w):
        await self.st_summary(w)
        self.ud(w["uid"])["confirming"]["awaiting_highlights"] = True

    async def _asked(self, w, field_, summary=False):
        lid = await self.asked_field(w["uid"], summary=summary)
        w["prot"]["A"] = lid
        w["posts"]["A"] = A_MARK
        self.ud(w["uid"])["awaiting"]["field"] = field_
        self.clock.advance(1)

    async def st_asked_area(self, w):
        await self._asked(w, "area_m2")

    async def st_asked_price(self, w):
        await self._asked(w, "price_vnd")
        lid = w["prot"]["A"]
        db.update_listing(lid, parsed={**db.get_listing(lid)["parsed"], "price_vnd": None})

    async def st_asked_photos(self, w):
        await self._asked(w, "photos")

    async def st_asked_sum(self, w):
        await self._asked(w, "area_m2", summary=True)

    async def st_asked_web(self, w):
        await self._asked(w, "web_required_fields")
        self.ud(w["uid"])["awaiting"].update(remaining=[], prompt_fields=[])

    async def st_add_photos(self, w):
        await self.st_recent(w)
        self.ud(w["uid"])["adding_photos"] = {"listing_id": w["prot"]["L"], "page": 0, "filt": "all"}

    async def st_web_target(self, w):
        await self.st_recent(w)
        self.ud(w["uid"])["web_photo_target"] = {"listing_id": w["prot"]["L"], "expires_at": self.clock() + 600}

    async def st_client(self, w):
        self.ud(w["uid"]).update(active_text_flow="clients", adding_client={"step": "name"})

    async def st_editing(self, w):
        await self.st_recent(w)
        self.ud(w["uid"])["editing"] = {"listing_id": w["prot"]["L"], "field": "price_vnd", "page": 0, "filt": "all"}

    async def st_guided(self, w):
        ans = {"bedrooms": 2, "bathrooms": 1, "ptype": "apartment"}
        self.ud(w["uid"])["guided"] = {"step": feat_intake.GUIDED_STEPS.index("price"), "answers": ans,
                                       "chat_id": w["uid"]}
        w["guided"] = dict(ans)

    async def st_guided_photo(self, w):
        uid = w["uid"]
        ans = {"bedrooms": 2, "bathrooms": 1, "ptype": "apartment", "price": 9000000}
        self.ud(uid)["guided"] = {"step": feat_intake.GUIDED_STEPS.index("photos"), "answers": ans, "chat_id": uid}
        w["guided"] = dict(ans)
        await feat_intake._guided_arm_photos(tf.MockUpdate(message=self._msg(uid)), uid, self.ctx(uid), chat_id=uid)

    async def st_limit(self, w):
        await self.st_recent(w)
        w["limit"] = True

    async def st_limit_sum(self, w):
        await self.st_summary(w)
        w["limit"] = True

    async def st_cap(self, w):
        await self.st_summary(w)
        db.update_listing(w["prot"]["A"], photo_file_ids=[f"c{i}" for i in range(MAX_PHOTOS)])

    async def st_muted(self, w):
        for _ in range(6):
            if db.is_muted_or_banned(w["uid"])[0]:
                return
            db.record_spam_violation(w["uid"], "spam_content")
        raise AssertionError("mute not reached")

    async def st_mute_sum(self, w):
        await self.st_summary(w)
        await self.st_muted(w)

    async def st_limit_asked(self, w):
        await self.st_asked_area(w)
        w["limit"] = True

    async def st_asked_web_price(self, w):
        """The web process cannot touch the bot's user_data, so the question stays open after a web save."""
        await self.st_asked_price(w)
        lid = w["prot"]["A"]
        db.update_listing(lid, parsed={**db.get_listing(lid)["parsed"], "price_vnd": 12_000_000.0})

    async def st_strike(self, w):
        db.log_spam_event(w["uid"], "spam_content")
        db.log_spam_event(w["uid"], "spam_content")
        # SEC3b: off-topic texts are counted apart (OFFTOPIC_STRIKE_REPEAT = 5): the 5th one strikes
        for _ in range(4):
            db.log_spam_event(w["uid"], "offtopic")
        w["threshold"] = True

    async def st_debt(self, w):
        w["debt"] = True

    async def st_kept_photo(self, w):
        await self.photo(w["uid"], "pa")
        await self.fire_flush(w["uid"])
        self.clock.advance(10)

    async def st_kept_text(self, w):
        await self.hand_text(w["uid"], TEXT_A)
        w["posts"]["A"] = A_MARK
        self.clock.advance(10)

    # -- what exists ----------------------------------------------------------------------
    def recs(self, uid):
        return self.all_records(uid)

    def snap(self, w):
        return {n: self._one(lid) for n, lid in w["prot"].items()}

    @staticmethod
    def _one(lid):
        r = db.get_listing(lid)
        return ((r.get("raw_text") or "").strip(), (r.get("parsed") or {}).get("price_vnd"),
                list(r.get("photo_file_ids") or []))

    def strikes(self, uid):
        # SEC3b: a refused generic text is counted as an "offtopic" event, the other refusals as "spam_content"
        return (db.count_recent_spam_events(uid, "spam_content", hours=1)
                + db.count_recent_spam_events(uid, "offtopic", hours=1))

    def strike_level(self, uid):
        return db.get_spam_status(uid)["strikes"]

    def datas(self, mark):
        return [d for d in self.data_since(mark) if d]

    # -- sending --------------------------------------------------------------------------
    async def send(self, key, uid):
        i = INPUTS[key]
        if i.kind == "cmd":
            upd = tf.MockUpdate(message=self._msg(uid, text=i.text))
            await feat_intake.disarm_web_photo_target_on_command(upd, self.ctx(uid))
            await (feat_listings.cmd_cancel_addphoto if key == "c_huy" else tf.bot.cmd_menu)(upd, self.ctx(uid))
        elif i.kind == "text":
            await (self.fwd_text(uid, i.text) if i.forward else self.text(uid, i.text))
        elif i.kind == "photo":
            await (self.fwd_photo(uid, i.photos[0], caption=i.text) if i.forward
                   else self.photo(uid, i.photos[0], caption=i.text))
        else:
            await (self.fwd_album(uid, list(i.photos), caption=i.text, mg_id="zz") if i.forward
                   else self.album(uid, list(i.photos), caption=i.text, mg_id="zz"))
        await self.drain(12)

    async def close_windows(self, uid):
        for _ in range(4):
            await self.drain(12)
            if uid in _buffers:
                await self.fire_flush(uid)
        await self.drain(12)

    # -- one cell -------------------------------------------------------------------------
    async def run_cell(self, cid):
        axis, sid, key, e = CELLS[cid]
        errs = _Errors()
        root = logging.getLogger()
        root.addHandler(errs)
        ctxs = []
        uid = self.broker(phone="0905000001")
        w = {"uid": uid, "prot": {}, "posts": {}, "limit": False, "debt": False, "threshold": False}
        fails, facts = [], {}
        try:
            await getattr(self, STATES[sid][1])(w)
            if axis == "t5":
                await self.fire_flush(uid)
                self.clock.advance(1)
                cfm = self.ud(uid).get("confirming")
                if cfm:
                    w["prot"].setdefault("A", cfm["listing_id"])
            if w["limit"]:
                ctxs.append(self.at_limit(uid))
            if w["debt"]:
                ctxs.append(patch.object(db, "unpaid_deals", lambda *a, **k: [{"id": 1, "fee_vnd": 100000}]))
            for c in ctxs:
                c.__enter__()
            if axis == "ro":
                await self.hand_text(self.broker(phone="0905000002"), INPUTS[key].text)
                await self.close_windows(uid)
            before = self.snap(w)
            w["ud0"] = {k: repr(self.ud(uid).get(k)) for k in ("awaiting", "confirming")}
            marks_before = {m: sum(m in r[0] for r in self.recs(uid)) for m in PHONE_MARKS}
            rows_before = len(self.recs(uid))
            strikes0, level0 = self.strikes(uid), self.strike_level(uid)
            mark = len(self.outbox)
            try:
                if axis == "tw":
                    basket = _buffers[uid]
                    basket["deadline"] = self.clock() - 1

                    async def wake():
                        if basket["deadline"] <= self.clock():
                            await self._real_flush(uid, self.ctx(uid), basket)
                    weak_photoack = {
                        "TW_S07__a_none", "TW_S08__a_none",
                        "TW_S05__a_full", "TW_S03__p_none",
                        "TW_S07__p_none",
                    }
                    with Hook(wake, skip_photoack=cid in weak_photoack):
                        await self.send(key, uid)
                elif axis == "tp":
                    await self.during_processing(key, uid)
                else:
                    await self.send(key, uid)
                    if axis == "re":
                        self.clock.advance(1)
                        await self.send(key, uid)
                    elif axis in ("rm599", "rm601"):
                        await self.close_windows(uid)
                        self.clock.advance(int(axis[2:]))
                        await self.send(key, uid)
                    elif axis in ("rt", "rs"):
                        for _ in range(2):
                            await self.close_windows(uid)
                            self.clock.advance(60 if axis == "rt" else 601)
                            await self.send(key, uid)
                    elif axis == "rp":
                        await self.close_windows(uid)
                        self.clock.advance(60)
                        await self.photo(uid, "x9", caption=INPUTS[key].text)
                    elif axis == "rn":
                        await self.close_windows(uid)
                        self.clock.advance(60)
                        await self.text(uid, "  " + INPUTS[key].text.upper().replace(" ", "  ") + " ")
                await self.close_windows(uid)
                if axis == "rst":      # what a restart keeps is only what reached the DB
                    self.ud(uid).clear()
            except Exception as ex:  # noqa: BLE001  the point of invariant I1
                fails.append(f"I1 exception: {type(ex).__name__}: {ex}"[:200])
            self.judge(w, key, e, before, marks_before, rows_before, strikes0, level0, mark, errs, fails, facts)
        finally:
            for c in reversed(ctxs):
                c.__exit__(None, None, None)
            root.removeHandler(errs)
        self.log(cid, e, fails, facts)

    async def during_processing(self, key, uid):
        real = feat_intake._process_buffer
        real_action = tf.MockBot.send_chat_action
        state = {"on": 0, "fired": False}

        async def process(*a, **k):
            state["on"] += 1
            try:
                return await real(*a, **k)
            finally:
                state["on"] -= 1

        async def send_chat_action(bot, *a, **k):
            # đổi theo PHOTOACK 5/11: the removed parser sleep is replaced by
            # the first real await after _process_buffer has taken the basket.
            if state["on"] and not state["fired"]:
                state["fired"] = True
                await self.send(key, uid)
            return await real_action(bot, *a, **k)

        with patch.object(feat_intake, "_process_buffer", process), patch.object(
                tf.MockBot, "send_chat_action", send_chat_action):
            await self.fire_flush(uid)
        assert state["fired"]

    def judge(self, w, key, e, before, marks_before, rows_before, strikes0, level0, mark, errs, fails, facts):
        uid, i = w["uid"], INPUTS[key]
        recs = self.recs(uid)
        new_msgs = self.outbox[mark:]
        datas = self.datas(mark)
        strikes = self.strikes(uid) - strikes0
        hits = [r for r in recs if i.mark and i.mark in r[0]]
        has_photos = [r for r in recs if set(i.photos) & set(r[1])]
        facts.update(records=[(r[0][:40], r[1]) for r in recs], strike=strikes,
                     buttons=sorted({":".join(d.split(":")[:2]) for d in datas}),
                     last=[(m.get("text") or "")[:70] for m in new_msgs[-3:]],
                     prot={n: self._one(lid)[1:] for n, lid in w["prot"].items()},
                     kept=len(self.kept(uid)), confirming=bool(self.ud(uid).get("confirming")),
                     queue=len(self.ud(uid).get("confirming_queue") or []))
        code = getattr(e, "code", None)
        if errs.seen:
            fails.append(f"I1 lỗi ghi log: {errs.seen[0]}")
        if any(re.search(r"bị lỗi|gặp lỗi|trục trặc", m.get("text") or "") for m in new_msgs):
            fails.append("I1 bot báo lỗi xử lý")
        if not new_msgs:
            fails.append("I2 môi giới không nhận được phản hồi nào")
        if not getattr(e, "loss_ok", False):
            for n, m in w["posts"].items():
                if not any(m in r[0] for r in recs):
                    fails.append(f"I3 bài {n} biến mất")
        allow = set(getattr(e, "allow", ()) or ())
        # "latest" (Khanh 01/12): the photo goes into the latest post e.to at once; S11 = card A is the latest post.
        if code in ("to", "join", "latest") and e.to:
            allow.add(e.to)
        for n, old in before.items():
            now = self._one(w["prot"][n])
            if n not in allow and now != old and not (n == "A" and "L" in allow):
                fails.append(f"I4 căn {n} bị đổi: {old[1:]} -> {now[1:]}, chữ đổi={old[0] != now[0]}")
        dup_ok = code == "dupask" or (code == "rep" and e.n > 1)
        for r in recs:
            ms = [m for m in PHONE_MARKS if m in r[0]]
            if getattr(e, "answer", False):
                break
            if len(ms) > 1:
                fails.append(f"I5 một căn chứa hai bài: {ms}")
            for m in ms:
                if r[0].count(m) > 1:
                    fails.append(f"I5 một căn chứa cùng bài hai lần: {m}")
        for m in PHONE_MARKS:
            n = sum(m in r[0] for r in recs)
            if n > max(1, marks_before[m]) and not dup_ok:
                fails.append(f"I6 bài {m} thành {n} bản")
            if m == i.mark:
                facts["copies"] = n
        ids = [p for r in recs for p in r[1]]
        for p in set(ids):
            if ids.count(p) > 1 and not dup_ok:
                fails.append(f"I6 ảnh {p} nằm ở {ids.count(p)} căn")
        if w["limit"] and len(recs) > rows_before:
            fails.append("I7 hết hạn mức vẫn tạo thêm")
        if i.cls in ("sale", "junk") and not getattr(e, "answer", False):
            if hits:
                fails.append("I8 tin bán hoặc rác nằm trong một bản ghi")
            if i.photos and has_photos:
                fails.append("I8 ảnh của tin bán hoặc rác nằm trong một bản ghi")
            if any(d.startswith("clients:frompost") for d in datas):
                fails.append("I8 tin bán hoặc rác lại mời thêm khách")
        if i.cls == "renter":
            if hits or (i.photos and has_photos):
                fails.append("I9 tin cầu thuê tạo bản ghi hoặc ảnh dính vào căn")
            if strikes:
                fails.append("I9 tin cầu thuê bị tính lỗi")
        if i.forward and strikes:
            fails.append("I10 forward bị tính lỗi")
        if w.get("guided"):
            if getattr(e, "stop", False):
                if not any("2PN" in r[0] and not (i.mark and i.mark in r[0]) for r in recs):
                    fails.append("I3 luồng từng bước dở không được ghi thành nháp")
            elif code in ("new", "refuse", "refuse0", "suggest", "flow", "guided_photo", "photo_wait"):
                kept_answers = (self.ud(uid).get("guided") or {}).get("answers") or {}
                if (len(recs) <= len(hits) + rows_before
                        and not all(kept_answers.get(a) == v for a, v in w["guided"].items())):
                    fails.append("I3 luồng từng bước dở bị mất")
        if w.get("debt") and any(d.startswith("pay") for d in datas):
            fails.append("R DEBTGATE 01/12: luồng ảnh không còn nút biên lai")
        if code is None or code == "inv":
            return
        ck = getattr(self, "ck_" + code, None)
        if ck:
            ck(w, i, e, recs, hits, has_photos, datas, strikes, level0, fails, before)

    # -- result per code ------------------------------------------------------------------
    def ck_new(self, w, i, e, recs, hits, has_photos, datas, strikes, level0, fails, before):
        if len(hits) != 1:
            fails.append(f"R mong một bản ghi của bài, thấy {len(hits)}")
        elif set(hits[0][1]) != set(i.photos) | set(e.extra):
            fails.append(f"R ảnh sai: {hits[0][1]}")
        self._no_strike(strikes, fails)

    def _no_strike(self, strikes, fails):
        if strikes:
            fails.append(f"R tính lỗi {strikes} lần dù không bị từ chối")

    def ck_to(self, w, i, e, recs, hits, has_photos, datas, strikes, level0, fails, before):
        old, now = before[e.to], self._one(w["prot"][e.to])
        if i.photos:
            if now[2] != old[2] + list(i.photos):
                fails.append(f"R ảnh căn {e.to} mong thêm {i.photos}, thấy {now[2]}")
            if now[1] != old[1]:
                fails.append(f"R giá căn {e.to} đổi")
        elif now[1] != 13_000_000.0:
            fails.append(f"R câu sửa không vào căn {e.to}: giá {now[1]}")
        self._no_strike(strikes, fails)

    def ck_join(self, w, i, e, recs, hits, has_photos, datas, strikes, level0, fails, before):
        rec = [r for r in recs if w["posts"][e.to] in r[0]]
        if not rec:
            return fails.append(f"R không còn bài {e.to}")
        if i.photos and not set(i.photos) <= set(rec[0][1]):
            fails.append(f"R ảnh không vào bài {e.to}: {rec[0][1]}")
        if i.mark and i.mark not in rec[0][0]:
            fails.append(f"R chữ không vào bài {e.to}")
        self._no_strike(strikes, fails)

    def ck_photo_wait(self, w, i, e, recs, hits, has_photos, datas, strikes, level0, fails, before):
        rows = [r for r in self.rows(w["uid"]) if set(i.photos) & set(r.get("photo_file_ids") or [])]
        kept = [r for r in self.kept(w["uid"]) if set(i.photos) & set(r.get("photo_file_ids") or [])]
        if rows:
            fails.append("R ảnh đã thành tin dù chưa có chữ")
        if i.forward and any(set(i.photos) & set(r[1]) and ("pa" in r[1] or any(m in r[0] for m in w["posts"].values()))
                             for r in recs):
            fails.append("R ảnh forward bị gộp với giỏ gõ tay")
        if not kept:
            fails.append("R ảnh không được giữ ở nháp nào")
        self._no_strike(strikes, fails)

    def _nothing(self, i, hits, has_photos, fails):
        if hits or (i.photos and has_photos):
            fails.append("R vẫn tạo bản ghi hoặc ảnh dính vào căn")

    def ck_ask(self, w, i, e, recs, hits, has_photos, datas, strikes, level0, fails, before):
        if not any(d.startswith("paste:") for d in datas):
            fails.append("R không hỏi ảnh của bài nào")
        self._nothing(i, hits, has_photos, fails)
        self._no_strike(strikes, fails)

    def ck_conflict(self, w, i, e, recs, hits, has_photos, datas, strikes, level0, fails, before):
        now = self._one(w["prot"][e.to])
        if now[1] != before[e.to][1]:
            fails.append(f"R giá đổi trước khi bấm Đổi: {before[e.to][1]} -> {now[1]}")
        # feat_intake.py:_send_supplement_result is the public conflict template.
        # BWFIX G 28/11: câu hỏi nói rõ giá cũ → giá mới.
        import re as _re
        expected = r"^Giá thuê trên thẻ đang là \S+, tin mới ghi \S+ \(\S+ → \S+\)\. Bạn muốn Đổi hay Giữ ạ\?$"
        if not any(_re.match(expected, m.get("text") or "") for m in self.outbox):
            fails.append("R không hỏi đúng câu Đổi/Giữ")
        if not any(d.startswith("paste:conflict-change:") for d in datas):
            fails.append("R thiếu nút Đổi")
        if not any(d.startswith("paste:conflict-keep:") for d in datas):
            fails.append("R thiếu nút Giữ")
        self._no_strike(strikes, fails)

    def ck_ask_pending(self, w, i, e, recs, hits, has_photos, datas, strikes, level0, fails, before):
        # feat_intake.py:_ask_summary_photo_choice is the public photo-choice template.
        expected = "Bạn muốn ghép ảnh này vào căn/bài nào ạ?"
        if not any((m.get("text") or "").splitlines()[0] == expected
                   for m in self.outbox if m.get("text")):
            fails.append("R không hỏi đúng câu chọn căn/bài")
        choices = [d for d in datas if d.startswith("paste:") and ":ph:" in d]
        if not choices:
            fails.append("R không có lựa chọn ảnh đang giữ")
        else:
            hold_id = "ph:" + choices[0].split(":ph:", 1)[1]
            pending = db.peek_held_photos(w["uid"], hold_id)
            if not pending or not set(i.photos) <= set(pending):
                fails.append(f"R ảnh không còn chờ lựa chọn: {pending}")
        self._nothing(i, hits, has_photos, fails)
        self._no_strike(strikes, fails)

    def ck_latest(self, w, i, e, recs, hits, has_photos, datas, strikes, level0, fails, before):
        """Khanh 01/12: the captionless photo went at once into the latest post e.to; no question, no quiet hold."""
        (self.ck_to if e.to == "A" else self.ck_join)(w, i, e, recs, hits, has_photos, datas, strikes, level0,
                                                      fails, before)
        asked = [d for d in datas if d.startswith(("paste:pick:", "paste:cur:", "paste:list:", "paste:new:"))]
        if asked:
            fails.append(f"R vẫn hỏi ghép vào bài nào: {asked[:3]}")
        if feat_intake._quiet_photos.get(w["uid"]):
            fails.append("R ảnh bị giữ im 5 phút thay vì vào bài mới nhất")

    def ck_ask_stray(self, w, i, e, recs, hits, has_photos, datas, strikes, level0, fails, before):
        if not any(d.startswith("stray:") for d in datas):
            fails.append("R không hỏi ảnh của căn gần nhất")
        self._nothing(i, hits, has_photos, fails)
        self._no_strike(strikes, fails)

    def ck_ask_any(self, w, i, e, recs, hits, has_photos, datas, strikes, level0, fails, before):
        if not any(d.startswith(("paste:", "stray:")) for d in datas):
            fails.append("R không hỏi một lần")
        self._nothing(i, hits, has_photos, fails)

    def _refused(self, w, i, hits, has_photos, strikes, level0, fails, want):
        self._nothing(i, hits, has_photos, fails)
        if (strikes < 1 if want and w["threshold"] else strikes != want):
            fails.append(f"R tính lỗi {strikes} lần, mong {want}")
        if w["threshold"] and want and self.strike_level(w["uid"]) <= level0:
            fails.append("R tới ngưỡng mà không ghi lỗi")

    def ck_refuse(self, w, i, e, recs, hits, has_photos, datas, strikes, level0, fails, before):
        self._refused(w, i, hits, has_photos, strikes, level0, fails, 1)

    def ck_refuse0(self, w, i, e, recs, hits, has_photos, datas, strikes, level0, fails, before):
        self._refused(w, i, hits, has_photos, strikes, level0, fails, 0)

    def ck_suggest(self, w, i, e, recs, hits, has_photos, datas, strikes, level0, fails, before):
        if not any(d.startswith("clients:frompost") for d in datas):
            fails.append("R không có nút thêm khách")
        self._nothing(i, hits, has_photos, fails)

    def ck_search(self, w, i, e, recs, hits, has_photos, datas, strikes, level0, fails, before):
        self._nothing(i, hits, has_photos, fails)
        self._no_strike(strikes, fails)
        if not self.searches:
            fails.append("R tìm kiếm không chạy")
        for k, old in w["ud0"].items():
            if repr(self.ud(w["uid"]).get(k)) != old:
                fails.append(f"R {k} bị đổi")
        if not set(e.extra) <= {p for r in recs for p in r[1]}:
            fails.append("R ảnh chờ bị mất")

    def ck_fixask(self, w, i, e, recs, hits, has_photos, datas, strikes, level0, fails, before):
        self._nothing(i, hits, has_photos, fails)
        self._no_strike(strikes, fails)
        if not any(d.startswith("paste:fix") for d in datas):
            fails.append("R không có nút đây là câu sửa")

    def ck_beside(self, w, i, e, recs, hits, has_photos, datas, strikes, level0, fails, before):
        # SEC-R20 Q1/Q5 (Khanh 20/11): a line off topic next to a post just sent is not joined, costs no strike, gets
        # the Q1 sentence (moderation/broker_offtopic.redirect_beside_text) and no "đây là câu sửa" button.
        from moderation import broker_offtopic
        self._nothing(i, hits, has_photos, fails)
        self._no_strike(strikes, fails)
        if any(d.startswith("paste:fix") for d in datas):
            fails.append("R hiện nút câu sửa cho câu lạc đề cạnh bài")
        if i.mark and any(i.mark in r[0] for r in recs):
            fails.append("R câu lạc đề bị ghép vào bài")
        expected = broker_offtopic.redirect_beside_text("vi")
        if not any((m.get("text") or "") == expected for m in self.outbox):
            fails.append("R không trả câu Q1 ghi nhận bài rồi từ chối")

    def ck_dupask(self, w, i, e, recs, hits, has_photos, datas, strikes, level0, fails, before):
        self._no_strike(strikes, fails)
        if not any(d.startswith("dup:") for d in datas):
            fails.append("R không đi màn hỏi trùng")

    def ck_rep(self, w, i, e, recs, hits, has_photos, datas, strikes, level0, fails, before):
        mark = i.mark or w["posts"].get(e.to)
        n = sum(mark in r[0] for r in recs)
        if n != e.n:
            fails.append(f"R mong {e.n} bản, thấy {n}")
        self._no_strike(strikes, fails)

    def ck_hl(self, w, i, e, recs, hits, has_photos, datas, strikes, level0, fails, before):
        got = db.get_listing(w["prot"]["A"])["parsed"].get("highlights") or []
        if not any("trường học" in h for h in got):
            fails.append(f"R không nhận làm điểm nổi bật: {got}")
        self._no_strike(strikes, fails)
        if any(d.startswith("paste:fix") for d in datas):
            fails.append("R hiện nút câu sửa lúc đang hỏi trường")

    def ck_flow(self, w, i, e, recs, hits, has_photos, datas, strikes, level0, fails, before):
        if any(d.startswith("paste:fix") for d in datas):
            fails.append("R hiện nút câu sửa lúc đang hỏi trường")
        if not getattr(e, "allow", ()):
            self._nothing(i, hits, has_photos, fails)
        self._no_strike(strikes, fails)

    ck_blocked = ck_limit = ck_flow

    def ck_cap(self, w, i, e, recs, hits, has_photos, datas, strikes, level0, fails, before):
        if len(self._one(w["prot"]["A"])[2]) != MAX_PHOTOS:
            fails.append("R số ảnh căn đầy bị đổi")

    def ck_receipt(self, w, i, e, recs, hits, has_photos, datas, strikes, level0, fails, before):
        if not any(d.startswith("pay") for d in datas):
            fails.append("R không hỏi biên lai")

    def ck_guided_photo(self, w, i, e, recs, hits, has_photos, datas, strikes, level0, fails, before):
        got = (self.ud(w["uid"]).get("guided") or {}).get("answers", {}).get("photos") or []
        buf = (_buffers.get(w["uid"]) or {}).get("photos") or []
        if not set(i.photos) <= set(got) | set(buf):
            fails.append(f"R ảnh không vào bước ảnh: {got}")

    def log(self, cid, e, fails, facts):
        path = os.environ.get("MATRIX_LOG")
        status = "nr" if isinstance(e, NR) else "red" if fails else "green"
        if path:
            with open(path, "a", encoding="utf-8") as f:
                f.write(json.dumps({"cell": cid, "status": status, "fails": fails, "facts": facts},
                                   ensure_ascii=False, default=str) + "\n")
        if isinstance(e, NR):
            self.skipTest("CHƯA CÓ LUẬT")
        self.assertEqual(fails, [], f"{cid}: {facts}")

    # -- old buttons, scripted --------------------------------------------------------------
    def data_of(self, prefix, mark=0):
        hits = [d for d in self.datas(mark) if d.startswith(prefix)]
        assert hits, (prefix, self.datas(0))
        return hits[-1]

    async def press(self, uid, data):
        mark = len(self.outbox)
        q = await self.cb(uid, data)
        await self.close_windows(uid)
        return bool(self.outbox[mark:]) or any(a for a in q.answered)

    async def fix_button(self, uid):
        await self.text(uid, "Cần thuê 2PN Sơn Trà 10tr")
        return self.data_of("paste:fix")

    async def late_question(self, uid):
        """A waits, B is a kept draft after it, a captionless photo asks which post.
        Khanh 01/12: within 10 minutes of B the photo goes to B at once (no question, cells S10__p_none ...), so the
        question these old buttons answer comes only past 10 minutes, after the FIX5b quiet hold runs out."""
        await self.summary_waiting(uid)
        self.clock.advance(1)
        await self.hand_text(uid, TEXT_B)
        self.clock.now = self.kept(uid)[0]["created_at"] + 601
        await self.photo(uid, "x1")
        await self.close_windows(uid)
        held = feat_intake._quiet_photos.get(uid)
        if held is not None:
            self.clock.advance(feat_intake.QUIET_PHOTO_WINDOW + 1)
            await feat_intake._quiet_photos_expired(uid, self.ctx(uid), held)
        await self.close_windows(uid)

    async def run_button(self, bid):
        errs = _Errors()
        root = logging.getLogger()
        root.addHandler(errs)
        uid = self.broker(phone="0905000001")
        fails, facts = [], {}
        try:
            await getattr(self, "b_" + bid)(uid, fails)
        except Exception as ex:  # noqa: BLE001
            fails.append(f"I1 exception: {type(ex).__name__}: {ex}"[:200])
        finally:
            root.removeHandler(errs)
        if errs.seen:
            fails.append(f"I1 lỗi ghi log: {errs.seen[0]}")
        facts.update(records=[(r[0][:40], r[1]) for r in self.recs(uid)],
                     last=[(m.get("text") or "")[:70] for m in self.outbox[-3:]])
        self.log(bid, CELLS[bid][3], fails, facts)

    async def b_B01(self, uid, fails):
        lid = await self.summary_waiting(uid)
        d = await self.fix_button(uid)
        if not await self.press(uid, d):
            fails.append("I2 không phản hồi")
        if db.get_listing(lid)["parsed"]["price_vnd"] != 10_000_000.0:
            fails.append("R câu sửa không vào căn A")

    async def b_B02(self, uid, fails):
        lid = await self.summary_waiting(uid)
        d = await self.fix_button(uid)
        await self.press(uid, d)
        one = self._one(lid)
        await self.press(uid, d)
        if self._one(lid) != one:
            fails.append("R lần bấm thứ hai đổi căn")

    async def b_B03(self, uid, fails):
        lid = await self.summary_waiting(uid)
        d = await self.fix_button(uid)
        self.ud(uid).pop("confirming")
        one = self._one(lid)
        if not await self.press(uid, d):
            fails.append("I2 không phản hồi")
        if self._one(lid) != one:
            fails.append("R căn đổi sau khi hết tóm tắt")

    async def b_B04(self, uid, fails):
        await self.summary_waiting(uid)
        d = await self.fix_button(uid)
        self.ud(uid)["confirming"]["awaiting_highlights"] = True
        if not await self.press(uid, d):
            fails.append("I2 không phản hồi")

    async def b_B05(self, uid, fails):
        await self.late_question(uid)
        d = self.data_of("paste:cur")
        lid = self.ud(uid)["confirming"]["listing_id"]
        # Khanh 01/12 (popup, spec mục 6): A is saved after the question; the late tap asks Có/Không, A not changed yet.
        await self.press(uid, f"cfm:save:{lid}")
        one = self._one(lid)
        mark = len(self.outbox)
        if not await self.press(uid, d):
            fails.append("I2 không phản hồi")
        if self._one(lid) != one:
            fails.append("R căn đổi trước khi môi giới trả lời Có")
        labels = [b.text.strip() for m in self.outbox[mark:]
                  for row in (getattr(m.get("markup"), "inline_keyboard", None) or []) for b in row]
        if not (any(t.startswith("Có") for t in labels) and any(t.startswith("Không") for t in labels)):
            fails.append("R không hỏi Có/Không thêm ảnh vào căn đã lưu")

    async def b_B06(self, uid, fails):
        await self.late_question(uid)
        d = self.data_of("paste:cur")
        a_id = self.ud(uid)["confirming"]["listing_id"]
        other = self.stored(uid, text=TEXT_B.replace("3PN", "4PN"), photos=("pz",), status="draft")
        self.ud(uid)["confirming"]["listing_id"] = other
        await self.press(uid, d)
        if "x1" in (db.get_listing(other).get("photo_file_ids") or []):
            fails.append(f"R ảnh hỏi lúc A chờ lại vào căn khác (A là {a_id})")

    async def b_B07(self, uid, fails):
        await self.late_question(uid)
        lid = self.ud(uid)["confirming"]["listing_id"]
        db.update_listing(lid, photo_file_ids=[f"c{i}" for i in range(MAX_PHOTOS)])
        d = self.data_of("paste:cur")
        mark = len(self.outbox)
        await self.press(uid, d)
        if not self.outbox[mark:]:
            fails.append("I3 ảnh mất im lặng")

    async def b_B08(self, uid, fails):
        await self.late_question(uid)
        d = self.data_of("paste:pick")
        for k in self.kept(uid):
            db.delete_paste_draft(k["id"], uid)
        if not await self.press(uid, d):
            fails.append("I2 không phản hồi")

    async def b_B09(self, uid, fails):
        await self.late_question(uid)
        d = self.data_of("paste:pick")
        await self.press(uid, d)
        await self.press(uid, d)
        ids = [p for r in self.recs(uid) for p in r[1]]
        if ids.count("x1") != 1:
            fails.append(f"R ảnh ở {ids.count('x1')} chỗ")

    async def b_B10(self, uid, fails):
        await self.late_question(uid)
        d = self.data_of("paste:pick")
        with self.at_limit(uid):
            await self.press(uid, d)
        ids = [p for r in self.recs(uid) for p in r[1]]
        if "x1" not in ids:
            fails.append("I3 ảnh đang giữ mất sau khi báo hết hạn mức")

    async def b_B11(self, uid, fails):
        await self.late_question(uid)
        d = self.data_of("paste:new")
        await self.press(uid, d)
        await self.press(uid, d)
        ids = [p for r in self.recs(uid) for p in r[1]]
        if ids.count("x1") > 1:
            fails.append("R ảnh thành hai bản")

    async def b_B12(self, uid, fails):
        await self.late_question(uid)
        ds = [d for d in self.datas(0) if d.startswith("paste:") and "cancel" in d]
        if not ds:
            return fails.append("R câu hỏi không có nút hủy, ô này không chạy được")
        await self.press(uid, ds[-1])
        if not await self.press(uid, ds[-1]):
            fails.append("I2 lần hai không phản hồi")

    async def b_B13(self, uid, fails):
        if not await self.press(uid, "clients:frompost"):
            fails.append("I2 không phản hồi")

    async def b_B14(self, uid, fails):
        await self.hand_text(uid, INPUTS["t_renter"].text)
        btn = self.data_of("clients:frompost")
        await self.press(uid, btn)
        if not await self.press(uid, btn):
            fails.append("I2 không phản hồi lần hai")

    async def b_B15(self, uid, fails):
        lid = await self.summary_waiting(uid)
        await self.text(uid, INPUTS["t_renter"].text)
        await self.press(uid, self.data_of("clients:frompost"))
        self.assert_a_untouched(lid)

    async def b_B16(self, uid, fails):
        w = {"uid": uid, "prot": {}, "posts": {}}
        await self.st_recent(w)
        await self.photo(uid, "x1", caption=INPUTS["p_full"].text)
        await self.close_windows(uid)
        if [d for d in self.datas(0) if d.startswith("stray:")]:
            fails.append("R vẫn hỏi ảnh căn gần nhất dù chú thích là bài đầy đủ")
        if INPUTS["p_full"].mark not in " ".join(r[0] for r in self.recs(uid)):
            fails.append("I3 chú thích đầy đủ không thành bài mới")
        if "x1" in db.get_listing(w["prot"]["L"])["photo_file_ids"]:
            fails.append("R ảnh của bài mới vào căn cũ")

    async def b_B17(self, uid, fails):
        w = {"uid": uid, "prot": {}, "posts": {}}
        await self.st_recent(w)
        await self.photo(uid, "x1")
        await self.close_windows(uid)
        d = self.data_of("stray:yes")
        self.ud(uid).pop("stray_photos", None)
        if not await self.press(uid, d):
            fails.append("I2 không phản hồi")

    async def b_B18(self, uid, fails):
        if not await self.press(uid, "buf:done"):
            fails.append("I2 không phản hồi")

    async def _receipt(self, uid, cap, fails):
        """DEBTGATE 52effc52 (Khanh 01/12): the bill button left the photo flow; a photo sent while in debt is
        never asked "is this a receipt?" (the old "Không phải biên lai" button no longer exists to be pressed)."""
        with patch.object(db, "unpaid_deals", lambda *a, **k: [{"id": 1, "fee_vnd": 100000}]):
            await self.photo(uid, "x1", caption=cap)
            await self.close_windows(uid)
        if [d for d in self.datas(0) if d.startswith("pay")]:
            fails.append("R DEBTGATE: luồng ảnh vẫn có nút biên lai")

    def fix_of(self, fails):
        ds = [d for d in self.datas(0) if d.startswith("paste:fix")]
        if not ds:
            fails.append("R không có nút đây là câu sửa")
        return ds[-1] if ds else None

    async def b_B21(self, uid, fails):
        lid = await self.summary_waiting(uid)
        await self.text(uid, INPUTS["t_lc"].text)
        d = self.fix_of(fails)
        if d:
            await self.press(uid, d)
            if db.get_listing(lid)["parsed"]["price_vnd"] != 13_000_000.0:
                fails.append("R câu sửa không vào căn A")

    async def b_B22(self, uid, fails):
        await self.open_basket(uid)
        await self.text(uid, INPUTS["t_lc"].text)
        d = self.fix_of(fails)
        if d:
            await self.press(uid, d)
            if not any(A_MARK in r[0] and INPUTS["t_lc"].mark in r[0] for r in self.recs(uid)):
                fails.append("R câu không vào bài trong giỏ")
        if self.strikes(uid):
            fails.append("R tính lỗi")

    async def b_B19(self, uid, fails):
        await self._receipt(uid, INPUTS["p_full"].text, fails)
        if INPUTS["p_full"].mark not in " ".join(r[0] for r in self.recs(uid)):
            fails.append("I3 chú thích đầy đủ mất sau khi bấm")

    async def b_B20(self, uid, fails):
        await self._receipt(uid, None, fails)
        if "x1" not in [p for r in self.recs(uid) for p in r[1]]:
            fails.append("I3 ảnh mất")


def _make(cid):
    async def t(self):
        if cid in BUTTONS:
            await self.run_button(cid)
        else:
            await self.run_cell(cid)
    t.__name__ = f"test_{cid}"
    return t


def _make_static(cid, why):
    def t(self):
        self.skipTest(why[:60])
    t.__name__ = f"test_{cid}"
    return t


for _cid, _c in CELLS.items():
    setattr(Matrix, f"test_{_cid}",
            _make_static(_cid, _c[3].why) if isinstance(_c[3], IMP) else _make(_cid))
