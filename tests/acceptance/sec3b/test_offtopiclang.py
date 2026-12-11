"""OFFTOPICLANG (Khanh 16/11): the off-topic redirect follows the language of the text the broker typed; the Telegram
app language only when the text gives no sign (plain ASCII); Vietnamese last.
Khanh 11/12: the Telegram language_code is no longer read; text -> ui_lang (default vi) -> vi.

Seen on staging 16/11: a Vietnamese broker whose Telegram Web is in English typed Vietnamese off-topic texts and got
this one sentence in English in an otherwise all-Vietnamese chat.
"""
import pytest

from sec3b_harness import bot_world, need
from pron_harness import run


@pytest.mark.parametrize("code,text,lang", [
    ("en", "thời tiết hôm nay thế nào", "vi"),                    # the staging case
    ("en", "viết code python giúp em", "vi"),
    ("en-US", "dịch giúp anh hợp đồng này sang tiếng Anh", "vi"),
    ("vi", "Какая сегодня погода?", "ru"),
    ("vi", "오늘 날씨 어때요?", "ko"),
    ("en", "今天天气怎么样？", "zh"),
    ("en", "bitcoin", "vi"),                                        # Khanh 11/12: no sign -> app language (default vi), not Telegram
    ("ru", "bitcoin", "vi"),
    (None, "bitcoin", "vi"),
])
def test_redirect_follows_the_text_then_the_telegram_language(monkeypatch, tmp_path, code, text, lang):
    redirect_text = need("moderation.broker_offtopic", "redirect_text")
    is_offtopic = need("moderation.broker_offtopic", "is_offtopic")
    assert is_offtopic(text) is True, "the sample must take the off-topic door"
    uid = 7811
    h = bot_world(monkeypatch, tmp_path, langs={uid: code})
    h.broker(uid, "anh")

    async def go():
        since = len(h.outbox)
        await h.text(uid, text)
        got = h.to(uid, since)
        assert len(got) == 1, [m["text"][:80] for m in got]
        assert got[0]["text"] == redirect_text(lang), got[0]["text"]
    run(go())
    h.close()
