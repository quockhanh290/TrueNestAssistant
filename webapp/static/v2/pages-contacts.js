(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, UI = root.TrueNestUI;
  var ZONE = 'Asia/Ho_Chi_Minh';
  var LOCALES = { vi: 'vi-VN', en: 'en-US', ru: 'ru-RU', zh: 'zh-CN', ko: 'ko-KR' };
  function dateParts(ts, lang, weekday) {
    var parts = {};
    new Intl.DateTimeFormat(LOCALES[lang] || LOCALES.en, {
      timeZone: ZONE, weekday: weekday ? 'short' : undefined, day: '2-digit', month: '2-digit',
      hour: '2-digit', minute: '2-digit', hourCycle: 'h23'
    }).formatToParts(new Date(Number(ts) * 1000)).forEach(function (part) { parts[part.type] = part.value; });
    return parts;
  }
  function viewingTime(ts, lang) {
    if (ts == null) return { when: '—', time: '—' };
    if (lang === 'en') { var en = dateParts(ts, 'en', false); return { when: UI.enDay(ts), time: en.hour + ':' + en.minute }; }
    var parts = dateParts(ts, lang, true);
    return { when: parts.weekday + ' ' + parts.day + '/' + parts.month, time: parts.hour + ':' + parts.minute };
  }
  function receivedTime(ts, lang) {
    if (ts == null) return '—';
    if (lang === 'en') return UI.enStamp(ts);
    var parts = dateParts(ts, lang, false);
    return parts.hour + ':' + parts.minute + ', ' + parts.day + '/' + parts.month;
  }
  App.route('/contacts/:id', '', function (ctx) {
    var alive = true, texts = {}, language = 'en';
    function t(key, slots) { return String(texts[key] || '').replace(/\{([^}]+)\}/g, function (_, name) { return slots && slots[name] != null ? slots[name] : ''; }); }
    function shell(state, body) {
      ctx.el.innerHTML = '<main class="contacts-page" data-renter data-contacts-page data-contacts-state="' + state + '">' + body + '</main>';
      var retry = ctx.el.querySelector('[data-retry]'); if (retry) retry.addEventListener('click', load);
      ctx.el.querySelectorAll('[data-go]').forEach(function (node) { node.addEventListener('click', function () { App.go(node.getAttribute('data-go')); }); });
      App.refreshChrome();
    }
    function block(kind, title, copy, retry) {
      return '<section class="renter-state" data-state-block><span class="renter-state__icon">' + UI.ICON[kind === 'error' ? 'alert' : kind === 'expired' ? 'lock' : 'home'](28) + '</span><h2>' +
        UI.esc(title) + '</h2><p>' + UI.esc(copy) + '</p>' + (retry ? '<button data-retry>' + UI.esc(t('contacts_retry')) + '</button>' : '') + '</section>';
    }
    function row(item, index) {
      var held = item.held === true, homes = item.homes || [];
      var stateText = t('contacts_' + item.state) || (held ? t('contacts_held') : '');
      var visit = viewingTime(item.slot_at, language);
      var homeNames = homes.map(function (home) { return home.title; }).filter(Boolean).join(' · ') || '—';
      var slot = t('contacts_viewing', { homes: homeNames, when: visit.when, time: visit.time });
      var thumbs = homes.map(function (home) { return '<span data-contact-thumb>' + (home.thumb ? '<img src="' + UI.esc(home.thumb) + '" alt="">' :
        '<span data-photo-empty>' + UI.ICON.home(16) + '</span>') + '</span>'; }).join('');
      return '<article class="contact-row" data-contact-row="' + UI.esc(item.key) + '" data-contact-state="' + UI.esc(item.state) +
        '" data-contact-held="' + (held ? 'yes' : 'no') + '"><span class="contact-avatar contact-avatar--' + (index % 6) + '" data-avatar>' +
        UI.esc(String(item.broker_name || '?').charAt(0).toUpperCase()) + '</span><div class="contact-row__body"><strong data-contact-name>' +
        UI.esc(item.broker_name) + '</strong>' + (held ? '' : '<small data-contact-removed>' + UI.esc(t('contacts_removed')) + '</small>') +
        '<span class="contact-thumbs">' + thumbs + '</span><span data-contact-homes>' + UI.esc(t('contacts_homes_n', { n: homes.length })) + '</span>' +
        '<span data-contact-slot>' + UI.esc(slot) + '</span>' +
        (Number(item.liked) > 0 ? '<span data-contact-liked>' + UI.esc(t('contacts_liked', { n: item.liked })) + '</span>' : '') +
        '<span data-contact-received>' + UI.esc(item.released_at == null ? '—' : t('contacts_received', { at: receivedTime(item.released_at, language) })) + '</span></div>' +
        '<div class="contact-row__status">' + (item.channel && t('channel_' + item.channel) ? '<span data-contact-channel class="contact-channel">' + UI.esc(t('channel_' + item.channel)) + '</span>' : '') + '<span data-contact-chip class="contact-status">' +
        UI.esc(stateText) + '</span>' + (Number(item.reopen_count) > 0 ? '<span data-contact-reopen>' + UI.esc(t('contacts_reopened', { n: item.reopen_count })) + '</span>' : '') + '</div></article>';
    }
    /* RWFIX 4: singular / plural form of the count line (en one|other; ru one|few|many; vi/zh/ko have no number forms). */
    function countKey(count) {
      var n = Math.abs(Number(count)), m10 = n % 10, m100 = n % 100, kind = 'contacts_count';
      if (language === 'en') { if (n === 1) kind += '_one'; }
      else if (language === 'ru') { if (m10 === 1 && m100 !== 11) kind += '_one'; else if (m10 >= 2 && m10 <= 4 && (m100 < 12 || m100 > 14)) kind += '_few'; }
      return texts[kind] ? kind : 'contacts_count';
    }
    function paint(data) {
      texts = data.texts || texts;
      language = data.lang || language;
      if (!data.items || !data.items.length) { shell('empty', block('empty', t('contacts_empty_title'), t('contacts_empty_body'), false)); return; }
      shell('ready', '<section data-q="main"><header class="contacts-head"><h1>' + UI.esc(t('contacts_title')) + '</h1><p>' + UI.esc(t('contacts_head_sub')) +
        '</p><div class="contacts-summary"><span><b data-contacts-count>' + UI.esc(data.count) + '</b>' + (language === 'ko' || language === 'zh' ? '' : ' ') + UI.esc(t(countKey(data.count))) + '</span></div>' +
        (data.contact ? '<section class="contacts-phone-card" data-contacts-phone><span class="contact-avatar" aria-hidden="true">' + UI.ICON.phone(20) + '</span><span><small>' +
        UI.esc(t('contacts_own_number')) + '</small><strong>' + UI.esc(data.contact) + '</strong></span></section>' : '') + '</header>' + (data.ended ? '<p data-contacts-ended>' +
        UI.esc(t('contacts_ended')) + '</p>' : '') + '<section class="contacts-list">' + data.items.map(row).join('') + '</section></section><p data-contacts-hint>' +
        UI.esc(t('contacts_hint')) + '</p>' + (!data.ended ? '<a data-contacts-booked data-go="/booked/' + UI.esc(data.request) + '">' + UI.esc(t('contacts_booked_link')) + '</a>' : ''));
    }
    function load() {
      shell('loading', '<div class="renter-skeleton" data-skeleton></div><div class="renter-skeleton" data-skeleton></div>');
      API.renterContacts(ctx.params.id).then(function (data) { if (alive) paint(data); }, function (error) {
        if (!alive) return; shell(error.status === 401 ? 'session' : 'error', block(error.status === 401 ? 'expired' : 'error', t(error.status === 401 ? 'contacts_session_title' : 'contacts_error_title'),
          t(error.status === 401 ? 'contacts_session_body' : 'contacts_error_body'), error.status !== 401));
      });
    }
    API.renterScheduleTexts().then(function (result) { texts = result.texts || {}; load(); }, load);
    return { buttons: function () { return {}; }, destroy: function () { alive = false; } };
  });
})(window);
