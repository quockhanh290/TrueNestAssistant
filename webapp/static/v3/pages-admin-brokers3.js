/* TrueNest v3: Quan tri > Danh sach moi gioi (ADMINBROKERS 05/12, chi admin, chi doc), mau ui/mock-admin-brokers-2026-12-05.
 *   /admin/brokers   danh sach: 4 o so lieu, o tim, 4 chip loc, dong kieu chat (>= 900px: bang 10 cot), cuon toi cuoi tai them.
 * Luot 1 chi co danh sach; man chi tiet /admin/brokers/:id lam o luot 2 (dac ta muc 7).
 * Du lieu va quyen do may chu quyet (nguoi khong phai admin nhan 403); chi so dem, khong co ten hay so cua khach.
 * Moi loi goi mang di qua TrueNestAPI (API.adminBrokers). Mau chi qua token (adminbrokers3.css, lop adm-brokers).
 * Bon trang thai + 403: khung xuong, cau rong, loi mang (Thu lai, role=alert), 401, 403. Khong nut day. */
(function () {
  'use strict';
  var App = window.TrueNestApp, API = window.TrueNestAPI, PF = window.TrueNestPlatform, UI = window.TrueNestUI, U3 = window.TrueNestUI3;
  var esc = UI.esc, nf = new Intl.NumberFormat('vi-VN');
  var PAGE = 50;
  var FILTERS = [['all', 'Tất cả', 'all'], ['active', 'Đang hoạt động', 'active_7d'], ['attention', 'Cần chú ý', 'attention'], ['premium', 'Premium', 'premium']];
  var TIER = { premium: 'Premium', trial: 'Dùng thử', free: 'Miễn phí' };
  var TONE = { urgent: 'urgent', soon: 'soon', muted: 'muted' };
  var HEAD = ['Môi giới', 'Gói', 'Hoạt động cuối', 'Đăng / tổng', 'Mới 7 ngày', 'Gửi khách', 'Khách', 'Lịch đặt / xem', 'Trễ · khách riêng', 'Trễ · khách TrueNest', 'Deal', 'Cảnh báo'];   /* BOOKALL 08/12 (B08): xác nhận trễ = sau 2 giờ thức, 30 ngày */

  function ic(name, size) { return UI.ICON[name] ? UI.ICON[name](size || 16) : ''; }
  function num(v) { return nf.format(Number(v) || 0); }
  function title(h) { return '<h1 class="v3-h1">' + esc(h) + '</h1>'; }
  function shell(inner) { return '<div class="tn-page v3-page v3-adm adm-brokers">' + inner + '</div>'; }

  /* 403 = khong phai admin (khong Thu lai), 401 = het phien (khong Thu lai), con lai = loi mang (Thu lai + role=alert). */
  function failHtml(e, what) {
    if (e && e.status === 403) return UI.msg('lock', 'Trang này chỉ dành cho quản trị', 'Tài khoản này không có quyền xem màn hình này.', '', 'alert');
    return U3.loadError(typeof what === 'string' ? what : 'danh sách')(e);
  }

  function ago(ts) {
    var h = Math.max(0, (Date.now() / 1000 - Number(ts || 0)) / 3600);
    if (h < 1) return Math.max(1, Math.round(h * 60)) + ' phút trước';
    if (h < 24) return Math.round(h) + ' giờ trước';
    return Math.floor(h / 24) + ' ngày trước';
  }
  function pill(f) { return '<span class="adm-brokers__pill adm-brokers__pill--' + (TONE[f.tone] || 'muted') + '">' + esc(f.label_vi) + '</span>'; }
  function pillsOf(flags, cls) {
    if (!flags || !flags.length) return '';
    return '<span class="' + cls + '">' + flags.slice(0, 2).map(pill).join('') +
      (flags.length > 2 ? '<span class="adm-brokers__pill">+' + (flags.length - 2) + '</span>' : '') + '</span>';
  }
  function tierCell(b) {
    var t = TIER[b.tier] || TIER.free;
    if (b.tier === 'premium' && b.tier_expires_at) {
      var d = new Date((Number(b.tier_expires_at) + 7 * 3600) * 1000), p = function (n) { return (n < 10 ? '0' : '') + n; };
      return '<span class="adm-brokers__pill adm-brokers__pill--open">Premium</span> <small>' + p(d.getUTCDate()) + '/' + p(d.getUTCMonth() + 1) + '</small>';
    }
    return b.tier === 'trial' ? '<span class="adm-brokers__pill adm-brokers__pill--soon">' + esc(t) + '</span>' : esc(t);
  }

  /* BOOKALL 08/12 (B08): x / y = x buổi xác nhận trễ (hơn 2 giờ thức sau khi khách đặt) trên y buổi đã xác nhận trong 30 ngày;
   * đỏ khi tỉ lệ trễ >= 30% (máy chủ báo share_hot / renter_hot). Không có buổi nào: gạch ngang. */
  function lateCell(late, key) {
    var n = late ? Number(late[key + '_total']) || 0 : 0;
    if (!n) return '<span class="adm-brokers__c adm-brokers__c--n">—</span>';
    return '<span class="adm-brokers__c adm-brokers__c--n' + (late[key + '_hot'] ? ' adm-brokers__c--hot' : '') + '">' + num(late[key + '_late']) + ' <small>/ ' + num(n) + '</small></span>';
  }
  function rowHtml(b) {
    var path = '/admin/brokers/' + encodeURIComponent(b.broker_id);
    return '<a class="adm-brokers__row" href="' + U3.href(path) + '" data-go="' + esc(path) + '">' +
      '<span class="adm-brokers__main">' + UI.avatar(b.name || 'MG', 44) + '<span class="adm-brokers__text">' +
      '<b class="adm-brokers__name">' + esc(b.name || 'Môi giới') + '</b>' +
      '<span class="adm-brokers__line adm-brokers__line--sub">' + esc(ago(b.last_active_at) + ' · ' + (TIER[b.tier] || TIER.free)) + '</span>' +
      '<span class="adm-brokers__line adm-brokers__line--wsub">' + esc(ago(b.last_active_at)) + '<span class="adm-brokers__tr">' + esc(TIER[b.tier] || TIER.free) + '</span></span>' +
      '<span class="adm-brokers__line adm-brokers__line--tel">' + esc(b.phone || '') + '</span>' +
      pillsOf(b.flags, 'adm-brokers__pills') + '</span></span>' +
      '<span class="adm-brokers__open"><b>' + num(b.listings_open) + '</b><small>đang đăng</small></span>' +
      '<span class="adm-brokers__c">' + tierCell(b) + '</span>' +
      '<span class="adm-brokers__c">' + esc(ago(b.last_active_at)) + '</span>' +
      '<span class="adm-brokers__c adm-brokers__c--n">' + num(b.listings_open) + ' <small>/ ' + num(b.listings_total) + '</small></span>' +
      '<span class="adm-brokers__c adm-brokers__c--n">' + num(b.listings_new_7d) + '</span>' +
      '<span class="adm-brokers__c adm-brokers__c--n">' + num(b.sends_30d) + '</span>' +
      '<span class="adm-brokers__c adm-brokers__c--n">' + num(b.clients) + '</span>' +
      '<span class="adm-brokers__c adm-brokers__c--n">' + num(b.viewings_booked_30d) + ' <small>/ ' + num(b.viewings_done_30d) + '</small></span>' +
      lateCell(b.late, 'share') + lateCell(b.late, 'renter') +
      '<span class="adm-brokers__c adm-brokers__c--n">' + num(b.deals) + '</span>' +
      (b.flags && b.flags.length ? pillsOf(b.flags, 'adm-brokers__flags') : '<span class="adm-brokers__flags adm-brokers__c">—</span>') +
      '<span class="adm-brokers__chev">' + ic('chevron', 18) + '</span></a>';
  }
  function headRow() {
    return '<div class="adm-brokers__th" aria-hidden="true">' + HEAD.map(function (h, i) {
      return '<span class="adm-brokers__c' + (i >= 3 && i <= 10 ? ' adm-brokers__c--n' : '') + '">' + esc(h) + '</span>';
    }).join('') + '<span></span></div>';
  }
  function tile(label, icon, value, sub, hot) {
    return '<div class="adm-brokers__tile' + (hot ? ' adm-brokers__tile--hot' : '') + '"><span class="adm-brokers__tile-h">' + ic(icon, 16) + '<span>' + esc(label) + '</span></span>' +
      '<span class="adm-brokers__tile-n">' + num(value) + '</span><span class="adm-brokers__tile-s">' + esc(sub) + '</span></div>';
  }
  function tilesHtml(t) {
    var pct = t.all > 0 ? Math.round(t.active_7d / t.all * 100) + '% tổng' : '—';
    return '<div class="adm-brokers__tiles" data-b-tiles>' + tile('Tổng môi giới', 'users', t.all, 'đã đăng ký') +
      tile('Hoạt động 7 ngày', 'chart', t.active_7d, pct) +
      tile('Premium', 'crown', t.premium, (t.premium_soon || 0) + ' sắp hết hạn · ' + (t.trial || 0) + ' dùng thử') +
      tile('Cần chú ý', 'alert', t.attention, 'có ít nhất 1 nhãn cảnh báo', true) + '</div>';
  }
  function chipsHtml(t, cur) {
    return '<div class="adm-brokers__chips" data-b-chips role="group">' + FILTERS.map(function (f) {
      return '<button type="button" class="adm-brokers__chip" data-filter="' + f[0] + '" aria-pressed="' + (f[0] === cur) + '">' + esc(f[1]) + ' <b>' + num(t[f[2]]) + '</b></button>';
    }).join('') + '</div>';
  }
  function searchHtml(q) {
    return '<label class="adm-brokers__search">' + ic('search', 20) + '<input type="search" data-brokers-q value="' + esc(q) + '" placeholder="Tìm theo tên hoặc số điện thoại" autocomplete="off" aria-label="Tìm môi giới"></label>';
  }
  function noteHtml(ready) {
    return '<p class="adm-brokers__note">Cột phải: số căn đang đăng. Nhãn «Cần chú ý»: nợ phí quá hạn, không hoạt động quá số ngày đã đặt, có tin bị báo sai chưa xử lý, bỏ lỡ khách TrueNest, chưa ghi nhận giao dịch, lịch xem quá giờ chưa ghi kết quả, điểm đánh giá của khách thấp, hoặc Premium sắp hết hạn.' +
      (ready && ready.outside_group ? ' Nhãn «Ngoài nhóm» cho biết môi giới đã rời nhóm thử nghiệm.' : '') + '</p>';
  }

  var SK_ROWS = '';
  (function () { for (var i = 0; i < 6; i++) SK_ROWS += '<div class="adm-brokers__skel">' + UI.sb('44px', 44, 'border-radius:50%;flex:none') + '<span style="flex:1">' + UI.sb((50 + (i * 13) % 30) + '%', 14) + UI.sb((70 - (i * 9) % 25) + '%', 10, 'margin-top:8px') + '</span>' + UI.sb('36px', 22) + '</div>'; })();
  var SKELETON = UI.skWrap('<div class="adm-brokers__tiles">' + [0, 1, 2, 3].map(function () { return '<div class="adm-brokers__tile">' + UI.sb('60%', 12) + UI.sb('40%', 28, 'margin-top:8px') + '</div>'; }).join('') + '</div><div class="adm-brokers__card" style="margin-top:12px">' + SK_ROWS + '</div>');

  App.route('/admin/brokers', 'Môi giới', function (ctx) {
    var st = { filter: 'all', q: '', data: null, items: [], busy: false, seq: 0 };
    ctx.el.innerHTML = shell(title('Môi giới') + '<div data-b-root></div>');
    var box = ctx.el.querySelector('[data-b-root]');

    function params(offset) {
      var o = { limit: PAGE };
      if (st.filter !== 'all') o.filter = st.filter;
      if (st.q) o.q = st.q;
      if (offset) o.offset = offset;
      return o;
    }
    function listBlock() {
      var d = st.data;
      if (!d.totals || !d.totals.all) return UI.msg('users', 'Chưa có môi giới nào', 'Khi có môi giới mở bot và đăng ký, hồ sơ sẽ hiển thị tại đây cùng số căn và thông tin hoạt động.');
      if (!st.items.length) {
        return UI.msg('search', 'Không tìm thấy', st.q ? 'Không có môi giới nào phù hợp với «' + esc(st.q) + '». Thử nhập một phần tên hoặc vài số cuối.' : 'Không có môi giới nào phù hợp với bộ lọc này.');
      }
      return '<div class="adm-brokers__sec">' + num(d.total) + ' môi giới · hoạt động gần nhất lên trước</div><div class="adm-brokers__card">' + headRow() + st.items.map(rowHtml).join('') + '</div>' +
        (st.items.length < d.total ? '<div class="adm-brokers__more" data-b-more></div>' : '') + noteHtml(d.flags_ready);
    }
    function full(d) {
      st.data = d; st.items = d.items || [];
      if (!d.totals || !d.totals.all) return listBlock();
      var sub = '<p class="adm-brokers__sub">' + num(d.totals.all) + ' môi giới đã đăng ký</p>';
      return sub + tilesHtml(d.totals) + '<div class="adm-brokers__toolbar">' + searchHtml(st.q) + chipsHtml(d.totals, st.filter) + '</div><div data-b-list>' + listBlock() + '</div>';
    }
    var h = UI.load(box, function () { st.items = []; return API.adminBrokers(params(0)); }, full, {
      what: 'danh sách', skeleton: SKELETON, errorHtml: failHtml, onData: function () { watchMore(); }
    });

    function paintList() {
      var el = box.querySelector('[data-b-list]');
      if (el) el.innerHTML = listBlock();
      var chips = box.querySelector('[data-b-chips]');
      if (chips) Array.prototype.forEach.call(chips.querySelectorAll('[data-filter]'), function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-filter') === st.filter)); });
      watchMore();
    }
    /* Doi bo loc / o tim: chi thay khoi danh sach, giu nguyen o go chu. Loi thi bao bang toast. */
    function refresh() {
      var my = ++st.seq;
      API.adminBrokers(params(0)).then(function (d) {
        if (my !== st.seq) return;
        st.data = d; st.items = d.items || []; paintList();
      }, function (e) { if (my === st.seq) UI.toast(UI.errorText(e)); });
    }
    function more() {
      if (st.busy || !st.data || st.items.length >= st.data.total) return;
      st.busy = true;
      var my = st.seq, at = st.items.length;
      API.adminBrokers(params(at)).then(function (d) {
        st.busy = false;
        if (my !== st.seq || st.items.length !== at) return;
        st.items = st.items.concat(d.items || []); paintList();
      }, function (e) { st.busy = false; UI.toast(UI.errorText(e)); });
    }
    var io = typeof window.IntersectionObserver === 'function' ? new window.IntersectionObserver(function (es) {
      if (es.some(function (x) { return x.isIntersecting; })) more();
    }, { rootMargin: '300px' }) : null;
    function watchMore() {
      var s = box.querySelector('[data-b-more]');
      if (io && s) io.observe(s);
    }

    var timer = null;
    box.addEventListener('input', function (ev) {
      var inp = ev.target.closest && ev.target.closest('[data-brokers-q]');
      if (!inp) return;
      clearTimeout(timer);
      timer = setTimeout(function () { var v = inp.value.trim(); if (v !== st.q) { st.q = v; refresh(); } }, 300);
    });
    box.addEventListener('click', function (ev) {
      var c = ev.target.closest && ev.target.closest('[data-filter]');
      if (!c) return;
      var f = c.getAttribute('data-filter');
      if (f === st.filter) return;
      PF.haptic.select(); st.filter = f; paintChipsNow(); refresh();
    });
    function paintChipsNow() {
      var chips = box.querySelector('[data-b-chips]');
      if (chips) Array.prototype.forEach.call(chips.querySelectorAll('[data-filter]'), function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-filter') === st.filter)); });
    }
    return { buttons: function () { return {}; } };
  });

  /* =====================================================================================================
   * /admin/brokers/:id: chi tiet mot moi gioi (luot 2). Hai khoi tai rieng: so lieu (API.adminBroker) va bieu do
   * (API.adminBrokerChart); bieu do loi thi chi mat khoi bieu do. «Can/Khach cua moi gioi» chua co man nen khong hien.
   * ===================================================================================================== */
  var CHANNEL = { telegram: 'Telegram', zalo: 'Zalo', whatsapp: 'WhatsApp' };
  function p2(n) { return (n < 10 ? '0' : '') + n; }
  function vnDate(ts) { var d = new Date((Number(ts) + 7 * 3600) * 1000); return { d: p2(d.getUTCDate()), m: p2(d.getUTCMonth() + 1), y: d.getUTCFullYear() }; }
  function dmy(ts) { var v = vnDate(ts); return v.d + '/' + v.m + '/' + v.y; }
  function dmOf(iso) { var m = /^\d{4}-(\d{2})-(\d{2})/.exec(String(iso || '')); return m ? Number(m[2]) + '/' + Number(m[1]) : ''; }
  function lateTile(late) {
    if (!late || (!late.share_total && !late.renter_total)) return dtile('Xác nhận trễ', 'clock', '—', 'chưa có buổi xem nào trong 30 ngày');
    return dtile('Xác nhận trễ', 'clock', num(late.share_late) + ' <small>/ ' + num(late.share_total) + ' khách riêng</small>',
      num(late.renter_late) + ' / ' + num(late.renter_total) + ' khách TrueNest · 30 ngày', late.share_hot || late.renter_hot ? 'hot' : '');
  }
  function dtile(label, icon, value, sub, mod) {
    return '<div class="adm-brokers__tile' + (mod ? ' adm-brokers__tile--' + mod : '') + '"><span class="adm-brokers__tile-h">' + ic(icon, 16) + '<span>' + esc(label) + '</span></span>' +
      '<span class="adm-brokers__tile-n">' + value + '</span><span class="adm-brokers__tile-s">' + esc(sub) + '</span></div>';
  }
  function money(vnd) { return String(Math.round(Number(vnd || 0) / 1e5) / 10).replace('.', ','); }
  function nav(path, icon, label, sub, val) {
    return '<a class="adm-brokers__nav" href="' + U3.href(path) + '" data-go="' + esc(path) + '"><span class="adm-brokers__nav-i">' + ic(icon, 20) + '</span><span class="adm-brokers__nav-t"><b>' + esc(label) + '</b><span>' + esc(sub) + '</span></span>' +
      (val ? '<span class="adm-brokers__nav-v">' + esc(val) + '</span>' : '') + '<span class="adm-brokers__chev">' + ic('chevron', 18) + '</span></a>';
  }
  function detailHtml(data) {
    var b = data.broker, flags = data.flags || [], warn = flags.filter(function (f) { return f.tone !== 'muted'; });
    var days = Math.max(0, Math.floor((Date.now() / 1000 - Number(b.joined_at || 0)) / 86400));
    var tierText = b.tier === 'premium' ? 'Premium' + (b.tier_expires_at ? ' đến ' + vnDate(b.tier_expires_at).d + '/' + vnDate(b.tier_expires_at).m : '') : (TIER[b.tier] || TIER.free);
    var tierCls = b.tier === 'premium' ? 'open' : b.tier === 'trial' ? 'soon' : 'muted';
    var pills = '<span class="adm-brokers__pill adm-brokers__pill--lg adm-brokers__pill--' + tierCls + '">' + esc(tierText) + '</span>';
    if (b.group === 'in' || b.group === 'out') {
      pills += '<span class="adm-brokers__pill adm-brokers__pill--lg adm-brokers__pill--' + (b.group === 'in' ? 'open' : 'muted') + '">' + (b.group === 'in' ? 'Trong nhóm thử nghiệm' : 'Ngoài nhóm thử nghiệm') + '</span>';
    }
    var head = '<div class="adm-brokers__hd adm-brokers__o1">' + UI.avatar(b.name || 'MG', 56) + '<span><b>' + esc(b.name || 'Môi giới') + '</b>' +
      (b.username ? '<span>@' + esc(b.username) + '</span>' : '') + '<span>Tham gia ' + esc(dmy(b.joined_at)) + ' · ' + days + ' ngày</span></span></div>' +
      '<div class="adm-brokers__pillrow adm-brokers__o2">' + pills + '</div>';
    var alert = warn.length ? '<div class="adm-brokers__alert adm-brokers__o3">' + ic('alert', 20) + '<div><b>Cần chú ý:</b> ' + warn.map(function (f) { return esc(f.label_vi); }).join(' · ') + '</div></div>' : '';
    var chans = (b.channels || ['telegram']).map(function (c) { return CHANNEL[c] || c; }).join(' · ');
    var kv = '<div class="adm-brokers__card adm-brokers__o4">' +
      '<div class="adm-brokers__kv">' + ic('phone', 18) + '<span>Điện thoại</span><b>' + esc(b.phone || '—') + '</b></div>' +
      '<div class="adm-brokers__kv">' + ic('messageCircle', 18) + '<span>Kênh sử dụng</span><b>' + esc(chans) + '</b></div>' +
      '<div class="adm-brokers__kv">' + ic('clock', 18) + '<span>Hoạt động gần nhất</span><b>' + esc(ago(b.last_active_at)) + '</b></div></div>';
    var debt = b.debt || {}, rate = b.rating || {};
    var tiles = '<div class="adm-brokers__o5"><div class="adm-brokers__sec">Số liệu</div><div class="adm-brokers__tiles adm-brokers__tiles--d">' +
      dtile('Căn đang đăng', 'home', num(b.listings_open), 'trên tổng ' + num(b.listings_total) + ' căn') +
      dtile('Căn mới 7 ngày', 'plus', num(b.listings_new_7d), num(b.listings_new_30d) + ' căn trong 30 ngày') +
      dtile('Gửi khách', 'send', num(b.sends_30d), 'lần gửi trong 30 ngày') +
      dtile('Khách', 'user', num(b.clients), 'đang theo dõi') +
      dtile('Lịch xem', 'calendar', num(b.viewings_booked_30d) + ' <small>đã đặt</small>', num(b.viewings_done_30d) + ' đã xem · 30 ngày') +
      lateTile(data.late) +
      dtile('Deal đã chốt', 'check', num(b.deals), 'từ khi tham gia', b.deals ? 'ok' : '') +
      dtile('Nợ phí', 'circleDollar', debt.total_vnd ? money(debt.total_vnd) + ' <small>tr</small>' : '0', debt.total_vnd ? 'chưa thanh toán' : 'không nợ', debt.total_vnd ? 'hot' : '') +
      dtile('Bị báo tin sai', 'flag' in UI.ICON ? 'flag' : 'alert', num(b.reports_open), b.reports_open ? 'chưa xử lý' : 'không có', b.reports_open ? 'hot' : '') + '</div></div>';
    var links = data.links || {};
    var navs = '<div class="adm-brokers__o7"><div class="adm-brokers__sec">Xem tiếp</div><div class="adm-brokers__card">' +
      nav(links.timeline || '/admin/timeline/broker/' + b.broker_id, 'clock', 'Dòng thời gian', 'Các cặp khách và môi giới này', '') +
      nav(links.reviews || '/admin/reviews/' + b.broker_id, 'star' in UI.ICON ? 'star' : 'users', 'Đánh giá', rate.n ? num(rate.n) + ' lượt khách đánh giá' : 'Chưa có lượt đánh giá nào',
        rate.avg != null ? String(Number(rate.avg).toFixed(1)).replace('.', ',') + ' ★' : '—') + '</div></div>';
    return '<div class="adm-brokers__cols"><div class="adm-brokers__l">' + head + alert + kv + navs + '</div><div class="adm-brokers__r">' + tiles +
      '<div class="adm-brokers__o6" data-b-charts></div></div></div>';
  }
  var CHARTS = [['new_listings', 'Căn mới', '--acc-blue', 'Căn mới 30 ngày'], ['sends', 'Gửi khách', '--acc-orange', 'Gửi khách 30 ngày'], ['viewings_booked', 'Lịch xem đặt', '--acc-green', 'Lịch xem 30 ngày']];
  function chartsHtml(c) {
    var dates = c.dates || [], first = dmOf(dates[0]), mid = dmOf(dates[Math.floor(dates.length / 2)]), last = dmOf(dates[dates.length - 1]);
    return '<div class="adm-brokers__sec">30 ngày gần nhất (' + esc(first) + ' – ' + esc(last) + ')</div><div class="adm-brokers__charts">' + CHARTS.map(function (k) {
      var arr = (c.series && c.series[k[0]]) || [], max = Math.max.apply(null, arr.concat([1])), total = arr.reduce(function (x, y) { return x + y; }, 0);
      return '<div class="adm-brokers__card adm-brokers__chart"><div class="adm-brokers__chart-h"><span>' + esc(k[1]) + '</span><b>' + num(total) + '</b></div>' +
        '<div class="adm-brokers__bars" role="img" aria-label="' + esc(k[3]) + '">' + arr.map(function (v, i) {
          return '<i data-bar class="' + (v === 0 ? 'z ' : '') + (i >= arr.length - 7 ? 'w' : '') + '" style="--c:var(' + k[2] + ');height:' + Math.max(4, Math.round(v / max * 100)) + '%"></i>';
        }).join('') + '</div><div class="adm-brokers__axis"><span>' + esc(first) + '</span><span>' + esc(mid) + '</span><span>' + esc(last) + '</span></div></div>';
    }).join('') + '</div><p class="adm-brokers__note">Cột đậm: 7 ngày gần nhất.</p>';
  }
  var SK_DETAIL = UI.skWrap('<div style="display:flex;gap:14px;align-items:center;margin:8px 4px">' + UI.sb('56px', 56, 'border-radius:50%;flex:none') + '<span style="flex:1">' + UI.sb('60%', 18) + UI.sb('40%', 12, 'margin-top:8px') + '</span></div><div class="adm-brokers__tiles" style="margin-top:12px">' + [0, 1, 2, 3].map(function () { return '<div class="adm-brokers__tile">' + UI.sb('60%', 12) + UI.sb('40%', 28, 'margin-top:8px') + '</div>'; }).join('') + '</div>');
  App.route('/admin/brokers/:id', function (data) { return data || 'Môi giới'; }, function (ctx) {
    ctx.el.innerHTML = shell('<div data-b-one></div>');
    var id = ctx.params.id;
    UI.load(ctx.el.querySelector('[data-b-one]'), function () { return API.adminBroker(id); }, function (data) {
      if (ctx.setTitle && data.broker && data.broker.name) ctx.setTitle(data.broker.name);
      return '<h1 class="sr-only">' + esc((data.broker && data.broker.name) || 'Môi giới') + '</h1>' + detailHtml(data);
    }, {
      what: 'môi giới', skeleton: SK_DETAIL, errorHtml: function (e) { return failHtml(e, 'môi giới'); },
      onData: function () {
        var box = ctx.el.querySelector('[data-b-charts]');
        if (!box) return;
        UI.load(box, function () { return API.adminBrokerChart(id); }, chartsHtml, { what: 'biểu đồ', skeleton: UI.skWrap('<div class="adm-brokers__card" style="height:96px"></div>'), errorHtml: function () { return ''; } });
      }
    });
    return { buttons: function () { return {}; } };
  });})();
