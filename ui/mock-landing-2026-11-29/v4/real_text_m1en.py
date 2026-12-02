"""Chu THAT cua bot cho demo m1 ban moi (Khanh 01/12: mo dau bang chuyen tiep tin; man khong phai tieng Viet dung tieng Anh thay tieng Trung).
Cung can A cua real_text_two_way.py (nhan ban L24 Coral Bay, tang 12, 12,5tr). Ra: src/m1_en_real.json
  summary : ban tom tat truoc khi luu (core.utils._confirm_summary) kem nut
  notice  : 'Can vua dang hop N khach' (db.listing_match_notice)
  send_en : tin soan san gui khach tieng Anh (Emma Wilson, send_rules.prepare_send)
Khong sua ma san pham. Chay: python real_text_m1en.py"""
import os, sys, json, tempfile, time, copy
from pathlib import Path
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "webapp"), str(ROOT / "scripts" / "dev")]
import seed_demo
from core import config as _config
_config.WEBAPP_URL = "https://truenest.vn"
import db
from db import send_rules
from db.listing_match_notice import new_listing_match_notice
from core import utils
B, PN = 900000101, "anh"
res = seed_demo.seed(os.path.join(tempfile.mkdtemp(prefix="m1en"), "demo.db"), quiet=True)
ids = res["ids"]
RAW = "Coral Bay Suites 1204, Sơn Trà, 2PN view biển. Giá 12.5tr. LH 0900000101"
base = db.get_listing(ids["L24"]); p = copy.deepcopy(base["parsed"])
p.update(unit_number="1204", floor_number=12.0, price_vnd=12_500_000.0)
_cl = db.create_listing(B, raw_text=RAW, status="submitted", photos=list(base.get("photos") or [])[:5], parsed=p, lenient=True)
lid = _cl[0] if isinstance(_cl, (tuple, list)) else _cl
L = db.get_listing(lid)
text, kb = utils._confirm_summary(L, pn=PN, forward_source="Kênh Cho Thuê Đà Nẵng")
out = {"raw": RAW, "parsed": {k: v for k, v in p.items() if v not in (None, "", [], {})},
       "summary": {"text": text, "rows": [[b.text for b in r] for r in (kb.inline_keyboard if kb else [])]}}
notice = new_listing_match_notice(B, lid, time.time())
notice["text"] = notice["text"].replace("của chị:", "của anh:")
out["notice"] = notice
emma = None
for b in notice["buttons"]:
    if b["callback_data"].startswith("client:send:"):
        cid = b["callback_data"][len("client:send:"):].rsplit(":tg:", 1)[0]
        c = db.get_client(cid, broker_id=B)
        if (c or {}).get("language") == "en":
            emma = (b["text"], cid, c["name"]); break
out["emma_button"] = emma[0]
r = send_rules.prepare_send(B, [lid], emma[1], lang=None, pronoun=PN, template="greet")
out["send_en"] = {"ok": r.get("ok"), "message": r.get("message"), "client": emma[2]}
Path(__file__).parent.joinpath("src", "m1_en_real.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps({k: out[k] for k in ("summary", "emma_button", "send_en")}, ensure_ascii=False, indent=1))
