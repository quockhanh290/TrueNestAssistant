/* /kho UI LAYER: draws screens from KhoData view models and KhoI18n strings. No network, no address bar, no
 * browser storage here: everything outside the DOM goes through KhoData. Screens: home, list (+filter sheet), detail,
 * compare. States on every screen: loading, empty, network error, 429 (wait, no auto retry), not found (detail).
 */
(function () {
  'use strict';
  var D = window.KhoData, I = window.KhoI18n;
  var root = document.getElementById('kho');
  if (!root) { return; }

  var IC = {
    pin: '<path d="M20 10c0 4.993-5.539 10.193-7.399 11.799a1 1 0 0 1-1.202 0C9.539 20.193 4 14.993 4 10a8 8 0 0 1 16 0"/><circle cx="12" cy="10" r="3"/>',
    bed: '<path d="M2 20v-8a2 2 0 0 1 2-2h16a2 2 0 0 1 2 2v8"/><path d="M4 10V6a2 2 0 0 1 2-2h12a2 2 0 0 1 2 2v4"/><path d="M12 4v6"/><path d="M2 18h20"/>',
    bath: '<path d="M10 4 8 6"/><path d="M17 19v2"/><path d="M2 12h20"/><path d="M7 19v2"/><path d="M9 5 7.621 3.621A2.121 2.121 0 0 0 4 5v12a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5"/>',
    area: '<path d="M15 3h6v6"/><path d="m21 3-7 7"/><path d="m3 21 7-7"/><path d="M9 21H3v-6"/>',
    layers: '<path d="M12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83z"/><path d="M2 12a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 12"/><path d="M2 17a1 1 0 0 0 .58.91l8.6 3.91a2 2 0 0 0 1.65 0l8.58-3.9A1 1 0 0 0 22 17"/>',
    sofa: '<path d="M20 9V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v3"/><path d="M2 16a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-5a2 2 0 0 0-4 0v1.5a.5.5 0 0 1-.5.5h-11a.5.5 0 0 1-.5-.5V11a2 2 0 0 0-4 0z"/><path d="M4 18v2"/><path d="M20 18v2"/><path d="M12 4v9"/>',
    cal: '<path d="M8 2v3"/><path d="M16 2v3"/><rect x="3" y="3" width="18" height="18" rx="2"/><path d="M3 9h18"/>',
    clock: '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    wallet: '<path d="M19 7V4a1 1 0 0 0-1-1H5a2 2 0 0 0 0 4h15a1 1 0 0 1 1 1v4h-3a2 2 0 0 0 0 4h3a1 1 0 0 0 1-1v-2a1 1 0 0 0-1-1"/><path d="M3 5v14a2 2 0 0 0 2 2h15a1 1 0 0 0 1-1v-4"/>',
    paw: '<circle cx="11" cy="4" r="2"/><circle cx="18" cy="8" r="2"/><circle cx="20" cy="16" r="2"/><path d="M9 10a5 5 0 0 1 5 5v3.5a3.5 3.5 0 0 1-6.84 1.045q-.64-2.065-2.7-2.705A3.5 3.5 0 0 1 5.5 10Z"/>',
    receipt: '<path d="M12 17V7"/><path d="M16 8h-6a2 2 0 0 0 0 4h4a2 2 0 0 1 0 4H8"/><path d="M4 3a1 1 0 0 1 1-1 1.3 1.3 0 0 1 .7.2l.933.6a1.3 1.3 0 0 0 1.4 0l.934-.6a1.3 1.3 0 0 1 1.4 0l.933.6a1.3 1.3 0 0 0 1.4 0l.933-.6a1.3 1.3 0 0 1 1.4 0l.934.6a1.3 1.3 0 0 0 1.4 0l.933-.6A1.3 1.3 0 0 1 19 2a1 1 0 0 1 1 1v18a1 1 0 0 1-1 1 1.3 1.3 0 0 1-.7-.2l-.933-.6a1.3 1.3 0 0 0-1.4 0l-.934.6a1.3 1.3 0 0 1-1.4 0l-.933-.6a1.3 1.3 0 0 0-1.4 0l-.933.6a1.3 1.3 0 0 1-1.4 0l-.934-.6a1.3 1.3 0 0 0-1.4 0l-.933.6a1.3 1.3 0 0 1-.7.2 1 1 0 0 1-1-1z"/>',
    bolt: '<path d="M15.914 4a1.5 1.5 0 0 0-2.474-1.561l-9 9A1.5 1.5 0 0 0 5.5 14h4.002a.5.5 0 0 1 .471.666L8.086 20a1.5 1.5 0 0 0 2.475 1.56l9-9A1.5 1.5 0 0 0 18.5 10h-3.997a.5.5 0 0 1-.472-.667z"/>',
    drop: '<path d="M12 22a7 7 0 0 0 7-7c0-2-1-3.9-3-5.5s-3.5-4-4-6.5c-.5 2.5-2 4.9-4 6.5S5 13 5 15a7 7 0 0 0 7 7"/>',
    compass: '<circle cx="12" cy="12" r="10"/><path d="m16.24 7.76-1.804 5.411a2 2 0 0 1-1.265 1.265L7.76 16.24l1.804-5.411a2 2 0 0 1 1.265-1.265z"/>',
    filter: '<path d="M10 20a1 1 0 0 0 .553.895l2 1A1 1 0 0 0 14 21v-7a2 2 0 0 1 .517-1.341L21.74 4.67A1 1 0 0 0 21 3H3a1 1 0 0 0-.742 1.67l7.225 7.989A2 2 0 0 1 10 14z"/>',
    down: '<path d="m6 9 6 6 6-6"/>',
    back: '<path d="m15 18-6-6 6-6"/>',
    right: '<path d="m9 18 6-6-6-6"/>',
    close: '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>',
    check: '<path d="M20 6 9 17l-5-5"/>',
    photo: '<rect width="18" height="18" x="3" y="3" rx="2" ry="2"/><circle cx="9" cy="9" r="2"/><path d="m21 15-3.086-3.086a2 2 0 0 0-2.828 0L6 21"/>',
    home: '<path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8"/><path d="M3 10a2 2 0 0 1 .709-1.528l7-6a2 2 0 0 1 2.582 0l7 6A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    eye: '<path d="M2.062 12.348a1 1 0 0 1 0-.696 10.75 10.75 0 0 1 19.876 0 1 1 0 0 1 0 .696 10.75 10.75 0 0 1-19.876 0"/><circle cx="12" cy="12" r="3"/>',
    retry: '<path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/>',
    warn: '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3"/><path d="M12 9v4"/><path d="M12 17h.01"/>',
    search: '<path d="m21 21-4.34-4.34"/><circle cx="11" cy="11" r="8"/>',
    moon: '<path d="M20.985 12.486a9 9 0 1 1-9.473-9.472c.405-.022.617.46.402.803a6 6 0 0 0 8.268 8.268c.344-.215.825-.004.803.401"/>',
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/>',
    heart: '<path d="M2 9.5a5.5 5.5 0 0 1 9.591-3.676.56.56 0 0 0 .818 0A5.49 5.49 0 0 1 22 9.5c0 2.29-1.5 4-3 5.5l-5.492 5.313a2 2 0 0 1-3 .019L5 15c-1.5-1.5-3-3.2-3-5.5"/>',
    share: '<path d="M12 2v13"/><path d="m16 6-4-4-4 4"/><path d="M4 12v8a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-8"/>',
    scale: '<path d="M12 3v18"/><path d="m19 8 3 8a5 5 0 0 1-6 0zV7"/><path d="M3 7h1a17 17 0 0 0 8-2 17 17 0 0 0 8 2h1"/><path d="m5 8 3 8a5 5 0 0 1-6 0zV7"/><path d="M7 21h10"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    lock: '<rect width="18" height="11" x="3" y="11" rx="2" ry="2"/><path d="M7 11V7a5 5 0 0 1 10 0v4"/>',
    info: '<circle cx="12" cy="12" r="10"/><path d="M12 16v-4"/><path d="M12 8h.01"/>'
  };
  function ic(n, c) { return '<svg class="i ' + (c || '') + '" viewBox="0 0 24 24" aria-hidden="true">' + IC[n] + '</svg>'; }
  function esc(s) { return String(s === null || s === undefined ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'); }
  function safeUrl(u) { return /^(\/|https:\/\/)/.test(u || '') ? esc(u) : ''; }

  /* ---------- state ---------- */
  var S = {
    route: D.nav.current(), lang: 'vi', meta: null, metaKind: 'loading', facets: null, pushed: 0,
    kind: 'loading', items: [], total: 0, page: 1, moreKind: '', updated: null, featured: [], retryAfter: 0,
    entry: null, cmpItems: [], cmpGone: 0, draft: null, tableType: null, safe: false, seq: 0, loadingMore: false,
    galleryOpen: false, shareCopied: false
  };
  S.lang = D.nav.lang(S.route);
  function t(key, p) { return I.t(S.lang, key, p); }
  function minN() { return S.meta && S.meta.min_n; }

  /* ---------- pieces ---------- */
  function head(opts) {
    opts = opts || {};
    var dark = document.documentElement.getAttribute('data-scheme') === 'dark' ||
      (!document.documentElement.getAttribute('data-scheme') && window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches);
    var left = opts.back ? '<button class="ibtn" data-act="back" aria-label="' + esc(t('back')) + '">' + ic('back') + '</button>'
      : '<button class="logo" data-act="home" aria-label="TrueNest">TN</button>';
    return '<div class="top">' + left + '<h1>' + esc(opts.title || t('title')) + '</h1>' +
      '<label class="lsel"><select data-act="lang" aria-label="' + esc(t('language')) + '">' +
      I.LANGS.map(function (c) { return '<option value="' + c + '"' + (S.lang === c ? ' selected' : '') + '>' + c.toUpperCase() + '</option>'; }).join('') +
      '</select>' + ic('down', 's') + '</label>' +
      '<button class="ibtn" data-act="theme" aria-label="' + esc(t('theme')) + '">' + ic(dark ? 'sun' : 'moon') + '</button></div>';
  }
  function thumb(c, i) {
    var url = safeUrl(c.thumb);
    return '<div class="th t' + (i % 6) + '">' + (url ? '<img src="' + url + '" alt="" loading="lazy">' : ic('home')) +
      '<button class="cb' + (D.compare.has(c.id) ? ' on' : '') + '" data-act="cmp" data-id="' + esc(c.id) + '" aria-label="' + esc(t('cmp.add')) + '">' + ic('check', 's') + '</button>' +
      (c.photoCount ? '<span class="bdg">' + ic('photo') + c.photoCount + '</span>' : '') + '</div>';
  }
  function rowDate(e) { if (e && e.fresh) { return ''; } var u = e && e.updated_at; if (!u) { return ''; } var d = new Date(u * 1000); return d.getDate() + '/' + (d.getMonth() + 1); }
  /* FRESHLABEL /kho (Khanh duyet 11/12): how long ago the home was last confirmed available, from the server's
   * e.fresh {days, old} (newest confirmation of the home by any broker). It replaces the old date; absent = old date. */
  function freshText(f) {
    if (f.old) { return t('fresh.last', { n: f.days }); }
    return f.days < 1 ? t('fresh.today') : f.days < 2 ? t('fresh.yday') : t('fresh.days', { n: f.days });
  }
  function freshLine(e, cls) {
    var f = e && e.fresh;
    return f ? '<div class="' + cls + (f.old ? ' old' : '') + '">' + ic(f.old ? 'clock' : 'check', 's') + '<span>' + esc(freshText(f)) + '</span></div>' : '';
  }
  function freshDetail(e) {
    var f = e && e.fresh;
    if (!f) { return ''; }
    return f.old ? '<div class="kfrw">' + esc(t('fresh.stale', { n: f.days })) + '</div>' : freshLine(e, 'kfrd');
  }
  function row(e, i, noCmp) {
    var c = D.card(e, S.lang, S.meta), h = thumb(c, i), story = D.priceStory(e, S.lang);
    if (noCmp) { h = h.replace(/<button class="cb[\s\S]*?<\/button>/, ''); }
    return '<div class="row" data-act="open" data-id="' + esc(c.id) + '" role="link" tabindex="0">' + h +
      '<div class="tx"><div class="l1">' + esc(c.title) + '</div>' +
      '<div class="l2">' + esc([c.area, c.district].filter(Boolean).join(' · ')) + '</div>' +
      '<div class="l3"><span class="av a' + (i % 4) + '">' + esc((c.broker || '?').slice(0, 1).toUpperCase()) + '</span><span class="nm">' + esc(c.broker) + '</span></div>' + freshLine(e, 'fr') +
      (story && story.listLine ? '<div class="l4">' + esc(story.listLine) + '</div>' : '') +
      (story && story.suspectLine ? '<span class="flag">' + ic('warn', 's') + esc(story.suspectLine) + '</span>' : '') + '</div>' +
      '<div class="rc"><div class="price">' + esc(c.price) + '<small>' + esc(c.perMonth) + '</small></div>' +
      (story ? '<span class="best">' + esc(t('best')) + '</span>' : '') + (rowDate(e) ? '<div class="upd">' + rowDate(e) + '</div>' : '') + '</div></div>';
  }
  function skRow() {
    return '<div class="rowsk" style="cursor:default"><div class="th sk"></div><div class="tx"><div class="sk" style="height:16px;width:90%"></div><div class="sk" style="height:12px;width:70%;margin-top:4px"></div><div class="sk" style="height:12px;width:55%;margin-top:4px"></div></div><div class="rc"><div class="sk" style="height:20px;width:56px"></div></div></div>';
  }
  function skRows(n) { var h = ''; for (var i = 0; i < n; i++) { h += skRow(); } return '<div class="group" aria-busy="true" aria-label="' + esc(t('loading')) + '">' + h + '</div>'; }
  function kcard(e, i) {
    var c = D.card(e, S.lang, S.meta), story = D.priceStory(e, S.lang), url = safeUrl(c.thumb);
    var facts = [D.bedsText(S.lang, e.bedrooms), e.bathrooms === null || e.bathrooms === undefined ? '' : e.bathrooms + ' ' + t('k.bath'), c.area].filter(Boolean), date = rowDate(e);
    return '<article class="kcard" data-act="open" data-id="' + esc(c.id) + '" role="link" tabindex="0"><div class="kph t' + (i % 6) + '">' +
      (url ? '<img src="' + url + '" alt="" loading="lazy">' : '<div class="knophoto">' + ic('home') + '<span>' + esc(t('nophoto')) + '</span></div>') +
      '<button class="kcmp' + (D.compare.has(c.id) ? ' on' : '') + '" data-act="cmp" data-id="' + esc(c.id) + '" aria-label="' + esc(t('cmp.add')) + '">' + ic('check', 's') + '</button>' +
      '<span class="kprice"><b>' + esc(c.price) + '</b><small>' + esc(c.perMonth) + '</small></span>' +
      (c.photoCount ? '<span class="kcount">' + ic('photo', 's') + esc(c.photoCount) + '</span>' : '') + '</div>' +
      '<div class="kbd"><h2>' + esc(c.title) + '</h2><p class="kad">' + ic('pin', 's') + esc([c.ward, c.district].filter(Boolean).join(' · ')) + '</p>' +
      '<p class="kfacts">' + esc(facts.join(' · ')) + '</p>' + freshLine(e, 'kfr') + '<div class="kfoot"><span class="av a' + (i % 4) + '">' + esc((c.broker || '?').slice(0, 1).toUpperCase()) + '</span><span>' + esc(c.broker) + '</span>' +
      (date ? '<span class="kdate">' + esc(date) + '</span>' : '') + '</div>' +
      (story && story.listLine ? '<p class="kstory">' + esc(story.listLine) + '</p>' : '') +
      (story && story.suspectLine ? '<p class="kflag">' + ic('warn', 's') + esc(story.suspectLine) + '</p>' : '') + '</div></article>';
  }
  function skCards(n) {
    var h = '';
    for (var i = 0; i < n; i++) { h += '<div class="kskc"><div class="sk kph"></div><div class="kbd"><i class="sk"></i><i class="sk short"></i><i class="sk"></i></div></div>'; }
    return '<div class="kcards" aria-busy="true" aria-label="' + esc(t('loading')) + '">' + h + '</div>';
  }

  /* One state block for: empty, error (network/server), rate_limited, not_found. */
  function stateBlock(kind, o) {
    o = o || {};
    if (kind === 'empty') { return '<div class="state"><div class="ic">' + ic('search') + '</div><h2>' + esc(o.t || t('empty.t')) + '</h2><p>' + esc(o.p || t('empty.p')) + '</p><div class="state-actions"><button class="btn sec" data-act="' + (o.act || 'clear') + '">' + esc(o.b || t('empty.b')) + '</button>' + (o.notify ? '<a class="btn" data-k="notify" href="' + safeUrl(o.notify) + '" target="_blank" rel="noopener">' + esc(t('notify.b')) + '</a>' : '') + '</div></div>'; }
    if (kind === 'not_found') { return '<div class="state"><div class="ic">' + ic('search') + '</div><h2>' + esc(t('nf.t')) + '</h2><p>' + esc(t('nf.p')) + '</p><button class="btn sec" data-act="list">' + esc(t('nf.b')) + '</button></div>'; }
    if (kind === 'rate_limited') {
      return '<div class="state"><div class="ic w">' + ic('clock') + '</div><h2>' + esc(t('rl.t')) + '</h2><p>' + esc(t('rl.p')) + '</p>' +
        '<button class="btn sec" id="rl-btn" data-act="retry" disabled>' + esc(t('rl.b', { n: S.retryAfter || D.RETRY_AFTER_S })) + '</button>' +
        '<p class="rlhint">' + esc(t('rl.hint')) + '</p></div>';
    }
    return '<div class="state"><div class="ic b">' + ic('warn') + '</div><h2>' + esc(t('err.t')) + '</h2><p>' + esc(t('err.p')) + '</p><button class="btn" data-act="retry">' + ic('retry', 's') + esc(t('err.b')) + '</button></div>';
  }
  /* 429: the button stays disabled for RETRY_AFTER_S seconds, counting down in place; one click = one new request. */
  var rlTimer = null;
  function armRateLimit() {
    if (rlTimer) { clearInterval(rlTimer); rlTimer = null; }
    var btn = document.getElementById('rl-btn');
    if (!btn) { return; }
    var left = S.retryAfter || D.RETRY_AFTER_S;
    rlTimer = setInterval(function () {
      left -= 1;
      var b = document.getElementById('rl-btn');
      if (!b) { clearInterval(rlTimer); rlTimer = null; return; }
      if (left <= 0) { clearInterval(rlTimer); rlTimer = null; b.disabled = false; b.textContent = t('rl.b0'); } else { b.textContent = t('rl.b', { n: left }); }
    }, 1000);
  }
  function cmpBar() {
    var ids = D.compare.ids();
    if (ids.length < 2) { return ''; }
    return '<div class="bar cbar"><div class="info"><div class="b">' + esc(t('cmp.max', { n: D.compare.max })) + ' · ' + esc(t('cmp.saved')) + '</div></div>' +
      '<button class="btn sec" data-act="cmp-clear">' + esc(t('cmp.clear')) + '</button>' +
      '<button class="btn" data-act="compare">' + ic('scale', 's') + esc(t('cmp.btn', { n: ids.length })) + '</button></div>';
  }
  function updatedText(key) {
    var u = D.updated(S.updated, S.lang);
    return !u ? '' : (u.today ? t(key + '.today') : (u.yesterday ? t(key + '.yday') : t(key + '.date', { d: u.text })));
  }

  /* ---------- HOME ---------- */
  function priceTable() {
    var h = t('pr.h');
    if (S.metaKind === 'rate_limited' || S.metaKind === 'error' || S.metaKind === 'network' || S.metaKind === 'not_found') {
      return '<div class="sech" id="hm-price">' + esc(h) + '</div>' + stateBlock(S.metaKind === 'rate_limited' ? 'rate_limited' : 'error');
    }
    if (S.metaKind === 'loading' || !S.meta) {
      var r = ''; for (var i = 0; i < 6; i++) { r += '<div class="hm-skr"><div class="sk" style="height:14px;width:70px"></div><div class="sk" style="height:34px;flex:1"></div></div>'; }
      return '<div class="sech" id="hm-price">' + esc(h) + '</div><div class="hm-blk" aria-busy="true" aria-label="' + esc(t('loading')) + '">' + r + '</div>';
    }
    var ty = S.tableType || D.defaultTableType(S.meta), m = D.tableModel(S.meta, ty, S.lang);
    var chips = D.TYPES.map(function (k) { return '<button class="chip' + (ty === k ? ' on' : '') + '" data-act="ttype" data-v="' + k + '" aria-pressed="' + (ty === k) + '">' + esc(D.typeLabel(S.lang, k, S.meta)) + '</button>'; }).join('');
    var body;
    if (!m.rows.length) { body = '<p class="hm-tx">' + esc(t('pr.none')) + '</p>'; }
    else {
      body = '<table class="hm-t' + (m.cols.length === 1 ? ' one' : '') + '"><thead><tr><th scope="col" class="d">' + esc(t('pr.dist')) + '</th>' +
        m.cols.map(function (c) { return '<th scope="col">' + esc(c.label) + '</th>'; }).join('') + '</tr></thead><tbody>' +
        m.rows.map(function (r) {
          return '<tr><th scope="row" class="d">' + esc(r.district) + '</th>' + r.cells.map(function (c) {
            return c.ok ? '<td><b>' + esc(c.median) + '</b><small>n=' + c.n + '</small></td>'
              : '<td class="lack"><span>' + esc(t('pr.lack')) + '</span><small>n=' + c.n + '</small></td>';
          }).join('') + '</tr>';
        }).join('') + '</tbody></table>';
    }
    return '<div class="sech" id="hm-price">' + esc(h) + '</div><div class="chips" role="group" aria-label="' + esc(h) + '">' + chips + '</div>' +
      '<div class="hm-blk"><div class="hm-sub">' + esc(t('pr.sub') + (S.lang === 'ru' ? '' : ' · ' + t('perMonth'))) + '</div>' + body +
      '<div class="src"><p>' + esc(t('pr.src')) + '</p><p>' + esc(t('pr.rule', { min: m.minN }) + (ty === 'studio' ? ' ' + t('pr.stu') : '')) + '</p></div></div>';
  }
  function textBlock(id, hk, body) { return '<div class="sech" id="hm-' + id + '">' + esc(t(hk)) + '</div><div class="hm-blk"><p class="hm-tx">' + esc(body) + '</p></div>'; }
  function home() {
    var load = S.kind === 'loading', ok = S.kind === 'ok', n = S.total;
    var stat = load
      ? '<div class="hm-stat" aria-busy="true"><div class="sk" style="height:38px;width:64px"></div><div style="flex:1"><div class="sk" style="height:14px;width:120px"></div><div class="sk" style="height:12px;width:90px;margin-top:6px"></div></div></div>'
      : '<div class="hm-stat"><div class="hm-k">' + esc([t('hm.city'), ok && S.updated ? updatedText('hm.upd') : ''].filter(Boolean).join(' · ')) + '</div><span class="hm-n">' + (ok || S.kind === 'empty' ? n : '–') + '</span><div class="hm-sl"><b>' + esc(t('hm.cnt')) + '</b></div></div>';
    var hero = '<div class="hm-hero"><p class="hm-p">' + esc(t('hm.p')) + '</p>' + stat + '</div>';
    var chips = (ok || load) ? '<div class="chips"><button class="chip" data-act="list-sheet">' + ic('filter', 's') + esc(t('filters')) + '</button><button class="chip" data-act="list-sheet">' + esc(t('district')) + ic('down', 's') + '</button><button class="chip" data-act="list-sheet">' + esc(t('price')) + ic('down', 's') + '</button><button class="chip" data-act="list-sheet">' + esc(t('beds')) + ic('down', 's') + '</button></div>' : '';
    var featH = '<div class="hm-sh"><span>' + esc(t('hm.feat')) + '</span>' + (ok ? '<button data-act="list">' + esc(t('hm.all')) + ic('down', 's') + '</button>' : '') + '</div>';
    var main;
    if (load) { main = featH + skRows(3) + priceTable(); }
    else if (ok) { main = featH + '<div class="group">' + S.featured.map(function (e, i) { return row(e, i, true); }).join('') + '</div><button class="btn hm-all" data-act="list">' + esc(t('hm.allN', { n: n })) + '</button>' + priceTable(); }
    else if (S.kind === 'empty') { main = stateBlock('empty', { t: t('hm.empty.t'), p: t('hm.empty.p'), b: t('hm.empty.b'), act: 'retry' }); }
    else { main = stateBlock(S.kind === 'rate_limited' ? 'rate_limited' : 'error'); }
    var mn = minN() === undefined || minN() === null ? '' : minN();
    var safety = '<div class="sech" id="hm-safety">' + esc(t('sf.h')) + '</div><div class="hm-blk hm-sf' + (S.safe ? ' open' : '') + '"><button class="hm-sfb" data-act="safe" aria-expanded="' + S.safe + '"><span class="ibx">' + ic('lock', 's') + '</span><span class="tt"><b>' + esc(t('sf.sum')) + '</b><small>' + esc(S.safe ? t('sf.close') : t('sf.open')) + '</small></span>' + ic('down') + '</button>' +
      (S.safe ? '<ul class="hm-sfl">' + [1, 2, 3, 4, 5].map(function (k) { return '<li>' + ic('check', 's') + '<span>' + esc(t('sf.' + k)) + '</span></li>'; }).join('') + '</ul>' : '') + '</div>';
    var foot = '<div class="hm-foot"><div class="hm-lang" role="group" aria-label="' + esc(t('language')) + '"><span>' + esc(t('language')) + '</span>' +
      I.LANGS.map(function (c) { return '<button class="' + (S.lang === c ? 'on' : '') + '" data-act="langbtn" data-v="' + c + '">' + c.toUpperCase() + '</button>'; }).join('') + '</div><p>' + esc(t('foot.note')) + '</p></div>';
    return head() + hero + chips + main + textBlock('method', 'me.h', t('me.p', { min: mn })) + textBlock('policy', 'po.h', t('po.p')) + safety + foot;
  }

  /* ---------- LIST ---------- */
  function listChips() {
    var f = S.route.filters, k = D.activeCount(f), answered = S.kind === 'ok' || S.kind === 'empty';
    function chip(label, on) { return '<button class="chip' + (on ? ' on' : '') + '" data-act="sheet">' + esc(label) + ic('down', 's') + '</button>'; }
    return '<div class="chips list-chips"><button class="chip' + (k ? ' on' : '') + '" data-act="sheet">' + ic('filter', 's') + esc(t('filters')) + (answered && k ? '<span class="n">' + k + '</span>' : '') + '</button>' +
      chip(f.district || t('district'), !!f.district) + chip(f.price !== 'any' ? t('price.' + f.price) : t('price'), f.price !== 'any') +
      chip(f.beds.length ? f.beds.map(function (b) { return b === '0' ? t('studio') : b; }).join(', ') + ' ' + t('br') : t('br'), f.beds.length > 0) +
      chip(f.type ? D.typeLabel(S.lang, f.type, S.meta) : t('type'), !!f.type) + chip(t('sort.' + f.sort), f.sort !== 'new') + '</div>';
  }
  function filterOptions(d, prefix) {
    var f = S.facets || { districts: [], bedrooms: [] };
    function opt(kind, v, label, on) { return '<button class="chip' + (on ? ' on' : '') + '" data-act="' + prefix + kind + '" data-v="' + esc(v) + '">' + esc(label) + '</button>'; }
    return [
      [t('district'), [opt('district', '', t('any'), !d.district)].concat(f.districts.map(function (x) { return opt('district', x.name, x.name, d.district === x.name); })).join('')],
      [t('price'), Object.keys(D.PRICE_BANDS).map(function (k) { return opt('price', k, t('price.' + k), d.price === k); }).join('')],
      [t('beds'), f.bedrooms.map(function (b) { return opt('bed', String(b), b === 0 ? t('studio') : b + ' ' + t('br'), d.beds.indexOf(String(b)) > -1); }).join('')],
      [t('type'), [opt('type', '', t('any'), !d.type)].concat(D.TYPES.map(function (k) { return opt('type', k, D.typeLabel(S.lang, k, S.meta), d.type === k); })).join('')],
      [t('sort'), ['new', 'asc', 'desc'].map(function (k) { return opt('sort', k, t('sort.' + k), d.sort === k); }).join('')]
    ];
  }
  function sideFilters() {
    return '<aside class="kside" aria-label="' + esc(t('filters')) + '">' + filterOptions(S.route.filters, 's-').map(function (s) { return '<section><h2>' + esc(s[0]) + '</h2><div>' + s[1] + '</div></section>'; }).join('') + '</aside>';
  }
  function searchBox() {
    return '<section class="list-hero"><h2>' + esc(t('search.hero')) + '</h2>' +
      '<form class="ksearch" role="search"><span>' + ic('search') + '</span><input type="search" name="q" value="' + esc(S.route.q || '') +
      '" placeholder="' + esc(t('search.ph')) + '" autocomplete="off"></form></section>';
  }
  function list() {
    var body;
    if (S.kind === 'loading') { body = skCards(5); }
    else if (S.kind === 'empty') { body = stateBlock('empty', { notify: D.needUrl(S.meta, S.route.filters) }); }
    else if (S.kind === 'ok') {
      var more = S.items.length < S.total;
      var moreErr = S.moreKind && S.moreKind !== 'ok' ? '<p class="foot">' + esc(S.moreKind === 'rate_limited' ? t('rl.p') : t('err.p')) + '</p>' : '';
      body = '<div class="kcards">' + S.items.map(function (e, i) { return kcard(e, i); }).join('') + '</div>' + moreErr +
        (more ? '<button class="more" data-act="more"' + (S.loadingMore ? ' disabled' : '') + '>' + esc(S.loadingMore ? t('loading') : t('loadMore')) + '</button>' : '<div class="foot">' + esc(t('end')) + '</div>');
    } else { body = stateBlock(S.kind === 'rate_limited' ? 'rate_limited' : 'error'); }
    var sub = (S.kind === 'ok' || S.kind === 'empty') ? t('sub', { n: S.total }) + (S.updated ? ' · ' + updatedText('sub.upd') : '') : t('sub.plain');
    var bar = S.kind === 'ok' ? cmpBar() : '';
    return head() + searchBox() + '<div class="sub">' + esc(sub) + '</div>' + listChips() + '<div class="list-page">' + sideFilters() + '<main class="klist">' + body + '</main></div>' + (bar ? '<div class="pad"></div>' : '') + bar + (S.draft ? sheet() : '');
  }
  function sheet() {
    var sections = filterOptions(S.draft, 'd-');
    function sec(title, inner) { return '<div class="sec"><h3>' + esc(title) + '</h3><div class="wrap">' + inner + '</div></div>'; }
    return '<div class="scrim" data-act="sheet-close"></div><div class="sheet" role="dialog" aria-label="' + esc(t('filters')) + '"><div class="grab"></div>' +
      '<div class="hd"><h2>' + esc(t('filters')) + '</h2><button class="ibtn" data-act="sheet-close" aria-label="' + esc(t('back')) + '">' + ic('close') + '</button></div>' +
      '<div class="bd">' + sections.map(function (s) { return sec(s[0], s[1]); }).join('') + '</div>' +
      '<div class="ft"><button class="btn sec" data-act="d-clear">' + esc(t('clear')) + '</button><button class="btn" data-act="d-apply">' + esc(t('apply')) + '</button></div></div>';
  }

  /* ---------- DETAIL ---------- */
  function market(e) {
    var p = D.position(e, S.lang, S.meta), src = '<div class="src"><p>' + esc(t('mk.tn', { n: p.n })) + '</p></div>', head_ = '<div class="sech">' + esc(t('mk.head')) + '</div>';
    var seg = '<div class="mseg">' + esc(p.seg + ' · n=' + p.n) + '</div>';
    if (!p.ok) {
      return head_ + '<div class="mk lack"><div class="mh"><span class="dotl"></span><b>' + esc(t('mk.lack', { n: p.n })) + '</b></div>' + seg +
        '<p class="mp">' + esc(t('mk.lackP', { min: p.minN })) + '</p>' + src + '</div>';
    }
    return head_ + '<div class="mk ' + p.cls + '"><div class="mh"><span class="dotl"></span><b>' + esc(t(p.key, { pct: p.pct })) + '</b></div>' + seg +
      '<div class="sc"><div class="mlab" style="left:' + p.atMed + '%"><small>' + esc(t('mk.med')) + '</small><b>' + esc(p.med) + '</b></div>' +
      '<div class="trk"><div class="band" style="left:' + p.atP25 + '%;width:' + (p.atP75 - p.atP25) + '%"></div><i class="mt" style="left:' + p.atMed + '%"></i><i class="me" style="left:' + p.atYou + '%"></i></div>' +
      '<div class="plab"><span style="left:' + p.atP25 + '%"><small>' + esc(t('mk.p25')) + '</small><b>' + esc(p.p25) + '</b></span><span style="left:' + p.atP75 + '%"><small>' + esc(t('mk.p75')) + '</small><b>' + esc(p.p75) + '</b></span></div></div>' +
      '<div class="lg"><i class="me"></i>' + esc(t('mk.you') + ' · ' + p.you) + '</div>' + src + '</div>';
  }
  /* KHOREVIEW2 D34: ban do muc phuong (may chu ky URL; thieu khoa Google thi map = null va chi con dong chu). */
  function areaMap(m) {
    var dark = document.documentElement.getAttribute('data-scheme') === 'dark' ||
      (!document.documentElement.getAttribute('data-scheme') && window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches);
    var src = m && safeUrl(dark && m.url_dark ? m.url_dark : m.url);
    if (!src) { return ''; }
    var img = '<img src="' + src + '" alt="' + esc(m.label || '') + '" loading="lazy" class="mapimg">';
    var link = m.maps_url && safeUrl(m.maps_url);
    return link ? '<a href="' + link + '" target="_blank" rel="noopener">' + img + '</a>' : img;
  }
  function detail() {
    if (S.kind === 'loading') {
      return head({ back: true, title: t('detail') }) + '<div class="detail-main"><div class="carw" aria-busy="true" aria-label="' + esc(t('loading')) + '"><div class="car sk"></div></div><div class="dh"><div class="sk" style="height:30px;width:60%"></div><div class="sk" style="height:18px;width:80%;margin-top:10px"></div><div class="kf sk-kf"><i class="sk"></i><i class="sk"></i><i class="sk"></i><i class="sk"></i></div></div></div>';
    }
    if (S.kind !== 'ok') { return head({ back: true, title: t('detail') }) + stateBlock(S.kind === 'not_found' ? 'not_found' : (S.kind === 'rate_limited' ? 'rate_limited' : 'error')); }
    var e = S.entry, c = D.card(e, S.lang, S.meta), photos = (e.photos || []).filter(function (p) { return safeUrl(p.web_url); });
    var car = photos.length
      ? '<div class="carw"><div class="car" data-carousel>' + photos.map(function (p) { return '<div class="ph"><img src="' + safeUrl(p.web_url) + '" alt="" loading="lazy"></div>'; }).join('') + '</div>' +
        '<span class="bdg">' + ic('photo') + '<span id="cn">1</span>/' + photos.length + '</span><div class="dots" id="dots">' + photos.map(function (p, i) { return '<i class="' + (i ? '' : 'on') + '"></i>'; }).join('') + '</div></div>'
      : '<div class="carw"><div class="car"><div class="ph t0">' + ic('home') + '<span class="nophoto">' + esc(t('nophoto')) + '</span></div></div></div>';
    var kgal = photos.length ? '<button class="kgal" data-act="gallery" aria-label="' + esc(t('photos')) + '">' + photos.slice(0, 3).map(function (p, i) {
      return '<span class="kgp"><img src="' + safeUrl(p.web_url) + '" alt="" loading="lazy">' + (i === 2 && photos.length > 3 ? '<b>+' + (photos.length - 3) + '</b>' : '') + '</span>';
    }).join('') + '</button>' : '';
    var terms = D.specs(e, S.lang, S.meta).map(function (s) { return '<tr><td>' + esc(t(s.label)) + '</td><td>' + esc(s.text) + '</td></tr>'; }).join('');
    var am = D.amenities(e, S.meta).map(function (a) { return '<span>' + ic('check', 's') + esc(a) + '</span>'; }).join('');
    var hl = (e.highlights || []).map(function (h) { return '<li>' + ic('check', 's') + '<span>' + esc(h) + '</span></li>'; }).join('');
    var inCmp = D.compare.has(e.id), url = D.botUrl(S.meta, e);
    var title = D.shortTitle(e, S.lang, S.meta) + (e.area_m2 ? ' · ' + e.area_m2 + ' m²' : '');
    var noBot = !(S.meta && S.meta.renter_bot), requestOff = !noBot && !!S.meta.request_unavailable;
    var cta = url ? '<a class="btn" href="' + esc(url) + '" target="_blank" rel="noopener">' + ic('eye', 's') + esc(t('ask')) + '</a>' : '<button class="btn" disabled>' + ic('eye', 's') + esc(t(requestOff ? 'ask.off' : 'ask')) + '</button>';
    var story = D.priceStory(e, S.lang);
    var many = story ? '<button class="mp" data-act="prices"><span>' + ic('info', 's') + '<b>' + esc(t('lv.row', { k: story.prices.length })) + '</b></span><span class="ch">' + esc(t('lv.all')) + ic('right', 's') + '</span></button>' : '';
    var badges = '<div class="badges"><span>' + esc(D.typeLabel(S.lang, e.property_type, S.meta)) + '</span>' +
      (e.furnishing ? '<span>' + esc(D.codeLabel(S.meta, 'furnishing', e.furnishing)) + '</span>' : '') +
      (e.available_from ? '<span class="ok">' + ic('cal', 's') + esc(t('avail.from', { d: D.fmtDate(e.available_from, S.lang) })) + '</span>' : '') + '</div>';
    function fact(icon, value, label) { return '<div>' + ic(icon) + '<b>' + esc(value) + '</b><small>' + esc(label) + '</small></div>'; }
    var facts = '<div class="kf">' + fact('bed', e.bedrooms === null || e.bedrooms === undefined ? '-' : String(e.bedrooms), t('k.bed')) +
      fact('bath', e.bathrooms === null || e.bathrooms === undefined ? '-' : String(e.bathrooms), t('k.bath')) +
      fact('area', e.area_m2 === null || e.area_m2 === undefined ? '-' : String(e.area_m2), 'm²') +
      fact('sofa', e.furnishing ? t('furn.short.' + e.furnishing) : '-', t('k.furn')) + '</div>';
    var cost = '', total = null;
    if (typeof e.deposit_months === 'number' && e.deposit_months >= 0) {
      var pay = typeof e.pay_months === 'number' ? e.pay_months : 1, prepaid = e.price_vnd * pay, deposit = e.price_vnd * e.deposit_months;
      total = prepaid + deposit;
      cost = '<div class="sech">' + esc(t('cost.h')) + '</div><div class="cost"><div class="r"><span>' + esc(t('cost.prepaid')) + '</span><b>' + esc(D.fmtMoney(prepaid, S.lang, true)) + '</b></div>' +
        '<div class="r"><span>' + esc(t('cost.deposit')) + '</span><b>' + esc(D.fmtMoney(deposit, S.lang, true)) + '</b></div>' +
        '<div class="r t" data-k="total" data-vnd="' + Math.round(total) + '"><span>' + esc(t('cost.total')) + '</span><b>' + esc(D.fmtMoney(total, S.lang, true)) + '</b></div><p>' + esc(t('cost.note')) + '</p></div>';
    }
    var agent = '<div class="sech">' + esc(t('agent.h')) + '</div><div class="agent"><span class="av big">' + esc((c.broker || '?').slice(0, 1).toUpperCase()) + '</span><div><b>' + esc(c.broker) + '</b>' +
      (story ? '<span>' + esc(story.text) + '</span>' : '') + '<span>' + esc(t('ask.note')) + '</span><span>' + esc(t('ask.market')) + '</span></div><div class="agent-cta">' + cta + '</div></div>';
    var aside = '<aside class="aside"><div class="apr"><span class="num">' + esc(c.price) + '</span><small>' + esc(c.perMonth) + '</small></div>' +
      (story ? '<span class="best">' + esc(t('best')) + '</span>' : '') +
      (total !== null ? '<div class="aside-fact"><span>' + esc(t('cost.need')) + '</span><b>' + esc(D.fmtMoney(total, S.lang, true)) + '</b></div>' : '') +
      (e.available_from ? '<div class="aside-fact"><span>' + esc(t('avail.from', { d: '' })).trim() + '</span><b>' + esc(D.fmtDate(e.available_from, S.lang)) + '</b></div>' : '') +
      '<div class="aside-agent"><span class="av big">' + esc((c.broker || '?').slice(0, 1).toUpperCase()) + '</span><b>' + esc(c.broker) + '</b></div>' + cta +
      '<button class="btn sec" data-act="cmp" data-id="' + esc(e.id) + '">' + ic(inCmp ? 'check' : 'heart', 's') + esc(inCmp ? t('cmp.in') : t('save')) + '</button></aside>';
    var modal = S.galleryOpen ? '<div class="gmodal"><button class="gclose" data-act="gallery-close" aria-label="' + esc(t('lv.close')) + '">' + ic('close') + '</button><div class="car" data-carousel>' + photos.map(function (p) { return '<div class="ph"><img src="' + safeUrl(p.web_url) + '" alt=""></div>'; }).join('') + '</div></div>' : '';
    return head({ back: true, title: t('detail') }) + '<div class="detail-page">' + kgal + '<div class="detail-main">' + car + '<div class="dcols"><div class="dleft">' +
      '<section class="dh"><div class="pr" data-k="price"><span class="num">' + esc(c.price) + '</span><small>' + esc(c.perMonth) + '</small>' + (story ? '<span class="best">' + esc(t('best')) + '</span>' : '') + '</div>' + many +
      '<h2>' + esc(title) + '</h2><div class="ad">' + ic('pin', 's') + esc([e.ward, e.district].filter(Boolean).join(', ')) + '</div>' + badges + freshDetail(e) +
      '<div class="acts"><button data-act="cmp" data-id="' + esc(e.id) + '">' + ic(inCmp ? 'check' : 'heart', 's') + esc(t('save')) + '</button><button data-act="compare">' + ic('scale', 's') + esc(t('compare.action')) + '</button><button data-act="share">' + ic('share', 's') + esc(t('share')) + '</button></div>' + facts + '</section>' +
      (e.description ? '<div class="sech">' + esc(t('desc')) + '</div><p class="descp">' + esc(e.description) + '</p>' : '') + cost +
      (am ? '<div class="sech">' + esc(t('amen')) + '</div><div class="amen">' + am + '</div>' : '') +
      (hl ? '<div class="sech">' + esc(t('hl')) + '</div><ul class="hl">' + hl + '</ul>' : '') +
      '<div class="sech">' + esc(t('specs')) + '</div><table class="terms"><tbody>' + terms + '</tbody></table>' + market(e) +
      '<div class="sech">' + esc(t('mp.head')) + '</div>' + areaMap(e.map) + '<p class="mapt">' + ic('pin', 's') + '<span>' + esc(t('mp.label', { w: e.ward || '-', d: e.district || '-' })) + '</span></p>' + agent +
      '<div class="priv">' + ic('info', 's') + '<span>' + esc(t('privacy')) + '</span></div><div class="pad"></div></div>' + aside + '</div></div></div>' +
      '<div class="bar detail-bar"><div class="barprice"><b>' + esc(c.price) + '<small>' + esc(c.perMonth) + '</small></b>' + (story ? '<span>' + esc(t('best')) + '</span>' : '') + '</div>' +
      (noBot ? '<span class="nobot">' + esc(t('ask.nobot')) + '</span>' : '') + cta + '</div>' +
      (S.shareCopied ? '<div class="toast" role="status">' + esc(t('share.copied')) + '</div>' : '') + modal + (S.pricesOpen && story ? pricesSheet(story) : '');
  }
  /* The price levels of a merged home: price, how many posts, best / may-be-wrong tags. Never who posted. */
  function pricesSheet(story) {
    var rows = story.prices.map(function (p) {
      var cls = p.suspect ? ' fl' : (p.best ? ' lo' : '');
      var tag = p.suspect ? t('lv.sus') : (p.best ? t('best') : t('lv.same'));
      return '<div class="lv' + cls + '"><span class="p">' + esc(D.fmtMoney(p.price_vnd, S.lang, false)) + '<small>' + esc(t('perMonth')) + '</small></span>' +
        '<span class="t">' + esc(tag) + '<small>' + esc(p.count === 1 ? t('lv.post1') : t('lv.posts', { n: p.count })) + '</small></span></div>';
    }).join('');
    return '<div class="scrim" data-act="prices-close"></div><div class="sheet" role="dialog" aria-label="' + esc(t('lv.h')) + '"><div class="grab"></div>' +
      '<div class="hd"><h2>' + esc(t('lv.h')) + '</h2></div><div class="bd">' + rows + '<div class="lnote">' + esc(t('lv.note')) + '</div></div>' +
      '<div class="ft"><button class="btn sec" data-act="prices-close">' + esc(t('lv.close')) + '</button></div></div>';
  }

  /* ---------- COMPARE ---------- */
  function compare() {
    var h = head({ back: true, title: t('cmp.title') });
    if (S.kind === 'loading') { return h + skRows(3); }
    if (S.kind !== 'ok') { return h + stateBlock(S.kind === 'rate_limited' ? 'rate_limited' : 'error'); }
    var items = S.cmpItems, gone = S.cmpGone ? '<div class="cnote"><span>' + esc(t('cmp.gone')) + '</span></div>' : '';
    if (items.length < 2) { return h + gone + stateBlock('empty', { t: t('cmp.title'), p: t('cmp.none'), b: t('nf.b'), act: 'list' }); }
    var defs = D.compareRows(S.lang, S.meta);
    var headRow = '<tr><th class="fc"></th>' + items.map(function (x, i) {
      var c = D.card(x, S.lang, S.meta), url = safeUrl(c.thumb);
      return '<th><div class="ch"><div class="mth t' + (i % 6) + '">' + (url ? '<img src="' + url + '" alt="" loading="lazy">' : ic('home', 's')) + '<button class="rm" data-act="cmp-rm" data-id="' + esc(x.id) + '" aria-label="' + esc(t('cmp.clear')) + '">' + ic('close', 's') + '</button></div><b>' + esc(c.title) + '</b><span>' + esc(c.district) + '</span></div></th>';
    }).join('') + '</tr>';
    var body = defs.map(function (r) {
      var best = D.bestIndexes(r, items);
      return '<tr><th class="fc">' + esc(t(r[0])) + '</th>' + items.map(function (x, i) { return '<td' + (best.indexOf(i) > -1 ? ' class="best"' : '') + '>' + esc(r[1](x)) + '</td>'; }).join('') + '</tr>';
    }).join('');
    return h + gone + '<div class="cnote"><i class="sw"></i><span>' + esc(t('cmp.legend')) + '</span></div><div class="cmpw"><table class="cmpt"><thead>' + headRow + '</thead><tbody>' + body + '</tbody></table></div><div class="pad"></div>';
  }

  /* ---------- render + load ---------- */
  function render() {
    var v = S.route.view, html = v === 'detail' ? detail() : (v === 'list' ? list() : (v === 'compare' ? compare() : home()));
    var y = window.pageYOffset;
    root.innerHTML = '<div class="app' + (v === 'detail' ? ' detail-app' : (v === 'list' ? ' list-app' : '')) + '">' + html + '</div>';
    document.documentElement.lang = S.lang === 'zh' ? 'zh-Hans' : S.lang;
    document.title = t('title');
    window.scrollTo(0, y);
    armRateLimit();
    bindCarousel();
  }
  function bindCarousel() {
    document.querySelectorAll('[data-carousel]').forEach(function (car) {
      car.addEventListener('scroll', function () {
        var i = Math.round(car.scrollLeft / car.clientWidth), wrap = car.parentNode, dots = wrap.querySelectorAll('.dots i'), n = wrap.querySelector('.bdg span');
        for (var k = 0; k < dots.length; k++) { dots[k].className = k === i ? 'on' : ''; }
        if (n) { n.textContent = String(i + 1); }
      });
    });
  }
  function fail(r) { S.kind = r.kind === 'rate_limited' ? 'rate_limited' : (r.kind === 'not_found' ? 'not_found' : 'error'); S.retryAfter = r.retryAfter || 0; }

  function loadMeta(force) {
    if (S.meta && !force) { return Promise.resolve(); }
    var seq = S.seq;
    S.metaKind = 'loading';
    return D.loadMeta(S.lang).then(function (r) {
      if (seq !== S.seq && !force) { /* a newer screen is loading; still keep the labels */ }
      S.metaKind = r.kind; S.meta = r.kind === 'ok' ? r.data : null;
    });
  }
  function show() {
    var seq = ++S.seq, v = S.route.view;
    S.kind = 'loading'; S.items = []; S.page = 1; S.moreKind = ''; S.pricesOpen = false; S.galleryOpen = false; S.shareCopied = false; S.draft = (v === 'list' && S.route.sheet) ? cloneFilters(S.route.filters) : null;
    render();
    var metaP = loadMeta(false).then(function () { if (seq === S.seq) { render(); } });
    var main;
    if (v === 'home') {
      main = D.loadFeatured(S.lang).then(function (r) {
        if (seq !== S.seq) { return; }
        if (r.kind !== 'ok') { fail(r); return; }
        S.featured = r.data.items; S.total = r.data.total; S.facets = r.data.facets; S.updated = r.data.facets.updated_at;
        S.kind = S.total ? 'ok' : 'empty';
      });
    } else if (v === 'list') {
      main = D.loadList(S.route.filters, 1, S.lang, S.route.q).then(function (r) {
        if (seq !== S.seq) { return; }
        if (r.kind !== 'ok') { fail(r); return; }
        S.items = r.data.items; S.total = r.data.total; S.facets = r.data.facets; S.updated = r.data.facets.updated_at;
        S.kind = r.data.total ? 'ok' : 'empty';
      });
    } else if (v === 'detail') {
      main = D.loadDetail(S.route.id, S.lang).then(function (r) {
        if (seq !== S.seq) { return; }
        if (r.kind !== 'ok') { fail(r); return; }
        S.entry = r.data; S.kind = 'ok';
        /* KHOREVIEW2 D32: id cu (ban sao da gop) -> may chu tra muc moi kem moved_from: doi dia chi, khong them lich su. */
        if (r.data.moved_from && r.data.id && r.data.id !== S.route.id) {
          D.nav.go({ view: 'detail', id: r.data.id, lang: S.route.lang }, true); S.route = D.nav.current();
        }
      });
    } else {
      var ids = D.compare.ids();
      main = ids.length ? D.loadCompare(ids, S.lang).then(function (r) {
        if (seq !== S.seq) { return; }
        if (r.kind !== 'ok') { fail(r); return; }
        S.cmpItems = r.data.items; S.cmpGone = r.data.gone; S.kind = 'ok';
        D.compare.ids().forEach(function (id) { if (!r.data.items.some(function (x) { return x.id === id; })) { D.compare.remove(id); } });
      }) : Promise.resolve().then(function () { S.cmpItems = []; S.cmpGone = 0; S.kind = 'ok'; });
    }
    main.then(function () { if (seq === S.seq) { render(); } }, function () { if (seq === S.seq) { S.kind = 'error'; render(); } });
    return metaP;
  }
  function cloneFilters(f) { return { district: f.district, beds: f.beds.slice(), type: f.type, price: f.price, sort: f.sort }; }
  function go(r, replace) {
    if (r.view === 'list' && r.q === undefined && S.route.view === 'list') { r.q = S.route.q; }
    r.lang = S.route.lang;
    D.nav.go(r, replace); if (!replace) { S.pushed += 1; }
    S.route = D.nav.current(); window.scrollTo(0, 0); show();
  }
  function reloadForLang() { S.meta = null; show(); }

  /* ---------- events (one delegated listener) ---------- */
  function loadMore() {
    if (S.loadingMore) { return; }
    S.loadingMore = true; S.moreKind = ''; render();
    var seq = S.seq;
    D.loadList(S.route.filters, S.page + 1, S.lang, S.route.q).then(function (r) {
      if (seq !== S.seq) { return; }
      S.loadingMore = false;
      if (r.kind === 'ok') { S.page += 1; S.items = S.items.concat(r.data.items); S.total = r.data.total; S.moreKind = ''; } else { S.moreKind = r.kind; }
      render();
    });
  }
  function shareDetail() {
    var url = D.nav.href();
    if (window.navigator.share) { window.navigator.share({ url: url }).catch(function () { /* visitor cancelled */ }); return; }
    if (!window.navigator.clipboard || !window.navigator.clipboard.writeText) { return; }
    window.navigator.clipboard.writeText(url).then(function () {
      S.shareCopied = true; render();
      setTimeout(function () { S.shareCopied = false; render(); }, 2000);
    });
  }
  function act(el) {
    var a = el.getAttribute('data-act'), v = el.getAttribute('data-v'), id = el.getAttribute('data-id'), d = S.draft;
    switch (a) {
      case 'home': go({ view: 'home' }); break;
      case 'list': go({ view: 'list', filters: D.emptyFilters() }); break;
      case 'list-sheet': go({ view: 'list', filters: D.emptyFilters(), sheet: true }); break;
      case 'compare': go({ view: 'compare' }); break;
      case 'open': go({ view: 'detail', id: id }); break;
      case 'back': if (S.pushed > 0) { S.pushed -= 1; D.nav.back(); } else { go({ view: 'list', filters: D.emptyFilters() }, true); } break;
      case 'retry': if (S.route.view === 'home' || S.route.view === 'list') { S.meta = null; } show(); break;
      case 'clear': go({ view: 'list', filters: D.emptyFilters(), q: '' }, true); break;
      case 'more': loadMore(); break;
      case 'safe': S.safe = !S.safe; render(); break;
      case 'ttype': S.tableType = v; render(); break;
      case 'langbtn': setLang(v); break;
      case 'theme': toggleTheme(); break;
      case 'sheet': S.draft = cloneFilters(S.route.filters); render(); break;
      case 'sheet-close': S.draft = null; render(); break;
      case 'prices': S.pricesOpen = true; render(); break;
      case 'prices-close': S.pricesOpen = false; render(); break;
      case 'gallery': S.galleryOpen = true; render(); break;
      case 'gallery-close': S.galleryOpen = false; render(); break;
      case 'share': shareDetail(); break;
      case 'd-district': d.district = v; render(); break;
      case 'd-price': d.price = v; render(); break;
      case 'd-type': d.type = v; render(); break;
      case 'd-sort': d.sort = v; render(); break;
      case 'd-bed': var i = d.beds.indexOf(v); if (i > -1) { d.beds.splice(i, 1); } else { d.beds.push(v); } render(); break;
      case 'd-clear': S.draft = D.emptyFilters(); render(); break;
      case 'd-apply': var f = S.draft; S.draft = null; go({ view: 'list', filters: f }, true); break;
      case 's-district': var sd = cloneFilters(S.route.filters); sd.district = v; go({ view: 'list', filters: sd }, true); break;
      case 's-price': var sp = cloneFilters(S.route.filters); sp.price = v; go({ view: 'list', filters: sp }, true); break;
      case 's-type': var st = cloneFilters(S.route.filters); st.type = v; go({ view: 'list', filters: st }, true); break;
      case 's-sort': var ss = cloneFilters(S.route.filters); ss.sort = v; go({ view: 'list', filters: ss }, true); break;
      case 's-bed': var sb = cloneFilters(S.route.filters), bi = sb.beds.indexOf(v); if (bi > -1) { sb.beds.splice(bi, 1); } else { sb.beds.push(v); } go({ view: 'list', filters: sb }, true); break;
      case 'cmp': var res = D.compare.toggle(id); if (res.full) { /* message through the bar text */ } render(); break;
      case 'cmp-rm': D.compare.remove(id); show(); break;
      case 'cmp-clear': D.compare.clear(); render(); break;
    }
  }
  function setLang(l) {
    if (I.LANGS.indexOf(l) < 0 || l === S.lang) { return; }
    S.lang = l; D.prefs.set('lang', l);
    reloadForLang();
  }
  function toggleTheme() {
    var el = document.documentElement, cur = el.getAttribute('data-scheme') || (window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
    var next = cur === 'dark' ? 'light' : 'dark';
    el.setAttribute('data-scheme', next); D.prefs.set('scheme', next); render();
  }
  root.addEventListener('click', function (ev) {
    var el = ev.target.closest('[data-act]');
    if (!el || el.tagName === 'SELECT' || el.disabled || el.getAttribute('aria-disabled') === 'true') { return; }
    if (el.tagName === 'A') { return; }
    /* a nested control (compare tick) wins over the row that holds it */
    act(el); ev.stopPropagation();
  });
  root.addEventListener('keydown', function (ev) {
    if ((ev.key === 'Enter' || ev.key === ' ') && ev.target.getAttribute && ev.target.getAttribute('data-act') === 'open') { ev.preventDefault(); act(ev.target); }
  });
  root.addEventListener('change', function (ev) {
    if (ev.target.getAttribute && ev.target.getAttribute('data-act') === 'lang') { setLang(ev.target.value); }
  });
  root.addEventListener('submit', function (ev) {
    if (!ev.target.classList || !ev.target.classList.contains('ksearch')) { return; }
    ev.preventDefault();
    var input = ev.target.querySelector('input[type="search"]');
    go({ view: 'list', filters: S.route.filters, q: input ? input.value : '' }, true);
  });
  D.nav.onPop(function () { S.route = D.nav.current(); show(); });

  /* Scheme: the visitor's saved choice, else the device (prefers-color-scheme), followed live until they pick one. */
  var saved = D.prefs.get('scheme'), mq = window.matchMedia ? window.matchMedia('(prefers-color-scheme: dark)') : null;
  document.documentElement.setAttribute('data-scheme', (saved === 'light' || saved === 'dark') ? saved : (mq && mq.matches ? 'dark' : 'light'));
  if (mq && mq.addEventListener) {
    mq.addEventListener('change', function (ev) {
      if (D.prefs.get('scheme')) { return; }
      document.documentElement.setAttribute('data-scheme', ev.matches ? 'dark' : 'light'); render();
    });
  }
  show();
})();
