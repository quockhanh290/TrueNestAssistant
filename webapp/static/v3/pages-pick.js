/* TrueNest v3 N5: Chốt giờ xem (/pick/:id) - màn của MÔI GIỚI (bot gửi liên kết, máy chủ kiểm role = broker).
 * Dữ liệu (GET /api/renter/schedule-texts/<vi|en> theo ngôn ngữ môi giới tn3.lang, GET /api/renter-viewing/<id>), mặc định khung trống đầu tiên, chốt giờ, từ chối nhờ khách chọn lại,
 * các trạng thái đóng / hết khung / 404 / 409 tải lại: chép đúng từ v2. Mọi chữ lấy từ texts máy chủ.
 * Chỉ đổi khung sang v3 (khung trang v3-page). Nút đáy: chính "pick_confirm", phụ "pick_decline" (nút phụ thường, QA1 Q22; chỉ khi có việc để làm: 404 và lỗi mạng không có nút). Dữ liệu chỉ qua TrueNestAPI. */
(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI, U3 = root.TrueNestUI3;
  /* BROKER-EN 10/12: ngôn ngữ theo môi giới (tn3.lang), không theo Telegram của người xem; tiếng Anh dùng en-GB để ngày đứng trước tháng (10 Dec), giờ 24 tiếng. */
  var EN_ = !!(UI.lang && UI.lang() === 'en'), T = UI.T;
  var ZONE = 'Asia/Ho_Chi_Minh', LOCALE = EN_ ? 'en-GB' : 'vi-VN', MONTH = EN_ ? 'short' : '2-digit';

  function fill(value, slots) { return String(value || '').replace(/\{([^}]+)\}/g, function (_, key) { return slots && slots[key] != null ? String(slots[key]) : ''; }); }
  function dateKey(ts) {
    var out = {};
    new Intl.DateTimeFormat('en-CA', { timeZone: ZONE, year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(new Date(Number(ts) * 1000)).forEach(function (p) { out[p.type] = p.value; });
    return out.year + '-' + out.month + '-' + out.day;
  }
  function dayText(ts) { return new Intl.DateTimeFormat(LOCALE, { timeZone: ZONE, weekday: 'short', day: '2-digit', month: MONTH }).format(new Date(Number(ts) * 1000)); }
  function timeLabel(ts) { return new Intl.DateTimeFormat(LOCALE, { timeZone: ZONE, hour: '2-digit', minute: '2-digit' }).format(new Date(Number(ts) * 1000)); }
  /* QA1 Q22: chữ nút chính ngắn (giờ + ngày/tháng, bỏ thứ) để nằm một dòng khi có nút phụ bên cạnh (khung 390). */
  function fullLabel(ts) { return timeLabel(ts) + ' ' + new Intl.DateTimeFormat(LOCALE, { timeZone: ZONE, day: '2-digit', month: MONTH }).format(new Date(Number(ts) * 1000)); }
  function groupByDay(slots) { var out = {}; (slots || []).forEach(function (slot) { (out[dateKey(slot.slot_at)] = out[dateKey(slot.slot_at)] || []).push(slot); }); return out; }

  App.route('/pick/:id', '', function (ctx) {
    var alive = true, data = null, texts = {}, picked = null, sending = false, state = 'loading', contact = null;
    function t(key, slots) { return fill(texts[key] || '', slots); }
    function shell(kind, body) {
      state = kind;
      ctx.el.innerHTML = '<div class="tn-page v3-page v3-pick"><h1 class="sr-only">' + UI.esc(T('Chốt giờ xem')) + '</h1><main class="schedule-page" data-pick-page data-pick-state="' + kind + '">' + body + '</main></div>';
      var retry = ctx.el.querySelector('[data-retry]'); if (retry) retry.addEventListener('click', load);
      App.refreshChrome();
    }
    function pickError(key) {
      var old = ctx.el.querySelector('[data-pick-error]'); if (old) old.remove();
      var box = root.document.createElement('div'); box.className = 'schedule-error'; box.setAttribute('data-pick-error', ''); box.setAttribute('role', 'alert'); box.textContent = t(key);
      var page = ctx.el.querySelector('[data-pick-page]'); if (page) page.insertBefore(box, page.firstChild);
      PF.haptic.error(); App.refreshChrome();
    }
    function paint() {
      if (data.status === 'closed') { shell('closed', '<div class="schedule-state"><p>' + UI.esc(t('pick_closed')) + '</p></div>'); return; }
      var free = (data.slots || []).filter(function (slot) { return slot.state === 'free'; });
      if (!free.length && !contact) { shell('empty', '<div class="schedule-state"><p>' + UI.esc(t('pick_empty')) + '</p></div>'); return; }
      if (!picked && free.length) picked = Number(free[0].slot_at);
      var homes = (data.homes || []).map(function (home) {
        var photo = home.thumb ? '<img src="' + UI.esc(home.thumb) + '" alt="' + UI.esc(t('pick_photo_alt')) + '">' : '<span class="schedule-home__photo" aria-hidden="true">⌂</span>';
        var price = UI.fmtPrice(home.price_vnd) || (EN_ ? UI.moneyEn(home.price_text || '') : home.price_text) || '—';
        return '<article class="schedule-home">' + photo + '<div><strong>' + UI.esc(EN_ ? UI.titleText(home.title) : home.title) + '</strong><small>' + UI.esc(EN_ ? UI.bed(home.meta_text || '') : (home.meta_text || '')) + '</small><b>' + UI.esc(price) + '</b></div></article>';
      }).join('');
      var groups = groupByDay(data.slots), days = Object.keys(groups).map(function (day) {
        var slots = groups[day], available = slots.filter(function (slot) { return slot.state === 'free'; }).length;
        return '<section class="pick-day"><header><strong>' + UI.esc(dayText(slots[0].slot_at)) + '</strong><small>' + UI.esc(t('pick_available_count', { n: available })) + '</small></header><div class="schedule-slots">' +
          slots.map(function (slot) {
            return '<button type="button" class="schedule-slot v3-chip v3-slot' + (picked === Number(slot.slot_at) ? ' is-on' : '') + '" data-slot="' + Number(slot.slot_at) + '" data-slot-state="' + slot.state + '" aria-pressed="' + (picked === Number(slot.slot_at) ? 'true' : 'false') + '"' + (slot.state !== 'free' ? ' disabled' : '') + '>' + UI.esc(timeLabel(slot.slot_at)) + '</button>';
          }).join('') + '</div></section>';
      }).join('');
      var contactCard = contact ? '<div class="pick-contact" data-pick-contact><strong>' + UI.esc(contact.name || '') + '</strong><span>' + UI.esc(contact.contact || '') + '</span></div>' : '';
      shell('ready', '<header class="schedule-head"><h1 class="v3-h1">' + UI.esc(EN_ && texts.pick_title ? t('pick_title', { n: (data.homes || []).length }) : (data.title || '')) + '</h1><p>' + UI.esc(t('pick_subtitle')) + '</p></header><section class="pick-section"><h2>' + UI.esc(t('pick_homes_section')) + '</h2><div class="schedule-homes">' + homes + '</div><p class="pick-privacy">◉ ' + UI.esc(t('pick_privacy_note')) + '</p></section><section class="pick-section"><h2>' + UI.esc(t('pick_times_section')) + '</h2>' + days + '<div class="schedule-legend"><span><i class="is-selected"></i>' + UI.esc(t('pick_legend_selected')) + '</span><span><i class="is-busy"></i>' + UI.esc(t('pick_legend_busy')) + '</span></div></section>' + contactCard);
    }
    function load() {
      shell('loading', UI.skeleton(3));
      API.renterViewing(ctx.params.id).then(function (result) { if (alive) { data = result; paint(); } }, function (error) {
        if (!alive) return;
        if (error.status === 401) shell('session', U3.fix(UI.errorState(error, 'lịch xem')));
        else if (error.status === 404) shell('notfound', '<div class="schedule-state"><p>' + UI.esc(t('pick_not_found')) + '</p></div>');
        else shell('error', UI.msg('alert', T('Không tải được {what}', { what: T('lịch xem') }), UI.esc(t('schedule_error') || UI.errorText(error)), '<button type="button" class="tn-btn" data-retry>' + UI.esc(t('pick_retry') || T('Thử lại')) + '</button>', 'alert'));
      });
    }
    function confirm() {
      if (!picked || sending) return;
      sending = true; App.refreshChrome();
      var agreed = {}, ids = [];
      (data.homes || []).forEach(function (home) { if (home.listing_id) ids.push(home.listing_id); if (home.listing_id && home.agree_price_vnd) agreed[home.listing_id] = home.agree_price_vnd; });
      API.confirmRenterViewing(ctx.params.id, picked, agreed, ids).then(function (result) { sending = false; PF.haptic.success(); contact = result; paint(); }, function (error) {
        sending = false; PF.haptic.error();
        if (error.status === 409) { picked = null; load(); } else pickError('pick_error_confirm');
      });
    }
    function decline() { PF.confirm(t('pick_decline_confirm'), function (ok) { if (ok) API.declineRenterViewing(ctx.params.id).then(function () { PF.haptic.success(); load(); }, function () { PF.haptic.error(); pickError('pick_error_decline'); }); }); }
    ctx.el.addEventListener('click', function (ev) {
      var b = ev.target.closest('[data-slot]');
      if (!b || b.disabled || !data) return;
      picked = Number(b.getAttribute('data-slot')); PF.haptic.select(); paint();
    });
    shell('loading', UI.skeleton(3));
    API.renterScheduleTexts(EN_ ? 'en' : 'vi').then(function (result) { if (alive) { texts = result.texts || {}; load(); } }, load);
    return {
      buttons: function () {
        var buttons = {};
        if ((state === 'ready' || state === 'empty') && !contact) buttons.secondary = { text: t('pick_decline'), onClick: decline };
        if (state === 'ready' && picked && !contact) buttons.main = { text: t('pick_confirm', { date: fullLabel(picked) }), loading: sending, onClick: confirm };
        return buttons;
      },
      destroy: function () { alive = false; }
    };
  });
})(window);
