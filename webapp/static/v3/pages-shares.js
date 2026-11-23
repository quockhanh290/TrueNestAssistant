/* TrueNest v3 N5: Căn đã gửi (/shares) = các trang chia sẻ cho khách + khách đặt xem qua trang chia sẻ.
 * Dữ liệu (GET /api/shares, GET /api/share-bookings), nút Mở / Sao chép / Hủy trang (hỏi lại, POST /api/share/<token>/cancel): chép đúng từ v2.
 * QA1 (Khanh 23/11): danh sách là dòng gọn không nút (mẫu 42), chạm cả dòng mở /shares/<token>; ba nút Mở / Sao chép / Hủy trang nằm ở màn chi tiết.
 * Ô số liệu, tab lọc Tất cả / Đang mở / Hết hạn (lọc ở máy khách). Dữ liệu chỉ qua TrueNestAPI. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, U3 = window.TrueNestUI3, I = UI.ICON, esc = UI.esc;

  function n0(v) { var n = Number(v); return isFinite(n) ? n : 0; }
  function copyLink(v) {
    var nav = window.navigator;
    if (nav.clipboard && nav.clipboard.writeText) nav.clipboard.writeText(v).then(function () { PF.haptic.success(); UI.toast('Đã sao chép liên kết'); }, function () { UI.toast(v); });
    else UI.toast(v);
  }
  function shareStateLabel(s) { return s.cancelled ? 'Đã hủy' : s.expired ? 'Hết hạn' : ''; }
  /* QA1 C5 (mẫu 42): dòng gọn, không nút, không liên kết lồng; chạm cả dòng mở /shares/<token>. */
  function shareRow(s) {
    var tok = esc(s.token), off = !!(s.cancelled || s.expired), label = shareStateLabel(s);
    return '<article class="tn-card v3-vw v3-sh v3-shrow' + (off ? ' is-off' : '') + '" role="link" tabindex="0" data-share-row="' + tok + '" data-go="/shares/' + esc(encodeURIComponent(s.token)) + '">' +
      '<div class="v3-vw__top">' + UI.avatar(s.client_name || 'Khách', 40) +
      '<div class="v3-vw__b"><b class="v3-vw__who">' + esc(s.client_name || s.title || 'Trang chia sẻ') + '</b><span class="v3-vw__sub">' + n0(s.listing_count) + ' căn</span></div>' +
      '<span class="v3-vwrow__r">' + (s.created_at ? '<span class="v3-mono">' + esc(UI.fmtDate(s.created_at)) + '</span>' : '') +
      (off ? UI.pill(label, 'rented') : UI.pill(n0(s.view_count) + ' lượt xem', 'open')) + '</span></div></article>';
  }
  function enterToGo(ctx) {
    ctx.el.addEventListener('keydown', function (e) {
      if (e.key !== 'Enter') return;
      var r = e.target.closest && e.target.closest('[role="link"][data-go]');
      if (r) { e.preventDefault(); App.go(r.getAttribute('data-go')); }
    });
  }

  App.route('/shares', 'Căn đã gửi', function (ctx) {
    ctx.el.innerHTML = U3.page('Căn đã gửi', '<div data-list></div><div data-bkzone>' + UI.sec('Khách đặt xem qua trang chia sẻ') + '<div data-bk></div></div>');
    var list = ctx.el.querySelector('[data-list]'), bk = ctx.el.querySelector('[data-bk]'), handle, shares = [], filter = 'all';
    var link = UI.failLink(list, ctx.el.querySelector('[data-bkzone]'));   // cả hai khối cùng lỗi (401 / mạng): chỉ hiện lỗi một lần
    UI.bindCalls(bk);
    var bkLoad = UI.load(bk, function () { return API.shareBookings(); }, function (data) { return U3.fix(UI.bookingRows(data.items)); }, link.b({
      what: 'khách đặt xem', skeleton: UI.skWrap(U3.clientSkeleton(2, false)), errorHtml: UI.blockError,
      empty: '<div class="tn-card">' + UI.note('calendar', 'Chưa có khách đặt xem. Khi khách đặt lịch từ trang chia sẻ, họ hiện ở đây.') + '</div>'
    }));
    link.onRetry(bkLoad.reload);

    enterToGo(ctx);
    list.addEventListener('click', function (e) {
      var ft = e.target.closest('[data-filter]');
      if (ft) { PF.haptic.select(); filter = ft.getAttribute('data-filter'); list.innerHTML = view(); }
    });

    function isOff(s) { return !!(s.cancelled || s.expired); }
    function view() {
      var ss = shares;
      var views = 0, books = 0, live = 0, off = 0;
      ss.forEach(function (s) { views += n0(s.view_count); books += n0(s.booking_count); if (isOff(s)) off++; else live++; });
      var h = '<div class="v3-tiles">' +
        U3.tile({ icon: 'nodes', acc: 'teal', label: 'Trang', value: live, hint: off ? 'đang mở · ' + off + ' đã hủy hoặc hết hạn' : 'đang mở' }) +
        U3.tile({ icon: 'eye', acc: 'blue', label: 'Lượt xem', value: views, hint: books + ' đặt lịch từ khách' }) + '</div>';
      var tabs = [['all', 'Tất cả', ss.length], ['open', 'Đang mở', live], ['off', 'Hết hạn', off]];
      h += '<div class="v3-seg" role="tablist" aria-label="Lọc trang chia sẻ">' + tabs.map(function (t) {
        return '<button type="button" role="tab" data-filter="' + t[0] + '" aria-selected="' + (filter === t[0] ? 'true' : 'false') + '">' + t[1] + ' ' + t[2] + '</button>';
      }).join('') + '</div>';
      var shown = ss.filter(function (s) { return filter === 'all' || (filter === 'open' ? !isOff(s) : isOff(s)); });
      h += '<div class="v3-count"><span><b>' + shown.length + ' trang</b></span></div>';
      return h + (shown.length ? '<div class="tn-list">' + shown.map(shareRow).join('') + '</div>'
        : '<div class="tn-card">' + UI.note('nodes', 'Không có trang nào ở mục này.') + '</div>');
    }
    handle = UI.load(list, function () { return API.shares(); }, function (data) {
      shares = data.shares || [];
      if (!shares.length) return '';
      return view();
    }, link.a({
      what: 'các trang đã chia sẻ', skeleton: UI.skWrap(UI.sb('100%', 96, 'border-radius:20px') + '<div class="v3-gap">' + UI.sb('100%', 120, 'border-radius:20px') + '</div>'), errorHtml: U3.loadError('các trang đã chia sẻ'),
      empty: UI.emptyState('share', 'Chưa chia sẻ trang nào', 'Bấm Chia sẻ trên thẻ căn để tạo trang gửi cho khách.',
        '<a class="tn-btn tn-btn--soft" href="' + U3.href('/listings') + '" data-go="/listings">Mở danh sách căn</a>')
    }));
    return { buttons: function () { return {}; } };
  });

  /* ---------------------------------------------------------------- /shares/:token (QA1 C6): chi tiết trang chia sẻ.
   * Dữ liệu GET /api/shares (tìm theo token). Trang còn hiệu lực: ba nút trong nội dung Mở trang / Sao chép / Hủy trang (hỏi lại rồi POST /api/share/<token>/cancel). */
  App.route('/shares/:token', 'Trang chia sẻ', function (ctx) {
    var tok0 = ctx.params.token;
    ctx.el.innerHTML = U3.page('Trang chia sẻ', '<div data-detail></div>', 'v3-shdetail');
    var box = ctx.el.querySelector('[data-detail]'), handle, key = null, busy = false;
    function cancelShare(tok, btn) {
      if (busy) return;
      PF.confirm('Hủy trang chia sẻ này? Khách mở liên kết sẽ không xem được nữa.', function (ok) {
        if (!ok || busy) return;
        busy = true; if (btn) btn.disabled = true;
        key = key || API.newKey();
        API.cancelShare(tok, key).then(function () {
          busy = false; key = null; PF.haptic.success(); UI.toast('Đã hủy trang chia sẻ'); handle.reload();
        }, function (e) {
          busy = false; if (btn) btn.disabled = false; PF.haptic.error();
          UI.toast(UI.errorText(e));
          if (e.status === 404) handle.reload();
        });
      });
    }
    ctx.el.addEventListener('click', function (e) {
      var b = e.target.closest('[data-share]'); if (!b) return;
      PF.haptic.tap();
      var tok = b.getAttribute('data-token'), act = b.getAttribute('data-share');
      if (act === 'open') PF.openLink('/s/' + tok);
      else if (act === 'cancel') cancelShare(tok, b);
      else copyLink(PF.absUrl('/s/' + tok));
    });
    function detail(s) {
      var tok = esc(s.token), off = !!(s.cancelled || s.expired), label = shareStateLabel(s), wide = ' style="grid-column:1/-1"';
      var facts = '<div><span>Lượt xem</span><b>' + n0(s.view_count) + '</b></div><div><span>Đặt lịch</span><b>' + n0(s.booking_count) + '</b></div>' +
        '<div><span>Số căn</span><b>' + n0(s.listing_count) + '</b></div><div><span>Tạo lúc</span><b>' + (s.created_at ? esc(UI.fmtDateTime(s.created_at)) : '—') + '</b></div>' +
        (s.expires_at ? '<div' + wide + '><span>' + (s.expired ? 'Đã hết hạn lúc' : 'Hết hạn lúc') + '</span><b>' + esc(UI.fmtDateTime(s.expires_at)) + '</b></div>' : '');
      var acts = off ? '' : '<div class="v3-vw__act"><button type="button" class="tn-btn" data-share="open" data-token="' + tok + '">' + I.share(16) + 'Mở trang</button>' +
        '<button type="button" class="tn-btn tn-btn--soft" data-share="copy" data-token="' + tok + '">' + I.link(16) + 'Sao chép</button>' +
        '<button type="button" class="tn-btn tn-btn--danger" data-share="cancel" data-token="' + tok + '">' + I.close(16) + 'Hủy trang</button></div>';
      return '<article class="tn-card v3-vwd v3-sh' + (off ? ' is-off' : '') + '" data-share-detail="' + tok + '"><div class="v3-vwd__top">' + UI.avatar(s.client_name || 'Khách', 44) +
        '<div class="v3-vw__b"><b class="v3-vwd__who">' + esc(s.client_name || 'Khách') + '</b><span class="v3-vw__sub">' + esc(s.title || 'Trang chia sẻ') + '</span></div>' +
        (off ? UI.pill(label, 'rented') : UI.pill(n0(s.listing_count) + ' căn', 'open')) + '</div><div class="v3-vwd__facts">' + facts + '</div>' + acts + '</article>';
    }
    handle = UI.load(box, function () { return API.shares(); }, function (data) {
      var s = null;
      (data.shares || []).forEach(function (x) { if (!s && String(x.token) === String(tok0)) s = x; });
      return s ? detail(s) : '';
    }, {
      what: 'trang chia sẻ', skeleton: UI.skWrap(UI.sb('100%', 160, 'border-radius:16px;margin-top:12px')), errorHtml: U3.loadError('trang chia sẻ'),
      empty: UI.msg('search', 'Không tìm thấy trang chia sẻ', esc('Trang này có thể đã bị xóa hoặc không thuộc tài khoản đang đăng nhập.'),
        '<a class="tn-btn tn-btn--soft" href="' + U3.href('/shares') + '" data-go="/shares">Về Căn đã gửi</a>', 'alert')
    });
    return { buttons: function () { return {}; } };
  });
})();
