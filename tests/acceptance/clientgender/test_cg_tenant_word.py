"""CLIENTGENDER: the word a message to the TENANT uses for the tenant.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Owner decision 25/10: a message sent to the tenant addresses the tenant by the
tenant's gender: male -> "anh", female -> "chị", not known -> "anh/chị".
The broker's own pronoun (db.brokers.broker_pronoun) never applies to the
tenant (E2E S12: tenant "Chị Lan" called "anh" because the broker chose "anh").
One shared function chooses the word: db.send_message.client_pronoun(client)
(spec section 6.1; the existing name, new argument).
Measured on main dce9b81 (rule R8):
  - db/send_message.py:74-77 client_pronoun(pn) returns the BROKER pronoun
    when it is anh or chị; :120 fills {pronoun} with it; :115 fills an empty
    {client} with "anh/chị".
  - feat_sendclient.py:370/382-384 (bot) and webapp/api.py:846-849 (web) pass
    utils.get_pronoun(broker) as pronoun; db/send_rules.py:171 (preview) too.
  - templates_core.py:90 fills an unnamed {client_name} with "anh/chị".
  - Probe on main: broker "anh", client "Chị Lan": bot and web both compose
    "Chào Chị Lan! Em có 1 căn phù hợp với nhu cầu của anh đây ạ:" ... "Anh ưng căn
    nào để em sắp xếp đi xem ạ? 😊" (db/send_message.py:24 greet template).
"""
import pytest

import db
from cg_harness import XF, OWNER, Harness, bot_send_message, ensure_gender_column, make_client

GREET_FIRST = "Chào {name}! Em có 1 căn phù hợp với nhu cầu của {word} đây ạ:"
# ONEHOME (owner 21/11): these cases send exactly one listing, so the approved one-listing closing line.
GREET_LAST = "{Word} thấy ưng thì em sắp xếp đi xem nhé ạ? 😊"

CASES = [  # broker pronoun, tenant gender, expected tenant word
    ("anh", "female", "chị"),
    ("chị", "male", "anh"),
    ("anh", None, "anh/chị"),
    ("chị", None, "anh/chị"),
]


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    ensure_gender_column()
    yield harness
    harness.close()


def _expect(text, name, word):
    lines = [l for l in text.splitlines() if l.strip()]
    assert lines[0] == GREET_FIRST.format(name=name, word=word), lines[0]
    cap = word[:1].upper() + word[1:]
    assert GREET_LAST.format(Word=cap) in text, text


# ------------------------------------------------------------- shared function
# Spec 6.1: the one rule is db.send_message.client_pronoun, re-pointed from the
# broker pronoun to the tenant: client_pronoun(client) with the client dict.
# The name is kept on purpose: it is already the allow-listed renter-address
# site of the PRONOUN scan (tests/acceptance/pronoun/pron_scan.py:126,
# scripts/dev/pron_check.py:29), so no scan list has to change.
def _rule():
    from db import send_message

    def call(arg):
        try:
            return send_message.client_pronoun(arg)
        except TypeError as exc:          # main's client_pronoun(pn) hashes its argument
            return f"<old signature: {exc}>"
    return call


@pytest.mark.parametrize("gender,word", [("male", "anh"), ("female", "chị")])
def test_client_pronoun_picks_word_from_tenant_gender(gender, word):
    assert _rule()({"name": "Lan", "gender": gender}) == word


def test_control_client_pronoun_none_is_anh_chi():
    assert _rule()(None) == "anh/chị"


@pytest.mark.parametrize("client", [{"name": "Lan"}, {"name": "Lan", "gender": None},
                                    {"name": "Lan", "gender": ""}, {"name": "Lan", "gender": "x"}])
def test_client_pronoun_unknown_tenant_is_anh_chi(client):
    assert _rule()(client) == "anh/chị"


@pytest.mark.parametrize("broker_word", ["anh", "chị"])
def test_client_pronoun_never_returns_the_broker_word_for_unknown_tenant(broker_word):
    # main: client_pronoun(pn) echoes the broker pronoun (db/send_message.py:77);
    # a broker word passed where the client belongs must not leak (S12).
    assert _rule()(broker_word) == "anh/chị"


# ------------------------------------------------------------- bot and web
def _param(broker_pn, gender, word):
    # every case is red on main: main uses the broker pronoun (S12)
    return pytest.param(broker_pn, gender, word, marks=XF)


@pytest.mark.parametrize("broker_pn,gender,word", [_param(*c) for c in CASES])
def test_bot_message_to_tenant_uses_tenant_gender(h, broker_pn, gender, word):
    h.broker(OWNER, pronoun=broker_pn)
    lid = h.listing()
    name = "Chị Lan" if gender != "male" else "Anh Minh"
    cid = make_client(name=name, gender=gender)
    msg = bot_send_message(h, cid, lid)
    _expect(msg, name, word)


@pytest.mark.parametrize("broker_pn,gender,word", [_param(*c) for c in CASES])
def test_web_share_message_to_tenant_uses_tenant_gender(h, broker_pn, gender, word):
    h.broker(OWNER, pronoun=broker_pn)
    lid = h.listing()
    name = "Chị Lan" if gender != "male" else "Anh Minh"
    cid = make_client(name=name, gender=gender)
    s, body = h.web("POST", "/api/share", {"listing_ids": [lid], "client_id": cid, "lang": "vi"})
    assert s == 200, body
    _expect(body["message"], name, word)


def test_web_preview_uses_tenant_gender(h):
    h.broker(OWNER, pronoun="anh")
    lid = h.listing()
    cid = make_client(name="Chị Lan", gender="female")
    s, body = h.web("POST", "/api/send/preview", {"listing_ids": [lid], "client_id": cid, "lang": "vi"})
    assert s == 200, body
    _expect(body["text"], "Chị Lan", "chị")


def test_bot_and_web_compose_the_same_tenant_message(h):
    h.broker(OWNER, pronoun="anh")
    lid = h.listing()
    cid = make_client(name="Chị Lan", gender="female")
    bot_msg = bot_send_message(h, cid, lid).split("\n\n<i>")[0]
    s, body = h.web("POST", "/api/share", {"listing_ids": [lid], "client_id": cid, "lang": "vi"})
    assert s == 200, body
    assert "nhu cầu của chị" in bot_msg, bot_msg
    assert bot_msg == body["message"]


def test_control_unset_broker_unknown_tenant_says_anh_chi(h):
    # REQSPECS-CLEAN (owner 23/10): unknown -> "anh/chị", never "bạn" in greet
    with __import__("contextlib").closing(db.connect()) as conn:
        conn.execute("UPDATE brokers SET pronoun=NULL WHERE user_id=?", (OWNER,))
        conn.commit()
    lid = h.listing()
    cid = make_client(name="Chị Lan", gender=None)
    s, body = h.web("POST", "/api/share", {"listing_ids": [lid], "client_id": cid, "lang": "vi"})
    assert s == 200, body
    _expect(body["message"], "Chị Lan", "anh/chị")


def test_control_english_message_has_no_vietnamese_word(h):
    lid = h.listing()
    cid = make_client(name="Chị Lan", gender="female")
    s, body = h.web("POST", "/api/share", {"listing_ids": [lid], "client_id": cid, "lang": "en"})
    assert s == 200, body
    assert "chị " not in body["message"] and "anh/chị" not in body["message"], body["message"]


# ------------------------------------------------------------- message templates
def test_template_for_unnamed_female_tenant_says_chi(h):
    cid = db.create_client(OWNER, name="", phone="0905888999", status="new",
                           requirements={"bedrooms": 2.0})
    from cg_harness import set_gender
    set_gender(cid, "female")
    s, body = h.web("GET", f"/api/templates?client_id={cid}")
    assert s == 200, body
    chao = [i for i in body["items"] if i["key"] == "chao"][0]
    # templates_core.py:11 "Chào {client_name}! Em là {broker_name}, ..."
    assert chao["filled"].startswith("Chào chị! Em là "), chao["filled"]
    assert "anh/chị" not in chao["filled"], chao["filled"]


def test_control_template_for_named_tenant_keeps_name(h):
    cid = make_client(name="Chị Lan", gender="female")
    s, body = h.web("GET", f"/api/templates?client_id={cid}")
    assert s == 200, body
    chao = [i for i in body["items"] if i["key"] == "chao"][0]
    assert chao["filled"].startswith("Chào Chị Lan! Em là "), chao["filled"]


# ------------------------------------------------------------- nameless short / viewing (Q5 = B)
# Owner Q5 = B (25/10): the Vietnamese "short" and "viewing" templates for a
# tenant WITHOUT a name address the tenant by gender like every other renter
# message (anh / chị / anh/chị), not "bạn". Main: db/send_message.py:52 and :59
# NO_NAME_TEMPLATES "Chào bạn! Em gửi bạn {count} căn nhé" (gap R5N7 of MULTI).
NAMELESS = {
    "short": ("Chào {w}! Em gửi {w} 1 căn nhé:", "{W} xem rồi nhắn em nha!"),
    "viewing": ("Chào {w}! Em gửi lại {w} 1 căn mình đã trao đổi:",
                # ONEHOME (owner 21/11): one listing, no "căn nào"
                "{W} muốn đi xem hôm nào giờ nào tiện thì báo em để em hẹn chủ nhà nhé. 📅"),
}


def _nameless_client(gender):
    cid = db.create_client(OWNER, name="", phone="0905888777", status="new",
                           requirements={"bedrooms": 2.0, "district": "Sơn Trà",
                                         "max_price": 12_000_000.0})
    if gender is not None:
        from cg_harness import set_gender
        set_gender(cid, gender)
    return cid


@pytest.mark.parametrize("key", ["short", "viewing"])
@pytest.mark.parametrize("broker_pn,gender,word", CASES)
def test_nameless_template_addresses_tenant_by_gender(h, key, broker_pn, gender, word):
    h.broker(OWNER, pronoun=broker_pn)
    lid = h.listing()
    cid = _nameless_client(gender)
    s, body = h.web("POST", "/api/share", {"listing_ids": [lid], "client_id": cid,
                                           "lang": "vi", "template": key})
    assert s == 200, body
    lines = [l for l in body["message"].splitlines() if l.strip()]
    first, last = NAMELESS[key]
    cap = word[:1].upper() + word[1:]
    assert lines[0] == first.format(w=word), lines[0]
    assert lines[-1] == last.format(W=cap), lines[-1]
    assert "bạn" not in body["message"].lower(), body["message"]


def test_nameless_shared_filler_with_no_client_says_anh_chi():
    # fill_template is the one filler of bot and web (spec 6.2); no client = unknown
    from db import send_message
    listing = [{"id": "1", "parsed": {"price_vnd": 9_000_000, "bedrooms": 2, "district": "Sơn Trà"}}]
    text = send_message.fill_template("short", "vi", None, listing, "chị", {"url": "", "compare_url": ""})
    lines = [l for l in text.splitlines() if l.strip()]
    assert lines[0] == "Chào anh/chị! Em gửi anh/chị 1 căn nhé:", lines[0]
    assert lines[-1] == "Anh/chị xem rồi nhắn em nha!", lines[-1]


def test_control_nameless_english_short_unchanged(h):
    lid = h.listing()
    cid = _nameless_client("female")
    s, body = h.web("POST", "/api/share", {"listing_ids": [lid], "client_id": cid,
                                           "lang": "en", "template": "short"})
    assert s == 200, body
    assert body["message"].splitlines()[0] == "Hi! I am sending you 1 property:", body["message"]
