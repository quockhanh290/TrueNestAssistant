"""RENTEDMSG: a broker types "căn X của mình cho thuê rồi" -> offer one-tap marks on his own homes.

Never opens a new post. The tap goes through the existing buttons (rented:<id> -> feat_listings.mark_rented,
setstatus:<id>:deposited -> set_status_cb), so ownership is checked at the server by change_listing_status.
"""
import html

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

from db import rented_notice
from db import listing_rules
from core.utils import get_pronoun, fmt_price, webapp_url
from tgkit.keyboard_policy import MARKED_LABEL_MAX, MAX_BUTTONS, numbered_label, with_app_hint

_FILT = "s:a"


def _label(listing):
    p = listing.get("parsed") or {}
    name = listing_rules.listing_display_name(p)
    bits = [name]
    if p.get("floor_number"):
        bits.append(f"tầng {p['floor_number']}")
    return ", ".join(b for b in bits if b)


def _card(listing):
    p = listing.get("parsed") or {}
    line = _label(listing)
    if p.get("price_vnd"):
        line += f", {fmt_price(p['price_vnd'])}/tháng"
    if p.get("district"):
        line += f" ({p['district']})"
    return "🏠 " + line


def _mark_data(listing, status):
    from listings.feat_listings import _filter_callback
    filt = _filter_callback(_FILT)
    if status == "deposited":
        return f"setstatus:{listing['id']}:deposited:0:{filt}"
    return f"rented:{listing['id']}:0:{filt}"


def _list_button(text="📋 Xem danh sách căn"):
    from listings.feat_listings import _filter_callback
    return InlineKeyboardButton(text, callback_data=f"menu:list:0:{_filter_callback(_FILT)}")


def compose(uid, notice, targets):
    """(text, markup) for the broker's notice."""
    me = get_pronoun(uid)
    verb = "đã cọc" if notice["status"] == "deposited" else "đã cho thuê"
    live, already = targets["live"], targets["already"]
    named = bool(notice.get("building") or notice.get("floor") is not None or notice.get("unit"))
    if not live and already:
        return (f"Căn này đã được đánh dấu {'đã cọc' if notice['status'] == 'deposited' else 'đã cho thuê'} rồi, "
                f"{me} không cần làm gì thêm.\n" + "\n".join(_card(r) for r in already[:3]),
                InlineKeyboardMarkup([[_list_button()]]))
    # RENTDRAFT (29/11): tên/đường trong tin không khớp căn nào -> vẫn cho chạm chọn thẳng các căn mới nhất
    # (gồm nháp), luôn dạng danh sách để môi giới thấy đó là gợi ý, không phải căn em đã nhận ra.
    no_match = not live and bool(targets.get("others"))
    if no_match:
        live = targets["others"]
    if not live:
        return (f"Em chưa thấy căn nào của {me} khớp với tin này. "
                f"{me.capitalize()} mở danh sách căn để chọn nhé.",
                InlineKeyboardMarkup([[_list_button()]]))
    rows = []
    if len(live) == 1 and not no_match:
        r = live[0]
        text = f"{me.capitalize()} muốn đánh dấu căn này {verb} đúng không?\n\n{_card(r)}"
        rows.append([InlineKeyboardButton(
            "🔑 Đánh dấu đã cho thuê" if notice["status"] != "deposited" else "💰 Đánh dấu đã đặt cọc",
            callback_data=_mark_data(r, notice["status"]))])
        rows.append([_list_button("Không phải căn này")])
    else:
        # Khanh 16/11 (giữ Q2 11/11): 5 căn mới nhất + "Xem tất cả căn" = 6 nút; hàng mở app chỉ
        # thêm khi còn chỗ (≤4 căn). Tên đầy đủ đã có trong tin nhắn.
        live = live[:rented_notice.MAX_OFFERED]
        if no_match:
            text = (f"Em chưa thấy căn nào khớp đúng tên trong tin. Đây là {len(live)} căn mới nhất của {me}, "
                    f"chạm căn nào {verb} nhé.")
        elif named:
            text = f"{me.capitalize()} báo căn nào {verb} ạ? Chạm vào căn để đánh dấu."
        else:
            text = f"Em chưa rõ căn nào. Đây là {len(live)} căn mới nhất của {me}, chạm căn nào {verb} nhé."
        cards = []
        for number, r in enumerate(live, start=1):
            cards.append(f"{number}. {_card(r)}")
            rows.append([InlineKeyboardButton(
                ("🔑 " if notice["status"] != "deposited" else "💰 ")
                + numbered_label(number, _label(r), MARKED_LABEL_MAX),
                callback_data=_mark_data(r, notice["status"]))])
        text += "\n\n" + "\n".join(cards)
        rows.append([_list_button("📋 Xem tất cả căn")])
        if sum(len(r) for r in rows) < MAX_BUTTONS:
            rows = with_app_hint(rows, webapp_url("/listings"), keep_tail=1, force=True)
    return text, InlineKeyboardMarkup(rows)


def draft_label(row):
    """"Võ Nguyên Giáp · 8tr": the street (or the post's name) and price of a post waiting for photos."""
    from db import paste_drafts
    p = row.get("parsed")
    if p is None:
        from intake import parser as listing_parser
        p = listing_parser.parse_listing(row.get("raw_text") or "").get("fields") or {}
    street = str(p.get("street") or "").strip()
    if street and p.get("price_vnd"):
        return f"{street} · {fmt_price(p['price_vnd'])}"
    return paste_drafts.photo_target_label(row) or "vừa gửi"


def compose_draft(uid, row):
    """FIX3 (28/11): the notice means a post still waiting for photos, not a home."""
    me = get_pronoun(uid)
    text = (f"Bài {draft_label(row)} đang chờ ảnh, chưa thành căn. "
            f"{me.capitalize()} bỏ bài này nhé?")
    return text, InlineKeyboardMarkup([[
        InlineKeyboardButton("Bỏ bài này", callback_data=f"paste:rentdrop:{row['id']}"),
        InlineKeyboardButton("Giữ lại", callback_data=f"paste:rentkeep:{row['id']}")]])


async def handle_notice(update, uid, text):
    """True when the text was a rented notice and has been answered (the caller must stop)."""
    notice = rented_notice.read_notice(text, broker_id=uid)
    if not notice:
        return False
    if notice.get("draft_match"):
        msg, markup = compose_draft(uid, notice["draft_match"][0])
        await update.message.reply_text(msg, reply_markup=markup)
        return True
    targets = rented_notice.find_targets(uid, notice)
    msg, markup = compose(uid, notice, targets)
    await update.message.reply_text(msg, reply_markup=markup)
    return True
