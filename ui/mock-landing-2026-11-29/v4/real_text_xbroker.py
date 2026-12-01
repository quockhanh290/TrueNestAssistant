"""Lay chu + anh THAT cho 2 demo: lien moi gioi (m5) va diem chat luong (m4), tren bo demo (scripts/dev/seed_demo.py).
Ra: src/xbroker_real.json + app_shots/xb/*.jpg. Khong sua ma san pham.
Luong lien MG: MG A (900000101) dang tim cho khach K02 -> MG B (900000102) co can khop nhan DM 'Co lead moi' ->
B mo mini app /xbroker/<id> de xuat -> A nhan 'Co moi gioi phan hoi' -> bang de xuat /xbroker/board/<id>.
Luu y: bo demo khong co can nao cua MG B, nen script tao 1 can cho B (nhan ban L18) chi trong DB chup tam.
Chay: python real_text_xbroker.py [--shoot]"""
import os, sys, json, tempfile, copy, asyncio, io, threading
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "webapp"), str(ROOT / "scripts" / "dev")]
import seed_demo
res = seed_demo.seed(os.path.join(tempfile.mkdtemp(prefix="xb"), "demo.db"), quiet=True)
from core import config as _config
_config.WEBAPP_URL = "https://truenest.vn"
import db
from core import schema
from db import xbroker
A, O = 900000101, 900000102
ids = res["ids"]
out = {}

# ---- MG B co mot can Hai Chau 2PN 11,5tr (chi trong DB chup tam) ----
base = db.get_listing(ids["L18"]); p = copy.deepcopy(base["parsed"])
p.update(price_vnd=11_500_000.0, building_name="River View Tower", unit_number="1507")
_c = db.create_listing(O, raw_text="River View Tower 1507 Hải Châu 2PN full nội thất 11.5tr", status="submitted",
                       photos=list(base.get("photos") or [])[:5], parsed=p, lenient=True)
o_lid = _c[0] if isinstance(_c, (tuple, list)) else _c

# ---- A dang tim cho K02 (qua cung ham ma nut 'Dang tim' goi) ----
cid = ids["K02"]
post = xbroker.post_xbroker_request(A, cid, "bot")
rid = post.get("request_id")
out["post"] = {k: v for k, v in post.items() if k != "info"}
from broker_clients import feat_match
c = db.get_client(cid, broker_id=A)
out["confirm_prompt"] = {"summary": feat_match.xmatch.request_summary_line({"client_id": cid}), "client": c["name"]}
out["posted_text"] = feat_match.xpost_message(post, "anh")

# ---- DM cho MG B: ham that notify_matching_brokers voi bot gia ----
sent = []
class _Bot:
    async def send_message(self, chat_id, text, parse_mode=None, reply_markup=None, **k):
        rows = [[b.text for b in r] for r in (reply_markup.inline_keyboard if reply_markup else [])]
        sent.append({"chat_id": chat_id, "text": text, "rows": rows})
        class M: message_id = 1
        return M()
class _Ctx:
    bot = _Bot()
n = asyncio.run(feat_match.notify_matching_brokers(_Ctx(), rid))
out["lead_dm"] = [m for m in sent if m["chat_id"] == O]
out["lead_dm_count"] = n

# ---- B de xuat can (ham luu de xuat that), roi A nhan thong bao ----
db.match.save_propose_response(rid, O, [o_lid], match_scores={o_lid: 90})
try:
    db.match.submit_propose_response(rid, O)   # chot ban de xuat neu co ham rieng
except Exception as exc:
    out["submit_note"] = repr(exc)[:160]
sent.clear()
r = db.get_match_request(rid)
asyncio.run(feat_match._notify_new_response(_Ctx(), r, db.match.count_submitted_responses(rid) or 1))
out["poster_dm"] = [m for m in sent if m["chat_id"] == A]
out["ids"] = {"request": rid, "other_listing": o_lid, "client": cid}

# ---- diem chat luong: can chi co cac truong bot boc tu tin b1 ----
bp = {"property_type": "apartment", "bedrooms": 2.0, "district": "Sơn Trà", "area_m2": 65.0, "price_vnd": 12_000_000.0,
      "deposit_months": 1.0, "view": "sea", "furnishing": "full", "min_lease_months": 6.0, "primary_phone": "0901234567", "landlord_phone": "0901234567"}
src = db.get_listing(ids["L24"])
_q = db.create_listing(A, raw_text="Cho thuê căn hộ 2PN view biển Sơn Trà, 65m2, full nội thất. Giá 12tr/tháng. LH 0901234567",
                       status="submitted", photos=list(src.get("photos") or [])[:1], parsed=bp, lenient=True)
q_lid = _q[0] if isinstance(_q, (tuple, list)) else _q
ql = db.get_listing(q_lid)
out["quality"] = {"id": q_lid, "score": schema.quality_score(ql["parsed"], len(ql.get("photos") or []))[0],
                  "rows": [(r_["label"], r_["earned"], r_["max"], r_["ok"], r_["reason"]) for r_ in schema.quality_rows(ql["parsed"], len(ql.get("photos") or []))]}
Path(__file__).parent.joinpath("src", "xbroker_real.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: out[k] for k in ("post", "lead_dm", "poster_dm", "submit_note") if k in out}, ensure_ascii=False, indent=1)[:3500])
print("quality", out["quality"]["score"])

if "--shoot" in sys.argv:
    import server
    from PIL import Image
    from playwright.sync_api import sync_playwright
    server.DEV_MODE = True
    W, H = 390, 844
    OUT = Path(__file__).parent / "app_shots" / "xb"; OUT.mkdir(parents=True, exist_ok=True)
    srv = server.Server(("127.0.0.1", 0), server.Handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
    BASE = "http://127.0.0.1:%d" % srv.server_address[1]
    FAKE_TG = (Path(__file__).parent / "shoot_app_b1.py").read_text(encoding="utf-8").split('FAKE_TG = """', 1)[1].split('"""', 1)[0]
    def ctx_for(br, scheme):
        cx = br.new_context(viewport={"width": W, "height": H}, has_touch=True, is_mobile=True, device_scale_factor=600 / 390, color_scheme=scheme)
        cx.route("**/telegram-web-app.js", lambda r_: r_.fulfill(status=200, content_type="application/javascript", body=FAKE_TG.replace("%SCHEME%", scheme)))
        return cx
    def save(pg, name, scheme):
        im = Image.open(io.BytesIO(pg.screenshot(type="png"))).convert("RGB").resize((600, 1298), Image.LANCZOS)
        im.save(OUT / (name + ("-toi" if scheme == "dark" else "") + ".jpg"), "JPEG", quality=80); print("ok", name, scheme)
    def go(pg, broker, path):
        pg.goto("%s/v3%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (BASE, path, broker), wait_until="domcontentloaded"); pg.wait_for_timeout(2500)
    with sync_playwright() as pw:
        br = pw.chromium.launch()
        for scheme in ("light", "dark"):
            cx = ctx_for(br, scheme); pg = cx.new_page()
            go(pg, O, "/xbroker/%s" % rid); save(pg, "xb-propose", scheme)
            go(pg, A, "/xbroker/board/%s" % rid); save(pg, "xb-board", scheme)
            go(pg, A, "/listings/%s" % q_lid)
            pg.wait_for_timeout(800); save(pg, "q-chip", scheme)
            pg.evaluate("""() => { const b = document.createElement('button'); b.setAttribute('data-act','quality');
              (document.querySelector('.tn-detail') || document.body).appendChild(b); b.click(); }""")
            pg.wait_for_timeout(1200); save(pg, "q-sheet", scheme)
            cx.close()
        br.close()
