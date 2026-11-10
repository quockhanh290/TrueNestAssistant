(function (root) {
  'use strict';
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI;

  App.route('/me/profile', '', function (ctx) {
    var alive = true, texts = {}, profile = null, state = 'loading', deleting = false;
    function t(key, slots) {
      return String(texts[key] || '').replace(/\{([^}]+)\}/g, function (_, name) {
        return slots && slots[name] != null ? String(slots[name]) : '';
      });
    }
    function block(kind, title, copy, action) {
      return '<section class="renter-state" data-state-block role="status"><span class="renter-state__icon" aria-hidden="true">' +
        UI.ICON[(kind === 'error' ? 'alert' : kind === 'expired' ? 'lock' : 'home')](28) + '</span><h2>' +
        UI.esc(title) + '</h2><p>' + UI.esc(copy) + '</p>' + (action ? '<button type="button" ' + action.attr + '>' +
        UI.esc(action.text) + '</button>' : '') + '</section>';
    }
    function shell(next, body) {
      state = next;
      ctx.el.innerHTML = '<main class="profile-page" data-renter data-profile-page data-profile-state="' + next + '">' + body + '</main>';
      var retry = ctx.el.querySelector('[data-retry]'); if (retry) retry.addEventListener('click', load);
      var open = ctx.el.querySelector('[data-open-bot]'); if (open) open.addEventListener('click', function () { PF.close(); });
      ctx.el.querySelectorAll('[data-go]').forEach(function (row) { row.addEventListener('click', function () { App.go(row.getAttribute('data-go')); }); });
      App.refreshChrome();
    }
    function row(kind, title, sub, path) {
      var icon = { requests: 'doc', viewings: 'calendar', contacts: 'phone', retention: 'lock' }[kind] || 'home';
      return '<button type="button" class="profile-row" data-profile-row="' + kind + '"' +
        (path ? ' data-go="' + UI.esc(path) + '"' : '') + '><i class="profile-row__icon" aria-hidden="true">' + UI.ICON[icon](20) +
        '</i><span><strong>' + UI.esc(title) + '</strong><small>' +
        UI.esc(sub) + '</small></span>' + (path ? '<b aria-hidden="true">›</b>' : '') + '</button>';
    }
    function cell(kind, label, value, path) {
      var tag = path ? 'button type="button" data-go="' + UI.esc(path) + '"' : 'div';
      return '<' + tag + ' data-profile-cell="' + kind + '"><small>' + UI.esc(label) + '</small><strong>' + UI.esc(value == null || value === '' ? '—' : value) + '</strong></' + (path ? 'button' : 'div') + '>';
    }
    function paint(data) {
      texts = data.texts || texts; profile = data.profile; ctx.setTitle(t('profile_title'));
      if (!profile) { shell('empty', block('empty', t('profile_empty_title'), t('profile_empty_body'))); return; }
      var need = profile.need, initial = String(profile.name || '?').charAt(0).toUpperCase();
      var chips = '<span data-chip>' + UI.esc(need.open ? t('profile_active') : t('profile_ended')) + '</span>' +
        (need.areas || []).map(function (area) { return '<span data-chip>' + UI.esc(area) + '</span>'; }).join('') +
        (need.pets ? '<span data-chip data-pets>' + UI.esc(t('profile_pets')) + '</span>' : '');
      var cells = cell('bedrooms', t('profile_cell_bedrooms'), (need.bedrooms || []).join(', ')) +
        cell('budget', t('profile_cell_budget'), need.budget_text) + cell('areas', t('profile_cell_areas'), (need.areas || []).join(', ')) +
        cell('move_in', t('profile_cell_move_in'), need.move_in_text) + cell('kept', t('profile_cell_kept'), String(profile.kept.count), profile.kept.path) +
        cell('language', t('profile_cell_language'), profile.language_text);
      var activity = row('requests', t('profile_requests'), t('profile_requests_sub', profile.requests), profile.requests.path) +
        row('viewings', t('profile_viewings'), t('profile_viewings_sub', profile.viewings), profile.viewings.path) +
        profile.logs.map(function (log) { return row('contacts', log.summary, t('profile_contacts_sub'), log.path); }).join('') +
        row('retention', t('profile_keep_until'), t('profile_keep_until_sub'), null);
      shell('ready', '<section class="profile-card" data-q="main"><header><span data-avatar>' + UI.esc(initial) + '</span><div>' +
        (profile.name ? '<h1 data-profile-name>' + UI.esc(profile.name) + '</h1>' : '') + '<p>' + UI.esc(t('profile_sub')) +
        '</p></div></header><div class="profile-chips" data-profile-chips>' + chips + '</div><div class="profile-cells" data-profile-cells>' +
        cells + '</div></section><section class="profile-list"><h2>' + UI.esc(t('profile_group')) + '</h2>' + activity +
        '</section><p class="profile-delete-note" data-profile-delete-note>' + UI.esc(t('profile_delete_note')) + '</p>');
    }
    function remove() {
      PF.confirm(t('profile_delete_confirm'), function (ok) {
        if (!ok || deleting) return;
        deleting = true; App.refreshChrome();
        API.deleteRenterProfile().then(function () {
          deleting = false; PF.haptic.success(); profile = null;
          if (alive) shell('empty', block('empty', t('profile_empty_title'), t('profile_deleted')));
        }, function (error) {
          deleting = false; PF.haptic.error();
          if (!alive) return;
          if (error.status === 401) shell('expired', block('expired', t('hub_expired'), t('hub_expired_body'), { attr: 'data-open-bot', text: t('hub_open_bot') }));
          else shell('error', block('error', t('hub_error'), t('hub_error_body'), { attr: 'data-retry', text: t('hub_retry') }));
        });
      });
    }
    function load() {
      shell('loading', '<div class="renter-skeleton" data-skeleton></div><div class="renter-skeleton" data-skeleton></div>');
      API.renterProfile().then(function (data) { if (alive) paint(data); }, function (error) {
        if (!alive) return;
        if (error.status === 401) shell('expired', block('expired', texts.hub_expired || '', texts.hub_expired_body || '', { attr: 'data-open-bot', text: texts.hub_open_bot || '' }));
        else shell('error', block('error', texts.hub_error || '', texts.hub_error_body || '', { attr: 'data-retry', text: texts.hub_retry || '' }));
      });
    }
    API.renterHubTexts().then(function (result) { texts = result.texts || {}; load(); }, load);
    return { buttons: function () {
      if (state !== 'ready' || !profile) return {};
      return { main: { text: t('profile_delete'), destructive: true, loading: deleting, onClick: remove } };
    }, destroy: function () { alive = false; } };
  });
})(window);
