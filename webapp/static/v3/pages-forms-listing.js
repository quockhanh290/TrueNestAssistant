/* TrueNest v3 N4 lượt B: đăng căn mới (F1 /listings/new, F2 = trạng thái lỗi của F1) và sửa căn (F3 /listings/:id/edit).
 * Dữ liệu, luật bắt buộc, thân gửi, ảnh, hỏi trùng 409, expected + conflict, "Viết lại từ tin gốc" chép y v2 (Khanh 23/11).
 * Khác v2 (chỉ giao diện): Phòng ngủ / Phòng tắm là stepper −/+ (giá trị y chip v2), thẻ ảnh theo mẫu 13 (huy hiệu "Ảnh bìa"),
 * nút chính "Đăng căn", không nút nháp, không nút phụ trên form.
 * Khung form: v3/forms3.js. Liên kết qua TrueNestUI3.href. Dữ liệu chỉ qua TrueNestAPI. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, F = window.TrueNestForms,
    F3 = window.TrueNestForms3, U3 = window.TrueNestUI3, I = UI.ICON, esc = UI.esc;
  var T = UI.T || function (s, o) { return o ? String(s).replace(/\{(\w+)\}/g, function (m, k) { return k in o ? String(o[k]) : m; }) : String(s); }, TN = UI.TN || function (s, n, o) { return T(s, Object.assign({ n: n }, o || {})); };
  var LANG_EN = function () { return !!(UI.lang && UI.lang() === 'en'); }, SV = UI.sv || function (x) { return x; }, ADDR = UI.addressText || function (x) { return String(x).replace(/__ADDRESS__/g, UI.address ? UI.address() : 'bạn'); }, MONEY_EN = UI.moneyEn || function (x) { return x; };   /* BROKER-EN nhom 3b: moi chu cua form qua T(); hang cap module chi giu chu Viet, dich luc ve */
   /* BROKER-EN nhom 3b: moi chu cua form qua T(); hang cap module chi giu chu Viet, dich luc ve */
  var s = F3.s, num = F3.num, money = F3.money, codeOptions = F3.codeOptions, districtOpts = F3.districtOpts, wardOpts = F3.wardOpts;

  var FURN = [['full', 'Đầy đủ'], ['basic', 'Cơ bản'], ['empty', 'Không có']];   /* Khanh duyet 08/12: «Không» -> «Không có» (ban Anh: Unfurnished) */
  var FURN_MAP = { full: 'full', fully_furnished: 'full', basic: 'basic', semi_furnished: 'basic', empty: 'empty', none: 'empty', unfurnished: 'empty' };
  var BALCONY = [['north', 'Bắc'], ['northeast', 'Đông Bắc'], ['east', 'Đông'], ['southeast', 'Đông Nam'], ['south', 'Nam'], ['southwest', 'Tây Nam'], ['west', 'Tây'], ['northwest', 'Tây Bắc']];
  var HIGHLIGHT_SUGGESTIONS = ['View biển', 'Gần biển', 'Mới 100%', 'Mới bàn giao'];
  var MISSING = { photos: 'ảnh', price_vnd: 'giá', primary_phone: 'số điện thoại', district: 'khu vực', bedrooms: 'số phòng ngủ', bathrooms: 'số phòng tắm', property_type: 'loại nhà', furnishing: 'nội thất', available_from: 'ngày trống', min_lease_months: 'thuê tối thiểu', deposit_months: 'tiền cọc', pet_policy: 'thú cưng', area_m2: 'diện tích', building_name: 'tên toà nhà', description: 'mô tả' };
  /* Stepper (L2): phòng ngủ 0..10 (0 = Studio; BEDS4 09/12: hiện số thật, không nhãn 4+), phòng tắm 1..4; trống cho tới khi bấm "+" (= 1). */
  var STEPS = { bedrooms: { min: 0, max: 10, label: 'Phòng ngủ', icon: 'bed' }, bathrooms: { min: 1, max: 4, label: 'Phòng tắm', icon: 'bath' } };

  function amenitySuggestions() { return codeOptions('amenities'); }
  /* V3FIX 27/11: "Thiếu N mục: tên, tên" — tên mục do máy chủ trả (missing_required[].label), JS không tự đặt tên. */
  function missingLine(list, prefix) {
    list = Array.isArray(list) ? list : [];
    if (!list.length) return '';
    var names = list.map(function (it) { return T(s(it && (it.label || MISSING[it.field] || it.field))); }).filter(Boolean);
    var dot = prefix === 'Còn thiếu' ? '.' : '';   /* "Còn thiếu" dùng ở màn xong, kết thúc câu bằng dấu chấm */
    if (!names.length) return prefix + ' ' + list.length + ' mục' + dot;
    return T(prefix === 'Còn thiếu' ? 'Còn thiếu {n} mục: {names}.' : 'Thiếu {n} mục: {names}', { n: list.length, names: names.join(', ') });
  }
  function missingText(list) {
    var out = [], other = false;
    list.forEach(function (c) { if (MISSING[c]) { if (out.indexOf(T(MISSING[c])) < 0) out.push(T(MISSING[c])); } else other = true; });
    if (other) out.push(T('một số thông tin khác'));
    return out.join(', ');
  }
  /** Tìm liên kết mở bot trong phản hồi (tên trường chưa chốt nên dò các khoá có "link"/"url"). */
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

  /* ---------------------------------------------------------------- stepper */
  function stepperHtml(name, v) {
    var c = STEPS[name], has = v !== '' && v != null && isFinite(Number(v)), n = has ? Number(v) : null;
    var shown = !has ? '–' : (name === 'bedrooms' && n === 0 ? 'Studio' : String(n));
    var minusOff = !has || n <= c.min, plusOff = has && n >= c.max;
    return '<span class="v3-stepw"><span class="v3-step" data-stepper="' + name + '"><span class="v3-step__lb">' + esc(T(c.label)) + '</span>' +
      '<span class="v3-step__ctl"><button type="button" class="v3-step__b" data-step="-1" data-step-field="' + name + '" aria-label="' + esc(T('Bớt ' + c.label.toLowerCase())) + '"' + (minusOff ? ' disabled' : '') + '>−</button>' +
      '<b class="v3-step__n tn-num" aria-live="polite">' + esc(shown) + '</b>' +
      '<button type="button" class="v3-step__b" data-step="1" data-step-field="' + name + '" aria-label="' + esc(T('Thêm ' + c.label.toLowerCase())) + '"' + (plusOff ? ' disabled' : '') + '>+</button></span></span>' +
      '<span class="tn-fr__err" role="alert" data-err="' + name + '" hidden></span></span>';
  }
  /** Ô stepper dùng khung "note" của forms.js (giữ giá trị, bắt buộc, lỗi, đổi); phần HTML dựng theo giá trị hiện tại mỗi lần vẽ. */
  function stepperField(name, getValues) {
    var f = { name: name, label: STEPS[name].label, type: 'note', icon: STEPS[name].icon, required: true, serverRequired: true };
    Object.defineProperty(f, 'html', { enumerable: true, get: function () { var v = getValues(); return stepperHtml(name, v ? v[name] : ''); } });
    return f;
  }
  function bindSteppers(m, getApi) {
    m.el.addEventListener('click', function (e) {
      var api = getApi(), b = e.target && e.target.closest && e.target.closest('[data-step]');
      if (!b || !api) return;
      var name = b.getAttribute('data-step-field'), c = STEPS[name];
      if (!c) return;
      var d = Number(b.getAttribute('data-step')), cur = api.values()[name];
      var has = cur !== '' && cur != null && isFinite(Number(cur)), nv = has ? Number(cur) + d : (d > 0 ? 1 : null);
      if (nv == null || nv < c.min || nv > c.max) return;
      PF.haptic.select();
      api.set(name, String(nv));
      api.refresh();
    });
  }

  /* ---------------------------------------------------------------- các nhóm trường */
  /* BROKER-EN 3b: dich tieu de nhom, nhan, chu mo, goi y, chip va goi y the chu luc ve. Gia tri luu (ma chip, chu Viet cua goi y Diem noi bat) khong doi. */
  function trOpts(list) { return (list || []).map(function (o) { return [o[0], T(o[1])]; }); }
  function trSections(secs) {
    secs.forEach(function (sec) {
      sec.title = T(sec.title);
      sec.fields.forEach(function (f) {
        if (f.label) f.label = T(f.label).replace(/__ADDRESS__/g, UI.address());
        if (f.placeholder) f.placeholder = T(f.placeholder);
        if (f.hint) f.hint = T(f.hint);
        if (typeof f.options === 'function') { var fo = f.options; f.options = function () { return trOpts(fo.apply(this, arguments)); }; }
        else if (Array.isArray(f.options)) f.options = trOpts(f.options);
        if (f.type === 'tag_list') {
          if (typeof f.suggestions === 'function') { var fs = f.suggestions; f.suggestions = function () { return trOpts(fs.apply(this, arguments)); }; }
          /* C1 (Khanh duyet 08/12): goi y Diem noi bat hien chu Anh nhung ghi chu Viet vao du lieu. */
          else if (Array.isArray(f.suggestions) && LANG_EN()) f.suggestions = f.suggestions.map(function (x) { return [x, T(x)]; });
        }
      });
    });
    return secs;
  }
  function listingSections(getValues, extraDistrict) {
    return [
      { title: 'Ảnh', fields: [{ name: 'photos', type: 'photo_picker', required: true, serverRequired: true }] },
      { title: 'Thông tin chính', fields: [
        { name: 'price_vnd', label: 'Giá thuê (đ/tháng)', type: 'money', required: true, placeholder: '12.500.000' },
        { name: 'property_type', label: 'Loại nhà', type: 'chips', options: function () { return codeOptions('property_type'); } },
        stepperField('bedrooms', getValues),
        stepperField('bathrooms', getValues),
        { name: 'area_m2', label: 'Diện tích (m²)', type: 'number', placeholder: 'Ví dụ 78' }
      ] },
      { title: 'Vị trí', fields: [
        { name: 'street', label: 'Đường / địa chỉ', type: 'suggest', suggestKind: 'street' },
        { name: 'district', label: 'Khu vực (quận)', type: 'select', required: true, options: districtOpts(extraDistrict), placeholder: 'Chọn quận…' },
        { name: 'building_name', label: 'Toà nhà', type: 'suggest', suggestKind: 'building', placeholder: 'Ví dụ The Royal Sông Hàn' }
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
        { name: 'primary_phone', label: 'Số điện thoại chủ nhà', type: 'tel', required: true, serverRequired: true, placeholder: 'Số điện thoại' }
      ] },
      { title: 'Mô tả', fields: [
        { name: 'description', label: 'Nội dung mô tả', type: 'textarea', optional: true, rows: 4 }
      ] }
    ];
  }

  /* LOCFORM: nhãn "Chưa có trên bản đồ" khi mở lại căn có đường/toà không có trong danh mục (máy chủ trả location_catalog). */
  var editLocationDetail = null;
  function locationUnlisted(field, v) {
    var d = editLocationDetail, cat = d && d.location_catalog;
    var stored = field === 'street' ? d && d.address : d && d.building_name;
    return !!(cat && cat[field] === false && v && String(v) === String(stored));
  }
  function listingEditSections(getValues) {
    return [
      { title: 'Ảnh', fields: [{ name: 'photos', type: 'photo_picker', required: true, serverRequired: true }] },
      { title: 'Thông tin chính', fields: [
        { name: 'price_vnd', label: 'Giá thuê (đ/tháng)', type: 'money', required: true, serverRequired: true, placeholder: 'Ví dụ 14tr hoặc 14000000' },
        { name: 'property_type', label: 'Loại nhà', type: 'chips', required: true, serverRequired: true, options: function () { return codeOptions('property_type'); } },
        stepperField('bedrooms', getValues),
        stepperField('bathrooms', getValues),
        { name: 'area_m2', label: 'Diện tích (m²)', type: 'number', placeholder: 'Ví dụ 78' }
      ] },
      { title: 'Giá và phí', fields: [
        { name: 'deposit_months', label: 'Tiền cọc (số tháng)', type: 'number', required: true, serverRequired: true, placeholder: 'Ví dụ 2' },
        { name: 'management_fee', label: 'Phí quản lý (đồng/tháng)', type: 'money', placeholder: 'Ví dụ 2tr hoặc 2000000', propertyTypes: ['apartment', 'studio'] },
        { name: 'electricity_price', label: 'Giá điện (đồng)', type: 'number', placeholder: 'Ví dụ 3500' },
        { name: 'electricity_unit', label: 'Đơn vị điện', type: 'chips', options: function () { return codeOptions('electricity_unit'); } },
        { name: 'water_price', label: 'Giá nước (đồng)', type: 'number', placeholder: 'Ví dụ 15000' },
        { name: 'water_unit', label: 'Đơn vị nước', type: 'chips', options: function () { return codeOptions('water_unit'); } }
      ] },
      { title: 'Vị trí', fields: [
        { name: 'district', label: 'Khu vực (quận)', type: 'select', required: true, serverRequired: true, options: districtOpts(), placeholder: 'Chọn quận…' },
        { name: 'ward', label: 'Phường/xã', type: 'select', options: wardOpts, keep: function () { return true; }, dependsOn: 'district', optional: true, placeholder: 'Chọn phường/xã…' },
        { name: 'street', label: 'Đường / địa chỉ', type: 'suggest', suggestKind: 'street', unlisted: function (v) { return locationUnlisted('street', v); } },
        { name: 'building_name', label: 'Tòa nhà', type: 'suggest', suggestKind: 'building', unlisted: function (v) { return locationUnlisted('building_name', v); } },
        { name: 'house_number', label: 'Số nhà (chỉ __ADDRESS__ thấy)', type: 'text' },
        { name: 'unit_number', label: 'Số căn hộ', type: 'text', propertyTypes: ['apartment', 'studio'] },
        { name: 'floor_number', label: 'Số tầng', type: 'number', propertyTypes: ['apartment', 'studio'] },
        { name: 'alley_info', label: 'Hẻm/mặt tiền', type: 'chips', propertyTypes: ['house', 'villa'], options: function () { return codeOptions('alley_info'); }, keep: function () { return true; } }
      ] },
      { title: 'Chi tiết căn', fields: [
        { name: 'furnishing', label: 'Nội thất', type: 'chips', required: true, serverRequired: true, options: FURN },
        { name: 'balcony_direction', label: 'Hướng ban công', type: 'select', options: BALCONY, propertyTypes: ['apartment', 'studio'] },
        { name: 'view', label: 'Tầm nhìn', type: 'chips', options: function () { return codeOptions('view'); }, propertyTypes: ['apartment', 'studio'] },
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
        { name: 'landlord_phone', label: 'Chủ nhà', type: 'tel', placeholder: 'Số điện thoại' },
        { name: 'primary_phone', label: 'Số trong tin', type: 'tel', required: true, serverRequired: true, placeholder: 'Số điện thoại' }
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

  /* ---------------------------------------------------------------- thẻ ảnh (mẫu 13/15) */
  /* Ảnh căn mới giữ rời tới khi lưu; ảnh đã lưu giữ id của máy chủ nên xoá đúng một ảnh. */
  /* needOne: form đăng mới, nút đáy tắt khi chưa có ảnh -> nói rõ điều kiện ngay lúc mở (V3FIX 27/11). */
  function photoPicker(initial, changed, deletePersisted, needOne) {
    var baseline = (initial || []).slice();
    var items = (initial || []).map(function (entry) { return { id: entry.id, url: entry.web_url, thumb: entry.thumbnail || entry.web_url, state: 'done', placeholder: !entry.web_url }; });
    var busy = 0, flagged = false, hostEl = null, photoPlaceholder = T('Ảnh Telegram chưa có URL web');
    function notify() { if (changed) changed(); App.refreshChrome(); }
    function newUrls() { return items.filter(function (x) { return x.state === 'done' && !x.id && x.url; }).map(function (x) { return x.url; }); }
    function pending() { return busy > 0; }
    function render(host) {
      var n = items.length, atLimit = n >= 20, off = atLimit || pending();
      /* Lỗi ảnh chỉ hiện sau khi người dùng đã thử đăng / rời khối mà chưa có ảnh (flag); lúc mới mở chỉ có câu hướng dẫn trung tính. */
      var bad = flagged && !n;
      var reason = bad ? T('Cần có ít nhất 1 ảnh để đăng căn.') : (atLimit ? T('Đã đủ tối đa 20 ảnh.') : '');
      hostEl = host;
      host.innerHTML = '<div class="v3-phb' + (bad ? ' is-error' : '') + '" data-photo-state="' + (pending() ? 'uploading' : n ? 'ready' : 'empty') + '"' + (bad ? ' data-photo-error' : '') + '><div class="v3-ph__row">' +
        items.map(function (x, i) {
          var preview = x.preview || x.thumb || x.url || '';
          return '<div class="v3-ph__it' + (x.state === 'error' ? ' is-bad' : '') + '">' + (preview ? '<img data-photo-image="' + i + '" src="' + esc(preview) + '" alt="' + esc(T('Ảnh căn {n}', { n: i + 1 })) + '">' : '<span class="v3-ph__none">' + photoPlaceholder + '</span>') +
            (i === 0 ? '<span class="v3-ph__cover">' + esc(T('Ảnh bìa')) + '</span>' : '') +
            (x.state === 'uploading' ? '<span class="v3-ph__st">' + esc(T('Đang tải…')) + '</span>' : '') +
            (x.state === 'error' ? '<span class="v3-ph__st v3-ph__st--bad">' + esc(x.error || T('Tải ảnh thất bại')) + '</span><button type="button" class="v3-ph__retry" data-photo-retry="' + i + '">' + esc(T('Thử lại')) + '</button>' : '') +
            '<button type="button" class="v3-ph__x" data-photo-remove="' + i + '" aria-label="' + esc(T('Xóa ảnh {n}', { n: i + 1 })) + '"><span aria-hidden="true">×</span></button></div>';
        }).join('') +
        '<label class="v3-ph__add' + (off ? ' is-disabled' : '') + '" for="photo-files" aria-disabled="' + (off ? 'true' : 'false') + '">' + I.camera(20) + '<span>' + esc(T('Thêm ảnh')) + '</span></label></div>' +
        '<input id="photo-files" class="tn-photo-picker__input" type="file" accept="image/jpeg,image/png,image/webp" multiple capture="environment" aria-label="' + esc(T('Thêm ảnh căn')) + '"' + (off ? ' disabled' : '') + '>' +
        '<p class="v3-ph__note">' + esc(T('Ảnh đầu là ảnh bìa. Tối đa 20 ảnh.') + (needOne && !n && !bad ? ' ' + T('Thêm ít nhất 1 ảnh thì nút Đăng căn mới bật.') : '')) + '</p>' +
        (reason ? '<p class="v3-ph__reason" role="status">' + esc(reason) + '</p>' : '') + '</div>';
      if (host.querySelectorAll) Array.prototype.forEach.call(host.querySelectorAll('[data-photo-image]'), function (img) {
        var x = items[Number(img.getAttribute('data-photo-image'))] || {};
        var fallback = x.url || '';
        var triedFallback = !fallback || (x.preview || x.thumb || x.url || '') === fallback;
        img.onerror = function () {
          if (!triedFallback) { triedFallback = true; img.src = fallback; return; }
          img.onerror = null; img.removeAttribute('src'); img.removeAttribute('alt'); img.hidden = true;
          img.insertAdjacentHTML('afterend', '<span class="v3-ph__none">' + photoPlaceholder + '</span>');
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
    function upload(item, host) {
      if (!item || !item.file || item.state === 'uploading') return;
      item.state = 'uploading'; item.error = ''; busy++; render(host); notify();
      API.uploadPhoto(item.file).then(function (r) {
        item.url = r.url; item.thumb = r.thumbnail_url || r.url; item.state = 'done';
      }, function (e) { item.state = 'error'; item.error = UI.errorText(e); }).then(function () {
        busy--; render(host); notify();
      });
    }
    function add(files, host) {
      files.forEach(function (file) {
        if (items.length >= 20) return;
        var item = { file: file, state: 'queued', preview: (window.URL && URL.createObjectURL) ? URL.createObjectURL(file) : '' };
        if (!/^image\/(jpeg|png|webp)$/.test(file.type || '')) { item.state = 'error'; item.error = T('Chỉ nhận ảnh JPEG, PNG hoặc WebP.'); items.push(item); return; }
        if (file.size > 10 * 1024 * 1024) { item.state = 'error'; item.error = T('Ảnh vượt quá 10 MB.'); items.push(item); return; }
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
            PF.haptic.success(); UI.toast(T('Đã xóa ảnh khỏi căn.'));   // V3FIX 27/11: xoá ghi ngay ở máy chủ -> báo ngay
          }, function (e) { items.splice(i, 0, x); render(host); notify(); PF.haptic.error(); UI.toast(T('Chưa xóa được ảnh. {reason}', { reason: UI.errorText(e) })); });
        }
        notify();
      }
      if (x.id && deletePersisted) {
        var message = items.length === 1 ? T('Xóa ảnh cuối? Căn sẽ thiếu ảnh và ẩn khỏi gửi khách.') : T('Xóa ảnh đã lưu này?');
        PF.confirm(message, function (yes) { if (yes) applyRemove(); });
      } else applyRemove();
    }
    /** Bật trạng thái lỗi của khối ảnh (chỉ có tác dụng khi chưa có ảnh nào). */
    function flag() { if (flagged) return; flagged = true; if (hostEl && !items.length) render(hostEl); }
    return { flag: flag, hasPhotos: function () { return items.length > 0; }, newUrls: newUrls, pending: pending, bind: function (host) { render(host); }, changed: function () { return JSON.stringify(items.map(function (x) { return x.id || x.url; })) !== JSON.stringify(baseline.map(function (x) { return x.id; })); } };
  }

  /* ---------------------------------------------------------------- RAWDESC: Viết lại từ tin gốc + Cho khách thấy (chép y v2) */
  function bindPostDescriptionButton(body, formApi, listingId, available) {
    var row = body.querySelector('[data-row="description"]');
    if (!row) return;
    var options = available && typeof available === 'object' ? available : { rewrite: available };
    var view = options.view || {};
    var textarea = row.querySelector('textarea[name="description"]');
    var loadedText = textarea ? textarea.value : '';
    var confirmed = view.confirmed !== false;
    if (!confirmed && loadedText.trim()) {
      row.insertAdjacentHTML('beforeend', '<div class="tn-hint" data-desc-unconfirmed>' + esc(T('Khách chưa thấy mô tả này')) + ' <button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-desc-confirm>' + esc(T('Cho khách thấy')) + '</button><span data-desc-conflict hidden></span><span data-desc-confirm-error hidden></span></div>');
      var confirmButton = row.querySelector('[data-desc-confirm]');
      var unconfirmedLine = row.querySelector('[data-desc-unconfirmed]');
      var conflict = row.querySelector('[data-desc-conflict]');
      var confirmError = row.querySelector('[data-desc-confirm-error]');
      var syncConfirmVisibility = function () {
        if (unconfirmedLine) unconfirmedLine.hidden = confirmed || !textarea || textarea.value !== loadedText || !textarea.value.trim();
      };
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
            if (conflict) { conflict.textContent = T('Mô tả vừa đổi ở nơi khác'); conflict.hidden = false; }
          } else if (confirmError) {
            confirmError.textContent = T('Không kết nối được. Thử lại nhé.');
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
    row.insertAdjacentHTML('beforeend', '<button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-post-description>' + esc(T('Viết lại từ tin gốc')) + '</button><div class="tn-card" data-desc-draft hidden></div>');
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
        draft.appendChild(el('div', 'tn-hint', T('Dòng đã bỏ')));
        dropped.forEach(function (item) {
          var line = el('div', item.can_add ? 'desc-dropped desc-dropped--add' : 'desc-dropped');
          var text = el('div', item.warn ? 'tn-hint is-bad' : 'tn-hint', item.text || '');
          line.appendChild(text);
          if (item.can_add) {
            var addButton = el('button', 'tn-btn tn-btn--soft tn-btn--sm', T('Thêm lại'));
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
            line.appendChild(el('div', 'tn-hint is-bad', T('Giống lời ra lệnh cho máy, đã bỏ và không thêm lại được.')));
          }
          draft.appendChild(line);
        });
      }
      if (description) {
        var useRow = el('div', 'desc-use');
        var useButton = el('button', 'tn-btn tn-btn--primary tn-btn--sm', T('Dùng'));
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
      var busy = el('div', 'desc-busy', T('Đang soạn mô tả…'));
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

  /* ---------------------------------------------------------------- hỏi trùng căn (409 duplicate_listing) */
  function duplicateAsk(m) {
    var st = { api: null, question: null };
    m.el.addEventListener('click', function (e) {
      var upd = e.target.closest && e.target.closest('[data-dup-update]');
      if (upd && st.api && st.lastBody) {   // mở màn chọn trường (N5), gửi kèm chính thân form
        var c = ((st.question || {}).candidates || [])[0];
        if (c && c.preview) { PF.haptic.tap(); F.open('/dupupdate/form', { cand: c, body: st.lastBody }); return; }
      }
      if (!e.target.closest || !e.target.closest('[data-dup-new]') || !st.api) return;
      PF.haptic.tap(); st.api.submit({ duplicate_action: 'new' });
    });
    st.show = function (e, api, prefix) {
      var d = st.question || e.data || {}, cs = d.candidates || [], host = m.el.querySelector('[data-banner]');
      api.banner('warn', T('Có thể trùng căn'), (prefix ? prefix + ' ' : '') + (d.error_vi ? SV(d.error_vi) : UI.errorText(e)));
      host.insertAdjacentHTML('beforeend', '<div data-dup>' + (cs.length ? '<p class="tn-hint v3-dup__t">' + esc(T('Bấm vào một căn để mở căn đó.')) + '</p>' + U3.rows(cs.map(function (c) {
        var price = MONEY_EN(UI.fmtPrice(c.price_vnd)), sub = [price ? T('{price}/tháng', { price: price }) : '', c.district || ''].filter(Boolean).join(' · ');
        return U3.row({ to: '/listings/' + encodeURIComponent(c.id), icon: 'building', label: c.name || T('Căn'), sub: sub });
      })) : '') + (st.canUpdate && cs[0] && cs[0].preview ? '<p class="v3-dup__b"><button type="button" class="tn-btn" data-dup-update>' + I.refresh(16) + esc(T('Cập nhật căn cũ')) + '</button></p>' : '') +
        '<p class="v3-dup__b"><button type="button" class="tn-btn tn-btn--soft" data-dup-new>' + I.plus(16) + esc(T('Vẫn tạo mới')) + '</button></p></div>');
      try { host.scrollIntoView({ block: 'start', behavior: 'smooth' }); } catch (x) { /* bỏ qua */ }
      st.api = api;
    };
    return st;
  }

  /* GEOLITE: gợi ý quận dưới ô Khu vực khi quận còn trống. Danh sách do máy chủ trả (district_options), JS không tự tính. */
  function bindDistrictChips(body, formApi, options, state) {
    if (state.picked || !Array.isArray(options) || !options.length) return;
    var row = body.querySelector('[data-row="district"]');
    if (!row) return;
    row.insertAdjacentHTML('afterend', '<div class="tn-chips tn-chips--wrap v3-district-chips" data-district-chips><p class="tn-fr__hint">' + (esc(options.length > 6 ? T('Chưa xác định được quận. Chọn một quận bên dưới hoặc trong ô phía trên.') : T('Đường này có tin ở các quận sau, chạm để chọn.'))) + '</p>' + options.map(function (name) { return UI.chip(name, { attrs: 'data-district-pick="' + esc(name) + '"' }); }).join('') + '</div>');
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

  /* ---------------------------------------------------------------- F1 /listings/new (F2 = lỗi của chính form này) */
  App.route('/listings/new', T('Đăng căn mới'), function (ctx) {
    var m = F3.mount(ctx), pre = F.take('/listings/new'), formApi = null;
    var picker = photoPicker([], function () {}, null, true);
    var dup = duplicateAsk(m);
    dup.canUpdate = true;
    function vals() { return formApi ? formApi.values() : {}; }
    bindSteppers(m, function () { return formApi; });
    formApi = F3.create(m, {
      polish: true, title: T('Đăng căn mới'), mainText: 'Đăng căn', what: 'form thêm căn', validateServerRequired: true,
      sections: trSections(listingSections(vals)),
      values: pre.values || {},
      load: function () {
        return Promise.all([
          F3.loadListingCodes(),
          API.profile().then(function (profile) { return profile; }, function () { return { phone: '' }; })
        ]).then(function (parts) {
          return { values: Object.assign({ primary_phone: s(parts[1] && parts[1].phone) }, pre.values || {}) };
        });
      },
      mainDisabled: function () { return !picker.newUrls().length || picker.pending(); },
      validate: function () { if (picker.newUrls().length) return {}; picker.flag(); return { photos: T('Thêm ít nhất 1 ảnh trước khi lưu.') }; },
      afterPaint: function (body) {
        picker.bind(body.querySelector('[data-photo-picker="photos"]'));
        /* Rời một ô khác khi chưa có ảnh: nút đáy đang khoá, nên báo lý do ở khối ảnh. */
        if (body.addEventListener) body.addEventListener('focusout', function (ev) {
          var t = ev.target;
          if (t && t.closest && !t.closest('[data-photo-picker]') && /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName || '')) picker.flag();
        });
      },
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
        var savedText = waiting ? T('Căn đang <b>chờ ảnh</b> (chưa đăng). Gửi ảnh qua bot để hoàn tất.') : (res.status === 'submitted' ? T('Căn đã được đăng.') : T('Căn đã được lưu nhưng chưa đăng.')); // display-only
        var steps = UI.sec(T('Gửi ảnh cho bot')) + (link ? UI.rows([
          '<div class="tn-row">' + UI.numTile(1, 'blue') + '<span class="tn-row__lb">' + esc(T('Bấm Gửi ảnh qua bot.')) + '</span></div>',
          '<div class="tn-row">' + UI.numTile(2, 'orange') + '<span class="tn-row__lb">' + esc(T('Gửi tất cả ảnh của căn này một lần.')) + '</span></div>'
        ]) : '<div class="tn-card">' + UI.note('camera', T('Chưa có nút Gửi ảnh qua bot. Mở cuộc trò chuyện với bot và gửi ảnh của căn này.')) + '</div>');
        return F.doneCard('check', 'green', T('Đã lưu căn'), savedText,
            '<div>' + UI.pill(waiting ? T('Chờ ảnh') : T('Còn trống'), waiting ? 'soon' : 'open') + '</div>' +
            '<p class="tn-hint">' + T('Điểm tin hiện tại <b>{score}/100</b>', { score: score }) + (missing.length ? T(' · còn thiếu: {items}', { items: esc(missingText(missing)) }) : '') + '</p>' +
            '<button type="button" class="tn-btn tn-btn--quiet" data-again>' + I.plus(16) + esc(T('Thêm căn khác')) + '</button>') + (waiting ? steps : '');
      },
      afterDone: function (res, body, api) {
        var again = body.querySelector('[data-again]');
        if (again) again.addEventListener('click', function () { PF.haptic.tap(); api.reset(); });
      },
      doneButtons: function (res) {
        var link = botLink(res), id = res.id;
        function view() { App.replace('/listings/' + encodeURIComponent(id)); }
        if (link && res.status === 'pending_info') return { main: { text: T('Gửi ảnh qua bot'), onClick: function () { PF.haptic.tap(); PF.openBotLink(link); } }, secondary: { text: T('Xem căn'), onClick: view } };
        return { main: { text: T('Xem căn'), onClick: view } };
      }
    });
    return formApi;
  });

  /* ---------------------------------------------------------------- F3 /listings/:id/edit */
  App.route('/listings/:id/edit', T('Sửa căn'), function (ctx) {
    var m = F3.mount(ctx), id = ctx.params.id, original = null, canUsePostDescription = false, districtChips = { bound: false, picked: false }, formApi = null;
    var picker = photoPicker([], function () {});
    var dup = duplicateAsk(m);
    /* V3FIX 27/11: chỉ đổi ảnh (thêm/xoá) làm nút Lưu bật (extraChanged) nhưng forms.js v2 bỏ qua lần bấm khi không trường
     * nào đổi -> bấm không báo gì. Ghi dấu ảnh vào ô "photos" của form để lần bấm đi tiếp; build() bỏ ô này khỏi thân gửi. */
    var photosInitial, photosSent = false;
    function photoChanged() {
      if (!formApi || photosInitial === undefined) return;
      var want = picker.changed() ? 'photos:' + Date.now() : photosInitial;
      if (picker.changed() && String(formApi.values().photos || '').indexOf('photos:') === 0) return;
      formApi.set('photos', want);
    }
    function vals() { return formApi ? formApi.values() : {}; }
    bindSteppers(m, function () { return formApi; });
    formApi = F3.create(m, {
      polish: true, title: T('Sửa căn'), mainText: 'Lưu thay đổi', what: 'thông tin căn', notFound: 'listings', requireChange: true, showChanged: true, dirtyLine: true,
      sections: trSections(listingEditSections(vals)), clientField: false,
      mainDisabled: function () { return picker.pending(); },
      extraChanged: function () { return picker.changed(); },
      afterPaint: function (body, api) {
        if (photosInitial === undefined) photosInitial = api.values().photos;
        picker.bind(body.querySelector('[data-photo-picker="photos"]'));
        bindPostDescriptionButton(body, api, id, { rewrite: canUsePostDescription, view: original && original.description_view });
        if (original && !original.district) bindDistrictChips(body, api, original.district_options, districtChips);
      },
      load: function () {
        return Promise.all([F3.loadListingCodes(), F3.loadAreaOptionsForForm(), API.listing(id)]).then(function (parts) {
          return parts[2];
        }).then(function (d) {
          canUsePostDescription = d.can_rewrite_description === true;
          original = d; editLocationDetail = d;
          var missing = d.missing_required || [];
          picker = photoPicker(d.photos || [], photoChanged, function (entryId) { return API.deleteListingPhoto(id, entryId); });
          return {
            sub: UI.listingTitle(d).replace(/^—\s*/, '') + (missing.length ? ' · ' + missingLine(missing, 'Thiếu') : ''),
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
      build: function (values, changed, initial) {
        var b = listingBody(values, changed.filter(function (n) { return n !== 'photos'; }), true, initial);
        photosSent = picker.changed();
        if (picker.newUrls().length) b.fields.photo_add_urls = picker.newUrls();
        return b;
      },
      /* Lần Vẫn tạo mới: máy chủ đã lưu các trường và ảnh của lần 409, nên chỉ gửi lại duplicate_action (không gửi lại ảnh, không expected). */
      send: function (body, key, extra) {
        if (extra && extra.duplicate_action) return API.updateListing(id, {}, null, extra.duplicate_action);
        return API.updateListing(id, body.fields, body.expected);
      },
      onConflict: function (e, api) {
        if (e.status === 409 && e.code === 'duplicate_listing') { dup.question = e.data || {}; dup.show(e, api, ''); return true; }
        if (e.status !== 409 || e.code !== 'conflict') return false;
        api.banner('warn', T('Căn đã được sửa ở nơi khác'), ADDR(T('Những gì __ADDRESS__ đã nhập vẫn còn nguyên.')), '<button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-reload>' + esc(T('Tải lại')) + '</button>');
        return true;
      },
      renderDone: function (res) {
        var n = (res.updated || []).length, saved = n || photosSent, fresh = res.listing || null;
        var text = n ? TN(photosSent ? 'Đã cập nhật {n} mục của căn và ảnh.' : 'Đã cập nhật {n} mục của căn.', n) : (photosSent ? T('Đã cập nhật ảnh của căn.') : ADDR(T('Những giá trị __ADDRESS__ nhập giống bản đang có.')));
        /* Số mục thiếu tính lại từ căn máy chủ trả sau khi lưu (không giữ số cũ lúc mở form). */
        var left = fresh && Array.isArray(fresh.missing_required) ? fresh.missing_required : null;
        var leftLine = left === null ? '' : '<p class="tn-hint">' + (left.length ? esc(missingLine(left, 'Còn thiếu')) : esc(T('Đã đủ các mục bắt buộc.'))) + '</p>';
        return F3.noticeBox(res.notice) + F.doneCard('check', 'green', saved ? T('Đã lưu thay đổi') : T('Không có gì đổi'), text,
          (fresh && fresh.status === 'pending_info' ? '<div>' + UI.pill(T('Chờ ảnh'), 'soon') + '</div>' : '') + leftLine);
      },
      doneButtons: function () { return { main: { text: T('Xong'), onClick: function () { App.back(); } } }; }
    });
    return formApi;
  });
})();
