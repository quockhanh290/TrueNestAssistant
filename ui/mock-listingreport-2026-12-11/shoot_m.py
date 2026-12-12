"""LISTINGREPORT 11/12 mau: bao cao rieng cho trang ca nhan /m/ (Khanh: «Lam them 1 man bao cao rieng trong trang ca nhan»).

Chup man /v3/settings/kho THAT (webapp demo cuc bo, DB demo bia), chen the loi vao + man bao cao. Chay nhu shoot.py:
    $env:BOT_DB_PATH=...demo.db; $env:WEBAPP_DEV="1"; $env:WEBAPP_PORT="8093"; python webapp/server.py
    python ui/mock-listingreport-2026-12-11/shoot_m.py
So lieu trong anh la so BIA cho mau, khong phai so do.
"""
import glob, os
from playwright.sync_api import sync_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = "http://localhost:8093/v3/settings/kho?demo=1&broker_id=900000101"
CSS = open(os.path.join(HERE, "report.css"), encoding="utf-8").read()

JS = r"""
async (args) => {
  const [kind, css] = args;
  const st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
  const UI = window.TrueNestUI, I = UI.ICON;
  const ic = (n, s) => (I[n] ? I[n](s || 20) : '');
  const dot = c => '<i class="lr-dot" style="background:var(' + c + ')"></i>';
  const TILES = [
    { icon: 'globe', acc: 'blue', label: 'Mở trang', value: '214' },
    { icon: 'users', acc: 'orange', label: 'Khách xem', value: '96' },
    { icon: 'eye', acc: 'purple', label: 'Xem căn', value: '388' },
    { icon: 'phone', acc: 'teal', label: 'Liên hệ', value: '17' },
    { icon: 'calendar', acc: 'green', label: 'Lịch xem', value: '6' },
    { icon: 'check', acc: 'red', label: 'Chốt thuê', value: '2' }];
  const tiles = (n, lock) => '<div class="lr-oa' + (lock ? ' lr-lock' : '') + '">' + TILES.slice(0, n).map((t, i) => '<div' + (lock && i > 2 ? ' class="lk"' : '') +
    '><span class="h">' + UI.tile(t.icon, t.acc, 22, 13) + '<span>' + t.label + '</span></span><b>' + t.value + '</b></div>').join('') + '</div>';
  const sec = (t, r) => '<div class="lr-sec"><b>' + t + '</b>' + (r || '') + '</div>';
  const more = '<span class="lr-more">30 ngày qua</span>';
  const TIPS = [
    ['target', 'Khách từ <b>Zalo</b> liên hệ nhiều nhất: 7 trên 61 lượt mở trang. Dán link trang vào các nhóm Zalo bạn hay đăng.'],
    ['alert', '<b>Facebook</b> mang nhiều lượt mở nhất (92) nhưng chỉ 3 liên hệ. Bài Facebook nên ghi giá và khu vực cụ thể.'],
    ['clock', '<b>4 căn</b> không ai mở 14 ngày qua. Đổi ảnh bìa hoặc cập nhật giá.', 1]];
  const tip = t => '<' + (t[2] ? 'a href="#"' : 'div') + ' class="lr-tip' + (t[2] ? ' lr-tipa' : '') + '">' + ic(t[0], 18) + '<span>' + t[1] + '</span>' + (t[2] ? ic('chevron', 16) : '') + '</' + (t[2] ? 'a' : 'div') + '>';

  if (kind.startsWith('entry')) {
    const prev = document.querySelector('.kh-prev');
    const lock = kind === 'entry-free';
    prev.insertAdjacentHTML('afterend', sec('Hiệu quả trang', lock ? '<span class="lr-pchip">' + ic('crown', 13) + 'Premium</span>' : more) +
      tiles(lock ? 6 : 3, lock) +
      '<a class="lr-card lr-go" href="#">' + (lock ? '<div class="lr-tip">' + ic('lock', 18) + '<span>Xem khách đến từ đâu, căn nào được xem nhiều, khách bấm gọi, Zalo, Telegram, WhatsApp từ trang của bạn.</span></div>' : tip(TIPS[0])) +
      '<div class="lr-foot"><span>' + (lock ? 'Xem gói Premium' : 'Xem báo cáo trang') + '</span>' + ic('chevron', 16) + '</div></a>');
    return document.querySelector('.kh-prev').getBoundingClientRect().top + scrollY - 70;
  }

  /* man bao cao */
  document.querySelectorAll('body *').forEach(e => { if (getComputedStyle(e).position === 'fixed' && e.getBoundingClientRect().top > 600) e.style.display = 'none'; });
  const h1 = document.querySelector('.v3-h1, h1'); if (h1) h1.textContent = 'Hiệu quả trang cá nhân';
  let all = [];
  try { all = await window.TrueNestAPI.listingsAll(); } catch (e) {}
  const pic = l => (l.photo_thumb_urls || [])[0] || (l.photo_urls || [])[0] || l.cover_url || l.photo_url || l.thumb_url || ((l.photos || [])[0] || {}).url || (l.photos || [])[0] || (l.image_urls || [])[0] || '';
  const withPic = (all || []).filter(l => typeof pic(l) === 'string' && pic(l));
  const TOP = [[54, 6], [41, 4], [33, 1], [29, 0], [22, 3]];
  const top = '<div class="lr-cl">' + TOP.map((x, i) => { const l = withPic[i] || {};
    return '<a href="#">' + (pic(l) ? '<img class="lr-th" src="' + pic(l) + '" alt="">' : UI.tile('home', 'blue', 40, 20)) +
      '<span class="b"><b>' + UI.esc(l.title || UI.listingTitle(l) || ('Căn ' + (i + 1))) + '</b><small>' + x[0] + ' lượt xem · ' + (x[1] ? x[1] + ' liên hệ' : 'chưa liên hệ') + '</small></span>' +
      ic('chevron', 16) + '</a>'; }).join('') + '</div>';
  const SRC = [['Facebook', 92, 3, '--acc-blue'], ['Zalo', 61, 7, '--brand-zalo'], ['Google', 24, 2, '--acc-orange'], ['Telegram', 18, 3, '--brand-tg'], ['Mở trực tiếp', 12, 2, '--b-primary'], ['Không rõ', 7, 0, '--b-ink-3']];
  const src = '<div class="lr-card lr-src">' + SRC.map(x => '<div class="lr-srow"><span class="l">' + dot(x[3]) + x[0] + '</span><span class="v"><b>' + x[1] + '</b> mở · ' + (x[2] ? '<b>' + x[2] + '</b> liên hệ' : 'chưa liên hệ') + '</span>' +
    '<span class="lr-bar"><i style="width:' + Math.round(x[1] * 100 / 92) + '%;background:var(' + x[3] + ')"></i></span></div>').join('') + '</div>';
  const CH = [['Zalo', 7, '--brand-zalo'], ['Gọi', 5, '--b-primary'], ['Telegram', 3, '--brand-tg'], ['WhatsApp', 2, '--brand-wa']];
  const tot = CH.reduce((a, c) => a + c[1], 0), R = 46, C = 2 * Math.PI * R; let off = 0, segs = '';
  CH.forEach(c => { const len = C * c[1] / tot - 3;
    segs += '<circle r="46" cx="60" cy="60" fill="none" stroke="var(' + c[2] + ')" stroke-width="16" stroke-dasharray="' + len.toFixed(1) + ' ' + (C - len).toFixed(1) + '" stroke-dashoffset="' + (-off).toFixed(1) + '"><title>' + c[0] + ': ' + c[1] + '</title></circle>';
    off += C * c[1] / tot; });
  const donut = '<div class="lr-card lr-chk"><div class="lr-dn"><svg class="lr-donut" viewBox="0 0 120 120" role="img" aria-label="Liên hệ theo kênh"><g transform="rotate(-90 60 60)">' + segs + '</g>' +
    '<text x="60" y="58" text-anchor="middle" class="n">' + tot + '</text><text x="60" y="76" text-anchor="middle" class="u">lượt</text></svg><div class="lg">' +
    CH.map(c => '<div>' + dot(c[2]) + '<span>' + c[0] + '</span><b>' + c[1] + '</b></div>').join('') + '</div></div></div>';
  const ACT = [['map', 'Mở bản đồ', 41], ['sliders', 'Lọc hoặc tìm căn', 63], ['swap', 'So sánh căn', 12], ['heart', 'Lưu căn', 19], ['share', 'Chia sẻ trang', 8]];
  const acts = '<div class="lr-card lr-chk lr-acts">' + ACT.map(a => '<div class="lr-ck"><span class="l">' + ic(a[0], 18) + a[1] + '</span><span class="lr-bar"><i style="width:' + Math.round(a[2] * 100 / 63) + '%"></i></span><b>' + a[2] + '</b></div>').join('') + '</div>';
  const days = [3,5,2,8,6,4,2,9,7,3,6,12,8,4,3,7,9,5,6,11,15,9,6,4,8,7,5,10,9,6];
  const mx = Math.max.apply(null, days);
  const chart = '<div class="lr-card lr-chart"><div class="sum"><span><b>214</b>lượt mở</span><span><b>96</b>khách</span><span><b>17</b>liên hệ</span></div>' +
    '<div class="bars">' + days.map(d => '<i style="height:' + Math.round(d * 100 / mx) + '%"></i>').join('') + '</div>' +
    '<div class="ax"><span>12/11</span><span>26/11</span><span>hôm nay</span></div></div>';
  const segBtns = '<div class="v3-seg" role="tablist">' + ['7 ngày', '30 ngày', 'Tất cả'].map((x, i) => '<button type="button" role="tab" aria-selected="' + (i === 1) + '">' + x + '</button>').join('') + '</div>';
  const note = '<p class="lr-note">Một khách mở trang nhiều lần trong 30 phút tính một lượt. Lượt bạn tự mở và bot xem trước link không tính. «Xem căn» gồm cả căn mở từ trang này, không gồm link gửi riêng cho khách.</p>';
  const body = document.querySelector('[data-body]');
  if (kind === 'cold-list') {
    if (h1) h1.textContent = 'Hiệu quả từng căn';
    const sub2 = document.querySelector('.v3-sub'); if (sub2) sub2.remove();
    const sortSeg = '<div class="v3-seg" role="tablist">' + ['Lượt xem', 'Liên hệ', 'Chưa ai xem'].map((x, i) => '<button type="button" role="tab" aria-selected="' + (i === 2) + '">' + x + '</button>').join('') + '</div>';
    const COLD = [['Giá cao hơn thị trường 19%', 'circleDollar'], ['Mới có 2 ảnh', 'camera'], ['Chưa gửi khách nào · 3 khách hợp', 'send'], ['Thiếu diện tích, nội thất', 'clipboard']];
    body.innerHTML = '<p class="v3-sub" style="margin:0 0 12px">4 căn không ai mở 14 ngày qua</p>' + sortSeg + '<div style="height:12px"></div><div class="lr-cl lr-cold">' +
      COLD.map((c, i) => { const l = withPic[i + 6] || {};
        return '<a href="#">' + (pic(l) ? '<img class="lr-th" src="' + pic(l) + '" alt="">' : UI.tile('home', 'blue', 40, 20)) +
          '<span class="b"><b>' + UI.esc(l.title || ('Căn ' + (i + 1))) + '</b><small>Chưa ai xem ' + [14, 14, 9, 5][i] + ' ngày</small><span class="why">' + ic(c[1], 14) + c[0] + '</span></span>' + ic('chevron', 16) + '</a>'; }).join('') + '</div>' +
      '<p class="lr-note">Mỗi căn ghi một lý do có thể làm khách không mở. Chạm để xem đủ gợi ý và sửa ngay.</p>';
    return 0;
  }
  if (kind === 'cold-more') {
    const l = withPic[7] || {};
    if (h1) h1.textContent = 'Hiệu quả của căn';
    const sub2 = document.querySelector('.v3-sub'); if (sub2) sub2.remove();
    const FIX = [
      ['clipboard', 'Còn thiếu <b>diện tích, nội thất</b>', 'Điền đủ để khách so được căn này với căn khác.', 'Sửa thông tin'],
      ['clock', 'Lần cuối xác nhận còn trống <b>21 ngày trước</b>', 'Xác nhận lại để khách biết căn vẫn còn.', 'Xác nhận còn trống'],
      ['eye', 'Thẻ căn hiện <b>46 lần</b> trên trang nhưng chưa ai bấm', 'Thử đổi ảnh bìa hoặc ghi giá rõ hơn.', 'Đổi ảnh bìa'],
      ['lock', 'Căn đang <b>ẩn</b> khỏi trang cá nhân', 'Khách mở trang của bạn không thấy căn này.', 'Hiện lại trên trang']];
    body.innerHTML = '<div class="lr-head">' + (pic(l) ? '<img src="' + pic(l) + '" alt="">' : '') + '<span class="b"><b style="display:block;font:600 17px/22px var(--f-body)">' + UI.esc(l.title || 'Căn') + '</b>' +
      '<small style="font:400 14px/20px var(--f-body);color:var(--b-ink-2)">12tr /tháng · chưa ai xem 9 ngày</small></span></div>' +
      sec('Vì sao chưa ai xem?') + '<div class="lr-card lr-fix">' + FIX.map(f => '<a href="#" class="lr-fx">' + ic(f[0], 18) + '<span class="fxt"><span>' + f[1] + '</span><small>' + f[2] + '</small><em>' + f[3] + ' ›</em></span></a>').join('') + '</div>' +
      '<p class="lr-note">Mẫu gom đủ 4 lý do mới để duyệt câu; màn thật hiện tối đa 3 lý do. «Hiện lại trên trang» chỉ có khi căn đang ẩn; căn đã ẩn thì khách không thấy nên không có lý do «thẻ hiện mà chưa ai bấm».</p>';
    return 0;
  }
  if (kind === 'page-empty') {
    if (h1) h1.textContent = 'Hiệu quả trang cá nhân';
    const sub2 = document.querySelector('.v3-sub'); if (sub2) sub2.remove();
    const segB = '<div class="v3-seg" role="tablist">' + ['7 ngày', '30 ngày', 'Tất cả'].map((x, i) => '<button type="button" role="tab" aria-selected="' + (i === 1) + '">' + x + '</button>').join('') + '</div>';
    const Z = TILES.map(t => Object.assign({}, t, { value: '0' }));
    body.innerHTML = '<p class="v3-sub" style="margin:0 0 12px">/m/demo_mg_yen · 22 căn đang hiện</p>' + segB + '<div style="height:12px"></div>' +
      '<div class="lr-oa">' + Z.map(t => '<div><span class="h">' + UI.tile(t.icon, t.acc, 22, 13) + '<span>' + t.label + '</span></span><b>' + t.value + '</b></div>').join('') + '</div>' +
      '<div class="lr-card" style="margin-top:12px"><div class="lr-empty"><b>Trang chưa có lượt mở nào</b>Chia sẻ link trang lên Zalo, Facebook để khách tìm tới. Số liệu hiện ở đây khi có khách mở trang.</div>' +
      '<a href="#" class="lr-foot" style="text-decoration:none"><span>Chép link trang</span>' + ic('chevron', 16) + '</a></div>' +
      '<p class="lr-note">Số liệu nguồn và lượt mở trang có từ 20/12/2026. Trước ngày đó chỉ có lượt xem từng căn.</p>';
    return 0;
  }
  if (kind === 'cold-empty') {
    if (h1) h1.textContent = 'Hiệu quả từng căn';
    const sub2 = document.querySelector('.v3-sub'); if (sub2) sub2.remove();
    const sortSeg = '<div class="v3-seg" role="tablist">' + ['Lượt xem', 'Liên hệ', 'Chưa ai xem'].map((x, i) => '<button type="button" role="tab" aria-selected="' + (i === 2) + '">' + x + '</button>').join('') + '</div>';
    body.innerHTML = '<p class="v3-sub" style="margin:0 0 12px">22 căn trên trang · 30 ngày qua</p>' + sortSeg + '<div style="height:12px"></div>' +
      '<div class="lr-card"><div class="lr-empty"><b>Căn nào cũng có khách xem</b>Mọi căn đang hiện trên trang đều đã có ít nhất một lượt xem.</div></div>';
    return 0;
  }
  if (kind === 'cold-detail') {
    const l = withPic[6] || {};
    if (h1) h1.textContent = 'Hiệu quả của căn';
    const sub2 = document.querySelector('.v3-sub'); if (sub2) sub2.remove();
    const Z = [['send', 'blue', 'Đã gửi', '0'], ['eye', 'orange', 'Lượt xem', '0'], ['phone', 'purple', 'Liên hệ', '0'], ['calendar', 'teal', 'Lịch xem', '0'], ['check', 'green', 'Chốt thuê', '0'], ['userCheck', 'red', 'TrueNest', '0']];
    const zt = '<div class="lr-oa">' + Z.map(t => '<div><span class="h">' + UI.tile(t[0], t[1], 22, 13) + '<span>' + t[2] + '</span></span><b>' + t[3] + '</b></div>').join('') + '</div>';
    const FIX = [
      ['circleDollar', 'Giá <b>18,5tr</b> cao hơn thị trường <b>19%</b>', 'Giá giữa của 12 căn 1PN tương tự ở Sơn Trà là 15,5tr.', 'Sửa giá'],
      ['camera', 'Mới có <b>2 ảnh</b>', 'Thêm ảnh phòng ngủ, bếp, view để khách thấy rõ căn.', 'Thêm ảnh'],
      ['send', '<b>3 khách</b> của bạn hợp căn này nhưng chưa được gửi', 'Ngân sách và khu vực khớp với căn.', 'Gửi 3 khách']];
    body.innerHTML = '<div class="lr-head">' + (pic(l) ? '<img src="' + pic(l) + '" alt="">' : '') + '<span class="b"><b style="display:block;font:600 17px/22px var(--f-body)">' + UI.esc(l.title || 'Căn') + '</b>' +
      '<small style="font:400 14px/20px var(--f-body);color:var(--b-ink-2)">18,5tr /tháng · chưa ai xem 14 ngày</small></span></div>' +
      '<div style="height:12px"></div>' + zt +
      sec('Vì sao chưa ai xem?') + '<div class="lr-card lr-fix">' + FIX.map(f => '<a href="#" class="lr-fx">' + ic(f[0], 18) + '<span class="fxt"><span>' + f[1] + '</span><small>' + f[2] + '</small><em>' + f[3] + ' ›</em></span></a>').join('') + '</div>' +
      '<p class="lr-note">Gợi ý tính từ giá, ảnh, thông tin của căn và danh sách khách của bạn. Giá thị trường chỉ so khi có từ 5 căn tương tự.</p>';
    return 0;
  }
  if (kind === 'list') {
    const ROWS = [[54, 6, 2, 1], [41, 4, 1, 0], [33, 1, 1, 1], [29, 0, 0, 0], [22, 3, 1, 0], [19, 2, 0, 0], [17, 1, 1, 0], [14, 0, 0, 0], [11, 0, 0, 0], [0, 0, 0, 0]];
    if (h1) h1.textContent = 'Hiệu quả từng căn';
    const sub2 = document.querySelector('.v3-sub'); if (sub2) sub2.remove();
    const sortSeg = '<div class="v3-seg" role="tablist">' + ['Lượt xem', 'Liên hệ', 'Chưa ai xem'].map((x, i) => '<button type="button" role="tab" aria-selected="' + (i === 0) + '">' + x + '</button>').join('') + '</div>';
    body.innerHTML = '<p class="v3-sub" style="margin:0 0 12px">22 căn trên trang · 30 ngày qua</p>' + sortSeg + '<div style="height:12px"></div><div class="lr-cl">' +
      ROWS.map((x, i) => { const l = withPic[i] || {};
        return '<a href="#">' + (pic(l) ? '<img class="lr-th" src="' + pic(l) + '" alt="">' : UI.tile('home', 'blue', 40, 20)) +
          '<span class="b"><b>' + UI.esc(l.title || ('Căn ' + (i + 1))) + '</b><small>' + (x[0] ? x[0] + ' xem · ' + x[1] + ' liên hệ' + (x[2] ? ' · ' + x[2] + ' lịch xem' : '') : 'Chưa ai xem') + '</small></span>' +
          (x[3] ? '<span class="r"><span class="lr-st won">Đã chốt</span></span>' : '') + ic('chevron', 16) + '</a>'; }).join('') + '</div>' +
      '<p class="lr-note">Chạm một căn để mở báo cáo của căn đó. Lượt xem gồm cả lượt mở từ trang cá nhân và từ link gửi khách.</p>';
    return 0;
  }
  const sub = document.querySelector('.v3-sub'); if (sub) sub.remove();
  body.innerHTML = '<p class="v3-sub" style="margin:0 0 12px">/m/demo_mg_yen · 22 căn đang hiện</p>' + segBtns + '<div style="height:12px"></div>' + tiles(6) +
    sec('Gợi ý cho bạn') + '<div class="lr-card lr-tips">' + TIPS.map(tip).join('') + '</div>' +
    sec('Khách đến từ đâu', '<span class="lr-more" style="color:var(--b-ink-3)">214 lượt mở</span>') + src +
    sec('Căn được xem nhiều nhất', '<span class="lr-more">Tất cả 22 căn</span>') + top +
    sec('Liên hệ theo kênh', '<span class="lr-more" style="color:var(--b-ink-3)">17 lượt · 14 khách</span>') + donut +
    sec('Khách làm gì trên trang') + acts +
    sec('Lượt mở theo ngày') + chart + note + '<div style="height:24px"></div>';
  window.__keys = all && all[0] ? Object.keys(all[0]).join(',') : 'none';
  if (kind === 'screen-mid') return document.querySelector('.lr-src').getBoundingClientRect().top + scrollY - 70;
  if (kind === 'screen-end') return document.querySelectorAll('.lr-chk')[0].getBoundingClientRect().top + scrollY - 70;
  return 0;
}
"""

SHOTS = [("entry", "dark", "m01-loi-vao-trang-ca-nhan-toi"), ("entry", "light", "m02-loi-vao-trang-ca-nhan-sang"),
         ("entry-free", "dark", "m03-loi-vao-mien-phi-toi"),
         ("screen-top", "dark", "m04-man-bao-cao-trang-dau-toi"), ("screen-mid", "dark", "m05-man-bao-cao-trang-nguon-can-toi"),
         ("screen-end", "dark", "m06-man-bao-cao-trang-kenh-hanh-vi-ngay-toi"), ("screen-top", "light", "m07-man-bao-cao-trang-dau-sang"),
         ("screen-mid", "light", "m08-man-bao-cao-trang-nguon-can-sang"),
         ("list", "dark", "m09-hieu-qua-tung-can-toi"), ("list", "light", "m10-hieu-qua-tung-can-sang"),
         ("cold-list", "dark", "m11-can-chua-ai-xem-ly-do-toi"), ("cold-detail", "dark", "m12-can-chua-ai-xem-goi-y-sua-toi"),
         ("cold-detail", "light", "m13-can-chua-ai-xem-goi-y-sua-sang"),
         ("cold-more", "dark", "m14-Q7-ly-do-4-5-6-toi"), ("page-empty", "dark", "m15-Q7-trang-chua-co-luot-mo-toi"),
         ("cold-empty", "dark", "m16-Q7-khong-con-can-chua-ai-xem-toi")]

for old in glob.glob(os.path.join(HERE, "m0*.png")):
    os.remove(old)
with sync_playwright() as pw:
    br = pw.chromium.launch()
    for kind, scheme, name in SHOTS:
        ctx = br.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, color_scheme=scheme)
        pg = ctx.new_page()
        pg.goto(URL.replace("?", "?scheme=%s&" % scheme))
        pg.wait_for_selector(".kh-prev", timeout=30000)
        pg.wait_for_timeout(1200)
        y = pg.evaluate(JS, [kind, CSS])
        pg.evaluate("y => window.scrollTo(0, y)", max(0, y))
        pg.wait_for_timeout(800)
        pg.screenshot(path=os.path.join(HERE, name + ".png"))
        w = pg.evaluate("() => [...document.querySelectorAll('.lr-card,.lr-cl,.lr-oa,.tn-rows')].slice(0,3).map(e => e.className.split(' ')[0] + ':' + Math.round(e.getBoundingClientRect().left) + '+' + Math.round(e.getBoundingClientRect().width))")
        print("shot", name, w, pg.evaluate("window.__keys || ''")[:300])
        ctx.close()
    br.close()
