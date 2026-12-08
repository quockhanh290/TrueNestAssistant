/* TrueNest v3 - KHACH THUE: Nhu cau thue (/request/:id) va Kho can khop (/kho/:id), mau 28/11 man 05, 05b, 13.
 * Logic + API giu nguyen v2 pages-request.js / pages-kho.js. Form dung chung TrueNestForms (dirty, loi theo o, nut day),
 * chi doi khung: the tom tat v3 o dau, khung form gan lop r3 de CSS v3 ve lai o nhap + chip. */
(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI,
    Forms = root.TrueNestForms, R = root.TrueNestR3;
  var esc = R.esc, ic = R.ic, fill = R.fill;

  function pairs(values, label) {
    return (values || []).map(function (value) { return [value, label(value)]; });
  }
  function dots(used, total) {
    var out = '';
    for (var i = 0; i < total; i += 1) out += '<i class="r3-dot' + (i < used ? ' r3-dot--on' : '') + '"></i>';
    return '<span class="r3-dots" aria-hidden="true">' + out + '</span>';
  }

  App.route('/request/:id', '', function (ctx) {
    var data = null, formPage = null, alive = true, publicTexts = {}, storedTexts = {}, leaseOriginal = null, leaseInitial = null;
    try { storedTexts = JSON.parse(root.sessionStorage.getItem('request-texts-' + ctx.params.id) || '{}'); }
    catch (ignore) { storedTexts = {}; }

    function text(key) { return data && data.texts && data.texts[key] || storedTexts[key] || publicTexts[key] || ''; }
    function shell(kind, body) {
      ctx.el.innerHTML = R.page('data-request-state="' + esc(kind) + '"', body, text('edit_title_page') || text('edit_title'));
      R.bindState(ctx.el, load);
      App.refreshChrome();
    }
    function chipsHtml(s) {
      var out = [];
      if (s.beds_text) out.push('<span class="r3-chip r3-chip--sm">' + ic('bed', '', 16) + esc(s.beds_text) + '</span>');
      if (s.areas_text) out.push('<span class="r3-chip r3-chip--sm">' + ic('map', '', 16) + esc(s.areas_text) + '</span>');
      if (s.move_in_text) out.push('<span class="r3-chip r3-chip--sm">' + ic('calendar', '', 16) + esc(s.move_in_text) + '</span>');
      (s.chips || []).forEach(function (chip) {
        if (chip.kind === 'area') return;                       /* khu vuc da nam trong areas_text */
        out.push('<span class="r3-chip r3-chip--sm' + (chip.kind === 'excluded' ? ' r3-chip--attn' : '') + '">' +
          (chip.kind === 'pets' ? ic('paw', '', 16) : '') + esc(chip.text) + '</span>');
      });
      return out.length ? '<div class="r3-chips r3-mt12">' + out.join('') + '</div>' : '';
    }
    /* The dau (mau 05): gia + trang thai, chip nhu cau, dong luot sua/ngay con lai; Kho la dong dieu huong rieng. */
    function summaryCard(locked) {
      var s = data.summary || {}, request = data.request || {};
      var meter = '<div class="r3-req__s r3-mt12" data-request-meter><span><b>' + esc(s.left_text || text('edit_edits_left')) + '</b>' +
        (s.dots ? ' ' + dots(s.dots.used, s.dots.total) : '') + '</span><span> · ' + esc(text('edit_days_left')) + '</span></div>';
      return '<section class="r3-card r3-mt8" data-request-summary' + (locked ? '' : ' data-q="main"') + '>' +
        '<div class="r3-pricebar r3-pricebar--flush"><div><div class="r3-price" data-request-price>' + esc(s.price_num || s.price_text || '') +
        ' <small>' + esc(text('edit_price_unit_m') || text('edit_price_unit')) + '</small></div>' +
        '<div class="r3-req__s">' + esc(text('edit_searching') || fill(text('edit_used_badge'), { used: request.edits_used || 0 })) + '</div></div>' +
        (locked ? '' : '<span class="r3-st r3-st--open">' + esc(text('edit_state_open')) + '</span>') + '</div>' +
        chipsHtml(s) + (locked ? '' : meter) + '</section>';
    }
    function stockRow() {
      var st = data.stock;
      if (!st) return '';
      return '<div class="r3-grp r3-mt12">' + R.navRow({ icon: 'home', title: st.title, sub: st.sub, go: st.path, attrs: 'data-request-stock' }) + '</div>';
    }
    function headerHtml() {
      if (!data.summary) return '<p class="r3-lede">' + esc(text('edit_sub')) + '</p>';
      return summaryCard(false) + stockRow() + R.sech(text('edit_edit_head') || text('edit_budget_head'));
    }
    /* SPONSOR2 (mau 03): o tich cuoi form «Nhan them can tai tro» + link «Can tai tro la gi?»; chi hien khi Quan tri bat. */
    function sponsoredBlock() {
      var sp = data && data.sponsored, st = data && data.sponsored_texts;
      if (!sp || !sp.show || !st) return '';
      return '<div class="r3-mt12" data-request-sponsored><h3 class="v3-sponsor-grp">' + esc(st.sponsored_title || '') + '</h3><label class="v3-sponsor-box"><input type="checkbox" data-sponsored-switch' + (sp.on ? ' checked' : '') + '>' +
        '<span><b>' + esc(st.sponsored_optin) + '</b><span>' + esc(st.sponsored_note) + '</span></span></label>' +
        '<button type="button" class="v3-sponsor-what" data-sponsored-what aria-expanded="false">' + esc(st.sponsored_what_link) + '</button>' +
        '<p class="v3-sponsor-what-body" data-sponsored-what-body hidden>' + esc(st.sponsored_what) + '</p></div>';
    }
    /* RENTERCLOSE (Khanh 29/11): khach tu dong yeu cau cua minh; hoi lai bang showConfirm, loi hien ngay duoi nut. */
    var closing = false;
    function closeBlock() {
      return '<div class="r3-mt12" data-request-close-block><button type="button" class="r3-btn r3-btn--soft r3-btn--danger r3-btn--wide" data-request-close>' +
        esc(text('edit_btn_close')) + '</button><div class="r3-banner r3-banner--err r3-mt8" role="alert" data-request-close-error hidden>' +
        ic('alert', '', 18) + '<span>' + esc(text('edit_close_failed')) + '</span></div></div>';
    }
    function setClosing(on) {
      var button = ctx.el.querySelector('[data-request-close]');
      if (!button) return;
      button.disabled = on;
      button.setAttribute('aria-busy', on ? 'true' : 'false');
      button.textContent = text(on ? 'edit_closing' : 'edit_btn_close');
    }
    function showClosedState() {
      if (formPage) { formPage.destroy(); formPage = null; }
      shell('edit_closed', R.state('empty', { title: text('edit_closed_title'), body: text('edit_closed_body'), action: text('edit_open_bot') || text('hub_open_bot'), actionKind: 'open' }));
    }
    function askClose() {
      if (closing) return;
      PF.confirm(text('edit_close_confirm'), function (ok) {
        if (!ok || closing) return;
        closing = true;
        var box = ctx.el.querySelector('[data-request-close-error]');
        if (box) box.hidden = true;
        setClosing(true);
        API.renterClose(ctx.params.id).then(function () {
          closing = false;
          if (!alive) return;
          PF.haptic.success(); PF.setClosingConfirm(false); showClosedState();
        }, function (error) {
          closing = false;
          if (!alive) return;
          setClosing(false);
          PF.haptic.error();
          if (error && error.status === 401) { shell('edit_session_expired', R.state('expired', { title: text('edit_expired_title'), body: text('edit_session_expired'), action: text('edit_open_bot') || text('hub_open_bot'), actionKind: 'open' })); return; }
          if (error && error.status === 404) { shell('edit_empty', R.state('empty', { title: text('edit_title'), body: text('edit_empty'), action: text('edit_open_bot') || text('hub_open_bot'), actionKind: 'open' })); return; }
          var again = ctx.el.querySelector('[data-request-close-error]');
          if (again) { again.hidden = false; if (again.scrollIntoView) again.scrollIntoView({ block: 'center' }); }
        });
      });
    }
    ctx.el.addEventListener('click', function (event) {
      if (event.target.closest && event.target.closest('[data-request-close]')) askClose();
    });
    function locked() {
      var request = data.request, limit = request.reason === 'limit', key = limit ? 'edit_limit_reached' : 'edit_locked_' + request.reason;
      var s = data.summary || {};
      var rows = [[text('edit_budget_head'), s.price_text], [text('edit_field_bedrooms'), s.beds_text], [text('edit_field_areas'), s.areas_text],
        [text('edit_spec_move_in'), s.move_in_text]].filter(function (r) { return r[1]; });
      shell(limit ? 'edit_limit_reached' : key,
        '<section class="r3-card r3-mt8" data-state-block data-q="main"><div class="r3-lock"><span class="r3-lock__i">' + ic('lock') + '</span><div>' +
        '<div class="r3-req__t">' + esc(limit ? text('edit_limit_title') : text('edit_locked_title')) + '</div>' +
        (limit ? '' : '<div class="r3-req__s r3-mt8">' + esc(text(key)) + '</div>') +
        (limit ? dots(request.edits_used || 3, 3) : '') + '</div></div>' +
        '<button type="button" class="r3-btn r3-btn--soft r3-btn--wide r3-mt12" data-open-bot>' + esc(text('edit_open_bot') || text('hub_open_bot') || 'Bot') + '</button></section>' +
        (rows.length ? R.sech(text('edit_current')) + '<div class="r3-grp" data-request-readonly>' + rows.map(function (r) {
          return '<div class="r3-kv"><span>' + esc(r[0]) + '</span><b>' + esc(r[1]) + '</b></div>';
        }).join('') + '</div>' : '') + (request.status === 'closed' || request.status === 'expired' ? '' : closeBlock()));
    }
    function bedroomLabel(value) {
      if (value === 'studio') return text('edit_bedroom_studio');
      if (value === '4+') return text('edit_bedroom_4plus');
      return String(value);
    }
    function propertyLabel(value) { return text(value ? 'edit_property_' + value : 'edit_property_any'); }
    function leaseBucket(value) {
      if (value == null) return null;
      return Number(value) < 6 ? 3 : Number(value) < 12 ? 6 : 12;
    }
    function normalize(values) {
      function money(value) {
        if (value === '' || value == null) return null;
        var parsed = Forms.moneyParse(value).n;
        return isFinite(parsed) ? Math.round(parsed) : value;
      }
      return {
        min_price: money(values.min_price), max_price: money(values.max_price),
        accepted_bedrooms: (values.accepted_bedrooms || []).map(function (value) { return /^\d+$/.test(String(value)) ? Number(value) : value; }),
        areas: values.areas || [], property_type: values.property_type || null, move_in: values.move_in || null,
        lease_months: Number(values.lease_months) === leaseInitial ? leaseOriginal :
          (values.lease_months == null ? null : Number(values.lease_months)),
        furnishing: values.furnishing || null, softreq_keys: values.softreq_keys || [],
        pets: values.pets == null ? null : values.pets, excluded_areas: values.excluded_areas || []
      };
    }
    /* Forms ve vao ctx.el; gan lop r3 + thanh tieu de v3 sau moi lan ve khung. */
    function dress() {
      var form = ctx.el.querySelector('.tn-form');
      if (form && !form.hasAttribute('data-r3')) {
        form.classList.add('r3'); form.setAttribute('data-r3', ''); form.setAttribute('data-request-state', 'form');
        if (!ctx.el.querySelector('[data-page-header]')) form.insertAdjacentHTML('beforebegin', UI.pageHeader(text('edit_title_page') || text('edit_title')));
      }
      if (form && !ctx.el.querySelector('[data-request-sponsored]')) form.insertAdjacentHTML('beforeend', sponsoredBlock());
      R.bindSponsored(ctx.el);
      if (form && !ctx.el.querySelector('[data-request-close-block]')) form.insertAdjacentHTML('beforeend', closeBlock());   /* trong .r3 de an CSS v3 */
      /* Mau 03/12 (Khanh duyet): dong phu nhom Mong muon them nam ngay duoi tieu de, tren chip. */
      var wantsRow = ctx.el.querySelector('[data-row="softreq_keys"]'), wantsSub = wantsRow && wantsRow.querySelector('[data-hint="softreq_keys"]');
      if (wantsSub && wantsRow.firstElementChild && wantsRow.firstElementChild.nextElementSibling !== wantsSub) {
        wantsRow.firstElementChild.insertAdjacentElement('afterend', wantsSub);
        wantsSub.style.margin = '0 0 8px';
      }
      dressBudget(); dressMoveIn(); dressMulti(); ['property_type', 'excluded_areas'].forEach(dressCollapse);
    }
    /* Mau 05a: mot dong nhan "Ngan sach (d/thang)" + "Da doi" cho ca hai o; chu phu Tu/Den nam trong o truoc so. */
    function dressBudget() {
      var min = ctx.el.querySelector('[data-row="min_price"]'), max = ctx.el.querySelector('[data-row="max_price"]');
      var group = min && min.parentNode;
      if (!group || group.querySelector('[data-r3-bud]')) return;
      group.insertAdjacentHTML('afterbegin', '<div class="r3-bud__h" data-r3-bud><span>' + esc(text('edit_budget_label')) + '</span>' +
        '<span class="r3-dirty" data-r3-bud-dirty>' + esc(text('edit_changed')) + '</span></div>');
      [[min, 'edit_from'], [max, 'edit_to']].forEach(function (pair) {
        var row = pair[0], input = row && row.querySelector('input');
        if (!input) return;
        var box = document.createElement('div'), tag = document.createElement('span');
        box.className = 'r3-pfx'; tag.className = 'r3-req__s'; tag.textContent = text(pair[1]);
        input.insertAdjacentElement('beforebegin', box); box.appendChild(tag); box.appendChild(input);
      });
    }
    /* Mau 03/12: Ngay vao hien dd/mm/yyyy + icon lich; o ISO that van la nguon gia tri (forms.js khong doi). */
    function dressMoveIn() {
      var row = ctx.el.querySelector('[data-row="move_in"]'), input = row && row.querySelector('input[name="move_in"]');
      if (!input || row.querySelector('[data-r3-date]')) return;
      var box = document.createElement('div'), label = document.createElement('span');
      box.className = 'r3-dfield'; box.setAttribute('data-r3-date', ''); box.setAttribute('role', 'button'); box.tabIndex = 0;
      box.innerHTML = ic('calendar', '', 20); box.appendChild(label);
      function sync() {
        var m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(input.value || '').trim());
        label.textContent = m ? m[3] + '/' + m[2] + '/' + m[1] : 'dd/mm/yyyy';
        box.classList.toggle('is-empty', !m);
      }
      sync();
      input.addEventListener('input', sync); input.addEventListener('change', sync);
      box.addEventListener('keydown', function (event) { if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); box.click(); } });
      input.insertAdjacentElement('afterend', box);
    }
    /* Nhan goc phai cho o chon nhieu (Khu vuc, Mong muon them, Khu vuc khong muon). */
    function dressMulti() {
      [['areas', 'edit_multi_hint'], ['softreq_keys', 'edit_wants_hint'], ['excluded_areas', 'edit_multi_hint']].forEach(function (pair) {
        var lb = ctx.el.querySelector('[data-row="' + pair[0] + '"] .tn-fr__lb');
        if (!lb || lb.querySelector('.r3-multi') || !text(pair[1])) return;
        lb.insertAdjacentHTML('beforeend', '<span class="r3-multi">' + esc(text(pair[1])) + '</span>');
      });
    }
    /* Thu gon: chi hang chip dau + chip da chon; nut "Xem them (n)" mo rong tai cho. */
    var expanded = {};
    function dressCollapse(name) {
      var row = ctx.el.querySelector('[data-row="' + name + '"]'), seg = row && row.querySelector('.seg');
      if (!seg) return;
      var btns = [].slice.call(seg.querySelectorAll('button')), old = row.querySelector('[data-r3-more]');
      if (old) old.remove();
      btns.forEach(function (b) { b.hidden = false; });
      if (btns.length < 2) return;
      var top = btns[0].offsetTop, extra = btns.filter(function (b) { return b.offsetTop > top + 4; });
      if (!extra.length) return;
      var hide = expanded[name] ? [] : extra.filter(function (b) { return b.getAttribute('aria-pressed') !== 'true'; });
      hide.forEach(function (b) { b.hidden = true; });
      var more = document.createElement('button');
      more.type = 'button'; more.className = 'r3-more'; more.setAttribute('data-r3-more', name);
      more.setAttribute('aria-expanded', String(!!expanded[name]));
      more.textContent = expanded[name] ? text('edit_less') : text('edit_more') + ' (' + hide.length + ')';
      more.addEventListener('click', function () { expanded[name] = !expanded[name]; dressCollapse(name); });
      seg.insertAdjacentElement('afterend', more);
    }
    function mountForm() {
      var request = data.request, options = data.options, t = data.texts;
      leaseOriginal = request.fields.lease_months == null ? null : Number(request.fields.lease_months);
      leaseInitial = leaseBucket(leaseOriginal);
      var initial = Object.assign({}, request.fields, {
        min_price: request.fields.min_price == null ? '' : Forms.moneyFormat(request.fields.min_price),
        max_price: request.fields.max_price == null ? '' : Forms.moneyFormat(request.fields.max_price),
        property_type: request.fields.property_type || '',
        lease_months: leaseInitial
      });
      formPage = Forms.create(ctx, {
        renter: true, header: headerHtml, changedText: t.edit_changed, title: t.edit_title,
        sub: t.edit_days_left + ' · ' + t.edit_edits_left, mainText: t.btn_edit_save,
        texts: Object.assign({}, t, {
          form_invalid_title: t.edit_invalid, form_invalid_help: '',
          form_save_failed: t.edit_form_save_failed, form_error_generic: t.edit_form_error_generic,
          form_network_title: t.edit_error_network, form_network_text: t.edit_error_network
        }),
        values: initial, requireChange: true, showChanged: true,
        sections: [{ title: '', fields: [
          { name: 'min_price', label: t.edit_min_short, type: 'money' },
          { name: 'max_price', label: t.edit_max_short, type: 'money' },
          { name: 'accepted_bedrooms', label: t.edit_field_bedrooms, type: 'chips', multi: true, options: pairs(options.accepted_bedrooms, bedroomLabel) },
          { name: 'areas', label: t.edit_field_areas, type: 'chips', multi: true, options: pairs(options.areas, function (v) { return v; }) },
          { name: 'move_in', label: t.edit_field_move_in, type: 'date', hint: ' ' },
          { name: 'lease_months', label: t.edit_field_lease, type: 'chips', options: pairs(options.lease_months, function (v) { return t['edit_lease_' + v]; }) },
          { name: 'furnishing', label: t.edit_field_furnishing, type: 'chips', options: pairs(options.furnishing, function (v) { return t['edit_furn_' + v]; }) },
          { name: 'pets', label: t.edit_field_pets, type: 'chips', noClear: true, options: [['allowed', t.edit_pets_yes], ['none', t.edit_pets_no]] },
          { name: 'softreq_keys', label: t.edit_field_wants, type: 'chips', multi: true,
            options: pairs(options.softreq_keys, function (v) { return t['edit_want_' + v]; }),
            hint: t.edit_wants_sub },
          { name: 'property_type', label: t.edit_field_property_type, type: 'chips', options: pairs([''].concat(options.property_types), propertyLabel), noClear: true },
          { name: 'excluded_areas', label: t.edit_field_excluded_areas, type: 'chips', multi: true,
            options: pairs(options.excluded_areas || options.areas, function (v) { return v; }),
            hint: t.edit_excluded_buildings || '' }  /* CLIENTREAD3: tòa không nhận chỉ đọc, sửa qua bot */
        ] }],
        build: function (values) { return normalize(values); },
        send: function (changes) { return API.renterSave(ctx.params.id, changes); },
        onConflict: function (error, api) {
          if (error.status === 409) { api.banner('bad', (error.data || {}).text || t.edit_invalid, ''); return true; }
          return false;
        },
        afterPaint: dress,
        renderDone: function () {
          return '<section class="r3-state" data-request-done role="status"><span class="r3-state__i">' + ic('check', 'r3-ic--l', 32) + '</span>' +
            '<h2>' + esc(t.edit_saved) + '</h2></section>';
        },
        doneButtons: function () { return {}; }
      });
      dress();
      App.refreshChrome();
    }
    function showData() {
      if (!data || !data.request) { shell('edit_empty', R.state('empty', { title: text('edit_title'), body: text('edit_empty'), action: text('edit_open_bot') || text('hub_open_bot'), actionKind: 'open' })); return; }
      if (!data.request.editable) { locked(); return; }
      mountForm();
    }
    function load() {
      if (formPage) { formPage.destroy(); formPage = null; }
      shell('edit_loading', R.state('loading'));
      API.renterRequest(ctx.params.id).then(function (result) {
        if (!alive) return;
        data = result;
        try { root.sessionStorage.setItem('request-texts-' + ctx.params.id, JSON.stringify(result.texts || {})); }
        catch (ignore) { /* luu tam la tuy chon */ }
        showData();
      }, function (error) {
        if (!alive) return;
        if (error.status === 401) shell('edit_session_expired', R.state('expired', { title: text('edit_expired_title'), body: text('edit_session_expired'), action: text('edit_open_bot') || text('hub_open_bot'), actionKind: 'open' }));
        else if (error.status === 404) shell('edit_empty', R.state('empty', { title: text('edit_title'), body: text('edit_empty'), action: text('edit_open_bot') || text('hub_open_bot'), actionKind: 'open' }));
        else shell('edit_error_network', R.state('error', { title: text('edit_error_title'), body: text('edit_error_network'), action: text('edit_retry') || '↻', actionKind: 'retry' }));
      });
    }

    shell('edit_loading', R.state('loading'));
    API.renterTexts().then(function (result) {
      if (!alive) return;
      publicTexts = result && result.texts || {};
      load();
    }, function () { if (alive) load(); });
    return {
      buttons: function () { return formPage ? formPage.buttons() : {}; },
      onShow: function () { if (formPage && formPage.onShow) formPage.onShow(); },
      onHide: function () { if (formPage && formPage.onHide) formPage.onHide(); },
      confirmLeave: function (proceed, cancel) { if (formPage && formPage.confirmLeave) formPage.confirmLeave(proceed, cancel); else proceed(); },
      destroy: function () { alive = false; PF.setClosingConfirm(false); if (formPage) formPage.destroy(); }
    };
  });

  /* ---------- Kho can khop (mau 13): danh sach dong anh + tick tron, mot nut day "Xin xem N can". ---------- */
  var FALLBACK = { kho_page_title: 'TrueNest', kho_btn_retry: '↻', kho_btn_reopen: '↻', kho_btn_select: '—', kho_btn_ask: '{n}', kho_btn_ask_one: '1' };

  App.route('/kho/:id', '', function (ctx) {
    var data = null, boot = {}, picked = {}, alive = true, sending = false, screen = 'loading', error = '';

    function t(key) { return (data && data.texts && data.texts[key]) || boot[key] || FALLBACK[key] || ''; }
    function chosen() { return Object.keys(picked).filter(function (key) { return picked[key]; }); }
    function shell(inner) {
      ctx.el.innerHTML = R.page('data-kho-page data-view="list"', inner, t('kho_title') || t('kho_page_title'));
      App.refreshChrome();
    }
    function state(kind) {
      screen = kind;
      if (kind === 'loading') { shell('<div data-kho-state="loading">' + R.state('loading') + '</div>'); return; }
      var spec = {
        empty: ['empty', 'kho_empty_title', 'kho_empty_body', '<button type="button" class="r3-btn" data-kho-edit>' + esc(t('kho_btn_edit')) + '</button>' +
          '<button type="button" class="r3-btn r3-btn--soft" data-kho-close>' + esc(t('kho_btn_back')) + '</button>'],
        error: ['error', 'kho_error_title', 'kho_error_body', '<button type="button" class="r3-btn" data-kho-retry data-retry>' + esc(t('kho_btn_retry')) + '</button>'],
        expired: ['expired', 'kho_expired_title', 'kho_expired_body', '<button type="button" class="r3-btn" data-kho-reopen data-open-bot>' + esc(t('kho_btn_reopen')) + '</button>']
      }[kind];
      shell('<div data-kho-state="' + kind + '">' + R.state(spec[0], { title: t(spec[1]), body: t(spec[2]) }).replace('</section>', spec[3] + '</section>') + '</div>');
      var edit = ctx.el.querySelector('[data-kho-edit]');
      if (edit) edit.addEventListener('click', function () { App.go('/request/' + ctx.params.id); });
      ctx.el.querySelectorAll('[data-kho-close],[data-kho-reopen]').forEach(function (b) { b.addEventListener('click', function () { PF.close(); }); });
      var retry = ctx.el.querySelector('[data-kho-retry]');
      if (retry) retry.addEventListener('click', load);
    }
    function position(item) {
      var value = item.price_position || {}, kind = value.state || 'unknown';
      return '<span class="r3-lr__l3 r3-pos r3-pos--' + esc(kind) + '" data-price-position="' + esc(kind) + '">' + esc(value.text || '') + '</span>';
    }
    function row(item) {
      var on = !!picked[item.key];
      return '<div class="r3-lr' + (item.incomplete ? ' r3-lr--low' : '') + '" data-kho-item data-kho-key="' + esc(item.key) + '" data-kho-price="' + Number(item.price_vnd) +
        '" aria-selected="' + on + '"><span class="r3-lr__ph">' + (item.thumb ? '<img src="' + esc(item.thumb) + '" alt="">' :
        '<span class="r3-nophoto" data-photo-empty>' + ic('home', '', 22) + '</span>') + '</span>' +
        '<span class="r3-lr__b"><span class="r3-lr__l1">' + esc(item.title) + '</span><span class="r3-lr__l2">' + esc(item.meta || '') + '</span>' + position(item) + '</span>' +
        '<span class="r3-lr__side"><span class="r3-lr__pr" data-num><small>' + esc(String(t('kho_from_price')).split('{price}')[0]) + '</small>' + esc(item.price_text) + '</span>' +
        '<button type="button" class="r3-tick' + (on ? ' r3-tick--on' : '') + '" data-kho-pick="' + esc(item.key) + '" aria-pressed="' + on + '" aria-label="' + esc(item.title) + '">' +
        (on ? ic('check', '', 16) : '') + '</button></span></div>';
    }
    function paint() {
      if (!data.items.length) { state('empty'); return; }
      screen = 'ready';
      var items = data.items, out = '', headed = false;
      items.forEach(function (item) {
        if (item.incomplete && !headed) {
          headed = true;
          out += '</div>' + R.sech(t('kho_incomplete_heading')).replace('class="r3-sech"', 'class="r3-sech" data-kho-incomplete-heading') + '<div class="r3-grp r3-grp--img">';
        }
        out += row(item);
      });
      shell((data.read_only ? '<div class="r3-banner" data-read-only>' + ic('lock', '', 18) + '<span>' + esc(data.read_only_text || '') + '</span></div>' : '') +
        '<p class="r3-lede">' + esc(t('kho_hint')) + '</p>' +
        '<div class="r3-kho-bar r3-mt12"><span class="r3-chip r3-chip--sm" data-kho-request>' + ic('doc', '', 16) + esc(data.request && data.request.summary || '') + '</span>' +
        '<span class="r3-mono r3-kho-sort">' + esc(fill(t('kho_sort'), { n: items.length })) + '</span></div>' +
        (error ? '<div class="r3-banner r3-banner--err" role="alert">' + ic('alert', '', 18) + '<span>' + esc(error) + '</span></div>' : '') +
        '<div class="r3-grp r3-grp--img r3-mt12" data-q="main">' + out + '</div>');
      ctx.el.querySelectorAll('[data-kho-pick]').forEach(function (button) {
        button.addEventListener('click', function () {
          if (data.read_only) return;
          var key = button.getAttribute('data-kho-pick');
          picked[key] = !picked[key]; error = '';
          PF.haptic.select(); paint();
        });
      });
    }
    function askAgain(changed) {   /* quyet dinh 40: gia doi; "Co" la hoi lai voi gia moi */
      PF.confirm(changed.question, function (ok) {
        if (!ok) { load(); return; }
        var seen = {}; seen[changed.key] = changed.price_vnd;
        API.renterStockAsk(ctx.params.id, [changed.key], seen).then(function (result) {
          if (result && result.price_changed && result.price_changed.length) { askAgain(result.price_changed[0]); return; }
          App.go(result && result.next ? result.next : '/offers/' + ctx.params.id);
        }, function () { load(); });
      });
    }
    function send() {
      var keys = chosen();
      if (!keys.length || sending) return;
      sending = true; error = ''; App.refreshChrome();
      var seen = {}; (data.items || []).forEach(function (item) { if (keys.indexOf(item.key) >= 0) seen[item.key] = item.price_vnd; });
      API.renterStockAsk(ctx.params.id, keys, seen).then(function (result) {
        if (!alive) return;
        sending = false;
        if (result && result.price_changed && result.price_changed.length) { askAgain(result.price_changed[0]); return; }
        PF.haptic.success();
        App.go(result && result.next ? result.next : '/offers/' + ctx.params.id);
      }, function (failure) {
        if (!alive) return;
        sending = false;
        if (failure.status === 401) { state('expired'); return; }
        error = t('kho_error_body'); load();
      });
    }
    function load() {
      state('loading');
      API.renterStock(ctx.params.id).then(function (result) {
        if (!alive) return;
        data = result; data.items = data.items || [];
        var keys = {};
        data.items.forEach(function (item) { keys[item.key] = true; });
        Object.keys(picked).forEach(function (key) { if (!keys[key]) delete picked[key]; });
        paint();
      }, function (failure) {
        if (!alive) return;
        if (failure.status === 401) state('expired');
        else if (failure.status === 404) state('empty');
        else state('error');
      });
    }

    API.renterKhoTexts().then(function (result) {
      if (!alive) return;
      boot = result && result.texts || {};
      if (screen !== 'ready') state(screen);
    }, function () {});
    load();
    return {
      buttons: function () {
        if (screen !== 'ready' || !data || data.read_only || !data.items.length) return {};
        var n = chosen().length;
        return { main: { text: n ? (n === 1 ? t('kho_btn_ask_one') : fill(t('kho_btn_ask'), { n: n })) : t('kho_btn_select'),
          disabled: !n, loading: sending, onClick: send } };
      },
      destroy: function () { alive = false; }
    };
  });
})(window);
