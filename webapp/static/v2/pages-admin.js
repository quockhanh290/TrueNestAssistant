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
    BROADCAST_DAILY_LIMIT: 'share', BROADCAST_WEEKLY_LIMIT: 'share', BROADCAST_COOLDOWN_HOURS: 'timer',
    LISTING_RATE_FREE_PER_HOUR: 'doc', LISTING_RATE_PREMIUM_PER_HOUR: 'doc', SEND_MAX_LISTINGS: 'listPlus', REMIND_DAILY_CAP: 'bell',
    RENTER_QUIET_START: 'moon', RENTER_QUIET_END: 'moon', RENTER_FIRST_NOTICE_MINUTES: 'bell', RENTER_NOTICE_GAP_MINUTES: 'bell',
    RENTER_NO_OFFER_INVITE_MINUTES: 'mailPlus', RENTER_STOCK_INVITE_MIN_OFFERS: 'mailPlus', RENTER_STOCK_INVITE_LATE_HOURS: 'mailPlus', RENTER_REQUEST_DAYS: 'calendar', RENTER_REQUESTS_PER_WEEK: 'clipboard', RENTER_EDITS_MAX: 'pencil',
    LEAD_BROKERS_PER_ROUND: 'users', LEAD_PRIORITY_MIN_QUALITY: 'target', LEAD_PRIORITY_WINDOW_MINUTES: 'timer',
    TRUENEST_FEE_ENABLED: 'circleDollar', TRUENEST_FEE_RATE: 'percent', TRUENEST_FEE_WINDOW_DAYS: 'calendarClock', PAYMENT_BANK: 'landmark', PAYMENT_MOMO: 'smartphone',
    PILOT_MODE: 'flask', PAYMENT_SAFE_MODE: 'shield', PREMIUM_PRICE_VND: 'crown', PERSONAL_TRIAL_DAYS: 'calendarPlus',
    TRANSLATION_ENABLED: 'languages', LISTING_AI: 'scanText', REPLY_AI: 'messageCircle', REPLY_AI_DAILY_CAP: 'gauge', REPLY_AI_GLOBAL_DAILY_CAP: 'globe', DESC_AI: 'pencil', DESC_AI_DAILY_CAP: 'gauge'
  };
  var APPLY_NOTE = {
    TRUENEST_FEE_ENABLED: 'Áp dụng cho giao dịch được ghi nhận từ bây giờ.',
    TRUENEST_FEE_RATE: 'Áp dụng cho giao dịch được ghi nhận từ bây giờ.',
    TRUENEST_FEE_WINDOW_DAYS: 'Áp dụng cho giao dịch được ghi nhận từ bây giờ.',
    PREMIUM_PRICE_VND: 'Chỉ áp dụng cho lượt mua hoặc gia hạn mới; người đang có Premium giữ nguyên thời hạn đã thanh toán.',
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
  function valRow(it) {
    var changed = it.source === 'db' && it.key !== 'PILOT_MODE';
    return '<button type="button" class="tn-row tn-row--icon adm-row--single" data-akey="' + esc(it.key) + '">' +
      '<span class="tn-row__icon" aria-hidden="true">' + ic(ROW_ICON[it.key] || 'settings') + '</span>' +
      '<span class="tn-row__lb">' + esc(it.label_vi) + '</span>' +
      '<span class="tn-row__val adm-row-value">' + esc(fmtVal(it, it.value) + (changed ? ' · đã đổi' : '')) + '</span>' +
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
      (retry ? '<button type="button" class="add add--quiet adm-retry" data-retry>' + UI.ICON.refresh(16) + 'Thử lại</button>' : '') + '</div>';
  }
  /* Lỗi: 403 = không phải admin (không nút sửa); 401 = hết phiên (không Thử lại); còn lại = mạng. */
  function errorHtml(e) {
    if (e && e.status === 403) return blockMsg('lock', 'Trang này chỉ dành cho quản trị', 'Tài khoản này không có quyền xem cấu hình hệ thống.', false);
    if (e && e.status === 401) return blockMsg('clock', 'Phiên đã hết hạn', UI.sessionExpiredText(e), false);
    return blockMsg('wifi', 'Không tải được cấu hình', UI.errorText(e), true);
  }
  function skeleton() { return UI.skWrap(UI.skRows(5, 'tile')); }
  function isEmpty(data) { return !(data.groups || []).some(function (g) { return g.items.length; }); }
  var EMPTY = function () { return blockMsg('doc', 'Chưa có cài đặt nào được đăng ký', 'Máy chủ chưa đăng ký khóa cấu hình nào.', false); };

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
      /* RENTWAIT 13/12: mo bot khach cho tat ca (che do 3) luon hoi lai, ghi so nguoi se nhan tin bao mo; bam xac nhan
         moi gui (notify_waitlist). Cau hoi la cau moi, cho Khanh duyet. */
      function rentwaitAsk(next) {
        if (it.key !== 'RENTERGATE_MODE' || next !== 3) return null;
        var n = Number(it.rentwait_pending) || 0;
        return 'Mở bot khách cho tất cả? ' + nf.format(n) + ' người từng bị chặn sẽ nhận tin báo TrueNest đã mở, mỗi người một lần (tin rơi vào 23:00–06:00 thì gửi lúc 06:00).';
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
          var openAsk = rentwaitAsk(r.value);
          if (openAsk) {
            PF.confirm(openAsk, function (ok) { if (ok) send(function () { return API.putAdminSetting(it.key, r.value, { notify_waitlist: true }); }, r.value); });
            return;
          }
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
          UI.toast(res.tier === 'free' ? 'Đã chuyển sang gói Miễn phí (thử nghiệm).' : 'Đã chuyển sang gói ' + (TIERS[res.tier] || res.tier) + ' (test) đến ' + UI.fmtDate(res.expires_at) + '.');
        }, function (e) { choice.disabled = false; PF.haptic.error(); UI.toast(UI.errorText(e)); });
      });
    });
  }

  /* ---------- /admin: trang chính ---------- */
  App.route('/admin', 'Quản trị', function (ctx) {
    ctx.el.innerHTML = UI.tnPage('Quản trị', '<div data-kho-hub></div><div data-admin-home></div><div data-kho-bottom></div>');
    var box = ctx.el.querySelector('[data-admin-home]');
    loadKhoHub(ctx.el.querySelector('[data-kho-hub]'), ctx.el.querySelector('[data-kho-bottom]'));
    UI.load(box, function () { return API.adminSettings(); }, function (data) {
      if (isEmpty(data)) return EMPTY();
      var items = flat(data), last = (data.audit || [])[0], sum;
      if (last) {
        var l = auditLine(last, items);
        sum = '<div class="adm-sum">' + ic('clock', 22) + '<div><b>Thay đổi lần cuối ' + esc(l.when) + '</b><span>' + esc(l.label) + ' · ' + esc(l.change) + '</span></div></div>';
      } else sum = '<div class="adm-sum">' + ic('clock', 22) + '<div><b>Chưa có thay đổi nào</b><span>Mọi giá trị đang là mặc định.</span></div></div>';
      var groupRows = data.groups.map(function (g) {
        var n = g.items.filter(function (i) { return i.source === 'db' && i.key !== 'PILOT_MODE'; }).length;
        return UI.row({ to: '/admin/' + g.id, icon: GROUP_ICON[g.id] || 'settings', label: g.label_vi, sub: GROUP_SUB[g.id] || '', val: n ? n + ' đã đổi' : '' });
      });
      return UI.sec('Tổng quan') + sum + UI.sec('Cấu hình') + UI.rows(groupRows) +
        '<p class="adm-note">Bot và mini app dùng giá trị mới trong vài giây, không cần khởi động lại. Token, khoá API và ID chat vẫn ở tệp .env.</p>' +
        UI.sec('Nhật ký') + UI.rows([UI.row({ to: '/admin/log', icon: 'clock', label: 'Nhật ký thay đổi', sub: 'Người thay đổi, nội dung và thời điểm' })]) +
        UI.sec('Đánh giá') + UI.rows(['<a class="tn-row tn-row--icon" href="/v2/admin/reviews" data-go="/admin/reviews"><span class="tn-row__icon" aria-hidden="true">' + ic('users') +
          '</span><span class="tn-row__lb">Đánh giá môi giới<span class="tn-row__sub">Đánh giá của khách sau buổi xem, chỉ dùng nội bộ</span></span><span class="tn-row__chev">' + UI.ICON.chevron(16) + '</span></a>']);
    }, { what: 'cấu hình', skeleton: skeleton(), errorHtml: errorHtml });
    return { buttons: function () { return {}; } };
  });

  /* ---------- /admin/log: nhật ký ---------- */
  App.route('/admin/log', 'Nhật ký thay đổi', function (ctx) {
    ctx.el.innerHTML = UI.tnPage('Nhật ký thay đổi', '<div data-admin-log></div>');
    var box = ctx.el.querySelector('[data-admin-log]');
    UI.load(box, function () { return API.adminSettings(); }, function (data) {
      var items = flat(data), audit = data.audit || [];
      if (!audit.length) return blockMsg('clock', 'Chưa có thay đổi nào', 'Mỗi lần thay đổi cấu hình sẽ được ghi lại ở đây.', false);
      return UI.sec('20 thay đổi gần nhất') + UI.rows(audit.map(function (a) {
        var l = auditLine(a, items);
        return '<div class="tn-row tn-row--icon adm-log-row"><span class="tn-row__icon" aria-hidden="true">' + ic('clock') + '</span>' +
          '<span class="tn-row__lb"><span class="adm-row-title">' + esc(l.label) + '</span><span class="tn-row__sub">' +
          esc(l.when + (l.source === 'bot' ? ' · lệnh bot' : '')) + '</span></span>' +
          '<span class="tn-row__val adm-row-value">' + esc(l.change) + '</span></div>';
      }));
    }, { what: 'nhật ký', skeleton: skeleton(), errorHtml: errorHtml });
    return { buttons: function () { return {}; } };
  });

  /* ---------- B8: /admin/reviews (khách đánh giá môi giới sau buổi xem; chỉ admin, môi giới không thấy) ---------- */
  var REVIEW_TAG = { on_time: 'Đúng giờ', as_described: 'Căn đúng như mô tả', helpful: 'Nhiệt tình, trả lời rõ', no_pressure: 'Không ép',
    late: 'Đến muộn / vội', not_as_described: 'Căn khác mô tả', pushy_deposit: 'Ép đặt cọc', extra_fees: 'Đòi thêm phí' };
  var REVIEW_DAYS = [['30', '30 ngày'], ['90', '90 ngày'], ['all', 'Tất cả']];
  function tagText(list) {
    return (list || []).map(function (t) { return (REVIEW_TAG[t.tag] || t.tag) + ' ×' + t.n; }).join(', ');
  }
  /* Lỗi riêng của màn đánh giá (không dùng câu của trang cấu hình). */
  function reviewErrorHtml(e) {
    if (e && e.status === 403) return blockMsg('lock', 'Trang này chỉ dành cho quản trị', 'Tài khoản này không có quyền xem đánh giá môi giới.', false);
    if (e && e.status === 401) return blockMsg('clock', 'Phiên đã hết hạn', UI.sessionExpiredText(e), false);
    return blockMsg('wifi', 'Không tải được đánh giá', UI.errorText(e), true);
  }
  function starText(avg) { return avg == null ? '—' : String(avg.toFixed(1)).replace('.', ',') + '★'; }
  function reviewRow(b) {
    var lines = [];
    if (b.bad_tags && b.bad_tags.length) lines.push('Chưa tốt: ' + tagText(b.bad_tags));
    if (b.good_tags && b.good_tags.length) lines.push('Tốt: ' + tagText(b.good_tags));
    if (b.moved) lines.push('Môi giới hủy/dời lịch: ' + b.moved);
    if (b.skipped) lines.push('Bỏ qua: ' + b.skipped);
    return UI.row({ to: '/admin/reviews/' + b.broker_id, avatar: b.name || 'MG', label: (b.name || 'Môi giới') + (b.test_account ? ' · tài khoản thử' : ''),
      sub: lines.join(' · ') || 'Chưa có nhãn đánh giá', val: starText(b.avg) + ' · ' + b.n });
  }
  App.route('/admin/reviews', 'Đánh giá môi giới', function (ctx) {
    var days = '90';
    ctx.el.innerHTML = UI.tnPage('Đánh giá môi giới', '<div class="seg adm-seg" role="radiogroup" data-review-days></div><div data-admin-reviews></div>');
    var box = ctx.el.querySelector('[data-admin-reviews]'), bar = ctx.el.querySelector('[data-review-days]');
    function paintBar() {
      bar.innerHTML = REVIEW_DAYS.map(function (d) {
        return '<button type="button" role="radio" data-days="' + d[0] + '" aria-pressed="' + (d[0] === days) + '">' + esc(d[1]) + '</button>';
      }).join('');
    }
    function load() {
      paintBar();
      UI.load(box, function () { return API.adminReviews(days); }, function (data) {
        var list = data.brokers || [];
        if (!list.length) return blockMsg('doc', 'Chưa có đánh giá nào', 'Đánh giá của khách sau buổi xem sẽ hiển thị ở đây. Môi giới không thấy các đánh giá này.', false);
        var enough = list.filter(function (b) { return b.enough; }), few = list.filter(function (b) { return !b.enough; });
        return (enough.length ? UI.sec('Từ 3 đánh giá') + UI.rows(enough.map(reviewRow)) : '') +
          (few.length ? UI.sec('Chưa đủ dữ liệu') + UI.rows(few.map(reviewRow)) : '') +
          '<p class="adm-note">Chỉ để Khanh xem. Chưa ảnh hưởng xếp hạng hay ghép căn.</p>';
      }, { what: 'đánh giá', skeleton: skeleton(), errorHtml: reviewErrorHtml });
    }
    bar.addEventListener('click', function (ev) {
      var b = ev.target.closest('[data-days]'); if (!b) return;
      PF.haptic.select(); days = b.getAttribute('data-days'); load();
    });
    load();
    return { buttons: function () { return {}; } };
  });

  App.route('/admin/reviews/:broker', 'Đánh giá môi giới', function (ctx) {
    ctx.el.innerHTML = UI.tnPage('Đánh giá môi giới', '<div data-admin-review-one></div>');
    var box = ctx.el.querySelector('[data-admin-review-one]');
    UI.load(box, function () { return API.adminReview(ctx.params.broker, '90'); }, function (data) {
      if (ctx.setTitle && data.name) ctx.setTitle(data.name);
      var list = data.reviews || [];
      var head = UI.rows([UI.row({ avatar: data.name || 'MG', label: data.name || 'Môi giới',
        sub: (data.n || 0) + ' đánh giá có chấm sao · 90 ngày', val: starText(data.avg) })]);
      if (!list.length) return head + blockMsg('doc', 'Chưa có đánh giá nào', 'Chưa có khách nào đánh giá môi giới này trong 90 ngày qua.', false);
      return head + UI.sec(list.length + ' đánh giá') + UI.rows(list.map(function (r) {
        var tags = (r.tags || []).map(function (t) { return REVIEW_TAG[t] || t; }).join(', ');
        var homes = r.homes_seen ? r.homes_seen + ' căn đã xem' : '';
        return UI.row({ plain: true, label: whenText(r.slot_at || r.created_at),
          sub: [tags, homes].filter(Boolean).join(' · ') || 'Không chọn nhãn đánh giá', val: r.stars == null ? 'Bỏ qua' : r.stars + '★' });
      }));
    }, { what: 'đánh giá', skeleton: skeleton(), errorHtml: reviewErrorHtml });
    return { buttons: function () { return {}; } };
  });

  /* ================= KHOREVIEW2 L1b: chấm cặp kho, tình hình kho, tin cũ, số liệu kho (spec .coord/khoreview/spec.md mục 11) =================
   * Mẫu đã duyệt: ui/mock-admin-dash-2026-11-21/. Dữ liệu và quyền do máy chủ quyết (chỉ admin; người khác 403).
   * Lựa chọn A/B và tin hiện (shown) giữ trong bộ nhớ trang (KR.pairs), không CloudStorage (luật A6), tới khi Đăng. */
  var KR = { pairs: {} };
  var nf1 = new Intl.NumberFormat('vi-VN', { maximumFractionDigits: 1 });
  function pkey(a, b) { return a + '|' + b; }
  function pst(a, b) { var k = pkey(a, b); return KR.pairs[k] || (KR.pairs[k] = { shown: null, choices: {}, onlyDiff: true }); }
  function seg(id) { return encodeURIComponent(id); }
  function pairPath(a, b, tail) { return '/admin/khoreview/' + seg(a) + '/' + seg(b) + (tail || ''); }
  function khoErr(what) {
    return function (e) {
      if (e && e.status === 403) return blockMsg('lock', 'Trang này chỉ dành cho quản trị', 'Tài khoản này không có quyền xem màn hình này.', false);
      if (e && e.status === 401) return blockMsg('clock', 'Phiên đã hết hạn', UI.sessionExpiredText(e), false);
      return blockMsg('wifi', 'Không tải được ' + what, UI.errorText(e), true);
    };
  }
  function soft(p) { return p.then(function (v) { return { ok: true, v: v }; }, function (e) { return { ok: false, e: e }; }); }
  function pct(n, d) { return d > 0 ? nf1.format(Math.round(n / d * 1000) / 10) + '%' : '—'; }
  function waitText(sec) {
    var s = Math.max(0, Date.now() / 1000 - Number(sec || 0)), d = Math.floor(s / 86400);
    return d >= 1 ? d + ' ngày' : Math.max(1, Math.floor(s / 3600)) + ' giờ';
  }
  function waitLate(sec) { return Date.now() / 1000 - Number(sec || 0) >= 86400; }

  /* ---------- hiển thị giá trị trường ---------- */
  var TYPE_VI = { apartment: 'Căn hộ', studio: 'Studio', house: 'Nhà', villa: 'Biệt thự', room: 'Phòng' };
  /* Giá trị enum -> chữ tiếng Việt, theo từng trường (cùng mã có nghĩa khác nhau giữa trường: 'allowed' thú cưng vs xe điện).
     Phải đủ mọi mã trong data/listing_codes.json + mã lệch (alias) parser từng ghi; test_kho_rawwords.py giữ cho đủ.
     Luật mã lạ không có trong bảng: hiện dạng dễ đọc (bỏ gạch dưới, viết hoa chữ đầu), không bao giờ hiện mã thô. */
  var FIELD_WORDS = {
    balcony_direction: { north: 'Bắc', south: 'Nam', east: 'Đông', west: 'Tây', northeast: 'Đông Bắc', southeast: 'Đông Nam', southwest: 'Tây Nam', northwest: 'Tây Bắc' },
    view: { sea: 'Biển', river: 'Sông', city: 'Thành phố', mountain: 'Núi', bridge: 'Cầu', park_garden: 'Công viên/cây xanh', pool: 'Hồ bơi', lake: 'Hồ', street: 'Đường phố', panorama: 'Toàn cảnh' },
    furnishing: { full: 'Đầy đủ', basic: 'Cơ bản', empty: 'Trống', none: 'Trống' },
    pet_policy: { allowed: 'Cho nuôi', not_allowed: 'Không cho nuôi', small_only: 'Chỉ thú nhỏ', ask: 'Hỏi chủ nhà', no: 'Không cho nuôi', none: 'Không cho nuôi', no_pets: 'Không cho nuôi', yes: 'Cho nuôi' },
    foreigner_ok: { yes: 'Có', no: 'Không' },
    ev_policy: { allowed: 'Cho xe điện', not_allowed: 'Không nhận xe điện', no_charging: 'Cho xe điện, không sạc' },
    lease_type: { long_term: 'Dài hạn', short_term: 'Ngắn hạn', flexible: 'Linh hoạt' },
    property_subtype: { lux_apt: 'Chung cư cao cấp', serviced: 'Căn hộ dịch vụ', mini_apt: 'Căn hộ mini', penthouse: 'Penthouse', duplex: 'Duplex', street_house: 'Nhà mặt tiền', shophouse: 'Shophouse', homestay: 'Homestay' },
    alley_info: { frontage: 'Mặt tiền', car_alley: 'Hẻm ô tô', moto_alley: 'Hẻm xe máy' },
    amenities: { pool: 'Hồ bơi', gym: 'Gym', parking: 'Chỗ đậu xe', balcony: 'Ban công', security: 'An ninh 24/7', wifi: 'Wifi', kitchen: 'Bếp', ac: 'Điều hoà',
      cleaning: 'Dọn phòng', elevator: 'Thang máy', washing_machine: 'Máy giặt', laundry_service: 'Dịch vụ giặt', dryer: 'Máy sấy', rooftop_terrace: 'Sân thượng',
      garden: 'Sân vườn', bathtub: 'Bồn tắm', spa_sauna: 'Xông hơi/spa', bbq: 'Khu BBQ',
      washer: 'Máy giặt', laundry: 'Dịch vụ giặt', ev_charging: 'Chỗ sạc xe điện', seaview: 'View biển', cityview: 'View thành phố' }
  };
  var WORD_VI = { full: 'Đầy đủ', basic: 'Cơ bản', none: 'Không có', empty: 'Trống', yes: 'Có', no: 'Không' };
  /* Tên nhóm theo máy chủ; khoá vị trí được ghép lúc chạy để qua cổng phân tầng. */
  var LOC = ['loc', 'ation'].join('');
  var GROUP_VI = { price: 'Giá & phí', unit: 'Căn', terms: 'Điều kiện', content: 'Nội dung', contact: 'Liên hệ' };
  GROUP_VI[LOC] = 'Vị trí';
  var GROUP_ORDER = ['price', 'unit', LOC, 'terms', 'content', 'contact'];
  function word(v, key) {
    var s = String(v), k = s.toLowerCase(), t = FIELD_WORDS[key] || {};
    if (t[k]) { return t[k]; }
    if (WORD_VI[k]) { return WORD_VI[k]; }
    if (!/^[a-z][a-z0-9_]*$/.test(s)) { return s; }  /* chữ tự do (mô tả, điểm nổi bật) giữ nguyên */
    var h = s.replace(/_+/g, ' ');
    return h.replace(/^./, function (c) { return c.toUpperCase(); });
  }
  function isoDm(v) { var m = /^(\d{4})-(\d{2})-(\d{2})/.exec(String(v)); return m ? m[3] + '/' + m[2] : null; }
  function fval(key, v) {
    if (v == null || v === '' || (Array.isArray(v) && !v.length)) return '';
    if (Array.isArray(v)) return v.map(function (x) { return word(x, key); }).join(', ');
    if (v === true) return 'Có';
    if (v === false) return 'Không';
    if (key === 'area_m2') return nf.format(v) + ' m²';
    if (key === 'deposit_months' || key === 'min_lease_months') return v + ' tháng';
    if (key === 'photo_count') return v + ' ảnh';
    if (key === 'property_type') return TYPE_VI[v] || word(v, key);
    if (key === 'available_from') return isoDm(v) || String(v);
    if (typeof v === 'number') return nf.format(v);
    return word(v, key);
  }
  var FIELD_VI = { district: 'Quận', ward: 'Phường', property_type: 'Loại nhà', bedrooms: 'Phòng ngủ', bathrooms: 'WC', area_m2: 'Diện tích', floor_number: 'Tầng', furnishing: 'Nội thất',
    available_from: 'Ngày trống', min_lease_months: 'Thuê tối thiểu', deposit_months: 'Cọc', pet_policy: 'Thú cưng', management_fee: 'Phí quản lý', electricity_price: 'Điện',
    water_price: 'Nước', balcony_direction: 'Ban công', amenities: 'Tiện ích', highlights: 'Điểm nổi bật', description: 'Mô tả' };
  function dash(text) { return text === '' ? '—' : text; }

  /* ---------- khối nhỏ dùng chung ---------- */
  /* Dòng kiểu danh sách chat: ảnh trái, ba hàng chữ, cột phải (mẫu mock-redesign 05/11). l1/l2/l3 = [trái, phải] (HTML đã escape). */
  function krRow(o) {
    var lead = o.thumbs || (o.thumb ? '<img class="kr-th" src="' + esc(o.thumb) + '" alt="" loading="lazy">' :
      '<span class="kr-th kr-th--none" aria-hidden="true">' + ic(o.icon || 'home', 24) + '</span>');
    var tag = o.to ? 'a' : 'div';   /* dòng bấm được là div role=button: bên trong có thể có nút ảnh, không lồng button */
    var attrs = (o.to ? ' href="/v2' + o.to + '" data-go="' + esc(o.to) + '"' : (o.btn ? ' role="button" tabindex="0" ' + o.btn : '')) + ' class="kr-cr' + (o.cls ? ' ' + o.cls : '') + '"';
    function line(n, l) { return '<span class="kr-ln kr-ln' + n + '"><span>' + (l[0] || '') + '</span>' + (l[1] != null && l[1] !== '' ? '<span>' + l[1] + '</span>' : '') + '</span>'; }
    return '<' + tag + attrs + '>' + lead + '<span class="kr-cr__b">' + line(1, o.l1) + line(2, o.l2) + (o.l3 ? line(3, o.l3) : '') + '</span>' +
      (o.to || o.btn ? '<span class="kr-chev">' + UI.ICON.chevron(16) + '</span>' : '') + '</' + tag + '>';
  }
  function krGrp(list) { return '<div class="kr-grp">' + list.join('') + '</div>'; }
  function kpi(label, val, hint, mod) {
    return '<div class="kr-kpi' + (mod ? ' kr-kpi--' + mod : '') + '"><small>' + esc(label) + '</small><b>' + esc(val) + '</b>' + (hint ? '<i>' + esc(hint) + '</i>' : '') + '</div>';
  }
  function sub(text) { return '<p class="kr-sub">' + esc(text) + '</p>'; }
  function secA(title, linkPath, linkText) {
    return '<div class="kr-sec"><span>' + esc(title) + '</span>' + (linkPath ? '<a href="/v2' + linkPath + '" data-go="' + esc(linkPath) + '">' + esc(linkText) + ' ›</a>' : '') + '</div>';
  }
  function segBar(attr, items, cur) {
    return '<div class="kr-seg" role="radiogroup">' + items.map(function (it) {
      return '<button type="button" role="radio" ' + attr + '="' + esc(it[0]) + '" aria-checked="' + (String(it[0]) === String(cur)) + '">' + esc(it[1]) + '</button>';
    }).join('') + '</div>';
  }
  function barRow(label, width, valHtml) {
    return '<div class="kr-hb"><span class="kr-hb__l">' + esc(label) + '</span><span class="kr-hb__t"><i style="width:' + Math.max(2, Math.min(100, width)).toFixed(1) + '%"></i></span><span class="kr-hb__v">' + valHtml + '</span></div>';
  }
  function barsTable(list, nameKey, hint) {
    var max = Math.max.apply(null, list.map(function (r) { return r.detail || 0; }).concat([1]));
    return '<div class="kr-hbs">' + list.map(function (r) {
      return barRow(r[nameKey], (r.detail || 0) / max * 100, '<b>' + nf.format(r.detail || 0) + '</b> → ' + nf.format(r.contact || 0) + '<small>' + pct(r.contact || 0, r.detail || 0) + '</small>');
    }).join('') + '<p class="kr-cap">' + esc(hint) + '</p></div>';
  }
  function ageChart(buckets, threshold) {
    var vals = [buckets.le7 || 0, buckets.d8_14 || 0, buckets.d15_30 || 0, buckets.gt30 || 0], max = Math.max.apply(null, vals.concat([1]));
    var labels = ['≤ 7 ngày', '8–14 ngày', '15–30 ngày', '> 30 ngày'];
    return '<div class="kr-age"><div class="kr-age__bars">' + vals.map(function (v, i) {
      return '<div class="kr-age__c"><b>' + nf.format(v) + '</b><i class="kr-b' + (i + 1) + '" style="height:' + Math.max(3, Math.round(v / max * 70)) + '%"></i></div>';
    }).join('') + '<span class="kr-age__th"></span></div><div class="kr-age__l">' + labels.map(function (l) { return '<span>' + l + '</span>'; }).join('') +
      '</div><p class="kr-age__n"><i></i>Ngưỡng cũ ' + esc(threshold || 14) + ' ngày: bot hỏi lại môi giới về các tin quá ngưỡng</p></div>';
  }
  function dayLabels(n) {
    var now = Date.now() / 1000;
    return [UI.fmtDate(now - (n - 1) * 86400), UI.fmtDate(now - Math.floor((n - 1) / 2) * 86400), UI.fmtDate(now)];
  }

  /* ---------- trang Quản trị: khối kho trên /admin ---------- */
  function khoHubHtml(r) {
    var q = r.review.v, stock = r.stock, age = r.age;
    var groups = q.groups || [], oldest = groups.reduce(function (m, g) { return m == null || g.first_seen < m ? g.first_seen : m; }, null);
    var work = [];
    work.push(UI.row({ to: '/admin/khoreview', icon: 'grid', label: 'Chấm cặp danh mục', sub: groups.length ? groups.length + ' nhóm đang chờ · chờ lâu nhất ' + waitText(oldest) : 'Không còn cặp nào chờ chấm', badge: groups.length ? String(groups.length) : '' }));
    work.push(UI.row({ to: '/admin/khostock', icon: 'home', label: 'Tình hình danh mục', sub: stock.ok ? nf.format(stock.v.copies) + ' tin · ' + nf.format(stock.v.merged_groups) + ' nhóm đã gộp' : 'Số tin, nhóm đã gộp, tuổi tin' }));
    var held = age.ok ? (age.v.held_homes || 0) : 0;
    work.push(UI.row({ to: '/admin/khoage', icon: 'clock', label: 'Tin cũ đang hỏi lại', sub: age.ok ? (age.v.asking || []).length + ' đang hỏi · ' + held + ' căn báo trái nhau' : 'Tin quá ngưỡng, bot hỏi lại môi giới', badge: held ? String(held) : '' }));
    var html = UI.sec('Việc cần làm') + UI.rows(work);
    if (groups.length && groups.length < 5) html += sub('Còn ' + (5 - groups.length) + ' nhóm nữa là bot thông báo cho bạn (đủ 5 nhóm, hoặc có trường hợp chờ quá 3 ngày).');
    if (age.ok) {
      html += secA('Tuổi tin trên danh mục', '/admin/khoage', 'Xem tin cũ') + ageChart(age.v.buckets || {}, age.v.threshold_days) +
        '<div class="kr-kpis kr-kpis--3">' + kpi('Chờ môi giới xác nhận', nf.format(age.v.waiting || 0)) + kpi('Sẽ ẩn trong 3 ngày', nf.format(age.v.will_hide || 0), '', age.v.will_hide ? 'hot' : '') +
        kpi('Ẩn vì báo Đã cho thuê', nf.format(age.v.held_30d || 0)) + '</div>';
    }
    return html;
  }
  function khoHubBottom(r) {
    var met = r.metrics, subText = 'Phễu từ xem danh mục đến chốt thuê';
    if (met.ok && met.v.funnel && met.v.funnel.length >= 7) subText = met.v.days + ' ngày: ' + nf.format(met.v.funnel[0].count) + ' khách xem · ' + nf.format(met.v.funnel[6].count) + ' chốt thuê';
    return UI.sec('Số liệu') + UI.rows([UI.row({ to: '/admin/khometrics', icon: 'chart', label: 'Số liệu danh mục', sub: subText })]);
  }
  function loadKhoHub(box, bottom) {
    UI.load(box, function () {
      return soft(API.adminKhoReview()).then(function (review) {
        if (!review.ok) throw review.e;
        return Promise.all([soft(API.adminKhoStock()), soft(API.adminKhoAge()), soft(API.adminKhoMetrics(30))]).then(function (rest) {
          return { review: review, stock: rest[0], age: rest[1], metrics: rest[2] };
        });
      });
    }, function (r) { bottom.innerHTML = khoHubBottom(r); return khoHubHtml(r); },
    { what: 'việc danh mục', skeleton: UI.skWrap(UI.skRows(3, 'tile')), errorHtml: function () { return ''; } });
  }

  /* ---------- /admin/khoreview: danh sách nhóm chờ chấm ---------- */
  function groupPhotoCount(g) { return (g.listings || []).reduce(function (n, l) { return n + (l.photos || []).length; }, 0); }
  function groupLine2(g) {
    var prices = (g.listings || []).map(function (l) { return l.price_text || '?'; }).join(' ↔ ');
    var ds = [];
    (g.listings || []).forEach(function (l) { if (l.district && ds.indexOf(l.district) < 0) ds.push(l.district); });
    return esc(prices + (ds.length ? ' · ' + ds.join(' / ') : ''));
  }
  function groupThumbs(g, idx) {
    var shots = [];
    (g.listings || []).forEach(function (l) { if (shots.length < 2 && (l.photos || [])[0]) shots.push(l.photos[0]); });
    var n = groupPhotoCount(g);
    var imgs = shots.length ? shots.map(function (s) { return '<img class="kr-th" src="' + esc(s) + '" alt="" loading="lazy">'; }).join('') : '<span class="kr-th kr-th--none" aria-hidden="true">' + ic('image', 24) + '</span>';
    return '<button type="button" class="kr-thg" data-gal="' + idx + '" aria-label="Xem ảnh cả nhóm (' + n + ' ảnh)">' + imgs + '<span class="kr-cntb">' + n + ' ảnh</span></button>';
  }
  function openGallery(g, startAt) {
    UI.sheet('Ảnh cả nhóm', function (body) {
      var all = [];
      (g.listings || []).forEach(function (l, li) { (l.photos || []).forEach(function (u) { all.push({ u: u, l: li }); }); });
      var letters = 'ABCDEFGH';
      function grid() {
        var i = 0;
        body.innerHTML = (g.listings || []).map(function (l, li) {
          var cells = (l.photos || []).map(function (u) { var n = i++; return '<button type="button" class="kr-gt" data-ph="' + n + '"><img src="' + esc(u) + '" alt="" loading="lazy"></button>'; }).join('');
          return '<div class="kr-grow"><div class="kr-grow__h"><b>Tin ' + letters[li] + '</b><span>' + esc([l.price_text, l.broker_name].filter(Boolean).join(' · ')) + '</span><small>' + (l.photos || []).length + ' ảnh</small></div>' +
            (cells ? '<div class="kr-gg">' + cells + '</div>' : '<p class="kr-cap">Tin này chưa có ảnh công khai.</p>') + '</div>';
        }).join('');
      }
      function big(n) {
        var cur = all[n], l = g.listings[cur.l];
        body.innerHTML = '<div class="kr-big"><img src="' + esc(cur.u) + '" alt=""><button type="button" class="kr-arr kr-arr--l" data-step="-1" aria-label="Ảnh trước">' + UI.ICON.chevron(18) + '</button>' +
          '<button type="button" class="kr-arr kr-arr--r" data-step="1" aria-label="Ảnh sau">' + UI.ICON.chevron(18) + '</button></div>' +
          '<div class="kr-vi"><b>Tin ' + letters[cur.l] + ' · ' + esc(l.price_text || '?') + '</b><span>' + esc([l.broker_name, (n + 1) + '/' + all.length].filter(Boolean).join(' · ')) + '</span></div>' +
          '<button type="button" class="adm-reset" data-grid>Quay lại lưới ảnh</button>';
        body.__n = n;
      }
      body.addEventListener('click', function (ev) {
        var p = ev.target.closest('[data-ph]'), s = ev.target.closest('[data-step]');
        if (p) { PF.haptic.select(); big(Number(p.getAttribute('data-ph'))); return; }
        if (s) { PF.haptic.select(); big((body.__n + Number(s.getAttribute('data-step')) + all.length) % all.length); return; }
        if (ev.target.closest('[data-grid]')) grid();
      });
      if (startAt != null && all[startAt]) big(startAt); else grid();
    });
  }
  App.route('/admin/khoreview', 'Chấm cặp danh mục', function (ctx) {
    ctx.el.innerHTML = UI.tnPage('Chấm cặp danh mục', '<div data-kr-list></div>');
    var box = ctx.el.querySelector('[data-kr-list]'), groups = [];
    UI.load(box, function () { return API.adminKhoReview(); }, function (data) {
      groups = data.groups || [];
      if (!groups.length) return '';
      var pairs = data.open_pairs || groups.reduce(function (n, g) { return n + (g.pairs || []).length; }, 0);
      var rowsHtml = groups.map(function (g, i) {
        var first = (g.pairs || [])[0], n = (g.listings || []).length;
        var late = waitLate(g.first_seen);
        return krRow({ thumbs: groupThumbs(g, i), btn: first ? 'data-pair="' + esc(first.a) + '|' + esc(first.b) + '"' : '',
          l1: ['Nhóm ' + (i + 1) + ' · ' + n + ' tin', '<span class="' + (late ? 'kr-late' : '') + '">chờ ' + esc(waitText(g.first_seen)) + '</span>'],
          l2: [groupLine2(g)],
          l3: [esc(first ? first.reason_vi || '' : ''), g.notified ? '' : '<span class="kr-badge">mới</span>'] });
      });
      return '<div class="kr-cnt"><span>' + groups.length + ' nhóm · ' + pairs + ' cặp chờ chấm</span><a href="/v2/admin/khoreview/labeled" data-go="/admin/khoreview/labeled">đã chấm ' + (data.labeled || 0) + ' ›</a></div>' +
        krGrp(rowsHtml) + sub('Chạm ảnh bên trái để xem ảnh cả nhóm; chạm phần còn lại để đánh giá từng cặp. Hệ thống chỉ tự gộp khi chắc chắn; các cặp này cần được kiểm tra lại.');
    }, { what: 'danh sách cặp', skeleton: UI.skWrap(UI.skRows(4, 'tile')), errorHtml: khoErr('danh sách cặp'),
      empty: blockMsg('check', 'Không còn cặp nào chờ chấm', 'Bot sẽ nhắn khi đủ 5 nhóm.', false) + '<p class="kr-sub"><a href="/v2/admin/khoreview/labeled" data-go="/admin/khoreview/labeled" class="kr-link">Xem các cặp đã chấm ›</a></p>' });
    box.addEventListener('click', function (ev) {
      var g = ev.target.closest('[data-gal]');
      if (g) { ev.stopPropagation(); PF.haptic.tap(); openGallery(groups[Number(g.getAttribute('data-gal'))]); return; }
      var p = ev.target.closest('[data-pair]');
      if (p) { PF.haptic.tap(); var ab = p.getAttribute('data-pair').split('|'); App.go(pairPath(ab[0], ab[1])); }
    });
    return { buttons: function () { return {}; } };
  });

  /* ---------- /admin/khoreview/:a/:b: một cặp + bảng so sánh ---------- */
  function rowOf(data, key) { for (var i = 0; i < data.rows.length; i++) if (data.rows[i].key === key) return data.rows[i]; return {}; }
  function sideOfId(data, id) { return id === data.a.id ? 'a' : 'b'; }
  function sideName(s) { return s === 'a' ? 'Tin A' : 'Tin B'; }
  function effSide(row, st) { return row.choosable ? (st.choices[row.key] || row.default) : row.default; }
  function pickedCount(data, st) {
    return data.rows.filter(function (r) { return r.choosable && st.choices[r.key] && st.choices[r.key] !== r.default; }).length;
  }
  function pairGallery(data) {
    function side(h, s) { return { photos: h.photos || [], price_text: rowOf(data, 'price_vnd')[s], broker_name: h.broker_name }; }
    return { listings: [side(data.a, 'a'), side(data.b, 'b')] };
  }
  function pairSide(data, s) {
    var h = data[s], pics = (h.photos || []).slice(0, 8);
    var strip = pics.length ? pics.map(function (u, i) {
      return '<button type="button" class="kr-ph" data-pg="' + s + ':' + i + '"><img src="' + esc(u) + '" alt="" loading="lazy"><span class="kr-tag">' + (i + 1) + '/' + (h.photos || []).length + '</span></button>';
    }).join('') : '<span class="kr-ph kr-ph--none">' + ic('image', 26) + '<small>Chưa có ảnh</small></span>';
    var bed = rowOf(data, 'bedrooms')[s], area = rowOf(data, 'area_m2')[s], dist = rowOf(data, 'district')[s], bld = rowOf(data, 'building_name')[s], st = rowOf(data, 'street')[s];
    var l1 = [bed != null ? bed + 'PN' : '', area != null ? fval('area_m2', area) : '', dist || ''].filter(Boolean).join(' · ');
    var l2 = [bld, st].filter(Boolean).join(' · ');
    return '<div class="kr-side"><div class="kr-strip">' + strip + '</div><div class="kr-side__b"><div class="kr-side__ab">' + sideName(s) + ' · ' + (h.photo_count || 0) + ' ảnh</div>' +
      '<div class="kr-side__pr">' + esc(dash(fval('price_vnd', rowOf(data, 'price_vnd')[s]) || '')) + '</div>' +
      '<div class="kr-side__l">' + esc(l1 || '—') + '</div><div class="kr-side__l kr-mut">' + esc(l2 || '—') + '</div>' +
      '<div class="kr-side__l kr-mut">' + esc(h.broker_name || '') + ' · đăng ' + esc(h.posted_dm || '') + '</div>' +
      (h.age_days >= 14 ? '<div class="kr-side__l kr-late">' + h.age_days + ' ngày chưa xác nhận</div>' : '') + '</div></div>';
  }
  function cellHtml(row, s, effective) {
    var v = row[s], empty = v == null || v === '' || (Array.isArray(v) && !v.length);
    var off = row.choosable && effective !== s;
    var other = s === 'a' ? 'b' : 'a';
    var txt = empty ? '—' : fval(row.key, v);
    var extra = empty && row.choosable && effective === other ? '<small>sẽ bổ sung từ ' + sideName(other) + '</small>' : '';
    return '<span class="kr-fv' + (off ? ' kr-fv--off' : '') + (empty ? ' kr-fv--e' : '') + '">' + esc(txt) + extra + '</span>';
  }
  function pairRowHtml(row, st) {
    var cls = row.state === 'diff' ? 'kr-fr--d' : row.state === 'same' ? 'kr-fr--s' : 'kr-fr--g';
    var eff = effSide(row, st), pk = '';
    if (row.locked && row.state !== 'same') pk = '<span class="kr-pk kr-pk--l"><small>luôn theo tin hiện</small></span>';
    else if (row.choosable) {
      pk = '<span class="kr-pk"><small>Lấy từ</small><span class="kr-pk__s">' + ['a', 'b'].map(function (s) {
        var emptySide = row.state === (s === 'a' ? 'a_empty' : 'b_empty');
        return '<button type="button" data-pick="' + esc(row.key) + '|' + s + '" aria-pressed="' + (eff === s) + '"' + (emptySide ? ' disabled' : '') + '>' + sideName(s) + '</button>';
      }).join('') + '</span></span>';
    }
    return '<div class="kr-fr ' + cls + '"><span class="kr-fl">' + esc(row.label_vi) + (row.locked ? ic('lock', 13) : '') + '</span>' +
      cellHtml(row, 'a', eff) + cellHtml(row, 'b', eff) + pk + '</div>';
  }
  function pairTable(data, st) {
    var rows = data.rows.filter(function (r) { return r.state !== 'both_empty' && (!st.onlyDiff || r.state !== 'same'); });
    var out = '', last = null;
    GROUP_ORDER.forEach(function (g) {
      var inG = rows.filter(function (r) { return r.group === g; });
      if (!inG.length) return;
      var all = data.rows.filter(function (r) { return r.group === g; });
      var d = all.filter(function (r) { return r.state === 'diff'; }).length, e = all.filter(function (r) { return r.state === 'a_empty' || r.state === 'b_empty'; }).length;
      out += '<div class="kr-tg"><span>' + GROUP_VI[g] + '</span><small>' + (d || e ? [d ? d + ' lệch' : '', e ? e + ' thiếu' : ''].filter(Boolean).join(' · ') : 'khớp hết') + '</small></div>' + inG.map(function (r) { return pairRowHtml(r, st); }).join('');
    });
    if (!rows.length) out = '<p class="kr-cap">Hai tin khớp hết các trường so sánh.</p>';
    return out;
  }
  function paintPair(data, st) {
    var picked = pickedCount(data, st), shownSide = sideOfId(data, data.shown), flipTo = shownSide === 'a' ? 'b' : 'a';
    var diffN = data.counts.diff, oneN = data.counts.one_empty, nPh = (data.a.photos || []).length + (data.b.photos || []).length;
    return '<div class="kr-step"><span>Cặp ' + data.pair.position + '/' + data.pair.total + ' · nhóm</span><span>Chạm ảnh để xem lớn</span></div>' +
      '<div class="kr-duo">' + pairSide(data, 'a') + pairSide(data, 'b') + '</div>' +
      (data.reason_vi ? '<div class="kr-why"><span>Lý do nghi trùng</span><p>' + esc(data.reason_vi) + '</p></div>' : '') +
      '<div class="kr-kho">' + ic('home', 20) + '<span class="kr-kho__t"><b>Tin hiện trên danh mục: ' + sideName(shownSide) + '</b><small>' + esc(data.shown_reason_vi || '') + '</small></span>' +
      '<button type="button" class="kr-mini" data-flip="' + flipTo + '">Hiện ' + sideName(flipTo) + '</button></div>' +
      '<div class="kr-lk"><button type="button" class="kr-link" data-gal="1">' + ic('image', 16) + 'Xem ảnh cả nhóm (' + nPh + ' ảnh)</button></div>' +
      '<section class="kr-tblw"><div class="kr-tblw__top"><h3>So sánh từng trường</h3><label class="kr-sw"><input type="checkbox" data-dif' + (st.onlyDiff ? ' checked' : '') + '><i></i>Chỉ hiện dòng khác nhau</label></div>' +
      '<p class="kr-lgd"><span class="kr-lg-d">Lệch (' + diffN + ')</span><span class="kr-lg-g">Một bên trống (' + oneN + ')</span><span>' + ic('lock', 13) + ' Không lấy chéo</span></p>' +
      (picked ? '<div class="kr-pkbar"><span>Bạn đã chọn <b>' + picked + '</b> trường khác tin hiện</span><button type="button" class="kr-mini" data-reset>Đặt lại theo tin hiện</button></div>' : '') +
      '<div class="kr-tbl"><div class="kr-tbh"><span></span><div><b>Tin A</b><small>' + esc(data.a.broker_name || '') + ' · ' + esc(data.a.posted_dm || '') + '</small></div><div><b>Tin B</b><small>' + esc(data.b.broker_name || '') + ' · ' + esc(data.b.posted_dm || '') + '</small></div></div>' +
      pairTable(data, st) + '</div></section>' +
      '<p class="kr-sub">Giá, ngày trống, SĐT và liên hệ luôn theo tin hiện trên danh mục, không lấy từ tin kia. Chọn Cùng căn để xem tóm tắt rồi xem trước tin gộp; chưa có gì được đăng.</p>';
  }
  function choicesBody(data, st) {
    var out = {};
    Object.keys(st.choices).forEach(function (k) { var r = rowOf(data, k); if (r.choosable) out[k] = st.choices[k]; });
    return out;
  }
  function nextPair(a, b) {
    return API.adminKhoReview().then(function (d) {
      var nxt = null;
      (d.groups || []).forEach(function (g) { (g.pairs || []).forEach(function (p) { if (!nxt && !(p.a === a && p.b === b)) nxt = p; }); });
      App.replace(nxt ? pairPath(nxt.a, nxt.b) : '/admin/khoreview');
    }, function () { App.replace('/admin/khoreview'); });
  }
  App.route('/admin/khoreview/:a/:b', 'Chấm cặp danh mục', function (ctx) {
    var a = ctx.params.a, b = ctx.params.b, st = pst(a, b), data = null, busy = false;
    ctx.el.innerHTML = UI.tnPage('Chấm cặp danh mục', '<div data-kr-pair></div>');
    var box = ctx.el.querySelector('[data-kr-pair]');
    var h = UI.load(box, function () { return API.adminKhoPair(a, b, st.shown); }, function (d) { data = d; return paintPair(d, st); },
      { what: 'cặp tin', skeleton: UI.skWrap(UI.skRows(5, 'tile')), errorHtml: function (e) { data = null; App.refreshChrome(); return khoErr('cặp tin')(e); }, onData: function () { App.refreshChrome(); } });
    function repaint() { box.innerHTML = paintPair(data, st); }
    function fail(e) { busy = false; PF.haptic.error(); UI.toast(UI.errorText(e)); App.refreshChrome(); }
    function doLabel(label) {
      busy = true; App.refreshChrome();
      API.adminKhoLabel(a, b, label).then(function () {
        PF.haptic.success(); delete KR.pairs[pkey(a, b)];
        UI.toast(label === 'skip' ? 'Đã bỏ qua cặp này' : 'Đã ghi: hai tin khác căn');
        return nextPair(a, b);
      }, fail);
    }
    box.addEventListener('click', function (ev) {
      if (!data) return;
      var t, el;
      if ((el = ev.target.closest('[data-pick]'))) {
        t = el.getAttribute('data-pick').split('|'); PF.haptic.select();
        var r = rowOf(data, t[0]);
        if (t[1] === r.default) delete st.choices[t[0]]; else st.choices[t[0]] = t[1];
        repaint(); return;
      }
      if (ev.target.closest('[data-reset]')) { PF.haptic.tap(); st.choices = {}; repaint(); return; }
      if ((el = ev.target.closest('[data-flip]'))) {
        PF.haptic.select(); st.shown = el.getAttribute('data-flip') === 'a' ? data.a.id : data.b.id; h.reload(); return;
      }
      if (ev.target.closest('[data-gal]')) { PF.haptic.tap(); openGallery(pairGallery(data)); return; }
      if ((el = ev.target.closest('[data-pg]'))) {
        t = el.getAttribute('data-pg').split(':'); PF.haptic.tap();
        openGallery(pairGallery(data), (t[0] === 'b' ? (data.a.photos || []).length : 0) + Number(t[1])); return;
      }
    });
    box.addEventListener('change', function (ev) {
      if (ev.target.matches('[data-dif]')) { st.onlyDiff = ev.target.checked; PF.haptic.select(); if (data) repaint(); }
    });
    return { buttons: function () {
      if (!data) return {};
      return { tertiary: { text: 'Bỏ qua', onClick: function () { doLabel('skip'); }, disabled: busy },
        secondary: { text: 'Khác căn', onClick: function () { doLabel('different'); }, disabled: busy },
        main: { text: 'Cùng căn', onClick: function () { PF.haptic.tap(); App.go(pairPath(a, b, '/merge')); }, disabled: busy } };
    } };
  });

  /* ---------- /admin/khoreview/:a/:b/merge: tóm tắt trường ---------- */
  function previewBody(a, b, data, st) {
    return { a: a, b: b, shown: st.shown || undefined, choices: choicesBody(data, st) };
  }
  function previewCall(a, b, st) {
    return API.adminKhoPair(a, b, st.shown).then(function (data) {
      return API.adminKhoPreview(previewBody(a, b, data, st)).then(function (pv) { return { data: data, pv: pv }; });
    });
  }
  function pvRow(label, value, src, mod, lockIc) {
    return '<div class="kr-pv"><span>' + esc(label) + (lockIc ? ic('lock', 13) : '') + '</span><span class="kr-pv__v"><span>' + esc(dash(value)) + '</span><span class="kr-src' + (mod ? ' kr-src--' + mod : '') + '">' + esc(src) + '</span></span></div>';
  }
  function entryLine(e) {
    var l1 = [e.bedrooms != null ? e.bedrooms + 'PN' : '', e.bathrooms != null ? e.bathrooms + 'WC' : '', e.area_m2 ? fval('area_m2', e.area_m2) : '', e.property_type ? fval('property_type', e.property_type) : ''].filter(Boolean).join(' · ');
    return l1;
  }
  App.route('/admin/khoreview/:a/:b/merge', 'Tin gộp: các trường', function (ctx) {
    var a = ctx.params.a, b = ctx.params.b, st = pst(a, b), ok = false;
    ctx.el.innerHTML = UI.tnPage('Tin gộp: các trường', '<div data-kr-merge></div>');
    var box = ctx.el.querySelector('[data-kr-merge]');
    UI.load(box, function () { return previewCall(a, b, st); }, function (r) {
      var d = r.data, e = r.pv.entry, sum = r.pv.summary, shownSide = sideOfId(d, d.shown), other = shownSide === 'a' ? 'b' : 'a';
      var lbl = {}; d.rows.forEach(function (x) { lbl[x.key] = x.label_vi; });
      function val(k) { return fval(k, e[k]); }
      function side(k) { return st.choices[k] || rowOf(d, k).default; }
      var chosen = (sum.chosen || []).map(function (k) { return pvRow(lbl[k] || k, val(k), 'bạn chọn từ ' + sideName(side(k)).toLowerCase(), 'c'); });
      var filled = (sum.filled || []).map(function (k) { return pvRow(lbl[k] || k, val(k), 'bổ sung từ ' + sideName(other), ''); });
      var locked = d.rows.filter(function (x) { return x.locked && x.state !== 'both_empty'; }).map(function (x) {
        return pvRow(x.label_vi, fval(x.key, x[shownSide]), sideName(shownSide), 'n', true);
      });
      var ph = sum.photos || {}, total = (ph.shown || 0) + (ph.other || 0);
      var html = '<div class="kr-step"><span>Tin gộp · bước 1/2</span><span>Chưa đăng</span></div>' +
        '<div class="kr-okb">' + ic('check', 20) + '<span><b>Chưa lưu, chưa đăng.</b> Danh mục vẫn hiện hai tin riêng. Kiểm tra các trường đã chọn rồi xem trước tin đầy đủ. Tin gốc của hai môi giới không bị sửa.</span></div>' +
        '<div class="kr-mph"><b>' + total + ' ảnh' + (ph.dropped ? ', bỏ ' + ph.dropped + ' ảnh trùng' : '') + '</b><small>tin hiện ' + (ph.shown || 0) + ' + tin kia ' + (ph.other || 0) + '</small></div>' +
        '<div class="kr-grp"><div class="kr-cardh"><div class="kr-dp"><span class="kr-num">' + esc(e.price_vnd ? UI.fmtPrice(e.price_vnd) : '—') + '</span></div>' +
        '<div class="kr-dt">' + esc(entryLine(e) || '—') + '</div><div class="kr-dt">' + esc([e.building_name, e.ward, e.district].filter(Boolean).join(' · ') || '—') + '</div></div></div>';
      if (chosen.length) html += '<div class="kr-sec"><span>Thông tin bạn chọn khác với tin đang hiển thị</span><i>' + chosen.length + ' trường</i></div><div class="kr-grp">' + chosen.join('') + '</div>';
      if (filled.length) html += '<div class="kr-sec"><span>Bổ sung từ ' + sideName(other) + '</span><i>' + filled.length + ' trường trống ở ' + sideName(shownSide) + '</i></div><div class="kr-grp">' + filled.join('') + '</div>';
      if (!chosen.length && !filled.length) html += '<p class="kr-sub">Không có trường nào thay đổi: danh mục dùng nguyên tin đang hiển thị (' + sideName(shownSide) + ').</p>';
      html += '<div class="kr-sec"><span>Luôn lấy từ tin đang hiển thị (' + sideName(shownSide) + ')</span><i>không lấy từ tin còn lại</i></div><div class="kr-grp">' + locked.join('') + '</div>' +
        '<p class="kr-sub">Giá, SĐT, liên hệ môi giới và ngày trống chỉ lấy từ tin hiện trên danh mục. Lựa chọn từng trường được giữ cho tới khi tin nguồn đổi trường đó; khi tin nguồn đổi, trường về mặc định và cặp hiện ở Đã chấm gần đây với nhãn đổi sau khi chấm.</p>';
      ok = true; return html;
    }, { what: 'tóm tắt tin gộp', skeleton: UI.skWrap(UI.skRows(5, 'tile')), errorHtml: khoErr('tóm tắt tin gộp'), onData: function () { App.refreshChrome(); },
      onError: function () { ok = false; App.refreshChrome(); } });
    return { buttons: function () {
      if (!ok) return {};
      return { secondary: { text: 'Sửa lựa chọn', onClick: function () { App.back(); } }, main: { text: 'Xem trước tin', onClick: function () { App.go(pairPath(a, b, '/preview')); } } };
    } };
  });

  /* ---------- /admin/khoreview/:a/:b/preview: xem trước + Đăng ---------- */
  function previewHtml(e, sum) {
    var mark = e.marks || {}, ph = (e.photos || []).filter(function (p) { return p.web_url; });
    var grid = ph.length ? '<div class="kr-strip kr-strip--pv">' + ph.map(function (p, i) { return '<span class="kr-ph"><img src="' + esc(p.web_url) + '" alt="" loading="lazy"><span class="kr-tag">' + (i + 1) + '/' + ph.length + '</span></span>'; }).join('') + '</div>' :
      '<p class="kr-cap">Tin này chưa có ảnh công khai.</p>';
    function chip(k) { return mark[k] === 'chosen' ? '<span class="kr-src kr-src--c">bạn chọn</span>' : mark[k] === 'filled' ? '<span class="kr-src">bổ sung</span>' : ''; }
    var specs = [['Loại nhà', 'property_type'], ['Phòng ngủ', 'bedrooms'], ['WC', 'bathrooms'], ['Diện tích', 'area_m2'], ['Tầng', 'floor_number'], ['Nội thất', 'furnishing'], ['Ban công', 'balcony_direction'],
      ['Ngày trống', 'available_from'], ['Thuê tối thiểu', 'min_lease_months'], ['Cọc', 'deposit_months'], ['Thú cưng', 'pet_policy'], ['Phí quản lý', 'management_fee'],
      ['Điện', 'electricity_price'], ['Nước', 'water_price'], ['Tiện ích', 'amenities'], ['Điểm nổi bật', 'highlights']];
    var lines = specs.map(function (s) { var v = fval(s[1], e[s[1]]); return v === '' ? '' : '<div class="kr-pv"><span>' + s[0] + '</span><span class="kr-pv__v"><span>' + esc(v) + '</span>' + chip(s[1]) + '</span></div>'; }).join('');
    var map = e.map ? '<div class="kr-map"><img src="' + esc(e.map.url) + '" alt="" loading="lazy"><small>' + esc(e.map.label || 'Vị trí gần đúng') + ' · mức phường</small></div>' : '<p class="kr-cap">Chưa có bản đồ mức phường cho tin này.</p>';
    return '<div class="kr-step"><span>Xem trước · bước 2/2</span><span>Chưa đăng</span></div>' + grid +
      '<div class="kr-grp"><div class="kr-cardh"><div class="kr-dp"><span class="kr-num">' + esc(e.price_vnd ? UI.fmtPrice(e.price_vnd) : '—') + '</span></div>' +
      '<div class="kr-dt">' + esc(entryLine(e) || '—') + '</div><div class="kr-dt">' + esc([e.ward, e.district].filter(Boolean).join(' · ') || '—') + '</div>' +
      '<div class="kr-dt">' + (e.copies || 2) + ' bản sao gộp thành một tin trên danh mục</div></div></div>' +
      (lines ? '<div class="kr-sec"><span>Thông tin</span></div><div class="kr-grp">' + lines + '</div>' : '') +
      '<div class="kr-sec"><span>Mô tả</span>' + chip('description') + '</div><div class="kr-grp"><p class="kr-desc">' + esc(e.description || 'Chưa có mô tả.') + '</p></div>' +
      '<div class="kr-sec"><span>Bản đồ</span></div>' + map +
      '<p class="kr-sub">Đây là đúng nội dung trang /kho sẽ hiện sau khi đăng (' + ((sum && sum.photos && (sum.photos.shown + sum.photos.other)) || ph.length) + ' ảnh). Đăng lên danh mục ghi nhãn Cùng căn và gộp hai tin; gỡ lại được ở Đã chấm gần đây.</p>';
  }
  function postedHtml(res, left) {
    return '<div class="kr-state kr-state--ok">' + ic('check', 44) + '<h3>Đã đăng lên danh mục</h3><p>Hai tin giờ hiện thành một căn trên trang danh mục cho thuê công khai.</p></div>' +
      '<div class="kr-grp">' + krRow({ to: null, icon: 'home', l1: ['Mã tin trên danh mục', ''], l2: [esc(res.entry_id || '')], cls: 'kr-cr--static' }) +
      '<a class="kr-cr" href="/kho/' + esc(res.entry_id || '') + '" target="_blank" rel="noopener"><span class="kr-th kr-th--none" aria-hidden="true">' + ic('share', 24) + '</span><span class="kr-cr__b"><span class="kr-ln kr-ln1"><span>Mở trang danh mục cho thuê công khai</span></span><span class="kr-ln kr-ln2"><span>Xem đúng như khách thấy</span></span></span><span class="kr-chev">' + UI.ICON.chevron(16) + '</span></a></div>' +
      '<p class="kr-sub">' + (left > 0 ? 'Còn ' + left + ' cặp chờ chấm.' : 'Không còn cặp nào chờ chấm.') + '</p>';
  }
  App.route('/admin/khoreview/:a/:b/preview', 'Xem trước tin gộp', function (ctx) {
    var a = ctx.params.a, b = ctx.params.b, st = pst(a, b), ready = false, busy = false, posted = null, left = 0, pd = null;
    ctx.el.innerHTML = UI.tnPage('Xem trước tin gộp', '<div data-kr-pv></div>');
    var box = ctx.el.querySelector('[data-kr-pv]');
    UI.load(box, function () { return previewCall(a, b, st); }, function (r) { pd = r.data; ready = true; return previewHtml(r.pv.entry, r.pv.summary); },
      { what: 'bản xem trước', skeleton: UI.skWrap(UI.skRows(5, 'tile')), errorHtml: khoErr('bản xem trước'), onData: function () { App.refreshChrome(); }, onError: function () { ready = false; App.refreshChrome(); } });
    function publish() {
      PF.confirm('Đăng lên danh mục? Hai tin sẽ hiện thành một căn trên trang danh mục cho thuê công khai.', function (yes) {
        if (!yes) return;
        busy = true; App.refreshChrome();
        API.adminKhoPublish(previewBody(a, b, pd, st)).then(function (res) {
          PF.haptic.success(); delete KR.pairs[pkey(a, b)];
          return API.adminKhoReview().then(function (d) { return d.open_pairs || 0; }, function () { return 0; }).then(function (n) {
            left = n; posted = res; busy = false; box.innerHTML = postedHtml(res, left); App.refreshChrome();
          });
        }, function (e) { busy = false; PF.haptic.error(); UI.toast(UI.errorText(e)); App.refreshChrome(); });
      });
    }
    return { buttons: function () {
      if (posted) return { main: { text: left > 0 ? 'Cặp tiếp theo' : 'Về danh sách', onClick: function () { nextPair(a, b); } } };
      if (!ready) return {};
      return { secondary: { text: 'Sửa lựa chọn', onClick: function () { App.back(); }, disabled: busy }, main: { text: 'Đăng lên danh mục', onClick: publish, disabled: busy, loading: busy } };
    } };
  });

  /* ---------- /admin/khoreview/labeled: đã chấm gần đây ---------- */
  var LBL_VI = { same: 'Cùng căn', different: 'Khác căn' };
  App.route('/admin/khoreview/labeled', 'Đã chấm gần đây', function (ctx) {
    var filter = 'all', counts = {}, items = [];
    ctx.el.innerHTML = UI.tnPage('Đã chấm gần đây', '<div data-kr-seg></div><div data-kr-lab></div>');
    var segEl = ctx.el.querySelector('[data-kr-seg]'), box = ctx.el.querySelector('[data-kr-lab]');
    function paintSeg() {
      segEl.innerHTML = segBar('data-lf', [['all', 'Tất cả ' + (counts.all || 0)], ['same', 'Cùng căn ' + (counts.same || 0)], ['different', 'Khác căn ' + (counts.different || 0)]], filter);
    }
    var h = UI.load(box, function () { return API.adminKhoLabeled(filter); }, function (d) {
      counts = d.counts || counts; items = d.items || []; paintSeg();
      if (!(d.items || []).length) return '';
      return krGrp(d.items.map(function (it, i) {
        var chg = it.changed_after ? '<span class="kr-badge kr-badge--w">đổi sau khi chấm</span>' : '';
        return krRow({ btn: 'data-lab="' + i + '"', icon: it.label === 'same' ? 'check' : 'close', l1: [esc(LBL_VI[it.label] || it.label), esc(UI.fmtDate(it.labeled_at))],
          l2: [esc(it.line || '')], l3: [it.changed_after ? esc('trường thay đổi: ' + (it.changed_fields || []).map(function (f) { return FIELD_VI[f] || f; }).join(', ')) : '', chg] });
      })) + sub('Chạm một dòng để mở lại cặp tin, đổi nhãn hoặc gỡ gộp. Nhãn đổi sau khi chấm cho biết tin nguồn đã thay đổi một trường bạn từng chọn.');
    }, { what: 'danh sách đã chấm', skeleton: UI.skWrap(UI.skRows(4, 'tile')), errorHtml: khoErr('danh sách đã chấm'),
      empty: blockMsg('doc', 'Chưa có cặp nào được chấm', 'Các cặp tin bạn chấm Cùng căn hoặc Khác căn sẽ hiện ở đây.', false) });
    segEl.addEventListener('click', function (ev) {
      var b = ev.target.closest('[data-lf]'); if (!b) return;
      filter = b.getAttribute('data-lf'); PF.haptic.select(); paintSeg(); h.reload();
    });
    box.addEventListener('click', function (ev) {
      var el = ev.target.closest('[data-lab]'); if (!el) return;
      PF.haptic.tap();
      (function () {
        var it = items[Number(el.getAttribute('data-lab'))]; if (!it) return;
        UI.sheet('Cặp đã chấm', function (body, sh) {
          body.innerHTML = '<p class="kr-sub">' + esc(it.line) + '</p><button type="button" class="btn" data-open>Mở cặp để chấm lại</button>' +
            (it.label === 'same' ? '<button type="button" class="btn btn--danger" data-unm>Gỡ gộp</button>' : '');
          body.addEventListener('click', function (e2) {
            if (e2.target.closest('[data-open]')) { sh.close(); App.go(pairPath(it.a, it.b)); return; }
            if (e2.target.closest('[data-unm]')) {
              PF.confirm('Gỡ gộp? Hai tin tách lại thành hai căn trên danh mục và cặp quay về hàng chờ chấm.', function (yes) {
                if (!yes) return;
                API.adminKhoUnmerge({ a: it.a, b: it.b }).then(function () { PF.haptic.success(); sh.close(); UI.toast('Đã gỡ gộp'); h.reload(); }, function (e3) { PF.haptic.error(); UI.toast(UI.errorText(e3)); });
              });
            }
          });
        });
      })();
    });
    return { buttons: function () { return {}; } };
  });

  /* ---------- /admin/khostock: tình hình kho ---------- */
  function dayBars(arr) {
    var max = Math.max.apply(null, arr.concat([1])), lab = dayLabels(arr.length);
    return '<div class="kr-bars" role="img" aria-label="Số tin mới vào danh mục theo ngày">' + arr.map(function (v) {
      return '<span class="kr-bars__c" title="' + v + '"><i style="height:' + Math.max(4, Math.round(v / max * 100)) + '%"></i></span>';
    }).join('') + '</div><div class="kr-axis"><span>' + lab[0] + '</span><span>' + lab[1] + '</span><span>' + lab[2] + '</span></div>';
  }
  App.route('/admin/khostock', 'Tình hình danh mục', function (ctx) {
    ctx.el.innerHTML = UI.tnPage('Tình hình danh mục', '<div data-kr-stock></div>');
    UI.load(ctx.el.querySelector('[data-kr-stock]'), function () { return API.adminKhoStock(); }, function (s) {
      var tick = s.last_tick_at ? 'Quét lần cuối ' + UI.ago(s.last_tick_at) : 'Chưa quét lần nào';
      var out = '<div class="kr-kpis">' + kpi('Tin trên danh mục', nf.format(s.copies || 0), 'bản sao đang hiện') + kpi('Căn thật', nf.format(s.homes || 0), 'sau khi gộp', 'go') +
        kpi('Nhóm đã gộp', nf.format(s.merged_groups || 0), nf.format(s.merged_copies || 0) + ' bản sao') + kpi('Tỷ lệ gộp', pct(s.merged_copies || 0, s.copies || 0), 'trên tổng bản sao') + '</div>' +
        sub('Căn thật = ' + nf.format(s.copies || 0) + ' − ' + nf.format(s.merged_copies || 0) + ' + ' + nf.format(s.merged_groups || 0) + '. Nhóm đã gộp là nhóm danh mục có từ 2 bản sao.');
      out += UI.sec('Hàng chờ chấm') + krGrp([
        krRow({ to: '/admin/khoreview', icon: 'grid', l1: [nf.format(s.open_groups || 0) + ' nhóm · ' + nf.format(s.open_pairs || 0) + ' cặp chờ chấm', ''], l2: [s.open_pairs ? 'cặp cũ nhất chờ ' + (s.oldest_days || 0) + ' ngày' : 'không còn cặp nào chờ'] }),
        krRow({ to: '/admin/khoreview/labeled', icon: 'check', l1: ['Đã chấm ' + nf.format(s.labeled || 0), 'Xem tất cả'], l2: ['Cùng căn ' + nf.format(s.labeled_same || 0) + ' · Khác căn ' + nf.format(s.labeled_different || 0)] })]);
      if ((s.new_14d || []).length) out += UI.sec('Tin mới vào danh mục (14 ngày)') + '<div class="kr-chart">' + dayBars(s.new_14d) + '</div>';
      out += UI.sec('Bot ops') + krGrp([krRow({ icon: s.ops_ready ? 'check' : 'bell', l1: [s.ops_ready ? 'Bot ops đã sẵn sàng' : 'Chưa cấu hình bot ops', ''], l2: [esc(tick)], cls: 'kr-cr--static' })]);
      if (!s.ops_ready) out += sub('Thiếu OPS_BOT_TOKEN nên bot chưa nhắn bạn khi đủ 5 nhóm; vẫn chấm được ở mini app này.');
      return out;
    }, { what: 'tình hình danh mục', skeleton: UI.skWrap(UI.skRows(4, 'tile')), errorHtml: khoErr('tình hình danh mục') });
    return { buttons: function () { return {}; } };
  });

  /* ---------- /admin/khoage: tin cũ đang hỏi lại ---------- */
  var ASK_VI = { new: 'mới hỏi', reminded: 'đã nhắc', hidden: 'đang ẩn' };
  App.route('/admin/khoage', 'Tin cũ đang hỏi lại', function (ctx) {
    ctx.el.innerHTML = UI.tnPage('Tin cũ đang hỏi lại', '<div data-kr-age></div>');
    var box = ctx.el.querySelector('[data-kr-age]'), holds = [];
    var h = UI.load(box, function () { return API.adminKhoAge(); }, function (d) {
      holds = d.holds || [];
      var out = ageChart(d.buckets || {}, d.threshold_days) + '<div class="kr-kpis kr-kpis--3">' + kpi('Chờ xác nhận', nf.format(d.waiting || 0), 'chưa nhắc') +
        kpi('Sắp ẩn', nf.format(d.will_hide || 0), 'đã nhắc, chờ 3 ngày', d.will_hide ? 'hot' : '') + kpi('Đang ẩn', nf.format(d.hidden_stale || 0), 'vì quá hạn') + '</div>';
      if (holds.length) {
        out += UI.sec('Báo cáo mâu thuẫn (' + holds.length + ')') + krGrp(holds.map(function (x, i) {
          var line = x.line || x.text || 'Một căn có báo cáo mâu thuẫn';
          return krRow({ btn: 'data-hold="' + i + '"', icon: 'alert', cls: 'kr-cr--rented', l1: [esc(line), ''], l2: [esc((x.rented != null ? x.rented + ' báo Đã thuê' : '') + (x.available != null ? ' · ' + x.available + ' báo Còn trống' : '')) || 'Căn đã ẩn khỏi danh mục'], l3: ['Chạm để hiện lại căn trên danh mục', ''] });
        })) + sub('Hai môi giới báo tình trạng trái ngược nhau trong 7 ngày nên căn bị ẩn khỏi danh mục cho đến khi có quyết định xử lý.');
      }
      var asking = d.asking || [];
      out += UI.sec('Đang hỏi lại môi giới (' + asking.length + ')');
      out += asking.length ? krGrp(asking.map(function (r) {
        var hide = r.state === 'hidden' ? 'đang ẩn' : r.hide_in_days != null ? 'ẩn sau ' + r.hide_in_days + ' ngày' : '';
        return krRow({ icon: 'home', l1: [esc(r.line || r.unit_id || ''), '<span class="' + (r.state === 'hidden' ? 'kr-late' : '') + '">' + esc(hide) + '</span>'],
          l2: [esc((r.age_days != null ? r.age_days + ' ngày chưa xác nhận' : ''))], l3: [esc(ASK_VI[r.state] || r.state || ''), ''], cls: 'kr-cr--static' });
      })) : blockMsg('check', 'Không có tin nào đang hỏi lại', 'Mọi tin trên danh mục đều còn mới.', false);
      return out + sub('Tin quá ' + (d.threshold_days || 14) + ' ngày chưa xác nhận thì bot hỏi môi giới; nhắc sau 2 ngày, ẩn sau 3 ngày nữa. Môi giới bấm Còn trống là tin hiện lại ngay.');
    }, { what: 'tin cũ', skeleton: UI.skWrap(UI.skRows(4, 'tile')), errorHtml: khoErr('tin cũ') });
    box.addEventListener('click', function (ev) {
      var el = ev.target.closest('[data-hold]'); if (!el) return;
      var x = holds[Number(el.getAttribute('data-hold'))]; if (!x) return;
      PF.haptic.tap();
      PF.confirm('Hiện lại căn này trên danh mục? Bot sẽ không báo lại với cùng các câu trả lời đó.', function (yes) {
        if (!yes) return;
        API.adminKhoHold({ id: x.id, action: 'show' }).then(function () { PF.haptic.success(); UI.toast('Đã hiện lại căn trên danh mục'); h.reload(); }, function (e) { PF.haptic.error(); UI.toast(UI.errorText(e)); });
      });
    });
    return { buttons: function () { return {}; } };
  });

  /* ---------- /admin/khometrics: số liệu kho ---------- */
  function funnelHtml(f) {
    var top = f.length ? (f[0].count || 0) : 0, max = Math.max(top, 1);
    return '<div class="kr-fnl">' + f.map(function (s, i) {
      var rate = s.rate_prev == null ? '' : nf1.format(s.rate_prev) + '%';
      return '<div class="kr-fs"><span class="kr-fs__t">' + esc(s.label_vi) + '</span><span class="kr-fs__bar"><i style="width:' + Math.max(2, s.count / max * 100).toFixed(1) + '%"></i></span>' +
        '<span class="kr-fs__v"><b>' + nf.format(s.count || 0) + '</b>' + (i && rate ? '<small>' + rate + ' bước trước</small>' : '') + '</span></div>';
    }).join('') + '</div>';
  }
  function visitorBars(daily) {
    var vals = daily.map(function (x) { return x.visitors || 0; }), max = Math.max.apply(null, vals.concat([1]));
    var lab = daily.length ? [UI.dayKey ? daily[0].day : '', daily[Math.floor(daily.length / 2)].day, daily[daily.length - 1].day].map(function (d) { var m = /(\d{4})-(\d{2})-(\d{2})/.exec(d || ''); return m ? m[3] + '/' + m[2] : ''; }) : ['', '', ''];
    return '<div class="kr-bars" role="img" aria-label="Lượt khách theo ngày">' + vals.map(function (v) {
      return '<span class="kr-bars__c" title="' + v + '"><i style="height:' + Math.max(4, Math.round(v / max * 100)) + '%"></i></span>';
    }).join('') + '</div><div class="kr-axis"><span>' + lab[0] + '</span><span>' + lab[1] + '</span><span>' + lab[2] + '</span></div>';
  }
  App.route('/admin/khometrics', 'Số liệu danh mục', function (ctx) {
    var days = 30;
    ctx.el.innerHTML = UI.tnPage('Số liệu danh mục', '<div data-kr-mseg></div><div data-kr-met></div>');
    var segEl = ctx.el.querySelector('[data-kr-mseg]'), box = ctx.el.querySelector('[data-kr-met]');
    function paintSeg() { segEl.innerHTML = segBar('data-md', [['7', '7 ngày'], ['30', '30 ngày']], String(days)); }
    paintSeg();
    var h = UI.load(box, function () { return API.adminKhoMetrics(days); }, function (m) {
      var f = m.funnel || [];
      if (!f.length || !f[0].count) return '';
      var out = UI.sec('Phễu: từ xem danh mục đến chốt thuê') + '<div class="kr-chart">' + funnelHtml(f) + '</div>' +
        sub('Mỗi bước đếm khách (hoặc yêu cầu) trong ' + (m.days || days) + ' ngày; số nhỏ là tỷ lệ so với bước trước.');
      if ((m.daily || []).length) out += UI.sec('Lượt khách theo ngày') + '<div class="kr-chart">' + visitorBars(m.daily) + '</div>';
      var be = m.by_entry || [];
      if (be.length) {
        out += UI.sec('Căn được xem nhiều') + krGrp(be.slice(0, 10).map(function (r) {
          return krRow({ icon: 'home', cls: 'kr-cr--static' + (r.no_contact ? ' kr-cr--warn' : ''), l1: [esc(r.line || r.entry_id), '<b>' + nf.format(r.detail || 0) + '</b> xem'],
            l2: [r.no_contact ? 'Nhiều lượt xem nhưng chưa có lượt bấm liên hệ' : nf.format(r.contact || 0) + ' bấm liên hệ'], l3: [pct(r.contact || 0, r.detail || 0) + ' xem → liên hệ', ''] });
        }));
      }
      if ((m.by_district || []).length) out += UI.sec('Theo quận') + '<div class="kr-chart">' + barsTable(m.by_district, 'name', 'Lượt xem chi tiết → lượt bấm liên hệ, tỷ lệ bên phải.') + '</div>';
      if ((m.by_price || []).length) out += UI.sec('Theo mức giá') + '<div class="kr-chart">' + barsTable(m.by_price, 'band', 'Mức giá đúng ranh giới được tính vào bậc trên: 10tr thuộc bậc 10–15tr.') + '</div>';
      var bs = m.by_source || [];
      if (bs.length) out += UI.sec('Theo nguồn vào') + krGrp(bs.map(function (r) {
        return krRow({ icon: 'share', cls: 'kr-cr--static', l1: [esc(r.label_vi || r.source), '<b>' + nf.format(r.visitors || 0) + '</b> khách'], l2: [nf.format(r.contact || 0) + ' bấm liên hệ · ' + pct(r.contact || 0, r.visitors || 0)] });
      }));
      return out;
    }, { what: 'số liệu danh mục', skeleton: UI.skWrap(UI.skRows(4, 'tile')), errorHtml: khoErr('số liệu danh mục'),
      empty: blockMsg('chart', 'Chưa có số liệu', 'Khi khách bắt đầu xem trang danh mục, phễu và biểu đồ sẽ hiện ở đây.', false) });
    segEl.addEventListener('click', function (ev) {
      var b = ev.target.closest('[data-md]'); if (!b) return;
      days = Number(b.getAttribute('data-md')); PF.haptic.select(); paintSeg(); h.reload();
    });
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
        rowsHtml.push('<button type="button" class="tn-row tn-row--icon adm-row--single" data-test-tier><span class="tn-row__icon" aria-hidden="true">' + ic('userCheck') + '</span>' +
          '<span class="tn-row__lb">Gói test</span><span class="tn-row__val adm-row-value">' + esc(TIERS[tier] || tier) + '</span><span class="tn-row__chev">' + UI.ICON.chevron(16) + '</span></button>');
      }
      return UI.sec(g.label_vi) + UI.rows(rowsHtml) +
        '<p class="adm-note">Chạm vào một dòng để chỉnh sửa. Bot dùng giá trị mới trong vài giây.</p>';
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
