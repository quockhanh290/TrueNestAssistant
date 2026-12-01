  /* ---- nhom b1: danh sach can, chi tiet can day du (cuon), trang khach /s/ ---- */
  P.search = '<circle cx="11" cy="11" r="7"/><path d="m21 21-4.3-4.3"/>';
  P.sliders = '<path d="M4 6h10M18 6h2M4 12h2M10 12h10M4 18h12M20 18h0"/><circle cx="16" cy="6" r="2"/><circle cx="8" cy="12" r="2"/><circle cx="18" cy="18" r="2"/>';
  P.send = '<path d="m22 2-11 11M22 2l-7 20-4-9-9-4z"/>';
  P.upload = '<path d="M12 15V3M7 8l5-5 5 5M4 14v5a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-5"/>';
  P.image = '<rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="9" cy="9" r="1.5"/><path d="m21 15-5-5L5 21"/>';
  P.chev = '<path d="m9 6 6 6-6 6"/>';
  P.users = '<circle cx="9" cy="8" r="3.5"/><path d="M2 21a7 7 0 0 1 14 0M16 4.5a3.5 3.5 0 0 1 0 7M22 21a7 7 0 0 0-4-6.3"/>';
  P.edit = '<path d="M4 20h4L19 9l-4-4L4 16zM14 6l4 4"/>';
  P.file = '<path d="M14 2H7a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7zM14 2v5h5M9 13h6M9 17h6"/>';
  P.link = '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>';
  P.pool = '<path d="M2 18c2 0 2 1 4 1s2-1 4-1 2 1 4 1 2-1 4-1 2 1 4 1M2 13c2 0 2 1 4 1s2-1 4-1 2 1 4 1 2-1 4-1 2 1 4 1M8 11V5a2 2 0 0 1 4 0M16 11V5a2 2 0 0 0-4 0"/>';
  P.gym = '<path d="m6 6 12 12M3 9l3-3 3 3M15 15l3 3 3-3M6 3 3 6M21 18l-3 3"/>';
  P.lift = '<rect x="4" y="3" width="16" height="18" rx="2"/><path d="m9 10 3-3 3 3M9 15l3 3 3-3"/>';
  P.shield = '<path d="M12 3 4 6v6c0 5 3.5 8 8 9 4.500-1 8-4 8-9V6z"/><path d="m9 12 2 2 4-4"/>';
  P.car = '<path d="M5 17h14M4 17v-5l2-5h12l2 5v5M4 12h16M7 17v2M17 17v2"/>';
  P.snow = '<path d="M12 2v20M4 7l16 10M4 17 20 7"/>';
  P.wifi = '<path d="M2 8.500a15 15 0 0 1 20 0M5 12.500a10 10 0 0 1 14 0M8.500 16a5 5 0 0 1 7 0"/><circle cx="12" cy="19.500" r=".8"/>';
  P.door = '<path d="M6 21V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v17M3 21h18M14 12v1"/>';
  P.wash = '<rect x="4" y="3" width="16" height="18" rx="2"/><circle cx="12" cy="13" r="4"/><path d="M8 7h1"/>';
  P.pin = '<path d="M12 22s7-6.200 7-12a7 7 0 0 0-14 0c0 5.800 7 12 7 12z"/><circle cx="12" cy="10" r="2.500"/>';
  P.map = '<path d="m3 6 6-3 6 3 6-3v15l-6 3-6-3-6 3zM9 3v15M15 6v15"/>';
  P.building = '<rect x="5" y="3" width="14" height="18" rx="1"/><path d="M9 7h2M13 7h2M9 11h2M13 11h2M9 15h2M13 15h2M10 21v-3h4v3"/>';
  P.home = '<path d="m3 11 9-8 9 8M5 10v10h14V10M10 20v-6h4v6"/>';
  P.compass = '<circle cx="12" cy="12" r="9"/><path d="m15.500 8.500-2 5-5 2 2-5z"/>';
  P.cash = '<rect x="2" y="6" width="20" height="12" rx="2"/><circle cx="12" cy="12" r="2.500"/><path d="M6 12h.01M18 12h.01"/>';
  P.clock = '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>';
  P.lock = '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>';
  P.bolt = '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>';
  P.drop = '<path d="M12 2s7 7 7 12a7 7 0 0 1-14 0c0-5 7-12 7-12z"/>';
  P.receipt = '<path d="M5 3h14v18l-3-2-2 2-2-2-2 2-2-2-3 2zM9 8h6M9 12h6"/>';
  P.stairs = '<path d="M3 21h5v-5h5v-5h5V6h3"/>';
  P.tg = '<path d="m22 2-11 11M22 2l-7 20-4-9-9-4z"/>';
  P.balc = '<rect x="6" y="3" width="12" height="18" rx="1"/><path d="M6 14h12"/>';
  var PHX = function (n) { return '<img src="' + isrc(n || 'photo') + '" alt="" decoding="async">'; };
  function gr(ic, t, v, o) {
    o = o || {};
    return '<div class="gr">' + I(ic, 22) + '<div class="gt">' + t + (o.sub ? '<span>' + o.sub + '</span>' : '') + '</div>' +
      (v ? '<span class="gv">' + v + '</span>' : '') + (o.chev ? '<span class="chev">' + I('chev', 18) + '</span>' : '') + '</div>';
  }
  function facts8(a) {
    var f = [['bed', '2', 'Phòng ngủ'], ['bath', '2', 'Phòng tắm'], ['area', '65 m²', 'Diện tích'], ['sofa', 'Đầy đủ', 'Nội thất'],
             ['eye', 'Biển', 'Tầm nhìn'], ['paw', 'Có', 'Thú cưng'], ['cal', 'Trống ngay', 'Trống từ'], ['tag', '1 tháng', 'Cọc']];
    return '<div class="facts">' + f.map(function (x) { return '<div>' + I(x[0], 20) + '<b>' + x[1] + '</b><span>' + x[2] + '</span></div>'; }).join('') + '</div>';
  }
  function detailTop() {
    return '<div class="hero">' + PHX('photo') + '<span class="st">Còn trống</span><span class="cnt">1/7</span></div>' +
      '<div class="price">12tr<small>/tháng</small></div><div class="ttl">Sea Breeze Tower</div>' +
      '<div class="own"><span class="av">CN</span><div class="wb"><b>Chủ nhà</b><span>0901234567</span></div><span class="call">' + I('phone', 18) + '</span></div>' +
      facts8() +
      '<div class="num"><div><span>Số trong tin</span><b>0901234567</b></div><span class="call">' + I('phone', 18) + '</span></div>';
  }
  function detailRest() {
    var am = [['pool', 'Hồ bơi'], ['gym', 'Gym'], ['lift', 'Thang máy'], ['shield', 'An ninh 24/7'], ['car', 'Chỗ đậu xe'], ['snow', 'Điều hoà'], ['wifi', 'Wifi mạnh'], ['balc', 'Ban công'], ['wash', 'Máy giặt riêng']];
    return '<div class="gpx">' + gr('users', 'Khách hợp với căn này', '2 khách', { chev: 1, sub: 'Liu Wei hợp 100 · Emma Wilso…' }) + gr('edit', 'Sửa thông tin', '', { chev: 1 }) + gr('file', 'Bài đăng', '', { chev: 1 }) + gr('link', 'Sao chép link', '', { sub: 'Dán vào Zalo, WhatsApp' }) + '</div>' +
      '<div class="h3">Tiện ích</div><div class="chips2">' + am.map(function (a) { return '<i>' + I(a[0], 16) + a[1] + '</i>'; }).join('') + '</div>' +
      '<div class="h3">Điểm nổi bật</div><div class="chips2"><i>View biển</i></div>' +
      '<div class="h3">Thông tin thêm</div><div class="h4">Vị trí</div><div class="gpx kv">' +
      gr('pin', 'Địa chỉ', 'Võ Nguyên Giáp') + gr('map', 'Khu vực', 'An Hải') + gr('building', 'Tòa nhà', 'Sea Breeze Tower') + gr('door', 'Căn số', 'B1805') + gr('home', 'Loại nhà', 'Căn hộ') + gr('compass', 'Hướng ban công', 'Đông') + gr('eye', 'Tầm nhìn', 'Biển') + gr('stairs', 'Tầng', '18') + '</div>' +
      '<div class="h4">Điều kiện thuê</div><div class="gpx kv">' + gr('cash', 'Giá thuê', '12tr/tháng', { chev: 1 }) + gr('cal', 'Có thể vào ở từ', 'Trống ngay') + gr('clock', 'Thuê tối thiểu', '6 tháng') + gr('paw', 'Nuôi thú cưng', 'Cho nuôi') + gr('lock', 'Tiền cọc', '1 tháng') + '</div>' +
      '<div class="h4">Chi phí hằng tháng</div><div class="gpx kv">' + gr('bolt', 'Điện', '3.500đ/kWh') + gr('drop', 'Nước', '100.000đ/người/tháng') + gr('receipt', 'Phí quản lý', '600.000đ') + '</div>' +
      '<div class="h3">Mô tả</div><div class="desc">Căn góc tầng 18, hai mặt kính nhìn thẳng biển Mỹ Khê. Nội thất gỗ sáng, bếp đủ đồ, máy giặt riêng. Toà nhà có hồ bơi vô cực tầng thượng, gym và bảo vệ 24/7.<small>Khách chưa thấy — mở Sửa, bấm Cho khách thấy</small></div><div style="height:90px"></div>';
  }
  /* /v3/listings (pages-listings.js) */
  LSCR['b1-list'] = function () {
    return '<div class="hd">Căn hộ</div>' +
      '<div class="srch"><span class="in">' + I('search', 18) + 'Tìm theo tên, khu</span><span class="ibtn">' + I('sliders', 20) + '</span><span class="ibtn">' + I('send', 20) + '</span><span class="ibtn">' + I('plus', 20) + '</span></div>' +
      '<div class="fchips"><i class="on">Đang xem 1 căn được gửi</i><i>Bỏ lọc</i><i>Tất cả</i></div>' +
      '<div class="gpx">' + gr('upload', 'Căn đã gửi', '', { chev: 1 }) + gr('image', 'Bài đăng sẵn', '', { chev: 1 }) + '</div>' +
      '<div class="lrow"><span class="lp">' + PHX('photo') + '</span><div class="lb"><b>Sea Breeze Tower</b><b class="pr">12tr</b>' +
      '<span>' + I('bed', 14) + '2PN ' + I('bath', 14) + '2WC ' + I('area', 14) + '65 m²</span><span class="r">hôm nay</span>' +
      '<span>Võ Nguyên Giáp, An Hải</span><span class="r ok">Trống ngay</span>' +
      '<span>' + I('pool', 14) + 'Hồ bơi ' + I('gym', 14) + 'Gym ' + I('lift', 14) + 'Thang máy</span><span class="r">+6</span></div></div>' +
      '<div class="cnt2">1 căn khớp bộ lọc</div><div class="cnt2 c">Hiển thị 1 / 1 căn</div>';
  };
  /* /v3/listings/:id (dau trang) */
  LSCR['b1-detail'] = function () {
    return '<div class="hd">TrueNest</div>' + detailTop() + '<div class="gpx">' + gr('users', 'Khách hợp với căn này', '2 khách', { chev: 1, sub: 'Liu Wei hợp 100 · Emma Wilso…' }) + '</div>' +
      '<div class="abar"><i class="soft">Hẹn xem</i><i>Gửi khách</i></div>';
  };
  /* cuon xuong het trang: .tall chay translateY(-n) ; n = 502 (do tu anh chup) */
  LSCR['b1-tall'] = function () {
    return '<div class="hd">TrueNest</div><div class="tall" style="--n:502;top:44px">' + detailTop() + detailRest() + '</div><div class="abar"><i class="soft">Hẹn xem</i><i>Gửi khách</i></div>';
  };
  LSCR['b1-copied'] = function () {
    return '<div class="hd">TrueNest</div><div class="tall go" style="--n:502;top:44px;transition:none">' + detailTop() + detailRest() + '</div><div class="toast">Đã chép link</div>';
  };
  /* /s/<token>: trang cong khai cho khach */
  P.globe = '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>';
  P.down = '<path d="m6 9 6 6 6-6"/>';
  function pubhd(tag, code) {
    return '<div class="pubhd"><div><span class="wm"><b class="tr">True</b><b class="ne"><svg viewBox="0 0 60 38" preserveAspectRatio="none" aria-hidden="true"><path vector-effect="non-scaling-stroke" d="M0 14 30 2l30 12v24H0"/></svg><span>Nest</span></b></span><span class="tg">' + tag + '</span></div>' +
      '<span class="lgb">' + I('globe', 16) + code + I('down', 14) + '</span></div>';
  }
  LSCR['b1-public'] = function () {
    return pubhd('Thuê nhà Đà Nẵng tin cậy', 'VI') +
      '<div class="pcard"><div class="hero">' + PHX('photo') + '<span class="cnt">1/7</span></div><div class="pr2"><div class="price">12 triệu<small> / tháng</small></div><span class="okp">Còn trống</span></div>' +
      '<div class="ttl">Sea Breeze Tower</div><div class="loc">An Hải, Đà Nẵng</div>' +
      '<div class="facts"><div>' + I('bed', 20) + '<b>2</b><span>Phòng ngủ</span></div><div>' + I('bath', 20) + '<b>2</b><span>Phòng tắm</span></div><div>' + I('area', 20) + '<b>65 m²</b><span>Diện tích</span></div><div>' + I('building', 20) + '<b>18</b><span>Tầng</span></div></div></div>' +
      '<div class="bro"><span class="av">N</span><div><b>Nguyễn Hải Yến</b><div class="rl">Môi giới của bạn</div><div class="ct"><i>' + I('phone', 14) + '0900000101</i><i>' + I('chat', 14) + 'Zalo</i><i class="tg">' + I('tg', 14) + 'Telegram</i></div></div></div>' +
      '<div class="pubbar"><i class="out">' + I('phone', 18) + 'Gọi ngay</i><i>' + I('cal', 18) + 'Đặt lịch xem</i></div>';
  };
