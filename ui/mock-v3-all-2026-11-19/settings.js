/* Loai CAI DAT va HO SO: 9 man. */
(function () {
  var K = window.K, L = K.L, S = K.S, ic = K.ic, fk = K.fk;
  var G = function (h, t) { return '<div class="fgrp">' + (t ? '<h4>' + t + '</h4>' : '') + h + '</div>'; };
  var PAL = [['cl', 'Claude kem cam', 'Nút cam đất sét (mặc định)'], ['clm', 'Claude kem mực', 'Nút đen, cam chỉ làm nhấn'], ['clo', 'Claude olive', 'Nút ô-liu'], ['clb', 'Claude xanh khói', 'Nút xanh khói']];
  var LST = [['chat', 'Dòng ảnh nhỏ', 'Ảnh vuông 48px, ba hàng chữ (hiện tại)'], ['dense', 'Dày hơn', 'Gọn, thấy nhiều căn hơn'], ['luoi', 'Lưới 2 cột', 'Ảnh to, vài chữ'], ['anh', 'Thẻ ảnh lớn', 'Ảnh rộng, giá nổi bật']];

  S.sSettings = function () {
    var b = K.hd('Cài đặt') +
      K.sec('Bộ màu') + '<div class="grp">' + PAL.map(function (p) {
        return '<button class="opt" data-pal="' + p[0] + '"><span class="sw sw-' + p[0] + '"><i></i><i></i></span><span><b>' + p[1] + '</b><small>' + p[2] + '</small></span><span class="rad"></span></button>'; }).join('') + '</div>' +
      K.note('Sáng hoặc tối vẫn theo Telegram. Khách thuê luôn thấy bộ mặc định.', 'i-globe') +
      K.sec('Kiểu danh sách căn') + '<div class="grp">' + LST.map(function (p) {
        return '<button class="opt" data-lst="' + p[0] + '"><span><b>' + p[1] + '</b><small>' + p[2] + '</small></span><span class="rad"></span></button>'; }).join('') + '</div>' +
      K.sec('Xem thử') + K.lst([K.lrow(0), K.lrow(1)]) +
      K.sec('Khác') + K.rows([K.link('i-globe', 'Ngôn ngữ', 'Tiếng Việt'), K.link('i-doc', 'Bài đăng', '', 'Chữ ký, ngôn ngữ, ảnh', { acc: 'blue' }), K.link('i-bell', 'Thông báo', '5 bật'), K.link('i-flag', 'Trợ giúp', '')]);
    return { t: 'Cài đặt', l: K.back, b: b };
  };
  S.sSettingsErr = function () {
    return { t: 'Cài đặt', b: K.state('y-wifioff', 'Không tải được cài đặt', 'Kiểm tra mạng rồi thử lại. Lựa chọn của bạn chưa mất.', 'Thử lại') };
  };

  S.sPost = function () {
    var b = G(K.chips('Ngôn ngữ bài đăng', ['Tiếng Việt', 'English', 'Cả hai'], [0]) + K.fld('Chữ ký cuối bài', 'Kevin · 09xx xxx 123 · Zalo', { area: 1, rows: 2 }), 'Nội dung') +
      K.rows([K.swt('Thêm số điện thoại', 'Hiện ở cuối bài đăng', true, 'i-phone'), K.swt('Đóng dấu TrueNest lên ảnh', 'Nhỏ, góc dưới', false, 'i-tag'), K.swt('Tự thêm hashtag khu vực', '#thuecanhodanang', true, 'i-sparkle')]) +
      G(K.chips('Mẫu mặc định', ['Gửi căn', 'Đăng nhóm', 'Ngắn gọn'], [1]), 'Mẫu') +
      '<div class="msg"><div class="msg__h"><span>Xem thử bài đăng</span><span>tiếng Việt</span></div>🏠 Cho thuê căn hộ 2PN · An Dương Vương\n💰 17.5M ₫/tháng · cọc 1 tháng\n📍 Ngũ Hành Sơn · 70 m²\n☎ Kevin · 09xx xxx 123</div>';
    return { t: 'Cài đặt bài đăng', b: b, a: [['Lưu cài đặt']] };
  };

  S.sProfile = function () {
    var b = '<div style="display:flex;align-items:center;gap:14px;padding:14px 16px 0"><span class="av" style="width:64px;height:64px;font-size:24px">KD</span><div><h1 style="font:600 22px/28px var(--f-body)">Kevin Do</h1><span class="mono" style="color:var(--b-ink-2)">09xx xxx 123</span><div style="margin-top:4px">' + K.badge('Gói Free', 'sig') + '</div></div></div>' +
      '<div class="tiles"><div class="tile"><span class="tile__l">Căn đang đăng</span><span class="tile__v">' + fk(8) + '</span></div><div class="tile"><span class="tile__l">Khách đang chăm</span><span class="tile__v">' + fk(7) + '</span></div></div>' +
      K.rows([K.link('y-money', 'Đã chốt tháng này', fk('2 căn'), 'Phí 30%: ' + fk('10.2M ₫'), { acc: 'green' })]) +
      K.sec('Tài khoản') + K.rows([K.link('i-user', 'Sửa hồ sơ', '', 'Tên, số điện thoại, khu vực', { acc: 'blue' }), K.link('i-bell', 'Thông báo', '5 bật', '', { acc: 'orange' }), K.link('y-crown', 'Nâng cấp gói', 'Pro', 'Gửi căn không giới hạn hơn', { acc: 'purple' }), K.link('i-flag', 'Trợ giúp', '', '', { acc: 'teal' })]);
    return { t: 'Hồ sơ', l: K.back, b: b };
  };

  S.sNotif = function () {
    var b = K.sec('Việc cần làm') + K.rows([K.swt('Khách mới và căn hợp', 'Báo khi có khách hợp căn của bạn', true, 'i-user'), K.swt('Lịch xem', 'Nhắc 1 giờ trước và khi khách chốt giờ', true, 'i-calendar'), K.swt('Căn đăng quá 14 ngày', 'Hỏi còn trống hay đã thuê', true, 'i-clock')]) +
      K.sec('Khác') + K.rows([K.swt('Tin cần duyệt', 'Ảnh lạc, tin trùng', true, 'i-alert'), K.swt('Tóm tắt cuối ngày', '20:00 hằng ngày', false, 'i-doc'), K.swt('Tin từ TrueNest', 'Tính năng mới', false, 'i-sparkle')]) +
      G(K.seg('Giờ yên lặng', ['Tắt', '22:00-7:00', 'Tuỳ chọn'], 1), '');
    return { t: 'Thông báo', b: b };
  };
  S.sNotifErr = function () {
    return { t: 'Thông báo', b: '<div class="hint" style="color:var(--b-urgent)">' + ic('i-alert') + '<span><b>Chưa lưu được.</b> Mất mạng, lựa chọn trở về như cũ.</span></div>' + S.sNotif().b.replace(K.sec('Việc cần làm'), K.sec('Việc cần làm')), a: [['Thử lại']] };
  };

  S.sUpgrade = function () {
    var b = K.hd('Nâng cấp gói', 'Bạn đang dùng Free') +
      '<div class="cmp"><div class="plan"><h3>Free</h3><span class="num">0 ₫</span><small>mãi mãi</small><ul><li>' + ic('i-check') + 'Căn không giới hạn</li><li>' + ic('i-check') + 'Gửi căn cho khách</li><li>' + ic('i-check') + 'Mẫu tin nhắn</li></ul></div>' +
      '<div class="plan on"><h3>Pro</h3><span class="num">' + fk('299k ₫') + '</span><small>mỗi tháng</small><ul><li>' + ic('i-check') + 'Mọi thứ của Free</li><li>' + ic('i-check') + 'Tin tài trợ bot khách</li><li>' + ic('i-check') + 'Báo cáo tuần</li><li>' + ic('i-check') + 'Hỗ trợ ưu tiên</li></ul></div></div>' +
      K.note('Thanh toán qua Telegram Stars hoặc chuyển khoản. Huỷ lúc nào cũng được.', 'i-lock');
    return { t: 'Nâng cấp', b: b, a: [['Nâng cấp Pro']] };
  };

  S.sWelcome = function () {
    var b = '<div style="padding:28px 24px 0;text-align:center"><span class="empty__i" style="margin:0 auto 12px;width:72px;height:72px">' + ic('i-home') + '</span><h1 style="font:600 24px/30px var(--f-body);letter-spacing:-.02em">Chào mừng đến TrueNest</h1><p style="font:400 14px/20px var(--f-body);color:var(--b-ink-2);margin-top:6px">Gửi tin căn cho bot, app tự sắp xếp. Ba bước là xong.</p></div>' +
      '<div class="tl">' + [['Gửi tin căn đầu tiên', 'Chuyển tiếp tin Zalo hoặc Facebook cho bot', 1], ['Thêm khách cần căn', 'Ngân sách, khu vực, số phòng', 0], ['Gửi căn hợp cho khách', 'Bot gợi ý, bạn chọn rồi gửi', 0]].map(function (r) {
        return '<div class="tl__r"><span class="tl__d' + (r[2] ? '' : ' tl__d--off') + '"></span><div><b>' + r[0] + '</b><small>' + r[1] + '</small></div></div>'; }).join('') + '</div>';
    return { t: 'TrueNest', l: '', b: b, a: [['Đăng căn đầu tiên'], ['Để sau', 1]] };
  };

  S.sHelp = function () {
    var Q = [['Gửi tin căn cho bot thế nào?', 'Chuyển tiếp thẳng tin có ảnh. Một ảnh trở lên là đăng.'], ['Vì sao căn bị báo trùng?', 'Cùng địa chỉ và ảnh gần giống thì bot hỏi Cập nhật hay Giữ.'], ['Khách thấy số điện thoại khi nào?', 'Sau khi cả hai bên chốt giờ xem.'], ['Phí môi giới tính ra sao?', '30% tiền thuê tháng đầu khi chốt.']];
    var b = K.hd('Trợ giúp') + K.sec('Câu hỏi hay gặp') + '<div class="grp">' + Q.map(function (q, i) {
      return '<div class="opt" style="display:block"><b>' + q[0] + '</b><small style="display:block;margin-top:2px;font-size:13px;line-height:18px">' + q[1] + '</small></div>'; }).join('') + '</div>' +
      K.sec('Cần người trả lời?') + K.rows([K.link('i-message', 'Nhắn đội TrueNest', '', 'Thường trả lời trong 2 giờ', { acc: 'blue' }), K.link('i-doc', 'Hướng dẫn từng bước', '', '', { acc: 'green' })]);
    return { t: 'Trợ giúp', b: b };
  };
})();
