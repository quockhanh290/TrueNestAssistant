/* Renter hub, Privacy & profile, and viewed-home history. Server data owns every door and count. */
(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI;
  if (root.document && root.document.head && root.document.querySelector && !root.document.querySelector('link[href="/static/v2/renter.css"]')) {
    var renterStyle = root.document.createElement('link');
    renterStyle.rel = 'stylesheet'; renterStyle.href = '/static/v2/renter.css';
    root.document.head.appendChild(renterStyle);
  }

  function goRows(ctx) {
    ctx.el.querySelectorAll('[data-go]').forEach(function (row) {
      row.addEventListener('click', function () { App.go(row.getAttribute('data-go')); });
    });
  }
  function stateBlock(kind, text, retry, openBot, title) {
    return '<div class="me-state' + (kind === 'empty' ? ' me-state--flow' : '') + '" role="status">' + (title ? '<h2 class="me-state__title">' + UI.esc(title) + '</h2>' : '') +
      '<p>' + UI.esc(text || '') + '</p>' +
      (retry ? '<button type="button" data-retry>' + UI.esc(retry) + '</button>' : '') +
      (openBot ? '<button type="button" data-open-bot>' + UI.esc(openBot) + '</button>' : '') + '</div>';
  }
  function count(value, fresh) {
    if (value == null) return '';
    return '<span class="me-count">' + (fresh ? '<i></i>' : '') + UI.esc(value) + '</span>';
  }
  function row(kind, title, sub, path, number, fresh, attrs) {
    return '<button type="button" class="me-row" data-me-row="' + UI.esc(kind) + '" data-go="' + UI.esc(path) + '" ' + (attrs || '') +
      '><span class="me-icon me-icon--' + UI.esc(kind) + '" data-row-icon aria-hidden="true">' + (UI.ICON[{ offers: 'home', schedule: 'calendar', request: 'doc', kho: 'building', privacy: 'lock' }[kind]] || UI.ICON.chevron)(20) +
      '</span><span class="me-row__text"><strong>' + UI.esc(title) + '</strong><small>' + UI.esc(sub || '') +
      '</small></span>' + count(number, fresh) + '<span class="me-chevron" aria-hidden="true">›</span></button>';
  }
  function hubStateBlock(kind, message, action, actionKind, title) {
    return '<section class="renter-state" data-state-block role="status" data-q="main"><span class="renter-state__icon" aria-hidden="true">' +
      UI.ICON[{ empty: 'home', error: 'alert', expired: 'lock' }[kind] || 'home'](28) + '</span><h2>' +
      UI.esc(title || message || '') + '</h2><p>' + UI.esc(message || '') + '</p>' + (action ? '<button type="button" ' +
      (actionKind === 'retry' ? 'data-retry' : 'data-open-bot') + '>' + UI.esc(action) + '</button>' : '') + '</section>';
  }

  var PICK_KEY = 'tn.me.request';   /* UI preference only: the id of the chosen request, never its data */
  function remembered() { return PF.prefGet(PICK_KEY) || ''; }
  function forget() { PF.prefSet(PICK_KEY, ''); }

  App.route('/me', '', function (ctx) {
    var alive = true, data = { texts: {} }, wanted = String((ctx.query || {}).request || '') || remembered(), pickOpen = false;
    function paintState(kind) {
      var t = data && data.texts || {};
      var message = kind === 'expired' ? t.hub_expired : kind === 'error' ? t.hub_error : t.hub_empty_body;
      var stateBody = kind === 'expired' ? t.renter_reopen_bot : message;
      var body = kind === 'loading' ? '<div class="renter-skeleton" data-skeleton></div><div class="renter-skeleton" data-skeleton></div><div class="renter-skeleton renter-skeleton--short" data-skeleton></div>' :
        hubStateBlock(kind, stateBody, kind === 'error' ? t.hub_retry : kind === 'empty' || kind === 'expired' ? t.hub_open_bot : '',
          kind === 'error' ? 'retry' : 'open', kind === 'empty' ? t.hub_empty_title : message);
      if (kind === 'empty') body += '<div class="me-group" data-me-nav>' +
        '<button type="button" class="me-row" data-me-row="request" data-open-bot><span class="me-row__text"><strong>' +
        UI.esc(t.hub_row_request || '') + '</strong></span></button>' +
        '<button type="button" class="me-row" data-me-row="privacy" data-go="/me/privacy"><span class="me-row__text"><strong>' +
        UI.esc(t.hub_row_privacy || '') + '</strong></span><span class="me-chevron" aria-hidden="true">›</span></button></div>';
      ctx.el.innerHTML = '<main class="me-page" data-renter data-me-page data-me-state="' + kind + '">' + body + '</main>';
      bind(); goRows(ctx); App.refreshChrome();
    }
    function paint() {
      var t = data.texts || {}; ctx.setTitle(t.hub_title || '');
      if (!data.request) { paintState('empty'); return; }
      var today = data.today.length ? '<h2>' + UI.esc(t.hub_today) + '</h2><div class="me-group me-today" data-today data-q="main">' + data.today.map(function (item) {
        return '<button type="button" class="me-row" data-today-row data-kind="' + UI.esc(item.kind) + '" data-go="' + UI.esc(item.path) +
          '"><span class="me-row__text"><strong>' + UI.esc(item.title) + '</strong><small>' + UI.esc(item.sub) +
          '</small></span><span class="me-chevron" aria-hidden="true">›</span></button>';
      }).join('') + '</div>' : '';
      var labels = { offers: t.hub_row_offers, schedule: t.hub_row_schedule, request: t.hub_row_request,
        kho: t.hub_row_kho, privacy: t.hub_row_privacy };
      var choices = data.requests || [], head;
      if (choices.length >= 2) {
        head = '<div class="me-group me-pick"><button type="button" class="me-row" data-request-picker aria-expanded="' + pickOpen +
          '"><span class="me-icon" aria-hidden="true">' + UI.ICON.doc(20) + '</span><span class="me-row__text"><strong>' +
          UI.esc(t.hub_pick_title) + '</strong><small>' + UI.esc(data.request.summary) + '</small></span>' +
          count(String(t.hub_pick_count || '{n}').replace('{n}', choices.length)) + '<span class="me-chevron" aria-hidden="true">›</span></button>' +
          '<div class="me-pick__list" data-request-list' + (pickOpen ? '' : ' hidden') + '>' + choices.map(function (item) {
            var on = item.id === data.request.id;
            return '<button type="button" class="me-row me-pick__option" data-request-option="' + UI.esc(item.id) + '"' +
              (on ? ' aria-current="true"' : '') + '><span class="me-row__text"><strong>' + UI.esc(item.summary) +
              '</strong></span>' + (on ? '<span class="me-check" aria-hidden="true">' + UI.ICON.check(18) + '</span>' : '') + '</button>';
          }).join('') + '</div></div>';
      } else head = '<p class="me-summary">' + UI.esc(data.request.summary) + '</p>';
      var renterInitial = data.renter_name ? data.renter_name.slice(0, 1).toUpperCase() : ''; // display-only
      var greeting = data.renter_name ? '<header class="me-greeting" data-greeting><span data-avatar>' + UI.esc(renterInitial) +
        '</span><strong>' + UI.esc(data.renter_name) + '</strong></header>' : '';
      var offerCard = data.offers_card ? '<button type="button" class="me-offers-card" data-offers-card data-go="' + UI.esc(data.offers_card.path) + '">' +
        '<img src="' + UI.esc(data.offers_card.thumb) + '" alt=""><span><strong data-offers-range>' + UI.esc(data.offers_card.price_text) +
        '</strong><small data-offers-count>' + UI.esc(data.offers_card.count) + ' ' + UI.esc(t.hub_row_offers || '') + '</small></span><b aria-hidden="true">›</b></button>' : '';
      ctx.el.innerHTML = '<main class="me-page" data-renter data-me-page data-me-state="ready" data-request-id="' + UI.esc(data.request.id) + '">' +
        greeting + head + today + offerCard + '<div class="me-group" data-me-nav' + (data.today.length ? '' : ' data-q="main"') + '>' +
        data.rows.map(function (item) { return row(item.kind, labels[item.kind], item.sub, item.path, item.count,
          item.new > 0); }).join('') + '</div></main>';
      goRows(ctx); bindPicker(); App.refreshChrome();
    }
    function bindPicker() {
      var toggle = ctx.el.querySelector('[data-request-picker]'), list = ctx.el.querySelector('[data-request-list]');
      if (!toggle) return;
      toggle.addEventListener('click', function () {
        pickOpen = !pickOpen; list.hidden = !pickOpen; toggle.setAttribute('aria-expanded', String(pickOpen));
      });
      ctx.el.querySelectorAll('[data-request-option]').forEach(function (option) {
        option.addEventListener('click', function () {
          var rid = option.getAttribute('data-request-option'); PF.haptic.select(); pickOpen = false;
          if (rid === (data.request && data.request.id)) { list.hidden = true; toggle.setAttribute('aria-expanded', 'false'); return; }
          wanted = rid; PF.prefSet(PICK_KEY, rid); load();
        });
      });
    }
    function bind() {
      var retry = ctx.el.querySelector('[data-retry]'); if (retry) retry.addEventListener('click', load);
      ctx.el.querySelectorAll('[data-open-bot]').forEach(function (open) { open.addEventListener('click', function () { PF.close(); }); });
    }
    function load() {
      paintState('loading');
      var asked = wanted;
      API.renterMe(asked).then(function (result) {
        if (!alive) return;
        result.texts = result.texts || data.texts;
        if (asked && (!result.request || result.request.id !== asked)) { forget(); wanted = ''; }
        else if (asked && (result.requests || []).length >= 2) PF.prefSet(PICK_KEY, asked);
        data = result; paint();
      }, function (error) {
        if (!alive) return;
        if (error.status === 404 && asked) { forget(); wanted = ''; load(); return; }
        paintState(error.status === 401 ? 'expired' : 'error');
      });
    }
    paintState('loading');
    API.renterHubTexts().then(function (result) { if (alive) { data.texts = result.texts || {}; load(); } }, load);
    return { noBack: true, buttons: function () { return {}; }, destroy: function () { alive = false; } };
  });

  App.route('/me/privacy-old', '', function (ctx) {
    var alive = true, texts = {};
    function loadData(ignoreChoice) {
      var asked = ignoreChoice === true ? '' : (String((ctx.query || {}).request || '') || remembered());
      ctx.el.innerHTML = '<main class="me-page" data-privacy-page>' + stateBlock('loading', '…') + '</main>';
      API.renterMe(asked).then(function (data) {
        if (!alive) return;
        var t = data.texts || texts, p = data.privacy;
        texts = t;
        ctx.setTitle(t.privacy_title || '');
        if (!p) { ctx.el.innerHTML = '<main class="me-page" data-privacy-page>' + stateBlock('empty', t.hub_empty_body) + '</main>'; return; }
        function privacyRow(kind, title, sub, item, disabled, avatar) {
          var attrs = disabled ? 'data-disabled' : 'data-go="' + UI.esc(item.path) + '"';
          return '<button type="button" class="me-row" data-privacy-row="' + kind + '" ' + attrs +
            '>' + (avatar ? UI.avatar(title, 36) : '') + '<span class="me-row__text"><strong>' + UI.esc(title) + '</strong><small>' + UI.esc(sub) + '</small></span>' +
            count(item.count) + (disabled ? '' : '<span class="me-chevron" aria-hidden="true">›</span>') + '</button>';
        }
        ctx.el.innerHTML = '<main class="me-page" data-privacy-page>' +
          '<div class="me-group">' + privacyRow('contacts', t.privacy_contacts,
            p.contacts.open ? t.hub_row_privacy_sub : t.privacy_contacts_closed, p.contacts, !p.contacts.open, true) + '</div>' +
          '<div class="me-group">' + privacyRow('kept', t.privacy_kept, t.privacy_kept_sub, p.kept, false) +
          privacyRow('history', t.privacy_history, t.privacy_history_sub, p.history, false) + '</div>' +
          '<p class="privacy-hint" data-privacy-note>' + UI.esc(p.note) + '</p></main>';
        goRows(ctx); App.refreshChrome();
      }, function (error) {
        if (alive && error.status === 404 && asked) { forget(); loadData(true); return; }
        if (alive) ctx.el.innerHTML = '<main class="me-page" data-privacy-page>' + stateBlock(
          error.status === 401 ? 'expired' : 'error', error.status === 401 ? texts.hub_expired : texts.hub_error) + '</main>';
      });
    }
    ctx.el.innerHTML = '<main class="me-page" data-privacy-page>' + stateBlock('loading', '…') + '</main>';
    API.renterHubTexts().then(function (result) {
      if (alive) { texts = result.texts || {}; loadData(); }
    }, function () { loadData(); });
    return { buttons: function () { return {}; }, destroy: function () { alive = false; } };
  });

  App.route('/me/privacy', '', function (ctx) {
    var alive = true, texts = {};
    function r(kind, title, sub, path, disabled, info) {
      return '<button type="button" class="me-row" data-privacy-row="' + kind + '" ' + (disabled ? 'data-disabled' : path ? 'data-go="' + UI.esc(path) + '"' : '') +
        '><span class="me-row__text"><strong>' + UI.esc(title) + '</strong><small>' + UI.esc(sub || '') + '</small></span>' +
        (!disabled && path && !info ? '<span class="me-chevron" aria-hidden="true">›</span>' : '') + '</button>';
    }
    function kh(home) {
      return '<article class="contact-row kept-home" data-kept-home' + (home.gone ? ' data-kept-gone' : '') + '><span class="kept-thumb">' +
        (home.thumb ? '<img src="' + UI.esc(home.thumb) + '" alt="">' : '<span data-photo-empty>' + UI.ICON.home(18) + '</span>') + '</span><span><strong>' +
        UI.esc(home.title) + '</strong><small data-price>' + UI.esc(home.price_text) + '</small><small>' + UI.esc(home.area_label) + '</small></span></article>';
    }
    function loadData(ignoreChoice) {
      var asked = ignoreChoice === true ? '' : (String((ctx.query || {}).request || '') || remembered());
      ctx.el.innerHTML = '<main class="me-page" data-renter data-privacy-page data-privacy-state="loading">' + stateBlock('loading', '…') + '</main>';
      API.renterMe(asked).then(function (data) {
        if (!alive) return;
        var t = data.texts || texts, p = data.privacy; texts = t; ctx.setTitle(t.privacy_head || '');
        if (!p && !data.profile_path) { ctx.el.innerHTML = '<main class="me-page" data-renter data-privacy-page data-privacy-state="empty">' + stateBlock('empty', t.hub_empty_body) + '</main>'; App.refreshChrome(); return; }
        var kept = p && p.kept.shown ? '<section data-privacy-kept><div class="me-group">' + p.kept.homes.map(kh).join('') + '</div>' +
          (p.kept.ask ? '<div class="keep-choices"><button data-keep-choice="keep">' + UI.esc(t.keep_yes || '') + '</button><button data-keep-choice="drop">' + UI.esc(t.keep_no || '') + '</button></div>' : '') + '</section>' : '';
        var rows = '';
        if (p) rows += r('contacts', t.privacy_contacts, p.contacts.open ? t.hub_row_privacy_sub : t.privacy_contacts_closed, p.contacts.path, !p.contacts.open) +
          r('history', t.privacy_history, t.privacy_history_sub, p.history.path, false);
        if (data.profile_path) rows += r('profile', t.privacy_profile, t.privacy_profile_sub, data.profile_path, false);
        rows += r('never', t.privacy_never, t.privacy_never_sub, null, false, true);
        ctx.el.innerHTML = '<main class="me-page" data-renter data-privacy-page data-privacy-state="ready"><header><h1>' + UI.esc(t.privacy_head) + '</h1><p>' + UI.esc(t.privacy_head_sub) +
          '</p></header>' + kept + '<section data-privacy-private class="me-group">' + rows + '</section>' + (p ? '<p data-privacy-note>' + UI.esc(p.note) + '</p>' : '') + '</main>';
        goRows(ctx);
        ctx.el.querySelectorAll('[data-keep-choice]').forEach(function (button) { button.addEventListener('click', function () {
          API.saveRenterKept(data.request.id, button.getAttribute('data-keep-choice')).then(function () {
            ctx.el.querySelectorAll('[data-keep-choice]').forEach(function (choice) { choice.remove(); });
          });
        }); });
        App.refreshChrome();
      }, function (error) {
        if (alive && error.status === 404 && asked) { forget(); loadData(true); return; }
        if (alive) { ctx.el.innerHTML = '<main class="me-page" data-renter data-privacy-page data-privacy-state="' + (error.status === 401 ? 'expired' : 'error') + '">' + stateBlock(
          error.status === 401 ? 'expired' : 'error', error.status === 401 ? texts.hub_expired : texts.hub_error) + '</main>'; App.refreshChrome(); }
      });
    }
    API.renterHubTexts().then(function (result) { if (alive) { texts = result.texts || {}; loadData(); } }, loadData);
    return { buttons: function () { return {}; }, destroy: function () { alive = false; } };
  });

  App.route('/history/:id', '', function (ctx) {
    var alive = true, texts = {};
    function show(kind, message, retry) {
      ctx.el.innerHTML = '<main class="me-page" data-history-page data-history-state="' + kind + '">' +
        stateBlock(kind, message, retry ? texts.history_retry : '') + '</main>';
      var button = ctx.el.querySelector('[data-retry]'); if (button) button.addEventListener('click', load);
      App.refreshChrome();
    }
    function load() {
      show('loading', texts.history_loading || '…');
      API.renterHistory(ctx.params.id).then(function (data) {
        if (!alive) return; texts = data.texts || {}; ctx.setTitle(texts.history_title || '');
        if (!data.homes.length) { show('empty', texts.history_empty); return; }
        ctx.el.innerHTML = '<main class="me-page" data-history-page data-history-state="ready"><div class="history-list">' +
          data.homes.map(function (home) {
            var date = new Intl.DateTimeFormat(data.lang || 'en', { timeZone: 'Asia/Ho_Chi_Minh', day: '2-digit', month: '2-digit', year: 'numeric' }).format(new Date(home.viewed_at * 1000));
            return '<article class="history-row" data-history-home="' + UI.esc(home.key) + '"><span class="history-thumb" aria-hidden="true">' + UI.ICON.home(22) + '</span>' +
              '<span><strong>' + UI.esc(home.title) + '</strong><small>' + UI.esc(date) + '</small><small>' +
              UI.esc(home.note || texts.history_note_empty) + '</small></span><b>' +
              UI.esc(home.verdict ? texts['debrief_verdict_' + home.verdict] : '—') + '</b></article>';
          }).join('') + '</div></main>'; App.refreshChrome();
      }, function (error) { if (alive) show(error.status === 401 ? 'expired' : 'error', error.status === 401 ? texts.history_expired : texts.history_error, error.status !== 401); });
    }
    load(); return { buttons: function () { return {}; }, destroy: function () { alive = false; } };
  });
})(window);
