/* Landing v8: nut ngon ngu / nen toi; khoi "viec nho": chon viec -> dien thoai phat kich ban cua viec do. */
/* Co khung dien thoai demo (chu du an bao 03/12 "man mock zoom to nho khi cuon"): CSS demo v5 tinh be ngang theo 100svh,
   ma trinh duyet trong app (Telegram/Zalo/Facebook) va Chrome iOS doi chieu cao khung web khi thanh cong cu an/hien -> ca man
   (don vi cqw) co gian theo. Chot chieu cao luc mo (--vh0); may cam ung chi tinh lai khi doi be ngang (xoay may),
   may tinh tinh lai moi lan doi co cua so nhu cu. */
(function () {
  var d = document.documentElement, w0 = -1, touch = matchMedia('(pointer: coarse)').matches;
  function fix() {
    if (touch && innerWidth === w0) return;
    w0 = innerWidth; d.style.setProperty('--vh0', innerHeight + 'px');
  }
  fix(); addEventListener('resize', fix); addEventListener('orientationchange', function () { w0 = -1; setTimeout(fix, 300); });
})();
(function () {
  var d = document.documentElement;
  document.getElementById('langBtn').onclick = function () { d.setAttribute('data-lang', d.getAttribute('data-lang') === 'en' ? 'vi' : 'en'); };

  var vis = document.querySelector('.mvis'), tabs = document.querySelectorAll('.mtab');
  // nhe: doi the chon + mau khung ngay (dung trong luc vuot); nang: bat/tat demo, chay lai
  function mark(t) {
      [].forEach.call(tabs, function (o) { o.setAttribute('aria-selected', o === t ? 'true' : 'false'); });
      vis.style.setProperty('--a', t.style.getPropertyValue('--a'));
  }
  var shown;   // the ma demo dang hien
  function pick(t, scroll) {
      var k = t.getAttribute('data-k');
      shown = t;
      mark(t);
      [].forEach.call(vis.querySelectorAll('.dm'), function (el) {
        var on = (el.getAttribute('data-k') || el.getAttribute('data-demo')) === k;   // bản Anh: data-demo=<k>-en, data-k=<k>
        el.classList.toggle('off', !on);
        // demo da phat mot lan thi chay lai; chua phat thi bo quan sat cua demo.js tu phat khi hien
        if (on && el._d && el._d.seen) el._d.play();
      });
      // khổ hẹp: dien thoai nam duoi cac nut chon, cuon toi de thay demo vua chon
      if (scroll && matchMedia('(max-width: 899px)').matches) {
        var r = vis.getBoundingClientRect();
        if (r.top > innerHeight * 0.35) vis.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' });
      }
  }
  [].forEach.call(tabs, function (t) { t.onclick = function () { pick(t, true); }; });
  // vuot ngang (Khanh 04/12, kho hep): the dung o mep trai sau khi vuot thi duoc chon, dien thoai doi theo, khong cuon trang
  var strip = document.querySelector('.mtabs'), wait, raf = 0;
  // moi khung hinh: the gan mep trai -> doi the + mau khung ngay; phan nang (demo) cho het vuot 100 ms
  function nearest() {
    if (strip.scrollWidth <= strip.clientWidth) return null;
    var x = strip.getBoundingClientRect().left + parseFloat(getComputedStyle(strip).scrollPaddingLeft || 0), best, bd = 1e9;
    // vuot het cuoi thi chon the cuoi
    if (strip.scrollLeft + strip.clientWidth >= strip.scrollWidth - 4) return tabs[tabs.length - 1];
    [].forEach.call(tabs, function (b) { var dd = Math.abs(b.getBoundingClientRect().left - x); if (dd < bd) { bd = dd; best = b; } });
    return best;
  }
  if (strip) strip.addEventListener('scroll', function () {
    if (!raf) raf = requestAnimationFrame(function () {
      raf = 0;
      var best = nearest();
      if (best && best.getAttribute('aria-selected') !== 'true') mark(best);
    });
    clearTimeout(wait);
    wait = setTimeout(function () {
      var best = nearest();
      if (best && best !== shown) pick(best, false);
    }, 100);
  }, { passive: true });
})();
// gia/goi dang tab (04/12): chon tab -> hien dung goi
(function () {
  [].forEach.call(document.querySelectorAll('.ptabs'), function (g) {
    var bs = g.querySelectorAll('.ptab');
    [].forEach.call(bs, function (b) {
      b.onclick = function () {
        [].forEach.call(bs, function (o) {
          var on = o === b;
          o.setAttribute('aria-selected', on ? 'true' : 'false');
          document.getElementById(o.getAttribute('aria-controls')).hidden = !on;
        });
      };
    });
  });
})();
// cham chi vi tri duoi moi dai vuot ngang (Khanh 04/12); chi hien o kho hep (CSS)
(function () {
  [].forEach.call(document.querySelectorAll('.mtabs, .more .mlines, .stats .mlines'), function (strip) {
    var cards = [].filter.call(strip.children, function (e) { return e.matches('.mtab, li'); });
    if (cards.length < 2) return;
    var dots = document.createElement('div'); dots.className = 'sdots'; dots.setAttribute('aria-hidden', 'true');
    cards.forEach(function () { dots.appendChild(document.createElement('i')); });
    strip.parentNode.insertBefore(dots, strip.nextSibling);
    function mark() {
      if (!strip.clientWidth) return; // trang dang an (tab kia) thi chua do
      var x = strip.getBoundingClientRect().left + parseFloat(getComputedStyle(strip).scrollPaddingLeft || 0), n = 0, bd = 1e9;
      cards.forEach(function (c, i) { var d = Math.abs(c.getBoundingClientRect().left - x); if (d < bd) { bd = d; n = i; } });
      if (strip.scrollLeft + strip.clientWidth >= strip.scrollWidth - 4) n = cards.length - 1;
      [].forEach.call(dots.children, function (d, i) { d.classList.toggle('on', i === n); });
    }
    dots.firstChild.classList.add('on');
    strip.addEventListener('scroll', mark, { passive: true });
    addEventListener('resize', mark); addEventListener('hashchange', function () { setTimeout(mark, 50); });
  });
})();
