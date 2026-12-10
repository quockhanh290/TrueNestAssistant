/* HUBSLIM 10/12: dung 4 man trang chinh tinh (hien-tai, A, B, C) tu du lieu mau giong anh cua Khanh.
 * Dung dung CSS that (tokens.css, app2.css, v3.css) + UI.ICON/UI.row/UI.avatar cua ui2.js; chi them hubslim.css.
 * Mo qua may chu cuc bo (xem shoot.py): /static -> webapp/static. Khong goi mang, khong sua ma ung dung. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, esc = UI.esc, I = UI.ICON;
  var q = /scheme=(dark|light)/.exec(location.search);
  document.documentElement.setAttribute('data-scheme', q ? q[1] : 'light');
  document.documentElement.setAttribute('data-palette', 'cl');
  var variant = /\/([a-z0-9_]+)\.html/.exec(location.pathname)[1];
  var TOP = 96; /* gia dinh: vung tren Telegram toan man hinh (status + nut Dong/menu). CHUA do tren may that. */
  var chev = '<span class="v3-chev">' + I.chevron(16) + '</span>';
  var LOGO = function (px, inv) { /* logo that tu landing/static/favicon.svg: ba net cong + mai, o vuong bo goc */
    var sq = inv ? 'var(--b-hero-fg)' : 'var(--b-primary)', st = inv ? 'var(--b-hero-bg)' : 'var(--b-on-primary)';
    return '<svg class="hs-logo" width="' + px + '" height="' + px + '" viewBox="0 0 64 64" aria-label="TrueNest"><rect width="64" height="64" rx="16" fill="' + sq + '"/>' +
      '<g transform="translate(32 32) scale(0.904) translate(-32 -32)" fill="none" stroke="' + st + '" stroke-linecap="round" stroke-linejoin="round">' +
      '<path d="M12 22 L32 8 L52 22" stroke-width="5.5"/><path d="M14.1 32.5 Q32 37.5 49.9 32.5" stroke-width="4.5"/>' +
      '<path d="M16.2 43 Q32 48 47.8 43" stroke-width="4.5" opacity=".82"/><path d="M18.3 53.5 Q32 58.5 45.7 53.5" stroke-width="4.5" opacity=".64"/></g></svg>';
  };
  var CLIENTS = [
    { n: 'Sarah Nguyen', s: '2PN · 12–15tr · Mỹ Khê', d: 'hôm nay', hit: 1 },
    { n: 'Daniel Park', s: 'Studio · 8–10tr · An Thượng', d: '2 ngày', hit: 0 },
    { n: 'Linh Trần', s: '3PN · ~25tr · Sơn Trà', d: '4 ngày', hit: 0 }
  ];
  function sec(t, r) { return '<div class="tn-sec"><span>' + esc(t) + '</span>' + (r || '') + '</div>'; }
  function clientRows(monoDays) {
    return '<div class="tn-rows v3-grp">' + CLIENTS.map(function (c) {
      return '<a class="v3-cr" href="#" data-go="/clients/x/matches">' + UI.avatar(c.n, 40) + '<span class="v3-cr__b"><span class="v3-cr__l1"><b>' + esc(c.n) + '</b>' +
        '<span class="' + (monoDays ? 'v3-mono' : 'hs-age') + '">' + esc(c.d) + '</span></span><span class="v3-cr__l2"><span class="tn-ell">' + esc(c.s) + '</span>' +
        (c.hit ? '<span class="v3-bd">1 căn hợp</span>' : '') + '</span></span>' + chev + '</a>';
    }).join('') + '</div>';
  }
  function navRows(list) { return UI.rows(list.map(function (o) { o.to = '/x'; return UI.navRow(o); })); }
  var NAV = [
    { icon: 'grid', label: 'Chấm cặp danh mục', val: '12' }, { icon: 'calendar', label: 'Lịch xem', val: '2 chờ chốt' }, { icon: 'chart', label: 'Dashboard' },
    { icon: 'building', label: 'Quản lý căn', val: '17' }, { icon: 'users', label: 'Quản lý khách', val: '8' }, { icon: 'user', label: 'Hồ sơ', val: 'Premium' }, { icon: 'settingsHub', label: 'Cài đặt' }
  ];
  function trow(lead, label, sub, subClass) {
    return '<a class="v3-trow" href="#" data-go="/x">' + lead + '<span class="v3-trow__b"><b>' + esc(label) + '</b>' + (sub ? '<span class="' + subClass + '">' + esc(sub) + '</span>' : '') + '</span>' + chev + '</a>';
  }
  var ICL = function (n) { return '<span class="v3-trow__ic" aria-hidden="true">' + I[n](20) + '</span>'; };
  var TM = '<span class="v3-trow__tm v3-num">10:00</span>';

  var html = {
    /* ---- hien tai: giong pages-hub.js (todayBlock, clientRows, pilotBlock, navRows) ---- */
    current: function () {
      return '<div class="v3-hi"><h1 class="v3-h1 v3-hi__h">Chào Kevin</h1><span class="v3-mono v3-hi__d">T5, 10/12</span></div>' +
        '<div class="v3-today"><div class="v3-today__top"><span class="v3-today__n v3-num">3</span><span class="v3-today__l">việc cần xử lý hôm nay</span></div>' +
        trow(ICL('calendar'), 'Yêu cầu chờ chốt', 'Khách đã gửi giờ xem, chờ bạn xác nhận', 'v3-mono') + trow(TM, 'Emma Wilson', '2PN Sea Breeze Tower', 'v3-mono') +
        trow(ICL('alert'), '10 căn thiếu thông tin', '', '') + '</div>' +
        sec('Khách cần căn · 8', '<a href="#">Xem cả 8 ›</a>') + clientRows(true) +
        sec('Dùng thử') + UI.rows([UI.navRow({ to: '/trial', icon: 'check', label: 'Việc cần thử', val: '9/15 việc' })]) +
        sec('Quản lý') + navRows(NAV.map(function (o) { return Object.assign({}, o); }));
    },
    /* ---- A: gon toi thieu ---- */
    a: function () {
      return '<div class="hs-head">' + LOGO(30) + '<h1 class="hs-greet">Chào Kevin</h1><span class="hs-date">T5, 10/12</span></div>' +
        '<a class="hs-trial" href="#" data-go="/trial"><span class="hs-trial__t">Dùng thử</span><span class="hs-bar"><i style="width:60%"></i></span><span class="hs-trial__n">9/15</span>' + chev + '</a>' +
        '<div class="v3-today hs-today"><div class="hs-today__top"><b>Hôm nay</b><span>3 việc</span></div>' +
        trow(ICL('calendar'), 'Yêu cầu chờ chốt', 'Chờ bạn xác nhận giờ xem', 'hs-sub') + trow(TM, 'Emma Wilson', '2PN Sea Breeze Tower', 'hs-sub') +
        trow(ICL('alert'), '10 căn thiếu thông tin', '', '') + '</div>' +
        sec('Khách cần căn · 8', '<a href="#">Xem cả 8 ›</a>') + clientRows(false) +
        sec('Quản lý') + navRows(NAV.map(function (o) { return Object.assign({}, o); }));
    },
    /* ---- B: dai thuong hieu + 3 o so lieu + Quan ly gon ---- */
    b: function () {
      var tile = function (ic, acc, val, lab, sub) {
        return '<a class="hs-st" href="#" data-go="/x"><span class="hs-st__ic" style="--acc:var(--acc-' + acc + ')" aria-hidden="true">' + I[ic](16) + '</span>' +
          '<span class="hs-st__v v3-num">' + esc(val) + '</span><span class="hs-st__l">' + esc(lab) + '</span>' + (sub ? '<span class="hs-st__s">' + esc(sub) + '</span>' : '') + '</a>';
      };
      var nav = NAV.map(function (o) { return Object.assign({}, o); });
      var admin = nav.shift(), hub = nav.slice(0, 4), tail = nav.slice(4);
      return '<div class="hs-band"><div class="hs-band__top">' + LOGO(30, true) + '<b class="hs-word">TrueNest</b><span class="hs-date hs-date--band">T5, 10/12</span></div>' +
        '<h1 class="hs-greet hs-greet--band">Chào Kevin</h1>' +
        '<a class="hs-trial hs-trial--band" href="#" data-go="/trial"><span class="hs-trial__t">Dùng thử</span><span class="hs-bar"><i style="width:60%"></i></span><span class="hs-trial__n">9/15</span>' + chev + '</a></div>' +
        '<div class="hs-stats">' + tile('calendar', 'orange', '1', 'Chờ chốt', '') + tile('clock', 'blue', '10:00', 'Emma Wilson', 'Sea Breeze Tower') + tile('alert', 'red', '10', 'Căn thiếu tin', '') + '</div>' +
        sec('Khách cần căn · 8', '<a href="#">Xem cả 8 ›</a>') + clientRows(false) +
        sec('Quản lý') + UI.rows([UI.navRow({ to: '/x', icon: admin.icon, label: admin.label, val: admin.val })].concat(hub.map(function (o) { o.to = '/x'; return UI.navRow(o); })).concat([
          '<div class="hs-pair">' + tail.map(function (o) { return '<a class="hs-pair__c" href="#" data-go="/x"><span class="tn-row__icon">' + I[o.icon](23) + '</span><span class="hs-pair__l">' + esc(o.label) + (o.val ? '<small>' + esc(o.val) + '</small>' : '') + '</span>' + chev + '</a>'; }).join('') + '</div>']));
    },
    /* ---- C: the "Viec tiep theo" + Quan ly dang luoi 3x2 (DOI LUAT) ---- */
    c: function () {
      var g = [['calendar', 'Lịch xem', '2'], ['chart', 'Dashboard', ''], ['building', 'Quản lý căn', '17'], ['users', 'Quản lý khách', '8'], ['user', 'Hồ sơ', ''], ['settingsHub', 'Cài đặt', '']];
      return '<div class="hs-head hs-head--c">' + LOGO(36) + '<div class="hs-head__t"><h1 class="hs-greet">Chào Kevin</h1><span class="hs-date">T5, 10/12</span></div>' +
        '<a class="hs-ring" href="#" data-go="/trial" aria-label="Dùng thử 9/15"><svg viewBox="0 0 36 36" width="40" height="40"><circle cx="18" cy="18" r="15" class="hs-ring__bg"/><circle cx="18" cy="18" r="15" class="hs-ring__fg" stroke-dasharray="56.5 94.2" transform="rotate(-90 18 18)"/></svg><b>9/15</b></a></div>' +
        '<div class="hs-next"><a class="hs-next__main" href="#" data-go="/viewings/x"><span class="hs-next__k">Việc tiếp theo · 10:00 hôm nay</span><b class="hs-next__n">Emma Wilson</b><span class="hs-next__s">Xem 2PN Sea Breeze Tower</span><span class="hs-next__go">' + I.chevron(20) + '</span></a>' +
        '<div class="hs-next__chips"><a class="hs-chip" href="#" data-go="/viewings">' + I.calendar(16) + '1 chờ chốt</a><a class="hs-chip" href="#" data-go="/listings">' + I.alert(16) + '10 căn thiếu thông tin</a></div></div>' +
        sec('Khách cần căn · 8', '<a href="#">Xem cả 8 ›</a>') + clientRows(false) +
        sec('Quản lý') + '<div class="hs-grid">' + g.map(function (o) { return '<a class="hs-gt" href="#" data-go="/x"><span class="hs-gt__ic">' + I[o[0]](24) + '</span><span class="hs-gt__l">' + esc(o[1]) + '</span>' + (o[2] ? '<span class="hs-gt__n v3-num">' + esc(o[2]) + '</span>' : '') + '</a>'; }).join('') + '</div>' +
        UI.rows([UI.navRow({ to: '/x', icon: 'grid', label: 'Chấm cặp danh mục', val: '12' })]);
    }
  };

  /* ---- luot 2 (Khanh: "Hom nay va Khach can can hoi chat"): D, E, F uu tien thoang hon la vua mot man ---- */
  function bandTop(withDate) {
    return '<div class="hs-band__top">' + LOGO(30, true) + '<b class="hs-word">TrueNest</b>' + (withDate ? '<span class="hs-date hs-date--band">T5, 10/12</span>' : '') + '</div>';
  }
  function bigTile(ic, acc, val, lab, sub) {
    return '<a class="hs-st hs-st--big" href="#" data-go="/x"><span class="hs-st__ic" style="--acc:var(--acc-' + acc + ')" aria-hidden="true">' + I[ic](20) + '</span>' +
      '<span class="hs-st__v v3-num">' + esc(val) + '</span><span class="hs-st__l">' + esc(lab) + '</span><span class="hs-st__s">' + esc(sub || ' ') + '</span></a>';
  }
  function airyClient(c, i) {
    return '<a class="hs-lr" href="#" data-go="/clients/x/matches">' + UI.avatar(c.n, 46) + '<span class="hs-lr__b"><b>' + esc(c.n) + '</b><span>' + esc(c.s) + '</span></span>' + chev + '</a>';
  }
  html.d = function () {
    var nav = NAV.map(function (o) { return Object.assign({}, o); }), admin = nav.shift();
    return '<div class="hs-band hs-band--d">' + bandTop(true) + '<h1 class="hs-greet hs-greet--band">Chào Kevin</h1>' +
      '<a class="hs-trial hs-trial--band" href="#" data-go="/trial"><span class="hs-trial__t">Dùng thử</span><span class="hs-bar"><i style="width:60%"></i></span><span class="hs-trial__n">9/15</span>' + chev + '</a></div>' +
      '<div class="hs-stats hs-stats--big">' + bigTile('calendar', 'orange', '1', 'Chờ chốt', 'yêu cầu') + bigTile('clock', 'blue', '10:00', 'Emma Wilson', 'Sea Breeze') + bigTile('alert', 'red', '10', 'Thiếu tin', 'căn') + '</div>' +
      sec('Khách cần căn', '<a href="#">Xem cả 8 ›</a>') + '<div class="tn-rows hs-lrs">' + CLIENTS.slice(0, 2).map(airyClient).join('') + '</div>' +
      sec('Quản lý') + UI.rows([UI.navRow({ to: '/x', icon: admin.icon, label: admin.label, val: admin.val })].concat(nav.map(function (o) { o.to = '/x'; return UI.navRow(o); })));
  };
  html.e = function () {
    var cards = CLIENTS.map(function (c) {
      return '<a class="hs-cc" href="#" data-go="/clients/x/matches"><span class="hs-cc__h">' + UI.avatar(c.n, 44) + '<span class="hs-cc__n"><b>' + esc(c.n) + '</b><small>' + esc(c.d) + '</small></span></span>' +
        '<span class="hs-cc__need">' + esc(c.s) + '</span>' + (c.hit ? '<span class="v3-bd">1 căn hợp</span>' : '<span class="hs-cc__no">Chưa có căn hợp</span>') + '</a>';
    }).join('') + '<a class="hs-cc hs-cc--all" href="#" data-go="/clients"><b>Xem cả 8</b><span>' + I.chevron(20) + '</span></a>';
    return '<div class="hs-head">' + LOGO(30) + '<h1 class="hs-greet">Chào Kevin</h1><span class="hs-date">T5, 10/12</span></div>' +
      '<a class="hs-trial" href="#" data-go="/trial"><span class="hs-trial__t">Dùng thử</span><span class="hs-bar"><i style="width:60%"></i></span><span class="hs-trial__n">9/15</span>' + chev + '</a>' +
      '<div class="hs-big"><a class="hs-big__main" href="#" data-go="/viewings/x"><span class="hs-big__k">Việc tiếp theo · hôm nay</span><span class="hs-big__t v3-num">10:00</span><b class="hs-big__n">Emma Wilson</b><span class="hs-big__s">Xem 2PN Sea Breeze Tower</span></a>' +
      '<a class="hs-big__more" href="#" data-go="/dashboard"><span>+2 việc khác · 1 chờ chốt, 10 căn thiếu tin</span>' + chev + '</a></div>' +
      sec('Khách cần căn · 8') + '<div class="hs-hs">' + cards + '</div>' +
      sec('Quản lý') + navRows(NAV.map(function (o) { return Object.assign({}, o); }));
  };
  html.f = function () {
    var g = [['calendar', 'Lịch xem', '2'], ['chart', 'Dashboard', ''], ['building', 'Quản lý căn', '17'], ['users', 'Quản lý khách', '8'], ['user', 'Hồ sơ', ''], ['settingsHub', 'Cài đặt', '']];
    return '<div class="hs-band hs-band--f"><div class="hs-fhead">' + LOGO(34, true) + '<div class="hs-fhead__t"><small>TrueNest</small><h1 class="hs-greet hs-greet--f">Chào Kevin</h1></div>' +
      '<a class="hs-fpill" href="#" data-go="/trial">Dùng thử <b>9/15</b></a></div></div>' +
      '<div class="hs-fcard"><div class="hs-fcard__top"><b>Hôm nay</b><span>T5, 10/12</span></div>' +
      trow(ICL('calendar'), 'Yêu cầu chờ chốt', 'Chờ bạn xác nhận giờ xem', 'hs-sub') + trow(TM, 'Emma Wilson', '2PN Sea Breeze Tower', 'hs-sub') + trow(ICL('alert'), '10 căn thiếu thông tin', 'Bổ sung để căn được đăng', 'hs-sub') + '</div>' +
      sec('Khách cần căn · 8', '<a href="#">Xem cả 8 ›</a>') + clientRows(false) +
      sec('Quản lý') + '<div class="hs-grid">' + g.map(function (o) { return '<a class="hs-gt" href="#" data-go="/x"><span class="hs-gt__ic">' + I[o[0]](24) + '</span><span class="hs-gt__l">' + esc(o[1]) + '</span>' + (o[2] ? '<span class="hs-gt__n v3-num">' + esc(o[2]) + '</span>' : '') + '</a>'; }).join('') + '</div>' +
      UI.rows([UI.navRow({ to: '/x', icon: 'grid', label: 'Chấm cặp danh mục', val: '12' })]);
  };

  /* ---- luot 3: D voi nhieu / it / khong co viec. 7 loai viec cua db/today.py; moi o = MOT LOAI viec.
   * Loai dem (canxem, pending_viewings, xbroker, stale, missing_info): o hien SO DEM. Loai cu the (viewing, followup): o hien VIEC CU THE (gio + ten). */
  var KIND = {
    canxem: { ic: 'clipboard', acc: 'purple', val: '3', lab: 'Tin chờ xem', sub: 'bot đang giữ', wide: 'Bot đang giữ, bạn chọn cách xử lý' },
    pending: { ic: 'calendar', acc: 'orange', val: '1', lab: 'Chờ chốt', sub: 'yêu cầu', wide: 'Khách đã gửi giờ xem, chờ bạn xác nhận' },
    viewing: { ic: 'clock', acc: 'blue', val: '10:00', lab: 'Emma Wilson', sub: 'Sea Breeze', wide: '2PN Sea Breeze Tower' },
    stale: { ic: 'refresh', acc: 'teal', val: '4', lab: 'Cần làm mới', sub: 'căn', wide: '4 căn quá 14 ngày' },
    missing: { ic: 'alert', acc: 'red', val: '10', lab: 'Thiếu tin', sub: 'căn', wide: 'Bổ sung để căn được đăng' },
    xbroker: { ic: 'link', acc: 'green', val: '2', lab: 'Đang tìm căn', sub: 'yêu cầu', wide: 'Phù hợp với căn trong danh mục' }
  };
  function tl(k, cls) { var o = KIND[k]; return '<a class="hs-st hs-st--big' + (cls || '') + '" href="#" data-go="/x"><span class="hs-st__ic" style="--acc:var(--acc-' + o.acc + ')" aria-hidden="true">' + I[o.ic](20) + '</span><span class="hs-st__v v3-num">' + esc(o.val) + '</span><span class="hs-st__l">' + esc(o.lab) + '</span><span class="hs-st__s">' + esc(o.sub) + '</span></a>'; }
  function wideTile(k) {
    var o = KIND[k];
    return '<a class="hs-st hs-st--wide" href="#" data-go="/x"><span class="hs-st__ic" style="--acc:var(--acc-' + o.acc + ')" aria-hidden="true">' + I[o.ic](22) + '</span><span class="hs-st__v v3-num">' + esc(o.val) + '</span>' +
      '<span class="hs-st__w"><b>' + esc(o.lab) + '</b><span>' + esc(o.wide) + '</span></span>' + chev + '</a>';
  }
  function plusTile(n) { return '<a class="hs-st hs-st--big hs-st--plus" href="#" data-go="/today"><span class="hs-st__v v3-num">+' + n + '</span><span class="hs-st__l">việc khác</span><span class="hs-st__s">Xem tất cả</span></a>'; }
  function dBand(quiet) {
    return '<div class="hs-band hs-band--d' + (quiet ? ' hs-band--quiet' : '') + '">' + bandTop(true) + '<h1 class="hs-greet hs-greet--band">Chào Kevin</h1>' +
      '<a class="hs-trial hs-trial--band" href="#" data-go="/trial"><span class="hs-trial__t">Dùng thử</span><span class="hs-bar"><i style="width:60%"></i></span><span class="hs-trial__n">9/15</span>' + chev + '</a></div>';
  }
  function dRest() {
    var nav = NAV.map(function (o) { return Object.assign({}, o); }), admin = nav.shift();
    return sec('Khách cần căn', '<a href="#">Xem cả 8 ›</a>') + '<div class="tn-rows hs-lrs">' + CLIENTS.slice(0, 2).map(airyClient).join('') + '</div>' +
      sec('Quản lý') + UI.rows([UI.navRow({ to: '/x', icon: admin.icon, label: admin.label, val: admin.val })].concat(nav.map(function (o) { o.to = '/x'; return UI.navRow(o); })));
  }
  function dPage(tiles, cols, quiet, after) {
    return dBand(quiet) + (tiles ? '<div class="hs-stats hs-stats--big" style="grid-template-columns:' + cols + '">' + tiles + '</div>' : '') + (after || '') + dRest();
  }
  html.dn_a = function () { return dPage(tl('canxem') + tl('pending') + tl('viewing') + plusTile(3), 'repeat(2,1fr)'); };   /* (a) luoi 2x2 co o +N */
  html.dn_b = function () {
    return dPage(tl('canxem') + tl('pending') + tl('viewing'), 'auto auto auto', false,
      '<a class="hs-all" href="#" data-go="/today"><span class="hs-all__b"><b>Xem tất cả 6 việc</b><span>4 căn cần làm mới · 10 thiếu tin · 2 đang tìm căn</span></span>' + chev + '</a>');   /* (b) 3 o + dong Xem tat ca */
  };
  html.d1 = function () { return dPage(wideTile('missing'), '1fr'); };
  html.d2 = function () { return dPage(tl('pending') + tl('viewing'), 'repeat(2,1fr)'); };
  html.d0 = function () {
    return dPage('', '', true, '<div class="hs-quiet"><span class="hs-quiet__ic" aria-hidden="true">' + I.check(20) + '</span><span>Hôm nay không có việc gấp</span></div>');
  };

  /* ---- luot 4: D CHOT (Khanh chon D, kieu (b) cho N>=4). Dai dau trang gon: 2 hang (logo + TrueNest + ngay / loi chao + chip Dung thu). ---- */
  function hBand(quiet) {
    return '<div class="hs-band hs-band--h' + (quiet ? ' hs-band--hq' : '') + '"><div class="hs-hrow">' + LOGO(26, true) + '<b class="hs-word hs-word--h">TrueNest</b><span class="hs-date hs-date--h">T5, 10/12</span></div>' +
      '<div class="hs-hrow hs-hrow--2"><h1 class="hs-greet hs-greet--h">Chào Kevin</h1><a class="hs-fpill hs-fpill--h" href="#" data-go="/trial">Dùng thử <b>9/15</b></a></div></div>';
  }
  function hPage(tiles, cols, quiet, after) {
    return hBand(quiet) + (tiles ? '<div class="hs-stats hs-stats--big" style="grid-template-columns:' + cols + '">' + tiles + '</div>' : '') + (after || '') + dRest();
  }
  var ALL6 = '<a class="hs-all" href="#" data-go="/today"><span class="hs-all__b"><b>Xem tất cả 6 việc</b><span>4 căn cần làm mới · 10 thiếu tin · 2 đang tìm căn</span></span>' + chev + '</a>';
  html.h3 = function () { return hPage(tl('pending') + tl('viewing') + tl('missing'), 'auto auto auto'); };
  html.h6 = function () { return hPage(tl('canxem') + tl('pending') + tl('viewing'), 'auto auto auto', false, ALL6); };
  html.h1 = function () { return hPage(wideTile('missing'), '1fr'); };
  html.h0 = function () { return hPage('', '', true, '<div class="hs-quiet"><span class="hs-quiet__ic" aria-hidden="true">' + I.check(20) + '</span><span>Hôm nay không có việc gấp</span></div>'); };
  html.d_old = html.d;

  /* ---- man MOI "Viec hom nay" (/today), dich cua "Xem tat ca". Dong chung v3 (tn-row co dong phu), BackButton cua Telegram o goc tren trai. ---- */
  html.tv = function () {
    var st = (/state=(\w+)/.exec(location.search) || [0, 'ok'])[1];
    var head = '<h1 class="v3-h1 hs-tvh">Việc hôm nay</h1>' + (st === 'ok' ? '<p class="hs-tvs">T5, 10/12 · 6 việc</p>' : '');
    var R = function (o) { o.to = '/x'; return UI.navRow(o); };
    var body;
    if (st === 'loading') body = UI.skWrap(UI.skRows(2, 'tile') + '<div style="height:14px"></div>' + UI.skRows(2, 'tile') + '<div style="height:14px"></div>' + UI.skRows(2, 'tile'));
    else if (st === 'empty') body = UI.emptyState('check', 'Hôm nay không có việc gấp', 'Việc mới sẽ hiện ở đây khi có khách hoặc căn cần xử lý.');
    else if (st === 'error') body = UI.errorState({ status: 0, code: 'network' }, 'việc hôm nay');
    else if (st === 'expired') body = UI.emptyState('lock', 'Phiên đã hết hạn', 'Phiên đã hết hạn, bạn đóng ứng dụng rồi mở lại từ bot.');
    else body = sec('Lịch xem', '<span class="hs-gn">2</span>') + UI.rows([R({ time: { t: '10:00', s: '' }, label: 'Emma Wilson', sub: '2PN Sea Breeze Tower' }), R({ icon: 'calendar', label: '1 yêu cầu chờ chốt', sub: 'Khách đã gửi giờ xem, chờ bạn xác nhận' })]) +
      sec('Tin và yêu cầu', '<span class="hs-gn">2</span>') + UI.rows([R({ icon: 'clipboard', label: '3 tin chờ bạn xem', sub: 'Bot đang giữ, bạn chọn cách xử lý' }), R({ icon: 'link', label: '2 yêu cầu đang tìm căn', sub: 'Phù hợp với căn trong danh mục cho thuê' })]) +
      sec('Danh mục căn', '<span class="hs-gn">2</span>') + UI.rows([R({ icon: 'refresh', label: 'Tin cần làm mới', sub: '4 căn quá 14 ngày' }), R({ icon: 'alert', label: '10 căn thiếu thông tin' })]);
    return head + body;
  };

  var host = document.getElementById('app');
  host.className = 'tn-page tn-page--hub v3-page v3-hub hs-' + variant + (/^(d[0-9a-z_]+|h[0-9])$/.test(variant) ? ' hs-d' + (variant[0] === 'h' ? ' hs-h' : '') : '');
  host.style.paddingTop = TOP + 'px';
  host.innerHTML = '<div class="hs-tg" aria-hidden="true"><span>9:41</span><i></i><i></i></div>' + html[variant]();
  if (variant === 'tv') host.querySelector('.hs-tg i').innerHTML = I.back ? I.back(18) : '';   /* BackButton cua Telegram (nut tron goc tren trai) */

  /* ---- do: chieu cao, so dong, chu mono, nhung gi thay duoc o khung dau 844 ---- */
  window.__measure = function () {
    var H = 844, rects = function (sel) { return Array.prototype.slice.call(host.querySelectorAll(sel)); };
    var tap = rects('a[data-go], a.tn-row, a.v3-cr, a.v3-trow');
    var seen = tap.filter(function (e) { return e.getBoundingClientRect().bottom <= H; });
    var monoWords = [];
    rects('*').forEach(function (e) {
      var own = Array.prototype.filter.call(e.childNodes, function (n) { return n.nodeType === 3 && /[A-Za-zÀ-ỹ]{3,}/.test(n.textContent); }).map(function (n) { return n.textContent.trim(); }).join(' ');
      if (own && /JetBrains/.test(getComputedStyle(e).fontFamily.split(',')[0])) monoWords.push(own);
    });
    var cs = rects('.tn-sec, .hs-today__top, .v3-today, .hs-stats, .hs-next, .hs-grid, .tn-rows, .hs-band').length;
    var kids = Array.prototype.filter.call(host.children, function (e) { return !e.classList.contains('hs-tg'); }), gaps = [];
    for (var k = 1; k < kids.length; k++) gaps.push(Math.round(kids[k].getBoundingClientRect().top - kids[k - 1].getBoundingClientRect().bottom));
    var bd = host.querySelector('.hs-band'), tg = host.querySelectorAll('.hs-stats'), st0 = tg.length ? tg[0].getBoundingClientRect() : null;
    return { band_height_excl_safe: bd ? Math.round(bd.getBoundingClientRect().height - TOP) : null, band_height_incl_safe: bd ? Math.round(bd.getBoundingClientRect().height) : null,
      tiles_top: st0 ? Math.round(st0.top) : null, tiles_bottom: st0 ? Math.round(st0.bottom) : null, block_gaps_px: gaps, content_height: Math.round(host.scrollHeight - TOP), full_height_with_inset: Math.round(host.scrollHeight), taps_total: tap.length, taps_in_first_844: seen.length,
      last_visible: seen.length ? (seen[seen.length - 1].textContent.trim().slice(0, 40)) : '', mono_text: monoWords, first_fold_hidden: tap.length - seen.length, blocks: cs };
  };
  document.fonts.ready.then(function () { window.__ready = true; });
})();
