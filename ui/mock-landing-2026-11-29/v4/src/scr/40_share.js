
  /* ===== /s/ (trang khach, zh + en), ct-c, q-sheet ===== */
  P.warn = '<path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0zM12 9v4M12 17h.01"/>';
  P.down = '<path d="M12 5v14M5 12l7 7 7-7"/>';
  function pubpage(L) {
    return '<div class="pubhd"><b>TrueNest</b><span>' + L.tag + '</span><div class="lang">' +
      ['EN', 'VI', 'RU', 'ZH', 'KO'].map(function (c) { return '<i' + (c === L.on ? ' class="on"' : '') + '>' + c + '</i>'; }).join('') + '</div></div>' +
      '<div class="pcard"><div class="hero">' + PHX(L.ph) + '<span class="cnt">1/5</span></div>' +
      '<div class="pr2"><div class="price">' + L.price + '<small> ' + L.per + '</small></div><span class="okp">' + L.ok + '</span></div>' +
      '<div class="ttl">' + L.ttl + '</div><div class="loc">' + L.loc + '</div>' + (L.mt ? '<div class="mt">' + L.mt + '</div>' : '') +
      '<div class="facts">' + L.f.map(function (x, i) { return '<div>' + I(['bed', 'bath', 'area', 'building'][i], 20) + '<b>' + x[0] + '</b><span>' + x[1] + '</span></div>'; }).join('') + '</div></div>' +
      '<div class="bro"><span class="av">N</span><div><b>Nguyễn Hải Yến</b><div class="rl">' + L.ag + '</div><div class="ct"><i>' + I('phone', 14) + '0900000101</i><i>' + I('chat', 14) + 'Zalo</i><i class="tg">' + I('tg', 14) + 'Telegram</i></div></div></div>' +
      '<div class="secl">' + L.lc + '</div><div class="mapph"></div>' +
      '<div class="pubbar"><i class="out">' + I('phone', 18) + L.call + '</i><i>' + I('cal', 18) + L.book + '</i></div>';
  }
  LSCR['share-a'] = function () {
    return pubpage({ tag: '值得信赖的岘港租房', on: 'ZH', ph: 'scr-ph2', price: '1250万', per: '₫ / 月', ok: '有空房', ttl: 'Coral Bay Suites', loc: 'Son Tra, 岘港', mt: '匹配：接待外国人, 符合租期',
      f: [['2', '卧室'], ['2', '卫生间'], ['68 m²', '面积'], ['12', '楼层']], ag: '您的经纪人', lc: '位置', call: '立即致电', book: '预约看房' });
  };
  LSCR['share-b'] = function () {
    return pubpage({ tag: 'Trusted Da Nang rentals', on: 'EN', ph: 'scr-ph1', price: '10.5M', per: '₫ / month', ok: 'Available', ttl: 'Green Leaf Apartment', loc: 'Thanh Khe, Da Nang', mt: '',
      f: [['2', 'Bedrooms'], ['1', 'Bathrooms'], ['65 m²', 'Area'], ['8', 'Floor']], ag: 'Your agent', lc: 'Location', call: 'Call now', book: 'Book a viewing' });
  };
  function ctc() {
    var f = [['bed', '2', 'Phòng ngủ'], ['bath', '2', 'Phòng tắm'], ['area', '68 m²', 'Diện tích'], ['sofa', 'Đầy đủ', 'Nội thất'],
             ['eye', 'Biển', 'Tầm nhìn'], ['paw', 'Có', 'Thú cưng'], ['cal', 'Trống ngay', 'Trống từ'], ['tag', '1 tháng', 'Cọc']];
    return '<div class="hd">TrueNest</div><div class="hero">' + PHX('scr-ph2') + '<span class="st">Còn trống</span><span class="cnt">1/5</span></div>' +
      '<div class="price">11,5tr<small>/tháng</small></div><div class="ttl">Coral Bay Suites</div>' +
      '<div class="rng"><div class="rt">' + I('down', 16) + 'Thấp hơn trung vị 8% <span>· 5 căn</span></div><div class="bar2"><s></s><b></b><u></u></div><div class="ends"><span>10,8tr</span><span>16,5tr</span></div></div>' +
      '<div class="own"><span class="av">CN</span><div class="wb"><b>Chủ nhà</b><span>0900000324</span></div><span class="call">' + I('phone', 18) + '</span></div>' +
      '<div class="facts">' + f.map(function (x) { return '<div>' + I(x[0], 20) + '<b>' + x[1] + '</b><span>' + x[2] + '</span></div>'; }).join('') + '</div>' +
      '<div class="abar"><i class="soft">Hẹn xem</i><i>Gửi khách</i></div>';
  }
  LSCR['ct-c'] = ctc;
  LSCR['q-sheet'] = function () {
    var q = [['Ảnh (nên có 3 ảnh)', 'Nên có 3 ảnh', '+7'], ['Giá điện', 'Bổ sung thông tin này', '+1'], ['Giá nước', 'Bổ sung thông tin này', '+1'],
      ['Mô tả chi tiết', 'Viết mô tả trên 50 ký tự', '+2'], ['Tiện ích', 'Chỉ tiện ích trong danh sách được 0,5 điểm (tối đa 10 tiện ích)', '+5'],
      ['Điểm nổi bật', 'Mỗi điểm nổi bật khác nhau được 0,5 điểm (tối đa 6 điểm nổi bật)', '+3'], ['Tên tòa nhà/dự án', 'Bổ sung thông tin này', '+7'],
      ['Số căn (VD: A1502)', 'Bổ sung thông tin này', '+4'], ['Số tầng', 'Bổ sung thông tin này', '+4'], ['Phí quản lý', 'Bổ sung thông tin này', '+4']];
    return ctc().replace('<div class="abar">', '<div class="dim"></div><div class="abar" style="display:none">') +
      '<div class="sheet"><div class="sh"><span>Vì sao 53/100</span>' + I('x', 22) + '</div><div class="secl" style="margin-left:20px">Nên thêm</div><div class="gpx" style="margin-top:0">' +
      q.map(function (r) { return '<div class="qrow">' + I('warn', 22) + '<div class="qt">' + r[0] + '<span>' + r[1] + '</span></div><span class="qp">' + r[2] + '</span></div>'; }).join('') + '</div></div>';
  };
