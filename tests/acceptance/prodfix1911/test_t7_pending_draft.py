"""Viec 7 (K6, RB-34): khach dang soan do yeu cau -> /my va /start deu bao con mot yeu cau soan do,
kem 2 nut "Lam tiep" / "Bo nhap" (5 ngon ngu, en truoc)."""
from cb_harness import data_with, datas

PARTIAL = "Cần thuê căn 2 phòng ngủ ở Sơn Trà"      # chua co ngan sach -> nhap dung o buoc budget


def _draft(env, uid):
    env.say(uid, PARTIAL)
    d = env.draft(uid)
    assert d and d["step"] == "budget", d
    return d


def test_texts_in_five_languages():
    from renter import renter_text
    assert renter_text.get("draft_pending", "en") == "You have an unfinished request. Continue it or discard it?"
    assert renter_text.get("btn_draft_continue", "en") == "Continue"
    assert renter_text.get("btn_draft_discard", "en") == "Discard draft"
    for kind in ("draft_pending", "btn_draft_continue", "btn_draft_discard"):
        assert len({renter_text.get(kind, lang) for lang in ("en", "vi", "ru", "zh", "ko")}) == 5, kind


def test_my_reports_the_draft_with_two_buttons(env):
    from renter import renter_text
    uid = 775001
    d = _draft(env, uid)
    out = env.cmd(uid, "my")
    assert out[-1]["text"] == renter_text.get("draft_pending", "vi"), out
    assert renter_text.get("none_open", "vi") not in [o["text"] for o in out]
    assert datas(out, "rb:df:") == [f"rb:df:{d['token']}:go", f"rb:df:{d['token']}:x"]


def test_start_reports_the_draft_and_keeps_it(env):
    from renter import renter_text
    uid = 775002
    d = _draft(env, uid)
    out = env.cmd(uid, "start")
    assert out[-1]["text"] == renter_text.get("draft_pending", "vi"), out
    assert env.draft(uid)["parsed_fields"] == d["parsed_fields"] and env.draft(uid)["step"] == "budget"


def test_continue_shows_the_step_where_it_stopped(env):
    from renter import renter_text
    uid = 775003
    _draft(env, uid)
    out = env.cmd(uid, "my")
    go = data_with(out, "rb:df:")
    step = env.tap(uid, go)
    # TGFIX 07/12: bước ngân sách của tin gõ dùng câu mới 07/12 (understood_prefix + ask_budget_missing, Khanh duyệt)
    assert renter_text.get("ask_budget_missing", "vi") in step[-1]["text"], step
    assert step[-1]["text"].startswith(renter_text.get("understood_prefix", "vi", fields="").split("{")[0].rstrip(". ")), step
    assert datas(step, "rb:bud:"), step                                  # nút ngân sách của đúng bước
    assert env.draft(uid)["step"] == "budget"


def test_discard_deletes_the_draft(env):
    from renter import renter_text
    uid = 775004
    _draft(env, uid)
    out = env.cmd(uid, "start")
    discard = [x for x in datas(out, "rb:df:") if x.endswith(":x")][0]
    done = env.tap(uid, discard)
    assert env.draft(uid) is None
    assert done[-1]["text"].startswith(renter_text.get("cancelled_draft", "vi"))
    assert env.tap(uid, discard) == [] and env.last_answers, "bam lai nut cu phai bao het hieu luc"


def test_start_without_a_draft_unchanged(env):
    from renter import renter_text
    out = env.cmd(775005, "start")
    assert out[-1]["text"] == renter_text.get("greeting", "vi")
