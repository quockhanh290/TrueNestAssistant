/* v3: man van hanh kho. */
(function () {
  'use strict';
  var App = window.TrueNestApp, U3 = window.TrueNestUI3, UI = window.TrueNestUI, PF = window.TrueNestPlatform;
  var own = { '/admin/khoreview': true, '/admin/khoreview/labeled': true, '/admin/khostock': true, '/admin/khoage': true, '/admin/khometrics': true, '/admin/khoreview/:a/:b': true, '/admin/khoreview/:a/:b/merge': true, '/admin/khoreview/:a/:b/preview': true };
  var legacy = {}, register = App.route;
  /* To chi tiet cap da cham: Mở cặp để chấm lại / Gỡ gộp (API.adminKhoUnmerge sau PF.confirm trong factory nguon). */
  /* Bang route de pages-admin3.js chuyen /admin/:group sang day (cung 2 doan duong dan). */
  var KHO = window.TrueNestV3Kho = window.TrueNestV3Kho || {};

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

  KHO['/admin/khoreview'] = function (ctx) { return mount('/admin/khoreview', 'Chấm cặp kho', 'v3-adm-list', ctx); };
  App.route('/admin/khoreview', 'Chấm cặp kho', KHO['/admin/khoreview']);
  KHO['/admin/khoreview/labeled'] = function (ctx) { return mount('/admin/khoreview/labeled', 'Đã chấm gần đây', 'v3-adm-labeled', ctx); };
  App.route('/admin/khoreview/labeled', 'Đã chấm gần đây', KHO['/admin/khoreview/labeled']);
  KHO['/admin/khostock'] = function (ctx) { return mount('/admin/khostock', 'Tình hình kho', 'v3-adm-stock', ctx); };
  App.route('/admin/khostock', 'Tình hình kho', KHO['/admin/khostock']);
  KHO['/admin/khoage'] = function (ctx) { return mount('/admin/khoage', 'Tin cũ đang hỏi lại', 'v3-adm-age', ctx); };
  App.route('/admin/khoage', 'Tin cũ đang hỏi lại', KHO['/admin/khoage']);
  KHO['/admin/khometrics'] = function (ctx) { return mount('/admin/khometrics', 'Số liệu kho', 'v3-adm-metrics', ctx); };
  App.route('/admin/khometrics', 'Số liệu kho', KHO['/admin/khometrics']);
  KHO['/admin/khoreview/:a/:b'] = function (ctx) { return mount('/admin/khoreview/:a/:b', 'Chấm cặp kho', 'v3-adm-pair', ctx); };
  App.route('/admin/khoreview/:a/:b', 'Chấm cặp kho', KHO['/admin/khoreview/:a/:b']);
  KHO['/admin/khoreview/:a/:b/merge'] = function (ctx) { return mount('/admin/khoreview/:a/:b/merge', 'Tin gộp: các trường', 'v3-adm-merge', ctx); };
  App.route('/admin/khoreview/:a/:b/merge', 'Tin gộp: các trường', KHO['/admin/khoreview/:a/:b/merge']);
  KHO['/admin/khoreview/:a/:b/preview'] = function (ctx) { return mount('/admin/khoreview/:a/:b/preview', 'Xem trước tin gộp', 'v3-adm-preview', ctx); };
  App.route('/admin/khoreview/:a/:b/preview', 'Xem trước tin gộp', KHO['/admin/khoreview/:a/:b/preview']);
  /* Factory v2 dang ky sau tep nay: giu lai de lam nguon nghiep vu, route v3 (dang ky truoc) thang khi khop. */
  App.route = function (pattern, title, factory) { if (own[pattern]) legacy[pattern] = factory; return register.call(App, pattern, title, factory); };
})();
