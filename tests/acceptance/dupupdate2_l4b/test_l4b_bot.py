"""DUPUPDATE2-L4b acceptance, bot layer: the "Chọn trường…" button on the duplicate question (Opus, written before the code, 19/11/2026).

Owner decision (Khanh 19/11, L4b), data and harness: see test_l4b_server.py (same REAL Nhà Tốt pairs, own
temporary SQLite per test). Never import this file outside pytest.
"""
import asyncio  # noqa: F401
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from test_l4b_server import (ADS, BROKER, PAIR_D, app, pv_of, question, sec, seed,  # noqa: E402,F401
                             world)

# ================================================================= 2. bot button "Chọn trường…"
class _Sent:
    def __init__(self, n):
        self.message_id = n


class _Bot:
    def __init__(self):
        self.sent = []

    async def send_message(self, chat_id, text, **kw):
        self.sent.append({"chat_id": chat_id, "text": text, "markup": kw.get("reply_markup")})
        return _Sent(1000 + len(self.sent))


def _buttons(markup):
    return [b for row in (markup.inline_keyboard if markup else []) for b in row]


def _assert_pick_button(markup, token, old_id):
    from tgkit.keyboard_policy import assert_capped, labels_overflow
    pick = [b for b in _buttons(markup) if "Chọn trường" in (b.text or "")]
    assert len(pick) == 1, [b.text for b in _buttons(markup)]
    btn = pick[0]
    assert btn.web_app and btn.web_app.url, "nút phải mở mini app"
    from core import config  # V3CUT 27/11: tiền tố theo công tắc WEBAPP_UI, không cứng /v2
    ui = config.WEBAPP_UI if config.WEBAPP_UI in ("v2", "v3") else "v2"
    assert re.search(r"/" + ui + r"/dupupdate/" + re.escape(token) + r"(/|$)", btn.web_app.url), btn.web_app.url
    assert not labels_overflow(markup.inline_keyboard), [b.text for b in _buttons(markup)]
    assert_capped(markup)


def test_2_notice_has_pick_fields_button_to_the_screen(app):
    from db import listing_dupupdate as dupupdate
    from intake import feat_intake
    old_id, _new, token = question(app, PAIR_D)
    bot = _Bot()
    asyncio.run(feat_intake.send_duplicate_notice(bot, BROKER, dupupdate.get_duplicate_hold(BROKER, token)))
    markup = bot.sent[0]["markup"]
    labels = [b.text for b in _buttons(markup)]
    assert any("Cập nhật tất cả" in t for t in labels) and any("Vẫn tạo mới" in t for t in labels) \
        and any("Xem tin cũ" in t for t in labels), labels
    _assert_pick_button(markup, token, old_id)


def test_2b_chat_question_keyboard_has_pick_fields_button(app):
    from intake import feat_intake
    old_id, _new, token = question(app, PAIR_D)
    markup = feat_intake._duplicate_keyboard({"token": token, "uid": BROKER}, [app.db.get_listing(old_id)])
    _assert_pick_button(markup, token, old_id)


def test_2c_pick_button_fits_with_three_old_homes(app):
    from intake import feat_intake
    old_id, _new, token = question(app, PAIR_D)
    olds = [app.db.get_listing(old_id)] + [app.db.get_listing(seed(app, PAIR_D[0], f"x{i}")) for i in range(2)]
    markup = feat_intake._duplicate_keyboard({"token": token, "uid": BROKER}, olds)
    _assert_pick_button(markup, token, old_id)
