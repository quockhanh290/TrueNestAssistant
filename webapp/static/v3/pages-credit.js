/* TrueNest v3: nạp credit quảng cáo (/v3/credit).
 * Dữ liệu và kiểm tra ở máy chủ; trang chỉ vẽ bốn trạng thái và gửi một ảnh thô qua lớp API. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp;
  var PF = window.TrueNestPlatform, U3 = window.TrueNestUI3, esc = UI.esc;
  /* BROKER-EN lượt 2 (Khanh duyệt 09/12): mọi trạng thái. Chữ qua T()/TN(); đại từ ghi cứng đổi sang __ADDRESS__ (UI.addressText). */
  var T = UI.T || function (s, o) { return o ? String(s).replace(/\{(\w+)\}/g, function (m, k) { return k in o ? String(o[k]) : m; }) : String(s); };
  var TN = UI.TN || function (s, n, o) { return T(s, Object.assign({ n: n }, o || {})); };
  var AT = UI.addressText || function (s) { return T(s); };

  var WORDS = {
    intro: T('Nạp credit quảng cáo: 1 credit = quảng cáo 1 căn tới 1 khách đang chờ = {gia} ₫. Credit không hết hạn.'),
    transfer: T('Chuyển khoản tới'),
    pick: T('Chọn ảnh chuyển khoản'),
    pickSub: T('Chỉ 1 ảnh chụp màn hình giao dịch.'),
    send: T('Gửi ảnh chuyển khoản'),
    wait: T('Đã gửi ảnh chuyển khoản, chờ duyệt'),
    closed: T('Chưa mở nạp credit'),
    closedBody: T('Hiện TrueNest chưa mở quảng cáo căn ạ.')
  };
  function money(v) { return String(Math.round(Number(v) || 0)).replace(/\B(?=(\d{3})+(?!\d))/g, '.'); }
  function svg(d, s) { return '<svg width="' + s + '" height="' + s + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + d + '</svg>'; }
  var IC = {
    tick: svg('<path d="M20 6 9 17l-5-5" />', 14),
    photo: svg('<rect width="18" height="18" x="3" y="3" rx="2" ry="2" /> <circle cx="9" cy="9" r="2" /> <path d="m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21" />', 24),
    copy: svg('<rect width="14" height="14" x="8" y="8" rx="2" ry="2" /> <path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2" />', 14),
    lock: svg('<rect width="18" height="11" x="3" y="11" rx="2" ry="2" /> <path d="M7 11V7a5 5 0 0 1 10 0v4" />', 30),
    wifi: svg('<path d="M12 20h.01" /> <path d="M8.5 16.429a5 5 0 0 1 7 0" /> <path d="M5 12.859a10 10 0 0 1 5.17-2.69" /> <path d="M19 12.859a10 10 0 0 0-2.007-1.523" /> <path d="M2 8.82a15 15 0 0 1 4.177-2.643" /> <path d="M22 8.82a15 15 0 0 0-11.288-3.764" /> <path d="m2 2 20 20" />', 30)
  };
  function skeleton() {
    return '<div class="v3-pay__sk" role="status" aria-label="' + esc(T('Đang tải')) + '"><i style="height:30px;width:70%"></i><i style="height:60px"></i><i style="height:150px"></i><i style="height:130px"></i></div>';
  }
  function center(ic, title, text, extra, role) {
    return '<div class="v3-pay__center"' + (role ? ' role="' + role + '"' : '') + '><div class="v3-pay__big">' + ic + '</div><h2>' + esc(title) + '</h2>' +
      (text ? '<p>' + esc(text) + '</p>' : '') + (extra || '') + '</div>';
  }
  function errorHtml(e) {
    if (e && e.status === 401) return center(IC.lock, T('Phiên đã hết hạn'), T('Đóng app rồi mở lại từ Telegram để tiếp tục.'), '', 'alert');
    if (e && e.status && e.status !== 0 && e.status < 500 && e.status !== 408) return U3.fix(UI.errorState(e, T('credit quảng cáo')));
    return center(IC.wifi, T('Không tải được'), T('Kiểm tra kết nối mạng rồi thử lại.'), '<button type="button" class="tn-btn v3-pay__retry" data-retry>' + esc(T('Thử lại')) + '</button>', 'alert');
  }

  App.route('/credit', T('Nạp credit quảng cáo'), function (ctx) {
    var data = null, selected = 0, file = null, busy = false, sent = null, handle;
    ctx.el.innerHTML = '<div class="tn-page v3-page v3-pay" data-credit><div data-credit-box></div><input type="file" accept="image/jpeg,image/png,image/webp" hidden data-credit-file></div>';
    var box = ctx.el.querySelector('[data-credit-box]'), input = ctx.el.querySelector('[data-credit-file]');

    function repaint() { box.innerHTML = view(); App.refreshChrome(); }
    function line(label, value, mono, copy) {
      if (!value) return '';
      return '<div class="v3-pay__bk"><span class="v3-pay__bl">' + esc(label) + '</span><span class="v3-pay__bv' + (mono ? ' is-num' : '') + '">' + esc(value) + '</span>' +
        (copy ? '<button type="button" class="v3-pay__cp" data-copy="' + esc(copy) + '">' + IC.copy + esc(T('Chép')) + '</button>' : '') + '</div>';
    }
    function transfer() {
      var t = data.transfer || {}, inner;
      if (!t.configured) inner = '<div class="v3-pay__miss">' + esc(T('Thông tin chuyển khoản chưa cấu hình. Liên hệ admin để nhận số tài khoản.')) + '</div>';
      else inner = '<div class="v3-pay__bank">' + (t.account_no ? line(T('Ngân hàng'), t.bank, false, '') + line(T('Số tài khoản'), t.account_no, true, t.account_no) + line(T('Chủ tài khoản'), t.holder, false, '') : line(T('Chuyển khoản'), t.bank_text, false, '')) + line(T('Nội dung'), t.note, true, t.note) + '</div>';
      return '<div class="v3-pay__gh">' + WORDS.transfer + '</div><div class="v3-pay__card">' + inner + '</div>';
    }
    function choices() {
      return '<div class="v3-pay__gh">' + esc(T('Chọn số credit')) + '</div><div class="v3-pay__card" role="radiogroup">' + (data.options || []).map(function (o) {
        var on = Number(o.amount_vnd) === Number(selected);
        return '<button type="button" class="v3-pay__fee" data-choice="' + o.amount_vnd + '" role="radio" aria-checked="' + on + '"><span class="v3-credit__radio" aria-hidden="true">' + (on ? IC.tick : '') + '</span><b>' + esc(money(o.amount_vnd) + ' ₫') + '</b><span class="v3-credit__homes">' + esc(TN('{n} căn', o.credits)) + '</span></button>';
      }).join('') + '</div>';
    }
    function picker() {
      if (!file) return '<button type="button" class="v3-pay__up" data-pick><span class="v3-pay__ui">' + IC.photo + '</span><span class="v3-pay__ut"><b>' + WORDS.pick + '</b><span>' + WORDS.pickSub + '</span></span></button>';
      return '<div class="v3-pay__pv"><span class="v3-pay__ui">' + IC.photo + '</span><div class="v3-pay__pb"><b>' + esc(file.name || T('ảnh chuyển khoản')) + '</b><span>' + esc(T('1 ảnh · {amount} ₫', { amount: money(selected) })) + '</span><button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-pick>' + esc(T('Đổi ảnh')) + '</button></div></div>';
    }
    function waiting(p) {
      return '<h1 class="v3-pay__h1">' + esc(WORDS.wait) + '</h1><p class="v3-pay__sub"><span class="v3-pay__pill">' + esc(T('Chờ duyệt')) + '</span></p>' +
        '<ol class="v3-pay__steps"><li class="is-ok"><span class="v3-pay__n">1</span><div><b>' + esc(T('Đã gửi ảnh chuyển khoản')) + '</b><span>' + esc(TN('{amount} ₫ = {credits} credit', p.credits, { amount: money(p.amount_vnd), credits: p.credits })) + '</span></div></li>' +
        '<li class="is-on"><span class="v3-pay__n">2</span><div><b>' + esc(T('Chờ bên em duyệt')) + '</b><span>' + esc(AT('Duyệt xong em nhắn __ADDRESS__ ngay trong bot.')) + '</span></div></li>' +
        '<li><span class="v3-pay__n">3</span><div><b>' + esc(T('Credit được cộng')) + '</b><span>' + esc(T('Số dư hiện ở Hồ sơ, dòng Credit quảng cáo.')) + '</span></div></li></ol>' +
        '<div class="v3-pay__hint"><span>' + esc(AT('Trong lúc chờ duyệt, __ADDRESS__ vẫn quảng cáo căn bằng số dư hiện có.')) + '</span></div>';
    }
    function view() {
      var pending = sent || (data && data.pending);
      if (pending) return waiting(pending);
      if (data.closed_reason) return center(IC.lock, WORDS.closed, data.closed_reason === 'paysafe' ? '' : WORDS.closedBody, '<button type="button" class="tn-btn tn-btn--soft v3-credit__home" data-home>' + esc(T('Về trang chính')) + '</button>', 'status');
      return '<h1 class="sr-only">' + esc(T('Nạp credit quảng cáo')) + '</h1><p class="v3-pay__sub">' + esc(WORDS.intro.replace('{gia}', money(data.price_vnd))) + '</p>' + choices() + transfer() + picker();
    }
    function pick() { if (busy) return; PF.haptic.tap(); input.value = ''; input.click(); }
    function send() {
      if (!file || !selected || busy) return;
      busy = true; PF.haptic.tap(); repaint();
      API.creditTopup(selected, file).then(function (r) {
        busy = false; sent = { amount_vnd: r.amount_vnd, credits: r.credits }; file = null; PF.haptic.success(); repaint();
      }, function (e) {
        busy = false; PF.haptic.error();
        if (e && e.status === 409) { handle.reload(); return; }
        UI.toast(T((e && e.message) || 'Chưa gửi được ảnh, thử lại giúp em.')); repaint();
      });
    }
    input.addEventListener('change', function () { file = input.files && input.files[0] || null; repaint(); });
    box.addEventListener('click', function (ev) {
      var choice = ev.target.closest('[data-choice]');
      if (choice) { selected = Number(choice.getAttribute('data-choice')); PF.haptic.select(); repaint(); return; }
      var cp = ev.target.closest('[data-copy]');
      if (cp) { PF.haptic.tap(); PF.copyText(cp.getAttribute('data-copy')).then(function (ok) { if (ok) { PF.haptic.success(); UI.toast(T('Đã chép')); } else { PF.haptic.error(); UI.toast(AT('Không chép được, __ADDRESS__ giữ lâu vào số để chép tay nhé.')); } }); return; }
      if (ev.target.closest('[data-home]')) { PF.haptic.tap(); App.go('/'); return; }
      if (ev.target.closest('[data-pick]')) pick();
    });
    handle = UI.load(box, function () { return API.credit(); }, function (d) {
      data = d;
      if (!selected && d.options && d.options.length) selected = d.options[0].amount_vnd;
      return view();
    }, { what: T('credit quảng cáo'), skeleton: skeleton(), errorHtml: errorHtml,
      onData: function () { App.refreshChrome(); }, onError: function () { data = null; App.refreshChrome(); } });
    return {
      buttons: function () {
        if (!data) return {};
        if (sent || data.pending) return { main: { text: T('Về trang chính'), onClick: function () { App.go('/'); } } };
        if (data.closed_reason) return {};
        return { main: { text: busy ? T('Đang gửi ảnh…') : WORDS.send, onClick: send, loading: busy, disabled: busy || !file } };
      }
    };
  });
})();
