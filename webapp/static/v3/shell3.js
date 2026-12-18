/* TrueNest v3 wide shell: rail and empty detail state. Routing and pane choice stay in router.js. */
(function (root) {
  'use strict';
  var doc = root.document, UI = root.TrueNestUI, API = root.TrueNestAPI;
  var host = null, rail = null, empty = null, state = { enabled: false, empty: false, active: '', admin: false };
  var today = { counts: {} }, profile = {}, loading = null;

  /* ADMINWIDE 07/12: menu cap hai cua Quan tri (Khanh duyet 07/12, ui/mock-admin-wide-2026-12-07 anh 14-17). 19 muc, `short` la nhan 72px o iPad doc. */
  /* LOGO 07/12: logo «Rc hai cạnh xiên» đã duyệt (cùng đường vẽ landing/src/partials/header.html), màu qua token. */
  var LOGO = '<svg class="dk-mark" viewBox="0 0 64 64" width="36" height="36" aria-hidden="true" focusable="false"><rect class="bm-bg" width="64" height="64" rx="16"/><g transform="translate(32 32) scale(0.904) translate(-32 -32)"><path d="M12.00 22.00 L32.00 8.00 L52.00 22.00" fill="none" stroke="currentColor" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/><path d="M14.10 32.50 Q32.00 37.50 49.90 32.50" fill="none" stroke="currentColor" stroke-width="4.5" stroke-linecap="round"/><path d="M16.20 43.00 Q32.00 48.00 47.80 43.00" fill="none" stroke="currentColor" stroke-width="4.5" stroke-linecap="round" opacity="0.82"/><path d="M18.30 53.50 Q32.00 58.50 45.70 53.50" fill="none" stroke="currentColor" stroke-width="4.5" stroke-linecap="round" opacity="0.64"/></g></svg>';
  var ADMIN_NAV = [
    { to: '/admin', icon: 'grid', label: 'Tổng quan', short: 'Tổng quan', sep: 'after' },
    { to: '/admin/ops', icon: 'clock', label: 'Nhật ký vận hành', short: 'Nhật ký' },
    { to: '/admin/brokers', icon: 'users', label: 'Danh sách môi giới', short: 'DS môi giới' },
    { to: '/admin/pilot', icon: 'check', label: 'Nhóm thử nghiệm', short: 'Thử nghiệm' },
    { to: '/admin/support', icon: 'alert', label: 'Yêu cầu hỗ trợ môi giới', short: 'Hỗ trợ' },
    { to: '/admin/timeline', icon: 'clock', label: 'Dòng thời gian', short: 'Thời gian', sep: 'after' },
    { to: '/admin/switch', icon: 'zap', label: 'Công tắc khẩn cấp', short: 'Khẩn cấp' },
    { to: '/admin/money', icon: 'wallet', label: 'Tiền & gói', short: 'Tiền & gói' },
    { to: '/admin/pay', icon: 'card', label: 'Thanh toán & khuyến mãi', short: 'Thanh toán' },
    { to: '/admin/broker', icon: 'users', label: 'Môi giới', short: 'Cài MG' },
    { to: '/admin/renter', icon: 'user', label: 'Khách thuê', short: 'Khách thuê' },
    { to: '/admin/match', icon: 'swap', label: 'Ghép khách với môi giới', short: 'Ghép khách' },
    { to: '/admin/quiet', icon: 'moon', label: 'Giờ yên lặng', short: 'Yên lặng' },
    { to: '/admin/khoreview', icon: 'building', label: 'Chấm cặp danh mục', short: 'Kho' },
    { to: '/admin/bridge', icon: 'link', label: 'Cầu Zalo và WhatsApp', short: 'Cầu' },
    { to: '/admin/spam', icon: 'shield', label: 'Chống spam & giới hạn', short: 'Giới hạn' },
    { to: '/admin/aibudget', icon: 'cpuCoin', label: 'AI: ngân sách', short: 'AI ngân sách' },
    { to: '/admin/aiuse', icon: 'cpuClock', label: 'AI: lượt dùng', short: 'AI lượt' },
    { to: '/admin/log', icon: 'book', label: 'Nhật ký thay đổi', short: 'Thay đổi' }
  ];
  /* Trang con cua mot muc menu: tinh muc dang mo tu duong dan. */
  function adminActive(path) {
    path = String(path || '/admin').split('?')[0];
    var map = [['/admin/kho', '/admin/khoreview'], ['/admin/reviews', '/admin/match'], ['/admin/zalo', '/admin/bridge'], ['/admin/tiers', '/admin/money'],
      ['/admin/system', '/admin/log'], ['/admin/ops', '/admin/ops'], ['/admin/brokers', '/admin/brokers'], ['/admin/pilot', '/admin/pilot'],
      ['/admin/support', '/admin/support'], ['/admin/timeline', '/admin/timeline']];
    if (path === '/admin') return '/admin';
    for (var i = 0; i < map.length; i++) if (path === map[i][0] || path.indexOf(map[i][0] + '/') === 0 || (map[i][0] === '/admin/kho' && /^\/admin\/kho[a-z]*(\/|$)/.test(path))) return map[i][1];
    var seg = path.split('/')[2];
    return seg ? '/admin/' + seg : '/admin';
  }
  function adminRailHtml() {
    var cur = adminActive(state.active);
    return '<div class="dk-brand">' + LOGO + '<span class="dk-brand__t"><b>Quản trị</b><small>Chỉ Khanh thấy</small></span></div>' +
      '<nav class="dk-nav dk-nav--adm" aria-label="Menu Quản trị">' +
      '<a class="dk-rail__item dk-rail__item--back" data-go="/" data-adm-back href="#"><span class="dk-rail__icon" aria-hidden="true">' + icon('chevron', 18) + '</span><span class="dk-rail__label">Về trang chính</span></a>' +
      ADMIN_NAV.map(function (item) {
        return '<a class="dk-rail__item" data-go="' + UI.esc(item.to) + '" data-adm href="#"' + (item.to === cur ? ' aria-current="page"' : '') + '>' +
          '<span class="dk-rail__icon" aria-hidden="true">' + icon(item.icon, 20) + '</span><span class="dk-rail__label">' + UI.esc(item.label) + '</span>' +
          '<span class="dk-rail__short" aria-hidden="true">' + UI.esc(item.short) + '</span></a>' + (item.sep ? '<div class="dk-sep" aria-hidden="true"></div>' : '');
      }).join('') + '</nav>';
  }

  function icon(name, size) {
    var fn = UI.ICON[name] || UI.ICON.home;
    return fn ? fn(size || 20) : '';
  }
  function navItems() {
    var nav = root.TrueNestV3Nav;
    return nav && nav.items ? nav.items(today, profile) : [];
  }
  function railHtml() {
    if (state.admin) return adminRailHtml();
    var name = profile.name || profile.first_name || 'Môi giới';
    /* HUBCHIP 10/12: logo bam duoc ve trang chinh; muc «Trang chinh» chi o rail (khong dua vao navItems cua trang chinh hep). */
    var homeLabel = UI.T ? UI.T('Trang chính') : 'Trang chính';
    var homeItem = { to: '/', icon: 'home', label: homeLabel };
    return '<a class="dk-brand" data-go="/" href="#" aria-label="TrueNest">' + LOGO + '<span class="dk-brand__t"><b>TrueNest</b><small>' + UI.esc(name) + '</small></span></a>' +
      '<nav class="dk-nav" aria-label="' + (UI.T ? UI.T('Điều hướng chính') : 'Điều hướng chính') + '">' + [homeItem].concat(navItems()).map(function (item) {
        return '<a class="dk-rail__item" data-go="' + UI.esc(item.to) + '" href="#"' + (item.to === state.active ? ' aria-current="page"' : '') + '>' +
          '<span class="dk-rail__icon" aria-hidden="true">' + icon(item.icon, 20) + '</span><span class="dk-rail__label">' + UI.esc(item.label) + '</span>' +
          (item.val ? '<span class="dk-rail__val">' + UI.esc(item.val) + '</span>' : '') + '</a>';
      }).join('') + '</nav><div class="dk-today" data-wide-today></div>';
  }
  function paintRail() {
    if (!rail) return;
    rail.innerHTML = railHtml();
    rail.className = 'dk-rail' + (state.admin ? ' dk-rail--adm' : '');
    var block = rail.querySelector('[data-wide-today]'), nav = root.TrueNestV3Nav;
    if (block && nav && nav.todayBlock) block.innerHTML = nav.todayBlock(today);
    if (state.admin) { var cur = rail.querySelector('a[aria-current="page"]'); if (cur && cur.scrollIntoView) cur.scrollIntoView({ block: 'nearest' }); }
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
      empty.innerHTML = '<span class="dk-empty__icon" aria-hidden="true">' + icon('building', 28) + '</span><p>' + (UI.T ? UI.T('Chọn một mục trong danh sách để xem chi tiết.') : 'Chọn một mục trong danh sách để xem chi tiết.') + '</p>';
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
    Array.prototype.slice.call(list.querySelectorAll('[data-go],[data-pairs]')).forEach(function (row) {
      var go = String(row.getAttribute('data-go') || '').split('?')[0], pairs = row.getAttribute('data-pairs');
      /* ADMINWIDE: dong nhom kho mang danh sach cap «a|b,a|b»; dong dang mo la dong chua cap dang xem. */
      if (pairs) go = pairs.split(',').map(function (p) { var ab = p.split('|'); return '/admin/khoreview/' + encodeURIComponent(ab[0]) + '/' + encodeURIComponent(ab[1]); }).indexOf(want) >= 0 ? want : '';
      var ok = !done && want && go === want;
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
    if (!state.enabled) { remove(); doc.documentElement.removeAttribute('data-admin'); return; }
    if (state.admin) doc.documentElement.setAttribute('data-admin', ''); else doc.documentElement.removeAttribute('data-admin');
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

  function adminLabel(path) {
    for (var i = 0; i < ADMIN_NAV.length; i++) if (ADMIN_NAV[i].to === path) return ADMIN_NAV[i].label;
    return '';
  }
  root.TrueNestWideShell = { sync: sync, refresh: refresh, adminLabel: adminLabel };
  if (UI && UI.reloadStale) {
    var reloadStale = UI.reloadStale;
    UI.reloadStale = function () {
      var result = reloadStale.apply(UI, arguments);
      if (state.enabled) refresh();
      return result;
    };
  }
})(window);
