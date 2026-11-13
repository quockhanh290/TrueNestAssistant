"""Phần B: phủ tính năng cho một gói (free | premium | trial). Dùng bot giả, máy chủ mini app thật, Chromium thật."""
import asyncio
import importlib
import json
import os
import re
import sys
import time
import traceback

import common
import part_a

TREE = None
UID = {"free": 551001, "premium": 551002, "trial": 551003}


# ---------------------------------------------------------------- kiểm kê tĩnh
def inventory(tree):
    inv = {"commands": [], "callbacks": [], "routes": []}
    src = open(os.path.join(tree, "bot.py"), encoding="utf-8").read()
    for m in re.finditer(r'CommandHandler\("(\w+)",\s*([\w.]+)\)', src):
        inv["commands"].append((m.group(1), m.group(2)))
    a = src.index("async def on_callback")
    seg = src[a:a + 30000]
    pre = set()
    for m in re.finditer(r'startswith\(\(?"([^"]+)"|data == "([^"]+)"', seg):
        pre.add(m.group(1) or m.group(2))
    inv["callbacks"] = sorted(pre)
    vdir = os.path.join(tree, "webapp", "static", "v2")
    for fn in sorted(os.listdir(vdir)):
        if fn.endswith(".js"):
            for m in re.finditer(r"App\.route\('([^']+)'", open(os.path.join(vdir, fn), encoding="utf-8").read()):
                inv["routes"].append(m.group(1))
    return inv


def resolve(dotted):
    mod, _, fn = dotted.rpartition(".")
    m = importlib.import_module(mod or "bot")
    return getattr(m, fn)


# ---------------------------------------------------------------- tiện ích
class Recorder:
    def __init__(self):
        self.rows = []

    def add(self, kind, name, status, detail="", error=""):
        self.rows.append({"kind": kind, "name": name, "status": status, "detail": common.tidy(detail, 160),
                          "error": common.tidy(error, 200)})

    def step(self, kind, name, fn):
        try:
            res = fn()
            if isinstance(res, tuple):
                self.add(kind, name, *res)
            else:
                self.add(kind, name, "đã đi", res or "")
        except Exception as exc:
            self.add(kind, name, "lỗi", error=repr(exc) + " @ " + traceback.format_exc().splitlines()[-3].strip())


def api_state(st, body):
    d = common.tidy(json.dumps(body, ensure_ascii=False) if not isinstance(body, str) else body, 150)
    if 200 <= st < 300:
        return "đã đi", f"{st} {d}"
    if st in (402, 403) and isinstance(body, dict) and body.get("error") == "tier_required":
        return "chặn theo gói", f"{st} tier_required cần {body.get('required_tier')}"
    return "lỗi", f"{st} {d}"


def setup_broker(tier, uid):
    import db
    db.get_or_create_broker(uid, f"sim-{uid}", f"Sim {uid}")
    db.update_broker(uid, tier="premium" if tier == "premium" else "free", pronoun="anh")
    db.set_broker_phone(uid, "0905123456")
    if tier == "trial":
        r = db.gate.start_personal_trial(uid)
        return f"start_personal_trial -> {r}"
    return ""


# ---------------------------------------------------------------- bot
def bot_part(tier, rec, web, state):
    import db
    import bot as botmod
    from scripts.e2e.scenarios.q import Rig
    inv = state["inv"]
    sim = common.new_sim()
    uid = UID[tier]
    rig = Rig(sim, uid)
    state["setup"] = setup_broker(tier, uid)
    b = rig.bot
    with b.session():
        rig.watch_loop()

        def say(since):
            return " | ".join(common.tidy(m.get("text", ""), 60) for m in b.outbox[since:][:2])

        # nhập một căn qua bot rồi trả lời hết câu hỏi (đường lõi)
        def seed_listing():
            part_a.feed(rig, "hand", state["corpus"][13])
            rig.save()
            part_a.answer_all(rig, web, state["codes"])
            rows = [r for r in rig.ls() if r.get("status") == "submitted"]
            state["lid"] = rows[0]["id"] if rows else (rig.ls()[0]["id"] if rig.ls() else None)
            return f"căn {state['lid']} status={rig.ls()[0].get('status') if rig.ls() else None}"
        rec.step("bot", "Thêm căn (dán chữ+ảnh, trả lời câu hỏi)", seed_listing)
        if state.get("lid"):
            try:
                state["cid"] = db.create_client(uid, name="Lan", phone="0901111111", status="new", requirements_raw="2PN Hải Châu dưới 15tr",
                                                requirements={"bedrooms": 2.0, "district": "Hải Châu", "max_price": 15000000.0})
            except Exception as exc:
                rec.add("bot", "tạo khách mẫu (db)", "lỗi", error=repr(exc))
    return rig


# ---------------------------------------------------------------- web API
def web_part(tier, rec, web, state):
    import db
    uid = UID[tier]
    lid = state.get("lid")
    cid = state.get("cid")
    state["tier_at_web"] = db.gate.effective_tier(uid)
    W = lambda m, p, body=None: web.call(m, p, body, uid)

    def api(kind, name, m, p, body=None, keep=None):
        def go():
            st, bd = W(m, p, body)
            if keep and 200 <= st < 300 and isinstance(bd, dict):
                state[keep[0]] = keep[1](bd)
            return api_state(st, bd)
        rec.step(kind, name, go)

    # nền: thêm 2 căn mẫu bằng db để có dữ liệu cho trang
    for i, (pr, d) in enumerate(((9000000.0, "Sơn Trà"), (12000000.0, "Hải Châu"))):
        try:
            x = db.create_listing(uid, status="submitted", photo_file_ids=[f"ph-seed{i}"], raw_text=f"Cho thue can ho toa SEED{i} lien he 0911222333",
                                  parsed={"district": d, "bedrooms": 2.0, "price_vnd": pr, "building_name": f"SEED{i}", "area_m2": 60.0,
                                          "furnishing": "full", "primary_phone": "0911222333"}, missing_fields=[])
            state.setdefault("seed_ids", []).append(x if isinstance(x, str) else (x or {}).get("id"))
        except Exception as exc:
            rec.add("web API", "căn mẫu db", "lỗi", error=repr(exc))
    if not lid and state.get("seed_ids"):
        lid = state["lid"] = state["seed_ids"][0]
    if not cid:
        cid = state["cid"] = db.create_client(uid, name="Lan", phone="0901111111", status="new", requirements_raw="2PN Hải Châu",
                                              requirements={"bedrooms": 2.0, "district": "Hải Châu", "max_price": 15000000.0})
    seeds = [x for x in state.get("seed_ids", []) if x]

    api("web API", "GET hôm nay", "GET", "/api/today")
    api("web API", "GET danh sách căn", "GET", "/api/listings?limit=50")
    api("web API", "GET chi tiết căn", "GET", f"/api/listing/{lid}")
    api("web API", "GET mã trường (listing-codes)", "GET", "/api/listing-codes")
    api("web API", "GET tuỳ chọn khu vực", "GET", "/api/area-options")
    def up():
        st, bd = web.upload(uid)
        state["photo_url"] = (bd.get("url") if isinstance(bd, dict) else None)
        return api_state(st, bd)
    rec.step("web API", "THÊM ẢNH qua web (POST /api/photos, PNG 1x1)", up)
    api("web API", "THÊM căn (POST /api/listings)", "POST", "/api/listings",
        {"fields": {"photo_add_urls": [state.get("photo_url")],"price_vnd": 9500000, "district": "Sơn Trà", "bedrooms": 2, "bathrooms": 2, "property_type": "apartment",
                    "furnishing": "full", "available_from": "2026-11-20", "min_lease_months": 6, "deposit_months": 1,
                    "pet_policy": "allowed", "area_m2": 70, "primary_phone": "0905123456", "building_name": "ADDED"}},
        keep=("new_lid", lambda b: b.get("id")))
    nl = state.get("new_lid")
    if nl:
        api("web API", "SỬA căn (PUT giá)", "PUT", f"/api/listing/{nl}", {"fields": {"price_vnd": 10500000}})
        api("web API", "đổi trạng thái → đã thuê", "PUT", f"/api/listing/{nl}/status", {"status": "rented"})
        api("web API", "làm mới tin (refresh available)", "POST", f"/api/listing/{nl}/refresh", {"status": "available"})
        api("web API", "GET bài đăng của căn", "GET", f"/api/post/{nl}?lang=vi")
        api("web API", "GET khách hợp với căn", "GET", f"/api/listing/{nl}/clients")
        api("web API", "XOÁ căn (status=deleted)", "PUT", f"/api/listing/{nl}/status", {"status": "deleted"})
    else:
        rec.add("web API", "SỬA/trạng thái/xoá căn", "chưa đi", "không tạo được căn mới ở bước trên")
    api("web API", "THÊM khách", "POST", "/api/clients", {"name": "Minh", "phone": "0902222222", "budget_max": 12000000, "bedrooms": 2,
                                                       "district": "Sơn Trà", "urgency": "normal"}, keep=("cid2", lambda b: b.get("id")))
    api("web API", "GET danh sách khách", "GET", "/api/clients")
    api("web API", "GET chi tiết khách", "GET", f"/api/client/{cid}")
    api("web API", "SỬA khách", "PUT", f"/api/client/{cid}", {"fields": {"budget_max": 14000000}})
    api("web API", "ghi chú khách", "POST", f"/api/client/{cid}/notes", {"note": "gọi lại chiều"})
    api("web API", "GET căn hợp với khách", "GET", f"/api/client/{cid}/matches")
    api("web API", "ĐẶT lịch xem", "POST", "/api/viewings", {"client_id": cid, "listing_ids": [lid], "date": "2026-11-20", "time": "10:00"},
        keep=("vid", lambda b: b.get("id")))
    api("web API", "GET lịch xem", "GET", "/api/viewings?scope=all")
    api("web API", "GHI hoa hồng (deal)", "POST", "/api/deals", {"client_id": cid, "listing_id": lid, "commission_amount": 5000000},
        keep=("did", lambda b: b.get("id")))
    api("web API", "GET deal", "GET", "/api/deals")
    if state.get("did"):
        api("web API", "SỬA deal", "PUT", f"/api/deal/{state['did']}", {"commission_amount": 6000000})
    api("web API", "xem trước gửi khách", "POST", "/api/send/preview", {"client_id": cid, "listing_ids": seeds[:2] or [lid], "lang": "vi"})
    api("web API", "GỬI khách → tạo trang chia sẻ", "POST", "/api/share", {"client_id": cid, "listing_ids": seeds[:2] or [lid], "lang": "vi"})

    def share_token():
        st, bd = W("GET", "/api/shares")
        toks = [s.get("token") for s in (bd.get("shares") or [])] if isinstance(bd, dict) else []
        state["token"] = toks[0] if toks else None
        return api_state(st, bd)
    rec.step("web API", "GET trang đã chia sẻ", share_token)
    tok = state.get("token")
    if tok:
        def pub_get():
            st, bd = web.call("GET", f"/s/{tok}", None, uid, public=True)
            return ("đã đi" if st == 200 else "lỗi"), f"{st} {len(bd) if isinstance(bd, str) else bd} byte; có giá={'đ' in str(bd) or 'VND' in str(bd)}"
        rec.step("trang khách /s/", "mở trang chia sẻ công khai", pub_get)

        def pub_other_lang():
            out = []
            for lg in ("en", "ko", "zh", "ru"):
                st, bd = web.call("GET", f"/s/{tok}?lang={lg}", None, uid, public=True)
                out.append(f"{lg}:{st}")
            return ("đã đi" if all(x.endswith("200") for x in out) else "lỗi"), " ".join(out)
        rec.step("trang khách /s/", "đổi 4 ngôn ngữ", pub_other_lang)

        def pub_book():
            st, bd = web.call("POST", f"/s/{tok}/book", {"listing_id": (seeds[0] if seeds else lid), "name": "Khách A", "phone": "0903333333",
                                                           "preferred_date": "2026-11-21", "note": "xem chiều"}, uid, public=True)
            return api_state(st, bd)
        rec.step("trang khách /s/", "khách đặt lịch xem trên trang", pub_book)

        def pub_report():
            st, bd = web.call("POST", f"/s/{tok}/report", {"listing_id": (seeds[0] if seeds else lid), "reason": "da_thue", "note": "đã thuê rồi"}, uid, public=True)
            return api_state(st, bd)
        rec.step("trang khách /s/", "khách báo tin sai", pub_report)
        api("web API", "GET đặt lịch từ trang chia sẻ", "GET", "/api/share-bookings")
    api("web API", "GET hồ sơ", "GET", "/api/profile")
    api("web API", "SỬA hồ sơ", "PUT", "/api/profile", {"fields": {"zalo": "0905123456"}})
    api("web API", "GET gói (premium/status)", "GET", "/api/premium/status")
    api("web API", "GET giới thiệu", "GET", "/api/referral")
    api("web API", "GET tuỳ chọn thông báo", "GET", "/api/notify/prefs")
    api("web API", "GET mẫu tin nhắn", "GET", "/api/templates")
    api("web API", "THÊM mẫu tin", "POST", "/api/templates", {"name": "Mẫu thử", "content": "Chào {client_name}! Em gửi anh/chị vài căn hợp nhu cầu."},
        keep=("tid", lambda b: (b.get("item") or {}).get("id")))
    api("web API", "GET cài đặt bài đăng", "GET", "/api/post-settings")
    api("web API", "GET tin lưu (posts)", "GET", "/api/posts")
    api("web API", "GET liên kết môi giới (xbroker)", "GET", "/api/xbroker")


def crawl_part(tier, rec, web, state, rig):
    import bot as botmod
    inv = state["inv"]
    uid = UID[tier]
    b = rig.bot
    import db
    state["tier_before_crawl"] = db.gate.effective_tier(uid) if hasattr(db, "gate") else None
    with b.session():
        rig.watch_loop()

        def say(since):
            return " | ".join(common.tidy(m.get("text", ""), 60) for m in b.outbox[since:][:2])
        # lệnh
        seen_btn = {}
        queue = []

        def collect(since):
            for m in b.outbox[since:]:
                for row in getattr(m.get("markup"), "inline_keyboard", None) or []:
                    for x in row:
                        if x.callback_data:
                            seen_btn.setdefault(x.callback_data, x.text)
                            queue.append(x.callback_data)
                        elif getattr(x, "web_app", None):
                            state["webapp_buttons"].setdefault(x.text, x.web_app.url)

        state.setdefault("webapp_buttons", {})
        for name, handler in inv["commands"]:
            def run_cmd(name=name, handler=handler):
                fn = resolve(handler)
                since = len(b.outbox)
                upd = b.update(uid, "/" + name)
                ctx = b.ctx(uid)
                ctx.args = []
                b.run(asyncio.wait_for(fn(upd, ctx), 25))
                collect(since)
                n = len(b.outbox) - since
                return ("đã đi" if n else "đã đi (không phản hồi)"), f"{n} tin: {say(since)}"
            rec.step("lệnh bot", "/" + name, run_cmd)

        # nút: duyệt rộng, mỗi tiền tố tối đa 3 callback khác nhau
        per_prefix, tapped, n_taps = {}, set(), 0
        covered_prefix = set()
        while queue and n_taps < 260:
            data = queue.pop(0)
            if data in tapped:
                continue
            pref = data.split(":")[0] + ":" + (data.split(":")[1] if data.count(":") else "")
            if per_prefix.get(pref, 0) >= 3:
                continue
            per_prefix[pref] = per_prefix.get(pref, 0) + 1
            tapped.add(data)
            n_taps += 1
            since = len(b.outbox)
            try:
                b.run(asyncio.wait_for(botmod.on_callback(b.callback(uid, data), b.ctx(uid)), 25))
                n = len(b.outbox) - since
                collect(since)
                rec.add("nút bot", f"{data[:60]} [{seen_btn.get(data, '')[:25]}]", "đã đi" if n else "đã đi (không phản hồi)",
                        f"{n} tin: {say(since)}")
                covered_prefix.add(data)
            except Exception as exc:
                rec.add("nút bot", f"{data[:60]} [{seen_btn.get(data, '')[:25]}]", "lỗi", error=repr(exc)[:200])
        state["bot_taps"] = n_taps



    state["tier_after_crawl"] = db.gate.effective_tier(uid)


def late_web(tier, rec, web, state):
    uid = UID[tier]
    for name, p, body in (("xin nâng gói (premium/request)", "/api/premium/request", {"tier": "premium"}),
                          ("bắt đầu thử cá nhân (premium/trial)", "/api/premium/trial", {})):
        def go(p=p, body=body):
            st, bd = web.call("POST", p, body, uid)
            return api_state(st, bd)
        rec.step("web API", name, go)


# ---------------------------------------------------------------- Chromium
def browser_part(tier, rec, web, state):
    sys.path.insert(0, os.path.join(TREE, "tests", "acceptance", "multi"))
    import mt_harness as mh
    uid = UID[tier]
    mini = mh.Mini(None, uid)
    errs, apifail = [], []
    mini.page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)[:120]))
    mini.page.on("console", lambda m: errs.append("console: " + m.text[:120]) if m.type == "error" and "ERR_FAILED" not in m.text and "status of 4" not in m.text else None)
    mini.page.on("response", lambda r: apifail.append(f"{r.status} {r.url.split('?')[0].replace(mini.base, '')}") if r.status >= 400 and "/api/" in r.url else None)
    fill = {":id": state.get("lid"), ":key": "greet", ":id#c": state.get("cid"), ":id#d": state.get("did"), ":id#t": state.get("tid")}
    routes = state["inv"]["routes"]
    try:
        for route in routes:
            path = route
            kind = "listing"
            if route.startswith("/clients/:id"):
                value = state.get("cid")
            elif route.startswith("/deals/:id"):
                value = state.get("did")
            elif route.startswith("/tools/templates/:id"):
                value = state.get("tid")
            elif route.startswith("/tools/templates/:key"):
                value = "greet"
            elif route.startswith("/xbroker/:id"):
                value = None
            else:
                value = state.get("lid")
            if ":id" in route or ":key" in route:
                if value is None:
                    rec.add("trang mini app", route, "chưa đi", "thiếu dữ liệu mẫu để điền tham số (không có yêu cầu liên môi giới / deal / mẫu tuỳ chỉnh)" if value is None else "")
                    continue
                path = route.replace(":id", str(value)).replace(":key", str(value))
            errs.clear(); apifail.clear()
            try:
                mini.open(path)
                mini.page.wait_for_timeout(300)
                txt = common.tidy(mini.text(), 110) if mini.has("") or True else ""
                low = txt.lower()
                bad = [e for e in errs if "pageerror" in e or "console" in e]
                tierfail = [a for a in apifail if a.startswith("403")]
                if bad:
                    st = "lỗi"
                elif apifail and not tierfail:
                    st = "lỗi"
                elif tierfail or "nâng cấp" in low or "gói" in low and "premium" in low and "cần" in low:
                    st = "đã đi (có chặn gói)"
                elif "phiên đã hết hạn" in low or "không tải được" in low:
                    st = "lỗi"
                else:
                    st = "đã đi"
                rec.add("trang mini app", route, st, f"→{mini.path()} «{txt}»", error="; ".join((bad + apifail)[:3]))
            except Exception as exc:
                rec.add("trang mini app", route, "lỗi", error=repr(exc)[:200])

        # thao tác thật trong Chromium
        def flow(name, fn):
            def go():
                errs.clear(); apifail.clear()
                d = fn()
                return ("lỗi" if apifail and not all(a.startswith("403") for a in apifail) else "đã đi"), (d or "") + (" | API: " + "; ".join(apifail[:2]) if apifail else "")
            rec.step("thao tác Chromium", name, go)

        def tap_card():
            mini.open("/listings")
            mini.page.wait_for_timeout(300)
            loc = mini.page.locator(mh.VIEW + " a[href*='/listings/tg']")
            n = loc.count()
            if n == 0:
                raise AssertionError("danh sách căn không có thẻ nào để bấm")
            loc.first.click(); mini.settle()
            return f"{n} thẻ; bấm thẻ đầu → {mini.path()}"
        flow("danh sách căn → mở chi tiết", tap_card)

        def board_send():
            ids = [x for x in state.get("seed_ids", []) if x][:2]
            mini.open("/listings")
            mini.board_select(ids)
            mini.press_main("board → chọn khách")
            mini.choose_client(state["cid"])
            mini.press_main("chọn khách → xem lại")
            on = mini.path()
            mini.press_main("xem lại → gửi")
            return f"đi hết 3 chạm; trang xem lại {on}; chữ trao ra={len(mini.handed())} đoạn, {len(mini.shares)} share API"
        flow("chọn nhiều căn → chọn khách → xem lại → gửi", board_send)

        def add_client_form():
            mini.open("/clients/new")
            mini.page.wait_for_timeout(800)
            inputs = mini.page.locator(mh.VIEW + " input[type=text], " + mh.VIEW + " input[type=tel], " + mh.VIEW + " input:not([type])")
            n = inputs.count()
            if n < 2:
                raise AssertionError(f"form khách mới chỉ có {n} ô nhập")
            inputs.nth(0).fill("Khách Chromium"); inputs.nth(1).fill("0904444444")
            mini.page.evaluate("document.activeElement && document.activeElement.blur()"); mini.page.wait_for_timeout(300)
            try:
                mini.press_main("lưu khách")
            except AssertionError:
                btns = mini.page.eval_on_selector_all("button", "els=>els.map(e=>(e.innerText||'').trim().slice(0,20)).filter(Boolean).slice(0,12)")
                raise AssertionError("không thấy nút đáy chính; các nút trên trang: " + str(btns))
            st, bd = web.call("GET", "/api/clients", None, uid)
            names = [c.get("name") for c in (bd.get("clients") or [])] if isinstance(bd, dict) else []
            if "Khách Chromium" not in names:
                raise AssertionError(f"đã bấm lưu nhưng khách không có trong DB (còn {len(names)} khách); trang={mini.path()}; toast={mini.toast()!r}")
            return f"{n} ô nhập; khách đã vào DB; sau lưu → {mini.path()}"
        flow("form THÊM khách → lưu", add_client_form)

        def edit_listing_form():
            mini.open(f"/listings/{state['seed_ids'][0]}/edit")
            mini.page.wait_for_timeout(800)
            n = mini.page.locator(mh.VIEW + " input, " + mh.VIEW + " select, " + mh.VIEW + " textarea").count()
            price = mini.page.locator(mh.VIEW + " input[name=price_vnd], " + mh.VIEW + " input[inputmode=numeric]").first
            price.fill("9900000")
            mini.page.evaluate("document.activeElement && document.activeElement.blur()"); mini.page.wait_for_timeout(300)
            mini.press_main("lưu sửa căn")
            st, bd = web.call("GET", f"/api/listing/{state['seed_ids'][0]}", None, uid)
            price = (bd or {}).get("price_vnd") if isinstance(bd, dict) else None
            if price != 9900000:
                raise AssertionError(f"đã bấm lưu nhưng giá trong DB là {price}, không phải 9900000; toast={mini.toast()!r}")
            return f"{n} ô; giá mới đã vào DB; sau lưu → {mini.path()}"
        flow("form SỬA căn → lưu", edit_listing_form)

        def new_listing_form():
            mini.open("/listings/new")
            n = mini.page.locator(mh.VIEW + " input, " + mh.VIEW + " select, " + mh.VIEW + " textarea").count()
            mb = mini.main_button()
            return f"{n} ô nhập; nút đáy={mb}"
        flow("form THÊM căn (mở, đếm ô)", new_listing_form)

        if state.get("token"):
            def open_share():
                mini.page.goto(mini.base + f"/s/{state['token']}", wait_until="networkidle")
                t = common.tidy(mini.page.locator("body").inner_text(), 100)
                return f"«{t}»"
            flow("mở trang chia sẻ /s/ trong Chromium", open_share)
    finally:
        mini.close()


# ---------------------------------------------------------------- chính
def main(tree, tier, outpath):
    global TREE
    TREE = tree
    rec = Recorder()
    state = {"inv": inventory(tree), "corpus": {c["n"]: c["text"] for c in common.load_corpus()},
             "codes": {}}
    import listing_codes
    state["codes"] = {k: list(listing_codes.codes(k)) for k in ("pet_policy", "property_type", "furnishing")}
    web = common.Web()
    t0 = time.perf_counter()
    rig = None
    try:
        rig = bot_part(tier, rec, web, state)
    except Exception as exc:
        rec.add("bot", "(cả phần bot)", "lỗi", error=repr(exc) + " " + traceback.format_exc().splitlines()[-3])
    try:
        web_part(tier, rec, web, state)
    except Exception as exc:
        rec.add("web API", "(cả phần web)", "lỗi", error=repr(exc) + " " + traceback.format_exc().splitlines()[-3])
    try:
        browser_part(tier, rec, web, state)
    except Exception as exc:
        rec.add("trang mini app", "(cả phần Chromium)", "lỗi", error=repr(exc) + " " + traceback.format_exc().splitlines()[-3])
    try:
        if rig is not None:
            crawl_part(tier, rec, web, state, rig)
    except Exception as exc:
        rec.add("bot", "(cả phần duyệt lệnh/nút)", "lỗi", error=repr(exc) + " " + traceback.format_exc().splitlines()[-3])
    try:
        late_web(tier, rec, web, state)
    except Exception as exc:
        rec.add("web API", "(bước nâng gói)", "lỗi", error=repr(exc))
    web.close()
    inv = state["inv"]
    json.dump({"tier": tier, "tier_before_crawl": state.get("tier_before_crawl"), "tier_after_crawl": state.get("tier_after_crawl"), "tier_at_web": state.get("tier_at_web"), "rows": rec.rows, "setup": state.get("setup"), "bot_taps": state.get("bot_taps"),
               "inventory": {"commands": inv["commands"], "callback_prefixes": inv["callbacks"], "routes": inv["routes"]},
               "webapp_buttons": state.get("webapp_buttons", {}), "seconds": round(time.perf_counter() - t0, 1)},
              open(outpath, "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print("B", tier, len(rec.rows), "dòng")


if __name__ == "__main__":
    tree = common.boot(sys.argv[1])
    main(tree, sys.argv[3], sys.argv[2])
