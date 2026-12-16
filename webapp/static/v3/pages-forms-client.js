/* TrueNest v3 N4 lượt A: thêm khách (F4 /clients/new) và sửa khách (F5 /clients/:id/edit).
 * Dữ liệu và luật chép y v2 (Khanh 23/11): ô Số điện thoại, ngân sách tùy chọn, thú cưng là ô chữ, có ô "Dán tin khách".
 * Khung form: v3/forms3.js. Liên kết qua TrueNestUI3.href. Dữ liệu chỉ qua TrueNestAPI. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, F = window.TrueNestForms,
    F3 = window.TrueNestForms3, U3 = window.TrueNestUI3, I = UI.ICON, esc = UI.esc;
  /* BROKER-EN nhom 4b (Khanh duyet 09/12): moi chu cua form khach qua T(); hang cap module chi giu chu Viet, dich luc ve; gia tri gui len van la chu Viet. */
  var T = UI.T || function (s, o) { return o ? String(s).replace(/\{(\w+)\}/g, function (m, k) { return k in o ? String(o[k]) : m; }) : String(s); }, TN = UI.TN || function (s, n, o) { return T(s, Object.assign({ n: n }, o || {})); };
  var TK = UI.TK || function (vi, key, o) { return T(vi, o); }, SV = UI.sv || function (x) { return x; }, MONEY_EN = UI.moneyEn || function (x) { return x; };
  var CLIENT_BEDS = F3.CLIENT_BEDS, URG = [['urgent', 'Gấp'], ['normal', 'Bình thường'], ['low', 'Thấp']];
  var s = F3.s, num = F3.num, money = F3.money, codeOptions = F3.codeOptions;
  /* BEDS4 (Khanh 09/12): chip 4PN+ mo hang phu 4 / 5 / 6 / 7+; cac N+ loai tru nhau. */
  var BEDS_MORE = {
    main: '4+', options: [['4+', '4'], ['5+', '5'], ['6+', '6'], ['7+', '7+']],
    title: T('Ít nhất bao nhiêu phòng?'),
    note: function (n) { return T('Chọn {n} nghĩa là khách nhận căn từ {n} phòng ngủ trở lên.', { n: n }); },
    mainLabel: function (value) { return T('{n}PN+', { n: String(value).replace(/\+$/, '') }); }   /* vi: «5PN+», en: «5+ beds» */
  };

  /* CLIENTREAD2 (Khanh 28/11): Liên hệ khác, Tòa ưu tiên, Không nhận là danh sách chữ, mỗi dòng một mục. */
  function lines(list) { return (list || []).filter(Boolean).join('\n'); }
  function buildingsOf(areas) { return (areas || []).map(function (a) { return a && (a.building || (a.level === 'building' ? a.name : '')); }).filter(Boolean); }

  /* ---------- ô "Dán tin khách" + nút Đọc tin ---------- */
  function clientPasteBox(m, formApi, meta) {
    var host = m.el.querySelector('[data-body]');
    if (!host) return;
    host.insertAdjacentHTML('afterbegin', '<div class="tn-fg"><div class="tn-fr"><label class="tn-fr__lb" for="client-paste-text">' + esc(T('Dán tin khách')) + '</label><textarea id="client-paste-text" data-paste-text maxlength="4096" rows="4" placeholder="' + esc(T('Dán tin của khách')) + '"></textarea><p class="tn-fr__hint" data-paste-message></p><button type="button" class="tn-btn tn-btn--soft" data-paste-read>' + esc(T('Đọc tin')) + '</button><div data-paste-state="idle" hidden></div></div></div>');
    var box = host.querySelector('[data-paste-text]'), button = host.querySelector('[data-paste-read]');
    var message = host.querySelector('[data-paste-message]');
    function acceptedLine(list) { return T('Khu đọc được: {areas}. Chọn quận ở ô Khu vực để thay.', { areas: list.join(', ') }); }
    if (!box || !button) return;
    box.value = meta.text || '';
    function setState(value, text) {
      var liveState = m.el.querySelector('[data-paste-state]'), liveMessage = m.el.querySelector('[data-paste-message]'), liveButton = m.el.querySelector('[data-paste-read]');
      if (liveState) liveState.setAttribute('data-paste-state', value);
      if (liveMessage) liveMessage.textContent = (meta.accepted && meta.accepted.length ? acceptedLine(meta.accepted) + ' ' : '') + (text || '');
      if (liveButton) liveButton.disabled = value === 'loading';
    }
    function fill(res) {
      var f = (res && res.fields) || {}, r = f.requirements || {}, any = false;
      function put(name, value) { if (value !== undefined && value !== null && value !== '' && !(Array.isArray(value) && !value.length)) { formApi.set(name, value); any = true; } }
      function putAreas(req) { var a = (req.accepted_areas || []).filter(Boolean); if (!a.length && req.district) a = [req.district]; put('accepted_areas', a); }
      put('phone', f.phone); put('budget_min', r.min_price); put('budget_max', r.max_price);
      put('accepted_bedrooms', r.accepted_bedrooms); putAreas(r); put('ward', r.ward); put('property_type', r.property_type);
      put('move_in_date', r.move_in_date); put('pets', r.pets); put('lease_months', r.lease_months);
      put('want_amenities', r.want_amenities); put('want_views', r.want_views); put('want_lease_type', r.want_lease_type);
      put('needs_foreigner_ok', r.needs_foreigner_ok ? true : null); put('needs_ev', r.needs_ev ? true : null);
      var lists = { contacts: lines(r.contacts), preferred_buildings: lines(r.preferred_buildings), excluded_buildings: lines(buildingsOf(r.excluded_areas)) };
      meta.lists = {};
      Object.keys(lists).forEach(function (k) { if (lists[k]) { meta.lists[k] = true; put(k, lists[k]); } });
      if (any) { put('name', f.name); put('requirements_raw', f.requirements_raw); put('urgency', f.urgency); put('gender', r.gender); }
      meta.accepted = r.accepted_areas || []; meta.approx = !!r.budget_approx; meta.max = r.max_price;
      if (meta.accepted.length) message.textContent = acceptedLine(meta.accepted);
      if (!any) { setState('empty', T('Không đọc được khu, ngân sách hay số phòng từ tin này. Điền tay các ô dưới.')); return; }
      formApi.refresh(); setState('done', T('Đã điền sẵn từ tin nhắn. Kiểm tra lại rồi bấm Lưu khách.'));
    }
    var reading = false;
    button.addEventListener('click', function () {
      if (reading) return;   /* nút đang tắt + câu «Đang đọc…» đã hiện */
      var text = box.value.trim();
      if (!text) { PF.haptic.error(); setState('empty', T('Chưa có tin để đọc. Dán tin nhắn của khách vào ô trên.')); return; }
      reading = true; PF.haptic.tap();
      meta.text = text; setState('loading', T('Đang đọc…'));
      API.parseClient(text).then(function (res) { reading = false; PF.haptic.success(); fill(res); }).catch(function (e) {
        reading = false; PF.haptic.error();
        if (!(e && e.status === 401)) setState('error', UI.errorText(e) + ' ' + T('Bấm Đọc tin để thử lại.'));
        if (e && e.status === 401) formApi.setSessionError(e);
      });
    });
  }

  /* ---------- các nhóm trường ---------- */
  /* BROKER-EN 4b: dich tieu de nhom, nhan, chu mo, goi y, chip luc ve. Gia tri luu (ma chip, 'male'/'female', 'urgent'...) khong doi. */
  function trOpts(list) { return (list || []).map(function (o) { return [o[0], T(o[1])]; }); }
  function trSections(secs) {
    secs.forEach(function (sec) {
      sec.title = T(sec.title);
      sec.fields.forEach(function (f) {
        if (f.label) f.label = (f.name === 'district' || f.name === 'accepted_areas') ? TK(f.label, f.label + '|client') : T(f.label);
        if (f.placeholder) f.placeholder = f.type === 'money' ? MONEY_EN(f.placeholder) : T(f.placeholder);
        if (f.hint) f.hint = T(f.hint);
        if (f.name === 'gender') f.options = f.options.map(function (o) { return [o[0], TK(o[1], o[1] + '|gender')]; });
        else if (typeof f.options === 'function') { var fo = f.options; f.options = function () { return trOpts(fo.apply(this, arguments)); }; }
        else if (Array.isArray(f.options)) f.options = trOpts(f.options);
      });
    });
    return secs;
  }
  /* Chip quận: danh sách quận chuẩn + các khu khách đang nhận mà không nằm trong danh sách (để không mất khu nào). */
  function areaChipOptions(selected) {
    var list = F3.districtOpts();
    (selected || []).forEach(function (a) { if (a && a !== F3.ANY_AREA && !list.some(function (o) { return o[0] === a; })) list.push([a, a]); });
    return [[F3.ANY_AREA, T('Khu nào cũng được')]].concat(list);   // AREACHIPS2: chip loại trừ đầu danh sách
  }
  function clientSections(edit) {
    var need = [
      { name: 'budget_min', label: 'Ngân sách tối thiểu', type: 'money', optional: true, placeholder: '10tr' },
      { name: 'budget_max', label: 'Ngân sách tối đa', type: 'money', optional: true, placeholder: '15tr' },
      { name: 'accepted_bedrooms', uiName: 'bedrooms', label: 'Số phòng ngủ', type: 'chips', multi: true, options: CLIENT_BEDS, bedsMore: BEDS_MORE, extraOptions: function (v, all) { var labels = (all && all.bedroom_choice_labels) || []; return (v || []).filter(function (x) { return !CLIENT_BEDS.some(function (o) { return String(o[0]) === String(x); }); }).map(function (x) { var i = (all.accepted_bedrooms || []).map(String).indexOf(String(x)); return [x, labels[i] || String(x)]; }); } },
      /* AREACHIPS (Khanh 16/12): form Sửa khách chọn NHIỀU quận bằng chip (accepted_areas); form Thêm khách giữ ô chọn một quận. */
      /* AREACHIPS2 (Khanh 16/12): cả form Thêm và Sửa chọn NHIỀU quận bằng chip + chip loại trừ «Khu nào cũng được» (không giới hạn quận). */
      { name: 'accepted_areas', label: 'Khu vực (quận)', type: 'chips', multi: true, optional: true, exclusive: F3.ANY_AREA, options: function (values) { return areaChipOptions(values && values.accepted_areas); } },
      { name: 'ward', label: 'Phường/xã', type: 'select', options: F3.wardOpts, keep: function () { return edit; }, dependsOn: 'accepted_areas', optional: true, placeholder: 'Chọn phường/xã…' },
      { name: 'preferred_buildings', label: 'Tòa ưu tiên', type: 'textarea', optional: true, rows: 2, maxlength: 1000, placeholder: 'Sun Ponte\nThe Filmore', hint: 'Mỗi dòng một tòa.' },
      { name: 'excluded_buildings', label: 'Không nhận tòa', type: 'textarea', optional: true, rows: 2, maxlength: 1000, placeholder: 'Hiyori', hint: 'Căn trong các tòa này không được gợi ý cho khách.' },
      { name: 'property_type', label: 'Loại nhà', type: 'chips', options: function () { return codeOptions('property_type'); } },
      { name: 'move_in_date', label: 'Ngày dọn vào', type: 'date' },
      { name: 'pets', label: 'Thú cưng', type: 'text', maxlength: 100, placeholder: '1 mèo / không nuôi' },
      { name: 'lease_months', label: 'Thuê bao lâu (tháng)', type: 'number', placeholder: '12' },
      { name: 'want_lease_type', label: 'Loại thuê', type: 'chips', optional: true, options: function () { return codeOptions('lease_type'); } },
      { name: 'want_amenities', label: 'Tiện ích cần có', type: 'chips', multi: true, optional: true, options: function () { return codeOptions('amenities'); } },
      { name: 'want_views', label: 'View cần có', type: 'chips', multi: true, optional: true, options: function () { return codeOptions('view'); } },
      { name: 'needs_foreigner_ok', label: 'Khách nước ngoài', type: 'chips', optional: true, options: [[true, 'Có'], [false, 'Không']] },
      { name: 'needs_ev', label: 'Có xe điện', type: 'chips', optional: true, options: [[true, 'Có'], [false, 'Không']] },
      { name: 'requirements_raw', label: 'Yêu cầu khác', type: 'textarea', optional: true, rows: 3, maxlength: 4096, placeholder: 'Gần biển, chỗ đậu ô tô' }
    ];
    var secs = [
      { title: 'Liên hệ', fields: [
        { name: 'name', label: 'Tên khách', type: 'text', required: true, maxlength: 100, placeholder: 'Tên gọi' },
        { name: 'phone', label: 'Số điện thoại', type: 'tel', optional: true, placeholder: '09xx xxx xxx' },
        { name: 'gender', label: 'Giới tính', type: 'chips', options: [['male', 'Nam'], ['female', 'Nữ']], optional: true },
        { name: 'contacts', label: 'Liên hệ khác', type: 'textarea', optional: true, rows: 2, maxlength: 1000, placeholder: 'Telegram @ten\nZalo 0905…', hint: 'Mỗi dòng một kênh.' }
      ] },
      { title: 'Nhu cầu', fields: need },
      { title: 'Mức khẩn', fields: [{ name: 'urgency', label: 'Mức độ ưu tiên', type: 'chips', options: URG, noClear: true }] }
    ];
    /* options để trống: form sửa điền từ statuses máy chủ trả theo chi tiết khách */
    if (edit) secs.push({ title: 'Trạng thái', fields: [{ name: 'status', label: 'Trạng thái khách', type: 'select', options: [], placeholder: 'Chọn…' }] });
    return trSections(secs);
  }
  var CLIENT_NUMS = { bedrooms: 1, lease_months: 1 };
  var CLIENT_WANT_LISTS = { want_amenities: 1, want_views: 1 }, CLIENT_WANT_FLAGS = { needs_foreigner_ok: 1, needs_ev: 1 };
  function clientBody(values, changed, edit) {
    var out = {}, names = edit ? changed : Object.keys(values);
    names.forEach(function (n) {
      var v = values[n], empty = v === '' || v == null;
      if (n === 'accepted_areas') {
        /* AREACHIPS: gửi cả danh sách khu đầy đủ và district nhất quán (1 khu = khu đó, còn lại rỗng), y cách bot lưu. */
        var order = F3.districtOpts().map(function (o) { return o[0]; }), list = (v || []).filter(function (a) { return a && a !== F3.ANY_AREA; });
        function at(a) { var i = order.indexOf(a); return i < 0 ? 99 : i; }
        if (!edit && !list.length) return;   // form Thêm khách, «Khu nào cũng được»: không gửi gì = máy chủ lưu rỗng (không giới hạn quận)
        out.accepted_areas = edit ? list.slice().sort(function (a, b) { return at(a) - at(b); }) : list;   // form Thêm: giữ thứ tự bấm/đọc tin (như v2)
        if (edit || list.length === 1) out.district = list.length === 1 ? list[0] : '';   // form Thêm với nhiều khu: không gửi district (= rỗng)
        return;
      }
      if (empty || (Array.isArray(v) && !v.length && CLIENT_WANT_LISTS[n])) { if (n === 'accepted_bedrooms') out.accepted_bedrooms = []; else if (CLIENT_WANT_LISTS[n]) out[n] = []; else if (CLIENT_WANT_FLAGS[n]) out[n] = false; else if (n === 'want_lease_type') out[n] = null; else if (edit && n !== 'lease_months' && n !== 'name' && n !== 'urgency' && n !== 'status') out[n] = ''; return; }
      if (n === 'budget_min' || n === 'budget_max') out[n] = money(v);
      else if (n === 'accepted_bedrooms') {
        out.accepted_bedrooms = v.slice().map(function (x) { return typeof x === 'string' && /^\d+$/.test(x) ? Number(x) : x; }).sort(function (a, b) { function key(x) { var i = CLIENT_BEDS.map(function (o) { return String(o[0]); }).indexOf(String(x)); return i < 0 ? 99 : i; } return key(a) - key(b); });
      }
      else if (CLIENT_NUMS[n]) out[n] = num(v);
      else if (CLIENT_WANT_FLAGS[n]) out[n] = v === true || v === 'true';
      else if (CLIENT_WANT_LISTS[n]) out[n] = v.slice();
      else out[n] = typeof v === 'string' ? v.trim() : v;
    });
    return out;
  }

  /* ---------------------------------------------------------------- F4 /clients/new */
  App.route('/clients/new', T('Thêm khách'), function (ctx) {
    var m = F3.mount(ctx), dupApi = null, formApi = null;
    var pasteMeta = { accepted: [], approx: false, max: null };
    m.el.addEventListener('click', function (e) {
      if (!e.target.closest || !e.target.closest('[data-dup-new]') || !dupApi) return;
      PF.haptic.tap(); dupApi.submit({ duplicate_action: 'new' });
    });
    formApi = F3.create(m, {
      polish: true, title: T('Thêm khách'), mainText: 'Lưu khách', what: 'form thêm khách', sections: clientSections(false),
      values: { urgency: 'normal', accepted_areas: [F3.ANY_AREA] },
      load: function () {
        var areaReady = function () { if (formApi) formApi.refreshField('ward'); };
        areaReady.session = function (e) { if (formApi) formApi.setSessionError(e); };
        F3.loadAreaOptionsForForm(areaReady);
        return F3.loadListingCodes().then(function () { return { values: { urgency: 'normal', accepted_areas: [F3.ANY_AREA] } }; });
      },
      afterPaint: function () { if (!m.el.querySelector('[data-paste-text]')) clientPasteBox(m, formApi, pasteMeta); },
      build: function (values) {
        var body = clientBody(values, null, false);
        /* ô do tin dán điền mà môi giới đã xóa: gửi rỗng để máy chủ không đọc lại từ tin dán */
        Object.keys(pasteMeta.lists || {}).forEach(function (k) { if (!(k in body)) body[k] = ''; });
        if (pasteMeta.max != null && String(values.budget_max || '') !== String(pasteMeta.max)) body.budget_approx = false;
        else if (pasteMeta.approx) body.budget_approx = true;
        return body;
      },
      send: function (body, key, extra) {
        /* "Vẫn tạo mới" gửi lại đúng thân cũ + duplicate_action:'new' với CÙNG Idempotency-Key (lần 409 không được lưu nên mã còn trống). */
        if (extra && extra.duplicate_action) body.duplicate_action = extra.duplicate_action;
        return API.createClient(body, key);
      },
      onConflict: function (e, api) {
        if (e.status !== 409 || e.code !== 'duplicate_client') return false;
        var d = e.data || {}, cs = d.candidates || [], host = m.el.querySelector('[data-banner]');
        api.banner('warn', T('Có thể trùng khách'), UI.errorText(e));
        host.insertAdjacentHTML('beforeend', '<div data-dup>' + (cs.length ? '<p class="tn-hint v3-dup__t">' + esc(T('Bấm vào một khách để mở khách đó.')) + '</p>' + U3.rows(cs.map(function (c) {
          return U3.row({ to: '/clients/' + encodeURIComponent(c.id), avatar: c.name || T('Khách'), label: c.name || T('Khách'), sub: c.phone || T('Chưa có số điện thoại'), pill: F.clientPill(c) });
        })) : '') + '<p class="v3-dup__b"><button type="button" class="tn-btn tn-btn--soft" data-dup-new>' + I.plus(16) + esc(T('Vẫn tạo khách mới')) + '</button></p></div>');
        try { host.scrollIntoView({ block: 'start', behavior: 'smooth' }); } catch (x) { /* bỏ qua */ }
        dupApi = api;
        return true;
      },
      renderDone: function (res) {
        var c = res.client || {};
        return F.doneCard('check', 'green', T('Đã lưu khách'), esc(T('{name} đã nằm trong danh sách khách.', { name: c.name || T('Khách mới') })), F3.noticeBox(SV(res.notice_vi)));
      },
      doneButtons: function (res, api) {
        return { main: { text: T('Xem khách'), onClick: function () { App.replace('/clients/' + encodeURIComponent(res.id)); } },
          secondary: { text: T('Thêm khách khác'), onClick: function () { api.reset(); } } };
      }
    });
    return formApi;
  });

  /* ---------------------------------------------------------------- F5 /clients/:id/edit */
  App.route('/clients/:id/edit', T('Sửa khách'), function (ctx) {
    var m = F3.mount(ctx), id = ctx.params.id, notes = [], secs = clientSections(true), statusField = secs[secs.length - 1].fields[0];
    var formApi = null;
    function askDeal(res) {
      var c = res.client || {};
      F.open('/deals/new', { client_id: id, client_label: c.name || '' });
    }
    function notesHtml() {
      return '<div class="tn-fg"><div class="v3-fg__t">' + esc(T('Ghi chú')) + '</div><div class="tn-text v3-notes">' + (notes.length ? notes.map(function (l) { return '<p class="tn-text__n">' + esc(l) + '</p>'; }).join('') : '<p class="tn-hint">' + esc(T('Chưa có ghi chú.')) + '</p>') + '</div>' +
        '<p class="v3-dup__b"><button type="button" class="tn-btn tn-btn--soft" data-note>' + I.plus(16) + esc(T('Thêm ghi chú')) + '</button></p></div>';
    }
    formApi = F3.create(m, {
      polish: true, title: T('Sửa khách'), mainText: 'Lưu thay đổi', what: 'thông tin khách', notFound: 'clients', requireChange: true, showChanged: true, dirtyLine: true,
      sections: secs, footer: notesHtml,
      load: function () {
        var areaReady = function () { if (formApi) formApi.refreshField('ward'); };
        areaReady.session = function (e) { if (formApi) formApi.setSessionError(e); };
        F3.loadAreaOptionsForForm(areaReady);
        return Promise.all([F3.loadListingCodes(), API.client(id)]).then(function (parts) {
          var c = parts[1];
          notes = c.notes_list || [];
          /* Trạng thái do máy chủ trả (statuses: [{status, label}]); trạng thái cũ không còn được ghi thì hiện kèm "(cũ)". */
          /* AREACHIPS: chip quận bắt đầu từ danh sách khu đang nhận; khách cũ chỉ có một quận thì từ quận đó. */
          var areas = (c.accepted_areas || []).filter(Boolean);
          if (!areas.length && c.district) areas = [c.district];
          if (!areas.length) areas = [F3.ANY_AREA];
          statusField.options = (c.statuses || []).map(function (x) { return [x.status, T(x.label)]; });
          /* Đã hủy không có trong danh sách chọn: ô chỉ nhắc dùng nút Mở lại khách ở trang khách. */
          statusField.placeholder = c.closed ? T('Đã hủy. Dùng Mở lại khách ở trang khách') : T('Chọn…');
          if (c.status && !c.closed && !statusField.options.some(function (o) { return o[0] === c.status; })) statusField.options.push([c.status, T('{status} (cũ)', { status: T(c.status_vi || c.status) })]);
          return { values: {
            name: s(c.name), phone: s(c.phone), budget_min: s(c.budget_min || ''), budget_max: s(c.budget_max || ''), accepted_bedrooms: (c.accepted_bedrooms || []).map(function (x) { return x === 0 ? 'studio' : String(x); }), bedroom_choice_labels: c.bedroom_choice_labels || [], accepted_areas: areas, ward: s(c.ward), property_type: s(c.property_type), move_in_date: s(c.move_in_date), pets: s(c.pets), lease_months: s(c.lease_months), want_amenities: c.want_amenities || [], want_views: c.want_views || [], want_lease_type: s(c.want_lease_type), needs_foreigner_ok: !!c.needs_foreigner_ok, needs_ev: !!c.needs_ev, urgency: s(c.urgency) || 'normal',
            requirements_raw: s(c.requirements_raw), gender: s(c.gender), status: s(c.status),
            contacts: lines(c.contacts), preferred_buildings: lines(c.preferred_buildings), excluded_buildings: lines(c.excluded_buildings) } };
        });
      },
      build: function (values, changed) { return { fields: clientBody(values, changed, true) }; },
      send: function (body) { return API.updateClient(id, body.fields); },
      renderDone: function (res) {
        var n = (res.updated || []).length, c = res.client || {};
        return F.doneCard('check', 'green', n ? T('Đã lưu thay đổi') : T('Không có gì đổi'), n ? TN('Đã cập nhật {n} mục của khách.', n) : UI.addressText(T('Những giá trị __ADDRESS__ nhập giống bản đang có.')), F3.noticeBox(SV(res.notice_vi))) +
          /* Lời mời ghi hoa hồng nằm ngay trong nội dung: ngoài Telegram (không có showConfirm) đây là chỗ hỏi; trong Telegram afterDone hỏi bằng showConfirm và gỡ khối này khi đã trả lời. */
          (res.ask_commission ? '<div class="tn-card tn-text v3-ask" data-comm role="group" aria-label="' + esc(UI.T('Ghi nhận giao dịch')) + '"><b>' + esc(UI.T('Ghi nhận giao dịch cho khách này?')) + '</b>' +
            '<p class="tn-hint v3-ask__t">' + esc(T('{name} vừa chuyển sang {status}.', { name: c.name || T('Khách'), status: T(c.status_vi || 'trạng thái đã chốt') })) + '</p>' +
            '<p class="v3-ask__b"><button type="button" class="tn-btn" data-comm-yes>' + I.wallet(16) + esc(UI.T('Ghi nhận giao dịch')) + '</button><button type="button" class="tn-btn tn-btn--soft" data-comm-no>' + esc(T('Để sau')) + '</button></p></div>' : '');
      },
      afterDone: function (res, body) {
        if (!res.ask_commission) return;
        var box = body.querySelector('[data-comm]');
        function answer(yes) {
          if (box && box.parentNode) box.parentNode.removeChild(box);
          box = null;
          if (yes) askDeal(res);
        }
        body.addEventListener('click', function (e) {
          if (!box || !e.target.closest) return;
          if (e.target.closest('[data-comm-yes]')) { PF.haptic.tap(); answer(true); }
          else if (e.target.closest('[data-comm-no]')) { PF.haptic.select(); answer(false); }
        });
        if (PF.inTelegram()) PF.confirm(UI.T('Ghi nhận giao dịch cho khách này?'), function (ok) { if (box) answer(ok); });
      },
      doneButtons: function () { return { main: { text: T('Xong'), onClick: function () { App.back(); } } }; }
    });
    m.el.addEventListener('click', function (e) {
      if (!e.target.closest('[data-note]')) return;
      PF.haptic.tap();
      F.noteSheet(id, function (t) {
        notes = notes.concat([t]);
        var host = m.el.querySelector('[data-note]');
        if (host) { var sec = host.closest('p').previousElementSibling; if (sec) sec.innerHTML = notes.map(function (l) { return '<p class="tn-text__n">' + esc(l) + '</p>'; }).join(''); }
      });
    });
    return formApi;
  });
})();
