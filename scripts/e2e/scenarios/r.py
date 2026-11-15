"""R family (public /s/ page for renters): one real check body per code.

Every R code builds its own state, acts through the real local HTTP server
(bot / web / public page) and asserts the values the spec in
docs/e2e-checks/R_V.md names.  Shared helpers below only BUILD state and CALL
routes; every assertion lives inside the code's own function.

Findings are collected, not raised one by one:
  hard()    spec [CỨNG]   -> run ends CHƯA ĐẠT
  missing() product gap   -> run ends CHƯA ĐẠT, message starts "THIẾU SẢN PHẨM:"
  soft()    spec [MỀM]    -> run ends "CẦN XEM" (never a silent ĐẠT)
  qs()      spec [QS]     -> observation written to the record, never red/green
Not checked here (needs Chromium, not driven in this offline runner): layout
at 390 px, naturalWidth, DOM focus/disabled state after a form error, the click
count of the comparison button.  Those are listed in each docstring.
"""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..", "..")))
import html as _html
import json
import os
import random
import re
import sqlite3
import time
import uuid
from scripts.e2e import rid_data
from datetime import datetime, timedelta, timezone
from io import BytesIO
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import db
from scripts.e2e.scenario_support import call, counters, result, run_server, stop_server

VN = timezone(timedelta(hours=7))
PHONE_MG = "0933000111"
ZALO_MG = "0933000222"
OWNER_PHONE = "0907654321"
PHONE_KHACH = "0911222333"
TABLES = ("tg_listings", "viewings", "share_pages", "share_bookings", "listing_reports",
          "clients", "deals", "deal_audit", "outbox_notifications", "reminder_log",
          "pilot_fee_waivers")
KEYS = {"tg_listings": "id", "viewings": "id", "share_pages": "token", "share_bookings": "id",
        "listing_reports": "id", "clients": "id", "deals": "id", "deal_audit": "id",
        "outbox_notifications": "id", "reminder_log": None, "pilot_fee_waivers": "deal_id"}


def epoch_vn(y, m, d, h=0, mi=0):
    """Independent of the product: Vietnam wall clock -> epoch."""
    return datetime(y, m, d, h, mi, tzinfo=VN).timestamp()


def visible(raw):
    raw = re.sub(r"<(script|style)\b.*?</\1>", "", raw, flags=re.S | re.I)
    raw = re.sub(r"<[^>]+>", " ", raw)
    return re.sub(r"\s+", " ", _html.unescape(raw)).strip()


def hget(headers, name):
    for k, v in (headers or {}).items():
        if k.lower() == name.lower():
            return v
    return None


def squeeze(raw):
    return re.sub(r"[\s.\-]", "", raw or "")


def items_of(body, *keys):
    if isinstance(body, list):
        return body
    if isinstance(body, dict):
        for k in keys:
            if isinstance(body.get(k), list):
                return body[k]
    return []


class Checks:
    def __init__(self):
        self.fails, self.softs, self.obs = [], [], []

    def hard(self, ok, msg):
        if not ok:
            self.fails.append(msg)

    def missing(self, ok, msg):
        if not ok:
            self.fails.append("THIẾU SẢN PHẨM: " + msg)

    def soft(self, ok, msg):
        if not ok:
            self.softs.append(msg)

    def qs(self, label, value):
        self.obs.append(f"{label}={value!r}")

    def finish(self, code, steps, sim, start):
        if self.fails:
            ordered = sorted(self.fails, key=lambda m: not m.startswith("THIẾU SẢN PHẨM:"))
            raise AssertionError(f"{code}: " + " || ".join(ordered))
        out = result(code, steps, sim, start)
        out["observations"] = self.obs
        if self.softs:
            out["status"] = "CẦN XEM"
            out["soft"] = self.softs
        return out


def _jpeg_flat(seed):
    from PIL import Image
    rnd = random.Random(seed)
    img = Image.new("RGB", (1080, 1440), (rnd.randrange(256), rnd.randrange(256), rnd.randrange(256)))
    buf = BytesIO()
    img.save(buf, format="JPEG", quality=85)
    return buf.getvalue()


def _jpeg_big(seed, lo=160_000, hi=250_000):
    """Real-looking 1080x1440 JPEG whose size lands in [lo, hi] bytes."""
    from PIL import Image
    rnd = random.Random(seed)
    last = b""
    for scale in (8, 6, 5, 4, 3, 2):
        w, h = 1080 // scale, 1440 // scale
        img = Image.frombytes("RGB", (w, h), rnd.randbytes(w * h * 3)).resize((1080, 1440))
        for q in (92, 85, 75, 65, 55, 45, 35, 25):
            buf = BytesIO()
            img.save(buf, format="JPEG", quality=q)
            last = buf.getvalue()
            if lo <= len(last) <= hi:
                return last
    return last


class Env:
    """Real local server + helpers that only build state and call routes."""

    def __init__(self, sim):
        self.sim, self.uid = sim, sim.seed["broker_id"]
        self._ip = 40

    def __enter__(self):
        import sys
        from core import config
        self.srv, self.thread, self.base = run_server()
        # webapp/server.py does `import share` (top-level name), so the live module is sys.modules["share"]
        ws = sys.modules.get("share") or __import__("webapp.share", fromlist=["x"])
        self.config, self.ws = config, ws
        self._old_url = config.WEBAPP_URL
        config.WEBAPP_URL = "https://e2e.local"
        os.environ["WEBAPP_URL"] = self.base
        ws._rate_hits.clear()
        db.set_broker_phone(self.uid, PHONE_MG)
        db.update_broker(self.uid, zalo=ZALO_MG, display_name="SIM-MG-A")
        return self

    def __exit__(self, *exc):
        stop_server(self.srv, self.thread)
        self.config.WEBAPP_URL = self._old_url
        self.ws._rate_hits.clear()

    # ----- calls
    def ip(self):
        self._ip += 1
        return f"203.0.113.{self._ip}"

    def api(self, method, path, body=None, uid=None, key="new"):
        from scripts.e2e.api_client import signed_init_data
        uid = uid or self.uid
        headers = {"Content-Type": "application/json",
                   "X-Telegram-Init-Data": signed_init_data(uid, "123456:SIMULATION-ONLY", time.time())}
        if key == "new":
            headers["Idempotency-Key"] = "e2e-" + uuid.uuid4().hex
        elif key:
            headers["Idempotency-Key"] = key
        data = None if body is None else json.dumps(body).encode()
        try:
            with urlopen(Request(self.base + path, data=data, method=method, headers=headers), timeout=8) as r:
                status, hdr, raw = r.status, dict(r.headers), r.read().decode()
        except HTTPError as exc:
            status, hdr, raw = exc.code, dict(exc.headers), exc.read().decode()
        try:
            return status, hdr, json.loads(raw)
        except ValueError:
            return status, hdr, raw

    def pub(self, method, path, body=None, ip=None):
        from scripts.e2e.scenario_support import pub
        return pub(self.base, method, path, body, ip=ip or self.ip())

    def pubj(self, path, body, ip=None):
        status, hdr, raw = self.pub("POST", path, body, ip)
        try:
            return status, json.loads(raw)
        except ValueError:
            return status, raw

    def getbin(self, path):
        try:
            with urlopen(Request(self.base + path), timeout=8) as r:
                return r.status, dict(r.headers), r.read()
        except HTTPError as exc:
            return exc.code, dict(exc.headers), b""

    # ----- state building
    def broker(self, uid, tier="pro", pronoun="anh"):
        db.get_or_create_broker(uid, f"sim-{uid}", f"Sim {uid}")
        db.update_broker(uid, tier=tier, pronoun=pronoun)
        db.set_broker_phone(uid, "0900000%03d" % (uid % 1000))
        return uid

    def listing(self, name, price=12_000_000, beds=2, area=60, status="submitted", photos=4,
                uid=None, big=False, **extra):
        from geo import locations
        from media import photos as photo_store
        uid = uid or self.uid
        parsed = {"district": locations.OLD_DISTRICTS[0], "bedrooms": float(beds), "price_vnd": price,
                  "building_name": name, "area_m2": float(area), "furnishing": "full",
                  "primary_phone": OWNER_PHONE, "street": "Duong SIM-PHO", "alley_info": "hem SIM-HEM"}
        parsed.update(extra)
        lid = db.create_listing(uid, status=status, photo_file_ids=[f"sim-{name}-{i}" for i in range(photos)],
                                raw_text=rid_data.text(sum(map(ord, name)) % 300), parsed=parsed, missing_fields=[])
        for i in range(photos):
            # Ảnh thật RID (khoá cố định, mỗi ảnh một dhash khác nhau). big=True (chỉ R10, đo trọng lượng trang) giữ ảnh
            # nhiễu 160-250 KB vì kho ảnh nén lại ảnh RID xuống 20-65 KB, không đủ ngưỡng >=150 KB của phép đo.
            data = _jpeg_big(f"{name}-{i}") if big else rid_data.photo(f"{name}-{i}")
            stored = photo_store.store_photo_bytes(data, "image/jpeg")
            db.add_photo_url(lid, stored[0])
        return lid

    def client(self, name, status="new", uid=None, **req):
        return db.create_client(uid or self.uid, name=name, status=status, requirements_raw="Synthetic",
                                requirements=req)

    def share(self, lids, title="", client_id=None, lang="vi", uid=None):
        status, _, body = self.api("POST", "/api/share", {"listing_ids": lids, "title": title,
                                                          "client_id": client_id, "lang": lang}, uid=uid)
        if (status != 200 and status != 201) or not isinstance(body, dict) or not body.get("token"):
            raise AssertionError(f"dựng /api/share lỗi: {status} {body}")
        return body["token"]

    # ----- reading
    def rows(self, sql, args=()):
        with sqlite3.connect(self.sim.db_path) as conn:
            conn.row_factory = sqlite3.Row
            return [dict(r) for r in conn.execute(sql, args).fetchall()]

    def snap(self):
        out = {}
        for t in TABLES:
            try:
                out[t] = self.rows(f"SELECT * FROM {t}")
            except sqlite3.Error:
                out[t] = []
        return out

    @staticmethod
    def added(before, after, table):
        key = KEYS[table]
        if key is None:
            old = {json.dumps(r, sort_keys=True) for r in before[table]}
            return [r for r in after[table] if json.dumps(r, sort_keys=True) not in old]
        old = {r[key] for r in before[table]}
        return [r for r in after[table] if r[key] not in old]

    def drain(self):
        """Run the real outbox push; return (pending rows before, new bot messages)."""
        from broker_clients import feat_match
        pend = self.rows("SELECT ntype FROM outbox_notifications WHERE sent_at IS NULL")
        start = len(self.sim.bot.outbox)
        call(feat_match.process_outbox_notifications(self.sim.bot.ctx(self.uid), _release_expired=False))
        return pend, self.sim.bot.outbox[start:]

    def view_count(self, token):
        return self.rows("SELECT view_count FROM share_pages WHERE token=?", (token,))[0]["view_count"]

    @staticmethod
    def buttons(msg):
        return [[b.text for b in row] for row in getattr(msg.get("markup"), "inline_keyboard", None) or []]


def _book(e, token, lid, name, phone=PHONE_KHACH, date="", note="", ip=None):
    return e.pubj(f"/s/{token}/book", {"listing_id": lid, "name": name, "phone": phone,
                                       "preferred_date": date, "note": note}, ip)


def _gallery_imgs(raw):
    m = re.search(r'<div class="gal">(.*?)</div>', raw, flags=re.S)
    return re.findall(r"<img\b[^>]*>", m.group(1)) if m else []


def _src(img):
    m = re.search(r'src="([^"]+)"', img)
    return m.group(1) if m else ""


def _external_hosts(raw, base):
    hosts = set()
    for pair in re.findall(r'(?:src|href|action)="(https?://[^"]+)"|url\((https?://[^)]+)\)', raw):
        for u in pair:
            if u and "w3.org" not in u and not u.startswith(base):
                hosts.add(u)
    return sorted(hosts)


# ============================================================================ R1
def R1(sim):
    """Renter opens a one-listing link: content, contact, privacy, counters, gallery.
    Chưa kiểm (cần Chromium): bố cục 390 px, naturalWidth, thời gian load, nút Đặt lịch ở khung đầu."""
    start = counters(sim)
    c = Checks()
    with Env(sim) as e:
        l1 = e.listing("SIM-TOA-A", 12_000_000, beds=2, area=60, photos=4)
        token = e.share([l1])
        c.hard(e.view_count(token) == 0, "view_count ban đầu khác 0")
        status, hdr, raw = e.pub("GET", f"/s/{token}")
        c.hard(status == 200, f"GET /s/ mã {status}")
        c.hard((hget(hdr, "Content-Type") or "").startswith("text/html; charset=utf-8"),
               f"Content-Type={hget(hdr, 'Content-Type')}")
        c.hard('<html lang="vi"' in raw and 'id="v-can-1"' in raw and 'id="v-list"' not in raw,
               "thiếu html lang=vi / v-can-1 hoặc có v-list ở trang 1 căn")
        text = visible(raw)
        c.hard("SIM-TOA-A" in text, "thiếu tên toà SIM-TOA-A")
        c.hard(re.search(r'class="price"><span class="num">12</span><span class="u">triệu</span><span class="price__per">/ tháng', raw) is not None,
               "giá không hiện 12 triệu / tháng")
        loc = re.search(r'<div class="meta">(.*?)</div>', raw, flags=re.S)
        c.hard(loc is not None and "Đà Nẵng" in visible(loc.group(1)), "dòng khu vực (.meta dưới tiêu đề) không có Đà Nẵng")
        c.hard(re.search(r'<span class="spec__v">2</span><span class="spec__l">Phòng ngủ</span>', raw) is not None,
               "ô thông số Phòng ngủ không bằng 2")
        for phrase in ("Đặt lịch xem", "Gửi yêu cầu →", "Báo tin sai", "Còn trống"):
            c.hard(phrase in text, f"thiếu '{phrase}'")
        c.hard(f'href="tel:{PHONE_MG}"' in raw and "Gọi ngay" in text, "thiếu nút Gọi ngay tel:")
        c.hard(f"https://zalo.me/{ZALO_MG}" in raw and "Zalo" in text, "thiếu nút Zalo")
        c.hard("SIM-PHO" not in raw and "SIM-HEM" not in raw, "lộ tên đường / hẻm")
        c.hard(OWNER_PHONE not in squeeze(raw), "lộ số điện thoại chủ nhà")
        leak = re.search(r".{20}[0-9a-f]{32}.{10}", re.sub(r"/media/[0-9a-f]{32}\.\w+", "/media/X", raw))
        c.hard(leak is None and "sb:" not in raw, f"lộ id nội bộ (hex32 / sb:): {leak and leak.group(0)}")
        imgs = _gallery_imgs(raw)
        c.hard(len(imgs) == 4, f"gallery có {len(imgs)} ảnh, cần 4")
        c.hard(all(_src(i).startswith("/media/") for i in imgs), "ảnh gallery không phải /media/")
        c.hard(re.search(r'<span class="cnt hero__count">1/4</span>', raw) is not None, "bộ đếm ảnh không đọc 1/4")
        if imgs:
            st, h2, body = e.getbin(_src(imgs[0]))
            c.hard(st == 200 and (hget(h2, "Content-Type") or "").startswith("image/") and len(body) > 0,
                   f"ảnh đầu không tải được ({st})")
        ext = [u for u in _external_hosts(raw, e.base) if not u.startswith("https://zalo.me/")]
        c.hard(ext == [], f"có tài nguyên ngoài host: {ext}")
        # RENTERUI1: @font-face nằm trong stylesheet liên kết (tokens.css/renter.css), không còn inline.
        css_text = ""
        for href in re.findall(r'<link rel="stylesheet" href="(/static/[^"]+\.css)"', raw):
            st_c, _, css_body = e.getbin(href)
            c.hard(st_c == 200, f"stylesheet {href} không tải được ({st_c})")
            css_text += css_body.decode("utf-8", "replace") if isinstance(css_body, bytes) else str(css_body)
        fonts = sorted(set(re.findall(r"url\((/static/v2/fonts/[^)]+\.woff2)\)", css_text)))
        c.hard(bool(fonts), "stylesheet liên kết không khai báo phông tự lưu")
        bad = [f for f in fonts if e.getbin(f)[0] != 200]
        c.hard(not bad, f"phông không tải được: {bad}")
        c.hard(e.view_count(token) == 1, f"view_count sau 1 lần GET = {e.view_count(token)}")
        e.pub("GET", f"/s/{token}")
        c.hard(e.view_count(token) == 2, f"view_count sau 2 lần GET = {e.view_count(token)}")
        _, _, body = e.api("GET", "/api/shares")
        row = next((i for i in items_of(body, "shares", "items") if i.get("token") == token), None)
        c.hard(row is not None and row.get("view_count") == 2 and row.get("booking_count") == 0,
               f"GET /api/shares hàng token = {row and {k: row.get(k) for k in ('view_count', 'booking_count')}}")
    return c.finish("R1", ["HTML trang 1 căn", "liên hệ", "riêng tư", "gallery", "bộ đếm"], sim, start)


# ============================================================================ R2
def R2(sim):
    """Three-listing link and the comparison page; R2b: three look-alike listings.
    Chưa kiểm (Chromium): chạm bấm .cmpbtn, khung đầu 844 px, 0 yêu cầu mạng sau khi bấm."""
    start = counters(sim)
    c = Checks()
    with Env(sim) as e:
        a = e.listing("SIM-TOA-A", 12_000_000, beds=2, area=60)
        b = e.listing("SIM-TOA-B", 9_000_000, beds=1, area=40)
        d = e.listing("SIM-TOA-C", 15_000_000, beds=3, area=90)
        token = e.share([a, b, d], title="")
        s1, _, raw = e.pub("GET", f"/s/{token}")
        c.hard(s1 == 200, f"R2a GET mã {s1}")
        for vid in ("v-list", "v-can-1", "v-can-2", "v-can-3", "v-so-sanh"):
            c.hard(f'id="{vid}"' in raw, f"thiếu id={vid}")
        for vid in ("v-can-1", "v-can-2", "v-can-3", "v-so-sanh"):
            c.hard(re.search(rf'id="{vid}" hidden', raw) is not None, f"{vid} không hidden")
        cards = re.findall(r'<a class="lrow".*?</a>', raw, flags=re.S)
        c.hard(len(cards) == 3, f"số dòng a.lrow = {len(cards)}")
        titles = [re.search(r'<span class="lrow__l1">(.*?)</span>', x).group(1) for x in cards if "lrow__l1" in x]
        c.hard(titles == ["SIM-TOA-A", "SIM-TOA-B", "SIM-TOA-C"], f"tiêu đề 3 thẻ = {titles}")
        prices = [re.search(r'data-price>(\d+) triệu<', x) for x in cards]
        c.hard([p.group(1) if p else None for p in prices] == ["12", "9", "15"], "giá 3 thẻ không là 12, 9, 15 triệu / tháng")
        c.hard(all('<img src="/media/' in x for x in cards), "có dòng không có ảnh /media/")
        c.hard("<h1>3 căn chọn riêng cho bạn</h1>" in raw and "Chạm một căn để xem chi tiết" in raw, "thiếu tiêu đề trang danh sách")
        head = re.search(r"<thead>(.*?)</thead>", raw, flags=re.S)
        ths = [re.sub(r"<[^>]+>", "", t).strip() for t in re.findall(r"<th><a [^>]*>(.*?)</a>", head.group(1))] if head else []
        c.hard(ths == ["SIM-TOA-A", "SIM-TOA-B", "SIM-TOA-C"], f"cột so sánh = {ths}")

        def row_cells(label):
            m = re.search(rf"<tr><th>{label}</th>(.*?)</tr>", raw, flags=re.S)
            return re.findall(r"<td[^>]*>(.*?)</td>", m.group(1)) if m else None
        c.hard(row_cells("Giá thuê") == ["12 triệu", "9 triệu", "15 triệu"], f"hàng Giá thuê = {row_cells('Giá thuê')}")
        c.hard(row_cells("Phòng ngủ") == ["2", "1", "3"], f"hàng Phòng ngủ = {row_cells('Phòng ngủ')}")
        e.pub("GET", f"/s/{token}")
        c.hard(e.view_count(token) == 2, f"view_count = {e.view_count(token)} sau 2 GET")
        # floor_number is the schema key; plain "floor" was a key no product code writes, refused since BF2 (2/11).
        twins = [e.listing("SIM-TOA-D", 12_000_000, beds=2, area=60, floor_number=fl) for fl in (3, 7, 12)]
        t2 = e.share(twins, title="")
        s2, _, raw2 = e.pub("GET", f"/s/{t2}")
        cards2 = re.findall(r'<a class="lrow".*?</a>', raw2, flags=re.S)
        c.hard(s2 == 200 and len(cards2) == 3, f"R2b trang 3 căn trùng: {s2}, {len(cards2)} thẻ")
        norm = [re.sub(r"Căn \d+( · \d+ ảnh)?", "", visible(x)).strip() for x in cards2]
        c.qs("R2b thẻ đã chuẩn hoá", norm)
        c.soft(len(set(norm)) == 3, f"R2b: 3 thẻ căn trùng giống hệt chữ, chỉ khác ảnh ({len(set(norm))} chuỗi khác nhau) - lỗi hiện tại, cần người gác")
    c.hard(len(set(norm)) == 3,
           f"R2b: mỗi thẻ căn trùng phải có dòng phân biệt tầng/hướng/nội thất/mã; chỉ có {len(set(norm))} chuỗi khác nhau")
    return c.finish("R2", ["thẻ danh sách", "bảng so sánh", "căn trùng"], sim, start)


# ============================================================================ R3
def R3(sim):
    """Renter books a viewing via /s/; broker receives the card and confirms in bot and in app.
    Chưa kiểm (Chromium): #msg-1 sau khi gửi và nút bị khoá (chỉ kiểm câu chữ có trong trang)."""
    start = counters(sim)
    c = Checks()
    uid = sim.seed["broker_id"]
    with Env(sim) as e:
        l1 = e.listing("SIM-TOA-A", 12_000_000)
        t_bot, t_app = e.share([l1]), e.share([l1])
        _, _, page = e.pub("GET", f"/s/{t_bot}")
        c.hard("Đã gửi yêu cầu" in visible(page) and "Chưa có lịch nào được giữ" in visible(page), "trang thiếu màn thành công 'Đã gửi yêu cầu' + câu chưa giữ lịch")
        e.pub("GET", f"/s/{t_bot}")
        before = e.snap()
        status, body = _book(e, t_bot, l1, "SIM-KHACH-R3", PHONE_KHACH, "2026-10-28", "chieu", e.ip())
        after = e.snap()
        c.hard(status == 200 and isinstance(body, dict) and body.get("ok") is True
               and str(body.get("booking_id", "")).startswith("sb:") and str(body.get("viewing_id", "")).startswith("vw:")
               and "duplicate" not in body, f"/book trả {status} {body}")
        sb, vw = e.added(before, after, "share_bookings"), e.added(before, after, "viewings")
        cl, ob = e.added(before, after, "clients"), e.added(before, after, "outbox_notifications")
        c.hard(len(sb) == 1 and sb[0]["token"] == t_bot and sb[0]["broker_id"] == uid and sb[0]["listing_id"] == l1
               and sb[0]["name"] == "SIM-KHACH-R3" and sb[0]["preferred_date"] == "2026-10-28"
               and sb[0]["note"] == "chieu" and sb[0]["status"] == "new", f"share_bookings +{len(sb)}: {sb}")
        want_ts = epoch_vn(2026, 10, 28, 10, 0)
        v = vw[0] if len(vw) == 1 else {}
        c.hard(len(vw) == 1 and v.get("broker_id") == uid and v.get("status") == "pending"
               and json.loads(v.get("listing_ids") or "[]") == [l1] and v.get("scheduled_at") == want_ts,
               f"viewings +{len(vw)}: status={v.get('status')} at={v.get('scheduled_at')} want={want_ts}")
        notes = (v.get("notes") or "").splitlines()
        c.hard(notes[:1] == ["Đặt từ trang chia sẻ"] and "chieu" in notes
               and any(n.startswith("Khách chưa chọn giờ") for n in notes) and "sb:" not in (v.get("notes") or ""),
               f"viewing.notes = {notes}")
        c.hard(len(cl) == 1 and cl[0]["name"] == "SIM-KHACH-R3" and cl[0]["broker_id"] == uid, f"clients +{len(cl)}")
        c.hard(len(ob) == 1 and ob[0]["ntype"] == "booking_created", f"outbox +{[o['ntype'] for o in ob]}")
        c.hard(after["tg_listings"] == before["tg_listings"] and after["deals"] == before["deals"], "tg_listings/deals bị đổi")
        pend, msgs = e.drain()
        mine = [m for m in msgs if m["chat_id"] == uid]
        c.hard(len(pend) == 1 and len(mine) == 1, f"pending={len(pend)} tin tới MG-A={len(mine)}")
        if mine:
            m = mine[0]
            lines = m["text"].rstrip("\n").split("\n")
            c.hard(m["parse_mode"] == "HTML", f"parse_mode={m['parse_mode']}")
            c.hard(len(lines) == 8 and lines[0] == "📅 <b>Khách vừa đặt lịch xem!</b>" and lines[1] == ""
                   and lines[2] == "👤 SIM-KHACH-R3" and lines[3] == f"📱 {PHONE_KHACH}"
                   and lines[4].startswith("🏠") and "SIM-TOA-A" in lines[4] and lines[5] == "📅 Muốn xem: Thứ 4, 28/10"
                   and lines[6] == "📌 Trạng thái tin: đang đăng" and lines[7] == "📝 Ghi chú: chieu",
                   f"nội dung tin môi giới: {lines}")
            btns = e.buttons(m)
            vid = v.get("id", "")
            data = [[b.callback_data for b in row] for row in m["markup"].inline_keyboard]
            c.hard(len(btns) == 2 and btns[0] == ["✅ Xác nhận", "🕙 Đổi giờ", "🚫 Từ chối"] and btns[1] == ["👀 Xem chi tiết"]
                   and data[0] == [f"vw:cf:{vid}", f"vw:rs:{vid}", f"vw:dc:{vid}"], f"nút tin: {btns} {data[0]}")
            c.hard(sum(len(r) for r in btns) <= 6, "tin có hơn 6 nút")
        _, _, lst = e.api("GET", "/api/viewings?scope=upcoming")
        pend_items = [x for x in items_of(lst, "viewings") if x["status"] == "pending"]
        c.hard(len(pend_items) == 1 and pend_items[0]["status_label"] == "Chờ xác nhận", f"app trước xác nhận: {pend_items}")
        sim.clock.advance(minutes=1)
        taps_before = len(sim.bot.taps)
        notif_idx = sim.bot.outbox.index(mine[0]) if mine else 0
        sim.bot.tap_label(uid, "✅ Xác nhận", start=notif_idx)
        c.hard(len(sim.bot.taps) - taps_before == 1, "xác nhận không đúng 1 chạm")
        txt = sim.bot.outbox[-1]["text"]
        c.hard(re.fullmatch(r"Đã xác nhận lịch xem ✓\n🕙 .+ 28/10 lúc 10:00", txt) is not None and "⚠️" not in txt,
               f"tin xác nhận bot: {txt!r}")
        row = e.rows("SELECT * FROM viewings WHERE id=?", (v.get("id"),))
        c.hard(len(row) == 1 and row[0]["status"] == "scheduled"
               and len(e.rows("SELECT id FROM viewings")) == len(before["viewings"]) + 1,
               "sau xác nhận bot: viewing không scheduled / thêm hàng")
        _, _, lst2 = e.api("GET", "/api/viewings?scope=upcoming")
        got = [x for x in items_of(lst2, "viewings") if x["id"] == v.get("id")]
        c.hard(len(got) == 1 and got[0]["status_label"] == "Đã hẹn" and got[0]["scheduled_at"] == want_ts,
               f"app sau xác nhận: {got}")
        cli = e.rows("SELECT last_contact_at FROM clients WHERE id=?", (cl[0]["id"],)) if cl else [{}]
        c.hard(cli[0].get("last_contact_at") is not None and cli[0]["last_contact_at"] > (cl[0].get("last_contact_at") or 0),
               f"last_contact_at không cập nhật sau xác nhận: {cli}")
        # ---- app path on its own token
        st2, body2 = _book(e, t_app, l1, "SIM-KHACH-R3A", PHONE_KHACH, "2026-10-28", "chieu", e.ip())
        c.hard(st2 == 200 and isinstance(body2, dict) and body2.get("ok") is True, f"R3-app /book {st2} {body2}")
        e.drain()
        _, _, lst3 = e.api("GET", "/api/viewings?scope=upcoming")
        pend2 = [x for x in items_of(lst3, "viewings") if x["status"] == "pending"]
        c.hard(len(pend2) == 1, f"app: số lịch pending = {len(pend2)}")
        if pend2:
            vid2 = pend2[0]["id"]
            key = "e2e-" + uuid.uuid4().hex
            s1, h1, j1 = e.api("POST", f"/api/viewing/{vid2}/confirm", {}, key=key)
            s2_, h2, j2 = e.api("POST", f"/api/viewing/{vid2}/confirm", {}, key=key)
            s3, h3, j3 = e.api("POST", f"/api/viewing/{vid2}/confirm", {}, key="new")
            j1 = j1 if isinstance(j1, dict) else {}
            j3 = j3 if isinstance(j3, dict) else {}
            c.hard(s1 == 200 and j1.get("status") == "scheduled" and j1.get("changed") is True and j1.get("id") == vid2,
                   f"confirm lần 1: {s1} {j1.get('status')} {j1.get('changed')}")
            c.hard(hget(h2, "Idempotent-Replay") == "true", "lần 2 cùng khoá không có Idempotent-Replay: true")
            c.hard(s3 == 200 and j3.get("changed") is False, f"lần 3 khoá mới: {s3} changed={j3.get('changed')}")
            c.hard(e.rows("SELECT status FROM viewings WHERE id=?", (vid2,))[0]["status"] == "scheduled", "DB app: không scheduled")
            c.hard(pend2[0]["scheduled_at"] == want_ts, "app và bot khác scheduled_at")
        sbk = e.api("GET", "/api/share-bookings")[2]
        items = items_of(sbk, "items")
        c.hard(len([i for i in items if i.get("name") == "SIM-KHACH-R3"]) == 1
               and all(i.get("preferred_date") == "2026-10-28" and i.get("listing_id") == l1 for i in items) and items,
               f"/api/share-bookings = {items}")
        mine_sh = next((s for s in items_of(e.api("GET", "/api/shares")[2], "shares", "items") if s.get("token") == t_bot), {})
        c.hard(mine_sh.get("booking_count") == 1 and mine_sh.get("view_count") == 2, f"/api/shares T3: {mine_sh}")
    return c.finish("R3", ["đặt lịch qua /s/", "tin môi giới", "xác nhận bot", "xác nhận app"], sim, start)


# ============================================================================ R4
def R4(sim):
    """Renter reports a wrong listing: row, one broker notice, de-duplication, validation, rate limit.
    Các ca (d)(e) dùng link riêng vì bộ đếm 3 lần tính cả lần bị từ chối (đặc tả không tính điều này)."""
    start = counters(sim)
    c = Checks()
    uid = sim.seed["broker_id"]
    with Env(sim) as e:
        l1, l2 = e.listing("SIM-TOA-A"), e.listing("SIM-TOA-B")
        t4, t4d, t4e = e.share([l1, l2]), e.share([l1, l2]), e.share([l1, l2])
        ip = e.ip()
        b0 = e.snap()
        s_a, j_a = e.pubj(f"/s/{t4}/report", {"listing_id": l1, "reason": "rented"}, ip)
        b1 = e.snap()
        c.hard(s_a == 200 and isinstance(j_a, dict) and j_a.get("ok") is True and isinstance(j_a.get("report_id"), int)
               and j_a["report_id"] >= 1, f"(a) {s_a} {j_a}")
        rep = e.added(b0, b1, "listing_reports")
        ob = e.added(b0, b1, "outbox_notifications")
        c.hard(len(rep) == 1 and rep[0]["token"] == t4 and rep[0]["listing_id"] == l1 and rep[0]["broker_id"] == uid
               and rep[0]["reason"] == "rented" and rep[0]["reviewed"] == 0, f"listing_reports +{rep}")
        pay = json.loads(ob[0]["payload"]) if len(ob) == 1 else {}
        c.hard(len(ob) == 1 and ob[0]["ntype"] == "listing_report" and pay.get("broker_id") == uid and pay.get("listing_id") == l1,
               f"outbox +{[o['ntype'] for o in ob]}")
        c.hard(b1["tg_listings"] == b0["tg_listings"] and b1["deals"] == b0["deals"] and b1["viewings"] == b0["viewings"],
               "báo công khai đã đổi tin/deal/lịch")
        _, msgs = e.drain()
        mine = [m for m in msgs if m["chat_id"] == uid]
        c.hard(len(mine) == 1, f"MG-A nhận {len(mine)} tin báo sai")
        if mine:
            lines = mine[0]["text"].rstrip("\n").split("\n")
            c.hard(mine[0]["parse_mode"] == "HTML" and len(lines) == 4 and lines[0] == "⚠️ <b>Khách báo cáo tin</b>"
                   and lines[1] == "" and lines[2].startswith("🏠") and "SIM-TOA-A" in lines[2]
                   and lines[3] == "Lý do: <b>Đã cho thuê rồi</b>", f"nội dung tin báo sai: {lines}")
            labels = {re.sub(r"^[^\wÀ-ỹ]+", "", b) for r in e.buttons(mine[0]) for b in r}
            c.missing({"Mở căn", "Vẫn còn", "Đã cho thuê"} <= labels,
                      f"tin báo sai phải có ba nút 'Mở căn', 'Vẫn còn', 'Đã cho thuê'; nút thật: {sorted(labels)}")
        b2 = e.snap()
        s_c, _ = e.pubj(f"/s/{t4}/report", {"listing_id": l1, "reason": "price_wrong"}, ip)
        b3 = e.snap()
        n_l1 = len([r for r in b3["listing_reports"] if r["listing_id"] == l1])
        c.hard(s_c == 200 and n_l1 == 2, f"(c) {s_c}, hàng L1={n_l1}")
        c.hard(len(e.added(b2, b3, "outbox_notifications")) == 0, "(c) báo lặp cùng căn cùng ngày vẫn thêm outbox")
        _, m_c = e.drain()
        c.hard(not [m for m in m_c if m["chat_id"] == uid], "(c) MG-A nhận thêm tin lặp")
        b4 = e.snap()
        s_d, j_d = e.pubj(f"/s/{t4d}/report", {"listing_id": l1, "reason": "khong_co"}, e.ip())
        foreign = e.listing("SIM-TOA-X")
        s_e, j_e = e.pubj(f"/s/{t4e}/report", {"listing_id": foreign, "reason": "rented"}, e.ip())
        b5 = e.snap()
        c.hard(s_d == 400 and j_d.get("error") == "invalid_reason" and j_d.get("error_vi") == "Lý do không hợp lệ.", f"(d) {s_d} {j_d}")
        c.hard(s_e == 400 and j_e.get("error") == "invalid_listing" and j_e.get("error_vi") == "Tin không hợp lệ.", f"(e) {s_e} {j_e}")
        c.hard(b5["listing_reports"] == b4["listing_reports"], "(d)(e) đã thêm hàng listing_reports")
        b6 = e.snap()
        s_f, _ = e.pubj(f"/s/{t4}/report", {"listing_id": l2, "reason": "rented"}, ip)
        b7 = e.snap()
        c.hard(s_f == 200 and len([r for r in e.added(b6, b7, "listing_reports") if r["listing_id"] == l2]) == 1
               and len(e.added(b6, b7, "outbox_notifications")) == 1,
               f"(f) {s_f}, outbox +{len(e.added(b6, b7, 'outbox_notifications'))}")
        s_4, j_4 = e.pubj(f"/s/{t4}/report", {"listing_id": l1, "reason": "rented"}, ip)
        c.hard(s_4 == 429 and isinstance(j_4, dict) and j_4.get("error") == "rate_limited", f"báo lần 4 cùng IP: {s_4}")
        s_bk, _ = _book(e, t4, l1, "SIM-KHACH-R4", PHONE_KHACH, "", "", ip)
        c.hard(s_bk == 200, f"/book ngay sau 3 báo cáo mã {s_bk} (bộ đếm book phải tách)")
        c.qs("GET /api/admin/reports bởi MG-A (không phải admin)", e.api("GET", "/api/admin/reports")[0])
    return c.finish("R4", ["báo tin sai", "tin môi giới", "chống lặp", "kiểm đầu vào", "giới hạn"], sim, start)


# ============================================================================ R5
def R5(sim):
    """Cancelled link (410) and expired link (404) leak nothing; counters and POSTs stay inert.
    Hết hạn dựng bằng cách đẩy đồng hồ giả +31 ngày (không sửa DB)."""
    start = counters(sim)
    c = Checks()
    with Env(sim) as e:
        l1 = e.listing("SIM-TOA-A", 12_000_000)
        t_huy, t_het = e.share([l1]), e.share([l1])
        st, _, body = e.api("POST", f"/api/share/{t_huy}/cancel", {})
        c.hard(st == 200 and isinstance(body, dict) and body.get("cancelled") is True, f"huỷ link: {st} {body}")
        sim.clock.advance(days=31)
        t_ok = e.share([l1])
        s_ok, _, ok_raw = e.pub("GET", f"/s/{t_ok}")
        c.hard(s_ok == 200 and "SIM-TOA-A" in ok_raw and f"tel:{PHONE_MG}" in ok_raw, f"đối chứng T_ok: {s_ok}")
        vc_before = {t: e.view_count(t) for t in (t_huy, t_het, t_ok)}
        dead = {}
        s, _, raw = e.pub("GET", f"/s/{t_huy}")
        dead["huy"] = raw
        c.hard(s == 410, f"T_huy mã {s}, cần 410")
        c.hard("Liên kết không còn hiệu lực" in visible(raw) and "Hãy liên hệ môi giới để nhận link mới." in visible(raw), "T_huy thiếu câu 410")
        s, _, raw = e.pub("GET", f"/s/{t_het}")
        dead["het"] = raw
        # Q12 (webapp/share.py render_share_page): huỷ và quá 30 ngày cùng một màn, cùng 410.
        c.hard(s == 410, f"T_het mã {s}, cần 410 (cùng màn với link huỷ)")
        c.hard("Liên kết không còn hiệu lực" in visible(raw) and "Hãy liên hệ môi giới để nhận link mới." in visible(raw), "T_het thiếu câu 410")
        s, _, raw = e.pub("GET", "/s/" + uuid.uuid4().hex[:12])
        dead["none"] = raw
        c.hard(s == 404 and "Không tìm thấy trang này" in visible(raw), f"link không tồn tại: {s}")
        for name, raw in dead.items():
            flat = squeeze(raw)
            for needle, label in ((PHONE_MG, "SĐT môi giới"), (ZALO_MG, "Zalo"), ("tel:", "tel:"), ("zalo.me", "zalo.me"),
                                  ("SIM-MG-A", "tên môi giới"), ("SIM-TOA-A", "tên toà"), ("12 triệu", "giá"),
                                  ("/media/", "ảnh"), (l1, "id căn"), ("<img", "thẻ img")):
                present = (needle in flat) if (needle == PHONE_MG or needle == ZALO_MG) else (needle in raw)
                c.hard(not present, f"trang chết '{name}' lộ {label}")
            c.hard('id="bar"' not in raw, f"trang chết '{name}' có nav#bar")
        c.hard(e.view_count(t_huy) == vc_before[t_huy] and e.view_count(t_het) == vc_before[t_het], "view_count của link chết tăng khi GET")
        e.pub("GET", f"/s/{t_ok}")
        c.hard(e.view_count(t_ok) == vc_before[t_ok] + 1, "T_ok không tăng đúng 1 mỗi GET")
        snap0 = e.snap()
        for tok in (t_huy, t_het):
            s1, j1 = _book(e, tok, l1, "SIM-KHACH-R5", PHONE_KHACH, "2026-11-30", "x", e.ip())
            s2, j2 = e.pubj(f"/s/{tok}/report", {"listing_id": l1, "reason": "rented"}, e.ip())
            c.hard(s1 == 404 and j1.get("error") == "invalid_token" and j1.get("error_vi") == "Trang này đã hết hạn.", f"/book link chết: {s1} {j1}")
            c.hard(s2 == 404 and j2.get("error") == "invalid_token" and j2.get("error_vi") == "Trang này đã hết hạn.", f"/report link chết: {s2} {j2}")
        snap1 = e.snap()
        for t in ("share_bookings", "viewings", "clients", "listing_reports", "outbox_notifications"):
            c.hard(snap1[t] == snap0[t], f"POST vào link chết đã thêm hàng {t}")
        by = {s.get("token"): s for s in items_of(e.api("GET", "/api/shares")[2], "shares", "items")}
        c.hard(by.get(t_huy, {}).get("cancelled") is True and by.get(t_huy, {}).get("expired") is True, f"T_huy cờ: {by.get(t_huy)}")
        c.hard(by.get(t_het, {}).get("cancelled") is False and by.get(t_het, {}).get("expired") is True, f"T_het cờ: {by.get(t_het)}")
        c.hard(by.get(t_ok, {}).get("cancelled") is False and by.get(t_ok, {}).get("expired") is False, f"T_ok cờ: {by.get(t_ok)}")
        c.qs("liên hệ trên link chết", "không có; quyết định chưa có, giữ phép kiểm cấm lộ")
    return c.finish("R5", ["link huỷ 410", "link hết hạn 404", "không lộ", "POST bị từ chối"], sim, start)


# ============================================================================ R6
def R6(sim):
    """A listing rented through a real deal disappears from public links and refuses bookings."""
    start = counters(sim)
    c = Checks()
    with Env(sim) as e:
        l1, l2, l3 = e.listing("SIM-TOA-A"), e.listing("SIM-TOA-B"), e.listing("SIM-TOA-C")
        t6a, t6b = e.share([l1]), e.share([l1, l2, l3])
        cid = e.client("SIM-KHACH-R6", "negotiating")
        st, _, deal = e.api("POST", "/api/deals", {"client_id": cid, "listing_id": l1, "commission_amount": 15_000_000})
        deal = deal if isinstance(deal, dict) else {}
        c.hard(st == 201 and deal.get("listing_rented") is True, f"ghi deal: {st} {deal}")
        c.hard(db.get_listing(l1)["status"] == "rented", "căn L1 chưa sang rented sau deal")
        s_a, _, raw_a = e.pub("GET", f"/s/{t6a}")
        va = visible(raw_a)
        # Khanh 09/11: trang căn ĐÃ THUÊ vẫn hiện số + Zalo môi giới kèm câu mời giới thiệu căn khác ("hiện đủ số" 08/11),
        # nhưng không còn khối đặt lịch (không form đặt).
        c.hard(s_a == 200 and 'class="detail"' not in raw_a and "SIM-TOA-A" in va, f"T6a căn đã thuê phải trả 200 và nêu căn A, thực tế {s_a}")
        c.hard(f'href="tel:{PHONE_MG}"' in raw_a and f"https://zalo.me/{ZALO_MG}" in raw_a,
               "T6a (căn đã thuê) phải vẫn hiện số điện thoại + Zalo môi giới")
        c.hard("Môi giới có thể giới thiệu căn khác" in va and "đã cho thuê" in va.lower(), "T6a thiếu câu 'Đã cho thuê — Môi giới có thể giới thiệu căn khác'")
        mark_a = re.sub(r"<script.*?</script>", "", raw_a, flags=re.S)   # chuỗi data-form còn nằm trong JS của trang
        c.hard('data-form="book"' not in mark_a and "Đặt lịch xem" not in va, "T6a căn đã thuê vẫn có khối đặt lịch")
        c.hard(OWNER_PHONE not in squeeze(raw_a), "T6a lộ số điện thoại chủ nhà")
        c.qs("T6a hiện chữ 'đã cho thuê'", "đã cho thuê" in va.lower())
        s_b, _, raw_b = e.pub("GET", f"/s/{t6b}")
        c.hard(s_b == 200, f"T6b mã {s_b}")
        # Decision 26/10 (webapp/share.py:438-481, 605-607): a rented listing KEEPS its card, faded, with the
        # "Đã cho thuê" pill + a "contact the broker" note, and its booking section is replaced by a status
        # block; the other listings stay bookable. The page therefore still counts all 3.
        c.hard(len(re.findall(r'<a class="lrow"', raw_b)) == 3, "T6b phải giữ đủ 3 dòng a.lrow (căn đã thuê giữ dòng)")
        rented_rows = re.findall(r'<a class="lrow" data-rented="1"[^>]*>.*?</a>', raw_b, flags=re.S)
        c.hard(len(rented_rows) == 1 and "SIM-TOA-A" in rented_rows[0] and "Đã cho thuê" in rented_rows[0],
               f"T6b đúng 1 dòng mờ (data-rented) là căn A có chip 'Đã cho thuê': {len(rented_rows)}")
        c.hard("SIM-TOA-B" not in "".join(rented_rows) and "SIM-TOA-C" not in "".join(rented_rows),
               "T6b nhãn đã thuê dính sang căn còn trống")
        i1, i2 = raw_b.index('id="v-can-1"'), raw_b.index('id="v-can-2"')
        can1 = raw_b[i1:i2]
        mark_b = re.sub(r"<script.*?</script>", "", raw_b, flags=re.S)
        c.hard('data-form="book"' not in can1 and "Đặt lịch xem" not in visible(can1) and "Đã cho thuê" in can1,
               "T6b màn chi tiết căn A (đã thuê) vẫn có khối đặt lịch hoặc thiếu nhãn đã thuê")
        c.hard(mark_b.count('data-form="book"') == 2, f"T6b các căn B, C vẫn phải đặt được (2 form đặt), thực tế {mark_b.count('data-form=' + chr(34) + 'book' + chr(34))}")
        c.hard(f'href="tel:{PHONE_MG}"' in raw_b and "Môi giới có thể giới thiệu căn khác" in raw_b,
               "T6b thiếu liên hệ môi giới / dòng mời giới thiệu căn khác")
        c.hard("<h1>3 căn chọn riêng cho bạn</h1>" in raw_b and "Căn 1/3" in raw_b and "Căn 3/3" in raw_b
               and "Căn 1/2" not in raw_b, "T6b số căn trên trang không còn 3/3")
        head = re.search(r"<thead>(.*?)</thead>", raw_b, flags=re.S)
        c.hard(head is not None and len(re.findall(r"<th><a ", head.group(1))) == 3
               and 'data-status="rented"' in head.group(1), "bảng so sánh T6b phải 3 cột, cột căn A có chip đã thuê")
        c.hard("đã cho thuê" in visible(raw_b).lower(), "T6b không hiện chữ 'đã cho thuê'")
        e.drain()
        b0 = e.snap()
        for tok in (t6a, t6b):
            s, j = _book(e, tok, l1, "SIM-KHACH-R6B", PHONE_KHACH, "", "", e.ip())
            c.hard(s == 400 and isinstance(j, dict) and j.get("error") == "booking_failed"
                   and j.get("error_vi") == "Tin này không còn khả dụng. Anh/chị liên hệ trực tiếp môi giới giúp em nhé.",
                   f"/book căn đã thuê: {s} {j}")
        b1 = e.snap()
        for t in ("viewings", "share_bookings", "clients", "outbox_notifications"):
            c.hard(b1[t] == b0[t], f"/book căn đã thuê đã thêm hàng {t}")
        _, msgs = e.drain()
        c.hard(not [m for m in msgs if "đặt lịch" in (m.get("text") or "")], "MG-A nhận tin đặt lịch cho căn đã thuê")
        s_ok, j_ok = _book(e, t6b, l2, "SIM-KHACH-R6C", PHONE_KHACH, "", "", e.ip())
        c.hard(s_ok == 200 and isinstance(j_ok, dict) and j_ok.get("ok") is True, f"đối chứng /book L2: {s_ok} {j_ok}")
        l4 = e.listing("SIM-TOA-N", status="negotiating")
        sneg, _, jneg = e.api("POST", "/api/share", {"listing_ids": [l4, l2], "title": "", "client_id": None, "lang": "vi"})
        c.qs("tạo link có căn negotiating", [sneg, (jneg or {}).get("error") if isinstance(jneg, dict) else None])
        st, _, deals = e.api("GET", "/api/deals?month=2026-10")
        allp = [d.get("id") for d in items_of(deals, "closed") + items_of(deals, "negotiating")]
        c.hard(st == 200 and deal.get("id") in allp and deals.get("month_total") == 15_000_000,
               f"GET /api/deals: {st} total={deals.get('month_total') if isinstance(deals, dict) else deals}")
    return c.finish("R6", ["deal làm căn rented", "link 1 căn giữ thẻ + nhãn", "link 3 căn giữ 3 thẻ, 1 nhãn đã thuê", "/book bị chặn"], sim, start)


# ============================================================================ R7
def R7(sim):
    """Bad booking inputs: past date, 5-digit phone, blank name; boundaries; rate-limit side effect.
    Chưa kiểm (Chromium): dữ liệu gõ còn nguyên, nút không bị khoá sau lỗi, ô `required` chặn tên trống."""
    start = counters(sim)
    c = Checks()
    uid = sim.seed["broker_id"]
    with Env(sim) as e:
        l1 = e.listing("SIM-TOA-A")
        t7 = e.share([l1])
        ip = e.ip()
        b0 = e.snap()
        s1, j1 = _book(e, t7, l1, "SIM-KHACH-R7", PHONE_KHACH, "2026-10-25", "", ip)
        s2, j2 = _book(e, t7, l1, "SIM-KHACH-R7", "12345", "", "", ip)
        s3, j3 = _book(e, t7, l1, "   ", PHONE_KHACH, "", "", ip)
        b1 = e.snap()
        c.hard(s1 == 400 and j1.get("error") == "booking_failed"
               and j1.get("error_vi") == "Ngày hẹn đã qua rồi ạ. Anh/chị chọn ngày khác giúp em nhé.", f"(1) ngày quá khứ: {s1} {j1}")
        c.hard(s2 == 400 and j2.get("error") == "invalid_phone" and j2.get("field") == "phone"
               and j2.get("error_vi") == "Vui lòng nhập số điện thoại đúng.", f"(2) SĐT 5 số: {s2} {j2}")  # share.py:1150-1152
        c.hard(s3 == 400 and j3.get("error") == "invalid_name" and j3.get("field") == "name"
               and j3.get("error_vi") == "Vui lòng nhập họ tên.", f"(3) tên trống: {s3} {j3}")  # share.py:1147-1149
        c.hard(all(isinstance(j, dict) and j.get("field") for j in (j1, j2, j3)),
               f"ba lỗi đầu vào phải chỉ rõ field: {j1}, {j2}, {j3}")
        c.hard(len({j1.get("error_vi"), j2.get("error_vi"), j3.get("error_vi")}) == 3,
               f"ba lỗi phải cho ba câu khác nhau (mỗi lỗi một câu): {[j1.get('error_vi'), j2.get('error_vi'), j3.get('error_vi')]}")
        for t in ("share_bookings", "viewings", "clients", "outbox_notifications"):
            c.hard(b1[t] == b0[t], f"ba POST xấu đã thêm hàng {t}")
        _, msgs = e.drain()
        c.hard(not [m for m in msgs if m["chat_id"] == uid], "MG-A nhận tin sau các POST xấu")
        s4, j4 = _book(e, t7, l1, "SIM-KHACH-R7", PHONE_KHACH, "", "", ip)
        # Owner decision 26/10: only valid submissions count towards the 3-per-10-minutes limit
        # (share.py:76-77, 1143, 1179: rejected ones use a separate, wider counter).
        c.hard(s4 == 200 and isinstance(j4, dict) and j4.get("ok") is True, f"POST hợp lệ đầu tiên sau 3 lần bị từ chối phải là 200: {s4} {j4}")
        s5, _ = _book(e, t7, l1, "SIM-KHACH-R7B", "0911222333", "", "", ip)
        s6, _ = _book(e, t7, l1, "SIM-KHACH-R7C", "0911222334", "", "", ip)
        s7, _ = _book(e, t7, l1, "SIM-KHACH-R7D", "0911222335", "", "", ip)
        c.hard((s5, s6, s7) == (200, 200, 429),
               f"3 lần hợp lệ được nhận dù trước đó có 3 lần bị từ chối, lần hợp lệ thứ 4 bị 429: {(s4, s5, s6, s7)}")
        e.ws._rate_hits.clear()
        t7b = e.share([l1])
        ipb = e.ip()
        today_s, today_b = _book(e, t7b, l1, "SIM-KHACH-R7T", PHONE_KHACH, "2026-10-26", "", ipb)
        past_s, _ = _book(e, t7b, l1, "SIM-KHACH-R7P", "0911222444", "2026-10-25", "", ipb)
        bad_s, _ = _book(e, t7b, l1, "SIM-KHACH-R7F", "0911222555", "26/10/2026", "", ipb)
        c.hard(today_s == 200 and isinstance(today_b, dict) and today_b.get("ok") is True, f"ngày hôm nay giả: {today_s} {today_b}")
        c.hard(past_s == 400, f"ngày hôm qua: {past_s}")
        row = e.rows("SELECT preferred_date FROM share_bookings WHERE name='SIM-KHACH-R7F'")
        c.hard(bad_s == 200 and len(row) == 1 and row[0]["preferred_date"] == "", f"ngày sai định dạng: {bad_s} {row}")
    return c.finish("R7", ["ngày quá khứ", "SĐT 5 số", "tên trống", "biên ngày", "giới hạn"], sim, start)


# ============================================================================ R8
def R8(sim):
    """Six bookings in a row: [200,200,200,429,429,429], 3 broker messages, IP/link/window rules."""
    start = counters(sim)
    c = Checks()
    uid = sim.seed["broker_id"]
    with Env(sim) as e:
        l1 = e.listing("SIM-TOA-A")
        t8, t8b = e.share([l1]), e.share([l1])
        ip = "203.0.113.7"
        b0 = e.snap()
        codes, bodies = [], []
        t0 = time.monotonic()
        for i, day in enumerate(("2026-10-27", "2026-10-28", "2026-10-29", "2026-10-30", "2026-10-31", "2026-11-01")):
            s, j = _book(e, t8, l1, f"SIM-KHACH-R8-{i}", "09112223%02d" % i, day, "", ip)
            codes.append(s)
            bodies.append(j)
        c.hard(codes == [200, 200, 200, 429, 429, 429], f"chuỗi mã sáu POST = {codes}")
        c.hard(all(isinstance(b, dict) and b.get("error") == "rate_limited" for b in bodies[3:]),
               f"thân 429 sai: {bodies[3:4]}")
        b1 = e.snap()
        sb, vw, cl, ob = (e.added(b0, b1, t) for t in ("share_bookings", "viewings", "clients", "outbox_notifications"))
        c.hard(len(sb) == 3 and len(vw) == 3 and len(cl) == 3 and len(ob) == 3
               and all(v["status"] == "pending" for v in vw) and all(o["ntype"] == "booking_created" for o in ob),
               f"hàng thêm sb/vw/cl/ob = {len(sb)}/{len(vw)}/{len(cl)}/{len(ob)}")
        _, msgs = e.drain()
        n_msg = len([m for m in msgs if m["chat_id"] == uid])
        c.hard(n_msg == 3, f"tin MG-A = {n_msg}, cần 3")
        s_r, _ = e.pubj(f"/s/{t8}/report", {"listing_id": l1, "reason": "rented"}, ip)
        c.hard(s_r == 200, f"/report cùng token sau khi book bị chặn: {s_r}")
        s_x, _ = _book(e, t8b, l1, "SIM-KHACH-R8X", "0911222700", "", "", ip)
        s_y, _ = _book(e, t8b, l1, "SIM-KHACH-R8Y", "0911222701", "", "", "198.51.100.9")
        c.hard(s_x == 429, f"T8b cùng IP: {s_x}, cần 429")
        c.hard(s_y == 200, f"T8b IP khác: {s_y}, cần 200")
        with patch("time.monotonic", lambda: t0 + 599):
            s599, _ = _book(e, t8, l1, "SIM-KHACH-R8W1", "0911222800", "", "", ip)
        with patch("time.monotonic", lambda: t0 + 601):
            s601, _ = _book(e, t8, l1, "SIM-KHACH-R8W2", "0911222801", "", "", ip)
        c.hard(s599 == 429, f"sau 599 s mã {s599}, cần 429")
        c.hard(s601 == 200, f"sau 601 s mã {s601}, cần 200")
        t8d = e.share([l1])
        ipd = e.ip()
        d0 = e.snap()
        sa, ja = _book(e, t8d, l1, "SIM-KHACH-R8D", "0911222900", "2026-11-02", "", ipd)
        sb2, jb = _book(e, t8d, l1, "SIM-KHACH-R8D", "0911222900", "2026-11-02", "", ipd)
        sc3, _ = _book(e, t8d, l1, "SIM-KHACH-R8E", "0911222901", "2026-11-03", "", ipd)
        sd, _ = _book(e, t8d, l1, "SIM-KHACH-R8F", "0911222902", "2026-11-04", "", ipd)
        d1 = e.snap()
        c.hard(sa == 200 and isinstance(ja, dict) and ja.get("ok") is True and sb2 == 200 and jb == {"ok": True, "duplicate": True},
               f"trùng hệt: {sa} {ja} / {sb2} {jb}")
        c.hard(len(e.added(d0, d1, "share_bookings")) == 2,
               f"trùng hệt + 1 đặt khác tạo {len(e.added(d0, d1, 'share_bookings'))} hàng, cần 2 (bản trùng không thêm)")
        c.hard(sc3 == 200 and sd == 429, f"bản trùng phải tính vào hạn mức 3: lần 3={sc3}, lần 4={sd}")
    return c.finish("R8", ["6 POST liên tiếp", "429 thân đúng", "3 tin", "IP / link", "cửa sổ 600 s", "trùng hệt"], sim, start)


# ============================================================================ R9
def R9(sim):
    """English link and language switch. The spec marks the whole feature missing; asserts follow the plan."""
    start = counters(sim)
    c = Checks()
    with Env(sim) as e:
        l1 = e.listing("SIM-TOA-A", description="Mo ta tieng Viet SIM")
        import db.translations as tr
        import db
        # Real translations are saved against the hash of the Vietnamese description
        # (db/translations.py:33-37,88-102); a different source marks the row stale and the page falls back.
        # DESCSRC: a description reaches the renter only once the broker owns it (description_source='broker').
        import db.rawdesc as rawdesc
        rawdesc.mark_broker(l1)
        source = tr.public_source_text(db.get_listing(l1))
        c.hard(source == "Mo ta tieng Viet SIM", f"nguồn dịch không phải mô tả của căn: {source!r}")
        tr.save_translation(l1, "en", source, "SIM-EN-DESCRIPTION text for the English page")
        c.hard(not tr.get_translation(l1, "en")["stale"], "bản dịch en vừa lưu bị coi là cũ")
        token = e.share([l1], lang="en")
        c.hard(e.rows("SELECT lang FROM share_pages WHERE token=?", (token,))[0]["lang"] == "en", "share_pages.lang không lưu 'en'")
        s, _, raw = e.pub("GET", f"/s/{token}")
        text = visible(raw)
        c.hard(s == 200, f"GET mã {s}")
        c.hard('<html lang="en"' in raw, 'link tạo bằng lang=en vẫn ra <html lang="vi"> (trang không đọc ngôn ngữ)')
        vi_ui = [p for p in ("Đặt lịch xem", "Báo tin sai", "Gửi yêu cầu", "Gọi ngay", "Còn trống") if p in text]
        c.hard(not vi_ui, f"trang tiếng Anh còn chuỗi UI tiếng Việt: {vi_ui}")
        switch = re.findall(r"<(?:button|a)\b[^>]*>\s*(?:Tiếng Việt|VI)\s*</(?:button|a)>", raw)
        c.hard(len(switch) == 1, f"phải có đúng một phần tử đổi sang tiếng Việt (Tiếng Việt / VI), tìm thấy {len(switch)}")
        c.hard("SIM-EN-DESCRIPTION" in text, "mô tả trang không lấy bản dịch 'en' đã lưu")
        c.hard(bool(switch), "không thể bấm đổi sang tiếng Việt rồi tải lại vì không có phần tử đổi")
    return c.finish("R9", ["lang lưu", "trang tiếng Anh", "nút đổi", "bản dịch"], sim, start)


# ============================================================================ R10
def R10(sim):
    """Page weight: real >=150 KB photos, byte cross-checks, lazy attributes, no external host.
    Byte đo bằng HTTP (HTML + từng ảnh/phông được trang nhắc tới) = cận trên; số byte tải thật cần Chromium."""
    start = counters(sim)
    c = Checks()
    with Env(sim) as e:
        l1 = e.listing("SIM-TOA-A", photos=4, big=True)
        trio = [e.listing(f"SIM-TOA-{x}", photos=4, big=True) for x in "BCD"]
        t_a, t_b = e.share([l1]), e.share(trio)
        out = {}
        for label, token in (("T10a", t_a), ("T10b", t_b)):
            s, hdr, raw = e.pub("GET", f"/s/{token}")
            c.hard(s == 200, f"{label} mã {s}")
            html_bytes = len(raw.encode())
            cl = hget(hdr, "Content-Length")
            c.hard(cl is None or int(cl) == html_bytes, f"{label}: byte HTML {html_bytes} khác Content-Length {cl}")
            sizes = {}
            for u in sorted(set(re.findall(r'<img src="(/media/[^"]+)"', raw))):
                st, h2, body = e.getbin(u)
                clen = hget(h2, "Content-Length")
                c.hard(st == 200 and (hget(h2, "Content-Type") or "").startswith("image/") and (clen is None or int(clen) == len(body)),
                       f"{label}: ảnh ...{u[-12:]} mã {st} len={len(body)} CL={clen}")
                sizes[u] = len(body)
            fsz = {}
            for f in sorted(set(re.findall(r"url\((/static/v2/fonts/[^)]+\.woff2)\)", raw))):
                st, _, body = e.getbin(f)
                c.hard(st == 200, f"{label}: phông {f} mã {st}")
                fsz[f] = len(body)
            ext = [u for u in _external_hosts(raw, e.base) if not u.startswith("https://zalo.me/")]
            c.hard(ext == [], f"{label}: có host ngoài {ext}")
            total = html_bytes + sum(sizes.values()) + sum(fsz.values())
            out[label] = (raw, sizes, total)
            c.qs(f"{label} byte html/ảnh/phông/tổng(cận trên)", [html_bytes, sum(sizes.values()), sum(fsz.values()), total])
        raw_a, sizes_a = out["T10a"][0], out["T10a"][1]
        c.hard(any(v >= 150_000 for v in sizes_a.values()), f"dữ liệu gieo không có ảnh thật >=150 KB: {sorted(sizes_a.values())}")
        gal = _gallery_imgs(raw_a)
        non_lazy = [i for i in gal if 'loading="lazy"' not in i]
        c.hard(len(gal) == 4 and len(non_lazy) == 1 and non_lazy[0] == gal[0],
               f"T10a: {len(gal)} ảnh, {len(non_lazy)} không lazy (cần 4 và 1, là ảnh đầu)")
        card_imgs = re.findall(r'<span class="lrow__img"><img [^>]*>', out["T10b"][0])
        c.hard(len(card_imgs) == 3 and all('loading="lazy"' in i for i in card_imgs), f"T10b: {len(card_imgs)} ảnh dòng a.lrow, không đều lazy")
    c.hard(out["T10b"][2] <= 1_500_000, f"R10 trang 3 căn {out['T10b'][2]} byte > 1.500.000")
    return c.finish("R10", ["ảnh thật", "byte chéo", "lazy", "host ngoài"], sim, start)


# ============================================================================ R11
R11_POST = ("Cho thuê căn hộ 2 phòng ngủ 2 WC tại Hải Châu, giá 9.500.000đ/tháng, 65m2, full nội thất. "
            "Căn hộ có ban công rộng nhìn ra sông Hàn, bếp riêng, gần chợ Hàn. Trống ngay. Cho nuôi thú cưng. "
            "Cọc 1 tháng. Thuê tối thiểu 6 tháng. Liên hệ 0905111222.")
R11_PHONE = "0905111222"
R11_GOOD = "Ban công rộng nhìn ra sông Hàn"


def R11(sim):
    """R11  AI viết mô tả (mục 22), bật DESC_AI trong DB riêng, AI giả trả đặc tính có SĐT và tiện ích bịa:
    nguồn gửi AI không có SĐT; bản xem trước và mô tả lưu (nút bot, PUT web) không có SĐT, không có tiện ích bịa;
    chỉ đặc tính thật còn lại; /s/ không hiện mô tả khi MG chưa xác nhận, chỉ hiện sau khi MG lưu.
    Không kiểm: chất lượng chữ AI thật (cần khoá API, đã có bộ holdout riêng)."""
    from core import config
    from db import rawdesc, settings
    from unittest.mock import patch
    start = counters(sim)
    c = Checks()
    seen = []

    def fake_ai(source, known, **_kw):
        seen.append(source)
        return [{"vi": R11_GOOD, "quote": "ban công rộng nhìn ra sông Hàn"},
                {"vi": f"Liên hệ {R11_PHONE}", "quote": f"Liên hệ {R11_PHONE}"},
                {"vi": "Có hồ bơi vô cực", "quote": "hồ bơi vô cực"},
                {"vi": "Có phòng gym và sauna", "quote": "phòng gym và sauna"}]
    with Env(sim) as e, patch.object(config, "ADMIN_TELEGRAM_ID", e.uid), \
            patch.dict(os.environ, {"ANTHROPIC_API_KEY": "sk-e2e-fake"}), patch("ai.desc_ai.call_model", fake_ai):
        settings.set("DESC_AI", True, e.uid, source="e2e")
        lid_bot = e.listing("SIM-R11-BOT", 9_500_000, beds=2, area=65)
        lid_web = e.listing("SIM-R11-WEB", 9_500_000, beds=2, area=65)
        for lid in (lid_bot, lid_web):
            with sqlite3.connect(sim.db_path) as conn:
                conn.execute("UPDATE tg_listings SET raw_text=? WHERE id=?", (R11_POST, lid))
        db.update_listing_field(lid_web, "description", "Mô tả cũ chưa xác nhận QQQ", changed_by="e2e")
        c.hard(rawdesc.description_source(lid_web) != "broker", "tiền điều kiện: mô tả cũ dựng bằng db không được mang nhãn broker")
        tok = e.share([lid_bot, lid_web])
        # 0. chưa xác nhận: /s/ không hiện mô tả cũ
        st, _, raw0 = e.pub("GET", f"/s/{tok}")
        c.hard(st == 200 and "QQQ" not in visible(raw0), f"R11 /s/ hiện mô tả chưa xác nhận của MG: {st}")
        # 1. web: xem trước qua đường thật
        st, _, prev = e.api("GET", f"/api/post/{lid_web}/description-preview")
        web_text = (prev.get("description") if isinstance(prev, dict) else "") or ""
        c.hard(st == 200 and R11_GOOD.lower() in web_text.lower(), f"R11 web xem trước phải giữ đặc tính thật: {st} {prev}")
        c.hard("0905" not in squeeze(web_text), f"R11 web xem trước lọt SĐT: {web_text!r}")
        c.hard(not any(w in web_text.lower() for w in ("hồ bơi", "gym", "sauna")), f"R11 web xem trước có tiện ích bịa: {web_text!r}")
        c.hard(len(seen) == 1 and "0905" not in squeeze(seen[0]) and "ban công" in seen[0],
               f"R11 nguồn gửi AI phải bỏ SĐT nhưng giữ chữ thật: n={len(seen)} {[s[:90] for s in seen]}")
        c.hard("QQQ" in str(db.get_listing(lid_web)["parsed"].get("description")), "R11 xem trước không được ghi đè mô tả đang có")
        calls = e.rows("SELECT ok, n_features, n_kept, drop_reasons FROM desc_ai_calls WHERE listing_id=?", (lid_web,))
        drops = json.loads(calls[0]["drop_reasons"] or "{}") if calls else {}
        c.hard(len(calls) == 1 and calls[0]["ok"] == 1 and calls[0]["n_features"] == 4 and calls[0]["n_kept"] == 1
               and sum(drops.values()) == 3, f"R11 nhật ký gọi AI phải ghi 4 đặc tính, giữ 1, chặn 3: {calls}")
        # 2. web: lưu bản xem trước
        st, _, saved = e.api("PUT", f"/api/listing/{lid_web}", {"fields": {"description": web_text}})
        got = db.get_listing(lid_web)
        c.hard(st == 200 and (got["parsed"].get("description") or "").strip() == web_text.strip()
               and rawdesc.description_source(lid_web) == "broker" and "0905" not in squeeze(got["parsed"].get("description") or ""),
               f"R11 web lưu: {st} {str(saved)[:200]} mô tả={got['parsed'].get('description')!r} nguồn={rawdesc.description_source(lid_web)}")
        # 3. bot: nút Viết lại từ tin gốc rồi Dùng
        with sim.bot.session():
            sim.bot.tap(e.uid, f"postdesc:{lid_bot}")
            shown = sim.bot.texts()[-1]
            bot_text = shown.split("\n\n", 1)[-1].strip()
            c.hard(shown.startswith("Xem trước mô tả") and R11_GOOD.lower() in shown.lower(),
                   f"R11 bot phải hiện bản xem trước có đặc tính thật: {shown[:200]!r}")
            c.hard("0905" not in squeeze(shown) and not any(w in shown.lower() for w in ("hồ bơi", "gym", "sauna")),
                   f"R11 bot xem trước lọt SĐT/tiện ích bịa: {shown!r}")
            c.hard(rawdesc.description_source(lid_bot) != "broker" and not (db.get_listing(lid_bot)["parsed"].get("description") or "").strip(),
                   "R11 bot: xem trước chưa được ghi mô tả")
            st, _, raw1 = e.pub("GET", f"/s/{tok}")
            c.hard(st == 200 and visible(raw1).lower().count(R11_GOOD.lower()) == 1,
                   "R11 /s/ đã hiện mô tả AI của căn bot khi MG mới xem trước, chưa bấm Dùng")
            sim.bot.tap(e.uid, "postdescok:" + lid_bot)
        got_bot = db.get_listing(lid_bot)
        c.hard((got_bot["parsed"].get("description") or "").strip() == bot_text and rawdesc.description_source(lid_bot) == "broker"
               and "0905" not in squeeze(got_bot["parsed"].get("description") or ""),
               f"R11 bot Dùng: mô tả={got_bot['parsed'].get('description')!r} nguồn={rawdesc.description_source(lid_bot)}")
        c.hard(bot_text.strip().lower() == web_text.strip().lower(), f"R11 bot và web phải ra cùng bản mô tả: bot={bot_text!r} web={web_text!r}")
        # 4. sau khi MG lưu: /s/ hiện, không SĐT, không tiện ích bịa, không mô tả cũ
        st, _, raw2 = e.pub("GET", f"/s/{tok}")
        blocks = re.findall(r'<p class="desc">(.*?)</p>', raw2, flags=re.S)
        joined = " ".join(blocks)
        c.hard(st == 200 and len(blocks) == 2 and R11_GOOD.lower() in joined.lower() and "QQQ" not in visible(raw2)
               and "0905" not in squeeze(joined) and not any(w in joined.lower() for w in ("hồ bơi", "gym", "sauna")),
               f"R11 /s/ sau khi MG lưu phải hiện 2 mô tả thật, sạch: {st} {joined[:300]!r}")
    return c.finish("R11", ["xem trước web", "lưu web", "bot xem trước + dùng", "/s/ trước và sau xác nhận"], sim, start)


RUNNERS = {"R1": R1, "R2": R2, "R3": R3, "R4": R4, "R5": R5, "R6": R6, "R7": R7, "R8": R8, "R9": R9, "R10": R10, "R11": R11}


def run_one(sim, code):
    return RUNNERS[code](sim)


def run(sim):
    return R1(sim)
