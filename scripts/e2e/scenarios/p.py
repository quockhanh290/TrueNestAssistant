"""Round-13 P checks (cài đặt, gói, đợt thử).

Every code builds its own state, drives the real bot handlers and the real web
server, moves the fake clock where the plan needs it, and asserts concrete
values.  Plan expectations the product does not meet are collected and raised
last as "THIẾU SẢN PHẨM: ...".
"""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..", "..")))
import json
import re
import shutil
import sqlite3
import subprocess
from pathlib import Path
from unittest.mock import patch

from core import config
import db
from reminders import feat_notify
from account import feat_payment
from account import feat_premium
from db import gate
from scripts.e2e.scenario_support import check, counters, result, with_local_post_translator
from scripts.e2e.scenarios.e import api, clear_seed, finish, gap, mk
from scripts.e2e.scenarios.s import make_broker
from scripts.e2e.scenarios.t import age_rows, auto, poll, run_ticks, set_clock, ts_at

ROOT = Path(__file__).resolve().parents[3]
PHONE_SHOWN = "0900 000 077"
NODE_CANDIDATES = (r"C:\nvm4w\nodejs\node.exe", "node")
NODE_SCRIPT = r"""
const fs = require('fs'), vm = require('vm');
const code = fs.readFileSync(process.argv[1], 'utf8');
function run(version, withButton) {
  const calls = {shown: 0, handlers: 0};
  const button = {onClick() { calls.handlers++; }, offClick() {}, show() { calls.shown++; }};
  const tg = {initData: 'x', isVersionAtLeast: (v) => parseFloat(version) >= parseFloat(v)};
  if (withButton) tg.SettingsButton = button;
  const win = {Telegram: {WebApp: tg}, document: {documentElement: {classList: {toggle() {}}}},
               location: {search: '', pathname: '/v2/'}};
  vm.runInNewContext(code, {window: win});
  const returned = win.TrueNestPlatform.setSettings(() => {});
  return {returned, shown: calls.shown, handlers: calls.handlers};
}
function bare() {
  const win = {Telegram: undefined, document: {documentElement: {classList: {toggle() {}}}},
               location: {search: '', pathname: '/v2/'}};
  vm.runInNewContext(code, {window: win});
  return {returned: win.TrueNestPlatform.setSettings(() => {}), shown: 0, handlers: 0};
}
console.log(JSON.stringify({old: run('6.9', true), old_no_button: run('6.9', false), new: run('7.0', true), browser: bare()}));
"""


def ctx_with(sim, uid, *args):
    ctx = sim.bot.ctx(uid)
    ctx.args = list(args)
    return ctx


def pilot_by_bot(sim, admin, word):
    sim.bot.run(feat_premium.cmd_pilot_mode(sim.bot.update(admin, f"/pilotmode {word}"), ctx_with(sim, admin, word)))


def pro_probe(sim, uid, cid):
    return api(sim, "GET", f"/api/send/listings?client_id={cid}", uid=uid)


def free_with_client(sim, uid, serial):
    make_broker(sim, uid, "free")
    return db.create_client(uid, name=f"Khách Thử {serial}", status="new", requirements_raw="x", requirements={"bedrooms": 2.0})


# ---------------------------------------------------------------- P1 .. P7
def P1(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    set_clock(sim, 7, 0)
    age_rows(sim, uid, 1)
    day0 = run_ticks(sim, uid, [(8, 5)])
    check(len(day0) == 1 and day0[0][1]["text"].startswith("☀️ Chào buổi sáng anh!"), "P1 trước khi đổi: tin sáng gọi anh", f"{[m['text'][:40] for _, m in day0]}")
    status, body = api(sim, "PUT", "/api/profile", {"fields": {"pronoun": "xyz"}})
    check(status == 400 and body.get("error") == "bad_field" and db.brokers.broker_pronoun(uid) == "anh", "P1 xưng hô lạ bị từ chối, giữ anh", f"HTTP {status}: {body}")
    status, body = api(sim, "PUT", "/api/profile", {"fields": {"pronoun": "chị"}})
    status2, profile = api(sim, "GET", "/api/profile")
    check(status == 200 and profile["pronoun"] == "chị" and profile["address"] == "chị" and db.brokers.broker_pronoun(uid) == "chị",
          "P1 mini app lưu xưng hô chị, hồ sơ trả chị", f"HTTP {status}/{status2}: {body} {profile.get('pronoun')} {profile.get('address')}")
    before = len(sim.bot.outbox)
    sim.bot.run(feat_notify.cmd_thongbao(sim.bot.update(uid, "/thongbao"), sim.bot.ctx(uid)))
    reply = sim.bot.outbox[before:][-1]["text"]
    check("Thông báo của chị" in reply, "P1 lệnh bot kế tiếp (/thongbao) gọi chị", reply[:120])
    day1 = run_ticks(sim, uid, [(8, 5)], 1)
    brief = day1[0][1]["text"]
    check(brief.startswith("☀️ Chào buổi sáng chị!") and re.search(r"(?<!\w)[Aa]nh(?!\w)", brief) is None,
          "P1 tin sáng hôm sau gọi chị và không còn chữ anh", brief[:200])
    status, body = api(sim, "PUT", "/api/profile", {"fields": {"pronoun": "anh"}})
    back = auto(sim, uid, len(sim.bot.outbox))
    check(status == 200 and db.brokers.broker_pronoun(uid) == "anh" and back == [], "P1 đổi lại anh được, đổi xưng hô không tự gửi tin", f"HTTP {status} {len(back)} tin")
    finish(gaps)
    return result("P1", ["đổi xưng hô trên mini app", "bot dùng từ mới"], sim, start)


@with_local_post_translator
def P2(sim):
    start = counters(sim); uid = sim.seed["broker_id"]; gaps = []
    clear_seed(sim)
    lid_old = mk(sim, primary_phone="0900000077", description="Gần biển")
    status, first = api(sim, "POST", f"/api/post/{lid_old}/generate", {"lang": "vi"})
    check(status == 200 and PHONE_SHOWN in first["text"], "P2 mặc định bài đăng có số điện thoại", first.get("text", "")[-120:])
    status, saved = api(sim, "PUT", "/api/post-settings", {"show_phone": False})
    status2, read = api(sim, "GET", "/api/post-settings")
    stored = json.loads(sqlite3.connect(sim.db_path).execute("SELECT post_settings FROM brokers WHERE user_id = ?", (uid,)).fetchone()[0])
    check(status == 200 and saved["settings"]["show_phone"] is False and read["settings"]["show_phone"] is False and stored["show_phone"] is False,
          "P2 một lần PUT là lưu xong: API trả, GET đọc lại, DB lưu show_phone=false", f"HTTP {status}/{status2} {saved} {read} {stored}")
    status, junk = api(sim, "PUT", "/api/post-settings", {"show_phone": "maybe"})
    check(status == 400 and junk.get("error") == "invalid_post_settings" and db.get_post_settings(uid)["show_phone"] is False,
          "P2 giá trị không phải bật/tắt bị từ chối, cài đặt giữ nguyên", f"HTTP {status}: {junk}")
    lid_new = mk(sim, primary_phone="0900000077", description="Gần biển")
    status, fresh = api(sim, "POST", f"/api/post/{lid_new}/generate", {"lang": "vi"})
    check(status == 200 and "0900" not in fresh["text"] and "📞" not in fresh["text"] and fresh["text"] != first["text"],
          "P2 bài mới không còn số (không dòng 📞, không '0900')", fresh.get("text", "")[-160:])
    status, redo = api(sim, "POST", f"/api/post/{lid_old}/regenerate", {})
    status2, reread = api(sim, "GET", f"/api/post/{lid_old}?lang=vi")
    check(status == 200 and "vi" in redo.get("regenerated", []) and "0900" not in reread["text"] and "📞" not in reread["text"],
          "P2 bài cũ tạo lại không còn số", f"HTTP {status}/{status2}: {redo} {reread.get('text', '')[-120:]}")
    english = api(sim, "POST", f"/api/post/{lid_new}/generate", {"lang": "en"})[1]
    check("0900" not in english.get("text", "0900"), "P2 bài tiếng Anh cũng không có số", english.get("text", "")[-120:])
    api(sim, "PUT", "/api/post-settings", {"show_phone": True})
    api(sim, "POST", f"/api/post/{lid_old}/regenerate", {})
    status, reread = api(sim, "GET", f"/api/post/{lid_old}?lang=vi")
    check(PHONE_SHOWN in reread["text"], "P2 bật lại: bài tạo lại có số trở lại", reread.get("text", "")[-120:])
    finish(gaps)
    return result("P2", ["tắt số điện thoại trong bài"], sim, start)


def P3(sim):
    start = counters(sim); gaps = []
    free, other, admin = 880031, 880032, 880090
    cid = free_with_client(sim, free, 31)
    other_cid = free_with_client(sim, other, 32)
    make_broker(sim, admin, "pro")
    with patch.object(config, "ADMIN_TELEGRAM_ID", admin):
        status, locked = pro_probe(sim, free, cid)
        check(status == 200, "P3 Free gửi khách không giới hạn", f"HTTP {status}: {locked}")
        status, asked = api(sim, "POST", "/api/premium/request", {"tier": "premium"}, uid=free)
        status2, shown = api(sim, "GET", "/api/premium/status", uid=free)
        check(status == 200 and asked["tier"] == "premium" and shown["pending"]["tier_requested"] == "premium" and shown["tier"] == "free",
              "P3 mini app: yêu cầu Premium ghi nhận, trạng thái 'đang chờ', vẫn Free", f"HTTP {status}/{status2}: {asked} {shown.get('pending')} {shown.get('tier')}")
        status, dup = api(sim, "POST", "/api/premium/request", {"tier": "premium"}, uid=free)
        pending = db.list_pending_premium_requests()
        check(status == 409 and len(pending) == 1, "P3 xin lần hai bị chặn (409), chỉ 1 yêu cầu chờ", f"HTTP {status}: {dup} {len(pending)}")
        before = len(sim.bot.outbox)
        poll(sim)
        to_admin = auto(sim, admin, before)
        check(len(to_admin) == 1 and f"/approve {free} premium" in to_admin[0]["text"], "P3 admin nhận đúng 1 tin có lệnh /approve của MG này", f"{[m['text'][:80] for m in to_admin]}")
        sim.bot.tap(other, "premium:paid:premium")
        status, blocked = api(sim, "POST", "/api/premium/request", {"tier": "premium"}, uid=other)
        sent = [m["text"] for m in auto(sim, admin, before)]
        check(status == 409 and any(f"/approve {other} premium" in t for t in sent), "P3 bot: bấm đã chuyển khoản báo admin, mini app thấy yêu cầu đang chờ (409)", f"HTTP {status}: {sent[-1][-60:]}")
        mark = len(sim.bot.outbox)
        sim.bot.run(feat_premium.cmd_approve(sim.bot.update(admin, f"/approve {free} premium"), ctx_with(sim, admin, str(free), "premium")))
        received = auto(sim, free, mark)
        check(len(received) == 1 and "đã được kích hoạt" in received[0]["text"] and "Premium" in received[0]["text"], "P3 sau duyệt MG nhận đúng 1 tin kích hoạt Premium", f"{[m['text'][:60] for m in received]}")
        status, unlocked = pro_probe(sim, free, cid)
        status2, after = api(sim, "GET", "/api/premium/status", uid=free)
        check(status == 200 and after["tier"] == "premium" and after["pending"] is None and after["tier_expires_at"] > ts_at(0, 0) + 29 * 86400,
              "P3 lần mở kế: gói Premium ~30 ngày, không còn yêu cầu chờ", f"HTTP {status}/{status2}: {after.get('tier')} {after.get('pending')} {after.get('tier_expires_at')}")
        status, still = pro_probe(sim, other, other_cid)
        check(status == 200 and db.get_pending_premium_request(other) is not None and gate.effective_tier(other) == "free", "P3 người chưa được duyệt vẫn Free, gửi không giới hạn và yêu cầu vẫn chờ", f"HTTP {status} tier {gate.effective_tier(other)}")
    finish(gaps)
    return result("P3", ["yêu cầu Premium từ web + bot", "admin duyệt"], sim, start)


def P4(sim):
    start = counters(sim); gaps = []
    free, admin = 880041, 880090
    cid = free_with_client(sim, free, 41)
    make_broker(sim, admin, "pro")
    pro = sim.seed["broker_id"]

    def snapshot():
        status, probe = pro_probe(sim, free, cid)
        status2, shown = api(sim, "GET", "/api/premium/status", uid=free)
        return {"enabled": gate.pilot_mode_status()["enabled"], "free_tier": gate.effective_tier(free), "probe": status,
                "status_tier": shown["tier"], "fee_free": gate.fee_is_shown(free), "fee_pro": gate.fee_is_shown(pro),
                "pro_tier": gate.effective_tier(pro), "real_tier": gate.real_tier(free)}

    with patch.object(config, "ADMIN_TELEGRAM_ID", admin):
        off = snapshot()
        check(off == {"enabled": False, "free_tier": "free", "probe": 200, "status_tier": "free", "fee_free": True, "fee_pro": True, "pro_tier": "premium", "real_tier": "free"},
              "P4 trước đợt thử: Free gửi không giới hạn, phí sàn hiện", repr(off))
        mark = len(sim.bot.outbox)
        pilot_by_bot(sim, free, "on")
        denied = [i.get("text") or "" for i in sim.bot.outbox[mark:]]
        check(gate.pilot_mode_status()["enabled"] is False and "chỉ dành cho admin" in " ".join(denied), "P4 người thường gõ /pilotmode on bị từ chối, đợt thử vẫn tắt", f"{denied}")
        status, forbidden = api(sim, "PUT", "/api/admin/pilot-mode", {"enabled": True}, uid=free)
        check(status == 403 and gate.pilot_mode_status()["enabled"] is False, "P4 người thường gọi web bật đợt thử bị 403", f"HTTP {status}: {forbidden}")
        pilot_by_bot(sim, admin, "on")
        by_bot = snapshot()
        round_bot = gate.pilot_mode_status()["round_no"]
        status, bad = api(sim, "PUT", "/api/admin/pilot-mode", {"enabled": "yes"}, uid=admin)
        check(status == 400 and bad.get("error") == "bad_enabled", "P4 web từ chối giá trị không phải true/false", f"HTTP {status}: {bad}")
        status, turned_off = api(sim, "PUT", "/api/admin/pilot-mode", {"enabled": False}, uid=admin)
        again_off = snapshot()
        check(status == 200 and again_off == off, "P4 web tắt đợt thử: mọi thứ về như trước", f"HTTP {status}: {turned_off} {again_off}")
        status, turned_on = api(sim, "PUT", "/api/admin/pilot-mode", {"enabled": True}, uid=admin)
        by_web = snapshot()
        check(status == 200 and turned_on["changed"] is True, "P4 web bật đợt thử báo changed=true", f"HTTP {status}: {turned_on}")
        check(by_bot == by_web, "P4 hai cách bật cho cùng kết quả", f"bot {by_bot} web {by_web}")
        check(by_web == {"enabled": True, "free_tier": "premium", "probe": 200, "status_tier": "premium", "fee_free": False, "fee_pro": False, "pro_tier": "premium", "real_tier": "free"},
              "P4 đợt thử: Free dùng như Premium, tầng thật vẫn Free, phí sàn ẩn cho cả hai", repr(by_web))
        status, profile = api(sim, "GET", "/api/profile", uid=free)
        check(profile["pilot_mode_enabled"] is True and profile["tier"] == "premium", "P4 hồ sơ của MG Free báo đợt thử bật, gói hiển thị Premium", f"{profile.get('pilot_mode_enabled')} {profile.get('tier')}")
        now_round = gate.pilot_mode_status()["round_no"]
        check(now_round == round_bot + 1, "P4 mỗi lần bật mới là một đợt mới", f"đợt {round_bot} -> {now_round}")
        deal_text = feat_payment.payment_instructions_text({"id": "deal-sim-p4", "broker_id": free, "commission_vnd": 5_000_000})
        check("phí sàn đang được ẩn" in deal_text and "Số tiền" not in deal_text, "P4 tin hướng dẫn deal trong đợt thử không in số phí", deal_text[:120])
    finish(gaps)
    return result("P4", ["bật đợt thử bằng bot", "bật bằng web admin"], sim, start)


def P5(sim):
    start = counters(sim); gaps = []
    free, idle, admin = 880051, 880052, 880090
    cid = free_with_client(sim, free, 51)
    free_with_client(sim, idle, 52)
    make_broker(sim, admin, "pro")
    pro = sim.seed["broker_id"]
    with patch.object(config, "ADMIN_TELEGRAM_ID", admin):
        pilot_by_bot(sim, admin, "on")
        api(sim, "GET", "/api/today", uid=free)
        api(sim, "GET", "/api/today", uid=pro)
        status, during = pro_probe(sim, free, cid)
        check(status == 200 and gate.effective_tier(free) == "premium", "P5 đang đợt thử: Free dùng như Premium", f"HTTP {status}")
        mark = len(sim.bot.outbox)
        sim.bot.run(feat_premium.pilot_mode_cb(sim.bot.callback(admin, "pilotmode:off"), sim.bot.ctx(admin)))
        asked = [i for i in sim.bot.outbox[mark:] if "Tắt chế độ dùng thử?" in (i.get("text") or "")]
        check(len(asked) == 1 and gate.pilot_mode_status()["enabled"] is True, "P5 bấm Tắt chỉ hỏi xác nhận, chưa tắt", f"{len(asked)} câu hỏi, enabled={gate.pilot_mode_status()['enabled']}")
        sim.bot.run(feat_premium.pilot_mode_cb(sim.bot.callback(admin, "pilotmode:off:confirm"), sim.bot.ctx(admin)))
        check(gate.pilot_mode_status()["enabled"] is False, "P5 xác nhận tắt: đợt thử tắt", repr(gate.pilot_mode_status()))
        mark = len(sim.bot.outbox)
        poll(sim); poll(sim)
        to_free = [m for m in auto(sim, free, mark) if "Chế độ dùng thử đã kết thúc" in m["text"]]
        to_pro = [m for m in auto(sim, pro, mark) if "Chế độ dùng thử đã kết thúc" in m["text"]]
        check(len(to_free) == 1 and "gói Free" in to_free[0]["text"], "P5 MG Free nhận đúng 1 tin báo kết thúc, nêu gói Free", f"{[m['text'][:80] for m in to_free]}")
        check(len(to_pro) == 1 and "gói Premium" in to_pro[0]["text"], "P5 MG Premium (đã dùng app) nhận đúng 1 tin, nêu gói Premium", f"{[m['text'][:80] for m in to_pro]}")
        status, after = pro_probe(sim, free, cid)
        check(status == 200 and gate.effective_tier(free) == "free" and gate.effective_tier(pro) == "premium", "P5 sau khi tắt: Free vẫn gửi không giới hạn, Premium giữ nguyên", f"HTTP {status}")
        status, again = api(sim, "PUT", "/api/admin/pilot-mode", {"enabled": False}, uid=admin)
        mark2 = len(sim.bot.outbox)
        poll(sim)
        extra = auto(sim, free, mark2) + auto(sim, pro, mark2)
        check(status == 200 and again["changed"] is False and extra == [], "P5 tắt lần hai: changed=false, không thêm tin nào", f"HTTP {status}: {again} {len(extra)} tin")
        quiet = auto(sim, idle, mark)
        check(quiet == [] and len(to_free) == 1 and len(to_pro) == 1, "P5 tin hết đợt thử chỉ gửi môi giới đã dùng, không gửi người chưa dùng (quyết định 25/10)", f"MG chưa dùng nhận {len(quiet)} tin: {[m['text'][:60] for m in quiet]}")
    finish(gaps)
    return result("P5", ["tắt đợt thử", "đúng một tin báo"], sim, start)


def P6(sim):
    start = counters(sim); gaps = []
    uid = 880061
    cid = free_with_client(sim, uid, 61)
    set_clock(sim, 7, 0)
    db.set_tier(uid, "premium", days=1)
    lid = mk(sim, uid=uid)
    expires = db.get_broker(uid)["tier_expires_at"]
    check(abs(expires - ts_at(7, 0, 1)) < 5, "P6 gói Premium hết hạn đúng 07:00 hôm sau", f"{expires} so với {ts_at(7, 0, 1)}")
    set_clock(sim, 20, 0)
    status, open_ = pro_probe(sim, uid, cid)
    check(status == 200 and gate.effective_tier(uid) == "premium", "P6 trước hạn: gói Premium hoạt động", f"HTTP {status}")
    set_clock(sim, 6, 59, 1)
    status, edge = pro_probe(sim, uid, cid)
    check(status == 200 and gate.effective_tier(uid) == "premium", "P6 06:59 hôm sau vẫn là Premium", f"HTTP {status}")
    set_clock(sim, 7, 1, 1)
    status, locked = pro_probe(sim, uid, cid)
    status2, shown = api(sim, "GET", "/api/premium/status", uid=uid)
    check(status == 200 and shown["tier"] == "free" and gate.effective_tier(uid) == "free", "P6 07:01: hết Premium, Free vẫn gửi không giới hạn", f"HTTP {status}/{status2}: {locked} {shown.get('tier')}")
    kept = db.get_broker(uid)["tier_expires_at"]
    check(kept == expires, "P6 hạn gói không bị ghi đè khi bị khoá (đọc không ghi)", f"{kept} so với {expires}")
    status, client = api(sim, "GET", f"/api/client/{cid}", uid=uid)
    status2, listings = api(sim, "GET", "/api/listings", uid=uid)
    check(status == 200 and client.get("name") == "Khách Thử 61" and status2 == 200 and any(item.get("id") == lid for item in listings["items"]),
          "P6 dữ liệu còn nguyên: khách và căn vẫn đọc được sau khi hết hạn", f"HTTP {status}/{status2}: {client.get('name')} {len(listings.get('items', []))} căn")
    mark = len(sim.bot.outbox)
    sim.bot.run(feat_premium.cmd_premium(sim.bot.update(uid, "/premium"), sim.bot.ctx(uid)))
    plans = sim.bot.outbox[mark:][-1]["text"]
    check(bool(re.search(r"(?i)free[^\n]*đang dùng", plans)),"P6 /premium đánh dấu Free là gói đang dùng", plans[:200])
    mark = len(sim.bot.outbox)
    got = run_ticks(sim, uid, [(8, 5), (9, 0), (12, 5), (21, 5)], 1)
    poll(sim)
    expiry_notes = [m for m in auto(sim, uid, mark) if "hết hạn" in m["text"] and "Premium" in m["text"]]
    gap(gaps, len(expiry_notes) == 1, "P6 báo hết hạn đúng một lần", f"{len(expiry_notes)} tin báo hết hạn Premium (sản phẩm không có tin này; {len(got)} tin khác trong ngày)")
    finish(gaps)
    return result("P6", ["hết hạn Premium giữa ngày", "đồng hồ giả"], sim, start)


def P7(sim):
    start = counters(sim); gaps = []
    node = next((path for path in NODE_CANDIDATES if shutil.which(path)), None)
    check(bool(node), "P7 có node để chạy platform.js", f"tìm {NODE_CANDIDATES}")
    script = ROOT / "webapp" / "static" / "v2" / "platform.js"
    out = subprocess.run([node, "-e", NODE_SCRIPT, str(script)], capture_output=True, text=True, timeout=60, encoding="utf-8")
    check(out.returncode == 0, "P7 node chạy platform.js không lỗi", out.stderr[-300:])
    seen = json.loads(out.stdout.strip().splitlines()[-1])
    check(seen["old"] == {"returned": False, "shown": 0, "handlers": 0}, "P7 Telegram 6.9: setSettings trả false, nút gốc không hiện", repr(seen["old"]))
    check(seen["old_no_button"]["returned"] is False and seen["browser"]["returned"] is False, "P7 thiếu SettingsButton hoặc ngoài Telegram: trả false", repr(seen))
    check(seen["new"] == {"returned": True, "shown": 1, "handlers": 1}, "P7 Telegram 7.0: nút gốc hiện, có 1 handler", repr(seen["new"]))
    hub = (ROOT / "webapp" / "static" / "v2" / "pages-hub.js").read_text(encoding="utf-8")
    row = re.search(r"UI\.navRow\(\{ to: '/settings'[^}]*label: 'Cài đặt'[^}]*\}\)", hub)
    check(bool(row), "P7 trang chính luôn có dòng Cài đặt trong nội dung", "không thấy navRow /settings")
    before = hub[:row.start()]
    check("setSettings" not in hub and before.rfind("if (") < before.rfind("function navRows"), "P7 dòng Cài đặt không phụ thuộc nút gốc hay điều kiện nào", "dòng nằm trong một nhánh if")
    router = (ROOT / "webapp" / "static" / "v2" / "router.js").read_text(encoding="utf-8")
    check("PF.setSettings(function () { PF.haptic.tap(); App.go('/settings'); })" in router, "P7 nút gốc dẫn cùng nơi với dòng: /settings", "router không đưa nút gốc tới /settings")
    comment = script.read_text(encoding="utf-8")
    gap(gaps, "dẫn tới Hồ sơ" not in comment, "P7 chú thích platform.js khớp hành vi", "chú thích nói nút gốc dẫn tới Hồ sơ, router đưa tới Cài đặt")
    finish(gaps)
    return result("P7", ["Telegram cũ không có SettingsButton"], sim, start)


RUNNERS = {f"P{i}": globals()[f"P{i}"] for i in range(1, 8)}


def run_one(sim, code):
    return RUNNERS[code](sim)


def run(sim):
    return P1(sim)
