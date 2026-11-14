/* Trạng thái giả lập: ?s=default|manual|none  &t=light|dark  &sheet=1
   default = khách có ngôn ngữ en, chưa chọn tay; manual = khách en nhưng môi giới chọn VI; none = khách chưa có ngôn ngữ. */
(function () {
  var q = new URLSearchParams(location.search), S = q.get('s') || 'default', T = q.get('t') || 'dark';
  document.documentElement.setAttribute('data-scheme', T);
  var TXT = {
    en: "The 2-bedroom apartment in Son Tra is VND 12M/month. When would you like to view it, Anna? I'll arrange it with the landlord.",
    vi: "Dạ căn 2 phòng ngủ ở Sơn Trà giá 12 triệu/tháng ạ. Anna muốn đi xem lúc nào để em hẹn chủ nhà ạ?"
  };
  var NAME = { en: 'English', vi: 'Tiếng Việt' };
  var clientLang = S === 'none' ? null : 'en';   // en/ko/zh/ru -> en
  var picked = S === 'manual' ? 'vi' : null;
  function auto() { return clientLang ? 'en' : 'vi'; }
  function cur() { return picked || auto(); }
  function note() {
    if (picked && picked !== auto()) return 'Đã chọn tay' + (clientLang ? ' · khách dùng ' + NAME[clientLang] : '') + ' · <button type="button" data-reset>Đặt lại theo khách</button>';
    if (picked) return 'Đã chọn tay';
    return clientLang ? 'Theo ngôn ngữ của khách (' + NAME[clientLang] + ')' : 'Khách chưa có ngôn ngữ, mặc định tiếng Việt';
  }
  function render() {
    var l = cur();
    each('[data-text]', function (e) { e.textContent = TXT[l]; e.lang = l; });
    each('[data-note]', function (e) { e.innerHTML = note(); e.classList.toggle('is-manual', !!picked); });
    each('[data-lang]', function (b) {
      var on = b.dataset.lang === l;
      var attr = b.getAttribute('role') === 'radio' ? 'aria-checked' : (b.closest('.seg') ? 'aria-selected' : 'aria-pressed');
      b.setAttribute(attr, on);
    });
    each('[data-cur]', function (e) { e.textContent = NAME[l]; });
    each('[data-cur-sub]', function (e) { e.textContent = note().replace(/<[^>]+>/g, ''); });
  }
  function each(sel, fn) { Array.prototype.forEach.call(document.querySelectorAll(sel), fn); }
  document.addEventListener('click', function (e) {
    var b = e.target.closest('[data-lang]');
    if (b) { picked = b.dataset.lang; render(); each('.tl-sheet-bg', function (s) { s.classList.remove('on'); }); }
    if (e.target.closest('[data-reset]')) { picked = null; render(); }
    if (e.target.closest('[data-open-sheet]')) each('.tl-sheet-bg', function (s) { s.classList.add('on'); });
    if (e.target.classList && e.target.classList.contains('tl-sheet-bg')) e.target.classList.remove('on');
  });
  document.addEventListener('DOMContentLoaded', function () {
    render();
    if (q.get('sheet')) each('.tl-sheet-bg', function (s) { s.classList.add('on'); });
  });
})();
