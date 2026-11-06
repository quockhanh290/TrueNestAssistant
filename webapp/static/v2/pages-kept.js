(function (root) {
  'use strict';
  /* S12: the list of liked homes a renter may keep after her request ended. Data and the keep/drop rule come from
     GET/POST /api/renter/kept/{id} (renter_kept.py, the same functions the bot buttons call). */
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI;

  App.route('/kept/:id', '', function (ctx) {
    var alive = true, texts = {}, state = 'loading', data = null, saving = false;
    function t(key) { return String(texts[key] || ''); }
    function shell(next, body) {
      state = next;
      ctx.el.innerHTML = '<main class="contacts-page kept-page" data-kept-page data-kept-state="' + next + '">' + body + '</main>';
      var retry = ctx.el.querySelector('[data-retry]');
      if (retry) retry.addEventListener('click', load);
      App.refreshChrome();
    }
    function center(title, retry) {
      return '<section class="contacts-center"><span class="contacts-center__icon" aria-hidden="true">◎</span>' +
        '<h1>' + UI.esc(title) + '</h1>' +
        (retry ? '<button type="button" class="btn btn--primary" data-retry>' + UI.esc(t('schedule_retry')) + '</button>' : '') + '</section>';
    }
    function home(item, index) {
      return '<article class="contact-row kept-home" data-kept-home' + (item.gone ? ' data-kept-gone' : '') + '>' +
        '<span class="contact-avatar contact-avatar--' + (index % 6) + '" aria-hidden="true">' +
        UI.esc(String(item.title || '?').charAt(0).toUpperCase()) + '</span>' +
        '<div class="contact-row__body"><strong>' + UI.esc(item.title) + '</strong></div>' +
        '<div class="contact-row__status">' + (item.gone
          ? '<span class="contact-status kept-home__gone">' + UI.esc(t('keep_gone')) + '</span>' : '') + '</div></article>';
    }
    function paint(body) {
      data = body;
      if (!body.homes || !body.homes.length) { shell('empty', center(t('keep_empty'), false)); return; }
      shell('ready', '<header class="contacts-head"><h1>' + UI.esc(t('keep_title')) + '</h1>' +
        (body.choice == null ? '<p>' + UI.esc(t('keep_ask')) + '</p>' : '') + '</header>' +
        '<section class="contacts-list">' + body.homes.map(home).join('') + '</section>');
    }
    function choose(choice) {
      if (saving) return;
      saving = true; PF.haptic.tap(); App.refreshChrome();
      API.saveRenterKept(ctx.params.id, choice).then(function () {
        saving = false; PF.haptic.success(); if (alive) load();
      }, function (error) {
        saving = false; PF.haptic.error();
        if (!alive) return;
        if (error.status === 401) shell('session', center(t('schedule_session'), false));
        else App.refreshChrome();
      });
    }
    function load() {
      shell('loading', '<div class="contacts-skeleton contacts-skeleton--head"></div><div class="contacts-skeleton"></div><div class="contacts-skeleton"></div>');
      API.renterKept(ctx.params.id).then(function (body) {
        if (alive) { texts = body.texts || texts; paint(body); }
      }, function (error) {
        if (!alive) return;
        if (error.status === 401) shell('session', center(t('schedule_session'), false));
        else shell('error', center(t('schedule_error'), true));
      });
    }
    shell('loading', '<div class="contacts-skeleton contacts-skeleton--head"></div><div class="contacts-skeleton"></div>');
    API.renterScheduleTexts().then(function (result) {
      if (alive) { texts = result.texts || {}; load(); }
    }, load);
    return { buttons: function () {
      if (state !== 'ready' || !data || data.choice != null) return {};
      return { mainFirst: true,
        main: { text: t('keep_yes'), loading: saving, onClick: function () { choose('keep'); } },
        secondary: { text: t('keep_no'), onClick: function () { choose('drop'); } } };
    }, destroy: function () { alive = false; } };
  });
})(window);
