/* group d: static-mock behaviour. Parts of the day <-> exact hours, live count. */
(function () {
  function slotsOf(part) {
    return [].filter.call(document.querySelectorAll('.slot[data-part="' + part.getAttribute('data-part') + '"]'), function (s) { return !s.disabled; });
  }
  function sync(part) {
    var sl = slotsOf(part);
    if (sl.length) part.setAttribute('data-sel', sl.filter(function (s) { return s.getAttribute('aria-pressed') === 'true'; }).length);
    var sel = +part.getAttribute('data-sel'), tot = +part.getAttribute('data-total');
    part.setAttribute('aria-pressed', sel === 0 ? 'false' : (sel === tot ? 'true' : 'mixed'));
    var n = part.querySelector('.part__n'); if (n) n.textContent = sel + '/' + tot;
  }
  function count() {
    var parts = document.querySelectorAll('.part'), n = 0;
    if (parts.length) [].forEach.call(parts, function (p) { n += +p.getAttribute('data-sel') || 0; });
    else n = document.querySelectorAll('.slot[aria-pressed="true"]').length;
    [].forEach.call(document.querySelectorAll('[data-n]'), function (e) { e.textContent = n; });
  }
  document.addEventListener('click', function (ev) {
    var t = ev.target.closest ? ev.target : ev.target.parentNode;
    var s = t.closest('.slot'), p = t.closest('.part');
    if (s && !s.disabled) {
      s.setAttribute('aria-pressed', s.getAttribute('aria-pressed') === 'true' ? 'false' : 'true');
      var pp = document.querySelector('.part[data-part="' + s.getAttribute('data-part') + '"]'); if (pp) sync(pp);
    } else if (p && !p.disabled) {
      var sl = slotsOf(p), full = +p.getAttribute('data-sel') === +p.getAttribute('data-total');
      if (sl.length) sl.forEach(function (x) { x.setAttribute('aria-pressed', full ? 'false' : 'true'); });
      else p.setAttribute('data-sel', full ? 0 : p.getAttribute('data-total'));
      sync(p);
    }
    count();
  });
  [].forEach.call(document.querySelectorAll('.part'), sync);
  count();
})();
