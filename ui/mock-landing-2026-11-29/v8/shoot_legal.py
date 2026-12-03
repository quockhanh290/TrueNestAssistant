"""Chup hai trang Dieu khoan + Hoi dap: 390px (khung dau + ca trang) va desktop 1280px, vi/en, sang/toi -> shots_legal/."""
import pathlib
from playwright.sync_api import sync_playwright

V8 = pathlib.Path(__file__).resolve().parent
OUT = V8 / 'shots_legal'; OUT.mkdir(exist_ok=True)
with sync_playwright() as p:
    b = p.chromium.launch()
    for name, short in (('TrueNest-dieu-khoan.html', 'terms'), ('TrueNest-hoi-dap.html', 'faq')):
        url = (V8 / name).as_uri()
        for w, h, tag in ((390, 844, 'm390'), (1280, 860, 'd1280')):
            for lang in ('vi', 'en'):
                for sch in ('light', 'dark'):
                    if lang == 'en' and sch == 'dark':
                        continue
                    pg = b.new_page(viewport={'width': w, 'height': h}, device_scale_factor=2 if w < 500 else 1)
                    pg.goto('%s?lang=%s&scheme=%s' % (url, lang, sch))
                    if short == 'faq':  # mo cau hoi dau moi nhom de thay cau tra loi
                        pg.evaluate("document.querySelectorAll('.qa details:first-child').forEach(d=>d.open=true)")
                    over = pg.evaluate('document.documentElement.scrollWidth - innerWidth')
                    assert over <= 0, (name, w, 'tran ngang', over)
                    base = '%s-%s-%s-%s' % (short, tag, lang, sch)
                    pg.screenshot(path=str(OUT / (base + '.jpg')), quality=82)
                    if lang == 'vi' and sch == 'light':
                        pg.screenshot(path=str(OUT / (base + '-full.jpg')), full_page=True, quality=82)
                    pg.close()
    b.close()
print(sorted(x.name for x in OUT.iterdir()))
