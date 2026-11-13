"""Scratch measurement 2 (read-only on product code)."""
import os, pathlib, sys, tempfile, json
os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="up6b_"), "t.db"))
ROOT = pathlib.Path(r"D:\TrueNest\TrueNestAssistant")
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi")); sys.path.insert(0, str(ROOT / "webapp"))
import db
from mt_harness import Harness, Mini
OUT = ROOT / ".coord" / "uipolish6" / "shots"

def test_shoot2(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    me = h.broker(9002)
    lid = db.create_listing(me, status="submitted", photo_file_ids=["p"], raw_text="x", parsed={"district": "Sơn Trà", "building_name": "Amen", "price_vnd": 9e6, "bedrooms": 2.0, "area_m2": 60.0, "amenities": ["Hồ bơi", "Phòng gym", "Bếp đầy đủ"], "available_from": "2026-10-19"}, missing_fields=[])
    l2 = h.listing(me, "Dup"); l3 = h.listing(me, "Dup")
    cid = h.client(me, name="Khách Thử 02")
    c, b1 = h.web_send(me, cid, [lid]); c2, b2 = h.web_send(me, cid, [lid])
    free = h.broker(9003, tier="free")
    fl = h.listing(free, "FreeL")
    res = {"share_codes": [c, c2], "share_keys": list(b1)[:8] if isinstance(b1, dict) else str(b1)[:100]}
    m = Mini(h, me)
    try:
        m.open(f"/listings/{lid}/edit"); m.settle(600)
        res["edit"] = m.page.evaluate("""() => {
          const v = document.querySelector('.view:not([hidden])');
          const sel = [...v.querySelectorAll('.tn-chip[aria-pressed=true],.tn-chip[aria-selected=true],[data-tag]')].map(e=>e.textContent.trim());
          const sugg = [...v.querySelectorAll('[data-suggest],.tn-suggest .tn-chip, .tn-fr__sug *')].map(e=>e.textContent.trim());
          const date = v.querySelector('input[type=date]');
          const rows = [...v.querySelectorAll('.tn-fr')].slice(0,12).map(r=>{const b=r.getBoundingClientRect();const cs=getComputedStyle(r);return [Math.round(b.left),Math.round(b.right),cs.borderBottomWidth,cs.marginLeft,cs.marginRight,cs.paddingLeft]});
          const save = [...document.querySelectorAll('button')].filter(b=>/Lưu thay đổi/.test(b.textContent)).map(b=>({dis:b.disabled,op:getComputedStyle(b).opacity,bg:getComputedStyle(b).backgroundColor,cls:b.className}));
          return {sel, sugg:sugg.slice(0,40), date: date&&{v:date.value, lang:document.documentElement.lang, loc:navigator.language}, rows, save, html: v.innerHTML.match(/Gợi ý.{0,400}/s)?.[0]?.slice(0,400)};
        }""")
        m.page.screenshot(path=str(OUT / "edit_amen.png"), full_page=False)
        m.open("/shares"); m.settle(600); m.page.screenshot(path=str(OUT / "shares2.png"), full_page=True)
        res["shares_text"] = m.page.inner_text("body")[:700]
        m.open("/clients"); m.settle(500); res["clients_text"] = m.page.inner_text("body")[:300]
        m.page.screenshot(path=str(OUT / "clients2.png"))
    finally:
        m.close()
    mf = Mini(h, free)
    try:
        mf.open("/dashboard"); mf.settle(800); mf.page.screenshot(path=str(OUT / "dash_free.png"), full_page=True)
        res["dash_free"] = mf.page.inner_text("body")[:900]
        mf.open("/viewings"); mf.settle(800); res["viewings_free"] = mf.page.inner_text("body")[:500]
        mf.open("/profile/notifications"); mf.settle(500)
    finally:
        mf.close()
    (OUT / "log2.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
