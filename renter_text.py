"""All customer-visible renter-bot sentences, in five languages."""
import html
from decimal import Decimal, InvalidOperation

KINDS = tuple((
    "greeting choose_lang mode_prompt ask_text ask_budget ask_bedrooms ask_area "
    "summary saved already_open limit_7d my_request none_open close_confirm closed "
    "already_closed not_yours draft_expired stale not_text cancelled_draft "
    "nothing_to_cancel edit_prompt bad_value error_generic ask_brokers brokers_updated "
    "ai_limit edit_note_temp edit_note_miniapp btn_post btn_edit btn_cancel btn_close "
    "btn_close_yes btn_close_no btn_studio btn_mode_text btn_mode_ask btn_done unit_million"
).split())

EDIT_KINDS = tuple((
    "edit_title btn_edit_request btn_edit_save btn_edit_saving edit_saved edit_no_change "
    "edit_loading edit_empty edit_error_network edit_session_expired edit_confirm_discard "
    "edit_limit_reached edit_locked_closed edit_locked_expired edit_locked_chosen edit_below_proposed "
    "edit_invalid edit_edits_left edit_field_min_price edit_field_max_price edit_field_bedrooms "
    "edit_field_areas edit_field_property_type edit_field_move_in edit_field_max_brokers "
    "edit_field_pets edit_field_excluded_areas edit_pets_yes edit_pets_no edit_err_required "
    "edit_err_out_of_range edit_err_price_range edit_err_unknown_area edit_err_overlap_area "
    "edit_err_past_date edit_err_bad_date edit_err_bad_value edit_err_unknown_field edit_notice_proposer_head"
    " edit_days_left edit_retry edit_property_any edit_property_apartment edit_property_commercial"
    " edit_property_house edit_property_room edit_property_studio edit_property_villa"
    " edit_bedroom_studio edit_bedroom_4plus edit_form_save_failed edit_form_error_generic"
).split())
OFFER_KINDS = tuple((
    "offer_title btn_offers offer_loading offer_empty offer_error_network offer_session_expired offer_retry "
    "offer_view_brokers offer_view_compare offer_pill_brokers offer_pill_homes offer_pill_contacted "
    "offer_section_hint offer_block_meta offer_fit offer_per_month offer_row_home offer_row_broker "
    "offer_row_price offer_row_fit offer_row_area offer_row_size offer_row_rooms offer_row_deposit "
    "offer_row_furnishing offer_row_pets offer_row_available offer_row_negotiate offer_legend_best "
    "offer_scroll_hint btn_contact_n offer_confirm_title offer_confirm_body offer_confirm_send "
    "offer_confirm_cancel offer_intent_saved offer_contacted_label offer_contact_hidden btn_home_detail "
    "btn_unselect offer_gone_label offer_locked_closed offer_locked_expired offer_avail_now "
    "offer_avail_from offer_avail_unknown offer_deposit_months offer_rooms offer_studio "
    "offer_broker_fallback offer_broker_unavailable offer_cheaper offer_cheaper_short offer_no_photo offer_title_bedrooms "
    "offer_row_amenities offer_row_floor offer_row_direction offer_row_fee offer_row_electric offer_row_water "
    "offer_crit_price offer_crit_bedrooms offer_crit_area offer_crit_property_type offer_crit_move_in offer_crit_pets "
    "offer_state_ask offer_state_miss"
).split())
KINDS = KINDS + EDIT_KINDS + OFFER_KINDS

SLOTS_EXAMPLE = {"budget": "15", "bedrooms": "2", "area": "Sơn Trà",
                 "move_in": "01/11", "days": "7", "n": "5", "left": "2",
                 "used": "1", "field": "x", "min": "5", "x": "4",
                 "gap": "0,5 triệu", "date": "01/11", "beds": "2",
                 "baths": "2", "name": "Linh", "price": "11 triệu"}

_EN = {
    "greeting": "Hello! TrueNest's renter service is free. Contact details go only to the broker you choose.",
    "choose_lang": "Choose your language / Chọn ngôn ngữ / Выберите язык / 选择语言 / 언어를 선택하세요",
    "mode_prompt": "How would you like to create your rental request?",
    "ask_text": "Write your full rental request in one message.",
    "ask_budget": "What is your maximum monthly budget?",
    "ask_bedrooms": "Which bedroom options work for you? Choose one or more, then tap Done.",
    "ask_area": "TrueNest currently has listings only in Da Nang. Which districts work for you? Choose one or more, then tap Done.",
    "summary": "Please confirm: budget {budget}; bedrooms {bedrooms}; area {area}; move-in {move_in}.",
    "saved": "Your rental request has been saved.",
    "already_open": "You already have an open request: budget {budget}, bedrooms {bedrooms}, area {area}.",
    "limit_7d": "You have reached the limit of 3 requests in 7 days.",
    "my_request": "Your open request: budget {budget}, bedrooms {bedrooms}, area {area}. {days} days left.",
    "none_open": "You have no open rental request.",
    "close_confirm": "Do you want to close this rental request?",
    "closed": "The rental request is closed.", "already_closed": "This request is already closed.",
    "not_yours": "This rental request is not yours.",
    "draft_expired": "This draft expired. Please start again.",
    "stale": "This button is no longer active.",
    "not_text": "Please send a text message.",
    "cancelled_draft": "Your draft was cancelled.", "nothing_to_cancel": "There is no draft to cancel.",
    "edit_prompt": "Write the complete replacement request.",
    "bad_value": "Please choose a valid option.", "error_generic": "Something went wrong. Please try again.",
    "ask_brokers": "Choose at most how many brokers may contact you. TrueNest does not guarantee that many replies; more contacts may bother you. Each broker sends at most 5 listings.",
    "brokers_updated": "The maximum is now {n} brokers.",
    "ai_limit": "The smart reader limit was reached; I used the standard reader.",
    "edit_note_temp": "Please finalise it now. To change it later, close it and create a new request (maximum 3 in 7 days).",
    "edit_note_miniapp": "Please finalise it now. You can edit it later in the mini app.",
    "btn_post": "Confirm", "btn_edit": "Rewrite", "btn_cancel": "Cancel", "btn_close": "Close request",
    "btn_close_yes": "Yes, close", "btn_close_no": "No, keep", "btn_studio": "Studio",
    "btn_mode_text": "Write my request", "btn_mode_ask": "Answer questions", "btn_done": "Done", "unit_million": "million",
}

_VI = {
    "greeting": "Xin chào! Dịch vụ tìm nhà thuê của TrueNest miễn phí. Thông tin liên hệ chỉ gửi cho môi giới [[you]] chọn.",
    "choose_lang": "Chọn ngôn ngữ / English / Русский / 中文 / 한국어",
    "mode_prompt": "[[You]] muốn tạo nhu cầu thuê bằng cách nào?", "ask_text": "[[You]] hãy viết đầy đủ nhu cầu thuê trong một tin nhắn.",
    "ask_budget": "Ngân sách thuê tối đa mỗi tháng của [[you]] là bao nhiêu?", "ask_bedrooms": "[[You]] chấp nhận những lựa chọn phòng ngủ nào? Chọn rồi bấm Xong.",
    "ask_area": "TrueNest hiện chỉ có tin nhà tại Đà Nẵng. [[You]] chấp nhận khu vực nào? Chọn một hoặc nhiều khu vực rồi bấm Xong.",
    "summary": "[[You]] xác nhận nhé: ngân sách {budget}; phòng ngủ {bedrooms}; khu vực {area}; ngày vào {move_in}.",
    "saved": "Nhu cầu thuê của [[you]] đã được lưu.", "already_open": "[[You]] đang có nhu cầu mở: ngân sách {budget}, phòng ngủ {bedrooms}, khu vực {area}.",
    "limit_7d": "[[You]] đã đạt giới hạn 3 nhu cầu trong 7 ngày.", "my_request": "Nhu cầu đang mở: ngân sách {budget}, phòng ngủ {bedrooms}, khu vực {area}. Còn {days} ngày.",
    "none_open": "[[You]] chưa có nhu cầu thuê đang mở.", "close_confirm": "[[You]] có muốn đóng nhu cầu thuê này không?",
    "closed": "Nhu cầu thuê đã được đóng.", "already_closed": "Nhu cầu này đã đóng rồi.", "not_yours": "Nhu cầu thuê này không thuộc về [[you]].",
    "draft_expired": "Bản nháp đã hết hạn. [[You]] hãy bắt đầu lại.", "stale": "Nút này không còn hiệu lực.", "not_text": "[[You]] vui lòng gửi tin nhắn chữ.",
    "cancelled_draft": "Bản nháp của [[you]] đã được hủy.", "nothing_to_cancel": "[[You]] không có bản nháp để hủy.",
    "edit_prompt": "[[You]] hãy viết lại toàn bộ nhu cầu thay thế.", "bad_value": "[[You]] vui lòng chọn giá trị hợp lệ.", "error_generic": "Có lỗi xảy ra. [[You]] vui lòng thử lại.",
    "ask_brokers": "Chọn tối đa bao nhiêu môi giới có thể liên hệ. TrueNest không đảm bảo đủ số người trả lời; nhiều liên hệ hơn có thể làm phiền [[you]]. Mỗi môi giới gửi tối đa 5 tin nhà.",
    "brokers_updated": "Đã cập nhật tối đa {n} môi giới.", "ai_limit": "Đã hết lượt đọc thông minh; mình dùng bộ đọc tiêu chuẩn.",
    "edit_note_temp": "[[You]] nên chốt nội dung ngay. Muốn đổi sau này, hãy đóng và tạo nhu cầu mới (tối đa 3 nhu cầu trong 7 ngày).",
    "edit_note_miniapp": "[[You]] nên chốt nội dung ngay. Sau này [[you]] có thể sửa trong ứng dụng nhỏ.",
    "btn_post": "Xác nhận", "btn_edit": "Viết lại", "btn_cancel": "Hủy bỏ", "btn_close": "Đóng nhu cầu",
    "btn_close_yes": "Đồng ý đóng", "btn_close_no": "Giữ lại", "btn_studio": "Studio", "btn_mode_text": "Tự viết nhu cầu",
    "btn_mode_ask": "Trả lời câu hỏi", "btn_done": "Xong", "unit_million": "triệu",
}
_you = "bạn"
_VI = {kind: value.replace("[[You]]", _you.capitalize()).replace("[[you]]", _you)
       for kind, value in _VI.items()}

_RU = {
    "greeting": "Здравствуйте! Сервис аренды TrueNest бесплатный. Контакты получит только выбранный вами риелтор.",
    "choose_lang": _VI["choose_lang"], "mode_prompt": "Как вы хотите создать запрос на аренду?", "ask_text": "Опишите весь запрос одним сообщением.",
    "ask_budget": "Каков ваш максимальный бюджет в месяц?", "ask_bedrooms": "Какие варианты количества спален подходят? Выберите один или несколько, затем нажмите «Готово».",
    "ask_area": "Сейчас у TrueNest есть объявления только в Дананге. Какие районы подходят? Выберите один или несколько, затем нажмите «Готово».", "summary": "Подтвердите: бюджет {budget}; спальни {bedrooms}; район {area}; въезд {move_in}.",
    "saved": "Ваш запрос на аренду сохранён.", "already_open": "У вас уже открыт запрос: бюджет {budget}, спальни {bedrooms}, район {area}.",
    "limit_7d": "Достигнут лимит: 3 запроса за 7 дней.", "my_request": "Ваш запрос: бюджет {budget}, спальни {bedrooms}, район {area}. Осталось дней: {days}.",
    "none_open": "У вас нет открытого запроса.", "close_confirm": "Закрыть этот запрос на аренду?", "closed": "Запрос закрыт.",
    "already_closed": "Этот запрос уже закрыт.", "not_yours": "Этот запрос не ваш.", "draft_expired": "Черновик истёк. Начните снова.",
    "stale": "Эта кнопка больше не действует.", "not_text": "Отправьте текстовое сообщение.", "cancelled_draft": "Черновик отменён.",
    "nothing_to_cancel": "Нет черновика для отмены.", "edit_prompt": "Напишите полный новый запрос.", "bad_value": "Выберите допустимый вариант.",
    "error_generic": "Произошла ошибка. Попробуйте снова.", "ask_brokers": "Выберите, сколько риелторов максимум могут связаться с вами. TrueNest не гарантирует столько ответов; больше риелторов может означать больше сообщений, которые могут вас беспокоить. Каждый риелтор отправляет не более 5 вариантов.",
    "brokers_updated": "Новый максимум риелторов: {n}.", "ai_limit": "Лимит умного чтения исчерпан; использован обычный разбор.",
    "edit_note_temp": "Завершите запрос сейчас. Если позже вы захотите его изменить, закройте его и создайте новый (не более 3 за 7 дней).", "edit_note_miniapp": "Завершите запрос сейчас. Позже запрос можно изменить в мини-приложении.",
    "btn_post": "Подтвердить", "btn_edit": "Переписать", "btn_cancel": "Отменить", "btn_close": "Закрыть запрос", "btn_close_yes": "Да, закрыть",
    "btn_close_no": "Нет, оставить", "btn_studio": "Студия", "btn_mode_text": "Написать запрос", "btn_mode_ask": "Ответить на вопросы", "btn_done": "Готово", "unit_million": "млн",
}

_ZH = {
    "greeting": "您好！TrueNest 租房服务免费。联系方式只会提供给您选择的经纪人。", "choose_lang": _VI["choose_lang"],
    "mode_prompt": "您想怎样创建租房需求？", "ask_text": "请用一条消息写下完整租房需求。", "ask_budget": "您的每月最高预算是多少？",
    "ask_bedrooms": "哪些卧室数量可以接受？请选择一个或多个，然后点击完成。", "ask_area": "TrueNest 目前仅在岘港有房源。哪些区域可以接受？请选择一个或多个，然后点击完成。",
    "summary": "请确认：预算 {budget}；卧室 {bedrooms}；区域 {area}；入住 {move_in}。", "saved": "您的租房需求已保存。",
    "already_open": "您已有进行中的需求：预算 {budget}，卧室 {bedrooms}，区域 {area}。", "limit_7d": "您已达到七天三个需求的上限。",
    "my_request": "您的需求：预算 {budget}，卧室 {bedrooms}，区域 {area}。还剩 {days} 天。", "none_open": "您目前没有进行中的租房需求。",
    "close_confirm": "确定关闭这个租房需求吗？", "closed": "租房需求已关闭。", "already_closed": "这个需求已经关闭。", "not_yours": "这个租房需求不属于您。",
    "draft_expired": "草稿已过期，请重新开始。", "stale": "这个按钮已经失效。", "not_text": "请发送文字消息。", "cancelled_draft": "草稿已取消。",
    "nothing_to_cancel": "没有可以取消的草稿。", "edit_prompt": "请写下完整的新需求。", "bad_value": "请选择有效选项。", "error_generic": "发生错误，请重试。",
    "ask_brokers": "请选择最多可联系您的经纪人数。TrueNest 不保证有这么多人回复；更多联系可能造成打扰。每位经纪人最多发送 5 套房源。",
    "brokers_updated": "经纪人数上限已改为 {n}。", "ai_limit": "智能读取次数已用完，现使用标准读取。",
    "edit_note_temp": "请现在确认完整内容。以后要修改，请关闭并新建需求（七天最多三个）。", "edit_note_miniapp": "请现在确认完整内容，以后可在小程序修改。",
    "btn_post": "确认", "btn_edit": "重新填写", "btn_cancel": "取消操作", "btn_close": "关闭需求", "btn_close_yes": "确认关闭", "btn_close_no": "继续保留",
    "btn_studio": "单间公寓", "btn_mode_text": "自己填写", "btn_mode_ask": "回答问题", "btn_done": "完成选择", "unit_million": "百万",
}

_KO = {
    "greeting": "안녕하세요! TrueNest 임대 서비스는 무료입니다. 연락처는 고객님이 선택한 중개인에게만 전달됩니다.", "choose_lang": _VI["choose_lang"],
    "mode_prompt": "임대 요청을 어떻게 작성하시겠어요?", "ask_text": "원하는 임대 조건을 한 메시지에 모두 적어 주세요.", "ask_budget": "월 최대 예산은 얼마인가요?",
    "ask_bedrooms": "가능한 침실 수를 하나 이상 선택한 다음 완료를 눌러 주세요.", "ask_area": "TrueNest는 현재 다낭에만 매물이 있습니다. 가능한 지역을 하나 이상 선택한 다음 완료를 눌러 주세요.",
    "summary": "확인해 주세요: 예산 {budget}; 침실 {bedrooms}; 지역 {area}; 입주 {move_in}.", "saved": "임대 요청이 저장되었습니다.",
    "already_open": "이미 진행 중인 요청이 있습니다: 예산 {budget}, 침실 {bedrooms}, 지역 {area}.", "limit_7d": "7일 동안 요청 3개 한도에 도달했습니다.",
    "my_request": "진행 중인 요청: 예산 {budget}, 침실 {bedrooms}, 지역 {area}. {days}일 남았습니다.", "none_open": "진행 중인 임대 요청이 없습니다.",
    "close_confirm": "이 임대 요청을 닫을까요?", "closed": "임대 요청을 닫았습니다.", "already_closed": "이미 닫힌 요청입니다.", "not_yours": "고객님의 요청이 아닙니다.",
    "draft_expired": "초안이 만료되었습니다. 다시 시작해 주세요.", "stale": "더 이상 사용할 수 없는 버튼입니다.", "not_text": "문자 메시지를 보내 주세요.",
    "cancelled_draft": "초안을 취소했습니다.", "nothing_to_cancel": "취소할 초안이 없습니다.", "edit_prompt": "새 요청 전체를 다시 적어 주세요.",
    "bad_value": "올바른 항목을 선택해 주세요.", "error_generic": "오류가 발생했습니다. 다시 시도해 주세요.",
    "ask_brokers": "연락 가능한 중개인 수는 최대 몇 명인지 선택하세요. TrueNest는 그만큼의 답변을 보장하지 않으며 연락이 많으면 귀찮을 수 있습니다. 중개인 한 명당 매물을 최대 5개까지 보냅니다.",
    "brokers_updated": "중개인 최대 인원을 {n}명으로 바꿨습니다.", "ai_limit": "스마트 읽기 한도를 모두 사용해 기본 읽기를 적용했습니다.",
    "edit_note_temp": "지금 내용을 확정해 주세요. 나중에 바꾸려면 닫고 새 요청을 만드세요(7일에 최대 3개).", "edit_note_miniapp": "지금 내용을 확정해 주세요. 나중에 미니 앱에서 수정할 수 있습니다.",
    "btn_post": "확인하기", "btn_edit": "다시 쓰기", "btn_cancel": "취소하기", "btn_close": "요청 닫기", "btn_close_yes": "네, 닫기", "btn_close_no": "아니요, 유지",
    "btn_studio": "원룸", "btn_mode_text": "직접 작성", "btn_mode_ask": "질문에 답하기", "btn_done": "선택 완료", "unit_million": "백만",
}

_EDIT_EN = {
    "edit_title": "Edit rental request", "btn_edit_request": "Edit request", "btn_edit_save": "Save changes",
    "btn_edit_saving": "Saving...", "edit_saved": "Your changes were saved.", "edit_no_change": "Nothing changed.",
    "edit_loading": "Loading your request...", "edit_empty": "This request is unavailable.",
    "edit_error_network": "The network is unavailable. Please try again.",
    "edit_session_expired": "This session expired. Open the mini app again from the bot.",
    "edit_confirm_discard": "Discard unsaved changes?", "edit_limit_reached": "You used all three edits. To make other changes, close this request and create a new one.",
    "edit_locked_closed": "This request is closed.", "edit_locked_expired": "This request expired.",
    "edit_locked_chosen": "This request is locked after choosing a broker.",
    "edit_below_proposed": "At least {n} brokers are required because proposals already exist.",
    "edit_invalid": "Please correct the highlighted fields.", "edit_edits_left": "{left} edits left ({used} used)",
    "edit_field_min_price": "Minimum budget", "edit_field_max_price": "Maximum budget",
    "edit_field_bedrooms": "Bedrooms", "edit_field_areas": "Areas", "edit_field_property_type": "Property type",
    "edit_field_move_in": "Move-in date", "edit_field_max_brokers": "Maximum brokers",
    "edit_field_pets": "Pets", "edit_field_excluded_areas": "Excluded areas",
    "edit_pets_yes": "I have pets", "edit_pets_no": "No pets", "edit_err_required": "This field is required.",
    "edit_err_out_of_range": "Value is out of range.",
    "edit_err_price_range": "Minimum budget cannot exceed maximum budget.",
    "edit_err_unknown_area": "Area is not recognized.",
    "edit_err_overlap_area": "An area cannot be both included and excluded.",
    "edit_err_past_date": "Move-in date cannot be in the past.", "edit_err_bad_date": "Enter a valid date.",
    "edit_err_bad_value": "Choose a valid value.", "edit_err_unknown_field": "This field cannot be edited.",
    "edit_notice_proposer_head": "The renter changed the request."
}
_EN.update(_EDIT_EN)

# Keep the edit screen translations explicit.  The screen is shared by the
# bot and web app, so it must never inherit English copy through a prefix.
_EDIT_TRANSLATIONS = {
    "en": {
        **_EDIT_EN,
        "edit_days_left": "{days} days left", "edit_retry": "Try again",
        "edit_property_any": "Any type", "edit_property_apartment": "Apartment",
        "edit_property_commercial": "Commercial", "edit_property_house": "House",
        "edit_property_room": "Room", "edit_property_studio": "Studio",
        "edit_property_villa": "Villa", "edit_bedroom_studio": "Studio",
        "edit_bedroom_4plus": "4 or more",
        "edit_form_save_failed": "Could not save", "edit_form_error_generic": "Please try again.",
    },
    "vi": {
        "edit_title": "Sửa nhu cầu thuê", "btn_edit_request": "Sửa nhu cầu",
        "btn_edit_save": "Lưu thay đổi", "btn_edit_saving": "Đang lưu…",
        "edit_saved": "Đã lưu thay đổi.", "edit_no_change": "Không có thay đổi.",
        "edit_loading": "Đang tải nhu cầu…", "edit_empty": "Không thể mở nhu cầu này.",
        "edit_error_network": "Mạng đang gián đoạn. Vui lòng thử lại.",
        "edit_session_expired": "Phiên đã hết hạn. Hãy mở lại ứng dụng nhỏ từ bot.",
        "edit_confirm_discard": "Bỏ các thay đổi chưa lưu?",
        "edit_limit_reached": "Bạn đã dùng đủ ba lượt sửa. Muốn đổi nội dung khác, hãy đóng nhu cầu này và tạo nhu cầu mới.",
        "edit_locked_closed": "Nhu cầu này đã đóng.", "edit_locked_expired": "Nhu cầu này đã hết hạn.",
        "edit_locked_chosen": "Nhu cầu đã khóa sau khi bạn chọn môi giới.",
        "edit_below_proposed": "Cần ít nhất {n} môi giới vì đã có đề xuất.",
        "edit_invalid": "Vui lòng sửa các mục được đánh dấu.",
        "edit_edits_left": "Còn {left} lượt sửa (đã dùng {used})",
        "edit_field_min_price": "Ngân sách tối thiểu", "edit_field_max_price": "Ngân sách tối đa",
        "edit_field_bedrooms": "Phòng ngủ", "edit_field_areas": "Khu vực",
        "edit_field_property_type": "Loại nhà", "edit_field_move_in": "Ngày vào ở",
        "edit_field_max_brokers": "Số môi giới tối đa", "edit_field_pets": "Thú cưng",
        "edit_field_excluded_areas": "Khu vực không muốn",
        "edit_pets_yes": "Tôi có thú cưng", "edit_pets_no": "Không có thú cưng",
        "edit_err_required": "Mục này là bắt buộc.", "edit_err_out_of_range": "Giá trị nằm ngoài phạm vi.",
        "edit_err_price_range": "Ngân sách tối thiểu không được cao hơn tối đa.",
        "edit_err_unknown_area": "Không nhận ra khu vực này.",
        "edit_err_overlap_area": "Một khu vực không thể vừa chọn vừa loại trừ.",
        "edit_err_past_date": "Ngày vào ở không thể là ngày đã qua.",
        "edit_err_bad_date": "Hãy nhập ngày hợp lệ.", "edit_err_bad_value": "Hãy chọn giá trị hợp lệ.",
        "edit_err_unknown_field": "Không thể sửa mục này.",
        "edit_notice_proposer_head": "Khách thuê đã đổi nhu cầu.",
        "edit_days_left": "Còn {days} ngày", "edit_retry": "Thử lại",
        "edit_property_any": "Bất kỳ loại nào", "edit_property_apartment": "Căn hộ",
        "edit_property_commercial": "Mặt bằng", "edit_property_house": "Nhà",
        "edit_property_room": "Phòng", "edit_property_studio": "Căn studio",
        "edit_property_villa": "Biệt thự", "edit_bedroom_studio": "Studio",
        "edit_bedroom_4plus": "Từ 4 phòng",
        "edit_form_save_failed": "Chưa lưu được", "edit_form_error_generic": "Vui lòng thử lại.",
    },
    "ru": {
        "edit_title": "Изменить запрос на аренду", "btn_edit_request": "Изменить запрос",
        "btn_edit_save": "Сохранить изменения", "btn_edit_saving": "Сохранение…",
        "edit_saved": "Изменения сохранены.", "edit_no_change": "Изменений нет.",
        "edit_loading": "Загрузка запроса…", "edit_empty": "Этот запрос недоступен.",
        "edit_error_network": "Нет соединения. Попробуйте снова.",
        "edit_session_expired": "Сеанс истёк. Снова откройте мини-приложение из бота.",
        "edit_confirm_discard": "Отменить несохранённые изменения?",
        "edit_limit_reached": "Все три изменения уже использованы. Для других изменений закройте этот запрос и создайте новый.",
        "edit_locked_closed": "Запрос закрыт.", "edit_locked_expired": "Срок запроса истёк.",
        "edit_locked_chosen": "После выбора риелтора запрос заблокирован.",
        "edit_below_proposed": "Нужно не менее {n} риелторов, так как уже есть предложения.",
        "edit_invalid": "Исправьте отмеченные поля.",
        "edit_edits_left": "Осталось изменений: {left} (использовано: {used})",
        "edit_field_min_price": "Минимальный бюджет", "edit_field_max_price": "Максимальный бюджет",
        "edit_field_bedrooms": "Спальни", "edit_field_areas": "Районы",
        "edit_field_property_type": "Тип жилья", "edit_field_move_in": "Дата въезда",
        "edit_field_max_brokers": "Максимум риелторов", "edit_field_pets": "Питомцы",
        "edit_field_excluded_areas": "Исключённые районы",
        "edit_pets_yes": "У меня есть питомцы", "edit_pets_no": "Без питомцев",
        "edit_err_required": "Обязательное поле.", "edit_err_out_of_range": "Значение вне диапазона.",
        "edit_err_price_range": "Минимальный бюджет не может превышать максимальный.",
        "edit_err_unknown_area": "Район не распознан.",
        "edit_err_overlap_area": "Район нельзя одновременно выбрать и исключить.",
        "edit_err_past_date": "Дата въезда не может быть в прошлом.",
        "edit_err_bad_date": "Укажите действительную дату.", "edit_err_bad_value": "Выберите допустимое значение.",
        "edit_err_unknown_field": "Это поле нельзя изменить.",
        "edit_notice_proposer_head": "Арендатор изменил запрос.",
        "edit_days_left": "Осталось дней: {days}", "edit_retry": "Повторить",
        "edit_property_any": "Любой тип", "edit_property_apartment": "Квартира",
        "edit_property_commercial": "Коммерческое", "edit_property_house": "Дом",
        "edit_property_room": "Комната", "edit_property_studio": "Студия",
        "edit_property_villa": "Вилла", "edit_bedroom_studio": "Студия",
        "edit_bedroom_4plus": "4 и более",
        "edit_form_save_failed": "Не удалось сохранить", "edit_form_error_generic": "Попробуйте снова.",
    },
    "zh": {
        "edit_title": "修改租房需求", "btn_edit_request": "修改需求", "btn_edit_save": "保存更改",
        "btn_edit_saving": "正在保存…", "edit_saved": "更改已保存。", "edit_no_change": "没有更改。",
        "edit_loading": "正在加载需求…", "edit_empty": "无法打开此需求。",
        "edit_error_network": "网络不可用，请重试。",
        "edit_session_expired": "会话已过期，请从机器人重新打开小程序。",
        "edit_confirm_discard": "放弃未保存的更改？", "edit_limit_reached": "三次修改机会已用完。如需修改其他内容，请关闭此需求并新建一个。",
        "edit_locked_closed": "此需求已关闭。", "edit_locked_expired": "此需求已过期。",
        "edit_locked_chosen": "选择经纪人后，需求已锁定。",
        "edit_below_proposed": "已有提案，至少需要 {n} 位经纪人。",
        "edit_invalid": "请修改标记的项目。", "edit_edits_left": "剩余 {left} 次（已用 {used} 次）",
        "edit_field_min_price": "最低预算", "edit_field_max_price": "最高预算",
        "edit_field_bedrooms": "卧室", "edit_field_areas": "区域", "edit_field_property_type": "房屋类型",
        "edit_field_move_in": "入住日期", "edit_field_max_brokers": "经纪人上限",
        "edit_field_pets": "宠物", "edit_field_excluded_areas": "排除区域",
        "edit_pets_yes": "我有宠物", "edit_pets_no": "没有宠物",
        "edit_err_required": "此项必填。", "edit_err_out_of_range": "数值超出范围。",
        "edit_err_price_range": "最低预算不能高于最高预算。", "edit_err_unknown_area": "无法识别此区域。",
        "edit_err_overlap_area": "同一区域不能同时选择和排除。",
        "edit_err_past_date": "入住日期不能早于今天。", "edit_err_bad_date": "请输入有效日期。",
        "edit_err_bad_value": "请选择有效值。", "edit_err_unknown_field": "此项不能修改。",
        "edit_notice_proposer_head": "租客已修改需求。", "edit_days_left": "剩余 {days} 天",
        "edit_retry": "重试", "edit_property_any": "不限类型", "edit_property_apartment": "公寓",
        "edit_property_commercial": "商业用房", "edit_property_house": "住宅",
        "edit_property_room": "单间", "edit_property_studio": "开间", "edit_property_villa": "别墅",
        "edit_bedroom_studio": "开间", "edit_bedroom_4plus": "4 间以上",
        "edit_form_save_failed": "无法保存", "edit_form_error_generic": "请重试。",
    },
    "ko": {
        "edit_title": "임대 요청 수정", "btn_edit_request": "요청 수정", "btn_edit_save": "변경 저장",
        "btn_edit_saving": "저장 중…", "edit_saved": "변경 사항을 저장했습니다.", "edit_no_change": "변경 사항이 없습니다.",
        "edit_loading": "요청을 불러오는 중…", "edit_empty": "이 요청을 열 수 없습니다.",
        "edit_error_network": "네트워크에 연결할 수 없습니다. 다시 시도해 주세요.",
        "edit_session_expired": "세션이 만료되었습니다. 봇에서 미니 앱을 다시 열어 주세요.",
        "edit_confirm_discard": "저장하지 않은 변경을 버릴까요?", "edit_limit_reached": "수정 기회 3회를 모두 사용했습니다. 다른 내용을 바꾸려면 이 요청을 닫고 새 요청을 만들어 주세요.",
        "edit_locked_closed": "이 요청은 닫혔습니다.", "edit_locked_expired": "이 요청은 만료되었습니다.",
        "edit_locked_chosen": "중개인을 선택한 뒤 요청이 잠겼습니다.",
        "edit_below_proposed": "이미 제안이 있어 중개인이 최소 {n}명 필요합니다.",
        "edit_invalid": "표시된 항목을 수정해 주세요.", "edit_edits_left": "{left}회 남음({used}회 사용)",
        "edit_field_min_price": "최소 예산", "edit_field_max_price": "최대 예산",
        "edit_field_bedrooms": "침실", "edit_field_areas": "지역", "edit_field_property_type": "주택 유형",
        "edit_field_move_in": "입주일", "edit_field_max_brokers": "최대 중개인 수",
        "edit_field_pets": "반려동물", "edit_field_excluded_areas": "제외 지역",
        "edit_pets_yes": "반려동물이 있어요", "edit_pets_no": "반려동물 없음",
        "edit_err_required": "필수 항목입니다.", "edit_err_out_of_range": "허용 범위를 벗어난 값입니다.",
        "edit_err_price_range": "최소 예산은 최대 예산보다 클 수 없습니다.",
        "edit_err_unknown_area": "지역을 확인할 수 없습니다.",
        "edit_err_overlap_area": "같은 지역을 선택하고 제외할 수 없습니다.",
        "edit_err_past_date": "지난 날짜에는 입주할 수 없습니다.", "edit_err_bad_date": "올바른 날짜를 입력해 주세요.",
        "edit_err_bad_value": "올바른 값을 선택해 주세요.", "edit_err_unknown_field": "이 항목은 수정할 수 없습니다.",
        "edit_notice_proposer_head": "임차인이 요청을 변경했습니다.", "edit_days_left": "{days}일 남음",
        "edit_retry": "다시 시도", "edit_property_any": "유형 무관", "edit_property_apartment": "아파트",
        "edit_property_commercial": "상가", "edit_property_house": "주택", "edit_property_room": "방",
        "edit_property_studio": "원룸", "edit_property_villa": "빌라",
        "edit_bedroom_studio": "원룸", "edit_bedroom_4plus": "4개 이상",
        "edit_form_save_failed": "저장하지 못했습니다", "edit_form_error_generic": "다시 시도해 주세요.",
    },
}
for _lang, _translations in _EDIT_TRANSLATIONS.items():
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

_OFFER_TRANSLATIONS = {
    "en": {
        "offer_title": "Compare proposals", "btn_offers": "Compare proposals",
        "offer_loading": "Loading proposals…", "offer_empty": "No proposals yet. Open this screen again later.",
        "offer_error_network": "The network is unavailable. Please try again.",
        "offer_session_expired": "This session expired. Open the mini app again from the bot.",
        "offer_retry": "Try again", "offer_view_brokers": "By broker", "offer_view_compare": "Compare",
        "offer_pill_brokers": "Brokers", "offer_pill_homes": "Homes", "offer_pill_contacted": "Selected",
        "offer_section_hint": "Select any brokers you would like to contact.",
        "offer_block_meta": "{n} homes · from {price}", "offer_fit": "Fit {x}/5", "offer_per_month": "per month",
        "offer_row_home": "Home", "offer_row_broker": "Broker", "offer_row_price": "Price/month",
        "offer_row_fit": "Fit", "offer_row_area": "Area", "offer_row_size": "Size",
        "offer_row_rooms": "Beds · baths", "offer_row_deposit": "Deposit",
        "offer_row_furnishing": "Furnishing", "offer_row_pets": "Pets",
        "offer_row_available": "Available", "offer_row_negotiate": "Negotiation",
        "offer_legend_best": "Best in this comparison", "offer_scroll_hint": "Swipe sideways to compare",
        "btn_contact_n": "Contact {n} brokers", "offer_confirm_title": "Confirm selection",
        "offer_confirm_body": "You selected these brokers:", "offer_confirm_send": "Confirm",
        "offer_confirm_cancel": "Cancel", "offer_intent_saved": "Your choice was recorded. The next step is to confirm a phone number to open contact; brokers have not been notified.",
        "offer_contacted_label": "Selected for contact", "offer_contact_hidden": "Contact details stay hidden at this step.",
        "btn_home_detail": "View home details", "btn_unselect": "Unselect {name}",
        "offer_gone_label": "already rented", "offer_locked_closed": "This request is closed and is view only.",
        "offer_locked_expired": "This request expired and is view only.", "offer_avail_now": "Available now",
        "offer_avail_from": "Available from {date}", "offer_avail_unknown": "Availability unknown",
        "offer_deposit_months": "{n} months", "offer_rooms": "{beds} beds · {baths} baths",
        "offer_studio": "Studio", "offer_broker_fallback": "TrueNest broker",
        "offer_broker_unavailable": "This broker no longer has an available home. Your selection was kept.",
        "offer_cheaper": "Another broker has a price {gap} lower; you can negotiate.",
        "offer_cheaper_short": "Negotiate by {gap}",
        "offer_no_photo": "No photo", "offer_title_bedrooms": "{beds}BR",
        "offer_row_amenities": "Amenities", "offer_row_floor": "Floor", "offer_row_direction": "Direction",
        "offer_row_fee": "Management fee", "offer_row_electric": "Electricity", "offer_row_water": "Water",
        "offer_crit_price": "Price", "offer_crit_bedrooms": "Bedrooms", "offer_crit_area": "Area",
        "offer_crit_property_type": "Property type", "offer_crit_move_in": "Move-in", "offer_crit_pets": "Pets",
        "offer_state_ask": "needs confirmation", "offer_state_miss": "does not match",
    },
    "vi": {
        "offer_title": "So sánh đề xuất", "btn_offers": "So sánh đề xuất",
        "offer_loading": "Đang tải đề xuất…", "offer_empty": "Chưa có đề xuất nào. Mở lại màn này sau nhé.",
        "offer_error_network": "Mạng đang gián đoạn. Vui lòng thử lại.",
        "offer_session_expired": "Phiên đã hết hạn. Hãy mở lại ứng dụng nhỏ từ bot.",
        "offer_retry": "Thử lại", "offer_view_brokers": "Theo môi giới", "offer_view_compare": "So sánh",
        "offer_pill_brokers": "Môi giới", "offer_pill_homes": "Căn", "offer_pill_contacted": "Đã chọn",
        "offer_section_hint": "Chọn những môi giới bạn muốn liên hệ.",
        "offer_block_meta": "{n} căn · từ {price}", "offer_fit": "Khớp {x}/5", "offer_per_month": "mỗi tháng",
        "offer_row_home": "Căn", "offer_row_broker": "Môi giới", "offer_row_price": "Giá/tháng",
        "offer_row_fit": "Khớp", "offer_row_area": "Khu", "offer_row_size": "Diện tích",
        "offer_row_rooms": "PN · WC", "offer_row_deposit": "Cọc", "offer_row_furnishing": "Nội thất",
        "offer_row_pets": "Thú cưng", "offer_row_available": "Trống từ", "offer_row_negotiate": "Thương lượng",
        "offer_legend_best": "Tốt nhất trong so sánh", "offer_scroll_hint": "Vuốt ngang để so sánh",
        "btn_contact_n": "Liên hệ {n} môi giới", "offer_confirm_title": "Xác nhận lựa chọn",
        "offer_confirm_body": "Bạn đã chọn những môi giới sau:", "offer_confirm_send": "Xác nhận",
        "offer_confirm_cancel": "Huỷ", "offer_intent_saved": "Đã ghi lại lựa chọn của bạn. Bước tiếp theo là xác nhận số điện thoại để mở liên hệ; môi giới chưa nhận được thông báo nào.",
        "offer_contacted_label": "Đã chọn liên hệ", "offer_contact_hidden": "Thông tin liên hệ vẫn được ẩn ở bước này.",
        "btn_home_detail": "Xem chi tiết căn", "btn_unselect": "Bỏ chọn {name}",
        "offer_gone_label": "đã cho thuê", "offer_locked_closed": "Nhu cầu này đã đóng và chỉ có thể xem.",
        "offer_locked_expired": "Nhu cầu này đã hết hạn và chỉ có thể xem.", "offer_avail_now": "Trống ngay",
        "offer_avail_from": "Trống từ {date}", "offer_avail_unknown": "Chưa rõ ngày trống",
        "offer_deposit_months": "{n} tháng", "offer_rooms": "{beds} PN · {baths} WC",
        "offer_studio": "Studio", "offer_broker_fallback": "Môi giới TrueNest",
        "offer_broker_unavailable": "Môi giới này không còn căn trống. Lựa chọn của bạn vẫn được giữ.",
        "offer_cheaper": "Có môi giới đang đăng giá thấp hơn {gap}; bạn có thể thương lượng.",
        "offer_cheaper_short": "Thương lượng giảm {gap}",
        "offer_no_photo": "Chưa có ảnh", "offer_title_bedrooms": "{beds}PN",
        "offer_row_amenities": "Tiện ích", "offer_row_floor": "Tầng", "offer_row_direction": "Hướng",
        "offer_row_fee": "Phí quản lý", "offer_row_electric": "Điện", "offer_row_water": "Nước",
        "offer_crit_price": "Giá", "offer_crit_bedrooms": "Phòng ngủ", "offer_crit_area": "Khu vực",
        "offer_crit_property_type": "Loại nhà", "offer_crit_move_in": "Ngày vào ở", "offer_crit_pets": "Thú cưng",
        "offer_state_ask": "phải hỏi", "offer_state_miss": "chưa khớp",
    },
    "ru": {
        "offer_title": "Сравнить предложения", "btn_offers": "Сравнить предложения",
        "offer_loading": "Загрузка предложений…", "offer_empty": "Предложений пока нет. Откройте экран позже.",
        "offer_error_network": "Нет соединения. Попробуйте снова.", "offer_session_expired": "Сеанс истёк. Откройте мини-приложение из бота снова.",
        "offer_retry": "Повторить", "offer_view_brokers": "По риелторам", "offer_view_compare": "Сравнение",
        "offer_pill_brokers": "Риелторы", "offer_pill_homes": "Объекты", "offer_pill_contacted": "Выбрано",
        "offer_section_hint": "Выберите риелторов для связи.", "offer_block_meta": "{n} объектов · от {price}",
        "offer_fit": "Совпадение {x}/5", "offer_per_month": "в месяц", "offer_row_home": "Объект",
        "offer_row_broker": "Риелтор", "offer_row_price": "Цена/месяц", "offer_row_fit": "Совпадение",
        "offer_row_area": "Район", "offer_row_size": "Площадь", "offer_row_rooms": "Спальни · ванные",
        "offer_row_deposit": "Депозит", "offer_row_furnishing": "Мебель", "offer_row_pets": "Питомцы",
        "offer_row_available": "Свободно", "offer_row_negotiate": "Торг", "offer_legend_best": "Лучшее в сравнении",
        "offer_scroll_hint": "Проведите вбок для сравнения", "btn_contact_n": "Связаться: {n}",
        "offer_confirm_title": "Подтвердить выбор", "offer_confirm_body": "Вы выбрали этих риелторов:",
        "offer_confirm_send": "Подтвердить", "offer_confirm_cancel": "Отмена",
        "offer_intent_saved": "Ваш выбор записан. Следующий шаг — подтвердить номер телефона для открытия контактов; риелторы пока не уведомлены.",
        "offer_contacted_label": "Выбран для контакта", "offer_contact_hidden": "Контакты на этом шаге скрыты.",
        "btn_home_detail": "Подробнее об объекте", "btn_unselect": "Убрать {name}", "offer_gone_label": "уже сдано",
        "offer_locked_closed": "Запрос закрыт и доступен только для просмотра.", "offer_locked_expired": "Срок запроса истёк; доступен только просмотр.",
        "offer_avail_now": "Свободно сейчас", "offer_avail_from": "Свободно с {date}", "offer_avail_unknown": "Дата неизвестна",
        "offer_deposit_months": "{n} мес.", "offer_rooms": "Спальни: {beds} · ванные: {baths}", "offer_studio": "Студия",
        "offer_broker_fallback": "Риелтор TrueNest", "offer_broker_unavailable": "У этого риелтора больше нет свободных объектов. Ваш выбор сохранён.",
        "offer_cheaper": "У другого риелтора цена ниже на {gap}; можно торговаться.",
        "offer_cheaper_short": "Дешевле на {gap}",
        "offer_no_photo": "Нет фото", "offer_title_bedrooms": "{beds} сп.",
        "offer_row_amenities": "Удобства", "offer_row_floor": "Этаж", "offer_row_direction": "Направление",
        "offer_row_fee": "Плата за управление", "offer_row_electric": "Электричество", "offer_row_water": "Вода",
        "offer_crit_price": "Цена", "offer_crit_bedrooms": "Спальни", "offer_crit_area": "Район",
        "offer_crit_property_type": "Тип жилья", "offer_crit_move_in": "Дата заселения", "offer_crit_pets": "Питомцы",
        "offer_state_ask": "нужно уточнить", "offer_state_miss": "не подходит",
    },
    "zh": {
        "offer_title": "比较提案", "btn_offers": "比较提案", "offer_loading": "正在加载提案…",
        "offer_empty": "暂时没有提案，请稍后再打开。", "offer_error_network": "网络不可用，请重试。",
        "offer_session_expired": "会话已过期，请从机器人重新打开小程序。", "offer_retry": "重试",
        "offer_view_brokers": "按经纪人", "offer_view_compare": "比较", "offer_pill_brokers": "经纪人",
        "offer_pill_homes": "房源", "offer_pill_contacted": "已选择", "offer_section_hint": "请选择想联系的经纪人。",
        "offer_block_meta": "{n} 套 · {price} 起", "offer_fit": "匹配 {x}/5", "offer_per_month": "每月",
        "offer_row_home": "房源", "offer_row_broker": "经纪人", "offer_row_price": "月租", "offer_row_fit": "匹配",
        "offer_row_area": "区域", "offer_row_size": "面积", "offer_row_rooms": "卧室 · 卫生间", "offer_row_deposit": "押金",
        "offer_row_furnishing": "家具", "offer_row_pets": "宠物", "offer_row_available": "可入住",
        "offer_row_negotiate": "议价", "offer_legend_best": "本次比较最佳", "offer_scroll_hint": "左右滑动比较",
        "btn_contact_n": "联系 {n} 位经纪人", "offer_confirm_title": "确认选择", "offer_confirm_body": "您选择了以下经纪人：",
        "offer_confirm_send": "确认", "offer_confirm_cancel": "取消", "offer_intent_saved": "您的选择已记录。下一步是确认电话号码以开放联系；经纪人尚未收到通知。",
        "offer_contacted_label": "已选择联系", "offer_contact_hidden": "此步骤仍隐藏联系方式。", "btn_home_detail": "查看房源详情",
        "btn_unselect": "取消选择 {name}", "offer_gone_label": "已出租", "offer_locked_closed": "该需求已关闭，仅可查看。",
        "offer_locked_expired": "该需求已过期，仅可查看。", "offer_avail_now": "现在可入住", "offer_avail_from": "{date} 起可入住",
        "offer_avail_unknown": "入住日期未知", "offer_deposit_months": "{n} 个月", "offer_rooms": "{beds} 卧 · {baths} 卫",
        "offer_studio": "开间", "offer_broker_fallback": "TrueNest 经纪人",
        "offer_broker_unavailable": "该经纪人已没有可租房源，您的选择仍会保留。",
        "offer_cheaper": "另一位经纪人的价格低 {gap}，您可以议价。",
        "offer_cheaper_short": "便宜 {gap}",
        "offer_no_photo": "暂无照片", "offer_title_bedrooms": "{beds}室",
        "offer_row_amenities": "设施", "offer_row_floor": "楼层", "offer_row_direction": "朝向",
        "offer_row_fee": "管理费", "offer_row_electric": "电费", "offer_row_water": "水费",
        "offer_crit_price": "价格", "offer_crit_bedrooms": "卧室", "offer_crit_area": "区域",
        "offer_crit_property_type": "房屋类型", "offer_crit_move_in": "入住日期", "offer_crit_pets": "宠物",
        "offer_state_ask": "需要确认", "offer_state_miss": "不匹配",
    },
    "ko": {
        "offer_title": "제안 비교", "btn_offers": "제안 비교", "offer_loading": "제안을 불러오는 중…",
        "offer_empty": "아직 제안이 없습니다. 나중에 다시 열어 주세요.", "offer_error_network": "네트워크에 연결할 수 없습니다. 다시 시도해 주세요.",
        "offer_session_expired": "세션이 만료되었습니다. 봇에서 미니 앱을 다시 열어 주세요.", "offer_retry": "다시 시도",
        "offer_view_brokers": "중개인별", "offer_view_compare": "비교", "offer_pill_brokers": "중개인",
        "offer_pill_homes": "매물", "offer_pill_contacted": "선택됨", "offer_section_hint": "연락할 중개인을 선택하세요.",
        "offer_block_meta": "{n}개 · {price}부터", "offer_fit": "일치 {x}/5", "offer_per_month": "월",
        "offer_row_home": "매물", "offer_row_broker": "중개인", "offer_row_price": "월세", "offer_row_fit": "일치",
        "offer_row_area": "지역", "offer_row_size": "면적", "offer_row_rooms": "침실 · 욕실", "offer_row_deposit": "보증금",
        "offer_row_furnishing": "가구", "offer_row_pets": "반려동물", "offer_row_available": "입주 가능",
        "offer_row_negotiate": "협상", "offer_legend_best": "비교 중 최고", "offer_scroll_hint": "옆으로 밀어 비교하세요",
        "btn_contact_n": "중개인 {n}명 연락", "offer_confirm_title": "선택 확인", "offer_confirm_body": "다음 중개인을 선택했습니다:",
        "offer_confirm_send": "확인", "offer_confirm_cancel": "취소", "offer_intent_saved": "선택을 기록했습니다. 다음 단계는 연락처 공개를 위한 전화번호 확인이며, 중개인에게는 아직 알림이 가지 않았습니다.",
        "offer_contacted_label": "연락 대상으로 선택", "offer_contact_hidden": "이 단계에서는 연락처가 계속 숨겨집니다.",
        "btn_home_detail": "매물 상세 보기", "btn_unselect": "{name} 선택 해제", "offer_gone_label": "임대 완료",
        "offer_locked_closed": "닫힌 요청으로 보기만 가능합니다.", "offer_locked_expired": "만료된 요청으로 보기만 가능합니다.",
        "offer_avail_now": "즉시 입주", "offer_avail_from": "{date}부터 입주", "offer_avail_unknown": "입주일 미정",
        "offer_deposit_months": "{n}개월", "offer_rooms": "침실 {beds} · 욕실 {baths}", "offer_studio": "원룸",
        "offer_broker_fallback": "TrueNest 중개인", "offer_broker_unavailable": "이 중개인에게 더 이상 가능한 매물이 없습니다. 선택은 유지됩니다.",
        "offer_cheaper": "다른 중개인의 가격이 {gap} 낮아 협상할 수 있습니다.",
        "offer_cheaper_short": "{gap} 더 저렴함",
        "offer_no_photo": "사진 없음", "offer_title_bedrooms": "침실 {beds}개",
        "offer_row_amenities": "편의시설", "offer_row_floor": "층", "offer_row_direction": "방향",
        "offer_row_fee": "관리비", "offer_row_electric": "전기", "offer_row_water": "수도",
        "offer_crit_price": "가격", "offer_crit_bedrooms": "침실", "offer_crit_area": "지역",
        "offer_crit_property_type": "주택 유형", "offer_crit_move_in": "입주일", "offer_crit_pets": "반려동물",
        "offer_state_ask": "확인 필요", "offer_state_miss": "조건 불일치",
    },
}
for _lang, _translations in _OFFER_TRANSLATIONS.items():
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

PUBLIC_MINIAPP_TEXT_KINDS = (
    "edit_loading", "edit_error_network", "edit_session_expired",
    "edit_empty", "edit_retry", "edit_title",
    "offer_title", "offer_loading", "offer_empty", "offer_error_network",
    "offer_session_expired", "offer_retry",
)


def public_miniapp_texts(lang):
    """Public, database-free bootstrap copy shared by renter mini-app screens."""
    language = lang if lang in ("vi", "en", "ru", "zh", "ko") else "en"
    target = {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[language]
    return {key: target[key] for key in PUBLIC_MINIAPP_TEXT_KINDS}

_TEXT = {"vi": _VI, "en": _EN, "ru": _RU, "zh": _ZH, "ko": _KO}

_MONEY_FORMATS = {
    "vi": ("{n} triệu", "{n} triệu"),
    "en": ("{n} million VND", "{n} million"),
    "ru": ("{n} млн VND", "{n} млн"),
    "zh": ("{n}万越南盾", "{n}万"),
    "ko": ("{n}만 동", "{n}만"),
}


def money(million, lang, short=False):
    if million is None:
        return "—"
    try:
        value = Decimal(str(million))
    except (InvalidOperation, ValueError):
        return "—"
    if not value.is_finite():
        return "—"
    if lang in ("zh", "ko"):
        value *= 100
    number = format(value, "f")
    if "." in number:
        number = number.rstrip("0").rstrip(".")
    if lang in ("vi", "ru"):
        number = number.replace(".", ",")
    formats = _MONEY_FORMATS.get(lang, _MONEY_FORMATS["en"])
    return formats[1 if short else 0].format(n=number)


def offer_block_meta(count, lang, price):
    """Format the broker home count, including Russian singular and paucal forms."""
    if lang == "ru":
        mod100, mod10 = count % 100, count % 10
        if mod10 == 1 and mod100 != 11:
            noun = "объект"
        elif mod10 in (2, 3, 4) and mod100 not in (12, 13, 14):
            noun = "объекта"
        else:
            noun = "объектов"
        return f"{count} {noun} · от {price}"
    return get("offer_block_meta", lang, n=count, price=price)


def get(kind, lang, **slots):
    if kind not in KINDS:
        raise KeyError(kind)
    template = _TEXT.get(lang, _EN)[kind]
    safe = {name: html.escape(str(value)) for name, value in slots.items()}
    defaults = {name: "—" for name in SLOTS_EXAMPLE}
    defaults.update(safe)
    return template.format_map(defaults)


def edit_note_kind(miniapp_edit=False):
    return "edit_note_miniapp" if miniapp_edit else "edit_note_temp"
