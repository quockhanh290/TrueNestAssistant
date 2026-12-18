/* TrueNest v3: Dong thoi gian theo cap khach - moi gioi (chi admin, chi doc), mau ui/mock-timeline-2026-12-01.
 *   /admin/timeline                     chon cap (tim kiem + danh sach cap, cap co tin hieu len dau)
 *   /admin/timeline/:request/:broker    dong thoi gian cua mot cap, moi nhat tren cung, loc theo can
 * Du lieu va quyen do may chu quyet (nguoi khong phai admin nhan 403). Moi loi goi mang di qua TrueNestAPI.
 * Duy nhat mot hanh dong: nut day "Nhac MG ghi giao dich" (chi khi cap co dau hieu), hoi lai bang PF.confirm, moi cap nhac toi da 1 lan/ngay.
 * Mau chi qua bien token (v3.css, pham vi .v3-tl). Bon trang thai + 403: khung xuong, cau rong, loi mang (Thu lai, role=alert), 401, 403. */
(function () {
  'use strict';
  var App = window.TrueNestApp, API = window.TrueNestAPI, PF = window.TrueNestPlatform, UI = window.TrueNestUI, U3 = window.TrueNestUI3;
  var esc = UI.esc, T = UI.T || function (x) { return x; };   /* BROKER-EN: câu mới «Tìm khách hoặc môi giới» (Khanh duyệt 09/12) */
  var KHO = window.TrueNestV3Kho = window.TrueNestV3Kho || {};

  function ic(name, size) { return UI.ICON[name] ? UI.ICON[name](size || 18) : ''; }
  function seg(id) { return encodeURIComponent(id); }
  function unseg(v) { try { return decodeURIComponent(v); } catch (e) { return String(v); } }
  function pairPath(rid, bid) { return '/admin/timeline/' + seg(rid) + '/' + seg(bid); }
  function link(path, inner, cls) { return '<a class="' + cls + '" href="' + U3.href(path) + '" data-go="' + esc(path) + '">' + inner + '</a>'; }
  function initial(name) { var w = String(name || '?').trim().split(/\s+/); return esc((Array.from(w[w.length - 1] || '?')[0] || '?').toUpperCase()); }
  function avs(kh, mg) { return '<div class="tl-avs"><span class="tl-av tl-av--a">' + initial(kh) + '</span><span class="tl-av tl-av--b">' + initial(mg) + '</span></div>'; }
  function shell(inner) { return '<div class="tn-page v3-page v3-tl"><h1 class="sr-only">Dòng thời gian</h1>' + inner + '</div>'; }
  function failHtml(what) {
    var base = U3.loadError(what);
    return function (e) {
      if (e && e.status === 403) return UI.msg('lock', 'Trang này chỉ dành cho quản trị', 'Tài khoản này không có quyền xem màn hình này.', '', 'alert');
      return base(e);
    };
  }

  /* Gio Viet Nam (GMT+7) tu epoch giay, khong phu thuoc mui gio may. */
  var WD = ['CN', 'T2', 'T3', 'T4', 'T5', 'T6', 'T7'];
  function vn(ts) { return new Date((Number(ts) + 7 * 3600) * 1000); }
  function p2(n) { return (n < 10 ? '0' : '') + n; }
  function dm(ts) { var d = vn(ts); return p2(d.getUTCDate()) + '/' + p2(d.getUTCMonth() + 1); }
  function hm(ts) { var d = vn(ts); return p2(d.getUTCHours()) + ':' + p2(d.getUTCMinutes()); }
  function wd(ts) { return WD[vn(ts).getUTCDay()]; }

  /* kind -> [icon, tone]; tone '' | sig (khach bao coc/khong thue) | sys (doi trang thai can) | ok (co deal) */
  var KIND = {
    home_picked: ['pin', ''], home_unpicked: ['close', ''], broker_chosen: ['userCheck', ''], times_sent: ['clock', ''], times_updated: ['clock', ''],
    invite_reopened: ['refresh', ''], invite_reminded: ['bell', ''], invite_expired: ['timer', 'sys'], invite_closed: ['close', ''],
    viewing_confirmed: ['phone', ''], confirmed_late: ['timer', 'sys'], contact_opened: ['phone', ''], viewing_declined: ['close', ''], viewing_rescheduled: ['calendarClock', ''],
    viewing_cancelled: ['close', ''], viewing_closed: ['check', ''], home_rated: ['pencil', ''], broker_rated: ['pencil', ''],
    followup_answered: ['messageCircle', ''], deal_check_answered: ['circleDollar', ''], deal_created: ['receipt', 'ok'],
    question_asked: ['messageCircle', ''], question_answered: ['messageCircle', ''],
    deal_cancelled: ['close', ''], listing_status_changed: ['home', 'sys'],
    renewal_answered: ['refresh', ''], renewal_mismatch: ['alert', 'sig']   /* RENEWCARD 13/12 */
  };
  function tone(e) {
    var k = KIND[e.kind] || ['clock', ''];
    if (e.kind === 'deal_check_answered' && e.detail && (e.detail.answer === 'deposited' || e.detail.answer === 'not_renting')) return 'sig';
    return k[1];
  }
  function whoCls(a) { return a === 'renter' ? 'kh' : a === 'broker' ? 'mg' : 'ht'; }

  function eventHtml(e) {
    var k = KIND[e.kind] || ['clock', ''], t = tone(e), old = e.source === 'backfill';
    return '<div class="tl-ev' + (t ? ' tl-ev--' + t : '') + '"><div class="tl-ev__ic">' + ic(k[0], 18) + '</div><div class="tl-ev__b"><div class="tl-ev__t">' + esc(T(e.label_vi)) + '</div>' +
      '<div class="tl-ev__m"><span class="tl-who tl-who--' + whoCls(e.actor) + '">' + esc(e.actor_vi) + '</span>' +
      (e.listing_label ? '<span class="tl-lst">' + ic('home', 13) + esc(e.listing_label) + '</span>' : '') +
      (old ? '<span class="tl-old">dữ liệu cũ, mốc giờ chưa đủ</span>' : '') + '</div></div>' +
      '<div class="tl-ev__tm">' + (old ? '' : esc(hm(e.created_at))) + '</div></div>';
  }
  function daysHtml(items) {
    var out = '', cur = null, groups = [];
    items.slice().reverse().forEach(function (e) {
      var d = dm(e.created_at);
      if (d !== cur) { cur = d; groups.push({ day: d, ts: e.created_at, list: [] }); }
      groups[groups.length - 1].list.push(e);
    });
    groups.forEach(function (g) {
      out += '<div class="tl-day">' + esc(g.day) + '<small>' + esc(wd(g.ts)) + '</small></div><div class="tl-evs">' + g.list.map(eventHtml).join('') + '</div>';
    });
    return out;
  }
  function chipsHtml(items, sel) {
    var labels = [], n = {};
    items.forEach(function (e) { if (e.listing_label) { if (labels.indexOf(e.listing_label) < 0) labels.push(e.listing_label); n[e.listing_label] = (n[e.listing_label] || 0) + 1; } });
    if (labels.length < 2) return '';
    return '<div class="tl-chips"><button type="button" class="tl-chip" data-lf="" aria-pressed="' + (!sel) + '">Tất cả<em>' + items.length + '</em></button>' +
      labels.map(function (l) { return '<button type="button" class="tl-chip" data-lf="' + esc(l) + '" aria-pressed="' + (sel === l) + '">' + esc(l) + '<em>' + n[l] + '</em></button>'; }).join('') + '</div>';
  }
  function summaryHtml(sm, items) {
    var deal = sm.deal_at ? '<span class="tl-v s o">' + esc(dm(sm.deal_at)) + '</span>' : '<span class="tl-v s' + (sm.act ? ' u' : '') + '">Chưa có</span>';
    var open = sm.opened_at ? '<span class="tl-v s">' + esc(dm(sm.opened_at)) + '</span><span class="tl-l">Mở số · ' + esc(hm(sm.opened_at)) + '</span>' : '<span class="tl-v s">—</span><span class="tl-l">Mở số</span>';
    var sg = sm.signal;
    return '<div class="tl-pair">' + avs(sm.renter_name, sm.broker_name) + '<div class="tl-pair__b"><b>' + esc(sm.renter_name || 'Khách') + '<i>↔</i>' + esc(sm.broker_name) + '</b><span>Khách hàng ↔ môi giới</span></div></div>' +
      '<div class="tl-sum"><div><span class="tl-v">' + sm.chosen + '</span><span class="tl-l">Căn đã chọn</span></div><div><span class="tl-v">' + sm.views + '</span><span class="tl-l">Buổi xem</span></div>' +
      '<div>' + open + '</div><div>' + deal + '<span class="tl-l">Giao dịch</span></div></div>' +
      (sg ? '<div class="tl-verdict tl-verdict--' + esc(sg.level) + '" role="status">' + ic(sg.level === 'ok' ? 'check' : 'alert', 22) + '<div><b>' + esc(sg.title) + '</b><span>' + esc(sg.text) + '</span></div></div>' : '');
  }

  function skRow(w) { return '<div class="tl-skr"><span class="tl-sk c"></span><div style="flex:1"><div class="tl-sk l" style="width:' + w + '%"></div><div class="tl-sk l" style="width:' + (w - 25) + '%;margin-top:8px"></div></div></div>'; }
  var SK_PAIR = UI.skWrap('<div class="tl-sk" style="height:44px;margin-top:10px;width:70%"></div><div class="tl-sk" style="height:66px;margin-top:12px;border-radius:20px"></div><div class="tl-sk" style="height:70px;margin-top:10px;border-radius:20px"></div><div class="tl-skc">' + skRow(80) + skRow(62) + skRow(74) + skRow(56) + '</div>');
  var SK_LIST = UI.skWrap('<div class="tl-skc">' + skRow(80) + skRow(62) + skRow(74) + skRow(56) + '</div>');

  /* =====================================================================================================
   * /admin/timeline: chon cap
   * ===================================================================================================== */
  var SIG_PILL = { bad: ['Báo cọc, chưa ghi deal', 'urgent', 'từ lúc báo cọc'], soon: ['Căn đổi, chưa có deal', 'soon', 'từ buổi xem'], ok: ['Đã có deal', 'open', 'ghi deal'] };
  function pairRow(p) {
    var lv = p.signal && p.signal.level, s = SIG_PILL[lv];
    var right = lv === 'ok' ? '<span class="tl-d">' + esc(dm(p.deal_at)) + '</span><small>ghi deal</small>' : s ? '<span class="tl-d' + (p.days >= 7 ? ' u' : '') + '">' + p.days + ' ngày</span><small>' + s[2] + '</small>' : '<span class="tl-d">' + esc(dm(p.last_at)) + '</span><small>mới nhất</small>';
    return link(pairPath(p.request_id, p.broker_id), avs(p.renter_name, p.broker_name) + '<div class="tl-row__b"><b>' + esc(p.renter_name || 'Khách') + '</b><em>↔ ' + esc(p.broker_name) + '</em>' +
      (p.home_label ? '<span>' + esc(p.home_label) + '</span>' : '') + (s ? '<span class="tl-pill tl-pill--' + s[1] + '">' + s[0] + '</span>' : '') + '</div><div class="tl-row__r">' + right + '</div>', 'tl-row');
  }
  function listHtml(d, q) {
    var pairs = d.pairs || [];
    if (!pairs.length) return '';
    return '<div class="tl-sec"><span>' + (q ? 'Cặp phù hợp' : 'Cặp cần xem') + '</span><span class="tl-n">' + pairs.length + '</span></div><div class="tl-card">' + pairs.map(pairRow).join('') + '</div>' +
      (q ? '' : '<div class="tl-note">' + ic('help', 14) + '<span>Tín hiệu từ bộ ops chống trốn phí. Sắp theo số ngày, lâu nhất trước.</span></div>');
  }
  function pickPage(ctx) {
    var bid = ctx.params && ctx.params.bid ? unseg(ctx.params.bid) : '', q = '', timer = null;
    ctx.el.innerHTML = shell('<h1 class="v3-h1">Dòng thời gian</h1><p class="tl-sub">Xem các bước tương tác giữa khách và môi giới. Chỉ xem.</p>' +
      '<label class="tl-search">' + ic('search', 20) + '<input type="search" class="tl-q" data-tl-q value="' + esc(q) + '" placeholder="' + esc(T('Tìm khách hoặc môi giới')) + '" autocomplete="off" aria-label="Tìm cặp"></label><div data-tl-list></div>');
    var box = ctx.el.querySelector('[data-tl-list]'), inp = ctx.el.querySelector('[data-tl-q]');
    var h = UI.load(box, function () { return API.adminTimelinePairs(q, bid); }, function (d) { return listHtml(d, q); }, {
      what: 'dòng thời gian', skeleton: SK_LIST, errorHtml: failHtml('dòng thời gian'),
      empty: UI.msg('doc', q ? 'Không có cặp khách và môi giới nào phù hợp' : 'Chưa có cặp nào cần xem', q ? 'Thử tên khách, tên môi giới hoặc mã yêu cầu khác.' : 'Chưa có sự kiện nào. Màn hình này chỉ ghi nhận các bước của khách đến từ bot khách. Lịch xem, hủy lịch và giao dịch của khách riêng của môi giới (đặt từ trang chia sẻ) không hiển thị ở đây.')
    });
    inp.addEventListener('input', function () {
      clearTimeout(timer);
      timer = setTimeout(function () { q = inp.value.trim(); h.reload().catch(function () {}); }, 300);
    });
    return { buttons: function () { return {}; } };
  }
  KHO['/admin/timeline'] = pickPage;
  App.route('/admin/timeline', 'Dòng thời gian', pickPage);
  App.route('/admin/timeline/broker/:bid', 'Dòng thời gian', pickPage);

  /* =====================================================================================================
   * /admin/timeline/:request/:broker: mot cap
   * ===================================================================================================== */
  App.route('/admin/timeline/:rid/:bid', 'Dòng thời gian', function (ctx) {
    var rid = unseg(ctx.params.rid), bid = unseg(ctx.params.bid), data = null, sel = '', busy = false;
    ctx.el.innerHTML = shell('<div data-tl-pair></div>');
    var box = ctx.el.querySelector('[data-tl-pair]');
    function paint() {
      var items = sel ? data.items.filter(function (e) { return e.listing_label === sel; }) : data.items;
      return summaryHtml(data.summary, data.items) + chipsHtml(data.items, sel) +
        '<div class="tl-tz"><span>Mới nhất ở trên</span><span>Giờ Việt Nam (GMT+7)</span></div>' + daysHtml(items);
    }
    UI.load(box, function () { return API.adminTimeline(rid, bid); }, function (d) {
      if (!d.items || !d.items.length || !d.summary) return '';
      data = d; return paint();
    }, {
      what: 'dòng thời gian', skeleton: SK_PAIR, errorHtml: function (e) { data = null; App.refreshChrome(); return failHtml('dòng thời gian')(e); },
      empty: UI.msg('doc', 'Cặp khách và môi giới này chưa có sự kiện nào', 'Chưa ghi nhận bước tương tác nào giữa khách và môi giới này.'),
      onData: function () { App.refreshChrome(); }
    });
    box.addEventListener('click', function (ev) {
      var b = ev.target.closest('[data-lf]');
      if (!b || !data) return;
      sel = b.getAttribute('data-lf'); PF.haptic.select(); box.innerHTML = paint();
    });
    function nudge() {
      var sm = data.summary;
      PF.confirm('Nhắc ' + sm.broker_name + ' ghi giao dịch cho ' + (sm.renter_name || 'khách') + '? Bot ops nhắn môi giới một lần. Mỗi cặp chỉ nhắc một lần mỗi ngày.', function (yes) {
        if (!yes) return;
        busy = true; App.refreshChrome();
        API.adminTimelineNudge(rid, bid).then(function () {
          busy = false; PF.haptic.success(); UI.toast('Đã nhắc môi giới'); App.refreshChrome();
        }, function (e) {
          busy = false; PF.haptic.error();
          UI.toast(e && e.status === 429 ? 'Hôm nay đã nhắc cặp này rồi' : UI.errorText(e)); App.refreshChrome();
        });
      });
    }
    return { buttons: function () {
      if (!data || !data.summary || !data.summary.act) return {};
      return { main: { text: 'Nhắc MG ghi giao dịch', onClick: nudge, disabled: busy } };
    } };
  });
})();
