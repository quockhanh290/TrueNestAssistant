/* TrueNest v3 N3: Khách (/clients) và chi tiết khách (/clients/:id).
 * Hành vi và luật nghiệp vụ chép đúng từ trang v2 cùng tên; chỉ đổi khung giao diện sang v3
 * (dòng avatar ba hàng không nút, thẻ nhu cầu mẫu A2 ngân sách đứng đầu, ghi chú khối riêng, nút đáy tự vẽ).
 * Dữ liệu chỉ qua TrueNestAPI; liên kết qua TrueNestUI3.href; màu chỉ qua token. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, T = UI.T || function (x, slots) { return slots ? String(x).replace(/\{(\w+)\}/g, function (m, k) { return k in slots ? slots[k] : m; }) : x; }, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, U3 = window.TrueNestUI3, I = UI.ICON, esc = UI.esc;
  var titleOf = UI.listingTitle;

  function clean(s) { return (!s || s === '—' || s === '-') ? '' : String(s); }
  function n0(v) { var n = Number(v); return isFinite(n) ? n : 0; }
  function clientPill(c) { return window.TrueNestForms.clientPill(c); }
  function goLink(path, label, cls) { return '<a class="' + (cls || 'tn-btn tn-btn--soft') + '" href="' + U3.href(path) + '" data-go="' + esc(path) + '">' + label + '</a>'; }

  /* VIEWINGTIME 1b: nguồn khách. share_booking -> S1; có tiêu chí -> S2; còn lại -> S3 (câu chữ Khanh duyệt 03/12). */
  function sourceText(c) {
    if (c.source === 'share_booking') return clean(c.source_listing_title) ? T('Đặt lịch qua trang giới thiệu căn · {home}', { home: c.source_listing_title }) : T('Đặt lịch qua trang giới thiệu căn');
    return c.needs_requirements ? T('Chưa có nhu cầu') : T('Có nhu cầu riêng');
  }

  /* ---------------------------------------------------------------- /clients */
  function clientListRow(c, nowSec) {
    /* Hàng 3: số điện thoại co lại trước (cắt ...), phần "hẹn xem ngày giờ" giữ nguyên không cắt. */
    var ph = clean(c.phone), vw = Number(c.next_viewing) > nowSec ? 'hẹn xem ' + UI.fmtDateTime(c.next_viewing) : '';
    var l3 = (ph || vw) ? '<span class="v3-cl__l3s">' + (ph ? '<span class="v3-cl__ph">' + esc(ph) + '</span>' : '') +
      (vw ? '<span class="v3-cl__vw" data-viewing>' + (ph ? '<span aria-hidden="true"> · </span>' : '') + esc(vw) + '</span>' : '') + '</span>' : '';
    return U3.clientRow({
      to: '/clients/' + encodeURIComponent(c.id), name: c.name, l2: c.needs_requirements ? sourceText(c) : (clean(c.req_summary) || clean(c.notes)),
      l3: l3,
      side: (c.urgency === 'urgent' ? UI.pill('Gấp', 'urgent') : '') + clientPill(c)
    });
  }

  App.route('/clients', 'Khách', function (ctx) {
    /* Thanh đầu đã mang tên trang; giữ một h1 ẩn cho trình đọc màn hình để không lặp tiêu đề nhìn thấy. */
    ctx.el.innerHTML = '<div class="tn-page v3-page v3-clients"><h1 class="sr-only">Khách</h1>' + UI.sec('Quản lý khách') + U3.rows([
      U3.row({ to: '/deals', icon: 'card', label: 'Giao dịch và hoa hồng' }),
      U3.row({ to: '/tools/templates', icon: 'doc', label: 'Mẫu tin nhắn' }),
      U3.row({ to: '/xbroker', icon: 'link', label: 'Yêu cầu đang tìm' })
    ]) + '<div data-list></div></div>';
    var list = ctx.el.querySelector('[data-list]');
    UI.load(list, function () { return API.clients(); }, function (data) {
      var all = data.clients || [];
      if (!all.length) return '';
      /* "Đang theo dõi" = máy chủ đánh dấu following; khách đã đóng (hủy / đã thuê) xuống nhóm riêng. */
      var cs = all.filter(function (c) { return c.following !== false; });
      var closedCs = all.filter(function (c) { return c.following === false; });
      var nowSec = Date.now() / 1000;
      var urgent = cs.filter(function (c) { return c.urgency === 'urgent'; }).length;
      var booked = cs.filter(function (c) { return Number(c.next_viewing) > nowSec; }).length;
      var h = '<div class="v3-tiles">' +
        U3.tile({ icon: 'users', acc: 'blue', label: 'Khách', value: cs.length, hint: 'đang theo dõi' }) +
        U3.tile({ icon: 'alert', acc: 'red', label: 'Khách gấp', value: urgent, hint: urgent ? 'cần liên hệ sớm' : 'không có khách gấp' }) + '</div>';
      h += '<div class="v3-count" style="flex-wrap:wrap"><span><b>' + cs.length + ' khách</b>' + (booked ? ' · ' + booked + ' có lịch xem' : '') + '</span>' +
        /* V3FIX 27/11: Ghi hoa hồng ngay cạnh Thêm khách -> trang chính › Quản lý khách › Ghi hoa hồng = 2 chạm (luật ≤ 2 chạm). */
        '<span class="v3-count__acts" style="display:flex;gap:8px;flex:none;margin-left:auto;white-space:nowrap">' +
        '<span>' + goLink('/deals/new', I.plus(16) + 'Ghi hoa hồng', 'tn-btn tn-btn--soft tn-btn--sm') + '</span>' +
        '<span>' + goLink('/clients/new', I.plus(16) + 'Thêm khách', 'tn-btn tn-btn--soft tn-btn--sm') + '</span></span></div>';
      h += cs.length ? '<div class="tn-rows v3-grp">' + cs.map(function (c) { return clientListRow(c, nowSec); }).join('') + '</div>'
        : '<div class="tn-card">' + UI.note('users', 'Chưa có khách nào đang theo dõi.') + '</div>';
      if (closedCs.length) h += UI.sec('Đã đóng (hủy / đã thuê)', '<span class="tn-sec__n">' + closedCs.length + '</span>') +
        '<div class="tn-rows v3-grp">' + closedCs.map(function (c) { return clientListRow(c, nowSec); }).join('') + '</div>';
      return h;
    }, {
      what: 'danh sách khách', skeleton: U3.clientSkeleton(6, true), errorHtml: U3.loadError('danh sách khách', 'clients'),
      empty: UI.emptyState('users', 'Chưa có khách nào', 'Thêm khách đầu tiên bằng cách gửi yêu cầu của khách cho bot.', goLink('/clients/new', I.plus(16) + 'Thêm khách', 'tn-btn'))
    });
    return { buttons: function () { return {}; } };
  });

  /* ---------------------------------------------------------------- /clients/:id */
  var PTYPE = { apartment: 'Căn hộ', studio: 'Studio', house: 'Nhà phố', villa: 'Biệt thự', room: 'Phòng trọ' };
  var LANG = { vi: 'Tiếng Việt', en: 'English', ko: '한국어', zh: '中文', ru: 'Русский' };
  var TEXT_NEED = { language: 1, contacts: 1, preferred: 1, excluded: 1 };
  function bedLabel(n) { return n === null || n === undefined || n === '' ? '' : (Number(n) === 0 ? 'Studio' : (window.TrueNestUI.bed || String)(n + 'PN')); }
  function budgetText(c) {
    var lo = n0(c.budget_min), hi = n0(c.budget_max);
    var en = UI.lang && UI.lang() === 'en', unit = en ? '' : ' tr';   /* tiếng Anh đã có 'M' trong số: 35M, không thêm 'tr' */
    function tr(v) { return en ? UI.fmtPrice(v) : UI.fmtPrice(v).replace('tr', ''); }
    if (lo && hi) return tr(lo) + ' – ' + tr(hi) + unit;
    if (hi) return (c.budget_approx ? 'khoảng ' : '≤ ') + tr(hi) + unit;
    if (lo) return '≥ ' + tr(lo) + unit;
    return '';
  }
  function vwStatusPill(v) {
    var state = v.state || v.status;
    var key = state === 'pending' ? 'urgent' : state === 'done' ? 'open' : state === 'cancelled' ? 'rented' : 'soon';
    return UI.pill(v.status_label || v.status_vi || v.status || '', key, state === 'pending' ? 'clock' : '');
  }
  function feedbackLines(v) {
    var map = v.feedback || {}, ids = v.listing_ids || [], titles = (v.listing_titles || []).map(function (t) { return titleOf({ title: t }); }), out = [];
    if (!ids.length && map._all) out.push('Nhận xét chung: ' + map._all);
    ids.forEach(function (id, i) { if (map[id]) out.push((titles[i] || 'Căn đã xem') + ': ' + map[id]); });
    return out.join(' · ');
  }
  function detailSkeleton() {
    var cell = '<div class="v3-need">' + UI.sb('20px', 20, 'border-radius:5px;flex:none') + '<div style="flex:1;min-width:0">' + UI.sb('72%', 15) + UI.sb('58%', 12, 'margin-top:4px') + '</div></div>';
    return UI.skWrap('<div class="tn-card v3-idc"><div class="v3-idc__top">' + UI.sb('56px', 56, 'border-radius:50%;flex:none') + '<div style="flex:1">' + UI.sb('50%', 20) + UI.sb('35%', 14, 'margin-top:8px') + '</div></div>' +
      '<div class="v3-needs">' + [1, 2, 3, 4, 5, 6].map(function () { return cell; }).join('') + '</div></div>' +
      '<div class="v3-gap">' + UI.sb('100%', 64, 'border-radius:20px') + '</div><div class="v3-gap">' + UI.sb('100%', 72, 'border-radius:20px') + '</div>' +
      [1, 2, 3].map(function () { return '<div class="v3-gap">' + UI.sb('100%', 56, 'border-radius:16px') + '</div>'; }).join(''));
  }

  App.route('/clients/:id', 'TrueNest', function (ctx) {
    var id = ctx.params.id;
    var xpostKey = API.newKey(), xpostBusy = false;
    var loaded = false, cname = '', fresh = null, cancelKey = API.newKey(), cancelling = false, closed = false, reopenKey = API.newKey(), reopening = false;
    ctx.el.innerHTML = '<div class="tn-page v3-page v3-detail v3-cd"><h1 class="sr-only">Khách</h1><div data-body></div></div>';
    var body = ctx.el.querySelector('[data-body]');
    UI.bindCalls(body);
    var handle = UI.load(body, function () { if (fresh) { var c0 = fresh; fresh = null; return Promise.resolve(c0); } return API.client(id); }, function (c) {
      var vs = c.viewings || [], dist = clean(c.area_label || c.district);
      cname = c.name || ''; ctx.setTitle('TrueNest');
      closed = c.closed === true || c.status === 'cancelled';   // khách đã hủy không đặt lịch, không ghi deal, không gửi căn
      var sent = Array.isArray(c.sent_listings) ? c.sent_listings.length : 0, seen = Array.isArray(c.viewed_listings) ? c.viewed_listings.length : 0;
      var lang = c.language ? (LANG[c.language] || c.language) : '';
      /* Mẫu A2: ngân sách là ô đầu lưới (khóa data-need), ô nào không có giá trị thì không hiện. */
      var needs = [
        ['budget', 'wallet', 'Ngân sách / tháng', budgetText(c)],
        ['bedrooms', 'bed', 'Phòng ngủ', c.bedroom_label || bedLabel(c.bedrooms)],
        ['property_type', 'building', 'Loại nhà', PTYPE[c.property_type] || clean(c.property_type)],
        ['district', 'pin', 'Khu vực', dist],
        ['move_in', 'calendar', 'Dọn vào', clean(c.move_in_text) || clean(c.move_in_date)],
        ['pets', 'paw', 'Thú cưng', c.pets === true ? 'Có' : c.pets === false ? 'Không' : clean(c.pets)],
        ['lease', 'clock', 'Hợp đồng', c.lease_months ? c.lease_months + ' tháng' : ''],
        ['wants', 'target', 'Cần thêm', (c.wants_labels || []).join(' · ')],
        ['language', 'globe', 'Ngôn ngữ', lang],
        /* CLIENTREAD2 (Khanh 28/11): kênh liên hệ khác và tòa khách muốn / không nhận, mỗi ô rộng cả hàng */
        ['contacts', 'send', 'Liên hệ khác', (c.contacts || []).join(' · ')],
        ['preferred', 'building', 'Tòa ưu tiên', (c.preferred_buildings || []).join(', ')],
        ['excluded', 'close', 'Không nhận', (c.excluded_buildings || []).join(', ')]
      ].filter(function (x) { return x[3]; });
      var h = '<div class="tn-card v3-idc"><div class="v3-idc__top">' + UI.avatar(c.name || 'Khách', 56) + '<div class="v3-idc__t">' +
        '<h1 class="v3-h1">' + esc(c.name || 'Khách') + '</h1><div class="v3-idc__pills">' + clientPill(c) + (c.urgency === 'urgent' ? UI.pill('Gấp', 'urgent', 'alert') : '') + '</div>' +
        '<div class="v3-idc__src" data-source="' + esc(c.source || 'unknown') + '">' + esc(sourceText(c)) + '</div></div></div>';
      h += c.phone
        ? '<div class="v3-idc__tel"><span>' + I.phone(16) + '<span class="v3-num">' + esc(c.phone) + '</span></span><button type="button" class="tn-btn tn-btn--soft" data-call="' + esc(c.phone) + '">' + I.phone(16) + 'Gọi</button></div>'
        : '<div class="v3-idc__tel v3-idc__tel--none">' + I.phone(16) + '<span>Chưa có số điện thoại</span></div>';
      if (needs.length) h += '<div class="v3-needs">' + needs.map(function (x) {
        return '<div class="v3-need" data-need="' + x[0] + '">' + I[x[1]](20) + '<div class="v3-need__b"><span>' + esc(x[2]) + '</span><b' + (TEXT_NEED[x[0]] ? '' : ' class="v3-num"') + '>' + esc(String(x[3])) + '</b></div></div>';
      }).join('') + '</div>';
      h += '</div>';

      /* VIEWINGTIME 1b: chưa có nhu cầu -> «Thêm nhu cầu» mở màn sửa khách (form trống), không có nút đăng tìm liên môi giới. */
      if (c.needs_requirements && !closed) h += '<div class="tn-card tn-xb v3-gap" data-needreq>' +
        '<p class="tn-hint">' + esc(T('Khách mới đặt lịch xem, chưa có nhu cầu. Thêm nhu cầu để tìm căn hợp và đăng tìm liên môi giới.')) + '</p>' +
        goLink('/clients/' + encodeURIComponent(id) + '/edit', I.plus(16) + esc(T('Thêm nhu cầu')), 'tn-btn tn-btn--wide') + '</div>';
      var sim = c.needs_requirements && !closed && Array.isArray(c.similar_listings) ? c.similar_listings : [];
      if (sim.length && U3.matchRow) h += UI.sec(T('Căn tương tự căn khách đã đặt'), '<span class="tn-sec__n">' + sim.length + '</span>') +
        '<div class="tn-rows v3-grp" data-similar>' + sim.map(function (l) { return U3.matchRow(l, false, true, false); }).join('') + '</div>' +
        '<div class="v3-gap">' + '<button type="button" class="tn-btn tn-btn--soft tn-btn--wide" data-act="similar" data-like="' + esc(c.source_listing_id || '') + '">' + esc(T('Chọn để gửi thêm')) + '</button>' + '</div>';
      /* XBROKER2: đã có yêu cầu mở thì hiện "Đang tìm" thay nút đăng. */
      if (c.xbroker) h += '<div class="tn-card tn-xb v3-gap">' + (c.xbroker.open_request_id
        ? '<a class="tn-btn tn-btn--soft tn-btn--wide" data-xb-open href="' + U3.href('/xbroker/board/' + encodeURIComponent(c.xbroker.open_request_id)) + '" data-go="/xbroker/board/' + esc(encodeURIComponent(c.xbroker.open_request_id)) + '">' + I.check(16) + 'Đang tìm liên môi giới · Xem đề xuất</a>'
        : '<p class="tn-hint">Chỉ hiện nhu cầu, không lộ tên và số điện thoại khách.</p><button type="button" class="tn-btn ' + (c.has_match ? 'tn-btn--line ' : '') + 'tn-btn--wide" data-xpost>' + I.send(16) + 'Đăng tìm liên môi giới</button>') + '</div>';
      if (closed) h += '<div class="tn-banner tn-banner--warn v3-gap" role="status">' + I.alert(20) + '<div class="tn-banner__t"><b>Khách này đã hủy</b>Bấm Mở lại khách trước rồi mới đặt lịch xem, ghi hoa hồng hay gửi căn.</div></div>';
      var req = clean(c.req_summary) || clean(c.requirements_raw);
      if (req || clean(c.notes)) {
        h += UI.sec('Ghi chú') + '<div class="tn-card v3-cnote" data-client-note>' + (req ? '<p>' + esc(req) + '</p>' : '') + (clean(c.notes) ? '<p class="v3-cnote__n">' + esc(c.notes) + '</p>' : '') + '</div>';
      }
      h += '<div class="tn-card v3-cstats">' +
        '<div>' + I.calendar(20) + '<b class="v3-num">' + vs.length + '</b><span>Lịch xem</span></div>' +
        '<div>' + I.share(20) + '<b class="v3-num">' + sent + '</b><span>Căn đã gửi</span></div>' +
        '<div>' + I.eye(20) + '<b class="v3-num">' + seen + '</b><span>Căn đã xem</span></div></div>';
      h += UI.sec('Lịch xem', '<span class="tn-sec__n">' + vs.length + '</span>');
      if (!vs.length) h += '<div class="tn-card">' + UI.note('calendar', 'Chưa có lịch xem nào với khách này.') + '</div>';
      else h += U3.rows(vs.map(function (v) {
        var titles = (v.listing_titles || []).map(function (t) { return titleOf({ title: t }); }), nl = (v.listing_ids || []).length;
        var label = titles[0] || (nl ? nl + ' căn' : 'Buổi xem');
        var sub = [titles.length > 1 ? '+' + (titles.length - 1) + ' căn khác' : '', clean(v.notes), feedbackLines(v)].filter(Boolean).join(' · ');
        return U3.row({ time: UI.splitDT(v.scheduled_at), label: label, sub: sub, pill: vwStatusPill(v) });
      }));
      var acts = [
        U3.row({ btn: 'data-act="tpl"', icon: 'doc', label: 'Mẫu tin nhắn', sub: 'Điền sẵn tên khách và căn khách xem' }),
        U3.row({ to: '/clients/' + encodeURIComponent(id) + '/edit', icon: 'pencil', label: 'Sửa thông tin khách' }),
        U3.row({ btn: 'data-act="note"', icon: 'doc', label: 'Thêm ghi chú' }),
        closed ? '' : U3.row({ btn: 'data-act="deal"', icon: 'wallet', label: 'Ghi nhận hoa hồng' })
      ].filter(Boolean);
      /* Không có xóa hẳn: "Hủy khách" chỉ đưa khách về Đã hủy (máy chủ giữ dòng). */
      if (!closed) acts.push(U3.row({ btn: 'data-act="cancel"', icon: 'close', danger: true, label: 'Hủy khách', sub: 'Chuyển khách sang Đã hủy, vẫn xem lại được' }));
      h += UI.sec('Thao tác') + U3.rows(acts);
      return h;
    }, {
      what: 'thông tin khách', skeleton: detailSkeleton(), errorHtml: U3.loadError('thông tin khách', 'clients'),
      onData: function () { loaded = true; App.refreshChrome(); }, onError: function () { loaded = false; App.refreshChrome(); }
    });
    ctx.el.addEventListener('click', function (e) {
      var xp = e.target.closest('[data-xpost]');
      if (xp) {
        if (xpostBusy) return;
        xpostBusy = true; xp.disabled = true; PF.haptic.tap();
        API.postXbroker(id, xpostKey).then(function (res) {
          xpostBusy = false; PF.haptic.success(); UI.toast((res && res.no_recipients && res.message_vi) || 'Đã đăng tìm liên môi giới'); handle.reload();
        }, function (er) {
          xpostBusy = false; xpostKey = API.newKey(); xp.disabled = false; PF.haptic.error();
          if (UI.isTier(er)) { UI.sheet('Cần nâng cấp gói', function (b, sh) { b.innerHTML = U3.fix(UI.tierPrompt(er)); b.addEventListener('click', function (ev) { if (ev.target.closest('[data-go]')) sh.close(); }); }); return; }
          UI.toast(UI.errorText(er));
        });
        return;
      }
      var b = e.target.closest('[data-act]'); if (!b) return;
      var act = b.getAttribute('data-act'), F = window.TrueNestForms;
      PF.haptic.tap();
      if (act === 'viewing') F.open('/viewings/new', { client_id: id, client_label: cname });
      else if (act === 'deal') F.open('/deals/new', { client_id: id, client_label: cname });
      else if (act === 'note') F.noteSheet(id, function () { UI.toast('Đã thêm ghi chú'); });
      else if (act === 'tpl') F.open('/tools/templates', { client_id: id });
      else if (act === 'similar') App.go('/clients/' + encodeURIComponent(id) + '/matches', { like: b.getAttribute('data-like') });   // VIEWINGTIME 1b: màn Chọn để gửi có sẵn
      else if (act === 'cancel') cancelClient();
      else if (act === 'reopen') reopenClient();
    });
    function reopenClient() {
      if (reopening) return;
      reopening = true; App.refreshChrome();
      API.reopenClient(id, reopenKey).then(function (res) {
        reopening = false; PF.haptic.success(); UI.toast('Đã mở lại khách'); reopenKey = API.newKey();
        fresh = res.client || null; handle.reload();
      }, function (e) {
        reopening = false; App.refreshChrome(); PF.haptic.error();
        if (e.code === 'not_cancelled') { UI.toast('Khách này không ở trạng thái đã hủy.'); handle.reload(); return; }
        UI.toast(UI.errorText(e));
      });
    }
    function cancelClient() {
      if (cancelling) return;
      PF.confirm('Hủy khách này? Khách chuyển sang Đã hủy, em vẫn giữ hồ sơ để ' + UI.address() + ' xem lại.', function (ok) {
        if (!ok || cancelling) return;
        cancelling = true;
        API.cancelClient(id, cancelKey).then(function (res) {
          cancelling = false; PF.haptic.success(); UI.toast('Đã hủy khách');
          fresh = res.client || null; handle.reload();
        }, function (e) {
          cancelling = false; PF.haptic.error();
          UI.toast(UI.errorText(e));
        });
      });
    }
    return {
      buttons: function () {
        if (loaded && closed) return { main: { text: 'Mở lại khách', onClick: reopenClient, disabled: reopening, loading: reopening } };
        return loaded ? { main: { text: 'Gửi căn', onClick: function () { App.go('/clients/' + encodeURIComponent(id) + '/matches'); } },
          secondary: { text: 'Đặt lịch xem', onClick: function () { window.TrueNestForms.open('/viewings/new', { client_id: id, client_label: cname }); } } } : {};
      }
    };
  });
})();
