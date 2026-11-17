/* v3 hybrid: 4 man (trang chinh, danh sach can, chi tiet can, dashboard) tu data.js (9 can that).
   Gia: tuoi tin, ten khach, gio hen, so khach, so lieu dashboard; danh dau bang dau dao (.fk). */
(function () {
  var M = window.MOCK, L = M.listings, BASE = '../mock-renter-2026-11-08/_base/';
  var TODAY = '2026-11-16';
  var AGES = [2, 9, 14, 1, 3, 5, 7, 17, 30]; /* gia */
  function img(p) { return (window.IMG && window.IMG[p]) || (BASE + p); }
  function ic(n, c) { return '<svg class="ic ' + (c || '') + '" aria-hidden="true"><use href="#' + n + '"/></svg>'; }
  function fk(x) { return '<span class="fk">' + x + '</span>'; }
  function tr(n) { return (Math.round(n / 1e5) / 10).toString().replace('.', ',') + 'tr'; }
  function name(l) { return (l.street ? l.street.replace(' (mẫu)', '').replace(/\s+/g, ' ') : l.title_vi.replace(' · ' + l.district, '')); }
  function spec(l) { return l.bedrooms + 'PN' + (l.area_m2 ? ' · ' + l.area_m2 + ' m²' : '') + ' · ' + l.district; }
  function dm(s) { return s ? s.slice(8, 10) + '/' + s.slice(5, 7) : null; }
  /* trang thai tinh tu du lieu that: da thue; sap trong = chua toi ngay trong; can chu y = dang tin qua 14 ngay (tuoi tin la gia) */
  function st(l, i) {
    if (l.status === 'rented') return 'rented';
    if (l.available_from && l.available_from > TODAY) return 'soon';
    if (AGES[i] > 14) return 'attn';
    return 'open';
  }
  var LAB = { open: 'Còn trống', soon: 'Sắp trống', rented: 'Đã thuê', attn: 'Cần chú ý' };
  var ST = L.map(st); ST[3] = 'soon'; /* GIA: data that khong co can sap trong; can thu 4 duoc danh dau de thay du 4 trang thai */
  var CNT = { open: 0, soon: 0, rented: 0, attn: 0 };
  ST.forEach(function (s) { CNT[s]++; });
  var AMEN = { gym: ['Phòng gym', 'i-gym'], pool: ['Hồ bơi', 'i-pool'], cleaning: ['Dọn phòng', 'i-sparkle'], security: ['An ninh 24/7', 'i-lock'],
    wifi: ['Wifi', 'i-wifi'], elevator: ['Thang máy', 'i-elevator'], parking: ['Bãi xe', 'i-car'], balcony: ['Ban công', 'i-home'] };
  function amen(a) { var k = String(a).toLowerCase(); return AMEN[k] || [a, 'i-check']; }
  var CLIENTS = [ /* ten va tuoi la gia; so can hop tinh that tu 9 can */
    { n: 'Chị Lan', c: 'L', d: 2, bed: 2, area: 'Ngũ Hành Sơn', max: 18e6, col: 'av--orange' },
    { n: 'Anh Minh', c: 'M', d: 4, bed: 1, area: 'Sơn Trà', max: 19e6, col: 'av--blue' },
    { n: 'Chị Hoa', c: 'H', d: 5, bed: 2, area: 'Sơn Trà', max: 20e6, col: 'av--purple' }];
  CLIENTS.forEach(function (c) {
    c.m = L.filter(function (l) { return l.status === 'available' && l.bedrooms === c.bed && l.district === c.area && l.price_vnd <= c.max; });
    c.s = c.bed + 'PN · ' + c.area + ' · tới ' + tr(c.max);
  });
  var D = L[1];
  var miss = ['deposit_months', 'min_lease_months', 'management_fee', 'balcony'].filter(function (k) { return D[k] == null; }).length;
  var late = AGES.filter(function (a) { return a > 14; }).length;
  var live = L.length - CNT.rented;

  function bar(t, left) { return '<div class="fakebar"><i>' + (left || 'Đóng') + '</i><span>' + t + '</span><span class="dots"></span></div>'; }
  var HOMEIND = '<span class="homeind"></span>';

  /* ---------- 1. trang chinh ---------- */
  function nav(icon, t, v) { return '<a class="gr nav">' + ic(icon) + '<b>' + t + '</b><span class="rv">' + (v || '') + ic('i-chevron') + '</span></a>'; }
  function home() {
    var h = bar('TrueNest') + '<div class="scroll">';
    h += '<div class="hi"><h1>Chào ' + L[0].broker.name.split(' ')[0] + '</h1><span class="mono">T2 · 16/11</span></div>';
    h += '<div class="today"><div class="today__top"><span class="today__n">2</span><span class="today__l">việc cần xử lý hôm nay<small>' + fk('14:30') + ' hẹn xem gần nhất</small></span></div>' +
      '<button class="trow"><img src="' + img(L[5].photos[0]) + '" alt=""><span class="trow__b"><b>Xem căn ' + name(L[5]) + '</b><span>' + fk('14:30') + ' · ' + fk('Anh Minh') + ' đã xác nhận</span></span>' + ic('x-arrow') + '</button>' +
      '<button class="trow"><span class="tic">' + ic('i-clock') + '</span><span class="trow__b"><b>' + late + ' căn đăng quá 14 ngày</b><span>Xác nhận còn trống hay đã thuê</span></span>' + ic('x-arrow') + '</button></div>';
    h += '<div class="sech"><span>Khách cần căn · ' + fk(7) + '</span><a>Xem cả 7' + ic('i-chevron') + '</a></div><div class="grp">';
    CLIENTS.forEach(function (c) {
      h += '<button class="gr"><span class="av ' + c.col + '">' + c.c + '</span><span class="gr__b"><span class="gr__l1"><b>' + fk(c.n) + '</b><span class="mono' + (c.d >= 4 ? ' late' : '') + '">' + fk(c.d + ' ngày') + '</span></span>' +
        '<span class="gr__l2"><span>' + c.s + '</span><span class="bd">' + c.m.length + ' căn hợp</span></span></span></button>';
    });
    h += '</div><div class="sech"><span>Quản lý</span></div><div class="grp">' +
      nav('x-chart', 'Dashboard', 'Tháng 11') + nav('x-building', 'Quản lý căn', L.length) + nav('x-users', 'Quản lý khách', fk(12)) + nav('x-user', 'Hồ sơ', 'Premium') + nav('x-gear', 'Cài đặt') + '</div></div>' + HOMEIND;
    return h;
  }

  /* ---------- 2. danh sach can ---------- */
  function list() {
    var h = bar('Quản lý căn', '‹ Quay lại') + '<div class="scroll"><div class="srch"><span class="field">' + ic('x-search') + 'Tìm đường, khu, số điện thoại</span><button class="addbtn" aria-label="Thêm căn">' + ic('x-plus') + '</button></div>' +
      '<div class="fchips"><span class="pill on">Tất cả <em>' + L.length + '</em></span><span class="pill">Còn trống <em>' + CNT.open + '</em></span><span class="pill">Sắp trống <em>' + CNT.soon + '</em></span><span class="pill">Cần chú ý <em>' + CNT.attn + '</em></span><span class="pill">Đã thuê <em>' + CNT.rented + '</em></span></div><div class="lst">';
    L.forEach(function (l, i) {
      var s = ST[i], dc = s === 'open' ? '' : ' dot--' + s;
      h += '<button class="lr' + (s === 'rented' ? ' is-rented' : '') + '"><span class="lr__img"><img src="' + img(l.photos[0]) + '" alt=""><i class="dot' + dc + '" title="' + LAB[s] + '"></i></span>' +
        '<span class="lr__body"><span class="lr__l1">' + name(l) + '</span><span class="lr__l2">' + spec(l) + '</span><span class="lr__l3">' + (s === 'soon' ? fk(LAB[s]) : LAB[s]) + ' · ' + l.broker.name + '</span></span>' +
        '<span class="lr__side"><span class="num">' + tr(l.price_vnd).replace('tr', '') + '<small>tr</small></span><span class="mono' + (s === 'attn' ? ' late' : '') + '">' + fk(AGES[i] + ' ngày') + '</span></span></button>';
    });
    return h + '</div></div>' + HOMEIND;
  }

  /* ---------- 3. chi tiet can ---------- */
  function rw(icon, t, v, s, attn) {
    return '<button class="rw"><span class="ri">' + ic(icon) + '</span><span><b>' + t + '</b>' + (s ? '<small>' + s + '</small>' : '') + '</span><span class="rv' + (attn ? ' attn' : '') + '">' + v + ic('i-chevron') + '</span></button>';
  }
  function detail() {
    var l = D, n = l.photos.length;
    var sp = [
      ['i-bed', l.bedrooms, 'Phòng ngủ'], ['i-bath', l.bathrooms, 'Phòng tắm'], ['i-area', l.area_m2 + ' m²', 'Diện tích'], ['i-sofa', 'Đủ', 'Nội thất'],
      ['i-sea', l.view === 'sea' ? 'Biển' : null, 'View'], ['i-paw', l.pet_policy === 'allowed' ? 'Được' : 'Không', 'Thú cưng'], ['i-calendar', dm(l.available_from), 'Trống từ'], ['i-tag', l.deposit_months ? l.deposit_months + ' th' : null, 'Cọc']];
    var h = bar('Chi tiết căn', '‹ Quay lại') + '<div class="scroll"><div class="galwrap"><div class="gal" id="gal">' +
      l.photos.map(function (p) { return '<div class="gal__s"><img src="' + img(p) + '" alt=""></div>'; }).join('') + '</div>' +
      '<span class="pillst"><i class="dot"></i>' + LAB[ST[1]] + '</span><span class="gal__n" id="galn">1/' + n + '</span><span class="gal__dots" id="gald">' + l.photos.map(function (p, i) { return '<i' + (i ? '' : ' class="on"') + '></i>'; }).join('') + '</span></div>' +
      '<div class="sheet"><div class="sheet__p"><span class="num">' + tr(l.price_vnd) + '</span><small>/tháng</small></div>' +
      '<p class="sheet__nm">' + l.bedrooms + 'PN · ' + name(l) + '</p><p class="sheet__ad">' + l.district + '</p>' +
      '<span class="mkt">' + ic('x-chart') + fk('Thấp hơn 12% giá thị trường') + '</span>' +
      '<div class="who"><span class="av">' + l.broker.initials + '</span><span><b>Chủ nhà · ' + l.broker.name + '</b><span class="mono">' + l.broker.phone + '</span></span></div>' +
      '<div class="sg">' + sp.map(function (s) { return '<div class="sgi">' + ic(s[0]) + (s[1] == null ? '<b class="q">Chưa rõ</b>' : '<b>' + s[1] + '</b>') + '<span>' + s[2] + '</span></div>'; }).join('') + '</div></div>' +
      '<div class="bchips">' + l.highlights.map(function (x) { return '<span class="bchip bchip--hl">' + ic('i-sparkle') + x + '</span>'; }).join('') +
      l.amenities.map(function (a) { var m = amen(a); return '<span class="bchip">' + ic(m[1]) + m[0] + '</span>'; }).join('') + '</div><div class="botbody"></div>' +
      '<div class="rows">' + rw('x-users', 'Khách hợp với căn này', fk('2 khách'), 'Gửi căn cho khách phù hợp') + rw('x-edit', 'Sửa thông tin', 'Thiếu ' + miss + ' mục', '', true) + rw('i-doc', 'Bài đăng', 'Tiếng Việt') + rw('x-send', 'Hoạt động', 'Đã gửi ' + fk(5) + ' lần') + '</div></div>' +
      '<div class="bbar"><button class="bbtn">' + ic('i-phone') + 'Gọi chủ nhà</button><button class="bbtn bbtn--sub">' + ic('x-send') + 'Gửi khách</button></div>' + HOMEIND;
    return h;
  }

  /* ---------- 4. dashboard ---------- */
  function spark(pts) { /* 7 diem 0..1 (cao = lon) */
    var xs = pts.map(function (v, i) { return [Math.round(i * 100 / 6), Math.round(26 - v * 22)]; });
    var p = xs.map(function (q, i) { return (i ? 'L' : 'M') + q[0] + ' ' + q[1]; }).join(' ');
    return '<svg class="spark" viewBox="0 0 100 28" preserveAspectRatio="none" aria-hidden="true"><path class="area" d="' + p + ' L100 28 L0 28Z"/><path d="' + p + '"/></svg>';
  }
  function tile(cls, icon, label, val, delta, up, pts, real) {
    return '<div class="tile ' + cls + '"><span class="tile__l"><span class="tile__ic" style="background:var(--acc-' + cls.slice(2) + '-soft)">' + ic(icon) + '</span>' + label + '</span>' +
      '<span class="tile__v" style="color:var(--b-ink)">' + (real ? val : fk(val)) + '</span><span class="tile__r"><span class="tile__d ' + (up ? 'up' : 'dn') + '">' + (up ? '▲ ' : '▼ ') + fk(delta) + '</span><span class="tile__w">so tuần trước</span></span>' + spark(pts) + '</div>';
  }
  function donut() {
    var keys = ['open', 'soon', 'attn', 'rented'], R = 46, C = 2 * Math.PI * R, tot = L.length, off = 0, g = 3, segs = '';
    keys.forEach(function (k) {
      if (!CNT[k]) return;
      var len = CNT[k] / tot * C;
      segs += '<circle class="sg-' + k + '" cx="60" cy="60" r="' + R + '" stroke-dasharray="' + Math.max(len - g, 1).toFixed(2) + ' ' + (C - Math.max(len - g, 1)).toFixed(2) + '" stroke-dashoffset="' + (-off).toFixed(2) + '"/>';
      off += len;
    });
    var leg = keys.map(function (k) { return '<div><i class="dot dot--' + (k === 'open' ? 'open' : k) + '"></i>' + LAB[k] + '<b>' + CNT[k] + '</b></div>'; }).join('');
    return '<div class="card"><div class="donut"><div class="donut__w"><svg viewBox="0 0 120 120" aria-hidden="true"><circle class="trk" cx="60" cy="60" r="' + R + '"/>' + segs + '</svg><div class="donut__c"><b>' + tot + '</b><span>căn</span></div></div><div class="leg">' + leg + '</div></div></div>';
  }
  function att(icon, col, t, sub) {
    return '<button class="gr"><span class="av ' + col + '">' + ic(icon) + '</span><span class="gr__b"><span class="gr__l1"><b>' + t + '</b></span><span class="gr__l2"><span>' + sub + '</span></span></span>' + ic('i-chevron', 'chev') + '</button>';
  }
  function dash() {
    var h = bar('Dashboard', '‹ Quay lại') + '<div class="scroll"><div class="dh"><h1>Dashboard</h1><span class="mono">Tuần 10–16/11 · so với tuần trước ' + fk('') + '</span></div><div class="tiles">' +
      tile('c-blue', 'i-home', 'Căn đang đăng', live, '2', true, [.2, .25, .22, .45, .55, .8, 1], true) +
      tile('c-orange', 'i-heart', 'Khách đang chờ', 12, '2', false, [.7, .9, .6, .55, .45, .35, .3]) +
      tile('c-purple', 'i-calendar', 'Lịch xem tuần', 7, '3', true, [.3, .4, .2, .5, .45, .8, .9]) +
      tile('c-green', 'i-check', 'Đã chốt tháng', 3, '1', true, [.15, .15, .35, .35, .6, .75, .85]) + '</div>' +
      '<div class="sech"><span>Căn theo trạng thái</span></div>' + donut() +
      '<div class="sech"><span>Cần chú ý</span><a>Xem hết' + ic('i-chevron') + '</a></div><div class="grp att">' +
      att('i-clock', 'av--orange', name(L[7]), fk('Đăng ' + AGES[7] + ' ngày') + ', chưa xác nhận') +
      att('x-edit', 'av--green', name(D), 'Thiếu ' + miss + ' mục thông tin') +
      att('i-message', 'av--blue', fk('Anh Minh') + ' chưa trả lời', fk('4 ngày') + ' từ lúc gửi căn') + '</div>' +
      '<p class="dfoot">' + fk('') + ' = số giả để mẫu có hình dạng. Số căn và phần trạng thái tính từ 9 căn thật.</p></div>' + HOMEIND;
    return h;
  }

  var FOOT = '<p class="foot">' + fk('') + ' = số/tên giả để mẫu có hình dạng (tuổi tin, tên khách, giờ hẹn, tổng 7 khách, 12 khách, số lần gửi, so giá thị trường, số khách hợp, mọi số trong ô Dashboard trừ "Căn đang đăng", căn số 4 được đánh dấu sắp trống để mẫu đủ bốn trạng thái). Căn, giá, ảnh, thông số, trạng thái (còn trống, sắp trống, đã thuê) lấy từ data.js (9 căn thật); số căn hợp của mỗi khách, số căn mỗi bộ lọc, số mục thiếu, số căn trong biểu đồ trạng thái được tính từ chính dữ liệu đó. "Cần chú ý" = còn trống và tuổi tin giả quá 14 ngày.</p>';

  var S = { home: home, list: list, detail: detail, dash: dash };
  Object.keys(S).forEach(function (k) { var el = document.querySelector('[data-screen="' + k + '"]'); if (el) el.innerHTML = S[k](); });
  var f = document.getElementById('foot'); if (f) f.innerHTML = FOOT;
  window.__V3 = { cnt: CNT, st: ST };

  /* thu vien anh chi tiet */
  var g = document.getElementById('gal');
  if (g) g.addEventListener('scroll', function () {
    var i = Math.round(g.scrollLeft / g.clientWidth), d = document.querySelectorAll('#gald i');
    for (var j = 0; j < d.length; j++) d[j].className = j === i ? 'on' : '';
    document.getElementById('galn').textContent = (i + 1) + '/' + d.length;
  });

  /* sang/toi + bang mau */
  var root = document.documentElement;
  function mark(sel, attr, val) {
    var b = document.querySelectorAll(sel);
    for (var i = 0; i < b.length; i++) b[i].className = b[i].getAttribute(attr) === val ? 'on' : '';
  }
  function setT(t) { root.setAttribute('data-theme', t); mark('.tog button', 'data-t', t); }
  function setP(p) { root.setAttribute('data-palette', p); var b = document.querySelectorAll('.pals button'); for (var i = 0; i < b.length; i++) b[i].classList.toggle('on', b[i].getAttribute('data-p') === p); }
  var tb = document.querySelectorAll('.tog button'), pb = document.querySelectorAll('.pals button');
  for (var i = 0; i < tb.length; i++) tb[i].addEventListener('click', function () { setT(this.getAttribute('data-t')); });
  for (var j = 0; j < pb.length; j++) pb[j].addEventListener('click', function () { setP(this.getAttribute('data-p')); });
  function setS(x) { root.setAttribute('data-style', x); var b = document.querySelectorAll('.sty button'); for (var i = 0; i < b.length; i++) b[i].classList.toggle('on', b[i].getAttribute('data-s') === x); }
  var sb = document.querySelectorAll('.sty button');
  for (var k = 0; k < sb.length; k++) sb[k].addEventListener('click', function () { setS(this.getAttribute('data-s')); });
  setS('mem');
  function setL(x) { root.setAttribute('data-list', x); var b = document.querySelectorAll('.lay button'); for (var i = 0; i < b.length; i++) b[i].classList.toggle('on', b[i].getAttribute('data-l') === x); }
  var lb = document.querySelectorAll('.lay button');
  for (var q = 0; q < lb.length; q++) lb[q].addEventListener('click', function () { setL(this.getAttribute('data-l')); });
  setL('chat');
  var qs = location.search;
  setT(/theme=dark/.test(qs) ? 'dark' : 'light');
  var pm = /p=(\w+)/.exec(qs); setP(pm ? pm[1] : 'dat');
})();
