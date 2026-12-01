"""Lay chu THAT cua bot cho 2 demo khop hai chieu, tren bo demo (scripts/dev/seed_demo.py). Ra: src/two_way_real.json
A: luu can moi -> tin 'Can vua dang hop N khach' -> Gui cho khach (tin soan san + link /s/).
B: luu khach moi -> 'Em tim duoc N tin phu hop' -> Gui cho khach. Khong sua ma san pham."""
import os, sys, json, tempfile, time, copy
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "webapp"), str(ROOT / "scripts" / "dev")]
import seed_demo
DEMO_URL = "https://truenest.vn"   # Khanh chot 01/12
from core import config as _config
_config.WEBAPP_URL = DEMO_URL
import db
from db import send_rules
from db.listing_match_notice import new_listing_match_notice
from broker_clients import feat_clients
B = 900000101
from core.utils import get_pronoun
out = {}
res = seed_demo.seed(os.path.join(tempfile.mkdtemp(prefix="twA"), "demo.db"), quiet=True)
ids = res["ids"]
PN = "anh"   # demo dung "anh" cho dong bo cac demo cu; bot that lay tu cai dat MG

# ---- A: can moi (nhan ban L24 Coral Bay, tang 12) ----
base = db.get_listing(ids["L24"]); p = copy.deepcopy(base["parsed"])
p.update(unit_number="1204", floor_number=12.0, price_vnd=12_500_000.0)
_cl = db.create_listing(B, raw_text="Coral Bay Suites 1204, Sơn Trà, 2PN view biển. Giá 12.5tr. LH 0900000101",
                        status="submitted", photos=list(base.get("photos") or [])[:5], parsed=p, lenient=True)
lid = _cl[0] if isinstance(_cl, (tuple, list)) else _cl
notice = new_listing_match_notice(B, lid, time.time())
if notice: notice["text"] = notice["text"].replace("của chị:", "của anh:")
out["A_notice"] = notice
if notice:
    first = [b for b in notice["buttons"] if b["callback_data"].startswith("client:send:")][0]
    cid = first["callback_data"].split(":")[2] if first["callback_data"].count(":") == 3 else None
    cid = first["callback_data"][len("client:send:"):].rsplit(":tg:", 1)[0]
    r = send_rules.prepare_send(B, [lid], cid, lang=None, pronoun=PN, template="greet")
    out["A_send"] = {"ok": r.get("ok"), "message": r.get("message"), "token": r.get("token"), "client": cid, "listing": lid}
# ---- B: khach moi ----
req = {"district": "Hải Châu", "bedrooms": 2, "max_price": 14_000_000, "property_type": "apartment", "accepted_areas": ["Hải Châu", "Thanh Khê"]}
cid2 = db.create_client(B, name="Anna Novak", phone="0900000777", requirements_raw="Hải Châu hoặc Thanh Khê, 2 PN, dưới 14tr, dọn vào đầu tháng 12",
                        requirements=req, urgency="urgent", language="en")
c2 = db.get_client(cid2, broker_id=B)
text, kb, matches, warnings = feat_clients._match_hits_content(B, cid2, c2, PN, 8, None, page_size=3)
out["B_client"] = {"id": cid2, "summary": feat_clients._client_req_summary(c2)}
out["B_matches"] = {"text": text, "rows": [[b.text for b in row] for row in kb.inline_keyboard], "n": len(matches),
                    "ids": [m["id"] for m in matches]}
r2 = send_rules.prepare_send(B, [matches[0]["id"]], cid2, lang="en", pronoun=PN, template="greet")
out["B_send"] = {"ok": r2.get("ok"), "message": r2.get("message"), "token": r2.get("token")}
Path(__file__).parent.joinpath("src", "two_way_real.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=1)[:5000])

# ---- C: forward lai can da co (gia moi) -> tin 'giong' that cua bot (intake.feat_intake.send_duplicate_notice) ----
import asyncio
from intake import review_queue
from intake import feat_intake
base = db.get_listing(ids["L24"]); p0 = copy.deepcopy(base["parsed"])
p1 = copy.deepcopy(p0); p1["price_vnd"] = 10_800_000.0           # cung can, gia moi
_cl = db.create_listing(B, raw_text="Coral Bay Suites 905 Sơn Trà 2PN view biển. Giá 10.8tr. LH 0900000101", status="submitted",
                        photos=list(base.get("photos") or [])[:5], parsed=p1, lenient=True)
nid = _cl[0] if isinstance(_cl, (tuple, list)) else _cl
hold = review_queue.notice_duplicate(B, nid)
sent = []
class _Bot:
    async def send_message(self, chat_id, text, parse_mode=None, reply_markup=None, **k):
        rows = [[b.text for b in r] for r in (reply_markup.inline_keyboard if reply_markup else [])]
        sent.append({"text": text, "rows": rows})
        class M: message_id = 1
        return M()
if hold:
    asyncio.run(feat_intake.send_duplicate_notice(_Bot(), B, hold))
    for _m in sent: _m["text"] = _m["text"].replace("chị", "anh")
out["C_dup"] = {"hold": bool(hold), "sent": sent, "old": ids["L24"], "new": nid}
from core import schema
out["C_quality"] = {"old": schema.quality_score(p0, len(base.get("photos") or [])), "new": schema.quality_score(p1, 5),
                    "rows": [(r["label"], r["earned"], r["max"], r["ok"]) for r in schema.quality_rows(p0, len(base.get("photos") or []))][:30]}
Path(__file__).parent.joinpath("src", "two_way_real.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(out["C_dup"], ensure_ascii=False, indent=1)); print(out["C_quality"]["old"], out["C_quality"]["new"])


# ---- chup trang chia se /s/<token> + man chi tiet can that tren cung DB ----
if "--shoot" in sys.argv:
    import io, threading
    import server
    from PIL import Image
    from playwright.sync_api import sync_playwright
    server.DEV_MODE = True
    W, H = 390, 844
    OUT = Path(__file__).parent / "app_shots" / "two_way"; OUT.mkdir(parents=True, exist_ok=True)
    srv = server.Server(("127.0.0.1", 0), server.Handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
    BASE = "http://127.0.0.1:%d" % srv.server_address[1]
    src = (Path(__file__).parent / "shoot_app_b1.py").read_text(encoding="utf-8")
    FAKE_TG = src.split('FAKE_TG = """', 1)[1].split('"""', 1)[0]
    def ctx_for(br, scheme):
        c = br.new_context(viewport={"width": W, "height": H}, has_touch=True, is_mobile=True, device_scale_factor=600 / 390, color_scheme=scheme)
        c.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript", body=FAKE_TG.replace("%SCHEME%", scheme)))
        return c
    def save(pg, name, scheme):
        im = Image.open(io.BytesIO(pg.screenshot(type="png"))).convert("RGB").resize((600, 1298), Image.LANCZOS)
        im.save(OUT / (name + ("-toi" if scheme == "dark" else "") + ".jpg"), "JPEG", quality=80); print("ok", name, scheme)
    def app(pg, path):
        sep = "&" if "?" in path else "?"
        pg.goto("%s/v3%s%sdemo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (BASE, path, sep, B), wait_until="domcontentloaded"); pg.wait_for_timeout(2200)
    with sync_playwright() as p:
        br = p.chromium.launch()
        for scheme in ("light", "dark"):
            ctx = ctx_for(br, scheme); pg = ctx.new_page()
            for name, token in (("share-a", out["A_send"]["token"]), ("share-b", out["B_send"]["token"])):
                pg.goto("%s/s/%s" % (BASE, token), wait_until="domcontentloaded"); pg.wait_for_timeout(2200); save(pg, name, scheme)
            app(pg, "/listings/%s" % out["B_matches"]["ids"][0]); save(pg, "ct-b", scheme)
            app(pg, "/listings/%s" % out["C_dup"]["old"]); save(pg, "ct-c", scheme)
            ctx.close()
        br.close()
