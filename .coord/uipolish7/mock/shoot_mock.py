"""Mock shots for UIPOLISH7: real app on the base tree (UI6, e4f6515), proposal injected as CSS using real tokens only
(no hex) plus tiny DOM edits that stand in for the Codex change. Both schemes forced through data-scheme on <html>.
Run: pytest -p no:cacheprovider shoot_mock.py"""
import os, pathlib, sys, tempfile
os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="up7m_"), "t.db"))
ROOT = pathlib.Path(r"D:\TrueNest\TrueNestUI6")
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "multi")); sys.path.insert(0, str(ROOT / "webapp"))
import db
from mt_harness import Harness, Mini
OUT = pathlib.Path(r"D:\TrueNest\TrueNestAssistant\.coord\uipolish7\mock")


def scheme(m, s):
    m.page.evaluate("s => document.documentElement.setAttribute('data-scheme', s)", s)
    m.settle(200)


def test_mock(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path); me = h.broker(9301)
    lid = h.listing(me, "Post")
    thin = db.create_listing(me, status="submitted", photo_file_ids=["x"], raw_text="c",
                            parsed={"district": "Sơn Trà", "building_name": "Thin", "property_type": "apartment"}, missing_fields=["price_vnd"])
    cid = h.client(me, name="Khách Thử 02")
    a, b, c = h.listing(me, "Sa"), h.listing(me, "Sb"), h.listing(me, "Sc")
    h.web_send(me, cid, [a], lang="vi", template="greet"); h.web_send(me, cid, [b, c], lang="vi", template="greet")
    m = Mini(h, me)
    try:
        for s in ("light", "dark"):
            # 1. language bar: before / after
            m.open("/listings/%s/post" % lid); m.settle(800); scheme(m, s)
            m.page.screenshot(path=str(OUT / f"1-lang-before-{s}.png"), clip={"x": 0, "y": 0, "width": 390, "height": 260})
            m.page.add_style_tag(content="[data-langs].tn-chips{flex-wrap:wrap;overflow:visible;row-gap:var(--s-2,8px)}")
            m.settle(200)
            m.page.screenshot(path=str(OUT / f"1-lang-after-{s}.png"), clip={"x": 0, "y": 0, "width": 390, "height": 260})
            # 2. detail: Chua co + and 14 px margins
            m.open("/listings/%s" % thin); m.settle(900); scheme(m, s)
            top = m.page.evaluate("() => { const e = [...document.querySelectorAll('.view:not([hidden]) .tn-subhead')].find(x => /Điều kiện/.test(x.textContent)); return Math.round(e.getBoundingClientRect().top + window.scrollY - 6); }")
            m.page.screenshot(path=str(OUT / f"2-detail-before-{s}.png"), full_page=True, clip={"x": 0, "y": top, "width": 390, "height": 520})
            m.page.add_style_tag(content=".tn-map-hint,.tn-description{padding-left:14px;padding-right:14px}.tn-description{padding-top:12px;padding-bottom:12px}.tn-map-hint{margin-top:8px}.tn-row__val.is-add{color:var(--c-accent)}")
            m.page.evaluate("""() => { document.querySelectorAll('.view:not([hidden]) .tn-row__val').forEach(e => { if (/Không xác định/.test(e.textContent)) { e.textContent = '+ Chưa có'; e.classList.add('is-add'); } });
               const d = document.querySelector('.view:not([hidden]) [data-desc]'); if (d && /Không xác định/.test(d.textContent)) { d.textContent = '+ Chưa có'; d.style.color = 'var(--c-accent)'; } }""")
            m.settle(200)
            m.page.screenshot(path=str(OUT / f"2-detail-after-{s}.png"), full_page=True, clip={"x": 0, "y": top, "width": 390, "height": 520})
            # 4. shares: before / after
            m.open("/shares"); m.settle(900); scheme(m, s)
            m.page.screenshot(path=str(OUT / f"4-shares-before-{s}.png"), clip={"x": 0, "y": 150, "width": 390, "height": 520})
            m.page.evaluate("""() => { const hs = [...document.querySelectorAll('.view:not([hidden]) .tn-sh .tn-sh__t .tn-hint')];
               const t = new Date(); const hm = t.toLocaleTimeString('vi-VN', {hour: '2-digit', minute: '2-digit', hour12: false, timeZone: 'Asia/Ho_Chi_Minh'});
               hs.forEach((e, i) => { e.textContent = 'tạo 31/10 ' + hm + ' · ' + (hs.length - i) + ' căn'; }); }""")
            m.settle(200)
            m.page.screenshot(path=str(OUT / f"4-shares-after-{s}.png"), clip={"x": 0, "y": 150, "width": 390, "height": 520})
            # 6. donut: before, option A (bigger ring, thinner stroke), option B (shorter label)
            m.open("/profile/notifications"); m.settle(900); scheme(m, s)
            m.page.screenshot(path=str(OUT / f"6-donut-before-{s}.png"), clip={"x": 0, "y": 40, "width": 390, "height": 420})
            m.page.add_style_tag(content=".tn-arc{stroke-width:10}")
            m.page.evaluate("""() => { document.querySelectorAll('.view:not([hidden]) .tn-arc').forEach(c => { c.setAttribute('r', '38'); c.setAttribute('stroke-dasharray', 'none'); });
               document.querySelectorAll('.view:not([hidden]) *').forEach(l => { if (l.children.length) return;
                 if (l.textContent.trim() === 'Lead phù hợp') l.textContent = 'Khách khớp căn đang có'; if (l.textContent.trim() === 'Lượt dùng thử') l.textContent = 'Sắp hết lượt thử miễn phí'; }); }""")
            m.settle(200)
            m.page.screenshot(path=str(OUT / f"6-donut-after-A-{s}.png"), clip={"x": 0, "y": 40, "width": 390, "height": 420})
            m.page.evaluate("""() => { document.querySelectorAll('.view:not([hidden]) .tn-arc').forEach(c => { c.setAttribute('r', '34'); });
               document.querySelectorAll('.view:not([hidden]) svg text.tn-axl').forEach(t => { t.textContent = 'bật'; }); }""")
            m.page.add_style_tag(content=".tn-arc{stroke-width:12}")
            m.settle(200)
            m.page.screenshot(path=str(OUT / f"6-donut-after-B-{s}.png"), clip={"x": 0, "y": 40, "width": 390, "height": 140})
    finally:
        m.close()
