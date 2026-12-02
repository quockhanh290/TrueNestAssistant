
  /* ===== xb-propose / xb-board / vw-pending / vw-client ===== */
  LSCR['xb-propose'] = function () {
    return '<div class="hd">TrueNest</div>' +
      '<div class="xbc"><div class="x1"><span class="lk">' + I('link', 24) + '</span>' + pill(I('chk', 12) + 'Đang giữ chỗ', 'open') + pill(I('clock', 12) + 'Còn 7 ngày', 'soon') + '</div>' +
      '<div class="x2"><span>2PN</span><span>8 – 12tr/tháng</span><span>Hải Châu</span><span>Căn hộ</span></div>' +
      '<div class="x3"><div><b>1</b>căn khớp</div><div><b>1</b>đã chọn</div><div><b>1/15</b>căn đã đề xuất</div></div></div>' +
      '<div class="nt">' + I('lock', 22) + '<span>Người đăng thấy ảnh, giá, thông số của căn và địa chỉ tới tên đường. Tên và số điện thoại chỉ hiện khi người đăng xác nhận căn này.</span></div>' +
      '<div class="nt">' + I('chk', 22) + '<span>Đã gửi 1 căn đề xuất cho yêu cầu này. Đổi lựa chọn rồi gửi lại sẽ thay danh sách đã gửi.</span></div>' +
      '<div class="xsec">1 căn khớp<span>Chọn tối đa 3 căn</span></div>' +
      '<div class="lrow sel"><span class="ck">' + I('chk', 14) + '</span><span class="lp">' + PHX('photo') + '</span><div class="lb"><b>2PN · River View Tower</b><b class="pr">11,5tr</b>' +
      '<span>2PN · 2WC · 72 m²</span><span class="r"></span><span>Hải Châu <i class="nw">Mới</i></span><span class="r ok">' + I('chk', 12) + 'Đã gửi</span><span>hôm nay</span><span class="r"></span></div></div>' +
      '<div class="abar"><i class="gry">Đã gửi 1 căn</i></div>';
  };
  /* bang de xuat: 0 = moi nhan, 1 = da tim (shortlist) -> nut day Xac nhan 1 can, 2 = hop xac nhan, 3 = da xac nhan, mo lien he */
  function xboard(st) {
    var open = st === 3;
    var note = open ? 'Số điện thoại hiện với môi giới của căn đã xác nhận; số nhà không hiện. Căn đã xác nhận không rút lại được.'
      : 'Tên và số điện thoại môi giới chỉ hiện sau khi anh xác nhận (số nhà không hiện). Căn đã xác nhận không rút lại được.';
    var card = '<div class="xbo' + (st === 1 || st === 2 ? ' sel' : '') + '"><div class="hero">' + PHX('photo') + '</div><div class="pp">11,5tr<small>/tháng</small>' + pill('Hợp 90', 'open') + '</div>' +
      '<p><b>2PN · River View Tower</b>2PN · 72 m² · Hải Châu · Trần Phú, Hải Châu' + (open ? '' : ' · MG A') + '</p>' +
      (open ? '<div class="xtag">' + pill(I('chk', 12) + 'Đã xác nhận', 'open') + '</div>'
            : '<div class="xa"><i' + (st ? ' class="on"' : '') + '>' + I('heart', 18) + '</i><i>Chi tiết</i></div>') + '</div>';
    var h = '<div class="hd">Đề xuất nhận được</div>' +
      '<div class="xsec" style="justify-content:flex-start;gap:8px;margin-top:14px"><b style="font:600 18px/24px var(--f-body)">Trần Minh Khoa</b><span>còn 7 ngày</span></div>' +
      '<div class="cnt2" style="margin:-4px 20px 0">1 căn từ 1 môi giới · ' + (open ? 'đã mở liên hệ' : 'liên hệ chưa mở') + '</div>' +
      '<div class="nt w" style="margin-top:12px">' + I('lock', 22) + '<span>' + note + '</span></div>' +
      (open ? '<div class="xsec">1 căn đã xác nhận · 1 môi giới</div>' +
              '<div class="own xct"><span class="av">LB</span><div class="wb"><b>Lê Quốc Bảo</b><span>0900000102 · Môi giới A · @demo_mg_bao</span></div><span class="call">' + I('phone', 18) + '</span></div>'
            : '<div class="xsec">Căn được đề xuất · 1</div>') + card +
      '<span class="xbtn">Đóng yêu cầu</span>';
    if (st === 1) h += '<div class="abar"><i>Xác nhận 1 căn</i></div>';
    if (st === 2) h += '<div class="dim"></div><div class="xdlg"><p>Xác nhận 1 căn? Liên hệ với môi giới của các căn này sẽ được mở và không rút lại được.</p><div><i>Huỷ</i><i class="ok">OK</i></div></div>';
    return h;
  }
  LSCR['xb-board'] = function () { return xboard(0); };
  LSCR['xb-picked'] = function () { return xboard(1); };
  LSCR['xb-confirm'] = function () { return xboard(2); };
  LSCR['xb-open'] = function () { return xboard(3); };
  LSCR['vw-pending'] = function () {
    return '<div class="hd">Lịch xem</div><div class="pg vpend"><h1>Lịch xem</h1><div class="head"><span class="bsoft">' + I('plus', 14) + 'Đặt lịch</span></div>' +
      '<div class="seg"><i>Sắp tới 5</i><i class="on">Chờ chốt 3</i><i>Đã xem 18</i></div>' +
      '<div class="sec">Chờ anh xác nhận<span>3 lịch</span></div>' +
      vwRow('16:30', '01/12', 'Emma Wilson', '2PN · Sea Breeze Tower<br>01/12 đã quá giờ', pill('Chờ xác nhận', 'urgent')) +
      vwRow('09:00', '02/12', 'Anna Novak', '2PN · Coral Bay Suites +1', pill('Chờ xác nhận', 'urgent')) +
      vwRow('10:30', '05/12', 'Đặng Quốc Huy', 'Nhà 3PN · Lê Quang Đạo', pill('Chờ xác nhận', 'urgent')) + '</div>';
  };
  LSCR['vw-client'] = function () {
    return '<div class="hd">TrueNest</div>' +
      '<div class="cli"><div class="c1"><span class="av">N</span><div><b>Anna Novak</b>' + pill('Mới', 'open') + '</div></div>' +
      '<div class="c2">' + I('phone', 18) + '0900000777<span class="bsoft">' + I('phone', 14) + 'Gọi</span></div></div>' +
      '<div class="anon">Chỉ hiện nhu cầu, không lộ tên và số điện thoại khách.</div>' +
      '<div class="cbtn">' + I('send', 18) + 'Đăng tìm liên môi giới</div>' +
      '<div class="stt"><div>' + I('cal', 20) + '<b>1</b>Lịch xem</div><div>' + I('upload', 20) + '<b>0</b>Căn đã gửi</div><div>' + I('eye', 20) + '<b>0</b>Căn đã xem</div></div>' +
      '<div class="xsec">Lịch xem<span>1</span></div>' +
      '<div class="vw" style="margin:0 16px"><div class="tp"><span class="tm">09:00<small>02/12</small></span><div class="vb"><b class="nm">2PN · Coral Bay Suites</b><span class="vs">+1 căn khác</span></div>' + pill('Đã hẹn', 'soon') + '</div></div>' +
      '<div class="xsec">Thao tác</div><div class="gpx" style="margin-top:0">' +
      gr('edit', 'Sửa thông tin khách', '', { chev: 1 }) + gr('file', 'Thêm ghi chú', '', { chev: 1 }) + '</div>' +
      '<div class="abar"><i class="soft">Đặt lịch xem</i><i>Gửi căn</i></div>';
  };
