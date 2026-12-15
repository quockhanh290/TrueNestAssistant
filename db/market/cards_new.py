"""NENLAM9 12/12: 9 loại thẻ mới của tab «Nên làm» (Khanh duyệt 12/12, bao-cao.md mục 3).

Hàm thuần: nhận tín hiệu đã đọc sẵn (db/market/signals.py), trả thẻ cùng dạng ``cards._base``.
Câu vi + en DÙNG NGUYÊN VĂN bản duyệt, chỉ thay số/tên. Nhãn nút lấy NHÃN ĐÃ CÓ trong code
(cặp vi/en đã có trong webapp/static/v3/i18n-en.js); nhãn đúng nghĩa hơn chờ Khanh duyệt.
Tiêu đề thẻ chỉ ghép dữ liệu (tên căn, tên khách, giá) hoặc nhãn chủ đề đã có (mk2.topic.*).
"""
from __future__ import annotations

import hashlib

from . import copy as _copy
from .cards import _base
from .copy import fmt_m, fmt_n

# Câu Khanh duyệt 12/12 (bao-cao.md mục 3, dòng 44–104), chỉ đổi số/tên thành chỗ trống.
NL_TEXT = {
    "demand": "{week_n} khách tuần qua tìm đúng loại căn này, đủ tiền; hôm qua {day_n} khách.",
    "budget_gap": "Khách của bạn trả tới {budget} tr, căn hợp nhất giá {price} tr. Bớt {gap} tr là gửi được ngay.",
    "lease_gap": "Căn bạn gửi {name} đòi thuê ít nhất {need} tháng, {name} chỉ cần {want}. Hỏi chủ nhà, hoặc gửi căn khác.",
    "unopened": "{n} khách chưa mở trang căn bạn gửi {days} ngày trước. Nhắn lại hôm nay, kèm 1 căn mới.",
    "photos": "Căn mới có {photos} ảnh, mà cứ {k} khách thì 1 xin xem thêm ảnh trước khi hỏi giá.",
    "lease_edge": "Cứ 10 khách thì {ask} hỏi thời hạn, cứ 10 tin chỉ {has} tin ghi. Cả {n} căn của bạn đều có: đưa lên dòng đầu bài.",
    "pets": "{n} khách tuần qua cần nuôi thú cưng, chỉ {per100}/100 tin ghi rõ cho nuôi. Bạn có {mine} căn cho nuôi: ghi rõ lên đầu bài.",
    "lease_end": "Hợp đồng hết sau {days} ngày. Hỏi chủ nhà gia hạn hay nhận khách mới, trước khi căn trống.",
    "result": "Bạn hạ {listing} từ {old} xuống {new} tr: trang căn được mở {after} lần, tuần trước đó {before}.",
}
NL_TEXT_EN = {
    "demand": "{week_n} renters looked for this kind of home last week with enough budget, {day_n} of them yesterday.",
    "budget_gap": "Your client can pay up to {budget}M; the closest home is {price}M. Take {gap}M off and you can send it today.",
    "lease_gap": "The home you sent {name} needs at least {need} months; {name} needs {want}. Ask the owner, or send another home.",
    "unopened": "{n} clients haven't opened the homes you sent {days} days ago. Follow up today with one new home.",
    "photos": "This home has only {photos} photos, and 1 in {k} renters asks for more photos before asking the price.",
    "lease_edge": "{ask} in 10 renters ask about the lease term, but only {has} in 10 listings states it. All {n} of your homes do: put it in the first line.",
    "pets": "{n} renters needed a pet-friendly home last week; only {per100} in 100 listings say pets are allowed. You have {mine} that do: say so in the first line.",
    "lease_end": "The lease ends in {days} days. Ask the owner about renewing or a new tenant before the home goes empty.",
    "result": "You cut the {listing} from {old}M to {new}M: its page was opened {after} times, up from {before}.",
}

# Tiếng Anh khi số đếm = 1 (Khanh duyệt 12/12: số ít/số nhiều; n > 1 giữ nguyên văn câu trên).
NL_TEXT_EN_ONE = {
    "unopened": "1 client hasn't opened the homes you sent {days} days ago. Follow up today with one new home.",
    "lease_edge": "{ask} in 10 renters ask about the lease term, but only {has} in 10 listings states it. Your only home does: put it in the first line.",
    "pets": "{n} renters needed a pet-friendly home last week; only {per100} in 100 listings say pets are allowed. You have 1 that does: say so in the first line.",
    "photos": "This home has only 1 photo, and 1 in {k} renters asks for more photos before asking the price.",
    "result": "You cut the {listing} from {old}M to {new}M: its page was opened 1 time, up from {before}.",
}

# Nhãn nút: nhãn đã có trong code (vi -> en theo i18n-en.js) + 5 nhãn mới Khanh duyệt 12/12.
BUTTONS = {
    "post": ("Bài đăng", "Post"),
    "price": ("Sửa giá", "Edit price"),
    "send": ("Gửi khách", "Send to client"),
    "client": ("Xem khách", "View client"),
    "photos": ("Thêm ảnh", "Add photos"),
    "listing": ("Xem căn", "View listing"),
    "post_it": ("Đăng bài", "Post it"),
    "client_homes": ("Căn hợp với {name}", "Homes for {name}"),
    "follow_up": ("Nhắn lại", "Follow up"),
    "ask_owner": ("Hỏi chủ nhà", "Ask the owner"),
    "post_lease": ("Đăng bài có thời hạn", "Post with the lease term"),
}
BUTTON_OF = {"demand": "post_it", "budget_gap": "price", "lease_gap": "client_homes", "unopened": "follow_up",
             "photos": "photos", "lease_edge": "post_lease", "pets": "post", "lease_end": "ask_owner", "result": "listing"}

# Lớp trộn (bao-cao.md mục 4): a khách cụ thể · b đổi theo ngày · c giá · d sửa tin · e thẻ tuần.
LAYER = {"budget_gap": "a", "lease_gap": "a", "unopened": "a", "lease_end": "a",
         "demand": "b", "send": "b2",
         "price": "c", "threshold": "c",
         "photos": "d", "fields": "d",
         "lease_edge": "e", "pets": "e", "post": "e", "result": "e"}

N5_DAY_MIN, N5_WEEK_MIN = 3, 10          # ≥ 3 bài hôm qua hoặc ≥ 10 bài 7 ngày
N6_GAP_MAX = 1.0                         # trần ngân sách thấp hơn giá căn ≤ 1 tr
N7_HOURS = 48                            # trang /s/ gửi ≥ 48 giờ mà 0 lượt mở
FEW_PHOTOS = 5                           # = db.funnel.FEW_PHOTOS (kiểm trong test)
N1_ASK_MIN = 20.0                        # % khách xin ảnh tối thiểu để câu «cứ k khách thì 1» có nghĩa (k ≤ 5)
N3A_GAP_MIN = 3                          # khách hỏi hơn tin ghi ít nhất 3/10
N9_MIN_RENTERS, N9_MAX_PER100 = 10, 10   # ≥ 10 khách cần nuôi, ≤ 10/100 tin cho nuôi
N10_DAYS = 45                            # hợp đồng hết trong ≤ 45 ngày


def _t(kind, lang, one=False, **values):
    if lang == "en":
        return (NL_TEXT_EN_ONE[kind] if one else NL_TEXT_EN[kind]).format(**values)
    return NL_TEXT[kind].format(**values)


def _btn(kind, lang, **values):
    vi, en = BUTTONS[BUTTON_OF[kind]]
    return (en if lang == "en" else vi).format(**values)


def _money(value, lang):
    return fmt_m(value, lang) + ("M" if lang == "en" else " tr")


def _card(kind, key, ids, title, why, target, nums, lang, **btn):
    card = _base(kind, ids, title, why, _btn(kind, lang, **btn), "", target, None, nums)
    card["key"] = key
    card["layer"] = LAYER[kind]
    card["sig"] = hashlib.sha1(why.encode("utf-8")).hexdigest()[:12]
    return card


def _bed_short(bed, lang):
    if lang == "en":
        return _copy.MARKET_TEXT_EN.get(f"mk2.bed.{bed}", str(bed))
    return {"studio": "Studio", "1": "1PN", "2": "2PN", "3+": "3PN+"}.get(bed, str(bed))


def demand_card(sig, lang="vi"):
    """N5: sig = {listing, days: [(iso, n)…7], day_n, week_n}."""
    if not sig or (sig["day_n"] < N5_DAY_MIN and sig["week_n"] < N5_WEEK_MIN):
        return None
    lst = sig["listing"]
    days = [{"day": f"{int(d[8:10])}/{int(d[5:7])}", "n": n} for d, n in sig["days"]]
    return _card("demand", str(lst["id"]), [lst["id"]], f"{_copy.listing_title(lst['title'], lang)} · {_money(lst['price_m'], lang)}",
                 _t("demand", lang, week_n=fmt_n(sig["week_n"], lang), day_n=fmt_n(sig["day_n"], lang)),
                 f"/listings/{lst['id']}/post", {"days": days, "day_n": sig["day_n"], "week_n": sig["week_n"]}, lang)


def budget_gap_card(sig, lang="vi"):
    """N6: sig = {client: {id, name}, listing, budget_m, gap_m}."""
    if not sig or not (0 < sig["gap_m"] <= N6_GAP_MAX + 1e-9):
        return None
    c, lst = sig["client"], sig["listing"]
    return _card("budget_gap", str(c["id"]), [lst["id"]], f"{c['name']} · {_copy.listing_title(lst['title'], lang)}",
                 _t("budget_gap", lang, budget=fmt_m(sig["budget_m"], lang), price=fmt_m(lst["price_m"], lang),
                    gap=fmt_m(round(sig["gap_m"], 1), lang)),
                 f"/listings/{lst['id']}/edit?field=price_vnd",
                 {"budget": sig["budget_m"], "price": lst["price_m"], "gap": round(sig["gap_m"], 1)}, lang)


def lease_gap_card(sig, lang="vi"):
    """N3b: sig = {client: {id, name}, listing, want, need}."""
    if not sig or not sig.get("want") or not sig.get("need") or sig["want"] >= sig["need"]:
        return None
    c, lst = sig["client"], sig["listing"]
    return _card("lease_gap", f"{c['id']}:{lst['id']}", [lst["id"]], f"{c['name']} · {_copy.listing_title(lst['title'], lang)}",
                 _t("lease_gap", lang, name=c["name"], need=fmt_n(sig["need"], lang), want=fmt_n(sig["want"], lang)),
                 f"/clients/{c['id']}/matches", {"want": sig["want"], "need": sig["need"]}, lang, name=c["name"])


def unopened_card(sig, lang="vi"):
    """N7: sig = {clients: [{id, name, days}…], days}."""
    if not sig or not sig.get("clients"):
        return None
    clients = sig["clients"]
    names = ", ".join(c["name"] for c in clients[:2]) + (f" +{len(clients) - 2}" if len(clients) > 2 else "")
    target = f"/clients/{clients[0]['id']}" if len(clients) == 1 else "/clients"
    return _card("unopened", "", [], names,
                 _t("unopened", lang, len(clients) == 1, n=fmt_n(len(clients), lang), days=fmt_n(sig["days"], lang)), target,
                 {"n": len(clients), "days": sig["days"],
                  "clients": [{"name": c["name"], "days": c["days"]} for c in clients[:3]]}, lang)


def photos_card(sig, lang="vi"):
    """N1: sig = {listing, photos, ask_pct} (ask_pct = % khách xin thêm ảnh tuần qua)."""
    if not sig or sig["photos"] >= FEW_PHOTOS or not sig.get("ask_pct") or sig["ask_pct"] < N1_ASK_MIN:
        return None
    lst = sig["listing"]
    k = max(1, round(100.0 / sig["ask_pct"]))
    return _card("photos", str(lst["id"]), [lst["id"]], f"{_copy.listing_title(lst['title'], lang)} · {_money(lst['price_m'], lang)}",
                 _t("photos", lang, sig["photos"] == 1, photos=fmt_n(sig["photos"], lang), k=fmt_n(k, lang)),
                 f"/listings/{lst['id']}/edit", {"photos": sig["photos"], "min": FEW_PHOTOS, "k": k}, lang)


def lease_edge_card(sig, lang="vi"):
    """N3a (thẻ tuần): sig = {ask_pct, field_pct, n, first_id} — n căn, tất cả đều ghi thời hạn."""
    if not sig or not sig.get("n") or sig.get("ask_pct") is None or sig.get("field_pct") is None:
        return None
    ask, has = round(sig["ask_pct"] / 10.0), round(sig["field_pct"] / 10.0)
    if ask - has < N3A_GAP_MIN:
        return None
    return _card("lease_edge", "", [sig["first_id"]], _copy.text("mk2.topic.lease_term", lang),
                 _t("lease_edge", lang, sig["n"] == 1, ask=fmt_n(ask, lang), has=fmt_n(has, lang), n=fmt_n(sig["n"], lang)),
                 f"/listings/{sig['first_id']}/post", {"ask": ask, "has": has, "n": sig["n"]}, lang)


def pets_card(sig, lang="vi"):
    """N9 (thẻ tuần, chủ đề thú cưng): sig = {renters, per100, need_per100, mine, first_id}."""
    if not sig or not sig.get("mine") or sig["renters"] < N9_MIN_RENTERS or sig["per100"] > N9_MAX_PER100:
        return None
    return _card("pets", "pets", [sig["first_id"]], _copy.text("mk2.topic.pets", lang),
                 _t("pets", lang, sig["mine"] == 1, n=fmt_n(sig["renters"], lang), per100=fmt_n(sig["per100"], lang),
                    mine=fmt_n(sig["mine"], lang)),
                 f"/listings/{sig['first_id']}/post",
                 {"need_per100": sig["need_per100"], "per100": sig["per100"], "mine": sig["mine"]}, lang)


def lease_end_card(sig, lang="vi"):
    """N10: sig = {deal_id, listing, months, days_left}."""
    if not sig or not (0 < sig["days_left"] <= N10_DAYS):
        return None
    lst = sig["listing"]
    return _card("lease_end", str(sig["deal_id"]), [lst["id"]], _copy.listing_title(lst["title"], lang),
                 _t("lease_end", lang, days=fmt_n(sig["days_left"], lang)), f"/listings/{lst['id']}",
                 {"months": sig["months"], "days_left": sig["days_left"]}, lang)


def result_card(sig, lang="vi"):
    """N11: sig = {listing, old_m, new_m, before, after} — chỉ khi lượt mở tăng (câu en nói «up from»)."""
    if not sig or sig["new_m"] >= sig["old_m"] or sig["after"] <= sig["before"]:
        return None
    lst = sig["listing"]
    if lang == "en":
        label = _copy.bed_in_district(_bed_short(lst["bed"], "en"), lst["district"], "en")
    else:
        label = f"{_bed_short(lst['bed'], 'vi')} {lst['district']}"
    return _card("result", str(lst["id"]), [lst["id"]], _copy.listing_title(lst["title"], lang),
                 _t("result", lang, sig["after"] == 1, listing=label, old=fmt_m(sig["old_m"], lang), new=fmt_m(sig["new_m"], lang),
                    after=fmt_n(sig["after"], lang), before=fmt_n(sig["before"], lang)),
                 f"/listings/{lst['id']}", {"before": sig["before"], "after": sig["after"],
                                            "old": sig["old_m"], "new": sig["new_m"]}, lang)


def new_cards(signals, lang="vi"):
    """Mọi thẻ mới bật được từ bộ tín hiệu; chưa trộn, chưa chống lặp."""
    out = []
    builders = (("budget_gap", budget_gap_card), ("lease_gap", lease_gap_card), ("unopened", unopened_card),
                ("lease_end", lease_end_card), ("demand", demand_card), ("photos", photos_card),
                ("lease_edge", lease_edge_card), ("pets", pets_card), ("result", result_card))
    for name, fn in builders:
        items = signals.get(name)
        for sig in (items if isinstance(items, list) else [items]):
            card = fn(sig, lang) if sig else None
            if card:
                out.append(card)
    return out
