"""Viec 3 (RB-05): khach chua chon ngon ngu (Telegram khong cho ma ngon ngu ho tro) go chu vo nghia ->
hoi chon ngon ngu nhu luc /start, khong hien menu tieng Anh."""
from cb_harness import datas


def test_junk_before_any_language_choice_asks_the_language(env):
    from renter import renter_text
    uid = 772001
    first = env.cmd(uid, "start", code=None)
    assert datas(first, "rb:lang:"), "khoi dau: /start voi ma ngon ngu None phai hoi ngon ngu"
    out = env.say(uid, "asdf qwer zxcv", code=None)
    assert out and renter_text.get("choose_lang", "en") in out[-1]["text"], out
    assert "junk_redirect" not in out[-1]["text"]
    assert renter_text.get("junk_redirect", "en") not in out[-1]["text"]
    assert len(datas(out, "rb:lang:")) == 5
    assert not datas(out, "rb:mode:"), "van hien menu chon cach tao yeu cau"
    assert env.draft(uid)["step"] == "lang"


def test_after_choosing_a_language_junk_keeps_the_old_menu(env):
    from renter import renter_text
    uid = 772002
    env.cmd(uid, "start", code=None)
    token = env.draft(uid)["token"]
    env.tap(uid, f"rb:lang:{token}:en", code=None)
    out = env.say(uid, "asdf qwer zxcv", code=None)
    assert renter_text.get("junk_redirect", "en") in out[-1]["text"], out
