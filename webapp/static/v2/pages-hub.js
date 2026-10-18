/* TrueNest v2 - trang chính (hub), dựng theo UI/mock3-home-2026-10-17.html với dữ liệu thật.
 * Thứ tự: lời chào -> "Hôm nay" (ba ô số + lịch xem trong ngày) -> lối tắt -> khách cần theo dõi -> tổng quan (vòng trạng thái căn,
 * cột lịch xem 7 ngày tới) -> các dòng mục dẫn vào trang con.
 * Dữ liệu: GET /api/today (khối chính + status_counts cho vòng tròn), /api/profile (tên, gói),
 * /api/viewings (cột 7 ngày; cần Pro, gói Free hiện lời mời nâng cấp của máy chủ), dòng Hoa hồng lấy month_summary.total_commission_vnd ngay trong /api/today.
 * Mỗi khối có đủ bốn trạng thái: đang tải (khung xương cùng bố cục) / rỗng / lỗi mạng có Thử lại / hết phiên 401 (không Thử lại).
 * Không có thanh đáy, không có nút nổi, không dùng MainButton (docs/design/navigation-2026-10-17.md mục 4, 5).
 */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, esc = UI.esc;

  var TIER = { free: 'Miễn phí', pro: 'Pro', max: 'Max' };
  var SHOW_VIEWINGS = 4, SHOW_FOLLOWUPS = 3;

  function dayPart(hhmm) {
    var h = parseInt(String(hhmm).slice(0, 2), 10);
    return h < 12 ? 'Sáng' : h < 18 ? 'Chiều' : 'Tối';
  }

  /* ---------- khung xương cùng bố cục ---------- */
  function skTiles() {
    var one = '<div class="tn-card tn-nt"><div class="tn-nh">' + UI.sb('28px', 28, 'border-radius:9px') + UI.sb('60%', 12) + '</div>' + UI.sb('30%', 30) + UI.sb('70%', 12) + '</div>';
    return '<div class="tn-tiles" role="status" aria-label="Đang tải">' + one + one + one + '</div>';
  }
  function skRows(n) {
    var out = '';
    for (var i = 0; i < n; i++) out += '<div class="tn-row tn-row--time tn-row--plain">' + UI.sb('46px', 30) + '<span class="tn-row__lb">' + UI.sb('55%', 14) + UI.sb('75%', 12, 'margin-top:6px') + '</span></div>';
    return '<div class="tn-rows">' + out + '</div>';
  }

  /* ---------- khối "Hôm nay" ---------- */
  function todayHtml(d) {
    // Buổi xem trong ngày từ /api/today gồm mọi trạng thái; bỏ buổi đã huỷ. "Sắp tới" = đã hẹn và chưa tới giờ: cùng định nghĩa với cột 7 ngày và ô Lịch xem.
    var vs = (d.viewings || []).filter(function (v) { return v.status !== 'cancelled'; }), fu = d.followups || [], stale = d.stale_listings || {};
    var nowSec = Date.now() / 1000;
    var next = null, nUpcoming = 0;
    vs.forEach(function (v) {
      if (v.status === 'scheduled' && Number(v.scheduled_at) >= nowSec) { nUpcoming++; if (!next) next = v; }
    });
    var urgent = fu.filter(function (f) { return f.urgency === 'urgent'; }).length;
    var nStale = Number(stale.count) || 0;

    var h = UI.sec('Hôm nay', UI.secLink('/viewings', 'Xem lịch'));
    h += '<div class="tn-tiles">' +
      UI.statTile({ to: '/viewings', icon: 'calendar', acc: 'purple', label: 'Buổi xem hôm nay', value: vs.length, hint: vs.length ? 'còn ' + nUpcoming + ' sắp tới' : 'chưa có lịch' }) +
      UI.statTile({ to: '/clients', icon: 'users', acc: 'orange', label: 'Cần theo dõi', value: fu.length, hint: urgent ? urgent + ' khách gấp' : 'không có khách gấp' }) +
      UI.statTile({ to: '/listings', icon: 'refresh', acc: 'teal', label: 'Cần làm mới', value: nStale, hint: nStale ? 'quá ' + (stale.window_days || UI.STALE_DAYS) + ' ngày' : 'đều còn mới' }) + '</div>';

    h += '<div class="tn-rows" style="margin-top:10px">';
    if (!vs.length) {
      h += UI.note('calendar', 'Hôm nay chưa có buổi xem nào.');
    } else {
      h += vs.slice(0, SHOW_VIEWINGS).map(function (v) {
        return UI.row({
          to: v.client_id ? '/clients/' + encodeURIComponent(v.client_id) : '/viewings',
          time: { t: v.time || '', s: dayPart(v.time) }, label: v.client_name || 'Khách', sub: v.listing_title || '',
          pill: next && v.id === next.id ? UI.pill('Sắp tới', 'soon') : (v.status === 'pending' ? UI.pill('Chờ xác nhận', 'urgent', 'clock') : '')
        });
      }).join('');
      if (vs.length > SHOW_VIEWINGS) h += UI.row({ to: '/viewings', label: 'Xem tất cả ' + vs.length + ' buổi', plain: true });
    }
    return h + '</div>';
  }

  function followupsHtml(d) {
    var fu = d.followups || [];
    var h = UI.sec('Khách cần theo dõi', fu.length > SHOW_FOLLOWUPS ? UI.secLink('/clients', 'Xem tất cả ' + fu.length) : '');
    if (!fu.length) return h + '<div class="tn-rows">' + UI.note('users', 'Chưa có khách nào cần theo dõi.') + '</div>';
    return h + UI.rows(fu.slice(0, SHOW_FOLLOWUPS).map(function (f) {
      var urgent = f.urgency === 'urgent', days = Number(f.days_since_update);
      var line = urgent ? UI.cleanLabel(f.summary) : (isFinite(days) && f.days_since_update !== null ? days + ' ngày chưa cập nhật' : UI.cleanLabel(f.summary));
      return UI.row({ to: '/clients/' + encodeURIComponent(f.id), avatar: f.name || 'Khách', label: f.name || 'Khách', sub: line, pill: urgent ? UI.pill('Gấp', 'urgent') : '' });
    }));
  }

  /* ---------- tổng quan ---------- */
  function donutHtml(d) {
    var c = d.status_counts || {};
    function n(k) { return Number(c[k]) || 0; }
    // Mọi trạng thái trừ "đã xoá" (máy chủ đã loại), để tổng vòng = số ở dòng "Căn hộ". "Còn trống" = submitted + uncertain + active,
    // đúng bộ lọc status=active của máy chủ (db.listing_rules.AVAILABLE_LISTING_STATUSES) và bộ lọc nhanh cùng tên ở danh sách.
    var segs = [
      { key: 'open', v: n('submitted') + n('uncertain') + n('active'), label: 'Còn trống' },
      { key: 'soon', v: n('draft') + n('pending_info'), label: 'Bổ sung' },
      { key: 'soon', v: n('negotiating'), label: 'Đang thương lượng' },
      { key: 'soon', v: n('deposited'), label: 'Đã cọc' },
      { key: 'rented', v: n('rented'), label: 'Đã thuê' },
      { key: 'rented', v: n('expired'), label: 'Hết hạn' }
    ].filter(function (x) { return x.v > 0; });
    var total = segs.reduce(function (a, s) { return a + s.v; }, 0);
    var h = UI.sec('Tổng quan');
    if (!total) return h + '<div class="tn-card">' + UI.note('building', 'Chưa có căn nào để thống kê.') + '</div>';
    var aria = total + ' căn: ' + segs.filter(function (s) { return s.v; }).map(function (s) { return s.v + ' ' + s.label.toLowerCase(); }).join(', ');
    return h + '<div class="tn-card tn-chart tn-chart--row">' + UI.donut({ segs: segs, center: total, centerLabel: 'căn', aria: aria }) + UI.legend(segs) + '</div>';
  }
  function barsHtml(d) { return '<div style="margin-top:10px">' + UI.weekBars(d.viewings) + '</div>'; }   // cột 7 ngày dùng chung với màn Lịch xem

  /* ---------- dựng trang ---------- */
  App.route('/', function (ctx) {
    var el = ctx.el;
    el.innerHTML =
      '<div class="tn-page">' +
      '<h1 class="sr-only">TrueNest</h1>' +
      '<div id="greet"></div>' +
      '<div id="z-today" data-zone="today"></div>' +
      UI.sec('Lối tắt') +
      '<div class="tn-tiles">' +
      UI.shortcut({ to: '/listings/new', icon: 'plus', acc: 'blue', label: 'Thêm căn' }) +
      UI.shortcut({ to: '/clients/new', icon: 'userPlus', acc: 'orange', label: 'Thêm khách' }) +
      UI.shortcut({ to: '/viewings/new', icon: 'calendarPlus', acc: 'purple', label: 'Đặt lịch xem' }) + '</div>' +
      '<div id="z-fu"></div>' +
      '<div id="z-ovl" data-zone="ovl"></div>' +
      '<div id="z-ovv" data-zone="ovv"></div>' +
      UI.sec('Quản lý') +
      '<div id="menus"></div>' +
      '<div class="tn-foot">@truenest_bot</div></div>';
    var $ = function (id) { return el.querySelector('#' + id); };
    var zT = $('z-today'), zF = $('z-fu'), zL = $('z-ovl'), zV = $('z-ovv'), greet = $('greet'), menusEl = $('menus');

    /* lời chào */
    var g = { ready: false, name: '', date: '', tier: '', urgent: 0 };
    function paintGreet() {
      if (!g.ready) {
        greet.innerHTML = '<div class="tn-greet" role="status" aria-label="Đang tải"><span class="tn-skb" style="width:46px;height:46px;border-radius:50%"></span><div class="tn-greet__t">' + UI.sb('45%', 18) + UI.sb('70%', 12, 'margin-top:6px') + '</div></div>';
        return;
      }
      var words = String(g.name || '').trim().split(/\s+/), first = words[words.length - 1] || '';
      var sub = [g.date ? UI.fmtDay(g.date) : '', g.tier ? 'Gói ' + (TIER[g.tier] || g.tier) : ''].filter(Boolean).join(' · ');
      greet.innerHTML = '<div class="tn-greet">' + UI.avatar(g.name || 'TrueNest', 46) + '<div class="tn-greet__t"><b>' + (first ? 'Chào ' + esc(first) : 'Xin chào') + '</b><div class="tn-hint">' + esc(sub || ' ') + '</div></div>' +
        (g.urgent ? UI.pill(g.urgent + ' khách gấp', 'urgent', 'alert') : '') + '</div>';
    }
    paintGreet();
    API.profile().then(function (p) { g.name = p.name || ''; g.tier = p.tier || ''; g.ready = true; paintGreet(); },
      function () { g.ready = true; paintGreet(); });

    /* các dòng mục */
    var counts = null, dealsVal = 'tháng này', dealsSub = '', tierVal = '';
    function paintMenus() {
      var c = counts || {};
      function n(v) { return typeof v === 'number' ? String(v) : ''; }
      menusEl.innerHTML =
        UI.rows([
          UI.row({ to: '/listings', icon: 'building', acc: 'blue', label: 'Căn hộ', val: n(c.listings) }),
          UI.row({ to: '/clients', icon: 'users', acc: 'orange', label: 'Khách', val: n(c.clients) }),
          UI.row({ to: '/viewings', icon: 'calendar', acc: 'purple', label: 'Lịch xem', val: typeof c.viewings_upcoming === 'number' ? c.viewings_upcoming + ' sắp tới' : '' }),
          UI.row({ to: '/deals', icon: 'card', acc: 'green', label: 'Hoa hồng', sub: dealsSub, val: dealsVal })
        ]) +
        UI.rows([
          UI.row({ to: '/shares', icon: 'nodes', acc: 'teal', label: 'Trang đã chia sẻ' }),
          UI.row({ to: '/xbroker', icon: 'link', acc: 'red', label: 'Liên kết broker', badge: c.xbroker_pending > 0 ? String(c.xbroker_pending) : '' }),
          UI.row({ to: '/tools/marketing', icon: 'image', acc: 'purple', label: 'Bài đăng sẵn', sub: 'Sao chép bài đăng của căn để đăng nhóm' }),
          UI.row({ to: '/tools', icon: 'grid', acc: 'orange', label: 'Công cụ', sub: 'Mẫu tin nhắn' })
        ]) +
        UI.rows([
          UI.row({ to: '/profile', icon: 'user', acc: 'blue', label: 'Hồ sơ và gói dịch vụ', val: g.tier ? (TIER[g.tier] || g.tier) : tierVal }),
          UI.row({ to: '/help', icon: 'help', acc: 'purple', label: 'Hướng dẫn' })
        ]);
    }
    paintMenus();   // các dòng mục luôn hiện, kể cả khi "Hôm nay" chưa tải được
    /* Dòng Hoa hồng: số lấy từ month_summary.total_commission_vnd của GET /api/today = hoa hồng của MỌI giao dịch ghi trong tháng
     * (kể cả đang chờ trả phí sàn), cùng số với đầu trang Hoa hồng. Không phải số "đã nhận": máy chủ chưa có ngày nhận tiền. */
    function paintDeals(ms) {
      if (!ms || ms.total_commission_vnd == null) return;
      var mm = /^\d{4}-(\d{2})$/.exec(String(ms.month || ''));
      dealsVal = UI.fmtMoney(ms.total_commission_vnd);
      dealsSub = 'tháng ' + (mm ? parseInt(mm[1], 10) : 'này') + ' · mọi giao dịch ghi nhận';
    }

    /* nạp từng khối */
    var seq = { today: 0, ovv: 0 };
    /* Lỗi hiện một lần cho cả màn khi các khối hỏng cùng kiểu (401 luôn một lần); khối hỏng khác kiểu giữ lỗi riêng.
     * "Hôm nay" và "Tổng quan" dùng chung một lần gọi nên luôn chung một lỗi, hiện ở "Hôm nay". */
    var err = { today: null, ovv: null };
    function paintErr() {
      var t = err.today, v = err.ovv, k = UI.failKind;
      var one = t && v && (k(t) === k(v) || k(t) === '401' || k(v) === '401');
      if (t) {
        zT.innerHTML = UI.sec('Hôm nay') + UI.blockError(one && k(v) === '401' && k(t) !== '401' ? v : t);
        zF.innerHTML = ''; zL.innerHTML = '';
      }
      if (v) zV.innerHTML = one ? '' : '<div style="margin-top:10px">' + UI.blockError(v) + '</div>';
    }
    function loadToday() {
      var my = ++seq.today; err.today = null;
      zT.innerHTML = UI.sec('Hôm nay') + skTiles() + '<div style="margin-top:10px">' + skRows(2) + '</div>';
      zF.innerHTML = '';
      zL.innerHTML = UI.sec('Tổng quan') + '<div class="tn-card tn-chart tn-chart--row" role="status" aria-label="Đang tải">' + UI.sb('88px', 88, 'border-radius:50%;flex:none') + '<div class="tn-legend">' + UI.sb('100%', 14) + UI.sb('100%', 14) + UI.sb('100%', 14) + '</div></div>';
      API.today().then(function (d) {
        if (my !== seq.today) return;
        counts = d.counts || null; paintDeals(d.month_summary);
        g.date = d.date || ''; g.urgent = (d.followups || []).filter(function (f) { return f.urgency === 'urgent'; }).length;
        zT.innerHTML = todayHtml(d);
        zF.innerHTML = followupsHtml(d);
        zL.innerHTML = donutHtml(d);
        paintGreet(); paintMenus();
        if (err.ovv) paintErr();   // "Lịch xem 7 ngày" đang lỗi riêng: hiện lại lỗi của nó
      }, function (e) {
        if (my !== seq.today) return;
        err.today = e; paintErr();
      });
    }
    function loadOvv() {
      var my = ++seq.ovv; err.ovv = null;
      zV.innerHTML = '<div class="tn-card tn-chart" style="margin-top:10px" role="status" aria-label="Đang tải">' + UI.sb('50%', 16) + UI.sb('100%', 60, 'margin-top:12px') + '</div>';
      API.viewings().then(function (d) { if (my === seq.ovv) zV.innerHTML = barsHtml(d); },
        function (e) { if (my === seq.ovv) { err.ovv = e; paintErr(); } });
    }
    var LOADERS = { today: loadToday, ovl: loadToday, ovv: loadOvv };
    el.addEventListener('click', function (ev) {
      var r = ev.target.closest('[data-retry]'); if (!r) return;
      var z = r.closest('[data-zone]'); if (!z) return;
      var zone = z.getAttribute('data-zone'), both = zone !== 'ovv' && !!err.ovv;   // lỗi gộp ở "Hôm nay": thử lại cả hai khối
      UI.haptic(); LOADERS[zone](); if (both) loadOvv();
    });
    loadToday(); loadOvv();
    return { buttons: function () { return {}; }, onShow: function () { /* làm mới khi quay lại trang chính sau khi đổi dữ liệu */ } };
  });
})();
