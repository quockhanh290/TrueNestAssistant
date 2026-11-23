/* Loai CONG CU: 7 man. */
(function () {
  var K = window.K, L = K.L, S = K.S, ic = K.ic, fk = K.fk;
  var G = function (h, t) { return '<div class="fgrp">' + (t ? '<h4>' + t + '</h4>' : '') + h + '</div>'; };
  var TPL = [['Gửi căn cho khách', 'Chào {tên khách}, em gửi chị căn {địa chỉ}...', 'vi · en', 'i-send'], ['Nhắc lịch xem', 'Mai {giờ xem} mình xem căn {địa chỉ} nhé...', 'vi · en', 'i-calendar'], ['Hỏi còn trống không', 'Căn {địa chỉ} còn trống không ạ?', 'vi', 'i-message'], ['Cảm ơn sau khi xem', 'Cảm ơn chị đã đi xem căn hôm nay...', 'vi · en', 'i-heart']];

  S.tTools = function () {
    var b = K.hd('Công cụ') + K.sec('Gửi và đăng') + K.rows([K.link('y-mega', 'Marketing', '', 'Đăng căn lên Facebook, Zalo', { acc: 'orange' }), K.link('y-tpl', 'Mẫu tin nhắn', fk('4 mẫu'), 'Lời nhắn gửi khách', { acc: 'blue' }), K.link('i-share', 'Căn đã gửi', fk('12'), 'Theo dõi khách đã xem', { acc: 'green' })]) +
      K.sec('Liên môi giới') + K.rows([K.link('y-swap', 'Hỏi căn môi giới khác', fk('3 mới'), 'Xin coi căn qua TrueNest', { acc: 'purple' }), K.link('i-sparkle', 'Kho căn chung', '', 'Căn đã duyệt, giá thấp nhất', { acc: 'teal' })]);
    return { t: 'Công cụ', l: K.back, b: b };
  };

  S.tMarketing = function () {
    var b = K.hd('Marketing', 'Chọn căn để tạo bài đăng') + '<div class="fchips" style="padding-top:12px"><span class="pill on">Tất cả<em>8</em></span><span class="pill">Chưa đăng<em>5</em></span><span class="pill">Đã đăng<em>3</em></span></div>' +
      K.lst([K.lrow(1, { l3: 'Chưa đăng bài' }), K.lrow(3, { l3: 'Đã đăng 17/11' }), K.lrow(5, { l3: 'Chưa đăng bài' }), K.lrow(6, { l3: 'Chưa đăng bài' })]);
    return { t: 'Marketing', b: b, a: [['Tạo bài đăng cho 2 căn']] };
  };

  S.tTpls = function () {
    var b = '<div class="srch"><div class="field">' + ic('x-search') + 'Tìm mẫu</div><button class="addbtn" aria-label="Mẫu mới">' + ic('x-plus') + '</button></div><div class="grp">' +
      TPL.map(function (t) { return '<button class="gr"><span class="ri" style="width:40px;height:40px;border-radius:12px;background:var(--b-surface-2);display:grid;place-items:center;flex:none">' + ic(t[3]) + '</span><span class="gr__b"><span class="gr__l1"><b>' + t[0] + '</b><span class="mono">' + t[2] + '</span></span><span class="gr__l2"><span style="white-space:nowrap;overflow:hidden;text-overflow:ellipsis;display:block;max-width:230px">' + t[1] + '</span></span></span></button>'; }).join('') + '</div>' +
      K.note('Mẫu có sẵn là mặc định, sửa được. Chạm một mẫu để xem và sửa.', 'i-doc');
    return { t: 'Mẫu tin nhắn', b: b };
  };
  S.tTplsEmpty = function () {
    return { t: 'Mẫu tin nhắn', b: K.state('y-tpl', 'Chưa có mẫu nào', 'Tạo mẫu để gửi căn cho khách nhanh hơn, chỉ cần điền biến.', 'Tạo mẫu đầu tiên') };
  };

  S.tTplKey = function () {
    var b = K.hd('Gửi căn cho khách', 'Dùng cho: gửi căn') + '<div style="padding:12px 16px 0">' + K.seg('Ngôn ngữ khách', ['Tiếng Việt', 'English', '한국어'], 1) + '</div>' +
      '<div class="msg"><div class="msg__h"><span>Xem trước</span><span>English</span></div>Hi <span class="var">{tên khách}</span>, here is a 2-bed apartment at <span class="var">{địa chỉ}</span>, <span class="var">{giá}</span>/month. When would you like to view it?</div>' +
      G('<div class="chips" style="padding-top:8px">' + ['{tên khách}', '{địa chỉ}', '{giá}', '{giờ xem}'].map(function (x) { return '<span class="bdg">' + x + '</span>'; }).join('') + '</div><small class="fld__l" style="display:block;margin-top:6px">Biến sẽ được bot điền khi gửi.</small>', 'Biến dùng trong mẫu') +
      K.rows([K.link('i-trash', 'Xoá mẫu', '', 'Mẫu có sẵn chỉ khôi phục được, không xoá', { acc: 'red' })]);
    return { t: 'Mẫu', b: b, a: [['Sửa mẫu'], ['Sao chép', 1, 'y-copy']] };
  };

  S.tPost = function () {
    var l = L[1];
    var b = K.hd('Bài đăng', K.name(l)) + G(K.photos([1, 0, 3, 5], false), 'Chọn ảnh (4/10)') +
      G(K.chips('Kênh', ['Facebook', 'Zalo', 'Nhóm Telegram'], [0, 1], true) + K.seg('Ngôn ngữ', ['Tiếng Việt', 'English'], 0), 'Đăng ở đâu') +
      '<div class="msg"><div class="msg__h"><span>Xem trước</span><span>Facebook</span></div>🏠 Cho thuê căn hộ 2PN · An Dương Vương\n💰 17.5M ₫/tháng · cọc 1 tháng · thuê tối thiểu 6 tháng\n📍 Ngũ Hành Sơn · 70 m² · nội thất đầy đủ\n☎ Kevin · 09xx xxx 123</div>' +
      K.note('Ảnh đầu tiên làm ảnh bìa. Số điện thoại lấy từ Cài đặt bài đăng.', 'i-doc');
    return { t: 'Đăng căn', b: b, a: [['Sao chép bài đăng', 0, 'y-copy'], ['Chia sẻ', 1, 'i-share']] };
  };

  S.tReview = function () {
    var b = K.hd('Xem lại trước khi gửi', '3 căn cho 1 khách') + K.sec('Gửi cho') + K.grp([K.crow(K.CL[1], null, '', 'Telegram')]) +
      K.sec('3 căn sẽ gửi') + K.lst([K.lrow(2, { l3: 'Hợp ngân sách' }), K.lrow(6, { l3: 'Hợp ngân sách' }), K.lrow(7, { l3: 'Hợp ngân sách' })]) +
      '<div class="msg"><div class="msg__h"><span>Lời nhắn</span><button class="pill" style="height:28px">' + ic('x-edit') + 'Sửa</button></div>Chào anh Minh, em gửi anh 3 căn 1PN ở Sơn Trà và Hải Châu. Anh bấm xem từng căn nhé.</div>' +
      K.note('Khách chỉ thấy số điện thoại của bạn sau khi chốt lịch xem.', 'i-lock');
    return { t: 'Gửi cho khách', b: b, a: [['Gửi cho Anh Minh', 0, 'x-send'], ['Quay lại chọn', 1]] };
  };
})();
