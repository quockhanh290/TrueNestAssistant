/* Mẫu /kho: dữ liệu bịa, không logic thật, không gọi mạng. Trường khớp API kho. */
(function () {
  'use strict';
  var P = new URLSearchParams(location.search);
  var S = {
    screen: P.get('screen') || 'list', state: P.get('state') || 'data', lang: P.get('lang') || 'vi',
    sheet: P.get('sheet') === '1', id: parseInt(P.get('id') || '1', 10), bare: P.get('bare') === '1',
    sel: { d: [], b: [], t: [], price: 'any', sort: 'new' },
    cmp: (P.get('cmp') || '').split(',').filter(Boolean).map(Number).slice(0, 4), quick: (P.get('quick') || '').split(',').filter(Boolean), scroll: P.get('scroll') || '',
    user: P.get('login') === '1' ? { name: 'Khanh' } : null, saved: (P.get('saved') || '').split(',').filter(Boolean).map(Number)
  };
  if (P.get('pre') === '1') { S.sel = { d: ['nhs', 'st'], b: ['2'], t: ['apt'], price: '8-15', sort: 'asc' }; }

  var IC = {
    pin: '<path d="M12 21s-7-6.2-7-11a7 7 0 0114 0c0 4.8-7 11-7 11z"/><circle cx="12" cy="10" r="2.5"/>',
    bed: '<path d="M3 18v-7a2 2 0 012-2h14a2 2 0 012 2v7M3 15h18M7 9V7h5v2"/>',
    bath: '<path d="M4 12h16v3a4 4 0 01-4 4H8a4 4 0 01-4-4zM6 12V6a2 2 0 014 0M7 19l-1 2M17 19l1 2"/>',
    area: '<path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/>',
    layers: '<path d="M12 3l9 5-9 5-9-5zM3 13l9 5 9-5"/>',
    sofa: '<path d="M5 11V8a2 2 0 012-2h10a2 2 0 012 2v3M3 13a2 2 0 014 0v2h10v-2a2 2 0 014 0v4H3z"/>',
    cal: '<path d="M4 6h16v14H4zM4 10h16M8 3v4M16 3v4"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    wallet: '<path d="M3 7h16a2 2 0 012 2v9a2 2 0 01-2 2H5a2 2 0 01-2-2zM3 7l2-3h12M16 14h2"/>',
    paw: '<circle cx="7" cy="10" r="1.6"/><circle cx="10" cy="6" r="1.6"/><circle cx="14" cy="6" r="1.6"/><circle cx="17" cy="10" r="1.6"/><path d="M8 17c0-3 2-4.5 4-4.5s4 1.5 4 4.5c0 2-2 2-4 2s-4 0-4-2z"/>',
    receipt: '<path d="M6 3h12v18l-3-2-3 2-3-2-3 2zM9 8h6M9 12h6"/>',
    bolt: '<path d="M13 3L5 14h6l-1 7 8-11h-6z"/>',
    drop: '<path d="M12 3s6 6.5 6 11a6 6 0 01-12 0c0-4.5 6-11 6-11z"/>',
    compass: '<circle cx="12" cy="12" r="9"/><path d="M15.5 8.5l-2 5-5 2 2-5z"/>',
    filter: '<path d="M4 6h16M7 12h10M10 18h4"/>',
    down: '<path d="M6 9l6 6 6-6"/>',
    back: '<path d="M15 5l-7 7 7 7"/>',
    close: '<path d="M6 6l12 12M18 6L6 18"/>',
    check: '<path d="M5 12l5 5 9-10"/>',
    photo: '<path d="M4 5h16v14H4zM4 16l5-5 4 4 3-3 4 4"/><circle cx="9" cy="9" r="1.2"/>',
    home: '<path d="M3 11l9-7 9 7M5 10v10h14V10M10 20v-6h4v6"/>',
    eye: '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    retry: '<path d="M20 12a8 8 0 11-3-6.2M20 4v5h-5"/>',
    warn: '<path d="M12 3l10 18H2zM12 10v5M12 18v.01"/>',
    search: '<circle cx="11" cy="11" r="6"/><path d="M16 16l4 4"/>',
    moon: '<path d="M20 14a8 8 0 11-10-10 6.5 6.5 0 0010 10z"/>',
    sun: '<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5L19 19M5 19l1.5-1.5M17.5 6.5L19 5"/>',
    scale: '<path d="M4 20V9M10 20V4M16 20v-8M22 20H2"/>',
    plus: '<path d="M12 5v14M5 12h14"/>',
    tick: '<rect x="4" y="4" width="16" height="16" rx="4"/>',
    heart: '<path d="M12 20s-8-5-8-11a4.5 4.5 0 018-2.8A4.5 4.5 0 0120 9c0 6-8 11-8 11z"/>',
    plane: '<path d="M21 4L3 11l6 2 2 6 3-4 4 3zM9 13l12-9"/>',
    lock: '<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 018 0v3"/>',
    user: '<circle cx="12" cy="8" r="4"/><path d="M4 20c0-4 4-6 8-6s8 2 8 6"/>',
    info: '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8v.01"/>'
  };
  function ic(n, c) { return '<svg class="i ' + (c || '') + '" viewBox="0 0 24 24" aria-hidden="true">' + IC[n] + '</svg>'; }

  var T = {
    vi: {
      title: 'Kho TrueNest', sub: function (n) { return 'Căn cho thuê Đà Nẵng · ' + n + ' căn · cập nhật hôm nay'; },
      filters: 'Bộ lọc', district: 'Quận', price: 'Giá', beds: 'Phòng ngủ', type: 'Loại nhà', sort: 'Sắp xếp',
      sorts: { new: 'Mới nhất', asc: 'Giá thấp đến cao', desc: 'Giá cao đến thấp', area: 'Diện tích lớn nhất' },
      prices: { any: 'Mọi mức giá', '0-8': 'Dưới 8 triệu', '8-15': '8 - 15 triệu', '15-25': '15 - 25 triệu', '25+': 'Trên 25 triệu' },
      studio: 'Studio', pn: 'PN', wc: 'WC', ask: 'Xin xem', askL: 'Xin xem căn này', perMonth: '₫/tháng', posts: 'tin', photos: 'ảnh',
      clear: 'Xóa', show: function (n) { return 'Xem ' + n + ' căn'; }, loadMore: 'Xem thêm', end: 'Hết danh sách. Dữ liệu mẫu.',
      detail: 'Chi tiết căn', share: 'Gộp từ', fromPosts: function (n) { return 'Gộp từ ' + n + ' tin đăng'; }, onePost: '1 tin đăng',
      specs: 'Thông số', amen: 'Tiện ích', hl: 'Điểm nổi bật',
      privacy: 'Số điện thoại môi giới được giữ kín. Bấm "Xin xem" để môi giới liên hệ lại với bạn qua Telegram.',
      emptyT: 'Không có căn khớp', emptyP: 'Thử nới khoảng giá hoặc bỏ bớt quận.', emptyB: 'Xóa bộ lọc',
      errT: 'Không tải được danh sách', errP: 'Kiểm tra kết nối mạng rồi thử lại.', errB: 'Thử lại',
      rlT: 'Quá nhiều yêu cầu', rlP: 'Bạn đã tải trang quá nhanh. Vui lòng chờ một chút rồi thử lại.', rlB: 'Thử lại sau 30 giây', code: 'Mã 429',
      loading: 'Đang tải', theme: 'Đổi sáng/tối',
      quick: { sea: 'Gần biển', pet: 'Nuôi thú cưng', u10: 'Dưới 10 tr' },
      cmpTitle: 'So sánh', cmpBtn: function (n) { return 'So sánh (' + n + ')'; }, cmpAdd: 'Thêm vào so sánh', cmpIn: 'Đã chọn so sánh', cmpMax: 'Tối đa 4 căn',
      cmpSaved: 'Lưu trên trình duyệt này', cmpClear: 'Bỏ chọn', cmpPick: 'Chọn căn để so sánh', cmpLegend: 'Ô tô nhẹ = tốt nhất trong các căn đã chọn', cmpMatch: 'Điểm khớp với hồ sơ của bạn có trong bot khách.', cmpNone: 'Chọn ít nhất 2 căn để so sánh.',
      mk: { head: 'Giá so với khu', below: function (n) { return 'Thấp hơn ' + n + '% so với trung vị khu'; }, same: 'Ngang trung vị khu (chênh không quá 5%)', above: function (n) { return 'Cao hơn ' + n + '% so với trung vị khu'; },
        lack: function (n) { return 'Chưa đủ dữ liệu (n=' + n + ')'; }, lackP: 'Cần ít nhất 10 tin cùng quận, số PN, loại nhà mới so giá được.', p25: 'P25', med: 'Trung vị', p75: 'P75', you: 'Căn này',
        nt: function (d, n, med, lo, hi) { return 'Nhà Tốt (đến ' + d + ', 30 ngày, n=' + n + '): giá chào, gồm tin đã gỡ; trung vị ' + med + ', ' + lo + '-' + hi + '.'; },
        tn: function (n) { return 'Dựa trên n=' + n + ' tin cùng quận, số PN, loại nhà · TrueNest phân tích'; } },
      k: { price: 'Giá / tháng', vs: 'So với trung vị khu', district: 'Quận / phường', bed: 'Phòng ngủ', bath: 'Phòng tắm', area: 'Diện tích', floor: 'Tầng', furn: 'Nội thất', avail: 'Dọn vào từ', lease: 'Hợp đồng tối thiểu', dep: 'Tiền cọc', pet: 'Thú cưng', fee: 'Phí quản lý', elec: 'Điện', water: 'Nước', bal: 'Hướng ban công' },
      type_: { apt: 'Căn hộ', house: 'Nhà nguyên căn', studio: 'Studio', villa: 'Biệt thự' },
      furn: { full: 'Đầy đủ', basic: 'Cơ bản', none: 'Không có' }, pet: { yes: 'Được nuôi', no: 'Không', ask: 'Hỏi chủ nhà' },
      incl: 'Đã gồm', months: function (n) { return n + ' tháng'; }, floor: function (n) { return String(n); }, now: 'Có thể dọn ngay',
      am: { pool: 'Hồ bơi', gym: 'Phòng gym', park: 'Chỗ để xe', lift: 'Thang máy', ac: 'Máy lạnh', wash: 'Máy giặt', sec: 'Bảo vệ 24/7', kit: 'Bếp riêng', wifi: 'Wifi' }
    },
    en: {
      title: 'TrueNest Listings', sub: function (n) { return 'Da Nang rentals · ' + n + ' listings · updated today'; },
      filters: 'Filters', district: 'District', price: 'Price', beds: 'Bedrooms', type: 'Type', sort: 'Sort',
      sorts: { new: 'Newest', asc: 'Price: low to high', desc: 'Price: high to low', area: 'Largest area' },
      prices: { any: 'Any price', '0-8': 'Under 8M', '8-15': '8 - 15M', '15-25': '15 - 25M', '25+': 'Over 25M' },
      studio: 'Studio', pn: 'BR', wc: 'BA', ask: 'Request', askL: 'Request a viewing', perMonth: '₫/mo', posts: 'posts', photos: 'photos',
      clear: 'Clear', show: function (n) { return 'Show ' + n + ' places'; }, loadMore: 'Load more', end: 'End of list. Sample data.',
      detail: 'Listing', share: 'Merged from', fromPosts: function (n) { return 'Merged from ' + n + ' posts'; }, onePost: '1 post',
      specs: 'Details', amen: 'Amenities', hl: 'Highlights',
      privacy: 'The broker\'s phone number stays private. Tap "Request" and the broker will contact you via Telegram.',
      emptyT: 'No matching places', emptyP: 'Try a wider price range or fewer districts.', emptyB: 'Clear filters',
      errT: 'Could not load the list', errP: 'Check your connection and try again.', errB: 'Try again',
      rlT: 'Too many requests', rlP: 'You loaded the page too fast. Please wait a moment and try again.', rlB: 'Try again in 30 s', code: 'Error 429',
      loading: 'Loading', theme: 'Toggle light/dark',
      quick: { sea: 'Near beach', pet: 'Pets allowed', u10: 'Under 10M' },
      cmpTitle: 'Compare', cmpBtn: function (n) { return 'Compare (' + n + ')'; }, cmpAdd: 'Add to compare', cmpIn: 'Added to compare', cmpMax: 'Up to 4 places',
      cmpSaved: 'Saved in this browser', cmpClear: 'Clear', cmpPick: 'Select places to compare', cmpLegend: 'Soft highlight = best among the selected places', cmpMatch: 'Match score for your profile is available in the client bot.', cmpNone: 'Select at least 2 places to compare.',
      mk: { head: 'Price vs area', below: function (n) { return n + '% below the area median'; }, same: 'In line with the area median (within 5%)', above: function (n) { return n + '% above the area median'; },
        lack: function (n) { return 'Not enough data (n=' + n + ')'; }, lackP: 'At least 10 listings of the same district, bedrooms and type are needed to compare prices.', p25: 'P25', med: 'Median', p75: 'P75', you: 'This place',
        nt: function (d, n, med, lo, hi) { return 'Nhà Tốt (to ' + d + ', 30 days, n=' + n + '): asking prices, incl. delisted; median ' + med + ', ' + lo + '-' + hi + '.'; },
        tn: function (n) { return 'Based on n=' + n + ' listings of the same district, bedrooms and type · TrueNest analysis'; } },
      k: { price: 'Price / month', vs: 'vs area median', district: 'District / ward', bed: 'Bedrooms', bath: 'Bathrooms', area: 'Area', floor: 'Floor', furn: 'Furnishing', avail: 'Available from', lease: 'Minimum lease', dep: 'Deposit', pet: 'Pets', fee: 'Management fee', elec: 'Electricity', water: 'Water', bal: 'Balcony faces' },
      type_: { apt: 'Apartment', house: 'House', studio: 'Studio', villa: 'Villa' },
      furn: { full: 'Fully furnished', basic: 'Basic', none: 'Unfurnished' }, pet: { yes: 'Allowed', no: 'Not allowed', ask: 'Ask owner' },
      incl: 'Included', months: function (n) { return n + (n === 1 ? ' month' : ' months'); }, floor: function (n) { return String(n); }, now: 'Available now',
      am: { pool: 'Pool', gym: 'Gym', park: 'Parking', lift: 'Elevator', ac: 'Air con', wash: 'Washer', sec: '24/7 security', kit: 'Private kitchen', wifi: 'Wifi' }
    }
  };

  /* Chữ mới + bản dịch ko/zh/ru: BẢN DỊCH MẪU (chưa soát), thiếu khoá thì rơi về tiếng Anh. */
  function merge(base, ov) {
    var o = {}, k;
    for (k in base) { o[k] = base[k]; }
    for (k in ov) { o[k] = (typeof ov[k] === 'object' && ov[k] && base[k] && typeof base[k] === 'object') ? merge(base[k], ov[k]) : ov[k]; }
    return o;
  }
  var NEW = {
    vi: {
      privacy: 'Số điện thoại môi giới được giữ kín. Bấm "Xin xem" để mở bot khách TrueNest trên Telegram và đặt lịch xem.',
      lg: { btn: 'Đăng nhập bằng Telegram', hint: 'Đăng nhập bằng Telegram để lưu', title: 'Đăng nhập', why: 'Dùng cùng tài khoản bot khách, shortlist và nhu cầu của bạn đi theo.', temp: 'Chưa đăng nhập: so sánh và ẩn chỉ lưu tạm trên trình duyệt này.', out: 'Đăng xuất', save: 'Lưu', saved: 'Đã lưu', skip: 'Bỏ qua', match: 'Điểm khớp', matchLock: 'Điểm khớp với nhu cầu của bạn: đăng nhập để xem', matchTxt: 'với nhu cầu của bạn', matchV: function (n) { return 'Khớp ' + n + '%'; }, needSave: 'Lưu bộ lọc thành nhu cầu', short: function (n) { return 'Shortlist ' + n + ' căn'; }, login: 'Đăng nhập', hello: 'Xin chào' },
      mp: { head: 'Khu vực', label: function (w, d) { return 'Khu vực: phường ' + w + ', ' + d + ' — vị trí chính xác chỉ hiện sau khi chốt lịch xem'; } },
      mk: { head: 'Giá so với khu', lv: { vlo: function (a) { return 'Rất thấp so với trung vị khu (−' + a + '%)'; }, lo: function (a) { return 'Thấp hơn ' + a + '% so với trung vị khu'; }, eq: function () { return 'Ngang trung vị khu (chênh không quá 5%)'; }, hi: function (a) { return 'Cao hơn ' + a + '% so với trung vị khu'; }, vhi: function (a) { return 'Rất cao so với trung vị khu (+' + a + '%)'; } }, lack: function (n) { return 'Chưa đủ dữ liệu thị trường (n=' + n + ')'; }, lackP: 'Cần ít nhất 5 tin cùng quận, số PN, loại nhà mới so giá được.', p25: 'P25', med: 'Trung vị', p75: 'P75', you: 'Căn này', tn: function (n) { return 'Dựa trên n=' + n + ' tin cùng quận, số PN, loại nhà · TrueNest phân tích'; } }
    },
    en: {
      privacy: 'The broker\'s phone number stays private. Tap "Request" to open the TrueNest client bot on Telegram and book a viewing.',
      lg: { btn: 'Log in with Telegram', hint: 'Log in with Telegram to save', title: 'Log in', why: 'Same account as the client bot: your shortlist and needs follow you.', temp: 'Not logged in: compare and hide are kept only in this browser.', out: 'Log out', save: 'Save', saved: 'Saved', skip: 'Skip', match: 'Match', matchLock: 'Match score for your needs: log in to see', matchTxt: 'with your needs', matchV: function (n) { return 'Match ' + n + '%'; }, needSave: 'Save filters as a need', short: function (n) { return 'Shortlist: ' + n; }, login: 'Log in', hello: 'Hello' },
      mp: { head: 'Area', label: function (w, d) { return 'Area: ' + w + ' ward, ' + d + ' — the exact location is shown only after a viewing is confirmed'; } },
      mk: { head: 'Price vs area', lv: { vlo: function (a) { return 'Very low vs area median (−' + a + '%)'; }, lo: function (a) { return a + '% below the area median'; }, eq: function () { return 'In line with the area median (within 5%)'; }, hi: function (a) { return a + '% above the area median'; }, vhi: function (a) { return 'Very high vs area median (+' + a + '%)'; } }, lack: function (n) { return 'Not enough market data (n=' + n + ')'; }, lackP: 'At least 5 listings of the same district, bedrooms and type are needed to compare prices.', p25: 'P25', med: 'Median', p75: 'P75', you: 'This place', tn: function (n) { return 'Based on n=' + n + ' listings of the same district, bedrooms and type · TrueNest analysis'; } }
    },
    ko: {
      title: 'TrueNest 매물', sub: function (n) { return '다낭 임대 · ' + n + '개 · 오늘 업데이트'; }, filters: '필터', district: '구', price: '가격', beds: '침실', type: '유형', sort: '정렬',
      sorts: { new: '최신순', asc: '낮은 가격순', desc: '높은 가격순', area: '큰 면적순' }, studio: '스튜디오', pn: '침실', ask: '문의', perMonth: '₫/월', loadMore: '더 보기', detail: '매물 상세', specs: '상세 정보', amen: '편의시설', hl: '하이라이트',
      privacy: '중개인 전화번호는 공개되지 않습니다. "문의"를 누르면 Telegram 고객 봇이 열리고 방문 예약을 할 수 있습니다.',
      quick: { sea: '해변 근처', pet: '반려동물 가능', u10: '1천만 이하' },
      cmpTitle: '비교', cmpBtn: function (n) { return '비교 (' + n + ')'; }, cmpAdd: '비교에 추가', cmpIn: '비교에 추가됨', cmpMax: '최대 4개', cmpSaved: '이 브라우저에 저장', cmpClear: '해제', cmpLegend: '연한 표시 = 선택한 매물 중 최고', cmpMatch: '맞춤 점수는 고객 봇에서 확인할 수 있습니다.',
      k: { price: '월세', vs: '지역 중앙값 대비', district: '구 / 동', bed: '침실', bath: '욕실', area: '면적', floor: '층', furn: '가구', avail: '입주 가능일', lease: '최소 계약', dep: '보증금', pet: '반려동물', fee: '관리비', elec: '전기', water: '수도', bal: '발코니 방향' },
      type_: { apt: '아파트', house: '주택', studio: '스튜디오', villa: '빌라' }, furn: { full: '풀옵션', basic: '기본', none: '없음' }, pet: { yes: '가능', no: '불가', ask: '집주인 문의' },
      incl: '포함', months: function (n) { return n + '개월'; }, now: '즉시 입주',
      am: { pool: '수영장', gym: '헬스장', park: '주차', lift: '엘리베이터', ac: '에어컨', wash: '세탁기', sec: '24시간 경비', kit: '독립 주방', wifi: 'Wi-Fi' },
      lg: { btn: 'Telegram으로 로그인', hint: '저장하려면 Telegram으로 로그인', title: '로그인', why: '고객 봇과 같은 계정: 숏리스트와 조건이 함께 이어집니다.', temp: '로그아웃 상태: 비교와 숨김은 이 브라우저에만 임시 저장됩니다.', out: '로그아웃', save: '저장', saved: '저장됨', skip: '건너뛰기', match: '일치도', matchLock: '내 조건 일치도: 로그인 후 확인', matchTxt: '(내 조건 기준)', matchV: function (n) { return '일치 ' + n + '%'; }, needSave: '필터를 조건으로 저장', short: function (n) { return '숏리스트 ' + n; }, login: '로그인', hello: '안녕하세요' },
      mp: { head: '지역', label: function (w, d) { return '지역: ' + w + ' 동, ' + d + ' — 정확한 위치는 방문 일정 확정 후 공개됩니다'; } },
      mk: { head: '지역 대비 가격', lv: { vlo: function (a) { return '지역 중앙값보다 매우 낮음 (−' + a + '%)'; }, lo: function (a) { return '지역 중앙값보다 ' + a + '% 낮음'; }, eq: function () { return '지역 중앙값 수준 (±5% 이내)'; }, hi: function (a) { return '지역 중앙값보다 ' + a + '% 높음'; }, vhi: function (a) { return '지역 중앙값보다 매우 높음 (+' + a + '%)'; } }, lack: function (n) { return '시장 데이터 부족 (n=' + n + ')'; }, lackP: '가격 비교에는 같은 지역 매물이 5개 이상 필요합니다.', med: '중앙값', you: '이 매물', tn: function (n) { return 'n=' + n + '개 동일 지역 매물 기준 · TrueNest 분석'; } }
    },
    zh: {
      title: 'TrueNest 房源', sub: function (n) { return '岘港租房 · ' + n + ' 套 · 今日更新'; }, filters: '筛选', district: '区', price: '价格', beds: '卧室', type: '类型', sort: '排序',
      sorts: { new: '最新', asc: '价格从低到高', desc: '价格从高到低', area: '面积最大' }, studio: '开间', pn: '卧', ask: '咨询', perMonth: '₫/月', loadMore: '查看更多', detail: '房源详情', specs: '详细信息', amen: '配套设施', hl: '亮点',
      privacy: '经纪人电话不公开。点击“咨询”将打开 Telegram 客户机器人，可预约看房。',
      quick: { sea: '靠近海滩', pet: '可养宠物', u10: '1000万以下' },
      cmpTitle: '对比', cmpBtn: function (n) { return '对比 (' + n + ')'; }, cmpAdd: '加入对比', cmpIn: '已加入对比', cmpMax: '最多 4 套', cmpSaved: '保存在此浏览器', cmpClear: '清除', cmpLegend: '浅色标记 = 所选房源中最优', cmpMatch: '匹配分数请在客户机器人中查看。',
      k: { price: '月租', vs: '对比区域中位数', district: '区 / 坊', bed: '卧室', bath: '卫生间', area: '面积', floor: '楼层', furn: '家具', avail: '可入住日期', lease: '最短租期', dep: '押金', pet: '宠物', fee: '物业费', elec: '电费', water: '水费', bal: '阳台朝向' },
      type_: { apt: '公寓', house: '独栋房屋', studio: '开间', villa: '别墅' }, furn: { full: '家具齐全', basic: '基础', none: '无' }, pet: { yes: '允许', no: '不允许', ask: '询问房东' },
      incl: '已包含', months: function (n) { return n + ' 个月'; }, now: '可立即入住',
      am: { pool: '泳池', gym: '健身房', park: '停车位', lift: '电梯', ac: '空调', wash: '洗衣机', sec: '24小时保安', kit: '独立厨房', wifi: 'Wi-Fi' },
      lg: { btn: '使用 Telegram 登录', hint: '使用 Telegram 登录后保存', title: '登录', why: '与客户机器人同一账号，收藏和需求会同步。', temp: '未登录：对比和隐藏仅临时保存在此浏览器。', out: '退出登录', save: '收藏', saved: '已收藏', skip: '跳过', match: '匹配度', matchLock: '与您需求的匹配度：登录后查看', matchTxt: '（与您的需求）', matchV: function (n) { return '匹配 ' + n + '%'; }, needSave: '将筛选保存为需求', short: function (n) { return '收藏 ' + n; }, login: '登录', hello: '你好' },
      mp: { head: '区域', label: function (w, d) { return '区域：' + w + ' 坊，' + d + ' — 确认看房时间后才显示确切位置'; } },
      mk: { head: '价格对比区域', lv: { vlo: function (a) { return '远低于区域中位数 (−' + a + '%)'; }, lo: function (a) { return '低于区域中位数 ' + a + '%'; }, eq: function () { return '与区域中位数持平（±5% 以内）'; }, hi: function (a) { return '高于区域中位数 ' + a + '%'; }, vhi: function (a) { return '远高于区域中位数 (+' + a + '%)'; } }, lack: function (n) { return '市场数据不足 (n=' + n + ')'; }, lackP: '同区域至少需要 5 条房源才能比较价格。', med: '中位数', you: '本房源', tn: function (n) { return '基于同区域 n=' + n + ' 条房源 · TrueNest 分析'; } }
    },
    ru: {
      title: 'Объекты TrueNest', sub: function (n) { return 'Аренда в Дананге · ' + n + ' · обновлено сегодня'; }, filters: 'Фильтры', district: 'Район', price: 'Цена', beds: 'Спальни', type: 'Тип', sort: 'Порядок',
      sorts: { new: 'Новые', asc: 'Сначала дешевле', desc: 'Сначала дороже', area: 'Большая площадь' }, studio: 'Студия', pn: 'спал.', ask: 'Запрос', perMonth: '₫/мес', loadMore: 'Показать ещё', detail: 'Объект', specs: 'Характеристики', amen: 'Удобства', hl: 'Особенности',
      privacy: 'Телефон брокера скрыт. Нажмите «Запрос», чтобы открыть клиентский бот TrueNest в Telegram и записаться на просмотр.',
      quick: { sea: 'Рядом с морем', pet: 'С питомцами', u10: 'До 10 млн' },
      cmpTitle: 'Сравнение', cmpBtn: function (n) { return 'Сравнить (' + n + ')'; }, cmpAdd: 'Добавить к сравнению', cmpIn: 'Добавлено', cmpMax: 'Не более 4', cmpSaved: 'Хранится в этом браузере', cmpClear: 'Сбросить', cmpLegend: 'Выделение = лучшее среди выбранных', cmpMatch: 'Оценка совпадения доступна в клиентском боте.',
      k: { price: 'Цена / мес', vs: 'К медиане района', district: 'Район / квартал', bed: 'Спальни', bath: 'Ванные', area: 'Площадь', floor: 'Этаж', furn: 'Мебель', avail: 'Заезд с', lease: 'Мин. срок', dep: 'Залог', pet: 'Питомцы', fee: 'Управление', elec: 'Электричество', water: 'Вода', bal: 'Балкон' },
      type_: { apt: 'Квартира', house: 'Дом', studio: 'Студия', villa: 'Вилла' }, furn: { full: 'Полностью', basic: 'Базовая', none: 'Нет' }, pet: { yes: 'Можно', no: 'Нельзя', ask: 'Уточнить у владельца' },
      incl: 'Включено', months: function (n) { return n + ' мес.'; }, now: 'Можно сразу',
      am: { pool: 'Бассейн', gym: 'Спортзал', park: 'Парковка', lift: 'Лифт', ac: 'Кондиционер', wash: 'Стиралка', sec: 'Охрана 24/7', kit: 'Своя кухня', wifi: 'Wi-Fi' },
      lg: { btn: 'Войти через Telegram', hint: 'Войдите через Telegram, чтобы сохранить', title: 'Вход', why: 'Тот же аккаунт, что в клиентском боте: шортлист и запросы с вами.', temp: 'Без входа сравнение и скрытие хранятся только в этом браузере.', out: 'Выйти', save: 'Сохранить', saved: 'Сохранено', skip: 'Пропустить', match: 'Совпадение', matchLock: 'Совпадение с вашим запросом: войдите', matchTxt: 'с вашим запросом', matchV: function (n) { return 'Совп. ' + n + '%'; }, needSave: 'Сохранить фильтры как запрос', short: function (n) { return 'Шортлист: ' + n; }, login: 'Войти', hello: 'Здравствуйте' },
      mp: { head: 'Район', label: function (w, d) { return 'Район: ' + w + ', ' + d + ' — точное место показывается после подтверждения просмотра'; } },
      mk: { head: 'Цена к району', lv: { vlo: function (a) { return 'Намного ниже медианы района (−' + a + '%)'; }, lo: function (a) { return 'На ' + a + '% ниже медианы района'; }, eq: function () { return 'На уровне медианы района (в пределах 5%)'; }, hi: function (a) { return 'На ' + a + '% выше медианы района'; }, vhi: function (a) { return 'Намного выше медианы района (+' + a + '%)'; } }, lack: function (n) { return 'Недостаточно рыночных данных (n=' + n + ')'; }, lackP: 'Для сравнения нужно минимум 5 объектов в районе.', med: 'Медиана', you: 'Этот объект', tn: function (n) { return 'По n=' + n + ' объектам района · анализ TrueNest'; } }
    }
  };
  T.vi = merge(T.vi, NEW.vi); T.en = merge(T.en, NEW.en);
  ['ko', 'zh', 'ru'].forEach(function (c) { T[c] = merge(T.en, NEW[c]); });
  var DN = { nhs: 'Ngũ Hành Sơn', st: 'Sơn Trà', hc: 'Hải Châu', tk: 'Thanh Khê', cl: 'Cẩm Lệ', lc: 'Liên Chiểu' };

  /* Dữ liệu mẫu rõ ràng là bịa: tên môi giới "Mẫu", giá và số liệu không có thật. */
  var L = [
    { id: 1, price_vnd: 12500000, copies: 3, broker: { name: 'Môi giới Mẫu A' }, district: 'Ngũ Hành Sơn', ward: 'Mỹ An', property_type: 'apt', bedrooms: 2, bathrooms: 2, area_m2: 68, floor_number: 12, furnishing: 'full', available_from: '2026-12-01', min_lease_months: 6, deposit_months: 2, pet_policy: 'ask', management_fee: 0, electricity_price: 3500, water_price: 20000, balcony_direction: { vi: 'Đông Nam', en: 'Southeast' }, amenities: ['pool', 'gym', 'park', 'lift', 'ac', 'wash'], highlights: [{ vi: 'Cách biển Mỹ Khê 300 m, đi bộ 4 phút', en: '300 m to My Khe beach, 4 min on foot' }, { vi: 'Tầng cao, view biển, không bị che', en: 'High floor, unobstructed sea view' }, { vi: 'Nội thất mới, vào ở ngay', en: 'New furniture, move in right away' }], photo_count: 14 },
    { id: 2, price_vnd: 8500000, copies: 1, broker: { name: 'Môi giới Mẫu B' }, district: 'Hải Châu', ward: 'Thạch Thang', property_type: 'studio', bedrooms: 0, bathrooms: 1, area_m2: 32, floor_number: 5, furnishing: 'basic', available_from: null, min_lease_months: 3, deposit_months: 1, pet_policy: 'no', management_fee: 150000, electricity_price: 3800, water_price: 18000, balcony_direction: null, amenities: ['lift', 'ac', 'wifi'], highlights: [{ vi: 'Gần cầu Rồng và chợ Hàn', en: 'Near Dragon Bridge and Han Market' }], photo_count: 8 },
    { id: 3, price_vnd: 18000000, copies: 2, broker: { name: 'Môi giới Mẫu C' }, district: 'Sơn Trà', ward: 'Mân Thái', property_type: 'house', bedrooms: 3, bathrooms: 3, area_m2: 120, floor_number: 1, furnishing: 'full', available_from: '2026-11-25', min_lease_months: 12, deposit_months: 2, pet_policy: 'yes', management_fee: 0, electricity_price: 3500, water_price: 20000, balcony_direction: { vi: 'Đông', en: 'East' }, amenities: ['park', 'ac', 'wash', 'kit', 'sec'], highlights: [{ vi: 'Nhà 3 tầng, sân nhỏ, nuôi được thú cưng', en: '3-storey house, small yard, pets welcome' }], photo_count: 21 },
    { id: 4, price_vnd: 26500000, copies: 1, broker: { name: 'Môi giới Mẫu D' }, district: 'Ngũ Hành Sơn', ward: 'Hòa Hải', property_type: 'villa', bedrooms: 4, bathrooms: 4, area_m2: 220, floor_number: 1, furnishing: 'full', available_from: '2027-01-05', min_lease_months: 12, deposit_months: 3, pet_policy: 'ask', management_fee: 500000, electricity_price: 3500, water_price: 22000, balcony_direction: { vi: 'Nam', en: 'South' }, amenities: ['pool', 'park', 'ac', 'wash', 'kit', 'sec'], highlights: [{ vi: 'Hồ bơi riêng, cách biển 5 phút xe', en: 'Private pool, 5 min drive to the beach' }], photo_count: 30 },
    { id: 5, price_vnd: 6200000, copies: 1, broker: { name: 'Môi giới Mẫu E' }, district: 'Thanh Khê', ward: 'Chính Gián', property_type: 'apt', bedrooms: 1, bathrooms: 1, area_m2: 40, floor_number: 3, furnishing: 'basic', available_from: null, min_lease_months: 6, deposit_months: 1, pet_policy: 'no', management_fee: 0, electricity_price: 3800, water_price: 18000, balcony_direction: null, amenities: ['ac', 'wifi'], highlights: [], photo_count: 6 },
    { id: 6, price_vnd: 14000000, copies: 2, broker: { name: 'Môi giới Mẫu F' }, district: 'Sơn Trà', ward: 'An Hải Bắc', property_type: 'apt', bedrooms: 2, bathrooms: 2, area_m2: 75, floor_number: 8, furnishing: 'full', available_from: '2026-12-15', min_lease_months: 6, deposit_months: 2, pet_policy: 'yes', management_fee: 0, electricity_price: 3500, water_price: 20000, balcony_direction: { vi: 'Tây Nam', en: 'Southwest' }, amenities: ['pool', 'gym', 'lift', 'ac', 'sec'], highlights: [{ vi: 'Gần cầu Sông Hàn, nhiều quán cà phê', en: 'Near Han River Bridge, lots of cafes' }], photo_count: 12 },
    { id: 7, price_vnd: 19500000, copies: 2, broker: { name: 'Môi giới Mẫu G' }, district: 'Hải Châu', ward: 'Hòa Cường Bắc', property_type: 'house', bedrooms: 3, bathrooms: 3, area_m2: 96, floor_number: 1, furnishing: 'basic', available_from: '2026-12-10', min_lease_months: 12, deposit_months: 2, pet_policy: 'yes', management_fee: 0, electricity_price: 3500, water_price: 20000, balcony_direction: { vi: 'Bắc', en: 'North' }, amenities: ['park', 'ac', 'kit'], highlights: [{ vi: 'Nhà phố 3 tầng, hẻm ô tô', en: '3-storey townhouse, car-accessible alley' }], photo_count: 17 }
  ];

  /* Số liệu thị trường BỊA, đúng định dạng hàm thật: n>=10 mới so giá; <=5% là 'ngang'. */
  var MK = {
    1: { med: 14200000, p25: 11000000, p75: 17000000, n: 12 },
    2: { med: 8200000, p25: 7000000, p75: 10000000, n: 9 },
    3: { med: 15000000, p25: 12500000, p75: 17500000, n: 6 },
    4: { med: 28000000, p25: 22000000, p75: 35000000, n: 3 },
    5: { med: 8000000, p25: 6800000, p75: 9500000, n: 5 },
    6: { med: 12900000, p25: 11000000, p75: 15500000, n: 11 },
    7: { med: 21000000, p25: 18000000, p75: 24500000, n: 8 }
  };
  var MATCH = { 1: 82, 2: 64, 3: 71, 4: 48, 5: 77, 6: 69, 7: 74 };
  /* 5 mức theo độ lệch so với trung vị: +-5% là ngang, +-15% là rất thấp/rất cao. n<5: không so. */
  function pos(x) {
    var m = MK[x.id];
    if (!m || m.n < 5) { return null; }
    var p = Math.round((x.price_vnd - m.med) / m.med * 100), a = Math.abs(p);
    var k = a <= 5 ? 'eq' : (p < 0 ? (a >= 15 ? 'vlo' : 'lo') : (a >= 15 ? 'vhi' : 'hi'));
    return { pct: p, k: k, a: a, c: k === 'eq' ? 'eq' : (p < 0 ? 'dn' : (k === 'vhi' ? 'vup' : 'up')) };
  }
  function t() { return T[S.lang]; }
  function num(v, sp) {
    var L = S.lang, m = Math.round(v / 1e5) / 10, d = (m % 1 === 0) ? String(m) : m.toFixed(1);
    if (L === 'ko') { return fmtN(Math.round(v / 1e4)) + '만'; }
    if (L === 'zh') { return Math.round(v / 1e4) + '万'; }
    if (L === 'ru') { return d.replace('.', ',') + ' млн'; }
    return L === 'vi' ? d.replace('.', ',') + (sp ? ' tr' : 'tr') : d + 'M';
  }
  function fmtM(v) { return num(v, false); }
  function posTag(x) {
    var q = pos(x); if (!q) { return ''; }
    var ar = q.pct < 0 ? '↓' : '↑', tx = q.k === 'eq' ? '≈' : ar + ((q.k === 'vlo' || q.k === 'vhi') ? ar : '') + ' ' + q.a + '%';
    return '<span class="pos ' + q.c + '">' + tx + '</span>';
  }
  function fmtP(v) { return num(v, true); }
  function fmtN(v) { return String(v).replace(/\B(?=(\d{3})+(?!\d))/g, (S.lang === 'vi' || S.lang === 'ru') ? '.' : ','); }
  function fmtD(d) {
    if (!d) return t().now;
    var a = d.split('-');
    if (S.lang === 'vi') return a[2] + '/' + a[1] + '/' + a[0];
    if (S.lang === 'ru') return a[2] + '.' + a[1] + '.' + a[0];
    if (S.lang === 'ko' || S.lang === 'zh') return a[0] + '-' + a[1] + '-' + a[2];
    return ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][+a[1] - 1] + ' ' + (+a[2]) + ', ' + a[0];
  }
  function title(x) {
    var b = x.bedrooms === 0 ? '' : ' · ' + x.bedrooms + ' ' + t().pn;
    return t().type_[x.property_type] + b + ' · ' + x.area_m2 + ' m²';
  }
  function short(x) { return (x.property_type === 'house' && S.lang === 'vi' ? 'Nhà' : t().type_[x.property_type]) + (x.bedrooms === 0 ? '' : ' · ' + x.bedrooms + ' ' + t().pn); }
  function ini(n) { return n.replace('Môi giới ', '').slice(0, 1) + '·'; }
  function avc(i) { return 'a' + (i % 4); }
  function esc(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;'); }

  function row(x, i) {
    return '<div class="row" data-open="' + x.id + '">' +
      '<div class="th t' + (i % 6) + '">' + ic('home') +
      '<button class="cb' + (S.cmp.indexOf(x.id) > -1 ? ' on' : '') + '" data-cmp="' + x.id + '" aria-label="' + t().cmpAdd + '">' + ic('check', 's') + '</button>' +
      (S.user ? '<button class="hrt' + (S.saved.indexOf(x.id) > -1 ? ' on' : '') + '" data-save="' + x.id + '" aria-label="' + t().lg.save + '">' + ic('heart', 's') + '</button>' : '') + '<span class="badge br">' + ic('photo') + x.photo_count + '</span></div>' +
      '<div class="tx"><div class="l1">' + esc(short(x)) + '</div>' +
      '<div class="l2">' + x.area_m2 + ' m² · ' + esc(x.district) + '</div>' +
      '<div class="l3"><span class="av ' + avc(i) + '">' + esc(x.broker.name.slice(-1)) + '</span><span class="nm">' + esc(x.broker.name) + '</span></div></div>' +
      '<div class="rc"><div class="price">' + fmtP(x.price_vnd) + '<small>' + t().perMonth + '</small></div>' + posTag(x) + (S.user ? '<span class="mch">' + t().lg.matchV(MATCH[x.id]) + '</span>' : '') + '</div></div>';
  }
  function skRow() {
    return '<div class="row" style="cursor:default"><div class="th sk"></div><div class="tx"><div class="sk" style="height:16px;width:90%"></div><div class="sk" style="height:12px;width:70%"></div><div class="sk" style="height:12px;width:55%"></div></div>' +
      '<div class="rc"><div class="sk" style="height:20px;width:56px"></div></div></div>';
  }
  function nSel() { return S.sel.d.length + S.sel.b.length + S.sel.t.length + (S.sel.price !== 'any' ? 1 : 0); }
  function chip(label, on, extra) { return '<button class="chip' + (on ? ' on' : '') + '" data-sheet="1">' + (extra || '') + label + ic('down', 's') + '</button>'; }

  function langSel() {
    return '<label class="lsel"><select data-lsel="1" aria-label="Language">' + ['vi', 'en', 'ko', 'zh', 'ru'].map(function (c) { return '<option value="' + c + '"' + (S.lang === c ? ' selected' : '') + '>' + c.toUpperCase() + '</option>'; }).join('') + '</select>' + ic('down', 's') + '</label>';
  }
  function acctBtn() {
    return S.user ? '<button class="ibtn av-me" data-screen="login" aria-label="' + S.user.name + '">' + S.user.name.slice(0, 1) + '</button>' : '<button class="ibtn" data-screen="login" aria-label="' + t().lg.login + '">' + ic('user') + '</button>';
  }
  function head() {
    return '<div class="top"><div class="logo">TN</div><h1>' + t().title + '</h1>' +
      '' + langSel() + '' +
      '<button class="ibtn" data-theme="1" aria-label="' + t().theme + '">' + ic(document.documentElement.getAttribute('data-scheme') === 'dark' ? 'sun' : 'moon') + '</button>' + acctBtn() + '</div>' + (S.user ? '<div class="acct"><span class="av a3">' + S.user.name.slice(0, 1) + '</span><b>' + S.user.name + '</b><span>' + t().lg.short(S.saved.length) + '</span><button data-logout="1">' + t().lg.out + '</button></div>' : '');
  }
  function chips() {
    var k = nSel(), s = S.sel;
    return '<div class="chips"><button class="chip' + (k ? ' on' : '') + '" data-sheet="1">' + ic('filter', 's') + t().filters + (k ? '<span class="n">' + k + '</span>' : '') + '</button>' +
      ['sea', 'pet', 'u10'].map(function (q) { return '<button class="chip' + (S.quick.indexOf(q) > -1 ? ' on' : '') + '" data-q="' + q + '">' + t().quick[q] + '</button>'; }).join('') +
      chip(s.d.length ? s.d.map(function (c) { return DN[c]; }).join(', ') : t().district, s.d.length) +
      chip(s.price !== 'any' ? t().prices[s.price] : t().price, s.price !== 'any') +
      chip(s.b.length ? s.b.map(function (c) { return c === '0' ? t().studio : c; }).join(', ') + ' ' + t().pn : t().beds, s.b.length) +
      chip(s.t.length ? t().type_[s.t[0]] : t().type, s.t.length) +
      chip(t().sorts[s.sort], s.sort !== 'new') + '</div>';
  }

  function list() {
    var body, n = 42;
    if (S.state === 'loading') {
      body = '<div class="group" aria-busy="true" aria-label="' + t().loading + '">' + skRow() + skRow() + skRow() + skRow() + skRow() + '</div>';
    } else if (S.state === 'empty') {
      body = '<div class="state"><div class="ic">' + ic('search') + '</div><h2>' + t().emptyT + '</h2><p>' + t().emptyP + '</p><button class="btn sec">' + t().emptyB + '</button></div>';
    } else if (S.state === 'error') {
      body = '<div class="state"><div class="ic b">' + ic('warn') + '</div><h2>' + t().errT + '</h2><p>' + t().errP + '</p><button class="btn">' + ic('retry', 's') + t().errB + '</button></div>';
    } else if (S.state === '429') {
      body = '<div class="state"><div class="ic w">' + ic('clock') + '</div><h2>' + t().rlT + '</h2><p>' + t().rlP + '</p><p style="color:var(--c-muted);font:var(--t-mono-sm)">' + t().code + '</p><button class="btn" disabled>' + t().rlB + '</button></div>';
    } else {
      body = '<div class="group">' + L.map(row).join('') + '</div><button class="more">' + t().loadMore + '</button><div class="foot">' + t().end + '</div>';
    }
    var bar = (S.state === 'data' && S.cmp.length >= 2) ? '<div class="bar cbar"><div class="info"><div class="b">' + t().cmpMax + ' · ' + t().cmpSaved + '</div></div><button class="btn sec" data-cclear="1">' + t().cmpClear + '</button><button class="btn" data-screen="compare">' + ic('scale', 's') + t().cmpBtn(S.cmp.length) + '</button></div>' : '';
    return '<div class="scr" id="scr">' + head() + (S.state === 'data' || S.state === 'loading' ? '<div class="sub">' + t().sub(n) + '</div>' : '<div class="sub">&nbsp;</div>') + chips() + body + (bar ? '<div class="pad"></div>' : '') + '</div>' + bar;
  }

  function cell(c, icon, label, val) {
    return '<div class="cell"><div class="ib a' + c + '">' + ic(icon, 's') + '</div><div><small>' + label + '</small><b>' + esc(val) + '</b></div></div>';
  }
  function seg(x) {
    var u = { vi: 'căn', en: 'listings', ko: '개', zh: '套', ru: 'объектов' }[S.lang], d = x.district;
    var ty = (x.property_type === 'house' && S.lang === 'vi') ? 'Nhà phố' : t().type_[x.property_type];
    return esc(ty + (x.bedrooms ? ' ' + x.bedrooms + t().pn.replace(/^(?=[^\s])/, '') : '') + ' · ' + d + ' · n=' + MK[x.id].n + ' ' + u);
  }
  function market(x) {
    var m = MK[x.id], tt = t().mk, q = pos(x), ok = m.n >= 5;
    var src = '<div class="src"><p>' + esc(tt.tn(m.n)) + '</p></div>';
    if (!ok) {
      return '<div class="sech">' + tt.head + '</div><div class="mk lack"><div class="mh"><span class="dotl"></span><b>' + tt.lack(m.n) + '</b></div><div class="mseg">' + seg(x) + '</div><p class="mp">' + tt.lackP + '</p>' + src + '</div>';
    }
    var iqr = m.p75 - m.p25, lo = m.p25 - iqr * 0.7, hi = m.p75 + iqr * 0.7;
    function at(v) { return Math.max(2, Math.min(98, (v - lo) / (hi - lo) * 100)); }
    return '<div class="sech">' + tt.head + '</div><div class="mk ' + q.c + '"><div class="mh"><span class="dotl"></span><b>' + tt.lv[q.k](q.a) + '</b></div><div class="mseg">' + seg(x) + '</div>' +
      '<div class="sc"><div class="mlab" style="left:' + at(m.med) + '%"><small>' + tt.med + '</small><b>' + fmtM(m.med) + '</b></div>' +
      '<div class="trk"><div class="band" style="left:' + at(m.p25) + '%;width:' + (at(m.p75) - at(m.p25)) + '%"></div><i class="mt" style="left:' + at(m.med) + '%"></i><i class="me" style="left:' + at(x.price_vnd) + '%"></i></div>' +
      '<div class="plab"><span style="left:' + at(m.p25) + '%"><small>' + tt.p25 + '</small><b>' + fmtM(m.p25) + '</b></span><span style="left:' + at(m.p75) + '%"><small>' + tt.p75 + '</small><b>' + fmtM(m.p75) + '</b></span></div></div>' +
      '<div class="lg"><i class="me"></i>' + tt.you + ' · ' + fmtM(x.price_vnd) + '</div>' + src + '</div>';
  }
  function mapCard(x) {
    return '<div class="sech">' + t().mp.head + '</div><div class="mapc"><svg class="mapsv" viewBox="0 0 358 150" preserveAspectRatio="xMidYMid slice" aria-hidden="true">' +
      '<rect class="m-land" width="358" height="150"/><path class="m-sea" d="M250 0h108v150H210c30-40 20-90 40-150z"/>' +
      '<path class="m-blk" d="M0 30l90-10 12 38-92 12zM110 18l80-8 10 40-78 10zM0 88l70-8 10 30-72 8zM96 74l86-10 14 44-90 10zM0 126l60-6 6 30H0zM84 120l90-8 8 38H90z"/>' +
      '<path class="m-ward" d="M64 28l138-10 30 56-24 56-128 8-44-40z"/></svg>' +
      '<div class="mapl"><span class="chip-ward">' + esc(x.ward) + '</span></div></div>' +
      '<p class="mapt">' + ic('pin', 's') + '<span>' + esc(t().mp.label(x.ward, x.district)) + '</span></p>';
  }
  function saveRow(x) {
    var lg = t().lg, on = S.saved.indexOf(x.id) > -1;
    var btns = '<div class="svr"><button class="sb' + (on ? ' on' : '') + '" data-save="' + x.id + '">' + ic('heart', 's') + (on ? lg.saved : lg.save) + '</button><button class="sb" data-skip="1">' + ic('close', 's') + lg.skip + '</button></div>';
    if (S.user) {
      return btns + '<div class="mchc"><b>' + MATCH[x.id] + '%</b><span>' + lg.match + ' ' + lg.matchTxt + '</span></div>';
    }
    return btns + '<button class="lock" data-screen="login">' + ic('lock', 's') + '<span>' + lg.hint + '</span>' + ic('plane', 's') + '</button><div class="lockm">' + ic('lock', 's') + '<span>' + lg.matchLock + '</span></div>';
  }
  function login() {
    var lg = t().lg;
    return '<div class="scr" id="scr"><div class="top"><button class="ibtn" data-back="1" aria-label="Back">' + ic('back') + '</button><h1>' + lg.title + '</h1>' + langSel() + '</div>' +
      '<div class="lgn"><div class="tg">' + ic('plane') + '</div><h2>' + (S.user ? lg.hello + ', ' + S.user.name : lg.btn) + '</h2><p>' + lg.why + '</p>' +
      (S.user ? '<button class="btn sec wide" data-logout="1">' + lg.out + '</button>' : '<button class="tgb" data-login="1">' + ic('plane', 's') + lg.btn + '</button>') +
      '<p class="tmp">' + ic('info', 's') + '<span>' + lg.temp + '</span></p></div></div>';
  }
  function detail() {
    var x = L.filter(function (l) { return l.id === S.id; })[0] || L[0], k = t().k, i = x.id - 1;
    var photos = '', dots = '';
    for (var p = 0; p < 5; p++) { photos += '<div class="ph t' + ((i + p) % 6) + '">' + ic('home') + '</div>'; dots += '<i class="' + (p === 0 ? 'on' : '') + '"></i>'; }
    var fee = x.management_fee ? fmtN(x.management_fee) + ' ₫' + (S.lang === 'vi' ? '/tháng' : '/mo') : t().incl;
    var grid = [
      cell(0, 'pin', k.district, x.ward + ', ' + x.district),
      cell(1, 'bed', k.bed, x.bedrooms === 0 ? t().studio : String(x.bedrooms)),
      cell(4, 'bath', k.bath, String(x.bathrooms)),
      cell(2, 'area', k.area, x.area_m2 + ' m²'),
      cell(3, 'layers', k.floor, t().floor(x.floor_number)),
      cell(5, 'sofa', k.furn, t().furn[x.furnishing]),
      cell(0, 'cal', k.avail, fmtD(x.available_from)),
      cell(1, 'clock', k.lease, t().months(x.min_lease_months)),
      cell(4, 'wallet', k.dep, t().months(x.deposit_months)),
      cell(3, 'paw', k.pet, t().pet[x.pet_policy]),
      cell(2, 'receipt', k.fee, fee),
      cell(1, 'bolt', k.elec, fmtN(x.electricity_price) + ' ₫/kWh'),
      cell(0, 'drop', k.water, fmtN(x.water_price) + ' ₫/m³'),
      cell(4, 'compass', k.bal, x.balcony_direction ? (x.balcony_direction[S.lang] || x.balcony_direction.en) : '-')
    ].join('');
    var am = x.amenities.map(function (a) { return '<span>' + ic('check', 's') + t().am[a] + '</span>'; }).join('');
    var hl = x.highlights.map(function (h) { return '<li>' + ic('check', 's') + '<span>' + esc(h[S.lang] || h.en) + '</span></li>'; }).join('');
    return '<div class="scr" id="scr"><div class="top"><button class="ibtn" data-back="1" aria-label="Back">' + ic('back') + '</button><h1>' + t().detail + '</h1>' +
      '' + langSel() + '</div>' +
      '<div class="carw"><div class="car" id="car">' + photos + '</div><span class="badge">' + ic('photo') + '<span id="cn">1</span>/' + x.photo_count + '</span><div class="dots" id="dots">' + dots + '</div></div>' +
      '<div class="hero"><div class="p">' + fmtP(x.price_vnd) + '<small>' + t().perMonth + '</small></div><div class="ty">' + esc(title(x)) + '</div>' +
      '<div class="ad">' + ic('pin', 's') + esc(x.ward + ', ' + x.district) + '</div></div>' +
      '<div class="brk"><span class="av ' + avc(i) + '">' + esc(x.broker.name.slice(-1)) + '</span><div><b>' + esc(x.broker.name) + '</b><span>' + (x.copies > 1 ? t().fromPosts(x.copies) : t().onePost) + '</span></div></div>' +
      '<button class="cmpb' + (S.cmp.indexOf(x.id) > -1 ? ' on' : '') + '" data-cmp="' + x.id + '">' + ic(S.cmp.indexOf(x.id) > -1 ? 'check' : 'plus', 's') + (S.cmp.indexOf(x.id) > -1 ? t().cmpIn : t().cmpAdd) + '<span>' + t().cmpSaved + '</span></button>' +
      saveRow(x) + market(x) + mapCard(x) + '<div class="sech">' + t().specs + '</div><div class="grid">' + grid + '</div>' +
      '<div class="sech">' + t().amen + '</div><div class="amen">' + am + '</div>' +
      (hl ? '<div class="sech">' + t().hl + '</div><ul class="hl">' + hl + '</ul>' : '') +
      '<div class="priv">' + ic('info', 's') + '<span>' + esc(t().privacy) + '</span></div><div class="pad"></div></div>' +
      '<div class="bar"><div class="info"><div class="p">' + fmtP(x.price_vnd) + '<small>' + t().perMonth + '</small></div><div class="b">' + esc(x.broker.name) + '</div></div>' +
      '<button class="btn">' + ic('eye', 's') + t().ask + '</button></div>';
  }

  function compare() {
    var k = t().k, items = S.cmp.map(function (id) { return L.filter(function (l) { return l.id === id; })[0]; }).filter(Boolean);
    function fee(x) { return x.management_fee ? fmtN(x.management_fee) + ' ₫' : t().incl; }
    var rows = [
      [k.price, function (x) { return fmtP(x.price_vnd) + ' ' + t().perMonth; }, function (x) { return x.price_vnd; }, 'min'],
      [k.vs, function (x) { var q = pos(x); return q ? (q.k === 'dn' ? '↓ ' + q.a + '%' : q.k === 'up' ? '↑ ' + q.a + '%' : '≈') : '-'; }, function (x) { var q = pos(x); return q ? q.pct : null; }, 'min'],
      [k.area, function (x) { return x.area_m2 + ' m²'; }, function (x) { return x.area_m2; }, 'max'],
      [k.bed, function (x) { return x.bedrooms === 0 ? t().studio : String(x.bedrooms); }, function (x) { return x.bedrooms; }, 'max'],
      [k.bath, function (x) { return String(x.bathrooms); }, function (x) { return x.bathrooms; }, 'max'],
      [k.floor, function (x) { return String(x.floor_number); }, null],
      [k.furn, function (x) { return t().furn[x.furnishing]; }, function (x) { return { full: 2, basic: 1, none: 0 }[x.furnishing]; }, 'max'],
      [k.avail, function (x) { return fmtD(x.available_from); }, function (x) { return x.available_from ? Date.parse(x.available_from) : 0; }, 'min'],
      [k.lease, function (x) { return t().months(x.min_lease_months); }, function (x) { return x.min_lease_months; }, 'min'],
      [k.dep, function (x) { return t().months(x.deposit_months); }, function (x) { return x.deposit_months; }, 'min'],
      [k.pet, function (x) { return t().pet[x.pet_policy]; }, function (x) { return { yes: 2, ask: 1, no: 0 }[x.pet_policy]; }, 'max'],
      [k.fee, fee, function (x) { return x.management_fee; }, 'min'],
      [k.elec, function (x) { return fmtN(x.electricity_price) + ' ₫/kWh'; }, function (x) { return x.electricity_price; }, 'min'],
      [k.water, function (x) { return fmtN(x.water_price) + ' ₫/m³'; }, function (x) { return x.water_price; }, 'min']
    ];
    var head = '<tr><th class="fc"></th>' + items.map(function (x) {
      var i = x.id - 1;
      return '<th><div class="ch"><div class="mth t' + (i % 6) + '">' + ic('home', 's') + '<button class="rm" data-cmp="' + x.id + '" aria-label="' + t().cmpClear + '">' + ic('close', 's') + '</button></div><b>' + esc(short(x)) + '</b><span>' + esc(x.district) + '</span></div></th>';
    }).join('') + '</tr>';
    var body = rows.map(function (r) {
      var vals = items.map(function (x) { return r[2] ? r[2](x) : null; });
      var ok = vals.filter(function (v) { return v !== null; }), best = null;
      if (r[2] && ok.length > 1) { var b = r[3] === 'min' ? Math.min.apply(null, ok) : Math.max.apply(null, ok); if (ok.some(function (v) { return v !== b; })) { best = b; } }
      return '<tr><th class="fc">' + r[0] + '</th>' + items.map(function (x, j) { return '<td class="' + (best !== null && vals[j] === best ? 'best' : '') + '">' + esc(r[1](x)) + '</td>'; }).join('') + '</tr>';
    }).join('');
    return '<div class="scr" id="scr"><div class="top"><button class="ibtn" data-back="1" aria-label="Back">' + ic('back') + '</button><h1>' + t().cmpTitle + ' (' + items.length + ')</h1>' +
      '' + langSel() + '</div>' +
      '<div class="cnote"><span class="sw"></span><span>' + t().cmpLegend + '. ' + t().cmpSaved + '.</span></div>' +
      '<div class="cmpw"><table class="cmpt"><thead>' + head + '</thead><tbody>' + body + '</tbody></table></div>' +
      '<div class="priv">' + ic('info', 's') + '<span>' + esc(t().cmpMatch) + '</span></div><div class="pad"></div></div>';
  }

  function sheet() {
    var s = S.sel, tt = t();
    function ch(v, label, on, g) { return '<button class="chip' + (on ? ' on' : '') + '" data-tg="' + g + ':' + v + '">' + label + '</button>'; }
    var d = Object.keys(DN).map(function (c) { return ch(c, DN[c], s.d.indexOf(c) > -1, 'd'); }).join('');
    var pr = Object.keys(tt.prices).map(function (c) { return ch(c, tt.prices[c], s.price === c, 'price'); }).join('');
    var bd = ['0', '1', '2', '3', '4'].map(function (c) { return ch(c, c === '0' ? tt.studio : (c === '4' ? '4+' : c), s.b.indexOf(c) > -1, 'b'); }).join('');
    var ty = Object.keys(tt.type_).map(function (c) { return ch(c, tt.type_[c], s.t.indexOf(c) > -1, 't'); }).join('');
    var so = Object.keys(tt.sorts).map(function (c) { return '<button class="radio' + (s.sort === c ? ' on' : '') + '" data-tg="sort:' + c + '">' + tt.sorts[c] + ic('check') + '</button>'; }).join('');
    return '<div class="scrim" data-close="1"></div><div class="sheet" role="dialog"><div class="grab"></div><div class="hd"><h2>' + tt.filters + '</h2><button class="ibtn" data-close="1" aria-label="Close">' + ic('close') + '</button></div>' +
      '<div class="bd"><div class="sec"><h3>' + tt.district + '</h3><div class="wrap">' + d + '</div></div>' +
      '<div class="sec"><h3>' + tt.price + '</h3><div class="wrap">' + pr + '</div></div>' +
      '<div class="sec"><h3>' + tt.beds + '</h3><div class="wrap">' + bd + '</div></div>' +
      '<div class="sec"><h3>' + tt.type + '</h3><div class="wrap">' + ty + '</div></div>' +
      '<div class="sec"><h3>' + tt.sort + '</h3>' + so + '</div></div>' +
      '<button class="need" ' + (S.user ? '' : 'data-screen="login"') + '>' + ic(S.user ? 'heart' : 'lock', 's') + '<span>' + (S.user ? tt.lg.needSave : tt.lg.hint) + '</span></button>' +
      '<div class="ft"><button class="btn sec" data-tg="reset:1">' + tt.clear + '</button><button class="btn" data-close="1">' + tt.show(nSel() ? 17 : 42) + '</button></div></div>';
  }

  function ctl() {
    function b(k, v, label, cur) { return '<button data-c="' + k + ':' + v + '" class="' + (cur === v ? 'on' : '') + '">' + label + '</button>'; }
    document.getElementById('ctl').innerHTML = '<b>Mẫu /kho (dữ liệu bịa) · thanh này không thuộc trang thật</b>' +
      b('screen', 'list', 'Danh sách', S.screen) + b('screen', 'detail', 'Chi tiết', S.screen) + b('screen', 'compare', 'So sánh', S.screen) + b('screen', 'login', 'Đăng nhập', S.screen) + '<button data-c="user:1" class="' + (S.user ? 'on' : '') + '">Đã đăng nhập</button>' +
      b('state', 'data', 'Có dữ liệu', S.state) + b('state', 'loading', 'Đang tải', S.state) + b('state', 'empty', 'Rỗng', S.state) + b('state', 'error', 'Lỗi mạng', S.state) + b('state', '429', '429', S.state) +
      '<button data-c="sheet:1" class="' + (S.sheet ? 'on' : '') + '">Bộ lọc</button>';
  }

  function render() {
    document.documentElement.lang = S.lang;
    document.body.className = S.bare ? 'bare' : '';
    var el = document.getElementById('phone');
    el.innerHTML = (S.screen === 'detail' ? detail() : S.screen === 'compare' ? compare() : S.screen === 'login' ? login() : list()) + (S.sheet && S.screen === 'list' ? sheet() : '');
    document.getElementById('ctl').style.display = S.bare ? 'none' : '';
    ctl();
    if (S.scroll) { var mk = document.querySelector(S.scroll === 'map' ? '.mapc' : '.mk'); if (mk) { document.getElementById('scr').scrollTop = mk.previousElementSibling.offsetTop - 64; } S.scroll = ''; }
    var car = document.getElementById('car');
    if (car) {
      car.addEventListener('scroll', function () {
        var n = Math.round(car.scrollLeft / car.clientWidth);
        document.getElementById('cn').textContent = n + 1;
        var ds = document.getElementById('dots').children;
        for (var i = 0; i < ds.length; i++) { ds[i].className = i === n ? 'on' : ''; }
      });
    }
  }

  function toggle(arr, v) { var i = arr.indexOf(v); if (i > -1) { arr.splice(i, 1); } else { arr.push(v); } }
  document.addEventListener('click', function (e) {
    var a = e.target.closest('[data-c],[data-open],[data-back],[data-lang],[data-theme],[data-sheet],[data-close],[data-tg],[data-ask],[data-cmp],[data-q],[data-screen],[data-cclear],[data-save],[data-skip],[data-login],[data-logout]');
    if (!a) { return; }
    var d = a.dataset;
    if (d.ask) { e.stopPropagation(); return; }
    if (d.cmp) { var id = +d.cmp, ix = S.cmp.indexOf(id); if (ix > -1) { S.cmp.splice(ix, 1); } else if (S.cmp.length < 4) { S.cmp.push(id); } if (S.screen === 'compare' && S.cmp.length < 2) { S.screen = 'list'; } render(); return; }
    if (d.q) { toggle(S.quick, d.q); render(); return; }
    if (d.screen) { S.screen = d.screen; render(); return; }
    if (d.save) { var sid = +d.save; if (!S.user) { S.screen = 'login'; render(); return; } var si = S.saved.indexOf(sid); if (si > -1) { S.saved.splice(si, 1); } else { S.saved.push(sid); } render(); return; }
    if (d.skip) { if (!S.user) { S.screen = 'login'; } else { S.screen = 'list'; } render(); return; }
    if (d.login) { S.user = { name: 'Khanh' }; S.screen = 'list'; render(); return; }
    if (d.logout) { S.user = null; S.saved = []; S.screen = 'list'; render(); return; }
    if (d.cclear) { S.cmp = []; render(); return; }
    if (d.c) { var kv = d.c.split(':'); if (kv[0] === 'sheet') { S.sheet = !S.sheet; S.screen = 'list'; } else { if (kv[0] === 'user') { S.user = S.user ? null : { name: 'Khanh' }; } else { S[kv[0]] = kv[1]; } if (kv[0] === 'state') { S.sheet = false; S.screen = 'list'; } } }
    else if (d.open) { S.id = +d.open; S.screen = 'detail'; }
    else if (d.back) { S.screen = 'list'; }
    else if (d.lang) { S.lang = d.lang; }
    else if (d.theme) { var r = document.documentElement; r.setAttribute('data-scheme', r.getAttribute('data-scheme') === 'dark' ? 'light' : 'dark'); }
    else if (d.sheet) { S.sheet = true; }
    else if (d.close) { S.sheet = false; }
    else if (d.tg) {
      var g = d.tg.split(':'), k = g[0], v = g[1];
      if (k === 'd' || k === 'b' || k === 't') { toggle(S.sel[k], v); } else if (k === 'reset') { S.sel = { d: [], b: [], t: [], price: 'any', sort: 'new' }; } else { S.sel[k] = v; }
    }
    render();
  });
  document.addEventListener('change', function (e) { if (e.target.dataset && e.target.dataset.lsel) { S.lang = e.target.value; render(); } });
  render();
}());
