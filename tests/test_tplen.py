"""TPLEN acceptance: English versions of the 8 built-in message templates.

Spec: .coord/tplen/spec.md. Approved English wording: .coord/tplen/approved-en.md
(owner 08/11). Default language (owner 08/11, option A): the client's saved language via
send_rules.send_language; en/ko/zh/ru -> en; no client or none saved -> vi;
an explicit lang always wins; the VI/EN switch is always offered.
"""
import asyncio
import html
import re
import unicodedata

import pytest

from core import config
import db
from listings import feat_templates
from listings import templates_core
from webapp import api_templates


KEYS = ["chao", "baogia", "hen", "thuongluong", "sauxem", "chot", "dathue", "imlang"]

# Approved English texts (approved-en.md; hen = "EN (chot)", chot = passport only),
# filled with: broker Khanh, client Minh, 2-bedroom apartment in Son Tra, 12M VND.
EXPECTED_EN = {
    "chao": "Hi Minh! I'm Khanh, a rental agent in Da Nang. What kind of place are you looking for? Could you tell me the number of bedrooms, the area and your approximate budget so I can shortlist suitable apartments?",
    "baogia": "The 2-bedroom apartment in Son Tra is VND 12M/month. When would you like to view it, Minh? I'll arrange it with the landlord.",
    "hen": "Could I show you the apartment in Son Tra at [time] on [date], Minh? If that time isn't convenient, please let me know another time.",
    "thuongluong": "The landlord's current price is VND 12M/month. I'll talk to the landlord to try for a better rate for you, Minh, and let you know as soon as I hear back.",
    "sauxem": "How did you find the 2-bedroom apartment in Son Tra you viewed the other day, Minh? If anything wasn't quite right, let me know and I'll look for something closer to what you want.",
    "chot": "To hold the 2-bedroom apartment in Son Tra at VND 12M/month, please pay a deposit of [deposit amount] and tell me your expected move-in date, Minh. On the day we sign the contract, please bring your passport.",
    "dathue": "I'm sorry Minh, the 2-bedroom apartment in Son Tra has just been rented. I have a few similar ones - shall I send them over for you to look at?",
    "imlang": "Hi Minh, are you still looking for a place? If your needs have changed (area, budget, move-in date), message me and I'll find you new options.",
}

# The current Vietnamese output (TPLFIX a7eb968) must not move.
EXPECTED_VI = {
    "chao": "Chào Minh! Em là Khanh, môi giới nhà cho thuê ở Đà Nẵng. Minh đang tìm căn như thế nào ạ? Cho em xin số phòng ngủ, khu vực và ngân sách khoảng bao nhiêu để em lọc căn hợp nhé.",
    "baogia": "Dạ căn 2PN ở Sơn Trà giá 12tr/tháng ạ. Minh muốn đi xem lúc nào để em hẹn chủ nhà ạ?",
    "hen": "Dạ em dẫn Minh đi xem căn ở Sơn Trà vào [giờ] ngày [ngày] được không ạ? Nếu giờ này chưa tiện, Minh cho em xin giờ khác nhé.",
    "thuongluong": "Dạ giá chủ nhà đang đưa ra là 12tr/tháng ạ. Em sẽ trao đổi lại với chủ để xin mức tốt hơn cho Minh, có kết quả em báo ngay nhé.",
    "sauxem": "Dạ Minh thấy căn 2PN ở Sơn Trà hôm trước thế nào ạ? Nếu chưa ưng điểm nào, Minh nói em biết để em tìm căn sát hơn nhé.",
    "chot": "Dạ để giữ căn 2PN ở Sơn Trà giá 12tr/tháng, Minh đặt cọc [tiền cọc] và cho em xin ngày dọn vào dự kiến ạ. Hôm ký hợp đồng Minh mang theo CCCD/hộ chiếu giúp em nhé.",
    "dathue": "Dạ căn 2PN ở Sơn Trà vừa có người thuê rồi ạ, em xin lỗi Minh. Em đang có vài căn tương tự, em gửi Minh xem thử nhé?",
    "imlang": "Dạ em chào Minh, Minh còn đang tìm căn không ạ? Nếu nhu cầu có thay đổi (khu vực, ngân sách, ngày dọn vào), Minh nhắn em để em lọc lại căn mới nhé.",
}

EN_BLANKS = {"[bedrooms]", "[area]", "[price]", "[time]", "[date]", "[deposit amount]"}
VI_BLANKS = ("[giá]", "[khu vực]", "[số phòng]", "[giờ]", "[ngày]", "[tiền cọc]")
# Templates whose English text names the specific listing's kind.
LISTING_KEYS = ("baogia", "hen", "sauxem", "chot", "dathue")
BEDROOM_KEYS = ("baogia", "sauxem", "chot", "dathue")

FULL_LISTING = {"parsed": {"bedrooms": 2.0, "district": "Sơn Trà",
                           "price_vnd": 12_000_000, "property_type": "apartment"}}
BROKER = {"display_name": "Khanh"}
CLIENT = {"name": "Minh"}


def _en(key, broker=BROKER, client=CLIENT, listing=FULL_LISTING):
    content = templates_core.BUILTINS[key]["content_en"]
    return templates_core.render(content, broker, client, listing, lang="en")


def _vi(key, broker=BROKER, client=CLIENT, listing=FULL_LISTING, **kw):
    content = templates_core.BUILTINS[key]["content"]
    return templates_core.render(content, broker, client, listing, **kw)


def _has_vietnamese_mark(text):
    for char in text:
        if char in "đĐ":
            return True
        decomposed = unicodedata.normalize("NFD", char)
        if any(unicodedata.combining(mark) for mark in decomposed[1:]):
            return True
    return False


def _clean_english(text):
    """Shared shape checks for any English render."""
    assert not _has_vietnamese_mark(text), text
    assert "{" not in text and "}" not in text, text
    assert "anh/chị" not in text.lower() and "anh/chi" not in text.lower(), text
    assert not any(blank in text for blank in VI_BLANKS), text
    assert "  " not in text, text
    assert not re.search(r"\s[,.?!]", text), text
    assert set(templates_core.blanks(text)) <= EN_BLANKS, text


# ---------- data ----------

def test_every_builtin_has_english_text_and_vietnamese_is_untouched():
    assert list(templates_core.BUILTINS) == KEYS
    for key in KEYS:
        item = templates_core.BUILTINS[key]
        assert isinstance(item.get("content_en"), str) and item["content_en"].strip(), key
        assert not _has_vietnamese_mark(item["content_en"]), key
    # {property} is internal to the English built-ins; custom templates still refuse it.
    assert templates_core.unknown_placeholders("Căn {property}") == ["{property}"]


def test_find_returns_language_and_choices_for_builtins_only():
    vi = templates_core.find(1, "baogia")
    en = templates_core.find(1, "baogia", lang="en")
    assert vi["content"] == templates_core.BUILTINS["baogia"]["content"]
    assert vi["lang"] == "vi" and en["lang"] == "en"
    assert en["content"] == templates_core.BUILTINS["baogia"]["content_en"]
    assert vi["langs"] == en["langs"] == ["vi", "en"]
    odd = templates_core.find(1, "baogia", lang="xx")
    assert odd["lang"] in ("vi", "en") and odd["content"] in (
        templates_core.BUILTINS["baogia"]["content"],
        templates_core.BUILTINS["baogia"]["content_en"])


# ---------- render en ----------

def test_full_data_english_matches_approved_text():
    assert {key: _en(key) for key in KEYS} == EXPECTED_EN
    assert templates_core.blanks(EXPECTED_EN["chot"]) == ["[deposit amount]"]


def test_full_data_english_has_no_vietnamese_left():
    for key in KEYS:
        _clean_english(_en(key))


def test_missing_listing_gives_english_blanks():
    rendered = {key: _en(key, listing=None) for key in KEYS}
    for key, text in rendered.items():
        _clean_english(text)
    assert "[price]/month" in rendered["baogia"]
    assert "[area]" in rendered["baogia"] and "[area]" in rendered["hen"]
    assert "[bedrooms]" in rendered["baogia"]
    assert "[time]" in rendered["hen"] and "[date]" in rendered["hen"]
    assert "[deposit amount]" in rendered["chot"]
    # Unknown kind of property: "place", never "apartment" assumed.
    for key in LISTING_KEYS:
        assert "apartment" not in rendered[key], key
        assert "the [bedrooms] place in [area]" in rendered[key].lower() or (
            key == "hen" and "the place in [area]" in rendered[key]), key


def test_partial_listing_fills_known_and_blanks_missing():
    listing = {"parsed": {"district": "Ngũ Hành Sơn", "property_type": "house"}}
    text = _en("baogia", listing=listing)
    _clean_english(text)
    assert "[bedrooms] house in Ngu Hanh Son" in text
    assert "[price]/month" in text


def test_no_broker_name_says_rental_agent():
    for broker in ({}, {"display_name": "", "username": ""}):
        text = _en("chao", broker=broker)
        _clean_english(text)
        assert "I'm a rental agent in Da Nang." in text
        assert "I'm ," not in text and "I'm  " not in text
    assert "I'm khanh_dn, a rental agent" in _en("chao", broker={"username": "khanh_dn"})


def test_no_client_name_drops_the_name_not_a_vietnamese_pronoun():
    for client in ({}, None, {"name": ""}, {"gender": "female"}):
        rendered = {key: _en(key, client=client) for key in KEYS}
        for text in rendered.values():
            _clean_english(text)
            assert "chị" not in text and " anh" not in text.lower()
        assert rendered["chao"].startswith("Hi! ")
        assert "view it? I'll" in rendered["baogia"]
        assert "on [date]? If" in rendered["hen"]
        assert "for you, and let you know" in rendered["thuongluong"]
        assert "the other day? If" in rendered["sauxem"]
        assert "move-in date. On" in rendered["chot"]
        assert rendered["dathue"].startswith("I'm sorry, the ")
        assert rendered["imlang"].startswith("Hi, are you")


@pytest.mark.parametrize("parsed, phrase", [
    ({"bedrooms": 2.0, "property_type": "apartment"}, "2-bedroom apartment"),
    ({"bedrooms": 1.0, "property_type": "apartment"}, "1-bedroom apartment"),
    ({"bedrooms": 3.0, "property_type": "house"}, "3-bedroom house"),
    ({"bedrooms": 4.0, "property_type": "villa"}, "4-bedroom villa"),
    ({"bedrooms": 2.0}, "2-bedroom place"),
    ({"bedrooms": 2.0, "property_type": "commercial"}, "2-bedroom place"),
])
def test_property_kind_follows_saved_type(parsed, phrase):
    listing = {"parsed": dict(parsed, district="Hải Châu", price_vnd=9_000_000)}
    for key in BEDROOM_KEYS:
        text = _en(key, listing=listing)
        _clean_english(text)
        assert f"the {phrase} in hai chau" in text.lower(), (key, text)
    kind = phrase.split(" ", 1)[1]
    assert f"the {kind} in Hai Chau" in _en("hen", listing=listing)


@pytest.mark.parametrize("parsed", [
    {"bedrooms": 0.0, "property_type": "apartment"},
    {"bedrooms": 0.0},
    {"property_type": "studio"},
    {"bedrooms": 1.0, "property_type": "studio"},
])
def test_studio_is_one_word(parsed):
    listing = {"parsed": dict(parsed, district="Sơn Trà", price_vnd=6_000_000)}
    for key in LISTING_KEYS:
        text = _en(key, listing=listing)
        _clean_english(text)
        assert "the studio in son tra" in text.lower(), (key, text)
        assert "studio studio" not in text and "0-bedroom" not in text
        assert "[bedrooms]" not in text


def test_room_has_no_bedroom_count():
    listing = {"parsed": {"bedrooms": 1.0, "property_type": "room",
                          "district": "Sơn Trà", "price_vnd": 3_000_000}}
    text = _en("baogia", listing=listing)
    _clean_english(text)
    assert "The room in Son Tra" in text and "bedroom" not in text


@pytest.mark.parametrize("vnd, shown", [
    (12_000_000, "VND 12M"), (12_500_000, "VND 12.5M"), (8_000_000, "VND 8M"),
    (12_345_678, "VND 12.3M"), (800_000, "VND 800k"),
])
def test_english_price_form(vnd, shown):
    listing = {"parsed": {"bedrooms": 2.0, "property_type": "apartment",
                          "district": "Sơn Trà", "price_vnd": vnd}}
    text = _en("thuongluong", listing=listing)
    assert f"is {shown}/month." in text
    assert "₫" not in text and "tr/" not in text


# ---------- vi regression ----------

def test_vietnamese_output_is_unchanged_with_and_without_lang():
    listing = {"parsed": {"bedrooms": 2.0, "district": "Sơn Trà", "price_vnd": 12_000_000}}
    assert {key: _vi(key, listing=listing) for key in KEYS} == EXPECTED_VI
    assert {key: _vi(key, listing=listing, lang="vi") for key in KEYS} == EXPECTED_VI
    # A full listing with a property type does not change the Vietnamese text either.
    assert {key: _vi(key, lang="vi") for key in KEYS} == EXPECTED_VI


def test_custom_template_keeps_its_one_language():
    custom = "Chào {client_name}, căn {bedrooms} ở {district} giá {price} nhé."
    vi = templates_core.render(custom, BROKER, CLIENT, FULL_LISTING)
    assert vi == "Chào Minh, căn 2PN ở Sơn Trà giá 12tr nhé."


# ---------- bot = web ----------

def _seed(tmp_path, monkeypatch, language=None):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "tplen.db"))
    db.init_db()
    broker_id = 880021
    db.get_or_create_broker(broker_id, "khanh", "Khanh")
    client_id = db.create_client(broker_id, name="Minh", language=language)
    listing_id = db.create_listing(
        broker_id, raw_text="2PN Sơn Trà 12tr",
        parsed={"bedrooms": 2.0, "district": "Sơn Trà", "price_vnd": 12_000_000,
                "property_type": "apartment"})
    db.link_listing(client_id, listing_id)
    custom_id = db.create_template(broker_id, "Riêng", "Chào {client_name}, căn {bedrooms} nhé.")
    return broker_id, client_id, listing_id, custom_id


class _Query:
    def __init__(self, uid, data):
        self.data = data
        self.from_user = type("U", (), {"id": uid})()
        self.text = None
        self.markup = None

    async def answer(self, *a, **k):
        return None

    async def edit_message_text(self, text, **kwargs):
        self.text = text
        self.markup = kwargs.get("reply_markup")


def _bot_use(uid, data):
    query = _Query(uid, data)
    update = type("Upd", (), {"callback_query": query, "effective_user": query.from_user})()
    asyncio.run(feat_templates.tpl_use(update, None))
    callbacks = [b.callback_data or "" for row in query.markup.inline_keyboard for b in row]
    return html.unescape(query.text), callbacks


def test_api_english_items_and_custom_stays_vietnamese(tmp_path, monkeypatch):
    broker_id, client_id, listing_id, custom_id = _seed(tmp_path, monkeypatch)
    data, status = api_templates.list_templates_api(broker_id, client_id, None, lang="en")
    assert status == 200
    items = {item["key"]: item for item in data["items"]}
    for key in KEYS:
        assert items[key]["lang"] == "en" and items[key]["langs"] == ["vi", "en"]
        assert items[key]["filled"] == EXPECTED_EN[key]
        assert items[key]["blanks"] == templates_core.blanks(EXPECTED_EN[key])
    assert items[custom_id]["lang"] == "vi" and items[custom_id]["langs"] == ["vi"]
    assert items[custom_id]["filled"] == "Chào Minh, căn 2PN nhé."

    vi_data, _ = api_templates.list_templates_api(broker_id, client_id, None, lang="vi")
    assert [i["filled"] for i in vi_data["items"][:8]] == [EXPECTED_VI[k] for k in KEYS]
    plain, _ = api_templates.list_templates_api(broker_id)
    assert all(i["lang"] == "vi" for i in plain["items"])


def test_bot_and_web_give_the_same_english_text(tmp_path, monkeypatch):
    broker_id, client_id, _listing_id, _custom = _seed(tmp_path, monkeypatch)
    web, _ = api_templates.list_templates_api(broker_id, client_id, None, lang="en")
    web_filled = {item["key"]: item["filled"] for item in web["items"]}
    for key in KEYS:
        text, callbacks = _bot_use(broker_id, f"tpl:use:{key}@{client_id}~en")
        assert web_filled[key] in text, key
        assert web_filled[key] == EXPECTED_EN[key]
        assert f"tpl:use:{key}@{client_id}~vi" in callbacks, key
        assert f"tpl:use:{key}@{client_id}~en" not in callbacks, key


def test_bot_vietnamese_view_offers_english_and_custom_offers_nothing(tmp_path, monkeypatch):
    broker_id, client_id, _listing_id, custom_id = _seed(tmp_path, monkeypatch)
    text, callbacks = _bot_use(broker_id, f"tpl:use:baogia@{client_id}~vi")
    assert EXPECTED_VI["baogia"] in text
    assert f"tpl:use:baogia@{client_id}~en" in callbacks

    text, callbacks = _bot_use(broker_id, f"tpl:use:{custom_id}@{client_id}~en")
    assert "Chào Minh, căn 2PN nhé." in text
    assert not any(cb.endswith("~en") or cb.endswith("~vi") for cb in callbacks)


def test_shared_fill_is_the_one_rule(tmp_path, monkeypatch):
    broker_id, client_id, _listing_id, _custom = _seed(tmp_path, monkeypatch)
    result = templates_core.fill(broker_id, "chot", client_id=client_id, lang="en")
    assert result["lang"] == "en" and result["langs"] == ["vi", "en"]
    assert result["filled"] == EXPECTED_EN["chot"]
    assert result["blanks"] == ["[deposit amount]"]


# ---------- default language (owner 08/11: option A) ----------

@pytest.mark.parametrize("language, expected", [
    ("en", "en"), ("ko", "en"), ("zh", "en"), ("ru", "en"), ("vi", "vi"), (None, "vi"),
])
def test_default_language_follows_saved_client_language(tmp_path, monkeypatch, language, expected):
    broker_id, client_id, _listing_id, custom_id = _seed(tmp_path, monkeypatch, language)
    want = (EXPECTED_EN if expected == "en" else EXPECTED_VI)
    other = "vi" if expected == "en" else "en"

    data, status = api_templates.list_templates_api(broker_id, client_id)
    assert status == 200
    items = {item["key"]: item for item in data["items"]}
    for key in KEYS:
        assert items[key]["lang"] == expected, (language, key)
        assert items[key]["filled"] == want[key], (language, key)
        assert items[key]["langs"] == ["vi", "en"]
    assert items[custom_id]["lang"] == "vi"

    for key in ("chao", "baogia", "chot"):
        text, callbacks = _bot_use(broker_id, f"tpl:use:{key}@{client_id}")
        assert want[key] in text, (language, key)
        assert f"tpl:use:{key}@{client_id}~{other}" in callbacks, (language, key)

    result = templates_core.fill(broker_id, "baogia", client_id=client_id)
    assert result["lang"] == expected and result["filled"] == want["baogia"]


def test_explicit_language_beats_saved_language(tmp_path, monkeypatch):
    broker_id, client_id, _listing_id, _custom = _seed(tmp_path, monkeypatch, "en")
    data, _ = api_templates.list_templates_api(broker_id, client_id, None, lang="vi")
    assert [i["filled"] for i in data["items"][:8]] == [EXPECTED_VI[k] for k in KEYS]
    text, callbacks = _bot_use(broker_id, f"tpl:use:hen@{client_id}~vi")
    assert EXPECTED_VI["hen"] in text
    assert f"tpl:use:hen@{client_id}~en" in callbacks


def test_no_client_opens_vietnamese_with_switch(tmp_path, monkeypatch):
    broker_id, _client_id, listing_id, _custom = _seed(tmp_path, monkeypatch, "en")
    data, _ = api_templates.list_templates_api(broker_id, None, listing_id)
    assert all(item["lang"] == "vi" for item in data["items"])
    text, callbacks = _bot_use(broker_id, "tpl:use:baogia@-")
    assert "tpl:use:baogia@-~en" in callbacks
    assert "Dạ căn" in text
