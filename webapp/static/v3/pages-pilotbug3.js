/* TrueNest v3 PILOTBUG 06/12: viec can thu, bao loi moi gioi va quan tri. */
(function () {
  'use strict';
  var App = window.TrueNestApp, API = window.TrueNestAPI, PF = window.TrueNestPlatform;
  var UI = window.TrueNestUI, U3 = window.TrueNestUI3, PilotRows3 = window.PilotRows3, I = UI.ICON, esc = UI.esc;
  var RETRY_COPY = 'Vẫn còn lỗi? Báo lại';
  function shell(inner, admin) { return '<div class="tn-page v3-page' + (admin ? ' v3-adm adm-brokers adm-pilot' : '') + ' pb">' + inner + '</div>'; }
  function failure(e, what) { return U3.failure(e, 'Không tải được ' + what, 'Kiểm tra kết nối mạng rồi thử lại.'); }
  function p2(n) { return (n < 10 ? '0' : '') + n; }
  function dateOf(v) {
    if (!v) return null;
    var d = typeof v === 'number' ? new Date(v * 1000) : new Date(v);
    return isNaN(d.getTime()) ? null : d;
  }
  function at(v, full) {
    var d = dateOf(v); if (!d) return '';
    return (full ? p2(d.getHours()) + ':' + p2(d.getMinutes()) + ' ngày ' : '') + p2(d.getDate()) + '/' + p2(d.getMonth() + 1);
  }
  function byKey(list) { var out = {}; (list || []).forEach(function (x) { out[x.key] = x; }); return out; }

  /* ---------------------------------------------------------------- Việc cần thử */
  function trialHtml(d) {
    if (!d.on) return UI.msg('check', 'Đợt dùng thử đã kết thúc', 'Cảm ơn bạn đã thử TrueNest. Mọi tính năng vẫn dùng bình thường.',
      '<a class="tn-btn tn-btn--soft" href="' + U3.href('/') + '" data-go="/">Về trang chính</a>');
    var todo = [], done = [], total = Number(d.total) || 15;
    (d.tasks || []).forEach(function (t, i) {
      var mark = { status: t.status || 'todo', count: t.count, first_at: t.first_at };
      var row = PilotRows3.taskRow(t, mark, i, { date: at });
      (mark.status === 'done' ? done : todo).push(row);
    });
    var checked = d.checked_at ? at(d.checked_at, true).replace(' ngày ', ' ') : '';
    return '<div class="adm-brokers__tiles">' +
      PilotRows3.tile('Đã làm', 'check', (Number(d.done) || done.length) + ' <small>/ ' + total + '</small>', 'máy tự tích, cập nhật ' + checked, todo.length ? '' : 'ok') +
      PilotRows3.tile('Còn lại', 'clock', String(Math.max(0, total - (Number(d.done) || done.length))), todo.length ? 'việc chưa thử' : 'Cảm ơn bạn!') + '</div>' +
      (todo.length ? '<div class="adm-brokers__sec">Chưa làm · ' + todo.length + '</div><div class="adm-brokers__card">' + todo.join('') + '</div>' : '') +
      (done.length ? '<div class="adm-brokers__sec">Đã làm · ' + done.length + '</div><div class="adm-brokers__card">' + done.join('') + '</div>' : '') +
      '<p class="pb-foot">Bạn không cần đánh dấu: làm xong là máy tự tích. Đã làm mà chưa được tích? <a href="' + U3.href('/report/new?cat=app') + '" data-go="/report/new?cat=app">Báo lỗi ›</a></p>';
  }
  App.route('/trial', 'Việc cần thử', function (ctx) {
    ctx.el.innerHTML = shell('<h1 class="v3-h1">Việc cần thử</h1><div data-trial></div>', true);
    UI.load(ctx.el.querySelector('[data-trial]'), function () { return API.pilotMe(); }, trialHtml,
      { what: 'việc cần thử', skeleton: PilotRows3.skeleton, errorHtml: function (e) { return U3.failure(e, 'Không tải được việc cần thử', 'Kiểm tra kết nối mạng rồi thử lại.'); } });
    ctx.el.addEventListener('click', function (e) {
      var action = e.target.closest('[data-pilot-action]'); if (!action) return;
      e.preventDefault(); e.stopPropagation(); PF.haptic.tap(); PF.close();
    });
    return { buttons: function () { return {}; } };
  });

  /* ---------------------------------------------------------------- Báo lỗi phía môi giới */
  var CAT_ICON = { bot_read: 'scanText', photo: 'image', match: 'target', viewing: 'calendarClock', app: 'smartphone', silent: 'messageCircle', bridge: 'link', pay: 'wallet', other: 'help' };
  function catIcon(k) { return CAT_ICON[k] || 'help'; }
  function reportHome(d) {
    var cats = d.categories || [];
    if (!cats.length) return UI.emptyState('help', 'Báo lỗi', 'Chọn loại lỗi. Bước sau ghi chuyện xảy ra và thêm ảnh chụp nếu có.');
    return '<p class="pb-lead">Chọn loại lỗi. Bước sau ghi chuyện xảy ra và thêm ảnh chụp nếu có.</p>' +
      UI.rows(cats.map(function (c) { return U3.row({ to: '/report/new?cat=' + encodeURIComponent(c.key), icon: catIcon(c.key), label: c.name, sub: c.sub }); })) +
      UI.sec('Đã báo') + UI.rows([U3.row({ to: '/report/mine', icon: 'clock', label: 'Lỗi bạn đã báo' })]);
  }
  App.route('/report', 'Báo lỗi', function (ctx) {
    ctx.el.innerHTML = shell('<h1 class="v3-h1">Báo lỗi</h1><div data-report></div>');
    UI.load(ctx.el.querySelector('[data-report]'), function () { return API.bugMeta(); }, reportHome,
      { what: 'loại lỗi', skeleton: UI.skWrap(UI.skRows(6, 'tile')), errorHtml: function (e) { return failure(e, 'loại lỗi'); } });
    return { buttons: function () { return {}; } };
  });

  App.route('/report/new', 'Báo lỗi', function (ctx) {
    var category = (ctx.query && (ctx.query.cat || (ctx.query.get && ctx.query.get('cat')))) || 'other';
    var meta = null, text = '', photos = [], busy = false, sendError = false, profile = {};
    ctx.el.innerHTML = shell('<h1 class="v3-h1">Báo lỗi</h1><div data-form></div><input type="file" accept="image/*" multiple hidden data-files>');
    var box = ctx.el.querySelector('[data-form]'), input = ctx.el.querySelector('[data-files]');
    function chosen() { var hit = null; (meta && meta.categories || []).forEach(function (c) { if (c.key === category) hit = c; }); return hit || (meta && meta.categories || [])[0] || { key: category, name: '' }; }
    function photoHtml() {
      return photos.map(function (p, i) { return '<span class="pb-ph">' + (p.preview ? '<img src="' + esc(p.preview) + '" alt="">' : I.image(26)) +
        '<button type="button" class="pb-ph__x" data-rm-photo="' + i + '" aria-label="Xóa ảnh">' + I.close(12) + '</button></span>'; }).join('') +
        (photos.length < 3 ? '<button type="button" class="pb-ph pb-ph--add" data-add-photo>' + I.camera(22) + '<span>Thêm ảnh</span></button>' : '');
    }
    function render() {
      if (!meta) return;
      if (!(meta.categories || []).length) { box.innerHTML = UI.emptyState('help', 'Báo lỗi', 'Chọn loại lỗi. Bước sau ghi chuyện xảy ra và thêm ảnh chụp nếu có.'); App.refreshChrome(); return; }
      var c = chosen(), actions = Number(profile.recent_actions_count) || 0;
      box.innerHTML = '<div class="tn-fg"><div class="tn-fr"><div class="tn-fr__lb"><span>Loại lỗi</span></div><div class="pb-chosen"><span class="tn-row__icon">' + I[catIcon(c.key)](22) + '</span><b>' + esc(c.name) + '</b><button type="button" data-go="/report">Đổi</button></div></div>' +
        '<div class="tn-fr"><label class="tn-fr__lb" for="pb-text"><span>Chuyện gì xảy ra?</span></label><textarea id="pb-text" rows="4" maxlength="2000" placeholder="Ví dụ: gửi bài căn 2PN Hải Châu, bot đọc giá 8 triệu thành 80 triệu">' + esc(text) + '</textarea><p class="tn-fr__hint">Ghi bạn đang làm gì và chỗ nào sai.</p></div>' +
        '<div class="tn-fr"><div class="tn-fr__lb"><span>Ảnh chụp màn hình (không bắt buộc, tối đa 3)</span></div><div class="pb-photos">' + photoHtml() + '</div></div></div>' +
        '<div class="pb-auto"><h3>Gửi kèm tự động</h3><ul><li><b>Mã môi giới</b><span>' + esc(profile.broker_id || profile.id || '—') + '</span></li>' +
        '<li><b>Màn đang mở</b><span>' + esc(PF.path()) + '</span></li><li><b>Tin bot gần nhất</b><span>' + esc(profile.last_bot_msg || '—') + '</span></li>' +
        '<li><b>Thao tác gần nhất</b><span>' + actions + ' thao tác trong 30 phút qua</span></li><li><b>Phiên bản</b><span>' + esc(profile.version || '—') + '</span></li></ul></div>' +
        (sendError ? '<div class="pb-err" role="alert">' + I.alert(18) + '<span>Chưa gửi được báo lỗi vì mất kết nối. Nội dung vẫn giữ nguyên, bạn bấm Gửi lại.</span></div>' : '');
      var area = box.querySelector('#pb-text');
      area.addEventListener('input', function () { text = area.value; sendError = false; App.refreshChrome(); });
      App.refreshChrome();
    }
    function pick() { input.value = ''; input.click(); }
    input.addEventListener('change', function () {
      Array.prototype.slice.call(input.files || []).slice(0, 3 - photos.length).forEach(function (file) {
        var preview = ''; try { preview = URL.createObjectURL(file); } catch (e) {}
        photos.push({ file: file, preview: preview });
      });
      render();
    });
    box.addEventListener('click', function (e) {
      if (e.target.closest('[data-add-photo]')) { PF.haptic.tap(); pick(); return; }
      var rm = e.target.closest('[data-rm-photo]'); if (!rm) return;
      var old = photos.splice(Number(rm.getAttribute('data-rm-photo')), 1)[0];
      if (old && old.preview) try { URL.revokeObjectURL(old.preview); } catch (ignore) {}
      render();
    });
    function send() {
      if (busy || !text.trim()) return;
      busy = true; sendError = false; App.refreshChrome();
      Promise.all(photos.map(function (p) { return API.uploadPhoto(p.file).then(function (r) { return r.url; }); })).then(function (urls) {
        return API.createBug({ category: chosen().key, text: text, screen: PF.path(), photos: urls });
      }).then(function (r) {
        PF.haptic.success(); App.replace('/report/sent?id=' + encodeURIComponent(r.id));
      }, function () {
        busy = false; sendError = true; PF.haptic.error(); render();
      });
    }
    UI.load(box, function () { return Promise.all([API.bugMeta(), API.profile().catch(function () { return {}; })]); }, function (r) {
      meta = r[0]; profile = r[1] || {}; return '';
    }, { what: 'báo lỗi', skeleton: UI.skWrap(UI.skRows(4)), errorHtml: function (e) { return failure(e, 'báo lỗi'); }, onData: render });
    return { buttons: function () { return { main: { text: sendError ? 'Gửi lại' : 'Gửi báo lỗi', onClick: send, disabled: busy || !text.trim(), loading: busy } }; } };
  });

  App.route('/report/sent', 'Báo lỗi', function (ctx) {
    var id = ctx.query && (ctx.query.id || (ctx.query.get && ctx.query.get('id'))) || '';
    ctx.el.innerHTML = shell(UI.msg('check', 'Đã gửi báo lỗi #' + esc(id), 'TrueNest sẽ xem và nhắn lại qua bot khi sửa xong.',
      '<a class="tn-btn tn-btn--soft" href="' + U3.href('/report/mine') + '" data-go="/report/mine">Xem lỗi đã báo</a>'));
    return { buttons: function () { return {}; } };
  });

  function statusInfo(meta, item) { return byKey(meta.statuses)[item.status] || { name: item.status_name || item.status || '' }; }
  function mineRow(meta, r) {
    var st = statusInfo(meta, r), cat = r.category_name || r.category || '';
    return U3.row({ to: '/report/mine/' + encodeURIComponent(r.id), icon: catIcon(r.category), label: '#' + r.id + ' · ' + cat,
      sub: at(r.created_at, true) + ' · ' + (r.text || ''), pill: UI.pill(st.name, r.status === 'fixed' ? 'open' : r.status === 'doing' ? 'soon' : 'rented') });
  }
  App.route('/report/mine', 'Lỗi đã báo', function (ctx) {
    ctx.el.innerHTML = shell('<h1 class="v3-h1">Lỗi đã báo</h1><div data-mine></div>');
    UI.load(ctx.el.querySelector('[data-mine]'), function () { return Promise.all([API.bugMeta(), API.myBugs()]); }, function (r) {
      var list = r[1].items || [];
      if (!list.length) return UI.emptyState('check', 'Bạn chưa báo lỗi nào', 'Gặp lỗi thì gõ /baoloi trong chat bot, hoặc bấm Báo lỗi ở Trợ giúp.');
      return UI.rows(list.map(function (x) { return mineRow(r[0], x); }));
    }, { what: 'lỗi đã báo', skeleton: UI.skWrap(UI.skRows(5)), errorHtml: function (e) { return U3.failure(e, 'Không tải được lỗi đã báo', 'Kiểm tra kết nối mạng rồi thử lại.'); } });
    return { buttons: function () { return {}; } };
  });
  App.route('/report/mine/:id', function (x) { return x || 'Lỗi đã báo'; }, function (ctx) {
    ctx.el.innerHTML = shell('<div data-mine-one></div>');
    UI.load(ctx.el.querySelector('[data-mine-one]'), function () { return Promise.all([API.bugMeta(), API.myBug(ctx.params.id)]); }, function (r) {
      var b = r[1], st = statusInfo(r[0], b), source = b.source === 'bot' ? 'từ chat bot' : 'từ mini app';
      if (ctx.setTitle) ctx.setTitle('Báo lỗi #' + b.id);
      return '<div class="pb-body"><div class="pb-body__cat"><b>' + esc(b.category_name || b.category || '') + '</b>' + UI.pill(st.name, b.status === 'fixed' ? 'open' : 'rented') + '</div><p>' + esc(b.text || '') + '</p><small>Gửi lúc ' + esc(at(b.created_at, true)) + ' · ' + source + '</small></div>' +
        (b.admin_note ? '<div class="pb-reply"><b>TrueNest trả lời</b>' + esc(b.admin_note) + '</div>' : '') +
        '<p class="pb-foot">' + RETRY_COPY.replace('Báo lại', '<a href="' + U3.href('/report/new?cat=' + encodeURIComponent(b.category)) + '" data-go="/report/new?cat=' + esc(b.category) + '">Báo lại ›</a>') + '</p>';
    }, { what: 'lỗi đã báo', skeleton: PilotRows3.skeleton, errorHtml: function (e) { return U3.failure(e, 'Không tải được lỗi đã báo', 'Kiểm tra kết nối mạng rồi thử lại.'); } });
    return { buttons: function () { return {}; } };
  });

  /* ---------------------------------------------------------------- Quản trị báo lỗi */
  function adminError(e, what) {
    if (e && e.status === 403) return UI.msg('lock', 'Trang này chỉ dành cho quản trị', 'Tài khoản này không có quyền xem màn này.', '', 'alert');
    return failure(e, what);
  }
  function bugRow(b, withName) {
    var path = '/admin/bugs/' + encodeURIComponent(b.id);
    return '<a class="adm-pilot__log pb-bug" href="' + U3.href(path) + '" data-go="' + esc(path) + '"><span class="adm-pilot__when"><b>' + esc(at(b.created_at, true).split(' ')[0]) + '</b>#' + esc(b.id) + '</span>' +
      '<span class="adm-pilot__lt"><b>' + esc(b.category_name || b.category || '') + (withName ? ' · ' + esc(b.broker_name || '') : '') + '</b><span class="adm-pilot__said">' + esc(b.text || '') + '</span></span>' +
      '<span class="adm-brokers__pill">' + esc(b.status_name || b.status || '') + '</span></a>';
  }
  App.route('/admin/bugs', 'Báo lỗi môi giới', function (ctx) {
    var status = 'new', box;
    ctx.el.innerHTML = shell('<h1 class="v3-h1">Báo lỗi môi giới</h1><div data-bug-list></div>', true); box = ctx.el.querySelector('[data-bug-list]');
    function load() { return API.adminBugs(status === 'all' ? '' : status); }
    function view(d) {
      var counts = d.counts || {}, names = [['new', 'Mới'], ['doing', 'Đang xử lý'], ['fixed', 'Đã sửa'], ['notbug', 'Không phải lỗi'], ['all', 'Tất cả']];
      window.TrueNestPilotBugCounts = counts;
      var chips = '<div class="pb-chips">' + names.map(function (x) { return '<button type="button" class="tn-chip' + (x[0] === status ? ' is-on' : '') + '" data-bug-filter="' + x[0] + '">' + x[1] + ' · ' + (Number(counts[x[0]]) || 0) + '</button>'; }).join('') + '</div>';
      var list = d.items || [];
      return chips + (list.length ? '<div class="adm-brokers__card">' + list.map(function (b) { return bugRow(b, true); }).join('') + '</div>' : UI.emptyState('check', 'Không có báo lỗi mới', 'Môi giới gửi báo lỗi bằng /baoloi hoặc từ mini app; bot ops nhắn bạn ngay khi có.'));
    }
    var handle = UI.load(box, load, view, { what: 'báo lỗi', skeleton: PilotRows3.skeleton, errorHtml: function (e) { return adminError(e, 'báo lỗi'); } });
    box.addEventListener('click', function (e) { var b = e.target.closest('[data-bug-filter]'); if (!b) return; status = b.getAttribute('data-bug-filter'); PF.haptic.select(); handle.reload(); });
    return { buttons: function () { return {}; } };
  });
  App.route('/admin/bugs/:id', function (x) { return x || 'Báo lỗi môi giới'; }, function (ctx) {
    var data = null, status = '', note = '', busy = false, box;
    ctx.el.innerHTML = shell('<div data-bug-one></div>', true); box = ctx.el.querySelector('[data-bug-one]');
    function render() {
      if (!data) return;
      var auto = data.last_bot_msg || {}, acts = data.recent_actions || [], photos = Array.isArray(data.photos) ? data.photos : [];
      box.innerHTML = '<a class="pb-head" href="' + U3.href('/admin/pilot/' + encodeURIComponent(data.broker_id)) + '" data-go="/admin/pilot/' + esc(data.broker_id) + '">' + UI.avatar(data.broker_name || 'MG', 48) + '<span><b>' + esc(data.broker_name || 'Môi giới') + '</b><span>Mã ' + esc(data.broker_id) + ' · gửi ' + esc(at(data.created_at, true)) + ' · Xem môi giới ›</span></span></a>' +
        '<div class="pb-body"><div class="pb-body__cat"><b>' + esc(data.category_name || data.category || '') + '</b>' + UI.pill(data.status_name || data.status || '', status === 'fixed' ? 'open' : 'rented') + '</div><p>' + esc(data.text || '') + '</p>' +
        (photos.length ? '<div class="pb-photos">' + photos.slice(0, 3).map(function (p) { var u = typeof p === 'string' ? p : p.url; return '<span class="pb-ph"><img src="' + esc(u || '') + '" alt=""></span>'; }).join('') + '</div>' : '') + '</div>' +
        '<div class="pb-auto"><h3>Máy tự kèm</h3><ul><li><b>Màn đang mở</b><span>' + esc(data.screen || '—') + '</span></li><li><b>Tin bot gần nhất</b><span>' + esc(auto.text || '—') + '</span></li><li><b>Phiên bản</b><span>' + esc(data.version || '—') + '</span></li></ul></div>' +
        '<div class="pb-auto pb-acts"><h3>Thao tác gần nhất</h3><ul>' + acts.slice(0, 5).map(function (a) { return '<li><b>' + esc(at(a.at, true).split(' ')[0]) + '</b><span>' + esc(a.what || '') + '</span></li>'; }).join('') + '</ul></div>' +
        UI.sec('Trạng thái') + '<div class="pb-status">' + [['new', 'Mới'], ['doing', 'Đang xử lý'], ['fixed', 'Đã sửa'], ['notbug', 'Không phải lỗi']].map(function (s) { return '<button type="button" class="' + (s[0] === status ? 'is-on' : '') + '" data-status="' + s[0] + '" aria-pressed="' + (s[0] === status) + '">' + s[1] + '</button>'; }).join('') + '</div>' +
        '<div class="tn-fg pb-note"><div class="tn-fr"><label class="tn-fr__lb" for="pb-admin-note"><span>Ghi chú gửi môi giới (không bắt buộc)</span></label><textarea id="pb-admin-note" rows="2" maxlength="2000">' + esc(note) + '</textarea></div></div>' +
        '<p class="pb-hint">Lưu «Đã sửa» hoặc «Không phải lỗi» thì bot nhắn môi giới, kèm ghi chú nếu có.</p>';
      var ta = box.querySelector('#pb-admin-note'); ta.addEventListener('input', function () { note = ta.value; });
      App.refreshChrome();
    }
    function save() {
      if (!data || busy) return; busy = true; App.refreshChrome();
      API.updateAdminBug(ctx.params.id, { status: status, note: note }).then(function (r) {
        busy = false; data = Object.assign({}, data, r || {}, { status: status, admin_note: note }); PF.haptic.success(); render();
      }, function (e) { busy = false; PF.haptic.error(); UI.toast(UI.errorText(e)); App.refreshChrome(); });
    }
    UI.load(box, function () { return API.adminBug(ctx.params.id); }, function (d) { data = d; status = d.status; note = d.admin_note || ''; return ''; },
      { what: 'báo lỗi', skeleton: PilotRows3.skeleton, errorHtml: function (e) { return adminError(e, 'báo lỗi'); }, onData: render });
    box.addEventListener('click', function (e) { var b = e.target.closest('[data-status]'); if (!b) return; status = b.getAttribute('data-status'); PF.haptic.select(); render(); });
    return { buttons: function () { return { main: { text: 'Lưu trạng thái', onClick: save, disabled: busy, loading: busy } }; } };
  });
})();
