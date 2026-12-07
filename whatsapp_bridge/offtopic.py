"""BRIDGEOFFTOPIC (Khanh 28/11): the one fixed answer to a non-rental text on the WhatsApp bridge.

Same meaning as the broker bot's off-topic redirect (moderation/broker_offtopic.py): I only handle rental work.
Language rule (OFFTOPICLANG 16/11): the language of the text, Vietnamese when the text gives no sign.
At most one answer per phone per 10 minutes.
"""
import time

INTERVAL = 600          # seconds between two answers to the same phone

_TEXTS = {
    "vi": ("Em chỉ xử lý tin nhắn liên quan đến công việc thuê nhà thôi ạ 🏠 {you_cap} chuyển tiếp tin căn "
           "(chữ + ảnh) hoặc nhu cầu của khách thuê vào đây giúp em nhé."),
    "en": ("I only handle messages about rental work 🏠 Please forward a listing (text + photos) "
           "or a renter's request here."),
    "ru": ("Я обрабатываю только сообщения, связанные с арендой жилья 🏠 Пересылайте сюда объявления "
           "(текст + фото) или запросы арендаторов."),
    "zh": "我只处理与租房工作相关的消息 🏠 请把房源（文字 + 照片）或租客需求转发到这里。",
    "ko": ("저는 임대 업무와 관련된 메시지만 처리해요 🏠 매물(텍스트 + 사진)이나 임차인 요청을 "
           "여기로 전달해 주세요."),
}


def language_of(text: str) -> str:
    try:
        from renter.renter_rules import detect_language
        return detect_language(text) or "vi"
    except Exception:
        return "vi"


# FIX3 (28/11): the sentence stays; one plain line under it opens the mini app's Guide page («Hướng dẫn», renamed from «Trợ giúp» 07/12)
# (https://t.me/<bot>?startapp=help, router.js "help" -> /help). No number, no question.
HELP_START = "help"
_HELP_LABEL = {"vi": "Hướng dẫn", "en": "Guide", "ru": "Помощь", "zh": "帮助", "ko": "도움말"}


def help_url():
    """Same link builder as the other startapp links on the bridge (BRIDGECLIENT2)."""
    try:
        from bridge_save import mini_app_link
        return mini_app_link(HELP_START)
    except Exception:
        return None


def offtopic_text(text: str, you: str, link: str = None) -> str:
    lang = language_of(text)
    if lang not in _TEXTS:
        lang = "vi"
    you = you or "anh/chị"
    out = _TEXTS[lang].format(you_cap=you[:1].upper() + you[1:])
    link = help_url() if link is None else link
    if link:
        out += f"\n{_HELP_LABEL[lang]}: {link}"
    return out


_last_at: dict = {}
_short_last_at: dict = {}


def may_answer(phone: str, now: float = None) -> bool:
    """True (and remembers it) when this phone has not been answered in the last INTERVAL seconds."""
    now = time.time() if now is None else now
    last = _last_at.get(phone)
    if last is not None and 0 <= now - last < INTERVAL:
        return False
    _last_at[phone] = now
    for old in [k for k, t in _last_at.items() if now - t > INTERVAL]:
        _last_at.pop(old, None)
    return True


def short_chat_text(text: str, you: str) -> str:
    if language_of(text) == "en":
        return "I'm not sure what you need yet 🙂 To add a listing, forward the post (text + photos) here."
    you = you or "anh/chị"
    return (f"Dạ em chưa rõ {you} cần em làm gì ạ 🙂 Muốn thêm căn, {you} chuyển tiếp "
            "tin đăng (chữ + ảnh) vào đây giúp em nhé.")


def may_answer_short(phone: str, now: float = None) -> bool:
    """Short unclassified chat has a throttle independent from off-topic chat."""
    now = time.time() if now is None else now
    last = _short_last_at.get(phone)
    if last is not None and 0 <= now - last < INTERVAL:
        return False
    _short_last_at[phone] = now
    for old in [k for k, t in _short_last_at.items() if now - t > INTERVAL]:
        _short_last_at.pop(old, None)
    return True
