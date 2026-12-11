"""LISTINGREPORT 11/12 mau: chup man chi tiet can THAT (webapp demo cuc bo, DB demo bia) roi chen the bao cao.

Chay (PowerShell, trong worktree):
    python scripts/dev/seed_demo.py --db .coord/listingreport-2026-12-11/demo.db
    (tat GROUPGATE_ENABLED trong DB demo do), roi:
    $env:BOT_DB_PATH=...demo.db; $env:WEBAPP_DEV="1"; $env:WEBAPP_PORT="8093"; python webapp/server.py
    python ui/mock-listingreport-2026-12-11/shoot.py
So lieu trong the la so BIA cho mau, khong phai so do.
"""
import os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "http://localhost:8093/v3/listings/tg:042c262dbf69?demo=1&broker_id=900000101"
CSS = open(os.path.join(HERE, "report.css"), encoding="utf-8").read()

JS = r"""
(args) => {
  const [kind, css] = args;
  const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
  const I = window.TrueNestUI.ICON, esc = window.TrueNestUI.esc;
  const ic = (n, s) => (I[n] ? I[n](s || 20) : '');
  const MAX = 8;
  function row(icon, t, sub, n, unit, val, open) {
    const w = Math.round(val * 100 / MAX);
    return '<div class="lr-row' + (open ? ' open' : '') + '">' + ic(icon) + '<span class="lr-t">' + t + (sub ? '<small>' + sub + '</small>' : '') + '</span>' +
      '<span class="lr-n">' + n + (unit ? '<small>' + unit + '</small>' : '') + '</span></div><div class="lr-bar"><i style="width:' + w + '%"></i></div>';
  }
  const ch = '<div class="lr-ch">' + [['Gọi', 2, '--b-primary'], ['Telegram', 1, '--brand-tg'], ['Zalo', 2, '--brand-zalo'], ['WhatsApp', 0, '--brand-wa']]
    .map(c => '<div><b>' + c[1] + '</b><span><i style="background:var(' + c[2] + ')"></i>' + c[0] + '</span></div>').join('') + '</div>';
  const rowsFull = row('send', 'Đã gửi tới', '', '8', 'khách', 8, true) +
    row('eye', 'Mở link xem căn', '75% số khách đã gửi', '6', 'khách', 6) +
    row('phone', 'Bấm liên hệ bạn', '4 khách, 5 lượt bấm', '5', 'lượt', 5) + ch +
    row('calendarClock', 'Lịch xem', '', '2', '', 2) +
    row('check', 'Chốt thuê', '', '1', 'deal', 1);
  const tn = '<div class="lr-tn">' + ic('userCheck', 18) + '<span><b>3/8 khách</b> do TrueNest giới thiệu qua bot khách thuê</span></div>';
  const seg = '<span class="lr-seg"><span>7 ngày</span><span class="on">30 ngày</span><span>Tất cả</span></span>';
  const note = '<p class="lr-note">Link gửi nhiều căn: khách mở link được tính cho mọi căn trong link.</p>';
  let html = '';
  if (kind === 'premium') {
    html = '<div class="lr-sec"><b>Hiệu quả của căn</b>' + seg + '</div><div class="lr-card">' + rowsFull + tn + '</div>' + note;
  } else if (kind === 'free') {
    html = '<div class="lr-sec"><b>Hiệu quả của căn</b><span class="lr-pchip">' + ic('crown', 13) + 'Premium</span></div>' +
      '<div class="lr-card lr-lock">' + row('send', 'Đã gửi tới', '', '8', 'khách', 8, true) + row('eye', 'Mở link xem căn', '', '6', 'khách', 6) + row('phone', 'Bấm liên hệ bạn', '', '5', 'lượt', 5) + row('calendarClock', 'Lịch xem', '', '2', '', 2) + row('check', 'Chốt thuê', '', '1', 'deal', 1) + '<div class="lr-over">' + ic('lock', 26).replace('<svg', '<svg class="lk"') +
      '<p>Xem bao nhiêu khách mở link, bấm gọi, Telegram, Zalo, WhatsApp, đặt lịch xem và chốt thuê từ căn này.</p>' +
      '<button type="button" class="lr-btn">Xem gói Premium</button></div></div>';
  } else if (kind === 'empty') {
    html = '<div class="lr-sec"><b>Hiệu quả của căn</b>' + seg + '</div><div class="lr-card"><div class="lr-empty"><b>Chưa gửi căn này cho khách nào</b>' +
      'Gửi căn cho khách hợp để xem ai mở link, ai liên hệ bạn.</div></div>';
  }
  if (kind === 'b-row' || kind === 'b-screen') {
    const work = document.querySelector('.tn-detail-work');
    const r = '<a class="tn-r" href="#">' + ic('chart', 22) + '<span class="tn-r__t"><b>Hiệu quả của căn</b><small>8 khách · 6 mở link · 1 deal</small></span>' + ic('chevron', 16) + '</a>';
    work.insertAdjacentHTML('afterbegin', r);
    const act = document.querySelector('[data-act-sec]'); if (act) act.hidden = true;
    document.querySelectorAll('.tn-activity').forEach(e => e.remove());
    if (kind === 'b-screen') {
      const det = document.querySelector('.tn-detail');
      const cl = [['Sarah Nguyen', 'Mở 3 lần · Zalo · Lịch xem 14/12', 'hôm nay'], ['Daniel Park', 'Mở 1 lần · Gọi', '2 ngày'], ['Linh Trần', 'Mở 2 lần · chưa liên hệ', '3 ngày'], ['Minh Hoàng', 'Chưa mở link', '5 ngày']];
      det.innerHTML = '<div class="lr-head"><h1>Hiệu quả của căn</h1><p>2PN Mỹ Khê · 14 triệu/tháng</p></div>' +
        '<div class="lr-sec" style="margin-top:14px"><b>30 ngày qua</b>' + seg + '</div><div class="lr-card">' + rowsFull + tn + '</div>' +
        '<div class="lr-sec"><b>Khách của bạn đã nhận căn</b></div><div class="lr-cl">' +
        cl.map(c => '<a href="#">' + window.TrueNestUI.avatar(c[0], 40) + '<span class="b"><b>' + c[0] + '</b><small>' + c[1] + '</small></span><span class="d">' + c[2] + '</span></a>').join('') + '</div>' + note +
        '<div style="height:24px"></div>';
      document.querySelectorAll('body *').forEach(e => { const cs = getComputedStyle(e); if (cs.position === 'fixed' && e.getBoundingClientRect().top > 600) e.style.display = 'none'; });
      window.scrollTo(0, 0);
      return 0;
    }
    return work.getBoundingClientRect().top + scrollY - 260;
  }
  const act = document.querySelector('[data-act-sec]');
  document.querySelectorAll('.tn-activity').forEach(e => e.remove());
  act.insertAdjacentHTML('beforebegin', html); act.remove();
  const sec = document.querySelector('.lr-sec');
  return sec.getBoundingClientRect().top + scrollY - 120;
}
"""

SHOTS = [("premium", "dark", "01-A-trong-chi-tiet-premium-toi"), ("premium", "light", "02-A-trong-chi-tiet-premium-sang"),
         ("free", "dark", "03-A-mien-phi-khoa-toi"), ("free", "light", "04-A-mien-phi-khoa-sang"),
         ("empty", "dark", "05-A-chua-gui-khach-toi"),
         ("b-row", "dark", "06-B-dong-trong-chi-tiet-toi"), ("b-screen", "dark", "07-B-man-rieng-toi")]

with sync_playwright() as pw:
    br = pw.chromium.launch()
    for kind, scheme, name in SHOTS:
        ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, color_scheme=scheme)
        pg = ctx.new_page()
        pg.goto(URL.replace("?", "?scheme=%s&" % scheme))
        pg.wait_for_selector(".tn-detail-work", timeout=30000)
        pg.wait_for_timeout(1200)
        y = pg.evaluate(JS, [kind, CSS])
        pg.evaluate("y => window.scrollTo(0, y)", max(0, y))
        pg.wait_for_timeout(400)
        pg.screenshot(path=os.path.join(HERE, name + ".png"))
        print("shot", name, scheme, pg.evaluate("document.documentElement.getAttribute('data-scheme')"))
        ctx.close()
    br.close()
