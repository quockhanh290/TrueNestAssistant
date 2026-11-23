/* Loai DANH SACH PHU: 8 man. */
(function () {
  var K = window.K, L = K.L, S = K.S, ic = K.ic, fk = K.fk;
  var G = function (h, t) { return '<div class="fgrp">' + (t ? '<h4>' + t + '</h4>' : '') + h + '</div>'; };
  function tabs(items, on) { return '<div style="padding:10px 16px 0">' + '<div class="seg">' + items.map(function (x, i) { return '<button class="' + (i === on ? 'on' : '') + '">' + x + '</button>'; }).join('') + '</div></div>'; }
  function vrow(time, l, c, kind, label) {
    return '<button class="gr"><span class="num" style="width:52px;font-size:17px;flex:none">' + fk(time) + '</span><span class="gr__b"><span class="gr__l1"><b style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis">' + K.name(L[l]) + '</b></span><span class="gr__l2"><span>' + fk(c) + ' · ' + L[l].bedrooms + 'PN</span>' + K.badge(label, kind) + '</span></span></button>';
  }

  S.lViewings = function () {
    var b = '<div class="srch"><div class="field">' + ic('x-search') + 'Tìm căn, khách</div><button class="addbtn" aria-label="Đặt lịch xem">' + ic('x-plus') + '</button></div>' + tabs(['Sắp tới 3', 'Chờ chốt 2', 'Đã xem'], 0) +
      K.sec('Hôm nay · T4 19/11') + K.grp([vrow('14:30', 5, 'Anh Minh', 'open', 'Đã chốt'), vrow('17:00', 3, 'Chị Hoa', 'open', 'Đã chốt')]) +
      K.sec('Ngày mai · T5 20/11') + K.grp([vrow('10:00', 1, 'Chị Lan', 'soon', 'Chờ khách')]) +
      K.sec('Chờ bạn chốt giờ', 'Xem 2') + K.grp([vrow('3 giờ', 6, 'Anh Tuấn', 'urgent', 'Chọn giờ'), vrow('2 giờ', 2, 'Chị Lan', 'urgent', 'Chọn giờ')]);
    return { t: 'Lịch xem', b: b };
  };
  S.lViewingsEmpty = function () {
    return { t: 'Lịch xem', b: '<div class="srch"><div class="field">' + ic('x-search') + 'Tìm căn, khách</div><button class="addbtn" aria-label="Đặt lịch xem">' + ic('x-plus') + '</button></div>' + tabs(['Sắp tới 0', 'Chờ chốt 0', 'Đã xem'], 0) + K.state('i-calendar', 'Chưa có lịch xem', 'Gửi căn cho khách, họ chọn giờ rảnh rồi bạn chốt ở đây.', 'Gửi căn cho khách') };
  };

  S.lDeals = function () {
    var b = '<div class="tiles"><div class="tile"><span class="tile__l">Chốt tháng 11</span><span class="tile__v">' + fk(2) + '</span><span class="tile__w">căn</span></div><div class="tile"><span class="tile__l">Phí môi giới</span><span class="tile__v">' + fk('10.2M') + '</span><span class="tile__w">₫, 30%</span></div></div>' +
      K.sec('Đã chốt') + K.lst([K.lrow(8, { st: 'rented', l3: fk('Chị Lan') + ' · phí 5.1M ₫', side: fk('12/11') }), K.lrow(4, { st: 'rented', l3: fk('Anh Minh') + ' · phí 4.65M ₫', side: fk('05/11') })]) +
      K.sec('Chờ thu phí') + K.lst([K.lrow(7, { st: 'soon', l3: fk('Chị Hoa') + ' · phí 3.75M ₫', side: fk('3 ngày') })]);
    return { t: 'Đã chốt', b: b };
  };

  S.lDeal = function () {
    var b = K.sec('Căn') + K.lst([K.lrow(8, { st: 'rented', l3: 'Đã thuê 12/11', side: '' })]) + K.sec('Khách thuê') + K.grp([K.crow(K.CL[0], '2PN · dọn vào 01/12', '', '')]) +
      '<div class="pcard"><p>Phí môi giới 30% tháng đầu</p><span class="big">' + fk('7.2M ₫') + '</span><p>24M ₫ × 30% · chưa thu</p></div>' +
      '<div class="tl">' + [['Chốt thuê', '12/11 · giá 24M ₫/tháng', 1], ['Thu phí', 'Chờ khách chuyển khoản', 0], ['Dọn vào', '01/12/2026', 0]].map(function (r) { return '<div class="tl__r"><span class="tl__d' + (r[2] ? '' : ' tl__d--off') + '"></span><div><b>' + r[0] + '</b><small>' + fk(r[1]) + '</small></div></div>'; }).join('') + '</div>' +
      K.rows([K.link('x-edit', 'Sửa điều khoản', '', '', { acc: 'blue' })]);
    return { t: 'Chi tiết chốt', b: b, a: [['Đã thu phí']] };
  };

  S.lShares = function () {
    var rows = [[K.CL[1], '3 căn', 'Đã xem 2/3', 'open', '2 giờ'], [K.CL[0], '5 căn', 'Chưa mở', 'soon', '1 ngày'], [K.CL[2], '2 căn', 'Đã đặt lịch', 'open', '3 ngày'], [K.CL[3], '4 căn', 'Hết hạn', 'rented', '6 ngày']];
    var b = tabs(['Tất cả 12', 'Đang mở 7', 'Hết hạn'], 0) + '<div class="grp" style="margin-top:12px">' + rows.map(function (r) {
      return '<button class="gr">' + K.avatar(r[0].c, r[0].col) + '<span class="gr__b"><span class="gr__l1"><b>' + fk(r[0].n) + '</b><span class="mono">' + fk(r[4]) + '</span></span><span class="gr__l2"><span>' + fk(r[1]) + '</span>' + K.badge(fk(r[2]), r[3]) + '</span></span></button>'; }).join('') + '</div>' +
      K.note('Mỗi dòng là một lần gửi. Chạm để xem khách đã xem căn nào.', 'i-share');
    return { t: 'Căn đã gửi', b: b };
  };

  S.lXb = function () {
    var rows = [[1, 'Môi giới Hà', 'Đang chờ', 'soon', '40 phút'], [3, 'Môi giới Phong', 'Đã đồng ý', 'open', '1 giờ'], [6, 'Môi giới Nga', 'Từ chối', 'rented', '2 ngày']];
    var b = K.hd('Liên môi giới', 'Bạn xin coi căn của người khác') + tabs(['Tôi gửi 3', 'Gửi tới tôi 1'], 0) + K.lst(rows.map(function (r) { return K.lrow(r[0], { st: r[3], l3: fk(r[1]) + ' · ' + r[2], side: fk(r[4]) }); })) +
      K.note('Số điện thoại hai bên mở sau khi môi giới kia đồng ý.', 'i-lock');
    return { t: 'Liên môi giới', b: b };
  };
  S.lXbDetail = function () {
    var b = K.sec('Căn') + K.lst([K.lrow(3, { st: 'open', l3: 'Của ' + fk('Môi giới Phong'), side: '' })]) +
      '<div class="tl">' + [['Bạn gửi yêu cầu', '19/11 · 09:10 · khách Anh Minh', 1], ['Môi giới Phong đồng ý', '19/11 · 10:05', 1], ['Mở số điện thoại', 'Hiện sau khi bạn bấm Nhắn môi giới', 0]].map(function (r) { return '<div class="tl__r"><span class="tl__d' + (r[2] ? '' : ' tl__d--off') + '"></span><div><b>' + r[0] + '</b><small>' + fk(r[1]) + '</small></div></div>'; }).join('') + '</div>' +
      '<div class="msg"><div class="msg__h"><span>Tin bạn gửi</span></div>Chào anh Phong, khách em muốn xem căn Sơn Trà 2PN 20M ₫. Chiều thứ Sáu anh rảnh không?</div>';
    return { t: 'Yêu cầu xem căn', b: b, a: [['Nhắn môi giới Phong']] };
  };

  S.lPick = function () {
    var b = K.hd('Chọn giờ xem', K.name(L[5])) + '<div class="grp" style="margin-top:10px">' + K.crow(K.CL[1], 'Chọn 2 khung rảnh', '', '') + '</div>' +
      G('<div class="days"><span class="day"><small>T5</small><b>20</b></span><span class="day on"><small>T6</small><b>21</b></span><span class="day"><small>T7</small><b>22</b></span><span class="day"><small>CN</small><b>23</b></span><span class="day"><small>T2</small><b>24</b></span></div>' +
        '<div class="slots"><span class="slot">9:00<small>khách rảnh</small></span><span class="slot on">14:30<small>khách rảnh</small></span><span class="slot">15:30<small>khách rảnh</small></span><span class="slot off">17:00<small>bạn bận</small></span><span class="slot">18:00<small>khách rảnh</small></span><span class="slot off">19:00<small>quá giờ</small></span></div>', 'Khung giờ chung') +
      K.note('Khách chỉ chọn giờ rảnh. Khi bạn chốt, số điện thoại hai bên mở ra.', 'i-lock');
    return { t: 'Chọn giờ', b: b, a: [['Chốt giờ T6 21/11 14:30'], ['Nhờ khách chọn lại', 1]] };
  };
})();
