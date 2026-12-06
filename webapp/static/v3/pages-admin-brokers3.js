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
  var HEAD = ['Môi giới', 'Gói', 'Hoạt động cuối', 'Đăng / tổng', 'Mới 7 ngày', 'Gửi khách', 'Khách', 'Lịch đặt / xem', 'Deal', 'Cảnh báo'];

  function ic(name, size) { return UI.ICON[name] ? UI.ICON[name](size || 16) : ''; }
  function num(v) { return nf.format(Number(v) || 0); }
  function title(h) { return '<h1 class="v3-h1">' + esc(h) + '</h1>'; }
  function shell(inner) { return '<div class="tn-page v3-page v3-adm adm-brokers">' + inner + '</div>'; }

  /* 403 = khong phai admin (khong Thu lai), 401 = het phien (khong Thu lai), con lai = loi mang (Thu lai + role=alert). */
  function failHtml(e) {
    if (e && e.status === 403) return UI.msg('lock', 'Trang này chỉ dành cho quản trị', 'Tài khoản này không có quyền xem màn này.', '', 'alert');
    return U3.loadError('danh sách')(e);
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

  function rowHtml(b) {
    var path = '/admin/brokers/' + encodeURIComponent(b.broker_id);
    return '<a class="adm-brokers__row" href="' + U3.href(path) + '" data-go="' + esc(path) + '">' +
      '<span class="adm-brokers__main">' + UI.avatar(b.name || 'MG', 44) + '<span class="adm-brokers__text">' +
      '<b class="adm-brokers__name">' + esc(b.name || 'Môi giới') + '</b>' +
      '<span class="adm-brokers__line adm-brokers__line--sub">' + esc(ago(b.last_active_at) + ' · ' + (TIER[b.tier] || TIER.free)) + '</span>' +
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
      '<span class="adm-brokers__c adm-brokers__c--n">' + num(b.deals) + '</span>' +
      (b.flags && b.flags.length ? pillsOf(b.flags, 'adm-brokers__flags') : '<span class="adm-brokers__flags adm-brokers__c">—</span>') +
      '<span class="adm-brokers__chev">' + ic('chevron', 18) + '</span></a>';
  }
  function headRow() {
    return '<div class="adm-brokers__th" aria-hidden="true">' + HEAD.map(function (h, i) {
      return '<span class="adm-brokers__c' + (i >= 3 && i <= 8 ? ' adm-brokers__c--n' : '') + '">' + esc(h) + '</span>';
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
    return '<p class="adm-brokers__note">Cột phải: số căn đang đăng. Nhãn «Cần chú ý»: nợ phí, im hơn 7 ngày, bị báo tin sai chưa xử lý' +
      (ready && ready.outside_group ? ', hoặc ngoài nhóm thử nghiệm' : '') + '.</p>';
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
      if (!d.totals || !d.totals.all) return UI.msg('users', 'Chưa có môi giới nào', 'Khi có người mở bot và đăng ký, họ sẽ hiện ở đây cùng số căn và hoạt động.');
      if (!st.items.length) {
        return UI.msg('search', 'Không tìm thấy', st.q ? 'Không có môi giới nào khớp «' + esc(st.q) + '». Thử gõ một phần tên hoặc vài số cuối.' : 'Không có môi giới nào khớp bộ lọc này.');
      }
      return '<div class="adm-brokers__sec">' + num(d.total) + ' môi giới · hoạt động gần nhất trước</div><div class="adm-brokers__card">' + headRow() + st.items.map(rowHtml).join('') + '</div>' +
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
})();
