/* v3: cap nhat can cu. Nghiep vu giu nguyen tu factory v2, chi thay khung va lien ket. */
(function () {
  'use strict';
  var App = window.TrueNestApp, U3 = window.TrueNestUI3, UI = window.TrueNestUI, PF = window.TrueNestPlatform;
  var own = { '/dupupdate/:id': true, '/dupupdate/:id/:old': true };
  var legacy = {}, register = App.route;

  /* Khung v3 cho man do factory v2 dung: gan v3-page, h1 v3, href /v3 va role=alert cho khoi loi. Chay lai khi DOM doi. */
  function polish(ctx, cls) {
    function html(s) {
      s = String(s || '');
      if (s.indexOf('v3-page') < 0) s = s.replace(/class="(tn-page|cx-page)"/, 'class="$1 v3-page ' + cls + '"');
      return s.replace('<h1 class="sr-only">', '<h1 class="v3-h1">')
        .replace(/<div class="msg"( role="status")?>([\s\S]*?)<\/div>/g, function (m, _r, inner) { return inner.indexOf('data-retry') >= 0 ? '<div class="msg" role="alert">' + inner + '</div>' : m; })
        .replace(/href="[^"]*"( data-go="([^"]*)")/g, function (_m, attr, go) { return 'href="' + U3.href(go) + '"' + attr; });
    }
    function fake(n) {
      var next = html(n.innerHTML);
      if (next !== n.innerHTML) n.innerHTML = next;
      if (n.kids) Object.keys(n.kids).forEach(function (k) { fake(n.kids[k]); });
    }
    if (ctx.el.kids) { fake(ctx.el); return; }
    var page = ctx.el.querySelector('.tn-page, .cx-page');
    if (page && !page.classList.contains('v3-page')) page.classList.add('v3-page', cls);
    var h = ctx.el.querySelector('h1.sr-only'); if (h) h.className = 'v3-h1';
    Array.prototype.forEach.call(ctx.el.querySelectorAll('.msg'), function (m) { if (m.querySelector('[data-retry]') && m.getAttribute('role') !== 'alert') m.setAttribute('role', 'alert'); });
    Array.prototype.forEach.call(ctx.el.querySelectorAll('[data-go]'), function (a) { var w = U3.href(a.getAttribute('data-go')); if (a.getAttribute('href') !== w) a.setAttribute('href', w); });
  }
  function watch(ctx, cls) {
    polish(ctx, cls);
    if (typeof window.MutationObserver === 'function' && ctx.el.nodeType === 1) {
      try { new window.MutationObserver(function () { polish(ctx, cls); }).observe(ctx.el, { childList: true, subtree: true }); } catch (e) { /* khong co quan sat DOM */ }
    }
    [0, 24, 80, 200, 500, 1200].forEach(function (ms) { window.setTimeout(function () { polish(ctx, cls); }, ms); });
  }
  function mount(pattern, title, cls, ctx) {
    var factory = legacy[pattern];
    if (!factory) { ctx.el.innerHTML = U3.page(title, UI.msg('alert', 'Không tải được màn này', 'Vui lòng thử lại.', '<button type="button" class="tn-btn" data-retry>Thử lại</button>', 'alert'), cls); return { buttons: function () { return {}; } }; }
    var page = factory(ctx) || {}; watch(ctx, cls); return typeof adapt === 'function' ? adapt(pattern, ctx, page) : page;
  }

  App.route('/dupupdate/:id', 'Cập nhật căn cũ', function (ctx) { return mount('/dupupdate/:id', 'Cập nhật căn cũ', 'v3-dupu', ctx); });
  App.route('/dupupdate/:id/:old', 'Cập nhật căn cũ', function (ctx) { return mount('/dupupdate/:id/:old', 'Cập nhật căn cũ', 'v3-dupu', ctx); });
  /* Factory v2 dang ky sau tep nay: giu lai de lam nguon nghiep vu, route v3 (dang ky truoc) thang khi khop. */
  App.route = function (pattern, title, factory) { if (own[pattern]) legacy[pattern] = factory; return register.call(App, pattern, title, factory); };
})();
