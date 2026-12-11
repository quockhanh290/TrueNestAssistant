/* Demo dong cho trang /gioi-thieu: mot bo chay chung, kich ban o /static/landing/demos.json.
   Tu chay khi cuon toi (IntersectionObserver), co nut phat lai va nut chuyen Bot Telegram / Mini app.
   prefers-reduced-motion: hien trang thai cuoi, khong chay animation. Khong thu vien ngoai. */
(function () {
  var RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  function esc(t) { return String(t).replace(/&/g, '&amp;').replace(/<(?!\/?(b|i|u|code)>)/g, '&lt;').replace(/&amp;(lt|gt|amp);/g, '&$1;'); }
  function h(tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; }
  var IMG = '/static/landing/img/';
  function isrc(n) { return (window.TN_IMG && window.TN_IMG[n + '.jpg']) || (IMG + n + '.jpg'); }

  function Demo(root, sc) {
    var self = this; this.root = root; this.sc = sc; this.tok = 0; this.seen = false;
    root.innerHTML = '';
    var bar = h('div', 'dm-bar'), tabs = h('div', 'dm-tabs');
    this.bC = h('button', 'on', 'Bot Telegram'); this.bA = h('button', '', 'Mini app');
    this.bC.type = this.bA.type = 'button';
    tabs.appendChild(this.bC); tabs.appendChild(this.bA);
    var re = h('button', 'dm-re', '↻'); re.type = 'button'; re.setAttribute('aria-label', 'Phát lại / Replay');
    bar.appendChild(tabs); bar.appendChild(re);
    var ph = h('div', 'dm-phone'), chat = h('div', 'dm-chat');
    chat.innerHTML = '<div class="dm-hd"><span class="dm-av">' + esc(sc.av) + '</span><span><b>' + esc(sc.name) + '</b><small>bot</small></span></div>';
    this.msgs = h('div', 'dm-msgs'); this.list = h('div', 'dm-in'); this.msgs.appendChild(this.list); chat.appendChild(this.msgs);
    chat.appendChild(h('div', 'dm-cmp', 'Message'));
    this.app = h('div', 'dm-app');
    ph.appendChild(h('div', 'dm-sb', '<b>9:41</b><span><svg viewBox="0 0 17 12" fill="currentColor"><rect x="0" y="8" width="3" height="4" rx=".8"/><rect x="4.7" y="5.5" width="3" height="6.5" rx=".8"/><rect x="9.4" y="3" width="3" height="9" rx=".8"/><rect x="14" y="0" width="3" height="12" rx=".8"/></svg><svg viewBox="0 0 16 12" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M1.2 4.3a9.600 9.600 0 0 1 13.600 0M3.600 6.900a6.200 6.200 0 0 1 8.800 0M6 9.400a2.800 2.800 0 0 1 4 0"/></svg><svg viewBox="0 0 27 12" fill="currentColor"><rect x=".5" y=".5" width="22" height="11" rx="3.300" fill="none" stroke="currentColor" opacity=".4"/><rect x="2" y="2" width="19" height="8" rx="2"/><path d="M24.200 4v4c.9-.3 1.600-1.100 1.600-2s-.7-1.700-1.600-2z" opacity=".45"/></svg></span>'));
    ph.appendChild(chat); ph.appendChild(this.app);
    root.appendChild(bar); root.appendChild(ph);
    this.bC.onclick = function () { self.stop(); self.show(self.sc.steps.length); self.tab('chat'); };
    this.bA.onclick = function () { self.stop(); self.show(self.sc.steps.length); self.tab('app'); };
    re.onclick = function () { self.play(); };
    if (!sc.steps.some(function (s) { return s.k === 'app'; })) this.bA.style.display = 'none';
    this.show(RM ? sc.steps.length : 0);
    if (RM) this.tab('chat');
  }
  Demo.prototype.tab = function (t) {
    this.root.setAttribute('data-tab', t);
    this.bC.className = t === 'chat' ? 'on' : ''; this.bA.className = t === 'app' ? 'on' : '';
  };
  /* SCR-BEGIN gen_screens.py */
  /* ===== Man mini app dung tay (gen_screens.py). Doi chieu v3: tung ham ghi ten lop/hàm goc. ===== */

  function ic(p, s) { return '<svg width="' + (s || 16) + '" height="' + (s || 16) + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' + p + '</svg>'; }
  var P = {
    plus: '<path d="M12 5v14M5 12h14"/>',
    key: '<path d="M2.586 17.414A2 2 0 0 0 2 18.828V21a1 1 0 0 0 1 1h3a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h1a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h.172a2 2 0 0 0 1.414-.586l.814-.814a6.5 6.5 0 1 0-4-4z" /> <circle cx="16.5" cy="7.5" r=".5" fill="currentColor" />',
    hourglass: '<path d="M5 22h14" /> <path d="M5 2h14" /> <path d="M17 22v-4.172a2 2 0 0 0-.586-1.414L12 12l-4.414 4.414A2 2 0 0 0 7 17.828V22" /> <path d="M7 2v4.172a2 2 0 0 0 .586 1.414L12 12l4.414-4.414A2 2 0 0 0 17 6.172V2" />',
    chat: '<path d="M2.992 16.342a2 2 0 0 1 .094 1.167l-1.065 3.29a1 1 0 0 0 1.236 1.168l3.413-.998a2 2 0 0 1 1.099.092 10 10 0 1 0-4.777-4.719" />',
    x: '<path d="M18 6 6 18" /> <path d="m6 6 12 12" />',
    phone: '<path d="M13.832 16.568a1 1 0 0 0 1.213-.303l.355-.465A2 2 0 0 1 17 15h3a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2A18 18 0 0 1 2 4a2 2 0 0 1 2-2h3a2 2 0 0 1 2 2v3a2 2 0 0 1-.8 1.6l-.468.351a1 1 0 0 0-.292 1.233 14 14 0 0 0 6.392 6.384" />',
    bed: '<path d="M2 20v-8a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v8" /> <path d="M4 10V6a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v4" /> <path d="M12 4v6" /> <path d="M2 18h20" />',
    bath: '<path d="M10 4 8 6" /> <path d="M17 19v2" /> <path d="M2 12h20" /> <path d="M7 19v2" /> <path d="M9 5 7.621 3.621A2.121 2.121 0 0 0 4 5v12a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5" />',
    area: '<path d="M15 3h6v6" /> <path d="m21 3-7 7" /> <path d="m3 21 7-7" /> <path d="M9 21H3v-6" />',
    sofa: '<path d="M20 9V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v3" /> <path d="M2 16a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-5a2 2 0 0 0-4 0v1.5a.5.5 0 0 1-.5.5h-11a.5.5 0 0 1-.5-.5V11a2 2 0 0 0-4 0z" /> <path d="M4 18v2" /> <path d="M20 18v2" /> <path d="M12 4v9" />',
    eye: '<path d="M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0" /> <circle cx="12" cy="12" r="3" />',
    paw: '<circle cx="11" cy="4" r="2" /> <circle cx="18" cy="8" r="2" /> <circle cx="20" cy="16" r="2" /> <path d="M9 10a5 5 0 0 1 5 5v3.5a3.5 3.5 0 0 1-6.84 1.045q-.64-2.065-2.7-2.705A3.5 3.5 0 0 1 5.5 10Z" />',
    cal: '<path d="M8 2v3" /> <path d="M16 2v3" /> <rect x="3" y="3" width="18" height="18" rx="2" /> <path d="M3 9h18" />',
    tag: '<path d="M12.586 2.586A2 2 0 0 0 11.172 2H4a2 2 0 0 0-2 2v7.172a2 2 0 0 0 .586 1.414l8.704 8.704a2.426 2.426 0 0 0 3.42 0l6.58-6.58a2.426 2.426 0 0 0 0-3.42z" /> <circle cx="7.5" cy="7.5" r=".5" fill="currentColor" />'
  };
  function I(n, s) { return ic(P[n], s); }
  function pill(t, c) { return '<span class="pill ' + c + '">' + t + '</span>'; }

  var PH = function (n) { return '<img src="' + isrc(n || 'photo') + '" alt="" decoding="async">'; };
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
  var PHX = function (n) { return '<img src="' + isrc(n || 'photo') + '" alt="" decoding="async">'; };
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
    return '<div class="gpx">' + gr('users', 'Khách hợp với căn này', '2 khách', { chev: 1, sub: 'Liu Wei hợp 100 · Emma Wilso…' }) + gr('edit', 'Sửa thông tin', '', { chev: 1 }) + gr('file', 'Bài đăng', '', { chev: 1 }) + gr('link', 'Sao chép link', '', { sub: 'Dán vào Zalo, WhatsApp' }) + '</div>' +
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
    return '<div class="hd">TrueNest</div>' + detailTop() + '<div class="gpx">' + gr('users', 'Khách hợp với căn này', '2 khách', { chev: 1, sub: 'Liu Wei hợp 100 · Emma Wilso…' }) + '</div>' +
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
    return '<div class="pubhd"><div class="brd"><svg class="mk" viewBox="0 0 64 64" aria-hidden="true" focusable="false"><rect class="bm-bg" width="64" height="64" rx="16"/><g transform="translate(32 32) scale(0.904) translate(-32 -32)"><path d="M12.00 22.00 L32.00 8.00 L52.00 22.00" fill="none" stroke="currentColor" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M14.10 32.50 Q32.00 37.50 49.90 32.50" fill="none" stroke="currentColor" stroke-width="4.5" stroke-linecap="round"/><path d="M16.20 43.00 Q32.00 48.00 47.80 43.00" fill="none" stroke="currentColor" stroke-width="4.5" stroke-linecap="round" opacity="0.82"/><path d="M18.30 53.50 Q32.00 58.50 45.70 53.50" fill="none" stroke="currentColor" stroke-width="4.5" stroke-linecap="round" opacity="0.64"/></g></svg><div><b class="bn">TrueNest</b><span class="tg">' + tag + '</span></div></div>' +
      '<span class="lgb">' + I('globe', 16) + code + I('down', 14) + '</span></div>';
  }
  LSCR['b1-public'] = function () {
    return pubhd('Kết nối môi giới và người thuê tại Đà Nẵng', 'VI') +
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
      '<div class="gpx">' + gr('home', '5 căn khớp trong Kho', '', { chev: 1, sub: 'Giá từ 10,5 triệu · chọn căn để xin xem' }) + '</div>' +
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
  /* SCR-END */
  Demo.prototype.reset = function () { this.list.innerHTML = ''; this.app.innerHTML = ''; this.bA.textContent = 'Mini app'; this.tab('chat'); };
  Demo.prototype.scroll = function (smooth) { this.msgs.scrollTo({ top: this.msgs.scrollHeight, behavior: smooth ? 'smooth' : 'auto' }); };
  Demo.prototype.add = function (s, anim) {
    var L = this.list;
    if (s.k === 'msg') {
      var m = h('div', 'dm-m ' + (s.d === 'me' ? 'out' : 'in') + (anim ? ' dm-pop' : ''));
      var html = '';
      if (s.fwd) html += '<div class="dm-fwd">Chuyển tiếp từ<br><b>' + esc(s.fwd) + '</b></div>';
      if (s.photo) html += '<img decoding="async" src="' + s.photo + '" alt="" width="420" height="315">';
      html += esc(s.text).replace(/https:\/\/\S+/g, function (u) { return '<span class="dm-lk">' + u + '</span>'; }) + '<span class="dm-t">09:41</span>';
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
      this.app.innerHTML = '<div class="scr">' + LSCR[s.scr]() + '</div>';
      var tl = this.app.querySelector('.tall');
      if (tl) { if (anim) setTimeout(function () { tl.classList.add('go'); }, 900); else { tl.style.transition = 'none'; tl.classList.add('go'); } }
    } else if (s.k === 'app' && s.bar) {
      var im = function (n, c, e) { return '<img decoding="async" class="sc ' + c + '" style="--e:' + e + '%" src="' + isrc(n + (c === 'd' ? '-toi' : '')) + '" alt="Mini app" width="600">'; };
      var bi = function (c) { return '<img decoding="async" class="bar ' + c + '" src="' + isrc(s.bar + (c === 'd' ? '-toi' : '')) + '" alt="" width="600" height="112">'; };
      this.app.innerHTML = '<div class="dm-sc">' + im(s.img, 'l', s.e[0]) + im(s.img, 'd', s.e[1]) + '</div>' + bi('l') + bi('d');
      var scs = this.app.querySelectorAll('.sc');
      if (anim) setTimeout(function () { [].forEach.call(scs, function (x) { x.classList.add('go'); }); }, 900);
      else [].forEach.call(scs, function (x) { x.style.transition = 'none'; x.classList.add('go'); });
    } else if (s.k === 'app') {
      this.app.innerHTML = '<img decoding="async" class="l" src="' + IMG + s.img + '.jpg" alt="Mini app" width="600" height="1298">' + (s.dark ? '<img decoding="async" class="d" src="' + IMG + s.img + '-toi.jpg" alt="" width="600" height="1298">' : '');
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
  Demo.prototype.play = function () {
    var self = this, my = ++this.tok, S = this.sc.steps;
    function wait(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }
    function ok() { return my === self.tok; }
    self.reset();
    (async function () {
      await wait(500);
      for (var i = 0; i < S.length && ok(); i++) {
        var s = S[i];
        if (s.k === 'msg') {
          if (s.d !== 'me') {
            var dots = h('div', 'dm-dots dm-pop', '<i></i><i></i><i></i>'); self.list.appendChild(dots); self.scroll(true);
            await wait(750); dots.remove(); if (!ok()) return;
          }
          self.add(s, true);
          await wait(700 + Math.min(String(s.text).length * 12, 1700));
        } else if (s.k === 'tap') { await wait(350); if (!ok()) return; self.add(s, true); await wait(750); }
        else if (s.k === 'app') { await wait(200); if (!ok()) return; self.add(s, true); self.tab('app'); if (i < S.length - 1) await wait(s.hold || 1800); }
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
  window.TNDemo = {};
  fetch('/static/landing/demos.json').then(function (r) { return r.json(); }).then(boot);
})();
