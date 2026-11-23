/* Loai FORM: 9 man dai dien. */
(function () {
  var K = window.K, L = K.L, S = K.S, ic = K.ic, fk = K.fk;
  var G = function (h, t) { return '<div class="fgrp">' + (t ? '<h4>' + t + '</h4>' : '') + h + '</div>'; };
  var AREAS = ['Sơn Trà', 'Ngũ Hành Sơn', 'Hải Châu', 'Cẩm Lệ', 'Thanh Khê', 'Liên Chiểu'];
  var AMEN = ['Hồ bơi', 'Phòng gym', 'Thang máy', 'Bãi xe', 'Ban công', 'Wifi', 'Dọn phòng', 'An ninh 24/7'];
  var LOAI = ['Căn hộ', 'Nhà phố', 'Studio', 'Biệt thự'];

  function listingForm(l, o) {
    o = o || {};
    var v = function (x) { return l ? x : ''; };
    var h = (o.dirty ? '<div class="hint">' + ic('i-alert') + '<span>Có thay đổi chưa lưu. Đóng app sẽ hỏi lại.</span></div>' : '');
    h += G(K.photos(l ? [1, 0] : [], true) + '<small class="hint0">Ảnh đầu là ảnh bìa. Tối đa 20 ảnh.</small>', 'Ảnh');
    h += G(K.fld('Giá thuê', v('17.500.000'), { req: 1, num: 1, suf: '₫/tháng', ph: '12.500.000', err: o.err && 'Nhập giá thuê, ví dụ 12.500.000' }) +
      K.chips('Loại nhà', LOAI, [0]) + K.step('Phòng ngủ', l ? 2 : 1, 'i-bed') + K.step('Phòng tắm', l ? 2 : 1, 'i-bath') +
      K.fld('Diện tích', v('70'), { num: 1, suf: 'm²', ph: '60' }), 'Thông tin chính');
    h += G(K.fld('Đường', v('An Dương Vương'), { pre: 'Đường', ph: 'Tên đường', err: o.err && 'Chưa có đường hoặc khu vực' }) + K.chips('Quận', AREAS, [l ? 1 : -1]), 'Vị trí');
    h += G(K.fld('Tiền cọc', v('1 tháng'), { ph: '1 tháng' }) + K.fld('Thuê tối thiểu', v('6 tháng'), { ph: '6 tháng' }) +
      K.fld('Phí quản lý', v('2.000.000'), { num: 1, suf: '₫/tháng', hint: 'Để trống nếu không có' }), 'Chi phí');
    h += G(K.chips('Tiện ích', AMEN, l ? [0, 1, 2, 3] : [], true), 'Tiện ích');
    h += G(K.fld('Mô tả', v('Căn góc, view biển, nội thất đầy đủ. Gần cầu Rồng.'), { area: 1, rows: 3, ph: 'Mô tả ngắn cho khách' }) +
      '<button class="bbtn bbtn--in bbtn--plain" style="width:100%">' + ic('y-refresh') + 'Lấy từ tin gốc</button>', 'Mô tả');
    return h;
  }
  S.fListingNew = function () { return { t: 'Đăng căn mới', b: listingForm(null), a: [['Đăng căn'], ['Lưu nháp', 1]] }; };
  S.fListingEdit = function () { return { t: 'Sửa căn', b: listingForm(L[1], { dirty: 1 }), a: [['Lưu thay đổi'], ['Huỷ', 1]] }; };
  S.fListingErr = function () {
    return { t: 'Đăng căn mới', b: '<div class="hint" style="color:var(--b-urgent)">' + ic('i-alert') + '<span><b>Còn 2 chỗ cần điền</b> trước khi đăng căn.</span></div>' + listingForm(null, { err: 1 }), a: [['Đăng căn'], ['Lưu nháp', 1]] };
  };

  function clientForm(c) {
    var v = function (x) { return c ? x : ''; };
    return G(K.fld('Tên khách', v('Chị Lan'), { req: 1, ph: 'Tên gọi' }) + K.fld('Telegram', v('@lan.nguyen'), { ph: '@tên hoặc số điện thoại' }) +
      K.fld('Ngân sách tối đa', v('18.000.000'), { req: 1, num: 1, suf: '₫/tháng' }), 'Liên hệ và ngân sách') +
      G(K.chips('Số phòng ngủ', ['Studio', '1PN', '2PN', '3PN+'], [c ? 2 : 1]) + K.chips('Khu vực', AREAS, c ? [1] : [0], true) +
        K.fld('Dọn vào từ', v('01/12/2026'), { ph: 'dd/mm/yyyy' }), 'Nhu cầu') +
      K.rows([K.swt('Có thú cưng', 'Chỉ gợi ý căn cho phép nuôi', false, 'i-paw'), K.swt('Cần nội thất đầy đủ', '', true, 'i-sofa')]) +
      G(K.fld('Ghi chú', v('Đi làm ở Sơn Trà, thích tầng cao. Hẹn xem cuối tuần.'), { area: 1, rows: 3, ph: 'Ghi chú riêng' }), 'Ghi chú') +
      (c ? K.rows([K.link('i-trash', 'Xoá khách này', '', 'Xoá cả lịch sử gửi căn. Có hỏi lại trước khi xoá.', { acc: 'red' })]) : '');
  }
  S.fClientNew = function () { return { t: 'Thêm khách', b: clientForm(null), a: [['Lưu khách']] }; };
  S.fClientEdit = function () { return { t: 'Sửa khách', b: clientForm(1), a: [['Lưu thay đổi'], ['Huỷ', 1]] }; };

  S.fViewingNew = function () {
    var b = G('<div class="fld"><span class="fld__l">Căn xem</span></div>' + K.lst([K.lrow(1, { l3: 'Chọn căn khác', side: '' })]).replace('class="lst"', 'class="lst" style="margin:0"'), 'Căn') +
      G('<div class="grp" style="margin:0;box-shadow:none;background:none">' + K.crow(K.CL[1], null, '', 'Đổi') + '</div>', 'Khách đi xem') +
      G('<div class="days"><span class="day"><small>T5</small><b>20</b></span><span class="day on"><small>T6</small><b>21</b></span><span class="day"><small>T7</small><b>22</b></span><span class="day"><small>CN</small><b>23</b></span><span class="day"><small>T2</small><b>24</b></span><span class="day"><small>T3</small><b>25</b></span></div>' +
        '<div class="slots"><span class="slot off">9:00<small>chủ nhà bận</small></span><span class="slot">10:00<small>rảnh</small></span><span class="slot on">14:30<small>chọn</small></span><span class="slot">15:30<small>rảnh</small></span><span class="slot">17:00<small>rảnh</small></span><span class="slot off">18:00<small>khách bận</small></span></div>', 'Ngày và giờ xem') +
      G(K.fld('Ghi chú', 'Chủ nhà gặp ở sảnh, mang theo CCCD.', { area: 1, rows: 2 }), 'Ghi chú') +
      K.note('Thông tin liên hệ của khách chỉ mở khi cả hai bên chốt giờ.', 'i-lock');
    return { t: 'Đặt lịch xem', b: b, a: [['Đặt lịch xem']] };
  };

  S.fDealNew = function () {
    var b = G(K.lst([K.lrow(1, { l3: 'Căn chốt', side: '' })]).replace('class="lst"', 'class="lst" style="margin:0"'), 'Căn') +
      G('<div class="grp" style="margin:0;box-shadow:none;background:none">' + K.crow(K.CL[1], null, '', 'Đổi') + '</div>', 'Khách thuê') +
      G(K.fld('Giá chốt', '17.000.000', { req: 1, num: 1, suf: '₫/tháng', hint: 'Giá niêm yết 17.5M ₫' }) +
        K.fld('Ngày dọn vào', '01/12/2026', {}) + K.chips('Thời hạn thuê', ['6 tháng', '12 tháng', '24 tháng'], [1]), 'Điều khoản') +
      '<div class="pcard"><p>Phí môi giới 30% tiền thuê tháng đầu</p><span class="big">5.1M ₫</span><p>17M ₫ × 30% · chốt lúc ghi nhận, sửa được trong 7 ngày</p></div>' +
      K.rows([K.swt('Báo cho chủ nhà', 'Gửi tin xác nhận qua bot', true, 'i-message')]);
    return { t: 'Ghi nhận chốt', b: b, a: [['Ghi nhận chốt']] };
  };

  S.fProfileEdit = function () {
    var b = '<div style="display:flex;flex-direction:column;align-items:center;gap:6px;padding:16px 0 0"><span class="av" style="width:84px;height:84px;font-size:32px">KD</span><button class="pill">' + ic('y-camera') + 'Đổi ảnh</button></div>' +
      G(K.fld('Tên hiển thị', 'Kevin Do', { req: 1 }) + K.fld('Số điện thoại', '09xx xxx 123', { num: 1, hint: 'Hiện cho khách khi họ chốt lịch xem' }) +
        K.fld('Zalo', '', { ph: 'Số Zalo nếu khác' }), 'Thông tin') +
      G(K.chips('Khu vực hoạt động', AREAS, [0, 1, 2], true), 'Khu vực') +
      G(K.fld('Giới thiệu', 'Môi giới căn hộ ven biển Đà Nẵng, 6 năm kinh nghiệm.', { area: 1, rows: 3 }), 'Giới thiệu');
    return { t: 'Sửa hồ sơ', b: b, a: [['Lưu hồ sơ'], ['Huỷ', 1]] };
  };

  S.fTplNew = function () {
    var vars = ['{tên khách}', '{địa chỉ}', '{giá}', '{giờ xem}'];
    var b = G(K.fld('Tên mẫu', 'Gửi căn cho khách', { req: 1 }) + K.chips('Dùng cho', ['Gửi căn', 'Nhắc xem', 'Hỏi lại', 'Cảm ơn'], [0]), 'Mẫu') +
      G('<div class="fld"><span class="fld__l">Chèn biến</span><div class="chips">' + vars.map(function (x) { return '<button class="pill">' + x + '</button>'; }).join('') + '</div></div>' +
        K.fld('Nội dung', 'Chào {tên khách}, em gửi chị căn {địa chỉ}, giá {giá}. Chị muốn xem lúc nào ạ?', { area: 1, rows: 5 }), 'Nội dung') +
      '<div class="msg"><div class="msg__h"><span>Xem trước</span><span>tiếng Việt</span></div>Chào chị Lan, em gửi chị căn Đường An Dương Vương, giá 17.5M ₫. Chị muốn xem lúc nào ạ?</div>' +
      K.note('Màn này dùng cho cả Tạo mẫu mới và Sửa mẫu; khi sửa, thêm dòng "Xoá mẫu" cuối trang.', 'i-doc');
    return { t: 'Mẫu tin nhắn mới', b: b, a: [['Lưu mẫu']] };
  };
})();
