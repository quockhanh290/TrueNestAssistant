/* Renter proposal comparison. The server owns every rule and every visible phrase. */
(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI;
  var TEXT_STORE = 'truenest-offer-texts';
  var FALLBACK_TEXTS = {
    offer_title: 'Compare proposals', offer_loading: 'Loading proposals...',
    offer_empty: 'No proposals yet.', offer_error_network: 'Network unavailable. Try again.',
    offer_session_expired: 'Session expired. Open this page from the bot.', offer_retry: 'Try again'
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

  App.route('/offers/:id', '', function (ctx) {
    var data = null, publicTexts = savedTexts(), selected = {}, view = 'brokers', alive = true;
    var sending = false, saveError = null, screenState = 'loading';

    function text(key) { return data && data.texts && data.texts[key] || publicTexts[key] || FALLBACK_TEXTS[key] || ''; }
    function broker(key) {
      return (data && data.brokers || []).filter(function (item) { return item.key === key; })[0];
    }
    function chosenKeys() { return Object.keys(selected).filter(function (key) { return selected[key]; }); }
    function state(kind, retry) {
      screenState = kind;
      var labels = { loading: 'offer_loading', empty: 'offer_empty', network: 'offer_error_network',
        session: 'offer_session_expired', missing: 'offer_empty' };
      ctx.el.innerHTML = '<main class="offers-page" data-offers-page data-offers-state="' + UI.esc(kind) + '">' +
        '<div class="offers-state" role="status"><p>' + UI.esc(text(labels[kind])) + '</p>' +
        (retry ? '<button type="button" class="btn offers-retry" data-retry>' + UI.esc(text('offer_retry')) + '</button>' : '') +
        '</div></main>';
      var button = ctx.el.querySelector('[data-retry]');
      if (button) button.addEventListener('click', load);
      App.refreshChrome();
    }
    function selectControl(item) {
      if (item.contacted) return '<span class="offers-contacted" data-contacted="' + UI.esc(item.key) + '">' +
        UI.esc(text('offer_contacted_label')) + '</span>';
      if (!item.selectable) return '';
      return '<button type="button" class="offers-pick" data-select-broker="' + UI.esc(item.key) +
        '" aria-pressed="' + (selected[item.key] ? 'true' : 'false') + '" aria-label="' + UI.esc(item.name) + '">' +
        '<span aria-hidden="true">' + (selected[item.key] ? '\u2713' : '+') + '</span></button>';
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
      return '<button type="button" class="offer-home' + (home.gone ? ' is-gone' : '') + '" data-home="' + UI.esc(home.key) + '"' +
        (home.gone ? ' data-gone' : '') + '>' + picture(home, 'offer-home__photo') + '<span class="offer-home__body">' +
        '<span class="offer-home__title">' + UI.esc(home.title) + '</span>' +
        '<span class="offer-home__line"><strong>' + UI.esc(home.price_text) + '</strong> \u00b7 ' +
        UI.esc(home.area_label) + ' \u00b7 ' + UI.esc(home.area_text) + '</span>' +
        '<span class="offer-home__meta">' + UI.esc(fitLabel(home)) + '</span>' +
        (home.cheaper_text ? '<span class="offer-home__cheaper" data-cheaper>' + UI.esc(home.cheaper_text) + '</span>' : '') +
        (home.gone ? '<span class="offer-home__gone">' + UI.esc(home.status_text) + '</span>' : '') +
        '</span><span class="offer-home__chev" aria-hidden="true">\u203a</span></button>';
    }
    function brokerView() {
      return '<section data-view="brokers">' + data.brokers.map(function (item) {
        var homes = data.homes.filter(function (home) { return item.home_keys.indexOf(home.key) >= 0; });
        return '<article class="offer-broker" data-broker="' + UI.esc(item.key) + '"><div class="offer-broker__head">' +
          '<span class="offer-avatar offer-avatar--' + UI.esc(item.color) + '">' + UI.esc(item.initial) + '</span>' +
          '<span class="offer-broker__identity"><strong>' + UI.esc(item.name) + '</strong><small>' + UI.esc(item.meta_text) + '</small></span>' +
          selectControl(item) + '</div><div class="offer-broker__homes">' + homes.map(homeCard).join('') + '</div></article>';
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
            selectControl(item) + '</div>';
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
        UI.esc(text('offer_pill_contacted')) + ' ' + summary.contacted + '</span></div>' +
        '<p class="offers-hint">' + UI.esc(text('offer_section_hint')) + '</p>' +
        '<div class="offers-switch" role="group"><button type="button" data-view-switch="brokers" aria-selected="' +
        (view === 'brokers') + '">' + UI.esc(text('offer_view_brokers')) + '</button><button type="button" data-view-switch="compare" aria-selected="' +
        (view === 'compare') + '">' + UI.esc(text('offer_view_compare')) + '</button></div>' +
        '<div class="offers-saved" data-intent-saved hidden></div>' +
        (saveError ? '<div class="offers-save-error" role="alert">' + UI.esc(saveError.text) +
          (saveError.retry ? '<button type="button" class="btn" data-retry>' + UI.esc(text('offer_retry')) + '</button>' : '') + '</div>' : '') +
        (view === 'brokers' ? brokerView() : compareView()) + '</main>';
      bind();
      var newScroll = ctx.el.querySelector('[data-compare-scroll]');
      if (newScroll) newScroll.scrollLeft = scrollLeft;
      App.refreshChrome();
    }
    function toggle(key) {
      var item = broker(key);
      if (!item || !item.selectable || item.contacted) return;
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
          (selected[item.key] && !item.contacted ? '<button type="button" class="btn" data-home-unselect>' +
            UI.esc(fill(text('btn_unselect'), { name: item.name })) + '</button>' : '') + '</div>';
        body.querySelector('[data-home-detail]').addEventListener('click', function () {
          api.close(); App.go('/offers/' + ctx.params.id + '/home/' + home.key);
        });
        var unselect = body.querySelector('[data-home-unselect]');
        if (unselect) unselect.addEventListener('click', function () { selected[item.key] = false; api.close(); paint(); });
      });
    }
    function confirmContact() {
      var keys = chosenKeys();
      if (!keys.length || sending) return;
      saveError = null;
      UI.sheet(text('offer_confirm_title'), function (body, api) {
        body.parentNode.setAttribute('data-confirm-sheet', '');
        body.innerHTML = '<p>' + UI.esc(text('offer_confirm_body')) + '</p><ul>' + keys.map(function (key) {
          return '<li>' + UI.esc(broker(key).name) + '</li>';
        }).join('') + '</ul><div class="offer-sheet-actions"><button type="button" class="btn" data-confirm-cancel>' +
          UI.esc(text('offer_confirm_cancel')) + '</button><button type="button" class="btn btn--primary" data-confirm-send>' +
          UI.esc(text('offer_confirm_send')) + '</button></div>';
        body.querySelector('[data-confirm-cancel]').addEventListener('click', api.close);
        body.querySelector('[data-confirm-send]').addEventListener('click', function () {
          sending = true; App.refreshChrome();
          API.renterContact(ctx.params.id, keys).then(function (result) {
            if (!alive) return;
            sending = false; saveError = null; data = result; selected = {}; api.close(); paint();
            var saved = ctx.el.querySelector('[data-intent-saved]');
            if (saved) { saved.textContent = result.text || text('offer_intent_saved'); saved.hidden = false; }
          }, function (error) {
            if (!alive) return;
            sending = false; api.close();
            if (error.status === 401) { state('session', false); return; }
            if (error.status === 409 && error.data && error.data.error === 'read_only') {
              saveError = { text: error.data.text || '', retry: false };
              API.renterOffers(ctx.params.id).then(function (result) { if (alive) { data = result; paint(); } }, function () {
                if (alive) paint();
              });
              return;
            }
            saveError = { text: error.status === 409 && error.data && error.data.error === 'broker_unavailable' ?
              text('offer_broker_unavailable') : text('offer_error_network'), retry: !error.status };
            paint();
          });
        });
      });
    }
    function bind() {
      ctx.el.querySelectorAll('[data-view-switch]').forEach(function (button) {
        button.addEventListener('click', function () { view = button.getAttribute('data-view-switch'); paint(); });
      });
      ctx.el.querySelectorAll('[data-select-broker]').forEach(function (button) {
        button.addEventListener('click', function () { toggle(button.getAttribute('data-select-broker')); });
      });
      ctx.el.querySelectorAll('[data-home]').forEach(function (button) {
        button.addEventListener('click', function () { homeSheet(button.getAttribute('data-home')); });
      });
      var retry = ctx.el.querySelector('[data-retry]');
      if (retry) retry.addEventListener('click', confirmContact);
    }
    function load() {
      state('loading', false);
      API.renterOffers(ctx.params.id).then(function (result) {
        if (!alive) return;
        data = result; paint();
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
        var count = chosenKeys().length;
        return screenState === 'ready' && count && data && !data.request.read_only ?
          { main: { text: fill(text('btn_contact_n'), { n: count }), loading: sending, onClick: confirmContact } } : {};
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
        '<div class="offer-detail__price">' + UI.esc(home.price_text) + '</div><p>' +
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
