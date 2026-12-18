/* TrueNest v3: Quan tri > Nhom thu nghiem (PILOTTRACK 06/12, chi admin, chi doc).
 *   /admin/pilot       o so lieu (trong nhom, da mo Daisy, lam du N viec) + dong kieu chat moi thanh vien (x/N viec).
 *   /admin/pilot/:id   tung viec: da lam / chua + lan dau, hoac «khong do duoc tu dong»;
 *                      PILOTLOG 06/12: them «Loi gan day» va «Bot da tra loi» (20 dong moi nhom, db/pilot_log.py).
 * Danh sach viec do may chu tra (core/pilot_progress.py TASKS): man khong tu dat viec nao, them viec = them mot muc o may chu.
 * Moi loi goi mang qua TrueNestAPI (API.adminPilot, API.adminPilotOne). Mau chi qua token (adminbrokers3.css, lop adm-pilot).
 * Bon trang thai + 403: khung xuong, cau rong, loi mang (Thu lai, role=alert), 401, 403. Khong nut day. */
(function () {
  'use strict';
  var App = window.TrueNestApp, API = window.TrueNestAPI, UI = window.TrueNestUI, U3 = window.TrueNestUI3, PilotRows3 = window.PilotRows3;
  var esc = UI.esc, nf = new Intl.NumberFormat('vi-VN');

  function ic(name, size) { return UI.ICON[name] ? UI.ICON[name](size || 16) : ''; }
  function num(v) { return nf.format(Number(v) || 0); }
  function shell(inner) { return '<div class="tn-page v3-page v3-adm adm-brokers adm-pilot">' + inner + '</div>'; }
  function p2(n) { return (n < 10 ? '0' : '') + n; }
  function vn(ts) { return new Date((Number(ts) + 7 * 3600) * 1000); }
  function dm(ts) { var d = vn(ts); return p2(d.getUTCDate()) + '/' + p2(d.getUTCMonth() + 1); }
  function dmy(ts) { return dm(ts) + '/' + vn(ts).getUTCFullYear(); }

  function failHtml(what) {
    return function (e) {
      if (e && e.status === 403) return UI.msg('lock', 'Trang này chỉ dành cho quản trị', 'Tài khoản này không có quyền xem màn hình này.', '', 'alert');
      if (e && e.status === 404) return UI.msg('users', 'Không có trong nhóm thử nghiệm', 'Môi giới này chưa được ghi nhận là thành viên nhóm thử nghiệm.');
      return U3.loadError(what)(e);
    };
  }
  function tile(label, icon, value, sub, mod) {
    if (PilotRows3) return PilotRows3.tile(label, icon, value, sub, mod);
    return '<div class="adm-brokers__tile' + (mod ? ' adm-brokers__tile--' + mod : '') + '"><span class="adm-brokers__tile-h">' + ic(icon, 16) + '<span>' + esc(label) + '</span></span>' +
      '<span class="adm-brokers__tile-n">' + value + '</span><span class="adm-brokers__tile-s">' + esc(sub) + '</span></div>';
  }
  function unmeasured(tasks) { return (tasks || []).filter(function (t) { return !t.measured; }); }

  var PILL = { done: ['open', 'Đã làm'], todo: ['', 'Chưa'], unmeasured: ['soon', 'Không đo được tự động'], error: ['urgent', 'Không đọc được'], nodata: ['', 'Chưa có dữ liệu'] };
  function pill(status) {
    if (PilotRows3) return PilotRows3.pill(status);
    var p = PILL[status] || PILL.todo;
    return '<span class="adm-brokers__pill' + (p[0] ? ' adm-brokers__pill--' + p[0] : '') + '">' + esc(p[1]) + '</span>';
  }

  /* ---------------------------------------------------------------- danh sach */
  function groupTile(g) {
    g = g || {};
    if (g.state === 'off') return tile('Trong nhóm', 'users', '—', 'cổng nhóm đang tắt');
    if (g.state === 'no_group') return tile('Trong nhóm', 'users', '—', 'chưa cấu hình mã nhóm', 'hot');
    if (g.member_count == null) return tile('Trong nhóm', 'users', '—', 'chưa đọc được từ Telegram');
    return tile('Trong nhóm', 'users', num(g.member_count), 'theo Telegram, gồm cả quản trị và bot');
  }
  /* Dong danh sach: chu ngan nhung viec CON THIEU (khong hien ma viec). Viec khong do duoc khong nam trong « Con ». */
  function missingText(b, meta) {
    if (!b.opened_at) return '';
    if (b.all_done) return 'Đã làm đủ';
    var left = (b.tasks || []).filter(function (m) { return meta[m.code] && meta[m.code].measured && m.status !== 'done'; })
      .map(function (m) { return meta[m.code].short || meta[m.code].label; });
    return left.length ? 'Còn: ' + left.join(', ') : 'Đã làm đủ';
  }
  function rowHtml(b, n, meta) {
    var path = '/admin/pilot/' + encodeURIComponent(b.broker_id);
    var sub = b.opened_at ? 'Mở Daisy ' + dmy(b.opened_at) : 'Chưa có dữ liệu bot';
    return '<a class="adm-pilot__row" href="' + U3.href(path) + '" data-go="' + esc(path) + '">' +
      '<span class="adm-brokers__main">' + UI.avatar(b.name || 'MG', 44) + '<span class="adm-brokers__text">' +
      '<b class="adm-brokers__name">' + esc(b.name || 'Môi giới') + '</b>' +
      '<span class="adm-brokers__line">' + esc(sub) + '</span>' +
      '<span class="adm-brokers__line">' + esc(missingText(b, meta)) + '</span></span></span>' +
      '<span class="adm-pilot__score' + (b.all_done ? ' adm-pilot__score--ok' : '') + '"><b>' + num(b.done) + '/' + num(n) + '</b><small>việc</small></span>' +
      '<span class="adm-brokers__chev">' + ic('chevron', 18) + '</span></a>';
  }
  function noteHtml(d) {
    var un = unmeasured(d.tasks).map(function (t) { return t.label; });
    return '<p class="adm-brokers__note">Danh sách gồm thành viên nhóm đã nhắn Daisy ít nhất một lần; người chưa từng nhắn bot thì không có dữ liệu. ' +
      'Ngày hiển thị là ngày mở Daisy lần đầu (Telegram không cho biết ngày vào nhóm). ' +
      (un.length ? 'Không đo được tự động, không tính vào ' + num(d.measured_n) + ' việc: ' + esc(un.join(', ')) + '.' : '') + '</p>';
  }
  function stateNote(g) {
    if (!g || g.state === 'on') return '';
    return '<div class="adm-brokers__alert">' + ic('alert', 20) + '<div>' + (g.state === 'off'
      ? 'Cổng nhóm thử nghiệm đang tắt: bot không kiểm tra thành viên nhóm trên Telegram, nên danh sách chỉ gồm người đã được kiểm tra khi cổng còn bật.'
      : 'Cổng nhóm đang bật nhưng chưa có mã nhóm: mọi môi giới đều bị chặn.') + '</div></div>';
  }
  /* Diem ket dau vao: khong phai viec cua moi gioi, chi la ai dung o cong nhom / cong Dieu khoan truoc viec dau tien. */
  function funnelHtml(f) {
    if (!f) return '';
    var terms = f.terms_pending == null ? tile('Chưa đồng ý Điều khoản', 'lock', '<span class="adm-pilot__na">Không áp dụng</span>', 'cổng đồng ý đang tắt')
      : tile('Chưa đồng ý Điều khoản', 'lock', num(f.terms_pending), 'thành viên đã mở Daisy', f.terms_pending ? 'hot' : '');
    return '<div class="adm-brokers__sec">Chưa thể bắt đầu</div><div class="adm-brokers__tiles">' +
      tile('Kẹt ở cổng nhóm', 'alert', num(f.gate_out), 'bị chặn vì chưa vào nhóm, hoặc đã rời nhóm', f.gate_out ? 'hot' : '') + terms + '</div>';
  }
  function listHtml(d) {
    var t = d.totals || {}, n = d.measured_n || 0, all = (d.tasks || []).length;
    var head = '<p class="adm-brokers__sub">' + num(all) + ' việc cần thử · ' + num(n) + ' việc có thể đo lường tự động</p>' + stateNote(d.group) +
      '<div class="adm-brokers__tiles">' + groupTile(d.group) +
      tile('Đã mở Daisy', 'messageCircle' in UI.ICON ? 'messageCircle' : 'users', num(t.opened), 'thành viên đã nhắn bot') +
      tile('Làm đủ ' + n + ' việc', 'check', num(t.all_done), 'trong ' + num(n) + ' việc đo được', t.all_done ? 'ok' : '') + '</div>' +
      funnelHtml(d.funnel);
    var brokers = d.brokers || [], meta = {};
    (d.tasks || []).forEach(function (x) { meta[x.code] = x; });
    if (!brokers.length) {
      return head + UI.msg('users', 'Chưa có thành viên nào mở Daisy', 'Khi một thành viên nhóm thử nghiệm nhắn bot lần đầu, họ sẽ xuất hiện ở đây cùng số việc đã làm.') + noteHtml(d);
    }
    return head + '<div class="adm-brokers__sec">' + num(brokers.length) + ' thành viên · số việc đã làm trên ' + num(n) + '</div>' +
      '<div class="adm-brokers__card">' + brokers.map(function (b) { return rowHtml(b, n, meta); }).join('') + '</div>' + noteHtml(d);
  }
  var SK_ROWS = '';
  (function () { for (var i = 0; i < 5; i++) SK_ROWS += '<div class="adm-brokers__skel">' + UI.sb('44px', 44, 'border-radius:50%;flex:none') + '<span style="flex:1">' + UI.sb((50 + (i * 13) % 30) + '%', 14) + UI.sb((70 - (i * 9) % 25) + '%', 10, 'margin-top:8px') + '</span>' + UI.sb('36px', 22) + '</div>'; })();
  var SKELETON = UI.skWrap('<div class="adm-brokers__tiles">' + [0, 1, 2].map(function () { return '<div class="adm-brokers__tile">' + UI.sb('60%', 12) + UI.sb('40%', 28, 'margin-top:8px') + '</div>'; }).join('') + '</div><div class="adm-brokers__card" style="margin-top:12px">' + SK_ROWS + '</div>');

  App.route('/admin/pilot', 'Nhóm thử nghiệm', function (ctx) {
    ctx.el.innerHTML = shell('<h1 class="v3-h1">Nhóm thử nghiệm</h1><div data-p-root></div>');
    UI.load(ctx.el.querySelector('[data-p-root]'), function () { return API.adminPilot(); }, listHtml,
      { what: 'tiến độ nhóm thử nghiệm', skeleton: SKELETON, errorHtml: failHtml('tiến độ nhóm thử nghiệm') });
    return { buttons: function () { return {}; } };
  });

  /* ---------------------------------------------------------------- chi tiet mot thanh vien */
  function taskRow(t, mark, i) {
    if (PilotRows3) return PilotRows3.taskRow(t, mark, i, null);
    var info = t.how || '';
    if (mark.status === 'done') info = num(mark.count) + (t.unit ? ' ' + t.unit : '') + (mark.first_at ? ' · lần đầu ' + dmy(mark.first_at) : '');
    else if (mark.status === 'unmeasured') info = t.how || 'Không có dấu vết trong dữ liệu bot';
    var manual = t.manual ? '<span class="adm-pilot__manual">' + esc(t.manual) + '</span>' : '';
    return '<div class="adm-pilot__task" data-task="' + esc(t.code) + '"><span class="adm-pilot__code" aria-hidden="true">' + (i + 1) + '</span><span class="adm-pilot__tt"><b>' + esc(t.label) + '</b><span>' + esc(info) + '</span>' + manual + '</span>' + pill(mark.status) + '</div>';
  }
  function detailHtml(d) {
    var b = d.broker || {}, n = d.measured_n || 0, marks = {};
    (b.tasks || []).forEach(function (m) { marks[m.code] = m; });
    var head = '<div class="adm-brokers__hd">' + UI.avatar(b.name || 'MG', 56) + '<span><b>' + esc(b.name || 'Môi giới') + '</b>' +
      (b.username ? '<span>@' + esc(b.username) + '</span>' : '') +
      '<span>' + esc(b.opened_at ? 'Mở Daisy ' + dmy(b.opened_at) : 'Chưa có dữ liệu bot') + '</span></span></div>';
    var tiles = '<div class="adm-brokers__tiles">' +
      tile('Đã làm', 'check', num(b.done) + ' <small>/ ' + num(n) + '</small>', 'việc đo được tự động', b.all_done ? 'ok' : '') +
      tile('Không đo được', 'alert', num(unmeasured(d.tasks).length), 'việc cần hỏi trực tiếp') + '</div>';
    var list = '<div class="adm-brokers__sec">Từng việc cần thử</div><div class="adm-brokers__card">' +
      (d.tasks || []).map(function (t, i) { return taskRow(t, marks[t.code] || { status: 'todo' }, i); }).join('') + '</div>';
    var note = b.opened_at ? '' : '<p class="adm-brokers__note">Thành viên này có trong nhóm nhưng bot chưa có hồ sơ của họ, nên chưa đo được việc nào.</p>';
    var logs = bugsHtml(d.bug_reports) + feedbackHtml(d.feedback) + errorsHtml(d.errors) + repliesHtml(d.replies);
    /* ADMINWIDE 07/12: khung rộng chia hai cột theo mẫu 10 — trái: từng việc; phải: nhật ký. Khung hẹp giữ thứ tự cũ. */
    if (document.documentElement.getAttribute('data-shell') === 'wide') return head + tiles + '<div class="adm-pilot__col">' + list + note + '</div><div class="adm-pilot__col">' + logs + '</div>';
    return head + tiles + list + note + logs;
  }

  /* ---------------------------------------------------------------- PILOTLOG 06/12: nhat ky (may chu tra toi da 20 dong moi nhom, moi nhat truoc)
   * errors/replies: mang (co the rong) hoac null = may chu khong doc duoc phan do. */
  function hm(ts) { var d = vn(ts); return p2(d.getUTCHours()) + ':' + p2(d.getUTCMinutes()); }
  function when(ts) { return '<span class="adm-pilot__when"><b>' + hm(ts) + '</b>' + dm(ts) + '</span>'; }
  var SOURCE = { bot: 'Bot', webapp: 'Mini app', ai: 'AI đọc tin', outbox: 'Hàng gửi tin' };
  var REPLY = { send: 'Gửi tin', edit: 'Sửa tin', send_photo: 'Gửi ảnh', send_album: 'Gửi album', edit_caption: 'Sửa chú thích',
    send_document: 'Gửi tệp', send_video: 'Gửi video', send_location: 'Gửi vị trí', send_contact: 'Gửi liên hệ' };
  /* Tin bot gui dang HTML cua Telegram: bo the, giai ma vai ky tu, roi moi esc. */
  function plain(s) {
    return String(s || '').replace(/<[^>]*>/g, '').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&amp;/g, '&');
  }
  function logSection(title, rows, empty, bad, row) {
    var body;
    if (rows == null) body = '<div class="adm-pilot__empty adm-pilot__empty--bad" role="alert">' + esc(bad) + '</div>';
    else if (!rows.length) body = '<div class="adm-pilot__empty">' + esc(empty) + '</div>';
    else body = rows.map(row).join('');
    return '<div class="adm-brokers__sec">' + esc(title) + (rows && rows.length ? ' · ' + num(rows.length) : '') + '</div>' +
      '<div class="adm-brokers__card" data-log="' + esc(title) + '">' + body + '</div>';
  }
  function errorsHtml(rows) {
    return logSection('Lỗi gần đây', rows, 'Chưa ghi lỗi nào của môi giới này.', 'Không đọc được nhật ký lỗi.', function (e) {
      return '<div class="adm-pilot__log" data-err>' + when(e.at) + '<span class="adm-pilot__lt"><b>' + esc(e.step || 'Không rõ bước') + '</b>' +
        '<span class="adm-pilot__err">' + esc((SOURCE[e.source] || e.source || '') + ' · ' + (e.kind || 'lỗi')) + '</span>' +
        (e.detail ? '<span>' + esc(e.detail) + '</span>' : '') + '</span></div>';
    });
  }
  function repliesHtml(rows) {
    return logSection('Bot đã trả lời', rows, 'Bot chưa gửi tin nào cho môi giới này.', 'Không đọc được nhật ký tin nhắn bot đã gửi.', function (r) {
      var text = plain(r.text);
      return '<div class="adm-pilot__log" data-reply>' + when(r.at) + '<span class="adm-pilot__lt"><b>' + esc(REPLY[r.kind] || 'Gửi tin') + '</b>' +
        (text ? '<span class="adm-pilot__said">' + esc(text) + '</span>' : '') + '</span></div>';
    });
  }
  function bugsHtml(rows) {
    return logSection('Môi giới báo lỗi', rows || [], 'Môi giới này chưa báo lỗi nào.', 'Không đọc được danh sách báo lỗi.', function (b) {
      var path = '/admin/bugs/' + encodeURIComponent(b.id);
      return '<a class="adm-pilot__log pb-bug" href="' + U3.href(path) + '" data-go="' + esc(path) + '">' + when(b.created_at) +
        '<span class="adm-pilot__lt"><b>#' + esc(b.id) + ' · ' + esc(b.category_name || b.category || '') + '</b><span class="adm-pilot__said">' + esc(b.text || '') + '</span></span>' +
        '<span class="adm-brokers__pill">' + esc(b.status_name || b.status || '') + '</span></a>';
    });
  }
  function feedbackHtml(rows) {
    return logSection('Phản hồi', rows || [], 'Chưa hỏi câu nào.', 'Không đọc được phản hồi.', function (f) {
      return '<div class="adm-pilot__log">' + when(f.asked_at || f.answered_at) + '<span class="adm-pilot__lt"><b>Ngày ' + esc(f.day || '') + ' · ' + esc(f.question || '') + '</b>' +
        '<span class="adm-pilot__said">' + esc(f.text || f.choice || 'Chưa trả lời') + '</span></span></div>';
    });
  }
  var SK_DETAIL = UI.skWrap('<div style="display:flex;gap:14px;align-items:center;margin:8px 4px">' + UI.sb('56px', 56, 'border-radius:50%;flex:none') + '<span style="flex:1">' + UI.sb('60%', 18) + UI.sb('40%', 12, 'margin-top:8px') + '</span></div>') + (PilotRows3 ? PilotRows3.skeleton : UI.skWrap('<div class="adm-brokers__card">' + SK_ROWS + '</div>'));

  App.route('/admin/pilot/:id', function (data) { return data || 'Thành viên thử nghiệm'; }, function (ctx) {
    ctx.el.innerHTML = shell('<div data-p-one></div>');
    var id = ctx.params.id;
    UI.load(ctx.el.querySelector('[data-p-one]'), function () { return API.adminPilotOne(id); }, function (d) {
      if (ctx.setTitle && d.broker && d.broker.name) ctx.setTitle(d.broker.name);
      return '<h1 class="sr-only">' + esc((d.broker && d.broker.name) || 'Thành viên thử nghiệm') + '</h1>' + detailHtml(d);
    }, { what: 'thành viên', skeleton: SK_DETAIL, errorHtml: failHtml('thành viên') });
    return { buttons: function () { return {}; } };
  });
})();
