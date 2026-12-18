/* TrueNest v3 N4 lượt A: thêm mẫu tin nhắn (F9 /tools/templates/new) và sửa mẫu (F9 /tools/templates/:id/edit).
 * Giữ 7 chỗ cần điền của v2, không có loại mẫu (Khanh 23/11). Khung form: v3/forms3.js. Dữ liệu chỉ qua TrueNestAPI. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, F = window.TrueNestForms,
    F3 = window.TrueNestForms3, esc = UI.esc, doc = window.document;
  /* BROKER-EN lượt 2 (Khanh duyệt 09/12): chữ qua T(); mã gửi lên ({client_name}...) và định dạng lưu không đổi. */
  var T = UI.T || function (s, o) { return o ? String(s).replace(/\{(\w+)\}/g, function (m, k) { return k in o ? String(o[k]) : m; }) : String(s); };
  var TN = UI.TN || function (s, n, o) { return T(s, Object.assign({ n: n }, o || {})); };
  var EN = !!(UI.lang && UI.lang() === 'en');
  var PLACEHOLDERS = [[T('Tên khách'), '{client_name}'], [UI.addressText('Tên __ADDRESS__'), '{broker_name}'], [T('Số phòng'), '{bedrooms}'], [T('Khu vực'), '{district}'], [T('Giá'), '{price}'], [T('Giờ'), '{time}'], [T('Ngày'), '{date}']];
  var LABEL_OF = {};
  PLACEHOLDERS.forEach(function (p) { LABEL_OF[p[1]] = p[0]; });
  var NAME_MAX = 60, CONTENT_MAX = 2000;
  function detailPath(key) { return '/tools/templates/' + encodeURIComponent(key); }

  /** Xem trước: chỉ tô màu chỗ cần điền ({client_name} -> "Tên khách"), không điền thật (luật điền chỉ có ở máy chủ). */
  function previewHtml(text) {
    if (!String(text || '').trim()) return '<span class="tn-hint">' + esc(T('Nội dung mẫu sẽ hiện ở đây.')) + '</span>';
    var bad = [];
    var html = esc(text).replace(/\{([^{}]+)\}/g, function (m) {
      if (LABEL_OF[m]) return '<mark class="v3-ph">' + esc(LABEL_OF[m]) + '</mark>';
      if (bad.indexOf(m) < 0) bad.push(m);
      return '<mark class="v3-ph v3-ph--bad">' + m + '</mark>';
    });
    return '<div class="v3-prevtxt">' + html + '</div>' +
      (bad.length ? '<p class="v3-prev__bad">' + esc(T('Chỗ cần điền lạ: {list}. Mẫu có chỗ cần điền lạ sẽ không lưu được.', { list: bad.join(', ') })) + '</p>' : '');
  }
  /* V3FIX 27/11: ô soạn giữ mã biến ({client_name}...) vì máy chủ thay mã khi gửi (định dạng lưu không đổi); dòng này
   * giải nghĩa từng mã có trong nội dung bằng chữ Việt, ngay dưới ô soạn. */
  function legendHtml(text) {
    var seen = [];
    String(text || '').replace(/\{([^{}]+)\}/g, function (m) { if (LABEL_OF[m] && seen.indexOf(m) < 0) seen.push(m); return m; });
    if (!seen.length) return '<p class="tn-hint v3-ins__h">' + esc(T('Mã trong ngoặc nhọn như {client_name} là chỗ bot tự điền khi gửi: {client_name} = tên khách.')) + '</p>';
    return '<p class="tn-hint v3-ins__h">' + T('Các mã trong ngoặc nhọn sẽ được bot tự điền thông tin khi gửi: {list}.', { list:
      seen.map(function (m) { return '<b>' + esc(m) + '</b> = ' + esc(LABEL_OF[m].charAt(0).toLowerCase() + LABEL_OF[m].slice(1)); }).join(' · ') }) + '</p>';
  }
  function counter(len, max) { var loc = EN ? 'en-US' : 'vi-VN'; return len.toLocaleString(loc) + '/' + max.toLocaleString(loc); }

  function formSections() {
    return [{ fields: [
      { name: 'name', label: T('Tên mẫu'), type: 'text', required: true, maxlength: NAME_MAX, placeholder: T('Ví dụ: Nhắc lịch xem nhà') },
      { name: 'content', label: T('Nội dung'), type: 'textarea', required: true, rows: 7, placeholder: UI.addressText('Viết câu __ADDRESS__ hay gửi. Bấm nhãn bên dưới để chèn chỗ cần điền như tên khách, giá, giờ hẹn.') }
    ] }];
  }
  function formFooter() {
    return UI.sec(T('Chèn chỗ cần điền')) + '<div class="tn-card v3-ins"><div class="v3-ins__l" data-ins-list>' +
      PLACEHOLDERS.map(function (p) { return UI.chip(p[0], { attrs: 'data-ins="' + p[1] + '" aria-label="' + esc(T('Chèn {label}', { label: p[0] })) + '"' }); }).join('') +
      '</div><p class="tn-hint v3-ins__h">' + esc(T('Bấm nhãn để chèn vào vị trí con trỏ. Khi dùng, nhãn được thay bằng thông tin thật của khách và căn.')) + '</p></div>' +
      UI.sec(T('Xem trước')) + '<div class="tn-card tn-text" data-preview></div>' +
      '<p class="tn-hint v3-ins__h">' + esc(T('Chỉ tô màu các chỗ cần điền. Câu điền thật xem ở trang chi tiết sau khi lưu.')) + '</p>';
  }
  function formAfterPaint(root) {
    var ta = root.querySelector('textarea[name="content"]'), nm = root.querySelector('input[name="name"]');
    var prev = root.querySelector('[data-preview]'), chips = root.querySelector('[data-ins-list]');
    if (!ta || !nm) return;
    /* Dòng giải nghĩa mã biến nằm ngay dưới ô soạn, trong cùng thẻ form (không chen giữa hai thẻ). */
    var contentRow = root.querySelector('[data-row="content"]');
    if (contentRow && !contentRow.querySelector('[data-legend]')) contentRow.insertAdjacentHTML('beforeend', '<div data-legend></div>');
    var legend = root.querySelector('[data-legend]');
    var caret = null;
    function hint(name, len, max) {
      var h = root.querySelector('[data-hint="' + name + '"]'); if (!h) return;
      h.textContent = counter(len, max); h.hidden = false; h.classList.toggle('is-over', len > max);
    }
    function sync() { hint('name', nm.value.length, NAME_MAX); hint('content', ta.value.length, CONTENT_MAX); if (prev) prev.innerHTML = previewHtml(ta.value); if (legend) legend.innerHTML = legendHtml(ta.value); }
    function mark() { caret = [ta.selectionStart, ta.selectionEnd]; }
    ['input', 'keyup', 'click', 'focus', 'select', 'blur'].forEach(function (n) { ta.addEventListener(n, mark); });
    ta.addEventListener('input', sync); nm.addEventListener('input', sync);
    if (chips) {
      chips.addEventListener('mousedown', function (e) { if (e.target.closest('[data-ins]')) e.preventDefault(); });   // giữ con trỏ trong ô nội dung
      chips.addEventListener('click', function (e) {
        var b = e.target.closest('[data-ins]'); if (!b) return;
        var tag = b.getAttribute('data-ins'), v = ta.value, at = caret || [v.length, v.length];
        ta.value = v.slice(0, at[0]) + tag + v.slice(at[1]);
        var pos = at[0] + tag.length; caret = [pos, pos];
        PF.haptic.select();
        ta.dispatchEvent(new window.Event('input', { bubbles: true }));   // form nhận giá trị mới + trạng thái "chưa lưu"
        try { ta.focus(); ta.setSelectionRange(pos, pos); } catch (err) { /* bỏ qua */ }
      });
    }
    sync();
  }
  function formValidate(values) {
    var errs = {};
    if (String(values.name || '').length > NAME_MAX) errs.name = T('Tối đa {n} ký tự', { n: NAME_MAX });
    if (String(values.content || '').length > CONTENT_MAX) errs.content = T('Tối đa 2.000 ký tự');
    return errs;
  }
  function savedCard(res) { return F.doneCard('check', 'green', T('Đã lưu mẫu'), esc((res.item && res.item.title) || T('Mẫu'))); }
  function fieldRow(name) { return doc.querySelector('[data-row="' + name + '"]'); }
  function fieldErr(name) { return doc.querySelector('[data-err="' + name + '"]'); }
  /** Lỗi của máy chủ ở dạng câu tiếng Việt cho từng ô. Trả true = đã xử lý. */
  function saveConflict(e, api) {
    var d = (e && e.data) || {};
    if (e.status === 409 && e.code === 'limit_reached') { api.banner('bad', T('Đã đủ số mẫu riêng'), UI.errorText(e)); return true; }
    if (e.status !== 400 || e.code !== 'bad_field') return false;
    var list = (d.fields && d.fields.length) ? d.fields : [{ field: d.field, reason: d.reason }], shown = 0;
    list.forEach(function (it) {
      var row = fieldRow(it.field), box = fieldErr(it.field);
      if (!row || !box) return;
      var text = it.reason === 'required' ? T('Bắt buộc nhập')
        : it.reason === 'too_long' ? (it.field === 'name' ? T('Tối đa {n} ký tự', { n: NAME_MAX }) : T('Tối đa 2.000 ký tự'))
        : it.reason === 'unknown_placeholder' ? T('Chỗ cần điền lạ: {list}. Dùng nhãn bên dưới để chèn chỗ cần điền.', { list: (d.values || []).join(', ') || T('không nhận ra') })
        : UI.errorText(e);
      row.classList.add('is-bad'); box.innerHTML = '<span>' + esc(text) + '</span>'; box.hidden = false; shown++;
    });
    if (!shown) return false;
    api.banner('bad', TN('Có {n} ô cần sửa', shown), T('Sửa các ô màu đỏ rồi bấm {button} lại.', { button: T('Lưu mẫu') }));
    return true;
  }

  App.route('/tools/templates/new', T('Thêm mẫu'), function (ctx) {
    var m = F3.mount(ctx), pre = F.take(ctx.path);
    return F3.create(m, {
      polish: true, title: T('Thêm mẫu'), mainText: 'Lưu mẫu', what: 'form thêm mẫu', requireChange: true,
      sections: formSections(), footer: formFooter, afterPaint: formAfterPaint, validate: formValidate, onConflict: saveConflict,
      values: { name: pre.name || '', content: pre.content || '' },
      build: function (v) { return { name: String(v.name).trim(), content: String(v.content).trim() }; },
      send: function (body, key) { return API.createTemplate(body, key); },
      renderDone: savedCard,
      afterDone: function (res) {
        UI.toast(T('Đã lưu mẫu'));
        App.replace(detailPath(res.item.key));
      },
      doneButtons: function (res) { return { main: { text: T('Xem mẫu'), onClick: function () { App.replace(detailPath(res.item.key)); } } }; }
    });
  });

  App.route('/tools/templates/:id/edit', T('Sửa mẫu'), function (ctx) {
    var m = F3.mount(ctx), id = ctx.params.id;
    return F3.create(m, {
      title: T('Sửa mẫu'), mainText: 'Lưu mẫu', what: 'mẫu', notFound: 'templates', requireChange: true, showChanged: true, dirtyLine: true,
      sections: formSections(), footer: formFooter, afterPaint: formAfterPaint, validate: formValidate, onConflict: saveConflict,
      load: function () {
        return API.templates().then(function (d) {
          var it = (d.items || []).filter(function (x) { return x.key === id && !x.builtin; })[0];
          if (!it) throw new API.ApiError(404, 'not_found', T('Mẫu này không còn nữa.'));
          return { sub: it.title, values: { name: it.name, content: it.content } };
        });
      },
      build: function (v, changed) {
        var out = {}; changed.forEach(function (n) { out[n] = String(v[n]).trim(); });
        return out;
      },
      send: function (body) { return API.updateTemplate(id, body); },
      renderDone: savedCard,
      afterDone: function () { UI.toast(T('Đã lưu mẫu')); App.back(); },
      doneButtons: function () { return { main: { text: T('Xong'), onClick: function () { App.back(); } } }; }
    });
  });
})();
