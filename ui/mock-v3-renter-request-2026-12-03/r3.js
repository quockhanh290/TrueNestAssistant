/* Mau v3 mini app khach thue 28/11 - chi de duyet, khong phai code app.
   URL: mock.html?s=<man>&theme=light|dark&state=ok|loading|empty|error|expired&lang=vi|en
   Du lieu can/anh: data.js cua mau 08/11 (tin RID that, broker_bot.db chi doc). Phan DUNG cho mau (ghi trong README):
   ten khach Anna K., ten 3 moi gioi Linh Tran / Minh Pham / Ha Nguyen (that: Kevin Do), ngay gio, so dien thoai, ghi chu sau xem. */
(function () {
  var Q = new URLSearchParams(location.search);
  var S = Q.get('s') || 'me', THEME = Q.get('theme') || 'light', ST = Q.get('state') || 'ok', LANG = Q.get('lang') || 'vi';
  var root = document.documentElement;
  root.setAttribute('data-palette', 'cl');
  root.setAttribute('data-scheme', THEME);
  root.lang = LANG;
  var EN = LANG === 'en';
  function T(vi, en) { return EN && en != null ? en : vi; }

  var L = {};
  window.MOCK.listings.forEach(function (l) { L[l.id] = l; });
  var IMG = '../mock-renter-2026-11-08/_base/';
  function img(l, i) { return '<img src="' + IMG + l.photos[i || 0] + '" alt="">'; }
  function ic(n, c) { return '<svg class="ic ' + (c || '') + '" aria-hidden="true"><use href="#' + n + '"/></svg>'; }
  var CHEV = ic('i-chevron', 'chev');
  function tr(n) {
    var m = n / 1e6, s = (Math.round(m * 10) / 10).toString();
    return EN ? s + 'M ₫' : s.replace('.', ',') + ' triệu';
  }
  function trs(n) { var s = (Math.round(n / 1e5) / 10).toString(); return EN ? s + 'M' : s.replace('.', ',') + 'tr'; }
  function street(l) { return l.street ? l.street.replace(' (mẫu)', '').replace(/^Đường /, '') : T('Căn hộ ' + l.bedrooms + 'PN', l.bedrooms + '-bed apartment'); }
  function spec(l) { return l.bedrooms + T('PN', ' bed') + (l.area_m2 ? ' · ' + Math.round(l.area_m2) + ' m²' : ''); }

  /* broker dung cho mau */
  var BR = {
    linh: { n: 'Linh Trần', i: 'L', c: 'blue', tel: '0905 214 377' },
    minh: { n: 'Minh Phạm', i: 'M', c: 'purple', tel: '0935 608 112' },
    ha: { n: 'Hà Nguyễn', i: 'H', c: 'teal', tel: '0914 552 830' },
    kevin: { n: 'Kevin Do', i: 'K', c: 'orange', tel: '0905 xxx 123' }
  };
  /* yeu cau cua khach (dung): 1-2PN, Son Tra, toi 20tr, co thu cung, thich gan bien */
  var REQ = { area: 'Sơn Trà', max: 20e6 };
  function fit(l) {
    var sea = l.view === 'sea' || (l.amenities || []).indexOf('View biển') >= 0;
    return [['1-2PN', l.bedrooms <= 2], [REQ.area, l.district === REQ.area], ['≤ 20tr', l.price_vnd <= REQ.max],
      ['pet', l.pet_policy === 'allowed'], ['sea', sea]];
  }
  function score(l) { return fit(l).filter(function (f) { return f[1]; }).length; }
  var OFF = [['L4', 'linh'], ['L8', 'linh'], ['L7', 'ha'], ['L9', 'ha']];
  var SAVED = { L4: 1, L8: 1 }, SKIP = { L9: 1 };

  /* ---------- khung ---------- */
  function page(title, body, bar) {
    var h = '<div class="tbar">' + title + '</div><main class="page' + (bar ? ' has-bar' : '') + '">' + body + '</main>';
    if (bar) h += '<div class="bbar">' + bar + '</div>';
    return h;
  }
  function bb(t, kind, icn) { return '<button class="bb bb--' + (kind || 'main') + '">' + (icn ? ic(icn) : '') + t + '</button>'; }
  function navrow(icn, t, s, v) {
    return '<button class="row">' + ic(icn, 'row__ic') + '<span class="row__b"><span class="row__t">' + t + '</span>' + (s ? '<span class="row__s">' + s + '</span>' : '') + '</span><span class="row__v">' + (v || '') + CHEV + '</span></button>';
  }
  function av(b, cls) { return '<span class="av av--' + b.c + ' ' + (cls || '') + '">' + b.i + '</span>'; }

  /* ---------- 01 trang chinh ---------- */
  function me() {
    var l5 = L.L5;
    var b = '<div class="hi"><h1 class="h1" style="margin:0">' + T('Chào Anna', 'Hi Anna') + '</h1><span class="mono">' + T('T6, 28/11', 'Fri, 28 Nov') + '</span></div>';
    b += '<section class="today" data-q="main"><div class="today__top"><span class="today__n">3</span><span class="today__l">' + T('việc cho bạn hôm nay', 'things for you today') + '</span></div>' +
      '<button class="trow"><span class="trow__t">09:00</span><span class="trow__b"><b>' + T('Mai xem 2 căn với Linh Trần', 'Viewing 2 homes tomorrow') + '</b><span>' + T('T7 29/11 · Sơn Trà', 'Sat 29/11 · Son Tra') + '</span></span>' + CHEV + '</button>' +
      '<button class="trow"><span class="trow__ic">' + ic('i-message') + '</span><span class="trow__b"><b>' + T('Buổi xem 26/11 thế nào?', 'How was the 26/11 viewing?') + '</b><span>' + T('còn 1 căn chưa trả lời', '1 home left to rate') + '</span></span>' + CHEV + '</button>' +
      '<button class="trow"><span class="trow__ic">' + ic('i-sparkle') + '</span><span class="trow__b"><b>' + T('1 căn mới được gửi', '1 new home sent') + '</b><span>' + T('Hà Nguyễn · Hải Châu', 'Ha Nguyen · Hai Chau') + '</span></span>' + CHEV + '</button></section>';
    b += '<div class="sech"><span>' + T('Nhu cầu đang mở', 'Open request') + '</span><small>' + T('còn 9 ngày', '9 days left') + '</small></div>' +
      '<button class="card req" style="width:100%;border:0;text-align:left;color:var(--b-ink)"><span class="req__b"><span class="req__t">' + T('1–2PN · Sơn Trà · ≤ 20 triệu', '1–2 bed · Son Tra · ≤ 20M') + '</span><span class="req__s" style="display:block">' + T('Có thú cưng · dọn vào 01/12 · còn 2 lượt sửa', 'Pets · move in 01/12 · 2 edits left') + '</span></span>' + CHEV + '</button>';
    b += '<div class="sech"><span>' + T('Của bạn', 'Yours') + '</span></div><div class="grp">' +
      navrow('i-sparkle', T('Đề xuất', 'Offers'), T('Căn môi giới gửi cho bạn', 'Homes brokers sent you'), '<span class="bd">4</span>') +
      navrow('i-calendar', T('Lịch xem', 'Viewings'), T('Giờ hẹn và lịch đã chốt', 'Booked times'), '1') +
      navrow('i-home', T('Kho căn khớp', 'Matching homes'), T('Tích căn muốn xem', 'Tick homes to view'), '3') +
      navrow('i-lock', T('Riêng tư & hồ sơ', 'Privacy & profile'), T('Ai có số, lịch sử, căn đã giữ', 'Contacts, history, kept'), '') + '</div>';
    return page('TrueNest', b);
  }

  /* ---------- 02 ngon ngu ---------- */
  function language() {
    var langs = [['Tiếng Việt', 'Vietnamese', 1], ['English', 'English'], ['Русский', 'Russian'], ['中文', 'Chinese'], ['한국어', 'Korean']];
    var b = '<p class="lede" style="margin:8px 6px 12px">Chọn ngôn ngữ cho mini app và tin nhắn bot. Môi giới vẫn nhận nhu cầu bằng tiếng Việt.</p><div class="grp" data-q="main">';
    langs.forEach(function (x) {
      b += '<button class="row"><span class="row__b"><span class="row__t">' + x[0] + '</span><span class="row__s">' + x[1] + '</span></span>' +
        (x[2] ? '<span class="tick tick--on">' + ic('i-check') + '</span>' : '<span class="tick" style="border-color:var(--b-line)"></span>') + '</button>';
    });
    b += '</div><div class="note">' + ic('i-globe') + '<span>Chạm là lưu ngay. Căn môi giới gửi sẽ được dịch sang ngôn ngữ bạn chọn.</span></div>';
    return page('Ngôn ngữ', b);
  }

  /* ---------- 03 rieng tu ---------- */
  function privacy() {
    var b = '<div class="card" data-q="main" style="margin-top:8px"><div class="big"><b>3</b><span>môi giới đang có số của bạn</span></div>' +
      '<div class="req__s mt8">Họ chỉ giữ số khi còn lịch xem đã chốt hoặc đã xem căn. Nhu cầu đóng là số được gỡ.</div></div>';
    b += '<div class="sech"><span>Riêng tư</span></div><div class="grp">' +
      navrow('i-phone', 'Ai có số của bạn', 'Linh Trần, Kevin Do, Minh Phạm', '3') +
      navrow('i-eye', 'Lịch sử căn đã xem', 'Kèm ghi chú sau mỗi buổi xem', '3') +
      navrow('i-heart', 'Căn bạn đã ưng', 'Giữ lại khi nhu cầu kết thúc', '1') + '</div>';
    b += '<div class="sech"><span>Hồ sơ</span></div><div class="grp">' +
      navrow('i-user', 'Hồ sơ thuê', 'Nhu cầu, hoạt động, xoá dữ liệu', '') +
      navrow('i-globe', 'Ngôn ngữ', '', 'Tiếng Việt') + '</div>';
    b += '<div class="sech"><span>Môi giới không thấy</span></div><div class="card"><div class="chips">' +
      '<span class="chip chip--sm">' + ic('i-x') + 'Căn bạn bỏ qua</span><span class="chip chip--sm">' + ic('i-heart') + 'Danh sách đã giữ</span>' +
      '<span class="chip chip--sm">' + ic('i-phone') + 'Số của bạn trước khi chốt giờ</span><span class="chip chip--sm">' + ic('i-message') + 'Ghi chú sau xem</span></div></div>';
    return page('Riêng tư & hồ sơ', b);
  }

  /* ---------- 04 ho so ---------- */
  function profile() {
    var b = '<div class="card" data-q="main" style="margin-top:8px"><div class="req"><span class="av av--blue av--l">A</span><span class="req__b"><span class="req__t" style="font-size:20px;line-height:26px">Anna K.</span>' +
      '<span class="req__s" style="display:block">Thuê qua TrueNest từ 02/11/2026</span></span></div>' +
      '<div class="chips mt12"><span class="st st--open">Đang mở</span><span class="chip chip--sm">' + ic('i-map') + 'Sơn Trà</span><span class="chip chip--sm">' + ic('i-paw') + 'Có thú cưng</span></div>' +
      '<div class="grid2 mt12">' + gi('i-bed', 'Phòng ngủ', '1–2') + gi('i-tag', 'Ngân sách', '12 – 20 triệu') + gi('i-calendar', 'Dọn vào', '01/12/2026') + gi('i-eye', 'Đã xem', '3 căn') + '</div></div>';
    b += '<div class="sech"><span>Hoạt động</span></div><div class="grp">' +
      navrow('i-doc', 'Nhu cầu', '1 đang mở, 1 đã đóng', '') +
      navrow('i-calendar', 'Lịch xem và phản hồi', '2 buổi đã xem, 1 sắp tới · 2 phản hồi', '') +
      navrow('i-phone', 'Ai từng có số của bạn', '4 môi giới', '') + '</div>';
    b += '<div class="sech"><span>Dữ liệu của bạn</span></div><div class="grp">' +
      '<div class="row">' + ic('i-clock', 'row__ic') + '<span class="row__b"><span class="row__t">Giữ tới khi bạn xoá</span><span class="row__s">Bạn quyết định thời gian lưu</span></span></div>' +
      '<button class="row danger">' + ic('i-trash') + '<span class="row__b"><span class="row__t">Xoá hồ sơ của tôi</span><span class="row__s">Đóng nhu cầu đang mở, xoá dữ liệu phía người thuê. Hỏi lại trước khi xoá.</span></span></button></div>';
    return page('Hồ sơ', b);
  }
  function gi(icn, k, v) { return '<div class="gi">' + ic(icn) + '<div><span>' + k + '</span><b>' + v + '</b></div></div>'; }

  /* ---------- 05 nhu cau ---------- */
  function request() {
    var wl = [['Gần biển', 'Close to the beach'], ['Yên tĩnh', 'Quiet'], ['Không gần công trình', 'No construction nearby'], ['Không ẩm mốc', 'No damp or mold'], ['Gần chợ, siêu thị, cà phê', 'Shops & cafés nearby'], ['Bếp riêng', 'Private kitchen'], ['Chỗ làm việc', 'Workspace'], ['Chỗ để ô tô', 'Car parking'], ['Phòng tắm riêng', 'Private bathroom']];
    var wants = '<div class="fld" id="wants"><div class="fld__l"><span>' + T('Mong muốn thêm', 'Also important to you') + '</span><span>' + T('chọn nhiều', 'choose any') + '</span></div><div class="req__s" style="margin-bottom:8px">' + T('Khi có căn hợp, môi giới sẽ được hỏi căn có đáp ứng không. Chạm để thêm hoặc bỏ.', 'When a home fits, its agent is asked whether it meets these. Tap to add or remove.') + '</div><div class="seg">' + wl.map(function (x) { return '<span class="chip' + (x[0] === 'Gần biển' || x[0] === 'Yên tĩnh' ? ' chip--on' : '') + '">' + T(x[0], x[1]) + '</span>'; }).join('') + '</div></div>';
    function chipset(arr, on) { return '<div class="seg">' + arr.map(function (x) { return '<span class="chip' + (x[0] === on ? ' chip--on' : '') + '">' + T(x[0], x[1]) + '</span>'; }).join('') + '</div>'; }
    var b = '<div class="card" data-q="main" style="margin-top:8px"><div class="pricebar" style="margin:0"><div><div class="price" style="font-size:26px;line-height:30px">' + T('12 – 20 <small>triệu / tháng</small>', '12 – 20 <small>million ₫ / month</small>') + '</div>' +
      '<div class="req__s">' + T('Môi giới đang tìm theo nhu cầu này', 'Agents are searching for this request') + '</div></div><span class="st st--open">' + T('Đang mở', 'Open') + '</span></div>' +
      '<div class="chips mt12"><span class="chip chip--sm">' + ic('i-bed') + T('1–2PN', '1–2BR') + '</span><span class="chip chip--sm">' + ic('i-map') + T('Sơn Trà', 'Son Tra') + '</span><span class="chip chip--sm">' + ic('i-calendar') + '01/12</span>' +
      '<span class="chip chip--sm">' + ic('i-clock') + T('12 tháng+', '12+ months') + '</span><span class="chip chip--sm">' + ic('i-home') + T('Đủ nội thất', 'Furnished') + '</span><span class="chip chip--sm">' + ic('i-paw') + T('Có thú cưng', 'Has pet') + '</span></div>' +
      '<div class="req__s mt12"><b style="color:var(--b-ink)">' + T('Còn 2 lượt sửa', '2 edits left') + '</b> · ' + T('còn 9 ngày · 3 căn khớp trong Kho', '9 days left · 3 matching homes in Kho') + '</div></div>';
    b += '<div class="sech"><span>' + T('Chỉnh sửa', 'Edit') + '</span></div><div class="grp">' +
      '<div class="fld"><div class="fld__l"><span>' + T('Ngân sách (₫/tháng)', 'Budget (₫/month)') + '</span><span class="dirty">' + T('Đã đổi', 'Changed') + '</span></div><div class="grid2"><div class="inp"><span class="req__s">' + T('Từ', 'From') + '</span>12.000.000</div><div class="inp inp--dirty"><span class="req__s">' + T('Đến', 'To') + '</span>20.000.000</div></div></div>' +
      '<div class="fld"><div class="fld__l"><span>' + T('Phòng ngủ', 'Bedrooms') + '</span></div><div class="seg">' + ['Studio', '1', '2', '3', '4+'].map(function (x) { return '<span class="chip' + (x === '1' || x === '2' ? ' chip--on' : '') + '">' + x + '</span>'; }).join('') + '</div></div>' +
      '<div class="fld"><div class="fld__l"><span>' + T('Khu vực', 'Area') + '</span><span>' + T('chọn nhiều', 'pick several') + '</span></div><div class="seg">' + [['Sơn Trà', 'Son Tra'], ['Ngũ Hành Sơn', 'Ngu Hanh Son'], ['Hải Châu', 'Hai Chau'], ['Cẩm Lệ', 'Cam Le'], ['Thanh Khê', 'Thanh Khe']].map(function (x) { return '<span class="chip' + (x[0] === 'Sơn Trà' ? ' chip--on' : '') + '">' + T(x[0], x[1]) + '</span>'; }).join('') + '</div></div>' +
      '<div class="fld"><div class="fld__l"><span>' + T('Ngày dọn vào', 'Move-in date') + '</span></div><div class="inp">' + ic('i-calendar') + '01/12/2026</div></div>' +
      '<div class="fld" id="lease"><div class="fld__l"><span>' + T('Thời hạn thuê', 'Lease length') + '</span></div>' + chipset([['Dưới 6 tháng', 'Under 6 months'], ['6–11 tháng', '6–11 months'], ['Từ 12 tháng', '12 months or more']], 'Từ 12 tháng') + '</div>' +
      '<div class="fld"><div class="fld__l"><span>' + T('Nội thất', 'Furnishing') + '</span></div>' + chipset([['Đủ nội thất', 'Fully furnished'], ['Cơ bản', 'Basic'], ['Không cần', 'Unfurnished is fine']], 'Đủ nội thất') + '</div>' +
      '<div class="fld"><div class="fld__l"><span>' + T('Thú cưng', 'Pets') + '</span></div>' + chipset([['Tôi có thú cưng', 'I have a pet'], ['Không có', 'No pets']], 'Tôi có thú cưng') + '</div>' +
      wants + '</div>';
    return page(T('Nhu cầu thuê', 'Rental request'), b, bb(T('Lưu thay đổi', 'Save changes')));
  }
  function requestLocked() {
    var b = '<div class="card" data-q="main" style="margin-top:8px"><div class="lock"><span class="lock__i">' + ic('i-lock') + '</span><div><div class="req__t">Nhu cầu đã khoá</div>' +
      '<div class="req__s mt8" style="font-size:14px;line-height:20px">Bạn đã gửi giờ rảnh, môi giới đang xác nhận. Nhu cầu giữ nguyên tới khi buổi xem xong để môi giới không bị lệch.</div></div></div></div>';
    b += '<div class="sech"><span>Nhu cầu hiện tại</span><small>chỉ đọc</small></div><div class="grp">' +
      kv('Ngân sách', '12 – 20 triệu / tháng') + kv('Phòng ngủ', '1–2') + kv('Khu vực', 'Sơn Trà') + kv('Dọn vào', '01/12/2026') + kv('Thú cưng', 'Có') + kv('Lượt sửa còn', '2 / 3') + '</div>';
    b += '<div class="sech"><span>Muốn đổi?</span></div><div class="grp">' + navrow('i-calendar', 'Lịch xem T7 29/11, 09:00', 'Huỷ lịch thì nhu cầu mở khoá lại', '') + '</div>';
    return page('Nhu cầu thuê', b);
  }
  function kv(k, v) { return '<div class="kv"><span>' + k + '</span><b>' + v + '</b></div>'; }

  /* ---------- 06 de xuat ---------- */
  function offers() {
    var b = '<div class="req" style="padding:4px 4px 0" data-q="main-top"><span class="req__b"><span class="h1" style="margin:0;display:block">' + T('4 căn cho bạn', '4 homes for you') + '</span>' +
      '<span class="req__s" style="display:block">' + T('2 môi giới chọn · khớp nhất trước', '2 brokers · best match first') + '</span></span></div>';
    b += '<div class="chips chips--scroll mt12"><span class="chip chip--on">' + T('Tất cả', 'All') + ' <span class="chip__n">4</span></span><span class="chip">' + ic('i-heart') + T('Đã lưu', 'Saved') + ' <span class="chip__n">2</span></span><span class="chip">' + ic('i-paw') + T('Cho nuôi', 'Pets OK') + ' <span class="chip__n">1</span></span><span class="chip">' + ic('i-tag') + T('Dưới 15tr', 'Under 15M') + ' <span class="chip__n">1</span></span></div>';
    OFF.forEach(function (o, i) {
      var l = L[o[0]], br = BR[o[1]], sc = score(l), sv = SAVED[l.id], sk = SKIP[l.id];
      b += '<article class="oc"' + (i === 0 ? ' data-q="main"' : '') + (sk ? ' style="opacity:.55"' : '') + '><div class="lr"><span class="lr__ph">' + img(l) + '<span class="rank">#' + (i + 1) + '</span></span><span class="lr__b">' +
        '<span class="lr__l1" style="display:block">' + street(l) + '</span><span class="lr__l2">' + ic('i-bed') + spec(l) + '</span>' +
        '<span class="lr__l3" style="display:block">' + l.district + ' · ' + br.n + '</span></span><span class="lr__side"><span class="lr__pr">' + trs(l.price_vnd) + '</span>' +
        '<span class="fit"><b>' + T('Khớp', 'Fit') + ' ' + sc + '/5</b></span></span></div>' +
        '<div class="oc__acts">' + (sk ? '<span class="ob">' + ic('i-x') + T('Đã bỏ qua · hoàn tác', 'Skipped · undo') + '</span>' :
          '<span class="ob">' + ic('i-x') + T('Bỏ qua', 'Skip') + '</span><span class="ob' + (sv ? ' ob--on' : '') + '">' + ic(sv ? 'i-check' : 'i-heart') + (sv ? T('Đã lưu', 'Saved') : T('Lưu', 'Save')) + '</span>') + '</div></article>';
    });
    return page(T('Đề xuất', 'Offers'), b, bb(T('Chọn giờ xem 2 căn', 'Pick times for 2 homes')) );
  }

  /* ---------- 07 chi tiet can (L4: 2PN Son Tra 20tr, tin RID) ---------- */
  function home() {
    var l = L.L4, br = BR.linh;
    var b = '<div class="hero">' + img(l) + '<span class="hero__st st st--open">Trống ngay</span><span class="hero__n">1/' + l.photo_total + '</span></div>';
    b += '<div data-q="main"><div class="pricebar"><div class="price">' + tr(l.price_vnd) + ' <small>/ tháng</small></div><span class="fit" style="font-size:13px"><b>Khớp ' + score(l) + '/5</b></span></div>' +
      '<div class="pos"><b style="color:var(--b-soon)">Cao hơn 18%</b> so với giá giữa căn 2PN Sơn Trà (17 triệu)</div>' +
      '<div class="title">Căn hộ 2PN · Sơn Trà</div><div class="addr">' + ic('i-map') + 'Sơn Trà · hồ bơi, view biển</div></div>';
    b += '<div class="specs">' + spc('i-bed', '2', 'Phòng ngủ') + spc('i-bath', '2', 'Phòng tắm') + spc('i-area', '60', 'm²') + spc('i-paw', 'Có', 'Thú cưng') + '</div>';
    b += '<div class="card mt12"><div class="req">' + av(br) + '<span class="req__b"><span class="req__t">' + br.n + '</span><span class="req__s" style="display:block">Số môi giới hiện khi lịch xem được chốt</span></span>' + ic('i-lock', 'row__ic') + '</div></div>';
    b += '<div class="sech"><span>Điều kiện</span></div><div class="grp">' + kv('Hợp đồng', '6 tháng') + kv('Nội thất', 'Đầy đủ') + kv('Cọc', 'Hỏi môi giới') + '</div>';
    b += '<div class="sech"><span>Tiện ích</span></div><div class="chips">' + ['i-wifi|Wifi', 'i-pool|Hồ bơi', 'i-gym|Gym', 'i-sea|View biển'].map(function (x) { x = x.split('|'); return '<span class="chip chip--sm">' + ic(x[0]) + x[1] + '</span>'; }).join('') + '</div>';
    return page('Chi tiết căn', b, bb('Bỏ lưu', 'soft') + bb('Chọn giờ xem', 'main', 'i-calendar'));
  }
  function spc(icn, v, k) { return '<div class="spec">' + ic(icn) + '<b>' + v + '</b><span>' + k + '</span></div>'; }

  /* ---------- 08 chon gio ---------- */
  function schedule() {
    var b = '<div class="card" data-q="main" style="margin-top:8px"><div class="big"><b>3</b><span>giờ rảnh đã chọn</span></div><div class="req__s">2 căn của Linh Trần · môi giới chốt một giờ</div></div>';
    b += '<div class="sech"><span>Ngày</span><small>giờ Đà Nẵng</small></div><div class="days">' +
      [['T6', '28', '0'], ['T7', '29', '3', 1], ['CN', '30', '0'], ['T2', '01', '0'], ['T3', '02', '0']].map(function (d) {
        return '<span class="day' + (d[3] ? ' day--on' : '') + '"><span>' + d[0] + '</span><b>' + d[1] + '</b><i>' + d[2] + ' giờ</i></span>';
      }).join('') + '</div>';
    b += '<div class="card mt12"><div class="slots"><span>Sáng</span><div class="sl">' + sl(['08:00', '09:00', '10:00', '11:00'], ['09:00', '10:00']) + '</div>' +
      '<span>Chiều</span><div class="sl">' + sl(['13:00', '14:00', '15:00', '16:00'], ['15:00']) + '</div><span>Tối</span><div class="sl">' + sl(['17:00', '18:00', '19:00', '20:00'], [], ['20:00']) + '</div></div>' +
      '<div class="note" style="margin:10px 0 0">' + ic('i-clock') + '<span>Giờ đã kín của môi giới bị gạch, không chọn được.</span></div></div>';
    b += '<div class="sech"><span>Căn sẽ xem</span></div><div class="grp grp--img">' + mini(L.L4, 'Căn hộ 2PN · Sơn Trà') + mini(L.L8, 'Căn hộ 1PN · Sơn Trà') + '</div>';
    b += '<div class="note">' + ic('i-lock') + '<span>Số ••••••999 của bạn chỉ mở cho Linh Trần khi giờ được chốt.</span></div>';
    return page('Chọn giờ rảnh', b, bb('Gửi 3 giờ rảnh'));
  }
  function sl(arr, on, off) { return arr.map(function (t) { return '<span class="s' + (on.indexOf(t) >= 0 ? ' s--on' : '') + ((off || []).indexOf(t) >= 0 ? ' s--off' : '') + '">' + t + '</span>'; }).join(''); }
  function mini(l, name, right, sub) {
    return '<div class="lr"><span class="lr__ph" style="width:56px;height:56px">' + img(l) + '</span><span class="lr__b"><span class="lr__l1" style="display:block">' + name + '</span><span class="lr__l3" style="display:block">' + (sub || spec(l) + ' · ' + l.district) + '</span></span>' +
      '<span class="lr__side"><span class="lr__pr" style="font-size:15px">' + (right || trs(l.price_vnd)) + '</span></span></div>';
  }

  /* ---------- 09 lich da dat ---------- */
  function booked() {
    var br = BR.linh;
    var b = '<div class="card" data-q="main" style="margin-top:8px"><div class="pricebar" style="margin:0"><div><div class="price">09:00</div><div class="req__t">Thứ Bảy, 29/11</div></div><span class="st st--open">' + ic('i-check', 'ic--s') + 'Đã chốt</span></div>' +
      '<div class="req mt12" style="border-top:1px solid var(--b-line);padding-top:12px">' + av(br) + '<span class="req__b"><span class="req__t">' + br.n + '</span><span class="mono" style="display:block;font-size:14px">' + br.tel + '</span></span></div>' +
      '<div class="map mt12"><img src="' + IMG + 'img/map-' + (THEME === 'dark' ? 'dark' : 'light') + '.png" alt=""></div><div class="addr mt8">' + ic('i-map') + 'Gặp tại căn 2PN · Sơn Trà, rồi sang căn 1PN</div></div>';
    b += '<div class="sech"><span>2 căn sẽ xem</span></div><div class="grp grp--img">' + mini(L.L4, 'Căn hộ 2PN · Sơn Trà') + mini(L.L8, 'Căn hộ 1PN · Sơn Trà') + '</div>';
    b += '<div class="sech"><span>Hỏi ngay tại chỗ</span><a>Xem cả 7</a></div><div class="card"><ol class="ol"><li>Giá thuê đã gồm phí quản lý, internet, gửi xe chưa?</li><li>Điện nước tính giá nhà nước hay giá dịch vụ?</li><li>Cọc mấy tháng, điều kiện lấy lại cọc?</li></ol></div>';
    b += '<div class="sech"><span>Trước khi đi</span></div><div class="card">' + ['Xem sổ hồng hoặc giấy uỷ quyền của người cho thuê', 'Không đặt cọc giữ chỗ cho căn chưa xem tận mắt', 'Mọi khoản tiền đã thoả thuận ghi vào hợp đồng'].map(function (x) { return '<div class="chk">' + ic('i-check') + '<span>' + x + '</span></div>'; }).join('') + '</div>';
    return page('Lịch đã đặt', b, bb('Không đi được', 'soft') + bb('Gọi Linh Trần', 'main', 'i-phone'));
  }

  /* ---------- 10 ai co so ---------- */
  function contacts() {
    var b = '<div class="card" data-q="main" style="margin-top:8px"><div class="big"><b>3</b><span>môi giới đang có số của bạn</span></div>' +
      '<div class="req mt12" style="border-top:1px solid var(--b-line);padding-top:12px">' + ic('i-phone', 'row__ic') + '<span class="req__b"><span class="req__s" style="display:block">Số của bạn</span><span class="mono" style="font-size:15px;color:var(--b-ink)">0977 888 999</span></span></div></div>';
    b += '<div class="sech"><span>Đang có số</span></div><div class="grp">' +
      crow(BR.linh, '2 căn Sơn Trà (2PN, 1PN)', 'Nhận 08:04, 27/11 · xem T7 29/11', '<span class="st st--open">Lịch còn hiệu lực</span>') +
      crow(BR.kevin, 'Trương Quang Được · An Dương Vương', 'Nhận 18:20, 25/11 · đã xem 26/11', '<span class="st st--soon">Giữ tới khi đóng nhu cầu</span>') +
      crow(BR.minh, 'Căn hộ 1PN · Sơn Trà', 'Nhận 10:15, 21/11 · đã xem 22/11', '<span class="st st--soon">Giữ tới khi đóng nhu cầu</span>') + '</div>';
    b += '<div class="sech"><span>Đã gỡ số</span></div><div class="grp">' + crow(BR.ha, 'Căn hộ 1PN · Hải Châu', 'Bạn huỷ lịch 24/11 · số gỡ ngay', '<span class="st st--rented">Đã gỡ</span>') + '</div>';
    b += '<div class="note">' + ic('i-lock') + '<span>Huỷ lịch là số được gỡ ngay. Nhu cầu đóng hoặc hết hạn thì mọi môi giới mất số. Danh sách này chỉ để xem.</span></div>';
    return page('Ai có số của bạn', b);
  }
  function crow(br, homes, when, st) {
    return '<div class="row" style="align-items:flex-start">' + av(br) + '<span class="row__b"><span class="row__t">' + br.n + '</span><span class="row__s">' + homes + '</span><span class="mono" style="margin:2px 0 6px">' + when + '</span>' + st + '</span></div>';
  }

  /* ---------- 11 hoi sau xem (buoi 26/11 voi Kevin Do: L2 da tra loi, hoi L1) ---------- */
  function debrief() {
    var l = L.L1;
    var b = '<div class="prog"><i class="on"></i><i class="on"></i></div><div class="mono" style="margin:8px 4px 0">CĂN 2/2 · ĐÃ XEM 26/11, 09:00 · KEVIN DO</div>';
    b += '<div class="card mt12 hc"><span class="hc__ph">' + img(l) + '</span><span class="req__b"><span class="req__t">Trương Quang Được</span><span class="req__s" style="display:block">' + spec(l) + ' · Ngũ Hành Sơn</span>' +
      '<span class="lr__pr" style="display:block;margin-top:4px">' + trs(l.price_vnd) + '</span></span></div>';
    b += '<div data-q="main"><h2 class="q">Bạn thấy căn này thế nào?</h2><div class="ans">' +
      an('ok', 'i-heart', 'Ưng') + an('no', 'i-x', 'Không ưng') + an('deal', 'i-check', 'Có thể chốt') + an('miss', 'i-clock', 'Không xem được') + '</div></div>';
    b += '<div class="note">' + ic('i-lock') + '<span>Một chạm là đủ, chỉ mình bạn thấy. Bước sau có thể thêm ghi chú.</span></div>';
    b += '<div class="sech"><span>Đã trả lời</span></div><div class="grp grp--img">' + mini(L.L2, 'An Dương Vương', '<span class="st" style="background:var(--acc-teal-soft);color:var(--acc-teal);font-family:var(--f-body)">Có thể chốt</span>') + '</div>';
    return page('Hỏi sau buổi xem', b);
  }
  function an(k, icn, t) { return '<button class="an"><span class="an__i an__i--' + k + '">' + ic(icn) + '</span>' + t + '</button>'; }

  /* ---------- 12 can da ung (thoi diem sau khi nhu cau het han) ---------- */
  function kept() {
    var b = '<div class="card" data-q="main" style="margin-top:8px"><div class="req__t">Nhu cầu 1–2PN Sơn Trà đã hết hạn</div><div class="req__s mt8" style="font-size:14px;line-height:20px">Giữ danh sách căn bạn đã ưng để xem lại? Không trả lời thì vẫn giữ 30 ngày.</div></div>';
    b += '<div class="sech"><span>3 căn đã ưng</span><small>giữ tới 08/01</small></div><div class="grp grp--img">' +
      kr(L.L2, 'An Dương Vương', 'Có thể chốt · xem 26/11', '<span class="st st--open">Còn trống</span>') +
      kr(L.L4, 'Căn hộ 2PN · Sơn Trà', 'Ưng · xem 29/11', '<span class="st st--open">Còn trống</span>') +
      kr(L.L1, 'Trương Quang Được', 'Ưng · xem 26/11', '<span class="st st--rented">Đã cho thuê</span>') + '</div>';
    b += '<div class="note">' + ic('i-eye') + '<span>Danh sách chỉ để xem lại, môi giới không thấy. Căn bị gỡ sẽ ghi "Đã cho thuê".</span></div>';
    return page('Căn bạn đã ưng', b, bb('Không giữ', 'soft') + bb('Giữ danh sách'));
  }
  function kr(l, name, sub, st) {
    return '<div class="lr"><span class="lr__ph" style="width:64px;height:64px">' + img(l) + '</span><span class="lr__b"><span class="lr__l1" style="display:block">' + name + '</span><span class="lr__l2">' + spec(l) + '</span><span class="lr__l3" style="display:block">' + sub + '</span></span>' +
      '<span class="lr__side"><span class="lr__pr" style="font-size:15px">' + trs(l.price_vnd) + '</span>' + st + '</span></div>';
  }

  /* ---------- 13 kho ---------- */
  function kho() {
    var items = [[L.L8, 12.5e6, null, 1], [L.L3, 18e6, null, 0], [L.L4, 20e6, '+18%', 0]];
    var b = '<p class="lede" style="margin:6px 6px 0">Tích căn muốn xem. Môi giới có căn đó sẽ nhận yêu cầu, chưa thấy số của bạn.</p>' +
      '<div class="chips mt12" style="justify-content:space-between;align-items:center"><span class="chip chip--sm">' + ic('i-doc') + '1–2PN · Sơn Trà · ≤ 20 triệu</span><span class="mono">3 CĂN · GIÁ THẤP TRƯỚC</span></div>';
    b += '<div class="grp grp--img mt12" data-q="main">';
    items.forEach(function (x) {
      var l = x[0];
      b += '<div class="lr"><span class="lr__ph">' + img(l) + '</span><span class="lr__b"><span class="lr__l1" style="display:block">' + street(l) + ' · ' + l.district + '</span><span class="lr__l2">' + ic('i-bed') + spec(l) + '</span>' +
        '<span class="lr__l3" style="display:block">' + (x[2] ? '<b style="color:var(--b-soon);font-weight:600">' + x[2] + '</b> so với giá giữa 2PN' : 'Chưa đủ dữ liệu giá 1PN') + '</span></span>' +
        '<span class="lr__side"><span class="lr__pr"><small>từ </small>' + trs(x[1]) + '</span><span class="tick' + (x[3] ? ' tick--on' : '') + '">' + (x[3] ? ic('i-check') : '') + '</span></span></div>';
    });
    b += '</div><div class="note">' + ic('i-tag') + '<span>Một căn có nhiều môi giới thì hiện giá thấp nhất.</span></div>';
    return page('Kho căn khớp', b, bb('Xin xem 1 căn'));
  }

  /* ---------- 14 lich su ---------- */
  function history() {
    var b = '<div class="tiles" data-q="main" style="margin-top:8px"><div class="tile"><b>3</b><span>Đã xem</span></div><div class="tile"><b>1</b><span>Có thể chốt</span></div><div class="tile"><b>1</b><span>Chờ bạn chấm</span></div></div>';
    b += '<div class="sech"><span>Theo ngày xem</span><small>chỉ mình bạn thấy</small></div><div class="grp grp--img">' +
      hr(L.L1, 'Trương Quang Được', '26/11 · Kevin Do', 'Chưa có ghi chú', '<span class="st st--rented">Chưa trả lời</span>') +
      hr(L.L2, 'An Dương Vương', '26/11 · Kevin Do', 'Sáng, thoáng, chủ nhà dễ nói chuyện', '<span class="st" style="background:var(--acc-teal-soft);color:var(--acc-teal)">Có thể chốt</span>') +
      hr(L.L3, 'Căn hộ 1PN · Sơn Trà', '22/11 · Minh Phạm', 'Giá cao hơn ngân sách', '<span class="st st--urgent">Không ưng</span>') + '</div>';
    b += '<div class="note">' + ic('i-message') + '<span>Chạm một căn để sửa ghi chú. Môi giới không thấy ghi chú này.</span></div>';
    return page('Lịch sử căn đã xem', b);
  }
  function hr(l, name, when, note, st) {
    return '<div class="lr"><span class="lr__ph" style="width:64px;height:64px">' + img(l) + '</span><span class="lr__b"><span class="lr__l1" style="display:block">' + name + '</span><span class="mono" style="display:block">' + when + '</span><span class="lr__l3" style="display:block">' + note + '</span></span>' +
      '<span class="lr__side"><span class="lr__pr" style="font-size:15px">' + trs(l.price_vnd) + '</span>' + st + '</span></div>';
  }

  /* ---------- 15 deal ---------- */
  function deal() {
    var l = L.L2;
    var b = '<div class="card hc" style="margin-top:8px"><span class="hc__ph">' + img(l) + '</span><span class="req__b"><span class="req__t">An Dương Vương</span><span class="req__s" style="display:block">' + spec(l) + ' · Ngũ Hành Sơn</span>' +
      '<span class="lr__pr" style="display:block;margin-top:4px">' + trs(l.price_vnd) + '</span><span class="mono">XEM 26/11 · KEVIN DO</span></span></div>';
    b += '<div data-q="main"><h2 class="q">Căn An Dương Vương của bạn giờ thế nào?</h2><div class="grp">' +
      '<button class="row"><span class="an__i an__i--ok">' + ic('i-check') + '</span><span class="row__b"><span class="row__t">Đã đặt cọc / ký</span></span>' + CHEV + '</button>' +
      '<button class="row"><span class="an__i an__i--miss">' + ic('i-message') + '</span><span class="row__b"><span class="row__t">Đang thương lượng</span></span>' + CHEV + '</button>' +
      '<button class="row"><span class="an__i an__i--no">' + ic('i-x') + '</span><span class="row__b"><span class="row__t">Không thuê</span></span>' + CHEV + '</button></div></div>';
    b += '<div class="note">' + ic('i-lock') + '<span>Môi giới chỉ thấy kết quả, không thấy lý do bạn chọn.</span></div>';
    return page('Căn của bạn', b);
  }

  /* ---------- bon trang thai (dung chung, ve tren man De xuat) ---------- */
  function st4(title) {
    var b;
    if (ST === 'loading') {
      b = '<div data-q="main"><div class="sk" style="height:34px;width:60%;margin:8px 4px"></div><div class="sk" style="height:16px;width:45%;margin:0 4px 14px"></div>';
      for (var i = 0; i < 4; i++) b += '<div class="card mt8" style="display:flex;gap:12px"><div class="sk" style="width:74px;height:74px;border-radius:12px"></div><div style="flex:1"><div class="sk" style="height:16px;width:80%"></div><div class="sk mt8" style="height:12px;width:55%"></div><div class="sk mt8" style="height:12px;width:40%"></div></div></div>';
      b += '</div>';
    } else {
      var m = {
        empty: ['i-sparkle', 'Chưa có căn nào', 'Môi giới đang tìm theo nhu cầu 1–2PN Sơn Trà. Căn mới sẽ báo qua bot.', 'Xem Kho căn khớp', 1],
        error: ['i-wifi-off', 'Không kết nối được', 'Kiểm tra mạng rồi thử lại. Lựa chọn của bạn chưa bị mất.', 'Thử lại'],
        expired: ['i-lock', 'Phiên đã hết', 'Mở lại mini app từ bot để tiếp tục.', 'Mở bot']
      }[ST];
      b = '<div class="state" data-q="main"><span class="state__i">' + ic(m[0]) + '</span><h2>' + m[1] + '</h2><p>' + m[2] + '</p><button class="btn' + (m[4] ? ' btn--soft' : '') + '">' + m[3] + '</button></div>';
    }
    return page(title, b);
  }

  var SCREENS = { me: me, language: language, privacy: privacy, profile: profile, request: request, 'request-locked': requestLocked, offers: offers, home: home,
    schedule: schedule, booked: booked, contacts: contacts, debrief: debrief, kept: kept, kho: kho, history: history, deal: deal };
  var TITLES = { offers: T('Đề xuất', 'Offers') };

  function render() {
    var app = document.getElementById('app');
    app.innerHTML = ST === 'ok' ? SCREENS[S]() : st4(TITLES[S] || S);
  }
  /* sprite icon cua mau 08/11 + vai icon them (net, currentColor) */
  var EXTRA = '<symbol id="i-wifi-off" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><path d="M3 3l18 18M8.5 16.5a5 5 0 0 1 7 0M5 12.5a10 10 0 0 1 5-2.6M19 12.5a10 10 0 0 0-2.2-1.6M12 20h.01"/></symbol>';
  fetch(IMG + 'icons.svg').then(function (r) { return r.text(); }).then(function (t) {
    var d = document.createElement('div');
    d.style.display = 'none';
    d.innerHTML = t.replace('</svg>', EXTRA + '</svg>');
    document.body.insertBefore(d, document.body.firstChild);
    render();
    document.body.setAttribute('data-ready', '1');
  });
})();
