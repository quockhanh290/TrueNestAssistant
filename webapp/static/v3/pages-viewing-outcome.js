/* TrueNest v3 OUTCOMEUI (Khanh duyệt 29/11): Kết quả buổi xem (/viewings/:id/outcome), chỉ buổi xem của khách TrueNest.
 * Mẫu duyệt: ui/mock-v3-outcome-2026-11-29/ (README.md liệt kê câu chữ và 7 điểm khác bot). Câu chữ bốn mức và câu "đã ghi ..." chép từ
 * reminders/feat_remind_viewings.py (OUTCOME_LABELS, OUTCOME_DONE, home_question). Luật nghiệp vụ nằm ở máy chủ (db/deal_outcome.py):
 * trang chỉ gọi GET/POST /api/viewing/<id>/outcome qua TrueNestAPI, không tự viết lại luật.
 * Mỗi căn một chọn Chốt / Sắp chốt / Cân nhắc / Loại; nút đáy tự vẽ "Lưu kết quả · n/N căn", nút phụ "Khách không đến".
 * Bốn trạng thái: đang tải (skeleton), rỗng (đã có kết quả), lỗi mạng (Thử lại), 401 (UI.errorState). */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, U3 = window.TrueNestUI3, F = window.TrueNestForms, esc = UI.esc;
  var T = UI.T || function (x) { return x; }, TK = UI.TK || function (x) { return x; };   /* BROKER-EN nhóm 5 */
  function nm(s) { return s === 'Căn đã xem' ? TK('Căn đã xem', 'Căn đã xem|title') : UI.titleText(s); }   /* tên căn do máy chủ ghép */

  function svg(d, s) { return '<svg width="' + s + '" height="' + s + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + d + '</svg>'; }
  var IC = {
    closed: svg('<path d="M2.586 17.414A2 2 0 0 0 2 18.828V21a1 1 0 0 0 1 1h3a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h1a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h.172a2 2 0 0 0 1.414-.586l.814-.814a6.5 6.5 0 1 0-4-4z" /> <circle cx="16.5" cy="7.5" r=".5" fill="currentColor" />', 18),
    closing: svg('<path d="M5 22h14" /> <path d="M5 2h14" /> <path d="M17 22v-4.172a2 2 0 0 0-.586-1.414L12 12l-4.414 4.414A2 2 0 0 0 7 17.828V22" /> <path d="M7 2v4.172a2 2 0 0 0 .586 1.414L12 12l4.414-4.414A2 2 0 0 0 17 6.172V2" />', 18),
    considering: svg('<path d="M22 17a2 2 0 0 1-2 2H6.828a2 2 0 0 0-1.414.586l-2.202 2.202A.71.71 0 0 1 2 21.286V5a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2z" />', 18),
    dropped: svg('<circle cx="12" cy="12" r="10" /> <path d="m15 9-6 6" /> <path d="m9 9 6 6" />', 18),
    check: svg('<path d="M20 6 9 17l-5-5" />', 18),
    info: svg('<circle cx="12" cy="12" r="10" /> <path d="M12 16v-4" /> <path d="M12 8h.01" />', 18),
    cal: svg('<path d="M8 2v3" /> <path d="M16 2v3" /> <rect x="3" y="3" width="18" height="18" rx="2" /> <path d="M3 9h18" />', 16),
    wallet: svg('<path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1" /> <path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4" />', 18),
    photo: svg('<rect width="18" height="18" x="3" y="3" rx="2" ry="2" /> <circle cx="9" cy="9" r="2" /> <path d="m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21" />', 22)
  };
  /* reminders/feat_remind_viewings.py OUTCOME_LABELS (bỏ emoji, dùng icon nét đơn sắc) và OUTCOME_DONE */
  var OPTS = [['closed', 'Chốt'], ['closing', 'Sắp chốt'], ['considering', 'Cân nhắc'], ['dropped', 'Loại']];
  function optText(k, vi) { return TK(vi, vi + '|result'); }
  var DONE = { closed: 'khách đã chốt', closing: 'đang tiến tới chốt', considering: 'khách còn cân nhắc', dropped: 'khách đã loại' };
  function doneText(k) { return DONE[k] ? TK(DONE[k], DONE[k] + '|done') : k; }

  function goBtn(path, label, cls) { return '<a class="tn-btn ' + (cls || 'tn-btn--soft') + '" href="' + U3.href(path) + '" data-go="' + esc(path) + '">' + label + '</a>'; }
  function whenText(sec) {
    if (sec == null) return '';
    var dt = UI.splitDT(sec); return dt.s + ' ' + dt.t;
  }
  function skeleton() {
    var card = UI.sb('100%', 150, 'border-radius:20px;margin-top:10px');
    return UI.skWrap(UI.sb('60%', 30, 'margin:12px 4px 8px') + UI.sb('35%', 18, 'margin:0 4px 14px') + UI.sb('100%', 68, 'border-radius:20px') + card + card + card);
  }

  App.route('/viewings/:id/outcome', T('Kết quả buổi xem'), function (ctx) {
    var vid = ctx.params.id, data = null, picks = {}, mode = 'form', saved = null, busy = false, keys = {}, handle, asked = {};
    ctx.el.innerHTML = '<div class="tn-page v3-page v3-oc" data-oc><div data-oc-box></div></div>';
    var box = ctx.el.querySelector('[data-oc-box]');

    function head(title, sub) { return '<h1 class="v3-h1">' + esc(title) + '</h1>' + (sub ? '<p class="v3-oc__sub">' + esc(sub) + '</p>' : ''); }
    function who(d) {
      return '<div class="tn-card v3-oc__who">' + UI.avatar(d.client_name || T('Khách'), 44) + '<div class="v3-oc__wb"><b>' + esc(d.client_name || T('Khách')) + '</b><span>' + esc(whenText(d.scheduled_at)) + '</span></div>' +
        UI.pill(T('Khách từ TrueNest'), 'open') + '</div>';
    }
    function openHomes() { return (data.homes || []).filter(function (h) { return !h.outcome; }); }
    function picked() { return openHomes().filter(function (h) { return picks[h.listing_id]; }); }
    function homeCard(h, i, n, o) {
      var ph = '<span class="v3-oc__ph" aria-hidden="true">' + IC.photo + (h.photo ? '<img src="' + esc(h.photo) + '" alt="" loading="lazy" onerror="this.remove()">' : '') + '</span>';
      var top = '<div class="v3-oc__top">' + ph + '<div class="v3-oc__hb"><b>' + esc(nm(h.title)) + '</b>' + (h.sub ? '<span>' + esc(nm(h.sub)) + '</span>' : '') + '</div>' + (n > 1 ? '<span class="v3-oc__n">' + esc(T('Căn {i}/{n}', { i: i + 1, n: n })) + '</span>' : '') + '</div>';
      var body = '', pick = o.locked ? h.outcome : picks[h.listing_id];
      if (o.locked) {
        body = '<div class="v3-oc__done">' + IC.check + '<span>' + esc(T('Đã ghi: {result}', { result: doneText(pick) })) + '</span></div>';
        /* XRENTCONFIRM: căn của MG khác -> máy chủ trả owner_asked_text, đúng câu bot nói với MG */
        if (pick === 'closed' && asked[h.listing_id]) body += '<div class="v3-oc__hint" data-owner-asked>' + IC.info + '<span>' + esc(UI.sv(asked[h.listing_id])) + '</span></div>';
        if (pick === 'closed' && o.deal) body += '<div class="v3-oc__ask"><b>' + esc(T('Ghi nhận giao dịch luôn để TrueNest tính phí nhé?')) + '</b>' + (o.dealBtn ? '<button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-deal="' + esc(h.listing_id) + '">' + IC.wallet + esc(T('Ghi nhận giao dịch')) + '</button>' : '') + '</div>';
      } else {
        body = '<div class="v3-oc__opts" role="radiogroup" aria-label="' + esc(T('Khách thế nào ạ?')) + '">' + OPTS.map(function (x) {
          return '<button type="button" class="v3-oc__opt" role="radio" aria-checked="' + (pick === x[0] ? 'true' : 'false') + '" data-pick="' + x[0] + '" data-lid="' + esc(h.listing_id) + '">' + IC[x[0]] + esc(optText(x[0], x[1])) + '</button>';
        }).join('') + '</div>';
        if (pick === 'closed') body += '<div class="v3-oc__hint">' + IC.info + '<span>' + esc(T('Lưu xong sẽ hỏi ghi nhận giao dịch để TrueNest tính phí.')) + '</span></div>';
      }
      return '<div class="tn-card v3-oc__home" data-home="' + esc(h.listing_id) + '">' + top + body + '</div>';
    }
    function form() {
      var n = (data.homes || []).length;
      return head(T('Kết quả buổi xem'), T('Khách thế nào ạ?')) + who(data) + (data.homes || []).map(function (h, i) { return homeCard(h, i, n, { locked: !!h.outcome, deal: true }); }).join('');
    }
    function savedView() {
      var n = (data.homes || []).length, firstClosed = null;
      (data.homes || []).forEach(function (h) { if (!firstClosed && h.outcome === 'closed') firstClosed = h; });
      return head(T('Đã lưu kết quả'), T('Buổi xem với {name} · {when}', { name: data.client_name || T('khách|the'), when: whenText(data.scheduled_at) })) +
        (data.homes || []).map(function (h, i) { return homeCard(h, i, n, { locked: true, deal: true, dealBtn: !!(data.client_id && firstClosed && h !== firstClosed) }); }).join('');
    }
    function noShowView() {
      var d = data;
      return head(T('Đã ghi khách không đến'), T('Buổi xem chuyển sang Đã hủy với ghi chú Khách không đến.')) + who(d) +
        (d.client_id ? '<div class="tn-card v3-oc__ask2"><b>' + esc(T('Có muốn hẹn lại với {name} không?', { name: d.client_name || T('khách|the') })) + '</b><div class="v3-oc__col">' +
          '<button type="button" class="tn-btn" data-rebook>' + IC.cal + esc(T('Hẹn lại')) + '</button>' +
          goBtn('/viewings?tab=past', esc(T('Để sau'))) + '</div></div>' : '<div class="v3-oc__col">' + goBtn('/viewings?tab=past', esc(T('Về lịch xem'))) + '</div>');
    }
    function emptyView(d) {
      var no = d.happened === false;
      if (d.status === 'cancelled' && !no) return UI.msg('search', T('Lịch này đã hủy'), esc(T('Buổi xem này đã bị hủy nên không ghi kết quả được. Xem lại ở Lịch xem.')), goBtn('/viewings?tab=past', esc(T('Về lịch xem'))), 'alert');
      return UI.msg('check', T(no ? 'Buổi xem này đã ghi khách không đến' : 'Buổi xem này đã có kết quả'),
        esc(T(no ? 'Lịch đã chuyển sang Đã hủy. Xem lại ở Lịch xem.' : 'Câu này đã xử lý rồi. Xem lại kết quả ở Lịch xem.')), goBtn('/viewings?tab=past', esc(T('Về lịch xem'))));
    }
    function notFound() {
      return UI.msg('search', T('Lịch này không còn nữa'), esc(T('Buổi xem này có thể đã bị hủy hoặc không phải khách từ TrueNest của tài khoản đang đăng nhập.')), goBtn('/viewings', esc(T('Về lịch xem'))), 'alert');
    }
    function paint() {
      if (!data) return;
      box.innerHTML = mode === 'noshow' ? noShowView() : mode === 'saved' ? savedView() : (!data.open && mode === 'form' ? emptyView(data) : form());
      App.refreshChrome();
    }

    function openDeal(lid) {
      var h = (data.homes || []).filter(function (x) { return x.listing_id === lid; })[0] || {};
      var args = { client_id: data.client_id, client_label: data.client_name || T('Khách'), listing_id: lid, listing_ids: [lid], listing_labels: h.title || '' };
      F.open('/deals/new', args);
    }

    /* Lưu từng căn qua cùng API/luật của bot; lỗi giữa chừng thì tải lại từ máy chủ để căn đã ghi hiện đã khóa. */
    function save() {
      var list = picked(); if (busy || !list.length) return;
      busy = true; PF.haptic.tap(); App.refreshChrome();
      var i = 0;
      (function next() {
        if (i >= list.length) {
          busy = false; PF.haptic.success(); keys = {};
          API.viewingOutcome(vid).then(function (d) { data = d; picks = {}; mode = 'saved'; paint(); }, function () { mode = 'saved'; paint(); });
          return;
        }
        var h = list[i], o = picks[h.listing_id], k = keys[h.listing_id + ':' + o] = keys[h.listing_id + ':' + o] || API.newKey();
        API.saveViewingOutcome(vid, h.listing_id, o, k).then(function (r) { h.outcome = o; if (r && r.owner_asked_text) asked[h.listing_id] = r.owner_asked_text; i += 1; next(); }, function (e) {
          busy = false; PF.haptic.error(); UI.toast(UI.errorText(e));
          if (e && (e.status === 400 || e.status === 404 || e.status === 409)) handle.reload(); else App.refreshChrome();
        });
      })();
    }
    function noShow() {
      if (busy) return;
      PF.confirm(T('Ghi khách không đến? Lịch chuyển sang Đã hủy với ghi chú Khách không đến.'), function (ok) {
        if (!ok) return;
        busy = true; App.refreshChrome();
        keys.noshow = keys.noshow || API.newKey();
        API.viewingNoShow(vid, keys.noshow).then(function () {
          busy = false; PF.haptic.success(); delete keys.noshow; mode = 'noshow'; paint();
        }, function (e) {
          busy = false; PF.haptic.error(); UI.toast(UI.errorText(e));
          if (e && (e.status === 404 || e.status === 409)) handle.reload(); else App.refreshChrome();
        });
      });
    }

    ctx.el.addEventListener('click', function (e) {
      var p = e.target.closest('[data-pick]');
      if (p && !busy && mode === 'form') {
        PF.haptic.select(); picks[p.getAttribute('data-lid')] = p.getAttribute('data-pick'); paint(); return;
      }
      var d = e.target.closest('[data-deal]'); if (d) { PF.haptic.tap(); openDeal(d.getAttribute('data-deal')); return; }
      if (e.target.closest('[data-rebook]') && data) { PF.haptic.tap(); F.open('/viewings/new', { client_id: data.client_id, client_label: data.client_name || T('Khách') }); }
    });

    handle = UI.load(box, function () { return API.viewingOutcome(vid); }, function (d) {
      data = d; if (mode !== 'form') mode = 'form'; picks = {};
      return !d.open ? emptyView(d) : form();
    }, {
      what: 'buổi xem', skeleton: skeleton(),
      errorHtml: function (e) { return e && (e.status === 404 || e.status === 409) ? notFound() : U3.fix(UI.errorState(e, 'buổi xem')); },
      onData: function () { App.refreshChrome(); }, onError: function () { data = null; App.refreshChrome(); }
    });

    return {
      buttons: function () {
        if (!data) return {};
        if (mode === 'saved') {
          var fc = (data.homes || []).filter(function (h) { return h.outcome === 'closed'; })[0];
          return fc && data.client_id ? { main: { text: T('Ghi nhận giao dịch'), icon: IC.wallet, onClick: function () { openDeal(fc.listing_id); } }, secondary: { text: T('Để sau'), onClick: function () { App.replace('/viewings?tab=past'); } } } : {};
        }
        if (mode !== 'form' || !data.open) return {};
        var n = picked().length, total = openHomes().length;
        return {
          main: { text: n ? (total === 1 ? T('Lưu kết quả · {n}/{total} căn|total1', { n: n, total: total }) : T('Lưu kết quả · {n}/{total} căn', { n: n, total: total })) : T('Lưu kết quả'), onClick: save, disabled: !n, loading: busy },
          secondary: { text: T('Khách không đến'), onClick: noShow, destructive: true, disabled: busy }
        };
      }
    };
  });
})();
