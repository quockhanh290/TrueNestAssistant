/* TrueNest v3 - khung chung cho mini app KHACH THUE (mau ui/mock-v3-renter-2026-11-28, Khanh duyet 28/11).
 * Chi dung cac lop da co: TrueNestUI (esc, ICON), TrueNestPlatform (close, haptic). Khong goi mang, khong doc bien nen tang (chi lop boc nen tang lam viec do).
 * Bo mau: khach KHONG chon (Khanh 28/11) -> khong dat data-palette, tokens.css mac dinh cl; sang/toi do platform.js dat. */
(function (root) {
  'use strict';
  var UI = root.TrueNestUI, PF = root.TrueNestPlatform;

  function esc(s) { return UI.esc(s); }
  /** Bieu tuong net don sac cua ui2.js, kich thuoc theo lop r3-ic. */
  function ic(name, cls, size) {
    var make = UI.ICON[name] || UI.ICON.chevron;
    return make(size || 22, ' class="r3-ic' + (cls ? ' ' + cls : '') + '"');
  }
  var CHEV = function () { return ic('chevron', 'r3-chev', 18); };
  /** Mau nhan avatar theo chu cai dau (bo 6 mau nhan, khong mau khac). */
  var ACC = ['blue', 'purple', 'teal', 'orange', 'green'];
  function accent(text) {
    var s = String(text || ''), n = 0;
    for (var i = 0; i < s.length; i += 1) n = (n * 31 + s.charCodeAt(i)) % 997;
    return ACC[n % ACC.length];
  }
  function initial(text) { return String(text || '?').trim().charAt(0).toUpperCase() || '?'; }
  function avatar(name, big) {
    return '<span class="r3-av r3-av--' + accent(name) + (big ? ' r3-av--l' : '') + '" aria-hidden="true">' + esc(initial(name)) + '</span>';
  }
  /** Dong dieu huong: icon + tieu de/phu + gia tri/huy hieu + ›. opts: {icon, title, sub, value, badge, go, attrs, disabled, info} */
  function navRow(o) {
    var go = !o.disabled && !o.info && o.go;
    var tag = go || o.button ? 'button type="button"' : 'div';
    var end = go || o.button ? 'button' : 'div';
    return '<' + tag + ' class="r3-row' + (o.info ? ' r3-row--info' : '') + (o.danger ? ' r3-danger' : '') + '"' +
      (go ? ' data-go="' + esc(o.go) + '"' : '') + (o.disabled ? ' data-disabled' : '') + (o.attrs ? ' ' + o.attrs : '') + '>' +
      (o.icon ? ic(o.icon, 'r3-row__ic') : '') + '<span class="r3-row__b"><span class="r3-row__t">' + esc(o.title) + '</span>' +
      (o.sub ? '<span class="r3-row__s">' + esc(o.sub) + '</span>' : '') + '</span>' +
      ((o.value || o.badge || go) ? '<span class="r3-row__v">' + (o.badge ? '<span class="r3-bd"' + (o.badgeAttrs ? ' ' + o.badgeAttrs : '') + '>' + esc(o.badge) + '</span>' : '') +
        (o.value ? '<span data-row-value>' + esc(o.value) + '</span>' : '') + (go ? CHEV() : '') + '</span>' : '') + '</' + end + '>';
  }
  /** Bon trang thai (CLAUDE.md B13): loading | empty | error | expired. opts: {title, body, action, actionKind:'retry'|'open'} */
  function state(kind, o) {
    o = o || {};
    if (kind === 'loading') {
      return '<div data-state-block data-q="main" role="status" aria-busy="true"><span class="r3-sk" data-skeleton></span>' +
        '<span class="r3-sk" data-skeleton></span><span class="r3-sk r3-sk--s" data-skeleton></span></div>';
    }
    var icon = { empty: 'home', error: 'wifi', expired: 'lock', closed: 'lock' }[kind] || 'home';
    var attr = o.actionKind === 'retry' ? 'data-retry' : 'data-open-bot';
    return '<section class="r3-state" data-state-block data-q="main" role="status"><span class="r3-state__i">' + ic(icon, 'r3-ic--l', 32) + '</span>' +
      (o.title ? '<h2>' + esc(o.title) + '</h2>' : '') + (o.body ? '<p>' + esc(o.body) + '</p>' : '') +
      (o.action ? '<button type="button" class="r3-btn" ' + attr + '>' + esc(o.action) + '</button>' : '') + '</section>';
  }
  /** Gan Thu lai / Mo bot cho khoi trang thai vua ve. */
  function bindState(el, retry) {
    var again = el.querySelector('[data-retry]'); if (again && retry) again.addEventListener('click', retry);
    el.querySelectorAll('[data-open-bot]').forEach(function (b) { b.addEventListener('click', function () { PF.close(); }); });
  }
  /** Khung trang: thanh tieu de (khung chung tn-page-header, chua vung an toan cua Telegram) + <main class="r3" data-renter data-r3>.
   *  Router chen thanh tieu de truoc khi trang ve, nhung trang ve lai ca ctx.el nen tu dat tieu de that o day. */
  function page(attrs, body, title) {
    return (title ? UI.pageHeader(title) : '') + '<main class="r3" data-renter data-r3 ' + (attrs || '') + '>' + body + '</main>';
  }
  function sech(title, small) {
    return '<div class="r3-sech"><span>' + esc(title) + '</span>' + (small ? '<small>' + esc(small) + '</small>' : '') + '</div>';
  }
  /** Thay {ten} trong chu may chu. */
  function fill(text, slots) {
    var s = String(text || ''), h = slots && typeof slots.home === 'string' ? slots.home : ''; if (/^căn(\s|$)/i.test(h)) { slots = Object.assign({}, slots, { home: h }); s = s.replace(/Căn \{home\}/g, h.charAt(0).toUpperCase() + h.slice(1)).replace(/căn \{home\}/g, h.charAt(0).toLowerCase() + h.slice(1)); } return s.replace(/\{([^}]+)\}/g, function (_, k) { return slots && slots[k] != null ? String(slots[k]) : ''; });
  }

  /* SPONSOR2: tick box / switch «Nhan can tai tro» (form /request/:id va /me/privacy). Hai trang tu ve o chon; ham nay gan
   * su kien: doi o chon thi ghi ngay qua API (cung dong renter_consent voi bot), loi thi tra o ve gia tri cu. Dung chung mot noi. */
  function bindSponsored(el, onError) {
    var input = el.querySelector('[data-sponsored-switch]');
    if (!input || input.hasAttribute('data-bound')) return;
    input.setAttribute('data-bound', '');
    input.addEventListener('change', function () {
      var want = !!input.checked;
      input.disabled = true; root.TrueNestPlatform.haptic.select();
      root.TrueNestAPI.renterSponsored(want).then(function (result) {
        input.disabled = false; input.checked = !!(result && result.on);
      }, function (error) {
        input.disabled = false; input.checked = !want; root.TrueNestPlatform.haptic.error();
        if (onError) onError(error);
      });
    });
    var link = el.querySelector('[data-sponsored-what]'), body = el.querySelector('[data-sponsored-what-body]');
    if (link && body) link.addEventListener('click', function () { body.hidden = !body.hidden; link.setAttribute('aria-expanded', String(!body.hidden)); });
  }
  root.TrueNestR3 = { bindSponsored: bindSponsored, esc: esc, ic: ic, chev: CHEV, avatar: avatar, accent: accent, initial: initial, navRow: navRow,
    state: state, bindState: bindState, page: page, sech: sech, fill: fill };
})(window);
