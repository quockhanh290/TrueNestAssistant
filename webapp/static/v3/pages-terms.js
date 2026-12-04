/* TrueNest v3 FEEBLOCK: man Dieu khoan nhan khach TrueNest (/v3/terms, startapp "terms").
 * Mau: ui/mock-terms-2026-12-01/. Dac ta: docs/design/feeblock-spec-2026-12-01.md muc 5.
 * Noi dung bay dieu lay nguyen van tu may chu (GET /api/terms); cac so 30%, 90 ngay, 7 ngay doc tu cai dat o may chu.
 * Dong y: POST /api/terms/accept {version} (qua TrueNestAPI). Bon trang thai: dang tai (skeleton), rong (khong ap dung:
 * dieu khoan luon co noi dung), loi mang (Thu lai), 401 (U3.failure). Mot hanh dong chinh o nut day tu ve «Toi dong y». */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, U3 = window.TrueNestUI3, esc = UI.esc;

  function svg(d, s) { return '<svg width="' + s + '" height="' + s + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + d + '</svg>'; }
  var IC = {
    ok: svg('<circle cx="12" cy="12" r="9"/><path d="M8 12.5l3 3 5-6"/>', 22),
    warn: svg('<path d="M12 3l9 16H3z"/><path d="M12 10v4M12 17v.5"/>', 22),
    clock: svg('<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>', 30),
    done: svg('<path d="M5 12.5l4.5 4.5L19 7.5"/>', 36)
  };
  /* "2026-12-01" -> "01/12/2026" (ma phien ban la ngay hieu luc). */
  function verLabel(v) { var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(v || ''); return m ? m[3] + '/' + m[2] + '/' + m[1] : String(v || ''); }

  function skeleton() {
    return '<div class="v3-tm__sk" role="status" aria-label="Đang tải"><i style="height:30px;width:70%"></i><i style="height:18px;width:45%"></i><i style="height:150px"></i><i style="height:260px"></i></div>';
  }
  function summary(n) {
    return '<div class="v3-tm__sum">' +
      '<div class="v3-tm__r"><div class="v3-tm__k">' + esc(n.rate_text) + '<small>hoa hồng</small></div><div class="v3-tm__t">Trả TrueNest khi chốt thuê<span>Với khách TrueNest giới thiệu, chốt trong ' + esc(n.window_days) + ' ngày.</span></div></div>' +
      '<div class="v3-tm__r"><div class="v3-tm__k">' + esc(n.grace_days) + ' ngày<small>để trả</small></div><div class="v3-tm__t">Tính từ ngày chốt<span>Chuyển khoản, gửi ảnh bill ngay trong app.</span></div></div>' +
      '<div class="v3-tm__r"><div class="v3-tm__k">' + IC.clock + '</div><div class="v3-tm__t">Quá hạn thì tạm ngừng nhận khách mới<span>Khách đang hẹn xem vẫn giữ. Trả xong nhận lại ngay.</span></div></div></div>';
  }
  function articles(list) {
    return '<ol class="v3-tm__arts">' + (list || []).map(function (a) {
      return '<li><span class="v3-tm__n">' + esc(a.n) + '</span><div><b>Điều ' + esc(a.n) + '. ' + esc(a.title) + '</b>' +
        (a.clauses || []).map(function (c) { return '<p><i>' + esc(c.n) + '.</i>' + esc(c.text) + '</p>'; }).join('') + '</div></li>';
    }).join('') + '</ol>';
  }
  function banner(cls, ic, head, body) {
    return '<div class="v3-tm__banner v3-tm__banner--' + cls + '" role="status">' + ic + '<div><b>' + esc(head) + '</b><span>' + esc(body) + '</span></div></div>';
  }

  App.route('/terms', 'Điều khoản nhận khách TrueNest', function (ctx) {
    var data = null, mode = 'read', busy = false, handle, failed = false;
    ctx.el.innerHTML = '<div class="tn-page v3-page v3-tm" data-terms><div data-terms-box></div></div>';
    var box = ctx.el.querySelector('[data-terms-box]');

    function repaint() { box.innerHTML = view(); App.refreshChrome(); }
    function head(sub) { return '<h1 class="v3-h1">Điều khoản nhận khách TrueNest</h1>' + (sub ? '<p class="v3-sub v3-mono">' + esc(sub) + '</p>' : ''); }
    function view() {
      if (mode === 'done') {
        return '<div class="v3-tm__ok" role="status"><div class="v3-tm__oki">' + IC.done + '</div><h2>Đã ghi nhận đồng ý</h2>' +
          '<p>Từ giờ anh/chị nhận được khách TrueNest. Điều khoản bản ' + esc(verLabel(data.version)) + '.</p></div>';
      }
      var h = head('Phiên bản ' + verLabel(data.version));
      h += '<p class="v3-sub">' + esc(data.fee_status && data.fee_status.charging ? UI.T('Hiện tại TrueNest đang thu phí giới thiệu khách, áp dụng cho giao dịch ghi nhận từ {date}.', { date: new Date((Number(data.fee_status.since) + 7 * 3600) * 1000).toISOString().slice(0, 10).split('-').reverse().join('/') }) : UI.T('Hiện tại TrueNest chưa thu phí giới thiệu khách.')) + '</p>';
      if (data.accepted) h += banner('ok', IC.ok, 'Anh/chị đã đồng ý bản này', data.accepted_at ? 'Ghi nhận lúc ' + UI.fmtDateTime(data.accepted_at) + '.' : 'Anh/chị đã đồng ý.');
      else if (data.last_version) h += banner('new', IC.warn, 'Điều khoản đã có bản mới', 'Anh/chị đọc rồi đồng ý lại để tiếp tục nhận khách TrueNest mới. Khách đang dở luồng không bị ảnh hưởng.');
      h += UI.sec('3 ý chính') + summary(data.numbers || {}) + UI.sec('Toàn văn') + articles(data.articles);
      if (!data.accepted) h += '<p class="v3-tm__end">Bấm «Tôi đồng ý» nghĩa là anh/chị chấp nhận cả ' + (data.articles || []).length + ' điều trên.</p>';
      return h;
    }
    function agree() {
      if (busy || !data || data.accepted) return;
      busy = true; PF.haptic.tap(); App.refreshChrome();
      API.acceptTerms(data.version).then(function () {
        busy = false; data.accepted = true; mode = 'done'; PF.haptic.success(); repaint();
      }, function (e) {
        busy = false; PF.haptic.error(); App.refreshChrome();
        if (e && e.status === 409) { UI.toast(UI.errorText(e)); handle.reload(); return; }
        UI.toast(UI.errorText(e));
      });
    }

    handle = UI.load(box, function () { return API.terms(); }, function (d) { data = d; failed = false; mode = 'read'; return view(); }, {
      what: 'điều khoản', skeleton: skeleton(),
      errorHtml: function (e) { return head('') + U3.failure(e, 'Không tải được điều khoản', 'Mạng đang chập chờn. Anh/chị thử lại giúp em nhé.'); },
      onData: function () { App.refreshChrome(); }, onError: function () { data = null; failed = true; App.refreshChrome(); }
    });

    return {
      buttons: function () {
        if (!data) return {};
        if (mode === 'done') return { main: { text: 'Tiếp tục', onClick: function () { App.back(); } } };
        if (data.accepted) return {};
        return { main: { text: 'Tôi đồng ý', onClick: agree, loading: busy, disabled: busy } };
      }
    };
  });
})();
