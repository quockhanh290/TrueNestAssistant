"""REQUI (16/11): the language-safe view model of the renter request page (summary card and the Kho link card).

Text and numbers only; the page draws them. The Kho count comes from renter_stock.stock_units, the same match
function the Kho page uses, so the two numbers cannot differ."""
import datetime as dt

from renter import renter_stock, renter_text

MAX_EDITS = 3


def _band_money(value, lang):
    """Band price in the viewer's own shorthand (SLANG2 style): 10M, 12,5M, 1,000万, 1,250만."""
    from decimal import Decimal
    million = Decimal(value) / Decimal(1_000_000)
    if lang in ("zh", "ko"):
        number = format(million * 100, ",f")
        number = number.rstrip("0").rstrip(".") if "." in number else number
        return number + ("万" if lang == "zh" else "만")
    number = format(million.normalize(), "f")
    if lang in ("vi", "ru"):
        number = number.replace(".", ",")
    return number + "M"


def _range_text(low, high, lang):
    money = lambda value: _band_money(value, lang)   # noqa: E731
    if low is not None and high is not None:
        return money(low) + " – " + money(high)
    if high is not None:
        return "≤ " + money(high)
    if low is not None:
        return "≥ " + money(low)
    return "—"


def _plain_range(low, high, lang):
    """Big-number part of the price: 10 - 15, 12,5 - 20 (vi/en/ru, unit text carries "million"); zh/ko keep 万/만."""
    def one(value):
        text = _band_money(value, lang)
        return text[:-1] if text.endswith("M") else text
    if low is not None and high is not None:
        return one(low) + " – " + one(high)
    if high is not None:
        return "≤ " + one(high)
    if low is not None:
        return "≥ " + one(low)
    return "—"


def _beds_text(values, lang):
    numbers = sorted(int(v) for v in values if str(v).isdigit())
    words = []
    if "studio" in values:
        words.append(renter_text.get("market_studio", lang))
    if numbers:
        span = str(numbers[0]) if len(numbers) == 1 else "%d\u2013%d" % (numbers[0], numbers[-1])
        words.append(span + " " + renter_text.get("edit_unit_bedrooms", lang))
    more = [str(v) for v in values if str(v).endswith("+")]      # BEDS4: "4+" .. "7+"
    if more:
        words.append(more[0])
    return ", ".join(words) if words else "\u2014"


def summary(fields, request, lang):
    """The "current request" card: price band, the three spec cells, chips and the edit/days meter."""
    areas = list(fields.get("areas") or [])
    excluded = list(fields.get("excluded_areas") or [])
    move_in = fields.get("move_in")
    try:
        move_text = renter_text.day_text(dt.date.fromisoformat(str(move_in)[:10]), lang) if move_in else "\u2014"
    except ValueError:
        move_text = "\u2014"
    chips = [{"kind": "area", "text": name} for name in areas]
    if isinstance(fields.get("lease_months"), int) and fields["lease_months"] >= 12:
        chips.append({"kind": "lease", "text": renter_text.get("summary_chip_lease12", lang)})
    if fields.get("furnishing") == "full":
        chips.append({"kind": "furnishing", "text": renter_text.get("summary_chip_furn", lang)})
    if fields.get("pets") == "none":
        chips.append({"kind": "pets", "text": renter_text.get("edit_pets_no", lang)})
    elif fields.get("pets") == "allowed":
        chips.append({"kind": "pets", "text": renter_text.get("edit_pets_yes", lang)})
    chips += [{"kind": "excluded", "text": renter_text.get("edit_excluded_chip", lang, area=name)} for name in excluded]
    if request.get("excluded_buildings"):      # CLIENTREAD3: refused buildings by name, read-only
        chips.append({"kind": "excluded", "text": renter_text.get(
            "edit_excluded_buildings", lang, buildings=", ".join(request["excluded_buildings"]))})
    used, left = request.get("edits_used", 0), request.get("edits_left")
    return {
        "price_text": _range_text(fields.get("min_price"), fields.get("max_price"), lang),
        "price_num": _plain_range(fields.get("min_price"), fields.get("max_price"), lang),
        "beds_text": _beds_text(fields.get("accepted_bedrooms") or [], lang),
        "areas_text": (areas[0] if len(areas) == 1 else renter_text.get("edit_areas_count", lang, n=len(areas)))
                      if areas else "\u2014",
        "move_in_text": move_text,
        "chips": chips,
        "left_text": None if left is None else renter_text.get("edit_left_short", lang, left=left),
        "dots": None if left is None else {"used": min(used, MAX_EDITS), "total": MAX_EDITS},
    }


def stock_card(row, now, photo_token, lang):
    """The "N matching homes" link card, or None when the Kho has nothing for this request."""
    units = renter_stock.visible_units(row)      # KHOINVITE (Khanh 09/12): None until the bot has suggested the stock
    if not units:
        return None
    known = renter_stock._known_codes(row)
    thumbs = []
    for unit in units[:3]:
        listing = unit["rep"]
        parsed = renter_stock.renter_offers.schema.normalize_parsed(listing.get("parsed") or {})
        renter_stock._key(row, unit, known)       # the photo route checks this stock code (as stock_page does)
        urls = renter_stock.renter_offers._photo_urls(
            dict(listing, parsed=parsed), row["id"], row.get("renter_telegram_id"), photo_token, now)
        if urls:
            thumbs.append(renter_stock.renter_offers.photos.thumb_url(urls[0]) or urls[0])
    cheapest = min(unit["price_vnd"] for unit in units)
    return {"count": len(units), "thumbs": thumbs, "path": "/kho/" + row["id"],
            "title": renter_text.get("edit_stock_title", lang, n=len(units)),
            "sub": renter_text.get("edit_stock_sub", lang,
                                   price=renter_text.money(cheapest / 1_000_000, lang, short=True))}
