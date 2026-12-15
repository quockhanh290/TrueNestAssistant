/* TrueNest v3 - KHACH THUE: Nhu cau thue (/request/:id) va Kho can khop (/kho/:id), mau 28/11 man 05, 05b, 13.
 * Logic + API giu nguyen v2 pages-request.js / pages-kho.js. Form dung chung TrueNestForms (dirty, loi theo o, nut day),
 * chi doi khung: the tom tat v3 o dau, khung form gan lop r3 de CSS v3 ve lai o nhap + chip. */
(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI,
    Forms = root.TrueNestForms, R = root.TrueNestR3;
  var esc = R.esc, ic = R.ic, fill = R.fill;

  /* RFREE (Khanh duyet 09/12, mau A): o nhieu dong luon hien o cuoi khoi More detail, sau chip Mong muon them. */
  function freeTextField(t) {
    return { name: 'free_text', label: t.edit_free_label, type: 'textarea', rows: 3, maxlength: 500, placeholder: t.edit_free_hint, hint: t.edit_free_note };
  }
  /* Bo dem 0/500 duoi o; cau ghi chu nam duoi cung (duoi loi tu choi neu co). */
  function dressFree(el) {
    var row = el.querySelector('[data-row="free_text"]'), area = row && row.querySelector('textarea');
    if (!area || row.querySelector('[data-free-count]')) return;
    var count = document.createElement('div'), hint = row.querySelector('[data-hint="free_text"]'), err = row.querySelector('[data-err="free_text"]');
    count.className = 'r3-count'; count.setAttribute('data-free-count', '');
    function sync() { count.textContent = area.value.length + '/500'; }
    sync(); area.addEventListener('input', sync);
    area.insertAdjacentElement('afterend', count);
    if (hint && err) err.insertAdjacentElement('afterend', hint);
  }
  /* PTYPE2 15/12: Loai nha chon nhieu; "any" la gia tri loai tru (bo het = Loai nao cung duoc), may chu nhan danh sach rong = khong loc. */
  var ANY = 'any';
  function typesStart(f) {
    var list = (f.property_types || []).length ? f.property_types : (f.property_type ? [f.property_type] : []);
    return list.length ? list.slice() : [ANY];
  }
  function typesOut(values) {
    return (values.property_types || []).filter(function (v) { return v !== ANY; });
  }
  function typeOptions(options, t) {
    return [[ANY, t.edit_property_any]].concat(pairs(options.property_types, function (v) { return t['edit_property_' + v] || v; }));
  }
  function pairs(values, label) {
    return (values || []).map(function (value) { return [value, label(value)]; });
  }
  function dots(used, total) {
    var out = '';
    for (var i = 0; i < total; i += 1) out += '<i class="r3-dot' + (i < used ? ' r3-dot--on' : '') + '"></i>';
    return '<span class="r3-dots" aria-hidden="true">' + out + '</span>';
  }

  /* ---------- RENTMAP 08/12: o Khu vuc = ghim mot diem tren anh ban do tinh + ban kinh (mau ui/mock-rentmap-2026-12-08 06/07).
   * Khong con chip quan. Diem chi giu lam tron ~110 m (may chu lam tron lai). May chu doi ghim + ban kinh thanh mot cau
   * cho cung bo doc AI nhu doc nhu cau go, tra ve cac quan de dien o "areas" (an) ben duoi.
   * API: API.renterNearMap / renterNearTap / renterNearSearch / renterNearRead; nen tang: PF.canLocate / PF.getLocation
   * (LocationManager chi khi isVersionAtLeast('8.0'), may cu thi PF.canLocate() = false va nut bi an). Chua co thi o nay tu an. ---------- */
  var NEAR_CSS = '[data-near-host]{display:block;box-sizing:border-box;background:var(--b-surface);border-radius:var(--r-card,20px);padding:14px 16px;margin:12px 0 0;min-width:0}.r3-near{display:block;margin:0;min-width:0}.r3-near__h{font:500 14px/20px var(--f-body);color:var(--b-ink-2);margin:0 0 4px}.r3-near__h+.r3-near__row,.r3-near__row+.r3-near__h{margin-top:12px}' +
    '.r3-near .r3-near__p{font:400 13px/18px var(--f-body);color:var(--b-ink-3);margin:0 0 8px}' +
    '.r3-near__q{width:100%;box-sizing:border-box;min-height:44px;padding:0 12px;border:1px solid var(--b-line);border-radius:14px;background:var(--b-bg);color:var(--b-ink);font:400 16px/22px var(--f-body)}' +
    '.r3-near__res{list-style:none;margin:4px 0 0;padding:0}.r3-near .r3-near__res button{display:block;width:100%;text-align:left;min-height:44px;padding:8px 12px;border:0;border-bottom:1px solid var(--b-line);background:var(--b-surface);color:var(--b-ink);font:400 14px/20px var(--f-body)}' +
    '.r3-near__map{position:relative;border-radius:14px;overflow:hidden;border:1px solid var(--b-line);aspect-ratio:1/1;background:var(--b-surface-2);margin:8px 0;touch-action:manipulation}' +
    '.r3-near__map[data-near-map]>img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;user-select:none}' +
    '.r3-near__map[data-near-map]>svg{position:absolute;inset:0;width:100%;height:100%;pointer-events:none}' +
    '.r3-near__gm{position:absolute;inset:0}' +
    '.r3-near__pin{position:absolute;width:16px;height:16px;margin:-8px 0 0 -8px;border-radius:50%;background:var(--b-primary);border:2px solid var(--b-on-primary);box-shadow:0 1px 4px var(--b-line)}' +
    '.r3-near__row{display:flex;flex-wrap:wrap;gap:8px;margin:6px 0}' +
    '.r3-near .r3-near__chip,.r3-near .r3-near__loc{min-height:44px;padding:0 16px;display:inline-flex;align-items:center;justify-content:center;gap:8px;border-radius:999px;border:1px solid var(--b-line);background:var(--b-surface);color:var(--b-ink);font:500 14px/20px var(--f-body);user-select:none}' +
    '.r3-near .r3-near__loc svg{width:18px;height:18px;flex:none;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}' +
    '.r3-near .r3-near__chip[aria-pressed="true"]{background:var(--b-primary);color:var(--b-on-primary);border-color:var(--b-primary)}.r3-near .r3-near__chip:disabled{opacity:.5}' +
    '.r3-near__oth{width:96px;min-height:44px;box-sizing:border-box;padding:0 12px;border:1px solid var(--b-line);border-radius:12px;background:var(--b-surface);color:var(--b-ink);font:400 15px/20px var(--f-num)}' +
    '.r3-near .r3-near__msg{font:400 14px/20px var(--f-body);color:var(--b-ink-2);margin:6px 0}.r3-near .r3-near__msg--bad{color:var(--b-urgent)}' +
    '.r3-near .r3-near__x{border:0;background:none;color:var(--b-link);font:500 14px/20px var(--f-body);min-height:44px;padding:0 4px}';
  var KM = { ru: 'км', zh: '公里' };
  var LOC_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><line x1="2" x2="5" y1="12" y2="12"/><line x1="19" x2="22" y1="12" y2="12"/><line x1="12" x2="12" y1="2" y2="5"/><line x1="12" x2="12" y1="19" y2="22"/><circle cx="12" cy="12" r="7"/></svg>';
  function kmLabel(n, lang) { return String(n).replace('.', lang === 'vi' || lang === 'ru' ? ',' : '.') + ' ' + (KM[lang] || 'km'); }
  function parseKm(raw) {
    var t = String(raw == null ? '' : raw).trim().toLowerCase().replace(/\s*(km|公里|км)$/, '').replace(',', '.');
    if (!/^\d{1,2}(\.\d{1,2})?$/.test(t)) return null;
    var n = Number(t);
    return n >= 0.5 && n <= 10 && Math.abs(n * 2 - Math.round(n * 2)) < 1e-9 ? n : null;
  }
  /* RFORM5 09/12: ban do tai cham vi chuoi noi tiep texts -> draft -> mapmode -> gmap-near.js -> Google (moi buoc doi buoc truoc, moi buoc mot vong mang).
   * warmNear() chay ngay luc vao man (song song voi texts/draft): hoi mapmode + nap gmap-near.js cung luc; mapmode tra dynamic thi nap luon script Google
   * (chua dung `new google.maps.Map` nen chua tinh luot tai cua Google). Giu dung luat cu: mapmode khong tra dynamic thi khong co mang nao toi Google.
   * createNear lay lai ket qua mapmode da hoi (mot lan, trong 60 s) thay vi hoi lai, nen so luot dem o may chu khong tang them. */
  var warm = { mode: null, at: 0 }, scriptWait = null;
  function nearScript(done) {
    if (root.TrueNestGmapNear) { done(true); return; }
    if (scriptWait) { scriptWait.push(done); return; }
    scriptWait = [done];
    var s = root.document.createElement('script'), lazy = root.document.querySelector('meta[name="tn-lazy-gmap-near"]');
    s.src = (lazy && lazy.content) || '/static/v3/gmap-near.js';
    function end(ok) { var list = scriptWait; scriptWait = null; list.forEach(function (fn) { fn(ok); }); }
    s.onload = function () { end(true); }; s.onerror = function () { end(false); };
    root.document.head.appendChild(s);
  }
  function warmNear() {
    if (typeof API.renterNearMapMode !== 'function' || (warm.mode && Date.now() - warm.at < 60000)) return;
    warm.at = Date.now();
    nearScript(function () { /* chi nap san, cho mapmode */ });
    warm.mode = API.renterNearMapMode();
    warm.mode.then(function (m) {
      if (m && m.mode === 'dynamic' && m.key) nearScript(function (ok) { if (ok && root.TrueNestGmapNear) root.TrueNestGmapNear.load(m.key, function () { /* san sang cho createNear */ }); });
    }, function () { /* createNear tu xu ly loi khi hoi lai */ });
  }
  function nearMode() {
    var p = warm.mode; warm.mode = null;
    return p && Date.now() - warm.at < 60000 ? p : API.renterNearMapMode();
  }
  function createNear(host, o) {
    var t = o.t, lang = o.lang, state = { map: 'loading', pin: null, km: o.km || 2, other: false, msg: '', bad: false, results: [] }, alive = true, seq = 0;
    if (!root.document.getElementById('r3-near-css')) {
      var st = root.document.createElement('style'); st.id = 'r3-near-css'; st.textContent = NEAR_CSS; root.document.head.appendChild(st);
    }
    var canMap = typeof API.renterNearMap === 'function' && typeof API.renterNearRead === 'function';
    var canLocate = !!(PF.canLocate && PF.canLocate() && PF.getLocation);
    if (o.value) state.pin = { x: o.value.x, y: o.value.y, near: o.value, lat: o.value.lat, lon: o.value.lon };
    function say(msg, bad) {
      state.msg = msg; state.bad = !!bad;
      /* RENTMAP-FIX2 09/12: chi doi dong thong bao tai cho; ve lai ca o (innerHTML) thi ban do Google bi go ra gan lai moi lan. */
      var el = host.querySelector ? host.querySelector('[data-near-msg]') : null;
      if (!el) { paint(); return; }
      el.textContent = state.msg || (state.pin ? '' : t('near_unpinned'));
      el.className = 'r3-near__msg' + (state.bad ? ' r3-near__msg--bad' : '');
    }
    function fail(error, key) {
      if (error && error.status === 401) { if (o.onSession) o.onSession(error); return; }
      say((error && error.data && error.data.text) || t(key || 'edit_error_network'), true);
    }
    function paint() {
      if (!alive) return;
      var m = state.map, chips = [1, 2, 3].map(function (n) {
        return '<button type="button" class="r3-near__chip" data-km="' + n + '" aria-pressed="' + (!state.other && state.km === n) + '"' + (state.pin ? '' : ' disabled') + '>' + esc(kmLabel(n, lang)) + '</button>';
      }).join('') + '<button type="button" class="r3-near__chip" data-other aria-pressed="' + state.other + '"' + (state.pin ? '' : ' disabled') + '>' + esc(t('near_btn_other')) + '</button>';
      var mapHtml = m === 'loading' ? '<div class="r3-sk" data-near-state="loading"></div>' :
        (m && m.dynamic ? '<div class="r3-near__map" data-near-gmap-slot></div>' : m && m.url ? '<div class="r3-near__map" data-near-map><img alt="" src="' + esc(m.url) + '">' +
          (state.pin ? '<svg viewBox="0 0 100 100" aria-hidden="true"><circle cx="' + state.pin.x + '" cy="' + state.pin.y + '" r="' + (state.km * 1000 / m.m_per_pct) + '" fill="var(--b-primary)" fill-opacity=".14" stroke="var(--b-primary)" stroke-width=".6"/></svg><i class="r3-near__pin" style="left:' + state.pin.x + '%;top:' + state.pin.y + '%"></i>' : '') + '</div>' :
          '<p class="r3-near__msg r3-near__msg--bad" data-near-state="map-missing">' + esc(t('near_map_missing')) + '</p>');
      var list = state.results.length ? '<ul class="r3-near__res">' + state.results.map(function (p, i) { return '<li><button type="button" data-place="' + i + '">' + esc(p.name) + '</button></li>'; }).join('') + '</ul>' : '';
      host.innerHTML = '<div class="r3-near" data-r3-near><div class="r3-near__h">' + esc(t('edit_field_areas')) + (o.badge ? '<span class="r3-reqb">' + esc(o.badge) + '</span>' : '') + '</div><p class="r3-near__p">' + esc(t('near_hint')) + '</p>' + (o.chips ? o.chips() : '') +
        '<input class="r3-near__q" type="search" data-near-q autocomplete="off" placeholder="' + esc(t('near_search_ph')) + '">' + list + mapHtml +
        (canLocate ? '<div class="r3-near__row"><button type="button" class="r3-near__loc" data-near-loc>' + LOC_ICON + '<span>' + esc(t('near_use_location')) + '</span>' + '</button></div>' : '') +
        '<div class="r3-near__h">' + esc(t('near_radius_label')) + '</div><div class="r3-near__row">' + chips +
        (state.other ? '<input class="r3-near__oth" data-near-oth type="text" inputmode="decimal" autocomplete="off" placeholder="' + esc(t('near_other_ph')) + '">' : '') + '</div>' +
        '<p class="r3-near__msg' + (state.bad ? ' r3-near__msg--bad' : '') + '" role="status" data-near-msg>' + esc(state.msg || (state.pin ? '' : t('near_unpinned'))) + '</p>' +
        (state.pin ? '<button type="button" class="r3-near__x" data-near-clear>' + esc(t('near_clear')) + '</button>' : '') + '</div>';
      attachGm();
    }
    /* Ban do dong (Google, keo-phong): phan tu giu nguyen qua cac lan ve lai, chi duoc chuyen vao o giu cho. */
    var gm = null, gmEl = null, gmKey = '';
    function attachGm() {
      if (!gm) return;
      var slot = host.querySelector ? host.querySelector('[data-near-gmap-slot]') : null;
      if (slot && gmEl) slot.appendChild(gmEl);
      var p = state.pin, key = p && p.lat != null ? [p.lat, p.lon, state.km].join('|') : '';
      if (key === gmKey) return;
      gmKey = key;
      if (key) gm.setPin(p.lat, p.lon, state.km * 1000, true); else gm.clear();
    }
    function useStatic() {
      if (gm) { gm.destroy(); gm = null; gmEl = null; gmKey = ''; }
      state.map = 'loading'; paint();
      if (!canMap) { state.map = null; paint(); return; }
      API.renterNearMap(lang).then(function (res) { if (!alive) return; state.map = res && res.map || null; paint(); },
        function (error) { if (!alive) return; state.map = null; if (error && error.status === 401 && o.onSession) o.onSession(error); else paint(); });
    }
    function useDynamic() {
      if (typeof API.renterNearMapMode !== 'function') { useStatic(); return; }
      nearMode().then(function (m) {
        if (!alive) return;
        if (!m || m.mode !== 'dynamic' || !m.key) { useStatic(); return; }
        function go(ok) {
          if (!alive) return;
          if (!ok || !root.TrueNestGmapNear) { useStatic(); return; }
          root.TrueNestGmapNear.load(m.key, function (ok) {
            if (!alive) return;
            if (!ok) { useStatic(); return; }
            root.TrueNestGmapNear.onAuthFailure(function () { if (alive && gm) useStatic(); });
            gmEl = root.document.createElement('div'); gmEl.className = 'r3-near__gm';
            state.map = { dynamic: true }; paint();
            /* RENTERFIX 12/12: Google dung ban do loi (nem loi) thi roi ve anh tinh, khong de o trong. */
            try {
              gm = root.TrueNestGmapNear.create(gmEl, { center: m.center || [16.04435, 108.20265], zoom: 13,
                onPick: function (lat, lon) { read({ lat: lat, lon: lon }); } });
            } catch (e) { gm = null; gmEl = null; useStatic(); return; }
            if (!gm) { gmEl = null; useStatic(); return; }
            attachGm();
          });
        }
        nearScript(go);
      }, function (error) { if (alive && error && error.status === 401 && o.onSession) o.onSession(error); else if (alive) useStatic(); });
    }
    function read(point) {
      var mine = ++seq;
      /* RENTMAP-FIX2 09/12: ghim + vong hien ngay, khong cho may chu. Diem moi: chua khung lai, may chu tra diem lam tron thi
       * attachGm ve lai + khung. Chi doi ban kinh (cung diem): khung ngay, may chu tra cung diem thi khong ve lai. */
      if (gm) {
        var same = !!(state.pin && state.pin.lat === point.lat && state.pin.lon === point.lon);
        gm.setPin(point.lat, point.lon, state.km * 1000, same); gmKey = [point.lat, point.lon, state.km].join('|');
      }
      say(t('edit_loading') || '', false);
      API.renterNearRead({ lat: point.lat, lon: point.lon, radius_km: state.km }).then(function (res) {
        if (!alive || mine !== seq) return;
        state.pin = { x: res.frame.x, y: res.frame.y, near: res.near, lat: res.near.lat, lon: res.near.lon };
        state.msg = t('near_pinned').replace('[[km]]', kmLabel(state.km, lang)); state.bad = false; state.results = [];
        if (PF.haptic && PF.haptic.success) PF.haptic.success();
        o.onPick(res.near, res.areas || [], res.frame); paint();
      }, function (error) { if (alive && mine === seq) { fail(error, 'near_outside'); gmKey = null; attachGm(); } });
    }
    function radius(km) { state.km = km; if (state.pin && state.pin.lat != null) read(state.pin); else paint(); }
    host.addEventListener('click', function (e) {
      var xr = e.target.closest ? e.target.closest('[data-area-x]') : null;
      if (xr && o.onChipX) { o.onChipX(xr.getAttribute('data-area-x')); return; }
      var el = e.target.closest ? e.target.closest('[data-km],[data-other],[data-near-loc],[data-near-clear],[data-place],[data-near-map]') : null;
      if (!el) return;
      if (el.hasAttribute('data-km')) { state.other = false; if (PF.haptic && PF.haptic.select) PF.haptic.select(); radius(Number(el.getAttribute('data-km'))); }
      else if (el.hasAttribute('data-other')) { state.other = true; paint(); var i = host.querySelector('[data-near-oth]'); if (i) i.focus(); }
      else if (el.hasAttribute('data-near-clear')) { seq += 1; state.pin = null; state.msg = ''; paint(); o.onClear(); }
      else if (el.hasAttribute('data-place')) { var p = state.results[Number(el.getAttribute('data-place'))]; if (p) read({ lat: p.lat, lon: p.lon }); }
      else if (el.hasAttribute('data-near-loc')) {
        say(t('near_locating'), false);
        PF.getLocation(function (error, point) { if (!alive) return; if (error || !point) say(t('near_loc_denied'), true); else read(point); });
      } else if (el.hasAttribute('data-near-map')) {
        var r = el.getBoundingClientRect(), x = (e.clientX - r.left) / r.width * 100, y = (e.clientY - r.top) / r.height * 100;
        API.renterNearTap(x, y).then(function (pt) { if (alive) read(pt); }, function (error) { if (alive) fail(error); });
      }
    });
    host.addEventListener('change', function (e) {
      if (!e.target.hasAttribute || !e.target.hasAttribute('data-near-oth')) return;
      var km = parseKm(e.target.value);
      if (km == null) { say(t('near_radius_error'), true); return; }
      radius(km);
    });
    var timer = null;
    host.addEventListener('input', function (e) {
      if (!e.target.hasAttribute || !e.target.hasAttribute('data-near-q') || typeof API.renterNearSearch !== 'function') return;
      var q = e.target.value; root.clearTimeout(timer);
      timer = root.setTimeout(function () {
        API.renterNearSearch(q).then(function (res) {
          if (!alive) return;
          state.results = (res && res.places) || []; var keep = q; paint();
          var box = host.querySelector('[data-near-q]'); if (box) { box.value = keep; box.focus(); }
          if (!state.results.length && q.length > 1) say(t('near_search_none'), false);
        }, function (error) { if (alive) fail(error); });
      }, 250);
    });
    paint();
    useDynamic();
    return { repaint: paint, destroy: function () { alive = false; root.clearTimeout(timer); if (gm) { gm.destroy(); gm = null; } } };
  }

  root.TrueNestR3Near = { create: createNear, parseKm: parseKm };   /* thu tu tu cua tests/test_rentmap_08_12.py (node) */


  /* ---------- RCREATE 09/12 (Khanh duyet mau renter-create-09-12): /request/new = Tao nhu cau thue trong mini app.
   * 3 muc bat buoc (ngan sach toi da, phong ngu, khu vuc, moi muc mot the co nhan «Bat buoc»), «Them cho sat hon · tuy chon» gop
   * phan con lai. Nhap cua bot dien san. Gui = cung duong voi nut Gui cua bot (may chu: submit_draft). Du 4 trang thai + thieu truong. ---------- */
  App.route('/request/new', '', function (ctx) {
    var data = null, formPage = null, alive = true, publicTexts = {}, nearCur = null, nearView = null, moreOpen = false, openId = '';
    function text(key) { return data && data.texts && data.texts[key] || publicTexts[key] || ''; }
    function shell(kind, body) {
      ctx.el.innerHTML = R.page('data-create-state="' + esc(kind) + '"', body, text('create_title'));
      R.bindState(ctx.el, load);
      var open = ctx.el.querySelector('[data-create-open]');
      if (open) open.addEventListener('click', function () { App.go('/request/' + open.getAttribute('data-create-open')); });
      App.refreshChrome();
    }
    function sessionState() {
      shell('expired', R.state('expired', { title: text('edit_expired_title') || text('edit_session_expired'), body: text('edit_expired_title') ? text('edit_session_expired') : '', action: text('edit_open_bot') || text('renter_reopen_bot') || text('hub_open_bot'), actionKind: 'open' }));
    }
    function bedroomLabel(value) { return /^\d+\+$/.test(String(value)) ? String(value) : value === 'studio' ? text('edit_bedroom_studio') : String(value); }
    function bedsMoreCfg(t, options) {
      var list = (options && options.bedrooms_more) || ['4+', '5+', '6+', '7+'];
      return { main: '4+', options: list.map(function (v) { return [v, v === '7+' ? '7+' : v.replace('+', '')]; }),
        title: t.beds_more_title || '', note: function (n) { return String(t.beds_more_note || '').replace(/\[\[n\]\]/g, n); },
        mainLabel: function (v) { return v; } };
    }
    function chipsOf(options, label) { return pairs(options || [], label); }
    function areaChips() {
      var list = (formPage && formPage.values().areas) || [];
      if (!list.length) return '';
      return '<div class="r3-near__row" data-create-areas>' + list.map(function (name) {
        return '<button type="button" class="r3-near__chip r3-near__chip--x" data-area-x="' + esc(name) + '" aria-pressed="true">' + esc(name) + ' <span aria-hidden="true">×</span></button>';
      }).join('') + '</div>';
    }
    function dressNear() {
      ['areas', 'near'].forEach(function (name) { var row = ctx.el.querySelector('[data-row="' + name + '"]'); if (row) row.hidden = true; });
      var anchor = ctx.el.querySelector('[data-row="near"]');
      if (!anchor || ctx.el.querySelector('[data-near-host]')) return;
      var host = root.document.createElement('div'); host.setAttribute('data-near-host', ''); host.setAttribute('data-create-area', '');
      var group = anchor.closest ? anchor.closest('.tn-fg') : null;
      if (group && group.parentNode) group.insertAdjacentElement('afterend', host); else anchor.insertAdjacentElement('beforebegin', host);
      if (nearView) nearView.destroy();
      nearView = createNear(host, {
        t: text, lang: data.lang || 'vi', value: nearCur, km: nearCur ? nearCur.radius_m / 1000 : 2,
        badge: text('create_required'), chips: areaChips,
        onChipX: function (name) {
          var rest = ((formPage.values().areas) || []).filter(function (x) { return x !== name; });
          formPage.set('areas', rest); if (nearView) nearView.repaint();
        },
        onPick: function (near, areas, frame) {
          nearCur = Object.assign({}, near, frame || {});
          formPage.set('near', JSON.stringify(near));
          if (areas && areas.length) formPage.set('areas', areas);
          if (nearView) nearView.repaint();
        },
        onClear: function () { nearCur = null; formPage.set('near', ''); },
        onSession: function (error) { formPage.setSessionError(error); }
      });
    }
    /* Ngan sach: hang chip nhanh 5/8/10/15/20/30 trieu phia tren o nhap; chip sang theo gia tri o nhap. */
    function dressBudget() {
      var row = ctx.el.querySelector('[data-row="max_price"]'), input = row && row.querySelector('input');
      if (!input || row.querySelector('[data-create-quick]')) return;
      var quick = (data.options && data.options.budget_quick) || [5, 8, 10, 15, 20, 30];
      var bar = root.document.createElement('div'); bar.className = 'seg'; bar.setAttribute('data-create-quick', '');
      bar.innerHTML = quick.map(function (n) { return '<button type="button" data-quick="' + n + '" aria-pressed="false">' + esc(String(n)) + ' ' + esc(text('edit_unit_million') || 'tr') + '</button>'; }).join('');
      var lb = row.querySelector('.tn-fr__lb'); (lb || row).insertAdjacentElement('afterend', bar);
      function sync() {
        var n = Forms.moneyParse(input.value).n;
        Array.prototype.forEach.call(bar.querySelectorAll('button'), function (b) { b.setAttribute('aria-pressed', String(isFinite(n) && n === Number(b.getAttribute('data-quick')) * 1000000)); });
      }
      bar.addEventListener('click', function (e) {
        var b = e.target.closest && e.target.closest('[data-quick]'); if (!b) return;
        input.value = Forms.moneyFormat(Number(b.getAttribute('data-quick')) * 1000000);
        input.dispatchEvent(new root.Event('input', { bubbles: true })); input.dispatchEvent(new root.Event('change', { bubbles: true }));
        if (PF.haptic && PF.haptic.select) PF.haptic.select(); sync();
      });
      input.addEventListener('input', sync); input.addEventListener('change', sync); sync();
    }
    function badge(rowName) {
      var lb = ctx.el.querySelector('[data-row="' + rowName + '"] .tn-fr__lb');
      if (lb && !lb.querySelector('.r3-reqb')) lb.insertAdjacentHTML('beforeend', '<span class="r3-reqb">' + esc(text('create_required')) + '</span>');
    }
    function dressMoveIn() {
      var row = ctx.el.querySelector('[data-row="move_in"]'), input = row && row.querySelector('input[name="move_in"]');
      if (!input || row.querySelector('[data-r3-date]')) return;
      var box = root.document.createElement('div'), label = root.document.createElement('span');
      box.className = 'r3-dfield'; box.setAttribute('data-r3-date', ''); box.setAttribute('role', 'button'); box.tabIndex = 0;
      box.innerHTML = ic('calendar', '', 20); box.appendChild(label);
      function sync() {
        var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(input.value || '').trim());
        label.textContent = m ? m[3] + '/' + m[2] + '/' + m[1] : 'dd/mm/yyyy'; box.classList.toggle('is-empty', !m);
      }
      sync(); input.addEventListener('input', sync); input.addEventListener('change', sync);
      input.insertAdjacentElement('afterend', box);
    }
    /* «Them cho sat hon · tuy chon»: the cuoi thu gon, bam de mo. */
    function dressMore() {
      var groups = ctx.el.querySelectorAll('.tn-fg'), last = groups[groups.length - 1];
      if (!last || ctx.el.querySelector('[data-create-more]')) return;
      var btn = root.document.createElement('button'); btn.type = 'button'; btn.className = 'r3-more-card'; btn.setAttribute('data-create-more', '');
      btn.setAttribute('aria-expanded', String(moreOpen));
      btn.innerHTML = '<b>' + esc(text('create_more_title')) + '</b><span>' + esc(text('create_optional')) + ' ' + (moreOpen ? '⌃' : '›') + '</span>';
      last.hidden = !moreOpen; last.setAttribute('data-create-more-body', '');
      btn.addEventListener('click', function () {
        moreOpen = !moreOpen; last.hidden = !moreOpen; btn.setAttribute('aria-expanded', String(moreOpen));
        btn.lastChild.textContent = text('create_optional') + ' ' + (moreOpen ? '⌃' : '›');
      });
      last.insertAdjacentElement('beforebegin', btn);
    }
    function dress() {
      var form = ctx.el.querySelector('.tn-form');
      if (form && !form.hasAttribute('data-r3')) {
        form.classList.add('r3'); form.setAttribute('data-r3', ''); form.setAttribute('data-create-state', 'form');
        if (!ctx.el.querySelector('[data-page-header]')) form.insertAdjacentHTML('beforebegin', UI.pageHeader(text('create_title')));
      }
      badge('max_price'); badge('accepted_bedrooms');
      dressBudget(); dressMoveIn(); dressNear(); dressMore(); dressFree(ctx.el);
    }
    function money(value) {
      if (value === '' || value == null) return null;
      var parsed = Forms.moneyParse(value).n;
      return isFinite(parsed) ? Math.round(parsed) : null;
    }
    function build(values) {
      var out = {}, m = money(values.max_price), mn = money(values.min_price);
      if (m != null) out.max_price = m;
      if (mn != null) out.min_price = mn;
      if ((values.accepted_bedrooms || []).length) out.accepted_bedrooms = values.accepted_bedrooms.map(function (v) { return /^\d+$/.test(String(v)) ? Number(v) : v; });
      if ((values.areas || []).length) out.areas = values.areas;
      var pin = nearValue(values.near); if (pin) out.near = pin;
      if (values.move_in) out.move_in = values.move_in;
      if (values.lease_months) out.lease_months = Number(values.lease_months);
      if (values.furnishing) out.furnishing = values.furnishing;
      if (values.pets) out.pets = values.pets;
      if ((values.softreq_keys || []).length) out.softreq_keys = values.softreq_keys;
      if (typesOut(values).length) out.property_types = typesOut(values);
      if (String(values.free_text || '').trim()) out.free_text = String(values.free_text).trim().slice(0, 500);   /* RFREE: may chu tu do; may chu cat 500 + xet lac de */
      return out;
    }
    function nearValue(raw) {
      if (!raw) return null;
      try { return typeof raw === 'string' ? JSON.parse(raw) : raw; } catch (ignore) { return null; }
    }
    /* Thieu muc bat buoc: bao ngay o may khach (cung dang loi may chu tra), khong goi mang. */
    function missingError(changes) {
      var need = [];
      if (changes.max_price == null) need.push('max_price');
      if (!changes.accepted_bedrooms) need.push('accepted_bedrooms');
      if (!changes.areas && !changes.near) need.push('areas');
      if (!need.length) return null;
      var msg = text('edit_err_required');
      return { status: 400, code: 'bad_field', data: { error: 'bad_field', fields: need.map(function (f) { return { field: f === 'areas' ? 'near' : f, reason: 'required', error_vi: msg }; }), text: text('edit_invalid') } };
    }
    function areaRequiredHint(on) {
      var msg = ctx.el.querySelector('[data-create-area] [data-near-msg]');
      if (msg) { msg.textContent = on ? text('edit_err_required') : msg.textContent; msg.classList.toggle('r3-near__msg--bad', !!on); }
    }
    function mountForm() {
      var t = data.texts, options = data.options, f = data.fields || {};
      var initial = {
        max_price: f.max_price == null ? '' : Forms.moneyFormat(f.max_price), min_price: f.min_price == null ? '' : Forms.moneyFormat(f.min_price),
        accepted_bedrooms: f.accepted_bedrooms || [], areas: f.areas || [], near: f.near ? JSON.stringify(f.near) : '',
        move_in: f.move_in || '', lease_months: f.lease_months == null ? null : (Number(f.lease_months) < 6 ? 3 : Number(f.lease_months) < 12 ? 6 : 12),
        furnishing: f.furnishing || '', pets: f.pets == null ? null : f.pets, softreq_keys: f.softreq_keys || [], property_types: typesStart(f), free_text: f.free_text || ''
      };
      nearCur = f.near ? Object.assign({}, f.near, data.near_frame || {}) : null;
      formPage = Forms.create(ctx, {
        renter: true, header: function () {
          return '<p class="r3-lede" data-create-intro>' + esc(t.create_intro) + '</p>' +
            (data.prefilled ? '<div class="r3-banner r3-mt8" role="status" data-create-prefilled>' + ic('check', '', 18) + '<span>' + esc(t.create_prefilled) + '</span></div>' : '');
        },
        changedText: '', title: t.create_title, sub: '', mainText: t.create_send,
        texts: Object.assign({}, t, {
          form_invalid_title: t.edit_invalid, form_invalid_help: '', form_save_failed: t.edit_form_save_failed, form_error_generic: t.edit_form_error_generic,
          form_network_title: t.edit_error_network, form_network_text: t.edit_error_network
        }),
        values: initial, requireChange: false, showChanged: false,
        sections: [
          { title: '', fields: [{ name: 'max_price', label: t.create_budget_max, type: 'money' }] },
          { title: '', fields: [{ name: 'accepted_bedrooms', label: t.edit_field_bedrooms, type: 'chips', multi: true, options: pairs(options.accepted_bedrooms, bedroomLabel), bedsMore: bedsMoreCfg(t, options) }] },
          { title: '', fields: [{ name: 'areas', label: t.edit_field_areas, type: 'chips', multi: true, options: pairs(options.areas, function (v) { return v; }) },
            { name: 'near', label: '', type: 'text' }] },
          { title: '', fields: [{ name: 'move_in', label: t.edit_field_move_in, type: 'date', hint: ' ' }] },
          { title: '', fields: [
            { name: 'min_price', label: t.edit_field_min_price || t.edit_min_short, type: 'money' },   /* RFORM5: «Ngan sach toi thieu» (chu da duyet) thay «Toi thieu» tran, khong ro cai gi */
            { name: 'lease_months', label: t.edit_field_lease, type: 'chips', options: pairs(options.lease_months, function (v) { return t['edit_lease_' + v]; }) },
            { name: 'furnishing', label: t.edit_field_furnishing, type: 'chips', options: pairs(options.furnishing, function (v) { return t['edit_furn_' + v]; }) },
            { name: 'pets', label: t.edit_field_pets, type: 'chips', noClear: true, options: [['allowed', t.edit_pets_yes], ['none', t.edit_pets_no]] },
            { name: 'softreq_keys', label: t.edit_field_wants, type: 'chips', multi: true, options: pairs(options.softreq_keys, function (v) { return t['edit_want_' + v]; }), hint: t.edit_wants_sub },
            { name: 'property_types', label: t.edit_field_property_type, type: 'chips', multi: true, exclusive: ANY, options: typeOptions(options, t) },
            freeTextField(t)
          ] }
        ],
        build: build,
        send: function (changes) {
          var miss = missingError(changes);
          if (miss) { areaRequiredHint(miss.data.fields.some(function (x) { return x.field === 'near'; })); return Promise.reject(miss); }
          return API.renterCreate(changes);
        },
        onConflict: function (error, api) {
          var d = error.data || {};
          if (error.status === 409 && (d.error === 'already_open' || d.error === 'limit_7d')) { load(); return true; }
          if (error.status === 409) { api.banner('bad', d.text || t.edit_invalid, ''); return true; }
          return false;
        },
        afterPaint: dress,
        renderDone: function (res) {
          return '<section class="r3-state" data-create-done role="status"><span class="r3-state__i">' + ic('check', 'r3-ic--l', 32) + '</span>' +
            '<h2>' + esc(t.create_done_title) + '</h2>' + (res.need ? '<p class="r3-create-need">🏠 ' + esc(res.need) + '</p>' : '') +
            '<p>' + esc(res.next_text || '') + '</p>' + (res.free_text_notice ? '<p data-free-notice>' + esc(res.free_text_notice) + '</p>' : '') +
            '<button type="button" class="r3-btn r3-btn--soft" data-create-open="' + esc(res.request_id) + '">' + esc(t.create_open_btn) + ' ›</button></section>';
        },
        afterDone: function (res, body) {
          var go = body.querySelector('[data-create-open]');
          if (go) go.addEventListener('click', function () { App.go('/request/' + res.request_id); });
        },
        doneButtons: function () { return { main: { text: t.edit_open_bot || t.hub_open_bot || 'Bot', onClick: function () { PF.close(); } } }; }
      });
      dress(); App.refreshChrome();
    }
    function showData() {
      if (data.status === 'already_open') {
        openId = data.open_request_id || '';
        shell('open', '<section class="r3-state" data-state-block data-q="main" role="status"><span class="r3-state__i">' + ic('home', 'r3-ic--l', 32) + '</span><h2>' + esc(text('create_open_title')) +
          '</h2><p>' + esc(text('create_open_body')) + '</p>' + (openId ? '<button type="button" class="r3-btn r3-btn--soft" data-create-open="' + esc(openId) + '">' + esc(text('create_open_btn')) + ' ›</button>' : '') + '</section>');
        return;
      }
      if (data.status === 'limit_7d') {
        shell('limit', R.state('empty', { title: text('edit_limit_title') || text('create_title'), body: data.limit_text || '', action: text('edit_open_bot') || text('hub_open_bot'), actionKind: 'open' }));
        return;
      }
      mountForm();
    }
    function load(first) {
      if (formPage) { formPage.destroy(); formPage = null; }
      if (nearView) { nearView.destroy(); nearView = null; }
      shell('loading', R.state('loading') + '<p class="r3-lede" role="status">' + esc(text('create_loading') || text('edit_loading') || '…') + '</p>');
      (first && typeof first.then === 'function' ? first : API.renterDraft()).then(function (result) {
        if (!alive) return; data = result; showData();
      }, function (error) {
        if (!alive) return;
        if (error && error.status === 401) sessionState();
        else shell('error', R.state('error', { title: text('edit_error_title') || text('edit_error_network'), body: text('edit_error_title') ? text('edit_error_network') : '', action: text('edit_retry') || '↻', actionKind: 'retry' }));
      });
    }
    shell('loading', R.state('loading'));
    /* RFORM5 09/12: ban nhap + ban do hoi song song voi texts (truoc: texts -> draft -> mapmode -> script -> Google, noi tiep tung vong mang). */
    var firstDraft = API.renterDraft(); firstDraft.then(null, function () { /* load() tu xu ly loi */ });
    warmNear();
    API.renterTexts().then(function (result) {
      if (!alive) return; publicTexts = result && result.texts || {}; load(firstDraft);
    }, function () { if (alive) load(firstDraft); });
    return {
      buttons: function () { return formPage ? formPage.buttons() : {}; },
      onShow: function () { if (formPage && formPage.onShow) formPage.onShow(); },
      onHide: function () { if (formPage && formPage.onHide) formPage.onHide(); },
      confirmLeave: function (proceed, cancel) { if (formPage && formPage.confirmLeave) formPage.confirmLeave(proceed, cancel); else proceed(); },
      destroy: function () { alive = false; PF.setClosingConfirm(false); if (formPage) formPage.destroy(); if (nearView) nearView.destroy(); }
    };
  });

  App.route('/request/:id', '', function (ctx) {
    var data = null, formPage = null, alive = true, publicTexts = {}, storedTexts = {}, leaseOriginal = null, leaseInitial = null;
    try { storedTexts = JSON.parse(root.sessionStorage.getItem('request-texts-' + ctx.params.id) || '{}'); }
    catch (ignore) { storedTexts = {}; }

    function text(key) { return data && data.texts && data.texts[key] || storedTexts[key] || publicTexts[key] || ''; }
    function shell(kind, body) {
      ctx.el.innerHTML = R.page('data-request-state="' + esc(kind) + '"', body, text('edit_title_page') || text('edit_title'));
      R.bindState(ctx.el, load);
      App.refreshChrome();
    }
    function chipsHtml(s) {
      var out = [];
      if (s.beds_text) out.push('<span class="r3-chip r3-chip--sm">' + ic('bed', '', 16) + esc(s.beds_text) + '</span>');
      if (s.areas_text) out.push('<span class="r3-chip r3-chip--sm">' + ic('map', '', 16) + esc(s.areas_text) + '</span>');
      if (s.move_in_text) out.push('<span class="r3-chip r3-chip--sm">' + ic('calendar', '', 16) + esc(s.move_in_text) + '</span>');
      (s.chips || []).forEach(function (chip) {
        if (chip.kind === 'area') return;                       /* khu vuc da nam trong areas_text */
        out.push('<span class="r3-chip r3-chip--sm' + (chip.kind === 'excluded' ? ' r3-chip--attn' : '') + '">' +
          (chip.kind === 'pets' ? ic('paw', '', 16) : '') + esc(chip.text) + '</span>');
      });
      return out.length ? '<div class="r3-chips r3-mt12">' + out.join('') + '</div>' : '';
    }
    /* The dau (mau 05): gia + trang thai, chip nhu cau, dong luot sua/ngay con lai; Kho la dong dieu huong rieng. */
    function summaryCard(locked) {
      var s = data.summary || {}, request = data.request || {};
      var meter = '<div class="r3-req__s r3-mt12" data-request-meter><span><b>' + esc(s.left_text || text('edit_edits_left')) + '</b>' +
        (s.dots ? ' ' + dots(s.dots.used, s.dots.total) : '') + '</span><span> · ' + esc(text('edit_days_left')) + '</span></div>';
      return '<section class="r3-card r3-mt8" data-request-summary' + (locked ? '' : ' data-q="main"') + '>' +
        '<div class="r3-pricebar r3-pricebar--flush"><div><div class="r3-price" data-request-price>' + esc(s.price_num || s.price_text || '') +
        ' <small>' + esc(text('edit_price_unit_m') || text('edit_price_unit')) + '</small></div>' +
        '<div class="r3-req__s">' + esc(text('edit_searching') || fill(text('edit_used_badge'), { used: request.edits_used || 0 })) + '</div></div>' +
        (locked ? '' : '<span class="r3-st r3-st--open">' + esc(text('edit_state_open')) + '</span>') + '</div>' +
        chipsHtml(s) + (locked ? '' : meter) + '</section>';
    }
    function stockRow() {
      var st = data.stock;
      if (!st) return '';
      return '<div class="r3-grp r3-mt12">' + R.navRow({ icon: 'home', title: st.title, sub: st.sub, go: st.path, attrs: 'data-request-stock' }) + '</div>';
    }
    function headerHtml() {
      if (!data.summary) return '<p class="r3-lede">' + esc(text('edit_sub')) + '</p>';
      return summaryCard(false) + stockRow() + R.sech(text('edit_edit_head') || text('edit_budget_head'));
    }
    /* SPONSOR2 (mau 03): o tich cuoi form «Nhan them can tai tro» + link «Can tai tro la gi?»; chi hien khi Quan tri bat. */
    function sponsoredBlock() {
      var sp = data && data.sponsored, st = data && data.sponsored_texts;
      if (!sp || !sp.show || !st) return '';
      return '<div class="r3-mt12" data-request-sponsored><h3 class="v3-sponsor-grp">' + esc(st.sponsored_title || '') + '</h3><label class="v3-sponsor-box"><input type="checkbox" data-sponsored-switch' + (sp.on ? ' checked' : '') + '>' +
        '<span><b>' + esc(st.sponsored_optin) + '</b><span>' + esc(st.sponsored_note) + '</span></span></label>' +
        '<button type="button" class="v3-sponsor-what" data-sponsored-what aria-expanded="false">' + esc(st.sponsored_what_link) + '</button>' +
        '<p class="v3-sponsor-what-body" data-sponsored-what-body hidden>' + esc(st.sponsored_what) + '</p></div>';
    }
    /* RENTERCLOSE (Khanh 29/11): khach tu dong yeu cau cua minh; hoi lai bang showConfirm, loi hien ngay duoi nut. */
    var closing = false;
    function closeBlock() {
      return '<div class="r3-mt12" data-request-close-block><button type="button" class="r3-btn r3-btn--soft r3-btn--danger r3-btn--wide" data-request-close>' +
        esc(text('edit_btn_close')) + '</button><div class="r3-banner r3-banner--err r3-mt8" role="alert" data-request-close-error hidden>' +
        ic('alert', '', 18) + '<span>' + esc(text('edit_close_failed')) + '</span></div></div>';
    }
    function setClosing(on) {
      var button = ctx.el.querySelector('[data-request-close]');
      if (!button) return;
      button.disabled = on;
      button.setAttribute('aria-busy', on ? 'true' : 'false');
      button.textContent = text(on ? 'edit_closing' : 'edit_btn_close');
    }
    function showClosedState() {
      if (formPage) { formPage.destroy(); formPage = null; }
      shell('edit_closed', R.state('empty', { title: text('edit_closed_title'), body: text('edit_closed_body'), action: text('edit_open_bot') || text('hub_open_bot'), actionKind: 'open' }));
    }
    function askClose() {
      if (closing) return;
      PF.confirm(text('edit_close_confirm'), function (ok) {
        if (!ok || closing) return;
        closing = true;
        var box = ctx.el.querySelector('[data-request-close-error]');
        if (box) box.hidden = true;
        setClosing(true);
        API.renterClose(ctx.params.id).then(function () {
          closing = false;
          if (!alive) return;
          PF.haptic.success(); PF.setClosingConfirm(false); showClosedState();
        }, function (error) {
          closing = false;
          if (!alive) return;
          setClosing(false);
          PF.haptic.error();
          if (error && error.status === 401) { shell('edit_session_expired', R.state('expired', { title: text('edit_expired_title'), body: text('edit_session_expired'), action: text('edit_open_bot') || text('hub_open_bot'), actionKind: 'open' })); return; }
          if (error && error.status === 404) { shell('edit_empty', R.state('empty', { title: text('edit_title'), body: text('edit_empty'), action: text('edit_open_bot') || text('hub_open_bot'), actionKind: 'open' })); return; }
          var again = ctx.el.querySelector('[data-request-close-error]');
          if (again) { again.hidden = false; if (again.scrollIntoView) again.scrollIntoView({ block: 'center' }); }
        });
      });
    }
    ctx.el.addEventListener('click', function (event) {
      if (event.target.closest && event.target.closest('[data-request-close]')) askClose();
    });
    function locked() {
      var request = data.request, limit = request.reason === 'limit', key = limit ? 'edit_limit_reached' : 'edit_locked_' + request.reason;
      var s = data.summary || {};
      var rows = [[text('edit_budget_head'), s.price_text], [text('edit_field_bedrooms'), s.beds_text], [text('edit_field_areas'), s.areas_text],
        [text('edit_spec_move_in'), s.move_in_text]].filter(function (r) { return r[1]; });
      shell(limit ? 'edit_limit_reached' : key,
        '<section class="r3-card r3-mt8" data-state-block data-q="main"><div class="r3-lock"><span class="r3-lock__i">' + ic('lock') + '</span><div>' +
        '<div class="r3-req__t">' + esc(limit ? text('edit_limit_title') : text('edit_locked_title')) + '</div>' +
        (limit ? '' : '<div class="r3-req__s r3-mt8">' + esc(text(key)) + '</div>') +
        (limit ? dots(request.edits_used || 3, 3) : '') + '</div></div>' +
        '<button type="button" class="r3-btn r3-btn--soft r3-btn--wide r3-mt12" data-open-bot>' + esc(text('edit_open_bot') || text('hub_open_bot') || 'Bot') + '</button></section>' +
        (rows.length ? R.sech(text('edit_current')) + '<div class="r3-grp" data-request-readonly>' + rows.map(function (r) {
          return '<div class="r3-kv"><span>' + esc(r[0]) + '</span><b>' + esc(r[1]) + '</b></div>';
        }).join('') + '</div>' : '') + (request.status === 'closed' || request.status === 'expired' ? '' : closeBlock()));
    }
    function bedroomLabel(value) {
      if (value === 'studio') return text('edit_bedroom_studio');
      if (/^\d+\+$/.test(String(value))) return String(value);      /* BEDS4: 4+ .. 7+ */
      return String(value);
    }
    /* BEDS4 (Khanh 09/12): chip 4+ mo hang phu "It nhat bao nhieu phong?" 4 / 5 / 6 / 7+; chip chinh hien "{n}+". */
    function bedsMoreCfg(t, options) {
      var list = (options && options.bedrooms_more) || ['4+', '5+', '6+', '7+'];
      return { main: '4+', options: list.map(function (v) { return [v, v === '7+' ? '7+' : v.replace('+', '')]; }),
        title: t.beds_more_title || '', note: function (n) { return String(t.beds_more_note || '').replace(/\[\[n\]\]/g, n); },
        mainLabel: function (v) { return v; } };
    }
    function propertyLabel(value) { return text(value ? 'edit_property_' + value : 'edit_property_any'); }
    function leaseBucket(value) {
      if (value == null) return null;
      return Number(value) < 6 ? 3 : Number(value) < 12 ? 6 : 12;
    }
    function nearValue(raw) {
      if (!raw) return null;
      try { return typeof raw === 'string' ? JSON.parse(raw) : raw; } catch (ignore) { return null; }
    }
    var nearCur = null, nearView = null;
    /* Mau 06/07: o Khu vuc = ghim + ban kinh; hang chip quan va o luu diem bi an, gia tri di qua formPage.set. */
    function dressNear() {
      ['areas', 'near'].forEach(function (name) { var row = ctx.el.querySelector('[data-row="' + name + '"]'); if (row) row.hidden = true; });
      var anchor = ctx.el.querySelector('[data-row="near"]');
      if (!anchor || ctx.el.querySelector('[data-near-host]')) return;
      var host = root.document.createElement('div'); host.setAttribute('data-near-host', '');
      /* 09/12 (Khanh thu iPhone): Khu vuc la THE RIENG rong het khung. Nhom cu la luoi 2 cot (Ngan sach Tu/Den) nen khoi nam trong
       * do chi rong nua cot va lech le; tach nhom tai o near: cac dong sau no sang nhom moi, the Khu vuc nam giua. */
      var group = anchor.closest ? anchor.closest('.tn-fg') : null;
      if (group && group.parentNode) {
        var rest = [], sib = anchor.nextElementSibling;
        while (sib) { rest.push(sib); sib = sib.nextElementSibling; }
        group.insertAdjacentElement('afterend', host);
        if (rest.length) {
          var tail = root.document.createElement('div'); tail.className = group.className; tail.style.marginTop = '12px';
          rest.forEach(function (node) { tail.appendChild(node); });
          host.insertAdjacentElement('afterend', tail);
        }
      } else anchor.insertAdjacentElement('beforebegin', host);
      if (nearView) nearView.destroy();
      nearView = createNear(host, {
        t: text, lang: data.lang || 'vi', value: nearCur, km: nearCur ? nearCur.radius_m / 1000 : 2,
        onPick: function (near, areas, frame) {
          nearCur = Object.assign({}, near, frame || {});
          formPage.set('near', JSON.stringify(near));
          if (areas && areas.length) formPage.set('areas', areas);
        },
        onClear: function () { nearCur = null; formPage.set('near', ''); },
        onSession: function (error) { formPage.setSessionError(error); }
      });
    }
    function normalize(values) {
      function money(value) {
        if (value === '' || value == null) return null;
        var parsed = Forms.moneyParse(value).n;
        return isFinite(parsed) ? Math.round(parsed) : value;
      }
      return {
        min_price: money(values.min_price), max_price: money(values.max_price),
        accepted_bedrooms: (values.accepted_bedrooms || []).map(function (value) { return /^\d+$/.test(String(value)) ? Number(value) : value; }),
        areas: values.areas || [], property_types: typesOut(values), move_in: values.move_in || null,
        lease_months: Number(values.lease_months) === leaseInitial ? leaseOriginal :
          (values.lease_months == null ? null : Number(values.lease_months)),
        furnishing: values.furnishing || null, softreq_keys: values.softreq_keys || [],
        pets: values.pets == null ? null : values.pets, excluded_areas: values.excluded_areas || [],
        near: nearValue(values.near),
        free_text: String(values.free_text || '').trim().slice(0, 500)
      };
    }
    /* Forms ve vao ctx.el; gan lop r3 + thanh tieu de v3 sau moi lan ve khung. */
    function dress() {
      var form = ctx.el.querySelector('.tn-form');
      if (form && !form.hasAttribute('data-r3')) {
        form.classList.add('r3'); form.setAttribute('data-r3', ''); form.setAttribute('data-request-state', 'form');
        if (!ctx.el.querySelector('[data-page-header]')) form.insertAdjacentHTML('beforebegin', UI.pageHeader(text('edit_title_page') || text('edit_title')));
      }
      if (form && !ctx.el.querySelector('[data-request-sponsored]')) form.insertAdjacentHTML('beforeend', sponsoredBlock());
      R.bindSponsored(ctx.el);
      if (form && !ctx.el.querySelector('[data-request-close-block]')) form.insertAdjacentHTML('beforeend', closeBlock());   /* trong .r3 de an CSS v3 */
      /* Mau 03/12 (Khanh duyet): dong phu nhom Mong muon them nam ngay duoi tieu de, tren chip. */
      var wantsRow = ctx.el.querySelector('[data-row="softreq_keys"]'), wantsSub = wantsRow && wantsRow.querySelector('[data-hint="softreq_keys"]');
      if (wantsSub && wantsRow.firstElementChild && wantsRow.firstElementChild.nextElementSibling !== wantsSub) {
        wantsRow.firstElementChild.insertAdjacentElement('afterend', wantsSub);
        wantsSub.style.margin = '0 0 8px';
      }
      dressNear(); dressBudget(); dressMoveIn(); dressMulti(); dressFree(ctx.el); ['excluded_areas'].forEach(dressCollapse);
    }
    /* Mau 05a: mot dong nhan "Ngan sach (d/thang)" + "Da doi" cho ca hai o; chu phu Tu/Den nam trong o truoc so. */
    function dressBudget() {
      var min = ctx.el.querySelector('[data-row="min_price"]'), max = ctx.el.querySelector('[data-row="max_price"]');
      var group = min && min.parentNode;
      if (!group || group.querySelector('[data-r3-bud]')) return;
      group.insertAdjacentHTML('afterbegin', '<div class="r3-bud__h" data-r3-bud><span>' + esc(text('edit_budget_label')) + '</span>' +
        '<span class="r3-dirty" data-r3-bud-dirty>' + esc(text('edit_changed')) + '</span></div>');
      [[min, 'edit_from'], [max, 'edit_to']].forEach(function (pair) {
        var row = pair[0], input = row && row.querySelector('input');
        if (!input) return;
        var box = document.createElement('div'), tag = document.createElement('span');
        box.className = 'r3-pfx'; tag.className = 'r3-req__s'; tag.textContent = text(pair[1]);
        input.insertAdjacentElement('beforebegin', box); box.appendChild(tag); box.appendChild(input);
      });
    }
    /* Mau 03/12: Ngay vao hien dd/mm/yyyy + icon lich; o ISO that van la nguon gia tri (forms.js khong doi). */
    function dressMoveIn() {
      var row = ctx.el.querySelector('[data-row="move_in"]'), input = row && row.querySelector('input[name="move_in"]');
      if (!input || row.querySelector('[data-r3-date]')) return;
      var box = document.createElement('div'), label = document.createElement('span');
      box.className = 'r3-dfield'; box.setAttribute('data-r3-date', ''); box.setAttribute('role', 'button'); box.tabIndex = 0;
      box.innerHTML = ic('calendar', '', 20); box.appendChild(label);
      function sync() {
        var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(input.value || '').trim());
        label.textContent = m ? m[3] + '/' + m[2] + '/' + m[1] : 'dd/mm/yyyy';
        box.classList.toggle('is-empty', !m);
      }
      sync();
      input.addEventListener('input', sync); input.addEventListener('change', sync);
      box.addEventListener('keydown', function (event) { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); box.click(); } });
      input.insertAdjacentElement('afterend', box);
    }
    /* Nhan goc phai cho o chon nhieu (Khu vuc, Mong muon them, Khu vuc khong muon). */
    function dressMulti() {
      [['areas', 'edit_multi_hint'], ['property_types', 'edit_multi_hint'], ['softreq_keys', 'edit_wants_hint'], ['excluded_areas', 'edit_multi_hint']].forEach(function (pair) {
        var lb = ctx.el.querySelector('[data-row="' + pair[0] + '"] .tn-fr__lb');
        if (!lb || lb.querySelector('.r3-multi') || !text(pair[1])) return;
        lb.insertAdjacentHTML('beforeend', '<span class="r3-multi">' + esc(text(pair[1])) + '</span>');
      });
    }
    /* Thu gon: chi hang chip dau + chip da chon; nut "Xem them (n)" mo rong tai cho. */
    var expanded = {};
    function dressCollapse(name) {
      var row = ctx.el.querySelector('[data-row="' + name + '"]'), seg = row && row.querySelector('.seg');
      if (!seg) return;
      var btns = [].slice.call(seg.querySelectorAll('button')), old = row.querySelector('[data-r3-more]');
      if (old) old.remove();
      btns.forEach(function (b) { b.hidden = false; });
      if (btns.length < 2) return;
      var top = btns[0].offsetTop, extra = btns.filter(function (b) { return b.offsetTop > top + 4; });
      if (!extra.length) return;
      var hide = expanded[name] ? [] : extra.filter(function (b) { return b.getAttribute('aria-pressed') !== 'true'; });
      hide.forEach(function (b) { b.hidden = true; });
      var more = document.createElement('button');
      more.type = 'button'; more.className = 'r3-more'; more.setAttribute('data-r3-more', name);
      more.setAttribute('aria-expanded', String(!!expanded[name]));
      more.textContent = expanded[name] ? text('edit_less') : text('edit_more') + ' (' + hide.length + ')';
      more.addEventListener('click', function () { expanded[name] = !expanded[name]; dressCollapse(name); });
      seg.insertAdjacentElement('afterend', more);
    }
    function mountForm() {
      var request = data.request, options = data.options, t = data.texts;
      leaseOriginal = request.fields.lease_months == null ? null : Number(request.fields.lease_months);
      leaseInitial = leaseBucket(leaseOriginal);
      var initial = Object.assign({}, request.fields, {
        min_price: request.fields.min_price == null ? '' : Forms.moneyFormat(request.fields.min_price),
        max_price: request.fields.max_price == null ? '' : Forms.moneyFormat(request.fields.max_price),
        property_types: typesStart(request.fields),
        lease_months: leaseInitial,
        near: request.fields.near ? JSON.stringify(request.fields.near) : ''
      });
      nearCur = request.fields.near ? Object.assign({}, request.fields.near, data.near_frame || {}) : null;
      formPage = Forms.create(ctx, {
        renter: true, header: headerHtml, changedText: t.edit_changed, title: t.edit_title,
        sub: t.edit_days_left + ' · ' + t.edit_edits_left, mainText: t.btn_edit_save,
        texts: Object.assign({}, t, {
          form_invalid_title: t.edit_invalid, form_invalid_help: '',
          form_save_failed: t.edit_form_save_failed, form_error_generic: t.edit_form_error_generic,
          form_network_title: t.edit_error_network, form_network_text: t.edit_error_network
        }),
        values: initial, requireChange: true, showChanged: true,
        sections: [{ title: '', fields: [
          { name: 'min_price', label: t.edit_min_short, type: 'money' },
          { name: 'max_price', label: t.edit_max_short, type: 'money' },
          { name: 'accepted_bedrooms', label: t.edit_field_bedrooms, type: 'chips', multi: true, options: pairs(options.accepted_bedrooms, bedroomLabel), bedsMore: bedsMoreCfg(t, options) },
          { name: 'areas', label: t.edit_field_areas, type: 'chips', multi: true, options: pairs(options.areas, function (v) { return v; }) },
          { name: 'near', label: '', type: 'text' },
          { name: 'move_in', label: t.edit_field_move_in, type: 'date', hint: ' ' },
          { name: 'lease_months', label: t.edit_field_lease, type: 'chips', options: pairs(options.lease_months, function (v) { return t['edit_lease_' + v]; }) },
          { name: 'furnishing', label: t.edit_field_furnishing, type: 'chips', options: pairs(options.furnishing, function (v) { return t['edit_furn_' + v]; }) },
          { name: 'pets', label: t.edit_field_pets, type: 'chips', noClear: true, options: [['allowed', t.edit_pets_yes], ['none', t.edit_pets_no]] },
          { name: 'softreq_keys', label: t.edit_field_wants, type: 'chips', multi: true,
            options: pairs(options.softreq_keys, function (v) { return t['edit_want_' + v]; }),
            hint: t.edit_wants_sub },
          { name: 'property_types', label: t.edit_field_property_type, type: 'chips', multi: true, exclusive: ANY, options: typeOptions(options, t) },
          { name: 'excluded_areas', label: t.edit_field_excluded_areas, type: 'chips', multi: true,
            options: pairs(options.excluded_areas || options.areas, function (v) { return v; }),
            hint: t.edit_excluded_buildings || '' },  /* CLIENTREAD3: tòa không nhận chỉ đọc, sửa qua bot */
          freeTextField(t)
        ] }],
        build: function (values) { return normalize(values); },
        send: function (changes) { return API.renterSave(ctx.params.id, changes); },
        onConflict: function (error, api) {
          if (error.status === 409) { api.banner('bad', (error.data || {}).text || t.edit_invalid, ''); return true; }
          return false;
        },
        afterPaint: dress,
        renderDone: function (res) {
          return '<section class="r3-state" data-request-done role="status"><span class="r3-state__i">' + ic('check', 'r3-ic--l', 32) + '</span>' +
            '<h2>' + esc(t.edit_saved) + '</h2>' + (res && res.free_text_notice ? '<p data-free-notice>' + esc(res.free_text_notice) + '</p>' : '') + '</section>';
        },
        doneButtons: function () { return {}; }
      });
      dress();
      App.refreshChrome();
    }
    function showData() {
      if (!data || !data.request) { shell('edit_empty', R.state('empty', { title: text('edit_title'), body: text('edit_empty'), action: text('edit_open_bot') || text('hub_open_bot'), actionKind: 'open' })); return; }
      if (!data.request.editable) { locked(); return; }
      mountForm();
    }
    function load() {
      if (formPage) { formPage.destroy(); formPage = null; }
      shell('edit_loading', R.state('loading'));
      API.renterRequest(ctx.params.id).then(function (result) {
        if (!alive) return;
        data = result;
        try { root.sessionStorage.setItem('request-texts-' + ctx.params.id, JSON.stringify(result.texts || {})); }
        catch (ignore) { /* luu tam la tuy chon */ }
        showData();
      }, function (error) {
        if (!alive) return;
        if (error.status === 401) shell('edit_session_expired', R.state('expired', { title: text('edit_expired_title'), body: text('edit_session_expired'), action: text('edit_open_bot') || text('hub_open_bot'), actionKind: 'open' }));
        else if (error.status === 404) shell('edit_empty', R.state('empty', { title: text('edit_title'), body: text('edit_empty'), action: text('edit_open_bot') || text('hub_open_bot'), actionKind: 'open' }));
        else shell('edit_error_network', R.state('error', { title: text('edit_error_title'), body: text('edit_error_network'), action: text('edit_retry') || '↻', actionKind: 'retry' }));
      });
    }

    shell('edit_loading', R.state('loading'));
    warmNear();   /* RFORM5: ban do hoi song song voi texts/request */
    API.renterTexts().then(function (result) {
      if (!alive) return;
      publicTexts = result && result.texts || {};
      load();
    }, function () { if (alive) load(); });
    return {
      buttons: function () { return formPage ? formPage.buttons() : {}; },
      onShow: function () { if (formPage && formPage.onShow) formPage.onShow(); },
      onHide: function () { if (formPage && formPage.onHide) formPage.onHide(); },
      confirmLeave: function (proceed, cancel) { if (formPage && formPage.confirmLeave) formPage.confirmLeave(proceed, cancel); else proceed(); },
      destroy: function () { alive = false; PF.setClosingConfirm(false); if (formPage) formPage.destroy(); }
    };
  });

  /* ---------- Kho can khop (mau 13): danh sach dong anh + tick tron, mot nut day "Xin xem N can". ---------- */
  var FALLBACK = { kho_page_title: 'TrueNest', kho_btn_retry: '↻', kho_btn_reopen: '↻', kho_btn_select: '—', kho_btn_ask: '{n}', kho_btn_ask_one: '1' };

  App.route('/kho/:id', '', function (ctx) {
    var data = null, boot = {}, picked = {}, alive = true, sending = false, screen = 'loading', error = '';

    function t(key) { return (data && data.texts && data.texts[key]) || boot[key] || FALLBACK[key] || ''; }
    function chosen() { return Object.keys(picked).filter(function (key) { return picked[key]; }); }
    function shell(inner) {
      ctx.el.innerHTML = R.page('data-kho-page data-view="list"', inner, t('kho_title') || t('kho_page_title'));
      App.refreshChrome();
    }
    function state(kind) {
      screen = kind;
      if (kind === 'loading') { shell('<div data-kho-state="loading">' + R.state('loading') + '</div>'); return; }
      var spec = {
        empty: ['empty', 'kho_empty_title', 'kho_empty_body', '<button type="button" class="r3-btn" data-kho-edit>' + esc(t('kho_btn_edit')) + '</button>' +
          '<button type="button" class="r3-btn r3-btn--soft" data-kho-close>' + esc(t('kho_btn_back')) + '</button>'],
        error: ['error', 'kho_error_title', 'kho_error_body', '<button type="button" class="r3-btn" data-kho-retry data-retry>' + esc(t('kho_btn_retry')) + '</button>'],
        expired: ['expired', 'kho_expired_title', 'kho_expired_body', '<button type="button" class="r3-btn" data-kho-reopen data-open-bot>' + esc(t('kho_btn_reopen')) + '</button>']
      }[kind];
      shell('<div data-kho-state="' + kind + '">' + R.state(spec[0], { title: t(spec[1]), body: t(spec[2]) }).replace('</section>', spec[3] + '</section>') + '</div>');
      var edit = ctx.el.querySelector('[data-kho-edit]');
      if (edit) edit.addEventListener('click', function () { App.go('/request/' + ctx.params.id); });
      ctx.el.querySelectorAll('[data-kho-close],[data-kho-reopen]').forEach(function (b) { b.addEventListener('click', function () { PF.close(); }); });
      var retry = ctx.el.querySelector('[data-kho-retry]');
      if (retry) retry.addEventListener('click', load);
    }
    function position(item) {
      var value = item.price_position || {}, kind = value.state || 'unknown';
      return '<span class="r3-lr__l3 r3-pos r3-pos--' + esc(kind) + '" data-price-position="' + esc(kind) + '">' + esc(value.text || '') + '</span>';
    }
    function row(item) {
      var on = !!picked[item.key];
      return '<div class="r3-lr' + (item.incomplete ? ' r3-lr--low' : '') + '" data-kho-item data-kho-key="' + esc(item.key) + '" data-kho-price="' + Number(item.price_vnd) +
        '" aria-selected="' + on + '"><span class="r3-lr__ph">' + (item.thumb ? '<img src="' + esc(item.thumb) + '" alt="">' :
        '<span class="r3-nophoto" data-photo-empty>' + ic('home', '', 22) + '</span>') + '</span>' +
        '<span class="r3-lr__b"><span class="r3-lr__l1">' + esc(item.title) + '</span><span class="r3-lr__l2">' + esc(item.meta || '') + '</span>' + position(item) + '</span>' +
        '<span class="r3-lr__side"><span class="r3-lr__pr" data-num><small>' + esc(String(t('kho_from_price')).split('{price}')[0]) + '</small>' + esc(item.price_text) + '</span>' +
        '<button type="button" class="r3-tick' + (on ? ' r3-tick--on' : '') + '" data-kho-pick="' + esc(item.key) + '" aria-pressed="' + on + '" aria-label="' + esc(item.title) + '">' +
        (on ? ic('check', '', 16) : '') + '</button></span></div>';
    }
    function paint() {
      if (!data.items.length) { state('empty'); return; }
      screen = 'ready';
      var items = data.items, out = '', headed = false;
      items.forEach(function (item) {
        if (item.incomplete && !headed) {
          headed = true;
          out += '</div>' + R.sech(t('kho_incomplete_heading')).replace('class="r3-sech"', 'class="r3-sech" data-kho-incomplete-heading') + '<div class="r3-grp r3-grp--img">';
        }
        out += row(item);
      });
      shell((data.read_only ? '<div class="r3-banner" data-read-only>' + ic('lock', '', 18) + '<span>' + esc(data.read_only_text || '') + '</span></div>' : '') +
        '<p class="r3-lede">' + esc(t('kho_hint')) + '</p>' +
        '<div class="r3-kho-bar r3-mt12"><span class="r3-chip r3-chip--sm" data-kho-request>' + ic('doc', '', 16) + esc(data.request && data.request.summary || '') + '</span>' +
        '<span class="r3-mono r3-kho-sort">' + esc(fill(t('kho_sort'), { n: items.length })) + '</span></div>' +
        (error ? '<div class="r3-banner r3-banner--err" role="alert">' + ic('alert', '', 18) + '<span>' + esc(error) + '</span></div>' : '') +
        '<div class="r3-grp r3-grp--img r3-mt12" data-q="main">' + out + '</div>');
      ctx.el.querySelectorAll('[data-kho-pick]').forEach(function (button) {
        button.addEventListener('click', function () {
          if (data.read_only) return;
          var key = button.getAttribute('data-kho-pick');
          picked[key] = !picked[key]; error = '';
          PF.haptic.select(); paint();
        });
      });
    }
    function askAgain(changed) {   /* quyet dinh 40: gia doi; "Vẫn xem" la hoi lai voi gia moi */
      function failed(failure) {
        if (!alive) return;
        if (failure && failure.status === 401) { state('expired'); return; }
        error = t('kho_error_body'); load();
      }
      function answer(id) {   /* RENTERFIX 12/12: tra loi o app thi bot thoi hoi (may chu bo cau trong bot) */
        if (!alive) return;
        if (id === 'no') { API.renterStockSkip(ctx.params.id, changed.key, changed.price_vnd).then(function () { if (alive) load(); }, failed); return; }
        if (id !== 'yes') { load(); return; }   /* dong hop khong chon: chua tra loi, cau trong bot van con */
        var seen = {}; seen[changed.key] = changed.price_vnd;
        API.renterStockAsk(ctx.params.id, [changed.key], seen).then(function (result) {
          if (!alive) return;
          if (result && result.price_changed && result.price_changed.length) { askAgain(result.price_changed[0]); return; }
          App.go(result && result.next ? result.next : '/offers/' + ctx.params.id);
        }, failed);
      }
      /* hai nhan da duyet trong renter_text (RENTERCOPY): «Vẫn xem» / «Bỏ căn này» */
      var shown = PF.choose && PF.choose(changed.question,
        [{ id: 'yes', text: changed.yes }, { id: 'no', text: changed.no, destructive: true }], answer);
      if (!shown) PF.confirm(changed.question, function (ok) { answer(ok ? 'yes' : null); });
    }
    function send() {
      var keys = chosen();
      if (!keys.length || sending) return;
      sending = true; error = ''; App.refreshChrome();
      var seen = {}; (data.items || []).forEach(function (item) { if (keys.indexOf(item.key) >= 0) seen[item.key] = item.price_vnd; });
      API.renterStockAsk(ctx.params.id, keys, seen).then(function (result) {
        if (!alive) return;
        sending = false;
        if (result && result.price_changed && result.price_changed.length) { askAgain(result.price_changed[0]); return; }
        PF.haptic.success();
        App.go(result && result.next ? result.next : '/offers/' + ctx.params.id);
      }, function (failure) {
        if (!alive) return;
        sending = false;
        if (failure.status === 401) { state('expired'); return; }
        error = t('kho_error_body'); load();
      });
    }
    function load() {
      state('loading');
      API.renterStock(ctx.params.id).then(function (result) {
        if (!alive) return;
        data = result; data.items = data.items || [];
        var keys = {};
        data.items.forEach(function (item) { keys[item.key] = true; });
        Object.keys(picked).forEach(function (key) { if (!keys[key]) delete picked[key]; });
        paint();
      }, function (failure) {
        if (!alive) return;
        if (failure.status === 401) state('expired');
        else if (failure.status === 404) state('empty');
        else state('error');
      });
    }

    API.renterKhoTexts().then(function (result) {
      if (!alive) return;
      boot = result && result.texts || {};
      if (screen !== 'ready') state(screen);
    }, function () {});
    load();
    return {
      buttons: function () {
        if (screen !== 'ready' || !data || data.read_only || !data.items.length) return {};
        var n = chosen().length;
        return { main: { text: n ? (n === 1 ? t('kho_btn_ask_one') : fill(t('kho_btn_ask'), { n: n })) : t('kho_btn_select'),
          disabled: !n, loading: sending, onClick: send } };
      },
      destroy: function () { alive = false; }
    };
  });
})(window);
