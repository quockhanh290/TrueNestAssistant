(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI;
  var TEXT_STORE = 'truenest-debrief-texts-';
  function savedTexts(requestId) { try { return JSON.parse(root.sessionStorage.getItem(TEXT_STORE + requestId) || '{}') || {}; } catch (_) { return {}; } }
  function rememberTexts(requestId, value) { try { root.sessionStorage.setItem(TEXT_STORE + requestId, JSON.stringify(value || {})); } catch (_) {} }
  function fill(value, slots) { return String(value || '').replace(/\{([^}]+)\}/g, function (_, key) { return slots && slots[key] != null ? String(slots[key]) : ''; }); }

  App.route('/debrief/:id', '', function (ctx) {
    var alive = true, data = null, texts = savedTexts(ctx.params.id), mode = 'loading', active = null, draft = null, saving = false, skipped = {};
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
    var VERDICT_LOOK = { liked: ['heart', 'green'], disliked: ['close', 'red'], may_close: ['check', 'teal'], not_viewed: ['clock', 'orange'] };
    function heroCard(home, view) {
      var thumb = home.thumb ? '<img src="' + UI.esc(home.thumb) + '" alt="">' : '<span class="debrief-thumb"></span>';
      return '<article class="debrief-hero" data-debrief-hero><div class="debrief-hero__img">' + thumb + '</div>' +
        '<div class="debrief-hero__price">' + UI.esc(home.price_text) + '</div><div class="debrief-hero__body"><strong>' +
        UI.esc(home.title) + '</strong><div class="debrief-meta">' + UI.esc(home.meta_text || '') + '</div></div></article>';
    }
    function viewedAt(view) {
      var at = new Date(Number(view.slot_at) * 1000).toLocaleString('en-GB', { timeZone: 'Asia/Ho_Chi_Minh', hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit', hourCycle: 'h23' });
      return t('debrief_viewed_at', { at: at, broker: view.broker_name });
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
        var look = VERDICT_LOOK[code];
        return '<button type="button" class="debrief-choice" data-verdict="' + code + '">' + UI.tile(look[0], look[1], 36, 20) +
          '<span>' + UI.esc(labels[code]) + '</span></button>';
      }).join('');
      var at = new Date(Number(active.view.slot_at) * 1000).toLocaleString('en-GB', { timeZone: 'Asia/Ho_Chi_Minh', hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit', hourCycle: 'h23' });
      shell('ready', '<div class="debrief-head"><span class="debrief-count" data-debrief-count>' +
        UI.esc(t('debrief_count', { n: number, total: list.length })) + '</span><span class="debrief-meta">' +
        UI.esc(viewedAt(active.view)) + '</span></div>' + heroCard(active.home, active.view) +
        '<section data-q="main"><h1 class="debrief-q">' + UI.esc(t('debrief_ask', { at: at, broker: active.view.broker_name })) + '</h1>' +
        '<div class="debrief-grid">' + buttons + '</div><p class="debrief-hint">' + UI.esc(t('debrief_hint_one_tap')) + '</p></section>' + upcoming);
      Array.prototype.forEach.call(ctx.el.querySelectorAll('[data-verdict]'), function (button) {
        button.addEventListener('click', function () { choose(button.getAttribute('data-verdict')); });
      });
    }
    function choose(verdict) {
      PF.haptic.select();
      draft = { home: active.home.key, verdict: verdict, tags: [], reason: null, note: active.home.note || '' };
      if (verdict === 'not_viewed') { mode = 'missed'; paintMissed(); return; }
      saving = true; App.refreshChrome();
      API.saveRenterDebrief(ctx.params.id, draft).then(function (result) {
        if (!alive) return; data = result; active = current() || active; saving = false; if (stepOf()) { mode = 'followup'; paintFollowup(); } else { mode = 'detail'; paintDetail(); }
      }, failSave);
    }
    function tagGroup(group, codes, labels) {
      var chips = codes.map(function (code) {
        return '<button type="button" class="debrief-chip' + (draft.tags.indexOf(code) >= 0 ? ' is-on' : '') + '" data-tag="' + code + '">' + UI.esc(labels[code]) + '</button>';
      }).join('');
      return '<section class="debrief-group" data-tag-group="' + group + '"><h2>' + UI.esc(t(group === 'good' ? 'debrief_group_good' : 'debrief_group_bad')) +
        '</h2><div class="debrief-chips">' + chips + '</div></section>';
    }
    function paintDetail() {
      var labels = data.texts.tags, groups = data.texts.tag_groups || { good: Object.keys(labels), bad: [] };
      var look = VERDICT_LOOK[draft.verdict] || VERDICT_LOOK.liked;
      shell('ready', '<div class="debrief-recorded" data-debrief-recorded>' + UI.tile(look[0], look[1], 32, 18) + '<span>' +
        UI.esc(t('debrief_optional', { verdict: data.texts.verdicts[draft.verdict] })) + '</span></div>' + homeCard(active.home, '') +
        tagGroup('good', groups.good, labels) + tagGroup('bad', groups.bad, labels) + '<textarea class="debrief-note" data-note maxlength="500" placeholder="' +
        UI.esc(t('debrief_note')) + '">' + UI.esc(draft.note || '') + '</textarea><p class="debrief-hint">' + UI.esc(t('debrief_hint_autoclose')) + '</p>');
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
      var buttons = Object.keys(reasons).map(function (code) { return '<button type="button" class="debrief-reason" data-reason="' + code + '"><span>' + UI.esc(reasons[code]) + '</span>' + UI.ICON.chevron(16) + '</button>'; }).join('');
      shell('ready', '<h1>' + UI.esc(t('debrief_why')) + '</h1>' +
        homeCard(active.home, '') + '<div class="debrief-reasons">' + buttons + '</div>');
      Array.prototype.forEach.call(ctx.el.querySelectorAll('[data-reason]'), function (button) {
        button.addEventListener('click', function () { draft.reason = button.getAttribute('data-reason'); saveAndAdvance(); });
      });
    }
    function saveAndAdvance() {
      if (!draft) {   /* opened straight on a T1/T2/T3 step (reload, bot link): nothing to save, move on */
        if (active) skipped[active.home.key] = true;
        active = null; mode = data.done ? 'summary' : 'ask'; paint(); return;
      }
      var note = ctx.el.querySelector('[data-note]'); if (note) draft.note = note.value;
      var doneKey = draft.home; draft.finish = draft.verdict !== 'not_viewed' && activeIsLast();
      saving = true; App.refreshChrome();
      API.saveRenterDebrief(ctx.params.id, draft).then(function (result) {
        if (!alive) return; skipped[doneKey] = true; data = result; saving = false; draft = null; active = null; mode = data.done ? 'summary' : 'ask'; paint();
      }, failSave);
    }
    /* S9b T1/T2/T3 (spec section 2): the step and the rule come from the server (home.followup); this only draws it. */
    var STEPS = {
      t1: { ask: 'followup_progress_ask', kind: 'progress', source: 't1', rows: [['deposited', 'd', 'check', 'green', 'answer_deposited_signed'], ['negotiating', 'n', 'messageCircle', 'orange', 'followup_negotiating'], ['thinking', 't', 'clock', 'blue', 'followup_thinking']] },
      t2: { ask: 'followup_movein_ask', kind: 'move_in', source: 't2', grid: true, rows: [['this_week', 'w', 'calendar', 'blue', 'followup_movein_this_week'], ['next_week', 'x', 'calendar', 'blue', 'followup_movein_next_week'], ['this_month', 'm', 'calendar', 'blue', 'followup_movein_this_month'], ['unsure', 'u', 'clock', 'orange', 'followup_movein_unsure']] },
      t3: { ask: 'followup_close_ask', kind: 'close', source: 't3', rows: [['yes', 'y', 'check', 'green', 'followup_close_yes'], ['no', 'n', 'clock', 'orange', 'followup_close_no']] }
    };
    function followupOf(item) { return item && item.home && item.home.followup || null; }
    function stepOf() { var f = followupOf(current()); return f && STEPS[f.step] ? f.step : null; }
    function paintFollowup() {
      var step = stepOf(); if (!step) { mode = 'end'; paintEnd(); return; }
      var def = STEPS[step], rows = def.rows.map(function (row) {
        var label = UI.esc(data.texts[row[4]] || '');
        if (def.grid) return '<button type="button" class="debrief-choice" data-answer="' + row[0] + '">' + UI.tile(row[2], row[3], 36, 20) + '<span>' + label + '</span></button>';
        return '<button type="button" class="debrief-reason debrief-reason--tile" data-answer="' + row[0] + '">' + UI.tile(row[2], row[3], 32, 18) + '<span>' + label + '</span>' + UI.ICON.chevron(16) + '</button>';
      }).join('');
      shell('ready', '<div data-followup="' + step + '"><h1 class="debrief-q">' + UI.esc(fill(data.texts[def.ask] || '', { home: active.home.title })) + '</h1>' +
        homeCard(active.home, '') + '<div class="' + (def.grid ? 'debrief-grid' : 'debrief-reasons') + '">' + rows + '</div></div>');
      Array.prototype.forEach.call(ctx.el.querySelectorAll('[data-answer]'), function (button) {
        button.addEventListener('click', function () { answerStep(step, button.getAttribute('data-answer')); });
      });
    }
    function answerStep(step, value) {
      var def = STEPS[step], f = followupOf(current()), code = def.rows.filter(function (row) { return row[0] === value; })[0][1];
      PF.haptic.tap(); saving = true; App.refreshChrome();
      API.saveRenterFollowup(ctx.params.id, { home: active.home.key, kind: def.kind, code: code, seen: f.n, source: def.source }).then(function (result) {
        if (!alive) return; saving = false;
        var home = current().home;
        home.followup = result && result.home && result.home.followup || { step: null, n: f.n + 1 };
        mode = 'followup'; paintFollowup();
      }, function (error) {
        if (!alive) return; saving = false;
        if (error && error.status === 409) { load(); return; }
        failSave(error);
      });
    }
    function paintEnd() {
      shell('ready', '<div data-followup="end"><h1 class="debrief-q">' + UI.esc(t('debrief_thanks')) + '</h1>' + homeCard(active.home, '') + '</div>');
    }
    function failSave(error) { saving = false; if (!alive) return; if (error && error.status === 401) shell('session', center(t('debrief_session_expired_title'), t('debrief_session_expired_body'), false)); else shell('error', center(t('debrief_save_error_title'), t('debrief_save_error_body'), true)); }
    function paintSummary() {
      shell('ready', '<h1>' + UI.esc(t('debrief_done')) + '</h1><p>' + UI.esc(t('debrief_done_count', { n: allHomes().length })) + '</p><div class="debrief-summary">' + (data.summary || []).map(function (line) {
        return '<div class="debrief-summary__line" data-summary-line>' + UI.esc(line.text) + '</div>';
      }).join('') + '</div>');
    }
    function paint() {
      if (!data || !(data.viewings || []).length) { mode = 'empty'; shell('empty', center(t('debrief_empty'), t('debrief_empty_body'), false)); return; }
      var pending = mode === 'detail' || mode === 'missed' ? null : allHomes().filter(function (item) { var f = followupOf(item); return f && STEPS[f.step] && !skipped[item.home.key]; })[0];
      if (pending) { active = pending; mode = 'followup'; paintFollowup(); return; }
      if (data.done) { mode = 'summary'; paintSummary(); } else if (mode === 'detail') paintDetail(); else if (mode === 'followup') paintFollowup(); else if (mode === 'end') paintEnd(); else if (mode === 'missed') paintMissed(); else { mode = 'ask'; paintAsk(); }
    }
    function load() {
      mode = 'loading'; active = null; shell('loading', UI.debriefSkeleton());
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
      if (mode === 'detail' || mode === 'followup' || mode === 'end') return { main: { text: t(activeIsLast() ? 'debrief_finish' : 'debrief_next'), loading: saving, onClick: saveAndAdvance } };
      if (mode === 'summary') return { mainFirst: true,
        main: { text: t('debrief_more'), onClick: function () { App.go('/offers/' + ctx.params.id); } },
        secondary: { text: t('debrief_stop'), onClick: PF.close } };
      return {};
    }, destroy: function () { alive = false; } };
  });
})(window);
