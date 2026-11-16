(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI;
  App.route('/kept/:id', '', function (ctx) {
    var alive = true, texts = {}, saving = false;
    function t(key) { return String(texts[key] || ''); }
    function shell(state, body) {
      ctx.el.innerHTML = '<main class="contacts-page kept-page" data-renter data-kept-page data-kept-state="' + state + '">' + body + '</main>';
      var retry = ctx.el.querySelector('[data-retry]'); if (retry) retry.addEventListener('click', load);
      App.refreshChrome();
    }
    function block(kind, title, copy, retry) {
      return '<section class="renter-state" data-state-block><span class="renter-state__icon">' + UI.ICON[kind === 'error' ? 'alert' : kind === 'expired' ? 'lock' : 'home'](28) +
        '</span><h2>' + UI.esc(title) + '</h2><p>' + UI.esc(copy) + '</p>' + (retry ? '<button data-retry>' +
        UI.esc(t('schedule_retry')) + '</button>' : '') + '</section>';
    }
    function home(item) {
      return '<article class="contact-row kept-home" data-kept-home' + (item.gone ? ' data-kept-gone' : '') + '><span class="kept-thumb">' +
        (item.thumb ? '<img src="' + UI.esc(item.thumb) + '" alt="">' : '<span data-photo-empty>' + UI.ICON.home(18) + '</span>') +
        '</span><div class="contact-row__body"><strong>' + UI.esc(item.title) + '</strong><span data-price>' +
        UI.esc(item.price_text) + '</span><small>' + UI.esc(item.area_label) + '</small></div>' + (item.gone ? '<span>' +
        UI.esc(t('keep_gone')) + '</span>' : '') + '</article>';
    }
    function paint(body) {
      texts = body.texts || texts;
      if (!body.homes || !body.homes.length) { shell('empty', block('empty', t('keep_empty'), t('keep_empty_body'), false)); return; }
      var date = body.until ? (body.lang === 'en' ? UI.enDay(body.until, true) : new Intl.DateTimeFormat(body.lang || 'en', { timeZone: 'Asia/Ho_Chi_Minh', day: '2-digit', month: '2-digit', year: 'numeric' }).format(new Date(body.until * 1000))) : '';
      shell('ready', '<header><h1>' + UI.esc(t('keep_title')) + '</h1>' + (body.choice == null ? '<p>' + UI.esc(t('keep_ask')) + '</p>' : '') +
        '</header><section class="contacts-list">' + body.homes.map(home).join('') + '</section>' + (date ? '<p data-keep-until>' +
        UI.esc(t('keep_until').replace('{date}', date)) + '</p>' : '') + (body.choice == null ? '<div class="keep-choices"><button type="button" data-keep-choice="keep">' +
        UI.esc(t('keep_yes')) + '</button><button type="button" data-keep-choice="drop">' + UI.esc(t('keep_no')) + '</button></div>' : ''));
      ctx.el.querySelectorAll('[data-keep-choice]').forEach(function (button) { button.addEventListener('click', function () { choose(button.getAttribute('data-keep-choice')); }); });
    }
    function choose(choice) {
      if (saving) return; saving = true; PF.haptic.tap();
      ctx.el.querySelectorAll('[data-keep-choice]').forEach(function (choice) { choice.disabled = true; });
      API.saveRenterKept(ctx.params.id, choice).then(function () { saving = false; PF.haptic.success(); if (alive) load(); },
        function (error) {
          saving = false; PF.haptic.error();
          if (!alive) return;
          if (error.status === 401) { shell('session', block('expired', t('contacts_session_title'), t('contacts_session_body'), false)); return; }
          ctx.el.querySelectorAll('[data-keep-choice]').forEach(function (choice) { choice.disabled = false; });
          UI.toast(t('schedule_error_send') || UI.errorText(error));
        });
    }
    function load() {
      shell('loading', '<div class="renter-skeleton" data-skeleton></div><div class="renter-skeleton" data-skeleton></div>');
      API.renterKept(ctx.params.id).then(function (body) { if (alive) paint(body); }, function (error) {
        if (!alive) return;
        if (error.status === 401) shell('session', block('expired', t('contacts_session_title'), t('contacts_session_body'), false));
        else shell('error', block('error', t('contacts_error_title'), t('keep_error_body'), true));
      });
    }
    API.renterScheduleTexts().then(function (result) { texts = result.texts || {}; load(); }, load);
    return { buttons: function () { return {}; }, destroy: function () { alive = false; } };
  });
})(window);
