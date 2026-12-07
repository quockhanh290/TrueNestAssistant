(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI;
  var TEXT_STORE = 'truenest-debrief-texts-';
  function savedTexts(requestId) { try { return JSON.parse(root.sessionStorage.getItem(TEXT_STORE + requestId) || '{}') || {}; } catch (_) { return {}; } }
  function rememberTexts(requestId, value) { try { root.sessionStorage.setItem(TEXT_STORE + requestId, JSON.stringify(value || {})); } catch (_) {} }
  function fill(value, slots) { var s = String(value || ''), h = slots && typeof slots.home === 'string' ? slots.home : ''; if (/^căn(\s|$)/i.test(h)) { slots = Object.assign({}, slots, { home: h }); s = s.replace(/Căn \{home\}/g, h.charAt(0).toUpperCase() + h.slice(1)).replace(/căn \{home\}/g, h.charAt(0).toLowerCase() + h.slice(1)); } return s.replace(/\{([^}]+)\}/g, function (_, key) { return slots && slots[key] != null ? String(slots[key]) : ''; }); }

  App.route('/debrief/:id', '', function (ctx) {
    var alive = true, data = null, texts = savedTexts(ctx.params.id), mode = 'loading', active = null, draft = null, saving = false, skipped = {};
    function t(key, slots) { return fill(data && data.texts && data.texts[key] || texts[key] || '', slots); }
    function shell(state, body) {
      ctx.el.innerHTML = '<main class="debrief-page" data-renter data-debrief-page data-debrief-state="' + state + '">' + body + '</main>';
      var retry = ctx.el.querySelector('[data-retry]');
      if (retry) retry.addEventListener('click', load);
      App.refreshChrome();
    }
    function center(title, copy, retry, icon) {
      return '<section class="debrief-center"><div><span class="debrief-state__ic" aria-hidden="true">' + UI.ICON[icon || 'alert'](28) + '</span><h1>' + UI.esc(title) + '</h1><p>' + UI.esc(copy) + '</p>' +
        (retry ? '<button type="button" class="btn btn--primary debrief-retry" data-retry>' + UI.esc(t('debrief_reply')) + '</button>' : '') + '</div></section>';
    }
    function skeleton() {
      return '<div class="debrief-skeleton debrief-skeleton--head" data-skeleton></div><div class="debrief-skeleton debrief-skeleton--card" data-skeleton></div>' +
        '<div class="debrief-skeleton debrief-skeleton--title" data-skeleton></div><div class="debrief-skeleton debrief-skeleton--row" data-skeleton></div>' +
        '<div class="debrief-skeleton debrief-skeleton--row" data-skeleton></div><div class="debrief-skeleton debrief-skeleton--row" data-skeleton></div>';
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
    function badge(icon, color, round, size) {
      return '<span class="debrief-ic debrief-ic--' + color + (round ? ' debrief-ic--round' : '') + '" aria-hidden="true">' + UI.ICON[icon](size || 20) + '</span>';
    }
    var VERDICT_LOOK = { liked: ['heart', 'green'], disliked: ['close', 'red'], may_close: ['check', 'teal'], not_viewed: ['clock', 'orange'] };
    function verdictChip(code) {
      var look = VERDICT_LOOK[code]; if (!look || !data.texts.verdicts[code]) return '';
      return '<span class="debrief-pill debrief-pill--' + look[1] + '">' + UI.ICON[look[0]](15) + UI.esc(data.texts.verdicts[code]) + '</span>';
    }
    function ctxRow(first) { return first ? '<div class="debrief-ctx" data-debrief-ctx>' + first + '</div>' : ''; }
    function topHtml(item) {
      var list = allHomes(), number = list.map(function (x) { return x.home.key; }).indexOf(item.home.key) + 1;
      return '<div class="debrief-head"><span class="debrief-count" data-debrief-count>' + UI.ICON.home(15) +
        UI.esc(t('debrief_count', { n: number, total: list.length })) + '</span><span class="debrief-meta">' +
        UI.esc(viewedAt(item.view)) + '</span></div>' + heroCard(item.home, item.view);
    }
    function answerChip(code, color, icon, label) {
      return label ? '<span class="debrief-pill debrief-pill--' + color + '">' + UI.ICON[icon](15) + UI.esc(label) + '</span>' : '';
    }
    function statusPill(home) {
      if (home.status !== 'available' && home.status !== 'rented') return '';
      var cls = home.status === 'available' ? 'open' : 'rented';
      return '<span class="debrief-status debrief-status--' + cls + '">' + UI.esc(t('debrief_status_' + home.status)) + '</span>';
    }
    function heroCard(home, view) {
      var thumb = home.thumb ? '<img src="' + UI.esc(home.thumb) + '" alt="">' : '<span class="debrief-thumb"></span>';
      var chips = (home.meta_text ? '<span class="debrief-pill">' + UI.esc(home.meta_text) + '</span>' : '') +
        (view && view.broker_name ? '<span class="debrief-pill">' + UI.ICON.user(15) + UI.esc(view.broker_name) + '</span>' : '');
      return '<article class="debrief-hero" data-debrief-hero><div class="debrief-hero__img">' + thumb + '</div>' + statusPill(home) +
        '<div class="debrief-hero__price">' + UI.esc(home.price_text) + '</div><div class="debrief-hero__body"><strong>' +
        UI.esc(home.title) + '</strong>' + (chips ? '<div class="debrief-chips debrief-chips--hero">' + chips + '</div>' : '') + '</div></article>';
    }
    function atText(ts) {
      if (data && data.lang === 'en') return UI.enStamp(ts);
      return new Date(Number(ts) * 1000).toLocaleString('en-GB', { timeZone: 'Asia/Ho_Chi_Minh', hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit', hourCycle: 'h23' });
    }
    function viewedAt(view) {
      var at = atText(view.slot_at);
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
        return '<button type="button" class="debrief-choice" data-verdict="' + code + '">' + badge(look[0], look[1], true, 20) +
          '<span class="debrief-choice__t">' + UI.esc(labels[code]) + '</span></button>';
      }).join('');
      var at = atText(active.view.slot_at);
      shell('ready', topHtml(active) +
        '<section data-q="main"><h1 class="debrief-q">' + UI.esc(t('debrief_ask_short')) + '</h1>' +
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
    /* B3: a secondary text button that deletes the saved note of one home (never in the bottom bar). The server does the work. */
    function noteClearBtn(home) {
      return home && home.note ? '<button type="button" class="debrief-note-clear" data-note-clear="' + UI.esc(home.key) + '">' + UI.esc(t('debrief_note_clear')) + '</button>' : '';
    }
    function bindNoteClear() {
      Array.prototype.forEach.call(ctx.el.querySelectorAll('[data-note-clear]'), function (button) {
        button.addEventListener('click', function () {
          if (saving) return;
          var key = button.getAttribute('data-note-clear'); PF.haptic.tap();
          PF.confirm(t('debrief_note_clear_ask'), function (ok) {
            if (!ok || !alive || saving) return;
            saving = true; App.refreshChrome();
            API.clearRenterDebriefNote(ctx.params.id, { home: key }).then(function (result) {
              if (!alive) return; data = result; saving = false;
              if (draft && draft.home === key) draft.note = '';
              if (active && active.home.key === key) active = current() || active;
              PF.haptic.success(); UI.toast(t('debrief_note_cleared')); App.refreshChrome(); paint();
            }, failSave);
          });
        });
      });
    }
    function paintDetail() {
      var labels = data.texts.tags, groups = data.texts.tag_groups || { good: Object.keys(labels), bad: [] };
      var look = VERDICT_LOOK[draft.verdict] || VERDICT_LOOK.liked;
      shell('ready', topHtml(active) + '<div class="debrief-recorded" data-debrief-recorded>' + badge(look[0], look[1], true, 20) + '<span>' +
        UI.esc(t('debrief_optional', { verdict: data.texts.verdicts[draft.verdict] })) + '</span></div>' +
        tagGroup('good', groups.good, labels) + tagGroup('bad', groups.bad, labels) + '<textarea class="debrief-note" data-note maxlength="500" placeholder="' +
        UI.esc(t('debrief_note')) + '">' + UI.esc(draft.note || '') + '</textarea>' + noteClearBtn(active.home) + '<p class="debrief-hint">' + UI.esc(t('debrief_hint_autoclose')) + '</p>');
      bindNoteClear();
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
      shell('ready', topHtml(active) + '<h1 class="debrief-q">' + UI.esc(t('debrief_why')) + '</h1>' + '<div class="debrief-reasons">' + buttons + '</div>');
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
    var answered = {};
    function followupOf(item) { return item && item.home && item.home.followup || null; }
    function stepOf() { var f = followupOf(current()); return f && STEPS[f.step] ? f.step : null; }
    function paintFollowup() {
      var step = stepOf(); if (!step) { mode = 'end'; paintEnd(); return; }
      var def = STEPS[step], rows = def.rows.map(function (row) {
        var label = UI.esc(data.texts[row[4]] || '');
        if (def.grid) return '<button type="button" class="debrief-choice" data-answer="' + row[0] + '">' + badge(row[2], row[3], true, 20) + '<span class="debrief-choice__t">' + label + '</span></button>';
        return '<button type="button" class="debrief-reason debrief-reason--tile" data-answer="' + row[0] + '">' + badge(row[2], row[3], false, 18) + '<span>' + label + '</span>' + UI.ICON.chevron(16) + '</button>';
      }).join('');
      var key = active.home.key, trail = answered[key] || {};
      var before = step === 't3' ? (trail.t2 || trail.t1) : step === 't2' ? trail.t1 : null;
      var first = before ? answerChip('', before[0], before[1], before[2]) : verdictChip(active.home.verdict || draft && draft.verdict);
      var mark = '', head = UI.esc(fill(/^căn(\s|$)/i.test(String(active.home.title)) ? String(data.texts[def.ask] || '').replace(/[Cc]ăn \{home\}/g, '{home}') : data.texts[def.ask] || '', { home: mark })).replace(mark, '<span class="debrief-q__home">' + UI.esc(active.home.title) + '</span>');
      shell('ready', topHtml(active) + '<div data-followup="' + step + '"><h1 class="debrief-q">' + head + '</h1>' +
        ctxRow(first) + '<div class="' + (def.grid ? 'debrief-grid' : 'debrief-reasons') + '">' + rows + '</div></div>');
      Array.prototype.forEach.call(ctx.el.querySelectorAll('[data-answer]'), function (button) {
        button.addEventListener('click', function () { answerStep(step, button.getAttribute('data-answer')); });
      });
    }
    function answerStep(step, value) {
      var def = STEPS[step], f = followupOf(current()), code = def.rows.filter(function (row) { return row[0] === value; })[0][1];
      var picked = def.rows.filter(function (row) { return row[0] === value; })[0];
      (answered[active.home.key] = answered[active.home.key] || {})[step] = [picked[3], picked[2], data.texts[picked[4]] || ''];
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
      shell('ready', topHtml(active) + '<div data-followup="end"><h1 class="debrief-q">' + UI.esc(t('debrief_thanks')) + '</h1>' + ctxRow(verdictChip(active.home.verdict || draft && draft.verdict)) + '</div>');
    }
    function failSave(error) { saving = false; if (!alive) return; if (error && error.status === 401) shell('session', center(t('debrief_session_expired_title'), t('debrief_session_expired_body'), false, 'clock')); else shell('error', center(t('debrief_save_error_title'), t('debrief_save_error_body'), true)); }
    function paintSummary() {
      var byKey = {}; allHomes().forEach(function (item) { byKey[item.home.key] = item.home; });
      var rowsHtml = (data.summary || []).map(function (line) {
        var home = byKey[line.key] || {}, bad = (data.texts.tag_groups || {}).bad || [], labels = data.texts.tags || {};
        var code = line.verdict === 'not_viewed' ? null : (home.tags || []).filter(function (c) { return bad.indexOf(c) >= 0; })[0] || (home.tags || [])[0];
        var detail = line.verdict === 'not_viewed' ? (data.texts.reasons || {})[home.reason] : code && labels[code];
        var thumb = home.thumb ? '<img src="' + UI.esc(home.thumb) + '" alt="">' : '<span class="debrief-thumb"></span>';
        return '<div class="debrief-srow" data-summary-line><span class="debrief-srow__img">' + thumb + '</span><span class="debrief-srow__body"><strong>' +
          UI.esc(home.title || line.text) + '</strong><span class="debrief-meta">' + UI.esc(detail || '') + '</span>' + (home.note ? '<span class="debrief-srow__note">' + UI.esc(t('debrief_note_current', { note: home.note })) + '</span>' + noteClearBtn(home) : '') + '</span><span class="debrief-srow__side"><span class="debrief-srow__price">' +
          UI.esc(home.price_text || '') + '</span>' + verdictChip(line.verdict) + '</span></div>';
      }).join('');
      shell('ready', '<div class="debrief-pagehead"><h1>' + UI.esc(t('debrief_done')) + '</h1><p>' + UI.esc(t('debrief_done_count', { n: allHomes().length })) + '</p></div><div class="debrief-summary">' + rowsHtml + '</div>' + reviewCard());
      bindReview(); bindNoteClear();
    }
    /* B8: rate the broker of a viewing (internal only), a card under the summary. Rules and the one-answer lock are server side (broker_review). */
    var reviewDraft = null, reviewGone = {}, REVIEW_CODES = ['on_time', 'as_described', 'helpful', 'no_pressure', 'late', 'not_as_described', 'pushy_deposit', 'extra_fees'];
    function reviewList() { return (data && data.review_due || []).filter(function (item) { return !reviewGone[item.viewing]; }); }
    function reviewCard() {
      var item = reviewList()[0]; if (!item) return '';
      if (!reviewDraft || reviewDraft.viewing !== item.viewing) reviewDraft = { viewing: item.viewing, stars: null, tags: [] };
      var at = atText(item.slot_at);
      var stars = [1, 2, 3, 4, 5].map(function (n) {
        return '<button type="button" class="debrief-chip' + (reviewDraft.stars === n ? ' is-on' : '') + '" data-star="' + n + '" aria-label="' + n + '★">' + n + '★</button>';
      }).join('');
      var chips = REVIEW_CODES.map(function (code) {
        return '<button type="button" class="debrief-chip' + (reviewDraft.tags.indexOf(code) >= 0 ? ' is-on' : '') + '" data-rtag="' + code + '">' + UI.esc(t('review_tag_' + code)) + '</button>';
      }).join('');
      return '<section class="debrief-group" data-review-step><h2>' + UI.esc(t('review_ask', { broker: item.broker_name, at: at })) + '</h2>' +
        '<div class="debrief-chips" data-review-stars>' + stars + '</div><p class="debrief-hint">' + UI.esc(t('review_optional')) + '</p>' +
        '<div class="debrief-chips" data-review-chips>' + chips + '</div>' +
        '</section>';   /* RENTERFIX4: send / skip are the drawn bottom buttons (buttons() below), not buttons in the card */
    }
    function bindReview() {
      var q = function (sel) { return Array.prototype.slice.call(ctx.el.querySelectorAll(sel)); };
      q('[data-star]').forEach(function (button) {
        button.addEventListener('click', function () {
          reviewDraft.stars = Number(button.getAttribute('data-star')); PF.haptic.select();
          q('[data-star]').forEach(function (other) { other.classList.toggle('is-on', other === button); });
          App.refreshChrome();
        });
      });
      q('[data-rtag]').forEach(function (button) {
        button.addEventListener('click', function () {
          var code = button.getAttribute('data-rtag'), at2 = reviewDraft.tags.indexOf(code);
          if (at2 >= 0) reviewDraft.tags.splice(at2, 1); else reviewDraft.tags.push(code);
          PF.haptic.select(); button.classList.toggle('is-on', at2 < 0);
        });
      });
    }
    function sendReview(skip) {
      if (!reviewDraft || saving || (!skip && !reviewDraft.stars)) { PF.haptic.error(); return; }
      var viewing = reviewDraft.viewing;
      saving = true;
      API.saveRenterReview(ctx.params.id, { viewing: viewing, stars: skip ? null : reviewDraft.stars, tags: skip ? [] : reviewDraft.tags }).then(function () {
        if (!alive) return; reviewGone[viewing] = true; saving = false; reviewDraft = null; if (!skip) UI.toast(t('review_thanks')); paintSummary();
      }, function (error) {
        if (!alive) return;
        if (error && error.status === 409) { reviewGone[viewing] = true; saving = false; reviewDraft = null; paintSummary(); return; }   /* already rated or expired: nothing to ask */
        failSave(error);
      });
    }
    function paint() {
      if (!data || !(data.viewings || []).length) { mode = 'empty'; shell('empty', center(t('debrief_empty'), t('debrief_empty_body'), false, 'eye')); return; }
      var pending = mode === 'detail' || mode === 'missed' ? null : allHomes().filter(function (item) { var f = followupOf(item); return f && STEPS[f.step] && !skipped[item.home.key]; })[0];
      if (pending) { active = pending; mode = 'followup'; paintFollowup(); return; }
      if (data.done) { mode = 'summary'; paintSummary(); } else if (mode === 'detail') paintDetail(); else if (mode === 'followup') paintFollowup(); else if (mode === 'end') paintEnd(); else if (mode === 'missed') paintMissed(); else { mode = 'ask'; paintAsk(); }
    }
    function load() {
      mode = 'loading'; active = null; shell('loading', skeleton());
      API.renterDebrief(ctx.params.id).then(function (result) { if (alive) { data = result; ctx.setTitle(t('debrief_door')); paint(); } }, function (error) {
        if (!alive) return;
        if (error && error.status === 401) shell('session', center(t('debrief_session_expired_title'), t('debrief_session_expired_body'), false, 'clock'));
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
      if (mode === 'summary' && reviewList().length) return {
        main: { text: t('review_send'), disabled: !(reviewDraft && reviewDraft.stars), loading: saving, onClick: function () { sendReview(false); } },
        secondary: { text: t('review_skip'), onClick: function () { sendReview(true); } } };
      if (mode === 'summary') return { mainFirst: true,
        main: { text: t('debrief_more'), onClick: function () { App.go('/offers/' + ctx.params.id); } },
        secondary: { text: t('debrief_stop'), onClick: PF.close } };
      return {};
    }, destroy: function () { alive = false; } };
  });
})(window);
