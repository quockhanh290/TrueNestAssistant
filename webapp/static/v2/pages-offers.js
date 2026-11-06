/* Renter proposal comparison. The server owns every rule and every visible phrase. */
(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI;
  var TEXT_STORE = 'truenest-offer-texts';
  /* Language-neutral last resort; normal copy always comes from renter_text.py. */
  var FALLBACK_TEXTS = {
    offer_title: 'TrueNest', offer_loading: '…', offer_empty: '—',
    offer_error_network: '⚠', offer_session_expired: '⌛', offer_retry: '↻'
  };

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
    var data = null, publicTexts = savedTexts(), selected = {}, view = 'brokers', alive = true;
    var sending = false, saveError = null, screenState = 'loading';

    function text(key) { return data && data.texts && data.texts[key] || publicTexts[key] || FALLBACK_TEXTS[key] || ''; }
    function viewingAt(ts) { var p = {}; new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Ho_Chi_Minh', hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit', hourCycle: 'h23' }).formatToParts(new Date(Number(ts) * 1000)).forEach(function (x) { p[x.type] = x.value; }); return p.hour + ':' + p.minute + ' ' + p.day + '/' + p.month; }
    function viewingText(home) { return home.viewing_state ? fill(text('offer_viewing_' + home.viewing_state), { at: home.viewing_at ? viewingAt(home.viewing_at) : '' }) : ''; }
    function broker(key) { return (data && data.brokers || []).filter(function (item) { return item.key === key; })[0]; }
    function chosenKeys() { return Object.keys(selected).filter(function (key) { return selected[key]; }); }
    function schedulableKeys() { return chosenKeys().filter(function (key) { var home = (data.homes || []).filter(function (item) { return item.key === key; })[0]; return home && home.schedule_allowed !== false; }); }
    function state(kind, retry) {
      screenState = kind;
      var labels = { loading: 'offer_loading', empty: 'offer_empty', network: 'offer_error_network',
        session: 'offer_session_expired', missing: 'offer_empty' };
      ctx.el.innerHTML = '<main class="offers-page"' + (kind === 'loading' ? '' : ' data-offers-page') + ' data-offers-state="' + UI.esc(kind) + '">' +
        '<div class="offers-state" role="status"><p>' + UI.esc(text(labels[kind])) + '</p>' +
        (retry ? '<button type="button" class="btn offers-retry" data-retry>' + UI.esc(text('offer_retry')) + '</button>' : '') +
        '</div></main>';
      var button = ctx.el.querySelector('[data-retry]');
      if (button) button.addEventListener('click', load);
      App.refreshChrome();
    }
    function selectControl(home) {
      if (!home.selectable) return '';
      return '<button type="button" class="offers-pick" data-select-home="' + UI.esc(home.key) +
        '" aria-pressed="' + (selected[home.key] ? 'true' : 'false') + '" aria-label="' + UI.esc(home.title) + '">' +
        '<span aria-hidden="true">' + (selected[home.key] ? '\u2713' : '+') + '</span></button>';
    }
    function picture(home, className) {
      return home.thumb ? '<img class="' + className + '" src="' + UI.esc(home.thumb) + '" alt="' + UI.esc(home.title) + '">' :
        '<span class="' + className + ' offer-photo--empty" role="img" aria-label="' + UI.esc(text('offer_no_photo')) + '">' +
        UI.esc(text('offer_no_photo')) + '</span>';
    }
    function fitLabel(home) {
      return home.fit_text + (home.fit_reason_text ? ' \u00b7 ' + home.fit_reason_text : '');
    }
    function homeCard(home) {
      return '<div class="offer-home-wrap"><button type="button" data-home="' + UI.esc(home.key) + '" class="offer-home' +
        (home.gone ? ' is-gone' : '') + '"' + (home.gone ? ' data-gone' : '') + '>' +
        picture(home, 'offer-home__photo') + '<span class="offer-home__body">' +
        '<span class="offer-home__title">' + UI.esc(home.title) + '</span>' +
        '<span class="offer-home__line"><strong>' + UI.esc(home.price_text) + '</strong> \u00b7 ' +
        positionLine(home, false) + ' \u00b7 ' + UI.esc(home.area_label) + ' \u00b7 ' +
        UI.esc(home.area_text) + '</span>' +
        '<span class="offer-home__meta">' + UI.esc(fitLabel(home)) + '</span>' +
        (home.cheaper_text ? '<span class="offer-home__cheaper" data-cheaper>' + UI.esc(home.cheaper_text) + '</span>' : '') +
        (home.gone && home.status_text ? '<span class="offer-home__gone" data-home-status>' + UI.esc(home.status_text) + '</span>' : '') +
        (home.viewing_state ? '<span class="offer-home__gone" data-home-status data-viewing-status>' + UI.esc(viewingText(home)) + '</span>' : '') +
        '</span><span class="offer-home__chev" aria-hidden="true">›</span></button>' + selectControl(home) + '</div>';
    }
    function brokerView() {
      return '<section data-view="brokers">' + data.brokers.map(function (item) {
        var homes = data.homes.filter(function (home) { return item.home_keys.indexOf(home.key) >= 0; });
        return '<article class="offer-broker" data-broker="' + UI.esc(item.key) + '"><div class="offer-broker__head">' +
          '<span class="offer-avatar offer-avatar--' + UI.esc(item.color) + '">' + UI.esc(item.initial) + '</span>' +
          '<span class="offer-broker__identity"><strong>' + UI.esc(item.name) + '</strong><small>' + UI.esc(item.meta_text) + '</small></span>' +
          '</div><div class="offer-broker__homes">' + homes.map(homeCard).join('') + '</div></article>';
      }).join('') + '</section>';
    }
    function cell(value, home, kind) {
      var best = data.best[kind] && data.best[kind].indexOf(home.key) >= 0;
      return '<div class="offer-compare__cell"' + (best ? ' data-best' : '') + '>' + UI.esc(value) + '</div>';
    }
    function row(label, render, marker) {
      return '<div class="offer-compare__row"' + (marker ? ' data-row-negotiate' : '') + '><div class="offer-compare__label" data-row-label>' + UI.esc(label) + '</div>' +
        data.homes.map(render).join('') + '</div>';
    }
    function compareView() {
      var byKey = {};
      data.brokers.forEach(function (item) { byKey[item.key] = item; });
      var out = '<section data-view="compare"><p class="offer-scroll-hint">' + UI.esc(text('offer_scroll_hint')) + '</p>' +
        '<p class="offer-best-legend">' + UI.esc(text('offer_legend_best')) + '</p>' +
        '<div class="offer-compare" data-compare-scroll><div class="offer-compare__table" data-compare-table style="--offer-count:' + data.homes.length + '">';
      out += '<div class="offer-compare__row offer-compare__row--head"><div class="offer-compare__label" data-row-label>' +
        UI.esc(text('offer_row_home')) + '</div>' + data.homes.map(function (home) {
          var item = byKey[home.broker_key];
          return '<div class="offer-compare__head" data-compare-col><button type="button" data-home="' + UI.esc(home.key) + '"' +
            (home.gone ? ' data-gone' : '') + '>' + picture(home, 'offer-compare__photo') +
            '<strong>' + UI.esc(home.title) + '</strong><small>' + UI.esc(item.name) + '</small></button>' +
            selectControl(home) + (home.gone && home.status_text ? '<small data-home-status>' + UI.esc(home.status_text) + '</small>' : '') +
            (home.viewing_state ? '<small data-home-status data-viewing-status>' + UI.esc(viewingText(home)) + '</small>' : '') + '</div>';
        }).join('') + '</div>';
      out += row(text('offer_row_broker'), function (home) { return cell(byKey[home.broker_key].name, home, 'broker'); });
      out += row(text('offer_row_price'), function (home) { return cell(home.price_text, home, 'price'); });
      out += row(text('offer_row_fit'), function (home) { return cell(fitLabel(home), home, 'fit'); });
      out += row(text('offer_row_area'), function (home) { return cell(home.area_label, home, 'district'); });
      out += row(text('offer_row_size'), function (home) { return cell(home.area_text, home, 'area'); });
      out += row(text('offer_row_rooms'), function (home) { return cell(home.rooms_text, home, 'rooms'); });
      out += row(text('offer_row_deposit'), function (home) { return cell(home.deposit_text, home, 'deposit'); });
      out += row(text('offer_row_furnishing'), function (home) { return cell(home.furnishing_text, home, 'furnishing'); });
      out += row(text('offer_row_pets'), function (home) { return cell(home.pet_text, home, 'pets'); });
      out += row(text('offer_row_available'), function (home) { return cell(home.available_text, home, 'available'); });
      if (text('offer_row_negotiate')) out += row(text('offer_row_negotiate'), function (home) {
        return '<div class="offer-compare__cell"' + (home.cheaper_short ? ' data-cheaper' : '') + '>' + UI.esc(home.cheaper_short || '\u2014') + '</div>';
      }, true);
      return out + '</div></div><div data-compare-end></div></section>';
    }
    function paint() {
      if (!data.brokers.length) { state('empty', false); return; }
      var oldScroll = ctx.el.querySelector('[data-compare-scroll]');
      var scrollLeft = oldScroll ? oldScroll.scrollLeft : 0;
      screenState = 'ready';
      ctx.setTitle(text('offer_title'));
      var summary = data.summary;
      ctx.el.innerHTML = '<main class="offers-page" data-offers-page data-offers-state="ready">' +
        (data.request.read_only ? '<div class="offers-read-only" data-read-only>' + UI.esc(data.request.reason_text) + '</div>' : '') +
        '<div class="offers-summary"><span>' + UI.esc(text('offer_pill_brokers')) + ' ' + summary.brokers + '</span>' +
        '<span>' + UI.esc(text('offer_pill_homes')) + ' ' + summary.homes + '</span><span>' +
        UI.esc(text('offer_pill_contacted')) + ' ' + chosenKeys().length + '</span></div>' +
        '<p class="offers-hint">' + UI.esc(text('offer_section_hint')) + '</p>' +
        '<div class="offers-switch" role="group"><button type="button" data-view-switch="brokers" aria-selected="' +
        (view === 'brokers') + '">' + UI.esc(text('offer_view_brokers')) + '</button><button type="button" data-view-switch="compare" aria-selected="' +
        (view === 'compare') + '">' + UI.esc(text('offer_view_compare')) + '</button></div>' +
        '<div class="offers-saved" data-intent-saved hidden></div>' +
        (saveError ? '<div class="offers-save-error" role="alert">' + UI.esc(saveError.text) +
          (saveError.retry ? '<button type="button" class="btn" data-retry>' + UI.esc(text('offer_retry')) + '</button>' : '') + '</div>' : '') +
        (view === 'brokers' ? brokerView() : compareView()) +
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
      paint();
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
        if (unselect) unselect.addEventListener('click', function () { selected[home.key] = false; api.close(); paint(); });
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
        button.addEventListener('click', function () { view = button.getAttribute('data-view-switch'); paint(); });
      });
      ctx.el.querySelectorAll('[data-select-home]').forEach(function (button) {
        button.addEventListener('click', function () { toggle(button.getAttribute('data-select-home')); });
      });
      ctx.el.querySelectorAll('[data-home]').forEach(function (button) {
        button.addEventListener('click', function () { homeSheet(button.getAttribute('data-home')); });
      });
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
      API.renterOffers(ctx.params.id).then(function (result) {
        if (!alive) return;
        data = result; selected = {}; (data.homes || []).forEach(function (home) { if (home.in_shortlist) selected[home.key] = true; }); paint();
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
      rememberTexts(publicTexts);
      if (publicTexts.offer_title) ctx.setTitle(publicTexts.offer_title);
      load();
    }, load);
    return {
      noBack: true,
      buttons: function () {
        var count = schedulableKeys().length;
        return screenState === 'ready' && count && data && !data.request.read_only ?
          { main: { text: fill(text('btn_schedule_n'), { n: count }), loading: sending, onClick: confirmContact } } : {};
      },
      destroy: function () { alive = false; }
    };
  });

  App.route('/offers/:id/home/:key', '', function (ctx) {
    var alive = true, texts = savedTexts();
    function detailText(key) { return texts[key] || FALLBACK_TEXTS[key] || ''; }
    function detailState(kind, retry) {
      var labels = { loading: 'offer_loading', network: 'offer_error_network', session: 'offer_session_expired', missing: 'offer_empty' };
      ctx.el.innerHTML = '<main class="offers-page" data-offers-state="' + UI.esc(kind) + '"><div class="offers-state" role="status"><p>' +
        UI.esc(detailText(labels[kind])) + '</p>' + (retry ? '<button type="button" class="btn" data-retry>' +
        UI.esc(detailText('offer_retry')) + '</button>' : '') + '</div></main>';
      var retryButton = ctx.el.querySelector('[data-retry]');
      if (retryButton) retryButton.addEventListener('click', loadDetail);
      App.refreshChrome();
    }
    function fact(label, value) {
      return '<dt>' + UI.esc(label) + '</dt><dd>' + UI.esc(value || '\u2014') + '</dd>';
    }
    function paint(result) {
      var home = result.home; texts = result.texts || texts;
      ctx.setTitle(home.title);
      var photos = (home.photos || []).length ? home.photos.map(function (url) {
        return '<img src="' + UI.esc(url) + '" alt="' + UI.esc(home.title) + '">';
      }).join('') : '<div class="offer-detail__photo-empty">' + UI.esc(detailText('offer_no_photo')) + '</div>';
      ctx.el.innerHTML = '<main class="offers-page offer-detail" data-home-page><div class="offer-detail__photos">' + photos + '</div><h1>' + UI.esc(home.title) + '</h1>' +
        '<div class="offer-detail__price">' + UI.esc(home.price_text) + '</div>' + positionLine(home, true) + '<p>' +
        UI.esc(home.fit_text + (home.fit_reason_text ? ' \u00b7 ' + home.fit_reason_text : '')) + '</p>' +
        (home.cheaper_text ? '<p data-cheaper>' + UI.esc(home.cheaper_text) + '</p>' : '') +
        '<dl>' + fact(detailText('offer_row_area'), home.area_label) + fact(detailText('offer_row_size'), home.area_text) +
        fact(detailText('offer_row_rooms'), home.rooms_text) + fact(detailText('offer_row_deposit'), home.deposit_text) +
        fact(detailText('offer_row_furnishing'), home.furnishing_text) + fact(detailText('offer_row_pets'), home.pet_text) +
        fact(detailText('offer_row_available'), home.available_text) + fact(detailText('offer_row_amenities'), (home.amenities || []).join(' \u00b7 ')) +
        fact(detailText('offer_row_floor'), home.floor_text) + fact(detailText('offer_row_direction'), home.direction_text) +
        fact(detailText('offer_row_fee'), home.fee_text) + fact(detailText('offer_row_electric'), home.electric_text) +
        fact(detailText('offer_row_water'), home.water_text) + '</dl>' +
        '<p class="offers-read-only">' + UI.esc(home.contact_note) + '</p></main>';
      App.refreshChrome();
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
      if (alive) { texts = result && result.texts || {}; rememberTexts(texts); loadDetail(); }
    }, loadDetail);
    return { buttons: function () { return {}; }, destroy: function () { alive = false; } };
  });
})(window);
