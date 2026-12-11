/* BROKERKHO-SHORTLIST 04/12/2026: nút «Lưu căn» / «Đã lưu» trên chi tiết căn /m/<tên>/<mã căn>. Danh sách đã lưu đọc/ghi qua
   MData (lớp bọc nền tảng m-data.js); tệp này chỉ đụng DOM. */
(function () {
  'use strict';
  var D = window.MData, btn = document.querySelector('[data-m-save]');
  if (!D || !btn) return;
  var id = btn.getAttribute('data-m-save');
  function paint() {
    var on = D.savedLoad().indexOf(id) >= 0;
    btn.setAttribute('aria-pressed', on ? 'true' : 'false');
    btn.textContent = (on ? '✓ ' : '') + btn.getAttribute(on ? 'data-on' : 'data-off');
  }
  btn.addEventListener('click', function () {
    var ids = D.savedLoad(), i = ids.indexOf(id);
    if (i >= 0) ids.splice(i, 1); else { ids.unshift(id); if (D.ev) D.ev('save'); }   /* LISTINGREPORT L2: lưu mới = một lượt «Lưu căn» */
    D.savedSave(ids.slice(0, 10));
    paint();
  });
  paint();
})();
