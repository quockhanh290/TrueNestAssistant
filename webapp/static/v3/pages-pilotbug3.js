/* TrueNest v3 PILOTBUG 06/12: viec can thu, bao loi moi gioi va quan tri. */
(function () {
  'use strict';
  var App = window.TrueNestApp, API = window.TrueNestAPI, PF = window.TrueNestPlatform;
  var UI = window.TrueNestUI, U3 = window.TrueNestUI3, PilotRows3 = window.PilotRows3, I = UI.ICON, esc = UI.esc;
  /* BROKER-EN lượt 2 (Khanh duyệt 09/12): chỉ màn «Đợt dùng thử đã kết thúc»; danh sách việc cần thử (đang trong đợt) để lượt sau. */
  var T = UI.T || function (s) { return String(s); };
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
    if (!d.on) return UI.msg('check', T('Đợt dùng thử đã kết thúc'), T('Cảm ơn bạn đã thử TrueNest. Mọi tính năng vẫn dùng bình thường.'),
      '<a class="tn-btn tn-btn--soft" href="' + U3.href('/') + '" data-go="/">' + esc(T('Về trang chính')) + '</a>');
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
      '<p class="pb-foot">Bạn không cần đánh dấu: làm xong là máy tự tích. Đã làm mà chưa được tích? <a href="' + U3.href('/support/new?cat=app') + '" data-go="/support/new?cat=app">Hỗ trợ ›</a></p>';
  }
  App.route('/trial', T('Việc cần thử'), function (ctx) {
    ctx.el.innerHTML = shell('<h1 class="v3-h1">' + esc(T('Việc cần thử')) + '</h1><div data-trial></div>', true);
    UI.load(ctx.el.querySelector('[data-trial]'), function () { return API.pilotMe(); }, trialHtml,
      { what: T('việc cần thử'), skeleton: PilotRows3.skeleton, errorHtml: function (e) { return U3.failure(e, T('Không tải được việc cần thử'), T('Kiểm tra kết nối mạng rồi thử lại.')); } });
    ctx.el.addEventListener('click', function (e) {
      var action = e.target.closest('[data-pilot-action]'); if (!action) return;
      e.preventDefault(); e.stopPropagation(); PF.haptic.tap(); PF.close();
    });
    return { buttons: function () { return {}; } };
  });

  /* HOTRO 07/12: Báo lỗi + quản trị báo lỗi chuyển sang Phiếu hỗ trợ (pages-support.js); /report*, /admin/bugs* chuyển hướng ở đó. */
})();
