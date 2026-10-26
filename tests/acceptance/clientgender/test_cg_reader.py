"""CLIENTGENDER: the gender guess on a pasted lead, bot = web.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Owner decision 25/10: on a pasted lead the gender is guessed from the prefix
"anh X" / "chị X"; the broker can change it on the confirm screen. The guess
goes through the one shared reader db.client_rules.read_client_requirements
(db/client_rules.py:300), which serves the bot paste
(feat_clients.parse_client_freetext, feat_clients.py:297-314), the bot edit
(db.client_rules.merge_requirements, db/client_rules.py:431) and the web parse
(POST /api/clients/parse -> webapp/api_clients_deals.py:34 parse_client_freetext).
The reader puts "gender": "male" | "female" in the requirements dict only when
it reads one (spec section 3).  Rule R17: as many must-stay-empty probes as
must-read probes; an empty field beats a false value.
Measured on main dce9b81: POST /api/clients/parse for PASTE_FEMALE returns
fields.requirements without any "gender" key; the bot confirm screen
(feat_clients.py:360 _paste_confirm_text) has no gender line.
"""
import pytest

import db
from cg_harness import (XF, OWNER, PASTE_FEMALE, PASTE_MALE, Harness, bot_paste,
                        ensure_gender_column, find_button, gender_of, newest_client, texts)

MUST_READ = [
    ("chị Lan 0905123456 cần 2PN Sơn Trà dưới 12tr", "female"),
    ("Anh Minh 0905111222 tìm studio Hải Châu 6tr", "male"),
    ("0905123456 chị Hương cần 1PN Ngũ Hành Sơn", "female"),
    ("Khách là anh Tuấn, 0905333444, cần 2PN Sơn Trà 10tr", "male"),
    ("CHỊ Thảo 0905666777 cần căn hộ 1PN dưới 8tr", "female"),
]
MUST_STAY_EMPTY = [
    "anh chị cần căn 2PN Sơn Trà 0905123456",          # "anh chị" = a couple / unknown
    "chị gái tôi cần 1PN Hải Châu 0905123456",          # "chị gái" is not a name
    "anh Minh và chị Lan cần 2PN 0905123456",           # two genders -> unknown
    "Anh/chị Lan cần 2PN Sơn Trà 0905123456",           # the slash form is the unknown word
    "em Hoa 0905123456 cần 1PN",                        # only anh / chị are read
    "Lan 0905123456 cần 2PN gần chỗ anh làm",           # "anh làm": not a prefix + name
]


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    ensure_gender_column()
    yield harness
    harness.close()


def _web_gender(h, text):
    s, body = h.web("POST", "/api/clients/parse", {"text": text})
    assert s == 200, body
    return ((body.get("fields") or {}).get("requirements") or {}).get("gender")


# ------------------------------------------------------------- shared reader
@pytest.mark.parametrize("text,gender", MUST_READ)
def test_web_parse_reads_gender_from_anh_chi_prefix(h, text, gender):
    assert _web_gender(h, text) == gender


@pytest.mark.parametrize("text", MUST_STAY_EMPTY)
def test_web_parse_leaves_gender_empty_without_a_clear_prefix(h, text):
    # control on main (no gender at all) and a must-stay-empty probe after the change
    assert _web_gender(h, text) is None


def test_shared_reader_returns_gender_key():
    from db import client_rules
    assert client_rules.read_client_requirements(PASTE_FEMALE).get("gender") == "female"
    assert "gender" not in client_rules.read_client_requirements("anh chị cần căn 2PN Sơn Trà")


# ------------------------------------------------------------- bot paste
def test_bot_paste_confirm_shows_guessed_gender(h):
    out = bot_paste(h, PASTE_FEMALE)
    confirm = [t for t in texts(out) if "Em bóc được như này" in t]
    assert confirm, texts(out)
    # spec 4.1: line "🚻 Giới tính: <b>Nữ</b>" right after the name line
    assert "🚻 Giới tính: <b>Nữ</b>" in confirm[-1], confirm[-1]


def test_bot_paste_confirm_shows_unknown_gender(h):
    out = bot_paste(h, "anh chị cần căn 2PN Sơn Trà 0905123456")
    confirm = [t for t in texts(out) if "Em bóc được như này" in t]
    assert confirm, texts(out)
    assert "🚻 Giới tính: <b>(chưa rõ)</b>" in confirm[-1], confirm[-1]


def test_bot_paste_saves_guessed_gender(h):
    bot_paste(h, PASTE_MALE)
    h.tap(OWNER, "clients:pasteok")
    cid = newest_client()
    assert cid, "setup: the bot paste saved no client"
    assert gender_of(cid) == "male"


def test_bot_paste_fix_changes_guessed_gender_before_saving(h):
    bot_paste(h, PASTE_FEMALE)
    out = h.tap(OWNER, "clients:pastefix")
    b = find_button(out, "Giới tính")
    if b is None:                      # the field may sit on page 2 of the picker (R16)
        out = h.tap(OWNER, "clients:fixpage:1")
        b = find_button(out, "Giới tính")
    assert b is not None, f"no Giới tính button in the fix picker: {texts(out)}"
    assert b.callback_data == "clients:fix:gender", b.callback_data
    out = h.tap(OWNER, "clients:fix:gender")
    nam = find_button(out, "Nam")
    assert nam is not None and nam.callback_data == "clients:fixval:gender:male", texts(out)
    out = h.tap(OWNER, "clients:fixval:gender:male")
    assert any("🚻 Giới tính: <b>Nam</b>" in t for t in texts(out)), texts(out)
    h.tap(OWNER, "clients:pasteok")
    assert gender_of(newest_client()) == "male"


def test_bot_paste_fix_can_clear_gender(h):
    bot_paste(h, PASTE_FEMALE)
    h.tap(OWNER, "clients:pastefix")
    h.tap(OWNER, "clients:fix:gender")
    out = h.tap(OWNER, "clients:fixval:gender:none")
    assert any("🚻 Giới tính: <b>(chưa rõ)</b>" in t for t in texts(out)), texts(out)
    h.tap(OWNER, "clients:pasteok")
    assert gender_of(newest_client()) is None


def test_control_bot_paste_still_saves_client(h):
    bot_paste(h, PASTE_FEMALE)
    h.tap(OWNER, "clients:pasteok")
    cid = newest_client()
    assert cid and db.get_client(cid)["name"] == "Chị Lan"


# ------------------------------------------------------------- bot = web
@pytest.mark.parametrize("text", [pytest.param(MUST_READ[0][0], marks=XF),
                                  pytest.param(MUST_READ[1][0], marks=XF),
                                  MUST_STAY_EMPTY[0]])            # control: empty on both
def test_bot_paste_and_web_parse_agree_on_gender(h, text):
    web = _web_gender(h, text)
    bot_paste(h, text)
    h.tap(OWNER, "clients:pasteok")
    cid = newest_client()
    assert cid, "setup: the bot paste saved no client"
    assert gender_of(cid) == web
    assert web == dict(MUST_READ).get(text), f"web parse read {web!r}"


# ------------------------------------------------------------- bot edit of needs
def test_bot_requirement_edit_fills_unknown_gender(h):
    cid = db.create_client(OWNER, name="Lan", phone="0905000111", status="new",
                           requirements={"bedrooms": 2.0})
    h.tap(OWNER, f"client:editfield:{cid}:requirements")
    h.text(OWNER, "chị Lan giờ cần 3PN Sơn Trà dưới 15tr")
    assert db.get_client(cid)["bedrooms"] == 3, "setup: the requirement edit did not save"
    assert gender_of(cid) == "female"
