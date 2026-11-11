"""SEC2: fixed sentences for the renter bot (off-topic, others' data, budget check) in five languages.

Wording approved by the project owner 10/11/2026 (Vietnamese: coordinator update, "Mình/bạn" like renter_text.py).
"""

_TEXTS = {
    "offtopic": {
        "en": "I can only help with renting a home. Tell me the area, number of bedrooms and your monthly budget, and I'll find places that match.",
        "vi": "Mình chỉ hỗ trợ việc thuê nhà thôi nhé. Bạn cho mình biết khu vực, số phòng ngủ và ngân sách mỗi tháng để mình tìm căn phù hợp.",
        "ru": "Я могу помочь только с арендой жилья. Напишите район, количество спален и ваш бюджет в месяц, и я подберу подходящие варианты.",
        "zh": "我只能帮您租房。请告诉我区域、卧室数量和每月预算，我会为您找到合适的房源。",
        "ko": "저는 집 임대만 도와드릴 수 있습니다. 지역, 침실 수, 월 예산을 알려 주시면 맞는 집을 찾아 드리겠습니다.",
    },
    "others_data": {
        "en": "I can't share other people's contact details. Your broker's contact will appear once your viewing is confirmed.",
        "vi": "Mình không chia sẻ được thông tin liên hệ của người khác. Liên hệ của môi giới sẽ hiện khi lịch xem nhà được xác nhận.",
        "ru": "Я не могу передавать контактные данные других людей. Контакт риелтора появится, когда ваш просмотр будет подтверждён.",
        "zh": "我无法提供他人的联系方式。看房确认后，经纪人的联系方式会显示出来。",
        "ko": "다른 사람의 연락처는 공유해 드릴 수 없습니다. 방문 일정이 확정되면 중개인 연락처가 표시됩니다.",
    },
    "budget_check": {
        "en": "That budget doesn't look right. Please pick your monthly budget below.",
        "vi": "Ngân sách này có vẻ chưa đúng. Bạn chọn mức ngân sách mỗi tháng bên dưới nhé.",
        "ru": "Похоже, бюджет указан неверно. Пожалуйста, выберите ваш бюджет в месяц ниже.",
        "zh": "这个预算看起来不太对。请在下方选择您的每月预算。",
        "ko": "예산이 올바르지 않은 것 같습니다. 아래에서 월 예산을 선택해 주세요.",
    },
}


def get(kind, lang):
    table = _TEXTS[kind]
    return table.get(lang) or table["en"]
