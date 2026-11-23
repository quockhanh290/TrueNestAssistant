/* Bo dung chung cho mau v3 (19/11/2026). Du lieu can that tu data.js (9 can Da Nang); ten khach, gio hen, so lieu la GIA.
   Mau chi qua token (var(--b-*)); khong ma hex trong tep nay. */
(function () {
  var M = window.MOCK, L = M.listings, BASE = '../mock-renter-2026-11-08/_base/';
  var K = window.K = { S: {}, L: L };
  K.img = function (p) { return (window.IMG && window.IMG[p]) || (BASE + p); };
  K.ic = function (n, c) { return '<svg class="ic ' + (c || '') + '" aria-hidden="true"><use href="#' + n + '"/></svg>'; };
  K.fk = function (x) { return '<span class="fk">' + x + '</span>'; };
  K.m = function (n) { return (Math.round(n / 1e5) / 10).toString() + 'M ₫'; };
  K.name = function (l) { return l.street ? l.street.replace(' (mẫu)', '').replace(/\s+/g, ' ') : l.title_vi.replace(' · ' + l.district, ''); };
  K.spec = function (l) { return l.bedrooms + 'PN' + (l.area_m2 ? ' · ' + l.area_m2 + ' m²' : '') + ' · ' + l.district; };
  K.AGES = [2, 9, 14, 1, 3, 5, 7, 17, 30];
  K.ST = ['open', 'open', 'open', 'soon', 'open', 'open', 'open', 'attn', 'rented'];
  K.LAB = { open: 'Còn trống', soon: 'Sắp trống', rented: 'Đã thuê', attn: 'Cần chú ý' };
  K.CL = [
    { n: 'Chị Lan', c: 'L', col: 'av--orange', s: '2PN · Ngũ Hành Sơn · tới 18M ₫', d: 2 },
    { n: 'Anh Minh', c: 'M', col: 'av--blue', s: '1PN · Sơn Trà · tới 19M ₫', d: 4 },
    { n: 'Chị Hoa', c: 'H', col: 'av--purple', s: '2PN · Sơn Trà · tới 20M ₫', d: 5 },
    { n: 'Anh Tuấn', c: 'T', col: 'av--green', s: '1PN · Hải Châu · tới 17M ₫', d: 1 }];

  /* ---- icon bo sung (id y-*) ---- */
  (function () {
    var p = { crown: 'M3 8l4 4 5-7 5 7 4-4-2 11H5L3 8z', help: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.4-1 .9-1 1.7M12 17h.01', copy: 'M9 9h10v11H9zM5 15V4h10', camera: 'M4 8h3l2-3h6l2 3h3v11H4zM12 17a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7z', mega: 'M3 11v3l12 5V6L3 11zM15 9a3 3 0 0 1 0 6M7 14v5', tpl: 'M5 4h14v16H5zM8 9h8M8 13h8M8 17h5', swap: 'M7 7h13M16 3l4 4-4 4M17 17H4M8 13l-4 4 4 4', paint: 'M12 3a9 9 0 1 0 0 18c1.5 0 2-1 1.5-2s0-2 1.5-2h2a3 3 0 0 0 3-3 9 9 0 0 0-8-11zM7.5 11h.01M10 7.5h.01M14 7.5h.01', list: 'M4 6h16M4 12h16M4 18h16', money: 'M3 7h18v10H3zM12 14a2 2 0 1 0 0-4 2 2 0 0 0 0 4z', pin: 'M12 21s7-6.2 7-11a7 7 0 1 0-14 0c0 4.8 7 11 7 11zM12 12a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z', refresh: 'M20 12a8 8 0 1 1-2.3-5.7M20 4v5h-5', wifioff: 'M3 3l18 18M8.5 12.5a5 5 0 0 1 3.5-1M5 9a10 10 0 0 1 4-2.4M12 18h.01' };
    var h = '<svg xmlns="http://www.w3.org/2000/svg" style="display:none">';
    for (var k in p) h += '<symbol id="y-' + k + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="' + p[k] + '"/></symbol>';
    h += '</svg>';
    var d = document.createElement('div'); d.innerHTML = h; document.body.appendChild(d.firstChild);
  })();

  /* ---- khung ---- */
  K.bar = function (t, left) { return '<div class="fakebar"><i>' + (left || '') + '</i><span>' + t + '</span><span class="dots"></span></div>'; };
  K.back = '‹ Quay lại';
  /* man: {t: tieu de thanh dau, l: nut trai ('' = an), b: than, a: [[nhan,'sub'?]...] nut day} */
  K.render = function (el) {
    var f = K.S[el.getAttribute('data-screen')];
    if (!f) { el.textContent = 'thiếu màn ' + el.getAttribute('data-screen'); return; }
    var s = f();
    if (s.a && s.a.length) el.classList.add('has-bar');
    var h = K.bar(s.t || 'TrueNest', s.l == null ? K.back : s.l) + '<div class="scroll">' + s.b + '</div>';
    if (s.a && s.a.length) {
      h += '<div class="bbar">';
      s.a.forEach(function (a, i) { h += '<button class="bbtn' + (a[1] ? ' bbtn--sub' : '') + '">' + (a[2] ? K.ic(a[2]) : '') + a[0] + '</button>'; });
      h += '</div>';
    }
    el.innerHTML = h + '<span class="homeind"></span>';
  };

  /* ---- khoi dung chung ---- */
  K.hd = function (t, sub) { return '<div class="dh"><h1>' + t + '</h1>' + (sub ? '<span class="mono">' + sub + '</span>' : '') + '</div>'; };
  K.sec = function (t, r) { return '<div class="sech"><span>' + t + '</span>' + (r ? '<a>' + r + K.ic('i-chevron') + '</a>' : '') + '</div>'; };
  K.grp = function (rows) { return '<div class="grp">' + rows.join('') + '</div>'; };
  K.note = function (t, ic) { return '<p class="hint">' + (ic ? K.ic(ic) : '') + '<span>' + t + '</span></p>'; };
  K.fld = function (l, v, o) {
    o = o || {};
    var inner = o.area ? '<textarea rows="' + (o.rows || 3) + '" placeholder="' + (o.ph || '') + '">' + (v || '') + '</textarea>'
      : '<input type="text"' + (o.num ? ' inputmode="numeric"' : '') + ' value="' + (v || '') + '" placeholder="' + (o.ph || '') + '">';
    return '<label class="fld' + (o.err ? ' fld--err' : '') + '"><span class="fld__l">' + l + (o.req ? ' <b>*</b>' : '') + '</span><span class="inp' + (o.area ? ' inp--area' : '') + '">' +
      (o.pre ? '<em>' + o.pre + '</em>' : '') + inner + (o.suf ? '<em>' + o.suf + '</em>' : '') + '</span>' +
      (o.err ? '<small class="fld__e">' + K.ic('i-alert') + o.err + '</small>' : (o.hint ? '<small>' + o.hint + '</small>' : '')) + '</label>';
  };
  K.chips = function (l, items, on, multi) {
    return '<div class="fld"><span class="fld__l">' + l + '</span><div class="chips' + (multi ? ' chips--m' : ' chips--1') + '">' + items.map(function (x, i) {
      return '<button class="pill' + (on.indexOf(i) >= 0 ? ' on' : '') + '" data-tog>' + x + '</button>'; }).join('') + '</div></div>';
  };
  K.seg = function (l, items, on) {
    return '<div class="fld"><span class="fld__l">' + l + '</span><div class="seg">' + items.map(function (x, i) { return '<button class="' + (i === on ? 'on' : '') + '">' + x + '</button>'; }).join('') + '</div></div>';
  };
  K.step = function (l, v, ic) {
    return '<div class="fld fld--row"><span class="fld__l">' + (ic ? K.ic(ic) : '') + l + '</span><span class="step"><button aria-label="Giảm">−</button><b class="num">' + v + '</b><button aria-label="Tăng">+</button></span></div>';
  };
  K.swt = function (t, sub, on, icn) {
    return '<div class="rw">' + (icn ? '<span class="ri">' + K.ic(icn) + '</span>' : '') + '<span class="gr__b"><b>' + t + '</b>' + (sub ? '<small>' + sub + '</small>' : '') + '</span>' +
      '<button class="swt" role="switch" aria-checked="' + (on ? 'true' : 'false') + '" aria-label="' + t + '"><i></i></button></div>';
  };
  K.link = function (icn, t, v, sub, o) {
    o = o || {};
    return '<button class="rw">' + (icn ? '<span class="ri' + (o.acc ? ' ri--' + o.acc : '') + '">' + K.ic(icn) + '</span>' : '') + '<span class="gr__b"><b>' + t + '</b>' + (sub ? '<small>' + sub + '</small>' : '') + '</span>' +
      '<span class="rv' + (o.attn ? ' attn' : '') + '">' + (v || '') + K.ic('i-chevron') + '</span></button>';
  };
  K.rows = function (r) { return '<div class="rows">' + r.join('') + '</div>'; };
  K.avatar = function (c, col) { return '<span class="av ' + (col || '') + '">' + c + '</span>'; };
  K.badge = function (t, k) { return '<span class="bdg' + (k ? ' bdg--' + k : '') + '">' + t + '</span>'; };
  K.state = function (icn, t, sub, btn) {
    return '<div class="empty"><span class="empty__i">' + K.ic(icn) + '</span><b>' + t + '</b><p>' + sub + '</p>' + (btn ? '<button class="bbtn bbtn--in">' + btn + '</button>' : '') + '</div>';
  };
  K.photos = function (idx, add) {
    var h = '<div class="ph">';
    idx.forEach(function (i, n) { h += '<span class="ph__t"><img src="' + K.img(L[i].photos[0]) + '" alt="">' + (n === 0 ? '<em>Ảnh bìa</em>' : '') + '<button aria-label="Xoá ảnh">' + K.ic('i-x') + '</button></span>'; });
    if (add) h += '<button class="ph__t ph__add">' + K.ic('y-camera') + '<span>Thêm ảnh</span></button>';
    return h + '</div>';
  };
  /* dong can: theo kieu danh sach dang chon (data-list), lop .lr cua v3.css */
  K.lrow = function (i, o) {
    o = o || {}; var l = L[i], s = o.st || K.ST[i];
    return '<button class="lr' + (s === 'rented' ? ' is-rented' : '') + '"><span class="lr__img"><img src="' + K.img(l.photos[0]) + '" alt=""><i class="dot' + (s === 'soon' ? ' dot--soon' : s === 'rented' ? ' dot--rented' : s === 'attn' ? ' dot--attn' : '') + '" title="' + K.LAB[s] + '"></i></span>' +
      '<span class="lr__body"><span class="lr__l1">' + K.name(l) + '</span><span class="lr__l2">' + K.spec(l) + '</span><span class="lr__l3">' + (o.l3 || K.LAB[s]) + '</span></span>' +
      '<span class="lr__side"><span class="num">' + (Math.round(l.price_vnd / 1e5) / 10) + '<small>M ₫</small></span><span class="mono' + (s === 'attn' ? ' late' : '') + '">' + (o.side || K.fk(K.AGES[i] + ' ngày')) + '</span></span></button>';
  };
  K.lst = function (rows) { return '<div class="lst">' + rows.join('') + '</div>'; };
  K.crow = function (c, r2, bd, d) {
    return '<button class="gr">' + K.avatar(c.c, c.col) + '<span class="gr__b"><span class="gr__l1"><b>' + K.fk(c.n) + '</b><span class="mono">' + (d || '') + '</span></span><span class="gr__l2"><span>' + (r2 || c.s) + '</span>' + (bd ? '<span class="bd">' + bd + '</span>' : '') + '</span></span></button>';
  };

  /* ---- bo dieu khien trang: bo mau, sang/toi, kieu danh sach ---- */
  var root = document.documentElement, st = { p: 'cl', t: 'light', l: 'chat' };
  try { var sv = JSON.parse(localStorage.getItem('tn-v3-all') || '{}'); for (var k in sv) st[k] = sv[k]; } catch (e) {}
  var q = location.search; var m;
  if ((m = /[?&]p=(cl|clm|clo|clb)/.exec(q))) st.p = m[1];
  if (/theme=dark/.test(q)) st.t = 'dark'; else if (/theme=light/.test(q)) st.t = 'light';
  if ((m = /[?&]l=(chat|dense|luoi|anh)/.exec(q))) st.l = m[1];
  function apply() {
    root.setAttribute('data-palette', st.p); root.setAttribute('data-theme', st.t); root.setAttribute('data-list', st.l); root.setAttribute('data-style', 'mem');
    [['[data-p]', 'data-p', st.p], ['[data-t]', 'data-t', st.t], ['[data-l]', 'data-l', st.l], ['[data-pal]', 'data-pal', st.p], ['[data-lst]', 'data-lst', st.l]].forEach(function (x) {
      var b = document.querySelectorAll(x[0]); for (var i = 0; i < b.length; i++) { var on = b[i].getAttribute(x[1]) === x[2]; b[i].classList.toggle('on', on); b[i].setAttribute('aria-pressed', on ? 'true' : 'false'); }
    });
    try { localStorage.setItem('tn-v3-all', JSON.stringify(st)); } catch (e) {}
  }
  K.init = function () {
    var ps = document.querySelectorAll('.phone[data-screen]'); for (var i = 0; i < ps.length; i++) K.render(ps[i]);
    apply();
    document.addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b) return;
      if (b.hasAttribute('data-p') || b.hasAttribute('data-pal')) { st.p = b.getAttribute('data-p') || b.getAttribute('data-pal'); apply(); }
      else if (b.hasAttribute('data-t')) { st.t = b.getAttribute('data-t'); apply(); }
      else if (b.hasAttribute('data-l') || b.hasAttribute('data-lst')) { st.l = b.getAttribute('data-l') || b.getAttribute('data-lst'); apply(); }
      else if (b.classList.contains('swt')) b.setAttribute('aria-checked', b.getAttribute('aria-checked') === 'true' ? 'false' : 'true');
      else if (b.hasAttribute('data-tog')) { if (b.parentNode.classList.contains('chips--1')) { var s = b.parentNode.children; for (var j = 0; j < s.length; j++) s[j].classList.remove('on'); } b.classList.toggle('on'); }
      else if (b.parentNode.classList.contains('seg')) { var s2 = b.parentNode.children; for (var j2 = 0; j2 < s2.length; j2++) s2[j2].classList.remove('on'); b.classList.add('on'); }
      else if (b.parentNode.classList.contains('step')) { var n = b.parentNode.querySelector('b'); var v = parseInt(n.textContent, 10) || 0; n.textContent = Math.max(0, v + (b.textContent === '+' ? 1 : -1)); }
      else if (b.hasAttribute('data-cat')) { var c = b.getAttribute('data-cat'); var ss = document.querySelectorAll('section[data-cat]'); for (var x = 0; x < ss.length; x++) ss[x].hidden = ss[x].getAttribute('data-cat') !== c; var tb = document.querySelectorAll('[data-cat].cat'); for (var y = 0; y < tb.length; y++) tb[y].classList.toggle('on', tb[y].getAttribute('data-cat') === c); }
    });
  };
  K.state0 = st;
})();
