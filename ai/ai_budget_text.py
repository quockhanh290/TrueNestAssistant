"""SEC3a notice texts. Broker and renter notices in vi/en/ru/zh/ko (en is the reference); admin notices in vi."""

_TEXTS = {
    "broker_cap": {
        "en": "Today's AI reading limit is used up. Until 0:00 (Vietnam time) posts are read by the standard "
              "reader; please check the fields on the card.",
        "vi": "Hôm nay đã dùng hết lượt AI đọc tin. Tới 0:00 em đọc bằng bộ đọc tiêu chuẩn, nhờ kiểm lại các ô "
              "trên thẻ căn nhé.",
        "ru": "Дневной лимит чтения объявлений с помощью ИИ исчерпан. До 0:00 (по вьетнамскому времени) "
              "объявления читает стандартный разбор; проверьте поля на карточке.",
        "zh": "今天的 AI 读帖次数已用完。到 0:00（越南时间）前将使用标准读取，请检查房源卡片上的各项内容。",
        "ko": "오늘의 AI 게시글 읽기 한도를 모두 사용했습니다. 0:00(베트남 시간)까지는 기본 읽기로 처리하니 "
              "카드의 항목을 확인해 주세요.",
    },
    "admin_warn": {
        "vi": "Chi phí AI hôm nay đã tới {spent} US$ / {budget} US$ (80%).",
    },
    "admin_cap": {
        "vi": "Chi phí AI hôm nay đã chạm trần {budget} US$: AI tắt cho mọi người tới 0:00, bot dùng bộ đọc luật. "
              "Đổi trần ở Cài đặt › Hệ thống.",
    },
}

# Sent only to renters (address bạn/mình, not the broker pronoun): listed in scripts/dev/pron_check.py RENTER_MODULES.
_RENTER_TEXTS = {
    "renter_cap": {
        "en": "Today's smart reading limit is used up. Until midnight (Vietnam time) I use the standard reader.",
        "vi": "Hôm nay đã hết lượt đọc thông minh. Tới 0:00 mình dùng bộ đọc tiêu chuẩn.",
        "ru": "Дневной лимит умного чтения исчерпан. До 0:00 (по вьетнамскому времени) я использую "
              "стандартный разбор.",
        "zh": "今天的智能读取次数已用完。到 0:00（越南时间）前我会使用标准读取。",
        "ko": "오늘의 스마트 읽기 한도를 모두 사용했습니다. 0:00(베트남 시간)까지는 기본 읽기를 사용합니다.",
    },
    "renter_system": {
        "en": "Today I'm using the standard reader until midnight (Vietnam time). "
              "Please double-check the details on the card.",
        "vi": "Hôm nay mình đọc tin bằng bộ đọc tiêu chuẩn tới 0:00, bạn kiểm lại thông tin trên thẻ nhé.",
        # vi/en/ru/zh/ko Khanh duyệt 03/12
        "ru": "Сегодня до 0:00 (по вьетнамскому времени) я читаю сообщения стандартным разбором. "
              "Пожалуйста, перепроверьте данные на карточке.",
        "zh": "今天到 0:00（越南时间）前我使用标准读取，请再检查一下卡片上的信息。",
        "ko": "오늘은 0:00(베트남 시간)까지 기본 읽기로 처리합니다. 카드의 정보를 한 번 더 확인해 주세요.",
    },
}
_TEXTS.update(_RENTER_TEXTS)


def text(key, lang, **slots):
    table = _TEXTS[key]
    body = table.get(lang) or table.get("en") or table["vi"]
    return body.format(**slots) if slots else body
