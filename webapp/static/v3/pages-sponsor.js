/* TrueNest v3 - SPONSOR2 (07/12): môi giới chọn MỘT căn để quảng cáo cho một khách đang chờ (/v3/sponsor/:mr).
 * Mẫu duyệt: ảnh 07, 07b, 08, 10b, 11a-d. Luật (đủ chỗ tự nhiên, ô tích của khách, 3 căn, 1 căn/MG, số dư) ở máy chủ;
 * trang chỉ vẽ bốn trạng thái và gọi API.sponsorPick / API.sponsorSend. Hỏi lại trước khi giữ credit bằng showConfirm (PF.confirm).
 * Nút đáy: «Quảng cáo căn này» khi đã chọn, «Nạp credit» khi hết số dư. Màu chỉ qua token (sponsor3.css). */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp;
  var PF = window.TrueNestPlatform, U3 = window.TrueNestUI3, esc = UI.esc;
  /* BROKER-EN 10/12: chữ tiếng Việt là khoá của bảng en (webapp/broker_text.py); đang tiếng Việt hoặc thiếu bảng thì T() trả nguyên câu Việt. */
  var T = UI.T, TN = UI.TN, SV = UI.sv, EN_ = UI.lang && UI.lang() === 'en';

  var WORDS = {
    balance: 'Số dư khả dụng',
    send: 'Quảng cáo căn này',
    topup: 'Nạp credit',
    edit: 'Sửa căn',
    empty: 'Các căn còn thiếu thông tin. Bổ sung là quảng cáo được.',
    closedTitle: 'Chưa mở nạp credit',
    closedBody: 'Hiện TrueNest chưa mở quảng cáo căn ạ.'
  };
  /* Lý do máy chủ từ chối, bằng chữ của màn (không có câu duyệt riêng: nói đúng việc đang xảy ra). */
  var STATES = {
    renter_off: 'Khách này không nhận căn quảng cáo.',
    natural_open: 'Yêu cầu này vẫn còn chỗ cho các đề xuất thông thường nên chưa thể gửi căn quảng cáo.',
    already_sent: '__ADDRESS__ đã quảng cáo một căn cho khách này rồi.',
    cap_full: 'Khách này đã nhận đủ 3 căn quảng cáo.',
    not_found: 'Yêu cầu này không còn nữa.'
  };

  function svg(d, s) { return '<svg width="' + s + '" height="' + s + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + d + '</svg>'; }
  var IC = {
    tick: svg('<path d="M20 6 9 17l-5-5"/>', 14),
    photo: svg('<rect width="18" height="18" x="3" y="3" rx="2" ry="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21"/>', 22),
    user: svg('<path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>', 22),
    warn: svg('<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>', 14),
    info: svg('<circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/>', 18),
    lock: svg('<rect width="18" height="11" x="3" y="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>', 30),
    wifi: svg('<path d="M12 20h.01"/><path d="M8.5 16.429a5 5 0 0 1 7 0"/><path d="M5 12.859a10 10 0 0 1 5.17-2.69"/><path d="M19 12.859a10 10 0 0 0-2.007-1.523"/><path d="M2 8.82a15 15 0 0 1 4.177-2.643"/><path d="M22 8.82a15 15 0 0 0-11.288-3.764"/><path d="m2 2 20 20"/>', 30)
  };
  function cap(text) { text = String(text || ''); return text.charAt(0).toUpperCase() + text.slice(1); }
  function price(v) { return UI.fmtPrice ? (UI.fmtPrice(v) || '—') : '—'; }
  function skeleton() {
    return '<div class="v3-sp__sk" role="status" aria-label="' + esc(T('Đang tải')) + '"><i style="height:64px"></i><i style="height:24px;width:50%"></i><i style="height:110px"></i><i style="height:110px"></i><i style="height:110px"></i></div>';
  }
  function center(ic, title, text, extra, role) {
    return '<div class="v3-pay__center"' + (role ? ' role="' + role + '"' : '') + '><div class="v3-pay__big">' + ic + '</div><h2>' + esc(title) + '</h2>' +
      (text ? '<p>' + esc(text) + '</p>' : '') + (extra || '') + '</div>';
  }
  function errorHtml(e) {
    if (e && e.status === 401) return center(IC.lock, T('Phiên đã hết hạn'), T('Đóng Mini App rồi mở lại từ Telegram để tiếp tục.'), '', 'alert');
    if (e && e.status === 403) return center(IC.lock, T(WORDS.closedTitle), T(WORDS.closedBody), '<button type="button" class="tn-btn tn-btn--soft" data-home>' + esc(T('Về trang chính')) + '</button>', 'status');
    if (e && e.status && e.status !== 0 && e.status < 500 && e.status !== 408) return U3.fix(UI.errorState(e, 'căn quảng cáo'));
    return center(IC.wifi, T('Không tải được'), T('Kiểm tra kết nối mạng rồi thử lại.'), '<button type="button" class="tn-btn v3-pay__retry" data-retry>' + esc(T('Thử lại')) + '</button>', 'alert');
  }

  /* Câu máy chủ ghép sẵn (bản Việt): dòng phụ của căn, dòng khách vào ở. Tiếng Việt giữ nguyên từng byte. */
  function metaText(text) {
    if (!EN_) return text;
    return String(text || '').split(' · ').map(function (part) { return UI.bed(T(part)); }).join(' · ');
  }
  function sinceText(text) {
    if (!EN_) return text;
    return String(text || '').split(' · ').map(function (part) {
      var m = /^Vào ở từ (\d{2})\/(\d{2})$/.exec(part);
      if (m) return T('Vào ở từ {date}', { date: UI.isoDay('2000-' + m[2] + '-' + m[1]).replace(/ 2000$/, '') });
      m = /^thuê (\d+) tháng$/.exec(part);
      return m ? T('thuê {n} tháng', { n: m[1] }) : part;
    }).join(' · ');
  }

  App.route('/sponsor/:mr', T('Quảng cáo căn cho khách'), function (ctx) {
    var data = null, picked = null, busy = false, handle;
    ctx.el.innerHTML = '<div class="tn-page v3-page v3-sp" data-sponsor><div data-sponsor-box></div></div>';
    var box = ctx.el.querySelector('[data-sponsor-box]');

    function repaint() { box.innerHTML = view(); App.refreshChrome(); }
    function row(item) {
      var on = picked === item.id, off = !item.ok;
      return '<button type="button" class="v3-sp__row' + (off ? ' is-off' : '') + '" data-listing="' + esc(item.id) + '" role="radio" aria-checked="' + on + '"' + (off ? ' aria-disabled="true"' : '') + '>' +
        '<span class="v3-sp__radio" aria-hidden="true">' + (on ? IC.tick : '') + '</span>' +
        '<span class="v3-sp__thumb" aria-hidden="true">' + IC.photo + '</span>' +
        '<span class="v3-sp__body"><b>' + esc(EN_ ? UI.titleText(item.title || '') : (item.title || '')) + '</b><span>' + esc(item.place_text || '') + '</span><span>' + esc(metaText(item.meta_text || '')) + '</span>' +
        (off ? '<span class="v3-sp__gap">' + IC.warn + esc(SV(item.missing_text || '')) + '</span>' : '') + '</span>' +
        '<span class="v3-sp__price">' + esc(price(item.price_vnd)) + '</span></button>';
    }
    function view() {
      var state = data.state, rows = data.listings || [];
      if (state !== 'ok' && state !== 'no_credit') return center(IC.info, T('Chưa quảng cáo được'), UI.addressText(STATES[state] || ''), '', 'status');
      var head = data.summary ? '<div class="v3-sp__req"><span class="v3-sp__ava" aria-hidden="true">' + IC.user + '</span><span class="v3-sp__reqt"><b>' + esc(T('Khách cần {summary}', { summary: EN_ ? UI.reqText(data.summary) : data.summary })) + '</b>' + (data.since_text ? '<span>' + esc(sinceText(data.since_text)) + '</span>' : '') + '</span></div>' : '';
      var bal = '<div class="v3-sp__bal"><span>' + esc(T(WORDS.balance)) + '</span><b>' + esc(TN('{n} credit', data.available)) + '</b></div>';
      var warn = state === 'no_credit' ? '<p class="v3-sp__warn" role="status">' + IC.info + '<span>' + esc(SV(cap(data.pn || 'anh/chị') + ' đã hết credit quảng cáo. Nạp thêm để quảng cáo căn này.')) + '</span></p>' : '';
      if (!rows.length) return head + bal + warn + '<div class="v3-pay__center" role="status"><h2>' + esc(T(WORDS.empty)) + '</h2><button type="button" class="tn-btn tn-btn--soft" data-edit>' + esc(T(WORDS.edit)) + '</button></div>';
      return head + bal + warn + '<div class="v3-sp__list" role="radiogroup">' + rows.map(row).join('') + '</div>';
    }
    function send() {
      if (!picked || busy) return;
      var left = Math.max(0, Number(data.available) - 1);
      PF.haptic.tap();
      PF.confirm(T('Quảng cáo căn này cho khách? Em giữ 1 credit; chỉ trừ khi khách mở xem căn. Số dư khả dụng còn {n}.', { n: left }), function (ok) {
        if (!ok) return;
        busy = true; App.refreshChrome();
        API.sponsorSend(ctx.params.mr, picked).then(function (r) {
          busy = false; PF.haptic.success();
          UI.toast(T('Em đã gửi căn quảng cáo cho khách. Em đang giữ 1 credit, chỉ trừ khi khách mở xem căn. Số dư khả dụng còn {n}.', { n: r.available }));
          App.back ? App.back() : App.go('/');
        }, function (e) {
          busy = false; PF.haptic.error();
          UI.toast(SV((e && e.message) || '') || T('Chưa gửi được. Thử lại giúp em nhé.'));
          handle.reload();
        });
      });
    }
    box.addEventListener('click', function (ev) {
      var item = ev.target.closest('[data-listing]');
      if (item) {
        if (item.getAttribute('aria-disabled') === 'true') return;
        picked = item.getAttribute('data-listing'); PF.haptic.select(); repaint(); return;
      }
      if (ev.target.closest('[data-home]')) { PF.haptic.tap(); App.go('/'); return; }
      if (ev.target.closest('[data-edit]')) { PF.haptic.tap(); App.go('/listings'); }
    });
    handle = UI.load(box, function () { return API.sponsorPick(ctx.params.mr); }, function (d) {
      data = d;
      if (picked && !(d.listings || []).some(function (x) { return x.id === picked && x.ok; })) picked = null;
      return view();
    }, { what: 'căn quảng cáo', skeleton: skeleton(), errorHtml: errorHtml,
      onData: function () { App.refreshChrome(); }, onError: function () { data = null; App.refreshChrome(); } });
    return {
      buttons: function () {
        if (!data) return {};
        if (data.state === 'no_credit') return { main: { text: T(WORDS.topup), onClick: function () { App.go('/credit'); } } };
        if (data.state !== 'ok' || !(data.listings || []).some(function (x) { return x.ok; })) return {};
        return picked ? { main: { text: T(WORDS.send), onClick: send, loading: busy, disabled: busy } } : {};
      }
    };
  });
})();
