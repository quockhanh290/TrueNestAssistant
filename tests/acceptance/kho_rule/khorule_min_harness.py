"""KHO-RULE harness for the price a broker takes a renter at (owner 55, 57, 58, 62, 64, 65, 67). Spec 2.M, 4.5.

Taken = min(the price asked, the broker's lowest in the card WHEN asked, his lowest in the card now).
The numbers: the renter asks 13.37 (no clock, id or area looks like it), the broker under it has 5.3, the homes to
compare cost 13, so the median is never mistaken for the price asked.
ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.
"""
import json
import re

from khorule_ask_harness import (  # noqa: F401
    BROKER_TOKEN, L, M, NAMES, PICK, RENTER_TG, SLOTS, T, THIRD, agreements, app, ask_all, confirm_at, decline, homes,
    leaks, named, no_ops_send, post_times, prod, put, refused, resave, rw, scheduled, sql, together, view,
)
from khorule_harness import walk
from khorule_renter_harness import H
from cb2b_harness import buttons  # after the KHO harness, which puts its folder on sys.path

QUOTE, OWN, LOWER = 13_370_000, 5_300_000, 4_600_000
BETWEEN, ABOVE, AREA = 9_100_000, 14_900_000, 13_000_000
RAISES = {"between": BETWEEN, "to_the_asked": QUOTE, "above_the_asked": ABOVE}

# decision 65 (replaces 56 and 61), 57, 62, 38: the approved Vietnamese words
LOWEST = ("Khách muốn xem căn {home} của anh/chị. Giá thấp nhất anh/chị đã đăng cho căn này là {own}. "
          "Nếu nhận thì nhận khách này ở giá {own}. Không theo được giá thì bỏ qua.")
LOWEST_LINE = "{i}. {home}: {own}, giá thấp nhất anh/chị đã đăng."
# 1c (Khanh duyệt nguyên văn 12/12, bản A): one home that other brokers also post replaces LOWEST and decision 79's
# market line; a home of one broker keeps LOWEST.
SHARED = ("Có khách đặt lịch xem căn {home} của anh/chị. Mức giá nhận khách: {price}. "
          "Căn này còn {n} môi giới khác cùng đăng. Anh/chị xác nhận nếu nhận khách ở mức giá này; "
          "nếu không theo được giá, anh/chị bỏ qua tin này.")
LINE_SHARED = "{i}. {home}: mức giá nhận khách {price}, còn {n} môi giới khác cùng đăng."   # 1c P1, Khanh 12/12
BOOKED_LOWER = "{broker} nhận cho bạn xem căn {home} ở giá {price}, thấp hơn {quoted} bạn đã xin."
REMINDER = "Khách đã chọn {n} căn của anh/chị. Anh/chị chọn một giờ xem phù hợp nhé."
RAISED = ("Khách muốn xem căn {home} của anh/chị. Lúc khách yêu cầu, tin ghi {quoted}, giờ ghi {own}. "
          "Nếu đồng ý thì nhận khách này ở giá {quoted}, tin vẫn ghi {own}. Không theo được giá thì bỏ qua.")
MANY = "Khách chọn 2 căn của anh/chị. Có thể nhận căn này và bỏ căn kia."
DROPPED_59 = "Khách xin xem căn"


def said(amount):
    return ("%f" % (amount / M)).rstrip("0").rstrip(".").replace(".", ",") + " triệu"


def words(template, uid=T, **slots):
    """The approved words as a pattern: the broker's own pronoun, any home name unless one is given."""
    from db.brokers import with_pronoun
    slots.setdefault("home", "\x00")
    text = with_pronoun(template.format(**slots), uid)
    return "[^\\n]+?".join(re.escape(part) for part in text.split("\x00"))


def reprice(rw, lid, amount):
    sql(rw, "UPDATE tg_listings SET parsed=json_set(parsed, '$.price_vnd', ?) WHERE id=?", (int(amount), lid))


def remove(rw, lid, status="deleted"):
    rw.bind()
    assert rw.db.set_listing_status(lid, status), "fixture: the status is written"


def area(rw):
    """Five homes to compare, counted by the area (decision 17) and on neither stock."""
    for _ in range(5):
        rw.set_status(put(rw, H, AREA), "uncertain")


# ---- the homes. Each returns (the copy at the price asked, the listing whose price the case edits)


def under(rw, own=OWN):
    """L asks the main price, T has one listing under it."""
    area(rw)
    return put(rw, L, QUOTE, ["u-1", "u-2"]), put(rw, T, own, ["u-1", "u-2"])


def dearer(rw):
    """T asks more than the main price."""
    return under(rw, ABOVE)


def alone(rw):
    """Only T, one listing: the price asked is his own."""
    area(rw)
    mine = put(rw, T, QUOTE)
    return mine, mine


def twins(rw):
    """Decisions 58 + 66: T alone with two listings of one home, 5.3 and 13.37, two shared photos."""
    area(rw)
    cheap = put(rw, T, OWN, ["w-1", "w-2"])
    return put(rw, T, QUOTE, ["w-1", "w-2"]), cheap


def bridged(rw):
    """Decisions 58 + 63: T's two listings share no photo, L's copy joins them."""
    area(rw)
    cheap = put(rw, T, OWN, ["g-1", "g-2"])
    put(rw, L, QUOTE, ["g-1", "g-2", "g-3", "g-4"])
    return put(rw, T, QUOTE, ["g-3", "g-4"]), cheap


def twins_under(rw):
    """T's two listings are both under the price L asks, so neither of T's own numbers is the price asked."""
    area(rw)
    cheap = put(rw, T, OWN, ["t-1", "t-2"])
    put(rw, T, OWN + 100_000, ["t-1", "t-2", "t-3", "t-4"])
    return put(rw, L, QUOTE, ["t-3", "t-4"]), cheap


ALPHA, BETA = "Alpha House", "Beta House"
OWN_BETA, QUOTE_BETA = 6_100_000, 12_900_000


def two_homes(rw):
    """T is under the price asked in two homes, each with its own prices."""
    area(rw)
    alpha = put(rw, T, OWN, ["al-1", "al-2"], building_name=ALPHA)
    put(rw, L, QUOTE, ["al-1", "al-2"], building_name=ALPHA)
    beta = put(rw, T, OWN_BETA, ["be-1", "be-2"], building_name=BETA)
    put(rw, THIRD, QUOTE_BETA, ["be-1", "be-2"], building_name=BETA)
    return beta, alpha


def asked(app, rw, build=under):
    return scheduled(app, rw, build=build)


def row(app, rid, uid=T):
    """The broker's one line on /pick."""
    found = homes(app, rid, uid)
    assert len(found) == 1, "one line for one home"
    assert found[0].get("listing_id"), "the line names its listing"
    return found[0]


def taken_at(app, rid, expected, uid=T):
    home = row(app, rid, uid)
    assert home.get("agree_price_vnd") == expected, home
    return {home["listing_id"]: expected}


def to(calls, uid=T):
    return [c for c in calls if c["method"] == "send_message" and c["chat_id"] == uid]


def texts(calls, uid=T):
    found = [c["text"] for c in to(calls, uid)]
    assert found, "fixture: the broker got a message"
    return found


def nudged(rw, bot):
    """What goes out twelve hours later."""
    rw.at(0, 20, 5)
    rw.bind()
    assert prod("db.renter").queue_viewing_nudges(rw.clock.t), "fixture: the brokers are nudged"
    first = len(bot.calls)
    rw.deliver(bot)
    assert len(bot.calls) > first, "fixture: the nudge went out"
    return bot.calls[first:]


def booked_text(rw, uid=T):
    rw.at(0, 12)
    found = [t for t in rw.told(rw.tick()) if NAMES[uid] in t]
    assert len(found) == 1, "one booked message, no message of its own for the price: %r" % found
    return found[0]


def cancelled_by_renter(app, rw, rid, uid=T):
    rw.bind()
    key = prod("db.renter").offer_code(rid, "broker", str(uid))
    status, body = app.call("POST", "/api/renter/schedule/%s/cancel" % rid, uid=RENTER_TG, body={"key": key})
    assert status == 200, (status, body)


# ---- silence about the price asked


def forms(amount):
    """Every usual way to write this amount."""
    million = ("%f" % (amount / M)).rstrip("0").rstrip(".")
    sep = "[\\s.,  _]?"
    grouped = sep.join(re.escape(p) for p in "{:,}".format(amount).split(","))
    out = [r"(?<![\d.,])%s(?![\d])" % grouped]
    short = re.escape(million).replace(r"\.", "[.,]")
    if "." in million:
        out.append(r"(?<![\d.,])%s0*(?![\d])" % short)
        out.append(r"(?<![0-9A-Za-z])%s(?![0-9A-Za-z])" % sep.join(
            re.escape(p) for p in "{:,}".format(amount // 1000).split(",")))
        hundred = amount // 10_000
        out.append(r"(?<![0-9A-Za-z])%d\s*(?:vạn|万|만)" % hundred)
    else:
        out.append(r"(?<![\d.,])%s(?:[.,]0+)?\s*(?:tr|triệu|trieu|mil|M\b)" % short)
    return re.compile("|".join(out))


def shows(value, amount=QUOTE):
    """Whether a body, a message or a button gives this amount away: keys and values, numbers and words."""
    numbers = {amount, amount / M} - ({amount // M} if amount % M == 0 else set())
    if amount % M:
        numbers.add(amount // 1000)
        for _key, item in walk(value):
            if type(item) in (int, float) and item in numbers:
                return True
    else:
        for _key, item in walk(value):
            if type(item) in (int, float) and item == amount:
                return True
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str)
    return bool(forms(amount).search(text))


def silent(value, amount=QUOTE, where=""):
    assert not shows(value, amount), "the price asked is given away: %s" % where


def whole(call):
    """A sent message as data: its words, the label, link and callback of every button, every other argument."""
    out = {"text": call["text"], "kw": {k: str(v) for k, v in call["kw"].items() if k != "reply_markup"}}
    if call["kw"].get("reply_markup") is not None:
        out["buttons"] = [b.to_dict() for b in buttons(call)]
    return out
