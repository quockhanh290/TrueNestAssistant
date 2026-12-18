/* TrueNest v3 HOTRO 07/12: yêu cầu hỗ trợ của môi giới (/support, /support/new, /support/sent, /support/:id) và quản trị
 * (/admin/support, /admin/support/:id). Câu chữ = review-06-12/hotro-dac-ta.md mục 5 (Khanh duyệt nguyên văn 07/12);
 * bố cục theo ui/mock-hotro-2026-12-07. Các màn Báo lỗi cũ (/report*, /admin/bugs*) chuyển về đây. */
(function () {
  'use strict';
  var App = window.TrueNestApp, API = window.TrueNestAPI, PF = window.TrueNestPlatform;
  var UI = window.TrueNestUI, U3 = window.TrueNestUI3, PilotRows3 = window.PilotRows3, I = UI.ICON, esc = UI.esc;
  /* BROKER-EN lượt 2 (Khanh duyệt 09/12): chữ giao diện qua T(); chữ do máy chủ gửi (tên mục, trạng thái) dịch lúc vẽ, khoá EN = chữ Việt nguyên văn. */
  var T = UI.T || function (s, o) { return o ? String(s).replace(/\{(\w+)\}/g, function (m, k) { return k in o ? String(o[k]) : m; }) : String(s); };
  var CAT_ICON = { dang_can: 'scanText', khach: 'target', lich: 'calendarClock', gui_can: 'send', lien_mg: 'users', goi: 'wallet',
    khoa: 'lock', bot: 'messageCircle', cau: 'link', app: 'smartphone', khac: 'help' };
  var PILL = { new: 'urgent', doing: 'soon', replied: 'open', closed: 'rented', fixed: 'open', notbug: 'rented' };
  function icon(k) { return I[CAT_ICON[k]] ? CAT_ICON[k] : 'help'; }
  function pill(t) { return UI.pill(T(t.status_name || t.status_key || ''), PILL[t.status_key] || 'rented'); }
  function xh() { return UI.addressText('x __ADDRESS__').slice(2); }
  function Xh() { var a = xh(); return a.charAt(0).toUpperCase() + a.slice(1); }
  function shell(inner, admin) { return '<div class="tn-page v3-page' + (admin ? ' v3-adm adm-brokers adm-pilot' : '') + ' pb">' + inner + '</div>'; }
  function none() { return { buttons: function () { return {}; } }; }
  function qv(ctx, k) { var q = ctx.query || {}; return q[k] || (q.get && q.get(k)) || ''; }
  function p2(n) { return (n < 10 ? '0' : '') + n; }
  function when(ts, withDate) {
    var d = new Date(Number(ts) * 1000); if (isNaN(d.getTime())) return '';
    var now = new Date(), same = d.toDateString() === now.toDateString();
    var hm = p2(d.getHours()) + ':' + p2(d.getMinutes()), dm = p2(d.getDate()) + '/' + p2(d.getMonth() + 1);
    return withDate ? hm + ' ' + dm : (same ? hm : dm);
  }
  function failure(e) { return U3.failure(e, T('Không tải được yêu cầu hỗ trợ'), T('Kiểm tra kết nối mạng rồi thử lại.')); }
  function skel(n) { return PilotRows3 && PilotRows3.skeleton && n === 3 ? PilotRows3.skeleton : UI.skWrap(UI.skRows(n || 5)); }
  function photosHtml(list, small) {
    list = Array.isArray(list) ? list : [];
    if (!list.length) return '';
    return '<div class="pb-photos">' + list.slice(0, 3).map(function (u) {
      var url = typeof u === 'string' ? u : (u && u.url) || '';
      return '<span class="pb-ph' + (small ? ' pb-ph--s' : '') + '">' + (url && url.indexOf('tg:') !== 0 ? '<img src="' + esc(url) + '" alt="">' : I.image(22)) + '</span>';
    }).join('') + '</div>';
  }
  function source(t) { return T(t.source === 'bot' ? 'từ cuộc trò chuyện với bot' : 'từ app'); }
  var NEW_BTN = '<div class="pb-new-btn"><a class="tn-btn tn-btn--soft" href="' + U3.href('/support/new') + '" data-go="/support/new">' + esc(T('Tạo yêu cầu mới')) + '</a></div>';

  /* ---------------------------------------------------------------- /support: danh sách (A3, A4, A6, A7) */
  function mineRow(t) {
    return U3.row({ to: '/support/' + encodeURIComponent(t.id), icon: icon(t.category), label: '#' + t.id + ' · ' + T(t.category_name || ''),
      sub: when(t.updated_at || t.created_at) + ' · ' + (t.text || ''), pill: pill(t) });
  }
  App.route('/support', T('Yêu cầu hỗ trợ'), function (ctx) {
    ctx.el.innerHTML = shell('<h1 class="v3-h1">' + esc(T('Yêu cầu hỗ trợ của tôi')) + '</h1><div data-support-list></div>');
    UI.load(ctx.el.querySelector('[data-support-list]'), function () {
      return Promise.all([API.mySupport(), API.profile().catch(function () { return {}; })]);
    }, function (r) {
      var d = r[0]; if (r[1] && r[1].address) UI.setAddress(r[1].address);
      var list = d.items || [];
      if (!list.length) return UI.emptyState('check', UI.addressText('__ADDRESS__ chưa gửi yêu cầu nào'), T('Cần hỏi hay gặp lỗi thì bấm Tạo yêu cầu mới, hoặc gõ /hotro trong chat bot.'), NEW_BTN);
      return NEW_BTN + UI.rows(list.map(mineRow));
    }, { what: T('yêu cầu hỗ trợ'), skeleton: skel(6), errorHtml: failure });
    return none();
  });

  /* ---------------------------------------------------------------- /support/new: chọn mục (A8) + form (A9-A14) */
  App.route('/support/new', T('Tạo yêu cầu hỗ trợ'), function (ctx) {
    var category = qv(ctx, 'cat'), meta = null, profile = {}, text = '', photos = [], busy = false, error = '', key = API.newKey();
    ctx.el.innerHTML = shell('<h1 class="v3-h1">' + esc(T('Tạo yêu cầu hỗ trợ')) + '</h1><div data-support-form></div><input type="file" accept="image/*" multiple hidden data-files>');
    var box = ctx.el.querySelector('[data-support-form]'), input = ctx.el.querySelector('[data-files]');
    function limitText(n) { return UI.addressText('Hôm nay __ADDRESS__ đã gửi đủ {n} yêu cầu. Mai __ADDRESS__ gửi thêm được.').replace('{n}', n); }
    function lostText() { return UI.addressText('Chưa gửi được yêu cầu vì mất kết nối. Nội dung vẫn giữ nguyên, __ADDRESS__ bấm Gửi lại.'); }
    function cats() { return (meta && meta.categories) || []; }
    function chosen() { var hit = null; cats().forEach(function (c) { if (c.key === category) hit = c; }); return hit; }
    function capped() { return meta && meta.today && Number(meta.today.sent) >= Number(meta.today.limit); }
    function photoHtml() {
      return photos.map(function (p, i) { return '<span class="pb-ph">' + (p.preview ? '<img src="' + esc(p.preview) + '" alt="">' : I.image(26)) +
        '<button type="button" class="pb-ph__x" data-rm-photo="' + i + '" aria-label="' + esc(T('Xóa ảnh')) + '">' + I.close(12) + '</button></span>'; }).join('') +
        (photos.length < 3 ? '<button type="button" class="pb-ph pb-ph--add" data-add-photo>' + I.camera(22) + '<span>' + esc(T('Thêm ảnh')) + '</span></button>' : '');
    }
    function render() {
      if (!meta) return;
      if (meta.banned) category = 'khoa';
      var c = chosen();
      if (!c) {
        box.innerHTML = '<p class="pb-lead">' + esc(UI.addressText('__ADDRESS__ cần hỗ trợ về việc gì?')) + '</p>' + UI.rows(cats().map(function (x) {
          return U3.row({ to: '/support/new?cat=' + encodeURIComponent(x.key), icon: icon(x.key), label: T(x.name), sub: T(x.sub) }); }));
        App.refreshChrome(); return;
      }
      var limitMsg = capped() ? limitText(meta.today.limit) : '';
      var msg = error || limitMsg;
      box.innerHTML = '<div class="tn-fg"><div class="tn-fr"><button type="button" class="pb-chosen pb-task"' + (meta.banned ? ' disabled' : ' data-change-cat') + '><span class="tn-row__icon">' + I[icon(c.key)](22) + '</span><b>' + esc(T(c.name)) + '</b>' + (meta.banned ? '' : '<span class="pb-chev">' + I.chevron(16) + '</span>') + '</button></div>' +
        '<div class="tn-fr"><label class="tn-fr__lb" for="hs-text"><span>' + esc(T('Nội dung')) + '</span></label><textarea id="hs-text" rows="4" maxlength="2000" placeholder="' + esc(T('Ví dụ: gửi tin cho thuê căn 2 phòng ngủ ở Hải Châu, bot đọc nhầm giá 8 triệu thành 80 triệu')) + '">' + esc(text) + '</textarea>' +
        '<p class="tn-fr__hint">' + esc(UI.addressText('Mô tả thao tác __ADDRESS__ đang thực hiện và nội dung cần TrueNest hỗ trợ.')) + '</p></div>' +
        '<div class="tn-fr"><div class="tn-fr__lb"><span>' + esc(T('Ảnh chụp màn hình (tối đa 3)')) + '</span></div><div class="pb-photos">' + photoHtml() + '</div></div></div>' +
        '<div class="pb-auto"><h3>' + esc(T('Gửi kèm tự động')) + '</h3><ul><li><b>' + esc(T('Mã môi giới')) + '</b><span>' + esc(meta.broker_id || '—') + '</span></li>' +
        '<li><b>' + esc(T('Màn đang mở')) + '</b><span>' + esc(PF.path()) + '</span></li><li><b>' + esc(T('Tin bot gần nhất')) + '</b><span>—</span></li>' +
        '<li><b>' + esc(T('Phiên bản')) + '</b><span>' + esc(meta.version || '—') + '</span></li></ul></div>' +
        (msg ? '<div class="pb-err" role="alert">' + I.alert(18) + '<span>' + esc(msg) + '</span></div>' : '');
      var area = box.querySelector('#hs-text');
      area.addEventListener('input', function () { text = area.value; if (error && error.indexOf('Hôm nay') !== 0) { /* giữ câu lỗi tới lần gửi sau */ } App.refreshChrome(); });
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
      if (e.target.closest('[data-change-cat]')) { PF.haptic.select(); category = ''; render(); return; }
      if (e.target.closest('[data-add-photo]')) { PF.haptic.tap(); pick(); return; }
      var rm = e.target.closest('[data-rm-photo]'); if (!rm) return;
      var old = photos.splice(Number(rm.getAttribute('data-rm-photo')), 1)[0];
      if (old && old.preview) try { URL.revokeObjectURL(old.preview); } catch (ignore) {}
      render();
    });
    function send() {
      if (busy || text.trim().length < 5 || capped()) return;
      busy = true; error = ''; App.refreshChrome();
      Promise.all(photos.map(function (p) { return p.url ? p.url : API.uploadSupportPhoto(p.file).then(function (r) { p.url = r.url; return r.url; }); })).then(function (urls) {
        return API.createSupport({ category: chosen().key, text: text, screen: PF.path(), photos: urls }, key);
      }).then(function (r) {
        PF.haptic.success(); App.replace('/support/sent?id=' + encodeURIComponent(r.id));
      }, function (e) {
        busy = false; PF.haptic.error();
        if (e && (e.code === 'daily_limit' || e.status === 429)) {
          var n = (e.data && e.data.n) || (meta.today && meta.today.limit) || '';
          meta.today = { sent: n, limit: n };
          error = limitText(n);
        } else if (e && e.status === 400 && e.message) {
          error = e.message;
        } else {
          error = lostText();
        }
        render();
      });
    }
    UI.load(box, function () { return Promise.all([API.supportMeta(), API.profile().catch(function () { return {}; })]); }, function (r) {
      meta = r[0]; profile = r[1] || {}; if (profile.address) UI.setAddress(profile.address); return '';
    }, { what: T('yêu cầu hỗ trợ'), skeleton: skel(4), errorHtml: failure, onData: render });
    return { buttons: function () {
      if (!meta || !chosen()) return {};
      var retry = !!error && error === lostText();
      return { main: { text: retry ? T('Gửi lại') : T('Gửi yêu cầu'), onClick: send, disabled: busy || text.trim().length < 5 || capped(), loading: busy } };
    } };
  });

  /* ---------------------------------------------------------------- /support/sent (A15) */
  App.route('/support/sent', T('Yêu cầu hỗ trợ'), function (ctx) {
    var id = qv(ctx, 'id');
    ctx.el.innerHTML = shell(UI.msg('check', T('Đã gửi yêu cầu #{n}', { n: id }), T('TrueNest sẽ trả lời qua bot và tại đây.'),
      '<a class="tn-btn tn-btn--soft" href="' + U3.href('/support/' + encodeURIComponent(id)) + '" data-go="/support/' + esc(id) + '">' + esc(T('Xem yêu cầu')) + '</a>'));
    return none();
  });

  /* ---------------------------------------------------------------- hội thoại (A16, quản trị dùng chung) */
  function threadHtml(t, brokerLabel) {
    return (t.thread || []).map(function (e) {
      if (e.kind === 'reply') return '<div class="pb-reply"><b>' + esc(T('TrueNest trả lời')) + '</b><span>' + esc(e.text || '') + '</span><small>' + esc(when(e.at, true)) + '</small></div>';
      return '<div class="pb-body"><div class="pb-body__cat"><b>' + esc(brokerLabel) + '</b><small>' + esc(when(e.at, true)) + '</small></div><p>' + esc(e.text || '') + '</p>' + photosHtml(e.photos, true) + '</div>';
    }).join('');
  }
  function headHtml(t, extra) {
    return '<div class="pb-body" style="margin-top:0"><div class="pb-body__cat"><b>#' + esc(t.id) + ' · ' + esc(t.category_name || '') + '</b>' + pill(t) + '</div>' +
      '<small style="margin-top:0">' + esc(T('Gửi lúc {time}', { time: when(t.created_at, true) })) + ' · ' + esc(source(t)) + (extra || '') + '</small></div>';
  }

  /* ---------------------------------------------------------------- /support/:id (A16) */
  App.route('/support/:id', function (x) { return x || T('Yêu cầu hỗ trợ'); }, function (ctx) {
    var data = null, text = '', busy = false, error = '', key = API.newKey(), box;
    ctx.el.innerHTML = shell('<div data-support-one></div>'); box = ctx.el.querySelector('[data-support-one]');
    function open() { return data && data.status !== 'closed'; }
    function render() {
      if (!data) return;
      if (ctx.setTitle) ctx.setTitle(T('Yêu cầu #{id}', { id: data.id }));
      box.innerHTML = headHtml(data) + threadHtml(data, Xh()) +
        (open() ? '<div class="tn-fg pb-ask"><div class="tn-fr"><label class="tn-fr__lb" for="hs-more"><span>' + esc(T('Hỏi thêm')) + '</span></label><textarea id="hs-more" rows="2" maxlength="2000">' + esc(text) + '</textarea></div></div>' +
          (error ? '<div class="pb-err" role="alert">' + I.alert(18) + '<span>' + esc(error) + '</span></div>' : '')
          : '<p class="pb-foot">' + esc(T('Yêu cầu đã đóng.')) + ' <a href="' + U3.href('/support/new') + '" data-go="/support/new">' + esc(T('Cần hỏi tiếp thì tạo yêu cầu mới ›')) + '</a></p>');
      var ta = box.querySelector('#hs-more'); if (ta) ta.addEventListener('input', function () { text = ta.value; App.refreshChrome(); });
      App.refreshChrome();
    }
    function send() {
      if (busy || text.trim().length < 5) return;
      busy = true; error = ''; App.refreshChrome();
      API.addSupportMessage(ctx.params.id, { text: text }, key).then(function (r) {
        busy = false; text = ''; key = API.newKey(); data = r || data; PF.haptic.success(); render();
      }, function (e) {
        busy = false; PF.haptic.error();
        error = (e && e.status === 0) || !e || !e.message ? UI.addressText('Chưa gửi được vì mất kết nối. Nội dung vẫn được giữ nguyên. __ADDRESS__ bấm Gửi lại nhé.') : e.message;
        if (e && e.code === 'closed') { data.status = 'closed'; }
        render();
      });
    }
    UI.load(box, function () { return Promise.all([API.mySupportTicket(ctx.params.id), API.profile().catch(function () { return {}; })]); }, function (r) {
      data = r[0]; if (r[1] && r[1].address) UI.setAddress(r[1].address); return '';
    }, { what: 'yêu cầu hỗ trợ', skeleton: skel(3), errorHtml: failure, onData: render });
    return { buttons: function () {
      if (!open()) return {};
      return { main: { text: T(error ? 'Gửi lại' : 'Gửi'), onClick: send, disabled: busy || text.trim().length < 5, loading: busy } };
    } };
  });

  /* ---------------------------------------------------------------- Quản trị (câu tiêu đề/rỗng/mục/nhãn: viết 07/12, chỉ Khanh thấy) */
  function adminError(e) {
    if (e && e.status === 403) return UI.msg('lock', 'Trang này chỉ dành cho quản trị', 'Tài khoản này không có quyền xem màn hình này.', '', 'alert');
    return failure(e);
  }
  function adminRow(t) {
    var path = '/admin/support/' + encodeURIComponent(t.id);
    return '<a class="adm-pilot__log pb-bug" href="' + U3.href(path) + '" data-go="' + esc(path) + '"><span class="adm-pilot__when"><b>' + esc(when(t.updated_at || t.created_at)) + '</b>#' + esc(t.id) + '</span>' +
      '<span class="adm-pilot__lt"><b>' + esc(t.category_name || '') + ' · ' + esc(t.broker_name || '') + (t.was_banned ? ' · 🚫' : '') + '</b><span class="adm-pilot__said">' + esc(t.text || '') + '</span></span>' + pill(t) + '</a>';
  }
  App.route('/admin/support', 'Yêu cầu hỗ trợ', function (ctx) {
    var status = qv(ctx, 'status') || 'new', box;
    ctx.el.innerHTML = shell('<h1 class="v3-h1">Yêu cầu hỗ trợ môi giới</h1><div data-support-admin></div>', true); box = ctx.el.querySelector('[data-support-admin]');
    function view(d) {
      var counts = d.counts || {}; window.TrueNestPilotBugCounts = counts;   /* dòng Quản trị hiện số «mới» */
      var names = [['new', 'Mới'], ['doing', 'Đang xử lý'], ['replied', 'Đã trả lời'], ['closed', 'Đã đóng'], ['all', 'Tất cả']];
      var chips = '<div class="pb-chips">' + names.map(function (x) { return '<button type="button" class="tn-chip' + (x[0] === status ? ' is-on' : '') + '" data-support-filter="' + x[0] + '">' + x[1] + ' · ' + (Number(counts[x[0]]) || 0) + '</button>'; }).join('') + '</div>';
      var list = d.items || [];
      return chips + (list.length ? '<div class="adm-brokers__card">' + list.map(adminRow).join('') + '</div>' :
        UI.emptyState('check', 'Không có yêu cầu nào ở mục này', 'Môi giới gửi yêu cầu bằng /hotro hoặc từ mini app; bot ops nhắn anh ngay khi có.'));
    }
    var handle = UI.load(box, function () { return API.adminSupport(status); }, view, { what: 'yêu cầu hỗ trợ', skeleton: skel(5), errorHtml: adminError });
    box.addEventListener('click', function (e) { var b = e.target.closest('[data-support-filter]'); if (!b) return; status = b.getAttribute('data-support-filter'); PF.haptic.select(); handle.reload(); });
    return none();
  });
  App.route('/admin/support/:id', function (x) { return x || 'Yêu cầu hỗ trợ'; }, function (ctx) {
    var data = null, reply = '', busy = false, key = API.newKey(), box;
    ctx.el.innerHTML = shell('<div data-support-admin-one></div>', true); box = ctx.el.querySelector('[data-support-admin-one]');
    var STATUS = [['new', 'Mới'], ['doing', 'Đang xử lý'], ['replied', 'Đã trả lời'], ['closed', 'Đã đóng']];
    function render() {
      if (!data) return;
      if (ctx.setTitle) ctx.setTitle('Yêu cầu #' + data.id);
      var auto = data.last_bot_msg || {}, closed = data.status === 'closed';
      box.innerHTML = '<a class="pb-head" href="' + U3.href('/admin/pilot/' + encodeURIComponent(data.broker_id)) + '" data-go="/admin/pilot/' + esc(data.broker_id) + '">' + UI.avatar(data.broker_name || 'MG', 48) +
        '<span><b>' + esc(data.broker_name || 'Môi giới') + '</b><span>Mã ' + esc(data.broker_id) + ' · gửi ' + esc(when(data.created_at, true)) + ' · ' + source(data) + '</span></span></a>' +
        headHtml(data, data.screen ? ' · màn ' + esc(data.screen) : '') + threadHtml(data, data.broker_name || 'Môi giới') +
        '<div class="pb-auto"><h3>Thông tin gửi kèm tự động</h3><ul><li><b>Màn hình đang mở</b><span>' + esc(data.screen || '—') + '</span></li><li><b>Tin nhắn gần nhất của bot</b><span>' + esc(auto.text || '—') + '</span></li><li><b>Phiên bản</b><span>' + esc(data.version || '—') + '</span></li></ul></div>' +
        UI.sec('Trạng thái') + '<div class="pb-status">' + STATUS.map(function (s) { return '<button type="button" class="' + (s[0] === data.status ? 'is-on' : '') + '" data-set-status="' + s[0] + '" aria-pressed="' + (s[0] === data.status) + '"' + (closed || s[0] === 'new' || s[0] === 'replied' ? ' disabled' : '') + '>' + s[1] + '</button>'; }).join('') + '</div>' +
        (closed ? '' : '<div class="tn-fg pb-ask"><div class="tn-fr"><label class="tn-fr__lb" for="hs-reply"><span>Câu trả lời gửi môi giới</span></label><textarea id="hs-reply" rows="3" maxlength="4000">' + esc(reply) + '</textarea></div></div>');
      var ta = box.querySelector('#hs-reply'); if (ta) ta.addEventListener('input', function () { reply = ta.value; App.refreshChrome(); });
      App.refreshChrome();
    }
    function post(body, after) {
      if (busy) return; busy = true; App.refreshChrome();
      API.updateAdminSupport(ctx.params.id, body, key).then(function (r) {
        busy = false; key = API.newKey(); data = r || data; if (after) after(); PF.haptic.success(); render();
      }, function (e) { busy = false; PF.haptic.error(); UI.toast(UI.errorText(e)); App.refreshChrome(); });
    }
    UI.load(box, function () { return API.adminSupportTicket(ctx.params.id); }, function (d) { data = d; return ''; },
      { what: 'yêu cầu hỗ trợ', skeleton: skel(3), errorHtml: adminError, onData: render });
    box.addEventListener('click', function (e) {
      var b = e.target.closest('[data-set-status]'); if (!b || b.disabled) return;
      var s = b.getAttribute('data-set-status');
      if (s === 'closed') {
        PF.haptic.tap();
        PF.confirm('Đóng yêu cầu #' + data.id + '?', function (ok) { if (ok) post({ status: 'closed', outcome: null }); });
        return;
      }
      PF.haptic.select(); post({ status: s });
    });
    return { buttons: function () {
      if (!data || data.status === 'closed') return {};
      return { main: { text: 'Gửi câu trả lời', onClick: function () { if (reply.trim()) post({ reply: reply }, function () { reply = ''; }); }, disabled: busy || !reply.trim(), loading: busy } };
    } };
  });

  /* ---------------------------------------------------------------- Báo lỗi cũ -> Hỗ trợ (đường dẫn, startapp và nút bot cũ vẫn mở được) */
  function go(to) { return function (ctx) { window.setTimeout(function () { App.replace(typeof to === 'function' ? to(ctx) : to); }, 0); return none(); }; }
  App.route('/report', T('Yêu cầu hỗ trợ'), go('/support/new'));
  App.route('/report/new', T('Yêu cầu hỗ trợ'), go('/support/new'));
  App.route('/report/sent', T('Yêu cầu hỗ trợ'), go('/support'));
  App.route('/report/mine', T('Yêu cầu hỗ trợ'), go('/support'));
  App.route('/report/mine/:id', T('Yêu cầu hỗ trợ'), go('/support'));
  App.route('/admin/bugs', 'Yêu cầu hỗ trợ', go('/admin/support?status=all'));
  App.route('/admin/bugs/:id', 'Yêu cầu hỗ trợ', go('/admin/support?status=all'));
})();
