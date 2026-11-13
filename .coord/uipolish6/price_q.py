"""Scratch: does a listing with no price put '?' in the message that reaches the client? web preview + web send + bot copy."""
import os, pathlib, sys, tempfile, json
os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="up6c_"), "t.db"))
ROOT = pathlib.Path(r"D:\TrueNest\TrueNestAssistant")
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi")); sys.path.insert(0, str(ROOT / "webapp"))
import db
from db import send_rules
from mt_harness import Harness

def test_price(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    me = h.broker(9010)
    noprice = db.create_listing(me, status="submitted", photo_file_ids=["p"], raw_text="x", parsed={"district": "Sơn Trà", "building_name": "NoPrice", "bedrooms": 2.0, "area_m2": 50.0}, missing_fields=["price_vnd"])
    good = h.listing(me, "Good")
    cid = h.client(me)
    out = {}
    for lang in ("vi", "en", "ko", "zh", "ru"):
        pv = send_rules.preview_send(me, [noprice, good], cid, lang=lang)
        out["preview_" + lang] = pv.get("text") or pv.get("refusal")
    code, body = h.web_send(me, cid, [noprice, good], lang="vi")
    out["web_send_vi"] = [code, (body or {}).get("message") if isinstance(body, dict) else body]
    code, body = h.web_send(me, cid, [noprice], lang="vi", template="short")
    out["web_send_short"] = [code, (body or {}).get("message") if isinstance(body, dict) else body]
    try:
        h.compose(me, cid, [noprice, good], "vi")
        msg, others = h.copy(me)
        out["bot_copy"] = msg
    except Exception as e:
        out["bot_copy"] = "ERR %r" % (e,)
    (ROOT / ".coord" / "uipolish6" / "price_q.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
