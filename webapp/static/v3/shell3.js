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
  function remove() {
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
