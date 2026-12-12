"""LISTINGREPORT 11/12 mau: nut chia se tren trang /m/ (Khanh Q2: «Them nut chia se tren /m/»).

Chup trang /m/ THAT (webapp demo cuc bo), chen nut + bang chia se. Chay nhu shoot.py (may chu demo cong 8093), roi:
    python ui/mock-listingreport-2026-12-11/shoot_share.py
"""
import glob, os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "http://localhost:8093/m/demo_mg_yen"

CSS = r"""
.sh-icon{display:inline-flex;align-items:center;justify-content:center;width:44px;height:44px;border-radius:12px;border:1px solid var(--b-line);background:var(--b-surface);color:var(--b-ink);margin-left:8px;flex:none}
.sh-pill{position:absolute;right:calc(var(--gutter) + 76px);top:10px;z-index:1;height:30px !important;padding:0 10px !important;font-size:13px !important;border:1px solid var(--b-line);display:inline-flex;align-items:center;gap:6px;height:40px;padding:0 14px;border-radius:20px;background:var(--b-surface);color:var(--b-ink);font:600 14px var(--f-body);margin-right:8px;box-shadow:0 1px 2px color-mix(in srgb,var(--b-ink) 10%,transparent)}
.sh-act{display:flex;align-items:center}
.sh-icon.a2{width:auto;height:auto;padding:0;align-self:stretch;aspect-ratio:1;border-radius:var(--r-pill,999px)}
.sh-icon.a3{width:32px;height:32px;border:0;background:transparent;color:var(--b-ink-2);margin-left:4px}
.sh-dim{position:fixed;inset:0;background:var(--b-scrim);z-index:50}
.sh-sheet{position:fixed;left:0;right:0;bottom:0;z-index:51;background:var(--b-surface);border-radius:20px 20px 0 0;padding:10px 16px 28px}
.sh-grab{width:40px;height:4px;border-radius:2px;background:var(--b-line);margin:0 auto 14px}
.sh-sheet h3{margin:0 0 4px;font:700 18px/24px var(--f-body);color:var(--b-ink)}
.sh-sheet p{margin:0 0 14px;font:400 13px/18px var(--f-body);color:var(--b-ink-3);word-break:break-all}
.sh-grid{display:grid;grid-template-columns:repeat(4,1fr);gap:8px;margin-bottom:14px}
.sh-grid a{display:flex;flex-direction:column;align-items:center;gap:6px;font:500 13px var(--f-body);color:var(--b-ink);text-decoration:none}
.sh-grid i{display:flex;align-items:center;justify-content:center;width:52px;height:52px;border-radius:16px;color:var(--b-on-primary)}
.sh-copy{display:flex;align-items:center;justify-content:center;gap:8px;height:48px;border-radius:12px;background:var(--b-primary);color:var(--b-on-primary);font:600 16px var(--f-body)}
.sh-toast{position:fixed;left:50%;bottom:40px;transform:translateX(-50%);background:var(--b-ink);color:var(--b-bg);padding:10px 16px;border-radius:12px;font:500 14px var(--f-body);z-index:60;white-space:nowrap}
"""

JS = r"""
(args) => {
  const [kind, css] = args;
  const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
  const SH = '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3v12"/><path d="m7 8 5-5 5 5"/><path d="M5 13v6a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-6"/></svg>';
  const contact = document.querySelector('.mf-contact');
  if (kind === 'A2' || kind === 'A3') {
    const w = document.createElement('span'); w.className = 'sh-act'; contact.parentNode.insertBefore(w, contact); w.appendChild(contact);
    const h = Math.round(contact.getBoundingClientRect().height);
    w.insertAdjacentHTML('beforeend', '<button type="button" class="sh-icon ' + (kind === 'A2' ? 'a2' : 'a3') + '" aria-label="Chia sẻ trang"' + (kind === 'A2' ? ' style="height:' + h + 'px;width:' + h + 'px;border-radius:' + getComputedStyle(contact).borderRadius + '"' : '') + '>' + SH.replace(/20/g, '18') + '</button>');
    window.__h = h;
  }
  if (kind === 'A' || kind === 'sheet' || kind === 'toast') {
    const w = document.createElement('span'); w.className = 'sh-act'; contact.parentNode.insertBefore(w, contact); w.appendChild(contact);
    w.insertAdjacentHTML('beforeend', '<button type="button" class="sh-icon" aria-label="Chia sẻ trang">' + SH + '</button>');
  }
  if (kind === 'B') {
    const lang = document.querySelector('.kh-lang');
    lang.insertAdjacentHTML('beforebegin', '<a class="sh-pill" href="#">' + SH.replace(/20/g, '16') + '<span>Chia sẻ</span></a>');
  }
  if (kind === 'sheet') {
    const ch = [['Zalo', '--brand-zalo', 'Z'], ['Facebook', '--acc-blue', 'f'], ['WhatsApp', '--brand-wa', 'W'], ['Telegram', '--brand-tg', 'T']];
    document.body.insertAdjacentHTML('beforeend', '<div class="sh-dim"></div><div class="sh-sheet" role="dialog" aria-label="Chia sẻ trang"><div class="sh-grab"></div>' +
      '<h3>Chia sẻ trang của Nguyễn Hải Yến</h3><p>truenest.vn/m/demo_mg_yen</p><div class="sh-grid">' +
      ch.map(c => '<a href="#"><i style="background:var(' + c[1] + ');font:700 20px var(--f-body)">' + c[2] + '</i>' + c[0] + '</a>').join('') + '</div>' +
      '<div class="sh-copy">Chép link</div></div>');
  }
  if (kind === 'toast') document.body.insertAdjacentHTML('beforeend', '<div class="sh-toast">Đã chép link trang.</div>');
  return 0;
}
"""

SHOTS = [("A2", "light", "s07-PA-A2-nut-bang-lien-he-sang"), ("A2", "dark", "s08-PA-A2-nut-bang-lien-he-toi"),
         ("A3", "light", "s09-PA-A3-chi-icon-khong-vien-sang"),
         ("A", "light", "s01-PA-A-nut-canh-lien-he-sang"), ("A", "dark", "s02-PA-A-nut-canh-lien-he-toi"),
         ("B", "light", "s03-PA-B-nut-tren-thanh-dau-sang"),
         ("sheet", "light", "s04-bang-chia-se-sang"), ("sheet", "dark", "s05-bang-chia-se-toi"),
         ("toast", "light", "s06-da-chep-link-sang")]

for old in glob.glob(os.path.join(HERE, "s0*.png")):
    os.remove(old)
with sync_playwright() as pw:
    br = pw.chromium.launch()
    for kind, scheme, name in SHOTS:
        ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, color_scheme=scheme)
        pg = ctx.new_page()
        pg.goto(URL)
        pg.wait_for_selector(".mf-contact", timeout=30000)
        pg.wait_for_timeout(1500)
        pg.evaluate(JS, [kind, CSS])
        pg.wait_for_timeout(500)
        pg.screenshot(path=os.path.join(HERE, name + ".png"))
        print("shot", name, pg.evaluate("window.__h || ''"))
        ctx.close()
    br.close()
