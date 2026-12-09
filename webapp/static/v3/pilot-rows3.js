/* TrueNest v3 PILOTBUG: cac khoi dung chung cua /trial va /admin/pilot/:id. */
(function (root) {
  'use strict';
  var UI = root.TrueNestUI, esc = UI.esc, nf = new Intl.NumberFormat('vi-VN');
  /* BROKER-EN lượt 2 (Khanh duyệt 09/12): chỉ phần môi giới thấy (taskRow có tham số broker, nhãn trạng thái của /trial). Màn Quản trị không dịch: giữ nguyên chữ Việt. */
  var T = UI.T || function (s, o) { return o ? String(s).replace(/\{(\w+)\}/g, function (m, k) { return k in o ? String(o[k]) : m; }) : String(s); };
  var TN = UI.TN || function (s, n, o) { return T(s, Object.assign({ n: n }, o || {})); };
  var EN = !!(UI.lang && UI.lang() === 'en');
  function icon(name, size) { return UI.ICON[name] ? UI.ICON[name](size || 16) : ''; }
  function num(v) { return nf.format(Number(v) || 0); }
  function tile(label, iconName, value, sub, mod) {
    return '<div class="adm-brokers__tile' + (mod ? ' adm-brokers__tile--' + mod : '') + '"><span class="adm-brokers__tile-h">' + icon(iconName, 16) + '<span>' + esc(label) + '</span></span>' +
      '<span class="adm-brokers__tile-n">' + value + '</span><span class="adm-brokers__tile-s">' + esc(sub) + '</span></div>';
  }
  var PILL = { done: ['open', 'Đã làm'], todo: ['', 'Chưa'], unmeasured: ['soon', 'Không đo được tự động'], error: ['urgent', 'Không đọc được'], nodata: ['', 'Chưa có dữ liệu'] };
  /* Nhãn trạng thái: bảng PILL giữ chữ Việt, dịch lúc vẽ (T('Đã làm'), T('Chưa'), T('Không đo được tự động'), T('Không đọc được'), T('Chưa có dữ liệu')); tr = true chỉ ở màn môi giới. */
  function pill(status, tr) {
    var p = PILL[status] || PILL.todo;
    return '<span class="adm-brokers__pill' + (p[0] ? ' adm-brokers__pill--' + p[0] : '') + '">' + esc(tr ? T(p[1]) : p[1]) + '</span>';
  }
  /* Đơn vị đếm do máy chủ gửi (core/pilot_progress.py): từng khuôn có |one riêng. */
  function unitText(count, unit) {
    var n = Number(count) || 0, o = { n: num(n) };
    switch (unit) {
      case 'căn': return TN('{n} căn', n, o);
      case 'khách': return TN('{n} khách', n, o);
      case 'lịch': return TN('{n} lịch', n, o);
      case 'trang': return TN('{n} trang', n, o);
      case 'lần': return TN('{n} lần', n, o);
      case 'link': return TN('{n} link', n, o);
      case 'kênh': return TN('{n} kênh', n, o);
      case 'câu': return TN('{n} câu', n, o);
      case 'tin': return TN('{n} tin', n, o);
      case 'mục': return TN('{n} mục', n, o);
      default: return num(n) + (unit ? ' ' + unit : '');
    }
  }
  /* Tên việc, mô tả: tiếng Anh dịch từ mẫu chưa điền xưng hô (label_tpl, how_tpl, {you} = «you»); tiếng Việt giữ câu máy chủ đã điền. */
  function brokerText(filled, tpl) { return EN && tpl ? T(tpl, { you: 'you' }) : (filled || ''); }

  function taskRow(task, mark, index, broker) {
    task = task || {}; mark = mark || { status: 'todo' };
    var done = mark.status === 'done', info = broker ? brokerText(task.broker_how || task.how, task.how_tpl) : (task.how || '');
    if (done) {
      if (broker && EN) info = mark.first_at ? T('{count} · lần đầu {date}', { count: unitText(mark.count, task.unit), date: broker.date ? broker.date(mark.first_at) : '' }) : unitText(mark.count, task.unit);
      else info = num(mark.count) + (task.unit ? ' ' + task.unit : '') + (mark.first_at ? ' · lần đầu ' + (broker && broker.date ? broker.date(mark.first_at) : '') : '');
    } else if (mark.status === 'unmeasured') info = (broker ? brokerText(task.how, task.how_tpl) : task.how) || (broker ? T('Không có dấu vết trong dữ liệu bot') : 'Không có dấu vết trong dữ liệu bot');
    var manual = !broker && task.manual ? '<span class="adm-pilot__manual">' + esc(task.manual) + '</span>' : '';
    var action = broker && !done && task.action_label ? '<span class="pb-act">' + esc(T(task.action_label)) + ' ›</span>' : '';
    var tag = done ? icon('check', 16) : index + 1;
    var inner = '<span class="adm-pilot__code" aria-hidden="true">' + tag + '</span><span class="adm-pilot__tt"><b>' + esc(broker ? brokerText(task.broker_label || task.label, task.label_tpl) : task.label) + '</b><span>' + esc(info) + '</span>' + action + manual + '</span>' + pill(mark.status, !!broker);
    if (!broker || done || !task.action) return '<div class="adm-pilot__task" data-task="' + esc(task.code) + '">' + inner + '</div>';
    if (task.action === 'bot' || task.action === 'startgroup') return '<button type="button" class="adm-pilot__task pb-task" data-pilot-action="' + esc(task.action) + '">' + inner + '</button>';
    return '<a class="adm-pilot__task pb-task" href="' + root.TrueNestUI3.href(task.action) + '" data-go="' + esc(task.action) + '">' + inner + '</a>';
  }
  var rows = '';
  for (var i = 0; i < 5; i++) rows += '<div class="adm-brokers__skel">' + UI.sb('44px', 44, 'border-radius:50%;flex:none') + '<span style="flex:1">' + UI.sb((50 + i * 13 % 30) + '%', 14) + UI.sb((70 - i * 9 % 25) + '%', 10, 'margin-top:8px') + '</span>' + UI.sb('36px', 22) + '</div>';
  var skeleton = UI.skWrap('<div class="adm-brokers__tiles">' + [0, 1].map(function () { return '<div class="adm-brokers__tile">' + UI.sb('60%', 12) + UI.sb('40%', 28, 'margin-top:8px') + '</div>'; }).join('') + '</div><div class="adm-brokers__card" style="margin-top:12px">' + rows + '</div>');
  root.PilotRows3 = { tile: tile, pill: pill, taskRow: taskRow, skeleton: skeleton, skeletonRows: rows };
})(window);
