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
  document.getElementById('schemeBtn').onclick = function () { d.setAttribute('data-scheme', d.getAttribute('data-scheme') === 'dark' ? 'light' : 'dark'); };

  var vis = document.querySelector('.mvis'), tabs = document.querySelectorAll('.mtab');
  function pick(t, scroll) {
      var k = t.getAttribute('data-k');
      [].forEach.call(tabs, function (o) { o.setAttribute('aria-selected', o === t ? 'true' : 'false'); });
      vis.style.setProperty('--a', t.style.getPropertyValue('--a'));
      [].forEach.call(vis.querySelectorAll('.dm'), function (el) {
        var on = el.getAttribute('data-demo') === k;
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
  var strip = document.querySelector('.mtabs'), wait;
  if (strip) strip.addEventListener('scroll', function () {
    clearTimeout(wait);
    wait = setTimeout(function () {
      if (strip.scrollWidth <= strip.clientWidth) return;
      var x = strip.getBoundingClientRect().left + parseFloat(getComputedStyle(strip).scrollPaddingLeft || 0), best, bd = 1e9;
      // vuot het cuoi thi chon the cuoi
      if (strip.scrollLeft + strip.clientWidth >= strip.scrollWidth - 4) best = tabs[tabs.length - 1];
      else [].forEach.call(tabs, function (b) { var dd = Math.abs(b.getBoundingClientRect().left - x); if (dd < bd) { bd = dd; best = b; } });
      if (best && best.getAttribute('aria-selected') !== 'true') pick(best, false);
    }, 120);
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
