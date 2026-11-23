/* TrueNest v3 N5: Căn đã gửi (/shares) = các trang chia sẻ cho khách + khách đặt xem qua trang chia sẻ.
 * Dữ liệu (GET /api/shares, GET /api/share-bookings), nút Mở / Sao chép / Hủy trang (hỏi lại, POST /api/share/<token>/cancel): chép đúng từ v2.
 * Chỉ đổi giao diện sang v3: ô số liệu, tab lọc Tất cả / Đang mở / Hết hạn (lọc ở máy khách), thẻ trang. Dữ liệu chỉ qua TrueNestAPI. */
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
  function shareCard(s, duplicateTitle) {
    var tok = esc(s.token), off = !!(s.cancelled || s.expired), label = shareStateLabel(s);
    var sub = duplicateTitle
      ? [s.client_name ? 'cho ' + s.client_name : '', s.created_at ? 'tạo ' + UI.fmtDateTime(s.created_at) : '', n0(s.listing_count) + ' căn'].filter(Boolean).join(' · ')
      : [s.client_name ? 'cho ' + s.client_name : '', s.created_at ? 'tạo ' + UI.fmtDate(s.created_at) : ''].filter(Boolean).join(' · ');
    var acts = off ? '' : '<div class="tn-sh__act tn-sh__act--3"><button type="button" class="tn-btn tn-btn--soft" data-share="open" data-token="' + tok + '">' + I.share(16) + 'Mở trang</button>' +
      '<button type="button" class="tn-btn tn-btn--soft" data-share="copy" data-token="' + tok + '">' + I.link(16) + 'Sao chép</button>' +
      '<button type="button" class="tn-btn tn-btn--danger" data-share="cancel" data-token="' + tok + '">' + I.close(16) + 'Hủy trang</button></div>';
    return '<article class="tn-card tn-sh v3-sh' + (off ? ' is-off' : '') + '" data-share-card="' + tok + '"><div class="tn-sh__top">' + UI.tile('nodes', off ? 'orange' : 'teal', 36, 20) +
      '<div class="tn-sh__t"><b>' + esc(s.title || 'Trang chia sẻ') + '</b><span class="tn-hint">' + esc(sub || ' ') + '</span></div>' +
      (off ? UI.pill(label, 'rented') : UI.pill(n0(s.listing_count) + ' căn', 'open')) + '</div>' +
      '<div class="tn-sh__st"><span>' + I.eye(14) + '<b>' + n0(s.view_count) + '</b> lượt xem</span><span>' + I.calendarPlus(14) + '<b>' + n0(s.booking_count) + '</b> đặt lịch</span>' + (off ? '<span>' + n0(s.listing_count) + ' căn</span>' : '') + '</div>' +
      acts + '</article>';
  }

  App.route('/shares', 'Căn đã gửi', function (ctx) {
    ctx.el.innerHTML = U3.page('Căn đã gửi', '<div data-list></div><div data-bkzone>' + UI.sec('Khách đặt xem qua trang chia sẻ') + '<div data-bk></div></div>');
    var list = ctx.el.querySelector('[data-list]'), bk = ctx.el.querySelector('[data-bk]'), handle, keys = {}, busy = {}, shares = [], filter = 'all';
    var link = UI.failLink(list, ctx.el.querySelector('[data-bkzone]'));   // cả hai khối cùng lỗi (401 / mạng): chỉ hiện lỗi một lần
    UI.bindCalls(bk);
    var bkLoad = UI.load(bk, function () { return API.shareBookings(); }, function (data) { return U3.fix(UI.bookingRows(data.items)); }, link.b({
      what: 'khách đặt xem', skeleton: UI.skWrap(U3.clientSkeleton(2, false)), errorHtml: UI.blockError,
      empty: '<div class="tn-card">' + UI.note('calendar', 'Chưa có khách đặt xem. Khi khách đặt lịch từ trang chia sẻ, họ hiện ở đây.') + '</div>'
    }));
    link.onRetry(bkLoad.reload);

    function cancelShare(tok, btn) {
      if (busy[tok]) return;
      PF.confirm('Hủy trang chia sẻ này? Khách mở liên kết sẽ không xem được nữa.', function (ok) {
        if (!ok || busy[tok]) return;
        busy[tok] = true; if (btn) btn.disabled = true;
        keys[tok] = keys[tok] || API.newKey();
        API.cancelShare(tok, keys[tok]).then(function () {
          busy[tok] = false; delete keys[tok]; PF.haptic.success(); UI.toast('Đã hủy trang chia sẻ'); handle.reload();
        }, function (e) {
          busy[tok] = false; if (btn) btn.disabled = false; PF.haptic.error();
          UI.toast(UI.errorText(e));
          if (e.status === 404) handle.reload();
        });
      });
    }
    list.addEventListener('click', function (e) {
      var ft = e.target.closest('[data-filter]');
      if (ft) { PF.haptic.select(); filter = ft.getAttribute('data-filter'); list.innerHTML = view(); return; }
      var b = e.target.closest('[data-share]'); if (!b) return;
      PF.haptic.tap();
      var tok = b.getAttribute('data-token'), act = b.getAttribute('data-share');
      if (act === 'open') PF.openLink('/s/' + tok);
      else if (act === 'cancel') cancelShare(tok, b);
      else copyLink(PF.absUrl('/s/' + tok));
    });

    function isOff(s) { return !!(s.cancelled || s.expired); }
    function view() {
      var ss = shares, titleCounts = {};
      ss.forEach(function (s) { var title = s.title || 'Trang chia sẻ'; titleCounts[title] = (titleCounts[title] || 0) + 1; });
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
      return h + (shown.length ? '<div class="tn-list">' + shown.map(function (s) { return shareCard(s, titleCounts[s.title || 'Trang chia sẻ'] > 1); }).join('') + '</div>'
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
})();
