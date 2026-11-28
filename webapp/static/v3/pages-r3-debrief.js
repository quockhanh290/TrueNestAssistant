/* TrueNest v3 - KHACH THUE: Hoi sau buoi xem (/debrief/:id), Can da ung (/kept/:id), Lich su (/history/:id),
 * Can cua ban (/deal/:id/:home); mau 28/11 man 11, 12, 14, 15. Logic + API + data-* giu nguyen v2 (pages-debrief.js,
 * pages-kept.js, pages-me.js /history, pages-dealcheck.js); chi doi khung ve. */
(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI, R = root.TrueNestR3;
  var esc = R.esc, ic = R.ic, fill = R.fill;
  var TEXT_STORE = 'truenest-debrief-texts-';
  var ZONE = 'Asia/Ho_Chi_Minh';

  function savedTexts(id) { try { return JSON.parse(root.sessionStorage.getItem(TEXT_STORE + id) || '{}') || {}; } catch (_) { return {}; } }
  function rememberTexts(id, value) { try { root.sessionStorage.setItem(TEXT_STORE + id, JSON.stringify(value || {})); } catch (_) {} }
  function openBot() { return (API.fallbackTexts && (API.fallbackTexts() || {}).hub_open_bot) || ''; }
  function day(ts, lang) {
    if (!ts) return '';
    return lang === 'en' ? UI.enDay(ts, true) : new Intl.DateTimeFormat(lang || 'en', { timeZone: ZONE, day: '2-digit', month: '2-digit', year: 'numeric' }).format(new Date(ts * 1000));
  }
  function photo(thumb, cls) {
    return '<span class="' + cls + '">' + (thumb ? '<img src="' + esc(thumb) + '" alt="">' : '<span class="r3-nophoto" data-photo-empty>' + ic('home', '', 20) + '</span>') + '</span>';
  }
  /* The can nho (mau 11/15): anh + ten + mo ta + gia, tuy chon dong mono. */
  function homeCard(home, attrs, mono, side) {
    return '<article class="r3-card r3-hc r3-mt12" ' + attrs + '>' + photo(home.thumb, 'r3-hc__ph') + '<span class="r3-req__b"><span class="r3-req__t">' + esc(home.title) + '</span>' +
      (home.meta_text ? '<span class="r3-req__s">' + esc(home.meta_text) + '</span>' : '') +
      '<span class="r3-lr__pr r3-mt4">' + esc(home.price_text || '') + '</span>' + (mono ? '<span class="r3-mono">' + esc(mono) + '</span>' : '') + '</span>' +
      (side || '') + '</article>';
  }

  /* ---------- 11 Hoi sau buoi xem ---------- */
  var VERDICT = { liked: ['heart', 'ok'], disliked: ['close', 'no'], may_close: ['check', 'deal'], not_viewed: ['clock', 'miss'] };

  App.route('/debrief/:id', '', function (ctx) {
    var alive = true, data = null, texts = savedTexts(ctx.params.id), mode = 'loading', active = null, draft = null, saving = false, skipped = {};
    function t(key, slots) { return fill(data && data.texts && data.texts[key] || texts[key] || '', slots); }
    function shell(state, body) {
      ctx.el.innerHTML = R.page('data-debrief-page data-debrief-state="' + state + '"', body, t('debrief_door'));
      R.bindState(ctx.el, load);
      App.refreshChrome();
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
    function activeIsLast() { return !!(active && active.home.last); }
    function atText(ts) {
      if (data && data.lang === 'en') return UI.enStamp(ts);
      return new Date(Number(ts) * 1000).toLocaleString('en-GB', { timeZone: ZONE, hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit', hourCycle: 'h23' });
    }
    function verdictTag(code) {
      var look = VERDICT[code]; if (!look || !data.texts.verdicts || !data.texts.verdicts[code]) return '';
      return '<span class="r3-st r3-st--v-' + look[1] + '">' + esc(data.texts.verdicts[code]) + '</span>';
    }
    function badge(icon, kind) { return '<span class="r3-an__i r3-an__i--' + kind + '">' + ic(icon, '', 20) + '</span>'; }
    /* Dau man: vach tien do + dong mono "CAN n/N · DA XEM ... · MOI GIOI" + the can. */
    function topHtml(item) {
      var list = allHomes(), number = list.map(function (x) { return x.home.key; }).indexOf(item.home.key) + 1;
      var bars = list.map(function (x, i) { return '<i' + (i < number ? ' class="r3-on"' : '') + '></i>'; }).join('');
      var status = item.home.status === 'available' || item.home.status === 'rented' ?
        '<span class="r3-st r3-st--' + (item.home.status === 'available' ? 'open' : 'rented') + '">' + esc(t('debrief_status_' + item.home.status)) + '</span>' : '';
      return '<div class="r3-prog" aria-hidden="true">' + bars + '</div>' +
        '<div class="r3-mono r3-dbhead"><span data-debrief-count>' + esc(t('debrief_count', { n: number, total: list.length })) + '</span> · ' +
        esc(t('debrief_viewed_at', { at: atText(item.view.slot_at), broker: item.view.broker_name })) + '</div>' +
        homeCard(item.home, 'data-debrief-hero', '', status);
    }
    function ctxRow(first) { return first ? '<div class="r3-dbctx" data-debrief-ctx>' + first + '</div>' : ''; }
    function paintAsk() {
      active = current();
      if (!active) { paint(); return; }
      var list = allHomes(), labels = data.texts.verdicts;
      var done = list.filter(function (item) { return item.home.verdict && item.home.key !== active.home.key; });
      var rest = list.filter(function (item) { return !item.home.verdict && item.home.key !== active.home.key; });
      var buttons = ['liked', 'disliked', 'may_close', 'not_viewed'].map(function (code) {
        return '<button type="button" class="r3-an" data-verdict="' + code + '">' + badge(VERDICT[code][0], VERDICT[code][1]) + '<span>' + esc(labels[code]) + '</span></button>';
      }).join('');
      shell('ready', topHtml(active) +
        '<section data-q="main"><h2 class="r3-q">' + esc(t('debrief_ask_short')) + '</h2><div class="r3-ans">' + buttons + '</div></section>' +
        '<p class="r3-note">' + ic('lock', '', 16) + '<span>' + esc(t('debrief_hint_one_tap')) + '</span></p>' +
        (rest.length ? R.sech(t('debrief_next').replace(/\s*[›>]+\s*$/, '')) + '<div class="r3-grp">' + rest.map(function (item) {
          return '<div class="r3-lr">' + photo(item.home.thumb, 'r3-lr__ph r3-lr__ph--s') + '<span class="r3-lr__b"><span class="r3-lr__l1">' + esc(item.home.title) +
            '</span><span class="r3-lr__l3">' + esc(item.home.price_text) + '</span></span></div>';
        }).join('') + '</div>' : '') +
        (done.length ? R.sech(t('debrief_done')) + '<div class="r3-grp">' + done.map(function (item) {
          return '<div class="r3-lr">' + photo(item.home.thumb, 'r3-lr__ph r3-lr__ph--s') + '<span class="r3-lr__b"><span class="r3-lr__l1">' + esc(item.home.title) +
            '</span><span class="r3-lr__l3">' + esc(item.home.price_text) + '</span></span><span class="r3-lr__side">' + verdictTag(item.home.verdict) + '</span></div>';
        }).join('') + '</div>' : ''));
      ctx.el.querySelectorAll('[data-verdict]').forEach(function (button) {
        button.addEventListener('click', function () { choose(button.getAttribute('data-verdict')); });
      });
    }
    function choose(verdict) {
      PF.haptic.select();
      draft = { home: active.home.key, verdict: verdict, tags: [], reason: null, note: active.home.note || '' };
      if (verdict === 'not_viewed') { mode = 'missed'; paintMissed(); return; }
      saving = true; App.refreshChrome();
      API.saveRenterDebrief(ctx.params.id, draft).then(function (result) {
        if (!alive) return; data = result; active = current() || active; saving = false;
        if (stepOf()) { mode = 'followup'; paintFollowup(); } else { mode = 'detail'; paintDetail(); }
      }, failSave);
    }
    function tagGroup(group, codes, labels) {
      return '<section data-tag-group="' + group + '">' + R.sech(t(group === 'good' ? 'debrief_group_good' : 'debrief_group_bad')) + '<div class="r3-chips">' + codes.map(function (code) {
        return '<button type="button" class="r3-chip' + (draft.tags.indexOf(code) >= 0 ? ' r3-chip--on' : '') + '" data-tag="' + code + '">' + esc(labels[code]) + '</button>';
      }).join('') + '</div></section>';
    }
    function noteClearBtn(home) {
      return home && home.note ? '<button type="button" class="r3-link r3-danger r3-mt8" data-note-clear="' + esc(home.key) + '">' + esc(t('debrief_note_clear')) + '</button>' : '';
    }
    function bindNoteClear() {
      ctx.el.querySelectorAll('[data-note-clear]').forEach(function (button) {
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
      var look = VERDICT[draft.verdict] || VERDICT.liked;
      shell('ready', topHtml(active) + '<div class="r3-card r3-mt12 r3-dbrec" data-debrief-recorded data-q="main">' + badge(look[0], look[1]) + '<span>' +
        esc(t('debrief_optional', { verdict: data.texts.verdicts[draft.verdict] })) + '</span></div>' +
        tagGroup('good', groups.good, labels) + tagGroup('bad', groups.bad, labels) +
        '<textarea class="r3-textarea r3-mt12" data-note maxlength="500" placeholder="' + esc(t('debrief_note')) + '">' + esc(draft.note || '') + '</textarea>' +
        noteClearBtn(active.home) + '<p class="r3-note">' + esc(t('debrief_hint_autoclose')) + '</p>');
      bindNoteClear();
      ctx.el.querySelectorAll('[data-tag]').forEach(function (button) {
        button.addEventListener('click', function () {
          var code = button.getAttribute('data-tag'), at = draft.tags.indexOf(code);
          if (at >= 0) draft.tags.splice(at, 1); else draft.tags.push(code);
          PF.haptic.select(); button.classList.toggle('r3-chip--on', at < 0);
        });
      });
    }
    function paintMissed() {
      var reasons = data.texts.reasons;
      shell('ready', topHtml(active) + '<section data-q="main"><h2 class="r3-q">' + esc(t('debrief_why')) + '</h2><div class="r3-grp">' + Object.keys(reasons).map(function (code) {
        return R.navRow({ title: reasons[code], button: true, attrs: 'data-reason="' + esc(code) + '"' }).replace('</span></button>', '</span>' + R.chev() + '</button>');
      }).join('') + '</div></section>');
      ctx.el.querySelectorAll('[data-reason]').forEach(function (button) {
        button.addEventListener('click', function () { draft.reason = button.getAttribute('data-reason'); saveAndAdvance(); });
      });
    }
    function saveAndAdvance() {
      if (!draft) {   /* mo thang vao buoc T1/T2/T3 (tai lai, link bot): khong co gi de luu, sang can ke */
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
    /* S9b T1/T2/T3: buoc va luat do may chu tra (home.followup); trang chi ve. */
    var STEPS = {
      t1: { ask: 'followup_progress_ask', kind: 'progress', source: 't1', rows: [['deposited', 'd', 'check', 'ok', 'answer_deposited_signed'], ['negotiating', 'n', 'messageCircle', 'miss', 'followup_negotiating'], ['thinking', 't', 'clock', 'deal', 'followup_thinking']] },
      t2: { ask: 'followup_movein_ask', kind: 'move_in', source: 't2', grid: true, rows: [['this_week', 'w', 'calendar', 'deal', 'followup_movein_this_week'], ['next_week', 'x', 'calendar', 'deal', 'followup_movein_next_week'], ['this_month', 'm', 'calendar', 'deal', 'followup_movein_this_month'], ['unsure', 'u', 'clock', 'miss', 'followup_movein_unsure']] },
      t3: { ask: 'followup_close_ask', kind: 'close', source: 't3', rows: [['yes', 'y', 'check', 'ok', 'followup_close_yes'], ['no', 'n', 'clock', 'miss', 'followup_close_no']] }
    };
    var answered = {};
    function followupOf(item) { return item && item.home && item.home.followup || null; }
    function stepOf() { var f = followupOf(current()); return f && STEPS[f.step] ? f.step : null; }
    function paintFollowup() {
      var step = stepOf(); if (!step) { mode = 'end'; paintEnd(); return; }
      var def = STEPS[step], rows = def.rows.map(function (row) {
        var label = esc(data.texts[row[4]] || '');
        if (def.grid) return '<button type="button" class="r3-an" data-answer="' + row[0] + '">' + badge(row[2], row[3]) + '<span>' + label + '</span></button>';
        return '<button type="button" class="r3-row" data-answer="' + row[0] + '">' + badge(row[2], row[3]) + '<span class="r3-row__b"><span class="r3-row__t">' + label + '</span></span>' + R.chev() + '</button>';
      }).join('');
      var key = active.home.key, trail = answered[key] || {};
      var before = step === 't3' ? (trail.t2 || trail.t1) : step === 't2' ? trail.t1 : null;
      var first = before ? '<span class="r3-st r3-st--v-' + before[0] + '">' + esc(before[2]) + '</span>' : verdictTag(active.home.verdict || draft && draft.verdict);
      shell('ready', topHtml(active) + '<section data-followup="' + step + '" data-q="main"><h2 class="r3-q">' + esc(fill(data.texts[def.ask] || '', { home: active.home.title })) + '</h2>' +
        ctxRow(first) + '<div class="' + (def.grid ? 'r3-ans' : 'r3-grp') + '">' + rows + '</div></section>');
      ctx.el.querySelectorAll('[data-answer]').forEach(function (button) {
        button.addEventListener('click', function () { answerStep(step, button.getAttribute('data-answer')); });
      });
    }
    function answerStep(step, value) {
      var def = STEPS[step], f = followupOf(current()), picked = def.rows.filter(function (row) { return row[0] === value; })[0];
      (answered[active.home.key] = answered[active.home.key] || {})[step] = [picked[3], picked[2], data.texts[picked[4]] || ''];
      PF.haptic.tap(); saving = true; App.refreshChrome();
      API.saveRenterFollowup(ctx.params.id, { home: active.home.key, kind: def.kind, code: picked[1], seen: f.n, source: def.source }).then(function (result) {
        if (!alive) return; saving = false;
        current().home.followup = result && result.home && result.home.followup || { step: null, n: f.n + 1 };
        mode = 'followup'; paintFollowup();
      }, function (error) {
        if (!alive) return; saving = false;
        if (error && error.status === 409) { load(); return; }
        failSave(error);
      });
    }
    function paintEnd() {
      shell('ready', topHtml(active) + '<section data-followup="end" data-q="main"><h2 class="r3-q">' + esc(t('debrief_thanks')) + '</h2>' +
        ctxRow(verdictTag(active.home.verdict || draft && draft.verdict)) + '</section>');
    }
    function failSave(error) {
      saving = false; if (!alive) return;
      if (error && error.status === 401) shell('session', R.state('expired', { title: t('debrief_session_expired_title'), body: t('debrief_session_expired_body'), action: openBot(), actionKind: 'open' }));
      else shell('error', R.state('error', { title: t('debrief_save_error_title'), body: t('debrief_save_error_body'), action: t('debrief_reply'), actionKind: 'retry' }));
    }
    function paintSummary() {
      var byKey = {}; allHomes().forEach(function (item) { byKey[item.home.key] = item.home; });
      var rowsHtml = (data.summary || []).map(function (line) {
        var home = byKey[line.key] || {}, bad = (data.texts.tag_groups || {}).bad || [], labels = data.texts.tags || {};
        var code = line.verdict === 'not_viewed' ? null : (home.tags || []).filter(function (c) { return bad.indexOf(c) >= 0; })[0] || (home.tags || [])[0];
        var detail = line.verdict === 'not_viewed' ? (data.texts.reasons || {})[home.reason] : code && labels[code];
        return '<div class="r3-lr" data-summary-line>' + photo(home.thumb, 'r3-lr__ph r3-lr__ph--s') + '<span class="r3-lr__b"><span class="r3-lr__l1">' + esc(home.title || line.text) + '</span>' +
          '<span class="r3-lr__l3">' + esc(detail || '') + '</span>' + (home.note ? '<span class="r3-lr__l3">' + esc(t('debrief_note_current', { note: home.note })) + '</span>' + noteClearBtn(home) : '') + '</span>' +
          '<span class="r3-lr__side"><span class="r3-lr__pr r3-lr__pr--s">' + esc(home.price_text || '') + '</span>' + verdictTag(line.verdict) + '</span></div>';
      }).join('');
      shell('ready', '<div class="r3-card r3-mt8" data-q="main"><div class="r3-req__t">' + esc(t('debrief_done')) + '</div><div class="r3-req__s">' + esc(t('debrief_done_count', { n: allHomes().length })) + '</div></div>' +
        '<div class="r3-grp r3-mt12">' + rowsHtml + '</div>' + reviewCard());
      bindReview(); bindNoteClear();
    }
    /* B8: cham moi gioi cua mot buoi xem (chi noi bo); Gui / Bo qua la nut day. */
    var reviewDraft = null, reviewGone = {}, REVIEW_CODES = ['on_time', 'as_described', 'helpful', 'no_pressure', 'late', 'not_as_described', 'pushy_deposit', 'extra_fees'];
    function reviewList() { return (data && data.review_due || []).filter(function (item) { return !reviewGone[item.viewing]; }); }
    function reviewCard() {
      var item = reviewList()[0]; if (!item) return '';
      if (!reviewDraft || reviewDraft.viewing !== item.viewing) reviewDraft = { viewing: item.viewing, stars: null, tags: [] };
      return '<section data-review-step>' + R.sech(t('review_ask', { broker: item.broker_name, at: atText(item.slot_at) })) +
        '<div class="r3-chips" data-review-stars>' + [1, 2, 3, 4, 5].map(function (n) {
          return '<button type="button" class="r3-chip' + (reviewDraft.stars === n ? ' r3-chip--on' : '') + '" data-star="' + n + '" aria-label="' + n + '★">' + n + '★</button>';
        }).join('') + '</div><p class="r3-note">' + esc(t('review_optional')) + '</p><div class="r3-chips r3-mt8" data-review-chips>' + REVIEW_CODES.map(function (code) {
          return '<button type="button" class="r3-chip' + (reviewDraft.tags.indexOf(code) >= 0 ? ' r3-chip--on' : '') + '" data-rtag="' + code + '">' + esc(t('review_tag_' + code)) + '</button>';
        }).join('') + '</div></section>';
    }
    function bindReview() {
      var stars = ctx.el.querySelectorAll('[data-star]');
      stars.forEach(function (button) {
        button.addEventListener('click', function () {
          reviewDraft.stars = Number(button.getAttribute('data-star')); PF.haptic.select();
          stars.forEach(function (other) { other.classList.toggle('r3-chip--on', other === button); });
          App.refreshChrome();
        });
      });
      ctx.el.querySelectorAll('[data-rtag]').forEach(function (button) {
        button.addEventListener('click', function () {
          var code = button.getAttribute('data-rtag'), at = reviewDraft.tags.indexOf(code);
          if (at >= 0) reviewDraft.tags.splice(at, 1); else reviewDraft.tags.push(code);
          PF.haptic.select(); button.classList.toggle('r3-chip--on', at < 0);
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
        if (error && error.status === 409) { reviewGone[viewing] = true; saving = false; reviewDraft = null; paintSummary(); return; }
        failSave(error);
      });
    }
    function paint() {
      if (!data || !(data.viewings || []).length) { mode = 'empty'; shell('empty', R.state('empty', { title: t('debrief_empty'), body: t('debrief_empty_body') })); return; }
      var pending = mode === 'detail' || mode === 'missed' ? null : allHomes().filter(function (item) { var f = followupOf(item); return f && STEPS[f.step] && !skipped[item.home.key]; })[0];
      if (pending) { active = pending; mode = 'followup'; paintFollowup(); return; }
      if (data.done) { mode = 'summary'; paintSummary(); } else if (mode === 'detail') paintDetail(); else if (mode === 'followup') paintFollowup();
      else if (mode === 'end') paintEnd(); else if (mode === 'missed') paintMissed(); else { mode = 'ask'; paintAsk(); }
    }
    function load() {
      mode = 'loading'; active = null; shell('loading', R.state('loading'));
      API.renterDebrief(ctx.params.id).then(function (result) { if (alive) { data = result; paint(); } }, function (error) {
        if (!alive) return;
        if (error && error.status === 401) shell('session', R.state('expired', { title: t('debrief_session_expired_title'), body: t('debrief_session_expired_body'), action: openBot(), actionKind: 'open' }));
        else shell('error', R.state('error', { title: t('debrief_load_error_title'), body: t('debrief_load_error_body'), action: t('debrief_reply'), actionKind: 'retry' }));
      });
    }
    function loadTexts(lang) {
      API.renterDebriefTexts(lang).then(function (result) {
        if (!alive) return;
        texts = result && result.texts || texts; rememberTexts(ctx.params.id, texts); load();
      }, load);
    }
    shell('loading', R.state('loading'));
    API.renterRequest(ctx.params.id).then(function (request) { if (alive) loadTexts(request && request.lang); },
      function () { if (alive) { if (Object.keys(texts).length) load(); else loadTexts(); } });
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

  /* ---------- 12 Can da ung ---------- */
  App.route('/kept/:id', '', function (ctx) {
    var alive = true, texts = {}, saving = false, askOpen = false;
    function t(key) { return String(texts[key] || ''); }
    function shell(state, body) {
      askOpen = false;
      ctx.el.innerHTML = R.page('data-kept-page data-kept-state="' + state + '"', body, t('keep_title'));
      R.bindState(ctx.el, load);
      App.refreshChrome();
    }
    function home(item) {
      return '<div class="r3-lr" data-kept-home' + (item.gone ? ' data-kept-gone' : '') + '>' + photo(item.thumb, 'r3-lr__ph r3-lr__ph--m') +
        '<span class="r3-lr__b"><span class="r3-lr__l1">' + esc(item.title) + '</span><span class="r3-lr__l3">' + esc(item.area_label || '') + '</span></span>' +
        '<span class="r3-lr__side"><span class="r3-lr__pr r3-lr__pr--s" data-price>' + esc(item.price_text) + '</span>' +
        (item.gone ? '<span class="r3-st r3-st--rented">' + esc(t('keep_gone')) + '</span>' : '') + '</span></div>';
    }
    function paint(body) {
      texts = body.texts || texts;
      if (!body.homes || !body.homes.length) { shell('empty', R.state('empty', { title: t('keep_empty'), body: t('keep_empty_body') })); return; }
      var date = day(body.until, body.lang);
      shell('ready', '<div class="r3-card r3-mt8" data-q="main"><div class="r3-req__t">' + esc(t('keep_title')) + '</div>' +
        (body.choice == null ? '<div class="r3-req__s r3-mt8">' + esc(t('keep_ask')) + '</div>' : '') + '</div>' +
        R.sech(body.homes.length + ' ' + t('keep_title').charAt(0).toLowerCase() + t('keep_title').slice(1), date ? fill(t('keep_until'), { date: date }) : '').replace('<small>', '<small data-keep-until>') +
        '<div class="r3-grp">' + body.homes.map(home).join('') + '</div>');
      askOpen = body.choice == null; App.refreshChrome();
    }
    function choose(choice) {
      if (saving) return; saving = true; PF.haptic.tap(); App.refreshChrome();
      API.saveRenterKept(ctx.params.id, choice).then(function () { saving = false; PF.haptic.success(); if (alive) load(); }, function (error) {
        saving = false; PF.haptic.error();
        if (!alive) return;
        if (error.status === 401) { shell('session', expired()); return; }
        App.refreshChrome(); UI.toast(t('schedule_error_send') || UI.errorText(error));
      });
    }
    function expired() { return R.state('expired', { title: t('contacts_session_title'), body: t('contacts_session_body'), action: openBot(), actionKind: 'open' }); }
    function load() {
      shell('loading', R.state('loading'));
      API.renterKept(ctx.params.id).then(function (body) { if (alive) paint(body); }, function (error) {
        if (!alive) return;
        if (error.status === 401) shell('session', expired());
        else shell('error', R.state('error', { title: t('contacts_error_title'), body: t('keep_error_body'), action: t('schedule_retry'), actionKind: 'retry' }));
      });
    }
    API.renterScheduleTexts().then(function (result) { texts = result.texts || {}; load(); }, load);
    return { buttons: function () {
      if (!askOpen) return {};
      return { main: { text: t('keep_yes'), loading: saving, onClick: function () { choose('keep'); } },
        secondary: { text: t('keep_no'), onClick: function () { choose('drop'); } } };
    }, destroy: function () { alive = false; } };
  });

  /* ---------- 14 Lich su can da xem ---------- */
  App.route('/history/:id', '', function (ctx) {
    var alive = true, texts = API.fallbackTexts ? API.fallbackTexts() || {} : {};
    function shell(kind, body) {
      ctx.el.innerHTML = R.page('data-history-page data-history-state="' + kind + '"', body, texts.history_title || '');
      R.bindState(ctx.el, load);
      App.refreshChrome();
    }
    function verdictText(home) { return home.verdict ? texts['debrief_verdict_' + home.verdict] : (texts.history_no_verdict || ''); }
    function load() {
      shell('loading', R.state('loading'));
      API.renterHistory(ctx.params.id).then(function (data) {
        if (!alive) return; texts = data.texts || {};
        if (!data.homes.length) { shell('empty', R.state('empty', { title: texts.history_empty })); return; }
        var count = function (v) { return data.homes.filter(function (h) { return h.verdict === v; }).length; };
        var tiles = [[data.homes.length, texts.contacts_viewed || texts.history_title], [count('may_close'), texts.debrief_verdict_may_close], [count(null) + count(undefined), texts.history_no_verdict]];
        shell('ready', '<div class="r3-tiles r3-mt8" data-q="main">' + tiles.map(function (x) {
          return '<div class="r3-tile"><b class="r3-num">' + esc(x[0]) + '</b><span>' + esc(x[1] || '') + '</span></div>';
        }).join('') + '</div><div class="r3-grp r3-mt12">' + data.homes.map(function (home) {
          var tone = home.verdict === 'may_close' ? 'v-deal' : home.verdict === 'liked' ? 'open' : home.verdict === 'disliked' ? 'urgent' : 'rented';
          return '<div class="r3-lr" data-history-home="' + esc(home.key) + '">' + photo(null, 'r3-lr__ph r3-lr__ph--m') +
            '<span class="r3-lr__b"><span class="r3-lr__l1">' + esc(home.title) + '</span><span class="r3-mono">' + esc(day(home.viewed_at, data.lang)) + '</span>' +
            '<span class="r3-lr__l3" data-history-note>' + esc(home.note || texts.history_note_empty) + '</span></span>' +
            '<span class="r3-lr__side"><span class="r3-st r3-st--' + tone + '">' + esc(verdictText(home)) + '</span></span></div>';
        }).join('') + '</div>');
      }, function (error) {
        if (!alive) return;
        if (error.status === 401) shell('expired', R.state('expired', { title: texts.history_expired, action: openBot(), actionKind: 'open' }));
        else shell('error', R.state('error', { title: texts.history_error, action: texts.history_retry, actionKind: 'retry' }));
      });
    }
    load();
    return { buttons: function () { return {}; }, destroy: function () { alive = false; } };
  });

  /* ---------- 15 Can cua ban (hoi tien do thue) ---------- */
  var CHOICES = [['deposited', 'check', 'ok', 'answer_deposited_signed'], ['negotiating', 'messageCircle', 'miss', 'deal_check_negotiating'],
    ['not_renting', 'close', 'no', 'deal_check_not_renting']];

  App.route('/deal/:id/:home', '', function (ctx) {
    var alive = true, data = null, saving = false, fallback = {}, thanked = false;
    function t(key, slots) { return fill(data && data.texts && data.texts[key] || fallback[key] || '', slots); }
    function shell(state, body) {
      ctx.el.innerHTML = R.page('data-deal-page data-deal-state="' + state + '"', body, t('debrief_door'));
      R.bindState(ctx.el, load);
      App.refreshChrome();
    }
    function card() { return homeCard(data.home, 'data-deal-card', ''); }
    function paint() {
      if (thanked) { paintDone(); return; }
      var rows = CHOICES.map(function (row) {
        var on = data.answer === row[0];
        return '<button type="button" class="r3-row' + (on ? ' r3-row--on' : '') + '" data-deal-answer="' + row[0] + '" aria-pressed="' + on + '">' +
          '<span class="r3-an__i r3-an__i--' + row[2] + '">' + ic(row[1], '', 20) + '</span><span class="r3-row__b"><span class="r3-row__t">' + esc(t(row[3])) + '</span></span>' + R.chev() + '</button>';
      }).join('');
      shell(data.answer ? 'answered' : 'ready', card() + '<section data-q="main"><h2 class="r3-q">' + esc(t('deal_check_ask', { home: data.home.title })) + '</h2><div class="r3-grp">' + rows + '</div></section>');
      ctx.el.querySelectorAll('[data-deal-answer]').forEach(function (button) {
        button.addEventListener('click', function () { choose(button.getAttribute('data-deal-answer')); });
      });
    }
    function paintDone() {
      shell('done', card() + '<section class="r3-state r3-state--inline" data-q="main"><span class="r3-state__i">' + ic('check', 'r3-ic--l', 32) + '</span><h2>' + esc(t('deal_check_thanks')) + '</h2></section>');
    }
    function fail(error, saveFailed) {
      if (!alive) return;
      if (error && error.status === 401) shell('session', R.state('expired', { title: t('debrief_session_expired_title'), body: t('debrief_session_expired_body'), action: openBot(), actionKind: 'open' }));
      else if (error && error.status === 404) shell('empty', R.state('empty', { title: t('deal_check_empty_title'), body: t('deal_check_empty_body') }));
      else shell('error', R.state('error', { title: t(saveFailed ? 'debrief_save_error_title' : 'debrief_load_error_title'), body: t(saveFailed ? 'debrief_save_error_body' : 'debrief_load_error_body'), action: t('debrief_reply'), actionKind: 'retry' }));
    }
    function choose(answer) {
      if (saving) return;
      saving = true; PF.haptic.select();
      API.saveRenterDealCheck(ctx.params.id, ctx.params.home, answer).then(function () {
        if (!alive) return; saving = false; data.answer = answer; thanked = true; paintDone();
      }, function (error) { saving = false; fail(error, true); });
    }
    function load() {
      shell('loading', R.state('loading'));
      API.renterDealCheck(ctx.params.id, ctx.params.home).then(function (result) { if (alive) { data = result; paint(); } }, function (error) { fail(error, false); });
    }
    shell('loading', R.state('loading'));
    API.renterRequest(ctx.params.id).then(function (request) { return API.renterDebriefTexts(request && request.lang); },
      function () { return API.renterDebriefTexts(); }).then(function (result) { fallback = result && result.texts || {}; if (alive) load(); },
      function () { if (alive) load(); });
    return { buttons: function () { return {}; }, destroy: function () { alive = false; } };
  });
})(window);
