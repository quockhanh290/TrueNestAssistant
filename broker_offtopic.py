"""SEC3b: what counts as an off-topic text in the BROKER bot, and the fixed redirect sentence (5 languages).

Pure module: no DB, no Telegram, no AI.  Spec: tests/acceptance/sec3b/spec.md section 1.
"""
import parser as listing_parser

GENERIC_REASONS = ("quá ngắn", "chưa đủ dấu hiệu bất động sản")

REDIRECT = {
    "en": ("I only handle rental listings 🏠 Send me a listing (text or photos), "
           "or tap “☰ Trang chính” below to see what I can do."),
    "vi": ("Em chỉ nhận tin cho thuê nhà 🏠 Gửi bài cho thuê (chữ hoặc ảnh) cho em, "
           "hoặc bấm ☰ Trang chính bên dưới để xem các việc em làm được nhé."),
    "ru": ("Я работаю только с объявлениями об аренде жилья 🏠 Отправьте мне объявление (текстом или фото) "
           "или нажмите «☰ Trang chính» ниже, чтобы увидеть, что я умею."),
    "zh": "我只处理租房信息 🏠 请发给我租房帖子（文字或照片），或点击下方的「☰ Trang chính」，看看我能做什么。",
    "ko": ("저는 임대 매물만 처리해요 🏠 매물 글(텍스트 또는 사진)을 보내 주시거나, "
           "아래 ‘☰ Trang chính’ 버튼을 눌러 제가 할 수 있는 일을 확인해 보세요."),
}


def redirect_text(lang):
    return REDIRECT.get(lang) or REDIRECT["vi"]


def is_offtopic(text, *, forwarded=False, has_photos=False):
    if forwarded or has_photos:
        return False
    from db import listing_rules
    kind, reason = listing_parser.intake_verdict(text)
    if kind != "not_rental" or reason not in GENERIC_REASONS:
        return False
    return not listing_rules.search_step_applies(text, kind)
