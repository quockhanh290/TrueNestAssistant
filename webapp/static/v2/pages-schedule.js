(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI;
  var ZONE = 'Asia/Ho_Chi_Minh';
  var BANDS = { morning: [9, 10, 11], afternoon: [13, 14, 15, 16], evening: [18, 19] };
  var LOCALES = { vi: 'vi-VN', en: 'en-US', ru: 'ru-RU', zh: 'zh-CN', ko: 'ko-KR' };

  function fill(value, slots) { return String(value || '').replace(/\{([^}]+)\}/g, function (_, key) { return slots && slots[key] != null ? String(slots[key]) : ''; }); }
  function locale(lang) { return LOCALES[lang || PF.userLanguage()] || LOCALES.en; }
  function dateParts(ts) { var out = {}; new Intl.DateTimeFormat('en-CA', { timeZone: ZONE, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', hourCycle: 'h23' }).formatToParts(new Date(Number(ts) * 1000)).forEach(function (p) { out[p.type] = p.value; }); return out; }
  function dateKey(ts) { var p = dateParts(ts); return p.year + '-' + p.month + '-' + p.day; }
  function hour(ts) { return Number(dateParts(ts).hour); }
  function dayLabel(ts, todayText, first, lang) {
    var date = new Date(Number(ts) * 1000);
    var parts = dateParts(ts);
    var englishWeekday = new Intl.DateTimeFormat('en-US', { timeZone: ZONE, weekday: 'short' }).format(date);
    var viWeekdays = { Mon: 'T2', Tue: 'T3', Wed: 'T4', Thu: 'T5', Fri: 'T6', Sat: 'T7', Sun: 'CN' };
    var weekday = lang === 'vi' ? viWeekdays[englishWeekday] :
      new Intl.DateTimeFormat(locale(lang), { timeZone: ZONE, weekday: 'short' }).format(date);
    if (lang === 'en') return '<span class="schedule-day__name"><b>' + UI.esc(first ? todayText : UI.enDay(ts)) + '</b><span>' + UI.esc(first ? UI.enDay(ts) : '') + '</span></span>';
    var calendar = parts.day + '/' + parts.month;
    return '<span class="schedule-day__name"><b>' + UI.esc(first ? todayText : weekday) + '</b><span>' +
      UI.esc((first ? weekday + ' ' : '') + calendar) + '</span></span>';
  }
  function dayText(ts, lang) { if (lang === 'en') return UI.enDay(ts); return new Intl.DateTimeFormat(locale(lang), { timeZone: ZONE, weekday: 'short', day: '2-digit', month: '2-digit' }).format(new Date(Number(ts) * 1000)); }
  function timeLabel(ts, lang) { return new Intl.DateTimeFormat(locale(lang), { timeZone: ZONE, hour: '2-digit', minute: '2-digit', hourCycle: lang === 'ko' ? 'h23' : undefined }).format(new Date(Number(ts) * 1000)); }
  function fullLabel(ts, lang) { if (lang === 'en') return UI.enStamp(ts); return new Intl.DateTimeFormat(locale(lang), { timeZone: ZONE, weekday: 'short', day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' }).format(new Date(Number(ts) * 1000)); }
  function summaryText(t, homes, brokers) {
    var homeText = t(homes === 1 ? 'schedule_home_one' : 'schedule_home_many', { n: homes });
    var brokerText = t(brokers === 1 ? 'schedule_broker_one' : 'schedule_broker_many', { n: brokers });
    return t('schedule_summary_counts', { homes: homeText, brokers: brokerText });
  }
  function groupByDay(slots) { var out = {}; (slots || []).forEach(function (slot) { (out[dateKey(slot.slot_at)] = out[dateKey(slot.slot_at)] || []).push(slot); }); return out; }
  function legend(t, partial) { return '<div class="schedule-legend"><span><i class="is-selected"></i>' + UI.esc(t(partial ? 'schedule_legend_partial' : 'schedule_legend_selected')) + '</span><span><i class="is-locked"></i>' + UI.esc(t('schedule_legend_locked')) + '</span></div>'; }
  function pickerLabels(lang) {
    var loc = locale(lang), weekdays = [], months = [];
    for (var i = 0; i < 7; i += 1) weekdays.push(new Intl.DateTimeFormat(loc, { weekday: 'short', timeZone: 'UTC' }).format(new Date(Date.UTC(2026, 10, 2 + i))));
    for (var m = 0; m < 12; m += 1) months.push(new Intl.DateTimeFormat(loc, { month: 'long', timeZone: 'UTC' }).format(new Date(Date.UTC(2026, m, 1))));
    var vi = lang === 'vi';
    return { title: vi ? 'Chọn ngày' : 'Choose a date', close: vi ? 'Đóng' : 'Close', prev: vi ? 'Tháng trước' : 'Previous month', next: vi ? 'Tháng sau' : 'Next month', today: vi ? 'Hôm nay' : 'Today', weekdays: weekdays, months: months };
  }

  function scheduleScreen(ctx) {
    var alive = true, data = null, texts = {}, language = 'en', selected = {}, open = {}, channel = 'phone', contactValue = '', sending = false, state = 'loading';
    function t(key, slots) { return fill(texts[key] || '', slots); }
    function shareText(value) {
      var names = (data.share_with || []).join(', ');
      if (names) return t('schedule_share_note', { names: names, contact: value || '' });
      // no name to show: drop the part after the colon instead of leaving "...with that person: ."
      return fill((texts.schedule_share_note || '').replace(/\s*[:：]\s*\{names\}/, ''), { contact: value || '' });
    }
    function shell(kind, body) { state = kind; ctx.el.innerHTML = '<main class="schedule-page" data-schedule-page data-renter data-schedule-state="' + kind + '">' + body + '</main>'; var retry = ctx.el.querySelector('[data-retry]'); if (retry) retry.addEventListener('click', load); var back = ctx.el.querySelector('[data-back-offers]'); if (back) back.addEventListener('click', function () { App.go('/offers/' + ctx.params.id); }); App.refreshChrome(); }
    function groups() { var out = groupByDay(data.slots); (data.slots || []).forEach(function (slot) { if (slot.state === 'free' && slot.selected && selected[slot.slot_at] == null) selected[slot.slot_at] = true; }); return out; }
    function scheduleError(key) { var old = ctx.el.querySelector('[data-schedule-error]'); if (old) old.remove(); var box = root.document.createElement('div'); box.className = 'schedule-error'; box.setAttribute('data-schedule-error', ''); box.setAttribute('role', 'alert'); box.textContent = t(key); var page = ctx.el.querySelector('[data-schedule-page]'); if (page) page.insertBefore(box, page.firstChild); PF.haptic.error(); App.refreshChrome(); }
    function bandState(slots, hours) { var usable = slots.filter(function (slot) { return hours.indexOf(hour(slot.slot_at)) >= 0 && slot.state === 'free'; }); var n = usable.filter(function (slot) { return selected[slot.slot_at]; }).length; return { disabled: !usable.length, pressed: n === 0 ? 'false' : n === usable.length ? 'true' : 'mixed', usable: usable }; }
    function slotChip(slot) { return '<button type="button" class="schedule-slot" data-slot="' + Number(slot.slot_at) + '" data-slot-state="' + slot.state + '" aria-pressed="' + (selected[slot.slot_at] ? 'true' : 'false') + '"' + (slot.state !== 'free' ? ' disabled' : '') + '>' + UI.esc(timeLabel(slot.slot_at, language)) + '</button>'; }
    function chosenSlots() { return Object.keys(selected).filter(function (key) { return selected[key] && (data.slots || []).some(function (slot) { return Number(slot.slot_at) === Number(key) && slot.state === 'free'; }); }).map(Number); }
    function paint() {
      if (!data.summary.homes) { shell('empty', '<div class="schedule-state"><p>' + UI.esc(t('schedule_empty')) + '</p><button class="btn" data-back-offers>' + UI.esc(t('schedule_back')) + '</button></div>'); return; }
      if (data.locked) { shell('locked', '<div class="schedule-state"><p>' + UI.esc(t('schedule_locked')) + '</p></div>'); return; }
      state = 'ready'; var days = groups(), keys = Object.keys(days);
      if (!keys.some(function (day) { return open[day]; })) { var firstFree = keys.filter(function (day) { return days[day].some(function (slot) { return slot.state === 'free'; }); })[0] || keys[0]; if (firstFree) open[firstFree] = true; }
      var lock = '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" width="12" height="12" aria-hidden="true"><rect x="3.5" y="7" width="9" height="6.5" rx="1.5"/><path d="M5.5 7V5.5a2.5 2.5 0 015 0V7"/></svg>';
      var currentDay = keys.filter(function (day) { return open[day]; })[0] || keys[0], currentSlots = days[currentDay] || [], openPartial = false;
      var bands = Object.keys(BANDS).map(function (name) { var s = bandState(currentSlots, BANDS[name]); if (s.pressed === 'mixed') openPartial = true; var chosen = s.usable.filter(function (slot) { return selected[slot.slot_at]; }).length, label = t('schedule_band_' + name) + (s.disabled ? '' : ' ' + chosen + '/' + s.usable.length); return '<button type="button" class="schedule-band" data-band="' + name + '" aria-pressed="' + s.pressed + '" aria-label="' + UI.esc(label) + '"' + (s.disabled ? ' disabled' : '') + '>' + (s.disabled ? lock : '<span class="schedule-band__n">' + chosen + '/' + s.usable.length + '</span>') + '</button>'; }).join('');
      var groupsHtml = Object.keys(BANDS).map(function (name) { var inBand = currentSlots.filter(function (slot) { return BANDS[name].indexOf(hour(slot.slot_at)) >= 0; }); if (!inBand.length) return ''; return '<div class="schedule-hrow"><span class="schedule-hrow__l">' + UI.esc(t('schedule_band_' + name)) + '</span><div class="schedule-slots">' + inBand.map(slotChip).join('') + '</div></div>'; }).join('');
      var stray = currentSlots.filter(function (slot) { return !Object.keys(BANDS).some(function (name) { return BANDS[name].indexOf(hour(slot.slot_at)) >= 0; }); });
      var rows = '<button type="button" class="schedule-day-picker" data-schedule-day-open>' + UI.esc(currentSlots.length ? dayText(currentSlots[0].slot_at, language) : currentDay) + ' ›</button>';
      var detail = '<section class="schedule-detail" data-detail-day="' + currentDay + '"><h2>' + UI.esc(currentSlots.length ? dayText(currentSlots[0].slot_at, language) + ' · ' + t('schedule_open_hours') : '') + '</h2><div class="schedule-bands">' + bands + '</div>' + groupsHtml + (stray.length ? '<div class="schedule-hrow"><div class="schedule-slots">' + stray.map(slotChip).join('') + '</div></div>' : '') + '@@LEGEND@@</section>';
      /* RENTERFIX3 B7: a locked hour on the open day gets its reason on the page (the 4 hour notice) */
      var openSlots = keys.filter(function (day) { return open[day]; }).reduce(function (all, day) { return all.concat(days[day]); }, []);
      var lockedNote = openSlots.some(function (slot) { return slot.state === 'too_soon'; }) && t('schedule_locked_note') ?
        '<p class="schedule-locked-note" data-locked-note>' + UI.esc(t('schedule_locked_note')) + '</p>' : '';
      detail = detail.replace('@@LEGEND@@', legend(t, openPartial) + lockedNote);
      var matrixHead = '<div class="schedule-mhead" aria-hidden="true"><span></span>' + Object.keys(BANDS).map(function (name) { return '<span>' + UI.esc(t('schedule_band_' + name)) + '</span>'; }).join('') + '<span></span></div>';
      var channels = ['phone', 'zalo', 'whatsapp', 'telegram'].map(function (name) { return '<button type="button" data-channel="' + name + '" class="' + (channel === name ? 'is-on' : '') + '">' + UI.esc(t('channel_' + name)) + '</button>'; }).join('');
      var telegramFallback = channel === 'telegram' && !contactValue && data.telegram_contact;
      var contactPlaceholder = telegramFallback ? data.telegram_contact : t('schedule_contact_placeholder');
      var contactMode = channel === 'telegram' ? 'text' : 'tel';
      var contactAutocomplete = channel === 'telegram' ? 'username' : 'tel';
      var contactShown = contactValue || (channel === 'telegram' ? '' : (data.shared_phone || ''));
      var accountNote = telegramFallback ? '<p data-telegram-contact>' + UI.esc(t('schedule_telegram_account', { name: data.telegram_contact })) + '</p>' : '';
      var contact = data.contact ? '<div class="schedule-contact-card"><p class="schedule-masked">' + UI.esc(data.contact) + '</p><p>' + UI.esc(t('schedule_contact_note')) + '</p></div>' : '<div class="schedule-contact-card"><div class="schedule-channels">' + channels + '</div><label><span>' + UI.esc(t('schedule_contact')) + '</span><input class="input" data-contact-input autocomplete="' + contactAutocomplete + '" inputmode="' + contactMode + '" value="' + UI.esc(contactShown) + '" placeholder="' + UI.esc(contactPlaceholder) + '"></label>' + accountNote + '<p>' + UI.esc(t('schedule_contact_note')) + '</p>' + (PF.canRequestContact() ? '<button type="button" class="btn schedule-share-phone" data-share-phone>' + UI.esc(t('schedule_share_phone')) + '</button>' : '') + '</div>';
      var homeRows = (data.homes || []).map(function (home) { var photo = home.thumb ? '<img src="' + UI.esc(home.thumb) + '" alt="">' : '<span class="schedule-home__photo" data-photo-empty aria-hidden="true">⌂</span>'; return '<article class="schedule-home' + (data.focus_home === home.key ? ' is-focus' : '') + '" data-schedule-home="' + UI.esc(home.key) + '"' + (data.focus_home === home.key ? ' data-schedule-focus' : '') + '>' + photo + '<div><strong>' + UI.esc(home.title) + '</strong><b>' + UI.esc(home.price_text || '') + '</b><small>' + UI.esc(home.broker_name || '') + '</small></div></article>'; }).join('');
      var homesBlock = homeRows ? '<section class="schedule-homes-card"><div class="schedule-homes">' + homeRows + '</div></section>' : '';
      var bookedLink = ((data.bookings || []).length || data.has_waiting) ? '<a class="schedule-contacts-link schedule-booked-link" href="/v2/booked/' + UI.esc(ctx.params.id) + '" data-go="/booked/' + UI.esc(ctx.params.id) + '" data-booked-link>' + UI.esc(t('schedule_booked_link')) + ' ›</a>' : '';
      var contactsLink = data.contact ? '<a class="schedule-contacts-link" href="/v2/contacts/' + UI.esc(ctx.params.id) + '" data-go="/contacts/' + UI.esc(ctx.params.id) + '" data-contacts-link>' + UI.esc(t('contacts_link')) + ' ›</a>' : '';
      var thumbList = (data.homes || []).filter(function (home) { return home.thumb; }).slice(0, 3), thumbs = thumbList.length ? '<span class="schedule-thumbs" aria-hidden="true">' + thumbList.map(function (home) { return '<img src="' + UI.esc(home.thumb) + '" alt="">'; }).join('') + '</span>' : '';
      var noteValue = contactShown || (channel === 'telegram' ? data.telegram_contact : '') || data.contact || '';
      shell('ready', '<header class="schedule-head"><div class="schedule-head__top">' + thumbs + '<h1>' + UI.esc(t('schedule_title')) + '</h1></div><div class="schedule-strip" data-schedule-count><b>' + chosenSlots().length + '</b><span class="schedule-strip__t"><small>' + UI.esc(t('schedule_hours_picked')) + '</small><span class="schedule-pill">' + UI.esc(summaryText(t, data.summary.homes, data.summary.brokers)) + '</span></span></div>' + (contactsLink || bookedLink ? '<div class="schedule-links">' + contactsLink + bookedLink + '</div>' : '') + '</header><div class="schedule-days">' + matrixHead + rows + detail + '</div>' + homesBlock + '<section class="schedule-contact"><h2>' + UI.esc(t('schedule_contact')) + '</h2>' + contact + '</section><p class="schedule-bottom-note">' + UI.esc(t('schedule_subtitle')) + '</p><p class="schedule-share-note" data-share-note><svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" width="16" height="16" aria-hidden="true"><circle cx="8" cy="8" r="6"/><path d="M8 7.2V11M8 5v.1"/></svg><span data-share-note-text>' + UI.esc(shareText(noteValue)) + '</span></p>');
      (function () { var note = ctx.el.querySelector('[data-share-note]'), page = ctx.el.querySelector('[data-schedule-page]'); if (!note || !page) return; var sync = function () { page.style.setProperty('--share-note-h', note.offsetHeight + 'px'); }; sync(); if (root.ResizeObserver) new root.ResizeObserver(sync).observe(note); })();
      var dayOpen = ctx.el.querySelector('[data-schedule-day-open]'); if (dayOpen) dayOpen.addEventListener('click', function () {
        root.TrueNestDayPicker.open({ today: UI.dayKey(Math.floor(Date.now() / 1000)), min: keys[0], max: keys[keys.length - 1], allowedDays: keys, value: currentDay, labels: pickerLabels(language), onPick: function (day) { open = {}; open[day] = true; paint(); } });
      });
      ctx.el.querySelectorAll('[data-slot]').forEach(function (button) { button.addEventListener('click', function () { var ts = button.getAttribute('data-slot'); selected[ts] = !selected[ts]; PF.haptic.select(); paint(); }); });
      ctx.el.querySelectorAll('[data-band]').forEach(function (button) { button.addEventListener('click', function () { var day = button.closest('[data-detail-day]').getAttribute('data-detail-day'), s = bandState(groups()[day], BANDS[button.getAttribute('data-band')]), turn = s.pressed !== 'true'; s.usable.forEach(function (slot) { selected[slot.slot_at] = turn; }); PF.haptic.select(); paint(); }); });
      ctx.el.querySelectorAll('[data-channel]').forEach(function (button) { button.addEventListener('click', function () { var input = ctx.el.querySelector('[data-contact-input]'), next = button.getAttribute('data-channel'); if (input) contactValue = input.value; if (next === 'telegram' && channel !== 'telegram' && contactValue === data.shared_phone) contactValue = ''; channel = next; paint(); }); });
      var share = ctx.el.querySelector('[data-share-phone]'); if (share) share.addEventListener('click', function () { PF.requestContact(function (ok) { if (!ok) return; share.disabled = true; API.waitForRenterContact(ctx.params.id).then(function (result) { if (!alive) return; data = result; contactValue = result.shared_phone || contactValue; paint(); }, function () { if (alive) { share.disabled = false; } }); }); });
      var input = ctx.el.querySelector('[data-contact-input]'); if (input) { input.addEventListener('input', function () { contactValue = input.value; var note = ctx.el.querySelector('[data-telegram-contact]'); if (note) note.hidden = !!contactValue.trim(); var shareNote = ctx.el.querySelector('[data-share-note-text]'); if (shareNote) shareNote.textContent = shareText(contactValue || (channel === 'telegram' ? data.telegram_contact : '')); (function () { var note = ctx.el.querySelector('[data-share-note]'), page = ctx.el.querySelector('[data-schedule-page]'); if (note && page) page.style.setProperty('--share-note-h', note.offsetHeight + 'px'); })(); App.refreshChrome(); }); input.addEventListener('focus', function () { root.setTimeout(function () { input.scrollIntoView({ block: 'center', behavior: 'smooth' }); }, 120); }); }
    }
    /* RENTERFIX3 B1/B5: expired session in the renter's own language (hub texts), one sentence + one button, like hub and offers. */
    function sessionState() {
      var fb = API.fallbackTexts() || {};
      shell('session', '<section class="renter-state" data-state-block role="status"><span class="renter-state__icon" aria-hidden="true">' + UI.ICON.lock(28) + '</span><h2>' +
        UI.esc(fb.hub_expired || '') + '</h2><button type="button" class="btn" data-open-bot>' + UI.esc(fb.hub_open_bot || '') + '</button></section>');
      var open = ctx.el.querySelector('[data-open-bot]'); if (open) open.addEventListener('click', function () { PF.close(); });
    }
    function load() { shell('loading', UI.skeleton(3)); API.renterSchedule(ctx.params.id, ctx.params.home).then(function (result) { if (alive) { data = result; texts = result.texts || texts; language = result.lang || language; channel = result.contact_channel || channel; contactValue = contactValue || result.shared_phone || ''; paint(); } }, function (error) { if (!alive) return; if (error.status === 401) sessionState(); else shell('error', '<div class="schedule-state"><p>' + UI.esc(t('schedule_error')) + '</p><button class="btn" data-retry>' + UI.esc(t('schedule_retry')) + '</button></div>'); }); }
    function send() { if (sending) return; var slots = chosenSlots(), body = { slots: slots }; var input = ctx.el.querySelector('[data-contact-input]'); if (input) { contactValue = input.value; body.channel = channel; body.contact = contactValue; } sending = true; App.refreshChrome(); API.saveRenterSchedule(ctx.params.id, body).then(function (result) { sending = false; if (result.rebook_refused) scheduleError('schedule_rebook_limit'); else load(); }, function (error) { sending = false; var code = error.data && error.data.error; scheduleError(code === 'no_broker' ? 'schedule_error_no_broker' : code === 'bad_field' ? 'schedule_error_contact' : 'schedule_error_send'); }); }
    API.renterScheduleTexts().then(function (result) { if (alive) { texts = result.texts || {}; load(); } }, load);
    return { buttons: function () { if (state !== 'ready') return {}; var hasSlots = Object.keys(selected).some(function (key) { return selected[key]; }); var missingTelegram = !data.contact && channel === 'telegram' && !String(contactValue || '').trim() && !data.telegram_contact; return { main: { text: t('schedule_send_count', { n: Object.keys(selected).filter(function (key) { return selected[key] && (data.slots || []).some(function (slot) { return Number(slot.slot_at) === Number(key) && slot.state === 'free'; }); }).length }), disabled: !hasSlots || missingTelegram, loading: sending, onClick: send } }; }, destroy: function () { alive = false; } };
  }
  App.route('/schedule/:id', '', scheduleScreen);
  App.route('/schedule/:id/:home', '', scheduleScreen);

  App.route('/pick/:id', '', function (ctx) {
    var alive = true, data = null, texts = {}, language = 'vi', picked = null, sending = false, state = 'loading', contact = null;
    function t(key, slots) { return fill(texts[key] || '', slots); }
    function shell(kind, body) { state = kind; ctx.el.innerHTML = '<main class="schedule-page" data-pick-page data-pick-state="' + kind + '">' + body + '</main>'; var retry = ctx.el.querySelector('[data-retry]'); if (retry) retry.addEventListener('click', load); App.refreshChrome(); }
    function pickError(key) { var old = ctx.el.querySelector('[data-pick-error]'); if (old) old.remove(); var box = root.document.createElement('div'); box.className = 'schedule-error'; box.setAttribute('data-pick-error', ''); box.setAttribute('role', 'alert'); box.textContent = t(key); var page = ctx.el.querySelector('[data-pick-page]'); if (page) page.insertBefore(box, page.firstChild); PF.haptic.error(); App.refreshChrome(); }
    function paint() {
      if (data.status === 'closed') { shell('closed', '<div class="schedule-state"><p>' + UI.esc(t('pick_closed')) + '</p></div>'); return; }
      var free = (data.slots || []).filter(function (slot) { return slot.state === 'free'; });
      if (!free.length && !contact) { shell('empty', '<div class="schedule-state"><p>' + UI.esc(t('pick_empty')) + '</p></div>'); return; }
      if (!picked && free.length) picked = Number(free[0].slot_at);
      var homes = (data.homes || []).map(function (home) { var photo = home.thumb ? '<img src="' + UI.esc(home.thumb) + '" alt="' + UI.esc(t('pick_photo_alt')) + '">' : '<span class="schedule-home__photo" aria-hidden="true">⌂</span>'; var price = UI.fmtPrice(home.price_vnd) || home.price_text || '—'; return '<article class="schedule-home">' + photo + '<div><strong>' + UI.esc(home.title) + '</strong><small>' + UI.esc(home.meta_text || '') + '</small><b>' + UI.esc(price) + '</b></div></article>'; }).join('');
      var groups = groupByDay(data.slots), days = Object.keys(groups).map(function (day) { var slots = groups[day], available = slots.filter(function (slot) { return slot.state === 'free'; }).length; return '<section class="pick-day"><header><strong>' + UI.esc(dayText(slots[0].slot_at, language)) + '</strong><small>' + UI.esc(t('pick_available_count', { n: available })) + '</small></header><div class="schedule-slots">' + slots.map(function (slot) { return '<button type="button" class="schedule-slot" data-slot="' + Number(slot.slot_at) + '" data-slot-state="' + slot.state + '" aria-pressed="' + (picked === Number(slot.slot_at) ? 'true' : 'false') + '"' + (slot.state !== 'free' ? ' disabled' : '') + '>' + UI.esc(timeLabel(slot.slot_at, language)) + '</button>'; }).join('') + '</div></section>'; }).join('');
      var contactCard = contact ? '<div class="pick-contact" data-pick-contact><strong>' + UI.esc(contact.name || '') + '</strong><span>' + UI.esc(contact.contact || '') + '</span></div>' : '';
      shell('ready', '<header class="schedule-head"><h1>' + UI.esc(data.title || '') + '</h1><p>' + UI.esc(t('pick_subtitle')) + '</p></header><section class="pick-section"><h2>' + UI.esc(t('pick_homes_section')) + '</h2><div class="schedule-homes">' + homes + '</div><p class="pick-privacy">◉ ' + UI.esc(t('pick_privacy_note')) + '</p></section><section class="pick-section"><h2>' + UI.esc(t('pick_times_section')) + '</h2>' + days + '<div class="schedule-legend"><span><i class="is-selected"></i>' + UI.esc(t('pick_legend_selected')) + '</span><span><i class="is-busy"></i>' + UI.esc(t('pick_legend_busy')) + '</span></div></section>' + contactCard);
      ctx.el.querySelectorAll('[data-slot]').forEach(function (button) { button.addEventListener('click', function () { picked = Number(button.getAttribute('data-slot')); PF.haptic.select(); paint(); }); });
    }
    function load() { shell('loading', UI.skeleton(3)); API.renterViewing(ctx.params.id).then(function (result) { if (alive) { data = result; paint(); } }, function (error) { if (!alive) return; if (error.status === 401) shell('session', UI.errorState(error, 'lịch xem')); else if (error.status === 404) shell('empty', '<div class="schedule-state"><p>' + UI.esc(t('pick_not_found')) + '</p></div>'); else shell('error', '<div class="schedule-state"><p>' + UI.esc(t('schedule_error')) + '</p><button class="btn" data-retry>' + UI.esc(t('pick_retry')) + '</button></div>'); }); }
    function confirm() { if (!picked || sending) return; sending = true; App.refreshChrome(); var agreed = {}, ids = []; (data.homes || []).forEach(function (home) { if (home.listing_id) ids.push(home.listing_id); if (home.listing_id && home.agree_price_vnd) agreed[home.listing_id] = home.agree_price_vnd; }); API.confirmRenterViewing(ctx.params.id, picked, agreed, ids).then(function (result) { sending = false; contact = result; paint(); }, function (error) { sending = false; if (error.status === 409) { picked = null; load(); } else pickError('pick_error_confirm'); }); }
    function decline() { PF.confirm(t('pick_decline_confirm'), function (ok) { if (ok) API.declineRenterViewing(ctx.params.id).then(load, function () { pickError('pick_error_decline'); }); }); }
    API.renterScheduleTexts('vi').then(function (result) { if (alive) { texts = result.texts || {}; load(); } }, load);
    return { buttons: function () { var buttons = {}; if ((state === 'ready' || state === 'empty') && !contact) buttons.secondary = { text: t('pick_decline'), destructive: true, onClick: decline }; if (state === 'ready' && picked && !contact) buttons.main = { text: t('pick_confirm', { date: fullLabel(picked, language) }), loading: sending, onClick: confirm }; return buttons; }, destroy: function () { alive = false; } };
  });
})(window);
