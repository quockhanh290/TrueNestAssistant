/* TrueNest v3 N5: Căn đã gửi (/shares) = các trang chia sẻ cho khách + khách đặt xem qua trang chia sẻ.
 * Dữ liệu (GET /api/shares, GET /api/share-bookings), nút Mở / Sao chép / Hủy trang (hỏi lại, POST /api/share/<token>/cancel): chép đúng từ v2.
 * QA1 (Khanh 23/11): danh sách là dòng gọn không nút (mẫu 42), chạm cả dòng mở /shares/<token>; ba nút Mở / Sao chép / Hủy trang nằm ở màn chi tiết.
 * Ô số liệu, tab lọc Tất cả / Đang mở / Hết hạn (lọc ở máy khách). Dữ liệu chỉ qua TrueNestAPI. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, U3 = window.TrueNestUI3, I = UI.ICON, esc = UI.esc;
  /* BROKER-EN lượt 2 (Khanh duyệt 09/12): danh sách Căn đã gửi và chi tiết /shares/:token. */
  var T = UI.T || function (s, o) { return o ? String(s).replace(/\{(\w+)\}/g, function (m, k) { return k in o ? String(o[k]) : m; }) : String(s); };
  var TN = UI.TN || function (s, n, o) { return T(s, Object.assign({ n: n }, o || {})); };

  function n0(v) { var n = Number(v); return isFinite(n) ? n : 0; }
  function copyLink(v) {
    var nav = window.navigator;
    if (nav.clipboard && nav.clipboard.writeText) nav.clipboard.writeText(v).then(function () { PF.haptic.success(); UI.toast(T('Đã sao chép liên kết')); }, function () { UI.toast(v); });
    else UI.toast(v);
  }
  function shareStateLabel(s) { return s.cancelled ? T('Đã hủy') : s.expired ? T('Hết hạn') : ''; }
  /* QA1 C5 (mẫu 42): dòng gọn, không nút, không liên kết lồng; chạm cả dòng mở /shares/<token>. */
  function shareRow(s) {
    var tok = esc(s.token), off = !!(s.cancelled || s.expired), label = shareStateLabel(s);
    return '<article class="tn-card v3-vw v3-sh v3-shrow' + (off ? ' is-off' : '') + '" role="link" tabindex="0" data-share-row="' + tok + '" data-go="/shares/' + esc(encodeURIComponent(s.token)) + '">' +
      '<div class="v3-vw__top">' + UI.avatar(s.client_name || T('Khách'), 40) +
      '<div class="v3-vw__b"><b class="v3-vw__who">' + esc(s.client_name || s.title || T('Trang giới thiệu căn')) + '</b><span class="v3-vw__sub">' + esc(TN('{n} căn', n0(s.listing_count))) + '</span></div>' +
      '<span class="v3-vwrow__r">' + (s.created_at ? '<span class="v3-mono">' + esc(UI.dayShort(s.created_at)) + '</span>' : '') +
      (off ? UI.pill(label, 'rented') : UI.pill(TN('{n} lượt xem', n0(s.view_count)), 'open')) + '</span></div></article>';
  }
  function enterToGo(ctx) {
    ctx.el.addEventListener('keydown', function (e) {
      if (e.key !== 'Enter') return;
      var r = e.target.closest && e.target.closest('[role="link"][data-go]');
      if (r) { e.preventDefault(); App.go(r.getAttribute('data-go')); }
    });
  }

  App.route('/shares', T('Căn đã gửi'), function (ctx) {
    ctx.el.innerHTML = U3.page(T('Căn đã gửi'), '<div data-list></div><div data-bkzone>' + UI.sec(T('Khách đặt xem qua trang giới thiệu căn')) + '<div data-bk></div></div>');
    var list = ctx.el.querySelector('[data-list]'), bk = ctx.el.querySelector('[data-bk]'), handle, shares = [], filter = 'all';
    var link = UI.failLink(list, ctx.el.querySelector('[data-bkzone]'));   // cả hai khối cùng lỗi (401 / mạng): chỉ hiện lỗi một lần
    UI.bindCalls(bk);
    var bkLoad = UI.load(bk, function () { return API.shareBookings(); }, function (data) { return U3.fix(UI.bookingRows(data.items)); }, link.b({
      what: T('khách đặt xem'), skeleton: UI.skWrap(U3.clientSkeleton(2, false)), errorHtml: UI.blockError,
      empty: '<div class="tn-card">' + UI.note('calendar', T('Chưa có yêu cầu xem nhà. Khi khách gửi yêu cầu qua trang giới thiệu căn, thông tin sẽ hiển thị tại đây.')) + '</div>'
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
        U3.tile({ icon: 'nodes', acc: 'teal', label: T('Trang'), value: live, hint: off ? T('đang mở · {n} đã hủy hoặc hết hạn', { n: off }) : T('đang mở') }) +
        U3.tile({ icon: 'eye', acc: 'blue', label: T('Lượt xem'), value: views, hint: TN('{n} đặt lịch từ khách', books) }) + '</div>';
      var tabs = [['all', T('Tất cả'), ss.length], ['open', T('Đang mở'), live], ['off', T('Hết hạn'), off]];
      h += '<div class="v3-seg" role="tablist" aria-label="' + esc(T('Lọc trang giới thiệu căn')) + '">' + tabs.map(function (t) {
        return '<button type="button" role="tab" data-filter="' + t[0] + '" aria-selected="' + (filter === t[0] ? 'true' : 'false') + '">' + t[1] + ' ' + t[2] + '</button>';
      }).join('') + '</div>';
      var shown = ss.filter(function (s) { return filter === 'all' || (filter === 'open' ? !isOff(s) : isOff(s)); });
      h += '<div class="v3-count"><span><b>' + TN('{n} trang', shown.length) + '</b></span></div>';
      /* EMPTYCODE 13/12: mục Đang mở / Hết hạn trống mà còn trang đã gửi -> màn `tab` + nút Xem tất cả (n). */
      return h + (shown.length ? '<div class="tn-list">' + shown.map(shareRow).join('') + '</div>'
        : U3.empty({ kind: 'tab', icon: 'nodes', title: filter === 'open' ? T('Không có trang đang mở') : T('Không có trang hết hạn'), text: T('Chuyển sang Tất cả để xem {n} trang đã gửi.', { n: ss.length }),
          btn: { label: T('Xem tất cả ({n})', { n: ss.length }), attrs: 'data-filter="all"' } }));
    }
    handle = UI.load(list, function () { return API.shares(); }, function (data) {
      shares = data.shares || [];
      if (!shares.length) return '';
      return view();
    }, link.a({
      what: T('các trang đã chia sẻ'), skeleton: UI.skWrap(UI.sb('100%', 96, 'border-radius:20px') + '<div class="v3-gap">' + UI.sb('100%', 120, 'border-radius:20px') + '</div>'), errorHtml: U3.loadError(T('các trang đã chia sẻ')),
      empty: U3.empty({ kind: 'first', icon: 'share', title: T('Chưa chia sẻ trang nào'), text: T('Bấm Chia sẻ trên thẻ căn để tạo trang gửi cho khách.'),
        btn: { to: '/listings', label: T('Mở danh sách căn') } })
    }));
    return { buttons: function () { return {}; } };
  });

  /* ---------------------------------------------------------------- /shares/:token (QA1 C6): chi tiết trang chia sẻ.
   * Dữ liệu GET /api/shares (tìm theo token). Trang còn hiệu lực: ba nút trong nội dung Mở trang / Sao chép / Hủy trang (hỏi lại rồi POST /api/share/<token>/cancel). */
  App.route('/shares/:token', T('Trang giới thiệu căn'), function (ctx) {
    var tok0 = ctx.params.token;
    ctx.el.innerHTML = U3.page(T('Trang giới thiệu căn'), '<div data-detail></div>', 'v3-shdetail');
    var box = ctx.el.querySelector('[data-detail]'), handle, key = null, busy = false;
    function cancelShare(tok, btn) {
      if (busy) return;
      PF.confirm(T('Hủy trang giới thiệu căn này? Khách mở liên kết sẽ không xem được nữa.'), function (ok) {
        if (!ok || busy) return;
        busy = true; if (btn) btn.disabled = true;
        key = key || API.newKey();
        API.cancelShare(tok, key).then(function () {
          busy = false; key = null; PF.haptic.success(); UI.toast(T('Đã hủy trang giới thiệu căn')); handle.reload();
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
      if (act === 'open') PF.openLink('/s/' + tok + '?own=1');   /* H7: luot MG tu mo khong tinh vao pheu */
      else if (act === 'cancel') cancelShare(tok, b);
      else copyLink(PF.absUrl('/s/' + tok));
    });
    /* V3FIX 27/11: khung đầu trả lời "gửi cho ai, lúc nào, khách đã mở trang / đặt xem căn nào".
     * Đầu thẻ: khách + lúc gửi + hết hạn + một dải số (lần mở trang · đặt xem · số căn) + ba nút (QA1 C7 giữ nút trong nội dung).
     * Dưới: "Căn đã gửi" theo dòng v3 chung (.v3-lr: ảnh nhỏ, ba hàng chữ, cột phải giá + trạng thái), chạm dòng mở chi tiết căn.
     * Máy chủ chỉ đếm lượt mở CẢ trang (view_count) và đặt xem theo listing_id; không có "đã xem căn X" nên cột phải chỉ ghi
     * Đặt xem / Chưa mở (trang chưa ai mở) / chưa đặt, không bịa lượt xem từng căn.
     * Danh sách căn + đặt xem lấy từ GET /api/share/<token> (API.share). */
    function cleanTxt(v) { return String(v == null ? '' : v).trim(); }
    function listingTitle(l) { return U3.listingHead(l) || cleanTxt(l.title) || T('Căn #{id}', { id: l.id }); }
    function photoSrc(l) {
      var ph = (Array.isArray(l.photos) ? l.photos : []).filter(function (x) { return x && (x.thumbnail || x.web_url); })[0];
      return ph ? (ph.thumbnail || ph.web_url) : (Array.isArray(l.photo_thumb_urls) && l.photo_thumb_urls[0]) || '';
    }
    function sentRow(l, s, booked) {
      var id = String(l.id), src = photoSrc(l), price = UI.fmtPrice(l.price_vnd);
      var spec = [UI.bed(cleanTxt(l.bedroom_label)), l.bathrooms != null && l.bathrooms !== '' ? UI.bath(l.bathrooms) : '', l.area_m2 ? l.area_m2 + 'm²' : ''].filter(Boolean).join(' · ');
      var where = [cleanTxt(l.street) && cleanTxt(l.street) !== listingTitle(l) ? cleanTxt(l.street) : '', UI.areaLabel(l)].filter(Boolean).join(', ');
      var st = booked ? UI.pill(T('Đặt xem'), 'open') : !n0(s.view_count) ? UI.pill(T('Chưa mở'), 'soon') : '<span class="v3-shl__no">' + esc(T('chưa đặt')) + '</span>';
      /* Lớp riêng v3-shl (không dùng .v3-lr): kiểu danh sách căn (chat/dense/lưới/ảnh) chỉ áp cho danh sách căn, màn này giữ dòng chung. */
      return '<a class="v3-shl" data-share-listing="' + esc(id) + '" href="' + U3.href('/listings/' + id) + '" data-go="/listings/' + esc(id) + '">' +
        '<span class="v3-shl__ph" aria-hidden="true">' + I.camera(20) + (src ? '<img src="' + esc(src) + '" alt="" loading="lazy" onerror="this.remove()">' : '') + '</span>' +
        '<span class="v3-shl__b"><b class="v3-shl__t">' + esc(listingTitle(l)) + '</b>' +
        '<span class="v3-shl__l2">' + esc(spec || '—') + '</span><span class="v3-shl__l3">' + esc(where || cleanTxt(l.title)) + '</span></span>' +
        '<span class="v3-shl__side"><span class="v3-shl__pr v3-num' + (price ? '' : ' is-none') + '">' + esc(price || T('Chưa có giá')) + '</span>' + st + '</span></a>';
    }
    function bookingNote(b) {
      return [b.listing_title && b.listing_title !== '—' ? UI.titleText(b.listing_title) : '', b.preferred_date ? T('muốn xem {date}', { date: b.preferred_date }) : '', b.created_at ? T('đặt {date}', { date: UI.dayShort(b.created_at) }) : ''].filter(Boolean).join(' · ');
    }
    function detail(s, d, books) {
      var tok = esc(s.token), off = !!(s.cancelled || s.expired), label = shareStateLabel(s);
      var listings = d && Array.isArray(d.listings) ? d.listings : null, bookedIds = {};
      books.forEach(function (b) { if (b.listing_id != null) bookedIds[String(b.listing_id)] = true; });
      var when = [s.created_at ? T('Đã gửi {when}', { when: UI.fmtDateTime(s.created_at) }) : '', s.expires_at ? T(s.expired ? 'hết hạn {date}' : 'hạn {date}', { date: UI.dayShort(s.expires_at) }) : ''].filter(Boolean).join(' · ');
      var stats = '<div class="v3-shd__stats">' +
        '<span><b class="v3-num">' + n0(s.view_count) + '</b>' + esc(TN('lần mở trang', n0(s.view_count))) + '</span>' +
        '<span><b class="v3-num">' + n0(s.booking_count) + '</b>' + esc(TN('đặt xem', n0(s.booking_count))) + '</span>' +
        '<span><b class="v3-num">' + n0(s.listing_count) + '</b>' + esc(TN('căn', n0(s.listing_count))) + '</span></div>';
      var acts = off ? '' : '<div class="v3-shd__act"><button type="button" class="tn-btn" data-share="open" data-token="' + tok + '">' + I.share(16) + esc(T('Mở trang')) + '</button>' +
        '<button type="button" class="tn-btn tn-btn--soft" data-share="copy" data-token="' + tok + '">' + I.link(16) + esc(T('Sao chép')) + '</button>' +
        '<button type="button" class="tn-btn tn-btn--danger" data-share="cancel" data-token="' + tok + '">' + I.close(16) + esc(T('Hủy trang')) + '</button></div>';
      var h = '<article class="tn-card v3-shd v3-sh' + (off ? ' is-off' : '') + '" data-share-detail="' + tok + '"><div class="v3-vwd__top">' + UI.avatar(s.client_name || T('Khách'), 44) +
        '<div class="v3-vw__b"><b class="v3-vwd__who">' + esc(s.client_name || T('Khách')) + '</b><span class="v3-vw__sub v3-num">' + esc(when || s.title || T('Trang giới thiệu căn')) + '</span></div>' +
        (off ? UI.pill(label, 'rented') : UI.pill(T('Đang mở'), 'open')) + '</div>' + stats + acts + '</article>';
      if (listings) {
        h += UI.sec(T('Căn đã gửi · {n}', { n: listings.length })) + (listings.length
          ? '<div class="v3-shd__lst">' + listings.map(function (l) { return sentRow(l, s, !!bookedIds[String(l.id)]); }).join('') + '</div>'
          : '<div class="tn-card">' + UI.note('home', T('Các căn trong trang này đã bị xóa khỏi danh mục.')) + '</div>');
      } else {
        h += UI.sec(T('Căn đã gửi · {n}', { n: n0(s.listing_count) })) + '<div class="tn-card">' + UI.note('share', TN('Trang gửi {n} căn.', n0(s.listing_count)) + ' ' +
          (off ? T('Trang đã đóng nên khách không mở được nữa.') : T('Bấm Mở trang để xem đúng những căn khách thấy.'))) + '</div>';
      }
      if (books.length) {
        h += UI.sec(T('Khách đặt xem')) + U3.fix(UI.rows(books.map(function (b) {
          return UI.row({ avatar: b.name || T('Khách'), label: b.name || T('Khách'), sub: bookingNote(b), pill: UI.callBtn(b.phone, b.name) });
        })));
      }
      return h;
    }
    UI.bindCalls(box);
    handle = UI.load(box, function () {
      var notFound = function (e) { if (e && e.status === 404) return null; throw e; };
      return Promise.all([API.shares(), API.share(tok0).then(null, notFound)]);
    }, function (res) {
      var s = null, d = res[1];
      (res[0].shares || []).forEach(function (x) { if (!s && String(x.token) === String(tok0)) s = x; });
      if (!s) return '';
      var books = d ? (d.bookings || []).map(function (b) {
        var l = (d.listings || []).filter(function (x) { return String(x.id) === String(b.listing_id); })[0];
        return Object.assign({ listing_title: l ? listingTitle(l) : '' }, b);
      }) : [];
      return detail(s, d, books);
    }, {
      what: T('trang giới thiệu căn'), skeleton: UI.skWrap(UI.sb('100%', 150, 'border-radius:16px;margin-top:12px') + '<div class="v3-gap">' + UI.sb('100%', 180, 'border-radius:20px') + '</div>'), errorHtml: U3.loadError(T('trang chia sẻ')),
      empty: UI.msg('search', T('Không tìm thấy trang giới thiệu căn'), esc(T('Trang này có thể đã bị xóa hoặc không thuộc tài khoản đang đăng nhập.')),
        '<a class="tn-btn tn-btn--soft" href="' + U3.href('/shares') + '" data-go="/shares">' + esc(T('Về Căn đã gửi')) + '</a>', 'alert')
    });
    return { buttons: function () { return {}; } };
  });
})();
