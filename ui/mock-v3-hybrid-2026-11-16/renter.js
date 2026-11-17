/* v3 hybrid: mini app KHACH THUE (4 man) tu data.js (9 can that). Moi thu danh dau bang dau dao (.fk) la gia:
   yeu cau thue cua khach, gio hen, so dien thoai day du, so ngay con lai, thu tu goi y. So khop x/5 tinh that tu du lieu can + yeu cau gia. */
(function () {
  var M = window.MOCK, L = M.listings, BASE = '../mock-renter-2026-11-08/_base/';
  var root = document.documentElement;
  function img(p) { return (window.IMG && window.IMG[p]) || (BASE + p); }
  function ic(n, c) { return '<svg class="ic ' + (c || '') + '" aria-hidden="true"><use href="#' + n + '"/></svg>'; }
  function fk(x) { return '<span class="fk">' + x + '</span>'; }
  function tr(n) { return (Math.round(n / 1e5) / 10).toString().replace('.', ',') + 'tr'; }
  function name(l) { return (l.street ? l.street.replace(' (mẫu)', '').replace(/\s+/g, ' ') : l.title_vi.replace(' · ' + l.district, '')); }
  function short(l) { return l.street ? l.street.replace(' (mẫu)', '').replace(/^Đường /, '') : l.district; }
  function spec(l) { return l.bedrooms + 'PN · ' + l.bathrooms + 'WC' + (l.area_m2 ? ' · ' + l.area_m2 + ' m²' : '') + ' · ' + l.district; }
  function dm(s) { return s ? s.slice(8, 10) + '/' + s.slice(5, 7) : null; }
  function bar(t, left) { return '<div class="fakebar"><i>' + (left || 'Đóng') + '</i><span>' + t + '</span><span class="dots"></span></div>'; }
  var HOMEIND = '<span class="homeind"></span>';
  var PHONE = '0905 123 123'; /* gia: so that bi che trong data.js */

  /* yeu cau thue cua khach (GIA, dang theo yeu cau that trong data.js: 2PN, Son Tra, toi 16tr) */
  var REQ = { bed: 2, area: 'Sơn Trà', max: 16e6 };
  function fit(l) {
    return [['Đủ ' + REQ.bed + ' phòng ngủ', l.bedrooms === REQ.bed], ['Khu ' + REQ.area, l.district === REQ.area],
      ['Giá tới ' + tr(REQ.max), l.price_vnd <= REQ.max], ['Cho nuôi thú cưng', l.pet_policy === 'allowed'], ['View biển', l.view === 'sea']];
  }
  function score(l) { return fit(l).filter(function (f) { return f[1]; }).length; }
  var AV = L.filter(function (l) { return l.status === 'available'; });
  var OFF = AV.slice().sort(function (a, b) { return score(b) - score(a) || a.price_vnd - b.price_vnd; }).slice(0, 5);
  var SAVED = [OFF[0], OFF[1], OFF[2]]; /* 3 can da luu de so sanh */
  var D = OFF[0];
  function fcls(s) { return s >= 4 ? 'fit--hi' : s === 3 ? 'fit--mid' : 'fit--lo'; }

  /* ---------- a. trang chinh khach ---------- */
  function nav(icon, t, v) { return '<a class="gr nav">' + ic(icon) + '<b>' + t + '</b><span class="rv">' + (v || '') + ic('i-chevron') + '</span></a>'; }
  function rhome() {
    var h = bar('TrueNest') + '<div class="scroll">';
    h += '<div class="hi"><h1>Chào Anna</h1><span class="mono">T2 · 16/11</span></div>';
    h += '<div class="today"><div class="today__top"><span class="today__n">2</span><span class="today__l">việc cần làm hôm nay<small>' + fk('10:00') + ' mai xem 2 căn</small></span></div>' +
      '<button class="trow"><img src="' + img(OFF[0].photos[0]) + '" alt=""><span class="trow__b"><b>Xem nhà mai 10:00 · 2 căn</b><span>' + fk('Kevin Do') + ' đã xác nhận giờ</span></span>' + ic('x-arrow') + '</button>' +
      '<button class="trow"><span class="tic">' + ic('i-message') + '</span><span class="trow__b"><b>Buổi xem hôm qua thế nào?</b><span>1 chạm mỗi căn</span></span>' + ic('x-arrow') + '</button></div>';
    h += '<div class="sech"><span>Yêu cầu thuê đang mở</span></div><div class="req"><div class="req__t"><span><b>' + REQ.bed + 'PN · ' + REQ.area + ' · tới ' + tr(REQ.max) + '</b><span class="req__s" style="display:block">Còn ' + fk('6 ngày') + ' · ' + OFF.length + ' căn đã gợi ý</span></span><button class="req__e">Sửa</button></div>' +
      '<div class="bchips"><span class="bchip">' + ic('i-bed') + REQ.bed + ' phòng ngủ</span><span class="bchip">' + ic('i-map') + REQ.area + '</span><span class="bchip">' + ic('i-tag') + 'Tới ' + tr(REQ.max) + '</span><span class="bchip">' + ic('i-paw') + 'Nuôi pet</span></div></div>';
    h += '<div class="sech"><span>Của bạn</span></div><div class="grp">' +
      nav('i-sparkle', 'Đề xuất', '<span class="bd">' + OFF.length + ' căn</span>') + nav('i-heart', 'Đã lưu', SAVED.length) + nav('i-calendar', 'Lịch xem', fk(2)) + nav('i-user', 'Hồ sơ', 'Anna K.') + '</div></div>' + HOMEIND;
    return h;
  }

  /* ---------- b. de xuat ---------- */
  var nSea = OFF.filter(function (l) { return l.view === 'sea'; }).length,
    nPet = OFF.filter(function (l) { return l.pet_policy === 'allowed'; }).length,
    nU15 = OFF.filter(function (l) { return l.price_vnd < 15e6; }).length;
  function card(l) {
    var s = score(l);
    return '<article class="lr rc" data-sea="' + (l.view === 'sea' ? 1 : 0) + '" data-pet="' + (l.pet_policy === 'allowed' ? 1 : 0) + '" data-u15="' + (l.price_vnd < 15e6 ? 1 : 0) + '">' +
      '<span class="lr__img"><img src="' + img(l.photos[0]) + '" alt=""><i class="dot" title="Còn trống"></i></span>' +
      '<span class="lr__body"><span class="lr__l1">' + name(l) + '</span><span class="lr__l2">' + spec(l) + '</span><span class="lr__l3">Còn trống · ' + l.broker.name + '</span></span>' +
      '<span class="lr__side"><span class="num">' + tr(l.price_vnd).replace('tr', '') + '<small>tr</small></span><span class="fit ' + fcls(s) + '" title="Khớp ' + s + ' trên 5 yêu cầu">' + s + '/5</span></span>' +
      '<div class="acts"><button class="act act--save" aria-pressed="false">' + ic('i-heart') + '<span>Lưu</span></button><button class="act act--skip" aria-pressed="false"><span>Bỏ qua</span></button></div></article>';
  }
  function roffers() {
    var h = bar('Đề xuất', '‹ Quay lại') + '<div class="scroll"><div class="rh"><h1>Căn dành cho bạn</h1><span class="mono">' + fk('Kevin Do') + ' chọn · ' + OFF.length + ' căn · khớp tính theo yêu cầu ' + fk('') + '</span></div>' +
      '<div class="fchips" style="padding-top:8px"><span class="pill on" data-f="all">Tất cả <em>' + OFF.length + '</em></span><span class="pill" data-f="sea">View biển <em>' + nSea + '</em></span><span class="pill" data-f="pet">Nuôi pet <em>' + nPet + '</em></span><span class="pill" data-f="u15">Dưới 15tr <em>' + nU15 + '</em></span><span class="pill" data-f="skip">Đã bỏ <em id="nskip">0</em></span></div>' +
      '<div class="lst rlst">' + OFF.map(card).join('') + '</div></div>' + HOMEIND;
    return h;
  }

  /* ---------- c. chi tiet can phia khach ---------- */
  var AMEN = { gym: ['Phòng gym', 'i-gym'], pool: ['Hồ bơi', 'i-pool'], cleaning: ['Dọn phòng', 'i-sparkle'], security: ['An ninh 24/7', 'i-lock'],
    wifi: ['Wifi', 'i-wifi'], elevator: ['Thang máy', 'i-elevator'], parking: ['Bãi xe', 'i-car'] };
  function amen(a) { var k = String(a).toLowerCase(); return AMEN[k] || null; }
  function irow(k, v) { return '<div class="irow"><span>' + k + '</span>' + (v == null ? '<b class="q">Chưa rõ</b>' : '<b>' + v + '</b>') + '</div>'; }
  function rdetail() {
    var l = D, n = l.photos.length, s = score(l);
    var sp = [['i-bed', l.bedrooms, 'Phòng ngủ'], ['i-bath', l.bathrooms, 'Phòng tắm'], ['i-area', l.area_m2 + ' m²', 'Diện tích'], ['i-sofa', 'Đủ', 'Nội thất'],
      ['i-sea', l.view === 'sea' ? 'Biển' : null, 'View'], ['i-paw', l.pet_policy === 'allowed' ? 'Được' : 'Không', 'Thú cưng'], ['i-calendar', dm(l.available_from), 'Trống từ'], ['i-tag', l.deposit_months ? l.deposit_months + ' th' : null, 'Cọc']];
    var h = bar('Chi tiết căn', '‹ Quay lại') + '<div class="scroll"><div class="galwrap"><div class="gal" id="rgal">' +
      l.photos.map(function (p) { return '<div class="gal__s"><img src="' + img(p) + '" alt=""></div>'; }).join('') + '</div>' +
      '<span class="pillst"><i class="dot"></i>Còn trống</span><span class="gal__n" id="rgaln">1/' + n + '</span><span class="gal__dots" id="rgald">' + l.photos.map(function (p, i) { return '<i' + (i ? '' : ' class="on"') + '></i>'; }).join('') + '</span></div>' +
      '<div class="sheet"><div class="sheet__p"><span class="num">' + tr(l.price_vnd) + '</span><small>/tháng</small></div>' +
      '<p class="sheet__nm">' + l.bedrooms + 'PN · ' + name(l) + '</p><p class="sheet__ad">' + l.district + '</p>' +
      '<span class="mkt">' + ic('i-check') + 'Khớp ' + s + '/5 yêu cầu của bạn ' + fk('') + '</span>' +
      '<div class="who"><span class="av">' + l.broker.initials + '</span><span><b>Môi giới · ' + l.broker.name + '</b><span class="tel">Số hiện sau khi môi giới xác nhận giờ xem</span></span></div>' +
      '<div class="sg">' + sp.map(function (x) { return '<div class="sgi">' + ic(x[0]) + (x[1] == null ? '<b class="q">Chưa rõ</b>' : '<b>' + x[1] + '</b>') + '<span>' + x[2] + '</span></div>'; }).join('') + '</div></div>' +
      '<div class="fitrow"><div class="fitrow__t"><span>Hợp với yêu cầu của bạn</span><span class="fit ' + fcls(s) + '">' + s + '/5</span></div>' +
      fit(l).map(function (f) { return '<span class="bchip ' + (f[1] ? 'ok' : 'no') + '">' + ic(f[1] ? 'i-check' : 'i-x') + f[0] + '</span>'; }).join('') + '</div>' +
      '<div class="bchips">' + l.highlights.slice(0, 2).map(function (x) { return '<span class="bchip bchip--hl">' + ic('i-sparkle') + x + '</span>'; }).join('') +
      l.amenities.map(function (a) { var m = amen(a); return m ? '<span class="bchip">' + ic(m[1]) + m[0] + '</span>' : ''; }).join('') + '</div><div class="botbody"></div>' +
      '<div class="mapph" role="img" aria-label="Bản đồ giữ chỗ"><span class="pin">' + ic('i-map') + '</span><span class="cap">Bản đồ giữ chỗ · ' + l.district + '</span></div>' +
      '<div class="info">' + irow('Đặt cọc', l.deposit_months ? l.deposit_months + ' tháng' : null) + irow('Thuê tối thiểu', l.min_lease_months ? l.min_lease_months + ' tháng' : null) +
      irow('Phí quản lý', l.management_fee ? tr(l.management_fee) + '/tháng' : null) + irow('Trống từ', dm(l.available_from)) + '</div></div>' +
      '<div class="bbar"><button class="bbtn">' + ic('i-calendar') + 'Đặt lịch xem</button><button class="bbtn bbtn--sub">' + ic('i-message') + 'Hỏi môi giới</button></div>' + HOMEIND;
    return h;
  }

  /* ---------- c1. hoi nhanh moi gioi qua bot (khong lo so) ---------- */
  function rask() {
    var l = D, qs = ['Căn còn trống không?', 'Nuôi thú cưng được không?', 'Giá có thương lượng không?', 'Xin thêm ảnh hoặc video', 'Cọc và phí quản lý thế nào?'];
    return bar('Hỏi môi giới', '‹ Quay lại') + '<div class="scroll"><div class="rh"><h1>Hỏi nhanh về căn này</h1><span class="mono">' + short(l) + ' · ' + tr(l.price_vnd) + '</span></div>' +
      '<div class="sech"><span>Câu hay hỏi</span></div><div class="fchips" style="flex-wrap:wrap">' + qs.map(function (q, i) { return '<span class="pill' + (i === 1 ? ' on' : '') + '" data-d>' + q + '</span>'; }).join('') + '</div>' +
      '<div class="sech"><span>Hoặc viết câu của bạn</span></div><div class="grp"><div class="gr" style="min-height:96px;align-items:flex-start"><span class="mono" style="opacity:.7">Ví dụ: Căn có cho đậu ô tô không?</span></div></div>' +
      '<p class="cmpnote">Câu hỏi gửi qua bot TrueNest tới ' + l.broker.name + ', số điện thoại hai bên không lộ. Trả lời hiện trong chat với bot. Muốn xem nhà thì bấm Đặt lịch xem.</p></div>' +
      '<div class="bbar"><button class="bbtn">' + ic('i-message') + 'Gửi qua bot</button></div>' + HOMEIND;
  }

  /* ---------- c2. dat lich xem (khach chon ngay + buoi, moi gioi chot gio) ---------- */
  function rbook() {
    var days = [['T3', '17/11'], ['T4', '18/11'], ['T5', '19/11'], ['T6', '20/11'], ['T7', '21/11']];
    var h = bar('Đặt lịch xem', '‹ Quay lại') + '<div class="scroll"><div class="rh"><h1>Chọn lúc bạn rảnh</h1><span class="mono">' + SAVED.length + ' căn · môi giới sẽ chốt giờ cụ thể</span></div>' +
      '<div class="sech"><span>Căn muốn xem</span></div><div class="grp">' + SAVED.map(function (l) { return '<a class="gr nav">' + ic('i-check') + '<b>' + short(l) + '</b><span class="rv">' + tr(l.price_vnd) + '</span></a>'; }).join('') + '</div>' +
      '<div class="sech"><span>Ngày rảnh</span></div><div class="fchips">' + days.map(function (d, i) { return '<span class="pill' + (i < 2 ? ' on' : '') + '" data-d>' + d[0] + ' ' + d[1] + '</span>'; }).join('') + '</div>' +
      '<div class="sech"><span>Buổi rảnh</span></div><div class="fchips"><span class="pill on" data-d>Sáng 8–12h</span><span class="pill" data-d>Chiều 13–17h</span><span class="pill on" data-d>Tối 18–20h</span></div>' +
      '<p class="cmpnote">Số điện thoại môi giới sẽ hiện sau khi họ xác nhận giờ xem.</p></div>' +
      '<div class="bbar"><button class="bbtn">' + ic('i-calendar') + 'Gửi lịch rảnh cho ' + short(SAVED[0]).split(' ')[0] + ' và ' + (SAVED.length - 1) + ' căn khác</button></div>' + HOMEIND;
    return h;
  }
  /* ---------- c3. lich xem: cho chot -> da chot (moi hien so) ---------- */
  function rsched() {
    var a = SAVED[0], b = SAVED[1];
    function row(l, st) {
      return '<article class="lr"><span class="lr__img"><img src="' + img(l.photos[0]) + '" alt=""></span><span class="lr__body"><span class="lr__l1">' + name(l) + '</span><span class="lr__l2">' + (st ? 'T3 17/11 · 10:00 · ' + fk('') : 'Đã gửi lịch rảnh · chưa có giờ') + '</span><span class="lr__l3">' + (st ? 'Môi giới · ' + l.broker.name + ' · ' + fk(PHONE) : 'Môi giới · ' + l.broker.name + ' · số chưa hiện') + '</span></span>' +
        '<span class="lr__side"><span class="bd">' + (st ? 'Đã chốt' : 'Chờ chốt') + '</span></span></article>';
    }
    return bar('Lịch xem', '‹ Quay lại') + '<div class="scroll"><div class="rh"><h1>Lịch xem</h1><span class="mono">2 căn · số môi giới hiện khi đã chốt giờ</span></div>' +
      '<div class="sech"><span>Đã chốt giờ</span></div><div class="lst rlst">' + row(a, true) + '</div>' +
      '<div class="sech"><span>Chờ môi giới chốt</span></div><div class="lst rlst">' + row(b, false) + '</div></div>' +
      '<div class="bbar"><button class="bbtn">' + ic('i-phone') + 'Gọi môi giới căn đã chốt</button></div>' + HOMEIND;
  }

  /* ---------- d0. da luu: chon can de so sanh ---------- */
  function scard(l) {
    var s = score(l);
    return '<article class="lr rc rs" data-id="' + l.id + '">' +
      '<span class="lr__img"><img src="' + img(l.photos[0]) + '" alt=""><i class="dot" title="Còn trống"></i></span>' +
      '<span class="lr__body"><span class="lr__l1">' + name(l) + '</span><span class="lr__l2">' + spec(l) + '</span><span class="lr__l3">Còn trống · ' + l.broker.name + '</span></span>' +
      '<span class="lr__side"><span class="num">' + tr(l.price_vnd).replace('tr', '') + '<small>tr</small></span><span class="fit ' + fcls(s) + '">' + s + '/5</span></span>' +
      '<div class="acts"><button class="act act--cmp on" aria-pressed="true">' + ic('i-check') + '<span>Chọn so sánh</span></button></div></article>';
  }
  function rsaved() {
    return bar('Đã lưu', '‹ Quay lại') + '<div class="scroll"><div class="rh"><h1>Căn đã lưu</h1><span class="mono">' + SAVED.length + ' căn · chọn 2–3 căn để so sánh</span></div>' +
      '<div class="lst rlst">' + SAVED.map(scard).join('') + '</div></div>' +
      '<div class="bbar"><button class="bbtn" id="rcmpgo">' + ic('i-sparkle') + 'So sánh ' + SAVED.length + ' căn</button></div>' + HOMEIND;
  }

  /* ---------- d. so sanh ---------- */
  function rcmp() {
    var S = SAVED, minP = Math.min.apply(null, S.map(function (l) { return l.price_vnd; })), maxS = Math.max.apply(null, S.map(score)), maxA = Math.max.apply(null, S.map(function (l) { return l.area_m2; }));
    var cheap = S.filter(function (l) { return l.price_vnd === minP; })[0], bestf = S.filter(function (l) { return score(l) === maxS; })[0];
    function cells(label, fn, best) { /* fn(l) -> [text, cls]; best(l) -> bool */
      return '<div class="l">' + label + '</div>' + S.map(function (l) { var r = fn(l); return '<div class="v ' + (r[1] || '') + (best && best(l) ? ' best' : '') + '">' + r[0] + '</div>'; }).join('');
    }
    function q(x, f) { return x == null ? ['Chưa rõ', 'q'] : [f ? f(x) : x]; }
    var h = bar('So sánh', '‹ Đã lưu') + '<div class="scroll"><div class="rh"><h1>So sánh ' + S.length + ' căn</h1><span class="mono">Đã lưu ' + SAVED.length + ' căn · tối đa 3 căn cạnh nhau</span></div>' +
      '<div class="glc"><div><small>Rẻ nhất</small><b>' + tr(cheap.price_vnd) + '</b><em>' + short(cheap) + '</em></div><div><small>Hợp nhất</small><b>' + maxS + '/5</b><em>' + short(bestf) + '</em></div></div>' +
      '<div class="cmp"><div class="hl"></div>' + S.map(function (l) { return '<div class="h"><img src="' + img(l.photos[0]) + '" alt=""><span class="x" aria-label="Bỏ khỏi so sánh">' + ic('i-x') + '</span><b>' + short(l) + '</b></div>'; }).join('') +
      cells('Giá / tháng', function (l) { return [tr(l.price_vnd)]; }, function (l) { return l.price_vnd === minP; }) +
      cells('Khớp bạn', function (l) { return [score(l) + '/5']; }, function (l) { return score(l) === maxS; }) +
      cells('Diện tích', function (l) { return [l.area_m2 + ' m²']; }, function (l) { return l.area_m2 === maxA; }) +
      cells('PN · WC', function (l) { return [l.bedrooms + ' · ' + l.bathrooms]; }) +
      cells('Cọc', function (l) { return q(l.deposit_months, function (x) { return x + ' th'; }); }) +
      cells('Phí quản lý', function (l) { return q(l.management_fee, tr); }) +
      cells('Thú cưng', function (l) { return [l.pet_policy === 'allowed' ? 'Được' : 'Không', 't']; }, function (l) { return l.pet_policy === 'allowed'; }) +
      cells('View', function (l) { return l.view === 'sea' ? ['Biển', 't'] : ['Chưa rõ', 'q']; }) +
      cells('Trống từ', function (l) { return q(dm(l.available_from)); }) + '</div>' +
      '<p class="cmpnote">Nền xanh = tốt nhất theo hàng. "Chưa rõ" = tin chưa ghi. Khớp tính theo yêu cầu ' + fk('') + '.</p></div>' +
      '<div class="bbar"><button class="bbtn">' + ic('i-calendar') + 'Đặt lịch xem ' + S.length + ' căn</button></div>' + HOMEIND;
    return h;
  }

  var S = { rhome: rhome, roffers: roffers, rdetail: rdetail, rask: rask, rbook: rbook, rsaved: rsaved, rcmp: rcmp, rsched: rsched };
  Object.keys(S).forEach(function (k) { var el = document.querySelector('[data-screen="' + k + '"]'); if (el) el.innerHTML = S[k](); });
  var rf = document.getElementById('rfoot');
  if (rf) rf.innerHTML = '<p class="foot">' + fk('') + ' = số/tên giả để mẫu có hình dạng: tên khách và yêu cầu thuê (2PN, Sơn Trà, tới 16tr), giờ hẹn, số điện thoại đầy đủ (số thật bị che trong data.js), số ngày còn lại của yêu cầu, tên môi giới đã chọn. Căn, giá, ảnh, thông số lấy từ data.js (9 căn thật). Điểm khớp x/5 tính thật từ dữ liệu từng căn so với yêu cầu giả: đủ số phòng ngủ, đúng khu, giá trong ngân sách, cho nuôi thú cưng, view biển. Năm căn đề xuất = năm căn còn trống có điểm khớp cao nhất; ba căn đã lưu = ba căn đầu. Bản đồ chỉ là chỗ giữ chỗ, chưa có ảnh bản đồ. Mẫu chỉ vẽ trạng thái có dữ liệu; chưa vẽ đang tải, rỗng, lỗi mạng, hết phiên.</p>';

  /* thu vien anh */
  var g = document.getElementById('rgal');
  if (g) g.addEventListener('scroll', function () {
    var i = Math.round(g.scrollLeft / g.clientWidth), d = document.querySelectorAll('#rgald i');
    for (var j = 0; j < d.length; j++) d[j].className = j === i ? 'on' : '';
    document.getElementById('rgaln').textContent = (i + 1) + '/' + d.length;
  });

  /* Luu / Bo qua + loc nhanh */
  var ROOF = document.querySelector('[data-screen="roffers"]');
  function refresh() {
    if (!ROOF) return;
    var f = (ROOF.querySelector('.pill.on') || {}).getAttribute ? ROOF.querySelector('.pill.on').getAttribute('data-f') : 'all', cs = ROOF.querySelectorAll('.rc'), sk = 0;
    for (var i = 0; i < cs.length; i++) {
      var c = cs[i], skipped = c.classList.contains('is-skip'); if (skipped) sk++;
      var show = f === 'all' ? true : f === 'skip' ? skipped : c.getAttribute('data-' + f) === '1';
      c.classList.toggle('hid', !show);
    }
    var ns = document.getElementById('nskip'); if (ns) ns.textContent = sk;
  }
  if (ROOF) {
    ROOF.addEventListener('click', function (e) {
      var b = e.target.closest ? e.target.closest('button.act, .pill') : null; if (!b) return;
      if (b.classList.contains('pill')) {
        var ps = ROOF.querySelectorAll('.pill'); for (var i = 0; i < ps.length; i++) ps[i].classList.toggle('on', ps[i] === b);
      } else {
        var card = b.closest('.rc'), on = !b.classList.contains('on');
        if (b.classList.contains('act--save')) { b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); b.querySelector('span').textContent = on ? 'Đã lưu' : 'Lưu'; if (on) { card.classList.remove('is-skip'); var k = card.querySelector('.act--skip'); k.classList.remove('on'); k.setAttribute('aria-pressed', 'false'); k.querySelector('span').textContent = 'Bỏ qua'; } }
        else { b.classList.toggle('on', on); b.setAttribute('aria-pressed', on); b.querySelector('span').textContent = on ? 'Đã bỏ · hoàn tác' : 'Bỏ qua'; card.classList.toggle('is-skip', on); if (on) { var sv = card.querySelector('.act--save'); sv.classList.remove('on'); sv.setAttribute('aria-pressed', 'false'); sv.querySelector('span').textContent = 'Lưu'; } }
      }
      refresh();
    });
  }

  var RA = document.querySelector('[data-screen="rask"]');
  if (RA) RA.addEventListener('click', function (e) { var p = e.target.closest ? e.target.closest('.pill[data-d]') : null; if (p) p.classList.toggle('on'); });
  var RB = document.querySelector('[data-screen="rbook"]');
  if (RB) RB.addEventListener('click', function (e) { var p = e.target.closest ? e.target.closest('.pill[data-d]') : null; if (p) p.classList.toggle('on'); });

  /* Da luu: chon can, nut So sanh can 2-3 can */
  var RS = document.querySelector('[data-screen="rsaved"]');
  if (RS) RS.addEventListener('click', function (e) {
    var b = e.target.closest ? e.target.closest('button.act--cmp') : null; if (!b) return;
    var on = !b.classList.contains('on'), all = RS.querySelectorAll('.act--cmp.on').length;
    if (on && all >= 3) return;
    b.classList.toggle('on', on); b.setAttribute('aria-pressed', on);
    b.querySelector('span').textContent = on ? 'Chọn so sánh' : 'Chọn';
    var n = RS.querySelectorAll('.act--cmp.on').length, go = RS.querySelector('#rcmpgo');
    go.disabled = n < 2; go.lastChild.textContent = n < 2 ? 'Chọn thêm căn để so sánh' : 'So sánh ' + n + ' căn';
  });

  /* cong tac Moi gioi | Khach thue; moi che do nho kieu danh sach rieng (khach mac dinh the anh lon) */
  var LIST = { broker: 'chat', renter: 'anh' }, mode = 'broker';
  var lb = document.querySelectorAll('.lay button');
  for (var i = 0; i < lb.length; i++) lb[i].addEventListener('click', function () { LIST[mode] = this.getAttribute('data-l'); });
  function setM(m) {
    mode = m; root.setAttribute('data-mode', m);
    var b = document.querySelectorAll('.mod button'); for (var i = 0; i < b.length; i++) b[i].classList.toggle('on', b[i].getAttribute('data-m') === m);
    var t = document.querySelector('.lay button[data-l="' + LIST[m] + '"]'); if (t) { t.click(); LIST[m] = t.getAttribute('data-l'); }
  }
  var mb = document.querySelectorAll('.mod button');
  for (var j = 0; j < mb.length; j++) mb[j].addEventListener('click', function () { setM(this.getAttribute('data-m')); });
  var lm = /list=(\w+)/.exec(location.search); if (lm) LIST.renter = lm[1];
  setM(/mode=renter/.test(location.search) ? 'renter' : 'broker');
  window.__V3R = { off: OFF.map(function (l) { return l.id; }), saved: SAVED.map(function (l) { return l.id; }) };
})();
