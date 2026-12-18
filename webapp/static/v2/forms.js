/* TrueNest v2 - bộ dựng form nhập/sửa dùng chung (thêm/sửa căn, thêm/sửa khách, đặt lịch xem, ghi nhận hoa hồng).
 * Không gọi fetch và không đọc đối tượng nền tảng: gọi API qua TrueNestAPI (api2.js), nút gốc/rung/xác nhận qua
 * TrueNestPlatform (platform.js). Màu chỉ đi qua biến ở tokens.css (xem khối "Form nhập/sửa" ở app2.css).
 *
 * Một form = Forms.create(ctx, cfg). Trang nhận về { buttons, onShow, onHide, destroy, confirmLeave } cho router.
 *   - MainButton là hành động chính duy nhất (router vẽ nút thay trong nội dung khi ngoài Telegram / Telegram cũ).
 *   - Có thay đổi chưa lưu: bật xác nhận khi đóng app (enableClosingConfirmation) và hỏi lại khi bấm Quay lại.
 *   - Mã Idempotency-Key sinh một lần khi mở form, gửi lại đúng mã đó ở mọi lần gửi/thử lại; mở form mới (hoặc
 *     "Thêm căn khác") thì mã mới.
 *   - Lỗi: ô sai hiện lỗi ngay dưới ô (mảng fields của máy chủ); tiền dưới 1.000 đ (price_maybe_millions) hiện
 *     "Ý anh là X triệu?" kèm nút điền sẵn suggested_value; 429 hiện câu của máy chủ kèm dòng của máy chủ (dữ liệu còn giữ, mức cảnh báo); 401 là trạng thái hết phiên;
 *     lỗi mạng giữ nguyên những gì đã nhập và cho thử lại cùng mã.
 */
(function (root) {
  'use strict';
  var UI = root.TrueNestUI, API = root.TrueNestAPI, App = root.TrueNestApp, PF = root.TrueNestPlatform, I = UI.ICON, esc = UI.esc;
  var T = UI.T || function (s, o) { return o ? String(s).replace(/\{(\w+)\}/g, function (m, k) { return k in o ? String(o[k]) : m; }) : String(s); }, TN = UI.TN || function (s, n, o) { return T(s, Object.assign({ n: n }, o || {})); };
  var LANG_EN = function () { return !!(UI.lang && UI.lang() === 'en'); }, SV = UI.sv || function (x) { return x; }, ADDR = UI.addressText || function (x) { return String(x).replace(/__ADDRESS__/g, UI.address ? UI.address() : 'bạn'); };   /* BROKER-EN nhom 3b: chu khung form qua T(); tieng Viet khong doi, thieu khoa -> giu chu Viet */
   /* BROKER-EN nhom 3b: chu khung form qua T(); tieng Viet khong doi, thieu khoa -> giu chu Viet */

  /* ---------- chuyển dữ liệu điền sẵn giữa các trang (vd chi tiết khách -> form đặt lịch) ---------- */
  var pending = {};
  function take(path) { var d = pending[path]; delete pending[path]; return d || {}; }
  function open(path, data) { pending[path] = data || {}; App.go(path); }

  /* ---------- tiền ---------- */
  /** Chuỗi gõ vào ô tiền -> { value, n, preview }. Số thuần gửi dưới dạng số (đồng); chữ có đơn vị ("14tr", "500k") gửi nguyên
   *  chuỗi để máy chủ đọc như bot. Dưới 1.000 đ thì máy chủ trả price_maybe_millions + suggested_value. */
  function legacyMoneyParse(raw) {
    var s = String(raw == null ? '' : raw).trim();
    if (!s) return { value: '', n: NaN, preview: '' };
    var short = /^(\d+(?:[.,]\d+)?)\s*(tr|triệu|trieu|m|k|nghìn|ngàn)$/i.exec(s);
    if (short) {
      var base = Number(short[1].replace(',', '.')), u = short[2].toLowerCase();
      var n0 = base * ((u === 'k' || u === 'nghìn' || u === 'ngàn') ? 1e3 : 1e6);
      return { value: s, n: n0, preview: n0 };
    }
    var t = s.replace(/\s/g, '');
    if (/^\d{1,3}([.,]\d{3})+$/.test(t)) t = t.replace(/[.,]/g, ''); else t = t.replace(',', '.');
    var n = Number(t);
    return isFinite(n) && /^\d+(\.\d+)?$/.test(t) ? { value: n, n: n, preview: n } : { value: s, n: NaN, preview: '' };
  }
  function fmtNum(n) { return Number(n).toLocaleString('vi-VN'); }
  var MONEY_UNITS = {
    'tỷ': 1e9, 'tỉ': 1e9, ty: 1e9, ti: 1e9,
    'triệu': 1e6, trieu: 1e6, tr: 1e6, 'củ': 1e6, cu: 1e6, m: 1e6,
    'nghìn': 1e3, 'ngàn': 1e3, nghin: 1e3, ngan: 1e3, k: 1e3
  };
  var MONEY_CURRENCIES = { 'đ': 1, 'đồng': 1, dong: 1, vnd: 1, 'vnđ': 1 };
  function moneyNumber(raw, withUnit) {
    var seps = raw.match(/[.,]/g) || [];
    if (!seps.length) return { n: Number(raw), decimal: false };
    var parts = raw.split(/[.,]/);
    if (seps.length === 1) {
      if (parts[1].length === 3) return withUnit ? null : { n: Number(parts[0] + parts[1]), decimal: false };
      if (!withUnit) return null;
      return { n: Number(parts[0] + '.' + parts[1]), decimal: true };
    }
    if (seps.some(function (sep) { return sep !== seps[0]; }) || parts[0].length < 1 || parts[0].length > 3 ||
        parts.some(function (part, index) { return index > 0 && part.length !== 3; }) || withUnit) return null;
    return { n: Number(parts.join('')), decimal: false };
  }
  /** Browser preview of db/money.py:parse_money. The server remains authoritative. */
  function moneyRead(raw) {
    var text = String(raw == null ? '' : raw).trim().toLocaleLowerCase();
    if (!text || /\n/.test(text)) return null;
    var toks = [], pos = 0, token = /\s*(?:(\d+(?:[.,]\d+)*)|(\p{L}+))/uy;
    while (pos < text.length) {
      token.lastIndex = pos;
      var match = token.exec(text);
      if (!match || match.index !== pos || token.lastIndex === pos) return null;
      toks.push(match[1] ? ['num', match[1]] : ['word', match[2]]);
      pos = token.lastIndex;
    }
    if (toks.length && toks[toks.length - 1][0] === 'word' && MONEY_CURRENCIES[toks[toks.length - 1][1]]) toks.pop();
    if (!toks.length || toks[0][0] !== 'num') return null;
    var comps = [], i = 0;
    while (i < toks.length) {
      if (toks[i][0] !== 'num') return null;
      var num = toks[i][1], unit = null;
      if (i + 1 < toks.length && toks[i + 1][0] === 'word') {
        unit = toks[i + 1][1];
        if (!MONEY_UNITS[unit]) return null;
        i += 2;
      } else i++;
      comps.push([num, unit]);
    }
    if (comps.length === 1 && comps[0][1] == null) {
      var bare = moneyNumber(comps[0][0], false);
      return bare && bare.n >= 1000 ? Math.round(bare.n) : null;
    }
    var total = 0, prevMult = null, prevDecimal = false;
    for (var c = 0; c < comps.length; c++) {
      var part = comps[c][0], word = comps[c][1];
      if (word == null) {
        if (c !== comps.length - 1 || prevMult == null || prevDecimal || !/^\d+$/.test(part) || part.length > 3) return null;
        total += Number(part) * prevMult / Math.pow(10, part.length);
        break;
      }
      if (prevDecimal) return null;
      var mult = MONEY_UNITS[word], parsed = moneyNumber(part, true);
      if (!parsed || (prevMult != null && (mult >= prevMult || parsed.n * mult >= prevMult))) return null;
      total += parsed.n * mult;
      prevMult = mult;
      prevDecimal = parsed.decimal;
    }
    total = Math.round(total);
    return total > 0 ? total : null;
  }
  function moneyParse(raw) {
    var original = String(raw == null ? '' : raw), s = original.trim(), read = moneyRead(s);
    if (read != null) return { value: String(read), n: read, preview: read };
    if (/\p{L}/u.test(s)) return { value: original, n: NaN, preview: '' };
    var compact = s.replace(/[^\d.,]/g, '');
    var decimal = compact.match(/^(\d+)[.,](\d{1,2})$/);
    if (decimal) {
      var dv = Number(decimal[1] + '.' + decimal[2]);
      return isFinite(dv) ? { value: decimal[1] + '.' + decimal[2], n: dv, preview: dv } : { value: s, n: NaN, preview: '' };
    }
    var digits = s.replace(/\D/g, '');
    if (!digits) return { value: '', n: NaN, preview: '' };
    var n = Number(digits);
    return isFinite(n) ? { value: digits, n: n, preview: n } : { value: s, n: NaN, preview: '' };
  }
  function moneyFormat(raw) {
    var s = String(raw == null ? '' : raw).trim(), decimal = s.match(/^(\d+)([.,])(\d{1,2})$/), trailing = s.match(/^(\d+)([.,])$/);
    if (/\p{L}/u.test(s)) return s;
    if (decimal) return decimal[1].replace(/\B(?=(\d{3})+(?!\d))/g, '.') + decimal[2] + decimal[3];
    if (trailing) return trailing[1].replace(/\B(?=(\d{3})+(?!\d))/g, '.') + trailing[2];
    var digits = s.replace(/\D/g, '');
    return digits.replace(/\B(?=(\d{3})+(?!\d))/g, '.');
  }
  function moneyFormatInput(input) {
    var raw = String(input.value == null ? '' : input.value);
    if (/[\p{L}\s]/u.test(raw)) {
      var rawCaret = input.selectionStart == null ? raw.length : input.selectionStart;
      return { value: raw, digits: raw.replace(/\D/g, ''), caret: rawCaret };
    }
    var before = raw.slice(0, input.selectionStart == null ? raw.length : input.selectionStart);
    var digitsBefore = before.replace(/\D/g, '').length;
    var formatted = moneyFormat(raw), caret = 0, seen = 0;
    input.value = formatted;
    while (caret < formatted.length && seen < digitsBefore) {
      if (/\d/.test(formatted.charAt(caret))) seen++;
      caret++;
    }
    if (/[.,]$/.test(before) && caret < formatted.length && /[.,]/.test(formatted.charAt(caret))) caret++;
    if (input.setSelectionRange) input.setSelectionRange(caret, caret);
    return { value: formatted, digits: formatted.replace(/\D/g, ''), caret: caret };
  }
  function moneyCommit(input) {
    var read = moneyRead(input.value);
    if (read != null) input.value = fmtNum(read);
    else input.value = moneyFormat(input.value);
    var caret = input.value.length;
    if (input.setSelectionRange) input.setSelectionRange(caret, caret);
    return { value: input.value, digits: input.value.replace(/\D/g, ''), caret: caret };
  }
  function legacyMoneyHint(raw) {
    var m = moneyParse(raw);
    if (!isFinite(m.n)) return '';
    if (m.n >= 1000) return '= ' + fmtNum(Math.round(m.n)) + ' đ';
    return 'Dưới 1.000 đ. Nếu ý là ' + (Math.round(m.n * 10) / 10).toString().replace('.', ',') + ' triệu, gõ ' + (Math.round(m.n * 10) / 10).toString().replace('.', ',') + 'tr.';
  }
  function trieu(vnd) { var n = (Math.round(Number(vnd) / 1e5) / 10).toString(); return LANG_EN() ? n + 'M' : n.replace('.', ',') + ' triệu'; }
  function nghin(vnd) { return fmtNum(Math.round(Number(vnd) / 1e3)) + (LANG_EN() ? 'K' : ' nghìn'); }

  function moneyHint(raw, fieldName) {
    if (/^\s*\d+[.,]\d{1,2}\s*$/.test(String(raw == null ? '' : raw))) return '';
    var m = moneyParse(raw);
    if (!isFinite(m.n) || m.n >= 1000) return '';
    return /(?:management_fee|electricity_price|water_price)/.test(String(fieldName || '')) ? T('Giá trị dưới 1.000 đ sẽ được máy chủ hỏi lại theo nghìn.') : T('Giá trị dưới 1.000 đ sẽ được máy chủ hỏi lại theo triệu.');
  }

  function dateDisplay(raw) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(raw || '').trim());
    if (!m) return '';
    return LANG_EN() ? String(+m[3]) + ' ' + ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][+m[2] - 1] + ' ' + m[1] : m[3] + '/' + m[2] + '/' + m[1];
  }
  function moveInPicker(input) {
    var today = UI.dayKey(Math.floor(Date.now() / 1000));
    var max = String(Number(today.slice(0, 4)) + 2) + today.slice(4);
    var weekdays = T('T2 T3 T4 T5 T6 T7 CN').split(' ');
    var months = LANG_EN() ? ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'] : ['Tháng 1', 'Tháng 2', 'Tháng 3', 'Tháng 4', 'Tháng 5', 'Tháng 6', 'Tháng 7', 'Tháng 8', 'Tháng 9', 'Tháng 10', 'Tháng 11', 'Tháng 12'];
    root.TrueNestDayPicker.open({ today: today, min: today, max: max, value: input.value,
      labels: { title: T('Chọn ngày'), close: T('Đóng'), prev: T('Tháng trước'), next: T('Tháng sau'), today: T('Hôm nay'), weekdays: weekdays, months: months },
      onPick: function (day) { input.value = day; input.dispatchEvent(new Event('input', { bubbles: true })); input.dispatchEvent(new Event('change', { bubbles: true })); }
    });
  }

  function tagNorm(raw) { return String(raw == null ? '' : raw).trim().toLocaleLowerCase(); }

  /** Câu hiện cạnh ô lỗi. Máy chủ gửi error_vi ở lỗi đầu tiên (cấp ngoài) và, riêng hồ sơ, ở từng lỗi: dùng nguyên văn.
   *  Câu mở đầu bằng mã trường thô (vd "closed_at chưa hợp lệ...") không dùng được cho người đọc, khi đó rơi về câu theo lý do. */
  function serverText(it, top) {
    var vi = (it && it.error_vi) || (top && top.error_vi &&
      (top.field === (it && it.field) || !top.field) ? top.error_vi : '');
    if (vi && vi.trim() && !/^[a-z]+_[a-z_0-9]*\b/.test(vi.trim())) return SV(vi);
    return UI.errorText({ code: (it && it.reason) || (top && top.reason) || 'bad_field' });
  }

  /* BEDS4 (Khanh 09/12): chips "Studio / 1 / 2 / 3 / 4+" in ONE row; the chip "4+" opens a second row
   * "at least N bedrooms" (4 / 5 / 6 / 7+). cfg f.bedsMore = { main: '4+', options: [[value, label]...], title, note(n), mainLabel(value) }.
   * The N+ choices exclude each other; the other chips keep their multi-choice behaviour. */
  function moreOf(f, v) {
    var all = (f.bedsMore.options || []).map(function (o) { return String(o[0]); });
    return (Array.isArray(v) ? v : []).filter(function (x) { return all.indexOf(String(x)) >= 0; })[0];
  }
  function bedsMoreInner(f, v, options) {
    var cfg = f.bedsMore, picked = moreOf(f, v), list = Array.isArray(v) ? v : [];
    var main = '<div class="seg" role="group" aria-label="' + esc(f.label) + '" data-chips="' + esc(f.name) + '" data-field="' + esc(f.name) + '">' + options.map(function (o) {
      if (String(o[0]) === String(cfg.main)) {
        var shown = picked && cfg.mainLabel ? cfg.mainLabel(picked) : o[1];
        return '<button type="button" data-v="' + esc(o[0]) + '" data-more-main aria-expanded="' + (!!picked) + '" aria-pressed="' + (!!picked) + '">' + esc(shown) + '</button>';
      }
      var on = list.some(function (x) { return String(x) === String(o[0]); });
      return '<button type="button" data-v="' + esc(o[0]) + '" aria-pressed="' + on + '">' + esc(o[1]) + '</button>';
    }).join('') + '</div>';
    if (!picked) return main;
    var n = String(picked).replace(/\+$/, '');
    return main + '<div class="tn-more" data-more-sub="' + esc(f.name) + '"><div class="tn-more__t">' + esc(cfg.title) + '</div>' +
      '<div class="seg" role="group" aria-label="' + esc(cfg.title) + '">' + cfg.options.map(function (o) {
        return '<button type="button" data-more-v="' + esc(o[0]) + '" aria-pressed="' + (String(o[0]) === String(picked)) + '">' + esc(o[1]) + '</button>';
      }).join('') + '</div><p class="tn-more__n" data-more-note>' + esc(cfg.note(n)) + '</p></div>';
  }

  /* ---------- HTML một ô ---------- */
  function fieldHtml(f, v, st, allValues, guessedFields, texts) {
    var id = 'f-' + f.name, lb;
    var req = f.required ? '<em data-req>' + esc(T('bắt buộc')) + '</em>' : (f.optional ? '<em>' + esc(T('không bắt buộc')) + '</em>' : '');
    var tag = (f.type === 'chips' || f.type === 'tag_list' || f.type === 'client' || f.type === 'listings') ? 'span' : 'label';
    var guessed = Array.isArray(guessedFields) && guessedFields.indexOf(f.name) >= 0;
    lb = '<' + tag + ' class="tn-fr__lb"' + (tag === 'label' ? ' for="' + id + '"' : '') + '><span>' + esc(f.label) + '</span>' + (guessed ? '<span class="tn-fr__guess">' + esc(T('bot đoán')) + '</span>' : '') + req + '</' + tag + '>';
    var inner = '', options = typeof f.options === 'function' ? f.options(allValues || {}, v) : (f.options || []),
      suggestions = typeof f.suggestions === 'function' ? f.suggestions() : (f.suggestions || []);
    if (f.keep && v && f.keep(allValues || {}, v) && !options.some(function (o) { return String(o[0]) === String(v); })) options = options.concat([[v, v]]);
    switch (f.type) {
      case 'chips':
        if (f.bedsMore) { inner = '<div data-more-wrap="' + esc(f.name) + '">' + bedsMoreInner(f, v, options) + '</div>'; break; }
        if (f.multi && typeof f.extraOptions === 'function') options = options.concat(f.extraOptions(v, allValues) || []);
        var chipsAttr = f.uiName ? ' data-chips="' + esc(f.uiName) + '" data-field="' + esc(f.name) + '"' : ' data-chips="' + f.name + '"';
        inner = '<div class="seg" role="group" aria-label="' + esc(f.label) + '"' + chipsAttr + '>' + options.map(function (o) {
          var on = f.multi ? (Array.isArray(v) && v.some(function (x) { return String(x) === String(o[0]); })) : String(v) === String(o[0]);
          return '<button type="button" data-v="' + esc(o[0]) + '" aria-pressed="' + on + '">' + esc(o[1]) + '</button>';
        }).join('') + '</div>';
        break;
      case 'tag_list':
        var tags = Array.isArray(v) ? v : [], tagText = {};
        /* Giá trị lưu là mã; chip đã chọn hiện nhãn của gợi ý cùng mã (mục gõ tay không có nhãn thì hiện nguyên văn). */
        suggestions.forEach(function (sg) { if (Array.isArray(sg)) tagText[sg[0]] = sg[1]; });
        var chosenTags = tags.map(tagNorm);
        var offeredSuggestions = suggestions.filter(function (item) {
          var code = Array.isArray(item) ? item[0] : item, text = Array.isArray(item) ? item[1] : item;
          return chosenTags.indexOf(tagNorm(code)) < 0 && chosenTags.indexOf(tagNorm(text)) < 0;
        });
        inner = '<div class="tn-tag-list" data-tag-list="' + f.name + '"><div class="tn-fr__chosen" data-tag-items="' + f.name + '">' + tags.map(function (item) {
          var shown = Object.prototype.hasOwnProperty.call(tagText, item) ? tagText[item] : item;
          return UI.chip(shown, { on: true, x: true, attrs: 'data-tag-remove="' + esc(item) + '" data-field="' + f.name + '" aria-label="' + esc(T('Bỏ {item}', { item: shown })) + '"' });
        }).join('') + '</div><div class="tn-fr__btns"><input type="text" data-tag-input="' + f.name + '" maxlength="40" placeholder="' + esc(T('Thêm mục…')) + '" aria-label="' + esc(T('Thêm {label}', { label: LANG_EN() && /^[A-Z][a-z]/.test(String(f.label)) ? String(f.label).charAt(0).toLowerCase() + String(f.label).slice(1) : f.label })) + '"><button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-tag-add="' + f.name + '" hidden>' + esc(T('Thêm')) + '</button></div>' +
          (offeredSuggestions.length ? '<div class="tn-fr__hint">' + esc(T('Gợi ý:')) + ' ' + offeredSuggestions.map(function (item) { var code = Array.isArray(item) ? item[0] : item, text = Array.isArray(item) ? item[1] : item; return '<button type="button" class="tn-btn tn-btn--quiet tn-btn--sm" data-tag-add="' + f.name + '" data-tag-value="' + esc(code) + '">' + esc(text) + '</button>'; }).join('') + '</div>' : '') + '</div>';
        break;
      case 'select':
        inner = '<select id="' + id + '" name="' + f.name + '"><option value="">' + esc(f.placeholder || T('Chọn…')) + '</option>' + options.map(function (o) {
          return '<option value="' + esc(o[0]) + '"' + (String(v) === String(o[0]) ? ' selected' : '') + '>' + esc(o[1]) + '</option>';
        }).join('') + '</select>';
        break;
      case 'suggest':
        inner = '<input id="' + id + '" name="' + f.name + '" type="text" inputmode="text" autocomplete="off" value="' + esc(v) + '"' +
          (f.placeholder ? ' placeholder="' + esc(f.placeholder) + '"' : '') + '>' +
          '<div class="tn-fr__hint tn-suggest" data-suggest-list="' + f.name + '" role="listbox"></div>' +
          '<div class="tn-fr__hint" data-offmap="' + f.name + '"' + (v && typeof f.unlisted === 'function' && f.unlisted(v, allValues || {}) ? '' : ' hidden') + '>' + esc(T('Chưa có trên bản đồ')) + '</div>';
        break;
      case 'textarea':
        inner = '<textarea id="' + id + '" name="' + f.name + '" rows="' + (f.rows || 3) + '" placeholder="' + esc(f.placeholder || '') + '"' + (f.maxlength ? ' maxlength="' + f.maxlength + '"' : '') + '>' + esc(v) + '</textarea>';
        break;
      case 'client':
        inner = '<div data-picker="' + f.name + '"></div>';
        break;
      case 'listings':
        inner = '<div class="tn-fr__chosen" data-chosen="' + f.name + '"></div><div class="tn-fr__btns"><button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-pick="' + f.name + '">' + I.plus(16) + esc(f.multi ? T('Thêm căn') : T('Chọn căn')) + '</button>' +
          (f.noneLabel ? '<button type="button" class="tn-btn tn-btn--soft tn-btn--sm tn-btn--toggle" data-none="' + f.name + '" aria-pressed="' + (!(v && v.length)) + '">' + esc(f.noneLabel) + '</button>' : '') + '</div>';
        break;
      case 'note':
        return '<div class="tn-fr" data-row="' + f.name + '"><div class="tn-fr__note">' + I[f.icon || 'camera'](18) + '<span>' + f.html + '</span></div></div>';
      case 'photo_picker':
        return '<div class="tn-fr" data-row="' + f.name + '"><div data-photo-picker="' + f.name + '"></div><div class="tn-fr__err" role="alert" data-err="' + f.name + '" hidden></div></div>';
      default: {
        var moveIn = f.type === 'date' && f.name === 'move_in';
        var type = f.type === 'money' || moveIn ? 'text' : f.type;
        var im = moveIn ? 'none' : (f.type === 'money' ? 'decimal' : (f.type === 'number' ? 'decimal' : (f.type === 'tel' ? 'tel' : 'text')));
        /* Ô ngày / giờ gốc của trình duyệt tự hiện "yyyy-mm-dd" hoặc "--:-- --" bằng tiếng Anh: che bằng chữ tiếng Việt khi còn trống (CSS .tn-dt.is-empty), lang="vi" để máy dùng định dạng Việt nếu được. */
        var dt = f.type === 'date' || f.type === 'time';
        inner = '<input id="' + id + '" name="' + f.name + '" type="' + type + '" inputmode="' + im + '" autocomplete="off" value="' + esc(f.type === 'money' ? moneyFormat(v) : v) + '"' +
          (f.type === 'money' ? ' pattern="[0-9.,]*" data-money' : '') +
          (dt ? ' lang="' + (LANG_EN() ? 'en' : 'vi') + '" class="tn-dt' + (v ? '' : ' is-empty') + '" data-ph="' + esc((texts && texts.edit_field_move_in) || T(f.type === 'date' ? 'Chọn ngày' : 'Chọn giờ')) + '"' + (f.type === 'time' ? ' step="60"' : '') : '') +
          (moveIn ? ' readonly data-move-in-picker' : '') +
          (f.placeholder ? ' placeholder="' + esc(f.placeholder) + '"' : '') + (f.min ? ' min="' + esc(typeof f.min === 'function' ? f.min() : f.min) + '"' : '') + (f.max ? ' max="' + esc(typeof f.max === 'function' ? f.max() : f.max) + '"' : '') + (f.maxlength ? ' maxlength="' + f.maxlength + '"' : '') + '>';
        if (f.type === 'money' && (!texts || (texts.money_unit_tr && texts.money_unit_k))) {
          inner = '<div class="tn-money-unit">' + inner +
            '<button type="button" data-money-unit="tr">' + esc(texts ? texts.money_unit_tr : T('tr')) + '</button>' +
            '<button type="button" data-money-unit="k">' + esc(texts ? texts.money_unit_k : T('k')) + '</button></div>';
        }
      }
    }
    var hint = f.type === 'money' ? (texts ? '' : moneyHint(v, f.name)) : (f.hint || (f.type === 'date' ? T('Bấm vào ô để chọn ngày (ngày/tháng/năm)') : f.type === 'time' ? T('Bấm vào ô để chọn giờ, ví dụ 14:30') : ''));
    if (f.name === 'available_from') inner += '<button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-now-date>' + esc(T('Trống ngay')) + '</button>';
    return '<div class="tn-fr" data-row="' + f.name + '">' + lb + inner +
      (f.type === 'date' ? '<div class="tn-fr__hint" data-date-display="' + f.name + '"' + (v ? '' : ' hidden') + '>' + esc(dateDisplay(v)) + '</div>' : '') +
      '<div class="tn-fr__hint" data-hint="' + f.name + '"' + (hint ? '' : ' hidden') + '>' + esc(hint) + '</div>' +
      '<div class="tn-fr__err" role="alert" data-err="' + f.name + '" hidden></div></div>';
  }

  function create(ctx, cfg) {
    var el = ctx.el;
    function tr(key, fallback) {
      return cfg.texts && Object.prototype.hasOwnProperty.call(cfg.texts, key)
        ? cfg.texts[key] : fallback;
    }
    var requestedField = ctx.query && ctx.query.field;
    var fields = {}, order = [];
    cfg.sections.forEach(function (s) { s.fields.forEach(function (f) { fields[f.name] = f; order.push(f.name); }); });
    /* Listing requirements are server-owned and shared with the bot. */
    if (fields.price_vnd && fields.property_type && (fields.photos || fields.primary_phone)) {
      ['price_vnd', 'primary_phone', 'district', 'photos', 'bedrooms', 'bathrooms',
       'property_type', 'furnishing', 'available_from', 'min_lease_months',
       'deposit_months', 'pet_policy'].forEach(function (n) {
        if (fields[n]) { fields[n].required = true; fields[n].serverRequired = true; }
      });
    }
    var values = {}, initial = {}, guessedFields = [];
    var key = API.newKey();
    var mode = cfg.load ? 'loading' : 'form';
    var busy = false, dirty = false, errState = null, result = null, sessionErr = null, alive = true, sub = cfg.sub || '', missingRows = [];
    var clients = { status: 'idle', items: [], err: null }, clientsFresh = null;
    var labels = {};     // id căn -> tên hiển thị (cho chip đã chọn)
    if (cfg.labels) Object.keys(cfg.labels).forEach(function (k) { labels[k] = cfg.labels[k]; });

    function setInitial(v) {
      values = {}; order.forEach(function (n) { var f = fields[n]; values[n] = v && v[n] !== undefined ? v[n] : ((f.type === 'listings' || f.type === 'tag_list' || f.multi) ? [] : ''); });
      if (v && v.bedroom_choice_labels) values.bedroom_choice_labels = v.bedroom_choice_labels;
      guessedFields = v && Array.isArray(v.guessed_fields) ? v.guessed_fields.slice() : [];
      initial = JSON.parse(JSON.stringify(values));
      dirty = false;
    }
    setInitial(cfg.values || {});

    el.innerHTML = '<div class="tn-page tn-form"' + (cfg.renter ? ' data-renter' : '') + '><h1 class="sr-only">' + esc(cfg.title) + '</h1><div data-banner></div><div data-body></div></div>';
    var bannerEl = el.querySelector('[data-banner]'), bodyEl = el.querySelector('[data-body]');

    /* ---------- trạng thái thay đổi ---------- */
    function same(a, b) { return JSON.stringify(a) === JSON.stringify(b); }
    function changedNames() { return order.filter(function (n) { return !same(values[n], initial[n]); }); }
    function chrome() { if (alive && App.current() === ctx.path) App.refreshChrome(); }
    function updateDirty() {
      var now = changedNames().length > 0;
      if (now !== dirty) { dirty = now; PF.setClosingConfirm(dirty && mode === 'form'); chrome(); }
      /* Không vẽ lại nút khi trạng thái nút không đổi: vẽ lại giữa lúc chạm (blur kéo theo change) làm mất cú chạm đầu. */
      if (cfg.showChanged) order.forEach(function (n) {
        var row = el.querySelector('[data-row="' + n + '"]'); if (row) { row.classList.toggle('is-changed', !same(values[n], initial[n])); var lb = cfg.changedText && row.querySelector('.tn-fr__lb'); if (lb) lb.setAttribute('data-changed-text', cfg.changedText); }
      });
    }

    /* ---------- lỗi ---------- */
    function banner(kind, title, text, extra) {
      bannerEl.innerHTML = '<div class="tn-banner' + (kind === 'warn' ? ' tn-banner--warn' : '') + '" role="alert">' + I.alert(20) + '<div class="tn-banner__t"><b>' + esc(T(title)) + '</b>' + (text ? esc(text) : '') + (extra || '') + '</div></div>';
    }
    function clearBanner() { bannerEl.innerHTML = ''; }
    function clearErrors() {
      el.querySelectorAll('[data-row].is-bad').forEach(function (r) { r.classList.remove('is-bad'); });
      el.querySelectorAll('[data-err]').forEach(function (e) { e.hidden = true; e.innerHTML = ''; });
      errState = null;
    }
    function setError(name, html) {
      var row = el.querySelector('[data-row="' + name + '"]'), e = el.querySelector('[data-err="' + name + '"]');
      if (!row || !e) return false;
      row.classList.add('is-bad'); e.innerHTML = html; e.hidden = false;
      return true;
    }
    function clearOne(name) {
      var row = el.querySelector('[data-row="' + name + '"]'), e = el.querySelector('[data-err="' + name + '"]');
      if (row) row.classList.remove('is-bad');
      if (e) { e.hidden = true; e.innerHTML = ''; }
    }
    function focusFirst(names) {
      for (var i = 0; i < order.length; i++) {
        if (names.indexOf(order[i]) < 0) continue;
        var row = el.querySelector('[data-row="' + order[i] + '"]'); if (!row) continue;
        try { row.scrollIntoView({ block: 'center', behavior: 'smooth' }); } catch (e) { /* bỏ qua */ }
        var inp = row.querySelector('input,select,textarea'); if (inp) { try { inp.focus({ preventScroll: true }); } catch (e2) { /* bỏ qua */ } }
        return;
      }
    }
    function focusRequestedField() {
      if (!requestedField || mode !== 'form') return;
      var name = requestedField;
      requestedField = '';
      focusFirst([name]);
    }
    /** Máy chủ trả fields: [{field, reason}]; suggested_value chỉ đi kèm trường đầu tiên (cấp ngoài). */
    function showFieldErrors(data) {
      var list = (data.fields && data.fields.length) ? data.fields : [{ field: data.field, reason: data.reason }];
      var bad = [], stray = [];
      list.forEach(function (it, idx) {
        var name = (cfg.fieldMap && cfg.fieldMap[it.field]) || it.field;
        var moneyReason = it.reason === 'price_maybe_millions' || it.reason === 'price_maybe_thousands';
        var sug = (idx === 0 && moneyReason) ? data.suggested_value : null;
        var html;
        if (moneyReason && sug) {
          var suggestedText = it.reason === 'price_maybe_thousands' ? nghin(sug) : trieu(sug);
          html = '<span><b>' + esc(ADDR(T('Ý __ADDRESS__ là {amount}?', { amount: suggestedText }))) + '</b></span><button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-accept="' + esc(name) + '" data-val="' + esc(sug) + '">' + esc(T('Đúng, điền {amount}', { amount: suggestedText })) + '</button>';
        } else if (cfg.reasons && cfg.reasons[name] && cfg.reasons[name][it.reason]) html = '<span>' + esc(cfg.reasons[name][it.reason]) + '</span>';
        else html = '<span>' + esc(serverText(it, idx === 0 ? data : null)) + '</span>';
        if (fields[name] && setError(name, html)) bad.push(name); else stray.push(it);
      });
      if (stray.length) banner('bad', tr('form_save_failed', 'Chưa lưu được'),
        (typeof data.error_vi === 'string' && data.error_vi.trim()) ? SV(data.error_vi) :
          (cfg.texts ? tr('form_error_generic', '') : stray.map(function (s) { return UI.errorText({ code: s.reason }).replace(/[.]$/, ''); }).join('; ') + '.'));
      else banner('bad', tr('form_invalid_title', TN('Có {n} ô cần sửa', bad.length)),
        tr('form_invalid_help', T('Sửa các ô màu đỏ rồi bấm {button} lại.', { button: T(cfg.mainText) })));
      focusFirst(bad);
    }

    /* ---------- gửi ---------- */
    function clientValidate() {
      var errs = {};
      order.forEach(function (n) {
        var f = fields[n];
        if (!f.required || (f.serverRequired && !cfg.validateServerRequired) || f.type === 'photo_picker') return;
        var v = values[n];
        if (f.type === 'listings' ? !v.length : !String(v == null ? '' : v).trim()) errs[n] = f.type === 'client' ? T('Chọn khách') : T('Bắt buộc nhập');
      });
      if (cfg.validate) { var more = cfg.validate(values) || {}; Object.keys(more).forEach(function (n) { errs[n] = more[n]; }); }
      return errs;
    }
    function submit(extra) {
      if (busy || mode !== 'form') return;
      clearBanner(); clearErrors();
      var errs = clientValidate(), names = Object.keys(errs);
      if (names.length) {
        names.forEach(function (n) { setError(n, '<span>' + esc(errs[n]) + '</span>'); });
        PF.haptic.error();
        var labels = names.map(function (n) { return fields[n] && fields[n].label ? fields[n].label : n; });
        banner('bad', TN('Còn {n} ô chưa điền', names.length), T('{labels} chưa điền.', { labels: labels.join(', ') }));
        focusFirst(names); return;
      }
      if (cfg.requireChange && !changedNames().length) return;
      busy = true; chrome();
      var req = cfg.send(cfg.build(values, changedNames(), initial), key, extra || {}, values);
      req.then(function (res) {
        busy = false; dirty = false; PF.setClosingConfirm(false); PF.haptic.success();
        result = res; missingRows = []; mode = 'done';
        paint(); chrome(); try { root.scrollTo(0, 0); } catch (e) { /* bỏ qua */ }
      }, function (e) { busy = false; onError(e); chrome(); });
    }
    function onError(e) {
      PF.haptic.error();
      var d = (e && e.data) || {};
      if (e.status === 401) { sessionErr = e; mode = 'session'; PF.setClosingConfirm(false); paint(); return; }
      if (cfg.onConflict && cfg.onConflict(e, api)) return;
      if (e.status === 0) { banner('bad', tr('form_network_title', 'Chưa lưu được'),
        tr('form_network_text', UI.errorText(e) + ' ' + ADDR(T('Những gì __ADDRESS__ đã nhập vẫn còn nguyên.')) + ' ' + T('Bấm {button} để thử lại.', { button: T(cfg.mainText) }))); return; }
      if (e.status === 429) { banner('warn', 'Đang gửi hơi nhiều', UI.errorText(e) + (e.data && e.data.line_vi ? '\n' + e.data.line_vi : '')); return; }
      if (UI.isTier(e)) { banner('bad', 'Cần nâng cấp gói', UI.errorText(e), ' <a href="/v2/profile/upgrade" data-go="/profile/upgrade" style="color:var(--c-accent)">' + esc(T('Xem các gói ›')) + '</a>'); return; }
      if (e.code === 'use_cancel') { banner('bad', 'Dùng nút Hủy khách', UI.errorText(e)); return; }
      if (e.code === 'client_cancelled') { banner('bad', 'Khách đã hủy', UI.errorText(e)); return; }
      if (e.status === 402) { banner('bad', 'Cần nâng cấp gói', UI.errorText(e)); return; }
      if (e.status === 422) { key = API.newKey(); banner('warn', 'Nội dung đã đổi sau lần gửi trước', UI.errorText(e)); return; }
      if (e.status === 409 && e.code === 'in_progress') { banner('warn', 'Lần gửi trước còn đang xử lý', UI.errorText(e)); return; }
      if (e.status === 404) { banner('bad', tr('edit_empty', 'Không tìm thấy'), cfg.texts ? '' : UI.errorText(e)); return; }
      if (e.status === 400 && (e.code === 'bad_field' || d.fields || d.field)) { showFieldErrors(d); return; }
      if (e.status === 400 && e.code === 'required') {
        var requiredFields = (d.fields || [{ field: d.field, reason: 'required' }]);
        showFieldErrors({ fields: requiredFields });
        return;
      }
      banner('bad', tr('form_save_failed', 'Chưa lưu được'),
        cfg.texts ? tr('form_error_generic', '') : UI.errorText(e));
    }

    /* ---------- vẽ ---------- */
    function sectionsHtml() {
      return cfg.sections.map(function (s) {
        var visible = s.fields.filter(function (f) { return !f.propertyTypes || f.propertyTypes.indexOf(values.property_type) >= 0; });
        if (!visible.length) return '';
        return (s.title ? UI.sec(s.title) : '<div style="height:12px"></div>') + '<div class="tn-fg">' + visible.map(function (f) { return fieldHtml(f, values[f.name], f, values, guessedFields, cfg.texts); }).join('') + '</div>';
      }).join('');
    }
    function paint() {
      clearBanner();
      if (mode === 'loading') { bodyEl.innerHTML = UI.skWrap(UI.skCard(40) + '<div style="height:12px"></div>' + UI.skRows(4, 'tile')); return; }
      if (mode === 'session' && cfg.texts) { bodyEl.innerHTML = '<div class="tn-card tn-empty"><p>' + esc(tr('edit_session_expired', '')) + '</p></div>'; return; }
      if (mode === 'session') { bodyEl.innerHTML = UI.errorState(sessionErr, cfg.what || 'form'); return; }
      if (mode === 'fatal' && cfg.texts) { bodyEl.innerHTML = '<div class="tn-card tn-empty"><p>' + esc(tr('edit_error_network', '')) + '</p><button type="button" class="tn-btn tn-btn--soft" data-retry>' + esc(tr('edit_retry', '')) + '</button></div>'; return; }
      if (mode === 'fatal') { bodyEl.innerHTML = UI.errorState(sessionErr, cfg.what || 'dữ liệu', cfg.notFound); return; }
      if (mode === 'done') { bodyEl.innerHTML = cfg.renderDone(result, api); if (cfg.afterDone) cfg.afterDone(result, bodyEl, api); return; }
      bodyEl.innerHTML = (cfg.header ? cfg.header(values) : (sub ? '<p class="tn-hint" style="margin:8px 4px 0">' + esc(sub) + '</p>' : '')) + sectionsHtml() + (cfg.footer ? cfg.footer(values) : '') + '<div style="height:24px"></div>';
      var moveIn = fields.move_in && bodyEl.querySelector('input[name="move_in"]'), moveInRow = moveIn && moveIn.closest('[data-row="move_in"]');
      if (moveInRow) moveInRow.addEventListener('click', function (event) { event.stopPropagation(); PF.haptic.tap(); moveInPicker(moveIn); });
      paintPickers(); paintChosen(); markMissing();
      if (cfg.afterPaint) cfg.afterPaint(bodyEl, api);
    }
    /* MISSFIX: rows the server says are missing (load() -> r.missing) get is-missing + a small "Còn thiếu" tag. */
    function markMissing() {
      missingRows.forEach(function (n) {
        var row = el.querySelector('[data-row="' + n + '"]'); if (!row) return;
        row.classList.add('is-missing');
        if (!row.querySelector('.tn-fr__miss')) row.insertAdjacentHTML('afterbegin', '<span class="tn-fr__miss">' + esc(T('Còn thiếu')) + '</span>');
      });
    }
    function refreshField(name) {
      if (!alive || mode !== 'form') return;
      var f = fields[name], select = el.querySelector('select[name="' + name + '"]');
      if (!f || !select || f.type !== 'select') return;
      var v = values[name], options = typeof f.options === 'function' ? f.options(values, v) : (f.options || []);
      if (f.keep && v && f.keep(values, v) && !options.some(function (o) { return String(o[0]) === String(v); })) options = options.concat([[v, v]]);
      select.innerHTML = '<option value="">' + esc(f.placeholder || 'Chọn…') + '</option>' + options.map(function (o) {
        return '<option value="' + esc(o[0]) + '"' + (String(v) === String(o[0]) ? ' selected' : '') + '>' + esc(o[1]) + '</option>';
      }).join('');
      select.value = v == null ? '' : String(v);
    }
    function setSessionError(e) {
      if (!alive || !e || e.status !== 401) return;
      sessionErr = e; mode = 'session'; paint(); chrome();
    }

    /* ---------- bộ chọn khách ---------- */
    function loadClients(silent) {
      if (!silent) { clients.status = 'loading'; paintPickers(); }
      return API.clients().then(function (r) {
        clients.items = r.clients || []; clients.status = clients.items.length ? 'ok' : 'empty'; paintPickers();
      }, function (e) {
        if (e.status === 401) { sessionErr = e; mode = 'session'; paint(); chrome(); throw e; }
        if (silent && clients.status === 'ok') { UI.toast(UI.errorText(e)); throw e; }   // tải lại ngầm thất bại: giữ danh sách đang có
        clients.err = e; clients.status = 'error'; paintPickers(); chrome();
        throw e;
      });
    }
    function paintPickers() {
      el.querySelectorAll('[data-picker]').forEach(function (box) {
        var name = box.getAttribute('data-picker'), f = fields[name];
        if (clients.status === 'loading' || clients.status === 'idle') box.innerHTML = '<div role="status" aria-label="Đang tải danh sách khách">' + UI.sb('70%', 18, 'margin:6px 0') + '</div>';
        else if (clients.status === 'error') box.innerHTML = UI.note('alert', UI.errorText(clients.err), true).replace('data-retry', 'data-retry-pick');
        else if (clients.status === 'empty') box.innerHTML = UI.note('users', 'Chưa có khách nào để chọn. Thêm khách trước rồi quay lại đây.') + '<a class="tn-btn tn-btn--soft tn-btn--sm" href="/v2/clients/new" data-go="/clients/new">' + I.userPlus(16) + 'Thêm khách</a>';
        else {
          var cur = values[name];
          var opts = clients.items.map(function (c) { return '<option value="' + esc(c.id) + '"' + (c.id === cur ? ' selected' : '') + '>' + esc((c.name || 'Khách') + (c.phone ? ' · ' + c.phone : '')) + '</option>'; }).join('');
          if (cur && !clients.items.some(function (c) { return c.id === cur; })) opts += '<option value="' + esc(cur) + '" selected>' + esc(cfg.clientLabel || 'Khách đã chọn') + '</option>';
          box.innerHTML = '<select id="f-' + name + '" name="' + name + '"><option value="">' + esc(f.placeholder || 'Chọn khách…') + '</option>' + opts + '</select>' +
            '<div class="tn-fr__hint"><a href="/v2/clients/new" data-go="/clients/new" style="color:var(--c-accent)">' + esc(T('+ Thêm khách mới')) + '</a></div>';
        }
      });
    }

    /* ---------- bộ chọn căn ---------- */
    function paintChosen() {
      el.querySelectorAll('[data-chosen]').forEach(function (box) {
        var name = box.getAttribute('data-chosen'), f = fields[name], ids = values[name] || [];
        if (cfg.listingPicker) { cfg.listingPicker.paintChosen(box, { name: name, field: f, ids: ids, objs: listingObjs, labels: labels, repaint: paintChosen }); var nb0 = el.querySelector('[data-none="' + name + '"]'); if (nb0) nb0.setAttribute('aria-pressed', String(!ids.length)); return; }
        box.innerHTML = ids.length ? ids.map(function (id) {
          return UI.chip(labels[id] || 'Căn đã chọn', { on: true, x: true, attrs: 'data-unpick="' + esc(id) + '" data-field="' + name + '" aria-label="Bỏ ' + esc(labels[id] || 'căn') + '"' });
        }).join('') : '<span class="tn-hint">' + esc(f.emptyText || 'Chưa chọn căn nào') + '</span>';
        var nb = el.querySelector('[data-none="' + name + '"]');
        if (nb) nb.setAttribute('aria-pressed', String(!ids.length));
      });
    }
    function listingLabel(l) { return UI.listingTitle(l); }
    var listingObjs = {};   // id căn -> bản ghi căn (bộ chọn v3 vẽ dòng có ảnh)
    function pickSheet(name) {
      var f = fields[name], draft = (values[name] || []).slice();
      if (cfg.listingPicker) {   // LISTPICK 07/12: v3 thay chip + sheet bằng màn chọn dùng dòng căn của Quản lý căn
        cfg.listingPicker.open({ title: f.multi ? 'Chọn căn xem' : 'Chọn căn', multi: !!f.multi, ids: draft, objs: listingObjs, clientId: f.clientField && values[f.clientField],
          rankClientId: f.rankByClient ? values[f.rankByClient] : (cfg.rankByClient && name === 'listing_id' ? values[cfg.rankByClient] : ''),
          onDone: function (ids) { ids.forEach(function (id) { if (listingObjs[id]) labels[id] = listingLabel(listingObjs[id]); }); values[name] = ids; clearOne(name); paintChosen(); updateDirty(); } });
        return;
      }
      UI.sheet(f.multi ? 'Chọn căn xem' : 'Chọn căn', function (body, sh) {
        body.innerHTML = '<label class="tn-search">' + I.search(18) + '<input type="search" placeholder="Tìm theo tên, khu vực…" aria-label="Tìm căn" autocomplete="off" data-q></label>' +
          '<div class="tn-picklist" data-list aria-live="polite"></div>' +
          (f.multi ? '<div class="sheet__actions" style="margin-top:12px"><button type="button" class="btn btn--primary" data-done>Xong</button></div>' : '');
        var list = body.querySelector('[data-list]'), q = body.querySelector('[data-q]'), timer = null, seq = 0, items = [];
        function paintList() {
          list.innerHTML = '<div class="tn-rows">' + items.map(function (l) {
            var on = draft.indexOf(l.id) >= 0, sub = [UI.fmtPrice(l.price_vnd) ? UI.fmtPrice(l.price_vnd) + '/tháng' : '', l.district || ''].filter(Boolean).join(' · ');
            return '<button type="button" class="tn-row" role="' + (f.multi ? 'checkbox' : 'radio') + '" aria-checked="' + on + '" data-id="' + esc(l.id) + '"><span class="tn-chk">' + I.check(14) + '</span><span class="tn-row__lb">' + esc(listingLabel(l)) + (sub ? '<span class="tn-row__sub">' + esc(sub) + '</span>' : '') + '</span></button>';
          }).join('') + '</div>';
        }
        function load() {
          var my = ++seq;
          list.innerHTML = UI.skRows(3, 'tile');
          var query = q.value.trim(), clientId = f.clientField && values[f.clientField];
          var request;
          if (clientId && !query && f.clientField) request = API.clientViewingListings(clientId);
          else if (f.rankByClient) request = API.listings({ q: query, limit: 30, client_id: values[f.rankByClient] });
          else if (cfg.rankByClient && name === 'listing_id') request = API.listings({ q: query, limit: 30, client_id: values[cfg.rankByClient] });
          else request = API.listings({ q: query, limit: 30 });
          request.then(function (r) {
            if (my !== seq) return;
            items = (r.items || []).map(function (it) { return it.listing || it; })
              .filter(function (l) { return l.status !== 'deleted'; }); // display-only
            items.forEach(function (l) { labels[l.id] = listingLabel(l); });
            if (!items.length) list.innerHTML = UI.emptyState('building', query ? 'Không có căn nào khớp' : 'Chưa có căn nào', query ? 'Thử đổi từ khóa.' : 'Thêm căn trước, rồi quay lại chọn.');
            else paintList();
          }, function (e) {
            if (my !== seq) return;
            list.innerHTML = UI.errorState(e, 'danh sách căn');
          });
        }
        q.addEventListener('input', function () { clearTimeout(timer); timer = setTimeout(load, 300); });
        body.addEventListener('click', function (ev) {
          if (ev.target.closest('[data-retry]')) { PF.haptic.tap(); load(); return; }
          var row = ev.target.closest('[data-id]');
          if (row) {
            var id = row.getAttribute('data-id'); PF.haptic.select();
            if (f.multi) { var i = draft.indexOf(id); if (i >= 0) draft.splice(i, 1); else draft.push(id); paintList(); }
            else { values[name] = [id]; clearOne(name); sh.close(); paintChosen(); updateDirty(); }
            return;
          }
          if (ev.target.closest('[data-done]')) { PF.haptic.tap(); values[name] = draft; clearOne(name); sh.close(); paintChosen(); updateDirty(); }
        });
        load();
      });
    }

    /* ---------- gợi ý đường / toà từ danh mục (LOCFORM) ---------- */
    var suggestTimers = {}, suggestSeq = {};
    function suggestBox(name) { return el.querySelector('[data-suggest-list="' + name + '"]'); }
    function suggestPaint(name, html) { var box = suggestBox(name); if (box) { box.innerHTML = html; box.hidden = !html; } }
    function suggestRun(name) {
      var f = fields[name], text = String(values[name] == null ? '' : values[name]).trim();
      var seq = suggestSeq[name] = (suggestSeq[name] || 0) + 1;
      if (text.length < 2) { suggestPaint(name, ''); return; }
      suggestPaint(name, '<span>' + esc(T('Đang tìm…')) + '</span>');
      var done = function (fn) { return function (arg) { if (alive && suggestSeq[name] === seq) fn(arg); }; };
      API.locationSuggest(f.suggestKind, text).then(done(function (r) {
        var items = (r && r.items) || [];
        if (!items.length) { suggestPaint(name, '<span>' + esc(T('Chưa có trên bản đồ. Vẫn lưu được chữ đã gõ.')) + '</span>'); return; }
        suggestPaint(name, items.map(function (it) {
          return '<button type="button" class="tn-btn tn-btn--soft tn-btn--sm" data-suggest-pick="' + esc(name) + '" data-value="' + esc(it.value) + '">' + esc(it.name) + '</button>';
        }).join(' '));
      }), done(function (e) {
        suggestPaint(name, '<span>' + esc(T('Không tải được gợi ý. Chữ đã gõ vẫn lưu được.')) + '</span>');
      }));
    }
    function suggestSoon(name) {
      clearTimeout(suggestTimers[name]);
      suggestTimers[name] = setTimeout(function () { suggestRun(name); }, 250);
    }

    /* ---------- sự kiện ---------- */
    function onValue(t) {
      var name = t.name;
      if (!name) return;
      if (!fields[name]) return;
      if (fields[name].type === 'money') moneyFormatInput(t);
      values[name] = t.value;
      if (fields[name].type === 'suggest') {
        var off = el.querySelector('[data-offmap="' + name + '"]'); if (off) off.hidden = true;
        suggestSoon(name);
      }
      if (t.classList && t.classList.contains('tn-dt')) t.classList.toggle('is-empty', !t.value);
      clearOne(name);
      if (fields[name].type === 'date') {
        var shownDate = el.querySelector('[data-date-display="' + name + '"]'), dateText = dateDisplay(t.value);
        if (shownDate) { shownDate.textContent = dateText; shownDate.hidden = !dateText; }
      }
      if (fields[name].type === 'money') {
        var h = el.querySelector('[data-hint="' + name + '"]'), txt = cfg.texts ? '' : moneyHint(t.value, name);
        if (h) { h.textContent = txt; h.hidden = !txt; }
      }
      Object.keys(fields).forEach(function (child) {
        if (fields[child].dependsOn === name) {
          var allowed = fields[child].options(values, values[child]) || [];
          if (values[child] && !allowed.some(function (o) { return String(o[0]) === String(values[child]); })) values[child] = '';
          paint();
        }
      });
      updateDirty();
    }
    function addTag(name, raw) {
      var value = String(raw == null ? '' : raw).trim();
      if (!value) return;
      var tags = Array.isArray(values[name]) ? values[name].slice() : [];
      if (tags.some(function (item) { return String(item).toLocaleLowerCase() === value.toLocaleLowerCase(); })) return;
      tags.push(value); values[name] = tags;
      clearOne(name); PF.haptic.select(); paint(); updateDirty();
    }
    el.addEventListener('input', function (e) {
      if (e.target.matches && e.target.matches('[data-tag-input]')) {
        var add = e.target.parentNode && e.target.parentNode.querySelector('[data-tag-add]');
        if (add) add.hidden = !String(e.target.value || '').trim();
      }
      if (e.target.matches && e.target.matches('input,textarea')) onValue(e.target);
    });
    el.addEventListener('pointerdown', function (e) {
      var add = e.target.closest && e.target.closest('[data-tag-add]:not([data-tag-value])');
      if (add) e.preventDefault();
    });
    el.addEventListener('change', function (e) {
      if (e.target.matches && e.target.matches('select,input')) {
        if (e.target.name && fields[e.target.name] && fields[e.target.name].type === 'money') moneyCommit(e.target);
        onValue(e.target);
      }
    });
    el.addEventListener('click', function (e) {
      var t = e.target;
      var moveIn = t.closest && t.closest('[data-move-in-picker]');
      if (moveIn) { PF.haptic.tap(); moveInPicker(moveIn); return; }
      var unitButton = t.closest && t.closest('[data-money-unit]');
      if (unitButton) {
        var unitRow = unitButton.closest('[data-row]'), unitName = unitRow && unitRow.getAttribute('data-row');
        var unitInput = unitName && unitRow.querySelector('input[name="' + unitName + '"]');
        if (unitInput) {
          var raw = unitInput.value, read = moneyRead(raw);
          if (read != null) moneyCommit(unitInput);
          else if (/^\s*\d+(?:[.,]\d+)?\s*$/.test(raw)) {
            var bare = Number(raw.trim().replace(',', '.'));
            if (bare > 0 && bare < 1000 && moneyRead(raw + unitButton.getAttribute('data-money-unit')) != null) {
              unitInput.value = raw + unitButton.getAttribute('data-money-unit');
              moneyCommit(unitInput);
            }
          }
          onValue(unitInput); PF.haptic.tap();
        }
        return;
      }
      if (t.closest && t.closest('[data-now-date]')) {
        var row = t.closest('[data-row]'), name = row && row.getAttribute('data-row');
        if (name) { var d = new Date(); values[name] = d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); clearOne(name); paint(); updateDirty(); }
        return;
      }
      var pickSuggest = t.closest && t.closest('[data-suggest-pick]');
      if (pickSuggest) {
        var sName = pickSuggest.getAttribute('data-suggest-pick'), sValue = pickSuggest.getAttribute('data-value');
        if (fields[sName]) {
          values[sName] = sValue == null ? '' : sValue;
          var sInput = el.querySelector('input[name="' + sName + '"]'); if (sInput) sInput.value = values[sName];
          clearTimeout(suggestTimers[sName]); suggestSeq[sName] = (suggestSeq[sName] || 0) + 1; suggestPaint(sName, '');
          clearOne(sName); PF.haptic.select(); updateDirty();
        }
        return;
      }
      var moreBtn = t.closest && t.closest('[data-more-wrap] button');
      if (moreBtn) {
        var wrap = moreBtn.closest('[data-more-wrap]'), mName = wrap.getAttribute('data-more-wrap'), mf = fields[mName], mSel = Array.isArray(values[mName]) ? values[mName].slice() : [];
        var rest = mSel.filter(function (x) { return String(x) !== String(moreOf(mf, mSel)); });
        if (moreBtn.hasAttribute('data-more-main')) mSel = moreOf(mf, mSel) ? rest : rest.concat([mf.bedsMore.main]);
        else if (moreBtn.hasAttribute('data-more-v')) mSel = rest.concat([moreBtn.getAttribute('data-more-v')]);
        else {
          var mv = moreBtn.getAttribute('data-v'), mp = mSel.map(String).indexOf(String(mv));
          if (mp >= 0) mSel.splice(mp, 1); else mSel.push(mv);
        }
        values[mName] = mSel;
        var anyChip = wrap.querySelector('.seg button'), chipClass = anyChip && anyChip.classList.contains('v3-chip');
        var optList = typeof mf.options === 'function' ? mf.options(values, mSel) : (mf.options || []);
        wrap.innerHTML = bedsMoreInner(mf, mSel, optList);
        if (chipClass) Array.prototype.forEach.call(wrap.querySelectorAll('.seg button'), function (b) { b.classList.add('v3-chip'); });
        PF.haptic.select(); clearOne(mName); updateDirty(); return;
      }
      var chip = t.closest && t.closest('[data-chips] button');
      if (chip) {
        var g = chip.parentNode, name = g.getAttribute('data-field') || g.getAttribute('data-chips'), v = chip.getAttribute('data-v');
        if (fields[name].multi) {
          var selected = Array.isArray(values[name]) ? values[name].slice() : [], pos = selected.map(String).indexOf(String(v));
          var xv = fields[name].exclusive;       /* PTYPE2: mot gia tri loai tru ("Loai nao cung duoc"): chon no bo cac chip khac, chon chip khac bo no, bo het thi quay ve no */
          if (xv != null && String(v) === String(xv)) selected = [v];
          else {
            if (pos >= 0) selected.splice(pos, 1); else selected.push(v);
            if (xv != null) { selected = selected.filter(function (x) { return String(x) !== String(xv); }); if (!selected.length) selected = [xv]; }
          }
          values[name] = selected;
        } else values[name] = (values[name] === v && !fields[name].noClear) ? '' : v;
        g.querySelectorAll('button').forEach(function (b) { b.setAttribute('aria-pressed', fields[name].multi ? String((values[name] || []).map(String).indexOf(b.getAttribute('data-v')) >= 0) : String(b.getAttribute('data-v') === values[name])); });
        /* AREACHIPS 16/12: o phu thuoc (phuong) cua chip chon nhieu (quan): bo gia tri khong con hop le roi ve lai */
        var chipChild = false;
        Object.keys(fields).forEach(function (child) {
          if (fields[child].dependsOn === name && typeof fields[child].options === 'function') {
            chipChild = true;
            var allowedNow = fields[child].options(values, values[child]) || [];
            if (values[child] && !allowedNow.some(function (o) { return String(o[0]) === String(values[child]); })) values[child] = '';
          }
        });
        PF.haptic.select(); clearOne(name); updateDirty(); if (name === 'property_type' || chipChild) paint(); return;
      }
      var tagAdd = t.closest && t.closest('[data-tag-add]');
      if (tagAdd) {
        var tagName = tagAdd.getAttribute('data-tag-add');
        var tagValue = tagAdd.getAttribute('data-tag-value');
        if (tagValue == null) { var tagInput = el.querySelector('[data-tag-input="' + tagName + '"]'); tagValue = tagInput && tagInput.value; }
        addTag(tagName, tagValue); return;
      }
      var tagRemove = t.closest && t.closest('[data-tag-remove]');
      if (tagRemove) {
        var removeName = tagRemove.getAttribute('data-field'), removeValue = tagRemove.getAttribute('data-tag-remove');
        values[removeName] = (values[removeName] || []).filter(function (item) { return item !== removeValue; });
        clearOne(removeName); PF.haptic.select(); paint(); updateDirty(); return;
      }
      var acc = t.closest && t.closest('[data-accept]');
      if (acc) {
        var n = acc.getAttribute('data-accept'), val = acc.getAttribute('data-val');
        values[n] = val;
        var inp = el.querySelector('[name="' + n + '"]'); if (inp) inp.value = moneyFormat(val);
        var hh = el.querySelector('[data-hint="' + n + '"]'), tx = cfg.texts ? '' : moneyHint(val, n); if (hh) { hh.textContent = tx; hh.hidden = !tx; }
        clearOne(n); PF.haptic.tap(); updateDirty(); return;
      }
      var pk = t.closest && t.closest('[data-pick]');
      if (pk) { PF.haptic.tap(); pickSheet(pk.getAttribute('data-pick')); return; }
      var nn = t.closest && t.closest('[data-none]');
      if (nn) {
        var nm = nn.getAttribute('data-none');
        values[nm] = []; clearOne(nm);
        PF.haptic.select(); paintChosen(); updateDirty(); return;
      }
      var un = t.closest && t.closest('[data-unpick]');
      if (un) {
        var fn = un.getAttribute('data-field'), id = un.getAttribute('data-unpick');
        values[fn] = (values[fn] || []).filter(function (x) { return x !== id; });
        PF.haptic.select(); paintChosen(); updateDirty(); return;
      }
      if (t.closest && t.closest('[data-retry-pick]')) { e.stopPropagation(); PF.haptic.tap(); clientsFresh.reload(false); return; }
      if (t.closest && t.closest('[data-reload]')) { e.stopPropagation(); PF.haptic.tap(); loadEntity(); return; }
    });
    el.addEventListener('keydown', function (e) {
      var input = e.target;
      if (e.key === 'Enter' && input && input.getAttribute && input.getAttribute('data-tag-input')) {
        e.preventDefault(); addTag(input.getAttribute('data-tag-input'), input.value);
      }
    });

    /* ---------- tải dữ liệu để sửa ---------- */
    function loadEntity() {
      mode = 'loading'; paint(); chrome();
      cfg.load().then(function (r) {
        if (!alive) return;
        if (sessionErr && sessionErr.status === 401) { mode = 'session'; paint(); chrome(); return; }
        sub = r.sub || sub; missingRows = Array.isArray(r.missing) ? r.missing.slice() : []; if (r.labels) Object.keys(r.labels).forEach(function (k) { labels[k] = r.labels[k]; });
        setInitial(r.values); mode = 'form'; paint(); focusRequestedField(); chrome();
      }, function (e) {
        if (!alive) return;
        sessionErr = e; mode = e.status === 401 ? 'session' : 'fatal'; paint(); chrome();
      });
    }
    el.addEventListener('click', function (e) {
      if (mode === 'fatal' && e.target.closest && e.target.closest('[data-retry]')) { e.stopPropagation(); PF.haptic.tap(); loadEntity(); }
    }, true);

    /* ---------- giao diện cho form khác dùng (renderDone, onConflict) ---------- */
    var api = {
      values: function () { return values; },
      banner: banner, submit: submit, key: function () { return key; }, newKey: function () { key = API.newKey(); },
      reset: function () { setInitial(cfg.values || {}); key = API.newKey(); result = null; mode = 'form'; paint(); chrome(); try { root.scrollTo(0, 0); } catch (e) { /* bỏ qua */ } },
      chrome: chrome, labels: labels,
      refresh: function () { if (mode === 'form') { paint(); chrome(); } },
      refreshField: refreshField, setSessionError: setSessionError,
      bannerEl: bannerEl, clearBanner: clearBanner,
      /** Đặt giá trị một ô từ mã (vd chọn hồ sơ khách ở hộp client_match) rồi vẽ lại bộ chọn. */
      set: function (n, v) { values[n] = v; clearOne(n); paintPickers(); paintChosen(); updateDirty(); },
      refreshChrome: chrome
    };

    /* ---------- khởi động ---------- */
    if (cfg.clientField) {
      /* Chỉ bộ chọn khách là loader hiển thị. Dữ liệu form không đăng ký,
       * nên dữ liệu người dùng đang nhập không bao giờ bị ghi đè. */
      clientsFresh = UI.watch(el, loadClients);
      clientsFresh.reload(false);
    }
    if (cfg.load) loadEntity(); else { paint(); focusRequestedField(); }

    return {
      values: function () { return values; },
      set: function (name, value) { values[name] = value; clearOne(name); paintPickers(); paintChosen(); updateDirty(); },
      buttons: function () {
        if (mode === 'form' && cfg.clientField && clients.status === 'error') return {};
        if (mode === 'form') return { main: { text: busy ? tr('btn_edit_saving', T(cfg.mainText)) : T(cfg.mainText), onClick: function () { submit(); }, disabled: busy || (cfg.requireChange && !changedNames().length && !(cfg.extraChanged && cfg.extraChanged())) || (cfg.mainDisabled && cfg.mainDisabled()), loading: busy } };
        if (mode === 'done') return cfg.doneButtons ? cfg.doneButtons(result, api) : {};
        return {};
      },
      onShow: function () {
        PF.setClosingConfirm(dirty && mode === 'form');
        if (cfg.clientField && clientsFresh) clientsFresh.reloadIfStale();
      },
      onHide: function () { PF.setClosingConfirm(false); },
      destroy: function () { alive = false; PF.setClosingConfirm(false); },
      refresh: function () { if (alive && mode === 'form') { paint(); chrome(); } },
      refreshField: refreshField, setSessionError: setSessionError,
      confirmLeave: function (proceed, cancel) {
        if (!dirty || mode !== 'form') { proceed(); return; }
        PF.confirm(tr('edit_confirm_discard', T('Bỏ những thay đổi chưa lưu?')), function (ok) { if (ok) { PF.setClosingConfirm(false); proceed(); } else if (cancel) { cancel(); } });
      }
    };
  }

  /* ---------- khối kết quả dùng chung ---------- */
  function doneCard(icon, acc, title, text, extra) {
    return '<div class="tn-card tn-done">' + UI.tile(icon, acc, 56, 28) + '<h2>' + esc(title) + '</h2>' + (text ? '<p>' + text + '</p>' : '') + (extra || '') + '</div>';
  }
  function kv(rows) {
    return '<div class="tn-rows" style="margin-top:12px">' + rows.filter(function (r) { return r[1] !== '' && r[1] != null; }).map(function (r) {
      return '<div class="tn-kv"><span>' + esc(r[0]) + '</span><b>' + esc(r[1]) + '</b></div>';
    }).join('') + '</div>';
  }

  /* ---------- Hộp "chọn hồ sơ khách" dùng chung (Ghi nhận giao dịch; vòng RV Đặt lịch xem dùng lại nguyên khối này) ----------
   * Máy chủ trả 409 khi gõ tên khách mà chưa chọn hồ sơ:
   *   client_match            -> { error_vi, candidates[{id,name,phone,status,status_vi}] }  (có hồ sơ trùng tên)
   *   client_profile_required -> { error_vi, candidates: [] }                               (chưa có hồ sơ nào)
   * Hộp dựng vào host: câu của máy chủ nguyên văn, mỗi hồ sơ là một dòng chọn được, và nút tạo hồ sơ mới
   * (POST /api/clients { name, duplicate_action:'new' }) rồi tiếp tục. o: { error (ApiError), name, onPick({id,name,created}) }.
   * onPick chịu trách nhiệm gửi lại lệnh ghi với client_id vừa có. Trả { destroy }. */
  function clientMatchPrompt(host, o) {
    var d = (o.error && o.error.data) || {}, cs = d.candidates || [], name = String(o.name || '').trim(), busy = false, key = API.newKey();
    var match = !!(o.error && o.error.code === 'client_match') && cs.length > 0;
      host.innerHTML = '<div class="tn-banner tn-banner--warn" role="alert">' + I.alert(20) + '<div class="tn-banner__t"><b>' + (match ? 'Khách có thể đã có hồ sơ' : 'Chưa có hồ sơ khách này') + '</b>' + esc(UI.errorText(o.error)) + '</div></div>' +
      '<div data-cm>' + (cs.length ? '<p class="tn-hint" style="margin:10px 4px 0">Bấm vào hồ sơ phù hợp để sử dụng:</p>' + UI.rows(cs.map(function (c) {
        return UI.row({ btn: 'data-cm-pick="' + esc(c.id) + '"', avatar: c.name || 'Khách', label: c.name || 'Khách', sub: c.phone || 'Chưa có số điện thoại', pill: root.TrueNestForms.clientPill ? root.TrueNestForms.clientPill(c) : '' });
      })) : '') +
      '<p style="margin:10px 4px 0"><button type="button" class="tn-btn tn-btn--soft" data-cm-create>' + I.userPlus(16) + (match ? 'Không phải, tạo hồ sơ mới' : 'Tạo hồ sơ khách rồi tiếp tục') + '</button></p>' +
      '<p class="form-error" role="alert" data-cm-err hidden></p></div>';
    var err = host.querySelector('[data-cm-err]');
    function fail(e) {
      busy = false; PF.haptic.error();
      var dd = (e && e.data) || {};
      err.textContent = UI.errorText(e);
      err.hidden = false;
    }
    host.onclick = function (ev) {
      if (busy) return;
      var pick = ev.target.closest && ev.target.closest('[data-cm-pick]');
      if (pick) {
        PF.haptic.tap();
        var id = pick.getAttribute('data-cm-pick'), c = cs.filter(function (x) { return x.id === id; })[0] || {};
        o.onPick({ id: id, name: c.name || name, created: false });
        return;
      }
      if (ev.target.closest && ev.target.closest('[data-cm-create]')) {
        PF.haptic.tap(); busy = true; err.hidden = true;
        API.createClient({ name: name, duplicate_action: 'new' }, key).then(function (res) {
          busy = false; PF.haptic.success();
          o.onPick({ id: res.id, name: (res.client && res.client.name) || name, created: true });
        }, fail);
      }
    };
    return { destroy: function () { host.onclick = null; host.innerHTML = ''; } };
  }

  root.TrueNestForms = { clientMatchPrompt: clientMatchPrompt, create: create, take: take, open: open, moneyParse: moneyParse, moneyFormat: moneyFormat, moneyFormatInput: moneyFormatInput, moneyCommit: moneyCommit, moneyHint: moneyHint, fmtNum: fmtNum, trieu: trieu, doneCard: doneCard, kv: kv };
})(window);
