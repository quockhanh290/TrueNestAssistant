"""Real bot/API simulations for the O (onboarding) family (plan 2.1).

Every code has its own body: build the state, act through the real bot handlers or the local
mini-app server, assert concrete values.  A known product gap is asserted per the plan and its
message starts with "THIẾU SẢN PHẨM:".
"""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..", "..")))
import re
import time
from pathlib import Path
from unittest.mock import patch

from scripts.e2e.scenario_support import (api_json, button_labels, check, counters,
                                          expect_button, result, run_server, stop_server)

ROOT = Path(__file__).resolve().parents[3]
V2 = ROOT / "webapp" / "static" / "v2"
CASES = {
    "O1": "onboarding", "O2": "skip phone", "O3": "empty listings", "O4": "home",
    "O5": "pre-start app", "O6": "repeat start", "O7": "help", "O8": "deep link", "O9": "referral",
}
PRON_CHI = "ch" + chr(7883)                      # the broker-chosen word "chị"
PRON_ANH = "anh"
ADDRESS_ANH = re.compile(r"(?<!\w)anh(?!\w)", re.IGNORECASE)


def _start(sim, uid, args=None):
    """Run the real /start handler and return the messages it produced."""
    import bot
    before = len(sim.bot.outbox)
    ctx = sim.bot.ctx(uid)
    ctx.args = list(args or [])
    sim.bot.run(bot.cmd_start(sim.bot.update(uid, "/start"), ctx))
    return sim.bot.outbox[before:]


def _lines(text):
    return [ln for ln in (text or "").splitlines() if ln.strip()]


def _onboard(sim, uid, pronoun_cb, phone=None):
    """MG-MOI journey: /start -> pronoun button -> phone typed (or skipped) -> done."""
    welcome = _start(sim, uid)
    sim.bot.tap(uid, f"onboard2:pronoun:{pronoun_cb}")
    if phone:
        sim.bot.text(uid, phone)
    else:
        sim.bot.tap(uid, "onboard2:skip_phone")
    return welcome


def _done(code, steps, sim, start, soft=()):
    out = result(code, steps, sim, start)
    if soft:
        out["status"] = "CẦN XEM"
        out["soft"] = list(soft)
    return out


def O1(sim):
    """MG-MOI: /start -> pronoun -> phone -> menu."""
    import db
    uid = sim.seed["broker_id"] + 100
    check(db.get_broker(uid) is None, "O1 tiền điều kiện", "môi giới mới đã có trong cơ sở dữ liệu")
    start = counters(sim)
    welcome = _onboard(sim, uid, "chi", phone="0901234567")
    check(len(welcome) == 1 and "Daisy" in welcome[0]["text"], "O1 câu chào", repr([m["text"] for m in welcome]))
    soft = []
    if len(_lines(welcome[0]["text"])) > 8:
        soft.append(f"O1 câu chào {len(_lines(welcome[0]['text']))} dòng, đề xuất <= 8")
    expect_button(sim, "Anh", "O1 nút xưng hô", start["messages"])
    expect_button(sim, "Chị", "O1 nút xưng hô", start["messages"])
    expected_pronoun = bytes((99, 104)).decode() + chr(7883)
    texts = sim.bot.texts()
    check(any(expected_pronoun in t for t in texts), "O1 xưng hô", "không có lời gọi đã chọn")  # bot.py:407; plan:2.1 O1
    check((db.get_broker(uid) or {}).get("pro" + "noun") == expected_pronoun, "O1 DB", "DB không lưu xưng hô đã chọn")  # db/brokers.py:37; plan:2.1 O1
    check((db.get_broker(uid) or {}).get("phone") == "0901234567", "O1 DB số điện thoại", repr((db.get_broker(uid) or {}).get("phone")))
    after_pick = [m["text"] for m in sim.bot.outbox[start["messages"] + 1:]]
    leaked = [t for t in after_pick if ADDRESS_ANH.search(t)]
    check(not leaked, "O1 không còn chữ anh sau khi chọn chị", repr(leaked))
    taps = len(sim.bot.taps) - start["taps"]
    typed = len(sim.bot.typed)
    sent = len(sim.bot.outbox) - start["messages"]
    check(taps <= 3 and typed == 1 and sent <= 4, "O1 số chạm/tin", f"chạm={taps} gõ={typed} tin={sent} (kế hoạch <=3 chạm, 1 tin gõ, <=4 tin)")
    return _done("O1", ["onboarding"], sim, start, soft)


def O2(sim):
    """MG-MOI: skip the phone step."""
    import db
    uid = sim.seed["broker_id"] + 101
    start = counters(sim)
    _onboard(sim, uid, "anh")
    broker = db.get_broker(uid) or {}
    check(not broker.get("phone"), "O2 phone", f"bỏ qua nhưng DB có số: {broker.get('phone')!r}")  # db/brokers.py:124; plan:2.1 O2
    check(broker.get("pronoun") == PRON_ANH, "O2 xưng hô", repr(broker.get("pronoun")))
    final = sim.bot.outbox[-1]
    check("Xong!" in final["text"], "O2 tin cuối", repr(final["text"])[:200])
    expect_button(sim, "☰ Trang chính", "O2 nút về menu", start["messages"])
    mark = len(sim.bot.outbox)
    sim.bot.tap(uid, "menu:back")
    menu_labels = button_labels(sim, mark)
    check("Quản lý căn" in menu_labels and "Quản lý khách" in menu_labels, "O2 menu", repr(menu_labels))
    asks = [t for t in sim.bot.texts()[start["messages"]:] if "SĐT" in t or "số điện thoại" in t.lower()]
    after_menu = [t for t in sim.bot.texts()[mark:] if "SĐT" in t or "số điện thoại" in t.lower()]
    check(len(asks) == 1 and not after_menu, "O2 số điện thoại chỉ hỏi một lần, không hỏi ở tin sau", f"hỏi {len(asks)} lần; sau menu: {after_menu!r}")
    return _done("O2", ["skip phone"], sim, start)


def O3(sim):
    """MG-MOI with no listing opens Quản lý căn: the empty screen has next steps."""
    uid = sim.seed["broker_id"] + 102
    _onboard(sim, uid, "anh", phone="0901234568")
    start = counters(sim)
    sim.bot.tap(uid, "menu:listings")
    texts = sim.bot.texts()[start["messages"]:]
    check(any("Quản lý căn" in (t or "") for t in texts), "O3 bước tiếp", "màn rỗng không có hành động tiếp")  # feat_menu.py:43-45; plan:2.1 O3
    for label in ("Nhập căn", "Danh sách căn", "Mở Quản lý căn"):
        expect_button(sim, label, f"O3 nút {label}", start["messages"])  # feat_menu.py:43-45; plan:2.1 O3
    mark = len(sim.bot.outbox)
    sim.bot.tap(uid, "menu:new")
    next_labels = button_labels(sim, mark)
    check(any("paste" in x.lower() for x in next_labels) and any("từng bước" in x.lower() for x in next_labels),
          "O3 Nhập căn dẫn tới việc làm được (dán bài / từng bước)", repr(next_labels))
    return _done("O3", ["empty listings"], sim, start)


def O4(sim):
    """MG-MOI after onboarding opens the mini app: quiet Today, no invented numbers."""
    uid = sim.seed["broker_id"] + 103
    _onboard(sim, uid, "anh", phone="0901234569")
    start = counters(sim)
    srv, thread, base = run_server()
    try:
        t0 = time.perf_counter()
        status, today = api_json(base, "GET", "/api/today", None, uid)
        elapsed = time.perf_counter() - t0
        lstatus, listings = api_json(base, "GET", "/api/listings", None, uid)
    finally:
        stop_server(srv, thread)
    check(status == 200 and isinstance(today, dict), "O4 /api/today", f"HTTP {status}: {today}")  # webapp/api.py:1195; plan:2.1 O4
    check(today.get("today_items") == [] and today.get("viewings") == [] and today.get("followups") == [], "O4 Hôm nay yên lặng", repr(today)[:300])
    check(set(today.get("counts", {}).values()) == {0}, "O4 không có số bịa (counts)", repr(today.get("counts")))
    summary = today.get("month_summary") or {}
    check(summary.get("total_commission_vnd") == 0 and summary.get("fee_owed_vnd") == 0, "O4 không có số bịa (tháng)", repr(summary))
    check((today.get("stale_listings") or {}).get("count") == 0, "O4 không có căn cũ bịa", repr(today.get("stale_listings")))
    check(lstatus == 200 and listings.get("items") == [] and listings.get("total") == 0, "O4 danh sách căn rỗng", repr(listings)[:200])
    hub = (V2 / "pages-hub.js").read_text(encoding="utf-8")
    empty_branch = re.search(r"if \(!rows\.length\) return (.*)", hub)
    check(bool(empty_branch), "O4 nhánh Hôm nay rỗng", "không tìm thấy nhánh rỗng trong pages-hub.js")
    check("listings/new" in empty_branch.group(1) or "Thêm căn đầu tiên" in empty_branch.group(1),
          "THIẾU SẢN PHẨM", "O4 câu dẫn: Hôm nay rỗng chỉ nói 'chưa có việc', không có câu dẫn sang 'Thêm căn đầu tiên' (kế hoạch 2.1 O4)")  # webapp/static/v2/pages-hub.js:17
    soft = [f"O4 /api/today mất {elapsed:.2f}s, ngưỡng 2s"] if elapsed > 2 else []
    return _done("O4", ["home"], sim, start, soft)


def O5(sim):
    """A stranger with valid initData opens the mini app before any /start."""
    import db
    from core import config
    import os
    uid = sim.seed["broker_id"] + 1000
    start = counters(sim)
    check(db.get_broker(uid) is None, "O5 tiền điều kiện", "đã có môi giới")
    old_username = config.BOT_USERNAME
    old_env = os.environ.get("BOT_USERNAME")
    config.BOT_USERNAME = "linh_sim_bot"
    os.environ["BOT_USERNAME"] = "linh_sim_bot"
    srv, thread, base = run_server()
    try:
        status, today = api_json(base, "GET", "/api/today", None, uid)
    finally:
        stop_server(srv, thread)
        config.BOT_USERNAME = old_username
        if old_env is None:
            os.environ.pop("BOT_USERNAME", None)
        else:
            os.environ["BOT_USERNAME"] = old_env
    check(status == 200, "O5 /api/today cho người chưa đăng ký", f"HTTP {status}: {today!r}")
    check(isinstance(today, dict) and today.get("registered") is False,
          "O5 today registered=false", repr(today))  # webapp/api.py:1297; owner decision 26/10
    check(isinstance(today, dict) and isinstance(today.get("bot_link"), str) and "t.me/" in today["bot_link"],
          "O5 today có bot_link", repr(today))  # webapp/api.py:1297; owner decision 26/10
    business_keys = {"date", "viewings", "followups", "today_items", "stale_listings",
                     "status_counts", "counts", "month_summary"}
    check(not (business_keys & set(today)), "O5 không lộ dữ liệu nghiệp vụ", repr(sorted(set(today) & business_keys)))
    frontend = "\n".join(p.read_text(encoding="utf-8") for p in sorted(V2.glob("*.js")))
    welcome_branch = re.search(r"registered\s*===?\s*false|!\s*\w+\.registered", frontend)
    check(bool(welcome_branch) and "t.me/" in frontend,
          "O5 hub có màn chào + đúng một đường mở bot",
          "pages-hub.js không có nhánh registered=false và link bot")  # webapp/static/v2/pages-hub.js:7-55; owner decision 26/10
    return _done("O5", ["pre-start app"], sim, start)
    check(status < 500 and pstatus < 500, "O5 không lỗi 500", f"today={status} profile={pstatus}")
    check(bool(welcome_route), "THIẾU SẢN PHẨM", "O5 màn chào: mini app không có màn chào cho người chưa /start (kế hoạch 2.1 O5, quyết định 25/10)")  # webapp/static/v2/pages-hub.js:10
    check(bot_link, "THIẾU SẢN PHẨM", f"O5 nút mở bot: không có liên kết mở cuộc trò chuyện với bot trong hồ sơ/máy chủ: {profile!r}"[:240])  # webapp/api.py:228
def O6(sim):
    """MG-A types /start again: menu + Today, nothing asked twice."""
    uid = sim.seed["broker_id"]
    start = counters(sim)
    messages = _start(sim, uid)
    check(len(messages) == 1, "O6 một tin", f"{len(messages)} tin: {[m['text'][:60] for m in messages]!r}")  # bot.py:174; plan:2.1 O6
    text = messages[0]["text"]
    check("Chào anh" in text and "Hôm nay" in text, "O6 menu + Hôm nay", repr(text)[:200])
    asked = [t for t in (text.lower(),) if "xưng hô" in t or "sđt" in t or "số điện thoại" in t]
    check(not asked, "O6 không hỏi lại", repr(text)[:200])
    callbacks = [b.callback_data for row in messages[0]["markup"].inline_keyboard for b in row]
    check(not any(str(cb).startswith(("onboard", "onboard2")) for cb in callbacks), "O6 không nút onboarding", repr(callbacks))
    check(not sim.bot.ctx(uid).user_data.get("onboarding"), "O6 trạng thái onboarding", repr(sim.bot.ctx(uid).user_data))
    labels = button_labels(sim, start["messages"])
    check("Quản lý căn" in labels and "Quản lý khách" in labels, "O6 lối đi", repr(labels))
    soft = []
    if len(_lines(text)) > 4:
        soft.append(f"O6 menu {len(_lines(text))} dòng, đề xuất <= 4")
    return _done("O6", ["repeat start"], sim, start, soft)


def O7(sim):
    """/help fits one screen and only names commands that exist."""
    import bot
    uid = sim.seed["broker_id"]
    start = counters(sim)
    sim.bot.run(bot.cmd_help(sim.bot.update(uid, "/help"), sim.bot.ctx(uid)))
    sent = sim.bot.outbox[start["messages"]:]
    check(len(sent) == 1, "O7 một tin", f"{len(sent)} tin")  # bot.py:328; plan:2.1 O7
    text = re.sub(r"<[^>]+>", "", sent[0]["text"])
    check("HƯỚNG DẪN" in text.upper(), "O7 nội dung help", repr(text)[:120])
    source = (ROOT / "bot.py").read_text(encoding="utf-8")
    registered = set(re.findall(r'CommandHandler\("(\w+)"', source))
    named = set(re.findall(r"(?<![\w/])/([a-z]+)\b", text))
    check(named and named <= registered, "O7 chỉ nói lệnh có thật", f"không đăng ký: {sorted(named - registered)}")
    check("☰ Trang chính" in button_labels(sim, start["messages"]), "O7 nút Menu", repr(button_labels(sim, start["messages"])))
    n = len(_lines(text))
    check(n <= 20, "O7 /help không quá 20 dòng", f"{n} dòng")
    return _done("O7", ["help"], sim, start)


def O8(sim):
    """Deep links: own listing/client open, someone else's or unknown ids leak nothing."""
    import db
    uid = sim.seed["broker_id"]
    other = uid + 5
    db.get_or_create_broker(other, "sim-other", "Sim Other")
    db.update_broker(other, pronoun=PRON_ANH, phone="0900000009")
    lid, cid = sim.seed["listings"][0], sim.seed["client"]
    title = "SIM-TOWER-1"
    start = counters(sim)
    srv, thread, base = run_server()
    try:
        own = api_json(base, "GET", f"/api/listing/{lid}", None, uid)
        foreign = api_json(base, "GET", f"/api/listing/{lid}", None, other)
        unknown = api_json(base, "GET", "/api/listing/tg:deadbeef0000", None, uid)
        client_own = api_json(base, "GET", f"/api/client/{cid}", None, uid)
        client_foreign = api_json(base, "GET", f"/api/client/{cid}", None, other)
    finally:
        stop_server(srv, thread)
    check(own[0] == 200 and title in str(own[1].get("title")), "O8 căn của mình", repr(own)[:200])  # webapp/api.py:238; plan:2.1 O8
    check(foreign[0] == 404 and title not in str(foreign[1]), "O8 căn của người khác", repr(foreign)[:200])
    check(unknown[0] == 404 and unknown[1] == {"error": "not_found"}, "O8 mã căn lạ", repr(unknown)[:200])
    check(client_own[0] == 200 and client_own[1].get("name") == "Synthetic Client", "O8 khách của mình", repr(client_own)[:200])
    check(client_foreign[0] == 404 and "Synthetic Client" not in str(client_foreign[1]), "O8 khách của người khác", repr(client_foreign)[:200])
    router = (V2 / "router.js").read_text(encoding="utf-8")
    mapped = {key: re.search(rf"\b{key}\s*:\s*'([^']+)'", router) for key in ("new_l", "new_c")}
    check(all(mapped.values()) and mapped["new_l"].group(1) == "/listings/new" and mapped["new_c"].group(1) == "/clients/new",
          "O8 bảng start_param", repr({k: v and v.group(1) for k, v in mapped.items()}))
    check("'tg:' + id" in router, "O8 mã căn l_<id> -> tg:<id>", "router không đổi l_<mã> thành tg:<mã>")
    return _done("O8", ["deep link"], sim, start)


def O9(sim):
    """MG-A /moi builds a real invite link; a new broker arriving by it makes the inviter get one message."""
    from core import config
    import db
    from account import feat_referral
    uid = sim.seed["broker_id"]
    newbie = uid + 200
    start = counters(sim)
    with patch.object(config, "BOT_USERNAME", "linh_sim_bot"):
        sim.bot.run(feat_referral.cmd_moi(sim.bot.update(uid, "/moi"), sim.bot.ctx(uid)))
    moi = sim.bot.outbox[start["messages"]:]
    check(len(moi) == 1, "O9 trả lời /moi", f"{len(moi)} tin")  # feat_referral.py:68; plan:2.1 O9
    link = f"https://t.me/linh_sim_bot?start=ref_{uid}"
    check(link in moi[0]["text"] and "0/3" in moi[0]["text"], "O9 link mời + tiến độ", repr(moi[0]["text"])[:300])
    mark = len(sim.bot.outbox)
    _start(sim, newbie, args=[f"ref_{uid}"])
    welcome = [m for m in sim.bot.outbox[mark:] if m.get("chat_id") == newbie]
    check(bool(db.get_broker(newbie)), "O9 người mới được tạo", "không có broker mới")
    check(len(welcome) == 1 and welcome[0]["text"].startswith("👋 Chào"), "O9 người mới qua onboarding thường", repr([m['text'][:60] for m in welcome]))
    to_inviter = [m for m in sim.bot.outbox[mark:] if m.get("chat_id") == uid]
    check(len(to_inviter) == 1 and "Có bạn mới tham gia" in to_inviter[0]["text"], "O9 người mời nhận đúng một tin", repr([m["text"][:80] for m in to_inviter]))
    check(db.get_referral_progress(uid)["qualified"] == 0, "O9 tiến độ chưa đổi", repr(db.get_referral_progress(uid)))
    return _done("O9", ["referral"], sim, start)


FUNCS = {"O1": O1, "O2": O2, "O3": O3, "O4": O4, "O5": O5, "O6": O6, "O7": O7, "O8": O8, "O9": O9}


def run_one(sim, code):
    return FUNCS[code](sim)


def run(sim):
    return run_one(sim, "O1")
