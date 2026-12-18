/* TrueNest v3 N3: Khách (/clients) và chi tiết khách (/clients/:id).
 * Hành vi và luật nghiệp vụ chép đúng từ trang v2 cùng tên; chỉ đổi khung giao diện sang v3
 * (dòng avatar ba hàng không nút, thẻ nhu cầu mẫu A2 ngân sách đứng đầu, ghi chú khối riêng, nút đáy tự vẽ).
 * Dữ liệu chỉ qua TrueNestAPI; liên kết qua TrueNestUI3.href; màu chỉ qua token. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, T = UI.T || function (x, slots) { return slots ? String(x).replace(/\{(\w+)\}/g, function (m, k) { return k in slots ? slots[k] : m; }) : x; }, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, U3 = window.TrueNestUI3, I = UI.ICON, esc = UI.esc;
  var TN = UI.TN || function (vi, n, s) { return T(vi, Object.assign({ n: n }, s || {})); }, TK = UI.TK || function (vi) { return vi; }, SV = UI.sv || function (s) { return s; }, reqT = UI.reqText || String, EN_ = UI.lang && UI.lang() === 'en';
  var titleOf = UI.listingTitle;

  function clean(s) { return (!s || s === '—' || s === '-') ? '' : String(s); }
  function n0(v) { var n = Number(v); return isFinite(n) ? n : 0; }
  function clientPill(c) { return window.TrueNestForms.clientPill(c); }
  /* BROKER-EN: gio hen xem "Mon, 8 Dec · 14:00" (en) | "15/11 14:30" (vi). */
  function whenText(sec) { return EN_ ? UI.enDay(sec) + ' · ' + UI.splitDT(sec).t : UI.fmtDateTime(sec); }
  /* Ngay don vao: may chu tra "dd/mm/yyyy" hoac "(chua ro)"; en dung ngay ISO goc ("25 Dec"). */
  function moveInText(c) {
    var iso = /^\d{4}-\d{2}-\d{2}/.test(String(c.move_in_date || '')) ? String(c.move_in_date) : '';
    if (EN_ && iso && UI.isoDay) return UI.isoDay(iso);
    var t = clean(c.move_in_text);
    if (EN_ && t === '(chưa rõ)') return T('(chưa rõ)');
    return t || clean(c.move_in_date);
  }
  function goLink(path, label, cls) { return '<a class="' + (cls || 'tn-btn tn-btn--soft') + '" href="' + U3.href(path) + '" data-go="' + esc(path) + '">' + label + '</a>'; }

  /* VIEWINGTIME 1b: nguồn khách. share_booking -> S1; có tiêu chí -> S2; còn lại -> S3 (câu chữ Khanh duyệt 03/12). */
  function sourceText(c) {
    if (c.source === 'share_booking') return clean(c.source_listing_title) ? T('Đặt lịch qua trang giới thiệu căn · {home}', { home: c.source_listing_title }) : T('Đặt lịch qua trang giới thiệu căn');
    return c.needs_requirements ? T('Chưa có nhu cầu') : T('Có nhu cầu riêng');
  }

  /* ---------------------------------------------------------------- /clients */
  function clientListRow(c, nowSec) {
    /* Hàng 3: số điện thoại co lại trước (cắt ...), phần "hẹn xem ngày giờ" giữ nguyên không cắt. */
    var ph = clean(c.phone), vw = Number(c.next_viewing) > nowSec ? T('hẹn xem {when}', { when: whenText(c.next_viewing) }) : '';
    var l3 = (ph || vw) ? '<span class="v3-cl__l3s">' + (ph ? '<span class="v3-cl__ph">' + esc(ph) + '</span>' : '') +
      (vw ? '<span class="v3-cl__vw" data-viewing>' + (ph ? '<span aria-hidden="true"> · </span>' : '') + esc(vw) + '</span>' : '') + '</span>' : '';
    return U3.clientRow({
      to: '/clients/' + encodeURIComponent(c.id), name: c.name, l2: c.needs_requirements ? sourceText(c) : (reqT(clean(c.req_summary)) || clean(c.notes)),
      l3: l3,
      side: (c.urgency === 'urgent' ? UI.pill(T('Gấp'), 'urgent') : '') + clientPill(c)
    });
  }

  App.route('/clients', function () { return TK('Khách', 'Quản lý khách'); }, function (ctx) {
    /* Thanh đầu đã mang tên trang; giữ một h1 ẩn cho trình đọc màn hình để không lặp tiêu đề nhìn thấy. */
    ctx.el.innerHTML = '<div class="tn-page v3-page v3-clients"><h1 class="sr-only">' + esc(TK('Khách', 'Quản lý khách')) + '</h1>' + UI.sec(T('Quản lý khách')) + U3.rows([
      /* EMPTYCODE 13/12 (PA B): ba lối «+» đầu nhóm (Thêm khách, Gửi căn cho khách, Ghi nhận giao dịch; Khanh chọn 13/12 để từ trang chính vẫn 2 chạm); ẩn khi đang tải / lỗi / chưa có khách nào (khối rỗng đã có nút Thêm khách). */
      U3.addRow({ to: '/clients/new', label: T('Thêm khách'), hidden: true }),
      U3.addRow({ to: '/send/clients', label: T('Gửi căn cho khách'), hidden: true }),
      U3.addRow({ to: '/deals/new', label: T('Ghi nhận giao dịch'), hidden: true }),
      U3.row({ to: '/deals', icon: 'card', label: T('Giao dịch và hoa hồng') }),
      U3.row({ to: '/tools/templates', icon: 'doc', label: T('Mẫu tin nhắn') }),
      U3.row({ to: '/xbroker', icon: 'link', label: T('Yêu cầu đang tìm') })
    ]) + '<div data-list></div></div>';
    var list = ctx.el.querySelector('[data-list]');
    function showAdd(on) { ctx.el.querySelectorAll('[data-addrow]').forEach(function (a) { a.hidden = !on; }); }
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
        U3.tile({ icon: 'users', acc: 'blue', label: TK('Khách', 'Quản lý khách'), value: cs.length, hint: T('đang theo dõi') }) +
        U3.tile({ icon: 'alert', acc: 'red', label: T('Khách gấp'), value: urgent, hint: urgent ? T('cần liên hệ sớm') : T('không có khách gấp') }) + '</div>';
      h += '<div class="v3-count"><span><b>' + esc(TN('{n} khách', cs.length)) + '</b>' + (booked ? ' · ' + esc(T('{n} có lịch xem', { n: booked })) : '') + '</span></div>';
      /* EMPTYCODE 13/12: ba lối «+» của trang này: Thêm khách, Gửi căn cho khách, Ghi nhận giao dịch (Khanh chọn 13/12). */
      h += cs.length ? '<div class="tn-rows v3-grp">' + cs.map(function (c) { return clientListRow(c, nowSec); }).join('') + '</div>'
        : U3.empty({ kind: 'tab', icon: 'users', title: T('Không có khách đang theo dõi'), text: T('{n} khách đã đóng nằm ở nhóm bên dưới. Có người hỏi thuê thì thêm khách mới.', { n: closedCs.length }) });
      if (closedCs.length) h += UI.sec(T('Đã đóng (hủy / đã thuê)'), '<span class="tn-sec__n">' + closedCs.length + '</span>') +
        '<div class="tn-rows v3-grp">' + closedCs.map(function (c) { return clientListRow(c, nowSec); }).join('') + '</div>';
      return h;
    }, {
      what: 'danh sách khách', skeleton: U3.clientSkeleton(6, true), errorHtml: U3.loadError('danh sách khách', 'clients'),
      onData: function (data) { showAdd(!!((data && data.clients) || []).length); }, onError: function () { showAdd(false); },
      empty: U3.empty({ kind: 'first', icon: 'users', title: T('Chưa có khách nào'), text: T('Thêm khách khi có người hỏi thuê, hoặc gửi yêu cầu của khách vào chat bot. TrueNest tìm căn hợp cho từng khách.'),
        btn: { to: '/clients/new', label: T('Thêm khách'), icon: 'plus' } })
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
    if (hi) return (c.budget_approx ? (en ? '~' : 'khoảng ') : '≤ ') + tr(hi) + unit;
    if (lo) return '≥ ' + tr(lo) + unit;
    return '';
  }
  function vwStatusPill(v) {
    var state = v.state || v.status;
    var key = state === 'pending' ? 'urgent' : state === 'done' ? 'open' : state === 'cancelled' ? 'rented' : 'soon';
    return UI.pill(T(v.status_label || v.status_vi || v.status || ''), key, state === 'pending' ? 'clock' : '');
  }
  function feedbackLines(v) {
    var map = v.feedback || {}, ids = v.listing_ids || [], titles = (v.listing_titles || []).map(function (t) { return titleOf({ title: t }); }), out = [];
    if (!ids.length && map._all) out.push(T('Nhận xét chung: {text}', { text: map._all }));
    ids.forEach(function (id, i) { if (map[id]) out.push((titles[i] || T('Căn đã xem')) + ': ' + map[id]); });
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
    ctx.el.innerHTML = '<div class="tn-page v3-page v3-detail v3-cd"><h1 class="sr-only">' + esc(T('Khách')) + '</h1><div data-body></div></div>';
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
        ['budget', 'wallet', T('Ngân sách / tháng'), budgetText(c)],
        ['bedrooms', 'bed', T('Phòng ngủ'), c.bedroom_label ? reqT(c.bedroom_label) : bedLabel(c.bedrooms)],
        ['property_type', 'building', T('Loại nhà'), T(PTYPE[c.property_type] || clean(c.property_type))],
        ['district', 'pin', T('Khu vực'), dist],
        ['move_in', 'calendar', T('Dọn vào'), moveInText(c)],
        ['pets', 'paw', T('Thú cưng'), c.pets === true ? T('Có') : c.pets === false ? T('Không') : T(clean(c.pets))],
        ['lease', 'clock', T('Hợp đồng'), c.lease_months ? TN('{n} tháng', c.lease_months) : ''],
        ['wants', 'target', T('Cần thêm'), (c.wants_labels || []).map(SV).join(' · ')],
        ['language', 'globe', T('Ngôn ngữ'), lang],
        /* CLIENTREAD2 (Khanh 28/11): kênh liên hệ khác và tòa khách muốn / không nhận, mỗi ô rộng cả hàng */
        ['contacts', 'send', T('Liên hệ khác'), (c.contacts || []).join(' · ')],
        ['preferred', 'building', T('Tòa ưu tiên'), (c.preferred_buildings || []).join(', ')],
        ['excluded', 'close', T('Không nhận'), (c.excluded_buildings || []).join(', ')]
      ].filter(function (x) { return x[3]; });
      var h = '<div class="tn-card v3-idc"><div class="v3-idc__top">' + UI.avatar(c.name || T('Khách'), 56) + '<div class="v3-idc__t">' +
        '<h1 class="v3-h1">' + esc(c.name || T('Khách')) + '</h1><div class="v3-idc__pills">' + clientPill(c) + (c.urgency === 'urgent' ? UI.pill(T('Gấp'), 'urgent', 'alert') : '') + '</div>' +
        '<div class="v3-idc__src" data-source="' + esc(c.source || 'unknown') + '">' + esc(sourceText(c)) + '</div></div></div>';
      h += c.phone
        ? '<div class="v3-idc__tel"><span>' + I.phone(16) + '<span class="v3-num">' + esc(c.phone) + '</span></span><button type="button" class="tn-btn tn-btn--soft" data-call="' + esc(c.phone) + '">' + I.phone(16) + esc(T('Gọi')) + '</button></div>'
        : '<div class="v3-idc__tel v3-idc__tel--none">' + I.phone(16) + '<span>' + esc(T('Chưa có số điện thoại')) + '</span></div>';
      if (needs.length) h += '<div class="v3-needs">' + needs.map(function (x) {
        return '<div class="v3-need" data-need="' + x[0] + '">' + I[x[1]](20) + '<div class="v3-need__b"><span>' + esc(x[2]) + '</span><b' + (TEXT_NEED[x[0]] ? '' : ' class="v3-num"') + '>' + esc(String(x[3])) + '</b></div></div>';
      }).join('') + '</div>';
      h += '</div>';

      /* VIEWINGTIME 1b: chưa có nhu cầu -> «Thêm nhu cầu» mở màn sửa khách (form trống), không có nút đăng tìm liên môi giới. */
      if (c.needs_requirements && !closed) h += '<div class="tn-card tn-xb v3-gap" data-needreq>' +
        '<p class="tn-hint">' + esc(T('Khách mới đặt lịch xem, chưa có thông tin nhu cầu thuê. Bổ sung nhu cầu để tìm căn phù hợp và đăng tìm liên môi giới.')) + '</p>' +
        goLink('/clients/' + encodeURIComponent(id) + '/edit', I.plus(16) + esc(T('Thêm nhu cầu')), 'tn-btn tn-btn--wide') + '</div>';
      var sim = c.needs_requirements && !closed && Array.isArray(c.similar_listings) ? c.similar_listings : [];
      if (sim.length && U3.matchRow) h += UI.sec(T('Căn tương tự căn khách đã đặt'), '<span class="tn-sec__n">' + sim.length + '</span>') +
        '<div class="tn-rows v3-grp" data-similar>' + sim.map(function (l) { return U3.matchRow(l, false, true, false); }).join('') + '</div>' +
        '<div class="v3-gap">' + '<button type="button" class="tn-btn tn-btn--soft tn-btn--wide" data-act="similar" data-like="' + esc(c.source_listing_id || '') + '">' + esc(T('Chọn để gửi thêm')) + '</button>' + '</div>';
      /* XBROKER2: đã có yêu cầu mở thì hiện "Đang tìm" thay nút đăng. */
      if (c.xbroker) h += '<div class="tn-card tn-xb v3-gap">' + (c.xbroker.open_request_id
        ? '<a class="tn-btn tn-btn--soft tn-btn--wide" data-xb-open href="' + U3.href('/xbroker/board/' + encodeURIComponent(c.xbroker.open_request_id)) + '" data-go="/xbroker/board/' + esc(encodeURIComponent(c.xbroker.open_request_id)) + '">' + I.check(16) + esc(T('Đang tìm liên môi giới · Xem đề xuất')) + '</a>'
        : '<p class="tn-hint">' + esc(T('Chỉ hiện nhu cầu, không lộ tên và số điện thoại khách.')) + '</p><button type="button" class="tn-btn ' + (c.has_match ? 'tn-btn--line ' : '') + 'tn-btn--wide" data-xpost>' + I.send(16) + esc(T('Đăng tìm liên môi giới')) + '</button>') + '</div>';
      if (closed) h += '<div class="tn-banner tn-banner--warn v3-gap" role="status">' + I.alert(20) + '<div class="tn-banner__t"><b>' + esc(T('Khách này đã hủy')) + '</b>' + esc(T('Bấm Mở lại khách trước khi đặt lịch xem, ghi nhận giao dịch hoặc gửi căn.')) + '</div></div>';
      var req = reqT(clean(c.req_summary)) || clean(c.requirements_raw);
      if (req || clean(c.notes)) {
        h += UI.sec(T('Ghi chú')) + '<div class="tn-card v3-cnote" data-client-note>' + (req ? '<p>' + esc(req) + '</p>' : '') + (clean(c.notes) ? '<p class="v3-cnote__n">' + esc(c.notes) + '</p>' : '') + '</div>';
      }
      h += '<div class="tn-card v3-cstats">' +
        '<div>' + I.calendar(20) + '<b class="v3-num">' + vs.length + '</b><span>' + esc(T('Lịch xem')) + '</span></div>' +
        '<div>' + I.share(20) + '<b class="v3-num">' + sent + '</b><span>' + esc(T('Căn đã gửi')) + '</span></div>' +
        '<div>' + I.eye(20) + '<b class="v3-num">' + seen + '</b><span>' + esc(T('Căn đã xem')) + '</span></div></div>';
      h += UI.sec(T('Lịch xem'), '<span class="tn-sec__n">' + vs.length + '</span>');
      if (!vs.length) h += '<div class="tn-card">' + UI.note('calendar', T('Chưa có lịch xem nào với khách này.')) + '</div>';
      else h += U3.rows(vs.map(function (v) {
        var titles = (v.listing_titles || []).map(function (t) { return titleOf({ title: t }); }), nl = (v.listing_ids || []).length;
        var label = titles[0] || (nl ? TN('{n} căn', nl) : T('Buổi xem'));
        var sub = [titles.length > 1 ? T('+{n} căn khác', { n: titles.length - 1 }) : '', clean(v.notes), feedbackLines(v)].filter(Boolean).join(' · ');
        var tm = UI.splitDT(v.scheduled_at); if (EN_ && UI.dayShort) tm = { t: tm.t, s: UI.dayShort(v.scheduled_at) };
        return U3.row({ time: tm, label: label, sub: sub, pill: vwStatusPill(v) });
      }));
      var acts = [
        U3.row({ btn: 'data-act="tpl"', icon: 'doc', label: T('Mẫu tin nhắn'), sub: T('Điền sẵn tên khách và căn khách xem') }),
        U3.row({ to: '/clients/' + encodeURIComponent(id) + '/edit', icon: 'pencil', label: T('Sửa thông tin khách') }),
        U3.row({ btn: 'data-act="note"', icon: 'doc', label: T('Thêm ghi chú') }),
        closed ? '' : U3.row({ btn: 'data-act="deal"', icon: 'wallet', label: T('Ghi nhận giao dịch') })
      ].filter(Boolean);
      /* Không có xóa hẳn: "Hủy khách" chỉ đưa khách về Đã hủy (máy chủ giữ dòng). */
      if (!closed) acts.push(U3.row({ btn: 'data-act="cancel"', icon: 'close', danger: true, label: T('Hủy khách'), sub: T('Chuyển khách sang Đã hủy, vẫn xem lại được') }));
      h += UI.sec(T('Thao tác')) + U3.rows(acts);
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
          xpostBusy = false; PF.haptic.success(); UI.toast(SV(res && res.no_recipients && res.message_vi) || T('Đã đăng tìm liên môi giới')); handle.reload();
        }, function (er) {
          xpostBusy = false; xpostKey = API.newKey(); xp.disabled = false; PF.haptic.error();
          if (UI.isTier(er)) { UI.sheet(T('Cần nâng cấp gói'), function (b, sh) { b.innerHTML = U3.fix(UI.tierPrompt(er)); b.addEventListener('click', function (ev) { if (ev.target.closest('[data-go]')) sh.close(); }); }); return; }
          UI.toast(UI.errorText(er));
        });
        return;
      }
      var b = e.target.closest('[data-act]'); if (!b) return;
      var act = b.getAttribute('data-act'), F = window.TrueNestForms;
      PF.haptic.tap();
      if (act === 'viewing') F.open('/viewings/new', { client_id: id, client_label: cname });
      else if (act === 'deal') F.open('/deals/new', { client_id: id, client_label: cname });
      else if (act === 'note') F.noteSheet(id, function () { UI.toast(T('Đã thêm ghi chú')); });
      else if (act === 'tpl') F.open('/tools/templates', { client_id: id });
      else if (act === 'similar') App.go('/clients/' + encodeURIComponent(id) + '/matches', { like: b.getAttribute('data-like') });   // VIEWINGTIME 1b: màn Chọn để gửi có sẵn
      else if (act === 'cancel') cancelClient();
      else if (act === 'reopen') reopenClient();
    });
    function reopenClient() {
      if (reopening) return;
      reopening = true; App.refreshChrome();
      API.reopenClient(id, reopenKey).then(function (res) {
        reopening = false; PF.haptic.success(); UI.toast(T('Đã mở lại khách')); reopenKey = API.newKey();
        fresh = res.client || null; handle.reload();
      }, function (e) {
        reopening = false; App.refreshChrome(); PF.haptic.error();
        if (e.code === 'not_cancelled') { UI.toast(T('Khách này không ở trạng thái đã hủy.')); handle.reload(); return; }
        UI.toast(UI.errorText(e));
      });
    }
    function cancelClient() {
      if (cancelling) return;
      PF.confirm(UI.addressText(T('Hủy khách này? Hồ sơ sẽ chuyển sang trạng thái Đã hủy và vẫn được giữ để __ADDRESS__ xem lại.')), function (ok) {
        if (!ok || cancelling) return;
        cancelling = true;
        API.cancelClient(id, cancelKey).then(function (res) {
          cancelling = false; PF.haptic.success(); UI.toast(T('Đã hủy khách'));
          fresh = res.client || null; handle.reload();
        }, function (e) {
          cancelling = false; PF.haptic.error();
          UI.toast(UI.errorText(e));
        });
      });
    }
    return {
      buttons: function () {
        if (loaded && closed) return { main: { text: T('Mở lại khách'), onClick: reopenClient, disabled: reopening, loading: reopening } };
        return loaded ? { main: { text: T('Gửi căn'), onClick: function () { App.go('/clients/' + encodeURIComponent(id) + '/matches'); } },
          secondary: { text: TK('Đặt lịch xem', 'Đặt lịch xem|button'), onClick: function () { window.TrueNestForms.open('/viewings/new', { client_id: id, client_label: cname }); } } } : {};
      }
    };
  });
})();
