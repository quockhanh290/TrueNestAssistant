"""GROUPGATE (Khanh 05/12): every new sentence of the test-group gate, vi + en, in this one place.

NOT YET APPROVED: the wording waits for Khanh (review-05-12/groupgate-cau-cho-duyet.md).
Address rules: the bot calls itself «em»; the broker address comes only from db.brokers.broker_pronoun (its owner, with the unchosen fallback);
the mini app sentences carry no address word at all.
No sentence carries an address word or the link itself (the link is always a button).
"""

TEXTS = {
    # Bot, private chat (message / command / photo / forward), Zalo/WA post (answered on Telegram), broker-group
    # post (answered privately). One short line; the invite link rides on the JOIN_BUTTON inline button.
    "BOT_REFUSE": {
        "vi": "TrueNest đang mở thử cho môi giới trong nhóm thử nghiệm ạ.",
        "en": "TrueNest is open only to agents in the test group for now.",
    },
    # Same, when the admin has not entered an invite link (no button then).
    "BOT_REFUSE_NO_LINK": {
        "vi": "TrueNest đang mở thử cho môi giới trong nhóm thử nghiệm. Liên hệ TrueNest để xin vào nhóm ạ.",
        "en": "TrueNest is open only to agents in the test group for now. Contact TrueNest to join.",
    },
    # The one button (bot inline button, mini app bottom button, landing bottom block): opens the invite link.
    "JOIN_BUTTON": {
        "vi": "Tham gia nhóm thử nghiệm",
        "en": "Join the test group",
    },
    # Bot: a pressed button (Telegram shows it as a short pop-up, at most 200 characters).
    "CALLBACK_REFUSE": {
        "vi": "TrueNest đang mở thử cho môi giới trong nhóm thử nghiệm.",
        "en": "TrueNest is open only to agents in the test group.",
    },
    # Inline mode @bot: the button above the (empty) result list, at most 64 characters.
    "INLINE_BUTTON": {
        "vi": "Chỉ môi giới trong nhóm thử nghiệm dùng được",
        "en": "Only agents in the test group can use this",
    },
    # Mini app screen /groupgate: title + one line; the bottom button is JOIN_BUTTON.
    "APP_TITLE": {
        "vi": "TrueNest đang mở thử",
        "en": "TrueNest is in a closed test",
    },
    "APP_REFUSE": {
        "vi": "TrueNest đang mở thử cho môi giới trong nhóm thử nghiệm.",
        "en": "TrueNest is open only to agents in the test group for now.",
    },
    "APP_REFUSE_NO_LINK": {
        "vi": "TrueNest đang mở thử cho môi giới trong nhóm thử nghiệm. Liên hệ TrueNest để xin vào nhóm.",
        "en": "TrueNest is open only to agents in the test group for now. Contact TrueNest to join.",
    },
    # Landing (ui/mock-landing-2026-11-29/v8/web, block #mg-tham-gia at the bottom of 3 pages): the static HTML
    # repeats these words (tests/test_groupgate_05_12.py keeps them equal); the button is JOIN_BUTTON.
    "LANDING_TEXT": {
        "vi": "TrueNest đang mở thử cho môi giới trong nhóm thử nghiệm.",
        "en": "TrueNest is open only to agents in the test group for now.",
    },
    "LANDING_NO_LINK": {
        "vi": "Liên hệ TrueNest để xin vào nhóm.",
        "en": "Contact TrueNest to join.",
    },
    # Khanh duyệt 08/12 (nguyên văn, chỉ tiếng Việt): private message when a broker joins the test group.
    # {Pn} = the broker's address capitalised, {pn} lower case («bạn» when no pronoun is chosen); Khanh's {Bạn}/{bạn}. One button.
    "JOIN_WELCOME": {
        "vi": "TrueNest đã mở cho {pn} rồi ạ. {Pn} bấm «Bắt đầu» để em hướng dẫn đăng căn đầu tiên nhé.",
    },
    "JOIN_START_BUTTON": {"vi": "Bắt đầu"},
    # Ops bot, once per process: the switch is on but no group id was entered, so every broker is blocked.
    "OPS_NO_GROUP": {
        "vi": "GROUPGATE: công tắc «Chỉ môi giới trong nhóm thử nghiệm» đang bật nhưng chưa nhập mã nhóm, "
              "nên mọi môi giới (trừ admin và tài khoản thử) đang bị chặn. "
              "Vào Quản trị › Môi giới để nhập mã nhóm, hoặc tắt công tắc.",
        "en": "GROUPGATE: the test-group switch is on but no group id is set, so every broker is blocked.",
    },
    # Admin settings page (db/settings.py reads these).
    "SET_ENABLED_LABEL": {"vi": "Chỉ môi giới trong nhóm thử nghiệm", "en": "Test-group brokers only"},
    "SET_ENABLED_HELP": {
        "vi": "Bật: chỉ thành viên nhóm Telegram thử nghiệm (mã nhóm bên dưới) dùng được bot môi giới và mini app. "
              "Bật mà chưa nhập mã nhóm thì chặn mọi môi giới. Admin và tài khoản thử luôn dùng được. "
              "Khách thuê không bị ảnh hưởng.",
        "en": "On: only members of the Telegram test group can use the broker bot and mini app.",
    },
    "SET_CHAT_LABEL": {"vi": "Mã nhóm thử nghiệm", "en": "Test group id"},
    "SET_CHAT_HELP": {
        "vi": "Mã chat của nhóm Telegram (số âm, thường bắt đầu bằng -100). Bot môi giới phải là quản trị viên nhóm.",
        "en": "The Telegram group chat id (negative, usually starting with -100). The broker bot must be an admin.",
    },
    "SET_LINK_LABEL": {"vi": "Link mời nhóm thử nghiệm", "en": "Test group invite link"},
    "SET_LINK_HELP": {
        "vi": "Tuỳ chọn. Link t.me gửi kèm câu báo cho môi giới chưa ở trong nhóm.",
        "en": "Optional. The t.me link sent with the notice to brokers outside the group.",
    },
}


def text(key, lang="vi", **values):
    lang = "en" if lang == "en" else "vi"
    out = TEXTS[key][lang]
    for name, value in values.items():
        out = out.replace("{" + name + "}", str(value))
    return out
