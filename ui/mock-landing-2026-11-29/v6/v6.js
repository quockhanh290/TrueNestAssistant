/* Landing v6: khoi tab (Daisy 11 viec, Ember 4 viec). Bam tab -> hien mot panel, demo trong panel chay lai tu dau.
   Demo moi lan dau hien ra thi demo.js tu chay (IntersectionObserver); demo da chay roi thi goi play() lai. Phim mui ten doi tab. */
[].forEach.call(document.querySelectorAll('.t6'), function (box) {
  var bs = [].slice.call(box.querySelectorAll('[role=tab]')), ps = box.querySelectorAll('.pn');
  function pick(b, focus) {
    var k = b.getAttribute('data-k');
    bs.forEach(function (x) { x.setAttribute('aria-selected', x === b ? 'true' : 'false'); x.tabIndex = x === b ? 0 : -1; });
    [].forEach.call(ps, function (p) { p.hidden = p.getAttribute('data-k') !== k; });
    var p = box.querySelector('.pn[data-k="' + k + '"]');
    [].forEach.call(p.querySelectorAll('.dm'), function (d) { if (d._d && d._d.seen) d._d.play(); });
    if (focus) b.focus();
    b.scrollIntoView({ block: 'nearest', inline: 'center', behavior: 'smooth' });
  }
  bs.forEach(function (b, i) {
    b.tabIndex = b.getAttribute('aria-selected') === 'true' ? 0 : -1;
    b.onclick = function () { pick(b); };
    b.onkeydown = function (e) {
      var j = e.key === 'ArrowRight' || e.key === 'ArrowDown' ? i + 1 : e.key === 'ArrowLeft' || e.key === 'ArrowUp' ? i - 1 : null;
      if (j === null) return; e.preventDefault(); pick(bs[(j + bs.length) % bs.length], true);
    };
  });
});
