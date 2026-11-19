/* /kho i18n: ONE table of strings and ONE lookup. No DOM, no network.
 * vi and en are complete. ko/zh/ru may miss keys: a missing key falls back to the ENGLISH text, never to an empty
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
    'sub': 'Da Nang rentals · {n} listings',
    'sub.upd.today': 'updated today',
    'sub.upd.date': 'updated {d}',
    'filters': 'Filters', 'district': 'District', 'price': 'Price', 'beds': 'Bedrooms', 'type': 'Type', 'sort': 'Sort',
    'sort.new': 'Newest', 'sort.asc': 'Price: low to high', 'sort.desc': 'Price: high to low',
    'price.any': 'Any price', 'price.0-8': 'Under 8M', 'price.8-15': '8 - 15M', 'price.15-25': '15 - 25M', 'price.25+': 'Over 25M',
    'any': 'Any',
    'studio': 'Studio', 'br': 'BR', 'perMonth': '₫/mo', 'perKwh': '₫/kWh', 'perM3': '₫/m³', 'feeMonth': '/mo',
    'ask': 'Request', 'askL': 'Request a viewing', 'ask.nobot': 'Client bot not set up yet',
    'clear': 'Clear', 'apply': 'Show results', 'loadMore': 'Load more', 'end': 'End of list.',
    'detail': 'Listing', 'back': 'Back', 'fromPosts': 'Merged from {n} posts', 'onePost': '1 post',
    'specs': 'Details', 'amen': 'Amenities', 'hl': 'Highlights', 'photos': 'photos', 'nophoto': 'No public photo yet',
    'privacy': 'The broker\'s phone number stays private. Tap "Request" to open the TrueNest client bot on Telegram and book a viewing.',
    'empty.t': 'No matching places', 'empty.p': 'Try a wider price range or fewer filters.', 'empty.b': 'Clear filters',
    'err.t': 'Could not load', 'err.p': 'Check your connection and try again.', 'err.b': 'Try again',
    'rl.t': 'Too many requests', 'rl.p': 'You loaded the page too fast. Please wait a moment and try again.',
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
    'k.pet': 'Pets', 'k.fee': 'Management fee', 'k.elec': 'Electricity', 'k.water': 'Water', 'k.bal': 'Balcony faces',
    'incl': 'Included', 'month1': '1 month', 'monthN': '{n} months',
    'mp.head': 'Area', 'mp.label': 'Area: {w}, {d}. The exact location is shown only after a viewing is confirmed.',
    'hm.h': 'Find a Da Nang rental, with prices shown against the area',
    'hm.p': 'Places posted by TrueNest brokers. Duplicate posts are merged into one place, so you see one row per place.',
    'hm.cnt': 'places available', 'hm.upd.today': 'Updated today', 'hm.upd.date': 'Updated {d}',
    'hm.feat': 'Newest places', 'hm.all': 'See all', 'hm.allN': 'See all {n} places',
    'pr.h': 'Rent by district', 'pr.sub': 'Median monthly rent', 'pr.dist': 'District', 'pr.lack': 'not enough data',
    'pr.src': 'Median of n places of the same district, bedrooms and type · TrueNest analysis',
    'pr.rule': 'Cells with fewer than {min} places show no price.', 'pr.stu': 'Studios are not split by bedrooms.',
    'pr.none': 'No price table yet',
    'ty.apartment': 'Apartment', 'ty.house': 'House', 'ty.studio': 'Studio', 'ty.villa': 'Villa',
    'me.h': 'How TrueNest calculates prices',
    'me.p': 'Each cell is the median asking price of places in the same district, with the same number of bedrooms and the same type. Cells with fewer than {min} places show no price, because too few places is not representative. One real place is counted once even if several brokers post it. These are market references, not a valuation of any single place.',
    'po.h': 'Why you see the lowest price',
    'po.p': 'When several brokers post the same place, TrueNest merges them into one and shows the broker with the lowest price. Broker phone numbers stay private; tap "Request" to open the booking bot on Telegram and schedule a viewing.',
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
    'sub': 'Căn cho thuê Đà Nẵng · {n} căn',
    'sub.upd.today': 'cập nhật hôm nay', 'sub.upd.date': 'cập nhật {d}',
    'filters': 'Bộ lọc', 'district': 'Quận', 'price': 'Giá', 'beds': 'Phòng ngủ', 'type': 'Loại nhà', 'sort': 'Sắp xếp',
    'sort.new': 'Mới nhất', 'sort.asc': 'Giá thấp đến cao', 'sort.desc': 'Giá cao đến thấp',
    'price.any': 'Mọi mức giá', 'price.0-8': 'Dưới 8 triệu', 'price.8-15': '8 - 15 triệu', 'price.15-25': '15 - 25 triệu', 'price.25+': 'Trên 25 triệu',
    'any': 'Tất cả',
    'studio': 'Studio', 'br': 'PN', 'perMonth': '₫/tháng', 'perKwh': '₫/kWh', 'perM3': '₫/m³', 'feeMonth': '/tháng',
    'ask': 'Xin xem', 'askL': 'Xin xem căn này', 'ask.nobot': 'Chưa có bot khách để mở',
    'clear': 'Xóa', 'apply': 'Xem kết quả', 'loadMore': 'Xem thêm', 'end': 'Hết danh sách.',
    'detail': 'Chi tiết căn', 'back': 'Quay lại', 'fromPosts': 'Gộp từ {n} tin đăng', 'onePost': '1 tin đăng',
    'specs': 'Thông số', 'amen': 'Tiện ích', 'hl': 'Điểm nổi bật', 'photos': 'ảnh', 'nophoto': 'Chưa có ảnh công khai',
    'privacy': 'Số điện thoại môi giới được giữ kín. Bấm "Xin xem" để mở bot khách TrueNest trên Telegram và đặt lịch xem.',
    'empty.t': 'Không có căn khớp', 'empty.p': 'Thử nới khoảng giá hoặc bỏ bớt bộ lọc.', 'empty.b': 'Xóa bộ lọc',
    'err.t': 'Không tải được', 'err.p': 'Kiểm tra kết nối mạng rồi thử lại.', 'err.b': 'Thử lại',
    'rl.t': 'Quá nhiều yêu cầu', 'rl.p': 'Bạn đã tải trang quá nhanh. Vui lòng chờ một chút rồi thử lại.',
    'rl.b': 'Thử lại sau {n} giây', 'rl.b0': 'Thử lại', 'rl.code': 'Mã 429',
    'nf.t': 'Không tìm thấy căn này', 'nf.p': 'Căn có thể đã cho thuê hoặc đã gỡ.', 'nf.b': 'Xem tất cả căn',
    'loading': 'Đang tải', 'theme': 'Đổi sáng/tối', 'language': 'Ngôn ngữ',
    'cmp.title': 'So sánh', 'cmp.btn': 'So sánh ({n})', 'cmp.add': 'Thêm vào so sánh', 'cmp.in': 'Đã chọn so sánh',
    'cmp.max': 'Tối đa {n} căn', 'cmp.saved': 'Lưu trên trình duyệt này', 'cmp.clear': 'Bỏ chọn',
    'cmp.legend': 'Ô tô nhẹ = tốt nhất trong các căn đã chọn', 'cmp.none': 'Chọn ít nhất 2 căn để so sánh.',
    'cmp.gone': 'Có căn đã chọn không còn trong kho.',
    'mk.head': 'Giá so với khu', 'mk.lv.vlo': 'Rất thấp so với trung vị khu (−{pct}%)', 'mk.lv.lo': 'Thấp hơn {pct}% so với trung vị khu',
    'mk.lv.eq': 'Ngang trung vị khu (chênh không quá 5%)', 'mk.lv.hi': 'Cao hơn {pct}% so với trung vị khu',
    'mk.lv.vhi': 'Rất cao so với trung vị khu (+{pct}%)',
    'mk.lack': 'Chưa đủ dữ liệu thị trường (n={n})',
    'mk.lackP': 'Cần ít nhất {min} căn cùng quận, số PN, loại nhà mới so giá được.',
    'mk.p25': 'P25', 'mk.med': 'Trung vị', 'mk.p75': 'P75', 'mk.you': 'Căn này',
    'mk.tn': 'Dựa trên n={n} căn cùng quận, số PN, loại nhà · TrueNest phân tích',
    'k.price': 'Giá / tháng', 'k.district': 'Quận / phường', 'k.bed': 'Phòng ngủ', 'k.bath': 'Phòng tắm', 'k.area': 'Diện tích',
    'k.floor': 'Tầng', 'k.furn': 'Nội thất', 'k.avail': 'Dọn vào từ', 'k.lease': 'Hợp đồng tối thiểu', 'k.dep': 'Tiền cọc',
    'k.pet': 'Thú cưng', 'k.fee': 'Phí quản lý', 'k.elec': 'Điện', 'k.water': 'Nước', 'k.bal': 'Hướng ban công',
    'incl': 'Đã gồm', 'month1': '1 tháng', 'monthN': '{n} tháng',
    'mp.head': 'Khu vực', 'mp.label': 'Khu vực: {w}, {d}. Vị trí chính xác chỉ hiện sau khi chốt lịch xem.',
    'hm.h': 'Tìm căn thuê Đà Nẵng, giá so với khu rõ ràng',
    'hm.p': 'Các căn do môi giới đăng trên TrueNest. Tin trùng được gộp thành một căn, bạn thấy một dòng cho mỗi căn.',
    'hm.cnt': 'căn đang có', 'hm.upd.today': 'Cập nhật hôm nay', 'hm.upd.date': 'Cập nhật {d}',
    'hm.feat': 'Căn mới nhất', 'hm.all': 'Xem tất cả', 'hm.allN': 'Xem tất cả {n} căn',
    'pr.h': 'Giá theo quận', 'pr.sub': 'Trung vị giá thuê mỗi tháng', 'pr.dist': 'Quận', 'pr.lack': 'chưa đủ dữ liệu',
    'pr.src': 'Trung vị của n căn cùng quận, số PN, loại nhà · TrueNest phân tích',
    'pr.rule': 'Ô có dưới {min} căn không hiện giá.', 'pr.stu': 'Studio không chia theo số PN.',
    'pr.none': 'Chưa có bảng giá',
    'ty.apartment': 'Căn hộ', 'ty.house': 'Nhà', 'ty.studio': 'Studio', 'ty.villa': 'Biệt thự',
    'me.h': 'Cách TrueNest tính giá',
    'me.p': 'Mỗi ô là trung vị giá chào của các căn cùng quận, cùng số phòng ngủ và cùng loại nhà. Ô nào có dưới {min} căn thì không hiện giá, vì quá ít thì không đại diện. Một căn thật chỉ được đếm một lần dù nhiều môi giới cùng đăng. Đây là số tham khảo thị trường, không phải định giá cho từng căn.',
    'po.h': 'Vì sao thấy giá thấp nhất',
    'po.p': 'Khi một căn được nhiều môi giới cùng đăng, TrueNest gộp thành một căn và hiện môi giới có giá thấp nhất. Số điện thoại môi giới được giữ kín; bấm "Xin xem" để mở bot đặt lịch xem nhà trên Telegram.',
    'sf.h': 'An toàn khi thuê', 'sf.sum': '5 điều cần nhớ', 'sf.open': 'Mở', 'sf.close': 'Thu gọn',
    'sf.1': 'Không chuyển tiền cọc trước khi đã xem nhà và gặp chủ nhà hoặc người đại diện thật.',
    'sf.2': 'Đọc kỹ hợp đồng: tiền cọc, thời hạn, điều kiện hoàn cọc, điện nước và các phí phải ghi rõ.',
    'sf.3': 'Đi xem trực tiếp, chụp lại hiện trạng và đối chiếu với ảnh đã đăng.',
    'sf.4': 'Cảnh giác dấu hiệu lừa: giá rẻ bất thường, bị giục chuyển tiền gấp, chủ nhà "đang ở nước ngoài".',
    'sf.5': 'Chỉ trả tiền qua kênh truy vết được và lấy biên nhận; chỉ đưa giấy tờ cá nhân khi thật cần.',
    'foot.note': 'Trang công khai, không chỉ mục tìm kiếm.',
    'hm.empty.t': 'Chưa có căn nào để hiện', 'hm.empty.p': 'Kho đang được cập nhật. Vui lòng quay lại sau.', 'hm.empty.b': 'Tải lại'
  };

  /* ko/zh/ru: sample translations (not reviewed), the keys left out fall back to English. */
  S.ko = {
    'title': 'TrueNest 매물', 'sub': '다낭 임대 · {n}개', 'sub.upd.today': '오늘 업데이트',
    'filters': '필터', 'district': '구', 'price': '가격', 'beds': '침실', 'type': '유형', 'sort': '정렬',
    'sort.new': '최신순', 'sort.asc': '낮은 가격순', 'sort.desc': '높은 가격순', 'studio': '스튜디오', 'br': '침실', 'perMonth': '₫/월',
    'ask': '문의', 'loadMore': '더 보기', 'detail': '매물 상세', 'specs': '상세 정보', 'amen': '편의시설', 'hl': '하이라이트',
    'privacy': '중개인 전화번호는 공개되지 않습니다. "문의"를 누르면 Telegram 고객 봇이 열리고 방문 예약을 할 수 있습니다.',
    'cmp.title': '비교', 'cmp.btn': '비교 ({n})', 'cmp.add': '비교에 추가', 'cmp.in': '비교에 추가됨', 'cmp.clear': '해제',
    'k.price': '월세', 'k.district': '구 / 동', 'k.bed': '침실', 'k.bath': '욕실', 'k.area': '면적', 'k.floor': '층', 'k.furn': '가구',
    'k.avail': '입주 가능일', 'k.lease': '최소 계약', 'k.dep': '보증금', 'k.pet': '반려동물', 'k.fee': '관리비', 'k.elec': '전기',
    'k.water': '수도', 'k.bal': '발코니 방향', 'incl': '포함',
    'mk.head': '지역 대비 가격', 'mk.med': '중앙값', 'mk.you': '이 매물',
    'hm.h': '다낭 임대, 지역 대비 가격을 한눈에', 'hm.cnt': '개 매물', 'hm.upd.today': '오늘 업데이트', 'hm.feat': '최신 매물',
    'hm.all': '전체 보기', 'hm.allN': '전체 {n}개 보기', 'pr.h': '지역별 가격', 'pr.sub': '월세 중앙값', 'pr.dist': '구', 'pr.lack': '데이터 부족',
    'ty.apartment': '아파트', 'ty.house': '주택', 'ty.studio': '스튜디오', 'ty.villa': '빌라',
    'me.h': 'TrueNest 가격 산정 방식', 'po.h': '최저가가 보이는 이유', 'sf.h': '임대 시 안전 수칙', 'sf.sum': '5가지 핵심', 'sf.open': '열기', 'sf.close': '접기',
    'foot.note': '공개 페이지이며 검색 색인에서 제외됩니다.', 'language': '언어'
  };
  S.zh = {
    'title': 'TrueNest 房源', 'sub': '岘港租房 · {n} 套', 'sub.upd.today': '今日更新',
    'filters': '筛选', 'district': '区', 'price': '价格', 'beds': '卧室', 'type': '类型', 'sort': '排序',
    'sort.new': '最新', 'sort.asc': '价格从低到高', 'sort.desc': '价格从高到低', 'studio': '开间', 'br': '卧', 'perMonth': '₫/月',
    'ask': '咨询', 'loadMore': '查看更多', 'detail': '房源详情', 'specs': '详细信息', 'amen': '配套设施', 'hl': '亮点',
    'privacy': '经纪人电话不公开。点击“咨询”将打开 Telegram 客户机器人，可预约看房。',
    'cmp.title': '对比', 'cmp.btn': '对比 ({n})', 'cmp.add': '加入对比', 'cmp.in': '已加入对比', 'cmp.clear': '清除',
    'k.price': '月租', 'k.district': '区 / 坊', 'k.bed': '卧室', 'k.bath': '卫生间', 'k.area': '面积', 'k.floor': '楼层', 'k.furn': '家具',
    'k.avail': '可入住日期', 'k.lease': '最短租期', 'k.dep': '押金', 'k.pet': '宠物', 'k.fee': '物业费', 'k.elec': '电费',
    'k.water': '水费', 'k.bal': '阳台朝向', 'incl': '已包含',
    'mk.head': '价格对比区域', 'mk.med': '中位数', 'mk.you': '本房源',
    'hm.h': '岘港租房，价格对比一目了然', 'hm.cnt': '套在租', 'hm.upd.today': '今日更新', 'hm.feat': '最新房源',
    'hm.all': '查看全部', 'hm.allN': '查看全部 {n} 套', 'pr.h': '各区价格', 'pr.sub': '月租中位数', 'pr.dist': '区', 'pr.lack': '数据不足',
    'ty.apartment': '公寓', 'ty.house': '住宅', 'ty.studio': '开间', 'ty.villa': '别墅',
    'me.h': 'TrueNest 如何计算价格', 'po.h': '为什么显示最低价', 'sf.h': '租房安全提示', 'sf.sum': '5 个要点', 'sf.open': '展开', 'sf.close': '收起',
    'foot.note': '公开页面，不被搜索引擎收录。', 'language': '语言'
  };
  S.ru = {
    'title': 'Объекты TrueNest', 'sub': 'Аренда в Дананге · {n}', 'sub.upd.today': 'обновлено сегодня',
    'filters': 'Фильтры', 'district': 'Район', 'price': 'Цена', 'beds': 'Спальни', 'type': 'Тип', 'sort': 'Порядок',
    'sort.new': 'Новые', 'sort.asc': 'Сначала дешевле', 'sort.desc': 'Сначала дороже', 'studio': 'Студия', 'br': 'спал.', 'perMonth': '₫/мес',
    'ask': 'Запрос', 'loadMore': 'Показать ещё', 'detail': 'Объект', 'specs': 'Характеристики', 'amen': 'Удобства', 'hl': 'Особенности',
    'privacy': 'Телефон брокера скрыт. Нажмите «Запрос», чтобы открыть клиентский бот TrueNest в Telegram и записаться на просмотр.',
    'cmp.title': 'Сравнение', 'cmp.btn': 'Сравнить ({n})', 'cmp.add': 'Добавить к сравнению', 'cmp.in': 'Добавлено', 'cmp.clear': 'Сбросить',
    'k.price': 'Цена / мес', 'k.district': 'Район / квартал', 'k.bed': 'Спальни', 'k.bath': 'Ванные', 'k.area': 'Площадь', 'k.floor': 'Этаж',
    'k.furn': 'Мебель', 'k.avail': 'Заезд с', 'k.lease': 'Мин. срок', 'k.dep': 'Залог', 'k.pet': 'Питомцы', 'k.fee': 'Управление',
    'k.elec': 'Электричество', 'k.water': 'Вода', 'k.bal': 'Балкон', 'incl': 'Включено',
    'mk.head': 'Цена к району', 'mk.med': 'Медиана', 'mk.you': 'Этот объект',
    'hm.h': 'Аренда в Дананге: цена в сравнении с районом', 'hm.cnt': 'объектов', 'hm.upd.today': 'Обновлено сегодня', 'hm.feat': 'Новые объекты',
    'hm.all': 'Смотреть все', 'hm.allN': 'Смотреть все ({n})', 'pr.h': 'Цены по районам', 'pr.sub': 'Медиана аренды', 'pr.dist': 'Район', 'pr.lack': 'мало данных',
    'ty.apartment': 'Квартира', 'ty.house': 'Дом', 'ty.studio': 'Студия', 'ty.villa': 'Вилла',
    'me.h': 'Как TrueNest считает цену', 'po.h': 'Почему видна самая низкая цена', 'sf.h': 'Безопасная аренда', 'sf.sum': '5 правил', 'sf.open': 'Открыть', 'sf.close': 'Свернуть',
    'foot.note': 'Публичная страница, не индексируется поисковиками.', 'language': 'Язык'
  };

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
