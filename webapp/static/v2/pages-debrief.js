(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI;
  var TEXT_STORE = 'truenest-debrief-texts-';
  function savedTexts(requestId) { try { return JSON.parse(root.sessionStorage.getItem(TEXT_STORE + requestId) || '{}') || {}; } catch (_) { return {}; } }
  function rememberTexts(requestId, value) { try { root.sessionStorage.setItem(TEXT_STORE + requestId, JSON.stringify(value || {})); } catch (_) {} }
  function fill(value, slots) { return String(value || '').replace(/\{([^}]+)\}/g, function (_, key) { return slots && slots[key] != null ? String(slots[key]) : ''; }); }

  App.route('/debrief/:id', '', function (ctx) {
    var alive = true, data = null, texts = savedTexts(ctx.params.id), mode = 'loading', active = null, draft = null, saving = false;
    function t(key, slots) { return fill(data && data.texts && data.texts[key] || texts[key] || '', slots); }
    function shell(state, body) {
      ctx.el.innerHTML = '<main class="debrief-page" data-debrief-page data-debrief-state="' + state + '">' + body + '</main>';
      var retry = ctx.el.querySelector('[data-retry]');
      if (retry) retry.addEventListener('click', load);
      App.refreshChrome();
    }
    function center(title, copy, retry) {
      return '<section class="debrief-center"><div><h1>' + UI.esc(title) + '</h1><p>' + UI.esc(copy) + '</p>' +
        (retry ? '<button type="button" class="btn btn--primary debrief-retry" data-retry>' + UI.esc(t('debrief_reply')) + '</button>' : '') + '</div></section>';
    }
    function allHomes() {
      var out = [];
      (data && data.viewings || []).forEach(function (view) { (view.homes || []).forEach(function (home) { out.push({ home: home, view: view }); }); });
      return out;
    }
    function current() {
      var list = allHomes(), key = active && active.home.key || data && data.next && data.next.key;
      return list.filter(function (item) { return item.home.key === key; })[0] || list.filter(function (item) { return !item.home.verdict; })[0];
    }
    function activeIsLast() {
      return !!(active && active.home.last);
    }
    function homeCard(home, choices) {
      var thumb = home.thumb ? '<img src="' + UI.esc(home.thumb) + '" alt="">' : '<span class="debrief-thumb"></span>';
      return '<article class="debrief-home"><div class="debrief-home__main">' + thumb + '<div class="debrief-home__copy"><strong>' +
        UI.esc(home.title) + '</strong><div class="debrief-meta">' + UI.esc(home.meta_text || '') + '</div><div class="debrief-price">' +
        UI.esc(home.price_text) + '</div></div></div>' + (choices || '') + '</article>';
    }
    function paintAsk() {
      active = current();
      if (!active) { paint(); return; }
      var list = allHomes(), keys = list.map(function (item) { return item.home.key; });
      var number = keys.indexOf(active.home.key) + 1, labels = data.texts.verdicts;
      var rest = list.filter(function (item) { return !item.home.verdict && item.home.key !== active.home.key; });
      var upcoming = rest.length ? '<h2 class="debrief-next">' + UI.esc(t('debrief_next')) + '</h2><div class="debrief-queue">' + rest.map(function (item) {
        return '<div class="debrief-queue__row"><strong>' + UI.esc(item.home.title) + '</strong><span>' + UI.esc(item.home.price_text) +
          '</span><em>' + UI.esc(t('debrief_reply')) + '</em></div>';
      }).join('') + '</div>' : '';
      var buttons = ['liked', 'disliked', 'may_close', 'not_viewed'].map(function (code) {
        return '<button type="button" class="debrief-choice" data-verdict="' + code + '">' + UI.esc(labels[code]) + '</button>';
      }).join('');
      var at = new Date(Number(active.view.slot_at) * 1000).toLocaleString('en-GB', { timeZone: 'Asia/Ho_Chi_Minh', hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit', hourCycle: 'h23' });
      shell('ready', '<div class="debrief-eyebrow">' + UI.esc(active.home.title) + '<span class="debrief-count">' + number + '/' + list.length +
        '</span></div><h1>' + UI.esc(t('debrief_ask', { at: at, broker: active.view.broker_name })) + '</h1>' +
        homeCard(active.home, '<div class="debrief-grid">' + buttons + '</div>') + upcoming);
      Array.prototype.forEach.call(ctx.el.querySelectorAll('[data-verdict]'), function (button) {
        button.addEventListener('click', function () { choose(button.getAttribute('data-verdict')); });
      });
    }
    function choose(verdict) {
      PF.haptic.select();
      draft = { home: active.home.key, verdict: verdict, tags: [], reason: null, note: '' };
      if (verdict === 'not_viewed') { mode = 'missed'; paintMissed(); return; }
      saving = true; App.refreshChrome();
      API.saveRenterDebrief(ctx.params.id, draft).then(function (result) {
        if (!alive) return; data = result; active = current() || active; saving = false; mode = 'detail'; paintDetail();
      }, failSave);
    }
    function paintDetail() {
      var labels = data.texts.tags;
      var chips = Object.keys(labels).map(function (code) {
        return '<button type="button" class="debrief-chip' + (draft.tags.indexOf(code) >= 0 ? ' is-on' : '') + '" data-tag="' + code + '">' + UI.esc(labels[code]) + '</button>';
      }).join('');
      shell('ready', '<div class="debrief-recorded">✓ ' + UI.esc(t('debrief_optional').replace('{verdict}', data.texts.verdicts[draft.verdict])) +
        '</div>' + homeCard(active.home, '') + '<div class="debrief-chips">' + chips + '</div><textarea class="debrief-note" data-note maxlength="500" placeholder="' +
        UI.esc(t('debrief_note')) + '">' + UI.esc(draft.note || '') + '</textarea>');
      Array.prototype.forEach.call(ctx.el.querySelectorAll('[data-tag]'), function (button) {
        button.addEventListener('click', function () {
          var code = button.getAttribute('data-tag'), at = draft.tags.indexOf(code);
          if (at >= 0) draft.tags.splice(at, 1); else draft.tags.push(code);
          PF.haptic.select(); button.classList.toggle('is-on', at < 0);
        });
      });
    }
    function paintMissed() {
      var reasons = data.texts.reasons;
      var buttons = Object.keys(reasons).map(function (code) { return '<button type="button" class="debrief-reason" data-reason="' + code + '">' + UI.esc(reasons[code]) + '</button>'; }).join('');
      shell('ready', '<h1>' + UI.esc(t('debrief_why')) + '</h1>' +
        homeCard(active.home, '') + '<div class="debrief-reasons">' + buttons + '</div>');
      Array.prototype.forEach.call(ctx.el.querySelectorAll('[data-reason]'), function (button) {
        button.addEventListener('click', function () { draft.reason = button.getAttribute('data-reason'); saveAndAdvance(); });
      });
    }
    function saveAndAdvance() {
      var note = ctx.el.querySelector('[data-note]'); if (note) draft.note = note.value;
      draft.finish = draft.verdict !== 'not_viewed' && activeIsLast();
      saving = true; App.refreshChrome();
      API.saveRenterDebrief(ctx.params.id, draft).then(function (result) {
        if (!alive) return; data = result; saving = false; draft = null; active = null; mode = data.done ? 'summary' : 'ask'; paint();
      }, failSave);
    }
    function failSave(error) { saving = false; if (!alive) return; if (error && error.status === 401) shell('session', center(t('debrief_session_expired_title'), t('debrief_session_expired_body'), false)); else shell('error', center(t('debrief_save_error_title'), t('debrief_save_error_body'), true)); }
    function paintSummary() {
      shell('ready', '<h1>' + UI.esc(t('debrief_done')) + '</h1><p>' + UI.esc(t('debrief_done_count', { n: allHomes().length })) + '</p><div class="debrief-summary">' + (data.summary || []).map(function (line) {
        return '<div class="debrief-summary__line" data-summary-line>' + UI.esc(line.text) + '</div>';
      }).join('') + '</div>');
    }
    function paint() {
      if (!data || !(data.viewings || []).length) { mode = 'empty'; shell('empty', center(t('debrief_empty'), t('debrief_empty_body'), false)); return; }
      if (data.done) { mode = 'summary'; paintSummary(); } else if (mode === 'detail') paintDetail(); else if (mode === 'missed') paintMissed(); else { mode = 'ask'; paintAsk(); }
    }
    function load() {
      mode = 'loading'; shell('loading', '<div class="debrief-skeleton"></div>');
      API.renterDebrief(ctx.params.id).then(function (result) { if (alive) { data = result; ctx.setTitle(t('debrief_door')); paint(); } }, function (error) {
        if (!alive) return;
        if (error && error.status === 401) shell('session', center(t('debrief_session_expired_title'), t('debrief_session_expired_body'), false));
        else shell('error', center(t('debrief_load_error_title'), t('debrief_load_error_body'), true));
      });
    }
    function loadTexts(lang) {
      API.renterDebriefTexts(lang).then(function (result) {
        if (!alive) return;
        texts = result && result.texts || texts; rememberTexts(ctx.params.id, texts); load();
      }, load);
    }
    API.renterRequest(ctx.params.id).then(function (request) {
      if (alive) loadTexts(request && request.lang);
    }, function () { if (alive) { if (Object.keys(texts).length) load(); else loadTexts(); } });
    return { buttons: function () {
      if (mode === 'detail') return { main: { text: t(activeIsLast() ? 'debrief_finish' : 'debrief_next'), loading: saving, onClick: saveAndAdvance } };
      if (mode === 'summary') return { mainFirst: true,
        main: { text: t('debrief_more'), onClick: function () { App.go('/offers/' + ctx.params.id); } },
        secondary: { text: t('debrief_stop'), onClick: PF.close } };
      return {};
    }, destroy: function () { alive = false; } };
  });
})(window);
