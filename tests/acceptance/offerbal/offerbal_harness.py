"""OFFERBAL acceptance harness (07/12/2026, Opus). Spec: review-06-12/offer-balance-dac-ta-07-12.md (sections 2, 4, 5,
7 and the owner's decisions in section 9). Approved mock: C:/tmp/offerbal-mock-0707/shots (13 screens, approved 07/12).

ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.
A test that looks wrong: stop and report file:line + reason (README.md of this folder).

Three worlds, all existing harnesses, nothing new on the product side:
- offers worlds (HTTP): the OFFERDEDUP world (temporary SQLite, CB3 clock, fake bot, real threaded HTTP server, real
  RentInDanang photos so rule F of db/same_unit.py really groups the copies of one home);
- round worlds: the NEARMATCH world (LEADPRIO rounds, one fake clock, fake bot, real dispatch/send ticks);
- the mini app page: the real v3 files (index.html, api2.js, pages-r3-offers.js, renter3.css...) in headless Chromium,
  every /api/ call answered by the test, every text from the real renter_text tables. Only the DOM is read, never
  a class name the ASKQ branch may move: visible text, the existing data-offer-card / data-offers-state / data-price
  hooks, and the bottom bar buttons.
"""
import json
import pathlib
import re
import sys

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
_ACC = _HERE.parent
for sub in ("offerdedup", "near_match", "leadprio"):
    p = str(_ACC / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from offerdedup_harness import (  # noqa: E402,F401
    H, L, M, OFFERS, RENTER_TG, T, app, give, good, live_homes, me, offers, offers_row, real_photos, rw,
)

ROOT = _ACC.parent.parent
STATIC = ROOT / "webapp" / "static"
SIXTH = 77000106          # a sixth broker of the offers world (cb3 has L, T, M, H and N1)

# ---- approved wording (spec section 5, approved word for word in section 9) ------------------------------------------
OB = {
    "vi": {"OB1": "Xem thêm {n} căn", "OB2": "+{n} môi giới khác · từ {price}", "OB3": "Môi giới có căn này",
           "OB3b": "Giá thấp nhất", "OB4": "Chọn môi giới này",
           "OB5": "Chưa đủ căn hợp, TrueNest đã mời thêm môi giới cho bạn."},
    "en": {"OB1": "Show {n} more homes", "OB2": "+{n} more agents · from {price}", "OB3": "Agents offering this home",
           "OB3b": "Lowest price", "OB4": "Choose this agent",
           "OB5": "Not enough matching homes yet, so TrueNest has invited more agents for you."},
}


def ob(code, lang="vi", **slots):
    text = OB[lang][code]
    for key, value in slots.items():
        text = text.replace("{%s}" % key, str(value))
    return text


# ---- offers world ---------------------------------------------------------------------------------------------------
def chain_home(rw, priced, pics):
    """ONE real home sent by several brokers. priced = [(uid, price)]. Rule F ignores a photo held by >= 3 brokers
    (db/same_unit.py:5), so neighbours share their own pair of real photos: copy i and copy i+1 share pics[2i:2i+2].
    The group is the chain, the way same_unit_groups joins it. Returns the listing ids in the order of priced."""
    assert len(pics) >= 2 * (len(priced) - 1), "harness: not enough photos for the chain"
    ids = []
    for i, (uid, price) in enumerate(priced):
        lid = good(rw, uid, price, area_m2=60)
        own = []
        if i > 0:
            own += [dict(p, dhash=p["copy"]) for p in pics[2 * (i - 1):2 * i]]
        if i < len(priced) - 1:
            own += pics[2 * i:2 * i + 2]
        give(rw, lid, own)
        ids.append(lid)
    from db import unit_pick
    groups = unit_pick.same_unit_groups(ids)
    assert len(groups) == 1 and set(groups[0]) == set(ids), f"fixture: rule F must group the chain, got {groups}"
    return ids


def home_of(page, price):
    found = [h for h in page["homes"] if h["price_vnd"] == price]
    assert len(found) == 1, [(h["price_vnd"], h.get("broker_key")) for h in page["homes"]]
    return found[0]


def copies_of(home):
    """The other copies of one home (spec 2.2.2): list of {key, broker_key, broker_name, price_vnd, price_text}."""
    assert "copies" in home, f"spec 2.2.2: every offered home carries 'copies'; keys: {sorted(home)}"
    return home["copies"]


def detail(app, rid, key, uid=RENTER_TG):
    status, body = app.call("GET", OFFERS + rid + "/home/" + key, uid=uid)
    assert status == 200, (status, str(body)[:300])
    return body["home"]


def post_shortlist(app, rid, keys, uid=RENTER_TG):
    return app.call("POST", OFFERS + rid + "/shortlist", uid=uid, body={"keys": list(keys)})


def round_row(rw_or_w, mr, number=1):
    rows = rw_or_w.q("SELECT * FROM lead_rounds WHERE match_request_id=? AND round=?", mr, number)
    return rows[0] if rows else None


def max_round(rw_or_w, mr):
    rows = rw_or_w.q("SELECT MAX(round) r FROM lead_rounds WHERE match_request_id=?", mr)
    return int(rows[0]["r"] or 1) if rows else 1


def clock_start(rw_or_w, mr):
    """Spec 2.3: the 2-hour mark counts from lead_rounds.first_sent_at of the current round, else opened_at."""
    row = round_row(rw_or_w, mr, max_round(rw_or_w, mr))
    assert row, "harness: the request has no lead round"
    return float(row["first_sent_at"] or row["opened_at"])


def call_text(call):
    return str(call.get("text") or (call.get("kw") or {}).get("text") or "")


# ---- the mini app page in Chromium ----------------------------------------------------------------------------------
RID = "rr:ob0000000001"


def page_texts(lang="vi"):
    """Every text the offers page can read: the miniapp feature texts and the texts the offers route returns."""
    from renter import renter_offers, renter_text
    out = dict(renter_text.public_miniapp_texts(lang))
    out.update(renter_offers._page_texts(lang, True))
    return out


def _feature_texts(feature):
    from renter import renter_text
    try:
        return renter_text.public_miniapp_texts(feature)
    except Exception:
        return {}


BROKERS = ["Lê Hoàng Nam", "Trần Minh Anh", "Phạm Thu Hà", "Nguyễn Quốc Bảo", "Võ Thanh Tùng"]


def money(million):
    return ("%g" % million).replace(".", ",") + " triệu"


def ui_home(i, copies=(), **over):
    """One home of the offers JSON as the server sends it (renter_offers._public_home + offers_page fields)."""
    price = 7 + i * 0.5
    b = i % len(BROKERS)
    home = {"key": "h%d" % (i + 1), "broker_key": "b%d" % b, "broker_name": BROKERS[b], "title": "Căn %d" % (i + 1),
            "thumb": None, "price_vnd": int(price * 1_000_000), "price_text": money(price), "fit": 4.5,
            "fit_text": "Khớp 4.5/5", "fit_reason_text": None, "area_text": "60 m²", "rooms_text": "2PN",
            "area_label": "Mỹ An · Sơn Trà", "area_key": "son tra", "tags": [], "gone": False, "skipped": False,
            "selectable": True, "schedule_allowed": True, "in_shortlist": False, "viewing_state": None,
            "viewing_at": None, "cheaper_text": None, "cheaper_short": None, "cheaper_by_vnd": None,
            "price_position": None, "status_text": "", "deposit_text": "1 tháng", "furnishing_text": "Đầy đủ",
            "pet_text": "—", "available_text": "Trống ngay", "amenity_chips": [], "fit_gaps": [],
            "over_budget": False, "bedrooms_miss": False, "near": None,
            "copies": [ui_copy(i, j, price + 0.5 * (j + 1)) for j in range(copies)] if isinstance(copies, int)
            else list(copies)}
    home.update(over)
    return home


def ui_copy(i, j, million):
    b = (i + j + 1) % len(BROKERS)
    return {"key": "h%dc%d" % (i + 1, j + 1), "broker_key": "b%d" % b, "broker_name": BROKERS[b],
            "price_vnd": int(million * 1_000_000), "price_text": money(million)}


def ui_offers(n, copies=None, **request):
    copies = copies or {}
    homes = [ui_home(i, copies.get(i, 0)) for i in range(n)]
    req = {"id": RID, "language": "vi", "status": "open", "read_only": False, "reason": None, "reason_text": "",
           "days_left": 12, "can_request_more": True, "can_invite_near": False}
    req.update(request)
    return {"lang": "vi", "request": req, "page_size": 10,
            "summary": {"brokers": 5, "homes": n, "skipped": 0, "shown": n, "contacted": 0},
            "brokers": [{"key": "b%d" % i, "name": x, "initial": x[:1], "home_keys": [], "count": 0}
                        for i, x in enumerate(BROKERS)],
            "homes": homes, "filters": {"areas": [], "price_max": None, "price_chip": None},
            "best": {"price": ["h1"] if n else [], "fit": ["h1"] if n else [], "area": ["h1"] if n else []},
            "texts": page_texts("vi")}


def ui_detail(copies):
    home = ui_home(0, copies=copies, photos=[], amenities=[], floor_text="7", direction_text="—", baths_text="2",
                   fee_text="—", electric_text="—", water_text="—", contact_note=page_texts()["offer_contact_hidden"])
    return {"home": home, "texts": page_texts("vi")}


class MiniApp:
    """One page of the real v3 mini app; replies = {"GET /api/...": (status, json) | "hang" | "network"}."""

    def __init__(self, browser, path, replies):
        self.posts = []
        self.ctx = browser.new_context(viewport={"width": 390, "height": 844})
        self.page = self.ctx.new_page()
        self.replies = replies
        self.page.route("**/*", self._route)
        self.page.goto("http://ember.test/v3" + path + "?demo=1")

    def _route(self, route):
        req = route.request
        url = req.url
        if not url.startswith("http://ember.test"):
            return route.abort()
        path = url[len("http://ember.test"):].split("?")[0]
        if path.startswith("/static/"):
            f = STATIC / path[len("/static/"):]
            if not f.exists():
                return route.fulfill(status=404, body="")
            kind = {".js": "application/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
                    ".html": "text/html; charset=utf-8"}.get(f.suffix)
            return route.fulfill(body=f.read_bytes(), content_type=kind) if kind else route.fulfill(path=str(f))
        if path.startswith("/v3"):
            return route.fulfill(path=str(STATIC / "v3" / "index.html"), content_type="text/html; charset=utf-8")
        key = req.method + " " + path
        if req.method != "GET":
            try:
                body = json.loads(req.post_data or "{}")
            except ValueError:
                body = req.post_data
            self.posts.append((key, body))
        if key in self.replies:
            reply = self.replies[key]
            if reply == "hang":
                return None
            if reply == "network":
                return route.abort()
            return route.fulfill(status=reply[0], json=reply[1])
        if "/api/renter/texts/" in path:
            return route.fulfill(json={"texts": _feature_texts(path.rsplit("/", 1)[-1]), "fallback": False})
        if "/api/renter/schedule-texts/" in path:
            from renter import renter_text
            return route.fulfill(json={"texts": renter_text.public_schedule_texts("vi")})
        if req.method != "GET":
            return route.fulfill(json={"ok": True, "count": 1})
        return route.fulfill(json={})

    def wait(self, selector, timeout=15000):
        self.page.wait_for_selector(selector, timeout=timeout, state="attached")
        self.page.wait_for_timeout(250)

    def visible(self, selector):
        return self.page.evaluate(
            """s => [...document.querySelectorAll(s)].filter(e => e.getClientRects().length > 0
                 && getComputedStyle(e).visibility !== 'hidden').length""", selector)

    def text(self):
        return self.page.evaluate("() => document.body.innerText")

    def buttons(self):
        """Visible texts of the bottom bar (the self-drawn bottom buttons, rule A.3)."""
        return self.page.evaluate(
            """() => [...document.querySelectorAll('.actionbar button, [data-chrome] button')]
                 .filter(e => e.getClientRects().length > 0).map(e => e.innerText.trim())""")

    def click_text(self, text, exact=True):
        loc = self.page.get_by_text(text, exact=exact)
        assert loc.count() >= 1, f"no visible element with text {text!r}"
        loc.first.scroll_into_view_if_needed()
        loc.first.click()
        self.page.wait_for_timeout(300)

    def close(self):
        self.ctx.close()


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as pw:
        b = pw.chromium.launch()
        yield b
        b.close()


@pytest.fixture
def mini(browser):
    opened = []

    def make(path, replies):
        m = MiniApp(browser, path, replies)
        opened.append(m)
        return m
    yield make
    for m in opened:
        m.close()


def no_hex(src):
    return re.findall(r"#[0-9a-fA-F]{3,6}\b", re.sub(r"(?m)^\s*//.*$", "", src))
