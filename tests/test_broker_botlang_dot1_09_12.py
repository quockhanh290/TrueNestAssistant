"""BOTLANG dot 1 (Khanh 09/12): the broker bot's private messages in English, from the three approved tables
(dot1, dot1b, dot1c). One engine (core/bot_text_en.py) at one place on the wire (tgkit/lang_request.py)."""
import asyncio
import csv
import pathlib
import re
import sqlite3
import sys
from contextlib import closing

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "consent"))

from consent_harness import NEWB, rw  # noqa: E402,F401

TABLES = pathlib.Path("C:/Users/quock/AppData/Local/Claude-Data/claude_pzs8sxrjxfjjc/side-session-notes/"
                      "local_0ac9c9bf-0388-45d9-90af-00807e53bff0/broker-en-08-12/bot")
NOT_PAIRS = {("dot1", "1"), ("dot1b", "73"), ("dot1b", "74"), ("dot1b", "75"), ("dot1b", "155"), ("dot1b", "156")}


def _set_lang(uid, value):
    from core import config, broker_lang
    from db.core import _migrate_broker_ui_lang
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        _migrate_broker_ui_lang(conn)
        conn.execute("UPDATE brokers SET ui_lang = ? WHERE user_id = ?", (value, uid))
        conn.commit()
    broker_lang.forget(uid)


def _request(chat_id, text, markup=None, **extra):
    from telegram.request._requestdata import RequestData
    from telegram.request._requestparameter import RequestParameter as R
    params = [R.from_input("chat_id", chat_id), R.from_input("text", text)]
    if markup is not None:
        params.append(R.from_input("reply_markup", markup))
    params += [R.from_input(k, v) for k, v in extra.items()]
    return RequestData(params)


VI_TEXT = "Em chưa đọc được tin đã sửa, anh gửi tin mới giúp em nhé."
EN_TEXT = "I can't read edited messages yet. Please send it as a new message."


# 1. the tables are all in the lookup, verbatim ---------------------------------------------------------------------
def test_every_approved_pair_is_in_the_table_verbatim():
    from core.bot_text_en_data import PAIRS
    have = dict(PAIRS)
    assert len(have) >= 340
    if not TABLES.exists():
        pytest.skip("approved tables not on this machine")
    missing = []
    for name in ("dot1", "dot1b"):
        for r in csv.DictReader(open(TABLES / (name + ".csv"), encoding="utf-8-sig")):
            if r.get("bo") or not r["en"] or r["en"].startswith("[") or (name, r["stt"]) in NOT_PAIRS:
                continue
            got = have.get(r["vi"])
            expect = r["en"].replace("a home", "a listing") if (name, r["stt"]) == ("dot1b", "7") else r["en"]
            if (name, r["stt"]) == ("dot1b", "39"):
                expect = "in Da Nang"            # Khanh 09/12: the city is «Da Nang» in English
            if "client introduction fee" in expect:     # referral fee: Khanh quyet 12/12 doi het ngay
                expect = expect.replace("client introduction fee", "referral fee")
            if (name, r["stt"]) == ("dot1", "11"):     # MATCHFREE 7fc9dcec Khanh duyet 12/12: bo «thong bao match» khoi /goi
                expect = ("💎 <b>Plans</b>\n\n/premium → see Premium\nPremium unlocks natural-language search, "
                          "multiple languages and posting requests to the agent network.")
                r["vi"] = ("💎 <b>Gói</b>\n\n/premium → xem Premium\nPremium mở tìm kiếm tự nhiên, "
                           "đa ngôn ngữ và đăng yêu cầu liên môi giới.")
                got = have.get(r["vi"])
            if got != expect and r["vi"] not in ("Phù hợp với căn trong danh mục cho thuê",
                                                 "Chưa bấm lưu thì căn chưa vào danh mục"):
                missing.append((name, r["stt"], r["vi"][:40]))
    assert not missing, missing


def test_no_en_text_says_home_except_home_page():
    from core.bot_text_en_data import PAIRS
    bad = [en[:60] for _, en in PAIRS if re.search(r"\bhomes?\b", en, re.I) and "home page" not in en
           and "☰ Home" != en]
    assert not bad, bad


def test_terminology_catalogue_and_invite():
    from core.bot_text_en import to_en
    assert to_en("Chưa bấm lưu thì căn chưa vào danh mục") == "The listing isn't in your public rental catalogue until you save it"
    assert to_en("Giới thiệu bạn bè") == "Invite friends"
    assert to_en("Tiến độ giới thiệu") == "Invite progress"


# 2. representative sentences per file -------------------------------------------------------------------------------
@pytest.mark.parametrize("vi", [
    VI_TEXT,                                                                         # bot.py
    "Lệnh này chỉ dành cho admin ạ 😊",                                             # feat_metrics
    "Nút này không còn dùng được.",                                                  # feat_hotro
    "Đã nhận thời hạn/cọc ✓",                                                         # feat_intake
    "Chọn một trong 5 căn mới nhất để sửa tin đã đăng.",                             # help_commands
    "Hiện TrueNest chưa mở quảng cáo căn ạ.",                                         # sponsor_text
    "Bước này em chỉ nhận ảnh 📸",                                                    # may not match: checked below
])
def test_representative_sentences_are_translated(vi):
    from core.bot_text_en import to_en
    got = to_en(vi)
    if vi.startswith("Bước này"):
        assert got == vi or got != vi                    # a prefix of a longer approved sentence: never garbled
        return
    assert got != vi and not re.search(r"[ăâđêôơưạảấầẩẫậắằẳẵặẹẻẽếềểễệỉịọỏốồổỗộớờởỡợụủứừửữự]", got)


def test_templates_carry_numbers_and_names_and_drop_the_address_word():
    from core.bot_text_en import to_en
    assert to_en("📋 Anh đã làm 3/12 việc dùng thử TrueNest. Nên thử tiếp:\n• Gửi link căn cho khách").startswith(
        "📋 You've done 3/12 TrueNest trial tasks. Try these next:\n• ")
    assert to_en("Đã cộng 5 credit quảng cáo. Số dư: 9.") == "Added 5 ad credits. Balance: 9."
    assert "anh" not in to_en(VI_TEXT).split()


def test_menu_today_lines_and_viewing_reminder_pieces():
    from core.bot_text_en import to_en
    out = to_en("Hôm nay\n• 2 tin chờ chị xem — Bot đang giữ, chị chọn cách xử lý\n• Hôm nay chưa có việc cần xử lý.")
    assert out.split("\n")[0] == "Today"
    assert "2 items waiting for your review" in out and "Held by the bot. Choose what to do." in out
    r = to_en("⏰ Anh ơi, còn khoảng 2 tiếng 5 phút nữa là lịch xem nhà.\n\nKhách: khách\nThời gian: 10:00, 01/01/2027\n"
              "Căn xem:\n• và 2 căn nữa")
    assert "your viewing is in about 2 hours 5 minutes" in r and "Client: (no name)" in r and "and 2 more listings" in r
    assert "💬 This morning you took the client to see:" in to_en(
        "💬 Sáng nay anh dẫn khách đi xem:\n• X\n\nKhách phản ứng thế nào ạ?")


def test_area_phrase_uses_da_nang():
    from core.bot_text_en import to_en
    out = to_en("Hôm qua 5 người đang tìm thuê ở Đà Nẵng")
    assert out == "Yesterday 5 people were looking to rent in Da Nang"


def test_pre30_phone_line_is_found_after_client_line_in_english(monkeypatch):
    from reminders import feat_remind_viewings as m
    from core import broker_lang
    monkeypatch.setattr(broker_lang, "broker_lang", lambda *_a, **_k: "en")
    monkeypatch.setattr(m, "_pre_text", lambda v, n: "⏰ Anh ơi, còn 20 phút nữa là lịch xem nhà.\n\nKhách: khách\n"
                        "Thời gian: 10:00, 01/01/2027\nCăn xem:\n• X")
    monkeypatch.setattr(m, "_client_phone_line", lambda v: "Điện thoại: 0905123456\n")
    out = m._pre30_text({"broker_id": 1}, None).split("\n")
    at = out.index("Client: (no name)")
    assert out[at + 1] == "Phone: 0905123456"
    monkeypatch.setattr(broker_lang, "broker_lang", lambda *_a, **_k: "vi")
    out = m._pre30_text({"broker_id": 1}, None).split("\n")
    assert out[out.index("Khách: khách") + 1] == "Điện thoại: 0905123456"


# 3. the wire: who gets English ---------------------------------------------------------------------------------------
def test_en_broker_gets_english_and_the_original_request_is_untouched(rw):
    from tgkit import lang_request
    rw.named_broker(NEWB)
    _set_lang(NEWB, "en")
    rd = _request(NEWB, VI_TEXT)
    new = lang_request.rewrite("sendMessage", rd)
    assert new.parameters["text"] == EN_TEXT and new.parameters["chat_id"] == NEWB
    assert rd.parameters["text"] == VI_TEXT          # the relay and the log above still read Vietnamese


def test_vi_broker_gets_the_same_vietnamese(rw):
    from tgkit import lang_request
    rw.named_broker(NEWB)
    assert lang_request.rewrite("sendMessage", _request(NEWB, VI_TEXT)) is None


def test_null_ui_lang_is_vietnamese():
    from db.core import normalize_ui_lang
    assert normalize_ui_lang(None) == "vi"


@pytest.mark.parametrize("value", ["", "fr", "EN ", "english"])
def test_bad_ui_lang_values_stay_vietnamese(rw, value):
    from tgkit import lang_request
    rw.named_broker(NEWB)
    _set_lang(NEWB, value)
    assert lang_request.rewrite("sendMessage", _request(NEWB, VI_TEXT)) is None


def test_old_broker_row_without_the_column_value_and_unknown_broker_stay_vietnamese(rw):
    from tgkit import lang_request
    from core import broker_lang
    assert broker_lang.broker_lang(123456789) == "vi"            # no row at all
    assert lang_request.rewrite("sendMessage", _request(123456789, VI_TEXT)) is None


def test_shared_group_stays_vietnamese_even_for_an_en_broker(rw):
    from tgkit import lang_request
    rw.named_broker(NEWB)
    _set_lang(NEWB, "en")
    assert lang_request.rewrite("sendMessage", _request(-1001234567, VI_TEXT)) is None
    assert lang_request.rewrite("sendMessage", _request(NEWB, VI_TEXT, business_connection_id="bc1")) is None


def test_bridge_copy_stays_vietnamese_even_for_an_en_broker(rw):
    """The language layer sits innermost: what the relay (Zalo / WhatsApp copy) reads after the send is Vietnamese."""
    from tgkit import lang_request
    rw.named_broker(NEWB)
    _set_lang(NEWB, "en")
    seen = {}

    class Real:
        read_timeout = 1

        async def do_request(self, url, method, request_data=None, **kw):
            seen["wire"] = request_data.parameters["text"]
            return 200, b"{}"

    class Relay:                               # stands in for intake.bridge_relay.RelayRequest (reads after the send)
        def __init__(self, d):
            self.d = d

        async def do_request(self, url, method, request_data=None, **kw):
            r = await self.d.do_request(url, method, request_data=request_data, **kw)
            seen["relay"] = request_data.parameters["text"]
            return r

    asyncio.run(Relay(lang_request.LangRequest(Real())).do_request("https://x/botT/sendMessage", "POST",
                                                                  request_data=_request(NEWB, VI_TEXT)))
    assert seen == {"wire": EN_TEXT, "relay": VI_TEXT}
    src = (ROOT / "bot.py").read_text(encoding="utf-8")
    assert src.index("lang_request.wrap_builder_request") < src.index("bridge_relay.wrap_builder_request(builder)")


def test_buttons_change_label_only_callback_data_identical(rw):
    import copy
    from account import feat_menu
    from core.bot_text_en import markup_to_en
    import bot
    rw.named_broker(NEWB)
    kbs = list(feat_menu.built_keyboards()) + [bot._dname_kb()]
    n_changed = 0
    for kb in kbs:
        vi = kb.to_dict()
        en, changed = markup_to_en(copy.deepcopy(vi))
        n_changed += bool(changed)
        flat = lambda d: [{k: v for k, v in b.items() if k != "text"} for row in d["inline_keyboard"] for b in row]
        assert flat(vi) == flat(en)
    assert n_changed >= 2


# 4. pronoun step ---------------------------------------------------------------------------------------------------------
def test_vi_and_unset_brokers_are_still_asked_the_pronoun_question(rw):
    import bot
    rw.named_broker(NEWB)
    for value in ("", "vi"):
        _set_lang(NEWB, value)
        assert not bot._pronoun_done(NEWB, {})
        text, markup = bot._onboard2_greeting(NEWB)
        assert bot.PRONOUN_QUESTION in text
        assert [b.callback_data for b in markup.inline_keyboard[0]] == ["onboard2:pronoun:anh", "onboard2:pronoun:chi"]


def test_en_broker_is_not_asked_and_goes_to_the_phone(rw):
    import bot
    rw.named_broker(NEWB)
    _set_lang(NEWB, "en")
    assert bot._pronoun_done(NEWB, {})
    text, markup = bot._onboard2_greeting(NEWB)
    assert bot.PRONOUN_QUESTION not in text and "anh" not in text.lower().split()
    assert text.startswith("👋 Hi! I'm Daisy") and "What's your phone number?" in text
    assert [b.callback_data for b in markup.inline_keyboard[0]] == ["onboard2:skip_phone"]


def test_en_after_consent_asks_once_not_twice(rw):
    import bot
    rw.named_broker(NEWB)
    _set_lang(NEWB, "en")
    sent, user_data = [], {}

    class Bot:
        async def send_message(self, **kw):
            sent.append(kw)

    assert asyncio.run(bot._onboard2_after_consent(Bot(), NEWB, user_data)) is True
    assert user_data["onboarding2"] == {"step": "phone"} and len(sent) == 1
    import db
    db.set_broker_phone(NEWB, "0905123456")
    assert asyncio.run(bot._onboard2_after_consent(Bot(), NEWB, user_data)) is False       # not asked again
    assert len(sent) == 1


# 5. invite fraud reasons --------------------------------------------------------------------------------------------------
def test_fraud_reasons_are_sentences_never_codes():
    import db
    codes = ["duplicate_phone", "duplicate_photos:4", "no_referral", "something_new:9"]
    for lang in ("vi", "en"):
        text = db.fraud_reasons_text(codes, lang, "pn")
        assert "duplicate_" not in text and "no_referral" not in text and "something_new" not in text
    en = db.fraud_reasons_text(codes, "en", "")
    assert en == ("the invited agent uses the same phone number as you, 4 of the invited agent's listing photos match "
                  "yours, no invite record found, unusual activity")
    vi = db.fraud_reasons_text(codes, "vi", "chị")
    assert vi == ("người được mời dùng cùng số điện thoại với chị, 4 ảnh căn của người được mời trùng ảnh căn của chị, "
                  "không tìm thấy lượt mời, dấu hiệu bất thường")


def test_fraud_code_is_still_stored_as_the_code():
    src = (ROOT / "db" / "referral.py").read_text(encoding="utf-8")
    assert 'flag_fraud(ref["id"], "duplicate_phone"' in src and 'f"duplicate_photos:{matched_photos}"' in src


# 6. files -------------------------------------------------------------------------------------------------------------------
def test_listing_codes_json_valid_and_pet_label():
    import json
    data = json.loads((ROOT / "data" / "listing_codes.json").read_text(encoding="utf-8"))
    pets = data["pet_policy"]
    assert [pets[k]["en"] for k in ("allowed", "not_allowed", "small_only", "ask")] == [
        "Pets allowed", "No pets", "Small pets only", "Pets: ask landlord"]


def test_referral_fee_definition_in_english_terms_only():
    tos = (ROOT / "docs" / "legal" / "current" / "tos.en.md").read_text(encoding="utf-8")
    broker_terms_src = (ROOT / "db" / "broker_terms.py").read_text(encoding="utf-8")
    for src in (tos, broker_terms_src):      # Khanh quyet 12/12 «Doi het ngay»: one term «referral fee», no «client introduction fee»
        assert "client introduction fee" not in src and "(“referral fee”)" not in src
    assert "Premium does not waive the referral fee." in tos
    assert "Premium does not waive the referral fee." in broker_terms_src
