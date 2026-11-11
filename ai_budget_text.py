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
    "renter_cap": {
        "en": "Today's smart reading limit is used up. Until midnight (Vietnam time) I use the standard reader.",
        "vi": "Hôm nay đã hết lượt đọc thông minh. Tới 0:00 mình dùng bộ đọc tiêu chuẩn.",
        "ru": "Дневной лимит умного чтения исчерпан. До 0:00 (по вьетнамскому времени) я использую "
              "стандартный разбор.",
        "zh": "今天的智能读取次数已用完。到 0:00（越南时间）前我会使用标准读取。",
        "ko": "오늘의 스마트 읽기 한도를 모두 사용했습니다. 0:00(베트남 시간)까지는 기본 읽기를 사용합니다.",
    },
    "admin_warn": {
        "vi": "Chi phí AI hôm nay đã tới {spent} US$ / {budget} US$ (80%).",
    },
    "admin_cap": {
        "vi": "Chi phí AI hôm nay đã chạm trần {budget} US$: AI tắt cho mọi người tới 0:00, bot dùng bộ đọc luật. "
              "Đổi trần ở Cài đặt › Hệ thống.",
    },
}


def text(key, lang, **slots):
    table = _TEXTS[key]
    body = table.get(lang) or table.get("en") or table["vi"]
    return body.format(**slots) if slots else body
