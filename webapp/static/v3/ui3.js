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

  /* Native date/time picker: input that giu nguyen attribute + value de forms/API doc nhu cu;
   * lop ben ngoai chi ve icon va gia tri Viet, input trong suot phu ca o de may mo picker goc. */
  function nativeDateTime(root) {
    if (!root || !root.querySelectorAll) return;
    Array.prototype.forEach.call(root.querySelectorAll('input[type="date"],input[type="time"]'), function (input) {
      var type = input.getAttribute('type'), wrap = input.parentNode;
      if (!wrap || !wrap.classList || !wrap.classList.contains('v3-dtp')) {
        wrap = window.document.createElement('div');
        wrap.className = 'v3-dtp v3-dtp--' + type;
        input.parentNode.insertBefore(wrap, input);
        wrap.innerHTML = '<span class="v3-dtp__icon" aria-hidden="true">' + UI.ICON[type === 'date' ? 'calendar' : 'clock'](18) + '</span>' +
          '<span class="v3-dtp__value" aria-hidden="true"></span><span class="v3-dtp__chev" aria-hidden="true">' + UI.ICON.chevron(16) + '</span>';
        wrap.appendChild(input);
        input.addEventListener('input', update);
        input.addEventListener('change', update);
      }
      function update() {
        var value = input.value || '', shown = '', m;
        if (type === 'date' && (m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(value))) {
          var day = new Date(Number(m[1]), Number(m[2]) - 1, Number(m[3])).getDay();
          shown = ['CN', 'Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6', 'Thứ 7'][day] + ', ' + m[3] + '/' + m[2];
        } else if (type === 'time' && (m = /^(\d{2}):(\d{2})/.exec(value))) shown = m[1] + ':' + m[2];
        var out = wrap.querySelector('.v3-dtp__value');
        if (out) { out.textContent = shown || input.getAttribute('data-ph') || (type === 'date' ? 'Chọn ngày' : 'Chọn giờ'); out.classList.toggle('is-empty', !shown); }
        input.classList.toggle('is-empty', !value);
      }
      update();
    });
  }

  /* N3: dong khach dung chung (danh sach khach, khach hop voi can, chon khach de gui). Co o.to thi la the <a> chạm cả dòng; khong thi la nut (man chon khach). */
  function clientRow(o) {
    var inner = UI.avatar(o.name || 'Khách', 44) + '<span class="v3-cl__b"><span class="v3-cl__l1"><span class="v3-cl__t">' + esc(o.name || 'Khách') + '</span></span>' +
      (o.l2 ? '<span class="v3-cl__l2">' + esc(o.l2) + '</span>' : '') + (o.l3 ? '<span class="v3-cl__l3">' + o.l3 + '</span>' : '') + '</span>' +
      (o.side ? '<span class="v3-cl__side">' + o.side + '</span>' : '');
    if (o.to) return '<a class="v3-cl" href="' + href(o.to) + '" data-go="' + esc(o.to) + '">' + inner + '</a>';
    return '<button type="button" class="v3-cl" ' + (o.attrs || '') + '>' + inner + '</button>';
  }
  function clientSkeleton(n, gap) {
    var one = '<div class="v3-cl v3-cl--sk">' + UI.sb('44px', 44, 'border-radius:50%;flex:none') + '<span class="v3-cl__b">' + UI.sb('50%', 16) + UI.sb('78%', 12, 'margin-top:4px') + '</span></div>', out = '';
    for (var i = 0; i < (n || 4); i++) out += one;
    return UI.skWrap('<div class="tn-rows v3-grp' + (gap ? ' v3-gap' : '') + '">' + out + '</div>');
  }
  /* Tham so errorHtml cua UI.load: bon trang thai loi (mang co Thu lai, 401 khong co Thu lai, 404 co loi ve danh sach) voi lien ket v3. */
  function loadError(what, kind) {
    return function (e) { return fix(UI.errorState(e, what, kind)); };
  }

  /* QA1 Q26: "Hien ca can cu" la cong tac .switch (51x31) nhu man Thong bao, khong con o tron .tn-chk. data-stale mang gia tri SAU khi cham (nam tren dong, nut switch noi bot len). */
  function staleToggle(on, staleCount) {
    var n = Number(staleCount) || 0;
    return '<div class="tn-grp tn-stale-tg"><div class="tn-row tn-row--plain v3-stale" data-stale="' + (on ? '0' : '1') + '">' +
      '<span class="tn-row__lb">Hiện cả căn cũ<span class="tn-row__sub">' + (n ? n + ' căn quá 60 ngày chưa xác nhận' : 'Căn quá 60 ngày chưa xác nhận') + '</span></span>' +
      '<button type="button" class="switch" role="switch" aria-label="Hiện cả căn cũ" aria-checked="' + (on ? 'true' : 'false') + '"><i></i></button></div></div>';
  }

  window.TrueNestUI3 = { staleToggle: staleToggle, href: href, fix: fix, row: row, navRow: navRow, rows: rows, secLink: secLink, tile: tile, spark: spark, page: page, failure: failure, nativeDateTime: nativeDateTime, clientRow: clientRow, clientSkeleton: clientSkeleton, loadError: loadError };
})();
