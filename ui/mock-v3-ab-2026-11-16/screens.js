/* Dung 6 man (A va B x trang chinh, danh sach, chi tiet) tu cung mot nguon data.js.
   Gia: tuoi tin, ten khach, gio hen, so dem tong; danh dau bang dau dao (.fk). */
(function () {
  var M = window.MOCK, L = M.listings, BASE = '../mock-renter-2026-11-08/_base/';
  var AGES = [2, 9, 14, 1, 3, 5, 7, 17, 30]; /* gia */
  function img(p) { return BASE + p; }
  function ic(n, c) { return '<svg class="ic ' + (c || '') + '" aria-hidden="true"><use href="#' + n + '"/></svg>'; }
  function fk(x) { return '<span class="fk">' + x + '</span>'; }
  function tr(n) { return (Math.round(n / 1e5) / 10).toString().replace('.', ',') + 'tr'; }
  function name(l) { return (l.street ? l.street.replace(' (mẫu)', '') : l.title_vi.replace(' · ' + l.district, '')); }
  function spec(l) { return l.bedrooms + 'PN' + (l.area_m2 ? ' · ' + l.area_m2 + ' m²' : '') + ' · ' + l.district; }
  function stLabel(l) { return l.status === 'rented' ? 'Đã thuê' : 'Còn trống'; }
  function dm(s) { return s ? s.slice(8, 10) + '/' + s.slice(5, 7) : null; }
  var AMEN = { gym: ['Phòng gym', 'i-gym'], pool: ['Hồ bơi', 'i-pool'], cleaning: ['Dọn phòng', 'i-sparkle'], security: ['An ninh 24/7', 'i-lock'],
    wifi: ['Wifi', 'i-wifi'], elevator: ['Thang máy', 'i-elevator'], parking: ['Bãi xe', 'i-car'], balcony: ['Ban công', 'i-home'] };
  function amen(a) { var k = String(a).toLowerCase(); return AMEN[k] || [a, 'i-check']; }
  var open = L.filter(function (l) { return l.status === 'available'; }).length, rented = L.length - open;
  var late = AGES.filter(function (a) { return a > 14; }).length;
  var CLIENTS = [ /* ten va tuoi la gia; so can hop tinh that tu 9 can */
    { n: 'Chị Lan', c: 'L', d: 2, bed: 2, area: 'Ngũ Hành Sơn', max: 18e6 },
    { n: 'Anh Minh', c: 'M', d: 4, bed: 1, area: 'Sơn Trà', max: 19e6 },
    { n: 'Chị Hoa', c: 'H', d: 5, bed: 2, area: 'Sơn Trà', max: 20e6 }];
  CLIENTS.forEach(function (c) {
    c.m = L.filter(function (l) { return l.status === 'available' && l.bedrooms === c.bed && l.district === c.area && l.price_vnd <= c.max; });
    c.s = c.bed + 'PN · ' + c.area + ' · tới ' + tr(c.max);
  });
  var D = L[1]; /* L2: can day du du lieu nhat cho man chi tiet */
  var miss = ['deposit_months', 'min_lease_months', 'management_fee', 'balcony'].filter(function (k) { return D[k] == null; }).length;
  var FOOT = '<p class="foot">' + fk('') + ' = số/tên giả để mẫu có hình dạng (tuổi tin, tên khách, giờ hẹn, tổng 7 khách, 12 khách, số lần gửi, so giá thị trường, số khách hợp). Căn, giá, ảnh, thông số, trạng thái lấy từ data.js (9 căn thật); số căn hợp, số căn mỗi bộ lọc, số mục thiếu và số căn quá 14 ngày được tính từ chính dữ liệu đó.</p>';

  /* ---------------- HUONG A ---------------- */
  function barA(t, left) { return '<div class="fakebar"><i>' + (left || 'Đóng') + '</i><span>' + t + '</span><span class="dots"></span></div>'; }
  function grow(icon, t, v, s, attn) {
    return '<a class="grow">' + ic(icon, 'grow__ic') + '<span class="grow__b"><span class="grow__t">' + t + '</span>' + (s ? '<span class="grow__s">' + s + '</span>' : '') + '</span>' +
      '<span class="grow__r' + (attn ? ' attn' : '') + '">' + (v || '') + ic('i-chevron') + '</span></a>';
  }
  function homeA() {
    var h = barA('TrueNest') + '<div class="scroll">';
    h += '<div class="sec"><div class="sec__h"><span>Hôm nay</span><small>Thứ Hai, 16/11</small></div></div><div class="group">' +
      '<a class="grow"><span class="tm">' + fk('14:30') + '</span><span class="grow__b"><span class="grow__t">Xem căn ' + name(L[5]) + '</span><span class="grow__s">' + fk('Anh Minh') + ' · đã xác nhận</span></span>' + ic('i-chevron', 'grow__r') + '</a>' +
      '<a class="grow">' + ic('i-clock', 'grow__ic') + '<span class="grow__b"><span class="grow__t">' + late + ' căn đăng quá 14 ngày</span><span class="grow__s">Xác nhận còn trống hay đã thuê</span></span>' + ic('i-chevron', 'grow__r') + '</a></div>';
    h += '<div class="sec"><div class="sec__h"><span>Khách cần căn · ' + fk(7) + '</span><a class="seeall">Xem cả 7' + ic('i-chevron') + '</a></div></div><div class="group">';
    var col = ['avatar--orange', '', 'avatar--purple'];
    CLIENTS.forEach(function (c, i) {
      h += '<a class="grow"><span class="avatar ' + col[i] + '">' + c.c + '</span><span class="grow__b"><span class="ln ln1"><b>' + fk(c.n) + '</b><span class="age' + (c.d >= 4 ? ' late' : '') + '">' + fk(c.d + ' ngày') + '</span></span>' +
        '<span class="ln ln2"><span>' + c.s + '</span><span class="bd">' + c.m.length + ' căn hợp</span></span></span></a>';
    });
    h += '</div><div class="sec"></div><div class="group">' +
      grow('x-chart', 'Dashboard', 'Tháng 11') + grow('x-building', 'Quản lý căn', L.length) + grow('x-users', 'Quản lý khách', fk(12)) + grow('x-user', 'Hồ sơ', 'Premium') + grow('x-gear', 'Cài đặt') + '</div></div>';
    return h;
  }
  function listA() {
    var h = barA('Quản lý căn', '‹ Quay lại') + '<div class="scroll"><div class="srch"><span class="field">' + ic('x-search') + 'Tìm đường, khu, số điện thoại</span><button class="addbtn" aria-label="Thêm căn">' + ic('x-plus') + '</button></div>' +
      '<div class="fchips"><span class="chip chip--sel">Tất cả <em>' + L.length + '</em></span><span class="chip">Còn trống <em>' + open + '</em></span><span class="chip">Đã thuê <em>' + rented + '</em></span></div><div class="bl">';
    L.forEach(function (l, i) {
      var r = l.status === 'rented';
      h += '<button class="lrow' + (r ? ' is-rented' : '') + '"><span class="lrow__img"><img src="' + img(l.photos[0]) + '" alt=""><i class="sdot' + (r ? ' sdot--rented' : '') + '"></i></span>' +
        '<span class="lrow__body"><span class="lrow__l1">' + name(l) + '</span><span class="lrow__l2">' + spec(l) + '</span><span class="lrow__l3">' + l.broker.name + ' · ' + l.broker.phone + '</span></span>' +
        '<span class="lrow__side"><span class="price">' + tr(l.price_vnd) + '</span><span class="age">' + fk(AGES[i] + ' ngày') + '</span></span></button>';
    });
    return h + '</div></div>';
  }
  function detailA() {
    var l = D;
    var h = barA('Chi tiết căn', '‹ Quay lại') + '<div class="scroll"><section class="hero"><img src="' + img(l.photos[0]) + '" alt=""><span class="hero__badge chip chip--open">' + stLabel(l) + '</span><span class="hero__count">1/' + l.photo_total + '</span></section>' +
      '<div class="dh"><div class="dp"><span class="price">' + tr(l.price_vnd) + '</span><small>/tháng</small></div><p class="dt">Trống từ ' + dm(l.available_from) + ' · Điều khoản: chưa rõ</p>' +
      '<h1 class="dn">' + l.bedrooms + 'PN · ' + name(l) + '</h1><p class="da">' + l.district + '</p>' +
      '<span class="mk">' + ic('i-tag') + fk('Thấp hơn 12% so với giá thị trường') + '</span></div>' +
      '<div class="spec-grid">' +
      '<div class="spec">' + ic('i-bed') + '<span class="spec__v">' + l.bedrooms + '</span><span class="spec__l">Phòng ngủ</span></div>' +
      '<div class="spec">' + ic('i-bath') + '<span class="spec__v">' + l.bathrooms + '</span><span class="spec__l">Phòng tắm</span></div>' +
      '<div class="spec">' + ic('i-area') + '<span class="spec__v">' + l.area_m2 + ' m²</span><span class="spec__l">Diện tích</span></div>' +
      '<div class="spec">' + ic('i-sofa') + '<span class="spec__v">Đầy đủ</span><span class="spec__l">Nội thất</span></div></div>' +
      '<div class="group" style="margin-top:12px"><div class="grow"><span class="grow__b"><span class="c-l">Số trong tin</span><span class="c-n mono">' + l.broker.phone + '</span></span><button class="call" aria-label="Gọi">' + ic('i-phone') + '</button></div></div>' +
      '<div class="group" style="margin-top:12px">' + grow('x-users', 'Khách hợp với căn này', fk('2 khách')) + grow('x-edit', 'Sửa thông tin', 'Thiếu ' + miss + ' mục', '', true) + grow('i-doc', 'Bài đăng', 'Tiếng Việt') + '</div>' +
      '<div class="sec"><div class="sec__h"><span>Hoạt động</span></div></div><div class="group">' + grow('x-send', 'Đã gửi ' + fk(5) + ' lần') + '</div>' +
      '<div class="sec"><div class="sec__h"><span>Thông tin thêm</span></div></div><div class="group kv">' +
      '<div class="grow"><span class="grow__b"><span class="grow__t">Thú cưng</span></span><span class="grow__r">' + (l.pet_policy === 'allowed' ? 'Cho phép' : 'Không') + '</span></div>' +
      '<div class="grow"><span class="grow__b"><span class="grow__t">Hướng nhìn</span></span><span class="grow__r">' + (l.view === 'sea' ? 'Biển' : 'Chưa rõ') + '</span></div>' +
      '<div class="grow"><span class="grow__b"><span class="grow__t">Tiền cọc</span></span><span class="grow__r q">Chưa rõ</span></div>' +
      '<div class="grow"><span class="grow__b"><span class="grow__t">Tiện ích</span></span><span class="grow__r">' + l.amenities.map(function (a) { return amen(a)[0]; }).join(', ') + '</span></div></div></div>' +
      '<div class="actionbar"><button class="btn">' + ic('i-phone') + 'Gọi chủ nhà</button><button class="btn btn--sub">' + ic('x-send') + 'Gửi khách</button></div>';
    return h;
  }

  /* ---------------- HUONG B ---------------- */
  function barB(t, left) { return barA(t, left); }
  function homeB() {
    var h = barB('TrueNest') + '<div class="scroll">';
    h += '<div class="hi"><h1>Chào ' + L[0].broker.name.split(' ')[0] + '</h1><span class="mono">T2 · 16/11</span></div>';
    h += '<div class="today"><div class="today__top"><span class="today__n">2</span><span class="today__l">việc cần xử lý hôm nay<small>' + fk('14:30') + ' hẹn xem gần nhất</small></span></div>' +
      '<button class="trow"><img src="' + img(L[5].photos[0]) + '" alt=""><span class="trow__b"><b>Xem căn ' + name(L[5]) + '</b><span>' + fk('14:30') + ' · ' + fk('Anh Minh') + ' đã xác nhận</span></span>' + ic('x-arrow') + '</button>' +
      '<button class="trow"><span class="tic">' + ic('i-clock') + '</span><span class="trow__b"><b>' + late + ' căn đăng quá 14 ngày</b><span>Xác nhận còn trống hay đã thuê</span></span>' + ic('x-arrow') + '</button></div>';
    h += '<div class="sech"><span>Khách cần căn · ' + fk(7) + '</span><a>Xem cả 7' + ic('i-chevron') + '</a></div><div class="cars">';
    CLIENTS.forEach(function (c) {
      var th = c.m.slice(0, 3).map(function (l) { return '<img src="' + img(l.photos[0]) + '" alt="">'; }).join('');
      h += '<button class="cc"><span class="cc__t"><span class="av">' + c.c + '</span><span><b>' + fk(c.n) + '</b><span class="sp">' + c.s + '</span></span></span>' +
        '<span class="cc__b"><span class="stk">' + th + '</span><span class="tagm">' + c.m.length + ' căn hợp' + ic('x-arrow') + '</span></span></button>';
    });
    h += '</div><div class="sech"><span>Quản lý</span></div><div class="bento">' +
      '<button class="bt bt--wide"><span>' + ic('x-building') + '<b>Quản lý căn</b><span class="v">' + L.length + ' căn · ' + open + ' còn trống</span></span><span class="mos">' +
      L.slice(0, 4).map(function (l) { return '<img src="' + img(l.photos[0]) + '" alt="">'; }).join('') + '</span></button>' +
      '<button class="bt">' + ic('x-chart') + '<span><b>Dashboard</b><span class="v">Tháng 11</span></span></button>' +
      '<button class="bt">' + ic('x-users') + '<span><b>Quản lý khách</b><span class="v">' + fk(12) + ' khách</span></span></button>' +
      '<button class="bt">' + ic('x-user') + '<span><b>Hồ sơ</b><span class="v">Premium</span></span></button>' +
      '<button class="bt">' + ic('x-gear') + '<span><b>Cài đặt</b><span class="v">Giao diện, thông báo</span></span></button></div></div>';
    return h;
  }
  function listB() {
    var h = barB('Quản lý căn', '‹ Quay lại') + '<div class="scroll"><div class="lh"><div><h1>Căn của tôi</h1><span class="mono">' + L.length + ' căn · cập nhật hôm nay</span></div><button class="add" aria-label="Thêm căn">' + ic('x-plus') + '</button></div>' +
      '<div class="pills"><span class="pill on">Tất cả <em>' + L.length + '</em></span><span class="pill">Còn trống <em>' + open + '</em></span><span class="pill">Đã thuê <em>' + rented + '</em></span></div>';
    L.forEach(function (l, i) {
      var r = l.status === 'rented';
      h += '<button class="bc' + (r ? ' is-rented' : '') + '"><span class="bc__ph" style="display:block"><img src="' + img(l.photos[0]) + '" alt=""><span class="bc__shade"></span>' +
        '<span class="bc__st"><i class="dot' + (r ? ' dot--rented' : '') + '"></i>' + stLabel(l) + '</span><span class="bc__n">' + l.photo_total + ' ảnh</span>' +
        '<span class="bc__price">' + tr(l.price_vnd).replace('tr', '') + '<small>tr/tháng</small></span><span class="bc__age">' + fk(AGES[i] + ' ngày') + '</span></span>' +
        '<span class="bc__body" style="display:block"><span class="bc__name" style="display:block">' + name(l) + '</span><span class="bc__meta"><span>' + ic('i-bed') + l.bedrooms + 'PN</span>' +
        (l.area_m2 ? '<span>' + ic('i-area') + l.area_m2 + ' m²</span>' : '') + '<span>' + ic('i-map') + l.district + '</span></span></span></button>';
    });
    return h + '</div>';
  }
  function detailB() {
    var l = D, n = l.photos.length;
    var sp = [
      ['i-bed', l.bedrooms, 'Phòng ngủ'], ['i-bath', l.bathrooms, 'Phòng tắm'], ['i-area', l.area_m2 + ' m²', 'Diện tích'], ['i-sofa', 'Đủ', 'Nội thất'],
      ['i-sea', l.view === 'sea' ? 'Biển' : null, 'View'], ['i-paw', l.pet_policy === 'allowed' ? 'Được' : 'Không', 'Thú cưng'], ['i-calendar', dm(l.available_from), 'Trống từ'], ['i-tag', l.deposit_months ? l.deposit_months + ' th' : null, 'Cọc']];
    var h = barB('Chi tiết căn', '‹ Quay lại') + '<div class="scroll"><div class="galwrap"><div class="gal" id="gal">' +
      l.photos.map(function (p) { return '<div class="gal__s"><img src="' + img(p) + '" alt=""></div>'; }).join('') + '</div>' +
      '<span class="bc__st"><i class="dot"></i>' + stLabel(l) + '</span><span class="gal__n" id="galn">1/' + n + '</span><span class="gal__dots" id="gald">' + l.photos.map(function (p, i) { return '<i' + (i ? '' : ' class="on"') + '></i>'; }).join('') + '</span></div>' +
      '<div class="sheet"><div class="sheet__p"><span class="num">' + tr(l.price_vnd) + '</span><small>/tháng</small></div>' +
      '<p class="sheet__nm">' + l.bedrooms + 'PN · ' + name(l) + '</p><p class="sheet__ad">' + l.district + '</p>' +
      '<span class="mkt">' + ic('x-chart') + fk('Thấp hơn 12% giá thị trường') + '</span>' +
      '<div class="who"><span class="av">' + l.broker.initials + '</span><span><b>Chủ nhà · ' + l.broker.name + '</b><span class="mono">' + l.broker.phone + '</span></span></div>' +
      '<div class="sg">' + sp.map(function (s) { return '<div class="sgi">' + ic(s[0]) + (s[1] == null ? '<b class="q">Chưa rõ</b>' : '<b>' + s[1] + '</b>') + '<span>' + s[2] + '</span></div>'; }).join('') + '</div></div>' +
      '<div class="bchips">' + l.highlights.map(function (x) { return '<span class="bchip bchip--hl">' + ic('i-sparkle') + x + '</span>'; }).join('') +
      l.amenities.map(function (a) { var m = amen(a); return '<span class="bchip">' + ic(m[1]) + m[0] + '</span>'; }).join('') + '</div><div class="botbody"></div>' +
      '<div class="rows">' + rw('x-users', 'Khách hợp với căn này', fk('2 khách'), 'Gửi căn cho khách phù hợp') + rw('x-edit', 'Sửa thông tin', 'Thiếu ' + miss + ' mục', '', true) + rw('i-doc', 'Bài đăng', 'Tiếng Việt') + rw('x-send', 'Hoạt động', 'Đã gửi ' + fk(5) + ' lần') + '</div></div>' +
      '<div class="bbar"><button class="bbtn">' + ic('i-phone') + 'Gọi chủ nhà</button><button class="bbtn bbtn--sub">' + ic('x-send') + 'Gửi khách</button></div>';
    return h;
  }
  function rw(icon, t, v, s, attn) {
    return '<button class="rw"><span class="ri">' + ic(icon) + '</span><span><b>' + t + '</b>' + (s ? '<small>' + s + '</small>' : '') + '</span><span class="rv' + (attn ? ' attn' : '') + '">' + v + ic('i-chevron') + '</span></button>';
  }

  var S = { 'a-home': homeA, 'a-list': listA, 'a-detail': detailA, 'b-home': homeB, 'b-list': listB, 'b-detail': detailB };
  Object.keys(S).forEach(function (k) { var el = document.querySelector('[data-screen="' + k + '"]'); if (el) el.innerHTML = S[k](); });
  var f = document.getElementById('foot'); if (f) f.innerHTML = FOOT;
  /* gallery B: dem anh + cham theo cuon */
  var g = document.getElementById('gal');
  if (g) g.addEventListener('scroll', function () {
    var i = Math.round(g.scrollLeft / g.clientWidth), d = document.querySelectorAll('#gald i');
    for (var j = 0; j < d.length; j++) d[j].className = j === i ? 'on' : '';
    document.getElementById('galn').textContent = (i + 1) + '/' + d.length;
  });
  /* sang / toi */
  var btns = document.querySelectorAll('.tog button');
  function setT(t) { document.documentElement.setAttribute('data-theme', t); for (var i = 0; i < btns.length; i++) btns[i].className = btns[i].getAttribute('data-t') === t ? 'on' : ''; }
  for (var i = 0; i < btns.length; i++) btns[i].addEventListener('click', function () { setT(this.getAttribute('data-t')); });
  var q = /theme=dark/.test(location.search) ? 'dark' : 'light'; setT(q);
})();
