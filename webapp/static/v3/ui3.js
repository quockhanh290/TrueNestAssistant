/* TrueNest v3: ham dung chung cua cac trang v3 (khong goi mang, khong cham DOM ngoai chuoi HTML).
 * Boc TrueNestUI de moi lien ket co href dung duong dan v3 (qua TrueNestPlatform.href); router van di theo data-go.
 * Khong gan lai bat ky ham nao cua TrueNestUI / TrueNestAPI / TrueNestPlatform. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, PF = window.TrueNestPlatform, esc = UI.esc;
  var T = UI.T || function (x, o) { return o ? String(x).replace(/\{(\w+)\}/g, function (m, k) { return k in o ? String(o[k]) : m; }) : String(x); }, TK = UI.TK || function (x) { return x; };   /* BROKER-EN nhóm 5: hộp chọn ngày/giờ */
  var EN = !!(UI.lang && UI.lang() === 'en');
  var DOW_EN = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'], MON_EN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var MONTH_FULL_EN = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];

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
    return UI.msg('alert', title, esc(hint || UI.errorText(e)), '<button type="button" class="tn-btn" data-retry>' + esc(UI.T('Thử lại')) + '</button>', 'alert');
  }

  /* ---------------------------------------------------------------- Bo chon ngay/gio tu ve
   * Dac ta: docs/design/v3-picker-spec-2026-11-23.md. Mot thanh phan dung chung cho moi o ngay/gio v3.
   * Diem vao van la nativeDateTime(root): input giu name/id/min/max/value (YYYY-MM-DD, HH:MM) va su kien input/change;
   * input doi thanh type=text readonly inputmode=none (loai goc o data-pk-type), cham o .v3-dtp mo bottom sheet .v3-pk. */
  var DOW_VI = ['CN', 'Thứ 2', 'Thứ 3', 'Thứ 4', 'Thứ 5', 'Thứ 6', 'Thứ 7'];
  var openPk = null;

  function pad2(n) { return (n < 10 ? '0' : '') + n; }
  function parseDay(s) {
    var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(s || '')); if (!m) return null;
    var y = Number(m[1]), mo = Number(m[2]), d = Number(m[3]), t = new Date(Date.UTC(y, mo - 1, d));
    return (t.getUTCFullYear() === y && t.getUTCMonth() === mo - 1 && t.getUTCDate() === d) ? { y: y, m: mo, d: d } : null;
  }
  function isoDay(y, m, d) { return y + '-' + pad2(m) + '-' + pad2(d); }
  function daysIn(y, m) { return new Date(Date.UTC(y, m, 0)).getUTCDate(); }
  function dayLabel(s) {
    var p = parseDay(s); if (!p) return '';
    var wd = new Date(Date.UTC(p.y, p.m - 1, p.d)).getUTCDay();
    if (EN) return DOW_EN[wd] + ', ' + p.d + ' ' + MON_EN[p.m - 1];   /* «Tue, 8 Dec» */
    return DOW_VI[wd] + ', ' + pad2(p.d) + '/' + pad2(p.m);
  }
  /* Cong n nam vao YYYY-MM-DD (29/02 ve 28/02 neu nam dich khong nhuan). Dung de truyen max cho o ngay. */
  function addYears(s, n) {
    var p = parseDay(s); if (!p) return '';
    var y = p.y + n; return isoDay(y, p.m, Math.min(p.d, daysIn(y, p.m)));
  }

  function openPicker(input, wrap, type) {
    if (openPk) return;
    var doc = window.document, App = window.TrueNestApp;
    var minAttr = input.getAttribute('min'), maxAttr = input.getAttribute('max');
    var min = parseDay(minAttr) ? minAttr : '', max = parseDay(maxAttr) ? maxAttr : '';
    var root = doc.createElement('div'), sheet, scrim;
    root.className = 'v3-pk v3-pk--' + type; root.setAttribute('data-pk', type);
    root.setAttribute('role', 'dialog'); root.setAttribute('aria-modal', 'true'); root.setAttribute('aria-label', type === 'date' ? T('Chọn ngày') : T('Chọn giờ'));
    root.innerHTML = '<div class="v3-pk__scrim"></div><div class="v3-pk__sheet"></div>';
    scrim = root.firstChild; sheet = root.lastChild;

    function close() {
      if (!root.parentNode) return;
      doc.removeEventListener('keydown', onKey); window.removeEventListener('popstate', close);
      root.parentNode.removeChild(root); wrap.classList.remove('is-open'); openPk = null;
      if (App && App.refreshChrome) App.refreshChrome();
    }
    function onKey(e) { if (e.key === 'Escape') close(); }
    function commit(v) {
      if (!v) return;
      input.value = v;
      input.dispatchEvent(new window.Event('input', { bubbles: true }));
      input.dispatchEvent(new window.Event('change', { bubbles: true }));
      PF.haptic.tap(); close();
    }

    var okBtn = function () { return sheet.querySelector('[data-pk-ok]'); };
    var api = type === 'date' ? dateSheet() : timeSheet();

    function dateSheet() {
      var todayKey = UI.dayKey(Date.now() / 1000);
      function inRange(s) { return (!min || s >= min) && (!max || s <= max); }
      var value = input.value || '', sel = '';
      if (parseDay(value) && inRange(value)) sel = value; else if (!value && inRange(todayKey)) sel = todayKey;   // o trong: chon san hom nay (nhap), huy thi khong ghi gi
      var base = sel || (min && todayKey < min ? min : (max && todayKey > max ? max : todayKey)), p0 = parseDay(base), vm = { y: p0.y, m: p0.m };
      function hint() {
        if (min && max) return min === todayKey && max !== todayKey ? T('Không chọn được ngày đã qua.') : T('Chọn trong khoảng cho phép.');
        if (min) return min === todayKey ? T('Không chọn được ngày đã qua.') : T('Chỉ chọn từ {day} trở đi.', { day: dayLabel(min) });
        if (max) return max === todayKey ? T('Không chọn được ngày sau hôm nay.') : T('Chỉ chọn đến {day}.', { day: dayLabel(max) });
        return '';
      }
      function paint() {
        var first = isoDay(vm.y, vm.m, 1), n = daysIn(vm.y, vm.m), last = isoDay(vm.y, vm.m, n);
        var lead = (new Date(Date.UTC(vm.y, vm.m - 1, 1)).getUTCDay() + 6) % 7, cells = '', i;
        for (i = 0; i < lead; i++) cells += '<span class="v3-pk__e"></span>';
        for (i = 1; i <= n; i++) {
          var iso = isoDay(vm.y, vm.m, i), off = !inRange(iso);
          cells += '<button type="button" class="v3-pk__d" data-pk-day="' + iso + '" aria-pressed="' + (iso === sel ? 'true' : 'false') + '" aria-label="' + esc(dayLabel(iso)) + '"' +
            (iso === todayKey ? ' data-pk-today' : '') + (off ? ' disabled aria-disabled="true"' : '') + '>' + i + '</button>';
        }
        var h = hint(), canToday = inRange(todayKey);
        sheet.innerHTML = '<div class="v3-pk__top"><span class="v3-pk__grab"></span><button type="button" class="v3-pk__x" data-pk-close aria-label="' + esc(T('Đóng')) + '">' + UI.ICON.close(18) + '</button></div>' +
          '<div class="v3-pk__hd"><button type="button" class="v3-pk__nav v3-pk__nav--prev" data-pk-prev aria-label="' + esc(T('Tháng trước')) + '"' + (min && first <= min ? ' disabled' : '') + '>' + UI.ICON.chevron(18) + '</button>' +
          '<h2 class="v3-pk__ttl" data-pk-month="' + vm.y + '-' + pad2(vm.m) + '">' + (EN ? MONTH_FULL_EN[vm.m - 1] + ' ' + vm.y : 'Tháng ' + vm.m + '/' + vm.y) + '</h2>' +
          '<button type="button" class="v3-pk__nav" data-pk-next aria-label="' + esc(T('Tháng sau')) + '"' + (max && last >= max ? ' disabled' : '') + '>' + UI.ICON.chevron(18) + '</button></div>' +
          '<div class="v3-pk__dow" aria-hidden="true">' + TK('T2 T3 T4 T5 T6 T7 CN', 'T2 T3 T4 T5 T6 T7 CN|full').split(' ').map(function (w) { return '<span>' + esc(w) + '</span>'; }).join('') + '</div>' +
          '<div class="v3-pk__grid">' + cells + '</div>' + (h ? '<p class="v3-pk__hint">' + esc(h) + '</p>' : '') +
          '<div class="v3-pk__ft">' + (canToday ? '<button type="button" class="v3-pk__btn" data-pk-today-btn>' + esc(T('Hôm nay')) + '</button>' : '') +
          '<button type="button" class="v3-pk__btn v3-pk__btn--ok" data-pk-ok' + (sel ? '' : ' disabled') + '>' + esc(sel ? T('Chọn {day}', { day: dayLabel(sel) }) : T('Chọn ngày')) + '</button></div>';
      }
      function pick(iso) {
        sel = iso; PF.haptic.select();
        Array.prototype.forEach.call(sheet.querySelectorAll('[data-pk-day]'), function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-pk-day') === sel ? 'true' : 'false'); });
        var ok = okBtn(); ok.disabled = false; ok.textContent = T('Chọn {day}', { day: dayLabel(sel) });
      }
      function move(delta) {
        var idx = vm.y * 12 + vm.m - 1 + delta; vm = { y: Math.floor(idx / 12), m: idx % 12 + 1 };
        PF.haptic.select(); paint();
      }
      paint();
      return {
        click: function (t) {
          var d = t.closest('[data-pk-day]');
          if (d) { if (!d.disabled) pick(d.getAttribute('data-pk-day')); return true; }
          if (t.closest('[data-pk-prev]')) { move(-1); return true; }
          if (t.closest('[data-pk-next]')) { move(1); return true; }
          if (t.closest('[data-pk-today-btn]')) { var p = parseDay(todayKey); vm = { y: p.y, m: p.m }; sel = todayKey; PF.haptic.select(); paint(); return true; }
          if (t.closest('[data-pk-ok]')) { commit(sel); return true; }
          return false;
        }
      };
    }

    function timeSheet() {
      var H = 44, m = /^(\d{2}):(\d{2})/.exec(input.value || ''), hh = m && Number(m[1]) < 24 && Number(m[2]) < 60 ? m[1] : '09', mm = m && Number(m[1]) < 24 && Number(m[2]) < 60 ? m[2] : '00';
      var hours = [], mins = [], i, lockUntil = 0;
      for (i = 0; i < 24; i++) hours.push(pad2(i));
      for (i = 0; i < 60; i += 5) mins.push(pad2(i));
      if (mins.indexOf(mm) < 0) { mins.push(mm); mins.sort(); }   // gia tri co san khong chia het 5 phut van hien
      function col(kind, list, cur) {
        return '<div class="v3-pk__col" data-pk-col="' + kind + '">' + list.map(function (v) {
          return '<button type="button" class="v3-pk__it" data-pk-' + kind + '="' + v + '" aria-pressed="' + (v === cur ? 'true' : 'false') + '">' + v + '</button>';
        }).join('') + '</div>';
      }
      sheet.innerHTML = '<div class="v3-pk__top"><span class="v3-pk__grab"></span></div><div class="v3-pk__hd"><h2 class="v3-pk__ttl">' + esc(T('Chọn giờ')) + '</h2><span class="v3-pk__tz">' + esc(T('giờ Việt Nam')) + '</span></div>' +
        '<div class="v3-pk__lbl" aria-hidden="true"><span>' + esc(TK('Giờ', 'Giờ|col')) + '</span><span>' + esc(T('Phút')) + '</span></div>' +
        '<div class="v3-pk__cols"><span class="v3-pk__band" aria-hidden="true"></span>' + col('hour', hours, hh) + col('min', mins, mm) + '</div>' +
        '<div class="v3-pk__ft"><button type="button" class="v3-pk__btn" data-pk-close>' + esc(T('Đóng')) + '</button><button type="button" class="v3-pk__btn v3-pk__btn--ok" data-pk-ok></button></div>';
      var cols = { hour: sheet.querySelector('[data-pk-col="hour"]'), min: sheet.querySelector('[data-pk-col="min"]') };
      function label() { okBtn().textContent = T('Chọn {time}', { time: hh + ':' + mm }); }
      function mark(kind) {
        var cur = kind === 'hour' ? hh : mm;
        Array.prototype.forEach.call(cols[kind].children, function (b) { b.setAttribute('aria-pressed', b.getAttribute('data-pk-' + kind) === cur ? 'true' : 'false'); });
      }
      function set(kind, v) {
        if ((kind === 'hour' ? hh : mm) === v) return;
        if (kind === 'hour') hh = v; else mm = v;
        PF.haptic.select(); mark(kind); label();
      }
      function snapTo(kind, v) {
        var idx = Array.prototype.indexOf.call(cols[kind].children, cols[kind].querySelector('[data-pk-' + kind + '="' + v + '"]'));
        lockUntil = Date.now() + 250; cols[kind].scrollTop = Math.max(0, idx) * H;
      }
      ['hour', 'min'].forEach(function (kind) {
        cols[kind].addEventListener('scroll', function () {
          if (Date.now() < lockUntil) return;
          var kids = cols[kind].children, idx = Math.max(0, Math.min(kids.length - 1, Math.round(cols[kind].scrollTop / H)));
          set(kind, kids[idx].getAttribute('data-pk-' + kind));
        }, { passive: true });
      });
      label();
      return {
        mounted: function () { snapTo('hour', hh); snapTo('min', mm); },
        click: function (t) {
          var h = t.closest('[data-pk-hour]'), mi = t.closest('[data-pk-min]');
          if (h) { set('hour', h.getAttribute('data-pk-hour')); snapTo('hour', hh); return true; }
          if (mi) { set('min', mi.getAttribute('data-pk-min')); snapTo('min', mm); return true; }
          if (t.closest('[data-pk-ok]')) { commit(hh + ':' + mm); return true; }
          return false;
        }
      };
    }

    root.addEventListener('click', function (e) {
      var t = e.target; if (!t || !t.closest) return;
      if (t === scrim || t.closest('[data-pk-close]')) { close(); return; }
      api.click(t);
    });
    doc.addEventListener('keydown', onKey); window.addEventListener('popstate', close);
    doc.body.appendChild(root); wrap.classList.add('is-open'); openPk = { close: close };
    if (api.mounted) api.mounted();
    PF.setBack(close);   // BackButton dong sheet truoc; dong xong App.refreshChrome tra lai trang thai cua trang
  }

  function nativeDateTime(root) {
    if (!root || !root.querySelectorAll) return;
    Array.prototype.forEach.call(root.querySelectorAll('input[type="date"],input[type="time"],input[data-pk-type]'), function (input) {
      var type = input.getAttribute('data-pk-type') || input.getAttribute('type'), wrap = input.parentNode;
      if (!wrap || !wrap.classList || !wrap.classList.contains('v3-dtp')) {
        wrap = window.document.createElement('div');
        wrap.className = 'v3-dtp v3-dtp--' + type;
        input.parentNode.insertBefore(wrap, input);
        wrap.innerHTML = '<span class="v3-dtp__icon" aria-hidden="true">' + UI.ICON[type === 'date' ? 'calendar' : 'clock'](18) + '</span>' +
          '<span class="v3-dtp__value" aria-hidden="true"></span><span class="v3-dtp__chev" aria-hidden="true">' + UI.ICON.chevron(16) + '</span>';
        wrap.appendChild(input);
      }
      if (!input.getAttribute('data-pk-type')) {
        input.setAttribute('data-pk-type', type);
        input.setAttribute('type', 'text'); input.readOnly = true; input.setAttribute('readonly', ''); input.setAttribute('inputmode', 'none');
        input.setAttribute('tabindex', '-1'); input.setAttribute('autocomplete', 'off');
      }
      if (!wrap.hasAttribute('data-pk-bound')) {
        wrap.setAttribute('data-pk-bound', '1'); wrap.setAttribute('role', 'button'); wrap.setAttribute('tabindex', '0');
        wrap.addEventListener('click', function (ev) { ev.preventDefault(); if (!input.disabled) openPicker(input, wrap, type); });
        wrap.addEventListener('keydown', function (ev) { if (ev.key === 'Enter' || ev.key === ' ') { ev.preventDefault(); if (!input.disabled) openPicker(input, wrap, type); } });
        input.addEventListener('input', update);
        input.addEventListener('change', update);
      }
      function update() {
        var value = input.value || '', shown = '', m;
        if (type === 'date' && parseDay(value)) shown = dayLabel(value);
        else if (type === 'time' && (m = /^(\d{2}):(\d{2})/.exec(value))) shown = m[1] + ':' + m[2];
        var out = wrap.querySelector('.v3-dtp__value');
        if (out) { out.textContent = shown || input.getAttribute('data-ph') || (type === 'date' ? T('Chọn ngày') : T('Chọn giờ')); out.classList.toggle('is-empty', !shown); }
        input.classList.toggle('is-empty', !value);
      }
      update();
    });
  }

  /* N3: dong khach dung chung (danh sach khach, khach hop voi can, chon khach de gui). Co o.to thi la the <a> chạm cả dòng; khong thi la nut (man chon khach). */
  function clientRow(o) {
    var inner = UI.avatar(o.name || UI.T('Khách'), 44) + '<span class="v3-cl__b"><span class="v3-cl__l1"><span class="v3-cl__t">' + esc(o.name || UI.T('Khách')) + '</span></span>' +
      (o.l2h ? '<span class="v3-cl__l2">' + o.l2h + '</span>' : o.l2 ? '<span class="v3-cl__l2">' + esc(o.l2) + '</span>' : '') + (o.l3 ? '<span class="v3-cl__l3">' + o.l3 + '</span>' : '') + '</span>' +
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
      '<span class="tn-row__lb">' + esc(UI.T('Hiện cả căn cũ')) + '<span class="tn-row__sub">' + esc(n ? UI.TN('{n} căn quá 60 ngày chưa xác nhận', n) : UI.T('Căn quá 60 ngày chưa xác nhận')) + '</span></span>' +
      '<button type="button" class="switch" role="switch" aria-label="' + esc(UI.T('Hiện cả căn cũ')) + '" aria-checked="' + (on ? 'true' : 'false') + '"><i></i></button></div></div>';
  }

  /* BWFIX3 (Khanh 28/11, phương án B): dòng đầu của một căn ở danh sách căn / Căn hợp / chia sẻ / đầu chi tiết =
     tên tòa (building_name máy chủ trả) nếu căn có tòa, không thì tên đường. Một hàm cho mọi màn, không luật riêng.
     place: chỗ thay cho tên đường khi màn đã ghi địa chỉ đầy đủ hơn (đầu chi tiết: "đường, phường, quận"). */
  function listingHead(l, place) {
    l = l || {};
    return UI.cleanLabel(String(l.building_name || '').trim()) || UI.cleanLabel(String(place || '').trim())
      || UI.cleanLabel(String(l.street || '').trim());
  }

  /* SOFTREQ (30/11): khối «Khách cần thêm» của một căn. Chữ, nhãn và đáp án đều do máy chủ trả (b), giao diện không tự đặt luật.
     Bỏ trống vẫn gửi được: khối không chặn nút gửi. */
  function softreqBlock(listingId, name, b) {
    if (!b || !b.keys || !b.keys.length) return '';
    var ch = b.choices || {};
    return '<div class="v3-sr" data-softreq="' + esc(listingId) + '" role="group" aria-label="' + esc(UI.sv(b.title)) + '">' +
      '<div class="v3-sr__h"><b>' + esc(UI.sv(b.title)) + '</b>' + (name ? '<span>' + esc(name) + '</span>' : '') + '</div><p class="v3-sr__s">' + esc(UI.sv(b.sub)) + '</p>' +
      b.keys.map(function (k) {
        return '<div class="v3-sr__r" data-sr-key="' + esc(k.key) + '"><span class="v3-sr__l">' + esc(UI.T(k.label)) + '</span><span class="v3-sr__c">' +
          ['y', 'n', 'u'].map(function (a) { return '<button type="button" class="tn-chip' + (k.answer === a ? ' is-on' : '') + '" data-sr-ans="' + a + '" aria-pressed="' + (k.answer === a ? 'true' : 'false') + '">' + esc(UI.T(ch[a] || a)) + '</button>'; }).join('') + '</span></div>';
      }).join('') + '</div>';
  }
  /* Chạm một đáp án = lưu ngay qua API (POST /api/listing/<id>/softreq). Lỗi thì trả nút về như cũ. onSet(listingId, key, answer) cho trang cập nhật bản sao trong bộ nhớ. */
  function bindSoftreq(root, onSet) {
    root.addEventListener('click', function (e) {
      var btn = e.target.closest ? e.target.closest('[data-sr-ans]') : null;
      if (!btn || !root.contains(btn)) return;
      var box = btn.closest('[data-softreq]'), row = btn.closest('[data-sr-key]');
      if (!box || !row) return;
      var lid = box.getAttribute('data-softreq'), key = row.getAttribute('data-sr-key'), ans = btn.getAttribute('data-sr-ans');
      var prev = row.querySelector('[data-sr-ans].is-on'), prevAns = prev ? prev.getAttribute('data-sr-ans') : null;
      if (prevAns === ans) return;
      function paint(a) {
        Array.prototype.forEach.call(row.querySelectorAll('[data-sr-ans]'), function (b) {
          var on = b.getAttribute('data-sr-ans') === a;
          b.classList.toggle('is-on', on); b.setAttribute('aria-pressed', on ? 'true' : 'false');
        });
      }
      var PFm = window.TrueNestPlatform; if (PFm && PFm.haptic) PFm.haptic.select();
      paint(ans);
      var data = {}; data[key] = ans;
      window.TrueNestAPI.setSoftreq(lid, data).then(function () { if (onSet) onSet(lid, key, ans); }, function (er) { paint(prevAns); UI.toast(UI.errorText(er)); });
    });
  }

  /** COPYLINK2 07/12: thiết bị không cho chép -> ô chỉ đọc chứa nguyên chữ để môi giới nhấn giữ chép tay (khuôn sheet «Link của căn» COPYLINK). */
  function copySheet(title, text) {
    var UI = window.TrueNestUI;
    return UI.sheet(title, function (box) {
      box.innerHTML = '<textarea class="tn-input tn-input--link" readonly rows="2" data-copy-link-url>' + UI.esc(text) + '</textarea><p class="tn-hint">' + UI.esc(UI.T('Nhấn giữ để sao chép')) + '</p>';
      var input = box.querySelector('[data-copy-link-url]');
      input.addEventListener('focus', function () { input.select(); }); input.style.height = 'auto'; input.style.height = input.scrollHeight + 'px'; input.focus(); input.select();
    });
  }

  /** COPYLANG 07/12: hàng chọn ngôn ngữ trang khách dùng chung (Gửi không chọn khách, Sao chép link căn); nhớ lựa chọn cuối ở khoá tn3.sendLang. */
  var SEND_LANGS = { vi: 'Tiếng Việt', en: 'English', ko: '한국어', zh: '中文', ru: 'Русский' }, SEND_LANG_KEY = 'tn3.sendLang';
  function savedSendLang() { var v = window.TrueNestPlatform.prefGet(SEND_LANG_KEY); return SEND_LANGS[v] ? v : 'vi'; }
  function langChips(selected) {
    var esc = window.TrueNestUI.esc;
    return Object.keys(SEND_LANGS).map(function (x) {
      return '<button type="button" class="tn-chip' + (x === selected ? ' is-on' : '') + '" data-lang="' + x + '" aria-pressed="' + (x === selected ? 'true' : 'false') + '">' + esc(SEND_LANGS[x]) + '</button>';
    }).join('');
  }

  /** EMPTYCODE 13/12 (Khanh duyệt kiểu 1): MỘT hàm màn trống cho mọi trang danh sách môi giới. Biểu tượng có sẵn của app 30px trong vòng tròn 72px,
   * một tiêu đề, một câu, tối đa một nút. o: { kind: first|tab|filter|quiet, icon, title, text, btn: { to | attrs, label, icon, soft } }.
   * first: nút đặc (tạo mới); tab/filter: nút mềm (sang tab khác / bỏ lọc); quiet: không nút. Chữ đã qua T() ở nơi gọi. */
  function empty(o) {
    var UI = window.TrueNestUI, esc = UI.esc, kind = o.kind || 'first', b = o.btn, btn = '';
    if (b && kind !== 'quiet') {
      var cls = 'tn-btn v3-empty__btn' + (kind === 'first' && !b.soft ? '' : ' tn-btn--soft'), ic = b.icon ? UI.ICON[b.icon](16) : '';
      btn = b.to ? '<a class="' + cls + '" href="' + href(b.to) + '" data-go="' + esc(b.to) + '"' + (b.attrs ? ' ' + b.attrs : '') + '>' + ic + esc(b.label) + '</a>'
        : '<button type="button" class="' + cls + '"' + (b.attrs ? ' ' + b.attrs : '') + '>' + ic + esc(b.label) + '</button>';
    }
    return '<section class="v3-empty v3-empty--' + kind + '" role="status" data-empty="' + kind + '">' +
      (o.icon && UI.ICON[o.icon] ? '<span class="v3-empty__art" aria-hidden="true">' + UI.ICON[o.icon](30) + '</span>' : '') +
      '<h2 class="v3-empty__t">' + esc(o.title) + '</h2>' + (o.text ? '<p class="v3-empty__p">' + esc(o.text) + '</p>' : '') + btn + '</section>';
  }
  /** EMPTYCODE 13/12 (phương án B): dòng «+ …» đầu danh sách, kiểu «Nhóm mới» của Telegram. Mỗi trang danh sách đúng một lối tạo mới
   * (Quản lý khách có hai). o: { to, label, hidden, attrs }. Nhãn giống nút trong khối rỗng. Đặt trong nhóm dòng (UI.rows) ở khung đầu, trước tab/lọc. */
  function addRow(o) {
    var UI = window.TrueNestUI, esc = UI.esc;
    return '<a class="tn-row tn-row--icon v3-addrow" data-addrow href="' + href(o.to) + '" data-go="' + esc(o.to) + '"' + (o.hidden ? ' hidden' : '') + (o.attrs ? ' ' + o.attrs : '') + '>' +
      '<span class="tn-row__icon" aria-hidden="true">' + UI.ICON.plus(23) + '</span><span class="tn-row__lb">' + esc(o.label) + '</span></a>';
  }

  window.TrueNestUI3 = { sendLangs: SEND_LANGS, sendLangKey: SEND_LANG_KEY, savedSendLang: savedSendLang, langChips: langChips, copySheet: copySheet, softreqBlock: softreqBlock, bindSoftreq: bindSoftreq, listingHead: listingHead, staleToggle: staleToggle, href: href, fix: fix, row: row, navRow: navRow, rows: rows, secLink: secLink, tile: tile, spark: spark, page: page, failure: failure, nativeDateTime: nativeDateTime, addYears: addYears, clientRow: clientRow, clientSkeleton: clientSkeleton, loadError: loadError, empty: empty, addRow: addRow };
})();
