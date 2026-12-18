/* TrueNest v3 N5: Yêu cầu đang tìm của môi giới khác (/xbroker) và Đề xuất căn (/xbroker/:id).
 * Dữ liệu, luật chọn tối đa N căn, bước xác nhận còn trống cho yêu cầu x2, nhả chỗ, khung từ chối theo loại, nút "Giữ chỗ" của yêu cầu kiểu cũ:
 * chép đúng từ v2 (GET /api/xbroker, GET/POST /api/propose/<id>, POST .../release, hold). Chỉ đổi giao diện sang v3 (dòng ba hàng, thẻ căn có ô chọn, nút đáy tự vẽ).
 * Dữ liệu chỉ qua TrueNestAPI; liên kết qua TrueNestUI3.href. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, U3 = window.TrueNestUI3, I = UI.ICON, esc = UI.esc;
  var T = UI.T, TN = UI.TN, TK = UI.TK, EN = UI.lang() === 'en';   /* BROKER-EN nhom 6: chu Viet goc la khoa, tieng Viet khong doi */
  var titleOf = UI.listingTitle;

  function clean(s) { return (!s || s === '—' || s === '-') ? '' : String(s); }
  function n0(v) { var n = Number(v); return isFinite(n) ? n : 0; }
  function bedLabel(n) {
    if (n === null || n === undefined || n === '') return '';
    if (String(n).toLowerCase() === 'studio') return 'Studio';
    return Number(n) === 0 ? 'Studio' : UI.bed(n + 'PN');
  }

  /* ---------------------------------------------------------------- /xbroker */
  /* trial = { allowed, remaining (-1 = không giới hạn), required_tier } của máy chủ */
  function xbTrial(data) {
    var tr = data.trial || {};
    if (tr.allowed === false) {
      var lockMsg = tr.required_tier === 'premium'
        ? T('Đã hết lượt thử trả lời yêu cầu. Cần gói {plan} để trả lời tiếp.', { plan: 'Premium' })
        : T('Đã hết lượt thử trả lời yêu cầu. Cần gói cao hơn để trả lời tiếp.');
      return '<div class="tn-card v3-gap" role="alert">' + UI.noteHtml('lock', esc(lockMsg) +' <a href="' + U3.href('/profile/upgrade') + '" data-go="/profile/upgrade" class="v3-link">' + esc(T('Xem các gói')) + ' ›</a>') + '</div>';
    }
    if (tr.allowed === true && Number(tr.remaining) >= 0) return '<div class="tn-card v3-gap">' + UI.note('clock', TN('Còn {n} lượt thử trả lời yêu cầu.', Number(tr.remaining))) + '</div>';
    return '';
  }
  function xbRow(r) {
    var bits = [], urg = r.urgency === 'urgent', mine = n0(r.my_count), fit = n0(r.match_count);
    var bed = r.bedrooms !== null && r.bedrooms !== undefined && r.bedrooms !== '' ? Number(r.bedrooms) : null;
    if (bed !== null) bits.push(bed === 0 ? 'Studio' : UI.bed(bed + 'PN'));
    if (r.district) bits.push(r.district);
    var title = bits.join(' · ') || UI.reqText(clean(r.summary)) || TK('Yêu cầu', 'Yêu cầu tìm căn');
    var price = r.budget_max ? T('đến {price}', { price: UI.fmtPrice(r.budget_max) }) : '';
    var l2 = T(urg ? 'Gấp · còn {n} ngày' : 'Từ môi giới khác · còn {n} ngày', { n: n0(r.days_left) });
    var l3 = (mine ? '<span class="tn-sent">' + I.check(14) + esc(TN('Đã gửi {n} căn', mine)) + '</span>' : '<span>' + esc(T('{n} căn hợp', { n: fit })) + '</span>') + ' <span>' + esc(T('· {n}/{cap} căn đã đề xuất', { n: n0(r.proposed_total), cap: n0(r.cap || 15) })) + '</span>';
    /* XBROKER3: với căn B đã gửi, dòng hai là "Chưa xem" / "Đã xem lúc HH:MM dd/mm" (người đăng đã mở bảng đề xuất; không lộ tên). Số ngày còn lại xem ở chi tiết. */
    if (mine && r.seen_label) l2 = urg ? T('Gấp · {seen}', { seen: UI.sv(r.seen_label) }) : UI.sv(r.seen_label);
    return U3.clientRow({ to: '/xbroker/' + encodeURIComponent(r.id), name: title, l2: l2, l3: l3, side: price ? '<span class="v3-dl__pr v3-num">' + esc(price) + '</span>' : '' });
  }
  function xbX2(list) {
    var fit = list.filter(function (r) { return !n0(r.my_count); }), sent = list.filter(function (r) { return n0(r.my_count); });
    var h = '';
    if (fit.length) h += UI.sec(T('Phù hợp với danh mục cho thuê · {n}', { n: fit.length })) + '<div class="tn-rows v3-grp">' + fit.map(xbRow).join('') + '</div>';
    if (sent.length) h += UI.sec(T('Đã đề xuất · {n}', { n: sent.length })) + '<div class="tn-rows v3-grp">' + sent.map(xbRow).join('') + '</div>';
    return h + '<div class="tn-fnote">' + esc(T('Xếp theo thời gian đăng. Tên và số điện thoại khách không hiện.')) + '</div>';
  }

  function xbMineRow(r) {
    var state = r.request_state || 'open', side = '', l3 = '';
    if (state === 'closed') side = UI.pill(T('Đã đóng'), 'rented');
    else if (state === 'expired') side = UI.pill(T('Hết hạn'), 'rented');
    else {
      side = '<span class="v3-dl__pr">' + esc(T('còn {n} ngày', { n: n0(r.days_left) })) + '</span>';
      l3 = TN('{n} căn đề xuất', n0(r.proposed_total));
    }
    return U3.clientRow({
      to: '/xbroker/board/' + encodeURIComponent(r.id),
      name: clean(r.client_name) || T('Khách'),
      l2: UI.reqText(clean(r.summary)) || T('Yêu cầu tìm căn'),
      l3: l3,
      side: side
    });
  }

  App.route('/xbroker', function () { return T('Yêu cầu đang tìm'); }, function (ctx) {
    ctx.el.innerHTML = U3.page(T('Yêu cầu đang tìm'),
      '<div class="v3-seg" role="tablist" aria-label="' + esc(T('Yêu cầu liên môi giới')) + '">' +
        '<button type="button" role="tab" data-xb-tab="mine" aria-selected="true">' + esc(T('Tôi gửi')) + ' <span data-xb-mine-count></span></button>' +
        '<button type="button" role="tab" data-xb-tab="incoming" aria-selected="false">' + esc(T('Gửi tới tôi')) + ' <span data-xb-incoming-count></span></button>' +
      '</div><div data-xb-panel="mine"><div data-mine></div></div><div data-xb-panel="incoming" hidden><div data-list></div></div>');
    var list = ctx.el.querySelector('[data-list]'), mine = ctx.el.querySelector('[data-mine]');
    var holding = false, holdError = '', loader, active = 'mine', incomingReady = false;
    function selectTab(tab, haptic) {
      if (tab === active && incomingReady) return;
      active = tab;
      Array.prototype.forEach.call(ctx.el.querySelectorAll('[data-xb-tab]'), function (b) {
        b.setAttribute('aria-selected', b.getAttribute('data-xb-tab') === tab ? 'true' : 'false');
      });
      Array.prototype.forEach.call(ctx.el.querySelectorAll('[data-xb-panel]'), function (p) {
        p.hidden = p.getAttribute('data-xb-panel') !== tab;
      });
      if (haptic) PF.haptic.select();
    }
    ctx.el.addEventListener('click', function (ev) {
      var tab = ev.target.closest('[data-xb-tab]');
      if (tab) selectTab(tab.getAttribute('data-xb-tab'), true);
    });
    UI.load(mine, function () { return API.xbrokerMine(); }, function (data) {
      var rows = data.requests || [];
      ctx.el.querySelector('[data-xb-mine-count]').textContent = rows.length;
      if (!rows.length) return '';
      return '<div class="tn-rows v3-grp">' + rows.map(xbMineRow).join('') + '</div>';
    }, {
      what: 'yêu cầu đã gửi', skeleton: U3.clientSkeleton(3, false), errorHtml: U3.loadError('yêu cầu đã gửi'),
      /* V3FIX 27/11: lối tạo yêu cầu thật là nút "Đăng tìm liên môi giới" ở chi tiết khách (pages-clients data-xpost) -> dẫn tới danh sách khách. */
      empty: UI.emptyState('link', T('Chưa gửi yêu cầu nào'), T('Mở một khách rồi bấm Đăng tìm liên môi giới để gửi yêu cầu.'),
        '<a class="tn-btn tn-btn--soft" href="' + U3.href('/clients') + '" data-go="/clients">' + esc(T('Chọn khách để đăng tìm')) + '</a>')
    });
    loader = UI.load(list, function () { return API.xbroker(); }, function (data) {
      var all = data.requests || [];
      ctx.el.querySelector('[data-xb-incoming-count]').textContent = all.length;
      incomingReady = true;
      selectTab(all.length ? 'incoming' : 'mine', false);
      if (!all.length) return '';
      /* XBROKER2 R2B: yêu cầu x2 vẽ dòng ba hàng, nhóm "Hợp với kho" / "Đã đề xuất"; yêu cầu cũ (nhóm Telegram) giữ nguyên bên dưới. */
      var x2 = all.filter(function (r) { return r.x2; }), rs = all.filter(function (r) { return !r.x2; });
      var xh = x2.length ? xbX2(x2) : '';
      if (!rs.length) return xh + xbTrial(data);
      var urgent = rs.filter(function (r) { return r.urgency === 'urgent'; }).length;
      var open = rs.filter(function (r) { return n0(r.response_count) < n0(r.max_responders); }).length;
      var h = '<div class="v3-tiles">' +
        U3.tile({ icon: 'link', acc: 'blue', label: T('Yêu cầu'), value: rs.length, hint: T('từ môi giới khác') }) +
        U3.tile({ icon: 'alert', acc: 'red', label: T('Gấp'), value: urgent, hint: urgent ? T('cần trả lời sớm') : T('không có yêu cầu gấp') }) + '</div>' +
        '<div class="v3-count"><span>' + esc(T('Còn chỗ: {n}', { n: '\u0001' })).replace('\u0001', '<b>' + open + '</b>') + '</span></div>';
      h += xbTrial(data);
      h += '<div class="v3-count"><span><b>' + esc(TN('{n} yêu cầu', rs.length)) + '</b></span></div>';
      if (holdError) h += '<div class="tn-banner tn-banner--warn" role="alert">' + I.alert(20) + '<div class="tn-banner__t"><b>' + esc(T('Chưa giữ được chỗ')) + '</b>' + esc(holdError) + '</div></div>';
      return xh + h + '<div class="tn-rows v3-grp">' + rs.map(function (r) {
        var urg = r.urgency === 'urgent', bits = [];
        if (r.bedrooms !== null && r.bedrooms !== undefined && r.bedrooms !== '') bits.push(Number(r.bedrooms) === 0 ? 'Studio' : UI.bed(r.bedrooms + 'PN'));
        if (r.budget_max) bits.push(T('đến {price}', { price: UI.fmtPrice(r.budget_max) }));
        if (r.district) bits.push(r.district);
        var title = UI.reqText(clean(r.summary)) || bits.join(' · ') || TK('Yêu cầu', 'Yêu cầu tìm căn');
        var sub = [r.summary && bits.length ? bits.join(' · ') : '', T('{n}/{max} môi giới đã trả lời', { n: n0(r.response_count), max: n0(r.max_responders) })].filter(Boolean);
        if (r.has_slot) sub.push(r.answered ? T('Đã gửi căn') : T('Đang giữ chỗ') + (r.slot_minutes_left != null ? ' · ' + T('còn {n} phút', { n: Number(r.slot_minutes_left) }) : ''));
        var row = U3.clientRow({ to: '/xbroker/' + encodeURIComponent(r.id), name: title, l2: sub.join(' · '), side: urg ? UI.pill(T('Gấp'), 'urgent') : '' });
        return !r.has_slot && !r.answered ? '<div class="tn-rowx">' + row + '<button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-hold="' + esc(r.id) + '">' + esc(T('Giữ chỗ')) + '</button></div>' : row;
      }).join('') + '</div>';
    }, {
      what: 'yêu cầu từ môi giới khác', skeleton: U3.clientSkeleton(4, true), errorHtml: U3.loadError('yêu cầu từ môi giới khác'),
      empty: UI.emptyState('link', T('Chưa có yêu cầu nào'), T('Bot sẽ nhắn khi có yêu cầu khớp với căn đang có, nếu bật thông báo Khách khớp căn đang có.'),
        '<a class="tn-btn tn-btn--soft" href="' + U3.href('/profile/notifications') + '" data-go="/profile/notifications">' + esc(T('Cài đặt thông báo')) + '</a>')
    });
    list.addEventListener('click', function (ev) {
      var b = ev.target.closest('[data-hold]'); if (!b || holding) return;
      ev.preventDefault(); ev.stopPropagation();
      holding = true; holdError = ''; b.disabled = true; PF.haptic.tap();
      API.holdXbroker(b.getAttribute('data-hold'), API.newKey()).then(function () {
        holding = false; PF.haptic.success(); loader.reload();
      }, function (e) {
        holding = false; PF.haptic.error();
        holdError = UI.errorText(e);
        loader.reload();
      });
    });
    return { buttons: function () { return {}; } };
  });

  /* ---------------------------------------------------------------- /xbroker/:id */
  var PTYPE = { apartment: 'Căn hộ', studio: 'Studio', house: 'Nhà phố', villa: 'Biệt thự', room: 'Phòng trọ' };
  function needTags(c) {
    var chips = [];
    var bedrooms = Array.isArray(c.accepted_bedrooms) ? c.accepted_bedrooms : [];
    var labels = Array.isArray(c.bedroom_choice_labels) ? c.bedroom_choice_labels : [];
    if (bedrooms.length) bedrooms.forEach(function (b, i) { var label = UI.reqText(labels[i] || bedLabel(b)); if (label) chips.push(label); });
    if (!bedrooms.length) { var b = bedLabel(c.bedrooms); if (b) chips.push(b); }
    if (!bedrooms.length && labels.length) labels.forEach(function (label) { if (label) chips.push(UI.reqText(label)); });
    var lo = Number(c.budget_min) || 0, hi = Number(c.budget_max) || 0;
    if (lo && hi) chips.push(T('{lo} – {hi}/tháng', { lo: UI.fmtPrice(lo).replace(EN ? /M$/ : 'tr', ''), hi: UI.fmtPrice(hi) }));
    else if (hi) chips.push(c.budget_approx ? T('khoảng {price}', { price: UI.fmtPrice(hi) }) + T('/tháng') : T('≤ {price}/tháng', { price: UI.fmtPrice(hi) }));
    else if (lo) chips.push(T('≥ {price}/tháng', { price: UI.fmtPrice(lo) }));
    if (c.district) chips.push(c.district);
    if (c.ward) chips.push(c.ward);
    (Array.isArray(c.accepted_areas) ? c.accepted_areas : []).forEach(function (area) {
      if (area && typeof area === 'object') { if (area.ward) chips.push(area.ward); else if (area.district) chips.push(area.district); }
      else if (area) chips.push(area);
    });
    (Array.isArray(c.excluded_areas) ? c.excluded_areas : []).forEach(function (area) {
      var label = area && typeof area === 'object' ? (area.ward || area.district) : area;
      if (label) chips.push(T('Trừ {label}', { label: label }));
    });
    if (c.property_type) chips.push(PTYPE[c.property_type] ? T(PTYPE[c.property_type]) : c.property_type);
    return chips;
  }
  function tagsHtml(chips) { return '<div class="tn-id__tags">' + chips.map(function (x, i) { return '<span class="tn-tg' + (i === 0 ? ' tn-tg--hl' : '') + '">' + esc(x) + '</span>'; }).join('') + '</div>'; }
  var CRIT = { bedrooms: 'số phòng ngủ', budget: 'ngân sách', district: 'khu vực', property_type: 'loại nhà' };
  function critLabel(k) { return k === 'property_type' ? TK('loại nhà', 'loại nhà (tiêu chí cứng)') : T(CRIT[k]); }
  var FRESH_KEY = { 'Mới': 'open', 'Cần cập nhật': 'soon', 'Cũ': 'soon', 'Rất cũ': 'soon', 'Quá cũ': 'urgent' };
  function freshPill(l) {
    if (!l.freshness_label) return '';
    var age = Number(l.age_days);
    return UI.pill(l.freshness_label === 'Mới' ? TK('Mới', 'Tin còn mới') : T(l.freshness_label), FRESH_KEY[l.freshness_label] || 'soon') +
      (isFinite(age) && l.age_days !== null ? ' <span class="tn-hint">' + esc(age < 1 ? T('hôm nay') : T('{n} ngày trước', { n: Math.floor(age) })) + '</span>' : '');
  }
  function photoOf(l) {
    var entries = Array.isArray(l.photos) ? l.photos : [];
    var first = entries.filter(function (x) { return x && (x.thumbnail || x.web_url); })[0] || {};
    var src = first.thumbnail || first.web_url || '';
    if (!src && typeof l.photo === 'string' && l.photo) src = l.photo;
    return '<span class="v3-ml__ph" aria-hidden="true"><span class="v3-ml__ph0">' + I.camera(22) + '</span>' + (src ? '<img src="' + esc(src) + '" alt="" loading="lazy" onerror="this.remove()">' : '') + '</span>';
  }
  /* Thẻ căn có ô chọn: hàng 1 tên, hàng 2 thông số, hàng 3 khu + độ mới (+ Đã gửi); cột phải giá + điểm khớp. */
  function pickRow(l, on, sent) {
    var id = String(l.id), price = UI.fmtPrice(l.price_vnd), plain = UI.titleText(l.title_plain) || titleOf(l), score = Number(l.match_score);
    var bits = [UI.bedShort ? UI.bedShort(clean(l.bedroom_label)) : UI.bed(clean(l.bedroom_label)), l.bathrooms ? (UI.bathShort || UI.bath)(l.bathrooms) : '', l.area_m2 ? l.area_m2 + ' m²' : ''].filter(Boolean).join(' · ');
    var l3 = esc([UI.sv(l.title_hint), l.district].filter(Boolean).join(' · ')) + (l.freshness_label && l.freshness_label !== 'Quá cũ' ? ' ' + freshPill(l) : (l.freshness_label ? ' ' + freshPill(l) : ''));
    return '<div class="v3-ml' + (on ? ' is-on' : '') + '" data-id="' + esc(id) + '">' +
      '<button type="button" class="v3-ml__pick" data-pick="' + esc(id) + '" aria-pressed="' + (on ? 'true' : 'false') + '" aria-label="' + esc(T('Chọn {name}', { name: plain })) + '"><i class="v3-ck" aria-hidden="true">' + (on ? I.check(14) : '') + '</i></button>' +
      '<a class="v3-ml__go" href="' + U3.href('/listings/' + encodeURIComponent(id)) + '" data-go="/listings/' + esc(encodeURIComponent(id)) + '">' + photoOf(l) +
      '<span class="v3-ml__b"><span class="v3-ml__l1">' + esc(plain) + '</span><span class="v3-ml__l2"><span class="v3-ell">' + esc(bits) + '</span></span><span class="v3-ml__l3">' + l3 + '</span></span>' +
      '<span class="v3-ml__side"><span class="v3-ml__pr v3-num' + (price ? '' : ' is-none') + '">' + esc(price || T('Chưa có giá')) + '</span>' +
      (sent ? UI.pill(T('Đã gửi'), 'open', 'check') : (isFinite(score) && l.freshness_label !== 'Quá cũ' ? '<span class="v3-bd">' + esc(TK('Phù hợp {score}', 'Hợp {score}', { score: Math.max(0, Math.min(100, Math.round(score))) })) + '</span>' : '')) + '</span></a></div>';
  }
  function pickSkeleton() {
    var one = '<div class="v3-ml v3-ml--sk"><span class="v3-ml__ph tn-skb"></span><span class="v3-ml__b">' + UI.sb('58%', 16) + UI.sb('82%', 12, 'margin-top:4px') + UI.sb('68%', 12, 'margin-top:4px') + '</span></div>';
    return UI.skWrap('<div class="tn-card tn-id">' + UI.sb('70%', 16) + UI.sb('50%', 20, 'margin-top:8px') + '</div><div class="v3-gap tn-rows v3-grp">' + one + one + one + '</div>');
  }

  App.route('/xbroker/:id', 'TrueNest', function (ctx) {
    var id = ctx.params.id, releasing = false, declining = false, sending = false, handle = null;
    var sel = {}, sent = {}, items = [], maxN = 5, blocked = '', key = API.newKey(), lastErr = '', refusal = null;
    /* XBROKER2 R2B: yêu cầu liên MG hỏi "Căn còn trống?" từng căn trước MỖI lần gửi (máy chủ bắt buộc). */
    var isX2 = false, confirming = false, avail = {};
    ctx.el.innerHTML = '<div class="tn-page v3-page v3-detail"><h1 class="sr-only">' + esc(T('Đề xuất căn')) + '</h1><div data-body></div></div>';
    var body = ctx.el.querySelector('[data-body]');
    /* Tiêu đề khung từ chối theo loại (kind) máy chủ trả; nội dung là câu error_vi của máy chủ. */
    var REFUSAL_TITLE = { closed: 'Yêu cầu đã đóng', expired: 'Yêu cầu đã đóng', full: 'Đã đủ môi giới', priority_window: 'Đang trong lượt ưu tiên', priority_listing: 'Tin chưa đủ điểm ưu tiên', debt: 'Còn nợ phí sàn', banned: 'Tạm khoá đề xuất', propose_cooldown: 'Tạm khoá đề xuất',
      availability_required: 'Cần xác nhận còn trống', all_rented: 'Các căn đã thuê', broker_cap: 'Đủ 3 căn cho yêu cầu này', request_full: 'Yêu cầu đã đủ căn', no_slot: 'Chưa giữ chỗ', slot_expired: 'Hết giờ giữ chỗ', stale: 'Có căn quá cũ', no_eligible: 'Không có căn hợp lệ' };
    function refusalHtml() {
      if (!refusal) return '';
      return '<div class="tn-banner tn-banner--warn v3-gap" role="alert">' + I.alert(20) + '<div class="tn-banner__t"><b>' + esc(T(REFUSAL_TITLE[refusal.kind] || 'Chưa gửi được')) + '</b>' + esc(refusal.text) + '</div></div>';
    }
    function picked() { return Object.keys(sel).filter(function (k) { return sel[k]; }); }
    function changed() {
      var p = picked();
      if (p.length !== Object.keys(sent).length) return true;
      return p.some(function (k) { return !sent[k]; });
    }
    function confirmHtml() {
      var chosen = items.filter(function (l) { return sel[l.id]; });
      return '<div class="tn-card tn-av v3-gap" data-confirm role="group" aria-label="' + esc(T('Xác nhận căn còn trống')) + '"><b>' + esc(T('Căn còn trống không ạ?')) + '</b>' +
        '<div class="tn-hint">' + esc(T('Xác nhận từng căn trước khi gửi. Căn chọn Đã thuê sẽ chuyển sang Đã thuê và không gửi.')) + '</div>' +
        chosen.map(function (l) {
          var price = UI.fmtPrice(l.price_vnd), name = UI.titleText(l.title_plain) || titleOf(l);
          return '<div class="tn-av__row"><div class="tn-av__t"><span class="tn-av__n">' + esc(name) + '</span>' + (price ? '<span class="tn-hint">' + esc(price + T('/tháng')) + '</span>' : '') + '</div>' +
            '<div class="tn-av__b"><button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-av="' + esc(l.id) + '" data-ans="available" aria-pressed="' + (avail[l.id] === 'available' ? 'true' : 'false') + '">' + esc(T('Còn trống')) + '</button>' +
            '<button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-av="' + esc(l.id) + '" data-ans="rented" aria-pressed="' + (avail[l.id] === 'rented' ? 'true' : 'false') + '">' + esc(T('Đã thuê')) + '</button></div></div>';
        }).join('') + '<button type="button" class="tn-btn tn-btn--soft" data-av-back>' + esc(T('Quay lại chọn căn')) + '</button></div>';
    }
    function paintConfirm() {
      var box = body.querySelector('[data-confirm-box]');
      if (box) box.innerHTML = confirming ? confirmHtml() : '';
      App.refreshChrome();
    }
    function allAnswered() {
      var p = picked();
      return p.length > 0 && p.every(function (k) { return avail[k] === 'available' || avail[k] === 'rented'; });
    }
    /* SOFTREQ: khối «Khách cần thêm» cho từng căn đang chọn; không chặn nút gửi. */
    function srHtml() {
      return items.filter(function (l) { return sel[l.id] && l.softreq; }).map(function (l) { return U3.softreqBlock(l.id, UI.titleText(l.title_plain) || titleOf(l), l.softreq); }).join('');
    }
    function paintSr() { var box = body.querySelector('[data-sr-box]'); if (box) box.innerHTML = U3.fix(srHtml()); }
    function paintSel() {
      paintSr();
      if (confirming) { confirming = false; avail = {}; paintConfirm(); }
      Array.prototype.forEach.call(body.querySelectorAll('[data-pick]'), function (b) {
        var on = !!sel[b.getAttribute('data-pick')];
        b.setAttribute('aria-pressed', on ? 'true' : 'false');
        var row = b.closest('.v3-ml'); if (row) row.classList.toggle('is-on', on);
        var dot = b.querySelector('i'); if (dot) dot.innerHTML = on ? I.check(14) : '';
      });
      var sc = body.querySelector('[data-selcount]');
      if (sc) sc.textContent = picked().length;
      App.refreshChrome();
    }
    function submit() {
      var ids = picked();
      if (sending || !ids.length || blocked) return;
      if (isX2 && !confirming) { confirming = true; avail = {}; PF.haptic.tap(); paintConfirm(); return; }
      if (isX2 && !allAnswered()) return;
      sending = true; lastErr = '';
      App.refreshChrome();
      var ans = {}; if (isX2) ids.forEach(function (k) { ans[k] = avail[k]; });
      API.submitPropose(id, ids, key, isX2 ? ans : null).then(function (r) {
        sending = false; refusal = null; confirming = false; avail = {};
        key = API.newKey();
        PF.haptic.success();
        var rn = r && r.rented_ids ? r.rented_ids.length : 0;
        UI.toast(TN('Đã gửi {n} căn đề xuất', r && r.submitted_count != null ? r.submitted_count : ids.length) + (rn ? T('; {n} căn đã chuyển Đã thuê', { n: rn }) : ''));
        handle.reload();
      }, function (e) {
        sending = false;
        if (isX2 && e.data && e.data.kind === 'all_rented') { confirming = false; avail = {}; }
        PF.haptic.error();
        var d = e.data || {};
        lastErr = UI.errorText(e);
        refusal = e.status > 0 && e.status !== 401 ? { kind: d.kind || d.error || '', text: lastErr } : null;
        if (e.status === 403 || e.status === 410 || e.status === 404) handle.reload();   // chỗ giữ / hạn đã đổi: tải lại để thấy đúng
        else {
          var er = body.querySelector('[data-err]'); if (er) { er.hidden = false; er.textContent = lastErr; }
          var rf = body.querySelector('[data-refusal]'); if (rf) { rf.innerHTML = refusalHtml(); try { rf.scrollIntoView({ block: 'center', behavior: 'smooth' }); } catch (x) { /* bỏ qua */ } }
          UI.toast(lastErr); App.refreshChrome();
        }
      });
    }

    handle = UI.load(body, function () { return API.propose(id); }, function (d) {
      var rq = d.request || {}, rr = rq.requirements || {}, now = Date.now() / 1000;
      var urg = rq.urgency === 'urgent', pills = '';
      maxN = Number(d.max_listings) || 5;
      isX2 = !!d.x2; confirming = false; avail = {};
      items = (d.listings || []).slice(0, 30);
      sent = {}; sel = {};
      (d.already_submitted || []).forEach(function (x) { sent[x] = true; });
      items.forEach(function (l) { if (sent[l.id]) sel[l.id] = true; });
      if (!Object.keys(sent).length) (d.preselect_ids || []).forEach(function (x) { sel[x] = true; });
      /* Không tự dựng luật chặn ở giao diện: máy chủ quyết và trả câu từ chối riêng, hiện nguyên văn ở khung refusal khi gửi. */
      var cd = Number(d.propose_cooldown_until) || 0, minsLeft = d.has_slot && !d.slot_expired && d.slot_minutes_left != null ? Number(d.slot_minutes_left) : null;
      blocked = '';
      if (urg) pills += UI.pill(T('Gấp'), 'urgent', 'alert');
      if (rq.open === false) pills += UI.pill(T('Yêu cầu đã đóng'), 'urgent');
      if (d.slot_expired) pills += UI.pill(T('Hết giờ giữ chỗ'), 'urgent', 'clock');
      else if (minsLeft !== null) pills += UI.pill(T('Còn {n} phút giữ chỗ', { n: minsLeft }), minsLeft <= 10 ? 'urgent' : 'soon', 'clock');
      if (d.has_slot && !d.slot_expired) pills += UI.pill(T('Đang giữ chỗ'), 'open', 'check');
      else if (!d.has_slot && !d.hold_on_submit && !d.x2 && rq.open !== false) pills += UI.pill(T('Chưa giữ chỗ'), 'rented');
      if (d.x2 && d.x2_info && rq.open !== false) pills += UI.pill(T('Còn {n} ngày', { n: Number(d.x2_info.days_left) }), Number(d.x2_info.days_left) <= 1 ? 'soon' : 'open', 'clock');
      if (cd > now) pills += UI.pill(T('Tạm khoá đến {date}', { date: UI.dayShort(cd) }), 'urgent', 'lock');
      var tags = needTags(rr), nSent = Object.keys(sent).length, ls = d.listings || [];
      ctx.setTitle('TrueNest');
      var h = '<div class="tn-card tn-id"><div class="tn-id__top">' + UI.tile('link', urg ? 'red' : 'blue', 44, 24) + '<div class="tn-id__t">' +
        '<div class="tn-id__pills">' + pills + '</div></div></div>' + (tags.length ? tagsHtml(tags) : '') +
        '<div class="tn-id__stats"><div><b class="tn-num">' + ls.length + '</b><span>' + esc(T('căn khớp')) + '</span></div><div><b class="tn-num" data-selcount>' + picked().length + '</b><span>' + esc(T('đã chọn')) + '</span></div>' +
        (d.x2 && d.x2_info ? '<div><b class="tn-num">' + Number(d.x2_info.proposed_total) + '/' + Number(d.x2_info.cap) + '</b><span>' + esc(T('căn đã đề xuất')) + '</span></div>' : minsLeft !== null ? '<div><b class="tn-num">' + minsLeft + '</b><span>' + esc(T('phút giữ chỗ')) + '</span></div>' : '<div><b class="tn-num">' + maxN + '</b><span>' + esc(T('tối đa chọn')) + '</span></div>') + '</div></div>';
      h += '<div data-refusal>' + refusalHtml() + '</div>';
      if (d.x2) h += '<div class="tn-card v3-gap">' + UI.note('lock', T('Người đăng thấy ảnh, giá, thông số của căn và địa chỉ tới tên đường. Tên và số điện thoại chỉ hiện khi người đăng xác nhận căn này.')) + '</div>';
      if (d.priority && d.priority.text_vi) h += UI.msg('clock', '', esc(UI.sv(d.priority.text_vi)), '', 'status')   /* 08/12: icon 'info' khong ton tai trong ui2 -> man ket o 'Dang tai' khi co luot uu tien */;
      if (nSent) h += '<div class="tn-card v3-gap" role="status">' + UI.note('check', TN('Đã gửi {n} căn đề xuất cho yêu cầu này. Đổi lựa chọn rồi gửi lại sẽ thay danh sách đã gửi.', nSent)) + '</div>';
      if (d.can_release) h += '<button type="button" class="tn-btn tn-btn--danger tn-btn--wide v3-gap" data-release>' + esc(T('Nhả chỗ đã giữ')) + '</button>';
      if (!ls.length) {
        h += UI.emptyState('building', UI.addressText('__ADDRESS__ chưa có căn nào khớp'), T('Thêm căn mới phù hợp yêu cầu này, rồi quay lại để đề xuất.'),
          '<a class="tn-btn" href="' + U3.href('/listings/new') + '" data-go="/listings/new">' + esc(T('Thêm căn mới')) + '</a>');
      } else {
        h += '<div class="v3-count"><span><b>' + esc(TN('{n} căn khớp', ls.length)) + '</b></span><span class="tn-hint">' + esc(TN('Chọn tối đa {n} căn', maxN)) + '</span></div>';
        h += '<div class="tn-rows v3-grp" data-cards>' + items.map(function (l) { return pickRow(l, !!sel[l.id], !!sent[l.id]); }).join('') + '</div>';
        if (ls.length > 30) h += '<div class="tn-fnote">' + esc(T('Hiện 30 căn khớp nhất trong {n} căn.', { n: ls.length })) + '</div>';
        h += '<div class="tn-fnote is-bad" data-err role="alert"' + (lastErr ? '' : ' hidden') + '>' + esc(lastErr) + '</div><div data-sr-box>' + srHtml() + '</div><div data-confirm-box></div>';
      }
      /* ADMINBROKERS lượt 3: cùng nút với tin «có khách mới» trong bot; máy chủ quyết ai được bấm (can_decline). */
      if (d.declined) h += '<div class="tn-card v3-gap" role="status" data-declined>' + UI.note('check', UI.addressText('Đã ghi: __ADDRESS__ không có căn hợp khách này. Lần này không tính là bỏ lỡ khách.')) + '</div>';
      else if (d.can_decline) h += '<button type="button" class="tn-btn tn-btn--soft tn-btn--wide v3-gap" data-decline>' + esc(T('Không có căn hợp')) + '</button>';
      var fs = d.failed_summary || {}, hard = Object.keys(fs).filter(function (k) { return CRIT[k]; }).map(critLabel);
      var notes = [];
      if (hard.length) notes.push(T('Đã ẩn các căn không khớp tiêu chí cứng: {list}.', { list: hard.join(', ') }));
      var off = fs.status && Number(fs.status.failed);
      if (off > 0) notes.push(TN('{n} căn không còn trống bị ẩn.', off));
      if (Number(d.stale_count) > 0) notes.push(TN('{n} căn quá cũ (trên 60 ngày) bị ẩn.', Number(d.stale_count)));
      if (notes.length) h += '<div class="tn-fnote">' + esc(notes.join(' ')) + '</div>';
      return U3.fix(h);
    }, { what: 'đề xuất căn', notFound: 'xbroker', skeleton: pickSkeleton(),
      /* GET /api/propose có thể từ chối ngay; không dựng form rồi mới để người dùng bị từ chối lần nữa. */
      errorHtml: function (e) {
        var d = (e && e.data) || {}, kind = d.kind || d.error || '';
        if (e.status === 410 || e.status === 403) {
          return U3.fix(UI.msg('alert', T(REFUSAL_TITLE[kind] || 'Chưa thể đề xuất căn'), esc(UI.errorText(e)), '', 'alert'));
        }
        return U3.fix(UI.errorState(e, 'đề xuất căn', 'xbroker'));
      },
      onData: function () { App.refreshChrome(); }, onError: function () { items = []; sel = {}; App.refreshChrome(); } });

    U3.bindSoftreq(body, function (lid, key, ans) {      // giữ bản sao trong bộ nhớ khớp với máy chủ
      items.forEach(function (l) { if (String(l.id) === String(lid) && l.softreq) l.softreq.keys.forEach(function (k) { if (k.key === key) k.answer = ans; }); });
    });
    body.addEventListener('click', function (e) {
      var av = e.target.closest('[data-av]');
      if (av) { PF.haptic.select(); avail[av.getAttribute('data-av')] = av.getAttribute('data-ans'); paintConfirm(); return; }
      if (e.target.closest('[data-av-back]')) { confirming = false; avail = {}; paintConfirm(); return; }
      var p = e.target.closest('[data-pick]');
      if (p) {
        var k = p.getAttribute('data-pick');
        if (!sel[k] && picked().length >= maxN) { PF.haptic.error(); UI.toast(TN('Chỉ chọn tối đa {n} căn', maxN)); return; }
        PF.haptic.select(); sel[k] = !sel[k]; key = API.newKey(); paintSel(); return;
      }
      var dec = e.target.closest('[data-decline]');
      if (dec) {
        if (declining) return;
        declining = true; dec.disabled = true; PF.haptic.tap();
        API.declineLead(id).then(function (r) {
          declining = false; PF.haptic.success(); UI.toast(UI.sv(r.text_vi || '') || TK('Đã ghi', 'Đã ghi nhận')); handle.reload();
        }, function (er) { declining = false; dec.disabled = false; PF.haptic.error(); UI.toast(UI.errorText(er)); });
        return;
      }
      var button = e.target.closest('[data-release]');
      if (!button || releasing) return;
      PF.haptic.tap();
      PF.confirm(T('Nhả chỗ đã giữ cho môi giới khác?'), function (ok) {
        if (!ok || releasing) return;
        releasing = true;
        button.disabled = true;
        API.releasePropose(id).then(function (r) {
          releasing = false;
          if (r.released) { PF.haptic.success(); UI.toast(T('Đã nhả chỗ đã giữ')); }
          else { PF.haptic.error(); UI.toast(T('Chỗ này không nhả được nữa')); }
          handle.reload();
        }, function (er) {
          releasing = false;
          button.disabled = false;
          PF.haptic.error();
          UI.toast(UI.errorText(er));
        });
      });
    });
    return {
      buttons: function () {
        var n = picked().length;
        if (blocked || !items.length || !n) return {};
        if (isX2 && confirming) return { main: { text: T('Gửi đề xuất'), onClick: submit, disabled: sending || !allAnswered(), loading: sending } };
        var same = !changed();   /* chưa đổi so với lần đã gửi: nút tắt và ghi rõ 'Đã gửi' */
        return { main: { text: same ? TN('Đã gửi {n} căn', n) : TN('Gửi {n} căn đề xuất', n), onClick: submit, disabled: sending || same, loading: sending } };
      }
    };
  });
})();
