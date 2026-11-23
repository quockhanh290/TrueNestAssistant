/* Mau tinh /kho v3. Khong phai code san pham, khong goi mang. Du lieu that: ../mock-renter-2026-11-08/_base/data.js (9 tin RID). Gia nhieu muc, so thi truong, bang gia theo quan la GIA DINH. */
(function () {
  var Q = new URLSearchParams(location.search);
  var scheme = Q.get('scheme') === 'dark' ? 'dark' : 'light';
  var lang = ['vi', 'en', 'ko'].indexOf(Q.get('lang')) >= 0 ? Q.get('lang') : 'vi';
  var state = Q.get('state') || 'data';
  var screen = Q.get('screen') || 'home';
  var bare = Q.get('bare') === '1';
  var pick = Q.get('id') || 'L2';
  var root = document.documentElement;
  root.dataset.scheme = scheme; root.lang = lang;
  var BASE = '../mock-renter-2026-11-08/_base/';

  var T = {
    vi: {
      title: 'Kho TrueNest', city: 'Đà Nẵng', n: 'căn', upd: 'cập nhật hôm nay', filters: 'Bộ lọc', district: 'Quận', price: 'Giá', beds: 'PN', br: 'PN',
      apt: 'Căn hộ', mo: '/tháng', best: 'Giá tốt nhất', shown: 'Giá đang hiện ở trên', also: 'Còn được rao ở', merged: 'Gộp từ {n} tin đăng', one: '1 tin đăng',
      more: 'Xem thêm', ask: 'Xin xem', detail: 'Chi tiết căn', back: 'Quay lại', cnt: 'căn đang có', upd2: 'Cập nhật hôm nay',
      hp: 'Các căn do môi giới đăng trên TrueNest. Tin trùng được gộp thành một căn, bạn thấy một dòng cho mỗi căn.',
      newest: 'Căn mới nhất', all: 'Xem tất cả {n} căn', pt: 'Giá theo quận', ps: 'Trung vị giá thuê mỗi tháng', nd: 'chưa đủ dữ liệu', dist: 'Quận',
      psrc: 'Trung vị của n căn cùng quận, số PN, loại nhà · TrueNest phân tích', prule: 'Ô có dưới 5 căn không hiện giá.',
      lv: 'Các mức giá', lvh: 'Rao ở {n} mức giá', lvs: 'Xem tất cả', same: 'Còn được rao ở mức này', sus: 'Giá có thể sai', cl: 'Đóng',
      lvn: 'Giá lớn trên trang là mức rẻ nhất trong vùng hợp lý. Mức có nhãn "Giá có thể sai" vẫn hiện để bạn tự cân nhắc.',
      priv: 'Số điện thoại môi giới được giữ kín. Bấm "Xin xem" để mở bot khách TrueNest trên Telegram và đặt lịch xem.',
      specs: 'Thông số', amen: 'Tiện ích', hl: 'Điểm nổi bật', mk: 'Giá so với khu', area: 'Khu vực', mapn: 'Vị trí chính xác chỉ hiện sau khi chốt lịch xem.',
      mapl: 'bản đồ phường', mk1: 'Thấp hơn {p}% so với trung vị khu', mksrc: 'Dựa trên n={n} căn cùng quận, số PN, loại nhà · TrueNest phân tích',
      p25: 'P25', med: 'Trung vị', p75: 'P75', you: 'Căn này',
      k: { bed: 'Phòng ngủ', bath: 'Phòng tắm', area: 'Diện tích', furn: 'Nội thất', avail: 'Dọn vào từ', lease: 'Hợp đồng tối thiểu', dep: 'Tiền cọc', pet: 'Thú cưng', fee: 'Phí quản lý', bal: 'Ban công', view: 'View' },
      v: { full: 'Đầy đủ', yes: 'Cho phép', no: 'Không', se: 'Đông Nam', sea: 'Biển', m: '{n} tháng', fee: '450k/tháng' },
      empty: ['Không có căn khớp', 'Thử nới khoảng giá hoặc bỏ bớt bộ lọc.', 'Xóa bộ lọc'], err: ['Không tải được', 'Kiểm tra kết nối mạng rồi thử lại.', 'Thử lại'],
      loading: 'Đang tải', cmpT: 'So sánh', cmpL: 'Ô tô nhẹ = tốt nhất trong các căn đã chọn', clear: 'Xóa', apply: 'Xem kết quả ({n})',
      f: { sort: 'Sắp xếp', s: ['Mới nhất', 'Giá thấp đến cao', 'Giá cao đến thấp'], d: 'Quận', p: 'Giá', pp: ['Mọi mức giá', 'Dưới 8 triệu', '8 - 15 triệu', '15 - 25 triệu', 'Trên 25 triệu'], b: 'Phòng ngủ', t: 'Loại nhà', tt: ['Căn hộ', 'Nhà', 'Studio', 'Biệt thự'] },
      amenN: { wifi: 'Wifi', pool: 'Hồ bơi', gym: 'Gym', elevator: 'Thang máy', security: 'An ninh 24/7', parking: 'Chỗ để xe', washing_machine: 'Máy giặt', ac: 'Điều hòa', cleaning: 'Dọn phòng', balcony: 'Ban công' },
      theme: 'Đổi sáng/tối'
    },
    en: {
      title: 'TrueNest Listings', city: 'Da Nang', n: 'listings', upd: 'updated today', filters: 'Filters', district: 'District', price: 'Price', beds: 'BR', br: 'BR',
      apt: 'Apartment', mo: '/mo', best: 'Best price', shown: 'Price shown above', also: 'Also listed at', merged: 'Merged from {n} posts', one: '1 post',
      more: 'Load more', ask: 'Request', detail: 'Listing', back: 'Back', cnt: 'listings available', upd2: 'Updated today',
      hp: 'Homes posted by brokers on TrueNest. Duplicate posts are merged, so you see one line per home.',
      newest: 'Newest listings', all: 'See all {n} listings', pt: 'Price by district', ps: 'Median monthly rent', nd: 'not enough data', dist: 'District',
      psrc: 'Median of n homes in the same district, bedrooms and type · TrueNest analysis', prule: 'Cells with fewer than 5 homes show no price.',
      lv: 'Price levels', lvh: 'Listed at {n} prices', lvs: 'See all', same: 'Also listed at this price', sus: 'Price may be wrong', cl: 'Close',
      lvn: 'The large price on the page is the lowest one in a reasonable range. Prices marked "Price may be wrong" are still shown so you can judge.',
      priv: 'The broker\'s phone number stays private. Tap "Request" to open the TrueNest client bot on Telegram and book a viewing.',
      specs: 'Details', amen: 'Amenities', hl: 'Highlights', mk: 'Price vs area', area: 'Area', mapn: 'The exact location appears after a viewing is booked.',
      mapl: 'ward map', mk1: '{p}% below the area median', mksrc: 'Based on n={n} homes in the same district, bedrooms and type · TrueNest analysis',
      p25: 'P25', med: 'Median', p75: 'P75', you: 'This home',
      k: { bed: 'Bedrooms', bath: 'Bathrooms', area: 'Area', furn: 'Furnishing', avail: 'Move in from', lease: 'Minimum lease', dep: 'Deposit', pet: 'Pets', fee: 'Management fee', bal: 'Balcony', view: 'View' },
      v: { full: 'Full', yes: 'Allowed', no: 'Not allowed', se: 'South-east', sea: 'Sea', m: '{n} months', fee: '450k/mo' },
      empty: ['No matching places', 'Try a wider price range or fewer filters.', 'Clear filters'], err: ['Could not load', 'Check your connection and try again.', 'Try again'],
      loading: 'Loading', cmpT: 'Compare', cmpL: 'Soft highlight = best among the selected places', clear: 'Clear', apply: 'Show results ({n})',
      f: { sort: 'Sort', s: ['Newest', 'Price: low to high', 'Price: high to low'], d: 'District', p: 'Price', pp: ['Any price', 'Under 8M', '8 - 15M', '15 - 25M', 'Over 25M'], b: 'Bedrooms', t: 'Type', tt: ['Apartment', 'House', 'Studio', 'Villa'] },
      amenN: { wifi: 'Wifi', pool: 'Pool', gym: 'Gym', elevator: 'Elevator', security: '24/7 security', parking: 'Parking', washing_machine: 'Washer', ac: 'Air con', cleaning: 'Cleaning', balcony: 'Balcony' },
      theme: 'Toggle light/dark'
    },
    ko: {
      title: 'TrueNest 매물', city: '다낭', n: '개', upd: '오늘 업데이트', filters: '필터', district: '구', price: '가격', beds: '침실', br: '침실',
      apt: '아파트', mo: '/월', best: '최저가', shown: '위에 표시된 가격', also: '다른 가격', merged: '{n}개 게시물 통합', one: '게시물 1개',
      more: '더 보기', ask: '문의', detail: '매물 상세', back: '뒤로', cnt: '개 매물', upd2: '오늘 업데이트',
      hp: '중개인이 TrueNest에 올린 매물입니다. 중복 게시물은 하나로 합쳐 집마다 한 줄로 보여 드립니다.',
      newest: '최신 매물', all: '전체 {n}개 보기', pt: '지역별 가격', ps: '월세 중앙값', nd: '데이터 부족', dist: '구',
      psrc: '같은 구, 침실 수, 유형 n개 매물의 중앙값 · TrueNest 분석', prule: '5개 미만인 칸은 가격을 표시하지 않습니다.',
      lv: '가격대', lvh: '{n}개 가격으로 게시됨', lvs: '전체 보기', same: '이 가격으로도 게시됨', sus: '가격 오류 가능', cl: '닫기',
      lvn: '페이지의 큰 가격은 합리적인 범위에서 가장 낮은 가격입니다. "가격 오류 가능" 표시가 있는 가격도 직접 판단하실 수 있도록 보여 드립니다.',
      priv: '중개인 전화번호는 공개되지 않습니다. "문의"를 누르면 Telegram 고객 봇이 열리고 방문 예약을 할 수 있습니다.',
      specs: '상세 정보', amen: '편의시설', hl: '하이라이트', mk: '지역 대비 가격', area: '지역', mapn: '정확한 위치는 방문 일정이 확정된 뒤 표시됩니다.',
      mapl: '동 지도', mk1: '지역 중앙값보다 {p}% 낮음', mksrc: '같은 구, 침실 수, 유형 n={n}개 매물 기준 · TrueNest 분석',
      p25: 'P25', med: '중앙값', p75: 'P75', you: '이 매물',
      k: { bed: '침실', bath: '욕실', area: '면적', furn: '가구', avail: '입주 가능일', lease: '최소 계약', dep: '보증금', pet: '반려동물', fee: '관리비', bal: '발코니', view: '전망' },
      v: { full: '풀옵션', yes: '가능', no: '불가', se: '남동향', sea: '바다', m: '{n}개월', fee: '월 45만' },
      empty: ['일치하는 매물이 없습니다', '가격 범위를 넓히거나 필터를 줄여 보세요.', '필터 지우기'], err: ['불러오지 못했습니다', '네트워크 연결을 확인하고 다시 시도하세요.', '다시 시도'],
      loading: '불러오는 중', cmpT: '비교', cmpL: '연한 배경 = 선택한 매물 중 최고', clear: '지우기', apply: '결과 보기 ({n})',
      f: { sort: '정렬', s: ['최신순', '낮은 가격순', '높은 가격순'], d: '구', p: '가격', pp: ['전체 가격', '800만 미만', '800 - 1,500만', '1,500 - 2,500만', '2,500만 초과'], b: '침실', t: '유형', tt: ['아파트', '주택', '스튜디오', '빌라'] },
      amenN: { wifi: '와이파이', pool: '수영장', gym: '헬스장', elevator: '엘리베이터', security: '24시간 보안', parking: '주차', washing_machine: '세탁기', ac: '에어컨', cleaning: '청소', balcony: '발코니' },
      theme: '밝게/어둡게'
    }
  };
  var t = T[lang];
  function f(s, o) { return s.replace(/\{(\w+)\}/g, function (_, k) { return o[k]; }); }

  var DN = { 'Ngũ Hành Sơn': { en: 'Ngu Hanh Son', ko: '응우한선' }, 'Sơn Trà': { en: 'Son Tra', ko: '선짜' }, 'Hải Châu': { en: 'Hai Chau', ko: '하이저우' }, 'Cẩm Lệ': { en: 'Cam Le', ko: '껌레' }, 'Thanh Khê': { en: 'Thanh Khe', ko: '타인케' }, 'An Hải Bắc': { en: 'An Hai Bac', ko: '안하이박' } };
  function dn(s) { return lang === 'vi' || !DN[s] ? s : DN[s][lang]; }

  var IC = {
    pin: '<path d="M12 21s-7-6.2-7-11a7 7 0 0114 0c0 4.8-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/>',
    cal: '<path d="M4 6h16v14H4zM4 10h16M8 3v4M16 3v4"/>', photo: '<path d="M4 5h16v14H4zM4 16l5-5 4 4 3-3 4 4"/><circle cx="9" cy="9" r="1.2"/>',
    down: '<path d="M6 9l6 6 6-6"/>', back: '<path d="M15 5l-7 7 7 7"/>', right: '<path d="M9 5l7 7-7 7"/>', moon: '<path d="M20 14a8 8 0 11-10-10 6.5 6.5 0 0010 10z"/>',
    filter: '<path d="M4 6h16M7 12h10M10 18h4"/>', warn: '<path d="M12 4l9 16H3zM12 10v4M12 17v.01"/>', tag: '<path d="M3 12V4h8l10 10-8 8zM7.5 8v.01"/>',
    lock: '<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 018 0v3"/>', wifi: '<path d="M3 9a14 14 0 0118 0M6 12.5a9.5 9.5 0 0112 0M9 16a5 5 0 016 0M12 19.5v.01"/>',
    bed: '<path d="M3 18V7M3 14h18v4M21 14v-3a3 3 0 00-3-3h-7v6"/><circle cx="7" cy="11" r="1.6"/>', bath: '<path d="M4 12h16v3a4 4 0 01-4 4H8a4 4 0 01-4-4zM6 12V6a2 2 0 013.5-1.3M7 19l-1 2M17 19l1 2"/>',
    ruler: '<path d="M3 17L17 3l4 4L7 21zM8 12l2 2M11 9l2 2M14 6l2 2"/>', sofa: '<path d="M5 11V8a2 2 0 012-2h10a2 2 0 012 2v3M3 13a2 2 0 014 0v2h10v-2a2 2 0 014 0v5H3zM6 18v2M18 18v2"/>',
    doc: '<path d="M6 3h9l4 4v14H6zM14 3v5h5M9 13h7M9 17h7"/>', coin: '<circle cx="12" cy="12" r="9"/><path d="M12 7v10M9.5 9.5c0-1.3 1.2-2 2.5-2s2.5.7 2.5 2-1.2 1.8-2.5 2-2.5.7-2.5 2 1.2 2 2.5 2 2.5-.7 2.5-2"/>',
    paw: '<circle cx="7" cy="10" r="1.7"/><circle cx="11" cy="6.5" r="1.7"/><circle cx="16" cy="7.5" r="1.7"/><circle cx="19" cy="12" r="1.7"/><path d="M8 18c0-3 2-5 4-5s4 2 4 5c0 2-2 2-4 1.2C10 20 8 20 8 18z"/>',
    fee: '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2zM9 8h6M9 12h6"/>', compass: '<circle cx="12" cy="12" r="9"/><path d="M15.5 8.5l-2 5-5 2 2-5z"/>', wave: '<path d="M3 15c3 0 3-3 6-3s3 3 6 3 3-3 6-3M3 20c3 0 3-3 6-3s3 3 6 3 3-3 6-3M3 10c3 0 3-3 6-3s3 3 6 3 3-3 6-3"/>',
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6l1.4 1.4M17 17l1.4 1.4M5.6 18.4L7 17M17 7l1.4-1.4"/>',
    check: '<path d="M5 12l5 5 9-10"/>', sparkle: '<path d="M12 3l2 6 6 2-6 2-2 6-2-6-6-2 6-2z"/>', search: '<circle cx="11" cy="11" r="7"/><path d="M20 20l-4-4"/>',
    wifiOff: '<path d="M3 9a14 14 0 0118 0M6 12.5a9.5 9.5 0 0112 0M9 16a5 5 0 016 0M4 4l16 16"/>', info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8v.01"/>', ac: '<path d="M4 7h16v6H4zM8 17l-1 3M12 17v3M16 17l1 3"/>',
    car: '<path d="M4 16V12l2-5h12l2 5v4zM4 16h16M7.5 13v.01M16.5 13v.01M6 16v2M18 16v2"/>', wash: '<rect x="5" y="3" width="14" height="18" rx="2"/><circle cx="12" cy="13" r="4"/><path d="M8 6.5v.01M11 6.5h4"/>',
    shield: '<path d="M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z"/>', up: '<path d="M4 20V10M10 20V4M16 20v-8M22 20H2"/>', brush: '<path d="M4 20l8-8M12 12l6-9 3 3-9 6zM4 20c3 0 4-2 4-4"/>'
  };
  function ic(n, c) { return '<svg class="i ' + (c || '') + '" viewBox="0 0 24 24" aria-hidden="true">' + IC[n] + '</svg>'; }

  function money(p) {
    if (lang === 'vi') return (p / 1e6).toLocaleString('vi-VN', { maximumFractionDigits: 1 }) + 'tr';
    if (lang === 'en') return (p / 1e6).toLocaleString('en-US', { maximumFractionDigits: 1 }) + 'M';
    return Math.round(p / 1e4).toLocaleString('en-US') + '만';
  }
  function bedsTxt(n) { return lang === 'ko' ? t.br + ' ' + n : n + ' ' + t.br; }
  function typeTxt(l) { return t.apt + ' · ' + bedsTxt(l.bedrooms); }
  function place(l) { var a = dn(l.ward), b = dn(l.district); return l.ward && l.ward !== l.district ? a + ', ' + b : b; }
  function dmy(s) { var a = s.split('-'); return a[2] + '/' + a[1] + '/' + a[0]; }

  var NAMES = ['Hà', 'Minh', 'Lan', 'Khôi', 'Thảo', 'Nam', 'Vy', 'Phúc'];
  // GIA DINH: nhieu muc gia cho hai tin that
  var MULTI = {
    L1: { others: [13500000], counts: [[12500000, 2], [13500000, 1]], suspect: [], copies: 3 },
    L2: { others: [18500000, 175000000], counts: [[17500000, 1], [18500000, 2], [175000000, 1]], suspect: [175000000], copies: 4 }
  };

  var D = (window.MOCK && window.MOCK.listings || []).filter(function (l) { return l.status === 'available'; });
  var ORDER = ['L1', 'L2', 'L7', 'L3', 'L8', 'L4'];
  var L = ORDER.map(function (id) { return D.filter(function (x) { return x.id === id; })[0]; }).filter(Boolean);
  L.forEach(function (l, i) { l._i = i; l.name = NAMES[i]; l.m = MULTI[l.id]; });
  function img(l, k) { return BASE + l.photos[k || 0]; }

  function row(l) {
    var m = l.m, lines = '';
    lines += '<div class="l1">' + typeTxt(l) + '</div><div class="l2">' + l.area_m2 + ' m² · ' + place(l) + '</div>';
    lines += '<div class="l3">' + (m ? ic('tag', 's') + f(t.merged, { n: m.copies }) : '<span class="av a' + (l._i % 6 + 1) + '">' + l.name[0] + '</span>' + l.name) + '</div>';
    if (m) {
      var fine = m.others.filter(function (p) { return m.suspect.indexOf(p) < 0; });
      if (fine.length) lines += '<div class="l4">' + t.also + ' ' + fine.map(money).join(', ') + '</div>';
      if (m.suspect.length) lines += '<span class="flag">' + ic('warn') + money(m.suspect[0]) + ' · ' + t.sus + '</span>';
    }
    return '<a class="row" href="?screen=detail&id=' + l.id + '&scheme=' + scheme + '&lang=' + lang + (bare ? '&bare=1' : '') + '" style="color:inherit;text-decoration:none">' +
      '<div class="th"><img src="' + img(l) + '" alt=""><span class="bdg">' + ic('photo') + l.photo_total + '</span></div>' +
      '<div class="tx">' + lines + '</div>' +
      '<div class="rc"><div class="price">' + money(l.price_vnd) + '<small>' + t.mo + '</small></div>' + (m ? '<span class="best">' + t.best + '</span>' : '') + '<div class="upd">' + (23 - l._i) + '/11</div></div></a>';
  }
  function skRow() { return '<div class="row sk"><div class="th"></div><div class="tx"><div class="sb" style="width:70%"></div><div class="sb" style="width:90%"></div><div class="sb" style="width:45%"></div></div><div class="rc"><div class="sb" style="width:60px;height:18px"></div></div></div>'; }

  function top(title, back) {
    return '<div class="top">' + (back ? '<button class="ibtn" aria-label="' + t.back + '">' + ic('back') + '</button>' : '<button class="logo">TN</button>') + '<h1>' + title + '</h1>' +
      '<button class="lang">' + lang.toUpperCase() + ic('down', 's') + '</button><button class="ibtn" aria-label="' + t.theme + '">' + ic('moon') + '</button></div>';
  }
  function chips() {
    return '<div class="chips"><button class="chip">' + ic('filter', 's') + t.filters + '</button><button class="chip">' + t.district + ic('down', 's') + '</button><button class="chip">' + t.price + ic('down', 's') + '</button><button class="chip">' + t.beds + ic('down', 's') + '</button></div>';
  }

  function home() {
    var rows = L.slice(0, 3).map(row).join('');
    var heads = ['1 ' + t.br, '2 ' + t.br, '3 ' + t.br];
    var tb = [['Hải Châu', 11, 15.5, 24], ['Sơn Trà', 12, 17, 25], ['Ngũ Hành Sơn', 12.5, 16, null], ['Thanh Khê', 8, 12, null], ['Cẩm Lệ', null, 10.5, null]];
    function cell(v) { return v == null ? '<td class="nd">' + t.nd + '</td>' : '<td>' + money(v * 1e6) + '</td>'; }
    var table = '<table><tr><th>' + t.dist + '</th>' + heads.map(function (h) { return '<th>' + h + '</th>'; }).join('') + '</tr>' + tb.map(function (r) { return '<tr><td>' + dn(r[0]) + '</td>' + r.slice(1).map(cell).join('') + '</tr>'; }).join('') + '</table>';
    return top(t.title) +
      '<div class="hero"><div class="k">' + t.city + ' · ' + t.upd2 + '</div><div class="big"><span class="num">23</span><span>' + t.cnt + '</span></div><p>' + t.hp + '</p></div>' +
      chips() +
      '<div class="sech"><h2>' + t.newest + '</h2></div><div class="group">' + rows + '</div>' +
      '<div style="padding:12px var(--gut) 0"><a class="btn" style="width:100%">' + f(t.all, { n: 23 }) + '</a></div>' +
      '<div class="sech" style="padding-top:26px"><h2>' + t.pt + '</h2><span>' + t.ps + '</span></div>' +
      '<div class="pt"><div class="tabs">' + t.f.tt.map(function (x, i) { return '<button class="chip' + (i ? '' : ' on') + '">' + x + '</button>'; }).join('') + '</div>' + table + '</div>' +
      '<div class="pn">' + t.psrc + '<br>' + t.prule + '</div>';
  }

  function list() {
    var body;
    if (state === 'loading') body = '<div class="group" aria-label="' + t.loading + '">' + [1, 2, 3, 4, 5, 6].map(skRow).join('') + '</div>';
    else if (state === 'empty') body = '<div class="state"><div class="ic">' + ic('search') + '</div><h2>' + t.empty[0] + '</h2><p>' + t.empty[1] + '</p><button class="btn sec">' + t.empty[2] + '</button></div>';
    else if (state === 'error') body = '<div class="state"><div class="ic">' + ic('wifiOff') + '</div><h2>' + t.err[0] + '</h2><p>' + t.err[1] + '</p><button class="btn">' + t.err[2] + '</button></div>';
    else body = '<div class="group">' + L.map(row).join('') + '</div><button class="more">' + t.more + '</button><div class="end">&nbsp;</div>';
    var sub = t.city + ' · ' + (state === 'data' ? '23 ' + t.n + ' · ' + t.upd : (state === 'empty' ? '0 ' + t.n : t.upd));
    return top(t.title) + '<div class="sub">' + sub + '</div>' + chips() + body;
  }

  function filterSheet() {
    function g(h, items, on) { return '<div class="fg"><small>' + h + '</small><div class="tags">' + items.map(function (x, i) { return '<button class="chip' + (on.indexOf(i) >= 0 ? ' on' : '') + '">' + x + '</button>'; }).join('') + '</div></div>'; }
    var d = ['Hải Châu', 'Sơn Trà', 'Ngũ Hành Sơn', 'Thanh Khê', 'Cẩm Lệ'].map(dn);
    return '<div class="scrim"></div><div class="sheet"><div class="grab"></div><div class="sh"><b>' + t.filters + '</b><button class="ibtn" aria-label="' + t.cl + '">' + ic('right').replace('M9 5l7 7-7 7', 'M6 6l12 12M18 6L6 18') + '</button></div><div class="body">' +
      g(t.f.d, d, [1]) + g(t.f.p, t.f.pp, [2]) + g(t.f.b, ['1', '2', '3', '4+'], [1]) + g(t.f.t, t.f.tt, [0]) + g(t.f.sort, t.f.s, [0]) +
      '</div><div class="ft"><button class="btn sec">' + t.clear + '</button><button class="btn">' + f(t.apply, { n: 6 }) + '</button></div></div>';
  }

  function priceSheet(l) {
    var m = l.m;
    var rows = m.counts.map(function (c, i) {
      var sus = m.suspect.indexOf(c[0]) >= 0;
      var low = i === 0 && !sus;
      return '<div class="lv' + (low ? ' lo' : '') + (sus ? ' fl' : '') + '"><span class="p">' + money(c[0]) + '<small>' + t.mo + '</small></span><span class="t">' + (low ? t.best : t.same) + '<small>' + (c[1] === 1 ? t.one : (lang === 'vi' ? c[1] + ' tin đăng' : lang === 'en' ? c[1] + ' posts' : '게시물 ' + c[1] + '개')) + '</small>' + (sus ? '<span class="flag">' + ic('warn') + t.sus + '</span>' : '') + '</span></div>';
    }).join('');
    return '<div class="scrim"></div><div class="sheet"><div class="grab"></div><div class="sh"><b>' + t.lv + '</b><span>' + ic('cal', 's') + '23/11/2026</span></div><div class="body">' + rows + '<div class="lnote">' + t.lvn + '</div></div><div class="ft"><button class="btn sec">' + t.cl + '</button></div></div>';
  }

  function detail(l) {
    var m = l.m, pics = l.photos.length;
    var hl = { vi: ['Mới bàn giao'], en: ['Newly handed over'], ko: ['신규 인도'] }[lang];
    var amen = l.amenities.map(function (a) { var k = a.toLowerCase(); return { k: k, n: t.amenN[k] || a }; });
    var amIc = { wifi: 'wifi', pool: 'wave', gym: 'up', elevator: 'up', security: 'shield', parking: 'car', washing_machine: 'wash', ac: 'ac', cleaning: 'brush', balcony: 'sun' };
    var K = t.k, V = t.v;
    var sp = [['bed', 'blue', K.bed, l.bedrooms], ['bath', 'teal', K.bath, l.bathrooms], ['ruler', 'purple', K.area, l.area_m2 + ' m²'], ['sofa', 'orange', K.furn, V.full],
      ['cal', 'green', K.avail, dmy(l.available_from)], ['doc', 'blue', K.lease, f(V.m, { n: 6 })], ['coin', 'red', K.dep, f(V.m, { n: 2 })], ['paw', 'orange', K.pet, V.yes],
      ['fee', 'purple', K.fee, V.fee], ['compass', 'teal', K.bal, V.se]];
    var spec = sp.map(function (s) { return '<div class="sp"><span class="ib" style="background:var(--acc-' + s[1] + '-soft);color:var(--acc-' + s[1] + ')">' + ic(s[0]) + '</span><div style="min-width:0"><small>' + s[2] + '</small><b' + (typeof s[3] === 'number' ? ' class="num"' : '') + '>' + s[3] + '</b></div></div>'; }).join('');
    // gia dinh: n=14, P25 14, trung vi 16.5, P75 19; thang 11..24
    var sc = function (v) { return ((v - 12) / 14 * 100).toFixed(1) + '%'; };
    var title = lang === 'vi' ? l.title_vi : lang === 'en' ? l.title_en : typeTxt(l) + ' · ' + dn(l.district);
    var mp = m ? '<button class="mp"><span>' + ic('tag') + '<b>' + f(t.lvh, { n: m.counts.length }) + '</b></span><span class="ch">' + t.lvs + ic('right', 's') + '</span></button>' : '';
    return top(t.detail, true) +
      '<div class="car"><img src="' + img(l) + '" alt=""><span class="bdg">' + ic('photo') + '1/' + l.photo_total + '</span></div>' +
      '<div class="dh"><div class="pr"><span class="num">' + money(l.price_vnd) + '</span><small>' + t.mo + '</small>' + (m ? '<span class="best">' + t.best + '</span>' : '') + '</div>' + mp +
      '<h2>' + title + ' · ' + l.area_m2 + ' m²</h2><div class="ad">' + ic('pin', 's') + place(l) + '</div></div>' +
      '<div class="brk"><span class="av a' + (l._i % 6 + 1) + '">' + l.name[0] + '</span><div><b>' + (m ? f(t.merged, { n: m.copies }) : l.name) + '</b><span class="t">' + (lang === 'vi' ? 'Yêu cầu được gửi tới mọi môi giới đang rao căn này' : lang === 'en' ? 'The request goes to every broker listing this home' : '이 매물을 등록한 모든 중개인에게 요청이 전달됩니다') + '</span></div></div>' +
      '<div class="priv">' + ic('lock') + '<span>' + t.priv + '</span></div>' +
      '<div class="blk" id="sp"><h3>' + t.specs + '</h3><div class="spec">' + spec + '</div></div>' +
      '<div class="blk"><h3>' + t.amen + '</h3><div class="tags">' + amen.map(function (a) { return '<span class="tag">' + ic(amIc[a.k] || 'check') + a.n + '</span>'; }).join('') + '</div></div>' +
      '<div class="blk"><h3>' + t.hl + '</h3><div class="tags">' + hl.map(function (a) { return '<span class="tag hl">' + ic('sparkle') + a + '</span>'; }).join('') + '</div></div>' +
      '<div class="blk" id="mk"><h3>' + t.mk + '</h3><div class="mk"><div class="v">' + f(t.mk1, { p: 5 }) + '</div><div class="rng"><span class="box" style="left:' + sc(15.5) + ';width:' + (((21 - 15.5) / 14) * 100).toFixed(1) + '%"></span><span class="tk" style="left:' + sc(18.5) + '"></span><span class="you" style="left:' + sc(17.5) + '"><em>' + t.you + ' ' + money(17.5e6) + '</em></span></div>' +
      '<div class="rl"><div>' + t.p25 + '<b>' + money(15.5e6) + '</b></div><div>' + t.med + '<b>' + money(18.5e6) + '</b></div><div>' + t.p75 + '<b>' + money(21e6) + '</b></div></div><div class="src">' + f(t.mksrc, { n: 14 }) + '</div></div></div>' +
      '<div class="blk"><h3>' + t.area + '</h3><div class="map">' + ic('pin') + t.mapl + ' · ' + place(l) + '</div><div class="mapn">' + f(t.mapn, {}) + '</div></div>' +
      '<div class="pad"></div><div class="bar"><a class="btn">' + t.ask + '</a></div>';
  }

  function compare() {
    var c = [L[0], L[1], L[5]]; // L1, L2, L5
    var Kk = t.k;
    function best(vals, hi) { var b = hi ? Math.max.apply(0, vals) : Math.min.apply(0, vals); return vals.map(function (v) { return v === b; }); }
    function r(label, vals, shown, flags) { return '<div class="cr"><div>' + label + '</div>' + vals.map(function (v, i) { return '<div class="' + (flags && flags[i] ? 'bt ' : '') + (typeof v === 'number' ? 'num' : '') + '">' + shown[i] + '</div>'; }).join('') + '</div>'; }
    var pr = c.map(function (l) { return l.price_vnd; }), ar = c.map(function (l) { return l.area_m2; }), bd = c.map(function (l) { return l.bedrooms; }), ba = c.map(function (l) { return l.bathrooms; });
    var dep = lang === 'vi' ? ['1 tháng', '2 tháng', '—'] : lang === 'en' ? ['1 month', '2 months', '—'] : ['1개월', '2개월', '—'];
    var hd = '<div class="hd"><div></div>' + c.map(function (l) { return '<div><div class="th"><img src="' + img(l) + '" alt=""></div>' + dn(l.district) + '<span class="pp">' + money(l.price_vnd) + '</span></div>'; }).join('') + '</div>';
    return top(t.cmpT, true) + '<div class="lgd"><i></i>' + t.cmpL + '</div><div style="height:10px"></div><div class="cmp">' + hd +
      r(t.price, pr, pr.map(function (p) { return money(p) + t.mo; }), best(pr, false)) +
      r(Kk.bed, bd, bd, best(bd, true)) + r(Kk.bath, ba, ba, best(ba, true)) + r(Kk.area, ar, ar.map(function (a) { return a + ' m²'; }), best(ar, true)) +
      r(Kk.furn, ['a', 'b', 'c'], [t.v.full, t.v.full, t.v.full], null) + r(Kk.dep, dep, dep, null) + r(Kk.pet, ['a', 'b', 'c'], [t.v.no, t.v.yes, '—'], null) + '</div><div style="height:28px"></div>';
  }

  function ctl() {
    if (bare) return '';
    var q = function (k, v) { var p = new URLSearchParams(location.search); p.set(k, v); return '?' + p.toString(); };
    return '<div class="ctl"><b>MAU</b>' + ['home', 'list', 'filter', 'detail', 'sheet', 'compare'].map(function (s) { return '<a href="' + q('screen', s) + '">' + s + '</a>'; }).join('') +
      '|' + ['light', 'dark'].map(function (s) { return '<a href="' + q('scheme', s) + '">' + s + '</a>'; }).join('') + '|' + ['vi', 'en', 'ko'].map(function (s) { return '<a href="' + q('lang', s) + '">' + s + '</a>'; }).join('') +
      '|' + ['data', 'loading', 'empty', 'error'].map(function (s) { return '<a href="' + q('state', s) + '">' + s + '</a>'; }).join('') + '</div>';
  }

  var l5 = L.filter(function (x) { return x.id === pick; })[0] || L[0];
  var out;
  if (screen === 'home') out = home();
  else if (screen === 'list') out = list();
  else if (screen === 'filter') out = list() + filterSheet();
  else if (screen === 'detail') out = detail(l5);
  else if (screen === 'sheet') out = detail(l5) + priceSheet(l5);
  else if (screen === 'compare') out = compare();
  document.body.innerHTML = ctl() + '<div id="app">' + out + '</div>';
  document.title = 'Kho TrueNest mau v3 - ' + screen;
  if (screen === 'filter' || screen === 'sheet') document.body.style.overflow = 'hidden';
})();
