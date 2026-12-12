"""LISTINGREPORT 11/12 mau (luot 2): chup man chi tiet can THAT (webapp demo cuc bo, DB demo bia) roi chen bao cao.

Chay (PowerShell, trong worktree):
    python scripts/dev/seed_demo.py --db .coord/listingreport-2026-12-11/demo.db
    (dat GROUPGATE_ENABLED=false trong bang settings cua DB demo do), roi:
    $env:BOT_DB_PATH=...demo.db; $env:WEBAPP_DEV="1"; $env:WEBAPP_PORT="8093"; python webapp/server.py
    python ui/mock-listingreport-2026-12-11/shoot.py
So lieu trong anh la so BIA cho mau, khong phai so do. In ra be ngang the de so voi nhom dong.
"""
import glob, os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "http://localhost:8093/v3/listings/tg:042c262dbf69?demo=1&broker_id=900000101"
CSS = open(os.path.join(HERE, "report.css"), encoding="utf-8").read()

JS = r"""
(args) => {
  const [kind, css] = args;
  const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
  const UI = window.TrueNestUI, I = UI.ICON;
  const ic = (n, s) => (I[n] ? I[n](s || 20) : '');
  const MAX = 8;
  function row(icon, t, sub, n, unit, val, open) {
    const w = Math.round(val * 100 / MAX);
    return '<div class="lr-row' + (open ? ' open' : '') + '">' + ic(icon) + '<span class="lr-t">' + t + (sub ? '<small>' + sub + '</small>' : '') + '</span>' +
      '<span class="lr-n">' + n + (unit ? '<small>' + unit + '</small>' : '') + '</span></div><div class="lr-bar"><i style="width:' + w + '%"></i></div>';
  }
  const dot = c => '<i class="lr-dot" style="background:var(' + c + ')"></i>';
  const chInline = [['Gọi', 2, '--b-primary'], ['Telegram', 1, '--brand-tg'], ['Zalo', 2, '--brand-zalo'], ['WhatsApp', 0, '--brand-wa']]
    .map(c => '<span class="lr-chi">' + dot(c[2]) + c[0] + ' <b>' + c[1] + '</b></span>').join('');
  const funnel = row('send', 'Đã gửi tới', '', '8', 'khách', 8, true) +
    row('eye', 'Lượt xem', '6/8 khách đã xem', '32', 'lượt', 6) +
    row('phone', 'Liên hệ bạn', '4 khách', '5', 'lượt', 4) + '<div class="lr-chl">' + chInline + '</div>' +
    row('calendarClock', 'Lịch xem', '', '2', '', 2) +
    row('check', 'Chốt thuê', '', '1', 'deal', 1);
  const SRC = [['Zalo', 14, 3, '--brand-zalo'], ['Facebook', 9, 0, '--acc-blue'], ['Telegram', 5, 2, '--brand-tg'], ['WhatsApp', 2, 0, '--brand-wa'], ['Trang cá nhân', 1, 0, '--b-primary'], ['Không rõ', 1, 0, '--b-ink-3']];
  const src = '<div class="lr-card lr-src">' + SRC.map(x => '<div class="lr-srow"><span class="l">' + dot(x[3]) + x[0] + '</span><span class="v"><b>' + x[1] + '</b> xem · ' + (x[2] ? '<b>' + x[2] + '</b> liên hệ' : 'chưa liên hệ') + '</span>' +
    '<span class="lr-bar"><i style="width:' + Math.round(x[1] * 100 / 14) + '%;background:var(' + x[3] + ')"></i></span></div>').join('') + '</div>';
  const TIPS = [['target', 'Khách xem qua <b>Zalo</b> liên hệ nhiều nhất: 3 trên 14 lượt xem. Gửi căn này cho khách qua Zalo trước.'],
    ['alert', '<b>Facebook</b> mang 9 lượt xem nhưng chưa ai liên hệ. Bài đăng Facebook nên ghi rõ giá và thêm ảnh.'],
    ['clock', '<b>2 khách</b> chưa xem link sau 3 ngày. Nhắc lại họ.']];
  const tip = t => '<div class="lr-tip">' + ic(t[0], 18) + '<span>' + t[1] + '</span></div>';
  const tips = '<div class="lr-card lr-tips">' + TIPS.map(tip).join('') + '</div>';
  const U3 = window.TrueNestUI3;
  const TILES = [
    { icon: 'send', acc: 'blue', label: 'Đã gửi', value: '8', hint: 'khách, 2 chưa xem' },
    { icon: 'eye', acc: 'orange', label: 'Lượt xem', value: '32', hint: '6/8 khách đã xem', series: [0,1,0,2,1,0,0,3,1,0,2,4,1,0,0,1,2,0,1,3,5,2,1,0,2,1,0,3,2,1] },
    { icon: 'phone', acc: 'purple', label: 'Liên hệ', value: '5', hint: 'từ 4 khách', series: [0,0,0,1,0,0,0,0,1,0,0,1,0,0,0,0,0,0,0,1,0,0,0,0,1,0,0,0,0,0] },
    { icon: 'calendar', acc: 'teal', label: 'Lịch xem', value: '2', hint: '1 buổi sắp tới' },
    { icon: 'check', acc: 'green', label: 'Chốt thuê', value: '1', hint: 'deal' },
    { icon: 'userCheck', acc: 'red', label: 'Từ TrueNest', value: '3', hint: 'trên 8 khách đã gửi' }];
  const tiles = lock => '<div class="lr-oa' + (lock ? ' lr-lock' : '') + '">' + TILES.map((t, i) => '<div' + (lock && i > 2 ? ' class="lk"' : '') + '><span class="h">' + UI.tile(t.icon, t.acc, 22, 13) + '<span>' + (t.label === 'Từ TrueNest' ? 'TrueNest' : t.label) + '</span></span><b>' + t.value + '</b></div>').join('') + '</div>';
  const CH = [['Zalo', 2, '--brand-zalo'], ['Gọi', 2, '--b-primary'], ['Telegram', 1, '--brand-tg'], ['WhatsApp', 0, '--brand-wa']];
  const donut = () => {
    const tot = CH.reduce((x, c) => x + c[1], 0), R = 46, W = 16, C = 2 * Math.PI * R, gap = 3;
    let off = 0, segs = '';
    CH.filter(c => c[1]).forEach(c => { const len = C * c[1] / tot - gap;
      segs += '<circle r="' + R + '" cx="60" cy="60" fill="none" stroke="var(' + c[2] + ')" stroke-width="' + W + '" stroke-dasharray="' + len.toFixed(1) + ' ' + (C - len).toFixed(1) + '" stroke-dashoffset="' + (-off).toFixed(1) + '"><title>' + c[0] + ': ' + c[1] + ' lượt</title></circle>';
      off += C * c[1] / tot; });
    return '<svg class="lr-donut" viewBox="0 0 120 120" role="img" aria-label="Liên hệ theo kênh"><g transform="rotate(-90 60 60)">' + segs + '</g>' +
      '<text x="60" y="58" text-anchor="middle" class="n">' + tot + '</text><text x="60" y="76" text-anchor="middle" class="u">lượt</text></svg>';
  };
  const chCard = '<div class="lr-card lr-chk"><div class="lr-dn">' + donut() + '<div class="lg">' + CH.map(c => '<div>' + dot(c[2]) + '<span>' + c[0] + '</span><b>' + c[1] + '</b></div>').join('') + '</div></div></div>';
  const segBtns = '<div class="v3-seg" role="tablist">' + ['7 ngày', '30 ngày', 'Tất cả'].map((x, i) => '<button type="button" role="tab" aria-selected="' + (i === 1) + '">' + x + '</button>').join('') + '</div>';
  const tn = '<div class="lr-tn">' + ic('userCheck', 18) + '<span><b>3/8 khách</b> do TrueNest giới thiệu qua bot khách thuê</span></div>';
  const seg = '<span class="lr-seg"><span>7 ngày</span><span class="on">30 ngày</span><span>Tất cả</span></span>';
  const note = '<p class="lr-note">Link gửi nhiều căn: lượt xem link được tính cho mọi căn trong link. Nguồn «Không rõ»: khách mở link mà không biết từ ứng dụng nào.</p>';
  const more = '<span class="lr-more">30 ngày qua</span>';
  const sum = (lock) => '<div class="lr-sum">' + [['8','Đã gửi'],['32','Lượt xem'],['5','Liên hệ'],['2','Lịch xem'],['1','Chốt']].map(x => '<div><b>' + x[0] + '</b><span>' + x[1] + '</span></div>').join('') + '</div>';
  const foot = '<div class="lr-foot"><span>Xem chi tiết</span>' + ic('chevron', 16) + '</div>';

  if (kind.startsWith('screen')) {
    const det = document.querySelector('.tn-detail');
    const img = (det.querySelector('.tn-hero img, img') || {}).src || '';
    const title = (det.querySelector('.tn-dn') || {}).textContent || '';
    const price = (det.querySelector('.tn-dp .tn-num') || {}).textContent || '';
    document.querySelectorAll('body *').forEach(e => { if (getComputedStyle(e).position === 'fixed' && e.getBoundingClientRect().top > 600) e.style.display = 'none'; });
    const days = [0,1,0,2,1,0,0,3,1,0,2,4,1,0,0,1,2,0,1,3,5,2,1,0,2,1,0,3,2,1];
    const mx = Math.max.apply(null, days);
    const chart = '<div class="lr-card lr-chart"><div class="sum"><span><b>32</b>lượt xem</span><span><b>6</b>khách xem</span><span><b>5</b>lượt liên hệ</span></div>' +
      '<div class="bars">' + days.map(d => '<i class="' + (d ? '' : 'z') + '" style="height:' + Math.max(3, Math.round(d * 100 / mx)) + '%"></i>').join('') + '</div>' +
      '<div class="ax"><span>12/11</span><span>26/11</span><span>hôm nay</span></div></div>';
    const cl = [
      ['Sarah Nguyen', false, 'Gửi 28/11 · xem 4 lần · Zalo, Gọi', 'Đã chốt', 'won'],
      ['Kim Min-ji', true, 'Gửi 02/12 · xem 3 lần · Telegram', 'Xem 14/12', 'vw'],
      ['Daniel Park', false, 'Gửi 03/12 · xem 2 lần · Zalo', 'Đã liên hệ', ''],
      ['Lê Thu Hà', true, 'Gửi 05/12 · xem 1 lần · Gọi', 'Đã liên hệ', ''],
      ['Olivia Brown', true, 'Gửi 06/12 · xem 2 lần', 'Đã xem', ''],
      ['Trần Quốc Bảo', false, 'Gửi 07/12 · xem 1 lần', 'Đã xem', ''],
      ['Minh Hoàng', false, 'Gửi 08/12', 'Chưa xem', ''],
      ['Anna Petrova', false, 'Gửi 10/12', 'Chưa xem', '']];
    /* logo that (landing/static/favicon.svg), mau qua token; aria-label thay chu TrueNest */
    const LOGO = '<svg class="lr-logo" viewBox="0 0 64 64" role="img" aria-label="Khách TrueNest giới thiệu"><rect width="64" height="64" rx="16" fill="var(--b-primary)"/>' +
      '<g transform="translate(32 32) scale(0.904) translate(-32 -32)" fill="none" stroke="var(--b-on-primary)" stroke-linecap="round" stroke-linejoin="round">' +
      '<path d="M12 22 L32 8 L52 22" stroke-width="5.5"/><path d="M14.1 32.5 Q32 37.5 49.9 32.5" stroke-width="4.5"/>' +
      '<path d="M16.2 43 Q32 48 47.8 43" stroke-width="4.5" opacity=".82"/><path d="M18.3 53.5 Q32 58.5 45.7 53.5" stroke-width="4.5" opacity=".64"/></g></svg>';
    const list = '<div class="lr-cl">' + cl.map(c => '<a href="#">' + UI.avatar(c[0], 40) + '<span class="b"><b>' + c[0] + (c[1] ? LOGO : '') + '</b><small>' + c[2] + '</small></span>' +
      '<span class="r"><span class="lr-st ' + c[4] + '">' + c[3] + '</span></span>' + ic('chevron', 16) + '</a>').join('') + '</div>';
    det.innerHTML = '<div class="lr-head">' + (img ? '<img src="' + img + '" alt="">' : '') + '<span class="b"><b style="display:block;font:600 17px/22px var(--f-body)">' + UI.esc(title) + '</b>' +
      '<small style="font:400 14px/20px var(--f-body);color:var(--b-ink-2)">' + UI.esc(price) + ' /tháng</small></span></div>' +
      segBtns + tiles() +
      '<div class="lr-sec"><b>Liên hệ theo kênh</b><span class="lr-more" style="color:var(--b-ink-3)">5 lượt · 4 khách</span></div>' + chCard +
      '<div class="lr-sec"><b>Gợi ý cho bạn</b></div>' + tips + '<div class="lr-sec"><b>Nguồn lượt xem</b></div>' + src + '<div class="lr-sec"><b>Lượt xem theo ngày</b></div>' + chart +
      '<div class="lr-sec"><b>Từng khách (8)</b></div>' + list + note + '<div style="height:24px"></div>';
    if (kind === 'screen-mid') return document.querySelector('.lr-chk').getBoundingClientRect().top + scrollY - 70;
    if (kind === 'screen-end') return document.querySelector('.lr-chart').getBoundingClientRect().top + scrollY - 70;
    return 0;
  }
  let html = '';
  const go = '<a class="lr-card lr-go" href="#">' + tip(TIPS[0]) + '<div class="lr-foot"><span>Xem chi tiết</span>' + ic('chevron', 16) + '</div></a>';
  const mini = (t, w, h) => UI.tile(t.icon, t.acc, w, h);
  const OPT = {
    optA: '<div class="lr-oa">' + TILES.map(t => Object.assign({}, t, { label: t.label === 'Từ TrueNest' ? 'TrueNest' : t.label })).map(t => '<div>' + '<span class="h">' + mini(t, 22, 13) + '<span>' + t.label + '</span></span><b>' + t.value + '</b></div>').join('') + '</div>',
    optB: '<div class="lr-ob">' + TILES.map(t => '<div>' + mini(t, 32, 18) + '<span class="t"><span>' + t.label + '</span><small>' + t.hint + '</small></span><b>' + t.value + '</b></div>').join('') + '</div>',
    optC: '<div class="lr-oc"><div class="hero">' + mini(TILES[1], 32, 18) + '<span class="t"><span>Lượt xem</span><b>32</b><small>6/8 khách đã xem</small></span>' + U3.spark(TILES[1].series) + '</div>' +
      '<div class="lr-sum">' + TILES.filter((t, i) => i !== 1).map(t => '<div><b>' + t.value + '</b><span>' + (t.label === 'Từ TrueNest' ? 'TrueNest' : t.label) + '</span></div>').join('') + '</div></div>',
    optD: '<div class="lr-card lr-od"><div class="lr-sum">' + TILES.slice(0, 5).map(t => '<div><b>' + t.value + '</b><span>' + t.label + '</span></div>').join('') + '</div>' +
      '<div class="tnl">' + ic('userCheck', 16) + '<span><b>3/8 khách</b> từ TrueNest</span></div></div>'
  };
  if (OPT[kind]) {
    const act0 = document.querySelector('[data-act-sec]');
    document.querySelectorAll('.tn-activity').forEach(e => e.remove());
    act0.insertAdjacentHTML('beforebegin', '<div class="lr-sec"><b>Hiệu quả của căn</b>' + more + '</div><div class="lr-optbox">' + OPT[kind] + '</div>' + go); act0.remove();
    const box = document.querySelector('.lr-optbox');
    window.__h = Math.round(box.getBoundingClientRect().height);
    return document.querySelector('.lr-sec').getBoundingClientRect().top + scrollY - 150;
  }
  if (kind === 'premium') {
    html = '<div class="lr-sec"><b>Hiệu quả của căn</b>' + more + '</div>' + tiles() + go;

  } else if (kind === 'free') {
    html = '<div class="lr-sec"><b>Hiệu quả của căn</b><span class="lr-pchip">' + ic('crown', 13) + 'Premium</span></div>' + tiles(true) +
      '<div class="lr-card"><div class="lr-over">' + ic('lock', 26).replace('<svg', '<svg class="lk"') +
      '<p>Xem lịch xem, chốt thuê, khách TrueNest giới thiệu, liên hệ theo kênh và nguồn lượt xem của căn này.</p>' +
      '<button type="button" class="lr-btn">Xem gói Premium</button></div></div>';
  } else if (kind === 'empty') {
    html = '<div class="lr-sec"><b>Hiệu quả của căn</b>' + more + '</div><div class="lr-card"><div class="lr-empty"><b>Chưa gửi căn này cho khách nào</b>' +
      'Gửi căn cho khách hợp để xem ai xem link, ai liên hệ bạn.</div></div>';
  }
  const act = document.querySelector('[data-act-sec]');
  document.querySelectorAll('.tn-activity').forEach(e => e.remove());
  act.insertAdjacentHTML('beforebegin', html); act.remove();
  return document.querySelector('.lr-sec').getBoundingClientRect().top + scrollY - 150;
}
"""

SHOTS = [("premium", "dark", "01-the-trong-chi-tiet-premium-toi"), ("premium", "light", "02-the-trong-chi-tiet-premium-sang"),
         ("free", "dark", "03-mien-phi-khoa-toi"), ("free", "light", "04-mien-phi-khoa-sang"),
         ("empty", "dark", "05-chua-gui-khach-toi"),
         ("screen-top", "dark", "06-man-bao-cao-dau-toi"), ("screen-mid", "dark", "07-man-bao-cao-goi-y-nguon-xem-toi"),
         ("screen-end", "dark", "08-man-bao-cao-theo-ngay-tung-khach-toi"), ("screen-top", "light", "09-man-bao-cao-dau-sang"),
         ("screen-mid", "light", "10-man-bao-cao-goi-y-nguon-xem-sang"),
         ("optA", "dark", "11-PA-A-luoi-3-cot-toi"), ("optB", "dark", "12-PA-B-2-cot-ngang-thap-toi"),
         ("optC", "dark", "13-PA-C-o-luot-xem-lon-hang-so-nho-toi"), ("optD", "dark", "14-PA-D-mot-hang-5-so-toi"),
         ("optA", "light", "15-PA-A-luoi-3-cot-sang"), ("optB", "light", "16-PA-B-2-cot-ngang-thap-sang")]

for old in glob.glob(os.path.join(HERE, "0*.png")):
    os.remove(old)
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
        pg.wait_for_timeout(500)
        pg.screenshot(path=os.path.join(HERE, name + ".png"))
        w = pg.evaluate("() => [...document.querySelectorAll('.lr-card,.lr-cl,.tn-detail-work,.tn-tagbox')].slice(0,3).map(e => e.className.split(' ')[0] + ':' + Math.round(e.getBoundingClientRect().left) + '+' + Math.round(e.getBoundingClientRect().width))")
        print("shot", name, w, "cao bang tom tat:", pg.evaluate("window.__h || ''"))
        ctx.close()
    br.close()
