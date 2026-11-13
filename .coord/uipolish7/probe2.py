import os, pathlib, sys, tempfile, json
os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="up7q_"), "t.db"))
ROOT = pathlib.Path(r"D:\TrueNest\TrueNestUI6")
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi")); sys.path.insert(0, str(ROOT / "webapp"))
import db
from mt_harness import Harness, Mini
OUT = pathlib.Path(r"D:\TrueNest\TrueNestAssistant\.coord\uipolish7")
def test_p(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path); me = h.broker(9021)
    thin = db.create_listing(me, status="submitted", photo_file_ids=["x"], raw_text="c", parsed={"district": "Sơn Trà", "building_name": "Thin", "property_type": "apartment"}, missing_fields=["price_vnd"])
    res = {}
    m = Mini(h, me)
    try:
        m.open("/listings/%s" % thin); m.settle(900)
        res["rows"] = m.page.evaluate("""() => {const v=document.querySelector('.view:not([hidden])');
          return [...v.querySelectorAll('[data-field]')].map(x=>[x.getAttribute('data-field'),x.tagName,x.textContent.trim().slice(0,40),!!x.getAttribute('data-tip')]).concat([['DESC', v.querySelector('.tn-description') && v.querySelector('.tn-description').tagName, v.querySelector('[data-desc]').textContent, !!v.querySelector('.tn-description').getAttribute('data-tip')]])}""")
        for f in ["property_type", "pet_policy", "management_fee", "description", "price_vnd", "street", "ward"]:
            m.open("/listings/%s/edit?field=%s" % (thin, f)); m.settle(800)
            res["open_" + f] = m.page.evaluate("""(f) => {const v=document.querySelector('.view:not([hidden])');const a=document.activeElement;
              const named=v.querySelector('[name="'+f+'"]');
              const holder=[...v.querySelectorAll('*')].filter(e=>[...e.attributes].some(at=>at.value===f)).slice(0,4).map(e=>e.tagName+'.'+e.className+'['+[...e.attributes].filter(at=>at.value===f).map(at=>at.name).join()+']');
              return {active:a?(a.tagName+':'+(a.getAttribute('name')||a.getAttribute('data-chips')||a.className)):null, named:!!named, holder, scrollY: window.scrollY}}""", f)
    finally:
        m.close()
    (OUT / "probe2.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
