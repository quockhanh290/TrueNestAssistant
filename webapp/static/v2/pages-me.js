/* Renter hub, Privacy & profile, and viewed-home history. Server data owns every door and count. */
(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI;
  if (root.document && root.document.head && root.document.querySelector && !root.document.querySelector('link[href^="/static/v2/renter.css"]')) {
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
    if (value == null || value === 0) return '';   /* RENTERFIX3 B4: a zero badge says nothing */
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
      UI.esc(title || message || '') + '</h2>' + (message ? '<p>' + UI.esc(message) + '</p>' : '') + (action ? '<button type="button" ' +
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
      var stateBody = kind === 'expired' ? '' : message;   /* RENTERFIX3 B5: expired = one sentence (the title) + one button */
      var body = kind === 'loading' ? '<div class="renter-skeleton" data-skeleton></div><div class="renter-skeleton" data-skeleton></div><div class="renter-skeleton renter-skeleton--short" data-skeleton></div>' :
        hubStateBlock(kind, stateBody, kind === 'error' ? t.hub_retry : kind === 'empty' || kind === 'expired' ? t.hub_open_bot : '',
          kind === 'error' ? 'retry' : 'open', kind === 'empty' ? t.hub_empty_title : message);
      if (kind === 'empty') body += '<div class="me-group" data-me-nav>' +
        '<button type="button" class="me-row" data-me-row="privacy" data-go="/me/privacy"><span class="me-row__text"><strong>' +
        UI.esc(t.hub_row_privacy || '') + '</strong></span><span class="me-chevron" aria-hidden="true">›</span></button></div>';
      ctx.el.__tnHtml = null;   /* the DOM no longer shows the ready page: let the next ready paint run */
      ctx.el.innerHTML = '<main class="me-page" data-renter data-me-page data-me-state="' + kind + '">' + body + '</main>';
      bind(); goRows(ctx); App.refreshChrome();
    }
    function paint() {
      var t = data.texts || {}; ctx.setTitle(t.hub_title || '');
      if (!data.request) { paintState('empty'); return; }
      var TODAY_ICON = { viewing: 'calendar', debrief: 'messageCircle', keep: 'heart', new_offers: 'home', kho: 'building' };
      function todayBadge(item) {   /* only what the JSON carries: a clock time from the viewing line, else a "new" dot */
        var time = item.kind === 'viewing' ? /\b\d{1,2}:\d{2}\b/.exec(String(item.sub || '')) : null;
        return time ? '<span class="hub-chip hub-chip--open" data-today-badge="time">' + UI.esc(time[0]) + '</span>' :
          item.kind === 'viewing' ? '' : '<span class="hub-chip hub-chip--attn" data-today-badge="new" aria-hidden="true"><i></i></span>';
      }
      /* RENTERFIX3 B3: the Offers row (with its new dot) and the price card already open /offers; a third "New offers" Today line is dropped */
      var hasOffersRow = (data.rows || []).some(function (item) { return item.kind === 'offers'; });
      var todayItems = data.today.filter(function (item) { return !(hasOffersRow && item.kind === 'new_offers'); });
      var today = todayItems.length ? '<h2>' + UI.esc(t.hub_today) + '</h2><div class="me-group me-today" data-today data-q="main">' + todayItems.slice(0, 3).map(function (item) {
        return '<button type="button" class="me-row" data-today-row data-kind="' + UI.esc(item.kind) + '" data-go="' + UI.esc(item.path) +
          '"><span class="me-icon me-icon--today-' + UI.esc(item.kind) + '" data-row-icon aria-hidden="true">' + (UI.ICON[TODAY_ICON[item.kind]] || UI.ICON.chevron)(20) +
          '</span><span class="me-row__text"><strong>' + UI.esc(item.title) + '</strong><small>' + UI.esc(item.sub) +
          '</small></span>' + todayBadge(item) + '<span class="me-chevron" aria-hidden="true">›</span></button>';
      }).join('') + '</div>' : '';
      var labels = { offers: t.hub_row_offers, schedule: t.hub_row_schedule, request: t.hub_row_request,
        kho: t.hub_row_kho, privacy: t.hub_row_privacy };
      var choices = data.requests || [], head;
      if (choices.length >= 2) {
        head = '<div class="hub-pick me-pick" data-request-picker role="group" aria-label="' + UI.esc(t.hub_pick_title) + '"><div class="hub-pick__l">' +
          UI.esc(t.hub_pick_title) + '</div><div class="hub-chips" data-request-list>' + choices.map(function (item) {
            var on = item.id === data.request.id;
            return '<button type="button" class="hub-chip hub-chip--pick' + (on ? ' hub-chip--sel' : '') + '" data-request-option="' + UI.esc(item.id) + '"' +
              (on ? ' aria-current="true"' : '') + '>' + (on ? UI.ICON.check(15) : '') + '<span>' + UI.esc(item.summary) + '</span></button>';
          }).join('') + '</div></div>';
      } else head = '<p class="me-summary">' + UI.esc(data.request.summary) + '</p>';
      var renterInitial = data.renter_name ? data.renter_name.slice(0, 1).toUpperCase() : ''; // display-only
      var greeting = data.renter_name ? '<header class="me-greeting" data-greeting><span data-avatar>' + UI.esc(renterInitial) +
        '</span><strong data-greeting-text>' + UI.esc((t.hub_greeting || '').replace('{name}', data.renter_name)) + '</strong></header>' : '';
      var offerRow = (data.rows || []).filter(function (item) { return item.kind === 'offers'; })[0];
      var freshOffers = offerRow && offerRow.new > 0 ? offerRow.new : 0;
      var offerCard = data.offers_card ? '<button type="button" class="me-offers-card" data-offers-card data-go="' + UI.esc(data.offers_card.path) + '">' +
        '<span class="me-offers-card__ph"><img src="' + UI.esc(data.offers_card.thumb) + '" alt="">' +
        (freshOffers ? '<span class="hub-chip hub-chip--sel hub-new" data-offers-new data-count="' + UI.esc(freshOffers) + '"><i></i>' + UI.esc(t.hub_new_badge || '') + '</span>' : '') + '</span>' +
        '<span class="me-offers-card__band"><span><strong data-offers-range>' + UI.esc(data.offers_card.price_text) +
        '</strong> <small data-offers-unit>' + UI.esc(t.hub_price_unit || '') + '</small></span><span class="me-offers-card__go"><span data-offers-count>' +
        UI.esc(data.offers_card.count) + ' ' + UI.esc(t.hub_row_offers || '') + '</span><b aria-hidden="true">›</b></span></span></button>' : '';
      var html = '<main class="me-page" data-renter data-me-page data-me-state="ready" data-request-id="' + UI.esc(data.request.id) + '">' +
        greeting + head + offerCard + today + '<div class="me-group" data-me-nav' + (todayItems.length ? '' : ' data-q="main"') + '>' +
        data.rows.map(function (item) { return row(item.kind, labels[item.kind], item.sub, item.path, item.count,
          item.new > 0); }).join('') + '</div></main>';
      /* Back from a sub page: same data gives same html, so keep the DOM (no image flash, listeners stay) */
      if (UI.setHtml(ctx.el, html)) { goRows(ctx); bindPicker(); }
      App.refreshChrome();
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
    var loaded = false;
    function load(silent) {
      if (silent !== true) paintState('loading');
      var asked = wanted;
      API.renterMe(asked).then(function (result) {
        if (!alive) return;
        loaded = true;
        if (result.server_lang && PF.adoptLanguage && PF.adoptLanguage(result.server_lang)) return;   // UXFIX 21/11: app follows the bot's language until the renter picks one
        result.texts = result.texts || data.texts;
        if (asked && (!result.request || result.request.id !== asked)) { forget(); wanted = ''; }
        else if (asked && (result.requests || []).length >= 2) PF.prefSet(PICK_KEY, asked);
        data = result; paint();
      }, function (error) {
        if (!alive || silent === true) return;
        if (error.status === 404 && asked) { forget(); wanted = ''; load(); return; }
        paintState(error.status === 401 ? 'expired' : 'error');
      });
    }
    paintState('loading');
    API.renterHubTexts().then(function (result) { if (alive) { data.texts = result.texts || {}; load(); } }, load);
    /* RUIFIX12 M5: the router keeps this page's DOM under a sub page, so Back only unhides it; repaint from the server then. */
    return { noBack: true, buttons: function () { return {}; }, onShow: function () { if (loaded) load(true); },
      destroy: function () { alive = false; } };
  });

  /* Ten ngon ngu viet bang chinh ngon ngu do (khong dich), de khach tim ra ngon ngu cua minh du dang o ngon ngu nao. */
  var LANGUAGE_NAMES = { vi: 'Tiếng Việt', en: 'English', ru: 'Русский', zh: '中文', ko: '한국어' };

  /* Chon ngon ngu giao dien (khach chot 16/11): mac dinh theo Telegram, chon xong luu lai va tai lai de moi man doi chu. */
  App.route('/me/language', '', function (ctx) {
    var texts = API.fallbackTexts(), alive = true;
    function paint() {
      var current = PF.userLanguage();
      ctx.setTitle(texts.privacy_language || '');
      ctx.el.innerHTML = '<main class="me-page" data-renter data-language-page data-language-state="ready"><header><h1>' + UI.esc(texts.privacy_language || '') + '</h1></header>' +
        '<section class="me-group" role="radiogroup" data-language-list>' + PF.languages.map(function (code) {
          var on = code === current;
          return '<button type="button" class="me-row" role="radio" aria-checked="' + (on ? 'true' : 'false') + '" data-language-option="' + code + '"><span class="me-row__text"><strong>' +
            UI.esc(LANGUAGE_NAMES[code]) + '</strong></span>' + (on ? '<span class="me-check" data-language-current aria-hidden="true">' + UI.ICON.check(18) + '</span>' : '') + '</button>';
        }).join('') + '</section></main>';
      ctx.el.querySelectorAll('[data-language-option]').forEach(function (row) {
        row.addEventListener('click', function () {
          var code = row.getAttribute('data-language-option');
          PF.haptic.select();
          if (code === PF.userLanguage() && PF.chosenLanguage() === code) return;
          /* UXFIX 21/11: the pick also goes to the server so the bot speaks it (needs API.renterSetLanguage in api2.js) */
          var saved = API.renterSetLanguage ? API.renterSetLanguage(code) : null;
          if (saved && saved.then) saved.then(function () { PF.setLanguage(code); }, function () { PF.setLanguage(code); });
          else PF.setLanguage(code);
        });
      });
      App.refreshChrome();
    }
    paint();
    API.renterHubTexts().then(function (result) { if (alive) { texts = result.texts || texts; paint(); } }, function () {});
    return { buttons: function () { return {}; }, destroy: function () { alive = false; } };
  });

  App.route('/me/privacy', '', function (ctx) {
    var alive = true, texts = {}, saving = false;
    function r(kind, title, sub, path, disabled, info, value) {
      var icon = { contacts: 'phone', history: 'calendar', profile: 'doc', never: 'lock', language: 'globe' }[kind] || 'lock';
      return '<button type="button" class="me-row" data-privacy-row="' + kind + '" ' + (disabled ? 'data-disabled' : path ? 'data-go="' + UI.esc(path) + '"' : '') +
        '><span class="me-icon me-icon--' + kind + '" data-row-icon aria-hidden="true">' + UI.ICON[icon](20) + '</span><span class="me-row__text"><strong>' + UI.esc(title) + '</strong><small>' + UI.esc(sub || '') + '</small></span>' +
        (value ? '<span class="me-row__value" data-row-value>' + UI.esc(value) + '</span>' : '') +
        (!disabled && path && !info ? '<span class="me-chevron" aria-hidden="true">›</span>' : '') + '</button>';
    }
    function kh(home) {
      return '<article class="contact-row kept-home" data-kept-home' + (home.gone ? ' data-kept-gone' : '') + '><span class="kept-thumb">' +
        (home.thumb ? '<img src="' + UI.esc(home.thumb) + '" alt="">' : '<span data-photo-empty>' + UI.ICON.home(18) + '</span>') + '</span><span class="contact-row__body"><strong>' +
        UI.esc(home.title) + '</strong><small data-price>' + UI.esc(home.price_text) + '</small><small>' + UI.esc(home.area_label) + '</small></span></article>';
    }
    function privacyState(kind) {
      var t = texts || {}, body;
      if (kind === 'loading') body = '<div class="renter-skeleton" data-skeleton></div><div class="renter-skeleton" data-skeleton></div>';
      else body = hubStateBlock(kind, kind === 'empty' ? t.hub_empty_body : kind === 'expired' ? '' : t.hub_error_body,
        kind === 'error' ? t.hub_retry : kind === 'expired' ? t.hub_open_bot : '', kind === 'error' ? 'retry' : 'open',
        kind === 'empty' ? t.hub_empty_title : kind === 'expired' ? t.hub_expired : t.hub_error);
      /* LANG 16/11: a brand-new renter has no data yet but is the one who most needs to change the language */
      if (kind === 'empty') body += '<section data-privacy-private class="me-group">' + r('language', t.privacy_language, '', '/me/language', false, false, LANGUAGE_NAMES[PF.userLanguage()]) + '</section>';
      ctx.el.innerHTML = '<main class="me-page" data-renter data-privacy-page data-privacy-state="' + kind + '">' + body + '</main>';
      if (kind === 'empty') goRows(ctx);
      var retry = ctx.el.querySelector('[data-retry]'); if (retry) retry.addEventListener('click', loadData);
      var open = ctx.el.querySelector('[data-open-bot]'); if (open) open.addEventListener('click', function () { PF.close(); });
      App.refreshChrome();
    }
    function loadData(ignoreChoice, quiet) {
      var asked = ignoreChoice === true ? '' : (String((ctx.query || {}).request || '') || remembered());
      if (quiet !== true) privacyState('loading');
      API.renterMe(asked).then(function (data) {
        if (!alive) return;
        var t = (!data.request && texts && texts.hub_empty_body) ? texts : (data.texts || texts), p = data.privacy; texts = t; ctx.setTitle(t.privacy_head || '');
        if (!p && !data.profile_path) { privacyState('empty'); return; }
        var date = p && p.kept.until ? (data.lang === 'en' ? UI.enDay(p.kept.until, true) : new Intl.DateTimeFormat(data.lang || 'en', { timeZone: 'Asia/Ho_Chi_Minh', day: '2-digit', month: '2-digit', year: 'numeric' }).format(new Date(p.kept.until * 1000))) : '';
        var kept = p && p.kept.shown ? '<section data-privacy-kept><h2>' + UI.esc(t.privacy_kept) + ' · ' + UI.esc(p.kept.homes.length) + '</h2><div class="me-group">' + p.kept.homes.map(kh).join('') + '</div>' +
          (date ? '<p data-keep-until>' + UI.esc(String(t.keep_until || '').replace('{date}', date)) + '</p>' : '') +
          (p.kept.ask ? '<div class="keep-choices"><button data-keep-choice="keep">' + UI.esc(t.keep_yes || '') + '</button><button data-keep-choice="drop">' + UI.esc(t.keep_no || '') + '</button></div>' : '') + '</section>' : '';
        var rows = '';
        if (p) rows += r('contacts', t.privacy_contacts, p.contacts.open ? t.privacy_contacts_sub : t.privacy_contacts_closed, p.contacts.path, !p.contacts.open) +
          r('history', t.privacy_history, t.privacy_history_sub, p.history.path, false);
        if (data.profile_path) rows += r('profile', t.privacy_profile, t.privacy_profile_sub, data.profile_path, false);
        rows += r('language', t.privacy_language, '', '/me/language', false, false, LANGUAGE_NAMES[PF.userLanguage()]);
        rows += r('never', t.privacy_never, t.privacy_never_sub, null, false, true);
        ctx.el.innerHTML = '<main class="me-page" data-renter data-privacy-page data-privacy-state="ready"><header><h1>' + UI.esc(t.privacy_head) + '</h1><p>' + UI.esc(t.privacy_head_sub) +
          '</p></header>' + kept + '<h2 class="privacy-group-title">' + UI.esc(t.privacy_group_private) + '</h2><section data-privacy-private class="me-group">' + rows + '</section>' + (p ? '<p data-privacy-note>' + UI.esc(p.note) + '</p>' : '') + '</main>';
        goRows(ctx);
        ctx.el.querySelectorAll('[data-keep-choice]').forEach(function (button) { button.addEventListener('click', function () {
          if (saving) return; saving = true; button.disabled = true; PF.haptic.tap();
          API.saveRenterKept(data.request.id, button.getAttribute('data-keep-choice')).then(function () {
            saving = false; PF.haptic.success();
            if (!alive) return;
            var choices = ctx.el.querySelector('.keep-choices'); if (choices) choices.remove();
            loadData(false, true);
          }, function (error) {
            saving = false; PF.haptic.error();
            if (alive && error.status === 401) { privacyState('expired'); return; }
            ctx.el.querySelectorAll('[data-keep-choice]').forEach(function (choice) { choice.disabled = false; });
            UI.toast(t.hub_error_body || UI.errorText(error));
          });
        }); });
        App.refreshChrome();
      }, function (error) {
        if (alive && error.status === 404 && asked) { forget(); loadData(true); return; }
        if (alive) privacyState(error.status === 401 ? 'expired' : 'error');
      });
    }
    API.renterHubTexts().then(function (result) { if (alive) { texts = result.texts || {}; loadData(); } }, loadData);
    return { buttons: function () { return {}; }, destroy: function () { alive = false; } };
  });

  App.route('/history/:id', '', function (ctx) {
    var alive = true, texts = API.fallbackTexts();   /* du chu cho dang tai / rong / loi mang / het phien truoc khi du lieu ve */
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
        ctx.el.innerHTML = '<main class="me-page" data-history-page data-history-state="ready"><header><h1>' + UI.esc(texts.history_title || '') + '</h1></header><div class="history-list">' +
          data.homes.map(function (home) {
            var date = data.lang === 'en' ? UI.enDay(home.viewed_at, true) : new Intl.DateTimeFormat(data.lang || 'en', { timeZone: 'Asia/Ho_Chi_Minh', day: '2-digit', month: '2-digit', year: 'numeric' }).format(new Date(home.viewed_at * 1000));
            return '<article class="history-row" data-history-home="' + UI.esc(home.key) + '"><span class="history-thumb" aria-hidden="true">' + UI.ICON.home(22) + '</span>' +
              '<span><strong>' + UI.esc(home.title) + '</strong><small>' + UI.esc(date) + '</small><small data-history-note>' +
              UI.esc(home.note || texts.history_note_empty) + '</small></span><b>' +
              UI.esc(home.verdict ? texts['debrief_verdict_' + home.verdict] : (texts.history_no_verdict || '')) + '</b></article>';
          }).join('') + '</div></main>'; App.refreshChrome();
      }, function (error) { if (alive) show(error.status === 401 ? 'expired' : 'error', error.status === 401 ? texts.history_expired : texts.history_error, error.status !== 401); });
    }
    load(); return { buttons: function () { return {}; }, destroy: function () { alive = false; } };
  });
})(window);
