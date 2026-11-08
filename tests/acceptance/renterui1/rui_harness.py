"""Shared harness for RENTERUI1 acceptance (Opus round 0, 08/11/2026; R21: Codex must not edit).

Real paths only: GET/POST through webapp/server.py on a local port, HTML read as a DOM tree
(html.parser), time from the shared fake clock of tests/acceptance/multi/mt_harness.py
(Harness.offset moves time.time and db.vntime.now together).
"""
import datetime as dt
import http.client
import json
import pathlib
import re
import sys
import threading
from html.parser import HTMLParser
from zoneinfo import ZoneInfo


def _root():
    for p in pathlib.Path(__file__).resolve().parents:
        if (p / "bot.py").exists() and (p / "webapp").is_dir():
            return p
    raise RuntimeError("repo root not found")


ROOT = _root()
for extra in (ROOT, ROOT / "tests" / "acceptance" / "multi", ROOT / "webapp"):
    if str(extra) not in sys.path:
        sys.path.insert(0, str(extra))

from mt_harness import Harness, BROKER_PHONE, _REAL_TIME  # noqa: E402,F401
import db  # noqa: E402

VN = ZoneInfo("Asia/Ho_Chi_Minh")
STATIC = ROOT / "webapp" / "static"
BROKER = 7101
BROKER_NAME = "Trần Minh Khoa"
ZALO = "0905123456"
# V4: not an HTML entity (&#123;), not part of a word, not an href/url() fragment id (#can-1, url(#i-bed)).
HEX = re.compile(r"(?<![&\w])(?<!href=\")(?<!href=')(?<!url\()#[0-9a-fA-F]{3,8}\b")
# Band start hours: renter_schedule.py:17 HOURS + pages-schedule.js:5 BANDS (CB3, owner 01/11).
BAND_START = {"morning": 9, "afternoon": 13, "evening": 18}
BAND_HOURS = {"morning": (9, 10, 11), "afternoon": (13, 14, 15, 16), "evening": (18, 19)}
MIN_NOTICE = 4 * 3600          # renter_schedule.py:18 (CB3 popup 3, 01/11)
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source",
        "track", "wbr", "use", "path", "circle", "rect", "line", "polyline", "polygon"}


# ---------------------------------------------------------------- clock
def set_vn_clock(h, year, month, day, hour, minute=0):
    """Put the shared fake clock at a Vietnam wall-clock moment; returns epoch seconds."""
    target = dt.datetime(year, month, day, hour, minute, tzinfo=VN).timestamp()
    h.offset = target - _REAL_TIME()
    return target


def band_start_ts(day, band):
    return dt.datetime.combine(day, dt.time(BAND_START[band]), VN).timestamp()


def hour_ts(day, hour):
    return dt.datetime.combine(day, dt.time(hour), VN).timestamp()


def earliest_open_hour(day, band, now):
    """Q13 (owner 08/11): first hour of the band that is at least MIN_NOTICE away, or None."""
    for hour in BAND_HOURS[band]:
        if hour_ts(day, hour) >= now + MIN_NOTICE:
            return hour
    return None


# ---------------------------------------------------------------- data
def setup_broker(h, phone=True, zalo=True):
    h.broker(BROKER)
    db.update_broker(BROKER, display_name=BROKER_NAME, zalo=ZALO if zalo else "")
    if not phone:
        db.update_broker(BROKER, phone="")


def listing(name, price=12_500_000.0, status="submitted", photos=3, **over):
    parsed = {"district": "Sơn Trà", "building_name": name, "bedrooms": 2.0, "bathrooms": 2.0,
              "area_m2": 70.0, "price_vnd": price, "property_type": "apartment",
              "floor_number": 9, "furnishing": "full", "amenities": ["Hồ bơi", "Thang máy"],
              "description": "Căn hộ sáng, gần biển."}
    parsed.update(over)
    lid = db.create_listing(BROKER, status=status, raw_text=name, parsed=parsed, missing_fields=[])
    if photos:
        db.update_listing(lid, photo_urls=[f"/media/{lid}-{i}.jpg" for i in range(photos)])
    return lid


def share_page(ids, lang="vi"):
    return db.create_share_page(BROKER, ids, lang=lang)


# ---------------------------------------------------------------- http
class Web:
    """One real server per test; requests go through webapp/server.py routes."""

    def __enter__(self):
        import server
        self.srv = server.Server(("127.0.0.1", 0), server.Handler)
        self.thread = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.srv.shutdown()
        self.srv.server_close()
        self.thread.join(timeout=5)

    def call(self, method, path, body=None):
        import share
        share._rate_hits.clear()
        conn = http.client.HTTPConnection("127.0.0.1", self.srv.server_address[1], timeout=15)
        try:
            data = None if body is None else json.dumps(body).encode()
            conn.request(method, path, body=data, headers={"Content-Type": "application/json"})
            resp = conn.getresponse()
            raw = resp.read().decode("utf-8", "replace")
        finally:
            conn.close()
        try:
            return resp.status, json.loads(raw)
        except ValueError:
            return resp.status, raw

    def page(self, token, lang=None):
        return self.call("GET", f"/s/{token}" + (f"?lang={lang}" if lang else ""))


# ---------------------------------------------------------------- DOM
class Node:
    def __init__(self, tag, attrs, parent=None):
        self.tag, self.attrs, self.parent, self.children, self.texts = tag, dict(attrs), parent, [], []

    def walk(self):
        yield self
        for c in self.children:
            yield from c.walk()

    def find_all(self, pred):
        return [n for n in self.walk() if n is not self and pred(n)]

    def find(self, pred):
        found = self.find_all(pred)
        return found[0] if found else None

    def text(self):
        parts = []
        for n in self.walk():
            if n.tag in ("script", "style"):
                continue
            parts.extend(n.texts)
        return re.sub(r"\s+", " ", " ".join(parts)).strip()

    def get(self, name, default=None):
        return self.attrs.get(name, default)


class _Builder(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root", {})
        self.cur = self.root

    def handle_starttag(self, tag, attrs):
        node = Node(tag, [(k, "" if v is None else v) for k, v in attrs], self.cur)
        self.cur.children.append(node)
        if tag not in VOID:
            self.cur = node

    def handle_startendtag(self, tag, attrs):
        self.cur.children.append(Node(tag, [(k, "" if v is None else v) for k, v in attrs], self.cur))

    def handle_endtag(self, tag):
        n = self.cur
        while n is not self.root and n.tag != tag:
            n = n.parent
        if n is not self.root:
            self.cur = n.parent

    def handle_data(self, data):
        self.cur.texts.append(data)


def dom(html):
    b = _Builder()
    b.feed(html)
    return b.root


def by_attr(name, value=None):
    return lambda n: name in n.attrs and (value is None or n.attrs[name] == value)


def view(root, vid):
    node = root.find(by_attr("id", vid))
    assert node is not None, f"view {vid} missing"
    return node


def actionable(node):
    return [n for n in node.walk() if n is not node and n.tag in ("a", "button")]


def digits(text):
    return re.sub(r"\D", "", text or "")


def linked_css(root):
    """Text of every same-origin stylesheet the page links, read from disk (served by /static/)."""
    out = {}
    for n in root.find_all(lambda n: n.tag == "link" and "stylesheet" in n.get("rel", "")):
        href = n.get("href", "").split("?")[0]
        assert href.startswith("/static/"), f"stylesheet not same-origin: {href}"
        path = STATIC / href[len("/static/"):]
        assert path.is_file(), f"linked stylesheet missing on disk: {href}"
        out[href] = path.read_text(encoding="utf-8")
    return out
