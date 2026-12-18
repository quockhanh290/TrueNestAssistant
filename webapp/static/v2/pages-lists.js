/* TrueNest v2 - các trang con dạng danh sách, dựng bằng bộ thành phần tn-* (ui2.js) theo chuẩn UI/mock3-*:
 *   Khách (+ chi tiết khách), Lịch xem, Hoa hồng, Trang đã chia sẻ, Liên kết broker, Hồ sơ.
 * Mỗi màn có đủ bốn trạng thái qua UI.load: đang tải (khung xương cùng bố cục) / rỗng / lỗi mạng (có Thử lại) / 401 (không có Thử lại).
 * Màn nào có khối phụ (biểu đồ 6 tháng, khách đặt xem, giới thiệu) thì khối đó tự có bốn trạng thái gọn trong thẻ.
 * Trường dùng (webapp/api.py, webapp/api_clients_deals.py):
 *   clients  -> id, name, phone, status, status_vi, urgency, req_summary, notes, next_viewing
 *   client   -> + budget_min/max, bedrooms, district, property_type, move_in_date, pets, lease_months, sent_listings[], viewed_listings[], viewings[]
 *   viewings -> id, client_id, client_name, listing_ids, listing_titles[], address[], scheduled_at (epoch giây), status, notes
 *   deals    -> month, month_total, closed[], negotiating[] (client_name, listing_title, commission_vnd, paid, closed_at, notes); ?month=YYYY-MM cho từng tháng
 *   shares   -> token, title, client_name, listing_count, view_count, booking_count, created_at, expires_at
 *   xbroker  -> requests[] (id, summary, urgency, response_count, max_responders, district, bedrooms, budget_max), trial
 *   profile  -> name, phone, tier, tier_expires_at, score, completeness, freshness, stats{active_listings, rented_listings, share_views}
 */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, I = UI.ICON, esc = UI.esc;
  var titleOf = UI.listingTitle;

  function clean(s) { return (!s || s === '—' || s === '-') ? '' : String(s); }
  function n0(v) { var n = Number(v); return isFinite(n) ? n : 0; }
  function gap(inner) { return '<div style="margin-top:14px">' + inner + '</div>'; }
  function listSkeleton(tiles, rows, kind) { return UI.skWrap((tiles ? UI.skTiles(tiles) : '') + gap(UI.skRows(rows, kind))); }
  function copyLink(v) {
    var nav = window.navigator;
    if (nav.clipboard && nav.clipboard.writeText) nav.clipboard.writeText(v).then(function () { PF.haptic.success(); UI.toast('Đã sao chép liên kết'); }, function () { UI.toast(v); });
    else UI.toast(v);
  }

  /* ---------- Khách ---------- */
  /* Nhãn trạng thái khách: nhãn tiếng Việt và màu do pages-forms.js giữ (F.clientPill), nhãn lấy từ status_vi của máy chủ. */
  function clientStatusPill(c) { return window.TrueNestForms.clientPill(c); }

  App.route('/clients', 'Khách', function (ctx) {
    ctx.el.innerHTML = UI.tnPage('Khách', UI.sec('Quản lý khách') + UI.rows([
      UI.row({ to: '/viewings', icon: 'calendar', label: 'Lịch xem' }),
      UI.row({ to: '/deals', icon: 'card', label: 'Deal và hoa hồng' })
    ]) + '<div data-list></div>');
    var list = ctx.el.querySelector('[data-list]');
    UI.bindCalls(list);
    UI.load(list, function () { return API.clients(); }, function (data) {
      var all = data.clients || [];
      if (!all.length) return '';
      /* "Đang theo dõi" = máy chủ đánh dấu following (không tính Đã hủy / Đã thuê); khách đã đóng xuống nhóm riêng bên dưới. */
      var cs = all.filter(function (c) { return c.following !== false; });
      var closedCs = all.filter(function (c) { return c.following === false; });
      var nowSec = Date.now() / 1000;
      var urgent = cs.filter(function (c) { return c.urgency === 'urgent'; }).length;
      var booked = cs.filter(function (c) { return Number(c.next_viewing) > nowSec; }).length;
      function clientRow(c) {
        var sub = [clean(c.req_summary) || clean(c.notes)];
        if (Number(c.next_viewing) > nowSec) sub.push('hẹn xem ' + UI.fmtDateTime(c.next_viewing));
        return UI.rowAct({
          to: '/clients/' + encodeURIComponent(c.id), avatar: c.name || 'Khách', label: c.name || 'Khách', sub: sub.filter(Boolean).join(' · '),
          pill: (c.urgency === 'urgent' ? UI.pill('Gấp', 'urgent') : '') + clientStatusPill(c)
        }, UI.callBtn(c.phone, c.name));
      }
      var h = '<div class="tn-tiles" style="margin-top:12px">' +
        UI.statTile({ icon: 'users', acc: 'blue', label: 'Khách', value: cs.length, hint: 'đang theo dõi' }) +
        UI.statTile({ icon: 'alert', acc: 'red', label: 'Khách gấp', value: urgent, hint: urgent ? 'cần liên hệ sớm' : 'không có khách gấp' }) +
        UI.statTile({ icon: 'calendar', acc: 'purple', label: 'Có lịch xem', value: booked, hint: booked ? 'sắp tới' : 'chưa có lịch' }) + '</div>';
      h += UI.countLine('<b>' + cs.length + ' khách</b>', UI.softLink('/clients/new', 'plus', 'Thêm khách'));
      h += cs.length ? '<div class="tn-clist">' + UI.rows(cs.map(clientRow)) + '</div>' : '<div class="tn-card">' + UI.note('users', 'Chưa có khách nào đang theo dõi.') + '</div>';
      if (closedCs.length) h += UI.sec('Đã đóng (hủy / đã thuê)', '<span class="tn-sec__n">' + closedCs.length + '</span>') + '<div class="tn-clist">' + UI.rows(closedCs.map(clientRow)) + '</div>';
      return h;
    }, {
      what: 'danh sách khách', skeleton: listSkeleton(3, 6, 'av'),
      empty: UI.emptyState('users', 'Chưa có khách nào', 'Thêm khách đầu tiên bằng cách gửi yêu cầu của khách cho bot.',
        '<a class="tn-btn" href="/v2/clients/new" data-go="/clients/new">' + I.plus(16) + 'Thêm khách</a>')
    });
    return { buttons: function () { return {}; } };
  });

  /* ---------- Chi tiết khách (chỉ đọc) ---------- */
  var PTYPE = { apartment: 'Căn hộ', studio: 'Studio', house: 'Nhà phố', villa: 'Biệt thự', room: 'Phòng trọ' };
  function bedLabel(n) { return n === null || n === undefined || n === '' ? '' : (Number(n) === 0 ? 'Studio' : n + 'PN'); }
  function budgetText(c) {
    var lo = n0(c.budget_min), hi = n0(c.budget_max);
    var en = UI.lang && UI.lang() === 'en', unit = en ? '' : 'tr';
    function tr(v) { return en ? UI.fmtPrice(v) : UI.fmtPrice(v).replace('tr', ''); }
    if (lo && hi) return { v: tr(lo) + ' – ' + tr(hi), u: unit };
    if (hi) return { v: (c.budget_approx ? 'khoảng ' : '≤ ') + tr(hi), u: unit };
    if (lo) return { v: '≥ ' + tr(lo), u: unit };
    return null;
  }
  function clientSkeleton() {
    var need = '<div class="tn-client-needs tn-client-needs--sk">' + [1,2,3,4,5,6,7,8].map(function () {
      return '<div class="tn-client-need">' + UI.sb('20px', 20, 'border-radius:5px;flex:none') + '<div style="flex:1;min-width:0">' + UI.sb('72%', 15) + UI.sb('58%', 12, 'margin-top:4px') + '</div></div>';
    }).join('') + '</div>';
    var note = '<div class="tn-sec">' + UI.sb('56px', 14) + '</div><div class="tn-card tn-text tn-client-note">' + UI.sb('100%', 40) + '</div>';
    var stats = '<div class="tn-card tn-client-stats tn-client-stats--sk">' + [1,2,3].map(function () {
      return '<div>' + UI.sb('20px', 20) + UI.sb('28px', 24, 'margin-top:4px') + UI.sb('70%', 12, 'margin-top:2px') + '</div>';
    }).join('') + '</div>';
    return UI.skWrap('<div class="tn-card tn-id tn-id--client">' + '<div class="tn-id__top">' + UI.sb('56px', 56, 'border-radius:50%;flex:none') + '<div style="flex:1">' + UI.sb('50%', 18) + UI.sb('35%', 14, 'margin-top:8px') + '</div></div>' +
      '<div class="tn-id__tel">' + UI.sb('45%', 18) + UI.sb('64px', 36) + '</div>' + need + '</div>' + note + gap(stats) + gap(UI.skRows(2, 'time')));
  }
  App.route('/clients/:id', 'TrueNest', function (ctx) {
    var id = ctx.params.id;
    var xpostKey = API.newKey(), xpostBusy = false;
    var loaded = false, cname = '', fresh = null, cancelKey = API.newKey(), cancelling = false, closed = false, reopenKey = API.newKey(), reopening = false;
    ctx.el.innerHTML = UI.tnPage('Khách', '<div data-body style="padding-top:12px"></div>');
    var body = ctx.el.querySelector('[data-body]');
    UI.bindCalls(body);
    var handle = UI.load(body, function () { if (fresh) { var c0 = fresh; fresh = null; return Promise.resolve(c0); } return API.client(id); }, function (c) {
      var bud = budgetText(c), vs = c.viewings || [], dist = clean(c.area_label || c.district);
      cname = c.name || ''; ctx.setTitle('TrueNest');
      closed = c.closed === true || c.status === 'cancelled';   // máy chủ trả closed; khách đã huỷ không đặt lịch, không ghi deal, không gửi căn
      var sent = Array.isArray(c.sent_listings) ? c.sent_listings.length : 0, seen = Array.isArray(c.viewed_listings) ? c.viewed_listings.length : 0;
      var lang = c.language ? ({vi:'Tiếng Việt',en:'English',ko:'한국어',zh:'中文',ru:'Русский'}[c.language] || c.language) : '';
      var needs = [
        ['wallet', 'Ngân sách / tháng', bud ? (bud.v + ' ' + bud.u).trim() : ''],
        ['bed', 'Phòng ngủ', c.bedroom_label || bedLabel(c.bedrooms)],
        ['building', 'Loại nhà', PTYPE[c.property_type] || clean(c.property_type)],
        ['pin', 'Khu vực', dist],
        ['calendar', 'Dọn vào', clean(c.move_in_text) || clean(c.move_in_date)],
        ['paw', 'Thú cưng', c.pets === true ? 'Có' : c.pets === false ? 'Không' : clean(c.pets)],
        ['clock', 'Hợp đồng', c.lease_months ? c.lease_months + ' tháng' : ''],
        ['target', 'Cần thêm', (c.wants_labels || []).join(' · ')],
        ['globe', 'Ngôn ngữ', lang]
      ].filter(function (x) { return x[2]; });
      var h = '<div class="tn-card tn-id tn-id--client"><div class="tn-id__top">' + UI.avatar(c.name || 'Khách', 56) + '<div class="tn-id__t">' +
        '<h1>' + esc(c.name || 'Khách') + '</h1><div class="tn-id__pills">' + clientStatusPill(c) + (c.urgency === 'urgent' ? UI.pill('Gấp', 'urgent', 'alert') : '') + '</div></div></div>';
      h += c.phone
        ? '<div class="tn-id__tel"><span>' + I.phone(16) + '<span class="tn-id__num">' + esc(c.phone) + '</span></span><button type="button" class="tn-btn tn-btn--soft" data-call="' + esc(c.phone) + '">' + I.phone(16) + 'Gọi</button></div>'
        : '<div class="tn-id__tel tn-id__tel--none">' + I.phone(16) + '<span>Chưa có số điện thoại</span></div>';
      if (needs.length) h += '<div class="tn-client-needs">' + needs.map(function (x) {
        return '<div class="tn-client-need">' + I[x[0]](20) + '<div class="tn-client-need__body' + (x[0] === 'globe' ? '' : ' tn-num') + '"><span>' + esc(x[1]) + '</span><b>' + esc(String(x[2])) + '</b></div></div>';
      }).join('') + '</div>';
      h += '</div>';

      /* XBROKER2: máy chủ chỉ trả c.xbroker khi khách không có căn khớp (cùng hàm với màn Căn hợp); đã có yêu cầu mở thì hiện "Đang tìm". */
      if (c.xbroker) h += '<div class="tn-card tn-xb">' + (c.xbroker.open_request_id
        ? '<a class="tn-btn tn-btn--soft tn-btn--wide" data-xb-open href="/v2/xbroker/board/' + encodeURIComponent(c.xbroker.open_request_id) + '" data-go="/xbroker/board/' + encodeURIComponent(c.xbroker.open_request_id) + '">' + I.check(16) + 'Đang tìm liên môi giới · Xem đề xuất</a>'
        : '<p class="tn-hint">Chưa có căn phù hợp. Chỉ hiển thị nhu cầu, không công khai tên và số điện thoại của khách.</p><button type="button" class="tn-btn tn-btn--wide" data-xpost>' + I.send(16) + 'Đăng tìm liên môi giới</button>') + '</div>';
      if (closed) h += '<div class="tn-banner tn-banner--warn" role="status">' + I.alert(20) + '<div class="tn-banner__t"><b>Khách này đã hủy</b>Bấm Mở lại khách trước rồi mới đặt lịch xem, ghi hoa hồng hay gửi căn.</div></div>';
      var req = clean(c.req_summary) || clean(c.requirements_raw);
      if (req || clean(c.notes)) {
        h += '<div class="tn-sec"><span>Ghi chú</span></div><div class="tn-card tn-text tn-client-note">' + (req ? '<p>' + esc(req) + '</p>' : '') + (clean(c.notes) ? '<p class="tn-text__n">' + esc(c.notes) + '</p>' : '') + '</div>';
      }
      h += '<div class="tn-card tn-client-stats">' +
        '<div>' + I.calendar(20) + '<b class="tn-num">' + vs.length + '</b><span>Lịch xem</span></div>' +
        '<div>' + I.share(20) + '<b class="tn-num">' + sent + '</b><span>Căn đã gửi</span></div>' +
        '<div>' + I.eye(20) + '<b class="tn-num">' + seen + '</b><span>Căn đã xem</span></div></div>';
      h += UI.sec('Lịch xem', '<span class="tn-sec__n">' + vs.length + '</span>');
      if (!vs.length) h += '<div class="tn-card">' + UI.note('calendar', 'Chưa có lịch xem nào với khách này.') + '</div>';
      else h += UI.rows(vs.map(function (v) {
        var titles = (v.listing_titles || []).map(function (t) { return titleOf({ title: t }); }), nl = (v.listing_ids || []).length;
        var label = titles[0] || (nl ? nl + ' căn' : 'Buổi xem');
        var sub = [titles.length > 1 ? '+' + (titles.length - 1) + ' căn khác' : '', clean(v.notes), feedbackLines(v)].filter(Boolean).join(' · ');
        return UI.row({ time: UI.splitDT(v.scheduled_at), label: label, sub: sub, pill: vwStatusPill(v) });   // nhãn là status_label của máy chủ (có Chờ xác nhận)
      }));
      var acts = [
        UI.row({ btn: 'data-act="tpl"', icon: 'doc', label: 'Mẫu tin nhắn', sub: 'Điền sẵn tên khách và căn khách xem' }),
        UI.row({ to: '/clients/' + encodeURIComponent(id) + '/edit', icon: 'pencil', label: 'Sửa thông tin khách' }),
        UI.row({ btn: 'data-act="note"', icon: 'doc', label: 'Thêm ghi chú' }),
        closed ? '' : UI.row({ btn: 'data-act="deal"', icon: 'wallet', label: 'Ghi nhận giao dịch' })
      ].filter(Boolean);
      /* Không có xoá hẳn: "Huỷ khách" chỉ đưa khách về Đã huỷ (máy chủ giữ dòng). Khách đã huỷ thì không còn dòng này. */
      if (!closed) acts.push(UI.row({ btn: 'data-act="cancel"', icon: 'close', danger: true, label: 'Hủy khách', sub: 'Chuyển khách sang Đã hủy, vẫn xem lại được' }));
      h += UI.sec('Thao tác') + UI.rows(acts);
      return h;
    }, { what: 'thông tin khách', notFound: 'clients', skeleton: clientSkeleton(), onData: function () { loaded = true; App.refreshChrome(); }, onError: function () { loaded = false; App.refreshChrome(); } });
    function unusedClientFeedbackSheet(v) {
      return;
      UI.sheet(v.client_name || 'Khách', function (body, sh) {
        var ids = v.listing_ids || [], titles = (v.listing_titles || []).map(function (t) { return titleOf({ title: t }); }), key = API.newKey(), saving = false;
        var fields = ids.length ? ids.map(function (id, i) {
          return '<div class="field"><label for="fb-' + esc(id) + '">' + esc(titles[i] || 'Căn đã xem') + '</label><textarea id="fb-' + esc(id) + '" data-feedback="' + esc(id) + '" maxlength="1000" placeholder="Khách nói gì về căn này?"></textarea></div>';
        }).join('') : '<div class="field"><label for="fb-all">Nhận xét chung</label><textarea id="fb-all" data-feedback="_all" maxlength="1000" placeholder="Khách nói gì về căn này?"></textarea></div>';
        body.innerHTML = '<p class="tn-hint tn-feedback-sheet__intro">Lưu lại ý kiến của khách để tiện theo dõi sau buổi xem.</p>' + fields +
          '<p class="form-error" role="alert" data-err hidden></p><div class="sheet__actions"><button type="button" class="btn tn-btn--quiet" data-skip>Bỏ qua, chỉ ghi đã xem</button>' +
          (PF.inTelegram() ? '' : '<button type="button" class="btn btn--primary" data-save>Lưu phản hồi</button>') + '</div>';
        var err = body.querySelector('[data-err]'), areas = body.querySelectorAll('textarea[data-feedback]');
        function map() { var out = {}; areas.forEach(function (area) { if (area.value.trim()) out[area.getAttribute('data-feedback')] = area.value; }); return out; }
        function dirty() { return Object.keys(map()).length > 0; }
        function teardown() { sheetMain = null; PF.setClosingConfirm(false); App.refreshChrome(); }
        function submit(withFeedback) {
          if (saving) return;
          saving = true; err.hidden = true; PF.haptic.tap();
          var save = body.querySelector('[data-save]'); if (save) save.disabled = true;
          PF.setButtons({ main: { text: 'Lưu phản hồi', onClick: function () {}, disabled: true, loading: true } });
          API.doneViewing(v.id, withFeedback ? map() : null, key).then(function () {
            PF.haptic.success(); teardown(); sh.close(); UI.toast('Đã ghi buổi xem đã diễn ra'); handle.reload();
          }, function (e) {
            saving = false; if (save) save.disabled = false; PF.haptic.error(); err.textContent = vwErr(e); err.hidden = false;
            sheetMain = { text: 'Lưu phản hồi', onClick: function () { submit(true); } }; App.refreshChrome();
          });
        }
        areas.forEach(function (area) { area.addEventListener('input', function () { PF.setClosingConfirm(dirty()); }); });
        body.querySelector('[data-skip]').addEventListener('click', function () { submit(false); });
        var save = body.querySelector('[data-save]'); if (save) save.addEventListener('click', function () { submit(true); });
        sheetMain = { text: 'Lưu phản hồi', onClick: function () { submit(true); } }; App.refreshChrome();
        sh.box.querySelector('.icon-btn').addEventListener('click', teardown);
        sh.box.parentNode.addEventListener('click', function (e) { if (e.target === sh.box.parentNode) teardown(); });
        document.addEventListener('keydown', function onEsc(e) { if (e.key === 'Escape') { document.removeEventListener('keydown', onEsc); teardown(); } });
      });
    }
    ctx.el.addEventListener('click', function (e) {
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
      var b = e.target.closest('[data-act]'); if (!b) return;
      var act = b.getAttribute('data-act'), F = window.TrueNestForms;
      PF.haptic.tap();
      if (act === 'viewing') F.open('/viewings/new', { client_id: id, client_label: cname });
      else if (act === 'deal') F.open('/deals/new', { client_id: id, client_label: cname });
      else if (act === 'note') F.noteSheet(id, function () { UI.toast('Đã thêm ghi chú'); });
      else if (act === 'tpl') F.open('/tools/templates', { client_id: id });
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
      /* Existing handler contract: PF.confirm('Hủy khách này? ...') precedes API.cancelClient. */
      PF.confirm(`Hủy khách này? Khách chuyển sang Đã hủy, em vẫn giữ hồ sơ để ${UI.address()} xem lại.`, function (ok) {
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

  /* ---------- Lịch xem (cần Pro) ----------
   * GET /api/viewings -> { viewings[] (sắp tới: đã hẹn + chờ xác nhận), awaiting_feedback[] (đã qua giờ, chưa có kết quả) }.
   * Mỗi buổi: id, client_id, client_name, listing_ids, listing_titles[], scheduled_at, status (scheduled|pending|done|cancelled), status_vi, notes.
   * Nút theo trạng thái (luật nằm ở máy chủ; giao diện chỉ chọn nút nào hiện):
   *   pending trong tương lai : Xác nhận / Đổi giờ / Từ chối      pending đã quá giờ : chỉ Đổi giờ / Từ chối (xác nhận giờ đã qua bị từ chối)
   *   scheduled sắp tới       : Đã xem / Đổi giờ / Huỷ lịch        chưa có kết quả     : Đã xem / Khách không đến
   * Lỗi của máy chủ (error_vi) hiện nguyên văn; cảnh báo trùng giờ (warning_vi) hiện nguyên văn trong khung riêng. */
  function vwStatusPill(v) {
    var state = v.state || v.status;
    var key = state === 'pending' ? 'urgent' : state === 'done' ? 'open' : state === 'cancelled' ? 'rented' : 'soon';
    return UI.pill(v.status_label || v.status_vi || v.status || '', key, state === 'pending' ? 'clock' : '');
  }
  function vwErr(e) {
    return UI.errorText(e);
  }
  function vwTitleLine(v) {
    var titles = (v.listing_titles || []).map(function (t) { return titleOf({ title: t }); }), nl = (v.listing_ids || []).length;
    return [titles[0] ? titles[0] + (titles.length > 1 ? ' +' + (titles.length - 1) : '') : (nl ? nl + ' căn' : ''), clean(v.notes)].filter(Boolean).join(' · ');
  }
  function feedbackLines(v) {
    var map = v.feedback || {}, ids = v.listing_ids || [], titles = (v.listing_titles || []).map(function (t) { return titleOf({ title: t }); }), out = [];
    if (!ids.length && map._all) out.push('Nhận xét chung: ' + map._all);
    ids.forEach(function (id, i) {
      if (map[id]) out.push((titles[i] || 'Căn đã xem') + ': ' + map[id]);
    });
    return out.join(' · ');
  }
  App.route('/viewings', 'Lịch xem', function (ctx) {
    ctx.el.innerHTML = UI.tnPage('Lịch xem', '<div data-notice></div><div data-list></div>');
    var list = ctx.el.querySelector('[data-list]'), notice = ctx.el.querySelector('[data-notice]');
    var byId = {}, keys = {}, busy = {}, handle, sheetMain = null;
    function setNotice(text) {
      notice.innerHTML = text ? '<div class="tn-banner tn-banner--warn" role="status">' + I.alert(20) + '<div class="tn-banner__t"><b>Lưu ý</b>' + esc(text) + '</div></div>' : '';
    }
    function keyFor(id, act) { var k = id + ':' + act; if (!keys[k]) keys[k] = API.newKey(); return keys[k]; }
    function card(v, kind) {
      var acts = [], id = esc(v.id);
      function b(act, cls, icon, text) { return '<button type="button" class="tn-btn ' + cls + '" data-vw="' + act + '" data-id="' + id + '">' + I[icon](16) + text + '</button>'; }
      if (kind === 'pending') acts = [b('resched', 'tn-btn--soft', 'clock', 'Đổi giờ'), b('decline', 'tn-btn--danger', 'close', 'Từ chối')];
      if (kind === 'pending' && (!v.preferred_band || (v.band_hours || []).length)) acts.unshift(b('confirm', '', 'check', 'Xác nhận'));
      else if (kind === 'overdue') acts = [b('resched', 'tn-btn--soft', 'clock', 'Đổi giờ'), b('decline', 'tn-btn--danger', 'close', 'Từ chối')];
      else if (kind === 'await') acts = [b('done', 'tn-btn--soft', 'check', 'Đã xem'), b('noshow', 'tn-btn--danger', 'close', 'Khách không đến')];
      else if (kind === 'answered') acts = [b('done', 'tn-btn--soft', 'check', 'Ghi phản hồi')];
      else if (kind === 'past' && v.no_show && v.client_id) acts = [b('rebook', 'tn-btn--soft', 'calendar', 'Hẹn lại')];
      else if (kind !== 'past') {
        /* VIEWFUTURE: máy chủ chỉ nhận kết quả từ 15 phút trước giờ hẹn; chưa tới thì ẩn Đã xem. */
        var early = Number(v.scheduled_at) - Date.now() / 1000 > 900;
        acts = (early ? [] : [b('done', 'tn-btn--soft', 'check', 'Đã xem')]).concat([b('resched', 'tn-btn--soft', 'clock', 'Đổi giờ'), b('cancel', 'tn-btn--danger', 'close', 'Hủy lịch')]);
      }
      var who = esc(v.client_name || 'Khách');
      var name = v.client_id ? '<a href="/v2/clients/' + esc(encodeURIComponent(v.client_id)) + '" data-go="/clients/' + esc(encodeURIComponent(v.client_id)) + '" style="color:inherit">' + who + '</a>' : who;
      var when = UI.fmtDateTime(v.scheduled_at) + (kind === 'overdue' ? ' · đã quá giờ' : kind === 'await' ? ' · đã qua giờ hẹn' : '');
      return '<article class="tn-card tn-sh" data-card="' + id + '"><div class="tn-sh__top"><div class="tn-sh__t"><b>' + name + '</b><span class="tn-sh__sub">' + esc(when) + '</span>' +
        (vwTitleLine(v) ? '<span class="tn-sh__sub">' + esc(vwTitleLine(v)) + '</span>' : '') + '</div>' + vwStatusPill(v) + '</div>' +
        (feedbackLines(v) ? '<div class="tn-vw-feedback">' + esc(feedbackLines(v)) + '</div>' : '') +
        (acts.length ? '<div class="tn-sh__act ' + (acts.length === 3 ? 'tn-sh__act--3' : '') + '">' + acts.join('') + '</div>' : '') + '</article>';
    }
    function lock(id, on) { ctx.el.querySelectorAll('[data-card="' + id + '"] button').forEach(function (x) { x.disabled = on; }); }
    function run(v, act, call, okText) {
      if (busy[v.id]) return;
      busy[v.id] = true; lock(v.id, true); setNotice('');
      call(keyFor(v.id, act)).then(function (res) {
        busy[v.id] = false; delete keys[v.id + ':' + act]; PF.haptic.success(); UI.toast(okText);
        if (res && res.warning_vi) setNotice(res.warning_vi);
        handle.reload();
      }, function (e) {
        busy[v.id] = false; PF.haptic.error(); UI.toast(vwErr(e));
        if (e && (e.status === 409 || e.status === 404 || e.status === 400)) handle.reload(); else lock(v.id, false);
      });
    }
    function feedbackSheet(v) {
      UI.sheet(v.client_name || 'Khách', function (body, sh) {
        var ids = v.listing_ids || [], titles = (v.listing_titles || []).map(function (t) { return titleOf({ title: t }); }), key = API.newKey(), saving = false;
        var fields = ids.length ? ids.map(function (id, i) {
          return '<div class="field"><label for="fb-' + esc(id) + '">' + esc(titles[i] || 'Căn đã xem') + '</label><textarea id="fb-' + esc(id) + '" data-feedback="' + esc(id) + '" maxlength="1000" placeholder="Khách nói gì về căn này?"></textarea></div>';
        }).join('') : '<div class="field"><label for="fb-all">Nhận xét chung</label><textarea id="fb-all" data-feedback="_all" maxlength="1000" placeholder="Khách nói gì về căn này?"></textarea></div>';
        body.innerHTML = '<p class="tn-hint tn-feedback-sheet__intro">Lưu lại ý kiến của khách để tiện theo dõi sau buổi xem.</p>' + fields +
          '<p class="form-error" role="alert" data-err hidden></p><div class="sheet__actions"><button type="button" class="btn btn--primary" data-liked>👍 Khách thích</button><button type="button" class="btn tn-btn--quiet" data-skip>Bỏ qua, chỉ ghi đã xem</button>' +
          (PF.inTelegram() ? '' : '<button type="button" class="btn btn--primary" data-save>Lưu phản hồi</button>') + '</div>';
        var err = body.querySelector('[data-err]'), areas = body.querySelectorAll('textarea[data-feedback]');
        function map() { var out = {}; areas.forEach(function (area) { if (area.value.trim()) out[area.getAttribute('data-feedback')] = area.value; }); return out; }
        function dirty() { return Object.keys(map()).length > 0; }
        function teardown() { sheetMain = null; PF.setClosingConfirm(false); App.refreshChrome(); }
        function submit(withFeedback) {
          if (saving) return;
          saving = true; err.hidden = true; PF.haptic.tap();
          var save = body.querySelector('[data-save]'); if (save) save.disabled = true;
          PF.setButtons({ main: { text: 'Lưu phản hồi', onClick: function () {}, disabled: true, loading: true } });
          API.doneViewing(v.id, withFeedback ? map() : null, key).then(function () {
            PF.haptic.success(); teardown(); sh.close(); UI.toast('Đã ghi buổi xem đã diễn ra'); handle.reload();
          }, function (e) {
            saving = false; if (save) save.disabled = false; PF.haptic.error(); err.textContent = vwErr(e); err.hidden = false;
            sheetMain = { text: 'Lưu phản hồi', onClick: function () { submit(true); } }; App.refreshChrome();
          });
        }
        function submitLiked() {
          if (saving) return;
          saving = true; err.hidden = true; PF.haptic.tap();
          API.doneViewing(v.id, null, key, true).then(function () {
            PF.haptic.success(); teardown(); sh.close(); UI.toast('Đã ghi khách thích'); handle.reload();
          }, function (e) {
            saving = false; PF.haptic.error(); err.textContent = vwErr(e); err.hidden = false;
          });
        }
        areas.forEach(function (area) { area.addEventListener('input', function () { PF.setClosingConfirm(dirty()); }); });
        body.querySelector('[data-skip]').addEventListener('click', function () { submit(false); });
        body.querySelector('[data-liked]').addEventListener('click', submitLiked);
        var save = body.querySelector('[data-save]'); if (save) save.addEventListener('click', function () { submit(true); });
        sheetMain = { text: 'Lưu phản hồi', onClick: function () { submit(true); } }; App.refreshChrome();
        sh.box.querySelector('.icon-btn').addEventListener('click', teardown);
        sh.box.parentNode.addEventListener('click', function (e) { if (e.target === sh.box.parentNode) teardown(); });
        document.addEventListener('keydown', function onEsc(e) { if (e.key === 'Escape') { document.removeEventListener('keydown', onEsc); teardown(); } });
      });
    }
    /* Lịch khách đặt theo buổi: môi giới chọn giờ trong buổi (band_hours do máy chủ tính), "Giờ khác" mở Đổi giờ. */
    function hourSheet(v) {
      UI.sheet('Chọn giờ xem', function (body, sh) {
        var hrs = v.band_hours || [];
        body.innerHTML = '<p class="tn-hint" style="margin:0 0 8px">' + esc((v.client_name || 'Khách') + ' · khách chọn buổi ' + ({ morning: 'sáng', afternoon: 'chiều', evening: 'tối' }[v.preferred_band] || '') + ' ngày ' + UI.fmtDay(UI.dayKey(Number(v.scheduled_at))) + ' (giờ Việt Nam)') + '</p>' +
          '<div class="sheet__actions" style="flex-wrap:wrap">' + hrs.map(function (t) { return '<button type="button" class="btn btn--primary" data-hour="' + esc(t) + '">' + esc(t) + '</button>'; }).join('') +
          '<button type="button" class="btn" data-other>Giờ khác</button></div>';
        body.addEventListener('click', function (e) {
          if (e.target.closest('[data-other]')) { sh.close(); rescheduleSheet(v); return; }
          var btn = e.target.closest('[data-hour]'); if (!btn) return;
          var t = btn.getAttribute('data-hour'); sh.close();
          run(v, 'confirm', function (k) { return API.confirmViewing(v.id, k, t); }, 'Đã xác nhận lịch xem');
        });
      });
    }
    function rescheduleSheet(v) {
      UI.sheet('Đổi giờ xem', function (body, sh) {
        var today = UI.dayKey(Date.now() / 1000), dk = UI.dayKey(Number(v.scheduled_at)); if (dk < today) dk = today;
        body.innerHTML = '<p class="tn-hint" style="margin:0 0 8px">' + esc((v.client_name || 'Khách') + ' · giờ hiện tại ' + UI.fmtDateTime(v.scheduled_at) + ' (giờ Việt Nam)') + '</p>' +
          '<div class="field"><label for="rs-d">Ngày</label><input id="rs-d" type="date" min="' + esc(today) + '" value="' + esc(dk) + '"></div>' +
          '<div class="field"><label for="rs-t">Giờ</label><input id="rs-t" type="time" value="' + esc(UI.splitDT(v.scheduled_at).t) + '"></div>' +
          '<p class="form-error" role="alert" data-err hidden></p><div class="sheet__actions"><button type="button" class="btn" data-cancel>Đóng</button><button type="button" class="btn btn--primary" data-ok>Đổi giờ</button></div>';
        var d = body.querySelector('#rs-d'), t = body.querySelector('#rs-t'), err = body.querySelector('[data-err]'), ok = body.querySelector('[data-ok]'), key = API.newKey();
        function changed() { key = API.newKey(); err.hidden = true; }
        d.addEventListener('input', changed); t.addEventListener('input', changed);
        body.querySelector('[data-cancel]').addEventListener('click', sh.close);
        ok.addEventListener('click', function () {
          if (!d.value || !t.value) { err.textContent = 'Chọn ngày và giờ.'; err.hidden = false; PF.haptic.error(); return; }
          ok.disabled = true; err.hidden = true; PF.haptic.tap(); setNotice('');
          API.rescheduleViewing(v.id, d.value, t.value, key).then(function (res) {
            PF.haptic.success(); sh.close(); UI.toast('Đã đổi giờ xem');
            if (res && res.warning_vi) setNotice(res.warning_vi);
            handle.reload();
          }, function (e) {
            ok.disabled = false; PF.haptic.error(); err.textContent = vwErr(e); err.hidden = false;
            if (e && e.status === 409) handle.reload();
          });
        });
      });
    }
    ctx.el.addEventListener('click', function (e) {
      var bt = e.target.closest('[data-vw]'); if (!bt) return;
      var v = byId[bt.getAttribute('data-id')]; if (!v) return;
      var act = bt.getAttribute('data-vw');
      PF.haptic.tap();
      if (act === 'confirm') { if (v.preferred_band && (v.band_hours || []).length) hourSheet(v); else run(v, act, function (k) { return API.confirmViewing(v.id, k); }, 'Đã xác nhận lịch xem'); }
      else if (act === 'resched') rescheduleSheet(v);
      else if (act === 'done') feedbackSheet(v);
      else if (act === 'decline') PF.confirm(`Từ chối lịch xem này? Lịch chuyển sang Đã hủy, em vẫn giữ dòng để ${UI.address()} xem lại.`, function (ok) { if (ok) run(v, act, function (k) { return API.declineViewing(v.id, k); }, 'Đã từ chối lịch xem'); });
      else if (act === 'cancel') PF.confirm(`Hủy lịch xem này? Lịch chuyển sang Đã hủy, em vẫn giữ dòng để ${UI.address()} xem lại.`, function (ok) { if (ok) run(v, act, function (k) { return API.cancelViewing(v.id, false, k); }, 'Đã hủy lịch xem'); });
      else if (act === 'noshow') PF.confirm('Ghi khách không đến? Lịch chuyển sang Đã hủy với ghi chú Khách không đến.', function (ok) { if (ok) run(v, act, function (k) { return API.cancelViewing(v.id, true, k); }, 'Đã ghi khách không đến'); });
      else if (act === 'rebook') F.open('/viewings/new', { client_id: v.client_id, client_label: v.client_name || 'Khách' });
    });
    /* Khách đã trả lời S9 (máy chủ tính state = done) nhưng lịch còn lưu scheduled: nhãn Đã xem, ngoài nhóm chờ phản hồi, vẫn ghi phản hồi được. */
    function answeredOnly(v) { return v.status === 'scheduled' && v.state === 'done'; }
    handle = UI.load(list, function () { return API.viewings('all'); }, function (data) {
      var all = (data.viewings || []).slice(), aw = (data.awaiting_feedback || []).slice().sort(function (a, b) { return Number(b.scheduled_at) - Number(a.scheduled_at); }), awaiting = {};
      aw.forEach(function (v) { awaiting[v.id] = true; });
      var vs = all.filter(function (v) { return !awaiting[v.id] && !answeredOnly(v) && (v.status === 'scheduled' || v.status === 'pending'); }).sort(function (a, b) { return Number(a.scheduled_at) - Number(b.scheduled_at); });
      var past = all.filter(function (v) { return v.status === 'done' || v.status === 'cancelled' || answeredOnly(v); }).sort(function (a, b) { return Number(b.scheduled_at) - Number(a.scheduled_at); });
      if (!vs.length && !aw.length && !past.length) return '';
      byId = {}; vs.concat(aw, past).forEach(function (v) { byId[v.id] = v; });
      var nowSec = Date.now() / 1000, today = UI.dayKey(nowSec), week = 0, todayN = 0, nextToday = null;
      var pend = vs.filter(function (v) { return v.status === 'pending'; });
      var sched = vs.filter(function (v) { return v.status !== 'pending'; });
      vs.forEach(function (v) {
        var t = Number(v.scheduled_at);
        if (t < nowSec + 7 * 86400) week++;
        if (UI.dayKey(t) === today) { todayN++; if (!nextToday && t > nowSec && v.status !== 'pending') nextToday = v; }
      });
      var h = '<div class="tn-tiles" style="margin-top:12px">' +
        UI.statTile({ icon: 'clock', acc: 'orange', label: 'Chờ xác nhận', value: pend.length, hint: pend.length ? `khách đặt, chờ ${UI.address()}` : 'không có lịch chờ' }) +
        UI.statTile({ icon: 'calendar', acc: 'purple', label: 'Hôm nay', value: todayN, hint: nextToday ? 'kế tiếp ' + UI.splitDT(nextToday.scheduled_at).t : 'chưa có lịch' }) +
        UI.statTile({ icon: 'eye', acc: 'teal', label: '7 ngày tới', value: week, hint: 'buổi sắp tới' }) + '</div>';
      h += UI.countLine('<b>' + vs.length + ' lịch</b> sắp tới', UI.softLink('/viewings/new', 'calendarPlus', 'Đặt lịch'));
      /* Existing screen contract: "Chờ anh xác nhận"; rendered text uses the broker address. */
      if (pend.length) h += UI.sec(`Chờ ${UI.address()} xác nhận`, '<span class="tn-sec__n">' + pend.length + ' lịch</span>') + '<div class="tn-list">' +
        pend.map(function (v) { return card(v, Number(v.scheduled_at) < nowSec ? 'overdue' : 'pending'); }).join('') + '</div>';
      if (aw.length) h += UI.sec('Chưa ghi kết quả', '<span class="tn-sec__n">' + aw.length + ' lịch</span>') + '<div class="tn-list">' +
        aw.map(function (v) { return card(v, 'await'); }).join('') + '</div>';
      if (past.length) h += UI.sec('Đã qua', '<span class="tn-sec__n">' + past.length + ' lịch</span>') + '<div class="tn-list">' +
        past.map(function (v) { return card(v, answeredOnly(v) ? 'answered' : 'past'); }).join('') + '</div>';
      var groups = [], idx = {};
      sched.forEach(function (v) {
        var k = UI.dayKey(Number(v.scheduled_at));
        if (!(k in idx)) { idx[k] = groups.length; groups.push({ k: k, items: [] }); }
        groups[idx[k]].items.push(v);
      });
      groups.forEach(function (g) {
        h += UI.sec(UI.fmtDay(g.k) + (g.k === today ? ' · Hôm nay' : ''), '<span class="tn-sec__n">' + g.items.length + ' buổi</span>');
        h += '<div class="tn-list">' + g.items.map(function (v) { return card(v, 'scheduled'); }).join('') + '</div>';
      });
      if (vs.length) h += UI.sec('Biểu đồ') + UI.weekBars(vs);
      return h;
    }, {
      what: 'lịch xem', skeleton: listSkeleton(3, 4, 'time'),
      empty: UI.emptyState('calendar', 'Chưa có lịch xem sắp tới', 'Đặt lịch xem cho khách, hoặc đặt từ thẻ căn.',
        '<a class="tn-btn tn-btn--soft" href="/v2/viewings/new" data-go="/viewings/new">' + I.plus(16) + 'Đặt lịch xem</a>')
    });
    return { buttons: function () { return sheetMain ? { main: sheetMain } : {}; } };
  });

  /* ---------- Hoa hồng ---------- */
  function dealRow(d) {
    var sub = [titleOf({ title: d.listing_title }), UI.fmtDate(d.closed_at), clean(d.notes)].filter(Boolean).join(' · ');
    return UI.row({ to: '/deals/' + encodeURIComponent(d.id), avatar: d.client_name || 'Giao dịch', label: d.client_name || 'Giao dịch', sub: sub, pill: UI.pill(UI.fmtMoney(d.commission_vnd), d.paid ? 'open' : 'soon') });
  }
  function sumMoney(list) { return list.reduce(function (a, d) { return a + n0(d.commission_vnd); }, 0); }
  function dealDay(ts) { return new Date((Number(ts) + 7 * 3600) * 1000).toISOString().slice(0, 10); }
  /** 6 tháng gần nhất, trả về từ cũ đến mới bởi GET /api/deals?months=6. */
  function monthSeries(cur) {
    return API.deals(null, 6).then(function (data) {
      return (data.by_month || []).map(function (row) {
        var m = /^(\d{4})-(\d{2})$/.exec(String(row.month || ''));
        return { label: m ? 'T' + (+m[2]) : '', cur: row.month === cur.month, vnd: n0(row.total_commission_vnd) };
      });
    });
  }
  App.route('/deals', 'Hoa hồng', function (ctx) {
    ctx.el.innerHTML = UI.tnPage('Hoa hồng', '<div data-list style="padding-top:12px"></div>');
    var list = ctx.el.querySelector('[data-list]');
    UI.load(list, function () { return API.deals(); }, function (data) {
      var closed = data.closed || [], pending = data.negotiating || [];
      var m = String(data.month || '').split('-');
      var showFee = data.fee_paid_vnd !== null && data.fee_owed_vnd !== null;
      // Số lớn = tổng hoa hồng MỌI deal trong tháng (month_total của máy chủ, giống bot). paid = đã trả phí sàn cho TrueNest (admin duyệt biên lai).
      var label = 'Tổng hoa hồng các giao dịch · ' + (m.length === 2 ? 'tháng ' + m[1] + '/' + m[0] : 'tháng này');
      /* Nút chỉ hiện khi dữ liệu đã tải được (nằm trong render): gói bị khoá Pro, lỗi mạng, hết phiên đều không có nút. */
      var h = '<p style="margin:0 0 16px"><a class="tn-btn tn-btn--soft" href="/v2/deals/new" data-go="/deals/new">' + I.plus(16) + 'Ghi nhận giao dịch</a></p>' +
        '<div class="tn-card tn-sum">' + UI.tile('card', 'green', 40, 22) + '<div><div class="tn-hint">' + esc(label) + '</div><div class="tn-num tn-sum__v">' + UI.fmtMoney(data.month_total) + '</div></div></div>';
      if (!closed.length && !pending.length) return h + UI.emptyState('wallet', 'Chưa có giao dịch trong tháng', 'Bấm Ghi nhận giao dịch ở trên khi chốt được một căn.');
      if (showFee) h += '<div class="tn-tiles tn-tiles--2" style="margin-top:8px">' +
        UI.statTile({ icon: 'check', acc: 'green', label: 'Phí sàn đã trả', value: UI.fmtMoney(data.fee_paid_vnd), hint: closed.length + ' deal · hoa hồng ' + UI.fmtMoney(sumMoney(closed)) }) +
        UI.statTile({ icon: 'clock', acc: 'orange', label: 'Phí sàn còn nợ', value: UI.fmtMoney(data.fee_owed_vnd), hint: pending.length + ' deal · hoa hồng ' + UI.fmtMoney(sumMoney(pending)) }) + '</div>';
      h += UI.sec('6 tháng gần nhất', '<span class="tn-sec__n">triệu đồng</span>') + '<div data-chart>' + UI.skWrap(UI.skCard(60)) + '</div>';
      if (closed.length) h += UI.sec(showFee ? 'Đã trả phí sàn' : 'Đã chốt', '<span class="tn-sec__n">' + closed.length + '</span>') + UI.rows(closed.map(dealRow));
      if (pending.length) h += UI.sec(showFee ? 'Còn nợ phí sàn' : 'Đang xử lý', '<span class="tn-sec__n">' + pending.length + '</span>') + UI.rows(pending.map(dealRow));
      return h;
    }, {
      what: 'hoa hồng', skeleton: UI.skWrap(UI.skCard(40) + gap(UI.skTiles(2)) + gap(UI.skRows(4, 'av'))),
      empty: UI.emptyState('wallet', 'Chưa có giao dịch', 'Bấm Ghi nhận giao dịch ở trên khi chốt được một căn.'),
      onData: function (data) {
        var chart = list.querySelector('[data-chart]'); if (!chart) return;
        UI.load(chart, function () { return monthSeries(data); }, function (series) {
          var total = 0; series.forEach(function (s) { total += s.vnd; });
          var h = '<div class="tn-card tn-chart"><div class="tn-chart__hd"><b>Hoa hồng mọi deal theo tháng</b><span class="tn-hint">tổng ' + UI.fmtMoney(total) + '</span></div>';
          if (!total) return h + UI.note('wallet', 'Chưa có deal nào trong 6 tháng gần nhất.') + '</div>';
          return h + UI.bars(series.map(function (s) {
            return { label: s.label, cur: s.cur, value: s.vnd / 1e6, text: s.vnd ? UI.fmtMoney(s.vnd).replace('tr', '') : '0' };
          }), 'Hoa hồng mọi deal mỗi tháng, tổng ' + UI.fmtMoney(total)) + '</div>';
        }, { what: 'biểu đồ hoa hồng', skeleton: UI.skWrap(UI.skCard(60)), errorHtml: UI.blockError });
      }
    });
    return { buttons: function () { return {}; } };
  });

  App.route('/deals/:id', 'Sửa hoa hồng', function (ctx) {
    var id = ctx.params.id, deal = null, saving = false, key = API.newKey();
    ctx.el.innerHTML = UI.tnPage('Sửa hoa hồng', '<div data-detail></div>');
    var box = ctx.el.querySelector('[data-detail]');
    function lockedText(d) {
      return d.paid ? 'Deal này đã trả phí sàn nên không sửa hoặc xóa được. Cần chỉnh thì nhắn admin ạ.' :
        'Bill của deal này đang chờ admin duyệt. Chờ admin xong hoặc nhắn admin ạ.';
    }
    function values() {
      return { commission_amount: box.querySelector('[name=commission_amount]').value,
        closed_date: box.querySelector('[name=closed_date]').value,
        notes: box.querySelector('[name=notes]').value };
    }
    function bodyForChanges() {
      var v = values(), body = {};
      var amount = window.TrueNestForms.moneyParse(v.commission_amount).value;
      if (amount !== String(deal.commission_vnd)) body.commission_amount = amount;
      var oldDay = dealDay(deal.closed_at);
      if (v.closed_date !== oldDay) body.closed_date = v.closed_date;
      if (v.notes !== (deal.notes || '')) body.notes = v.notes;
      return body;
    }
    function render(d) {
      deal = d;
      var locked = !d.can_edit;
      if (locked) {
        box.innerHTML = '<div class="tn-card" role="status">' + UI.note('lock', lockedText(d)) + '</div>' + UI.rows([
          UI.row({ avatar: d.client_name || 'Khách', label: d.client_name || 'Khách', sub: [titleOf({ title: d.listing_title }), UI.fmtDate(d.closed_at)].filter(Boolean).join(' · '), pill: UI.pill(UI.fmtMoney(d.commission_vnd), d.paid ? 'open' : 'soon') })
        ]);
        App.refreshChrome(); return;
      }
      var day = dealDay(d.closed_at);
      box.innerHTML = '<div class="tn-card tn-id"><div class="tn-id__top">' + UI.avatar(d.client_name || 'Khách', 48) + '<div class="tn-id__t"><h1>' + esc(d.client_name || 'Giao dịch') + '</h1><div class="tn-hint">' + esc([titleOf({ title: d.listing_title }), UI.fmtDate(d.closed_at)].filter(Boolean).join(' · ')) + '</div></div></div></div>' +
        '<div class="tn-sec"><span>Thông tin deal</span></div><div class="tn-fg"><div class="tn-fr"><label class="tn-fr__lb" for="edit-commission"><span>Hoa hồng nhận được (đồng)</span></label><input id="edit-commission" name="commission_amount" type="text" inputmode="decimal" autocomplete="off" pattern="[0-9.,]*" data-money value="' + esc(window.TrueNestForms.moneyFormat(d.commission_vnd)) + '"></div><div class="tn-fr"><label class="tn-fr__lb" for="edit-closed-date"><span>Ngày chốt</span></label><input id="edit-closed-date" name="closed_date" type="date" inputmode="text" autocomplete="off" lang="vi" class="tn-dt" data-ph="Chọn ngày" value="' + esc(day) + '"></div><div class="tn-fr"><label class="tn-fr__lb" for="edit-notes"><span>Ghi chú</span></label><textarea id="edit-notes" name="notes" rows="3">' + esc(d.notes || '') + '</textarea></div></div>' +
        '<button type="button" class="tn-btn tn-btn--danger" data-delete>Xóa deal</button>';
      box.querySelector('[name=commission_amount]').addEventListener('change', function () { window.TrueNestForms.moneyCommit(this); });
      box.querySelector('[data-delete]').addEventListener('click', function () {
        PF.haptic.tap(); PF.confirm('Xóa deal này? Thao tác không thể hoàn tác và admin sẽ được báo.', function (ok) {
          if (!ok) return;
          API.cancelDeal(id, key).then(function (res) {
            PF.haptic.success();
            if (res.ask_client_status && res.client) showStatusQuestion(res.client); else App.replace('/deals');
          }, showError);
        });
      });
      App.refreshChrome();
    }
    function showError(e) {
      PF.haptic.error();
      if (e.status === 409) { box.innerHTML = '<div class="tn-card" role="alert">' + UI.note('lock', UI.errorText(e)) + '</div>'; App.refreshChrome(); return; }
      UI.toast(UI.errorText(e));
    }
    function showStatusQuestion(client) {
      box.innerHTML = '<div class="tn-card"><b>Đã xóa deal ✓</b><p>Khách ' + esc(client.name || 'này') + ' đang là Đã thuê. Đổi lại thành:</p><div class="tn-list"><button class="tn-btn tn-btn--soft" data-status="negotiating">Đang đàm phán</button><button class="tn-btn tn-btn--soft" data-status="deposited">Đã cọc</button><button class="tn-btn tn-btn--soft" data-status="keep">Giữ nguyên</button></div></div>';
      box.addEventListener('click', function (e) { var b = e.target.closest('[data-status]'); if (!b) return; PF.haptic.tap(); var status = b.getAttribute('data-status'); if (status === 'keep') { App.replace('/deals'); return; } API.updateClient(client.id, { status: status }).then(function () { PF.haptic.success(); App.replace('/deals'); }, showError); });
      App.refreshChrome();
    }
    UI.load(box, function () { return API.deals(); }, function (data) {
      var all = (data.closed || []).concat(data.negotiating || []), found = all.filter(function (d) { return d.id === id; })[0];
      if (!found) return UI.notFoundState('deals');
      deal = found;
      return '<div data-ready></div>';
    }, { what: 'deal', notFound: 'deals', skeleton: UI.skWrap(UI.skCard(60) + gap(UI.skCard(120))), errorHtml: UI.blockError,
      onData: function () { if (deal) render(deal); } });
    return { buttons: function () { return deal && deal.can_edit ? { main: { text: saving ? 'Đang lưu…' : 'Lưu thay đổi', disabled: saving, onClick: function () { var body = bodyForChanges(); if (!Object.keys(body).length) { UI.toast('Chưa có thay đổi để lưu.'); return; } saving = true; App.refreshChrome(); API.updateDeal(id, body, key).then(function (res) { saving = false; key = API.newKey(); PF.haptic.success(); render(res); UI.toast('Đã sửa ✓'); }, function (e) { saving = false; App.refreshChrome(); showError(e); }); } } } : {}; } };
  });

  /* ---------- Trang đã chia sẻ ----------
   * GET /api/shares[?client_id=] -> shares[]: token, title, client_name, listing_count, view_count, booking_count, created_at, expires_at, cancelled, expired.
   * Trang đã huỷ hoặc hết hạn vẫn hiện (nhãn Đã huỷ / Hết hạn, mờ, không còn nút mở hay sao chép). Huỷ: POST /api/share/<token>/cancel (hỏi lại trước). */
  function shareStateLabel(s) { return s.cancelled ? 'Đã hủy' : s.expired ? 'Hết hạn' : ''; }
  function shareCard(s, duplicateTitle) {
    var tok = esc(s.token), off = !!(s.cancelled || s.expired), label = shareStateLabel(s);
    var sub = duplicateTitle
      ? [s.created_at ? 'tạo ' + UI.fmtDateTime(s.created_at) : '', n0(s.listing_count) + ' căn'].filter(Boolean).join(' · ')
      : [s.client_name ? 'cho ' + s.client_name : '', s.created_at ? 'tạo ' + UI.fmtDate(s.created_at) : ''].filter(Boolean).join(' · ');
    var acts = off ? '' : '<div class="tn-sh__act tn-sh__act--3"><button type="button" class="tn-btn tn-btn--soft" data-share="open" data-token="' + tok + '">' + I.share(16) + 'Mở trang</button>' +
      '<button type="button" class="tn-btn tn-btn--soft" data-share="copy" data-token="' + tok + '">' + I.link(16) + 'Sao chép</button>' +
      '<button type="button" class="tn-btn tn-btn--danger" data-share="cancel" data-token="' + tok + '">' + I.close(16) + 'Hủy trang</button></div>';
    return '<article class="tn-card tn-sh' + (off ? ' is-off' : '') + '" data-share-card="' + tok + '"><div class="tn-sh__top">' + UI.tile('nodes', off ? 'orange' : 'teal', 36, 20) +
      '<div class="tn-sh__t"><b>' + esc(s.title || 'Trang chia sẻ') + '</b><span class="tn-hint">' + esc(sub || ' ') + '</span></div>' +
      (off ? UI.pill(label, 'rented') : UI.pill(n0(s.listing_count) + ' căn', 'open')) + '</div>' +
      '<div class="tn-sh__st"><span>' + I.eye(14) + '<b>' + n0(s.view_count) + '</b> lượt xem</span><span>' + I.calendarPlus(14) + '<b>' + n0(s.booking_count) + '</b> đặt lịch</span>' + (off ? '<span>' + n0(s.listing_count) + ' căn</span>' : '') + '</div>' +
      acts + '</article>';
  }
  App.route('/shares', 'Trang đã chia sẻ', function (ctx) {
    ctx.el.innerHTML = UI.tnPage('Trang đã chia sẻ', '<div data-list></div><div data-bkzone>' + UI.sec('Khách đặt lịch xem qua trang chia sẻ') + '<div data-bk></div></div>');
    var list = ctx.el.querySelector('[data-list]'), bk = ctx.el.querySelector('[data-bk]'), handle, keys = {}, busy = {};
    var link = UI.failLink(list, ctx.el.querySelector('[data-bkzone]'));   // cả hai khối cùng lỗi (401 / mạng): chỉ hiện lỗi một lần
    UI.bindCalls(bk);
    var bkLoad = UI.load(bk, function () { return API.shareBookings(); }, function (data) { return UI.bookingRows(data.items); }, link.b({
      what: 'khách đặt xem', skeleton: UI.skWrap(UI.skRows(2, 'av')), errorHtml: UI.blockError,
      empty: '<div class="tn-card">' + UI.note('calendar', 'Chưa có khách đặt lịch xem. Khi khách đặt lịch từ trang chia sẻ, thông tin sẽ hiển thị tại đây.') + '</div>'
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
      var b = e.target.closest('[data-share]'); if (!b) return;
      PF.haptic.tap();
      var tok = b.getAttribute('data-token'), act = b.getAttribute('data-share');
      if (act === 'open') PF.openLink('/s/' + tok);
      else if (act === 'cancel') cancelShare(tok, b);
      else copyLink(PF.absUrl('/s/' + tok));
    });
    handle = UI.load(list, function () { return API.shares(); }, function (data) {   // link.a(...) bọc opts ở cuối
      var ss = data.shares || [];
      if (!ss.length) return '';
      var titleCounts = {};
      ss.forEach(function (s) { var title = s.title || 'Trang chia sẻ'; titleCounts[title] = (titleCounts[title] || 0) + 1; });
      var views = 0, books = 0, live = 0, off = 0;
      ss.forEach(function (s) { views += n0(s.view_count); books += n0(s.booking_count); if (s.cancelled || s.expired) off++; else live++; });
      var h = '<div class="tn-tiles" style="margin-top:12px">' +
        UI.statTile({ icon: 'nodes', acc: 'teal', label: 'Trang', value: live, hint: off ? 'đang mở · ' + off + ' đã hủy hoặc hết hạn' : 'đang mở' }) +
        UI.statTile({ icon: 'eye', acc: 'blue', label: 'Lượt xem', value: views, hint: 'tất cả trang' }) +
        UI.statTile({ icon: 'calendarPlus', acc: 'purple', label: 'Đặt lịch', value: books, hint: 'từ khách xem trang' }) + '</div>';
      h += UI.countLine('<b>' + ss.length + ' trang</b>');
      return h + '<div class="tn-list">' + ss.map(function (s) { return shareCard(s, titleCounts[s.title || 'Trang chia sẻ'] > 1); }).join('') + '</div>';
    }, link.a({
      what: 'các trang đã chia sẻ', skeleton: UI.skWrap(UI.skTiles(3) + gap(UI.skCard(40)) + gap(UI.skCard(40))),
      empty: UI.emptyState('share', 'Chưa chia sẻ trang nào', 'Bấm Chia sẻ trên thẻ căn để tạo trang gửi cho khách.',
        '<a class="tn-btn tn-btn--soft" href="/v2/listings" data-go="/listings">Mở danh sách căn</a>')
    }));
    return { buttons: function () { return {}; } };
  });

  /* ---------- Yêu cầu đang tìm (XBROKER2 R2B) ---------- */
  /* trial = { allowed, remaining (-1 = không giới hạn), required_tier } của máy chủ */
  function xbTrial(data) {
    var tr = data.trial || {}, needName = tr.required_tier === 'premium' ? 'Premium' : 'cao hơn';
    if (tr.allowed === false) return '<div class="tn-card" style="margin-top:10px" role="alert">' + UI.noteHtml('lock', 'Đã hết lượt thử trả lời yêu cầu. Cần gói ' + esc(needName) + ' để tiếp tục trả lời. <a href="/v2/profile/upgrade" data-go="/profile/upgrade" style="color:var(--c-accent)">Xem các gói ›</a>') + '</div>';
    if (tr.allowed === true && Number(tr.remaining) >= 0) return '<div class="tn-card" style="margin-top:10px">' + UI.note('clock', 'Còn ' + Number(tr.remaining) + ' lượt thử trả lời yêu cầu.') + '</div>';
    return '';
  }
  function xbRow(r) {
    var bits = [], urg = r.urgency === 'urgent', mine = n0(r.my_count), fit = n0(r.match_count);
    var bed = r.bedrooms !== null && r.bedrooms !== undefined && r.bedrooms !== '' ? Number(r.bedrooms) : null;
    if (bed !== null) bits.push(bed === 0 ? 'Studio' : bed + 'PN');
    if (r.district) bits.push(r.district);
    var title = bits.join(' · ') || clean(r.summary) || 'Yêu cầu', to = '/xbroker/' + encodeURIComponent(r.id);
    var price = r.budget_max ? 'đến ' + UI.fmtPrice(r.budget_max) : '';
    var days = n0(r.days_left);
    var l2 = (urg ? '<span class="tn-lack">' + UI.ICON.alert(14) + 'Gấp</span>' : '<span>Từ môi giới khác</span>') + '<span>còn ' + days + ' ngày</span>';
    var l3 = '<span>' + (mine ? '<span class="tn-sent">' + UI.ICON.check(14) + 'Đã gửi ' + mine + ' căn</span>' : fit + ' căn hợp') + '</span><span>' + n0(r.proposed_total) + '/' + n0(r.cap || 15) + ' căn đã đề xuất</span>';
    return '<a class="tn-cr" style="--sep:76px" href="/v2' + to + '" data-go="' + to + '">' + UI.avatar(bed === null ? 'Y' : (bed === 0 ? 'S' : String(bed)), 44) +
      '<span class="tn-cr__b"><span class="tn-ln tn-ln1"><span>' + esc(title) + '</span>' + (price ? '<span class="tn-pr">' + esc(price) + '</span>' : '') + '</span>' +
      '<span class="tn-ln tn-ln2">' + l2 + '</span><span class="tn-ln tn-ln3">' + l3 + '</span></span></a>';
  }
  function xbX2(list) {
    var fit = list.filter(function (r) { return !n0(r.my_count); }), sent = list.filter(function (r) { return n0(r.my_count); });
    var h = '';
    if (fit.length) h += UI.sec('Phù hợp với danh mục cho thuê · ' + fit.length) + '<div class="tn-grp">' + fit.map(xbRow).join('') + '</div>';
    if (sent.length) h += UI.sec('Đã đề xuất · ' + sent.length) + '<div class="tn-grp">' + sent.map(xbRow).join('') + '</div>';
    return h + '<div class="tn-fnote">Sắp xếp theo thời gian đăng. Tên và số điện thoại của khách không được hiển thị.</div>';
  }

  App.route('/xbroker', 'Yêu cầu đang tìm', function (ctx) {
    ctx.el.innerHTML = UI.tnPage('Yêu cầu đang tìm', '<div data-list></div>');
    var list = ctx.el.querySelector('[data-list]'), holding = false, holdError = '', loader;
    loader = UI.load(list, function () { return API.xbroker(); }, function (data) {
      var all = data.requests || [];
      if (!all.length) return '';
      /* XBROKER2 R2B: yêu cầu x2 vẽ kiểu dòng chat, nhóm "Hợp với kho" / "Đã đề xuất"; yêu cầu cũ (nhóm Telegram) giữ nguyên bên dưới. */
      var x2 = all.filter(function (r) { return r.x2; }), rs = all.filter(function (r) { return !r.x2; });
      var xh = x2.length ? xbX2(x2) : '';
      if (!rs.length) return xh + xbTrial(data);
      var urgent = rs.filter(function (r) { return r.urgency === 'urgent'; }).length;
      var open = rs.filter(function (r) { return n0(r.response_count) < n0(r.max_responders); }).length;
      var h = '<div class="tn-tiles" style="margin-top:12px">' +
        UI.statTile({ icon: 'link', acc: 'blue', label: 'Yêu cầu', value: rs.length, hint: 'từ broker khác' }) +
        UI.statTile({ icon: 'alert', acc: 'red', label: 'Gấp', value: urgent, hint: urgent ? 'cần trả lời sớm' : 'không có yêu cầu gấp' }) +
        UI.statTile({ icon: 'users', acc: 'green', label: 'Còn chỗ', value: open, hint: 'chưa đủ người trả lời' }) + '</div>';
      h += xbTrial(data);
      h += UI.countLine('<b>' + rs.length + ' yêu cầu</b>');
      if (holdError) h += '<div class="tn-banner tn-banner--warn" role="alert" style="margin:10px 0">' + UI.ICON.alert(20) + '<div class="tn-banner__t"><b>Chưa giữ được chỗ</b>' + esc(holdError) + '</div></div>';
      return xh + h + UI.rows(rs.map(function (r) {
        var urg = r.urgency === 'urgent', bits = [];
        if (r.bedrooms !== null && r.bedrooms !== undefined && r.bedrooms !== '') bits.push(Number(r.bedrooms) === 0 ? 'Studio' : r.bedrooms + 'PN');
        if (r.budget_max) bits.push('đến ' + UI.fmtPrice(r.budget_max));
        if (r.district) bits.push(r.district);
        var title = clean(r.summary) || bits.join(' · ') || 'Yêu cầu';
        var sub = [r.summary && bits.length ? bits.join(' · ') : '', n0(r.response_count) + '/' + n0(r.max_responders) + ' broker đã trả lời'].filter(Boolean);
        var pill = urg ? UI.pill('Gấp', 'urgent') : '';
        if (r.has_slot) sub.push(r.answered ? 'Đã gửi căn' : 'Đang giữ chỗ' + (r.slot_minutes_left != null ? ' · còn ' + Number(r.slot_minutes_left) + ' phút' : ''));
        sub = sub.join(' · ');
        var row = UI.row({ to: '/xbroker/' + encodeURIComponent(r.id), icon: 'link', label: title, sub: sub, pill: pill });
        return !r.has_slot && !r.answered ? UI.rowAct({ to: '/xbroker/' + encodeURIComponent(r.id), icon: 'link', label: title, sub: sub, pill: pill }, '<button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-hold="' + esc(r.id) + '">Giữ chỗ</button>') : row;
      }));
    }, {
      what: 'yêu cầu từ broker khác', skeleton: listSkeleton(3, 4, 'tile'),
      empty: UI.emptyState('link', 'Chưa có yêu cầu nào', 'Bot sẽ nhắn khi có yêu cầu khớp với căn đang có, nếu bật thông báo Khách khớp căn đang có.',
        '<a class="tn-btn tn-btn--soft" href="/v2/profile/notifications" data-go="/profile/notifications">Cài đặt thông báo</a>')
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

  /* ---------- Hồ sơ và gói dịch vụ: hồ sơ, giới thiệu và các lối vào liên quan ---------- */
  var TIER = { free: 'Miễn phí', premium: 'Premium' };
  function bar3(label, pct) { return '<div class="tn-lg2"><span>' + esc(label) + '</span><b>' + esc(pct == null ? '—' : Math.round(pct) + '%') + '</b></div>' + UI.meter(pct == null ? 0 : pct, label); }
  App.route('/profile', 'Hồ sơ', function (ctx) {
    ctx.el.innerHTML = UI.tnPage('Hồ sơ', '<div data-b="me" style="padding-top:12px"></div>' + '<div data-zref>' + UI.sec('Giới thiệu bạn bè') + '<div data-b="ref"></div></div>' + UI.sec('Hồ sơ') + '<div data-b="prefs"></div>');
    var q = function (k) { return ctx.el.querySelector('[data-b=' + k + ']'); };
    var link = UI.failLink(q('me'), ctx.el.querySelector('[data-zref]'));   // hồ sơ và giới thiệu cùng lỗi (401 / mạng): chỉ hiện lỗi một lần
    var profileLoad = UI.load(q('me'), function () { return API.profile(); }, function (p) {   // link.a(...) bọc opts ở cuối
      var s = p.stats || {}, score = p.score == null ? null : Math.round(n0(p.score));
      var key = score == null ? 'rest' : score >= 80 ? 'open' : score >= 50 ? 'soon' : 'urgent';
      var exp = p.tier && p.tier !== 'free' && p.tier_expires_at ? ' · đến ' + UI.fmtDate(p.tier_expires_at) : '';
      var h = '<div class="tn-card tn-id"><div class="tn-id__top">' + UI.avatar(p.name || 'Môi giới', 56) + '<div class="tn-id__t"><h1>' + esc(p.name || 'Môi giới') + '</h1>' +
        '<div class="tn-id__pills">' + UI.pill('Gói ' + (TIER[p.tier] || p.tier || ''), 'open') + '</div><div class="tn-hint">' + esc((p.phone || 'Chưa có số điện thoại') + exp) + '</div></div></div></div>';
      h += UI.sec('Điểm uy tín') + '<div class="tn-card tn-chart tn-chart--row">' +
        UI.donut({ segs: [{ key: key, v: score || 0 }, { key: 'rest', v: Math.max(100 - (score || 0), 0) }], center: score == null ? '—' : score, centerLabel: '/100', aria: 'Điểm uy tín ' + (score == null ? 'chưa có' : score + ' trên 100') }) +
        '<div class="tn-legend tn-legend--bars">' + bar3('Độ đầy đủ của tin đăng (60%)', p.completeness == null ? null : n0(p.completeness)) + bar3('Độ mới của tin (40%)', p.freshness == null ? null : n0(p.freshness)) + (n0(p.false_refresh_reports) > 0 ? '<div class="tn-hint">Trừ ' + (n0(p.false_refresh_reports) * 10) + ' điểm do báo sai trạng thái</div>' : '') + '</div></div>';
      h += '<div class="tn-tiles" style="margin-top:10px">' +
        UI.statTile({ icon: 'building', acc: 'blue', label: 'Căn đang đăng', value: n0(s.active_listings), hint: 'trên ' + n0(s.total_listings) + ' căn' }) +
        UI.statTile({ icon: 'check', acc: 'green', label: 'Căn đã thuê', value: n0(s.rented_listings), hint: 'đã chốt' }) +
        UI.statTile({ icon: 'eye', acc: 'purple', label: 'Lượt xem', value: n0(s.share_views), hint: 'trang chia sẻ' }) + '</div>';
      return h;
    }, link.a({ what: 'hồ sơ', skeleton: UI.skWrap('<div class="tn-card tn-id"><div class="tn-id__top">' + UI.sb('56px', 56, 'border-radius:50%;flex:none') + '<div style="flex:1">' + UI.sb('50%', 18) + UI.sb('35%', 14, 'margin-top:8px') + '</div></div></div>' + gap(UI.skCard(60)) + gap(UI.skTiles(3))) }));
    var refLoad = UI.load(q('ref'), function () { return API.referral(); }, function (r) {
      var inv = n0(r.invited), ok = n0(r.qualified), need = n0(r.needed);
      return '<div class="tn-card tn-ref"><div class="tn-ref__top">' + UI.tile('userPlus', 'orange', 36, 20) + '<div class="tn-ref__t"><b>Mời bạn bè dùng TrueNest</b><span class="tn-hint">Đã mời ' + inv + ' · đủ điều kiện ' + ok + '/' + need + '</span></div></div>' +
        UI.meter(need ? ok / need * 100 : 0, 'Tiến độ giới thiệu') +
        (r.link ? '<button type="button" class="tn-btn tn-btn--soft tn-ref__btn" data-copy="' + esc(r.link) + '">' + I.link(16) + 'Sao chép liên kết mời</button>' : '') + '</div>';
    }, link.b({ what: 'thông tin giới thiệu', skeleton: UI.skWrap(UI.skCard(30)), errorHtml: UI.blockError }));
    link.onRetry(refLoad.reload);
    q('prefs').innerHTML = UI.rows([
      UI.row({ to: '/profile/edit', icon: 'pencil', label: 'Sửa hồ sơ', sub: 'Tên, số điện thoại, Zalo, Facebook, cách xưng hô' }),
      UI.row({ to: '/xbroker', icon: 'link', label: 'Yêu cầu đang tìm' }),
      UI.row({ to: '/tools', icon: 'wrench', label: 'Công cụ' }),
      UI.row({ to: '/help', icon: 'help', label: 'Hướng dẫn' })
    ]);
    ctx.el.addEventListener('click', function (e) {
      var b = e.target.closest('[data-copy]'); if (!b) return;
      PF.haptic.tap();
      copyLink(b.getAttribute('data-copy'));
    });
    return { buttons: function () { return {}; } };
  });
})();
