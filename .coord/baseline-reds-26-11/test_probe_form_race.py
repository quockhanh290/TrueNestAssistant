"""Do B1 (chập chờn): sau domcontentloaded, bao lâu mới có .tn-form ở /v2/listings/new; và count() ngay lúc đó bằng mấy."""
import sys, threading, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tests"))
import test_web_photo_upload as T
from playwright.sync_api import sync_playwright


def test_probe(monkeypatch, tmp_path):
    T._db(monkeypatch, tmp_path)
    monkeypatch.setattr(T.server, "DEV_MODE", True)
    srv = T.server.Server(("127.0.0.1", 0), T.server.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%s" % srv.server_address[1]
    out = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch(headless=True)
            for i in range(8):
                pg = b.new_page(viewport={"width": 390, "height": 844})
                pg.add_init_script("""window.__t={};document.addEventListener('DOMContentLoaded',()=>{__t.dcl=performance.now();__t.formAtDcl=!!document.querySelector('.tn-form');});
new MutationObserver(()=>{if(!__t.form&&document.querySelector('.tn-form'))__t.form=performance.now();}).observe(document,{subtree:true,childList:true});""")
                if i >= 4:
                    cdp = pg.context.new_cdp_session(pg); cdp.send("Emulation.setCPUThrottlingRate", {"rate": 6})
                pg.goto(base + "/v2/listings/new?demo=1&broker_id=" + str(T.BROKER), wait_until="domcontentloaded")
                t0 = time.perf_counter(); n0 = pg.locator(".tn-form").count()
                pg.locator(".tn-form").wait_for(timeout=10000)
                t = pg.evaluate("window.__t")
                out.append(("cpu6" if i >= 4 else "cpu1", n0, t.get("formAtDcl"), round(t.get("dcl", -1)), round(t.get("form", -1))))
                pg.close()
            b.close()
    finally:
        srv.shutdown()
    print("\nPROBE (count ngay sau DCL, ms tới khi có form):", out)
