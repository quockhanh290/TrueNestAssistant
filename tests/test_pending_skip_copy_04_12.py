"""PENDSKIP lượt 4 — câu chữ vi + en so NGUYÊN VĂN với tệp copy đã duyệt 04/12.

Nguồn: docs/spec/pending-question-skip-copy-2026-12-04.md (C1, C3, C3a–C3d, C4–C11, C13–C15 mới; C2, C12, BTNLOCK
dùng lại). Thiết kế: docs/spec/pending-question-skip-2026-12-04.md mục 6, D1 (C6 qua cầu) và D7 (tiếng Anh, khoá
BTNLOCK theo ngôn ngữ của câu hỏi trong sổ).

Chuỗi mong đợi CHÉP TAY từ tệp copy vào đây, không đọc từ pending_ask.COPY (so một nguồn với chính nó thì không
kiểm được gì). Biến: {you} = «anh», {You} = «Anh», {n} = 2 / 7, {post} = «Sunrise Home 6tr», {HH:MM} = 09:05.

Chạy: python -m pytest tests/test_pending_skip_copy_04_12.py --timeout=120 -q
"""
import pytest
from telegram import InlineKeyboardButton, InlineKeyboardMarkup

import bot
import db
from db import pending_asks as book
from intake import feat_intake, pending_ask
from test_pending_skip_04_12 import POST_B, _age_asks
from test_pending_skip2_04_12 import _Base2

POST = "Sunrise Home 6tr"
Q_VI = "Căn này ở quận/khu vực nào ạ?"
Q_EN = "Which district is this apartment in? Please tell me."
FIELDS_VI = "quận, phòng tắm"
FIELDS_EN = "district, bathrooms"
LINE = "• «Sunrise Home 6tr»: số căn / tầng"

# key -> (kwargs, vi, en), nguyên văn tệp copy sau khi thay biến.
EXPECTED = {
    "C1": (dict(post=POST, you="anh", question="{q}"),
           "Còn câu em hỏi về bài «Sunrise Home 6tr» lúc nãy, anh trả lời giúp em nhé:\n{q}",
           "One earlier question about «Sunrise Home 6tr» is still open:\n{q}"),
    "C3": (dict(n=2, lines=LINE, You="Anh"),
           "Còn 2 câu em hỏi trước đó chưa trả lời ạ:\n• «Sunrise Home 6tr»: số căn / tầng\n"
           "Anh bấm vào bài để trả lời, hoặc để sau, em để ở Cần xem.",
           "2 earlier questions are still open:\n• «Sunrise Home 6tr»: số căn / tầng\n"
           "Tap a post to answer, or leave them for later in To review."),
    "C3a": (dict(fields="{f}"), "còn hỏi {f}", "still asking {f}"),
    "C3b": ({}, "có phải cùng căn không", "same home or not"),
    "C3c": (dict(n=2), "2 ảnh chờ chọn bài", "2 photos waiting for a post"),
    "C3d": ({}, "số căn / tầng", "unit / floor number"),
    "C4": ({}, "⏭ Để sau", "⏭ Later"),
    "C5": ({}, "⏭ Để sau tất cả", "⏭ All later"),
    "C6": (dict(n=7), "7. Để sau (em để ở Cần xem)", "7. Later (kept in To review)"),
    "C7": ({}, "📋 Mở Cần xem", "📋 Open To review"),
    "C8": (dict(you="anh"),
           "Dạ, em để câu này ở Cần xem rồi ạ. Lúc nào rảnh anh mở Cần xem trả lời sau nhé.",
           "OK, this question is now in To review. Answer it there whenever you're free."),
    "C9": (dict(n=2, you="anh"),
           "Dạ, em để 2 câu này ở Cần xem rồi ạ. Lúc nào rảnh anh mở Cần xem trả lời sau nhé.",
           "OK, these 2 questions are now in To review. Answer them there whenever you're free."),
    "C10": (dict(post=POST),
            "📋 Câu em hỏi về bài «Sunrise Home 6tr» em để ở Cần xem rồi ạ.",
            "📋 The question about «Sunrise Home 6tr» is now in To review."),
    "C11": ({}, "Em để câu này ở Cần xem ạ.", "Moved to To review."),
    "C12": (dict(you="anh"), "Dạ ok anh, để sau cũng được ạ 😊", "OK, that can wait 😊"),
    "C13": (dict(hhmm="09:05"), "Để sau lúc 09:05", "Later · 09:05"),
    "C14": (dict(fields="{f}"), "còn hỏi: {f}", "still asking: {f}"),
    "C15": ({}, "còn hỏi số căn / tầng", "still asking unit / floor"),
}


def _fill(value, lang):
    q = Q_EN if lang == "en" else Q_VI
    f = FIELDS_EN if lang == "en" else FIELDS_VI
    return value.replace("{q}", q).replace("{f}", f) if isinstance(value, str) else value


@pytest.mark.parametrize("lang", ["vi", "en"])
@pytest.mark.parametrize("key", sorted(EXPECTED))
def test_copy_word_for_word(key, lang):
    assert key in pending_ask.COPY, f"pending_ask.COPY thiếu khoá {key} (tệp copy mục 4/5)"
    kw, vi, en = EXPECTED[key]
    kw = {k: _fill(v, lang) for k, v in kw.items()}
    got = pending_ask.text(key, lang, **kw)
    assert got == _fill(en if lang == "en" else vi, lang)


def test_c6_template_shape():
    """D1: nhãn số «Để sau» qua cầu = C6 bỏ phần số; mẫu giữ đúng «{n}. …»."""
    assert pending_ask.COPY.get("C6") == {"vi": "{n}. Để sau (em để ở Cần xem)",
                                          "en": "{n}. Later (kept in To review)"}


@pytest.mark.parametrize("lang", ["vi", "en"])
def test_c2_reused_gatefix_lead(lang, monkeypatch):
    monkeypatch.setattr(feat_intake, "get_pronoun", lambda uid: "anh")
    question = ("What is your phone number for this apartment? Please tell me." if lang == "en"
                else "Số điện thoại của anh là gì ạ?")
    want = ("Your post is saved as a draft. One earlier question is still open, please answer it:\n" + question
            if lang == "en" else
            "Em giữ bài này ở nháp rồi ạ. Còn câu em hỏi lúc nãy, anh trả lời giúp em nhé:\n" + question)
    assert feat_intake._pending_reask_text(question, 1) == want


# ---------------------------------------------------------------- BTNLOCK theo ngôn ngữ câu hỏi (D7)
class TestBtnlockLanguage(_Base2):
    async def _lock(self, question, skip_label):
        uid = self.ready_broker()
        db.update_broker(uid, pronoun="anh")
        ask = book.open_ask(uid, "field", question, ref_id="tg:aaaaaaaaaaaa", channel="telegram",
                            detail={"fields": ["district"], "post": POST})
        sent = {"kind": "send", "text": question, "markup": InlineKeyboardMarkup(
            [[InlineKeyboardButton(skip_label, callback_data=f"{pending_ask.SKIP_PREFIX}{ask}")]])}
        start = len(self.outbox)
        await self.tap(uid, f"{pending_ask.SKIP_PREFIX}{ask}", sent)
        locked = [x for x in self.outbox[start:] if x["kind"] == "markup"]
        self.assertTrue(locked, "the question was not locked")
        labels = [t for t, _d in self.buttons_of(locked[-1])]
        conf = [x["text"] for x in self.sends(start)]
        check_cb = [d for t, d in self.buttons_of(locked[-1])][0]
        q = await self.tap(uid, check_cb, sent)
        return labels, conf, q.answered

    async def test_english_question_lock_labels(self):
        labels, conf, _toast = await self._lock(Q_EN, "⏭ Later")
        self.assertIn("OK, this question is now in To review. Answer it there whenever you're free.", conf)
        self.assertEqual(labels[:2], ["✓ Later", "↩ Change"], f"D7: English lock labels; got {labels}")

    async def test_english_question_lock_toast(self):
        _labels, _conf, toast = await self._lock(Q_EN, "⏭ Later")
        self.assertIn("Already chosen", toast, f"D7: English toast; got {toast}")

    async def test_vietnamese_question_lock_texts_unchanged(self):
        labels, conf, toast = await self._lock(Q_VI, "⏭ Để sau")
        self.assertEqual(labels[:2], ["✓ Để sau", "↩ Chọn lại"], labels)
        self.assertIn("Dạ, em để câu này ở Cần xem rồi ạ. Lúc nào rảnh anh mở Cần xem trả lời sau nhé.", conf)
        self.assertIn("Đã chọn rồi", toast)


# ---------------------------------------------------------------- end-to-end: câu hỏi lại tiếng Anh qua Telegram
class TestEnglishReaskTelegram(_Base2):
    async def test_english_reask_c1_and_c4(self):
        """Câu trường thiếu luôn hỏi tiếng Việt (feat_intake._question_text), nên câu hỏi tiếng Anh trong sổ chỉ
        dựng được bằng câu số căn (sibling giữ nguyên văn câu hỏi). Giữ chỗ tin trùng thật + dòng sổ thật; bài
        mới đi đường Telegram thật."""
        uid = self.ready_broker()
        old = self.listing(uid)
        draft = self.listing(uid, status="draft")
        hold = db.create_duplicate_hold(uid, draft["id"], "listing", [old["id"]], chat_id=uid)
        question = "What is the unit or floor of this apartment? Please tell me."
        book.open_ask(uid, "sibling", question, ref_id=hold["token"], channel="telegram",
                      detail={"old_id": old["id"], "draft_id": draft["id"], "post": POST})
        _age_asks(uid, kind="sibling")
        start = len(self.outbox)
        await self.post(uid, POST_B, "mB")
        self.assertIsNotNone(self.card_index(start), [m["text"] for m in self.outbox[start:]])
        want = f"One earlier question about «{POST}» is still open:\n{question}"
        got = [m for m in self.outbox[start:] if want == (m.get("text") or "")]
        self.assertEqual(len(got), 1, f"C1 en word for word: {[m['text'] for m in self.outbox[start:]]}")
        self.assertIn("⏭ Later", [t for t, _d in self.buttons_of(got[0])])


# ---------------------------------------------------------------- 3 câu tiếng Anh Khanh duyệt thêm 04/12 (lượt 4)
HEAD_VI = "Gõ số để chọn:"
HEAD_EN = "Type a number to choose:"
ANSWERED_VI = "Câu hỏi này đã được trả lời rồi ạ ✓"
ANSWERED_EN = "This question has already been answered ✓"
TOO_LATE_VI = "Đã quá 10 phút, không thể chọn lại."
TOO_LATE_EN = "More than 10 minutes have passed, so you can't choose again."


def _bridge_text(skip_label):
    from intake import bridge_relay
    data = {"text": "question", "reply_markup": InlineKeyboardMarkup(
        [[InlineKeyboardButton(skip_label, callback_data=f"{pending_ask.SKIP_PREFIX}5")]]).to_dict()}
    _raw, options = bridge_relay.relay_content(data)
    text, _styles = bridge_relay.build_bridge_text("question", options, lang=bridge_relay.options_lang(options))
    return text


def test_bridge_number_head_english_reask():
    text = _bridge_text("⏭ Later")
    assert f"\n{HEAD_EN}\n" in text, text
    assert HEAD_VI not in text, text


def test_bridge_number_head_vietnamese_unchanged():
    text = _bridge_text("⏭ Để sau")
    assert f"\n{HEAD_VI}\n" in text, text
    assert HEAD_EN not in text, text


def test_bridge_question_text_cuts_english_head(monkeypatch):
    """feat_bridge: the question shown on a bridge answer drops the number block in both languages."""
    from intake import feat_bridge
    monkeypatch.setattr(feat_bridge.bridge_db, "latest_version",
                        lambda *a, **k: {"text": f"One earlier question\n{HEAD_EN}\n1️⃣ Later (kept in To review)"})
    fn = next(getattr(feat_bridge, n) for n in dir(feat_bridge)
              if callable(getattr(feat_bridge, n)) and (getattr(feat_bridge, n).__doc__ or "").startswith(
                  "FIX4 (29/11): the visible words of the question"))
    assert fn(1, "zalo", 9) == "One earlier question"


def test_whatsapp_strips_english_number_block():
    import importlib
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root / "whatsapp_bridge"))
    try:
        wa = importlib.import_module("bridge")
    finally:
        sys.path.remove(str(root / "whatsapp_bridge"))
    assert wa._without_number_block(f"One earlier question\n{HEAD_EN}\n1. Later") == "One earlier question"
    assert wa._without_number_block(f"Câu hỏi\n*{HEAD_VI}*\n1. Để sau") == "Câu hỏi"


def test_answered_copy_word_for_word():
    assert pending_ask.text("ANSWERED", "vi") == ANSWERED_VI
    assert pending_ask.text("ANSWERED", "en") == ANSWERED_EN


def test_too_late_word_for_word():
    assert bot._BrokerLockTexts.too_late("en") == TOO_LATE_EN
    assert bot._BrokerLockTexts.too_late(None) == TOO_LATE_VI
    assert bot._BrokerLockTexts.too_late("vi") == TOO_LATE_VI


class TestAnsweredAlertLanguage(_Base2):
    async def _closed_open_tap(self, question):
        uid = self.ready_broker()
        ask = book.open_ask(uid, "field", question, ref_id="tg:bbbbbbbbbbbb", channel="telegram",
                            detail={"fields": ["district"], "post": POST})
        book.close(ask)
        sent = {"kind": "send", "text": "x", "markup": InlineKeyboardMarkup(
            [[InlineKeyboardButton(f"«{POST}»", callback_data=f"{pending_ask.OPEN_PREFIX}{ask}")]])}
        q = await self.tap(uid, f"{pending_ask.OPEN_PREFIX}{ask}", sent)
        return q.answered

    async def test_english_question_answered_alert(self):
        answered = await self._closed_open_tap(Q_EN)
        self.assertIn(ANSWERED_EN, answered, answered)

    async def test_vietnamese_question_answered_alert(self):
        answered = await self._closed_open_tap(Q_VI)
        self.assertIn(ANSWERED_VI, answered, answered)
