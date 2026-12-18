/* TrueNest v2 - các màn xem thêm (chủ yếu CHỈ ĐỌC), dựng bằng bộ thành phần tn-* (ui2.js). Mỗi màn có đủ bốn trạng thái qua UI.load:
 * đang tải (khung xương cùng bố cục) / rỗng / lỗi mạng (có Thử lại) / hết phiên 401 (không có Thử lại).
 *   /clients/:id/matches     Căn hợp với khách   GET /api/client/<id>/matches   (+ POST /api/share khi bấm Gửi)
 *   /listings/:id/post       Bài đăng            GET /api/post/<id>?lang=, POST /api/post/<id>/generate, PUT /api/post/<id>
 *   /profile/notifications   Cài đặt thông báo   GET + PUT /api/notify/prefs
 *   /profile/upgrade         Nâng cấp gói        GET /api/premium/status (plans, pending.tier_requested) + POST /api/premium/request
 *   /xbroker/:id             Đề xuất căn         GET /api/propose/<request_id>  (chỉ xem)
 * Hình dạng dữ liệu lấy từ mã máy chủ (webapp/api.py, webapp/api_clients_deals.py), không từ đặc tả.
 */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, I = UI.ICON, esc = UI.esc;
  if (typeof document !== 'undefined') document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('[data-client-none]');
    if (!b) return;
    if (b.getAttribute('data-send-busy') === '1') { e.stopImmediatePropagation(); return; }
    b.setAttribute('data-send-busy', '1');
  }, true);

  function clean(s) { return (!s || s === '—' || s === '-') ? '' : String(s).replace(/^—\s*/, ''); }
  function bedLabel(n) {
    if (n === null || n === undefined || n === '') return '';
    if (String(n).toLowerCase() === 'studio') return 'Studio';
    return Number(n) === 0 ? 'Studio' : n + 'PN';
  }
  function n0(v) { var n = Number(v); return isFinite(n) ? n : 0; }
  function gap(inner) { return '<div style="margin-top:14px">' + inner + '</div>'; }
  function titleOf(l) { return clean(l.title) || [clean(l.bedroom_label), l.district].filter(Boolean).join(' ') || 'Căn chưa có tiêu đề'; }
  function facts(l) {
    var bits = [clean(l.bedroom_label), l.bathrooms ? l.bathrooms + 'WC' : '', l.area_m2 ? l.area_m2 + ' m²' : ''].filter(Boolean);
    return bits.join(' · ');
  }
  function copyText(text, okMsg) {
    var nav = window.navigator;
    if (nav.clipboard && nav.clipboard.writeText) {
      nav.clipboard.writeText(text).then(function () { PF.haptic.success(); UI.toast(okMsg); }, function () { PF.haptic.error(); UI.toast('Không sao chép được'); });
    } else { UI.toast('Thiết bị không hỗ trợ sao chép tự động'); }
  }
  /* Độ mới của tin: nhãn theo bộ màu trạng thái (không dùng emoji tròn của API). */
  var FRESH_KEY = { 'Mới': 'open', 'Cần cập nhật': 'soon', 'Cũ': 'soon', 'Rất cũ': 'soon', 'Quá cũ': 'urgent' };
  function freshPill(l) {
    if (!l.freshness_label) return '';
    var age = Number(l.age_days);
    return UI.pill(l.freshness_label, FRESH_KEY[l.freshness_label] || 'soon') +
      (isFinite(age) && l.age_days !== null ? '<span class="tn-hint">' + (age < 1 ? 'hôm nay' : Math.floor(age) + ' ngày trước') + '</span>' : '');
  }
  function matchRow(l) {
    var sc = Number(l.match_score);
    if (!isFinite(sc) || l.freshness_label === 'Quá cũ') return '<div class="tn-pk__m">' + freshPill(l) + '</div>';
    var pct = Math.max(0, Math.min(100, Math.round(sc)));
    return '<div class="tn-pk__m"><b class="tn-num">Khớp ' + pct + '</b>' + UI.meter(pct, 'Điểm khớp') + freshPill(l) + '</div>';
  }
  /** Thẻ căn gọn dùng cho Căn hợp với khách và Đề xuất căn. sel: null = không chọn được. */
  function pickCard(l, sel, extra) {
    var price = UI.fmtPrice(l.price_vnd), href = '/listings/' + encodeURIComponent(l.id), f = facts(l), plain = l.title_plain || titleOf(l);
    var h = '<article class="tn-card tn-pk" data-id="' + esc(l.id) + '">';
    if (sel) h += '<button type="button" class="tn-pk__ring" data-pick="' + esc(l.id) + '" aria-pressed="' + (sel[l.id] ? 'true' : 'false') + '" aria-label="Chọn ' + esc(plain) + '"><i>' + I.check(14) + '</i></button>';
    h += '<a class="tn-pk__main' + (sel ? '' : ' tn-pk__main--pad') + '" href="/v2' + href + '" data-go="' + href + '">' + UI.listingPhoto(l, 'tn-ph', UI.listingStatus(l), true) +   // không in nhãn trạng thái trên ảnh: độ mới đã có nhãn của máy chủ ở dưới
      
      '<span class="tn-pk__b">' + (price ? '<span class="tn-price">' + esc(price) + ' <small>/tháng</small></span>' : '<span class="tn-price tn-price--none">Chưa có giá</span>') +
      '<span class="tn-pk__t">' + esc(plain) + '</span>' +
      (l.title_hint ? '<span class="tn-pk__d">' + esc(l.title_hint) + '</span>' : '') +
      (f || l.district ? '<span class="tn-pk__f">' + (l.district ? I.pin(12) : '') + esc([f, l.district].filter(Boolean).join(' · ')) + '</span>' : '') +
      matchRow(l) + (extra || '') + '</span></a></article>';
    return h;
  }
  var PTYPE = { apartment: 'Căn hộ', studio: 'Studio', house: 'Nhà phố', villa: 'Biệt thự', room: 'Phòng trọ' };
  function needTags(c) {
    var chips = [];
    var bedrooms = Array.isArray(c.accepted_bedrooms) ? c.accepted_bedrooms : [];
    var labels = Array.isArray(c.bedroom_choice_labels) ? c.bedroom_choice_labels : [];
    if (bedrooms.length) bedrooms.forEach(function (b, i) {
      var label = labels[i] || bedLabel(b); if (label) chips.push(label);
    });
    if (!bedrooms.length) { var b = bedLabel(c.bedrooms); if (b) chips.push(b); }
    if (!bedrooms.length && labels.length) labels.forEach(function (label) { if (label) chips.push(label); });
    var lo = Number(c.budget_min) || 0, hi = Number(c.budget_max) || 0;
    if (lo && hi) chips.push(UI.fmtPrice(lo).replace('tr', '') + ' – ' + UI.fmtPrice(hi) + '/tháng');
    else if (hi) chips.push((c.budget_approx ? 'khoảng ' : '≤ ') + UI.fmtPrice(hi) + '/tháng');
    else if (lo) chips.push('≥ ' + UI.fmtPrice(lo) + '/tháng');
    if (c.district) chips.push(c.district);
    if (c.ward) chips.push(c.ward);
    (Array.isArray(c.accepted_areas) ? c.accepted_areas : []).forEach(function (area) {
      if (area && typeof area === 'object') {
        if (area.ward) chips.push(area.ward);
        else if (area.district) chips.push(area.district);
      } else if (area) chips.push(area);
    });
    (Array.isArray(c.excluded_areas) ? c.excluded_areas : []).forEach(function (area) {
      var label = area && typeof area === 'object' ? (area.ward || area.district) : area;
      if (label) chips.push('Trừ ' + label);
    });
    if (c.property_type) chips.push(PTYPE[c.property_type] || c.property_type);
    return chips;
  }
  function tagsHtml(chips) { return '<div class="tn-id__tags">' + chips.map(function (x, i) { return '<span class="tn-tg' + (i === 0 ? ' tn-tg--hl' : '') + '">' + esc(x) + '</span>'; }).join('') + '</div>'; }
  var CRIT = { bedrooms: 'số phòng ngủ', budget: 'ngân sách', district: 'khu vực', property_type: 'loại nhà' };
  function pickSkeleton() {
    var one = '<div class="tn-card tn-pk"><div class="tn-pk__main tn-pk__main--pad">' + UI.sb('88px', 88, 'border-radius:10px;flex:none') + '<span class="tn-pk__b">' + UI.sb('45%', 20) + UI.sb('80%', 14) + UI.sb('60%', 12) + UI.sb('70%', 12) + '</span></div></div>';
    return one + one + one;
  }

  /* =====================================================================
   * Căn hợp với khách
   * ===================================================================== */
  App.route('/send/clients', 'Chọn khách', function (ctx) {
    var ids = String((ctx.query || {}).ids || '').split(',').filter(Boolean);
    if (!ids.length) {
      ctx.el.innerHTML = UI.tnPage('Chọn khách', UI.emptyState('building', 'Chưa chọn căn nào', 'Chọn căn trước khi gửi cho khách.',
        '<a class="tn-btn tn-btn--soft" href="/v2/listings" data-go="/listings">Mở danh sách căn</a>'));
      return { buttons: function () { return {}; } };
    }
    ctx.el.innerHTML = UI.tnPage('Chọn khách', '<div data-send-body></div>');
    var box = ctx.el.querySelector('[data-send-body]');
    UI.load(box, function () { return API.sendClients(); }, function (d) {
      var none = '<div class="tn-rows">' + UI.row({ icon: 'send', label: 'Gửi không chọn khách', btn: 'data-client-none' }) + '</div>';
      if (!(d.clients || []).length) return none + UI.emptyState('users', 'Chưa có khách nào', 'Thêm khách để gửi căn kèm lời nhắn riêng cho từng người.',
        '<a class="tn-btn tn-btn--soft" href="/v2/clients/new" data-go="/clients/new">' + I.userPlus(16) + 'Thêm khách</a>');
      /* Khách đang mở lên đầu; khách đã huỷ dồn một nhóm cuối, câu báo của máy chủ hiện một lần ở đầu nhóm (không lặp mỗi dòng). */
      function clientRow(c) { return '<button type="button" class="tn-cr" data-client="' + esc(c.id) + '" aria-disabled="' + (!c.selectable) + '">' + UI.avatar(c.name || 'Khách', 40) + '<span class="tn-cr__b"><span class="tn-ln tn-ln1"><span>' + esc(c.name || 'Khách') + '</span></span></span>' + I.chevron(16) + '</button>'; }
      var all = d.clients || [], live = all.filter(function (c) { return c.selectable !== false; }), gone = all.filter(function (c) { return c.selectable === false; });
      var why = ''; gone.forEach(function (c) { if (!why && c.reason_vi) why = c.reason_vi; });
      return none + (live.length ? '<div class="tn-grp">' + live.map(clientRow).join('') + '</div>' : '') +
        (gone.length ? '<div data-cancelled-group>' + UI.sec('Khách đã hủy (' + gone.length + ')') + (why ? '<p class="tn-hint">' + esc(why) + '</p>' : '') + '<div class="tn-grp">' + gone.map(clientRow).join('') + '</div></div>' : '');
    }, { what: 'khách', skeleton: UI.skWrap(UI.skRows(4)) });
    var noneKey = API.newKey();
    function releaseNone() { var nb = ctx.el.querySelector('[data-client-none]'); if (nb) nb.removeAttribute('data-send-busy'); }
    ctx.el.addEventListener('click', function (e) { var row = e.target.closest('[data-client]'); if (row) { if (row.getAttribute('aria-disabled') === 'true') return; App.go('/send/review', { ids: ids.join(','), client: row.getAttribute('data-client') }); return; } if (e.target.closest('[data-client-none]')) API.createShare({ listing_ids: ids, lang: 'vi', template: 'greet' }, noneKey).then(function (r) { releaseNone(); var text = r.message || ''; if (!PF.openTelegramShare('', text)) { PF.copyText(text); UI.toast('Đã sao chép tin nhắn'); } PF.haptic.success(); }, function (er) { releaseNone(); noneKey = API.newKey(); if (UI.isTier(er)) { UI.sheet('Cần nâng cấp gói', function (body, sh) { body.innerHTML = UI.tierPrompt(er); body.addEventListener('click', function (ev) { if (ev.target.closest('[data-go]')) sh.close(); }); }); return; } UI.toast(UI.errorText(er)); }); });
    return { buttons: function () { return {}; } };
  });

  App.route('/send/review', 'Xem lại', function (ctx) {
    var ids = String((ctx.query || {}).ids || '').split(',').filter(Boolean), cid = (ctx.query || {}).client || '', lang = null, template = 'greet', busy = false, token = null, message = '';
    if (!ids.length || !cid) {
      ctx.el.innerHTML = UI.tnPage('Xem lại', UI.emptyState('building', 'Chưa chọn căn nào', 'Chọn căn trước khi gửi cho khách.',
        '<a class="tn-btn tn-btn--soft" href="/v2/listings" data-go="/listings">Mở danh sách căn</a>'));
      return { buttons: function () { return {}; } };
    }
    ctx.el.innerHTML = UI.tnPage('Xem lại', '<div data-review-body role="status" aria-label="Đang tải">Đang tải</div>'); var body = ctx.el.querySelector('[data-review-body]');
    var edited = false, key = API.newKey(), loaded = false;
    function paint(d) {
      loaded = true;
      lang = d.lang || lang || 'vi';
      message = d.text || '';
      var textLimit = Number(d.text_limit) || 1000;
      var nativeNames = {vi:'Tiếng Việt', en:'English', ko:'한국어', zh:'中文', ru:'Русский'};
      var names = {}; (d.listings || []).forEach(function (row) { names[String(row.id)] = row.title || row.id; });
      body.className = 'tn-review';
      body.innerHTML = '<div class="tn-review-list">' + ids.map(function (id) { return '<div data-review="' + esc(id) + '"><span>' + esc(names[String(id)] || id) + '</span>' + (ids.length > 1 ? '<button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-remove="' + esc(id) + '">Bỏ</button>' : '') + '</div>'; }).join('') + '</div>' +
        '<div class="tn-review-chips">' + (d.templates || []).map(function (x) { return '<button type="button" class="tn-chip" data-template="' + esc(x.key) + '" aria-pressed="' + (x.key === template ? 'true' : 'false') + '">' + esc(x.label) + '</button>'; }).join('') + '</div>' +
        '<div class="tn-review-chips">' + ['vi','en','ko','zh','ru'].map(function (x) { return '<button type="button" class="tn-chip" data-lang="' + x + '" aria-pressed="' + (x === lang ? 'true' : 'false') + '">' + esc(nativeNames[x]) + '</button>'; }).join('') + '</div>' +
        '<div><div class="tn-fr"><label class="tn-fr__lb" for="tn-review-message">Nội dung</label><textarea id="tn-review-message" data-message maxlength="' + textLimit + '">' + esc(message) + '</textarea></div><div class="tn-hint tn-review-counter" data-counter>' + message.length + '/' + textLimit + '</div></div>' +
        (d.reminder ? UI.note('alert', d.reminder) : '<div class="tn-hint">Link xem ảnh và chi tiết sẽ tự gắn vào tin khi gửi.</div>') + '<div class="tn-hint" data-result role="status"></div>';
      var ta = body.querySelector('[data-message]');
      function grow() { ta.style.height = 'auto'; ta.style.height = Math.max(160, ta.scrollHeight) + 'px'; }
      grow();
      ta.addEventListener('input', function () { edited = true; message = ta.value; body.querySelector('[data-counter]').textContent = message.length + '/' + textLimit; grow(); });
      App.refreshChrome();
    }
    function load() { return API.sendPreview({ listing_ids: ids, client_id: cid, lang: lang, template: template }).then(paint); }
    function change(fn) { if (edited && !PF.confirm('Bỏ nội dung đã sửa?', function (ok) { if (ok) { edited = false; fn(); } })) return; edited = false; fn(); }
    function submit(copy) {
      if (busy) return;
      busy = true;
      var edit = body.querySelector('textarea[data-message]'); if (edit) message = edit.value;
      var p = { listing_ids: ids, client_id: cid, lang: lang, template: template, text: message };
      if (token) p.session_token = token;
      var prepared = !copy && PF.canSharePrepared && PF.canSharePrepared();
      var call = prepared ? API.prepareShare(p, key) : API.createShare(p, key);
      function fallback() { return API.createShare(p, key); }
      function sent(r) {
        busy = false; key = API.newKey();
        var result = body.querySelector('[data-result]'); if (result) result.textContent = 'Đã gửi ' + ids.length + ' căn cho ' + (r.client_name || 'khách');
        PF.haptic.success(); App.refreshChrome();
      }
      function done(r) {
        token = r.token || token; message = r.message || message;
        if (r.avail_removed) ids = ids.filter(function (x) { return r.avail_removed.indexOf(x) < 0; });
        if (prepared && r.id && PF.sharePrepared(r.id, function (ok) {
          if (!ok) { busy = false; key = API.newKey(); UI.toast('Chưa gửi'); return; }
          API.confirmPreparedShare(r.token, API.newKey()).then(function (confirmed) {
            sent({ client_name: confirmed.client_name || r.client_name });
          }, failed);
        })) {
          UI.toast('Chọn cuộc trò chuyện để gửi');
          return;
        }
        busy = false; key = API.newKey();
        if (copy) PF.copyText(message);
        else if (!PF.openTelegramShare(r.url || '', message)) { PF.copyText(r.url || message); UI.toast('Đã sao chép liên kết'); }
        if (r.notice) UI.toast(r.notice);
        sent(r);
      }
      function failed(e) {
        busy = false;
        var dropped = e && e.data && e.data.listing_ids;
        if (Array.isArray(dropped) && dropped.length) { ids = ids.filter(function (id) { return dropped.indexOf(id) < 0; }); if (ids.length) load(); else App.go('/listings'); }
        if (UI.isTier(e)) { UI.sheet('Cần nâng cấp gói', function (body, sh) { body.innerHTML = UI.tierPrompt(e); body.addEventListener('click', function (ev) { if (ev.target.closest('[data-go]')) sh.close(); }); }); return; }
        UI.toast(UI.errorText(e)); App.refreshChrome();
        if (e && e.code === 'all_rented') App.go('/listings');
      }
      call.then(done, function (e) { if (prepared && !(e && (e.code === 'avail_cancelled' || e.code === 'all_rented'))) fallback().then(done, failed); else failed(e); });
    }
    body.addEventListener('click', function (e) { var rem = e.target.closest('[data-remove]'); if (rem && ids.length > 1) { ids = ids.filter(function (x) { return x !== rem.getAttribute('data-remove'); }); load(); } else if (e.target.closest('[data-lang]')) { var l = e.target.closest('[data-lang]').getAttribute('data-lang'); change(function () { lang = l; load(); }); } else if (e.target.closest('[data-template]')) { var t = e.target.closest('[data-template]').getAttribute('data-template'); change(function () { template = t; load(); }); } else if (e.target.closest('[data-copy]')) submit(true); });
    UI.load(body, load, function (d) { paint(d); return body.innerHTML; }, { what: 'tin nhắn', skeleton: UI.skWrap(UI.skCard(80)) });
    return { buttons: function () { if (!loaded) return {}; return { main: { text: 'Gửi cho khách', disabled: busy || !ids.length, loading: busy, onClick: function () { submit(false); } }, secondary: { text: 'Sao chép nội dung', disabled: busy || !ids.length, onClick: function () { submit(true); } } }; } };
  });

  App.route('/clients/:id/matches', 'Căn phù hợp với khách', function (ctx) {
    var id = ctx.params.id, sel = {}, items = [], suggestedIds = [], clientName = '', includeStale = false, sending = false, handle = null, closed = false, inventoryPath = false, sendKey = API.newKey(), xpostKey = API.newKey(), xpostBusy = false;
    ctx.el.innerHTML = UI.tnPage('Căn phù hợp với khách', '<div data-senderr style="padding-top:12px"></div><div data-body></div>');
    var body = ctx.el.querySelector('[data-body]');

    function nSel() { return Object.keys(sel).filter(function (k) { return sel[k]; }).length; }
    function paintSel() {
      sendKey = API.newKey(); showSendErr(null);   // lựa chọn đổi = lần gửi mới, mã mới; lời từ chối cũ không còn đúng
      Array.prototype.forEach.call(body.querySelectorAll('[data-pick]'), function (b) {
        var on = !!sel[b.getAttribute('data-pick')];
        b.setAttribute('aria-pressed', on ? 'true' : 'false');
        b.classList.toggle('tn-sel--on', on);
        var dot = b.querySelector('i'); if (dot) dot.innerHTML = on ? I.check(14) : '';
      });
      var all = body.querySelector('[data-all]');
      if (all) { var matching = inventoryPath ? items.filter(function (l) { return l.matched === true; }) : items; all.textContent = matching.length && matching.every(function (l) { return sel[l.id]; }) ? 'Bỏ chọn tất cả' : 'Chọn tất cả'; }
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
      return;
    }
    /* Lời từ chối gửi là của máy chủ (db/send_rules: quá số căn cho một lần gửi, khách đã huỷ, tin không gửi được; tier_required): hiện nguyên văn, không tự đặt luật. */
    function showSendErr(e) {
      var box = ctx.el.querySelector('[data-senderr]'); if (!box) return;
      if (!e) { box.innerHTML = ''; return; }
      if (UI.isTier(e)) { box.innerHTML = '<div class="tn-card" role="alert" style="margin-bottom:10px">' + UI.tierPrompt(e) + '</div>'; return; }
    }

    function render(d) {
      var c = d.client || {};
      clientName = c.name || '';
      closed = !!d.closed;
      items = d.items || [];
      /* Lựa chọn đã tick giữ nguyên khi bật/tắt "Hiện cả căn cũ"; chỉ bỏ căn không còn trong danh sách. */
      var keptSel = {}; items.forEach(function (l) { if (sel[l.id]) keptSel[l.id] = true; }); sel = keptSel;
      var limit = 100, total = typeof d.total === 'number' ? d.total : null;
      var top = 0; items.forEach(function (l) { var s = Number(l.match_score); if (isFinite(s) && s > top) top = s; });
      var sendInventory = Object.prototype.hasOwnProperty.call(d, 'empty_state');
      inventoryPath = sendInventory;
      var matchedItems = sendInventory ? items.filter(function (l) { return l.matched === true; }) : items;
      var unmatchedItems = sendInventory ? items.filter(function (l) { return l.matched !== true; }) : [];
      var hasMatch = matchedItems.length > 0;
      var tags = needTags(c), clientPath = '/clients/' + String(id);
      var h = '<div class="tn-grp"><a class="tn-cr tn-who" href="/v2' + clientPath + '" data-go="' + clientPath + '">' + UI.avatar(c.name || 'Khách', 52) + '<span class="tn-cr__b"><span class="tn-ln tn-ln1"><span>' + esc(c.name || 'Khách') + '</span></span><span class="tn-ln tn-ln2"><span>' + esc(tags.join(' · ')) + '</span></span></span>' + I.chevron(16) + '</a></div>';
      if (sendInventory) h += UI.staleToggle(includeStale, d.stale_count);
      if (!items.length || (sendInventory && !hasMatch)) {
        /* XBROKER2: máy chủ chỉ trả d.xbroker khi khách không có căn khớp; đã có yêu cầu mở thì hiện "Đang tìm" thay nút. */
        var xb = d.xbroker || null, xbHtml = '';
        if (xb) xbHtml = xb.open_request_id
          ? '<a class="tn-btn tn-btn--soft tn-btn--wide" data-xb-open href="/v2/xbroker/board/' + encodeURIComponent(xb.open_request_id) + '" data-go="/xbroker/board/' + encodeURIComponent(xb.open_request_id) + '">' + I.check(16) + 'Đang tìm liên môi giới · Xem đề xuất</a>'
          : '<button type="button" class="tn-btn tn-btn--wide" data-xpost>' + I.send(16) + 'Đăng tìm liên môi giới</button>';
        var xbHint = xb && !xb.open_request_id ? '<p class="tn-hint">Chỉ hiển thị nhu cầu, không công khai tên và số điện thoại của khách.</p>' : '';
        h += UI.emptyState('building', d.empty_title || 'Chưa có căn khớp', d.empty_state === 'no_match' ? 'Thử nới tiêu chí hoặc xem danh mục cho thuê còn trống.' : '',
          d.empty_state === 'no_match' ? '<div class="tn-list">' + xbHtml + '<a class="tn-btn tn-btn--soft" title="Sửa nhu cầu" href="/v2/clients/' + encodeURIComponent(id) + '/edit" data-go="/clients/' + encodeURIComponent(id) + '/edit">Nới tiêu chí</a><a class="tn-btn tn-btn--soft" href="/v2/listings" data-go="/listings">Xem tất cả căn còn trống</a></div>' + xbHint : (xbHtml ? '<div class="tn-list">' + xbHtml + '</div>' + xbHint : ''));
      }
      if (items.length) {
        var count = matchedItems.length + ' căn hợp';
        if (closed) h += '<div class="tn-banner tn-banner--warn" role="status">' + I.alert(20) + '<div class="tn-banner__t"><b>Khách này đã hủy</b>Mở lại khách ở trang khách để gửi căn.</div></div>';
        if (hasMatch) h += UI.sec(count, closed ? '' : ((d.suggested_ids || []).length ? '<button type="button" class="tn-tb" data-best>Chọn 3 căn hợp nhất</button>' : '') + '<span data-selwrap hidden>Đã chọn <span data-selcount>0</span></span>');
        function rowOptions(l) {
          var notes = [l.fit_note, l.pet_note, l.over_budget_note].filter(Boolean);
          var warning = [l.warning_label].concat(notes).filter(Boolean);
          var left = warning.length ? '<span class="tn-lack">' + I.alert(14) + esc(warning.join(' · ')) + '</span>' : l.sent_label_vi ? '<span class="tn-sent">' + I.check(14) + esc(l.sent_label_vi) + '</span>' : esc(l.title_hint || l.district || '');
          left += (left && l.stale ? ' ' : '') + UI.staleBadge(l);
          var score = Number(l.match_score);
          var safePhoto = typeof l.photo === 'string' && (/^https?:\/\//.test(l.photo) || l.photo.charAt(0) === '/') ? [{ web_url: l.photo }] : [];
          var copy = Object.assign({}, l, { photos: safePhoto, bedroom_label: bedLabel(l.bedrooms) });
          return { listing: copy, opts: { pick: closed ? undefined : !!sel[l.id], noStatus: true, title: l.title_plain || titleOf(l), left3: left, right3: isFinite(score) ? '<span class="tn-score">Hợp ' + Math.round(score) + '</span>' : '' } };
        }
        if (hasMatch) h += '<div class="tn-grp" data-cards>' + matchedItems.map(function (l) {
          var x = rowOptions(l), card = UI.listingRow(x.listing, x.opts);
          return suggestedIds.indexOf(String(l.id)) >= 0 ? card.replace('data-pick="' + esc(l.id) + '"', 'data-pick="' + esc(l.id) + '" data-suggested="true"') : card;
        }).join('') + '</div>';
        if (unmatchedItems.length) h += UI.sec('Tất cả căn còn trống (' + unmatchedItems.length + ')') + '<div class="tn-grp" data-cards>' + unmatchedItems.map(function (l) {
          var x = rowOptions(l), card = UI.listingRow(x.listing, x.opts);
          return suggestedIds.indexOf(String(l.id)) >= 0 ? card.replace('data-pick="' + esc(l.id) + '"', 'data-pick="' + esc(l.id) + '" data-suggested="true"') : card;
        }).join('') + '</div>';
        if (!closed && !nSel()) h += '<p class="tn-hint" data-pick-hint>Chạm ô tròn để chọn nhiều căn, gửi chung một tin.</p>';
      }
      /* Số căn bị ẩn do máy chủ đếm (db.matching): bản nháp / chờ bổ sung, quá 60 ngày chưa xác nhận, giá thấp hơn hẳn ngân sách tối thiểu. */
      var nDraft = n0(d.hidden_draft_count), nStale = n0(d.hidden_stale_count), nFloor = n0(d.hidden_budget_floor_count);
      var notes = [];
      if (d.reason) h += '<div class="tn-card tn-banner tn-banner--warn" role="status">' + esc(d.reason) + '</div>';
      if (nDraft > 0) notes.push(nDraft + ' căn chưa hoàn tất (nháp hoặc chờ bổ sung) bị ẩn.');
      if (nStale > 0) notes.push(nStale + ' căn quá cũ (trên 60 ngày chưa xác nhận) đang bị ẩn.');
      if (nFloor > 0) notes.push(nFloor + ' căn có giá thấp hơn hẳn ngân sách tối thiểu của khách bị ẩn.');
      if (notes.length) h += '<div class="tn-card" style="margin-top:10px">' + UI.note('alert', notes.join(' ')) + '</div>';
      return h;
    }
    body.addEventListener('click', function (e) {
      var xp = e.target.closest('[data-xpost]');
      if (xp) {
        if (xpostBusy) return;
        xpostBusy = true; xp.disabled = true; PF.haptic.tap();
        API.postXbroker(id, xpostKey).then(function () {
          xpostBusy = false; PF.haptic.success(); UI.toast('Đã đăng tìm liên môi giới'); handle.reload();
        }, function (er) {
          xpostBusy = false; xpostKey = API.newKey(); xp.disabled = false; PF.haptic.error();
          if (UI.isTier(er)) { UI.sheet('Cần nâng cấp gói', function (b, sh) { b.innerHTML = UI.tierPrompt(er); b.addEventListener('click', function (ev) { if (ev.target.closest('[data-go]')) sh.close(); }); }); return; }
          UI.toast(UI.errorText(er));
        });
        return;
      }
      if (e.target.closest('[data-best]')) {
        PF.haptic.tap(); suggestedIds.forEach(function (k) { sel[k] = true; }); paintSel(); return;
      }
      var p = e.target.closest('[data-pick]');
      if (p) { var k = p.getAttribute('data-pick'); PF.haptic.select(); sel[k] = !sel[k]; paintSel(); return; }
      if (e.target.closest('[data-all]')) {
        PF.haptic.select();
        var matching = inventoryPath ? items.filter(function (l) { return l.matched === true; }) : items;
        var every = matching.length && matching.every(function (l) { return sel[l.id]; });
        matching.forEach(function (l) { sel[l.id] = !every; });
        paintSel(); return;
      }
      var st = e.target.closest('[data-stale]');
      if (st) { PF.haptic.select(); includeStale = st.getAttribute('data-stale') === '1'; handle.reload(); }
    });
    /* Khách đã huỷ: máy chủ trả closed ở chi tiết khách (không ở /matches), nên đọc thêm để ẩn nút Gửi. Lỗi đọc thêm thì coi như chưa huỷ. */
    handle = UI.load(body, function () {
      return (API.sendListings ? API.sendListings(id, includeStale) : API.clientMatches(id, includeStale)).then(function (d) {
        d.client = d.client || { id: id, name: clientName };
        if (typeof d.total !== 'number') d.total = (d.items || []).filter(function (l) { return l.matched === true; }).length || (d.items || []).length;
        d.closed = !!d.closed;
        d.suggested_ids = d.suggested_ids || [];
        suggestedIds = d.suggested_ids.map(String);
        return d;
      });
    }, render,
      { what: 'danh sách căn hợp', notFound: 'clients', skeleton: '<div class="tn-grp">' + UI.skWrap(UI.skRows(1, 'av')) + '</div>' + UI.rowSkeleton(6),
        onData: function () { UI.scheduleListingAmenities(body); App.refreshChrome(); }, onError: function () { items = []; App.refreshChrome(); } });
    return {
      buttons: function () {
        var n = nSel();
        if (!items.length || closed) return {};
        if (!n) return {};
        return { main: { text: 'Gửi ' + n + ' căn' + (clientName ? ' cho ' + clientName : ''), onClick: send, disabled: sending, loading: sending } };
      }
    };
  });

  /* =====================================================================
   * Bài đăng: xem, sao chép, tạo (POST /api/post/<id>/generate) và sửa (PUT /api/post/<id>)
   * ===================================================================== */
  var LANGS = [['vi', 'Tiếng Việt'], ['en', 'English'], ['ko', '한국어'], ['zh', '中文'], ['ru', 'Русский']];
  App.route('/listings/:id/post', 'Bài đăng', function (ctx) {
    var id = ctx.params.id, lang = 'vi', langs = [], text = '', outdated = false, canUseDescription = false, handle = null, busy = false, genErr = null, regenNotice = '', regenNoticeAction = false, genKey = API.newKey(), loadedPost = false;
    ctx.el.innerHTML = UI.tnPage('Bài đăng', '<div data-head style="padding-top:12px"></div><div class="tn-chips tn-chips--wrap noscroll" data-langs role="tablist" aria-label="Ngôn ngữ"></div><div data-body style="margin-top:12px"></div>');
    var headEl = ctx.el.querySelector('[data-head]'), langEl = ctx.el.querySelector('[data-langs]'), body = ctx.el.querySelector('[data-body]');
    headEl.innerHTML = UI.skWrap(UI.skRows(1, 'tile'));
    API.listing(id).then(function (d) {
      var price = UI.fmtPrice(d.price_vnd);
      headEl.innerHTML = UI.rows([UI.row({ to: '/listings/' + encodeURIComponent(id), icon: 'building', label: titleOf(d), sub: [price ? price + '/tháng' : '', d.district].filter(Boolean).join(' · ') })]);
    }, function () { headEl.innerHTML = ''; /* tiêu đề phụ, bỏ qua lỗi */ });

    function paintLangs() {
      langEl.innerHTML = LANGS.map(function (l) {
        var has = langs.indexOf(l[0]) >= 0;
        return UI.chip(l[1], { on: l[0] === lang, hint: has ? '' : 'chưa có', attrs: 'role="tab" data-lang="' + l[0] + '" aria-selected="' + (l[0] === lang) + '" aria-pressed="' + (l[0] === lang) + '"' });
      }).join('');
    }
    paintLangs();
    langEl.addEventListener('click', function (e) {
      var b = e.target.closest('[data-lang]'); if (!b || b.getAttribute('data-lang') === lang) return;
      PF.haptic.select(); lang = b.getAttribute('data-lang'); text = ''; genErr = null; loadedPost = false; genKey = API.newKey(); paintLangs(); App.refreshChrome(); handle.reload();
    });
    function langName() { var f = LANGS.filter(function (l) { return l[0] === lang; })[0]; return f ? f[1] : lang; }

    handle = UI.load(body, function () { return API.post(id, lang); }, function (r) {
      langs = r.langs || [];
      text = r.text || '';
      outdated = r.outdated === true;
      canUseDescription = r.can_use_as_description === true;
      loadedPost = true;
      paintLangs();
      if (!text) {
        /* Lời từ chối của máy chủ (gói Free với ngôn ngữ trả phí, thiếu thông tin...) hiện nguyên văn ngay trong khối này. */
        return genErr ? UI.isTier(genErr) ? UI.tierPrompt(genErr) : UI.msg('alert', 'Chưa tạo được bài ' + langName(), esc(genErrText(genErr)), '', 'alert')
          : UI.emptyState('doc', 'Chưa có bài ' + langName(), 'Bấm Tạo bài đăng để em viết bài từ thông tin căn.');
      }
      var chars = Array.from(text).length, lines = text.split(/\r?\n/).filter(function (x) { return x.trim(); }).length;
      var regenAction = regenNoticeAction ? ' <button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-regen>Tạo lại bài</button>' : '';
      var regenBanner = regenNotice ? '<div class="tn-banner tn-banner--warn tn-banner--post-gap" role="alert">' + I.alert(20) + '<div class="tn-banner__t">' + esc(regenNotice) + regenAction + '</div></div>' : '';
      return regenBanner + (outdated ? '<div class="tn-banner tn-banner--warn tn-banner--post-gap" role="alert">' + I.alert(20) + '<div class="tn-banner__t"><b>Thông tin căn đã đổi</b> <button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-regen>Tạo lại bài</button></div></div>' : '') +
        '<div class="tn-card tn-post" tabindex="0">' + esc(text) + '</div>' +
        (canUseDescription ? '<div style="margin-top:10px"><button type="button" class="tn-btn tn-btn--soft tn-btn--wide" data-use-desc>Dùng làm mô tả căn</button></div>' : '') +
        '<div class="tn-tiles" style="margin-top:10px">' +
        UI.statTile({ icon: 'doc', acc: 'blue', label: 'Ký tự', value: chars, hint: 'cả bài' }) +
        UI.statTile({ icon: 'grid', acc: 'orange', label: 'Dòng', value: lines, hint: 'có nội dung' }) +
        UI.statTile({ icon: 'nodes', acc: 'teal', label: 'Ngôn ngữ', value: langs.length + '/' + LANGS.length, hint: 'đã có bài' }) + '</div>' +
        '<div class="tn-fnote">Bài đăng được soạn từ thông tin căn. Bấm Sửa bài để chỉnh nội dung rồi lưu.</div>';
    }, { what: 'bài đăng', notFound: 'listings', skeleton: UI.skWrap('<div class="tn-card tn-post">' + UI.sb('100%', 14) + UI.sb('90%', 14, 'margin-top:10px') + UI.sb('95%', 14, 'margin-top:10px') + UI.sb('60%', 14, 'margin-top:10px') + UI.sb('100%', 14, 'margin-top:20px') + UI.sb('80%', 14, 'margin-top:10px') + '</div>' + gap(UI.skTiles(3))),
      onData: function () { App.refreshChrome(); }, onError: function () { text = ''; loadedPost = false; langEl.innerHTML = ''; App.refreshChrome(); } });
    /* Tạo bài: POST /api/post/<id>/generate (idempotent: bài đã có thì trả lại bài đó). */
    function generate() {
      if (busy || !loadedPost || text) return;
      busy = true; genErr = null; App.refreshChrome();
      API.generatePost(id, lang, genKey).then(function (r) {
        busy = false; genKey = API.newKey(); PF.haptic.success(); UI.toast('Đã tạo bài ' + langName());
        handle.reload();
      }, function (e) {
        busy = false; PF.haptic.error();
        if (e.status === 401) { handle.reload(); return; }
        genErr = e; text = ''; handle.reload();
      });
    }
    function genErrText(e) {
      return UI.errorText(e);
    }
    function regenerate() {
      if (busy) return;
      function send(confirm) {
        busy = true; App.refreshChrome();
        API.regeneratePost(id, confirm).then(function (r) {
          var issues = (r.skipped || []).concat(r.failed || []);
          busy = false; regenNotice = issues.map(function (item) { return item.error_vi; }).filter(Boolean).join('\n'); regenNoticeAction = false; PF.haptic.success(); handle.reload();
        }, function (e) {
          busy = false; PF.haptic.error();
          if (e.status === 409) {
            PF.confirm((e.data && e.data.error_vi) || 'Bài đăng đã được sửa tay. Tạo lại?', function (yes) {
              if (yes) send(true);
            });
          } else { regenNotice = UI.errorText(e); handle.reload(); }
        });
      }
      send(false);
    }
    function useAsDescription() {
      if (busy) return;
      API.previewPostDescription(id).then(function (r) {
        /* Display-only cut required by Q11; the server preview is authoritative. */
        var preview = Array.from(r.description || '').slice(0, 200).join(''); // display-only
        PF.confirm('Thay toàn bộ mô tả căn hiện tại bằng nội dung sau?\n\n' + preview, function (yes) {
          if (!yes) return;
          busy = true; App.refreshChrome();
          API.usePostAsDescription(id).then(function (r) {
            var sync = r.post_sync || {};
            busy = false; regenNotice = sync.notice_vi || ''; regenNoticeAction = (sync.kept || []).length > 0; PF.haptic.success(); UI.toast('Đã thay mô tả căn'); handle.reload();
          }, function (e) {
            busy = false; PF.haptic.error(); UI.toast(UI.errorText(e)); handle.reload();
          });
        });
      }, function (e) { PF.haptic.error(); UI.toast(UI.errorText(e)); });
    }
    body.addEventListener('click', function (e) {
      if (e.target.closest('[data-regen]')) regenerate();
      if (e.target.closest('[data-use-desc]')) useAsDescription();
    });
    /* Sửa bài: PUT /api/post/<id> { lang, text }. Bài trống / ngôn ngữ trả phí bị từ chối: hiện error_vi của máy chủ trong hộp. */
    function editPost() {
      PF.haptic.tap();
      UI.sheet('Sửa bài ' + langName(), function (box, sh) {
        box.innerHTML = '<div class="field"><label for="p-text">Nội dung bài</label><textarea id="p-text" rows="10"></textarea></div>' +
          '<p class="form-error" role="alert" data-err hidden></p><div class="sheet__actions"><button type="button" class="btn" data-cancel>Hủy</button><button type="button" class="btn btn--primary" data-ok>Lưu bài</button></div>';
        var ta = box.querySelector('#p-text'), err = box.querySelector('[data-err]'), ok = box.querySelector('[data-ok]');
        ta.value = text;
        box.querySelector('[data-cancel]').addEventListener('click', sh.close);
        ok.addEventListener('click', function () {
          ok.disabled = true; err.hidden = true; PF.haptic.tap();
          API.savePost(id, lang, ta.value).then(function (r) {
            PF.haptic.success(); regenNotice = r.notice_vi || ''; regenNoticeAction = (r.kept || []).length > 0; sh.close(); UI.toast('Đã lưu bài'); handle.reload();
          }, function (e) {
            ok.disabled = false; PF.haptic.error();
            var d = e.data || {};
            err.textContent = UI.errorText(e);
            err.hidden = false;
          });
        });
      });
    }
    return {
      buttons: function () {
        if (!loadedPost) return {};
        if (!text) return { main: { text: 'Tạo bài đăng', onClick: generate, disabled: busy, loading: busy } };
        return { main: { text: 'Sửa bài', onClick: editPost }, secondary: { text: 'Sao chép', onClick: function () { copyText(text, 'Đã sao chép'); } } };
      }
    };
  });

  /* =====================================================================
   * Cài đặt thông báo (công tắc lưu ngay: PUT /api/notify/prefs {pref, enabled})
   * ===================================================================== */
  var PREF_UI = {
    notify_match: ['users', 'Khi có khách của broker khác khớp căn của __ADDRESS__', 'blue'],
    notify_quality: ['alert', 'Khi một tin sắp bị trừ điểm vì quá cũ', 'orange'],
    notify_trial: ['tag', 'Nhắc khi sắp hết lượt thử ghép liên môi giới, và khi gói Premium hết hạn', 'purple'],
    notify_booking: ['calendar', 'Nhắc khi khách đặt lịch mà chưa phản hồi', 'green'],
    notify_viewing: ['clock', 'Nhắc lịch xem nhà sắp tới', 'red'],
    notify_digest: ['doc', 'Bản tin tóm tắt sáng, trưa và tối', 'teal'],
    notify_followup: ['bell', 'Nhắc khách và tin cũ cần xử lý', 'blue']
  };
  /* Cài đặt cấp một: các đường dẫn cố định luôn hiện; dòng Quản trị (chỉ admin, theo GET /api/profile) mở /admin. */
  App.route('/settings', 'Cài đặt', function (ctx) {
    ctx.el.innerHTML = UI.tnPage('Cài đặt', UI.sec('Cài đặt') + UI.rows([
      UI.row({ to: '/profile/notifications', icon: 'bell', label: 'Cài đặt thông báo' }),
      UI.row({ to: '/settings/post', icon: 'doc', label: 'Bài đăng hiện gì' }),
      UI.row({ to: '/profile/upgrade', icon: 'tag', label: 'Nâng cấp gói' })
    ]) + '<div data-admin></div>');
    var admin = ctx.el.querySelector('[data-admin]');
    UI.load(admin, function () { return API.profile(); }, function (p) {
      if (!p.is_admin) return '';
      return UI.sec('Quản trị') + UI.rows([UI.row({ to: '/admin', icon: 'settings', label: 'Quản trị' })]);
    }, { what: 'quản trị', skeleton: UI.skWrap(UI.skRows(1, 'tile')), errorHtml: UI.blockError });
    return { buttons: function () { return {}; } };
  });
  App.route('/settings/post', 'Bài đăng hiện gì', function (ctx) {
    ctx.el.innerHTML = UI.tnPage('Bài đăng hiện gì', '<div data-post-settings style="padding-top:12px"></div>');
    var body = ctx.el.querySelector('[data-post-settings]');
    var levels = { district: 'Chỉ quận', ward: 'Quận + phường', street: 'Thêm tên đường', full: 'Đầy đủ' };
    var switches = { show_deposit: 'Cọc và thuê tối thiểu', show_costs: 'Chi phí', show_terms: 'Điều kiện thuê', show_phone: 'Số điện thoại' };
    function paint(s) {
      var tick = UI.ICON.check(14);
      var h = UI.sec('Địa chỉ') + UI.rows(Object.keys(levels).map(function (k) { var on = s.location_level === k; return '<button type="button" class="tn-row" role="radio" aria-checked="' + on + '" data-post-key="location_level" data-post-value="' + k + '"><span class="tn-chk" aria-hidden="true">' + tick + '</span><span class="tn-row__lb">' + levels[k] + '</span></button>'; }));
      h += UI.sec('Hiển thị') + UI.rows(Object.keys(switches).map(function (k) { var on = !!s[k]; return '<button type="button" class="tn-row" role="checkbox" aria-checked="' + on + '" data-post-key="' + k + '" data-post-value="' + (!on) + '"><span class="tn-chk tn-chk--sq" aria-hidden="true">' + tick + '</span><span class="tn-row__lb">' + switches[k] + '</span></button>'; }));
      body.innerHTML = h;
    }
    UI.load(body, function () { return API.postSettings(); }, function (r) { paint(r.settings); return body.innerHTML; }, { what: 'cài đặt bài đăng', skeleton: UI.skWrap(UI.skRows(4, 'tile')), errorHtml: UI.blockError });
    body.addEventListener('click', function (e) {
      var b = e.target.closest('[data-post-key]'); if (!b) return;
      var key = b.getAttribute('data-post-key'), value = b.getAttribute('data-post-value');
      if (key !== 'location_level') value = value === 'true';
      var patch = {}; patch[key] = value;
      API.setPostSettings(patch).then(function (r) {
        PF.haptic.success(); paint(r.settings);
      }, function (err) {
        PF.haptic.error();
        UI.toast(UI.errorText(err));
      });
    });
    return { buttons: function () { return {}; } };
  });
  App.route('/profile/notifications', 'Thông báo', function (ctx) {
    ctx.el.innerHTML = UI.tnPage('Thông báo', '<div data-body style="padding-top:12px"></div>');
    var body = ctx.el.querySelector('[data-body]');
    function paintSummary() {
      var box = body.querySelector('[data-sum]'); if (!box) return;
      var sws = body.querySelectorAll('.switch'), on = 0;
      Array.prototype.forEach.call(sws, function (s) { if (s.getAttribute('aria-checked') === 'true') on++; });
      var off = sws.length - on;
      box.innerHTML = UI.donut({ segs: [{ key: 'open', v: on }, { key: 'rented', v: off }], center: on + '/' + sws.length, centerLabel: 'đang bật', aria: on + ' trên ' + sws.length + ' loại thông báo đang bật' }) +
        UI.legend([{ key: 'open', v: on, label: 'Đang bật' }, { key: 'rented', v: off, label: 'Đã tắt' }]);
    }
    UI.load(body, function () { return API.notifyPrefs(); }, function (d) {
      var prefs = (d.prefs || []).filter(function (p) { return p.key !== 'notify_news'; }); /* notify_news chỉ có ở v3 */
      if (!prefs.length) return '';
      return '<div class="tn-card tn-chart tn-chart--row" data-sum></div>' + UI.sec('Loại thông báo') + UI.rows(prefs.map(function (p) {
        var meta = PREF_UI[p.key] || ['alert', '', 'blue'], name = UI.stripLeadingEmoji(p.label || p.key);
        return UI.row({
          icon: meta[0], label: name, sub: meta[1].replace(/__ADDRESS__/g, UI.address()),
          pill: '<button type="button" class="switch" role="switch" aria-label="' + esc(name) + '" aria-checked="' + (p.enabled ? 'true' : 'false') + '" data-key="' + esc(p.key) + '"><i></i></button>'
        });
      })) + '<p class="tn-fnote" data-msg role="status">Thông báo được gửi qua tin nhắn của bot trên Telegram.</p>';
    }, {
      what: 'cài đặt thông báo', skeleton: UI.skWrap(UI.skCard(40) + gap(UI.skRows(4, 'tile'))), onData: paintSummary,
      empty: UI.emptyState('alert', 'Chưa có cài đặt thông báo', 'Máy chủ chưa trả về loại thông báo nào.')
    });
    var NORMAL = 'Thông báo gửi qua tin nhắn của bot trong Telegram.';
    body.addEventListener('click', function (e) {
      var sw = e.target.closest('.switch'); if (!sw || sw.getAttribute('aria-busy') === 'true') return;
      var msg = body.querySelector('[data-msg]');
      var was = sw.getAttribute('aria-checked') === 'true', now = !was;
      PF.haptic.select();
      sw.setAttribute('aria-checked', String(now)); sw.setAttribute('aria-busy', 'true'); paintSummary();
      if (msg) { msg.textContent = NORMAL; msg.classList.remove('is-bad'); }
      API.setNotifyPref(sw.getAttribute('data-key'), now).then(function () {
        sw.removeAttribute('aria-busy'); PF.haptic.success();
      }, function (er) {
        sw.removeAttribute('aria-busy'); sw.setAttribute('aria-checked', String(was)); paintSummary(); PF.haptic.error();
        if (msg) { msg.textContent = UI.errorText(er); msg.classList.add('is-bad'); }
      });
    });
    return { buttons: function () { return {}; } };
  });

  /* =====================================================================
   * Nâng cấp gói. Thẻ gói lấy nguyên từ plan_cards của máy chủ (price_vnd, benefits_vi, transfer_info).
   * Gửi yêu cầu: POST /api/premium/request { tier } (không idempotent: khoá nút khi đang gửi). Lời từ chối (error_vi) hiện nguyên văn.
   * Yêu cầu đang chờ: pending.tier_requested.
   * ===================================================================== */
  var TIER = { free: 'Miễn phí', premium: 'Premium' };
  var TIER_ACC = { free: 'blue', premium: 'orange' };
  var RANK = { free: 0, premium: 1 };
  var FEATURE = { xbroker_match: 'Liên kết broker: trả lời yêu cầu không giới hạn' };
  function vnd(n) { return String(Math.round(Number(n))).replace(/\B(?=(\d{3})+(?!\d))/g, '.') + ' đ'; }
  App.route('/profile/upgrade', 'Nâng cấp gói', function (ctx) {
    ctx.el.innerHTML = UI.tnPage('Nâng cấp gói', '<div data-body style="padding-top:12px"></div>');
    var body = ctx.el.querySelector('[data-body]'), asking = false, askErr = '', askTier = '', handle = null;
    function askText(e) {
      return UI.errorText(e);
    }
    body.addEventListener('click', function (ev) {
      var trial = ev.target.closest('[data-trial]');
      if (trial && !asking) {
        asking = true; trial.disabled = true; PF.haptic.tap();
        API.startPersonalTrial().then(function () {
          asking = false; PF.haptic.success(); UI.toast('Đã bắt đầu 14 ngày dùng thử Premium.'); handle.reload();
        }, function (e) {
          asking = false; trial.disabled = false; PF.haptic.error(); UI.toast(UI.errorText(e));
        });
        return;
      }
      var b = ev.target.closest('[data-ask]'); if (!b || asking) return;
      var tier = b.getAttribute('data-ask');
      asking = true; askErr = ''; askTier = tier; PF.haptic.tap(); b.disabled = true;
      API.requestPremium(tier).then(function () {
        asking = false; PF.haptic.success(); UI.toast('Đã gửi yêu cầu nâng cấp ' + (TIER[tier] || tier)); handle.reload();
      }, function (e) {
        asking = false; PF.haptic.error(); askErr = askText(e);
        /* pending_exists / not_upgrade: tải lại để thẻ khớp trạng thái thật; lời máy chủ vẫn giữ trong askErr. */
        if (e.status === 409) { handle.reload(); return; }
        b.disabled = false;
        var box = body.querySelector('[data-asknote]'); if (box) { box.hidden = false; box.textContent = askErr; }
      });
    });
    handle = UI.load(body, function () { return API.premiumStatus(); }, function (st) {
      /* PAYSAFE (04/12): 'Gói của tôi' và 'Mã tài khoản: ' chép nguyên văn db/paysafe_text.py R5_TITLE_VI / R1_CODE_VI (test so). */
      var safe = !!st.safe_mode;
      if (safe) {
        if (ctx.setTitle) ctx.setTitle('Gói của tôi');
        var head = ctx.el.querySelector('h1'); if (head) head.textContent = 'Gói của tôi';
      }
      var cur = st.tier || 'free', exp = Number(st.tier_expires_at) || 0, days = exp ? Math.ceil((exp - Date.now() / 1000) / 86400) : 0;
      var h = '<div class="tn-card tn-sum">' + UI.tile('tag', TIER_ACC[cur] || 'blue', 40, 22) + '<div style="flex:1;min-width:0"><div class="tn-hint">Gói hiện tại</div><div class="tn-num tn-sum__v">' + esc(TIER[cur] || cur) + '</div>' +
        (exp && cur !== 'free' ? '<div class="tn-hint">đến ' + esc(UI.fmtDate(exp)) + '</div>' : '') + '</div>' +
        (exp && cur !== 'free' && days > 0 ? UI.pill('Còn ' + days + ' ngày', days <= 7 ? 'soon' : 'open', 'clock') : '') + '</div>';
      var pend = st.pending ? st.pending.tier_requested : '';
      if (st.pending) h += '<div class="tn-card" style="margin-top:10px" role="status">' + UI.note('clock', 'Yêu cầu nâng cấp ' + (TIER[pend] || pend || '') + ' đang chờ duyệt' + (st.pending.created_at ? ' (gửi ' + UI.fmtDate(st.pending.created_at) + ')' : '') + '.') + '</div>';
      if (st.trial_available) h += '<button type="button" class="tn-btn" data-trial style="margin-top:10px">Dùng thử Premium 14 ngày</button>';
      if (askErr) h += '<p class="form-error" role="alert" style="margin-top:10px">' + esc(askErr) + '</p>';
      if (safe) h += '<div class="tn-fnote">Mã tài khoản: ' + esc(st.account_code || '') + '</div>';
      h += UI.sec('Các gói') + '<div class="tn-list">' + (st.plans || []).map(function (pl) {
        var lines = pl.benefits_vi || [], canAsk = !safe && (RANK[pl.tier] || 0) > (RANK[cur] || 0) && !st.pending;
        return '<article class="tn-card tn-plan' + (pl.tier === cur ? ' is-cur' : '') + '"><div class="tn-plan__top">' + UI.tile('tag', TIER_ACC[pl.tier] || 'blue', 36, 20) +
          '<div class="tn-plan__t"><b>' + esc(TIER[pl.tier] || pl.tier) + '</b>' + (pl.tier === cur ? UI.pill('Gói hiện tại', 'open') : pl.tier === pend ? UI.pill('Đang chờ duyệt', 'soon', 'clock') : '') + '</div>' +
          (safe ? '' : pl.price_vnd ? '<span class="tn-price">' + esc(vnd(pl.price_vnd)) + '<small>/tháng</small></span>' : UI.pill('Miễn phí', 'open')) + '</div>' +
          (lines.length ? '<ul class="tn-ticks">' + lines.map(function (x) { return '<li>' + I.check(16) + '<span>' + esc(x) + '</span></li>'; }).join('') + '</ul>' : '') +
          (pl.note_vi && pl.tier === 'premium' ? '<p class="tn-hint" data-plan-note>' + esc(pl.note_vi) + '</p>' : '') +
          (pl.price_vnd && pl.transfer_info ? '<div class="tn-plan__bank"><span class="tn-hint">Chuyển khoản</span><div class="tn-plan__bt">' + esc(pl.transfer_info) + '</div></div>' : '') +
          (canAsk ? '<button type="button" class="tn-btn" data-ask="' + esc(pl.tier) + '">Gửi yêu cầu nâng cấp ' + esc(TIER[pl.tier] || pl.tier) + '</button>' : '') +
          '</article>';
      }).join('') + '</div><p class="form-error" role="alert" data-asknote hidden></p>';
      var tr = Object.keys(st.trials || {}).filter(function (f) { return FEATURE[f]; });
      if (tr.length) {
        h += UI.sec(`Lượt thử của ${UI.address()}`) + UI.rows(tr.map(function (f) {
          var t = st.trials[f], unl = t.remaining === -1;
          var label = FEATURE[f].replace(' không giới hạn', '').replace(': trả lời yêu cầu', '');
          return UI.row({ icon: 'link', label: label,
            pill: UI.pill(unl ? 'Không giới hạn' : 'còn ' + t.remaining + '/' + t.limit + ' lượt', unl || t.remaining > 1 ? 'open' : t.remaining === 1 ? 'soon' : 'urgent') });
        }));
      }
      if (!safe) h += '<div class="tn-fnote">Yêu cầu nâng cấp được admin duyệt thủ công sau khi nhận chuyển khoản.</div>';
      return h;
    }, { what: 'thông tin gói', skeleton: UI.skWrap(UI.skCard(10) + gap(UI.skCard(60)) + gap(UI.skCard(60))) });
    return { buttons: function () { return {}; } };
  });

  /* =====================================================================
   * Đề xuất căn cho một yêu cầu liên broker
   *   GET  /api/propose/<id>                 -> yêu cầu, chỗ giữ, căn của mình đã xếp điểm, đã gửi, hạn chế
   *   POST /api/propose/<id> { listing_ids } -> { ok, submitted_count, submitted_ids }; gửi lại thì ghi đè lần trước
   *   POST /api/propose/<id>/release         -> nhả chỗ đã giữ khi không có căn nào để gửi
   * Luật giữ từ v1: tối đa d.max_listings căn; chọn sẵn các căn đã gửi; bị khoá đến ngày X; hết hạn / chưa giữ chỗ thì không gửi.
   * ===================================================================== */
  App.route('/xbroker/:id', 'TrueNest', function (ctx) {
    var id = ctx.params.id, releasing = false, sending = false, handle = null;
    var sel = {}, sent = {}, items = [], maxN = 5, blocked = '', key = API.newKey(), lastErr = '', refusal = null;
    /* XBROKER2 R2B: yêu cầu liên MG hỏi "Căn còn trống?" từng căn trước MỖI lần gửi (máy chủ bắt buộc: db.xbroker.confirm_available_before_send). */
    var isX2 = false, confirming = false, avail = {};
    ctx.el.innerHTML = UI.tnPage('Đề xuất căn', '<div data-body style="padding-top:12px"></div>');
    var body = ctx.el.querySelector('[data-body]');
    /* Tiêu đề khung từ chối theo loại (kind) máy chủ trả; nội dung là câu error_vi của máy chủ. */
    var REFUSAL_TITLE = { closed: 'Yêu cầu đã đóng', expired: 'Yêu cầu đã đóng', full: 'Đã đủ môi giới', priority_window: 'Đang trong lượt ưu tiên', priority_listing: 'Tin chưa đủ điểm ưu tiên', debt: 'Còn nợ phí sàn', banned: 'Tạm khoá đề xuất', propose_cooldown: 'Tạm khoá đề xuất',
      availability_required: 'Cần xác nhận còn trống', all_rented: 'Các căn đã thuê', broker_cap: 'Đủ 3 căn cho yêu cầu này', request_full: 'Yêu cầu đã đủ căn', no_slot: 'Chưa giữ chỗ', slot_expired: 'Hết giờ giữ chỗ', stale: 'Có căn quá cũ', no_eligible: 'Không có căn hợp lệ' };
    function refusalHtml() {
      if (!refusal) return '';
      return '<div class="tn-banner tn-banner--warn" role="alert" style="margin-top:10px">' + I.alert(20) + '<div class="tn-banner__t"><b>' + esc(REFUSAL_TITLE[refusal.kind] || 'Chưa gửi được') + '</b>' + esc(refusal.text) + '</div></div>';
    }

    function picked() { return Object.keys(sel).filter(function (k) { return sel[k]; }); }
    function changed() {
      var p = picked();
      if (p.length !== Object.keys(sent).length) return true;
      return p.some(function (k) { return !sent[k]; });
    }
    function confirmHtml() {
      var chosen = items.filter(function (l) { return sel[l.id]; });
      return '<div class="tn-card tn-av" data-confirm role="group" aria-label="Xác nhận căn còn trống"><b>Căn còn trống không ạ?</b>' +
        '<div class="tn-hint">Xác nhận từng căn trước khi gửi. Căn chọn Đã thuê sẽ chuyển sang Đã thuê và không gửi.</div>' +
        chosen.map(function (l) {
          var price = UI.fmtPrice(l.price_vnd), name = l.title_plain || titleOf(l);
          return '<div class="tn-av__row"><div class="tn-av__t"><span class="tn-av__n">' + esc(name) + '</span>' + (price ? '<span class="tn-hint">' + esc(price) + '/tháng</span>' : '') + '</div>' +
            '<div class="tn-av__b"><button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-av="' + esc(l.id) + '" data-ans="available" aria-pressed="' + (avail[l.id] === 'available' ? 'true' : 'false') + '">Còn trống</button>' +
            '<button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-av="' + esc(l.id) + '" data-ans="rented" aria-pressed="' + (avail[l.id] === 'rented' ? 'true' : 'false') + '">Đã thuê</button></div></div>';
        }).join('') + '<button type="button" class="tn-btn tn-btn--soft" data-av-back>Quay lại chọn căn</button></div>';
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
    function paintSel() {
      if (confirming) { confirming = false; avail = {}; paintConfirm(); }
      Array.prototype.forEach.call(body.querySelectorAll('[data-pick]'), function (b) {
        b.setAttribute('aria-pressed', sel[b.getAttribute('data-pick')] ? 'true' : 'false');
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
        UI.toast('Đã gửi ' + (r && r.submitted_count != null ? r.submitted_count : ids.length) + ' căn đề xuất' + (rn ? '; ' + rn + ' căn đã chuyển Đã thuê' : ''));
        handle.reload();
      }, function (e) {
        sending = false;
        if (isX2 && e.data && e.data.kind === 'all_rented') { confirming = false; avail = {}; }
        PF.haptic.error();
        var d = e.data || {};
        lastErr = UI.errorText(e);
        refusal = e.status > 0 && e.status !== 401 ? { kind: d.kind || d.error || '', text: lastErr } : null;
        if (e.status === 403 || e.status === 410 || e.status === 404) handle.reload();   // chỗ giữ / hạn đã đổi: tải lại để thấy đúng (khung refusal được vẽ lại)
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
      /* Không tự dựng luật chặn ở giao diện: máy chủ quyết (đóng, hết giờ giữ chỗ, chưa giữ chỗ, khoá, nợ phí, căn quá cũ) và trả câu từ chối riêng,
       * hiện nguyên văn ở khung refusal khi gửi. Ở đây chỉ nêu các sự thật máy chủ trả về dưới dạng nhãn. */
      var cd = Number(d.propose_cooldown_until) || 0, minsLeft = d.has_slot && !d.slot_expired && d.slot_minutes_left != null ? Number(d.slot_minutes_left) : null;
      blocked = '';
      if (urg) pills += UI.pill('Gấp', 'urgent', 'alert');
      if (rq.open === false) pills += UI.pill('Yêu cầu đã đóng', 'urgent');
      if (d.slot_expired) pills += UI.pill('Hết giờ giữ chỗ', 'urgent', 'clock');
      else if (minsLeft !== null) pills += UI.pill('Còn ' + minsLeft + ' phút giữ chỗ', minsLeft <= 10 ? 'urgent' : 'soon', 'clock');
      if (d.has_slot && !d.slot_expired) pills += UI.pill('Đang giữ chỗ', 'open', 'check');
      else if (!d.has_slot && !d.hold_on_submit && !d.x2 && rq.open !== false) pills += UI.pill('Chưa giữ chỗ', 'rented');
      if (d.x2 && d.x2_info && rq.open !== false) pills += UI.pill('Còn ' + Number(d.x2_info.days_left) + ' ngày', Number(d.x2_info.days_left) <= 1 ? 'soon' : 'open', 'clock');
      if (cd > now) pills += UI.pill('Tạm khoá đến ' + UI.fmtDate(cd), 'urgent', 'lock');
      var tags = needTags(rr), nSent = Object.keys(sent).length, ls = d.listings || [];
      ctx.setTitle('TrueNest');
      var h = '<div class="tn-card tn-id"><div class="tn-id__top">' + UI.tile('link', urg ? 'red' : 'blue', 44, 24) + '<div class="tn-id__t">' +
        '<div class="tn-id__pills">' + pills + '</div></div></div>' + (tags.length ? tagsHtml(tags) : '') +
        '<div class="tn-id__stats"><div><b class="tn-num">' + ls.length + '</b><span>căn khớp</span></div><div><b class="tn-num" data-selcount>' + picked().length + '</b><span>đã chọn</span></div>' +
        (d.x2 && d.x2_info ? '<div><b class="tn-num">' + Number(d.x2_info.proposed_total) + '/' + Number(d.x2_info.cap) + '</b><span>căn đã đề xuất</span></div>' : minsLeft !== null ? '<div><b class="tn-num">' + minsLeft + '</b><span>phút giữ chỗ</span></div>' : '<div><b class="tn-num">' + maxN + '</b><span>số căn tối đa</span></div>') + '</div></div>';
      h += '<div data-refusal>' + refusalHtml() + '</div>';
      if (d.x2) h += '<div class="tn-card" style="margin-top:10px">' + UI.note('lock', 'Người đăng thấy ảnh, giá, thông số của căn và địa chỉ tới tên đường. Tên và số điện thoại chỉ hiện khi người đăng xác nhận căn này.') + '</div>';
      if (d.priority && d.priority.text_vi) h += UI.msg('info', '', esc(d.priority.text_vi), '', 'status');
      if (nSent) h += '<div class="tn-card" style="margin-top:10px" role="status">' + UI.note('check', 'Đã gửi ' + nSent + ' căn đề xuất cho yêu cầu này. Đổi lựa chọn rồi gửi lại sẽ thay danh sách đã gửi.') + '</div>';
      if (d.can_release) h += '<button type="button" class="tn-btn tn-btn--danger tn-btn--wide" style="margin-top:10px" data-release>Nhả chỗ đã giữ</button>';
      if (!ls.length) {
        h += UI.emptyState('building', `${UI.address().charAt(0).toUpperCase() + UI.address().slice(1)} chưa có căn nào khớp`, 'Thêm căn mới phù hợp yêu cầu này, rồi quay lại để đề xuất.',
          '<a class="tn-btn" href="/v2/listings/new" data-go="/listings/new">Thêm căn mới</a>');
      } else {
        h += UI.countLine('<b>' + ls.length + ' căn khớp</b>', '<span class="tn-hint">Chọn tối đa ' + maxN + ' căn</span>');
        h += '<div class="tn-list" data-cards>' + items.map(function (l) {
          return pickCard(l, blocked ? null : sel, sent[l.id] ? '<span class="tn-pk__d">' + UI.pill('Đã gửi', 'open', 'check') + '</span>' : '');
        }).join('') + '</div>';
        if (ls.length > 30) h += '<div class="tn-fnote">Hiện 30 căn khớp nhất trong ' + ls.length + ' căn.</div>';
        h += '<div class="tn-fnote is-bad" data-err role="alert"' + (lastErr ? '' : ' hidden') + '>' + esc(lastErr) + '</div><div data-confirm-box></div>';
      }
      var fs = d.failed_summary || {}, hard = Object.keys(fs).filter(function (k) { return CRIT[k]; }).map(function (k) { return CRIT[k]; });
      var notes = [];
      if (hard.length) notes.push('Đã ẩn các căn không khớp tiêu chí cứng: ' + hard.join(', ') + '.');
      var off = fs.status && Number(fs.status.failed);
      if (off > 0) notes.push(off + ' căn không còn trống bị ẩn.');
      if (Number(d.stale_count) > 0) notes.push(d.stale_count + ' căn quá cũ (trên 60 ngày) bị ẩn.');
      if (notes.length) h += '<div class="tn-fnote">' + esc(notes.join(' ')) + '</div>';
      return h;
    }, { what: 'đề xuất căn', notFound: 'xbroker', skeleton: UI.skWrap('<div class="tn-card tn-id"><div class="tn-id__top">' + UI.sb('44px', 44, 'border-radius:10px;flex:none') + '<div style="flex:1">' + UI.sb('70%', 16) + UI.sb('50%', 20, 'margin-top:8px') + '</div></div>' + UI.sb('100%', 40, 'margin-top:12px') + '</div>' + gap('<div class="tn-list">' + pickSkeleton() + '</div>')),
      /* GET /api/propose có thể từ chối ngay; không dựng form rồi mới để người dùng bị từ chối lần nữa. */
      errorHtml: function (e) {
        var d = (e && e.data) || {}, kind = d.kind || d.error || '';
        if (e.status === 410 || e.status === 403) {
          return UI.msg('alert', REFUSAL_TITLE[kind] || 'Chưa thể đề xuất căn', esc(UI.errorText(e)), '', 'alert');
        }
        return UI.errorState(e, 'đề xuất căn', 'xbroker');
      },
      onData: function () { App.refreshChrome(); }, onError: function () { items = []; sel = {}; App.refreshChrome(); } });

    body.addEventListener('click', function (e) {
      var av = e.target.closest('[data-av]');
      if (av) { PF.haptic.select(); avail[av.getAttribute('data-av')] = av.getAttribute('data-ans'); paintConfirm(); return; }
      if (e.target.closest('[data-av-back]')) { confirming = false; avail = {}; paintConfirm(); return; }
      var p = e.target.closest('[data-pick]');
      if (p) {
        var k = p.getAttribute('data-pick');
        if (!sel[k] && picked().length >= maxN) { PF.haptic.error(); UI.toast('Chỉ chọn tối đa ' + maxN + ' căn'); return; }
        PF.haptic.select(); sel[k] = !sel[k]; key = API.newKey(); paintSel(); return;
      }
      var button = e.target.closest('[data-release]');
      if (!button || releasing) return;
      PF.haptic.tap();
      PF.confirm('Nhả chỗ đã giữ cho broker khác?', function (ok) {
        if (!ok || releasing) return;
        releasing = true;
        button.disabled = true;
        API.releasePropose(id).then(function (r) {
          releasing = false;
          if (r.released) { PF.haptic.success(); UI.toast('Đã nhả chỗ đã giữ'); }
          handle.reload();
        }, function (e) {
          releasing = false;
          PF.haptic.error();
          UI.toast(UI.errorText(e));
        });
      });
    });
    return {
      buttons: function () {
        var n = picked().length;
        if (blocked || !items.length || !n) return {};
        if (isX2 && confirming) return { main: { text: 'Gửi đề xuất', onClick: submit, disabled: sending || !allAnswered(), loading: sending } };
        var same = !changed();   /* chưa đổi so với lần đã gửi: nút tắt và ghi rõ 'Đã gửi' */
        return { main: { text: same ? 'Đã gửi ' + n + ' căn' : 'Gửi ' + n + ' căn đề xuất', onClick: submit, disabled: sending || same, loading: sending } };
      }
    };
  });
})();
