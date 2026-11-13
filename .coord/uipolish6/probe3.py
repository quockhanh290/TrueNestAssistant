import os, pathlib, sys, tempfile, json
os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="up6d_"), "t.db"))
ROOT = pathlib.Path(r"D:\TrueNest\TrueNestAssistant")
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi")); sys.path.insert(0, str(ROOT / "webapp"))
import db
from mt_harness import Harness, Mini
def test_p(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path); me = h.broker(9020)
    thin = db.create_listing(me, status="submitted", photo_file_ids=["x"], raw_text="c", parsed={"district": "Sơn Trà", "building_name": "Thin"}, missing_fields=["price_vnd"])
    lid = h.listing(me, "A"); res = {}
    m = Mini(h, me)
    try:
        m.open("/dashboard"); m.settle(600)
        res["tiles"] = m.page.evaluate("() => [...document.querySelectorAll('.view:not([hidden]) .tn-stat')].map(e=>{const b=e.getBoundingClientRect();return [e.className, Math.round(b.top),Math.round(b.height)]})")
        res["tiles_alt"] = m.page.evaluate("() => [...document.querySelectorAll('.view:not([hidden]) [class*=tile], .view:not([hidden]) [class*=stat]')].slice(0,12).map(e=>{const b=e.getBoundingClientRect();return [e.className.slice(0,40), Math.round(b.top),Math.round(b.height)]})")
        m.open(f"/listings/{lid}/post"); m.settle(600)
        res["langbar"] = m.page.evaluate("""() => {const v=document.querySelector('.view:not([hidden])');
          const c=[...v.querySelectorAll('[role=tab],.tn-chip,.tn-tab')].filter(e=>/Tiếng Việt|English|한국어|中文|Русский/.test(e.textContent));
          const sc=c.length?c[0].parentElement:null;
          return {n:c.length, texts:c.map(e=>e.textContent.trim()), rights:c.map(e=>Math.round(e.getBoundingClientRect().right)), sw: sc&&sc.scrollWidth, cw: sc&&sc.clientWidth, ov: sc&&getComputedStyle(sc).overflowX}}""")
        m.open("/profile/notifications"); m.settle(500)
        res["donut"] = m.page.evaluate("""() => {const v=document.querySelector('.view:not([hidden])');const d=v.querySelector('.tn-dn, .tn-donut');
          if(!d) return null; const kids=[...d.querySelectorAll('*')].filter(e=>/đang bật/.test(e.textContent)&&e.children.length===0);
          const b=d.getBoundingClientRect(); return {donut:[Math.round(b.width),Math.round(b.height)], label: kids.map(e=>{const r=e.getBoundingClientRect();return [Math.round(r.left-b.left),Math.round(r.right-b.left),getComputedStyle(e).fontSize]})}}""")
        m.open(f"/listings/{thin}"); m.settle(700)
        res["detail"] = m.page.evaluate("""() => {const v=document.querySelector('.view:not([hidden])');
          const out={};
          for (const t of ['Mô tả','Thêm tên đường']) { const e=[...v.querySelectorAll('*')].find(x=>x.children.length===0 && x.textContent.includes(t)); if(e){const p=e.closest('.tn-card, .tn-rows, section, div'); const r=e.getBoundingClientRect(); const pr=(e.parentElement.closest('[class*=card],[class*=rows]')||e.parentElement).getBoundingClientRect(); out[t]={left:Math.round(r.left), parentLeft:Math.round(pr.left), cls:e.className, pcls:e.parentElement.className}} }
          out.unknown = [...v.querySelectorAll('*')].filter(x=>x.children.length===0 && x.textContent.trim()==='Không xác định').length;
          const g=v.querySelector('.tn-specs, .tn-grid, [class*=spec]'); if(g){const r=g.getBoundingClientRect(); out.specs={h:Math.round(r.height), sh:g.scrollHeight, ov:getComputedStyle(g).overflow, cls:g.className}}
          return out}""")
    finally:
        m.close()
    (ROOT/".coord/uipolish6/probe3.json").write_text(json.dumps(res,ensure_ascii=False,indent=1),encoding="utf-8")
