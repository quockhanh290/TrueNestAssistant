"""Chup tung buoc cua moi demo dong (390px, sang): frame_<demo>_<NN>.png. Chay server that tren cong tam."""
import pathlib, sys, os, threading
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).resolve().parents[3]
OUT = pathlib.Path(__file__).resolve().parent / 'steps'
sys.path[:0] = [str(R), str(R / 'webapp'), str(R / 'tests')]
os.environ['RENTER_BOT_USERNAME'] = 'truenest_sale_stagingbot'
os.environ['BOT_USERNAME'] = 'truenest_assistant_stagingbot'
import _layout  # noqa
from webapp import server
srv = server.Server(('127.0.0.1', 0), server.Handler)
PORT = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
only = sys.argv[1:]
for f in OUT.glob('*.png'):
    if not only: f.unlink()
with sync_playwright() as p:
    br = p.chromium.launch()
    for scheme in ('light', 'dark'):
        pg = br.new_page(viewport={'width': 390, 'height': 844}, device_scale_factor=2)
        pg.goto(f'http://127.0.0.1:{PORT}/gioi-thieu?scheme={scheme}&lang=vi'); pg.wait_for_timeout(800)
        ids = pg.evaluate("[...document.querySelectorAll('.dm[data-demo]')].filter(e=>e.offsetParent).map(e=>e.dataset.demo)")
        for d in ids:
            if only and d not in only: continue
            n = pg.evaluate("(d)=>document.querySelector('.dm[data-demo=\"'+d+'\"]')._d.sc.steps.length", d)
            el = pg.query_selector(f'.dm[data-demo="{d}"]')
            for i in range(1, n + 1):
                st = pg.evaluate("([d,i])=>{var x=document.querySelector('.dm[data-demo=\"'+d+'\"]');x._d.stop();x._d.show(i);var s=x._d.sc.steps[i-1];if(s.k==='app')x._d.tab('app');x.scrollIntoView({block:'center'});return s.k}", [d, i])
                pg.wait_for_timeout(450)
                el.screenshot(path=str(OUT / f'{d}_{"sang" if scheme=="light" else "toi"}_{i:02d}_{st}.png'))
        pg.close()
    br.close()
srv.shutdown()
