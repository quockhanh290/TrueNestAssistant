/* Landing v5: mot luong tron qua HAI dien thoai (moi gioi <-> khach), chuyen canh bang may bay giay.
   Dung lai lop Demo cua demo.js (build_v5.py mo window.TNDemo.Demo). Du lieu: window.TN_JOURNEY = {mg:{av,name,sub}, kh:{...}, steps:[...]}
   Buoc: {who:'mg'|'kh', k:'msg'|'tap'|'app'|'chat'} nhu demo.js; them {k:'fly', to}, {k:'cap', t}, {k:'notif', who, from, text}. */
(function () {
  var J = window.TN_JOURNEY, D = window.TNDemo && window.TNDemo.Demo;
  var root = document.querySelector('.jr[data-journey]');
  if (!J || !D || !root) return;
  var RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  function h(tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; }
  function wait(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }

  var bar = h('div', 'jr-bar'), chips = h('div', 'jr-who');
  var cMg = h('span', 'on', J.mg.label), cKh = h('span', '', J.kh.label);
  chips.appendChild(cMg); chips.appendChild(cKh);
  var re = h('button', 'dm-re', '↻'); re.type = 'button'; re.setAttribute('aria-label', 'Phát lại / Replay');
  bar.appendChild(chips); bar.appendChild(re);
  var cap = h('div', 'jr-cap'), stage = h('div', 'jr-stage');
  /* may bay giay ve goc 3/4 (kieu F, chu du an chon 01/12): mui ben phai; canh xa, song (mau nhan), canh gan, nep gap */
  var plane = h('div', 'jr-plane', '<svg viewBox="0 0 100 60" aria-hidden="true"><path class="w2" d="M98 28 8 4 26 30z"/><path class="w3" d="M98 28 26 31 34 50z"/><path class="w1" d="M98 28 26 30 2 48z"/><path class="w4" d="M98 28 26 30"/></svg>');
  root.appendChild(bar); root.appendChild(cap); root.appendChild(stage);
  var P = {};
  ['mg', 'kh'].forEach(function (k) {
    var el = h('div', 'dm jr-ph jr-' + k); stage.appendChild(el);
    var d = new D(el, { av: J[k].av, name: J[k].name, steps: [] });
    var sm = el.querySelector('.dm-hd small'); if (sm) sm.textContent = J[k].sub;
    var nt = h('div', 'jr-nt'); el.querySelector('.dm-phone').appendChild(nt);
    P[k] = { el: el, d: d, nt: nt };
  });
  stage.appendChild(plane);
  var NS = 'http://www.w3.org/2000/svg', trail = document.createElementNS(NS, 'svg'), shd = h('div', 'jr-shd');
  trail.setAttribute('class', 'jr-trail'); trail.setAttribute('aria-hidden', 'true'); stage.insertBefore(trail, plane); stage.insertBefore(shd, trail);
  /* Kieu F: bay xoan ra xa (nho lai, cao len) roi luon ve phia nguoi xem, to dan. Huong mui tinh tu van toc that;
     doi huong trai/phai thi lat mat may bay; qua khuc cua thi canh det lai nhu dang nghieng. Bong mo chay duoi dat, vet lien mo dan o duoi. */
  function pathF(e) { var ph = 2 * Math.PI * e, far = Math.sin(Math.PI * e);
    return { x: 115 * Math.sin(ph) * (1 - .35 * far), y: -200 * far + 22 * Math.sin(2 * ph), s: 1 - .78 * far }; }
  function poseF(e) {
    var p = pathF(e), q = pathF(Math.min(1, e + .004)), r = pathF(Math.max(0, e - .004)), dx = q.x - r.x, dy = q.y - r.y;
    var h = Math.atan2(dy, dx), r2 = Math.max(-1, Math.min(1, Math.cos(h) * 2.5));   /* bay sang trai: lat muot quanh truc than (lon vong), khong lat tuc thi */
    p.a = h * 180 / Math.PI; p.fx = 1; p.sy = Math.abs(r2) < .12 ? (r2 < 0 ? -.12 : .12) : r2;
    return p;
  }
  function place(q) {
    plane.style.translate = q.x.toFixed(1) + 'px ' + q.y.toFixed(1) + 'px'; plane.style.rotate = q.a.toFixed(1) + 'deg';
    plane.style.scale = (q.s * q.fx).toFixed(3) + ' ' + (q.s * q.sy).toFixed(3);
  }
  function comet(pts, len) {            /* vet net dut: doan cang moi cang dam, cang day; dashoffset = quang duong da di -> net khong lech o cho noi doan */
    var n = pts.length, seg = 14, html = '';
    for (var j = 1; j <= seg; j++) {
      var a = Math.floor((j - 1) * n / seg), b = Math.min(n - 1, Math.floor(j * n / seg) + 1), r = j / seg; if (b - a < 1) continue;
      html += '<path d="M' + pts.slice(a, b + 1).join('L') + '" style="stroke-dashoffset:' + (-len[a]).toFixed(1) + ';stroke-width:' + (1.6 + 1.6 * r).toFixed(2) + ';opacity:' + (.35 + .6 * r).toFixed(2) + '"/>';
    }
    trail.innerHTML = html;
  }
  function loop(my, ms) {
    return new Promise(function (done) {
      var W = stage.clientWidth, H = stage.clientHeight, G = Math.min(H * .5 - 40, 230), t0 = performance.now(), pts = [], len = [], lx, ly;
      trail.innerHTML = ''; trail.setAttribute('class', 'jr-trail on'); shd.className = 'jr-shd on';
      (function fr(now) {
        if (my !== tok) return done();
        var t = Math.min(1, (now - t0) / ms), e = t < .5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2, q = poseF(e);
        place(q);
        var X = W / 2 + q.x, Y = H / 2 + q.y; len.push(len.length ? len[len.length - 1] + Math.hypot(X - lx, Y - ly) : 0); lx = X; ly = Y;
        pts.push(X.toFixed(1) + ' ' + Y.toFixed(1)); comet(pts, len);
        shd.style.translate = q.x.toFixed(1) + 'px ' + G + 'px'; shd.style.scale = (q.s * (1 + q.y / 500)).toFixed(3);
        shd.style.opacity = (.1 + .12 * q.s).toFixed(2);
        if (t < 1) requestAnimationFrame(fr); else done();
      })(t0);
    });
  }
  /* tu the mui ten giay khop may bay: mui ten (mui huong len, dai = chieu cao may) xoay theo huong bay, thu cho dai bang than may bay,
     dich tam may ve dung cho may bay (tam san khau + vi tri tren duong bay) */
  function dart(el, q) {
    var ph = el.querySelector('.dm-phone'), r = ph.getBoundingClientRect(), s = stage.getBoundingClientRect();
    var cx = r.left + r.width / 2 - (s.left + s.width / 2), cy = r.top + r.height / 2 - (s.top + s.height / 2);
    ph.style.setProperty('--tx', (q.x - cx).toFixed(1) + 'px'); ph.style.setProperty('--ty', (q.y - cy).toFixed(1) + 'px');
    ph.style.setProperty('--r', (q.a + 90).toFixed(1) + 'deg'); ph.style.setProperty('--k', (144 * q.s / r.height).toFixed(3));
  }
  var tok = 0, cur = 'mg';

  function face(k) {
    cur = k; P.mg.el.classList.toggle('off', k !== 'mg'); P.kh.el.classList.toggle('off', k !== 'kh');
    cMg.className = k === 'mg' ? 'on' : ''; cKh.className = k === 'kh' ? 'on' : '';
  }
  function reset() {
    ['mg', 'kh'].forEach(function (k) { P[k].d.reset(); P[k].nt.className = 'jr-nt'; P[k].el.classList.remove('fold', 'unfold'); });
    plane.className = 'jr-plane'; trail.setAttribute('class', 'jr-trail'); trail.innerHTML = ''; shd.className = 'jr-shd'; shd.style.opacity = ''; cap.textContent = ''; cap.className = 'jr-cap'; face('mg');
  }
  function apply(s, anim) {           /* trang thai cua mot buoc (khong cho) */
    var p = P[s.who || cur];
    if (s.k === 'cap') { cap.textContent = s.t; cap.className = 'jr-cap on'; return; }
    if (s.k === 'notif') { p.nt.innerHTML = '<b>' + s.from + '</b>' + s.text; p.nt.className = 'jr-nt on'; return; }
    if (s.k === 'fly') { face(s.to); return; }
    if (s.k === 'chat') { p.d.tab('chat'); p.nt.className = 'jr-nt'; return; }
    p.nt.className = 'jr-nt';
    if (s.photo && s.photo.indexOf('img:') === 0) s = Object.assign({}, s, { photo: (window.TN_IMG || {})[s.photo.slice(4) + '.jpg'] || '' });
    p.d.add(s, anim);
    if (s.k === 'app') p.d.tab('app');
  }
  async function fly(to, my) {
    var from = P[cur].el;
    dart(from, poseF(0)); from.classList.add('fold');   /* gap 3 nep (1,3 s); 82% = 1,07 s mui ten da o dung tu the may bay */
    place(poseF(0));
    await wait(1060); if (my !== tok) return;
    plane.className = 'jr-plane in';            /* may bay hien ra tai cho mui ten giay, cung tu the */
    await wait(240); if (my !== tok) return;
    plane.className = 'jr-plane go';
    await loop(my, 2100); if (my !== tok) return;
    trail.setAttribute('class', 'jr-trail on off'); shd.className = 'jr-shd'; shd.style.opacity = '';   /* vet bay + bong tat khi may khach mo ra */
    P[to].d.tab('chat');   /* mo ra o man chat: buoc sau may bay luon la tin nhan */
    face(to); from.classList.remove('fold');
    var t = P[to].el; dart(t, poseF(1)); t.classList.add('unfold'); plane.className = 'jr-plane out';
    await wait(1150); t.classList.remove('unfold'); plane.className = 'jr-plane';
  }
  function play() {
    var my = ++tok, S = J.steps; reset();
    (async function () {
      await wait(500);
      for (var i = 0; i < S.length && my === tok; i++) {
        var s = S[i], who = s.who || cur;
        if (s.k === 'fly') { await fly(s.to, my); continue; }
        if (s.k === 'cap') { apply(s, true); await wait(1400); continue; }
        if (s.k === 'notif') { apply(s, true); await wait(2200); continue; }
        if (s.k === 'msg') {
          if (s.d !== 'me') {
            var L = P[who].d.list, dots = h('div', 'dm-dots dm-pop', '<i></i><i></i><i></i>');
            P[who].d.tab('chat'); L.appendChild(dots); P[who].d.scroll(true);
            await wait(700); dots.remove(); if (my !== tok) return;
          }
          P[who].d.tab('chat'); apply(s, true);
          await wait(s.hold || (700 + Math.min(String(s.text).length * 11, 1600)));
        } else if (s.k === 'tap') { await wait(350); if (my !== tok) return; apply(s, true); await wait(750); }
        else if (s.k === 'app') { await wait(200); if (my !== tok) return; apply(s, true); await wait(s.hold || 2000); }
        else { apply(s, true); await wait(400); }
      }
    })();
  }
  function showAll() { reset(); J.steps.forEach(function (s) { apply(s, false); }); }
  re.onclick = play;
  cMg.onclick = function () { tok++; face('mg'); }; cKh.onclick = function () { tok++; face('kh'); };
  if (RM) { showAll(); return; }
  reset();
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (es) { if (es[0].isIntersecting) { io.disconnect(); play(); } }, { threshold: 0.45 });
    io.observe(root);
  } else play();
})();
