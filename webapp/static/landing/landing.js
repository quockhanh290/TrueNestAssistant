/* Landing /gioi-thieu: scheme (sang/toi) va ngon ngu (vi/en). Chay ngay trong <head> de khong nhay mau. */
(function () {
  var d = document.documentElement, q = new URLSearchParams(location.search);
  var scheme = q.get('scheme') || (matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
  d.setAttribute('data-scheme', scheme === 'dark' ? 'dark' : 'light');
  if (q.get('lang') === 'en' || q.get('lang') === 'vi') d.setAttribute('data-lang', q.get('lang'));
  function nav() {
    var en = d.getAttribute('data-lang') === 'en', a = document.getElementById('navKh');
    if (a) a.setAttribute('href', en ? '#renter-en' : '#renter');
  }
  document.addEventListener('DOMContentLoaded', function () {
    var s = document.getElementById('schemeBtn'), l = document.getElementById('langBtn');
    if (s) s.onclick = function () { d.setAttribute('data-scheme', d.getAttribute('data-scheme') === 'dark' ? 'light' : 'dark'); };
    if (l) l.onclick = function () { d.setAttribute('data-lang', d.getAttribute('data-lang') === 'en' ? 'vi' : 'en'); nav(); };
    nav();
  });
})();
