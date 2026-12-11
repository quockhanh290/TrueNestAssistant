/* TrueNest v3 DEBTGATE: man Thanh toan phi (/v3/pay, startapp "pay").
 * Mau: ui/mock-debtgate-2026-12-01/. Dac ta: docs/design/debtgate-spec-2026-12-01.md (cau chu C1-C19).
 * Luat nam o may chu (GET /api/pay); trang chi ve. BILLNOAI 04/12: anh bill khong qua AI, bo nut "Day dung la bill". PRIVACYBILL 04/12: man liet ke MOI khoan phi chua tra (ca chua qua han),
 * data.blocking = co khoan qua 7 ngay (chan dang tin). Mot anh bill tra het: POST /api/pay/bill (qua TrueNestAPI).
 * Bon trang thai: dang tai (skeleton), rong (khong con phi qua han), loi mang (Thu lai), 401 (UI.errorState). Mot hanh dong chinh o nut day tu ve. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, U3 = window.TrueNestUI3, esc = UI.esc;
  /* BROKER-EN lượt 2 (Khanh duyệt 09/12): mọi trạng thái. Chữ qua T()/TN(); đại từ ghi cứng đổi sang __ADDRESS__ (UI.addressText). */
  var T = UI.T || function (s, o) { return o ? String(s).replace(/\{(\w+)\}/g, function (m, k) { return k in o ? String(o[k]) : m; }) : String(s); };
  var TN = UI.TN || function (s, n, o) { return T(s, Object.assign({ n: n }, o || {})); };
  var AT = UI.addressText || function (s, o) { return T(s, o); };
  var EN = !!(UI.lang && UI.lang() === 'en');

  function svg(d, s) { return '<svg width="' + s + '" height="' + s + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + d + '</svg>'; }
  var IC = {
    photo: svg('<rect width="18" height="18" x="3" y="3" rx="2" ry="2" /> <circle cx="9" cy="9" r="2" /> <path d="m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21" />', 24),
    copy: svg('<rect width="14" height="14" x="8" y="8" rx="2" ry="2" /> <path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2" />', 14),
    info: svg('<circle cx="12" cy="12" r="10" /> <path d="M12 16v-4" /> <path d="M12 8h.01" />', 18),
    alert: svg('<circle cx="12" cy="12" r="10" /> <line x1="12" x2="12" y1="8" y2="12" /> <line x1="12" x2="12.01" y1="16" y2="16" />', 20),
    wifi: svg('<path d="M12 20h.01" /> <path d="M8.5 16.429a5 5 0 0 1 7 0" /> <path d="M5 12.859a10 10 0 0 1 5.17-2.69" /> <path d="M19 12.859a10 10 0 0 0-2.007-1.523" /> <path d="M2 8.82a15 15 0 0 1 4.177-2.643" /> <path d="M22 8.82a15 15 0 0 0-11.288-3.764" /> <path d="m2 2 20 20" />', 30),
    lock: svg('<rect width="18" height="11" x="3" y="11" rx="2" ry="2" /> <path d="M7 11V7a5 5 0 0 1 10 0v4" />', 30),
    done: svg('<circle cx="12" cy="12" r="10" /> <path d="m16 9-5.5 5.5L8 12" />', 30),
    refresh: svg('<path d="M3 12a9 9 0 0 1 9-9 9.75 9.75 0 0 1 6.74 2.74L21 8" /> <path d="M21 3v5h-5" /> <path d="M21 12a9 9 0 0 1-9 9 9.75 9.75 0 0 1-6.74-2.74L3 16" /> <path d="M8 16H3v5" />', 16)
  };
  /* Mau duyet ghi tien day du «4.500.000 ₫» (khong rut gon kieu 4,5tr). */
  function money(v) { var n = Math.round(Number(v) || 0); return String(n).replace(/\B(?=(\d{3})+(?!\d))/g, '.') + ' ₫'; }

  function skeleton() {
    return '<div class="v3-pay__sk" role="status" aria-label="' + esc(T('Đang tải')) + '"><i style="height:30px;width:60%"></i><i style="height:18px;width:85%"></i>' +
      '<i style="height:96px;border-radius:20px"></i><i style="height:150px;border-radius:20px"></i><i style="height:140px;border-radius:20px"></i></div>';
  }
  function center(ic, h, p, extra, role) {
    return '<div class="v3-pay__center"' + (role ? ' role="' + role + '"' : '') + '><div class="v3-pay__big">' + ic + '</div><h2>' + esc(h) + '</h2><p>' + esc(p) + '</p>' + (extra || '') + '</div>';
  }
  function errorHtml(e) {
    if (e && e.status === 401) return center(IC.lock, T('Phiên đã hết hạn'), T('Đóng app rồi mở lại từ Telegram để tiếp tục.'), '', 'alert');
    if (e && e.status && e.status !== 0 && e.status < 500 && e.status !== 408) return U3.fix(UI.errorState(e, T('phí cần thanh toán')));
    return center(IC.wifi, T('Không tải được'), T('Kiểm tra kết nối mạng rồi thử lại.'), '<button type="button" class="tn-btn v3-pay__retry" data-retry>' + IC.refresh + esc(T('Thử lại')) + '</button>', 'alert');
  }

  App.route('/pay', T('Phí cần thanh toán'), function (ctx) {
    var data = null, file = null, previewUrl = '', mode = 'form', errText = '', busy = false, handle;
    ctx.el.innerHTML = '<div class="tn-page v3-page v3-pay" data-pay><div data-pay-box></div><input type="file" accept="image/*" hidden data-pay-file></div>';
    var box = ctx.el.querySelector('[data-pay-box]'), input = ctx.el.querySelector('[data-pay-file]');

    function dropPreview() { if (previewUrl) { try { URL.revokeObjectURL(previewUrl); } catch (e) {} previewUrl = ''; } }
    function pick() { PF.haptic.tap(); input.value = ''; input.click(); }
    function repaint() { box.innerHTML = view(); App.refreshChrome(); }
    function n() { return data.count; }

    function hero() {
      return '<div class="v3-pay__hero"><small>' + esc(T('Tổng cần chuyển')) + '</small><span class="v3-pay__amt">' + esc(money(data.total_vnd)) + '</span>' +
        '<span class="v3-pay__sm">' + esc(TN('{n} khoản · 1 ảnh bill trả cả {n} khoản', n())) + '</span></div>';
    }
    function fees() {
      /* PRIVACYBILL 04/12 (phuong an A): man nhan ca khoan chua qua han; tieu de "Cac khoan qua han" chi khi moi khoan deu qua han,
       * con lai dung ten trang da duyet "Phi can thanh toan" (khong them cau moi). */
      var allOverdue = (data.deals || []).every(function (d) { return d.overdue_days > 0; });
      return '<div class="v3-pay__gh">' + esc(allOverdue ? T('Các khoản quá hạn') : T('Phí cần thanh toán')) + '</div><div class="v3-pay__card">' + (data.deals || []).map(function (d) {
        return '<div class="v3-pay__fee"><div class="v3-pay__fb"><b>' + esc(d.label) + '</b><span>' + esc(T('Chốt {date}', { date: EN && d.closed_at ? UI.dayShort(d.closed_at) : d.closed_label })) + (d.overdue_days > 0 ? ' · <i>' + esc(TN('quá hạn {n} ngày', d.overdue_days)) + '</i>' : '') + '</span></div><span class="v3-pay__fa">' + esc(money(d.fee_vnd)) + '</span></div>';
      }).join('') + '</div>';
    }
    function line(label, value, num, copy) {
      if (!value) return '';
      return '<div class="v3-pay__bk"><span class="v3-pay__bl">' + esc(label) + '</span><span class="v3-pay__bv' + (num ? ' is-num' : '') + '">' + esc(value) + '</span>' +
        (copy ? '<button type="button" class="v3-pay__cp" data-copy="' + esc(copy) + '">' + IC.copy + esc(T('Chép')) + '</button>' : '') + '</div>';
    }
    function bank() {
      var t = data.transfer || {}, inner;
      if (!t.configured) inner = '<div class="v3-pay__miss">' + esc(T('Thông tin chuyển khoản chưa cấu hình. Liên hệ admin để nhận số tài khoản.')) + '</div>';
      else inner = '<div class="v3-pay__bank">' + (t.account_no ? line(T('Ngân hàng'), t.bank, false, '') + line(T('Số tài khoản'), t.account_no, true, t.account_no) + line(T('Chủ tài khoản'), t.holder, false, '') : line(T('Chuyển khoản'), t.bank_text, false, '')) + line(T('Nội dung'), t.note, true, t.note) + '</div>';
      return '<div class="v3-pay__gh">' + esc(T('Chuyển khoản tới')) + '</div><div class="v3-pay__card">' + inner + '</div>';
    }
    function upload() {
      return '<button type="button" class="v3-pay__up" data-pick><span class="v3-pay__ui">' + IC.photo + '</span><span class="v3-pay__ut"><b>' + esc(T('Chọn ảnh bill chuyển khoản')) + '</b><span>' + esc(T('Chỉ 1 ảnh chụp màn hình giao dịch.')) + '</span></span></button>';
    }
    function preview() {
      var tail = mode === 'checking' ? '<span class="v3-pay__pill">' + esc(T('Đang gửi ảnh…')) + '</span>' : '<button type="button" class="tn-btn tn-btn--soft tn-btn--sm v3-pay__swap" data-pick>' + esc(T('Đổi ảnh')) + '</button>';
      return '<div class="v3-pay__pv"><span class="v3-pay__img">' + (previewUrl ? '<img src="' + esc(previewUrl) + '" alt="' + esc(T('Ảnh bill đã chọn')) + '">' : '') + '</span>' +
        '<div class="v3-pay__pb"><b>' + esc(file.name || 'bill') + '</b><span>' + esc(TN('1 ảnh · trả cả {n} khoản, {amount}', n(), { amount: money(data.total_vnd) })) + '</span>' + tail + '</div></div>';
    }
    /* May chu gui mot cau dai (error_vi); mau tach dong dam (cau dau) va phan giai thich. */
    function errHead() { var i = errText.indexOf('. '); return i > 0 ? errText.slice(0, i) : errText; }
    function errBody() { var i = errText.indexOf('. '); return i > 0 ? errText.slice(i + 2) : ''; }
    function hint(t) { return '<div class="v3-pay__hint">' + IC.info + '<span>' + esc(t) + '</span></div>'; }
    function waiting() {
      return '<h1 class="v3-pay__h1">' + esc(T('Đã gửi bill, chờ duyệt')) + '</h1><p class="v3-pay__sub"><span class="v3-pay__pill">' + esc(T('Chờ duyệt')) + '</span></p>' +
        (mode === 'sent' ? '<p class="v3-pay__sub" role="status">' + esc(AT('Đã gửi bill cho admin. TrueNest đối chiếu chuyển khoản rồi báo __ADDRESS__ qua bot.')) + '</p>' : '') +
        '<ol class="v3-pay__steps"><li class="is-ok"><span class="v3-pay__n">1</span><div><b>' + esc(T('Đã gửi bill')) + '</b><span>' + esc(TN('{amount} cho {n} khoản', n(), { amount: money(data.total_vnd) })) + '</span></div></li>' +
        '<li class="is-on"><span class="v3-pay__n">2</span><div><b>' + esc(T('Chờ bên em duyệt')) + '</b><span>' + esc(AT('Duyệt xong em nhắn __ADDRESS__ ngay trong bot.')) + '</span></div></li>' +
        /* Buoc 3 + loi nhac giu nhap chi khi tin that su bi giu: co khoan qua han (data.blocking) VA dang thu phi (data.enforced). */
        ((data.blocking && data.enforced) ? '<li><span class="v3-pay__n">3</span><div><b>' + esc(T('Bấm Lưu để đăng tin')) + '</b><span>' + esc(AT('Em hiện lại tin đang chờ, __ADDRESS__ bấm Lưu.')) + '</span></div></li></ol>' +
        (data.enforced ? hint(T('Trong lúc chờ duyệt, tin mới vẫn được giữ ở nháp, chưa đăng. Việc trả lời khách và lịch xem vẫn dùng bình thường.')) : '') : '</ol>');
    }
    function view() {
      if (data.state === 'none') return center(IC.done, T('Không có phí quá hạn'), AT('__ADDRESS__ đang không nợ khoản nào quá {n} ngày. Cứ đăng tin như bình thường.', { n: data.grace_days != null ? data.grace_days : 7 }), '', 'status');
      if (data.state === 'pending' || mode === 'sent') return waiting();
      var h = '';
      if (data.state === 'rejected' && !file) {
        return h + '<div class="v3-pay__err" role="alert">' + IC.alert + '<div><b>' + esc(T('Bill chưa được duyệt')) + '</b>' + esc((data.blocking && data.enforced) ? AT('Tin vẫn giữ ở nháp, __ADDRESS__ gửi lại ảnh khác.') : AT('__ADDRESS__ gửi lại ảnh khác.')) + '</div></div>' + hero() + fees() + upload();
      }
      if (!file) return h + hero() + fees() + bank() + upload();
      if (mode === 'checking') return h + hero() + preview() + '<div class="v3-pay__chk" role="status"><span class="v3-pay__spin" aria-hidden="true"></span><span>' + esc(T('Đang gửi ảnh…')) + '</span></div>';   /* BILLNOAI 04/12: khong con buoc AI xem anh */
      if (mode === 'error') return h + hero() + preview() + '<div class="v3-pay__err" role="alert">' + IC.alert + '<div><b>' + esc(errHead()) + '</b>' + esc(errBody()) + '</div></div>';
      return h + hero() + fees() + preview() + hint(TN('1 ảnh này trả cả {n} khoản ({amount}).', n(), { amount: money(data.total_vnd) }));
    }
    function send() {
      if (!file || busy) return;
      busy = true; mode = 'checking'; PF.haptic.tap(); repaint();
      API.payBill(file).then(function () {
        busy = false; mode = 'sent'; PF.haptic.success(); dropPreview(); repaint();
      }, function (e) {
        busy = false; mode = 'error'; PF.haptic.error();
        /* BILLNOAI 04/12: may chu khong con tra 422 not_bill, khong con nut gui tay */
        if (e && e.status === 409) { mode = 'form'; handle.reload(); return; }
        errText = T((e && e.message) || 'Chưa gửi được bill, thử lại giúp em.');
        repaint();
      });
    }

    input.addEventListener('change', function () {
      var f = input.files && input.files[0];
      if (!f) return;
      dropPreview(); file = f; mode = 'form'; errText = '';
      try { previewUrl = URL.createObjectURL(f); } catch (e) { previewUrl = ''; }
      repaint();
    });
    box.addEventListener('click', function (ev) {
      var cp = ev.target.closest('[data-copy]');
      if (cp) { PF.haptic.tap(); PF.copyText(cp.getAttribute('data-copy')).then(function (ok) { if (ok) { PF.haptic.success(); UI.toast(T('Đã chép')); } else { PF.haptic.error(); UI.toast(AT('Không chép được, __ADDRESS__ giữ lâu vào số để chép tay nhé.')); } }); return; }
      if (ev.target.closest('[data-pick]')) { pick(); return; }
    });

    handle = UI.load(box, function () { return API.pay(); }, function (d) { data = d; return view(); }, {
      what: T('phí cần thanh toán'), skeleton: skeleton(), errorHtml: errorHtml,
      onData: function () { App.refreshChrome(); }, onError: function () { data = null; App.refreshChrome(); }
    });

    return {
      buttons: function () {
        if (!data) return {};
        var home = { main: { text: T('Về trang chính'), onClick: function () { App.go('/'); } } };
        if (!(data.state === 'due' || data.state === 'rejected') || mode === 'sent') return home;
        if (mode === 'checking') return { main: { text: T('Đang gửi ảnh…'), onClick: function () {}, loading: true, disabled: true } };
        if (mode === 'error') return { main: { text: T('Chọn ảnh khác'), onClick: pick } };
        if (data.state === 'rejected' && !file) return { main: { text: T('Chọn ảnh khác'), onClick: pick } };
        return { main: { text: T('Gửi bill'), onClick: function () { send(); }, disabled: !file } };
      }
    };
  });
})();
