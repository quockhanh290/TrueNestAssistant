(function (root) {
  'use strict';
  var active = null;
  function validDay(value) { return /^\d{4}-\d{2}-\d{2}$/.test(String(value || '')); }
  function parts(value) { var p = value.split('-').map(Number); return { y: p[0], m: p[1], d: p[2] }; }
  function key(y, m, d) { return String(y).padStart(4, '0') + '-' + String(m).padStart(2, '0') + '-' + String(d).padStart(2, '0'); }
  function monthKey(y, m) { return key(y, m, 1).slice(0, 7); }
  function shift(y, m, n) { var z = (y * 12 + m - 1) + n; return { y: Math.floor(z / 12), m: z % 12 + 1 }; }
  function daysIn(y, m) { return new Date(Date.UTC(y, m, 0)).getUTCDate(); }
  function mondayOffset(y, m) { var d = new Date(Date.UTC(y, m - 1, 1)).getUTCDay(); return (d + 6) % 7; }
  function monthOutside(y, m, min, max) {
    var first = key(y, m, 1), last = key(y, m, daysIn(y, m));
    return !!((min && last < min) || (max && first > max));
  }
  function open(options) {
    options = options || {};
    if (!validDay(options.today)) throw new Error('TrueNestDayPicker.open requires today');
    if (active) return active.handle;
    var labels = options.labels || {}, weekdays = labels.weekdays || [], months = labels.months || [];
    var allowed = options.allowedDays == null ? null : new Set(options.allowedDays);
    var marks = new Set(options.marks || []), legend = options.legend || [];
    var selected = validDay(options.value) ? options.value : '';
    var start = parts(selected || options.today), y = start.y, m = start.m, picked = false, closed = false;
    var wrap = document.createElement('div'); wrap.className = 'dpk' + (options.variant === 'v3' ? ' dpk--v3' : ''); wrap.setAttribute('data-dpk', '');
    wrap.setAttribute('role', 'dialog'); wrap.setAttribute('aria-modal', 'true'); wrap.setAttribute('aria-label', labels.title || '');
    wrap.innerHTML = '<div class="dpk__scrim" data-dpk-scrim></div><section class="dpk__sheet">' +
      '<header class="dpk__head"><strong>' + escapeText(labels.title || '') + '</strong><button type="button" data-dpk-close>✕</button></header>' +
      (options.hint ? '<p class="dpk__hint" data-dpk-hint>' + escapeText(options.hint) + '</p>' : '') +
      '<div class="dpk__nav"><button type="button" data-dpk-prev>‹</button><strong data-dpk-month></strong><button type="button" data-dpk-next>›</button></div>' +
      '<div class="dpk__dow"></div><div class="dpk__grid"></div>' +
      (legend.length ? '<div class="dpk__legend" data-dpk-legend>' + legend.map(function (item) { return '<span data-dpk-legend-item="' + escapeText(item.kind) + '"><i aria-hidden="true"></i>' + escapeText(item.text) + '</span>'; }).join('') + '</div>' : '') +
      '<button type="button" class="dpk__today" data-dpk-today-btn hidden></button></section>';
    var closeButton = wrap.querySelector('[data-dpk-close]'), prev = wrap.querySelector('[data-dpk-prev]'), next = wrap.querySelector('[data-dpk-next]');
    closeButton.setAttribute('aria-label', labels.close || ''); prev.setAttribute('aria-label', labels.prev || ''); next.setAttribute('aria-label', labels.next || '');
    wrap.querySelector('[data-dpk-today-btn]').textContent = labels.today || '';
    function enabled(day) { return (!options.min || day >= options.min) && (!options.max || day <= options.max) && (!allowed || allowed.has(day)); }
    function render() {
      var mk = monthKey(y, m), title = wrap.querySelector('[data-dpk-month]'); title.dataset.dpkMonth = mk;
      title.textContent = (months[m - 1] || String(m)) + ' ' + y;
      prev.disabled = monthOutside(shift(y, m, -1).y, shift(y, m, -1).m, options.min, options.max);
      next.disabled = monthOutside(shift(y, m, 1).y, shift(y, m, 1).m, options.min, options.max);
      wrap.querySelector('.dpk__dow').innerHTML = weekdays.map(function (x) { return '<span>' + escapeText(x) + '</span>'; }).join('');
      var first = shift(y, m, -1), lead = mondayOffset(y, m), previousDays = daysIn(first.y, first.m), cells = [];
      for (var i = 0; i < 42; i += 1) {
        var cy = y, cm = m, cd = i - lead + 1;
        if (cd < 1) { cy = first.y; cm = first.m; cd = previousDays + cd; }
        else if (cd > daysIn(y, m)) { var after = shift(y, m, 1); cy = after.y; cm = after.m; cd -= daysIn(y, m); }
        var day = key(cy, cm, cd), off = cm !== m, disabled = off || !enabled(day);
        cells.push('<button type="button" data-dpk-day="' + day + '"' + (day === options.today ? ' data-dpk-today' : '') +
          (selected === day ? ' aria-pressed="true"' : ' aria-pressed="false"') + (disabled ? ' disabled aria-disabled="true"' : '') +
          (off ? ' data-dpk-outside' : '') + (marks.has(day) ? ' data-dpk-mark' : '') + '>' + cd +
          (marks.has(day) ? '<i class="dpk__mark" aria-hidden="true"></i>' : '') + '</button>');
      }
      wrap.querySelector('.dpk__grid').innerHTML = cells.join('');
      var todayButton = wrap.querySelector('[data-dpk-today-btn]'); todayButton.hidden = !(enabled(options.today) && !options.today.startsWith(mk));
    }
    function finish(isPick, day) {
      if (closed) return; closed = true; picked = isPick; document.removeEventListener('keydown', onKey); wrap.remove(); active = null;
      if (isPick) { if (typeof options.onPick === 'function') options.onPick(day); }
      else if (typeof options.onClose === 'function') options.onClose();
    }
    function onKey(event) { if (event.key === 'Escape') finish(false); }
    wrap.addEventListener('click', function (event) {
      var dayButton = event.target.closest('[data-dpk-day]');
      if (dayButton && !dayButton.disabled) { finish(true, dayButton.dataset.dpkDay); return; }
      if (event.target.closest('[data-dpk-close]') || event.target.hasAttribute('data-dpk-scrim')) { finish(false); return; }
      if (event.target.closest('[data-dpk-prev]') && !prev.disabled) { var p = shift(y, m, -1); y = p.y; m = p.m; render(); return; }
      if (event.target.closest('[data-dpk-next]') && !next.disabled) { var n = shift(y, m, 1); y = n.y; m = n.m; render(); return; }
      if (event.target.closest('[data-dpk-today-btn]')) { var t = parts(options.today); y = t.y; m = t.m; render(); }
    });
    document.addEventListener('keydown', onKey); document.body.appendChild(wrap); render();
    var handle = { close: function () { finish(false); } }; active = { handle: handle }; return handle;
  }
  function escapeText(value) { var e = document.createElement('span'); e.textContent = String(value); return e.innerHTML; }
  root.TrueNestDayPicker = { open: open, close: function () { if (active) active.handle.close(); }, isOpen: function () { return !!active; } };
})(window);
