"""All customer-visible renter-bot sentences, in five languages."""
import html
from decimal import Decimal, InvalidOperation
from core.ru_plural import ru_form


def renter_address(*, capital=False):
    """Vietnamese address used by customer-visible renter copy."""
    return "Bạn" if capital else "bạn"


KINDS = tuple((
    "greeting choose_lang mode_prompt ask_text ask_budget ask_bedrooms ask_area "
    "summary summary_extra summary_lease saved already_open open_need_first cannot_answer limit_7d my_request none_open request_code "
    "close_confirm close_confirm_viewing closed "
    "already_closed not_yours draft_expired stale not_text cancelled_draft "
    "nothing_to_cancel edit_prompt bad_value error_generic "
    "request_more_done request_more_unavailable "
    "ai_limit edit_note_temp edit_note_miniapp btn_post btn_edit btn_cancel btn_close "
    "btn_close_yes btn_close_no btn_studio btn_mode_text btn_mode_ask btn_done unit_million"
).split())

EDIT_KINDS = tuple((
    "edit_title btn_edit_request btn_edit_save btn_edit_saving edit_saved edit_no_change "
    "edit_loading edit_empty edit_error_network edit_session_expired edit_confirm_discard "
    "edit_limit_reached edit_locked_closed edit_locked_expired edit_locked_chosen edit_locked_sent "
    "edit_invalid edit_edits_left edit_unlimited edit_field_min_price edit_field_max_price edit_field_bedrooms "
    "edit_field_areas edit_field_property_type edit_field_move_in "
    "edit_field_pets edit_field_excluded_areas edit_pets_yes edit_pets_no edit_err_required "
    "edit_err_out_of_range edit_err_price_range edit_err_unknown_area edit_err_overlap_area "
    "edit_err_past_date edit_err_bad_date edit_err_bad_value edit_err_unknown_field edit_notice_proposer_head"
    " edit_days_left edit_retry edit_property_any edit_property_apartment edit_property_commercial"
    " edit_property_house edit_property_room edit_property_studio edit_property_villa"
    " edit_bedroom_studio edit_bedroom_4plus edit_form_save_failed edit_form_error_generic"
).split())
OFFER_KINDS = tuple((
    "offer_title btn_offers btn_request_more offer_loading offer_empty offer_error_network offer_session_expired offer_retry "
    "offer_view_brokers offer_view_compare offer_pill_brokers offer_pill_homes offer_pill_contacted "
    "offer_section_hint offer_block_meta offer_fit offer_per_month offer_row_home offer_row_broker "
    "offer_row_price offer_row_fit offer_row_area offer_row_size offer_row_rooms offer_row_deposit "
    "offer_row_furnishing offer_row_pets offer_row_available offer_row_negotiate offer_legend_best "
    "offer_scroll_hint offer_confirm_title offer_confirm_body offer_confirm_send "
    "offer_confirm_cancel offer_intent_saved offer_contacted_label offer_contact_hidden btn_home_detail "
    "btn_unselect offer_gone_label offer_locked_closed offer_locked_expired offer_avail_now "
    "offer_avail_from offer_avail_unknown offer_deposit_months offer_rooms offer_studio "
    "offer_broker_fallback offer_broker_unavailable offer_home_unavailable offer_cheaper offer_cheaper_short offer_no_photo offer_title_bedrooms "
    "offer_row_amenities offer_row_floor offer_row_direction offer_row_fee offer_row_electric offer_row_water "
    "offer_crit_price offer_crit_bedrooms offer_crit_area offer_crit_property_type offer_crit_move_in offer_crit_pets "
    "offer_crit_amenity offer_crit_view offer_crit_foreigner_ok offer_crit_ev offer_crit_lease "
    "offer_state_ask offer_state_miss"
).split())
SCHEDULE_KINDS = tuple((
    "btn_schedule_n schedule_empty schedule_back schedule_locked schedule_title schedule_summary "
    "schedule_summary_counts schedule_home_one schedule_home_many schedule_broker_one schedule_broker_many "
    "schedule_contact schedule_open_hours schedule_loading schedule_session schedule_error schedule_error_context schedule_retry "
    "schedule_send schedule_contact_placeholder schedule_share_phone schedule_band_morning "
    "schedule_band_afternoon schedule_band_evening pick_empty pick_title pick_loading pick_session "
    "pick_not_found pick_retry pick_decline pick_decline_confirm pick_confirm "
    "notice_proposals notice_round_full notice_no_offer notice_nudge notice_expired notice_booked notice_declined "
    "notice_broker_silent notice_slots_gone notice_viewing_changed notice_viewing_cancelled schedule_book_other "
    "pick_closed pick_error_confirm pick_error_decline schedule_error_contact schedule_error_no_broker "
    "schedule_error_send schedule_rebook_limit schedule_cancel_booking schedule_cancel_confirm offer_viewing_pending "
    "offer_viewing_booked offer_viewing_declined "
    "schedule_subtitle schedule_today schedule_hours_picked schedule_legend_selected schedule_legend_partial schedule_legend_locked "
    "schedule_contact_note schedule_telegram_account channel_phone channel_zalo channel_whatsapp channel_telegram "
    "pick_subtitle pick_homes_section pick_privacy_note pick_times_section pick_available_count "
    "pick_legend_selected pick_legend_busy pick_photo_alt "
    "contacts_title contacts_head contacts_count contacts_phone_note contacts_newest contacts_received "
    "contacts_viewing contacts_active contacts_pending contacts_cancelled contacts_viewed contacts_past contacts_closed contacts_kept contacts_reopened "
    "contacts_hint contacts_empty_title contacts_empty_body contacts_error_title contacts_error_body contacts_retry "
    "contacts_session_title contacts_session_body contacts_close contacts_link btn_contacts schedule_share_note "
    "contacts_removed contacts_ended keep_ask keep_yes keep_no keep_title keep_gone keep_empty"
).split())
PREP_KINDS = tuple((
    "prep_evening_one prep_evening_many prep_evening_item prep_questions_head "
    "prep_q1 prep_q2 prep_q3 prep_q4 prep_q5 prep_q6 prep_q7 "
    "prep_soon_head prep_c1 prep_c2 prep_c3 prep_c4 "
    "prep_view_schedule prep_show_questions prep_tips_line"
).split())
DEBRIEF_KINDS = tuple((
    "debrief_verdict_liked debrief_verdict_disliked debrief_verdict_may_close debrief_verdict_not_viewed "
    "debrief_tag_as_photos debrief_tag_bright debrief_tag_quiet debrief_tag_broker_helpful "
    "debrief_tag_noisy debrief_tag_damp debrief_tag_overpriced "
    "debrief_reason_broker_moved debrief_reason_already_rented debrief_reason_renter_busy debrief_reason_other "
    "debrief_minus_prefix debrief_ask debrief_optional debrief_why debrief_remind debrief_done "
    "debrief_next debrief_note debrief_more debrief_stop debrief_reply debrief_empty debrief_thanks debrief_door"
    " debrief_session_expired_title debrief_session_expired_body debrief_load_error_title"
    " debrief_load_error_body debrief_save_error_title debrief_save_error_body debrief_empty_body"
    " debrief_done_count debrief_finish"
).split())
KINDS = KINDS + EDIT_KINDS + OFFER_KINDS + SCHEDULE_KINDS + DEBRIEF_KINDS + PREP_KINDS
KINDS = KINDS + ("btn_open_request", "btn_schedule")       # UX-FIX Q3: app doors under typed replies

SLOTS_EXAMPLE = {"budget": "15", "bedrooms": "2", "area": "Sơn Trà",
                 "move_in": "01/11", "days": "7", "n": "5", "left": "2",
                 "at": "14:00 04/11", "broker": "Lan Anh", "date": "04/11",
                 "verdict": "Ưng",
                 "used": "1", "field": "x", "min": "5", "x": "4",
                 "gap": "0,5 triệu", "date": "01/11", "beds": "2",
                 "baths": "2", "name": "Linh", "price": "11 triệu",
                  "homes": "2BR My An", "time": "10:00", "code": "abc123",
                  "details": "09:00 05/11 · Linh"}
SLOTS_EXAMPLE.update({"handle": "@ann_rent", "channel": "Zalo",
                      "times": "04/11 13:00", "contact": "@ann_rent"})

_EN = {
    "greeting": "Hello! TrueNest's renter service is free. Contact details go only to the agent you choose.",
    "choose_lang": "Choose your language / Chọn ngôn ngữ / Выберите язык / 选择语言 / 언어를 선택하세요",
    "mode_prompt": "How would you like to create your rental request?",
    "ask_text": "Write your full rental request in one message. The more detail, the closer the homes we send. For example: \"2-bedroom apartment in Son Tra, up to 15 million, fully furnished, move in early January, 12-month lease, I have a small dog, near the beach, quiet.\"",
    "ask_budget": "What is your maximum monthly budget?",
    "ask_bedrooms": "Which bedroom options work for you? Choose one or more, then tap Done.",
    "ask_area": "TrueNest currently has listings only in Da Nang. Which districts work for you? Choose one or more, then tap Done.",
    "summary": "Please confirm: budget {budget}; bedrooms {bedrooms}; area {area}; move-in {move_in}.",
    "summary_extra": "Also noted: {extras}.", "summary_lease": "lease {n} months",
    "saved": "Your rental request has been saved.",
    "already_open": "You already have an open request: budget {budget}, bedrooms {bedrooms}, area {area}.",
    "open_need_first": "You already have an open request. To search for something else, close this one first.",
    "cannot_answer": "I cannot answer this question yet. I can take your rental request, show offers and book viewings with agents. Send /my to see your open request.",
    "limit_7d": "You have reached the limit of 3 requests in 7 days.",
    "my_request": "Your open request: budget {budget}, bedrooms {bedrooms}, area {area}. Days left: {days}.",
    "none_open": "You have no open rental request.",
    "request_code": "Request code: <code>{code}</code>",
    "close_confirm": "Do you want to close this rental request?",
    "close_confirm_viewing": "The following confirmed viewing will also be cancelled:\n{details}",
    "closed": "The rental request is closed.", "already_closed": "This request is already closed.",
    "not_yours": "This rental request is not yours.",
    "draft_expired": "This draft expired. Please start again.",
    "stale": "This button is no longer active.",
    "not_text": "Please send a text message.",
    "cancelled_draft": "Your draft was cancelled.", "nothing_to_cancel": "There is no draft to cancel.",
    "edit_prompt": "Write the complete replacement request.",
    "bad_value": "Please choose a valid option.", "error_generic": "Something went wrong. Please try again.",
    "ai_limit": "The smart reader limit was reached; I used the standard reader.",
    "edit_note_temp": "Please finalise it now. To change it later, close it and create a new request (maximum 3 in 7 days).",
    "edit_note_miniapp": "Please finalise it now. You can edit it later in the mini app.",
    "btn_post": "Confirm", "btn_edit": "Rewrite", "btn_cancel": "Cancel", "btn_close": "Close request",
    "btn_close_yes": "Yes, close", "btn_close_no": "No, keep", "btn_studio": "Studio",
    "btn_mode_text": "Write my request", "btn_mode_ask": "Answer questions", "btn_done": "Done", "unit_million": "million",
}

_VI = {
    "greeting": "Xin chào! TrueNest miễn phí cho người đi thuê. Số điện thoại của [[you]] chỉ được chia sẻ sau khi môi giới xác nhận giờ xem.",
    "choose_lang": "Chọn ngôn ngữ / English / Русский / 中文 / 한국어",
    "mode_prompt": "[[You]] muốn tạo nhu cầu thuê bằng cách nào?", "ask_text": "[[You]] hãy viết đầy đủ nhu cầu thuê trong một tin nhắn. Càng chi tiết, căn gửi tới càng sát. Ví dụ: \"Căn hộ 2PN ở Sơn Trà, tối đa 15 triệu, đủ nội thất, vào ở đầu tháng 1, thuê 12 tháng, có nuôi chó nhỏ, gần biển, yên tĩnh.\"",
    "ask_budget": "Ngân sách thuê tối đa mỗi tháng của [[you]] là bao nhiêu?", "ask_bedrooms": "[[You]] chấp nhận những lựa chọn phòng ngủ nào? Chọn rồi bấm Xong.",
    "ask_area": "TrueNest hiện chỉ có tin nhà tại Đà Nẵng. [[You]] chấp nhận khu vực nào? Chọn một hoặc nhiều khu vực rồi bấm Xong.",
    "summary": "[[You]] xác nhận nhé: ngân sách {budget}; phòng ngủ {bedrooms}; khu vực {area}; ngày vào {move_in}.",
    "summary_extra": "Đã ghi thêm: {extras}.", "summary_lease": "thuê {n} tháng",
    "saved": "Nhu cầu thuê của [[you]] đã được lưu.", "already_open": "[[You]] đang có nhu cầu mở: ngân sách {budget}, phòng ngủ {bedrooms}, khu vực {area}.",
    "open_need_first": "[[You]] đang có một nhu cầu mở. Muốn tìm căn khác, [[you]] hãy đóng nhu cầu này trước.",
    "cannot_answer": "Mình chưa trả lời được câu hỏi này. Mình có thể ghi nhu cầu thuê, hiện đề xuất và đặt lịch xem với môi giới. [[You]] gửi /my để xem nhu cầu đang mở.",
    "limit_7d": "[[You]] đã đạt giới hạn 3 nhu cầu trong 7 ngày.", "my_request": "Nhu cầu đang mở: ngân sách {budget}, phòng ngủ {bedrooms}, khu vực {area}. Còn {days} ngày.",
    "none_open": "[[You]] chưa có nhu cầu thuê đang mở.", "request_code": "Mã nhu cầu: <code>{code}</code>",
    "close_confirm": "[[You]] có muốn đóng nhu cầu thuê này không?",
    "close_confirm_viewing": "Lịch xem đã chốt sau đây cũng sẽ bị hủy:\n{details}",
    "closed": "Nhu cầu thuê đã được đóng.", "already_closed": "Nhu cầu này đã đóng rồi.", "not_yours": "Nhu cầu thuê này không thuộc về [[you]].",
    "draft_expired": "Bản nháp đã hết hạn. [[You]] hãy bắt đầu lại.", "stale": "Nút này không còn hiệu lực.", "not_text": "[[You]] vui lòng gửi tin nhắn chữ.",
    "cancelled_draft": "Bản nháp của [[you]] đã được hủy.", "nothing_to_cancel": "[[You]] không có bản nháp để hủy.",
    "edit_prompt": "[[You]] hãy viết lại toàn bộ nhu cầu thay thế.", "bad_value": "[[You]] vui lòng chọn giá trị hợp lệ.", "error_generic": "Có lỗi xảy ra. [[You]] vui lòng thử lại.",
    "ai_limit": "Đã hết lượt đọc thông minh; mình dùng bộ đọc tiêu chuẩn.",
    "edit_note_temp": "[[You]] nên chốt nội dung ngay. Muốn đổi sau này, hãy đóng và tạo nhu cầu mới (tối đa 3 nhu cầu trong 7 ngày).",
    "edit_note_miniapp": "[[You]] nên chốt nội dung ngay. Sau này [[you]] có thể sửa trong ứng dụng nhỏ.",
    "btn_post": "Xác nhận", "btn_edit": "Viết lại", "btn_cancel": "Hủy bỏ", "btn_close": "Đóng nhu cầu",
    "btn_close_yes": "Đồng ý đóng", "btn_close_no": "Giữ lại", "btn_studio": "Studio", "btn_mode_text": "Tự viết nhu cầu",
    "money_unit_tr": "tr", "money_unit_k": "k",
    "btn_mode_ask": "Trả lời câu hỏi", "btn_done": "Xong", "unit_million": "triệu",
}
_you = "bạn"


def _renter_vi(value):
    """Apply the renter address-word rule to approved Vietnamese copy."""
    return value.replace("[[You]]", _you.capitalize()).replace("[[you]]", _you)


_VI = {kind: _renter_vi(value) for kind, value in _VI.items()}

_RU = {
    "greeting": "Здравствуйте! Сервис аренды TrueNest бесплатный. Контакты получит только выбранный вами риелтор.",
    "choose_lang": _VI["choose_lang"], "mode_prompt": "Как вы хотите создать запрос на аренду?", "ask_text": "Опишите все пожелания по аренде одним сообщением. Чем больше деталей, тем точнее будут варианты. Например: \"Квартира с 2 спальнями в Сон Тра, до 15 миллионов, полностью меблированная, въезд в начале января, аренда на 12 месяцев, у меня маленькая собака, рядом с пляжем, тихо.\"",
    "ask_budget": "Каков ваш максимальный бюджет в месяц?", "ask_bedrooms": "Какие варианты количества спален подходят? Выберите один или несколько, затем нажмите «Готово».",
    "ask_area": "Сейчас у TrueNest есть объявления только в Дананге. Какие районы подходят? Выберите один или несколько, затем нажмите «Готово».", "summary": "Подтвердите: бюджет {budget}; спальни {bedrooms}; район {area}; въезд {move_in}.", "summary_extra": "Также учтено: {extras}.", "summary_lease": "аренда {n} мес.",
    "saved": "Ваш запрос на аренду сохранён.", "already_open": "У вас уже открыт запрос: бюджет {budget}, спальни {bedrooms}, район {area}.",
    "limit_7d": "Достигнут лимит: 3 запроса за 7 дней.", "my_request": "Ваш запрос: бюджет {budget}, спальни {bedrooms}, район {area}. Осталось дней: {days}.",
    "none_open": "У вас нет открытого запроса.", "request_code": "Код запроса: <code>{code}</code>",
    "open_need_first": "У вас уже есть открытый запрос. Чтобы искать другое жильё, сначала закройте его.",
    "cannot_answer": "Я пока не могу ответить на этот вопрос. Я могу записать ваш запрос на аренду, показать предложения и назначить просмотры с риелторами. Отправьте /my, чтобы увидеть открытый запрос.",
    "close_confirm": "Закрыть этот запрос на аренду?", "closed": "Запрос закрыт.",
    "close_confirm_viewing": "Следующий подтверждённый просмотр также будет отменён:\n{details}",
    "already_closed": "Этот запрос уже закрыт.", "not_yours": "Этот запрос не ваш.", "draft_expired": "Черновик истёк. Начните снова.",
    "stale": "Эта кнопка больше не действует.", "not_text": "Отправьте текстовое сообщение.", "cancelled_draft": "Черновик отменён.",
    "nothing_to_cancel": "Нет черновика для отмены.", "edit_prompt": "Напишите полный новый запрос.", "bad_value": "Выберите допустимый вариант.",
    "error_generic": "Произошла ошибка. Попробуйте снова.",
    "ai_limit": "Лимит умного чтения исчерпан; использован обычный разбор.",
    "edit_note_temp": "Завершите запрос сейчас. Если позже вы захотите его изменить, закройте его и создайте новый (не более 3 за 7 дней).", "edit_note_miniapp": "Завершите запрос сейчас. Позже запрос можно изменить в мини-приложении.",
    "btn_post": "Подтвердить", "btn_edit": "Переписать", "btn_cancel": "Отменить", "btn_close": "Закрыть запрос", "btn_close_yes": "Да, закрыть",
    "btn_close_no": "Нет, оставить", "btn_studio": "Студия", "btn_mode_text": "Написать запрос", "btn_mode_ask": "Ответить на вопросы", "btn_done": "Готово", "unit_million": "млн",
}

_ZH = {
    "greeting": "您好！TrueNest 租房服务免费。联系方式只会提供给您选择的经纪人。", "choose_lang": _VI["choose_lang"],
    "mode_prompt": "您想怎样创建租房需求？", "ask_text": "请用一条消息写下完整的租房需求。细节越多，我们推荐的房源越合适。例如：\"山茶郡两居室公寓，最高 1500 万越南盾，家具齐全，一月初入住，租期 12 个月，我有一只小狗，靠近海滩，环境安静。\"", "ask_budget": "您的每月最高预算是多少？",
    "ask_bedrooms": "哪些卧室数量可以接受？请选择一个或多个，然后点击完成。", "ask_area": "TrueNest 目前仅在岘港有房源。哪些区域可以接受？请选择一个或多个，然后点击完成。",
    "summary": "请确认：预算 {budget}；卧室 {bedrooms}；区域 {area}；入住 {move_in}。", "summary_extra": "另外已记录：{extras}。", "summary_lease": "租期 {n} 个月", "saved": "您的租房需求已保存。",
    "already_open": "您已有进行中的需求：预算 {budget}，卧室 {bedrooms}，区域 {area}。", "limit_7d": "您已达到七天三个需求的上限。",
    "my_request": "您的需求：预算 {budget}，卧室 {bedrooms}，区域 {area}。还剩 {days} 天。", "none_open": "您目前没有进行中的租房需求。",
    "request_code": "需求代码：<code>{code}</code>",
    "open_need_first": "您已有一个进行中的需求。若要寻找其他房源，请先关闭当前需求。",
    "cannot_answer": "我暂时无法回答这个问题。我可以记录您的租房需求、展示房源建议，并与经纪人预约看房。发送 /my 可查看进行中的需求。",
    "close_confirm": "确定关闭这个租房需求吗？", "closed": "租房需求已关闭。", "already_closed": "这个需求已经关闭。", "not_yours": "这个租房需求不属于您。",
    "close_confirm_viewing": "以下已确认的看房也会被取消：\n{details}",
    "draft_expired": "草稿已过期，请重新开始。", "stale": "这个按钮已经失效。", "not_text": "请发送文字消息。", "cancelled_draft": "草稿已取消。",
    "nothing_to_cancel": "没有可以取消的草稿。", "edit_prompt": "请写下完整的新需求。", "bad_value": "请选择有效选项。", "error_generic": "发生错误，请重试。",
    "ai_limit": "智能读取次数已用完，现使用标准读取。",
    "edit_note_temp": "请现在确认完整内容。以后要修改，请关闭并新建需求（七天最多三个）。", "edit_note_miniapp": "请现在确认完整内容，以后可在小程序修改。",
    "btn_post": "确认", "btn_edit": "重新填写", "btn_cancel": "取消操作", "btn_close": "关闭需求", "btn_close_yes": "确认关闭", "btn_close_no": "继续保留",
    "btn_studio": "单间公寓", "btn_mode_text": "写下需求", "btn_mode_ask": "回答问题", "btn_done": "完成选择", "unit_million": "百万",
}

_KO = {
    "greeting": "안녕하세요! TrueNest 임대 서비스는 무료입니다. 연락처는 고객님이 선택한 중개인에게만 전달됩니다.", "choose_lang": _VI["choose_lang"],
    "mode_prompt": "임대 요청을 어떻게 작성하시겠어요?", "ask_text": "원하는 임대 조건을 한 메시지에 모두 적어 주세요. 자세할수록 더 잘 맞는 집을 보내 드릴 수 있어요. 예: \"선짜의 침실 2개 아파트, 최대 1500만 동, 가구 완비, 1월 초 입주, 12개월 임대, 작은 개를 키움, 해변 근처, 조용한 곳.\"", "ask_budget": "월 최대 예산은 얼마인가요?",
    "ask_bedrooms": "가능한 침실 수를 하나 이상 선택한 다음 완료를 눌러 주세요.", "ask_area": "TrueNest는 현재 다낭에만 매물이 있습니다. 가능한 지역을 하나 이상 선택한 다음 완료를 눌러 주세요.",
    "summary": "확인해 주세요: 예산 {budget}; 침실 {bedrooms}; 지역 {area}; 입주 {move_in}.", "summary_extra": "추가로 기록됨: {extras}.", "summary_lease": "임대 {n}개월", "saved": "임대 요청이 저장되었습니다.",
    "already_open": "이미 진행 중인 요청이 있습니다: 예산 {budget}, 침실 {bedrooms}, 지역 {area}.", "limit_7d": "7일 동안 요청 3개 한도에 도달했습니다.",
    "my_request": "진행 중인 요청: 예산 {budget}, 침실 {bedrooms}, 지역 {area}. {days}일 남았습니다.", "none_open": "진행 중인 임대 요청이 없습니다.",
    "request_code": "요청 코드: <code>{code}</code>",
    "open_need_first": "이미 진행 중인 요청이 있습니다. 다른 집을 찾으려면 먼저 이 요청을 닫아 주세요.",
    "cannot_answer": "아직 이 질문에는 답할 수 없습니다. 임대 요청을 접수하고, 제안을 보여 드리고, 중개인과 방문 일정을 잡아 드릴 수 있습니다. 진행 중인 요청은 /my로 확인해 주세요.",
    "close_confirm": "이 임대 요청을 닫을까요?", "closed": "임대 요청을 닫았습니다.", "already_closed": "이미 닫힌 요청입니다.", "not_yours": "고객님의 요청이 아닙니다.",
    "close_confirm_viewing": "다음 확정된 방문 일정도 취소됩니다:\n{details}",
    "draft_expired": "초안이 만료되었습니다. 다시 시작해 주세요.", "stale": "더 이상 사용할 수 없는 버튼입니다.", "not_text": "문자 메시지를 보내 주세요.",
    "cancelled_draft": "초안을 취소했습니다.", "nothing_to_cancel": "취소할 초안이 없습니다.", "edit_prompt": "새 요청 전체를 다시 적어 주세요.",
    "bad_value": "올바른 항목을 선택해 주세요.", "error_generic": "오류가 발생했습니다. 다시 시도해 주세요.",
    "ai_limit": "스마트 읽기 한도를 모두 사용해 기본 읽기를 적용했습니다.",
    "edit_note_temp": "지금 내용을 확정해 주세요. 나중에 바꾸려면 닫고 새 요청을 만드세요(7일에 최대 3개).", "edit_note_miniapp": "지금 내용을 확정해 주세요. 나중에 미니 앱에서 수정할 수 있습니다.",
    "btn_post": "확인하기", "btn_edit": "다시 쓰기", "btn_cancel": "취소하기", "btn_close": "요청 닫기", "btn_close_yes": "네, 닫기", "btn_close_no": "아니요, 유지",
    "btn_studio": "원룸", "btn_mode_text": "요청 작성", "btn_mode_ask": "질문에 답하기", "btn_done": "선택 완료", "unit_million": "백만",
}

_EDIT_EN = {
    "edit_title": "Edit rental request", "btn_edit_request": "Edit request", "btn_edit_save": "Save changes",
    "btn_edit_saving": "Saving...", "edit_saved": "Your changes were saved.", "edit_no_change": "Nothing changed.",
    "edit_loading": "Loading your request...", "edit_empty": "This request is unavailable.",
    "edit_error_network": "The network is unavailable. Please try again.",
    "edit_session_expired": "This session expired. Open the mini app again from the bot.",
    "edit_confirm_discard": "Discard unsaved changes?", "edit_limit_reached": "You used all three edits. To make other changes, close this request and create a new one.",
    "edit_locked_closed": "This request is closed.", "edit_locked_expired": "This request expired.",
    "edit_locked_chosen": "This request is locked after choosing an agent.", "edit_locked_sent": "This request is locked after you sent your viewing times. Agents are confirming them.",
    "edit_invalid": "Please correct the highlighted fields.", "edit_edits_left": "Edits left: {left} ({used} used)",
    "edit_unlimited": "Unlimited edits",
    "edit_field_min_price": "Minimum budget", "edit_field_max_price": "Maximum budget",
    "edit_field_bedrooms": "Bedrooms", "edit_field_areas": "Areas", "edit_field_property_type": "Property type",
    "edit_field_move_in": "Move-in date",
    "edit_field_pets": "Pets", "edit_field_excluded_areas": "Excluded areas",
    "edit_pets_yes": "I have a pet", "edit_pets_no": "No pets", "edit_err_required": "This field is required.",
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
        "edit_days_left": "Days left: {days}", "edit_retry": "Try again",
        "edit_property_any": "Any type", "edit_property_apartment": "Apartment",
        "edit_property_commercial": "Commercial space", "edit_property_house": "House",
        "edit_property_room": "Room", "edit_property_studio": "Studio",
        "edit_property_villa": "Villa", "edit_bedroom_studio": "Studio",
        "edit_bedroom_4plus": "4+",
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
        "edit_locked_chosen": "Nhu cầu đã khóa sau khi bạn chọn môi giới.", "edit_locked_sent": "Nhu cầu đã khóa sau khi bạn gửi giờ xem. Môi giới đang xác nhận.",
        "edit_invalid": "Vui lòng sửa các mục được đánh dấu.",
        "edit_edits_left": "Còn {left} lượt sửa (đã dùng {used})",
        "edit_unlimited": "Sửa không giới hạn",
        "edit_field_min_price": "Ngân sách tối thiểu", "edit_field_max_price": "Ngân sách tối đa",
        "edit_field_bedrooms": "Phòng ngủ", "edit_field_areas": "Khu vực",
        "edit_field_property_type": "Loại nhà", "edit_field_move_in": "Ngày vào ở",
        "edit_field_pets": "Thú cưng",
        "edit_field_excluded_areas": "Khu vực không muốn",
        "edit_pets_yes": "Tôi có thú cưng", "edit_pets_no": "Không có",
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
        "edit_bedroom_4plus": "4+",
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
        "edit_locked_chosen": "После выбора риелтора запрос заблокирован.", "edit_locked_sent": "После отправки времени просмотра запрос заблокирован. Риелторы подтверждают его.",
        "edit_invalid": "Исправьте отмеченные поля.",
        "edit_edits_left": "Осталось изменений: {left} (использовано: {used})",
        "edit_unlimited": "Неограниченное число изменений",
        "edit_field_min_price": "Минимальный бюджет", "edit_field_max_price": "Максимальный бюджет",
        "edit_field_bedrooms": "Спальни", "edit_field_areas": "Районы",
        "edit_field_property_type": "Тип жилья", "edit_field_move_in": "Дата въезда",
        "edit_field_pets": "Питомцы",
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
        "edit_bedroom_4plus": "4+",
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
        "edit_locked_chosen": "选择经纪人后，需求已锁定。", "edit_locked_sent": "发送看房时间后，需求已锁定，经纪人正在确认。",
        "edit_invalid": "请修改标记的项目。", "edit_edits_left": "剩余 {left} 次（已用 {used} 次）",
        "edit_unlimited": "无限次修改",
        "edit_field_min_price": "最低预算", "edit_field_max_price": "最高预算",
        "edit_field_bedrooms": "卧室", "edit_field_areas": "区域", "edit_field_property_type": "房屋类型",
        "edit_field_move_in": "入住日期",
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
        "edit_bedroom_studio": "开间", "edit_bedroom_4plus": "4+",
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
        "edit_locked_chosen": "중개인을 선택한 뒤 요청이 잠겼습니다.", "edit_locked_sent": "방문 시간을 보낸 뒤 요청이 잠겼습니다. 중개인이 확인 중입니다.",
        "edit_invalid": "표시된 항목을 수정해 주세요.", "edit_edits_left": "{left}회 남음({used}회 사용)",
        "edit_unlimited": "수정 횟수 무제한",
        "edit_field_min_price": "최소 예산", "edit_field_max_price": "최대 예산",
        "edit_field_bedrooms": "침실", "edit_field_areas": "지역", "edit_field_property_type": "주택 유형",
        "edit_field_move_in": "입주일",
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
        "edit_bedroom_studio": "원룸", "edit_bedroom_4plus": "4+",
        "edit_form_save_failed": "저장하지 못했습니다", "edit_form_error_generic": "다시 시도해 주세요.",
    },
}
for _lang, _translations in _EDIT_TRANSLATIONS.items():
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

# RENTERINTAKE A (03/12): confirmation, optional move-in step and the three new edit groups.
_INTAKE_KINDS = tuple((
    "summary_furn_full summary_furn_basic summary_furn_empty summary_min_price "
    "ask_move_in btn_mi_this btn_mi_next btn_mi_later btn_mi_unsure "
    "edit_field_lease edit_lease_3 edit_lease_6 edit_lease_12 "
    "edit_field_furnishing edit_furn_full edit_furn_basic edit_furn_empty "
    "edit_field_wants edit_wants_sub edit_wants_hint "
    "summary_chip_lease12 summary_chip_furn"
    " edit_multi_hint edit_more edit_less"
).split())
_INTAKE_WANT_KINDS = tuple("edit_want_" + key for key in (
    "near_beach", "quiet", "no_construction", "no_mold", "near_amenities",
    "private_kitchen", "workspace", "car", "private_bath"))
KINDS = KINDS + _INTAKE_KINDS + _INTAKE_WANT_KINDS
EDIT_KINDS = EDIT_KINDS + tuple(kind for kind in _INTAKE_KINDS if kind.startswith("edit_")) + _INTAKE_WANT_KINDS
_INTAKE_TRANSLATIONS = {
    "en": {
        "summary_furn_full": "fully furnished", "summary_furn_basic": "basic furniture",
        "summary_furn_empty": "unfurnished", "summary_min_price": "from {X}",
        "ask_move_in": "When would you like to move in?", "btn_mi_this": "This month",
        "btn_mi_next": "Next month", "btn_mi_later": "Later", "btn_mi_unsure": "Not sure",
        "edit_field_lease": "Lease length", "edit_lease_3": "Under 6 months",
        "edit_lease_6": "6–11 months", "edit_lease_12": "12 months or more",
        "edit_field_furnishing": "Furnishing", "edit_furn_full": "Fully furnished",
        "edit_furn_basic": "Basic", "edit_furn_empty": "Unfurnished is fine",
        "edit_field_wants": "Also important to you",
        "edit_wants_sub": "When a home fits, its agent is asked whether it meets these. Tap to add or remove.",
        "edit_wants_hint": "choose any", "summary_chip_lease12": "12+ months", "summary_chip_furn": "Furnished",
        "edit_multi_hint": "pick several", "edit_more": "Show more", "edit_less": "Show less",
    },
    "vi": {
        "summary_furn_full": "đủ nội thất", "summary_furn_basic": "nội thất cơ bản",
        "summary_furn_empty": "nhà trống", "summary_min_price": "từ {X}",
        "ask_move_in": "[[You]] muốn vào ở khi nào?", "btn_mi_this": "Trong tháng này",
        "btn_mi_next": "Tháng sau", "btn_mi_later": "Sau nữa", "btn_mi_unsure": "Chưa rõ",
        "edit_field_lease": "Thời hạn thuê", "edit_lease_3": "Dưới 6 tháng",
        "edit_lease_6": "6–11 tháng", "edit_lease_12": "Từ 12 tháng",
        "edit_field_furnishing": "Nội thất", "edit_furn_full": "Đủ nội thất",
        "edit_furn_basic": "Cơ bản", "edit_furn_empty": "Không cần",
        "edit_field_wants": "Mong muốn thêm",
        "edit_wants_sub": "Khi có căn hợp, môi giới sẽ được hỏi căn có đáp ứng không. Chạm để thêm hoặc bỏ.",
        "edit_wants_hint": "chọn nhiều", "summary_chip_lease12": "12 tháng+", "summary_chip_furn": "Đủ nội thất",
        "edit_multi_hint": "chọn nhiều", "edit_more": "Xem thêm", "edit_less": "Thu gọn",
    },
    "ru": {
        "summary_furn_full": "полностью меблировано", "summary_furn_basic": "базовая мебель",
        "summary_furn_empty": "без мебели", "summary_min_price": "от {X}",
        "ask_move_in": "Когда вы хотите въехать?", "btn_mi_this": "В этом месяце",
        "btn_mi_next": "В следующем месяце", "btn_mi_later": "Позже", "btn_mi_unsure": "Пока не знаю",
        "edit_field_lease": "Срок аренды", "edit_lease_3": "Менее 6 месяцев",
        "edit_lease_6": "6–11 месяцев", "edit_lease_12": "От 12 месяцев",
        "edit_field_furnishing": "Меблировка", "edit_furn_full": "Полностью меблировано",
        "edit_furn_basic": "Базовая", "edit_furn_empty": "Можно без мебели",
        "edit_field_wants": "Что ещё важно",
        "edit_wants_sub": "Когда найдётся подходящее жильё, риелтора спросят, отвечает ли оно этим пожеланиям. Нажмите, чтобы добавить или убрать.",
        "edit_wants_hint": "можно несколько", "summary_chip_lease12": "12+ месяцев", "summary_chip_furn": "Полная меблировка",
        "edit_multi_hint": "можно несколько", "edit_more": "Показать ещё", "edit_less": "Свернуть",
    },
    "zh": {
        "summary_furn_full": "家具齐全", "summary_furn_basic": "基础家具", "summary_furn_empty": "无家具",
        "summary_min_price": "{X} 起", "ask_move_in": "您想什么时候入住？", "btn_mi_this": "本月",
        "btn_mi_next": "下个月", "btn_mi_later": "更晚", "btn_mi_unsure": "还不确定",
        "edit_field_lease": "租期", "edit_lease_3": "少于 6 个月", "edit_lease_6": "6–11 个月",
        "edit_lease_12": "至少 12 个月", "edit_field_furnishing": "家具",
        "edit_furn_full": "家具齐全", "edit_furn_basic": "基础家具", "edit_furn_empty": "无家具也可以",
        "edit_field_wants": "其他重要需求",
        "edit_wants_sub": "找到合适房源后，我们会询问经纪人该房源是否满足这些需求。点击即可添加或取消。",
        "edit_wants_hint": "可多选", "summary_chip_lease12": "12 个月以上", "summary_chip_furn": "家具齐全",
        "edit_multi_hint": "可多选", "edit_more": "查看更多", "edit_less": "收起",
    },
    "ko": {
        "summary_furn_full": "가구 완비", "summary_furn_basic": "기본 가구", "summary_furn_empty": "가구 없음",
        "summary_min_price": "{X}부터", "ask_move_in": "언제 입주하고 싶으세요?", "btn_mi_this": "이번 달",
        "btn_mi_next": "다음 달", "btn_mi_later": "그 이후", "btn_mi_unsure": "아직 모름",
        "edit_field_lease": "임대 기간", "edit_lease_3": "6개월 미만", "edit_lease_6": "6–11개월",
        "edit_lease_12": "12개월 이상", "edit_field_furnishing": "가구",
        "edit_furn_full": "가구 완비", "edit_furn_basic": "기본", "edit_furn_empty": "가구 없어도 됨",
        "edit_field_wants": "추가로 중요한 조건",
        "edit_wants_sub": "조건에 맞는 집이 나오면 중개인에게 이 요청을 충족하는지 확인합니다. 눌러서 추가하거나 빼세요.",
        "edit_wants_hint": "복수 선택", "summary_chip_lease12": "12개월 이상", "summary_chip_furn": "가구 완비",
        "edit_multi_hint": "복수 선택", "edit_more": "더 보기", "edit_less": "접기",
    },
}
from db import softreq as _softreq
for _lang, _translations in _INTAKE_TRANSLATIONS.items():
    labels = {"en": _softreq.LABEL_EN, "vi": _softreq.LABEL_VI, "ru": _softreq.LABEL_RU,
              "zh": _softreq.LABEL_ZH, "ko": _softreq.LABEL_KO}[_lang]
    _translations.update({"edit_want_" + key: labels[key] for key in _softreq.KEYS})
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

_OFFER_TRANSLATIONS = {
    "en": {
        "offer_title": "Compare offers", "btn_offers": "Compare offers",
        "offer_loading": "Loading offers…", "offer_empty": "No offers yet. Open this screen again later.",
        "offer_error_network": "The network is unavailable. Please try again.",
        "offer_session_expired": "This session expired. Open the mini app again from the bot.",
        "offer_retry": "Try again", "offer_view_brokers": "By agent", "offer_view_compare": "Compare",
        "offer_pill_brokers": "Agents", "offer_pill_homes": "Homes", "offer_pill_contacted": "Selected",
        "offer_section_hint": "Select any agents you would like to contact.",
        "offer_block_meta": "Homes: {n} · from {price}", "offer_fit": "Fit {x}/5", "offer_per_month": "per month",
        "offer_row_home": "Home", "offer_row_broker": "Agent", "offer_row_price": "Price/month",
        "offer_row_fit": "Fit", "offer_row_area": "Area", "offer_row_size": "Size",
        "offer_row_rooms": "Beds · baths", "offer_row_deposit": "Deposit",
        "offer_row_furnishing": "Furnishing", "offer_row_pets": "Pets",
        "offer_row_available": "Available", "offer_row_negotiate": "Room to negotiate",
        "offer_legend_best": "Best in this comparison", "offer_scroll_hint": "Swipe sideways to compare",
        "offer_confirm_title": "Confirm selection",
        "offer_confirm_body": "You selected these agents:", "offer_confirm_send": "Confirm",
        "offer_confirm_cancel": "Cancel", "offer_intent_saved": "Your choice was recorded. The next step is to confirm your phone number to share your contact; no agent has been notified yet.",
        "offer_contacted_label": "Selected for contact", "offer_contact_hidden": "Contact details stay hidden at this step.",
        "btn_home_detail": "View home details", "btn_unselect": "Unselect {name}",
        "offer_gone_label": "already rented", "offer_locked_closed": "This request is closed and is view only.",
        "offer_locked_expired": "This request expired and is view only.", "offer_avail_now": "Available now",
        "offer_avail_from": "Available from {date}", "offer_avail_unknown": "Availability unknown",
        "offer_deposit_months": "{n} mo", "offer_rooms": "{beds} beds · {baths} baths",
        "offer_studio": "Studio", "offer_broker_fallback": "TrueNest agent",
        "offer_broker_unavailable": "This agent no longer has an available home. Your selection was kept.",
        "offer_home_unavailable": "This home is no longer available. Your selection was kept.",
        "offer_cheaper": "Another agent lists it {gap} cheaper; you can negotiate.",
        "offer_cheaper_short": "Negotiate {gap} off",
        "offer_no_photo": "No photo", "offer_title_bedrooms": "{beds}BR",
        "offer_row_amenities": "Amenities", "offer_row_floor": "Floor", "offer_row_direction": "Direction",
        "offer_row_fee": "Management fee", "offer_row_electric": "Electricity", "offer_row_water": "Water",
        "offer_crit_price": "Price", "offer_crit_bedrooms": "Bedrooms", "offer_crit_area": "Area",
        "offer_crit_property_type": "Property type", "offer_crit_move_in": "Move-in", "offer_crit_pets": "Pets",
        "offer_crit_amenity": "Amenities", "offer_crit_view": "View", "offer_crit_foreigner_ok": "Foreign tenants", "offer_crit_ev": "EV", "offer_crit_lease": "Lease term",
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
        "offer_confirm_title": "Xác nhận lựa chọn",
        "offer_confirm_body": "Bạn đã chọn những môi giới sau:", "offer_confirm_send": "Xác nhận",
        "offer_confirm_cancel": "Hủy", "offer_intent_saved": "Đã ghi lại lựa chọn của bạn. Bước tiếp theo là xác nhận số điện thoại để mở liên hệ; môi giới chưa nhận được thông báo nào.",
        "offer_contacted_label": "Đã chọn liên hệ", "offer_contact_hidden": "Thông tin liên hệ vẫn được ẩn ở bước này.",
        "btn_home_detail": "Xem chi tiết căn", "btn_unselect": "Bỏ chọn {name}",
        "offer_gone_label": "đã cho thuê", "offer_locked_closed": "Nhu cầu này đã đóng và chỉ có thể xem.",
        "offer_locked_expired": "Nhu cầu này đã hết hạn và chỉ có thể xem.", "offer_avail_now": "Trống ngay",
        "offer_avail_from": "Trống từ {date}", "offer_avail_unknown": "Chưa rõ ngày trống",
        "offer_deposit_months": "{n} tháng", "offer_rooms": "{beds} PN · {baths} WC",
        "offer_studio": "Studio", "offer_broker_fallback": "Môi giới TrueNest",
        "offer_broker_unavailable": "Môi giới này không còn căn trống. Lựa chọn của bạn vẫn được giữ.",
        "offer_home_unavailable": "Căn này không còn trống. Lựa chọn của bạn vẫn được giữ.",
        "offer_cheaper": "Có môi giới đang đăng giá thấp hơn {gap}; bạn có thể thương lượng.",
        "offer_cheaper_short": "Thương lượng giảm {gap}",
        "offer_no_photo": "Chưa có ảnh", "offer_title_bedrooms": "{beds}PN",
        "offer_row_amenities": "Tiện ích", "offer_row_floor": "Tầng", "offer_row_direction": "Hướng",
        "offer_row_fee": "Phí quản lý", "offer_row_electric": "Điện", "offer_row_water": "Nước",
        "offer_crit_price": "Giá", "offer_crit_bedrooms": "Phòng ngủ", "offer_crit_area": "Khu vực",
        "offer_crit_property_type": "Loại nhà", "offer_crit_move_in": "Ngày vào ở", "offer_crit_pets": "Thú cưng",
        "offer_crit_amenity": "Tiện ích", "offer_crit_view": "Tầm nhìn", "offer_crit_foreigner_ok": "Khách nước ngoài", "offer_crit_ev": "Xe điện", "offer_crit_lease": "Thời hạn thuê",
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
        "offer_scroll_hint": "Проведите вбок для сравнения",
        "offer_confirm_title": "Подтвердить выбор", "offer_confirm_body": "Вы выбрали этих риелторов:",
        "offer_confirm_send": "Подтвердить", "offer_confirm_cancel": "Отмена",
        "offer_intent_saved": "Ваш выбор записан. Следующий шаг — подтвердить номер телефона для открытия контактов; риелторы пока не уведомлены.",
        "offer_contacted_label": "Выбран для контакта", "offer_contact_hidden": "Контакты на этом шаге скрыты.",
        "btn_home_detail": "Подробнее об объекте", "btn_unselect": "Убрать {name}", "offer_gone_label": "уже сдано",
        "offer_locked_closed": "Запрос закрыт и доступен только для просмотра.", "offer_locked_expired": "Срок запроса истёк; доступен только просмотр.",
        "offer_avail_now": "Свободно сейчас", "offer_avail_from": "Свободно с {date}", "offer_avail_unknown": "Дата неизвестна",
        "offer_deposit_months": "{n} мес.", "offer_rooms": "Спальни: {beds} · ванные: {baths}", "offer_studio": "Студия",
        "offer_broker_fallback": "Риелтор TrueNest", "offer_broker_unavailable": "У этого риелтора больше нет свободных объектов. Ваш выбор сохранён.",
        "offer_home_unavailable": "Этот объект больше недоступен. Ваш выбор сохранён.",
        "offer_cheaper": "У другого риелтора цена ниже на {gap}; можно торговаться.",
        "offer_cheaper_short": "Дешевле на {gap}",
        "offer_no_photo": "Нет фото", "offer_title_bedrooms": "{beds} сп.",
        "offer_row_amenities": "Удобства", "offer_row_floor": "Этаж", "offer_row_direction": "Направление",
        "offer_row_fee": "Плата за управление", "offer_row_electric": "Электричество", "offer_row_water": "Вода",
        "offer_crit_price": "Цена", "offer_crit_bedrooms": "Спальни", "offer_crit_area": "Район",
        "offer_crit_property_type": "Тип жилья", "offer_crit_move_in": "Дата заселения", "offer_crit_pets": "Питомцы",
        "offer_crit_amenity": "Удобства", "offer_crit_view": "Вид", "offer_crit_foreigner_ok": "Иностранцы", "offer_crit_ev": "Электромобиль", "offer_crit_lease": "Срок аренды",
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
        "offer_confirm_title": "确认选择", "offer_confirm_body": "您选择了以下经纪人：",
        "offer_confirm_send": "确认", "offer_confirm_cancel": "取消", "offer_intent_saved": "您的选择已记录。下一步是确认电话号码以开放联系；经纪人尚未收到通知。",
        "offer_contacted_label": "已选择联系", "offer_contact_hidden": "此步骤仍隐藏联系方式。", "btn_home_detail": "查看房源详情",
        "btn_unselect": "取消选择 {name}", "offer_gone_label": "已出租", "offer_locked_closed": "该需求已关闭，仅可查看。",
        "offer_locked_expired": "该需求已过期，仅可查看。", "offer_avail_now": "现在可入住", "offer_avail_from": "{date} 起可入住",
        "offer_avail_unknown": "入住日期未知", "offer_deposit_months": "{n} 个月", "offer_rooms": "{beds} 卧 · {baths} 卫",
        "offer_studio": "开间", "offer_broker_fallback": "TrueNest 经纪人",
        "offer_broker_unavailable": "该经纪人已没有可租房源，您的选择仍会保留。",
        "offer_home_unavailable": "该房源已不可租，您的选择仍会保留。",
        "offer_cheaper": "另一位经纪人的价格低 {gap}，您可以议价。",
        "offer_cheaper_short": "便宜 {gap}",
        "offer_no_photo": "暂无照片", "offer_title_bedrooms": "{beds}室",
        "offer_row_amenities": "设施", "offer_row_floor": "楼层", "offer_row_direction": "朝向",
        "offer_row_fee": "管理费", "offer_row_electric": "电费", "offer_row_water": "水费",
        "offer_crit_price": "价格", "offer_crit_bedrooms": "卧室", "offer_crit_area": "区域",
        "offer_crit_property_type": "房屋类型", "offer_crit_move_in": "入住日期", "offer_crit_pets": "宠物",
        "offer_crit_amenity": "设施", "offer_crit_view": "景观", "offer_crit_foreigner_ok": "外国租客", "offer_crit_ev": "电动车", "offer_crit_lease": "租期",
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
        "offer_confirm_title": "선택 확인", "offer_confirm_body": "다음 중개인을 선택했습니다:",
        "offer_confirm_send": "확인", "offer_confirm_cancel": "취소", "offer_intent_saved": "선택을 기록했습니다. 다음 단계는 연락처 공개를 위한 전화번호 확인이며, 중개인에게는 아직 알림이 가지 않았습니다.",
        "offer_contacted_label": "연락 대상으로 선택", "offer_contact_hidden": "이 단계에서는 연락처가 계속 숨겨집니다.",
        "btn_home_detail": "매물 상세 보기", "btn_unselect": "{name} 선택 해제", "offer_gone_label": "임대 완료",
        "offer_locked_closed": "닫힌 요청으로 보기만 가능합니다.", "offer_locked_expired": "만료된 요청으로 보기만 가능합니다.",
        "offer_avail_now": "즉시 입주", "offer_avail_from": "{date}부터 입주", "offer_avail_unknown": "입주일 미정",
        "offer_deposit_months": "{n}개월", "offer_rooms": "침실 {beds} · 욕실 {baths}", "offer_studio": "원룸",
        "offer_broker_fallback": "TrueNest 중개인", "offer_broker_unavailable": "이 중개인에게 더 이상 가능한 매물이 없습니다. 선택은 유지됩니다.",
        "offer_home_unavailable": "이 매물은 더 이상 이용할 수 없습니다. 선택은 유지됩니다.",
        "offer_cheaper": "다른 중개인의 가격이 {gap} 낮아 협상할 수 있습니다.",
        "offer_cheaper_short": "{gap} 더 저렴함",
        "offer_no_photo": "사진 없음", "offer_title_bedrooms": "침실 {beds}개",
        "offer_row_amenities": "편의시설", "offer_row_floor": "층", "offer_row_direction": "방향",
        "offer_row_fee": "관리비", "offer_row_electric": "전기", "offer_row_water": "수도",
        "offer_crit_price": "가격", "offer_crit_bedrooms": "침실", "offer_crit_area": "지역",
        "offer_crit_property_type": "주택 유형", "offer_crit_move_in": "입주일", "offer_crit_pets": "반려동물",
        "offer_crit_amenity": "편의시설", "offer_crit_view": "전망", "offer_crit_foreigner_ok": "외국인 입주", "offer_crit_ev": "전기차", "offer_crit_lease": "임대 기간",
        "offer_state_ask": "확인 필요", "offer_state_miss": "조건 불일치",
    },
}
for _lang, _translations in _OFFER_TRANSLATIONS.items():
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

_SCHEDULE_TRANSLATIONS = {
    "en": {
        "btn_schedule_n": "Book viewings ({n})", "schedule_empty": "No homes selected.",
        "schedule_back": "Back to comparison", "schedule_locked": "This request is locked.",
        "schedule_title": "Choose available times", "schedule_summary": "Homes: {n} · Agents: {x}",
        "schedule_summary_counts": "{homes} from {brokers}", "schedule_home_one": "{n} home",
        "schedule_home_many": "{n} homes", "schedule_broker_one": "{n} agent", "schedule_broker_many": "{n} agents",
        "schedule_contact": "Contact", "schedule_open_hours": "Open hours", "schedule_loading": "Loading…",
        "schedule_session": "This session expired.", "schedule_error": "Could not load.", "schedule_error_context": "viewing schedule", "schedule_retry": "Try again",
        "schedule_send": "Send available times", "schedule_contact_placeholder": "Contact details",
        "schedule_share_phone": "Use Telegram number", "schedule_band_morning": "Morning",
        "schedule_band_afternoon": "Afternoon", "schedule_band_evening": "Evening",
        "pick_empty": "No selectable times remain.", "pick_title": "The renter wants to view {n} of your homes",
        "pick_loading": "Loading…", "pick_session": "This session expired.", "pick_not_found": "Not found.",
        "pick_retry": "Try again", "pick_decline": "Decline", "pick_decline_confirm": "Decline this viewing?",
        "pick_confirm": "Confirm {date}", "notice_no_offer": "There are no new offers yet. You can edit your request.",
        "schedule_subtitle": "Choose every time that works. Agents will confirm one.", "schedule_today": "Today",
        "schedule_hours_picked": "hours picked", "schedule_legend_selected": "Selected", "schedule_legend_partial": "Some hours selected", "schedule_legend_locked": "Unavailable",
        "schedule_contact_note": "Agents only receive this contact after a viewing is confirmed.",
        "schedule_telegram_account": "We'll use {name} from your Telegram account.",
        "channel_phone": "Phone", "channel_zalo": "Zalo", "channel_whatsapp": "WhatsApp", "channel_telegram": "Telegram",
        "pick_subtitle": "Choose one of the renter's available times.", "pick_homes_section": "Homes to view",
        "pick_privacy_note": "Renter contact details stay private until a time is confirmed.", "pick_times_section": "Available times",
        "pick_available_count": "Open time slots: {n}", "pick_legend_selected": "Selected", "pick_legend_busy": "Unavailable",
        "pick_photo_alt": "Home photo",
        "contacts_title": "Who has your number", "contacts_head": "Who received your contact",
        "contacts_count": "agents received your contact", "contacts_phone_note": "Phone {phone} · shared when an agent confirms a time",
        "contacts_newest": "Newest first", "contacts_received": "Received {at}",
        "contacts_viewing": "{homes} · viewing {when} at {time}",
        "contacts_active": "Viewing active", "contacts_pending": "Waiting for a new time · contact kept",
        "contacts_cancelled": "Viewing cancelled", "contacts_viewed": "Viewed",
        "contacts_past": "Viewing time has passed", "contacts_closed": "Request closed",
        "contacts_kept": "contact kept", "contacts_reopened": "reopened {n} time(s)",
        "contacts_hint": "Cancelling a viewing does not revoke contact already revealed. This list is read-only.",
        "contacts_empty_title": "Nobody has your number yet", "contacts_empty_body": "An agent sees your contact only after confirming a viewing time with you. Once that happens, their name and the time will show here.",
        "contacts_error_title": "Could not load the list", "contacts_error_body": "Check your connection and try again. Your contact is unaffected.",
        "contacts_retry": "Try again", "contacts_session_title": "Session expired", "contacts_session_body": "Close this page and reopen it from the bot to see the list.",
        "contacts_close": "Close", "contacts_link": "Who has your number", "btn_contacts": "Who has your number",
        "schedule_share_note": "When an agent confirms a time, your contact {contact} is shared only with that person: {names}. Until then they cannot see it.",
    },
    "vi": {
        "btn_schedule_n": "Đặt lịch xem {n} căn", "schedule_empty": "Chưa chọn căn nào.",
        "schedule_back": "Về màn so sánh", "schedule_locked": "Yêu cầu đã khóa.",
        "schedule_title": "Bạn rảnh lúc nào?", "schedule_summary": "{n} căn của {x} môi giới",
        "schedule_summary_counts": "{homes} của {brokers}", "schedule_home_one": "{n} căn",
        "schedule_home_many": "{n} căn", "schedule_broker_one": "{n} môi giới", "schedule_broker_many": "{n} môi giới",
        "schedule_contact": "Liên hệ", "schedule_open_hours": "Mở giờ", "schedule_loading": "Đang tải…",
        "schedule_session": "Phiên đã hết.", "schedule_error": "Không tải được.", "schedule_error_context": "lịch xem", "schedule_retry": "Thử lại",
        "schedule_send": "Gửi lịch rảnh", "schedule_contact_placeholder": "Liên hệ",
        "schedule_share_phone": "Dùng số Telegram", "schedule_band_morning": "Sáng",
        "schedule_band_afternoon": "Chiều", "schedule_band_evening": "Tối",
        "pick_empty": "Không còn giờ chọn được.", "pick_title": "Khách muốn xem {n} căn của bạn",
        "pick_loading": "Đang tải…", "pick_session": "Phiên đã hết.", "pick_not_found": "Không tìm thấy.",
        "pick_retry": "Thử lại", "pick_decline": "Từ chối", "pick_decline_confirm": "Từ chối lịch xem này?",
        "pick_confirm": "Xác nhận {date}", "notice_no_offer": "Chưa có đề xuất mới. Bạn có thể sửa yêu cầu.",
        "schedule_subtitle": "Chọn tất cả giờ phù hợp. Môi giới sẽ xác nhận một giờ.", "schedule_today": "Hôm nay",
        "schedule_hours_picked": "giờ đã chọn", "schedule_legend_selected": "Đã chọn", "schedule_legend_partial": "Đã chọn một phần", "schedule_legend_locked": "Không thể chọn",
        "schedule_contact_note": "Môi giới chỉ nhận liên hệ này sau khi lịch xem được xác nhận.",
        "schedule_telegram_account": "Sẽ dùng liên hệ {name} từ tài khoản Telegram.",
        "channel_phone": "Số điện thoại", "channel_zalo": "Zalo", "channel_whatsapp": "WhatsApp", "channel_telegram": "Telegram",
        "pick_subtitle": "Chọn một giờ rảnh của khách thuê.", "pick_homes_section": "Căn sẽ xem",
        "pick_privacy_note": "Thông tin liên hệ của khách được giữ kín đến khi xác nhận giờ xem.", "pick_times_section": "Giờ rảnh",
        "pick_available_count": "Còn {n} giờ", "pick_legend_selected": "Đã chọn", "pick_legend_busy": "Không thể chọn",
        "pick_photo_alt": "Ảnh căn hộ",
        "contacts_title": "Ai có số của bạn", "contacts_head": "Ai đã nhận liên hệ",
        "contacts_count": "môi giới đã nhận liên hệ", "contacts_phone_note": "Số điện thoại {phone} · mở khi môi giới chốt giờ",
        "contacts_newest": "Mới nhất trước", "contacts_received": "Nhận lúc {at}",
        "contacts_viewing": "{homes} · xem {when} lúc {time}",
        "contacts_active": "Lịch còn hiệu lực", "contacts_pending": "Chờ chốt giờ mới · vẫn giữ liên hệ",
        "contacts_cancelled": "Lịch đã hủy", "contacts_viewed": "Đã xem",
        "contacts_past": "Đã qua giờ hẹn", "contacts_closed": "Nhu cầu đã đóng",
        "contacts_kept": "vẫn giữ liên hệ", "contacts_reopened": "mở lại lần {n}",
        "contacts_hint": "Hủy lịch hẹn không thu hồi liên hệ đã mở. Danh sách này chỉ để bạn xem, không cần làm gì.",
        "contacts_empty_title": "Chưa ai có số của bạn", "contacts_empty_body": "Môi giới chỉ thấy liên hệ sau khi chốt giờ xem nhà với bạn. Khi có, tên và thời điểm hiện ở đây.",
        "contacts_error_title": "Không tải được danh sách", "contacts_error_body": "Kiểm tra mạng rồi thử lại. Liên hệ của bạn không bị ảnh hưởng.",
        "contacts_retry": "Thử lại", "contacts_session_title": "Phiên đã hết hạn", "contacts_session_body": "Đóng rồi mở lại từ bot để xem danh sách.",
        "contacts_close": "Đóng", "contacts_link": "Ai có số của bạn", "btn_contacts": "Ai có số của bạn",
        "schedule_share_note": "Khi môi giới chốt giờ, số {contact} của bạn mở cho đúng người đó: {names}. Chưa chốt thì họ không thấy.",
    },
    "ru": {
        "btn_schedule_n": "Записаться на просмотр объектов: {n}", "schedule_empty": "Объекты не выбраны.",
        "schedule_back": "Вернуться к сравнению", "schedule_locked": "Запрос заблокирован.",
        "schedule_title": "Выберите свободное время", "schedule_summary": "Объектов: {n}, риелторов: {x}",
        "schedule_summary_counts": "{homes}, {brokers}", "schedule_home_one": "{n} объект",
        "schedule_home_many": "объектов: {n}", "schedule_broker_one": "{n} риелтор", "schedule_broker_many": "риелторов: {n}",
        "schedule_contact": "Контакт", "schedule_open_hours": "Открыть часы", "schedule_loading": "Загрузка…",
        "schedule_session": "Сеанс истёк.", "schedule_error": "Не удалось загрузить.", "schedule_error_context": "расписание просмотров", "schedule_retry": "Повторить",
        "schedule_send": "Отправить свободное время", "schedule_contact_placeholder": "Контактные данные",
        "schedule_share_phone": "Использовать номер Telegram", "schedule_band_morning": "Утро",
        "schedule_band_afternoon": "После обеда", "schedule_band_evening": "Вечер",
        "pick_empty": "Доступного времени не осталось.", "pick_title": "Арендатор хочет посмотреть {n} ваших объектов",
        "pick_loading": "Загрузка…", "pick_session": "Сеанс истёк.", "pick_not_found": "Не найдено.",
        "pick_retry": "Повторить", "pick_decline": "Отказаться", "pick_decline_confirm": "Отказаться от просмотра?",
        "pick_confirm": "Подтвердить {date}", "notice_no_offer": "Новых предложений пока нет. Вы можете изменить запрос.",
        "schedule_subtitle": "Выберите всё подходящее время. Риелтор подтвердит одно.", "schedule_today": "Сегодня",
        "schedule_hours_picked": "ч. выбрано", "schedule_legend_selected": "Выбрано", "schedule_legend_partial": "Выбрано частично", "schedule_legend_locked": "Недоступно",
        "schedule_contact_note": "Риелтор получит контакт только после подтверждения просмотра.",
        "schedule_telegram_account": "Будет использован контакт Telegram {name}.",
        "channel_phone": "Телефон", "channel_zalo": "Zalo", "channel_whatsapp": "WhatsApp", "channel_telegram": "Telegram",
        "pick_subtitle": "Выберите свободное время арендатора.", "pick_homes_section": "Объекты для просмотра",
        "pick_privacy_note": "Контакты арендатора скрыты до подтверждения времени.", "pick_times_section": "Свободное время",
        "pick_available_count": "Доступно: {n}", "pick_legend_selected": "Выбрано", "pick_legend_busy": "Недоступно",
        "pick_photo_alt": "Фото объекта",
        "contacts_title": "У кого есть ваш номер", "contacts_head": "Кто получил ваш контакт", "contacts_count": "риелторов получили контакт",
        "contacts_phone_note": "Контакт {phone} · открывается после подтверждения времени", "contacts_newest": "Сначала новые",
        "contacts_received": "Получен {at}", "contacts_viewing": "{homes} · просмотр {when} в {time}",
        "contacts_active": "Просмотр активен",
        "contacts_pending": "Ожидается новое время · контакт сохранён", "contacts_cancelled": "Просмотр отменён",
        "contacts_viewed": "Просмотрено", "contacts_past": "Время просмотра прошло", "contacts_closed": "Запрос закрыт", "contacts_kept": "контакт сохранён",
        "contacts_reopened": "открыто снова: {n}", "contacts_hint": "Отмена просмотра не отзывает уже открытый контакт. Список доступен только для чтения.",
        "contacts_empty_title": "Ваш номер пока ни у кого", "contacts_empty_body": "Риелтор увидит контакт только после подтверждения времени просмотра.",
        "contacts_error_title": "Не удалось загрузить список", "contacts_error_body": "Проверьте сеть и повторите. Контакт не изменён.",
        "contacts_retry": "Повторить", "contacts_session_title": "Сеанс истёк", "contacts_session_body": "Закройте и снова откройте из бота.",
        "contacts_close": "Закрыть", "contacts_link": "У кого есть ваш номер", "btn_contacts": "У кого есть ваш номер",
        "schedule_share_note": "Когда риелтор подтвердит время, ваш контакт {contact} увидит только этот человек: {names}. До подтверждения контакт скрыт.",
    },
    "zh": {
        "btn_schedule_n": "预约看 {n} 套房", "schedule_empty": "尚未选择房源。", "schedule_back": "返回比较",
        "schedule_locked": "该需求已锁定。", "schedule_title": "选择可用时间", "schedule_summary": "{n} 套房，{x} 位经纪人",
        "schedule_summary_counts": "{homes}，{brokers}", "schedule_home_one": "{n} 套房源",
        "schedule_home_many": "{n} 套房源", "schedule_broker_one": "{n} 位经纪人", "schedule_broker_many": "{n} 位经纪人",
        "schedule_contact": "联系方式", "schedule_open_hours": "展开时间", "schedule_loading": "正在加载…",
        "schedule_session": "会话已过期。", "schedule_error": "无法加载。", "schedule_error_context": "看房日程", "schedule_retry": "重试",
        "schedule_send": "发送可用时间", "schedule_contact_placeholder": "联系方式",
        "schedule_share_phone": "使用 Telegram 号码", "schedule_band_morning": "上午",
        "schedule_band_afternoon": "下午", "schedule_band_evening": "晚上",
        "pick_empty": "没有可选时间。", "pick_title": "租客想看您的 {n} 套房", "pick_loading": "正在加载…",
        "pick_session": "会话已过期。", "pick_not_found": "未找到。", "pick_retry": "重试",
        "pick_decline": "拒绝", "pick_decline_confirm": "拒绝本次看房？", "pick_confirm": "确认 {date}",
        "notice_no_offer": "目前还没有新房源，您可以修改需求。", "schedule_subtitle": "请选择所有合适时间，经纪人将确认其中一个。",
        "schedule_today": "今天", "schedule_hours_picked": "小时已选", "schedule_legend_selected": "已选择", "schedule_legend_partial": "部分已选择", "schedule_legend_locked": "不可选",
        "schedule_contact_note": "看房时间确认后，经纪人才会收到此联系方式。", "schedule_telegram_account": "将使用 Telegram 账号联系方式 {name}。", "channel_phone": "电话", "channel_zalo": "Zalo",
        "channel_whatsapp": "WhatsApp", "channel_telegram": "Telegram", "pick_subtitle": "请选择租客的一个可用时间。",
        "pick_homes_section": "待看房源", "pick_privacy_note": "确认时间前，租客联系方式会保持私密。", "pick_times_section": "可用时间",
        "pick_available_count": "{n} 个时间可选", "pick_legend_selected": "已选择", "pick_legend_busy": "不可选", "pick_photo_alt": "房源照片",
        "contacts_title": "谁有您的号码", "contacts_head": "谁收到了联系方式", "contacts_count": "位经纪人收到了联系方式",
        "contacts_phone_note": "联系方式 {phone} · 经纪人确认时间后显示", "contacts_newest": "最新优先", "contacts_received": "收到于 {at}",
        "contacts_viewing": "{homes} · {when} {time} 看房", "contacts_active": "看房仍有效", "contacts_pending": "等待新时间 · 联系方式仍保留",
        "contacts_cancelled": "看房已取消", "contacts_viewed": "已看房", "contacts_past": "看房时间已过", "contacts_closed": "需求已关闭",
        "contacts_kept": "仍保留联系方式", "contacts_reopened": "重新开启 {n} 次",
        "contacts_hint": "取消看房不会收回已经公开的联系方式。此列表仅供查看。", "contacts_empty_title": "还没有人获得您的号码",
        "contacts_empty_body": "经纪人只有在与您确认看房时间后才会看到联系方式。", "contacts_error_title": "无法加载列表",
        "contacts_error_body": "请检查网络后重试。您的联系方式不会受影响。", "contacts_retry": "重试", "contacts_session_title": "会话已过期",
        "contacts_session_body": "请关闭后从机器人重新打开。", "contacts_close": "关闭", "contacts_link": "谁有您的号码",
        "btn_contacts": "谁有您的号码", "schedule_share_note": "经纪人确认时间后，您的联系方式 {contact} 只会向该经纪人显示：{names}。确认前他们看不到。",
    },
    "ko": {
        "btn_schedule_n": "매물 {n}개 방문 예약", "schedule_empty": "선택한 매물이 없습니다.",
        "schedule_back": "비교 화면으로", "schedule_locked": "요청이 잠겼습니다.",
        "schedule_title": "가능한 시간 선택", "schedule_summary": "매물 {n}개 · 중개인 {x}명",
        "schedule_summary_counts": "{homes} · {brokers}", "schedule_home_one": "매물 {n}개",
        "schedule_home_many": "매물 {n}개", "schedule_broker_one": "중개인 {n}명", "schedule_broker_many": "중개인 {n}명",
        "schedule_contact": "연락처", "schedule_open_hours": "시간 열기", "schedule_loading": "불러오는 중…",
        "schedule_session": "세션이 만료되었습니다.", "schedule_error": "불러오지 못했습니다.", "schedule_error_context": "집 보기 일정", "schedule_retry": "다시 시도",
        "schedule_send": "가능 시간 보내기", "schedule_contact_placeholder": "연락처",
        "schedule_share_phone": "Telegram 번호 사용", "schedule_band_morning": "오전",
        "schedule_band_afternoon": "오후", "schedule_band_evening": "저녁",
        "pick_empty": "선택 가능한 시간이 없습니다.", "pick_title": "임차인이 회원님의 매물 {n}개를 보려고 합니다",
        "pick_loading": "불러오는 중…", "pick_session": "세션이 만료되었습니다.", "pick_not_found": "찾을 수 없습니다.",
        "pick_retry": "다시 시도", "pick_decline": "거절", "pick_decline_confirm": "이 방문을 거절할까요?",
        "pick_confirm": "{date} 확정", "notice_no_offer": "아직 새 제안이 없습니다. 요청을 수정할 수 있습니다.",
        "schedule_subtitle": "가능한 시간을 모두 선택하세요. 중개인이 한 시간을 확정합니다.", "schedule_today": "오늘",
        "schedule_hours_picked": "시간 선택됨", "schedule_legend_selected": "선택됨", "schedule_legend_partial": "일부 선택", "schedule_legend_locked": "선택 불가",
        "schedule_contact_note": "방문 시간이 확정된 뒤에만 중개인에게 연락처가 전달됩니다.",
        "schedule_telegram_account": "Telegram 계정 연락처 {name}을(를) 사용합니다.",
        "channel_phone": "전화", "channel_zalo": "Zalo", "channel_whatsapp": "WhatsApp", "channel_telegram": "Telegram",
        "pick_subtitle": "임차인의 가능한 시간 중 하나를 선택하세요.", "pick_homes_section": "방문할 매물",
        "pick_privacy_note": "시간이 확정될 때까지 임차인 연락처는 비공개입니다.", "pick_times_section": "가능한 시간",
        "pick_available_count": "가능한 시간 {n}개", "pick_legend_selected": "선택됨", "pick_legend_busy": "선택 불가",
        "pick_photo_alt": "매물 사진",
        "contacts_title": "누가 내 번호를 갖고 있나요", "contacts_head": "연락처를 받은 중개인", "contacts_count": "명의 중개인이 연락처를 받음",
        "contacts_phone_note": "연락처 {phone} · 중개인이 시간을 확정하면 공개", "contacts_newest": "최신순", "contacts_received": "받은 시간 {at}",
        "contacts_viewing": "{homes} · {when} {time} 방문", "contacts_active": "방문 일정 유효", "contacts_pending": "새 시간 확정 대기 · 연락처 유지",
        "contacts_cancelled": "방문 취소됨", "contacts_viewed": "방문 완료", "contacts_past": "방문 시간이 지남", "contacts_closed": "요청 종료",
        "contacts_kept": "연락처 유지", "contacts_reopened": "{n}회 다시 열림",
        "contacts_hint": "방문을 취소해도 이미 공개된 연락처는 회수되지 않습니다. 이 목록은 읽기 전용입니다.",
        "contacts_empty_title": "아직 아무도 번호를 받지 않았습니다", "contacts_empty_body": "중개인은 방문 시간을 확정한 뒤에만 연락처를 볼 수 있습니다.",
        "contacts_error_title": "목록을 불러오지 못했습니다", "contacts_error_body": "네트워크를 확인하고 다시 시도하세요. 연락처에는 영향이 없습니다.",
        "contacts_retry": "다시 시도", "contacts_session_title": "세션이 만료되었습니다", "contacts_session_body": "닫은 뒤 봇에서 다시 여세요.",
        "contacts_close": "닫기", "contacts_link": "누가 내 번호를 갖고 있나요", "btn_contacts": "누가 내 번호를 갖고 있나요",
        "schedule_share_note": "중개인이 시간을 확정하면 연락처 {contact}은(는) 해당 중개인에게만 공개됩니다: {names}. 확정 전에는 볼 수 없습니다.",
    },
}
for _lang, _translations in _SCHEDULE_TRANSLATIONS.items():
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

# S5 + S12 (owner decisions 04/11 and 05/11/2026): a broker keeps the number only while a confirmed viewing stands;
# an ended request asks once whether to keep the list of liked homes. English is the source copy.
_S5S12_TRANSLATIONS = {
    "en": {
        "contacts_pending": "Waiting for a new time · number not shared",
        "contacts_kept": "number removed",
        "contacts_hint": "An agent keeps your number only while a confirmed viewing stands. Cancelling takes it back."
                         " This list is read-only.",
        "contacts_removed": "This agent no longer has your number",
        "contacts_ended": "This request has ended: no agent keeps your number. The list stays as a record.",
        "keep_ask": "Your request has ended. Keep the list of homes you liked so you can look back at it later?",
        "keep_yes": "Keep the list", "keep_no": "Don't keep", "keep_title": "Homes you liked",
        "keep_gone": "rented out", "keep_empty": "No saved homes",
    },
    "vi": {
        "contacts_pending": "Chờ chốt giờ mới · chưa gửi số",
        "contacts_kept": "đã gỡ số",
        "contacts_hint": "Môi giới chỉ giữ số của [[you]] khi còn lịch xem đã chốt. Hủy lịch là số được gỡ."
                         " Danh sách này chỉ để xem.",
        "contacts_removed": "Môi giới này không còn số của [[you]]",
        "contacts_ended": "Nhu cầu đã kết thúc: không môi giới nào còn giữ số của [[you]]. Danh sách giữ lại để tra cứu.",
        "keep_ask": "Nhu cầu của [[you]] đã kết thúc. [[You]] có muốn giữ danh sách căn đã ưng để xem lại sau không?",
        "keep_yes": "Giữ danh sách", "keep_no": "Không giữ", "keep_title": "Căn [[you]] đã ưng",
        "keep_gone": "đã cho thuê", "keep_empty": "Không có căn nào được giữ",
    },
    "ru": {
        "contacts_pending": "Ожидается новое время · номер не передан",
        "contacts_kept": "номер удалён",
        "contacts_hint": "Риелтор хранит ваш номер, только пока есть подтверждённый просмотр. Отмена просмотра"
                         " удаляет номер. Список только для просмотра.",
        "contacts_removed": "У этого риелтора больше нет вашего номера",
        "contacts_ended": "Запрос завершён: ни у одного риелтора больше нет вашего номера. Список сохранён для справки.",
        "keep_ask": "Ваш запрос завершён. Сохранить список понравившихся вариантов, чтобы вернуться к нему позже?",
        "keep_yes": "Сохранить список", "keep_no": "Не сохранять", "keep_title": "Понравившиеся варианты",
        "keep_gone": "уже сдано", "keep_empty": "Нет сохранённых вариантов",
    },
    "zh": {
        "contacts_pending": "等待新时间 · 未发送号码",
        "contacts_kept": "号码已移除",
        "contacts_hint": "只有在已确认的看房仍有效时，经纪人才保留您的号码。取消看房即移除号码。此列表仅供查看。",
        "contacts_removed": "该经纪人已不再有您的号码",
        "contacts_ended": "此需求已结束：所有经纪人都不再保留您的号码。列表保留供您查阅。",
        "keep_ask": "您的需求已结束。要保留您喜欢的房源列表以便日后查看吗？",
        "keep_yes": "保留列表", "keep_no": "不保留", "keep_title": "您喜欢的房源",
        "keep_gone": "已出租", "keep_empty": "没有保留的房源",
    },
    "ko": {
        "contacts_pending": "새 시간 확정 대기 · 번호 미공개",
        "contacts_kept": "번호 삭제됨",
        "contacts_hint": "확정된 방문 일정이 있는 동안에만 중개인이 번호를 보관합니다. 방문을 취소하면 번호가"
                         " 삭제됩니다. 이 목록은 읽기 전용입니다.",
        "contacts_removed": "이 중개인은 더 이상 번호를 갖고 있지 않습니다",
        "contacts_ended": "요청이 종료되어 어떤 중개인도 번호를 보관하지 않습니다. 목록은 기록으로 남습니다.",
        "keep_ask": "요청이 종료되었습니다. 마음에 든 집 목록을 나중에 다시 볼 수 있도록 보관할까요?",
        "keep_yes": "목록 보관", "keep_no": "보관 안 함", "keep_title": "마음에 든 집",
        "keep_gone": "임대 완료", "keep_empty": "보관된 집이 없습니다",
    },
}
_S5S12_TRANSLATIONS["vi"] = {kind: _renter_vi(value) for kind, value in _S5S12_TRANSLATIONS["vi"].items()}
for _lang, _translations in _S5S12_TRANSLATIONS.items():
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

_PREP_TRANSLATIONS = {
    "en": {
        "prep_evening_one": "Tomorrow ({date}) you have 1 viewing:",
        "prep_evening_many": "Tomorrow ({date}) you have {n} viewings:",
        "prep_evening_item": "• {time} — {homes} · agent {broker}",
        "prep_questions_head": "Worth asking the landlord or agent on the spot:",
        "prep_q1": "What does the rent include (management fee, internet, cleaning, parking)?",
        "prep_q2": "Are electricity and water charged at the state (EVN) rate or a service rate? How much per kWh / m³?",
        "prep_q3": "How many months' deposit? What are the conditions for getting it back when you move out?",
        "prep_q4": "Is there an English or bilingual contract?",
        "prep_q5": "Will the landlord register your temporary residence?",
        "prep_q6": "Are pets allowed? Can guests stay overnight?",
        "prep_q7": "If something breaks during your stay, who repairs it and who pays?",
        "prep_soon_head": "Your viewing with {broker} at {time} starts in 30 minutes. Keep these 4 things in mind:",
        "prep_c1": "Ask to see the ownership certificate (pink book) or the landlord's letter of authorisation.",
        "prep_c2": "Never pay a holding deposit for a home you haven't seen in person.",
        "prep_c3": "Every amount you agree on must be written into the contract.",
        "prep_c4": "When you move in, take photos of every room as it is.",
        "prep_view_schedule": "View schedule", "prep_show_questions": "Show these questions again",
        "prep_tips_line": "Questions to ask & tips before the viewing ›",
    },
    "vi": {
        "prep_evening_one": "Ngày mai ({date}) [[you]] có 1 buổi xem:",
        "prep_evening_many": "Ngày mai ({date}) [[you]] có {n} buổi xem:",
        "prep_evening_item": "• {time} — {homes} · môi giới {broker}",
        "prep_questions_head": "Vài câu nên hỏi chủ nhà/môi giới ngay tại chỗ:",
        "prep_q1": "Giá thuê đã gồm những gì (phí quản lý, internet, dọn phòng, gửi xe)?",
        "prep_q2": "Điện nước tính giá nhà nước (EVN) hay giá dịch vụ? Bao nhiêu một số/khối?",
        "prep_q3": "Cọc mấy tháng? Điều kiện để lấy lại cọc khi trả nhà?",
        "prep_q4": "Hợp đồng có bản tiếng Anh/song ngữ không?",
        "prep_q5": "Chủ nhà có đăng ký tạm trú cho [[you]] không?",
        "prep_q6": "Có cho nuôi thú cưng, có khách ở qua đêm được không?",
        "prep_q7": "Đồ hỏng trong lúc ở thì ai sửa, ai trả tiền?",
        "prep_soon_head": "Còn 30 phút nữa là tới buổi xem lúc {time} với {broker}. Nhớ 4 điều này:",
        "prep_c1": "Xem sổ hồng hoặc giấy uỷ quyền của người cho thuê.",
        "prep_c2": "Không đặt cọc giữ chỗ cho căn mình chưa xem tận mắt.",
        "prep_c3": "Mọi khoản tiền đã thoả thuận phải ghi vào hợp đồng.",
        "prep_c4": "Khi nhận nhà, chụp ảnh hiện trạng từng phòng.",
        "prep_view_schedule": "Xem lịch", "prep_show_questions": "Mở lại danh sách câu hỏi",
        "prep_tips_line": "Câu nên hỏi & lưu ý trước khi xem ›",
    },
    "ru": {
        "prep_evening_one": "Завтра ({date}) у вас 1 просмотр:", "prep_evening_many": "Завтра ({date}) у вас {n} просмотра(-ов):",
        "prep_evening_item": "• {time} — {homes} · риелтор {broker}", "prep_questions_head": "Что стоит спросить у владельца или риелтора на месте:",
        "prep_q1": "Что входит в аренду (управление, интернет, уборка, парковка)?", "prep_q2": "Электричество и вода оплачиваются по гостарифу (EVN) или сервисному? Сколько за кВт·ч / м³?", "prep_q3": "Сколько месяцев залога? Каковы условия его возврата при выезде?", "prep_q4": "Есть ли договор на английском или двух языках?", "prep_q5": "Зарегистрирует ли владелец ваше временное проживание?", "prep_q6": "Разрешены ли животные? Могут ли гости оставаться на ночь?", "prep_q7": "Если что-то сломается, кто ремонтирует и платит?",
        "prep_soon_head": "Просмотр с {broker} в {time} начнется через 30 минут. Помните 4 вещи:", "prep_c1": "Попросите свидетельство о собственности (розовую книгу) или доверенность владельца.", "prep_c2": "Не платите залог за жильё, которое не видели лично.", "prep_c3": "Все согласованные суммы должны быть в договоре.", "prep_c4": "При въезде сфотографируйте каждую комнату.", "prep_view_schedule": "Открыть расписание", "prep_show_questions": "Показать вопросы снова", "prep_tips_line": "Вопросы и советы перед просмотром ›",
    },
    "zh": {
        "prep_evening_one": "明天（{date}）您有 1 次看房：", "prep_evening_many": "明天（{date}）您有 {n} 次看房：", "prep_evening_item": "• {time} — {homes} · 经纪人 {broker}", "prep_questions_head": "建议现场询问房东或经纪人：", "prep_q1": "租金包含哪些费用（管理费、网费、保洁、停车）？", "prep_q2": "水电按国家（EVN）价格还是服务价格收取？每度电/每立方米多少？", "prep_q3": "押金是几个月？退租时退回押金的条件是什么？", "prep_q4": "有英文或双语合同吗？", "prep_q5": "房东会为您办理暂住登记吗？", "prep_q6": "允许养宠物吗？客人可以过夜吗？", "prep_q7": "入住期间如果物品损坏，由谁维修和付费？", "prep_soon_head": "您与 {broker} 的 {time} 看房将在 30 分钟后开始。请记住这 4 点：", "prep_c1": "查看房产证（粉红本）或房东授权书。", "prep_c2": "不要为未亲自看过的房子支付留房押金。", "prep_c3": "所有商定的金额都必须写入合同。", "prep_c4": "入住时拍下每个房间的当前状况。", "prep_view_schedule": "查看日程", "prep_show_questions": "再次显示这些问题", "prep_tips_line": "看房前必问问题与注意事项 ›",
    },
    "ko": {
        "prep_evening_one": "내일({date}) 집 보기가 1건 있습니다:", "prep_evening_many": "내일({date}) 집 보기가 {n}건 있습니다:", "prep_evening_item": "• {time} — {homes} · 중개인 {broker}", "prep_questions_head": "현장에서 집주인이나 중개인에게 물어볼 사항:", "prep_q1": "임대료에 무엇이 포함되나요(관리비, 인터넷, 청소, 주차)?", "prep_q2": "전기와 수도는 국가(EVN) 요금인가요, 서비스 요금인가요? kWh / m³당 얼마인가요?", "prep_q3": "보증금은 몇 개월치인가요? 퇴거 시 돌려받는 조건은 무엇인가요?", "prep_q4": "영문 또는 이중 언어 계약서가 있나요?", "prep_q5": "집주인이 임시 거주 등록을 해 주나요?", "prep_q6": "반려동물이 가능한가요? 손님이 숙박해도 되나요?", "prep_q7": "거주 중 고장이 나면 누가 수리하고 비용을 내나요?", "prep_soon_head": "{broker}와(과) {time}에 진행할 집 보기가 30분 후 시작됩니다. 다음 4가지를 기억하세요:", "prep_c1": "소유권 증서(핑크북) 또는 집주인 위임장을 확인하세요.", "prep_c2": "직접 보지 않은 집에는 절대 홀딩 보증금을 내지 마세요.", "prep_c3": "합의한 모든 금액은 계약서에 기재되어야 합니다.", "prep_c4": "입주할 때 모든 방의 현상태를 사진으로 남기세요.", "prep_view_schedule": "일정 보기", "prep_show_questions": "이 질문 다시 보기", "prep_tips_line": "집 보기 전 질문과 유의 사항 ›",
    },
}
for _lang, _translations in _PREP_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

_CB3_R5_TRANSLATIONS = {
    "en": {
        "notice_proposals": "New home offers for you: {n}.", "notice_no_offer": "No new home offer is available yet.",
        "notice_nudge": "Your proposed homes are waiting for your comparison.", "notice_expired": "Your rental request has expired.",
        "notice_booked": "Your viewing is booked: {details}", "notice_declined": "An agent declined the viewing request.",
        "notice_broker_silent": "An agent has not answered your viewing request.", "notice_slots_gone": "Your selected times are now too soon to book; please pick new ones.",
        "notice_viewing_changed": "Your viewing was moved to {at}.", "schedule_book_other": "Book another time", "notice_viewing_cancelled": "Your viewing at {at} was cancelled.",
        "pick_closed": "This viewing request is closed.", "pick_error_confirm": "Could not confirm. Please try again.", "pick_error_decline": "Could not decline. Please try again.",
        "schedule_error_contact": "Enter a valid contact.", "schedule_error_no_broker": "No selected agent is available.", "schedule_error_send": "Could not send your times. Please try again.",
        "schedule_rebook_limit": "This agent cannot be asked again.", "schedule_cancel_booking": "Cancel booking", "schedule_cancel_confirm": "Cancel this viewing booking?",
        "offer_viewing_pending": "Awaiting agent", "offer_viewing_booked": "Booked for {at}", "offer_viewing_declined": "Declined by agent",
    },
    "vi": {
        "notice_proposals": "Bạn có {n} đề xuất căn mới.", "notice_no_offer": "Hiện chưa có đề xuất căn mới.", "notice_nudge": "Các căn được đề xuất đang chờ bạn so sánh.",
        "notice_expired": "Yêu cầu thuê nhà của bạn đã hết hạn.", "notice_booked": "Lịch xem đã được chốt: {details}", "notice_declined": "Một môi giới đã từ chối lịch xem.",
        "notice_broker_silent": "Một môi giới chưa trả lời yêu cầu xem nhà.", "notice_slots_gone": "Các giờ rảnh đã quá gần; vui lòng chọn giờ mới.",
        "notice_viewing_changed": "Lịch xem đã chuyển sang {at}.", "schedule_book_other": "Đặt lịch khác", "notice_viewing_cancelled": "Lịch xem lúc {at} đã bị hủy.",
        "pick_closed": "Yêu cầu xem nhà này đã đóng.", "pick_error_confirm": "Không thể xác nhận. Vui lòng thử lại.", "pick_error_decline": "Không thể từ chối. Vui lòng thử lại.",
        "schedule_error_contact": "Hãy nhập liên hệ hợp lệ.", "schedule_error_no_broker": "Không còn môi giới đã chọn nào khả dụng.", "schedule_error_send": "Không thể gửi giờ rảnh. Vui lòng thử lại.",
        "schedule_rebook_limit": "Môi giới này không thể được hỏi lại thêm lần nữa.", "schedule_cancel_booking": "Hủy lịch xem", "schedule_cancel_confirm": "Hủy lịch xem này?",
        "offer_viewing_pending": "Đang chờ môi giới", "offer_viewing_booked": "Đã chốt lúc {at}", "offer_viewing_declined": "Môi giới đã từ chối",
    },
    "ru": {
        "notice_proposals": "У вас {n} новых предложений жилья.", "notice_no_offer": "Новых предложений жилья пока нет.", "notice_nudge": "Предложенные объекты ждут вашего сравнения.",
        "notice_expired": "Ваш запрос на аренду истёк.", "notice_booked": "Просмотр забронирован: {details}", "notice_declined": "Риелтор отклонил запрос на просмотр.",
        "notice_broker_silent": "Риелтор ещё не ответил на запрос просмотра.", "notice_slots_gone": "Доступное время уже близко; выберите новое.",
        "notice_viewing_changed": "Просмотр перенесён на {at}.", "schedule_book_other": "Выбрать другое время", "notice_viewing_cancelled": "Просмотр в {at} отменён.",
        "pick_closed": "Этот запрос просмотра закрыт.", "pick_error_confirm": "Не удалось подтвердить. Повторите попытку.", "pick_error_decline": "Не удалось отказаться. Повторите попытку.",
        "schedule_error_contact": "Введите корректный контакт.", "schedule_error_no_broker": "Нет доступных выбранных риелторов.", "schedule_error_send": "Не удалось отправить время. Повторите попытку.",
        "schedule_rebook_limit": "Этого риелтора нельзя запросить снова.", "schedule_cancel_booking": "Отменить просмотр", "schedule_cancel_confirm": "Отменить эту запись на просмотр?",
        "offer_viewing_pending": "Ожидает риелтора", "offer_viewing_booked": "Назначено на {at}", "offer_viewing_declined": "Риелтор отказался",
    },
    "zh": {
        "notice_proposals": "您有 {n} 个新房源推荐。", "notice_no_offer": "目前还没有新的房源推荐。", "notice_nudge": "推荐房源正在等待您比较。", "notice_expired": "您的租房需求已过期。",
        "notice_booked": "看房已预约：{details}", "notice_declined": "一位经纪人拒绝了看房请求。", "notice_broker_silent": "一位经纪人尚未回复看房请求。", "notice_slots_gone": "可用时间已太近，请选择新时间。",
        "notice_viewing_changed": "看房已改到 {at}。", "schedule_book_other": "改约其他时间", "notice_viewing_cancelled": "{at} 的看房已取消。", "pick_closed": "此看房请求已关闭。",
        "pick_error_confirm": "无法确认，请重试。", "pick_error_decline": "无法拒绝，请重试。", "schedule_error_contact": "请输入有效联系方式。", "schedule_error_no_broker": "没有可用的已选经纪人。", "schedule_error_send": "无法发送时间，请重试。",
        "schedule_rebook_limit": "无法再次询问这位经纪人。", "schedule_cancel_booking": "取消看房", "schedule_cancel_confirm": "取消此看房预约？", "offer_viewing_pending": "等待经纪人", "offer_viewing_booked": "已预约 {at}", "offer_viewing_declined": "经纪人已拒绝",
    },
    "ko": {
        "notice_proposals": "새 매물 제안 {n}개가 있습니다.", "notice_no_offer": "아직 새 매물 제안이 없습니다.", "notice_nudge": "제안된 매물이 비교를 기다리고 있습니다.", "notice_expired": "임대 요청이 만료되었습니다.",
        "notice_booked": "방문이 예약되었습니다: {details}", "notice_declined": "중개인이 방문 요청을 거절했습니다.", "notice_broker_silent": "중개인이 아직 방문 요청에 답하지 않았습니다.", "notice_slots_gone": "가능 시간이 너무 가까워졌습니다. 새 시간을 선택하세요.",
        "notice_viewing_changed": "방문 시간이 {at}(으)로 변경되었습니다.", "schedule_book_other": "다른 시간 예약", "notice_viewing_cancelled": "{at} 방문이 취소되었습니다.", "pick_closed": "이 방문 요청은 종료되었습니다.",
        "pick_error_confirm": "확정할 수 없습니다. 다시 시도하세요.", "pick_error_decline": "거절할 수 없습니다. 다시 시도하세요.", "schedule_error_contact": "올바른 연락처를 입력하세요.", "schedule_error_no_broker": "선택한 중개인 중 가능한 사람이 없습니다.", "schedule_error_send": "시간을 보낼 수 없습니다. 다시 시도하세요.",
        "schedule_rebook_limit": "이 중개인에게 다시 요청할 수 없습니다.", "schedule_cancel_booking": "방문 취소", "schedule_cancel_confirm": "이 방문 예약을 취소할까요?", "offer_viewing_pending": "중개인 대기 중", "offer_viewing_booked": "{at} 예약", "offer_viewing_declined": "중개인 거절",
    },
}
for _lang, _translations in _CB3_R5_TRANSLATIONS.items():
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

_LEADPRIO_TRANSLATIONS = {
    "en": {"btn_request_more": "Request more", "request_more_done": "Five more agents can now send you offers.",
           "request_more_unavailable": "This request cannot open another round yet.",
           "notice_round_full": "This round has received enough agent replies. You can request more."},
    "vi": {"btn_request_more": "Yêu cầu thêm", "request_more_done": "Đã mở thêm 5 chỗ cho môi giới.",
           "request_more_unavailable": "Chưa thể mở thêm lượt cho yêu cầu này.",
           "notice_round_full": "Lượt này đã đủ môi giới trả lời. Bạn có thể yêu cầu thêm."},
    "ru": {"btn_request_more": "Запросить ещё", "request_more_done": "Открыто ещё 5 мест для риелторов.",
           "request_more_unavailable": "Сейчас нельзя открыть новый раунд.",
           "notice_round_full": "В этом раунде достаточно ответов. Можно запросить ещё."},
    "zh": {"btn_request_more": "请求更多", "request_more_done": "已增加 5 个经纪人名额。",
           "request_more_unavailable": "目前无法开启新一轮。",
           "notice_round_full": "本轮经纪人回复已满，您可以请求更多。"},
    "ko": {"btn_request_more": "추가 요청", "request_more_done": "중개인 5명 자리가 추가되었습니다.",
           "request_more_unavailable": "지금은 새 라운드를 열 수 없습니다.",
           "notice_round_full": "이번 라운드의 중개인 응답이 찼습니다. 추가 요청할 수 있습니다."},
}
for _lang, _translations in _LEADPRIO_TRANSLATIONS.items():
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

# UX-FIX Q3 (23/11/2026): English is the master; ru/zh/ko back-translate to "Open request" / "Viewings".
_Q3_TRANSLATIONS = {
    "en": {"btn_open_request": "Open request", "btn_schedule": "Viewings"},
    "vi": {"btn_open_request": "Mở yêu cầu", "btn_schedule": "Lịch xem"},
    "ru": {"btn_open_request": "Открыть запрос", "btn_schedule": "Просмотры"},
    "zh": {"btn_open_request": "打开需求", "btn_schedule": "看房安排"},
    "ko": {"btn_open_request": "요청 열기", "btn_schedule": "방문 일정"},
}
for _lang, _translations in _Q3_TRANSLATIONS.items():
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

# NEARMATCH 26/11/2026: English is the approved master; the other four are
# native client copy with the same interpolation contract.
_NEAR_TRANSLATIONS = {
    "en": {
        "near_invite_prompt": "No more agents have a home that matches every criterion. {n} agents have homes that are close: a little over your budget (up to {pct}% more) or in a district next to the one you chose. Invite them?",
        "btn_near_invite": "Invite close matches",
        "near_invite_done": "✓ {n} agents invited",
        "near_label_price": "Close match · {amount} over budget (+{pct}%)",
        "near_label_area": "Close match · in {district}, next to {wanted}",
    },
    "vi": {
        "near_invite_prompt": "Không còn môi giới nào có căn khớp đủ mọi tiêu chí. Có {n} môi giới có căn gần hợp: đắt hơn ngân sách một chút (tối đa {pct}%) hoặc ở quận sát bên khu bạn chọn. Mời họ nhé?",
        "btn_near_invite": "Mời căn gần hợp",
        "near_invite_done": "✓ Đã mời {n} môi giới",
        "near_label_price": "Gần hợp · hơn ngân sách {amount} (+{pct}%)",
        "near_label_area": "Gần hợp · ở {district}, sát {wanted}",
    },
    "ru": {
        "near_invite_prompt": "Больше ни у одного риелтора нет жилья, которое отвечает всем критериям. У {n} риелторов есть близкие варианты: немного дороже вашего бюджета (до {pct}%) или в соседнем с выбранным районе. Пригласить их?",
        "btn_near_invite": "Пригласить близкие варианты",
        "near_invite_done": "✓ Риелторов приглашено: {n}",
        "near_label_price": "Близкий вариант · на {amount} выше бюджета (+{pct}%)",
        "near_label_area": "Близкий вариант · район {district}, рядом с {wanted}",
    },
    "zh": {
        "near_invite_prompt": "已没有经纪人的房源符合全部条件。{n} 位经纪人有接近的房源：略高于您的预算（最多高 {pct}%），或位于您所选区域的邻区。要邀请他们吗？",
        "btn_near_invite": "邀请接近匹配的房源",
        "near_invite_done": "✓ 已邀请 {n} 位经纪人",
        "near_label_price": "接近匹配 · 超出预算 {amount}（+{pct}%）",
        "near_label_area": "接近匹配 · 位于 {district}，邻近 {wanted}",
    },
    "ko": {
        "near_invite_prompt": "모든 조건에 정확히 맞는 집을 가진 중개인이 더 이상 없습니다. 중개인 {n}명에게 비슷한 매물이 있습니다. 예산보다 조금 비싸거나(최대 {pct}% 초과), 선택한 지역과 이웃한 구에 있습니다. 초대할까요?",
        "btn_near_invite": "비슷한 매물 초대",
        "near_invite_done": "✓ 중개인 {n}명 초대 완료",
        "near_label_price": "비슷한 매물 · 예산보다 {amount} 높음 (+{pct}%)",
        "near_label_area": "비슷한 매물 · {district}, {wanted} 인접 지역",
    },
}
KINDS = KINDS + ("near_invite_prompt", "btn_near_invite", "near_invite_done",
                 "near_label_price", "near_label_area")
for _lang, _translations in _NEAR_TRANSLATIONS.items():
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

# SPONSOR2 (07/12/2026): sponsored homes. Vietnamese is approved verbatim by Khanh (07/12); en/ru/zh/ko are DRAFTS.
SPONSORED_KINDS = ("sponsored_label", "sponsored_title", "sponsored_optin", "sponsored_note", "sponsored_privacy",
                   "sponsored_what", "sponsored_what_link", "sponsored_privacy_group")
_SPONSORED_TEXT = {
    "vi": {
        "sponsored_privacy_group": "Quyền riêng tư",
        "sponsored_what_link": "Căn tài trợ là gì?",
        "sponsored_label": "Tài trợ",
        "sponsored_title": "Căn tài trợ",
        "sponsored_optin": "Nhận thêm căn tài trợ",
        "sponsored_note": ("Căn tài trợ do môi giới trả phí để giới thiệu, luôn có nhãn «Tài trợ», nằm ở mục riêng, "
                           "vẫn hợp nhu cầu của bạn. Bạn bỏ chọn được bất cứ lúc nào."),
        "sponsored_privacy": "Nhận căn tài trợ",
        "sponsored_what": ("Căn tài trợ là căn môi giới trả phí để giới thiệu tới bạn. Căn vẫn phải hợp nhu cầu bạn đã "
                           "gửi và đủ thông tin như các căn khác, luôn có nhãn «Tài trợ» và nằm ở mục riêng dưới các căn "
                           "đề xuất, tối đa 3 căn. Căn tài trợ không thay hay đẩy xuống các căn đề xuất thường. Bạn bỏ "
                           "chọn được bất cứ lúc nào ở Riêng tư & hồ sơ."),
    },
    "en": {
        "sponsored_privacy_group": "Privacy",
        "sponsored_what_link": "What are sponsored homes?",
        "sponsored_label": "Sponsored",
        "sponsored_title": "Sponsored homes",
        "sponsored_optin": "Get extra sponsored homes",
        "sponsored_note": ("Sponsored homes are shown by agents who pay for it. They always carry the «Sponsored» label, "
                           "sit in their own section and still match your request. You can untick this any time."),
        "sponsored_privacy": "Get sponsored homes",
        "sponsored_what": ("Sponsored homes are homes a broker pays to show you. They still have to match the request "
                           "you sent and be as complete as any other home. They always carry the «Sponsored» label and "
                           "sit in their own section below your suggestions, at most 3. They never replace or push down "
                           "your regular suggestions. You can turn them off any time in Privacy & profile."),
    },
    "ru": {
        "sponsored_privacy_group": "Конфиденциальность",
        "sponsored_what_link": "Что такое рекламные объекты?",
        "sponsored_label": "Реклама",
        "sponsored_title": "Рекламные объекты",
        "sponsored_optin": "Получать рекламные объекты",
        "sponsored_note": ("Рекламные объекты показывают риелторы, которые платят за показ. Они всегда с пометкой "
                           "«Реклама», в отдельном разделе и подходят под ваш запрос. Отключить можно в любой момент."),
        "sponsored_privacy": "Получать рекламные объекты",
        "sponsored_what": ("Рекламные объекты — это объекты, за показ которых платит риелтор. Они подходят под ваш "
                           "запрос, описаны так же полно, как остальные, всегда с пометкой «Реклама», в отдельном разделе "
                           "под основными предложениями, не более 3. Они не заменяют обычные предложения. Отключить "
                           "можно в любой момент в разделе «Конфиденциальность и профиль»."),
    },
    "zh": {
        "sponsored_privacy_group": "隐私权限",
        "sponsored_what_link": "什么是赞助房源？",
        "sponsored_label": "赞助",
        "sponsored_title": "赞助房源",
        "sponsored_optin": "接收更多赞助房源",
        "sponsored_note": "赞助房源由经纪人付费展示，始终带有“赞助”标签，单独成栏，且仍符合您的需求。您可随时取消勾选。",
        "sponsored_privacy": "接收赞助房源",
        "sponsored_what": ("赞助房源是经纪人付费向您展示的房源。它们仍须符合您提交的需求，信息与其他房源一样完整，"
                           "始终带有“赞助”标签，位于推荐房源下方的单独栏目，最多 3 套，不会替换或挤下普通推荐。"
                           "您可随时在“隐私与资料”中关闭。"),
    },
    "ko": {
        "sponsored_privacy_group": "개인정보 권한",
        "sponsored_what_link": "광고 매물이란?",
        "sponsored_label": "광고",
        "sponsored_title": "광고 매물",
        "sponsored_optin": "광고 매물도 받기",
        "sponsored_note": ("광고 매물은 중개인이 비용을 내고 소개하는 매물입니다. 항상 «광고» 표시가 붙고 별도 섹션에 "
                           "나오며 요청 조건에 맞습니다. 언제든 해제할 수 있습니다."),
        "sponsored_privacy": "광고 매물 받기",
        "sponsored_what": ("광고 매물은 중개인이 비용을 내고 소개하는 매물입니다. 보내신 조건에 맞고 다른 매물처럼 정보가 "
                           "충분해야 하며, 항상 «광고» 표시가 붙어 추천 매물 아래 별도 섹션에 최대 3개까지 나옵니다. "
                           "일반 추천 매물을 대체하거나 밀어내지 않습니다. 언제든 «개인정보 및 프로필»에서 끌 수 있습니다."),
    },
}
KINDS = KINDS + SPONSORED_KINDS
for _lang, _translations in _SPONSORED_TEXT.items():
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

PUBLIC_MINIAPP_TEXT_KINDS = (
    "edit_loading", "edit_error_network", "edit_session_expired",
    "edit_empty", "edit_retry", "edit_title",
    "offer_title", "offer_loading", "offer_empty", "offer_error_network",
    "offer_session_expired", "offer_retry",
)


def public_miniapp_texts(lang):
    """Public, database-free bootstrap copy shared by renter mini-app screens."""
    if str(lang).startswith("hub-"):
        language = str(lang)[len("hub-"):]
        return hub_texts(language if language in ("vi", "en", "ru", "zh", "ko") else "en")
    if str(lang).startswith("debrief-"):
        return public_debrief_texts(str(lang)[len("debrief-"):])
    if str(lang).startswith("kho-"):
        language = str(lang)[len("kho-"):]
        return kho_texts(language if language in ("vi", "en", "ru", "zh", "ko") else "en")
    language = lang if lang in ("vi", "en", "ru", "zh", "ko") else "en"
    target = {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[language]
    if "PUBLIC_MINIAPP_EXTRA_TEXT_KINDS" in globals():
        return {key: target[key] for key in PUBLIC_MINIAPP_TEXT_KINDS + PUBLIC_MINIAPP_EXTRA_TEXT_KINDS}
    return {key: target[key] for key in PUBLIC_MINIAPP_TEXT_KINDS}


def public_schedule_texts(lang):
    """Database-free bootstrap copy for the CB3 schedule and pick screens."""
    language = lang if lang in ("vi", "en", "ru", "zh", "ko") else "en"
    target = {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[language]
    return {key: target[key] for key in SCHEDULE_KINDS}


def public_debrief_texts(lang):
    """Database-free bootstrap copy for the renter debrief screen."""
    language = lang if lang in ("vi", "en", "ru", "zh", "ko") else "en"
    target = {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[language]
    return {key: target[key] for key in DEBRIEF_KINDS}


_DEBRIEF_VI = {
    "debrief_verdict_liked": "Ưng", "debrief_verdict_disliked": "Không ưng",
    "debrief_verdict_may_close": "Có thể chốt", "debrief_verdict_not_viewed": "Không xem được",
    "debrief_tag_as_photos": "Đúng như ảnh", "debrief_tag_bright": "Sáng",
    "debrief_tag_quiet": "Yên tĩnh", "debrief_tag_broker_helpful": "Môi giới nhiệt tình",
    "debrief_tag_noisy": "Ồn", "debrief_tag_damp": "Mùi/ẩm", "debrief_tag_overpriced": "Giá chưa xứng",
    "debrief_reason_broker_moved": "Môi giới hủy/đổi giờ",
    "debrief_reason_already_rented": "Tới nơi căn đã cho thuê",
    "debrief_reason_renter_busy": "Mình bận", "debrief_reason_other": "Lý do khác",
    "debrief_minus_prefix": "điểm trừ: ",
    "debrief_ask": "Buổi xem lúc {at} với {broker} xong chưa bạn? Cho mình biết cảm nhận từng căn nhé, mỗi căn một chạm.",
    "debrief_optional": "Đã ghi: {verdict}. Thêm vài điểm nếu muốn (bỏ qua cũng được):",
    "debrief_why": "Vì sao chưa xem được căn này?",
    "debrief_remind": "Bạn còn nhớ buổi xem với {broker} hôm {date}? Một chạm cho mỗi căn giúp mình lọc căn sát ý bạn hơn.",
    "debrief_done": "Tóm tắt các căn bạn đã xem:", "debrief_next": "Căn tiếp ›",
    "debrief_note": "Gõ thêm ghi chú", "debrief_more": "Xem thêm căn khác",
    "debrief_stop": "Dừng ở đây", "debrief_reply": "Trả lời ngay",
    "debrief_empty": "Chưa có căn cần phản hồi", "debrief_thanks": "Cảm ơn bạn, mình đã ghi lại buổi xem này.",
    "debrief_door": "Phản hồi buổi xem",
    "debrief_session_expired_title": "Phiên đã hết hạn",
    "debrief_session_expired_body": "Đóng rồi mở lại từ bot để tiếp tục phản hồi.",
    "debrief_load_error_title": "Không tải được buổi xem",
    "debrief_load_error_body": "Kiểm tra mạng rồi thử lại. Phản hồi đã gửi không bị mất.",
    "debrief_save_error_title": "Không lưu được phản hồi",
    "debrief_save_error_body": "Kiểm tra mạng rồi thử lại.",
    "debrief_empty_body": "Sau buổi xem, các căn cần cho biết cảm nhận sẽ hiện ở đây.",
    "debrief_done_count": "Đã phản hồi đủ {n} căn.",
    "debrief_finish": "Xong",
}
_DEBRIEF_EN = {
    "debrief_verdict_liked": "Liked", "debrief_verdict_disliked": "Didn't like",
    "debrief_verdict_may_close": "Might take it", "debrief_verdict_not_viewed": "Could not view",
    "debrief_tag_as_photos": "As pictured", "debrief_tag_bright": "Bright", "debrief_tag_quiet": "Quiet",
    "debrief_tag_broker_helpful": "Helpful agent", "debrief_tag_noisy": "Noisy", "debrief_tag_damp": "Damp or musty smell",
    "debrief_tag_overpriced": "Not worth the price", "debrief_reason_broker_moved": "Agent cancelled/rescheduled",
    "debrief_reason_already_rented": "Already rented on arrival", "debrief_reason_renter_busy": "I was busy",
    "debrief_reason_other": "Other reason", "debrief_minus_prefix": "downsides: ",
    "debrief_ask": "Is your {at} viewing with {broker} finished? Tell us how each home felt, one tap per home.",
    "debrief_optional": "Saved: {verdict}. Add details if you like (or skip):", "debrief_why": "Why couldn't you view this home?",
    "debrief_remind": "Do you remember the viewing with {broker} on {date}? One tap per home helps us narrow the search.",
    "debrief_done": "Summary of the homes you viewed:", "debrief_next": "Next home ›", "debrief_note": "Add a note",
    "debrief_more": "See more homes", "debrief_stop": "Stop here", "debrief_reply": "Reply now",
    "debrief_empty": "No homes need feedback", "debrief_thanks": "Thank you, this viewing has been recorded.",
    "debrief_door": "Viewing feedback",
    "debrief_session_expired_title": "Session expired",
    "debrief_session_expired_body": "Close this and reopen it from the bot to continue giving feedback.",
    "debrief_load_error_title": "Couldn't load this viewing",
    "debrief_load_error_body": "Check your connection and try again. Feedback you've already sent is safe.",
    "debrief_save_error_title": "Couldn't save feedback",
    "debrief_save_error_body": "Check your connection and try again.",
    "debrief_empty_body": "After your viewing, homes that need feedback will appear here.",
    "debrief_done_count": "All homes answered: {n}.",
    "debrief_finish": "Done",
}
_DEBRIEF_RU = {
    "debrief_verdict_liked": "Понравилось", "debrief_verdict_disliked": "Не понравилось",
    "debrief_verdict_may_close": "Можно снимать", "debrief_verdict_not_viewed": "Не удалось посмотреть",
    "debrief_tag_as_photos": "Как на фото", "debrief_tag_bright": "Светло", "debrief_tag_quiet": "Тихо",
    "debrief_tag_broker_helpful": "Риелтор помог", "debrief_tag_noisy": "Шумно", "debrief_tag_damp": "Сырость/запах",
    "debrief_tag_overpriced": "Цена завышена", "debrief_reason_broker_moved": "Риелтор отменил/перенёс",
    "debrief_reason_already_rented": "Уже сдано к приезду", "debrief_reason_renter_busy": "Я был(а) занят(а)",
    "debrief_reason_other": "Другая причина", "debrief_minus_prefix": "минусы: ",
    "debrief_ask": "Просмотр в {at} с {broker} уже закончился? Оцените каждый вариант одним нажатием.",
    "debrief_optional": "Сохранено: {verdict}. При желании добавьте детали (можно пропустить):",
    "debrief_why": "Почему не удалось посмотреть этот вариант?",
    "debrief_remind": "Помните просмотр с {broker} {date}? Одна оценка для каждого варианта поможет уточнить поиск.",
    "debrief_done": "Итоги просмотренных вариантов:", "debrief_next": "Следующий ›",
    "debrief_note": "Добавить заметку", "debrief_more": "Посмотреть ещё", "debrief_stop": "Закончить",
    "debrief_reply": "Ответить сейчас", "debrief_empty": "Нет вариантов для отзыва",
    "debrief_thanks": "Спасибо, отзыв о просмотре сохранён.", "debrief_door": "Отзыв о просмотре",
    "debrief_session_expired_title": "Сеанс истёк",
    "debrief_session_expired_body": "Закройте экран и снова откройте его из бота, чтобы продолжить отзыв.",
    "debrief_load_error_title": "Не удалось загрузить просмотр",
    "debrief_load_error_body": "Проверьте подключение и попробуйте снова. Уже отправленные ответы сохранены.",
    "debrief_save_error_title": "Не удалось сохранить отзыв",
    "debrief_save_error_body": "Проверьте подключение и попробуйте снова.",
    "debrief_empty_body": "После просмотра здесь появятся варианты, для которых нужен отзыв.",
    "debrief_done_count": "Даны ответы по всем вариантам: {n}.",
    "debrief_finish": "Готово",
}
_DEBRIEF_ZH = {
    "debrief_verdict_liked": "喜欢", "debrief_verdict_disliked": "不喜欢", "debrief_verdict_may_close": "可以成交",
    "debrief_verdict_not_viewed": "未能看房", "debrief_tag_as_photos": "与照片一致", "debrief_tag_bright": "采光好",
    "debrief_tag_quiet": "安静", "debrief_tag_broker_helpful": "经纪人热心", "debrief_tag_noisy": "吵闹",
    "debrief_tag_damp": "潮湿/异味", "debrief_tag_overpriced": "性价比低",
    "debrief_reason_broker_moved": "经纪人取消/改期", "debrief_reason_already_rented": "到场时已出租",
    "debrief_reason_renter_busy": "我临时有事", "debrief_reason_other": "其他原因", "debrief_minus_prefix": "不足：",
    "debrief_ask": "您与 {broker} 在 {at} 的看房结束了吗？请一键评价每套房。",
    "debrief_optional": "已记录：{verdict}。如愿意可补充细节（也可跳过）：", "debrief_why": "为什么没能看这套房？",
    "debrief_remind": "还记得 {date} 与 {broker} 的看房吗？逐套一键评价能帮助我们更精准筛选。",
    "debrief_done": "您看过的房源总结：", "debrief_next": "下一套 ›", "debrief_note": "添加备注",
    "debrief_more": "查看更多房源", "debrief_stop": "到此为止", "debrief_reply": "立即评价",
    "debrief_empty": "暂无需要反馈的房源", "debrief_thanks": "谢谢，已记录本次看房反馈。", "debrief_door": "看房反馈",
    "debrief_session_expired_title": "会话已过期",
    "debrief_session_expired_body": "请关闭此页面，然后从机器人重新打开以继续反馈。",
    "debrief_load_error_title": "无法加载本次看房",
    "debrief_load_error_body": "请检查网络后重试。已发送的反馈不会丢失。",
    "debrief_save_error_title": "无法保存反馈",
    "debrief_save_error_body": "请检查网络后重试。",
    "debrief_empty_body": "看房结束后，需要反馈的房源会显示在这里。",
    "debrief_done_count": "已完成全部 {n} 套房源的反馈。",
    "debrief_finish": "完成",
}
_DEBRIEF_KO = {
    "debrief_verdict_liked": "마음에 들어요", "debrief_verdict_disliked": "마음에 안 들어요",
    "debrief_verdict_may_close": "계약 가능", "debrief_verdict_not_viewed": "보지 못했어요",
    "debrief_tag_as_photos": "사진과 같아요", "debrief_tag_bright": "밝아요", "debrief_tag_quiet": "조용해요",
    "debrief_tag_broker_helpful": "중개인이 친절해요", "debrief_tag_noisy": "시끄러워요", "debrief_tag_damp": "습기/냄새",
    "debrief_tag_overpriced": "가격이 아쉬워요", "debrief_reason_broker_moved": "중개인이 취소/변경",
    "debrief_reason_already_rented": "도착했을 때 이미 임대됨", "debrief_reason_renter_busy": "제가 바빴어요",
    "debrief_reason_other": "기타 이유", "debrief_minus_prefix": "아쉬운 점: ",
    "debrief_ask": "{at}에 {broker}님과 본 집은 어떠셨나요? 집마다 한 번씩 눌러 알려 주세요.",
    "debrief_optional": "저장됨: {verdict}. 원하면 세부 내용을 추가하세요(건너뛰어도 됩니다):",
    "debrief_why": "왜 이 집을 보지 못했나요?",
    "debrief_remind": "{date}에 {broker}님과 본 집을 기억하시나요? 집마다 한 번씩 평가하면 더 잘 골라 드릴 수 있어요.",
    "debrief_done": "본 집 요약:", "debrief_next": "다음 집 ›", "debrief_note": "메모 추가",
    "debrief_more": "다른 집 더 보기", "debrief_stop": "여기서 끝내기", "debrief_reply": "지금 답하기",
    "debrief_empty": "피드백할 집이 없습니다", "debrief_thanks": "감사합니다. 이번 방문 피드백을 저장했어요.",
    "debrief_door": "방문 피드백",
    "debrief_session_expired_title": "세션이 만료되었습니다",
    "debrief_session_expired_body": "이 화면을 닫고 봇에서 다시 열어 피드백을 계속해 주세요.",
    "debrief_load_error_title": "방문 정보를 불러오지 못했습니다",
    "debrief_load_error_body": "네트워크를 확인하고 다시 시도해 주세요. 이미 보낸 피드백은 안전하게 저장되어 있습니다.",
    "debrief_save_error_title": "피드백을 저장하지 못했습니다",
    "debrief_save_error_body": "네트워크를 확인하고 다시 시도해 주세요.",
    "debrief_empty_body": "방문 후 피드백이 필요한 집이 여기에 표시됩니다.",
    "debrief_done_count": "집 {n}곳에 모두 답변했습니다.",
    "debrief_finish": "완료",
}
for _target, _source in ((_VI, _DEBRIEF_VI), (_EN, _DEBRIEF_EN), (_RU, _DEBRIEF_RU),
                         (_ZH, _DEBRIEF_ZH), (_KO, _DEBRIEF_KO)):
    _target.update(_source)

_TEXT = {"vi": _VI, "en": _EN, "ru": _RU, "zh": _ZH, "ko": _KO}

BROKER_VIEWING_TEXT = {
    "message": "Khách đã chọn {n} căn của anh/chị. Anh/chị chọn một giờ xem phù hợp nhé.",
    "button": "Chọn giờ xem",
    # KHO-RULE round 2 (owner decisions 38, 57, 62, 65): built when it goes out, from the price rule 64 gives now.
    "lowest": ("Khách muốn xem căn {home} của anh/chị. Giá thấp nhất anh/chị đã đăng cho căn này là {own}. "
               "Nếu nhận thì nhận khách này ở giá {own}. Không theo được giá thì bỏ qua."),
    "raised": ("Khách muốn xem căn {home} của anh/chị. Lúc khách yêu cầu, tin ghi {quoted}, giờ ghi {own}. "
               "Nếu đồng ý thì nhận khách này ở giá {quoted}, tin vẫn ghi {own}. Không theo được giá thì bỏ qua."),
    # 1c (Khanh duyệt nguyên văn 12/12, bản A): một căn mà còn môi giới khác cùng đăng; thay "lowest"/lời mời
    # thường và dòng giá thị trường. Căn chỉ một môi giới, giá đã tăng ("raised") và tin nhiều căn giữ câu cũ.
    "shared": ("Có khách đặt lịch xem căn {home} của anh/chị. Mức giá nhận khách: {price}. "
               "Căn này còn {n} môi giới khác cùng đăng. Anh/chị xác nhận nếu nhận khách ở mức giá này; "
               "nếu không theo được giá, anh/chị bỏ qua tin này."),
    "market": "Giá thấp nhất trên thị trường cho căn này hiện là {market}.",
    "market_asked": "Các môi giới khác đang đăng căn này ở mức giá khách xin.",
    "nudge_raised": ("Khách vẫn đang chờ câu trả lời của anh/chị. {home}: nhận khách này ở {quoted} "
                     "(tin ghi {own}) hoặc bỏ qua."),
    "many": "Khách chọn {n} căn của anh/chị. Có thể nhận căn này và bỏ căn kia.",
    "line_lowest": "{i}. {home}: {own}, giá thấp nhất anh/chị đã đăng.",
    "line_raised": "{i}. {home}: nhận ở {quoted}, tin ghi {own}.",
    "line_plain": "{i}. {home}: {price}.",
    # 1c P1 (Khanh duyệt 12/12): a home of a message of several that other brokers also post; no market line under it
    "line_shared": "{i}. {home}: mức giá nhận khách {price}, còn {n} môi giới khác cùng đăng.",
    "button_homes": "Chọn căn ({n})",
    "cancelled": "Lịch xem lúc {at} đã bị khách thuê hủy.",
    # RENTNOTIFY4 (owner 29/11): the renter's answer to a price / bedrooms change, and a viewing cancelled by a rent.
    "home_keep_price": "Khách {name} vẫn muốn xem căn {home} với giá mới.",
    "home_keep_bedrooms": "Khách {name} vẫn muốn xem căn {home} sau khi số phòng ngủ được cập nhật.",
    "home_skip_price": "Khách {name} đã bỏ qua căn {home} sau khi giá được cập nhật.",
    "home_skip_bedrooms": "Khách {name} đã bỏ qua căn {home} sau khi số phòng ngủ được cập nhật.",
    "home_rented_cancelled": "Căn {home} đã được đánh dấu «Đã thuê». Lịch xem lúc {at} của khách {name} đã tự động hủy.",
    "closed_other": "Khách đã chốt lịch với môi giới khác cho căn này",
    "reopened": "Khách lại cần xem căn này",
    "debrief_summary": "Khách {name} đã xem {total} căn của anh/chị lúc {at}:",
    "debrief_summary_partial": "Khách {name} đã xem {seen}/{total} căn của anh/chị lúc {at}:",
    "debrief_summary_none": "Khách {name} chưa xem được căn nào của anh/chị lúc {at}:",
    "debrief_no_answer": "khách chưa trả lời",
    "debrief_guest": "thuê",
    "closed": "Khách {name} đã đóng nhu cầu.",
    # PRODFIX 19/11 viec 8 (K7): the close cancelled this broker's future visit(s); one message per broker.
    "closed_cancelled": "Khách {name} đã đóng nhu cầu. Lịch xem lúc {at} đã hủy.",
    "expired": "Nhu cầu của khách {name} đã hết hạn.",
    # SMALLFIX 2: the renter closed; this broker only sent proposals (no visit booked). One message, homes merged.
    "closed_proposed": "Khách {name} đã đóng nhu cầu. {n} căn anh/chị đã đề xuất không cần theo nữa.",
    # FINAL345 (Khanh 30/11): same message when the broker also had a pending viewing invitation - one message only.
    "closed_proposed_invite": ("Khách {name} đã đóng nhu cầu. {n} căn anh/chị đã đề xuất không cần theo nữa. "
                               "Anh/chị cũng không cần phản hồi yêu cầu xem nhà của khách này nữa."),
}

BROKER_CANCEL_REVOKED_TEXT = {
    "vi": "Khách đã hủy lịch, số khách đã được ẩn.",
    "en": "The renter cancelled the viewing, so their number is now hidden.",
    "ko": "고객이 방문을 취소하여 전화번호가 숨겨졌습니다.",
    "zh": "客户已取消看房，其电话号码已隐藏。",
    "ru": "Клиент отменил просмотр, поэтому его номер скрыт.",
}


def broker_ask_message(broker_id, lines, count, nudge=False):
    """(text, several): the invitation or the nudge a broker gets, from his lines (renter_schedule.broker_lines)."""
    money_vi = lambda value: money(value / 1_000_000, "vi")
    n = len(lines) if lines else int(count or 0)
    plain = broker_viewing_text("message", broker_id, n=n)
    if not lines:
        return plain, n > 1
    if n == 1:
        line = lines[0]
        if nudge:
            if line["kind"] == "raised":
                return broker_viewing_text("nudge_raised", broker_id, home=line["title"],
                                           quoted=money_vi(line["quoted"]), own=money_vi(line["own_now"])), False
            return plain, False
        if line["kind"] != "raised" and line.get("others"):
            return broker_viewing_text("shared", broker_id, home=line["title"], price=money_vi(line["taken"]),
                                       n=line["others"]), False
        extra = _market_row(broker_id, line, money_vi)
        if line["kind"] == "lowest":
            return broker_viewing_text("lowest", broker_id, home=line["title"], own=money_vi(line["taken"])) + extra, False
        if line["kind"] == "raised":
            return broker_viewing_text("raised", broker_id, home=line["title"], quoted=money_vi(line["quoted"]),
                                       own=money_vi(line["own_now"])) + extra, False
        return plain + extra, False
    if nudge:   # a reminder names a price only where one is to be agreed (a raised price); the rest stays silent
        extra = [broker_viewing_text("nudge_raised", broker_id, home=line["title"], quoted=money_vi(line["quoted"]),
                                     own=money_vi(line["own_now"])) for line in lines if line["kind"] == "raised"]
        return "\n".join([plain] + extra), True
    rows = [broker_viewing_text("many", broker_id, n=n)]
    for i, line in enumerate(lines, 1):
        if line["kind"] != "raised" and line.get("others"):
            rows.append(broker_viewing_text("line_shared", broker_id, i=i, home=line["title"],
                                            price=money_vi(line["taken"]), n=line["others"]))
            continue
        if line["kind"] == "lowest":
            rows.append(broker_viewing_text("line_lowest", broker_id, i=i, home=line["title"],
                                            own=money_vi(line["taken"])))
        elif line["kind"] == "raised":
            rows.append(broker_viewing_text("line_raised", broker_id, i=i, home=line["title"],
                                            quoted=money_vi(line["quoted"]), own=money_vi(line["own_now"])))
        else:
            rows.append(broker_viewing_text("line_plain", broker_id, i=i, home=line["title"],
                                            price=money_vi(line["price_vnd"])))
        market = _market_row(broker_id, line, money_vi)
        if market:
            rows.append(market.lstrip("\n"))
    return "\n".join(rows), True


def _market_row(broker_id, line, money_vi):
    """KHO decision 79: the lowest market price of the home, only when someone else is cheaper than this broker now."""
    market, own = line.get("market_vnd"), line.get("own_now")
    if market is None or own is None or market >= own:
        return ""
    if market == line.get("quoted") and line.get("kind") != "raised":   # câu 79 + câu 64/65: không lộ giá khách xin
        return "\n" + broker_viewing_text("market_asked", broker_id)
    return "\n" + broker_viewing_text("market", broker_id, market=money_vi(market))


def broker_viewing_text(kind, broker_id, **slots):
    """Render broker-facing viewing copy using the broker's saved address."""
    from db.brokers import with_pronoun
    template = BROKER_VIEWING_TEXT[kind]
    home = slots.get("home")
    # FINAL345: a title that already starts with "Căn" ("Căn hộ 2PN ...") must not read "căn Căn hộ ...".
    if isinstance(home, str) and home[:4].casefold().rstrip() == "căn" and ("ăn {home}" in template):
        template = template.replace("Căn {home}", "{home_up}").replace("căn {home}", "{home_low}")
        slots = dict(slots, home_up=home[:1].upper() + home[1:], home_low=home[:1].lower() + home[1:])
    return with_pronoun(template.format(**slots), broker_id)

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
        noun = ru_form(count, ("объект", "объекта", "объектов"))
        return f"{count} {noun} · от {price}"
    return get("offer_block_meta", lang, n=count, price=price)


def get(kind, lang, **slots):
    if kind not in KINDS:
        raise KeyError(kind)
    template = _TEXT.get(lang, _EN)[kind]
    if lang == "vi" and kind in _NO_DOUBLE_CAN_KINDS:
        template = _home_no_double_can(template, slots.get("home"))
        home = str(slots.get("home") or "")
        slots = dict(slots, home_up=home[:1].upper() + home[1:], home_low=home[:1].lower() + home[1:])
    safe = {name: html.escape(str(value)) for name, value in slots.items()}
    defaults = {name: "—" for name in SLOTS_EXAMPLE}
    defaults.update(setting_slots(template, lang))      # RENTERCOPY 07/12: numbers from the live settings
    defaults.update(safe)
    return template.format_map(defaults)


def amenity_label(code, lang):
    """Customer-facing amenity label; broker listing labels remain unchanged."""
    if code == "kitchen" and lang in ("vi", "en"):
        return "Có bếp" if lang == "vi" else "Kitchen"
    from listings import listing_codes
    return listing_codes.label("amenities", code, lang)


def edit_note_kind(miniapp_edit=False):
    return "edit_note_miniapp" if miniapp_edit else "edit_note_temp"


# KHO (owner decisions 05/11/2026): stock page, area price numbers (S2/S6/S3b). English is the source copy
# (.coord/clientbot/kho-market-wording-draft.md, approved 05/11); Vietnamese follows the [[You]] address rule.
KHO_KINDS = tuple((
    "kho_page_title kho_title kho_hint kho_sort kho_from_price kho_incomplete_heading kho_loading "
    "kho_empty_title kho_empty_body kho_btn_edit kho_btn_back kho_error_title kho_error_body kho_btn_retry "
    "kho_expired_title kho_expired_body kho_btn_reopen kho_btn_select kho_btn_ask kho_btn_ask_one "
    "kho_view_list kho_view_grid market_line market_line_noffers market_none market_beds market_studio "
    "price_below price_about price_above btn_kho notice_no_offer_stock notice_no_offer_stock_ask "
    "notice_kho_invite_1 notice_kho_invite_2"
).split())
KINDS = KINDS + KHO_KINDS
_KHO_TRANSLATIONS = {
    "en": {
        "kho_page_title": "Homes that fit your request", "kho_title": "Homes that match your request",
        "kho_hint": "Tick the homes you want to view. The agents who list them will get your request.",
        "kho_sort": "Homes: {n} · lowest price first, best price per home", "kho_from_price": "from {price}/month",
        "kho_incomplete_heading": "Listings with less detail", "kho_loading": "Looking through more homes on TrueNest…",
        "kho_empty_title": "No matching homes yet",
        "kho_empty_body": "No home on TrueNest fits your budget, area and bedrooms yet. Raising the budget or adding an area usually helps.",
        "kho_btn_edit": "Edit request", "kho_btn_back": "Back to chat",
        "kho_error_title": "Couldn’t load more homes", "kho_error_body": "The connection is unstable. Your request is safe.",
        "kho_btn_retry": "Try again", "kho_expired_title": "Session expired",
        "kho_expired_body": "Close this page and reopen it from the bot’s message.", "kho_btn_reopen": "Reopen",
        "kho_btn_select": "Select homes to view", "kho_btn_ask": "Ask to view {n} homes", "kho_btn_ask_one": "Ask to view 1 home",
        "kho_view_list": "List", "kho_view_grid": "Grid",
        "market_line": "Typical price in this area: {area}, {beds} — around {median}/month, most {p25}–{p75} ({n} listings, last 30 days to {date}).",
        "market_line_noffers": "Typical price in this area: {beds} in {area} is usually {p25}–{p75}/month, around {median} ({n} listings, last 30 days to {date}).",
        "market_none": "Not enough price data for this area yet.", "market_beds": "{n}-bed", "market_studio": "studio",
        "price_below": "{x}% below the typical price in this area", "price_about": "About the typical price in this area",
        "price_above": "{x}% above the typical price in this area", "btn_kho": "Browse matching homes",
        "notice_no_offer_stock": "No agent has sent you an offer yet. More homes on TrueNest already match your request.",
        "notice_no_offer_stock_ask": "Want to browse them?",
        # KHOINVITE 09/12 (Khanh duyệt 09/12)
        "notice_kho_invite_1": "Not many agents have sent you offers yet. The TrueNest stock already has homes that match your request. Want to take a look?",
        "notice_kho_invite_2": "You have offers, but no viewing is confirmed yet. The TrueNest stock has more homes that match your request. Want to take a look?",
    },
    "vi": {
        "kho_page_title": "Căn hợp yêu cầu của [[you]]", "kho_title": "Căn khớp yêu cầu của [[you]]",
        "kho_hint": "Tích căn muốn xem. Môi giới có căn đó sẽ nhận yêu cầu.",
        "kho_sort": "{n} căn · giá thấp trước, giá thấp nhất mỗi căn", "kho_from_price": "từ {price}/tháng",
        "kho_incomplete_heading": "Tin chưa đầy đủ thông tin", "kho_loading": "Đang tìm căn hợp yêu cầu…",
        "kho_empty_title": "Chưa có căn nào khớp",
        "kho_empty_body": "TrueNest chưa có căn hợp ngân sách, khu vực và số phòng ngủ của [[you]]. Nới ngân sách hoặc thêm khu vực thường cho nhiều căn hơn.",
        "kho_btn_edit": "Sửa yêu cầu", "kho_btn_back": "Quay lại tin nhắn",
        "kho_error_title": "Không tải được các căn hợp yêu cầu", "kho_error_body": "Kết nối mạng đang không ổn định. Yêu cầu của [[you]] vẫn còn nguyên.",
        "kho_btn_retry": "Thử lại", "kho_expired_title": "Phiên đã hết hạn",
        "kho_expired_body": "Hãy đóng rồi mở lại trang này từ tin nhắn của bot.", "kho_btn_reopen": "Mở lại",
        "kho_btn_select": "Chọn căn để xin xem", "kho_btn_ask": "Xin xem {n} căn", "kho_btn_ask_one": "Xin xem 1 căn",
        "kho_view_list": "Danh sách", "kho_view_grid": "Lưới",
        "market_line": "Giá phổ biến của khu: {area}, {beds} — quanh {median}/tháng, phần lớn {p25}–{p75} ({n} tin, 30 ngày tới {date}).",
        "market_line_noffers": "Giá phổ biến của khu: căn {beds} ở {area} thường {p25}–{p75}/tháng, quanh mức {median} ({n} tin, 30 ngày tới {date}).",
        "market_none": "Chưa đủ dữ liệu giá khu này.", "market_beds": "{n}PN", "market_studio": "studio",
        "price_below": "Thấp hơn giá phổ biến của khu {x}%", "price_about": "Gần bằng giá phổ biến của khu",
        "price_above": "Cao hơn giá phổ biến của khu {x}%", "btn_kho": "Xem căn hợp yêu cầu",
        "notice_no_offer_stock": "Chưa có môi giới nào gửi đề xuất. Danh mục TrueNest đã có sẵn các căn khớp yêu cầu của [[you]].",
        "notice_no_offer_stock_ask": "[[You]] muốn xem thử không?",
        # KHOINVITE 09/12 (Khanh duyệt 09/12)
        "notice_kho_invite_1": "Đề xuất từ môi giới cho yêu cầu của [[you]] hiện vẫn còn ít. TrueNest đã có sẵn các căn khớp yêu cầu của [[you]], [[you]] xem thử nhé?",
        "notice_kho_invite_2": "[[You]] đã nhận được đề xuất nhưng chưa chốt được lịch xem nào. TrueNest còn các căn khớp yêu cầu của [[you]], [[you]] xem thêm nhé?",
    },
    "ru": {
        "kho_page_title": "Жильё по вашему запросу", "kho_title": "Жильё по вашему запросу",
        "kho_hint": "Отметьте жильё, которое хотите посмотреть. Риелторы, у которых оно есть, получат ваш запрос.",
        "kho_sort": "Вариантов: {n} · сначала дешевле, лучшая цена за каждый объект", "kho_from_price": "от {price}/мес.",
        "kho_incomplete_heading": "Объявления с неполной информацией", "kho_loading": "Ищем в каталоге TrueNest…",
        "kho_empty_title": "Подходящего жилья пока нет",
        "kho_empty_body": "В каталоге нет жилья под ваш бюджет, район и число спален. Обычно помогает поднять бюджет или добавить район.",
        "kho_btn_edit": "Изменить запрос", "kho_btn_back": "Вернуться в чат",
        "kho_error_title": "Не удалось загрузить каталог", "kho_error_body": "Соединение нестабильно. Ваш запрос сохранён.",
        "kho_btn_retry": "Повторить", "kho_expired_title": "Сессия истекла",
        "kho_expired_body": "Закройте страницу и откройте её снова из сообщения бота.", "kho_btn_reopen": "Открыть снова",
        "kho_btn_select": "Выберите жильё для просмотра", "kho_btn_ask": "Запросить просмотр жилья: {n}",
        "kho_btn_ask_one": "Запросить просмотр: 1", "kho_view_list": "Список", "kho_view_grid": "Сетка",
        "market_line": "Типичная цена в районе: {area}, {beds} — около {median}/мес., чаще всего {p25}–{p75} (объявлений: {n}, 30 дней до {date}).",
        "market_line_noffers": "Обычно в районе {area} жильё ({beds}) стоит {p25}–{p75}/мес., около {median} (объявлений: {n}, 30 дней до {date}).",
        "market_none": "Пока недостаточно данных о ценах в этом районе.", "market_beds": "{n}-комн.", "market_studio": "студия",
        "price_below": "На {x}% ниже типичной цены в районе", "price_about": "Примерно по типичной цене в районе",
        "price_above": "На {x}% выше типичной цены в районе", "btn_kho": "Смотреть подходящее жильё",
        "notice_no_offer_stock": "Пока ни один риелтор не прислал предложение. В каталоге TrueNest уже есть жильё под ваш запрос.",
        "notice_no_offer_stock_ask": "Хотите посмотреть?",
        # KHOINVITE 09/12: bản ko/zh/ru viết tạm, chờ soát chéo
        "notice_kho_invite_1": "Предложений по вашему запросу пока мало. В каталоге TrueNest уже есть подходящие варианты. Хотите посмотреть?",
        "notice_kho_invite_2": "Предложения у вас уже есть, но просмотр пока не назначен. В каталоге TrueNest есть ещё варианты под ваш запрос. Посмотрите?",
    },
    "zh": {
        "kho_page_title": "符合您需求的房源", "kho_title": "符合您需求的房源",
        "kho_hint": "勾选想看的房源，发布这些房源的经纪人会收到您的请求。",
        "kho_sort": "{n} 套 · 价格从低到高，每套取最低价", "kho_from_price": "{price}/月起",
        "kho_incomplete_heading": "信息不完整的房源", "kho_loading": "正在 TrueNest 房源库中查找…",
        "kho_empty_title": "暂无符合的房源",
        "kho_empty_body": "房源库中暂无符合您预算、区域和卧室数的房源。提高预算或增加区域通常会有更多选择。",
        "kho_btn_edit": "修改需求", "kho_btn_back": "返回聊天",
        "kho_error_title": "无法加载房源库", "kho_error_body": "网络不稳定。您的需求仍然保留。",
        "kho_btn_retry": "重试", "kho_expired_title": "会话已过期",
        "kho_expired_body": "请关闭此页面，然后从机器人消息中重新打开。", "kho_btn_reopen": "重新打开",
        "kho_btn_select": "选择要看的房源", "kho_btn_ask": "申请看 {n} 套", "kho_btn_ask_one": "申请看 1 套",
        "kho_view_list": "列表", "kho_view_grid": "网格",
        "market_line": "本区常见价格：{area}，{beds} — 约 {median}/月，多数在 {p25}–{p75}（{n} 条房源，截至 {date} 的 30 天）。",
        "market_line_noffers": "本区常见价格：{area} 的 {beds} 通常为 {p25}–{p75}/月，约 {median}（{n} 条房源，截至 {date} 的 30 天）。",
        "market_none": "该区域的价格数据暂时不足。", "market_beds": "{n} 室", "market_studio": "开间",
        "price_below": "比本区常见价格低 {x}%", "price_about": "与本区常见价格相近",
        "price_above": "比本区常见价格高 {x}%", "btn_kho": "查看匹配房源",
        "notice_no_offer_stock": "还没有经纪人发送推荐。TrueNest 房源库中已有符合您需求的房源。",
        "notice_no_offer_stock_ask": "要看看吗？",
        # KHOINVITE 09/12: bản ko/zh/ru viết tạm, chờ soát chéo
        "notice_kho_invite_1": "目前收到的推荐还不多。TrueNest 房源库中已有符合您需求的房源，要看看吗？",
        "notice_kho_invite_2": "您已收到推荐，但还没有确定看房时间。TrueNest 房源库中还有符合您需求的房源，要再看看吗？",
    },
    "ko": {
        "kho_page_title": "요청에 맞는 매물", "kho_title": "요청에 맞는 매물",
        "kho_hint": "보고 싶은 매물을 선택해 주세요. 해당 매물을 가진 중개인이 요청을 받습니다.",
        "kho_sort": "매물 {n}개 · 낮은 가격순, 매물별 최저가", "kho_from_price": "월 {price}부터",
        "kho_incomplete_heading": "정보가 부족한 매물", "kho_loading": "TrueNest 매물함에서 찾는 중…",
        "kho_empty_title": "아직 맞는 매물이 없습니다",
        "kho_empty_body": "예산, 지역, 침실 수에 맞는 매물이 아직 없습니다. 예산을 늘리거나 지역을 추가하면 보통 더 많이 나옵니다.",
        "kho_btn_edit": "요청 수정", "kho_btn_back": "채팅으로 돌아가기",
        "kho_error_title": "매물함을 불러오지 못했습니다", "kho_error_body": "연결이 불안정합니다. 요청은 그대로 저장되어 있습니다.",
        "kho_btn_retry": "다시 시도", "kho_expired_title": "세션이 만료되었습니다",
        "kho_expired_body": "이 페이지를 닫고 봇 메시지에서 다시 열어 주세요.", "kho_btn_reopen": "다시 열기",
        "kho_btn_select": "볼 매물을 선택하세요", "kho_btn_ask": "매물 {n}개 보기 요청", "kho_btn_ask_one": "매물 1개 보기 요청",
        "kho_view_list": "목록", "kho_view_grid": "격자",
        "market_line": "이 지역 일반 시세: {area}, {beds} — 월 약 {median}, 대부분 {p25}–{p75} (매물 {n}건, {date}까지 30일).",
        "market_line_noffers": "이 지역 일반 시세: {area}의 {beds} 매물은 보통 월 {p25}–{p75}, 약 {median} (매물 {n}건, {date}까지 30일).",
        "market_none": "이 지역의 가격 데이터가 아직 부족합니다.", "market_beds": "침실 {n}개", "market_studio": "원룸",
        "price_below": "이 지역 일반 시세보다 {x}% 낮음", "price_about": "이 지역 일반 시세와 비슷함",
        "price_above": "이 지역 일반 시세보다 {x}% 높음", "btn_kho": "맞는 매물 보기",
        "notice_no_offer_stock": "아직 제안을 보낸 중개인이 없습니다. TrueNest 매물함에 요청에 맞는 매물이 이미 있습니다.",
        "notice_no_offer_stock_ask": "둘러보시겠어요?",
        # KHOINVITE 09/12: bản ko/zh/ru viết tạm, chờ soát chéo
        "notice_kho_invite_1": "아직 받은 제안이 많지 않습니다. TrueNest 매물함에 요청에 맞는 매물이 이미 있습니다. 둘러보시겠어요?",
        "notice_kho_invite_2": "제안은 받으셨지만 아직 확정된 방문 일정이 없습니다. TrueNest 매물함에 맞는 매물이 더 있습니다. 둘러보시겠어요?",
    },
}
for _lang, _translations in _KHO_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

# 2C renter hub, privacy/history and flat Offers controls (owner 06/11/2026).
# English is the reference; every translation keeps the same placeholders.
HUB_KINDS = tuple((
    "btn_hub hub_title hub_today hub_pick_title hub_pick_count hub_row_offers hub_row_schedule hub_row_request hub_row_kho hub_row_privacy "
    "hub_row_offers_sub hub_row_schedule_sub hub_row_kho_sub hub_row_privacy_sub "
    "hub_today_viewing hub_today_viewing_sub hub_today_debrief hub_today_debrief_sub hub_today_review hub_today_review_sub "
    "hub_today_keep hub_today_keep_sub hub_today_offers hub_today_kho hub_today_kho_sub hub_count_homes "
    "hub_status_open hub_status_proposed hub_status_chosen hub_status_closed hub_status_expired "
    "hub_loading hub_empty_title hub_empty_body hub_error hub_expired hub_retry hub_open_bot "
    "privacy_title privacy_contacts privacy_contacts_closed privacy_kept privacy_history privacy_kept_sub privacy_history_sub "
    "history_title history_empty history_note_empty history_loading history_error history_expired history_retry "
    "offer_filter offer_filter_title offer_filter_area offer_filter_price offer_filter_clear offer_filter_apply "
    "offer_skip offer_unskip offer_undo offer_skipped_count offer_shortlist offer_shortlisted "
    "offer_home_booked offer_best_first"
).split())
# Offer controls remain part of the Offers screen's public text contract too.
# Keeping them in HUB_KINDS lets the public bootstrap expose every 2C phrase.
OFFER_KINDS = OFFER_KINDS + tuple(kind for kind in HUB_KINDS if kind.startswith("offer_"))
KINDS = KINDS + HUB_KINDS
_HUB_TRANSLATIONS = {
    "en": {
        "btn_hub": "Home", "hub_title": "Your rental", "hub_today": "Today",
        "hub_pick_title": "Your requests", "hub_pick_count": "{n} open",
        "hub_row_offers": "Offers", "hub_row_schedule": "Viewing schedule", "hub_row_request": "My request",
        "hub_row_kho": "Homes that fit your request", "hub_row_privacy": "Privacy & profile",
        "hub_row_offers_sub": "Homes agents sent you", "hub_row_schedule_sub": "Times and confirmed viewings",
        "hub_row_kho_sub": "Matching your request", "hub_row_privacy_sub": "Contacts, saved homes and history",
        "hub_today_viewing": "Upcoming viewing", "hub_today_viewing_sub": "Homes: {n} · {time}",
        "hub_today_debrief": "How was the viewing?", "hub_today_debrief_sub": "Add a quick note for each home",
        "hub_today_review": "Rate your agent", "hub_today_review_sub": "Optional, only TrueNest sees it",
        "hub_today_keep": "Keep these homes?", "hub_today_keep_sub": "Choose which homes to keep after your request closes",
        "hub_today_offers": "New offers", "hub_today_kho": "More matching homes",
        "hub_today_kho_sub": "Browse more homes on TrueNest", "hub_count_homes": "Homes: {n}",
        "hub_status_open": "Searching", "hub_status_proposed": "Searching", "hub_status_chosen": "Searching",
        "hub_status_closed": "Closed", "hub_status_expired": "Expired",
        "hub_loading": "Loading your rental page…", "hub_empty_title": "No rental request yet",
        "hub_empty_body": "Create a request in the renter bot to start receiving homes.",
        "hub_error": "Couldn’t load your rental page.", "hub_expired": "This session has expired.",
        "hub_retry": "Try again", "hub_open_bot": "Open renter bot",
        "privacy_title": "Privacy & profile", "privacy_contacts": "Who has your number",
        "privacy_contacts_closed": "No one has received it", "privacy_kept": "Saved homes",
        "privacy_history": "Viewed-home history", "privacy_kept_sub": "Homes you want to keep",
        "privacy_history_sub": "Your notes after each viewing", "history_title": "Viewed-home history",
        "history_empty": "No completed viewings yet", "history_note_empty": "No note",
        "history_loading": "Loading viewing history…", "history_error": "Couldn’t load viewing history.",
        "history_expired": "This session has expired.", "history_retry": "Try again",
        "offer_filter": "Filter", "offer_filter_title": "Filter offers", "offer_filter_area": "Area",
        "offer_filter_price": "Maximum monthly price", "offer_filter_clear": "Clear filters",
        "offer_filter_apply": "Show results ({n})", "offer_skip": "Skip", "offer_unskip": "Show again",
        "offer_undo": "Undo", "offer_skipped_count": "Skipped: {n}", "offer_shortlist": "Shortlist",
        "offer_shortlisted": "Shortlisted", "offer_home_booked": "This home already has a confirmed viewing, so it can't be skipped.",
        "offer_best_first": "Best match first",
    },
    "vi": {
        "btn_hub": "Trang chính", "hub_title": "Trang thuê nhà", "hub_today": "Hôm nay",
        "hub_pick_title": "Chọn yêu cầu", "hub_pick_count": "{n} đang mở",
        "hub_row_offers": "Đề xuất", "hub_row_schedule": "Lịch xem", "hub_row_request": "Yêu cầu của [[you]]",
        "hub_row_kho": "Căn hợp yêu cầu của [[you]]", "hub_row_privacy": "Riêng tư & hồ sơ",
        "hub_row_offers_sub": "Căn môi giới gửi cho [[you]]", "hub_row_schedule_sub": "Giờ hẹn và lịch đã chốt",
        "hub_row_kho_sub": "Thêm căn khớp yêu cầu", "hub_row_privacy_sub": "Liên hệ, căn đã giữ và lịch sử",
        "hub_today_viewing": "Sắp tới giờ xem", "hub_today_viewing_sub": "{n} căn · {time}",
        "hub_today_debrief": "Buổi xem thế nào?", "hub_today_debrief_sub": "Ghi nhanh cảm nhận từng căn",
        "hub_today_review": "Đánh giá môi giới", "hub_today_review_sub": "Không bắt buộc, chỉ TrueNest xem",
        "hub_today_keep": "Giữ lại các căn này?", "hub_today_keep_sub": "Chọn căn muốn giữ sau khi đóng yêu cầu",
        "hub_today_offers": "Đề xuất mới", "hub_today_kho": "Có thêm căn khớp",
        "hub_today_kho_sub": "Xem các căn hợp yêu cầu", "hub_count_homes": "{n} căn",
        "hub_status_open": "Đang tìm", "hub_status_proposed": "Đang tìm", "hub_status_chosen": "Đang tìm",
        "hub_status_closed": "Đã đóng", "hub_status_expired": "Hết hạn",
        "hub_loading": "Đang tải trang chính…", "hub_empty_title": "Chưa có yêu cầu thuê nhà",
        "hub_empty_body": "Tạo yêu cầu trong bot khách thuê để bắt đầu nhận căn.",
        "hub_error": "Không tải được trang chính.", "hub_expired": "Phiên đã hết hạn.",
        "hub_retry": "Thử lại", "hub_open_bot": "Mở bot khách thuê",
        "privacy_title": "Riêng tư & hồ sơ", "privacy_contacts": "Ai có số của [[you]]",
        "privacy_contacts_closed": "Chưa ai nhận số", "privacy_kept": "Căn đã giữ",
        "privacy_history": "Lịch sử căn đã xem", "privacy_kept_sub": "Căn [[you]] muốn giữ lại",
        "privacy_history_sub": "Kèm ghi chú sau mỗi buổi xem", "history_title": "Lịch sử căn đã xem",
        "history_empty": "Chưa có buổi xem nào hoàn tất", "history_note_empty": "Chưa ghi chú",
        "history_loading": "Đang tải lịch sử…", "history_error": "Không tải được lịch sử căn đã xem.",
        "history_expired": "Phiên đã hết hạn.", "history_retry": "Thử lại",
        "offer_filter": "Lọc", "offer_filter_title": "Lọc đề xuất", "offer_filter_area": "Khu vực",
        "offer_filter_price": "Giá tối đa mỗi tháng", "offer_filter_clear": "Xóa lọc",
        "offer_filter_apply": "Xem {n} căn", "offer_skip": "Bỏ qua", "offer_unskip": "Hiện lại",
        "offer_undo": "Hoàn tác", "offer_skipped_count": "Đã bỏ qua {n} căn", "offer_shortlist": "Lưu",
        "offer_shortlisted": "Đã lưu", "offer_home_booked": "Căn này đã có lịch xem được chốt nên không bỏ qua được.",
        "offer_best_first": "Khớp nhất trước",
    },
    "ru": {
        "btn_hub": "Главная", "hub_title": "Аренда жилья", "hub_today": "Сегодня",
        "hub_pick_title": "Ваши запросы", "hub_pick_count": "{n} открыто",
        "hub_row_offers": "Предложения", "hub_row_schedule": "Расписание просмотров", "hub_row_request": "Мой запрос",
        "hub_row_kho": "Жильё по вашему запросу", "hub_row_privacy": "Приватность и профиль",
        "hub_row_offers_sub": "Жильё, которое вам прислали риелторы", "hub_row_schedule_sub": "Время и подтверждённые просмотры",
        "hub_row_kho_sub": "Ещё жильё по запросу", "hub_row_privacy_sub": "Контакты, избранное и история",
        "hub_today_viewing": "Скоро просмотр", "hub_today_viewing_sub": "Объектов: {n} · {time}",
        "hub_today_debrief": "Как прошёл просмотр?", "hub_today_debrief_sub": "Оставьте заметку о каждом объекте",
        "hub_today_review": "Оцените риелтора", "hub_today_review_sub": "Необязательно, видно только TrueNest",
        "hub_today_keep": "Сохранить это жильё?", "hub_today_keep_sub": "Выберите, что оставить после запроса",
        "hub_today_offers": "Новые предложения", "hub_today_kho": "Есть ещё подходящие варианты",
        "hub_today_kho_sub": "Открыть каталог TrueNest", "hub_count_homes": "Объектов: {n}",
        "hub_status_open": "Идёт поиск", "hub_status_proposed": "Идёт поиск", "hub_status_chosen": "Идёт поиск",
        "hub_status_closed": "Закрыт", "hub_status_expired": "Истёк",
        "hub_loading": "Загружаем главную…", "hub_empty_title": "Запроса на аренду пока нет",
        "hub_empty_body": "Создайте запрос в боте для арендаторов, чтобы начать получать варианты.", "hub_error": "Не удалось загрузить главную.",
        "hub_expired": "Сессия истекла.", "hub_retry": "Повторить", "hub_open_bot": "Открыть бот",
        "privacy_title": "Приватность и профиль", "privacy_contacts": "У кого есть ваш номер",
        "privacy_contacts_closed": "Контакт ещё никто не получил", "privacy_kept": "Сохранённое жильё",
        "privacy_history": "История просмотров", "privacy_kept_sub": "Жильё, которое вы хотите оставить",
        "privacy_history_sub": "Ваши заметки после просмотров", "history_title": "История просмотров",
        "history_empty": "Завершённых просмотров пока нет", "history_note_empty": "Без заметки",
        "history_loading": "Загружаем историю…", "history_error": "Не удалось загрузить историю.",
        "history_expired": "Сессия истекла.", "history_retry": "Повторить", "offer_filter": "Фильтр",
        "offer_filter_title": "Фильтр предложений", "offer_filter_area": "Район",
        "offer_filter_price": "Максимальная цена в месяц", "offer_filter_clear": "Сбросить",
        "offer_filter_apply": "Показать объектов: {n}", "offer_skip": "Пропустить", "offer_unskip": "Показать снова",
        "offer_undo": "Отменить пропуск", "offer_skipped_count": "Пропущено объектов: {n}",
        "offer_shortlist": "В шорт-лист", "offer_shortlisted": "В шорт-листе",
        "offer_home_booked": "Для этого жилья уже подтверждён просмотр, поэтому его нельзя пропустить.",
        "offer_best_first": "Сначала лучшие совпадения",
    },
    "zh": {
        "btn_hub": "主页", "hub_title": "租房主页", "hub_today": "今天", "hub_pick_title": "你的需求",
        "hub_pick_count": "{n} 个进行中", "hub_row_offers": "推荐",
        "hub_row_schedule": "看房日程", "hub_row_request": "我的需求", "hub_row_kho": "符合您需求的房源",
        "hub_row_privacy": "隐私与资料", "hub_row_offers_sub": "经纪人发来的房源",
        "hub_row_schedule_sub": "时间和已确认看房", "hub_row_kho_sub": "更多符合需求的房源",
        "hub_row_privacy_sub": "联系方式、收藏和历史", "hub_today_viewing": "即将看房",
        "hub_today_viewing_sub": "{n} 套 · {time}", "hub_today_debrief": "看房体验如何？",
        "hub_today_debrief_sub": "为每套房留下简短备注", "hub_today_review": "评价经纪人", "hub_today_review_sub": "选填，仅TrueNest可见",
        "hub_today_keep": "保留这些房源？",
        "hub_today_keep_sub": "需求结束后选择要保留的房源", "hub_today_offers": "新推荐",
        "hub_today_kho": "还有匹配房源", "hub_today_kho_sub": "浏览 TrueNest 房源库", "hub_count_homes": "{n} 套房源",
        "hub_status_open": "正在寻找", "hub_status_proposed": "正在寻找", "hub_status_chosen": "正在寻找",
        "hub_status_closed": "已关闭", "hub_status_expired": "已过期", "hub_loading": "正在加载主页…",
        "hub_empty_title": "还没有租房需求", "hub_empty_body": "请在租客机器人中创建需求，以开始接收房源。",
        "hub_error": "无法加载主页。", "hub_expired": "会话已过期。", "hub_retry": "重试", "hub_open_bot": "打开租客机器人",
        "privacy_title": "隐私与资料", "privacy_contacts": "谁有您的号码", "privacy_contacts_closed": "还没有人收到",
        "privacy_kept": "已收藏房源", "privacy_history": "看房历史", "privacy_kept_sub": "想保留的房源",
        "privacy_history_sub": "每次看房后的备注", "history_title": "看房历史", "history_empty": "暂无已完成的看房",
        "history_note_empty": "无备注", "history_loading": "正在加载历史…", "history_error": "无法加载看房历史。",
        "history_expired": "会话已过期。", "history_retry": "重试", "offer_filter": "筛选",
        "offer_filter_title": "筛选推荐", "offer_filter_area": "区域", "offer_filter_price": "每月最高价格",
        "offer_filter_clear": "清除筛选", "offer_filter_apply": "查看 {n} 套", "offer_skip": "跳过",
        "offer_unskip": "重新显示", "offer_undo": "撤销", "offer_skipped_count": "已跳过 {n} 套",
        "offer_shortlist": "加入候选", "offer_shortlisted": "已加入候选",
        "offer_home_booked": "此房源已有已确认的看房安排，因此无法跳过。", "offer_best_first": "最佳匹配优先",
    },
    "ko": {
        "btn_hub": "홈", "hub_title": "내 임대", "hub_today": "오늘", "hub_pick_title": "요청 선택",
        "hub_pick_count": "{n}개 진행 중", "hub_row_offers": "추천",
        "hub_row_schedule": "방문 일정", "hub_row_request": "내 요청", "hub_row_kho": "요청에 맞는 매물",
        "hub_row_privacy": "개인정보 및 프로필", "hub_row_offers_sub": "중개인이 보낸 매물",
        "hub_row_schedule_sub": "시간 및 확정된 방문", "hub_row_kho_sub": "요청에 맞는 더 많은 매물",
        "hub_row_privacy_sub": "연락처, 저장 매물 및 기록", "hub_today_viewing": "곧 방문 예정",
        "hub_today_viewing_sub": "매물 {n}개 · {time}", "hub_today_debrief": "방문은 어떠셨나요?",
        "hub_today_debrief_sub": "각 매물에 짧은 메모를 남겨 주세요", "hub_today_review": "중개인 평가하기", "hub_today_review_sub": "선택 사항, TrueNest만 봅니다",
        "hub_today_keep": "이 매물을 보관할까요?",
        "hub_today_keep_sub": "요청 종료 후 보관할 매물을 선택해 주세요", "hub_today_offers": "새 추천",
        "hub_today_kho": "맞는 매물이 더 있습니다", "hub_today_kho_sub": "TrueNest 매물함 둘러보기",
        "hub_count_homes": "매물 {n}개", "hub_status_open": "찾는 중", "hub_status_proposed": "찾는 중",
        "hub_status_chosen": "찾는 중", "hub_status_closed": "종료됨", "hub_status_expired": "만료됨",
        "hub_loading": "내 임대 페이지를 불러오는 중…", "hub_empty_title": "아직 임대 요청이 없습니다",
        "hub_empty_body": "매물을 받기 시작하려면 임차인 봇에서 요청을 만들어 주세요.", "hub_error": "내 임대 페이지를 불러오지 못했습니다.",
        "hub_expired": "세션이 만료되었습니다.", "hub_retry": "다시 시도", "hub_open_bot": "임차인 봇 열기",
        "privacy_title": "개인정보 및 프로필", "privacy_contacts": "누가 내 번호를 갖고 있나요",
        "privacy_contacts_closed": "아직 받은 사람이 없습니다", "privacy_kept": "저장한 매물",
        "privacy_history": "방문 기록", "privacy_kept_sub": "보관하고 싶은 매물",
        "privacy_history_sub": "방문 후 남긴 메모", "history_title": "방문 기록", "history_empty": "완료된 방문이 없습니다",
        "history_note_empty": "메모 없음", "history_loading": "기록을 불러오는 중…", "history_error": "기록을 불러오지 못했습니다.",
        "history_expired": "세션이 만료되었습니다.", "history_retry": "다시 시도", "offer_filter": "필터",
        "offer_filter_title": "추천 필터", "offer_filter_area": "지역", "offer_filter_price": "월 최대 가격",
        "offer_filter_clear": "필터 지우기", "offer_filter_apply": "매물 {n}개 보기", "offer_skip": "건너뛰기",
        "offer_unskip": "다시 표시", "offer_undo": "실행 취소", "offer_skipped_count": "건너뛴 매물 {n}개",
        "offer_shortlist": "후보에 추가", "offer_shortlisted": "후보에 추가됨",
        "offer_home_booked": "이 매물은 이미 방문 일정이 확정되어 건너뛸 수 없습니다.", "offer_best_first": "가장 잘 맞는 매물부터",
    },
}
for _lang, _translations in _HUB_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)


def hub_texts(lang):
    """Every 2C phrase with count/time placeholders left for domain and UI rendering."""
    language = lang if lang in ("vi", "en", "ru", "zh", "ko") else "en"
    return {kind: get(kind, language, n="{n}", time="{time}") for kind in HUB_KINDS}

_MONTHS_EN = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


_WEEKDAYS_EN = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def day_text(day, lang):
    """A calendar day for a renter screen: English reads 'Wed, 4 Nov' (Khanh 16/11), other languages keep dd/mm."""
    if lang == "en":
        return f"{_WEEKDAYS_EN[day.weekday()]}, {day.day} {_MONTHS_EN[day.month - 1]}"
    return day.strftime("%d/%m")


def stamp_text(local, lang):
    """Day and clock time of one moment: 'Wed, 4 Nov, 09:00' in English, '09:00 04/11' elsewhere."""
    if lang == "en":
        return f"{day_text(local, lang)}, {local:%H:%M}"
    return local.strftime("%H:%M %d/%m")


def rooms_text(beds, baths, lang):
    """Bedrooms and bathrooms line; English says '1 bed' / '1 bath' for exactly one."""
    if lang == "en":
        def one(number, word):
            return f"{number} {word}" if str(number) == "1" else f"{number} {word}s"
        return f"{one(beds, 'bed')} · {one(baths, 'bath')}"
    return get("offer_rooms", lang, beds=beds, baths=baths)


def market_date(value, lang):
    """The data date of a market cell (ISO day) in the reader's language."""
    import datetime as _dt
    try:
        day = _dt.date.fromisoformat(str(value))
    except (TypeError, ValueError):
        return "—"
    if lang == "en":
        return day_text(day, lang)
    if lang == "zh":
        return f"{day.month}月{day.day}日"
    if lang == "ko":
        return f"{day.month}월 {day.day}일"
    return day.strftime("%d/%m")


def kho_texts(lang):
    """Every kho page phrase, {n}/{price} slots left for the page to fill."""
    return {kind: get(kind, lang, n="{n}", price="{price}") for kind in KHO_KINDS
            if kind.startswith("kho_") or kind == "market_none"}


# DEAL30 D8 (owner 07/11/2026): the neutral renter question after a broker reports a home as closing or closed.
# The text never says what the broker said (no broker, no word for closed/confirmed/reported). English is the source.
DEAL_CHECK_KINDS = ("deal_check_ask", "deal_check_deposited", "deal_check_negotiating",
                    "deal_check_not_renting", "deal_check_thanks")
KINDS = KINDS + DEAL_CHECK_KINDS
_DEAL_CHECK_TRANSLATIONS = {
    "en": {"deal_check_ask": "How is it going with {home}?", "deal_check_deposited": "Deposit paid / signed",
           "deal_check_negotiating": "Still negotiating", "deal_check_not_renting": "Not renting it",
           "deal_check_thanks": "Thanks, noted."},
    "vi": {"deal_check_ask": "Căn {home} của [[you]] giờ thế nào?", "deal_check_deposited": "Đã đặt cọc / ký",
           "deal_check_negotiating": "Đang thương lượng", "deal_check_not_renting": "Không thuê",
           "deal_check_thanks": "Cảm ơn [[you]], mình đã ghi lại."},
    "ru": {"deal_check_ask": "Как дела с объектом {home}?", "deal_check_deposited": "Залог внесён / договор подписан",
           "deal_check_negotiating": "Пока обсуждаем условия", "deal_check_not_renting": "Не буду снимать",
           "deal_check_thanks": "Спасибо, записали."},
    "zh": {"deal_check_ask": "{home} 目前进展如何？", "deal_check_deposited": "已付定金 / 已签约",
           "deal_check_negotiating": "仍在协商", "deal_check_not_renting": "不租了",
           "deal_check_thanks": "谢谢，已记录。"},
    "ko": {"deal_check_ask": "{home} 진행 상황은 어떤가요?", "deal_check_deposited": "보증금 납부 / 계약 완료",
           "deal_check_negotiating": "아직 협의 중", "deal_check_not_renting": "임대하지 않음",
           "deal_check_thanks": "감사합니다. 기록해 두었습니다."},
}
for _lang, _translations in _DEAL_CHECK_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

# RENTERUI2 Q1 (owner 08/11/2026): detail action, appended for the shared text contract.
OFFER_KINDS = OFFER_KINDS + ("offer_pick_home",)
KINDS = KINDS + ("offer_pick_home",)
_EN["offer_pick_home"] = "Choose this home"
_VI["offer_pick_home"] = "Chọn căn này"
_RU["offer_pick_home"] = "Выбрать этот дом"
_ZH["offer_pick_home"] = "选择此房源"
_KO["offer_pick_home"] = "이 매물 선택"

# RENTERUI2 final gate (owner 09/11/2026): append-only state copy and separate detail spec labels.
_RENTERUI2_GATE_KINDS = ("renter_reopen_bot", "offer_row_bedrooms", "offer_row_bathrooms")
OFFER_KINDS = OFFER_KINDS + _RENTERUI2_GATE_KINDS + ("hub_open_bot",)
HUB_KINDS = HUB_KINDS + ("renter_reopen_bot",)
KINDS = KINDS + _RENTERUI2_GATE_KINDS
PUBLIC_MINIAPP_EXTRA_TEXT_KINDS = _RENTERUI2_GATE_KINDS + ("hub_open_bot",)
_RENTERUI2_GATE_TRANSLATIONS = {
    "en": {"renter_reopen_bot": "Reopen this page from the renter bot.",
           "offer_row_bedrooms": "Bedrooms", "offer_row_bathrooms": "Bathrooms"},
    "vi": {"renter_reopen_bot": "Hãy mở lại trang này từ bot khách thuê.",
           "offer_row_bedrooms": "Phòng ngủ", "offer_row_bathrooms": "Phòng tắm"},
    "ru": {"renter_reopen_bot": "Снова откройте эту страницу из бота для арендаторов.",
           "offer_row_bedrooms": "Спальни", "offer_row_bathrooms": "Ванные"},
    "zh": {"renter_reopen_bot": "请从租客机器人重新打开此页面。",
           "offer_row_bedrooms": "卧室", "offer_row_bathrooms": "卫生间"},
    "ko": {"renter_reopen_bot": "임차인 봇에서 이 페이지를 다시 열어 주세요.",
           "offer_row_bedrooms": "침실", "offer_row_bathrooms": "욕실"},
}
for _lang, _translations in _RENTERUI2_GATE_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

# RENTERUI4 (owner 08/11/2026): copy for the separate booked-viewings screen.
_RENTERUI4_KINDS = tuple((
    "booked_title booked_subtitle booked_waiting_title booked_waiting_line booked_call "
    "booked_cancel booked_empty_title booked_empty_body booked_go_schedule booked_session_title "
    "booked_session_body booked_pack_more booked_pack_checks schedule_booked_link schedule_send_count"
).split())
SCHEDULE_KINDS = SCHEDULE_KINDS + _RENTERUI4_KINDS
KINDS = KINDS + _RENTERUI4_KINDS
_RENTERUI4_TRANSLATIONS = {
    "en": {
        "booked_title": "Booked viewings", "booked_subtitle": "Your confirmed viewing times.",
        "booked_waiting_title": "Waiting for a time", "booked_waiting_line": "Homes: {homes} · Time slots sent: {n}",
        "booked_call": "Call", "booked_cancel": "Can't make it",
        "booked_empty_title": "No viewing booked yet", "booked_empty_body": "Pick the times you're free so an agent can confirm one.",
        "booked_go_schedule": "Choose time slots", "booked_session_title": "Session ended",
        "booked_session_body": "Please open the mini app again.", "booked_pack_more": "See all 7",
        "booked_pack_checks": "Before you leave", "schedule_booked_link": "Booked viewings",
        "schedule_send_count": "Send time slots ({n})",
    },
    "vi": {
        "booked_title": "Lịch đã đặt", "booked_subtitle": "Các giờ xem nhà đã được xác nhận.",
        "booked_waiting_title": "Đang chờ chốt giờ", "booked_waiting_line": "{homes} căn · đã gửi {n} khung rảnh",
        "booked_call": "Gọi", "booked_cancel": "Mình không đi được",
        "booked_empty_title": "Chưa có lịch xem", "booked_empty_body": "Chọn giờ rảnh để môi giới chốt một giờ.",
        "booked_go_schedule": "Chọn giờ rảnh", "booked_session_title": "Phiên đã hết",
        "booked_session_body": "Vui lòng mở lại mini app.", "booked_pack_more": "Xem cả 7",
        "booked_pack_checks": "Trước khi đi", "schedule_booked_link": "Lịch đã đặt",
        "schedule_send_count": "Gửi {n} khung rảnh",
    },
    "ru": {
        "booked_title": "Запланированные просмотры", "booked_subtitle": "Подтверждённое время просмотров.",
        "booked_waiting_title": "Ожидаем время", "booked_waiting_line": "Объектов: {homes} · отправлено часов: {n}",
        "booked_call": "Позвонить", "booked_cancel": "Не смогу прийти",
        "booked_empty_title": "Просмотров пока нет", "booked_empty_body": "Выберите свободное время для подтверждения.",
        "booked_go_schedule": "Выбрать время", "booked_session_title": "Сеанс завершён",
        "booked_session_body": "Откройте мини-приложение снова.", "booked_pack_more": "Показать все 7",
        "booked_pack_checks": "Перед выходом", "schedule_booked_link": "Запланированные просмотры",
        "schedule_send_count": "Отправить свободные часы: {n}",
    },
    "zh": {
        "booked_title": "已预约看房", "booked_subtitle": "已确认的看房时间。",
        "booked_waiting_title": "等待确认时间", "booked_waiting_line": "{homes} 套房 · 已发送 {n} 个空闲时段",
        "booked_call": "致电", "booked_cancel": "无法前往",
        "booked_empty_title": "尚无看房预约", "booked_empty_body": "请选择空闲时段供经纪人确认。",
        "booked_go_schedule": "选择空闲时段", "booked_session_title": "会话已结束",
        "booked_session_body": "请重新打开小程序。", "booked_pack_more": "查看全部 7 条",
        "booked_pack_checks": "出发前", "schedule_booked_link": "已预约看房",
        "schedule_send_count": "发送 {n} 个空闲时段",
    },
    "ko": {
        "booked_title": "예약된 방문", "booked_subtitle": "확정된 집 보기 시간입니다.",
        "booked_waiting_title": "시간 확정 대기", "booked_waiting_line": "매물 {homes}개 · 가능한 시간 {n}개 전송",
        "booked_call": "전화", "booked_cancel": "갈 수 없어요",
        "booked_empty_title": "예약된 방문이 없습니다", "booked_empty_body": "중개인이 확정할 수 있도록 가능한 시간을 선택하세요.",
        "booked_go_schedule": "가능한 시간 선택", "booked_session_title": "세션 종료",
        "booked_session_body": "미니 앱을 다시 열어 주세요.", "booked_pack_more": "7개 모두 보기",
        "booked_pack_checks": "출발 전", "schedule_booked_link": "예약된 방문",
        "schedule_send_count": "가능한 시간 {n}개 보내기",
    },
}
for _lang, _translations in _RENTERUI4_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

# RENTERUI3 Compare B (owner 09/11/2026): append-only glance and needs-two state copy.
_RENTERUI3_KINDS = ("offer_glance_cheapest", "offer_glance_best_fit", "offer_compare_empty_title",
                    "offer_compare_empty_body", "offer_compare_back")
OFFER_KINDS = OFFER_KINDS + _RENTERUI3_KINDS
KINDS = KINDS + _RENTERUI3_KINDS
_RENTERUI3_TRANSLATIONS = {
    "en": {"offer_glance_cheapest": "Cheapest", "offer_glance_best_fit": "Best fit",
           "offer_compare_empty_title": "Nothing to compare yet",
           "offer_compare_empty_body": "Comparing needs at least 2 homes.", "offer_compare_back": "Back to homes"},
    "vi": {"offer_glance_cheapest": "Rẻ nhất", "offer_glance_best_fit": "Hợp nhất",
           "offer_compare_empty_title": "Chưa có gì để so sánh",
           "offer_compare_empty_body": "So sánh cần ít nhất 2 căn.", "offer_compare_back": "Về danh sách căn"},
    "ru": {"offer_glance_cheapest": "Самая низкая цена", "offer_glance_best_fit": "Лучшее совпадение",
           "offer_compare_empty_title": "Пока нечего сравнивать",
           "offer_compare_empty_body": "Для сравнения нужно как минимум 2 варианта.",
           "offer_compare_back": "Назад к вариантам"},
    "zh": {"offer_glance_cheapest": "最便宜", "offer_glance_best_fit": "最匹配",
           "offer_compare_empty_title": "暂无可比较房源", "offer_compare_empty_body": "至少需要 2 套房源才能比较。",
           "offer_compare_back": "返回房源列表"},
    "ko": {"offer_glance_cheapest": "최저가", "offer_glance_best_fit": "가장 적합",
           "offer_compare_empty_title": "아직 비교할 매물이 없습니다",
           "offer_compare_empty_body": "비교하려면 매물이 2개 이상 필요합니다.", "offer_compare_back": "매물 목록으로"},
}
for _lang, _translations in _RENTERUI3_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

# RENTERUI5: privacy, contact-log and profile copy. Appended so every older source line stays byte-for-byte present.
DELETED_RENTER_NAME = "Khách đã xóa"
SLOTS_EXAMPLE.update({"open": "1", "closed": "1", "viewings": "1", "answers": "1", "summary": "x"})
_RUI5_HUB_KINDS = tuple((
    "privacy_head privacy_head_sub privacy_group_private privacy_profile privacy_profile_sub privacy_never "
    "privacy_never_sub profile_title profile_sub profile_active profile_ended profile_pets "
    "profile_cell_bedrooms profile_cell_budget profile_cell_areas profile_cell_move_in profile_cell_kept "
    "profile_cell_language profile_kept profile_group profile_requests profile_requests_sub profile_viewings "
    "profile_viewings_sub profile_contacts_sub profile_keep_until profile_keep_until_sub profile_delete_note "
    "profile_delete profile_delete_confirm profile_deleted profile_empty_title profile_empty_body my_ended_log"
).split())
_RUI5_SCHEDULE_KINDS = tuple((
    "keep_until contacts_head_sub contacts_own_number contacts_held contacts_homes_n contacts_liked "
    "contacts_names_note contacts_booked_link"
).split())
HUB_KINDS = HUB_KINDS + _RUI5_HUB_KINDS + ("keep_yes", "keep_no")
SCHEDULE_KINDS = SCHEDULE_KINDS + _RUI5_SCHEDULE_KINDS
KINDS = KINDS + _RUI5_HUB_KINDS + _RUI5_SCHEDULE_KINDS
_RUI5_TRANSLATIONS = {
    "en": {
        "privacy_head": "Private and kept", "privacy_head_sub": "What stays private and what you kept",
        "privacy_group_private": "Private", "privacy_profile": "Renter profile",
        "privacy_profile_sub": "Your rental needs and activity", "privacy_never": "Agents never see",
        "privacy_never_sub": "Skipped homes, your kept list, or your number until a time is confirmed",
        "profile_title": "Renter profile", "profile_sub": "Your rental needs and history",
        "profile_active": "Active", "profile_ended": "Ended", "profile_pets": "Has pets",
        "profile_cell_bedrooms": "Bedrooms", "profile_cell_budget": "Budget", "profile_cell_areas": "Areas",
        "profile_cell_move_in": "Move in", "profile_cell_kept": "Kept", "profile_cell_language": "Language",
        "profile_kept": "Kept homes", "profile_group": "Activity", "profile_requests": "Requests",
        "profile_requests_sub": "{open} open, {closed} closed", "profile_viewings": "Viewings and answers",
        "profile_viewings_sub": "Viewings: {viewings} · Answers: {answers}", "profile_contacts_sub": "Who had your number",
        "profile_keep_until": "Kept until you delete it", "profile_keep_until_sub": "You control how long this stays",
        "profile_delete_note": "Deleting closes open requests and removes your renter-side data. Agent records are anonymised.",
        "profile_delete": "Delete my profile", "profile_delete_confirm": "Delete your renter profile?",
        "profile_deleted": "Your renter profile was deleted", "profile_empty_title": "No renter profile",
        "profile_empty_body": "Create a rental request in the bot to start.",
        "my_ended_log": "Contacts for {summary}", "keep_until": "Kept until {date}",
        "contacts_head_sub": "A record of agents who received your number", "contacts_own_number": "Your number",
        "contacts_held": "Has your number", "contacts_homes_n": "Homes: {n}", "contacts_liked": "you liked {n}",
        "contacts_names_note": "Numbers are removed when a request ends", "contacts_booked_link": "View my viewings",
    },
    "vi": {
        "privacy_head": "Riêng tư và đã giữ", "privacy_head_sub": "Những gì riêng tư và căn [[you]] đã giữ",
        "privacy_group_private": "Riêng tư", "privacy_profile": "Hồ sơ thuê", "privacy_profile_sub": "Nhu cầu và hoạt động thuê",
        "privacy_never": "Môi giới không thấy", "privacy_never_sub": "Căn đã bỏ qua, danh sách đã giữ, hay số của [[you]] trước khi chốt giờ",
        "profile_title": "Hồ sơ thuê", "profile_sub": "Nhu cầu và lịch sử thuê", "profile_active": "Đang mở",
        "profile_ended": "Đã kết thúc", "profile_pets": "Có thú cưng", "profile_cell_bedrooms": "Phòng ngủ",
        "profile_cell_budget": "Ngân sách", "profile_cell_areas": "Khu vực", "profile_cell_move_in": "Ngày dọn vào",
        "profile_cell_kept": "Đã giữ", "profile_cell_language": "Ngôn ngữ", "profile_kept": "Căn đã giữ",
        "profile_group": "Hoạt động", "profile_requests": "Yêu cầu", "profile_requests_sub": "{open} đang mở, {closed} đã đóng",
        "profile_viewings": "Lịch xem và phản hồi", "profile_viewings_sub": "{viewings} buổi xem, {answers} phản hồi",
        "profile_contacts_sub": "Ai từng có số của [[you]]", "profile_keep_until": "Giữ tới khi [[you]] xóa",
        "profile_keep_until_sub": "[[you]] quyết định thời gian lưu", "profile_delete_note": "Xóa sẽ đóng yêu cầu đang mở và xóa dữ liệu phía người thuê. Hồ sơ môi giới được ẩn danh.",
        "profile_delete": "Xóa hồ sơ của tôi", "profile_delete_confirm": "Xóa hồ sơ thuê của [[you]]?",
        "profile_deleted": "Đã xóa hồ sơ thuê", "profile_empty_title": "Chưa có hồ sơ thuê",
        "profile_empty_body": "Tạo yêu cầu thuê trong bot để bắt đầu.", "my_ended_log": "Liên hệ của {summary}",
        "keep_until": "Lưu tới {date}", "contacts_head_sub": "Danh sách môi giới từng nhận số của [[you]]",
        "contacts_own_number": "Số của [[you]]", "contacts_held": "Đang có số", "contacts_homes_n": "{n} căn",
        "contacts_liked": "[[you]] ưng {n} căn", "contacts_names_note": "Số được gỡ khi yêu cầu kết thúc",
        "contacts_booked_link": "Xem lịch của tôi",
    },
}
_RUI5_TRANSLATIONS["ru"] = {
    "privacy_head": "Конфиденциальность и сохранённое", "privacy_head_sub": "Что скрыто и что вы сохранили",
    "privacy_group_private": "Конфиденциальность", "privacy_profile": "Профиль арендатора",
    "privacy_profile_sub": "Ваши пожелания и активность", "privacy_never": "Брокеры не видят",
    "privacy_never_sub": "Пропущенные объекты, сохранённое и ваш номер до подтверждения времени",
    "profile_title": "Профиль арендатора", "profile_sub": "Ваши пожелания и история аренды",
    "profile_active": "Активен", "profile_ended": "Завершён", "profile_pets": "Питомцы",
    "profile_cell_bedrooms": "Спальни", "profile_cell_budget": "Бюджет", "profile_cell_areas": "Районы",
    "profile_cell_move_in": "Дата въезда", "profile_cell_kept": "Сохранено", "profile_cell_language": "Язык",
    "profile_kept": "Сохранённые объекты", "profile_group": "Активность", "profile_requests": "Запросы",
    "profile_requests_sub": "Открыто: {open}, закрыто: {closed}", "profile_viewings": "Просмотры и ответы",
    "profile_viewings_sub": "Просмотров: {viewings}, ответов: {answers}", "profile_contacts_sub": "У кого был ваш номер",
    "profile_keep_until": "Хранится до удаления", "profile_keep_until_sub": "Вы решаете, как долго это хранить",
    "profile_delete_note": "Удаление закроет открытые запросы и удалит ваши данные арендатора. Записи брокеров будут обезличены.",
    "profile_delete": "Удалить мой профиль", "profile_delete_confirm": "Удалить профиль арендатора?",
    "profile_deleted": "Профиль арендатора удалён", "profile_empty_title": "Нет профиля арендатора",
    "profile_empty_body": "Создайте запрос на аренду в боте.",
    "my_ended_log": "Контакты для {summary}", "keep_until": "Хранится до {date}",
    "contacts_head_sub": "Брокеры, получившие ваш номер", "contacts_own_number": "Ваш номер",
    "contacts_held": "Есть ваш номер", "contacts_homes_n": "Объектов: {n}", "contacts_liked": "понравилось: {n}",
    "contacts_names_note": "Номера удаляются после завершения запроса", "contacts_booked_link": "Мои просмотры",
}
_RUI5_TRANSLATIONS["zh"] = {
    "privacy_head": "隐私与收藏", "privacy_head_sub": "哪些信息保密，以及你收藏的房源",
    "privacy_group_private": "隐私", "privacy_profile": "租客资料",
    "privacy_profile_sub": "你的租房需求与活动", "privacy_never": "经纪人看不到",
    "privacy_never_sub": "跳过的房源、收藏列表，以及确认时间前你的号码",
    "profile_title": "租客资料", "profile_sub": "你的租房需求与记录",
    "profile_active": "进行中", "profile_ended": "已结束", "profile_pets": "宠物",
    "profile_cell_bedrooms": "卧室", "profile_cell_budget": "预算", "profile_cell_areas": "区域",
    "profile_cell_move_in": "入住日期", "profile_cell_kept": "已收藏", "profile_cell_language": "语言",
    "profile_kept": "收藏的房源", "profile_group": "活动", "profile_requests": "租房需求",
    "profile_requests_sub": "{open} 个进行中，{closed} 个已结束", "profile_viewings": "看房与回复",
    "profile_viewings_sub": "{viewings} 次看房，{answers} 条回复", "profile_contacts_sub": "谁曾获得你的号码",
    "profile_keep_until": "保留至你删除", "profile_keep_until_sub": "保留多久由你决定",
    "profile_delete_note": "删除后，进行中的需求将关闭，你的租客端数据也会移除。经纪人记录将匿名化。",
    "profile_delete": "删除我的资料", "profile_delete_confirm": "删除你的租客资料？",
    "profile_deleted": "你的租客资料已删除", "profile_empty_title": "暂无租客资料",
    "profile_empty_body": "请在机器人中创建租房需求。",
    "my_ended_log": "{summary}的联系记录", "keep_until": "保留至 {date}",
    "contacts_head_sub": "曾获得你号码的经纪人记录", "contacts_own_number": "你的号码",
    "contacts_held": "有你的号码", "contacts_homes_n": "{n} 套房", "contacts_liked": "你喜欢了 {n} 套",
    "contacts_names_note": "需求结束后号码会被移除", "contacts_booked_link": "查看我的看房预约",
}
_RUI5_TRANSLATIONS["ko"] = {
    "privacy_head": "개인정보와 찜", "privacy_head_sub": "비공개 정보와 찜한 매물",
    "privacy_group_private": "개인정보", "privacy_profile": "임차인 프로필",
    "privacy_profile_sub": "임대 조건과 활동", "privacy_never": "중개인에게 보이지 않음",
    "privacy_never_sub": "건너뛴 매물, 찜 목록, 시간 확정 전의 내 번호",
    "profile_title": "임차인 프로필", "profile_sub": "임대 조건과 이용 기록",
    "profile_active": "진행 중", "profile_ended": "종료", "profile_pets": "반려동물",
    "profile_cell_bedrooms": "침실", "profile_cell_budget": "예산", "profile_cell_areas": "지역",
    "profile_cell_move_in": "입주일", "profile_cell_kept": "찜", "profile_cell_language": "언어",
    "profile_kept": "찜한 매물", "profile_group": "활동", "profile_requests": "요청",
    "profile_requests_sub": "진행 중 {open}개, 종료 {closed}개", "profile_viewings": "방문과 답변",
    "profile_viewings_sub": "방문 {viewings}회, 답변 {answers}개", "profile_contacts_sub": "내 번호를 받은 사람",
    "profile_keep_until": "삭제할 때까지 보관", "profile_keep_until_sub": "보관 기간은 직접 정할 수 있어요",
    "profile_delete_note": "삭제하면 진행 중인 요청이 종료되고 임차인 데이터가 삭제됩니다. 중개인 기록은 익명 처리됩니다.",
    "profile_delete": "내 프로필 삭제", "profile_delete_confirm": "임차인 프로필을 삭제할까요?",
    "profile_deleted": "임차인 프로필이 삭제되었습니다", "profile_empty_title": "임차인 프로필 없음",
    "profile_empty_body": "봇에서 임대 요청을 만들어 시작하세요.",
    "my_ended_log": "{summary} 연락 기록", "keep_until": "{date}까지 보관",
    "contacts_head_sub": "내 번호를 받은 중개인 기록", "contacts_own_number": "내 번호",
    "contacts_held": "내 번호 보유", "contacts_homes_n": "매물 {n}개", "contacts_liked": "찜한 매물 {n}개",
    "contacts_names_note": "요청이 끝나면 번호가 삭제됩니다", "contacts_booked_link": "내 방문 일정 보기",
}
for _lang, _translations in _RUI5_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

# RENTERUI5 gate-1 additions. Keep the original RUI5 dictionaries above unchanged.
_RUI5_FIX_KINDS = ("hub_error_body", "hub_expired_body")
HUB_KINDS = HUB_KINDS + _RUI5_FIX_KINDS + ("keep_until",)
KINDS = KINDS + _RUI5_FIX_KINDS
_RUI5_FIX_TRANSLATIONS = {
    "en": {"hub_error_body": "Check your connection and try again.",
           "hub_expired_body": "Close this page and reopen it from the renter bot."},
    "vi": {"hub_error_body": "Kiểm tra kết nối mạng rồi thử lại.",
           "hub_expired_body": "Đóng trang này rồi mở lại từ bot khách thuê."},
    "ru": {"hub_error_body": "Проверьте подключение к сети и повторите попытку.",
           "hub_expired_body": "Закройте страницу и снова откройте её из бота для арендаторов."},
    "zh": {"hub_error_body": "请检查网络连接后重试。",
           "hub_expired_body": "请关闭此页面，然后从租客机器人重新打开。"},
    "ko": {"hub_error_body": "네트워크 연결을 확인한 후 다시 시도해 주세요.",
           "hub_expired_body": "이 페이지를 닫고 임차인 봇에서 다시 열어 주세요."},
}
for _lang, _translations in _RUI5_FIX_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)


# MOCKB 15/11: three exact mock-B phrases on the renter hub (owner decision 15/11). English is the source copy.
_HUB_MOCKB_KINDS = ("hub_new_badge", "hub_price_unit", "hub_greeting", "hub_new_homes")
HUB_KINDS = HUB_KINDS + _HUB_MOCKB_KINDS
KINDS = KINDS + _HUB_MOCKB_KINDS
SLOTS_EXAMPLE.update({"name": "An"})
_HUB_MOCKB_TRANSLATIONS = {
    "en": {"hub_new_badge": "New", "hub_price_unit": "VND / month", "hub_greeting": "Hi, {name}", "hub_new_homes": "{n} new homes"},
    "vi": {"hub_new_badge": "Mới", "hub_price_unit": "VND / tháng", "hub_greeting": "Chào {name}", "hub_new_homes": "{n} căn mới"},
    "ru": {"hub_new_badge": "Новое", "hub_price_unit": "VND / мес.", "hub_greeting": "Здравствуйте, {name}", "hub_new_homes": "Новых вариантов: {n}"},
    "zh": {"hub_new_badge": "新", "hub_price_unit": "VND / 月", "hub_greeting": "你好，{name}", "hub_new_homes": "{n} 套新房源"},
    "ko": {"hub_new_badge": "신규", "hub_price_unit": "VND / 월", "hub_greeting": "안녕하세요, {name}님", "hub_new_homes": "새 매물 {n}개"},
}
for _lang, _translations in _HUB_MOCKB_TRANSLATIONS.items():
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)


# MOCKB 15/11: Offers heading, exact mock-B phrases (owner decision 15/11). Offers page only; English is the source copy.
_OFFER_HEAD_KINDS = ("offer_head_title", "offer_head_sub")
OFFER_KINDS = OFFER_KINDS + _OFFER_HEAD_KINDS
KINDS = KINDS + _OFFER_HEAD_KINDS
_OFFER_HEAD_TRANSLATIONS = {
    "en": {"offer_head_title": "Homes for you", "offer_head_sub": "Picked by agents · {n} of {total}"},
    "vi": {"offer_head_title": "Căn dành cho [[you]]", "offer_head_sub": "Môi giới chọn · {n}/{total}"},
    "ru": {"offer_head_title": "Подборка для вас", "offer_head_sub": "Выбрали агенты · {n} из {total}"},
    "zh": {"offer_head_title": "为您精选的房源", "offer_head_sub": "经纪人精选 · {n}/{total}"},
    "ko": {"offer_head_title": "회원님을 위한 매물", "offer_head_sub": "중개인 추천 · {n}/{total}"},
}
for _lang, _translations in _OFFER_HEAD_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)


# MOCKB2 15/11: Offers heading names the broker(s) (owner decision 15/11). English is the source copy.
_OFFER_HEAD2_KINDS = ("offer_head_sub_one", "offer_head_sub_many")
OFFER_KINDS = OFFER_KINDS + _OFFER_HEAD2_KINDS
KINDS = KINDS + _OFFER_HEAD2_KINDS
SLOTS_EXAMPLE.update({"more": "1"})
_OFFER_HEAD2_TRANSLATIONS = {
    "en": {"offer_head_sub_one": "Picked by {name} · {n} of {total}",
           "offer_head_sub_many": "Picked by {name} + {more} more · {n} of {total}"},
    "vi": {"offer_head_sub_one": "{name} chọn · {n}/{total}",
           "offer_head_sub_many": "{name} + {more} môi giới chọn · {n}/{total}"},
    "ru": {"offer_head_sub_one": "Выбрал(а) {name} · {n} из {total}",
           "offer_head_sub_many": "Выбрали {name} + ещё {more} · {n} из {total}"},
    "zh": {"offer_head_sub_one": "{name} 精选 · {n}/{total}",
           "offer_head_sub_many": "{name} 等 {more}+ 位经纪人精选 · {n}/{total}"},
    "ko": {"offer_head_sub_one": "{name} 추천 · {n}/{total}",
           "offer_head_sub_many": "{name} 외 {more}명 추천 · {n}/{total}"},
}
for _lang, _translations in _OFFER_HEAD2_TRANSLATIONS.items():
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)


def hub_texts(lang, preserve_profile_slots=False):
    """Every hub phrase; profile callers may keep their activity slots for the page."""
    language = lang if lang in ("vi", "en", "ru", "zh", "ko") else "en"
    slots = {"n": "{n}", "time": "{time}", "date": "{date}"}
    slots["name"] = "{name}"
    if preserve_profile_slots:
        slots.update({"open": "{open}", "closed": "{closed}",
                      "viewings": "{viewings}", "answers": "{answers}"})
    return {kind: get(kind, language, **slots) for kind in HUB_KINDS}


# RENTERUI5 gate-2 additions. Keep every earlier text line unchanged.
_RUI5_FIX2_SCHEDULE_KINDS = ("keep_empty_body", "keep_error_body")
SCHEDULE_KINDS = SCHEDULE_KINDS + _RUI5_FIX2_SCHEDULE_KINDS
KINDS = KINDS + _RUI5_FIX2_SCHEDULE_KINDS
_RUI5_FIX2_TRANSLATIONS = {
    "en": {"keep_empty_body": "Homes you like will be kept here after your request ends.",
           "keep_error_body": "Check your connection and try loading your saved homes again."},
    "vi": {"keep_empty_body": "Khi nhu cầu tìm nhà kết thúc, những căn [[you]] ưng ý sẽ được giữ tại đây.",
           "keep_error_body": "Kiểm tra kết nối mạng rồi tải lại danh sách căn đã giữ."},
    "ru": {"keep_empty_body": "После завершения запроса понравившиеся варианты будут храниться здесь.",
           "keep_error_body": "Проверьте подключение и снова загрузите сохранённые варианты."},
    "zh": {"keep_empty_body": "需求结束后，您喜欢的房源会保留在这里。",
           "keep_error_body": "请检查网络连接，然后重新加载已保留的房源。"},
    "ko": {"keep_empty_body": "요청이 끝나면 마음에 든 집이 여기에 보관됩니다.",
           "keep_error_body": "네트워크 연결을 확인한 후 보관된 집을 다시 불러와 주세요."},
}
for _lang, _translations in _RUI5_FIX2_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)


# POL1 (owner approved the clean-up direction 10/11/2026): the booked screen when only the waiting list exists.
_POL1_SCHEDULE_KINDS = ("booked_subtitle_waiting",)
SCHEDULE_KINDS = SCHEDULE_KINDS + _POL1_SCHEDULE_KINDS
KINDS = KINDS + _POL1_SCHEDULE_KINDS
_POL1_TRANSLATIONS = {
    "en": {"booked_subtitle_waiting": "No time is confirmed yet. Agents pick one of your time slots."},
    "vi": {"booked_subtitle_waiting": "Chưa chốt giờ nào. Môi giới sẽ chọn một trong các giờ rảnh của [[you]]."},
    "ru": {"booked_subtitle_waiting": "Время пока не назначено. Брокеры выберут один из ваших свободных часов."},
    "zh": {"booked_subtitle_waiting": "尚未确定时间。经纪人会从您的空闲时段中选一个。"},
    "ko": {"booked_subtitle_waiting": "아직 확정된 시간이 없습니다. 중개인이 가능한 시간 중 하나를 고릅니다."},
}
for _lang, _translations in _POL1_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

# S9B (owner-approved 08/11/2026): progress after a viewing. English is the
# translation source; Vietnamese is the approved renter wording.
FOLLOWUP_KINDS = (
    "followup_progress_ask", "followup_deposited", "followup_negotiating", "followup_thinking",
    "followup_dropped", "followup_movein_ask", "followup_movein_this_week",
    "followup_movein_next_week", "followup_movein_this_month", "followup_movein_unsure",
    "followup_close_ask", "followup_close_yes", "followup_close_no", "followup_remind_ask",
    "followup_moved_ask", "followup_moved_yes", "followup_moved_not_yet",
    "followup_moved_fell_through",
)
KINDS = KINDS + FOLLOWUP_KINDS
_FOLLOWUP_TRANSLATIONS = {
    "en": {
        "followup_progress_ask": "{home}: where are you with it?",
        "followup_deposited": "Paid deposit / signed", "followup_negotiating": "Still negotiating",
        "followup_thinking": "Not yet, still thinking", "followup_dropped": "Dropped it",
        "followup_movein_ask": "When do you plan to move in?",
        "followup_movein_this_week": "This week", "followup_movein_next_week": "Next week",
        "followup_movein_this_month": "This month", "followup_movein_unsure": "Not sure yet",
        "followup_close_ask": "Congrats on {home}! Should we stop sending you new homes?",
        "followup_close_yes": "Yes, I'm done", "followup_close_no": "No, keep looking",
        "followup_remind_ask": "Any news on {home}?",
        "followup_moved_ask": "Have you moved into {home}?",
        "followup_moved_yes": "Yes, moved in", "followup_moved_not_yet": "Not yet",
        "followup_moved_fell_through": "It fell through",
    },
    "vi": {
        "followup_progress_ask": "{home}: [[you]] đang tới đâu rồi?",
        "followup_deposited": "Đã đặt cọc/ký", "followup_negotiating": "Đang thương lượng",
        "followup_thinking": "Chưa, còn nghĩ", "followup_dropped": "Bỏ căn này",
        "followup_movein_ask": "[[You]] định vào ở khi nào?",
        "followup_movein_this_week": "Tuần này", "followup_movein_next_week": "Tuần sau",
        "followup_movein_this_month": "Trong tháng", "followup_movein_unsure": "Chưa rõ",
        "followup_close_ask": "Chúc mừng [[you]] với {home}! Mình dừng gửi căn mới cho [[you]] nhé?",
        "followup_close_yes": "Ừ, mình xong rồi", "followup_close_no": "Chưa, tìm tiếp",
        "followup_remind_ask": "Căn {home} có tin gì mới chưa [[you]]?",
        "followup_moved_ask": "[[You]] đã nhận nhà {home} chưa?",
        "followup_moved_yes": "Rồi, đã vào ở", "followup_moved_not_yet": "Chưa",
        "followup_moved_fell_through": "Không thành",
    },
    "ru": {
        "followup_progress_ask": "Как продвигаются дела с {home}?",
        "followup_deposited": "Внесён залог / подписан договор", "followup_negotiating": "Ещё договариваемся",
        "followup_thinking": "Пока думаю", "followup_dropped": "Отказался от варианта",
        "followup_movein_ask": "Когда вы планируете въехать?", "followup_movein_this_week": "На этой неделе",
        "followup_movein_next_week": "На следующей неделе", "followup_movein_this_month": "В этом месяце",
        "followup_movein_unsure": "Пока не уверен", "followup_close_ask": "Поздравляем с {home}! Перестать присылать новые варианты?",
        "followup_close_yes": "Да, поиск закончен", "followup_close_no": "Нет, продолжить поиск",
        "followup_remind_ask": "Есть новости по {home}?", "followup_moved_ask": "Вы уже въехали в {home}?",
        "followup_moved_yes": "Да, уже въехал", "followup_moved_not_yet": "Ещё нет",
        "followup_moved_fell_through": "Сделка сорвалась",
    },
    "zh": {
        "followup_progress_ask": "{home} 目前进展到哪一步了？", "followup_deposited": "已付定金 / 已签约",
        "followup_negotiating": "仍在协商", "followup_thinking": "还在考虑", "followup_dropped": "放弃这套房",
        "followup_movein_ask": "您计划什么时候入住？", "followup_movein_this_week": "本周",
        "followup_movein_next_week": "下周", "followup_movein_this_month": "本月",
        "followup_movein_unsure": "还不确定", "followup_close_ask": "恭喜选中 {home}！要停止发送新房源吗？",
        "followup_close_yes": "是的，找房结束", "followup_close_no": "不，继续找",
        "followup_remind_ask": "{home} 有新进展吗？", "followup_moved_ask": "您已经搬进 {home} 了吗？",
        "followup_moved_yes": "是的，已入住", "followup_moved_not_yet": "还没有",
        "followup_moved_fell_through": "没谈成",
    },
    "ko": {
        "followup_progress_ask": "{home} 진행 상황이 어디까지 왔나요?", "followup_deposited": "보증금 납부 / 계약 완료",
        "followup_negotiating": "아직 협의 중", "followup_thinking": "아직 생각 중", "followup_dropped": "이 집은 포기",
        "followup_movein_ask": "언제 입주할 계획인가요?", "followup_movein_this_week": "이번 주",
        "followup_movein_next_week": "다음 주", "followup_movein_this_month": "이번 달",
        "followup_movein_unsure": "아직 확실하지 않음", "followup_close_ask": "{home} 축하드려요! 새 집 추천을 그만 보낼까요?",
        "followup_close_yes": "네, 다 찾았어요", "followup_close_no": "아니요, 계속 찾을게요",
        "followup_remind_ask": "{home}에 새 소식이 있나요?", "followup_moved_ask": "{home}에 입주하셨나요?",
        "followup_moved_yes": "네, 입주했어요", "followup_moved_not_yet": "아직이요",
        "followup_moved_fell_through": "무산됐어요",
    },
}
for _lang, _translations in _FOLLOWUP_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

# RENTERUI6 (owner 08/11/2026 mock B): copy for the restyled debrief screen. Append-only.
_RENTERUI6_KINDS = ("debrief_count", "debrief_viewed_at", "debrief_hint_one_tap", "debrief_group_good",
                    "debrief_group_bad", "debrief_hint_autoclose")
DEBRIEF_KINDS = DEBRIEF_KINDS + _RENTERUI6_KINDS + FOLLOWUP_KINDS
SLOTS_EXAMPLE.update({"total": "2"})
KINDS = KINDS + _RENTERUI6_KINDS
_RENTERUI6_TRANSLATIONS = {
    "en": {"debrief_count": "Home {n} of {total}", "debrief_viewed_at": "Viewed {at} · {broker}",
           "debrief_hint_one_tap": "One tap is enough. You can add details next.",
           "debrief_group_good": "Good points", "debrief_group_bad": "Not so good",
           "debrief_hint_autoclose": "Closes automatically after 2 minutes if you don't tap anything. Your note is not sent to the agent."},
    "vi": {"debrief_count": "Căn {n} trên {total}", "debrief_viewed_at": "Đã xem {at} · {broker}",
           "debrief_hint_one_tap": "Một chạm là đủ. Bước sau có thể thêm chi tiết.",
           "debrief_group_good": "Điểm cộng", "debrief_group_bad": "Điểm trừ",
           "debrief_hint_autoclose": "Tự đóng sau 2 phút nếu bạn không chạm. Ghi chú của bạn không gửi cho môi giới."},
    "ru": {"debrief_count": "Объект {n} из {total}", "debrief_viewed_at": "Просмотр {at} · {broker}",
           "debrief_hint_one_tap": "Достаточно одного нажатия. Подробности можно добавить на следующем шаге.",
           "debrief_group_good": "Плюсы", "debrief_group_bad": "Минусы",
           "debrief_hint_autoclose": "Закроется само через 2 минуты. Ваша заметка не передаётся агенту."},
    "zh": {"debrief_count": "第 {n} 套，共 {total} 套", "debrief_viewed_at": "看房时间 {at} · {broker}",
           "debrief_hint_one_tap": "点一下就够了，下一步可以补充细节。",
           "debrief_group_good": "优点", "debrief_group_bad": "不足之处",
           "debrief_hint_autoclose": "2 分钟内没有操作将自动关闭。您的备注不会发给经纪人。"},
    "ko": {"debrief_count": "{total}개 중 {n}번째 집", "debrief_viewed_at": "방문 {at} · {broker}",
           "debrief_hint_one_tap": "한 번만 누르면 됩니다. 다음 단계에서 내용을 추가할 수 있어요.",
           "debrief_group_good": "좋은 점", "debrief_group_bad": "아쉬운 점",
           "debrief_hint_autoclose": "2분 동안 누르지 않으면 자동으로 닫힙니다. 메모는 중개인에게 전달되지 않습니다."},
}
for _lang, _translations in _RENTERUI6_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)


# REQUI (Khanh 16/11, mock 15/11 request.html): copy for the restyled request page. Append-only; English is the source copy.
_REQUI_KINDS = ("edit_sub edit_current edit_used_badge edit_state_open edit_price_unit edit_unit_bedrooms edit_spec_move_in "
                "edit_areas_count edit_excluded_chip edit_stock_title edit_stock_sub edit_budget_head edit_min_short "
                "edit_max_short edit_changed edit_limit_title edit_locked_title edit_error_title edit_expired_title "
                "edit_open_bot edit_left_short").split()
EDIT_KINDS = EDIT_KINDS + tuple(_REQUI_KINDS)
KINDS = KINDS + tuple(_REQUI_KINDS)
SLOTS_EXAMPLE.update({"price": "12", "used": "1"})
_REQUI_TRANSLATIONS = {
    "en": {"edit_sub": "Agents are searching for homes that match this request", "edit_current": "Current request",
           "edit_used_badge": "Edits used: {used}", "edit_state_open": "Open", "edit_price_unit": "VND / month",
           "edit_unit_bedrooms": "BR", "edit_spec_move_in": "Move-in", "edit_areas_count": "{n} areas",
           "edit_excluded_chip": "Excluding {area}", "edit_stock_title": "Homes that fit your request: {n}",
           "edit_stock_sub": "From {price} · choose homes to ask for a viewing",
           "edit_budget_head": "Edit · Budget (₫/month)", "edit_min_short": "Minimum", "edit_max_short": "Maximum",
           "edit_changed": "Changed", "edit_limit_title": "All three edits used", "edit_locked_title": "Request locked",
           "edit_error_title": "Couldn't connect", "edit_expired_title": "Session ended", "edit_open_bot": "Open bot", "edit_left_short": "{left} edits left"},
    "vi": {"edit_sub": "Môi giới đang tìm căn theo nhu cầu này", "edit_current": "Nhu cầu hiện tại",
           "edit_used_badge": "{used} lượt đã dùng", "edit_state_open": "Đang mở", "edit_price_unit": "VND / tháng",
           "edit_unit_bedrooms": "PN", "edit_spec_move_in": "Dọn vào", "edit_areas_count": "{n} khu",
           "edit_excluded_chip": "Loại trừ {area}", "edit_stock_title": "{n} căn hợp yêu cầu của [[you]]",
           "edit_stock_sub": "Giá từ {price} · chọn căn để xin xem",
           "edit_budget_head": "Chỉnh sửa · Ngân sách (₫/tháng)", "edit_min_short": "Tối thiểu", "edit_max_short": "Tối đa",
           "edit_changed": "Đã đổi", "edit_limit_title": "Đã dùng đủ 3 lượt sửa", "edit_locked_title": "Nhu cầu đã khoá",
           "edit_error_title": "Không kết nối được", "edit_expired_title": "Phiên đã hết", "edit_open_bot": "Mở bot", "edit_left_short": "Còn {left} lượt sửa"},
    "ru": {"edit_sub": "Риелторы ищут жильё по этому запросу", "edit_current": "Текущий запрос",
           "edit_used_badge": "Правок использовано: {used}", "edit_state_open": "Открыт", "edit_price_unit": "VND / мес.",
           "edit_unit_bedrooms": "сп.", "edit_spec_move_in": "Заезд", "edit_areas_count": "Районов: {n}",
           "edit_excluded_chip": "Кроме: {area}", "edit_stock_title": "Подходящих объектов на TrueNest: {n}",
           "edit_stock_sub": "От {price} · выберите объекты, чтобы запросить просмотр",
           "edit_budget_head": "Правка · Бюджет (₫/мес.)", "edit_min_short": "Минимум", "edit_max_short": "Максимум",
           "edit_changed": "Изменено", "edit_limit_title": "Все три правки использованы", "edit_locked_title": "Запрос заблокирован",
           "edit_error_title": "Нет соединения", "edit_expired_title": "Сессия завершена", "edit_open_bot": "Открыть бота", "edit_left_short": "Осталось правок: {left}"},
    "zh": {"edit_sub": "经纪人正在按此需求为您找房", "edit_current": "当前需求",
           "edit_used_badge": "已用 {used} 次修改", "edit_state_open": "进行中", "edit_price_unit": "VND / 月",
           "edit_unit_bedrooms": "卧", "edit_spec_move_in": "入住", "edit_areas_count": "{n} 个区域",
           "edit_excluded_chip": "排除 {area}", "edit_stock_title": "TrueNest 上有 {n} 套匹配房源",
           "edit_stock_sub": "{price}起 · 选择房源申请看房",
           "edit_budget_head": "修改 · 预算（₫/月）", "edit_min_short": "最低", "edit_max_short": "最高",
           "edit_changed": "已修改", "edit_limit_title": "三次修改已用完", "edit_locked_title": "需求已锁定",
           "edit_error_title": "无法连接", "edit_expired_title": "会话已结束", "edit_open_bot": "打开机器人", "edit_left_short": "剩 {left} 次修改"},
    "ko": {"edit_sub": "중개인이 이 요청에 맞는 집을 찾고 있어요", "edit_current": "현재 요청",
           "edit_used_badge": "수정 {used}회 사용", "edit_state_open": "진행 중", "edit_price_unit": "VND / 월",
           "edit_unit_bedrooms": "룸", "edit_spec_move_in": "입주", "edit_areas_count": "지역 {n}곳",
           "edit_excluded_chip": "{area} 제외", "edit_stock_title": "TrueNest에 맞는 집 {n}채",
           "edit_stock_sub": "{price}부터 · 집을 골라 방문을 요청하세요",
           "edit_budget_head": "수정 · 예산 (₫/월)", "edit_min_short": "최소", "edit_max_short": "최대",
           "edit_changed": "변경됨", "edit_limit_title": "수정 3회를 모두 사용했어요", "edit_locked_title": "요청이 잠겼어요",
           "edit_error_title": "연결할 수 없어요", "edit_expired_title": "세션이 종료되었어요", "edit_open_bot": "봇 열기", "edit_left_short": "수정 {left}회 남음"},
}
for _lang, _translations in _REQUI_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)


# CLIENTREAD3 (Khanh 28/11): read-only line on the request page for refused buildings. Append-only; English source.
_CR3_KINDS = ("edit_excluded_buildings",)
KINDS = KINDS + _CR3_KINDS
SLOTS_EXAMPLE.update({"buildings": "Sam Towers, Hiyori"})
_CR3_TRANSLATIONS = {
    "en": {"edit_excluded_buildings": "Not these buildings: {buildings}"},
    "vi": {"edit_excluded_buildings": "Không nhận tòa: {buildings}"},
    "ru": {"edit_excluded_buildings": "Кроме зданий: {buildings}"},
    "zh": {"edit_excluded_buildings": "不要这些楼盘：{buildings}"},
    "ko": {"edit_excluded_buildings": "제외할 건물: {buildings}"},
}
for _lang, _translations in _CR3_TRANSLATIONS.items():
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)


# RFREE (Khanh 09/12): "Anything else?" free text. vi/en are the owner-approved sentences (verbatim); ru/zh/ko use the
# English text until translated (keys to translate: edit_free_label edit_free_hint edit_free_note edit_free_offtopic).
_RFREE_KINDS = ("edit_free_label edit_free_hint edit_free_note edit_free_offtopic edit_free_noai edit_free_partial").split()
EDIT_KINDS = EDIT_KINDS + tuple(_RFREE_KINDS)
KINDS = KINDS + tuple(_RFREE_KINDS)
_RFREE_EN = {
    "edit_free_label": "Anything else?",
    "edit_free_hint": "e.g. a balcony for my plants, a landlord who allows a small dog, a sunny bedroom",
    "edit_free_note": "We pick out what matters and ask the agents of matching homes. They never see your exact words.",
    "edit_free_offtopic": "We can only use requests about the home you want. Please describe the home.",
    # approved verbatim 10/12: shown after the save when the AI did not read the text; under the refusal when a valid part is left
    "edit_free_noai": "Your note is saved. Today I'm using the standard reader, so I may miss some details. Please double-check the options you picked.",
    "edit_free_partial": "Please remove the part that isn't about the home and I'll read the rest.",
}
_RFREE_VI = {
    "edit_free_label": "Yêu cầu khác",
    "edit_free_hint": "Ví dụ: có ban công để cây, chủ nhà cho nuôi chó nhỏ, phòng ngủ nhiều nắng",
    "edit_free_note": "Hệ thống chọn ra ý chính và hỏi môi giới của các căn hợp. Môi giới không thấy nguyên văn bạn viết.",
    "edit_free_offtopic": "Mình chỉ dùng được yêu cầu về căn nhà bạn muốn. Bạn mô tả giúp mình căn nhà nhé.",
    "edit_free_noai": "Mình đã lưu ý của bạn. Hôm nay mình đọc bằng bộ đọc tiêu chuẩn nên có thể chưa bắt hết ý, bạn xem lại các mục đã chọn nhé.",
    "edit_free_partial": "Bạn bỏ phần không liên quan tới căn nhà, mình sẽ đọc phần còn lại.",
}
for _lang, _table in (("en", _RFREE_EN), ("vi", _RFREE_VI), ("ru", _RFREE_EN), ("zh", _RFREE_EN), ("ko", _RFREE_EN)):
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_table)


# RBOTFREE 14/12: the last question of the bot's draft flow. The hint and the note are the approved RFREE sentences;
# these two are new.   CHO KHANH DUYET 14/12 (ru/zh/ko use English until translated)
_RBOTFREE_KINDS = ("ask_free", "btn_free_skip")
KINDS = KINDS + tuple(_RBOTFREE_KINDS)
_RBOTFREE_EN = {"ask_free": "Do you have any other requests?", "btn_free_skip": "No, skip"}
_RBOTFREE_VI = {"ask_free": "Bạn có yêu cầu gì khác không?", "btn_free_skip": "Không, bỏ qua"}
# ru/zh/ko: the button-flow gate (test_cb1) wants no English label, so these two are translated (also CHO KHANH DUYET)
_RBOTFREE_RU = {"ask_free": "Есть ли у вас другие пожелания?", "btn_free_skip": "Нет, пропустить"}
_RBOTFREE_ZH = {"ask_free": "您还有其他要求吗？", "btn_free_skip": "没有，跳过"}
_RBOTFREE_KO = {"ask_free": "다른 요청 사항이 있으신가요?", "btn_free_skip": "아니요, 건너뛰기"}
for _lang, _table in (("en", _RBOTFREE_EN), ("vi", _RBOTFREE_VI), ("ru", _RBOTFREE_RU), ("zh", _RBOTFREE_ZH), ("ko", _RBOTFREE_KO)):
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_table)


# EMBERSTEPS 15/12 (Khanh): two more questions of the bot's draft flow, "which home types" (after the budget) and
# "extra sponsored homes?" (after "anything else?"; only while the switch is on and the renter never chose).
# KHANH DUYET 15/12: the Vietnamese sponsored question is Khanh's own sentence (address words by [[you]]).
_EMBERSTEPS_KINDS = ("ask_ptype", "btn_ptype_any", "ask_sponsored", "btn_sponsored_yes", "btn_sponsored_no")
KINDS = KINDS + tuple(_EMBERSTEPS_KINDS)
_EMBERSTEPS = {
    "vi": {"ask_ptype": "[[You]] chấp nhận những loại nhà nào? Chọn một hoặc nhiều loại rồi bấm Xong.",
           "btn_ptype_any": "Loại nào cũng được",
           "ask_sponsored": ("[[You]] có muốn nhận thêm căn tài trợ để có thêm lựa chọn không? Căn tài trợ do môi giới trả "
                             "phí giới thiệu, vẫn hợp nhu cầu của [[you]] và luôn có nhãn «Tài trợ»."),
           "btn_sponsored_yes": "Có, gửi thêm", "btn_sponsored_no": "Không cần"},
    "en": {"ask_ptype": "Which types of home are you open to? Pick one or more, then tap Done.",
           "btn_ptype_any": "Any type is fine",
           "ask_sponsored": ("Would you like to receive extra sponsored homes for more choices? Sponsored homes are paid "
                             "for by agents, still match your request and always carry the «Sponsored» label."),
           "btn_sponsored_yes": "Yes, send more", "btn_sponsored_no": "No, thanks"},
    "ru": {"ask_ptype": "Какие типы жилья вам подходят? Выберите один или несколько и нажмите «Готово».",
           "btn_ptype_any": "Любой тип подойдёт",
           "ask_sponsored": ("Хотите получать дополнительные рекламные объекты, чтобы было из чего выбирать? За них платят "
                             "риелторы, они подходят под ваш запрос и всегда с пометкой «Реклама»."),
           "btn_sponsored_yes": "Да, присылайте", "btn_sponsored_no": "Не нужно"},
    "zh": {"ask_ptype": "您接受哪些房型？可选一种或多种，然后点“完成选择”。",
           "btn_ptype_any": "任何房型都可以",
           "ask_sponsored": "您想额外接收赞助房源，获得更多选择吗？赞助房源由经纪人付费展示，仍符合您的需求，并始终带有“赞助”标签。",
           "btn_sponsored_yes": "要，多发一些", "btn_sponsored_no": "不需要"},
    "ko": {"ask_ptype": "어떤 유형의 집이 괜찮으세요? 하나 이상 고른 뒤 «선택 완료»를 누르세요.",
           "btn_ptype_any": "어떤 유형이든 좋아요",
           "ask_sponsored": ("선택지를 늘리기 위해 광고 매물도 받아 보시겠어요? 광고 매물은 중개인이 비용을 내고 소개하며, "
                             "요청 조건에 맞고 항상 «광고» 표시가 붙습니다."),
           "btn_sponsored_yes": "네, 더 보내 주세요", "btn_sponsored_no": "괜찮아요"},
}
for _lang, _table in _EMBERSTEPS.items():
    if _lang == "vi":
        _table = {key: _renter_vi(value) for key, value in _table.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_table)


# CHIPS (16/11, mock B2): quick filter chips of the offers list. Append-only; English is the source copy.
_CHIPS_KINDS = "offer_chip_all offer_chip_sea offer_chip_pets offer_chip_under offer_chip_none".split()
OFFER_KINDS = OFFER_KINDS + tuple(_CHIPS_KINDS)
KINDS = KINDS + tuple(_CHIPS_KINDS)
_CHIPS_TRANSLATIONS = {
    "en": {"offer_chip_all": "All {n}", "offer_chip_sea": "Sea view", "offer_chip_pets": "Pets allowed",
           "offer_chip_under": "Under {price}", "offer_chip_none": "No home matches this filter"},
    "vi": {"offer_chip_all": "Tất cả {n}", "offer_chip_sea": "View biển", "offer_chip_pets": "Cho nuôi thú cưng",
           "offer_chip_under": "Dưới {price}", "offer_chip_none": "Không căn nào khớp bộ lọc này"},
    "ru": {"offer_chip_all": "Все: {n}", "offer_chip_sea": "Вид на море", "offer_chip_pets": "Можно с животными",
           "offer_chip_under": "До {price}", "offer_chip_none": "Нет объектов под этот фильтр"},
    "zh": {"offer_chip_all": "全部 {n}", "offer_chip_sea": "海景", "offer_chip_pets": "可养宠物",
           "offer_chip_under": "{price}以下", "offer_chip_none": "没有符合此筛选的房源"},
    "ko": {"offer_chip_all": "전체 {n}", "offer_chip_sea": "바다 전망", "offer_chip_pets": "반려동물 가능",
           "offer_chip_under": "{price} 이하", "offer_chip_none": "이 필터에 맞는 집이 없어요"},
}
for _lang, _translations in _CHIPS_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)


# RUIFIX7 B: "You have {n} new proposals" in Russian agrees with the number (1 / 2-4 / 5+).  The count rule is
# post_template._ru_count_form (shared with the /s/ page); the other languages keep their single template.
_RU_NOTICE_PROPOSALS = (
    "У вас {n} новое предложение жилья.",
    "У вас {n} новых предложения жилья.",
    "У вас {n} новых предложений жилья.",
)


def notice_proposals_text(n, lang):
    """Text of the "new home proposals" bot notice for ``n`` homes."""
    if lang == "ru":
        try:
            count = int(n)
        except (TypeError, ValueError):
            return get("notice_proposals", lang, n=n)
        from listings.post_template import _ru_count_form
        return _ru_count_form(count, _RU_NOTICE_PROPOSALS).format(n=count)
    return get("notice_proposals", lang, n=n)


# RUIFIX7 E2 / E4 (owner defaults 10/11/2026): own words for a deal screen that finds no home, and one
# "deposit paid / signed" wording shared by the T1 step and the deal question (bot = web).  Append-only.
_RUIFIX7_KINDS = ("deal_check_empty_title", "deal_check_empty_body", "answer_deposited_signed")
DEBRIEF_KINDS = DEBRIEF_KINDS + _RUIFIX7_KINDS
KINDS = KINDS + _RUIFIX7_KINDS
_RUIFIX7_TRANSLATIONS = {
    "en": {"deal_check_empty_title": "This home was not found",
           "deal_check_empty_body": "This home is no longer in your request. Open your offers to see the current homes.",
           "answer_deposited_signed": "Deposit paid / signed"},
    "vi": {"deal_check_empty_title": "Không tìm thấy căn này",
           "deal_check_empty_body": "Căn này không còn trong yêu cầu. Hãy mở danh sách đề xuất để xem các căn hiện có.",
           "answer_deposited_signed": "Đã đặt cọc / ký"},
    "ru": {"deal_check_empty_title": "Объект не найден",
           "deal_check_empty_body": "Этого объекта больше нет в вашем запросе. Откройте предложения, чтобы увидеть актуальные варианты.",
           "answer_deposited_signed": "Залог внесён / договор подписан"},
    "zh": {"deal_check_empty_title": "找不到这套房源",
           "deal_check_empty_body": "这套房源已不在您的需求中。请打开推荐列表查看当前房源。",
           "answer_deposited_signed": "已付定金 / 已签约"},
    "ko": {"deal_check_empty_title": "이 집을 찾을 수 없습니다",
           "deal_check_empty_body": "이 집은 더 이상 요청에 없습니다. 제안 목록에서 현재 매물을 확인해 주세요.",
           "answer_deposited_signed": "보증금 납부 / 계약 완료"},
}
for _lang, _translations in _RUIFIX7_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)


# RUIFIX8 3: the broker pick-screen title agrees with the number in Russian (1 / 2-4 / 5+); one server function,
# the screen draws the title it is given.  Other languages keep the single "pick_title" template.
_RU_PICK_TITLE = (
    "Арендатор хочет посмотреть {n} ваш объект",
    "Арендатор хочет посмотреть {n} ваших объекта",
    "Арендатор хочет посмотреть {n} ваших объектов",
)


def pick_title_text(n, lang):
    """Title of the broker's time-picking screen for ``n`` homes."""
    if lang == "ru":
        try:
            count = int(n)
        except (TypeError, ValueError):
            return get("pick_title", lang, n=n)
        from listings.post_template import _ru_count_form
        return _ru_count_form(count, _RU_PICK_TITLE).format(n=count)
    return get("pick_title", lang, n=n)


# RUIFIX8 1 / 6: the deal_check message gets a button to the web screen of the home; the debrief "add a note" button
# becomes a bot conversation (ask, then confirm).  Append-only, five real translations.
_RUIFIX8_KINDS = ("deal_check_open", "debrief_note_ask", "debrief_note_saved")
DEBRIEF_KINDS = DEBRIEF_KINDS + _RUIFIX8_KINDS
KINDS = KINDS + _RUIFIX8_KINDS
_RUIFIX8_TRANSLATIONS = {
    "en": {"deal_check_open": "Open this home",
           "debrief_note_ask": "Type your note about this home in one message (up to 500 characters).",
           "debrief_note_saved": "Note saved."},
    "vi": {"deal_check_open": "Mở căn này",
           "debrief_note_ask": "Hãy gõ ghi chú của [[you]] về căn này trong một tin nhắn (tối đa 500 ký tự).",
           "debrief_note_saved": "Đã ghi chú."},
    "ru": {"deal_check_open": "Открыть этот объект",
           "debrief_note_ask": "Напишите заметку об этом объекте одним сообщением (до 500 символов).",
           "debrief_note_saved": "Заметка сохранена."},
    "zh": {"deal_check_open": "打开这套房",
           "debrief_note_ask": "请用一条消息写下您对这套房的备注（最多 500 个字符）。",
           "debrief_note_saved": "备注已保存。"},
    "ko": {"deal_check_open": "이 매물 열기",
           "debrief_note_ask": "이 매물에 대한 메모를 한 번의 메시지로 입력해 주세요(최대 500자).",
           "debrief_note_saved": "메모를 저장했습니다."},
}
for _lang, _translations in _RUIFIX8_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)


# RUIFIX10 4: while the bot waits for a note, a message that reads like a new rental request is asked about first.
# Append-only, five real translations.
_RUIFIX10_KINDS = ("debrief_note_or_request_ask", "debrief_note_or_request_save", "debrief_note_or_request_new")
DEBRIEF_KINDS = DEBRIEF_KINDS + _RUIFIX10_KINDS
KINDS = KINDS + _RUIFIX10_KINDS
_RUIFIX10_TRANSLATIONS = {
    "en": {"debrief_note_or_request_ask": "This looks like a new rental request. Do you want to save it as a note or create a new request?",
           "debrief_note_or_request_save": "Save as note",
           "debrief_note_or_request_new": "Create new request"},
    "vi": {"debrief_note_or_request_ask": "Tin này giống một yêu cầu thuê mới. [[you]] muốn lưu làm ghi chú hay tạo yêu cầu mới?",
           "debrief_note_or_request_save": "Lưu làm ghi chú",
           "debrief_note_or_request_new": "Tạo yêu cầu mới"},
    "ru": {"debrief_note_or_request_ask": "Это похоже на новый запрос на аренду. Сохранить как заметку или создать новый запрос?",
           "debrief_note_or_request_save": "Сохранить как заметку",
           "debrief_note_or_request_new": "Создать новый запрос"},
    "zh": {"debrief_note_or_request_ask": "这条消息像是一个新的租房需求。您想保存为备注，还是创建新的需求？",
           "debrief_note_or_request_save": "保存为备注",
           "debrief_note_or_request_new": "创建新需求"},
    "ko": {"debrief_note_or_request_ask": "이 메시지는 새 임대 요청처럼 보입니다. 메모로 저장할까요, 새 요청을 만들까요?",
           "debrief_note_or_request_save": "메모로 저장",
           "debrief_note_or_request_new": "새 요청 만들기"},
}
for _lang, _translations in _RUIFIX10_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)


# B8: the renter rates the broker of a viewing (internal only). English is the source copy; vi approved in the spec,
# ru / zh / ko are first translations (back-translation check comes after the English copy is approved).
_B8_KINDS = ("review_ask", "review_skip", "review_optional", "review_send", "review_thanks",
             "review_tag_on_time", "review_tag_as_described", "review_tag_helpful", "review_tag_no_pressure",
             "review_tag_late", "review_tag_not_as_described", "review_tag_pushy_deposit", "review_tag_extra_fees")
DEBRIEF_KINDS = DEBRIEF_KINDS + _B8_KINDS
KINDS = KINDS + _B8_KINDS
_B8_TRANSLATIONS = {
    "en": {"review_ask": "How was {broker} at your {at} viewing? If you rent through this agent, your stars are added anonymously to their public score.",
           "review_skip": "Skip", "review_optional": "Thanks! Anything that stood out? (optional)",
           "review_send": "Send", "review_thanks": "Thanks — noted.",
           "review_tag_on_time": "On time", "review_tag_as_described": "Homes matched the listing",
           "review_tag_helpful": "Helpful, clear answers", "review_tag_no_pressure": "No pressure",
           "review_tag_late": "Late or rushed", "review_tag_not_as_described": "Homes differed from the listing",
           "review_tag_pushy_deposit": "Pushed me to pay a deposit", "review_tag_extra_fees": "Asked for extra fees"},
    "vi": {"review_ask": "{broker} hỗ trợ buổi xem lúc {at} thế nào? Nếu [[you]] thuê căn qua môi giới này, số sao [[you]] chấm sẽ được gộp ẩn danh vào điểm công khai của họ.",
           "review_skip": "Bỏ qua", "review_optional": "Cảm ơn! Có điểm nào đáng nói không? (không bắt buộc)",
           "review_send": "Gửi", "review_thanks": "Cảm ơn [[you]] — TrueNest đã ghi nhận.",
           "review_tag_on_time": "Đúng giờ", "review_tag_as_described": "Căn đúng như mô tả",
           "review_tag_helpful": "Nhiệt tình, trả lời rõ", "review_tag_no_pressure": "Không ép",
           "review_tag_late": "Đến muộn / vội", "review_tag_not_as_described": "Căn khác mô tả",
           "review_tag_pushy_deposit": "Ép đặt cọc", "review_tag_extra_fees": "Đòi thêm phí"},
    "ru": {"review_ask": "Как {broker} провёл(а) просмотр в {at}? Если вы снимете жильё через этого риелтора, ваша оценка анонимно войдёт в его публичный рейтинг.",
           "review_skip": "Пропустить", "review_optional": "Спасибо! Что запомнилось? (необязательно)",
           "review_send": "Отправить", "review_thanks": "Спасибо — записано.",
           "review_tag_on_time": "Вовремя", "review_tag_as_described": "Жильё соответствовало объявлению",
           "review_tag_helpful": "Помогла(о) — ясные ответы", "review_tag_no_pressure": "Без давления",
           "review_tag_late": "Опоздание или спешка", "review_tag_not_as_described": "Жильё отличалось от объявления",
           "review_tag_pushy_deposit": "Давил(а), чтобы я внёс(ла) задаток", "review_tag_extra_fees": "Просил(а) лишние платежи"},
    "zh": {"review_ask": "{broker}在{at}的看房怎么样？如果您通过这位经纪人租房，您的评分将匿名计入其公开评分。",
           "review_skip": "跳过", "review_optional": "谢谢！有什么值得一提的吗？（选填）",
           "review_send": "提交", "review_thanks": "谢谢——TrueNest 已记录。",
           "review_tag_on_time": "准时", "review_tag_as_described": "房源与描述相符",
           "review_tag_helpful": "有帮助，回答清楚", "review_tag_no_pressure": "没有施压",
           "review_tag_late": "迟到或匆忙", "review_tag_not_as_described": "房源与描述不符",
           "review_tag_pushy_deposit": "催我付定金", "review_tag_extra_fees": "要求额外费用"},
    "ko": {"review_ask": "{at} 방문에서 {broker} 중개인은 어땠나요? 이 중개인을 통해 임대하시면 별점이 익명으로 공개 평점에 반영됩니다.",
           "review_skip": "건너뛰기", "review_optional": "감사합니다! 기억에 남는 점이 있나요? (선택)",
           "review_send": "보내기", "review_thanks": "감사합니다 — 기록되었습니다.",
           "review_tag_on_time": "시간 약속을 지킴", "review_tag_as_described": "매물이 설명과 같았음",
           "review_tag_helpful": "도움이 되고 답변이 명확함", "review_tag_no_pressure": "부담을 주지 않음",
           "review_tag_late": "늦거나 서두름", "review_tag_not_as_described": "매물이 설명과 달랐음",
           "review_tag_pushy_deposit": "계약금 지불을 재촉함", "review_tag_extra_fees": "추가 비용을 요구함"},
}
for _lang, _translations in _B8_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}   # REDFIX4: web debrief reads _TEXT raw
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)


# RUIFIX15 4: short question for the web debrief card and a status label on the home (append-only).
_RUIFIX15_KINDS = ("debrief_ask_short", "debrief_status_available", "debrief_status_rented")
DEBRIEF_KINDS = DEBRIEF_KINDS + _RUIFIX15_KINDS
KINDS = KINDS + _RUIFIX15_KINDS
_RUIFIX15_TRANSLATIONS = {
    "en": {"debrief_ask_short": "Did you like this home?",
           "debrief_status_available": "Available", "debrief_status_rented": "Rented"},
    "vi": {"debrief_ask_short": "Bạn thấy căn này thế nào?",
           "debrief_status_available": "Còn trống", "debrief_status_rented": "Đã thuê"},
    "ru": {"debrief_ask_short": "Как вам этот вариант?",
           "debrief_status_available": "Свободно", "debrief_status_rented": "Сдано"},
    "zh": {"debrief_ask_short": "这套房您觉得怎么样？",
           "debrief_status_available": "可租", "debrief_status_rented": "已出租"},
    "ko": {"debrief_ask_short": "이 집 어떠셨나요?",
           "debrief_status_available": "입주 가능", "debrief_status_rented": "계약 완료"},
}
for _lang, _translations in _RUIFIX15_TRANSLATIONS.items():
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)


# B3: a separate "delete note" button after a viewing (bot = web).  Append-only, five real translations.
_B3_KINDS = ("debrief_note_current", "debrief_note_clear", "debrief_note_clear_ask", "debrief_note_clear_yes",
             "debrief_note_clear_no", "debrief_note_cleared", "debrief_note_kept")
SLOTS_EXAMPLE.update({"note": "x"})
DEBRIEF_KINDS = DEBRIEF_KINDS + _B3_KINDS
KINDS = KINDS + _B3_KINDS
_B3_TRANSLATIONS = {
    "en": {"debrief_note_current": "Your current note: {note}", "debrief_note_clear": "Delete note",
           "debrief_note_clear_ask": "Delete your note for this home? This cannot be undone.",
           "debrief_note_clear_yes": "Delete", "debrief_note_clear_no": "Keep",
           "debrief_note_cleared": "Note deleted.", "debrief_note_kept": "Note kept."},
    "vi": {"debrief_note_current": "Ghi chú hiện tại: {note}", "debrief_note_clear": "Xóa ghi chú",
           "debrief_note_clear_ask": "Xóa ghi chú của căn này? Không khôi phục được.",
           "debrief_note_clear_yes": "Xóa", "debrief_note_clear_no": "Giữ lại",
           "debrief_note_cleared": "Đã xóa ghi chú.", "debrief_note_kept": "Đã giữ ghi chú."},
    "ru": {"debrief_note_current": "Ваша текущая заметка: {note}", "debrief_note_clear": "Удалить заметку",
           "debrief_note_clear_ask": "Удалить заметку об этом объекте? Это нельзя отменить.",
           "debrief_note_clear_yes": "Удалить", "debrief_note_clear_no": "Оставить",
           "debrief_note_cleared": "Заметка удалена.", "debrief_note_kept": "Заметка сохранена без изменений."},
    "zh": {"debrief_note_current": "当前备注：{note}", "debrief_note_clear": "删除备注",
           "debrief_note_clear_ask": "要删除这套房的备注吗？删除后无法恢复。",
           "debrief_note_clear_yes": "删除", "debrief_note_clear_no": "保留",
           "debrief_note_cleared": "备注已删除。", "debrief_note_kept": "备注已保留。"},
    "ko": {"debrief_note_current": "현재 메모: {note}", "debrief_note_clear": "메모 삭제",
           "debrief_note_clear_ask": "이 매물의 메모를 삭제할까요? 되돌릴 수 없습니다.",
           "debrief_note_clear_yes": "삭제", "debrief_note_clear_no": "유지",
           "debrief_note_cleared": "메모를 삭제했습니다.", "debrief_note_kept": "메모를 유지했습니다."},
}
for _lang, _translations in _B3_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

# SECFIX15b M11 (Khanh 15/11): more than 20 messages a minute -> the extras are dropped, this notice once a minute.
KINDS = KINDS + ("too_fast",)
_FLOOD_TRANSLATIONS = {
    "en": {"too_fast": "You're sending messages too fast — please wait a minute."},
    "vi": {"too_fast": "[[You]] đang gửi tin quá nhanh — vui lòng chờ một phút."},
    "ru": {"too_fast": "Вы отправляете сообщения слишком быстро — пожалуйста, подождите минуту."},
    "zh": {"too_fast": "您发送消息太快了，请稍等一分钟。"},
    "ko": {"too_fast": "메시지를 너무 빠르게 보내고 있습니다. 1분만 기다려 주세요."},
}
for _lang, _translations in _FLOOD_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

# LANG 16/11 (Khanh): one row "Language" in renter Privacy + the title of the language page. The language names
# themselves (Tiếng Việt / English / Русский / 中文 / 한국어) are written in their own language in the app, never translated.
HUB_KINDS = HUB_KINDS + ("privacy_language",)
KINDS = KINDS + ("privacy_language",)
_LANG_ROW_TRANSLATIONS = {
    "en": {"privacy_language": "Language"},
    "vi": {"privacy_language": "Ngôn ngữ"},
    "ru": {"privacy_language": "Язык"},
    "zh": {"privacy_language": "语言"},
    "ko": {"privacy_language": "언어"},
}
for _lang, _translations in _LANG_ROW_TRANSLATIONS.items():
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

# RENTERFIX1 (Khanh 17/11, walk K1/K2/K4/K5/K6). English is the source copy.
RENTERFIX1_KINDS = (
    "notice_broker_silent_many", "notice_slots_passed", "notice_booked_changed", "my_request_today",
    "btn_new_request", "junk_redirect",
)
KINDS = KINDS + RENTERFIX1_KINDS
SLOTS_EXAMPLE.update({"old": "x"})
_RENTERFIX1_TRANSLATIONS = {
    "en": {
        "notice_broker_silent_many": "{n} agents have not answered your viewing request.",
        "notice_slots_passed": "The times you chose have already passed; please pick new ones.",
        "notice_booked_changed": "Your viewing time changed. New time: {details} (replaces {old}).",
        "my_request_today": "Your open request: budget {budget}, bedrooms {bedrooms}, area {area}. It expires today.",
        "btn_new_request": "Create a new request",
        "junk_redirect": "I help you find a home to rent. Please pick one of the options below.",
    },
    "vi": {
        "notice_broker_silent_many": "{n} môi giới chưa trả lời yêu cầu xem nhà của [[you]].",
        "notice_slots_passed": "Các giờ [[you]] chọn đã qua; vui lòng chọn giờ mới.",
        "notice_booked_changed": "Giờ xem nhà đã đổi. Giờ mới: {details} (thay cho {old}).",
        "my_request_today": "Nhu cầu đang mở: ngân sách {budget}, phòng ngủ {bedrooms}, khu vực {area}. Hết hạn hôm nay.",
        "btn_new_request": "Tạo yêu cầu mới",
        "junk_redirect": "Mình giúp [[you]] tìm nhà thuê. [[You]] chọn một mục bên dưới nhé.",
    },
    "ru": {
        "notice_broker_silent_many": "Риелторы, не ответившие на запрос просмотра: {n}.",
        "notice_slots_passed": "Выбранное вами время уже прошло; выберите новое.",
        "notice_booked_changed": "Время просмотра изменено. Новое время: {details} (вместо {old}).",
        "my_request_today": "Ваш запрос: бюджет {budget}, спальни {bedrooms}, район {area}. Истекает сегодня.",
        "btn_new_request": "Создать новый запрос",
        "junk_redirect": "Я помогаю найти жильё в аренду. Выберите один из вариантов ниже.",
    },
    "zh": {
        "notice_broker_silent_many": "有 {n} 位经纪人尚未回复看房请求。",
        "notice_slots_passed": "您选择的时间已经过去，请选择新时间。",
        "notice_booked_changed": "看房时间已更改。新时间：{details}（替换 {old}）。",
        "my_request_today": "您的需求：预算 {budget}，卧室 {bedrooms}，区域 {area}。今天到期。",
        "btn_new_request": "创建新需求",
        "junk_redirect": "我可以帮您找租房。请在下方选择一项。",
    },
    "ko": {
        "notice_broker_silent_many": "중개인 {n}명이 아직 방문 요청에 답하지 않았습니다.",
        "notice_slots_passed": "선택한 시간이 이미 지났습니다. 새 시간을 선택하세요.",
        "notice_booked_changed": "방문 시간이 변경되었습니다. 새 시간: {details} ({old}에서 변경).",
        "my_request_today": "진행 중인 요청: 예산 {budget}, 침실 {bedrooms}, 지역 {area}. 오늘 만료됩니다.",
        "btn_new_request": "새 요청 만들기",
        "junk_redirect": "집 임대 찾기를 도와드립니다. 아래에서 하나를 선택해 주세요.",
    },
}
for _lang, _translations in _RENTERFIX1_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

# RENTERFIX3 B7 (Khanh 17/11): a locked hour on the schedule says why on the page (the 4 hour notice rule, MIN_NOTICE).
SCHEDULE_KINDS = SCHEDULE_KINDS + ("schedule_locked_note",)
KINDS = KINDS + ("schedule_locked_note",)
_LOCKED_NOTE_TRANSLATIONS = {
    "en": {"schedule_locked_note": "Hours less than 4 hours away can't be picked."},
    "vi": {"schedule_locked_note": "Giờ cách bây giờ chưa đủ 4 tiếng thì chưa chọn được."},
    "ru": {"schedule_locked_note": "Время менее чем через 4 часа выбрать нельзя."},
    "zh": {"schedule_locked_note": "距现在不足 4 小时的时间无法选择。"},
    "ko": {"schedule_locked_note": "지금부터 4시간 이내의 시간은 선택할 수 없습니다."},
}
for _lang, _translations in _LOCKED_NOTE_TRANSLATIONS.items():
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

# RENTERFIX5 (Khanh 17/11, walk K3/T3/T4). English is the source copy. prep_soon_head is the existing S8 line,
# re-stated for ko only: the broker name no longer sits in front of a particle that has to match its last letter.
KINDS = KINDS + ("unread_request", "notice_declined_next", "prep_soon_head2")
_RENTERFIX5_TRANSLATIONS = {
    "en": {
        "unread_request": "I couldn't read this message. Pick one of the options below or try writing it again.",
        "notice_declined_next": "Open Compare offers to choose another agent or different times.",
    },
    "vi": {
        "unread_request": "Mình chưa đọc được tin này. [[You]] bấm một mục bên dưới hoặc thử viết lại nhé.",
        "notice_declined_next": "Mở So sánh đề xuất để chọn môi giới khác hoặc giờ khác.",
    },
    "ru": {
        "unread_request": "Я не смог прочитать это сообщение. Выберите вариант ниже или попробуйте написать его иначе.",
        "notice_declined_next": "Откройте «Сравнить предложения», чтобы выбрать другого риелтора или другое время.",
    },
    "zh": {
        "unread_request": "我暂时无法读懂这条消息。请点击下方选项，或试着重新写一遍。",
        "notice_declined_next": "打开“比较提案”，选择其他经纪人或其他时间。",
    },
    "ko": {
        "unread_request": "이 메시지를 읽지 못했습니다. 아래에서 하나를 선택하거나 다시 작성해 주세요.",
        "notice_declined_next": "'제안 비교'를 열어 다른 중개인이나 다른 시간을 선택하세요.",
    },
}
for _lang, _translations in _RENTERFIX5_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)
# prep_soon_head2: the same S8 line, ko without the particle after the name; the other four are copied unchanged.
for _lang, _table in (("en", _EN), ("vi", _VI), ("ru", _RU), ("zh", _ZH)):
    _table["prep_soon_head2"] = _table["prep_soon_head"]
_KO["prep_soon_head2"] = "집 보기가 30분 후 시작됩니다 (중개인 {broker}, {time}). 다음 4가지를 기억하세요:"


# RWFIX (18/11, renter-walk-B). English is the source copy.
# contacts_count_one / _few: singular / plural forms of the count line (en one|other; ru one|few|many; vi/zh/ko have no
# number forms, so they repeat the base line). offer_viewing_past: the viewing time has passed. privacy_contacts_sub:
# its own description for the Privacy row "Who has your number". history_no_verdict: right column of History when the
# renter gave no answer after a viewing.
_RWFIX_SCHEDULE_KINDS = ("contacts_count_one", "contacts_count_few", "offer_viewing_past")
_RWFIX_HUB_KINDS = ("privacy_contacts_sub", "history_no_verdict")
SCHEDULE_KINDS = SCHEDULE_KINDS + _RWFIX_SCHEDULE_KINDS
HUB_KINDS = HUB_KINDS + _RWFIX_HUB_KINDS
KINDS = KINDS + _RWFIX_SCHEDULE_KINDS + _RWFIX_HUB_KINDS
_RWFIX_TRANSLATIONS = {
    "en": {"contacts_count_one": "agent received your contact", "contacts_count_few": "agents received your contact",
           "offer_viewing_past": "Viewing time has passed",
           "privacy_contacts_sub": "Agents who received your number", "history_no_verdict": "No answer"},
    "vi": {"contacts_count_one": "môi giới đã nhận liên hệ", "contacts_count_few": "môi giới đã nhận liên hệ",
           "offer_viewing_past": "Đã qua giờ xem",
           "privacy_contacts_sub": "Môi giới đã nhận số của [[you]]", "history_no_verdict": "Chưa trả lời"},
    "ru": {"contacts_count_one": "риелтор получил контакт", "contacts_count_few": "риелтора получили контакт",
           "offer_viewing_past": "Время просмотра прошло",
           "privacy_contacts_sub": "Риелторы, получившие ваш номер", "history_no_verdict": "Без ответа"},
    "zh": {"contacts_count_one": "位经纪人收到了联系方式", "contacts_count_few": "位经纪人收到了联系方式",
           "offer_viewing_past": "看房时间已过",
           "privacy_contacts_sub": "已收到您号码的经纪人", "history_no_verdict": "未回答"},
    "ko": {"contacts_count_one": "명의 중개인이 연락처를 받음", "contacts_count_few": "명의 중개인이 연락처를 받음",
           "offer_viewing_past": "방문 시간이 지났습니다",
           "privacy_contacts_sub": "내 번호를 받은 중개인", "history_no_verdict": "응답 없음"},
}
# RWFIX 7: ru main button on Offers wrapped to 3 lines at 390px. Re-stated here (the earlier line stays untouched:
# the RENTERUI guards allow only added lines); back-translation: "Sign up for a viewing: {n}".
_RU["btn_schedule_n"] = "Записаться на просмотр: {n}"
for _lang, _translations in _RWFIX_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)


# KHO_START (K3b, 18/11/2026): the client bot opened from the public /kho page ("Xin xem" -> t.me/<bot>?start=k_<code>).
# English is the source copy; Vietnamese follows the [[You]] rule; ru/zh/ko fall back to the English copy until translated.
SLOTS_EXAMPLE.update({"home": "1 BR · Hải Châu · 12M"})
_KHO_START_KINDS = ("khostart_intro", "khostart_has_request", "khostart_btn_attach", "khostart_btn_new",
                    "khostart_attached", "khostart_gone", "khostart_confirm_new", "khostart_btn_close_new",
                    "khostart_btn_attach_old")
KINDS = KINDS + _KHO_START_KINDS
_KHO_START_TRANSLATIONS = {
    "en": {"khostart_intro": "You are looking at: {home}. We filled in a request from this home. Check it and tap Post, or edit it.",
           "khostart_has_request": "You are looking at: {home}. You already have an open request. What should we do with this home?",
           "khostart_btn_attach": "Add this home to my open request",
           "khostart_btn_new": "Create a new request",
           "khostart_attached": "Done. {home} is now in the homes for your request.",
           "khostart_gone": "This home is no longer available. You can describe what you are looking for instead.",
           "khostart_confirm_new": "You have 1 open request. You can have only one at a time. What should we do?",
           "khostart_btn_close_new": "Close the old request and create a new one",
           "khostart_btn_attach_old": "Add this home to the old request"},
    "vi": {"khostart_intro": "[[You]] đang xem: {home}. Chúng tôi đã điền sẵn nhu cầu từ căn này. [[You]] kiểm tra rồi bấm Đăng, hoặc sửa lại.",
           "khostart_has_request": "[[You]] đang xem: {home}. [[You]] đang có một nhu cầu mở. Làm gì với căn này?",
           "khostart_btn_attach": "Gắn căn này vào yêu cầu hiện có",
           "khostart_btn_new": "Tạo yêu cầu mới",
           "khostart_attached": "Xong. {home} đã nằm trong các căn của nhu cầu [[you]].",
           "khostart_gone": "Căn này không còn nữa. [[You]] có thể mô tả căn đang tìm.",
           "khostart_confirm_new": "[[You]] đang có 1 yêu cầu mở. Mỗi lần chỉ có một yêu cầu. Làm gì tiếp?",
           "khostart_btn_close_new": "Đóng yêu cầu cũ và tạo mới",
           "khostart_btn_attach_old": "Gắn căn vào yêu cầu cũ"},
}
for _lang, _translations in _KHO_START_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI}[_lang].update(_translations)
# K4 (Khanh/coordinator 19/11): every KHO_START line is written in ru, zh and ko (no fallback to English).
_RU.update({
    "khostart_intro": "Вы смотрите: {home}. Мы заполнили запрос по этой квартире. Проверьте его и нажмите «Опубликовать» или измените.",
    "khostart_has_request": "Вы смотрите: {home}. У вас уже есть открытый запрос. Что сделать с этой квартирой?",
    "khostart_btn_attach": "Добавить эту квартиру в мой запрос",
    "khostart_btn_new": "Создать новый запрос",
    "khostart_attached": "Готово. {home} теперь в квартирах вашего запроса.",
    "khostart_gone": "Эта квартира больше недоступна. Вы можете описать, что ищете.",
    "khostart_confirm_new": "У вас 1 открытый запрос. Одновременно может быть только один. Что сделать?",
    "khostart_btn_close_new": "Закрыть старый запрос и создать новый",
    "khostart_btn_attach_old": "Добавить квартиру в старый запрос"})
_ZH.update({
    "khostart_intro": "您正在查看：{home}。我们已根据这套房源填好需求。请检查后点击发布，或自行修改。",
    "khostart_has_request": "您正在查看：{home}。您已有一个进行中的需求。要如何处理这套房源？",
    "khostart_btn_attach": "把这套房源加入我现有的需求",
    "khostart_btn_new": "创建新需求",
    "khostart_attached": "完成。{home} 已加入您需求的房源中。",
    "khostart_gone": "这套房源已不可用。您可以描述想找的房子。",
    "khostart_confirm_new": "您有 1 个进行中的需求，同一时间只能有一个。要如何处理？",
    "khostart_btn_close_new": "关闭旧需求并创建新需求",
    "khostart_btn_attach_old": "把房源加入旧需求"})
_KO.update({
    "khostart_intro": "보고 계신 매물: {home}. 이 매물로 요청을 미리 채워 두었습니다. 확인 후 게시를 누르거나 수정해 주세요.",
    "khostart_has_request": "보고 계신 매물: {home}. 이미 진행 중인 요청이 있습니다. 이 매물을 어떻게 할까요?",
    "khostart_btn_attach": "이 매물을 내 요청에 추가",
    "khostart_btn_new": "새 요청 만들기",
    "khostart_attached": "완료되었습니다. {home} 매물이 요청의 매물 목록에 추가되었습니다.",
    "khostart_gone": "이 매물은 더 이상 이용할 수 없습니다. 찾고 계신 조건을 설명해 주세요.",
    "khostart_confirm_new": "진행 중인 요청이 1개 있습니다. 한 번에 하나만 가질 수 있습니다. 어떻게 할까요?",
    "khostart_btn_close_new": "이전 요청을 닫고 새로 만들기",
    "khostart_btn_attach_old": "이전 요청에 매물 추가"})


def _add_texts(table):
    """PRODFIX 19/11: register new lines in all five languages; English is the source, vi follows [[You]]."""
    global KINDS
    KINDS = KINDS + tuple(table["en"])
    for _code, _lines in table.items():
        if _code == "vi":
            _lines = {key: _renter_vi(value) for key, value in _lines.items()}
        {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_code].update(_lines)


KHO_A1_KINDS = (
    "kho_a1_when_ask", "kho_a1_band_morning", "kho_a1_band_afternoon", "kho_a1_band_evening",
    "kho_a1_when_none", "kho_a1_when_too_soon", "kho_a1_when_expired", "kho_a1_contact_ask",
    "kho_a1_btn_telegram", "kho_a1_btn_phone", "kho_a1_btn_zalo", "kho_a1_btn_whatsapp",
    "kho_a1_contact_type", "kho_a1_contact_bad", "kho_a1_confirm_times", "kho_a1_confirm_contact",
    "kho_a1_btn_send", "kho_a1_sent", "kho_a1_no_broker",
)
_add_texts({
    "en": {
        "kho_a1_when_ask": "When are you free to view this home? Pick one or more times, then tap Done. The agent will confirm the exact hour.",
        "kho_a1_band_morning": "morning", "kho_a1_band_afternoon": "afternoon", "kho_a1_band_evening": "evening",
        "kho_a1_when_none": "Pick at least one time first.",
        "kho_a1_when_too_soon": "That time is too soon or no longer available. Please pick another.",
        "kho_a1_when_expired": "The times you picked have passed. Please pick new times.",
        "kho_a1_contact_ask": "How should the agent contact you?", "kho_a1_btn_telegram": "Telegram {handle}",
        "kho_a1_btn_phone": "Phone", "kho_a1_btn_zalo": "Zalo", "kho_a1_btn_whatsapp": "WhatsApp",
        "kho_a1_contact_type": "Type your {channel} number.",
        "kho_a1_contact_bad": "That number does not look right. Please type it again.",
        "kho_a1_confirm_times": "Free times: {times}", "kho_a1_confirm_contact": "Contact: {contact}",
        "kho_a1_btn_send": "Send to the agent",
        "kho_a1_sent": "Sent to {n} agent(s). They will pick an exact hour; you will get their contact once they confirm.",
        "kho_a1_no_broker": "Your request is saved, but no agent of this home can take viewings right now. We will show you other homes.",
    },
    "vi": {
        "kho_a1_when_ask": "[[You]] rảnh xem căn lúc nào? Chọn một hoặc nhiều buổi rồi bấm Xong. Môi giới sẽ chốt giờ cụ thể.",
        "kho_a1_band_morning": "sáng", "kho_a1_band_afternoon": "chiều", "kho_a1_band_evening": "tối",
        "kho_a1_when_none": "Chọn ít nhất một buổi trước đã.",
        "kho_a1_when_too_soon": "Buổi đó quá gần hoặc không còn. Chọn buổi khác nhé.",
        "kho_a1_when_expired": "Các buổi đã chọn đã qua. Chọn lại buổi mới nhé.",
        "kho_a1_contact_ask": "Môi giới liên hệ [[you]] qua đâu?", "kho_a1_btn_telegram": "Telegram {handle}",
        "kho_a1_btn_phone": "Điện thoại", "kho_a1_btn_zalo": "Zalo", "kho_a1_btn_whatsapp": "WhatsApp",
        "kho_a1_contact_type": "Gõ số {channel} của [[you]].",
        "kho_a1_contact_bad": "Số này chưa đúng. Gõ lại giúp mình nhé.",
        "kho_a1_confirm_times": "Giờ rảnh: {times}", "kho_a1_confirm_contact": "Liên hệ: {contact}",
        "kho_a1_btn_send": "Gửi môi giới",
        "kho_a1_sent": "Đã gửi {n} môi giới. Môi giới chốt giờ xong [[you]] sẽ nhận liên hệ.",
        "kho_a1_no_broker": "Đã lưu yêu cầu, nhưng hiện chưa môi giới nào của căn này nhận lịch xem. Chúng tôi sẽ gửi [[you]] căn khác.",
    },
    "ko": {
        "kho_a1_when_ask": "이 집을 볼 수 있는 시간은 언제인가요? 하나 이상 선택한 뒤 완료를 누르세요. 중개인이 정확한 시간을 확정합니다.",
        "kho_a1_band_morning": "오전", "kho_a1_band_afternoon": "오후", "kho_a1_band_evening": "저녁",
        "kho_a1_when_none": "먼저 시간을 하나 이상 선택하세요.",
        "kho_a1_when_too_soon": "너무 촉박하거나 더 이상 가능하지 않은 시간입니다. 다른 시간을 선택하세요.",
        "kho_a1_when_expired": "선택한 시간이 지났습니다. 새 시간을 선택하세요.",
        "kho_a1_contact_ask": "중개인이 어떻게 연락하면 될까요?", "kho_a1_btn_telegram": "Telegram {handle}",
        "kho_a1_btn_phone": "전화", "kho_a1_btn_zalo": "Zalo", "kho_a1_btn_whatsapp": "WhatsApp",
        "kho_a1_contact_type": "{channel} 번호를 입력하세요.", "kho_a1_contact_bad": "올바른 번호가 아닌 것 같습니다. 다시 입력하세요.",
        "kho_a1_confirm_times": "가능한 시간: {times}", "kho_a1_confirm_contact": "연락처: {contact}", "kho_a1_btn_send": "중개인에게 보내기",
        "kho_a1_sent": "중개인 {n}명에게 보냈습니다. 정확한 시간이 확정되면 연락처를 받게 됩니다.",
        "kho_a1_no_broker": "요청은 저장되었지만 현재 이 집의 중개인이 방문을 받을 수 없습니다. 다른 집을 보여 드리겠습니다.",
    },
    "zh": {
        "kho_a1_when_ask": "您什么时候方便看这套房？请选择一个或多个时段，然后点击完成。经纪人会确认具体时间。",
        "kho_a1_band_morning": "上午", "kho_a1_band_afternoon": "下午", "kho_a1_band_evening": "晚上",
        "kho_a1_when_none": "请先选择至少一个时段。", "kho_a1_when_too_soon": "该时段太近或已不可用。请选择其他时段。",
        "kho_a1_when_expired": "您选择的时段已过。请重新选择。", "kho_a1_contact_ask": "经纪人应如何联系您？",
        "kho_a1_btn_telegram": "Telegram {handle}", "kho_a1_btn_phone": "电话", "kho_a1_btn_zalo": "Zalo", "kho_a1_btn_whatsapp": "WhatsApp",
        "kho_a1_contact_type": "请输入您的 {channel} 号码。", "kho_a1_contact_bad": "这个号码似乎不对。请重新输入。",
        "kho_a1_confirm_times": "方便时间：{times}", "kho_a1_confirm_contact": "联系方式：{contact}", "kho_a1_btn_send": "发送给经纪人",
        "kho_a1_sent": "已发送给 {n} 位经纪人。他们会选定具体时间；确认后您将获得联系方式。",
        "kho_a1_no_broker": "您的需求已保存，但目前这套房没有经纪人可接待看房。我们会为您展示其他房源。",
    },
    "ru": {
        "kho_a1_when_ask": "Когда вам удобно посмотреть это жильё? Выберите один или несколько периодов и нажмите «Готово». Агент уточнит точное время.",
        "kho_a1_band_morning": "утро", "kho_a1_band_afternoon": "день", "kho_a1_band_evening": "вечер",
        "kho_a1_when_none": "Сначала выберите хотя бы один период.", "kho_a1_when_too_soon": "Это время слишком близко или уже недоступно. Выберите другое.",
        "kho_a1_when_expired": "Выбранное время уже прошло. Выберите новое.", "kho_a1_contact_ask": "Как агенту связаться с вами?",
        "kho_a1_btn_telegram": "Telegram {handle}", "kho_a1_btn_phone": "Телефон", "kho_a1_btn_zalo": "Zalo", "kho_a1_btn_whatsapp": "WhatsApp",
        "kho_a1_contact_type": "Введите номер {channel}.", "kho_a1_contact_bad": "Похоже, номер указан неверно. Введите его ещё раз.",
        "kho_a1_confirm_times": "Свободное время: {times}", "kho_a1_confirm_contact": "Контакт: {contact}", "kho_a1_btn_send": "Отправить агенту",
        "kho_a1_sent": "Отправлено агентам: {n}. Они выберут точное время; после подтверждения вы получите их контакты.",
        "kho_a1_no_broker": "Ваш запрос сохранён, но сейчас ни один агент этого жилья не может провести показ. Мы покажем вам другие варианты.",
    },
})

# UX renter bot round 2 (24/11/2026): approved public copy and compact labels.
# Kept as one late override so every caller (bot, outbox and web bootstrap) reads the same five-language table.
_UXR2_KINDS = (
    "debrief_add_details", "debrief_none_liked_more", "debrief_none_liked_open",
    "debrief_find_more", "debrief_edit_request", "lock_more_agents",
)
SLOTS_EXAMPLE.update({"send": "Confirm"})
KINDS = KINDS + _UXR2_KINDS
DEBRIEF_KINDS = DEBRIEF_KINDS + _UXR2_KINDS
_UXR2_TRANSLATIONS = {
    "en": {
        "debrief_add_details": "Add details",
        "debrief_none_liked_more": "You didn't like any of these homes. Shall we look for more?",
        "debrief_none_liked_open": "Your request is still open; we'll tell you as soon as a new home comes in. For more homes, widen your criteria.",
        "debrief_find_more": "Find more", "debrief_edit_request": "Edit request",
        "lock_more_agents": "✓ 5 more agents invited",
    },
    "vi": {
        "debrief_add_details": "Thêm chi tiết",
        "debrief_none_liked_more": "[[You]] chưa ưng căn nào. Mình tìm thêm nhé?",
        "debrief_none_liked_open": "Nhu cầu của [[you]] vẫn mở; có căn mới mình sẽ báo ngay. Muốn có thêm căn, [[you]] hãy nới tiêu chí.",
        "debrief_find_more": "Tìm thêm", "debrief_edit_request": "Sửa nhu cầu",
        "lock_more_agents": "✓ Đã mời thêm 5 môi giới",
    },
    "ru": {
        "debrief_add_details": "Добавить детали",
        "debrief_none_liked_more": "Вам не подошёл ни один вариант. Поискать ещё?",
        "debrief_none_liked_open": "Ваш запрос ещё открыт; мы сообщим, как только появится новый вариант. Чтобы вариантов было больше, расширьте критерии.",
        "debrief_find_more": "Искать ещё", "debrief_edit_request": "Изменить запрос",
        "lock_more_agents": "✓ Приглашены ещё 5 агентов",
    },
    "zh": {
        "debrief_add_details": "添加详情",
        "debrief_none_liked_more": "这些房源您都不喜欢。要继续找吗？",
        "debrief_none_liked_open": "您的需求仍然有效；有新房源时我们会立即通知。如需更多房源，请放宽条件。",
        "debrief_find_more": "继续寻找", "debrief_edit_request": "修改需求",
        "lock_more_agents": "✓ 已邀请另外 5 位经纪人",
    },
    "ko": {
        "debrief_add_details": "세부 정보 추가",
        "debrief_none_liked_more": "마음에 드는 집이 없으셨나요? 더 찾아볼까요?",
        "debrief_none_liked_open": "요청은 아직 열려 있습니다. 새 집이 들어오면 바로 알려 드릴게요. 더 많은 집을 보려면 조건을 넓혀 주세요.",
        "debrief_find_more": "더 찾기", "debrief_edit_request": "요청 수정",
        "lock_more_agents": "✓ 중개인 5명 추가 초대",
    },
}
for _lang, _translations in _UXR2_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)

_UXR2_OVERRIDES = {
    "en": {
        "stale": "This button is no longer active. Type /my to see your requests.",
        "debrief_ask": "Your {at} viewing with {broker}: how was this home? One tap per home.",
        "debrief_stop": "Hide this message",
        "khostart_intro": "You are looking at: {home}. We filled in a request from this home. Check it and tap {send}, or edit it.",
        "khostart_btn_close_new": "Close old, start new", "khostart_btn_attach": "Add to my open request",
        "khostart_btn_attach_old": "Add to the old request",
    },
    "vi": {
        "stale": "Nút này không còn hiệu lực. [[You]] gõ /my để xem các nhu cầu.",
        "notice_round_full": "Lượt này đã đủ môi giới trả lời. [[You]] có thể yêu cầu thêm.",
        "debrief_ask": "Buổi xem lúc {at} với {broker}: [[you]] thấy căn này thế nào? Mỗi căn một chạm.",
        "debrief_remind": "[[You]] còn nhớ buổi xem với {broker} hôm {date}? Một chạm cho mỗi căn giúp mình lọc căn sát ý [[you]] hơn.",
        "debrief_done": "Tóm tắt các căn [[you]] đã xem:",
        "debrief_thanks": "Cảm ơn [[you]], mình đã ghi lại buổi xem này.",
        "debrief_hint_autoclose": "Tự đóng sau 2 phút nếu [[you]] không chạm. Ghi chú của [[you]] không gửi cho môi giới.",
        "debrief_ask_short": "[[You]] thấy căn này thế nào?",
        "debrief_stop": "Ẩn tin này",
        "khostart_intro": "[[You]] đang xem: {home}. Chúng tôi đã điền sẵn nhu cầu từ căn này. [[You]] kiểm tra rồi bấm {send}, hoặc sửa lại.",
        "khostart_btn_attach": "Gắn vào yêu cầu đang mở",
    },
    "ru": {
        "stale": "Эта кнопка больше не действует. Введите /my, чтобы увидеть свои запросы.",
        "debrief_ask": "Ваш просмотр в {at} с {broker}: как вам эта квартира? Одно нажатие для каждой.",
        "debrief_stop": "Скрыть сообщение", "debrief_verdict_not_viewed": "Не посмотрел",
        "answer_deposited_signed": "Залог / договор", "followup_deposited": "Залог / договор подписан",
        "khostart_intro": "Вы смотрите: {home}. Мы заполнили запрос по этой квартире. Проверьте его и нажмите «{send}» или измените.",
        "khostart_btn_attach": "Добавить в мой запрос", "khostart_btn_close_new": "Закрыть старый, создать",
        "khostart_btn_attach_old": "Добавить в старый запрос",
    },
    "zh": {
        "stale": "这个按钮已经失效。输入 /my 查看您的需求。",
        "debrief_ask": "您在 {at} 与 {broker} 看房：这套房怎么样？每套房点一次。",
        "debrief_stop": "隐藏此消息",
        "khostart_intro": "您正在查看：{home}。我们已根据这套房源填好需求。请检查后点击{send}，或自行修改。",
    },
    "ko": {
        "stale": "더 이상 사용할 수 없는 버튼입니다. /my를 입력해 요청을 확인하세요.",
        "debrief_ask": "{at}에 {broker}님과 본 이 집은 어떠셨나요? 집마다 한 번씩 눌러 주세요.",
        "debrief_stop": "이 메시지 숨기기",
        "khostart_intro": "보고 계신 매물: {home}. 이 매물로 요청을 미리 채워 두었습니다. 확인 후 {send} 버튼을 누르거나 수정해 주세요.",
    },
}
for _lang, _translations in _UXR2_OVERRIDES.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)


# PRODFIX 19/11 viec 2: the renter bot's own error handler apologises once in the renter's language.
_add_texts({
    "en": {"error_generic": "Sorry, something went wrong. Please try again."},
    "vi": {"error_generic": "Xin lỗi, có lỗi xảy ra. [[You]] vui lòng thử lại nhé."},
    "ru": {"error_generic": "Извините, что-то пошло не так. Пожалуйста, попробуйте ещё раз."},
    "zh": {"error_generic": "抱歉，出了点问题。请再试一次。"},
    "ko": {"error_generic": "죄송합니다. 문제가 발생했습니다. 다시 시도해 주세요."},
})

# Telegram can retain inbound updates during an outage. Send this before the normal answer when one is >10 min old.
_add_texts({
    "en": {"late_reply_apology": "Sorry for the late reply."},
    "vi": {"late_reply_apology": "Xin lỗi vì đã trả lời muộn."},
    "ru": {"late_reply_apology": "Извините за поздний ответ."},
    "zh": {"late_reply_apology": "抱歉回复晚了。"},
    "ko": {"late_reply_apology": "답변이 늦어 죄송합니다."},
})

# PRODFIX 19/11 viec 4 (RB-09): the renter shared their own contact; the number is saved, the bot says so once.
_add_texts({
    "en": {"contact_saved": "Thanks, your number is saved."},
    "vi": {"contact_saved": "Cảm ơn [[you]], số điện thoại đã được lưu."},
    "ru": {"contact_saved": "Спасибо, ваш номер сохранён."},
    "zh": {"contact_saved": "谢谢，您的号码已保存。"},
    "ko": {"contact_saved": "감사합니다. 전화번호가 저장되었습니다."},
})

# PRODFIX 19/11 viec 7 (K6, RB-34): /my and /start say an unfinished request is still there, with two buttons.
_add_texts({
    "en": {"draft_pending": "You have an unfinished request. Continue it or discard it?",
           "btn_draft_continue": "Continue", "btn_draft_discard": "Discard draft"},
    "vi": {"draft_pending": "[[You]] còn một yêu cầu đang soạn dở. Làm tiếp hay bỏ nháp?",
           "btn_draft_continue": "Làm tiếp", "btn_draft_discard": "Bỏ nháp"},
    "ru": {"draft_pending": "У вас есть незаконченный запрос. Продолжить или удалить черновик?",
           "btn_draft_continue": "Продолжить", "btn_draft_discard": "Удалить черновик"},
    "zh": {"draft_pending": "您有一个尚未完成的需求。继续填写还是放弃草稿？",
           "btn_draft_continue": "继续", "btn_draft_discard": "放弃草稿"},
    "ko": {"draft_pending": "작성 중인 요청이 있습니다. 계속할까요, 초안을 삭제할까요?",
           "btn_draft_continue": "계속하기", "btn_draft_discard": "초안 삭제"},
})


# KHO-RULE round 2 (owner decisions 26, 40): the price of a card changed between the page and the press.
_PRICE_CHANGED = {
    "vi": ("Giá căn {home} vừa đổi từ {old} sang {new}. Bạn vẫn muốn xem chứ?", "Có", "Không",
           "Đã gửi yêu cầu xem.", "Đã bỏ qua căn này."),
    "en": ("The price of {home} just changed from {old} to {new}. Do you still want to view it?", "Yes", "No",
           "Viewing request sent.", "Skipped this home."),
}


def price_changed_text(lang, home, old_vnd, new_vnd):
    template = _PRICE_CHANGED.get(lang, _PRICE_CHANGED["en"])[0]
    return template.format(home=home, old=money(old_vnd / 1_000_000, lang), new=money(new_vnd / 1_000_000, lang))


def price_changed_button(which, lang):
    entry = _PRICE_CHANGED.get(lang, _PRICE_CHANGED["en"])
    return entry[1 if which == "yes" else 2]


def price_changed_ack(which, lang):
    entry = _PRICE_CHANGED.get(lang, _PRICE_CHANGED["en"])
    return entry[3 if which == "yes" else 4]


# RENTNOTIFY (owner 29/11): the broker changed a home the renter is looking at. English is the standard; other
# languages fall back to it, like _PRICE_CHANGED.
_LISTING_CHANGED = {
    "en": {"price": "A home you were looking at changed: {home} is now {new} (was {old}).",
           "rented": "{home} has just been rented and is no longer available.",
           "bedrooms": "{home} now has {n} bedrooms (was {m})."},
    "vi": {"price": "Căn bạn đang xem có thay đổi: {home} nay giá {new} (trước đó {old}).",
           "rented": "{home} vừa có người thuê, không còn trống nữa.",
           "bedrooms": "{home} nay có {n} phòng ngủ (trước đó {m})."},
    "ko": {"price": "보고 계신 매물에 변경이 있습니다. {home} 가격이 {new}(으)로 바뀌었습니다 (이전 {old}).",
           "rented": "{home} 매물이 방금 임대되어 더 이상 이용할 수 없습니다.",
           "bedrooms": "{home} 침실 수가 {n}개로 바뀌었습니다 (이전 {m}개)."},
    "zh": {"price": "您关注的房源有变动：{home} 现价 {new}（原价 {old}）。",
           "rented": "{home} 刚刚已被租出，不再可租。",
           "bedrooms": "{home} 现为 {n} 间卧室（原为 {m} 间）。"},
    "ru": {"price": "В объекте, который вы смотрите, есть изменение: {home} теперь стоит {new} (было {old}).",
           "rented": "{home} только что сдан и больше недоступен.",
           "bedrooms": "В {home} теперь спален: {n} (было {m})."},
}


# RENTNOTIFY4 (owner 29/11): the same notice also says when the new value no longer fits the request, when a booked
# viewing was cancelled because the home is rented, and which similar homes are still free. English is the standard.
_LISTING_CHANGED_MORE = {
    "en": {"price_over": "The price of {home} changed from {old} to {new}, over your budget of {budget}. "
                         "This home has been moved to the bottom of your proposals.",
           "bedrooms_miss": "{home} was updated from {m} to {n} bedrooms, which no longer matches what you need. "
                            "This home has been moved to the bottom of your proposals.",
           "cancelled": "Your viewing at {at} for this home is cancelled.",
           "cancelled_reopened": "{home} has been updated as available again. Your viewing at {at} was cancelled earlier. "
                                 "You can book a new viewing.",
           "similar": "Similar homes still available:",
           "keep": "Still want to view", "skip": "Skip this home",
           "keep_ack": "This home is kept in your proposals.",
           "skip_ack": "Done, this home is removed from your proposals.",
           "over_budget": "Over your budget", "bedrooms_miss_flag": "Bedrooms do not match"},
    "vi": {"price_over": "Giá căn {home} đã đổi từ {old} thành {new}, vượt ngân sách {budget} của bạn. "
                         "Căn này được chuyển xuống cuối danh sách đề xuất.",
           "bedrooms_miss": "Căn {home} được cập nhật từ {m} thành {n} phòng ngủ, không còn khớp nhu cầu của bạn. "
                            "Căn này được chuyển xuống cuối danh sách đề xuất.",
           "cancelled": "Lịch xem căn này lúc {at} của bạn đã được hủy.",
           "cancelled_reopened": "{home} đã được cập nhật lại là còn trống. Lịch xem lúc {at} của bạn đã bị hủy trước đó. "
                                 "Bạn có thể đặt lịch xem mới.",
           "similar": "Một số căn tương tự còn trống:",
           "keep": "Vẫn muốn xem", "skip": "Bỏ qua căn này",
           "keep_ack": "Đã giữ căn này trong danh sách đề xuất của bạn.",
           "skip_ack": "Đã bỏ căn này khỏi danh sách đề xuất.",
           "over_budget": "Vượt ngân sách", "bedrooms_miss_flag": "Số phòng ngủ không khớp"},
    "ko": {"price_over": "{home} 가격이 {old}에서 {new}(으)로 변경되어 예산 {budget}을(를) 넘습니다. "
                         "이 매물은 제안 목록 맨 아래로 이동되었습니다.",
           "bedrooms_miss": "{home} 침실 수가 {m}개에서 {n}개로 업데이트되어 필요하신 조건과 더 이상 맞지 않습니다. "
                            "이 매물은 제안 목록 맨 아래로 이동되었습니다.",
           "cancelled": "이 매물의 {at} 방문 일정이 취소되었습니다.",
           "cancelled_reopened": "{home} 매물이 다시 이용 가능으로 업데이트되었습니다. {at} 방문 일정은 앞서 취소되었습니다. "
                                 "새로 방문 일정을 예약하실 수 있습니다.",
           "similar": "비슷한 매물 중 아직 가능한 곳:",
           "keep": "계속 보고 싶어요", "skip": "이 매물 건너뛰기",
           "keep_ack": "이 매물을 제안 목록에 그대로 두었습니다.",
           "skip_ack": "이 매물을 제안 목록에서 뺐습니다.",
           "over_budget": "예산 초과", "bedrooms_miss_flag": "침실 수 불일치"},
    "zh": {"price_over": "{home} 的价格已从 {old} 调整为 {new}，超出您的预算 {budget}。"
                         "该房源已移到推荐列表末尾。",
           "bedrooms_miss": "{home} 的卧室数已从 {m} 间更新为 {n} 间，不再符合您的需求。该房源已移到推荐列表末尾。",
           "cancelled": "您在 {at} 看这套房的预约已取消。",
           "cancelled_reopened": "{home} 已更新为可租状态。您在 {at} 的看房预约此前已被取消。"
                                 "您可以重新预约看房时间。",
           "similar": "仍可租的类似房源：",
           "keep": "仍想看房", "skip": "跳过这套",
           "keep_ack": "已将这套房源保留在您的推荐列表中。",
           "skip_ack": "已将这套房源从推荐中移除。",
           "over_budget": "超出预算", "bedrooms_miss_flag": "卧室数不符"},
    "ru": {"price_over": "Цена {home} изменилась с {old} на {new}, это выше вашего бюджета {budget}. "
                         "Объект перемещён в конец списка предложений.",
           "bedrooms_miss": "В {home} количество спален изменено с {m} на {n}, и объект больше не соответствует "
                            "вашим требованиям. Объект перемещён в конец списка предложений.",
           "cancelled": "Ваш просмотр этого объекта в {at} отменён.",
           "cancelled_reopened": "{home} снова отмечен как свободный. Ваш просмотр в {at} был отменён ранее. "
                                 "Вы можете записаться на новый просмотр.",
           "similar": "Похожие объекты, которые ещё свободны:",
           "keep": "Всё ещё хочу посмотреть", "skip": "Пропустить объект",
           "keep_ack": "Объект оставлен в вашем списке предложений.",
           "skip_ack": "Готово, объект убран из предложений.",
           "over_budget": "Выше бюджета", "bedrooms_miss_flag": "Спальни не подходят"},
}


def listing_change_more(lang, key):
    """One RENTNOTIFY4 phrase (button, ack, flag, tail) in the renter's language; English when the language is unknown."""
    return _LISTING_CHANGED_MORE.get(lang, _LISTING_CHANGED_MORE["en"])[key]


def _home_no_double_can(template, home):
    """FINAL345 (coordinator 30/11), same rule as broker_viewing_text: a title that already starts with "Căn"
    ("Căn hộ 3PN ...") must not read "Căn Căn hộ ..." / "giá căn Căn hộ ..."; the template's own "Căn"/"căn" is dropped
    and the title takes its case. Only Vietnamese templates put a "căn" before {home}."""
    if isinstance(home, str) and home[:4].casefold().rstrip() == "căn" and "ăn {home}" in template:
        template = template.replace("Căn {home}", "{home_up}").replace("căn {home}", "{home_low}")
    return template


def listing_changed_text(lang, change, home, old=None, new=None, *, budget=None, bedrooms_miss=False, at=None,
                         reopened=False, similar=()):
    """The renter's notice. `budget` (VND): a price over it says so; `bedrooms_miss`: the new bedrooms no longer fit;
    `at`: a booked viewing cancelled because the home is rented; `similar`: up to 3 (title, price text) lines."""
    table = {k: _home_no_double_can(v, home) for k, v in _LISTING_CHANGED.get(lang, _LISTING_CHANGED["en"]).items()}
    more = {k: _home_no_double_can(v, home)
            for k, v in _LISTING_CHANGED_MORE.get(lang, _LISTING_CHANGED_MORE["en"]).items()}
    text = str(home)
    names = {"home": home, "home_up": text[:1].upper() + text[1:], "home_low": text[:1].lower() + text[1:]}
    if change == "price":
        template = more["price_over"] if budget is not None else table["price"]
        body = template.format(**names, old=money(old / 1_000_000, lang), new=money(new / 1_000_000, lang),
                               budget=money(budget / 1_000_000, lang) if budget is not None else "")
    elif change == "bedrooms":
        body = (more["bedrooms_miss"] if bedrooms_miss else table["bedrooms"]).format(**names, m=old, n=new)
    elif change == "rented" and at and reopened:
        body = more["cancelled_reopened"].format(**names, at=at)
    else:
        body = table["rented"].format(**names)
        if change == "rented" and at:
            body += " " + more["cancelled"].format(at=at)
    if change == "rented" and similar and not reopened:
        body += "\n\n" + more["similar"] + "\n" + "\n".join("• %s · %s" % (title, price) for title, price in similar)
    return body


_BOOKED_PRICE = {
    "vi": ("{broker} nhận cho bạn xem căn {home} ở giá {price}, thấp hơn {quoted} bạn đã xin.",
           "{broker} nhận cho bạn xem {taken}, không nhận {skipped}."),
    "en": ("{broker} will show you {home} at {price}, lower than the {quoted} you asked.",
           "{broker} will show you {taken} and not {skipped}."),
}


def booked_price_lines(lang, broker_name, payload):
    """The lines a booked message adds: a lower price taken (57) and the homes not taken (39)."""
    first, second = _BOOKED_PRICE.get(lang, _BOOKED_PRICE["en"])
    rows = [first.format(broker=broker_name, home=item["title"], price=money(item["price"] / 1_000_000, lang),
                         quoted=money(item["quoted"] / 1_000_000, lang)) for item in payload.get("lower") or ()]
    skipped = [title for title in payload.get("skipped") or () if title]
    if skipped:
        from renter import renter_notify
        taken = [title for title in renter_notify.booking_details(payload.get("request_id"), payload.get("broker_id"))[1]
                 if title] if payload.get("request_id") else []
        taken = taken or [item["title"] for item in payload.get("lower") or ()]
        if taken:
            rows.append(second.format(broker=broker_name, taken=", ".join(taken), skipped=", ".join(skipped)))
    return rows


# Lịch rảnh v3 (owner approved 25/11/2026): public renter copy for the v3 schedule screen.
_S3_SCHEDULE_KINDS = tuple((
    "s3_heading s3_sub s3_sub_many s3_loading_sub s3_sum_title s3_sum_title_one s3_sum_title_many s3_sum_title_days "
    "s3_days_one s3_days_many s3_hours_one s3_hours_many s3_day_caption s3_day_caption_one "
    "s3_day_caption_many s3_band_range s3_band_all s3_band_none s3_homes_title s3_homes_one "
    "s3_homes_many s3_agents_one s3_agents_many s3_homes_meta s3_contact_title s3_channel_phone "
    "s3_use_tg_phone s3_send_none s3_send_n s3_send_one s3_send_many s3_picked_title s3_picked_hint "
    "s3_done s3_sheet_title s3_sheet_hint "
    "s3_leg_open s3_leg_mark s3_noslots_title s3_noslots_body s3_nohome_title s3_nohome_body "
    "s3_error_title s3_error_body s3_session_title s3_session_body"
).split())
SCHEDULE_KINDS = SCHEDULE_KINDS + _S3_SCHEDULE_KINDS
KINDS = KINDS + _S3_SCHEDULE_KINDS
_S3_SCHEDULE_TRANSLATIONS = {
    "en": {
        "s3_heading": "When are you free?", "s3_sub": "Pick every hour you're free. An agent will confirm one.",
        "s3_sub_many": "Pick every hour you're free. Each agent will confirm one.",
        "s3_loading_sub": "Loading viewing hours…", "s3_sum_title": "free hours picked",
        "s3_sum_title_one": "free hour picked", "s3_sum_title_many": "free hours picked",
        "s3_sum_title_days": "free hours picked · {days}", "s3_days_one": "{n} day", "s3_days_many": "{n} days",
        "s3_hours_one": "{n} hour", "s3_hours_many": "{n} hours",
        "s3_day_caption": "Viewing day · {n} days with hours",
        "s3_day_caption_one": "Viewing day · {n} day with hours",
        "s3_day_caption_many": "Viewing day · {n} days with hours", "s3_band_range": "{from}–{to}",
        "s3_band_all": "Whole session", "s3_band_none": "No hours", "s3_homes_title": "Homes to view",
        "s3_homes_one": "{n} home", "s3_homes_many": "{n} homes",
        "s3_agents_one": "{n} agent", "s3_agents_many": "{n} agents",
        "s3_homes_meta": "{homes} · {brokers}", "s3_contact_title": "Agents contact you via",
        "s3_channel_phone": "Phone", "s3_use_tg_phone": "Use Telegram number",
        "s3_send_none": "Pick at least 1 hour to send", "s3_send_n": "Send {n} free hours",
        "s3_send_one": "Send {n} free hour", "s3_send_many": "Send {n} free hours",
        "s3_picked_title": "Hours picked", "s3_picked_hint": "{hours} · {days}. Tap an hour to unpick it.",
        "s3_done": "Done", "s3_sheet_title": "Choose a viewing day",
        "s3_sheet_hint": "Only days with open hours can be picked.", "s3_leg_open": "Has open hours",
        "s3_leg_mark": "Has picked hours", "s3_noslots_title": "No hours left to pick",
        "s3_noslots_body": "Over the next 7 days, the viewing hours of the {homes} you picked have passed, are already booked, or are less than 4 hours away. You can pick more homes.",
        "s3_nohome_title": "No home to book yet",
        "s3_nohome_body": "Tap Shortlist on the homes you want in the comparison, then come back here to pick your free hours.",
        "s3_error_title": "Couldn't load viewing hours", "s3_error_body": "The connection is unstable. Check it and try again.",
        "s3_session_title": "Session expired", "s3_session_body": "Close the app and open it again from the TrueNest bot to keep booking.",
    },
    "vi": {
        "s3_heading": "Bạn rảnh lúc nào?", "s3_sub": "Chọn mọi giờ bạn rảnh. Môi giới sẽ chốt một giờ.",
        "s3_sub_many": "Chọn mọi giờ bạn rảnh. Mỗi môi giới sẽ chốt một giờ.",
        "s3_loading_sub": "Đang tải giờ xem của các căn…", "s3_sum_title": "giờ rảnh đã chọn",
        "s3_sum_title_one": "giờ rảnh đã chọn", "s3_sum_title_many": "giờ rảnh đã chọn",
        "s3_sum_title_days": "giờ rảnh đã chọn · {days}", "s3_days_one": "{n} ngày", "s3_days_many": "{n} ngày",
        "s3_hours_one": "{n} giờ", "s3_hours_many": "{n} giờ", "s3_day_caption": "Ngày xem · còn {n} ngày có giờ",
        "s3_day_caption_one": "Ngày xem · còn {n} ngày có giờ", "s3_day_caption_many": "Ngày xem · còn {n} ngày có giờ",
        "s3_band_range": "{from}–{to}h", "s3_band_all": "Cả buổi", "s3_band_none": "Hết giờ",
        "s3_homes_title": "Căn sẽ xem", "s3_homes_one": "{n} căn", "s3_homes_many": "{n} căn",
        "s3_agents_one": "{n} môi giới", "s3_agents_many": "{n} môi giới", "s3_homes_meta": "{homes} · {brokers}",
        "s3_contact_title": "Môi giới liên hệ bạn qua", "s3_channel_phone": "Điện thoại",
        "s3_use_tg_phone": "Dùng số Telegram", "s3_send_none": "Chọn ít nhất 1 giờ để gửi",
        "s3_send_n": "Gửi {n} giờ rảnh", "s3_send_one": "Gửi {n} giờ rảnh",
        "s3_send_many": "Gửi {n} giờ rảnh", "s3_picked_title": "Giờ đã chọn",
        "s3_picked_hint": "{hours} · {days}. Chạm một giờ để bỏ chọn.", "s3_done": "Xong",
        "s3_sheet_title": "Chọn ngày xem", "s3_sheet_hint": "Chỉ mở những ngày còn giờ xem được.",
        "s3_leg_open": "Còn giờ xem", "s3_leg_mark": "Có giờ đã chọn",
        "s3_noslots_title": "Không còn giờ nào chọn được",
        "s3_noslots_body": "Trong 7 ngày tới, giờ xem của {homes} bạn chọn đã qua, đã có người đặt, hoặc cách bây giờ chưa đủ 4 tiếng. Bạn có thể chọn thêm căn khác.",
        "s3_nohome_title": "Chưa có căn nào để đặt lịch",
        "s3_nohome_body": "Bấm Lưu ở các căn bạn thích trong màn so sánh, rồi quay lại đây chọn giờ rảnh.",
        "s3_error_title": "Không tải được lịch xem", "s3_error_body": "Mạng đang chập chờn. Kiểm tra kết nối rồi thử lại.",
        "s3_session_title": "Phiên đã hết hạn", "s3_session_body": "Bạn đóng ứng dụng rồi mở lại từ bot TrueNest để tiếp tục đặt lịch xem.",
    },
    "ru": {
        "s3_heading": "Когда вы свободны?", "s3_sub": "Выберите все свободные часы. Агент подтвердит один из них.",
        "s3_sub_many": "Выберите все свободные часы. Каждый агент подтвердит один из них.",
        "s3_loading_sub": "Загружаем часы для просмотра…", "s3_sum_title": "выбрано свободных часов",
        "s3_sum_title_one": "выбран свободный час", "s3_sum_title_many": "выбрано свободных часов",
        "s3_sum_title_days": "выбрано свободных часов · {days}", "s3_days_one": "{n} день", "s3_days_many": "{n} дней",
        "s3_hours_one": "{n} час", "s3_hours_many": "{n} часов", "s3_day_caption": "День просмотра · доступно дней: {n}",
        "s3_day_caption_one": "День просмотра · доступно дней: {n}", "s3_day_caption_many": "День просмотра · доступно дней: {n}",
        "s3_band_range": "{from}–{to}", "s3_band_all": "Весь период", "s3_band_none": "Нет часов",
        "s3_homes_title": "Жильё для просмотра", "s3_homes_one": "{n} объект", "s3_homes_many": "{n} объектов",
        "s3_agents_one": "{n} агент", "s3_agents_many": "{n} агентов", "s3_homes_meta": "{homes} · {brokers}",
        "s3_contact_title": "Агенты свяжутся с вами через", "s3_channel_phone": "Телефон",
        "s3_use_tg_phone": "Использовать номер Telegram", "s3_send_none": "Выберите хотя бы 1 час",
        "s3_send_n": "Отправить свободные часы: {n}", "s3_send_one": "Отправить {n} свободный час",
        "s3_send_many": "Отправить свободные часы: {n}", "s3_picked_title": "Выбранные часы",
        "s3_picked_hint": "{hours} · {days}. Нажмите на час, чтобы отменить выбор.", "s3_done": "Готово",
        "s3_sheet_title": "Выберите день просмотра", "s3_sheet_hint": "Можно выбрать только дни со свободными часами.",
        "s3_leg_open": "Есть свободные часы", "s3_leg_mark": "Есть выбранные часы",
        "s3_noslots_title": "Свободных часов не осталось",
        "s3_noslots_body": "В ближайшие 7 дней часы просмотра выбранных вами объектов ({homes}) уже прошли, забронированы или до них осталось меньше 4 часов. Вы можете выбрать другое жильё.",
        "s3_nohome_title": "Пока нечего бронировать",
        "s3_nohome_body": "Нажмите «В шорт-лист» для понравившегося жилья в сравнении и вернитесь сюда, чтобы выбрать свободные часы.",
        "s3_error_title": "Не удалось загрузить часы просмотра", "s3_error_body": "Соединение нестабильно. Проверьте его и попробуйте снова.",
        "s3_session_title": "Сеанс истёк", "s3_session_body": "Закройте приложение и снова откройте его из бота TrueNest, чтобы продолжить.",
    },
    "zh": {
        "s3_heading": "您什么时候有空？", "s3_sub": "请选择所有空闲时段，经纪人会确认其中一个。",
        "s3_sub_many": "请选择所有空闲时段，每位经纪人会各确认其中一个。",
        "s3_loading_sub": "正在加载看房时段…", "s3_sum_title": "已选空闲时段",
        "s3_sum_title_one": "已选空闲时段", "s3_sum_title_many": "已选空闲时段",
        "s3_sum_title_days": "已选空闲时段 · {days}", "s3_days_one": "{n}天", "s3_days_many": "{n}天",
        "s3_hours_one": "{n}小时", "s3_hours_many": "{n}小时", "s3_day_caption": "看房日期 · {n}天有可选时段",
        "s3_day_caption_one": "看房日期 · {n}天有可选时段", "s3_day_caption_many": "看房日期 · {n}天有可选时段",
        "s3_band_range": "{from}–{to}点", "s3_band_all": "整个时段", "s3_band_none": "没有时段",
        "s3_homes_title": "要看的房源", "s3_homes_one": "{n}套房源", "s3_homes_many": "{n}套房源",
        "s3_agents_one": "{n}位经纪人", "s3_agents_many": "{n}位经纪人", "s3_homes_meta": "{homes} · {brokers}",
        "s3_contact_title": "经纪人通过以下方式联系您", "s3_channel_phone": "电话",
        "s3_use_tg_phone": "使用 Telegram 号码", "s3_send_none": "请至少选择1个时段",
        "s3_send_n": "发送{n}个空闲时段", "s3_send_one": "发送{n}个空闲时段",
        "s3_send_many": "发送{n}个空闲时段", "s3_picked_title": "已选时段",
        "s3_picked_hint": "{hours} · {days}。点击时段即可取消选择。", "s3_done": "完成",
        "s3_sheet_title": "选择看房日期", "s3_sheet_hint": "只能选择还有空闲时段的日期。",
        "s3_leg_open": "有空闲时段", "s3_leg_mark": "有已选时段", "s3_noslots_title": "没有可选时段了",
        "s3_noslots_body": "未来7天内，您所选{homes}的看房时段已过、已被预订，或距现在不足4小时。您可以选择更多房源。",
        "s3_nohome_title": "还没有可预约的房源",
        "s3_nohome_body": "请在比较页面对喜欢的房源点击“加入候选”，然后返回这里选择您的空闲时段。",
        "s3_error_title": "无法加载看房时段", "s3_error_body": "网络连接不稳定，请检查后重试。",
        "s3_session_title": "会话已过期", "s3_session_body": "请关闭应用并从 TrueNest 机器人重新打开，以继续预约看房。",
    },
    "ko": {
        "s3_heading": "언제 시간이 되시나요?", "s3_sub": "가능한 시간을 모두 선택하세요. 중개인이 한 시간을 확정합니다.",
        "s3_sub_many": "가능한 시간을 모두 선택하세요. 각 중개인이 한 시간을 확정합니다.",
        "s3_loading_sub": "방문 가능 시간을 불러오는 중…", "s3_sum_title": "선택한 가능 시간",
        "s3_sum_title_one": "선택한 가능 시간", "s3_sum_title_many": "선택한 가능 시간",
        "s3_sum_title_days": "선택한 가능 시간 · {days}", "s3_days_one": "{n}일", "s3_days_many": "{n}일",
        "s3_hours_one": "{n}시간", "s3_hours_many": "{n}시간", "s3_day_caption": "방문일 · 가능한 날짜 {n}일",
        "s3_day_caption_one": "방문일 · 가능한 날짜 {n}일", "s3_day_caption_many": "방문일 · 가능한 날짜 {n}일",
        "s3_band_range": "{from}–{to}시", "s3_band_all": "시간대 전체", "s3_band_none": "가능 시간 없음",
        "s3_homes_title": "방문할 집", "s3_homes_one": "집 {n}채", "s3_homes_many": "집 {n}채",
        "s3_agents_one": "중개인 {n}명", "s3_agents_many": "중개인 {n}명", "s3_homes_meta": "{homes} · {brokers}",
        "s3_contact_title": "중개인 연락 방법", "s3_channel_phone": "전화",
        "s3_use_tg_phone": "Telegram 번호 사용", "s3_send_none": "보낼 시간을 1개 이상 선택하세요",
        "s3_send_n": "가능 시간 {n}개 보내기", "s3_send_one": "가능 시간 {n}개 보내기",
        "s3_send_many": "가능 시간 {n}개 보내기", "s3_picked_title": "선택한 시간",
        "s3_picked_hint": "{hours} · {days}. 시간을 누르면 선택이 해제됩니다.", "s3_done": "완료",
        "s3_sheet_title": "방문 날짜 선택", "s3_sheet_hint": "방문 가능한 시간이 있는 날짜만 선택할 수 있습니다.",
        "s3_leg_open": "가능 시간 있음", "s3_leg_mark": "선택한 시간 있음", "s3_noslots_title": "선택할 시간이 없습니다",
        "s3_noslots_body": "앞으로 7일 동안 선택한 {homes}의 방문 시간이 이미 지났거나 예약되었거나 지금부터 4시간 이내입니다. 다른 집을 더 선택할 수 있습니다.",
        "s3_nohome_title": "아직 예약할 집이 없습니다",
        "s3_nohome_body": "비교 화면에서 마음에 드는 집의 ‘후보에 추가’를 누른 뒤 돌아와 가능한 시간을 골라 주세요.",
        "s3_error_title": "방문 시간을 불러오지 못했습니다", "s3_error_body": "연결이 불안정합니다. 네트워크를 확인하고 다시 시도하세요.",
        "s3_session_title": "세션이 만료되었습니다", "s3_session_body": "앱을 닫고 TrueNest 봇에서 다시 열어 예약을 계속하세요.",
    },
}
for _lang, _translations in _S3_SCHEDULE_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)


# UX bot khach dot 1 (24/11/2026): the renter bot locks its buttons like the broker bot (✓ / ↩), back + cancel on the
# writing step, change channel, skip the note question, and the sentence /start adds when it drops an unfinished draft.
_add_texts({
    "en": {"lock_sent": "✓ Sent {time}", "lock_again": "↩ Choose again", "lock_toast_chosen": "Already chosen",
           "lock_toast_sent": "Already sent", "lock_too_late": "More than 10 minutes have passed, you can no longer choose again.",
           "lock_more_opened": "5 more slots opened", "btn_back": "↩ Back", "btn_skip": "Skip",
           "btn_change_channel": "Change channel",
           "draft_dropped": "Your unfinished draft was dropped because you already have an open request."},
    "vi": {"lock_sent": "✓ Đã gửi {time}", "lock_again": "↩ Chọn lại", "lock_toast_chosen": "Đã chọn rồi",
           "lock_toast_sent": "Đã gửi rồi", "lock_too_late": "Đã quá 10 phút, [[you]] không thể chọn lại.",
           "lock_more_opened": "Đã mở thêm 5 chỗ", "btn_back": "↩ Quay lại", "btn_skip": "Bỏ qua",
           "btn_change_channel": "Đổi kênh",
           "draft_dropped": "Bản nháp dở của [[you]] đã được bỏ vì [[you]] đang có một nhu cầu mở."},
    "ru": {"lock_sent": "✓ Отправлено {time}", "lock_again": "↩ Выбрать снова", "lock_toast_chosen": "Уже выбрано",
           "lock_toast_sent": "Уже отправлено", "lock_too_late": "Прошло больше 10 минут, выбрать снова нельзя.",
           "lock_more_opened": "Открыто ещё 5 мест", "btn_back": "↩ Назад", "btn_skip": "Пропустить",
           "btn_change_channel": "Сменить канал",
           "draft_dropped": "Незаконченный черновик удалён: у вас уже есть открытый запрос."},
    "zh": {"lock_sent": "✓ 已发送 {time}", "lock_again": "↩ 重新选择", "lock_toast_chosen": "已经选择过了",
           "lock_toast_sent": "已经发送过了", "lock_too_late": "已超过 10 分钟，无法重新选择。",
           "lock_more_opened": "已增加 5 个名额", "btn_back": "↩ 返回", "btn_skip": "跳过",
           "btn_change_channel": "更换渠道",
           "draft_dropped": "您未完成的草稿已被放弃，因为您已有一个进行中的需求。"},
    "ko": {"lock_sent": "✓ 전송 {time}", "lock_again": "↩ 다시 선택", "lock_toast_chosen": "이미 선택했습니다",
           "lock_toast_sent": "이미 전송했습니다", "lock_too_late": "10분이 지나 다시 선택할 수 없습니다.",
           "lock_more_opened": "5자리 추가됨", "btn_back": "↩ 뒤로", "btn_skip": "건너뛰기",
           "btn_change_channel": "채널 변경",
           "draft_dropped": "이미 진행 중인 요청이 있어 작성 중이던 초안을 삭제했습니다."},
})


# RENTERCLOSE (Khanh 29/11/2026): the renter closes his own request from the bot (reason asked after the close, one tap)
# and from the mini app (edit page). English is the source copy, vi follows [[You]].
CLOSE_BOT_KINDS = ("close_why_ask", "btn_close_found", "btn_close_gone", "close_why_thanks")
CLOSE_EDIT_KINDS = ("edit_closing", "edit_btn_close", "edit_close_confirm", "edit_close_failed", "edit_closed_title", "edit_closed_body")
_add_texts({
    "en": {"close_why_ask": "Why did you close it? One tap is enough.", "btn_close_found": "I found a home",
           "btn_close_gone": "Not needed", "close_why_thanks": "Thank you, noted.",
           "edit_closing": "Closing...", "edit_btn_close": "Close request",
           "edit_close_confirm": "Close this rental request? No more homes will be sent and any viewing you booked will be cancelled.",
           "edit_close_failed": "Could not close the request. Please try again.",
           "edit_closed_title": "Request closed",
           "edit_closed_body": "Your rental request is closed. Send a new request in the bot any time."},
    "vi": {"close_why_ask": "[[You]] đóng vì lý do gì? Chạm một nút là đủ.", "btn_close_found": "Đã tìm được căn",
           "btn_close_gone": "Không cần nữa", "close_why_thanks": "Cảm ơn [[you]], đã ghi nhận.",
           "edit_closing": "Đang đóng...", "edit_btn_close": "Đóng nhu cầu",
           "edit_close_confirm": "Đóng nhu cầu thuê này? Sẽ không gửi thêm căn nào và lịch xem [[you]] đã đặt sẽ bị hủy.",
           "edit_close_failed": "Chưa đóng được nhu cầu. [[You]] thử lại nhé.",
           "edit_closed_title": "Đã đóng nhu cầu",
           "edit_closed_body": "Nhu cầu thuê của [[you]] đã đóng. [[You]] có thể gửi nhu cầu mới trong bot bất cứ lúc nào."},
    "ru": {"close_why_ask": "Почему вы закрыли запрос? Достаточно одного нажатия.", "btn_close_found": "Я нашёл жильё",
           "btn_close_gone": "Больше не нужно", "close_why_thanks": "Спасибо, записано.",
           "edit_closing": "Закрываем...", "edit_btn_close": "Закрыть запрос",
           "edit_close_confirm": "Закрыть этот запрос? Новые варианты больше не придут, а назначенные просмотры будут отменены.",
           "edit_close_failed": "Не удалось закрыть запрос. Попробуйте ещё раз.",
           "edit_closed_title": "Запрос закрыт",
           "edit_closed_body": "Ваш запрос закрыт. Новый запрос можно отправить в боте в любой момент."},
    "zh": {"close_why_ask": "您为什么关闭需求？点一下即可。", "btn_close_found": "已经找到房子",
           "btn_close_gone": "不再需要", "close_why_thanks": "谢谢，已记录。",
           "edit_closing": "正在关闭...", "edit_btn_close": "关闭需求",
           "edit_close_confirm": "关闭这个租房需求？将不再推送房源，已预约的看房也会取消。",
           "edit_close_failed": "无法关闭需求，请重试。",
           "edit_closed_title": "需求已关闭",
           "edit_closed_body": "您的租房需求已关闭。随时可以在机器人里发送新的需求。"},
    "ko": {"close_why_ask": "요청을 닫은 이유는 무엇인가요? 한 번만 누르면 됩니다.", "btn_close_found": "집을 구했어요",
           "btn_close_gone": "더 이상 필요 없어요", "close_why_thanks": "감사합니다. 기록했습니다.",
           "edit_closing": "닫는 중...", "edit_btn_close": "요청 닫기",
           "edit_close_confirm": "이 임대 요청을 닫을까요? 더 이상 매물이 전송되지 않고 예약한 방문도 취소됩니다.",
           "edit_close_failed": "요청을 닫지 못했습니다. 다시 시도해 주세요.",
           "edit_closed_title": "요청이 닫혔습니다",
           "edit_closed_body": "임대 요청이 닫혔습니다. 언제든 봇에서 새 요청을 보낼 수 있습니다."},
})
EDIT_KINDS = EDIT_KINDS + CLOSE_EDIT_KINDS
# GUESTMODE 29/11: the one answer a guest-mode query gets (client-visible; vi + en, other languages read en).
GUEST_TEXTS = {
    "vi": {
        "intro": "Em tìm được {n} căn phù hợp với nhu cầu của anh/chị:",
        "none": "Hiện em chưa tìm được căn nào phù hợp với nhu cầu của anh/chị.",
        "unreg": "Em là trợ lý bất động sản TrueNest. Môi giới có thể đăng ký sử dụng tại {bot}.",
        "empty": "Anh/chị cho em biết khu vực muốn thuê, số phòng ngủ và ngân sách dự kiến nhé.",
    },
    "en": {
        "intro": "Here are {n} matching places:",
        "none": "I could not find a place matching your request right now.",
        "unreg": "I am the TrueNest real estate assistant. Brokers can sign up to use me at {bot}.",
        "empty": "Please tell me the area, number of bedrooms and budget.",
    },
}


# FLOWFIX-A (Khanh 29/11/2026): a viewing invitation that ends without the broker answering it.
# Broker side (Vietnamese only, "anh/chị" follows the broker's saved address); renter side in five languages.
BROKER_INVITE_ENDED_TEXT = {
    "closed": "Khách {name} đã đóng nhu cầu thuê. Anh/chị không cần phản hồi yêu cầu xem nhà này nữa.",
    "expired_request": "Nhu cầu thuê của khách {name} đã hết hạn. Anh/chị không cần phản hồi yêu cầu xem nhà này nữa.",
    "withdrawn": "Khách {name} không còn chọn anh/chị để xem nhà. Anh/chị không cần phản hồi yêu cầu này nữa.",
    "timeout": "Yêu cầu xem nhà của khách {name} đã hết hạn do chưa được phản hồi trong 48 giờ. Khách đã được thông báo để chọn môi giới khác.",
}
# The answer a stale Confirm / Decline gets from the server (shown in place of a bare 409).
BROKER_GONE_TEXT = {
    "request_closed": "Khách đã đóng yêu cầu.",
    "request_expired": "Yêu cầu của khách đã hết hạn.",
    "invite_expired": "Lời mời xem nhà đã hết hạn.",
    "renter_changed_mind": "Khách đã bỏ chọn môi giới cho yêu cầu xem nhà này.",
}


def broker_invite_ended_text(why, broker_id, name="—"):
    from db.brokers import with_pronoun
    return with_pronoun(BROKER_INVITE_ENDED_TEXT[why].format(name=name or "—"), broker_id)


_add_texts({
    "en": {"notice_invite_expired": "Your viewing request has expired because the agent did not reply within 48 hours. You can pick another agent or home."},
    "vi": {"notice_invite_expired": "Yêu cầu xem nhà của [[you]] đã hết hạn vì môi giới chưa phản hồi trong 48 giờ. [[You]] có thể chọn môi giới hoặc căn khác."},
    "ru": {"notice_invite_expired": "Ваш запрос на просмотр истёк, потому что риелтор не ответил в течение 48 часов. Вы можете выбрать другого риелтора или другую квартиру."},
    "zh": {"notice_invite_expired": "您的看房请求已过期，因为经纪人在 48 小时内未回复。您可以选择其他经纪人或房源。"},
    "ko": {"notice_invite_expired": "중개인이 48시간 안에 답하지 않아 방문 요청이 만료되었습니다. 다른 중개인이나 매물을 선택할 수 있습니다."},
})


# RENTERMSG2 (Khanh approved 02/12/2026): the "request saved" message says what happens next and that Edit opens the
# mini app; the "new offers" notice greets, counts homes AND agents and says what to do. English is the source copy.
_add_texts({
    "en": {"saved_next": "Ember will send this request to agents who have matching homes. As soon as there is an offer, we'll message you.",
           "saved_edit_hint": "You can view and edit your request anytime in the mini app: tap <b>View / edit request</b> below.",
           "btn_view_edit_request": "View / edit request", "need_max": "up to {price}", "need_move_in": "move in {date}",
           "notice_offers_head": "Hi 👋 <b>{homes}</b> match your request{need}, sent by <b>{agents}</b>.",
           "notice_offers_next": "Tap <b>Compare offers</b> to see each home's photos, price and location. Like one? Save it, then pick the times you're free to book a viewing."},
    "vi": {"saved_next": "Ember sẽ gửi nhu cầu này tới các môi giới có căn khớp. Có đề xuất là mình nhắn [[you]] ngay.",
           "saved_edit_hint": "[[You]] có thể xem và sửa nhu cầu bất cứ lúc nào trong mini app: bấm <b>Xem / sửa nhu cầu</b> bên dưới.",
           "btn_view_edit_request": "Xem / sửa nhu cầu", "need_max": "tối đa {price}", "need_move_in": "vào ở {date}",
           "notice_offers_head": "Chào [[you]] 👋 Có <b>{homes}</b> hợp nhu cầu của [[you]]{need}, do <b>{agents}</b> gửi.",
           "notice_offers_next": "Bấm <b>So sánh đề xuất</b> để xem ảnh, giá, vị trí từng căn. Ưng căn nào thì lưu lại rồi chọn giờ rảnh để đặt lịch xem."},
    "ru": {"saved_next": "Ember отправит этот запрос риелторам, у которых есть подходящие объекты. Как только появится предложение, мы сразу вам напишем.",
           "saved_edit_hint": "Смотреть и изменять запрос можно в любое время в мини-приложении: нажмите <b>Смотреть / изменить запрос</b> ниже.",
           "btn_view_edit_request": "Смотреть / изменить запрос", "need_max": "до {price}", "need_move_in": "въезд {date}",
           "notice_offers_head": "Здравствуйте 👋 Для вашего запроса{need} есть <b>{homes}</b> от <b>{agents}</b>.",
           "notice_offers_next": "Нажмите <b>Сравнить предложения</b>, чтобы посмотреть фото, цену и расположение каждого объекта. Понравился объект — сохраните его и выберите удобное время, чтобы записаться на просмотр."},
    "zh": {"saved_next": "Ember 会把这个需求发送给有匹配房源的经纪人。一有提案，我们会立即通知您。",
           "saved_edit_hint": "您可以随时在小程序中查看和修改需求：点击下方的 <b>查看 / 修改需求</b>。",
           "btn_view_edit_request": "查看 / 修改需求", "need_max": "最高 {price}", "need_move_in": "{date} 入住",
           "notice_offers_head": "您好 👋 有 <b>{homes}</b>符合您的需求{need}，由 <b>{agents}</b>发送。",
           "notice_offers_next": "点击 <b>比较提案</b> 查看每套房源的照片、价格和位置。看中哪套就先保存，再选择空闲时间预约看房。"},
    "ko": {"saved_next": "Ember가 이 요청을 조건에 맞는 매물이 있는 중개인에게 보냅니다. 제안이 오면 바로 알려 드릴게요.",
           "saved_edit_hint": "미니 앱에서 언제든지 요청을 보고 수정할 수 있습니다: 아래 <b>요청 보기 / 수정</b>을 누르세요.",
           "btn_view_edit_request": "요청 보기 / 수정", "need_max": "최대 {price}", "need_move_in": "{date} 입주",
           "notice_offers_head": "안녕하세요 👋 <b>{agents}</b>이 요청{need}에 맞는 <b>{homes}</b>를 보냈어요.",
           "notice_offers_next": "<b>제안 비교</b>를 눌러 매물별 사진, 가격, 위치를 확인하세요. 마음에 드는 매물은 저장한 뒤 가능한 시간을 골라 방문 일정을 잡으세요."},
})
for _lang, _saved in {"en": "Your rental request is saved ✅", "vi": "Đã lưu nhu cầu thuê của [[you]] ✅",
                      "ru": "Ваш запрос на аренду сохранён ✅", "zh": "您的租房需求已保存 ✅",
                      "ko": "임대 요청이 저장되었습니다 ✅"}.items():
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang]["saved"] = _renter_vi(_saved)

# Count words of the offers notice: (one, other) in English, (one, few, many) in Russian ("от" takes the genitive
# for agents), one form elsewhere.
_OFFERS_HOMES = {"en": ("{n} new home", "{n} new homes"), "vi": ("{n} căn mới",),
                 "ru": ("{n} новый объект", "{n} новых объекта", "{n} новых объектов"),
                 "zh": ("{n} 套新房源",), "ko": ("새 매물 {n}개",)}
_OFFERS_AGENTS = {"en": ("{n} agent", "{n} agents"), "vi": ("{n} môi giới",),
                  "ru": ("{n} риелтора", "{n} риелторов", "{n} риелторов"),
                  "zh": ("{n} 位经纪人",), "ko": ("중개인 {n}명",)}


_NEED_BRACKETS = {"zh": "（{}）", "ko": "({})"}     # Chinese full-width, Korean without the space


def _count_words(table, n, lang):
    forms = table.get(lang, table["en"])
    if len(forms) == 1:
        return forms[0].format(n=n)
    if lang == "ru":
        return ru_form(n, forms).format(n=n)
    return (forms[0] if int(n) == 1 else forms[1]).format(n=n)


def notice_offers_text(homes, agents, need, lang):
    """RENTERMSG2: the "new offers" notice (HTML). ``homes`` and ``agents`` come from one count
    (renter_offers._stats_of: the new homes and the distinct agents behind exactly those homes); ``need`` may be ""."""
    head = get("notice_offers_head", lang, homes=_count_words(_OFFERS_HOMES, int(homes), lang),
               agents=_count_words(_OFFERS_AGENTS, int(agents), lang), need=_NEED_BRACKETS.get(lang, " ({})").format(need)
               if need else "")
    return head + "\n" + get("notice_offers_next", lang)


# RENTERTIMESACK (Khanh approved the Vietnamese 02/12/2026): after the renter sends her free times in the mini app, Ember
# tells her how many times went to how many agents (for how many of her homes), what happens next and that
# "Edit free times" opens the times screen. One extra line only when some homes could not be sent (agent locked).
# English is the source copy, translated close to the approved Vietnamese.
_add_texts({
    "en": {"notice_times_sent_head": "Sent your <b>{slots}</b> to <b>{agents}</b> ({homes} you picked) ✅",
           "notice_times_sent_next": "The agent will pick one of these times. Once a viewing is booked, we'll message you right away.",
           "notice_times_sent_edit": "To change your times: tap <b>Edit free times</b> below.",
           "notice_times_sent_held": "<b>{homes}</b> could not be sent yet because the agent is temporarily not taking viewings.",
           "btn_edit_times": "Edit free times"},
    "vi": {"notice_times_sent_head": "Đã gửi <b>{slots}</b> của [[you]] tới <b>{agents}</b> ({homes} [[you]] chọn) ✅",
           "notice_times_sent_next": "Môi giới sẽ chọn một giờ trong số đó. Có lịch xem là mình nhắn [[you]] ngay.",
           "notice_times_sent_edit": "Muốn đổi giờ: bấm <b>Sửa giờ rảnh</b> bên dưới.",
           "notice_times_sent_held": "<b>{homes}</b> chưa gửi được vì môi giới tạm thời không nhận lịch.",
           "btn_edit_times": "Sửa giờ rảnh"},
    "ru": {"notice_times_sent_head": "Ваше свободное время (<b>{slots}</b>) отправлено <b>{agents}</b> (выбранных вами объектов: {homes}) ✅",
           "notice_times_sent_next": "Риелтор выберет один из этих слотов. Как только просмотр будет назначен, мы сразу вам напишем.",
           "notice_times_sent_edit": "Чтобы изменить время, нажмите <b>Изменить свободное время</b> ниже.",
           "notice_times_sent_held": "Пока не отправлено: <b>{homes}</b> — риелтор временно не принимает записи на просмотр.",
           "btn_edit_times": "Изменить свободное время"},
    "zh": {"notice_times_sent_head": "已将您的 <b>{slots}</b>发送给 <b>{agents}</b>（您选的 {homes}）✅",
           "notice_times_sent_next": "经纪人会从中选一个时间。一旦约好看房，我们会立即通知您。",
           "notice_times_sent_edit": "想修改时间：点击下方的 <b>修改空闲时间</b>。",
           "notice_times_sent_held": "<b>{homes}</b>暂未发送，因为经纪人暂时不接受预约。",
           "btn_edit_times": "修改空闲时间"},
    "ko": {"notice_times_sent_head": "<b>{slots}</b>을 <b>{agents}</b>에게 보냈어요 (선택한 {homes}) ✅",
           "notice_times_sent_next": "중개인이 그중 한 시간을 고릅니다. 방문 일정이 잡히면 바로 알려 드릴게요.",
           "notice_times_sent_edit": "시간을 바꾸려면 아래 <b>가능한 시간 수정</b>을 누르세요.",
           "notice_times_sent_held": "<b>{homes}</b>는 중개인이 잠시 일정을 받지 않아 아직 보내지 못했어요.",
           "btn_edit_times": "가능한 시간 수정"},
})

_TIMES_SLOTS = {"en": ("{n} free time", "{n} free times"), "vi": ("{n} giờ rảnh",),
                "ru": ("{n} слот", "{n} слота", "{n} слотов"),
                "zh": ("{n} 个空闲时间",), "ko": ("가능한 시간 {n}개",)}
_TIMES_AGENTS = {"en": ("{n} agent", "{n} agents"), "vi": ("{n} môi giới",),
                 "ru": ("{n} риелтору", "{n} риелторам", "{n} риелторам"),        # dative: "отправлено 2 риелторам"
                 "zh": ("{n} 位经纪人",), "ko": ("중개인 {n}명",)}
_TIMES_HOMES = {"en": ("{n} home", "{n} homes"), "vi": ("{n} căn",),
                "ru": ("{n}", "{n}", "{n}"), "zh": ("{n} 套房源",), "ko": ("매물 {n}개",)}
_TIMES_HELD = {"en": ("{n} home", "{n} homes"), "vi": ("{n} căn",),
               "ru": ("{n} объект", "{n} объекта", "{n} объектов"), "zh": ("{n} 套房源",), "ko": ("매물 {n}개",)}


def notice_times_sent_text(slots, agents, homes, held, lang):
    """RENTERTIMESACK: the "your free times were sent" notice (HTML). ``slots`` = times the renter just sent,
    ``agents`` / ``homes`` = agents whose invitation now carries those times and their homes, ``held`` = homes of agents
    that could not take the times (fee block / refresh cooldown / cancelled, not reopened); 0 = no extra line."""
    lines = [get("notice_times_sent_head", lang, slots=_count_words(_TIMES_SLOTS, int(slots), lang),
                 agents=_count_words(_TIMES_AGENTS, int(agents), lang),
                 homes=_count_words(_TIMES_HOMES, int(homes), lang)),
             get("notice_times_sent_next", lang)]
    if int(held or 0) > 0:
        lines.append(get("notice_times_sent_held", lang, homes=_count_words(_TIMES_HELD, int(held), lang)))
    lines.append(get("notice_times_sent_edit", lang))
    return "\n".join(lines)


# KEPTCOUNT (03/12): the count line over the kept homes ("1 home you liked", not "1 homes you liked"). The screen used to
# glue the number to the lower-cased title; the plural belongs to the language, so the server builds the whole line.
_KEPT_COUNT = {"en": ("{n} home you liked", "{n} homes you liked"), "vi": (_renter_vi("{n} căn [[you]] đã ưng"),),
               "ru": ("{n} понравившийся вариант", "{n} понравившихся варианта", "{n} понравившихся вариантов"),
               "zh": ("您喜欢的 {n} 套房源",), "ko": ("마음에 든 집 {n}곳",)}


def kept_count_text(n, lang):
    """KEPTCOUNT: "<n> home(s) you liked" in the renter's language, singular/plural right (ru: three forms)."""
    return _count_words(_KEPT_COUNT, int(n), lang if lang in _KEPT_COUNT else "en")


# RENTERINTAKE A (03/12): top of the request page as in the approved mock 05a. Append-only; English source.
_REQTOP_KINDS = ("edit_title_page edit_price_unit_m edit_searching edit_edit_head edit_budget_label edit_from edit_to").split()
KINDS = KINDS + tuple(_REQTOP_KINDS)
EDIT_KINDS = EDIT_KINDS + tuple(_REQTOP_KINDS)
_REQTOP_TRANSLATIONS = {
    "en": {"edit_title_page": "Rental request", "edit_price_unit_m": "million ₫ / month",
           "edit_searching": "Agents are searching for this request", "edit_edit_head": "Edit",
           "edit_budget_label": "Budget (₫/month)", "edit_from": "From", "edit_to": "To"},
    "vi": {"edit_title_page": "Nhu cầu thuê", "edit_price_unit_m": "triệu / tháng",
           "edit_searching": "Môi giới đang tìm theo nhu cầu này", "edit_edit_head": "Chỉnh sửa",
           "edit_budget_label": "Ngân sách (₫/tháng)", "edit_from": "Từ", "edit_to": "Đến"},
    "ru": {"edit_title_page": "Запрос на аренду", "edit_price_unit_m": "млн ₫ / мес.",
           "edit_searching": "Риелторы ищут жильё по этому запросу", "edit_edit_head": "Правка",
           "edit_budget_label": "Бюджет (₫/мес.)", "edit_from": "От", "edit_to": "До"},
    "zh": {"edit_title_page": "租房需求", "edit_price_unit_m": "₫ / 月",
           "edit_searching": "经纪人正在按此需求找房", "edit_edit_head": "修改",
           "edit_budget_label": "预算（₫/月）", "edit_from": "从", "edit_to": "到"},
    "ko": {"edit_title_page": "임대 요청", "edit_price_unit_m": "₫ / 월",
           "edit_searching": "중개인이 이 요청에 맞는 집을 찾고 있어요", "edit_edit_head": "수정",
           "edit_budget_label": "예산 (₫/월)", "edit_from": "부터", "edit_to": "까지"},
}
for _lang, _translations in _REQTOP_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    {"en": _EN, "vi": _VI, "ru": _RU, "zh": _ZH, "ko": _KO}[_lang].update(_translations)


# BROKERKHO-SHORTLIST (04/12/2026): /start m_<code> from «Mở trong Telegram» on a broker's page /m/<name>.
# Wording = the session's recommended drafts (Khanh pre-approved every pending question until 05/12 morning).
_add_texts({
    "en": {"mhand_gone": "This link has expired or the homes are no longer available. You can describe what you are looking for instead.",
           "mhand_has_request": "You saved {n} home(s) from {broker}'s page:\n{homes}\n\nAdd them to the request you have open?",
           "mhand_btn_attach": "Add to my open request",
           "mhand_attached": "Added {n} home(s) to your list.",
           "mhand_intro": "You saved {n} home(s) from {broker}'s page:\n{homes}\n\nWe filled in a request from the first home. Check it and tap {send}; the saved homes then go into your list."},
    "vi": {"mhand_gone": "Link này đã hết hạn hoặc căn không còn. [[You]] có thể mô tả căn [[you]] đang tìm.",
           "mhand_has_request": "[[You]] đã lưu {n} căn từ trang của {broker}:\n{homes}\n\nGắn các căn này vào nhu cầu [[you]] đang mở?",
           "mhand_btn_attach": "Gắn vào nhu cầu đang tìm",
           "mhand_attached": "Đã thêm {n} căn vào danh sách của [[you]].",
           "mhand_intro": "[[You]] đã lưu {n} căn từ trang của {broker}:\n{homes}\n\nChúng tôi đã điền sẵn nhu cầu từ căn đầu tiên. [[You]] kiểm tra rồi bấm {send}; các căn đã lưu sẽ vào danh sách của [[you]]."},
    "ru": {"mhand_gone": "Срок действия ссылки истёк или жильё больше недоступно. Опишите, что вы ищете.",
           "mhand_has_request": "Вы сохранили {n} вариант(а) со страницы {broker}:\n{homes}\n\nДобавить их к вашему открытому запросу?",
           "mhand_btn_attach": "Добавить к открытому запросу",
           "mhand_attached": "Добавлено в ваш список: {n}.",
           "mhand_intro": "Вы сохранили {n} вариант(а) со страницы {broker}:\n{homes}\n\nМы заполнили запрос по первому варианту. Проверьте и нажмите {send}; сохранённые варианты попадут в ваш список."},
    "zh": {"mhand_gone": "此链接已过期或房源已下架。您可以描述想找的房子。",
           "mhand_has_request": "您从 {broker} 的页面保存了 {n} 套房源：\n{homes}\n\n要加入您当前的需求吗？",
           "mhand_btn_attach": "加入当前需求",
           "mhand_attached": "已将 {n} 套房源加入您的列表。",
           "mhand_intro": "您从 {broker} 的页面保存了 {n} 套房源：\n{homes}\n\n我们已根据第一套房源填好需求。请检查后点击 {send}，保存的房源会加入您的列表。"},
    "ko": {"mhand_gone": "링크가 만료되었거나 매물이 더 이상 없습니다. 찾고 계신 조건을 설명해 주세요.",
           "mhand_has_request": "{broker}님의 페이지에서 매물 {n}개를 저장했습니다:\n{homes}\n\n진행 중인 요청에 추가할까요?",
           "mhand_btn_attach": "진행 중인 요청에 추가",
           "mhand_attached": "매물 {n}개를 목록에 추가했습니다.",
           "mhand_intro": "{broker}님의 페이지에서 매물 {n}개를 저장했습니다:\n{homes}\n\n첫 번째 매물로 요청을 채웠습니다. 확인 후 {send}을(를) 누르면 저장한 매물이 목록에 들어갑니다."},
})


# RENTERGATE (Khanh 05/12): the one line a renter reads when the renter side is not open to them yet (renter bot reply,
# button alert, mini app 403). RENTWAIT 13/12: Khanh replaced the 05/12 line (popup 13/12, word for word); it now says
# we will message the renter when we open (db/rentwait.py keeps who was turned away).
# Vietnamese and English only (Khanh 05/12); ru / zh / ko read the English line.
_RENTERGATE = {
    "vi": ("TrueNest chưa nhận khách thuê tự đăng ký. Khi bắt đầu nhận khách, mình sẽ nhắn báo bạn ngay tại đây. "
           "Nếu môi giới đã gửi bạn link căn cho thuê từ TrueNest, bạn xem trực tiếp trên link đó và làm việc trực tiếp "
           "với môi giới nhé."),
    "en": ("TrueNest isn't taking renter sign-ups yet. We'll message you here as soon as we open. If an agent sent you a "
           "TrueNest rental link, view the homes on that link and work with the agent directly."),
}

# RENTWAIT 13/12 (Khanh duyệt nguyên văn, popup 13/12): the one message a turned-away renter gets when the admin opens
# the renter bot to everyone (mode 3) and confirms. No button; the reply goes into the normal request intake.
_RENTWAIT_OPEN = {
    "vi": "TrueNest đã bắt đầu nhận khách thuê. Bạn muốn tìm chỗ như thế nào, nói mình biết mình tìm cho bạn nhé.",
    "en": "TrueNest is now open to renters. Tell us what kind of place you're looking for and we'll find it for you.",
}


def rentwait_open_text(lang):
    return _RENTWAIT_OPEN.get(lang, _RENTWAIT_OPEN["en"])


# Ops bot, once per process: mode 2 chosen but the renter test group id is missing / not a negative number. CHO DUYET.
RENTERGATE_OPS_NO_GROUP = ("Cổng khách thuê đang ở chế độ 2 nhưng mã nhóm khách thử nghiệm trống hoặc sai, nên mọi khách "
                           "không qua link môi giới đều bị chặn. Vào Quản trị › Khách thuê để đặt mã nhóm (số âm) "
                           "hoặc đổi chế độ.")


def rentergate_text(lang):
    return _RENTERGATE.get(lang, _RENTERGATE["en"])


# RENTERCOPY 07/12 (Khanh duyệt cả bảng 07/12/2026, review-06-12/review-renter-copy-2026-12-07.md): the renter bot's
# Vietnamese and English lines, word for word from the «Đề xuất» columns. ru / zh / ko keep their old lines until a
# reviewed translation exists (new keys read the English line there; the bot only uses the new layouts in vi / en).
# Numbers (edits, days, hours) are slots filled from the live settings / constants by get(), never written in the copy.
COPY0707_LANGS = ("vi", "en")
_COPY0707 = {
    "vi": {
        "greeting": "Xin chào, mình là Ember của TrueNest 👋 Mình giúp [[you]] tìm nhà thuê ở Đà Nẵng, miễn phí: "
                    "[[you]] nói nhu cầu, mình gửi tới các môi giới có căn khớp, rồi [[you]] chọn căn và giờ xem. "
                    "Số điện thoại của [[you]] chỉ được chia sẻ sau khi môi giới xác nhận giờ xem.\n\n"
                    "[[You]] muốn nói nhu cầu theo cách nào?",
        "choose_lang": "[[You]] dùng ngôn ngữ nào? / Which language do you prefer?",
        "btn_mode_text": "Viết yêu cầu", "btn_mode_ask": "Mình hỏi, [[you]] chọn",
        "ask_text": "[[You]] viết nhu cầu thuê trong một tin, bằng tiếng Việt, English, Русский, 中文 hay 한국어 đều được. "
                    "Càng chi tiết, căn gửi tới càng sát; thiếu gì mình sẽ hỏi thêm. Ví dụ: \"Căn hộ 2PN ở Sơn Trà, "
                    "tối đa 15 triệu, đủ nội thất, vào ở đầu tháng 1, thuê 12 tháng, có nuôi chó nhỏ, gần biển, yên tĩnh.\"",
        "understood_prefix": "Mình đã hiểu: {fields}.",
        "ask_budget_missing": "Còn thiếu ngân sách: [[you]] thuê tối đa bao nhiêu mỗi tháng? Bấm số gần nhất hoặc gõ số "
                              "(ví dụ 12 triệu).",
        "ask_bedrooms": "[[You]] cần mấy phòng ngủ? Chọn một hoặc nhiều, rồi bấm Xong.",
        "ask_area": "Mình đang tìm nhà ở Đà Nẵng. [[You]] muốn ở khu vực nào? Chọn một hoặc nhiều khu vực rồi bấm Xong.",
        "ask_move_in": "[[You]] muốn vào ở khi nào? (để mình ưu tiên căn trống đúng lúc)",
        "summary_v2": "Mình đã hiểu nhu cầu của [[you]] như sau:\n🏠 {need}\nĐúng chưa? Bấm <b>{send}</b> để mình gửi tới "
                      "các môi giới có căn khớp.",
        "summary_beds": "{beds} phòng ngủ", "summary_max_month": "tối đa {price}/tháng",
        "edit_note_miniapp": "Gửi rồi [[you]] vẫn sửa được (tối đa {edits_max} lần) trong mini app, cho tới khi [[you]] "
                             "gửi giờ rảnh cho môi giới.",
        "btn_post": "Gửi nhu cầu", "btn_edit": "Viết lại", "btn_cancel": "Hủy",
        "saved_next": "Mình đã gửi nhu cầu này tới các môi giới có căn khớp. Có đề xuất là mình nhắn [[you]] tại đây; "
                      "nếu sau {no_offer_wait} chưa có, mình sẽ báo lại và gợi ý các căn đang có sẵn. Nhu cầu này có "
                      "hiệu lực {request_days} ngày, tới {until}.",
        "saved": "Đã gửi nhu cầu thuê của [[you]] ✅",
        "saved_edit_hint": "[[You]] có thể xem và sửa nhu cầu trong mini app (tối đa {edits_max} lần, trước khi [[you]] "
                           "gửi giờ rảnh): bấm <b>Xem / sửa nhu cầu</b> bên dưới.",
        "request_code": "Mã nhu cầu (đọc cho hỗ trợ khi cần): <code>{code}</code>",
        "khostart_intro": "[[You]] đang xem: {home}. Mình đã điền sẵn nhu cầu từ căn này. [[You]] kiểm tra rồi bấm {send}, "
                          "hoặc sửa lại.",
        "mhand_intro": "[[You]] đã lưu {n} căn từ trang của {broker}:\n{homes}\n\nMình đã điền sẵn nhu cầu từ căn đầu "
                       "tiên. [[You]] kiểm tra rồi bấm {send}; các căn đã lưu sẽ vào danh sách của [[you]].",
        "kho_a1_sent": "Đã gửi cho {n} môi giới. Môi giới chốt giờ xong là mình nhắn [[you]] ngay.",
        "kho_a1_no_broker": "Mình đã lưu yêu cầu, nhưng hiện chưa môi giới nào của căn này nhận lịch xem. Mình sẽ tìm căn "
                            "khác cho [[you]] và nhắn khi có.",
        "notice_proposals": "Chào [[you]] 👋 Có {n} căn mới hợp nhu cầu của [[you]]. Bấm <b>So sánh đề xuất</b> để xem.",
        "notice_booked_head": "Môi giới {broker} đã xác nhận lịch xem 🎉",
        "notice_booked_head_noname": "Môi giới đã xác nhận lịch xem 🎉",
        "notice_booked_tail": "Mình sẽ nhắc [[you]] tối hôm trước và {soon_wait} trước giờ xem. Không đi được? Bấm "
                              "<b>{btn}</b> để báo lại.",
        "notice_booked_changed": "Giờ xem đã đổi sang {at} (thay cho {old}). Mình sẽ nhắc theo giờ mới.",
        "notice_viewing_cancelled": "Lịch xem lúc {at} đã bị hủy. [[You]] bấm <b>Đặt lịch khác</b> để chọn giờ mới, "
                                    "mình sẽ gửi lại cho môi giới.",
        "notice_declined": "Rất tiếc, một môi giới không nhận được lịch xem này. Các căn khác của [[you]] vẫn giữ nguyên.",
        "notice_declined_next": "[[You]] mở <b>So sánh đề xuất</b> để chọn căn hoặc giờ khác nhé.",
        "notice_broker_silent": "Một môi giới chưa trả lời yêu cầu xem nhà của [[you]] sau {silent_hours} giờ. Mình vẫn "
                                "chờ thêm; tới {expire_hours} giờ mà chưa có tin thì yêu cầu này hết hạn. [[You]] có thể "
                                "gửi giờ rảnh cho môi giới khác ngay trong <b>So sánh đề xuất</b>.",
        "notice_broker_silent_many": "{n} môi giới chưa trả lời yêu cầu xem nhà của [[you]] sau {silent_hours} giờ. Mình "
                                     "vẫn chờ thêm; tới {expire_hours} giờ mà chưa có tin thì các yêu cầu này hết hạn. "
                                     "[[You]] có thể gửi giờ rảnh cho môi giới khác ngay trong <b>So sánh đề xuất</b>.",
        "notice_invite_expired": "Rất tiếc, môi giới chưa phản hồi trong {expire_hours} giờ nên yêu cầu xem này đã hết "
                                 "hạn. [[You]] chọn môi giới hoặc căn khác nhé.",
        "notice_slots_gone": "Các giờ rảnh [[you]] gửi đã quá sát (môi giới cần ít nhất {lead_hours} tiếng để xác nhận) "
                             "nên chưa dùng được. [[You]] chọn giúp mình giờ mới nhé.",
        "notice_nudge": "[[You]] có căn đề xuất từ hôm qua mà chưa lưu căn nào. Ưng căn nào [[you]] bấm lưu rồi chọn giờ "
                        "rảnh; chưa ưng thì sửa nhu cầu để mình tìm sát hơn.",
        "notice_round_full": "Đã có đủ {n} môi giới trả lời nhu cầu của [[you]] (mình giới hạn để không làm phiền). Muốn "
                             "thêm lựa chọn, bấm <b>Mở thêm {more} môi giới</b>.",
        "btn_request_more_n": "Mở thêm {more} môi giới",
        "notice_no_offer_stock": "Chưa có môi giới nào gửi đề xuất, nhưng nhu cầu của [[you]] vẫn đang mở. Trong lúc chờ, "
                                 "TrueNest đã có sẵn các căn khớp.",
        "notice_no_offer_stock_ask": "[[You]] xem thử nhé?",
        "near_invite_prompt": "Các môi giới có căn khớp hoàn toàn đều đã trả lời. Còn {n} môi giới có căn gần hợp: cao "
                              "hơn ngân sách tối đa {pct}%, hoặc ở quận sát khu [[you]] chọn. Mình mời họ nhé?",
        "notice_expired": "Yêu cầu thuê nhà của [[you]] đã hết hạn sau {request_days} ngày. [[You]] vẫn đang tìm nhà? "
                          "Bấm <b>Tạo yêu cầu mới</b>, mình tìm tiếp ngay.",
        "notice_expired_short": "Yêu cầu thuê nhà của [[you]] đã hết hạn.",
        "followup_progress_ask": "Căn {home}: [[you]] đang ở bước nào rồi?",
        "deal_check_ask": "Căn {home} [[you]] đã xem, giờ tới đâu rồi?",
        "limit_7d": "[[You]] đã tạo đủ {week_limit} nhu cầu trong 7 ngày gần đây nên chưa tạo thêm được. [[You]] có thể "
                    "sửa nhu cầu đang mở trong mini app, hoặc quay lại sau {date}.",
        "not_text": "Mình chưa đọc được ảnh, tệp hay tin nhắn thoại. [[You]] gõ nhu cầu thành chữ giúp mình nhé, ví dụ "
                    "\"2PN Sơn Trà, tối đa 15 triệu\".",
        "open_need_first": "[[You]] đang có một nhu cầu mở ({summary}). Muốn tìm căn khác, [[you]] đóng nhu cầu này "
                           "trước, hoặc sửa nó trong mini app.",
        "cannot_answer": "Mình chưa trả lời được câu này. Mình giúp được: ghi nhu cầu thuê, cho [[you]] xem căn được đề "
                         "xuất và đặt lịch xem với môi giới. Bấm <b>Mở yêu cầu</b> bên dưới để xem nhu cầu của [[you]].",
        "stale": "Nút này đã cũ. [[You]] bấm /start để mình đưa [[you]] về nhu cầu hiện tại.",
        "draft_expired": "Bản nháp đã hết hạn nên mình xóa rồi. [[You]] bấm /start để viết lại, chỉ mất vài giây.",
        "unread_request": "Mình chưa đọc ra nhu cầu trong tin này. [[You]] thử viết lại theo mẫu \"2PN Sơn Trà, tối đa 15 "
                          "triệu\", hoặc bấm một mục bên dưới.",
        "too_fast": "Mình nhận được nhiều tin liền nhau. [[You]] chờ khoảng một phút rồi gửi tiếp nhé.",
        "error_generic": "Xin lỗi, mình gặp lỗi. [[You]] thử bấm lại một lần nữa; nếu vẫn lỗi, [[you]] gõ /start để bắt "
                         "đầu lại.",
        "debrief_note_or_request_ask": "Tin này giống một yêu cầu thuê mới. [[You]] muốn lưu làm ghi chú hay tạo yêu cầu mới?",
    },
    "en": {
        "greeting": "Hi, I'm Ember from TrueNest 👋 I help you find a rental in Da Nang, free of charge: you tell me what "
                    "you need, I send it to agents with matching homes, then you pick homes and viewing times. Your "
                    "phone number is shared only after an agent confirms a viewing time.\n\n"
                    "How would you like to tell me what you need?",
        "choose_lang": "Which language do you prefer?",
        "btn_mode_text": "Write your request", "btn_mode_ask": "I ask, you tap",
        "ask_text": "Write your rental request in one message, in any of Vietnamese, English, Russian, Chinese or Korean. "
                    "The more detail, the closer the homes; if something is missing I'll ask. For example: \"2-bedroom "
                    "apartment in Son Tra, up to 15 million, fully furnished, move in early January, 12-month lease, I "
                    "have a small dog, near the beach, quiet.\"",
        "understood_prefix": "I got: {fields}.",
        "ask_budget_missing": "One thing missing, your budget: what's your maximum rent per month? Tap the closest number "
                              "or type it (e.g. 12 million).",
        "ask_bedrooms": "How many bedrooms do you need? Pick one or more, then tap Done.",
        "ask_area": "I search homes in Da Nang. Which areas work for you? Pick one or more, then tap Done.",
        "ask_move_in": "When would you like to move in? (so I can prioritise homes free by then)",
        "summary_v2": "Here's what I understood:\n🏠 {need}\nIs that right? Tap <b>{send}</b> and I'll send it to agents "
                      "with matching homes.",
        "summary_beds": "{beds} bedrooms", "summary_max_month": "up to {price}/month",
        "edit_note_miniapp": "You can still edit it after sending (up to {edits_max} times) in the mini app, until you "
                             "send your free times to an agent.",
        "btn_post": "Send request", "btn_edit": "Rewrite", "btn_cancel": "Cancel",
        "saved_next": "I've sent this request to agents with matching homes. When a home comes in I'll message you here; "
                      "if nothing arrives within {no_offer_wait}, I'll tell you and suggest homes available now. This "
                      "request stays active for {request_days} days, until {until}.",
        "saved": "Your rental request is sent ✅",
        "saved_edit_hint": "You can view and edit your request in the mini app (up to {edits_max} edits, before you send "
                           "your free times): tap <b>View / edit request</b> below.",
        "request_code": "Request code (quote it if you contact support): <code>{code}</code>",
        "khostart_intro": "You are looking at: {home}. I've pre-filled your request from this home. Check it and tap "
                          "{send}, or edit it.",
        "mhand_intro": "You saved {n} home(s) from {broker}'s page:\n{homes}\n\nI've pre-filled your request from the "
                       "first home. Check it and tap {send}; the saved homes then go into your list.",
        "kho_a1_sent": "Sent to {n} agent(s). As soon as an agent confirms a time, I'll message you.",
        "kho_a1_no_broker": "I've saved your request, but no agent of this home can take viewings right now. I'll look "
                            "for other homes for you and message you when I find some.",
        "notice_proposals": "Hi 👋 {n} new homes match your request. Tap <b>Compare offers</b> to see them.",
        "notice_booked_head": "{broker} confirmed your viewing 🎉",
        "notice_booked_head_noname": "The agent confirmed your viewing 🎉",
        "notice_booked_tail": "I'll remind you the evening before and {soon_wait} before. Can't make it? Tap "
                              "<b>{btn}</b> to let them know.",
        "notice_booked_changed": "Your viewing moved to {at} (was {old}). I'll remind you for the new time.",
        "notice_viewing_cancelled": "Your viewing at {at} was cancelled. Tap <b>Book another time</b> to pick a new one "
                                    "and I'll send it to the agent.",
        "notice_declined": "Sorry, one agent couldn't take this viewing. Your other homes are unchanged.",
        "notice_declined_next": "Open <b>Compare offers</b> to pick another home or time.",
        "notice_broker_silent": "An agent hasn't replied to your viewing request after {silent_hours} hours. I'll keep "
                                "waiting; at {expire_hours} hours it expires. You can send your times to another agent "
                                "now in <b>Compare offers</b>.",
        "notice_broker_silent_many": "{n} agents haven't replied to your viewing request after {silent_hours} hours. I'll "
                                     "keep waiting; at {expire_hours} hours these requests expire. You can send your "
                                     "times to another agent now in <b>Compare offers</b>.",
        "notice_invite_expired": "Sorry, the agent didn't reply within {expire_hours} hours so this viewing request "
                                 "expired. Please pick another agent or home.",
        "notice_slots_gone": "The free times you sent are too soon (agents need at least {lead_hours} hours to confirm). "
                             "Please pick new ones.",
        "notice_nudge": "You have homes waiting since yesterday and haven't saved any. Save the ones you like and pick "
                        "free times; if none fit, edit your request and I'll search closer.",
        "notice_round_full": "{n} agents have replied to your request (I cap it to keep things manageable). Want more "
                             "options? Tap <b>Open {more} more agents</b>.",
        "btn_request_more_n": "Open {more} more agents",
        "notice_no_offer_stock": "No agent has sent an offer yet, but your request is still open. Meanwhile TrueNest "
                                 "already has matching homes.",
        "notice_no_offer_stock_ask": "Want a look?",
        "near_invite_prompt": "All agents with exact matches have replied. {n} more have close matches: up to {pct}% over "
                              "budget, or in a neighbouring district. Shall I invite them?",
        "notice_expired": "Your rental request expired after {request_days} days. Still looking? Tap <b>Create a new "
                          "request</b> and I'll keep searching.",
        "notice_expired_short": "Your rental request has expired.",
        "followup_progress_ask": "{home}: where are you with this one?",
        "limit_7d": "You've created {week_limit} requests in the last 7 days, the maximum for now. You can edit your open "
                    "request in the mini app, or come back after {date}.",
        "not_text": "I can't read photos, files or voice messages yet. Please type what you need, e.g. \"2BR Son Tra, up "
                    "to 15 million\".",
        "open_need_first": "You already have an open request ({summary}). To search for something else, close it first, "
                           "or edit it in the mini app.",
        "cannot_answer": "I can't answer that yet. I can: take your rental request, show you proposed homes and book "
                         "viewings with agents. Tap <b>Open request</b> below to see yours.",
        "stale": "This button is out of date. Tap /start and I'll take you to your current request.",
        "draft_expired": "This draft expired and was cleared. Tap /start to write it again, it only takes a moment.",
        "unread_request": "I couldn't pick out a request in that message. Try the form \"2BR Son Tra, up to 15 million\", "
                          "or tap an option below.",
        "too_fast": "I'm getting a lot of messages at once. Please wait about a minute, then send again.",
        "error_generic": "Sorry, something went wrong. Try once more; if it keeps failing, type /start to begin again.",
    },
}
# Keys the copy round created; ru / zh / ko have no reviewed line yet: the old line where one existed, else English.
_COPY0707_NEW = ("understood_prefix", "ask_budget_missing", "summary_v2", "summary_beds", "summary_max_month",
                 "notice_booked_head", "notice_booked_head_noname", "notice_booked_tail", "btn_request_more_n",
                 "notice_expired_short")
KINDS = KINDS + _COPY0707_NEW
for _code, _table in (("ru", _RU), ("zh", _ZH), ("ko", _KO)):
    _table["notice_expired_short"] = _table["notice_expired"]
    _table["btn_request_more_n"] = _table["btn_request_more"]
    for _key in _COPY0707_NEW:
        _table.setdefault(_key, _COPY0707["en"][_key])
_EN.update(_COPY0707["en"])
_VI.update({key: _renter_vi(value) for key, value in _COPY0707["vi"].items()})
# B15 / D1: the price-changed question names the home once («Giá {home}», never «Giá căn Căn hộ ...»).
_PRICE_CHANGED["vi"] = ("Giá {home} vừa đổi từ {old} sang {new}. Bạn có còn muốn xem căn này không?", "Vẫn xem",
                        "Bỏ căn này", "Đã gửi yêu cầu xem.", "Đã bỏ qua căn này.")
_PRICE_CHANGED["en"] = ("The price of {home} changed from {old} to {new}. Do you still want to view it?", "Still view",
                        "Skip this home", "Viewing request sent.", "Skipped this home.")
# RU / ZH / KO keys whose vi/en line changed in this round and still need a reviewed translation (for the landing demo
# and the translation round): every key above except the ones new in this round.
COPY0707_CHANGED_KEYS = tuple(sorted(set(_COPY0707["vi"]) | set(_COPY0707["en"])))
SLOTS_EXAMPLE.update({"fields": "2PN · Sơn Trà", "need": "2 phòng ngủ · Sơn Trà", "send": "Gửi nhu cầu",
                      "until": "13/12", "btn": "Xem lịch", "phone": "0901234567", "beds": "2"})

_NO_DOUBLE_CAN_KINDS = frozenset(("followup_progress_ask", "deal_check_ask", "renew_ask"))

# Numbers in the copy come from the live settings and constants, filled at send time.
_SETTING_SLOTS = ("edits_max", "request_days", "week_limit", "no_offer_wait", "silent_hours", "expire_hours",
                  "lead_hours", "soon_wait")


def _wait_words(minutes, lang):
    """A wait in the renter's language: whole hours as hours, anything else as minutes."""
    minutes = int(minutes)
    hours, rest = divmod(minutes, 60)
    if lang == "vi":
        return f"{hours} giờ" if hours and not rest else f"{minutes} phút"
    if hours and not rest:
        return f"{hours} hour" if hours == 1 else f"{hours} hours"
    return f"{minutes} minute" if minutes == 1 else f"{minutes} minutes"


def setting_slots(template, lang):
    """The setting-backed slots a template asks for (RENTERCOPY 07/12): one source with the code that acts on them."""
    names = [name for name in _SETTING_SLOTS if "{" + name + "}" in template]
    if not names:
        return {}
    from db import settings
    out = {}
    for name in names:
        if name == "edits_max":
            out[name] = int(settings.get("RENTER_EDITS_MAX"))
        elif name == "request_days":
            out[name] = int(settings.get("RENTER_REQUEST_DAYS"))
        elif name == "week_limit":
            out[name] = int(settings.get("RENTER_REQUESTS_PER_WEEK"))
        elif name == "no_offer_wait":
            out[name] = _wait_words(settings.get("RENTER_NO_OFFER_INVITE_MINUTES"), lang)
        elif name == "silent_hours":
            from renter import renter_notify
            out[name] = renter_notify.BROKER_SILENT_S // 3600
        elif name == "expire_hours":
            from renter import renter_schedule
            out[name] = renter_schedule.INVITE_TTL_S // 3600
        elif name == "lead_hours":
            from db import viewing_bands
            out[name] = viewing_bands.MIN_NOTICE_S // 3600
        elif name == "soon_wait":
            from renter import renter_notify
            out[name] = _wait_words(renter_notify.PREP_SOON_S // 60, lang)
    return out


# OFFERBAL (Khanh 07/12): ten homes at a time, one home with several agents, TrueNest invites more agents by itself.
# OB1-OB5 + «Giá thấp nhất» approved word for word in review-06-12/offer-balance-dac-ta-07-12.md section 9; the
# three «nobody left / invited» lines approved word for word 07/12 (vi + en). Append-only. ru / zh / ko approved
# word for word 07/12 (review-06-12/offerbal-dich-ru-zh-ko-07-12.md).
_OFFERBAL = {
    "en": {"offer_more_n": "Show {n} more homes", "offer_other_agents": "+{n} more agents · from {price}",
           "offer_agents_title": "Agents offering this home", "offer_lowest_price": "Lowest price",
           "offer_pick_agent": "Choose this agent",
           "notice_auto_more": "Not enough matching homes yet, so TrueNest has invited more agents for you.",
           "notice_auto_none": "There are no more agents with homes matching your request right now. TrueNest will tell"
                               " you as soon as a new home comes in.",
           "request_more_invited": "We've invited more agents for you. TrueNest will let you know when new homes arrive.",
           "request_more_nobody": "There are no other agents to invite right now. TrueNest keeps watching and will tell"
                                  " you when a new home comes in."},
    "vi": {"offer_more_n": "Xem thêm {n} căn", "offer_other_agents": "+{n} môi giới khác · từ {price}",
           "offer_agents_title": "Môi giới có căn này", "offer_lowest_price": "Giá thấp nhất",
           "offer_pick_agent": "Chọn môi giới này",
           "notice_auto_more": "Chưa đủ căn hợp, TrueNest đã mời thêm môi giới cho bạn.",
           "notice_auto_none": "Hiện chưa có thêm môi giới nào có căn hợp yêu cầu của bạn. TrueNest sẽ báo ngay khi có"
                               " căn mới.",
           "request_more_invited": "Đã mời thêm môi giới cho bạn. TrueNest sẽ báo khi có căn mới.",
           "request_more_nobody": "Hiện chưa còn môi giới nào khác để mời. TrueNest vẫn theo dõi và sẽ báo khi có căn"
                                  " mới."},
    "ru": {"offer_more_n": "Показать ещё объекты: {n}", "offer_other_agents": "Ещё риелторов: {n} · от {price}",
           "offer_agents_title": "Риелторы с этим объектом", "offer_lowest_price": "Самая низкая цена",
           "offer_pick_agent": "Выбрать этого риелтора",
           "notice_auto_more": "Подходящих объектов пока недостаточно, поэтому TrueNest пригласил ещё риелторов для Вас.",
           "notice_auto_none": "Сейчас нет других риелторов с объектами, подходящими под Ваш запрос. TrueNest сообщит,"
                               " как только появится новый объект.",
           "request_more_invited": "Мы пригласили для Вас ещё риелторов. TrueNest сообщит, когда появятся новые объекты.",
           "request_more_nobody": "Сейчас больше нет риелторов, которых можно пригласить. TrueNest продолжает следить и"
                                  " сообщит, когда появится новый объект."},
    "zh": {"offer_more_n": "再显示 {n} 套", "offer_other_agents": "另有 {n} 位经纪人 · {price} 起",
           "offer_agents_title": "提供该房源的经纪人", "offer_lowest_price": "最低价",
           "offer_pick_agent": "选择这位经纪人",
           "notice_auto_more": "目前匹配的房源还不够，TrueNest 已为您邀请更多经纪人。",
           "notice_auto_none": "目前没有其他经纪人有符合您需求的房源。有新房源时 TrueNest 会立即通知您。",
           "request_more_invited": "已为您邀请更多经纪人。有新房源时 TrueNest 会通知您。",
           "request_more_nobody": "目前没有其他可邀请的经纪人。TrueNest 会持续关注，有新房源时通知您。"},
    "ko": {"offer_more_n": "{n}개 더 보기", "offer_other_agents": "중개인 {n}명 더 · {price}부터",
           "offer_agents_title": "이 매물을 보유한 중개인", "offer_lowest_price": "최저가",
           "offer_pick_agent": "이 중개인 선택",
           "notice_auto_more": "맞는 매물이 아직 부족해서 TrueNest가 중개인을 더 초대했어요.",
           "notice_auto_none": "지금은 요청하신 조건에 맞는 매물을 가진 다른 중개인이 없어요. 새 매물이 들어오면 TrueNest가 바로"
                               " 알려 드릴게요.",
           "request_more_invited": "중개인을 더 초대했어요. 새 매물이 들어오면 TrueNest가 알려 드릴게요.",
           "request_more_nobody": "지금은 초대할 다른 중개인이 없어요. TrueNest가 계속 지켜보다가 새 매물이 들어오면 알려"
                                  " 드릴게요."},
}
OFFERBAL_KINDS = tuple(_OFFERBAL["en"])
OFFERBAL_UNTRANSLATED_KEYS = ()          # ru / zh / ko approved word for word by Khanh 07/12
OFFER_KINDS = OFFER_KINDS + OFFERBAL_KINDS
KINDS = KINDS + OFFERBAL_KINDS
_EN.update(_OFFERBAL["en"])
_VI.update(_OFFERBAL["vi"])
for _lang in ("ru", "zh", "ko"):
    _TEXT[_lang].update(_OFFERBAL[_lang])

# RENTMAP 08/12: the renter sends a Telegram location (or pins a point in the app) and a radius. Khanh approved the
# mock ui/mock-rentmap-2026-12-08 and the scope (pin + radius only, no district tags). The hint line is the mock's
# Vietnamese sentence with the parts that no longer apply removed; every other string here is a DRAFT (vi/en written
# by the coder, ru/zh/ko drafted from them) and waits for Khanh's approval.
_RENTMAP = {
    "en": {
        "ask_area_loc_hint": "You can also send a location: tap 📎 → Location. I will look for homes around that point.",
        "near_ask_radius": "How far around this point should I look? Tap 1, 2 or 3 km, or type a number of km (0.5 to 10).",
        "near_radius_error": "The radius must be between 0.5 and 10 km, in steps of 0.5 (for example 1 or 2.5). Please type it again.",
        "near_btn_km": "{km} km",
        "near_btn_other": "Other",
        "near_area_label": "near your pin · {km} km",
        "near_no_pending": "Send a location first (tap 📎 → Location), then choose the radius.",
    },
    "vi": {
        "ask_area_loc_hint": "[[You]] cũng có thể gửi vị trí: bấm 📎 → Vị trí. Mình sẽ tìm nhà quanh điểm đó.",
        "near_ask_radius": "[[You]] muốn mình tìm trong bán kính bao nhiêu km quanh điểm này? Bấm 1, 2 hoặc 3 km, hoặc gõ số km (từ 0,5 đến 10).",
        "near_radius_error": "Bán kính chỉ từ 0,5 đến 10 km, mỗi bước 0,5 (ví dụ 1 hoặc 2,5). [[You]] gõ lại giúp mình nhé.",
        "near_btn_km": "{km} km",
        "near_btn_other": "Khác",
        "near_area_label": "gần điểm đã ghim · {km} km",
        "near_no_pending": "[[You]] gửi vị trí trước nhé (bấm 📎 → Vị trí), rồi chọn bán kính.",
    },
    "ru": {
        "ask_area_loc_hint": "Можно также отправить геопозицию: нажмите 📎 → Геопозиция. Я поищу жильё вокруг этой точки.",
        "near_ask_radius": "В каком радиусе от этой точки искать? Нажмите 1, 2 или 3 км либо введите число км (от 0,5 до 10).",
        "near_radius_error": "Радиус должен быть от 0,5 до 10 км с шагом 0,5 (например, 1 или 2,5). Введите ещё раз.",
        "near_btn_km": "{km} км",
        "near_btn_other": "Другое",
        "near_area_label": "рядом с вашей точкой · {km} км",
        "near_no_pending": "Сначала отправьте геопозицию (📎 → Геопозиция), затем выберите радиус.",
    },
    "zh": {
        "ask_area_loc_hint": "您也可以发送位置：点击 📎 → 位置。我会在该点周围找房。",
        "near_ask_radius": "要在这个点周围多少公里内找房？点击 1、2 或 3 公里，或输入公里数（0.5 到 10）。",
        "near_radius_error": "半径需在 0.5 到 10 公里之间，以 0.5 为单位（例如 1 或 2.5）。请重新输入。",
        "near_btn_km": "{km} 公里",
        "near_btn_other": "其他",
        "near_area_label": "靠近您标记的点 · {km} 公里",
        "near_no_pending": "请先发送位置（📎 → 位置），再选择半径。",
    },
    "ko": {
        "ask_area_loc_hint": "위치를 보내 주셔도 돼요. 📎 → 위치를 눌러 주세요. 그 지점 주변에서 집을 찾아 드릴게요.",
        "near_ask_radius": "이 지점 주변 몇 km까지 찾을까요? 1, 2, 3km를 누르거나 km 숫자를 입력해 주세요(0.5~10).",
        "near_radius_error": "반경은 0.5~10km 사이에서 0.5 단위로 입력할 수 있어요(예: 1 또는 2.5). 다시 입력해 주세요.",
        "near_btn_km": "{km}km",
        "near_btn_other": "기타",
        "near_area_label": "표시한 지점 근처 · {km}km",
        "near_no_pending": "먼저 위치를 보내 주세요(📎 → 위치). 그다음 반경을 고르세요.",
    },
}
RENTMAP_KINDS = tuple(_RENTMAP["en"])
KINDS = KINDS + RENTMAP_KINDS
_EN.update(_RENTMAP["en"])
_VI.update({kind: _renter_vi(value) for kind, value in _RENTMAP["vi"].items()})
for _lang in ("ru", "zh", "ko"):
    _TEXT[_lang].update(_RENTMAP[_lang])


# RENTMAP 08/12: the app's area field = pin on a fixed map + radius. "Dùng vị trí hiện tại" and "Xóa điểm" are the
# mock's words (ui/mock-rentmap-2026-12-08, 04/07); all the others are DRAFTS waiting for Khanh (ru/zh/ko too).
# [[km]] is replaced by the page with the radius ("2 km"); no braces so the shared formatter leaves it alone.
_RENTMAP_APP = {
    "en": {
        "near_hint": "Tap the map to pin a point, or search for a place.",
        "near_search_ph": "Search a place (street, building, ward)",
        "near_use_location": "Use my current location",
        "near_locating": "Getting your location...",
        "near_loc_denied": "Could not get your location. Tap the map to pin a point.",
        "near_radius_label": "Radius",
        "near_pinned": "Looking for homes within [[km]] of the pinned point.",
        "near_clear": "Remove point",
        "near_other_ph": "km (0.5 to 10)",
        "near_map_missing": "The map did not load. Search for a place to pin.",
        "near_search_none": "No place found.",
        "near_outside": "This point is outside Da Nang. Please pick another.",
        "near_unpinned": "No point pinned yet. Pin a point to choose the radius.",
    },
    "vi": {
        "near_hint": "[[You]] chạm lên bản đồ để ghim điểm, hoặc tìm một địa điểm.",
        "near_search_ph": "Tìm địa điểm (đường, toà nhà, phường)",
        "near_use_location": "Dùng vị trí hiện tại",
        "near_locating": "Đang lấy vị trí...",
        "near_loc_denied": "Chưa lấy được vị trí. [[You]] chạm lên bản đồ để ghim điểm nhé.",
        "near_radius_label": "Bán kính",
        "near_pinned": "Tìm căn trong [[km]] quanh điểm đã ghim.",
        "near_clear": "Xóa điểm",
        "near_other_ph": "km (0,5 đến 10)",
        "near_map_missing": "Chưa tải được bản đồ. [[You]] tìm một địa điểm để ghim nhé.",
        "near_search_none": "Không thấy địa điểm này.",
        "near_outside": "Điểm này nằm ngoài Đà Nẵng. [[You]] chọn điểm khác nhé.",
        "near_unpinned": "Chưa ghim điểm nào. Ghim một điểm rồi chọn bán kính.",
    },
    "ru": {
        "near_hint": "Нажмите на карту, чтобы отметить точку, или найдите место.",
        "near_search_ph": "Найти место (улица, здание, район)",
        "near_use_location": "Использовать моё местоположение",
        "near_locating": "Определяем местоположение...",
        "near_loc_denied": "Не удалось получить местоположение. Нажмите на карту, чтобы отметить точку.",
        "near_radius_label": "Радиус",
        "near_pinned": "Ищем жильё в радиусе [[km]] от отмеченной точки.",
        "near_clear": "Убрать точку",
        "near_other_ph": "км (от 0,5 до 10)",
        "near_map_missing": "Карта не загрузилась. Найдите место, чтобы отметить его.",
        "near_search_none": "Место не найдено.",
        "near_outside": "Эта точка за пределами Дананга. Выберите другую.",
        "near_unpinned": "Точка ещё не отмечена. Отметьте точку, затем выберите радиус.",
    },
    "zh": {
        "near_hint": "点击地图标记一个点，或搜索一个地点。",
        "near_search_ph": "搜索地点（街道、楼宇、坊）",
        "near_use_location": "使用我当前的位置",
        "near_locating": "正在获取位置...",
        "near_loc_denied": "无法获取位置。请点击地图标记一个点。",
        "near_radius_label": "半径",
        "near_pinned": "在已标记点周围 [[km]] 内找房。",
        "near_clear": "删除标记",
        "near_other_ph": "公里（0.5 到 10）",
        "near_map_missing": "地图未能加载。请搜索一个地点来标记。",
        "near_search_none": "未找到该地点。",
        "near_outside": "该点不在岘港。请选择其他点。",
        "near_unpinned": "尚未标记点。请先标记一个点，再选择半径。",
    },
    "ko": {
        "near_hint": "지도를 눌러 지점을 표시하거나 장소를 검색하세요.",
        "near_search_ph": "장소 검색(거리, 건물, 동)",
        "near_use_location": "현재 위치 사용",
        "near_locating": "위치를 가져오는 중...",
        "near_loc_denied": "위치를 가져오지 못했어요. 지도를 눌러 지점을 표시해 주세요.",
        "near_radius_label": "반경",
        "near_pinned": "표시한 지점 주변 [[km]] 이내에서 찾고 있어요.",
        "near_clear": "지점 삭제",
        "near_other_ph": "km(0.5~10)",
        "near_map_missing": "지도를 불러오지 못했어요. 장소를 검색해 표시해 주세요.",
        "near_search_none": "장소를 찾지 못했어요.",
        "near_outside": "이 지점은 다낭 밖이에요. 다른 지점을 선택해 주세요.",
        "near_unpinned": "아직 표시한 지점이 없어요. 지점을 표시한 뒤 반경을 고르세요.",
    },
}
RENTMAP_APP_KINDS = tuple(_RENTMAP_APP["en"])
KINDS = KINDS + RENTMAP_APP_KINDS
EDIT_KINDS = EDIT_KINDS + RENTMAP_APP_KINDS + ("near_btn_other", "near_radius_error")
_EN.update(_RENTMAP_APP["en"])
_VI.update({kind: _renter_vi(value) for kind, value in _RENTMAP_APP["vi"].items()})
for _lang in ("ru", "zh", "ko"):
    _TEXT[_lang].update(_RENTMAP_APP[_lang])


# BEDS4 (Khanh 09/12): "4+" opens a second row "at least N bedrooms" (4 / 5 / 6 / 7+). vi + en approved word for word;
# ru / zh / ko are DRAFTS (see side-session-notes/bedrooms-4plus-09-12/text-5lang.md) and wait for review.
# [[n]] is replaced by the page with the picked number; the bot's {n} slot is filled by get().
_BEDS4 = {
    "en": {"ask_beds_more": "At least how many bedrooms?\nSelected: {n} or more", "btn_back_beds": "\u2039 Back",
           "beds_more_title": "At least how many bedrooms?",
           "beds_more_note": "Choosing [[n]] means homes with [[n]] or more bedrooms will show up."},
    "vi": {"ask_beds_more": "Từ bao nhiêu phòng ngủ trở lên?\nĐang chọn: {n} phòng ngủ trở lên",
           "btn_back_beds": "\u2039 Quay lại",
           "beds_more_title": "Ít nhất bao nhiêu phòng?",
           "beds_more_note": "Chọn [[n]] nghĩa là căn [[n]] phòng trở lên đều hiện cho [[you]]."},
    "ru": {"ask_beds_more": "Сколько спален минимум?\nВыбрано: {n} или больше", "btn_back_beds": "\u2039 Назад",
           "beds_more_title": "Сколько спален минимум?",
           "beds_more_note": "Если выбрать [[n]], вы увидите жильё с [[n]] и более спальнями."},
    "zh": {"ask_beds_more": "至少几间卧室？\n已选择：{n} 间或以上", "btn_back_beds": "\u2039 返回",
           "beds_more_title": "至少几间卧室？",
           "beds_more_note": "选择 [[n]] 表示 [[n]] 间卧室及以上的房源都会显示给您。"},
    "ko": {"ask_beds_more": "침실이 최소 몇 개 필요하세요?\n선택: {n}개 이상", "btn_back_beds": "\u2039 뒤로",
           "beds_more_title": "침실이 최소 몇 개 필요하세요?",
           "beds_more_note": "[[n]]을(를) 선택하면 침실 [[n]]개 이상의 매물이 모두 표시돼요."},
}
BEDS4_KINDS = tuple(_BEDS4["en"])
KINDS = KINDS + BEDS4_KINDS
EDIT_KINDS = EDIT_KINDS + ("beds_more_title", "beds_more_note")
_EN.update(_BEDS4["en"])
_VI.update({kind: _renter_vi(value) for kind, value in _BEDS4["vi"].items()})
for _lang in ("ru", "zh", "ko"):
    _TEXT[_lang].update(_BEDS4[_lang])


# RCREATE (Khanh 09/12, mock ui side-notes renter-create-09-12): the renter makes a request in the mini app. vi + en are the
# approved lines word for word (create_title .. create_loading); create_send / create_open_btn / create_done_title / hub_create
# are the mock's words (screens 02, 06, 07). ru / zh / ko are DRAFTS (side-session-notes/renter-create-09-12/text-5lang.md).
_RCREATE = {
    "en": {
        "btn_create_in_app": "Create request in the mini app",
        "hub_create": "Create a request",
        "create_title": "New rental request",
        "create_intro": "The first three are enough to send. The rest help agents pick closer matches; you can skip them.",
        "create_prefilled": "I've filled in what you told the bot. Check it, then send.",
        "create_required": "Required",
        "create_budget_max": "Maximum budget (₫/month)",
        "create_more_title": "More detail",
        "create_optional": "optional",
        "create_open_title": "You already have an open request",
        "create_open_body": "Open it to view or edit. You can have one open request at a time.",
        "create_loading": "Loading…",
        "create_send": "Send request",
        "create_open_btn": "View / edit request",
        "create_done_title": "Your rental request is sent",
    },
    "vi": {
        "btn_create_in_app": "Tạo nhu cầu trong mini app",
        "hub_create": "Tạo nhu cầu",
        "create_title": "Tạo nhu cầu thuê",
        "create_intro": "Ba mục đầu là đủ để gửi. Các mục còn lại giúp môi giới chọn căn sát hơn, [[you]] có thể bỏ qua.",
        "create_prefilled": "Mình đã điền sẵn những gì [[you]] nói trong bot. Kiểm tra lại rồi gửi.",
        "create_required": "Bắt buộc",
        "create_budget_max": "Ngân sách tối đa (₫/tháng)",
        "create_more_title": "Thêm cho sát hơn",
        "create_optional": "tuỳ chọn",
        "create_open_title": "[[You]] đang có nhu cầu mở",
        "create_open_body": "Mở nhu cầu đó để xem hoặc sửa. Mỗi lần chỉ có một nhu cầu mở.",
        "create_loading": "Đang tải…",
        "create_send": "Gửi nhu cầu",
        "create_open_btn": "Xem / sửa nhu cầu",
        "create_done_title": "Đã gửi nhu cầu thuê của [[you]]",
    },
    "ru": {
        "btn_create_in_app": "Создать в мини-приложении",
        "hub_create": "Создать запрос",
        "create_title": "Новый запрос на аренду",
        "create_intro": "Первых трёх пунктов достаточно, чтобы отправить. Остальное помогает риелторам подобрать точнее, их можно пропустить.",
        "create_prefilled": "Мы уже заполнили то, что вы написали в боте. Проверьте и отправьте.",
        "create_required": "Обязательно",
        "create_budget_max": "Максимальный бюджет (₫/месяц)",
        "create_more_title": "Уточнить",
        "create_optional": "по желанию",
        "create_open_title": "У вас уже есть открытый запрос",
        "create_open_body": "Откройте его, чтобы посмотреть или изменить. Одновременно может быть один открытый запрос.",
        "create_loading": "Загрузка…",
        "create_send": "Отправить запрос",
        "create_open_btn": "Смотреть / изменить запрос",
        "create_done_title": "Ваш запрос на аренду отправлен",
    },
    "zh": {
        "btn_create_in_app": "在小程序中创建需求",
        "hub_create": "创建需求",
        "create_title": "新建租房需求",
        "create_intro": "填写前三项即可发送。其余项目能帮助经纪人更精准地选房，您可以跳过。",
        "create_prefilled": "我已填入您在机器人里说过的内容。请检查后发送。",
        "create_required": "必填",
        "create_budget_max": "最高预算（₫/月）",
        "create_more_title": "补充更多细节",
        "create_optional": "选填",
        "create_open_title": "您已有一个进行中的需求",
        "create_open_body": "打开它即可查看或修改。同一时间只能有一个进行中的需求。",
        "create_loading": "加载中…",
        "create_send": "发送需求",
        "create_open_btn": "查看 / 修改需求",
        "create_done_title": "您的租房需求已发送",
    },
    "ko": {
        "btn_create_in_app": "미니 앱에서 요청 만들기",
        "hub_create": "요청 만들기",
        "create_title": "새 임대 요청",
        "create_intro": "앞의 세 항목만 채워도 보낼 수 있어요. 나머지는 중개인이 더 알맞은 매물을 고르는 데 도움이 되며, 건너뛰어도 돼요.",
        "create_prefilled": "봇에서 말씀하신 내용을 미리 채워 두었어요. 확인한 뒤 보내 주세요.",
        "create_required": "필수",
        "create_budget_max": "최대 예산(₫/월)",
        "create_more_title": "더 자세히",
        "create_optional": "선택",
        "create_open_title": "이미 진행 중인 요청이 있어요",
        "create_open_body": "열어서 확인하거나 수정하세요. 진행 중인 요청은 한 번에 하나만 가능해요.",
        "create_loading": "불러오는 중…",
        "create_send": "요청 보내기",
        "create_open_btn": "요청 보기 / 수정",
        "create_done_title": "임대 요청을 보냈어요",
    },
}
RCREATE_KINDS = tuple(_RCREATE["en"])
KINDS = KINDS + RCREATE_KINDS
EDIT_KINDS = EDIT_KINDS + tuple(k for k in RCREATE_KINDS if k not in ("btn_create_in_app", "hub_create"))
HUB_KINDS = HUB_KINDS + ("hub_create",)
_EN.update(_RCREATE["en"])
_VI.update({kind: _renter_vi(value) for kind, value in _RCREATE["vi"].items()})
for _lang in ("ru", "zh", "ko"):
    _TEXT[_lang].update(_RCREATE[_lang])


# FEERENEW 13/12 (C9 vi / C10 en, Khanh duyệt nguyên văn): the renter's lease of a TrueNest deal ends in about 7 days.
# English is the source; ru / zh / ko are translated from it like the deal_check question. After the tap the renter
# gets the existing deal_check_thanks line.
RENEW_KINDS = ("renew_ask", "renew_stay", "renew_leave")
KINDS = KINDS + RENEW_KINDS
_RENEW_TRANSLATIONS = {
    "en": {"renew_ask": "Your lease for {home} ends soon (around {date}). Will you stay on?",
           "renew_stay": "🏠 Staying on", "renew_leave": "Not staying"},
    "vi": {"renew_ask": "Hợp đồng thuê căn {home} của [[you]] sắp hết hạn (khoảng {date}). [[You]] có ở tiếp không?",
           "renew_stay": "🏠 Ở tiếp", "renew_leave": "Không ở tiếp"},
    "ru": {"renew_ask": "Ваша аренда {home} скоро заканчивается (примерно {date}). Вы останетесь?",
           "renew_stay": "🏠 Остаюсь", "renew_leave": "Не остаюсь"},
    "zh": {"renew_ask": "您在 {home} 的租约即将到期（大约 {date}）。您会续住吗？",
           "renew_stay": "🏠 继续住", "renew_leave": "不续住"},
    "ko": {"renew_ask": "{home} 임대 계약이 곧 끝납니다(대략 {date}). 계속 거주하시나요?",
           "renew_stay": "🏠 계속 거주", "renew_leave": "계속 거주 안 함"},
}
for _lang, _translations in _RENEW_TRANSLATIONS.items():
    if _lang == "vi":
        _translations = {key: _renter_vi(value) for key, value in _translations.items()}
    _TEXT[_lang].update(_translations)
