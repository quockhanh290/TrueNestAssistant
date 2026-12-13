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
  /* Khanh 11/12: một số lẻ mọi chỗ (71,2% · 57,0% · 5,8%) — mọi % trên màn dùng chung pctBar. */
  function pct(value) { return pctBar(value); }
  function fill(key, values) {
    var text = copy(key);
    Object.keys(values || {}).forEach(function (name) { text = text.split('{' + name + '}').join(values[name]); });
    return text;
  }
  /* Khanh duyệt 12/12: «{n} listings», 1 thì «1 listing»; Việt giữ «{n} tin». */
  function listingsText(n) { return EN ? (Number(n) === 1 ? '1 listing' : number(n) + ' listings') : number(n) + ' tin'; }
  function cap(text) { return text ? text.charAt(0).toUpperCase() + text.slice(1) : ''; }
  function bedName(bed) { return cap(copy('mk2.bed.' + bed)); }
  function pctBar(value) {
    if (value == null) return '—';
    var out = (Math.round(Number(value) * 10) / 10).toFixed(1).replace('.', ',') + '%';
    return EN ? out.replace(',', '.') : out;
  }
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
      return track(lo, hi, [{ v: n.budget, cls: 'is-b', label: money(n.budget) }, { v: n.price, cls: 'is-o', label: money(n.price) }], [n.budget, n.price, 'is-gap']);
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
  function marketHtml(data) {
    var market = data.market;
    if (!market) return lockedHtml(data);
    return lead(market.lead, market.stamp) + (market.items || []).map(function (item) {
      var link = item.link_card == null ? '' : '<button type="button" data-market-todo="' + esc(item.link_card) + '">' +
        esc(copy('mk2.ins.link').replace('{n}', item.link_card)) + '</button>';
      return '<article class="mk3-ins"><h2>' + esc(item.title) + '</h2><p>' + esc(item.why) + '</p>' + link + '</article>';
    }).join('') + (market.foot ? '<p class="mk3-foot">' + esc(market.foot) + '</p>' : '');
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
  function ruler(lookup) {
    var supply = lookup.supply_median, demand = lookup.demand_median, p25 = lookup.supply_p25, p75 = lookup.supply_p75;
    var vals = [supply, demand, p25, p75].filter(function (v) { return v != null; });
    if (!vals.length) return '';
    var lo = Math.max(0, Math.floor((Math.min.apply(null, vals) - 4) / 5) * 5);
    var hi = Math.ceil((Math.max.apply(null, vals) + 4) / 5) * 5;
    function x(v) { return (14 + (v - lo) / Math.max(1, hi - lo) * 312).toFixed(1); }
    function lx(v) { return Math.max(46, Math.min(294, Number(x(v)))).toFixed(1); }
    var out = '<svg class="mk3-ruler" viewBox="0 0 340 118" role="img">';
    if (p25 != null && p75 != null) out += '<rect class="mk3-ruler__band" x="' + x(p25) + '" y="54" width="' + (x(p75) - x(p25)).toFixed(1) + '" height="20" rx="10"/>';
    out += '<line class="mk3-ruler__ax" x1="14" x2="326" y1="64" y2="64"/>';
    for (var t = Math.ceil(lo / 5) * 5; t <= hi; t += 5) {
      out += '<line class="mk3-ruler__st" x1="' + x(t) + '" x2="' + x(t) + '" y1="74" y2="78"/><text x="' + x(t) + '" y="92" text-anchor="middle">' + t + '</text>';
    }
    if (demand != null) out += '<circle class="mk3-ruler__dd" cx="' + x(demand) + '" cy="64" r="8"/><text class="mk3-ruler__lb" x="' + lx(demand) + '" y="42" text-anchor="middle">' + esc(fill('mk2.lk.ruler.demand', { price: number(demand) })) + '</text>';
    if (supply != null) out += '<circle class="mk3-ruler__ds" cx="' + x(supply) + '" cy="64" r="8"/><text class="mk3-ruler__lb" x="' + lx(supply) + '" y="24" text-anchor="middle">' + esc(fill('mk2.lk.ruler.supply', { price: number(supply) })) + '</text><line class="mk3-ruler__st" x1="' + x(supply) + '" x2="' + x(supply) + '" y1="28" y2="55"/>';
    if (p25 != null && p75 != null) out += '<text x="170" y="108" text-anchor="middle">' + esc(fill('mk2.lk.ruler.band', { range: number(p25) + '–' + number(p75) })) + '</text>';
    return out + '</svg>';
  }
  function priceChart(lookup) {
    return '<div class="mk3-section">' + esc(copy('mk2.lk.chart.title')) + '</div><div class="mk3-card mk3-price">' +
      '<div class="mk3-pair"><div><span><i class="mk3-mark mk3-mark--supply"></i>' + esc(copy('mk2.lk.supply')) + '</span><b>' + money(lookup.supply_median) + '</b><small>' + esc(L(number(lookup.supply_n) + ' tin · 30 ngày', number(lookup.supply_n) + ' listings · 30 days')) + '</small></div>' +
      '<div><span><i class="mk3-mark mk3-mark--demand"></i>' + esc(copy('mk2.lk.demand')) + '</span><b>' + money(lookup.demand_median) + '</b><small>' + esc(L(number(lookup.demand_budget_n) + ' khách ghi ngân sách', number(lookup.demand_budget_n) + ' renters gave a budget')) + '</small></div></div>' +
      ruler(lookup) + '</div>';
  }
  function levelsHtml(lookup) {
    return '<div class="mk3-section">' + esc(copy('mk2.lk.levels')) + '</div><div class="mk3-card mk3-levels">' + (lookup.levels || []).map(function (level) {
      var width = Math.max(0, Math.min(100, Number(level.pct) || 0));
      return '<div><b>' + money(level.price) + '</b><span><i style="width:' + width + '%"></i></span><strong>' + pct(level.pct) + '</strong></div>';
    }).join('') + '</div>';
  }
  function compareHtml(lookup) {
    var rows = lookup.compare || [];
    if (!rows.length) return '';
    return '<div class="mk3-section">' + esc(copy('mk2.lk.compare').replace('{bed_label}', lookup.bed_label || L(lookup.bed + ' phòng ngủ', lookup.bed + '-bedroom'))) + '</div>' +
      '<div class="mk3-card mk3-table"><table><thead><tr><th></th><th>' + esc(L('Giá chào', 'Asking')) + '</th><th>' + esc(L('Phần lớn', 'Most')) + '</th><th>' + esc(L('Khách trả', 'Renters pay')) + '</th></tr></thead><tbody>' + rows.map(function (row) {
        return '<tr><td>' + esc(row.district_label || row.district) + '</td><td>' + money(row.median) + '</td><td>' + number(row.p25) + '–' + number(row.p75) + '</td><td>' + (row.demand_median == null ? esc(L('ít khách', 'few renters')) : money(row.demand_median)) + '</td></tr>';
      }).join('') + '</tbody></table></div>';
  }
  function deltaBox(label, item) {
    item = item || {};
    return '<div class="mk3-stat"><span>' + esc(label) + '</span><b>' + number(item.this) + '</b><small>' + esc(L('Tuần trước: ', 'Last week: ')) + number(item.prev) + '</small></div>';
  }
  var BED_ORDER = ['studio', '1', '2', '3+'], SCALE = 70;
  function arrowMark(arrow) {
    return arrow === 'up' ? '<em class="mk3-arrow mk3-arrow--up" aria-hidden="true">▲</em>' :
      arrow === 'down' ? '<em class="mk3-arrow mk3-arrow--down" aria-hidden="true">▼</em>' : '';
  }
  function width(value) { return Math.max(2, Math.min(100, 100 * (Number(value) || 0) / SCALE)).toFixed(0); }
  function bar1(label, value, arrow) {
    return '<div class="mk3-bar"><span class="mk3-bar__t">' + esc(label) + '</span><span class="mk3-bar__tr"><i style="width:' + width(value) + '%"></i></span><span class="mk3-bar__p">' + arrowMark(arrow) + pctBar(value) + '</span></div>';
  }
  function bar2(label, a, b) {
    return '<div class="mk3-bar mk3-bar--2"><span class="mk3-bar__t">' + esc(label) + '</span><span><span class="mk3-bar__tr"><i style="width:' + width(a) + '%"></i></span><span class="mk3-bar__tr"><i class="o" style="width:' + width(b) + '%"></i></span></span><span class="mk3-bar__p">' + pctBar(a) + '<br>' + pctBar(b) + '</span></div>';
  }
  function legend(blue, orange) {
    return '<div class="mk3-legend"><span><i></i>' + esc(blue) + '</span><span><i class="o"></i>' + esc(orange) + '</span></div>';
  }
  function topicsBlock(block) {
    var rows = (block && block.rows) || [];
    if (!rows.length) return '';
    return '<div class="mk3-section">' + esc(copy('mk2.wk.topics')) + '</div><div class="mk3-card mk3-blk" data-wk-block="topics">' +
      rows.map(function (row) { return bar1(row.label, row.pct, row.arrow); }).join('') + '</div>';
  }
  function budgetBlock(block) {
    var rows = (block && block.rows) || [];
    if (!rows.length) return '';
    return '<div class="mk3-section">' + esc(copy('mk2.wk.budget')) + '</div><div class="mk3-card mk3-blk" data-wk-block="budget">' +
      (block.lead ? '<p class="mk3-blk__lead" data-copy="mk2.wk.budget.lead">' + esc(block.lead) + '</p>' : '') +
      '<table class="mk3-wk-table"><thead><tr><th></th><th>' + esc(copy('mk2.wk.budget.demand')) + '</th><th>' + esc(copy('mk2.wk.budget.supply')) + '</th><th></th></tr></thead><tbody>' +
      rows.map(function (row) {
        var tail = fill(row.few ? 'mk2.wk.budget.few' : 'mk2.wk.budget.n', { n: number(row.n) });
        return '<tr><td>' + esc(bedName(row.bed)) + '</td><td><b>' + money(row.budget_median) + '</b></td><td><b>' + money(row.supply_median) + '</b></td><td class="n">' + esc(tail) + '</td></tr>';
      }).join('') + '</tbody></table></div>';
  }
  function fieldsBlock(block) {
    var rows = (block && block.rows) || [];
    if (!rows.length) return '';
    return '<div class="mk3-section">' + esc(copy('mk2.wk.fields')) + '</div><div class="mk3-card mk3-blk" data-wk-block="fields">' +
      legend(copy('mk2.wk.fields.ask'), copy('mk2.wk.fields.has')) +
      rows.map(function (row) { return bar2(row.label, row.ask_pct, row.field_pct); }).join('') + '</div>';
  }
  function areasBlock(block) {
    var rows = (block && block.rows) || [];
    if (!rows.length) return '';
    return '<div class="mk3-section">' + esc(copy('mk2.wk.areas')) + '</div><div class="mk3-card mk3-blk" data-wk-block="areas">' +
      (block.lead ? '<p class="mk3-blk__lead">' + esc(block.lead) + '</p>' : '') +
      legend(copy('mk2.wk.areas.demand'), copy('mk2.wk.areas.supply')) +
      rows.map(function (row) { return bar2(row.district_label || row.district, row.demand_pct, row.supply_pct); }).join('') + '</div>';
  }
  function weeklyHtml(weekly) {
    if (!weekly) return '';
    var apt = weekly.apt || {};
    var demand = weekly.demand || weekly.demand_n || {}, supply = weekly.supply || weekly.supply_n || {};
    var title = weekly.title || fill('mk2.wk.title', { week: weekly.week_label || '', prev_week: weekly.prev_week_label || '' });
    return '<h2 class="mk3-week-title">' + esc(title) + '</h2><div class="mk3-stat-grid">' +
      deltaBox(copy('mk2.wk.demand'), demand) + deltaBox(copy('mk2.wk.supply'), supply) + '</div>' +
      '<div class="mk3-section">' + esc(copy('mk2.wk.price')) + '</div><div class="mk3-card mk3-table"><table><thead><tr><th></th><th>' + esc(L('Tuần này', 'This week')) + '</th><th>' + esc(L('Tuần trước', 'Last week')) + '</th><th></th></tr></thead><tbody>' +
      BED_ORDER.filter(function (bed) { return apt[bed]; }).map(function (bed) {
        var row = apt[bed];
        return '<tr><td>' + esc(bedName(bed)) + '</td><td>' + arrowMark(row.arrow) + money(row.this) + '</td><td>' + money(row.prev) + '</td><td>' + listingsText(row.n) + '</td></tr>';
      }).join('') + '</tbody></table></div>' +
      topicsBlock(weekly.topics) + budgetBlock(weekly.budget) + fieldsBlock(weekly.fields) + areasBlock(weekly.areas) +
      (weekly.foot ? '<p class="mk3-foot">' + esc(weekly.foot) + '</p>' : '');
  }
  function statsHtml(data, lookup) {
    if (!data.stats) return lockedHtml(data);
    if (!lookup) return skeleton();
    return '<div data-market-lookup>' + lookupChips(lookup) + priceChart(lookup) + levelsHtml(lookup) + compareHtml(lookup) +
      '<p class="mk3-foot">' + esc(copy('mk2.lk.foot')) + '</p>' + weeklyHtml(data.stats.weekly) + '<p class="mk3-foot">' + esc(copy('mk2.data.fine')) + '</p></div>';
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
