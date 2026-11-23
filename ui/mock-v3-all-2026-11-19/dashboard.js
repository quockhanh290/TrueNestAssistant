/* DASHBOARD: hai phuong an bo cuc (A: o so lieu + vanh; B: so lon + cot + pheu). So lieu la GIA tru so can (that tu data.js). */
(function () {
  var K = window.K, L = K.L, S = K.S, ic = K.ic, fk = K.fk;
  function tile(icn, acc, label, v, d, dk, spark, w) {
    return '<div class="tile"><span class="tile__l"><span class="tile__ic" style="background:var(--acc-' + acc + '-soft);color:var(--acc-' + acc + ')">' + ic(icn) + '</span>' + label + '</span><span class="tile__v">' + fk(v) + '</span>' +
      '<span class="tile__r"><span class="tile__d ' + dk + '">' + fk(d) + '</span><span class="tile__w">' + w + '</span></span>' +
      (spark ? '<svg class="spark c-' + acc + '" viewBox="0 0 100 30" preserveAspectRatio="none" aria-hidden="true"><path class="area" d="M0 30L0 22 17 18 33 20 50 11 67 14 83 6 100 9 100 30z"/><path d="M0 22L17 18 33 20 50 11 67 14 83 6 100 9"/></svg>' : '') + '</div>';
  }
  function donut() {
    var C = 326.7, seg = [['open', 6, 'Còn trống'], ['soon', 1, 'Sắp trống'], ['attn', 1, 'Cần chú ý'], ['rented', 1, 'Đã thuê']], cum = 0, h = '<svg viewBox="0 0 124 124" aria-hidden="true"><circle class="trk" cx="62" cy="62" r="52"/>';
    seg.forEach(function (s) { var len = C * s[1] / 9; h += '<circle class="sg-' + s[0] + '" cx="62" cy="62" r="52" stroke-dasharray="' + (len - 3).toFixed(1) + ' ' + (C - len + 3).toFixed(1) + '" stroke-dashoffset="' + (-cum).toFixed(1) + '"/>'; cum += len; });
    h += '</svg>';
    return '<div class="card donut"><div class="donut__w">' + h + '<div class="donut__c"><b>9</b><span>căn</span></div></div><div class="leg">' +
      seg.map(function (s) { return '<div><i class="dot' + (s[0] === 'open' ? '' : s[0] === 'soon' ? ' dot--soon' : s[0] === 'rented' ? ' dot--rented' : ' dot--attn') + '"></i>' + s[2] + '<b>' + s[1] + '</b></div>'; }).join('') + '</div></div>';
  }
  function today() {
    return K.grp([
      '<button class="gr"><span class="num" style="width:52px;font-size:17px;flex:none">' + fk('14:30') + '</span><span class="gr__b"><span class="gr__l1"><b>Xem căn ' + K.name(L[5]) + '</b></span><span class="gr__l2"><span>' + fk('Anh Minh') + ' đã xác nhận</span></span></span>' + ic('i-chevron', 'chev') + '</button>',
      '<button class="gr"><span class="num" style="width:52px;font-size:17px;flex:none">' + fk('17:00') + '</span><span class="gr__b"><span class="gr__l1"><b>Xem căn ' + K.name(L[3]) + '</b></span><span class="gr__l2"><span>' + fk('Chị Hoa') + ' đã xác nhận</span></span></span>' + ic('i-chevron', 'chev') + '</button>',
      '<button class="gr"><span class="tile__ic" style="background:var(--st-urgent-soft);color:var(--b-urgent);width:40px;height:40px;border-radius:12px;display:grid;place-items:center;flex:none">' + ic('i-clock') + '</span><span class="gr__b"><span class="gr__l1"><b>2 căn đăng quá 14 ngày</b></span><span class="gr__l2"><span>Xác nhận còn trống hay đã thuê</span></span></span>' + ic('i-chevron', 'chev') + '</button>']);
  }
  var SEG = '<div style="padding:10px 16px 0"><div class="seg"><button>Hôm nay</button><button class="on">7 ngày</button><button>30 ngày</button></div></div>';

  S.dA = function () {
    var b = K.hd('Dashboard', 'Tuần 13-19/11') + SEG +
      '<div class="tiles">' + tile('x-building', 'blue', 'Căn đang đăng', 8, '+2', 'up', true, 'so với tuần trước') + tile('x-users', 'orange', 'Khách cần căn', 7, '+1', 'up', true, 'tuần này') +
      tile('i-calendar', 'purple', 'Lịch xem', 5, '-1', 'dn', false, '3 chờ chốt') + tile('y-money', 'green', 'Phí đã chốt', '10.2M', '+5.1M', 'up', false, 'tháng 11') + '</div>' +
      K.sec('Trạng thái căn') + donut() + K.sec('Hôm nay') + today() +
      '<div style="padding:14px 16px 0"><button class="bbtn" style="width:100%">Xử lý 2 việc hôm nay</button></div><p class="dfoot">Số căn lấy từ kho thật; các số còn lại là số mẫu để duyệt bố cục.</p>';
    return { t: 'Dashboard', l: K.back, b: b };
  };

  S.dB = function () {
    var cols = [['T5', 2], ['T6', 4], ['T7', 3], ['CN', 5], ['T2', 2], ['T3', 3], ['T4', 5]], max = 5;
    var b = K.hd('Dashboard', 'Tháng 11 · cập nhật 19/11') +
      '<div class="hero"><span class="tile__l">Phí môi giới đã chốt</span><div class="hero__v"><span class="big">' + fk('10.2M') + '</span><span class="tile__d up">' + fk('+5.1M') + '</span></div><small>2 căn · 30% tiền thuê tháng đầu</small>' +
      '<svg class="spark c-green" viewBox="0 0 100 30" preserveAspectRatio="none" style="height:44px" aria-hidden="true"><path class="area" d="M0 30L0 26 20 24 40 20 60 17 80 9 100 5 100 30z"/><path d="M0 26L20 24 40 20 60 17 80 9 100 5"/></svg></div>' +
      K.sec('Lịch xem 7 ngày') + '<div class="card"><div class="bars">' + cols.map(function (c, i) { return '<div class="bars__c' + (i === 6 ? ' on' : '') + '"><b>' + fk(c[1]) + '</b><i style="height:' + Math.round(c[1] / max * 80) + 'px"></i><span>' + c[0] + '</span></div>'; }).join('') + '</div></div>' +
      K.sec('Từ gửi căn tới chốt') + '<div class="card"><div class="funnel">' + [['Gửi căn', 12, 100], ['Khách mở', 9, 75], ['Đặt lịch', 5, 42], ['Chốt', 2, 17]].map(function (f) { return '<div><span>' + f[0] + '</span><i style="width:' + f[2] + '%"></i><b>' + fk(f[1]) + '</b></div>'; }).join('') + '</div></div>' +
      K.sec('Căn được xem nhiều') + '<div class="card">' + [1, 3, 5].map(function (i, n) { return '<div class="rank"><span class="mono">' + (n + 1) + '</span><span class="n">' + K.name(L[i]) + '</span><b>' + fk([9, 6, 4][n]) + '</b></div>'; }).join('') + '</div>' +
      K.sec('Hôm nay', 'Lịch xem') + today();
    return { t: 'Dashboard', l: K.back, b: b };
  };

  S.dEmpty = function () {
    return { t: 'Dashboard', l: K.back, b: K.hd('Dashboard', 'Tuần này') + SEG + K.state('x-chart', 'Chưa có số liệu', 'Gửi tin căn đầu tiên cho bot, số liệu hiện ở đây sau 1 ngày.', 'Đăng căn đầu tiên') };
  };
})();
