/* Renter request editor. Forms owns dirty tracking; the router owns the actionbar. */
(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform,
    Forms = root.TrueNestForms, UI = root.TrueNestUI;

  function pairs(values, label) {
    return (values || []).map(function (value) { return [value, label(value)]; });
  }

  App.route('/request/:id', '', function (ctx) {
    var data = null, formPage = null, alive = true, errorState = null, publicTexts = {};
    var storedTexts = {};
    try { storedTexts = JSON.parse(root.sessionStorage.getItem('request-texts-' + ctx.params.id) || '{}'); }
    catch (ignore) { storedTexts = {}; }

    function text(key) {
      return data && data.texts && data.texts[key] || storedTexts[key] || publicTexts[key] || '';
    }
    function head(withSub) {
      return '<div class="req-head"><h1>' + UI.esc(text('edit_title')) + '</h1>' +
        (withSub && text('edit_sub') ? '<p>' + UI.esc(text('edit_sub')) + '</p>' : '') + '</div>';
    }
    function dotsHtml(used, total) {
      var out = '';
      for (var i = 0; i < total; i++) out += '<i class="req-dot' + (i < used ? ' is-used' : '') + '"></i>';
      return '<span class="req-dots" aria-hidden="true">' + out + '</span>';
    }
    /* One card for every non-form state: icon, title, sentence, optional dots, optional button (mock 15/11). */
    function state(kind, retry, opts) {
      opts = opts || {};
      var icon = { edit_loading: 'clock', edit_empty: 'doc', edit_error_network: 'alert', edit_session_expired: 'clock' }[kind] ||
        (opts.locked ? 'lock' : 'alert');
      if (kind === 'edit_loading') {
        ctx.el.innerHTML = '<main class="tn-page" data-renter data-request-state="edit_loading" role="status" aria-label="' + UI.esc(text('edit_loading')) + '">' +
          head(false) + '<div class="req-sk req-sk--card" data-skeleton></div><div class="req-sk req-sk--row" data-skeleton></div><div class="req-sk req-sk--row" data-skeleton></div></main>';
        App.refreshChrome();
        return;
      }
      var title = opts.title || (kind === 'edit_session_expired' ? text('edit_expired_title') :
        kind === 'edit_error_network' ? text('edit_error_title') : text('edit_title'));
      var message = opts.message || text(kind), action = '';
      if (retry) action = '<button type="button" class="tn-btn tn-btn--soft" data-retry>' + (text('edit_retry') ? UI.esc(text('edit_retry')) : '↻') + '</button>';
      else if (kind === 'edit_session_expired' || kind === 'edit_empty' || opts.locked) action = '<button type="button" class="tn-btn tn-btn--soft" data-open-bot>' + UI.esc(text('edit_open_bot') || text('hub_open_bot') || 'Bot') + '</button>';
      ctx.el.innerHTML = '<main class="tn-page" data-renter data-request-state="' + UI.esc(kind) + '">' + head(false) +
        '<section class="renter-state req-state" data-state-block data-q="main" role="status"><span class="renter-state__icon" aria-hidden="true">' +
        UI.ICON[icon](28) + '</span><h2>' + UI.esc(title) + '</h2>' + (message ? '<p>' + UI.esc(message) + '</p>' : '') +
        (opts.dots ? dotsHtml(opts.dots.used, opts.dots.total) : '') + action + '</section></main>';
      var button = ctx.el.querySelector('[data-retry]');
      if (button) button.addEventListener('click', load);
      var open = ctx.el.querySelector('[data-open-bot]');
      if (open) open.addEventListener('click', function () { PF.close(); });
      App.refreshChrome();
    }
    function bedroomLabel(value) {
      if (value === 'studio') return text('edit_bedroom_studio');
      if (value === '4+') return text('edit_bedroom_4plus');
      return String(value);
    }
    function propertyLabel(value) {
      return text(value ? 'edit_property_' + value : 'edit_property_any');
    }
    function normalize(values) {
      function number(value) { return value === '' || value == null ? null : Number(value); }
      function money(value) {
        if (value === '' || value == null) return null;
        var parsed = Forms.moneyParse(value).n;
        return isFinite(parsed) ? Math.round(parsed) : value;
      }
      return {
        min_price: money(values.min_price), max_price: money(values.max_price),
        accepted_bedrooms: (values.accepted_bedrooms || []).map(function (value) {
          return /^\d+$/.test(String(value)) ? Number(value) : value;
        }),
        areas: values.areas || [], property_type: values.property_type || null,
        move_in: values.move_in || null,
        pets: values.pets, excluded_areas: values.excluded_areas || []
      };
    }
    function ico(name, size) { return (UI.ICON[name] || UI.ICON.doc)(size || 18); }
    function headerHtml() {
      var s = data.summary, request = data.request, st = data.stock;
      if (!s) return head(true);
      var used = request.edits_used || 0;
      var chips = (s.chips || []).map(function (chip) {
        var tone = chip.kind === 'area' ? ' chip--blue' : chip.kind === 'excluded' ? ' chip--attn' : '';
        return '<span class="chip' + tone + '">' + (chip.kind === 'pets' ? ico('paw', 15) : '') + UI.esc(chip.text) + '</span>';
      }).join('');
      var meter = '<div class="req-meter" data-request-meter><span>' + ico('doc', 16) + ' ' + UI.esc(s.left_text || text('edit_edits_left')) +
        (s.dots ? ' ' + dotsHtml(s.dots.used, s.dots.total) : '') + '</span><span>' + ico('clock', 16) + ' ' + UI.esc(text('edit_days_left')) + '</span></div>';
      var stock = st ? '<button type="button" class="req-card req-link" data-request-stock data-go="' + UI.esc(st.path) + '">' +
        '<span class="req-stack">' + (st.thumbs || []).map(function (url) { return '<img src="' + UI.esc(url) + '" alt="" loading="lazy">'; }).join('') + '</span>' +
        '<span class="req-link__b"><strong>' + UI.esc(st.title) + '</strong><small>' + UI.esc(st.sub) + '</small></span>' +
        '<span class="me-chevron" aria-hidden="true">›</span></button>' : '';
      return head(true) + '<section class="req-card req-now" data-request-summary data-q="main"><div class="req-cap"><span>' + UI.esc(text('edit_current')) +
        '</span><span class="chip chip--attn">' + UI.esc(text('edit_used_badge').replace('{used}', used)) + '</span></div>' +
        '<div class="req-band"><div><span class="req-price">' + UI.esc(s.price_text) + '</span><span class="req-per">' + UI.esc(text('edit_price_unit')) + '</span></div>' +
        '<small>' + ico('check', 16) + ' ' + UI.esc(text('edit_state_open')) + '</small></div>' +
        '<div class="spec-grid spec-grid--3">' +
        [['bed', s.beds_text, 'edit_field_bedrooms'], ['map', s.areas_text, 'edit_field_areas'], ['calendar', s.move_in_text, 'edit_spec_move_in']].map(function (cell) {
          return '<div class="spec">' + ico(cell[0], 18) + '<span class="spec__v">' + UI.esc(cell[1]) + '</span><span class="spec__l">' + UI.esc(text(cell[2])) + '</span></div>';
        }).join('') + '</div>' + (chips ? '<div class="chips">' + chips + '</div>' : '') + meter + '</section>' + stock;
    }
    function mountForm() {
      var request = data.request, options = data.options, t = data.texts;
      ctx.setTitle(t.edit_title);
      var initial = Object.assign({}, request.fields, {
        min_price: request.fields.min_price == null ? '' : Forms.moneyFormat(request.fields.min_price),
        max_price: request.fields.max_price == null ? '' : Forms.moneyFormat(request.fields.max_price),
        property_type: request.fields.property_type || ''
      });
      formPage = Forms.create(ctx, {
        renter: true, header: headerHtml, changedText: t.edit_changed,
        title: t.edit_title,
        sub: t.edit_days_left + ' · ' + t.edit_edits_left,
        mainText: t.btn_edit_save,
        texts: Object.assign({}, t, {
          form_invalid_title: t.edit_invalid, form_invalid_help: '',
          form_save_failed: t.edit_form_save_failed, form_error_generic: t.edit_form_error_generic,
          form_network_title: t.edit_error_network, form_network_text: t.edit_error_network
        }),
        values: initial, requireChange: true, showChanged: true,
        sections: [{ title: t.edit_budget_head, fields: [
          { name: 'move_in', label: t.edit_field_move_in, type: 'date', hint: ' ' },
          { name: 'min_price', label: t.edit_min_short, type: 'money' },
          { name: 'max_price', label: t.edit_max_short, type: 'money' },
          { name: 'accepted_bedrooms', label: t.edit_field_bedrooms, type: 'chips', multi: true,
            options: pairs(options.accepted_bedrooms, bedroomLabel) },
          { name: 'areas', label: t.edit_field_areas, type: 'chips', multi: true,
            options: pairs(options.areas, function (value) { return value; }) },
          { name: 'property_type', label: t.edit_field_property_type, type: 'chips',
            options: pairs([''].concat(options.property_types), propertyLabel), noClear: true },
          { name: 'pets', label: t.edit_field_pets, type: 'chips', noClear: true,
            options: [['allowed', t.edit_pets_yes], ['none', t.edit_pets_no]] },
          { name: 'excluded_areas', label: t.edit_field_excluded_areas, type: 'chips', multi: true,
            options: pairs(options.excluded_areas || options.areas, function (value) { return value; }) }
        ]}],
        build: function (values) { return normalize(values); },
        send: function (changes) { return API.renterSave(ctx.params.id, changes); },
        onConflict: function (error, api) {
          var detail = error.data || {};
          if (error.status === 409) {
            api.banner('bad', detail.text || t.edit_invalid, '');
            return true;
          }
          return false;
        },
        renderDone: function () {
          return '<div class="tn-card tn-done" role="status"><p>' + UI.esc(t.edit_saved) + '</p></div>';
        },
        doneButtons: function () { return {}; }
      });
      App.refreshChrome();
    }
    function showData() {
      if (!data || !data.request) { state('edit_empty', false); return; }
      if (!data.request.editable) {
        var limit = data.request.reason === 'limit', key = limit ? 'edit_limit_reached' : 'edit_locked_' + data.request.reason;
        state(key, false, {
          locked: true, title: limit ? text('edit_limit_title') : text('edit_locked_title'),
          message: limit ? '' : text(key), dots: limit ? { used: data.request.edits_used || 3, total: 3 } : null
        });
        return;
      }
      mountForm();
    }
    function load() {
      if (formPage) { formPage.destroy(); formPage = null; }
      state('edit_loading', false);
      API.renterRequest(ctx.params.id).then(function (result) {
        if (!alive) return;
        data = result; errorState = null;
        try { root.sessionStorage.setItem('request-texts-' + ctx.params.id, JSON.stringify(result.texts || {})); }
        catch (ignore) { /* storage is optional */ }
        showData();
      }, function (error) {
        if (!alive) return;
        errorState = error;
        if (error.status === 401) state('edit_session_expired', false);
        else if (error.status === 404) state('edit_empty', false);
        else state('edit_error_network', true);
      });
    }

    state('edit_loading', false);
    API.renterTexts().then(function (result) {
      if (!alive) return;
      publicTexts = result && result.texts || {};
      if (publicTexts.edit_title) ctx.setTitle(publicTexts.edit_title);
      load();
    }, function () {
      if (alive) load();
    });
    return {
      buttons: function () { return formPage ? formPage.buttons() : {}; },
      onShow: function () { if (formPage && formPage.onShow) formPage.onShow(); },
      onHide: function () { if (formPage && formPage.onHide) formPage.onHide(); },
      confirmLeave: function (proceed, cancel) {
        if (formPage && formPage.confirmLeave) formPage.confirmLeave(proceed, cancel); else proceed();
      },
      destroy: function () {
        alive = false; PF.setClosingConfirm(false);
        if (formPage) formPage.destroy();
      }
    };
  });
})(window);
