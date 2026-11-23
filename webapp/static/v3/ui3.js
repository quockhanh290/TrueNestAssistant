/* TrueNest v3: ham dung chung cua cac trang v3 (khong goi mang, khong cham DOM ngoai chuoi HTML).
 * Boc TrueNestUI de moi lien ket co href dung duong dan v3 (qua TrueNestPlatform.href); router van di theo data-go.
 * Khong gan lai bat ky ham nao cua TrueNestUI / TrueNestAPI / TrueNestPlatform. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, PF = window.TrueNestPlatform, esc = UI.esc;

  function unesc(s) { return String(s).replace(/&quot;/g, '"').replace(/&#39;/g, "'").replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&amp;/g, '&'); }
  function href(path) { return esc(PF.href(path)); }
  /* Doi href cua moi the co data-go sang duong dan v3 (href cu do TrueNestUI dung san). */
  function fix(html) {
    return String(html).replace(/href="[^"]*"( data-go="([^"]*)")/g, function (m, attr, go) { return 'href="' + href(unesc(go)) + '"' + attr; });
  }
  function row(o) { return fix(UI.row(o)); }
  function navRow(o) { return fix(UI.navRow(o)); }
  function rows(list) { return UI.rows(list); }
  function secLink(path, label) { return '<a href="' + href(path) + '" data-go="' + esc(path) + '">' + esc(label) + ' ›</a>'; }
  /* O so lieu lon: icon + nhan, so lon (Space Grotesk), dong phu. */
  /* Duong xu huong nho: series la mang so (7 diem); phang khi moi diem bang nhau. Mau qua token (currentColor). */
  function spark(series) {
    var s = (series || []).map(function (x) { var n = Number(x); return isFinite(n) ? n : 0; });
    if (!s.length) return '';
    var lo = Math.min.apply(null, s), hi = Math.max.apply(null, s), W = 100, H = 24, step = s.length > 1 ? W / (s.length - 1) : 0;
    var pts = s.map(function (v, i) {
      var y = hi === lo ? H / 2 : H - 2 - (v - lo) / (hi - lo) * (H - 4);
      return (Math.round(i * step * 10) / 10) + ',' + (Math.round(y * 10) / 10);
    }).join(' ');
    return '<svg class="v3-spark" data-spark="' + esc(s.join(',')) + '" viewBox="0 0 ' + W + ' ' + H + '" preserveAspectRatio="none" aria-hidden="true" focusable="false">' +
      '<polyline points="' + pts + '" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" vector-effect="non-scaling-stroke"></polyline></svg>';
  }
  function tile(o) {
    var inner = '<span class="v3-tile__h">' + UI.tile(o.icon, o.acc, 28, 16) + '<span>' + esc(o.label) + '</span></span>' +
      '<span class="v3-tile__n tn-num">' + esc(o.value) + '</span><span class="v3-tile__s">' + esc(o.hint || '') + '</span>' + (o.series ? spark(o.series) : '');
    return o.to ? '<a class="v3-tile" href="' + href(o.to) + '" data-go="' + esc(o.to) + '">' + inner + '</a>' : '<div class="v3-tile">' + inner + '</div>';
  }
  /* Khung trang v3: tieu de lon nhin thay duoc + tieu de cho trinh doc man hinh khong lap. */
  function page(title, inner, cls) {
    return '<div class="tn-page v3-page' + (cls ? ' ' + cls : '') + '"><h1 class="v3-h1">' + esc(title) + '</h1>' + inner + '</div>';
  }
  /* Man loi/het phien dung chung cho man chi co mot khoi du lieu. */
  function failure(e, title, hint) {
    if (e && e.status === 401) return UI.blockError(e);
    return UI.msg('alert', title, esc(hint || UI.errorText(e)), '<button type="button" class="tn-btn" data-retry>Thử lại</button>', 'alert');
  }

  window.TrueNestUI3 = { href: href, fix: fix, row: row, navRow: navRow, rows: rows, secLink: secLink, tile: tile, spark: spark, page: page, failure: failure };
})();
