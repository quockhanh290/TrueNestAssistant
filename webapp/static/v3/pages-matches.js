/* TrueNest v3 N3: khớp căn và khách.
 *   /clients/:id/matches   Căn hợp với khách (chọn nhiều căn để gửi)
 *   /listings/:id/clients  Khách hợp với căn
 *   /send/clients          Chọn khách để gửi
 * Luật chọn, giới hạn, căn quá cũ, thông báo: chép đúng từ trang v2 cùng tên; chỉ đổi khung sang dòng v3.
 * Dữ liệu chỉ qua TrueNestAPI; liên kết qua TrueNestUI3.href; nút đáy chỉ hiện khi đã chọn ít nhất một căn. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, U3 = window.TrueNestUI3, I = UI.ICON, esc = UI.esc;
  var T = UI.T || function (vi, s) { return s ? String(vi).replace(/\{(\w+)\}/g, function (m, k) { return k in s ? s[k] : m; }) : vi; };
  var TN = UI.TN || function (vi, n, s) { return T(vi, Object.assign({ n: n }, s || {})); }, SV = UI.sv || function (x) { return x; }, reqT = UI.reqText || String, EN_ = UI.lang && UI.lang() === 'en';
  var cleanLabel = UI.cleanLabel, titleOf = UI.listingTitle;

  function n0(v) { var n = Number(v); return isFinite(n) ? n : 0; }
  function bedLabel(n) {
    if (n === null || n === undefined || n === '') return '';
    if (String(n).toLowerCase() === 'studio') return 'Studio';
    return Number(n) === 0 ? 'Studio' : (window.TrueNestUI.bed || String)(n + 'PN');
  }
  function goLink(path, label, cls) { return '<a class="' + (cls || 'tn-btn tn-btn--soft') + '" href="' + U3.href(path) + '" data-go="' + esc(path) + '">' + label + '</a>'; }
  function goUrl(path) { return U3.href(path); }
  function tierSheet(er) {
    UI.sheet(T('Cần nâng cấp gói'), function (b, sh) { b.innerHTML = U3.fix(UI.tierPrompt(er)); b.addEventListener('click', function (ev) { if (ev.target.closest('[data-go]')) sh.close(); }); });
  }

  var PTYPE = { apartment: 'Căn hộ', studio: 'Studio', house: 'Nhà phố', villa: 'Biệt thự', room: 'Phòng trọ' };
  function needTags(c) {
    var chips = [];
    var bedrooms = Array.isArray(c.accepted_bedrooms) ? c.accepted_bedrooms : [];
    var labels = Array.isArray(c.bedroom_choice_labels) ? c.bedroom_choice_labels : [];
    if (bedrooms.length) bedrooms.forEach(function (b, i) { var label = labels[i] ? reqT(labels[i]) : bedLabel(b); if (label) chips.push(label); });
    if (!bedrooms.length) { var b = bedLabel(c.bedrooms); if (b) chips.push(b); }
    if (!bedrooms.length && labels.length) labels.forEach(function (label) { if (label) chips.push(reqT(label)); });
    var lo = Number(c.budget_min) || 0, hi = Number(c.budget_max) || 0;
    if (lo && hi) chips.push(T('{price}/tháng', { price: (EN_ ? UI.fmtPrice(lo).replace(/M$/, '') : UI.fmtPrice(lo).replace('tr', '')) + ' – ' + UI.fmtPrice(hi) }));
    else if (hi) chips.push(c.budget_approx ? T('khoảng {price}/tháng', { price: UI.fmtPrice(hi) }) : '≤ ' + T('{price}/tháng', { price: UI.fmtPrice(hi) }));
    else if (lo) chips.push('≥ ' + T('{price}/tháng', { price: UI.fmtPrice(lo) }));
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
    if (c.property_type) chips.push(T(PTYPE[c.property_type] || c.property_type));
    return chips;
  }

  /* ---------------------------------------------------------------- dòng căn có ô chọn */
  function matchPhoto(l) {
    /* Như dòng căn v3 (pages-listings): ảnh đầu của photos[] (thumbnail rồi web_url); l.photo chỉ là dự phòng. */
    var entries = Array.isArray(l.photos) ? l.photos : [];
    var first = entries.filter(function (x) { return x && (x.thumbnail || x.web_url); })[0] || {};
    var src = first.thumbnail || first.web_url || '';
    if (!src && typeof l.photo === 'string' && l.photo) src = l.photo;
    return '<span class="v3-ml__ph" aria-hidden="true"><span class="v3-ml__ph0">' + I.camera(22) + '</span>' +
      (src ? '<img src="' + esc(src) + '" alt="" loading="lazy" onerror="this.remove()">' : '') + '</span>';
  }
  /* BWFIX3 (Khanh 28/11): cùng kiểu dòng với danh sách căn. Hàng 1 tên căn (U3.listingHead: tòa, không thì đường);
     hàng 2 loại + PN, WC, m²; hàng 3 địa chỉ + nhãn; cột phải giá + điểm khớp. */
  function matchRow(l, on, closed, suggested) {
    var id = String(l.id), price = UI.fmtPrice(l.price_vnd), score = Number(l.match_score);
    var bed = bedLabel(l.bedrooms), plain = l.title_plain || titleOf(l);
    var type = T(PTYPE[l.property_type] || l.property_type || '');
    /* API mới có loại + đường: cố định phần loại/PN, chỉ cho phần đường co dấu ba chấm.
     * Dữ liệu cũ thiếu property_type vẫn giữ đúng tên trước V3REST để caller cũ không đổi. */
    var titleHtml, street = '', head = '';
    if (type) {
      var prefix = [type, bed].filter(Boolean).join(' ');
      street = cleanLabel(l.street);
      head = U3.listingHead(l);   // BWFIX3: tên tòa nếu có, không thì đường
      plain = prefix + (head ? ' · ' + head : '');
      titleHtml = esc(head || prefix);
    } else {
      if (bed) plain = String(plain).replace(/^\s*(?:\d+\s*(?:PN|BR)|Studio)\s*[·\-–,]\s*/i, '') || plain;
      titleHtml = esc(plain);
    }
    /* FITNOTE 10/12: canh bao (do + cham than) tach khoi "Khop" (xanh tot + dau tich); canh bao dung truoc. */
    var warning = [l.warning_label, l.pet_note, l.over_budget_note, l.floor_note].filter(Boolean).map(SV), fitTxt = l.fit_note ? SV(l.fit_note) : '';
    var warnHtml = warning.length ? '<span class="tn-lack">' + I.alert(14) + esc(warning.join(' · ')) + '</span>' : '';
    var fitHtml = fitTxt ? '<span class="tn-fit">' + I.check(14) + esc(fitTxt) + '</span>' : '';
    var fitRow = warnHtml && fitHtml ? '<span class="v3-ml__l3 v3-fit-line" data-fit-line>' + fitHtml + '</span>' : '';
    var sentHtml = l.sent_label_vi ? '<span class="tn-sent">' + I.check(14) + esc(SV(l.sent_label_vi)) + '</span>' : '';
    var oldLabel = warnHtml || fitHtml || sentHtml || esc(SV(l.title_hint || '') || l.district || '');
    oldLabel += (oldLabel && l.stale ? ' ' : '') + UI.staleBadge(l);
    var rowLabel = warnHtml || fitHtml || sentHtml || esc(SV(l.title_hint || ''));
    rowLabel += (rowLabel && l.stale ? ' ' : '') + UI.staleBadge(l);
    /* BWFIX3: dòng 1 của màn này là loại + PN; tên căn (tòa nếu có, không thì đường) đứng đầu hàng 3. */
    var where = type ? [street && street !== head ? street : '', UI.areaLabel(l)].filter(Boolean).join(', ') : '';
    var l3 = where ? '<span class="v3-where" data-where>' + esc(where) + '</span>' + (rowLabel ? '<span class="v3-st3">' + rowLabel + '</span>' : '') : oldLabel;
    var bath = l.bathrooms != null && l.bathrooms !== '' ? '<span class="v3-sp">' + I.bath(13) + esc(UI.lang && UI.lang() === 'en' && UI.bathShort ? UI.bathShort(l.bathrooms) : UI.bath ? UI.bath(l.bathrooms) : l.bathrooms + 'WC') + '</span>' : '';
    var area = l.area_m2 != null && l.area_m2 !== '' ? '<span class="v3-sp v3-ml__area">' + I.area(13) + esc(l.area_m2) + ' m²</span>' : '';
    var l2 = type
      ? [head ? '<span class="v3-sp">' + I.bed(13) + esc(prefix) + '</span>' : '', bath, area].filter(Boolean).join('')
      : [bed ? '<span class="v3-sp">' + I.bed(13) + esc(bed) + '</span>' : '', l.area_m2 ? '<span class="v3-sp">' + I.area(13) + esc(l.area_m2) + ' m²</span>' : ''].filter(Boolean).join('');
    var pick = closed ? '' : '<button type="button" class="v3-ml__pick" data-pick="' + esc(id) + '"' + (suggested ? ' data-suggested="true"' : '') + ' aria-pressed="' + (on ? 'true' : 'false') + '" aria-label="' + esc(EN_ ? plain : 'Chọn ' + plain) + '"><i class="v3-ck" aria-hidden="true">' + (on ? I.check(14) : '') + '</i></button>';
    return '<div class="v3-ml' + (on ? ' is-on' : '') + '" data-id="' + esc(id) + '">' + pick +
      '<a class="v3-ml__go' + (closed ? ' v3-ml__go--pad' : '') + '" href="' + goUrl('/listings/' + encodeURIComponent(id)) + '" data-go="/listings/' + esc(encodeURIComponent(id)) + '">' + matchPhoto(l) +
      '<span class="v3-ml__b"><span class="v3-ml__l1">' + titleHtml + '</span><span class="v3-ml__l2">' + l2 + '</span><span class="v3-ml__l3">' + l3 + '</span>' +
      fitRow + (l.softreq_line ? '<span class="v3-ml__l3 v3-sr-line" data-softreq-line>' + esc(SV(l.softreq_line)) + '</span>' : '') + '</span>' +
      '<span class="v3-ml__side"><span class="v3-ml__pr v3-num' + (price ? '' : ' is-none') + '">' + esc(price || T('Chưa có giá')) + '</span>' +
      (l.matched === true && isFinite(score) ? '<span class="v3-bd">' + esc(T('Hợp {score}', { score: Math.round(score) })) + '</span>' : '') + '</span></a></div>';
  }
  U3.matchRow = matchRow;   // VIEWINGTIME 1b: chi tiết khách dùng đúng dòng căn này cho mục «Căn tương tự»
  function matchSkeleton(n) {
    var one = '<div class="v3-ml v3-ml--sk"><span class="v3-ml__ph tn-skb"></span><span class="v3-ml__b">' + UI.sb('58%', 16) + UI.sb('82%', 12, 'margin-top:4px') + UI.sb('68%', 12, 'margin-top:4px') + '</span></div>', out = '';
    for (var i = 0; i < (n || 4); i++) out += one;
    var head = '<div class="v3-cl v3-cl--sk">' + UI.sb('44px', 44, 'border-radius:50%;flex:none') + '<span class="v3-cl__b">' + UI.sb('50%', 16) + UI.sb('78%', 12, 'margin-top:4px') + '</span></div>';
    return UI.skWrap('<div class="tn-rows v3-grp">' + head + '</div><div class="v3-gap tn-rows v3-grp">' + out + '</div>');
  }

  /* ---------------------------------------------------------------- /clients/:id/matches */
  App.route('/clients/:id/matches', function () { return T('Căn phù hợp với khách'); }, function (ctx) {
    var likeId = String((ctx.query || {}).like || '');   // VIEWINGTIME 1b: khách chưa có nhu cầu -> căn tương tự căn khách đã đặt
    var id = ctx.params.id, sel = {}, items = [], suggestedIds = [], clientName = '', includeStale = false, sending = false, handle = null, closed = false, inventoryPath = false, sendKey = API.newKey(), xpostKey = API.newKey(), xpostBusy = false;
    ctx.el.innerHTML = '<div class="tn-page v3-page"><h1 class="v3-h1">' + esc(T('Căn phù hợp với khách')) + '</h1><div data-senderr></div><div data-body></div></div>';
    var body = ctx.el.querySelector('[data-body]');

    function nSel() { return Object.keys(sel).filter(function (k) { return sel[k]; }).length; }
    function paintSel() {
      sendKey = API.newKey();   // lựa chọn đổi = lần gửi mới, mã mới
      Array.prototype.forEach.call(body.querySelectorAll('[data-pick]'), function (b) {
        var on = !!sel[b.getAttribute('data-pick')];
        b.setAttribute('aria-pressed', on ? 'true' : 'false');
        var row = b.closest('.v3-ml'); if (row) row.classList.toggle('is-on', on);
        var dot = b.querySelector('i'); if (dot) dot.innerHTML = on ? I.check(14) : '';
      });
      var sc = body.querySelector('[data-selcount]');
      if (sc) sc.textContent = nSel();
      var sw = body.querySelector('[data-selwrap]'); if (sw) sw.hidden = !nSel();
      var best = body.querySelector('[data-best]'); if (best) best.hidden = !!nSel();
      var hint = body.querySelector('[data-pick-hint]'); if (hint) hint.hidden = !!nSel();
      App.refreshChrome();
    }
    function send() {
      if (sending) return;
      var ids = Object.keys(sel).filter(function (k) { return sel[k]; });
      if (!ids.length) return;
      App.go('/send/review', { ids: ids.join(','), client: id });
    }

    function render(d) {
      var c = d.client || {};
      clientName = c.name || '';
      closed = !!d.closed;
      items = d.items || [];
      /* Lựa chọn đã tick giữ nguyên khi bật/tắt "Hiện cả căn cũ"; chỉ bỏ căn không còn trong danh sách. */
      var keptSel = {}; items.forEach(function (l) { if (sel[l.id]) keptSel[l.id] = true; }); sel = keptSel;
      var sendInventory = Object.prototype.hasOwnProperty.call(d, 'empty_state');
      inventoryPath = sendInventory;
      var matchedItems = sendInventory ? items.filter(function (l) { return l.matched === true; }) : items;
      var unmatchedItems = sendInventory ? items.filter(function (l) { return l.matched !== true; }) : [];
      var hasMatch = matchedItems.length > 0;
      var tags = needTags(c);
      var h = '<div class="tn-rows v3-grp">' + U3.clientRow({ to: '/clients/' + String(id), name: c.name, l2: tags.join(' · '), side: '<span class="v3-chev">' + I.chevron(16) + '</span>' }) + '</div>';
      if (sendInventory) h += U3.staleToggle(includeStale, d.stale_count);
      var xb = d.xbroker || null, xbHtml = '';
      if (xb) xbHtml = xb.open_request_id
        ? '<a class="tn-btn tn-btn--soft tn-btn--wide" data-xb-open href="' + goUrl('/xbroker/board/' + encodeURIComponent(xb.open_request_id)) + '" data-go="/xbroker/board/' + esc(encodeURIComponent(xb.open_request_id)) + '">' + I.check(16) + esc(T('Đang tìm liên môi giới · Xem đề xuất')) + '</a>'
        : '<button type="button" class="tn-btn ' + (hasMatch ? 'tn-btn--line ' : '') + 'tn-btn--wide" data-xpost>' + I.send(16) + esc(T('Đăng tìm liên môi giới')) + '</button>';
      if (!items.length || (sendInventory && !hasMatch)) {
        var xbHint = xb && !xb.open_request_id ? '<p class="tn-hint">' + esc(T('Chỉ hiện nhu cầu, không lộ tên và số điện thoại khách.')) + '</p>' : '';
        h += UI.emptyState('building', T(d.empty_title || 'Chưa có căn khớp'), d.empty_state === 'no_match' ? T('Thử nới tiêu chí hoặc xem danh mục cho thuê còn trống.') : '',
          d.empty_state === 'no_match' ? '<div class="tn-list">' + xbHtml + goLink('/clients/' + encodeURIComponent(id) + '/edit', esc(T('Nới tiêu chí'))) + goLink('/listings', esc(T('Xem tất cả căn còn trống'))) + '</div>' + xbHint : (xbHtml ? '<div class="tn-list">' + xbHtml + '</div>' + xbHint : ''));
      }
      if (items.length) {
        if (closed) h += '<div class="tn-banner tn-banner--warn" role="status">' + I.alert(20) + '<div class="tn-banner__t"><b>' + esc(T('Khách này đã hủy')) + '</b>' + esc(T('Mở lại khách ở trang khách để gửi căn.')) + '</div></div>';
        if (hasMatch) h += UI.sec(likeId ? T('Căn tương tự căn khách đã đặt') : TN('{n} căn hợp', matchedItems.length), closed ? '' : ((d.suggested_ids || []).length ? '<button type="button" class="tn-tb" data-best>' + esc(T('Chọn 3 căn hợp nhất')) + '</button>' : '') + '<span data-selwrap hidden>' + T('Đã chọn {n}', { n: '<span data-selcount>0</span>' }) + '</span>');
        function rows(list) { return list.map(function (l) { return matchRow(l, !!sel[l.id], closed, suggestedIds.indexOf(String(l.id)) >= 0); }).join(''); }
        if (hasMatch) h += '<div class="tn-rows v3-grp" data-cards>' + rows(matchedItems) + '</div>';
        if (unmatchedItems.length) h += UI.sec(T('Tất cả căn còn trống ({n})', { n: unmatchedItems.length })) + '<div class="tn-rows v3-grp" data-cards>' + rows(unmatchedItems) + '</div>';
        if (hasMatch && xb) h += '<div class="tn-card tn-xb v3-gap">' + xbHtml + '<p class="tn-hint">' + esc(T('Chỉ hiện nhu cầu, không lộ tên và số điện thoại khách.')) + '</p></div>';
        if (!closed && !nSel()) h += '<p class="tn-hint" data-pick-hint>' + esc(T('Chạm ô tròn để chọn nhiều căn, gửi chung một tin.')) + '</p>';
      }
      /* Số căn bị ẩn do máy chủ đếm: bản nháp / chờ bổ sung, quá 60 ngày chưa xác nhận, giá thấp hơn hẳn ngân sách tối thiểu. */
      var nDraft = n0(d.hidden_draft_count), nStale = n0(d.hidden_stale_count), nFloor = n0(d.hidden_budget_floor_count);
      var notes = [];
      if (d.reason) h += '<div class="tn-card tn-banner tn-banner--warn" role="status">' + esc(SV(d.reason)) + '</div>';
      if (nDraft > 0) notes.push(TN('{n} căn chưa hoàn tất (nháp hoặc chờ bổ sung) bị ẩn.', nDraft));
      if (nStale > 0) notes.push(TN('{n} căn quá cũ (trên 60 ngày chưa xác nhận) đang bị ẩn.', nStale));
      if (nFloor > 0) notes.push(TN('{n} căn có giá thấp hơn hẳn ngân sách tối thiểu của khách bị ẩn.', nFloor));
      if (notes.length) h += '<div class="tn-card v3-gap">' + UI.note('alert', notes.join(' ')) + '</div>';
      return h;
    }
    body.addEventListener('click', function (e) {
      var xp = e.target.closest('[data-xpost]');
      if (xp) {
        if (xpostBusy) return;
        xpostBusy = true; xp.disabled = true; PF.haptic.tap();
        API.postXbroker(id, xpostKey).then(function (res) {
          xpostBusy = false; PF.haptic.success(); UI.toast((res && res.no_recipients && res.message_vi && SV(res.message_vi)) || T('Đã đăng tìm liên môi giới')); handle.reload();
        }, function (er) {
          xpostBusy = false; xpostKey = API.newKey(); xp.disabled = false; PF.haptic.error();
          if (UI.isTier(er)) { tierSheet(er); return; }
          UI.toast(UI.errorText(er));
        });
        return;
      }
      if (e.target.closest('[data-best]')) { PF.haptic.tap(); suggestedIds.forEach(function (k) { sel[k] = true; }); paintSel(); return; }
      var p = e.target.closest('[data-pick]');
      if (p) { var k = p.getAttribute('data-pick'); PF.haptic.select(); sel[k] = !sel[k]; paintSel(); return; }
      var st = e.target.closest('[data-stale]');
      if (st) { PF.haptic.select(); includeStale = st.getAttribute('data-stale') === '1'; handle.reload(); }
    });
    /* Khách đã hủy: máy chủ từ chối (client_cancelled). Đây là trạng thái đóng, không phải lỗi mạng: khối trung tính + mở lại khách, không có Thử lại. */
    function cancelledHtml(e) {
      return '<div class="tn-card v3-closed" data-closed role="status"><div class="v3-closed__t">' + I.alert(20) + '<div><b>' + esc(T('Khách này đã hủy')) + '</b>' + esc(UI.errorText(e)) + '</div></div>' +
        '<button type="button" class="tn-btn" data-reopen>' + esc(T('Mở lại khách')) + '</button></div>';
    }
    var reopenKey = API.newKey(), reopening = false;
    body.addEventListener('click', function (e) {
      if (!e.target.closest('[data-reopen]') || reopening) return;
      reopening = true; PF.haptic.tap();
      API.reopenClient(id, reopenKey).then(function () {
        reopening = false; reopenKey = API.newKey(); PF.haptic.success(); UI.toast(T('Đã mở lại khách')); handle.reload();
      }, function (er) {
        reopening = false; PF.haptic.error();
        if (er && er.code === 'not_cancelled') { UI.toast(T('Khách này không ở trạng thái đã hủy.')); handle.reload(); return; }
        UI.toast(UI.errorText(er));
      });
    });
    var loadErr = U3.loadError('danh sách căn hợp', 'clients');
    handle = UI.load(body, function () {
      return (likeId ? API.clientMatches(id, false, likeId) : API.sendListings ? API.sendListings(id, includeStale) : API.clientMatches(id, includeStale)).then(function (d) {
        d.client = d.client || { id: id, name: clientName };
        if (typeof d.total !== 'number') d.total = (d.items || []).filter(function (l) { return l.matched === true; }).length || (d.items || []).length;
        d.closed = !!d.closed;
        d.suggested_ids = d.suggested_ids || [];
        suggestedIds = d.suggested_ids.map(String);
        return d;
      });
    }, render, {
      what: 'danh sách căn hợp', skeleton: matchSkeleton(5), errorHtml: function (e) { return e && e.code === 'client_cancelled' ? cancelledHtml(e) : loadErr(e); },
      onData: function () { UI.scheduleListingAmenities(body); App.refreshChrome(); }, onError: function () { items = []; App.refreshChrome(); }
    });
    return {
      buttons: function () {
        var n = nSel();
        if (!items.length || closed || !n) return {};
        return { main: { text: EN_ ? (clientName ? T('Gửi cho {name}', { name: clientName }) : T('Gửi cho khách')) : 'Gửi ' + n + ' căn' + (clientName ? ' cho ' + clientName : ''), onClick: send, disabled: sending, loading: sending } };
      }
    };
  });

  /* ---------------------------------------------------------------- /listings/:id/clients */
  App.route('/listings/:id/clients', function () { return T('Khách phù hợp với căn'); }, function (ctx) {
    var id = ctx.params.id;
    ctx.el.innerHTML = '<div class="tn-page v3-page"><h1 class="v3-h1">' + esc(T('Khách phù hợp với căn')) + '</h1><div data-body></div></div>';
    UI.load(ctx.el.querySelector('[data-body]'), function () { return API.listingClients(id); }, function (d) {
      var items = d.items || [];
      var l = d.listing || null, head = '';
      if (l) {
        var listingName = U3.listingHead(l) || titleOf(l), specs = [bedLabel(l.bedrooms), l.price_vnd ? UI.fmtPrice(l.price_vnd) : ''].filter(Boolean).join(' · ');
        head = '<a class="v3-lctx" href="' + goUrl('/listings/' + encodeURIComponent(id)) + '" data-go="/listings/' + esc(id) + '">' +
          matchPhoto(l) + '<span><b>' + esc(listingName || T('Căn đang xem')) + '</b>' + (specs ? '<small>' + esc(specs) + '</small>' : '') + '</span><i class="v3-chev">' + I.chevron(16) + '</i></a>';
      }
      if (!items.length) return head + UI.emptyState('users', T('Chưa có khách phù hợp'), T('Căn có giá, diện tích và số phòng ngủ đầy đủ sẽ khớp với nhiều khách hơn.'),
        goLink('/listings/' + encodeURIComponent(id) + '/edit', esc(T('Sửa căn'))));
      return head + UI.sec(T('Khách phù hợp với căn này'), '<span class="tn-sec__n">' + esc(TN('{n} khách', d.count == null ? items.length : d.count)) + '</span>') +
        '<div class="tn-rows v3-grp">' + items.map(function (c) {
          var warns = [c.pet_note_text || c.pet_note, c.over_budget_note, c.floor_note].filter(Boolean).map(SV);
          var l2h = (warns.length ? '<span class="tn-lack">' + I.alert(14) + esc(warns.join(' · ')) + '</span>' : '') + (c.fit_note ? '<span class="tn-fit">' + I.check(14) + esc(SV(c.fit_note)) + '</span>' : '');
          var score = c.match_score != null ? '<span class="v3-bd">' + esc(T('Hợp {score}', { score: c.match_score })) + '</span>' : '';
          return U3.clientRow({
            to: '/clients/' + encodeURIComponent(c.id), name: c.name, l2h: l2h, l3: esc(T(c.status_vi || '')),
            side: (c.urgency === 'urgent' ? UI.pill(T('Gấp'), 'urgent') : '') + score
          });
        }).join('') + '</div>';
    }, { what: 'khách phù hợp', skeleton: U3.clientSkeleton(3), errorHtml: U3.loadError('khách phù hợp', 'listings') });
    return { buttons: function () { return {}; } };
  });

  /* ---------------------------------------------------------------- /send/clients */
  App.route('/send/clients', function () { return T('Chọn khách'); }, function (ctx) {
    var ids = String((ctx.query || {}).ids || '').split(',').filter(Boolean);
    if (!ids.length) {
      ctx.el.innerHTML = U3.page(T('Chọn khách'), UI.emptyState('building', T('Chưa chọn căn nào'), T('Chọn căn trước khi gửi cho khách.'), goLink('/listings', esc(T('Mở danh sách căn')))));
      return { buttons: function () { return {}; } };
    }
    ctx.el.innerHTML = U3.page(T('Chọn khách'), '<div data-send-body></div>');
    var box = ctx.el.querySelector('[data-send-body]');
    var NATIVE = U3.sendLangs, LANG_KEY = U3.sendLangKey;
    function savedLang() { return U3.savedSendLang(); }
    var noneLang = savedLang();
    function langChips() { return U3.langChips(noneLang); }
    function paintLangs() { var row = box.querySelector('[data-none-langs]'); if (row) row.innerHTML = langChips(); }
    PF.prefLoad([LANG_KEY], function () { noneLang = savedLang(); paintLangs(); });
    UI.load(box, function () { return API.sendClients(ids); }, function (d) {
      var byId = {}; (d.listings || []).forEach(function (l) { byId[String(l.id)] = l; });
      var chosen = ids.map(function (id) { return byId[String(id)]; }).filter(Boolean);
      var listingHead = chosen.length ? '<div class="v3-sendctx"><b>' + esc(T('Căn sẽ gửi')) + '</b><span>' + chosen.map(function (l) { return esc(U3.listingHead(l) || l.title || l.id); }).join(' · ') + '</span></div>' : '';
      /* COPYLINK2 07/12 (Khanh): chọn ngôn ngữ trang trước khi tạo link gửi không chọn khách; cùng hàng chip của /send/review, nhớ lựa chọn cuối. */
      var none = UI.sec(T('Ngôn ngữ')) + '<div class="v3-snd-chips" data-none-langs>' + langChips() + '</div>' +
        '<div class="tn-rows v3-gap">' + U3.row({ icon: 'send', label: T('Gửi không chọn khách'), btn: 'data-client-none' }) + '</div>';
      if (!(d.clients || []).length) return listingHead + none + UI.emptyState('users', T('Chưa có khách nào'), T('Thêm khách để gửi căn kèm lời nhắn riêng cho từng người.'),
        goLink('/clients/new', I.userPlus(16) + esc(T('Thêm khách'))));
      function clientRow(c) {
        return U3.clientRow({ name: c.name, l2: reqT(c.req_summary || ''), attrs: 'data-client="' + esc(c.id) + '" aria-disabled="' + (!c.selectable) + '"', side: '<span class="v3-chev">' + I.chevron(16) + '</span>' });
      }
      /* Khách đang mở lên đầu; khách đã hủy dồn một nhóm cuối, câu báo của máy chủ hiện một lần ở đầu nhóm. */
      var all = d.clients || [], live = all.filter(function (c) { return c.selectable !== false; }), gone = all.filter(function (c) { return c.selectable === false; });
      var why = ''; gone.forEach(function (c) { if (!why && c.reason_vi) why = SV(c.reason_vi); });
      return listingHead + none + (live.length ? '<div class="tn-rows v3-grp v3-gap">' + live.map(clientRow).join('') + '</div>' : '') +
        (gone.length ? '<div data-cancelled-group>' + UI.sec(T('Khách đã hủy ({n})', { n: gone.length })) + (why ? '<p class="tn-hint">' + esc(why) + '</p>' : '') + '<div class="tn-rows v3-grp is-gone">' + gone.map(clientRow).join('') + '</div></div>' : '');
    }, { what: 'khách', skeleton: U3.clientSkeleton(4), errorHtml: U3.loadError('khách') });
    var noneKey = API.newKey(), noneBusy = false;
    ctx.el.addEventListener('click', function (e) {
      var row = e.target.closest('[data-client]');
      if (row) {
        if (row.getAttribute('aria-disabled') === 'true') return;
        PF.haptic.select();
        App.go('/send/review', { ids: ids.join(','), client: row.getAttribute('data-client') });
        return;
      }
      var lg = e.target.closest('[data-lang]');
      if (lg && box.contains(lg)) {
        var l = lg.getAttribute('data-lang');
        if (NATIVE[l] && l !== noneLang && !noneBusy) { PF.haptic.select(); noneLang = l; noneKey = API.newKey(); PF.prefSet(LANG_KEY, l); paintLangs(); }
        return;
      }
      if (!e.target.closest('[data-client-none]') || noneBusy) return;
      noneBusy = true; PF.haptic.tap();
      var req = API.createShare({ listing_ids: ids, lang: noneLang, template: 'greet' }, noneKey);
      /* SENDNOCLIENT 07/12: bộ chặn bấm đúp của v2 (pages-more.js, pha capture) gắn data-send-busy lên nút và nuốt mọi lần bấm sau;
       * chỉ handler v2 gỡ cờ. Trang v3 phải tự gỡ khi xong, nếu không nút chết sau lần bấm đầu (Khanh 07/12: «bấm mấy lần ko chạy»). */
      function release() { var nb = box.querySelector('[data-client-none]'); if (nb) nb.removeAttribute('data-send-busy'); }
      function fail(er) {
        release(); noneBusy = false; noneKey = API.newKey();
        if (er && er.code === 'avail_cancelled') return;
        if (er && er.code === 'all_rented') { PF.haptic.error(); UI.toast(UI.errorText(er)); App.go('/listings'); return; }
        if (UI.isTier(er)) { tierSheet(er); return; }
        UI.toast(UI.errorText(er));
      }
      /* COPYLINK2 07/12: không có hộp chọn chat thì chép. Lệnh chép phải mở NGAY trong lúc chạm (PF.copyLater): chép trong .then
       * của POST /api/share thì iOS từ chối. Toast «đã sao chép» chỉ khi chép thật; không chép được thì hiện ô chứa tin để chép tay. */
      if (!PF.canShareText()) {
        PF.copyLater(req.then(function (r) { return r.message || ''; })).then(function (c) {
          release(); noneBusy = false;
          if (c.ok) {
            PF.haptic.success();
            req.then(function (r) { UI.toast(r.avail_text || T('Đã sao chép tin nhắn')); });
            return;
          }
          PF.haptic.error(); U3.copySheet(T('Lời nhắn'), c.text);
        }, fail);
        return;
      }
      req.then(function (r) {
        release(); noneBusy = false;
        /* SENDNOCLIENT 07/12: url rỗng thành ' ' trong t.me/share/url nên Telegram iOS bỏ qua cả lệnh, bấm không thấy gì.
         * Đưa link trang vào tham số url (như /send/review) và báo rõ cho môi giới; không mở được hộp chọn chat thì chép tin. */
        var opened = r.url && PF.openTelegramShare(r.url, r.message || '');
        if (opened) { PF.haptic.success(); UI.toast(r.avail_text || T('Chọn cuộc trò chuyện để gửi')); return; }
        PF.copyLater(r.message || '').then(function (c) {
          if (c.ok) { PF.haptic.success(); UI.toast(r.avail_text || T('Đã sao chép tin nhắn')); return; }
          PF.haptic.error(); U3.copySheet(T('Lời nhắn'), c.text);
        });
      }, fail);
    });
    return { buttons: function () { return {}; } };
  });
})();
