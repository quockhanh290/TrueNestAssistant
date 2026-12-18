/* TrueNest v3 SECSCREEN 15/12: Cai dat > Thu ky (/settings/secretary, startapp "secretary").
 * Mau da duyet: ui/mock-secretary-settings-2026-12-15 (cau chu lay nguyen van tu content.js).
 * Luu ngay khi cham (cong tac, chon cach bao), hai bang chon (so phut, khung gio) va bang soan cau chao co nut Luu; khong co nut day.
 * Du lieu: GET/PUT /api/secretary/auto (TrueNestAPI.secretaryAuto / setSecretaryAuto). Du bon trang thai: tai, rong, loi mang, 401;
 * ba trang thai ket noi: da kich hoat / chua kich hoat / goi Mien phi bi khoa.  Khong goi mang truc tiep, khong doc doi tuong nen tang. */
(function () {
  'use strict';
  var UI = window.TrueNestUI, T = UI.T || function (x) { return x; }, TN = UI.TN || function (s, n, o) { return T(s, Object.assign({ n: n }, o || {})); }, API = window.TrueNestAPI, App = window.TrueNestApp, PF = window.TrueNestPlatform, U3 = window.TrueNestUI3, I = UI.ICON, esc = UI.esc;
  if (!App || !U3) return;
  var CHIPS = [1, 3, 5, 10, 15, 30, 60, 120];
  var NOTIFY = {
    each: ['Báo ngay từng lần', 'Anh/chị nhận một thông báo mỗi khi thư ký không trả lời được khách.'],
    digest: ['Tóm tắt cuối ngày', 'Một thông báo tổng hợp các khách chưa được trả lời trong ngày.'],
    errors: ['Chỉ báo lỗi', 'Chỉ thông báo khi thư ký gặp sự cố, không báo riêng từng khách.'],
    off: ['Tắt', 'Không báo gì.']
  };
  function sw(on, name, key) {
    return '<button type="button" class="switch" role="switch" aria-label="' + esc(name) + '" aria-checked="' + (on ? 'true' : 'false') + '" data-sw="' + key + '"><i></i></button>';
  }
  function opt(on, code, name, sub) {
    return '<button type="button" class="v3-opt" role="radio" aria-checked="' + on + '" data-notify="' + esc(code) + '"><span class="v3-opt__t"><b>' + esc(name) + '</b><span>' + esc(sub) + '</span></span><span class="v3-radio" aria-hidden="true"></span></button>';
  }
  function hoursLabel(h) { return h && h.start && h.end ? h.start + ' – ' + h.end : T('Chưa cài'); }
  function defaultGreet(d) {
    var en = !!(UI.lang && UI.lang() === 'en'), t = (d.greet_default || {})[en ? 'en' : 'vi'] || '';
    return t.replace(/\{pronoun\}/g, 'anh/chị').replace(/\{name\}/g, '');
  }
  function statusHtml(d) {
    var locked = !!d.tier_locked, on = !!d.connected;
    var pill = locked ? UI.pill(T('Cần gói Premium'), 'soon', 'lock') : on ? UI.pill(T('Đã kích hoạt'), 'open') : UI.pill(T('Chưa kích hoạt'), 'soon');
    var sub = locked ? T('Gói Miễn phí chưa dùng được chế độ thư ký.') : on ? T('Thư ký đang nhận tin nhắn riêng của khách giúp bạn.') : T('Thư ký chưa nhận được tin nhắn của khách.');
    var h = UI.sec(T('Kết nối')) + UI.rows([U3.row({ icon: 'user', label: T('Chế độ thư ký'), sub: sub, pill: pill })]);
    if (on && !locked) h += '<p class="v3-note">' + I.building(16) + '<span>' + esc(T('Thư ký dựa vào danh mục cho thuê để gửi căn. Hãy giữ thông tin các căn chính xác và đầy đủ.')) + '</span></p>';
    if (!on && !locked) {
      h += '<div class="tn-card v3-card sc-steps">' +
        '<div>' + UI.numTile(1, 'blue') + '<span>' + esc(T('Mở Hồ sơ › Sửa › Automation › Chatbot.')) + '</span></div>' +
        '<div>' + UI.numTile(2, 'blue') + '<span>' + esc(T('Dán tên bot TrueNest và cho phép bot trả lời tin nhắn.')) + '</span></div>' +
        '<div>' + UI.numTile(3, 'blue') + '<span>' + esc(T('Quay lại đây, trạng thái tự chuyển sang Đã kích hoạt.')) + '</span></div></div>' +
        '<p class="v3-note">' + I.help(16) + '<span>' + esc(T('Anh/chị có thể chỉnh các mục bên dưới trước. Cài đặt sẽ có hiệu lực sau khi kích hoạt chế độ thư ký.')) + '</span></p>' +
        '<div class="sc-acts"><button type="button" class="tn-btn" data-tg-settings>' + esc(T('Mở cài đặt Telegram')) + '</button>' +
        '<button type="button" class="tn-btn tn-btn--soft" data-copy-bot>' + esc(T('Chép tên bot')) + '</button></div>';
    }
    return h;
  }
  function upgradeHtml() {
    return '<div class="tn-card v3-card v3-brg"><div class="v3-brg__h">' + UI.tile('lock', 'orange', 36, 20) + '<b class="v3-brg__n">Premium</b></div>' +
      '<p class="v3-brg__p">' + esc(T('Thư ký hỗ trợ trả lời khách và hỏi nhu cầu thuê khi anh/chị chưa kịp xem tin nhắn. Tính năng dành cho gói Premium.')) + '</p>' +
      U3.fix('<div class="v3-brg__acts"><a class="tn-btn" href="" data-go="/profile/upgrade">' + esc(T('Nâng cấp Premium')) + '</a></div>') + '</div>';
  }
  function groupsHtml(d) {
    var sc = d.scope || {}, wait = T('{n} phút', { n: d.wait_minutes });
    var h = UI.sec(T('Tự hỏi khách')) + UI.rows([
      U3.row({ icon: 'bell', label: T('Tự hỏi khách'), sub: T('Khi khách nhắn mà anh/chị chưa trả lời, thư ký sẽ hỏi giúp.'), pill: sw(d.enabled, T('Tự hỏi khách'), 'enabled') }),
      U3.row({ icon: 'clock', label: T('Chờ trước khi hỏi'), val: wait, btn: 'data-wait' }),
      U3.row({ icon: 'calendarClock', label: T('Khung giờ hỏi ngay'), val: hoursLabel(d.hours), btn: 'data-hours' })
    ]) + '<p class="v3-note">' + I.clock(16) + '<span>' + esc(d.hours ? T('Trong khung giờ này thư ký hỏi khách ngay. Ngoài khung giờ, thư ký chờ {n} phút rồi mới hỏi.', { n: d.wait_minutes }) :
      T('Chưa cài khung giờ: thư ký luôn chờ {n} phút rồi mới hỏi.', { n: d.wait_minutes })) + '</span></p>';
    var auto = [
      U3.row({ icon: 'search', label: T('Hỏi nhu cầu'), sub: T('Ngân sách, số phòng, khu vực, ngày vào ở.'), pill: sw(sc.ask, T('Hỏi nhu cầu'), 'scope.ask') }),
      U3.row({ icon: 'doc', label: T('Câu chào tự soạn'), sub: T('Thư ký chào khách trước khi hỏi.'), pill: sw(sc.greet, T('Câu chào tự soạn'), 'scope.greet') }),
      U3.row({ icon: 'pencil', label: T('Câu chào'), val: d.greet_text ? T('Tự soạn') : T('Mặc định'), btn: 'data-greet' }),
      U3.row({ icon: 'send', label: T('Tự gửi căn hợp'), sub: T('Sau khi khách xác nhận nhu cầu, thư ký gửi tối đa 5 căn phù hợp nhất của anh/chị. Chỉ gửi những căn đã được xác nhận còn trống trong 7 ngày qua.'), pill: sw(sc.match, T('Tự gửi căn hợp'), 'scope.match') })
    ];
    if (sc.match && d.fresh_ui) auto.push(U3.row({ to: '/listings/fresh', icon: 'building', label: T('Xác nhận căn còn trống'),
      val: d.stale_count > 0 ? TN('{n} căn cần xác nhận', d.stale_count) : T('Không có căn cần xác nhận') }));
    h += UI.sec(T('Thư ký làm gì')) + UI.rows(auto) +
      '<p class="v3-note">' + I.help(16) + '<span>' + esc(T('Thư ký chỉ trả lời khách hỏi thuê nhà. Các tin nhắn khác do anh/chị tự trả lời. AI đọc tin nhắn của khách để nhận diện nhu cầu thuê nhà.')) + '</span></p>';
    var modes = (d.notify_modes || []).filter(function (m) { return NOTIFY[m]; });
    h += UI.sec(T('Khi thư ký không trả lời được')) + '<div class="tn-rows v3-grp" role="radiogroup" aria-label="' + esc(T('Khi thư ký không trả lời được')) + '">' +
      modes.map(function (m) { return opt(m === d.notify_silent, m, T(NOTIFY[m][0]), T(NOTIFY[m][1])); }).join('') + '</div>';
    return d.tier_locked ? '<div class="sc-dim" aria-disabled="true">' + h + '</div>' : h;
  }
  function pageHtml(d) { return (d.tier_locked ? upgradeHtml() : '') + statusHtml(d) + groupsHtml(d); }

  App.route('/settings/secretary', T('Thư ký'), function (ctx) {
    ctx.el.innerHTML = U3.page(T('Thư ký'), '<div data-body></div>');
    var body = ctx.el.querySelector('[data-body]'), S = null, busy = false;
    function paint() {
      var y = window.pageYOffset || 0;
      body.innerHTML = pageHtml(S); fixTitle(); window.scrollTo(0, y);
    }
    function fixTitle() {
      var h1 = ctx.el.querySelector('h1.v3-h1'); if (!h1) return;
      var old = h1.querySelector('.sc-prem'); if (old) old.remove();
      if (S && S.tier_locked) h1.insertAdjacentHTML('beforeend', ' <span class="sc-prem">' + UI.pill('Premium', 'soon', 'lock') + '</span>');
    }
    UI.load(body, function () { return API.secretaryAuto(); }, function (d) { return d && typeof d === 'object' && d.wait_minutes != null ? pageHtml(d) : ''; }, {
      what: T('cài đặt thư ký'), skeleton: UI.skWrap(UI.skRows(1, 'tile') + '<div class="v3-gap">' + UI.skRows(3, 'tile') + '</div>'),
      errorHtml: function (e) { return U3.failure(e, T('Không tải được cài đặt thư ký'), T('Kiểm tra mạng rồi thử lại.')); },
      empty: UI.emptyState('alert', T('Chưa có cài đặt thư ký'), T('Chưa nhận được thông tin cài đặt từ hệ thống.')),
      onData: function (d) { S = d && d.wait_minutes != null ? d : null; fixTitle(); }
    });
    /* Gui mot phan thay doi; ok -> thay S bang tra loi cua may chu va ve lai; loi -> bao loi, tra lai nhu cu (restore). */
    function save(patch, restore) {
      return API.setSecretaryAuto(patch).then(function (r) { if (r && r.wait_minutes != null) S = r; PF.haptic.success(); paint(); return true; }, function (er) {
        PF.haptic.error(); UI.toast(UI.errorText(er)); if (restore) restore(); return false;
      });
    }
    function patchOf(key, on) { return key === 'enabled' ? { enabled: on } : { scope: (function (o) { o[key.split('.')[1]] = on; return o; })({}) }; }
    body.addEventListener('click', function (e) {
      if (!S) return;
      var t = e.target, el;
      if ((el = t.closest('.switch[data-sw]'))) {
        if (busy) return; busy = true; PF.haptic.select();
        var key = el.getAttribute('data-sw'), was = el.getAttribute('aria-checked') === 'true';
        el.setAttribute('aria-checked', String(!was));
        save(patchOf(key, !was), function () { el.setAttribute('aria-checked', String(was)); }).then(function () { busy = false; });
        return;
      }
      if ((el = t.closest('[data-notify]'))) {
        var mode = el.getAttribute('data-notify'); if (busy || mode === S.notify_silent) return;
        busy = true; PF.haptic.select(); var before = S.notify_silent;
        S.notify_silent = mode; paint();
        save({ notify_silent: mode }, function () { S.notify_silent = before; paint(); }).then(function () { busy = false; });
        return;
      }
      if (t.closest('[data-wait]')) { PF.haptic.tap(); waitSheet(); return; }
      if (t.closest('[data-hours]')) { PF.haptic.tap(); hoursSheet(); return; }
      if (t.closest('[data-greet]')) { PF.haptic.tap(); greetSheet(); return; }
      if (t.closest('[data-tg-settings]')) {
        PF.haptic.tap();
        if (!PF.openTelegramSettings()) UI.toast(T('Mở Telegram › Cài đặt › Sửa hồ sơ rồi làm theo 3 bước ở trên.'));
        return;
      }
      if (t.closest('[data-copy-bot]')) {
        PF.haptic.tap();
        var bot = PF.botUsername ? PF.botUsername() : '';
        if (!bot) { UI.toast(T('Chưa có tên bot để sao chép.')); return; }
        PF.copyText('@' + bot).then(function (ok) { if (ok) { PF.haptic.success(); UI.toast(T('Đã sao chép tên bot.')); } else { PF.haptic.error(); UI.toast(T('Không chép được, bạn chép tay giúp nhé.')); } });
      }
    });
    function saveBtn() { return '<div class="sc-save"><button type="button" class="v3-bbtn v3-bbtn--main" data-save>' + esc(T('Lưu')) + '</button></div>'; }
    function waitSheet() {
      var min = S.wait_min || 1, max = S.wait_max || 120, n = S.wait_minutes;
      UI.sheet(T('Thời gian chờ trước khi hỏi'), function (box, sh) {
        function draw() {
          box.innerHTML = '<div class="sc-chips">' + CHIPS.filter(function (c) { return c >= min && c <= max; }).map(function (c) {
            return '<button type="button" data-chip="' + c + '" aria-pressed="' + (c === n) + '">' + c + '</button>';
          }).join('') + '</div><div class="sc-step"><button type="button" data-dec aria-label="' + esc(T('Giảm')) + '"' + (n <= min ? ' disabled' : '') + '>−</button>' +
            '<b>' + n + '<small>' + esc(T('phút')) + '</small></b><button type="button" data-inc aria-label="' + esc(T('Tăng')) + '"' + (n >= max ? ' disabled' : '') + '>+</button></div>' +
            '<p class="sc-hint">' + esc(T('Chọn từ {min} đến {max} phút. Sau khi khách nhắn, thư ký sẽ hỏi khách nếu hết thời gian chờ mà anh/chị vẫn chưa trả lời.', { min: min, max: max })) + '</p>' + saveBtn();
        }
        draw();
        box.addEventListener('click', function (ev) {
          var c = ev.target.closest('[data-chip]'), b;
          if (c) { n = Number(c.getAttribute('data-chip')); PF.haptic.select(); draw(); return; }
          if (ev.target.closest('[data-dec]')) { n = Math.max(min, n - 1); PF.haptic.select(); draw(); return; }
          if (ev.target.closest('[data-inc]')) { n = Math.min(max, n + 1); PF.haptic.select(); draw(); return; }
          if ((b = ev.target.closest('[data-save]'))) {
            b.disabled = true; PF.haptic.tap();
            if (n === S.wait_minutes) { sh.close(); return; }
            save({ wait_minutes: n }).then(function (ok) { if (ok) sh.close(); else b.disabled = false; });
          }
        });
      });
    }
    function hoursSheet() {
      var cur = S.hours || { start: '08:00', end: '21:00' };
      UI.sheet(T('Khung giờ hỏi ngay'), function (box, sh) {
        box.innerHTML = '<div class="sc-time"><label>' + esc(T('Từ')) + '<input type="time" data-from value="' + esc(cur.start) + '"></label><label>' + esc(T('Đến')) + '<input type="time" data-to value="' + esc(cur.end) + '"></label></div>' +
          '<p class="sc-hint">' + esc(T('Trong khung giờ này, thư ký hỏi khách ngay. Ngoài khung giờ, thư ký chờ theo số phút đã chọn.')) + '</p>' +
          '<p class="sc-hint"><button type="button" class="sc-link" data-clear>' + esc(T('Bỏ khung giờ')) + '</button> ' + esc(T('(thư ký luôn chờ theo số phút đã chọn)')) + '</p>' + saveBtn();
        U3.nativeDateTime(box);
        box.addEventListener('click', function (ev) {
          var b;
          if ((b = ev.target.closest('[data-clear]'))) { PF.haptic.tap(); save({ hours: null }).then(function (ok) { if (ok) sh.close(); }); return; }
          if ((b = ev.target.closest('[data-save]'))) {
            var from = box.querySelector('[data-from]').value, to = box.querySelector('[data-to]').value;
            PF.haptic.tap();
            if (!/^\d\d:\d\d$/.test(from) || !/^\d\d:\d\d$/.test(to) || from === to) { UI.toast(T('Chọn giờ bắt đầu và giờ kết thúc khác nhau.')); return; }
            b.disabled = true;
            save({ hours: { start: from, end: to } }).then(function (ok) { if (ok) sh.close(); else b.disabled = false; });
          }
        });
      });
    }
    function greetSheet() {
      var max = S.greet_max || 300, def = defaultGreet(S);
      UI.sheet(T('Câu chào'), function (box, sh) {
        box.innerHTML = '<div class="field"><label for="sc-greet">' + esc(T('Câu thư ký chào khách')) + '</label><textarea id="sc-greet" rows="4" maxlength="' + max + '"></textarea>' +
          '<span class="sc-hint sc-count" data-count></span></div>' +
          '<p class="sc-hint">' + esc(T('{token} sẽ được thay tự động bằng tên của anh/chị. Tối đa {n} ký tự.', { token: '{tên MG}', n: max })) + '</p>' +
          '<div class="sc-acts" style="margin:0 0 12px"><button type="button" class="tn-btn tn-btn--soft" data-default>' + esc(T('Dùng câu mặc định')) + '</button></div>' + saveBtn();
        var ta = box.querySelector('textarea'), cnt = box.querySelector('[data-count]');
        ta.value = S.greet_text || def;
        function count() { cnt.textContent = ta.value.length + '/' + max; }
        count(); ta.addEventListener('input', count);
        box.addEventListener('click', function (ev) {
          var b;
          if (ev.target.closest('[data-default]')) { PF.haptic.select(); ta.value = def; count(); return; }
          if ((b = ev.target.closest('[data-save]'))) {
            var text = ta.value.trim(); PF.haptic.tap(); b.disabled = true;
            save({ greet_text: text === def ? '' : text }).then(function (ok) { if (ok) sh.close(); else b.disabled = false; });
          }
        });
      });
    }
    return { buttons: function () { return {}; } };
  });
})();
