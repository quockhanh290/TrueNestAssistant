(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI;
  var CHOICES = [['deposited', 'check', 'green', 'answer_deposited_signed'], ['negotiating', 'messageCircle', 'orange', 'deal_check_negotiating'],
    ['not_renting', 'close', 'red', 'deal_check_not_renting']];
  function fill(value, slots) { var s = String(value || ''), h = slots && typeof slots.home === 'string' ? slots.home : ''; if (/^căn(\s|$)/i.test(h)) { slots = Object.assign({}, slots, { home: h }); s = s.replace(/Căn \{home\}/g, h.charAt(0).toUpperCase() + h.slice(1)).replace(/căn \{home\}/g, h.charAt(0).toLowerCase() + h.slice(1)); } return s.replace(/\{([^}]+)\}/g, function (_, key) { return slots && slots[key] != null ? String(slots[key]) : ''; }); }

  /* DEAL30: the neutral "how is it going with {home}?" question, one tap. The answer goes through the bot's own function. */
  App.route('/deal/:id/:home', '', function (ctx) {
    var alive = true, data = null, saving = false, fallback = {}, thanked = false;
    function t(key, slots) { return fill(data && data.texts && data.texts[key] || fallback[key] || '', slots); }
    function shell(state, body) {
      ctx.el.innerHTML = '<main class="debrief-page" data-renter data-deal-page data-deal-state="' + state + '">' + body + '</main>';
      var retry = ctx.el.querySelector('[data-retry]');
      if (retry) retry.addEventListener('click', load);
      App.refreshChrome();
    }
    function center(title, copy, retry) {
      return '<section class="debrief-center"><div><h1>' + UI.esc(title) + '</h1><p>' + UI.esc(copy) + '</p>' +
        (retry ? '<button type="button" class="btn btn--primary debrief-retry" data-retry>' + UI.esc(t('debrief_reply')) + '</button>' : '') + '</div></section>';
    }
    function card() {
      var home = data.home, thumb = home.thumb ? '<img src="' + UI.esc(home.thumb) + '" alt="">' : '<span class="debrief-thumb"></span>';
      return '<article class="debrief-hero" data-deal-card><div class="debrief-hero__img">' + thumb + '</div><div class="debrief-hero__price">' +
        UI.esc(home.price_text) + '</div><div class="debrief-hero__body"><strong>' + UI.esc(home.title) + '</strong><div class="debrief-meta">' +
        UI.esc(home.meta_text || '') + '</div></div></article>';
    }
    function paint() {
      if (thanked) { paintDone(); return; }
      var rows = CHOICES.map(function (row) {
        return '<button type="button" class="debrief-reason debrief-reason--tile' + (data.answer === row[0] ? ' debrief-reason--on' : '') + '" data-deal-answer="' + row[0] + '" aria-pressed="' + (data.answer === row[0] ? 'true' : 'false') + '">' + UI.tile(row[1], row[2], 32, 18) +
          '<span>' + UI.esc(t(row[3])) + '</span>' + UI.ICON.chevron(16) + '</button>';
      }).join('');
      shell(data.answer ? 'answered' : 'ready', card() + '<h1 class="debrief-q">' + UI.esc(t('deal_check_ask', { home: data.home.title })) + '</h1><div class="debrief-reasons">' + rows + '</div>');
      Array.prototype.forEach.call(ctx.el.querySelectorAll('[data-deal-answer]'), function (button) {
        button.addEventListener('click', function () { choose(button.getAttribute('data-deal-answer')); });
      });
    }
    function paintDone() {
      shell('done', card() + '<h1 class="debrief-q">' + UI.esc(t('deal_check_thanks')) + '</h1>');
    }
    function fail(error, saveFailed) {
      if (!alive) return;
      if (error && error.status === 401) shell('session', center(t('debrief_session_expired_title'), t('debrief_session_expired_body'), false));
      else if (error && error.status === 404) shell('empty', center(t('deal_check_empty_title'), t('deal_check_empty_body'), false));
      else if (saveFailed) shell('error', center(t('debrief_save_error_title'), t('debrief_save_error_body'), true));
      else shell('error', center(t('debrief_load_error_title'), t('debrief_load_error_body'), true));
    }
    function choose(answer) {
      if (saving) return;
      saving = true; PF.haptic.select();
      API.saveRenterDealCheck(ctx.params.id, ctx.params.home, answer).then(function () {
        if (!alive) return; saving = false; data.answer = answer; thanked = true; paintDone();
      }, function (error) { saving = false; fail(error, true); });
    }
    function load() {
      shell('loading', UI.debriefSkeleton());
      API.renterDealCheck(ctx.params.id, ctx.params.home).then(function (result) { if (alive) { data = result; paint(); } }, function (error) { fail(error, false); });
    }
    API.renterRequest(ctx.params.id).then(function (request) {
      return API.renterDebriefTexts(request && request.lang);
    }, function () { return API.renterDebriefTexts(); }).then(function (result) {
      fallback = result && result.texts || {}; if (alive) load();
    }, function () { if (alive) load(); });
    return { buttons: function () { return {}; }, destroy: function () { alive = false; } };
  });
})(window);
