/* BROKER-KHO 03/12/2026: tab, tìm, chip khu, "Xem thêm", bảng lọc (04/12). Chỉ DOM; dữ liệu qua m-data.js. */
(function () {
  'use strict';
  var D = window.MData;
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  /* Ảnh không tải được: bỏ thẻ img để chỉ còn khung + icon máy ảnh (không hiện icon ảnh vỡ của trình duyệt). */
  document.addEventListener('error', function (ev) {
    var t = ev.target;
    if (t && t.tagName === 'IMG') t.remove();
  }, true);
  $$('img').forEach(function (i) { if (i.complete && i.getAttribute('src') && !i.naturalWidth) i.remove(); });
  /* MPROFILE + MAVALEFT 10/12 (Khanh): nút «Liên hệ» ở đầu trang mở bảng trượt từ đáy F2, mỗi kênh một dòng.
   * Đóng: chạm nền, vuốt xuống trên bảng, phím Esc. Chạy cả khi MG chưa có căn nào (trước dòng return bên dưới). */
  (function () {
    var btn = $('[data-contact-open]'), sheet = $('[data-contact-sheet]');
    if (!btn || !sheet) return;
    var box = $('[data-contact-box]', sheet), y0 = null, dy = 0;
    function open() {
      sheet.hidden = false;
      btn.setAttribute('aria-expanded', 'true');
      var first = $('.mf-sh__r', sheet);
      if (first) first.focus();
    }
    function close() {
      if (sheet.hidden) return;
      sheet.hidden = true;
      box.style.transform = '';
      btn.setAttribute('aria-expanded', 'false');
      btn.focus();
    }
    btn.addEventListener('click', open);
    /* LISTINGREPORT L2 (3.5): chạm một kênh trong bảng «Liên hệ» = một lượt liên hệ của trang (liên kết vẫn mở ngay). */
    sheet.addEventListener('click', function (ev) {
      var r = ev.target.closest && ev.target.closest('.mf-sh__r[data-ch]');
      if (r && D && D.contact) D.contact(r.getAttribute('data-ch'));
    });
    sheet.addEventListener('click', function (ev) { if (ev.target === sheet) close(); });
    document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape') close(); });
    box.addEventListener('touchstart', function (ev) { y0 = ev.touches[0].clientY; dy = 0; }, { passive: true });
    box.addEventListener('touchmove', function (ev) {
      if (y0 === null) return;
      dy = Math.max(0, ev.touches[0].clientY - y0);
      box.style.transform = dy ? 'translateY(' + dy + 'px)' : '';
    }, { passive: true });
    box.addEventListener('touchend', function () {
      if (y0 !== null && dy > 60) close(); else box.style.transform = '';
      y0 = null; dy = 0;
    });
  })();
  /* PUBRATE 11/12: same bottom-sheet controls as Contact — backdrop, swipe down, Escape, and aria-expanded. */
  (function () {
    var btn = $('[data-rate-open]'), sheet = $('[data-rate-sheet]');
    if (!btn || !sheet) return;
    var box = $('[data-rate-box]', sheet), y0 = null, dy = 0;
    function open() {
      sheet.hidden = false;
      btn.setAttribute('aria-expanded', 'true');
      var title = $('#mf-rate-t', sheet);
      if (title) { title.setAttribute('tabindex', '-1'); title.focus(); }
    }
    function close() {
      if (sheet.hidden) return;
      sheet.hidden = true;
      box.style.transform = '';
      btn.setAttribute('aria-expanded', 'false');
      btn.focus();
    }
    btn.addEventListener('click', open);
    sheet.addEventListener('click', function (ev) { if (ev.target === sheet) close(); });
    document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape') close(); });
    box.addEventListener('touchstart', function (ev) { y0 = ev.touches[0].clientY; dy = 0; }, { passive: true });
    box.addEventListener('touchmove', function (ev) {
      if (y0 === null) return;
      dy = Math.max(0, ev.touches[0].clientY - y0);
      box.style.transform = dy ? 'translateY(' + dy + 'px)' : '';
    }, { passive: true });
    box.addEventListener('touchend', function () {
      if (y0 !== null && dy > 60) close(); else box.style.transform = '';
      y0 = null; dy = 0;
    });
  })();
  var listPanel = $('[data-list-panel]'), mapPanel = $('[data-map]');
  if (!listPanel) return;
  var state = { area: '', q: '', price: '', beds: '' }, mapLive = null;
  /* Khanh 11/12: tab Ban do co cung bo loc voi tab Danh sach (o tim, nut loc gia/phong, chip khu), chung mot trang thai.
   * Ban sao dung ngay dau o ban do; nut luoi chi co nghia o tab Danh sach nen khong chep sang. */
  if (mapPanel) {
    var sb0 = $('.v3-sb', listPanel), ch0 = $('.v3-chips', listPanel);
    var bar = document.createElement('div'); bar.className = 'm-mapbar';
    if (sb0) {
      var sb1 = document.createElement('div'); sb1.className = sb0.className;
      Array.prototype.forEach.call(sb0.children, function (k) { if (!k.hasAttribute('data-view-grid')) sb1.appendChild(k.cloneNode(true)); });
      bar.appendChild(sb1);
    }
    if (ch0) bar.appendChild(ch0.cloneNode(true));
    mapPanel.insertBefore(bar, mapPanel.firstChild);
  }
  /* MPROFILE 10/12: thẻ «Căn nổi bật» (m-ft__c) mang cùng data-* như dòng căn nên tìm/chip/lọc/so sánh xử lý như một dòng. */
  var ROWS = '.v3-lr, .m-ft__c';
  /* LISTINGREPORT L2 (3.6): «map» và «filter» mỗi lượt xem một lần (lớp bọc m-data.js gửi, ở đây chỉ báo). */
  var evSent = {};
  function noteFilter() { if (!evSent.filter) { evSent.filter = 1; D.ev('filter'); } }

  function setTab(tab) {
    $$('[data-tab]').forEach(function (a) { a.setAttribute('aria-selected', a.getAttribute('data-tab') === tab ? 'true' : 'false'); });
    listPanel.hidden = tab !== 'list';
    if (mapPanel) mapPanel.hidden = tab !== 'map';
    if (tab === 'map') initMap();
    D.setHash(tab);
  }

  /* MMAP 10/12: ban do chi duoc dung khi bam tab Ban do (lan dau). Thu tu: xin may chu (/mapmode) -> nap gmap-near.js, m-cluster.js,
   * m-map.js -> nap Google -> ve. Bat ky buoc nao loi, het ngan sach, thieu khoa, hoac qua 8 giay -> ban do tinh (template data-gmap-static). */
  var mapState = 'idle', MAP_WAIT_MS = 8000;
  function loadScripts(urls) {
    return Promise.all(urls.map(function (u) {
      return new Promise(function (ok, bad) {
        var s = document.createElement('script');
        s.src = u; s.async = false; s.onload = ok; s.onerror = bad;
        document.head.appendChild(s);
      });
    }));
  }
  function initMap() {
    if (mapState !== 'idle') return;
    var box = $('[data-gmap]', mapPanel || document);
    mapState = 'busy';
    if (!box) { mapState = 'done'; return; }
    var load = $('[data-gmap-load]', box), live = null, shown = false, started = Date.now();
    box.setAttribute('data-state', 'loading');
    function toStatic() {
      if (live) { try { live.destroy(); } catch (e) { /* bo qua */ } live = null; mapLive = null; }
      if (shown && box.getAttribute('data-state') === 'static') return;
      clearTimeout(timer);
      var tpl = $('template[data-gmap-static]', box);
      if (load) load.hidden = true;
      if (tpl) box.appendChild(tpl.content.cloneNode(true));
      box.setAttribute('data-state', 'static');
      shown = true; mapState = 'done';
    }
    var timer = setTimeout(function () { if (!live) toStatic(); }, MAP_WAIT_MS);
    D.mapMode(MAP_WAIT_MS).then(function (m) {
      if (shown) return;
      if (!m || m.mode !== 'dynamic' || !m.key) { toStatic(); return; }
      return loadScripts(['/static/v3/gmap-near.js', '/static/m/m-cluster.js', '/static/m/m-map.js']).then(function () {
        if (shown) return;
        window.TrueNestGmapNear.load(m.key, function (ok) {
          if (shown) return;
          if (!ok) { toStatic(); return; }
          try {
            live = mapLive = window.MMap.render(box, { onFail: toStatic });
            apply();
            clearTimeout(timer);
            if (load) load.hidden = true;
            box.setAttribute('data-state', 'js');
            if (mapPanel) mapPanel.setAttribute('data-live', '');
            shown = true; mapState = 'done';
          } catch (e) { toStatic(); }
        }, Math.max(1500, MAP_WAIT_MS - (Date.now() - started)));
      });
    }).catch(function () { if (!shown) toStatic(); });
  }
  $$('[data-tab]').forEach(function (a) {
    a.addEventListener('click', function (ev) {
      ev.preventDefault();
      if (a.getAttribute('data-tab') === 'map' && !evSent.map) { evSent.map = 1; D.ev('map'); }   /* LISTINGREPORT L2: lần đầu bấm tab Bản đồ */
      setTab(a.getAttribute('data-tab'));
    });
  });

  function fold(s) { return String(s || '').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/đ/g, 'd'); }
  function apply() {
    var filtering = !!(state.area || state.q || state.price || state.beds), any = false, needle = fold(state.q);
    var band = state.price ? bands[state.price] : null;
    function priceOk(row) {
      if (!band) return true;
      var v = Number(row.getAttribute('data-price') || 0);
      if (!v) return false;
      return (band[0] === null || v >= band[0]) && (band[1] === null || v <= band[1]);
    }
    $$('.m-group', listPanel).forEach(function (sec) {
      var rows = $$(ROWS, sec), shown = 0, cap = sec.classList.contains('m-ft') ? Infinity : 6;
      var expanded = sec.getAttribute('data-open') === '1';
      rows.forEach(function (row) {
        var ok = (!state.area || row.getAttribute('data-area') === state.area) &&
          (!needle || fold(row.getAttribute('data-q')).indexOf(needle) >= 0) && priceOk(row) &&
          (!state.beds || row.getAttribute('data-beds') === state.beds);
        if (ok) shown += 1;
        row.hidden = !ok || (!filtering && !expanded && shown > cap);
      });
      var more = $('[data-more]', sec);
      if (more) more.hidden = filtering || expanded || shown <= cap;
      sec.hidden = shown === 0;
      if (shown) any = true;
    });
    var empty = $('[data-empty]', listPanel);
    if (empty) empty.hidden = any;
    if (mapLive && mapLive.filter) {
      var ids = {};
      $$(ROWS, listPanel).forEach(function (row) {
        if ((!state.area || row.getAttribute('data-area') === state.area) &&
            (!needle || fold(row.getAttribute('data-q')).indexOf(needle) >= 0) && priceOk(row) &&
            (!state.beds || row.getAttribute('data-beds') === state.beds)) ids[row.getAttribute('data-id')] = true;
      });
      mapLive.filter(filtering ? Object.keys(ids) : null);
    }
    ftDots();
  }

  /* MPROFILE 10/12 (Khanh chọn H2): «Căn nổi bật» lướt ngang bằng scroll-snap (CSS), chấm trang theo thẻ đang hiện. Đang lọc
   * mà bớt thẻ thì chỉ đếm thẻ còn hiện. */
  var ftTrack = $('[data-ft-track]', listPanel), ftDotBox = $('[data-ft-dots]', listPanel);
  function ftDots() {
    if (!ftTrack || !ftDotBox) return;
    var cards = $$('.m-ft__c', ftTrack).filter(function (c) { return !c.hidden; });
    var dots = $$('i', ftDotBox), w = ftTrack.clientWidth || 1;
    var at = Math.min(cards.length - 1, Math.max(0, Math.round(ftTrack.scrollLeft / w)));
    ftDotBox.hidden = cards.length < 2;
    dots.forEach(function (d, i) { d.hidden = i >= cards.length; d.classList.toggle('is-on', i === at); });
  }
  if (ftTrack) ftTrack.addEventListener('scroll', function () { window.requestAnimationFrame(ftDots); }, { passive: true });

  /* MPROFILE 10/12: nút xem dạng lưới (aria-pressed). Bật = <html data-list="luoi"> (lưới 2 cột của v3.css); tắt = kiểu MG đặt
   * (nếu MG đặt lưới thì về «chat»). Lựa chọn nhớ trên máy qua MData (lớp bọc nền tảng; trang web công khai /m/). */
  var gridBtn = $('[data-view-grid]', listPanel), root = document.documentElement;
  if (gridBtn) {
    var baseList = root.getAttribute('data-list') || 'chat';
    var setGrid = function (on) {
      root.setAttribute('data-list', on ? 'luoi' : (baseList === 'luoi' ? 'chat' : baseList));
      gridBtn.setAttribute('aria-pressed', on ? 'true' : 'false');
      gridBtn.classList.toggle('is-on', on);
    };
    var savedView = D.viewLoad();
    setGrid(savedView ? savedView === 'grid' : baseList === 'luoi');
    gridBtn.addEventListener('click', function () {
      var on = gridBtn.getAttribute('aria-pressed') !== 'true';
      setGrid(on);
      D.viewSave(on ? 'grid' : 'rows');
    });
  }

  var searches = $$('[data-search]');
  searches.forEach(function (inp) {
    inp.addEventListener('input', function () {
      state.q = inp.value;
      noteFilter();
      searches.forEach(function (o) { if (o !== inp) o.value = inp.value; });
      apply();
    });
  });
  function areaChips() { return $$('.v3-chips .v3-chip[data-area]'); }
  areaChips().forEach(function (chip) {
    chip.addEventListener('click', function () {
      state.area = chip.getAttribute('data-area') || '';
      noteFilter();
      areaChips().forEach(function (c) { c.classList.toggle('is-on', (c.getAttribute('data-area') || '') === state.area); });
      apply();
    });
  });
  $$('[data-more]', listPanel).forEach(function (btn) {
    btn.addEventListener('click', function () {
      btn.closest('.m-group').setAttribute('data-open', '1');
      apply();
    });
  });
  $$('.tn-row[data-area]', mapPanel || document).forEach(function (row) {
    row.addEventListener('click', function (ev) {
      ev.preventDefault();
      var name = row.getAttribute('data-area');
      setTab('list');
      state.area = name;
      noteFilter();
      areaChips().forEach(function (c) { c.classList.toggle('is-on', (c.getAttribute('data-area') || '') === name); });
      apply();
    });
  });

  /* Chạm một dòng căn: thẻ a mở trang chi tiết thật /m/<tên>/<mã căn> (bộ vẽ chi tiết của /s/), không chặn.
   * Nút lọc (BROKERKHO-DETAIL 04/12, trước đây không gắn sự kiện nào): mở bảng data-filter-sheet; chọn mức giá + phòng ngủ
   * rồi bấm Xem kết quả để lọc cùng ô tìm và chip khu. Xóa trả về mặc định. */
  var fsheet = $('[data-filter-sheet]'), fbtns = $$('[data-filter]'), fbtn = fbtns[0];
  var bands = {};
  if (fsheet) (fsheet.getAttribute('data-bands') || '').split(';').forEach(function (b) {
    var p = b.split(':'); bands[p[0]] = [p[1] ? Number(p[1]) : null, p[2] ? Number(p[2]) : null];
  });
  function pick(kind, value) {
    $$('[data-f-' + kind + ']', fsheet).forEach(function (c) {
      var on = c.getAttribute('data-f-' + kind) === value;
      c.classList.toggle('is-on', on); c.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
  }
  function chosen(kind) { var c = $('[data-f-' + kind + '].is-on', fsheet); return c ? c.getAttribute('data-f-' + kind) : ''; }
  function openFilter() { pick('price', state.price || 'any'); pick('beds', state.beds || ''); fsheet.hidden = false; }
  function closeFilter() { fsheet.hidden = true; }
  if (fsheet && fbtn) {
    fbtns.forEach(function (b) { b.addEventListener('click', openFilter); });
    fsheet.addEventListener('click', function (ev) {
      var t = ev.target;
      if (t === fsheet || t.closest('[data-close]')) { closeFilter(); return; }
      var c = t.closest('[data-f-price],[data-f-beds]');
      if (c) {
        var kind = c.hasAttribute('data-f-price') ? 'price' : 'beds';
        pick(kind, c.getAttribute('data-f-' + kind));
        return;
      }
      if (t.closest('[data-f-clear]')) { pick('price', 'any'); pick('beds', ''); return; }
      if (t.closest('[data-f-apply]')) {
        state.price = chosen('price') === 'any' ? '' : chosen('price');
        state.beds = chosen('beds');
        noteFilter();
        fbtns.forEach(function (b) { b.classList.toggle('is-on', !!(state.price || state.beds)); });
        closeFilter(); apply();
      }
    });
    document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape') closeFilter(); });
  }

  /* So sánh (BROKERKHO-COMPARE, Khanh 04/12): bấm «Chọn để so sánh» -> chạm dòng để đánh dấu (tối đa data-max căn) thay vì mở
   * chi tiết; chọn từ 2 căn hiện nút đáy «So sánh {n} căn» mở /m/<tên>/so-sanh. Căn đã chọn nhớ trên máy qua MData (lớp bọc nền tảng);
   * tắt chế độ chọn thì bỏ hết. */
  var ctog = $('[data-cmp-toggle]', listPanel), cbar = $('[data-cmp-bar]'), cgo = cbar && $('[data-cmp-go]', cbar);
  if (ctog && cgo) {
    var cmax = Number(cgo.getAttribute('data-max')) || 6, onPage = {};
    $$(ROWS, listPanel).forEach(function (r) { onPage[r.getAttribute('data-id')] = 1; });
    var picked = D.cmpLoad().filter(function (id) { return onPage[id]; }).slice(0, cmax);
    var picking = picked.length > 0;
    var paint = function () {
      $$(ROWS, listPanel).forEach(function (r) {
        var on = picking && picked.indexOf(r.getAttribute('data-id')) >= 0;
        r.classList.toggle('is-picked', on);
        if (picking) r.setAttribute('aria-pressed', on ? 'true' : 'false'); else r.removeAttribute('aria-pressed');
      });
      document.body.classList.toggle('m-picking', picking);
      ctog.setAttribute('aria-pressed', picking ? 'true' : 'false');
      ctog.classList.toggle('is-on', picking);
      cbar.hidden = !(picking && picked.length >= 2);
      cgo.textContent = cgo.getAttribute('data-tpl').replace('{n}', String(picked.length));
      cgo.setAttribute('href', D.compareUrl(picked));
    };
    ctog.addEventListener('click', function () {
      picking = !picking;
      if (!picking) { picked = []; D.cmpSave(picked); }
      paint();
    });
    listPanel.addEventListener('click', function (ev) {
      if (!picking) return;
      var row = ev.target.closest(ROWS);
      if (!row) return;
      ev.preventDefault();
      var id = row.getAttribute('data-id'), i = picked.indexOf(id);
      if (i >= 0) picked.splice(i, 1); else if (picked.length < cmax) picked.push(id);
      D.cmpSave(picked);
      paint();
    });
    paint();
  }

  /* Căn đã lưu (BROKERKHO-SHORTLIST, 04/12): dòng «Căn đã lưu ({n})» hiện khi đã lưu ít nhất một căn đang có trên trang; chạm mở bảng
   * liệt kê đúng các dòng căn đó (bản sao dòng của trang). MASKMANY 10/12: nút chính «Đặt lịch xem» sang trang /s/ của các căn
   * đó (MData.askMany), nút phụ «Mở trong Telegram» chuyển danh sách sang bot khách (MData.handoff). */
  var sopen = $('[data-saved-open]', listPanel), ssheet = $('[data-saved-sheet]');
  if (sopen && ssheet) {
    var rowsById = {};
    $$('template[data-ft-rows]', listPanel).forEach(function (t) {
      $$('.v3-lr', t.content).forEach(function (r) { rowsById[r.getAttribute('data-id')] = r; });
    });
    $$('.v3-lr', listPanel).forEach(function (r) { rowsById[r.getAttribute('data-id')] = r; });
    var savedIds = function () { return D.savedLoad().filter(function (id) { return rowsById[id]; }); };
    var slist = $('[data-saved-list]', ssheet), stg = $('[data-saved-tg]', ssheet);
    var sbook = $('[data-saved-book]', ssheet), smax = $('[data-saved-max]', ssheet);
    var spaint = function () {
      var ids = savedIds();
      sopen.hidden = !ids.length;
      if (smax) smax.hidden = ids.length <= Number(smax.getAttribute('data-max') || 5);
      sopen.lastChild.textContent = sopen.getAttribute('data-tpl').replace('{n}', String(ids.length));
      return ids;
    };
    sopen.addEventListener('click', function () {
      var ids = spaint();
      slist.textContent = '';
      ids.forEach(function (id) {
        var c = rowsById[id].cloneNode(true);
        c.hidden = false; c.classList.toggle('is-picked', false); c.setAttribute('aria-pressed', 'false');
        slist.appendChild(c);
      });
      ssheet.hidden = false;
    });
    ssheet.addEventListener('click', function (ev) {
      var t = ev.target;
      if (t === ssheet || t.closest('[data-close]')) { ssheet.hidden = true; return; }
      if (sbook && t.closest('[data-saved-book]')) {
        sbook.disabled = true;
        D.askMany(savedIds()).catch(function () { sbook.disabled = false; });
        return;
      }
      if (stg && t.closest('[data-saved-tg]')) {
        stg.disabled = true;
        D.handoff(savedIds()).catch(function () { stg.disabled = false; });
      }
    });
    document.addEventListener('keydown', function (ev) { if (ev.key === 'Escape') ssheet.hidden = true; });
    spaint();
  }

  /* LISTINGREPORT L2 (3.8): thẻ căn có >= 50% trong màn hình liên tục >= 1 giây thì tính là «đã hiện»; gom mã căn, gửi khi trang ẩn
   * (visibilitychange / pagehide) qua MData.seen. Trình duyệt không có IntersectionObserver thì không gửi gì. */
  if (typeof IntersectionObserver === 'function' && D.seen) {
    var shownIds = [], timers = {};
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        var id = en.target.getAttribute('data-id');
        if (!id) return;
        if (en.isIntersecting && en.intersectionRatio >= 0.5) {
          if (!timers[id] && shownIds.indexOf(id) < 0) timers[id] = setTimeout(function () { shownIds.push(id); timers[id] = 0; }, 1000);
        } else if (timers[id]) { clearTimeout(timers[id]); timers[id] = 0; }
      });
    }, { threshold: [0, 0.5, 1] });
    $$(ROWS, listPanel).forEach(function (r) { io.observe(r); });
    var flushSeen = function () { if (shownIds.length) { D.seen(shownIds.splice(0, 50)); } };
    document.addEventListener('visibilitychange', function () { if (document.visibilityState === 'hidden') flushSeen(); });
    window.addEventListener('pagehide', flushSeen);
  }

  apply();
  setTab(D.tabFromHash());
})();
