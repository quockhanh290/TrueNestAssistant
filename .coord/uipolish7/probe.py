import os, pathlib, sys, tempfile, json
os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="up7p_"), "t.db"))
ROOT = pathlib.Path(r"D:\TrueNest\TrueNestUI6")
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi")); sys.path.insert(0, str(ROOT / "webapp"))
import db
from mt_harness import Harness, Mini
OUT = pathlib.Path(r"D:\TrueNest\TrueNestAssistant\.coord\uipolish7")
def test_p(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path); me = h.broker(9020)
    thin = db.create_listing(me, status="submitted", photo_file_ids=["x"], raw_text="c", parsed={"district": "Sơn Trà", "building_name": "Thin"}, missing_fields=["price_vnd"])
    lid = h.listing(me, "A"); cid = h.client(me, name="Khách Thử 02"); res = {}
    for i in range(2):
        res["send%d" % i] = str(h.web_send(me, cid, [lid], lang="vi", template="greet"))[:200]
    m = Mini(h, me)
    try:
        m.open("/dashboard"); m.settle(700)
        T = """() => [...document.querySelectorAll('.view:not([hidden]) .tn-nt')].map(e=>{const b=e.getBoundingClientRect();const cs=getComputedStyle(e);const hint=e.querySelector('.tn-hint');const nh=e.querySelector('.tn-nh');
          return {lab:e.querySelector('.tn-nh span').textContent, top:Math.round(b.top), h:Math.round(b.height), bottom:Math.round(b.bottom), hint:hint.textContent, hintH:Math.round(hint.getBoundingClientRect().height), nhH:Math.round(nh.getBoundingClientRect().height), numH:Math.round(e.querySelector('.tn-num').getBoundingClientRect().height), tag:e.tagName, pad:cs.padding, ai:getComputedStyle(e.parentElement).alignItems}})"""
        res["dash_tiles"] = m.page.evaluate(T)
        m.open("/shares"); m.settle(700)
        res["shares_tiles"] = m.page.evaluate(T)
        res["shares_cards"] = m.page.evaluate("""() => [...document.querySelectorAll('.view:not([hidden]) .tn-sh')].map(e=>e.querySelector('.tn-sh__t').innerText)""")
        m.page.screenshot(path=str(OUT / "shots" / "shares.png"), full_page=True)
        m.open("/send/clients"); m.settle(700); res["noids"] = {"path": m.path(), "text": m.page.inner_text("body")[:300]}
        m.open("/tools/templates"); m.settle(700); res["tpl"] = m.page.inner_text("body")[:900]
        m.open("/profile/notifications"); m.settle(700)
        res["donut"] = m.page.evaluate("""() => {const v=document.querySelector('.view:not([hidden])');const svg=v.querySelector('svg');const sb=svg.getBoundingClientRect();
          const arc=svg.querySelector('.tn-arc');const sw=getComputedStyle(arc).strokeWidth;
          const ts=[...svg.querySelectorAll('text')].map(t=>{const r=t.getBoundingClientRect();return {txt:t.textContent,l:r.left-sb.left,r:r.right-sb.left,t:r.top-sb.top,b:r.bottom-sb.top,fs:getComputedStyle(t).fontSize}});
          return {sw, ts, vb:[sb.width,sb.height], n:svg.querySelectorAll('.tn-arc').length}}""")
        m.page.screenshot(path=str(OUT / "shots" / "notif.png"), full_page=True)
        m.open("/listings/%s" % thin); m.settle(900)
        res["detail"] = m.page.evaluate("""() => {const v=document.querySelector('.view:not([hidden])');
          const unk=[...v.querySelectorAll('[data-field]')].filter(x=>/Không xác định|Chưa rõ/.test(x.textContent)).map(x=>({f:x.getAttribute('data-field'),tag:x.tagName,txt:x.textContent.trim().slice(0,40),tip:!!x.getAttribute('data-tip'),cls:x.className}));
          const hint=v.querySelector('.tn-map-hint');const hr=hint&&hint.getBoundingClientRect();
          const desc=v.querySelector('.tn-description');const dr=desc&&desc.getBoundingClientRect();const dd=desc&&desc.querySelector('[data-desc]').getBoundingClientRect();
          const sec=[...v.querySelectorAll('.tn-sec')].find(s=>s.textContent.trim()==='Mô tả');
          const row=v.querySelector('[data-field="electricity_price"]');const lab=row&&row.getBoundingClientRect();
          const lb=row&&row.querySelector('b,span');
          return {unk,hint:hint&&{l:Math.round(hr.left),text:hint.textContent,fs:getComputedStyle(hint).fontSize,pad:getComputedStyle(hint).padding},desc:desc&&{l:Math.round(dr.left),textL:Math.round(dd.left),pad:getComputedStyle(desc).padding,fs:getComputedStyle(desc).fontSize},secL:sec&&Math.round(sec.getBoundingClientRect().left),rowL:lab&&Math.round(lab.left),rowLabL:lb&&Math.round(lb.getBoundingClientRect().left),rowHtml:row&&row.outerHTML.slice(0,600)}}""")
        m.page.screenshot(path=str(OUT / "shots" / "detail_thin.png"), full_page=True)
        fields = [u["f"] for u in res["detail"]["unk"]]
        res["fieldopen"] = {}
        for f in fields:
            m.open("/listings/%s/edit?field=%s" % (thin, f)); m.settle(700)
            res["fieldopen"][f] = m.page.evaluate("""(f) => {const v=document.querySelector('.view:not([hidden])');const el=v.querySelector('[name="'+f+'"]')||v.querySelector('[data-field="'+f+'"]');const a=document.activeElement;
              return {exists:!!el, active:a?(a.getAttribute('name')||a.tagName):null, inview: el? (el.getBoundingClientRect().top<844 && el.getBoundingClientRect().bottom>0):null}}""", f)
        m.open("/listings/%s/post" % lid); m.settle(900)
        res["langs"] = m.page.evaluate("""() => {const v=document.querySelector('.view:not([hidden])');const c=v.querySelector('[data-langs]');const cs=getComputedStyle(c);
          return {sw:c.scrollWidth,cw:c.clientWidth,ov:cs.overflowX,disp:cs.display,flexWrap:cs.flexWrap,gap:cs.gap,chips:[...c.children].map(e=>{const r=e.getBoundingClientRect();return [e.textContent.trim(),Math.round(r.left),Math.round(r.right),Math.round(r.height)]}),cls:c.className}}""")
        m.page.screenshot(path=str(OUT / "shots" / "post.png"), full_page=True)
        res["avatar"] = m.page.evaluate("""() => ['Khách Thử 02','Thu Hà','Lan','Anh 2','Nguyễn Văn 3','2BR','Phòng 101 B','', '12'].map(n=>[n,TrueNestUI.avatar(n).replace(/<[^>]+>/g,'')])""")
    finally:
        m.close()
    (OUT / "probe.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
