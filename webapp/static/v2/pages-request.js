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
    function state(kind, retry) {
      var message = text(kind), retryText = text('edit_retry');
      var showRetry = retry || !message;
      ctx.el.innerHTML = '<main class="tn-page" data-request-state="' + UI.esc(kind) + '">' +
        '<div class="tn-card tn-empty" role="status">' +
        (message ? '<p>' + UI.esc(message) + '</p>' : '') +
        (showRetry ? '<button type="button" class="tn-btn tn-btn--soft" data-retry aria-label="' +
          UI.esc(retryText) + '">' + (retryText ? UI.esc(retryText) : '↻') + '</button>' : '') +
        '</div></main>';
      var button = ctx.el.querySelector('[data-retry]');
      if (button) button.addEventListener('click', load);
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
        move_in: values.move_in || null, max_brokers: Number(values.max_brokers),
        pets: values.pets, excluded_areas: values.excluded_areas || []
      };
    }
    function mountForm() {
      var request = data.request, options = data.options, t = data.texts;
      ctx.setTitle(t.edit_title);
      var initial = Object.assign({}, request.fields, {
        min_price: request.fields.min_price == null ? '' : Forms.moneyFormat(request.fields.min_price),
        max_price: request.fields.max_price == null ? '' : Forms.moneyFormat(request.fields.max_price),
        property_type: request.fields.property_type || '',
        max_brokers: String(request.fields.max_brokers)
      });
      formPage = Forms.create(ctx, {
        title: t.edit_title,
        sub: t.edit_days_left + ' · ' + t.edit_edits_left,
        mainText: t.btn_edit_save,
        texts: Object.assign({}, t, {
          form_invalid_title: t.edit_invalid, form_invalid_help: '',
          form_save_failed: t.edit_form_save_failed, form_error_generic: t.edit_form_error_generic,
          form_network_title: t.edit_error_network, form_network_text: t.edit_error_network
        }),
        values: initial, requireChange: true, showChanged: true,
        sections: [{ fields: [
          { name: 'min_price', label: t.edit_field_min_price, type: 'money' },
          { name: 'max_price', label: t.edit_field_max_price, type: 'money' },
          { name: 'accepted_bedrooms', label: t.edit_field_bedrooms, type: 'chips', multi: true,
            options: pairs(options.accepted_bedrooms, bedroomLabel) },
          { name: 'areas', label: t.edit_field_areas, type: 'chips', multi: true,
            options: pairs(options.areas, function (value) { return value; }) },
          { name: 'property_type', label: t.edit_field_property_type, type: 'chips',
            options: pairs([''].concat(options.property_types), propertyLabel), noClear: true },
          { name: 'move_in', label: t.edit_field_move_in, type: 'date', hint: ' ' },
          { name: 'max_brokers', label: t.edit_field_max_brokers, type: 'chips', noClear: true,
            options: pairs(options.max_brokers.map(String), function (value) { return value; }) },
          { name: 'pets', label: t.edit_field_pets, type: 'chips', noClear: true,
            options: [['allowed', t.edit_pets_yes], ['none', t.edit_pets_no]] },
          { name: 'excluded_areas', label: t.edit_field_excluded_areas, type: 'chips', multi: true,
            options: pairs(options.excluded_areas || options.areas, function (value) { return value; }) }
        ]}],
        build: function (values) { return normalize(values); },
        send: function (changes) { return API.renterSave(ctx.params.id, changes); },
        afterPaint: function (body) {
          body.querySelectorAll('[data-chips="max_brokers"] button').forEach(function (button) {
            var disabled = Number(button.getAttribute('data-v')) < request.min_brokers;
            button.disabled = disabled;
            if (disabled) button.title = t.edit_below_proposed;
          });
        },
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
    function mountLimitForm() {
      var request = data.request, options = data.options, t = data.texts;
      ctx.setTitle(t.edit_title);
      formPage = Forms.create(ctx, {
        title: t.edit_title,
        sub: t.edit_limit_reached,
        mainText: t.btn_edit_save,
        texts: Object.assign({}, t, {
          form_invalid_title: t.edit_invalid, form_invalid_help: '',
          form_save_failed: t.edit_form_save_failed, form_error_generic: t.edit_form_error_generic,
          form_network_title: t.edit_error_network, form_network_text: t.edit_error_network
        }),
        values: { max_brokers: String(request.fields.max_brokers) },
        requireChange: true, showChanged: true,
        sections: [{ fields: [{
          name: 'max_brokers', label: t.edit_field_max_brokers, type: 'chips', noClear: true,
          options: pairs(options.max_brokers.map(String), function (value) { return value; })
        }] }],
        build: function (values) { return { max_brokers: Number(values.max_brokers) }; },
        send: function (changes) { return API.renterSave(ctx.params.id, changes); },
        afterPaint: function (body) {
          body.querySelectorAll('[data-chips="max_brokers"] button').forEach(function (button) {
            var disabled = Number(button.getAttribute('data-v')) < request.min_brokers;
            button.disabled = disabled;
            if (disabled) button.title = t.edit_below_proposed;
          });
        },
        onConflict: function (error, api) {
          if (error.status === 409) {
            api.banner('bad', error.data && error.data.text || t.edit_invalid, '');
            return true;
          }
          return false;
        },
        renderDone: function () { return '<div></div>'; },
        afterDone: function (result) {
          data = result;
          root.setTimeout(function () {
            if (!alive) return;
            if (formPage) formPage.destroy();
            formPage = null;
            showData();
          }, 0);
        },
        doneButtons: function () { return {}; }
      });
      App.refreshChrome();
    }
    function showData() {
      if (!data || !data.request) { state('edit_empty', false); return; }
      if (!data.request.editable) {
        if (data.request.reason === 'limit') { mountLimitForm(); return; }
        state('edit_locked_' + data.request.reason, false);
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

    API.renterTexts().then(function (result) {
      if (!alive) return;
      publicTexts = result && result.texts || {};
      if (publicTexts.edit_title) ctx.setTitle(publicTexts.edit_title);
      load();
    }, function () {
      if (alive) load();
    });
    return {
      noBack: true,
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
