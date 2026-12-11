/* RENTERUI4 - renter booked-viewings screen. UI only. */
(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI;
  var ZONE = 'Asia/Ho_Chi_Minh';

  function fill(value, slots) {
    return String(value || '').replace(/\{([a-z_]+)\}/g, function (_, key) {
      return slots && slots[key] != null ? slots[key] : '';
    });
  }
  function locale(lang) { return lang === 'vi' ? 'vi-VN' : lang === 'ru' ? 'ru-RU' : lang === 'zh' ? 'zh-CN' : lang === 'ko' ? 'ko-KR' : 'en-GB'; }
  function timeText(ts, lang) {
    if (lang === 'en') return UI.enStamp(ts);
    var parts = {};
    new Intl.DateTimeFormat('en-GB', {
      timeZone: ZONE, hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit', hourCycle: 'h23'
    }).formatToParts(new Date(Number(ts) * 1000)).forEach(function (p) { parts[p.type] = p.value; });
    return parts.hour + ':' + parts.minute + ' · ' + parts.day + '/' + parts.month;
  }
  function photo(home) {
    return home.thumb
      ? '<img src="' + UI.esc(home.thumb) + '" alt="">'
      : '<span class="booked-photo-empty" data-photo-empty aria-hidden="true">⌂</span>';
  }

  App.route('/booked/:id', '', function (ctx) {
    var alive = true, texts = {}, language = 'en', data = null, state = 'loading';
    function t(key, slots) { return fill(texts[key] || '', slots); }
    function shell(kind, body) {
      state = kind;
      ctx.el.innerHTML = '<main class="booked-page" data-booked-page data-renter data-booked-state="' + kind + '">' + body + '</main>';
      var retry = ctx.el.querySelector('[data-retry]');
      if (retry) retry.addEventListener('click', function () { load(); });
      var schedule = ctx.el.querySelector('[data-go-schedule]');
      if (schedule) schedule.addEventListener('click', function () { App.go('/schedule/' + ctx.params.id); });
      App.refreshChrome();
    }
    function stateIcon() {
      return '<svg class="booked-state-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 2v3" /> <path d="M16 2v3" /> <rect x="3" y="3" width="18" height="18" rx="2" /> <path d="M3 9h18" /></svg>';
    }
    function showError() {
      var old = ctx.el.querySelector('[data-booked-error]');
      if (old) old.remove();
      var box = root.document.createElement('div');
      box.className = 'booked-error';
      box.setAttribute('data-booked-error', '');
      box.setAttribute('role', 'alert');
      box.textContent = t('schedule_error_send');
      var page = ctx.el.querySelector('[data-booked-page]');
      if (page) page.insertBefore(box, page.firstChild);
      PF.haptic.error();
    }
    function homeRows(homes) {
      return (homes || []).map(function (home) {
        return '<div class="booked-home">' + photo(home) + '<div><strong>' + UI.esc(home.title) + '</strong><b>' + UI.esc(home.price_text) + '</b></div></div>';
      }).join('');
    }
    function pack(tips) {
      if (!tips) return '';
      var questions = (tips.questions || []).map(function (question, index) {
        return '<p data-pack-question' + (index >= 3 ? ' hidden' : '') + '><span>' + (index + 1) + '.</span> ' + UI.esc(question) + '</p>';
      }).join('');
      var checks = (tips.checks || []).map(function (check) {
        return '<p data-pack-check><span>✅</span> ' + UI.esc(check) + '</p>';
      }).join('');
      return '<section class="booked-pack" data-pack><h3>' + UI.esc(String(tips.questions_head || '').replace(/:$/, '')) + '</h3>' +
        questions + '<button type="button" class="booked-more" data-pack-more>' + UI.esc(t('booked_pack_more')) + '</button>' +
        '<h3>' + UI.esc(t('booked_pack_checks')) + '</h3>' + checks + '</section>';
    }
    function cancel(key) {
      PF.confirm(t('schedule_cancel_confirm'), function (ok) {
        if (!ok) return;
        API.cancelRenterBooking(ctx.params.id, key).then(function () { load(true); }, function () { if (alive) showError(); });
      });
    }
    function paint() {
      if (data.ended) {
        shell('locked', '<div class="booked-state">' + stateIcon() + '<p>' + UI.esc(t('schedule_locked')) + '</p></div>');
        return;
      }
      var bookings = data.bookings || [], waiting = data.waiting || [];
      if (!bookings.length && !waiting.length) {
        shell('empty', '<div class="booked-state">' + stateIcon() + '<h2>' + UI.esc(t('booked_empty_title')) + '</h2><p>' + UI.esc(t('booked_empty_body')) + '</p><button type="button" class="btn" data-go-schedule>' + UI.esc(t('booked_go_schedule')) + '</button></div>');
        return;
      }
      var cards = bookings.map(function (item, index) {
        return '<article class="booked-card" data-booking="' + UI.esc(item.key) + '">' +
          '<div class="booked-time" data-booking-time>' + UI.esc(timeText(item.slot_at, language)) + '</div>' +
          '<div class="booked-broker"><div><strong>' + UI.esc(item.broker_name) + '</strong><span>' + UI.esc(item.broker_phone) + '</span></div>' +
          '<button type="button" class="btn booked-call" data-call="' + UI.esc(item.broker_phone) + '">' + UI.esc(t('booked_call')) + '</button></div>' +
          '<div class="booked-homes">' + homeRows(item.homes) + '</div>' +
          '<button type="button" class="booked-cancel" data-cancel-booking="' + UI.esc(item.key) + '">' + UI.esc(t('booked_cancel')) + '</button>' +
          (index === 0 ? pack(data.viewing_tips) : '') + '</article>';
      }).join('');
      var waitingRows = waiting.map(function (item) {
        return '<div class="booked-waiting-row" data-waiting="' + UI.esc(item.key) + '">' +
          (item.thumb ? '<img src="' + UI.esc(item.thumb) + '" alt="">' : '<span class="booked-waiting-photo" data-photo-empty aria-hidden="true">⌂</span>') +
          '<div><strong>' + UI.esc(item.broker_name) + '</strong><span>' + UI.esc(t('booked_waiting_line', { homes: item.homes_count, n: item.sent_count })) + '</span></div></div>';
      }).join('');
      shell('ready', '<header class="booked-head"><h1>' + UI.esc(t('booked_title')) + '</h1><p>' + UI.esc(t(bookings.length ? 'booked_subtitle' : 'booked_subtitle_waiting')) + '</p></header>' +
        '<section class="booked-list">' + cards + '</section>' +
        (waitingRows ? '<section class="booked-waiting"><h2>' + UI.esc(t('booked_waiting_title')) + '</h2>' + waitingRows + '</section>' : ''));
      ctx.el.querySelectorAll('[data-cancel-booking]').forEach(function (button) {
        button.addEventListener('click', function () { cancel(button.getAttribute('data-cancel-booking')); });
      });
      var more = ctx.el.querySelector('[data-pack-more]');
      if (more) more.addEventListener('click', function () {
        ctx.el.querySelectorAll('[data-pack-question]').forEach(function (question) { question.hidden = false; });
        more.remove(); PF.haptic.select();
      });
    }
    /* RWFIX 2: expired session = renter-language sentence + "Open renter bot" button, same as hub, offers and schedule. */
    function sessionState() {
      var fb = API.fallbackTexts() || {};
      shell('session', '<section class="renter-state" data-state-block role="status"><span class="renter-state__icon" aria-hidden="true">' + UI.ICON.lock(28) + '</span><h2>' +
        UI.esc(fb.hub_expired || t('booked_session_title')) + '</h2><button type="button" class="btn" data-open-bot>' + UI.esc(fb.hub_open_bot || '') + '</button></section>');
      var open = ctx.el.querySelector('[data-open-bot]'); if (open) open.addEventListener('click', function () { PF.close(); });
    }
    function load(quiet) {
      if (quiet !== true) shell('loading', UI.skeleton(3));
      API.renterBooked(ctx.params.id).then(function (result) {
        if (!alive) return;
        data = result; texts = result.texts || texts; language = result.lang || language; paint();
      }, function (error) {
        if (!alive) return;
        if (error.status === 401) {
          sessionState();
        } else {
          shell('error', '<div class="booked-state">' + stateIcon() + '<p>' + UI.esc(t('schedule_error')) + '</p><button type="button" class="btn" data-retry>' + UI.esc(t('schedule_retry')) + '</button></div>');
        }
      });
    }
    UI.bindCalls(ctx.el);
    API.renterScheduleTexts().then(function (result) { if (alive) { texts = result.texts || {}; load(); } }, load);
    return { buttons: function () { return {}; }, destroy: function () { alive = false; } };
  });
})(window);
