/* /kho i18n: ONE table of strings and ONE lookup. No DOM, no network.
 * All five languages carry every key of English (tests/test_kho_i18n_keys_k1.py). A missing key would still fall back to ENGLISH text, never to an empty
 * string (KhoI18n.t). Placeholders are {n}, {min}, {pct}, {d}... and carry numbers, never markup.
 * The test tests/acceptance/kho_public/test_kho_page.py runs this file in node: every English key must give a
 * non-empty string in all five languages.
 */
(function (root) {
  'use strict';
  var LANGS = ['vi', 'en', 'ko', 'zh', 'ru'];
  var S = {};

  S.en = {
    'title': 'TrueNest Listings',
    'search.hero': 'Da Nang rentals', 'search.ph': 'Search ward, district, home type…',
    'sub': '{n} listings',
    'sub.upd.today': 'updated today',
    'sub.upd.yday': 'updated yesterday',
    'sub.upd.date': 'updated {d}',
    'filters': 'Filters', 'district': 'District', 'price': 'Price', 'beds': 'Bedrooms', 'type': 'Type', 'sort': 'Sort',
    'sort.new': 'Newest', 'sort.asc': 'Price: low to high', 'sort.desc': 'Price: high to low',
    'price.any': 'Any price', 'price.0-8': 'Under 8M', 'price.8-15': '8 - 15M', 'price.15-25': '15 - 25M', 'price.25+': 'Over 25M',
    'any': 'Any',
    'studio': 'Studio', 'br': 'BR', 'perMonth': '₫/mo', 'perKwh': '₫/kWh', 'perM3': '₫/m³', 'feeMonth': '/mo',
    'ask': 'Ask to view', 'ask.note': 'The request goes to every broker listing this home', 'ask.market': 'The viewing request sent to brokers states the lowest market price available', 'askL': 'Request a viewing', 'ask.nobot': 'Client bot not set up yet', 'ask.off': 'Not taking requests yet',
    'clear': 'Clear', 'apply': 'Show results', 'loadMore': 'Load more', 'end': 'End of list.',
    'detail': 'Listing', 'back': 'Back',
    'specs': 'Details', 'amen': 'Amenities', 'hl': 'Highlights', 'photos': 'photos', 'nophoto': 'No public photo yet',
    'privacy': 'The broker\'s phone number stays private. Tap "Ask to view" to open the TrueNest client bot on Telegram and book a viewing.',
    'empty.t': 'No matching places', 'empty.p': 'Try a wider price range or fewer filters.', 'empty.b': 'Clear filters',
    'err.t': 'Could not load listings', 'err.p': 'The network is slow or disconnected. Your listing data has not been lost.', 'err.b': 'Try again',
    'rl.t': 'You’re browsing a little fast', 'rl.p': 'The page is paused temporarily to prevent automated scraping. Wait a moment, then try again.',
    'rl.b': 'Try again in {n} s', 'rl.b0': 'Try again', 'rl.code': 'Error 429',
    'nf.t': 'Listing not found', 'nf.p': 'This place may have been rented or removed.', 'nf.b': 'See all places',
    'loading': 'Loading', 'theme': 'Toggle light/dark', 'language': 'Language',
    'cmp.title': 'Compare', 'cmp.btn': 'Compare ({n})', 'cmp.add': 'Add to compare', 'cmp.in': 'Added to compare',
    'cmp.max': 'Up to {n} places', 'cmp.saved': 'Saved in this browser', 'cmp.clear': 'Clear',
    'cmp.legend': 'Soft highlight = best among the selected places', 'cmp.none': 'Select at least 2 places to compare.',
    'cmp.gone': 'A selected place is no longer listed.',
    'mk.head': 'Price vs area', 'mk.lv.vlo': 'Very low vs area median (−{pct}%)', 'mk.lv.lo': '{pct}% below the area median',
    'mk.lv.eq': 'In line with the area median (within 5%)', 'mk.lv.hi': '{pct}% above the area median',
    'mk.lv.vhi': 'Very high vs area median (+{pct}%)',
    'mk.lack': 'Not enough market data (n={n})',
    'mk.lackP': 'At least {min} places of the same district, bedrooms and type are needed to compare prices.',
    'mk.p25': 'P25', 'mk.med': 'Median', 'mk.p75': 'P75', 'mk.you': 'This place',
    'mk.tn': 'Based on n={n} places of the same district, bedrooms and type · TrueNest analysis',
    'k.price': 'Price / month', 'k.district': 'District / ward', 'k.bed': 'Bedrooms', 'k.bath': 'Bathrooms', 'k.area': 'Area',
    'k.floor': 'Floor', 'k.furn': 'Furnishing', 'k.avail': 'Available from', 'k.lease': 'Minimum lease', 'k.dep': 'Deposit',
    'furn.short.full': 'Full', 'furn.short.basic': 'Basic', 'furn.short.empty': 'None',
    'k.pet': 'Pets', 'k.fee': 'Management fee', 'k.elec': 'Electricity', 'k.water': 'Water', 'k.bal': 'Balcony faces',
    'incl': 'Included', 'month1': '1 month', 'monthN': '{n} months',
    'desc': 'Description',
    'mp.head': 'Area', 'mp.label': 'Area: {w}, {d}. The exact location is shown only after a viewing is confirmed.',
    'hm.h': 'Find a Da Nang rental, with prices shown against the area',
    'hm.p': 'Places posted by TrueNest brokers. Duplicate posts are merged into one place, so you see one row per place.',
    'hm.city': 'Da Nang', 'hm.cnt': 'places available', 'hm.upd.today': 'Updated today', 'hm.upd.yday': 'Updated yesterday', 'hm.upd.date': 'Updated {d}',
    'hm.feat': 'Newest places', 'hm.all': 'See all', 'hm.allN': 'See all {n} places',
    'pr.h': 'Rent by district', 'pr.sub': 'Median monthly rent', 'pr.dist': 'District', 'pr.lack': 'not enough data',
    'pr.src': 'Median of n places of the same district, bedrooms and type · TrueNest analysis',
    'pr.rule': 'Cells with fewer than {min} places show no price.', 'pr.stu': 'Studios are not split by bedrooms.',
    'pr.none': 'No price table yet',
    'ty.apartment': 'Apartment', 'ty.house': 'House', 'ty.studio': 'Studio', 'ty.villa': 'Villa',
    'me.h': 'How TrueNest calculates prices',
    'me.p': 'Each cell is the median asking price of places in the same district, with the same number of bedrooms and the same type. Cells with fewer than {min} places show no price, because too few places is not representative. One real place is counted once even if several brokers post it. These are market references, not a valuation of any single place.',
    'po.h': 'Why you see the lowest price',
    'po.p': 'When several brokers post the same place, TrueNest merges them into one and shows the broker with the lowest price. Broker phone numbers stay private; tap "Ask to view" to open the booking bot on Telegram and schedule a viewing.',
    'sf.h': 'Staying safe when renting', 'sf.sum': '5 things to remember', 'sf.open': 'Open', 'sf.close': 'Collapse',
    'sf.1': 'Do not pay a deposit before you have viewed the place and met the owner or their real representative.',
    'sf.2': 'Read the contract: deposit, term, refund conditions, utilities and fees must all be written down.',
    'sf.3': 'View it in person, photograph its condition and compare with the listing photos.',
    'sf.4': 'Watch for red flags: a price far below the area, pressure to transfer money fast, an owner "abroad".',
    'sf.5': 'Pay only through traceable channels and get a receipt; share ID documents only when truly needed.',
    'foot.note': 'Public page, not indexed by search engines.',
    'hm.empty.t': 'No places to show yet', 'hm.empty.p': 'The listings are being updated. Please check back later.', 'hm.empty.b': 'Reload'
  };

  S.vi = {
    'title': 'Kho TrueNest',
    'search.hero': 'Căn cho thuê ở Đà Nẵng', 'search.ph': 'Tìm phường, quận, loại nhà…',
    'sub': '{n} căn',
    'sub.upd.today': 'cập nhật hôm nay', 'sub.upd.yday': 'cập nhật hôm qua', 'sub.upd.date': 'cập nhật {d}',
    'filters': 'Bộ lọc', 'district': 'Quận', 'price': 'Giá', 'beds': 'Phòng ngủ', 'type': 'Loại nhà', 'sort': 'Sắp xếp',
    'sort.new': 'Mới nhất', 'sort.asc': 'Giá thấp đến cao', 'sort.desc': 'Giá cao đến thấp',
    'price.any': 'Mọi mức giá', 'price.0-8': 'Dưới 8 triệu', 'price.8-15': '8 - 15 triệu', 'price.15-25': '15 - 25 triệu', 'price.25+': 'Trên 25 triệu',
    'any': 'Tất cả',
    'studio': 'Studio', 'br': 'PN', 'perMonth': '₫/tháng', 'perKwh': '₫/kWh', 'perM3': '₫/m³', 'feeMonth': '/tháng',
    'ask': 'Hỏi xem căn', 'ask.note': 'Yêu cầu được gửi tới mọi môi giới đang rao căn này', 'ask.market': 'Yêu cầu xem căn gửi đến môi giới sẽ ghi rõ giá thấp nhất trên thị trường hiện có', 'askL': 'Hỏi xem căn này', 'ask.nobot': 'Chưa có bot khách để mở', 'ask.off': 'Tạm chưa nhận yêu cầu',
    'clear': 'Xóa', 'apply': 'Xem kết quả', 'loadMore': 'Xem thêm', 'end': 'Hết danh sách.',
    'detail': 'Chi tiết căn', 'back': 'Quay lại',
    'specs': 'Thông số', 'amen': 'Tiện ích', 'hl': 'Điểm nổi bật', 'photos': 'ảnh', 'nophoto': 'Chưa có ảnh công khai',
    'privacy': 'Số điện thoại môi giới được giữ kín. Bấm "Hỏi xem căn" để mở bot khách TrueNest trên Telegram và đặt lịch xem.',
    'empty.t': 'Không có căn khớp', 'empty.p': 'Thử nới khoảng giá hoặc bỏ bớt bộ lọc.', 'empty.b': 'Xóa bộ lọc',
    'err.t': 'Không tải được danh sách', 'err.p': 'Mạng đang chậm hoặc mất kết nối. Dữ liệu căn không bị mất.', 'err.b': 'Thử lại',
    'rl.t': 'Bạn xem hơi nhanh', 'rl.p': 'Trang tạm dừng để chống quét tự động. Chờ một chút rồi thử lại.',
    'rl.b': 'Thử lại sau {n} giây', 'rl.b0': 'Thử lại', 'rl.code': 'Mã 429',
    'nf.t': 'Không tìm thấy căn này', 'nf.p': 'Căn có thể đã cho thuê hoặc đã gỡ.', 'nf.b': 'Xem tất cả căn',
    'loading': 'Đang tải', 'theme': 'Đổi sáng/tối', 'language': 'Ngôn ngữ',
    'cmp.title': 'So sánh', 'cmp.btn': 'So sánh ({n})', 'cmp.add': 'Thêm vào so sánh', 'cmp.in': 'Đã chọn so sánh',
    'cmp.max': 'Tối đa {n} căn', 'cmp.saved': 'Lưu trên trình duyệt này', 'cmp.clear': 'Bỏ chọn',
    'cmp.legend': 'Ô tô nhẹ = tốt nhất trong các căn đã chọn', 'cmp.none': 'Chọn ít nhất 2 căn để so sánh.',
    'cmp.gone': 'Có căn đã chọn không còn trong danh mục.',
    'mk.head': 'Giá so với khu', 'mk.lv.vlo': 'Rất thấp so với trung vị khu (−{pct}%)', 'mk.lv.lo': 'Thấp hơn {pct}% so với trung vị khu',
    'mk.lv.eq': 'Ngang trung vị khu (chênh không quá 5%)', 'mk.lv.hi': 'Cao hơn {pct}% so với trung vị khu',
    'mk.lv.vhi': 'Rất cao so với trung vị khu (+{pct}%)',
    'mk.lack': 'Chưa đủ dữ liệu thị trường (n={n})',
    'mk.lackP': 'Cần ít nhất {min} căn cùng quận, số PN, loại nhà mới so giá được.',
    'mk.p25': 'P25', 'mk.med': 'Trung vị', 'mk.p75': 'P75', 'mk.you': 'Căn này',
    'mk.tn': 'Dựa trên n={n} căn cùng quận, số PN, loại nhà · TrueNest phân tích',
    'k.price': 'Giá / tháng', 'k.district': 'Quận / phường', 'k.bed': 'Phòng ngủ', 'k.bath': 'Phòng tắm', 'k.area': 'Diện tích',
    'k.floor': 'Tầng', 'k.furn': 'Nội thất', 'k.avail': 'Dọn vào từ', 'k.lease': 'Hợp đồng tối thiểu', 'k.dep': 'Tiền cọc',
    'furn.short.full': 'Đủ', 'furn.short.basic': 'Cơ bản', 'furn.short.empty': 'Không',
    'k.pet': 'Thú cưng', 'k.fee': 'Phí quản lý', 'k.elec': 'Điện', 'k.water': 'Nước', 'k.bal': 'Hướng ban công',
    'incl': 'Đã gồm', 'month1': '1 tháng', 'monthN': '{n} tháng',
    'desc': 'Mô tả',
    'mp.head': 'Khu vực', 'mp.label': 'Khu vực: {w}, {d}. Vị trí chính xác chỉ hiện sau khi chốt lịch xem.',
    'hm.h': 'Tìm căn thuê Đà Nẵng, giá so với khu rõ ràng',
    'hm.p': 'Các căn do môi giới đăng trên TrueNest. Tin trùng được gộp thành một căn, bạn thấy một dòng cho mỗi căn.',
    'hm.city': 'Đà Nẵng', 'hm.cnt': 'căn đang có', 'hm.upd.today': 'Cập nhật hôm nay', 'hm.upd.yday': 'Cập nhật hôm qua', 'hm.upd.date': 'Cập nhật {d}',
    'hm.feat': 'Căn mới nhất', 'hm.all': 'Xem tất cả', 'hm.allN': 'Xem tất cả {n} căn',
    'pr.h': 'Giá theo quận', 'pr.sub': 'Trung vị giá thuê mỗi tháng', 'pr.dist': 'Quận', 'pr.lack': 'chưa đủ dữ liệu',
    'pr.src': 'Trung vị của n căn cùng quận, số PN, loại nhà · TrueNest phân tích',
    'pr.rule': 'Ô có dưới {min} căn không hiện giá.', 'pr.stu': 'Studio không chia theo số PN.',
    'pr.none': 'Chưa có bảng giá',
    'ty.apartment': 'Căn hộ', 'ty.house': 'Nhà', 'ty.studio': 'Studio', 'ty.villa': 'Biệt thự',
    'me.h': 'Cách TrueNest tính giá',
    'me.p': 'Mỗi ô là trung vị giá chào của các căn cùng quận, cùng số phòng ngủ và cùng loại nhà. Ô nào có dưới {min} căn thì không hiện giá, vì quá ít thì không đại diện. Một căn thật chỉ được đếm một lần dù nhiều môi giới cùng đăng. Đây là số tham khảo thị trường, không phải định giá cho từng căn.',
    'po.h': 'Vì sao thấy giá thấp nhất',
    'po.p': 'Khi một căn được nhiều môi giới cùng đăng, TrueNest gộp thành một căn và hiện môi giới có giá thấp nhất. Số điện thoại môi giới được giữ kín; bấm "Hỏi xem căn" để mở bot đặt lịch xem nhà trên Telegram.',
    'sf.h': 'An toàn khi thuê', 'sf.sum': '5 điều cần nhớ', 'sf.open': 'Mở', 'sf.close': 'Thu gọn',
    'sf.1': 'Không chuyển tiền cọc trước khi đã xem nhà và gặp chủ nhà hoặc người đại diện thật.',
    'sf.2': 'Đọc kỹ hợp đồng: tiền cọc, thời hạn, điều kiện hoàn cọc, điện nước và các phí phải ghi rõ.',
    'sf.3': 'Đi xem trực tiếp, chụp lại hiện trạng và đối chiếu với ảnh đã đăng.',
    'sf.4': 'Cảnh giác dấu hiệu lừa: giá rẻ bất thường, bị giục chuyển tiền gấp, chủ nhà "đang ở nước ngoài".',
    'sf.5': 'Chỉ trả tiền qua kênh truy vết được và lấy biên nhận; chỉ đưa giấy tờ cá nhân khi thật cần.',
    'foot.note': 'Trang công khai, không chỉ mục tìm kiếm.',
    'hm.empty.t': 'Chưa có căn nào để hiện', 'hm.empty.p': 'Danh mục đang được cập nhật. Vui lòng quay lại sau.', 'hm.empty.b': 'Tải lại'
  };

  /* ko/zh/ru: first block = original sample, Object.assign blocks below complete the key set (K1, 19/11). Prices use the native unit: ko 만 / zh 万 (10,000 ₫), ru млн. */
  S.ko = {
    'search.hero': '다낭 임대 주택', 'search.ph': '동, 구, 주택 유형 검색…',
    'title': 'TrueNest 매물', 'sub': '{n}개', 'sub.upd.today': '오늘 업데이트', 'sub.upd.yday': '어제 업데이트',
    'filters': '필터', 'district': '구', 'price': '가격', 'beds': '침실', 'type': '유형', 'sort': '정렬',
    'sort.new': '최신순', 'sort.asc': '낮은 가격순', 'sort.desc': '높은 가격순', 'studio': '스튜디오', 'br': '침실', 'perMonth': '₫/월',
    'ask': '방문 문의', 'ask.note': '이 매물을 등록한 모든 중개인에게 요청이 전달됩니다', 'ask.market': '매물 열람 요청에는 현재 시장 최저가가 명시되어 중개인에게 전달됩니다', 'loadMore': '더 보기', 'detail': '매물 상세', 'specs': '상세 정보', 'amen': '편의시설', 'hl': '하이라이트',
    'privacy': '중개인 전화번호는 공개되지 않습니다. "문의"를 누르면 Telegram 고객 봇이 열리고 방문 예약을 할 수 있습니다.',
    'cmp.title': '비교', 'cmp.btn': '비교 ({n})', 'cmp.add': '비교에 추가', 'cmp.in': '비교에 추가됨', 'cmp.clear': '해제',
    'k.price': '월세', 'k.district': '구 / 동', 'k.bed': '침실', 'k.bath': '욕실', 'k.area': '면적', 'k.floor': '층', 'k.furn': '가구',
    'furn.short.full': '완비', 'furn.short.basic': '기본', 'furn.short.empty': '없음',
    'k.avail': '입주 가능일', 'k.lease': '최소 계약', 'k.dep': '보증금', 'k.pet': '반려동물', 'k.fee': '관리비', 'k.elec': '전기',
    'k.water': '수도', 'k.bal': '발코니 방향', 'incl': '포함',
    'mk.head': '지역 대비 가격', 'mk.med': '중앙값', 'mk.you': '이 매물',
    'hm.h': '다낭 임대, 지역 대비 가격을 한눈에', 'hm.city': '다낭', 'hm.cnt': '개 매물', 'hm.upd.today': '오늘 업데이트', 'hm.upd.yday': '어제 업데이트', 'hm.feat': '최신 매물',
    'hm.all': '전체 보기', 'hm.allN': '전체 {n}개 보기', 'pr.h': '지역별 가격', 'pr.sub': '월세 중앙값', 'pr.dist': '구', 'pr.lack': '데이터 부족',
    'ty.apartment': '아파트', 'ty.house': '주택', 'ty.studio': '스튜디오', 'ty.villa': '빌라',
    'me.h': 'TrueNest 가격 산정 방식', 'po.h': '최저가가 보이는 이유', 'sf.h': '임대 시 안전 수칙', 'sf.sum': '5가지 핵심', 'sf.open': '열기', 'sf.close': '접기',
    'foot.note': '공개 페이지이며 검색 색인에서 제외됩니다.', 'language': '언어'
  };
  S.zh = {
    'search.hero': '岘港出租房源', 'search.ph': '搜索坊、区、房屋类型…',
    'title': 'TrueNest 房源', 'sub': '{n} 套', 'sub.upd.today': '今日更新', 'sub.upd.yday': '昨日更新',
    'filters': '筛选', 'district': '区', 'price': '价格', 'beds': '卧室', 'type': '类型', 'sort': '排序',
    'sort.new': '最新', 'sort.asc': '价格从低到高', 'sort.desc': '价格从高到低', 'studio': '开间', 'br': '卧', 'perMonth': '₫/月',
    'ask': '咨询看房', 'ask.note': '请求会发送给所有挂牌此房源的经纪人', 'ask.market': '发送给经纪人的看房请求会注明当前市场最低价', 'loadMore': '查看更多', 'detail': '房源详情', 'specs': '详细信息', 'amen': '配套设施', 'hl': '亮点',
    'privacy': '经纪人电话不公开。点击“咨询”将打开 Telegram 客户机器人，可预约看房。',
    'cmp.title': '对比', 'cmp.btn': '对比 ({n})', 'cmp.add': '加入对比', 'cmp.in': '已加入对比', 'cmp.clear': '清除',
    'k.price': '月租', 'k.district': '区 / 坊', 'k.bed': '卧室', 'k.bath': '卫生间', 'k.area': '面积', 'k.floor': '楼层', 'k.furn': '家具',
    'furn.short.full': '齐全', 'furn.short.basic': '基本', 'furn.short.empty': '无',
    'k.avail': '可入住日期', 'k.lease': '最短租期', 'k.dep': '押金', 'k.pet': '宠物', 'k.fee': '物业费', 'k.elec': '电费',
    'k.water': '水费', 'k.bal': '阳台朝向', 'incl': '已包含',
    'mk.head': '价格对比区域', 'mk.med': '中位数', 'mk.you': '本房源',
    'hm.h': '岘港租房，价格对比一目了然', 'hm.city': '岘港', 'hm.cnt': '套在租', 'hm.upd.today': '今日更新', 'hm.upd.yday': '昨日更新', 'hm.feat': '最新房源',
    'hm.all': '查看全部', 'hm.allN': '查看全部 {n} 套', 'pr.h': '各区价格', 'pr.sub': '月租中位数', 'pr.dist': '区', 'pr.lack': '数据不足',
    'ty.apartment': '公寓', 'ty.house': '住宅', 'ty.studio': '开间', 'ty.villa': '别墅',
    'me.h': 'TrueNest 如何计算价格', 'po.h': '为什么显示最低价', 'sf.h': '租房安全提示', 'sf.sum': '5 个要点', 'sf.open': '展开', 'sf.close': '收起',
    'foot.note': '公开页面，不被搜索引擎收录。', 'language': '语言'
  };
  S.ru = {
    'search.hero': 'Аренда жилья в Дананге', 'search.ph': 'Поиск по кварталу, району, типу жилья…',
    'title': 'Объекты TrueNest', 'sub': '{n} объектов', 'sub.upd.today': 'обновлено сегодня', 'sub.upd.yday': 'обновлено вчера',
    'filters': 'Фильтры', 'district': 'Район', 'price': 'Цена', 'beds': 'Спальни', 'type': 'Тип', 'sort': 'Порядок',
    'sort.new': 'Новые', 'sort.asc': 'Сначала дешевле', 'sort.desc': 'Сначала дороже', 'studio': 'Студия', 'br': 'спал.', 'perMonth': '₫/мес',
    'ask': 'Запросить просмотр', 'ask.note': 'Запрос получат все брокеры, у которых есть этот объект', 'ask.market': 'В запросе на просмотр, отправленном брокерам, будет указана самая низкая рыночная цена на сегодня', 'loadMore': 'Показать ещё', 'detail': 'Объект', 'specs': 'Характеристики', 'amen': 'Удобства', 'hl': 'Особенности',
    'privacy': 'Телефон брокера скрыт. Нажмите «Запрос», чтобы открыть клиентский бот TrueNest в Telegram и записаться на просмотр.',
    'cmp.title': 'Сравнение', 'cmp.btn': 'Сравнить ({n})', 'cmp.add': 'Добавить к сравнению', 'cmp.in': 'Добавлено', 'cmp.clear': 'Сбросить',
    'k.price': 'Цена / мес', 'k.district': 'Район / квартал', 'k.bed': 'Спальни', 'k.bath': 'Ванные', 'k.area': 'Площадь', 'k.floor': 'Этаж',
    'furn.short.full': 'Полная', 'furn.short.basic': 'Базовая', 'furn.short.empty': 'Нет',
    'k.furn': 'Мебель', 'k.avail': 'Заезд с', 'k.lease': 'Мин. срок', 'k.dep': 'Залог', 'k.pet': 'Питомцы', 'k.fee': 'Управление',
    'k.elec': 'Электричество', 'k.water': 'Вода', 'k.bal': 'Балкон', 'incl': 'Включено',
    'mk.head': 'Цена к району', 'mk.med': 'Медиана', 'mk.you': 'Этот объект',
    'hm.h': 'Аренда в Дананге: цена в сравнении с районом', 'hm.city': 'Дананг', 'hm.cnt': 'объектов', 'hm.upd.today': 'Обновлено сегодня', 'hm.upd.yday': 'Обновлено вчера', 'hm.feat': 'Новые объекты',
    'hm.all': 'Смотреть все', 'hm.allN': 'Смотреть все ({n})', 'pr.h': 'Цены по районам', 'pr.sub': 'Медиана аренды', 'pr.dist': 'Район', 'pr.lack': 'мало данных',
    'ty.apartment': 'Квартира', 'ty.house': 'Дом', 'ty.studio': 'Студия', 'ty.villa': 'Вилла',
    'me.h': 'Как TrueNest считает цену', 'po.h': 'Почему видна самая низкая цена', 'sf.h': 'Безопасная аренда', 'sf.sum': '5 правил', 'sf.open': 'Открыть', 'sf.close': 'Свернуть',
    'foot.note': 'Публичная страница, не индексируется поисковиками.', 'language': 'Язык'
  };

  Object.assign(S.ko, {
    'sub.upd.date': '{d} 업데이트',
    'price.any': '전체 가격', 'price.0-8': '800만 ₫ 미만', 'price.8-15': '800 - 1,500만 ₫', 'price.15-25': '1,500 - 2,500만 ₫', 'price.25+': '2,500만 ₫ 이상',
    'any': '전체', 'perKwh': '₫/kWh', 'perM3': '₫/m³', 'feeMonth': '/월',
    'askL': '이 매물 문의', 'ask.nobot': '고객 봇이 아직 준비되지 않았습니다', 'ask.off': '아직 요청을 받지 않음',
    'clear': '지우기', 'apply': '결과 보기', 'end': '목록의 끝입니다.', 'back': '뒤로',
    'photos': '사진', 'nophoto': '공개 사진이 아직 없습니다',
    'empty.t': '조건에 맞는 매물이 없습니다', 'empty.p': '가격 범위를 넓히거나 필터를 줄여 보세요.', 'empty.b': '필터 지우기',
    'err.t': '목록을 불러올 수 없습니다', 'err.p': '네트워크가 느리거나 연결이 끊겼습니다. 매물 데이터는 사라지지 않았습니다.', 'err.b': '다시 시도',
    'rl.t': '조금 빠르게 보고 계세요', 'rl.p': '자동 수집을 막기 위해 페이지가 잠시 멈췄습니다. 잠시 기다렸다가 다시 시도해 주세요.',
    'rl.b': '{n}초 후 다시 시도', 'rl.b0': '다시 시도', 'rl.code': '오류 429',
    'nf.t': '매물을 찾을 수 없습니다', 'nf.p': '이미 계약되었거나 삭제된 매물일 수 있습니다.', 'nf.b': '전체 매물 보기',
    'loading': '불러오는 중', 'theme': '라이트/다크 전환',
    'cmp.max': '최대 {n}개까지', 'cmp.saved': '이 브라우저에 저장됨', 'cmp.legend': '연한 강조 = 선택한 매물 중 최고',
    'cmp.none': '비교하려면 매물을 2개 이상 선택하세요.', 'cmp.gone': '선택한 매물 중 더 이상 게시되지 않은 것이 있습니다.',
    'mk.lv.vlo': '지역 중앙값보다 매우 낮음 (−{pct}%)', 'mk.lv.lo': '지역 중앙값보다 {pct}% 낮음',
    'mk.lv.eq': '지역 중앙값과 비슷함 (5% 이내)', 'mk.lv.hi': '지역 중앙값보다 {pct}% 높음', 'mk.lv.vhi': '지역 중앙값보다 매우 높음 (+{pct}%)',
    'mk.lack': '시장 데이터 부족 (n={n})', 'mk.lackP': '가격을 비교하려면 같은 구·침실 수·유형의 매물이 최소 {min}개 필요합니다.',
    'mk.p25': 'P25', 'mk.p75': 'P75', 'mk.tn': '같은 구·침실 수·유형의 n={n}개 매물 기준 · TrueNest 분석',
    'month1': '1개월', 'monthN': '{n}개월',
    'desc': '설명',
    'mp.head': '지역', 'mp.label': '지역: {w}, {d}. 정확한 위치는 방문 일정이 확정된 후에만 표시됩니다.',
    'hm.p': 'TrueNest 중개인이 올린 매물입니다. 중복 게시글은 하나로 합쳐져 매물당 한 줄만 보입니다.', 'hm.upd.date': '{d} 업데이트',
    'pr.src': '같은 구·침실 수·유형 n개 매물의 중앙값 · TrueNest 분석',
    'pr.rule': '매물이 {min}개 미만인 칸에는 가격이 표시되지 않습니다.', 'pr.stu': '스튜디오는 침실 수로 나누지 않습니다.', 'pr.none': '가격표가 아직 없습니다',
    'me.p': '각 칸은 같은 구, 같은 침실 수, 같은 유형 매물의 호가 중앙값입니다. 매물이 {min}개 미만인 칸은 대표성이 없어 가격을 표시하지 않습니다. 여러 중개인이 올려도 실제 매물 하나는 한 번만 집계됩니다. 시장 참고 자료이며 개별 매물의 감정가가 아닙니다.',
    'po.p': '여러 중개인이 같은 매물을 올리면 TrueNest가 하나로 합쳐 가장 낮은 가격의 중개인을 보여 줍니다. 중개인 전화번호는 공개되지 않습니다. "문의"를 누르면 Telegram 예약 봇이 열리고 방문 일정을 잡을 수 있습니다.',
    'sf.1': '매물을 직접 보고 집주인 또는 실제 대리인을 만나기 전에는 보증금을 보내지 마세요.',
    'sf.2': '계약서를 꼼꼼히 읽으세요. 보증금, 기간, 환불 조건, 공과금과 수수료가 모두 명시되어야 합니다.',
    'sf.3': '직접 방문해 상태를 사진으로 남기고 게시된 사진과 비교하세요.',
    'sf.4': '위험 신호를 조심하세요. 지역 시세보다 훨씬 낮은 가격, 급한 송금 요구, "해외에 있는" 집주인.',
    'sf.5': '추적 가능한 방법으로만 결제하고 영수증을 받으세요. 신분증은 꼭 필요할 때만 제공하세요.',
    'hm.empty.t': '아직 표시할 매물이 없습니다', 'hm.empty.p': '매물을 업데이트하는 중입니다. 나중에 다시 확인해 주세요.', 'hm.empty.b': '새로고침'
  });
  Object.assign(S.zh, {
    'sub.upd.date': '{d} 更新',
    'price.any': '不限价格', 'price.0-8': '800万 ₫ 以下', 'price.8-15': '800 - 1500万 ₫', 'price.15-25': '1500 - 2500万 ₫', 'price.25+': '2500万 ₫ 以上',
    'any': '不限', 'perKwh': '₫/度', 'perM3': '₫/m³', 'feeMonth': '/月',
    'askL': '咨询此房源', 'ask.nobot': '客户机器人暂未开通', 'ask.off': '暂不接受请求',
    'clear': '清除', 'apply': '查看结果', 'end': '已到列表末尾。', 'back': '返回',
    'photos': '张照片', 'nophoto': '暂无公开照片',
    'empty.t': '没有符合条件的房源', 'empty.p': '试试放宽价格范围或减少筛选条件。', 'empty.b': '清除筛选',
    'err.t': '无法加载房源列表', 'err.p': '网络缓慢或连接已断开。房源数据不会丢失。', 'err.b': '重试',
    'rl.t': '您浏览得有点快', 'rl.p': '页面暂时停止响应，以防止自动抓取。请稍等片刻后重试。',
    'rl.b': '{n} 秒后重试', 'rl.b0': '重试', 'rl.code': '错误 429',
    'nf.t': '未找到该房源', 'nf.p': '该房源可能已出租或已下架。', 'nf.b': '查看全部房源',
    'loading': '加载中', 'theme': '切换浅色/深色',
    'cmp.max': '最多 {n} 套', 'cmp.saved': '已保存在此浏览器', 'cmp.legend': '浅色高亮 = 所选房源中最优',
    'cmp.none': '请至少选择 2 套房源进行对比。', 'cmp.gone': '所选房源中有已下架的。',
    'mk.lv.vlo': '远低于本区中位数（−{pct}%）', 'mk.lv.lo': '比本区中位数低 {pct}%',
    'mk.lv.eq': '与本区中位数相当（相差不超过 5%）', 'mk.lv.hi': '比本区中位数高 {pct}%', 'mk.lv.vhi': '远高于本区中位数（+{pct}%）',
    'mk.lack': '市场数据不足（n={n}）', 'mk.lackP': '同区、同卧室数、同类型的房源至少需要 {min} 套才能比较价格。',
    'mk.p25': 'P25', 'mk.p75': 'P75', 'mk.tn': '基于同区、同卧室数、同类型的 n={n} 套房源 · TrueNest 分析',
    'month1': '1 个月', 'monthN': '{n} 个月',
    'desc': '描述',
    'mp.head': '区域', 'mp.label': '区域：{w}，{d}。确认看房后才会显示准确位置。',
    'hm.p': 'TrueNest 经纪人发布的房源。重复帖子会合并为一套，每套房源只显示一行。', 'hm.upd.date': '{d} 更新',
    'pr.src': '同区、同卧室数、同类型 n 套房源的中位数 · TrueNest 分析',
    'pr.rule': '房源少于 {min} 套的格子不显示价格。', 'pr.stu': '开间不按卧室数拆分。', 'pr.none': '暂无价格表',
    'me.p': '每个格子是同区、同卧室数、同类型房源的挂牌价中位数。房源少于 {min} 套的格子不显示价格，因为样本太少不具代表性。同一套真实房源即使被多位经纪人发布，也只计一次。这些是市场参考，不是对单套房源的估价。',
    'po.p': '多位经纪人发布同一套房源时，TrueNest 会合并为一套，并显示报价最低的经纪人。经纪人电话不公开；点击“咨询”将打开 Telegram 预约机器人，可预约看房。',
    'sf.1': '在看房并见到房东或其真实代表之前，不要支付押金。',
    'sf.2': '仔细阅读合同：押金、租期、退还条件、水电和各项费用都必须写明。',
    'sf.3': '亲自看房，拍下现状，并与发布的照片对照。',
    'sf.4': '警惕风险信号：价格远低于本区、催促快速转账、房东“在国外”。',
    'sf.5': '只通过可追溯的渠道付款并索要收据；证件仅在确实需要时提供。',
    'hm.empty.t': '暂无可显示的房源', 'hm.empty.p': '房源正在更新，请稍后再来。', 'hm.empty.b': '重新加载'
  });
  Object.assign(S.ru, {
    'sub.upd.date': 'обновлено {d}',
    'price.any': 'Любая цена', 'price.0-8': 'До 8 млн', 'price.8-15': '8 - 15 млн', 'price.15-25': '15 - 25 млн', 'price.25+': 'Свыше 25 млн',
    'any': 'Любой', 'perKwh': '₫/кВт·ч', 'perM3': '₫/м³', 'feeMonth': '/мес',
    'askL': 'Запросить просмотр', 'ask.nobot': 'Клиентский бот пока не настроен', 'ask.off': 'Пока не принимаем заявки',
    'clear': 'Сбросить', 'apply': 'Показать', 'end': 'Конец списка.', 'back': 'Назад',
    'photos': 'фото', 'nophoto': 'Публичных фото пока нет',
    'empty.t': 'Ничего не найдено', 'empty.p': 'Расширьте диапазон цены или уберите часть фильтров.', 'empty.b': 'Сбросить фильтры',
    'err.t': 'Не удалось загрузить список', 'err.p': 'Сеть работает медленно или соединение прервано. Данные объектов не потеряны.', 'err.b': 'Повторить',
    'rl.t': 'Вы просматриваете слишком быстро', 'rl.p': 'Страница временно приостановлена для защиты от автоматического сбора данных. Немного подождите и повторите.',
    'rl.b': 'Повторить через {n} с', 'rl.b0': 'Повторить', 'rl.code': 'Ошибка 429',
    'nf.t': 'Объект не найден', 'nf.p': 'Возможно, объект уже сдан или снят с публикации.', 'nf.b': 'Все объекты',
    'loading': 'Загрузка', 'theme': 'Светлая/тёмная тема',
    'cmp.max': 'Не более {n} объектов', 'cmp.saved': 'Сохранено в этом браузере', 'cmp.legend': 'Мягкая подсветка = лучшее среди выбранных',
    'cmp.none': 'Выберите минимум 2 объекта для сравнения.', 'cmp.gone': 'Один из выбранных объектов больше не опубликован.',
    'mk.lv.vlo': 'Намного ниже медианы района (−{pct}%)', 'mk.lv.lo': 'На {pct}% ниже медианы района',
    'mk.lv.eq': 'На уровне медианы района (в пределах 5%)', 'mk.lv.hi': 'На {pct}% выше медианы района', 'mk.lv.vhi': 'Намного выше медианы района (+{pct}%)',
    'mk.lack': 'Недостаточно данных рынка (n={n})', 'mk.lackP': 'Для сравнения цен нужно не менее {min} объектов того же района, с тем же числом спален и типом.',
    'mk.p25': 'P25', 'mk.p75': 'P75', 'mk.tn': 'По n={n} объектам того же района, с тем же числом спален и типом · анализ TrueNest',
    'month1': '1 месяц', 'monthN': '{n} мес.',
    'desc': 'Описание',
    'mp.head': 'Район', 'mp.label': 'Район: {w}, {d}. Точное расположение показывается только после подтверждения просмотра.',
    'hm.p': 'Объекты, опубликованные брокерами TrueNest. Повторные объявления объединяются в один объект, поэтому на каждый объект одна строка.', 'hm.upd.date': 'Обновлено {d}',
    'pr.src': 'Медиана n объектов того же района, с тем же числом спален и типом · анализ TrueNest',
    'pr.rule': 'В ячейках, где меньше {min} объектов, цена не показывается.', 'pr.stu': 'Студии не делятся по числу спален.', 'pr.none': 'Таблицы цен пока нет',
    'me.p': 'Каждая ячейка — медиана запрашиваемой цены объектов того же района, с тем же числом спален и типом. Если в ячейке меньше {min} объектов, цена не показывается: выборка слишком мала. Один реальный объект считается один раз, даже если его опубликовали несколько брокеров. Это ориентир рынка, а не оценка отдельного объекта.',
    'po.p': 'Когда один объект публикуют несколько брокеров, TrueNest объединяет их в один и показывает брокера с самой низкой ценой. Телефоны брокеров скрыты; нажмите «Запрос», чтобы открыть бот записи в Telegram и назначить просмотр.',
    'sf.1': 'Не вносите залог, пока не посмотрели объект и не встретили владельца или его настоящего представителя.',
    'sf.2': 'Внимательно читайте договор: залог, срок, условия возврата, коммунальные и прочие платежи должны быть прописаны.',
    'sf.3': 'Смотрите лично, фотографируйте состояние и сравнивайте с фото в объявлении.',
    'sf.4': 'Остерегайтесь тревожных признаков: цена намного ниже района, давление с быстрым переводом денег, владелец «за границей».',
    'sf.5': 'Платите только отслеживаемыми способами и берите расписку; документы передавайте, только когда это действительно нужно.',
    'hm.empty.t': 'Пока нечего показать', 'hm.empty.p': 'Объекты обновляются. Загляните позже.', 'hm.empty.b': 'Обновить'
  });

  /* KHO-M24 detail layout (24/11/2026). */
  Object.assign(S.en, {
    'save': 'Save', 'compare.action': 'Compare', 'share': 'Share', 'share.copied': 'Link copied',
    'avail.from': 'Available from {d}', 'cost.h': 'Move-in costs', 'cost.prepaid': 'Rent paid upfront',
    'cost.deposit': 'Deposit', 'cost.total': 'Total', 'cost.note': 'Electricity and water are charged separately.',
    'cost.need': 'Needed at move-in', 'agent.h': 'Broker'
  });
  Object.assign(S.vi, {
    'save': 'Lưu', 'compare.action': 'So sánh', 'share': 'Chia sẻ', 'share.copied': 'Đã chép liên kết',
    'avail.from': 'Trống từ {d}', 'cost.h': 'Chi phí vào ở', 'cost.prepaid': 'Tiền thuê trả trước',
    'cost.deposit': 'Tiền cọc', 'cost.total': 'Tổng', 'cost.note': 'Điện nước tính riêng.',
    'cost.need': 'Cần có khi nhận nhà', 'agent.h': 'Môi giới'
  });
  Object.assign(S.ko, {
    'save': '저장', 'compare.action': '비교', 'share': '공유', 'share.copied': '링크가 복사되었습니다',
    'avail.from': '{d}부터 입주 가능', 'cost.h': '입주 비용', 'cost.prepaid': '선불 월세',
    'cost.deposit': '보증금', 'cost.total': '합계', 'cost.note': '전기와 수도 요금은 별도입니다.',
    'cost.need': '입주 시 필요 금액', 'agent.h': '중개인'
  });
  Object.assign(S.zh, {
    'save': '收藏', 'compare.action': '对比', 'share': '分享', 'share.copied': '链接已复制',
    'avail.from': '{d} 起可入住', 'cost.h': '入住费用', 'cost.prepaid': '预付租金',
    'cost.deposit': '押金', 'cost.total': '合计', 'cost.note': '水电费另计。',
    'cost.need': '入住时需准备', 'agent.h': '经纪人'
  });
  Object.assign(S.ru, {
    'save': 'Сохранить', 'compare.action': 'Сравнить', 'share': 'Поделиться', 'share.copied': 'Ссылка скопирована',
    'avail.from': 'Свободно с {d}', 'cost.h': 'Расходы при въезде', 'cost.prepaid': 'Предоплата аренды',
    'cost.deposit': 'Залог', 'cost.total': 'Итого', 'cost.note': 'Электричество и вода оплачиваются отдельно.',
    'cost.need': 'Нужно при въезде', 'agent.h': 'Брокер'
  });

  /* KHO-V3 (decision 78, 23/11/2026): the many-prices story. n counts distinct brokers, k counts price levels. */
  Object.assign(S.en, {
    'story.brokers_prices': '{n} brokers list this home at different prices. The listing with the best price is the one shown.',
    'story.brokers_same_price': '{n} brokers list this home at the same price.',
    'story.one_broker_prices': 'The broker has listed this home at {k} prices and the best one is shown.',
    'also': 'Also listed at {list}', 'sus.line': '{p} · Price may be wrong', 'best': 'Best price',
    /* FRESHLABEL /kho: Khanh duyet nguyen van 11/12 (docs/design/fresh-label-2026-12-11.md) */
    'fresh.today': 'Confirmed today', 'fresh.yday': 'Confirmed yesterday', 'fresh.days': 'Confirmed {n} days ago', 'fresh.last': 'Last confirmed {n} days ago',
    'fresh.stale': '⚠️ Last confirmed {n} days ago. Check with the agent before visiting.',
    'lv.row': 'Listed at {k} prices', 'lv.all': 'See all', 'lv.h': 'Price levels', 'lv.same': 'Also listed at this price',
    'lv.posts': '{n} posts', 'lv.post1': '1 post', 'lv.sus': 'Price may be wrong', 'lv.close': 'Close',
    'lv.note': 'The large price on the page is the lowest one in a reasonable range. Prices marked "Price may be wrong" are still shown so you can judge.'
  });
  Object.assign(S.vi, {
    'story.brokers_prices': 'Có {n} môi giới đăng tin này ở các mức giá khác nhau. Tin có mức giá tốt nhất được chọn hiển thị.',
    'story.brokers_same_price': 'Có {n} môi giới đăng tin này cùng giá.',
    'story.one_broker_prices': 'Môi giới đã rao căn này ở {k} mức giá, hiện giá tốt nhất.',
    'also': 'Còn được rao ở {list}', 'sus.line': '{p} · Giá có thể sai', 'best': 'Giá tốt nhất',
    /* FRESHLABEL /kho: Khanh duyet nguyen van 11/12 (docs/design/fresh-label-2026-12-11.md) */
    'fresh.today': 'Xác nhận hôm nay', 'fresh.yday': 'Xác nhận hôm qua', 'fresh.days': 'Xác nhận {n} ngày trước', 'fresh.last': 'Xác nhận lần cuối {n} ngày trước',
    'fresh.stale': '⚠️ Xác nhận lần cuối {n} ngày trước. Hỏi môi giới trước khi đi xem.',
    'lv.row': 'Rao ở {k} mức giá', 'lv.all': 'Xem tất cả', 'lv.h': 'Các mức giá', 'lv.same': 'Còn được rao ở mức này',
    'lv.posts': '{n} tin đăng', 'lv.post1': '1 tin đăng', 'lv.sus': 'Giá có thể sai', 'lv.close': 'Đóng',
    'lv.note': 'Giá lớn trên trang là mức rẻ nhất trong vùng hợp lý. Mức có nhãn "Giá có thể sai" vẫn hiện để bạn tự cân nhắc.'
  });
  Object.assign(S.ko, {
    'story.brokers_prices': '중개인 {n}명이 이 매물을 서로 다른 가격으로 등록했습니다. 가장 좋은 가격의 게시물이 표시됩니다.',
    'story.brokers_same_price': '중개인 {n}명이 이 매물을 같은 가격으로 등록했습니다.',
    'story.one_broker_prices': '중개인이 이 매물을 {k}가지 가격으로 등록했으며 최저가가 표시됩니다.',
    'also': '다른 가격 {list}', 'sus.line': '{p} · 가격 오류 가능', 'best': '최저가',
    /* FRESHLABEL /kho: Khanh duyet nguyen van 11/12 (docs/design/fresh-label-2026-12-11.md) */
    'fresh.today': '오늘 확인됨', 'fresh.yday': '어제 확인됨', 'fresh.days': '{n}일 전 확인됨', 'fresh.last': '마지막 확인 {n}일 전',
    'fresh.stale': '⚠️ 마지막 확인 {n}일 전. 방문 전에 중개인에게 확인하세요.',
    'lv.row': '{k}개 가격으로 게시됨', 'lv.all': '전체 보기', 'lv.h': '가격대', 'lv.same': '이 가격으로도 게시됨',
    'lv.posts': '게시물 {n}개', 'lv.post1': '게시물 1개', 'lv.sus': '가격 오류 가능', 'lv.close': '닫기',
    'lv.note': '페이지의 큰 가격은 합리적인 범위에서 가장 낮은 가격입니다. "가격 오류 가능" 표시가 있는 가격도 직접 판단하실 수 있도록 보여 드립니다.'
  });
  Object.assign(S.zh, {
    'story.brokers_prices': '有 {n} 位经纪人以不同价格发布了该房源，显示的是价格最优的那条。',
    'story.brokers_same_price': '有 {n} 位经纪人以相同价格发布了该房源。',
    'story.one_broker_prices': '经纪人以 {k} 种价格发布了该房源，当前显示最优价格。',
    'also': '另有报价 {list}', 'sus.line': '{p} · 价格可能有误', 'best': '最优价格',
    /* FRESHLABEL /kho: Khanh duyet nguyen van 11/12 (docs/design/fresh-label-2026-12-11.md) */
    'fresh.today': '今天已确认', 'fresh.yday': '昨天已确认', 'fresh.days': '{n}天前已确认', 'fresh.last': '最后确认于{n}天前',
    'fresh.stale': '⚠️ 最后确认于{n}天前。看房前请先向经纪人确认。',
    'lv.row': '共 {k} 种报价', 'lv.all': '查看全部', 'lv.h': '价格档位', 'lv.same': '该价格也有发布',
    'lv.posts': '{n} 条帖子', 'lv.post1': '1 条帖子', 'lv.sus': '价格可能有误', 'lv.close': '关闭',
    'lv.note': '页面上的大号价格是合理范围内的最低价。标有“价格可能有误”的价格仍会显示，供您自行判断。'
  });
  Object.assign(S.ru, {
    'story.brokers_prices': 'Этот объект разместили {n} брокера(ов) по разным ценам. Показано объявление с лучшей ценой.',
    'story.brokers_same_price': 'Этот объект разместили {n} брокера(ов) по одной цене.',
    'story.one_broker_prices': 'Брокер разместил объект по {k} разным ценам, показана лучшая.',
    'also': 'Также по цене: {list}', 'sus.line': '{p} · Возможна ошибка в цене', 'best': 'Лучшая цена',
    /* FRESHLABEL /kho: Khanh duyet nguyen van 11/12 (docs/design/fresh-label-2026-12-11.md) */
    'fresh.today': 'Подтверждено сегодня', 'fresh.yday': 'Подтверждено вчера', 'fresh.days': 'Подтверждено {n} дн. назад', 'fresh.last': 'Последнее подтверждение {n} дн. назад',
    'fresh.stale': '⚠️ Последнее подтверждение {n} дн. назад. Уточните у агента перед просмотром.',
    'lv.row': 'Объявлено по {k} ценам', 'lv.all': 'Все', 'lv.h': 'Уровни цен', 'lv.same': 'Также размещено по этой цене',
    'lv.posts': 'Объявлений: {n}', 'lv.post1': '1 объявление', 'lv.sus': 'Возможна ошибка в цене', 'lv.close': 'Закрыть',
    'lv.note': 'Крупная цена на странице — самая низкая в разумном диапазоне. Цены с пометкой «Возможна ошибка в цене» остаются на виду, чтобы вы могли оценить сами.'
  });

  /* KHO-M24 list states (24/11/2026). */
  Object.assign(S.en, { 'sub.plain': 'Listings from TrueNest brokers', 'notify.b': 'Ask the bot to notify me', 'rl.hint': 'Try again in about 1 minute' });
  Object.assign(S.vi, { 'sub.plain': 'Danh mục cho thuê từ môi giới TrueNest', 'notify.b': 'Nhờ bot báo khi có căn', 'rl.hint': 'Thử lại được sau khoảng 1 phút' });
  Object.assign(S.ko, { 'sub.plain': 'TrueNest 중개인 매물', 'notify.b': '새 매물이 생기면 봇 알림 받기', 'rl.hint': '약 1분 후 다시 시도해 주세요' });
  Object.assign(S.zh, { 'sub.plain': 'TrueNest 经纪人房源', 'notify.b': '有房源时让机器人通知我', 'rl.hint': '约 1 分钟后可重试' });
  Object.assign(S.ru, { 'sub.plain': 'Объекты от брокеров TrueNest', 'notify.b': 'Попросить бота сообщить о вариантах', 'rl.hint': 'Попробуйте снова примерно через 1 минуту' });

  /* Lookup with fallback: asked language, then English, then the key itself (never empty, never undefined). */
  function t(lang, key, params) {
    var text = (S[lang] && S[lang][key]) || S.en[key] || key;
    if (params) {
      text = text.replace(/\{(\w+)\}/g, function (m, name) { return params[name] === undefined ? m : String(params[name]); });
    }
    return text;
  }

  root.KhoI18n = { LANGS: LANGS, STRINGS: S, t: t };
  if (typeof module !== 'undefined' && module.exports) { module.exports = root.KhoI18n; }
})(typeof window !== 'undefined' ? window : globalThis);
