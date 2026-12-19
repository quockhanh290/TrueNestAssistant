/* TrueNest v3: Quan tri > Nhat ky van hanh (OPSLOG 06/12, chi admin, chi doc). Mau ui/mock-opslog-2026-12-06 (9afbc71f).
 *   /admin/ops       4 tab Dang mo / Tat ca / Theo moi gioi / Tin da gui cho Khanh; MOT nut «Loc» mo bottom sheet «Bo loc»
 *                    (Muc do, Nguon, Moi gioi, Thoi gian; tab Tin da gui them Ket qua) + hang chip tom tat co x. Mac dinh khong loc.
 *   /admin/ops/:id   chi tiet mot su kien: tin da gui cho Khanh (da che), chi tiet ky thuat, dien bien, su kien lien quan.
 * Moi loi goi mang qua TrueNestAPI (API.adminOps, API.adminOpsOne). Mau chi qua token (adminops3.css, lop adm-ops).
 * Bon trang thai + 403. Khong nut day (trang tra cuu, chi doc). Gio hien theo gio Viet Nam (UTC+7). */
(function () {
  'use strict';
  var App = window.TrueNestApp, API = window.TrueNestAPI, UI = window.TrueNestUI, U3 = window.TrueNestUI3, PF = window.TrueNestPlatform;
  var esc = UI.esc, nf = new Intl.NumberFormat('vi-VN');

  function ic(name, size) { return UI.ICON[name] ? UI.ICON[name](size || 16) : ''; }
  var FUNNEL = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10 20a1 1 0 0 0 .553.895l2 1A1 1 0 0 0 14 21v-7a2 2 0 0 1 .517-1.341L21.74 4.67A1 1 0 0 0 21 3H3a1 1 0 0 0-.742 1.67l7.225 7.989A2 2 0 0 1 10 14z"/></svg>';
  var EYEOFF = '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10.733 5.076a10.744 10.744 0 0 1 11.205 6.575 1 1 0 0 1 0 .696 10.8 10.8 0 0 1-1.444 2.49"/><path d="M14.084 14.158a3 3 0 0 1-4.242-4.242"/><path d="M17.479 17.499a10.75 10.75 0 0 1-15.417-5.151 1 1 0 0 1 0-.696 10.75 10.75 0 0 1 4.446-5.143"/><path d="m2 2 20 20"/></svg>';
  function shell(inner) { return '<div class="tn-page v3-page v3-adm adm-ops">' + inner + '</div>'; }

  var LEVEL = { crit: 'Nghiêm trọng', error: 'Lỗi', warn: 'Cảnh báo', info: 'Thông tin' };
  var LEVELS = ['crit', 'error', 'warn', 'info'];
  var SOURCE = { bot: 'Bot', web: 'Web', ai: 'AI', bridge: 'Cầu', outbox: 'Hàng đợi gửi', money: 'Thanh toán', system: 'Hệ thống', kho: 'Kho', renter_page: 'Trang khách hàng /s/' };
  var SOURCES = ['bot', 'web', 'ai', 'bridge', 'outbox', 'money', 'system', 'kho', 'renter_page'];
  var STATE = { open: ['Mở', 'open'], done: ['Đã xử lý', 'done'], skip: ['Bỏ qua', 'skip'] };
  var SINCE = { '1h': '1 giờ', today: 'Hôm nay', '7d': '7 ngày', '30d': '30 ngày' };
  var RESULT = { ok: 'Gửi được', fail: 'Gửi lỗi' };
  var TOPIC = { can_xu_ly: 'Cần xử lý', he_thong: 'Hệ thống', bao_cao: 'Báo cáo', cung: 'Cung', cau: 'Cầu', sweep: 'Sweep' };
  var TABS = [['open', 'Đang mở'], ['all', 'Tất cả'], ['mg', 'Theo môi giới'], ['sent', 'Tin đã gửi cho Khanh']];
  var SYS = 'Hệ thống';
  var AV = ['blue', 'orange', 'purple', 'green', 'teal', 'red'];
  var WD = ['Chủ nhật', 'Thứ hai', 'Thứ ba', 'Thứ tư', 'Thứ năm', 'Thứ sáu', 'Thứ bảy'];

  /* ---------------------------------------------------------------- gio Viet Nam */
  function p2(n) { return (n < 10 ? '0' : '') + n; }
  function vn(ts) { return new Date((Number(ts) + 7 * 3600) * 1000); }
  function dayKey(ts) { var d = vn(ts); return d.getUTCFullYear() + '-' + p2(d.getUTCMonth() + 1) + '-' + p2(d.getUTCDate()); }
  function hm(ts) { var d = vn(ts); return p2(d.getUTCHours()) + ':' + p2(d.getUTCMinutes()); }
  function dm(ts) { var d = vn(ts); return p2(d.getUTCDate()) + '/' + p2(d.getUTCMonth() + 1); }
  function nowTs() { return Date.now() / 1000; }
  function daysAgo(ts) { return Math.round((Date.parse(dayKey(nowTs())) - Date.parse(dayKey(ts))) / 86400000); }
  function dayName(ts) { var n = daysAgo(ts); return n === 0 ? 'Hôm nay' : n === 1 ? 'Hôm qua' : dm(ts); }
  /* gio o cot phai cua dong: hom nay chi gio, ngay khac them ngay */
  function when(ts) { return daysAgo(ts) === 0 ? hm(ts) : dm(ts); }
  function whenLong(ts) { var n = daysAgo(ts); return n === 0 ? hm(ts) + ' hôm nay' : n === 1 ? hm(ts) + ' hôm qua' : hm(ts) + ' ' + dm(ts); }
  function relWhen(ts) { var n = daysAgo(ts); return n === 0 ? hm(ts) : n === 1 ? 'Hôm qua ' + hm(ts) : dm(ts) + ' ' + hm(ts); }

  function sevCls(level) { return 'sv-' + (LEVEL[level] ? level : 'info'); }
  function pill(state) {
    var s = STATE[state]; if (!s) return '';
    return '<span class="adm-ops__pill adm-ops__pill--' + s[1] + '">' + esc(s[0]) + '</span>';
  }
  function who(e) { return e.broker_id ? (e.broker_name || 'Môi giới ' + e.broker_id) : SYS; }

  /* ---------------------------------------------------------------- bon trang thai */
  function failHtml(e) {
    if (e && e.status === 401) return UI.msg('lock', 'Phiên đã hết hạn', 'Đóng Mini App rồi mở lại từ bot ops để đăng nhập lại.', '', 'alert');
    if (e && e.status === 403) return UI.msg('lock', 'Trang này chỉ dành cho quản trị', 'Tài khoản này không có quyền xem màn hình này.', '', 'alert');
    if (e && e.status === 404) return UI.msg('search', 'Không còn sự kiện này', 'Sự kiện này không còn trong nhật ký.', '', 'alert');
    return UI.msg('wifi', 'Không tải được', 'Mất kết nối mạng. Kiểm tra mạng rồi thử lại.',
      '<button type="button" class="add add--quiet" data-retry>' + ic('refresh', 16) + 'Thử lại</button>', 'alert');
  }
  var SK_ROWS = '';
  [78, 64, 86, 58, 72, 82, 62, 70].forEach(function (w) {
    SK_ROWS += '<div class="adm-ops__evrow" style="align-items:center">' + UI.sb('10px', 10, 'border-radius:50%;flex:none') +
      '<span style="flex:1">' + UI.sb(w + '%', 12) + UI.sb('40%', 10, 'margin-top:8px') + '</span>' + UI.sb('40px', 12) + '</div>';
  });
  var SKELETON = UI.skWrap('<div class="adm-ops__card" style="margin-top:14px">' + SK_ROWS + '</div>');

  /* ---------------------------------------------------------------- dong */
  function evRow(e) {
    var path = '/admin/ops/' + encodeURIComponent(e.id);
    return '<a class="adm-ops__evrow ' + sevCls(e.level) + '" href="' + U3.href(path) + '" data-go="' + esc(path) + '">' +
      '<span class="adm-ops__sev" title="' + esc(LEVEL[e.level] || '') + '"></span><span class="adm-ops__b"><b>' + esc(e.title) + '</b>' +
      '<span class="adm-ops__m"><span class="adm-ops__src">' + esc(SOURCE[e.source] || e.source) + '</span><span>' + esc(who(e)) + '</span></span></span>' +
      '<span class="adm-ops__r"><span class="adm-ops__tm">' + esc(when(e.at)) + '</span>' + pill(e.state) + '</span></a>';
  }
  function ini(n) { var p = String(n || '').trim().split(/\s+/); return (p[p.length - 1] || '?').charAt(0).toUpperCase(); }
  function mgRow(g, i) {
    var sys = !g.broker_id, name = sys ? SYS : (g.broker_name || 'Môi giới ' + g.broker_id);
    return '<button type="button" class="adm-ops__mgrow" data-mg="' + (sys ? 'none' : esc(g.broker_id)) + '" data-mg-name="' + esc(name) + '">' +
      '<span class="adm-ops__av adm-ops__av--' + (sys ? 'sys' : AV[i % 6]) + '">' + (sys ? ic('settings', 18) : esc(ini(name))) + '</span>' +
      '<span class="adm-ops__mgb"><b>' + esc(name) + '</b><span>' + (sys ? 'Không gắn với môi giới · ' : '') + nf.format(g.events) + ' sự kiện · ' + nf.format(g.errors) + ' lỗi</span>' +
      '<span>' + esc(g.last_title || '') + '</span></span>' +
      '<span class="adm-ops__mgr"><span class="n' + (g.open ? '' : ' z') + '">' + nf.format(g.open) + '</span><small>đang mở</small></span>' +
      '<span class="adm-ops__chev">' + ic('chevron', 18) + '</span></button>';
  }
  var EMOJI_HEAD = /^(\p{Extended_Pictographic}|\p{Emoji_Presentation})(️|‍\p{Extended_Pictographic})*/u;
  function iconOf(text) { var m = EMOJI_HEAD.exec(String(text || '').replace(/^\[[^\]]{1,20}\]\s*/, '')); return m ? m[0] : ''; }
  function sentRow(m) {
    var path = '/admin/ops/' + encodeURIComponent(m.event_id);
    var icon = iconOf(m.text);
    var where = m.topic ? 'Chủ đề ' + (TOPIC[m.topic] || m.topic) + ' · bot ops' : 'Không có chủ đề · bot môi giới';
    return '<a class="adm-ops__sentrow" href="' + U3.href(path) + '" data-go="' + esc(path) + '">' +
      '<span class="adm-ops__ic">' + (icon ? esc(icon) : ic('send', 16)) + '</span>' +
      '<span class="adm-ops__b"><b>' + esc(m.title) + '</b><span>' + esc(where) + '</span>' +
      (m.delivered === 'fail' ? '<span class="err">Lỗi: ' + esc(m.send_error || '?') + '</span>' : '') + '</span>' +
      '<span class="adm-ops__r"><span class="adm-ops__tm">' + esc(when(m.at)) + '</span>' +
      '<span class="adm-ops__pill adm-ops__pill--' + (m.delivered === 'ok' ? 'ok' : 'bad') + '">' + (m.delivered === 'ok' ? 'Gửi được' : 'Gửi lỗi') + '</span></span></a>';
  }
  function byDay(items) {
    var out = '', last = null;
    items.forEach(function (e) {
      var k = dayKey(e.at);
      if (k !== last) {
        if (last !== null) out += '</div>';
        var d = vn(e.at);
        out += '<div class="adm-ops__daysep">' + esc(dayName(e.at)) + '<small>' + esc(WD[d.getUTCDay()] + ' ' + dm(e.at)) + '</small></div><div class="adm-ops__card">';
        last = k;
      }
      out += evRow(e);
    });
    return out + (last !== null ? '</div>' : '');
  }

  /* ---------------------------------------------------------------- bo loc */
  function activeCount(f, tab) {
    return ['level', 'source', 'broker', 'since'].filter(function (k) { return f[k]; }).length + (tab === 'sent' && f.result ? 1 : 0);
  }
  function chipsOf(f, tab) {
    var out = [];
    if (f.level) out.push(['level', 'Mức độ: ' + LEVEL[f.level]]);
    if (f.source) out.push(['source', 'Nguồn: ' + SOURCE[f.source]]);
    if (f.broker) out.push(['broker', f.broker === 'none' ? 'Môi giới: Chỉ hệ thống' : 'Môi giới: ' + (f.brokerName || f.broker)]);
    if (f.since) out.push(['since', 'Thời gian: ' + SINCE[f.since]]);
    if (tab === 'sent' && f.result) out.push(['result', 'Kết quả: ' + RESULT[f.result]]);
    return out;
  }
  function query(tab, f) {
    var q = { tab: tab, limit: 200 };
    ['level', 'source', 'broker', 'since'].forEach(function (k) { if (f[k]) q[k] = f[k]; });
    if (tab === 'sent' && f.result) q.result = f.result;
    return q;
  }
  function chip(label, on, attrs, sv) {
    return '<button type="button" class="chip' + (sv ? ' sv-' + sv : '') + '" aria-pressed="' + !!on + '" ' + attrs + '>' + (sv ? '<span class="dt"></span>' : '') + esc(label) + '</button>';
  }
  function openSheet(state, apply) {
    PF.haptic.tap();
    var draft = { level: state.f.level, source: state.f.source, broker: state.f.broker, brokerName: state.f.brokerName, since: state.f.since, result: state.f.result };
    var brokers = null, picking = false;
    UI.sheet('Bộ lọc', function (body, sh) {
      body.classList.add('adm-ops-sheet');
      function grp(t, chips) { return '<div class="sg"><div class="sg__t">' + esc(t) + '</div><div class="sg__c">' + chips.join('') + '</div></div>'; }
      function paint() {
        var mg = [chip('Mọi môi giới', !draft.broker, 'data-k="broker" data-v=""'), chip('Chỉ hệ thống', draft.broker === 'none', 'data-k="broker" data-v="none"')];
        if (draft.broker && draft.broker !== 'none') mg.push(chip(draft.brokerName || draft.broker, true, 'data-k="broker" data-v="' + esc(draft.broker) + '" data-n="' + esc(draft.brokerName || '') + '"'));
        mg.push(chip('Chọn môi giới ▾', false, 'data-pick'));
        if (picking) {
          if (brokers === null) mg.push('<span class="sg__t">Đang tải…</span>');
          else brokers.forEach(function (b) {
            if (String(b.broker_id) !== String(draft.broker)) mg.push(chip(b.broker_name || 'Môi giới ' + b.broker_id, false, 'data-k="broker" data-v="' + esc(b.broker_id) + '" data-n="' + esc(b.broker_name || '') + '"'));
          });
        }
        body.innerHTML =
          grp('Mức độ', [chip('Mọi mức', !draft.level, 'data-k="level" data-v=""')].concat(LEVELS.map(function (l) { return chip(LEVEL[l], draft.level === l, 'data-k="level" data-v="' + l + '"', l); }))) +
          grp('Nguồn', [chip('Mọi nguồn', !draft.source, 'data-k="source" data-v=""')].concat(SOURCES.map(function (s) { return chip(SOURCE[s], draft.source === s, 'data-k="source" data-v="' + s + '"'); }))) +
          grp('Môi giới', mg) +
          grp('Thời gian', [chip('Mọi lúc', !draft.since, 'data-k="since" data-v=""')].concat(Object.keys(SINCE).map(function (s) { return chip(SINCE[s], draft.since === s, 'data-k="since" data-v="' + s + '"'); }))) +
          (state.tab === 'sent' ? grp('Kết quả', [chip('Tất cả', !draft.result, 'data-k="result" data-v=""'), chip('Gửi được', draft.result === 'ok', 'data-k="result" data-v="ok"'), chip('Gửi lỗi', draft.result === 'fail', 'data-k="result" data-v="fail"')]) : '') +
          '<div class="acts"><button type="button" class="btn" data-reset>Xóa bộ lọc</button><button type="button" class="btn btn--primary" data-apply>Áp dụng</button></div>';
      }
      paint();
      body.addEventListener('click', function (e) {
        var b = e.target.closest('button'); if (!b) return;
        if (b.hasAttribute('data-pick')) {
          picking = !picking; PF.haptic.select(); paint();
          if (picking && brokers === null) {
            API.adminOps({ tab: 'mg', since: draft.since || '' }).then(function (d) {
              brokers = (d.items || []).filter(function (g) { return g.broker_id; }); if (picking) paint();
            }, function () { brokers = []; if (picking) paint(); });
          }
          return;
        }
        if (b.hasAttribute('data-k')) {
          var k = b.getAttribute('data-k');
          draft[k] = b.getAttribute('data-v');
          if (k === 'broker') { draft.brokerName = b.getAttribute('data-n') || ''; picking = false; }
          PF.haptic.select(); paint(); return;
        }
        if (b.hasAttribute('data-reset')) { draft = { level: '', source: '', broker: '', brokerName: '', since: '', result: '' }; picking = false; PF.haptic.select(); paint(); return; }
        if (b.hasAttribute('data-apply')) { sh.close(); apply(draft); }
      });
    });
  }

  /* ---------------------------------------------------------------- danh sach */
  var EMPTY_F = { level: '', source: '', broker: '', brokerName: '', since: '', result: '' };
  App.route('/admin/ops', 'Nhật ký vận hành', function (ctx) {
    var state = { tab: 'open', f: Object.assign({}, EMPTY_F), openN: null };
    ctx.el.innerHTML = shell('<h1 class="sr-only">Nhật ký vận hành</h1><div class="adm-ops__tabs" role="tablist" data-tabs></div><div data-head></div><div data-body></div>');
    var tabsEl = ctx.el.querySelector('[data-tabs]'), headEl = ctx.el.querySelector('[data-head]'), bodyEl = ctx.el.querySelector('[data-body]');
    function paintTabs() {
      tabsEl.innerHTML = TABS.map(function (t) {
        return '<button type="button" class="adm-ops__tab" role="tab" data-tab="' + t[0] + '" aria-selected="' + (t[0] === state.tab) + '">' + esc(t[1]) +
          (t[0] === 'open' && state.openN != null ? '<em>' + nf.format(state.openN) + '</em>' : '') + '</button>';
      }).join('');
    }
    function paintHead(d) {
      var n = activeCount(state.f, state.tab), total = d ? (state.tab === 'sent' ? (d.items || []).length : d.total) : null;
      var label = { open: ' sự kiện đang mở', all: ' sự kiện', mg: ' môi giới có sự kiện', sent: ' tin bot ops đã gửi' }[state.tab];
      if (state.tab === 'mg' && d) total = (d.items || []).filter(function (g) { return g.broker_id; }).length;
      headEl.innerHTML = '<div class="adm-ops__cnt"><span>' + (total == null ? '' : '<b>' + nf.format(total) + '</b>' + esc(label) + ' · giờ Việt Nam') + '</span>' +
        '<button type="button" class="adm-ops__fbtn' + (n ? ' is-on' : '') + '" data-filter aria-label="Bộ lọc' + (n ? ', đang bật ' + n : '') + '">' + FUNNEL + 'Lọc' + (n ? ' · ' + n : '') + '</button></div>' +
        (function () {
          var c = chipsOf(state.f, state.tab);
          return c.length ? '<div class="adm-ops__achips">' + c.map(function (x) {
            return '<button type="button" class="adm-ops__achip" data-x="' + x[0] + '" aria-label="Bỏ lọc ' + esc(x[1]) + '">' + esc(x[1]) + '<span class="x" aria-hidden="true">×</span></button>';
          }).join('') + '</div>' : '';
        })();
    }
    function render(d) {
      if (d.open_count != null && (!activeCount(state.f, 'open') || state.openN == null)) { state.openN = activeCount(state.f, 'open') ? state.openN : d.open_count; }
      paintTabs(); paintHead(d);
      var items = d.items || [];
      if (!items.length) {
        return activeCount(state.f, state.tab)
          ? UI.msg('search', 'Không có sự kiện khớp bộ lọc', 'Bỏ bớt bộ lọc để xem thêm.')
          : UI.msg('list' in UI.ICON ? 'list' : 'clipboard', 'Chưa có sự kiện nào', 'Mỗi lỗi hoặc cảnh báo của hệ thống sẽ được ghi ở đây.');
      }
      var html;
      if (state.tab === 'all') html = byDay(items);
      else if (state.tab === 'mg') html = '<div class="adm-ops__card">' + items.map(mgRow).join('') + '</div>';
      else if (state.tab === 'sent') html = '<div class="adm-ops__card">' + items.map(sentRow).join('') + '</div>';
      else html = '<div class="adm-ops__card">' + items.map(evRow).join('') + '</div>';
      return html + (d.more ? '<p class="adm-ops__note">Chỉ hiển thị 200 mục mới nhất; dùng Lọc để xem các mục cũ hơn.</p>' : '');
    }
    var loader = UI.load(bodyEl, function () { return API.adminOps(query(state.tab, state.f)); }, render,
      { what: 'nhật ký vận hành', skeleton: SKELETON, errorHtml: function (e) { paintTabs(); headEl.innerHTML = ''; return failHtml(e); } });
    function reload() { headEl.innerHTML = ''; return loader.reload(); }
    paintTabs();
    ctx.el.addEventListener('click', function (e) {
      var t = e.target.closest('[data-tab]');
      if (t) { var v = t.getAttribute('data-tab'); if (v !== state.tab) { PF.haptic.select(); state.tab = v; paintTabs(); reload(); } return; }
      if (e.target.closest('[data-filter]')) { openSheet(state, function (draft) { state.f = draft; reload(); }); return; }
      var x = e.target.closest('[data-x]');
      if (x) { PF.haptic.select(); var k = x.getAttribute('data-x'); state.f[k] = ''; if (k === 'broker') state.f.brokerName = ''; reload(); return; }
      var mg = e.target.closest('[data-mg]');
      if (mg) {   /* dong moi gioi: sang tab Tat ca, loc theo moi gioi do (Hệ thống = Chỉ hệ thống) */
        PF.haptic.select(); state.tab = 'all'; state.f.broker = mg.getAttribute('data-mg');
        state.f.brokerName = state.f.broker === 'none' ? '' : mg.getAttribute('data-mg-name'); paintTabs(); reload();
      }
    });
    return { buttons: function () { return {}; } };
  });

  /* ---------------------------------------------------------------- chi tiet */
  var TECH = { signal: 'Tín hiệu', key: 'Khoá', target: 'Đối tượng', kind: 'Loại lỗi', step: 'Bước', detail: 'Chi tiết', source: 'Nơi ghi',
    module: 'Module', status: 'Mã HTTP', ref: 'Mã tham chiếu', send_error: 'Lỗi gửi', day: 'Ngày', n: 'Số lần' };
  function stepHtml(cls, icon, title, sub, ts) {
    return '<div class="adm-ops__step' + (cls ? ' adm-ops__step--' + cls : '') + '"><span class="adm-ops__stic">' + ic(icon, 16) + '</span>' +
      '<span class="adm-ops__b"><b>' + esc(title) + '</b><span>' + esc(sub) + '</span></span>' +
      (ts ? '<span class="adm-ops__stt">' + esc(hm(ts)) + '<small>' + esc(dayName(ts)) + '</small></span>' : '<span class="adm-ops__stt"></span>') + '</div>';
  }
  function stepsHtml(d) {
    return (d.steps || []).map(function (s) {
      if (s.step === 'created') return stepHtml(d.level === 'crit' || d.level === 'error' ? 'bad' : '', 'alert', 'Tạo', 'Hệ thống ghi nhận sự kiện', s.at);
      if (s.step === 'notified') return stepHtml(s.delivered === 'ok' ? '' : 'bad', 'send', 'Báo',
        (s.topic ? 'Bot ops nhắn cho Khanh (chủ đề ' + (TOPIC[s.topic] || s.topic) + '), ' : 'Bot nhắn cho Khanh, ') + (s.delivered === 'ok' ? 'gửi được' : 'gửi lỗi'), s.at);
      if (s.step === 'action') return stepHtml(s.ok ? '' : 'bad', 'user', 'Khanh bấm', 'Khanh bấm «' + (s.label || s.action) + '»' + (s.ok ? '' : ', thao tác thất bại (' + (s.result || '?') + ')'), s.at);
      if (s.step === 'closed') {
        var sub = s.how === 'auto' ? 'Tự đóng: không còn tín hiệu' : s.how === 'dismissed' ? 'Khanh bấm «Bỏ qua»' : 'Đã xử lý bằng nút «' + (s.label || s.action || '?') + '»';
        return stepHtml('ok', 'check', 'Xử lý', sub, s.at);
      }
      return '';
    }).join('');
  }
  function relRow(e, withSource) {
    var path = '/admin/ops/' + encodeURIComponent(e.id), st = STATE[e.state];
    var sub = [relWhen(e.at)];
    if (withSource) sub.push(SOURCE[e.source] || e.source);
    if (st) sub.push(st[0]);
    return '<a class="adm-ops__rel ' + sevCls(e.level) + '" href="' + U3.href(path) + '" data-go="' + esc(path) + '"><span class="adm-ops__sev"></span>' +
      '<span class="adm-ops__b"><b>' + esc(e.title) + '</b><span>' + esc(sub.join(' · ')) + '</span></span><span class="adm-ops__chev">' + ic('chevron', 16) + '</span></a>';
  }
  function detailHtml(d) {
    var meta = [LEVEL[d.level] || d.level, who(d), whenLong(d.at)].join(' · ');
    var h = '<div class="adm-ops__dh ' + sevCls(d.level) + '"><span class="adm-ops__sev"></span><h1>' + esc(d.title) + '</h1></div>' +
      '<div class="adm-ops__dmeta">' + pill(d.state) + '<span class="adm-ops__src">' + esc(SOURCE[d.source] || d.source) + '</span><span class="t">' + esc(meta) + '</span></div>';
    var pm = '', pt = '', ps = '', pr = '', pl = '';
    (d.messages || []).forEach(function (m) {
      pm += '<div class="adm-ops__sech"><span>Tin đã gửi cho Khanh</span><small>' + esc((m.topic ? 'Chủ đề ' + (TOPIC[m.topic] || m.topic) + ' · ' : '') + hm(m.at)) + '</small></div>' +
        '<div class="adm-ops__card"><p class="adm-ops__msg">' + esc(m.text) + '</p>' +
        (m.delivered === 'fail' ? '<div class="adm-ops__mask" style="color:var(--b-urgent)">Gửi thất bại: ' + esc(m.send_error || '?') + '</div>' : '') +
        '<div class="adm-ops__mask">' + EYEOFF + '<span>Đã che: token hiện ***, số điện thoại hiện 090***.</span></div></div>';
    });
    if ((d.tech || []).length) {
      pt += '<div class="adm-ops__sech"><span>Chi tiết kỹ thuật</span></div><div class="adm-ops__card">' + d.tech.map(function (kv) {
        return '<div class="adm-ops__kv"><span>' + esc(TECH[kv.k] || kv.k) + '</span><b>' + esc(kv.v) + '</b></div>';
      }).join('') + '</div>';
    }
    ps += '<div class="adm-ops__sech"><span>Diễn biến</span></div><div class="adm-ops__steps">' + stepsHtml(d) + '</div>';
    var same = d.related_kind || [], near = d.related_broker || [];
    pr += '<div class="adm-ops__sech"><span>Sự kiện liên quan</span></div><div class="adm-ops__card"><div class="adm-ops__relh">Cùng loại</div>' +
      (same.length ? same.map(function (e) { return relRow(e, false); }).join('') : '<div class="adm-ops__relnone">Không có</div>');
    if (d.broker_id) {
      pr += '<div class="adm-ops__relh adm-ops__relh--2">Cùng môi giới, ±10 phút</div>' +
        (near.length ? near.map(function (e) { return relRow(e, true); }).join('') : '<div class="adm-ops__relnone">Không có</div>');
    }
    pr += '</div>';
    if (d.broker_id) {
      var bp = '/admin/brokers/' + encodeURIComponent(d.broker_id);
      var tp = d.request_id ? '/admin/timeline/' + encodeURIComponent(d.request_id) + '/' + encodeURIComponent(d.broker_id) : '/admin/timeline/broker/' + encodeURIComponent(d.broker_id);
      pl += '<div class="adm-ops__sech"><span>Thông tin liên quan</span></div><div class="adm-ops__card">' +
        '<a class="adm-ops__link" href="' + U3.href(bp) + '" data-go="' + esc(bp) + '"><span class="adm-ops__ic">' + ic('users', 18) + '</span><span class="adm-ops__b"><b>Xem môi giới</b><span>' + esc(who(d)) + ' · hồ sơ, gói, lần cuối dùng bot</span></span><span class="adm-ops__chev">' + ic('chevron', 18) + '</span></a>' +
        '<a class="adm-ops__link" href="' + U3.href(tp) + '" data-go="' + esc(tp) + '"><span class="adm-ops__ic">' + ic('clock', 18) + '</span><span class="adm-ops__b"><b>Dòng thời gian</b><span>Các bước tương tác giữa môi giới này và khách</span></span><span class="adm-ops__chev">' + ic('chevron', 18) + '</span></a></div>';
    }
    /* ADMINWIDE 07/12: khung rộng chia hai cột theo mẫu 08 — trái: tin đã gửi + diễn biến; phải: chi tiết kỹ thuật + liên quan + mở thêm. Khung hẹp giữ thứ tự cũ. */
    if (document.documentElement.getAttribute('data-shell') === 'wide') {
      h += '<div class="adm-ops__col">' + pm + ps + '</div><div class="adm-ops__col">' + pt + pr + pl + '</div>';
    } else h += pm + pt + ps + pr + pl;
    return h + '<p class="adm-ops__note">Chỉ xem. Để xử lý, dùng nút trên tin nhắn của bot ops.</p>';
  }
  var SK_DETAIL = UI.skWrap('<div style="margin:10px 4px">' + UI.sb('80%', 22) + UI.sb('50%', 12, 'margin-top:12px') + '</div><div class="adm-ops__card" style="margin-top:18px;padding:14px">' +
    UI.sb('95%', 12) + UI.sb('88%', 12, 'margin-top:8px') + UI.sb('60%', 12, 'margin-top:8px') + '</div><div class="adm-ops__card" style="margin-top:18px">' + SK_ROWS.split('</div>').slice(0, 3).join('</div>') + '</div>');

  App.route('/admin/ops/:id', 'Chi tiết sự kiện', function (ctx) {
    ctx.el.innerHTML = shell('<div data-o-one></div>');
    var id = ctx.params.id;
    UI.load(ctx.el.querySelector('[data-o-one]'), function () { return API.adminOpsOne(id); }, function (d) {
      if (d && d.redirect) { App.replace('/admin/ops/' + encodeURIComponent(d.redirect)); return SK_DETAIL; }
      return detailHtml(d);
    }, { what: 'sự kiện', skeleton: SK_DETAIL, errorHtml: failHtml });
    return { buttons: function () { return {}; } };
  });
})();
