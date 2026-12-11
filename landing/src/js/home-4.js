document.addEventListener("DOMContentLoaded",function(){/* Demo dong cho trang /gioi-thieu: mot bo chay chung, kich ban o /static/landing/demos.json.
   Tu chay khi cuon toi (IntersectionObserver), co nut phat lai va nut chuyen Bot Telegram / Mini app.
   prefers-reduced-motion: hien trang thai cuoi, khong chay animation. Khong thu vien ngoai. */
(function () {
  var RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  function esc(t) { return String(t).replace(/&/g, '&amp;').replace(/<(?!\/?(b|i|u|code)>)/g, '&lt;').replace(/&amp;(lt|gt|amp);/g, '&$1;'); }
  function h(tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; }
  var IMG = null;
  function isrc(n) { return (window.TN_IMG && window.TN_IMG[n + '.jpg']) || (IMG + n + '.jpg'); }

  function Demo(root, sc) {
    var self = this; this.root = root; this.sc = sc; this.tok = 0; this.seen = false;
    root.innerHTML = '';
    var bar = h('div', 'dm-bar'), tabs = h('div', 'dm-tabs');
    this.bC = h('button', 'on', '<span aria-hidden="true">↻ </span>Bot Telegram'); this.bC.setAttribute('aria-label', 'Bot Telegram, phát lại / replay'); this.bA = h('button', '', 'Mini app');
    this.bC.type = this.bA.type = 'button';
    tabs.appendChild(this.bC); tabs.appendChild(this.bA);
    var re = h('button', 'dm-re', '↻'); re.type = 'button'; re.setAttribute('aria-label', 'Phát lại / Replay');
    bar.appendChild(tabs);
    if (sc.only) { this.bC.innerHTML = '<span aria-hidden="true">↻ </span>' + sc.only; this.bA.hidden = true; }
    var ph = h('div', 'dm-phone'), chat = h('div', 'dm-chat');
    chat.innerHTML = '<div class="dm-hd"><span class="dm-av">' + esc(sc.av) + '</span><span><b>' + esc(sc.name) + '</b><small>bot</small></span></div>';
    this.msgs = h('div', 'dm-msgs'); this.list = h('div', 'dm-in'); this.msgs.appendChild(this.list); chat.appendChild(this.msgs);
    chat.appendChild(h('div', 'dm-cmp', 'Message'));
    this.app = h('div', 'dm-app');
    ph.appendChild(h('div', 'dm-sb', '<b>9:41</b><span><svg viewBox="0 0 17 12" fill="currentColor"><rect x="0" y="8" width="3" height="4" rx=".8"/><rect x="4.7" y="5.5" width="3" height="6.5" rx=".8"/><rect x="9.4" y="3" width="3" height="9" rx=".8"/><rect x="14" y="0" width="3" height="12" rx=".8"/></svg><svg viewBox="0 0 16 12" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M1.2 4.3a9.600 9.600 0 0 1 13.600 0M3.600 6.900a6.200 6.200 0 0 1 8.800 0M6 9.400a2.800 2.800 0 0 1 4 0"/></svg><svg viewBox="0 0 27 12" fill="currentColor"><rect x=".5" y=".5" width="22" height="11" rx="3.300" fill="none" stroke="currentColor" opacity=".4"/><rect x="2" y="2" width="19" height="8" rx="2"/><path d="M24.200 4v4c.9-.3 1.600-1.100 1.600-2s-.7-1.700-1.600-2z" opacity=".45"/></svg></span>'));
    ph.appendChild(chat); ph.appendChild(this.app);
    root.appendChild(bar); root.appendChild(ph);
    this.bC.onclick = function () { self.play(); };
    this.bA.onclick = function () { self.stop(); self.show(self.sc.steps.length); if (self.sc.mini) self.mini(); self.tab('app'); };
    re.onclick = function () { self.play(); };
    if (!sc.mini && !sc.steps.some(function (s) { return s.k === 'app'; })) this.bA.style.display = 'none';
    this.show(RM ? sc.steps.length : (sc.only ? 1 : 0));
    if (RM) this.tab('chat');
    if (sc.only) this.tab('app');
  }
  Demo.prototype.tab = function (t) {
    this.root.setAttribute('data-tab', t);
    this.bC.className = t === 'chat' || this.sc.only ? 'on' : ''; this.bA.className = t === 'app' ? 'on' : '';
  };
  /* SCR-BEGIN gen_screens.py */
  /* ===== Man mini app dung tay (gen_screens.py). Doi chieu v3: tung ham ghi ten lop/hàm goc. ===== */

  function ic(p, s) { return '<svg width="' + (s || 16) + '" height="' + (s || 16) + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' + p + '</svg>'; }
  var P = {
    plus: '<path d="M12 5v14M5 12h14"/>',
    key: '<circle cx="7.5" cy="15.5" r="4.5"/><path d="m11 12 9-9M16 7l3 3"/>',
    hourglass: '<path d="M6 2h12M6 22h12M7 2c0 6 5 7 5 10s-5 4-5 10M17 2c0 6-5 7-5 10s5 4 5 10"/>',
    chat: '<path d="M21 12a8 8 0 0 1-11.5 7.2L3 21l1.8-5.5A8 8 0 1 1 21 12z"/>',
    x: '<circle cx="12" cy="12" r="9"/><path d="m9 9 6 6M15 9l-6 6"/>',
    phone: '<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/>',
    bed: '<path d="M2 18v-7a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v7M2 18h20M2 14h20M6 9V6h5v3"/>',
    bath: '<path d="M4 12h16v3a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4zM6 12V6a2 2 0 0 1 4 0M7 19l-1 2M17 19l1 2"/>',
    area: '<path d="m15 3 6 0 0 6M9 21H3v-6M21 3l-7 7M3 21l7-7"/>',
    sofa: '<path d="M4 11V8a3 3 0 0 1 3-3h10a3 3 0 0 1 3 3v3M2 13a2 2 0 0 1 4 0v2h12v-2a2 2 0 0 1 4 0v4H2zM6 17v2M18 17v2"/>',
    eye: '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    paw: '<circle cx="6" cy="10" r="1.6"/><circle cx="10" cy="6" r="1.6"/><circle cx="14" cy="6" r="1.6"/><circle cx="18" cy="10" r="1.6"/><path d="M8 17c0-3 2-5 4-5s4 2 4 5c0 2-2 2-4 1-2 1-4 1-4-1z"/>',
    cal: '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
    tag: '<path d="M20.6 13.4 13.4 20.6a2 2 0 0 1-2.8 0L2 12V2h10l8.6 8.6a2 2 0 0 1 0 2.8z"/><circle cx="7" cy="7" r="1.2"/>'
  };
  function I(n, s) { return ic(P[n], s); }
  function pill(t, c) { return '<span class="pill ' + c + '">' + t + '</span>'; }

  var PH = function (n) { return '<img loading="lazy" decoding="async" src="' + isrc(n || 'photo') + '" alt="">'; };
  function vwRow(tm, dt, who, sub, st) {
    return '<div class="vw"><div class="tp"><span class="tm">' + tm + '<small>' + dt + '</small></span><div class="vb"><b class="nm">' + who + '</b><span class="vs">' + sub + '</span></div>' + st + '</div></div>';
  }
  var LSCR = window.LSCR = {};
  /* /v3/viewings: pages-viewings.js (v3-seg + tn-sec + v3-vw--row) */
  LSCR['vw-list'] = function () {
      return '<div class="hd">Lịch xem</div><div class="pg"><h1>Lịch xem</h1><div class="head"><span class="bsoft">' + I('plus', 14) + 'Đặt lịch</span></div>' +
        '<div class="seg"><i class="on">Sắp tới 6</i><i>Chờ chốt 2</i><i>Đã xem 18</i></div>' +
        '<div class="sec">Thứ Tư, 02/12<span>3 buổi</span></div>' +
        vwRow('09:00', '02/12', 'Anna Novak', '2PN · Coral Bay Suites +1', pill('Đã hẹn', 'soon')) +
        vwRow('10:00', '02/12', 'Ivan Petrov', '3PN · Mỹ Khê Horizon', pill('Đã hẹn', 'soon')) +
        vwRow('15:30', '02/12', 'Sophie Martin', '1PN · An Thượng Loft +1', pill('Đã hẹn', 'soon')) +
        '<div class="sec">Thứ Năm, 03/12<span>1 buổi</span></div>' +
        vwRow('09:00', '03/12', 'Lukas Schneider', 'Villa 3PN · Hà Bổng, Ngũ Hành Sơn', pill('Đã hẹn', 'soon')) +
        '<div class="sec">Thứ Sáu, 04/12<span>1 buổi</span></div>' +
        vwRow('17:00', '04/12', 'Nguyễn Văn Phúc', '2PN · Riverside Pearl', pill('Đã hẹn', 'soon')) +
        '<div class="sec">Thứ Hai, 07/12<span>1 buổi</span></div>' +
        vwRow('11:00', '07/12', 'Kim Ji-woo', '1PN · Sunrise Nest', pill('Đã hẹn', 'soon')) +
        '</div>';
    };
  /* /v3/viewings/:id/outcome: pages-viewing-outcome.js + outcome3.css */
  LSCR['vw-outcome'] = function () {
      function home(n, t, s, img) {
        return '<div class="card home"><div class="ht"><span class="pz">' + PH() + '</span><div class="hb"><b>' + t + '</b><span>' + s + '</span></div><span class="n">Căn ' + n + '/2</span></div>' +
          '<div class="opts"><span class="opt">' + I('key') + 'Chốt</span><span class="opt">' + I('hourglass') + 'Sắp chốt</span><span class="opt">' + I('chat') + 'Cân nhắc</span><span class="opt">' + I('x') + 'Loại</span></div></div>';
      }
      return '<div class="hd">Kết quả buổi xem</div><div class="pg oc"><h1>Kết quả buổi xem</h1><p class="sub">Khách thế nào ạ?</p>' +
        '<div class="card who2"><span class="av">N</span><div class="wb"><b>Anna Novak</b><span>02/12 09:00</span></div>' + pill('Khách từ TrueNest', 'open') + '</div>' +
        home(1, '2PN · Coral Bay Suites', 'Sơn Trà · 11,5tr') + home(2, '2PN · Green Leaf Apartment', 'Thanh Khê · 10,5tr', 'scr-ph1') + '</div>' +
        '<div class="abar"><i class="sec2 bad">Khách không đến</i><i>Lưu kết quả</i></div>';
    };
  /* /v3/listings/:id: chi tiet can (tn-detail*) */
  LSCR['ct-b'] = function () {
      var f = [['bed', '2', 'Phòng ngủ'], ['bath', '1', 'Phòng tắm'], ['area', '65 m²', 'Diện tích'], ['sofa', 'Đầy đủ', 'Nội thất'],
               ['eye', 'Thành phố', 'Tầm nhìn'], ['paw', 'Không', 'Thú cưng'], ['cal', 'Từ 17/12', 'Trống từ'], ['tag', '1 tháng', 'Cọc']];
      return '<div class="hd">TrueNest</div><div class="hero">' + PH() + '<span class="st">Còn trống</span><span class="cnt">1/5</span></div>' +
        '<div class="price">10,5tr<small>/tháng</small></div><div class="ttl">Green Leaf Apartment</div>' +
        '<div class="own"><span class="av">CN</span><div class="wb"><b>Chủ nhà</b><span>0900000313</span></div><span class="call">' + I('phone', 18) + '</span></div>' +
        '<div class="facts">' + f.map(function (x) { return '<div>' + I(x[0], 20) + '<b>' + x[1] + '</b><span>' + x[2] + '</span></div>'; }).join('') + '</div>' +
        '<div class="num"><div><span>Số trong tin</span><b>0900000101</b><span>Số của anh</span></div><span class="call">' + I('phone', 18) + '</span></div>' +
        '<div class="abar"><i class="soft">Hẹn xem</i><i>Gửi khách</i></div>';
    };
  /* ---- nhom b1: danh sach can, chi tiet can day du (cuon), trang khach /s/ ---- */
  P.search = '<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/>';
  P.sliders = '<path d="M4 6h10M18 6h2M4 12h2M10 12h10M4 18h12M20 18h0"/><circle cx="16" cy="6" r="2"/><circle cx="8" cy="12" r="2"/><circle cx="18" cy="18" r="2"/>';
  P.send = '<path d="m22 2-11 11M22 2l-7 20-4-9-9-4z"/>';
  P.upload = '<path d="M12 15V3M7 8l5-5 5 5M4 14v5a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5"/>';
  P.image = '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="1.5"/><path d="m21 15-5-5L5 21"/>';
  P.chev = '<path d="m9 6 6 6-6 6"/>';
  P.users = '<circle cx="9" cy="8" r="3.5"/><path d="M2 21a7 7 0 0 1 14 0M16 4.5a3.5 3.5 0 0 1 0 7M22 21a7 7 0 0 0-4-6.3"/>';
  P.edit = '<path d="M4 20h4L19 9l-4-4L4 16zM14 6l4 4"/>';
  P.file = '<path d="M14 2H7a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7zM14 2v5h5M9 13h6M9 17h6"/>';
  P.link = '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>';
  P.pool = '<path d="M2 18c2 0 2 1 4 1s2-1 4-1 2 1 4 1 2-1 4-1 2 1 4 1M2 13c2 0 2 1 4 1s2-1 4-1 2 1 4 1 2-1 4-1 2 1 4 1M8 11V5a2 2 0 0 1 4 0M16 11V5a2 2 0 0 0-4 0"/>';
  P.gym = '<path d="m6 6 12 12M3 9l3-3 3 3M15 15l3 3 3-3M6 3 3 6M21 18l-3 3"/>';
  P.lift = '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="m9 10 3-3 3 3M9 15l3 3 3-3"/>';
  P.shield = '<path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.500-1 8-4 8-9V6z"/><path d="m9 12 2 2 4-4"/>';
  P.car = '<path d="M5 17h14M4 17v-5l2-5h12l2 5v5M4 12h16M7 17v2M17 17v2"/>';
  P.snow = '<path d="M12 2v20M4 7l16 10M4 17 20 7"/>';
  P.wifi = '<path d="M2 8.500a15 15 0 0 1 20 0M5 12.500a10 10 0 0 1 14 0M8.500 16a5 5 0 0 1 7 0"/><circle cx="12" cy="19.500" r=".8"/>';
  P.door = '<path d="M6 21V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v17M3 21h18M14 12v1"/>';
  P.wash = '<rect x="4" y="3" width="16" height="18" rx="2"/><circle cx="12" cy="13" r="4"/><path d="M8 7h1"/>';
  P.pin = '<path d="M12 22s7-6.200 7-12a7 7 0 0 0-14 0c0 5.800 7 12 7 12z"/><circle cx="12" cy="10" r="2.500"/>';
  P.map = '<path d="m3 6 6-3 6 3 6-3v15l-6 3-6-3-6 3zM9 3v15M15 6v15"/>';
  P.building = '<rect x="5" y="3" width="14" height="18" rx="1"/><path d="M9 7h2M13 7h2M9 11h2M13 11h2M9 15h2M13 15h2M10 21v-3h4v3"/>';
  P.home = '<path d="m3 11 9-8 9 8M5 10v10h14V10M10 20v-6h4v6"/>';
  P.compass = '<circle cx="12" cy="12" r="9"/><path d="m15.500 8.500-2 5-5 2 2-5z"/>';
  P.cash = '<rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="12" cy="12" r="2.500"/><path d="M6 12h.01M18 12h.01"/>';
  P.clock = '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>';
  P.lock = '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>';
  P.bolt = '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>';
  P.drop = '<path d="M12 2s7 7 7 12a7 7 0 0 1-14 0c0-5 7-12 7-12z"/>';
  P.receipt = '<path d="M5 3h14v18l-3-2-2 2-2-2-2 2-2-2-3 2zM9 8h6M9 12h6"/>';
  P.stairs = '<path d="M3 21h5v-5h5v-5h5V6h3"/>';
  P.tg = '<path d="m22 2-11 11M22 2l-7 20-4-9-9-4z"/>';
  P.balc = '<rect x="6" y="3" width="12" height="18" rx="1"/><path d="M6 14h12"/>';
  var PHX = function (n) { return '<img loading="lazy" decoding="async" src="' + isrc(n || 'photo') + '" alt="">'; };
  function gr(ic, t, v, o) {
    o = o || {};
    return '<div class="gr">' + I(ic, 22) + '<div class="gt">' + t + (o.sub ? '<span>' + o.sub + '</span>' : '') + '</div>' +
      (v ? '<span class="gv">' + v + '</span>' : '') + (o.chev ? '<span class="chev">' + I('chev', 18) + '</span>' : '') + '</div>';
  }
  function facts8(a) {
    var f = [['bed', '2', 'Phòng ngủ'], ['bath', '2', 'Phòng tắm'], ['area', '65 m²', 'Diện tích'], ['sofa', 'Đầy đủ', 'Nội thất'],
             ['eye', 'Biển', 'Tầm nhìn'], ['paw', 'Có', 'Thú cưng'], ['cal', 'Trống ngay', 'Trống từ'], ['tag', '1 tháng', 'Cọc']];
    return '<div class="facts">' + f.map(function (x) { return '<div>' + I(x[0], 20) + '<b>' + x[1] + '</b><span>' + x[2] + '</span></div>'; }).join('') + '</div>';
  }
  function detailTop() {
    return '<div class="hero">' + PHX('photo') + '<span class="st">Còn trống</span><span class="cnt">1/7</span></div>' +
      '<div class="price">12tr<small>/tháng</small></div><div class="ttl">Sea Breeze Tower</div>' +
      '<div class="own"><span class="av">CN</span><div class="wb"><b>Chủ nhà</b><span>0901234567</span></div><span class="call">' + I('phone', 18) + '</span></div>' +
      facts8() +
      '<div class="num"><div><span>Số trong tin</span><b>0901234567</b></div><span class="call">' + I('phone', 18) + '</span></div>';
  }
  function detailRest() {
    var am = [['pool', 'Hồ bơi'], ['gym', 'Gym'], ['lift', 'Thang máy'], ['shield', 'An ninh 24/7'], ['car', 'Chỗ đậu xe'], ['snow', 'Điều hoà'], ['wifi', 'Wifi mạnh'], ['balc', 'Ban công'], ['wash', 'Máy giặt riêng']];
    return '<div class="gpx">' + gr('users', 'Khách phù hợp với căn này', '2 khách', { chev: 1, sub: 'Liu Wei hợp 100 · Emma Wilso…' }) + gr('edit', 'Sửa thông tin', '', { chev: 1 }) + gr('file', 'Bài đăng', '', { chev: 1 }) + gr('link', 'Sao chép link', '', { sub: 'Dán vào Zalo, WhatsApp' }) + '</div>' +
      '<div class="h3">Tiện ích</div><div class="chips2">' + am.map(function (a) { return '<i>' + I(a[0], 16) + a[1] + '</i>'; }).join('') + '</div>' +
      '<div class="h3">Điểm nổi bật</div><div class="chips2"><i>View biển</i></div>' +
      '<div class="h3">Thông tin thêm</div><div class="h4">Vị trí</div><div class="gpx kv">' +
      gr('pin', 'Địa chỉ', 'Võ Nguyên Giáp') + gr('map', 'Khu vực', 'An Hải') + gr('building', 'Tòa nhà', 'Sea Breeze Tower') + gr('door', 'Căn số', 'B1805') + gr('home', 'Loại nhà', 'Căn hộ') + gr('compass', 'Hướng ban công', 'Đông') + gr('eye', 'Tầm nhìn', 'Biển') + gr('stairs', 'Tầng', '18') + '</div>' +
      '<div class="h4">Điều kiện thuê</div><div class="gpx kv">' + gr('cash', 'Giá thuê', '12tr/tháng', { chev: 1 }) + gr('cal', 'Có thể vào ở từ', 'Trống ngay') + gr('clock', 'Thuê tối thiểu', '6 tháng') + gr('paw', 'Nuôi thú cưng', 'Cho nuôi') + gr('lock', 'Tiền cọc', '1 tháng') + '</div>' +
      '<div class="h4">Chi phí hằng tháng</div><div class="gpx kv">' + gr('bolt', 'Điện', '3.500đ/kWh') + gr('drop', 'Nước', '100.000đ/người/tháng') + gr('receipt', 'Phí quản lý', '600.000đ') + '</div>' +
      '<div class="h3">Mô tả</div><div class="desc">Căn góc tầng 18, hai mặt kính nhìn thẳng biển Mỹ Khê. Nội thất gỗ sáng, bếp đủ đồ, máy giặt riêng. Toà nhà có hồ bơi vô cực tầng thượng, gym và bảo vệ 24/7.<small>Khách chưa thấy — mở Sửa, bấm Cho khách thấy</small></div><div style="height:90px"></div>';
  }
  /* /v3/listings (pages-listings.js) */
  LSCR['b1-list'] = function () {
    return '<div class="hd">Căn hộ</div>' +
      '<div class="srch"><span class="in">' + I('search', 18) + 'Tìm theo tên, khu</span><span class="ibtn">' + I('sliders', 20) + '</span><span class="ibtn">' + I('send', 20) + '</span><span class="ibtn">' + I('plus', 20) + '</span></div>' +
      '<div class="fchips"><i class="on">Đang xem 1 căn được gửi</i><i>Bỏ lọc</i><i>Tất cả</i></div>' +
      '<div class="gpx">' + gr('upload', 'Căn đã gửi', '', { chev: 1 }) + gr('image', 'Bài đăng sẵn', '', { chev: 1 }) + '</div>' +
      '<div class="lrow"><span class="lp">' + PHX('photo') + '</span><div class="lb"><b>Sea Breeze Tower</b><b class="pr">12tr</b>' +
      '<span>' + I('bed', 14) + '2PN ' + I('bath', 14) + '2WC ' + I('area', 14) + '65 m²</span><span class="r">hôm nay</span>' +
      '<span>Võ Nguyên Giáp, An Hải</span><span class="r ok">Trống ngay</span>' +
      '<span>' + I('pool', 14) + 'Hồ bơi ' + I('gym', 14) + 'Gym ' + I('lift', 14) + 'Thang máy</span><span class="r">+6</span></div></div>' +
      '<div class="cnt2">1 căn khớp bộ lọc</div><div class="cnt2 c">Hiển thị 1 / 1 căn</div>';
  };
  /* /v3/listings/:id (dau trang) */
  LSCR['b1-detail'] = function () {
    return '<div class="hd">TrueNest</div>' + detailTop() + '<div class="gpx">' + gr('users', 'Khách phù hợp với căn này', '2 khách', { chev: 1, sub: 'Liu Wei hợp 100 · Emma Wilso…' }) + '</div>' +
      '<div class="abar"><i class="soft">Hẹn xem</i><i>Gửi khách</i></div>';
  };
  /* cuon xuong het trang: .tall chay translateY(-n) ; n = 502 (do tu anh chup) */
  LSCR['b1-tall'] = function () {
    return '<div class="hd">TrueNest</div><div class="tall" style="--n:502;top:44px">' + detailTop() + detailRest() + '</div><div class="abar"><i class="soft">Hẹn xem</i><i>Gửi khách</i></div>';
  };
  LSCR['b1-copied'] = function () {
    return '<div class="hd">TrueNest</div><div class="tall go" style="--n:502;top:44px;transition:none">' + detailTop() + detailRest() + '</div><div class="toast">Đã chép link</div>';
  };
  /* /s/<token>: trang cong khai cho khach */
  P.globe = '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>';
  P.down = '<path d="m6 9 6 6 6-6"/>';
  function pubhd(tag, code) {
    return '<div class="pubhd"><div class="brd"><span class="mk">T</span><div><b class="bn">TrueNest</b><span class="tg">' + tag + '</span></div></div>' +
      '<span class="lgb">' + I('globe', 16) + code + I('down', 14) + '</span></div>';
  }
  LSCR['b1-public'] = function () {
    return pubhd('Thuê nhà Đà Nẵng tin cậy', 'VI') +
      '<div class="pcard"><div class="hero">' + PHX('photo') + '<span class="cnt">1/7</span></div><div class="pr2"><div class="price">12 triệu<small> / tháng</small></div><span class="okp">Còn trống</span></div>' +
      '<div class="ttl">Sea Breeze Tower</div><div class="loc">An Hải, Đà Nẵng</div>' +
      '<div class="facts"><div>' + I('bed', 20) + '<b>2</b><span>Phòng ngủ</span></div><div>' + I('bath', 20) + '<b>2</b><span>Phòng tắm</span></div><div>' + I('area', 20) + '<b>65 m²</b><span>Diện tích</span></div><div>' + I('building', 20) + '<b>18</b><span>Tầng</span></div></div></div>' +
      '<div class="bro"><span class="av">N</span><div class="bt"><b>Nguyễn Hải Yến</b><div class="rl">Môi giới của bạn</div><div class="rl">0900000101</div></div><span class="call">' + I('phone', 18) + '</span><div class="ct"><i class="tg">' + I('tg', 14) + 'Telegram</i><i class="zl">' + I('chat', 14) + 'Zalo</i><i class="bk">' + I('cal', 14) + 'Đặt lịch xem' + '</i></div></div>';
  };
  /* ===== nguoi thue (v3 pages-r3-*): sua nhu cau, de xuat ===== */
  P.chk = '<path d="m5 12.5 4.5 4.5L19 7.5"/>';
  P.heart = '<path d="M12 20.5s-8-4.7-8-10.6A4.4 4.4 0 0 1 12 7a4.4 4.4 0 0 1 8 2.9c0 5.9-8 10.6-8 10.6z"/>';
  LSCR['kh-nhu-cau'] = function () {
    return '<div class="hd">Sửa nhu cầu thuê</div>' +
      '<div class="rcard"><div class="r1"><b>≤ 15M</b><span>VND / tháng</span>' + pill('Đang mở', 'open') + '</div>' +
      '<div class="r2">0 lượt đã dùng</div>' +
      '<div class="rchips"><i>' + I('bed', 16) + '2 PN</i><i>' + I('map', 16) + 'Sơn Trà</i><i>' + I('cal', 16) + '13/11</i><i>' + I('paw', 16) + 'Tôi có thú cưng</i></div>' +
      '<div class="rdots">Còn 3 lượt sửa <u></u><u></u><u></u> · Còn 7 ngày</div></div>' +
      '<div class="gpx">' + gr('home', '5 căn khớp trong Danh mục', '', { chev: 1, sub: 'Giá từ 10,5 triệu · chọn căn để xin xem' }) + '</div>' +
      '<div class="rsec">Chỉnh sửa · Ngân sách (đ/tháng)</div>' +
      '<div class="rbud"><div><small>Tối thiểu</small><em></em></div><div><small>Tối đa</small><em>15.000.000</em></div></div>' +
      '<div class="rgrp"><small>Phòng ngủ</small><div class="rp"><i>Studio</i><i>1</i><i class="on">2</i><i>3</i><i>Từ 4 phòng</i></div></div>' +
      '<div class="rgrp"><small>Khu vực</small><div class="rp"><i>Hải Châu</i><i>Thanh Khê</i><i class="on">Sơn Trà</i><i>Ngũ Hành Sơn</i><i>Liên Chiểu</i><i>Cẩm Lệ</i></div></div>' +
      '<div class="abar"><i>Lưu thay đổi</i></div>';
  };
  function offers(en) {
    var T = en
      ? { hd: 'Compare offers', h: 'Homes for you', sub: 'Picked by Linh Trần + 3 more · 5 of 5', all: 'All 5', pet: 'Pets allowed', und: 'Under 12 million', u: ' million', fit: 'Fit', skip: 'Skip', save: 'Shortlist', saved: 'Shortlisted', cmp: 'Compare 5', bd: ' beds', ba: function (n) { return n + (n > 1 ? ' baths' : ' bath'); }, apt: 'Apartment 2BR Son Tra', booked: 'Booked for Wed, 4 Nov, 09:00', sep: 'Son Tra · ' }
      : { hd: 'So sánh đề xuất', h: 'Căn dành cho bạn', sub: 'Linh Trần + 3 môi giới chọn · 5/5', all: 'Tất cả 5', pet: 'Cho nuôi thú cưng', und: 'Dưới 12 triệu', u: ' triệu', fit: 'Khớp', skip: 'Bỏ qua', save: 'Lưu', saved: 'Đã lưu', cmp: 'So sánh 5', bd: ' PN', ba: function (n) { return n + ' WC'; }, apt: 'Căn hộ 2PN Sơn Trà', booked: 'Đã chốt lúc 09:00 04/11', sep: 'Sơn Trà · ' };
    /* ten, gia, so WC, m2, mg, khop, anh, dong 'da chot', da luu */
    var rows = [
      ['The Monarch', '11', 2, 68, 'Linh Trần', '5/5', 'scr-ph1', 1, 1],
      [T.apt, '12,5', 2, 74, 'Tuấn Võ', '5/5', 'photo', 0, 0],
      ['The Monarch', '10,5', 2, 68, 'Mai Phạm', '4/5', 'scr-ph1', 0, 0],
      [T.apt, '12', 1, 65, 'Hùng Lê', '4/5', 'photo', 0, 0],
      [T.apt, '12', 1, 70, 'Linh Trần', '4/5', 'photo', 1, 0]
    ];
    var h = '<div class="hd">' + T.hd + '</div><div class="rhead">' + T.h + '</div><div class="rsub">' + T.sub + '</div>' +
      '<div class="fchips"><i class="on">' + I('chk', 16) + ' ' + T.all + '</i><i>' + I('paw', 16) + ' ' + T.pet + '</i><i>' + I('tag', 16) + ' ' + T.und + '</i></div>';
    rows.forEach(function (r, i) {
      var pr = en ? r[1].replace(',', '.') : r[1];
      h += '<div class="orow"><div class="op">' + PHX(r[6]) + '<b>#' + (i + 1) + '</b></div><div class="ob">' +
        '<div class="o1"><b>' + r[0] + '</b><b class="pr">' + pr + T.u + '</b></div>' +
        '<div class="o2"><span>' + I('bed', 14) + ' 2' + T.bd + ' · ' + T.ba(r[2]) + ' · ' + r[3] + ' m²</span><span class="fit">' + T.fit + ' ' + r[5] + '</span></div>' +
        '<p>' + T.sep + r[4] + '</p>' + (r[7] ? '<p>' + T.booked + '</p>' : '') +
        '<div class="ab"><i>' + I('x', 16) + ' ' + T.skip + '</i><i' + (r[8] ? ' class="on"' : '') + '>' + I(r[8] ? 'chk' : 'heart', 16) + ' ' + (r[8] ? T.saved : T.save) + '</i></div></div></div>';
    });
    return h + '<div class="abar"><i class="gry">' + T.cmp + '</i></div>';
  }
  LSCR['kh-de-xuat'] = function () { return offers(false); };
  LSCR['kh-de-xuat-en'] = function () { return offers(true); };
  /* ===== /s/ (trang khach, zh + en), ct-c, q-sheet ===== */
  P.warn = '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0zM12 9v4M12 17h.01"/>';
  P.down2 = '<path d="M12 5v14M5 12l7 7 7-7"/>';
  function pubpage(L) {
    return pubhd(L.tag, L.on) +
      '<div class="pcard"><div class="hero">' + PHX(L.ph) + '<span class="cnt">1/5</span></div>' +
      '<div class="pr2"><div class="price">' + L.price + '<small> ' + L.per + '</small></div><span class="okp">' + L.ok + '</span></div>' +
      '<div class="ttl">' + L.ttl + '</div><div class="loc">' + L.loc + '</div>' + (L.mt ? '<div class="mt">' + L.mt + '</div>' : '') +
      '<div class="facts">' + L.f.map(function (x, i) { return '<div>' + I(['bed', 'bath', 'area', 'building'][i], 20) + '<b>' + x[0] + '</b><span>' + x[1] + '</span></div>'; }).join('') + '</div></div>' +
      '<div class="bro"><span class="av">N</span><div class="bt"><b>Nguyễn Hải Yến</b><div class="rl">' + L.ag + '</div><div class="rl">0900000101</div></div><span class="call">' + I('phone', 18) + '</span><div class="ct"><i class="tg">' + I('tg', 14) + 'Telegram</i><i class="zl">' + I('chat', 14) + 'Zalo</i><i class="bk">' + I('cal', 14) + L.book + '</i></div></div>' +
      '<div class="secl">' + L.lc + '</div><div class="mapph"></div>';
  }
  LSCR['share-a'] = function () {   /* Coral Bay gui Emma Wilson (khach tieng Anh); chu theo share_text en + db.matching fit_note_text en */
    return pubpage({ tag: 'Trusted Da Nang rentals', on: 'EN', ph: 'scr-ph2', price: '12.5M', per: '₫ / month', ok: 'Available', ttl: 'Coral Bay Suites', loc: 'Son Tra, Da Nang', mt: 'Matches: foreigners welcome, fits lease length',
      f: [['2', 'Bedrooms'], ['2', 'Bathrooms'], ['68 m²', 'Area'], ['12', 'Floor']], ag: 'Your agent', lc: 'Location', call: 'Call now', book: 'Book a viewing' });
  };
  LSCR['share-b'] = function () {
    return pubpage({ tag: 'Trusted Da Nang rentals', on: 'EN', ph: 'scr-ph1', price: '10.5M', per: '₫ / month', ok: 'Available', ttl: 'Green Leaf Apartment', loc: 'Thanh Khe, Da Nang', mt: '',
      f: [['2', 'Bedrooms'], ['1', 'Bathrooms'], ['65 m²', 'Area'], ['8', 'Floor']], ag: 'Your agent', lc: 'Location', call: 'Call now', book: 'Book a viewing' });
  };
  function ctc() {
    var f = [['bed', '2', 'Phòng ngủ'], ['bath', '2', 'Phòng tắm'], ['area', '68 m²', 'Diện tích'], ['sofa', 'Đầy đủ', 'Nội thất'],
             ['eye', 'Biển', 'Tầm nhìn'], ['paw', 'Có', 'Thú cưng'], ['cal', 'Trống ngay', 'Trống từ'], ['tag', '1 tháng', 'Cọc']];
    return '<div class="hd">TrueNest</div><div class="hero">' + PHX('scr-ph2') + '<span class="st">Còn trống</span><span class="cnt">1/5</span></div>' +
      '<div class="price">11,5tr<small>/tháng</small></div><div class="ttl">Coral Bay Suites</div>' +
      '<div class="rng"><div class="rt">' + I('down2', 16) + 'Thấp hơn trung vị 8% <span>· 5 căn</span></div><div class="bar2"><s></s><b></b><u></u></div><div class="ends"><span>10,8tr</span><span>16,5tr</span></div></div>' +
      '<div class="own"><span class="av">CN</span><div class="wb"><b>Chủ nhà</b><span>0900000324</span></div><span class="call">' + I('phone', 18) + '</span></div>' +
      '<div class="facts">' + f.map(function (x) { return '<div>' + I(x[0], 20) + '<b>' + x[1] + '</b><span>' + x[2] + '</span></div>'; }).join('') + '</div>' +
      '<div class="abar"><i class="soft">Hẹn xem</i><i>Gửi khách</i></div>';
  }
  LSCR['ct-c'] = ctc;
  LSCR['q-sheet'] = function () {
    var q = [['Ảnh (nên có 3 ảnh)', 'Nên có 3 ảnh', '+7'], ['Giá điện', 'Bổ sung thông tin này', '+1'], ['Giá nước', 'Bổ sung thông tin này', '+1'],
      ['Mô tả chi tiết', 'Viết mô tả trên 50 ký tự', '+2'], ['Tiện ích', 'Chỉ tiện ích trong danh sách được 0,5 điểm (tối đa 10 tiện ích)', '+5'],
      ['Điểm nổi bật', 'Mỗi điểm nổi bật khác nhau được 0,5 điểm (tối đa 6 điểm nổi bật)', '+3'], ['Tên tòa nhà/dự án', 'Bổ sung thông tin này', '+7'],
      ['Số căn (VD: A1502)', 'Bổ sung thông tin này', '+4'], ['Số tầng', 'Bổ sung thông tin này', '+4'], ['Phí quản lý', 'Bổ sung thông tin này', '+4']];
    return ctc().replace('<div class="abar">', '<div class="dim"></div><div class="abar" style="display:none">') +
      '<div class="sheet"><div class="sh"><span>Vì sao 53/100</span>' + I('x', 22) + '</div><div class="secl" style="margin-left:20px">Nên thêm</div><div class="gpx" style="margin-top:0">' +
      q.map(function (r) { return '<div class="qrow">' + I('warn', 22) + '<div class="qt">' + r[0] + '<span>' + r[1] + '</span></div><span class="qp">' + r[2] + '</span></div>'; }).join('') + '</div></div>';
  };
  /* ===== xb-propose / xb-board / vw-pending / vw-client ===== */
  LSCR['xb-propose'] = function () {
    return '<div class="hd">TrueNest</div>' +
      '<div class="xbc"><div class="x1"><span class="lk">' + I('link', 24) + '</span>' + pill(I('chk', 12) + 'Đang giữ chỗ', 'open') + pill(I('clock', 12) + 'Còn 7 ngày', 'soon') + '</div>' +
      '<div class="x2"><span>2PN</span><span>8 – 12tr/tháng</span><span>Hải Châu</span><span>Căn hộ</span></div>' +
      '<div class="x3"><div><b>1</b>căn khớp</div><div><b>1</b>đã chọn</div><div><b>1/15</b>căn đã đề xuất</div></div></div>' +
      '<div class="nt">' + I('lock', 22) + '<span>Người đăng thấy ảnh, giá, thông số của căn và địa chỉ tới tên đường. Tên và số điện thoại chỉ hiện khi người đăng xác nhận căn này.</span></div>' +
      '<div class="nt">' + I('chk', 22) + '<span>Đã gửi 1 căn đề xuất cho yêu cầu này. Đổi lựa chọn rồi gửi lại sẽ thay danh sách đã gửi.</span></div>' +
      '<div class="xsec">1 căn khớp<span>Chọn tối đa 3 căn</span></div>' +
      '<div class="lrow sel"><span class="ck">' + I('chk', 14) + '</span><span class="lp">' + PHX('photo') + '</span><div class="lb"><b>2PN · River View Tower</b><b class="pr">11,5tr</b>' +
      '<span>2PN · 2WC · 72 m²</span><span class="r"></span><span>Hải Châu <i class="nw">Mới</i></span><span class="r ok">' + I('chk', 12) + 'Đã gửi</span><span>hôm nay</span><span class="r"></span></div></div>' +
      '<div class="abar"><i class="gry">Đã gửi 1 căn</i></div>';
  };
  /* bang de xuat: 0 = moi nhan, 1 = da tim (shortlist) -> nut day Xac nhan 1 can, 2 = hop xac nhan, 3 = da xac nhan, mo lien he */
  function xboard(st) {
    var open = st === 3;
    var note = open ? 'Số điện thoại hiện với môi giới của căn đã xác nhận; số nhà không hiện. Căn đã xác nhận không rút lại được.'
      : 'Tên và số điện thoại môi giới chỉ hiện sau khi anh xác nhận (số nhà không hiện). Căn đã xác nhận không rút lại được.';
    var card = '<div class="xbo' + (st === 1 || st === 2 ? ' sel' : '') + '"><div class="hero">' + PHX('photo') + '</div><div class="pp">11,5tr<small>/tháng</small>' + pill('Hợp 90', 'open') + '</div>' +
      '<p><b>2PN · River View Tower</b>2PN · 72 m² · Hải Châu · Trần Phú, Hải Châu' + (open ? '' : ' · MG A') + '</p>' +
      (open ? '<div class="xtag">' + pill(I('chk', 12) + 'Đã xác nhận', 'open') + '</div>'
            : '<div class="xa"><i' + (st ? ' class="on"' : '') + '>' + I('heart', 18) + '</i><i>Chi tiết</i></div>') + '</div>';
    var h = '<div class="hd">Đề xuất nhận được</div>' +
      '<div class="xsec" style="justify-content:flex-start;gap:8px;margin-top:14px"><b style="font:600 18px/24px var(--f-body)">Trần Minh Khoa</b><span>còn 7 ngày</span></div>' +
      '<div class="cnt2" style="margin:-4px 20px 0">1 căn từ 1 môi giới · ' + (open ? 'đã mở liên hệ' : 'liên hệ chưa mở') + '</div>' +
      '<div class="nt w" style="margin-top:12px">' + I('lock', 22) + '<span>' + note + '</span></div>' +
      (open ? '<div class="xsec">1 căn đã xác nhận · 1 môi giới</div>' +
              '<div class="own xct"><span class="av">LB</span><div class="wb"><b>Lê Quốc Bảo</b><span>0900000102 · Môi giới A · @demo_mg_bao</span></div><span class="call">' + I('phone', 18) + '</span></div>'
            : '<div class="xsec">Căn được đề xuất · 1</div>') + card +
      '<span class="xbtn">Đóng yêu cầu</span>';
    if (st === 1) h += '<div class="abar"><i>Xác nhận 1 căn</i></div>';
    if (st === 2) h += '<div class="dim"></div><div class="xdlg"><p>Xác nhận 1 căn? Liên hệ với môi giới của các căn này sẽ được mở và không rút lại được.</p><div><i>Huỷ</i><i class="ok">OK</i></div></div>';
    return h;
  }
  LSCR['xb-board'] = function () { return xboard(0); };
  LSCR['xb-picked'] = function () { return xboard(1); };
  LSCR['xb-confirm'] = function () { return xboard(2); };
  LSCR['xb-open'] = function () { return xboard(3); };
  LSCR['vw-pending'] = function () {
    return '<div class="hd">Lịch xem</div><div class="pg vpend"><h1>Lịch xem</h1><div class="head"><span class="bsoft">' + I('plus', 14) + 'Đặt lịch</span></div>' +
      '<div class="seg"><i>Sắp tới 5</i><i class="on">Chờ chốt 3</i><i>Đã xem 18</i></div>' +
      '<div class="sec">Chờ anh xác nhận<span>3 lịch</span></div>' +
      vwRow('16:30', '01/12', 'Emma Wilson', '2PN · Sea Breeze Tower<br>01/12 đã quá giờ', pill('Chờ xác nhận', 'urgent')) +
      vwRow('09:00', '02/12', 'Anna Novak', '2PN · Coral Bay Suites +1', pill('Chờ xác nhận', 'urgent')) +
      vwRow('10:30', '05/12', 'Đặng Quốc Huy', 'Nhà 3PN · Lê Quang Đạo', pill('Chờ xác nhận', 'urgent')) + '</div>';
  };
  LSCR['vw-client'] = function () {
    return '<div class="hd">TrueNest</div>' +
      '<div class="cli"><div class="c1"><span class="av">N</span><div><b>Anna Novak</b>' + pill('Mới', 'open') + '</div></div>' +
      '<div class="c2">' + I('phone', 18) + '0900000777<span class="bsoft">' + I('phone', 14) + 'Gọi</span></div></div>' +
      '<div class="anon">Chỉ hiện nhu cầu, không lộ tên và số điện thoại khách.</div>' +
      '<div class="cbtn">' + I('send', 18) + 'Đăng tìm liên môi giới</div>' +
      '<div class="stt"><div>' + I('cal', 20) + '<b>1</b>Lịch xem</div><div>' + I('upload', 20) + '<b>0</b>Căn đã gửi</div><div>' + I('eye', 20) + '<b>0</b>Căn đã xem</div></div>' +
      '<div class="xsec">Lịch xem<span>1</span></div>' +
      '<div class="vw" style="margin:0 16px"><div class="tp"><span class="tm">09:00<small>02/12</small></span><div class="vb"><b class="nm">2PN · Coral Bay Suites</b><span class="vs">+1 căn khác</span></div>' + pill('Đã hẹn', 'soon') + '</div></div>' +
      '<div class="xsec">Thao tác</div><div class="gpx" style="margin-top:0">' +
      gr('edit', 'Sửa thông tin khách', '', { chev: 1 }) + gr('file', 'Thêm ghi chú', '', { chev: 1 }) + '</div>' +
      '<div class="abar"><i class="soft">Đặt lịch xem</i><i>Gửi căn</i></div>';
  };
  /* ===== /listings/:id/post (pages-post3.js): bai dang da ngon ngu. Chu bai = db.post_build that (real_text_post.py -> src/post_real.json) ===== */
  var POSTS = {"vi": "🏠 Cho thuê căn hộ 2PN — Coral Bay Suites, Sơn Trà\n💰 12.500.000đ/tháng · cọc 1 tháng\n📍 Võ Nguyên Giáp, Sơn Trà\n🛏️ 2PN · 🛁 2WC · 📐 68m²\n✨ Tiện ích: hồ bơi, gym, thang máy, ban công, máy giặt riêng\n💡 Chi phí: điện 3.500đ/kWh · nước 100.000đ/người/tháng\n💬 Inbox để biết thêm", "en": "🏠 2BR Apartment for Rent — Coral Bay Suites, Son Tra\n💰 12,500,000 VND/month · 1-month deposit\n📍 Vo Nguyen Giap, Son Tra\n🛏️ 2BR · 🛁 2BA · 📐 68m²\n✨ Amenities: Pool, Gym, Elevator, Balcony, Private washing machine\n💡 Costs: electricity 3,500 VND/kWh · water 100,000 VND/person/month\n💬 Message for details", "zh": "🏠 2 卧室 公寓 出租 — Coral Bay Suites, Son Tra\n💰 12.500.000 VND/月 · 1个月押金\n📍 Vo Nguyen Giap, Son Tra\n🛏️ 2 卧室 · 🛁 2 浴室 · 📐 68m²\n✨ 设施: 游泳池, 健身房, 电梯, 阳台, 独立洗衣机\n💡 费用: 电费 3.500 VND/kWh · 水费 100.000 VND/人/月\n💬 请留言详询"};
  function postScr(lang) {
    var L = [['vi', 'Tiếng Việt'], ['en', 'English'], ['ko', '한국어'], ['zh', '中文'], ['ru', 'Русский']], has = ['vi', 'en', 'zh'];
    var t = POSTS[lang], chars = Array.from(t).length, lines = t.split('\n').filter(function (x) { return x.trim(); }).length;
    var nm = L.filter(function (l) { return l[0] === lang; })[0][1];
    return '<div class="hd">Bài đăng</div><div class="pg pst"><div class="sub">2PN · CORAL BAY SUITES</div>' +
      '<div class="cfg"><b class="ct">Ảnh kèm bài (5)</b><div class="strip">' + ['scr-ph2', 'photo', 'photo', 'photo'].map(function (p, i) {
        return '<span class="pt">' + PHX(p) + (i === 0 ? '<b class="cv">Ảnh bìa</b>' : '') + '</span>'; }).join('') + '</div></div>' +
      '<div class="cfg"><b class="ct">Đăng ở đâu</b><div class="lb">Kênh</div><div class="chs"><i class="on">Facebook</i><i>Zalo</i><i>Nhóm Telegram</i></div>' +
      '<div class="lb">Ngôn ngữ</div><div class="seg">' + L.map(function (l) {
        return '<i' + (l[0] === lang ? ' class="on"' : (has.indexOf(l[0]) < 0 ? ' class="em"' : '')) + '>' + l[1] + (has.indexOf(l[0]) < 0 ? '<small>chưa có</small>' : '') + '</i>'; }).join('') + '</div></div>' +
      '<div class="prev"><div class="ph"><span>XEM TRƯỚC</span><span>Facebook · ' + I('edit', 13) + 'Sửa bài</span></div><div class="txt">' + t.replace(/&/g, '&amp;').replace(/</g, '&lt;') + '</div>' +
      '<div class="mt"><span>Ký tự <b>' + chars + '</b></span><span>Dòng <b>' + lines + '</b></span><span>Ngôn ngữ <b>3/5</b></span></div></div></div>' +
      '<div class="abar"><i class="soft">Chia sẻ</i><i>Sao chép bài đăng</i></div>';
  }
  LSCR['post-vi'] = function () { return postScr('vi'); };
  LSCR['post-en'] = function () { return postScr('en'); };
  LSCR['post-zh'] = function () { return postScr('zh'); };

  /* ===== Landing v5 (may bay giay): man dung tay doc du lieu that tu window.TN_JOURNEY.data (gen_v5.py <- src/v5_real.json).
     MG: Can hop voi khach (pages-matches.js), Xem lai (pages-post3.js /send/review), hop chon chat cua Telegram.
     Khach: trang /s/ (webapp/share.py): danh sach, so sanh, dat lich, da gui yeu cau. ===== */
  P.globe = P.globe || '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>';
  P.chk = P.chk || '<path d="m5 12 5 5 9-10"/>';
  P.lockv = '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>';
  P.srch = '<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/>';
  P.chevv = '<path d="m9 6 6 6-6 6"/>';
  function JD() { return (window.TN_JOURNEY && window.TN_JOURNEY.data) || {}; }
  function mrow(r, on, pick) {
    return '<div class="v5r' + (on ? ' on' : '') + '">' + (pick ? '<span class="v5ck">' + (on ? I('chk', 14) : '') + '</span>' : '') +
      '<span class="v5ph">' + PHX(r.ph) + '</span><div class="v5rb"><b class="t">' + r.t + '</b><b class="p">' + r.pr + '</b>' +
      '<span>' + r.l2 + '</span><span></span><span>' + r.l3 + '</span><span class="ok">' + (r.av || '') + '</span></div></div>';
  }
  function matches(sel) {
    var m = JD().match, n = 0;
    var rows = m.rows.map(function (r) { var on = sel && r.sug; if (on) n++; return mrow(r, on, true); }).join('');
    return '<div class="hd">TrueNest</div><div class="pg"><h1 class="v5h1">' + m.title + '</h1>' +
      '<div class="v5cl"><span class="av">' + m.client.charAt(0) + '</span><div><b>' + m.client + '</b><span>' + m.tags.join(' · ') + '</span></div>' + I('chevv', 16) + '</div>' +
      '<div class="sec">' + m.sec + (sel ? '<span>Đã chọn ' + n + '</span>' : '<span class="v5tb">' + m.best + '</span>') + '</div>' +
      '<div class="v5grp">' + rows + '</div>' + (sel ? '' : '<p class="v5hint">' + m.hint + '</p>') + '</div>' +
      (sel ? '<div class="abar"><i>' + m.bottom + '</i></div>' : '');
  }
  LSCR['v5-match'] = function () { return matches(false); };
  LSCR['v5-match-sel'] = function () { return matches(true); };
  LSCR['v5-review'] = function () {
    var v = JD().review;
    return '<div class="hd">TrueNest</div><div class="pg v5rv"><h1 class="v5h1">' + v.h1 + '<small>' + v.sub + '</small></h1>' +
      '<div class="sec">Gửi cho</div><div class="v5cl"><span class="av">' + v.client.charAt(0) + '</span><div><b>' + v.client + '</b><span>' + v.summary + '</span></div></div>' +
      '<div class="sec">' + v.items.length + ' căn sẽ gửi</div><div class="v5grp">' + v.items.map(function (r) {
        return '<div class="v5it"><span class="v5ic">' + PHX(r.ph) + '</span><span class="nm">' + r.t + '</span><span class="pr"><b>' + r.pr + '</b><small>' + r.age + '</small></span><i>Bỏ</i></div>';
      }).join('') + '</div>' +
      '<div class="sec">Mẫu tin</div><div class="v5chips">' + v.templates.map(function (t, i) { return '<i' + (i ? '' : ' class="on"') + '>' + t + '</i>'; }).join('') + '</div>' +
      '<div class="sec">Ngôn ngữ</div><div class="v5chips">' + v.langs.map(function (t) { return '<i' + (t === v.lang ? ' class="on"' : '') + '>' + t + '</i>'; }).join('') + '</div>' +
      '<div class="sec">Lời nhắn</div><div class="v5msg">' + v.text + '</div></div>' +
      '<div class="abar"><i class="sec2">Quay lại chọn</i><i>Gửi cho ' + v.client + '</i></div>';
  };
  function shot2(n) { return '<img loading="lazy" decoding="async" class="shot2 li" src="' + isrc(n) + '" alt=""><img loading="lazy" decoding="async" class="shot2 dk" src="' + isrc(n + '-toi') + '" alt="">'; }
  LSCR['m1-detail'] = function () { return shot2('mg-listings-detail'); };    // 07/12 LANDFIX: anh chup that (het ve tay)
  LSCR['m2-detail'] = function () { return shot2('mg-listings-detail'); };
  LSCR['m2-clients'] = function () { return shot2('m2-clients'); };
  LSCR['m3-share'] = function () { return '<div class="tall" style="--n:2735;transition-duration:24s;transition-delay:.8s">' + shot2('m3-share').replace(/shot2/g, 'shot3') + '</div>'; };
  LSCR['m2-review'] = function () { return shot2('m2-review'); };
  LSCR['m2-sent'] = function () { return shot2('m2-sent'); };
  LSCR['m4s-list'] = function () { return shot2('m4s-list'); };    // 06/12: danh sach Lich xem (hien can se xem)
  ["m5s-detail", "m5s-form", "m5s-done", "b4-detail", "b4-sheet", "b4-done", "m3d-pick", "m3d-done", "m5x-post", "m5x-board", "m5x-picked", "m5x-open", "mg-listings", "mg-listings-detail", "mg-clients", "mg-clients-detail"].forEach(function (n) { LSCR[n] = function () { return shot2(n); }; });
  ["dash", "dash-en", "sl-list", "sl-list-en", "sl-book", "sl-book-en", "kh-request", "kh-offers", "kh-compare", "kh-home", "kh-offers-picked", "kh-schedule0", "kh-schedule1", "kh-schedule", "kh-booked", "kh-me", "kh-debrief", "kh-kept", "kh-request-en", "kh-offers-en", "kh-compare-en", "kh-home-en", "kh-offers-picked-en", "kh-schedule0-en", "kh-schedule1-en", "kh-schedule-en", "kh-booked-en", "kh-me-en", "kh-debrief-en", "kh-kept-en"].forEach(function (n) { LSCR[n] = function () { return shot2(n); }; });
  /* LANDAUDIT 3 (Khanh 10/12): man Yeu cau dai lien, tu cuon tu phan nhap thong tin xuong o tim + ban do ghim (o ban do minh hoa) */
  [['kh-request', 1566, 14], ['kh-request-en', 1656, 15]].forEach(function (a) { LSCR[a[0]] = function () { return '<div class="tall" style="--n:' + a[1] + ';transition-duration:' + a[2] + 's;transition-delay:.8s">' + shot2(a[0]).replace(/shot2/g, 'shot3') + '</div>'; }; });
  ["m2-clients", "m2-review", "m2-sent", "m4s-list", "m5s-detail", "m5s-form", "m5s-done", "b4-detail", "b4-sheet", "b4-done", "m3d-pick", "m3d-done", "m5x-post", "m5x-board", "m5x-picked", "m5x-open", "mg-listings", "mg-listings-detail", "mg-clients", "mg-clients-detail"].forEach(function (n) { LSCR[n + '-en'] = function () { return shot2(n + '-en'); }; });
  LSCR['m1-detail-en'] = LSCR['m2-detail-en'] = function () { return shot2('mg-listings-detail-en'); };
  LSCR['m2-picker-en'] = function () {   /* hop chon cuoc tro chuyen cua Telegram, ban English */
    var c = [['Emma Wilson', 'last seen recently'], ['Liu Wei', 'online'], ['Anna Novak', 'last seen yesterday']];
    return shot2('m2-review-en') + '<div class="tgdim"></div><div class="tgp"><i class="tgg"></i><b class="tgt">Choose a chat</b>' +
      '<div class="tgs">' + I('srch', 16) + 'Search</div>' + c.map(function (x, i) {
        return '<div class="tgc' + (i ? '' : ' on') + '"><span class="av">' + x[0].charAt(0) + '</span><div><b>' + x[0] + '</b><span>' + x[1] + '</span></div>' +
          (i ? '' : '<span class="tgk">' + I('chk', 14) + '</span>') + '</div>';
      }).join('') + '<div class="tgsend">Send</div></div>';
  };
  LSCR['m5x-ha'] = function () { return "<div class=\"dm-msgs hachat\"><div class=\"dm-in\"><div class=\"dm-g in\"><div class=\"dm-m in\">C\u0103n Villa 4PN \u00b7 Tr\u01b0\u1eddng Sa, Ng\u0169 H\u00e0nh S\u01a1n c\u1ee7a m\u00ecnh \u0111\u00e3 \u0111\u01b0\u1ee3c m\u00f4i gi\u1edbi x\u00e1c nh\u1eadn cho kh\u00e1ch. Li\u00ean h\u1ec7: Nguy\u1ec5n H\u1ea3i Y\u1ebfn \u00b7 @demo_mg_yen \u00b7 0900000101. Hoa h\u1ed3ng hai b\u00ean t\u1ef1 tho\u1ea3 thu\u1eadn \u1ea1.<span class=\"dm-t\">09:42</span></div><div class=\"dm-kb\"><div class=\"dm-kr\"><span>M\u1edf trong app</span></div></div></div></div></div>"; };
  LSCR['m2-picker'] = function () {
    var c = [['Emma Wilson', 'last seen recently'], ['Liu Wei', 'online'], ['Anna Novak', 'last seen yesterday']];
    return shot2('m2-review') + '<div class="tgdim"></div><div class="tgp"><i class="tgg"></i><b class="tgt">Chọn cuộc trò chuyện</b>' +
      '<div class="tgs">' + I('srch', 16) + 'Tìm kiếm</div>' + c.map(function (x, i) {
        return '<div class="tgc' + (i ? '' : ' on') + '"><span class="av">' + x[0].charAt(0) + '</span><div><b>' + x[0] + '</b><span>' + x[1] + '</span></div>' +
          (i ? '' : '<span class="tgk">' + I('chk', 14) + '</span>') + '</div>';
      }).join('') + '<div class="tgsend">Gửi</div></div>';
  };
  ['mk-list',  'mk-detail',  'mk-saved',  'mk-back',  'mk-sheet',  'mk-list-en',  'mk-detail-en',  'mk-saved-en',  'mk-back-en',  'mk-sheet-en'].forEach(function (n) { LSCR[n] = function () { return shot2(n); }; });
/* LANDFIX 11/12: trang /m/ ca trang trong khung dien thoai, tu cuon cham xuong cuoi, dung ngan, ve dau; nguoi xem cuon/vuot duoc (cham vao thi ngung tu cuon); prefers-reduced-motion: khong tu cuon */
['mk-full', 'mk-full-en'].forEach(function (n) { LSCR[n] = function () {
  /* LANDCACHE 11/12: anh trong .mkscroll KHONG lazy (lazy -> anh khong bao gio tai, cao 0, khong co gi de cuon); chi che do dang dung tai ngay, che do kia de lazy (an display:none thi khong ton bang thong) */
  var dark = document.documentElement.getAttribute('data-scheme') === 'dark';
  function im(c, name, eager) { return '<img ' + (eager ? 'fetchpriority="high" ' : 'loading="lazy" ') + 'decoding="async" class="shot3 ' + c + '" src="' + isrc(name) + '" alt="">'; }
  return '<div class="mkscroll" data-mkscroll>' + im('li', n, !dark) + im('dk', n + '-toi', dark) + '</div>'; }; });
function mkAuto(el) { var t0 = null, dead = false, D = 10000, P = 1200, U = 1400;
  ['wheel', 'touchstart', 'pointerdown', 'keydown'].forEach(function (e) { el.addEventListener(e, function () { dead = true; }, { passive: true }); });
  /* chi chay khi anh dang hien da tai xong va co cho de cuon; anh toi muon -> dat lai moc thoi gian va chay lai */
  function ready() { var im = [].filter.call(el.querySelectorAll('img'), function (i) { return getComputedStyle(i).display !== 'none'; })[0]; return !!im && im.complete && im.naturalHeight > 0 && el.scrollHeight > el.clientHeight; }
  [].forEach.call(el.querySelectorAll('img'), function (i) { i.addEventListener('load', function () { t0 = null; }); });
  function tick(t) { if (dead || !el.isConnected) return; if (!ready()) { t0 = null; requestAnimationFrame(tick); return; }
    if (t0 === null) t0 = t + 800; var x = t - t0, max = el.scrollHeight - el.clientHeight;
    if (x >= 0) { if (x < D) el.scrollTop = max * x / D; else if (x < D + P) el.scrollTop = max; else if (x < D + P + U) { var q = (x - D - P) / U; el.scrollTop = max * (1 - q * q * (3 - 2 * q)); } else { el.scrollTop = 0; return; } }
    requestAnimationFrame(tick); }
  requestAnimationFrame(tick); }
  function thumbs(s) { return s.replace(/<i data-t="([^"]+)"><\/i>/g, function (m, n) { return '<' + 'img src="' + isrc(n.replace('.jpg', '')) + '" alt="">'; }); }
  LSCR['inl-type'] = function () { return thumbs("<div class=\"inl\"><div class=\"inl-hd\"><span class=\"inl-av\">E</span><div><b>Emma Wilson</b><small>last seen recently</small></div></div><div class=\"inl-body\"><div class=\"inl-in\">Hi! Do you have a 2-bedroom flat in Son Tra?</div></div><div class=\"inl-list\"><div class=\"inl-r\"><i data-t=\"inl-thumb0.jpg\"></i><div><b>2PN \u00b7 Sea Breeze Tower \u00b7 16,5tr</b><span>2PN \u00b7 78m\u00b2 \u00b7 S\u01a1n Tr\u00e0</span></div></div><div class=\"inl-r\"><i data-t=\"inl-thumb1.jpg\"></i><div><b>2PN \u00b7 Coral Bay Suites \u00b7 11,5tr</b><span>2PN \u00b7 68m\u00b2 \u00b7 S\u01a1n Tr\u00e0</span></div></div><div class=\"inl-r\"><i data-t=\"inl-thumb2.jpg\"></i><div><b>2PN \u00b7 Coral Bay Suites \u00b7 12,5tr</b><span>2PN \u00b7 70m\u00b2 \u00b7 S\u01a1n Tr\u00e0</span></div></div></div><div class=\"inl-bar\"><b>@daisy_truenest_bot</b> 2pn son tra en</div></div>"); };
  LSCR['inl-sent'] = function () { return "<div class=\"inl\"><div class=\"inl-hd\"><span class=\"inl-av\">E</span><div><b>Emma Wilson</b><small>last seen recently</small></div></div><div class=\"inl-body\"><div class=\"inl-in\">Hi! Do you have a 2-bedroom flat in Son Tra?</div><div class=\"inl-out\"><small>via @daisy_truenest_bot</small><p>Hi! I am sending you 1 property:<br>1. 2BR apartment \u2014 Sea Breeze Tower, Vo Nguyen Giap, Son Tra: VND 16.5M/month<br>\ud83d\udd17 Photos and details:<br>https://truenest.vn/s/wH13d7ltVFSi<br>Message me after you view it!</p></div><div class=\"inl-btn\">Xem c\u0103n</div></div><div class=\"inl-bar\">Message</div></div>"; };
  LSCR['v5-picker'] = function () {   /* hop chon cuoc tro chuyen do Telegram ve (shareMessage) */
    var k = JD().picker;
    return LSCR['v5-review']() + '<div class="dim"></div><div class="v5sh"><div class="v5gr"></div><b class="v5st">' + k.title + '</b>' +
      '<div class="v5sr">' + I('srch', 16) + k.search + '</div>' + k.chats.map(function (c, i) {
        return '<div class="v5ch' + (i ? '' : ' on') + '"><span class="av">' + c[0].charAt(0) + '</span><div><b>' + c[0] + '</b><span>' + c[1] + '</span></div>' + (i ? '' : '<span class="v5ck">' + I('chk', 14) + '</span>') + '</div>';
      }).join('') + '</div><div class="v5toast">' + k.toast + '</div>';
  };
  /* ---- trang khach /s/ (share.py), chu tieng Anh lay tu HTML that ---- */
  function shd(s) {
    return '<div class="pubhd"><div class="brd"><span class="mk">T</span><div><b class="bn">TrueNest</b><span class="tg">' + s.tag + '</span></div></div>' +
      '<span class="lgb">' + I('globe', 16) + 'EN</span></div>';
  }
  LSCR['v5-s-list'] = function () {
    var s = JD().s, a = s.items[0];
    return shd(s) + '<div class="pg"><div class="v5ttl"><b>' + s.head + '</b><span>' + s.sel + ' · ' + s.left + '</span></div>' +
      '<div class="v5ag"><span class="av">N</span><div><b>' + s.agent + '</b><span>' + s.picked + '</span></div><span class="v5ch2">Telegram</span><span class="v5ch2">Zalo</span></div>' +
      '<div class="v5big"><div class="v5hero">' + PHX(a.ph) + '<span class="okp">' + s.avail + '</span><span class="cnt">1/5</span></div>' +
      '<div class="v5bp"><b>' + a.pr + '</b><small>' + s.per + '</small></div><div class="v5bt">' + a.t + ' · ' + a.area + '</div><div class="v5bs">' + a.move + '</div>' +
      '<div class="v5f"><span><b>' + a.bed + '</b>Bedrooms</span><span><b>' + a.bath + '</b>Bathrooms</span><span><b>' + a.m2 + '</b>Area</span></div></div>' +
      '<div class="sec">' + s.more + '<span>' + (s.items.length - 1) + '</span></div><div class="v5grp">' +
      s.items.slice(1).map(function (r) { return '<div class="v5r"><span class="v5ph">' + PHX(r.ph) + '</span><div class="v5rb"><b class="t">' + r.t + '</b><b class="p">' + r.pr + '</b><span class="w">' + r.l2 + '</span></div></div>'; }).join('') +
      '</div><div class="v5btn line">' + s.compare + '</div></div>';   /* /s/ khong co thanh day (21bd675e): nut nam trong trang */
  };
  LSCR['v5-s-compare'] = function () {
    var s = JD().s, c = s.cmp;
    return shd(s) + '<div class="pg"><div class="v5ttl"><b>' + s.compare + '</b></div><div class="v5tbl"><div class="v5tr v5th"><span></span>' +
      s.items.map(function (r) { return '<span>' + PHX(r.ph) + '<b>' + r.t + '</b></span>'; }).join('') + '</div>' +
      c.map(function (row, i) { return '<div class="v5tr' + (i === 0 ? ' pr' : '') + '"><span>' + row[0] + '</span>' + row.slice(1).map(function (x) { return '<span>' + x + '</span>'; }).join('') + '</div>'; }).join('') +
      '</div></div>';
  };
  function bookForm(sent) {
    var s = JD().s, b = s.book, a = s.items[0];
    var top = shd(s) + '<div class="v5nav"><span>' + b.back + '</span><span>' + b.home + '</span></div>' +
      '<div class="pg"><div class="v5mini"><span class="v5ph">' + PHX(a.ph) + '</span><div><b>' + a.pr + ' <small>' + s.per + '</small></b><span>' + a.t + ' · ' + a.area + '</span></div></div>';
    if (sent) return top + '<div class="v5sent"><span class="v5ok">' + I('chk', 22) + '</span><b>' + b.sent + '</b><p>' + b.sentp + '</p></div></div>';
    return top + '<div class="v5bk"><b class="h">' + b.title + '<small>' + b.tz + '</small></b>' +
      '<div class="v5days">' + b.days.map(function (d, i) { return '<i' + (i === 1 ? ' class="on"' : '') + '><b>' + d[0] + '</b>' + d[1] + '</i>'; }).join('') + '</div>' +
      '<div class="v5bands">' + b.bands.map(function (d, i) { return '<i' + (i ? '' : ' class="on"') + '>' + d + '</i>'; }).join('') + '</div>' +
      '<p class="v5hint">' + b.hint + '</p><b class="h2">' + b.details + '</b>' +
      '<div class="v5in">' + b.name + '</div><div class="v5in">' + b.phone + '</div>' +
      '<b class="h2">' + b.by + '</b><div class="v5chips">' + b.ch.map(function (d) { return '<i' + (d === 'Telegram' ? ' class="on"' : '') + '>' + d + '</i>'; }).join('') + '</div>' +
      '<div class="v5btn">' + b.send + '</div></div></div>';
  }
  LSCR['v5-s-book'] = function () { return bookForm(false); };
  LSCR['v5-s-sent'] = function () { return bookForm(true); };

  /* SCR-END */
  Demo.prototype.reset = function () { this.list.innerHTML = ''; this.app.innerHTML = ''; this.bA.textContent = 'Mini app'; this.tab(this.sc.only ? 'app' : 'chat'); };
  Demo.prototype.scroll = function (smooth) { this.msgs.scrollTo({ top: this.msgs.scrollHeight, behavior: smooth ? 'smooth' : 'auto' }); };
  Demo.prototype.add = function (s, anim) {
    var L = this.list;
    if (s.k === 'msg') {
      var m = h('div', 'dm-m ' + (s.d === 'me' ? 'out' : 'in') + (anim ? ' dm-pop' : ''));
      var html = '';
      if (s.fwd) html += '<div class="dm-fwd">' + (this.sc.lang === 'en' ? 'Forwarded from' : 'Chuyển tiếp từ') + '<br><b>' + esc(s.fwd) + '</b></div>';
      if (s.photo) html += '<img loading="lazy" decoding="async" src="' + s.photo + '" alt="" width="420" height="315">';
      html += (s.html || esc(s.text)).replace(/https:\/\/\S+/g, function (u) { return '<span class="dm-lk">' + u + '</span>'; }) + '<span class="dm-t">09:41</span>';
      m.innerHTML = html;
      var g = h('div', 'dm-g ' + (s.d === 'me' ? 'out' : 'in')); g.appendChild(m); L.appendChild(g);
      if (s.rows) {
        var kb = h('div', 'dm-kb' + (anim ? ' dm-pop' : ''));
        s.rows.forEach(function (r) { var row = h('div', 'dm-kr'); r.forEach(function (b) { row.appendChild(h('span', '', esc(b))); }); kb.appendChild(row); });
        g.appendChild(kb);
      }
    } else if (s.k === 'tap') {
      if (s.link) { var lks = L.querySelectorAll('.dm-lk'); if (lks.length) lks[lks.length - 1].className = 'dm-lk on'; this.scroll(anim); return; }
      var kbs = L.querySelectorAll('.dm-kb'), last = kbs[kbs.length - 1];
      if (last) [].forEach.call(last.querySelectorAll('span'), function (b) { if (b.textContent === s.t) b.className = 'on'; });
    } else if (s.k === 'app' && s.scr) {
      this.bA.textContent = s.tab || 'Mini app';   /* vd Trang khach nhan */
      var sk = s.scr; if (this.sc.lang === 'en' && LSCR[sk + '-en']) sk += '-en';   /* LANDING-EN: ban English dung anh man English */
      this.app.innerHTML = '<div class="scr">' + LSCR[sk]() + '</div>';
      var mk = this.app.querySelector('[data-mkscroll]'); if (mk && !RM) mkAuto(mk);
      var tl = this.app.querySelector('.tall');
      if (tl) { if (anim) setTimeout(function () { tl.classList.add('go'); }, 900); else { tl.style.transition = 'none'; tl.classList.add('go'); } }
    } else if (s.k === 'app' && s.bar) {
      var im = function (n, c, e) { return '<img loading="lazy" decoding="async" class="sc ' + c + '" style="--e:' + e + '%" src="' + isrc(n + (c === 'd' ? '-toi' : '')) + '" alt="Mini app" width="600">'; };
      var bi = function (c) { return '<img loading="lazy" decoding="async" class="bar ' + c + '" src="' + isrc(s.bar + (c === 'd' ? '-toi' : '')) + '" alt="" width="600" height="112">'; };
      this.app.innerHTML = '<div class="dm-sc">' + im(s.img, 'l', s.e[0]) + im(s.img, 'd', s.e[1]) + '</div>' + bi('l') + bi('d');
      var scs = this.app.querySelectorAll('.sc');
      if (anim) setTimeout(function () { [].forEach.call(scs, function (x) { x.classList.add('go'); }); }, 900);
      else [].forEach.call(scs, function (x) { x.style.transition = 'none'; x.classList.add('go'); });
    } else if (s.k === 'app') {
      this.app.innerHTML = '<img loading="lazy" decoding="async" class="l" src="' + window.TN_IMG[s.img + '.jpg'] + '" alt="Mini app" width="600" height="1298">' + (s.dark ? '<img loading="lazy" decoding="async" class="d" src="' + window.TN_IMG[s.img + '-toi.jpg'] + '" alt="" width="600" height="1298">' : '');
    }
    this.scroll(anim);
  };
  /* trang thai tuc thi sau n buoc (dung cho che do giam chuyen dong, bam tab, va chup anh tung buoc) */
  Demo.prototype.show = function (n, tab) {
    this.reset();
    for (var i = 0; i < n; i++) this.add(this.sc.steps[i], false);
    this.scroll(false);
    var hasApp = this.sc.steps.slice(0, n).some(function (s) { return s.k === 'app'; });
    this.tab(tab || (n >= this.sc.steps.length && hasApp && !RM ? 'chat' : 'chat'));
  };
  Demo.prototype.stop = function () { this.tok++; };
  Demo.prototype.ring = function (t) {
    var scr = this.app.querySelector('.scr'), r = t;
    if (!t) return;   /* man chuyen goc nhin (vd Lien moi gioi: MG Thu Ha -> ban), khong cham nut nao */
    if (typeof t === 'string') { var a = scr.getBoundingClientRect(), b = scr.querySelector(t).getBoundingClientRect();
      r = [(b.left - a.left) / a.width, (b.top - a.top) / a.height, b.width / a.width, b.height / a.height]; }
    var d = document.createElement('div'); d.className = 'mtap';
    d.style.cssText = 'left:' + r[0] * 100 + '%;top:' + r[1] * 100 + '%;width:' + r[2] * 100 + '%;height:' + r[3] * 100 + '%';
    scr.appendChild(d);
  };
  Demo.prototype.mini = function () {
    var self = this, my = ++this.tok, M = [].concat(this.sc.mini);
    function wait(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }
    self.add(M[0], true);
    (async function () {
      for (var i = 0; i < M.length - 1; i++) {
        await wait(M[i].ms || 2400); if (my !== self.tok) return;
        self.ring(M[i].tap); await wait(1000); if (my !== self.tok) return;
        self.add(M[i + 1], true);
      }
    })();
  };
  Demo.prototype.play = function () {
    var self = this, my = ++this.tok, S = this.sc.steps;
    function wait(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }
    function ok() { return my === self.tok; }
    self.reset();
    if (self.sc.only) self.add(S[0], false);   /* kich ban chi co man app: hien man dau ngay, khong de khung trong */
    (async function () {
      await wait(500);
      for (var i = 0; i < S.length && ok(); i++) {
        var s = S[i];
        if (s.k === 'msg') {
          self.tab('chat');
          if (s.d !== 'me') {
            var dots = h('div', 'dm-dots dm-pop', '<i></i><i></i><i></i>'); self.list.appendChild(dots); self.scroll(true);
            await wait(750); dots.remove(); if (!ok()) return;
          }
          self.add(s, true);
          await wait(700 + Math.min(String(s.text).length * 12, 1700));
        } else if (s.k === 'tap') { await wait(350); if (!ok()) return; self.add(s, true); await wait(750); }
        else if (s.k === 'app') { if (!(self.sc.only && i === 0)) { await wait(200); if (!ok()) return; self.add(s, true); } self.tab('app'); if (i < S.length - 1) { await wait(s.hold || 4000); if (s.tap && ok()) { self.ring(s.tap); await wait(1000); } } }
      }
    })();
  };

  function boot(demos) {
    var io = 'IntersectionObserver' in window ? new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting && !e.target._d.seen) { e.target._d.seen = true; e.target._d.play(); io.unobserve(e.target); } });
    }, { threshold: 0.5 }) : null;
    [].forEach.call(document.querySelectorAll('.dm[data-demo]'), function (el) {
      var sc = demos[el.getAttribute('data-demo')]; if (!sc) return;
      var d = el._d = new Demo(el, sc);
      if (!RM) { if (io) io.observe(el); else d.play(); }
    });
  }
  window.TNDemo = { Demo: Demo };
  boot(window.TN_DEMOS);
})();
});