# -*- coding: utf-8 -*-
"""SECFIX 14/12 (4): labelled one-to-one chat lines for the secretary's reader.  Hand-written (no real customer text,
no real names/phones).  TUNE = used while writing the rules.  HOLDOUT = written before the rules and NOT looked at
while tuning (threshold fixed before: recall >= 90 % on its asks, private/greeting taken as a request <= 5 %)."""

TUNE_ASK = [
    "tầm 10 triệu, tháng sau vào", "khoảng 15 triệu", "10tr", "đầu tháng 1 em vào ở", "cho em xin giá",
    "căn này còn trống ko ạ", "phòng này còn không anh", "em muốn xem nhà chiều mai được ko", "giá thuê căn này bao nhiêu vậy",
    "cho em hỏi thuê 1 năm có giảm giá ko", "cọc mấy tháng vậy chị", "em cần thuê căn 2pn gần biển",
    "tìm phòng trọ dưới 4tr khu Hải Châu", "e đang tìm căn hộ 1pn", "có căn studio nào còn trống ko",
    "hợp đồng tối thiểu bao lâu ạ", "em muốn dọn vào ngày 1/2", "bao giờ xem được căn này", "đặt cọc thế nào anh",
    "nhà có wc riêng ko", "phòng có ban công k ạ", "còn phòng nào dưới 5 triệu k", "em thuê 6 tháng được ko",
    "giá bao gồm điện nước ko ạ", "xin giá căn 3pn An Thượng", "mình cần thuê gấp, 8tr/tháng", "căn đó còn ko anh",
    "chị ơi cho em xem phòng với", "thuê căn này 12 tháng giá sao ạ", "em chuyển vào tuần sau đc ko",
    "Hi, is the apartment still available?", "How much is the rent per month?", "I'm looking for a 2 bedroom near My Khe",
    "Can I see the place tomorrow?", "what's the deposit?", "looking to rent a studio, budget 500 usd", "is it furnished?",
    "I want to move in next month", "do you have anything under 600$", "how long is the minimum lease",
    "need a 1br close to the beach", "can we view this flat on Saturday", "cho em hỏi giá phòng này nha",
    "căn 2 phòng ngủ giá nhiêu a", "e muốn thuê nhà nguyên căn 3 phòng ngủ",
]
TUNE_CHAT = [
    "anh ơi", "ok", "cảm ơn anh", "dạ vâng ạ", "chào anh", "hello", "chiều nay đi cà phê ko", "cuối tuần em về quê thăm gia đình",
    "con em bị sốt nên hôm qua em nghỉ", "sinh nhật bạn em tối nay", "anh ăn cơm chưa", "haha đúng rồi", "ừ để em báo lại sau",
    "mai mấy giờ họp vậy anh", "thank you so much", "good morning", "see you tomorrow", "ok thanks", "em xin lỗi trả lời muộn",
    "gửi em số tài khoản với", "anh khoẻ không", "chúc mừng năm mới anh", "hôm nay mưa to quá", "em đang đi làm, lát em gọi lại",
    "tối nay đá bóng ko", "bao nhiêu tuổi rồi em", "xe em bị hư rồi", "cảm ơn nha", "dạ", "😂😂",
]
HOLDOUT_ASK = [
    "giá phòng này sao ạ", "em muốn thuê căn đó, còn ko ạ", "tầm 12tr/tháng nhé", "đầu tháng sau em dọn vào",
    "cho mình xin giá với", "phòng còn trống ko bạn", "em xem nhà được hôm nào ạ", "thuê dài hạn có ưu đãi ko",
    "cọc 1 tháng được ko anh", "căn hộ 2pn còn ko chị", "em tìm phòng cho 2 người ở", "có nhà nào 3pn ko anh",
    "em dọn vào ngày 20 được ko", "hợp đồng 1 năm nha", "nhà này giá nhiêu", "ko biết căn này còn trống k",
    "Is this room still for rent?", "what is the price?", "can I move in on the 1st", "looking for an apartment with 2 bedrooms",
    "how much is the deposit", "can I view it this weekend?", "em muốn xem phòng chiều nay", "xin báo giá căn 1pn gần cầu Rồng",
]
HOLDOUT_CHAT = [
    "anh ơi em hỏi chút", "ok anh", "cảm ơn chị nhiều", "chào em", "tối nay ăn gì", "cuối tuần đi biển ko anh",
    "mẹ em mới nhập viện", "hẹn cà phê 3h nhé", "dạ em biết rồi", "thanks!", "good night", "hôm qua đá bóng vui ghê",
    "em gửi file rồi nhé", "chúc anh ngủ ngon", "chị đang ở đâu đó", "ừ",
]
