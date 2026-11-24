/* Mau v3 cho ADMIN + man v2 con lai (23/11/2026). Dung kit.js cua mock-v3-all. Anh/van ban can lay tu data.js (RID); ten MG, so lieu, gio la GIA.
   Mau chi qua token (var(--b-*)), khong ma hex. */
(function () {
  var K = window.K, L = K.L, S = K.S, ic = K.ic, fk = K.fk, esc = function (x) { return x; };
  var ph = function (i, k) { return K.img(L[i].photos[k % L[i].photos.length]); };
  var G = function (h, t) { return '<div class="fgrp">' + (t ? '<h4>' + t + '</h4>' : '') + h + '</div>'; };
  var num = function (n, w) { return '<span class="num">' + n + (w ? '<small>' + w + '</small>' : '') + '</span>'; };
  var tile = function (l, v, w) { return '<div class="tile"><span class="tile__l">' + l + '</span><span class="tile__v">' + fk(v) + '</span>' + (w ? '<span class="tile__w">' + w + '</span>' : '') + '</div>'; };
  var bars = function (vals, labels, hi) {
    var mx = Math.max.apply(null, vals) || 1;
    return '<div class="abars">' + vals.map(function (v, i) { return '<span class="abar' + (i === hi ? ' abar--hi' : '') + '"><i style="height:' + Math.max(4, Math.round(v / mx * 100)) + '%"></i><b>' + fk(v) + '</b><em>' + labels[i] + '</em></span>'; }).join('') + '</div>';
  };
  var tabs = function (items, on) { return '<div class="tabs3"><div class="seg">' + items.map(function (x, i) { return '<button class="' + (i === on ? 'on' : '') + '">' + x + '</button>'; }).join('') + '</div></div>'; };
  var skel = function (n) { var h = ''; for (var i = 0; i < n; i++) h += '<div class="sk"><i class="sk__a"></i><span><i class="sk__l"></i><i class="sk__s"></i></span></div>'; return '<div class="grp">' + h + '</div>'; };
  var A3 = [['Bỏ qua', 1], ['Khác căn', 1], ['Cùng căn']];   // nut day: 3 nut, Bo qua hep (Khanh duyet 21/11)

  /* ---------- 1. Quan tri ---------- */
  S.aHub = function () {
    var b = K.hd('Quản trị', 'Chỉ Khanh thấy trang này') + K.sec('Việc cần làm') +
      K.rows([K.link('y-list', 'Chấm cặp kho', '6 nhóm', '12 cặp chờ chấm · cũ nhất 2 ngày', { acc: 'orange', attn: 1 }),
        K.link('i-home', 'Tình hình kho', '412 tin', '95 tin nằm trong nhóm đã gộp', { acc: 'blue' }),
        K.link('y-refresh', 'Tin cũ đang hỏi lại', '9', 'Quá 14 ngày chưa xác nhận', { acc: 'red', attn: 1 })]) +
      K.note('Đủ 5 nhóm: bot ops đã nhắn bạn 1 tin lúc 08:00 hôm nay.', 'i-bell') +
      K.sec('Tuổi tin trên kho') + G(bars([212, 96, 61, 43], ['≤7 ng', '8–14', '15–30', '>30'], 3) + '<div class="tiles3">' + tile('Chờ MG xác nhận', 9) + tile('Sẽ ẩn 3 ngày', 4) + tile('Ẩn vì Đã thuê', 7) + '</div>') +
      K.sec('Cấu hình') + K.rows([K.link('i-user', 'Môi giới', '3 đã đổi', '', { acc: 'blue' }), K.link('i-home', 'Khách thuê', '', '', { acc: 'green' }), K.link('y-money', 'Tiền và gói', '1 đã đổi', '', { acc: 'orange' }), K.link('i-lock', 'Hệ thống', '', '', { acc: 'purple' })]) +
      K.sec('Nhật ký') + K.rows([K.link('i-doc', 'Nhật ký thay đổi', '20', 'Lần đổi cuối 21/11 09:40', { acc: 'teal' }), K.link('i-heart', 'Đánh giá môi giới', '12', '', { acc: 'orange' }), K.link('i-eye', 'Số liệu kho', '30 ngày', 'Phễu · khách xem · liên hệ', { acc: 'green' })]);
    return { t: 'Quản trị', l: '', b: b };
  };

  /* ---------- 2. Cham cap kho: danh sach nhom ---------- */
  function grow(g, a, b2, price, dis, why, age, isNew, n1, n2) {
    return '<button class="gr gr--g"><span class="gph"><img src="' + ph(a, 0) + '" alt=""><img src="' + ph(b2, 1) + '" alt=""><em>' + (n1 + n2) + ' ảnh</em></span>' +
      '<span class="gr__b"><span class="gr__l1"><b>Nhóm ' + g + ' · 2 tin</b><span class="mono' + (age >= 1 ? ' late' : '') + '">' + (age ? 'chờ ' + age + ' ngày' : 'hôm nay') + '</span></span>' +
      '<span class="gr__l2"><span>' + price + ' · ' + dis + '</span>' + (isNew ? '<span class="bdg bdg--sig">mới</span>' : '') + '</span><span class="gr__l3">' + why + '</span></span></button>';
  }
  S.aList = function () {
    var b = '<div class="cnt"><b>6 nhóm · 12 cặp chờ chấm</b><a>đã chấm 214 ' + ic('i-chevron') + '</a></div>' +
      '<div class="grp">' + grow(1, 0, 0, '12.5M ↔ 12M ₫', 'Ngũ Hành Sơn', 'Máy nghi: cùng đường, cùng diện tích 80 m²', 3, 0, 10, 4) + grow(2, 1, 1, '15M ↔ 15M ₫', 'Sơn Trà', 'Máy nghi: cùng tòa, cùng giá', 1, 0, 6, 6) +
      grow(3, 2, 2, '9M ↔ 9.5M ₫', 'Hải Châu', 'Máy nghi: 3 ảnh giống nhau', 0, 1, 3, 5) + grow(4, 3, 3, '18M ↔ 18M ₫', 'Ngũ Hành Sơn', 'Máy nghi: cùng số điện thoại', 0, 1, 8, 8) + '</div>' +
      K.note('Chạm cụm ảnh để xem ảnh cả nhóm. Chạm dòng để chấm cặp đầu của nhóm.', 'i-eye');
    return { t: 'Chấm cặp kho', b: b };
  };

  /* ---------- 3. Mot cap + bang so sanh, 3 nut day ---------- */
  function pcol(tag, i, price, brk, dm) {
    return '<div class="pc"><div class="pc__ph"><img src="' + ph(i, 0) + '" alt=""><img src="' + ph(i, 1) + '" alt=""><em>1/' + L[i].photo_total + '</em></div><b class="pc__t">Tin ' + tag + ' · ' + L[i].photo_total + ' ảnh</b>' +
      '<span class="num pc__p">' + price + '<small>M ₫</small></span><span class="pc__s">' + L[i].bedrooms + 'PN · ' + L[i].area_m2 + ' m² · ' + L[i].district + '</span><span class="pc__s">' + K.name(L[i]) + '</span><span class="pc__s">' + brk + ' · đăng ' + dm + '</span></div>';
  }
  function crow(l, a, b2, st, lock) {
    return '<div class="xcr xcr--' + st + '"><span class="xcr__l">' + l + '</span><span class="xcr__v">' + (a || '<i>trống</i>') + '</span><span class="xcr__v">' + (b2 || '<i>trống</i>') + '</span><span class="xcr__p">' +
      (lock ? ic('i-lock') : '<button class="mini on">A</button><button class="mini">B</button>') + '</span></div>';
  }
  S.aPair = function () {
    var b = '<div class="stepl"><b>Cặp 1/3 · nhóm 1</b><span>Chạm ảnh để xem lớn</span></div><div class="pcs">' + pcol('A', 0, '12.5', 'MG Hùng', '12/11') + pcol('B', 0, '12.0', 'MG Lan', '20/11') + '</div>' +
      '<div class="why">' + ic('y-help') + '<span>Máy nghi vì cùng đường, cùng diện tích 80 m², giá lệch 4%.</span></div>' +
      '<div class="shown"><span>Tin hiện trên kho: <b>Tin A</b></span><button class="mini2">Hiện Tin B</button></div>' +
      '<div class="sech"><span>So sánh từng trường</span><a>Xem ảnh cả nhóm (14) ' + ic('i-chevron') + '</a></div>' +
      '<div class="xcmpbar"><span>Chỉ hiện dòng lệch</span><button class="swt" role="switch" aria-checked="true" aria-label="Chỉ hiện dòng lệch"><i></i></button></div>' +
      '<div class="xcmp"><div class="xcmp__h"><span>Giá và phí <em>2 lệch · 1 thiếu</em></span></div>' + crow('Giá thuê', '12.5M ₫', '12.0M ₫', 'diff', 1) + crow('Phí quản lý', '2.0M ₫', '', 'one', 0) + crow('Cọc', '1 tháng', '2 tháng', 'diff', 0) +
      '<div class="xcmp__h"><span>Căn <em>1 lệch</em></span></div>' + crow('Nội thất', 'Đầy đủ', 'Cơ bản', 'diff', 0) + '</div>' +
      '<p class="hint"><span>Giá, ngày trống, SĐT và liên hệ luôn theo tin hiện trên kho. Chưa ghi hay đăng gì.</span></p>';
    return { t: 'Chấm cặp kho', b: b, a: A3, three: 1 };
  };
  S.aPair2 = function () {
    var b = '<div class="xcmpbar xcmpbar--c"><span>Chỉ hiện dòng lệch</span><button class="swt" role="switch" aria-checked="false" aria-label="Chỉ hiện dòng lệch"><i></i></button></div>' +
      '<div class="xcmpsum"><span>Bạn chọn <b>1</b> trường khác tin hiện</span><button class="mini2">Đặt lại theo tin hiện</button></div>' +
      '<div class="xcmp"><div class="xcmp__h"><span>Vị trí <em>khớp hết</em></span></div>' + crow('Đường', 'Trương Quang Được', 'Trương Quang Được', 'same', 0) + crow('Phường', 'Ngũ Hành Sơn', 'Ngũ Hành Sơn', 'same', 0) +
      '<div class="xcmp__h"><span>Điều kiện <em>1 lệch · 1 thiếu</em></span></div>' + crow('Thuê tối thiểu', '6 tháng', '12 tháng', 'diff', 0) + crow('Thú cưng', '', 'Không nuôi', 'one', 0) +
      '<div class="xcmp__h"><span>Nội dung <em>1 lệch</em></span></div>' + crow('Mô tả', 'Căn hộ 2PN, view biển…', 'Cho thuê 2PN full nội thất…', 'diff', 0) +
      '<div class="xcmp__h"><span>Liên hệ</span></div>' + crow('Môi giới', 'MG Hùng', 'MG Lan', 'same', 1) + crow('Ngày trống', '08/11', '08/11', 'same', 1) + '</div>';
    return { t: 'Chấm cặp kho', b: b, a: A3, three: 1 };
  };

  /* ---------- 4. Gop: tom tat + xem truoc + da dang ---------- */
  S.aMerge = function () {
    var b = '<div class="note3">' + ic('i-lock') + '<span>Chưa ghi, chưa đăng. Tin gốc không bị sửa.</span></div>' + K.sec('Tin gộp · bước 1/2') +
      '<div class="pcard"><span class="big">' + fk('12.5M ₫') + '</span><p>2PN · 2WC · 80 m² · Đầy đủ</p><p>Đường Trương Quang Được · Ngũ Hành Sơn</p><p>14 ảnh, bỏ 3 ảnh trùng</p></div>' +
      K.sec('Bạn chọn khác tin hiện · 1') + K.rows([K.link('', 'Thuê tối thiểu', '12 tháng', 'bạn chọn từ tin B')]) +
      K.sec('Bổ sung từ Tin B · 1') + K.rows([K.link('', 'Thú cưng', 'Không nuôi', 'bổ sung từ tin B')]) +
      K.sec('Luôn theo tin hiện · 4') + K.rows([K.link('i-lock', 'Giá thuê', '12.5M ₫'), K.link('i-lock', 'Ngày trống', '08/11'), K.link('i-lock', 'Số điện thoại', 'MG Hùng'), K.link('i-lock', 'Liên hệ', 'MG Hùng')]);
    return { t: 'Tin gộp: các trường', b: b, a: [['Sửa lựa chọn', 1], ['Xem trước tin']] };
  };
  S.aPreview = function () {
    var b = '<div class="ahero"><img src="' + ph(0, 0) + '" alt=""><em>1/14</em></div><div class="pv"><span class="big">' + fk('12.5M ₫') + '<small>/tháng</small></span>' +
      '<p class="pv__t">' + L[0].title_vi + '</p><p>Đường Trương Quang Được, Ngũ Hành Sơn</p>' +
      '<div class="chips2"><span class="spc">2PN</span><span class="spc">2WC</span><span class="spc">80 m²</span><span class="spc">Đầy đủ</span><span class="spc spc--ch">Không nuôi thú cưng <b>bổ sung</b></span><span class="spc spc--ch">Tối thiểu 12 tháng <b>bạn chọn</b></span></div>' +
      '<p class="pv__d">Căn hộ 2PN view biển, nội thất đầy đủ, ban công hướng đông nam, gần biển Mỹ Khê…</p></div>' +
      '<p class="hint">' + ic('i-eye') + '<span>Dựng đúng như trang /kho khách thấy. Chấm nhỏ chỉ admin thấy.</span></p>';
    return { t: 'Xem trước tin gộp', b: b, a: [['Sửa lựa chọn', 1], ['Đăng lên kho']] };
  };
  S.aPosted = function () {
    return { t: 'Xem trước tin gộp', l: '', b: K.state('i-check', 'Đã đăng lên kho', 'Mã tin kho K-2481. Khách thấy một thẻ duy nhất, hai tin gốc giữ nguyên.', '') + '<div class="pcard"><p>Mở trang công khai</p><span class="lnk">truenest…/kho/2481</span></div>' +
      '<p class="hint">' + ic('i-eye') + '<span>Chấm lại hoặc gỡ gộp ở Đã chấm gần đây.</span></p>', a: [['Cặp tiếp theo']] };
  };

  /* ---------- 5. Anh ca nhom ---------- */
  S.aGallery = function () {
    var g = function (i, n, tag) { var h = ''; for (var k = 0; k < n; k++) h += '<span class="agi"><img src="' + ph(i, k) + '" alt="">' + (k === 0 ? '<em>' + tag + '</em>' : '') + '</span>'; return h; };
    return { t: 'Ảnh cả nhóm', b: K.sec('Tin A · 10 ảnh · MG Hùng') + '<div class="agal">' + g(0, 6, 'A') + '</div>' + K.sec('Tin B · 4 ảnh · MG Lan') + '<div class="agal">' + g(1, 4, 'B') + '</div>' +
      '<p class="hint"><span>Chạm một ảnh để xem lớn. Trong màn ảnh lớn chấm được ngay bằng 3 nút đáy.</span></p>', a: A3, three: 1 };
  };

  /* ---------- 6. Da cham ---------- */
  function lrow(a, lab, kind, when, line, chg) {
    return '<button class="gr"><span class="gr__b"><span class="gr__l1"><b>' + lab + '</b><span class="mono">' + when + '</span></span><span class="gr__l2"><span>' + line + '</span>' + (chg ? '<span class="bdg bdg--urgent">đổi sau khi chấm</span>' : '') + '</span></span></button>';
  }
  S.aLabeled = function () {
    return { t: 'Đã chấm gần đây', b: tabs(['Tất cả 214', 'Cùng căn 130', 'Khác căn 84'], 0) + '<div class="grp">' + lrow(0, 'Cùng căn', 'same', '22/11 18:02', '12.5M ↔ 12M ₫ · Ngũ Hành Sơn', 1) + lrow(0, 'Khác căn', 'diff', '22/11 17:55', '15M ↔ 15M ₫ · Sơn Trà', 0) + lrow(0, 'Cùng căn', 'same', '22/11 17:40', '9M ↔ 9.5M ₫ · Hải Châu', 0) + lrow(0, 'Cùng căn', 'same', '21/11 21:10', '18M ↔ 18M ₫ · Ngũ Hành Sơn', 0) + '</div>' +
      '<p class="hint"><span>Đổi sau khi chấm: tin nguồn đổi trường bạn đã chọn, nên cặp quay lại đây để xem lại. Chạm dòng để chấm lại hoặc Gỡ gộp.</span></p>' };
  };

  /* ---------- 7. Tinh hinh kho / tin cu / so lieu ---------- */
  S.aStock = function () {
    return { t: 'Tình hình kho', b: '<div class="tiles">' + tile('Tin trên kho', 412) + tile('Căn thật', 369, '412 − 95 + 52') + tile('Nhóm đã gộp', 52) + tile('Tỉ lệ gộp', '23%', '95 / 412') + '</div>' +
      K.rows([K.link('y-list', 'Chấm cặp kho', '6 nhóm', '', { acc: 'orange' }), K.link('i-check', 'Đã chấm gần đây', '214', '', { acc: 'green' })]) +
      K.sec('Tin mới 14 ngày') + G(bars([5, 8, 6, 12, 9, 4, 7, 11, 14, 8, 6, 9, 13, 10], ['', '', '', '', '', '', '', '', '', '', '', '', '', '23/11'], 13)) +
      K.sec('Lần quét cuối') + K.rows([K.link('i-check', 'Bot ops đã sẵn sàng', '09:20 hôm nay', 'Báo cáo 08:00 giờ VN mỗi ngày', { acc: 'green' })]) };
  };
  S.aAge = function () {
    return { t: 'Tin cũ đang hỏi lại', b: G(bars([212, 96, 61, 43], ['≤7 ng', '8–14', '15–30', '>30'], 3) + '<div class="tiles3">' + tile('Chờ MG xác nhận', 9) + tile('Sẽ ẩn 3 ngày', 4) + tile('Ẩn vì Đã thuê', 7) + '</div>') +
      K.sec('Báo trái nhau · 2') + K.lst([K.lrow(2, { st: 'attn', l3: 'MG Hùng báo Đã thuê, MG Lan báo Còn trống', side: fk('hiện lại ›') }), K.lrow(6, { st: 'attn', l3: 'MG báo Đã thuê, khách báo Còn trống', side: fk('hiện lại ›') })]) +
      K.sec('Đang hỏi lại môi giới · 9') + K.lst([K.lrow(4, { st: 'soon', l3: 'đã nhắc 1 lần · ẩn sau 3 ngày', side: fk('17 ngày') }), K.lrow(7, { st: 'soon', l3: 'mới hỏi', side: fk('15 ngày') })]) };
  };
  S.aMetrics = function () {
    var f = [['Vào trang kho', 1240, ''], ['Xem một căn', 802, '65%'], ['Xem ảnh', 590, '74%'], ['Mở liên hệ', 143, '24%'], ['Bấm gọi hoặc nhắn', 96, '67%'], ['Đặt lịch xem', 31, '32%'], ['Chốt thuê', 7, '23%']];
    var fun = '<div class="fun">' + f.map(function (r, i) { return '<div class="fun__r"><span class="fun__b" style="width:' + Math.max(8, Math.round(r[1] / 1240 * 100)) + '%"></span><b>' + r[0] + '</b><span class="num">' + fk(r[1]) + '</span><em>' + (r[2] || '') + '</em></div>'; }).join('') + '</div>';
    return { t: 'Số liệu kho', b: tabs(['7 ngày', '30 ngày'], 1) + K.sec('Phễu 7 bước') + G(fun) + K.sec('Khách mỗi ngày') + G(bars([41, 55, 38, 62, 70, 49, 58], ['T3', 'T4', 'T5', 'T6', 'T7', 'CN', 'T2'], 4)) +
      K.sec('Căn được xem nhiều', '') + K.lst([K.lrow(0, { l3: '212 khách · 14 liên hệ', side: fk('top 1') }), K.lrow(1, { l3: '180 khách · 0 liên hệ', st: 'attn', side: fk('cảnh báo') })]) +
      '<p class="hint">' + ic('i-lock') + '<span>Không lưu IP thật, không cookie theo dõi. Khách nhận diện bằng mã băm đổi mỗi ngày.</span></p>' };
  };

  /* ---------- 8. Cau hinh, nhat ky, danh gia ---------- */
  S.aGroup = function () {
    return { t: 'Môi giới', b: K.sec('Giới hạn và nhắc việc') + K.rows([K.link('i-clock', 'Giữ ảnh chờ ghép', '10 phút', 'Ảnh lẻ tự ghép bài gần nhất', { acc: 'blue' }), K.link('i-bell', 'Nhắc xác nhận Còn trống', '14 ngày · đã đổi', '', { acc: 'orange' }), K.link('i-phone', 'Trần AI môi giới mỗi ngày', '100', '', { acc: 'purple' }), K.link('i-eye', 'Hiện số điện thoại cho khách', 'Bật', '', { acc: 'green' })]) +
      '<p class="hint"><span>Đổi cấu hình có hiệu lực ngay và được ghi vào Nhật ký thay đổi.</span></p>' };
  };
  S.aGroupSheet = function () {
    return { t: 'Môi giới', b: S.aGroup().b, sheet: '<div class="shd"></div><div class="sht"><i class="grip"></i><h3>Nhắc xác nhận Còn trống</h3><p class="sub">Sau bao nhiêu ngày tin cũ bị hỏi lại. Cho phép 3–60.</p><label class="fld"><span class="fld__l">Số ngày</span><span class="inp"><input type="text" value="14"><em>ngày</em></span><small>Mặc định 14 · hiện đang là giá trị đã đổi</small></label><div class="rowbtn"><button class="bbtn bbtn--sub">Về mặc định</button><button class="bbtn">Lưu</button></div></div>' };
  };
  S.aLog = function () {
    var r = function (k, t, o, n, src) { return '<div class="rw"><span class="gr__b"><b>' + k + '</b><small>' + fk(o) + ' → ' + fk(n) + '</small></span><span class="rv">' + t + (src ? ' · lệnh bot' : '') + '</span></div>'; };
    return { t: 'Nhật ký thay đổi', b: K.rows([r('Nhắc xác nhận Còn trống', '21/11 09:40', '10', '14'), r('Trần AI môi giới mỗi ngày', '20/11 22:05', '80', '100', 1), r('Gói test của admin', '19/11 08:12', 'Miễn phí', 'Premium'), r('Giữ ảnh chờ ghép', '18/11 17:30', '5', '10')]) };
  };
  S.aRev = function () {
    var r = function (c, col, n, sub, v) { return '<button class="gr">' + K.avatar(c, col) + '<span class="gr__b"><span class="gr__l1"><b>' + n + '</b><span class="mono">' + v + '</span></span><span class="gr__l2"><span>' + sub + '</span></span></span></button>'; };
    return { t: 'Đánh giá môi giới', b: tabs(['30 ngày', '90 ngày', 'Tất cả'], 1) + K.sec('Từ 3 đánh giá') + '<div class="grp">' + r('H', 'av--orange', 'MG Hùng', 'Tốt: đúng giờ · Chưa tốt: không bắt máy · hủy/dời 1', '4,5★ · 11') + r('L', 'av--blue', 'MG Lan', 'Tốt: nhiệt tình · hủy/dời 0', '4,8★ · 7') + '</div>' + K.sec('Chưa đủ dữ liệu') + '<div class="grp">' + r('T', 'av--green', 'MG Tuấn', 'Mới có 2 đánh giá', '5,0★ · 2') + '</div>' };
  };
  S.aRevOne = function () {
    var r = function (d, tags, seen, st) { return '<div class="rw"><span class="gr__b"><b>' + tags + '</b><small>' + fk(d) + ' · đã xem ' + seen + ' căn</small></span><span class="rv">' + st + '</span></div>'; };
    return { t: 'MG Hùng', b: '<div class="tiles">' + tile('Điểm TB', '4,5★', '90 ngày') + tile('Đánh giá', 11) + '</div>' + K.sec('Khách đã chấm') + K.rows([r('18/11', 'Đúng giờ · Nhiệt tình', 2, '5★'), r('12/11', 'Không bắt máy', 1, '2★'), r('05/11', 'Đúng giờ', 3, '5★')]) };
  };

  /* ---------- 9. Bon trang thai (vi du: Cham cap kho) ---------- */
  S.aStLoad = function () { return { t: 'Chấm cặp kho', b: '<div class="cnt"><i class="sk__l" style="width:150px"></i></div>' + skel(5) }; };
  S.aStEmpty = function () { return { t: 'Chấm cặp kho', b: K.state('i-check', 'Không còn cặp nào chờ chấm', 'Bot sẽ nhắn khi đủ 5 nhóm.', '') + '<p class="cnt cnt--c"><a>Xem các cặp đã chấm ' + ic('i-chevron') + '</a></p>' }; };
  S.aStErr = function () { return { t: 'Chấm cặp kho', b: K.state('y-wifioff', 'Không tải được cặp tin', 'Kiểm tra mạng rồi thử lại.', 'Thử lại') }; };
  S.aSt401 = function () { return { t: 'Chấm cặp kho', b: K.state('i-lock', 'Phiên đã hết hạn', 'Đóng app rồi mở lại từ Telegram.', '') }; };
  S.aSt403 = function () { return { t: 'Chấm cặp kho', b: K.state('i-lock', 'Trang này chỉ dành cho quản trị', 'Tài khoản này không có quyền xem màn này.', '') }; };

  /* ---------- 10. v2 con lai: dupupdate, xbroker board ---------- */
  function chk(on, lab, o, n) {
    return '<div class="ck' + (on ? ' on' : '') + '" role="checkbox" aria-checked="' + on + '"><span class="ck__b">' + (on ? ic('i-check') : '') + '</span><span class="ck__t"><em>' + lab + '</em><span>' + (on ? fk(o) + ' → <b>' + fk(n) + '</b>' : fk(o) + ' <small>giữ giá cũ</small>') + '</span></span></div>';
  }
  S.dDup = function () {
    var b = '<p class="hint hint--t"><span>Tin mới trùng căn đã có. Bỏ chọn trường nào muốn giữ giá trị cũ.</span></p>' + K.lst([K.lrow(0, { st: 'open', l3: 'Tin cũ đăng 12/11 · 10 ảnh', side: '' })]) +
      K.sec('Khác nhau · 2/3', '<span class="selall">Bỏ chọn hết</span>') + '<div class="grp grp--ck">' + chk(1, 'Giá thuê', '12.5M ₫', '12.0M ₫') + chk(1, 'Cọc', '1 tháng', '2 tháng') + chk(0, 'Nội thất', 'Đầy đủ', 'Cơ bản') + '</div>' +
      K.sec('Sẽ tự thêm · 1/1') + '<div class="grp grp--ck">' + chk(1, 'Thú cưng', 'trống', 'Không nuôi') + '</div>' +
      K.sec('Ảnh') + '<div class="grp grp--ck"><div class="ck on"><span class="ck__b">' + ic('i-check') + '</span><span class="ck__t"><em>+4 ảnh mới</em><span class="thr"><img src="' + ph(0, 1) + '" alt=""><img src="' + ph(1, 0) + '" alt=""><img src="' + ph(2, 0) + '" alt=""></span><small>3 ảnh trùng đã bỏ</small></span></div></div>' +
      '<div class="pcard"><h3>Căn này vẫn còn trống phải không ạ?</h3><div class="rowbtn"><button class="bbtn bbtn--sub">Đã thuê</button><button class="bbtn">Còn trống</button></div></div>';
    return { t: 'Cập nhật căn cũ', b: b, a: [['Vẫn tạo căn mới', 1], ['Cập nhật 3 trường']] };
  };
  S.dDupEmpty = function () { return { t: 'Cập nhật căn cũ', b: K.state('i-check', 'Không còn gì để so sánh', 'Mở lại form rồi bấm Lưu lần nữa để xem căn trùng nhé.', '') }; };
  function xcard(i, sel, tag, score, brk, rented) {
    var l = L[i];
    return '<div class="xc' + (sel ? ' is-sel' : '') + '"><img src="' + ph(i, 0) + '" alt=""><div class="xc__b"><div class="xc__t"><span class="num">' + K.m(l.price_vnd).replace('M ₫', '') + '<small>M ₫</small></span><span class="bdg bdg--open">Hợp ' + score + '</span></div>' +
      '<b>' + K.name(l) + '</b><span class="xc__s">' + K.spec(l) + ' · ' + brk + '</span>' + (tag ? '<span class="bdg bdg--soon">' + tag + '</span>' : '') +
      '<div class="xc__a"><button class="pill' + (sel ? ' on' : '') + '">' + (sel ? 'Đã shortlist' : 'Shortlist') + '</button><button class="pill">Bỏ qua</button></div></div></div>';
  }
  S.xBoard = function () {
    var b = '<div class="grp"><div class="gr"><span class="gr__b"><span class="gr__l1"><b>Chị Lan · 2PN Ngũ Hành Sơn</b><span class="mono">còn 5 ngày</span></span><span class="gr__l2"><span>6 căn từ 3 môi giới · liên hệ chưa mở</span></span></span></div></div>' +
      K.note('Số nhà ẩn tới khi bạn xác nhận. Xác nhận xong liên hệ môi giới mới mở.', 'i-lock') + K.sec('Căn được đề xuất · 6') + '<div class="xcs">' + xcard(0, 1, '', 92, 'MG Hùng') + xcard(1, 1, '', 88, 'MG Lan') + xcard(2, 0, '', 81, 'MG Tuấn') + xcard(3, 0, 'Sắp trống', 74, 'MG Hùng') + '</div>' +
      '<div class="dng"><button class="bbtn bbtn--plain bbtn--in">Đóng yêu cầu</button></div>';
    return { t: 'Đề xuất nhận được', b: b, a: [['So sánh 2 căn', 1], ['Xác nhận 2 căn']] };
  };
  S.xBoardEmpty = function () { return { t: 'Đề xuất nhận được', b: '<div class="grp"><div class="gr"><span class="gr__b"><span class="gr__l1"><b>Chị Lan · 2PN Ngũ Hành Sơn</b><span class="mono">còn 7 ngày</span></span><span class="gr__l2"><span>0 căn · chưa có môi giới nào gửi</span></span></span></div></div>' + K.state('i-clock', 'Chưa ai đề xuất', 'Em báo ngay khi có môi giới gửi căn cho yêu cầu này.', '') }; };

  /* nut day 3 cot: Bo qua hep hon */
  var rd = K.render;
  K.render = function (el) {
    rd(el);
    var f = K.S[el.getAttribute('data-screen')]; var s = f ? f() : null; if (!s) return;
    if (s.three) { var bb = el.querySelector('.bbar'); if (bb) bb.classList.add('bbar--3'); }
    if (s.sheet) { var d = document.createElement('div'); d.innerHTML = s.sheet; while (d.firstChild) el.appendChild(d.firstChild); }
  };
})();
