/* Bản tin thị trường v3 — dữ liệu chỉ qua api2.js, câu nghiệp vụ từ market-copy.js. */
(function () {
  'use strict';
  var App = window.TrueNestApp, API = window.TrueNestAPI, UI = window.TrueNestUI;
  var PF = window.TrueNestPlatform, C = window.TN_MARKET_TEXT || {};

  function esc(value) { return UI.esc(value == null ? '' : String(value)); }
  function copy(key, fallback) { return C[key] || fallback || ''; }
  function number(value) {
    if (value == null || value === '') return '—';
    return Number(value).toLocaleString('vi-VN', { maximumFractionDigits: 1 });
  }
  function money(value) { return value == null ? '—' : number(value) + ' tr'; }
  function pct(value) { return value == null ? '—' : number(value) + '%'; }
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
      ['todo', 'Nên làm'], ['market', 'Thị trường'], ['stats', 'Số liệu']
    ];
    return '<div class="mk3-head"><h1>Thị trường cho thuê</h1><p>' + esc(copy('mk2.screen.subtitle')) + '</p></div>' +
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
  function cardHtml(card) {
    var target = card.target || '';
    return '<article class="mk3-act"><span class="mk3-act__n">' + esc(card.n) + '</span><div class="mk3-act__body">' +
      '<h2>' + esc(card.title) + '</h2><p>' + esc(card.why) + '</p><div class="mk3-act__foot"><span>' + esc(card.sure) + '</span>' +
      (target ? '<a href="/v3' + esc(target) + '" data-go="' + esc(target) + '">' + esc(card.button) + ' ›</a>' : '') + '</div></div></article>';
  }
  function lockedHtml(data) {
    var todo = data.todo || {}, n = Number(todo.locked_count) || 0;
    if (!n) return '';
    var title = copy('mk2.free.title').replace('{n}', number(n));
    return '<div class="mk3-lock"><span class="mk3-lock__icon" aria-hidden="true">▣</span><b>' + esc(title) + '</b>' +
      '<p>' + esc(copy('mk2.free.body')) + '</p><a class="mk3-btn" href="/v3/profile/upgrade" data-go="/profile/upgrade">Xem gói Premium</a></div>';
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
    var beds = [['studio', 'Studio'], ['1', '1 PN'], ['2', '2 PN'], ['3+', '3 PN+']];
    return '<span class="mk3-label">Quận</span><div class="mk3-chips">' + districts.map(function (district) {
      return '<button type="button" class="' + (district === lookup.district ? 'is-on' : '') + '" data-market-district="' + esc(district) + '">' + esc(district) + '</button>';
    }).join('') + '</div><span class="mk3-label">Số phòng ngủ</span><div class="mk3-chips">' + beds.map(function (bed) {
      return '<button type="button" class="' + (bed[0] === lookup.bed ? 'is-on' : '') + '" data-market-bed="' + bed[0] + '">' + bed[1] + '</button>';
    }).join('') + '</div>';
  }
  function priceChart(lookup) {
    var min = Math.min(lookup.supply_p25 || 0, lookup.demand_median || lookup.supply_median || 0);
    var max = Math.max(lookup.supply_p75 || 0, lookup.supply_median || 0, lookup.demand_median || 0);
    var span = Math.max(1, max - min), posSupply = 100 * ((lookup.supply_median || min) - min) / span;
    var posDemand = 100 * ((lookup.demand_median || min) - min) / span;
    return '<div class="mk3-section">' + esc(copy('mk2.lk.chart.title')) + '</div><div class="mk3-card mk3-price">' +
      '<div class="mk3-pair"><div><span><i class="mk3-mark mk3-mark--supply"></i>Giá chào trung vị</span><b>' + money(lookup.supply_median) + '</b><small>' + number(lookup.supply_n) + ' tin · 30 ngày</small></div>' +
      '<div><span><i class="mk3-mark mk3-mark--demand"></i>Khách chịu trả trung vị</span><b>' + money(lookup.demand_median) + '</b><small>' + number(lookup.demand_budget_n) + ' khách ghi ngân sách</small></div></div>' +
      '<div class="mk3-range"><i style="left:' + posDemand + '%"></i><u style="left:' + posSupply + '%"></u></div><div class="mk3-range-label"><span>' + money(min) + '</span><span>Phần lớn ' + money(lookup.supply_p25) + '–' + money(lookup.supply_p75) + '</span><span>' + money(max) + '</span></div></div>';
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
    return '<div class="mk3-section">' + esc(copy('mk2.lk.compare').replace('{bed_label}', lookup.bed_label || (lookup.bed + ' phòng ngủ'))) + '</div>' +
      '<div class="mk3-card mk3-table"><table><thead><tr><th></th><th>Giá chào</th><th>Phần lớn</th><th>Khách trả</th></tr></thead><tbody>' + rows.map(function (row) {
        return '<tr><td>' + esc(row.district) + '</td><td>' + money(row.median) + '</td><td>' + number(row.p25) + '–' + number(row.p75) + '</td><td>' + (row.demand_median == null ? 'ít khách' : money(row.demand_median)) + '</td></tr>';
      }).join('') + '</tbody></table></div>';
  }
  function deltaBox(label, item) {
    item = item || {};
    return '<div class="mk3-stat"><span>' + esc(label) + '</span><b>' + number(item.this) + '</b><small>Tuần trước: ' + number(item.prev) + '</small></div>';
  }
  function weeklyHtml(weekly) {
    if (!weekly) return '';
    var apt = weekly.apt || {}, order = [['studio', 'Studio'], ['1', '1 phòng ngủ'], ['2', '2 phòng ngủ'], ['3+', '3 phòng trở lên']];
    var demand = weekly.demand || weekly.demand_n || {}, supply = weekly.supply || weekly.supply_n || {};
    var title = weekly.title || copy('mk2.wk.title').replace('{week}', weekly.week || '').replace('{prev_week}', weekly.prev_week || '');
    return '<h2 class="mk3-week-title">' + esc(title) + '</h2><div class="mk3-stat-grid">' +
      deltaBox(copy('mk2.wk.demand'), demand) + deltaBox(copy('mk2.wk.supply'), supply) + '</div>' +
      '<div class="mk3-section">' + esc(copy('mk2.wk.price')) + '</div><div class="mk3-card mk3-table"><table><thead><tr><th></th><th>Tuần này</th><th>Tuần trước</th><th></th></tr></thead><tbody>' +
      order.filter(function (pair) { return apt[pair[0]]; }).map(function (pair) { var row = apt[pair[0]]; return '<tr><td>' + pair[1] + '</td><td>' + money(row.this) + '</td><td>' + money(row.prev) + '</td><td>' + number(row.n) + ' tin</td></tr>'; }).join('') +
      '</tbody></table></div>';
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
      what: 'bản tin', skeleton: skeleton(), empty: emptyState(), errorHtml: errorState
    });
    ctx.el.addEventListener('click', function (event) {
      var nextTab = event.target.closest('[data-market-tab]');
      if (nextTab) { PF.haptic.select(); App.replace(tabPath(nextTab.getAttribute('data-market-tab'))); return; }
      var todoLink = event.target.closest('[data-market-todo]');
      if (todoLink) { PF.haptic.select(); App.replace('/market'); return; }
      var district = event.target.closest('[data-market-district]');
      if (district && lookup) { PF.haptic.select(); loadLookup(district.getAttribute('data-market-district'), lookup.bed); return; }
      var bed = event.target.closest('[data-market-bed]');
      if (bed && lookup) { PF.haptic.select(); loadLookup(lookup.district, bed.getAttribute('data-market-bed')); }
    });
    return { buttons: function () { return {}; } };
  }

  App.route('/market', 'Bản tin thị trường', screen);
  App.route('/market/thitruong', 'Bản tin thị trường', screen);
  App.route('/market/solieu', 'Bản tin thị trường', screen);
})();
