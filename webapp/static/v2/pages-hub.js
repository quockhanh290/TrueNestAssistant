/* TrueNest v2 hub: one-screen điều hướng; Dashboard giữ phần số liệu phong phú. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, esc = UI.esc;
  var TIER = { free: 'Miễn phí', pro: 'Pro', max: 'Max' };

  function greeting(p, today) {
    var words = String(p.name || '').trim().split(/\s+/), first = words[words.length - 1] || '';
    var sub = [today.date ? UI.fmtDay(today.date) : '', p.tier ? 'Gói ' + (TIER[p.tier] || p.tier) : ''].filter(Boolean).join(' · ');
    return '<div class="tn-greet">' + UI.avatar(p.name || 'TrueNest', 46) + '<div class="tn-greet__t"><b>' + (first ? 'Chào ' + esc(first) : 'Xin chào') + '</b><div class="tn-hint">' + esc(sub || ' ') + '</div></div></div>';
  }
  function todayRows(d) {
    var rows = [], vs = (d.viewings || []).filter(function (v) { return v.status !== 'cancelled'; });
    vs.slice(0, 3).forEach(function (v) {
      rows.push(UI.row({ to: v.client_id ? '/clients/' + encodeURIComponent(v.client_id) : '/viewings', icon: 'calendar', label: v.client_name || 'Buổi xem', sub: [v.time || '', v.listing_title || ''].filter(Boolean).join(' · ') }));
    });
    var stale = d.stale_listings || {};
    if (rows.length < 3 && Number(stale.count)) rows.push(UI.row({ to: '/listings', icon: 'refresh', label: 'Tin cần làm mới', sub: stale.count + ' căn quá ' + (stale.window_days || 14) + ' ngày' }));
    var f = (d.followups || [])[0];
    if (rows.length < 3 && f) rows.push(UI.row({ to: '/clients/' + encodeURIComponent(f.id), icon: 'users', label: f.name || 'Khách cần theo dõi', sub: UI.cleanLabel(f.summary) || (f.days_since_update != null ? f.days_since_update + ' ngày chưa cập nhật' : '') }));
    if (!rows.length) return '<div class="tn-rows">' + UI.note('calendar', 'Hôm nay chưa có việc cần xử lý.') + '</div>';
    rows.push(UI.row({ to: '/dashboard', icon: 'chart', action: true, label: 'Xem tất cả' }));
    return UI.rows(rows);
  }
  function navRows(d) {
    var c = d.counts || {}, n = function (v, one) { return Number(v) ? Number(v) + ' ' + one : ''; };
    return UI.rows([
      UI.navRow({ to: '/dashboard', icon: 'chart', label: 'Dashboard', sub: n(c.viewings_upcoming, 'lịch sắp tới') }),
      UI.navRow({ to: '/listings', icon: 'building', label: 'Quản lý căn', sub: n(c.listings, 'căn') }),
      UI.navRow({ to: '/clients', icon: 'users', label: 'Quản lý khách', sub: n(c.clients, 'khách') }),
      UI.navRow({ to: '/profile', icon: 'user', label: 'Hồ sơ' }),
      UI.navRow({ to: '/settings', icon: 'settings', label: 'Cài đặt' })
    ]);
  }
  function dashboardToday(d) {
    var vs = (d.viewings || []).filter(function (v) { return v.status !== 'cancelled'; });
    if (!vs.length) return UI.sec('Hôm nay') + '<div class="tn-card">' + UI.note('calendar', 'Hôm nay chưa có buổi xem nào.') + '</div>';
    return UI.sec('Hôm nay') + UI.rows(vs.map(function (v) { return UI.row({ to: v.client_id ? '/clients/' + encodeURIComponent(v.client_id) : '/viewings', icon: 'calendar', label: v.client_name || 'Buổi xem', sub: [v.time || '', v.listing_title || ''].filter(Boolean).join(' · ') }); }));
  }
  function overview(d) {
    var c = d.status_counts || {}, total = Object.keys(c).reduce(function (a, k) { return a + (Number(c[k]) || 0); }, 0);
    var segs = [{ key: 'open', v: (Number(c.submitted) || 0) + (Number(c.uncertain) || 0) + (Number(c.active) || 0), label: 'Còn trống' }, { key: 'soon', v: (Number(c.negotiating) || 0) + (Number(c.deposited) || 0), label: 'Đang chốt' }, { key: 'rented', v: Number(c.rented) || 0, label: 'Đã thuê' }].filter(function (s) { return s.v; });
    var h = UI.sec('Tổng quan');
    if (!total) return h + '<div class="tn-card">' + UI.note('building', 'Chưa có căn nào để thống kê.') + '</div>';
    return h + '<div class="tn-card tn-chart tn-chart--row">' + UI.donut({ segs: segs, center: total, centerLabel: 'căn', aria: total + ' căn' }) + UI.legend(segs) + '</div>';
  }
  function stats(d) {
    var c = d.counts || {}, stale = d.stale_listings || {}, fu = d.followups || [];
    var ms = d.month_summary || {};
    return '<div class="tn-tiles">' + UI.statTile({ to: '/viewings', icon: 'calendar', acc: 'purple', label: 'Lịch xem', value: Number(c.viewings_upcoming) || 0, hint: 'sắp tới' }) + UI.statTile({ to: '/listings', icon: 'refresh', acc: 'teal', label: 'Tin cũ', value: Number(stale.count) || 0, hint: 'cần làm mới' }) + UI.statTile({ to: '/clients', icon: 'users', acc: 'orange', label: 'Theo dõi', value: fu.length, hint: 'khách' }) + '</div>' + UI.sec('Hoa hồng tháng này') + UI.rows([UI.row({ to: '/deals', icon: 'card', label: 'Hoa hồng', val: UI.fmtMoney(ms.total_commission_vnd || 0), sub: 'mọi giao dịch ghi nhận' })]);
  }
  App.route('/', '', function (ctx) {
    var el = ctx.el;
    el.innerHTML = '<div class="tn-page tn-page--hub"><h1 class="sr-only">TrueNest</h1><div data-greet></div><div data-today></div><div data-nav></div></div>';
    var greet = el.querySelector('[data-greet]'), today = el.querySelector('[data-today]'), nav = el.querySelector('[data-nav]');
    greet.innerHTML = '<div class="tn-greet" role="status" aria-label="Đang tải">' + UI.sb('46px', 46, 'border-radius:50%') + UI.sb('55%', 18) + '</div>';
    today.innerHTML = UI.sec('Hôm nay') + UI.skWrap(UI.skRows(3, 'tile'));
    nav.innerHTML = UI.sec('Điều hướng') + UI.skWrap(UI.skRows(5, 'tile'));
    Promise.all([API.profile(), API.today()]).then(function (r) { greet.innerHTML = greeting(r[0], r[1]); today.innerHTML = UI.sec('Hôm nay') + todayRows(r[1]); nav.innerHTML = UI.sec('Điều hướng') + navRows(r[1]); }, function (e) { today.innerHTML = UI.sec('Hôm nay') + UI.blockError(e); nav.innerHTML = UI.sec('Điều hướng') + UI.rows([UI.navRow({ to: '/dashboard', icon: 'chart', label: 'Dashboard' }), UI.navRow({ to: '/listings', icon: 'building', label: 'Quản lý căn' }), UI.navRow({ to: '/clients', icon: 'users', label: 'Quản lý khách' }), UI.navRow({ to: '/profile', icon: 'user', label: 'Hồ sơ' }), UI.navRow({ to: '/settings', icon: 'settings', label: 'Cài đặt' })]); });
    return { buttons: function () { return {}; } };
  });
  App.route('/dashboard', 'Dashboard', function (ctx) {
    var el = ctx.el; el.innerHTML = UI.tnPage('Dashboard', '<div data-body style="padding-top:12px"></div>'); var body = el.querySelector('[data-body]');
    UI.load(body, function () { return Promise.all([API.today(), API.viewings()]); }, function (r) { var d = r[0], viewings = r[1]; return dashboardToday(d) + stats(d) + overview(d) + '<div style="margin-top:10px">' + UI.weekBars(viewings.viewings || viewings) + '</div>'; }, { what: 'dashboard', skeleton: UI.skWrap(UI.skTiles(3) + UI.skCard(80)), empty: UI.emptyState('chart', 'Chưa có dữ liệu', 'Dữ liệu sẽ hiện khi bạn có căn hoặc lịch xem.') });
    return { buttons: function () { return {}; } };
  });
})();
