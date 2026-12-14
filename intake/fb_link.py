"""FBLINK 12/12 (Khanh duyet truoc): moi gioi gui vao bot mot tin chi co link Facebook (khong chu mo ta can).

Bot KHONG tai link: Facebook chan khi chua dang nhap va tai cung trai dieu khoan cua ho. Bot xin moi gioi mo bai,
sao chep chu roi dan vao day, khong goi AI. Tin co link kem du chu mo ta can (so, gia, dia chi...) di duong cu.
"""
import re

from core.broker_lang import broker_lang
from core.utils import get_pronoun

# facebook.com, fb.com, fb.me, fb.watch (kem www./m./web./l./mbasic./... va duong dan), co hoac khong co https://
_FB_URL = re.compile(
    r"(?:https?://)?(?:[a-z0-9-]+\.)*(?:facebook\.com|fb\.com|fb\.me|fb\.watch)(?![a-z0-9.-]*[a-z0-9])(?:[/?#]\S*)?",
    re.IGNORECASE)
_MAX_LEFTOVER_WORDS = 5

TEXT_VI = ("Em chưa mở được link Facebook. {Pn} mở bài, bấm sao chép chữ rồi dán vào đây giúp em, "
           "kèm ảnh nếu có nhé.")
TEXT_EN = ("I can't open Facebook links. Please open the post, copy its text and paste it here, "
           "with photos if you have them.")


def is_link_only(text):
    """True when `text` has a facebook.com / fb.com / fb.me / fb.watch link and nothing that describes a listing:
    at most a few plain words, no digit (price, phone, area, floor...)."""
    text = str(text or "")
    if not _FB_URL.search(text):
        return False
    rest = _FB_URL.sub(" ", text)
    if re.search(r"\d", rest) or re.search(r"https?://|www\.", rest, re.IGNORECASE):
        return False
    return len(re.findall(r"\w+", rest)) <= _MAX_LEFTOVER_WORDS


def reply_text(uid):
    if broker_lang(uid) == "en":
        return TEXT_EN
    pn = get_pronoun(uid)
    return TEXT_VI.format(Pn=pn[:1].upper() + pn[1:])


async def handle(update, uid, text):
    """Answer at once; True when the text was a link-only Facebook message (the caller stops there)."""
    if not is_link_only(text):
        return False
    await update.message.reply_text(reply_text(uid))
    return True
