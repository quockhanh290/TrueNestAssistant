/* TrueNest v3 wide shell: rail and empty detail state. Routing and pane choice stay in router.js. */
(function (root) {
  'use strict';
  var doc = root.document, UI = root.TrueNestUI, API = root.TrueNestAPI;
  var host = null, rail = null, empty = null, state = { enabled: false, empty: false, active: '' };
  var today = { counts: {} }, profile = {}, loading = null;

  function icon(name, size) {
    var fn = UI.ICON[name] || UI.ICON.home;
    return fn ? fn(size || 20) : '';
  }
  function navItems() {
    var nav = root.TrueNestV3Nav;
    return nav && nav.items ? nav.items(today, profile) : [];
  }
  function railHtml() {
    var name = profile.name || profile.first_name || 'Môi giới';
    return '<div class="dk-brand"><span class="dk-mark" aria-hidden="true">T</span><span class="dk-brand__t"><b>TrueNest</b><small>' + UI.esc(name) + '</small></span></div>' +
      '<nav class="dk-nav" aria-label="Điều hướng chính">' + navItems().map(function (item) {
        return '<a class="dk-rail__item" data-go="' + UI.esc(item.to) + '" href="#"' + (item.to === state.active ? ' aria-current="page"' : '') + '>' +
          '<span class="dk-rail__icon" aria-hidden="true">' + icon(item.icon, 20) + '</span><span class="dk-rail__label">' + UI.esc(item.label) + '</span>' +
          (item.val ? '<span class="dk-rail__val">' + UI.esc(item.val) + '</span>' : '') + '</a>';
      }).join('') + '</nav><div class="dk-today" data-wide-today></div>';
  }
  function paintRail() {
    if (!rail) return;
    rail.innerHTML = railHtml();
    var block = rail.querySelector('[data-wide-today]'), nav = root.TrueNestV3Nav;
    if (block && nav && nav.todayBlock) block.innerHTML = nav.todayBlock(today);
  }
  function ensure() {
    host = host || doc.getElementById('app');
    if (!host) return;
    if (!rail) {
      rail = doc.createElement('aside');
      rail.className = 'dk-rail';
      host.insertBefore(rail, host.firstChild);
    }
    if (!empty) {
      empty = doc.createElement('div');
      empty.className = 'dk-empty';
      empty.setAttribute('data-pane', 'detail');
      empty.innerHTML = '<span class="dk-empty__icon" aria-hidden="true">' + icon('building', 28) + '</span><p>Chọn một mục trong danh sách để xem chi tiết.</p>';
      host.appendChild(empty);
    }
  }
  /* §13.3-§13.5: dau dong dang mo, an h1/h2 trung dau o, dua nut cua trang len dau o. Chi chay khi khung wide bat. */
  var ticks = 0, timer = null;
  function panes() {
    return Array.prototype.slice.call(doc.querySelectorAll('#app>section.view[data-pane]')).filter(function (v) { return !v.hidden; });
  }
  function textOf(node) { return String(node && node.textContent || '').replace(/\s+/g, ' ').trim().toLowerCase(); }
  function markCurrent(list, detail) {
    var want = detail ? String(detail.getAttribute('data-path') || '').split('?')[0] : '', done = false;
    Array.prototype.slice.call(list.querySelectorAll('[data-go]')).forEach(function (row) {
      var ok = !done && want && String(row.getAttribute('data-go') || '').split('?')[0] === want;
      if (ok) { done = true; if (row.getAttribute('aria-current') !== 'true') row.setAttribute('aria-current', 'true'); }
      else if (row.hasAttribute('aria-current')) row.removeAttribute('aria-current');
    });
  }
  function hideDupTitles(view) {
    var head = view.querySelector('.tn-page-header'), title = head ? textOf(head.querySelector('[data-page-title]')) : '';
    Array.prototype.slice.call(view.querySelectorAll('h1,h2')).forEach(function (h) {
      if (head && head.contains(h)) return;
      if (title && textOf(h) === title) h.setAttribute('data-dup-title', '');
      else if (h.hasAttribute('data-dup-title')) h.removeAttribute('data-dup-title');
    });
  }
  function liftActions(view) {
    var head = view.querySelector('.tn-page-header');
    if (!head) return;
    Array.prototype.slice.call(view.querySelectorAll('[data-head-actions]')).forEach(function (block) {
      if (head.contains(block)) return;
      Array.prototype.slice.call(head.querySelectorAll('[data-head-actions]')).forEach(function (old) {
        if (old._tnHome && old._tnHome.parentNode) old._tnHome.parentNode.removeChild(old._tnHome);
        old.parentNode.removeChild(old);
      });
      var home = doc.createComment('head-actions');
      block.parentNode.insertBefore(home, block);
      block._tnHome = home;
      var bar = head.querySelector('.actionbar');
      head.insertBefore(block, bar || null);
    });
  }
  function restoreActions() {
    Array.prototype.slice.call(doc.querySelectorAll('.tn-page-header [data-head-actions]')).forEach(function (block) {
      var home = block._tnHome;
      if (home && home.parentNode) { home.parentNode.insertBefore(block, home); home.parentNode.removeChild(home); }
      block._tnHome = null;
    });
  }
  function decorate() {
    if (!state.enabled) return;
    var vs = panes(), list = null, detail = null;
    vs.forEach(function (v) {
      var kind = v.getAttribute('data-pane');
      if (kind === 'list') list = v; else if (kind === 'detail') detail = v;
      hideDupTitles(v);
      if (kind === 'detail') liftActions(v);
    });
    if (list) markCurrent(list, detail);
  }
  function stopTicks() { if (timer) { root.clearInterval(timer); timer = null; } }
  function schedule() {
    ticks = 0;
    decorate();
    if (timer || !state.enabled) return;
    timer = root.setInterval(function () {
      ticks += 1;
      decorate();
      if (ticks >= 48 || !state.enabled) stopTicks();
    }, 250);
  }
  doc.addEventListener('click', function () { if (state.enabled) schedule(); });

  function remove() {
    stopTicks();
    restoreActions();
    if (rail && rail.parentNode) rail.parentNode.removeChild(rail);
    if (empty && empty.parentNode) empty.parentNode.removeChild(empty);
    rail = null; empty = null;
  }
  function refresh() {
    if (!state.enabled || loading) return loading;
    loading = Promise.all([
      API.today().catch(function () { return { counts: {} }; }),
      API.profile().catch(function () { return {}; })
    ]).then(function (values) {
      today = values[0] || { counts: {} }; profile = values[1] || {};
      paintRail(); loading = null;
    }, function () { loading = null; paintRail(); });
    return loading;
  }
  function sync(next) {
    state = next || state;
    if (!state.enabled) { remove(); return; }
    ensure();
    empty.hidden = !state.empty;
    paintRail();
    schedule();
  }

  /* §12.8: rail va trang chinh dung chung MOT loi goi dang bay (today/profile); chi khi khung wide dang bat. */
  ['today', 'profile'].forEach(function (name) {
    var original = API && API[name], flying = null;
    if (typeof original !== 'function') return;
    API[name] = function () {
      if (!state.enabled) return original.apply(API, arguments);
      if (!flying) {
        var settle = function () { flying = null; };
        flying = original.apply(API, arguments);
        flying.then(settle, settle);
      }
      return flying;
    };
  });

  root.TrueNestWideShell = { sync: sync, refresh: refresh };
  if (UI && UI.reloadStale) {
    var reloadStale = UI.reloadStale;
    UI.reloadStale = function () {
      var result = reloadStale.apply(UI, arguments);
      if (state.enabled) refresh();
      return result;
    };
  }
})(window);
