/* BROKER-KHO 03/12/2026: tab, tìm, chip khu, "Xem thêm", bảng lọc (04/12). Chỉ DOM; dữ liệu qua m-data.js. */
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
  var state = { area: '', q: '', price: '', beds: '' };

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
    var filtering = !!(state.area || state.q || state.price || state.beds), any = false, needle = fold(state.q);
    var band = state.price ? bands[state.price] : null;
    function priceOk(row) {
      if (!band) return true;
      var v = Number(row.getAttribute('data-price') || 0);
      if (!v) return false;
      return (band[0] === null || v >= band[0]) && (band[1] === null || v <= band[1]);
    }
    $$('.m-group', listPanel).forEach(function (sec) {
      var rows = $$('.v3-lr', sec), shown = 0, cap = 6;
      var expanded = sec.getAttribute('data-open') === '1';
      rows.forEach(function (row) {
        var ok = (!state.area || row.getAttribute('data-area') === state.area) &&
          (!needle || fold(row.getAttribute('data-q')).indexOf(needle) >= 0) && priceOk(row) &&
          (!state.beds || row.getAttribute('data-beds') === state.beds);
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

  /* Chạm một dòng căn: thẻ a mở trang chi tiết thật /m/<tên>/<mã căn> (bộ vẽ chi tiết của /s/), không chặn.
   * Nút lọc (BROKERKHO-DETAIL 04/12, trước đây không gắn sự kiện nào): mở bảng data-filter-sheet; chọn mức giá + phòng ngủ
   * rồi bấm Xem kết quả để lọc cùng ô tìm và chip khu. Xóa trả về mặc định. */
  var fsheet = $('[data-filter-sheet]'), fbtn = $('[data-filter]', listPanel);
  var bands = {};
  if (fsheet) (fsheet.getAttribute('data-bands') || '').split(';').forEach(function (b) {
    var p = b.split(':'); bands[p[0]] = [p[1] ? Number(p[1]) : null, p[2] ? Number(p[2]) : null];
  });
  function pick(kind, value) {
    $$('[data-f-' + kind + ']', fsheet).forEach(function (c) {
      var on = c.getAttribute('data-f-' + kind) === value;
      c.classList.toggle('is-on', on); c.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }
  function chosen(kind) { var c = $('[data-f-' + kind + '].is-on', fsheet); return c ? c.getAttribute('data-f-' + kind) : ''; }
  function openFilter() { pick('price', state.price || 'any'); pick('beds', state.beds || ''); fsheet.hidden = false; }
  function closeFilter() { fsheet.hidden = true; }
  if (fsheet && fbtn) {
    fbtn.addEventListener('click', openFilter);
    fsheet.addEventListener('click', function (ev) {
      var t = ev.target;
      if (t === fsheet || t.closest('[data-close]')) { closeFilter(); return; }
      var c = t.closest('[data-f-price],[data-f-beds]');
      if (c) {
        var kind = c.hasAttribute('data-f-price') ? 'price' : 'beds';
        pick(kind, c.getAttribute('data-f-' + kind));
        return;
      }
      if (t.closest('[data-f-clear]')) { pick('price', 'any'); pick('beds', ''); return; }
      if (t.closest('[data-f-apply]')) {
        state.price = chosen('price') === 'any' ? '' : chosen('price');
        state.beds = chosen('beds');
        fbtn.classList.toggle('is-on', !!(state.price || state.beds));
        closeFilter(); apply();
      }
    });
    document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape') closeFilter(); });
  }

  apply();
  setTab(D.tabFromHash());
})();
