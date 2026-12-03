/* BROKER-KHO 03/12/2026: tab, tìm, chip khu, "Xem thêm", bảng chi tiết căn. Chỉ DOM; dữ liệu qua m-data.js. */
(function () {
  'use strict';
  var D = window.MData;
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  /* Ảnh không tải được: bỏ thẻ img để chỉ còn khung + icon máy ảnh (không hiện icon ảnh vỡ của trình duyệt). */
  document.addEventListener('error', function (ev) {
    var t = ev.target;
    if (t && t.tagName === 'IMG') t.remove();
  }, true);
  $$('img').forEach(function (i) { if (i.complete && i.getAttribute('src') && !i.naturalWidth) i.remove(); });
  var listPanel = $('[data-list-panel]'), mapPanel = $('[data-map]');
  if (!listPanel) return;
  var state = { area: '', q: '' };

  function setTab(tab) {
    $$('[data-tab]').forEach(function (a) { a.setAttribute('aria-selected', a.getAttribute('data-tab') === tab ? 'true' : 'false'); });
    listPanel.hidden = tab !== 'list';
    if (mapPanel) mapPanel.hidden = tab !== 'map';
    D.setHash(tab);
  }
  $$('[data-tab]').forEach(function (a) {
    a.addEventListener('click', function (ev) { ev.preventDefault(); setTab(a.getAttribute('data-tab')); });
  });

  function fold(s) { return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/đ/g, 'd'); }
  function apply() {
    var filtering = !!(state.area || state.q), any = false, needle = fold(state.q);
    $$('.m-group', listPanel).forEach(function (sec) {
      var rows = $$('.v3-lr', sec), shown = 0, cap = 6;
      var expanded = sec.getAttribute('data-open') === '1';
      rows.forEach(function (row) {
        var ok = (!state.area || row.getAttribute('data-area') === state.area) &&
          (!needle || fold(row.getAttribute('data-q')).indexOf(needle) >= 0);
        if (ok) shown += 1;
        row.hidden = !ok || (!filtering && !expanded && shown > cap);
      });
      var more = $('[data-more]', sec);
      if (more) more.hidden = filtering || expanded || shown <= cap;
      sec.hidden = shown === 0;
      if (shown) any = true;
    });
    var empty = $('[data-empty]', listPanel);
    if (empty) empty.hidden = any;
  }

  var search = $('[data-search]', listPanel);
  if (search) search.addEventListener('input', function () { state.q = search.value; apply(); });
  $$('.v3-chip', listPanel).forEach(function (chip) {
    chip.addEventListener('click', function () {
      $$('.v3-chip', listPanel).forEach(function (c) { c.classList.toggle('is-on', c === chip); });
      state.area = chip.getAttribute('data-area') || '';
      apply();
    });
  });
  $$('[data-more]', listPanel).forEach(function (btn) {
    btn.addEventListener('click', function () {
      btn.closest('.m-group').setAttribute('data-open', '1');
      apply();
    });
  });
  $$('.tn-row[data-area]', mapPanel || document).forEach(function (row) {
    row.addEventListener('click', function (ev) {
      ev.preventDefault();
      var name = row.getAttribute('data-area');
      setTab('list');
      state.area = name;
      $$('.v3-chip', listPanel).forEach(function (c) { c.classList.toggle('is-on', c.getAttribute('data-area') === name); });
      apply();
    });
  });

  /* Chạm một dòng căn: bảng chi tiết ngay trong trang (ảnh, giá, thông số, nút liên hệ). Chưa có trang chi tiết công khai. */
  var sheet = $('[data-sheet]'), sheetPhotos = $('[data-sheet-photos]'), sheetBody = $('[data-sheet-body]');
  function openSheet(row) {
    sheetPhotos.textContent = '';
    (row.getAttribute('data-photos') || '').split('|').filter(Boolean).forEach(function (src) {
      var img = document.createElement('img'); img.src = src; img.alt = ''; img.loading = 'lazy'; sheetPhotos.appendChild(img);
    });
    sheetBody.textContent = '';
    ['.v3-lr__t', '.v3-lr__pr', '.v3-lr__l2', '.v3-lr__l3'].forEach(function (sel) {
      var src = $(sel, row); if (!src) return;
      sheetBody.appendChild(src.cloneNode(true));
    });
    var act = $('.kh-act'); if (act) sheetBody.appendChild(act.cloneNode(true));
    sheet.hidden = false;
  }
  function closeSheet() { sheet.hidden = true; }
  if (sheet) {
    listPanel.addEventListener('click', function (ev) {
      var row = ev.target.closest('.v3-lr'); if (!row) return;
      ev.preventDefault(); openSheet(row);
    });
    sheet.addEventListener('click', function (ev) { if (ev.target === sheet || ev.target.closest('[data-close]')) closeSheet(); });
    document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape') closeSheet(); });
  }

  apply();
  setTab(D.tabFromHash());
})();
