  /* /v3/viewings: pages-viewings.js (v3-seg + tn-sec + v3-vw--row) */
  LSCR['vw-list'] = function () {
      return '<div class="hd">Lịch xem</div><div class="pg"><h1>Lịch xem</h1><div class="head"><span class="bsoft">' + I('plus', 14) + 'Đặt lịch</span></div>' +
        '<div class="seg"><i class="on">Sắp tới 6</i><i>Chờ chốt 2</i><i>Đã xem 18</i></div>' +
        '<div class="sec">Thứ Tư, 02/12<span>3 buổi</span></div>' +
        vwRow('09:00', '02/12', 'Anna Novak', '2PN · Coral Bay Suites +1', pill('Đã hẹn', 'soon')) +
        vwRow('10:00', '02/12', 'Ivan Petrov', '3PN · Mỹ Khê Horizon', pill('Đã hẹn', 'soon')) +
        vwRow('15:30', '02/12', 'Sophie Martin', '1PN · An Thượng Loft +1', pill('Đã hẹn', 'soon')) +
        '<div class="sec">Thứ Năm, 03/12<span>1 buổi</span></div>' +
        vwRow('09:00', '03/12', 'Lukas Schneider', 'Villa 3PN · Hà Bổng, Ngũ Hành Sơn', pill('Đã hẹn', 'soon')) +
        '<div class="sec">Thứ Sáu, 04/12<span>1 buổi</span></div>' +
        vwRow('17:00', '04/12', 'Nguyễn Văn Phúc', '2PN · Riverside Pearl', pill('Đã hẹn', 'soon')) +
        '<div class="sec">Thứ Hai, 07/12<span>1 buổi</span></div>' +
        vwRow('11:00', '07/12', 'Kim Ji-woo', '1PN · Sunrise Nest', pill('Đã hẹn', 'soon')) +
        '</div>';
    };
  /* /v3/viewings/:id/outcome: pages-viewing-outcome.js + outcome3.css */
  LSCR['vw-outcome'] = function () {
      function home(n, t, s, img) {
        return '<div class="card home"><div class="ht"><span class="pz">' + PH() + '</span><div class="hb"><b>' + t + '</b><span>' + s + '</span></div><span class="n">Căn ' + n + '/2</span></div>' +
          '<div class="opts"><span class="opt">' + I('key') + 'Chốt</span><span class="opt">' + I('hourglass') + 'Sắp chốt</span><span class="opt">' + I('chat') + 'Cân nhắc</span><span class="opt">' + I('x') + 'Loại</span></div></div>';
      }
      return '<div class="hd">Kết quả buổi xem</div><div class="pg oc"><h1>Kết quả buổi xem</h1><p class="sub">Khách thế nào ạ?</p>' +
        '<div class="card who2"><span class="av">N</span><div class="wb"><b>Anna Novak</b><span>02/12 09:00</span></div>' + pill('Khách từ TrueNest', 'open') + '</div>' +
        home(1, '2PN · Coral Bay Suites', 'Sơn Trà · 11,5tr') + home(2, '2PN · Green Leaf Apartment', 'Thanh Khê · 10,5tr', 'scr-ph1') + '</div>' +
        '<div class="abar"><i class="sec2 bad">Khách không đến</i><i>Lưu kết quả</i></div>';
    };
  /* /v3/listings/:id: chi tiet can (tn-detail*) */
  LSCR['ct-b'] = function () {
      var f = [['bed', '2', 'Phòng ngủ'], ['bath', '1', 'Phòng tắm'], ['area', '65 m²', 'Diện tích'], ['sofa', 'Đầy đủ', 'Nội thất'],
               ['eye', 'Thành phố', 'Tầm nhìn'], ['paw', 'Không', 'Thú cưng'], ['cal', 'Từ 17/12', 'Trống từ'], ['tag', '1 tháng', 'Cọc']];
      return '<div class="hd">TrueNest</div><div class="hero">' + PH() + '<span class="st">Còn trống</span><span class="cnt">1/5</span></div>' +
        '<div class="price">10,5tr<small>/tháng</small></div><div class="ttl">Green Leaf Apartment</div>' +
        '<div class="own"><span class="av">CN</span><div class="wb"><b>Chủ nhà</b><span>0900000313</span></div><span class="call">' + I('phone', 18) + '</span></div>' +
        '<div class="facts">' + f.map(function (x) { return '<div>' + I(x[0], 20) + '<b>' + x[1] + '</b><span>' + x[2] + '</span></div>'; }).join('') + '</div>' +
        '<div class="num"><div><span>Số trong tin</span><b>0900000101</b><span>Số của anh</span></div><span class="call">' + I('phone', 18) + '</span></div>' +
        '<div class="abar"><i class="soft">Hẹn xem</i><i>Gửi khách</i></div>';
    };
