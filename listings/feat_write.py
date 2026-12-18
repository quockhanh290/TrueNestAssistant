"""FB post writer (5 languages)."""
import asyncio
import html
import logging
import time

from telegram import InlineKeyboardButton, InlineKeyboardMarkup, InputMediaPhoto, Update
from tgkit.keyboard_policy import cap_rows, item_budget, with_app_hint
from telegram.ext import ContextTypes

from core import config
import db
from intake import parser as listing_parser
from ai import translate
from intake.normalize import normalize_phone
from listings.listing_labels import amenities as display_amenities, fields as listing_labels
from listings.post_template import PTYPE_VI, PTYPE_EN, PTYPE_KO, PTYPE_ZH, PTYPE_RU, FURN_VI, FURN_EN, FURN_KO, FURN_ZH, FURN_RU

from core.utils import (
    menu_button_keyboard, STATUS_EMOJI, STATUS_LABEL, LIST_FILTERS,
    CLIENT_STATUS_EMOJI, CLIENT_STATUS_LABEL,
    COMPLETENESS_FIELDS, completeness_score, freshness_badge, get_pronoun,
    DISTRICT_CODES, PRICE_RANGES, BR_OPTIONS,
    _parse_filter_str, _build_filter_str, _filters_to_search,
    _describe_ui_filters, rel_time, parse_listing_cb,
    _buffers, COLLECT_WINDOW, _media_groups, MEDIA_GROUP_WINDOW,
    _addphoto_pending, ADD_PHOTO_WINDOW,
    natural_delay, PROCESSING_HINTS, react_heart,
    maybe_send_hint, maybe_send_hint_to_chat,
    fmt_price, listing_line, _confirm_summary,
)
from core.utils import webapp_url, send_soft_signal

log = logging.getLogger("linh")

_write_post_pending = set()

def _legacy_generate_post(listing, lang="vi", use_translation=True):
    """Build a Facebook-ready post from a listing dict.

    lang: 'vi' | 'en' | 'ko' | 'zh' | 'ru' | 'both' (vi+en) | 'all'.
    Only includes fields that have values.
    """
    if lang == "all":
        sections = [generate_post(listing, section_lang)
                    for section_lang in ("vi", "en", "ko", "zh", "ru")]
        return "\n\n---\n\n".join(sections)
    p = dict(listing["parsed"])
    if use_translation and lang in ("en", "ko", "zh", "ru"):
        stored_translation = translate.translate_listing(
            listing["id"], lang, include_fallback_label=False)
        p = translate.merge_stored_translation(p, lang, stored_translation)
    labels_vi = listing_labels(p, listing.get("status"), "vi")
    labels_en = listing_labels(p, listing.get("status"), "en")

    br = p.get("bedrooms")
    if br == 0.0:
        br_vi, br_en, br_ko, br_zh, br_ru = ("studio", "studio",
                                            "스튜디오", "单间", "студия")
    elif br:
        n = int(br)
        br_vi, br_en = f"{n}PN", f"{n}BR"
        br_ko, br_zh, br_ru = f"{n}BR", f"{n}房", f"{n}-комн."
    else:
        br_vi = br_en = br_ko = br_zh = br_ru = ""

    ptype = p.get("property_type") or ""
    ptype_vi = labels_vi["property_type"] or PTYPE_VI.get(ptype, "căn hộ")
    ptype_en = labels_en["property_type"] or PTYPE_EN.get(ptype, "apartment")
    ptype_ko = PTYPE_KO.get(ptype, "아파트")
    ptype_zh = PTYPE_ZH.get(ptype, "公寓")
    ptype_ru = PTYPE_RU.get(ptype, "квартира")

    loc = p.get("building_name") or p.get("district") or ""
    street = p.get("street") or ""
    district = p.get("district") or ""
    if street:
        address = street + (f", {district}" if district else "")
    else:
        address = loc

    price = p.get("price_vnd")
    price_vi = f"{fmt_price(price)}/tháng" if price else ""
    price_en = f"{fmt_price(price)} VND/month" if price else ""
    price_ko = f"{fmt_price(price)} VND/월" if price else ""
    price_zh = f"{fmt_price(price)} VND/月" if price else ""
    price_ru = f"{fmt_price(price)} VND/мес" if price else ""

    ba = p.get("bathrooms")
    area = p.get("area_m2")
    furn = p.get("furnishing")
    pet = p.get("pet_friendly")
    phone = p.get("primary_phone") or ""
    desc = (p.get("description") or "").strip()
    amenities = p.get("amenities") or []
    if isinstance(amenities, str):
        try:
            import json as _json
            amenities = _json.loads(amenities)
        except Exception:
            amenities = [amenities]
    amenities, _unused_views = display_amenities(p, "vi")
    amenities_en, _unused_views_en = display_amenities(p, "en")
    deposit = p.get("deposit_months")
    n_photos = len(p.get("photos") or [])

    # ---- shared title location: building + district ----
    _bld = p.get("building_name") or ""
    _dist = p.get("district") or ""
    if _bld and _dist:
        title_loc = f"{_bld}, {_dist}"
    else:
        title_loc = _bld or _dist

    # studio: bedrooms and property_type both say "studio" — avoid duplication
    _is_studio = (br == 0.0) or (ptype == "studio")

    def _deposit_text(lang):
        if not deposit:
            return ""
        n = deposit
        if lang == "vi":
            return f"(cọc {n} tháng)"
        if lang == "en":
            return f"({n}-month deposit)" if n != 1 else "(1-month deposit)"
        if lang == "ko":
            return f"(보증금 {n}개월)"
        if lang == "zh":
            return f"(押金{n}个月)"
        if lang == "ru":
            return f"(залог {n} мес.)"
        return ""

    def build_vi():
        br_part = "" if _is_studio else (f" {br_vi}" if br_vi else "")
        title = f"🏠 Cho thuê {ptype_vi}{br_part}"
        if title_loc:
            title += f" — {title_loc}"
        lines = [title, ""]
        if desc:
            lines.append(desc)
            lines.append("")
        if address:
            lines.append(f"📍 {address}")
        if price_vi:
            dep = _deposit_text("vi")
            lines.append(f"💰 {price_vi}" + (f" {dep}" if dep else ""))
        specs = []
        if br_vi:
            specs.append(f"🛏️ {br_vi}")
        if ba:
            specs.append(f"🛁 {int(ba)} WC")
        if area:
            specs.append(f"📐 {area:g}m²")
        if furn and furn in FURN_VI:
            specs.append(FURN_VI[furn])
        if specs:
            lines.append(" · ".join(specs))
        if amenities:
            lines.append(f"✨ {', '.join(amenities)}")
        if labels_vi["pet_policy"]:
            lines.append(f"🐾 {labels_vi['pet_policy']}")
        if n_photos:
            lines.append(f"📸 {n_photos} ảnh chi tiết")
        lines.append("")
        if phone:
            lines.append(f"📞 {phone} (Zalo/Call)")
        return "\n".join(lines).rstrip()

    def build_en():
        br_part = "" if _is_studio else (f" {br_en}" if br_en else "")
        ptype_cap = ptype_en[:1].upper() + ptype_en[1:] if ptype_en else ""
        title = f"🏠{br_part} {ptype_cap} for Rent"
        if title_loc:
            title += f" — {title_loc}"
        lines = [title, ""]
        if desc:
            lines.append(desc)
            lines.append("")
        if address:
            lines.append(f"📍 {address}")
        if price_en:
            dep = _deposit_text("en")
            lines.append(f"💰 {price_en}" + (f" {dep}" if dep else ""))
        specs = []
        if br_en:
            specs.append(f"🛏️ {br_en}")
        if ba:
            specs.append(f"🛁 {int(ba)} BA")
        if area:
            specs.append(f"📐 {area:g}sqm")
        if furn and furn in FURN_EN:
            specs.append(FURN_EN[furn])
        if specs:
            lines.append(" · ".join(specs))
        if amenities_en:
            lines.append(f"✨ {', '.join(amenities_en)}")
        if labels_en["pet_policy"]:
            lines.append(f"🐾 {labels_en['pet_policy']}")
        if n_photos:
            lines.append(f"📸 {n_photos} detailed photo"
                         + ("s" if n_photos != 1 else ""))
        lines.append("")
        if phone:
            lines.append(f"📞 {phone} (Zalo/Call)")
        return "\n".join(lines).rstrip()

    def build_ko():
        br_part = "" if _is_studio else (f" {br_ko}" if br_ko else "")
        # "Monarchy 2BR 아파트 임대 — Son Tra"
        if _bld:
            title = f"🏠 {_bld}{br_part} {ptype_ko} 임대"
            if _dist:
                title += f" — {_dist}"
        elif _dist:
            title = f"🏠 {_dist}{br_part} {ptype_ko} 임대"
        else:
            title = f"🏠{br_part} {ptype_ko} 임대"
        lines = [title, ""]
        if desc:
            lines.append(desc)
            lines.append("")
        if address:
            lines.append(f"📍 {address}")
        if price_ko:
            dep = _deposit_text("ko")
            lines.append(f"💰 {price_ko}" + (f" {dep}" if dep else ""))
        specs = []
        if br_ko:
            specs.append(f"🛏️ {br_ko}")
        if ba:
            specs.append(f"🛁 {int(ba)} BA")
        if area:
            specs.append(f"📐 {area:g}sqm")
        if furn and furn in FURN_KO:
            specs.append(FURN_KO[furn])
        if specs:
            lines.append(" · ".join(specs))
        if amenities:
            lines.append(f"✨ {', '.join(amenities)}")
        if pet is True:
            lines.append("🐾 반려동물 가능")
        elif pet is False:
            lines.append("🐾 반려동물 불가")
        if n_photos:
            lines.append(f"📸 상세 사진 {n_photos}장")
        lines.append("")
        if phone:
            lines.append(f"📞 {phone} (Zalo/Call)")
        return "\n".join(lines).rstrip()

    def build_zh():
        br_part = "" if _is_studio else br_zh  # e.g. "2房", no leading space
        title = f"🏠 出租{br_part}{ptype_zh}"
        if title_loc:
            title += f" — {title_loc}"
        lines = [title, ""]
        if desc:
            lines.append(desc)
            lines.append("")
        if address:
            lines.append(f"📍 {address}")
        if price_zh:
            dep = _deposit_text("zh")
            lines.append(f"💰 {price_zh}" + (f" {dep}" if dep else ""))
        specs = []
        if br_zh:
            specs.append(f"🛏️ {br_zh}")
        if ba:
            specs.append(f"🛁 {int(ba)}卫")
        if area:
            specs.append(f"📐 {area:g}平米")
        if furn and furn in FURN_ZH:
            specs.append(FURN_ZH[furn])
        if specs:
            lines.append(" · ".join(specs))
        if amenities:
            lines.append(f"✨ {', '.join(amenities)}")
        if pet is True:
            lines.append("🐾 可养宠物")
        elif pet is False:
            lines.append("🐾 不可养宠物")
        if n_photos:
            lines.append(f"📸 {n_photos}张详细照片")
        lines.append("")
        if phone:
            lines.append(f"📞 {phone} (Zalo/Call)")
        return "\n".join(lines).rstrip()

    def build_ru():
        br_part = "" if _is_studio else (f" {br_ru}" if br_ru else "")
        title = f"🏠 Сдаётся{br_part} {ptype_ru}"
        if title_loc:
            title += f" — {title_loc}"
        lines = [title, ""]
        if desc:
            lines.append(desc)
            lines.append("")
        if address:
            lines.append(f"📍 {address}")
        if price_ru:
            dep = _deposit_text("ru")
            lines.append(f"💰 {price_ru}" + (f" {dep}" if dep else ""))
        specs = []
        if br_ru:
            specs.append(f"🛏️ {br_ru}")
        if ba:
            specs.append(f"🛁 {int(ba)} ван.")
        if area:
            specs.append(f"📐 {area:g}м²")
        if furn and furn in FURN_RU:
            specs.append(FURN_RU[furn])
        if specs:
            lines.append(" · ".join(specs))
        if amenities:
            lines.append(f"✨ {', '.join(amenities)}")
        if pet is True:
            lines.append("🐾 Можно с животными")
        elif pet is False:
            lines.append("🐾 Без животных")
        if n_photos:
            lines.append(f"📸 {n_photos} детальных фото")
        lines.append("")
        if phone:
            lines.append(f"📞 {phone} (Zalo/Call)")
        return "\n".join(lines).rstrip()

    if lang == "en":
        return build_en()
    if lang == "ko":
        return build_ko()
    if lang == "zh":
        return build_zh()
    if lang == "ru":
        return build_ru()
    if lang == "both":
        return build_vi() + "\n\n---\n\n" + build_en()
    if lang == "all":
        sep = "\n\n---\n\n"
        return (build_vi() + sep + build_en() + sep + build_ko() + sep
                + build_zh() + sep + build_ru())
    return build_vi()


def generate_post(listing, lang="vi", use_translation=True):
    """Thin compatibility wrapper around the pure REGEN assembler."""
    if lang in ("all", "both"):
        langs = ("vi", "en", "ko", "zh", "ru") if lang == "all" else ("vi", "en")
        return f"\n\n---\n\n".join(generate_post(listing, item, use_translation) for item in langs)
    settings = (db.get_post_settings(listing.get("broker_id"))
                if listing.get("broker_id") is not None else None)
    return post_text_for_listing(listing, lang, settings, use_translation=use_translation)


def post_text_for_listing(listing, lang, settings=None, *, use_translation=True):
    """Shared translation-aware post formatter used by generate and regenerate."""
    from db.post_build import build_post_for_listing
    return build_post_for_listing(listing, lang, settings,
                                  use_translation=use_translation)


LANG_LABEL = {
    "vi": "🇻🇳 Việt",
    "en": "🇬🇧 Anh",
    "ko": "🇰🇷 Hàn",
    "zh": "🇨🇳 Trung",
    "ru": "🇷🇺 Nga",
}
LANG_ORDER = ["vi", "en", "ko", "zh", "ru"]


async def on_write_post_prompt(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """User tapped ✍️ Viết bài đăng — pick a listing that has a saved post."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    from db.listing_rules import POST_TARGET_STATUSES
    items = db.list_broker_listings_with_posts(
        uid, limit=item_budget(1), offset=0, statuses=POST_TARGET_STATUSES)
    kb = []
    item_lines = []
    for i, l in enumerate(items, start=1):
        langs = db.get_saved_post_langs(l["id"])
        lang_tag = f" ({'/'.join(langs)})" if langs else ""
        item_lines.append(f"{i}. {listing_line(l)}{lang_tag}")
        kb.append([InlineKeyboardButton(
            f"{i}. Lấy bài đăng", callback_data=f"writeview:{l['id']}:vi")])
    kb.append([InlineKeyboardButton("☰ Trang chính", callback_data="menu:back")])
    kb = with_app_hint(kb, webapp_url("/listings"), keep_tail=1, force=bool(items))
    await natural_delay(update)
    if items:
        text = (f"{get_pronoun(uid).capitalize()} muốn lấy bài đăng của căn nào? "
                f"Bài tiếng Việt được tự tạo khi {get_pronoun(uid)} thêm căn mới:\n\n"
                + "\n".join(item_lines))
    else:
        text = (f"{get_pronoun(uid).capitalize()} chưa có căn nào có bài đăng. "
                f"Bài đăng tiếng Việt được tự tạo khi {get_pronoun(uid)} thêm căn mới "
                "bằng 📝 Nhập căn cho thuê mới.")
    await q.edit_message_text(text, reply_markup=InlineKeyboardMarkup(kb))

POSTSET_LEVEL_LABELS = {"district": "Chỉ quận", "ward": "Quận + phường", "street": "Thêm tên đường", "full": "Đầy đủ"}
POSTSET_SWITCH_LABELS = {"show_deposit": "Cọc và thuê tối thiểu", "show_costs": "Chi phí", "show_terms": "Điều kiện thuê", "show_phone": "Số điện thoại"}

async def on_post_settings(update, ctx, screen="main"):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    data = q.data
    try:
        if data.startswith("postset:sw:"):
            _, _, key, raw = data.split(":")
            if key not in POSTSET_SWITCH_LABELS or raw not in ("0", "1"):
                raise ValueError
            db.update_post_settings(uid, {key: raw == "1"})
        elif data.startswith("postset:lvl:"):
            level = data.rsplit(":", 1)[1]
            if level not in POSTSET_LEVEL_LABELS:
                raise ValueError
            db.update_post_settings(uid, {"location_level": level})
    except (ValueError, KeyError):
        await q.edit_message_text("Lựa chọn cài đặt không hợp lệ. Em đã mở lại màn hình.")
        data = "postset:main"
    if data == "postset:levels":
        screen = "levels"
    elif data == "postset:main":
        screen = "main"
    settings = db.get_post_settings(uid)
    rows = []
    if screen == "levels":
        for key, label in POSTSET_LEVEL_LABELS.items():
            mark = "✅ " if settings["location_level"] == key else "⚪ "
            rows.append([InlineKeyboardButton(mark + label, callback_data=f"postset:lvl:{key}")])
        rows.append([InlineKeyboardButton("⬅️ Quay lại", callback_data="postset:main")])
    else:
        cur = POSTSET_LEVEL_LABELS[settings["location_level"]]
        rows.append([InlineKeyboardButton("📍 Địa chỉ: " + cur + " ›", callback_data="postset:levels")])
        for key, label in POSTSET_SWITCH_LABELS.items():
            mark = "✅ " if settings[key] else "⬜ "
            rows.append([InlineKeyboardButton(mark + label, callback_data=f"postset:sw:{key}:{0 if settings[key] else 1}")])
        rows.append([InlineKeyboardButton("⬅️ Quay lại", callback_data="menu:back")])
    await q.edit_message_text("Bài đăng hiện gì", reply_markup=InlineKeyboardMarkup(rows))


async def on_write_view(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    await _show_post_view(update, ctx)


async def _show_post_view(update: Update, ctx: ContextTypes.DEFAULT_TYPE, notice=None):
    """Show a listing's saved post with actions: copy, edit, add language."""
    q = update.callback_query
    # "writeview:<listing_id>:<lang>" or legacy "write:<listing_id>"
    rest = q.data.split(":", 1)[1]
    if q.data.startswith(("writeview:", "postregen:", "postregenok:")):
        listing_id, lang = rest.rsplit(":", 1)
    else:
        listing_id, lang = rest, "vi"
    uid = q.from_user.id
    l = db.get_listing(listing_id)
    if not l or l["broker_id"] != uid:
        await q.edit_message_text("Tin này không còn nữa.",
                                  reply_markup=menu_button_keyboard())
        return
    langs = db.get_saved_post_langs(listing_id)
    if not langs:
        await q.edit_message_text(
            "Căn này chưa có bài đăng.", reply_markup=menu_button_keyboard())
        return
    if lang not in langs:
        lang = langs[0]
    post = db.get_saved_post(listing_id, lang)
    from db import listing_rules
    is_outdated = listing_rules.posts_need_regeneration(uid, listing_id)
    pn = get_pronoun(uid)
    # language tabs (only if more than one language saved)
    kb = []
    if len(langs) > 1:
        tab_row = []
        for lg in langs:
            mark = "● " if lg == lang else ""
            tab_row.append(InlineKeyboardButton(
                f"{mark}{LANG_LABEL.get(lg, lg)}",
                callback_data=f"writeview:{listing_id}:{lg}"))
            if len(tab_row) == 3:
                kb.append(tab_row)
                tab_row = []
        if tab_row:
            kb.append(tab_row)
    kb.append([InlineKeyboardButton(
        "📋 Sao chép bài đăng",
        callback_data=f"writecopy:{listing_id}:{lang}")])
    kb.append([InlineKeyboardButton(
        "✏️ Sửa bài đăng",
        callback_data=f"writeedit:{listing_id}:{lang}")])
    kb.append([InlineKeyboardButton("⚙️ Bài đăng hiện gì", callback_data="postset:open")])
    if is_outdated:
        kb.append([InlineKeyboardButton("🔄 Tạo lại bài", callback_data=f"postregen:{listing_id}:{lang}")])
    # only offer "add language" if some language is still missing
    missing = [lg for lg in LANG_ORDER if lg not in langs]
    if missing:
        kb.append([InlineKeyboardButton(
            "🌐 Thêm ngôn ngữ",
            callback_data=f"writeaddlang:{listing_id}")])
    kb.append([InlineKeyboardButton("⬅️ Chọn căn khác",
                                    callback_data="menu:write")])
    copy_row = next(row for row in kb if row and row[0].callback_data.startswith("writecopy:"))
    edit_row = next(row for row in kb if row and row[0].callback_data.startswith("writeedit:"))
    regen_rows = [row for row in kb if row and row[0].callback_data.startswith("postregen:")]
    tail = [copy_row, edit_row] + regen_rows + [kb[-1]]
    kb = [row for row in kb if row not in tail] + tail
    if sum(len(row) for row in kb) > 6:
        kb = cap_rows(kb, more_url=webapp_url(
            f"/listings/{listing_id}/post"), keep_tail=4)
    banner = f"\n\n⚠️ Thông tin căn đã đổi" if is_outdated else ""
    if notice:
        post = post + f"\n\n" + notice
    await natural_delay(update)
    await q.edit_message_text(
        f"📝 Bài đăng ({LANG_LABEL.get(lang, lang)}) — {listing_line(l)}:\n\n"
        f"{post}{banner}",
        reply_markup=InlineKeyboardMarkup(kb))


_DROPPED_HEADER = "Em bỏ các dòng sau vì không phải thông tin căn — bấm ➕ để thêm lại:"
_MACHINE_WARNING = "⚠️ Câu này giống lời ra lệnh cho máy, em đã bỏ và không thêm lại được: «{text}»"
_DROPPED_SHOWN = 10          # dropped lines listed in one message (4096-character limit)
_DROPPED_CHARS = 240


def _clip(text, limit=_DROPPED_CHARS):
    text = " ".join(str(text or "").split())
    return text if len(text) <= limit else text[:limit - 1].rstrip() + "…"


def _desc_preview_view(listing_id, result):
    """SEC8 3.4: the preview text plus the dropped lines (machine lines with a warning, the others with ➕)."""
    text = "Xem trước mô tả:\n\n" + result["text"]
    rows, adds = [], []
    dropped = list(result.get("dropped") or [])
    if dropped:
        shown = dropped[:_DROPPED_SHOWN]
        lines = []
        for item in shown:
            if item.get("can_add"):
                adds.append(item)
                lines.append(f"{len(adds)}. {_clip(item.get('text'))}")
            elif item.get("warn"):
                lines.append(_MACHINE_WARNING.format(text=_clip(item.get("text"))))
            else:
                lines.append(f"– {_clip(item.get('text'))}")
        more = len(dropped) - len(shown)
        text += "\n\n" + _DROPPED_HEADER + "\n" + "\n".join(lines)
        if more > 0:
            text += f"\n… và {more} dòng nữa."
        buttons = [InlineKeyboardButton(f"➕ {n}", callback_data=f"postdescadd:{listing_id}:{int(item['index'])}")
                   for n, item in enumerate(adds, 1)]
        rows = [buttons[i:i + 4] for i in range(0, len(buttons), 4)]
    rows.append([
        InlineKeyboardButton("✅ Dùng", callback_data=f"postdescok:{listing_id}"),
        InlineKeyboardButton("❌ Hủy", callback_data=f"editfield:{listing_id}:description:0:s:a"),
    ])
    return text, InlineKeyboardMarkup(rows)


async def _typing_before_model(q):
    """SILENCE2 A2-style: show "typing" before a button that waits on the model (never raises)."""
    chat = getattr(getattr(q, "message", None), "chat", None)
    if chat is not None:
        await send_soft_signal("typing", chat)


async def on_post_use_as_description(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Show a source-derived draft without changing the saved description.
    ``postdescadd:<id>:<index>`` (SEC8) puts one dropped line back and shows the new draft."""
    q = update.callback_query
    await q.answer()
    adding = q.data.startswith("postdescadd:")
    rest = q.data.split(":", 1)[1]
    listing_id, _, index_text = rest.rpartition(":") if adding else (rest, "", "")
    l = db.get_listing(listing_id)
    if not l or l["broker_id"] != q.from_user.id or l.get("status") == "deleted":
        await q.edit_message_text("Tin này không còn nữa.", reply_markup=menu_button_keyboard())
        return
    from db import rawdesc
    await _typing_before_model(q)    # SILENCE2: the rewrite asks the model (seconds); "typing" first
    if adding:
        try:
            index = int(index_text)
        except ValueError:
            index = -1
        result = await asyncio.to_thread(rawdesc.add_back, q.from_user.id, listing_id, index)
    else:
        result = await asyncio.to_thread(rawdesc.preview_rewrite, q.from_user.id, listing_id)
    if not result["ok"]:
        await q.edit_message_text(result["error_vi"] or "Chưa tạo được bản nháp.",
                                  reply_markup=menu_button_keyboard())
        return
    await asyncio.to_thread(rawdesc.save_draft, q.from_user.id, listing_id, result["text"])
    text, markup = _desc_preview_view(listing_id, result)
    await q.edit_message_text(text, reply_markup=markup)


async def on_post_use_as_description_confirm(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    listing_id = q.data.split(":", 1)[1]
    from db import rawdesc
    result = await asyncio.to_thread(
        rawdesc.use_draft, q.from_user.id, listing_id, source="bot")
    back = InlineKeyboardMarkup([[InlineKeyboardButton(
        "↩️ Về phần chỉnh sửa", callback_data=f"editfield:{listing_id}:description:0:s:a")]])
    if not result["ok"]:
        await q.edit_message_text(result["error_vi"] or "Chưa viết lại được mô tả.",
                                  reply_markup=back if result["kind"] != "not_found" else menu_button_keyboard())
        return
    await q.edit_message_text("Đã dùng mô tả:\n\n" + result["text"], reply_markup=back)


async def on_post_regenerate(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    rest = q.data.split(":", 1)[1]
    listing_id, lang = rest.rsplit(":", 1)
    from db.listing_rules import regenerate_posts
    await _typing_before_model(q)
    result = await asyncio.to_thread(regenerate_posts, q.from_user.id, listing_id)
    if not result["ok"] and result["kind"] == "hand_edited":
        await q.edit_message_text(result["error_vi"], reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("✅ Vẫn tạo lại", callback_data=f"postregenok:{listing_id}:{lang}"),
            InlineKeyboardButton("❌ Hủy", callback_data=f"writeview:{listing_id}:{lang}"),
        ]]))
        return
    if not result["ok"]:
        await q.edit_message_text(result["error_vi"], reply_markup=menu_button_keyboard())
        return
    notice = f"\n".join(item.get("error_vi", "") for item in
                          result.get("skipped", []) + result.get("failed", [])
                          if item.get("error_vi"))
    await _show_post_view(update, ctx, notice=notice)


async def on_post_regenerate_confirm(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    rest = q.data.split(":", 1)[1]
    listing_id, lang = rest.rsplit(":", 1)
    from db.listing_rules import regenerate_posts
    await _typing_before_model(q)
    result = await asyncio.to_thread(regenerate_posts, q.from_user.id, listing_id, confirm=True)
    if not result["ok"]:
        await q.edit_message_text(result["error_vi"], reply_markup=menu_button_keyboard())
        return
    notice = f"\n".join(item.get("error_vi", "") for item in
                          result.get("skipped", []) + result.get("failed", [])
                          if item.get("error_vi"))
    await _show_post_view(update, ctx, notice=notice)


async def on_write_copy(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Send the saved post as a plain message for easy copying."""
    q = update.callback_query
    await q.answer()
    # "writecopy:<listing_id>:<lang>"
    rest = q.data.split(":", 1)[1]
    listing_id, lang = rest.rsplit(":", 1)
    uid = q.from_user.id
    l = db.get_listing(listing_id)
    if not l or l["broker_id"] != uid:
        await q.edit_message_text("Tin này không còn nữa.",
                                  reply_markup=menu_button_keyboard())
        return
    post = db.get_saved_post(listing_id, lang)
    if not post:
        await q.edit_message_text("Bài đăng này không còn tồn tại.",
                                  reply_markup=menu_button_keyboard())
        return
    await q.message.reply_text(post)
    await q.message.reply_text(
        "Sao chép đoạn trên để đăng nhé.",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton("⬅️ Về bài đăng",
                                 callback_data=f"writeview:{listing_id}:{lang}")
        ]]))


async def on_write_edit_prompt(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Ask the broker to send the edited post text."""
    q = update.callback_query
    await q.answer()
    # "writeedit:<listing_id>:<lang>"
    rest = q.data.split(":", 1)[1]
    listing_id, lang = rest.rsplit(":", 1)
    uid = q.from_user.id
    l = db.get_listing(listing_id)
    if not l or l["broker_id"] != uid:
        await q.edit_message_text("Tin này không còn nữa.",
                                  reply_markup=menu_button_keyboard())
        return
    ctx.user_data["editing_post"] = {
        "listing_id": listing_id,
        "lang": lang,
        "chat_id": q.message.chat_id,
    }
    edit_buttons = [[InlineKeyboardButton(
        "❌ Hủy", callback_data=f"writeview:{listing_id}:{lang}")]]
    await q.edit_message_text(
        f"Gửi bản sửa của bài đăng ({LANG_LABEL.get(lang, lang)}) cho em nhé ✏️\n"
        f"(gõ /huy để hủy)",
        reply_markup=InlineKeyboardMarkup(edit_buttons))


async def handle_edit_post(update, ctx, ep, text):
    """Broker sent edited post text — save it for that language."""
    uid = update.effective_user.id
    listing_id = ep.get("listing_id")
    lang = ep.get("lang", "vi")
    chat_id = ep.get("chat_id") or update.effective_chat.id
    ctx.user_data.pop("editing_post", None)
    # /huy cancels
    if text.strip() == "/huy":
        l = db.get_listing(listing_id)
        kb = InlineKeyboardMarkup([[
            InlineKeyboardButton(
                "⬅️ Về bài đăng",
                callback_data=f"writeview:{listing_id}:{lang}")
        ]]) if l else menu_button_keyboard()
        await ctx.bot.send_message(chat_id, "Đã hủy sửa bài đăng.",
                                   reply_markup=kb)
        return True
    from db import listing_rules
    result = listing_rules.save_post_edit(uid, listing_id, lang, text)
    if not result["ok"]:
        if result["kind"] == "empty":
            ctx.user_data["editing_post"] = ep
        await ctx.bot.send_message(chat_id, result["error_vi"],
                                   reply_markup=menu_button_keyboard() if result["kind"] == "not_found" else None)
        return True
    sync = (await asyncio.to_thread(translate.retranslate_posts, listing_id,
                                    result["retranslate"])
            if result["retranslate"] else {"translated": [], "kept": [],
                                             "failed": [], "notice_vi": ""})
    pn = get_pronoun(uid)
    notice_vi = sync.get("notice_vi", "")
    sync_note = f"\n{notice_vi}" if notice_vi else ""
    rows = [[InlineKeyboardButton(
        "👀 Xem bài đăng", callback_data=f"writeview:{listing_id}:{lang}")]]
    if sync.get("kept"):
        rows.insert(0, [InlineKeyboardButton(
            "🔄 Tạo lại", callback_data=f"postregen:{listing_id}:{lang}")])
    await ctx.bot.send_message(
        chat_id,
        f"Đã lưu bản sửa ({LANG_LABEL.get(lang, lang)}) rồi {pn} ✓"
        f"{sync_note}",
        reply_markup=InlineKeyboardMarkup(rows))
    return True


async def on_write_add_lang(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Show language picker for adding a new language version."""
    q = update.callback_query
    await q.answer()
    # "writeaddlang:<listing_id>"
    listing_id = q.data.split(":", 1)[1]
    uid = q.from_user.id
    l = db.get_listing(listing_id)
    if not l or l["broker_id"] != uid:
        await q.edit_message_text("Tin này không còn nữa.",
                                  reply_markup=menu_button_keyboard())
        return
    existing = set(db.get_saved_post_langs(listing_id))
    kb = []
    row = []
    for lg in LANG_ORDER:
        if lg in existing:
            continue
        row.append(InlineKeyboardButton(
            LANG_LABEL.get(lg, lg),
            callback_data=f"writegenlang:{listing_id}:{lg}"))
        if len(row) == 2:
            kb.append(row)
            row = []
    if row:
        kb.append(row)
    kb.append([InlineKeyboardButton(
        "⬅️ Về bài đăng",
        callback_data=f"writeview:{listing_id}:vi")])
    if not existing or len(kb) == 1:  # only the back button
        await q.edit_message_text(
            "Căn này đã có bài đăng bằng tất cả ngôn ngữ được hỗ trợ.",
            reply_markup=InlineKeyboardMarkup(kb))
        return
    await natural_delay(update)
    await q.edit_message_text(
        "Viết thêm bài đăng tiếng nào?",
        reply_markup=InlineKeyboardMarkup(kb))


async def on_write_gen_lang(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Generate a post in the chosen language and save it additionally
    (never overwrites other languages)."""
    q = update.callback_query
    await q.answer()
    # "writegenlang:<listing_id>:<lang>"
    rest = q.data.split(":", 1)[1]
    listing_id, lang = rest.rsplit(":", 1)
    uid = q.from_user.id
    from db.listing_rules import generate_post_for
    await _typing_before_model(q)
    result = await asyncio.to_thread(generate_post_for, uid, listing_id, lang)
    if not result["ok"]:
        await q.edit_message_text(
            result["error_vi"],
            reply_markup=InlineKeyboardMarkup([[
                InlineKeyboardButton(
                    "⬅️ Về bài đăng",
                    callback_data=f"writeview:{listing_id}:vi")
            ]]))
        return
    pn = get_pronoun(uid)
    await q.edit_message_text(
        f"Em đã tạo thêm bài đăng ({LANG_LABEL.get(lang, lang)}) cho {pn}. ✓",
        reply_markup=InlineKeyboardMarkup([[
            InlineKeyboardButton(
                "👀 Xem bài đăng",
                callback_data=f"writeview:{listing_id}:{lang}")
        ]]))


async def on_write_new(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """User chose ➕ Tin mới — intake, then jump to language selection."""
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id
    import db.listing_rules as listing_rules
    refusal = listing_rules.listing_rate_limit_attempt(uid, source="bot")
    if refusal:
        await q.edit_message_text(
            refusal["text_vi"],
            reply_markup=menu_button_keyboard(),
        )
        return
    _write_post_pending.add(uid)
    _buffers[uid] = {"texts": [], "photos": [],
                     "deadline": time.time() + COLLECT_WINDOW,
                     "chat_id": q.message.chat_id}
    await natural_delay(update)
    await q.edit_message_text(
        f"Ok {get_pronoun(uid)}, {get_pronoun(uid)} gửi thông tin căn hộ cho em — text + ảnh, "
        "em chờ 30 giây rồi viết tin luôn 📥"
    )
    from intake.feat_intake import _flush_after  # lazy: avoid cycle
    asyncio.create_task(_flush_after(uid, ctx))




async def on_write_lang(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if q.data.startswith("writelpage:"):
        rest = q.data[len("writelpage:"):]
        parts = rest.rsplit(":", 1)
        listing_id = parts[0]
        page = int(parts[1]) if len(parts) == 2 and parts[1].isdigit() else 0
    else:
        listing_id = q.data.split(":", 1)[1]
        page = 0
    from db.gate import usable_listing
    l = usable_listing(q.from_user.id, listing_id)
    if not l:
        await q.edit_message_text("Tin không còn nữa.", reply_markup=menu_button_keyboard())
        return
    languages = [("vi", "🇻🇳 Việt"), ("en", "🇬🇧 Anh"), ("ko", "🇰🇷 Hàn"),
                 ("zh", "🇨🇳 Trung"), ("ru", "🇷🇺 Nga"), ("all", "🌐 Tất cả")]
    per_page = 3
    visible = languages[page * per_page:(page + 1) * per_page]
    rows = [[InlineKeyboardButton(label, callback_data=f"writelang:{listing_id}:{code}")] for code, label in visible]
    nav = []
    if page:
        nav.append(InlineKeyboardButton("⬅️", callback_data=f"writelpage:{listing_id}:{page - 1}"))
    if (page + 1) * per_page < len(languages):
        nav.append(InlineKeyboardButton("➡️ Xem thêm", callback_data=f"writelpage:{listing_id}:{page + 1}"))
    if nav:
        rows.append(nav)
    rows.append([InlineKeyboardButton("⬅️ Chọn căn khác", callback_data="menu:write")])
    await natural_delay(update)
    await q.edit_message_text(f"Căn {html.escape(listing_line(l))} này, {get_pronoun(q.from_user.id)} muốn viết bài bằng ngôn ngữ nào? 😊",
                              parse_mode="HTML", reply_markup=InlineKeyboardMarkup(rows))


async def on_write_language_page(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await on_write_lang(update, ctx)


async def on_write_generate(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Generate the FB post and send it as a copyable message."""
    q = update.callback_query
    await q.answer()
    # "writelang:tg:<hex>:<lang>"
    rest = q.data.split(":", 1)[1]
    listing_id, lang = rest.rsplit(":", 1)
    # ko/zh/ru/all are Pro features; vi/en are free
    if lang in ("ko", "zh", "ru", "all"):
        from account import feat_premium
        if not feat_premium.requires_tier(q.from_user.id, "fb_multilang"):
            await feat_premium.send_gate(q, "fb_multilang",
                                         q.from_user.id, edit=True)
            return
    from db.gate import usable_listing
    l = usable_listing(q.from_user.id, listing_id)
    if not l:
        await q.edit_message_text("Tin này không còn nữa.", reply_markup=menu_button_keyboard())
        return
    # RANUT 08/12 (Khanh: «Bỏ chờ giả»): the old 4-6 s of fake typing after the post was ready is gone; the "writing"
    # line now goes out BEFORE the real work, so the broker sees it while the post is actually being written.
    await q.message.reply_text("Em đang tạo bài đăng… ✍️")
    await send_soft_signal("typing", q.message.chat)
    post = await asyncio.to_thread(generate_post, l, lang)
    await maybe_send_hint(q.message)
    # send the post itself as a plain message (easy to copy)
    await q.message.reply_text(post)
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("🔄 Viết lại",
                              callback_data=f"writelang:{listing_id}:{lang}")],
        [InlineKeyboardButton("📝 Gửi tin khác", callback_data="menu:write")],
    ])
    await q.message.reply_text(
        f"Xong rồi {get_pronoun(q.from_user.id)}! Copy đoạn trên để đăng FB nhé. "
        "Thấy chỗ nào chưa ưng thì bảo em sửa.",
        reply_markup=kb)


async def _maybe_write_post_finish(chat_id, uid, listing_id, ctx):
    """After intake: if user is in write-post mode, go to language
    selection instead of the normal 'done' message. Returns True if
    handled."""
    if uid not in _write_post_pending:
        return False
    _write_post_pending.discard(uid)
    l = db.get_listing(listing_id)
    kb = InlineKeyboardMarkup([
        [InlineKeyboardButton("🇻🇳 Việt", callback_data=f"writelang:{listing_id}:vi"),
         InlineKeyboardButton("🇬🇧 Anh", callback_data=f"writelang:{listing_id}:en")],
        [InlineKeyboardButton("🇰🇷 Hàn", callback_data=f"writelang:{listing_id}:ko"),
         InlineKeyboardButton("🇨🇳 Trung", callback_data=f"writelang:{listing_id}:zh")],
        [InlineKeyboardButton("🇷🇺 Nga", callback_data=f"writelang:{listing_id}:ru"),
         InlineKeyboardButton("🌐 Tất cả", callback_data=f"writelang:{listing_id}:all")],
    ])
    if l:
        await ctx.bot.send_message(
            chat_id,
            f"Em đã nhận tin! Căn {listing_line(l)} này, {get_pronoun(uid)} muốn viết bài bằng ngôn ngữ nào? 😊",
            reply_markup=kb)
    else:
        await ctx.bot.send_message(chat_id, f"Có lỗi rồi, {get_pronoun(uid)} thử lại nhé.",
                                   reply_markup=menu_button_keyboard())
    return True


# ---------------------------------------------------------------- clients (👥 Khách hàng)
