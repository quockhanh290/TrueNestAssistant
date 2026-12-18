/* TrueNest v2 - bốn form ghi: thêm/sửa căn, thêm/sửa khách, đặt lịch xem, ghi nhận hoa hồng.
 * Dựng bằng forms.js (khung form dùng chung) và API ghi ở api2.js. Hợp đồng lệnh ghi: docs/design/api-writes-2026-10-17.md,
 * đối chiếu với mã thật webapp/api.py và webapp/api_clients_deals.py (khác biệt được ghi ở báo cáo).
 *   /listings/new           POST /api/listings            { fields }                         MainButton "Lưu căn"
 *   /listings/:id/edit      PUT  /api/listing/<id>        { fields: chỉ trường đã đổi }      "Lưu thay đổi" (tắt khi chưa đổi)
 *   /clients/new            POST /api/clients             thân phẳng                         "Lưu khách"
 *   /clients/:id/edit       PUT  /api/client/<id>         { fields }; ghi chú: POST /api/client/<id>/notes { note }   "Lưu thay đổi"
 *   /viewings/new           POST /api/viewings            { client_id, listing_ids?, date, time, notes? }   "Đặt lịch"
 *   /deals/new              POST /api/deals               { client_id, listing_id?, commission_amount, closed_date, notes? }   "Lưu hoa hồng"
 *   /profile/edit           PUT  /api/profile             { name | phone | zalo | facebook | pronoun } mỗi lần một trường   "Lưu hồ sơ"
 */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, F = window.TrueNestForms, I = UI.ICON, esc = UI.esc;

  /* A real fixed node (rather than a pseudo-element) keeps scrolled content
   * behind the Telegram top controls on every route, including the hub. */
  if (window.document && window.document.body && window.document.createElement && !window.document.querySelector('.tn-safe-top-cover')) {
    var safeTopCover = window.document.createElement('div');
    safeTopCover.className = 'tn-safe-top-cover';
    safeTopCover.setAttribute('aria-hidden', 'true');
    window.document.body.appendChild(safeTopCover);
  }

  /* ---------- hằng và tiện ích ---------- */
  var DISTRICTS = (function () {   // server meta tn-districts (cities.py); [] when absent
    try {
      var meta = window.document.querySelector('meta[name="tn-districts"]');
      var list = meta ? JSON.parse(meta.getAttribute('content') || '[]') : [];
      return Array.isArray(list) ? list : [];
    } catch (e) { return []; }
  })();
  var BEDS = [['0', 'Studio'], ['1', '1PN'], ['2', '2PN'], ['3', '3PN'], ['4', '4PN+']];
  var CLIENT_BEDS = [['studio', 'Studio'], ['1', '1PN'], ['2', '2PN'], ['3', '3PN'], ['4+', '4PN+']];
  var BATHS = [['1', '1'], ['2', '2'], ['3', '3'], ['4', '4']];
  var LISTING_CODES = window.TrueNestListingCodes || {};
  var listingCodesRequest = null;
  var AREA_OPTIONS = { districts: DISTRICTS, wards: [] };
  var areaOptionsRequest = null;
  function loadListingCodes() {
    if (Object.keys(LISTING_CODES).length) return Promise.resolve(LISTING_CODES);
    if (!listingCodesRequest) listingCodesRequest = API.listingCodes().then(function (fields) {
      LISTING_CODES = fields || {}; window.TrueNestListingCodes = LISTING_CODES; return LISTING_CODES;
    }, function (e) { listingCodesRequest = null; throw e; });
    return listingCodesRequest;
  }
  function loadAreaOptions() {
    if (AREA_OPTIONS.wards.length) return Promise.resolve(AREA_OPTIONS);
    if (!areaOptionsRequest) areaOptionsRequest = API.areaOptions().then(function (data) {
      AREA_OPTIONS = data && Array.isArray(data.wards) ? data : { districts: DISTRICTS, wards: [] };
      return AREA_OPTIONS;
    }, function (e) { areaOptionsRequest = null; throw e; });
    return areaOptionsRequest;
  }
  function loadAreaOptionsForForm(onReady) {
    return loadAreaOptions().catch(function (e) {
      if (e && e.status === 401) return Promise.reject(e);
      AREA_OPTIONS = { districts: DISTRICTS, wards: [] };
      return AREA_OPTIONS;
    }).then(function (data) {
      if (onReady) { try { onReady(data); } catch (e) { /* area catalog must not reject the form */ } }
      return data;
    }).catch(function (e) {
      if (e && e.status === 401 && onReady && onReady.session) onReady.session(e);
      return null;
    });
  }
  function codeOptions(field) {
    var table = LISTING_CODES[field] || {};
    return Object.keys(table).map(function (code) { return [code, (table[code] && table[code].vi) || code]; });
  }
  var FURN = [['full', 'Đầy đủ'], ['basic', 'Cơ bản'], ['empty', 'Không']];
  var FURN_MAP = { full: 'full', fully_furnished: 'full', basic: 'basic', semi_furnished: 'basic', empty: 'empty', none: 'empty', unfurnished: 'empty' };
  var BALCONY = [['north', 'Bắc'], ['northeast', 'Đông Bắc'], ['east', 'Đông'], ['southeast', 'Đông Nam'], ['south', 'Nam'], ['southwest', 'Tây Nam'], ['west', 'Tây'], ['northwest', 'Tây Bắc']];
  function amenitySuggestions() { return codeOptions('amenities'); }
  var HIGHLIGHT_SUGGESTIONS = ['View biển', 'Gần biển', 'Mới 100%', 'Mới bàn giao'];
  var URG = [['urgent', 'Gấp'], ['normal', 'Bình thường'], ['low', 'Thấp']];
  /* Danh sách trạng thái khách KHÔNG viết cứng ở đây: máy chủ trả statuses [{status, label}] cùng chi tiết khách (webapp/api_clients_deals.py). */
  var NOTE_MAX = 4000;   // = db/client_rules.py (notes 4000 ký tự)
  /** Màu nhãn trạng thái khách: chỉ thuộc bộ trạng thái cố định (open / soon / rented). Đã huỷ và đã chốt thì xám. */
  var CLIENT_PILL = { new: 'open', sent: 'open', pending_viewing: 'soon', scheduled: 'soon', viewed: 'soon', negotiating: 'soon', deposited: 'soon', viewing: 'soon', contracted: 'rented', rented: 'rented', cancelled: 'rented' };

  function today() { return UI.dayKey(Date.now() / 1000); }   // ngày theo giờ Việt Nam
  function s(v) { return v == null ? '' : String(v); }
  function num(v) { var t = String(v).trim().replace(',', '.'); var n = Number(t); return t !== '' && isFinite(n) ? n : String(v).trim(); }
  function money(v) { return F.moneyParse(v).value; }
  function districtOpts(extra) {
    var l = DISTRICTS.slice(); if (extra && l.indexOf(extra) < 0) l.push(extra);
    return l.map(function (d) { return [d, d]; });
  }
  function wardOpts(values, current) {
    var district = values && values.district;
    var list = AREA_OPTIONS.wards.filter(function (w) { return !district || (w.districts || []).indexOf(district) >= 0; });
    var out = list.map(function (w) { return [w.name, w.label || w.name]; });
    return out;
  }

  function clientPasteBox(ctx, formApi, meta) {
    var host = ctx.el.querySelector('[data-body]');
    if (!host) return;
    host.insertAdjacentHTML('afterbegin', '<div class="tn-fg"><div class="tn-fr"><label class="tn-fr__lb" for="client-paste-text">Dán tin nhắn của khách</label><textarea id="client-paste-text" data-paste-text maxlength="5000" rows="4" placeholder="Dán tin nhắn của khách vào đây"></textarea><p class="tn-fr__hint" data-paste-message></p><button type="button" class="tn-btn tn-btn--soft" data-paste-read>Đọc tin</button><div data-paste-state="idle" hidden></div></div></div>');
    var box = host.querySelector('[data-paste-text]'), button = host.querySelector('[data-paste-read]');
    var message = host.querySelector('[data-paste-message]');
    if (!box || !button) return;
    box.value = meta.text || '';
    function setState(value, text) {
      var liveState = ctx.el.querySelector('[data-paste-state]'), liveMessage = ctx.el.querySelector('[data-paste-message]'), liveButton = ctx.el.querySelector('[data-paste-read]');
      if (liveState) liveState.setAttribute('data-paste-state', value);
      if (liveMessage) liveMessage.textContent = (meta.accepted && meta.accepted.length ? 'Khu đọc được: ' + meta.accepted.join(', ') + '. Chọn quận ở ô Khu vực để thay. ' : '') + (text || '');
      if (liveButton) liveButton.disabled = value === 'loading';
    }
    function fill(res) {
      var f = (res && res.fields) || {}, r = f.requirements || {}, any = false;
      function put(name, value) { if (value !== undefined && value !== null && value !== '' && !(Array.isArray(value) && !value.length)) { formApi.set(name, value); any = true; } }
      put('phone', f.phone); put('budget_min', r.min_price); put('budget_max', r.max_price);
      put('accepted_bedrooms', r.accepted_bedrooms); put('district', r.district); put('ward', r.ward); put('property_type', r.property_type);
      put('move_in_date', r.move_in_date); put('pets', r.pets); put('lease_months', r.lease_months);
      put('want_amenities', r.want_amenities); put('want_views', r.want_views); put('want_lease_type', r.want_lease_type);
      put('needs_foreigner_ok', r.needs_foreigner_ok ? true : null); put('needs_ev', r.needs_ev ? true : null);
      if (any) { put('name', f.name); put('requirements_raw', f.requirements_raw); put('urgency', f.urgency); put('gender', r.gender); }
      meta.accepted = r.accepted_areas || []; meta.approx = !!r.budget_approx; meta.max = r.max_price;
      if (meta.accepted.length) message.textContent = 'Khu đọc được: ' + meta.accepted.join(', ') + '. Chọn quận ở ô Khu vực để thay.';
      if (!any) { setState('empty', 'Không đọc được khu, ngân sách hay số phòng từ tin này. Điền tay các ô dưới.'); return; }
      formApi.refresh(); setState('done', 'Đã điền sẵn từ tin nhắn. Kiểm tra lại rồi bấm Lưu khách.');
    }
    button.addEventListener('click', function () {
      var text = box.value.trim();
      if (!text) { setState('empty', 'Chưa có tin để đọc. Dán tin nhắn của khách vào ô trên.'); return; }
      meta.text = text; setState('loading', 'Đang đọc…');
      API.parseClient(text).then(fill).catch(function (e) {
        if (!(e && e.status === 401)) setState('error', UI.errorText(e) + ' Bấm Đọc tin để thử lại.');
        if (e && e.status === 401) formApi.setSessionError(e);
      });
    });
  }
  /** Tìm liên kết mở bot trong phản hồi (máy chủ đang bổ sung; tên trường chưa chốt nên dò các khoá có "link"/"url"). */
  function botLink(res) {
    function scan(o) {
      if (!o || typeof o !== 'object') return '';
      var ks = Object.keys(o);
      for (var i = 0; i < ks.length; i++) {
        if (/(link|url)/i.test(ks[i]) && typeof o[ks[i]] === 'string' && /^https:\/\/t\.me\//.test(o[ks[i]]) && /photos_/.test(o[ks[i]])) return o[ks[i]];
      }
      return '';
    }
    return scan(res) || scan(res && res.listing);
  }
  var MISSING = { photos: 'ảnh', price_vnd: 'giá', primary_phone: 'số điện thoại', district: 'khu vực', bedrooms: 'số phòng ngủ', bathrooms: 'số phòng tắm', property_type: 'loại nhà', furnishing: 'nội thất', available_from: 'ngày trống', min_lease_months: 'thuê tối thiểu', deposit_months: 'tiền cọc', pet_policy: 'thú cưng', area_m2: 'diện tích', building_name: 'tên toà nhà', description: 'mô tả' };
  // Listing required fields are marked serverRequired by forms.js so one
  // server error is shown for bot and mini app alike.
  /** Mã trường còn thiếu -> nhãn tiếng Việt; mã lạ thì nói chung, không bao giờ in mã thô. */
  function missingText(list) {
    var out = [], other = false;
    list.forEach(function (c) { if (MISSING[c]) { if (out.indexOf(MISSING[c]) < 0) out.push(MISSING[c]); } else other = true; });
    if (other) out.push('một số thông tin khác');
    return out.join(', ');
  }
  /** Tên căn được trang trước truyền sang (listing_labels) gắn vào id đã chọn, để chip hiện tên chứ không hiện "Căn đã chọn". */
  function preLabels(pre) {
    var o = {}, ids = pre.listing_ids || [];
    if (typeof pre.listing_labels === 'string') { if (ids[0]) o[ids[0]] = pre.listing_labels; }
    else if (pre.listing_labels) o = pre.listing_labels;
    return o;
  }
  function validateRoutePrefill(pre, needListing) {
    var notes = [], jobs = [];
    if (pre.client_id) jobs.push(API.client(pre.client_id).then(function (c) {
      pre.client_label = c.name || pre.client_label || '';
    }, function (e) {
      if (e.status === 404) { pre.client_id = ''; pre.client_label = ''; notes.push('Không tìm thấy khách hoặc khách không thuộc tài khoản này.'); return; }
      throw e;
    }));
    var lid = needListing ? (pre.listing_id || (pre.listing_ids && pre.listing_ids[0])) : '';
    if (lid) jobs.push(API.listing(lid).then(function (l) {
      pre.listing_id = lid; pre.listing_ids = [lid]; pre.listing_labels = UI.listingTitle(l);
    }, function (e) {
      if (e.status === 404) { pre.listing_id = ''; pre.listing_ids = []; pre.listing_labels = ''; notes.push('Không tìm thấy căn hoặc căn không thuộc tài khoản này.'); return; }
      throw e;
    }));
    return Promise.all(jobs).then(function () { return { note: notes.join(' '), pre: pre }; });
  }
  function pill(text, key) { return UI.pill(text, key); }

  /* ---------- sheet thêm ghi chú (dùng ở form sửa khách và chi tiết khách) ---------- */
  /** Nhãn trạng thái khách dùng chung (form khách và chi tiết khách). */
  F.clientPill = function (c) { var t = c.status_vi || c.status || 'Khách'; return UI.pill(UI.T ? UI.T(t) : t, CLIENT_PILL[c.status] || 'rented'); };
  /** Lỗi khi lưu ghi chú -> câu tiếng Việt: ưu tiên error_vi của máy chủ; 400 không kèm câu thì dùng câu dự phòng. */
  function noteError(e) {
    if (e && e.data && e.data.error_vi && e.data.error_vi.trim() && !/^[a-z]+_[a-z_0-9]*\b/.test(e.data.error_vi.trim())) return UI.errorText(e);
    if (e && e.code === 'bad_field' && e.data && e.data.field === 'notes' && e.data.reason === 'out_of_range') {
      return `Ghi chú tối đa 4.000 ký tự, ${UI.address()} rút gọn giúp em nhé.`;
    }
    return UI.errorText(e);
  }
  F.noteSheet = function (clientId, onSaved) {
    UI.sheet('Thêm ghi chú', function (body, sh) {
      body.innerHTML = '<div class="field"><label for="n-text">Ghi chú mới (thêm vào cuối, không sửa được ghi chú cũ)</label><textarea id="n-text" rows="4" aria-describedby="n-count"></textarea>' +
        '<div class="tn-hint" id="n-count" aria-live="polite" data-count></div></div>' +
        '<p class="form-error" role="alert" data-err hidden></p><div class="sheet__actions"><button type="button" class="btn" data-cancel>Hủy</button><button type="button" class="btn btn--primary" data-ok>Lưu ghi chú</button></div>';
      var ta = body.querySelector('#n-text'), err = body.querySelector('[data-err]'), ok = body.querySelector('[data-ok]'), cnt = body.querySelector('[data-count]'), key = API.newKey();
      function recount() {
        var n = Array.from(ta.value.trim()).length, over = n > NOTE_MAX;   // đếm ký tự như máy chủ (Python len), không đếm đơn vị UTF-16
        cnt.textContent = n.toLocaleString('vi-VN') + ' / ' + NOTE_MAX.toLocaleString('vi-VN') + ' ký tự' + (over ? ' · dài quá ' + (n - NOTE_MAX).toLocaleString('vi-VN') + ' ký tự, rút gọn để lưu' : '');
        cnt.classList.toggle('is-bad', over);
        ok.disabled = over;
      }
      ta.addEventListener('input', function () { key = API.newKey(); err.hidden = true; recount(); });   // nội dung đổi = lần lưu mới, mã mới
      recount();
      body.querySelector('[data-cancel]').addEventListener('click', sh.close);
      ok.addEventListener('click', function () {
        var t = ta.value.trim();
        if (!t) { err.textContent = 'Nhập nội dung ghi chú.'; err.hidden = false; PF.haptic.error(); return; }
        if (Array.from(t).length > NOTE_MAX) { err.textContent = `Ghi chú tối đa 4.000 ký tự, ${UI.address()} rút gọn giúp em nhé.`; err.hidden = false; PF.haptic.error(); return; }
        ok.disabled = true; err.hidden = true; PF.haptic.tap();
        API.addClientNote(clientId, t, key).then(function () {
          PF.haptic.success(); sh.close(); UI.toast('Đã thêm ghi chú'); if (onSaved) onSaved(t);
        }, function (e) {
          ok.disabled = false; PF.haptic.error();
          err.textContent = noteError(e); err.hidden = false;
        });
      });
    });
  };

  /* =================================================================================================
   * CĂN: thêm / sửa
   * ================================================================================================= */
  function listingSections(extraDistrict) {
    return [
      { title: 'Cơ bản', fields: [
        { name: 'price_vnd', label: 'Giá thuê mỗi tháng (đồng)', type: 'money', required: true, placeholder: 'Ví dụ 14tr hoặc 14000000' },
        { name: 'property_type', label: 'Loại', type: 'chips', options: function () { return codeOptions('property_type'); } },
        { name: 'bedrooms', label: 'Số phòng ngủ', type: 'chips', options: BEDS },
        { name: 'bathrooms', label: 'Số phòng tắm', type: 'chips', options: BATHS },
        { name: 'area_m2', label: 'Diện tích (m²)', type: 'number', placeholder: 'Ví dụ 78' }
      ] },
      { title: 'Vị trí', fields: [
        { name: 'district', label: 'Khu vực (quận)', type: 'select', required: true, options: districtOpts(extraDistrict), placeholder: 'Chọn quận…' },
        { name: 'building_name', label: 'Toà nhà', type: 'suggest', suggestKind: 'building', placeholder: 'Ví dụ The Royal Sông Hàn' },
        { name: 'street', label: 'Đường / địa chỉ', type: 'suggest', suggestKind: 'street' }
      ] },
      { title: 'Chi tiết', fields: [
        { name: 'furnishing', label: 'Nội thất', type: 'chips', options: FURN },
        { name: 'deposit_months', label: 'Tiền cọc (số tháng)', type: 'number', placeholder: 'Ví dụ 2' },
        { name: 'min_lease_months', label: 'Thuê tối thiểu (tháng)', type: 'number', required: true, serverRequired: true, placeholder: 'Ví dụ 6' },
        { name: 'pet_policy', label: 'Nuôi thú cưng', type: 'chips', required: true, serverRequired: true, options: function () { return codeOptions('pet_policy'); } },
        { name: 'available_from', label: 'Vào ở từ', type: 'date', required: true, serverRequired: true }
      ] },
      { title: 'Tiện ích', fields: [
        { name: 'amenities', label: 'Danh sách tiện ích', type: 'tag_list', suggestions: amenitySuggestions },
        { name: 'highlights', label: 'Điểm nổi bật', type: 'tag_list', suggestions: HIGHLIGHT_SUGGESTIONS }
      ] },
      { title: 'Liên hệ chủ nhà', fields: [
        { name: 'primary_phone', label: 'Số điện thoại chủ nhà', type: 'tel', required: true, serverRequired: true }
      ] },
      { title: 'Mô tả', fields: [
        { name: 'description', label: 'Nội dung mô tả', type: 'textarea', optional: true, rows: 4 }
      ] }
    ];
  }
  /* The edit screen is deliberately fuller than the intake form: all fields
   * that can be revised after the bot has received photos live here. */
  /* LOCFORM: nhãn "Chưa có trên bản đồ" khi mở lại căn có đường/toà không có trong danh mục (máy chủ trả location_catalog). */
  var editLocationDetail = null;
  function locationUnlisted(field, v) {
    var d = editLocationDetail, cat = d && d.location_catalog;
    var stored = field === 'street' ? d && d.address : d && d.building_name;
    return !!(cat && cat[field] === false && v && String(v) === String(stored));
  }
  function listingEditSections(extraDistrict) {
    return [
      { title: 'Giá và phí', fields: [
        { name: 'price_vnd', label: 'Giá thuê mỗi tháng (đồng)', type: 'money', required: true, serverRequired: true, placeholder: 'Ví dụ 14tr hoặc 14000000' },
        { name: 'deposit_months', label: 'Tiền cọc (số tháng)', type: 'number', required: true, serverRequired: true, placeholder: 'Ví dụ 2' },
        { name: 'management_fee', label: 'Phí quản lý (đồng/tháng)', type: 'money', placeholder: 'Ví dụ 2tr hoặc 2000000', propertyTypes: ['apartment', 'studio'] },
        { name: 'electricity_price', label: 'Giá điện (đồng)', type: 'number', placeholder: 'Ví dụ 3500' },
        { name: 'electricity_unit', label: 'Đơn vị điện', type: 'chips', options: function () { return codeOptions('electricity_unit'); } },
        { name: 'water_price', label: 'Giá nước (đồng)', type: 'number', placeholder: 'Ví dụ 15000' },
        { name: 'water_unit', label: 'Đơn vị nước', type: 'chips', options: function () { return codeOptions('water_unit'); } }
      ] },
      { title: 'Vị trí', fields: [
        { name: 'district', label: 'Khu vực (quận)', type: 'select', required: true, serverRequired: true, options: districtOpts(extraDistrict), placeholder: 'Chọn quận…' },
        { name: 'ward', label: 'Phường/xã', type: 'select', options: wardOpts, keep: function () { return true; }, dependsOn: 'district', optional: true, placeholder: 'Chọn phường/xã…' },
        { name: 'street', label: 'Đường / địa chỉ', type: 'suggest', suggestKind: 'street', unlisted: function (v) { return locationUnlisted('street', v); } },
        { name: 'building_name', label: 'Tòa nhà', type: 'suggest', suggestKind: 'building', unlisted: function (v) { return locationUnlisted('building_name', v); } },
        { name: 'house_number', label: 'Số nhà (chỉ ' + UI.address() + ' thấy)', type: 'text' },
        { name: 'unit_number', label: 'Số căn', type: 'text', propertyTypes: ['apartment', 'studio'] },
        { name: 'floor_number', label: 'Số tầng', type: 'number', propertyTypes: ['apartment', 'studio'] },
        { name: 'alley_info', label: 'Hẻm / mặt tiền', type: 'chips', propertyTypes: ['house', 'villa'], options: function () { return codeOptions('alley_info'); }, keep: function () { return true; } }
      ] },
      { title: 'Căn hộ', fields: [
        { name: 'property_type', label: 'Loại', type: 'chips', required: true, serverRequired: true, options: function () { return codeOptions('property_type'); } },
        { name: 'bedrooms', label: 'Số phòng ngủ', type: 'chips', required: true, serverRequired: true, options: BEDS },
        { name: 'bathrooms', label: 'Số phòng tắm', type: 'chips', required: true, serverRequired: true, options: BATHS },
        { name: 'area_m2', label: 'Diện tích (m²)', type: 'number', placeholder: 'Ví dụ 78' },
        { name: 'furnishing', label: 'Nội thất', type: 'chips', required: true, serverRequired: true, options: FURN },
        { name: 'balcony_direction', label: 'Hướng ban công', type: 'select', options: BALCONY, propertyTypes: ['apartment', 'studio'] },
        { name: 'view', label: 'View', type: 'chips', options: function () { return codeOptions('view'); }, propertyTypes: ['apartment', 'studio'] },
        { name: 'house_floors', label: 'Số tầng của nhà', type: 'number', propertyTypes: ['house', 'villa'] }
      ] },
      { title: 'Điều kiện thuê', fields: [
        { name: 'available_from', label: 'Vào ở từ', type: 'date', required: true, serverRequired: true },
        { name: 'min_lease_months', label: 'Thuê tối thiểu (tháng)', type: 'number', required: true, serverRequired: true, placeholder: 'Ví dụ 6' },
        { name: 'pet_policy', label: 'Nuôi thú cưng', type: 'chips', required: true, serverRequired: true, options: function () { return codeOptions('pet_policy'); } },
        { name: 'lease_type', label: 'Loại hợp đồng', type: 'chips', options: function () { return codeOptions('lease_type'); } },
        { name: 'foreigner_ok', label: 'Khách nước ngoài', type: 'chips', options: function () { return codeOptions('foreigner_ok'); } },
        { name: 'ev_policy', label: 'Xe điện', type: 'chips', options: function () { return codeOptions('ev_policy'); } }
      ] },
      { title: 'Tiện ích và điểm nổi bật', fields: [
        { name: 'amenities', label: 'Tiện ích', type: 'tag_list', suggestions: amenitySuggestions },
        { name: 'highlights', label: 'Điểm nổi bật', type: 'tag_list', suggestions: HIGHLIGHT_SUGGESTIONS }
      ] },
      { title: 'Mô tả', fields: [{ name: 'description', label: 'Nội dung mô tả', type: 'textarea', optional: true, rows: 4 }] },
      { title: 'Liên hệ', fields: [
        { name: 'landlord_phone', label: 'Chủ nhà', type: 'tel' },
        { name: 'primary_phone', label: 'Số trong tin', type: 'tel', required: true, serverRequired: true }
      ] },
      { title: 'Ghi chú riêng', fields: [{ name: 'private_note', label: 'Nội dung ghi chú riêng', type: 'textarea', optional: true, rows: 3, hint: 'Chỉ môi giới xem được ghi chú này.' }] }
    ];
  }
  var LISTING_NUMS = { bedrooms: 1, bathrooms: 1, area_m2: 1, deposit_months: 1, electricity_price: 1, water_price: 1, floor_number: 1, house_floors: 1, min_lease_months: 1 };
  function listingValue(n, v) {
    if (n === 'price_vnd' || n === 'management_fee') return money(v);
    if (LISTING_NUMS[n]) return v === '' || v == null ? null : num(v);
    if (n === 'pet_friendly') return v === 'true';
    return typeof v === 'string' ? v.trim() : v;
  }
  function listingBody(values, changed, edit, initial) {
    var out = {}, names = edit ? changed : Object.keys(values);
    names.forEach(function (n) {
      var v = values[n];
      if (v === '' || v == null) { if (edit) out[n] = ''; return; }
      out[n] = listingValue(n, v);
    });
    if (edit) {
      var expected = {};
      names.forEach(function (n) { expected[n] = listingValue(n, initial[n]); });
      return { fields: out, expected: expected };
    }
    return { fields: out };
  }

  /* Uploads stay detached until save for a new listing.  Existing entries
   * retain their server identity, so removal can delete exactly one entry. */
  function photoPicker(initial, changed, deletePersisted) {
    var baseline = (initial || []).slice();
    var items = (initial || []).map(function (entry) { return { id: entry.id, url: entry.web_url, thumb: entry.thumbnail || entry.web_url, state: 'done', placeholder: !entry.web_url }; });
    var busy = 0, apiRef = null, photoPlaceholder = 'Ảnh Telegram chưa có URL web';
    /* The picker is rendered after Forms.create; refresh the active router
     * chrome directly so its bottom Lưu button follows asynchronous uploads. */
    function notify() { if (changed) changed(); App.refreshChrome(); }
    function newUrls() { return items.filter(function (x) { return x.state === 'done' && !x.id && x.url; }).map(function (x) { return x.url; }); }
    function pending() { return busy > 0; }
    function render(host) {
      var n = items.length;
      var atLimit = n >= 20;
      var reason = !n ? 'Cần có ít nhất 1 ảnh để lưu tin.' : (atLimit ? 'Đã đủ tối đa 20 ảnh.' : '');
      host.innerHTML = '<div class="tn-photo-picker" data-photo-state="' + (pending() ? 'uploading' : n ? 'ready' : 'empty') + '">' +
        '<div class="tn-photo-picker__top"><b>Ảnh căn</b><span class="tn-photo-picker__count">' + n + '/20</span></div>' +
        '<p class="tn-hint">Mỗi ảnh tối đa 10 MB.</p>' +
        '<input id="photo-files" class="tn-photo-picker__input" type="file" accept="image/jpeg,image/png,image/webp" multiple capture="environment" aria-label="Thêm ảnh căn"' + (atLimit || pending() ? ' disabled' : '') + '>' +
        '<label class="tn-photo-picker__add' + (atLimit || pending() ? ' is-disabled' : '') + '" for="photo-files" aria-disabled="' + (atLimit || pending() ? 'true' : 'false') + '">' + I.camera(18) + '<span>Thêm ảnh</span></label>' +
        (reason ? '<p class="tn-photo-picker__reason" role="status">' + esc(reason) + '</p>' : '') +
        '<div class="tn-photo-picker__grid">' + items.map(function (x, i) {
          var preview = x.preview || x.thumb || x.url || '';
          return '<div class="tn-photo-picker__item">' + (preview ? '<img data-photo-image="' + i + '" src="' + esc(preview) + '" alt="Ảnh căn ' + (i + 1) + '">' : '<span class="tn-photo-picker__placeholder">' + photoPlaceholder + '</span>') +
            (x.state === 'uploading' ? '<span class="tn-photo-picker__progress">Đang tải…</span>' : '') +
            (x.state === 'error' ? '<span class="tn-photo-picker__error">' + esc(x.error || 'Tải ảnh thất bại') + '</span><button type="button" data-photo-retry="' + i + '">Thử lại</button>' : '') +
            '<button type="button" data-photo-remove="' + i + '" aria-label="Xóa ảnh ' + (i + 1) + '"><span aria-hidden="true">×</span></button></div>';
        }).join('') + '</div>' +
        (!n ? '<p class="tn-photo-picker__empty">Chưa có ảnh nào.</p>' : '') + '</div>';
      if (host.querySelectorAll) Array.prototype.forEach.call(host.querySelectorAll('[data-photo-image]'), function (img) {
        var x = items[Number(img.getAttribute('data-photo-image'))] || {};
        var fallback = x.url || '';
        var triedFallback = !fallback || (x.preview || x.thumb || x.url || '') === fallback;
        img.onerror = function () {
          if (!triedFallback) { triedFallback = true; img.src = fallback; return; }
          img.onerror = null; img.removeAttribute('src'); img.removeAttribute('alt'); img.hidden = true;
          img.insertAdjacentHTML('afterend', '<span class="tn-photo-picker__placeholder">' + photoPlaceholder + '</span>');
        };
      });
      var input = host.querySelector('input');
      input.onchange = function () { add(Array.prototype.slice.call(input.files || []), host); };
      host.onclick = function (ev) {
        var rm = ev.target.closest && ev.target.closest('[data-photo-remove]'), retry = ev.target.closest && ev.target.closest('[data-photo-retry]');
        if (rm) { remove(Number(rm.getAttribute('data-photo-remove')), host); }
        if (retry) { upload(items[Number(retry.getAttribute('data-photo-retry'))], host); }
      };
    }
    function failText(e) {
      return UI.errorText(e);
    }
    function upload(item, host) {
      if (!item || !item.file || item.state === 'uploading') return;
      item.state = 'uploading'; item.error = ''; busy++; render(host); notify();
      API.uploadPhoto(item.file).then(function (r) {
        item.url = r.url; item.thumb = r.thumbnail_url || r.url; item.state = 'done';
      }, function (e) { item.state = 'error'; item.error = failText(e); }).then(function () {
        busy--; render(host); notify();
      });
    }
    function add(files, host) {
      files.forEach(function (file) {
        if (items.length >= 20) return;
        var item = { file: file, state: 'queued', preview: (window.URL && URL.createObjectURL) ? URL.createObjectURL(file) : '' };
        if (!/^image\/(jpeg|png|webp)$/.test(file.type || '')) { item.state = 'error'; item.error = 'Chỉ nhận ảnh JPEG, PNG hoặc WebP.'; items.push(item); return; }
        if (file.size > 10 * 1024 * 1024) { item.state = 'error'; item.error = 'Ảnh vượt quá 10 MB.'; items.push(item); return; }
        items.push(item); upload(item, host);
      });
      render(host); notify();
    }
    function remove(i, host) {
      var x = items[i];
      if (!x) return;
      function applyRemove() {
         items.splice(i, 1);
         if (x.preview && window.URL) URL.revokeObjectURL(x.preview);
         render(host);
         if (x.id && deletePersisted) {
            deletePersisted(x.id).then(function () {
            baseline = baseline.filter(function (entry) { return entry.id !== x.id; }); render(host); notify();
          }, function () { items.splice(i, 0, x); render(host); notify(); });
         }
         notify();
      }
      if (x.id && deletePersisted) {
        var message = items.length === 1 ? 'Xóa ảnh cuối? Căn sẽ thiếu ảnh và ẩn khỏi gửi khách.' : 'Xóa ảnh đã lưu này?';
        PF.confirm(message, function (yes) { if (yes) applyRemove(); });
      } else applyRemove();
    }
    return { newUrls: newUrls, pending: pending, bind: function (host, api) { apiRef = api; render(host); }, changed: function () { return JSON.stringify(items.map(function (x) { return x.id || x.url; })) !== JSON.stringify(baseline.map(function (x) { return x.id; })); } };
  }

  function bindPostDescriptionButton(body, formApi, listingId, available) {
    var row = body.querySelector('[data-row="description"]');
    if (!row) return;
    var options = available && typeof available === 'object' ? available : { rewrite: available };
    var view = options.view || {};
    var textarea = row.querySelector('textarea[name="description"]');
    var loadedText = textarea ? textarea.value : '';
    var confirmed = view.confirmed !== false;
    if (!confirmed && loadedText.trim()) {
      row.insertAdjacentHTML('beforeend', '<div class="tn-hint" data-desc-unconfirmed>Khách chưa thấy mô tả này <button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-desc-confirm>Cho khách thấy</button><span data-desc-conflict hidden></span><span data-desc-confirm-error hidden></span></div>');
      var confirmButton = row.querySelector('[data-desc-confirm]');
      var unconfirmedLine = row.querySelector('[data-desc-unconfirmed]');
      var conflict = row.querySelector('[data-desc-conflict]');
      var confirmError = row.querySelector('[data-desc-confirm-error]');
      function syncConfirmVisibility() {
        if (unconfirmedLine) unconfirmedLine.hidden = confirmed || !textarea || textarea.value !== loadedText || !textarea.value.trim();
      }
      textarea.addEventListener('input', syncConfirmVisibility);
      confirmButton.addEventListener('click', function () {
        if (confirmButton.disabled || !textarea) return;
        confirmButton.disabled = true;
        confirmButton.setAttribute('aria-busy', 'true');
        if (conflict) conflict.hidden = true;
        if (confirmError) confirmError.hidden = true;
        API.confirmListingDescription(listingId, loadedText).then(function (res) {
          confirmed = true;
          syncConfirmVisibility();
          PF.haptic.success();
          var warn = res && res.directive_warning;
          if (warn && warn.text && confirmError) { confirmError.textContent = warn.text; confirmError.hidden = false; }
        }, function (e) {
          if (e && e.status === 401) formApi.setSessionError(e);
          else if (e && e.status === 409) {
            loadedText = String((e.data && e.data.description) || '');
            textarea.value = loadedText;
            formApi.set('description', loadedText);
            if (conflict) { conflict.textContent = 'Mô tả vừa đổi ở nơi khác'; conflict.hidden = false; }
          } else if (confirmError) {
            confirmError.textContent = 'Không kết nối được. Thử lại nhé.';
            confirmError.hidden = false;
          }
          syncConfirmVisibility();
        }).then(function () {
          if (confirmButton && confirmButton.isConnected) {
            confirmButton.disabled = false;
            confirmButton.removeAttribute('aria-busy');
          }
        });
      });
    }
    if (!options.rewrite) return;
    row.insertAdjacentHTML('beforeend', '<button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-post-description>Viết lại từ tin gốc</button><div class="tn-card" data-desc-draft hidden></div>');
    var button = row.querySelector('[data-post-description]');
    var draft = row.querySelector('[data-desc-draft]');
    var added = [];
    function el(tag, cls, text) {
      var n = document.createElement(tag);
      if (cls) n.className = cls;
      if (text !== undefined) n.textContent = text;
      return n;
    }
    function renderDraft(description, dropped, note) {
      draft.textContent = '';
      draft.appendChild(el('div', null, note || description || ''));
      if (dropped.length) {
        draft.appendChild(el('div', 'tn-hint', 'Dòng đã bỏ'));
        dropped.forEach(function (item) {
          var line = el('div', item.can_add ? 'desc-dropped desc-dropped--add' : 'desc-dropped');
          var text = el('div', item.warn ? 'tn-hint is-bad' : 'tn-hint', item.text || '');
          line.appendChild(text);
          if (item.can_add) {
            var addButton = el('button', 'tn-btn tn-btn--soft tn-btn--sm', 'Thêm lại');
            addButton.type = 'button';
            addButton.setAttribute('data-desc-add', String(item.index));
            addButton.addEventListener('click', function () {
              if (addButton.disabled) return;
              PF.haptic.tap();
              if (added.indexOf(item.index) < 0) added.push(item.index);
              loadDescription();
            });
            line.appendChild(addButton);
          } else if (item.warn) {
            line.appendChild(el('div', 'tn-hint is-bad', 'Giống lời ra lệnh cho máy, đã bỏ và không thêm lại được.'));
          }
          draft.appendChild(line);
        });
      }
      if (description) {
        var useRow = el('div', 'desc-use');
        var useButton = el('button', 'tn-btn tn-btn--primary tn-btn--sm', 'Dùng');
        useButton.type = 'button';
        useButton.setAttribute('data-desc-use', '');
        useButton.addEventListener('click', function () {
          if (!textarea) return;
          textarea.value = description;
          formApi.set('description', textarea.value);
          textarea.dispatchEvent(new Event('input', { bubbles: true }));
          draft.hidden = true;
          added = [];
          PF.haptic.success();
        });
        useRow.appendChild(useButton);
        draft.appendChild(useRow);
      }
      draft.hidden = false;
    }
    function loadDescription() {
      button.disabled = true;
      draft.setAttribute('aria-busy', 'true');
      draft.textContent = '';
      var busy = el('div', 'desc-busy', 'Đang soạn mô tả…');
      busy.setAttribute('role', 'status');
      busy.insertBefore(el('span', 'desc-busy__spin'), busy.firstChild);
      draft.appendChild(busy);
      draft.hidden = false;
      API.previewPostDescription(listingId, added).then(function (preview) {
        if (!draft) return;
        renderDraft(preview.description || '', preview.dropped || []);
      }, function (e) {
        PF.haptic.error();
        if (e && e.status === 401) formApi.setSessionError(e);
        else {
          var dropped = e && e.data && e.data.dropped;
          if (dropped && dropped.length && draft) renderDraft('', dropped, UI.errorText(e));
          else UI.toast(UI.errorText(e));
        }
      }).then(function () {
        draft.removeAttribute('aria-busy');
        if (draft.querySelector('.desc-busy')) { draft.textContent = ''; draft.hidden = true; }
        if (button && button.isConnected) button.disabled = false;
      });
    }
    button.addEventListener('click', function () {
      if (button.disabled) return;
      PF.haptic.tap();
      added = [];
      loadDescription();
    });
  }

  /* DUPUPDATE2-L2: câu hỏi "có thể trùng căn" dùng chung cho form thêm căn (POST) và form sửa nháp (PUT):
   * hiện các căn cũ cùng nút Vẫn tạo mới; nút gửi lại đúng form với duplicate_action:'new'. */
  function duplicateAsk(ctx) {
    var st = { api: null, question: null };
    ctx.el.addEventListener('click', function (e) {
      var upd = e.target.closest && e.target.closest('[data-dup-update]');
      if (upd && st.api && st.lastBody) {   // DUPUPDATE2 L4: mở màn chọn trường, gửi kèm chính thân form
        var c = ((st.question || {}).candidates || [])[0];
        if (c && c.preview) { PF.haptic.tap(); F.open('/dupupdate/form', { cand: c, body: st.lastBody }); return; }
      }
      if (!e.target.closest || !e.target.closest('[data-dup-new]') || !st.api) return;
      PF.haptic.tap(); st.api.submit({ duplicate_action: 'new' });
    });
    st.show = function (e, api, prefix) {
      var d = st.question || e.data || {}, cs = d.candidates || [], host = ctx.el.querySelector('[data-banner]');
      api.banner('warn', 'Có thể trùng căn', (prefix ? prefix + ' ' : '') + (d.error_vi || UI.errorText(e)));
      host.insertAdjacentHTML('beforeend', '<div data-dup>' + (cs.length ? '<p class="tn-hint" style="margin:10px 4px 0">Bấm vào một căn để xem thông tin chi tiết.</p>' + UI.rows(cs.map(function (c) {
        var price = UI.fmtPrice(c.price_vnd), sub = [price ? price + '/tháng' : '', c.district || ''].filter(Boolean).join(' · ');
        return UI.row({ to: '/listings/' + encodeURIComponent(c.id), icon: 'building', label: c.name || 'Căn', sub: sub });
      })) : '') + (st.canUpdate && cs[0] && cs[0].preview ? '<p style="margin:10px 4px 0"><button type="button" class="tn-btn" data-dup-update>' + I.refresh(16) + 'Cập nhật căn hiện có</button></p>' : '') +
        '<p style="margin:10px 4px 0"><button type="button" class="tn-btn tn-btn--soft" data-dup-new>' + I.plus(16) + 'Vẫn tạo mới</button></p></div>');
      try { host.scrollIntoView({ block: 'start', behavior: 'smooth' }); } catch (x) { /* bỏ qua */ }
      st.api = api;
    };
    return st;
  }

  App.route('/listings/new', 'Thêm căn', function (ctx) {
    var pre = F.take('/listings/new');
    var picker = photoPicker([], function () {});
    var dup = duplicateAsk(ctx);
    dup.canUpdate = true;
    return F.create(ctx, {
      title: 'Thêm căn', mainText: 'Lưu căn', what: 'form thêm căn', validateServerRequired: true, sections: [
        { title: 'Ảnh (bắt buộc)', fields: [{ name: 'photos', type: 'photo_picker', required: true, serverRequired: true }] }
      ].concat(listingSections()),
      values: pre.values || {},
      load: function () {
        return Promise.all([
          loadListingCodes(),
          API.profile().then(function (profile) { return profile; }, function () { return { phone: '' }; })
        ]).then(function (parts) {
          return { values: Object.assign({ primary_phone: s(parts[1] && parts[1].phone) }, pre.values || {}) };
        });
      },
      mainDisabled: function () { return !picker.newUrls().length || picker.pending(); },
      validate: function () { return picker.newUrls().length ? {} : { photos: 'Thêm ít nhất 1 ảnh trước khi lưu.' }; },
      afterPaint: function (body, formApi) { picker.bind(body.querySelector('[data-photo-picker="photos"]'), formApi); },
      build: function (values) { var b = listingBody(values, null, false); b.fields.photo_add_urls = picker.newUrls(); return b; },
      send: function (body, key, extra) {
        if (extra && extra.duplicate_action) body.duplicate_action = extra.duplicate_action;
        else { dup.question = null; try { dup.lastBody = JSON.parse(JSON.stringify(body)); } catch (x) { dup.lastBody = null; } }
        return API.createListing(body, key);
      },
      onConflict: function (e, api) {
        if (e.status === 409 && e.code === 'duplicate_listing') {
          dup.question = e.data || {};
          dup.show(e, api, '');
          return true;
        }
        if (e.status === 0 && dup.question) {
          dup.show(e, api, UI.errorText(e));
          return true;
        }
        return false;
      },
      renderDone: function (res) {
        var link = botLink(res), missing = res.missing_fields || [], score = Math.round(Number(res.quality_score) || 0);
        var waiting = res.status === 'pending_info';
        var savedText = waiting ? 'Căn đang <b>chờ ảnh</b> (chưa đăng). Gửi ảnh qua bot để hoàn tất.' : (res.status === 'submitted' ? 'Căn đã được đăng.' : 'Căn đã được lưu nhưng chưa đăng.'); // display-only
        var steps = UI.sec('Gửi ảnh cho bot') + (link ? UI.rows([
          '<div class="tn-row">' + UI.numTile(1, 'blue') + '<span class="tn-row__lb">Bấm Gửi ảnh qua bot.</span></div>',
          '<div class="tn-row">' + UI.numTile(2, 'orange') + '<span class="tn-row__lb">Gửi tất cả ảnh của căn này một lần.</span></div>'
        ]) : '<div class="tn-card">' + UI.note('camera', 'Chưa có nút Gửi ảnh qua bot. Mở cuộc trò chuyện với bot và gửi ảnh của căn này.') + '</div>');
        return F.doneCard('check', 'green', 'Đã lưu căn', savedText,
            '<div>' + pill(waiting ? 'Chờ ảnh' : 'Còn trống', waiting ? 'soon' : 'open') + '</div>' +
            '<p class="tn-hint">Điểm tin đăng hiện tại <b>' + score + '/100</b>' + (missing.length ? ' · còn thiếu: ' + esc(missingText(missing)) : '') + '</p>' +
            '<button type="button" class="tn-btn tn-btn--quiet" data-again>' + I.plus(16) + 'Thêm căn khác</button>') + (waiting ? steps : '');
      },
      afterDone: function (res, body, api) {
        var again = body.querySelector('[data-again]');
        if (again) again.addEventListener('click', function () { PF.haptic.tap(); api.reset(); });
      },
      doneButtons: function (res) {
        var link = botLink(res), id = res.id;
        function view() { App.replace('/listings/' + encodeURIComponent(id)); }
        if (link && res.status === 'pending_info') return { main: { text: 'Gửi ảnh qua bot', onClick: function () { PF.haptic.tap(); PF.openBotLink(link); } }, secondary: { text: 'Xem căn', onClick: view } };
        return { main: { text: 'Xem căn', onClick: view } };
      }
    });
  });

  /* GEOLITE: gợi ý quận dưới ô Khu vực khi quận còn trống. Danh sách do máy chủ trả (district_options, một hàm chung với bot), JS không tự tính.
   * state = { bound: false, picked: false } sống suốt phiên của màn; vẽ lại form không làm chip hiện lại sau khi đã chọn. */
  function bindDistrictChips(body, formApi, options, state) {
    if (state.picked || !Array.isArray(options) || !options.length) return;
    var row = body.querySelector('[data-row="district"]');
    if (!row) return;
    row.insertAdjacentHTML('afterend', '<div class="tn-chips" data-district-chips><p class="tn-fr__hint">' + (options.length > 6 ? 'Chưa xác định được quận. Chọn một quận bên dưới hoặc trong ô phía trên.' : 'Đường này có tin ở các quận sau, chạm để chọn.') + '</p>' + options.map(function (name) { return UI.chip(name, { attrs: 'data-district-pick="' + esc(name) + '"' }); }).join('') + '</div>');
    if (state.bound) return;
    state.bound = true;
    body.addEventListener('click', function (e) {
      var btn = e.target && e.target.closest && e.target.closest('[data-district-pick]');
      if (!btn) return;
      PF.haptic.tap();
      state.picked = true;
      formApi.set('district', btn.getAttribute('data-district-pick'));
      var host = body.querySelector('[data-district-chips]');
      if (host && host.parentNode) host.parentNode.removeChild(host);
    });
  }

  App.route('/listings/:id/edit', 'Sửa căn', function (ctx) {
    var id = ctx.params.id, original = null, canUsePostDescription = false, districtChips = { bound: false, picked: false };
    var picker = photoPicker([], function () {});
    var dup = duplicateAsk(ctx);
    return F.create(ctx, {
      title: 'Sửa căn', mainText: 'Lưu thay đổi', what: 'thông tin căn', notFound: 'listings', requireChange: true, showChanged: true,
      sections: [{ title: 'Ảnh (bắt buộc)', fields: [{ name: 'photos', type: 'photo_picker', required: true, serverRequired: true }] }].concat(listingEditSections()), clientField: false,
      mainDisabled: function () { return picker.pending(); },
      extraChanged: function () { return picker.changed(); },
      afterPaint: function (body, formApi) {
        picker.bind(body.querySelector('[data-photo-picker="photos"]'), formApi);
        bindPostDescriptionButton(body, formApi, id, { rewrite: canUsePostDescription, view: original && original.description_view });
        if (original && !original.district) bindDistrictChips(body, formApi, original.district_options, districtChips);
      },
      load: function () {
        return Promise.all([loadListingCodes(), loadAreaOptionsForForm(), API.listing(id)]).then(function (parts) {
          return parts[2];
        }).then(function (d) {
          canUsePostDescription = d.can_rewrite_description === true;
          original = d; editLocationDetail = d;
          var missing = d.missing_required || [];
          picker = photoPicker(d.photos || [], function () {}, function (entryId) { return API.deleteListingPhoto(id, entryId); });
          return {
            sub: UI.listingTitle(d).replace(/^—\s*/, '') + (missing.length ? ' · Thiếu ' + missing.length + ' mục' : ''),
            missing: missing.map(function (it) { return it.field; }),
            values: {
              price_vnd: s(d.price_vnd), property_type: s(d.property_type), bedrooms: s(d.bedrooms), bathrooms: s(d.bathrooms), area_m2: s(d.area_m2),
              district: s(d.district), ward: s(d.ward), building_name: s(d.building_name), street: s(d.address), house_number: s(d.house_number), unit_number: s(d.unit_number), floor_number: s(d.floor_number), alley_info: s(d.alley_info), furnishing: FURN_MAP[d.furnishing] || '',
              deposit_months: s(d.deposit_months), pet_policy: s(d.pet_policy),
              landlord_phone: s(d.landlord_phone),
              available_from: s(d.available_from).slice(0, 10), min_lease_months: s(d.min_lease_months), electricity_price: s(d.electricity_price), water_price: s(d.water_price), management_fee: s(d.management_fee), balcony_direction: s(d.balcony_direction), view: s(d.view), house_floors: s(d.house_floors), amenities: d.amenity_codes || [], highlights: d.highlights || [], primary_phone: s(d.phone), description: s(d.description), private_note: s(d.private_note), lease_type: s(d.lease_type), electricity_unit: s(d.electricity_unit), water_unit: s(d.water_unit), foreigner_ok: s(d.foreigner_ok), ev_policy: s(d.ev_policy)
            }
          };
        });
      },
      build: function (values, changed, initial) { var b = listingBody(values, changed, true, initial); if (picker.newUrls().length) b.fields.photo_add_urls = picker.newUrls(); return b; },
      /* Lần Vẫn tạo mới: máy chủ đã lưu các trường và ảnh của lần 409, nên chỉ gửi lại duplicate_action (không gửi lại ảnh, không expected). */
      send: function (body, key, extra) {
        if (extra && extra.duplicate_action) return API.updateListing(id, {}, null, extra.duplicate_action);
        return API.updateListing(id, body.fields, body.expected);
      },
      onConflict: function (e, api) {
        if (e.status === 409 && e.code === 'duplicate_listing') { dup.question = e.data || {}; dup.show(e, api, ''); return true; }
        if (e.status !== 409 || e.code !== 'conflict') return false;
        api.banner('warn', 'Căn đã được sửa ở nơi khác', 'Những gì ' + UI.address() + ' đã nhập vẫn còn nguyên.', '<button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-reload>Tải lại</button>');
        return true;
      },
      renderDone: function (res) {
        var n = (res.updated || []).length;
        var notice = res.notice ? '<div class="tn-banner tn-banner--warn" role="status">' + I.alert(20) + '<div class="tn-banner__t"><b>Lưu ý</b>' + esc(res.notice) + '</div></div>' : '';
        return notice + F.doneCard('check', 'green', n ? 'Đã lưu thay đổi' : 'Không có gì đổi', n ? 'Đã cập nhật ' + n + ' mục của căn.' : `Những giá trị ${UI.address()} nhập giống bản đang có.`,
          res.listing && res.listing.status === 'pending_info' ? '<div>' + pill('Chờ ảnh', 'soon') + '</div>' : '');
      },
      doneButtons: function () { return { main: { text: 'Xong', onClick: function () { App.back(); } } }; }
    });
  });

  /* =================================================================================================
   * KHÁCH: thêm / sửa
   * ================================================================================================= */
  function clientSections(edit) {
    var need = [
      { name: 'budget_min', label: 'Ngân sách tối thiểu (đồng/tháng)', type: 'money', optional: true, placeholder: 'Ví dụ 10tr' },
      { name: 'budget_max', label: 'Ngân sách tối đa (đồng/tháng)', type: 'money', optional: true, placeholder: 'Ví dụ 15tr' },
      { name: 'accepted_bedrooms', uiName: 'bedrooms', label: 'Số phòng ngủ', type: 'chips', multi: true, options: CLIENT_BEDS, extraOptions: function (v, all) { var labels = (all && all.bedroom_choice_labels) || []; return (v || []).filter(function (x) { return !CLIENT_BEDS.some(function (o) { return String(o[0]) === String(x); }); }).map(function (x) { var i = (all.accepted_bedrooms || []).map(String).indexOf(String(x)); return [x, labels[i] || String(x)]; }); } },
      { name: 'district', label: 'Khu vực (quận)', type: 'select', options: districtOpts(), placeholder: 'Chọn quận…' },
      { name: 'ward', label: 'Phường/xã', type: 'select', options: wardOpts, keep: function () { return edit; }, dependsOn: 'district', optional: true, placeholder: 'Chọn phường/xã…' },
      { name: 'property_type', label: 'Loại nhà', type: 'chips', options: function () { return codeOptions('property_type'); } },
      { name: 'move_in_date', label: 'Ngày dọn vào', type: 'date' },
      { name: 'pets', label: 'Thú cưng', type: 'text', maxlength: 100, placeholder: 'Ví dụ: 1 mèo, không nuôi' },
      { name: 'lease_months', label: 'Thuê bao lâu (tháng)', type: 'number', placeholder: 'Ví dụ 12' },
      { name: 'want_lease_type', label: 'Loại thuê', type: 'chips', optional: true, options: function () { return codeOptions('lease_type'); } },
      { name: 'want_amenities', label: 'Tiện ích cần có', type: 'chips', multi: true, optional: true, options: function () { return codeOptions('amenities'); } },
      { name: 'want_views', label: 'View cần có', type: 'chips', multi: true, optional: true, options: function () { return codeOptions('view'); } },
      { name: 'needs_foreigner_ok', label: 'Khách nước ngoài', type: 'chips', optional: true, options: [[true, 'Có'], [false, 'Không']] },
      { name: 'needs_ev', label: 'Có xe điện', type: 'chips', optional: true, options: [[true, 'Có'], [false, 'Không']] },
      { name: 'requirements_raw', label: 'Yêu cầu khác', type: 'textarea', optional: true, rows: 3, placeholder: 'Ví dụ: gần biển, có chỗ đậu ô tô.' }
    ];
    var secs = [
      { title: 'Liên hệ', fields: [
        { name: 'name', label: 'Tên khách', type: 'text', required: true, maxlength: 100, placeholder: 'Ví dụ: Chị Lan' },
        { name: 'phone', label: 'Số điện thoại', type: 'tel', optional: true, placeholder: '09xx xxx xxx' },
        { name: 'gender', label: 'Giới tính', type: 'chips', options: [['male', 'Nam'], ['female', 'Nữ']], optional: true }
      ] },
      { title: 'Nhu cầu', fields: need },
      { title: 'Mức khẩn', fields: [{ name: 'urgency', label: 'Mức độ ưu tiên', type: 'chips', options: URG, noClear: true }] }
    ];
    /* options để trống: load() của form sửa điền từ statuses máy chủ trả theo chi tiết khách */
    if (edit) secs.push({ title: 'Trạng thái', fields: [{ name: 'status', label: 'Trạng thái khách', type: 'select', options: [], placeholder: 'Chọn…' }] });
    return secs;
  }
  var CLIENT_NUMS = { bedrooms: 1, lease_months: 1 };
  var CLIENT_WANT_LISTS = { want_amenities: 1, want_views: 1 }, CLIENT_WANT_FLAGS = { needs_foreigner_ok: 1, needs_ev: 1 };
  function clientBody(values, changed, edit) {
    var out = {}, names = edit ? changed : Object.keys(values);
    names.forEach(function (n) {
      var v = values[n], empty = v === '' || v == null;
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

  App.route('/clients/new', 'Thêm khách', function (ctx) {
    var dupApi = null;
    var formApi = null;
    ctx.el.addEventListener('click', function (e) {
      if (!e.target.closest || !e.target.closest('[data-dup-new]') || !dupApi) return;
      PF.haptic.tap(); dupApi.submit({ duplicate_action: 'new' });
    });
    formApi = F.create(ctx, {
      title: 'Thêm khách', mainText: 'Lưu khách', what: 'form thêm khách', sections: clientSections(false),
      values: { urgency: 'normal' },
      load: function () {
        var areaReady = function () { if (formApi) formApi.refreshField('ward'); };
        areaReady.session = function (e) { if (formApi) formApi.setSessionError(e); };
        loadAreaOptionsForForm(areaReady);
        return loadListingCodes().then(function () { return { values: { urgency: 'normal' } }; });
      },
      afterPaint: function () { if (!ctx.el.querySelector('[data-paste-text]')) clientPasteBox(ctx, formApi, pasteMeta); },
      build: function (values) {
        var body = clientBody(values, null, false);
        if (pasteMeta.accepted && pasteMeta.accepted.length && !values.district) body.accepted_areas = pasteMeta.accepted;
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
        var d = e.data || {}, cs = d.candidates || [], host = ctx.el.querySelector('[data-banner]');
        api.banner('warn', 'Có thể trùng khách', UI.errorText(e));
        host.insertAdjacentHTML('beforeend', '<div data-dup>' + (cs.length ? '<p class="tn-hint" style="margin:10px 4px 0">Bấm vào tên khách để xem hồ sơ.</p>' + UI.rows(cs.map(function (c) {
          return UI.row({ to: '/clients/' + encodeURIComponent(c.id), avatar: c.name || 'Khách', label: c.name || 'Khách', sub: c.phone || 'Chưa có số điện thoại', pill: F.clientPill(c) });
        })) : '') + '<p style="margin:10px 4px 0"><button type="button" class="tn-btn tn-btn--soft" data-dup-new>' + I.plus(16) + 'Vẫn tạo khách mới</button></p></div>');
        try { host.scrollIntoView({ block: 'start', behavior: 'smooth' }); } catch (x) { /* bỏ qua */ }
        dupApi = api;
        return true;
      },
      renderDone: function (res) {
        var c = res.client || {};
        var notice = res.notice_vi ? '<div class="tn-banner tn-banner--warn" role="status">' + I.alert(20) + '<div class="tn-banner__t"><b>Lưu ý</b>' + esc(res.notice_vi) + '</div></div>' : '';
        return F.doneCard('check', 'green', 'Đã lưu khách', esc(c.name || 'Khách mới') + ' đã nằm trong danh sách khách.', notice);
      },
      doneButtons: function (res, api) {
        return { main: { text: 'Xem khách', onClick: function () { App.replace('/clients/' + encodeURIComponent(res.id)); } },
          secondary: { text: 'Thêm khách khác', onClick: function () { api.reset(); } } };
      }
    });
    var pasteMeta = { accepted: [], approx: false, max: null };
    return formApi;
  });

  App.route('/clients/:id/edit', 'Sửa khách', function (ctx) {
    var id = ctx.params.id, notes = [], secs = clientSections(true), statusField = secs[secs.length - 1].fields[0];
    var districtField = null;
    secs.forEach(function (sec) { (sec.fields || []).forEach(function (f) { if (f.name === 'district') districtField = f; }); });
    if (!districtField) districtField = {};
    var formApi = null;
    function askDeal(res) {
      var c = res.client || {};
      F.open('/deals/new', { client_id: id, client_label: c.name || '' });
    }
    function notesHtml() {
      return UI.sec('Ghi chú') + '<div class="tn-card tn-text">' + (notes.length ? notes.map(function (l) { return '<p class="tn-text__n">' + esc(l) + '</p>'; }).join('') : '<p class="tn-hint">Chưa có ghi chú.</p>') + '</div>' +
        '<p style="margin:10px 4px 0"><button type="button" class="tn-btn tn-btn--soft" data-note>' + I.plus(16) + 'Thêm ghi chú</button></p>';
    }
    var page = F.create(ctx, {
      title: 'Sửa khách', mainText: 'Lưu thay đổi', what: 'thông tin khách', notFound: 'clients', requireChange: true, showChanged: true, sections: secs,
      footer: notesHtml,
      load: function () {
        var areaReady = function () { if (formApi) formApi.refreshField('ward'); };
        areaReady.session = function (e) { if (formApi) formApi.setSessionError(e); };
        loadAreaOptionsForForm(areaReady);
        return Promise.all([loadListingCodes(), API.client(id)]).then(function (parts) {
          var c = parts[1];
          notes = c.notes_list || [];
          /* danh sách trạng thái do máy chủ trả (statuses: [{status, label}]); trạng thái cũ không còn được ghi thì hiện kèm "(cũ)" cho khỏi trống */
          /* 17/11: khách nhận nhiều khu (accepted_areas) mà chưa có một quận: ô chỉ chọn một quận nên hiện các khu đang nhận thay vì "Chọn quận…"; không đụng ô thì máy chủ giữ nguyên danh sách. */
          var areas = (c.accepted_areas || []).filter(Boolean);
          if (!c.district && areas.length) { districtField.placeholder = areas.join(', '); districtField.hint = 'Đang nhận các khu: ' + areas.join(', ') + '. Chọn một quận ở đây sẽ thay cả danh sách; không chọn thì giữ nguyên.'; }
          statusField.options = (c.statuses || []).map(function (x) { return [x.status, x.label]; });
          /* Đã huỷ không có trong danh sách chọn (máy chủ từ chối ghi): khách đã huỷ thì ô trạng thái chỉ nhắc dùng nút Mở lại khách ở chi tiết khách. */
          statusField.placeholder = c.closed ? 'Đã hủy. Dùng Mở lại khách ở trang khách' : 'Chọn…';
          if (c.status && !c.closed && !statusField.options.some(function (o) { return o[0] === c.status; })) statusField.options.push([c.status, (c.status_vi || c.status) + ' (cũ)']);
          return { sub: c.name, values: {
            name: s(c.name), phone: s(c.phone), budget_min: s(c.budget_min || ''), budget_max: s(c.budget_max || ''), accepted_bedrooms: (c.accepted_bedrooms || []).map(function (x) { return x === 0 ? 'studio' : String(x); }), bedroom_choice_labels: c.bedroom_choice_labels || [], district: s(c.district), ward: s(c.ward), property_type: s(c.property_type), move_in_date: s(c.move_in_date), pets: s(c.pets), lease_months: s(c.lease_months), want_amenities: c.want_amenities || [], want_views: c.want_views || [], want_lease_type: s(c.want_lease_type), needs_foreigner_ok: !!c.needs_foreigner_ok, needs_ev: !!c.needs_ev, urgency: s(c.urgency) || 'normal',
             requirements_raw: s(c.requirements_raw), gender: s(c.gender), status: s(c.status) } };
        });
      },
      build: function (values, changed) { return { fields: clientBody(values, changed, true) }; },
      send: function (body) { return API.updateClient(id, body.fields); },
      renderDone: function (res) {
        var n = (res.updated || []).length;
        var c = res.client || {};
        var notice = res.notice_vi ? '<div class="tn-banner tn-banner--warn" role="status">' + I.alert(20) + '<div class="tn-banner__t"><b>Lưu ý</b>' + esc(res.notice_vi) + '</div></div>' : '';
        return F.doneCard('check', 'green', n ? 'Đã lưu thay đổi' : 'Không có gì đổi', n ? 'Đã cập nhật ' + n + ' mục của khách.' : `Những giá trị ${UI.address()} nhập giống bản đang có.`, notice) +
          /* Lời mời ghi hoa hồng nằm ngay trong nội dung: ngoài Telegram (không có showConfirm) đây là chỗ hỏi; trong Telegram afterDone hỏi bằng showConfirm và gỡ khối này khi đã trả lời. */
          (res.ask_commission ? '<div class="tn-card tn-text" style="margin-top:12px;padding:14px" data-comm role="group" aria-label="Ghi nhận giao dịch"><b>Ghi nhận giao dịch cho khách này?</b>' +
            '<p class="tn-hint" style="margin:4px 0 10px">' + esc(c.name || 'Khách') + ' vừa chuyển sang ' + esc(c.status_vi || 'trạng thái đã chốt') + '.</p>' +
            '<p style="margin:0;display:flex;gap:8px;flex-wrap:wrap"><button type="button" class="tn-btn" data-comm-yes>' + I.wallet(16) + 'Ghi nhận giao dịch</button><button type="button" class="tn-btn tn-btn--soft" data-comm-no>Để sau</button></p></div>' : '');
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
        if (PF.inTelegram()) PF.confirm('Ghi nhận giao dịch cho khách này?', function (ok) { if (box) answer(ok); });
      },
      doneButtons: function () { return { main: { text: 'Xong', onClick: function () { App.back(); } } }; }
    });
    ctx.el.addEventListener('click', function (e) {
      if (!e.target.closest('[data-note]')) return;
      PF.haptic.tap();
      F.noteSheet(id, function (t) { notes = notes.concat([t]); var host = ctx.el.querySelector('[data-note]'); if (host) { var sec = host.closest('p').previousElementSibling; if (sec) sec.innerHTML = notes.map(function (l) { return '<p class="tn-text__n">' + esc(l) + '</p>'; }).join(''); } });
    });
    formApi = page;
    return page;
  });

  /* =================================================================================================
   * ĐẶT LỊCH XEM
   * ================================================================================================= */
  App.route('/viewings/new', 'Đặt lịch xem', function (ctx) {
    var pre = F.take('/viewings/new'), routeQ = PF.query(), clientName = pre.client_label || '';
    if (!pre.client_id && routeQ.client_id) pre.client_id = routeQ.client_id;
    if (!pre.client_label && routeQ.client_label) pre.client_label = routeQ.client_label;
    if ((!pre.listing_ids || !pre.listing_ids.length) && routeQ.listing_id) pre.listing_ids = [routeQ.listing_id];
    var page = F.create(ctx, {
      title: 'Đặt lịch xem', mainText: 'Đặt lịch', what: 'form đặt lịch', clientField: true, clientLabel: pre.client_label, labels: preLabels(pre),
      fieldMap: { scheduled_at: 'date', listing_ids: 'listing_ids' },
      sections: [
        { title: 'Khách', fields: [
          { name: 'client_id', label: 'Chọn khách', type: 'client', placeholder: 'Chọn khách…' },
          { name: 'client_name', label: 'Hoặc gõ tên khách chưa chọn ở trên', type: 'text', optional: true, maxlength: 100, placeholder: 'Ví dụ: Chị Lan', hint: `Em sẽ tìm hồ sơ trùng tên. Nếu chưa có, em sẽ hỏi ${UI.address()} có muốn tạo hồ sơ không.` }
        ] },
        { title: 'Căn xem', fields: [{ name: 'listing_ids', label: 'Căn (có thể chọn nhiều)', type: 'listings', multi: true, clientField: 'client_id', optional: true, emptyText: 'Chưa chọn căn nào (không bắt buộc)' }] },
        { title: 'Thời gian (giờ Việt Nam)', fields: [
          { name: 'date', label: 'Ngày', type: 'date', required: true, min: today },
          { name: 'time', label: 'Giờ', type: 'time', required: true }
        ] },
        { title: 'Ghi chú', fields: [{ name: 'notes', label: 'Ghi chú cho buổi xem', type: 'textarea', optional: true, rows: 3 }] }
      ],
      validate: function (v) {
        var errs = {};
        if (!v.client_id && !String(v.client_name || '').trim()) errs.client_id = 'Chọn khách trong danh sách, hoặc gõ tên khách bên dưới';
        return errs;
      },
      load: function () {
        return validateRoutePrefill(pre, true).then(function (r) {
          return { sub: r.note, values: { client_id: pre.client_id || '', listing_ids: pre.listing_ids || [] }, labels: preLabels(pre) };
        });
      },
      values: { client_id: pre.client_id || '', listing_ids: pre.listing_ids || [] },
      build: function (v) {
        var b = { date: v.date, time: v.time };
        if (v.client_id) b.client_id = v.client_id; else b.client_name = String(v.client_name || '').trim();   // đã chọn hồ sơ thì không gửi tên gõ
        if (v.listing_ids && v.listing_ids.length) b.listing_ids = v.listing_ids;
        if (String(v.notes || '').trim()) b.notes = v.notes.trim();
        return b;
      },
      send: function (body, key) {
        var sel = ctx.el.querySelector('select[name="client_id"]');
        if (sel && sel.selectedOptions[0] && sel.value) clientName = sel.selectedOptions[0].text.split(' · ')[0];
        else clientName = body.client_name || clientName;
        return API.createViewing(body, key).then(function (r) { r._when = body.date + ' ' + body.time; return r; });
      },
      onConflict: function (e, api) {
        /* Gõ tên mà chưa chọn hồ sơ: máy chủ chưa đặt lịch, trả client_match / client_profile_required. Cùng hộp với form hoa hồng. */
        if (e.status === 409 && (e.code === 'client_match' || e.code === 'client_profile_required')) {
          F.clientMatchPrompt(api.bannerEl, { error: e, name: api.values().client_name, onPick: function (c) {
            api.set('client_id', c.id); api.set('client_name', ''); if (c.name) clientName = c.name;
            var typed = ctx.el.querySelector('[name="client_name"]'); if (typed) typed.value = '';
            var cur = ctx.el.querySelector('select[name="client_id"]');
            if (cur) Array.prototype.forEach.call(cur.options, function (o) { if (o.value === c.id && c.name) o.textContent = c.name; });
            api.newKey(); api.submit();
          } });
          try { api.bannerEl.scrollIntoView({ block: 'start', behavior: 'smooth' }); } catch (x) { /* bỏ qua */ }
          return true;
        }
        return false;
      },
      renderDone: function (res) {
        var d = /^(\d{4})-(\d{2})-(\d{2}) (\d{2}:\d{2})/.exec(res._when || '');
        /* Câu cảnh báo trùng giờ là của máy chủ (warning_vi), giữ nguyên văn. */
        return F.doneCard('calendarPlus', 'purple', 'Đã đặt lịch xem', '', '') +
          F.kv([['Khách', clientName], ['Ngày', d ? d[3] + '/' + d[2] + '/' + d[1] : ''], ['Giờ', d ? d[4] : '']]) +
          (res.warning_vi ? '<div class="tn-banner tn-banner--warn" role="status" data-warn>' + I.alert(20) + '<div class="tn-banner__t"><b>Trùng giờ</b>' + esc(res.warning_vi) + '</div></div>' : '');
      },
      afterDone: function (res, body) {
        var box = body.querySelector('[data-warn] .tn-banner__t'); if (!box || !res.warning_vi) return;
        API.viewings().then(function (r) {
          var by = {}; (r.viewings || []).forEach(function (v) { by[v.id] = v; });
          var lines = (res.warnings || []).map(function (w) { var v = by[w.viewing_id]; return v ? esc((v.client_name || 'Khách') + ' · ' + UI.fmtDateTime(v.scheduled_at)) : ''; }).filter(Boolean);
          if (lines.length) box.innerHTML += '<br>' + lines.join('; ');
        }, function () { /* giữ câu của máy chủ */ });
      },
      doneButtons: function (res, api) {
        return { main: { text: 'Xem lịch xem', onClick: function () { App.replace('/viewings'); } }, secondary: { text: 'Đặt lịch khác', onClick: function () { api.reset(); } } };
      }
    });
    return page;
  });

  /* =================================================================================================
   * GHI NHẬN HOA HỒNG
   * ================================================================================================= */
  App.route('/deals/new', 'Ghi nhận giao dịch', function (ctx) {
    var pre = F.take('/deals/new'), routeQ = PF.query();
    if (!pre.client_id && routeQ.client_id) pre.client_id = routeQ.client_id;
    if (!pre.client_label && routeQ.client_label) pre.client_label = routeQ.client_label;
    if (!pre.listing_id && routeQ.listing_id) pre.listing_id = routeQ.listing_id;
    var commissionField = { name: 'commission_amount', label: 'Hoa hồng nhận được (đồng)', type: 'money', required: true, placeholder: 'Ví dụ 14tr hoặc 14000000' };
    return F.create(ctx, {
      title: 'Ghi nhận giao dịch', mainText: 'Lưu hoa hồng', what: 'form hoa hồng', clientField: true, clientLabel: pre.client_label, labels: preLabels(pre),
      fieldMap: { commission_vnd: 'commission_amount', closed_at: 'closed_date', listing_id: 'listing_id' }, rankByClient: 'client_id',
      /* closed_at too_far = ngày chốt ở tương lai (theo lịch Việt Nam); câu chung "xa quá, trong 1 năm tới" của form lịch xem không đúng ở đây */
      reasons: { closed_date: { too_far: 'Ngày chốt không được ở tương lai.', bad_date: 'Ngày chốt chưa đúng.' } },
      validate: function (v) {
        var errs = {};
        if (!v.client_id && !String(v.client_name || '').trim()) errs.client_id = 'Chọn khách trong danh sách, hoặc gõ tên khách bên dưới';
        return errs;
      },
      load: function () {
        /* NOCOMM 13/12: same rule as v3 - while the fee is on rent the commission is optional (GET /api/terms on_rent) */
        var onRent = API.terms().then(function (d) {
          var yes = !!(d && d.numbers && d.numbers.on_rent);
          commissionField.required = !yes; commissionField.optional = yes;
        }, function () { /* keep required */ });
        return Promise.all([validateRoutePrefill(pre, true), onRent]).then(function (all) {
          var r = all[0];
          return { sub: r.note, values: { client_id: pre.client_id || '', listing_id: pre.listing_id ? [pre.listing_id] : [] }, labels: preLabels(pre) };
        });
      },
      sections: [
        { title: 'Khách', fields: [
          { name: 'client_id', label: 'Chọn khách', type: 'client', placeholder: 'Chọn khách…' },
          { name: 'client_name', label: 'Hoặc gõ tên khách chưa chọn ở trên', type: 'text', optional: true, maxlength: 100, placeholder: 'Ví dụ: Chị Lan', hint: `Em sẽ tìm hồ sơ trùng tên. Nếu chưa có, em sẽ hỏi ${UI.address()} có muốn tạo hồ sơ không.` }
        ] },
        { title: 'Căn đã chốt', fields: [{ name: 'listing_id', label: 'Chọn căn đã chốt', type: 'listings', multi: false, optional: true, noneLabel: 'Không gắn căn', emptyText: 'Không gắn căn nào' }] },
        { title: 'Số tiền', fields: [
          commissionField,
          { name: 'closed_date', label: 'Ngày chốt', type: 'date', max: today }
        ] },
        { title: 'Ghi chú', fields: [{ name: 'notes', label: 'Nội dung ghi chú', type: 'textarea', optional: true, rows: 3 }] }
      ],
      values: { client_id: pre.client_id || '', listing_id: pre.listing_id ? [pre.listing_id] : [], closed_date: today() },
      build: function (v) {
        var b = {};
        if (String(v.commission_amount || '').trim()) b.commission_amount = money(v.commission_amount);   // NOCOMM: optional while on rent
        if (v.client_id) b.client_id = v.client_id; else b.client_name = String(v.client_name || '').trim();   // đã chọn hồ sơ thì không gửi tên gõ
        if (v.listing_id && v.listing_id.length) b.listing_id = v.listing_id[0];
        if (v.closed_date) b.closed_date = v.closed_date;
        if (String(v.notes || '').trim()) b.notes = v.notes.trim();
        return b;
      },
      send: function (body, key) { return API.createDeal(body, key); },
      onConflict: function (e, api) {
        /* Gõ tên mà chưa chọn hồ sơ: máy chủ không ghi deal, trả client_match / client_profile_required. Hộp dùng chung với RV. */
        if (e.status === 409 && (e.code === 'client_match' || e.code === 'client_profile_required')) {
          F.clientMatchPrompt(api.bannerEl, { error: e, name: api.values().client_name, onPick: function (c) {
            api.set('client_id', c.id); api.set('client_name', '');
            var typed = ctx.el.querySelector('[name="client_name"]'); if (typed) typed.value = '';
            var cur = ctx.el.querySelector('select[name="client_id"]');
            if (cur) Array.prototype.forEach.call(cur.options, function (o) { if (o.value === c.id && c.name) o.textContent = c.name; });
            api.newKey(); api.submit();
          } });
          try { api.bannerEl.scrollIntoView({ block: 'start', behavior: 'smooth' }); } catch (x) { /* bỏ qua */ }
          return true;
        }
        if (e.status === 409 && e.code === 'duplicate_deal') {
          api.banner('warn', 'Khoản này đã ghi trước đó', 'Cùng khách và cùng căn đã có khoản hoa hồng trong 30 ngày qua nên không ghi thêm lần nữa. ', '<a href="/v2/deals" data-go="/deals" style="color:var(--c-accent)">Xem hoa hồng ›</a>');
          return true;
        }
        return false;
      },
      renderDone: function (res) {
        var fee = res.fee;
        var card = F.doneCard('wallet', 'green', 'Đã ghi hoa hồng', fee ? 'Khoản này đang <b>chờ trả phí sàn</b>. Chuyển khoản theo hướng dẫn rồi gửi ảnh chứng từ chuyển khoản cho bot.' : 'Đã ghi nhận hoa hồng. Trong chế độ dùng thử, phí sàn đang được ẩn.', fee ? '<div>' + pill('Chờ trả phí sàn', 'soon') + '</div>' : '');
        var rows = [['Hoa hồng', res.commission_vnd != null ? F.fmtNum(res.commission_vnd) + ' đ' : '']];
        if (fee) rows = rows.concat([
            ['Phí sàn cần chuyển', fee.platform_fee_vnd != null ? F.fmtNum(fee.platform_fee_vnd) + ' đ' : ''],
            ['Ngân hàng', fee.bank], ['MoMo', fee.momo], ['Nội dung chuyển khoản', fee.transfer_note]]);
        return card + F.kv(rows) +
          (res.client_status === 'rented' ? '<p class="tn-hint" style="margin:10px 4px 0">Khách đã được chuyển sang trạng thái Đã thuê.</p>' : '') +
          (res.listing_rented ? '<p class="tn-hint" style="margin:10px 4px 0">Đã chuyển căn sang Đã cho thuê.</p>' : '');
      },
      doneButtons: function (res, api) {
        return { main: { text: 'Xem hoa hồng', onClick: function () { App.replace('/deals'); } }, secondary: { text: 'Ghi khoản khác', onClick: function () { api.reset(); } } };
      }
    });
  });

  /* ---------- Sửa hồ sơ: PUT /api/profile, mỗi lần một trường ----------
   * Máy chủ ghi từng trường theo thứ tự và dừng ở lỗi đầu, nên gửi riêng từng trường đã đổi để một ô sai không chặn các ô đúng.
   * error_vi của máy chủ (db/brokers.contact_refusal_text, theo từng trường) hiện nguyên văn cạnh ô, UI không ghép câu từ reason. */
  App.route('/profile/edit', 'Sửa hồ sơ', function (ctx) {
    return F.create(ctx, {
      title: 'Sửa hồ sơ', mainText: 'Lưu hồ sơ', what: 'hồ sơ', requireChange: true, showChanged: true,
      sections: [
        { title: 'Tên và cách xưng hô', fields: [
          { name: 'name', label: 'Tên hiển thị', type: 'text', required: true, maxlength: 50 },
          { name: 'pronoun', label: 'Cách xưng hô', type: 'chips', options: [['anh', 'Anh'], ['chị', 'Chị']] }] },
        { title: 'Liên hệ', fields: [
          { name: 'phone', label: 'Số điện thoại', type: 'tel', required: true, placeholder: 'Ví dụ: 0905 123 456' },
          { name: 'zalo', label: 'Zalo', type: 'tel', optional: true, placeholder: 'Ví dụ: 0905 123 456', hint: 'Nhập "xoa" để bỏ số Zalo.' },
          { name: 'facebook', label: 'Facebook', type: 'text', optional: true, maxlength: 200, placeholder: 'Ví dụ: facebook.com/ten' }] }
      ],
      load: function () {
        return API.profile().then(function (p) {
          /* GET /api/profile trả cả zalo và facebook (chuỗi rỗng khi chưa đặt): điền sẵn cả hai ô. */
          return { sub: 'Tên, số điện thoại và Zalo được hiển thị trên trang chia sẻ cho khách.', values: { name: s(p.name), phone: s(p.phone), zalo: s(p.zalo), facebook: s(p.facebook), pronoun: s(p.pronoun) } };
        });
      },
      build: function (v, changed) { var f = {}; changed.forEach(function (n) { f[n] = String(v[n] == null ? '' : v[n]).trim(); }); return { fields: f }; },
      send: function (body) {
        var names = Object.keys(body.fields), bad = [], done = [];
        return names.reduce(function (chain, n) {
          return chain.then(function () {
            var one = {}; one[n] = body.fields[n];
            return API.updateProfile(one).then(function () { done.push(n); }, function (e) {
              if (e.status === 400 && e.data && e.data.field) {
                var d = e.data;
                bad.push({ field: d.field, reason: d.reason, error_vi: d.error_vi });
                return;
              }
              throw e;
            });
          });
        }, Promise.resolve()).then(function () {
          if (bad.length) throw API.ApiError(400, 'bad_field', bad[0].error_vi, { error: 'bad_field', fields: bad, saved: done });
          return { ok: true, saved: done };
        });
      },
      renderDone: function (res) {
        return F.doneCard('check', 'green', 'Đã lưu hồ sơ', 'Đã cập nhật ' + res.saved.length + ' mục.');
      },
      doneButtons: function () { return { main: { text: 'Xong', onClick: function () { App.back(); } } }; }
    });
  });
})();
