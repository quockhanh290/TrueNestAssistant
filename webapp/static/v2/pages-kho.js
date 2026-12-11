/* KHO (05/11/2026): the renter's stock page /v2/kho/<rid>. The server owns every rule, the order and every phrase
 * (renter_stock.py); this page only draws the list/grid, the ticks and the one bottom button. Layout follows
 * UI/mock-kho-2026-11-05/kho.html. No broker name or number ever reaches this page. */
(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI;
  var VIEW_PREF = 'truenest-kho-view';
  /* Language-neutral last resort; normal copy comes from renter_text.py. */
  var FALLBACK = { kho_page_title: 'TrueNest', kho_loading: '…', kho_btn_retry: '↻', kho_btn_reopen: '↻',
    kho_btn_select: '—', kho_btn_ask: '{n}', kho_btn_ask_one: '1' };
  var IC = {
    chk: '<svg class="kho-ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M20 6 9 17l-5-5" /></svg>',
    home: '<svg class="kho-ic kho-ic--big" viewBox="0 0 24 24" aria-hidden="true"><path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8" /> <path d="M3 10a2 2 0 0 1 .709-1.528l7-6a2 2 0 0 1 2.582 0l7 6A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" /></svg>',
    wifi: '<svg class="kho-ic kho-ic--big" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20h.01" /> <path d="M8.5 16.429a5 5 0 0 1 7 0" /> <path d="M5 12.859a10 10 0 0 1 5.17-2.69" /> <path d="M19 12.859a10 10 0 0 0-2.007-1.523" /> <path d="M2 8.82a15 15 0 0 1 4.177-2.643" /> <path d="M22 8.82a15 15 0 0 0-11.288-3.764" /> <path d="m2 2 20 20" /></svg>',
    lock: '<svg class="kho-ic kho-ic--big" viewBox="0 0 24 24" aria-hidden="true"><rect width="18" height="11" x="3" y="11" rx="2" ry="2" /> <path d="M7 11V7a5 5 0 0 1 10 0v4" /></svg>',
    grid: '<svg class="kho-ic" viewBox="0 0 24 24" aria-hidden="true"><rect x="4" y="4" width="6.5" height="6.5" rx="1.5"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1.5"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="1.5"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1.5"/></svg>',
    list: '<svg class="kho-ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M3 5h.01" /> <path d="M3 12h.01" /> <path d="M3 19h.01" /> <path d="M8 5h13" /> <path d="M8 12h13" /> <path d="M8 19h13" /></svg>'
  };

  function fill(value, slots) {
    return String(value || '').replace(/\{([^}]+)\}/g, function (_, key) {
      return slots && slots[key] != null ? String(slots[key]) : '';
    });
  }

  App.route('/kho/:id', '', function (ctx) {
    var data = null, boot = {}, picked = {}, alive = true, sending = false, screen = 'loading', error = '';
    var view = PF.prefGet(VIEW_PREF) === 'grid' ? 'grid' : 'list';

    function t(key) { return (data && data.texts && data.texts[key]) || boot[key] || FALLBACK[key] || ''; }
    function chosen() { return Object.keys(picked).filter(function (key) { return picked[key]; }); }
    function shell(inner) {
      return '<main class="kho-page" data-renter data-kho-page data-view="' + view + '">' + inner + '</main>';
    }
    function state(kind) {
      screen = kind;
      var spec = {
        loading: [null, 'kho_title', 'kho_loading', ''],
        empty: [IC.home, 'kho_empty_title', 'kho_empty_body',
          '<button type="button" class="btn" data-kho-edit>' + UI.esc(t('kho_btn_edit')) + '</button>' +
          '<button type="button" class="btn kho-btn-ghost" data-kho-close>' + UI.esc(t('kho_btn_back')) + '</button>'],
        error: [IC.wifi, 'kho_error_title', 'kho_error_body',
          '<button type="button" class="btn" data-kho-retry>' + UI.esc(t('kho_btn_retry')) + '</button>'],
        expired: [IC.lock, 'kho_expired_title', 'kho_expired_body',
          '<button type="button" class="btn" data-kho-reopen>' + UI.esc(t('kho_btn_reopen')) + '</button>']
      }[kind];
      if (kind === 'loading') {
        ctx.el.innerHTML = shell('<div data-kho-state="loading" role="status"><div class="kho-head"><h1>' +
          UI.esc(t('kho_title')) + '</h1><p class="kho-sub">' + UI.esc(t('kho_loading')) + '</p></div>' +
          new Array(5).join('<div class="kho-skel"></div>') + '</div>');
      } else {
        ctx.el.innerHTML = shell('<div class="kho-state" data-kho-state="' + kind + '" role="status">' + spec[0] +
          '<h2>' + UI.esc(t(spec[1])) + '</h2><p>' + UI.esc(t(spec[2])) + '</p>' + spec[3] + '</div>');
      }
      var edit = ctx.el.querySelector('[data-kho-edit]');
      if (edit) edit.addEventListener('click', function () { App.go('/request/' + ctx.params.id); });
      var close = ctx.el.querySelector('[data-kho-close]');
      if (close) close.addEventListener('click', function () { PF.close(); });
      var retry = ctx.el.querySelector('[data-kho-retry]');
      if (retry) retry.addEventListener('click', load);
      var reopen = ctx.el.querySelector('[data-kho-reopen]');
      if (reopen) reopen.addEventListener('click', function () { PF.close(); });
      App.refreshChrome();
    }
    function photo(item, cls) {
      return item.thumb ? '<img class="' + cls + '" src="' + UI.esc(item.thumb) + '" alt="" loading="lazy">' :
        '<span class="' + cls + ' kho-ph--empty" aria-hidden="true">' + IC.home + '</span>';
    }
    function price(item) {
      return '<span class="kho-p" data-num>' + UI.esc(item.from_text || item.price_text) + '</span>';
    }
    function position(item) {
      var value = item.price_position || {};
      return '<span class="kho-position kho-position--' + UI.esc(value.state || 'unknown') +
        '" data-price-position="' + UI.esc(value.state || 'unknown') + '">' + UI.esc(value.text || '') + '</span>';
    }
    function card(item) {
      var on = !!picked[item.key], low = item.incomplete ? ' is-low' : '';
      var attrs = ' data-kho-item data-kho-key="' + UI.esc(item.key) + '" data-kho-price="' + Number(item.price_vnd) + '"';
      var pick = '<button type="button" class="kho-pick" data-kho-pick="' + UI.esc(item.key) + '" aria-pressed="' + on +
        '" aria-label="' + UI.esc(item.title) + '">' + IC.chk + '</button>';
      if (view === 'grid') {
        return '<div class="kho-cell' + low + '"' + attrs + ' aria-selected="' + on + '">' + photo(item, 'kho-cell__ph') + pick +
          '<span class="kho-cell__body">' + price(item) + position(item) + '<span class="kho-m">' + UI.esc(item.meta || item.title) + '</span></span></div>';
      }
      return '<div class="kho-row' + low + '"' + attrs + ' aria-selected="' + on + '">' + photo(item, 'kho-row__ph') +
        '<span class="kho-row__body"><span class="kho-t">' + UI.esc(item.title) + '</span><span class="kho-m">' + UI.esc(item.meta || '') +
        '</span>' + price(item) + position(item) + '</span>' + pick + '</div>';
    }
    function paint() {
      if (!data.items.length) { state('empty'); return; }
      screen = 'ready';
      ctx.setTitle(t('kho_page_title'));
      var items = data.items, out = '', headed = false;
      items.forEach(function (item) {
        if (item.incomplete && !headed) {
          headed = true;
          out += '<div class="kho-divider" data-kho-incomplete-heading>' + UI.esc(t('kho_incomplete_heading')) + '</div>';
        }
        out += card(item);
      });
      ctx.el.innerHTML = shell(
        (data.read_only ? '<div class="offers-read-only" data-read-only>' + UI.esc(data.read_only_text || '') + '</div>' : '') +
        '<div class="kho-head"><h1>' + UI.esc(t('kho_title')) + '</h1><p class="kho-sub">' + UI.esc(t('kho_hint')) + '</p>' +
        '<p class="kho-req" data-kho-request>' + UI.esc(data.request && data.request.summary || '') + '</p></div>' +
        '<div class="kho-sort"><span>' + UI.esc(fill(t('kho_sort'), { n: items.length })) + '</span>' +
        '<button type="button" class="kho-vt" data-kho-view-toggle aria-label="' + UI.esc(t(view === 'grid' ? 'kho_view_list' : 'kho_view_grid')) + '">' +
        '<span aria-pressed="' + (view === 'list') + '">' + IC.list + '</span><span aria-pressed="' + (view === 'grid') + '">' + IC.grid + '</span></button></div>' +
        (error ? '<div class="offers-save-error" role="alert">' + UI.esc(error) + '</div>' : '') +
        '<div class="' + (view === 'grid' ? 'kho-grid' : 'kho-list') + '">' + out + '</div>');
      bind();
      App.refreshChrome();
    }
    function bind() {
      ctx.el.querySelectorAll('[data-kho-pick]').forEach(function (button) {
        button.addEventListener('click', function () {
          if (data.read_only) return;
          var key = button.getAttribute('data-kho-pick');
          picked[key] = !picked[key];
          error = '';
          PF.haptic.select();
          paint();
        });
      });
      var toggle = ctx.el.querySelector('[data-kho-view-toggle]');
      if (toggle) toggle.addEventListener('click', function () {
        view = view === 'grid' ? 'list' : 'grid';
        PF.prefSet(VIEW_PREF, view);          /* browser only: the choice never goes to the server */
        PF.haptic.select();
        paint();
      });
    }
    function askAgain(changed) {   /* decision 40: the price moved; "Có" is the same ask at the new price */
      PF.confirm(changed.question, function (ok) {
        if (!ok) { load(); return; }
        var seen = {}; seen[changed.key] = changed.price_vnd;
        API.renterStockAsk(ctx.params.id, [changed.key], seen).then(function (result) {
          if (result && result.price_changed && result.price_changed.length) { askAgain(result.price_changed[0]); return; }
          App.go(result && result.next ? result.next : '/offers/' + ctx.params.id);
        }, function () { load(); });
      });
    }
    function send() {
      var keys = chosen();
      if (!keys.length || sending) return;
      sending = true; error = ''; App.refreshChrome();
      var seen = {}; (data.items || []).forEach(function (item) { if (keys.indexOf(item.key) >= 0) seen[item.key] = item.price_vnd; });
      API.renterStockAsk(ctx.params.id, keys, seen).then(function (result) {
        if (!alive) return;
        sending = false;
        if (result && result.price_changed && result.price_changed.length) { askAgain(result.price_changed[0]); return; }
        PF.haptic.success();
        App.go(result && result.next ? result.next : '/offers/' + ctx.params.id);
      }, function (failure) {
        if (!alive) return;
        sending = false;
        if (failure.status === 401) { state('expired'); return; }
        error = t('kho_error_body');
        load();
      });
    }
    function load() {
      state('loading');
      API.renterStock(ctx.params.id).then(function (result) {
        if (!alive) return;
        data = result; data.items = data.items || [];
        var keys = {};
        data.items.forEach(function (item) { keys[item.key] = true; });
        Object.keys(picked).forEach(function (key) { if (!keys[key]) delete picked[key]; });
        paint();
      }, function (failure) {
        if (!alive) return;
        if (failure.status === 401) state('expired');
        else if (failure.status === 404) state('empty');
        else state('error');
      });
    }

    API.renterKhoTexts().then(function (result) {
      if (!alive) return;
      boot = result && result.texts || {};
      if (screen !== 'ready') {
        if (screen === 'loading') state('loading'); else state(screen);
      }
    }, function () {});
    load();
    return {
      buttons: function () {
        if (screen !== 'ready' || !data || data.read_only || !data.items.length) return {};
        var n = chosen().length;
        return { main: { text: n ? (n === 1 ? t('kho_btn_ask_one') : fill(t('kho_btn_ask'), { n: n })) : t('kho_btn_select'),
          disabled: !n, loading: sending, onClick: send } };
      },
      destroy: function () { alive = false; }
    };
  });
})(window);
