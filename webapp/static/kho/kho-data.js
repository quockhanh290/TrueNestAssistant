/* /kho DATA LAYER: the only file here that calls the network, reads the address bar or touches localStorage.
 * It never touches the DOM. The UI (kho-ui.js) calls KhoData and KhoI18n and draws; changing the look must not
 * need a change in this file.
 *
 * What lives here: API calls with a single error vocabulary (ok / rate_limited / not_found / network / error, never a
 * retry loop), the filters <-> query mapping, number/price/date formatting per language, the view models (card, price
 * position with its scale, price-by-district table), the compare list, language/scheme preferences and the URL router.
 * The minimum sample size (n) is NEVER written here: it comes from the server (geo.market.MIN_COMPARABLES) in
 * meta.min_n / market.min_n, so the table, the "not enough data" cell, the detail line and the texts all agree.
 */
(function (root) {
  'use strict';
  var FLAGS = { needNotify: false };
  var I = root.KhoI18n;
  var API = '/api/kho';
  var RETRY_AFTER_S = 30;
  var CMP_MAX = 4;
  var PAGE_SIZE = 20;
  var HOME_FEATURED = 3;
  var TYPES = ['apartment', 'house', 'studio', 'villa'];
  var PRICE_BANDS = {
    'any': [null, null], '0-8': [null, 7999999], '8-15': [8000000, 15000000],
    '15-25': [15000001, 25000000], '25+': [25000001, null]
  };

  /* ---------- language ---------- */
  function dataLang(lang) { return lang === 'vi' ? 'vi' : 'en'; }   // the list/detail API speaks vi|en; ko/zh/ru ask for en
  function labelLang(lang) { return I.LANGS.indexOf(lang) > -1 ? lang : 'vi'; }

  /* ---------- storage (every access guarded: private windows throw) ---------- */
  var prefs = {
    get: function (key) { try { return root.localStorage.getItem('kho.' + key); } catch (e) { return null; } },
    set: function (key, value) { try { root.localStorage.setItem('kho.' + key, value); } catch (e) { /* ignore */ } }
  };

  /* ---------- network ---------- */
  function qs(params) {
    var out = [];
    Object.keys(params || {}).forEach(function (k) {
      var v = params[k];
      if (v !== null && v !== undefined && v !== '') { out.push(encodeURIComponent(k) + '=' + encodeURIComponent(v)); }
    });
    return out.length ? '?' + out.join('&') : '';
  }
  /* Resolves, never rejects: {kind, status, data}. */
  function request(path, params) {
    return root.fetch(API + path + qs(params), { headers: { 'Accept': 'application/json' } }).then(function (res) {
      return res.json().catch(function () { return null; }).then(function (data) {
        var kind = res.ok ? 'ok' : (res.status === 429 ? 'rate_limited' : (res.status === 404 ? 'not_found' : 'error'));
        return { kind: kind, status: res.status, data: data, retryAfter: kind === 'rate_limited' ? RETRY_AFTER_S : 0 };
      });
    }, function () { return { kind: 'network', status: 0, data: null, retryAfter: 0 }; });
  }

  /* ---------- contact beacon (KHOREVIEW2 L3) ----------
   * Pressing the Telegram link of a home tells the server once (navigator.sendBeacon, no cookie, nothing but the
   * home id: the server writes the visitor hash itself). The link itself is untouched; a failure is ignored.
   * kho-beacon.js (a separate file: this one never touches the DOM) calls it when the link is pressed. */
  function contactBeacon(id) {
    if (!id) { return false; }
    try {
      var body = JSON.stringify({ kind: 'contact', id: String(id) });
      if (root.navigator && root.navigator.sendBeacon) {
        return root.navigator.sendBeacon(API + '/event', new root.Blob([body], { type: 'application/json' }));
      }
      root.fetch(API + '/event', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: body, keepalive: true });
      return true;
    } catch (e) { return false; }
  }
  /* ---------- filters ---------- */
  function emptyFilters() { return { district: '', beds: [], type: '', price: 'any', sort: 'new' }; }
  function activeCount(f) { return (f.district ? 1 : 0) + f.beds.length + (f.type ? 1 : 0) + (f.price !== 'any' ? 1 : 0); }
  function listParams(f, page, lang, limit, search) {
    var band = PRICE_BANDS[f.price] || PRICE_BANDS.any;
    return {
      lang: dataLang(lang), page: page || 1, limit: limit || PAGE_SIZE,
      district: f.district, bedrooms: f.beds.join(','), property_type: f.type,
      min_price: band[0], max_price: band[1], sort: { 'new': 'new', asc: 'price_asc', desc: 'price_desc' }[f.sort] || 'new',
      q: search || ''
    };
  }
  function loadList(f, page, lang, search) { return request('', listParams(f, page, lang, null, search)); }
  function loadFeatured(lang) { return request('', { lang: dataLang(lang), limit: HOME_FEATURED, sort: 'new' }); }
  function loadDetail(id, lang) { return request('/' + encodeURIComponent(id), { lang: dataLang(lang) }); }
  function loadMeta(lang) { return request('/market', { lang: labelLang(lang) }); }

  /* ---------- formatting ---------- */
  function fmtGroup(v, lang) { return String(Math.round(v)).replace(/\B(?=(\d{3})+(?!\d))/g, (lang === 'vi' || lang === 'ru') ? '.' : ','); }
  function fmtMoney(v, lang, spaced) {
    var m = Math.round(v / 1e5) / 10, d = (m % 1 === 0) ? String(m) : m.toFixed(1);
    if (lang === 'ko') { return fmtGroup(v / 1e4, lang) + '만'; }
    if (lang === 'zh') { return Math.round(v / 1e4) + '万'; }
    if (lang === 'ru') { return d.replace('.', ',') + ' млн'; }
    return lang === 'vi' ? d.replace('.', ',') + (spaced ? ' tr' : 'tr') : d + 'M';
  }
  function fmtDate(s, lang) {
    var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(s || ''));
    if (!m) { return s ? String(s) : '-'; }
    if (lang === 'vi') { return m[3] + '/' + m[2] + '/' + m[1]; }
    if (lang === 'ru') { return m[3] + '.' + m[2] + '.' + m[1]; }
    if (lang === 'ko' || lang === 'zh') { return m[1] + '-' + m[2] + '-' + m[3]; }
    return ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][+m[2] - 1] + ' ' + (+m[3]) + ', ' + m[1];
  }
  /* "updated" stamp (epoch seconds): today/yesterday on the visitor's calendar, else a formatted date. */
  function updated(epoch, lang, now) {
    if (!epoch) { return null; }
    var d = new Date(epoch * 1000), n = now || new Date();
    if (d.toDateString() === n.toDateString()) { return { today: true, text: '' }; }
    var yday = new Date(n.getFullYear(), n.getMonth(), n.getDate() - 1);
    if (d.toDateString() === yday.toDateString()) { return { yesterday: true, text: '' }; }
    var iso = d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2);
    return { today: false, yesterday: false, text: fmtDate(iso, lang) };
  }
  function nonEmpty(v) { return v !== null && v !== undefined && v !== ''; }

  /* ---------- labels ---------- */
  function typeLabel(lang, code, meta) {
    if (I.STRINGS.en['ty.' + code]) { return I.t(lang, 'ty.' + code); }
    var l = meta && meta.labels && meta.labels.property_type;
    return (l && l[code]) || code || '-';
  }
  function codeLabel(meta, field, code) {
    var l = meta && meta.labels && meta.labels[field];
    if (l && l[code]) { return l[code]; }
    if (!nonEmpty(code)) { return '-'; }
    /* Code not in the table: readable words, never the raw code (free text is left as written). */
    var c = String(code);
    if (!/^[a-z][a-z0-9_]*$/.test(c)) { return c; }
    c = c.replace(/_+/g, ' ');
    return c.replace(/^./, function (u) { return u.toUpperCase(); });
  }
  function bedsText(lang, n) { return n === 0 ? I.t(lang, 'studio') : (nonEmpty(n) ? n + ' ' + I.t(lang, 'br') : ''); }
  function shortTitle(e, lang, meta) {
    var b = (e.bedrooms === 0 || e.property_type === 'studio') ? '' : bedsText(lang, e.bedrooms);
    return typeLabel(lang, e.property_type, meta) + (b ? ' · ' + b : '');
  }
  function months(lang, n) { return n === 1 ? I.t(lang, 'month1') : I.t(lang, 'monthN', { n: nonEmpty(n) ? n : '-' }); }

  /* ---------- view models ---------- */
  function card(e, lang, meta) {
    return {
      id: e.id, price: fmtMoney(e.price_vnd, lang, true), perMonth: I.t(lang, 'perMonth'),
      title: shortTitle(e, lang, meta), area: nonEmpty(e.area_m2) ? e.area_m2 + ' m²' : '', district: e.district || '',
      ward: e.ward || '', broker: (e.broker && e.broker.name) || '', thumb: e.thumb || null, photoCount: e.photo_count || 0,
      copies: e.copies || 1
    };
  }
  /* KHO-V3 (decision 78): the many-prices story of a merged home, or null when one broker posted one price.
   * Counts distinct brokers (entry.broker_count), never posts; never names a broker. */
  function priceStory(e, lang) {
    var brokers = e.broker_count || 1, main = e.price_vnd, suspect = e.suspect_prices || [];
    var counts = (e.price_counts && e.price_counts.length) ? e.price_counts : [{ price_vnd: main, count: e.copies || 1 }];
    var prices = counts.map(function (c) {
      return { price_vnd: c.price_vnd, count: c.count, best: c.price_vnd === main, suspect: suspect.indexOf(c.price_vnd) > -1 };
    });
    if (brokers <= 1 && prices.length <= 1) { return null; }
    var kind = brokers > 1 ? (prices.length > 1 ? 'brokers_prices' : 'brokers_same_price') : 'one_broker_prices';
    var fine = prices.filter(function (p) { return !p.best && !p.suspect; }).map(function (p) { return fmtMoney(p.price_vnd, lang, false); });
    var bad = prices.filter(function (p) { return p.suspect; }).map(function (p) { return fmtMoney(p.price_vnd, lang, false); });
    return {
      kind: kind, text: I.t(lang, 'story.' + kind, { n: brokers, k: prices.length }), prices: prices,
      listLine: fine.length ? I.t(lang, 'also', { list: fine.join(', ') }) : null,
      suspectLine: bad.length ? I.t(lang, 'sus.line', { p: bad.join(', ') }) : null
    };
  }
  /* Price-by-district table. Rows = every district in the data, columns = bedroom counts; a cell with n below the
   * server's minimum (median null) is "not enough data", never filled from a wider cell. */
  function tableModel(meta, type, lang) {
    var cells = (meta && meta.cells) || [], districts = [], seen = {}, cols = type === 'studio' ? [0] : [0, 1, 2, 3], byKey = {};
    cells.forEach(function (c) {
      if (!seen[c.district]) { seen[c.district] = 1; districts.push(c.district); }
      if (c.property_type === type) {
        byKey[c.district + '|' + c.bedrooms] = c;
        if (c.bedrooms >= 0 && c.bedrooms <= 6 && cols.indexOf(c.bedrooms) < 0) { cols.push(c.bedrooms); }
      }
    });
    cols.sort(function (a, b) { return a - b; });
    var rows = districts.sort().map(function (d) {
      return {
        district: d, cells: cols.map(function (b) {
          var c = byKey[d + '|' + b], n = c ? c.n : 0;
          return { n: n, ok: !!(c && c.median !== null && c.median !== undefined), median: c && c.median !== null ? fmtMoney(c.median, lang, false) : null };
        })
      };
    });
    return { cols: cols.map(function (b) { return { value: b, label: bedsText(lang, b) }; }), rows: rows, minN: meta ? meta.min_n : null };
  }
  /* Which type chip opens first: the first of TYPES that has a priced cell. */
  function defaultTableType(meta) {
    var cells = (meta && meta.cells) || [];
    for (var i = 0; i < TYPES.length; i++) {
      if (cells.some(function (c) { return c.property_type === TYPES[i] && c.median !== null; })) { return TYPES[i]; }
    }
    return TYPES[0];
  }
  /* Price position on the detail page, from the server's insight (get_entry().market). */
  var LEVEL = { very_low: ['vlo', 'dn'], low: ['lo', 'dn'], fair: ['eq', 'eq'], high: ['hi', 'up'], very_high: ['vhi', 'vup'] };
  function position(e, lang, meta) {
    var m = e.market || {}, minN = m.min_n, seg = [typeLabel(lang, e.property_type, meta), bedsText(lang, e.bedrooms), e.district].filter(Boolean).join(' · ');
    if (m.insufficient_data || !m.level) { return { ok: false, n: m.count || 0, minN: minN, seg: seg }; }
    var iqr = m.p75 - m.p25, lo = m.p25 - iqr * 0.7, hi = m.p75 + iqr * 0.7;
    function at(v) { return hi === lo ? 50 : Math.max(2, Math.min(98, (v - lo) / (hi - lo) * 100)); }
    return {
      ok: true, n: m.count, minN: minN, seg: seg, cls: LEVEL[m.level][1], key: 'mk.lv.' + LEVEL[m.level][0],
      pct: Math.abs(Math.round(m.vs_median_pct)),
      med: fmtMoney(m.median, lang, false), p25: fmtMoney(m.p25, lang, false), p75: fmtMoney(m.p75, lang, false),
      you: fmtMoney(e.price_vnd, lang, false),
      atMed: at(m.median), atP25: at(m.p25), atP75: at(m.p75), atYou: at(e.price_vnd)
    };
  }
  /* Spec grid of the detail page: [{icon, label key, text}], missing values shown as "-". */
  function specs(e, lang, meta) {
    var T = function (k, p) { return I.t(lang, k, p); };
    var fee = e.management_fee ? fmtGroup(e.management_fee, lang) + ' ₫' + T('feeMonth') : (e.management_fee === 0 ? T('incl') : '-');
    function orDash(v, f) { return nonEmpty(v) ? f(v) : '-'; }
    return [
      ['pin', 'k.district', [e.ward, e.district].filter(Boolean).join(', ') || '-'],
      ['bed', 'k.bed', orDash(e.bedrooms, function (v) { return v === 0 ? T('studio') : String(v); })],
      ['bath', 'k.bath', orDash(e.bathrooms, String)],
      ['area', 'k.area', orDash(e.area_m2, function (v) { return v + ' m²'; })],
      ['layers', 'k.floor', orDash(e.floor_number, String)],
      ['sofa', 'k.furn', codeLabel(meta, 'furnishing', e.furnishing)],
      ['cal', 'k.avail', fmtDate(e.available_from, lang)],
      ['clock', 'k.lease', orDash(e.min_lease_months, function (v) { return months(lang, v); })],
      ['wallet', 'k.dep', orDash(e.deposit_months, function (v) { return months(lang, v); })],
      ['paw', 'k.pet', codeLabel(meta, 'pet_policy', e.pet_policy)],
      ['receipt', 'k.fee', fee],
      ['bolt', 'k.elec', orDash(e.electricity_price, function (v) { return fmtGroup(v, lang) + ' ' + T('perKwh'); })],
      ['drop', 'k.water', orDash(e.water_price, function (v) { return fmtGroup(v, lang) + ' ' + T('perM3'); })],
      ['compass', 'k.bal', codeLabel(meta, 'balcony_direction', e.balcony_direction)]
    ].map(function (r) { return { icon: r[0], label: r[1], text: r[2] }; });
  }
  function amenities(e, meta) { return (e.amenities || []).map(function (c) { return codeLabel(meta, 'amenities', c); }); }

  /* Compare table rows: [label key, text(entry), sortable value or null, 'min'|'max']. */
  function compareRows(lang, meta) {
    var T = function (k, p) { return I.t(lang, k, p); };
    function fee(x) { return x.management_fee ? fmtGroup(x.management_fee, lang) + ' ₫' : (x.management_fee === 0 ? T('incl') : '-'); }
    var rank = { full: 2, basic: 1, empty: 0 }, pets = { allowed: 3, small_only: 2, ask: 1, not_allowed: 0 };
    return [
      ['k.price', function (x) { return fmtMoney(x.price_vnd, lang, true) + ' ' + T('perMonth'); }, function (x) { return x.price_vnd; }, 'min'],
      ['k.area', function (x) { return nonEmpty(x.area_m2) ? x.area_m2 + ' m²' : '-'; }, function (x) { return x.area_m2; }, 'max'],
      ['k.bed', function (x) { return nonEmpty(x.bedrooms) ? (x.bedrooms === 0 ? T('studio') : String(x.bedrooms)) : '-'; }, function (x) { return x.bedrooms; }, 'max'],
      ['k.bath', function (x) { return nonEmpty(x.bathrooms) ? String(x.bathrooms) : '-'; }, function (x) { return x.bathrooms; }, 'max'],
      ['k.floor', function (x) { return nonEmpty(x.floor_number) ? String(x.floor_number) : '-'; }, null, null],
      ['k.furn', function (x) { return codeLabel(meta, 'furnishing', x.furnishing); }, function (x) { return rank[x.furnishing]; }, 'max'],
      ['k.avail', function (x) { return fmtDate(x.available_from, lang); }, function (x) { var t = Date.parse(x.available_from); return isNaN(t) ? null : t; }, 'min'],
      ['k.lease', function (x) { return nonEmpty(x.min_lease_months) ? months(lang, x.min_lease_months) : '-'; }, function (x) { return x.min_lease_months; }, 'min'],
      ['k.dep', function (x) { return nonEmpty(x.deposit_months) ? months(lang, x.deposit_months) : '-'; }, function (x) { return x.deposit_months; }, 'min'],
      ['k.pet', function (x) { return codeLabel(meta, 'pet_policy', x.pet_policy); }, function (x) { return pets[x.pet_policy]; }, 'max'],
      ['k.fee', fee, function (x) { return x.management_fee; }, 'min'],
      ['k.elec', function (x) { return nonEmpty(x.electricity_price) ? fmtGroup(x.electricity_price, lang) + ' ' + T('perKwh') : '-'; }, function (x) { return x.electricity_price; }, 'min'],
      ['k.water', function (x) { return nonEmpty(x.water_price) ? fmtGroup(x.water_price, lang) + ' ' + T('perM3') : '-'; }, function (x) { return x.water_price; }, 'min']
    ];
  }
  /* Indexes (into items) holding the best value of a row; a tie of every item marks none. */
  function bestIndexes(rowDef, items) {
    if (!rowDef[2]) { return []; }
    var vals = items.map(function (x) { var v = rowDef[2](x); return nonEmpty(v) ? v : null; });
    var ok = vals.filter(function (v) { return v !== null; });
    if (ok.length < 2) { return []; }
    var best = rowDef[3] === 'max' ? Math.max.apply(null, ok) : Math.min.apply(null, ok);
    if (ok.every(function (v) { return v === best; })) { return []; }
    var out = [];
    vals.forEach(function (v, i) { if (v === best) { out.push(i); } });
    return out;
  }

  /* ---------- compare list (this browser only) ---------- */
  var compare = {
    ids: function () {
      try { var v = JSON.parse(prefs.get('cmp') || '[]'); return Array.isArray(v) ? v.map(String).slice(0, CMP_MAX) : []; } catch (e) { return []; }
    },
    has: function (id) { return compare.ids().indexOf(String(id)) > -1; },
    toggle: function (id) {
      var ids = compare.ids(), i = ids.indexOf(String(id));
      if (i > -1) { ids.splice(i, 1); } else if (ids.length < CMP_MAX) { ids.push(String(id)); } else { return { ids: ids, full: true }; }
      prefs.set('cmp', JSON.stringify(ids)); return { ids: ids, full: false };
    },
    remove: function (id) { var ids = compare.ids().filter(function (x) { return x !== String(id); }); prefs.set('cmp', JSON.stringify(ids)); return ids; },
    clear: function () { prefs.set('cmp', '[]'); return []; },
    max: CMP_MAX
  };
  /* Several details at once; a missing one (404) is dropped and counted in `gone`. A 429/network stops the whole thing. */
  function loadCompare(ids, lang) {
    return Promise.all(ids.map(function (id) { return loadDetail(id, lang); })).then(function (rs) {
      var bad = rs.filter(function (r) { return r.kind !== 'ok' && r.kind !== 'not_found'; })[0];
      if (bad) { return bad; }
      var items = rs.filter(function (r) { return r.kind === 'ok'; }).map(function (r) { return r.data; });
      items.forEach(function (x, i) { x._i = i; });
      return { kind: 'ok', status: 200, data: { items: items, gone: ids.length - items.length } };
    });
  }

  /* ---------- the contact button ---------- */
  /* TODO_K4_DEEPLINK: no deep link into the client bot exists yet, so "Request" opens the bot itself, not this place.
   * The bot name comes from the server (env RENTER_BOT_USERNAME); without it there is NO link (null), nothing invented. */
  function botUrl(meta, entry) {
    if (meta && meta.request_unavailable) { return null; }
    var name = meta && meta.renter_bot;
    if (!name || !/^[A-Za-z0-9_]{3,64}$/.test(name)) { return null; }
    var code = entry && entry.start_code;
    return 'https://t.me/' + name + (code && /^[a-z0-9_]{1,64}$/.test(code) ? '?start=' + code : '');
  }

  /* A compact, public deep link for asking the renter bot to watch the current filters. */
  function needUrl(meta, filters) {
    if (!FLAGS.needNotify) { return null; }
    if (meta && meta.request_unavailable) { return null; }
    var name = meta && meta.renter_bot;
    if (!name || !/^[A-Za-z0-9_]{3,64}$/.test(name)) { return null; }
    var f = filters || emptyFilters();
    function ascii(v) {
      return String(v || '').toLowerCase().replace(/đ/g, 'd').normalize('NFD')
        .replace(/[\u0300-\u036f]/g, '').replace(/\s+/g, '').replace(/[^a-z0-9]/g, '');
    }
    var district = ascii(f.district) || 'a';
    var beds = (f.beds || []).filter(function (v) { return /^\d{1,2}$/.test(String(v)); }).join('x') || 'a';
    var prices = { any: 'a', '0-8': 'p0', '8-15': 'p1', '15-25': 'p2', '25+': 'p3' };
    var types = { apartment: 'ap', house: 'ho', studio: 'st', villa: 'vi' };
    var price = prices[f.price] || 'a', type = types[f.type] || 'a';
    function code(d, b) { return 'kn_' + d + '_' + b + '_' + price + '_' + type; }
    var out = code(district, beds);
    if (out.length > 64) { beds = 'a'; out = code(district, beds); }
    if (out.length > 64) {
      district = district.slice(0, Math.max(1, 64 - code('', beds).length));
      out = code(district, beds);
    }
    return /^[a-z0-9_]{1,64}$/.test(out) ? 'https://t.me/' + name + '?start=' + out : null;
  }

  /* ---------- router: the only reader of location / history ---------- */
  function parseLocation(loc) {
    loc = loc || root.location;
    var p = new URLSearchParams(loc.search), m = /^\/kho\/([^\/]+)\/?$/.exec(loc.pathname), f = emptyFilters();
    f.district = p.get('district') || '';
    f.beds = (p.get('beds') || '').split(',').filter(function (x) { return /^\d{1,2}$/.test(x); });
    f.type = p.get('type') || '';
    f.price = PRICE_BANDS[p.get('price')] ? p.get('price') : 'any';
    f.sort = ['new', 'asc', 'desc'].indexOf(p.get('sort')) > -1 ? p.get('sort') : 'new';
    var view = m ? 'detail' : (['list', 'compare'].indexOf(p.get('view')) > -1 ? p.get('view') : 'home');
    return { view: view, id: m ? decodeURIComponent(m[1]) : null, filters: f, q: p.get('q') || '', sheet: p.get('sheet') === '1', lang: p.get('lang') || '' };
  }
  function routeUrl(r) {
    var q = [];
    function add(k, v) { if (nonEmpty(v)) { q.push(k + '=' + encodeURIComponent(v)); } }
    if (r.view === 'detail') { return '/kho/' + encodeURIComponent(r.id) + (r.lang ? '?lang=' + r.lang : ''); }
    if (r.view !== 'home') { add('view', r.view); }
    var f = r.filters || emptyFilters();
    if (r.view === 'list') {
      add('q', r.q);
      add('district', f.district); add('beds', f.beds.join(',')); add('type', f.type);
      add('price', f.price !== 'any' ? f.price : ''); add('sort', f.sort !== 'new' ? f.sort : '');
      add('sheet', r.sheet ? '1' : '');
    }
    add('lang', r.lang);
    return '/kho' + (q.length ? '?' + q.join('&') : '');
  }
  var nav = {
    current: function () { return parseLocation(); },
    href: function () { return root.location.href; },
    go: function (r, replace) { root.history[replace ? 'replaceState' : 'pushState'](null, '', routeUrl(r)); },
    onPop: function (cb) { root.addEventListener('popstate', cb); },
    back: function () { root.history.back(); },
    canGoBack: function () { return root.history.length > 1; },
    lang: function (route) {
      var l = route.lang || prefs.get('lang') || '', nav2 = (root.navigator && root.navigator.language || '').slice(0, 2).toLowerCase();
      return I.LANGS.indexOf(l) > -1 ? l : (I.LANGS.indexOf(nav2) > -1 ? nav2 : 'vi');
    }
  };

  root.KhoData = {
    TYPES: TYPES, PRICE_BANDS: PRICE_BANDS, PAGE_SIZE: PAGE_SIZE, HOME_FEATURED: HOME_FEATURED, RETRY_AFTER_S: RETRY_AFTER_S, FLAGS: FLAGS,
    request: request, contactBeacon: contactBeacon, loadList: loadList, loadFeatured: loadFeatured, loadDetail: loadDetail, loadMeta: loadMeta, loadCompare: loadCompare,
    emptyFilters: emptyFilters, activeCount: activeCount, listParams: listParams,
    fmtMoney: fmtMoney, fmtDate: fmtDate, fmtGroup: fmtGroup, updated: updated, dataLang: dataLang, labelLang: labelLang,
    typeLabel: typeLabel, codeLabel: codeLabel, bedsText: bedsText, shortTitle: shortTitle,
    card: card, priceStory: priceStory, tableModel: tableModel, defaultTableType: defaultTableType, position: position, specs: specs, amenities: amenities,
    compareRows: compareRows, bestIndexes: bestIndexes, compare: compare, botUrl: botUrl, needUrl: needUrl, prefs: prefs, nav: nav,
    parseLocation: parseLocation, routeUrl: routeUrl
  };
  if (typeof module !== 'undefined' && module.exports) { module.exports = root.KhoData; }
})(typeof window !== 'undefined' ? window : globalThis);
