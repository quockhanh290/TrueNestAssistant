/* TrueNest v3 - KHACH THUE: Lich da dat (/booked/:id) va Ai co so cua ban (/contacts/:id), mau 28/11 man 09 + 10.
 * Logic + API giu nguyen v2 pages-booked.js / pages-contacts.js; chi doi khung ve. Goi dien qua UI.bindCalls / PF.openTel. */
(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI, R = root.TrueNestR3;
  var esc = R.esc, ic = R.ic, fill = R.fill;
  var ZONE = 'Asia/Ho_Chi_Minh';
  var LOCALES = { vi: 'vi-VN', en: 'en-GB', ru: 'ru-RU', zh: 'zh-CN', ko: 'ko-KR' };

  function parts(ts, lang, opts) {
    var out = {};
    new Intl.DateTimeFormat(LOCALES[lang] || LOCALES.en, Object.assign({ timeZone: ZONE, hourCycle: 'h23' }, opts))
      .formatToParts(new Date(Number(ts) * 1000)).forEach(function (p) { out[p.type] = p.value; });
    return out;
  }
  /** Gio lon + ngay co thu (gio Da Nang). */
  function slot(ts, lang) {
    var p = parts(ts, lang, { hour: '2-digit', minute: '2-digit' });
    var d = lang === 'en' ? UI.enDay(ts) : (function () {
      var q = parts(ts, lang, { weekday: 'long', day: '2-digit', month: '2-digit' });
      return (q.weekday ? q.weekday.charAt(0).toUpperCase() + q.weekday.slice(1) + ', ' : '') + q.day + '/' + q.month;
    })();
    return { time: p.hour + ':' + p.minute, day: d };
  }
  function shortStamp(ts, lang, weekday) {
    if (ts == null) return '—';
    if (lang === 'en') return weekday ? UI.enDay(ts) : UI.enStamp(ts);
    var p = parts(ts, lang, { weekday: weekday ? 'short' : undefined, day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });
    return weekday ? p.weekday + ' ' + p.day + '/' + p.month : p.hour + ':' + p.minute + ', ' + p.day + '/' + p.month;
  }
  function thumb(home, cls) {
    return '<span class="' + (cls || 'r3-mini__ph') + '">' + (home && home.thumb ? '<img src="' + esc(home.thumb) + '" alt="" loading="lazy">' :
      '<span class="r3-nophoto" data-photo-empty>' + ic('home', '', 18) + '</span>') + '</span>';
  }

  App.route('/booked/:id', '', function (ctx) {
    var alive = true, texts = {}, language = 'en', data = null, state = 'loading';
    function t(key, slots) { return fill(texts[key] || '', slots); }
    function fb() { return API.fallbackTexts ? API.fallbackTexts() || {} : {}; }
    function title() { return t('booked_title') || fb().booked_title || ''; }
    function shell(kind, body) {
      state = kind;
      ctx.el.innerHTML = R.page('data-booked-page data-booked-state="' + kind + '"', body, title());
      R.bindState(ctx.el, function () { load(); });
      var go = ctx.el.querySelector('[data-go-schedule]');
      if (go) go.addEventListener('click', function () { App.go('/schedule/' + ctx.params.id); });
      App.refreshChrome();
    }
    function cancel(key) {
      PF.confirm(t('schedule_cancel_confirm'), function (ok) {
        if (!ok) return;
        API.cancelRenterBooking(ctx.params.id, key).then(function () { PF.haptic.success(); load(true); }, function () {
          if (!alive) return;
          var box = ctx.el.querySelector('[data-booked-error]');
          if (box) { box.hidden = false; box.querySelector('span').textContent = t('schedule_error_send'); }
          PF.haptic.error();
        });
      });
    }
    function pack(tips) {
      if (!tips) return '';
      var qs = (tips.questions || []);
      return '<div class="r3-sech"><span>' + esc(String(tips.questions_head || '').replace(/:$/, '')) + '</span>' +
        (qs.length > 3 ? '<button type="button" class="r3-link" data-pack-more>' + esc(t('booked_pack_more')) + '</button>' : '') + '</div>' +
        '<div class="r3-card" data-pack><ol class="r3-ol">' + qs.map(function (q, i) {
        return '<li data-pack-question' + (i >= 3 ? ' hidden' : '') + '>' + esc(q) + '</li>';
      }).join('') + '</ol></div>' +
        ((tips.checks || []).length ? R.sech(t('booked_pack_checks')) + '<div class="r3-card">' + tips.checks.map(function (c) {
          return '<div class="r3-chk" data-pack-check>' + ic('check') + '<span>' + esc(c) + '</span></div>';
        }).join('') + '</div>' : '');
    }
    function card(item, index) {
      var s = slot(item.slot_at, language), first = index === 0;
      return '<article class="r3-card r3-mt8" data-booking="' + esc(item.key) + '"' + (first ? ' data-q="main"' : '') + '>' +
        '<div class="r3-pricebar r3-pricebar--flush"><div><div class="r3-price" data-booking-time>' + esc(s.time) + '</div><div class="r3-req__t">' + esc(s.day) + '</div></div>' +
        '<span class="r3-st r3-st--open">' + ic('check', '', 14) + esc(t('booked_confirmed') || t('contacts_active')) + '</span></div>' +
        '<div class="r3-req r3-split">' + R.avatar(item.broker_name) + '<span class="r3-req__b"><span class="r3-req__t">' + esc(item.broker_name) + '</span>' +
        '<span class="r3-mono">' + esc(item.broker_phone || '') + '</span></span>' +
        (first ? '' : '<button type="button" class="r3-ob r3-ob--sm" data-call="' + esc(item.broker_phone) + '">' + ic('phone') + esc(t('booked_call')) + '</button>') + '</div>' +
        (first ? '' : '<button type="button" class="r3-link r3-danger" data-cancel-booking="' + esc(item.key) + '">' + esc(t('booked_cancel')) + '</button>') +
        '</article>' + homes(item.homes || []);
    }
    /* Mau 09: can se xem la nhom rieng duoi the gio, gia ben phai. */
    function homes(list) {
      if (!list.length) return '';
      return R.sech(t('contacts_homes_n', { n: list.length })) + '<div class="r3-grp" data-booking-homes>' + list.map(function (home) {
        return '<div class="r3-lr" data-booking-home="' + esc(home.key || '') + '">' + thumb(home, 'r3-lr__ph') +
          '<span class="r3-lr__b"><span class="r3-lr__l1">' + esc(home.title) + '</span></span>' +
          '<span class="r3-lr__side"><span class="r3-lr__pr">' + esc(home.price_text || '') + '</span></span></div>';
      }).join('') + '</div>';
    }
    function paint() {
      if (data.ended) { shell('locked', R.state('empty', { title: t('schedule_locked') })); return; }
      var bookings = data.bookings || [], waiting = data.waiting || [];
      if (!bookings.length && !waiting.length) {
        shell('empty', R.state('empty', { title: t('booked_empty_title'), body: t('booked_empty_body') }).replace('</section>',
          '<button type="button" class="r3-btn" data-go-schedule>' + esc(t('booked_go_schedule')) + '</button></section>'));
        return;
      }
      var waitRows = waiting.map(function (item) {
        return '<div class="r3-row r3-row--info" data-waiting="' + esc(item.key) + '">' + thumb(item) + '<span class="r3-row__b"><span class="r3-row__t">' +
          esc(item.broker_name) + '</span><span class="r3-row__s">' + esc(t('booked_waiting_line', { homes: item.homes_count, n: item.sent_count })) + '</span></span>' +
          '<span class="r3-st r3-st--soon">' + ic('clock', '', 14) + '</span></div>';
      }).join('');
      var head = bookings.length ? '' : '<p class="r3-lede" data-q="main">' + esc(t('booked_subtitle_waiting')) + '</p>';
      shell('ready', '<div class="r3-banner r3-banner--err" data-booked-error role="alert" hidden>' + ic('alert', '', 18) + '<span></span></div>' + head +
        bookings.map(card).join('') + pack(bookings.length ? data.viewing_tips : null) +
        (waitRows ? R.sech(t('booked_waiting_title')) + '<div class="r3-grp r3-grp--img">' + waitRows + '</div>' : ''));
      ctx.el.querySelectorAll('[data-cancel-booking]').forEach(function (b) { b.addEventListener('click', function () { cancel(b.getAttribute('data-cancel-booking')); }); });
      var more = ctx.el.querySelector('[data-pack-more]');
      if (more) more.addEventListener('click', function () {
        ctx.el.querySelectorAll('[data-pack-question]').forEach(function (q) { q.hidden = false; });
        more.remove(); PF.haptic.select();
      });
    }
    function load(quiet) {
      if (quiet !== true) shell('loading', R.state('loading'));
      API.renterBooked(ctx.params.id).then(function (result) {
        if (!alive) return;
        data = result; texts = result.texts || texts; language = result.lang || language; paint();
      }, function (error) {
        if (!alive) return;
        if (error.status === 401) shell('expired', R.state('expired', { title: fb().hub_expired || t('booked_session_title'), action: fb().hub_open_bot || '', actionKind: 'open' }));
        else shell('error', R.state('error', { title: t('schedule_error'), action: t('schedule_retry'), actionKind: 'retry' }));
      });
    }
    UI.bindCalls(ctx.el);
    API.renterScheduleTexts().then(function (result) { if (alive) { texts = result.texts || {}; load(); } }, function () { if (alive) load(); });
    return {
      buttons: function () {
        var first = state === 'ready' && data && (data.bookings || [])[0];
        if (!first) return {};
        /* Hai nut toi da (luat A3): Goi moi gioi (chinh) + Khong di duoc (phu) cho lich gan nhat. */
        return {
          secondary: { text: t('booked_cancel'), onClick: function () { cancel(first.key); } },
          main: { text: t('booked_call') + (first.broker_name ? ' ' + first.broker_name : ''), onClick: function () {
            PF.haptic.tap();
            if (!UI.callPhone(first.broker_phone)) UI.toast(first.broker_phone || '');
          } }
        };
      },
      destroy: function () { alive = false; }
    };
  });

  App.route('/contacts/:id', '', function (ctx) {
    var alive = true, texts = {}, language = 'en';
    function t(key, slots) { return fill(texts[key] || '', slots); }
    function shell(kind, body) {
      ctx.el.innerHTML = R.page('data-contacts-page data-contacts-state="' + kind + '"', body, t('contacts_title'));
      R.bindState(ctx.el, load);
      App.refreshChrome();
    }
    function cap(text) { text = String(text || ''); return text.charAt(0).toUpperCase() + text.slice(1); }
    function countKey(count) {
      var n = Math.abs(Number(count)), m10 = n % 10, m100 = n % 100, kind = 'contacts_count';
      if (language === 'en') { if (n === 1) kind += '_one'; }
      else if (language === 'ru') { if (m10 === 1 && m100 !== 11) kind += '_one'; else if (m10 >= 2 && m10 <= 4 && (m100 < 12 || m100 > 14)) kind += '_few'; }
      return texts[kind] ? kind : 'contacts_count';
    }
    function row(item) {
      var held = item.held === true, homes = item.homes || [];
      var names = homes.map(function (h) { return h.title; }).filter(Boolean).join(' · ') || '—';
      var when = item.slot_at == null ? '—' : shortStamp(item.slot_at, language, true);
      var time = item.slot_at == null ? '—' : parts(item.slot_at, language, { hour: '2-digit', minute: '2-digit' });
      var stateText = t('contacts_' + item.state) || (held ? t('contacts_held') : '');
      var tone = !held ? 'rented' : item.state === 'booked' || item.state === 'active' ? 'open' : 'soon';
      return '<div class="r3-row r3-row--top" data-contact-row="' + esc(item.key) + '" data-contact-state="' + esc(item.state) + '" data-contact-held="' + (held ? 'yes' : 'no') + '">' +
        R.avatar(item.broker_name) + '<span class="r3-row__b"><span class="r3-row__t" data-contact-name>' + esc(item.broker_name) + '</span>' +
        '<span class="r3-row__s" data-contact-homes>' + esc(names) + '</span>' +
        '<span class="r3-mono r3-mono--s" data-contact-slot>' + esc(t('contacts_viewing', { homes: t('contacts_homes_n', { n: homes.length }), when: when, time: time.hour ? time.hour + ':' + time.minute : '—' })) + '</span>' +
        '<span class="r3-mono r3-mono--s" data-contact-received>' + esc(item.released_at == null ? '—' : t('contacts_received', { at: shortStamp(item.released_at, language, false) })) + '</span>' +
        (Number(item.liked) > 0 ? '<span class="r3-row__s" data-contact-liked>' + esc(t('contacts_liked', { n: item.liked })) + '</span>' : '') +
        '<span class="r3-tags">' + (held ? '' : '<span class="r3-st r3-st--rented" data-contact-removed>' + esc(t('contacts_removed')) + '</span>') +
        (stateText ? '<span class="r3-st r3-st--' + tone + '" data-contact-chip>' + esc(stateText) + '</span>' : '') +
        (item.channel && t('channel_' + item.channel) ? '<span class="r3-st r3-st--rented" data-contact-channel>' + esc(t('channel_' + item.channel)) + '</span>' : '') +
        (Number(item.reopen_count) > 0 ? '<span class="r3-st r3-st--soon" data-contact-reopen>' + esc(t('contacts_reopened', { n: item.reopen_count })) + '</span>' : '') +
        '</span></span></div>';
    }
    function paint(data) {
      texts = data.texts || texts; language = data.lang || language;
      if (!data.items || !data.items.length) { shell('empty', R.state('empty', { title: t('contacts_empty_title'), body: t('contacts_empty_body') })); return; }
      var held = data.items.filter(function (i) { return i.held === true; }), gone = data.items.filter(function (i) { return i.held !== true; });
      shell('ready', '<div class="r3-card r3-mt8" data-q="main"><div class="r3-big"><b data-contacts-count>' + esc(data.count) + '</b><span>' + esc(t(countKey(data.count))) + '</span></div>' +
        (data.contact ? '<div class="r3-req r3-split" data-contacts-phone>' + ic('phone', 'r3-row__ic') + '<span class="r3-req__b"><span class="r3-req__s">' + esc(t('contacts_own_number')) +
          '</span><span class="r3-mono">' + esc(data.contact) + '</span></span></div>' : '') + '</div>' +
        (data.ended ? '<p class="r3-note" data-contacts-ended>' + ic('lock') + '<span>' + esc(t('contacts_ended')) + '</span></p>' : '') +
        (held.length ? R.sech(cap(t('contacts_held'))) + '<div class="r3-grp">' + held.map(row).join('') + '</div>' : '') +
        (gone.length ? R.sech(cap(t('contacts_kept'))) + '<div class="r3-grp">' + gone.map(row).join('') + '</div>' : '') +
        '<p class="r3-note" data-contacts-hint>' + ic('lock') + '<span>' + esc(t('contacts_hint')) + '</span></p>' +
        (!data.ended ? '<div class="r3-grp r3-mt12">' + R.navRow({ icon: 'calendar', title: t('contacts_booked_link'), go: '/booked/' + data.request, attrs: 'data-contacts-booked' }) + '</div>' : ''));
    }
    function load() {
      shell('loading', R.state('loading'));
      API.renterContacts(ctx.params.id).then(function (data) { if (alive) paint(data); }, function (error) {
        if (!alive) return;
        if (error.status === 401) shell('expired', R.state('expired', { title: t('contacts_session_title'), body: t('contacts_session_body'),
          action: (API.fallbackTexts && (API.fallbackTexts() || {}).hub_open_bot) || '', actionKind: 'open' }));
        else shell('error', R.state('error', { title: t('contacts_error_title'), body: t('contacts_error_body'), action: t('contacts_retry'), actionKind: 'retry' }));
      });
    }
    API.renterScheduleTexts().then(function (result) { texts = result.texts || {}; load(); }, load);
    return { buttons: function () { return {}; }, destroy: function () { alive = false; } };
  });
})(window);
