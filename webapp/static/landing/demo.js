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
