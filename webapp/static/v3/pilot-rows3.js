/* TrueNest v3 PILOTBUG: cac khoi dung chung cua /trial va /admin/pilot/:id. */
(function (root) {
  'use strict';
  var UI = root.TrueNestUI, esc = UI.esc, nf = new Intl.NumberFormat('vi-VN');
  function icon(name, size) { return UI.ICON[name] ? UI.ICON[name](size || 16) : ''; }
  function num(v) { return nf.format(Number(v) || 0); }
  function tile(label, iconName, value, sub, mod) {
    return '<div class="adm-brokers__tile' + (mod ? ' adm-brokers__tile--' + mod : '') + '"><span class="adm-brokers__tile-h">' + icon(iconName, 16) + '<span>' + esc(label) + '</span></span>' +
      '<span class="adm-brokers__tile-n">' + value + '</span><span class="adm-brokers__tile-s">' + esc(sub) + '</span></div>';
  }
  var PILL = { done: ['open', 'Đã làm'], todo: ['', 'Chưa'], unmeasured: ['soon', 'Không đo được tự động'], error: ['urgent', 'Không đọc được'], nodata: ['', 'Chưa có dữ liệu'] };
  function pill(status) {
    var p = PILL[status] || PILL.todo;
    return '<span class="adm-brokers__pill' + (p[0] ? ' adm-brokers__pill--' + p[0] : '') + '">' + esc(p[1]) + '</span>';
  }
  function taskRow(task, mark, index, broker) {
    task = task || {}; mark = mark || { status: 'todo' };
    var done = mark.status === 'done', info = broker ? (task.broker_how || task.how || '') : (task.how || '');
    if (done) info = num(mark.count) + (task.unit ? ' ' + task.unit : '') + (mark.first_at ? ' · lần đầu ' + (broker && broker.date ? broker.date(mark.first_at) : '') : '');
    else if (mark.status === 'unmeasured') info = task.how || 'Không có dấu vết trong dữ liệu bot';
    var manual = !broker && task.manual ? '<span class="adm-pilot__manual">' + esc(task.manual) + '</span>' : '';
    var action = broker && !done && task.action_label ? '<span class="pb-act">' + esc(task.action_label) + ' ›</span>' : '';
    var tag = done ? icon('check', 16) : index + 1;
    var inner = '<span class="adm-pilot__code" aria-hidden="true">' + tag + '</span><span class="adm-pilot__tt"><b>' + esc(broker ? (task.broker_label || task.label) : task.label) + '</b><span>' + esc(info) + '</span>' + action + manual + '</span>' + pill(mark.status);
    if (!broker || done || !task.action) return '<div class="adm-pilot__task" data-task="' + esc(task.code) + '">' + inner + '</div>';
    if (task.action === 'bot' || task.action === 'startgroup') return '<button type="button" class="adm-pilot__task pb-task" data-pilot-action="' + esc(task.action) + '">' + inner + '</button>';
    return '<a class="adm-pilot__task pb-task" href="' + root.TrueNestUI3.href(task.action) + '" data-go="' + esc(task.action) + '">' + inner + '</a>';
  }
  var rows = '';
  for (var i = 0; i < 5; i++) rows += '<div class="adm-brokers__skel">' + UI.sb('44px', 44, 'border-radius:50%;flex:none') + '<span style="flex:1">' + UI.sb((50 + i * 13 % 30) + '%', 14) + UI.sb((70 - i * 9 % 25) + '%', 10, 'margin-top:8px') + '</span>' + UI.sb('36px', 22) + '</div>';
  var skeleton = UI.skWrap('<div class="adm-brokers__tiles">' + [0, 1].map(function () { return '<div class="adm-brokers__tile">' + UI.sb('60%', 12) + UI.sb('40%', 28, 'margin-top:8px') + '</div>'; }).join('') + '</div><div class="adm-brokers__card" style="margin-top:12px">' + rows + '</div>');
  root.PilotRows3 = { tile: tile, pill: pill, taskRow: taskRow, skeleton: skeleton, skeletonRows: rows };
})(window);
