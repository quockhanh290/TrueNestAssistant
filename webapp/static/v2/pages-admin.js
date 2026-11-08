(function (root) {
  'use strict';
  /* ADMINCFG: trang quản trị cấu hình. /admin = trang chính (Đổi lần cuối + 4 nhóm + Nhật ký),
   * /admin/:group = một nhóm (broker | renter | money | system), /admin/log = nhật ký thay đổi.
   * Dữ liệu và quyền do máy chủ quyết (GET/PUT /api/admin/settings, chỉ ADMIN_TELEGRAM_ID); người khác nhận 403.
   * Mọi lời gọi mạng đi qua TrueNestAPI; màu chỉ qua biến trong tokens.css (admin.css). */
  var App = root.TrueNestApp, API = root.TrueNestAPI, PF = root.TrueNestPlatform, UI = root.TrueNestUI;
  var esc = UI.esc, nf = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 2 });

  var GROUP_ICON = { broker: 'users', renter: 'user', money: 'wallet', system: 'settings' };
  var GROUP_SUB = {
    broker: 'Gửi nhóm, tin đăng, nhắc việc',
    renter: 'Giờ yên lặng, hạn yêu cầu, ưu tiên môi giới',
    money: 'Phí, giá Premium, dùng thử, gói test',
    system: 'Dịch AI, AI đọc bài, hạn mức AI'
  };
  var ROW_ICON = {
    BROADCAST_DAILY_LIMIT: 'share', BROADCAST_WEEKLY_LIMIT: 'share', BROADCAST_COOLDOWN_HOURS: 'clock',
    LISTING_RATE_FREE_PER_HOUR: 'doc', LISTING_RATE_PREMIUM_PER_HOUR: 'doc', SEND_MAX_LISTINGS: 'users', REMIND_DAILY_CAP: 'bell',
    RENTER_QUIET_START: 'clock', RENTER_QUIET_END: 'clock', RENTER_FIRST_NOTICE_MINUTES: 'bell', RENTER_NOTICE_GAP_MINUTES: 'bell',
    RENTER_NO_OFFER_INVITE_MINUTES: 'clock', RENTER_REQUEST_DAYS: 'calendar', RENTER_REQUESTS_PER_WEEK: 'doc', RENTER_EDITS_MAX: 'pencil',
    LEAD_BROKERS_PER_ROUND: 'users', LEAD_PRIORITY_MIN_QUALITY: 'chart', LEAD_PRIORITY_WINDOW_MINUTES: 'clock',
    TRUENEST_FEE_ENABLED: 'card', TRUENEST_FEE_RATE: 'card', TRUENEST_FEE_WINDOW_DAYS: 'calendar', PAYMENT_BANK: 'card', PAYMENT_MOMO: 'phone',
    PILOT_MODE: 'tag', PREMIUM_PRICE_VND: 'tag', PERSONAL_TRIAL_DAYS: 'calendar', FREE_SENDS_PER_MONTH: 'share',
    TRANSLATION_ENABLED: 'nodes', LISTING_AI: 'settings', REPLY_AI: 'settings', REPLY_AI_DAILY_CAP: 'chart', REPLY_AI_GLOBAL_DAILY_CAP: 'chart'
  };
  var APPLY_NOTE = {
    TRUENEST_FEE_ENABLED: 'Áp dụng cho deal ghi từ bây giờ.',
    TRUENEST_FEE_RATE: 'Áp dụng cho deal ghi từ bây giờ.',
    TRUENEST_FEE_WINDOW_DAYS: 'Áp dụng cho deal ghi từ bây giờ.',
    PREMIUM_PRICE_VND: 'Chỉ áp cho lượt mua hoặc gia hạn mới; người đang có Premium giữ hạn đã trả.',
    PAYMENT_BANK: 'Môi giới thấy thông tin này khi chuyển phí.',
    PAYMENT_MOMO: 'Môi giới thấy thông tin này khi chuyển phí.'
  };
  var SAVED = 'Đã lưu. Bot dùng giá trị mới trong vài giây.';
  var TIERS = { free: 'Miễn phí', premium: 'Premium' };

  function ic(name, size) { return UI.ICON[name] ? UI.ICON[name](size || 23) : ''; }

  /* ---------- hiển thị giá trị ---------- */
  function fmtVal(it, v) {
    if (v === null || v === undefined) return '—';
    if (it.type === 'bool') return v ? 'Đang bật' : 'Đang tắt';
    if (it.type === 'text') return v === '' ? 'Chưa đặt' : String(v);
    if (it.type === 'time') return String(v);
    var n = Math.round(Number(v) * (it.scale || 1) * 100) / 100, s = nf.format(n);
    return !it.unit_vi ? s : it.unit_vi === '%' ? s + '%' : s + ' ' + it.unit_vi;
  }
  function flat(data) {
    var out = {};
    (data.groups || []).forEach(function (g) { g.items.forEach(function (it) { out[it.key] = it; }); });
    return out;
  }
  function valRow(it, extraAttrs) {
    var cls = 'tn-row__val adm-val', changed = it.source === 'db' && it.key !== 'PILOT_MODE';
    if (it.type === 'bool' && it.value) cls += ' is-on';
    if (it.type === 'text' && it.value === '') cls += ' is-unset';
    return '<button type="button" class="tn-row tn-row--icon" data-akey="' + esc(it.key) + '"' + (extraAttrs || '') + '>' +
      '<span class="tn-row__icon" aria-hidden="true">' + ic(ROW_ICON[it.key] || 'settings') + '</span>' +
      '<span class="tn-row__lb">' + esc(it.label_vi) + '</span>' +
      '<span class="' + cls + '">' + esc(fmtVal(it, it.value)) + (changed ? '<small class="adm-chg">đã đổi</small>' : '') + '</span>' +
      '<span class="tn-row__chev">' + UI.ICON.chevron(16) + '</span></button>';
  }
  function whenText(at) {
    var t = UI.fmtDateTime(at);
    return t || '';
  }
  function auditLine(a, items) {
    var it = items[a.key] || { label_vi: a.key, type: 'text', scale: 1, unit_vi: '' };
    var oldT = fmtVal(it, a.old_value), newT = a.new_value === null ? 'mặc định' : fmtVal(it, a.new_value);
    return { label: it.label_vi, change: oldT + ' → ' + newT, when: whenText(a.at), source: a.source };
  }
  function blockMsg(icon, title, text, retry) {
    return '<div class="msg" role="status">' + UI.ICON[icon](40) + '<h3>' + esc(title) + '</h3><p>' + esc(text) + '</p>' +
      (retry ? '<button type="button" class="btn btn--primary adm-retry" data-retry>Thử lại</button>' : '') + '</div>';
  }
  /* Lỗi: 403 = không phải admin (không nút sửa); 401 = hết phiên (không Thử lại); còn lại = mạng. */
  function errorHtml(e) {
    if (e && e.status === 403) return blockMsg('lock', 'Trang này chỉ dành cho quản trị', 'Tài khoản này không có quyền xem cấu hình hệ thống.', false);
    if (e && e.status === 401) return blockMsg('clock', 'Phiên đã hết hạn', UI.sessionExpiredText(e), false);
    return blockMsg('wifi', 'Không tải được cấu hình', UI.errorText(e), true);
  }
  function skeleton() { return UI.skWrap(UI.skRows(5, 'tile')); }
  function isEmpty(data) { return !(data.groups || []).some(function (g) { return g.items.length; }); }
  var EMPTY = function () { return blockMsg('doc', 'Chưa có cài đặt nào được đăng ký', 'Máy chủ chưa đăng ký khoá cấu hình nào.', false); };

  /* ---------- khung sửa một giá trị ---------- */
  function openEditor(it, done, extra) {
    PF.haptic.tap();
    UI.sheet(it.label_vi, function (body, sh) {
      var pick = it.value;                       // giá trị bật-tắt đang chọn
      var h = '<p class="tn-hint adm-help">' + esc(it.help_vi || '') + (APPLY_NOTE[it.key] ? ' ' + esc(APPLY_NOTE[it.key]) : '') + '</p>';
      if (it.type === 'bool') {
        h += '<div class="seg adm-seg" role="radiogroup">' +
          '<button type="button" role="radio" data-bool="true" aria-pressed="' + (!!pick) + '">Bật</button>' +
          '<button type="button" role="radio" data-bool="false" aria-pressed="' + (!pick) + '">Tắt</button></div>';
      } else {
        var shown = it.type === 'text' || it.type === 'time' ? it.value : Math.round(Number(it.value) * (it.scale || 1) * 1e6) / 1e6;
        var kind = it.type === 'time' ? 'time' : 'text', mode = it.type === 'int' || it.type === 'float' ? ' inputmode="decimal"' : '';
        h += '<div class="field adm-field"><div class="adm-input"><input type="' + kind + '"' + mode + ' value="' + esc(shown == null ? '' : shown) + '"' +
          (it.type === 'text' ? ' maxlength="' + (it.max_len || 200) + '"' : '') + ' aria-label="' + esc(it.label_vi) + '" data-input>' +
          (it.type === 'int' || it.type === 'float' ? '<span>' + esc(it.unit_vi || '') + '</span>' : '') + '</div></div>';
      }
      var range = '';
      if ((it.type === 'int' || it.type === 'float') && it.min != null && it.max != null) {
        var sc = it.scale || 1;
        range = '<span>Từ ' + nf.format(it.min * sc) + ' đến ' + nf.format(it.max * sc) + (it.unit_vi === '%' ? '%' : '') + '</span>';
      }
      h += '<div class="adm-meta">' + (range || '<span></span>') + '<span>Mặc định: ' + esc(fmtVal(it, it.default)) + '</span></div>' +
        '<p class="adm-err" data-err role="alert" hidden></p>' +
        '<button type="button" class="btn btn--primary adm-save" data-save>Lưu</button>' +
        (it.source === 'db' && it.key !== 'PILOT_MODE' ? '<button type="button" class="adm-reset" data-reset>Về mặc định</button>' : '') +
        (extra ? extra : '');
      body.innerHTML = h;
      var err = body.querySelector('[data-err]'), save = body.querySelector('[data-save]'), input = body.querySelector('[data-input]');
      function fail(text) { err.textContent = text; err.hidden = false; PF.haptic.error(); }
      function readValue() {
        if (it.type === 'bool') return { ok: true, value: !!pick };
        var raw = input.value;
        if (it.type === 'time') return /^([01]\d|2[0-3]):[0-5]\d$/.test(raw) ? { ok: true, value: raw } : { ok: false, text: 'Nhập giờ dạng HH:MM.' };
        if (it.type === 'text') return { ok: true, value: raw.trim() };
        var n = Number(String(raw).replace(/\s/g, '').replace(',', '.'));
        if (!raw.trim() || !isFinite(n)) return { ok: false, text: 'Nhập một số.' };
        if (it.type === 'int' && n !== Math.floor(n)) return { ok: false, text: 'Nhập số nguyên.' };
        var sc = it.scale || 1, v = Math.round(n / sc * 1e6) / 1e6;
        if ((it.min != null && v < it.min) || (it.max != null && v > it.max)) {
          return { ok: false, text: 'Giá trị phải từ ' + nf.format(it.min * sc) + ' đến ' + nf.format(it.max * sc) + (it.unit_vi === '%' ? '%' : '') + '.' };
        }
        return { ok: true, value: v };
      }
      function confirmText(next) {
        if (it.key === 'PILOT_MODE') return next ? 'Bật chế độ dùng thử? Mọi môi giới dùng như Premium.' : 'Tắt chế độ dùng thử? Các deal đã ghi vẫn được miễn phí sàn.';
        var nextText = fmtVal(it, next);
        return 'Đổi ' + it.label_vi + ' từ ' + fmtVal(it, it.value) + ' thành ' + nextText + '? ' + (APPLY_NOTE[it.key] || 'Có hiệu lực ngay.');
      }
      function send(call, next) {
        save.disabled = true; err.hidden = true;
        call().then(function () {
          PF.haptic.success(); sh.close(); UI.toast(SAVED); done();
        }, function (e) { save.disabled = false; fail(UI.errorText(e)); });
      }
      function run(call, next, ask) {
        if (it.money) PF.confirm(ask, function (ok) { if (ok) send(call, next); });
        else send(call, next);
      }
      body.addEventListener('click', function (ev) {
        var b = ev.target.closest('[data-bool]');
        if (b) {
          PF.haptic.select(); pick = b.getAttribute('data-bool') === 'true';
          body.querySelectorAll('[data-bool]').forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); });
          return;
        }
        if (ev.target.closest('[data-save]')) {
          PF.haptic.tap();
          var r = readValue(); if (!r.ok) { fail(r.text); return; }
          if (r.value === it.value) { sh.close(); return; }
          run(function () { return API.putAdminSetting(it.key, r.value); }, r.value, confirmText(r.value));
          return;
        }
        if (ev.target.closest('[data-reset]')) {
          PF.haptic.tap();
          run(function () { return API.resetAdminSetting(it.key); }, it.default,
            'Đưa ' + it.label_vi + ' về mặc định (' + fmtVal(it, it.default) + ')? ' + (APPLY_NOTE[it.key] || 'Có hiệu lực ngay.'));
        }
      });
    });
  }

  /* Gói test của chính admin (cột brokers.tier, không phải cấu hình chung): bảng chọn cũ, đặt trong nhóm Tiền & gói. */
  function openTestTier(done) {
    PF.haptic.tap();
    UI.sheet('Gói test', function (body, sh) {
      body.innerHTML = '<p class="tn-hint adm-help">Chọn gói để thử trên tài khoản của ' + esc(UI.address()) + '. Chỉ đổi gói của riêng tài khoản này.</p>' +
        '<div class="sheet__actions"><button type="button" class="btn" data-tier="free">Miễn phí</button>' +
        '<button type="button" class="btn btn--primary" data-tier="premium">Premium</button></div>';
      body.addEventListener('click', function (ev) {
        var choice = ev.target.closest('[data-tier]'); if (!choice) return;
        choice.disabled = true; PF.haptic.tap();
        API.setTestTier(choice.getAttribute('data-tier')).then(function (res) {
          PF.haptic.success(); sh.close(); done();
          UI.toast(res.tier === 'free' ? 'Đã chuyển sang gói Miễn phí (test).' : 'Đã chuyển sang gói ' + (TIERS[res.tier] || res.tier) + ' (test) đến ' + UI.fmtDate(res.expires_at) + '.');
        }, function (e) { choice.disabled = false; PF.haptic.error(); UI.toast(UI.errorText(e)); });
      });
    });
  }

  /* ---------- /admin: trang chính ---------- */
  App.route('/admin', 'Quản trị', function (ctx) {
    ctx.el.innerHTML = UI.tnPage('Quản trị', '<div data-admin-home></div>');
    var box = ctx.el.querySelector('[data-admin-home]');
    UI.load(box, function () { return API.adminSettings(); }, function (data) {
      if (isEmpty(data)) return EMPTY();
      var items = flat(data), last = (data.audit || [])[0], sum;
      if (last) {
        var l = auditLine(last, items);
        sum = '<div class="adm-sum">' + ic('clock', 22) + '<div><b>Đổi lần cuối ' + esc(l.when) + '</b><span>' + esc(l.label) + ' · ' + esc(l.change) + '</span></div></div>';
      } else sum = '<div class="adm-sum">' + ic('clock', 22) + '<div><b>Chưa có thay đổi nào</b><span>Mọi giá trị đang là mặc định.</span></div></div>';
      var groupRows = data.groups.map(function (g) {
        var n = g.items.filter(function (i) { return i.source === 'db' && i.key !== 'PILOT_MODE'; }).length;
        return UI.row({ to: '/admin/' + g.id, icon: GROUP_ICON[g.id] || 'settings', label: g.label_vi, sub: GROUP_SUB[g.id] || '', val: n ? n + ' đã đổi' : '' });
      });
      return sum + UI.sec('Cấu hình') + UI.rows(groupRows) +
        '<p class="adm-note">Bot và mini app dùng giá trị mới trong vài giây, không cần khởi động lại. Token, khoá API và ID chat vẫn ở tệp .env.</p>' +
        UI.sec('Nhật ký') + UI.rows([UI.row({ to: '/admin/log', icon: 'clock', label: 'Nhật ký thay đổi', sub: 'Ai đổi gì, khi nào' })]);
    }, { what: 'cấu hình', skeleton: skeleton(), errorHtml: errorHtml });
    return { buttons: function () { return {}; } };
  });

  /* ---------- /admin/log: nhật ký ---------- */
  App.route('/admin/log', 'Nhật ký thay đổi', function (ctx) {
    ctx.el.innerHTML = UI.tnPage('Nhật ký thay đổi', '<div data-admin-log></div>');
    var box = ctx.el.querySelector('[data-admin-log]');
    UI.load(box, function () { return API.adminSettings(); }, function (data) {
      var items = flat(data), audit = data.audit || [];
      if (!audit.length) return blockMsg('clock', 'Chưa có thay đổi nào', 'Mỗi lần đổi cấu hình sẽ được ghi ở đây.', false);
      return UI.sec('20 thay đổi gần nhất') + '<div class="tn-rows adm-log">' + audit.map(function (a) {
        var l = auditLine(a, items);
        return '<div class="tn-row tn-row--icon"><span class="tn-row__icon" aria-hidden="true">' + ic('clock') + '</span>' +
          '<span class="tn-row__lb">' + esc(l.label) + '<span class="tn-row__sub">' + esc(l.when + (l.source === 'bot' ? ' · lệnh bot' : '')) + '</span></span>' +
          '<span class="tn-row__val adm-logval">' + esc(l.change) + '</span></div>';
      }).join('') + '</div>';
    }, { what: 'nhật ký', skeleton: skeleton(), errorHtml: errorHtml });
    return { buttons: function () { return {}; } };
  });

  /* ---------- /admin/:group ---------- */
  App.route('/admin/:group', 'Cấu hình', function (ctx) {
    var gid = ctx.params.group, data = null, tier = null, loader;
    ctx.el.innerHTML = UI.tnPage('Cấu hình', '<div data-admin-group></div>');
    var box = ctx.el.querySelector('[data-admin-group]');
    function loadAll() {
      var p = API.adminSettings();
      if (gid !== 'money') return p;
      return p.then(function (d) {                          // gói test của riêng admin: lỗi ở đây không làm hỏng trang
        return API.profile().then(function (pr) { tier = pr && pr.tier || 'free'; return d; }, function () { tier = null; return d; });
      });
    }
    loader = UI.load(box, loadAll, function (d) {
      data = d;
      var g = (d.groups || []).filter(function (x) { return x.id === gid; })[0];
      if (!g) return blockMsg('doc', 'Không có nhóm này', 'Quay lại và chọn một nhóm cấu hình.', false);
      if (ctx.setTitle) ctx.setTitle(g.label_vi);
      if (!g.items.length) return EMPTY();
      var rowsHtml = g.items.map(function (it) { return valRow(it); });
      if (gid === 'money' && tier) {
        rowsHtml.push('<button type="button" class="tn-row tn-row--icon" data-test-tier><span class="tn-row__icon" aria-hidden="true">' + ic('tag') + '</span>' +
          '<span class="tn-row__lb">Gói test</span><span class="tn-row__val adm-val">' + esc(TIERS[tier] || tier) + '</span><span class="tn-row__chev">' + UI.ICON.chevron(16) + '</span></button>');
      }
      return UI.sec(g.label_vi) + UI.rows(rowsHtml) +
        '<p class="adm-note">Chạm một dòng để sửa. Bot dùng giá trị mới trong vài giây.</p>';
    }, { what: 'cấu hình', skeleton: skeleton(), errorHtml: errorHtml });
    box.addEventListener('click', function (ev) {
      if (ev.target.closest('[data-test-tier]')) { openTestTier(function () { loader.reloadQuietly().catch(function () {}); }); return; }
      var b = ev.target.closest('[data-akey]'); if (!b || !data) return;
      var it = flat(data)[b.getAttribute('data-akey')]; if (!it) return;
      openEditor(it, function () { loader.reloadQuietly().catch(function () {}); });
    });
    return { buttons: function () { return {}; } };
  });
})(window);
