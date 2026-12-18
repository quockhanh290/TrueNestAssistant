/* TrueNest v2 hub: one-screen điều hướng; Dashboard giữ phần số liệu phong phú. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, esc = UI.esc;
  var TIER = { free: 'Miễn phí', premium: 'Premium' };

  function compactDay(iso) {
    var day = UI.fmtDay(iso);
    return day.replace(/^Chủ nhật/, 'CN').replace(/^Thứ Hai/, 'T2').replace(/^Thứ Ba/, 'T3')
      .replace(/^Thứ Tư/, 'T4').replace(/^Thứ Năm/, 'T5').replace(/^Thứ Sáu/, 'T6').replace(/^Thứ Bảy/, 'T7');
  }
  function visibleToday(d) {
    var open = {};
    (d.open_clients || []).forEach(function (c) { open[String(c.id)] = true; });
    return (d.today_items || []).filter(function (item) {
      var match = /^\/clients\/([^/?]+)/.exec(String(item.target || ''));
      return !(match && open[decodeURIComponent(match[1])]);
    });
  }

  function greeting(p, today) {
    var words = String(p.name || '').trim().split(/\s+/), first = String(p.first_name || today.first_name || '').trim() || words[words.length - 1] || '';
    var sub = [today.date ? UI.fmtDay(today.date) : '', p.tier ? 'Gói ' + (TIER[p.tier] || p.tier) : ''].filter(Boolean).join(' · ');
    return '<div class="tn-greet">' + UI.avatar(p.name || 'TrueNest', 46) + '<div class="tn-greet__t"><b>' + (first ? 'Chào ' + esc(first) : 'Xin chào') + '</b><div class="tn-hint">' + esc(sub || ' ') + '</div></div></div>';
  }
  function todayRows(d) {
    var icons = { viewing: 'calendar', stale: 'refresh', followup: 'users', missing_info: 'alert', canxem: 'clipboard', xbroker: 'link' };
    var rows = visibleToday(d).slice(0, 3).map(function (item) { // display-only
      var time = item.kind === 'viewing' && item.time ? { t: item.time, s: '' } : null;
      return UI.row({ to: item.target || '/dashboard', time: time, icon: time ? '' : (icons[item.kind] || 'calendar'), label: item.label || '', sub: item.sub || '' });
    });
    if (!rows.length) return !Number((d.counts || {}).listings) /* listings/new */
      ? UI.emptyState('building', 'Hôm nay chưa có việc cần xử lý.', 'Thêm căn đầu tiên để bắt đầu quản lý danh sách căn.', '<a class="tn-btn" href="/v2/listings/new" data-go="/listings/new">Thêm căn đầu tiên</a>')
      : '<div class="tn-rows">' + UI.note('calendar', 'Hôm nay chưa có việc cần xử lý.') + '</div>';
    return UI.rows(rows);
  }
  function clientRows(d) {
    return '<div class="tn-grp">' + (d.open_clients || []).slice(0, 3).map(function (c) { // display-only
      var days = Number(c.days_since_update) || 0, to = '/clients/' + String(c.id) + '/matches';
      return '<a class="tn-cr" style="--sep:70px" href="/v2' + to + '" data-go="' + to + '">' + UI.avatar(c.name || 'Khách', 40) + '<span class="tn-cr__b"><span class="tn-ln tn-ln1"><span>' + esc(c.name || 'Khách') + '</span><span class="' + (c.needs_callback ? 'tn-late' : '') + '">' + days + ' ngày</span></span><span class="tn-ln tn-ln2"><span class="tn-ell">' + esc(c.summary || '') + '</span>' + (Number(c.match_count) > 0 ? '<span class="tn-bd">' + Number(c.match_count) + ' căn phù hợp</span>' : '') + '</span></span><span class="tn-row__chev">' + UI.ICON.chevron(16) + '</span></a>';
    }).join('') + '</div>';
  }
  function navRows(d, p) {
    var c = d.counts || {}, positive = function (v) { return Number(v) > 0 ? String(Number(v)) : ''; };
    return UI.rows([
      UI.navRow({ to: '/dashboard', icon: 'chart', label: 'Dashboard' }),
      UI.navRow({ to: '/listings', icon: 'building', label: 'Quản lý căn', val: positive(c.listings) }),
      UI.navRow({ to: '/clients', icon: 'users', label: 'Quản lý khách', val: positive(c.clients) }),
      UI.navRow({ to: '/profile', icon: 'user', label: 'Hồ sơ', val: p && p.tier ? (TIER[p.tier] || p.tier) : '' }),
      UI.navRow({ to: '/settings', icon: 'settingsHub', label: 'Cài đặt' })
    ]);
  }
  function dashboardToday(d) {
    var vs = (d.viewings || []).filter(function (v) { return v.status !== 'cancelled'; });
    if (!vs.length) return UI.sec('Hôm nay') + '<div class="tn-card">' + UI.note('calendar', 'Hôm nay chưa có buổi xem nào.') + '</div>';
    return UI.sec('Hôm nay') + UI.rows(vs.map(function (v) { return UI.row({ to: v.client_id ? '/clients/' + encodeURIComponent(v.client_id) : '/viewings', icon: 'calendar', label: v.client_name || 'Buổi xem', sub: [v.time || '', v.listing_title || ''].filter(Boolean).join(' · ') }); }));
  }
  function overview(d) {
    var c = d.status_counts || {}, total = Object.keys(c).reduce(function (a, k) { return a + (Number(c[k]) || 0); }, 0);
    var segs = [{ key: 'open', v: Number(d.listed_count) || 0, label: 'Còn trống' }, { key: 'soon', v: (Number(c.negotiating) || 0) + (Number(c.deposited) || 0), label: 'Đang chốt' }, { key: 'rented', v: Number(c.rented) || 0, label: 'Đã thuê' }, { key: 'rest', v: (Number(c.draft) || 0) + (Number(c.pending_info) || 0), label: 'Chưa đăng' }, { key: 'rest', v: Number(c.expired) || 0, label: 'Hết hạn' }].filter(function (s) { return s.v; });
    var h = UI.sec('Tổng quan');
    if (!total) return h + '<div class="tn-card">' + UI.note('building', 'Chưa có căn nào để thống kê.') + '</div>';
    return h + '<div class="tn-card tn-chart tn-chart--row">' + UI.donut({ segs: segs, center: total, centerLabel: 'căn', aria: total + ' căn' }) + UI.legend(segs) + '</div>';
  }
  function stats(d) {
    var c = d.counts || {}, stale = d.stale_listings || {}, fu = d.followups || [];
    var ms = d.month_summary || {};
    return '<div class="tn-tiles">' + UI.statTile({ to: '/viewings', icon: 'calendar', acc: 'purple', label: 'Lịch xem', value: Number(c.viewings_upcoming) || 0, hint: 'sắp tới' }) + UI.statTile({ to: '/listings', icon: 'refresh', acc: 'teal', label: 'Tin cũ', value: Number(stale.count) || 0, hint: 'cần làm mới' }) + UI.statTile({ to: '/clients', icon: 'users', acc: 'orange', label: 'Theo dõi', value: fu.length, hint: 'khách' }) + '</div>' + UI.sec('Hoa hồng tháng này') + UI.rows([UI.row({ to: '/deals', icon: 'card', label: 'Hoa hồng', val: UI.fmtMoney(ms.total_commission_vnd || 0), sub: 'tất cả giao dịch đã ghi nhận' })]);
  }
  /* Khung xương lúc đang tải của trang chính; màn /welcome dùng lại đúng hình này. */
  function hubSkeleton() {
    return { today: UI.sec('Hôm nay') + UI.skWrap(UI.skRows(3, 'tile')), nav: UI.sec('Điều hướng') + UI.skWrap(UI.skRows(5, 'tile')) };
  }
  App.route('/', 'TrueNest', function (ctx) {
    var el = ctx.el;
    el.innerHTML = '<div class="tn-page tn-page--hub"><h1 class="sr-only">TrueNest</h1><div data-greet></div><div data-today></div><div data-clients></div><div data-nav></div></div>';
    var greet = el.querySelector('[data-greet]'), today = el.querySelector('[data-today]'), clients = el.querySelector('[data-clients]'), nav = el.querySelector('[data-nav]');
    greet.innerHTML = '';
    /* STAGEFIX (Khanh 16/11): the hub registers its loader with the router, so Back after a
       delete / cancel repaints the counts quietly instead of keeping the old numbers. */
    function paint(quiet) {
    if (!quiet) { today.innerHTML = hubSkeleton().today; nav.innerHTML = hubSkeleton().nav; }
    return Promise.all([API.profile(), API.today()]).then(function (r) {
      if (r[1] && r[1].registered === false) {
        /* router.js delegates this data-* action: PF.openTelegramLink(b.getAttribute('data-open-bot')). */
        greet.innerHTML = '<div class="tn-card tn-empty" role="status"><h2>Chào mừng đến TrueNest</h2><p>Mở cuộc trò chuyện với Daisy để bắt đầu thiết lập tài khoản môi giới.</p><button type="button" class="tn-btn" data-open-bot="' + esc(r[1].bot_link || '') + '">Mở chat bot</button></div>';
        today.innerHTML = ''; nav.innerHTML = ''; return;
      }
      var d = r[1], todayList = visibleToday(d), clientTotal = Number(d.open_clients_total) || 0;
      today.innerHTML = UI.sec('Hôm nay' + (d.date ? ' · ' + compactDay(d.date) : ''), todayList.length > 3 ? UI.secLink('/dashboard', 'Xem tất cả') : '') + todayRows(d);
      clients.innerHTML = (d.open_clients || []).length ? UI.sec('Khách cần căn · ' + clientTotal, clientTotal > 3 ? UI.secLink('/clients', 'Xem tất cả') : '') + clientRows(d) : '';
      nav.innerHTML = UI.sec('Quản lý') + navRows(d, r[0]);
    }, function (e) { if (quiet) return; today.innerHTML = UI.sec('Hôm nay') + UI.blockError(e); clients.innerHTML = ''; nav.innerHTML = navRows({ counts: {} }, {}); });
    }
    UI.watch(today, paint).reload(false);
    return { buttons: function () { return {}; } };
  });
  function welcomeSkeleton() { var sk = hubSkeleton(); return sk.today + sk.nav; }
  App.route('/welcome', 'Chào mừng', function (ctx) {
    ctx.el.innerHTML = UI.tnPage('Chào mừng', '<div data-welcome style="padding-top:12px"></div>');
    var body = ctx.el.querySelector('[data-welcome]');
    UI.load(body, function () { return API.today(); }, function (d) {
      if (d && d.registered === false) return '<div class="tn-card tn-empty" role="status"><h2>Chào mừng đến TrueNest</h2><p>Mở cuộc trò chuyện với Daisy để đăng ký tài khoản môi giới.</p><button type="button" class="tn-btn" data-open-bot="' + esc(d.bot_link || '') + '">Mở chat bot</button></div>';
      App.replace('/');
      return '';
    }, { what: 'màn chào', skeleton: welcomeSkeleton() });
    return { buttons: function () { return {}; } };
  });
  App.route('/dashboard', 'Dashboard', function (ctx) {
    var el = ctx.el; el.innerHTML = UI.tnPage('Dashboard', '<div data-body style="padding-top:12px"></div>'); var body = el.querySelector('[data-body]');
    /* /api/today thuộc mọi gói; biểu đồ tuần cần Pro. Không để 403 của
       biểu đồ chặn các khối tổng quan miễn phí. */
    UI.load(body, function () { return API.today(); }, function (d) {
      /* TIERSPLIT 06/12: thống kê Dashboard chỉ Premium (máy chủ gửi dashboard_locked = lời từ chối gói chung). */
      if (d.dashboard_locked) return UI.tierPrompt({ code: 'tier_required', status: 402, data: d.dashboard_locked });
      return dashboardToday(d) + stats(d) + overview(d) + '<div data-week-chart style="margin-top:10px"></div>';
    }, { what: 'dashboard', skeleton: UI.skWrap(UI.skTiles(3) + UI.skCard(80)), empty: UI.emptyState('chart', 'Chưa có dữ liệu', `Dữ liệu sẽ hiện khi ${UI.address()} có căn hoặc lịch xem.`), onData: function () {
      var week = body.querySelector('[data-week-chart]'); if (!week) return;
      UI.load(week, function () { return API.viewings(); }, function (viewings) {
        return UI.weekBars(viewings.viewings || viewings);
      }, { what: 'biểu đồ tuần', skeleton: UI.skWrap(UI.skCard(80)), errorHtml: function (e) { return UI.blockError(e); } });
    } });
    return { buttons: function () { return {}; } };
  });
})();
