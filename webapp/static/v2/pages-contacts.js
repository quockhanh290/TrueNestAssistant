(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI;
  var ZONE = 'Asia/Ho_Chi_Minh';
  var LOCALES = { vi: 'vi-VN', en: 'en-US', ru: 'ru-RU', zh: 'zh-CN', ko: 'ko-KR' };

  function fill(value, slots) {
    return String(value || '').replace(/\{([^}]+)\}/g, function (_, key) {
      return slots && slots[key] != null ? String(slots[key]) : '';
    });
  }
  function locale(lang) { return LOCALES[lang || PF.userLanguage()] || LOCALES.en; }
  function dateTimeParts(ts, weekday, lang) {
    var parts = {};
    new Intl.DateTimeFormat(locale(lang), {
      timeZone: ZONE, weekday: weekday ? 'short' : undefined, day: '2-digit', month: '2-digit',
      hour: '2-digit', minute: '2-digit', hourCycle: 'h23'
    }).formatToParts(new Date(Number(ts) * 1000)).forEach(function (part) { parts[part.type] = part.value; });
    return parts;
  }
  function when(ts, lang) {
    if (ts == null) return { when: '—', time: '—' };
    var parts = dateTimeParts(ts, true, lang);
    var weekdays = { Mon: 'T2', Tue: 'T3', Wed: 'T4', Thu: 'T5', Fri: 'T6', Sat: 'T7', Sun: 'CN' };
    var weekday = lang === 'vi' ? weekdays[new Intl.DateTimeFormat('en-US', {
      timeZone: ZONE, weekday: 'short'
    }).format(new Date(Number(ts) * 1000))] : parts.weekday;
    return { when: weekday + ' ' + parts.day + '/' + parts.month, time: parts.hour + ':' + parts.minute };
  }
  function received(ts, lang) {
    if (ts == null) return '—';
    var parts = dateTimeParts(ts, false, lang);
    return parts.hour + ':' + parts.minute + ', ' + parts.day + '/' + parts.month;
  }

  App.route('/contacts/:id', '', function (ctx) {
    var alive = true, texts = {}, language = 'en';
    function t(key, slots) { return fill(texts[key] || '', slots); }
    function shell(state, body) {
      ctx.el.innerHTML = '<main class="contacts-page" data-contacts-page data-contacts-state="' + state + '">' + body + '</main>';
      var retry = ctx.el.querySelector('[data-retry]');
      if (retry) retry.addEventListener('click', load);
      App.refreshChrome();
    }
    function center(title, copy, retry) {
      return '<section class="contacts-center"><span class="contacts-center__icon" aria-hidden="true">◎</span>' +
        '<h1>' + UI.esc(title) + '</h1><p>' + UI.esc(copy) + '</p>' +
        (retry ? '<button type="button" class="btn btn--primary" data-retry>' + UI.esc(t('contacts_retry')) + '</button>' : '') + '</section>';
    }
    var ended = false;
    function row(item, index) {
      // S5: a broker holds the number only while the viewing stands and the request is still open.
      var held = item.state === 'active' && !ended;
      var homes = (item.homes || []).map(function (home) { return home.title; }).filter(Boolean).join(' · ');
      var stateText = t('contacts_' + item.state);
      var reopen = Number(item.reopen_count) > 0
        ? '<span class="contacts-reopen" data-contact-reopen>' + UI.esc(t('contacts_reopened', { n: item.reopen_count })) + '</span>' : '';
      var visit = when(item.slot_at, language);
      var slot = t('contacts_viewing', { homes: homes || '—', when: visit.when, time: visit.time });
      var got = item.released_at == null ? '—' : t('contacts_received', { at: received(item.released_at, language) });
      return '<article class="contact-row contact-row--' + UI.esc(item.state) + '" data-contact-row="' + UI.esc(item.key) + '" data-contact-state="' + UI.esc(item.state) + '" data-contact-held="' + (held ? 'yes' : 'no') + '">' +
        '<span class="contact-avatar contact-avatar--' + (index % 6) + '" aria-hidden="true">' + UI.esc(String(item.broker_name || '?').charAt(0).toUpperCase()) + '</span>' +
        '<div class="contact-row__body"><strong data-contact-name>' + UI.esc(item.broker_name) +
        '</strong>' + (held ? '' : '<small class="contact-kept" data-contact-removed>' + UI.esc(t('contacts_removed')) + '</small>') +
        '<span data-contact-viewing data-contact-homes data-contact-slot>' + UI.esc(slot) + '</span>' +
        '<span class="contact-received" data-contact-received>' + UI.esc(got) + '</span></div>' +
        '<div class="contact-row__status"><span class="contact-channel' + (item.channel === 'phone' ? ' contact-channel--phone' : '') + '">' + UI.esc(t('channel_' + item.channel)) + '</span>' +
        '<span class="contact-status">' + UI.esc(stateText) + '</span>' + reopen + '</div></article>';
    }
    function paint(data) {
      ended = !!data.ended;
      if (!data.items || !data.items.length) {
        shell('empty', center(t('contacts_empty_title'), t('contacts_empty_body'), false));
        return;
      }
      var body = '<header class="contacts-head"><h1>' + UI.esc(t('contacts_title')) + '</h1>' +
        '<div class="contacts-summary"><b data-contacts-count>' + UI.esc(data.count) + '</b><span>' + UI.esc(t('contacts_count')) +
        '<small data-contacts-phone>' + UI.esc(t('contacts_phone_note', { phone: data.contact || '—' })) + '</small></span></div>' +
        '<p>' + UI.esc(t('contacts_newest')) + '</p></header>' +
        (ended ? '<p class="contacts-ended" data-contacts-ended>' + UI.esc(t('contacts_ended')) + '</p>' : '') +
        '<section class="contacts-list">' +
        data.items.map(row).join('') + '</section><p class="contacts-hint">' + UI.esc(t('contacts_hint')) + '</p>';
      shell('ready', body);
    }
    function load() {
      shell('loading', '<h1>' + UI.esc(t('contacts_title')) + '</h1><div class="contacts-skeleton contacts-skeleton--head"></div><div class="contacts-skeleton"></div><div class="contacts-skeleton"></div><div class="contacts-skeleton"></div>');
      API.renterContacts(ctx.params.id).then(function (data) {
        if (alive) { texts = data.texts || texts; language = data.lang || language; paint(data); }
      }, function (error) {
        if (!alive) return;
        if (error.status === 401) shell('session', center(t('contacts_session_title'), t('contacts_session_body'), false));
        else shell('error', center(t('contacts_error_title'), t('contacts_error_body'), true));
      });
    }
    shell('loading', '<div class="contacts-skeleton contacts-skeleton--head"></div><div class="contacts-skeleton"></div><div class="contacts-skeleton"></div>');
    API.renterScheduleTexts().then(function (result) {
      if (alive) { texts = result.texts || {}; load(); }
    }, load);
    return { buttons: function () { return {}; }, destroy: function () { alive = false; } };
  });
})(window);
