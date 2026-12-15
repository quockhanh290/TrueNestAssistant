"""CB1 acceptance tests: the minimal renter bot (gate round 0, rewritten 30/10/2026 for the new input flow).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these tests.
Spec: .coord/clientbot/spec-cb1.md. Per G10 they compare meaning (fields, order, callback data,
tap counts, scripts of the text) and never a whole sentence. Time is the shared fake clock; the AI
is faked at the HTTP layer (urllib.request.urlopen), never by stubbing read_demand.
Every test is red today with an AssertionError (the product modules do not exist yet).
"""
import importlib
import json
import logging
import pathlib
from pathlib import Path
import re
import sys
import threading

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cb_harness import (  # noqa: E402,F401
    FULL_EN, FULL_VI, AREA_ONLY_VI, HELLO, ROOT, SAMPLES, TG_CODE, U1, U2, U3, XF, T0, VN,
    all_buttons, buttons, data_with, datas, env, has_cyr, has_han, has_hangul, has_vi, lang_ok,
    labels_ok, markup_buttons, prod, strip_places,
)

pytestmark = []  # xfail removed by gate 30/10

LANGS = ("vi", "en", "ru", "zh", "ko")
KINDS = ("greeting choose_lang mode_prompt ask_text ask_budget ask_bedrooms ask_area summary saved already_open "
         "limit_7d my_request none_open close_confirm closed already_closed not_yours draft_expired stale "
         "not_text cancelled_draft nothing_to_cancel edit_prompt bad_value error_generic "
         "ai_limit edit_note_temp edit_note_miniapp btn_post btn_edit btn_cancel btn_close btn_close_yes btn_close_no btn_studio "
         "btn_mode_text btn_mode_ask btn_done unit_million").split()
TOKEN = "123456789:AAFakeFakeFakeFakeFakeFakeFakeFake123"
# BEDS4 (Khanh 09/12, f0622b42): the first row ends with a "more" button that opens the second row 4+/5+/6+/7+.
PICK = ("studio", "1", "2", "3", "more")


def tok(env, uid):
    return env.draft(uid)["token"]


def mode_tap(env, uid, which, code="vi"):
    return env.tap(uid, "rb:mode:%s:%s" % (tok(env, uid), which), code)


def code_set(entries, prefix):
    return {d.rsplit(":", 1)[1] for d in datas(entries, prefix)}


def ask_flow(env, uid, lang):
    """Hello -> mode screen -> choose 'ask'; returns the budget question entries."""
    env.say(uid, HELLO[lang], TG_CODE[lang])
    assert env.draft(uid)["step"] == "mode"
    return mode_tap(env, uid, "ask", TG_CODE[lang])


# =============================== process and token (renter_bot) ==============================
def test_token_sources(tmp_path):
    rb = prod("renter_bot")
    d = str(tmp_path)
    assert rb.load_token({}, d) is None
    (tmp_path / "renter_token.txt").write_text("  111:AAA \n", encoding="utf-8")
    assert rb.load_token({}, d) == "111:AAA"
    assert rb.load_token({"RENTER_BOT_TOKEN": "222:BBB"}, d) == "222:BBB"
    (tmp_path / "renter_token.txt").write_text("   \n", encoding="utf-8")
    assert rb.load_token({}, d) is None
    assert rb.load_token({"RENTER_BOT_TOKEN": "  "}, d) is None


def test_token_equal_to_main_bot_counts_as_missing(tmp_path):
    rb = prod("renter_bot")
    same = {"RENTER_BOT_TOKEN": "111:AAA", "TELEGRAM_BOT_TOKEN": "111:AAA"}
    assert rb.load_token(same, str(tmp_path)) is None
    other = {"RENTER_BOT_TOKEN": "111:AAA", "TELEGRAM_BOT_TOKEN": "999:ZZZ"}
    assert rb.load_token(other, str(tmp_path)) == "111:AAA"


def test_main_without_token_exits_clean(tmp_path, monkeypatch, caplog):
    rb = prod("renter_bot")
    import telegram.ext

    def boom(*_a, **_k):
        raise AssertionError("no token: the Application must not be built")
    monkeypatch.setattr(telegram.ext.Application, "builder", boom)
    with caplog.at_level(logging.INFO):
        rc = rb.main(environ={}, base_dir=str(tmp_path))
    assert rc == 0
    msg = " ".join(r.getMessage() for r in caplog.records if r.levelno >= logging.WARNING)
    assert "RENTER_BOT_TOKEN" in msg and "renter_token.txt" in msg


def test_build_application_registers_the_flow():
    feat = prod("renter.feat_renter")
    from telegram.ext import CallbackQueryHandler, CommandHandler, MessageHandler
    app = feat.build_application(TOKEN)
    handlers = [h for group in app.handlers.values() for h in group]
    commands = set()
    for h in handlers:
        if isinstance(h, CommandHandler):
            commands |= set(h.commands)
    assert {"start", "my", "cancel"} <= commands
    cbq = [h for h in handlers if isinstance(h, CallbackQueryHandler)]
    assert cbq and cbq[0].pattern.match("rb:ok:abcd1234") and not cbq[0].pattern.match("m:ok:1")
    assert len([h for h in handlers if isinstance(h, MessageHandler)]) >= 2   # text + everything else


# =============================== start-all.ps1 (file text only, see spec section 11) ==========
def _start_all():
    return (ROOT / "start-all.ps1").read_text(encoding="utf-8", errors="replace")


def test_start_all_stops_old_renter_bot_with_the_others():
    text = _start_all()
    assert re.search(r'\$renterScript\s*=\s*Join-Path\s+\$PSScriptRoot\s+"renter_bot\.py"', text)
    m = re.search(r"function Get-TrueNestProcs\s*\{(.*?)\n\}", text, re.S)
    assert m and "$renterScript" in m.group(1)


def test_start_all_renter_token_never_on_command_line():
    text = _start_all()
    assert "renter_token.txt" in text and "RENTER_BOT_TOKEN" in text
    starts = [ln for ln in text.splitlines() if "Start-Process" in ln]
    assert any("$renterScript" in ln for ln in starts)
    assert not any("RENTER_BOT_TOKEN" in ln or "$renterToken" in ln for ln in starts)


def test_start_all_counts_two_bots_with_token_and_one_without():
    text = _start_all()
    assert re.search(r"-eq\s+2", text) and re.search(r"-eq\s+1", text)
    assert re.search(r"2\s*bot", text, re.I)
    lines = text.splitlines()
    idx = next((i for i, ln in enumerate(lines) if "renter_token" in ln), None)
    assert idx is not None
    assert not any("exit 1" in ln for ln in lines[idx:idx + 6]), "a missing renter token must not stop start-all"


# =============================== layering (R24) ==============================================
def test_pure_modules_import_nothing_from_telegram():
    for name in ("renter_text", "renter_rules", "demand_ai"):
        mod = prod(("ai." if name == "demand_ai" else "renter.") + name)
        src = Path(mod.__file__).read_text(encoding="utf-8")
        assert not re.search(r"^\s*(?:import|from)\s+telegram", src, re.M), name


# =============================== text map (renter_text) ======================================
def test_text_map_has_every_kind_in_five_languages():
    rt = prod("renter.renter_text")
    assert set(KINDS) <= set(rt.KINDS)
    for kind in KINDS:
        for lang in LANGS:
            s = rt.get(kind, lang, **rt.SLOTS_EXAMPLE)
            assert isinstance(s, str) and s.strip(), (kind, lang)


def test_text_map_languages_are_real_and_not_vietnamese():
    rt = prod("renter.renter_text")
    for kind in KINDS:
        vi = rt.get(kind, "vi", **rt.SLOTS_EXAMPLE)
        for lang in ("en", "ru", "zh", "ko"):
            s = rt.get(kind, lang, **rt.SLOTS_EXAMPLE)
            if kind == "choose_lang":          # shown when the language is still unknown: may name all five
                continue
            assert lang_ok(s, lang) or lang == "en" and not has_vi(s), (kind, lang, s)
            if kind != "btn_studio":
                assert s != vi, (kind, lang)
    for kind in KINDS:
        assert has_vi(rt.get(kind, "vi", **rt.SLOTS_EXAMPLE)) or kind in ("btn_studio", "choose_lang", "btn_done"), kind   # "Xong" has no diacritic


def test_text_map_fallback_is_english_and_unknown_kind_raises():
    rt = prod("renter.renter_text")
    for kind in KINDS:
        en = rt.get(kind, "en", **rt.SLOTS_EXAMPLE)
        assert rt.get(kind, "xx", **rt.SLOTS_EXAMPLE) == en
        assert rt.get(kind, None, **rt.SLOTS_EXAMPLE) == en
    with pytest.raises(KeyError):
        rt.get("no_such_kind", "en")


def test_text_map_slots_appear_and_html_is_escaped():
    rt = prod("renter.renter_text")
    for lang in LANGS:
        s = rt.get("summary", lang, **rt.SLOTS_EXAMPLE)
        assert str(rt.SLOTS_EXAMPLE["budget"]) in s and str(rt.SLOTS_EXAMPLE["area"]) in s
        bad = rt.get("summary", lang, **{**rt.SLOTS_EXAMPLE, "area": "<b>X&Y</b>"})
        assert "<b>X&Y</b>" not in bad and "&lt;b&gt;" in bad


# LEADPRIO (owner 2/11/2026, spec sections 2 and 10): the renter's broker cap is fixed at 5. The broker-count
# step texts (ask_brokers, brokers_updated) are gone; the "max / no guarantee / disturbance" wording is no longer
# a screen of its own.
def test_broker_count_texts_are_gone_in_every_language():
    rt = prod("renter.renter_text")
    assert "ask_brokers" not in rt.KINDS and "brokers_updated" not in rt.KINDS
    for kind in ("ask_brokers", "brokers_updated"):
        with pytest.raises(KeyError):
            rt.get(kind, "en")


# =============================== pure rules (renter_rules) ===================================
def test_language_from_code_returns_none_when_unsupported():
    rr = prod("renter.renter_rules")
    table = {"vi": "vi", "en": "en", "en-US": "en", "ru": "ru", "zh-hans": "zh", "zh-hant": "zh", "zh": "zh",
             "ko": "ko", "fr": None, "ja": None, "": None, None: None}
    for code, want in table.items():
        assert rr.language_from_code(code) == want, code


def test_detect_language_uses_scripts_only():
    rr = prod("renter.renter_rules")
    table = [("안녕하세요 2룸 찾아요", "ko"), ("我想租房", "zh"), ("我想租 apartment", "zh"),
             ("Привет, ищу квартиру", "ru"), ("Cần thuê căn hộ ở Sơn Trà", "vi"),
             ("Looking for a two bedroom apartment near the beach", "en"),
             ("can thue 2pn son tra 10tr", None), ("I can pay 10 million", "en"),  # REDFIX 15/12: LANGFIX 14/12 reads plain English words as en (was None before it)
             ("ok", None), ("15", None), ("👍", None), ("", None)]
    for text, want in table:
        assert rr.detect_language(text) == want, text


def test_mask_contacts_removes_phones_zalo_usernames_but_keeps_money():
    rr, da = prod("renter.renter_rules"), prod("ai.demand_ai")
    for phone in ("0905123456", "0905 123 456", "0905.123.456", "0905-123-456", "+84 905 123 456", "+84905123456"):
        out = da.mask_contacts(f"gọi {phone} nhé")
        assert "905" not in out and "123" not in out, (phone, out)
    assert "minhthu" not in da.mask_contacts("zalo @minhthu_90 nhé")
    keep = ("2PN Sơn Trà dưới 15tr hoặc 15.000.000, 10-12 triệu, 10 000 000, 12000000-15000000, "
            "ngân sách 15000000, email a@b.com")
    assert da.mask_contacts(keep) == keep
    sample = "dưới 15tr, zalo 0905 123 456 @minhthu"
    assert rr.redact_phones(sample) == da.mask_contacts(sample)


def test_read_request_vi_en_samples_and_phone_does_not_hide_budget(env):
    rr = prod("renter.renter_rules")
    now = T0
    for lang in ("vi", "en"):
        p = rr.read_request(SAMPLES[lang][0], now)["parsed"]
        assert p["max_price"] == 15_000_000 and p["bedrooms"] == 2 and p["district"] == "Sơn Trà", lang
    studio = rr.read_request(SAMPLES["vi"][1], now)["parsed"]
    assert studio["bedrooms"] == 0 and studio["max_price"] == 7_000_000 and studio["district"] == "Hải Châu"
    assert rr.missing_steps(studio) == []                       # bedrooms 0 is present, not missing
    both = rr.read_request(FULL_VI + ", sdt 0905 123 456", now)
    assert both["parsed"]["max_price"] == 15_000_000 and both["parsed"]["bedrooms"] == 2
    assert "905" not in both["clean_text"] and "15" in both["clean_text"]


def test_missing_steps_order_multi_choice_and_falsy_zero():
    rr = prod("renter.renter_rules")
    area = {"district": "Sơn Trà"}
    assert rr.missing_steps({}) == ["budget", "bedrooms", "area"]
    assert rr.missing_steps(dict(area)) == ["budget", "bedrooms"]
    assert rr.missing_steps({**area, "max_price": 1e7}) == ["bedrooms"]
    assert rr.missing_steps({**area, "min_price": 5e6}) == ["budget", "bedrooms"]     # min alone is no ceiling
    assert rr.missing_steps({"max_price": 1e7, "bedrooms": 0}) == ["area"]
    assert rr.missing_steps({"max_price": 1e7, "accepted_bedrooms": ["studio", 2], "areas": [{"district": "Hải Châu"}]}) == []
    assert rr.missing_steps({**area, "max_price": 1e7, "accepted_bedrooms": []}) == ["bedrooms"]
    assert rr.missing_steps({**area, "max_price": 1e7, "bedrooms": 2}) == []
    assert rr.read_anything({}) is False and rr.read_anything({"property_type": "house"}) is False
    assert rr.read_anything({"max_price": 1e7}) and rr.read_anything(area) and rr.read_anything({"bedrooms": 0})


def test_apply_answer_toggles_choices_and_rejects_bad_values():
    rr = prod("renter.renter_rules")
    base = {"district": "Sơn Trà"}
    p = rr.apply_answer(base, "budget", 15)
    assert p["max_price"] == 15_000_000 and base == {"district": "Sơn Trà"}       # input not mutated
    assert rr.apply_answer({}, "budget", 12.5)["max_price"] == 12_500_000
    b = rr.apply_answer({}, "bedrooms", "studio")
    b = rr.apply_answer(b, "bedrooms", 2)
    b = rr.apply_answer(b, "bedrooms", "4+")
    assert set(b["accepted_bedrooms"]) == {"studio", 2, "4+"}
    assert set(rr.apply_answer(b, "bedrooms", 2)["accepted_bedrooms"]) == {"studio", "4+"}        # toggled off
    a = rr.apply_answer({}, "area", "camle")
    a = rr.apply_answer(a, "area", "haichau")
    assert [x["district"] for x in a["areas"]] == ["Cẩm Lệ", "Hải Châu"] and a["district"] == "Cẩm Lệ" and a.get("ward") is None
    assert [x["district"] for x in rr.apply_answer(a, "area", "camle")["areas"]] == ["Hải Châu"]
    assert set(rr.BEDROOM_OPTIONS) == {"studio", 1, 2, 3, "4+"}
    for step, bad in (("budget", 0), ("budget", 500), ("budget", "x"), ("bedrooms", 9), ("bedrooms", -1),
                      ("bedrooms", "8+"), ("area", "paris")):      # BEDS4: 5+/6+/7+ are valid now, 8+ is not
        with pytest.raises(ValueError):
            rr.apply_answer({}, step, bad)


def test_answer_typed_short_numbers_only():
    rr = prod("renter.renter_rules")
    assert rr.answer_typed({}, "budget", "15")["max_price"] == 15_000_000
    assert rr.answer_typed({}, "budget", "12,5")["max_price"] == 12_500_000
    assert rr.answer_typed({}, "budget", "15 triệu") is None and rr.answer_typed({}, "budget", "abc") is None
    assert rr.answer_typed({}, "budget", "0") is None and rr.answer_typed({}, "budget", "900") is None
    start = {"accepted_bedrooms": ["studio", 3]}
    assert rr.answer_typed(start, "bedrooms", "2")["accepted_bedrooms"] == [2]           # replaces the selection
    assert rr.answer_typed({}, "bedrooms", "0")["accepted_bedrooms"] == ["studio"]
    assert rr.answer_typed({}, "bedrooms", "6")["accepted_bedrooms"] == ["6+"]          # BEDS4: N and up becomes N+
    assert rr.answer_typed({}, "bedrooms", "11") is None
    assert rr.answer_typed({}, "area", "2") is None and rr.answer_typed({}, "mode", "2") is None


# =============================== language and the first screens ==============================
@pytest.mark.parametrize("code,lang", [("vi", "vi"), ("en-US", "en"), ("ru", "ru"), ("zh-hans", "zh"), ("ko", "ko")])
def test_start_with_a_supported_code_greets_with_language_and_mode_buttons(env, code, lang):
    prod("renter.feat_renter")
    out = env.cmd(U1, "start", code)
    assert len(out) == 1 and lang_ok(out[0]["text"], lang) and labels_ok(out, lang)
    assert code_set(out, "rb:lang:") == set(LANGS)
    d = env.draft(U1)
    assert d and d["step"] == "mode" and d["language"] == lang and env.reqs(U1) == []
    assert code_set(out, "rb:mode:") == {"text", "ask"}
    assert all(("rb:mode:" + d["token"] + ":") in x for x in datas(out, "rb:mode:"))
    assert not any(getattr(b, "request_contact", False) for e in out for b in markup_buttons(e["markup"]))


@pytest.mark.parametrize("code", ["fr", None, ""])
def test_start_with_an_unsupported_code_asks_the_language_first(env, code):
    prod("renter.feat_renter")
    out = env.cmd(U1, "start", code)
    assert len(out) == 1 and code_set(out, "rb:lang:") == set(LANGS)
    assert not datas(out, "rb:mode:") and not datas(out, "rb:bud:")
    d = env.draft(U1)
    assert d["step"] == "lang"
    out = env.tap(U1, "rb:lang:%s:ru" % d["token"], code)
    d = env.draft(U1)
    assert d["language"] == "ru" and d["step"] == "mode" and lang_ok(out[-1]["text"], "ru")
    assert code_set(out, "rb:mode:") == {"text", "ask"}


def test_text_typed_before_the_language_is_known_is_kept_and_read_after_the_choice(env):
    prod("renter.feat_renter")
    out = env.say(U1, "2 bedroom Son Tra 15tr", "fr")  # LANGFIX 17/11: a sentence with real English words now picks en by itself
    d = env.draft(U1)
    assert d["step"] == "lang" and code_set(out, "rb:lang:") == set(LANGS) and env.reqs(U1) == []
    assert "Son Tra" in d["original_text"]
    out = env.tap(U1, "rb:lang:%s:en" % d["token"], "fr")
    d = env.draft(U1)
    assert d["language"] == "en" and d["step"] == "confirm" and d["parsed"]["max_price"] == 15_000_000
    assert data_with(out, "rb:ok:" + d["token"]) and lang_ok(out[-1]["text"], "en")


def test_language_button_then_scripts_decide_and_undetectable_text_keeps_it(env):
    prod("renter.feat_renter")
    env.cmd(U1, "start", "vi")
    out = env.tap(U1, "rb:lang:%s:en" % tok(env, U1), "vi")
    assert lang_ok(out[-1]["text"], "en") and env.draft(U1)["language"] == "en"
    out = env.say(U1, "Hello", "vi")                       # Latin text: keep the chosen language, not the code
    assert lang_ok(out[0]["text"], "en") and env.draft(U1)["language"] == "en"
    # TESTCLEAN: RENTERFIX1 K5 (75255b55, 17/11): the 2nd unreadable text in 6 h gets the fixed off-topic sentence and
    # saves nothing; "Hello" above counted as the 1st, so the junk memory is reset to test the script rule itself.
    prod("renter.feat_renter")._JUNK_SEEN.clear()
    out = env.say(U1, "안녕하세요", "vi")
    assert lang_ok(out[0]["text"], "ko") and env.draft(U1)["language"] == "ko"
    out = env.say(U1, "15", "vi")
    assert lang_ok(out[0]["text"], "ko") and env.draft(U1)["language"] == "ko"
    out = env.say(U1, "Cần thuê căn hộ", "vi")
    assert env.draft(U1)["language"] == "vi" and lang_ok(out[0]["text"], "vi")


@pytest.mark.parametrize("lang", ["ru", "zh", "ko"])
def test_sentences_nothing_can_read_get_the_two_choices_not_the_questions(env, lang):
    prod("renter.feat_renter")
    out = env.say(U1, SAMPLES[lang][0], TG_CODE[lang])           # no AI key: the rules read nothing (measured 0/5)
    d = env.draft(U1)
    assert len(out) == 1 and lang_ok(out[0]["text"], lang) and labels_ok(out, lang)
    assert d["language"] == lang and d["step"] == "mode"
    assert code_set(out, "rb:mode:") == {"text", "ask"} and not datas(out, "rb:bud:")


def test_mode_text_waits_for_free_text_and_mode_ask_starts_the_questions(env):
    prod("renter.feat_renter")
    env.cmd(U1, "start", "vi")
    out = mode_tap(env, U1, "text")
    assert env.draft(U1)["step"] == "text" and out and not datas(out, "rb:bud:")
    out = env.say(U1, FULL_VI)
    assert env.draft(U1)["step"] == "confirm" and data_with(out, "rb:ok:")
    env.cmd(U2, "start", "vi")
    out = mode_tap(env, U2, "ask")
    assert env.draft(U2)["step"] == "budget" and code_set(out, "rb:bud:") == {"5", "8", "10", "15", "20", "30"}


def test_typing_without_choosing_counts_as_the_write_it_yourself_choice(env):
    prod("renter.feat_renter")
    env.cmd(U1, "start", "vi")
    out = env.say(U1, FULL_VI)
    assert env.draft(U1)["step"] == "confirm" and data_with(out, "rb:ok:")
    assert env.say(U2, FULL_VI) and env.draft(U2)["step"] == "confirm"          # no /start at all


# =============================== the flow ====================================================
def test_fully_readable_text_needs_one_confirm_tap_and_saves_everything(env):
    prod("renter.feat_renter")
    out = env.say(U1, FULL_VI)
    # RENTERCOPY 07/12 (Khanh): the date question comes first; the harness answers "not sure" (cb_harness.auto_move_in)
    # RBOTFREE 14/12: then "anything else?", which the harness skips (cb_harness.auto_free).
    # EMBERSTEPS 15/12: this text names no home type, so the type question comes first (the harness answers "any type"): 4 replies
    assert len(out) == 4 and datas(out[:1], "rb:pt:") and datas(out[1:2], "rb:mi:") and datas(out[2:3], "rb:fr:")
    assert not datas(out, "rb:bud:") and not datas(out, "rb:bed:") and not datas(out, "rb:area:")
    ok = data_with(out, "rb:ok:")
    d = env.draft(U1)
    assert d["step"] == "confirm" and ok == "rb:ok:" + d["token"] and len(ok.encode()) <= 64
    assert datas(out, "rb:edit:") and datas(out, "rb:no:")
    env.clock.advance(minutes=3)
    after = env.tap(U1, ok)
    rows = env.reqs(U1)
    assert len(rows) == 1
    r = rows[0]
    assert r["status"] == "open" and r["phone"] is None and r["language"] == "vi"
    assert r["created_at"] == pytest.approx(env.clock.ts()) and r["expires_at"] == pytest.approx(env.clock.ts() + 7 * 86400)
    assert r["original_text"] == FULL_VI
    pf = json.loads(r["parsed_fields"])
    assert pf["max_price"] == 15_000_000 and pf["bedrooms"] == 2 and pf["district"] == "Sơn Trà"
    assert pf["accepted_bedrooms"] == [2] 
    assert env.draft(U1) is None
    q = env.queue()
    assert len(q) == 1 and q[0]["kind"] == "renter_request_created" and q[0]["request_id"] == r["id"]
    assert set(json.loads(q[0]["payload"])) == {"request_id", "language"}
    assert not datas(after, "rb:nb:")          # the count buttons are gone (pinned in tests/acceptance/leadprio)
    assert "max_brokers" not in pf             # no mutable cap is stored: the cap is fixed at 5


def test_saved_request_has_virtual_owner_with_all_choices_and_nothing_goes_to_brokers(env):
    prod("renter.feat_renter")
    env.say(U1, AREA_ONLY_VI)
    t = tok(env, U1)
    env.tap(U1, "rb:bud:%s:15" % t)
    for v in ("studio", "2"):
        env.tap(U1, "rb:bed:%s:%s" % (t, v))
    out = env.tap(U1, "rb:bed:%s:done" % t)
    env.tap(U1, data_with(out, "rb:ok:"))
    rid = env.reqs(U1)[0]["id"]
    from db import renter
    c = env.q("SELECT * FROM clients WHERE id=?", renter.VIRTUAL_CLIENT_PREFIX + rid)
    assert len(c) == 1 and c[0]["broker_id"] == renter.PLATFORM_BROKER_ID and c[0]["budget_max"] == 15_000_000
    assert set(json.loads(c[0]["accepted_bedrooms"])) == {"studio", 2}
    assert "Sơn Trà" in c[0]["accepted_areas"]
    assert env.count("match_requests") == 0
    assert all(o["uid"] == U1 for o in env.out)


def test_questions_follow_budget_bedrooms_area_order_and_progress_lives_in_the_db(env):
    prod("renter.feat_renter")
    out = env.say(U1, AREA_ONLY_VI)
    d = env.draft(U1)
    assert d["step"] == "budget" and d["parsed"].get("district") == "Sơn Trà"
    opts = datas(out, "rb:bud:")
    assert sorted(int(o.rsplit(":", 1)[1]) for o in opts) == [5, 8, 10, 15, 20, 30]
    assert all(o.startswith("rb:bud:" + d["token"] + ":") and len(o.encode()) <= 64 for o in opts)
    out = env.tap(U1, "rb:bud:" + d["token"] + ":15")
    d = env.draft(U1)
    assert d["step"] == "bedrooms" and d["parsed"]["max_price"] == 15_000_000
    assert code_set(out, "rb:bed:") == set(PICK) | {"done"}
    out = env.tap(U1, "rb:bed:%s:studio" % d["token"])
    assert env.draft(U1)["step"] == "bedrooms" and env.draft(U1)["parsed"]["accepted_bedrooms"] == ["studio"]
    out = env.tap(U1, "rb:bed:%s:done" % d["token"])
    d = env.draft(U1)
    assert d["step"] == "confirm"                                    # the area was read: not asked again
    assert data_with(out, "rb:ok:" + d["token"])


def test_bedrooms_and_areas_take_many_choices_a_toggle_and_a_done_button(env):
    prod("renter.feat_renter")
    ask_flow(env, U1, "en")
    t = tok(env, U1)
    env.tap(U1, "rb:bud:%s:10" % t, "en")
    for v in ("1", "2", "4+", "2"):                                   # 2 is toggled off again
        env.tap(U1, "rb:bed:%s:%s" % (t, v), "en")
    assert set(env.draft(U1)["parsed"]["accepted_bedrooms"]) == {1, "4+"}
    out = env.tap(U1, "rb:bed:%s:done" % t, "en")
    assert env.draft(U1)["step"] == "area" and code_set(out, "rb:area:") == {
        "haichau", "thanhkhe", "sontra", "nguhanhson", "lienchieu", "camle", "done"}
    for v in ("sontra", "haichau"):
        env.tap(U1, "rb:area:%s:%s" % (t, v), "en")
    assert env.draft(U1)["step"] == "area"
    out = env.tap(U1, "rb:area:%s:done" % t, "en")
    d = env.draft(U1)
    assert d["step"] == "confirm" and [a["district"] for a in d["parsed"]["areas"]] == ["Sơn Trà", "Hải Châu"]
    env.tap(U1, data_with(out, "rb:ok:"), "en")
    r = json.loads(env.reqs(U1)[0]["parsed_fields"])
    assert set(r["accepted_bedrooms"]) == {1, "4+"} and {a["district"] for a in r["areas"]} == {"Sơn Trà", "Hải Châu"}


def test_done_with_nothing_chosen_is_refused(env):
    prod("renter.feat_renter")
    ask_flow(env, U1, "en")
    t = tok(env, U1)
    env.tap(U1, "rb:bud:%s:10" % t, "en")
    n = len(env.out)
    env.tap(U1, "rb:bed:%s:done" % t, "en")
    assert env.draft(U1)["step"] == "bedrooms" and env.last_answers and (env.last_answers[-1]["text"] or "").strip()
    assert len(env.out) == n


@pytest.mark.parametrize("lang", ["en", "ru", "zh", "ko"])
def test_button_only_flow_in_every_language_never_falls_back_to_vietnamese(env, lang):
    prod("renter.feat_renter")
    code = TG_CODE[lang]
    seen = ask_flow(env, U1, lang)                          # text + mode tap
    steps = [("rb:bud:", ["10"], None), ("rb:bed:", ["2", "3"], "done"), ("rb:area:", ["sontra"], "done")]
    taps = 2
    for prefix, values, done in steps:
        assert lang_ok(seen[-1]["text"], lang) and labels_ok(seen, lang), (lang, prefix)
        t = tok(env, U1)
        assert data_with(seen, prefix + t + ":" + values[0]), (lang, prefix)
        for v in values:
            seen = env.tap(U1, "%s%s:%s" % (prefix, t, v), code)
            taps += 1
        if done:
            seen = env.tap(U1, "%s%s:%s" % (prefix, t, done), code)
            taps += 1
    assert lang_ok(seen[-1]["text"], lang) and labels_ok(seen, lang)
    after = env.tap(U1, data_with(seen, "rb:ok:"), code)
    taps += 1
    assert taps == 9 and labels_ok(after, lang)
    r = env.reqs(U1)[0]
    pf = json.loads(r["parsed_fields"])
    assert r["language"] == lang and pf["max_price"] == 10_000_000 and set(pf["accepted_bedrooms"]) == {2, 3}
    assert pf["district"] == "Sơn Trà"
    assert not any(has_vi(o["text"]) for o in env.out)


def test_short_number_answers_the_pending_question(env):
    prod("renter.feat_renter")
    env.say(U1, AREA_ONLY_VI)
    env.say(U1, "15")
    d = env.draft(U1)
    assert d["step"] == "bedrooms" and d["parsed"]["max_price"] == 15_000_000 and d["parsed"]["district"] == "Sơn Trà"
    out = env.say(U1, "2")
    d = env.draft(U1)
    assert d["step"] == "confirm" and d["parsed"]["accepted_bedrooms"] == [2] and data_with(out, "rb:ok:" + d["token"])


def test_longer_text_is_merged_and_only_read_fields_overwrite(env):
    prod("renter.feat_renter")
    env.say(U1, AREA_ONLY_VI)
    env.say(U1, "Cần 2 phòng ngủ, giá dưới 12 triệu")
    d = env.draft(U1)
    assert d["step"] == "confirm" and d["parsed"]["max_price"] == 12_000_000
    assert d["parsed"]["district"] == "Sơn Trà" and d["parsed"]["accepted_bedrooms"] == [2]
    old = d["token"]
    env.say(U1, "Tìm nhà ở Hải Châu")
    d = env.draft(U1)
    assert d["parsed"]["district"] == "Hải Châu" and d["parsed"]["max_price"] == 12_000_000
    assert d["parsed"]["accepted_bedrooms"] == [2] and d["token"] != old and d["step"] == "confirm"


def test_a_boarding_room_text_still_asks_for_the_bedroom_count(env):
    prod("renter.feat_renter")
    out = env.say(U1, SAMPLES["vi"][4])                    # "phòng trọ ... Thanh Khê dưới 4 triệu": price + area, no bedrooms
    d = env.draft(U1)
    assert d["step"] == "bedrooms" and d["parsed"]["max_price"] == 4_000_000 and d["parsed"]["district"] == "Thanh Khê"
    assert code_set(out, "rb:bed:") == set(PICK) | {"done"}


def test_text_that_reads_nothing_mid_flow_changes_nothing_and_asks_again(env):
    prod("renter.feat_renter")
    env.say(U1, AREA_ONLY_VI)
    before = env.draft(U1)
    out = env.say(U1, "Xin chào bạn")
    d = env.draft(U1)
    assert d["parsed"] == before["parsed"] and d["step"] == "budget" and datas(out, "rb:bud:" + d["token"])


def test_edit_keeps_fields_and_makes_the_old_ok_button_stale(env):
    # 1e44f422 (UX bot khách đợt 1, 1.3): Rewrite no longer clears the read fields - they stay until new text
    # arrives and is merged on top (pinned in ux_renter_bot/test_uxr_confirm_first.py). What stays from CB1:
    # the confirm button shown before Rewrite must not save anything once the draft went back to writing.
    prod("renter.feat_renter")
    env.say(U1, FULL_VI)
    d = env.draft(U1)
    assert d["parsed"], "setup: the request was read"
    env.tap(U1, "rb:edit:" + d["token"])
    d2 = env.draft(U1)
    assert d2["step"] == "text" and d2["parsed"] == d["parsed"]
    env.tap(U1, "rb:ok:" + d["token"])
    assert env.reqs(U1) == [] and env.last_answers


# =============================== brokers count (after confirm) ===============================
def _posted(env, uid=U1):
    out = env.say(uid, FULL_VI)
    after = env.tap(uid, data_with(out, "rb:ok:"))
    return env.reqs(uid)[-1]["id"], after


def test_broker_count_choice_is_gone_and_a_stale_tap_changes_nothing(env):
    # Owner 2/11: cap fixed at 5. Full absence is pinned in tests/acceptance/leadprio; minimal checks kept here.
    prod("renter.feat_renter")
    rid, after = _posted(env)
    assert len(env.queue()) == 1
    assert not datas(after, "rb:nb:")
    assert "max_brokers" not in json.loads(env.reqs(U1)[0]["parsed_fields"])
    for uid, data in ((U1, "rb:nb:%s:10" % rid), (U1, "rb:nb:%s:3" % rid), (U2, "rb:nb:%s:10" % rid),
                      (U1, "rb:nb:%s:7" % rid), (U1, "rb:nb:%s:abc" % rid), (U1, "rb:nb:%s" % rid),
                      (U1, "rb:nb:rr:nope:10")):
        env.tap(uid, data)
        assert "max_brokers" not in json.loads(env.reqs(U1)[0]["parsed_fields"]), data
    env.tap(U1, "rb:closeyes:" + rid)
    env.tap(U1, "rb:nb:%s:10" % rid)
    assert "max_brokers" not in json.loads(env.reqs(U1)[0]["parsed_fields"])
    assert len(env.reqs(U1)) == 1 and len(env.queue()) == 1


# =============================== button edge cases (R11) =====================================
def test_old_message_button_after_a_new_text_is_stale_and_changes_nothing(env):
    prod("renter.feat_renter")
    env.say(U1, AREA_ONLY_VI)
    old = tok(env, U1)
    env.say(U1, AREA_ONLY_VI)
    new = tok(env, U1)
    assert new != old
    n = len(env.out)
    env.tap(U1, "rb:bud:" + old + ":15")
    d = env.draft(U1)
    assert d["token"] == new and d["step"] == "budget" and "max_price" not in d["parsed"]
    assert len(env.out) == n and env.last_answers and (env.last_answers[0]["text"] or "").strip()


def test_tapping_the_same_answer_twice_advances_only_once(env):
    prod("renter.feat_renter")
    env.say(U1, AREA_ONLY_VI)
    t = tok(env, U1)
    env.tap(U1, "rb:bud:" + t + ":15")
    n = len(env.out)
    env.tap(U1, "rb:bud:" + t + ":15")
    d = env.draft(U1)
    assert d["step"] == "bedrooms" and d["parsed"]["max_price"] == 15_000_000
    assert len(env.out) == n and env.last_answers


def test_a_mode_button_tapped_after_the_flow_moved_on_is_stale(env):
    prod("renter.feat_renter")
    env.cmd(U1, "start", "vi")
    t = tok(env, U1)
    mode_tap(env, U1, "ask")
    env.tap(U1, "rb:bud:%s:15" % t)
    n = len(env.out)
    env.tap(U1, "rb:mode:%s:text" % t)
    assert env.draft(U1)["step"] == "bedrooms" and len(env.out) == n and env.last_answers


def test_confirm_twice_makes_one_request_and_one_queue_row(env):
    prod("renter.feat_renter")
    ok = data_with(env.say(U1, FULL_VI), "rb:ok:")
    env.tap(U1, ok)
    env.tap(U1, ok)
    assert len(env.reqs(U1)) == 1 and len(env.queue()) == 1 and env.last_answers


def test_confirm_still_works_after_the_modules_are_reloaded(env):
    prod("renter.feat_renter")
    ok = data_with(env.say(U1, FULL_VI), "rb:ok:")
    for name in ("renter.renter_text", "renter.renter_rules", "renter.feat_renter"):
        importlib.reload(sys.modules[name])
    env.tap(U1, ok)
    assert len(env.reqs(U1)) == 1


def test_another_accounts_button_changes_nothing(env):
    prod("renter.feat_renter")
    ok = data_with(env.say(U1, FULL_VI), "rb:ok:")
    t = tok(env, U1)
    env.tap(U2, ok)                                   # U2 has no draft
    env.say(U3, AREA_ONLY_VI)
    u3 = env.draft(U3)
    env.tap(U3, ok)                                   # U3 has a draft with another token
    assert env.reqs(U1) == [] and env.reqs(U2) == [] and env.reqs(U3) == []
    assert env.draft(U1)["token"] == t and env.draft(U3)["token"] == u3["token"] and env.draft(U3)["step"] == "budget"
    env.tap(U1, ok)
    assert len(env.reqs(U1)) == 1


def test_malformed_callbacks_never_crash_or_change_state(env):
    prod("renter.feat_renter")
    env.say(U1, AREA_ONLY_VI)
    d = env.draft(U1)
    t = d["token"]
    bad = [f"rb:bud:{t}:999", f"rb:bud:{t}:abc", f"rb:bud:{t}", "rb:bud:", "rb:", "rb", f"rb:zzz:{t}:1",
           f"rb:bed:{t}:2", f"rb:ok:{t}", f"rb:lang:{t}:xx", f"rb:mode:{t}:text", f"rb:area:{t}:done",
           "rb:bud:" + "x" * 80 + ":15", ""]
    for data in bad:
        env.tap(U1, data)
        assert env.last_answers, data
    after = env.draft(U1)
    assert after["token"] == t and after["step"] == "budget" and after["parsed"] == d["parsed"]
    assert env.reqs(U1) == []
    env.tap(U1, "rb:bud:%s:15" % t)
    for data in (f"rb:bed:{t}:9", f"rb:bed:{t}:abc", f"rb:bed:{t}", f"rb:bed:{t}:8+"):
        env.tap(U1, data)
        assert env.last_answers, data
    assert env.draft(U1)["parsed"].get("accepted_bedrooms", []) == [] and env.draft(U1)["step"] == "bedrooms"


# =============================== 24 hour draft ===============================================
def test_draft_still_valid_just_inside_24_hours(env):
    prod("renter.feat_renter")
    ok = data_with(env.say(U1, FULL_VI), "rb:ok:")
    env.clock.advance(hours=23, minutes=59)
    env.tap(U1, ok)
    assert len(env.reqs(U1)) == 1


def test_expired_draft_creates_nothing_and_is_removed(env):
    prod("renter.feat_renter")
    ok = data_with(env.say(U1, FULL_VI), "rb:ok:")
    env.clock.advance(hours=24, seconds=1)
    out = env.tap(U1, ok)
    assert env.reqs(U1) == [] and env.draft(U1) is None and env.last_answers
    assert not datas(out, "rb:ok:")


def test_new_text_after_expiry_starts_a_fresh_draft_without_merging_old_fields(env):
    prod("renter.feat_renter")
    env.say(U1, FULL_VI)
    old = tok(env, U1)
    env.clock.advance(hours=25)
    env.say(U1, AREA_ONLY_VI)
    d = env.draft(U1)
    assert d["token"] != old and d["step"] == "budget" and "bedrooms" not in d["parsed"]
    assert d["created_at"] == pytest.approx(env.clock.ts()) and d["expires_at"] == pytest.approx(env.clock.ts() + 86400)


# =============================== caps, view, close ===========================================
def test_open_request_blocks_a_second_one_and_offers_close(env):
    prod("renter.feat_renter")
    rid, _ = _posted(env)
    out = env.say(U1, FULL_VI)
    assert data_with(out, "rb:close:" + rid) and not datas(out, "rb:ok:")
    assert env.draft(U1) is None and len(env.reqs(U1)) == 1
    out = env.cmd(U1, "start")
    assert data_with(out, "rb:close:" + rid)


def test_close_needs_two_taps_and_a_second_close_says_already_closed(env):
    prod("renter.feat_renter")
    rid, _ = _posted(env)
    out = env.tap(U1, "rb:close:" + rid)
    assert data_with(out, "rb:closeyes:" + rid) and data_with(out, "rb:closeno:" + rid)
    assert env.reqs(U1)[0]["status"] == "open"
    confirm_msg = 900_001
    first = env.tap(U1, "rb:closeyes:" + rid, message_id=confirm_msg)
    assert env.reqs(U1)[0]["status"] == "closed" and first
    assert env.q("SELECT status FROM clients WHERE id=?", "renter-client:" + rid)[0]["status"] == "cancelled"
    n_queue = len(env.queue())
    # BTNLOCK 3ab76f13 (24/11): rb:closeyes is a kind-G lock - a second tap on the SAME message is answered by the
    # lock and never reaches the close again.
    again = env.tap(U1, "rb:closeyes:" + rid, message_id=confirm_msg)
    assert env.reqs(U1)[0]["status"] == "closed" and env.last_answers
    assert again == [], f"the locked button reached the close again: {again}"
    assert len(env.queue()) == n_queue
    # A Close button on another message (an older view) still says the request is already closed.
    second = env.tap(U1, "rb:closeyes:" + rid)
    assert env.reqs(U1)[0]["status"] == "closed" and env.last_answers
    assert second and second[0]["text"] != first[0]["text"]
    assert len(env.queue()) == n_queue


def test_another_account_cannot_close_my_request(env):
    prod("renter.feat_renter")
    rid, _ = _posted(env)
    env.tap(U2, "rb:closeyes:" + rid)
    assert env.reqs(U1)[0]["status"] == "open" and env.last_answers
    env.tap(U1, "rb:closeyes:rr:doesnotexist")
    assert env.reqs(U1)[0]["status"] == "open"


def test_three_requests_in_seven_days_then_allowed_again(env):
    prod("renter.feat_renter")
    for _ in range(3):
        rid, _out = _posted(env)
        env.clock.advance(hours=1)
        env.tap(U1, "rb:closeyes:" + rid)
    assert len(env.reqs(U1)) == 3
    out = env.say(U1, FULL_VI)
    assert len(out) == 1 and not datas(out, "rb:ok:") and not datas(out, "rb:bud:")
    assert env.draft(U1) is None and len(env.reqs(U1)) == 3
    first = env.reqs(U1)[0]["created_at"]
    env.clock.now = type(env.clock.now).fromtimestamp(first + 7 * 86400 + 1800, VN)
    out = env.say(U1, FULL_VI)
    assert data_with(out, "rb:ok:") and env.draft(U1)["step"] == "confirm"


@pytest.mark.parametrize("case", ["open", "limit"])
def test_value_errors_at_confirm_become_customer_messages(env, case):
    prod("renter.feat_renter")
    from db import renter
    ok = data_with(env.say(U1, FULL_VI), "rb:ok:")
    pf = {"max_price": 1e7, "bedrooms": 1, "district": "Hải Châu"}
    now = env.clock.ts()
    if case == "open":
        renter.create_request(U1, "", pf, "x", now=now, path=env.path)
    else:
        for days in (3, 2, 1):
            rid = renter.create_request(U1, "", pf, "x", now=now - days * 86400, path=env.path)
            renter.close_request(rid, path=env.path)
    before = len(env.reqs(U1))
    out = env.tap(U1, ok)
    assert len(env.reqs(U1)) == before and env.queue() == []
    shown = " ".join(o["text"] for o in out)
    assert out and "renter_" not in shown and "ValueError" not in shown and "Traceback" not in shown
    assert not datas(out, "rb:ok:")


def test_my_and_cancel_commands(env):
    prod("renter.feat_renter")
    out = env.cmd(U1, "my")
    assert len(out) == 1 and not datas(out, "rb:close:")
    out = env.cmd(U1, "cancel")
    assert len(out) == 1
    env.say(U1, AREA_ONLY_VI)
    assert env.draft(U1)
    env.cmd(U1, "cancel")
    assert env.draft(U1) is None
    rid, _ = _posted(env, U2)
    assert data_with(env.cmd(U2, "my"), "rb:close:" + rid)


# =============================== bad input, privacy, clock ===================================
@pytest.mark.parametrize("what", ["blank", "photo", "sticker"])
def test_non_text_input_gets_one_reply_in_the_users_language_and_no_state(env, what):
    prod("renter.feat_renter")
    if what == "blank":
        out = env.say(U1, "   ", "ko")
    else:
        out = env.media(U1, what, "ko")
    assert len(out) == 1 and lang_ok(out[0]["text"], "ko")
    assert env.draft(U1) is None and env.reqs(U1) == []


def test_group_chat_messages_are_ignored(env):
    prod("renter.feat_renter")
    assert env.say(U1, FULL_VI, chat="group") == []
    assert env.draft(U1) is None


def test_contacts_are_never_stored_echoed_or_asked(env):
    prod("renter.feat_renter")
    text = FULL_VI + ", zalo 0905 123 456 hoặc +84 905.123.456, @minhthu_90"
    out = env.say(U1, text)
    d = env.draft(U1)
    assert "905" not in d["original_text"] and "minhthu" not in d["original_text"]
    assert d["parsed"]["max_price"] == 15_000_000
    out += env.tap(U1, data_with(out, "rb:ok:"))
    r = env.reqs(U1)[0]
    assert r["phone"] is None and "905" not in r["original_text"] and "minhthu" not in r["original_text"]
    assert "15" in r["original_text"]
    squashed = [re.sub(r"\D", "", o["text"]) for o in env.out]
    assert not any("905123456" in s or "84905123456" in s for s in squashed)
    assert not any("minhthu" in o["text"] for o in env.out)
    assert not any(getattr(b, "request_contact", False) for o in env.out for b in markup_buttons(o["markup"]))
    # the request id is random hex and can hold 9 digits by chance: look at the payload without it
    payloads = [{k: v for k, v in json.loads(q["payload"]).items() if k != "request_id"} for q in env.queue()]
    assert not re.search(r"\d{9}|905|minhthu", json.dumps(payloads))


def test_reader_gets_the_vietnam_clock_not_the_host_date(env):
    prod("renter.feat_renter")
    import datetime as dt
    env.clock.now = dt.datetime(2026, 12, 31, 18, 0, tzinfo=dt.timezone.utc).astimezone(VN)   # 01:00 on 1 Jan in Vietnam
    env.say(U1, FULL_VI + ", dọn vào ngày 31/12")
    assert env.draft(U1)["parsed"].get("move_in") == "2027-12-31"


# =============================== AI reader (demand_ai), faked at the HTTP layer ===============
AI_OK = {"max_price_vnd": 12_000_000, "bedrooms": [1, 2], "districts": ["Hải Châu", "Son Tra"], "move_in": None}
# TAIL4 G2 cb1 (12/11): demand_ai now keeps only AI bedroom options the text supports (.coord/tail4/spec.md 2.2), so the
# text given with AI_OK names 1-2 bedrooms (SAMPLES["ru"][0] says only "2 спальнями").
RU_1_2 = "Ищу квартиру с 1-2 спальнями в Хайчау или Шон Тра до 12 миллионов донгов в месяц"


def test_ai_request_shape_model_key_timeout_and_length_cap(env):
    da = prod("ai.demand_ai")
    ai = env.ai(AI_OK)
    out = da.read_demand("x " * 5000, T0)
    assert len(ai.calls) == 1
    c = ai.calls[0]
    assert c["body"]["model"] == "claude-haiku-5-5" and c["headers"]["x-api-key"] == "k-test" and c["timeout"] == 8
    assert 0 < len(ai.sent_text()) <= 2000 and c["body"].get("system")
    assert isinstance(out, dict)


def test_ai_values_come_back_in_the_reader_shape_and_catalogue_names(env):
    da = prod("ai.demand_ai")
    env.ai(AI_OK)
    p = da.read_demand(RU_1_2, T0)
    assert p["max_price"] == 12_000_000 and p["bedrooms"] == 1 and p["bedroom_options"] == [1, 2]
    assert [a["district"] for a in p["areas"]] == ["Hải Châu", "Sơn Trà"] and p["district"] == "Hải Châu"


def test_ai_values_that_fail_the_checks_are_left_empty(env):
    da = prod("ai.demand_ai")
    env.ai({"max_price_vnd": 5, "bedrooms": [99, -1], "districts": ["Atlantis"]})
    assert da.read_demand("xin chào", T0) == {}
    env.ai({"max_price_vnd": 9_000_000_000, "bedrooms": ["x"], "districts": []})
    assert da.read_demand("xin chào", T0) == {}
    env.ai({"max_price_vnd": 9_000_000, "bedrooms": [99], "districts": ["Atlantis", "Son Tra"]})
    p = da.read_demand("xin chào", T0)
    assert p["max_price"] == 9_000_000 and "bedrooms" not in p and [a["district"] for a in p["areas"]] == ["Sơn Trà"]


@pytest.mark.parametrize("failure", ["timeout", "urlerror", "not_json", "broken_json", "no_key"])
def test_ai_failures_fall_back_to_the_rules(env, failure):
    da = prod("ai.demand_ai")
    import urllib.error
    if failure == "no_key":
        ai = env.ai(AI_OK)
        env.mp.delenv("ANTHROPIC_API_KEY")
    else:
        reply = {"timeout": TimeoutError("slow"), "urlerror": urllib.error.URLError("down"),
                 "not_json": "I cannot help with that", "broken_json": '{"max_price_vnd": 12'}[failure]
        ai = env.ai(reply)
    p = da.read_demand(FULL_VI, T0)
    assert p["max_price"] == 15_000_000 and p["bedrooms"] == 2 and p["district"] == "Sơn Trà"
    assert len(ai.calls) == (0 if failure == "no_key" else 1)


def test_ai_gets_no_phone_zalo_or_username_but_keeps_the_budget(env):
    da = prod("ai.demand_ai")
    ai = env.ai(AI_OK)
    da.read_demand("Cần 2PN Sơn Trà dưới 15.000.000, zalo 0905 123 456, +84 905.123.456, @minhthu_90, "
                   "ngân sách 12000000-15000000", T0)
    sent = ai.sent_text()
    assert "905" not in sent and "minhthu" not in sent
    assert "15.000.000" in sent and "12000000-15000000" in sent and "2PN" in sent
    blob = json.dumps(ai.calls[0]["body"], ensure_ascii=False)         # the whole HTTP body, not only the user message
    assert not re.search(r"0905|905[ .\-]?123|84905|minhthu", blob)


def test_the_bot_never_puts_a_phone_or_username_into_the_ai_http_body(env):
    prod("renter.feat_renter")
    ai = env.ai(AI_OK)
    env.say(U1, SAMPLES["ru"][0] + " Zalo 0905 123 456, +84 905.123.456, @minhthu_90", "ru")
    assert len(ai.calls) == 1
    blob = json.dumps(ai.calls[0]["body"], ensure_ascii=False)
    assert not re.search(r"0905|905[ .\-]?123|84905|minhthu", blob)
    assert "15" in ai.sent_text()                                       # the budget text still goes through


def test_the_bot_reads_with_the_ai_in_a_worker_thread_and_goes_straight_to_the_summary(env):
    prod("renter.feat_renter")
    ai = env.ai(AI_OK)
    out = env.say(U1, RU_1_2, "ru")
    d = env.draft(U1)
    assert d["step"] == "confirm" and d["parsed"]["max_price"] == 12_000_000
    assert set(d["parsed"]["accepted_bedrooms"]) == {1, 2} and len(d["parsed"]["areas"]) == 2
    assert data_with(out, "rb:ok:" + d["token"]) and lang_ok(out[-1]["text"], "ru")
    assert ai.threads and ai.threads[0] != threading.main_thread().ident


def test_a_partly_read_ai_answer_asks_only_the_missing_field(env):
    prod("renter.feat_renter")
    env.ai({"max_price_vnd": 8_000_000, "bedrooms": None, "districts": ["Sơn Trà"]})
    out = env.say(U1, SAMPLES["zh"][1], "zh-hans")
    d = env.draft(U1)
    assert d["step"] == "bedrooms" and d["parsed"]["max_price"] == 8_000_000 and lang_ok(out[-1]["text"], "zh")


def test_ai_that_reads_nothing_gives_the_two_choices(env):
    prod("renter.feat_renter")
    env.ai({"max_price_vnd": None, "bedrooms": None, "districts": None})
    out = env.say(U1, SAMPLES["ko"][4], "ko")
    assert env.draft(U1)["step"] == "mode" and code_set(out, "rb:mode:") == {"text", "ask"}


def _budget_world(env, monkeypatch):
    """SEC3a: the allowance now lives in ai_budget (10 a day, notice through _deliver); same clock as the env."""
    from ai import ai_budget
    sent = []
    monkeypatch.setattr(ai_budget, "_now", env.clock.ts)
    monkeypatch.setattr(ai_budget, "_spawn", lambda fn, *a, **k: fn(*a, **k))
    monkeypatch.setattr(ai_budget, "_deliver", lambda role, chat_id, text: sent.append((role, int(chat_id), text)) or True)
    return sent


def test_ai_allowance_is_10_calls_a_day_and_the_customer_is_told(env, monkeypatch):
    rt = prod("renter.renter_text")
    prod("renter.feat_renter")
    sent = _budget_world(env, monkeypatch)
    from ai import ai_budget_text
    ai = env.ai({"max_price_vnd": 12_000_000})
    for i in range(10):
        env.say(U1, "Ищу квартиру номер %d" % i, "ru")
    assert len(ai.calls) == 10
    out = env.say(U1, "Ищу квартиру одиннадцатый раз", "ru")
    assert len(ai.calls) == 10                                  # the 11th text is read by the rules only
    assert not any(rt.get("ai_limit", "ru") in o["text"] for o in out)   # no notice in the chat flow any more
    assert sent == [("renter", U1, ai_budget_text.text("renter_cap", "ru"))]
    env.say(U2, "Ищу квартиру", "ru")
    assert len(ai.calls) == 11                                  # another account has its own allowance


def test_cancelling_the_draft_does_not_reset_the_ai_count_and_it_survives_a_reload(env, monkeypatch):
    prod("renter.feat_renter")
    _budget_world(env, monkeypatch)
    ai = env.ai({"max_price_vnd": 12_000_000})
    for i in range(10):
        env.say(U1, "Ищу квартиру номер %d" % i, "ru")
        env.cmd(U1, "cancel", "ru")                             # cancel + a new draft within the day
    for name in ("renter.renter_rules", "renter.feat_renter"):
        importlib.reload(sys.modules[name])                     # the count lives in the DB, not in memory
    env.say(U1, "Ищу квартиру снова", "ru")
    assert len(ai.calls) == 10
    env.clock.advance(hours=24, seconds=1)
    env.say(U1, "Ищу квартиру позже", "ru")
    assert len(ai.calls) == 11                                  # the Vietnam day rolls over


def test_a_saved_and_closed_request_gives_the_next_request_a_fresh_allowance(env):
    prod("renter.feat_renter")
    ai = env.ai({"max_price_vnd": 12_000_000, "bedrooms": [2], "districts": ["Sơn Trà"]})
    for i in range(5):
        # TAIL4 G2 cb1: the fake AI answers [2] bedrooms, so the text must say 2 bedrooms
        out = env.say(U1, "Ищу квартиру с 2 спальнями, номер %d" % i, "ru")
    env.tap(U1, data_with(out, "rb:ok:"), "ru")
    rid = env.reqs(U1)[0]["id"]
    env.tap(U1, "rb:closeyes:" + rid, "ru")
    env.say(U1, "Ищу другую квартиру", "ru")
    assert len(ai.calls) == 6


# ---- owner decision 30/10: say that the request is finalised in the first message ----------
def test_note_kind_is_a_pure_flagged_function_defaulting_to_the_temporary_wording():
    rt = prod("renter.renter_text")
    assert rt.edit_note_kind() == "edit_note_temp"
    assert rt.edit_note_kind(miniapp_edit=False) == "edit_note_temp"
    assert rt.edit_note_kind(miniapp_edit=True) == "edit_note_miniapp"
    for lang in LANGS:
        assert rt.get("edit_note_temp", lang) != rt.get("edit_note_miniapp", lang)


@pytest.mark.parametrize("ready", [False, True])
def test_the_note_is_on_the_confirmation_only_not_the_write_invitation(env, monkeypatch, ready):
    rt = prod("renter.renter_text")
    prod("renter.feat_renter")
    rr = prod("renter.renter_rules")
    monkeypatch.setattr(rr, "MINIAPP_EDIT_READY", ready, raising=False)
    note = rt.get(rt.edit_note_kind(miniapp_edit=ready), "vi")
    other = rt.get(rt.edit_note_kind(miniapp_edit=not ready), "vi")
    env.cmd(U1, "start", "vi")
    invite = mode_tap(env, U1, "text")
    # CARD2 20/11: the "finalise it now" note was said twice; it now lives on the confirm card only.
    assert not any(note in o["text"] or other in o["text"] for o in invite)
    summary = env.say(U1, FULL_VI)
    assert any(note in o["text"] for o in summary) and not any(other in o["text"] for o in summary)


def test_a_confirmed_request_leaves_no_draft_behind(env):
    prod("renter.feat_renter")
    ok = data_with(env.say(U1, FULL_VI), "rb:ok:")
    assert env.draft(U1) is not None
    env.tap(U1, ok)
    assert len(env.reqs(U1)) == 1
    assert env.draft(U1) is None


def test_an_unlisted_create_error_reads_as_the_stale_message_not_a_raw_code(env, monkeypatch):
    prod("renter.feat_renter")
    rules, txt, renter = prod("renter.renter_rules"), prod("renter.renter_text"), prod("db.renter")
    ok = data_with(env.say(U1, FULL_VI), "rb:ok:")

    def boom(*a, **k):
        raise ValueError("renter_some_future_error")

    monkeypatch.setattr(renter, "create_request", boom)
    out = env.tap(U1, ok)
    shown = " ".join(o["text"] for o in out)
    assert txt.get("stale", "vi") in shown
    assert "renter_some_future_error" not in shown
    # the rules layer itself hands back the stale reason, not the raw error text
    draft = env.draft(U1)
    result = rules.submit_draft(U1, draft["token"], "", env.clock.now)
    assert result == {"ok": False, "reason": "stale"}


# ---- budget unit must be readable (owner request 30/10): summary line and budget buttons carry the currency unit ----
def _summary_for(env, uid, lang, vnd):
    prod("renter.feat_renter")
    env.ai({"max_price_vnd": vnd, "bedrooms": [2], "districts": ["Son Tra"]})
    out = env.say(uid, SAMPLES[lang][0], TG_CODE[lang])
    assert data_with(out, "rb:ok:"), "the sentence must reach the confirm step"
    return " ".join(o["text"] for o in out)


def _budget_labels(env, uid, lang):
    prod("renter.feat_renter")
    env.cmd(uid, "start", TG_CODE[lang])
    out = mode_tap(env, uid, "ask", TG_CODE[lang])
    return [label for label, data in all_buttons(out) if data and data.startswith("rb:bud:")]


@pytest.mark.parametrize("lang,must_have", [
    ("zh", ["1500", "万", "越南盾"]),
    ("ko", ["1500", "만", "동"]),
    ("ru", ["15", "млн", "VND"]),
    ("en", ["15", "million", "VND"]),
    ("vi", ["15", "triệu"]),
])
def test_confirm_summary_shows_a_15_million_budget_with_its_currency_unit(env, lang, must_have):
    shown = _summary_for(env, U1, lang, 15_000_000)
    for piece in must_have:
        assert piece in shown, (lang, piece, shown)


def test_confirm_summary_zh_shows_12_5_million_as_1250_wan(env):
    shown = _summary_for(env, U1, "zh", 12_500_000)
    assert "1250" in shown and "万" in shown and "越南盾" in shown


def test_zh_budget_buttons_read_in_wan_not_in_millions(env):
    labels = _budget_labels(env, U1, "zh")
    assert labels and "1500万" in labels
    assert not any("百万" in x or "백만" in x for x in labels)


def test_ko_budget_buttons_read_in_man_not_in_millions(env):
    labels = _budget_labels(env, U1, "ko")
    assert labels and "1500만" in labels
    assert not any("百万" in x or "백만" in x for x in labels)


@pytest.mark.parametrize("lang", LANGS)
def test_no_budget_prints_no_currency_unit(env, lang):
    rt = prod("renter.renter_text")
    shown = rt.money(None, lang)
    assert not re.search(r"\d", shown)
    for unit in ("VND", "triệu", "million", "млн", "万", "만", "越南盾", "동"):
        assert unit not in shown, (lang, shown)


@pytest.mark.parametrize("lang,shown", [("vi", "12,5 triệu"), ("ru", "12,5 млн"), ("en", "12.5 million")])
def test_a_decimal_budget_uses_the_decimal_mark_of_the_customers_language(env, lang, shown):
    assert shown in prod("renter.renter_text").money(12.5, lang)


@pytest.mark.parametrize("lang,place", [("vi", "Đà Nẵng"), ("en", "Da Nang"), ("ru", "Дананг"),
                                        ("zh", "岘港"), ("ko", "다낭")])
def test_the_area_step_tells_the_customer_listings_are_only_in_da_nang(env, lang, place):
    assert place in prod("renter.renter_text").get("ask_area", lang)
