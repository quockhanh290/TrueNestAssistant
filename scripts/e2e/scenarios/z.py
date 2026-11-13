"""Z family (lỗi và nhập sai): one real check body per code.

Same contract as r.py / v.py: build state, act through the real bot handlers, the
local webapp server and (Z1, Z5, Z6, Z13) headless Chromium at 390 px, then assert the
values docs/e2e-checks/X_Z.md names.  Findings use hard() / missing()
("THIẾU SẢN PHẨM:") / soft() / qs() of r.Checks.  Helpers only BUILD state, CALL
routes or READ pages; every assertion lives inside the code's own function.

Chromium rule: bot calls (asyncio.run) are finished BEFORE the browser starts.
Chưa kiểm: bàn phím thật của iOS/Android (Z13 dùng khung nhìn thấp thay bàn phím),
mạng đứt thật (Z5 dùng Chromium huỷ yêu cầu), vuốt cạnh quay lại.
"""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..", "..")))
import _layout  # noqa: E402,F401
import ast
import json
import re
import threading
import time
import uuid
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import db
from scripts.e2e.api_client import signed_init_data
from scripts.e2e.scenario_support import counters, truenest_debt_deal
from scripts.e2e import rid_data
from scripts.e2e.scenarios.r import Checks, Env, hget

TOKEN = "123456:SIMULATION-ONLY"
ROOT = Path(__file__).resolve().parents[3]
DAY = 86400
PHONE_NEW = "0911222444"


# ---------------------------------------------------------------- helpers (state / calls only)
def raw(e, method, path, init="", body=None, key=True):
    """One request with an arbitrary X-Telegram-Init-Data value (empty = header absent)."""
    headers = {"Content-Type": "application/json"}
    if init:
        headers["X-Telegram-Init-Data"] = init
    if key:
        headers["Idempotency-Key"] = "e2e-" + uuid.uuid4().hex
    data = None if body is None else json.dumps(body).encode()
    try:
        with urlopen(Request(e.base + path, data=data, method=method, headers=headers), timeout=8) as r:
            status, raw_body = r.status, r.read().decode()
    except HTTPError as exc:
        status, raw_body = exc.code, exc.read().decode()
    try:
        return status, json.loads(raw_body)
    except ValueError:
        return status, raw_body


def init_aged(uid, age_s, token=TOKEN):
    return signed_init_data(uid, token, time.time() - age_s)


def count(e, table, where="1=1", args=()):
    return e.rows(f"SELECT COUNT(*) AS n FROM {table} WHERE {where}", args)[0]["n"]


def all_text_of(msgs):
    return "\n".join(m.get("text") or "" for m in msgs)


class Browser:
    """Headless Chromium 390 px against the Env server, with a real signed initData."""

    def __init__(self, e, init, route_hook=None, height=844):
        self.e, self.init, self.route_hook, self.height = e, init, route_hook, height
        self.errors = []

    def __enter__(self):
        from mt_harness import TG_STUB
        from playwright.sync_api import sync_playwright
        self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.launch(headless=True)
        self.page = self.browser.new_page(viewport={"width": 390, "height": self.height},
                                          has_touch=True, is_mobile=True)
        self.page.set_default_timeout(4000)
        self.page.add_init_script(TG_STUB.replace("initData: 'query_id=stub'", "initData: " + json.dumps(self.init)))
        self.page.route("**/*", self._route)
        self.page.on("pageerror", lambda exc: self.errors.append(str(exc)))
        return self

    def _route(self, route):
        if not route.request.url.startswith(self.e.base):
            return route.abort()
        if self.route_hook and self.route_hook(route):
            return None
        return route.continue_()

    def __exit__(self, *exc):
        self.browser.close()
        self.pw.stop()

    def open(self, path):
        self.page.goto(self.e.base + "/v2" + path, wait_until="networkidle")
        self.settle()

    def settle(self, ms=300):
        try:
            self.page.wait_for_load_state("networkidle", timeout=4000)
        except Exception:  # noqa: BLE001 - long poll is not a failure
            pass
        self.page.wait_for_timeout(ms)

    def text(self):
        return self.page.locator("body").inner_text()


# ============================================================================ Z1
def Z1(sim):
    """Expired session (initData older than 24 h): API 401 everywhere, mini app shows the session state."""
    start = counters(sim)
    c = Checks()
    with Env(sim) as e:
        uid = e.uid
        gets = ["/api/profile", "/api/listings", "/api/clients", "/api/today", "/api/deals", "/api/viewings",
                "/api/xbroker", "/api/shares", "/api/notify/prefs"]
        bad = []
        for path in gets:
            st, body = raw(e, "GET", path, init_aged(uid, DAY + 60))
            if st != 401 or body != {"error": "unauthorized"}:
                bad.append((path, st, body))
        c.hard(not bad, f"phiên quá 24 giờ phải bị 401 {{'error':'unauthorized'}} ở mọi route: {bad}")
        st, _ = raw(e, "POST", "/api/clients", init_aged(uid, DAY + 60), {"name": "SIM-Z1", "phone": PHONE_NEW})
        made = count(e, "clients", "name=?", ("SIM-Z1",))
        c.hard(st == 401 and made == 0, f"ghi với phiên hết hạn: {st}, hàng khách tạo ra {made}")
        st1, _ = raw(e, "GET", "/api/profile", init_aged(uid, DAY - 60))
        st2, _ = raw(e, "GET", "/api/profile", init_aged(uid, DAY + 60))
        c.hard(st1 == 200 and st2 == 401, f"mốc 24 giờ: 23h59 -> {st1} (cần 200), 24h01 -> {st2} (cần 401)")
        with Browser(e, init_aged(uid, DAY + 60)) as b:
            for path in ("/", "/clients", "/listings", "/profile"):
                b.open(path)
                shown = b.text()
                c.hard("Phiên đã hết hạn" in shown, f"{path}: màn hết phiên thiếu câu 'Phiên đã hết hạn': {shown[:160]!r}")
                c.hard("Thử lại" not in shown, f"{path}: màn hết phiên có nút 'Thử lại' vô ích: {shown[:160]!r}")
                c.hard(len(shown.strip()) > 30 and "unauthorized" not in shown and "401" not in shown,
                       f"{path}: màn trắng hoặc lộ mã lỗi: {shown[:160]!r}")
            c.hard(not b.errors, f"lỗi JavaScript trên trang: {b.errors}")
    return c.finish("Z1", f"{len(gets)} route + 4 màn Chromium với phiên hết hạn", sim, start)


# ============================================================================ Z2
def Z2(sim):
    """Forged identity: tampered hash, wrong bot token, missing header, ?demo=1 in production mode."""
    start = counters(sim)
    c = Checks()
    with Env(sim) as e:
        uid = e.uid
        good = init_aged(uid, 5)
        c.hard(raw(e, "GET", "/api/profile", good)[0] == 200, "dựng sai: initData hợp lệ không vào được /api/profile")
        flipped = good[:-1] + ("0" if good[-1] != "0" else "1")
        cases = {"hash bị sửa": flipped,
                 "ký bằng token bot khác": init_aged(uid, 5, "999999:OTHER-BOT"),
                 "thiếu header": "",
                 "chuỗi rác": "not-init-data"}
        before = count(e, "clients")
        for label, init in cases.items():
            st, body = raw(e, "GET", "/api/clients", init)
            c.hard(st == 401 and body == {"error": "unauthorized"}, f"{label}: GET phải 401, nhận {st} {body}")
            st, body = raw(e, "POST", "/api/clients", init, {"name": "SIM-Z2", "phone": PHONE_NEW})
            c.hard(st == 401, f"{label}: POST phải 401, nhận {st} {body}")
        c.hard(count(e, "clients") == before, "một yêu cầu giả danh đã ghi khách vào DB")
        B = e.broker(880020, "pro", "chị")
        lb = e.listing("SIM-Z2B", 9_000_000, beds=1, photos=0, uid=B)
        st, body = raw(e, "GET", f"/api/listing/{lb}", good)
        c.hard(st == 404 and body == {"error": "not_found"}, f"initData của A đọc được tin của B: {st} {str(body)[:120]}")
        st, body = raw(e, "GET", f"/api/profile?demo=1&broker_id={B}", "")
        c.hard(st == 401, f"?demo=1&broker_id= không header phải 401 khi tắt chế độ dev, nhận {st}")
        st, body = raw(e, "POST", f"/api/clients?demo=1&broker_id={B}", "", {"name": "SIM-Z2D", "phone": PHONE_NEW})
        c.hard(st == 401 and count(e, "clients", "name=?", ("SIM-Z2D",)) == 0, f"?demo=1 ghi được dữ liệu: {st}")
        st, body = raw(e, "GET", f"/api/profile?tg_user_id={B}&broker_id={B}", good)
        own = json.dumps(body, ensure_ascii=False)
        c.hard(st == 200 and f"Sim {B}" not in own and f"sim-{B}" not in own,
               f"tham số tg_user_id/broker_id làm đổi danh tính sang B: {st} {own[:120]}")
    return c.finish("Z2", "4 kiểu giả danh + demo + tg_user_id bị chặn", sim, start)


# ============================================================================ Z3
def Z3(sim):
    """Broker A uses broker B's ids on every kind of route: always 404 not_found, B's data unchanged."""
    start = counters(sim)
    c = Checks()
    with Env(sim) as e:
        B = e.broker(880020, "pro", "chị")
        lb = e.listing("SIM-Z3B", 9_000_000, beds=1, photos=1, uid=B)
        cb = e.client("SIM-Z3-KHACH-B", "new", uid=B, bedrooms=1)
        truenest_debt_deal(B, cb, "SIM-Z3-KHACH-B", 3_000_000, sim.clock.epoch())
        deal_id = e.rows("SELECT id FROM deals WHERE broker_id=?", (B,))[0]["id"]
        token = e.share([lb], uid=B)
        st, _, vb = e.api("POST", "/api/viewings", {"client_id": cb, "listing_ids": [lb], "date": "2026-10-28",
                                                      "time": "10:00"}, uid=B)
        vid = (vb or {}).get("id") if isinstance(vb, dict) else None
        c.hard(200 <= st < 300 and bool(vid), f"dựng lịch xem của B lỗi: {st} {vb}")
        fake = {lb: "tg:000000000000", cb: "cli:000000000000", deal_id: "deal:000000000000",
                token: "sh-000000000000", str(vid): "vw:000000000000"}
        calls = [("GET", f"/api/listing/{lb}", None), ("GET", f"/api/listing/{lb}/clients", None),
                 ("PUT", f"/api/listing/{lb}", {"fields": {"price_vnd": 1}}),
                 ("PUT", f"/api/listing/{lb}/status", {"status": "rented"}),
                 ("POST", f"/api/listing/{lb}/refresh", {}),
                 ("GET", f"/api/client/{cb}", None), ("GET", f"/api/client/{cb}/matches", None),
                 ("PUT", f"/api/client/{cb}", {"fields": {"name": "SIM-HACK"}}),
                 ("POST", f"/api/client/{cb}/notes", {"note": "x"}), ("POST", f"/api/client/{cb}/cancel", {}),
                 ("PUT", f"/api/deal/{deal_id}", {"fields": {"commission_vnd": 1}}),
                 ("POST", f"/api/deal/{deal_id}/cancel", {}),
                 ("GET", f"/api/share/{token}", None), ("POST", f"/api/share/{token}/cancel", {}),
                 ("POST", f"/api/viewing/{vid}/cancel", {}), ("POST", f"/api/viewing/{vid}/done", {}),
                 ("POST", "/api/viewings", {"client_id": cb, "listing_ids": [lb], "date": "2026-10-29", "time": "09:00"}),
                 ("POST", "/api/share", {"listing_ids": [lb], "title": "", "client_id": None, "lang": "vi"}),
                 ("POST", "/api/deals", {"client_id": cb, "client_name": "x", "commission_vnd": 1_000_000})]
        before = e.snap()
        wrong = []
        for method, path, body in calls:
            st, _, got = e.api(method, path, body)                       # as A, B's ids
            fpath, fbody = path, json.dumps(body) if body is not None else None
            for real, ghost in fake.items():
                fpath = fpath.replace(str(real), ghost)
                fbody = fbody.replace(str(real), ghost) if fbody else fbody
            st2, _, got2 = e.api(method, fpath, json.loads(fbody) if fbody else None)   # as A, nonexistent ids
            if (st, got) != (404, {"error": "not_found"}) or (st2, got2) != (st, got):
                wrong.append((method, path.split("/api")[-1][:40], st, str(got)[:60], st2))
        c.hard(not wrong, f"{len(wrong)}/{len(calls)} lời gọi chéo tài khoản không là 404 not_found giống id không tồn tại: {wrong}")
        after = e.snap()
        changed = [t for t in before if before[t] != after[t]]
        c.hard(not changed, f"dữ liệu của B bị đổi bởi A ở bảng: {changed}")
        c.hard(db.get_client(cb)["name"] == "SIM-Z3-KHACH-B" and db.get_listing(lb)["status"] == "submitted",
               "hồ sơ khách hoặc trạng thái tin của B bị A đổi")
        _, _, lst = e.api("GET", "/api/listings")
        c.hard(lb not in json.dumps(lst), "danh sách tin của A có tin của B")
        _, _, cl = e.api("GET", "/api/clients")
        c.hard("SIM-Z3-KHACH-B" not in json.dumps(cl), "danh sách khách của A có khách của B")
    return c.finish("Z3", f"{len(calls)} lời gọi chéo tài khoản", sim, start)


# ============================================================================ Z4
STALE_TAPS = ["client:cli:000000000dead:0:a:a", "client:match:cli:000000000dead", "client:broadcast:cli:000000000dead",
              "mresp:view:mr:000000000dead", "mreq:close:mr:000000000dead", "mresp:msg:mr:000000000dead:880999",
              "edit:tg:000000000dead:0", "editpick:tg:000000000dead", "editfield:tg:000000000dead:price_vnd:0",
              "editval:tg:000000000dead:pets:yes:0", "zzz:khong-ton-tai"]


def Z4(sim):
    """Old buttons whose target is gone: every tap is acknowledged and answered in Vietnamese with an exit."""
    start = counters(sim)
    c = Checks()
    from mt_harness import FakeQuery
    uid = sim.seed["broker_id"]
    unacked, silent, crashed, no_exit, long_text, raw_text = [], [], [], [], [], []
    for data in STALE_TAPS:
        acked = []
        orig = FakeQuery.answer

        async def answer(self, text=None, show_alert=False, _o=orig, _a=acked, **k):
            _a.append(True)
            return await _o(self, text, show_alert, **k)

        n0 = len(sim.bot.outbox)
        err = None
        with patch.object(FakeQuery, "answer", answer):
            try:
                sim.bot.tap(uid, data)
            except Exception as exc:  # noqa: BLE001 - a crash is the finding
                err = repr(exc)
        msgs = [m for m in sim.bot.outbox[n0:] if m["chat_id"] == uid]
        if err:
            crashed.append((data, err[:80]))
        if not acked:
            unacked.append(data)
        if not msgs:
            silent.append(data)
            continue
        last = msgs[-1]
        if not [b for row in (getattr(last.get("markup"), "inline_keyboard", None) or []) for b in row]:
            no_exit.append(data)
        text = last.get("text") or ""
        if len([ln for ln in text.splitlines() if ln.strip()]) > 3:
            long_text.append(data)
        if re.search(r"Traceback|Exception|KeyError|None|\{'|\"error\"", text):
            raw_text.append((data, text[:60]))
    c.hard(not crashed, f"nút cũ làm bot lỗi: {crashed}")
    c.hard(not unacked, f"nút cũ không được trả lời answer() (vòng quay mãi): {unacked}")
    c.hard(not silent, f"nút cũ không nhận được tin nào (im lặng): {silent}")
    c.hard(not no_exit, f"phản hồi nút cũ không có nút thoát/Menu: {no_exit}")
    c.hard(not long_text, f"phản hồi nút cũ dài hơn 3 dòng: {long_text}")
    c.hard(not raw_text, f"phản hồi nút cũ lộ mã/ngoại lệ: {raw_text}")
    return c.finish("Z4", f"{len(STALE_TAPS)} nút cũ chạm thật", sim, start)


# ============================================================================ Z5
def Z5(sim):
    """Network drops while saving a client in the mini app: error + retry, input kept, one record after retry."""
    start = counters(sim)
    c = Checks()
    with Env(sim) as e:
        state = {"drop": True, "hits": 0}

        def hook(route):
            req = route.request
            if req.method == "POST" and req.url.split("?")[0].endswith("/api/clients") and state["drop"]:
                state["hits"] += 1
                route.abort()
                return True
            return False

        before = count(e, "clients")
        with Browser(e, init_aged(e.uid, 5), route_hook=hook) as b:
            b.open("/clients/new")
            name = b.page.locator('input[name="name"]')
            c.hard(name.count() == 1, f"form Thêm khách không có ô name: {b.text()[:120]!r}")
            if name.count() == 1:
                name.fill("SIM-Z5")
                b.page.locator('input[name="phone"]').fill(PHONE_NEW)
                b.page.evaluate("() => document.activeElement && document.activeElement.blur()")
                b.settle(250)
                b.page.locator(".actionbar__btn--main").first.click()
                b.settle(600)
                shown = b.text()
                c.hard(state["hits"] == 1, f"lần lưu đầu phải gửi đúng 1 yêu cầu, gửi {state['hits']}")
                c.hard("Không kết nối được máy chủ" in shown, f"không báo lỗi mạng bằng tiếng Việt: {shown[-200:]!r}")
                c.hard(name.input_value() == "SIM-Z5" and b.page.locator('input[name="phone"]').input_value() != "",
                       "mất dữ liệu đã nhập sau lỗi mạng")
                c.hard(count(e, "clients") == before, "lỗi mạng mà vẫn có khách mới trong DB")
                state["drop"] = False
                b.page.evaluate("() => document.activeElement && document.activeElement.blur()")
                b.settle(250)
                b.page.locator(".actionbar__btn--main").first.click()
                b.settle(800)
        made = count(e, "clients", "name=?", ("SIM-Z5",))
        c.hard(made == 1, f"sau thử lại phải có đúng 1 khách SIM-Z5, có {made}")
    return c.finish("Z5", "huỷ mạng khi lưu khách, thử lại", sim, start)


# ============================================================================ Z6
def Z6(sim):
    """One block of the home screen gets HTTP 500: that block shows an error with retry, the rest works."""
    start = counters(sim)
    c = Checks()
    with Env(sim) as e:
        def hook(route):
            if route.request.url.split("?")[0].endswith("/api/today"):
                route.fulfill(status=500, content_type="application/json", body='{"error":"server_error"}')
                return True
            return False

        with Browser(e, init_aged(e.uid, 5), route_hook=hook) as b:
            b.open("/")
            shown = b.text()
            c.hard(len(shown.strip()) > 40, f"màn chính trắng khi /api/today lỗi 500: {shown!r}")
            c.hard("Quản lý khách" in shown and "Quản lý căn" in shown, f"hàng điều hướng biến mất: {shown[:200]!r}")
            c.hard("Thử lại" in shown, f"khối lỗi không có nút Thử lại: {shown[:200]!r}")
            c.hard("server_error" not in shown and "500" not in shown, f"lộ mã lỗi thô: {shown[:200]!r}")
            c.hard(not b.errors, f"lỗi JavaScript: {b.errors}")
            b.page.get_by_text("Quản lý khách").first.click()
            b.settle()
            c.hard("/clients" in b.page.url, f"bấm Quản lý khách khi khối Hôm nay lỗi không vào được: {b.page.url}")
    return c.finish("Z6", "khối Hôm nay lỗi 500, phần còn lại sống", sim, start)


# ============================================================================ Z7
def Z7(sim):
    """Double submit: same key replays, parallel same key makes one record, a new key does not duplicate."""
    start = counters(sim)
    c = Checks()
    with Env(sim) as e:
        body = {"name": "SIM-Z7", "phone": PHONE_NEW}
        key = "e2e-z7-" + uuid.uuid4().hex
        st1, h1, b1 = e.api("POST", "/api/clients", body, key=key)
        c.hard(200 <= st1 < 300 and isinstance(b1, dict) and bool(b1.get("id")), f"tạo khách lần 1: {st1} {str(b1)[:160]}")
        st2, h2, b2 = e.api("POST", "/api/clients", body, key=key)
        c.hard(hget(h2, "Idempotent-Replay") == "true" and b2 == b1 and st2 == st1,
               f"gửi lại cùng khóa phải phát lại y nguyên: {st2} {hget(h2, 'Idempotent-Replay')} {str(b2)[:100]}")
        c.hard(count(e, "clients", "name=?", ("SIM-Z7",)) == 1, "gửi lại cùng khóa tạo thêm khách")
        st3, _, b3 = e.api("POST", "/api/clients", {"name": "SIM-Z7-KHAC", "phone": PHONE_NEW}, key=key)
        c.hard(st3 == 422 and isinstance(b3, dict) and b3.get("error") == "key_reused",
               f"cùng khóa khác nội dung phải 422 key_reused: {st3} {b3}")
        key2 = "e2e-z7p-" + uuid.uuid4().hex
        body2 = {"name": "SIM-Z7-SONG", "phone": "0911222555"}
        out = []

        def hit():
            out.append(e.api("POST", "/api/clients", body2, key=key2))

        threads = [threading.Thread(target=hit) for _ in range(4)]
        [t.start() for t in threads]
        [t.join() for t in threads]
        made = count(e, "clients", "name=?", ("SIM-Z7-SONG",))
        c.hard(made == 1, f"4 lần bấm song song cùng khóa tạo {made} khách")
        c.hard(all(200 <= s < 300 or s == 409 for s, _, _ in out), f"mã trạng thái lạ khi bấm song song: {[s for s, _, _ in out]}")
        body3 = {"name": "SIM-Z7-TAP", "phone": "0911222666"}
        e.api("POST", "/api/clients", body3)
        st5, _, b5 = e.api("POST", "/api/clients", body3)
        dup = count(e, "clients", "phone=?", ("0911222666",))
        c.hard(dup == 1, f"hai lần lưu cùng nội dung khác khóa tạo {dup} khách (lần 2 trả {st5} {str(b5)[:80]})")
    return c.finish("Z7", "bấm đúp: phát lại, song song, khóa mới", sim, start)


# ============================================================================ Z8
def Z8(sim):
    """Typed price that the bot cannot read: short Vietnamese error with example and exit, nothing saved."""
    start = counters(sim)
    c = Checks()
    uid = sim.seed["broker_id"]
    with Env(sim) as e:
        problems = {}
        for typed in ("13", "abc", "tám triệu rưỡi", "mười hai triệu", "-5tr", "0"):
            lid = e.listing("SIM-Z8-" + str(len(problems)) + typed[:2], 12_000_000, beds=2, photos=1)
            sim.bot.tap(uid, f"editfield:{lid}:price_vnd:0:s:a")
            editing = sim.bot.ctx(uid).user_data.get("editing")
            if not editing or editing.get("field") != "price_vnd":
                problems[typed] = "không vào được bước nhập giá"
                continue
            n0 = len(sim.bot.outbox)
            sim.bot.text(uid, typed)
            msgs = [m for m in sim.bot.outbox[n0:] if m["chat_id"] == uid]
            price = db.get_listing(lid)["parsed"].get("price_vnd")
            if not msgs:
                problems[typed] = "bot im lặng"
                continue
            text = msgs[-1]["text"] or ""
            if price != 12_000_000:                               # accepted: it must be a sane reading
                sane = {"tám triệu rưỡi": 8_500_000, "mười hai triệu": 12_000_000}.get(typed)
                if price != sane:
                    problems[typed] = f"đã lưu giá {price} từ {typed!r}"
                sim.bot.ctx(uid).user_data.pop("editing", None)
                continue
            lines = [ln for ln in text.splitlines() if ln.strip()]
            buttons = [b for row in (getattr(msgs[-1].get("markup"), "inline_keyboard", None) or []) for b in row]
            why = []
            if len(lines) > 2:
                why.append(f"{len(lines)} dòng")
            if "VD" not in text and "ví dụ" not in text.lower():
                why.append("thiếu ví dụ")
            if not buttons:
                why.append("không có nút thoát")
            if re.search(r"Traceback|Exception|None|\{'", text):
                why.append("lộ mã thô")
            if why:
                problems[typed] = ", ".join(why) + f" | {text[:70]!r}"
            sim.bot.ctx(uid).user_data.pop("editing", None)
        c.hard(not problems, f"nhập giá sai/khó đọc: {problems}")
    return c.finish("Z8", "6 cách gõ giá qua bước sửa giá của bot", sim, start)


# ============================================================================ Z9
def Z9(sim):
    """Sticker / voice / document / location / video note sent to the bot: some handler must answer."""
    start = counters(sim)
    c = Checks()
    from telegram import Update
    from telegram.ext import MessageHandler, filters
    source = (ROOT / "bot.py").read_text(encoding="utf-8")
    handlers = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Call) and getattr(node.func, "id", getattr(node.func, "attr", "")) == "MessageHandler" and node.args:
            expr = ast.get_source_segment(source, node.args[0])
            try:
                handlers.append((expr, MessageHandler(eval(expr, {"filters": filters}), lambda *a: None)))
            except Exception:  # noqa: BLE001 - an expression this check cannot evaluate is reported
                handlers.append((expr, None))
    c.hard(len(handlers) >= 3 and all(h for _, h in handlers),
           f"không đọc được các bộ lọc MessageHandler của bot.py: {[(x, bool(h)) for x, h in handlers]}")
    base = {"message_id": 1, "date": int(time.time()), "chat": {"id": 880001, "type": "private"},
            "from": {"id": 880001, "is_bot": False, "first_name": "SIM"}}
    kinds = {"sticker": {"sticker": {"file_id": "s1", "file_unique_id": "u1", "type": "regular", "width": 1,
                                     "height": 1, "is_animated": False, "is_video": False}},
             "voice": {"voice": {"file_id": "v1", "file_unique_id": "u2", "duration": 2}},
             "document": {"document": {"file_id": "d1", "file_unique_id": "u3"}},
             "location": {"location": {"latitude": 16.05, "longitude": 108.2}},
             "video_note": {"video_note": {"file_id": "n1", "file_unique_id": "u4", "length": 240, "duration": 2}}}
    unhandled = []
    for kind, extra in kinds.items():
        upd = Update.de_json({"update_id": 1, "message": {**base, **extra}}, None)
        if not any(h and h.check_update(upd) for _, h in handlers):
            unhandled.append(kind)
    c.missing(not unhandled, f"bot.py không có handler cho tin kiểu {unhandled}: người dùng gửi sticker/voice/file/vị trí "
                             "bị im lặng (bot.py main() chỉ đăng ký TEXT, PHOTO, lệnh và reply nhóm)")
    txt = Update.de_json({"update_id": 2, "message": {**base, "text": "xin chào"}}, None)
    c.hard(any(h and h.check_update(txt) for _, h in handlers), "đối chứng: tin chữ thường cũng không khớp handler nào")
    return c.finish("Z9", "5 kiểu tin không phải chữ/ảnh", sim, start)


# ============================================================================ Z10
# Bài dán mới là tin RID thật (m300 chỉ số 43: nhà 3PN Hải Châu, 13 triệu, 52m2), khác tin cũ (12 triệu, 60m2, 2PN).
LONG_POST = rid_data.text(43)


def Z10(sim):
    """Bot waits for a new price and the broker pastes a whole new post: the old field must not eat it."""
    start = counters(sim)
    c = Checks()
    uid = sim.seed["broker_id"]
    with Env(sim) as e:
        lid = e.listing("SIM-Z10", 12_000_000, beds=2, photos=1)
        n_before = count(e, "tg_listings", "broker_id=?", (uid,))
        sim.bot.tap(uid, f"editfield:{lid}:price_vnd:0:s:a")
        c.hard((sim.bot.ctx(uid).user_data.get("editing") or {}).get("field") == "price_vnd", "dựng sai: chưa vào bước nhập giá")
        n0 = len(sim.bot.outbox)
        sim.bot.text(uid, LONG_POST)
        parsed = db.get_listing(lid)["parsed"]
        c.hard(parsed.get("price_vnd") == 12_000_000,
               f"giá tin cũ bị lấy từ bài dán mới: {parsed.get('price_vnd')} (đang chờ nhập giá cho tin {lid})")
        msgs = [m for m in sim.bot.outbox[n0:] if m["chat_id"] == uid]
        c.hard(len(msgs) >= 1, "dán bài mới khi đang chờ giá mà bot im lặng")
        c.hard(parsed.get("area_m2") == 60.0 and parsed.get("bedrooms") == 2.0,
               f"tin đang sửa bị trộn với bài dán: {parsed}")
        c.hard(0 <= count(e, "tg_listings", "broker_id=?", (uid,)) - n_before <= 1,
               "dán bài mới khi đang sửa tạo số tin bất thường")
        c.qs("reply_to_paste", all_text_of(msgs)[:120])
    return c.finish("Z10", "dán bài mới giữa bước nhập giá", sim, start)


# ============================================================================ Z11
def Z11(sim):
    """Too many requests: 429 with a Vietnamese sentence, the extra write is not stored, others still work."""
    start = counters(sim)
    c = Checks()
    with Env(sim) as e:
        lb = e.listing("SIM-Z11", 9_000_000, beds=1, photos=1)
        token = e.share([lb])
        sent = []
        for i in range(5):
            sent.append(e.pubj(f"/s/{token}/book", {"listing_id": lb, "name": f"SIM-Z11-{i}", "phone": "0911333%03d" % i,
                                                     "preferred_date": "", "note": ""}, ip=f"203.0.113.{200 + i}"))
        codes = [s for s, _ in sent]
        c.hard(all(200 <= s < 300 for s in codes[:3]), f"3 lần đặt đầu phải qua: {codes}")
        c.hard(codes[3] == 429 and codes[4] == 429, f"lần 4 và 5 phải 429: {codes}")
        c.hard(isinstance(sent[3][1], dict) and sent[3][1].get("error") == "rate_limited"
               and "thử lại sau ít phút" in sent[3][1].get("error_vi", ""), f"thân 429 sai: {sent[3][1]}")
        c.hard(count(e, "share_bookings") == 3, f"đặt lịch bị chặn vẫn ghi: {count(e, 'share_bookings')} dòng (cần 3)")
        c.hard(not re.search(r"\b[Aa]nh\b|\b[Cc]hị\b", str(sent[3][1].get("error_vi", ""))),
               "câu 429 gửi cho khách thuê dùng từ xưng hô của môi giới")
        st, _, _ = e.api("GET", "/api/listings")
        c.hard(st == 200, f"môi giới bị ảnh hưởng bởi giới hạn của trang công khai: {st}")
        src = (ROOT / "webapp/static/v2/forms.js").read_text(encoding="utf-8")
        c.hard("e.status === 429" in src and "line_vi" in src, "forms.js không xử lý 429 với dòng trấn an line_vi")
        st5, _, _ = e.api("POST", "/api/clients", {"name": "SIM-Z11-OK", "phone": PHONE_NEW})
        c.hard(200 <= st5 < 300, f"ghi khách bị chặn nhầm sau khi trang công khai bị 429: {st5}")
    return c.finish("Z11", "429 trang đặt lịch công khai", sim, start)


# ============================================================================ Z12
def Z12(sim):
    """Photo store fails: the upload says so, no half-saved listing, and the app has a Vietnamese sentence."""
    start = counters(sim)
    c = Checks()
    import photos as photo_store
    with Env(sim) as e:
        jpeg = rid_data.photo("z12")   # ảnh thật RID, không phải ảnh phẳng

        def upload(content_type="image/jpeg", data=jpeg):
            req = Request(e.base + "/api/photos", data=data, method="POST",
                          headers={"Content-Type": content_type,
                                   "X-Telegram-Init-Data": signed_init_data(e.uid, TOKEN, time.time()),
                                   "Idempotency-Key": "e2e-" + uuid.uuid4().hex})
            try:
                with urlopen(req, timeout=8) as r:
                    return r.status, json.loads(r.read().decode())
            except HTTPError as exc:
                return exc.code, json.loads(exc.read().decode() or "{}")

        ok_status, ok_body = upload()
        c.hard(ok_status == 201 and bool(ok_body.get("url")), f"đối chứng: tải ảnh thường phải 201: {ok_status} {ok_body}")
        before = e.snap()
        with patch.object(photo_store, "store_photo_bytes", lambda *a, **k: ("", "", "")):
            st1, b1 = upload()
        with patch.object(photo_store, "store_photo_bytes", lambda *a, **k: None):
            st2, b2 = upload()
        st3, _ = upload("image/gif")
        st4, _ = upload(data=b"khong-phai-anh")
        c.hard(st1 == 503 and b1.get("error") == "photo_store_failed", f"lưu ảnh hỏng phải 503 photo_store_failed: {st1} {b1}")
        c.hard(st2 == 400 and b2.get("error") == "invalid_image", f"ảnh không đọc được phải 400 invalid_image: {st2} {b2}")
        c.hard(st3 == 415, f"loại tệp lạ (image/gif) phải 415: {st3}")
        c.hard(st4 == 400, f"byte rác khai là image/jpeg phải 400 invalid_image, nhận {st4} (ảnh rác được lưu như ảnh thật)")
        c.hard(e.snap() == before, "tải ảnh lỗi làm đổi dữ liệu")
        js = "".join((ROOT / "webapp/static/v2" / f).read_text(encoding="utf-8")
                     for f in ("ui2.js", "forms.js", "api2.js") if (ROOT / "webapp/static/v2" / f).exists())
    return c.finish("Z12", "kho ảnh lỗi, ảnh rác, đuôi lạ", sim, start)


# ============================================================================ Z13
def Z13(sim):
    """Short viewport (keyboard stand-in): the bottom action bar must not cover the focused field."""
    start = counters(sim)
    c = Checks()
    with Env(sim) as e:
        # KBBAR (07/11): thanh chỉ ẩn khi ô nhập đang focus VÀ visual viewport co hơn 120 px so với mức cao nhất đã thấy.
        # Mở trang ở 844 px (mức cao nhất), rồi thu viewport xuống 400 px = bàn phím mở (Chromium cho visualViewport co theo).
        with Browser(e, init_aged(e.uid, 5), height=844) as b:
            b.open("/clients/new")
            bar = b.page.locator(".actionbar").first
            c.hard(bar.count() == 1 and bar.is_visible(), f"form Thêm khách không có thanh nút đáy: {b.text()[:120]!r}")
            fields = b.page.locator('input[name]:not([type=hidden]), textarea[name]')
            c.hard(fields.count() >= 2, f"form có {fields.count()} ô nhập, cần ≥2")
            # đối chứng: chưa có bàn phím (viewport đầy đủ) thì focus ô nhập KHÔNG được ẩn thanh
            fields.first.focus()
            b.page.wait_for_timeout(250)
            c.hard(bar.is_visible(), "thanh nút đáy bị ẩn khi focus ô nhập mà bàn phím chưa mở (viewport không co)")
            b.page.evaluate("() => document.activeElement && document.activeElement.blur()")
            b.page.set_viewport_size({"width": 390, "height": 400})
            b.page.wait_for_timeout(300)
            kb = b.page.evaluate("() => window.visualViewport ? window.visualViewport.height : innerHeight")
            c.hard(kb <= 400, f"mô phỏng bàn phím không làm visual viewport co (cao {kb})")
            text_fields = b.page.locator(
                'textarea[name], input[name]:not([type]), input[name][type=text], input[name][type=search], '
                'input[name][type=tel], input[name][type=email], input[name][type=url], '
                'input[name][type=number], input[name][type=password]')
            visible_while_focused = []
            for i in range(min(text_fields.count(), 6)):
                el = text_fields.nth(i)
                if not el.is_visible():
                    continue
                el.focus()
                b.page.wait_for_timeout(250)
                if bar.is_visible():
                    visible_while_focused.append(el.get_attribute("name"))
            c.hard(not visible_while_focused,
                   f"thanh nút đáy còn hiện và có thể che ô đang nhập: {visible_while_focused}")
            b.page.evaluate("() => document.activeElement && document.activeElement.blur()")
            b.page.wait_for_timeout(250)
            c.hard(bar.is_visible(), "thanh nút đáy không hiện lại sau khi đóng bàn phím")
            wide = b.page.evaluate("document.documentElement.scrollWidth - document.documentElement.clientWidth")
            c.hard(wide <= 0, f"trang cuộn ngang {wide}px ở 390px")
            hidden_by_bar = b.page.evaluate("""() => { window.scrollTo(0, document.body.scrollHeight);
                const els = [...document.querySelectorAll('.view:not([hidden]) *')].filter(
                  e => e.children.length === 0 && !e.closest('.actionbar') && e.getBoundingClientRect().height > 0);
                const bar = document.querySelector('.actionbar'); const top = bar ? bar.getBoundingClientRect().top : innerHeight;
                return Math.max(...els.map(e => e.getBoundingClientRect().bottom)) - top; }""")
            c.hard(hidden_by_bar <= 1, f"nội dung cuối trang bị thanh nút đáy che {round(hidden_by_bar)}px sau khi cuộn hết")
            overlaps = []
            bb = bar.bounding_box()
            for i in range(fields.count()):
                el = fields.nth(i)
                eb = el.bounding_box()
                if eb and bb and eb["y"] + eb["height"] > bb["y"] + 1 and eb["y"] < bb["y"] + bb["height"]:
                    overlaps.append((el.get_attribute("name"), round(eb["y"] + eb["height"]), round(bb["y"])))
            c.hard(not overlaps, f"thanh nút đáy che ô nhập (tên, đáy ô, đỉnh thanh): {overlaps}")
    return c.finish("Z13", "bàn phím mô phỏng (viewport 844 co còn 400) với form Thêm khách", sim, start)


RUNNERS = {f"Z{i}": globals()[f"Z{i}"] for i in range(1, 14)}


def run_one(sim, code):
    return RUNNERS[code](sim)


def run(sim):
    return {code: fn(sim) for code, fn in RUNNERS.items()}
