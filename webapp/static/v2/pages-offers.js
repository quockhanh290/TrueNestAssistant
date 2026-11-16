/* Renter proposal comparison. The server owns every rule and every visible phrase. */
(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI;
  var TEXT_STORE = 'truenest-offer-texts';
  /* Language-neutral last resort; normal copy always comes from renter_text.py. */
  var FALLBACK_TEXTS = {
    offer_title: 'TrueNest', offer_loading: '…', offer_empty: '—',
    offer_error_network: '⚠', offer_session_expired: '⌛', offer_retry: '↻',
    renter_reopen_bot: '↗', hub_open_bot: '↗'
  };
  var pending = {}, offerLists = {};

  function savedTexts() {
    try { return JSON.parse(root.sessionStorage.getItem(TEXT_STORE) || '{}') || {}; } catch (_) { return {}; }
  }
  function rememberTexts(value) {
    try { root.sessionStorage.setItem(TEXT_STORE, JSON.stringify(value || {})); } catch (_) {}
  }

  function fill(value, slots) {
    return String(value || '').replace(/\{([^}]+)\}/g, function (_, key) {
      return slots && slots[key] != null ? String(slots[key]) : '';
    });
  }

  /* KHO S6: compact on cards, complete on the home detail page. */
  function positionLine(home, detail) {
    var pos = home.price_position;
    if (!pos || !pos.state) return '';
    var mark = { below: '↓', above: '↑', about: '=', unknown: 'i' }[pos.state] || '';
    return '<span class="' + (detail ? 'offer-detail__pos' : 'offer-home__pos') + ' offer-home__pos--' +
      UI.esc(pos.state) + '" data-price-position="' + UI.esc(pos.state) + '">' +
      '<span aria-hidden="true">' + mark + '</span> ' + UI.esc(pos.text || '') + '</span>';
  }

  App.route('/offers/:id', '', function (ctx) {
    var data = null, publicTexts = savedTexts(), selected = {}, view = 'list', alive = true;
    var carried = pending[ctx.params.id] || (pending[ctx.params.id] = {});
    var sending = false, saveError = null, screenState = 'loading', lastSkipped = null, showSkipped = false;
    var filters = { area: null, price_max: null }, draftFilters = { area: null, price_max: null };

    function text(key) { return data && data.texts && data.texts[key] || publicTexts[key] || FALLBACK_TEXTS[key] || ''; }
    function viewingAt(ts) { if (data && data.lang === 'en') return UI.enStamp(ts); var p = {}; new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Ho_Chi_Minh', hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit', hourCycle: 'h23' }).formatToParts(new Date(Number(ts) * 1000)).forEach(function (x) { p[x.type] = x.value; }); return p.hour + ':' + p.minute + ' ' + p.day + '/' + p.month; }
    function viewingText(home) { return home.viewing_state ? fill(text('offer_viewing_' + home.viewing_state), { at: home.viewing_at ? viewingAt(home.viewing_at) : '' }) : ''; }
    function applyLabel(n) { return fill(text('offer_filter_apply'), { n: '\b' + n + '\b' }); }
    function broker(key) { return (data && data.brokers || []).filter(function (item) { return item.key === key; })[0]; }
    function chosenKeys() { return Object.keys(selected).filter(function (key) { return selected[key]; }); }
    function activeHomes() { return (data && data.homes || []).filter(function (home) { return !home.skipped; }); }
    function skippedHomes() { return (data && data.homes || []).filter(function (home) { return home.skipped; }); }
    function schedulableKeys() { return chosenKeys().filter(function (key) { var home = (data.homes || []).filter(function (item) { return item.key === key; })[0]; return home && home.schedule_allowed !== false; }); }
    function state(kind, retry) {
      screenState = kind;
      var labels = { loading: 'offer_loading', empty: 'offer_empty', network: 'offer_error_network',
        session: 'offer_session_expired', missing: 'offer_empty' };
      var message = text(labels[kind]);
      var help = kind === 'session' || kind === 'network' ? text('renter_reopen_bot') : '';
      var body = kind === 'loading' ? '<p class="sr-only" role="status">' + UI.esc(message) + '</p><div class="renter-skeleton renter-skeleton--pills" data-skeleton></div><div class="renter-skeleton renter-skeleton--photo" data-skeleton></div><div class="renter-skeleton" data-skeleton></div><div class="renter-skeleton" data-skeleton></div>' :
        '<section class="renter-state" data-state-block role="status" data-q="main"><span class="renter-state__icon" aria-hidden="true">' +
        UI.ICON[{ session: 'lock', network: 'alert', empty: 'home', missing: 'home' }[kind] || 'home'](28) + '</span><h2>' +
        UI.esc(message) + '</h2>' + (help ? '<p>' + UI.esc(help) + '</p>' : '') +
        (retry ? '<button type="button" class="btn offers-retry" data-retry>' + UI.esc(text('offer_retry')) + '</button>' : '') +
        (kind === 'session' ? '<button type="button" class="btn" data-open-bot>' + UI.esc(text('hub_open_bot')) + '</button>' : '') + '</section>';
      ctx.el.innerHTML = '<main class="offers-page" data-renter' + (kind === 'loading' ? '' : ' data-offers-page') +
        ' data-offers-state="' + UI.esc(kind) + '">' + body + '</main>';
      var button = ctx.el.querySelector('[data-retry]');
      if (button) button.addEventListener('click', load);
      var open = ctx.el.querySelector('[data-open-bot]');
      if (open) open.addEventListener('click', function () { PF.close(); });
      App.refreshChrome();
    }
    function selectControl(home) {
      if (!home.selectable) return '';
      return '<div class="offer-home__actions" data-offer-actions><button type="button" class="offers-card-action" data-select-home="' + UI.esc(home.key) +
        '" aria-pressed="' + (selected[home.key] ? 'true' : 'false') + '">' + UI.ICON.heart(16) +
        '<span>' + UI.esc(text(selected[home.key] ? 'offer_shortlisted' : 'offer_shortlist')) + '</span></button>' +
        '<button type="button" class="offers-card-action offers-card-action--skip" data-skip-home="' + UI.esc(home.key) + '">' +
        UI.ICON.close(16) + '<span>' + UI.esc(text('offer_skip')) + '</span></button></div>';
    }
    function picture(home, className) {
      return home.thumb ? '<img class="' + className + '" src="' + UI.esc(home.thumb) + '" alt="' + UI.esc(home.title) + '">' :
        '<span class="' + className + ' offer-photo--empty" role="img" aria-label="' + UI.esc(text('offer_no_photo')) + '">' +
        UI.esc(text('offer_no_photo')) + '</span>';
    }
    function cardPicture(home) {
      return home.thumb ? '<img class="offer-card__photo" src="' + UI.esc(home.thumb) + '" alt="' + UI.esc(home.title) + '">' :
        '<div class="offer-card__photo offer-photo--empty" data-photo-empty role="img" aria-label="' + UI.esc(text('offer_no_photo')) + '">' +
        UI.ICON.image(30) + '<span>' + UI.esc(text('offer_no_photo')) + '</span></div>';
    }
    function fitLabel(home) {
      return home.fit_text + (home.fit_reason_text ? ' \u00b7 ' + home.fit_reason_text : '');
    }
    function plain(value) { return value && value !== '\u2014' ? value : ''; }
    function homeChips(home) {
      /* Chips: up to 3 amenity labels (home.amenity_chips, same labels as the detail page), then pets and furnishing. */
      var items = (home.amenity_chips || []).map(function (label) { return ['check', label]; })
        .concat([['paw', plain(home.pet_text)], ['sofa', plain(home.furnishing_text)]]).filter(function (it) { return it[1]; });
      return items.length ? '<span class="offer-card__chips" data-offer-chips>' + items.map(function (it) {
        return '<span class="offers-chip offers-chip--blue">' + UI.ICON[it[0]](14) + '<span>' + UI.esc(it[1]) + '</span></span>';
      }).join('') + '</span>' : '';
    }
    function homeCard(home, main, rank) {
      return '<article class="offer-card' + (home.gone ? ' is-gone' : '') + '" data-offer-card="' + UI.esc(home.key) + '"' +
        (main ? ' data-q="main"' : '') + (home.gone ? ' data-gone' : '') + '><button type="button" data-home="' + UI.esc(home.key) + '"' +
        (home.gone ? ' data-gone' : '') + ' class="offer-card__open">' +
        '<span class="offer-card__shot">' + cardPicture(home) + (rank ? '<span class="offer-card__rank" data-offer-rank>#' + rank + '</span>' : '') + '</span>' +
        '<span class="offer-card__price" data-price><strong>' + UI.esc(home.price_text) + '</strong><small>' +
        (home.available_text ? UI.ICON.clock(14) : '') + '<span>' + UI.esc(home.available_text || '') + '</span></small></span><span class="offer-card__body"><strong class="offer-card__title">' + UI.esc(home.title) + '</strong>' +
        '<span>' + UI.esc(home.rooms_text) + ' \u00b7 ' + UI.esc(home.area_text) + ' \u00b7 ' + UI.esc(home.area_label) + '</span>' +
        '<span class="offer-card__meta"><span data-home-broker>' + UI.esc(home.broker_name) + '</span><b>' + UI.esc(fitLabel(home)) + '</b></span>' +
        homeChips(home) + positionLine(home, false) + (home.cheaper_text ? '<span data-cheaper>' + UI.esc(home.cheaper_text) + '</span>' : '') +
        (home.gone && home.status_text ? '<span data-home-status>' + UI.esc(home.status_text) + '</span>' : '') +
        (home.viewing_state ? '<span data-home-status data-viewing-status>' + UI.esc(viewingText(home)) + '</span>' : '') +
        '</span></button>' + selectControl(home) + '</article>';
    }
    function listView() {
      var skipped = skippedHomes();
      var seenBrokers = {};
      var hidden = skipped.length ? '<button type="button" class="offers-skipped-row" data-skipped-row>' +
        UI.esc(fill(text('offer_skipped_count'), { n: skipped.length })) + '<span aria-hidden="true">›</span></button>' +
        (showSkipped ? '<div class="offers-skipped-list">' + skipped.map(function (home) {
          return '<div class="offers-skipped-home"><span>' + UI.esc(home.title) + '</span><button type="button" data-unskip-home="' +
            UI.esc(home.key) + '">' + UI.esc(text('offer_unskip')) + '</button></div>';
        }).join('') + '</div>' : '') : '';
      return '<section data-view="list">' + activeHomes().map(function (home, index) {
        var html = homeCard(home, index === 0, index + 1), marker = seenBrokers[home.broker_key] ? '' : ' data-broker="' + UI.esc(home.broker_key) + '"';
        seenBrokers[home.broker_key] = true;
        return '<div' + marker + '>' + html + '</div>';
      }).join('') + hidden + '</section>';
    }
    function comparePicture(home) {
      return home.thumb ? '<img class="offer-compare__photo" src="' + UI.esc(home.thumb) + '" alt="' + UI.esc(home.title) + '">' :
        '<span class="offer-compare__photo offer-photo--empty" data-photo-empty role="img" aria-label="' +
        UI.esc(text('offer_no_photo')) + '">' + UI.ICON.image(30) + '<span>' + UI.esc(text('offer_no_photo')) + '</span></span>';
    }
    function compareRow(home, kind, label, value, bestKind, negotiate) {
      var best = bestKind && data.best[bestKind] && data.best[bestKind].indexOf(home.key) >= 0;
      var icons = { price: 'tag', fit: 'check', size: 'area', rooms: 'bed', deposit: 'lock', furnishing: 'sofa',
        pets: 'paw', available: 'calendar', negotiate: 'tag' };
      return '<div class="offer-compare__row" data-row="' + kind + '"' + (best ? ' data-best' : '') +
        (negotiate ? ' data-row-negotiate' : '') + '>' + UI.ICON[icons[kind]](18) +
        '<span class="offer-compare__value"><small data-row-label>' + UI.esc(label) + '</small><strong data-row-value' +
        (kind === 'negotiate' && home.cheaper_short ? ' data-cheaper' : '') + '>' + UI.esc(value) + '</strong></span>' +
        (best ? UI.ICON.check(15) : '') + '</div>';
    }
    function compareCard(home) {
      var rows = compareRow(home, 'price', text('offer_row_price'), home.price_text, 'price') +
        compareRow(home, 'fit', text('offer_row_fit'), fitLabel(home), 'fit') +
        compareRow(home, 'size', text('offer_row_size'), home.area_text, 'area') +
        compareRow(home, 'rooms', text('offer_row_rooms'), home.rooms_text) +
        compareRow(home, 'deposit', text('offer_row_deposit'), home.deposit_text) +
        compareRow(home, 'furnishing', text('offer_row_furnishing'), home.furnishing_text) +
        compareRow(home, 'pets', text('offer_row_pets'), home.pet_text) +
        compareRow(home, 'available', text('offer_row_available'), home.available_text);
      if (text('offer_row_negotiate')) rows += compareRow(home, 'negotiate', text('offer_row_negotiate'),
        home.cheaper_short || '\u2014', null, true);
      return '<article class="offer-compare__card' + (home.gone ? ' is-gone' : '') + '" data-compare-col="' +
        UI.esc(home.key) + '"' + (home.gone ? ' data-gone' : '') + '><div class="offer-compare__head"><button type="button" ' +
        'class="offer-compare__open" data-home="' + UI.esc(home.key) + '"' + (home.gone ? ' data-gone' : '') + '>' +
        comparePicture(home) + (home.available_text ? '<span class="offer-compare__badge" data-compare-badge>' + UI.esc(home.available_text) + '</span>' : '') +
        '<span class="offer-compare__price" data-price><strong>' + UI.esc(home.price_text) +
        '</strong></span><span class="offer-compare__title"><strong>' + UI.esc(home.title) + '</strong><small>' +
        UI.ICON.user(14) + UI.esc(home.broker_name) + '</small><small>' + UI.esc(home.area_label) + '</small></span>' +
        (home.gone && home.status_text ? '<small data-home-status>' + UI.esc(home.status_text) + '</small>' : '') +
        (home.viewing_state ? '<small data-home-status data-viewing-status>' + UI.esc(viewingText(home)) + '</small>' : '') +
        '</button>' + (home.selectable ? '<button type="button" class="offer-compare__pick" data-select-home="' +
        UI.esc(home.key) + '" aria-pressed="' + (selected[home.key] ? 'true' : 'false') + '"><span aria-hidden="true">' +
        (selected[home.key] ? UI.ICON.check(16) : '+') + '</span></button>' : '') + '</div><div class="offer-compare__rows">' +
        rows + '</div></article>';
    }
    function glanceItem(kind, label, home, value, icon) {
      if (!home) return '';
      return '<div class="offer-glance__item" data-glance-item="' + kind + '"><span class="offer-glance__icon">' +
        UI.ICON[icon](18) + '</span><span><small>' + UI.esc(label) + '</small><strong>' + UI.esc(value) +
        '</strong><em>' + UI.esc(home.title) + '</em>' + (kind === 'price' && home.broker_name ? '<em data-glance-broker>' + UI.esc(home.broker_name) + '</em>' : '') + '</span></div>';
    }
    function compareEmpty() {
      return '<section data-view="compare"><div class="renter-state offer-compare-empty" data-compare-empty data-q="main" role="status">' +
        '<span class="renter-state__icon" aria-hidden="true">' + UI.ICON.grid(28) + '</span><h2>' +
        UI.esc(text('offer_compare_empty_title')) + '</h2><p>' + UI.esc(text('offer_compare_empty_body')) +
        '</p><button type="button" class="btn" data-compare-back>' + UI.esc(text('offer_compare_back')) + '</button></div></section>';
    }
    function compareView() {
      if (data.summary.shown < 2) return compareEmpty();
      var homes = {};
      (data.homes || []).forEach(function (home) { homes[home.key] = home; });
      var cheap = homes[(data.best.price || [])[0]], fit = homes[(data.best.fit || [])[0]];
      return '<section data-view="compare"><div class="offer-glance" data-glance data-q="main">' +
        glanceItem('price', text('offer_glance_cheapest'), cheap, cheap && cheap.price_text, 'tag') +
        glanceItem('fit', text('offer_glance_best_fit'), fit, fit && fit.fit_text, 'check') + '</div>' +
        '<div class="offer-compare" data-compare-scroll><div class="offer-compare__table" data-compare-table>' +
        activeHomes().map(compareCard).join('') + '</div></div><div data-compare-end></div>' +
        '<p class="offer-best-legend">' + UI.ICON.check(14) + '<span>' + UI.esc(text('offer_legend_best')) + '</span></p></section>';
    }
    function initials(name) {
      var parts = String(name || '').trim().split(/\s+/).filter(Boolean);
      return ((parts[0] || '').slice(0, 1) + (parts.length > 1 ? parts[parts.length - 1].slice(0, 1) : '')).toUpperCase();
    }
    /* Page title: dedicated keys when the server sends them, else the existing "Homes" label (no new keys here). */
    function head(titleText, subText) {
      var first = data.brokers && data.brokers[0];
      return '<header class="offers-head" data-offers-head><span class="offers-head__avatar" aria-hidden="true">' + UI.esc(initials(first && first.name)) +
        '</span><div><h1>' + UI.esc(titleText) + '</h1><p>' + UI.esc(subText) + '</p></div></header>';
    }
    function listHead() {
      var shown = data.summary.shown;
      var title = text('offer_head_title') || text('offer_pill_homes');
      var names = (data.brokers || []).map(function (b) { return b && b.name; }).filter(Boolean);
      var key = names.length > 1 ? 'offer_head_sub_many' : (names.length === 1 ? 'offer_head_sub_one' : 'offer_head_sub');
      var sub = text(key) ? fill(text(key), { n: shown, total: data.summary.homes, name: names[0] || '', more: Math.max(names.length - 1, 0) }) :
        text('offer_best_first') + ' \u00b7 ' + shown + '/' + data.summary.homes;
      return head(title, sub);
    }
    function compareHead() {
      return head(text('offer_view_compare'), text('offer_pill_homes') + ' \u00b7 ' + data.summary.shown);
    }
    function toolbar() {
      var chips = (data.filters && data.filters.areas && data.filters.areas.length ? '<button type="button" class="offers-fchip' + (filters.area ? ' is-on' : '') +
          '" data-filter-open="area">' + UI.ICON.pin(15) + '<span>' + UI.esc(text('offer_filter_area')) + '</span></button>' : '') +
        '<button type="button" class="offers-fchip' + (filters.price_max ? ' is-on' : '') + '" data-filter-open="price">' + UI.ICON.tag(15) +
        '<span>' + UI.esc(text('offer_filter_price')) + '</span></button>';
      return '<div class="offers-toolbar" data-offers-fbar>' + chips + '</div>';
    }
    function filterSheet() {
      var areas = data.filters && data.filters.areas || [];
      return '<div class="offers-filter-sheet" data-filter-sheet hidden role="dialog"><h2>' + UI.esc(text('offer_filter_title')) + '</h2>' +
        (areas.length ? '<h3>' + UI.esc(text('offer_filter_area')) + '</h3><div class="offers-filter-areas">' : '') + areas.map(function (area) {
          return '<button type="button" data-filter-area="' + UI.esc(area.key) + '" aria-pressed="' + (draftFilters.area === area.key) + '">' +
            UI.esc(area.label) + ' · ' + area.count + '</button>';
        }).join('') + (areas.length ? '</div>' : '') + '<label>' + UI.esc(text('offer_filter_price')) +
        '<input type="number" min="1" inputmode="numeric" data-filter-price value="' + UI.esc(draftFilters.price_max || '') + '"></label>' +
        '<div class="offers-filter-actions"><button type="button" data-filter-clear>' + UI.esc(text('offer_filter_clear')) + '</button>' +
        '<button type="button" data-filter-apply>' + UI.esc(applyLabel(data.summary.shown)) + '</button></div></div>';
    }
    function paint() {
      if (!data.brokers.length) { state('empty', false); return; }
      var oldScroll = ctx.el.querySelector('[data-compare-scroll]');
      var scrollLeft = oldScroll ? oldScroll.scrollLeft : 0;
      screenState = 'ready';
      ctx.setTitle(text('offer_title'));
      var summary = data.summary;
      ctx.el.innerHTML = '<main class="offers-page" data-renter data-offers-page data-offers-state="ready">' +
        (data.request.read_only ? '<div class="offers-read-only" data-read-only>' + UI.esc(data.request.reason_text) + '</div>' : '') +
        (view === 'list' ? listHead() + toolbar() : compareHead()) +
        '<div class="offers-switch" role="group"><button type="button" data-view-switch="brokers" aria-selected="' + (view === 'list') + '">' +
        UI.esc(text('offer_view_brokers')) + '</button><button type="button" data-view-switch="compare" aria-selected="' + (view === 'compare') + '">' +
        UI.esc(text('offer_view_compare')) + '</button></div>' +
        '<div class="offers-saved" data-intent-saved hidden></div>' +
        (saveError ? '<div class="offers-save-error" role="alert"><span data-save-error-text>' + UI.esc(saveError.text) + '</span>' +
          (saveError.retry ? '<button type="button" class="btn" data-retry>' + UI.esc(text('offer_retry')) + '</button>' : '') + '</div>' : '') +
        (view === 'list' ? listView() : compareView()) + filterSheet() +
        (lastSkipped ? '<div class="offers-undo"><span>' + UI.esc(fill(text('offer_skipped_count'), { n: data.summary.skipped })) +
          '</span><button type="button" data-undo>' + UI.esc(text('offer_undo')) + '</button></div>' : '') +
        (data.request.can_request_more ? '<button type="button" class="btn" data-request-more>' +
          UI.esc(text('btn_request_more')) + '</button>' : '') + '</main>';
      bind();
      var newScroll = ctx.el.querySelector('[data-compare-scroll]');
      if (newScroll) newScroll.scrollLeft = scrollLeft;
      App.refreshChrome();
    }
    function toggle(key) {
      var item = (data.homes || []).filter(function (home) { return home.key === key; })[0];
      if (!item || !item.selectable) return;
      saveError = null;
      selected[key] = !selected[key];
      if (selected[key]) carried[key] = true; else delete carried[key];
      paint();
    }
    function fetchWith(next, closeSheet) {
      API.renterOffers(ctx.params.id, next).then(function (result) {
        if (!alive) return;
        data = result;
        var apply = ctx.el.querySelector('[data-filter-apply]');
        if (apply) apply.textContent = applyLabel(result.summary.shown);
        if (closeSheet) { filters = { area: next.area || null, price_max: next.price_max || null }; paint(); }
      }, function () {});
    }
    function skipHome(key) {
      API.renterSkip(ctx.params.id, key).then(function () {
        if (!alive) return; lastSkipped = key; selected[key] = false; delete carried[key];
        API.renterOffers(ctx.params.id, filters).then(function (result) { if (alive) { data = result; paint(); } });
      }, function (error) {
        if (error.status === 401) { state('session', false); return; }
        if (error.status === 409 && error.data && error.data.error === 'home_booked') {
          UI.toast(text('offer_home_booked'));
        }
      });
    }
    function unskipHome(key) {
      API.renterUnskip(ctx.params.id, key).then(function () {
        if (!alive) return; if (lastSkipped === key) lastSkipped = null;
        API.renterOffers(ctx.params.id, filters).then(function (result) { if (alive) { data = result; paint(); } });
      });
    }
    function homeSheet(key) {
      var home = data.homes.filter(function (item) { return item.key === key; })[0];
      if (!home) return;
      var item = broker(home.broker_key);
      UI.sheet(home.title, function (body, api) {
        body.parentNode.setAttribute('data-home-sheet', '');
        body.innerHTML = '<div class="offer-sheet-home">' + picture(home, 'offer-sheet-home__photo') +
          '<strong>' + UI.esc(home.price_text) + '</strong><p>' + UI.esc(home.deposit_text) + ' \u00b7 ' + UI.esc(item.name) + '</p>' +
          '<p>' + UI.esc(fitLabel(home)) + ' \u00b7 ' + UI.esc(home.area_text) + ' \u00b7 ' + UI.esc(home.rooms_text) + '</p>' +
          (home.cheaper_text ? '<p data-cheaper>' + UI.esc(home.cheaper_text) + '</p>' : '') +
          '<button type="button" class="btn" data-home-detail>' + UI.esc(text('btn_home_detail')) + '</button>' +
          (selected[home.key] ? '<button type="button" class="btn" data-home-unselect>' +
            UI.esc(text('btn_unselect')) + '</button>' : '') + '</div>';
        body.querySelector('[data-home-detail]').addEventListener('click', function () {
          api.close(); App.go('/offers/' + ctx.params.id + '/home/' + home.key);
        });
        var unselect = body.querySelector('[data-home-unselect]');
        if (unselect) unselect.addEventListener('click', function () { selected[home.key] = false; delete carried[home.key]; api.close(); paint(); });
      });
    }
    function confirmContact() {
      var keys = chosenKeys();
      if (!keys.length || sending) return;
      saveError = null;
      sending = true; App.refreshChrome();
      API.renterShortlist(ctx.params.id, keys).then(function () {
        if (!alive) return;
        sending = false; App.go('/schedule/' + ctx.params.id);
      }, function (error) {
            if (!alive) return;
            sending = false;
            if (error.status === 401) { state('session', false); return; }
            if (error.status === 409 && error.data && error.data.error === 'read_only') {
              saveError = { text: error.data.text || '', retry: false };
              API.renterOffers(ctx.params.id).then(function (result) { if (alive) { data = result; paint(); } }, function () {
                if (alive) paint();
              });
              return;
            }
            var validation = error.status === 409 && error.data && error.data.error;
            saveError = { text: validation === 'broker_unavailable' ? text('offer_broker_unavailable') :
              validation === 'home_unavailable' ? text('offer_home_unavailable') : text('offer_error_network'),
              retry: !error.status };
            paint();
      });
    }
    function bind() {
      ctx.el.querySelectorAll('[data-view-switch]').forEach(function (button) {
        button.addEventListener('click', function () { var next = button.getAttribute('data-view-switch'); view = next === 'brokers' ? 'list' : next; paint(); });
      });
      ctx.el.querySelectorAll('[data-select-home]').forEach(function (button) {
        button.addEventListener('click', function (ev) { ev.stopPropagation(); toggle(button.getAttribute('data-select-home')); });
      });
      ctx.el.querySelectorAll('[data-skip-home]').forEach(function (button) {
        button.addEventListener('click', function (ev) { ev.stopPropagation(); skipHome(button.getAttribute('data-skip-home')); });
      });
      ctx.el.querySelectorAll('[data-unskip-home]').forEach(function (button) {
        button.addEventListener('click', function () { unskipHome(button.getAttribute('data-unskip-home')); });
      });
      var skippedRow = ctx.el.querySelector('[data-skipped-row]');
      if (skippedRow) skippedRow.addEventListener('click', function () { showSkipped = !showSkipped; paint(); });
      var undo = ctx.el.querySelector('[data-undo]');
      if (undo) undo.addEventListener('click', function () { unskipHome(lastSkipped); });
      var compareBack = ctx.el.querySelector('[data-compare-back]');
      if (compareBack) compareBack.addEventListener('click', function () { view = 'list'; paint(); });
      ctx.el.querySelectorAll('[data-home]').forEach(function (button) {
        button.addEventListener('click', function () { homeSheet(button.getAttribute('data-home')); });
      });
      ctx.el.querySelectorAll('[data-filter-open]').forEach(function (filterOpen) {
        filterOpen.addEventListener('click', function () {
          draftFilters = { area: filters.area, price_max: filters.price_max };
          var sheet = ctx.el.querySelector('[data-filter-sheet]'); if (sheet) sheet.hidden = false;
        });
      });
      ctx.el.querySelectorAll('[data-filter-area]').forEach(function (button) {
        button.addEventListener('click', function () {
          draftFilters.area = button.getAttribute('data-filter-area');
          ctx.el.querySelectorAll('[data-filter-area]').forEach(function (node) { node.setAttribute('aria-pressed', node === button ? 'true' : 'false'); });
          fetchWith(draftFilters, false);
        });
      });
      var price = ctx.el.querySelector('[data-filter-price]');
      if (price) price.addEventListener('change', function () { draftFilters.price_max = price.value || null; fetchWith(draftFilters, false); });
      var clear = ctx.el.querySelector('[data-filter-clear]');
      if (clear) clear.addEventListener('click', function () { draftFilters = { area: null, price_max: null }; fetchWith(draftFilters, false); });
      var apply = ctx.el.querySelector('[data-filter-apply]');
      if (apply) apply.addEventListener('click', function () { fetchWith(draftFilters, true); });
      var retry = ctx.el.querySelector('[data-retry]');
      if (retry) retry.addEventListener('click', confirmContact);
      var more = ctx.el.querySelector('[data-request-more]');
      if (more) more.addEventListener('click', function () {
        if (sending) return;
        sending = true; more.disabled = true;
        API.renterRequestMore(ctx.params.id).then(function () {
          if (alive) { sending = false; load(); }
        }, function () {
          if (alive) { sending = false; more.disabled = false; }
        });
      });
    }
    function load() {
      state('loading', false);
      API.renterOffers(ctx.params.id, filters).then(function (result) {
        if (!alive) return;
        data = result; selected = {}; (data.homes || []).forEach(function (home) {
          if (home.in_shortlist || carried[home.key]) selected[home.key] = true;
        }); paint();
      }, function (error) {
        if (!alive) return;
        if (error.status === 401) state('session', false);
        else if (error.status === 404) state('missing', false);
        else state('network', true);
      });
    }

    API.renterTexts().then(function (result) {
      if (!alive) return;
      publicTexts = result && result.texts || {};
      if (!result.fallback) rememberTexts(publicTexts);
      if (publicTexts.offer_title) ctx.setTitle(publicTexts.offer_title);
      load();
    }, load);
    var listHandle = offerLists[ctx.params.id] = { choose: function (key) {
      selected[key] = true; carried[key] = true; paint();
    } };
    return {
      buttons: function () {
        var count = schedulableKeys().length;
        var compareNeedsHomes = view === 'compare' && data && data.summary.shown < 2;
        if (screenState !== 'ready' || !data || data.request.read_only) return {};
        var spec = {};
        /* Two buttons at most (rule A3): Compare (secondary) + Book viewing (main). */
        if (view === 'list' && data.summary.shown >= 2) spec.secondary = { text: text('offer_view_compare') + ' ' + data.summary.shown,
          onClick: function () { view = 'compare'; paint(); } };
        if (count && !compareNeedsHomes) spec.main = { text: fill(text('btn_schedule_n'), { n: count }), loading: sending, onClick: confirmContact };
        return spec;
      },
      destroy: function () { alive = false; if (offerLists[ctx.params.id] === listHandle) delete offerLists[ctx.params.id]; }
    };
  });

  App.route('/offers/:id/home/:key', '', function (ctx) {
    var alive = true, texts = savedTexts(), detailResult = null, detailReady = false;
    var carried = pending[ctx.params.id] || (pending[ctx.params.id] = {});
    function detailText(key) { return texts[key] || FALLBACK_TEXTS[key] || ''; }
    function detailState(kind, retry) {
      detailReady = false; detailResult = null;
      var labels = { loading: 'offer_loading', network: 'offer_error_network', session: 'offer_session_expired', missing: 'offer_empty' };
      var message = detailText(labels[kind]);
      var help = kind === 'session' || kind === 'network' ? detailText('renter_reopen_bot') : '';
      var body = kind === 'loading' ? '<p class="sr-only" role="status">' + UI.esc(message) + '</p><div class="renter-skeleton renter-skeleton--pills" data-skeleton></div><div class="renter-skeleton renter-skeleton--photo" data-skeleton></div><div class="renter-skeleton" data-skeleton></div><div class="renter-skeleton" data-skeleton></div>' :
        '<section class="renter-state" data-state-block role="status" data-q="main"><span class="renter-state__icon" aria-hidden="true">' +
        UI.ICON[{ session: 'lock', network: 'alert', missing: 'home' }[kind] || 'home'](28) + '</span><h2>' + UI.esc(message) +
        '</h2>' + (help ? '<p>' + UI.esc(help) + '</p>' : '') + (retry ? '<button type="button" class="btn" data-retry>' +
        UI.esc(detailText('offer_retry')) + '</button>' : '') + (kind === 'session' ? '<button type="button" class="btn" data-open-bot>' +
        UI.esc(detailText('hub_open_bot')) + '</button>' : '') + '</section>';
      ctx.el.innerHTML = '<main class="offers-page" data-renter data-offers-state="' + UI.esc(kind) + '">' + body + '</main>';
      var retryButton = ctx.el.querySelector('[data-retry]');
      if (retryButton) retryButton.addEventListener('click', loadDetail);
      var open = ctx.el.querySelector('[data-open-bot]');
      if (open) open.addEventListener('click', function () { PF.close(); });
      App.refreshChrome();
    }
    function spec(label, value, icon) {
      if (!value || value === '\u2014') return '';
      return '<div class="offer-spec" data-spec>' + UI.ICON[icon](20) + '<strong>' + UI.esc(value) + '</strong><small>' + UI.esc(label) + '</small></div>';
    }
    function info(label, value) {
      return !value || value === '\u2014' ? '' : '<div class="offer-info"><span>' + UI.esc(label) + '</span><strong>' + UI.esc(value) + '</strong></div>';
    }
    function paint(result) {
      var home = result.home; texts = result.texts || texts;
      detailResult = result; detailReady = true;
      ctx.setTitle(home.title);
      var photos = (home.photos || []).length ? home.photos.map(function (url) {
        return '<img src="' + UI.esc(url) + '" alt="' + UI.esc(home.title) + '">';
      }).join('') : '<div class="offer-detail__photo-empty" data-photo-empty>' + UI.esc(detailText('offer_no_photo')) + '</div>';
      var chosen = !!(home.in_shortlist || carried[home.key]);
      var brokerInitial = (home.broker_name || '').slice(0, 1).toUpperCase(); // display-only
      var bedroomMatch = String(home.rooms_text || '').match(/\d+(?:[.,]\d+)?/);
      var specs = spec(detailText('offer_row_bedrooms'), bedroomMatch ? bedroomMatch[0] : home.rooms_text, 'bed') +
        spec(detailText('offer_row_bathrooms'), home.baths_text, 'bath') +
        spec(detailText('offer_row_size'), home.area_text, 'ruler') +
        spec(detailText('offer_row_floor'), home.floor_text, 'stairs');
      ctx.el.innerHTML = '<main class="offers-page offer-detail" data-renter data-home-page><section class="offer-detail__main" data-q="main">' +
        '<div class="offer-detail__gallery" data-gallery><div class="offer-detail__photos">' + photos + '</div><span>' +
        UI.esc((home.photos || []).length ? '1/' + home.photos.length : '0/0') + '</span>' +
        (home.gone && home.status_text ? '<b data-home-status>' + UI.esc(home.status_text) + '</b>' : '') + '</div>' +
        '<div class="offer-detail__price" data-price><strong>' + UI.esc(home.price_text) + '</strong>' + positionLine(home, true) +
        (home.cheaper_text ? '<small data-cheaper>' + UI.esc(home.cheaper_text) + '</small>' : '') + '</div>' +
        '<div class="offer-detail__heading"><h1>' + UI.esc(home.title) + '</h1><p>' + UI.esc(home.area_label) + '</p></div>' +
        '<div class="offer-specs" data-specs>' + specs + '</div></section>' +
        '<section class="offer-contact" data-contact><span data-avatar>' + UI.esc(brokerInitial) +
        '</span><div><strong>' + UI.esc(home.broker_name || '') + '</strong><p>' + UI.esc(home.contact_note) + '</p></div></section>' +
        '<section class="offer-info-list">' + ((home.amenities || []).length ? '<div class="offer-chips">' + home.amenities.map(function (label) {
          return '<span data-chip>' + UI.esc(label) + '</span>'; }).join('') + '</div>' : '') +
        info(detailText('offer_row_furnishing'), home.furnishing_text) + info(detailText('offer_row_pets'), home.pet_text) +
        info(detailText('offer_row_deposit'), home.deposit_text) + info(detailText('offer_row_direction'), home.direction_text) +
        info(detailText('offer_row_available'), home.available_text) +
        info(detailText('offer_row_fit'), home.fit_text + (home.fit_reason_text ? ' \u00b7 ' + home.fit_reason_text : '')) +
        info(detailText('offer_row_fee'), home.fee_text) + info(detailText('offer_row_electric'), home.electric_text) +
        info(detailText('offer_row_water'), home.water_text) + '</section></main>';
      App.refreshChrome();
      var chromeBar = root.document.querySelector('.actionbar[data-chrome]');
      if (chromeBar) chromeBar.setAttribute('data-renter', '');
      var main = ctx.el.querySelector('.actionbar__btn--main');
      if (main) main.setAttribute('aria-pressed', chosen ? 'true' : 'false');
    }
    function loadDetail() {
      detailState('loading', false);
      API.renterOfferHome(ctx.params.id, ctx.params.key).then(function (result) { if (alive) paint(result); }, function (error) {
        if (!alive) return;
        if (error.status === 401) detailState('session', false);
        else if (error.status === 404) detailState('missing', false);
        else detailState('network', true);
      });
    }
    detailState('loading', false);
    API.renterTexts().then(function (result) {
      if (alive) { texts = result && result.texts || {}; if (!result.fallback) rememberTexts(texts); loadDetail(); }
    }, loadDetail);
    return { buttons: function () {
      if (!detailReady || !detailResult || !detailResult.home.selectable) return {};
      var home = detailResult.home, chosen = !!(home.in_shortlist || carried[home.key]);
      return { main: { text: detailText(chosen ? 'offer_shortlisted' : 'offer_pick_home'), onClick: function () {
        carried[home.key] = true;
        if (offerLists[ctx.params.id]) { offerLists[ctx.params.id].choose(home.key); App.back(); }
        else App.replace('/offers/' + ctx.params.id);
      } } };
    }, destroy: function () { alive = false; } };
  });
})(window);
