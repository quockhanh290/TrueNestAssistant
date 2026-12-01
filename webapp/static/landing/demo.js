/* Demo dong cho trang /gioi-thieu: mot bo chay chung, kich ban o /static/landing/demos.json.
   Tu chay khi cuon toi (IntersectionObserver), co nut phat lai va nut chuyen Bot Telegram / Mini app.
   prefers-reduced-motion: hien trang thai cuoi, khong chay animation. Khong thu vien ngoai. */
(function () {
  var RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  function esc(t) { return String(t).replace(/&/g, '&amp;').replace(/<(?!\/?(b|i|u|code)>)/g, '&lt;').replace(/&amp;(lt|gt|amp);/g, '&$1;'); }
  function h(tag, cls, html) { var e = document.createElement(tag); if (cls) e.className = cls; if (html != null) e.innerHTML = html; return e; }
  var IMG = '/static/landing/img/';
  function isrc(n) { return (window.TN_IMG && window.TN_IMG[n + '.jpg']) || (IMG + n + '.jpg'); }

  function Demo(root, sc) {
    var self = this; this.root = root; this.sc = sc; this.tok = 0; this.seen = false;
    root.innerHTML = '';
    var bar = h('div', 'dm-bar'), tabs = h('div', 'dm-tabs');
    this.bC = h('button', 'on', 'Bot Telegram'); this.bA = h('button', '', 'Mini app');
    this.bC.type = this.bA.type = 'button';
    tabs.appendChild(this.bC); tabs.appendChild(this.bA);
    var re = h('button', 'dm-re', '↻'); re.type = 'button'; re.setAttribute('aria-label', 'Phát lại / Replay');
    bar.appendChild(tabs); bar.appendChild(re);
    var ph = h('div', 'dm-phone'), chat = h('div', 'dm-chat');
    chat.innerHTML = '<div class="dm-hd"><span class="dm-av">' + esc(sc.av) + '</span><span><b>' + esc(sc.name) + '</b><small>bot</small></span></div>';
    this.msgs = h('div', 'dm-msgs'); this.list = h('div', 'dm-in'); this.msgs.appendChild(this.list); chat.appendChild(this.msgs);
    chat.appendChild(h('div', 'dm-cmp', 'Message'));
    this.app = h('div', 'dm-app');
    ph.appendChild(h('div', 'dm-sb', '<b>9:41</b><span><svg viewBox="0 0 17 12" fill="currentColor"><rect x="0" y="8" width="3" height="4" rx=".8"/><rect x="4.7" y="5.5" width="3" height="6.5" rx=".8"/><rect x="9.4" y="3" width="3" height="9" rx=".8"/><rect x="14" y="0" width="3" height="12" rx=".8"/></svg><svg viewBox="0 0 16 12" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M1.2 4.3a9.600 9.600 0 0 1 13.600 0M3.600 6.900a6.200 6.200 0 0 1 8.800 0M6 9.400a2.800 2.800 0 0 1 4 0"/></svg><svg viewBox="0 0 27 12" fill="currentColor"><rect x=".5" y=".5" width="22" height="11" rx="3.300" fill="none" stroke="currentColor" opacity=".4"/><rect x="2" y="2" width="19" height="8" rx="2"/><path d="M24.200 4v4c.9-.3 1.600-1.100 1.600-2s-.7-1.700-1.600-2z" opacity=".45"/></svg></span>'));
    ph.appendChild(chat); ph.appendChild(this.app);
    root.appendChild(bar); root.appendChild(ph);
    this.bC.onclick = function () { self.stop(); self.show(self.sc.steps.length); self.tab('chat'); };
    this.bA.onclick = function () { self.stop(); self.show(self.sc.steps.length); self.tab('app'); };
    re.onclick = function () { self.play(); };
    if (!sc.steps.some(function (s) { return s.k === 'app'; })) this.bA.style.display = 'none';
    this.show(RM ? sc.steps.length : 0);
    if (RM) this.tab('chat');
  }
  Demo.prototype.tab = function (t) {
    this.root.setAttribute('data-tab', t);
    this.bC.className = t === 'chat' ? 'on' : ''; this.bA.className = t === 'app' ? 'on' : '';
  };
  /* SCR-BEGIN gen_screens.py */
  /* ===== Man mini app dung tay (gen_screens.py). Doi chieu v3: tung ham ghi ten lop/hàm goc. ===== */

  function ic(p, s) { return '<svg width="' + (s || 16) + '" height="' + (s || 16) + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">' + p + '</svg>'; }
  var P = {
    plus: '<path d="M12 5v14M5 12h14"/>',
    key: '<circle cx="7.5" cy="15.5" r="4.5"/><path d="m11 12 9-9M16 7l3 3"/>',
    hourglass: '<path d="M6 2h12M6 22h12M7 2c0 6 5 7 5 10s-5 4-5 10M17 2c0 6-5 7-5 10s5 4 5 10"/>',
    chat: '<path d="M21 12a8 8 0 0 1-11.5 7.2L3 21l1.8-5.5A8 8 0 1 1 21 12z"/>',
    x: '<circle cx="12" cy="12" r="9"/><path d="m9 9 6 6M15 9l-6 6"/>',
    phone: '<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8.1 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z"/>',
    bed: '<path d="M2 18v-7a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v7M2 18h20M2 14h20M6 9V6h5v3"/>',
    bath: '<path d="M4 12h16v3a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4zM6 12V6a2 2 0 0 1 4 0M7 19l-1 2M17 19l1 2"/>',
    area: '<path d="m15 3 6 0 0 6M9 21H3v-6M21 3l-7 7M3 21l7-7"/>',
    sofa: '<path d="M4 11V8a3 3 0 0 1 3-3h10a3 3 0 0 1 3 3v3M2 13a2 2 0 0 1 4 0v2h12v-2a2 2 0 0 1 4 0v4H2zM6 17v2M18 17v2"/>',
    eye: '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    paw: '<circle cx="6" cy="10" r="1.6"/><circle cx="10" cy="6" r="1.6"/><circle cx="14" cy="6" r="1.6"/><circle cx="18" cy="10" r="1.6"/><path d="M8 17c0-3 2-5 4-5s4 2 4 5c0 2-2 2-4 1-2 1-4 1-4-1z"/>',
    cal: '<rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>',
    tag: '<path d="M20.6 13.4 13.4 20.6a2 2 0 0 1-2.8 0L2 12V2h10l8.6 8.6a2 2 0 0 1 0 2.8z"/><circle cx="7" cy="7" r="1.2"/>'
  };
  function I(n, s) { return ic(P[n], s); }
  function pill(t, c) { return '<span class="pill ' + c + '">' + t + '</span>'; }

  var PH = function (n) { return '<img src="' + isrc(n || 'photo') + '" alt="" decoding="async">'; };
  function vwRow(tm, dt, who, sub, st) {
    return '<div class="vw"><div class="tp"><span class="tm">' + tm + '<small>' + dt + '</small></span><div class="vb"><b class="nm">' + who + '</b><span class="vs">' + sub + '</span></div>' + st + '</div></div>';
  }
  var LSCR = {
    /* /v3/viewings: pages-viewings.js (v3-seg + tn-sec + v3-vw--row) */
    'vw-list': function () {
      return '<div class="hd">Lịch xem</div><div class="pg"><h1>Lịch xem</h1><div class="head"><span class="bsoft">' + I('plus', 14) + 'Đặt lịch</span></div>' +
        '<div class="seg"><i class="on">Sắp tới 6</i><i>Chờ chốt 2</i><i>Đã xem 18</i></div>' +
        '<div class="sec">Thứ Tư, 02/12<span>3 buổi</span></div>' +
        vwRow('09:00', '02/12', 'Anna Novak', '2PN · Coral Bay Suites +1', pill('Đã hẹn', 'soon')) +
        vwRow('10:00', '02/12', 'Ivan Petrov', '3PN · Mỹ Khê Horizon', pill('Đã hẹn', 'soon')) +
        vwRow('15:30', '02/12', 'Sophie Martin', '1PN · An Thượng Loft +1', pill('Đã hẹn', 'soon')) +
        '<div class="sec">Thứ Năm, 03/12<span>1 buổi</span></div>' +
        vwRow('09:00', '03/12', 'Lukas Schneider', 'Villa 3PN · Hà Bổng, Ngũ Hành Sơn', pill('Đã hẹn', 'soon')) +
        '<div class="sec">Thứ Sáu, 04/12<span>1 buổi</span></div>' +
        vwRow('17:00', '04/12', 'Nguyễn Văn Phúc', '2PN · Riverside Pearl', pill('Đã hẹn', 'soon')) +
        '<div class="sec">Thứ Hai, 07/12<span>1 buổi</span></div>' +
        vwRow('11:00', '07/12', 'Kim Ji-woo', '1PN · Sunrise Nest', pill('Đã hẹn', 'soon')) +
        '</div>';
    },
    /* /v3/viewings/:id/outcome: pages-viewing-outcome.js + outcome3.css */
    'vw-outcome': function () {
      function home(n, t, s, img) {
        return '<div class="card home"><div class="ht"><span class="pz">' + PH() + '</span><div class="hb"><b>' + t + '</b><span>' + s + '</span></div><span class="n">Căn ' + n + '/2</span></div>' +
          '<div class="opts"><span class="opt">' + I('key') + 'Chốt</span><span class="opt">' + I('hourglass') + 'Sắp chốt</span><span class="opt">' + I('chat') + 'Cân nhắc</span><span class="opt">' + I('x') + 'Loại</span></div></div>';
      }
      return '<div class="hd">Kết quả buổi xem</div><div class="pg oc"><h1>Kết quả buổi xem</h1><p class="sub">Khách thế nào ạ?</p>' +
        '<div class="card who2"><span class="av">N</span><div class="wb"><b>Anna Novak</b><span>02/12 09:00</span></div>' + pill('Khách từ TrueNest', 'open') + '</div>' +
        home(1, '2PN · Coral Bay Suites', 'Sơn Trà · 11,5tr') + home(2, '2PN · Green Leaf Apartment', 'Thanh Khê · 10,5tr', 'scr-ph1') + '</div>' +
        '<div class="abar"><i class="sec2 bad">Khách không đến</i><i>Lưu kết quả</i></div>';
    },
    /* /v3/listings/:id: chi tiet can (tn-detail*) */
    'ct-b': function () {
      var f = [['bed', '2', 'Phòng ngủ'], ['bath', '1', 'Phòng tắm'], ['area', '65 m²', 'Diện tích'], ['sofa', 'Đầy đủ', 'Nội thất'],
               ['eye', 'Thành phố', 'Tầm nhìn'], ['paw', 'Không', 'Thú cưng'], ['cal', 'Từ 17/12', 'Trống từ'], ['tag', '1 tháng', 'Cọc']];
      return '<div class="hd">TrueNest</div><div class="hero">' + PH() + '<span class="st">Còn trống</span><span class="cnt">1/5</span></div>' +
        '<div class="price">10,5tr<small>/tháng</small></div><div class="ttl">Green Leaf Apartment</div>' +
        '<div class="own"><span class="av">CN</span><div class="wb"><b>Chủ nhà</b><span>0900000313</span></div><span class="call">' + I('phone', 18) + '</span></div>' +
        '<div class="facts">' + f.map(function (x) { return '<div>' + I(x[0], 20) + '<b>' + x[1] + '</b><span>' + x[2] + '</span></div>'; }).join('') + '</div>' +
        '<div class="num"><div><span>Số trong tin</span><b>0900000101</b><span>Số của anh</span></div><span class="call">' + I('phone', 18) + '</span></div>' +
        '<div class="abar"><i class="soft">Hẹn xem</i><i>Gửi khách</i></div>';
    }
  };
  window.LSCR = LSCR;
  /* SCR-END */
  Demo.prototype.reset = function () { this.list.innerHTML = ''; this.app.innerHTML = ''; this.tab('chat'); };
  Demo.prototype.scroll = function (smooth) { this.msgs.scrollTo({ top: this.msgs.scrollHeight, behavior: smooth ? 'smooth' : 'auto' }); };
  Demo.prototype.add = function (s, anim) {
    var L = this.list;
    if (s.k === 'msg') {
      var m = h('div', 'dm-m ' + (s.d === 'me' ? 'out' : 'in') + (anim ? ' dm-pop' : ''));
      var html = '';
      if (s.fwd) html += '<div class="dm-fwd">Chuyển tiếp từ<br><b>' + esc(s.fwd) + '</b></div>';
      if (s.photo) html += '<img decoding="async" src="' + s.photo + '" alt="" width="420" height="315">';
      html += esc(s.text) + '<span class="dm-t">09:41</span>';
      m.innerHTML = html;
      var g = h('div', 'dm-g ' + (s.d === 'me' ? 'out' : 'in')); g.appendChild(m); L.appendChild(g);
      if (s.rows) {
        var kb = h('div', 'dm-kb' + (anim ? ' dm-pop' : ''));
        s.rows.forEach(function (r) { var row = h('div', 'dm-kr'); r.forEach(function (b) { row.appendChild(h('span', '', esc(b))); }); kb.appendChild(row); });
        g.appendChild(kb);
      }
    } else if (s.k === 'tap') {
      var kbs = L.querySelectorAll('.dm-kb'), last = kbs[kbs.length - 1];
      if (last) [].forEach.call(last.querySelectorAll('span'), function (b) { if (b.textContent === s.t) b.className = 'on'; });
    } else if (s.k === 'app' && s.scr) {
      this.app.innerHTML = '<div class="scr">' + LSCR[s.scr]() + '</div>';
    } else if (s.k === 'app' && s.bar) {
      var im = function (n, c, e) { return '<img decoding="async" class="sc ' + c + '" style="--e:' + e + '%" src="' + isrc(n + (c === 'd' ? '-toi' : '')) + '" alt="Mini app" width="600">'; };
      var bi = function (c) { return '<img decoding="async" class="bar ' + c + '" src="' + isrc(s.bar + (c === 'd' ? '-toi' : '')) + '" alt="" width="600" height="112">'; };
      this.app.innerHTML = '<div class="dm-sc">' + im(s.img, 'l', s.e[0]) + im(s.img, 'd', s.e[1]) + '</div>' + bi('l') + bi('d');
      var scs = this.app.querySelectorAll('.sc');
      if (anim) setTimeout(function () { [].forEach.call(scs, function (x) { x.classList.add('go'); }); }, 900);
      else [].forEach.call(scs, function (x) { x.style.transition = 'none'; x.classList.add('go'); });
    } else if (s.k === 'app') {
      this.app.innerHTML = '<img decoding="async" class="l" src="' + IMG + s.img + '.jpg" alt="Mini app" width="600" height="1298">' + (s.dark ? '<img decoding="async" class="d" src="' + IMG + s.img + '-toi.jpg" alt="" width="600" height="1298">' : '');
    }
    this.scroll(anim);
  };
  /* trang thai tuc thi sau n buoc (dung cho che do giam chuyen dong, bam tab, va chup anh tung buoc) */
  Demo.prototype.show = function (n, tab) {
    this.reset();
    for (var i = 0; i < n; i++) this.add(this.sc.steps[i], false);
    this.scroll(false);
    var hasApp = this.sc.steps.slice(0, n).some(function (s) { return s.k === 'app'; });
    this.tab(tab || (n >= this.sc.steps.length && hasApp && !RM ? 'chat' : 'chat'));
  };
  Demo.prototype.stop = function () { this.tok++; };
  Demo.prototype.play = function () {
    var self = this, my = ++this.tok, S = this.sc.steps;
    function wait(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }
    function ok() { return my === self.tok; }
    self.reset();
    (async function () {
      await wait(500);
      for (var i = 0; i < S.length && ok(); i++) {
        var s = S[i];
        if (s.k === 'msg') {
          if (s.d !== 'me') {
            var dots = h('div', 'dm-dots dm-pop', '<i></i><i></i><i></i>'); self.list.appendChild(dots); self.scroll(true);
            await wait(750); dots.remove(); if (!ok()) return;
          }
          self.add(s, true);
          await wait(700 + Math.min(String(s.text).length * 12, 1700));
        } else if (s.k === 'tap') { await wait(350); if (!ok()) return; self.add(s, true); await wait(750); }
        else if (s.k === 'app') { await wait(200); if (!ok()) return; self.add(s, true); self.tab('app'); if (i < S.length - 1) await wait(s.hold || 1800); }
      }
    })();
  };

  function boot(demos) {
    var io = 'IntersectionObserver' in window ? new IntersectionObserver(function (es) {
      es.forEach(function (e) { if (e.isIntersecting && !e.target._d.seen) { e.target._d.seen = true; e.target._d.play(); io.unobserve(e.target); } });
    }, { threshold: 0.5 }) : null;
    [].forEach.call(document.querySelectorAll('.dm[data-demo]'), function (el) {
      var sc = demos[el.getAttribute('data-demo')]; if (!sc) return;
      var d = el._d = new Demo(el, sc);
      if (!RM) { if (io) io.observe(el); else d.play(); }
    });
  }
  window.TNDemo = {};
  fetch('/static/landing/demos.json').then(function (r) { return r.json(); }).then(boot);
})();
