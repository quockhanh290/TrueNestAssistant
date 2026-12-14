"""Tenant-facing copy and pure formatting rules for the public share page."""
import os as _lo, sys as _ls  # repo root on sys.path when run as a script
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))

from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from listings.post_template import _ru_count_form

LANGS = ("vi", "en", "ko", "zh", "ru")
NATIVE = {
    "vi": "Tiếng Việt", "en": "English", "ko": "한국어",
    "zh": "中文", "ru": "Русский",
}
_CLIENT_WORD = "{}{}".format("b", "ạn")

TEXT = {
    "vi": {
        "top": "Kết nối môi giới và người thuê tại Đà Nẵng", "default_title": "Gợi ý nhà cho thuê",
        "compare": "So sánh nhanh", "compare_hint": "Vuốt ngang để xem hết các căn",
        "list": "Danh sách", "tap_detail": "Chạm một căn để xem chi tiết",
        "compare_n": "So sánh {n} căn", "selected": "{n} căn chọn riêng cho " + _CLIENT_WORD,
        "unit_month": "/ tháng", "contact_price": "Liên hệ để biết giá",
        "available": "Còn trống", "uncertain": "Chưa xác nhận", "description": "Mô tả",
        "more": "Xem thêm", "less": "Thu gọn", "book": "Đặt lịch xem", "report": "Báo tin sai",
        "name": "Họ tên của " + _CLIENT_WORD + " *", "phone": "Số điện thoại *", "date": "Ngày muốn xem",
        "phone_note": "Số điện thoại được ghi nhận và chỉ hiển thị cho môi giới sau khi họ xác nhận giờ xem (hoặc hiển thị ngay nếu " + _CLIENT_WORD + " đã là khách của môi giới đó).",
        "note": "Ghi chú thêm (khung giờ, yêu cầu...)", "send": "Gửi yêu cầu →",
        "report_title": "Tin này có vấn đề gì?", "rented": "Đã cho thuê rồi", "price_wrong": "Giá không đúng",
        "photo_wrong": "Ảnh không đúng thực tế", "address_wrong": "Địa chỉ sai",
        "amenity_wrong": "Tiện ích không đúng thực tế", "send_report": "Gửi báo cáo", "cancel": "Hủy",
        "sent": "✅ Đã gửi! Môi giới sẽ xác nhận giờ xem.", "sending": "Đang gửi...",
        "bad_phone": "Số điện thoại chưa đúng.", "network": "⚠️ Lỗi mạng, thử lại sau.",
        "send_failed": "⚠️ Gửi thất bại, thử lại sau.", "report_thanks": "✅ Cảm ơn! Chúng tôi sẽ kiểm tra lại tin này.",
        "report_failed": "⚠️ Gửi thất bại.", "choose_reason": "Vui lòng chọn lý do.",
        "foot": "Kết nối môi giới và người thuê tại Đà Nẵng", "broker": "Môi giới phụ trách",
        "broker_you": "Môi giới của " + _CLIENT_WORD,
        "contact": "Liên hệ qua TrueNest", "call": "Gọi ngay", "back": "‹ Danh sách",
        "listing": "Căn {n}", "area": "Khu vực", "building": "Toà nhà", "type": "Loại hình",
        "dist_floor": "Tầng", "dist_direction": "Hướng", "dist_view": "View", "dist_furnishing": "Nội thất", "dist_id": "Mã căn",
        "direction": "Hướng ban công", "direction_compare": "Hướng", "view": "View", "conditions": "Điều kiện thuê",
        "location": "Vị trí", "move_in": "Ngày vào ở", "deposit": "Tiền cọc", "min_lease": "Thuê tối thiểu",
        "pets": "Thú cưng", "monthly": "Chi phí hằng tháng", "electricity": "Điện", "water": "Nước",
        "management": "Phí quản lý", "bedrooms": "Phòng ngủ", "bathrooms": "Phòng tắm", "size": "Diện tích",
        "floor": "Tầng", "floors": "Số tầng", "furnishing": "Nội thất", "amenities": "Tiện ích",
        "highlights": "Điểm nổi bật", "property": "Căn hộ", "image": "Ảnh {i} của {title}",
        "booking_ok": "Yêu cầu đã được gửi.", "booking_bad": "Vui lòng kiểm tra lại thông tin.",
        "err_rate": "Thao tác quá nhanh, vui lòng thử lại sau ít phút.", "err_token": "Trang này đã hết hạn.",
        "err_past": "Ngày hẹn đã qua rồi ạ. Chọn ngày khác giúp em nhé.",
        "err_booking": "Chưa đặt được lịch, vui lòng liên hệ trực tiếp môi giới giúp em nhé.",
        "err_report": "Lý do không hợp lệ.", "err_listing": "Tin không hợp lệ.",
        "err_input": "Vui lòng nhập họ tên và số điện thoại đúng.",
        "js_bad_phone": "Số điện thoại chưa đúng.", "js_sending": "Đang gửi...",
        "js_sent": "✅ Đã gửi! Môi giới sẽ xác nhận giờ xem.", "js_network": "⚠️ Lỗi mạng, thử lại sau.",
        "js_failed": "⚠️ Gửi thất bại, thử lại sau.", "js_choose": "Vui lòng chọn lý do.",
        "js_thanks": "✅ Cảm ơn! Chúng tôi sẽ kiểm tra lại tin này.", "js_report_failed": "⚠️ Gửi thất bại.",
    },
    "en": {
        "top":"Connecting agents and renters in Da Nang","default_title":"Rental suggestions","compare":"Quick comparison","compare_hint":"Swipe sideways to see every home","list":"Listings","tap_detail":"Tap a home to see details","compare_n":"Compare {n} homes","selected":"{n} homes selected for you","unit_month":"/ month","contact_price":"Contact for price","available":"Available","uncertain":"Unconfirmed","description":"Description","more":"Show more","less":"Show less","book":"Book a viewing","report":"Report listing","name":"Your name *","phone":"Phone number *","date":"Preferred viewing date", "phone_note": "Your phone number is saved and shown to the agent only after they confirm a viewing time (or right away if you are already that agent's client).","note":"Additional note (time, requests...)","send":"Send request →","report_title":"What is wrong with this listing?","rented":"Already rented","price_wrong":"Wrong price","photo_wrong":"Photos are inaccurate","address_wrong":"Wrong address","amenity_wrong":"Amenities are inaccurate","send_report":"Send report","cancel":"Cancel","sent":"✅ Sent! The agent will confirm a viewing time.","sending":"Sending...","bad_phone":"Please check the phone number.","network":"⚠️ Network error. Try again later.","send_failed":"⚠️ Sending failed. Try again later.","report_thanks":"✅ Thank you! We will review this listing.","report_failed":"⚠️ Sending failed.","choose_reason":"Please choose a reason.","foot":"Connecting agents and renters in Da Nang","broker":"Your agent","contact":"Contact via TrueNest","call":"Call now","back":"‹ Listings","listing":"Home {n}","area":"Area","building":"Building","type":"Property type","direction":"Balcony direction","view":"View","conditions":"Rental terms","location":"Location","move_in":"Move-in","deposit":"Deposit","min_lease":"Minimum lease","pets":"Pets","monthly":"Monthly costs","electricity":"Electricity","water":"Water","management":"Management fee","bedrooms":"Bedrooms","bathrooms":"Bathrooms","size":"Area","floor":"Floor","floors":"Floors","furnishing":"Furnishing","amenities":"Amenities","highlights":"Highlights","property":"Apartment","image":"Photo {i} of {title}","booking_ok":"Request sent.","booking_bad":"Please check the details.","err_rate":"Too many requests. Please try again later.","err_token":"This page has expired.","err_past":"That date has passed. Please choose another date.","err_booking":"We could not book that time. Please contact the agent directly.","err_report":"Invalid reason.","err_listing":"Invalid listing.","err_input":"Please enter a valid name and phone number.","js_bad_phone":"Please check the phone number.","js_sending":"Sending...","js_sent":"✅ Sent! The agent will confirm a viewing time.","js_network":"⚠️ Network error. Try again later.","js_failed":"⚠️ Sending failed. Try again later.","js_choose":"Please choose a reason.","js_thanks":"✅ Thank you! We will review this listing.","js_report_failed":"⚠️ Sending failed.",
        "dist_floor":"Floor", "dist_direction":"Direction", "dist_view":"View", "dist_furnishing":"Furnishing", "dist_id":"Listing ID",
    },
}

TEXT["ko"] = {
    **TEXT["en"], "phone_note": "전화번호는 저장되며, 중개인이 방문 시간을 확정한 후에만 중개인에게 표시됩니다 (이미 해당 중개인의 고객인 경우에는 바로 표시됩니다).", "top":"믿을 수 있는 다낭 임대", "default_title":"추천 임대 주택", "compare":"빠른 비교", "compare_hint":"옆으로 밀어 모든 집 보기", "list":"매물", "tap_detail":"집을 눌러 자세히 보기", "compare_n":"집 {n}개 비교", "selected":"회원님을 위해 선택한 집 {n}개", "unit_month":"/월", "contact_price":"가격 문의", "available":"공실", "uncertain":"확인되지 않음", "description":"설명", "more":"더 보기", "less":"접기", "book":"방문 예약", "report":"매물 신고", "name":"이름 *", "phone":"전화번호 *", "date":"희망 방문일", "note":"추가 메모 (시간, 요청 사항...)", "send":"요청 보내기 →", "report_title":"이 매물의 문제는 무엇인가요?", "rented":"이미 임대됨", "price_wrong":"가격이 다름", "photo_wrong":"사진이 실제와 다름", "address_wrong":"주소가 다름", "amenity_wrong":"편의시설이 실제와 다름", "send_report":"신고 보내기", "cancel":"취소", "sent":"✅ 전송했습니다! 에이전트가 곧 연락드립니다.", "sending":"전송 중...", "bad_phone":"전화번호를 확인해 주세요.", "network":"⚠️ 네트워크 오류입니다. 다시 시도해 주세요.", "send_failed":"⚠️ 전송하지 못했습니다. 다시 시도해 주세요.", "report_thanks":"✅ 감사합니다! 매물을 확인하겠습니다.", "report_failed":"⚠️ 전송하지 못했습니다.", "choose_reason":"이유를 선택해 주세요.", "foot":"다낭의 믿을 수 있는 임대 플랫폼", "broker":"담당 에이전트", "contact":"TrueNest로 문의", "call":"지금 전화", "back":"‹ 매물", "listing":"집 {n}", "area":"지역", "building":"건물", "type":"주택 유형", "direction":"발코니 방향", "view":"전망", "conditions":"임대 조건", "location":"위치", "move_in":"입주 가능일", "deposit":"보증금", "min_lease":"최소 임대 기간", "pets":"반려동물", "monthly":"월 비용", "electricity":"전기", "water":"수도", "management":"관리비", "bedrooms":"침실", "bathrooms":"욕실", "size":"면적", "floor":"층", "floors":"총 층수", "furnishing":"가구", "amenities":"편의시설", "highlights":"주요 특징", "property":"아파트", "image":"{title} 사진 {i}", "booking_ok":"요청을 보냈습니다.", "booking_bad":"정보를 확인해 주세요.", "err_rate":"요청이 너무 많습니다. 잠시 후 다시 시도해 주세요.", "err_token":"이 페이지는 만료되었습니다.", "err_past":"지난 날짜입니다. 다른 날짜를 선택해 주세요.", "err_booking":"예약할 수 없습니다. 에이전트에게 직접 문의해 주세요.", "err_report":"잘못된 이유입니다.", "err_listing":"잘못된 매물입니다.", "err_input":"이름과 전화번호를 올바르게 입력해 주세요.", "js_bad_phone":"전화번호를 확인해 주세요.", "js_sending":"전송 중...", "js_sent":"✅ 전송했습니다! 에이전트가 곧 연락드립니다.", "js_network":"⚠️ 네트워크 오류입니다. 다시 시도해 주세요.", "js_failed":"⚠️ 전송하지 못했습니다. 다시 시도해 주세요.", "js_choose":"이유를 선택해 주세요.", "js_thanks":"✅ 감사합니다! 매물을 확인하겠습니다.", "js_report_failed":"⚠️ 전송하지 못했습니다.",
}
TEXT["zh"] = {
    "top":"值得信赖的岘港租房", "default_title":"租房推荐", "compare":"快速比较", "compare_hint":"横向滑动查看所有房源",
    "list":"房源列表", "tap_detail":"点击房源查看详情", "compare_n":"比较 {n} 套房源", "selected":"为{client_pronoun}精选的 {n} 套房源",
    "unit_month":"/ 月", "contact_price":"价格面议", "available":"有空房", "uncertain":"待确认", "description":"描述",
    "more":"查看更多", "less":"收起", "book":"预约看房", "report":"举报房源", "name":"您的姓名 *", "phone":"电话号码 *",
    "date":"期望看房日期", "phone_note": "您的电话号码会被记录，经纪人确认看房时间后才能看到（如果您已经是该经纪人的客户，则会立即显示）。", "note":"补充备注（时间、要求……）", "send":"发送请求 →", "report_title":"这套房源有什么问题？",
    "rented":"已出租", "price_wrong":"价格不对", "photo_wrong":"照片与实际不符", "address_wrong":"地址不对",
    "amenity_wrong":"设施与实际不符", "send_report":"提交举报", "cancel":"取消", "sent":"✅ 已发送！经纪人会尽快联系您。",
    "sending":"发送中……", "bad_phone":"请检查电话号码。", "network":"⚠️ 网络错误，请稍后重试。",
    "send_failed":"⚠️ 发送失败，请稍后重试。", "report_thanks":"✅ 谢谢！我们会核查这套房源。", "report_failed":"⚠️ 发送失败。",
    "choose_reason":"请选择原因。", "foot":"值得信赖的岘港租房平台", "broker":"您的经纪人", "contact":"通过 TrueNest 联系",
    "call":"立即致电", "back":"‹ 房源列表", "listing":"房源 {n}", "area":"区域", "building":"大楼", "type":"房屋类型",
    "direction":"阳台朝向", "view":"景观", "conditions":"租赁条件", "location":"位置", "move_in":"可入住日期", "deposit":"押金",
    "min_lease":"最短租期", "pets":"宠物", "monthly":"每月费用", "electricity":"电费", "water":"水费", "management":"管理费",
    "bedrooms":"卧室", "bathrooms":"卫生间", "size":"面积", "floor":"楼层", "floors":"总楼层", "furnishing":"家具",
    "amenities":"设施", "highlights":"亮点", "property":"公寓", "image":"{title} 的照片 {i}", "booking_ok":"请求已发送。",
    "booking_bad":"请检查信息。", "err_rate":"请求过于频繁，请稍后重试。", "err_token":"此页面已过期。",
    "err_past":"预约日期已过，请选择其他日期。", "err_booking":"无法预约该时间，请直接联系经纪人。", "err_report":"原因无效。",
    "err_listing":"房源无效。", "err_input":"请输入正确的姓名和电话号码。", "js_bad_phone":"请检查电话号码。", "js_sending":"发送中……",
    "js_sent":"✅ 已发送！经纪人会尽快联系您。", "js_network":"⚠️ 网络错误，请稍后重试。", "js_failed":"⚠️ 发送失败，请稍后重试。",
    "js_choose":"请选择原因。", "js_thanks":"✅ 谢谢！我们会核查这套房源。", "js_report_failed":"⚠️ 发送失败。",
}
TEXT["ru"] = {
    "top":"Надёжная аренда в Дананге", "default_title":"Подборка жилья", "compare":"Быстрое сравнение", "compare_hint":"Листайте вбок, чтобы увидеть все варианты",
    "list":"Объявления", "tap_detail":"Нажмите на жильё, чтобы увидеть подробности", "compare_n":"Сравнить {n} объекта", "selected":"Для {client_pronoun} выбрано объектов: {n}",
    "unit_month":"/ месяц", "contact_price":"Цена по запросу", "available":"Свободно", "uncertain":"Не подтверждено", "description":"Описание",
    "more":"Показать ещё", "less":"Свернуть", "book":"Записаться на просмотр", "report":"Пожаловаться на объявление", "name":"Ваше имя *", "phone":"Номер телефона *",
    "date":"Желаемая дата просмотра", "phone_note": "Номер телефона сохраняется и станет виден агенту только после того, как он подтвердит время просмотра (или сразу, если вы уже клиент этого агента).", "note":"Дополнительная заметка (время, пожелания...) ", "send":"Отправить запрос →", "report_title":"Что не так с этим объявлением?",
    "rented":"Уже сдано", "price_wrong":"Неверная цена", "photo_wrong":"Фото не соответствуют действительности", "address_wrong":"Неверный адрес",
    "amenity_wrong":"Удобства не соответствуют действительности", "send_report":"Отправить жалобу", "cancel":"Отмена", "sent":"✅ Отправлено! Агент скоро свяжется с вами.",
    "sending":"Отправка...", "bad_phone":"Проверьте номер телефона.", "network":"⚠️ Ошибка сети. Попробуйте позже.", "send_failed":"⚠️ Не удалось отправить. Попробуйте позже.",
    "report_thanks":"✅ Спасибо! Мы проверим это объявление.", "report_failed":"⚠️ Не удалось отправить.", "choose_reason":"Выберите причину.", "foot":"Надёжная платформа аренды в Дананге",
    "broker":"Ваш агент", "contact":"Связаться через TrueNest", "call":"Позвонить", "back":"‹ Объявления", "listing":"Жильё {n}", "area":"Район", "building":"Здание", "type":"Тип жилья",
    "direction":"Направление балкона", "view":"Вид", "conditions":"Условия аренды", "location":"Расположение", "move_in":"Дата заселения", "deposit":"Залог", "min_lease":"Минимальный срок аренды",
    "pets":"Домашние животные", "monthly":"Ежемесячные расходы", "electricity":"Электричество", "water":"Вода", "management":"Плата за управление", "bedrooms":"Спальни", "bathrooms":"Ванные комнаты",
    "size":"Площадь", "floor":"Этаж", "floors":"Этажей", "furnishing":"Мебель", "amenities":"Удобства", "highlights":"Особенности", "property":"Квартира", "image":"Фото {i}: {title}",
    "booking_ok":"Запрос отправлен.", "booking_bad":"Проверьте данные.", "err_rate":"Слишком много запросов. Попробуйте позже.", "err_token":"Срок действия страницы истёк.", "err_past":"Эта дата уже прошла. Выберите другую.",
    "err_booking":"Не удалось забронировать время. Свяжитесь с агентом напрямую.", "err_report":"Неверная причина.", "err_listing":"Неверное объявление.", "err_input":"Введите правильные имя и номер телефона.",
    "js_bad_phone":"Проверьте номер телефона.", "js_sending":"Отправка...", "js_sent":"✅ Отправлено! Агент скоро свяжется с вами.", "js_network":"⚠️ Ошибка сети. Попробуйте позже.",
    "js_failed":"⚠️ Не удалось отправить. Попробуйте позже.", "js_choose":"Выберите причину.", "js_thanks":"✅ Спасибо! Мы проверим это объявление.", "js_report_failed":"⚠️ Не удалось отправить.",
}

for _lang, _broker_you in {
    "en": "Your agent", "ko": "담당 에이전트", "zh": "您的经纪人", "ru": "Ваш агент",
}.items():
    TEXT[_lang]["broker_you"] = _broker_you

for _lang, _best_legend in {
    "vi": "Giá thấp nhất và diện tích lớn nhất trong các căn còn trống",
    "en": "Lowest price and largest area among available homes",
    "ko": "공실 중 최저가와 최대 면적",
    "zh": "空房中的最低价格和最大面积",
    "ru": "Лучшая цена и площадь среди свободных вариантов",
}.items():
    TEXT[_lang]["best_legend"] = _best_legend

for _lang, _direction in {
    "vi": "Hướng", "en": "Direction", "ko": "방향", "zh": "朝向", "ru": "Направление",
}.items():
    TEXT[_lang]["direction_compare"] = _direction

for _lang, _open_maps in {
    "vi": "Mở Google Maps", "en": "Open in Google Maps",
    "ko": "Google 지도에서 열기", "zh": "在 Google 地图中打开",
    "ru": "Открыть в Google Maps",
}.items():
    TEXT[_lang]["open_maps"] = _open_maps

for _lang, _labels in {
    "ko": ("층", "방향", "전망", "가구", "매물 ID"),
    "zh": ("楼层", "朝向", "景观", "家具", "房源 ID"),
    "ru": ("Этаж", "Направление", "Вид", "Мебель", "ID объекта"),
}.items():
    for _key, _value in zip(("dist_floor", "dist_direction", "dist_view", "dist_furnishing", "dist_id"), _labels):
        TEXT[_lang][_key] = _value

_EXTRA = {
    "listing_prefix": ("Căn", "Home"), "listing_for": ("Căn cho", "Homes for"),
    "bedroom_unit": ("phòng ngủ", "bedrooms"), "bedroom_short": ("PN", "BR"),
    "month_word": ("tháng", "month"), "million": ("triệu", "M"),
    "photo_word": ("ảnh", "photos"), "compare_data": ("Chưa đủ dữ liệu thị trường để so sánh", "Not enough market data to compare"),
    "from_word": ("Từ", "From"), "furnished_full": ("Đầy đủ", "Fully furnished"),
    "pets_allowed": ("Cho nuôi", "Pets allowed"), "city": ("Đà Nẵng", "Da Nang"),
    "rent": ("Giá thuê", "Rent"), "home_rental": ("Căn hộ cho thuê", "Apartment for rent"),
    "send_failed_plain": ("Gửi thất bại, thử lại sau.", "Sending failed. Try again later."),
    "report_failed_plain": ("Gửi thất bại.", "Sending failed."),
}
for _key, (_vi, _en) in _EXTRA.items():
    TEXT["vi"][_key] = _vi
    TEXT["en"][_key] = _en
    for _lang in ("ko", "zh", "ru"):
        TEXT[_lang].setdefault(_key, _en)

# Copy used by the share renderer outside its main block.  Keep these values
# here so every tenant-facing fragment has one language-keyed source.
_EXTRA_FOREIGN = {
    "ko": {
        "listing_prefix": "집", "listing_for": "고객을 위한 집", "bedroom_unit": "침실",
        "bedroom_short": "침실", "month_word": "개월", "million": "만",
        "photo_word": "사진", "compare_data": "시장 비교 데이터가 충분하지 않습니다",
        "from_word": "시작일", "furnished_full": "가구 완비", "pets_allowed": "반려동물 허용",
        "city": "다낭", "rent": "임대료", "home_rental": "임대 아파트",
        "send_failed_plain": "전송하지 못했습니다. 다시 시도해 주세요.",
        "report_failed_plain": "전송하지 못했습니다.",
    },
    "zh": {
        "listing_prefix": "房源", "listing_for": "为客户推荐的房源", "bedroom_unit": "间卧室",
        "bedroom_short": "卧室", "month_word": "个月", "million": "万",
        "photo_word": "张照片", "compare_data": "市场比较数据不足",
        "from_word": "起始", "furnished_full": "家具齐全", "pets_allowed": "允许宠物",
        "city": "岘港", "rent": "租金", "home_rental": "公寓出租",
        "send_failed_plain": "发送失败，请稍后重试。", "report_failed_plain": "发送失败。",
    },
    "ru": {
        "listing_prefix": "Жильё", "listing_for": "Жильё для клиента", "bedroom_unit": "спальни",
        "bedroom_short": "сп.", "month_word": "месяц", "million": "млн",
        "photo_word": "фото", "compare_data": "Недостаточно данных рынка для сравнения",
        "from_word": "С", "furnished_full": "Полностью меблировано",
        "pets_allowed": "Можно с животными", "city": "Дананг", "rent": "Арендная плата",
        "home_rental": "Квартира в аренду",
        "send_failed_plain": "Не удалось отправить. Попробуйте позже.",
        "report_failed_plain": "Не удалось отправить.",
    },
}
for _lang, _values in _EXTRA_FOREIGN.items():
    TEXT[_lang].update(_values)

_SLANG_TEXT = {
    "vi": {
        "state_electricity": "Giá nhà nước", "currency_sign": "đ",
        "market_very_good": "Rất tốt", "market_good": "Tốt", "market_fair": "Hợp lý",
        "market_high": "Cao", "market_very_high": "Rất cao",
        "market_lower": "thấp hơn {pct}% so với trung vị căn cùng quận, số PN, loại nhà",
        "market_higher": "cao hơn {pct}% so với trung vị căn cùng quận, số PN, loại nhà",
        "market_equal": "ngang trung vị căn cùng quận, số PN, loại nhà",
        "market_price": "Giá {label}",
        "market_based_on": "Trung vị của {n} căn cùng quận, số PN, loại nhà · TrueNest phân tích",
        "market_insufficient": "Chưa đủ dữ liệu thị trường", "language_aria": "Ngôn ngữ",
        "uncertain_warning": "⚠️ Chưa xác nhận còn trống.",
        "fresh_today": "Xác nhận hôm nay", "fresh_yday": "Xác nhận hôm qua",
        "fresh_days": "Xác nhận {n} ngày trước", "fresh_last": "Xác nhận lần cuối {n} ngày trước",
        "fresh_stale": "⚠️ Xác nhận lần cuối {n} ngày trước. Hỏi môi giới trước khi đi xem.",
        "homes_for": "Căn cho {name}", "broker_default": "Môi giới TrueNest",
    },
    "en": {
        "state_electricity": "Government rate", "currency_sign": "₫",
        "market_very_good": "Excellent", "market_good": "Good", "market_fair": "Fair",
        "market_high": "High", "market_very_high": "Very high",
        "market_lower": "{pct}% below the median of homes in the same district, bedrooms and type",
        "market_higher": "{pct}% above the median of homes in the same district, bedrooms and type",
        "market_equal": "in line with the median of homes in the same district, bedrooms and type",
        "market_price": "{label} price",
        "market_based_on": "Median of {n} homes of the same district, bedrooms and type · Analyzed by TrueNest",
        "market_insufficient": "Not enough market data", "language_aria": "Language",
        "uncertain_warning": "⚠️ Availability has not been confirmed.",
        "fresh_today": "Confirmed today", "fresh_yday": "Confirmed yesterday",
        "fresh_days": "Confirmed {n} days ago", "fresh_last": "Last confirmed {n} days ago",
        "fresh_stale": "⚠️ Last confirmed {n} days ago. Check with the agent before visiting.",
        "homes_for": "Homes for {name}", "broker_default": "TrueNest agent",
    },
    "ko": {
        "state_electricity": "정부 고시 요금", "currency_sign": "₫",
        "market_very_good": "매우 좋음", "market_good": "좋음", "market_fair": "적정",
        "market_high": "높음", "market_very_high": "매우 높음",
        "market_lower": "같은 구·침실 수·유형 매물 중앙값보다 {pct}% 낮음", "market_higher": "같은 구·침실 수·유형 매물 중앙값보다 {pct}% 높음",
        "market_equal": "같은 구·침실 수·유형 매물 중앙값 수준", "market_based_on": "같은 구·침실 수·유형 매물 {n}개의 중앙값 · TrueNest 분석",
        "market_price": "가격 {label}",
        "market_insufficient": "시장 데이터가 충분하지 않습니다", "language_aria": "언어",
        "uncertain_warning": "⚠️ 공실 여부가 확인되지 않았습니다.", "homes_for": "{name}님을 위한 집",
        "fresh_today": "오늘 확인됨", "fresh_yday": "어제 확인됨",
        "fresh_days": "{n}일 전 확인됨", "fresh_last": "마지막 확인 {n}일 전",
        "fresh_stale": "⚠️ 마지막 확인 {n}일 전. 방문 전에 중개인에게 확인하세요.",
        "broker_default": "TrueNest 중개인",
    },
    "zh": {
        "state_electricity": "政府定价", "currency_sign": "₫",
        "market_very_good": "非常划算", "market_good": "划算", "market_fair": "合理",
        "market_high": "偏高", "market_very_high": "很高",
        "market_lower": "比同区同卧室数同类型房源的中位价低 {pct}%", "market_higher": "比同区同卧室数同类型房源的中位价高 {pct}%",
        "market_equal": "与同区同卧室数同类型房源的中位价相当", "market_based_on": "同区同卧室数同类型 {n} 套房源的中位价 · TrueNest 分析",
        "market_price": "价格{label}",
        "market_insufficient": "市场数据不足", "language_aria": "语言",
        "uncertain_warning": "⚠️ 尚未确认是否有空房。", "homes_for": "为{name}推荐的房源",
        "fresh_today": "今天已确认", "fresh_yday": "昨天已确认",
        "fresh_days": "{n}天前已确认", "fresh_last": "最后确认于{n}天前",
        "fresh_stale": "⚠️ 最后确认于{n}天前。看房前请先向经纪人确认。",
        "broker_default": "TrueNest 经纪人",
    },
    "ru": {
        "state_electricity": "Государственный тариф", "currency_sign": "₫",
        "market_very_good": "Очень выгодно", "market_good": "Выгодно", "market_fair": "Разумно",
        "market_high": "Высоко", "market_very_high": "Очень высоко",
        "market_lower": "на {pct}% ниже медианы объектов того же района, числа спален и типа",
        "market_higher": "на {pct}% выше медианы объектов того же района, числа спален и типа",
        "market_equal": "на уровне медианы объектов того же района, числа спален и типа",
        "market_price": "Цена: {label}",
        "market_based_on": "Медиана {n} {noun} того же района, числа спален и типа · Анализ TrueNest",
        "market_insufficient": "Недостаточно рыночных данных", "language_aria": "Язык",
        "uncertain_warning": "⚠️ Наличие свободного жилья не подтверждено.",
        "fresh_today": "Подтверждено сегодня", "fresh_yday": "Подтверждено вчера",
        "fresh_days": "Подтверждено {n} дн. назад", "fresh_last": "Последнее подтверждение {n} дн. назад",
        "fresh_stale": "⚠️ Последнее подтверждение {n} дн. назад. Уточните у агента перед просмотром.",
        "homes_for": "Жильё для {name}", "broker_default": "Агент TrueNest",
    },
}
for _lang, _values in _SLANG_TEXT.items():
    TEXT[_lang].update(_values)

for _lang, _word in {
    "vi": "tháng", "en": "month", "ko": "월", "zh": "个月", "ru": "месяц",
}.items():
    TEXT[_lang]["fee_month_word"] = _word

# SENTALL 08/12: heading of the "homes the agent sent this client before" section of a client's /s/ page.
for _lang, _sentence in {
    "vi": "Căn đã gửi trước đó",
    "en": "Homes sent earlier",
    "ru": "Ранее отправленные объекты",
    "zh": "之前发送的房源",
    "ko": "이전에 보낸 매물",
}.items():
    TEXT[_lang]["earlier_sent"] = _sentence

# Chinese and Russian sentences do not interpolate Vietnamese renter pronouns.
TEXT["zh"]["selected"] = "精选的 {n} 套房源"
TEXT["ru"]["selected"] = "Выбрано объектов: {n}"

# Public-share decisions use the same language table as the existing page.
_SHARE_STATUS = {
    "vi": ("Đã cho thuê", "Môi giới có thể giới thiệu căn khác phù hợp cho " + _CLIENT_WORD + "."),
    "en": ("Already rented", "Contact the agent for another suitable home."),
    "ko": ("이미 임대됨", "다른 알맞은 집을 에이전트에게 문의해 주세요."),
    "zh": ("已出租", "请联系经纪人了解其他合适的房源。"),
    "ru": ("Уже сдано", "Свяжитесь с агентом, чтобы узнать о других вариантах."),
}
for _lang, (_status, _contact) in _SHARE_STATUS.items():
    TEXT[_lang]["rented_status"] = _status
    TEXT[_lang]["rented_contact"] = _contact
    TEXT[_lang]["rented_note"] = _status + " — " + _contact

_AVAILABILITY_TEXT = {
    "vi": ("Trống ngay", "Từ {date}", "Không còn trống", "Chưa rõ ngày trống"),
    "en": ("Available now", "Available from {date}", "Unavailable", "Availability unknown"),
    "ko": ("즉시 입주 가능", "{date}부터 입주 가능", "입주 불가", "입주 가능일 미정"),
    "zh": ("即刻入住", "{date}起可入住", "暂无空房", "入住日期待确认"),
    "ru": ("Свободно сейчас", "Свободно с {date}", "Недоступно", "Дата заселения неизвестна"),
}
for _lang, (_now, _dated, _unavailable, _unknown) in _AVAILABILITY_TEXT.items():
    TEXT[_lang]["availability_now"] = _now
    TEXT[_lang]["availability_dated"] = _dated
    TEXT[_lang]["availability_unavailable"] = _unavailable
    TEXT[_lang]["availability_unknown"] = _unknown

_VALIDATION_TEXT = {
    "vi": ("Vui lòng nhập họ tên.", "Vui lòng nhập số điện thoại đúng.", "Ngày hẹn không hợp lệ. Chọn ngày khác giúp em nhé."),
    "en": ("Please enter your name.", "Please enter a valid phone number.", "Please choose a valid viewing date."),
    "ko": ("이름을 입력해 주세요.", "올바른 전화번호를 입력해 주세요.", "올바른 방문 날짜를 선택해 주세요."),
    "zh": ("请输入姓名。", "请输入正确的电话号码。", "请选择有效的看房日期。"),
    "ru": ("Введите имя.", "Введите правильный номер телефона.", "Выберите правильную дату просмотра."),
}
for _lang, (_name, _phone, _date) in _VALIDATION_TEXT.items():
    TEXT[_lang]["err_name"] = _name
    TEXT[_lang]["err_phone"] = _phone
    TEXT[_lang]["err_date"] = _date

# UX-FIX Q1-B (spec 8.2 rule 7b): a foreign number typed without its country code gets its own sentence.
# English is the master text; ko/zh/ru back-translate to it.
_COUNTRY_CODE_TEXT = {
    "vi": "Số nước ngoài vui lòng thêm mã nước, ví dụ +82 10… hoặc +1 415…",
    "en": "Foreign number? Please add the country code, e.g. +82 10… or +1 415…",
    "ko": "해외 번호는 국가 번호를 붙여 주세요. 예: +82 10… 또는 +1 415…",
    "zh": "外国号码请加上国家代码，例如 +82 10… 或 +1 415…",
    "ru": "Иностранный номер? Добавьте код страны, например +82 10… или +1 415…",
}
for _lang, _text in _COUNTRY_CODE_TEXT.items():
    TEXT[_lang]["err_phone_country"] = _text

# RENTERUI1 (B look, bands, states). Keys start with "r_": the fixed-string translator skips them because
# they are already written per language (R13: public client text only from this table).
_R_TEXT = {
    "r_pick_time": ("Chọn giờ xem", "Pick a time", "방문 시간 선택", "选择看房时间", "Выберите время просмотра"),
    "r_vn_time": ("Giờ Việt Nam", "Vietnam time", "베트남 시간", "越南时间", "Время Вьетнама"),
    "r_band_morning": ("Sáng", "Morning", "오전", "上午", "Утро"),
    "r_band_afternoon": ("Chiều", "Afternoon", "오후", "下午", "День"),
    "r_band_evening": ("Tối", "Evening", "저녁", "晚上", "Вечер"),
    "r_band_from": ("từ {hour}", "from {hour}", "{hour}부터", "{hour}起", "с {hour}"),
    "r_band_hint": ("Môi giới sẽ chốt giờ cụ thể trong buổi bạn chọn.",
                    "The agent will confirm the exact time within the part of day you choose.",
                    "중개인이 선택하신 시간대 안에서 정확한 시간을 확정합니다.",
                    "经纪人会在您选择的时段内确认具体时间。",
                    "Агент подтвердит точное время в выбранной части дня."),
    "r_your_details": ("Thông tin của bạn", "Your details", "내 정보", "您的信息", "Ваши данные"),
    "r_sent_title": ("Đã gửi yêu cầu", "Request sent", "요청을 보냈습니다", "请求已发送", "Запрос отправлен"),
    "r_sent_body": ("Môi giới sẽ liên hệ để chốt giờ cụ thể. Chưa có lịch nào được giữ cho tới lúc đó.",
                    "The agent will contact you to confirm the exact time. Nothing is booked until then.",
                    "중개인이 연락하여 정확한 시간을 확정합니다. 그때까지 예약은 확정되지 않습니다.",
                    "经纪人会联系您确认具体时间，在此之前不会保留任何预约。",
                    "Агент свяжется с вами, чтобы подтвердить время. До тех пор ничего не забронировано."),
    "r_net_title": ("Chưa gửi được", "Not sent", "전송하지 못했습니다", "未能发送", "Не отправлено"),
    "r_net_body": ("Kiểm tra kết nối rồi thử lại. Thông tin của bạn vẫn còn.",
                   "Check your connection and try again. Your details are kept.",
                   "연결을 확인하고 다시 시도해 주세요. 입력한 정보는 그대로 남아 있습니다.",
                   "请检查网络后重试，您填写的信息仍然保留。",
                   "Проверьте соединение и повторите. Ваши данные сохранены."),
    "r_retry": ("Thử lại", "Try again", "다시 시도", "重试", "Повторить"),
    "r_broker_picked": ("chọn những căn này cho bạn", "picked these homes for you", "회원님을 위해 이 집들을 골랐습니다",
                        "为您挑选了这些房源", "подобрал эти варианты для вас"),
    "r_report_sub": ("Báo cho chúng tôi, sẽ kiểm tra lại", "Tell us and we will check it",
                     "알려 주시면 확인하겠습니다", "告诉我们，我们会核实", "Сообщите нам, мы проверим"),
    "r_report_pick": ("Chọn một lý do", "Choose one reason", "이유를 하나 선택하세요", "请选择一个原因", "Выберите одну причину"),
    "r_state_exp_title": ("Liên kết không còn hiệu lực", "This link is no longer valid", "이 링크는 더 이상 유효하지 않습니다",
                          "此链接已失效", "Ссылка больше не действует"),
    "r_state_exp_body": ("Hãy liên hệ môi giới để nhận link mới.", "Ask the agent who sent it for a new link.",
                         "새 링크가 필요하면 중개인에게 문의하세요.", "请联系经纪人获取新链接。",
                         "Попросите агента прислать новую ссылку."),
    "r_state_nf_title": ("Không tìm thấy trang này", "We cannot find this page", "이 페이지를 찾을 수 없습니다",
                         "找不到此页面", "Страница не найдена"),
    "r_state_nf_body": ("Liên kết có thể đã hết hạn hoặc không đúng. Hãy liên hệ môi giới để nhận link mới.",
                        "The link may have expired or be mistyped. Ask the agent who sent it for a new link.",
                        "링크가 만료되었거나 잘못되었을 수 있습니다. 새 링크가 필요하면 중개인에게 문의하세요.",
                        "链接可能已过期或有误，请联系经纪人获取新链接。",
                        "Ссылка могла устареть или содержит ошибку. Попросите агента прислать новую."),
    "r_state_empty_title": ("Các tin trong trang này đã gỡ", "These homes were withdrawn", "이 매물들은 내려졌습니다",
                            "这些房源已下架", "Эти объекты сняты"),
    "r_state_empty_body": ("Môi giới đã cập nhật danh sách. Hãy liên hệ trực tiếp để nhận gợi ý mới.",
                           "The agent updated the list. Contact the agent directly for new suggestions.",
                           "중개인이 목록을 업데이트했습니다. 새 추천은 중개인에게 직접 문의하세요.",
                           "经纪人已更新列表，请直接联系经纪人获取新推荐。",
                           "Агент обновил список. Свяжитесь с ним напрямую, чтобы получить новые варианты."),
    "r_rented_title": ("Căn này đã được thuê", "This home has been rented", "이 집은 임대되었습니다",
                       "这套房源已出租", "Это жильё уже сдано"),
    "r_err_band": ("Buổi hẹn không hợp lệ. Vui lòng chọn lại.", "That part of the day is not valid. Please choose again.",
                   "선택한 시간대가 올바르지 않습니다. 다시 선택해 주세요.", "所选时段无效，请重新选择。",
                   "Выбранная часть дня недоступна. Выберите снова."),
    "r_err_range": ("Chỉ đặt được trong 7 ngày tới.", "You can only book within the next 7 days.",
                    "앞으로 7일 이내만 예약할 수 있습니다.", "只能预约未来 7 天内的时间。",
                    "Бронирование доступно только на ближайшие 7 дней."),
    "r_err_soon": ("Buổi này quá gần, cần đặt trước ít nhất 4 giờ. Vui lòng chọn buổi khác.",
                   "That is too soon: please book at least 4 hours ahead and choose another time.",
                   "너무 임박했습니다. 최소 4시간 전에 예약해 주세요. 다른 시간을 선택해 주세요.",
                   "时间太近，请至少提前 4 小时预约，并选择其他时段。",
                   "Слишком скоро: бронируйте минимум за 4 часа и выберите другое время."),
    "r_err_band_required": ("Vui lòng chọn ngày và buổi xem.", "Please choose a viewing day and part of day.",
                            "방문 날짜와 시간대를 선택해 주세요.", "请选择看房日期和时段。",
                            "Выберите день и часть дня для просмотра."),
    "r_err_exists": ("Bạn đã có lịch xem căn này. Muốn đổi ngày thì hủy lịch cũ trước.",
                     "You already have a viewing for this home. To change the day, cancel the old one first.",
                     "이미 이 집의 방문 일정이 있습니다. 날짜를 바꾸려면 먼저 기존 일정을 취소해 주세요.",
                     "您已预约过这套房源的看房。如需改期，请先取消原预约。",
                     "У вас уже есть просмотр этого жилья. Чтобы изменить день, сначала отмените прежний."),
    "r_bk_pending": ("Yêu cầu đang chờ môi giới xác nhận.", "Your request is waiting for the agent's confirmation.",
                     "요청이 중개인의 확인을 기다리고 있습니다.", "您的请求正在等待经纪人确认。",
                     "Запрос ожидает подтверждения агента."),
    "r_bk_confirmed": ("Lịch xem đã xác nhận: {at}.", "Viewing confirmed for {at}.",
                       "방문 일정이 {at}로 확정되었습니다.", "看房已确认：{at}。", "Просмотр подтверждён на {at}."),
    "r_bk_declined": ("Môi giới không nhận được lịch này.", "The agent could not accept this viewing.",
                      "중개인이 이 방문을 수락하지 못했습니다.", "经纪人无法接受此次看房。",
                      "Агент не смог принять этот просмотр."),
    "r_bk_cancelled": ("Lịch xem đã bị hủy.", "This viewing was cancelled.", "방문 일정이 취소되었습니다.",
                       "看房已取消。", "Просмотр отменён."),
    "r_bk_expired": ("Yêu cầu đặt lịch đã hết hạn.", "This viewing request has expired.",
                     "방문 요청이 만료되었습니다.", "看房请求已过期。", "Запрос на просмотр истёк."),
    "r_bk_call_hint": ("Chưa thấy liên hệ? Gọi môi giới", "No contact yet? Call the agent",
                       "아직 연락이 없나요? 중개인에게 전화하세요", "还没收到联系？请致电经纪人",
                       "Нет связи? Позвоните агенту"),
    "r_bk_not_found": ("Không tìm thấy lịch đặt này.", "We could not find this booking.",
                       "예약을 찾을 수 없습니다.", "找不到此预约。", "Бронирование не найдено."),
    "r_bk_cancel": ("Hủy lịch", "Cancel viewing", "방문 취소", "取消看房", "Отменить просмотр"),
    "r_bk_cancel_confirm": ("Hủy lịch này? Môi giới sẽ không còn thấy số của bạn.",
                            "Cancel this viewing? The agent will no longer see your number.",
                            "방문을 취소하시겠습니까? 중개인이 더 이상 전화번호를 볼 수 없습니다.",
                            "取消此次看房？经纪人将无法再看到您的号码。",
                            "Отменить просмотр? Агент больше не увидит ваш номер."),
    "r_bk_cancel_too_late": ("Lịch đã tới giờ, vui lòng liên hệ môi giới.",
                             "This viewing has already started. Please contact the agent.",
                             "방문 시간이 이미 시작되었습니다. 중개인에게 연락해 주세요.",
                             "看房已开始，请联系经纪人。", "Просмотр уже начался. Свяжитесь с агентом."),
    "r_bk_keep": ("Giữ lịch", "Keep viewing", "일정 유지", "保留看房", "Оставить просмотр"),
    "r_bk_net": ("Chưa kiểm tra được lịch xem. Kiểm tra kết nối rồi thử lại.",
                 "Could not check your viewing. Check your connection and try again.",
                 "방문 일정을 확인하지 못했습니다. 연결을 확인하고 다시 시도해 주세요.",
                 "暂时无法查询看房状态。请检查网络后重试。",
                 "Не удалось проверить просмотр. Проверьте соединение и повторите."),
    "r_bk_loading": ("Đang kiểm tra lịch xem…", "Checking your viewing…", "방문 일정을 확인하는 중…",
                     "正在查询看房状态…", "Проверяем статус просмотра…"),
    "r_zalo": ("Zalo", "Zalo", "Zalo", "Zalo", "Zalo"),
    "r_zalo_qr": ("Quét mã để nhắn Zalo", "Scan the code to message on Zalo", "코드를 스캔해 Zalo로 메시지 보내기",
                  "扫码在 Zalo 上发消息", "Отсканируйте код, чтобы написать в Zalo"),
    "r_zalo_qr_link": ("Mở Zalo", "Open Zalo", "Zalo 열기", "打开 Zalo", "Открыть Zalo"),
    "r_zalo_qr_close": ("Đóng", "Close", "닫기", "关闭", "Закрыть"),
    "r_contact_via": ("Liên lạc qua", "Contact me by", "연락 방법", "联系方式", "Связаться через"),
    "r_ch_call": ("Gọi", "Call", "전화", "电话", "Звонок"),
    "r_ch_zalo": ("Zalo", "Zalo", "Zalo", "Zalo", "Zalo"),
    "r_ch_telegram": ("Telegram", "Telegram", "Telegram", "Telegram", "Telegram"),
    "r_ch_whatsapp": ("WhatsApp", "WhatsApp", "WhatsApp", "WhatsApp", "WhatsApp"),
    "err_channel": ("Chọn cách liên lạc hợp lệ.", "Please choose a valid contact method.",
                    "올바른 연락 방법을 선택해 주세요.", "请选择有效的联系方式。",
                    "Выберите допустимый способ связи."),
    "err_channel_required": ("Chọn cách môi giới liên lạc với bạn.", "Choose how the agent should contact you.",
                             "중개인이 연락할 방법을 선택해 주세요.", "请选择经纪人联系您的方式。",
                             "Выберите, как агенту связаться с вами."),
    "r_gallery": ("Ảnh", "Photos", "사진", "照片", "Фото"),
}
for _key, _values in _R_TEXT.items():
    for _lang, _value in zip(LANGS, _values):
        TEXT[_lang][_key] = _value

# BOOKALL + SMAP 08/12 (Khanh duyet): the many-homes page books several homes in one viewing and can show them as a
# list, a grid or a map. vi/en are the approved sentences verbatim (ui/mock-bookall-2026-12-08, ui/mock-smap-2026-12-08);
# ko/zh/ru are drafts pending Khanh's review. {n} = number of homes; JS fills it from data-bk-t (raw text, no .format).
_BK_TEXT = {
    "bk_bar_l": ("Danh sách xem", "Viewing list", "방문 목록", "看房清单", "Список просмотров"),
    "bk_bar_n": ("{n} căn", "{n} homes", "{n}채", "{n} 套", "Объектов: {n}"),
    "bk_bar_n1": ("{n} căn", "{n} home", "{n}채", "{n} 套", "Объектов: {n}"),
    "bk_bar_add": ("Thêm vào danh sách", "Add to list", "목록에 추가", "加入清单", "Добавить в список"),
    "bk_bar_done": ("Đã thêm ✓", "Added ✓", "추가됨 ✓", "已加入 ✓", "Добавлено ✓"),
    "bk_bar_book": ("Đặt lịch xem", "Book a viewing", "방문 예약", "预约看房", "Записаться на просмотр"),
    "bk_add": ("＋ Thêm vào danh sách xem", "＋ Add to viewing list", "＋ 방문 목록에 추가", "＋ 加入看房清单",
               "＋ Добавить в список просмотров"),
    "bk_added": ("✓ Đã trong danh sách xem · Bỏ", "✓ In viewing list · Remove", "✓ 방문 목록에 있음 · 제외",
                 "✓ 已在看房清单 · 移除", "✓ В списке просмотров · Убрать"),
    "bk_chip": ("✓ Trong danh sách xem", "✓ In viewing list", "✓ 방문 목록에 있음", "✓ 在看房清单中",
                "✓ В списке просмотров"),
    "bk_r_b": ("Căn này đã cho thuê nên không thêm vào danh sách xem được.",
               "This home is already rented, so it cannot be added to your viewing list.",
               "이 집은 이미 임대가 완료되어 방문 목록에 추가할 수 없습니다.",
               "这套房源已出租，无法加入看房清单。",
               "Этот объект уже сдан, поэтому его нельзя добавить в список просмотров."),
    "bk_r_s": (" Môi giới có thể giới thiệu căn khác phù hợp cho bạn.", " The agent can suggest another suitable home.",
               " 중개인이 다른 알맞은 집을 소개해 드릴 수 있습니다.", " 经纪人可以为您推荐其他合适的房源。",
               " Агент может предложить другой подходящий вариант."),
    "bk_max": ("Một buổi xem được tối đa 5 căn.", "Up to 5 homes per viewing.", "한 번의 방문에 최대 5채까지 가능합니다.",
               "每次看房最多 5 套。", "На один просмотр — не больше 5 объектов."),
    "bk_c_h": ("Xác nhận đặt lịch xem", "Confirm your viewing request", "방문 예약 확인", "确认看房预约",
               "Подтвердите запись на просмотр"),
    "bk_c_sub": ("Một ngày và một buổi cho cả các căn dưới đây", "One day and one part of day for all homes below",
                 "아래 모든 집에 같은 날짜와 시간대가 적용됩니다", "以下所有房源共用同一天和同一时段",
                 "Один день и одно время суток для всех объектов ниже"),
    "bk_c_card": ("Các căn sẽ xem ({n}/5)", "Homes to view ({n}/5)", "방문할 집 ({n}/5)", "要看的房源（{n}/5）",
                  "Объекты для просмотра ({n}/5)"),
    "bk_c_hint": ("Bỏ tích căn nào bạn không muốn xem trong buổi này.", "Untick any home you do not want to see on this visit.",
                  "이번 방문에서 보고 싶지 않은 집은 체크를 해제하세요.", "本次不想看的房源请取消勾选。",
                  "Снимите галочку с объектов, которые не хотите смотреть в этот раз."),
    "bk_gone": ("Đã cho thuê, không đặt được", "Rented, cannot be booked", "임대됨, 예약 불가", "已出租，无法预约",
                "Сдан, записаться нельзя"),
    "bk_c_day": ("Ngày và buổi xem", "Day and part of day", "날짜와 시간대", "看房日期和时段", "День и время суток"),
    "bk_submit": ("Gửi yêu cầu cho {n} căn →", "Send request for {n} homes →", "{n}채 요청 보내기 →",
                  "为 {n} 套发送请求 →", "Отправить запрос ({n}) →"),
    "bk_phn": ("Số điện thoại chỉ hiển thị cho môi giới sau khi họ xác nhận giờ xem (hoặc ngay nếu bạn đã là khách của môi giới đó).",
               "Your phone number is only shown to the agent after they confirm the viewing time (or right away if you are already their client).",
               "전화번호는 중개인이 방문 시간을 확인한 뒤에만 표시됩니다(이미 해당 중개인의 고객이면 바로 표시).",
               "电话号码只有在经纪人确认看房时间后才会显示给对方（如果您已是该经纪人的客户则立即显示）。",
               "Номер телефона виден агенту только после подтверждения времени просмотра (или сразу, если вы уже его клиент)."),
    "bk_pick_one": ("Chọn ít nhất một căn để gửi.", "Tick at least one home to send.", "보낼 집을 하나 이상 선택하세요.",
                    "请至少勾选一套房源。", "Отметьте хотя бы один объект."),
    "bk_sent_h": ("Đã gửi yêu cầu cho {n} căn", "Request sent for {n} homes", "{n}채에 대한 요청을 보냈습니다",
                  "已为 {n} 套发送请求", "Запрос отправлен · объектов: {n}"),
    "bk_sent_p": ("Môi giới sẽ liên hệ chốt giờ cụ thể cho cả {n} căn. Chưa có lịch nào được giữ cho tới lúc đó.",
                  "The agent will contact you to set the exact time for all {n} homes. Nothing is held until then.",
                  "중개인이 {n}채 모두의 정확한 시간을 정하기 위해 연락드립니다. 그때까지 확정된 일정은 없습니다.",
                  "经纪人会联系您为全部 {n} 套确定具体时间。在此之前不会保留任何预约。",
                  "Агент свяжется с вами, чтобы назначить точное время для всех объектов ({n}). До тех пор ничего не забронировано."),
    "bk_sent_n": ("Bạn có thể quay lại trang này bất cứ lúc nào để xem môi giới đã xác nhận lịch chưa.",
                  "You can come back to this page any time to see whether the agent has confirmed.",
                  "언제든 이 페이지로 돌아와 중개인이 확인했는지 볼 수 있습니다.",
                  "您可以随时回到此页面查看经纪人是否已确认。",
                  "Вы можете в любой момент вернуться на эту страницу и проверить, подтвердил ли агент."),
    "bk_sent_b": ("Về danh sách", "Back to list", "목록으로", "返回清单", "К списку"),
    "bk_p_t": ("Yêu cầu xem {n} căn", "Viewing request for {n} homes", "{n}채 방문 요청", "{n} 套房源的看房请求",
               "Запрос на просмотр · объектов: {n}"),
    "bk_p_c": ("Đang chờ môi giới xác nhận", "Waiting for the agent to confirm", "중개인 확인 대기 중",
               "等待经纪人确认", "Ожидает подтверждения агента"),
    "bk_p_n": ("Môi giới sẽ chốt giờ cụ thể cho cả {n} căn. Bạn có thể quay lại trang này bất cứ lúc nào để xem lịch.",
               "The agent will set the exact time for all {n} homes. You can come back to this page any time to check.",
               "중개인이 {n}채의 정확한 시간을 정합니다. 언제든 이 페이지로 돌아와 일정을 확인하세요.",
               "经纪人会为全部 {n} 套确定具体时间。您可以随时回到此页面查看。",
               "Агент назначит точное время для всех объектов ({n}). Вы можете в любой момент вернуться на эту страницу."),
    "bk_p_b": ("Hủy yêu cầu", "Cancel request", "요청 취소", "取消请求", "Отменить запрос"),
    "bk_k_t": ("Đã hẹn xem {n} căn", "Viewing booked for {n} homes", "{n}채 방문 예약됨", "已预约看房 · {n} 套",
               "Просмотр назначен · объектов: {n}"),
    "bk_k_agent": ("Môi giới {name} đã xác nhận", "Confirmed by agent {name}", "중개인 {name}님이 확인했습니다",
                   "经纪人 {name} 已确认", "Подтверждено агентом {name}"),
    "bk_k_b": ("Hủy lịch xem", "Cancel viewing", "방문 취소", "取消看房", "Отменить просмотр"),
    "bk_pl_w": ("Chờ xác nhận", "Awaiting confirmation", "확인 대기", "待确认", "Ждёт подтверждения"),
    "bk_pl_y": ("Xem được", "Can view", "방문 가능", "可看房", "Можно смотреть"),
    "bk_pl_n": ("Không xem được", "Cannot view", "방문 불가", "无法看房", "Нельзя посмотреть"),
    "bk_k2_t": ("Đã hẹn xem · {y} trong {n} căn xem được", "Booked · {y} of {n} homes can be viewed",
                "예약됨 · {n}채 중 {y}채 방문 가능", "已预约 · {n} 套中 {y} 套可看",
                "Назначено · можно посмотреть {y} из {n}"),
    "bk_k2_n": ("Căn không xem được: chủ nhà chưa cho xem. Môi giới có thể gợi ý căn khác phù hợp.",
                "Cannot view: the owner is not available. The agent can suggest another suitable home.",
                "방문 불가: 집주인이 아직 허락하지 않았습니다. 중개인이 다른 알맞은 집을 제안할 수 있습니다.",
                "无法看房：房东暂时不方便。经纪人可以推荐其他合适的房源。",
                "Посмотреть нельзя: владелец пока не согласен. Агент может предложить другой подходящий вариант."),
    "bk_k3_t": ("Đã hẹn xem · giờ hẹn giữ nguyên", "Booked · time unchanged", "예약됨 · 시간 변동 없음",
                "已预约 · 时间不变", "Назначено · время не меняется"),
    "bk_k3_n": ("Căn mới thêm đang chờ môi giới xác nhận với chủ nhà. Giờ hẹn các căn đã xem được không đổi.",
                "The newly added home is waiting for the agent to confirm with the owner. The time for the confirmed homes does not change.",
                "새로 추가한 집은 중개인이 집주인에게 확인하는 중입니다. 이미 확인된 집의 시간은 바뀌지 않습니다.",
                "新加入的房源正在等待经纪人与房东确认。已确认房源的时间不变。",
                "Новый объект ждёт, пока агент согласует его с владельцем. Время для подтверждённых объектов не меняется."),
    "bk_l_t": ("Môi giới chưa xác nhận", "The agent has not confirmed yet", "중개인이 아직 확인하지 않았습니다",
               "经纪人尚未确认", "Агент ещё не подтвердил"),
    "bk_l_c": ("Chờ trên 2 giờ", "Waiting over 2 hours", "2시간 넘게 대기 중", "已等待超过 2 小时",
               "Ожидание больше 2 часов"),
    "bk_l_p": ("Môi giới chưa xác nhận lịch xem {n} căn của bạn. Hãy liên hệ trực tiếp để chốt giờ:",
               "The agent has not confirmed your {n}-home viewing yet. Contact them directly to set a time:",
               "중개인이 {n}채 방문을 아직 확인하지 않았습니다. 직접 연락해 시간을 정하세요:",
               "经纪人尚未确认您 {n} 套房源的看房。请直接联系对方确定时间：",
               "Агент ещё не подтвердил ваш просмотр (объектов: {n}). Свяжитесь с ним напрямую, чтобы назначить время:"),
    "bk_l_n": ("Yêu cầu của bạn vẫn còn hiệu lực. Nếu môi giới xác nhận, lịch sẽ hiện ở đầu trang này.",
               "Your request is still active. If the agent confirms, the booking shows at the top of this page.",
               "요청은 아직 유효합니다. 중개인이 확정하면 이 페이지 상단에 일정이 표시됩니다.",
               "您的请求仍然有效。经纪人确认后，预约会显示在此页面顶部。",
               "Ваш запрос ещё действует. Когда агент подтвердит, запись появится вверху этой страницы."),
    "bk_dw_0": ("Hôm nay", "Today", "오늘", "今天", "Сегодня"),
    "bk_dw_1": ("Ngày mai", "Tomorrow", "내일", "明天", "Завтра"),
    "bk_dw_2": ("Ngày kia", "Day after tomorrow", "모레", "后天", "Послезавтра"),
    "bk_sent_at": ("gửi lúc {at}", "sent {at}", "{at}에 보냄", "发送于 {at}", "отправлено: {at}"),
    "bk_v_list": ("Danh sách", "List", "목록", "清单", "Список"),
    # M-MAUD 11/12 dem (tam duyet theo luat dem, ghi quyet-dinh-dem-11-12.md): link 1 can, buoc xac nhan quay ve chi tiet can
    "bk_back_one": ("‹ Chi tiết căn", "‹ Home details", "‹ 매물 상세", "‹ 房源详情", "‹ Об объекте"),
    "bk_v_grid": ("Lưới", "Grid", "그리드", "网格", "Сетка"),
    "bk_v_map": ("Bản đồ", "Map", "지도", "地图", "Карта"),
    "bk_v_cnt": ("{n} căn", "{n} homes", "{n}채", "{n} 套", "Объектов: {n}"),
    "bk_m_chip": ("Vị trí gần đúng", "Approximate location", "대략적인 위치", "大致位置", "Примерное расположение"),
    "bk_m_note": ("Ghim là vị trí gần đúng, không phải địa chỉ chính xác. Chạm một căn để xem chi tiết.",
                  "Pins show an approximate position, not the exact address. Tap a home for details.",
                  "핀은 대략적인 위치이며 정확한 주소가 아닙니다. 집을 누르면 자세히 볼 수 있습니다.",
                  "图钉表示大致位置，并非准确地址。点击房源查看详情。",
                  "Метки показывают примерное положение, а не точный адрес. Нажмите на объект, чтобы увидеть подробности."),
    "bk_m_miss": ("{n} căn chưa có vị trí trên bản đồ", "{n} homes have no location on the map",
                  "{n}채는 지도에 위치가 없습니다", "{n} 套房源暂无地图位置", "Объектов без метки на карте: {n}"),
    "bk_m_miss1": ("1 căn chưa có vị trí trên bản đồ", "1 home has no location on the map",
                   "1채는 지도에 위치가 없습니다", "1 套房源暂无地图位置", "Один объект без метки на карте"),
}
for _key, _values in _BK_TEXT.items():
    for _lang, _value in zip(LANGS, _values):
        TEXT[_lang][_key] = _value

# MASKMANY 10/12: a /s/ page the renter made from «Căn đã lưu» on /m/ (db.broker_page.create_ask_page). vi + en approved
# word for word by Khanh 10/12; ko/zh/ru approved word for word the same day.
_MASK_TEXT = {
    "m_saved_title": ("Căn bạn đã lưu", "Homes you saved", "저장한 집", "您保存的房源", "Сохранённые вами варианты"),
    "m_saved_sub": ("{n} căn từ trang của {broker}", "{n} homes from {broker}'s page", "{broker}님 페이지의 집 {n}채",
                    "来自 {broker} 页面的 {n} 套房源", "{n} вариантов со страницы {broker}"),
    "m_saved_agent": ("môi giới của các căn này", "the agent for these homes", "이 집들의 중개인", "这些房源的经纪人",
                      "агент по этим вариантам"),
}
for _key, _values in _MASK_TEXT.items():
    for _lang, _value in zip(LANGS, _values):
        TEXT[_lang][_key] = _value

# SASKQ 09/12: «Ask more about this home» on the detail of a home of /s/<token> (ui/mock-saskq-2026-12-08/). The vi lines
# are the approved mock text; the sentences the server sends (answers, errors, status) are shown as they come. sq_pending
# is the server's «3 waiting» line, so a reload with 3 waiting questions shows the lock without a failed request.
# ko 합니다체, zh 您, ru Вы; deposit / minimum lease / pets / move-in use the words of _BK_TEXT and TEXT.
_SQ_TEXT = {
    "sq_t": ("Hỏi thêm về căn", "Ask more about this home", "이 집에 대해 더 문의하기", "咨询这套房源", "Вопрос об этом объекте"),
    "sq_sub": ("Chọn câu hỏi hoặc tự gõ. Câu nào tin đăng đã có, bạn thấy câu trả lời ngay.",
               "Pick a question or type your own. If the listing already answers it, you see the answer right away.",
               "질문을 선택하시거나 직접 입력해 주십시오. 매물 정보에 이미 있는 내용은 바로 답변을 보여 드립니다.",
               "请选择问题或自行输入。房源信息中已有的内容，您可以立即看到答案。",
               "Выберите вопрос или напишите свой. Если ответ уже есть в объявлении, вы увидите его сразу."),
    "sq_q1": ("Cọc mấy tháng?", "How many months' deposit?", "보증금은 몇 개월분인가요?", "押金要押几个月？", "Залог за сколько месяцев?"),
    "sq_q2": ("Thuê tối thiểu bao lâu?", "What's the minimum lease?", "최소 임대 기간은 얼마인가요?", "最短租期是多久？",
              "Каков минимальный срок аренды?"),
    "sq_q3": ("Điện, nước tính thế nào?", "How are electricity and water charged?", "전기와 수도 요금은 어떻게 계산되나요?",
              "电费和水费如何计算？", "Как оплачиваются электричество и вода?"),
    "sq_q4": ("Giá đã gồm phí quản lý chưa?", "Does the price include the management fee?", "월세에 관리비가 포함되어 있나요?",
              "租金包含管理费吗？", "Входит ли плата за управление в стоимость аренды?"),
    "sq_q5": ("Nuôi thú cưng được không?", "Are pets allowed?", "반려동물을 키울 수 있나요?", "可以养宠物吗？",
              "Можно ли с домашними животными?"),
    "sq_q6": ("Khi nào vào ở được?", "When can I move in?", "언제 입주할 수 있나요?", "什么时候可以入住？", "Когда можно заселиться?"),
    "sq_ph": ("Gõ câu hỏi của bạn (tối đa 300 ký tự)", "Type your question (up to 300 characters)",
              "질문을 입력해 주십시오 (최대 300자)", "请输入您的问题（最多 300 字）", "Напишите свой вопрос (до 300 символов)"),
    "sq_send": ("Gửi câu hỏi", "Send question", "질문 보내기", "发送问题", "Отправить вопрос"),
    "sq_list": ("Câu hỏi của bạn", "Your questions", "문의 내역", "您的提问", "Ваши вопросы"),
    "sq_card": ("Theo tin đăng:", "From the listing:", "매물 정보에 따르면:", "房源信息显示：", "По объявлению:"),
    "sq_still": ("Vẫn hỏi môi giới", "Ask the agent anyway", "그래도 중개인에게 문의하기", "仍然询问经纪人",
                 "Всё равно спросить агента"),
    "sq_a1": ("Cọc {v}", "Deposit {v}", "보증금 {v}", "押金 {v}", "Залог {v}"),
    "sq_wait": ("Đang chờ trả lời", "Waiting for answer", "답변 대기 중", "等待回复", "Ждёт ответа"),
    "sq_done": ("Đã trả lời", "Answered", "답변 완료", "已回复", "Есть ответ"),
    "sq_today": ("Hôm nay", "Today", "오늘", "今天", "Сегодня"),
    "sq_yday": ("Hôm qua", "Yesterday", "어제", "昨天", "Вчера"),
    "sq_pending": ("Bạn đang có 3 câu chờ trả lời. Chờ môi giới trả lời rồi hỏi tiếp nhé.",
                   "You have 3 questions waiting. Please wait for an answer before asking more.",
                   "답변 대기 중인 질문이 3개 있습니다. 중개인의 답변을 기다리신 후 다시 문의해 주십시오.",
                   "您有 3 个问题正在等待回复。请等经纪人回复后再继续提问。",
                   "У вас 3 вопроса ждут ответа. Дождитесь ответа агента, прежде чем задавать новые."),
}
for _key, _values in _SQ_TEXT.items():
    for _lang, _value in zip(LANGS, _values):
        TEXT[_lang][_key] = _value

_CONSENT_TEXT = {
    "vi": ("Tôi đồng ý để TrueNest lưu họ tên, số điện thoại và ghi chú này để môi giới hẹn giờ xem căn, theo Chính sách quyền riêng tư.", "Vui lòng tích ô đồng ý để gửi yêu cầu.", "Chính sách quyền riêng tư"),
    "en": ("I agree that TrueNest keeps this name, phone number and note so the agent can arrange the viewing, as described in the Privacy policy.", "Please tick the consent box to send the request.", "Privacy policy"),
    "ru": ("Я согласен(-на), чтобы TrueNest сохранил это имя, номер телефона и заметку, чтобы риелтор назначил просмотр, согласно Политике конфиденциальности.", "Отметьте согласие, чтобы отправить запрос.", "Политике конфиденциальности"),
    "zh": ("我同意 TrueNest 按照隐私政策保存此姓名、电话号码和备注，以便经纪人安排看房。", "请勾选同意框后再发送请求。", "隐私政策"),
    "ko": ("중개인이 방문 일정을 잡을 수 있도록 TrueNest가 이 이름, 전화번호, 메모를 개인정보 처리방침에 따라 저장하는 데 동의합니다.", "요청을 보내려면 동의란에 체크해 주세요.", "개인정보 처리방침"),
}
# consent_link is the policy name exactly as it stands inside consent_label: the page turns that phrase into the link
# (Khanh 07/12: no second, repeated policy link after the sentence).
for _lang, _words in _CONSENT_TEXT.items():
    TEXT[_lang].update(dict(zip(("consent_label", "consent_required", "consent_link"), _words)))

# RUIFIX7 C2: the pet-owner note and the fixed words of the "Matches: ..." line on the public page.  vi and en
# come from db.matching (PET_SMALL_ONLY_NOTE, PET_SMALL_ONLY_NOTE_EN, _FIT_NOTE_LABELS); these are the other three.
_FIT_TEXT = {
    "ko": {"pet_small_only": "소형 반려동물만 가능", "fit_prefix": "일치: ", "fit_foreigner_ok": "외국인 가능",
           "fit_ev": "전기차 충전 가능", "fit_lease": "임대 기간 적합", "fit_view": "{} 전망"},
    "zh": {"pet_small_only": "房东只接受小型宠物", "fit_prefix": "匹配：", "fit_foreigner_ok": "接待外国人",
           "fit_ev": "允许电动车", "fit_lease": "符合租期", "fit_view": "{}景观"},
    "ru": {"pet_small_only": "Владелец принимает только мелких животных", "fit_prefix": "Подходит: ",
           "fit_foreigner_ok": "подходит для иностранцев", "fit_ev": "можно электротранспорт",
           "fit_lease": "подходит по сроку аренды", "fit_view": "вид: {}"},
}
for _lang, _words in _FIT_TEXT.items():
    TEXT[_lang].update(_words)


def fit_words(lang):
    """Fixed words for db.matching.fit_note_text in a language it has no table for (None for vi / en)."""
    if lang not in _FIT_TEXT:
        return None
    t = TEXT[lang]
    return {"prefix": t["fit_prefix"], "foreigner_ok": t["fit_foreigner_ok"], "ev": t["fit_ev"],
            "lease": t["fit_lease"], "view": t["fit_view"]}


_CALENDAR_TEXT = {
    "vi": ("Hôm nay", "Mai", "Kia", "Ngày khác", "Chọn ngày", "Đóng", "Tháng trước", "Tháng sau", "Hôm nay",
           ("Tháng 1", "Tháng 2", "Tháng 3", "Tháng 4", "Tháng 5", "Tháng 6", "Tháng 7", "Tháng 8", "Tháng 9", "Tháng 10", "Tháng 11", "Tháng 12")),
    "en": ("Today", "Tomorrow", "Day after", "Other date", "Choose a date", "Close", "Previous month", "Next month", "Today",
           ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")),
    "ko": ("오늘", "내일", "모레", "다른 날짜", "날짜 선택", "닫기", "이전 달", "다음 달", "오늘",
           ("1월", "2월", "3월", "4월", "5월", "6월", "7월", "8월", "9월", "10월", "11월", "12월")),
    "zh": ("今天", "明天", "后天", "其他日期", "选择日期", "关闭", "上个月", "下个月", "今天",
           ("一月", "二月", "三月", "四月", "五月", "六月", "七月", "八月", "九月", "十月", "十一月", "十二月")),
    "ru": ("Сегодня", "Завтра", "Послезавтра", "Другая дата", "Выберите дату", "Закрыть", "Предыдущий месяц", "Следующий месяц", "Сегодня",
           ("Январь", "Февраль", "Март", "Апрель", "Май", "Июнь", "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь")),
}
for _lang, _cal in _CALENDAR_TEXT.items():
    TEXT[_lang].update(dict(zip(
        ("r_day_today", "r_day_tomorrow", "r_day_after", "r_day_other", "dpk_title", "dpk_close", "dpk_prev", "dpk_next", "dpk_today"),
        _cal[:9])))
    TEXT[_lang].update({f"dpk_month_{_i}": _name for _i, _name in enumerate(_cal[9], 1)})


# SHAREENTRY (Khanh 09/12): the «Continue on Telegram» card at the end of /s/. vi and the en lines are the approved ones,
# except tgs_agent in en (proposal "See this agent's rental listings", NOT yet approved). ko / zh / ru are drafts that
# wait for the cross-check (soat cheo). {n} = homes on the broker's /m/ page.
_TGS_TEXT = {
    "vi": {"tgs_title": "Tiếp tục trên Telegram",
           "tgs_sub": "Lưu căn bạn thích, nhận căn mới hợp nhu cầu và nhắn lại môi giới ngay trong Telegram.",
           "tgs_agent": "Xem danh mục cho thuê của môi giới này", "tgs_agent_n": "{n} căn đang có",
           "tgs_btn_new": "Tạo yêu cầu thuê nhà",
           "tgs_note": "Cần có Telegram. Chưa cài? Tải Telegram rồi quay lại bấm nút này."},
    "en": {"tgs_title": "Continue on Telegram",
           "tgs_sub": "Save homes you like, get new matches and message your agent right in Telegram.",
           "tgs_agent": "See this agent's rental listings", "tgs_agent_n": "{n} homes available",
           "tgs_btn_new": "Tell us what you need",
           "tgs_note": "Telegram required. Don't have it? Install Telegram, then come back and tap here."},
    "ko": {"tgs_title": "텔레그램에서 계속하기",
           "tgs_sub": "마음에 드는 집을 저장하고, 조건에 맞는 새 매물을 받고, 텔레그램에서 바로 중개인에게 메시지를 보내세요.",
           "tgs_agent": "이 중개인의 임대 매물 보기", "tgs_agent_n": "{n}개 매물 이용 가능",
           "tgs_btn_new": "원하는 조건 알려주기",
           "tgs_note": "텔레그램이 필요합니다. 설치하지 않으셨나요? 텔레그램을 설치한 뒤 돌아와서 이 버튼을 눌러 주세요."},
    "zh": {"tgs_title": "在 Telegram 上继续",
           "tgs_sub": "收藏您喜欢的房源，获取符合需求的新房源，并直接在 Telegram 里给经纪人留言。",
           "tgs_agent": "查看这位经纪人的出租房源", "tgs_agent_n": "现有 {n} 套房源",
           "tgs_btn_new": "告诉我们您的需求",
           "tgs_note": "需要安装 Telegram。还没有？请先安装 Telegram，再回来点击此按钮。"},
    "ru": {"tgs_title": "Продолжить в Telegram",
           "tgs_sub": "Сохраняйте понравившиеся варианты, получайте новые подходящие предложения и пишите агенту прямо в Telegram.",
           "tgs_agent": "Смотреть объекты этого агента", "tgs_agent_n": "Доступно объектов: {n}",
           "tgs_btn_new": "Рассказать, что вам нужно",
           "tgs_note": "Нужен Telegram. Не установлен? Установите Telegram, затем вернитесь и нажмите эту кнопку."},
}
for _lang, _words in _TGS_TEXT.items():
    TEXT[_lang].update(_words)


WEEKDAY_SHORT = {
    "vi": ("Thứ 2", "Thứ 3", "Thứ 4", "Thứ 5", "Thứ 6", "Thứ 7", "CN"),
    "en": ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),
    "ko": ("월", "화", "수", "목", "금", "토", "일"),
    "zh": ("周一", "周二", "周三", "周四", "周五", "周六", "周日"),
    "ru": ("Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"),
}


def weekday_short(lang, index):
    """Short weekday name (Monday = 0) in the page language."""
    return WEEKDAY_SHORT.get(lang, WEEKDAY_SHORT["vi"])[index % 7]


def text(lang, key, **values):
    value = TEXT.get(lang, TEXT["vi"]).get(key, TEXT["vi"].get(key, key))
    return value.format(**values)


GLUED_RENT = ("en", "ko", "zh")


def rent_cluster(number, unit, lang="vi"):
    """Rent number + unit: en/ko/zh write them as one cluster ("12.5M ₫"), vi/ru with a space."""
    if not number:
        return ""
    return f"{number}{unit}" if lang in GLUED_RENT else f"{number} {unit}"


def detail_rent_parts(number, unit, lang="vi"):
    """Split a glued detail rent into its large cluster and small currency."""
    currency = text(lang, "currency_sign")
    rent_unit = str(unit or "").removesuffix(currency).rstrip()
    return rent_cluster(number, rent_unit, lang), currency


def market_based_on(lang, n):
    """Render the market sample line with the Russian genitive count form."""
    if lang == "ru":
        noun = _ru_count_form(n, ("объявления", "объявлений"))
        return text(lang, "market_based_on", n=n, noun=noun)
    return text(lang, "market_based_on", n=n)


def money(vnd, lang="vi", kind="fee"):
    """Return the localized number and unit for rent or a smaller VND fee."""
    try:
        value = Decimal(str(vnd))
    except (InvalidOperation, TypeError, ValueError):
        return "", ""
    if not value.is_finite() or value <= 0:
        return "", ""

    if kind == "rent":
        if lang == "vi":
            millions = float(vnd) / 1_000_000
            number = f"{millions:.2f}".rstrip("0").rstrip(".").replace(".", ",")
            return number, "triệu"
        if lang in ("ko", "zh"):
            ten_thousands = (value / Decimal(10_000)).quantize(
                Decimal("1"), rounding=ROUND_HALF_UP)
            number = f"{ten_thousands:,.0f}" if lang == "ko" else f"{ten_thousands:.0f}"
            return number, text(lang, "million") + " " + text(lang, "currency_sign")
        millions = (value / Decimal(1_000_000)).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP)
        number = format(millions, "f").rstrip("0").rstrip(".")
        if lang == "ru":
            number = number.replace(".", ",")
        return number, text(lang, "million") + " " + text(lang, "currency_sign")

    rounded = value.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    separator = "." if lang == "vi" else (" " if lang == "ru" else ",")
    number = f"{rounded:,.0f}".replace(",", separator)
    return number, text(lang, "currency_sign")


def money_range(low, high, lang="vi"):
    """C1: a posted rent range as one number + the shared unit: ('10–12', 'triệu'), ('1,000–1,200', '만 ₫')."""
    a, unit = money(low, lang, "rent")
    b, unit_b = money(high, lang, "rent")
    if not a or not b or unit != unit_b:
        return "", ""
    return f"{a}–{b}", unit


def month_word(lang, value):
    """Return the month noun that agrees with a displayed numeric count."""
    try:
        count = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return text(lang, "month_word")
    if lang == "en":
        return "month" if count == 1 else "months"
    if lang == "ru":
        selector = int(count) if count == count.to_integral_value() else 2
        return _ru_count_form(selector, ("месяц", "месяца", "месяцев"))
    return text(lang, "month_word")


def compare_n(lang, n):
    """Return the localized comparison-button label with an agreeing count."""
    if lang == "ru":
        noun = _ru_count_form(n, ("объект", "объекта", "объектов"))
        return f"Сравнить {n} {noun}"
    return text(lang, "compare_n", n=n)


def rating_line(lang, avg_text, n):
    """Approved public-rating line for a broker card (without the star icon)."""
    if lang == "ko":
        return f"{avg_text} · 리뷰 {n}개"
    if lang == "zh":
        return f"{avg_text} · {n} 条评价"
    if lang == "ru":
        one = n % 10 == 1 and n % 100 != 11
        few = n % 10 in range(2, 5) and n % 100 not in range(12, 15)
        noun = "отзыв" if one else "отзыва" if few else "отзывов"
        return f"{avg_text} · {n} {noun}"
    noun = "đánh giá" if lang == "vi" else "reviews"
    return f"{avg_text} · {n} {noun}"
