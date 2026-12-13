/* Bản tin thị trường v3 — dữ liệu chỉ qua api2.js, câu nghiệp vụ từ market-copy.js. */
(function () {
  'use strict';
  var App = window.TrueNestApp, API = window.TrueNestAPI, UI = window.TrueNestUI;
  var PF = window.TrueNestPlatform;
  /* Tiếng Anh (Khanh duyệt 12/12): bảng theo khoá TN_MARKET_TEXT_EN; ngôn ngữ chọn một lần lúc nạp (đổi ngôn ngữ thì tải lại trang). */
  var EN = !!(UI.lang && UI.lang() === 'en');
  var C = (EN && window.TN_MARKET_TEXT_EN) || window.TN_MARKET_TEXT || {};
  function L(vi, en) { return EN ? en : vi; }

  function esc(value) { return UI.esc(value == null ? '' : String(value)); }
  function copy(key, fallback) { return C[key] || fallback || ''; }
  function number(value) {
    if (value == null || value === '') return '—';
    return Number(value).toLocaleString(EN ? 'en-US' : 'vi-VN', { maximumFractionDigits: 1 });
  }
  function money(value) { return value == null ? '—' : number(value) + L(' tr', 'M'); }
  function cap(text) { return text ? text.charAt(0).toUpperCase() + text.slice(1) : ''; }
  function bedName(bed) { return cap(copy('mk2.bed.' + bed)); }
  function routeTab(path) {
    if (path === '/market/thitruong') return 'market';
    if (path === '/market/solieu') return 'stats';
    return 'todo';
  }
  function tabPath(tab) {
    return tab === 'market' ? '/market/thitruong' : tab === 'stats' ? '/market/solieu' : '/market';
  }
  function pageHead(tab) {
    var tabs = [
      ['todo', L('Nên làm', 'To do')], ['market', L('Thị trường', 'Market')], ['stats', L('Số liệu', 'Figures')]
    ];
    return '<div class="mk3-head"><h1>' + esc(L('Thị trường cho thuê', 'Rental market')) + '</h1><p>' + esc(copy('mk2.screen.subtitle')) + '</p></div>' +
      '<div class="mk3-seg" role="tablist">' + tabs.map(function (item) {
        return '<button type="button" role="tab" aria-selected="' + (tab === item[0] ? 'true' : 'false') +
          '" class="' + (tab === item[0] ? 'is-on' : '') + '" data-market-tab="' + item[0] + '">' + esc(item[1]) + '</button>';
      }).join('') + '</div>';
  }
  function state(icon, title, body, action) {
    return '<div class="mk3-state" role="status"><span class="mk3-state__icon" aria-hidden="true">' + icon + '</span>' +
      '<b>' + esc(title) + '</b><span>' + esc(body) + '</span>' + (action || '') + '</div>';
  }
  function emptyState() {
    return state('◷', copy('mk2.st.empty.title'), copy('mk2.st.empty.body'),
      '<a class="mk3-btn" href="/v3/market/thitruong" data-go="/market/thitruong">' + esc(copy('mk2.st.empty.btn')) + '</a>');
  }
  function errorState(error) {
    if (error && error.status === 401) return state('▣', copy('mk2.st.401.title'), copy('mk2.st.401.body'));
    return state('⌁', copy('mk2.st.net.title'), copy('mk2.st.net.body'),
      '<button type="button" class="mk3-btn" data-retry>' + esc(copy('mk2.st.net.btn')) + '</button>');
  }
  function skeleton() {
    return UI.skWrap('<div class="mk3-sk mk3-sk--lead"></div><div class="mk3-sk-grid"><div class="mk3-sk"></div><div class="mk3-sk"></div></div>' +
      '<div class="mk3-sk mk3-sk--label"></div><div class="mk3-sk mk3-sk--card"></div><div class="mk3-sk mk3-sk--label mk3-sk--short"></div><div class="mk3-sk mk3-sk--table"></div>');
  }
  function lead(text, stamp) {
    return '<div class="mk3-lead">' + esc(text) + (stamp ? '<small>' + esc(stamp) + '</small>' : '') + '</div>';
  }
  /* NENLAM9 12/12: 9 loại thẻ mới (bao-cao.md mục 3) — một câu kết luận + hình nhỏ; màu chỉ qua lớp CSS dùng token. */
  var NL = { demand: 1, budget_gap: 1, lease_gap: 1, unopened: 1, photos: 1, lease_edge: 1, pets: 1, lease_end: 1, result: 1 };
  function clamp(v) { return Math.max(0, Math.min(100, v)); }
  function span(lo, hi, v) { return clamp((v - lo) / Math.max(0.0001, hi - lo) * 100).toFixed(1); }
  function track(lo, hi, dots, band) {   /* thước ngang: dots [{v, cls, label}], band [a, b, cls] */
    var out = '<div class="mk3-tr">' + (band ? '<i class="mk3-tr__band ' + band[2] + '" style="left:' + span(lo, hi, band[0]) + '%;width:' +
      (span(lo, hi, band[1]) - span(lo, hi, band[0])).toFixed(1) + '%"></i>' : '') +
      dots.map(function (d) { return '<b class="mk3-tr__dot ' + d.cls + '" style="left:' + span(lo, hi, d.v) + '%"></b>'; }).join('') + '</div>';
    return out + '<div class="mk3-tr__lb">' + dots.map(function (d) {
      return '<span class="' + d.cls + '" style="left:' + Math.max(8, Math.min(92, Number(span(lo, hi, d.v)))) + '%">' + esc(d.label) + '</span>';
    }).join('') + '</div>';
  }
  function bars2(rows) {   /* [{label, v, max, text, cls}] */
    return '<div class="mk3-nlbars">' + rows.map(function (r) {
      return '<div><span>' + esc(r.label) + '</span><span class="mk3-bar__tr"><i class="' + (r.cls || '') + '" style="width:' +
        clamp(100 * (Number(r.v) || 0) / r.max).toFixed(0) + '%"></i></span><b>' + esc(r.text) + '</b></div>';
    }).join('') + '</div>';
  }
  function initials(name) {
    var parts = String(name || '?').trim().split(/\s+/);
    return ((parts[0] || '?').charAt(0) + (parts.length > 1 ? parts[parts.length - 1].charAt(0) : '')).toUpperCase();
  }
  function viz(card) {
    var n = card.nums || {}, k = card.kind;
    if (k === 'demand') {
      var days = n.days || [], top = Math.max.apply(null, [1].concat(days.map(function (d) { return d.n; })));
      return '<div class="mk3-days">' + days.map(function (d, i) {
        return '<div class="' + (i === days.length - 1 ? 'is-last' : '') + '"><i style="height:' + Math.max(8, Math.round(36 * d.n / top)) + 'px"></i><span>' + esc(d.day) + ' · ' + number(d.n) + '</span></div>';
      }).join('') + '</div>';
    }
    if (k === 'budget_gap') {
      var lo = n.budget - 1.5, hi = n.price + 1.5;
      /* MARKETVIZ2 13/12 luật màu chung: khách (ngân sách) = cam, căn/tin = xanh */
      return track(lo, hi, [{ v: n.budget, cls: 'is-o', label: money(n.budget) }, { v: n.price, cls: 'is-b', label: money(n.price) }], [n.budget, n.price, 'is-gap']);
    }
    if (k === 'send' && n.price != null && n.week_median != null) {   /* kiểu A: tô vùng tin đắt hơn căn */
      var a = Math.min(n.price, n.week_median) - 3, z = Math.max(n.price, n.week_median) + 3;
      return track(a, z, [{ v: n.price, cls: 'is-o', label: money(n.price) }, { v: n.week_median, cls: 'is-b', label: money(n.week_median) }], [n.price, z, 'is-more']);
    }
    if (k === 'photos') {
      var slots = Math.max(8, (n.min || 5) + 3), out = '<div class="mk3-ph">';
      for (var i = 0; i < slots; i++) out += '<i class="' + (i < n.photos ? 'is-on' : '') + '"></i>';
      return out + '</div>';
    }
    if (k === 'lease_edge') return bars2([{ label: copy('mk2.wk.fields.ask'), v: n.ask, max: 10, text: n.ask + '/10', cls: 'o' }, { label: copy('mk2.wk.fields.has'), v: n.has, max: 10, text: n.has + '/10' }]);
    if (k === 'pets') return bars2([{ label: copy('mk2.wk.fields.ask'), v: n.need_per100, max: 100, text: n.need_per100 + '/100', cls: 'o' }, { label: copy('mk2.wk.fields.has'), v: n.per100, max: 100, text: n.per100 + '/100' }]);
    if (k === 'lease_gap') {
      return '<div class="mk3-pair2"><div><b>' + esc(L('{n} tháng', '{n} months').replace('{n}', number(n.want))) + '</b></div><div class="is-o"><b>≥ ' + esc(L('{n} tháng', '{n} months').replace('{n}', number(n.need))) + '</b></div></div>';
    }
    if (k === 'unopened') {
      var tones = ['is-p', 'is-t', 'is-b'];
      return '<div class="mk3-who">' + (n.clients || []).map(function (c, i) {
        return '<div><span class="mk3-av ' + tones[i % 3] + '">' + esc(initials(c.name)) + '</span><span>' + esc(c.name) + '</span></div>';
      }).join('') + '</div>';
    }
    if (k === 'lease_end' && n.months) {
      var total = n.months * 30.44, used = Math.max(0, total - n.days_left);
      return track(0, total, [{ v: used, cls: 'is-o', label: '' }], [0, used, 'is-used']).replace('<div class="mk3-tr__lb">', '<div class="mk3-tr__lb" hidden>');
    }
    if (k === 'result') {
      var mx = Math.max(1, n.before, n.after);
      return '<div class="mk3-res"><div><b>' + number(n.before) + '</b><i style="height:' + Math.max(6, Math.round(44 * n.before / mx)) + 'px"></i></div>' +
        '<div class="is-o"><b>' + number(n.after) + '</b><i style="height:' + Math.max(6, Math.round(44 * n.after / mx)) + 'px"></i></div></div>';
    }
    return '';
  }
  function openAttr(card, target) {
    return ' href="/v3' + esc(target) + '" data-go="' + esc(target) + '" data-market-open="' + esc(card.kind) + '" data-market-key="' + esc(card.key == null ? '' : card.key) + '"';
  }
  function cardHtml(card) {
    var target = card.target || '';
    if (NL[card.kind]) {
      return '<article class="mk3-act mk3-act--nl" data-kind="' + esc(card.kind) + '"><div class="mk3-act__top"><span class="mk3-act__n">' + esc(card.n) + '</span>' +
        '<h2>' + esc(card.title) + '</h2>' + (target ? '<a' + openAttr(card, target) + '>' + esc(card.button) + ' ›</a>' : '') + '</div>' +
        '<p>' + esc(card.why) + '</p>' + viz(card) + '</article>';
    }
    return '<article class="mk3-act" data-kind="' + esc(card.kind) + '"><span class="mk3-act__n">' + esc(card.n) + '</span><div class="mk3-act__body">' +
      '<h2>' + esc(card.title) + '</h2><p>' + esc(card.why) + '</p>' + viz(card) + '<div class="mk3-act__foot"><span>' + esc(card.sure) + '</span>' +
      (target ? '<a' + openAttr(card, target) + '>' + esc(card.button) + ' ›</a>' : '') + '</div></div></article>';
  }
  function lockedHtml(data) {
    var todo = data.todo || {}, n = Number(todo.locked_count) || 0;
    if (!n) return '';
    var title = copy('mk2.free.title').replace('{n}', number(n));
    return '<div class="mk3-lock"><span class="mk3-lock__icon" aria-hidden="true">▣</span><b>' + esc(title) + '</b>' +
      '<p>' + esc(copy('mk2.free.body')) + '</p><a class="mk3-btn" href="/v3/profile/upgrade" data-go="/profile/upgrade">' + esc(L('Xem gói Premium', 'See the Premium plan')) + '</a></div>';
  }
  function todoHtml(data) {
    var todo = data.todo;
    if (!todo) return data.status === 'chua_ve' ? emptyState() : '';
    var cards = todo.cards || [];
    return lead(todo.lead, todo.stamp) + cards.map(cardHtml).join('') + lockedHtml(data) +
      (todo.foot ? '<p class="mk3-foot">' + esc(todo.foot) + '</p>' : '');
  }
  /* MARKETVIZ2 13/12 (Khanh duyệt kiểu A mọi khối): mỗi khối một thẻ — nhãn, một câu kết luận, hình nhỏ, dòng nguồn.
     Câu và số do máy chủ dựng từ bảng câu duyệt (db/market/blocks.py); ở đây chỉ vẽ. Tông: o = khách (cam), b = tin (xanh),
     n = trung tính, h = tuần trước (chấm rỗng); màu chỉ qua lớp CSS dùng token. */
  function at(lo, hi, v) { return span(lo, hi, v) + '%'; }
  function legendHtml(items) {
    if (!items || !items.length) return '';
    return '<div class="mk4-legend">' + items.map(function (it) {
      return '<span>' + (it.tone ? '<i class="t-' + esc(it.tone) + '"></i>' : '') + esc(it.text) + '</span>';
    }).join('') + '</div>';
  }
  function vizHtml(v) {
    if (!v) return '';
    if (v.type === 'tiles') {
      return '<div class="mk4-tiles">' + (v.tiles || []).map(function (t) {
        return '<div class="mk4-tile"><span>' + esc(t.label) + '</span><b>' + esc(t.value) + '</b><small>' +
          (t.delta ? '<em>' + esc(t.delta) + '</em><br>' : '') + esc(t.prev || '') + '</small></div>';
      }).join('') + '</div>';
    }
    if (v.type === 'bars') {
      return legendHtml(v.legend) + '<div class="mk3-nlbars mk4-bars">' + (v.rows || []).map(function (r) {
        return '<div><span>' + esc(r.label) + '</span><span class="mk3-bar__tr"><i class="t-' + esc(r.tone) + '" style="width:' +
          clamp(100 * (Number(r.v) || 0) / (v.max || 100)).toFixed(1) + '%"></i></span><b>' + esc(r.text) + '</b></div>';
      }).join('') + '</div>';
    }
    if (v.type === 'track') {
      return track(v.lo, v.hi, (v.dots || []).map(function (d) { return { v: d.v, cls: 't-' + d.tone, label: d.label }; }),
        v.band ? [v.band[0], v.band[1], 'is-gap'] : null);
    }
    if (v.type === 'cols') {
      var top = Math.max.apply(null, [1].concat((v.cols || []).map(function (c) { return Number(c.v) || 0; })));
      return '<div class="mk4-res">' + (v.cols || []).map(function (c) {
        return '<div class="t-' + esc(c.tone) + '"><b>' + esc(c.text) + '</b><i style="height:' + Math.max(6, Math.round(48 * (Number(c.v) || 0) / top)) +
          'px"></i><span>' + esc(c.label) + '</span></div>';
      }).join('') + '</div>';
    }
    if (v.type === 'ruler') {
      var out = '<div class="mk4-ruler"><div class="tr">';
      if (v.band) out += '<i class="band" style="left:' + at(v.lo, v.hi, v.band[0]) + ';width:' + (span(v.lo, v.hi, v.band[1]) - span(v.lo, v.hi, v.band[0])).toFixed(1) + '%"></i>';
      (v.dots || []).forEach(function (d) { out += '<b class="dot t-' + esc(d.tone) + '" style="left:' + at(v.lo, v.hi, d.v) + '"></b>'; });
      (v.dots || []).forEach(function (d) {
        out += '<span class="lb ' + (d.tone === 'o' ? 'dn' : 'up') + ' t-' + esc(d.tone) + '" style="left:' + Math.max(12, Math.min(88, Number(span(v.lo, v.hi, d.v)))) + '%">' + esc(d.label) + '</span>';
      });
      out += '</div></div><div class="mk4-ticks">' + (v.ticks || []).map(function (t) { return '<span style="left:' + at(v.lo, v.hi, t) + '">' + number(t) + '</span>'; }).join('') + '</div>';
      return out + legendHtml(v.legend);
    }
    if (v.type === 'levels') {
      return '<div class="mk3-levels mk4-levels">' + (v.rows || []).map(function (r) {
        return '<div><b>' + esc(r.label) + '</b><span><i style="width:' + clamp(Number(r.v) || 0).toFixed(0) + '%"></i></span><strong>' + esc(r.text) + '</strong></div>';
      }).join('') + '</div>';
    }
    if (v.type === 'rows') {
      var rows = '<div class="mk4-rows">' + (v.rows || []).map(function (r) {
        var t = '';
        if (r.band) t += '<i class="band" style="left:' + at(v.lo, v.hi, r.band[0]) + ';width:' + (span(v.lo, v.hi, r.band[1]) - span(v.lo, v.hi, r.band[0])).toFixed(1) + '%"></i>';
        if (r.seg) t += '<i class="seg" style="left:' + at(v.lo, v.hi, r.seg[0]) + ';width:' + (span(v.lo, v.hi, r.seg[1]) - span(v.lo, v.hi, r.seg[0])).toFixed(1) + '%"></i>';
        (r.dots || []).forEach(function (d) { t += '<b class="d t-' + esc(d.tone) + '" style="left:' + at(v.lo, v.hi, d.v) + '"></b>'; });
        return '<div class="' + (r.on ? 'is-on' : '') + '"><span>' + esc(r.label) + '</span><span class="mk4-tk">' + t + '</span><b>' + esc(r.text) + '</b></div>';
      }).join('') + '</div>';
      if (v.ticks && v.ticks.length) {
        rows += '<div class="mk4-axis"><div></div><div>' + v.ticks.map(function (t) { return '<span style="left:' + at(v.lo, v.hi, t) + '">' + number(t) + '</span>'; }).join('') + '</div><div></div></div>';
      }
      return rows + legendHtml(v.legend);
    }
    if (v.type === 'top') {
      return '<div class="mk4-top">' + (v.rows || []).map(function (r) {
        return '<div><span>' + esc(r.label) + '</span><span class="mk4-tk"><i style="width:' + clamp(100 * (Number(r.v) || 0) / (v.max || 100)).toFixed(0) + '%"></i></span><b>' + arrowMark(r.arrow) + esc(r.text) + '</b></div>';
      }).join('') + '</div>';
    }
    return '';
  }
  function arrowMark(arrow) {
    return arrow === 'up' ? '<em aria-hidden="true">▲</em>' : arrow === 'down' ? '<em aria-hidden="true">▼</em>' : '';
  }
  function blockHtml(b) {
    var link = b.link_card == null ? '' : '<button type="button" data-market-todo="' + esc(b.link_card) + '">' + esc(b.link || '') + ' ›</button>';
    return '<article class="mk3-act mk3-act--nl mk4-blk" data-block="' + esc(b.kind) + '"><div class="mk3-act__top"><h2>' + esc(b.label) + '</h2>' + link + '</div>' +
      (b.lead ? '<p>' + esc(b.lead) + '</p>' : '') + (b.why ? '<p class="mk4-why">' + esc(b.why) + '</p>' : '') +
      vizHtml(b.viz) + (b.src ? '<p class="mk4-src">' + esc(b.src) + '</p>' : '') + '</article>';
  }
  function foot(text) { return text ? '<p class="mk3-foot">' + esc(text) + '</p>' : ''; }
  function marketHtml(data) {
    var market = data.market;
    if (!market) return lockedHtml(data);
    var blocks = market.blocks || [];
    return (market.stamp ? '<p class="mk4-stamp">' + esc(market.stamp) + '</p>' : '') +
      (blocks.length ? blocks.map(blockHtml).join('') : lead(market.lead)) + foot(market.foot);
  }
  function lookupChips(lookup) {
    var districts = (lookup.compare || []).map(function (row) { return row.district; });
    if (districts.indexOf(lookup.district) < 0) districts.unshift(lookup.district);
    var names = {};
    (lookup.compare || []).forEach(function (row) { names[row.district] = row.district_label || row.district; });
    names[lookup.district] = lookup.district_label || names[lookup.district] || lookup.district;
    var beds = EN ? [['studio', bedName('studio')], ['1', bedName('1')], ['2', bedName('2')], ['3+', bedName('3+')]] :
      [['studio', 'Studio'], ['1', '1 PN'], ['2', '2 PN'], ['3+', '3 PN+']];
    return '<span class="mk3-label">' + esc(L('Quận', 'District')) + '</span><div class="mk3-chips">' + districts.map(function (district) {
      return '<button type="button" class="' + (district === lookup.district ? 'is-on' : '') + '" data-market-district="' + esc(district) + '">' + esc(names[district]) + '</button>';
    }).join('') + '</div><span class="mk3-label">' + esc(L('Số phòng ngủ', 'Bedrooms')) + '</span><div class="mk3-chips">' + beds.map(function (bed) {
      return '<button type="button" class="' + (bed[0] === lookup.bed ? 'is-on' : '') + '" data-market-bed="' + bed[0] + '">' + esc(bed[1]) + '</button>';
    }).join('') + '</div>';
  }
  function weeklyHtml(weekly) {
    if (!weekly) return '';
    return (weekly.section ? '<div class="mk4-week">' + esc(weekly.section) + '</div>' : '') +
      (weekly.blocks || []).map(blockHtml).join('') + foot(weekly.foot);
  }
  function statsHtml(data, lookup) {
    if (!data.stats) return lockedHtml(data);
    if (!lookup) return skeleton();
    return '<div data-market-lookup>' + lookupChips(lookup) + (lookup.blocks || []).map(blockHtml).join('') +
      foot(copy('mk2.lk.foot')) + weeklyHtml(data.stats.weekly) + foot(copy('mk2.data.fine')) + '</div>';
  }

  function screen(ctx) {
    var tab = routeTab(ctx.path), body, data = null, lookup = null, lookupSeq = 0;
    ctx.el.innerHTML = '<section class="mk3-page">' + pageHead(tab) + '<div data-market-body></div></section>';
    body = ctx.el.querySelector('[data-market-body]');
    function render(payload) {
      data = payload;
      if (tab === 'todo') return todoHtml(payload);
      if (tab === 'market') return marketHtml(payload);
      lookup = payload.stats && payload.stats.lookup;
      return statsHtml(payload, lookup);
    }
    function loadLookup(district, bed) {
      var seq = ++lookupSeq, box = ctx.el.querySelector('[data-market-body]');
      box.innerHTML = skeleton();
      API.marketLookup(district, bed).then(function (next) {
        if (seq !== lookupSeq) return;
        lookup = next; box.innerHTML = statsHtml(data, lookup);
      }, function (error) { if (seq === lookupSeq) box.innerHTML = errorState(error); });
    }
    UI.load(body, function () { return API.market(); }, render, {
      what: L('bản tin', 'the bulletin'), skeleton: skeleton(), empty: emptyState(), errorHtml: errorState
    });
    ctx.el.addEventListener('click', function (event) {
      var nextTab = event.target.closest('[data-market-tab]');
      if (nextTab) { PF.haptic.select(); App.replace(tabPath(nextTab.getAttribute('data-market-tab'))); return; }
      var opened = event.target.closest('[data-market-open]');
      if (opened && API.marketOpen) {   /* đếm bấm (NENLAM9): không chặn điều hướng, lỗi mạng bỏ qua */
        API.marketOpen(opened.getAttribute('data-market-open'), opened.getAttribute('data-market-key') || '').then(null, function () {});
      }
      var todoLink = event.target.closest('[data-market-todo]');
      if (todoLink) { PF.haptic.select(); App.replace('/market'); return; }
      var district = event.target.closest('[data-market-district]');
      if (district && lookup) { PF.haptic.select(); loadLookup(district.getAttribute('data-market-district'), lookup.bed); return; }
      var bed = event.target.closest('[data-market-bed]');
      if (bed && lookup) { PF.haptic.select(); loadLookup(lookup.district, bed.getAttribute('data-market-bed')); }
    });
    return { buttons: function () { return {}; } };
  }

  /* Nạp muộn (LAZYMARKET 11/12): route /market đăng ký ở pages-hub.js, tệp này chỉ tải khi mở màn. */
  window.TrueNestMarketScreen = screen;
})();
