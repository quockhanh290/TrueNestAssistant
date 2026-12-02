/* Landing v7: nut ngon ngu / nen toi + mot chuyen dong duy nhat o man dau:
   Daisy doc tin chuyen tiep, tung truong sang len o tin goc va hien o ban tom tat (cung mau), roi bam "Dung roi, luu tin". */
(function () {
  var d = document.documentElement;
  document.getElementById('langBtn').onclick = function () { d.setAttribute('data-lang', d.getAttribute('data-lang') === 'en' ? 'vi' : 'en'); };
  document.getElementById('schemeBtn').onclick = function () { d.setAttribute('data-scheme', d.getAttribute('data-scheme') === 'dark' ? 'light' : 'dark'); };

  var RM = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var sum = document.getElementById('sum'), ok = document.getElementById('ok'), tok = 0;
  var keys = [];   /* thu tu = thu tu dong trong ban tom tat that */
  [].forEach.call(sum.querySelectorAll('.ln.f'), function (l) { var k = l.getAttribute('data-f'); if (keys.indexOf(k) < 0) keys.push(k); });
  function all(k) { return document.querySelectorAll('.flow [data-f="' + k + '"]'); }
  function wait(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }
  function reset() {
    [].forEach.call(document.querySelectorAll('.flow .on'), function (e) { e.classList.remove('on'); });
    sum.classList.remove('done', 'press'); ok.classList.remove('on');
  }
  function end() { keys.forEach(function (k) { [].forEach.call(all(k), function (e) { e.classList.add('on'); }); }); sum.classList.add('done', 'press'); ok.classList.add('on'); }
  async function play() {
    var my = ++tok; reset();
    await wait(700);
    for (var i = 0; i < keys.length; i++) {
      if (my !== tok) return;
      [].forEach.call(all(keys[i]), function (e) { e.classList.add('on'); });
      await wait(430);
    }
    if (my !== tok) return; sum.classList.add('done'); await wait(700);
    if (my !== tok) return; sum.classList.add('press'); await wait(450);
    if (my !== tok) return; ok.classList.add('on');
  }
  document.getElementById('again').onclick = function () { if (RM) end(); else play(); };
  if (RM) end(); else play();
})();
