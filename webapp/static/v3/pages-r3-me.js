/* TrueNest v3 khach thue - nhom (a): /me, /me/language, /me/privacy, /me/profile (mau 01-04, Khanh duyet 28/11).
 * Cung du lieu, cung lenh API va cung hanh vi voi v2/pages-me.js + v2/pages-profile.js; chi doi giao dien.
 * Nap TRUOC v2/pages-me.js nen route v3 thang route cung ten. */
(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, R = root.TrueNestR3;
  var esc = R.esc;
  var PICK_KEY = 'tn.me.request';   /* tuy chon giao dien: ma yeu cau dang chon, khong phai du lieu */
  function remembered() { return PF.prefGet(PICK_KEY) || ''; }
  function forget() { PF.prefSet(PICK_KEY, ''); }
  var LANGUAGE_NAMES = { vi: 'Tiếng Việt', en: 'English', ru: 'Русский', zh: '中文', ko: '한국어' };
  var ROW_ICON = { offers: 'home', schedule: 'calendar', request: 'doc', kho: 'building', privacy: 'lock' };
  var TODAY_ICON = { viewing: 'calendar', debrief: 'messageCircle', review: 'user', keep: 'bookmark', new_offers: 'home', kho: 'building' };

  function goRows(el) {
    el.querySelectorAll('[data-go]').forEach(function (row) {
      row.addEventListener('click', function () { App.go(row.getAttribute('data-go')); });
    });
  }

  /* ---------------- /me: trang chinh cua khach ---------------- */
  App.route('/me', '', function (ctx) {
    var alive = true, data = { texts: {} }, wanted = String((ctx.query || {}).request || '') || remembered(), loaded = false;
    function paintState(kind) {
      var t = data.texts || {};
      var body = kind === 'loading' ? R.state('loading') :
        kind === 'empty' ? R.state('empty', { title: t.hub_empty_title, body: t.hub_empty_body, action: t.hub_create ? '' : t.hub_open_bot, actionKind: 'open' }) :
        kind === 'error' ? R.state('error', { title: t.hub_error, body: t.hub_error_body, action: t.hub_retry, actionKind: 'retry' }) :
        R.state('expired', { title: t.hub_expired, action: t.hub_open_bot, actionKind: 'open' });
      if (kind === 'empty' && t.hub_create) body += '<div class="r3-hubact" data-me-actions><button type="button" class="r3-btn" data-me-create data-go="/request/new">' + esc(t.hub_create) + '</button>' +
        '<button type="button" class="r3-btn r3-btn--line" data-open-bot>' + esc(t.hub_open_bot) + '</button></div>';
      if (kind === 'empty') body += '<div class="r3-grp r3-mt16" data-me-nav>' + R.navRow({ icon: 'lock', title: t.hub_row_privacy, go: '/me/privacy', attrs: 'data-me-row="privacy"' }) + '</div>';
      ctx.el.__tnHtml = null;
      ctx.el.innerHTML = R.page('data-me-page data-me-state="' + kind + '"', body, t.hub_title);
      R.bindState(ctx.el, load); goRows(ctx.el); App.refreshChrome();
    }
    function todayRow(item) {
      var time = item.kind === 'viewing' ? /\b\d{1,2}:\d{2}\b/.exec(String(item.sub || '')) : null;
      var lead = time ? '<span class="r3-trow__t" data-today-badge="time">' + esc(time[0]) + '</span>' :
        '<span class="r3-trow__ic">' + R.ic(TODAY_ICON[item.kind] || 'home') + '</span>';
      return '<button type="button" class="r3-trow" data-today-row data-kind="' + esc(item.kind) + '" data-go="' + esc(item.path) + '">' + lead +
        '<span class="r3-trow__b"><b>' + esc(item.title) + '</b><span>' + esc(item.sub || '') + '</span></span>' + R.chev() + '</button>';
    }
    function paint() {
      var t = data.texts || {}; ctx.setTitle(t.hub_title || '');
      if (!data.request) { paintState('empty'); return; }
      var rows = data.rows || [];
      var hasOffersRow = rows.some(function (r) { return r.kind === 'offers'; });
      var todayItems = (data.today || []).filter(function (r) { return !(hasOffersRow && r.kind === 'new_offers'); }).slice(0, 3);
      var html = '';
      if (data.renter_name) {
        html += '<div class="r3-hi" data-greeting><h1 class="r3-h1" data-greeting-text>' + esc(R.fill(t.hub_greeting, { name: data.renter_name })) + '</h1></div>';
      }
      if (todayItems.length) {
        html += '<section class="r3-today" data-today data-q="main"><div class="r3-today__top"><span class="r3-today__l" data-today-title>' + esc(t.hub_today) + '</span></div>' + todayItems.map(todayRow).join('') + '</section>';
      }
      var choices = data.requests || [];
      if (choices.length >= 2) {
        html += R.sech(t.hub_pick_title) + '<div class="r3-chips" data-request-picker role="group" aria-label="' + esc(t.hub_pick_title) + '"><span data-request-list class="r3-chips">' +
          choices.map(function (item) {
            var on = item.id === data.request.id;
            return '<button type="button" class="r3-chip' + (on ? ' r3-chip--on' : '') + '" data-request-option="' + esc(item.id) + '"' +
              (on ? ' aria-current="true"' : '') + '>' + (on ? R.ic('check', '', 16) : '') + '<span>' + esc(item.summary) + '</span></button>';
          }).join('') + '</span></div>';
      }
      var reqRow = rows.filter(function (r) { return r.kind === 'request'; })[0];
      html += R.sech(t.hub_row_request) + '<button type="button" class="r3-card r3-card--btn r3-req" data-me-row="request"' +
        (reqRow ? ' data-go="' + esc(reqRow.path) + '"' : '') + (todayItems.length ? '' : ' data-q="main"') + '><span class="r3-req__b"><span class="r3-req__t" data-request-summary>' +
        esc(data.request.summary) + '</span>' + (reqRow && reqRow.sub ? '<span class="r3-req__s">' + esc(reqRow.sub) + '</span>' : '') + '</span>' + (reqRow ? R.chev() : '') + '</button>';
      var labels = { offers: t.hub_row_offers, schedule: t.hub_row_schedule, kho: t.hub_row_kho, privacy: t.hub_row_privacy };
      html += '<div class="r3-grp r3-mt16" data-me-nav>' + rows.filter(function (r) { return r.kind !== 'request'; }).map(function (r) {
        var fresh = r.new > 0;
        return R.navRow({ icon: ROW_ICON[r.kind], title: labels[r.kind] || r.kind, sub: r.sub, go: r.path, attrs: 'data-me-row="' + esc(r.kind) + '"',
          badge: fresh ? String(r.new) : '', badgeAttrs: 'data-row-new', value: !fresh && r.count ? String(r.count) : '' });
      }).join('') + '</div>';
      html = R.page('data-me-page data-me-state="ready" data-request-id="' + esc(data.request.id) + '"', html, t.hub_title);
      if (root.TrueNestUI.setHtml(ctx.el, html)) { goRows(ctx.el); bindPicker(); }
      App.refreshChrome();
    }
    function bindPicker() {
      ctx.el.querySelectorAll('[data-request-option]').forEach(function (option) {
        option.addEventListener('click', function () {
          var rid = option.getAttribute('data-request-option'); PF.haptic.select();
          if (rid === (data.request && data.request.id)) return;
          wanted = rid; PF.prefSet(PICK_KEY, rid); load();
        });
      });
    }
    function load(silent) {
      if (silent !== true) paintState('loading');
      var asked = wanted;
      API.renterMe(asked).then(function (result) {
        if (!alive) return;
        loaded = true;
        if (result.server_lang && PF.adoptLanguage && PF.adoptLanguage(result.server_lang)) return;
        result.texts = result.texts || data.texts;
        if (asked && (!result.request || result.request.id !== asked)) { forget(); wanted = ''; }
        else if (asked && (result.requests || []).length >= 2) PF.prefSet(PICK_KEY, asked);
        data = result; paint();
        /* RENTSPEED 09/12: man Yeu cau la hanh dong chinh tu trang chu: hoi san du lieu + chu de bam vao la co (one-shot 20 s). */
        try { var reqRow = (data.rows || []).filter(function (r) { return r.kind === 'request'; })[0]; if (reqRow && reqRow.path && API.prefetchRenter) API.prefetchRenter(reqRow.path); } catch (e) { /* di duong thuong */ }
      }, function (error) {
        if (!alive || silent === true) return;
        if (error.status === 404 && asked) { forget(); wanted = ''; load(); return; }
        paintState(error.status === 401 ? 'expired' : 'error');
      });
    }
    paintState('loading');
    API.renterHubTexts().then(function (result) { if (alive) { data.texts = result.texts || {}; load(); } }, load);
    return { noBack: true, buttons: function () { return {}; }, onShow: function () { if (loaded) load(true); },
      destroy: function () { alive = false; } };
  });

  /* ---------------- /me/language ---------------- */
  App.route('/me/language', '', function (ctx) {
    var texts = API.fallbackTexts(), alive = true;
    function paint() {
      var current = PF.userLanguage();
      ctx.setTitle(texts.privacy_language || '');
      ctx.el.innerHTML = R.page('data-language-page data-language-state="ready"',
        '<div class="r3-grp r3-mt8" role="radiogroup" data-language-list data-q="main">' + PF.languages.map(function (code) {
          var on = code === current;
          return '<button type="button" class="r3-row" role="radio" aria-checked="' + (on ? 'true' : 'false') + '" data-language-option="' + code + '">' +
            '<span class="r3-row__b"><span class="r3-row__t">' + esc(LANGUAGE_NAMES[code]) + '</span></span>' +
            (on ? '<span class="r3-tick r3-tick--on" data-language-current aria-hidden="true">' + R.ic('check', '', 16) + '</span>' : '<span class="r3-tick r3-tick--off" aria-hidden="true"></span>') +
            '</button>';
        }).join('') + '</div>', texts.privacy_language);
      ctx.el.querySelectorAll('[data-language-option]').forEach(function (row) {
        row.addEventListener('click', function () {
          var code = row.getAttribute('data-language-option');
          PF.haptic.select();
          if (code === PF.userLanguage() && PF.chosenLanguage() === code) return;
          var saved = API.renterSetLanguage ? API.renterSetLanguage(code) : null;
          if (saved && saved.then) saved.then(function () { PF.setLanguage(code); }, function () { PF.setLanguage(code); });
          else PF.setLanguage(code);
        });
      });
      App.refreshChrome();
    }
    paint();
    API.renterHubTexts().then(function (result) { if (alive) { texts = result.texts || texts; paint(); } }, function () {});
    return { buttons: function () { return {}; }, destroy: function () { alive = false; } };
  });

  /* ---------------- /me/privacy ---------------- */
  App.route('/me/privacy', '', function (ctx) {
    var alive = true, texts = {}, saving = false;
    var ICON = { contacts: 'phone', history: 'eye', profile: 'user', never: 'lock', language: 'globe' };
    function r(kind, title, sub, path, disabled, info, value) {
      return R.navRow({ icon: ICON[kind], title: title, sub: sub, go: path, disabled: disabled, info: info, value: value, button: !info,
        attrs: 'data-privacy-row="' + kind + '"' });
    }
    function keptHome(home) {
      return '<div class="r3-lr" data-kept-home' + (home.gone ? ' data-kept-gone' : '') + '><span class="r3-lr__ph">' +
        (home.thumb ? '<img src="' + esc(home.thumb) + '" alt="">' : '<span data-photo-empty>' + R.ic('home') + '</span>') + '</span><span class="r3-lr__b"><span class="r3-lr__l1">' +
        esc(home.title) + '</span><span class="r3-lr__l3">' + esc(home.area_label || '') + '</span></span><span class="r3-lr__side"><span class="r3-lr__pr" data-price>' +
        esc(home.price_text) + '</span></span></div>';
    }
    /* SPONSOR2 (mau 04): cong tac «Nhan can tai tro» + link «Can tai tro la gi?»; chi hien khi Quan tri bat. */
    function sponsoredSwitch(data) {
      var sp = data.sponsored, st = data.sponsored_texts;
      if (!sp || !sp.show || !st) return '';
      return '<div class="r3-mt12" data-privacy-sponsored><h3 class="v3-sponsor-grp">' + esc(st.sponsored_privacy_group || '') + '</h3><label class="v3-sponsor-box v3-sponsor-box--sw"><span><b>' + esc(st.sponsored_privacy) + '</b><span>' + esc(st.sponsored_note) + '</span></span>' +
        '<input type="checkbox" role="switch" class="v3-sponsor-sw" data-sponsored-switch' + (sp.on ? ' checked' : '') + '></label>' +
        '<button type="button" class="v3-sponsor-what" data-sponsored-what aria-expanded="false">' + esc(st.sponsored_what_link) + '</button>' +
        '<p class="v3-sponsor-what-body" data-sponsored-what-body hidden>' + esc(st.sponsored_what) + '</p></div>';
    }
    function privacyState(kind) {
      var t = texts || {};
      var body = kind === 'loading' ? R.state('loading') :
        /* RFORM5 09/12: khach chua co yeu cau van mo dung trang Rieng tu (Khanh iPhone: bam «Rieng tu & ho so» lai thay «Chua co yeu cau»
         * giong trang chu). Khong lap lai khoi trong cua trang chu: chi nhom «Rieng tu» (Ngon ngu) + dong «Moi gioi khong bao gio thay» (chu da duyet). */
        kind === 'empty' ? '' :
        kind === 'expired' ? R.state('expired', { title: t.hub_expired, action: t.hub_open_bot, actionKind: 'open' }) :
        R.state('error', { title: t.hub_error, body: t.hub_error_body, action: t.hub_retry, actionKind: 'retry' });
      if (kind === 'empty') body += (t.privacy_head_sub ? '<p class="r3-lede r3-mt8">' + esc(t.privacy_head_sub) + '</p>' : '') + R.sech(t.privacy_group_private) +
        '<div class="r3-grp" data-privacy-private data-q="main">' + r('language', t.privacy_language, '', '/me/language', false, false, LANGUAGE_NAMES[PF.userLanguage()]) + '</div>' +
        '<div class="r3-grp r3-mt12">' + r('never', t.privacy_never, t.privacy_never_sub, null, false, true) + '</div>';
      ctx.el.innerHTML = R.page('data-privacy-page data-privacy-state="' + kind + '"', body, t.privacy_head || t.privacy_title);
      if (kind === 'empty') goRows(ctx.el);
      R.bindState(ctx.el, loadData); App.refreshChrome();
    }
    function loadData(ignoreChoice, quiet) {
      var asked = ignoreChoice === true ? '' : (String((ctx.query || {}).request || '') || remembered());
      if (quiet !== true) privacyState('loading');
      API.renterMe(asked).then(function (data) {
        if (!alive) return;
        var t = (!data.request && texts && texts.hub_empty_body) ? texts : (data.texts || texts), p = data.privacy; texts = t; ctx.setTitle(t.privacy_head || '');
        if (!p && !data.profile_path) { privacyState('empty'); return; }
        var date = p && p.kept.until ? (data.lang === 'en' ? root.TrueNestUI.enDay(p.kept.until, true) : new Intl.DateTimeFormat(data.lang || 'en', { timeZone: 'Asia/Ho_Chi_Minh', day: '2-digit', month: '2-digit', year: 'numeric' }).format(new Date(p.kept.until * 1000))) : '';
        var rows = '';
        if (p) rows += r('contacts', t.privacy_contacts, p.contacts.open ? t.privacy_contacts_sub : t.privacy_contacts_closed, p.contacts.path, !p.contacts.open) +
          r('history', t.privacy_history, t.privacy_history_sub, p.history.path, false);
        var mine = '';
        if (data.profile_path) mine += r('profile', t.privacy_profile, t.privacy_profile_sub, data.profile_path, false);
        mine += r('language', t.privacy_language, '', '/me/language', false, false, LANGUAGE_NAMES[PF.userLanguage()]);
        var kept = p && p.kept.shown ? '<section data-privacy-kept>' + R.sech(t.privacy_kept, String(p.kept.homes.length)) + '<div class="r3-grp">' + p.kept.homes.map(keptHome).join('') + '</div>' +
          (date ? '<p class="r3-note" data-keep-until><span>' + esc(String(t.keep_until || '').replace('{date}', date)) + '</span></p>' : '') +
          (p.kept.ask ? '<div class="r3-chips r3-mt12 keep-choices"><button type="button" class="r3-btn r3-btn--soft" data-keep-choice="drop">' + esc(t.keep_no || '') +
            '</button><button type="button" class="r3-btn" data-keep-choice="keep">' + esc(t.keep_yes || '') + '</button></div>' : '') + '</section>' : '';
        var html = (t.privacy_head_sub ? '<p class="r3-lede r3-mt8">' + esc(t.privacy_head_sub) + '</p>' : '') + kept +
          R.sech(t.privacy_group_private) + '<div class="r3-grp" data-privacy-private' + (kept ? '' : ' data-q="main"') + '>' + rows + mine + '</div>' + sponsoredSwitch(data) +
          '<div class="r3-grp r3-mt12">' + r('never', t.privacy_never, t.privacy_never_sub, null, false, true) + '</div>' +
          (p && p.note ? '<p class="r3-note" data-privacy-note><span>' + esc(p.note) + '</span></p>' : '');
        if (kept) html = html.replace('<section data-privacy-kept>', '<section data-privacy-kept data-q="main">');
        ctx.el.innerHTML = R.page('data-privacy-page data-privacy-state="ready"', html, t.privacy_head || t.privacy_title);
        goRows(ctx.el);
        R.bindSponsored(ctx.el, function () { root.TrueNestUI.toast(t.hub_error_body || ''); });
        ctx.el.querySelectorAll('[data-keep-choice]').forEach(function (button) { button.addEventListener('click', function () {
          if (saving) return; saving = true; button.disabled = true; PF.haptic.tap();
          API.saveRenterKept(data.request.id, button.getAttribute('data-keep-choice')).then(function () {
            saving = false; PF.haptic.success();
            if (alive) loadData(false, true);
          }, function (error) {
            saving = false; PF.haptic.error();
            if (alive && error.status === 401) { privacyState('expired'); return; }
            ctx.el.querySelectorAll('[data-keep-choice]').forEach(function (choice) { choice.disabled = false; });
            root.TrueNestUI.toast(t.hub_error_body || root.TrueNestUI.errorText(error));
          });
        }); });
        App.refreshChrome();
      }, function (error) {
        if (alive && error.status === 404 && asked) { forget(); loadData(true); return; }
        if (alive) privacyState(error.status === 401 ? 'expired' : 'error');
      });
    }
    API.renterHubTexts().then(function (result) { if (alive) { texts = result.texts || {}; loadData(); } }, loadData);
    return { buttons: function () { return {}; }, destroy: function () { alive = false; } };
  });

  /* ---------------- /me/profile ---------------- */
  App.route('/me/profile', '', function (ctx) {
    var alive = true, texts = {}, profile = null, state = 'loading', deleting = false;
    function t(key, slots) { return R.fill(texts[key], slots); }
    function shell(next, body) {
      state = next;
      ctx.el.innerHTML = R.page('data-profile-page data-profile-state="' + next + '"', body, texts.profile_title);
      R.bindState(ctx.el, load); goRows(ctx.el); App.refreshChrome();
    }
    function gi(kind, icon, label, value, path) {
      var tag = path ? 'button type="button" data-go="' + esc(path) + '"' : 'div';
      return '<' + tag + ' class="r3-gi" data-profile-cell="' + kind + '">' + R.ic(icon) + '<div><span>' + esc(label) + '</span><b>' +
        esc(value == null || value === '' ? '—' : value) + '</b></div></' + (path ? 'button' : 'div') + '>';
    }
    function paint(data) {
      texts = data.texts || texts; profile = data.profile; ctx.setTitle(t('profile_title'));
      if (!profile) { shell('empty', R.state('empty', { title: t('profile_empty_title'), body: t('profile_empty_body') })); return; }
      var need = profile.need;
      var chips = '<span class="r3-st ' + (need.open ? 'r3-st--open' : 'r3-st--rented') + '" data-chip>' + esc(need.open ? t('profile_active') : t('profile_ended')) + '</span>' +
        (need.areas || []).map(function (area) { return '<span class="r3-chip r3-chip--sm" data-chip>' + R.ic('pin', '', 16) + esc(area) + '</span>'; }).join('') +
        (need.pets ? '<span class="r3-chip r3-chip--sm" data-chip data-pets>' + R.ic('paw', '', 16) + esc(t('profile_pets')) + '</span>' : '');
      var cells = gi('bedrooms', 'bed', t('profile_cell_bedrooms'), (need.bedrooms || []).join(', ')) +
        gi('budget', 'tag', t('profile_cell_budget'), need.budget_text) +
        gi('move_in', 'calendar', t('profile_cell_move_in'), need.move_in_text) +
        gi('kept', 'bookmark', t('profile_cell_kept'), String(profile.kept.count), profile.kept.path) +
        gi('language', 'globe', t('profile_cell_language'), profile.language_text) +
        gi('areas', 'map', t('profile_cell_areas'), (need.areas || []).join(', '));
      var activity = R.navRow({ icon: 'doc', title: t('profile_requests'), sub: t('profile_requests_sub', profile.requests), go: profile.requests.path, attrs: 'data-profile-row="requests"' }) +
        R.navRow({ icon: 'calendar', title: t('profile_viewings'), sub: t('profile_viewings_sub', profile.viewings), go: profile.viewings.path, attrs: 'data-profile-row="viewings"' }) +
        profile.logs.map(function (log) { return R.navRow({ icon: 'phone', title: log.summary, sub: t('profile_contacts_sub'), go: log.path, attrs: 'data-profile-row="contacts"' }); }).join('');
      shell('ready', '<section class="r3-card r3-mt8" data-q="main"><div class="r3-req">' + R.avatar(profile.name, true) + '<span class="r3-req__b">' +
        (profile.name ? '<span class="r3-req__t r3-h1--s" data-profile-name>' + esc(profile.name) + '</span>' : '') + '<span class="r3-req__s">' + esc(t('profile_sub')) +
        '</span></span></div><div class="r3-chips r3-mt12" data-profile-chips>' + chips + '</div><div class="r3-grid2 r3-mt12" data-profile-cells>' + cells + '</div></section>' +
        R.sech(t('profile_group')) + '<div class="r3-grp">' + activity + '</div>' +
        '<div class="r3-grp r3-mt12">' + R.navRow({ icon: 'clock', title: t('profile_keep_until'), sub: t('profile_keep_until_sub'), info: true, attrs: 'data-profile-row="retention"' }) + '</div>' +
        '<p class="r3-note" data-profile-delete-note><span>' + esc(t('profile_delete_note')) + '</span></p>');
    }
    function remove() {
      PF.confirm(t('profile_delete_confirm'), function (ok) {
        if (!ok || deleting) return;
        deleting = true; App.refreshChrome();
        API.deleteRenterProfile().then(function () {
          deleting = false; PF.haptic.success(); profile = null;
          if (alive) shell('empty', R.state('empty', { title: t('profile_empty_title'), body: t('profile_deleted') }));
        }, function (error) {
          deleting = false; PF.haptic.error();
          if (!alive) return;
          if (error.status === 401) shell('expired', R.state('expired', { title: t('hub_expired'), body: t('hub_expired_body'), action: t('hub_open_bot'), actionKind: 'open' }));
          else shell('error', R.state('error', { title: t('hub_error'), body: t('hub_error_body'), action: t('hub_retry'), actionKind: 'retry' }));
        });
      });
    }
    function load() {
      shell('loading', R.state('loading'));
      API.renterProfile().then(function (data) { if (alive) paint(data); }, function (error) {
        if (!alive) return;
        if (error.status === 401) shell('expired', R.state('expired', { title: texts.hub_expired, body: texts.hub_expired_body, action: texts.hub_open_bot, actionKind: 'open' }));
        else shell('error', R.state('error', { title: texts.hub_error, body: texts.hub_error_body, action: texts.hub_retry, actionKind: 'retry' }));
      });
    }
    API.renterHubTexts().then(function (result) { texts = result.texts || {}; load(); }, load);
    return { buttons: function () {
      if (state !== 'ready' || !profile) return {};
      return { main: { text: t('profile_delete'), destructive: true, loading: deleting, onClick: remove } };
    }, destroy: function () { alive = false; } };
  });

  /* ---------------- /me/closed: RENTERGATE (Khanh 05/12) ----------------
   * Any /api/renter/* call answered 403 renter_closed lands here (api2.js -> router.js onRenterClosed). The one sentence
   * comes from the server (renter_text.rentergate_text, Khanh approved it word for word), Vietnamese or English.
   * Opened directly: asks the server once; allowed again -> back to /me, which has the loading/empty/error/401 states. */
  App.route('/me/closed', '', function (ctx) {
    var alive = true;
    function lineOf(d) {
      var vi = PF.userLanguage && PF.userLanguage() === 'vi';
      return String((vi ? d.error_vi : d.error_en) || d.error_en || d.error_vi || '');
    }
    function paint(d) {
      ctx.el.__tnHtml = null;
      ctx.el.innerHTML = R.page('data-me-page data-me-state="closed" data-renter-closed',
        R.state('closed', { title: 'TrueNest', body: lineOf(d) }), 'TrueNest');
      App.refreshChrome();
    }
    var known = App.renterClosed;
    if (known && (known.error_vi || known.error_en)) { paint(known); return { destroy: function () { alive = false; } }; }
    ctx.el.innerHTML = R.page('data-me-page data-me-state="loading"', R.state('loading'), 'TrueNest');
    API.renterProfile().then(function () {
      if (alive) App.replace('/me');
    }, function (e) {
      if (!alive) return;
      if (e && e.code === 'renter_closed') { App.renterClosed = e.data || {}; paint(App.renterClosed); }
      else App.replace('/me');
    });
    return { destroy: function () { alive = false; } };
  });
})(window);
