/* TrueNest v3 - KHACH THUE: De xuat (/offers/:id, che do danh sach + so sanh) va Chi tiet can (/offers/:id/home/:key).
 * Logic + API giu nguyen v2 pages-offers.js (may chu giu moi luat va moi cau chu); chi doi khung ve theo mau v3 28/11.
 * Khanh 28/11: giu hang nut Bo qua / Luu duoi moi can, siet khoang trong (anh truoc/sau); So sanh ve lai.
 * Khong goi mang truc tiep, khong doc bien nen tang: moi lan goi qua TrueNestAPI, rung qua TrueNestPlatform. */
(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI, R = root.TrueNestR3;
  var esc = R.esc, ic = R.ic, fill = R.fill;
  var TEXT_STORE = 'truenest-offer-texts';
  /* Lan lui trung tinh ngon ngu; cau chu that luon tu renter_text.py. */
  var FALLBACK_TEXTS = { offer_title: 'TrueNest', offer_loading: '…', offer_empty: '—', offer_error_network: '⚠',
    offer_session_expired: '⌛', offer_retry: '↻', renter_reopen_bot: '↗', hub_open_bot: '↗' };
  var pending = {}, offerLists = {};

  function savedTexts() {
    try { return JSON.parse(root.sessionStorage.getItem(TEXT_STORE) || '{}') || {}; } catch (_) { return {}; }
  }
  function rememberTexts(value) {
    try { root.sessionStorage.setItem(TEXT_STORE, JSON.stringify(value || {})); } catch (_) {}
  }
  /* Can da chon (ca ban cua MG khac, OB4) giu qua lan tai lai trang trong phien (sessionStorage, trang thai tam cua man,
     khong phai du lieu nghiep vu): mo thang chi tiet roi ve danh sach co the nap lai ca trang. */
  var PICK_STORE = 'truenest-offer-picks';
  function carriedFor(id) {
    if (!pending[id]) {
      var all = {};
      try { all = JSON.parse(root.sessionStorage.getItem(PICK_STORE) || '{}') || {}; } catch (_) {}
      pending[id] = all[id] || {};
    }
    return pending[id];
  }
  function keepCarried(id) {
    try {
      var all = JSON.parse(root.sessionStorage.getItem(PICK_STORE) || '{}') || {};
      all[id] = pending[id] || {};
      root.sessionStorage.setItem(PICK_STORE, JSON.stringify(all));
    } catch (_) {}
  }
  function plain(value) { return value && value !== '—' ? value : ''; }
  function haptic(kind) { if (PF && PF.haptic && PF.haptic[kind]) PF.haptic[kind](); }
  /* KHO S6: gon tren the, day du o chi tiet. */
  function positionLine(home, detail) {
    var pos = home.price_position;
    if (!pos || !pos.state) return '';
    /* Siet the 28/11: "chua du du lieu gia" khong giup chon can nao, chi hien o chi tiet; the chi hien re hon / dat hon / ngang. */
    if (!detail && pos.state === 'unknown') return '';
    var mark = { below: '↓', above: '↑', about: '=', unknown: 'i' }[pos.state] || '';
    return '<span class="r3-pos r3-pos--' + esc(pos.state) + (detail ? '' : ' r3-oc__note') + '" data-price-position="' + esc(pos.state) + '">' +
      '<b aria-hidden="true">' + mark + '</b> ' + esc(pos.text || '') + '</span>';
  }
  function photo(home, cls, noPhoto) {
    return home.thumb ? '<img class="' + cls + '" src="' + esc(home.thumb) + '" alt="">' :
      '<span class="' + cls + ' r3-nophoto" data-photo-empty role="img" aria-label="' + esc(noPhoto) + '">' + ic('image', '', 24) + '</span>';
  }
  /** Bon trang thai chung cua hai man: loading | empty | missing | error | expired. */
  function stateBody(kind, text) {
    if (kind === 'loading') return R.state('loading');
    if (kind === 'error') return R.state('error', { title: text('offer_error_network'), body: text('renter_reopen_bot'), action: text('offer_retry'), actionKind: 'retry' });
    if (kind === 'expired') return R.state('expired', { title: text('offer_session_expired'), action: text('hub_open_bot'), actionKind: 'open' });
    return R.state('empty', { title: text('offer_empty') });
  }

  App.route('/offers/:id', '', function (ctx) {
    var data = null, publicTexts = savedTexts(), selected = {}, view = 'list', alive = true;
    var carried = carriedFor(ctx.params.id);
    var sending = false, saveError = null, screenState = 'loading', lastSkipped = null, showSkipped = false;
    var filters = { area: null, price_max: null }, chip = 'all';
    /* OFFERBAL (Khanh 07/12): muoi can mot lan (page_size cua may chu), nut OB1 mo them; so da mo chi giu trong man nay.
       picked[homeKey] = ban cua MG khac khach da chon o chi tiet (OB4); gui lich xem bang khoa cua ban do. */
    var limit = 0, picked = {};

    function text(key) { return data && data.texts && data.texts[key] || publicTexts[key] || FALLBACK_TEXTS[key] || ''; }
    function viewingAt(ts) {
      if (data && data.lang === 'en') return UI.enStamp(ts);
      var p = {};
      new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Ho_Chi_Minh', hour: '2-digit', minute: '2-digit', day: '2-digit', month: '2-digit', hourCycle: 'h23' })
        .formatToParts(new Date(Number(ts) * 1000)).forEach(function (x) { p[x.type] = x.value; });
      return p.hour + ':' + p.minute + ' ' + p.day + '/' + p.month;
    }
    function viewingText(home) { return home.viewing_state ? fill(text('offer_viewing_' + home.viewing_state), { at: home.viewing_at ? viewingAt(home.viewing_at) : '' }) : ''; }
    function chosenKeys() { return Object.keys(selected).filter(function (key) { return selected[key]; }); }
    function pageSize() { return Math.max(1, Number(data && data.page_size) || 10); }
    function visibleHomes() { return chipHomes(activeHomes()).slice(0, limit || pageSize()); }
    function sendKeys() { return chosenKeys().map(function (key) { return picked[key] ? picked[key].key : key; }); }
    function shownCopy(home) { var p = picked[home.key]; return p ? { price_text: p.price_text, broker_name: p.broker_name } : home; }
    function sponsoredHomes() { return data && data.sponsored && data.sponsored.homes || []; }           /* SPONSOR2: muc rieng, khong nam trong data.homes */
    function homeBy(key) { return (data && data.homes || []).concat(sponsoredHomes()).filter(function (h) { return h.key === key; })[0]; }
    function activeHomes() { return (data && data.homes || []).filter(function (home) { return !home.skipped; }); }
    function skippedHomes() { return (data && data.homes || []).filter(function (home) { return home.skipped; }); }
    function schedulableKeys() { return chosenKeys().filter(function (key) { var home = homeBy(key); return home && home.schedule_allowed !== false; }); }
    function fitLabel(home) { return home.fit_text + (home.fit_reason_text ? ' · ' + home.fit_reason_text : ''); }
    function shell(kind, body) {
      ctx.el.innerHTML = R.page('data-offers-page data-offers-state="' + kind + '"', body, text('offer_title'));
    }
    function state(kind) {
      screenState = kind;
      shell(kind, stateBody(kind, text));
      R.bindState(ctx.el, load);
      App.refreshChrome();
    }

    /* ---- the can (Khanh 28/11: siet khoang trong) ----
       Anh trai dai het chieu cao the, hang Bo qua / Luu nam ngay duoi chu ben phai anh: khong con dai trong duoi anh. */
    function notes(home) {
      return positionLine(home, false) +
        (home.cheaper_text ? '<span class="r3-oc__note" data-cheaper>' + esc(home.cheaper_text) + '</span>' : '') +
        (home.gone && home.status_text ? '<span class="r3-oc__note r3-oc__note--warn" data-home-status>' + esc(home.status_text) + '</span>' : '') +
        (home.viewing_state ? '<span class="r3-oc__note" data-home-status data-viewing-status>' + esc(viewingText(home)) + '</span>' : '');
    }
    function acts(home) {
      if (!home.selectable) return '';
      var on = !!selected[home.key];
      return '<div class="r3-oc__acts" data-offer-actions>' +
        (home.sponsored ? '' : '<button type="button" class="r3-ob" data-skip-home="' + esc(home.key) + '">' + ic('close') + esc(text('offer_skip')) + '</button>') +
        '<button type="button" class="r3-ob' + (on ? ' r3-ob--on' : '') + '" data-select-home="' + esc(home.key) + '" aria-pressed="' + on + '">' +
        ic(on ? 'check' : 'bookmark') + esc(text(on ? 'offer_shortlisted' : 'offer_shortlist')) + '</button></div>';
    }
    /* OB2: hang phu «+N moi gioi khac · tu X» (X = gia thap nhat cua cac MG khac, may chu xep san), khong nut trong dong. */
    function otherAgents(home) {
      var copies = home.copies || [];
      if (!copies.length || home.gone) return '';
      var line = fill(text('offer_other_agents'), { n: copies.length, price: copies[0].price_text }), cut = line.indexOf(' · ');
      return '<span class="r3-oc__agents" data-other-agents>' + ic('users', '', 15) + '<span>' +
        (cut > 0 ? '<b>' + esc(line.slice(0, cut)) + '</b>' + esc(line.slice(cut)) : esc(line)) + '</span></span>';
    }
    function homeCard(home, main, rank) {
      var k = esc(home.key);
      return '<article class="r3-oc' + (home.gone ? ' r3-oc--gone' : '') + '" data-offer-card="' + k + '"' + (main ? ' data-q="main"' : '') + (home.gone ? ' data-gone' : '') + '>' +
        '<button type="button" class="r3-oc__ph" data-home="' + k + '" tabindex="-1" aria-hidden="true">' + photo(home, 'r3-oc__img', text('offer_no_photo')) +
        (rank ? '<span class="r3-rank" data-offer-rank>#' + rank + '</span>' : '') + '</button>' +
        '<button type="button" class="r3-oc__open" data-home="' + k + '"' + (home.gone ? ' data-gone' : '') + '>' +
        '<span class="r3-oc__txt"><span class="r3-lr__l1">' + esc(home.title) + '</span>' +
        '<span class="r3-lr__l2">' + ic('bed') + '<span>' + esc([plain(home.rooms_text), plain(home.area_text)].filter(Boolean).join(' · ')) + '</span></span>' +
        '<span class="r3-lr__l3"><span>' + esc(home.area_label || '') + '</span> · <span data-home-broker>' + esc(shownCopy(home).broker_name || '') + '</span></span></span>' +
        '<span class="r3-lr__side"><span class="r3-lr__pr" data-price>' + esc(shownCopy(home).price_text) + '</span>' +
        (home.sponsored ? '<span class="v3-sponsor-tag" data-sponsor-label>' + esc(home.sponsored_label || '') + '</span>' : '') +
        '<span class="r3-fit"><b>' + esc(home.fit_text) + '</b></span></span>' + otherAgents(home) + notes(home) + '</button>' + acts(home) + '</article>';
    }
    function chipMatch(key, home) {
      if (key === 'sea' || key === 'pets') return (home.tags || []).indexOf(key) >= 0;
      if (key === 'under') { var pc = data.filters && data.filters.price_chip; return !!pc && home.price_vnd != null && home.price_vnd < pc.max_vnd; }
      return true;
    }
    function chipHomes(list) { return chip === 'all' ? list : list.filter(function (home) { return chipMatch(chip, home); }); }
    function toolbar() {
      var pc = data.filters && data.filters.price_chip, active = activeHomes();
      var defs = [['all', 'check', fill(text('offer_chip_all'), { n: active.length })], ['sea', 'pin', text('offer_chip_sea')],
        ['pets', 'paw', text('offer_chip_pets')], ['under', 'tag', pc ? fill(text('offer_chip_under'), { price: pc.text }) : '']];
      return '<div class="r3-chips r3-chips--scroll r3-mt8" data-offers-fbar>' + defs.filter(function (def) {
        return def[0] === 'all' || def[0] === chip || (def[2] && active.some(function (home) { return chipMatch(def[0], home); }));
      }).map(function (def) {
        var on = chip === def[0];
        return '<button type="button" class="r3-chip' + (on ? ' r3-chip--on' : '') + '" data-chip="' + def[0] + '" aria-pressed="' + on + '">' +
          ic(def[1]) + esc(def[2]) + '</button>';
      }).join('') + '</div>';
    }
    function listHead() {
      var names = (data.brokers || []).map(function (b) { return b && b.name; }).filter(Boolean);
      var key = names.length > 1 ? 'offer_head_sub_many' : (names.length === 1 ? 'offer_head_sub_one' : 'offer_head_sub');
      var sub = text(key) ? fill(text(key), { n: data.summary.shown, total: data.summary.homes, name: names[0] || '', more: Math.max(names.length - 1, 0) }) :
        text('offer_best_first') + ' · ' + data.summary.shown + '/' + data.summary.homes;
      return '<header class="r3-ohead" data-offers-head><h1 class="r3-h1 r3-h1--s">' + esc(text('offer_head_title') || text('offer_pill_homes')) + '</h1>' +
        '<p>' + esc(sub) + '</p></header>';
    }
    /* SPONSOR2 (mau 05): muc rieng duoi cac can de xuat, toi da 3 can, moi can mang nhan «Tai tro» cam dac. */
    function sponsoredRow(home) {
      var k = esc(home.key);
      return '<button type="button" class="r3-lr v3-sponsor-row" data-offer-card="' + k + '" data-home="' + k + '">' +
        '<span class="r3-lr__ph">' + photo(home, 'r3-oc__img', text('offer_no_photo')) + '</span>' +
        '<span class="r3-lr__b"><span class="r3-lr__l1">' + esc(home.title) + '</span>' +
        '<span class="r3-lr__l2"><span>' + esc([plain(home.rooms_text), plain(home.area_text)].filter(Boolean).join(' · ')) + '</span></span>' +
        '<span class="r3-lr__l3"><span>' + esc(home.area_label || '') + '</span> · <span data-home-broker>' + esc(home.broker_name || '') + '</span></span></span>' +
        '<span class="r3-lr__side"><span class="r3-lr__pr" data-price>' + esc(home.price_text) + '</span>' +
        '<span class="v3-sponsor-tag" data-sponsor-label>' + esc(home.sponsored_label || '') + '</span>' +
        (plain(home.available_text) ? '<span class="r3-st r3-st--open">' + esc(home.available_text) + '</span>' : '') + '</span></button>';
    }
    function sponsoredSection() {
      var block = data.sponsored;
      if (!block || !(block.homes || []).length) return '';
      return '<section data-sponsored-section><h2 class="v3-sponsor-head">' + ic('spark', '', 20) + esc(block.title) + '</h2>' +
        '<div class="r3-grp">' + block.homes.map(sponsoredRow).join('') + '</div></section>';
    }
    function listView() {
      var skipped = skippedHomes(), seen = {}, shown = chipHomes(activeHomes());
      var none = chip !== 'all' && !shown.length ? '<section class="r3-state r3-state--inline" data-chip-none role="status"><h2>' + esc(text('offer_chip_none')) +
        '</h2><button type="button" class="r3-btn r3-btn--soft" data-chip="all">' + esc(text('offer_filter_clear')) + '</button></section>' : '';
      var hidden = skipped.length ? '<div class="r3-grp r3-mt12">' + R.navRow({ icon: 'close', title: fill(text('offer_skipped_count'), { n: skipped.length }),
        button: true, attrs: 'data-skipped-row aria-expanded="' + showSkipped + '"' }) +
        (showSkipped ? skipped.map(function (home) {
          return '<div class="r3-row r3-row--info"><span class="r3-row__b"><span class="r3-row__t">' + esc(home.title) + '</span>' +
            '<span class="r3-row__s">' + esc(home.price_text) + '</span></span><button type="button" class="r3-ob r3-ob--sm" data-unskip-home="' +
            esc(home.key) + '">' + esc(text('offer_unskip')) + '</button></div>';
        }).join('') : '') + '</div>' : '';
      var visible = shown.slice(0, limit || pageSize()), rest = shown.length - visible.length;
      var more = rest > 0 ? '<button type="button" class="r3-btn r3-btn--soft r3-btn--wide r3-mt12" data-offers-more>' +
        esc(fill(text('offer_more_n'), { n: Math.min(pageSize(), rest) })) + '</button>' : '';
      return '<section data-view="list">' + none + visible.map(function (home, i) {
        var marker = seen[home.broker_key] ? '' : ' data-broker="' + esc(home.broker_key) + '"';
        seen[home.broker_key] = true;
        return '<div' + marker + '>' + homeCard(home, i === 0, i + 1) + '</div>';
      }).join('') + more + hidden + sponsoredSection() + '</section>';
    }

    /* ---- So sanh (ve lai 28/11): o tom tat re nhat / khop nhat + bang cot ngang, hang thang nhau giua cac can ---- */
    function isBest(home, kind) { return !!(kind && data.best && data.best[kind] && data.best[kind].indexOf(home.key) >= 0); }
    function cmpCell(home, kind, value, bestKind) {
      var best = isBest(home, bestKind);
      return '<div class="r3-cmp__c' + (best ? ' r3-cmp__c--best' : '') + '" data-row="' + kind + '"' + (best ? ' data-best' : '') + '>' +
        '<span data-row-value' + (kind === 'negotiate' && home.cheaper_short ? ' data-cheaper' : '') + '>' + esc(plain(value) || '—') + '</span>' +
        (best ? ic('check', 'r3-cmp__best', 16) : '') + '</div>';
    }
    var CMP_ROWS = [['price', 'offer_row_price', 'tag'], ['fit', 'offer_row_fit', 'check'], ['size', 'offer_row_size', 'area'],
      ['rooms', 'offer_row_rooms', 'bed'], ['deposit', 'offer_row_deposit', 'lock'], ['furnishing', 'offer_row_furnishing', 'sofa'],
      ['pets', 'offer_row_pets', 'paw'], ['available', 'offer_row_available', 'calendar'], ['negotiate', 'offer_row_negotiate', 'tag']];
    function cmpValue(home, kind) {
      return { price: home.price_text, fit: home.fit_text, size: home.area_text, rooms: home.rooms_text, deposit: home.deposit_text,
        furnishing: home.furnishing_text, pets: home.pet_text, available: home.available_text, negotiate: home.cheaper_short }[kind];
    }
    function cmpRows() { return CMP_ROWS.filter(function (r) { return text(r[1]); }); }
    function cmpCol(home, rank) {
      var k = esc(home.key), on = !!selected[home.key];
      return '<article class="r3-cmp__col' + (home.gone ? ' r3-oc--gone' : '') + '" data-compare-col="' + k + '"' + (home.gone ? ' data-gone' : '') + '>' +
        '<div class="r3-cmp__head"><button type="button" class="r3-cmp__open" data-home="' + k + '"' + (home.gone ? ' data-gone' : '') + '>' +
        '<span class="r3-cmp__ph">' + photo(home, 'r3-oc__img', text('offer_no_photo')) + '<span class="r3-rank">#' + rank + '</span></span>' +
        '<span class="r3-cmp__t">' + esc(home.title) + '</span><span class="r3-cmp__s">' + esc(home.broker_name || '') + '</span>' +
        (home.gone && home.status_text ? '<span class="r3-cmp__s r3-danger" data-home-status>' + esc(home.status_text) + '</span>' : '') +
        (home.viewing_state ? '<span class="r3-cmp__s" data-home-status data-viewing-status>' + esc(viewingText(home)) + '</span>' : '') + '</button>' +
        (home.selectable ? '<button type="button" class="r3-cmp__pick' + (on ? ' r3-cmp__pick--on' : '') + '" data-select-home="' + k + '" aria-pressed="' + on + '">' +
          ic(on ? 'check' : 'bookmark', '', 16) + '<span>' + esc(text(on ? 'offer_shortlisted' : 'offer_shortlist')) + '</span></button>' : '') + '</div>' +
        cmpRows().map(function (r) { return cmpCell(home, r[0], cmpValue(home, r[0]), { price: 'price', fit: 'fit', size: 'area' }[r[0]]); }).join('') + '</article>';
    }
    function glance(kind, label, home, value, icon) {
      if (!home) return '';
      return '<div class="r3-gl__i" data-glance-item="' + kind + '"><span class="r3-gl__ic">' + ic(icon, '', 18) + '</span><span class="r3-gl__b">' +
        '<small>' + esc(label) + '</small><b>' + esc(value) + '</b><em>' + esc(home.title) + '</em>' +
        (kind === 'price' && home.broker_name ? '<em data-glance-broker>' + esc(home.broker_name) + '</em>' : '') + '</span></div>';
    }
    function compareView() {
      if (visibleHomes().length < 2) {
        return '<section data-view="compare"><div class="r3-state" data-compare-empty data-q="main" role="status"><span class="r3-state__i">' + ic('grid', 'r3-ic--l', 32) +
          '</span><h2>' + esc(text('offer_compare_empty_title')) + '</h2><p>' + esc(text('offer_compare_empty_body')) + '</p>' +
          '<button type="button" class="r3-btn r3-btn--soft" data-compare-back>' + esc(text('offer_compare_back')) + '</button></div></section>';
      }
      var cheap = homeBy((data.best.price || [])[0]), fit = homeBy((data.best.fit || [])[0]), homes = visibleHomes();
      var labels = '<div class="r3-cmp__labels" aria-hidden="true"><div class="r3-cmp__lh"></div>' + cmpRows().map(function (r) {
        return '<div class="r3-cmp__l">' + ic(r[2], '', 16) + '<span>' + esc(text(r[1])) + '</span></div>';
      }).join('') + '</div>';
      return '<section data-view="compare"><div class="r3-gl" data-glance data-q="main">' +
        glance('price', text('offer_glance_cheapest'), cheap, cheap && cheap.price_text, 'tag') +
        glance('fit', text('offer_glance_best_fit'), fit, fit && fit.fit_text, 'check') + '</div>' +
        '<div class="r3-cmp r3-mt12" data-compare-scroll><div class="r3-cmp__table" data-compare-table>' + labels +
        homes.map(function (h, i) { return cmpCol(h, i + 1); }).join('') + '</div></div><div data-compare-end></div>' +
        '<p class="r3-note">' + ic('check') + '<span>' + esc(text('offer_legend_best')) + (homes.length > 2 && text('offer_scroll_hint') ? ' · ' + esc(text('offer_scroll_hint')) : '') +
        '</span></p></section>';
    }
    function viewSwitch() {
      return '<div class="r3-vs r3-mt8" role="group"><button type="button" data-view-switch="brokers" aria-selected="' + (view === 'list') + '">' +
        esc(text('offer_view_brokers')) + '</button><button type="button" data-view-switch="compare" aria-selected="' + (view === 'compare') + '">' +
        esc(text('offer_view_compare')) + '</button></div>';
    }
    /* OB5 (mau 07) sau khi TrueNest tu moi them MG; het nguoi de moi (mau 09) thi noi that. Cung cau voi tin bot. */
    function autoBanner() {
      var req = data.request || {}, key = req.auto_none ? 'notice_auto_none' : req.auto_more ? 'notice_auto_more' : '';
      return key && text(key) ? '<div class="r3-banner r3-mt12" data-auto-more role="status">' + ic('users', '', 18) + '<span>' + esc(text(key)) + '</span></div>' : '';
    }
    function paint() {
      if (!data.brokers.length) { state('empty'); return; }
      var oldScroll = ctx.el.querySelector('[data-compare-scroll]'), scrollLeft = oldScroll ? oldScroll.scrollLeft : 0;
      screenState = 'ready';
      var html = (data.request.read_only ? '<div class="r3-banner" data-read-only>' + ic('lock', '', 18) + '<span>' + esc(data.request.reason_text) + '</span></div>' : '') +
        (view === 'list' ? listHead() + toolbar() : listHead() + viewSwitch()) + autoBanner() +
        '<div class="r3-banner" data-intent-saved hidden></div>' +
        (saveError ? '<div class="r3-banner r3-banner--err" role="alert">' + ic('alert', '', 18) + '<span data-save-error-text>' + esc(saveError.text) + '</span>' +
          (saveError.retry ? '<button type="button" class="r3-ob r3-ob--sm" data-retry>' + esc(text('offer_retry')) + '</button>' : '') + '</div>' : '') +
        (view === 'list' ? listView() : compareView()) +
        (lastSkipped ? '<div class="r3-undo" data-undo-bar><span>' + esc(fill(text('offer_skipped_count'), { n: data.summary.skipped })) +
          '</span><button type="button" data-undo>' + esc(text('offer_undo')) + '</button></div>' : '') +
        (data.request.can_request_more ? '<button type="button" class="r3-btn r3-btn--soft r3-btn--wide r3-mt16" data-request-more>' + esc(text('btn_request_more')) + '</button>' : '');
      shell('ready', html);
      ctx.el.querySelector('[data-r3]').setAttribute('data-offers-view', view);
      bind();
      var newScroll = ctx.el.querySelector('[data-compare-scroll]');
      if (newScroll) newScroll.scrollLeft = scrollLeft;
      App.refreshChrome();
    }
    function toggle(key) {
      var item = homeBy(key);
      if (!item || !item.selectable) return;
      saveError = null; haptic('select');
      selected[key] = !selected[key];
      if (selected[key]) carried[key] = true; else { delete carried[key]; if (picked[key]) { delete carried[picked[key].key]; delete picked[key]; } }
      keepCarried(ctx.params.id);
      paint();
    }
    function failToast(error) {
      if (!alive) return;
      if (error && error.status === 401) { state('expired'); return; }
      haptic('error'); UI.toast(text('offer_error_network'));
    }
    function reloadOffers() { API.renterOffers(ctx.params.id, filters).then(function (result) { if (alive) { data = result; paint(); } }, failToast); }
    function skipHome(key) {
      haptic('tap');
      API.renterSkip(ctx.params.id, key).then(function () {
        if (!alive) return; lastSkipped = key; selected[key] = false; delete carried[key]; reloadOffers();
      }, function (error) {
        if (error.status === 409 && error.data && error.data.error === 'home_booked') { haptic('error'); UI.toast(text('offer_home_booked')); return; }
        failToast(error);
      });
    }
    function unskipHome(key) {
      haptic('tap');
      API.renterUnskip(ctx.params.id, key).then(function () {
        if (!alive) return; if (lastSkipped === key) lastSkipped = null; reloadOffers();
      }, failToast);
    }
    function openHome(key) { App.go('/offers/' + ctx.params.id + '/home/' + key); }
    function confirmContact() {
      var keys = sendKeys();
      if (!keys.length || sending) return;
      saveError = null; sending = true; App.refreshChrome();
      API.renterShortlist(ctx.params.id, keys).then(function () {
        if (!alive) return;
        sending = false; haptic('success'); App.go('/schedule/' + ctx.params.id);
      }, function (error) {
        if (!alive) return;
        sending = false; haptic('error');
        if (error.status === 401) { state('expired'); return; }
        if (error.status === 409 && error.data && error.data.error === 'read_only') {
          /* Noi ly do ngay; khi trang moi da co bang chi doc thi bo dong nay de khong noi hai lan. */
          saveError = { text: error.data.text || '', retry: false };
          paint();
          API.renterOffers(ctx.params.id).then(function (result) {
            if (!alive) return;
            data = result;
            if (data && data.request && data.request.read_only) saveError = null;
            paint();
          }, function () {});
          return;
        }
        var validation = error.status === 409 && error.data && error.data.error;
        saveError = { text: validation === 'broker_unavailable' ? text('offer_broker_unavailable') :
          validation === 'home_unavailable' ? text('offer_home_unavailable') : text('offer_error_network'), retry: !error.status };
        paint();
      });
    }
    function on(sel, fn) { ctx.el.querySelectorAll(sel).forEach(function (b) { b.addEventListener('click', function (ev) { fn(b, ev); }); }); }
    function bind() {
      on('[data-view-switch]', function (b) { var next = b.getAttribute('data-view-switch'); view = next === 'brokers' ? 'list' : next; haptic('select'); paint(); });
      on('[data-select-home]', function (b, ev) { ev.stopPropagation(); toggle(b.getAttribute('data-select-home')); });
      on('[data-skip-home]', function (b, ev) { ev.stopPropagation(); skipHome(b.getAttribute('data-skip-home')); });
      on('[data-unskip-home]', function (b) { unskipHome(b.getAttribute('data-unskip-home')); });
      on('[data-skipped-row]', function () { showSkipped = !showSkipped; paint(); });
      on('[data-undo]', function () { unskipHome(lastSkipped); });
      on('[data-compare-back]', function () { view = 'list'; paint(); });
      on('[data-home]', function (b) { openHome(b.getAttribute('data-home')); });
      on('[data-chip]', function (b) { var key = b.getAttribute('data-chip'); chip = key === chip ? 'all' : key; haptic('select'); paint(); });
      on('[data-retry]', confirmContact);
      on('[data-offers-more]', function () { limit = (limit || pageSize()) + pageSize(); haptic('select'); paint(); });
      on('[data-request-more]', function (b) {
        if (sending) return;
        sending = true; b.disabled = true; haptic('tap');
        API.renterRequestMore(ctx.params.id).then(function () { if (alive) { sending = false; haptic('success'); load(); } },
          function (error) { if (alive) { sending = false; b.disabled = false; failToast(error); } });
      });
    }
    function load() {
      state('loading');
      API.renterOffers(ctx.params.id, filters).then(function (result) {
        if (!alive) return;
        data = result; selected = {}; picked = {};
        (data.homes || []).forEach(function (home) {
          if (home.in_shortlist || carried[home.key]) selected[home.key] = true;
          (home.copies || []).forEach(function (copy) { if (carried[copy.key]) { selected[home.key] = true; picked[home.key] = copy; } });
        });
        sponsoredHomes().forEach(function (home) { if (home.in_shortlist || carried[home.key]) selected[home.key] = true; });
        paint();
      }, function (error) {
        if (!alive) return;
        state(error.status === 401 ? 'expired' : error.status === 404 ? 'missing' : 'error');
      });
    }

    state('loading');
    API.renterTexts().then(function (result) {
      if (!alive) return;
      publicTexts = result && result.texts || {};
      if (!result.fallback) rememberTexts(publicTexts);
      load();
    }, load);
    var listHandle = offerLists[ctx.params.id] = { choose: function (key, copy) {
      selected[key] = true; carried[key] = true;
      if (copy) { picked[key] = copy; carried[copy.key] = true; } else if (picked[key]) { delete carried[picked[key].key]; delete picked[key]; }
      keepCarried(ctx.params.id);
      if (data) paint();
    } };
    return {
      buttons: function () {
        if (screenState !== 'ready' || !data || data.request.read_only) return {};
        var count = schedulableKeys().length, spec = {};
        var showing = visibleHomes().length, compareNeedsHomes = view === 'compare' && showing < 2;
        /* Toi da hai nut (luat A3): So sanh (phu, dem so can dang hien - OFFERBAL 2.1.3) + Chon gio xem (chinh). */
        if (view === 'list' && showing >= 2) {
          spec.secondary = { text: text('offer_view_compare') + ' ' + showing, onClick: function () { view = 'compare'; haptic('select'); paint(); } };
        }
        if (count && !compareNeedsHomes) spec.main = { text: fill(text('btn_schedule_n'), { n: count }), loading: sending, onClick: confirmContact };
        return spec;
      },
      destroy: function () { alive = false; if (offerLists[ctx.params.id] === listHandle) delete offerLists[ctx.params.id]; }
    };
  });

  App.route('/offers/:id/home/:key', '', function (ctx) {
    var alive = true, texts = savedTexts(), detail = null, ready = false, tapped = null;
    var askDraft = '', askSending = false, askError = '', askFlash = '', quickOpen = null, pollTimer = null, flashTimer = null;
    var carried = carriedFor(ctx.params.id);
    function text(key) { return texts[key] || FALLBACK_TEXTS[key] || ''; }
    function state(kind) {
      ready = false; detail = null;
      ctx.el.innerHTML = R.page('data-home-page data-offers-state="' + kind + '"', stateBody(kind, text), text('offer_title'));
      R.bindState(ctx.el, loadDetail);
      App.refreshChrome();
    }
    function spec(label, value, icon) {
      if (!plain(value)) return '';
      return '<div class="r3-spec" data-spec>' + ic(icon) + '<b>' + esc(value) + '</b><span>' + esc(label) + '</span></div>';
    }
    /* OB3/OB4 (mau 04-06): moi MG co can nay, mot dong mot MG kieu radio; «Gia thap nhat» chi khi re hon han moi MG khac (B2). */
    function agentRows(home) {
      return [{ key: home.key, broker_name: home.broker_name, price_vnd: home.price_vnd, price_text: home.price_text }].concat(home.copies || []);
    }
    function checkedRow(home) {
      var rows = agentRows(home), want = tapped || home.key;
      return rows.filter(function (row) { return row.key === want; })[0] || rows[0];
    }
    function agentsHtml(home) {
      var rows = agentRows(home), cur = checkedRow(home).key;
      var prices = rows.map(function (row) { return row.price_vnd; }).filter(function (v) { return v != null; });
      var low = prices.length ? Math.min.apply(null, prices) : null;
      var lowest = prices.filter(function (v) { return v === low; }).length === 1 ? low : null;
      return '<section class="r3-agents" data-agents>' + R.sech(text('offer_agents_title')) + '<div class="r3-grp" role="radiogroup">' +
        rows.map(function (row) {
          var on = row.key === cur;
          return '<button type="button" class="r3-row r3-agent" role="radio" aria-checked="' + on + '" data-agent="' + esc(row.key) + '">' +
            R.avatar(row.broker_name) + '<span class="r3-row__b"><span class="r3-row__t">' + esc(row.broker_name || '') + '</span>' +
            (lowest != null && row.price_vnd === lowest ? '<span class="r3-st r3-st--open" data-lowest-price>' + esc(text('offer_lowest_price')) + '</span>' : '') +
            '</span><span class="r3-row__v"><span class="r3-agent__pr">' + esc(row.price_text) + '</span><span class="r3-tick' + (on ? ' r3-tick--on' : '') + '">' +
            (on ? ic('check', '', 16) : '') + '</span></span></button>';
        }).join('') + '</div><p class="r3-agents__note">' + esc(home.contact_note || '') + '</p></section>';
    }
    function pickAgent() {
      var home = detail.home, row = checkedRow(home), list = offerLists[ctx.params.id];
      delete carried[home.key];
      (home.copies || []).forEach(function (copy) { delete carried[copy.key]; });
      carried[row.key] = true; keepCarried(ctx.params.id); haptic('select');
      var copy = row.key === home.key ? null : row;
      if (list) { list.choose(home.key, copy); App.back(); } else App.replace('/offers/' + ctx.params.id);
    }
    function kv(label, value) { return plain(value) ? '<div class="r3-kv"><span>' + esc(label) + '</span><b>' + esc(value) + '</b></div>' : ''; }
    function askqText(a, key) { return a && a.texts && a.texts[key] || text(key); }
    function askqItems(a) {
      return (a.items || []).map(function (item) {
        var answer = item.answer ? '<div class="askq__a"><small>' + esc(askqText(a, 'C19')) + '</small><div>' + esc(item.answer) + '</div>' +
          (item.translation_label ? '<em class="askq__tag">' + esc(item.translation_label) + '</em>' : '') +
          (item.answer_original && item.answer_original !== item.answer ? '<details><summary>' + esc(askqText(a, 'C17')) + '</summary><div>' + esc(item.answer_original) + '</div></details>' : '') + '</div>' : '';
        return '<div class="askq__q" data-askq-item><div class="askq__qt">' + esc(item.question || '') + '</div>' +
          (item.status_text ? '<span class="askq__st">' + esc(item.status_text) + '</span>' : '') + answer + '</div>';
      }).join('');
    }
    function askqHtml(a) {
      if (!a) return '';
      var disabled = !a.on || askSending || Number(a.pending || 0) >= 3;
      var quick = (a.quick || []).map(function (q) {
        return '<button type="button" class="r3-chip' + (quickOpen === q.preset ? ' r3-chip--on' : '') + '" data-askq-quick="' + esc(q.preset) + '"' + (disabled ? ' disabled' : '') + '>' + esc(askqText(a, q.preset)) + '</button>';
      }).join('');
      var found = (a.quick || []).filter(function (q) { return q.preset === quickOpen && q.answer; })[0];
      var instant = found ? '<div class="askq__answer" data-quick-answer><small>' + esc(askqText(a, 'C10')) + '</small><b>' + esc(found.answer) + '</b><button type="button" data-askq-anyway="' + esc(found.preset) + '">' + esc(askqText(a, 'C11')) + '</button></div>' : '';
      var note = Number(a.pending || 0) >= 3 ? askqText(a, 'C08') : askFlash;
      return '<div class="r3-sech"><span>' + esc(askqText(a, 'C01')) + '</span></div><div class="r3-card askq" data-askq>' +
        '<p class="askq__intro">' + esc(askqText(a, 'C02')) + '</p>' + askqItems(a) +
        '<div class="askq__chips">' + quick + '</div>' + instant + '<hr class="askq__sep">' +
        '<textarea data-askq-text maxlength="300" placeholder="' + esc(askqText(a, 'C03')) + '"' + (disabled ? ' disabled' : '') + (askError ? ' class="is-err"' : '') + '>' + esc(askDraft) + '</textarea>' +
        (askError ? '<span class="askq__err" role="alert">' + esc(askError) + '</span>' : '') +
        '<button type="button" class="r3-btn r3-btn--soft r3-btn--wide" data-askq-send' + (disabled || !askDraft.trim() ? ' disabled' : '') + '>' + esc(askSending ? '…' : askqText(a, 'C04')) + '</button>' +
        (note ? '<span class="askq__note">' + esc(note) + '</span>' : '') + '</div>';
    }
    function schedulePoll() {
      if (pollTimer) root.clearTimeout(pollTimer);
      if (!alive || !detail || !detail.home.askq || !detail.home.askq.pending) return;
      pollTimer = root.setTimeout(function () {
        API.renterAskList(ctx.params.id, ctx.params.key).then(function (result) {
          if (!alive || !detail || !detail.home.askq) return;
          detail.home.askq.items = result.items || [];
          detail.home.askq.pending = result.pending || 0;
          paint(detail);
        }, function (error) { if (error && error.status === 401) state('expired'); else schedulePoll(); });
      }, 30000);
    }
    function sendAsk(preset, value) {
      if (askSending || !detail || !detail.home.askq) return;
      askSending = true; askError = ''; haptic('tap'); paint(detail);
      API.renterAsk(ctx.params.id, ctx.params.key, { preset: preset || null, text: value == null ? null : value }).then(function (result) {
        if (!alive) return;
        askSending = false; askDraft = ''; quickOpen = null; askFlash = result.text || askqText(detail.home.askq, 'C05');
        detail.home.askq.items = [result.item].concat((detail.home.askq.items || []).filter(function (x) { return x.id !== result.item.id; }));
        detail.home.askq.pending = (detail.home.askq.items || []).filter(function (x) { return x.status === 'queued' || x.status === 'sent_to_broker'; }).length;
        haptic('success'); paint(detail);
        if (flashTimer) root.clearTimeout(flashTimer);
        flashTimer = root.setTimeout(function () { askFlash = ''; if (alive && detail) paint(detail); }, 3500);
      }, function (error) {
        if (!alive) return;
        askSending = false; haptic('error');
        if (error && error.status === 401) { state('expired'); return; }
        var code = error && error.data && error.data.error;
        askError = error && error.data && error.data.text || askqText(detail.home.askq,
          code === 'contact_blocked' ? 'C07' : code === 'too_many_pending' ? 'C08' : code === 'daily_cap' ? 'C09' : 'C20');
        paint(detail);
      });
    }
    function bindAskq() {
      var a = detail && detail.home.askq, input = ctx.el.querySelector('[data-askq-text]');
      if (!a) return;
      if (input) input.addEventListener('input', function () { askDraft = input.value; askError = ''; var send = ctx.el.querySelector('[data-askq-send]'); if (send) send.disabled = !askDraft.trim(); });
      ctx.el.querySelectorAll('[data-askq-quick]').forEach(function (button) { button.addEventListener('click', function () {
        var preset = button.getAttribute('data-askq-quick'), item = (a.quick || []).filter(function (q) { return q.preset === preset; })[0];
        haptic('select'); if (item && item.answer) { quickOpen = preset; paint(detail); } else sendAsk(preset, null);
      }); });
      var anyway = ctx.el.querySelector('[data-askq-anyway]'); if (anyway) anyway.addEventListener('click', function () { sendAsk(anyway.getAttribute('data-askq-anyway'), null); });
      var send = ctx.el.querySelector('[data-askq-send]'); if (send) send.addEventListener('click', function () { sendAsk(null, askDraft); });
      schedulePoll();
    }
    function paint(result) {
      var home = result.home; texts = result.texts || texts;
      detail = result; ready = true;
      var photos = home.photos || [];
      var gallery = photos.length ? '<div class="r3-hero__track" data-gallery-track>' + photos.map(function (url) {
        return '<img src="' + esc(url) + '" alt="' + esc(home.title) + '">';
      }).join('') + '</div>' : '<div class="r3-hero__empty" data-photo-empty>' + ic('image', '', 32) + '<span>' + esc(text('offer_no_photo')) + '</span></div>';
      var badge = home.gone && home.status_text ? '<b class="r3-hero__st r3-st r3-st--rented" data-home-status>' + esc(home.status_text) + '</b>' :
        (plain(home.available_text) ? '<span class="r3-hero__st r3-st r3-st--open">' + esc(home.available_text) + '</span>' : '');
      if (home.sponsored) badge = '<span class="v3-sponsor-hero">' + badge + '<span class="v3-sponsor-tag" data-sponsor-label>' + esc(home.sponsored_label || text('sponsored_label')) + '</span></span>';
      var beds = String(home.rooms_text || '').match(/\d+(?:[.,]\d+)?/);
      var specs = spec(text('offer_row_bedrooms'), beds ? beds[0] : home.rooms_text, 'bed') + spec(text('offer_row_bathrooms'), home.baths_text, 'bath') +
        spec(text('offer_row_size'), home.area_text, 'ruler') + spec(text('offer_row_floor'), home.floor_text, 'stairs');
      var rows = kv(text('offer_row_furnishing'), home.furnishing_text) + kv(text('offer_row_pets'), home.pet_text) +
        kv(text('offer_row_deposit'), home.deposit_text) + kv(text('offer_row_direction'), home.direction_text) +
        kv(text('offer_row_available'), home.available_text) + kv(text('offer_row_fit'), plain(home.fit_text) ? home.fit_text + (home.fit_reason_text ? ' · ' + home.fit_reason_text : '') : '') +
        kv(text('offer_row_fee'), home.fee_text) + kv(text('offer_row_electric'), home.electric_text) + kv(text('offer_row_water'), home.water_text);
      var html = '<div class="r3-hero" data-gallery>' + gallery + badge + '<span class="r3-hero__n" data-gallery-n>' + (photos.length ? '1/' + photos.length : '0/0') + '</span></div>' +
        '<section data-q="main"><div class="r3-pricebar"><div class="r3-price" data-price>' + esc(checkedRow(home).price_text) + '</div>' +
        (plain(home.fit_text) ? '<span class="r3-fit r3-fit--l"><b>' + esc(home.fit_text) + '</b></span>' : '') + '</div>' +
        positionLine(home, true) + (home.cheaper_text ? '<div class="r3-pos" data-cheaper>' + esc(home.cheaper_text) + '</div>' : '') +
        '<h1 class="r3-title">' + esc(home.title) + '</h1>' + (home.area_label ? '<div class="r3-addr">' + ic('map') + esc(home.area_label) + '</div>' : '') + '</section>' +
        ((home.copies || []).length ? agentsHtml(home) : '') +
        (specs ? '<div class="r3-specs" data-specs>' + specs + '</div>' : '') +
        ((home.copies || []).length ? '' :
        '<div class="r3-card r3-mt12" data-contact><div class="r3-req">' + R.avatar(home.broker_name) + '<span class="r3-req__b"><span class="r3-req__t">' +
        esc(home.broker_name || '') + '</span><span class="r3-req__s">' + esc(home.contact_note || '') + '</span></span>' + ic('lock', 'r3-row__ic') + '</div></div>') +
        askqHtml(home.askq) +
        (rows ? '<div class="r3-grp r3-mt12">' + rows + '</div>' : '') +
        ((home.amenities || []).length ? R.sech(text('offer_row_amenities')) + '<div class="r3-chips">' + home.amenities.map(function (label) {
          return '<span class="r3-chip r3-chip--sm" data-chip>' + esc(label) + '</span>'; }).join('') + '</div>' : '');
      ctx.el.innerHTML = R.page('data-home-page data-offers-state="ready"', html, home.title);
      var track = ctx.el.querySelector('[data-gallery-track]'), count = ctx.el.querySelector('[data-gallery-n]');
      if (track && count) track.addEventListener('scroll', function () {
        var i = Math.round(track.scrollLeft / Math.max(track.clientWidth, 1)) + 1;
        count.textContent = Math.min(i, photos.length) + '/' + photos.length;
      });
      ctx.el.querySelectorAll('[data-agent]').forEach(function (b) { b.addEventListener('click', function () {
        tapped = b.getAttribute('data-agent'); haptic('select'); paint(detail);
      }); });
      App.refreshChrome();
      bindAskq();
      var main = root.document.querySelector('.actionbar[data-chrome] .actionbar__btn--main');
      if (main) main.setAttribute('aria-pressed', home.in_shortlist || carried[home.key] ? 'true' : 'false');
    }
    function loadDetail() {
      state('loading');
      API.renterOfferHome(ctx.params.id, ctx.params.key).then(function (result) { if (alive) paint(result); }, function (error) {
        if (!alive) return;
        state(error.status === 401 ? 'expired' : error.status === 404 ? 'missing' : 'error');
      });
    }
    state('loading');
    API.renterTexts().then(function (result) {
      if (alive) { texts = result && result.texts || {}; if (!result.fallback) rememberTexts(texts); loadDetail(); }
    }, loadDetail);
    return { buttons: function () {
      if (!ready || !detail || !detail.home.selectable) return {};
      var home = detail.home, row = checkedRow(home), chosen = !!(home.in_shortlist || carried[home.key]) && row.key === home.key;
      var spec = { main: { text: text(chosen ? 'offer_shortlisted' : 'offer_pick_home'), onClick: pickAgent } };
      /* OB4 (mau 05): nut day phu canh «Chon can nay» khi khach cham MG khac ban dang hien. */
      if (row.key !== home.key) spec.secondary = { text: text('offer_pick_agent'), onClick: pickAgent };
      return spec;
    }, destroy: function () { alive = false; if (pollTimer) root.clearTimeout(pollTimer); if (flashTimer) root.clearTimeout(flashTimer); } };
  });
})(window);
