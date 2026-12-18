/* TrueNest v3: cap nhat can cu - man dung markup v3 rieng, theo mau ui/mock-v3-admin-2026-11-23 (16-dupupdate, 16b-dupupdate-empty).
 *   /dupupdate/:id[/:old]   tin trung bot dang giu (token), hoac /dupupdate/form (form tao can nhan 409 va tu giao ung vien + than form)
 * Nghiep vu giu y v2: may chu quyet nhom truong (change / fill / photos), man nay chi ve va gui o tick:
 *   accept_fields (truong khac nhau), accept_fill (truong trong), add_photos (khoi anh moi).
 * Lenh ghi: API.canxemAct('dup', token, 'update' | 'new' | 'keepold', ...) hoac API.createListing (che do form). Moi loi goi mang di qua TrueNestAPI.
 * Bon trang thai: khung xuong, cau rong, loi mang (Thu lai, role=alert), 401. Mau chi qua bien token (v3.css, pham vi .v3-dup-*). */
(function () {
  'use strict';
  var App = window.TrueNestApp, API = window.TrueNestAPI, PF = window.TrueNestPlatform, UI = window.TrueNestUI, U3 = window.TrueNestUI3;
  var esc = UI.esc, T = UI.T || function (vi) { return vi; }, TN = UI.TN || function (vi, n) { return vi.replace('{n}', n); };
  var EN_ = UI.lang && UI.lang() === 'en';

  var STILL_FREE_Q = 'Căn này vẫn còn trống phải không ạ?';
  var ERR = {
    gone: 'Mục này đã được xử lý hoặc hết hạn rồi ạ.',
    not_found: 'Mục này không còn nữa ạ.',
    rate_limited: '__ADDRESS__ đăng nhanh quá, đợi một lát rồi thử lại nhé.'
  };
  var VALUE = {
    furnishing: { full: 'Đầy đủ', basic: 'Cơ bản', partial: 'Cơ bản', none: 'Không nội thất', empty: 'Không nội thất' },
    pet_policy: { allowed: 'Cho nuôi', not_allowed: 'Không nuôi', negotiable: 'Thương lượng', small_only: 'Thú nhỏ', ask: 'Hỏi chủ' },
    property_type: { apartment: 'Căn hộ', house: 'Nhà nguyên căn', studio: 'Studio', villa: 'Villa', room: 'Phòng' },
    electricity_unit: { per_kwh: 'Theo số điện', state_price: 'Giá nhà nước', per_person: 'đ/người/tháng', included: 'Đã gồm' },
    water_unit: { per_m3: 'Theo khối', per_kwh: 'Theo số nước', state_price: 'Giá nhà nước', per_person: 'đ/người/tháng', included: 'Đã gồm' }
  };
  var UNIT = { area_m2: ' m²' }, MONTHS = { deposit_months: 1, min_lease_months: 1 };
  var LONG_TEXT = { description: 1, highlights: 1, amenities: 1, private_note: 1 };

  function errText(e) {
    var body = e && (e.body || e.data) || {}, code = body.error || (e && e.code) || '', vi = body.error_vi || (e && e.error_vi) || '';
    if (vi) return UI.addressText(vi);
    return ERR[code] ? UI.addressText(ERR[code]) : UI.errorText(e);
  }
  function dupValue(key, value) {
    if (value == null || value === '') return '—';
    if (Array.isArray(value)) return value.map(function (x) { return T(String(x)); }).join(', ');
    if (typeof value === 'boolean') return T(value ? 'có' : 'không');
    if (key === 'price_vnd') return UI.fmtPrice(value) || String(value);
    if (key === 'available_from' && /^\d{4}-\d{2}-\d{2}$/.test(String(value))) { if (EN_) return UI.isoDay(value); var q = String(value).split('-'); return q[2] + '/' + q[1]; }
    if (MONTHS[key]) return TN('{n} tháng', value);
    var shown = (VALUE[key] && VALUE[key][value]) || String(value);
    return (VALUE[key] && VALUE[key][value] ? T(shown) : shown) + (UNIT[key] || '');
  }
  function isLong(item) {
    return !!LONG_TEXT[item.field] || dupValue(item.field, item.old).length > 28 || dupValue(item.field, item.new).length > 28;
  }
  function dmLabel(v) {   /* 'dd/mm' do may chu gui -> '25 Dec' (en) */
    var m = EN_ && /^(\d{2})\/(\d{2})$/.exec(String(v || ''));
    return m ? UI.isoDay('2000-' + m[2] + '-' + m[1]).replace(/ \d{4}$/, '') : v;
  }
  function dateLabel(ts) {
    if (!ts) return '';
    if (EN_) return UI.dayShort(ts);
    var d = new Date(Number(ts) * 1000);
    return ('0' + d.getDate()).slice(-2) + '/' + ('0' + (d.getMonth() + 1)).slice(-2);
  }
  function shell(inner, mode) {
    return '<div class="tn-page v3-page v3-dup" data-dupupdate data-mode="' + esc(mode) + '"><h1 class="sr-only">' + esc(T('Cập nhật căn cũ')) + '</h1>' + inner + '</div>';
  }
  function skeleton() {
    var row = '<div class="v3-dup-f v3-dup-f--sk">' + UI.sb('24px', 24, 'border-radius:8px;flex:none') + '<span class="v3-dup-f__b">' + UI.sb('30%', 11) + UI.sb('70%', 15, 'margin-top:8px') + '</span></div>';
    return UI.skWrap(UI.sb('92%', 14, 'margin:4px 0 12px') + '<div class="v3-dup-old">' + UI.sb('56px', 56, 'border-radius:12px;flex:none') + '<span class="v3-dup-old__t">' + UI.sb('60%', 16) + UI.sb('80%', 12, 'margin-top:6px') + '</span></div>' +
      UI.sb('45%', 16, 'margin:16px 4px 8px') + '<div class="v3-dup-grp">' + row + row + row + '</div>');
  }
  function stateBlock(icon, title, text) { return UI.msg(icon, title, esc(text || ''), ''); }
  function check(on) { return '<span class="v3-dup-chk' + (on ? ' is-on' : '') + '" aria-hidden="true">' + (on ? UI.ICON.check(14) : '') + '</span>'; }

  /* Nhan nut chinh dem dung so o dang tick; khong tick gi thi nut chinh tat. */
  function mainLabel(src, pick) {
    var pv = src.preview, n = pick.sel.length, ch = (pv.change || []).length, fill = pick.fill.length, ph = pick.photos ? pv.photos_new || 0 : 0;
    if (n > 0) return { text: TN('Cập nhật {n} trường', n) };
    if (ch > 0 && fill && ph) return { text: T('Chỉ thêm ảnh và ô trống') };
    if (ph > 0) return { text: TN('Thêm {n} ảnh', ph) };
    if (fill > 0) return { text: TN('Điền {n} ô trống', fill) };
    return ch > 0 ? { text: T('Giữ nguyên căn cũ'), disabled: true } : { text: T('Không có gì để cập nhật'), disabled: true };
  }

  function fieldRow(attr, key, label, on, bodyOn, bodyOff, long) {
    return '<button type="button" class="v3-dup-f' + (on ? '' : ' is-off') + (long ? ' is-long' : '') + '" role="checkbox" aria-checked="' + on + '" ' + attr + '="' + esc(key) + '">' + check(on) +
      '<span class="v3-dup-f__b"><span class="v3-dup-f__k">' + esc(T(String(label || key)).toUpperCase()) + '</span>' + (on ? bodyOn : bodyOff) + '</span></button>';
  }
  function view(src, pick) {
    var pv = src.preview, sel = pick.sel, change = pv.change || [], fill = pv.fill || [], old = src.old || {};
    var ph = pv.photos_new || 0, addN = fill.length, h = '';
    h += '<p class="v3-dup-hint">' + esc(T(src.mode === 'form' ? 'Căn vừa nhập trùng với căn đã có.' : 'Tin mới trùng với căn đã có.')) + ' ' + esc(T('Bỏ chọn trường nào muốn giữ giá trị cũ.')) + '</p>';
    h += '<div class="v3-dup-old" data-dupu-old><span class="v3-dup-old__ph" aria-hidden="true">' +
      (old.thumb ? '<img src="' + esc(old.thumb) + '" alt="" loading="lazy">' : UI.ICON.image(22)) + '</span><span class="v3-dup-old__t"><b>' + esc(UI.titleText(old.title) || T('Căn đã có')) + '</b><small>' +
      esc([old.date_label ? T('Tin cũ đăng {date}', { date: dmLabel(old.date_label) }) : T('Tin cũ'), old.photo_count != null ? TN('{n} ảnh', old.photo_count) : ''].filter(Boolean).join(' · ')) + '</small></span>' +
      (old.status_label ? '<span class="v3-dup-pill">' + esc(T(old.status_label)) + '</span>' : '') + '</div>';
    if (change.length) {
      h += '<div class="v3-dup-sec" data-dupu-group="change"><span>' + esc(T('Khác nhau · {sel}/{total}', { sel: sel.length, total: change.length })) + '</span>' +
        '<button type="button" class="v3-dup-all" data-dupu-all>' + esc(T(sel.length ? 'Bỏ chọn hết' : 'Chọn hết')) + '</button></div><div class="v3-dup-grp">' +
        change.map(function (c) {
          var on = sel.indexOf(c.field) >= 0, o = esc(dupValue(c.field, c.old)), n = esc(dupValue(c.field, c.new));
          if (isLong(c)) {
            return fieldRow('data-dupu-field', c.field, c.label, on,
              '<span class="v3-dup-d"><span class="v3-dup-d__r"><em>' + esc(T('Cũ')) + '</em><span class="v3-dup-o">' + o + '</span></span><span class="v3-dup-d__r"><em>' + esc(T('Mới')) + '</em><span>' + n + '</span></span></span>',
              '<span class="v3-dup-d"><span class="v3-dup-d__r"><em>' + esc(T('Cũ')) + '</em><span>' + o + '</span></span></span><small class="v3-dup-keep">' + esc(T('giữ giá cũ')) + '</small>', true);
          }
          return fieldRow('data-dupu-field', c.field, c.label, on,
            '<span class="v3-dup-v"><span class="v3-dup-o">' + o + '</span><span class="v3-dup-ar" aria-hidden="true">&rarr;</span><b class="v3-dup-n">' + n + '</b></span>',
            '<span class="v3-dup-v"><span>' + o + '</span><small class="v3-dup-keep">' + esc(T('giữ giá cũ')) + '</small></span>');
        }).join('') + '</div>';
    }
    if (addN || ph) {
      var total = addN + (ph ? 1 : 0), on = pick.fill.length + (ph && pick.photos ? 1 : 0);
      h += '<div class="v3-dup-sec" data-dupu-group="fill"><span>' + esc(T('Sẽ tự thêm · {on}/{total}', { on: on, total: total })) + '</span><button type="button" class="v3-dup-all" data-dupu-fill-all>' + esc(T(on ? 'Bỏ chọn hết' : 'Chọn hết')) + '</button></div><div class="v3-dup-grp">' +
        fill.map(function (f) {
          var t = esc(dupValue(f.field, f.value));
          return fieldRow('data-dupu-fill', f.field, f.label, pick.fill.indexOf(f.field) >= 0,
            '<span class="v3-dup-v"><span class="v3-dup-e">' + esc(T('trống')) + '</span><span class="v3-dup-ar" aria-hidden="true">&rarr;</span><b class="v3-dup-n">' + t + '</b></span>',
            '<span class="v3-dup-v"><span class="v3-dup-e">' + esc(T('trống')) + '</span><small class="v3-dup-keep">' + esc(T('để trống')) + '</small></span>');
        }).join('');
      if (ph) {
        var thumbs = !pv.photos_dup && (src.newThumbs || []).length ? src.newThumbs.slice(0, 3) : [], pOn = !!pick.photos;
        h += '<button type="button" class="v3-dup-f' + (pOn ? '' : ' is-off') + '" role="checkbox" aria-checked="' + pOn + '" data-dupu-photos-pick data-dupu-photos>' + check(pOn) +
          '<span class="v3-dup-f__b"><span class="v3-dup-f__k">' + esc(TN('+{n} ẢNH MỚI', ph)) + '</span>' +
          (thumbs.length ? '<span class="v3-dup-th">' + thumbs.map(function (u) { return '<img src="' + esc(u) + '" alt="" loading="lazy">'; }).join('') + '</span>' : '') +
          (pv.photos_dup ? '<small class="v3-dup-keep">' + esc(TN('{n} ảnh trùng đã bỏ', pv.photos_dup)) + '</small>' : '') + '</span></button>';
      }
      h += '</div>';
    } else if (pv.photos_dup) {
      /* tieu de nhom "Anh" nhu mau S.dDup (ui/mock-v3-admin-2026-11-23): thieu no thi hop anh dinh lien hop "Khac nhau" (Khanh 02/12) */
      h += '<div class="v3-dup-sec" data-dupu-group="photos"><span>' + esc(T('Ảnh')) + '</span></div><div class="v3-dup-grp"><div class="v3-dup-f" data-dupu-photos><span class="v3-dup-f__b"><span class="v3-dup-f__k">' + esc(T('KHÔNG CÓ ẢNH MỚI')) + '</span><small class="v3-dup-keep">' + esc(TN('{n} ảnh trùng đã bỏ', pv.photos_dup)) + '</small></span></div></div>';
    }
    if (!change.length && !addN && !ph) h += stateBlock('check', T('Không có gì để cập nhật'), T('Tin mới không có gì khác tin cũ.'));
    else if (!change.length) h += '<p class="v3-dup-hint" data-dupu-only>' + esc(T('Không có trường nào khác nhau, chỉ có phần mới được thêm vào căn cũ.')) + '</p>';
    if (src.mode === 'token') {
      /* Tin trung khong co gi moi = can chac con trong: hoi lai roi bo tin moi. */
      if (pv.nothing_new || pick.ask) {
        h += '<div class="v3-dup-ask" data-dupu-ask><h3>' + esc(T(STILL_FREE_Q)) + '</h3><div class="v3-dup-ask__row">' +
          '<button type="button" class="tn-btn tn-btn--soft" data-dupu-free="r">' + esc(T('Đã thuê')) + '</button><button type="button" class="tn-btn" data-dupu-free="a">' + esc(T('Còn trống')) + '</button></div></div>';
      } else {
        h += '<p class="v3-dup-skip"><button type="button" data-dupu-keepold>' + esc(T('Bỏ tin mới, giữ căn cũ')) + '</button></p>';
      }
    }
    return h;
  }

  function source(kind, id, oldId) {
    if (kind === 'form') {
      var give = window.TrueNestForms && window.TrueNestForms.take ? window.TrueNestForms.take('/dupupdate/form') : {};
      var cand = give && give.cand;
      if (!cand || !cand.preview || !give.body) return Promise.resolve(null);
      var photos = give.body.fields && give.body.fields.photo_add_urls || [];
      return Promise.resolve({ mode: 'form', body: give.body, preview: cand.preview, newThumbs: photos,
        old: { id: cand.id, title: cand.name || T('Căn đã có'), status_label: '', date_label: dateLabel(cand.created_at), photo_count: cand.photo_count } });
    }
    return API.canxemItem('dup', id).then(function (d) {
      var olds = (d.olds || []).filter(function (o) { return o.kind === 'listing' && o.preview; }), od = olds[0];
      olds.forEach(function (o) { if (oldId && String(o.id) === String(oldId)) od = o; });
      if (!od) return { mode: 'token', none: true };
      return { mode: 'token', token: id, preview: od.preview, newThumbs: (d.new && d.new.thumbs) || [],
        old: { id: od.id, title: od.title, status_label: od.status_label, date_label: od.date_label, photo_count: od.photo_count, thumb: (od.thumbs || [])[0] || '' } };
    });
  }

  function screen(ctx, id, oldId) {
    var kind = id === 'form' ? 'form' : 'token';
    var src = null, busy = false, alive = true, offered = false;
    var pick = { sel: [], fill: [], photos: false, ask: false };
    ctx.el.innerHTML = shell('<div data-dupu-body></div>', kind);
    var body = ctx.el.querySelector('[data-dupu-body]');
    function draw() { body.innerHTML = view(src, pick); App.refreshChrome(); }
    function fail(e) {
      busy = false; App.refreshChrome(); PF.haptic.error();
      if (e && e.status === 401) { UI.toast(T('Phiên đã hết, mở lại app giúp em nhé.')); return; }
      if (e && (e.status === 404 || e.status === 409)) { UI.toast(errText(e)); App.back(); return; }
      UI.toast(errText(e));
    }
    function toggle(list, field) {
      var at = list.indexOf(field);
      if (at >= 0) list.splice(at, 1); else list.push(field);
      PF.haptic.select(); draw();
    }
    function opened(res) {
      busy = false;
      if (res && res.open) App.replace(res.open);
      else if (res && res.id) App.replace('/listings/' + encodeURIComponent(res.id));
      else App.back();
    }
    function save() {
      if (busy || !src || src.none) return;
      busy = true; App.refreshChrome();
      var choice = { accept_fields: pick.sel.slice(), accept_fill: pick.fill.slice(), add_photos: !!pick.photos };
      var go = src.mode === 'form'
        ? API.createListing(Object.assign({}, src.body, { duplicate_action: 'update', duplicate_of: src.old.id }, choice))
        : API.canxemAct('dup', src.token, 'update', Object.assign({ old_id: src.old.id }, choice));
      go.then(function (res) { if (!alive) return; PF.haptic.success(); UI.toast(T('Đã cập nhật căn cũ ạ.')); opened(res); }, fail);
    }
    function makeNew() {
      if (busy || !src || src.none) return;
      PF.confirm(T('Giữ tin này làm căn mới, không gộp vào căn cũ?'), function (ok) {
        if (!ok) return;
        busy = true; App.refreshChrome();
        var go = src.mode === 'form'
          ? API.createListing(Object.assign({}, src.body, { duplicate_action: 'new' }))
          : API.canxemAct('dup', src.token, 'new', {});
        go.then(function (res) { if (!alive) return; opened(res); }, fail);
      });
    }
    function keepOld(available) {
      if (busy || !src || src.none) return;
      busy = true; App.refreshChrome();
      API.canxemAct('dup', src.token, 'keepold', { old_id: src.old.id, available: available }).then(function (res) {
        if (!alive) return;
        PF.haptic.success();
        UI.toast(T(available ? 'Đã bỏ tin mới, căn cũ vẫn còn trống ạ.' : 'Đã bỏ tin mới, căn hiện có đã chuyển sang trạng thái Đã cho thuê ạ.'));
        opened(res);
      }, fail);
    }
    /* "Bo tin moi, giu can cu": hoi con trong / da thue bang popup cua nen tang; khong co popup thi hoi ngay trong trang. */
    function askFree() {
      if (busy || !src || src.none) return;
      PF.haptic.tap();
      var shown = PF.choose && PF.choose(T(STILL_FREE_Q), [{ id: 'a', text: T('Còn trống') }, { id: 'r', text: T('Đã thuê') }],
        function (choice) { if (choice === 'a' || choice === 'r') keepOld(choice === 'a'); });
      if (!shown) { pick.ask = true; draw(); }
    }
    body.addEventListener('click', function (ev) {
      if (!src || src.none || !ev.target.closest) return;
      var t = ev.target;
      if (t.closest('[data-dupu-all]')) {
        pick.sel = pick.sel.length ? [] : (src.preview.change || []).map(function (c) { return c.field; });
        PF.haptic.select(); draw(); return;
      }
      if (t.closest('[data-dupu-fill-all]')) {
        var any = pick.fill.length || pick.photos;
        pick.fill = any ? [] : (src.preview.fill || []).map(function (f) { return f.field; });
        pick.photos = !any && (src.preview.photos_new || 0) > 0;
        PF.haptic.select(); draw(); return;
      }
      if (t.closest('[data-dupu-photos-pick]')) { pick.photos = !pick.photos; PF.haptic.select(); draw(); return; }
      var free = t.closest('[data-dupu-free]');
      if (free) { keepOld(free.getAttribute('data-dupu-free') === 'a'); return; }
      if (t.closest('[data-dupu-keepold]')) { askFree(); return; }
      var fillRow = t.closest('[data-dupu-fill]');
      if (fillRow) { toggle(pick.fill, fillRow.getAttribute('data-dupu-fill')); return; }
      var row = t.closest('[data-dupu-field]');
      if (row) toggle(pick.sel, row.getAttribute('data-dupu-field'));
    });
    UI.load(body, function () { return source(kind, id, oldId); }, function (s) {
      src = s;
      if (!s) return '';
      if (s.none) { App.replace('/canxem/dup/' + encodeURIComponent(id)); return ''; }
      if (!offered) {        /* mac dinh tick het */
        offered = true;
        pick.sel = (s.preview.change || []).map(function (c) { return c.field; });
        pick.fill = (s.preview.fill || []).map(function (f) { return f.field; });
        pick.photos = (s.preview.photos_new || 0) > 0;
      }
      return view(s, pick);
    }, {
      what: 'tin trùng', skeleton: skeleton(), errorHtml: U3.loadError('tin trùng'),
      empty: stateBlock('check', T('Không còn gì để so sánh'), UI.addressText('Mở lại biểu mẫu rồi bấm Lưu lần nữa để __ADDRESS__ xem căn trùng nhé.')),
      onData: function () { App.refreshChrome(); }
    });
    return {
      buttons: function () {
        if (!src || src.none) return {};
        var lab = mainLabel(src, pick);
        return {
          main: { text: lab.text, loading: busy, disabled: !!lab.disabled, onClick: save },
          secondary: { text: T('Vẫn tạo căn mới'), loading: busy, onClick: makeNew }
        };
      },
      destroy: function () { alive = false; }
    };
  }

  App.route('/dupupdate/:id', function () { return T('Cập nhật căn cũ'); }, function (ctx) { return screen(ctx, ctx.params.id, ''); });
  App.route('/dupupdate/:id/:old', function () { return T('Cập nhật căn cũ'); }, function (ctx) { return screen(ctx, ctx.params.id, ctx.params.old); });
})();
