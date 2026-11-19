"""Viec 6 (tgweb-run loi 6): /cancel huy nhap -> bong bong nhap cu khong con ban phim nut
(edit_message_reply_markup), loi Telegram thi bo qua."""
import cb_harness
from cb_harness import FULL_VI, FakeBot, data_with


class _RecordingBot(FakeBot):
    calls = []
    fail = False

    async def edit_message_reply_markup(self, chat_id=None, message_id=None, reply_markup=None, **_k):
        _RecordingBot.calls.append((chat_id, message_id, reply_markup))
        if _RecordingBot.fail:
            from telegram.error import BadRequest
            raise BadRequest("message to edit not found")


def _setup(monkeypatch, fail=False):
    _RecordingBot.calls = []
    _RecordingBot.fail = fail
    monkeypatch.setattr(cb_harness, "FakeBot", _RecordingBot)


def test_cancel_removes_the_draft_bubble_keyboard(env, monkeypatch):
    from renter import renter_text
    _setup(monkeypatch)
    uid = 774001
    out = env.say(uid, FULL_VI)
    assert data_with(out, "rb:ok:"), "khoi dau: nhap phai toi buoc xac nhan"
    done = env.cmd(uid, "cancel")
    assert done[-1]["text"] == renter_text.get("cancelled_draft", "vi")
    assert _RecordingBot.calls == [(uid, 1, None)], _RecordingBot.calls


def test_telegram_error_is_ignored(env, monkeypatch):
    from renter import renter_text
    _setup(monkeypatch, fail=True)
    uid = 774002
    env.say(uid, FULL_VI)
    done = env.cmd(uid, "cancel")
    assert done[-1]["text"] == renter_text.get("cancelled_draft", "vi")
    assert len(_RecordingBot.calls) == 1


def test_cancel_without_draft_touches_nothing(env, monkeypatch):
    _setup(monkeypatch)
    env.cmd(774003, "cancel")
    assert _RecordingBot.calls == []
