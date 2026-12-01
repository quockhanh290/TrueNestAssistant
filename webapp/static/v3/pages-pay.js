/* TrueNest v3 DEBTGATE: man Thanh toan phi (/v3/pay, startapp "pay").
 * Mau: ui/mock-debtgate-2026-12-01/. Dac ta: docs/design/debtgate-spec-2026-12-01.md (cau chu C1-C19).
 * Luat 7 ngay nam o may chu (GET /api/pay); trang chi ve. Mot anh bill tra het moi khoan qua han: POST /api/pay/bill (qua TrueNestAPI).
 * Bon trang thai: dang tai (skeleton), rong (khong con phi qua han), loi mang (Thu lai), 401 (UI.errorState). Mot hanh dong chinh o nut day tu ve. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, U3 = window.TrueNestUI3, esc = UI.esc;

  function svg(d, s) { return '<svg width="' + s + '" height="' + s + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + d + '</svg>'; }
  var IC = {
    photo: svg('<rect x="3.5" y="5" width="17" height="14" rx="2.5"/><circle cx="9" cy="10.5" r="1.5"/><path d="M4 17l5-4 4 3 3-2 4 3"/>', 22),
    copy: svg('<rect x="8" y="8" width="12" height="12" rx="2.5"/><path d="M16 8V6.5A2.5 2.5 0 0013.5 4h-7A2.5 2.5 0 004 6.5v7A2.5 2.5 0 006.5 16H8"/>', 14),
    alert: svg('<path d="M12 4l9 15.5H3z"/><path d="M12 10v4M12 17h.01"/>', 18),
    check: svg('<path d="M5 12.5l4.5 4.5L19 7.5"/>', 18)
  };
  function money(v) { return UI.fmtMoney ? UI.fmtMoney(v) : String(v); }

  function skeleton() {
    return UI.skWrap(UI.sb('100%', 96, 'border-radius:20px;margin-top:8px') + UI.sb('100%', 150, 'border-radius:20px;margin-top:10px') + UI.sb('100%', 130, 'border-radius:20px;margin-top:10px'));
  }

  App.route('/pay', 'Thanh toán phí', function (ctx) {
    var data = null, file = null, previewUrl = '', mode = 'form', errText = '', canForce = false, busy = false, handle;
    ctx.el.innerHTML = '<div class="tn-page v3-page v3-pay" data-pay><div data-pay-box></div><input type="file" accept="image/*" hidden data-pay-file></div>';
    var box = ctx.el.querySelector('[data-pay-box]'), input = ctx.el.querySelector('[data-pay-file]');

    function dropPreview() { if (previewUrl) { try { URL.revokeObjectURL(previewUrl); } catch (e) {} previewUrl = ''; } }
    function pick() { PF.haptic.tap(); input.value = ''; input.click(); }
    function repaint() { box.innerHTML = view(); App.refreshChrome(); }

    function hero() {
      return '<div class="v3-pay__hero"><small>Phí cần thanh toán</small><span class="v3-pay__amt">' + esc(money(data.total_vnd)) + '</span>' +
        '<span class="v3-pay__sm">' + data.count + ' khoản quá hạn' + (data.oldest_overdue_days ? ' · quá ' + data.oldest_overdue_days + ' ngày' : '') + '</span></div>';
    }
    function fees() {
      return '<div class="v3-pay__card">' + (data.deals || []).map(function (d) {
        return '<div class="v3-pay__fee"><div class="v3-pay__fb"><b>' + esc(d.label) + '</b><span>Chốt ' + esc(d.closed_label) + (d.overdue_days > 0 ? ' · <i>quá ' + d.overdue_days + ' ngày</i>' : '') + '</span></div><span class="v3-pay__fa">' + esc(money(d.fee_vnd)) + '</span></div>';
      }).join('') + '</div>';
    }
    function line(label, value, num, copy) {
      if (!value) return '';
      return '<div class="v3-pay__bk"><span class="v3-pay__bl">' + esc(label) + '</span><span class="v3-pay__bv' + (num ? ' is-num' : '') + '">' + esc(value) + '</span>' +
        (copy ? '<button type="button" class="v3-pay__cp" data-copy="' + esc(copy) + '">' + IC.copy + 'Chép</button>' : '') + '</div>';
    }
    function bank() {
      var t = data.transfer || {};
      if (!t.configured) return '<div class="v3-pay__card"><div class="v3-pay__miss">Thông tin chuyển khoản chưa cấu hình. Liên hệ admin để nhận số tài khoản.</div></div>';
      var rows = t.account_no ? line('Ngân hàng', t.bank, false, '') + line('Số tài khoản', t.account_no, true, t.account_no) + line('Chủ tài khoản', t.holder, false, '') : line('Chuyển khoản', t.bank_text, false, '');
      return '<div class="v3-pay__card"><div class="v3-pay__bank">' + rows + line('Nội dung', t.note, true, t.note) + '</div></div>';
    }
    function upload() {
      if (!file) return '<button type="button" class="v3-pay__up" data-pick><span class="v3-pay__ui">' + IC.photo + '</span><span><b>Chọn ảnh bill</b><span>Ảnh chụp màn hình giao dịch, có số tiền và nội dung</span></span></button>';
      return '<div class="v3-pay__pv"><span class="v3-pay__img">' + (previewUrl ? '<img src="' + esc(previewUrl) + '" alt="Ảnh bill đã chọn">' : '') + '</span>' +
        '<div class="v3-pay__pb"><b>Đã chọn ảnh bill</b><span>' + esc(file.name || 'bill') + '</span>' +
        (mode === 'checking' ? '' : '<button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-pick>Đổi ảnh</button>') + '</div></div>';
    }
    function view() {
      if (data.state === 'none' || mode === 'sent') {
        var sent = mode === 'sent';
        return '<h1 class="v3-h1">' + (sent ? 'Đã gửi bill' : 'Không còn phí quá hạn') + '</h1>' +
          '<div class="v3-pay__chk" role="status">' + IC.check + '<span>' + (sent ? 'Admin sẽ xem và báo lại khi xác nhận xong. Tin nháp được giữ cho tới lúc đó.' : 'Không còn khoản phí nào quá hạn. Có thể đăng tin bình thường.') + '</span></div>';
      }
      if (data.state === 'pending') {
        return '<h1 class="v3-h1">Bill đang chờ admin xem</h1>' + hero() + fees() +
          '<div class="v3-pay__chk" role="status"><span class="v3-pay__spin" aria-hidden="true"></span><span>Admin đang xem bill. Xác nhận xong sẽ báo ngay.</span></div>';
      }
      var h = '<h1 class="v3-h1">Thanh toán phí</h1>' + hero() + fees() + bank() + upload();
      if (mode === 'checking') h += '<div class="v3-pay__chk" role="status"><span class="v3-pay__spin" aria-hidden="true"></span><span>Đang kiểm tra ảnh bill…</span></div>';
      if (mode === 'error') h += '<div class="v3-pay__err" role="alert">' + IC.alert + '<div><b>' + esc(errText) + '</b>' + (canForce ? '<button type="button" class="v3-pay__force" data-force>Đây đúng là bill, gửi admin xem</button>' : '') + '</div></div>';
      return h;
    }

    function send(manual) {
      if (!file || busy) return;
      busy = true; mode = 'checking'; PF.haptic.tap(); repaint();
      API.payBill(file, manual).then(function () {
        busy = false; mode = 'sent'; dropPreview(); repaint();
      }, function (e) {
        busy = false; mode = 'error';
        canForce = !!(e && e.data && e.data.can_send_anyway);
        if (e && e.status === 409) { mode = 'form'; handle.reload(); return; }
        errText = (e && e.message) || 'Chưa gửi được bill, thử lại giúp em.';
        repaint();
      });
    }

    input.addEventListener('change', function () {
      var f = input.files && input.files[0];
      if (!f) return;
      dropPreview(); file = f; mode = 'form'; errText = ''; canForce = false;
      try { previewUrl = URL.createObjectURL(f); } catch (e) { previewUrl = ''; }
      repaint();
    });
    box.addEventListener('click', function (ev) {
      var cp = ev.target.closest('[data-copy]');
      if (cp) { PF.haptic.tap(); PF.copyText(cp.getAttribute('data-copy')).then(function () { UI.toast('Đã chép'); }, function () {}); return; }
      if (ev.target.closest('[data-pick]')) { pick(); return; }
      if (ev.target.closest('[data-force]')) send(true);
    });

    handle = UI.load(box, function () { return API.pay(); }, function (d) { data = d; return view(); }, {
      what: 'phí cần thanh toán', skeleton: skeleton(),
      errorHtml: function (e) { return U3.fix(UI.errorState(e, 'phí cần thanh toán')); },
      onData: function () { App.refreshChrome(); }, onError: function () { data = null; App.refreshChrome(); }
    });

    return {
      buttons: function () {
        if (!data) return {};
        var home = { main: { text: 'Về trang chính', onClick: function () { App.go('/'); } } };
        if (data.state !== 'due' || mode === 'sent') return home;
        if (mode === 'checking') return { main: { text: 'Đang kiểm tra…', onClick: function () {}, loading: true, disabled: true } };
        if (mode === 'error') return { main: { text: 'Chọn ảnh khác', onClick: pick } };
        return { main: { text: 'Gửi bill', onClick: function () { send(false); }, disabled: !file } };
      }
    };
  });
})();