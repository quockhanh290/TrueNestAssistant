(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI;
  var ZONE = 'Asia/Ho_Chi_Minh';
  var BANDS = { morning: [9, 10, 11], afternoon: [13, 14, 15, 16], evening: [18, 19] };
  var LOCALES = { vi: 'vi-VN', en: 'en-US', ru: 'ru-RU', zh: 'zh-CN', ko: 'ko-KR' };
  var ICON = {
    cal: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 2v3" /> <path d="M16 2v3" /> <rect x="3" y="3" width="18" height="18" rx="2" /> <path d="M3 9h18" /></svg>',
    lock: '<svg viewBox="0 0 24 24" aria-hidden="true"><rect width="18" height="11" x="3" y="11" rx="2" ry="2" /> <path d="M7 11V7a5 5 0 0 1 10 0v4" /></svg>',
    home: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M15 21v-8a1 1 0 0 0-1-1h-4a1 1 0 0 0-1 1v8" /> <path d="M3 10a2 2 0 0 1 .709-1.528l7-6a2 2 0 0 1 2.582 0l7 6A2 2 0 0 1 21 10v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z" /></svg>',
    calx: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 2v3" /> <path d="M16 2v3" /> <rect x="3" y="3" width="18" height="18" rx="2" /> <path d="M3 9h18" /> <path d="m14 13-4 4" /> <path d="m10 13 4 4" /></svg>',
    wifi: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 20h.01" /> <path d="M8.5 16.429a5 5 0 0 1 7 0" /> <path d="M5 12.859a10 10 0 0 1 5.17-2.69" /> <path d="M19 12.859a10 10 0 0 0-2.007-1.523" /> <path d="M2 8.82a15 15 0 0 1 4.177-2.643" /> <path d="M22 8.82a15 15 0 0 0-11.288-3.764" /> <path d="m2 2 20 20" /></svg>',
    send: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M10.03 15.76a3 3 0 0 0-1.8-1.8l-5.71-2.08a1 1 0 0 1 .1-1.8l17-7a1 1 0 0 1 1.3 1.3l-7 17a1 1 0 0 1-1.86-.04z" /></svg>'
  };

  function fill(value, slots) { return String(value || '').replace(/\{([^}]+)\}/g, function (_, key) { return slots && slots[key] != null ? String(slots[key]) : ''; }); }
  function locale(lang) { return LOCALES[lang] || LOCALES.en; }
  function dateParts(ts) { var out = {}; new Intl.DateTimeFormat('en-CA', { timeZone: ZONE, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', hourCycle: 'h23' }).formatToParts(new Date(Number(ts) * 1000)).forEach(function (p) { out[p.type] = p.value; }); return out; }
  function dateKey(ts) { var p = dateParts(ts); return p.year + '-' + p.month + '-' + p.day; }
  function hour(ts) { return Number(dateParts(ts).hour); }
  function timeLabel(ts, lang) { return new Intl.DateTimeFormat(locale(lang), { timeZone: ZONE, hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).format(new Date(Number(ts) * 1000)); }
  function groupByDay(slots) { var out = {}; (slots || []).forEach(function (slot) { var key = dateKey(slot.slot_at); (out[key] = out[key] || []).push(slot); }); return out; }
  function pickerLabels(lang, title) {
    var loc = locale(lang), weekdays = [], months = [];
    for (var i = 0; i < 7; i += 1) weekdays.push(new Intl.DateTimeFormat(loc, { weekday: 'short', timeZone: 'UTC' }).format(new Date(Date.UTC(2026, 10, 2 + i))));
    for (var m = 0; m < 12; m += 1) months.push(new Intl.DateTimeFormat(loc, { month: 'long', timeZone: 'UTC' }).format(new Date(Date.UTC(2026, m, 1))));
    return { title: title, close: lang === 'vi' ? 'Đóng' : 'Close', prev: lang === 'vi' ? 'Tháng trước' : 'Previous month', next: lang === 'vi' ? 'Tháng sau' : 'Next month', today: lang === 'vi' ? 'Hôm nay' : 'Today', weekdays: weekdays, months: months };
  }

  function scheduleScreen(ctx) {
    var alive = true, data = null, texts = {}, language = PF.userLanguage() || 'en', selected = {}, currentDay = '';
    var channel = 'phone', contactValue = '', sending = false, state = 'loading', pickedSheet = false;
    function t(key, slots, fallback) { return fill(texts[key] || fallback || '', slots); }
    function counted(oneKey, manyKey, n) { return t(n === 1 ? oneKey : manyKey, { n: n }); }
    function chosenSlots() { return Object.keys(selected).filter(function (key) { return selected[key] && data && (data.slots || []).some(function (slot) { return Number(slot.slot_at) === Number(key) && slot.state === 'free'; }); }).map(Number).sort(function (a, b) { return a - b; }); }
    function summaryText() {
      var homes = data.summary.homes, brokers = data.summary.brokers;
      return t('schedule_summary_counts', { homes: t(homes === 1 ? 'schedule_home_one' : 'schedule_home_many', { n: homes }), brokers: t(brokers === 1 ? 'schedule_broker_one' : 'schedule_broker_many', { n: brokers }) });
    }
    function shareText(value) {
      var names = (data.share_with || []).join(', '), source = texts.schedule_share_note || '';
      if (!names) source = source.replace(/\s*[:：]\s*\{names\}/, '');
      return fill(source, { names: names, contact: value || '' });
    }
    function pageShell(kind, body) {
      state = kind; pickedSheet = false;
      ctx.el.innerHTML = '<main class="schedule-page s3" data-schedule-page data-schedule3 data-renter data-schedule-state="' + kind + '">' + body + '</main>';
      var retry = ctx.el.querySelector('[data-retry]'); if (retry) retry.addEventListener('click', load);
      var back = ctx.el.querySelector('[data-back-offers]'); if (back) back.addEventListener('click', function () { App.go('/offers/' + ctx.params.id); });
      var bot = ctx.el.querySelector('[data-open-bot]'); if (bot) bot.addEventListener('click', PF.close);
      App.refreshChrome();
    }
    function stateBlock(kind, icon, title, body, action) {
      pageShell(kind, '<section class="s3-state" data-state-block role="status"><span class="s3-state__icon' + (kind === 'error' ? ' is-bad' : '') + '">' + icon + '</span><h2>' + UI.esc(title) + '</h2>' + (body ? '<p>' + UI.esc(body) + '</p>' : '') + (action || '') + '</section>');
    }
    function loading() {
      pageShell('loading', '<h1 class="s3-h1">' + UI.esc(t('s3_heading', null, 'When are you free?')) + '</h1><p class="s3-sub">' + UI.esc(t('s3_loading_sub', null, 'Loading viewing hours…')) + '</p><div class="s3-sk-sum sk" data-skeleton></div><div class="s3-card s3-sk-card sk" data-skeleton></div><div class="s3-sk-row sk" data-skeleton></div><div class="s3-sk-row sk" data-skeleton></div><div class="s3-sk-row sk" data-skeleton></div>');
    }
    function dayLabel(day) {
      var slots = groupByDay(data.slots)[day] || [], ts = slots.length ? slots[0].slot_at : Math.floor(new Date(day + 'T12:00:00Z').getTime() / 1000), p = dateParts(ts), label;
      if (language === 'vi') {
        var en = new Intl.DateTimeFormat('en-US', { timeZone: ZONE, weekday: 'short' }).format(new Date(Number(ts) * 1000));
        label = { Mon: 'Thứ 2', Tue: 'Thứ 3', Wed: 'Thứ 4', Thu: 'Thứ 5', Fri: 'Thứ 6', Sat: 'Thứ 7', Sun: 'Chủ nhật' }[en] + ', ' + p.day + '/' + p.month;
      } else if (language === 'en') label = UI.enDay(ts);
      else label = new Intl.DateTimeFormat(locale(language), { timeZone: ZONE, weekday: 'short', day: '2-digit', month: '2-digit' }).format(new Date(Number(ts) * 1000));
      if (day === data.today) label += ' · ' + t('schedule_today');
      return label;
    }
    function bandState(slots, name) {
      var all = slots.filter(function (slot) { return BANDS[name].indexOf(hour(slot.slot_at)) >= 0; });
      var usable = all.filter(function (slot) { return slot.state === 'free'; }), n = usable.filter(function (slot) { return selected[slot.slot_at]; }).length;
      return { all: all, usable: usable, count: n, pressed: !n ? 'false' : n === usable.length ? 'true' : 'mixed' };
    }
    function slotButton(slot) { return '<button type="button" class="s3-slot" data-slot="' + Number(slot.slot_at) + '" data-slot-state="' + UI.esc(slot.state) + '" aria-pressed="' + (selected[slot.slot_at] ? 'true' : 'false') + '"' + (slot.state !== 'free' ? ' disabled' : '') + '>' + UI.esc(timeLabel(slot.slot_at, language)) + '</button>'; }
    function bandHtml(slots, name) {
      var b = bandState(slots, name); if (!b.all.length) return '';
      var hours = b.all.map(function (slot) { return hour(slot.slot_at); }), range = t('s3_band_range', { from: Math.min.apply(null, hours), to: Math.max.apply(null, hours) });
      var button = b.usable.length ? '<button type="button" data-band="' + name + '" aria-pressed="' + b.pressed + '">' + UI.esc(t('s3_band_all')) + ' <b data-band-count>' + b.count + '/' + b.usable.length + '</b></button>' : '<button type="button" data-band="' + name + '" aria-pressed="false" disabled>' + ICON.lock + UI.esc(t('s3_band_none')) + '</button>';
      return '<div class="s3-band" data-s3-band="' + name + '"><div class="s3-band__head"><span><b>' + UI.esc(t('schedule_band_' + name)) + '</b><small>' + UI.esc(range) + '</small></span>' + button + '</div><div class="s3-slots">' + b.all.map(slotButton).join('') + '</div></div>';
    }
    function homesHtml() {
      var rows = (data.homes || []).map(function (home) {
        var photo = home.thumb ? '<img src="' + UI.esc(home.thumb) + '" alt="">' : '<span class="s3-home__photo" data-photo-empty aria-hidden="true"></span>';
        var sub = home.district ? home.district + ' · ' + (home.broker_name || '') : (home.broker_name || '');
        return '<article class="s3-home" data-schedule-home="' + UI.esc(home.key) + '"' + (data.focus_home === home.key ? ' data-schedule-focus' : '') + '>' + photo + '<div><strong>' + UI.esc(home.title) + '</strong><small>' + UI.esc(sub) + '</small></div><b>' + UI.esc(home.price_text || '') + '</b></article>';
      }).join('');
      return '<div class="s3-section-head"><h2>' + UI.esc(t('s3_homes_title')) + '</h2><span>' + UI.esc(t('s3_homes_meta', { homes: counted('s3_homes_one', 's3_homes_many', data.summary.homes), brokers: counted('s3_agents_one', 's3_agents_many', data.summary.brokers) })) + '</span></div><section class="s3-homes">' + rows + '</section>';
    }
    function contactHtml() {
      if (data.contact) return '<div class="s3-contact-card"><strong>' + UI.esc(data.contact) + '</strong><p>' + UI.esc(t('schedule_contact_note')) + '</p></div>';
      var channels = ['phone', 'zalo', 'whatsapp', 'telegram'].map(function (name) { var key = name === 'phone' ? 's3_channel_phone' : 'channel_' + name; return '<button type="button" data-channel="' + name + '" aria-pressed="' + (channel === name ? 'true' : 'false') + '">' + UI.esc(t(key)) + '</button>'; }).join('');
      var fallback = channel === 'telegram' && !contactValue && data.telegram_contact;
      var shown = contactValue || (channel === 'telegram' ? '' : (data.shared_phone || ''));
      return '<div class="s3-channels">' + channels + '</div><div class="s3-field"><input data-contact-input autocomplete="' + (channel === 'telegram' ? 'username' : 'tel') + '" inputmode="' + (channel === 'telegram' ? 'text' : 'tel') + '" value="' + UI.esc(shown) + '" placeholder="' + UI.esc(fallback ? data.telegram_contact : t('schedule_contact_placeholder')) + '">' + (PF.canRequestContact() ? '<button type="button" data-share-phone>' + UI.esc(t('s3_use_tg_phone')) + '</button>' : '') + '</div>' + (fallback ? '<p data-telegram-contact>' + UI.esc(t('schedule_telegram_account', { name: data.telegram_contact })) + '</p>' : '');
    }
    function paint() {
      if (!data.summary.homes) { stateBlock('empty', ICON.home, t('s3_nohome_title', null, 'No home to book yet'), t('s3_nohome_body', null, 'Pick homes first.'), '<button type="button" class="s3-line-btn" data-back-offers>' + UI.esc(t('schedule_back')) + '</button>'); return; }
      if (data.locked) { stateBlock('locked', ICON.lock, t('schedule_locked', null, 'Schedule locked'), ''); return; }
      var days = groupByDay(data.slots), keys = Object.keys(days).sort(), freeDays = keys.filter(function (day) { return days[day].some(function (slot) { return slot.state === 'free'; }); });
      if (!freeDays.length) { stateBlock('noslots', ICON.calx, t('s3_noslots_title', null, 'No hours left to pick'), t('s3_noslots_body', { homes: counted('s3_homes_one', 's3_homes_many', data.summary.homes) }, 'No viewing hours are available.'), '<button type="button" class="s3-line-btn" data-back-offers>' + UI.esc(t('schedule_back')) + '</button>'); return; }
      (data.slots || []).forEach(function (slot) { if (slot.state === 'free' && slot.selected && selected[slot.slot_at] == null) selected[slot.slot_at] = true; });
      if (freeDays.indexOf(currentDay) < 0) currentDay = freeDays[0];
      var current = days[currentDay] || [], chosen = chosenSlots(), chosenDays = new Set(chosen.map(dateKey));
      var sumTitle = counted('s3_sum_title_one', 's3_sum_title_many', chosen.length);
      if (chosen.length) sumTitle += ' · ' + counted('s3_days_one', 's3_days_many', chosenDays.size);
      var sum = '<div class="s3-sum" data-s3-sum' + (chosen.length ? ' role="button" tabindex="0"' : '') + '><b data-s3-sum-n>' + chosen.length + '</b><span><strong data-s3-sum-title>' + UI.esc(sumTitle) + '</strong><small>' + UI.esc(summaryText()) + '</small></span>' + (chosen.length ? '<i data-s3-sum-chev>›</i>' : '') + '</div>';
      var stray = current.filter(function (slot) { return !Object.keys(BANDS).some(function (name) { return BANDS[name].indexOf(hour(slot.slot_at)) >= 0; }); });
      var detail = '<section data-detail-day="' + currentDay + '">' + Object.keys(BANDS).map(function (name) { return bandHtml(current, name); }).join('') + (stray.length ? '<div class="s3-slots s3-stray">' + stray.map(slotButton).join('') + '</div>' : '') + '<div class="s3-legend" data-s3-legend><span><i class="is-on"></i>' + UI.esc(t('schedule_legend_selected')) + '</span><span><i></i>' + UI.esc(t('schedule_legend_locked')) + '</span></div>' + (current.some(function (slot) { return slot.state === 'too_soon'; }) ? '<p class="s3-locked-note" data-locked-note>' + UI.esc(t('schedule_locked_note')) + '</p>' : '') + '</section>';
      var dayCard = '<section class="s3-card"><button type="button" data-s3-day-open><span class="s3-day-icon">' + ICON.cal + '</span><span><small data-s3-day-caption>' + UI.esc(counted('s3_day_caption_one', 's3_day_caption_many', freeDays.length)) + '</small><b data-s3-day-label>' + UI.esc(dayLabel(currentDay)) + '</b></span><i>›</i></button><div class="s3-grid">' + detail + '</div></section>';
      var booked = ((data.bookings || []).length || data.has_waiting) ? '<a data-booked-link data-go="/booked/' + UI.esc(ctx.params.id) + '">' + UI.esc(t('schedule_booked_link')) + '<i>›</i></a>' : '';
      var contacts = data.contact ? '<a data-contacts-link data-go="/contacts/' + UI.esc(ctx.params.id) + '">' + UI.esc(t('contacts_link')) + '<i>›</i></a>' : '';
      var noteValue = contactValue || (channel === 'telegram' ? data.telegram_contact : '') || data.contact || '';
      pageShell('ready', '<h1 class="s3-h1">' + UI.esc(t('s3_heading')) + '</h1><p class="s3-sub">' + UI.esc(t(data.summary.brokers >= 2 ? 's3_sub_many' : 's3_sub')) + '</p>' + sum + dayCard + homesHtml() + '<div class="s3-section-head"><h2>' + UI.esc(t('s3_contact_title')) + '</h2></div><section class="s3-contact">' + contactHtml() + '</section><nav class="s3-links">' + contacts + booked + '</nav><p class="s3-share-note" data-share-note><span aria-hidden="true">ⓘ</span><span data-share-note-text>' + UI.esc(shareText(noteValue)) + '</span></p>');
      bindReady(freeDays, days);
    }
    function bindReady(freeDays, days) {
      ctx.el.querySelectorAll('.s3-home img').forEach(function (img) {
        function emptyPhoto() {
          if (!img.parentNode) return;
          var empty = root.document.createElement('span');
          empty.className = 's3-home__photo';
          empty.setAttribute('data-photo-empty', '');
          empty.setAttribute('aria-hidden', 'true');
          img.replaceWith(empty);
        }
        img.addEventListener('error', emptyPhoto);
        if (img.complete && !img.naturalWidth) emptyPhoto();
      });
      var sum = ctx.el.querySelector('[data-s3-sum][role="button"]'); if (sum) { var show = function () { openPickedSheet(); }; sum.addEventListener('click', show); sum.addEventListener('keydown', function (event) { if (event.key === 'Enter') show(); }); }
      ctx.el.querySelector('[data-s3-day-open]').addEventListener('click', function () {
        var marks = Array.from(new Set(chosenSlots().map(dateKey)));
        root.TrueNestDayPicker.open({ today: data.today, min: freeDays[0], max: freeDays[freeDays.length - 1], allowedDays: freeDays, value: currentDay, marks: marks, variant: 'v3', hint: t('s3_sheet_hint'), legend: [{ kind: 'open', text: t('s3_leg_open') }, { kind: 'mark', text: t('s3_leg_mark') }], labels: pickerLabels(language, t('s3_sheet_title')), onPick: function (day) { currentDay = day; PF.haptic.select(); paint(); } });
      });
      ctx.el.querySelectorAll('[data-slot]').forEach(function (button) { button.addEventListener('click', function () { var ts = button.dataset.slot; selected[ts] = !selected[ts]; PF.haptic.select(); paint(); }); });
      ctx.el.querySelectorAll('[data-band]').forEach(function (button) { button.addEventListener('click', function () { var b = bandState(days[currentDay], button.dataset.band), turn = b.pressed !== 'true'; b.usable.forEach(function (slot) { selected[slot.slot_at] = turn; }); PF.haptic.select(); paint(); }); });
      ctx.el.querySelectorAll('[data-channel]').forEach(function (button) { button.addEventListener('click', function () { var input = ctx.el.querySelector('[data-contact-input]'), next = button.dataset.channel; if (input) contactValue = input.value; if (next === 'telegram' && channel !== 'telegram' && contactValue === data.shared_phone) contactValue = ''; channel = next; paint(); }); });
      var share = ctx.el.querySelector('[data-share-phone]'); if (share) share.addEventListener('click', function () { PF.requestContact(function (ok) { if (!ok) return; share.disabled = true; API.waitForRenterContact(ctx.params.id).then(function (result) { if (alive) { data = result; contactValue = result.shared_phone || contactValue; paint(); } }, function () { if (alive) share.disabled = false; }); }); });
      var input = ctx.el.querySelector('[data-contact-input]'); if (input) { input.addEventListener('input', function () { contactValue = input.value; var note = ctx.el.querySelector('[data-share-note-text]'); if (note) note.textContent = shareText(contactValue || (channel === 'telegram' ? data.telegram_contact : '')); App.refreshChrome(); }); input.addEventListener('focus', function () { root.setTimeout(function () { input.scrollIntoView({ block: 'center', behavior: 'smooth' }); }, 120); }); }
    }
    function openPickedSheet() {
      var original = chosenSlots(), originalSet = new Set(original.map(String)), days = {};
      original.forEach(function (ts) { var key = dateKey(ts); (days[key] = days[key] || []).push(ts); });
      var totalDays = Object.keys(days).length, hint = t('s3_picked_hint', { hours: t(original.length === 1 ? 's3_hours_one' : 's3_hours_many', { n: original.length }), days: t(totalDays === 1 ? 's3_days_one' : 's3_days_many', { n: totalDays }) });
      var groups = Object.keys(days).sort().map(function (day) { var list = days[day]; return '<section class="s3-picked-day" data-s3-picked-day="' + day + '"><header><b>' + UI.esc(dayLabel(day)) + '</b><span>' + UI.esc(t(list.length === 1 ? 's3_hours_one' : 's3_hours_many', { n: list.length })) + '</span></header><div>' + list.map(function (ts) { return '<button type="button" data-s3-picked-item="' + ts + '" aria-pressed="' + (selected[ts] ? 'true' : 'false') + '"><b>' + UI.esc(timeLabel(ts, language)) + '</b><i>✓</i></button>'; }).join('') + '</div></section>'; }).join('');
      var wrap = root.document.createElement('div'); wrap.className = 's3-picked'; wrap.setAttribute('data-s3-picked-sheet', ''); wrap.setAttribute('role', 'dialog'); wrap.setAttribute('aria-modal', 'true');
      wrap.innerHTML = '<div class="s3-picked__scrim" data-s3-scrim></div><section class="s3-picked__sheet"><div class="s3-picked__grab"></div><button type="button" data-s3-picked-close aria-label="Close">✕</button><h2 data-s3-picked-title>' + UI.esc(t('s3_picked_title')) + '</h2><p>' + UI.esc(hint) + '</p><div class="s3-picked__body">' + groups + '</div><button type="button" class="s3-done" data-s3-picked-done>' + UI.esc(t('s3_done')) + '</button></section>';
      ctx.el.appendChild(wrap); pickedSheet = true; App.refreshChrome();
      function close() { root.document.removeEventListener('keydown', key); if (wrap.parentNode) wrap.remove(); pickedSheet = false; paint(); }
      function key(event) { if (event.key === 'Escape') close(); }
      wrap.addEventListener('click', function (event) { var item = event.target.closest('[data-s3-picked-item]'); if (item) { var ts = item.dataset.s3PickedItem; if (originalSet.has(ts)) { selected[ts] = !selected[ts]; item.setAttribute('aria-pressed', selected[ts] ? 'true' : 'false'); PF.haptic.select(); } return; } if (event.target.closest('[data-s3-picked-done]') || event.target.closest('[data-s3-picked-close]') || event.target.hasAttribute('data-s3-scrim')) close(); });
      root.document.addEventListener('keydown', key);
    }
    function scheduleError(key) { var old = ctx.el.querySelector('[data-schedule-error]'); if (old) old.remove(); var box = root.document.createElement('div'); box.className = 's3-error'; box.setAttribute('data-schedule-error', ''); box.setAttribute('role', 'alert'); box.textContent = t(key); var page = ctx.el.querySelector('[data-schedule-page]'); if (page) page.insertBefore(box, page.firstChild); PF.haptic.error(); App.refreshChrome(); }
    function sessionState() { var fb = API.fallbackTexts() || {}; stateBlock('session', ICON.lock, t('s3_session_title', null, fb.hub_expired || 'Session expired'), t('s3_session_body', null, 'Open the app again from the TrueNest bot.'), '<button type="button" class="s3-line-btn" data-open-bot>' + UI.esc(fb.hub_open_bot || 'Open bot') + '</button>'); }
    function load() { loading(); API.renterSchedule(ctx.params.id, ctx.params.home).then(function (result) { if (!alive) return; var requestedLanguage = language; data = result; texts = result.texts || texts; language = result.lang || language; channel = result.contact_channel || channel; contactValue = contactValue || result.shared_phone || ''; if (language !== requestedLanguage) { API.renterScheduleTexts(language).then(function (copy) { if (alive) { texts = copy.texts || texts; paint(); } }, paint); } else paint(); }, function (error) { if (!alive) return; if (error.status === 401) sessionState(); else stateBlock('error', ICON.wifi, t('s3_error_title', null, "Couldn't load viewing hours"), t('s3_error_body', null, 'Check your connection and try again.'), '<button type="button" class="s3-line-btn" data-retry>' + UI.esc(t('schedule_retry', null, 'Try again')) + '</button>'); }); }
    function send() { if (sending) return; var body = { slots: chosenSlots() }, input = ctx.el.querySelector('[data-contact-input]'); if (input) { contactValue = input.value; body.channel = channel; body.contact = contactValue; } sending = true; App.refreshChrome(); API.saveRenterSchedule(ctx.params.id, body).then(function (result) { sending = false; if (result.rebook_refused) scheduleError('schedule_rebook_limit'); else load(); }, function (error) { sending = false; var code = error.data && error.data.error; scheduleError(code === 'no_broker' ? 'schedule_error_no_broker' : code === 'bad_field' ? 'schedule_error_contact' : 'schedule_error_send'); }); }
    API.renterScheduleTexts().then(function (result) { if (alive) { texts = result.texts || {}; load(); } }, load);
    return { buttons: function () { if (state !== 'ready' || pickedSheet) return {}; var n = chosenSlots().length, missingTelegram = !data.contact && channel === 'telegram' && !String(contactValue || '').trim() && !data.telegram_contact; return { main: { text: n ? counted('s3_send_one', 's3_send_many', n) : t('s3_send_none'), icon: n ? ICON.send : null, disabled: !n || missingTelegram, loading: sending, onClick: send } }; }, destroy: function () { alive = false; } };
  }
  App.route('/schedule/:id', '', scheduleScreen);
  App.route('/schedule/:id/:home', '', scheduleScreen);
})(window);
