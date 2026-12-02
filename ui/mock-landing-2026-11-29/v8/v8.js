/* Landing v8: nut ngon ngu / nen toi; khoi "viec nho": chon viec -> dien thoai phat kich ban cua viec do. */
(function () {
  var d = document.documentElement;
  document.getElementById('langBtn').onclick = function () { d.setAttribute('data-lang', d.getAttribute('data-lang') === 'en' ? 'vi' : 'en'); };
  document.getElementById('schemeBtn').onclick = function () { d.setAttribute('data-scheme', d.getAttribute('data-scheme') === 'dark' ? 'light' : 'dark'); };

  var vis = document.querySelector('.mvis'), tabs = document.querySelectorAll('.mtab');
  [].forEach.call(tabs, function (t) {
    t.onclick = function () {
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
      if (matchMedia('(max-width: 899px)').matches) {
        var r = vis.getBoundingClientRect();
        if (r.top > innerHeight * 0.35) vis.scrollIntoView({ behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth', block: 'start' });
      }
    };
  });
})();
