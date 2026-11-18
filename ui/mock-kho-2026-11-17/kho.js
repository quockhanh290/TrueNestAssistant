/* Mẫu /kho: dữ liệu bịa, không logic thật, không gọi mạng. Trường khớp API kho. */
(function () {
  'use strict';
  var P = new URLSearchParams(location.search);
  var S = {
    screen: P.get('screen') || 'list', state: P.get('state') || 'data', lang: P.get('lang') || 'vi',
    sheet: P.get('sheet') === '1', id: parseInt(P.get('id') || '1', 10), bare: P.get('bare') === '1',
    sel: { d: [], b: [], t: [], price: 'any', sort: 'new' },
    cmp: (P.get('cmp') || '').split(',').filter(Boolean).map(Number).slice(0, 4), quick: (P.get('quick') || '').split(',').filter(Boolean), scroll: P.get('scroll') || ''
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
        lack: function (n) { return 'Chưa đủ dữ liệu (n=' + n + ')'; }, lackP: 'Cần ít nhất 10 tin cùng khu vực mới so giá được.', p25: 'P25', med: 'Trung vị', p75: 'P75', you: 'Căn này',
        nt: function (d, n, med, lo, hi) { return 'Nhà Tốt (đến ' + d + ', 30 ngày, n=' + n + '): giá chào, gồm tin đã gỡ; trung vị ' + med + ', ' + lo + '-' + hi + '.'; },
        tn: function (n) { return 'Dựa trên n=' + n + ' tin cùng khu vực · TrueNest phân tích'; } },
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
        lack: function (n) { return 'Not enough data (n=' + n + ')'; }, lackP: 'At least 10 listings in the same area are needed to compare prices.', p25: 'P25', med: 'Median', p75: 'P75', you: 'This place',
        nt: function (d, n, med, lo, hi) { return 'Nhà Tốt (to ' + d + ', 30 days, n=' + n + '): asking prices, incl. delisted; median ' + med + ', ' + lo + '-' + hi + '.'; },
        tn: function (n) { return 'Based on n=' + n + ' same-area listings · TrueNest analysis'; } },
      k: { price: 'Price / month', vs: 'vs area median', district: 'District / ward', bed: 'Bedrooms', bath: 'Bathrooms', area: 'Area', floor: 'Floor', furn: 'Furnishing', avail: 'Available from', lease: 'Minimum lease', dep: 'Deposit', pet: 'Pets', fee: 'Management fee', elec: 'Electricity', water: 'Water', bal: 'Balcony faces' },
      type_: { apt: 'Apartment', house: 'House', studio: 'Studio', villa: 'Villa' },
      furn: { full: 'Fully furnished', basic: 'Basic', none: 'Unfurnished' }, pet: { yes: 'Allowed', no: 'Not allowed', ask: 'Ask owner' },
      incl: 'Included', months: function (n) { return n + (n === 1 ? ' month' : ' months'); }, floor: function (n) { return String(n); }, now: 'Available now',
      am: { pool: 'Pool', gym: 'Gym', park: 'Parking', lift: 'Elevator', ac: 'Air con', wash: 'Washer', sec: '24/7 security', kit: 'Private kitchen', wifi: 'Wifi' }
    }
  };
  var DN = { nhs: 'Ngũ Hành Sơn', st: 'Sơn Trà', hc: 'Hải Châu', tk: 'Thanh Khê', cl: 'Cẩm Lệ', lc: 'Liên Chiểu' };

  /* Dữ liệu mẫu rõ ràng là bịa: tên môi giới "Mẫu", giá và số liệu không có thật. */
  var L = [
    { id: 1, price_vnd: 12500000, copies: 3, broker: { name: 'Môi giới Mẫu A' }, district: 'Ngũ Hành Sơn', ward: 'Mỹ An', property_type: 'apt', bedrooms: 2, bathrooms: 2, area_m2: 68, floor_number: 12, furnishing: 'full', available_from: '2026-12-01', min_lease_months: 6, deposit_months: 2, pet_policy: 'ask', management_fee: 0, electricity_price: 3500, water_price: 20000, balcony_direction: { vi: 'Đông Nam', en: 'Southeast' }, amenities: ['pool', 'gym', 'park', 'lift', 'ac', 'wash'], highlights: [{ vi: 'Cách biển Mỹ Khê 300 m, đi bộ 4 phút', en: '300 m to My Khe beach, 4 min on foot' }, { vi: 'Tầng cao, view biển, không bị che', en: 'High floor, unobstructed sea view' }, { vi: 'Nội thất mới, vào ở ngay', en: 'New furniture, move in right away' }], photo_count: 14 },
    { id: 2, price_vnd: 8500000, copies: 1, broker: { name: 'Môi giới Mẫu B' }, district: 'Hải Châu', ward: 'Thạch Thang', property_type: 'studio', bedrooms: 0, bathrooms: 1, area_m2: 32, floor_number: 5, furnishing: 'basic', available_from: null, min_lease_months: 3, deposit_months: 1, pet_policy: 'no', management_fee: 150000, electricity_price: 3800, water_price: 18000, balcony_direction: null, amenities: ['lift', 'ac', 'wifi'], highlights: [{ vi: 'Gần cầu Rồng và chợ Hàn', en: 'Near Dragon Bridge and Han Market' }], photo_count: 8 },
    { id: 3, price_vnd: 18000000, copies: 2, broker: { name: 'Môi giới Mẫu C' }, district: 'Sơn Trà', ward: 'Mân Thái', property_type: 'house', bedrooms: 3, bathrooms: 3, area_m2: 120, floor_number: 1, furnishing: 'full', available_from: '2026-11-25', min_lease_months: 12, deposit_months: 2, pet_policy: 'yes', management_fee: 0, electricity_price: 3500, water_price: 20000, balcony_direction: { vi: 'Đông', en: 'East' }, amenities: ['park', 'ac', 'wash', 'kit', 'sec'], highlights: [{ vi: 'Nhà 3 tầng, sân nhỏ, nuôi được thú cưng', en: '3-storey house, small yard, pets welcome' }], photo_count: 21 },
    { id: 4, price_vnd: 26500000, copies: 1, broker: { name: 'Môi giới Mẫu D' }, district: 'Ngũ Hành Sơn', ward: 'Hòa Hải', property_type: 'villa', bedrooms: 4, bathrooms: 4, area_m2: 220, floor_number: 1, furnishing: 'full', available_from: '2027-01-05', min_lease_months: 12, deposit_months: 3, pet_policy: 'ask', management_fee: 500000, electricity_price: 3500, water_price: 22000, balcony_direction: { vi: 'Nam', en: 'South' }, amenities: ['pool', 'park', 'ac', 'wash', 'kit', 'sec'], highlights: [{ vi: 'Hồ bơi riêng, cách biển 5 phút xe', en: 'Private pool, 5 min drive to the beach' }], photo_count: 30 },
    { id: 5, price_vnd: 6200000, copies: 1, broker: { name: 'Môi giới Mẫu E' }, district: 'Thanh Khê', ward: 'Chính Gián', property_type: 'apt', bedrooms: 1, bathrooms: 1, area_m2: 40, floor_number: 3, furnishing: 'basic', available_from: null, min_lease_months: 6, deposit_months: 1, pet_policy: 'no', management_fee: 0, electricity_price: 3800, water_price: 18000, balcony_direction: null, amenities: ['ac', 'wifi'], highlights: [], photo_count: 6 },
    { id: 6, price_vnd: 14000000, copies: 2, broker: { name: 'Môi giới Mẫu F' }, district: 'Sơn Trà', ward: 'An Hải Bắc', property_type: 'apt', bedrooms: 2, bathrooms: 2, area_m2: 75, floor_number: 8, furnishing: 'full', available_from: '2026-12-15', min_lease_months: 6, deposit_months: 2, pet_policy: 'yes', management_fee: 0, electricity_price: 3500, water_price: 20000, balcony_direction: { vi: 'Tây Nam', en: 'Southwest' }, amenities: ['pool', 'gym', 'lift', 'ac', 'sec'], highlights: [{ vi: 'Gần cầu Sông Hàn, nhiều quán cà phê', en: 'Near Han River Bridge, lots of cafes' }], photo_count: 12 }
  ];

  /* Số liệu thị trường BỊA, đúng định dạng hàm thật: n>=10 mới so giá; <=5% là 'ngang'. */
  var MK = {
    1: { med: 14200000, p25: 11000000, p75: 17000000, n: 64, tn: 12 },
    2: { med: 8200000, p25: 7000000, p75: 10000000, n: 41, tn: 9 },
    3: { med: 16700000, p25: 14000000, p75: 20000000, n: 28, tn: 6 },
    4: { med: 28000000, p25: 22000000, p75: 35000000, n: 7, tn: 3 },
    5: { med: 7000000, p25: 5500000, p75: 8500000, n: 33, tn: 5 },
    6: { med: 12900000, p25: 11000000, p75: 15500000, n: 52, tn: 11 }
  };
  function pos(x) {
    var m = MK[x.id];
    if (!m || m.n < 10) { return null; }
    var p = Math.round((x.price_vnd - m.med) / m.med * 100);
    return { pct: p, k: Math.abs(p) <= 5 ? 'eq' : (p < 0 ? 'dn' : 'up'), a: Math.abs(p) };
  }
  function t() { return T[S.lang]; }
  function fmtM(v) {
    var m = Math.round(v / 1e5) / 10, s = (m % 1 === 0) ? String(m) : m.toFixed(1);
    return S.lang === 'vi' ? s.replace('.', ',') + 'tr' : s + 'M';
  }
  function fmtRg(a, b) { return fmtM(a).replace(/(tr|M)$/, '') + '-' + fmtM(b); }
  function posTag(x) {
    var q = pos(x); if (!q) { return ''; }
    return '<span class="pos ' + q.k + '">' + (q.k === 'dn' ? '↓ ' + q.a + '%' : q.k === 'up' ? '↑ ' + q.a + '%' : '≈') + '</span>';
  }
  function fmtP(v) {
    var m = v / 1e6, s = (m % 1 === 0) ? String(m) : m.toFixed(1);
    return S.lang === 'vi' ? s.replace('.', ',') + ' tr' : s + 'M';
  }
  function fmtN(v) { return String(v).replace(/\B(?=(\d{3})+(?!\d))/g, S.lang === 'vi' ? '.' : ','); }
  function fmtD(d) {
    if (!d) return t().now;
    var a = d.split('-');
    if (S.lang === 'vi') return a[2] + '/' + a[1] + '/' + a[0];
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
      '<span class="badge br">' + ic('photo') + x.photo_count + '</span></div>' +
      '<div class="tx"><div class="l1">' + esc(short(x)) + '</div>' +
      '<div class="l2">' + x.area_m2 + ' m² · ' + esc(x.district) + '</div>' +
      '<div class="l3"><span class="av ' + avc(i) + '">' + esc(x.broker.name.slice(-1)) + '</span><span class="nm">' + esc(x.broker.name) + '</span></div></div>' +
      '<div class="rc"><div class="price">' + fmtP(x.price_vnd) + '<small>' + t().perMonth + '</small></div>' + posTag(x) + '</div></div>';
  }
  function skRow() {
    return '<div class="row" style="cursor:default"><div class="th sk"></div><div class="tx"><div class="sk" style="height:16px;width:90%"></div><div class="sk" style="height:12px;width:70%"></div><div class="sk" style="height:12px;width:55%"></div></div>' +
      '<div class="rc"><div class="sk" style="height:20px;width:56px"></div></div></div>';
  }
  function nSel() { return S.sel.d.length + S.sel.b.length + S.sel.t.length + (S.sel.price !== 'any' ? 1 : 0); }
  function chip(label, on, extra) { return '<button class="chip' + (on ? ' on' : '') + '" data-sheet="1">' + (extra || '') + label + ic('down', 's') + '</button>'; }

  function head() {
    return '<div class="top"><div class="logo">TN</div><h1>' + t().title + '</h1>' +
      '<div class="seg"><button data-lang="vi" class="' + (S.lang === 'vi' ? 'on' : '') + '">VI</button><button data-lang="en" class="' + (S.lang === 'en' ? 'on' : '') + '">EN</button></div>' +
      '<button class="ibtn" data-theme="1" aria-label="' + t().theme + '">' + ic(document.documentElement.getAttribute('data-scheme') === 'dark' ? 'sun' : 'moon') + '</button></div>';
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
  function market(x) {
    var m = MK[x.id], tt = t().mk, q = pos(x), ok = m.n >= 10;
    var dt = S.lang === 'vi' ? '15/11/2026' : 'Nov 15, 2026';
    var src = '<div class="src"><p>' + esc(tt.nt(dt, m.n, fmtM(m.med), fmtRg(m.p25, m.p75).split('-')[0], fmtM(m.p75))) + '</p><p>' + esc(tt.tn(m.tn)) + '</p></div>';
    if (!ok) {
      return '<div class="sech">' + tt.head + '</div><div class="mk lack"><div class="mh"><span class="dotl"></span><b>' + tt.lack(m.n) + '</b></div><p class="mp">' + tt.lackP + '</p>' + src + '</div>';
    }
    var iqr = m.p75 - m.p25, lo = m.p25 - iqr * 0.7, hi = m.p75 + iqr * 0.7;
    function at(v) { return Math.max(2, Math.min(98, (v - lo) / (hi - lo) * 100)); }
    var lab = q.k === 'dn' ? tt.below(q.a) : q.k === 'up' ? tt.above(q.a) : tt.same;
    return '<div class="sech">' + tt.head + '</div><div class="mk ' + q.k + '"><div class="mh"><span class="dotl"></span><b>' + lab + '</b></div>' +
      '<div class="sc"><div class="mlab" style="left:' + at(m.med) + '%"><small>' + tt.med + '</small><b>' + fmtM(m.med) + '</b></div>' +
      '<div class="trk"><div class="band" style="left:' + at(m.p25) + '%;width:' + (at(m.p75) - at(m.p25)) + '%"></div><i class="mt" style="left:' + at(m.med) + '%"></i><i class="me" style="left:' + at(x.price_vnd) + '%"></i></div>' +
      '<div class="plab"><span style="left:' + at(m.p25) + '%"><small>' + tt.p25 + '</small><b>' + fmtM(m.p25) + '</b></span><span style="left:' + at(m.p75) + '%"><small>' + tt.p75 + '</small><b>' + fmtM(m.p75) + '</b></span></div></div>' +
      '<div class="lg"><i class="me"></i>' + tt.you + ' · ' + fmtM(x.price_vnd) + '</div>' + src + '</div>';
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
      cell(4, 'compass', k.bal, x.balcony_direction ? x.balcony_direction[S.lang] : '-')
    ].join('');
    var am = x.amenities.map(function (a) { return '<span>' + ic('check', 's') + t().am[a] + '</span>'; }).join('');
    var hl = x.highlights.map(function (h) { return '<li>' + ic('check', 's') + '<span>' + esc(h[S.lang]) + '</span></li>'; }).join('');
    return '<div class="scr" id="scr"><div class="top"><button class="ibtn" data-back="1" aria-label="Back">' + ic('back') + '</button><h1>' + t().detail + '</h1>' +
      '<div class="seg"><button data-lang="vi" class="' + (S.lang === 'vi' ? 'on' : '') + '">VI</button><button data-lang="en" class="' + (S.lang === 'en' ? 'on' : '') + '">EN</button></div></div>' +
      '<div class="carw"><div class="car" id="car">' + photos + '</div><span class="badge">' + ic('photo') + '<span id="cn">1</span>/' + x.photo_count + '</span><div class="dots" id="dots">' + dots + '</div></div>' +
      '<div class="hero"><div class="p">' + fmtP(x.price_vnd) + '<small>' + t().perMonth + '</small></div><div class="ty">' + esc(title(x)) + '</div>' +
      '<div class="ad">' + ic('pin', 's') + esc(x.ward + ', ' + x.district) + '</div></div>' +
      '<div class="brk"><span class="av ' + avc(i) + '">' + esc(x.broker.name.slice(-1)) + '</span><div><b>' + esc(x.broker.name) + '</b><span>' + (x.copies > 1 ? t().fromPosts(x.copies) : t().onePost) + '</span></div></div>' +
      '<button class="cmpb' + (S.cmp.indexOf(x.id) > -1 ? ' on' : '') + '" data-cmp="' + x.id + '">' + ic(S.cmp.indexOf(x.id) > -1 ? 'check' : 'plus', 's') + (S.cmp.indexOf(x.id) > -1 ? t().cmpIn : t().cmpAdd) + '<span>' + t().cmpSaved + '</span></button>' +
      market(x) + '<div class="sech">' + t().specs + '</div><div class="grid">' + grid + '</div>' +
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
      '<div class="seg"><button data-lang="vi" class="' + (S.lang === 'vi' ? 'on' : '') + '">VI</button><button data-lang="en" class="' + (S.lang === 'en' ? 'on' : '') + '">EN</button></div></div>' +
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
      '<div class="ft"><button class="btn sec" data-tg="reset:1">' + tt.clear + '</button><button class="btn" data-close="1">' + tt.show(nSel() ? 17 : 42) + '</button></div></div>';
  }

  function ctl() {
    function b(k, v, label, cur) { return '<button data-c="' + k + ':' + v + '" class="' + (cur === v ? 'on' : '') + '">' + label + '</button>'; }
    document.getElementById('ctl').innerHTML = '<b>Mẫu /kho (dữ liệu bịa) · thanh này không thuộc trang thật</b>' +
      b('screen', 'list', 'Danh sách', S.screen) + b('screen', 'detail', 'Chi tiết', S.screen) + b('screen', 'compare', 'So sánh', S.screen) +
      b('state', 'data', 'Có dữ liệu', S.state) + b('state', 'loading', 'Đang tải', S.state) + b('state', 'empty', 'Rỗng', S.state) + b('state', 'error', 'Lỗi mạng', S.state) + b('state', '429', '429', S.state) +
      '<button data-c="sheet:1" class="' + (S.sheet ? 'on' : '') + '">Bộ lọc</button>';
  }

  function render() {
    document.documentElement.lang = S.lang;
    document.body.className = S.bare ? 'bare' : '';
    var el = document.getElementById('phone');
    el.innerHTML = (S.screen === 'detail' ? detail() : S.screen === 'compare' ? compare() : list()) + (S.sheet && S.screen === 'list' ? sheet() : '');
    document.getElementById('ctl').style.display = S.bare ? 'none' : '';
    ctl();
    if (S.scroll) { var mk = document.querySelector('.mk'); if (mk) { document.getElementById('scr').scrollTop = mk.previousElementSibling.offsetTop - 64; } S.scroll = ''; }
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
    var a = e.target.closest('[data-c],[data-open],[data-back],[data-lang],[data-theme],[data-sheet],[data-close],[data-tg],[data-ask],[data-cmp],[data-q],[data-screen],[data-cclear]');
    if (!a) { return; }
    var d = a.dataset;
    if (d.ask) { e.stopPropagation(); return; }
    if (d.cmp) { var id = +d.cmp, ix = S.cmp.indexOf(id); if (ix > -1) { S.cmp.splice(ix, 1); } else if (S.cmp.length < 4) { S.cmp.push(id); } if (S.screen === 'compare' && S.cmp.length < 2) { S.screen = 'list'; } render(); return; }
    if (d.q) { toggle(S.quick, d.q); render(); return; }
    if (d.screen) { S.screen = d.screen; render(); return; }
    if (d.cclear) { S.cmp = []; render(); return; }
    if (d.c) { var kv = d.c.split(':'); if (kv[0] === 'sheet') { S.sheet = !S.sheet; S.screen = 'list'; } else { S[kv[0]] = kv[1]; if (kv[0] === 'state') { S.sheet = false; S.screen = 'list'; } } }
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
  render();
}());
