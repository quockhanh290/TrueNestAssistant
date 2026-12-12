"""BROKER-KHO (03/12/2026): the broker's own stock page /m/<name> and the /api/broker-page* routes.

Spec: docs/spec/broker-kho-page-2026-12-03.md. Domain rules (names, hidden, groups, trust) live in db/broker_page.py;
this module renders the public page (server side, v3 row markup) and answers the mini app (settings) routes.
Every sentence comes from broker_page_copy.TABLE (one table). Nothing here reads window/location or draws a colour.
"""
from __future__ import annotations

import hashlib
import json
import logging
import math
import queue
import re
import threading
import time
from collections import Counter
from contextlib import closing
from html import escape
from urllib.parse import quote, unquote

import broker_page_copy as copy
import db
import kho_public
import share
import share_text
from broker_page_icons import svg
from core import config as _config
from db import broker_page as bp
from db import broker_contacts, gate, money, send_rules
from db.brokers import broker_pronoun
from geo.cities import CITIES
from listings import listing_codes
from renter import broker_review

OPEN = ("submitted", "negotiating")
GROUP_ROWS = 6                       # rows shown per group before "Xem thêm"
FEATURED_AUTO = 3                    # newest listings when the broker made no "Căn nổi bật" group
# MTRANSGUARD 12/12 (Khanh duyet): a foreign-language visit of /m/<slug> queues the AI translation of the homes on the FIRST
# screen only: the featured cards + the first M_TRANSLATE_FIRST_SCREEN homes in display order. 6 = the rows one group shows
# before «Xem thêm» (GROUP_ROWS): at 390px a list row is ~76px, so 6 rows (~460px) under the featured carousel and the two tabs
# fill the 844px first view. The other homes are translated when the visitor opens that home's detail page (first foreign view).
M_TRANSLATE_FIRST_SCREEN = GROUP_ROWS
MAX_PAGE_LISTINGS = 200
AVATAR_ACCENT = "blue"
NOT_FOUND_HEADERS = {"X-Robots-Tag": "noindex, nofollow"}
_SOON_DAYS = 0

esc = lambda v: escape(str(v if v is not None else ""), quote=True)  # noqa: E731


def _lang(query):
    return "en" if str((query or {}).get("lang") or "").lower() == "en" else "vi"


def _t(code, lang, **vars):
    return copy.text(code, lang, **vars)


def _you(broker_id):
    return broker_pronoun(broker_id)


# ---------------------------------------------------------------- listings
def _price_text(vnd, lang):
    if not vnd:
        return ""
    if lang == "en":
        return ("%g" % round(float(vnd) / 1_000_000, 1)) + "M ₫" if vnd >= 1_000_000 else money.format_vnd(vnd)
    return money.format_vnd(vnd)


def _clean_street(street):
    """A street name without a leading house number ('12 Bạch Đằng' -> 'Bạch Đằng'); never the exact address (M3)."""
    text = str(street or "").strip()
    text = re.sub(r"^(?:số\s*)?\d+[A-Za-z]?(?:[/-]\d+[A-Za-z]?)*[,\s]+(?=\D)", "", text, flags=re.I)
    return "" if re.search(r"\d{2,}", text) and not re.search(r"[^\W\d_]{3,}", text) else text


def _photo_urls(raw):
    try:
        entries = json.loads(raw or "[]")
    except ValueError:
        return []
    out = []
    for e in entries if isinstance(entries, list) else []:
        if not isinstance(e, dict):
            continue
        for key in ("web_url", "thumbnail"):
            url = str(e.get(key) or "")
            if url.startswith("/media/") and ".." not in url:
                out.append(url)
                break
    return out


def _load_listings(broker_id, ids=None, include_hidden=False, path=None):
    """Open listings of the broker as plain dicts (never the post text, house number, building or the post phone)."""
    marks = ",".join("?" * len(OPEN))
    sql = ("SELECT id, photos, parsed, created_at, status, confirmed_at, updated_at, last_shared_at FROM tg_listings WHERE broker_id = ? AND status IN (%s)"
           " AND COALESCE(duplicate_of, '') = ''" % marks)
    args = [broker_id, *OPEN]
    if not include_hidden:
        sql += " AND id NOT IN (SELECT listing_id FROM broker_page_hidden WHERE broker_id = ?)"
        args.append(broker_id)
    sql += " ORDER BY created_at DESC, id LIMIT %d" % MAX_PAGE_LISTINGS
    with closing(db.connect(path)) as conn:
        rows = conn.execute(sql, args).fetchall()
    out = []
    today = time.strftime("%Y-%m-%d", time.gmtime(time.time() + 7 * 3600))
    for r in rows:
        if ids is not None and r["id"] not in ids:
            continue
        try:
            parsed = json.loads(r["parsed"] or "{}")
        except ValueError:
            parsed = {}
        if not isinstance(parsed, dict):
            parsed = {}
        price = parsed.get("price_vnd")
        price = int(price) if isinstance(price, (int, float)) and not isinstance(price, bool) and price > 0 else None
        beds = parsed.get("bedrooms")
        ptype = str(parsed.get("property_type") or "")
        avail = str(parsed.get("available_from") or "")
        out.append({
            "id": r["id"], "created_at": r["created_at"], "price": price, "ptype": ptype,
            "area": str(parsed.get("district") or parsed.get("ward") or "").strip(),
            "beds": beds if isinstance(beds, (int, float)) and not isinstance(beds, bool) else None,
            "baths": parsed.get("bathrooms") if isinstance(parsed.get("bathrooms"), (int, float)) else None,
            "m2": parsed.get("area_m2") if isinstance(parsed.get("area_m2"), (int, float)) else None,
            "street": _clean_street(parsed.get("street")), "soon": bool(avail) and avail > today,
            "photos": _photo_urls(r["photos"]), "parsed": parsed,
            "fresh": share._fresh_info(dict(r)),
        })
    return out


def _type_label(code, lang):
    return listing_codes.label("property_type", code, lang) if code else ""


def _beds_label(item, lang):
    if item["ptype"] == "studio" or item["beds"] == 0:
        return _t("K14studio", lang)
    return _t("K14br", lang, n=int(item["beds"])) if item["beds"] else ""


def _title(item, lang):
    # SMALLFIX: ptype studio already names the type; adding the bedroom label would print "Studio Studio".
    beds = "" if item["ptype"] == "studio" else _beds_label(item, lang)
    return " ".join(x for x in (_type_label(item["ptype"], lang), beds) if x) or _t("K14studio", lang)


def _fresh_line(item, lang):
    """FRESH-LABEL 11/12: the «xác nhận còn trống n ngày trước» line of a row (none when availability is off)."""
    fr = item.get("fresh")
    if not fr:
        return ""
    text, old = share.fresh_text(fr, lang)
    if old:
        short = text
    else:   # Khanh 11/12: kieu luoi dung cau ngan khong co «còn trống»; m.css chon cau theo kieu danh sach
        n = int(fr["days"])
        short = _t("K52t", lang) if n <= 0 else _t("K52y", lang) if n == 1 else _t("K52n", lang, n=n)
    return ('<span class="v3-lr__fr%s">%s<span class="m-fr-long">%s</span><span class="m-fr-short">%s</span></span>'
            % (" v3-lr__fr--old" if old else "", share.fresh_icon(old), esc(text), esc(short)))


def _row(item, lang, slug):
    """a.v3-lr, the markup of Quản lý căn v3 (pages-listings.js listRow/rowInner) without the age column."""
    dot, label = ("soon", _t("K13", lang)) if item["soon"] else ("open", _t("K12", lang))
    title = _title(item, lang)
    beds = _beds_label(item, lang)
    spec = []
    if beds:
        spec.append('<span class="v3-sp">%s%s</span>' % (svg("bed", 13), esc(beds)))
    if item["baths"] is not None:
        spec.append('<span class="v3-sp">%s%s</span>' % (svg("bath", 13), esc(_t("K14bath", lang, n=int(item["baths"])))))
    if item["m2"]:
        spec.append('<span class="v3-sp">%s%s</span>' % (svg("area", 13), esc(_t("K14m2", lang, n=("%g" % item["m2"])))))
    where = share.public_area_label(item.get("parsed") or {}, lang) or item["area"]   # same line as the detail (MFIX)
    suffix = "?lang=en" if lang == "en" else ""
    spec_text = " · ".join(x for x in (beds, _t("K14m2", lang, n=("%g" % item["m2"])) if item["m2"] else "", where) if x)
    photo = item["photos"][0] if item["photos"] else ""
    # M-MAUD 11/12 (mẫu D-1/D-2): the BOOKALL glass heart of /s/ on the photo of every row / grid cell (share._detail_heart)
    ph = ('<span class="v3-lr__ph"><span class="v3-lr__ph0" aria-hidden="true">%s</span>%s<i class="v3-dot v3-dot--%s" aria-hidden="true"></i>%s</span>'
          % (svg("camera", 22), ('<img src="%s" alt="" loading="lazy">' % esc(photo)) if photo else "", dot,
             share._detail_heart({"id": item["id"]}, lang, "l")))
    price = _price_text(item["price"], lang)
    # MMAP 10/12 (Khanh): the search box finds by name, ward and price only; the street never goes into the page.
    search = " ".join(x for x in (title, item["area"], str((item.get("parsed") or {}).get("ward") or ""),
                                  price, str(item["price"] or "")) if x).lower()
    beds = "0" if item["ptype"] == "studio" or item["beds"] == 0 else ("%d" % item["beds"] if item["beds"] else "")
    return ('<a class="v3-lr" data-id="%s" data-area="%s" data-price="%s" data-beds="%s" data-q="%s" href="/m/%s/%s%s">%s'
            '<span class="v3-lr__b"><span class="v3-lr__l1"><span class="v3-lr__t">%s</span></span>'
            '<span class="v3-lr__l2">%s</span><span class="v3-lr__spec">%s</span>'
            '<span class="v3-lr__l3"><span class="v3-st3" data-st="%s">%s</span>%s</span>%s</span>'
            '<span class="v3-lr__side"><span class="v3-lr__pr v3-num">%s</span></span></a>') % (
        esc(item["id"]), esc(item["area"]), esc(item["price"] or ""), beds, esc(search),
        esc(quote(slug, safe="")), esc(quote(item["id"], safe=":")), suffix, ph, esc(title), "".join(spec), esc(spec_text), dot, esc(label),
        ('<span class="v3-sep"> · </span><span class="v3-where">%s</span>' % esc(where)) if where else "",
        _fresh_line(item, lang), esc(price))


def _sections(page, broker_id, items, lang):
    """[(key, title, [items])]: featured first, then the broker's groups by position, then the rest (spec 7.1)."""
    by_id = {i["id"]: i for i in items}
    groups = bp.list_groups(broker_id)
    featured_title = _t("K11", lang)
    feat = next((g for g in groups if g["title"].strip().lower() in ("căn nổi bật", "featured")), None)
    out = []
    used = set()
    if feat is not None:
        featured = [by_id[i] for i in feat["listing_ids"] if i in by_id]
        groups = [g for g in groups if g is not feat]
    else:
        featured = items[:FEATURED_AUTO]
    if featured:
        out.append(("featured", featured_title, featured))
        used.update(i["id"] for i in featured)
    for g in groups:
        rows = [by_id[i] for i in g["listing_ids"] if i in by_id]
        if rows:
            out.append((str(g["id"]), g["title"], rows))
            used.update(i["id"] for i in rows)
    rest = [i for i in items if i["id"] not in used]
    if rest:
        rest.sort(key=lambda i: (i["price"] is None, i["price"] or 0, i["id"]))
        out.append(("rest", _t("R1", lang), rest))
    return out


def _first_screen_ids(sections, n=None):
    """Ids of the homes on the first screen, in display order: every featured card + the first n other homes."""
    n = M_TRANSLATE_FIRST_SCREEN if n is None else n
    feat, rest = [], []
    for key, _title, rows in sections:
        (feat if key == "featured" else rest).extend(r["id"] for r in rows)
    out = list(feat)
    for i in rest:
        if len(out) >= len(feat) + n:
            break
        if i not in out:
            out.append(i)
    return out


def _section_html(key, title, rows, lang, slug):
    shown = "".join(_row(r, lang, slug) if n < GROUP_ROWS else _row(r, lang, slug).replace("<a ", "<a hidden ", 1)
                    for n, r in enumerate(rows))
    more = ("" if len(rows) <= GROUP_ROWS else
            '<button type="button" class="v3-more m-more" data-more>%s</button>' % esc(_t("K16", lang, n=len(rows) - GROUP_ROWS)))
    return ('<section class="m-group" data-group="%s"><div class="tn-sec"><span>%s</span><span class="kh-n v3-num">%d</span></div>'
            '<div class="v3-lst">%s</div>%s</section>') % (esc(key), esc(title), len(rows), shown, more)


def _ft_price(item, lang):
    """Khanh 11/12 «Thiếu vnd và /tháng»: the featured card's price drawn like the detail page (share._price_big):
    «VND» small + the number, then «triệu / tháng» (en «/ month») below."""
    if not item["price"]:
        return ""
    num, unit = share._price_parts(item["price"], lang, None)
    big = share._price_big({"price_num": num, "price_unit": unit}, lang)
    return big.replace('class="price" data-price', 'class="price m-ft__pr v3-num"', 1)


def _featured_html(title, rows, lang, slug):
    """MPROFILE 10/12 (Khanh chọn H2): «Căn nổi bật» = one large card the full width of the frame, photo 16:10, the price
    big over the photo corner, swiped sideways (CSS scroll-snap, no library) with page dots. Placed right under the two
    tabs. Each card carries the row's data-* so search / chips / filter / compare treat it like a row; the BOOKALL heart sits
    on the photo (M-MAUD 11/12, mẫu D-2)."""
    suffix = "?lang=en" if lang == "en" else ""
    cards = []
    for item in rows:
        row = _row(item, lang, slug)
        attrs = re.match(r'<a class="v3-lr" (data-id="[^"]*" data-area="[^"]*" data-price="[^"]*" data-beds="[^"]*" data-q="[^"]*")', row)
        # Khanh 11/12: the card carries what a row carries: specs with icons, status · area, the confirmation line
        # in two lines (Khanh 11/12 «Nhiều dòng quá»): specs, then status · area · confirmation
        specs = re.search(r'<span class="v3-lr__l2">(.*?)</span><span class="v3-lr__spec">', row, re.S)
        where = share.public_area_label(item.get("parsed") or {}, lang) or item["area"]
        status = _t("K13", lang) if item["soon"] else _t("K12", lang)
        sep = '<span class="v3-sep">·</span>'
        fresh = _fresh_line(item, lang)
        # Khanh 11/12 (anh trang chi tiet): status chip on the photo, title + area left and the price right, then the specs,
        # then «Xác nhận N ngày trước» -- laid out like the detail page head
        line = '<span class="m-ft__l2">%s</span>%s' % (specs.group(1) if specs else "", fresh)
        badge = '<span class="m-ft__st m-ft__st--%s">%s</span>' % ("soon" if item["soon"] else "open", esc(status))
        head_l = ('<span class="m-ft__tw"><span class="m-ft__t">%s</span>%s</span>'
                  % (esc(_title(item, lang)), ('<span class="m-ft__w">%s</span>' % esc(where)) if where else ""))
        photo = item["photos"][0] if item["photos"] else ""
        cards.append(
            '<a class="m-ft__c" %s href="/m/%s/%s%s"><span class="m-ft__p">%s%s%s</span>'
            '<span class="m-ft__b"><span class="m-ft__h">%s%s</span>'
            '<span class="m-ft__a">%s</span></span></a>'
            % (attrs.group(1), esc(quote(slug, safe="")), esc(quote(item["id"], safe=":")), suffix, svg("camera", 28),
               ('<img src="%s" alt="" loading="lazy">' % esc(photo)) if photo else "", badge + share._detail_heart(item, lang),
               head_l, _ft_price(item, lang), line))
    dots = ('<div class="m-ft__dots" data-ft-dots aria-hidden="true">%s</div>'
            % "".join('<i%s></i>' % (' class="is-on"' if n == 0 else "") for n in range(len(rows)))) if len(rows) > 1 else ""
    return ('<section class="m-group m-ft" data-group="featured"><div class="tn-sec"><span>%s</span><span class="kh-n v3-num">%d</span></div>'
            '<div class="m-ft__s" data-ft-track>%s</div>%s</section>'
            % (esc(title), len(rows), "".join(cards), dots))


def _areas(items):
    counter = Counter(i["area"] for i in items if i["area"])
    return sorted(counter.items(), key=lambda kv: (-kv[1], kv[0]))


# ---------------------------------------------------------------- page pieces
def _city_name(broker, lang):
    city = CITIES.get(str((broker or {}).get("default_city") or "danang"), CITIES["danang"])
    return city["name_vi" if lang == "vi" else "name_en"]


def _trust_parts(broker_id, lang):
    """Spec 5.5, đặt lại theo mẫu 34 (Khanh 10/12/2026, MAVALEFT): (dấu tích cạnh tên khi số đã xác minh, «N căn đã cho thuê»
    cuối dòng số liệu khi có deal nguồn TrueNest). Vế nào không có thì ẩn vế đó."""
    t = bp.trust(broker_id)
    tick = ('<span class="mf-tick" data-verified role="img" aria-label="%s" title="%s">%s</span>'
            % (esc(_t("K3", lang)), esc(_t("K3", lang)), svg("check", 14))) if t["verified"] else ""
    rented = (' · <span data-rented>%s</span>' % esc(_t("K4", lang, n=t["rented_n"]))) if t["rented_n"] > 0 else ""
    return tick, rented


def _contact_channels(broker, lang):
    """[(channel, href, label)]: Gọi (K5, số hồ sơ) then EVERY public channel the broker has (MPROFILE 10/12, Khanh: bỏ giới
    hạn 3 nút cũ, kênh nào có thì hiện)."""
    out = []
    phone = re.sub(r"[^\d+]", "", str((broker or {}).get("phone") or ""))
    if phone:
        out.append(("call", "tel:" + phone, _t("K5", lang)))
    for ch in broker_contacts.public_channels(broker):
        if ch["channel"] in ("telegram", "zalo", "whatsapp"):
            out.append((ch["channel"], ch["href"], ch["label"]))
    return out


def _contacts_html(broker, lang):
    """MAVALEFT 10/12 (Khanh, V2): (nút «Liên hệ» viền nhạt cùng hàng tên trong đầu trang; bảng trượt F2 chọn kênh). Bỏ hẳn nút nổi.
    Bảng: mỗi kênh một dòng có huy hiệu logo S3. m.js mở/đóng (chạm nền, vuốt xuống, Esc). Không kênh nào: ("", "")."""
    chans = _contact_channels(broker, lang)
    if not chans:
        return "", ""
    title = _t("K44", lang)
    rows = "".join(
        '<a class="mf-sh__r" data-ch="%s" href="%s"%s>%s<span class="mf-sh__l">%s</span><span class="mf-sh__go">%s</span></a>'
        % (ch, esc(href), "" if ch == "call" else ' rel="noopener" target="_blank"',
           '<span class="mf-sh__call">%s</span>' % svg("phone", 20) if ch == "call" else svg(ch, 24),
           esc(label), svg("chevron", 18))
        for ch, href, label in chans)
    button = ('<button type="button" class="tn-btn mf-contact" data-contact-open aria-haspopup="dialog" aria-expanded="false"'
              ' aria-controls="mf-contact">%s<span>%s</span></button>' % (svg("messageCircle", 18), esc(title)))
    sheet = ('<div class="m-sheet mf-sh" id="mf-contact" data-contact-sheet hidden role="dialog" aria-modal="true"'
             ' aria-labelledby="mf-contact-t"><div class="m-sheet__box mf-sh__box" data-contact-box>'
             '<div class="mf-sh__grab" aria-hidden="true"></div><h2 id="mf-contact-t">%s</h2><div class="mf-sh__rows">%s</div>'
             '</div></div>' % (esc(title), rows))
    return button, sheet


def _ratings_html(summary, lang):
    """PUBRATE: the compact header button and its anonymous aggregate sheet, or two empty fragments."""
    if not summary:
        return "", ""
    avg = summary["avg_text"][lang]
    button = ('<button type="button" class="mf-rate" data-rate-open aria-haspopup="dialog" aria-expanded="false"'
              ' aria-controls="mf-rate"><span class="mf-rate__star" aria-hidden="true">★</span><span>%s</span>'
              '<span class="mf-rate__go" aria-hidden="true">›</span></button>'
              % esc(_t("PUBRATE_R1", lang, avg=avg, n=summary["n"])))
    filled = int(summary["avg"] + 0.5)
    stars = "".join('<span class="%s" aria-hidden="true">★</span>' % ("is-on" if i <= filled else "")
                    for i in range(1, 6))
    bars = "".join(
        '<div class="mf-rdist" data-dist="%d"><span class="mf-rdist__n">%d</span>'
        '<span class="mf-rdist__bar"><i style="--pct:%s%%"></i></span><b>%d</b></div>'
        % (value, value, (count * 100 / summary["n"]), count)
        for value, count in zip(range(5, 0, -1), summary["dist"]))
    labels = broker_review.texts(lang)

    def group(code, items):
        if not items:
            return ""
        chips = "".join('<span class="mf-rtag">%s <b>%d</b></span>'
                        % (esc(labels["review_tag_" + item["tag"]]), item["n"]) for item in items)
        return '<section class="mf-rgroup"><h3>%s</h3><p>%s</p></section>' % (esc(_t(code, lang)), chips)

    sheet = ('<div class="m-sheet mf-sh" id="mf-rate" data-rate-sheet hidden role="dialog" aria-modal="true"'
             ' aria-labelledby="mf-rate-t"><div class="m-sheet__box mf-sh__box mf-ratebox" data-rate-box>'
             '<div class="mf-sh__grab" aria-hidden="true"></div><h2 id="mf-rate-t">%s</h2>'
             '<div class="mf-rhead"><section class="mf-rscore"><strong>%s</strong><p class="mf-rstars">%s</p><small>%s</small></section>'
             '<section class="mf-rbars">%s</section></div>%s%s</div></div>'
             % (esc(_t("PUBRATE_R2", lang)), esc(avg), stars,
                esc(_t("PUBRATE_R3", lang, n=summary["n"])), bars,
                group("PUBRATE_R4", summary["good"]), group("PUBRATE_R5", summary["bad"])))
    return button, sheet


def _avatar(page, name, size):
    if page["avatar_url"]:
        return '<img class="tn-avatar kh-photo mf-av" src="%s" alt="" style="--sz:%dpx">' % (esc(page["avatar_url"]), size)
    return ('<span class="tn-avatar mf-av" style="--acc:var(--acc-%s);--sz:%dpx" aria-hidden="true">%s</span>'
            % (AVATAR_ACCENT, size, esc((name.strip() or "?")[:1].upper())))


# MPROFILE 10/12: logo TrueNest = LOGO của webapp/static/v3/shell3.js (màu qua lớp .bm-bg + currentColor, không mã màu)
LOGO_SVG = ('<svg class="mf-logo" viewBox="0 0 64 64" width="28" height="28" aria-hidden="true" focusable="false">'
            '<rect class="bm-bg" width="64" height="64" rx="16"/><g transform="translate(32 32) scale(0.904) translate(-32 -32)">'
            '<path d="M12.00 22.00 L32.00 8.00 L52.00 22.00" fill="none" stroke="currentColor" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/>'
            '<path d="M14.10 32.50 Q32.00 37.50 49.90 32.50" fill="none" stroke="currentColor" stroke-width="4.5" stroke-linecap="round"/>'
            '<path d="M16.20 43.00 Q32.00 48.00 47.80 43.00" fill="none" stroke="currentColor" stroke-width="4.5" stroke-linecap="round" opacity="0.82"/>'
            '<path d="M18.30 53.50 Q32.00 58.50 45.70 53.50" fill="none" stroke="currentColor" stroke-width="4.5" stroke-linecap="round" opacity="0.64"/>'
            '</g></svg>')
# Bìa mặc định C4 (Khanh 10/12): hoạ tiết mái nhà lặp mờ, nét màu --b-primary (lớp .mf-roof__g trong m.css) trên nền --b-surface-2,
# nên tự theo sáng/tối và 4 bộ màu; không tệp ảnh.
_ROOF = '<path d="M4 22 L24 8 L44 22"/><path d="M10 29 Q24 33 38 29" opacity=".7"/>'
ROOF_SVG = ('<svg class="mf-roof" width="100%%" height="100%%" aria-hidden="true" focusable="false"><defs>'
            '<pattern id="mf-roof" width="48" height="60" patternUnits="userSpaceOnUse"><g class="mf-roof__g">%s'
            '<g transform="translate(24 30)">%s</g><g transform="translate(-24 30)">%s</g></g></pattern></defs>'
            '<rect width="100%%" height="100%%" fill="url(#mf-roof)"/></svg>' % (_ROOF, _ROOF, _ROOF))


def _count_text(n, k, lang):
    """«{n} căn · {k} khu vực» (K2n/K2k, Khanh 10/12; en số ít «1 home», «1 area»)."""
    return " · ".join((_t("K2n1", lang) if n == 1 else _t("K2n", lang, n=n),
                       _t("K2k1", lang) if k == 1 else _t("K2k", lang, k=k)))


def _lang_button(lang):
    other = "vi" if lang == "en" else "en"
    return ('<a class="kh-lang" data-lang href="?lang=%s" aria-label="%s">%s%s%s</a>'
            % (other, esc(_t("K1a", lang)), svg("globe", 15), "EN" if lang == "en" else "VI", svg("chevron", 13)))


def _header_html(page, broker, n_shown, n_areas, lang, contact_btn="", rating_btn=""):
    """MPROFILE 10/12 (Khanh duyệt) + MAVALEFT 10/12: profile header. Cover 130 px (the broker's cover_url, else the default
    C4: roof pattern + TrueNest logo); the avatar 92 px on the LEFT over the cover edge; a row with name + the verified tick
    and, on the right, a small outlined «Liên hệ» button that opens the channel sheet (Khanh chọn V2); «{n} căn · {k} khu vực · N căn đã cho thuê» (spec 5.5
    parts, each hidden when absent); bio; «Môi giới · {city}». No «Thông tin» block, no floating button.
    data-kho-head keeps h1 = default cover, h2 = the broker's own cover."""
    name = (broker.get("display_name") or broker.get("name") or "").strip()
    own = bool(page["cover_url"])
    bio = str(broker.get("bio") or "").strip()
    if own:
        cover = ('<div class="mf-cover" data-cover="photo" style="background-image:url(%s)">%s</div>'
                 % (esc(page["cover_url"]), _lang_button(lang)))
    else:
        cover = ('<div class="mf-cover mf-cover--c4" data-cover="default">%s<span class="mf-brand">%s<b>TrueNest</b></span>%s</div>'
                 % (ROOF_SVG, LOGO_SVG, _lang_button(lang)))
    tick, rented = _trust_parts(page["broker_id"], lang)
    return ('<header class="kh mf" data-kho-head="%s">%s<div class="mf-id">%s'
            '<div class="mf-nrow"><h1 class="v3-h1 mf-name"><span class="mf-name__t">%s</span>%s</h1>%s</div>'
            '<p class="mf-stats">%s%s</p>%s%s<p class="mf-occ">%s<span>%s</span></p></div></header>'
            % ("h2" if own else "h1", cover, _avatar(page, name, 92), esc(name), tick, contact_btn,
               esc(_count_text(n_shown, n_areas, lang)), rented, rating_btn,
               ('<p class="mf-bio">%s</p>' % esc(bio)) if bio else "",
               svg("briefcase", 16), esc(_t("K2c", lang, city=_city_name(broker, lang)))))


def _is_crawler_ua(user_agent):
    from db import kho_metrics
    return kho_metrics.is_crawler(user_agent)


def _og_wait(user_agent):
    """Khanh 11/12 «không làm chậm app»: seconds a page may wait for its preview card to be drawn. Only a link-preview bot
    (or no user agent) waits, up to share.OG_RENDER_WAIT; a person gets the page at once and the card is drawn in the
    background for the next preview."""
    from db import kho_metrics
    return share.OG_RENDER_WAIT if kho_metrics.is_crawler(user_agent) else 0


def _og(page, broker, items, sections, lang, user_agent=None):
    name = (broker.get("display_name") or broker.get("name") or "").strip()
    title = _t("O1", lang, broker=name, n=len(items), city=_city_name(broker, lang))
    desc = (page["og_description"] or "").strip()
    if not desc and items:
        areas = _areas(items)
        if areas:
            top_area = areas[0][0]
            in_area = [i for i in items if i["area"] == top_area]
            ptypes = Counter(i["ptype"] for i in in_area if i["ptype"])
            ptype = sorted(ptypes.items(), key=lambda kv: (-kv[1], kv[0]))[0][0] if ptypes else ""
            prices = [i["price"] for i in in_area if i["price"]]
            if ptype and prices:
                desc = _t("O2", lang, type=_type_label(ptype, lang), area=top_area, price=_price_text(min(prices), lang))
    image = ""
    pick = page["og_image_listing_id"]
    by_id = {i["id"]: i for i in items}
    if pick and pick in by_id and by_id[pick]["photos"]:
        image = by_id[pick]["photos"][0]
    if not image and sections and sections[0][2] and sections[0][2][0]["photos"]:
        image = sections[0][2][0]["photos"][0]
    if not image and page["cover_url"].startswith("/media/"):
        image = page["cover_url"]
    if not image:  # BRAND 06/12: trang chua co anh can nao -> anh landing thay vi khong co anh
        image = share.LANDING_OG_IMAGE
    og = {"site_name": "TrueNest", "title": title, "description": desc, "image": image}
    rendered = _og_card(page, broker, items, sections, lang, name, _og_wait(user_agent))
    if rendered:
        og["rendered"] = rendered
    return share._og_meta(og)


OG_CARD_PHOTOS = 4


def _og_card(page, broker, items, sections, lang, name, wait=0):
    """OGAUDIT 11/12 (Khanh: «trang môi giới làm đủ thông tin»): the drawn 1200x630 card of /m/<name>, same drawing as
    the /s/ several-homes card: up to 4 listing photos (the picked og listing first, then the page order), the number of
    homes big, avatar + name, the top areas and the lowest price. No listing -> None (the landing image stays).
    Never raises."""
    try:
        from webapp import og_image
        if not items:
            return None
        order = [i for i in items if i["id"] == page["og_image_listing_id"]]
        order += [i for _k, _t2, rows in sections for i in rows] + list(items)
        pics = list(dict.fromkeys(i["photos"][0] for i in order if i["photos"]))[:OG_CARD_PHOTOS]
        areas = [a if lang == "vi" else share.fold_place_name(a) for a, _n in _areas(items)][:3]
        prices = [i["price"] for i in items if i["price"]]
        specs = [["home", " · ".join(areas)]]
        if prices:
            lo, unit = share_text.money(min(prices), lang, "rent")
            specs.append(["tag", _t("O5", lang, price="%s %s" % (lo, unit))])
        avatar = page.get("avatar_url") or ""
        spec = {"lang": lang, "kind": "many", "photos": pics, "price_big": str(len(items)),
                "price_small": _t("O4", lang, city=_city_name(broker, lang)), "name": name,
                "avatar": avatar if avatar.startswith("/media/") else None, "initial": name[:1],
                "specs": specs, "status": None}
        key = "mp_%s_%s" % (re.sub(r"\D", "", str(page.get("broker_id") or broker.get("user_id") or "")), lang)
        return og_image.ensure(key, spec, wait=wait) if wait else og_image.cached(key, spec)
    except Exception:
        return None


MAP_RADIUS_M = 1000          # MMAP 10/12: a home placed by its WARD (= geo.map_geo.LEVEL_RADIUS_M["ward"])
MAP_STREET_RADIUS_M = 500    # MMAP 10/12 (Khanh 10/12, replaces D34 for /m/ only): a home placed by its STREET
STREET_OFFSET_MIN_M = 150    # the circle centre is moved 150-250 m from the street midpoint, fixed per home id
STREET_OFFSET_SPAN_M = 100
MAP_RING_BASE_M = 120        # homes sharing one ward centre sit on a ring around it: 120 m + 25 m per home, at most 450 m
MAP_RING_STEP_M = 25
MAP_RING_MAX_M = 450


def _dist_m(a, b):
    x = math.radians(b[1] - a[1]) * math.cos(math.radians((a[0] + b[0]) / 2))
    return 6371000.0 * math.hypot(x, math.radians(b[0] - a[0]))


def _street_offset_point(item_id, lat, lon):
    """MMAP 10/12 (Khanh 10/12): the circle centre of a home placed by its street. A fixed distance (150-250 m) and angle
    derived from the home id (sha256), so a reload never moves it and no home sits on the street midpoint. The point is
    rounded to 3 decimals (about 110 m) before it leaves the server; if the rounding pulled it under the minimum distance
    it is pushed out 40 m at a time (still the same every time)."""
    h = hashlib.sha256(("mmap:%s" % item_id).encode("utf-8")).digest()
    angle = int.from_bytes(h[:4], "big") / 2 ** 32 * 2 * math.pi
    dist = STREET_OFFSET_MIN_M + int.from_bytes(h[4:8], "big") / 2 ** 32 * STREET_OFFSET_SPAN_M
    point = (lat, lon)
    for _ in range(10):
        point = (round(lat + dist * math.cos(angle) / 111320.0, 3),
                 round(lon + dist * math.sin(angle) / (111320.0 * math.cos(math.radians(lat))), 3))
        if STREET_OFFSET_MIN_M <= 0 or _dist_m((lat, lon), point) >= STREET_OFFSET_MIN_M:
            break
        dist += 40
    return point


def _map_spots(items):
    """MMAP 10/12: [{item, lat, lon, mode}] per home that can be put on the map. Khanh 10/12 (replaces KHOREVIEW2 D34 on
    /m/): a home with a street that the catalogue knows is placed by the STREET midpoint (mode "street"); any other home with
    a ward centre by the WARD (mode "ward", D34 as before). The target is resolved from district / ward / street only: a
    building name or a house number can never move a point. A home with neither has no circle (it stays in the list)."""
    try:
        from geo import map_geo
        catalog = map_geo.load_catalog()
    except Exception:
        return []
    out = []
    for item in items:
        p = item.get("parsed") or {}
        try:
            target = map_geo.resolve_map_target({k: p.get(k) for k in ("district", "ward", "city", "guessed_fields", "street")},
                                                catalog=catalog)
        except Exception:
            target = None
        if target and target.get("level") in ("street", "ward"):
            out.append({"item": item, "lat": float(target["lat"]), "lon": float(target["lon"]), "mode": target["level"]})
    return out


def _map_points(spots):
    """[(lat, lon)] where each circle is drawn. Street mode: the id-fixed offset point. Ward mode: homes of the same ward
    are laid on a ring around the ward centre (first at the north, then clockwise, in the page's list order) so their
    circles do not sit exactly on top of one another; a lone home keeps the centre."""
    out = [None] * len(spots)
    groups = {}
    for i, s in enumerate(spots):
        if s["mode"] == "street":
            out[i] = _street_offset_point(s["item"]["id"], s["lat"], s["lon"])
        else:
            groups.setdefault((s["lat"], s["lon"]), []).append(i)
    for (lat, lon), members in groups.items():
        n = len(members)
        ring = min(MAP_RING_MAX_M, MAP_RING_BASE_M + MAP_RING_STEP_M * n) if n > 1 else 0
        for k, i in enumerate(members):
            bearing = 2 * math.pi * k / n
            out[i] = (round(lat + ring * math.cos(bearing) / 111320.0, 5),
                      round(lon + ring * math.sin(bearing) / (111320.0 * math.cos(math.radians(lat))), 5)) if ring else (lat, lon)
    return out


def _static_map_html(spots, points, slug, lang):
    """The static map (phương án A): a numbered pin per home at the SAME position as its circle (street homes at the
    shifted point; ward homes at the ward centre, spread like the /s/ many-homes map). "" when the signed URLs cannot be
    made (no keys)."""
    from geo import map_google
    base = [points[i] if s["mode"] == "street" else (s["lat"], s["lon"]) for i, s in enumerate(spots)]
    try:
        built = map_google.area_map(base, lang=lang)
    except Exception:
        built = None
    if not built:
        return ""
    suffix = "?lang=en" if lang == "en" else ""
    pins = "".join(
        '<a class="kb-pin" href="/m/%s/%s%s" data-pin="%s" style="left:%s%%;top:%s%%;--dx:%spx;--dy:%spx" aria-label="%s">%d</a>'
        % (esc(quote(slug, safe="")), esc(quote(s["item"]["id"], safe=":")), suffix, esc(s["item"]["id"]), left, top, dx, dy,
           esc(_title(s["item"], lang)), n)
        for n, (s, (left, top, dx, dy)) in enumerate(zip(spots, share._spread_pins(built["spots"])), 1))
    alt = esc(_t("M3", lang))
    return ('<div class="kb-map" data-mapimg><img class="kb-lt" src="%s" alt="%s" loading="lazy" referrerpolicy="no-referrer">'
            '<img class="kb-dk" src="%s" alt="%s" loading="lazy" referrerpolicy="no-referrer">%s</div>'
            '<p class="v3-sub kh-note">%s</p>'
            % (esc(built["url"]), alt, esc(built["url_dark"]), alt, pins, esc(_t("M2s", lang))))


def _map_block_html(items, slug, lang):
    """MMAP 10/12 (Khanh chose plan B): the Map tab. ONE circle per home on a Google Maps JS map that m-map.js builds only
    when the tab is opened and the server allows it (/api/m/<slug>/mapmode): radius 500 m for a home placed by its street
    (centre shifted 150-250 m from the street midpoint), 1000 m for one placed by its ward. No street name ever goes out.
    The signed static map with a numbered pin per home is the fallback (quota spent, no key, error, > 8 s). No home with a
    centre at all -> no map."""
    spots = _map_spots(items)
    if not spots:
        return ""
    points = _map_points(spots)
    suffix = "?lang=en" if lang == "en" else ""
    homes = [{"id": s["item"]["id"], "lat": lat, "lng": lon, "r": MAP_STREET_RADIUS_M if s["mode"] == "street" else MAP_RADIUS_M,
              "href": "/m/%s/%s%s" % (quote(slug, safe=""), quote(s["item"]["id"], safe=":"), suffix),
              "title": _title(s["item"], lang), "price": _price_text(s["item"]["price"], lang), "area": s["item"]["area"],
              "photo": s["item"]["photos"][0] if s["item"]["photos"] else ""}
             for s, (lat, lon) in zip(spots, points)]
    data = json.dumps(homes, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c").replace("&", "\\u0026")
    fallback = _static_map_html(spots, points, slug, lang) or '<p class="v3-sub kh-note m-nomap">%s</p>' % esc(_t("M5", lang))
    return ('<div class="kb-gm" data-gmap data-radius="%d" data-n="%s" data-n1="%s" data-m10="%s" data-note="%s">'
            '<p class="kb-load" data-gmap-load>%s</p><script type="application/json" data-gmap-data>%s</script>'
            '<template data-gmap-static>%s</template></div>'
            % (MAP_RADIUS_M, esc(_t("K2n", lang)), esc(_t("K2n1", lang)), esc(_t("M10", lang)), esc(_t("M2", lang)),
               esc(_t("M6", lang)), data, fallback))


def _map_html(areas, items, slug, lang):
    rows = "".join(
        '<a class="tn-row tn-row--icon" data-area="%s" data-count="%d" href="#area"><span class="tn-row__icon">%s</span>'
        '<span class="tn-row__lb">%s</span><span class="tn-row__val">%s</span>'
        '<span class="tn-row__chev">%s</span></a>'
        % (esc(name), n, svg("map", 23), esc(name), esc(_t("M4", lang, n=n)), svg("chevron", 16))
        for name, n in areas)
    block = _map_block_html(items, slug, lang)
    top = block if block else '<p class="v3-sub kh-note m-nomap">%s</p>' % esc(_t("M8", lang))
    return ('<div class="m-panel" data-map hidden>%s<p class="kh-n m-m1">%s</p><div class="tn-rows">%s</div></div>'
            % (top, esc(_t("M1", lang, n=len(items), k=len(areas))), rows))


PRICE_BANDS = (("any", "K33any", None, None), ("0-8", "K33a", None, 7_999_999), ("8-15", "K33b", 8_000_000, 15_000_000),
               ("15-25", "K33c", 15_000_001, 25_000_000), ("25+", "K33d", 25_000_001, None))   # same bands as /kho


def _filter_sheet(items, lang):
    """The sheet behind the filter button K9 (Khanh 04/12: the button did nothing): price band + bedrooms, applied by m.js
    on the rows' data-price / data-beds, together with the search box and the area chips."""
    def chip(kind, value, label, on):
        return ('<button type="button" class="v3-chip%s" data-f-%s="%s" aria-pressed="%s">%s</button>'
                % (" is-on" if on else "", kind, esc(value), "true" if on else "false", esc(label)))
    prices = "".join(chip("price", key, _t(code, lang), key == "any") for key, code, _lo, _hi in PRICE_BANDS)
    beds = sorted({0 if (i["ptype"] == "studio" or i["beds"] == 0) else int(i["beds"]) for i in items
                   if i["ptype"] == "studio" or i["beds"] is not None})
    bed_chips = chip("beds", "", _t("K10", lang), True) + "".join(
        chip("beds", str(b), _t("K14studio", lang) if b == 0 else _t("K14br", lang, n=b), False) for b in beds)
    bands = ";".join("%s:%s:%s" % (k, lo or "", hi or "") for k, _c, lo, hi in PRICE_BANDS)
    return ('<div class="m-sheet" data-filter-sheet hidden role="dialog" aria-modal="true" aria-label="%s" data-bands="%s">'
            '<div class="m-sheet__box m-fs"><div class="m-fs__hd"><h2>%s</h2>'
            '<button type="button" class="m-sheet__x" data-close aria-label="×">×</button></div>'
            '<div class="m-fs__sec"><h3>%s</h3><div class="v3-chips">%s</div></div>'
            '<div class="m-fs__sec"><h3>%s</h3><div class="v3-chips">%s</div></div>'
            '<div class="kh-act kh-act--2 m-fs__ft"><button type="button" class="tn-btn tn-btn--soft" data-f-clear>%s</button>'
            '<button type="button" class="tn-btn" data-f-apply>%s</button></div></div></div>'
            % (esc(_t("K30", lang)), esc(bands), esc(_t("K30", lang)), esc(_t("K31", lang)), prices,
               esc(_t("K32", lang)), bed_chips, esc(_t("K34", lang)), esc(_t("K35", lang))))


def _renter_href(slug=""):
    """RENTERGATE 05/12: from a broker page the link carries start=mb_<slug>, so the renter bot knows the renter came
    through a broker (the renter bot checks the slug; Telegram start params allow [A-Za-z0-9_-], up to 64)."""
    meta = kho_public._renter_bot_meta()
    if not meta.get("renter_bot"):
        return "#"
    tail = ("?start=mb_" + slug) if slug and re.fullmatch(r"[A-Za-z0-9_-]{1,40}", slug) else ""
    return "https://t.me/" + meta["renter_bot"] + tail


def _doc(lang, palette, list_style, head, body, slug="", src="", bk=False, bk_name=""):
    """bk (M-MAUD 11/12): the page has the BOOKALL hearts + bar -> the shared CSS (share.bookall_bar_css), the sentences of
    the /s/ script (data-bk-t) and m-save.js."""
    # Khanh 11/12 «một lần đặt = một thẻ»: the viewing card of /s/ (share.BKGROUP_JS + its CSS) for booked homes
    bk_css = '<style>%s%s</style>' % (share.bookall_bar_css(), share.bkgroup_css()) if bk else ""
    bk_attr = ' data-bk-t="%s" data-broker="%s"' % (share._bk_texts(lang), esc(bk_name)) if bk else ""
    bk_js = '<script>%s</script><script src="/static/m/m-save.js"></script>' % share.BKGROUP_JS if bk else ""
    return ('<!DOCTYPE html>\n<html lang="%s" data-palette="%s" data-list="%s" data-scheme="light">\n<head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">%s%s'
            '<script>%s</script>'
            '<link rel="stylesheet" href="/static/v3/tokens.css"><link rel="stylesheet" href="/static/v2/app2.css">'
            '<link rel="stylesheet" href="/static/v3/v3.css"><link rel="stylesheet" href="/static/m/m.css">'
            '<link rel="stylesheet" href="/static/m/wide-m.css">%s</head>\n'
            '<body data-slug="%s"%s%s><main class="tn-page v3-page">%s</main>'
            '<script src="/static/m/m-data.js"></script><script src="/static/m/m.js"></script>%s</body></html>'
            % (lang, esc(palette), esc(list_style), head, share.FAVICON_LINKS, share.SCHEME_JS, bk_css, esc(slug),
               (' data-src="%s"' % esc(src)) if src else "", bk_attr,
               body, bk_js))


def not_found_html(lang="vi"):
    """The one shared 404 (spec 6): the same bytes for every reason, no echo of the path (N1/N2/N3, O3)."""
    # OGAUDIT 11/12: + the landing image, so a closed page still previews as TrueNest (title unchanged: O3)
    head = ('<title>%s</title><meta name="robots" content="noindex">%s'
            % (esc(_t("O3", lang)), share._og_meta({"site_name": "TrueNest", "title": _t("O3", lang),
                                                    "image": share.LANDING_OG_IMAGE})))
    body = ('<div class="m-gone"><h1 class="v3-h1">%s</h1><p class="v3-sub">%s</p>'
            '<a class="tn-btn" href="%s">%s</a></div>'
            % (esc(_t("N1", lang)), esc(_t("N2", lang)), esc(_renter_href()), esc(_t("N3", lang))))
    return _doc(lang, "cl", "chat", head, body)


# ---------------------------------------------------------------- the public page
def page_for(slug_raw, raw_query, query, client_ip, user_agent=None, referer=None):
    """-> (status, body, headers) for GET /m/<slug>. The server wraps it in text/html."""
    lang = _lang(query)
    if not kho_public.rate_hit_plain(client_ip, "m"):
        return 429, "", {"Retry-After": "60"}
    slug_raw = unquote(slug_raw or "").strip("/")
    if "/" in slug_raw:
        return detail_for(slug_raw, raw_query, query, client_ip, user_agent, referer)
    verdict = bp.resolve_public(slug_raw) if re.fullmatch(r"[A-Za-z0-9_-]{1,40}", slug_raw) else "not_found"
    if verdict == "not_found":
        return 404, not_found_html(lang), dict(NOT_FOUND_HEADERS)
    if isinstance(verdict, tuple):
        return 301, "", {"Location": "/m/" + verdict[1] + (("?" + raw_query) if raw_query else "")}
    broker_id = bp.broker_id_for_slug(slug_raw)
    if _gate_closed(broker_id):
        return 404, not_found_html(lang), dict(NOT_FOUND_HEADERS)
    page = bp.get_page(broker_id)
    broker = db.get_broker(broker_id) or {}
    items = _load_listings(broker_id)
    sections = _sections(page, broker_id, items, lang)
    from db import kho_metrics
    if lang != "vi" and items and not kho_metrics.is_crawler(user_agent):
        # Khanh 11/12 «mô tả căn ko tự dịch khi đổi sang tiếng anh»: the detail page only reads saved translations and
        # translates in the background on its first foreign view, so the first visitor saw Vietnamese. Queue the homes of the
        # first screen now (one thread; homes already translated cost nothing; same per-IP hourly limit as the detail page).
        # MTRANSGUARD 12/12: not for a link-preview / search bot (it reads what is saved), not for the whole list.
        from ai import translate
        with translate.public_visitor(client_ip, token="m:%s" % broker_id):
            translate.schedule_listings_translation(_first_screen_ids(sections), lang)
    areas = _areas(items)
    name = (broker.get("display_name") or broker.get("name") or "").strip()
    head = ('<title>%s · TrueNest</title>%s%s' % (esc(name), _og(page, broker, items, sections, lang, user_agent),
                                                  "" if page["seo_index"] else '<meta name="robots" content="noindex">'))
    chips = ""
    if items:
        chips = ('<div class="v3-chips"><button type="button" class="v3-chip is-on" data-area="">%s <span class="v3-chip__n">%d</span></button>%s</div>'
                 % (esc(_t("K10", lang)), len(items), "".join(
                     '<button type="button" class="v3-chip" data-area="%s">%s <span class="v3-chip__n">%d</span></button>' % (esc(a), esc(a), n)
                     for a, n in areas)))
    cmp_toggle = cmp_bar = ""
    if len(items) >= 2:
        # BROKERKHO-COMPARE (Khanh 04/12): select mode toggles a check on each row; the bottom button (the select-screen
        # exception of the design rules, shown only with >= 2 picked) opens /m/<name>/so-sanh?ids=...
        cmp_toggle = ('<button type="button" class="v3-more m-cmp-toggle" data-cmp-toggle aria-pressed="false">%s%s</button>'
                      % (svg("area", 16), esc(_t("K36", lang))))
        cmp_bar = ('<div class="m-cmpbar" data-cmp-bar hidden><a class="tn-btn" data-cmp-go href="#" data-max="%d" data-tpl="%s">'
                   '</a></div>' % (COMPARE_MAX, esc(share_text.TEXT[lang]["compare_n"])))
    book_bar = ""
    if items:
        # M-MAUD 11/12 (Khanh duyệt mẫu D, thay nút «Lưu căn» + bảng «Căn đã lưu»): the /s/ BOOKALL viewing list. Hearts on
        # rows / grid / featured / detail fill it (tn_m_saved_<name>, at most 5, m-save.js); the pinned bar
        # «Danh sách xem · N căn [Đặt lịch xem]» (share._book_bar) opens the BOOKALL confirm step of a /s/ page (askmany).
        book_bar = ('<div class="bk2-toast" data-bk-toast role="status" hidden></div>' + share._book_bar(lang))
    if items:
        # MPROFILE 10/12: «Căn nổi bật» (H2 carousel) sits first in the list panel, right under the two tabs (Khanh: «vẫn để
        # nằm dưới 2 nút»); the grid button (aria-pressed, K43) sits next to the filter button.
        featured = "".join(_featured_html(t, r, lang, slug_raw.lower()) for k, t, r in sections if k == "featured")
        # Khanh 11/12 «/m/ nhớ lịch đã đặt»: thẻ trạng thái lịch đã đặt (m-save.js vẽ, câu của /s/) ở đầu danh sách
        list_panel = ('<div class="m-panel" data-list-panel><div class="m-bk" data-m-bk></div>%s<div class="v3-sb"><label class="v3-search">%s'
                      '<input type="search" data-search placeholder="%s" aria-label="%s"></label>'
                      '<button type="button" class="v3-sq" data-filter aria-label="%s">%s</button>'
                      '<button type="button" class="v3-sq m-view" data-view-grid aria-pressed="false" aria-label="%s">%s</button></div>%s%s%s'
                      '<p class="v3-sub m-empty" data-empty hidden>%s</p></div>'
                      % (featured, svg("search", 18), esc(_t("K8", lang)), esc(_t("K8", lang)), esc(_t("K9", lang)), svg("sliders", 18),
                         esc(_t("K43", lang)), svg("grid", 18), chips, cmp_toggle,
                         "".join(_section_html(k, t, r, lang, slug_raw.lower()) for k, t, r in sections if k != "featured"),
                         esc(_t("K18", lang))))
        tabs = ('<div class="v3-tabs kh-tabs" role="tablist"><a href="#list" role="tab" data-tab="list" aria-selected="true">%s</a>'
                '<a href="#map" role="tab" data-tab="map" aria-selected="false">%s</a></div>'
                % (esc(_t("K6", lang)), esc(_t("K7", lang))))
        panels = tabs + list_panel + _map_html(areas, items, slug_raw.lower(), lang)
    else:
        panels = '<p class="v3-sub m-empty">%s</p>' % esc(_t("K17", lang, broker=name))
    # Khanh 11/12: icon bot dung ngay truoc chu «Ember» (khong dau nut)
    # Khanh 11/12: mot dong, chu «Chưa ưng căn nào?» ben trai, nut «Nhắn [bot] Ember» ben phai
    nofit = ('<div class="m-nofit"><span class="m-nofit__q">%s</span><a class="tn-btn kh-nofit" href="%s">%s</a></div>'
             % (esc(_t("K15", lang)), esc(_renter_href(page.get("slug") or slug_raw)),
                esc(_t("K51", lang)).replace("Ember", '<span class="m-ember">%s Ember</span>' % svg("bot", 18), 1)))
    # Khanh 11/12: cuoi trang «Powered by (logo) TrueNest», dan ve landing
    foot = ('<a class="m-powered" href="/gioi-thieu%s"><span>%s</span>'
            '<img class="s2-logo s2-logo--l" src="/static/brand/truenest-mark-small.svg" alt="" width="20" height="20">'
            '<img class="s2-logo s2-logo--d" src="/static/brand/truenest-mark-small-dark.svg" alt="" width="20" height="20">'
            '<b>TrueNest</b></a>' % ("?lang=en" if lang == "en" else "", esc(_t("K50", lang))))
    sheet = _filter_sheet(items, lang) if items else ""
    contact_btn, contact_sheet = _contacts_html(broker, lang)
    rating_btn, rating_sheet = _ratings_html(broker_review.public_summary(broker_id), lang)
    body = (_header_html(page, broker, len(items), len(areas), lang, contact_btn, rating_btn) + panels + nofit + sheet
            + book_bar + cmp_bar + contact_sheet + rating_sheet + foot)
    src = _count_page_open(broker_id, slug_raw.lower(), client_ip, user_agent, referer, query)
    return 200, _doc(lang, page["palette"], page["list_style"], head, body, slug_raw.lower(), src, bk=bool(items),
                     bk_name=(broker.get("display_name") or broker.get("name") or "").strip()), (
        {} if page["seo_index"] else dict(NOT_FOUND_HEADERS))


# ---------------------------------------------------------------- LISTINGREPORT L2 (11/12/2026): counting what visitors do
def _own(query):
    """The broker looking at his own page from the app (button «Xem như khách» adds ?own=1): never a visitor."""
    return str((query or {}).get("own") or "") == "1"


def _visit_src(token, user_agent, referer, query):
    """The label of where this visit came from (kho_metrics.classify_visit; ?src= on the link beats the browser/referrer), then
    the link-preview attribution (a link only one app previewed). Never raises."""
    try:
        from db import funnel, kho_metrics
        return funnel.attribute_src(token, kho_metrics.classify_visit(user_agent, referer, query, None), "m")
    except Exception:
        return "unknown"


# LISTINGREPORT PERF (11/12/2026): a count is written AFTER the page is built, by one background thread, so a visitor never waits
# for a SQLite open + commit (measured ~35 ms on the host). One thread = writes keep their order; a failure is only logged; a full
# queue drops the count (the page matters more than one count). flush_counts() waits for everything queued so far (tests, shutdown).
_log_count = logging.getLogger(__name__)
_COUNT_Q = queue.Queue(maxsize=2000)
_count_thread = None
_count_lock = threading.Lock()


def _write_page_open(broker_id, slug, src, client_ip, user_agent, path):
    from db import funnel
    bp.record_page_open(broker_id, slug, src, funnel.visitor_key(client_ip, user_agent, path=path), path=path)


def _write_compare(broker_id, client_ip, user_agent, path):
    from db import funnel
    bp.record_page_event(broker_id, "compare", funnel.visitor_key(client_ip, user_agent, path=path), path=path)


def _count_worker():
    while True:
        fn, args = _COUNT_Q.get()
        try:
            if fn is not None:
                fn(*args)
        except Exception:
            _log_count.exception("mpage background count failed")
        finally:
            _COUNT_Q.task_done()


def _count_later(fn, *args):
    """Queue fn(*args, path) for the background writer; `path` is the database of NOW (so a test that swaps it is not confused)."""
    global _count_thread
    path = _config.DB_PATH
    with _count_lock:
        if _count_thread is None or not _count_thread.is_alive():
            _count_thread = threading.Thread(target=_count_worker, name="mpage-count", daemon=True)
            _count_thread.start()
    try:
        _COUNT_Q.put_nowait((fn, args + (path,)))
    except queue.Full:
        _log_count.warning("mpage count queue full, one count dropped")


def flush_counts():
    """Block until every count queued so far has been written."""
    _COUNT_Q.join()


def _count_page_open(broker_id, slug, client_ip, user_agent, referer, query):
    """3.3: one open of the list page. A preview bot / no User-Agent is not an open (a bot is kept as a «lượt dán» of its app),
    nor is the broker's own open (?own=1). Returns the source label the page carries for its beacons. Never raises."""
    try:
        from db import funnel, kho_metrics
        if kho_metrics.is_crawler(user_agent):
            app = kho_metrics.preview_app(user_agent)
            if app:
                funnel.record_preview("m", "m/%s" % slug, app)
            return ""
        src = _visit_src("m/%s" % slug, user_agent, referer, query)
        if not _own(query):
            _count_later(_write_page_open, broker_id, slug, src, client_ip, user_agent)
        return src
    except Exception:
        return ""


def _count_compare(broker_id, client_ip, user_agent, query):
    """3.6: one «compare» event, on the server because opening /m/<name>/so-sanh is the act itself."""
    try:
        from db import funnel, kho_metrics
        if _own(query) or kho_metrics.is_crawler(user_agent):
            return
        _count_later(_write_compare, broker_id, client_ip, user_agent)
    except Exception:
        pass


BEACON_RATE_MAX = 60       # beacons per page and per IP in 10 minutes (same as /s/<token>/seen)
PAGE_BEACONS = ("contact", "ev", "seen")


def _beacon_gate(slug, body, client_ip, user_agent, kind):
    """Shared start of the three public beacons of /m/<name>. -> (broker_id, None) to go on, (None, (body, status)) to answer.
    404 for a page that is closed or unknown (same as the page), 429 over the rate limit, 400 when the body is not an object;
    a preview bot, no User-Agent, or the broker's own flag answers {"ok": true} without counting (the reason is not told)."""
    ok = re.fullmatch(r"[A-Za-z0-9_-]{1,40}", slug or "")
    verdict = bp.resolve_public(slug) if ok else "not_found"
    if verdict == "not_found":
        return None, ({"error": "not_found"}, 404)
    slug = verdict[1] if isinstance(verdict, tuple) else slug
    broker_id = bp.broker_id_for_slug(slug)
    if not broker_id or _gate_closed(broker_id):
        return None, ({"error": "not_found"}, 404)
    if share._persisted_limited("mpage.", kind, "m/" + slug.lower(), client_ip, BEACON_RATE_MAX):
        return None, ({"error": "rate_limited"}, 429)
    if not isinstance(body, dict):
        return None, ({"error": "bad_request"}, 400)
    return (broker_id, slug.lower()), None


def _beacon_skip(body, user_agent):
    from db import kho_metrics
    return kho_metrics.is_crawler(user_agent) or bool(body.get("own"))


def beacon_contact(slug, body, client_ip, user_agent=None):
    """POST /m/<name>/contact {"channel": "phone|zalo|telegram|whatsapp"} (3.5): a tap on a channel of the «Liên hệ» sheet at the
    top of the page. One row in share_contact_clicks (Q4: the shared log, so the Dashboard's «Liên hệ» counts it), token
    'm/<name>', no listing, no client. «call» is stored as «phone». Every tap counts (Q11), only the broker's own is dropped."""
    got, early = _beacon_gate(slug, body, client_ip, user_agent, "contact")
    if early:
        return early
    broker_id, slug = got
    channel = str(body.get("channel") or "").strip().lower()
    channel = "phone" if channel == "call" else channel
    if channel not in broker_contacts.CLICK_CHANNELS:
        return {"error": "bad_channel"}, 400
    if _beacon_skip(body, user_agent):
        return {"ok": True}, 200
    try:
        from db import kho_metrics
        sent = str(body.get("src") or "")
        src = sent if sent in kho_metrics.VISIT_SOURCES and sent != "m" else _visit_src("m/" + slug, user_agent, None, None)
        broker_contacts.log_click("m/" + slug, broker_id, channel, src=src)
    except Exception:
        pass
    return {"ok": True}, 200


def beacon_event(slug, body, client_ip, user_agent=None):
    """POST /m/<name>/ev {"kind": "map|filter|save|share"} (3.6): one behaviour event, same visitor + same kind inside 30
    minutes = one. «compare» is counted by the server when /so-sanh is served, so it is refused here (400). {"kind": "visit",
    "vid": code} is not an event: it registers the visitor's random code for «Khách xem» (Q1) and nothing else."""
    got, early = _beacon_gate(slug, body, client_ip, user_agent, "ev")
    if early:
        return early
    broker_id, slug = got
    kind = str(body.get("kind") or "")
    if kind not in ("visit", "map", "filter", "save", "share"):
        return {"error": "bad_kind"}, 400
    if _beacon_skip(body, user_agent):
        return {"ok": True}, 200
    try:
        from db import funnel
        if kind == "visit":
            bp.record_visitor(broker_id, body.get("vid"))
        else:
            bp.record_page_event(broker_id, kind, funnel.visitor_key(client_ip, user_agent))
    except Exception:
        pass
    return {"ok": True}, 200


def beacon_seen(slug, body, client_ip, user_agent=None):
    """POST /m/<name>/seen {"ids": [...]} (3.8): cards that stayed on screen >= 1 s. At most 50 ids, only homes on the page now."""
    got, early = _beacon_gate(slug, body, client_ip, user_agent, "seen")
    if early:
        return early
    broker_id, slug = got
    raw = body.get("ids")
    if not isinstance(raw, list):
        return {"error": "bad_request"}, 400
    if _beacon_skip(body, user_agent):
        return {"ok": True}, 200
    try:
        from db import funnel
        ids = []
        for lid in raw[:bp.SEEN_MAX]:
            lid = str(lid or "")
            if lid not in ids and re.fullmatch(r"[A-Za-z0-9_:.-]{1,80}", lid) and bp.listing_on_page(broker_id, lid):
                ids.append(lid)
        bp.record_impressions(broker_id, ids, funnel.visitor_key(client_ip, user_agent))
    except Exception:
        pass
    return {"ok": True}, 200


def _gate_closed(broker_id):
    """REMINDGATE2b (Khanh 06/12): a broker outside the test group (group gate on) has his /m/ page closed with the
    shared 404, like his /s/ pages; switch off -> never. No booking exception here: /m/ is one public page for every
    renter; a renter who already booked keeps the status / cancel calls (only the views, «book» and shortlist close)."""
    from db import group_status
    return bool(broker_id) and broker_id in group_status.renter_excluded()


def detail_for(path, raw_query, query, client_ip, user_agent=None, referer=None):
    """BROKERKHO-DETAIL (04/12/2026): GET /m/<name>/<listing id> = the /s/ listing detail of one home on the page.

    Same gates as the page: a closed page (free / banned / unknown name), or a listing that is not on it right now
    (hidden, rented, another broker's, a duplicate, unknown) answers the one shared 404. Noindex follows the page's
    Google switch. A view is counted for the stock page (broker_page_views), never as a share page."""
    lang = _lang(query)
    slug, _sep, lid = path.partition("/")
    lid = lid.strip("/")
    if lid == COMPARE_PATH:
        return compare_for(slug, raw_query, query, client_ip, user_agent)
    ok = re.fullmatch(r"[A-Za-z0-9_-]{1,40}", slug) and re.fullmatch(r"[A-Za-z0-9_:.-]{1,80}", lid)
    verdict = bp.resolve_public(slug) if ok else "not_found"
    if verdict == "not_found":
        return 404, not_found_html(lang), dict(NOT_FOUND_HEADERS)
    if isinstance(verdict, tuple):
        return 301, "", {"Location": "/m/%s/%s" % (verdict[1], quote(lid, safe=":")) + (("?" + raw_query) if raw_query else "")}
    broker_id = bp.broker_id_for_slug(slug)
    if _gate_closed(broker_id) or not bp.listing_on_page(broker_id, lid):
        return 404, not_found_html(lang), dict(NOT_FOUND_HEADERS)
    row = db.get_listing(lid)
    if not row:
        return 404, not_found_html(lang), dict(NOT_FOUND_HEADERS)
    page = bp.get_page(broker_id)
    slug = slug.lower()
    from db import funnel, kho_metrics
    src = "" if kho_metrics.is_crawler(user_agent) else _visit_src("m/%s/%s" % (slug, lid), user_agent, referer, query)
    html = share.render_stock_detail(broker_id, row, lang, self_href="/m/%s/%s" % (slug, quote(lid, safe=":")),
                                     back_href="/m/%s%s" % (slug, "?lang=en" if lang == "en" else ""),
                                     palette=page["palette"], noindex=not page["seo_index"], client_ip=client_ip,
                                     m_slug=slug, og_wait=_og_wait(user_agent), own=_own(query), src=src,
                                     queue_translation=not kho_metrics.is_crawler(user_agent))   # MTRANSGUARD 12/12
    # LISTINGREPORT L2 11/12: one luat for /s/ and /m/ (is_crawler: no User-Agent is not a view), and the broker's own open
    # (?own=1, carried by m-data.js for the whole visit) is not a view either. A preview bot is kept as a «lượt dán».
    if kho_metrics.is_crawler(user_agent):
        app = kho_metrics.preview_app(user_agent)
        if app:
            funnel.record_preview("m", "m/%s/%s" % (slug, lid), app)
    elif not _own(query):
        try:
            bp.count_view(broker_id, lid)
        except Exception:      # a counter never breaks the page
            pass
        # H7 07/12: the same open is one open of the broker's funnel (source 'm'); the funnel total reads only this,
        # not broker_page_views, so one open is never counted twice.
        try:
            funnel.record_open("m/%s/%s" % (slug, lid), broker_id, listing_id=lid, source="m",
                               visitor_key=funnel.visitor_key(client_ip, user_agent), src=src)
        except Exception:
            pass
    return 200, html, ({} if page["seo_index"] else dict(NOT_FOUND_HEADERS))


COMPARE_PATH = "so-sanh"
COMPARE_MAX = 6


def compare_for(slug, raw_query, query, client_ip, user_agent=None):
    """BROKERKHO-COMPARE (Khanh 04/12/2026): GET /m/<name>/so-sanh?ids=a,b,... = the /s/ compare table for the picked
    homes. Only listings on the page right now count (hidden / rented / another broker's / unknown are dropped), at most
    COMPARE_MAX; fewer than two left, or a closed page, is the shared 404. Always noindex (a page made from a query)."""
    lang = _lang(query)
    ok = re.fullmatch(r"[A-Za-z0-9_-]{1,40}", slug or "")
    verdict = bp.resolve_public(slug) if ok else "not_found"
    if verdict == "not_found":
        return 404, not_found_html(lang), dict(NOT_FOUND_HEADERS)
    if isinstance(verdict, tuple):
        return 301, "", {"Location": "/m/%s/%s" % (verdict[1], COMPARE_PATH) + (("?" + raw_query) if raw_query else "")}
    broker_id = bp.broker_id_for_slug(slug)
    if _gate_closed(broker_id):
        return 404, not_found_html(lang), dict(NOT_FOUND_HEADERS)
    ids = []
    for lid in str(query.get("ids") or "").split(","):
        lid = lid.strip()
        if lid and lid not in ids and re.fullmatch(r"[A-Za-z0-9_:.-]{1,80}", lid) and bp.listing_on_page(broker_id, lid):
            ids.append(lid)
        if len(ids) >= COMPARE_MAX:
            break
    rows = [r for r in (db.get_listing(lid) for lid in ids) if r]
    if len(rows) < 2:
        return 404, not_found_html(lang), dict(NOT_FOUND_HEADERS)
    page = bp.get_page(broker_id)
    slug = slug.lower()
    suffix = "?lang=en" if lang == "en" else ""
    html = share.render_stock_compare(
        broker_id, rows, lang, detail_hrefs=["/m/%s/%s%s" % (slug, quote(r["id"], safe=":"), suffix) for r in rows],
        back_href="/m/%s%s" % (slug, suffix), self_href="/m/%s/%s" % (slug, COMPARE_PATH),
        ids=",".join(ids), palette=page["palette"], client_ip=client_ip, og_wait=_og_wait(user_agent),
        queue_translation=not _is_crawler_ua(user_agent))   # MTRANSGUARD 12/12
    _count_compare(broker_id, client_ip, user_agent, query)
    return 200, html, dict(NOT_FOUND_HEADERS)


STOCK_ACTIONS = ("book", "booking-status", "booking-cancel", "contact", "report")


def stock_action(slug, lid, action, body, client_ip, telegram_user_id=None):
    """BROKERKHO-DETAIL part 1+2 (Khanh 04/12): POST /m/<name>/<listing>/<action> = the /s/ booking, booking status /
    cancel, contact tap and report, for the owner of the page. Same gates as the detail (closed page or a listing not on
    it -> 404, an old name follows its alias); the /s/ handler then runs on the hidden share page of that listing
    (db.broker_page.stock_share_token), so the booking reaches the page owner and is not counted as a send."""
    if action not in STOCK_ACTIONS:
        return {"error": "not_found"}, 404
    ok = re.fullmatch(r"[A-Za-z0-9_-]{1,40}", slug or "") and re.fullmatch(r"[A-Za-z0-9_:.-]{1,80}", lid or "")
    verdict = bp.resolve_public(slug) if ok else "not_found"
    if verdict == "not_found":
        return {"error": "not_found"}, 404
    broker_id = bp.broker_id_for_slug(verdict[1] if isinstance(verdict, tuple) else slug)
    if not broker_id or not bp.listing_on_page(broker_id, lid) or (
            action not in ("booking-status", "booking-cancel") and _gate_closed(broker_id)):
        return {"error": "not_found"}, 404
    body = dict(body or {}) if isinstance(body, dict) else {}
    if action in ("book", "report"):
        body["listing_id"] = lid          # the page is for this one listing; a different id in the body is ignored
    token = bp.stock_share_token(broker_id, lid)
    if action == "book":
        return share.handle_booking(token, body, client_ip, telegram_user_id=telegram_user_id)
    if action == "booking-status":
        return share.handle_booking_status(token, body, client_ip)
    if action == "booking-cancel":
        return share.handle_booking_cancel(token, body, client_ip)
    if action == "contact":
        return share.handle_contact_click(token, body, client_ip)
    return share.handle_report(token, body, client_ip)


def _saved_ids(slug, body, client_ip):
    """Shared gates of the two saved-homes buttons: rate limit, page open, listings still on the page (first 50 looked at,
    no repeats). Returns (broker_id, ids) or (None, (error dict, status))."""
    if not kho_public.rate_hit_plain(client_ip, "m"):
        return None, ({"error": "rate_limited"}, 429)
    ok = re.fullmatch(r"[A-Za-z0-9_-]{1,40}", slug or "")
    verdict = bp.resolve_public(slug) if ok else "not_found"
    if verdict == "not_found":
        return None, ({"error": "not_found"}, 404)
    broker_id = bp.broker_id_for_slug(verdict[1] if isinstance(verdict, tuple) else slug)
    raw = (body or {}).get("ids") if isinstance(body, dict) else None
    if not broker_id or _gate_closed(broker_id) or not isinstance(raw, list):
        return None, ({"error": "not_found"}, 404)
    ids = []
    for lid in raw[:50]:
        lid = str(lid or "")
        if lid not in ids and re.fullmatch(r"[A-Za-z0-9_:.-]{1,80}", lid) and bp.listing_on_page(broker_id, lid):
            ids.append(lid)
    if not ids:
        return None, ({"error": "not_found"}, 404)
    return broker_id, ids


def shortlist_post(slug, body, client_ip):
    """BROKERKHO-SHORTLIST (04/12): POST /m/<name>/shortlist {"ids": [...]} -> {"url": t.me/<renter bot>?start=m_<code>}.
    Same gates as the page; keeps only listings on it (first 10, no repeats); no renter bot configured -> 503.
    Since MASKMANY 10/12 this is the secondary button «Mở trong Telegram»; the primary one is askmany_post."""
    broker_id, ids = _saved_ids(slug, body, client_ip)
    if broker_id is None:
        return ids
    bot = kho_public._renter_bot_meta().get("renter_bot")
    if not bot:
        return {"error": "unavailable"}, 503
    code = bp.create_handoff(broker_id, ids[:bp.HANDOFF_MAX])
    return {"url": "https://t.me/%s?start=m_%s" % (bot, code)}, 200


def askmany_post(slug, body, client_ip):
    """MASKMANY 10/12 (Khanh: same flow as a broker sending many homes): POST /m/<name>/askmany {"ids": [...]} ->
    {"url": "/s/<token>", "token", "pick": first ids for the viewing list}. A /s/ page of the saved homes (first 10) made by
    bp.create_ask_page; the renter books there exactly like on a broker's link, the booking reaches this broker."""
    broker_id, ids = _saved_ids(slug, body, client_ip)
    if broker_id is None:
        return ids
    ids = ids[:bp.HANDOFF_MAX]
    token = bp.create_ask_page(broker_id, ids)
    lang = "en" if str((body or {}).get("lang") or "") == "en" else ""
    return {"url": "/s/%s%s" % (token, "?lang=en" if lang else ""), "token": token, "pick": ids[:ASK_PICK_MAX]}, 200


ASK_PICK_MAX = 5   # the /s/ viewing list holds at most 5 homes (BOOKALL_JS MAX, line bk_max)


def api_listings(slug, query, client_ip):
    """GET /api/m/{slug}/listings -> ({"items", "total"}, 200) or 404 like the page (spec 6)."""
    if not kho_public.rate_hit_plain(client_ip, "m"):
        return {"error": "rate_limited"}, 429
    if bp.resolve_public(slug) != "ok" or _gate_closed(bp.broker_id_for_slug(slug)):
        return {"error": "not_found"}, 404
    broker_id = bp.broker_id_for_slug(slug)
    lang = _lang(query)
    items = _load_listings(broker_id)
    area = str(query.get("area") or "").strip()
    q = str(query.get("q") or "").strip().lower()
    group = str(query.get("group") or "").strip()
    if group.isdigit():
        g = next((g for g in bp.list_groups(broker_id) if str(g["id"]) == group), None)
        keep = set(g["listing_ids"]) if g else set()
        items = [i for i in items if i["id"] in keep]
    if area:
        items = [i for i in items if i["area"] == area]
    if q:
        items = [i for i in items if q in " ".join((_title(i, lang), i["area"], i["street"])).lower()]
    items.sort(key=lambda i: (i["price"] is None, i["price"] or 0, i["id"]))
    try:
        offset, limit = max(int(query.get("offset", 0)), 0), min(max(int(query.get("limit", 50)), 1), 100)
    except ValueError:
        offset, limit = 0, 50
    page = [{"id": i["id"], "area": i["area"], "price": i["price"], "html": _row(i, lang, slug.lower())} for i in items[offset:offset + limit]]
    return {"items": page, "total": len(items)}, 200


def api_areas(slug, query, client_ip):
    """GET /api/m/{slug}/areas -> areas with counts only (never a listing's own position, M2/M3)."""
    if not kho_public.rate_hit_plain(client_ip, "m"):
        return {"error": "rate_limited"}, 429
    if bp.resolve_public(slug) != "ok" or _gate_closed(bp.broker_id_for_slug(slug)):
        return {"error": "not_found"}, 404
    items = _load_listings(bp.broker_id_for_slug(slug))
    return {"areas": [{"name": n, "count": c} for n, c in _areas(items)], "map_url": None}, 200


MAP_SOURCE = "m_page"        # label of the loads this page spends in near_map_loads_src (MMAP 10/12)


def api_mapmode(slug, client_ip, now=None):
    """MMAP 10/12: GET /api/m/{slug}/mapmode -> {"mode": "dynamic", "key"} or {"mode": "static"}; public, no login.
    The per-IP limit (30 an hour) is public_rate's "mapmode" kind, applied by the server before this runs. Same page gates as
    the page itself (a closed page answers 404 and spends nothing). Each dynamic answer is one load of the shared monthly
    budget (renter.near_quota), labelled m_page. The key is whatever near_quota hands out for the browser (never read here)."""
    ok = re.fullmatch(r"[A-Za-z0-9_-]{1,40}", slug or "")
    if not ok or bp.resolve_public(slug) != "ok" or _gate_closed(bp.broker_id_for_slug(slug)):
        return {"error": "not_found"}, 404
    from renter import near_quota
    try:
        return near_quota.mode(time.time() if now is None else now, source=MAP_SOURCE), 200
    except Exception:      # a locked or missing counter never breaks the page: it just gets the static map
        return {"mode": "static"}, 200


# ---------------------------------------------------------------- mini app (settings) routes
def _locked(broker_id):
    """The 402 payload when the broker may not use s_stock, else None (spec 3.1)."""
    refusal = gate.feature_refusal(broker_id, bp.FEATURE)
    if refusal is None:
        return None
    you = _you(broker_id)
    page = bp.get_page(broker_id)
    payload = {"error": "tier_required", "feature": bp.FEATURE, "required_tier": refusal["required_tier"], "you": you,
               "copy": copy.pairs()}
    if page:
        payload.update(state="expired", slug=page["slug"], text_vi=_t("C39", "vi", slug=page["slug"], you=you),
                       text_en=_t("C39", "en", slug=page["slug"], you=you))
    else:
        payload.update(state="locked", text_vi=_t("C37", "vi", you=you), text_en=_t("C37", "en", you=you))
    return payload


_NO_SYNC = object()


def _settings_payload(broker_id, username=_NO_SYNC):
    """`username`: the Telegram username from initData (None = the broker has none). Given only by GET, which is when
    the page name follows the username (Khanh 04/12); writes keep the name as it is."""
    if username is not _NO_SYNC:
        if (db.get_broker(broker_id) or {}).get("username") != username:
            db.update_broker(broker_id, username=username)
        bp.sync_page_name(broker_id, username)
    broker = db.get_broker(broker_id) or {}
    name = (broker.get("display_name") or broker.get("name") or "")
    page = bp.get_or_create_page(broker_id)
    you = _you(broker_id)
    is_user = bp.slug_is_username(page, broker_id)
    names = {"name_sub_vi": _t("C40", "vi", you=you) if is_user else "",
             "name_sub_en": _t("C40", "en", you=you) if is_user else "",
             "name_note_vi": "" if is_user else _t("C41", "vi", You=you.capitalize(), you=you),
             "name_note_en": "" if is_user else _t("C41", "en", You=you.capitalize(), you=you)}
    trust = bp.trust(broker_id)
    base = send_rules.public_base_url() or ""
    # BROKERKHO-SETTINGS 04/12: the homes that can be on the page (shown + hidden); Căn ẩn and Nhóm căn list only these
    page_items = _load_listings(broker_id, include_hidden=True)
    og_id = page["og_image_listing_id"]
    og_item = next((x for x in page_items if x["id"] == og_id), None) if og_id else None
    og_title = " · ".join(x for x in (_title(og_item, "vi"), og_item["street"] or og_item["area"]) if x) if og_item else ""
    return {
        **names, "slug_is_username": is_user,
        "page_listing_ids": [x["id"] for x in page_items], "og_image_title": og_title,
        "slug": page["slug"], "url": base + "/m/" + page["slug"], "counts": bp.counts(broker_id),
        "avatar_url": page["avatar_url"], "cover_url": page["cover_url"], "bio_len": len(str(broker.get("bio") or "")),
        "initial": (name.strip()[:1] or "?").upper(),
        "verified": trust["verified"], "rented_n": trust["rented_n"], "palette": page["palette"], "list_style": page["list_style"],
        "groups": bp.list_groups(broker_id), "hidden_ids": bp.hidden_listing_ids(broker_id),
        "seo_index": bool(page["seo_index"]), "og_image_listing_id": page["og_image_listing_id"],
        "og_description": page["og_description"], "you": you, "copy": copy.pairs(),
    }


def get_settings(r):
    locked = _locked(r.broker)
    if locked:
        return locked, 402
    # initData always carries the user; demo mode (WEBAPP_DEV) has none, so the stored username is kept there
    username = r.auth_user.get("username") if r.auth_user.get("id") else (db.get_broker(r.broker) or {}).get("username")
    return _settings_payload(r.broker, username or None), 200


def _bad(field):
    return {"error": "bad_field", "field": field}, 400


def _media_ok(value):
    return value == "" or (isinstance(value, str) and value.startswith("/media/") and len(value) <= 300
                           and ".." not in value and "//" not in value[1:] and "?" not in value)


def put_settings(r):
    locked = _locked(r.broker)
    if locked:
        return locked, 402
    body, fields = r.body or {}, {}
    for key, value in body.items():
        if key in ("avatar_url", "cover_url"):
            if not _media_ok(value):
                return _bad(key)
        elif key == "palette":
            if value not in bp.PALETTES:
                return _bad(key)
        elif key == "list_style":
            if value not in bp.LIST_STYLES:
                return _bad(key)
        elif key == "seo_index":
            if not isinstance(value, (bool, int)) or value not in (0, 1, True, False):
                return _bad(key)
        elif key == "og_description":
            if not isinstance(value, str) or len(value) > bp.OG_DESCRIPTION_MAX:
                return _bad(key)
            value = re.sub(r"\s+", " ", value).strip()
        elif key == "og_image_listing_id":
            if not isinstance(value, str):
                return _bad(key)
            if value and db.owner_of("listing", value) != r.broker:
                return {"error": "not_found"}, 404
        else:
            return _bad(key)
        fields[key] = value
    _settings_payload(r.broker)                       # makes sure the row exists
    bp.update_page(r.broker, fields)
    return _settings_payload(r.broker), 200


def set_hidden(r):
    body = r.body or {}
    lid, hidden = body.get("listing_id"), body.get("hidden")
    if not isinstance(lid, str) or not lid or not isinstance(hidden, bool):
        return _bad("listing_id" if not isinstance(lid, str) or not lid else "hidden")
    if db.owner_of("listing", lid) != r.broker:
        return {"error": "not_found"}, 404
    return {"counts": bp.set_hidden(r.broker, lid, hidden)}, 200


def _group_ids_ok(broker_id, ids):
    return isinstance(ids, list) and all(isinstance(i, str) and db.owner_of("listing", i) == broker_id for i in ids)


def create_group(r):
    locked = _locked(r.broker)
    if locked:
        return locked, 402
    try:
        group = bp.create_group(r.broker, (r.body or {}).get("title"))
    except ValueError:
        return _bad("title")
    return group, 201


def update_group(r):
    locked = _locked(r.broker)
    if locked:
        return locked, 402
    body = r.body or {}
    ids = body.get("listing_ids")
    if ids is not None and not _group_ids_ok(r.broker, ids):
        return {"error": "not_found"}, 404
    try:
        group = bp.update_group(r.broker, int(r.p["group"]), title=body.get("title"), listing_ids=ids, position=body.get("position"))
    except (ValueError, TypeError):
        return _bad("title")
    return (group, 200) if group else ({"error": "not_found"}, 404)


def delete_group(r):
    locked = _locked(r.broker)
    if locked:
        return locked, 402
    return ({"deleted": True}, 200) if bp.delete_group(r.broker, int(r.p["group"])) else ({"error": "not_found"}, 404)


def verify_phone(r):
    """Queue the bot message that asks the broker to share the number with Telegram's own button (spec 5.5)."""
    from db import notify
    notify.queue_notification("broker_phone_invite", payload={"broker_id": r.broker})
    return {"sent": True}, 200
