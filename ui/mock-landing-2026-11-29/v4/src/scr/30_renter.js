
  /* ===== nguoi thue (v3 pages-r3-*): sua nhu cau, de xuat ===== */
  P.chk = '<path d="m5 12.5 4.5 4.5L19 7.5"/>';
  P.heart = '<path d="M12 20.5s-8-4.7-8-10.6A4.4 4.4 0 0 1 12 7a4.4 4.4 0 0 1 8 2.9c0 5.9-8 10.6-8 10.6z"/>';
  LSCR['kh-nhu-cau'] = function () {
    return '<div class="hd">Sửa nhu cầu thuê</div>' +
      '<div class="rcard"><div class="r1"><b>≤ 15M</b><span>VND / tháng</span>' + pill('Đang mở', 'open') + '</div>' +
      '<div class="r2">0 lượt đã dùng</div>' +
      '<div class="rchips"><i>' + I('bed', 16) + '2 PN</i><i>' + I('map', 16) + 'Sơn Trà</i><i>' + I('cal', 16) + '13/11</i><i>' + I('paw', 16) + 'Tôi có thú cưng</i></div>' +
      '<div class="rdots">Còn 3 lượt sửa <u></u><u></u><u></u> · Còn 7 ngày</div></div>' +
      '<div class="gpx">' + gr('home', '5 căn khớp trong Kho', '', { chev: 1, sub: 'Giá từ 10,5 triệu · chọn căn để xin xem' }) + '</div>' +
      '<div class="rsec">Chỉnh sửa · Ngân sách (đ/tháng)</div>' +
      '<div class="rbud"><div><small>Tối thiểu</small><em></em></div><div><small>Tối đa</small><em>15.000.000</em></div></div>' +
      '<div class="rgrp"><small>Phòng ngủ</small><div class="rp"><i>Studio</i><i>1</i><i class="on">2</i><i>3</i><i>Từ 4 phòng</i></div></div>' +
      '<div class="rgrp"><small>Khu vực</small><div class="rp"><i>Hải Châu</i><i>Thanh Khê</i><i class="on">Sơn Trà</i><i>Ngũ Hành Sơn</i><i>Liên Chiểu</i><i>Cẩm Lệ</i></div></div>' +
      '<div class="abar"><i>Lưu thay đổi</i></div>';
  };
  function offers(en) {
    var T = en
      ? { hd: 'Compare offers', h: 'Homes for you', sub: 'Picked by Linh Trần + 3 more · 5 of 5', all: 'All 5', pet: 'Pets allowed', und: 'Under 12 million', u: ' million', fit: 'Fit', skip: 'Skip', save: 'Shortlist', saved: 'Shortlisted', cmp: 'Compare 5', bd: ' beds', ba: function (n) { return n + (n > 1 ? ' baths' : ' bath'); }, apt: 'Apartment 2BR Son Tra', booked: 'Booked for Wed, 4 Nov, 09:00', sep: 'Son Tra · ' }
      : { hd: 'So sánh đề xuất', h: 'Căn dành cho bạn', sub: 'Linh Trần + 3 môi giới chọn · 5/5', all: 'Tất cả 5', pet: 'Cho nuôi thú cưng', und: 'Dưới 12 triệu', u: ' triệu', fit: 'Khớp', skip: 'Bỏ qua', save: 'Lưu', saved: 'Đã lưu', cmp: 'So sánh 5', bd: ' PN', ba: function (n) { return n + ' WC'; }, apt: 'Căn hộ 2PN Sơn Trà', booked: 'Đã chốt lúc 09:00 04/11', sep: 'Sơn Trà · ' };
    /* ten, gia, so WC, m2, mg, khop, anh, dong 'da chot', da luu */
    var rows = [
      ['The Monarch', '11', 2, 68, 'Linh Trần', '5/5', 'scr-ph1', 1, 1],
      [T.apt, '12,5', 2, 74, 'Tuấn Võ', '5/5', 'photo', 0, 0],
      ['The Monarch', '10,5', 2, 68, 'Mai Phạm', '4/5', 'scr-ph1', 0, 0],
      [T.apt, '12', 1, 65, 'Hùng Lê', '4/5', 'photo', 0, 0],
      [T.apt, '12', 1, 70, 'Linh Trần', '4/5', 'photo', 1, 0]
    ];
    var h = '<div class="hd">' + T.hd + '</div><div class="rhead">' + T.h + '</div><div class="rsub">' + T.sub + '</div>' +
      '<div class="fchips"><i class="on">' + I('chk', 16) + ' ' + T.all + '</i><i>' + I('paw', 16) + ' ' + T.pet + '</i><i>' + I('tag', 16) + ' ' + T.und + '</i></div>';
    rows.forEach(function (r, i) {
      var pr = en ? r[1].replace(',', '.') : r[1];
      h += '<div class="orow"><div class="op">' + PHX(r[6]) + '<b>#' + (i + 1) + '</b></div><div class="ob">' +
        '<div class="o1"><b>' + r[0] + '</b><b class="pr">' + pr + T.u + '</b></div>' +
        '<div class="o2"><span>' + I('bed', 14) + ' 2' + T.bd + ' · ' + T.ba(r[2]) + ' · ' + r[3] + ' m²</span><span class="fit">' + T.fit + ' ' + r[5] + '</span></div>' +
        '<p>' + T.sep + r[4] + '</p>' + (r[7] ? '<p>' + T.booked + '</p>' : '') +
        '<div class="ab"><i>' + I('x', 16) + ' ' + T.skip + '</i><i' + (r[8] ? ' class="on"' : '') + '>' + I(r[8] ? 'chk' : 'heart', 16) + ' ' + (r[8] ? T.saved : T.save) + '</i></div></div></div>';
    });
    return h + '<div class="abar"><i class="gry">' + T.cmp + '</i></div>';
  }
  LSCR['kh-de-xuat'] = function () { return offers(false); };
  LSCR['kh-de-xuat-en'] = function () { return offers(true); };
