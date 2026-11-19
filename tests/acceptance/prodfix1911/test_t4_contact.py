"""Viec 4 (RB-09): khach chia se danh ba cua chinh minh -> so duoc ghi va bot tra 1 cau xac nhan ngan."""
import types

from cb_harness import FakeChat, FakeMessage, FakeUpdate, FakeUser


def _share(env, uid, owner, code="vi"):
    user, chat = FakeUser(uid, code), FakeChat(uid)
    msg = FakeMessage(env, chat, user, text=None)
    msg.contact = types.SimpleNamespace(phone_number="0912345678", user_id=owner)
    return env._run("on_contact", FakeUpdate(user, chat, message=msg))


def test_own_contact_is_saved_and_confirmed_once(env):
    from renter import renter_text
    out = _share(env, 773001, 773001, code="en")
    assert [o["text"] for o in out] == [renter_text.get("contact_saved", "en")]
    assert env.q("SELECT phone FROM renter_contact_share WHERE renter_telegram_id=?", 773001)


def test_someone_elses_contact_stays_silent_and_unsaved(env):
    out = _share(env, 773002, 999)
    assert out == []
    assert not env.q("SELECT 1 FROM renter_contact_share WHERE renter_telegram_id=?", 773002)


def test_contact_saved_text_in_five_languages():
    from renter import renter_text
    assert renter_text.get("contact_saved", "en") == "Thanks, your number is saved."
    assert len({renter_text.get("contact_saved", lang) for lang in ("en", "vi", "ru", "zh", "ko")}) == 5
