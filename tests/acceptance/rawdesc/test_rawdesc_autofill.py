"""RAWDESC auto-fill when a listing is created (owner 07/11 + 08/11, code-spec 3.3-3.5).

Entry point is the real shared save path write_core.submit_listing (bot confirm and web save both go
through it, feat_intake.py:2498/2616, webapp/api.py:660/754).  The AI is FakeAnthropic (no network)."""
import logging
import re

import pytest

pytestmark = pytest.mark.skip(reason="DESCSRC Khanh 08/11: no auto-fill when a listing is created (Q3); the button draft keeps the safety checks (rawdesc3, descsrc)")

from rawdesc_harness import (BROKER, FAKE_KEY, GOOD, GOOD_FEATURES, PARSED_FULL, RAW_EN, RAW_SHORT, has_vi_mark,
                             http_error, need, world)  # noqa: F401


def submit(w, lid):
    from listings import write_core
    return write_core.submit_listing(BROKER, lid, source="bot", duplicate_action="new")


def test_new_listing_gets_vietnamese_description_from_source(world):
    world.inline_spawn()
    lid = world.draft()
    res = submit(world, lid)
    assert res["ok"] and res["kind"] == "submitted", res
    d = world.desc(lid)
    assert GOOD[0] in d and GOOD[1] in d, d
    assert len(world.ai.calls) == 1


def test_saved_vi_post_carries_the_new_description(world):
    """Post text reads parsed.description (post_template.py:277); the vi post auto-made at submit
    (write_core.py:121-130) must not stay without it."""
    world.inline_spawn()
    lid = world.draft()
    submit(world, lid)
    post = world.db.get_saved_post(lid, "vi") or ""
    assert GOOD[0] in post, post


def test_pending_info_listing_also_gets_it_and_ai_runs_once(world):
    """A listing missing a required field is saved as pending_info; it is a real listing too.  Completing
    it later re-enters submit_listing: no second AI call for the same source text."""
    world.inline_spawn()
    parsed = dict(PARSED_FULL)
    parsed.pop("deposit_months")
    lid = world.draft(parsed=parsed)
    first = submit(world, lid)
    assert first["kind"] == "pending_info", first
    assert GOOD[0] in world.desc(lid)
    world.db.update_listing_field(lid, "deposit_months", 1)
    submit(world, lid)
    assert len(world.ai.calls) == 1, len(world.ai.calls)


def test_flag_off_by_default_means_no_call_and_no_text(world, monkeypatch):
    """Owner 08/11: the switch stays OFF until the holdout gate passes."""
    world.inline_spawn()
    monkeypatch.delenv("DESC_AI", raising=False)
    settings = need("db.settings")
    assert "DESC_AI" in settings.REGISTRY, "DESC_AI must be an admin setting (code-spec 3.1)"
    assert settings.get("DESC_AI") is False
    lid = world.draft()
    assert submit(world, lid)["kind"] == "submitted"
    assert world.desc(lid) == "" and world.ai.calls == []


def test_flag_can_be_switched_from_admin_store(world, monkeypatch):
    world.inline_spawn()
    monkeypatch.delenv("DESC_AI", raising=False)
    settings = need("db.settings")
    settings.set("DESC_AI", True, actor=7300)
    lid = world.draft()
    submit(world, lid)
    assert GOOD[0] in world.desc(lid)


def test_no_api_key_means_nothing_and_listing_still_saved(world, monkeypatch):
    world.inline_spawn()
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    lid = world.draft()
    assert submit(world, lid)["kind"] == "submitted"
    assert world.desc(lid) == "" and world.ai.calls == []


@pytest.mark.parametrize("failure", ["http500", "http400", "timeout", "not_json", "wrong_shape"])
def test_ai_failure_saves_nothing_and_never_blocks_save(world, failure):
    """Owner 08/11: AI error or cap -> store nothing, never block creating the listing."""
    world.inline_spawn()
    world.ai.reply = {"http500": http_error(500), "http400": http_error(400), "timeout": TimeoutError(),
                      "not_json": "Xin lỗi, tôi không làm được.", "wrong_shape": '{"text": 5}'}[failure]
    lid = world.draft()
    res = submit(world, lid)
    assert res["ok"] and res["kind"] == "submitted", res
    assert world.desc(lid) == ""
    assert world.db.get_listing(lid)["status"] == "submitted"


def test_contact_sentence_from_ai_is_cut_other_sentences_kept(world):
    """RAWDESC3: a feature whose vi OR quote carries contact is dropped; the other features stay."""
    world.inline_spawn()
    world.ai.reply = [GOOD_FEATURES[0],
                      {"vi": "nhắn Zalo 0796 795 542 để xem nhà", "quote": "Zalo / WhatsApp / Telegram"},
                      {"vi": "hẹn lịch xem nhà", "quote": "message PT to arrange a viewing"},
                      GOOD_FEATURES[1]]
    lid = world.draft()
    submit(world, lid)
    d = world.desc(lid)
    assert GOOD[0] in d and GOOD[1] in d, d
    assert "zalo" not in d.lower() and len(re.sub(r"\D", "", d)) < 8, d
    assert "xem nhà" not in d, d          # clean vi, but its quote is the contact invitation


def test_all_sentences_leak_means_nothing_saved(world):
    world.inline_spawn()
    world.ai.reply = [{"vi": "liên hệ Mr Nhan qua Zalo", "quote": "Zalo / WhatsApp / Telegram"},
                      {"vi": "nhắn PT để hẹn xem nhà", "quote": "message PT to arrange a viewing"}]
    lid = world.draft()
    submit(world, lid)
    assert world.desc(lid) == ""


def test_english_answer_is_not_saved(world):
    """Owner 07/11 22:25: the description is written in Vietnamese for every listing."""
    world.inline_spawn()
    world.ai.reply = [{"vi": "big balcony facing the river", "quote": "big balcony facing the river"},
                      {"vi": "quiet street", "quote": "Quiet street"}]
    lid = world.draft()
    submit(world, lid)
    assert world.desc(lid) == ""


def test_at_most_three_sentences(world):
    """RAWDESC3: many features still give at most 3 sentences (one per group), ending with '.'."""
    world.inline_spawn()
    world.ai.reply = GOOD_FEATURES + [
        {"vi": "đường yên tĩnh", "quote": "Quiet street"},
        {"vi": "cho phép xe điện", "quote": "Electric vehicles welcome"},
        {"vi": "nội thất đầy đủ", "quote": "fully furnished"},
    ]
    lid = world.draft()
    submit(world, lid)
    d = world.desc(lid)
    assert d and GOOD[0] in d, d
    sents = [x for x in re.split(r"(?<=[.!?])(?:\s+|$)", d.strip()) if x.strip()]
    assert 1 <= len(sents) <= 3, (sents, d)
    assert d.rstrip().endswith("."), d


def test_empty_sentence_list_saves_nothing(world):
    """The model may answer that the source has nothing beyond the bot lines."""
    world.inline_spawn()
    world.ai.reply = []
    lid = world.draft()
    submit(world, lid)
    assert world.desc(lid) == ""


def test_existing_description_is_never_replaced_and_ai_not_called(world):
    world.inline_spawn()
    lid = world.listing(description="Mô tả môi giới tự viết.", status="draft")
    submit(world, lid)
    assert world.desc(lid) == "Mô tả môi giới tự viết."
    assert world.ai.calls == []


def test_short_source_does_not_call_ai(world):
    """Owner 08/11: only when the source text has enough words (code-spec MIN_SOURCE_LETTERS)."""
    world.inline_spawn()
    lid = world.draft(raw=RAW_SHORT)
    submit(world, lid)
    assert world.ai.calls == [] and world.desc(lid) == ""


def test_phone_and_handles_are_not_sent_to_the_ai(world):
    world.inline_spawn()
    lid = world.draft()
    submit(world, lid)
    sent = world.ai.sent_text()
    assert "796795542" not in re.sub(r"[\s.\-+()]", "", sent), "phone digits reached the AI request"
    assert "@PTproperty" not in sent
    assert "Quiet street" in sent, "the source text itself must reach the AI"


def test_known_fields_are_given_to_the_ai(world):
    """Owner 08/11: AI reads the source + the fields already read, so it can avoid repeating them."""
    world.inline_spawn()
    lid = world.draft()
    submit(world, lid)
    sent = world.ai.sent_text()
    assert re.search(r"14[\s.,]?000[\s.,]?000|14\s*(tr\b|triệu)", sent), sent[:400]
    assert "Hòa Xuân" in sent or "Hoa Xuan" in sent


def test_api_key_never_logged(world, caplog):
    world.inline_spawn()
    world.ai.reply = http_error(500)
    with caplog.at_level(logging.DEBUG):
        lid = world.draft()
        submit(world, lid)
    assert FAKE_KEY not in caplog.text


def test_broker_edit_during_ai_call_wins(world):
    """Sửa tay không bao giờ bị ghi đè: the broker saves a description while the AI is still writing."""
    world.inline_spawn()
    from db import listing_rules
    holder = {}

    def reply(body):
        listing_rules.edit_listing_field(BROKER, holder["lid"], "description", "Chữ môi giới gõ.", source="bot")
        return [dict(f) for f in GOOD_FEATURES]
    world.ai.reply = reply
    holder["lid"] = lid = world.draft()
    submit(world, lid)
    assert world.desc(lid) == "Chữ môi giới gõ."


def test_daily_cap_stops_calls(world, monkeypatch):
    world.inline_spawn()
    monkeypatch.setenv("AI_BROKER_DAILY_CAP", "1")
    settings = need("db.settings")
    assert "AI_BROKER_DAILY_CAP" in settings.REGISTRY
    a, b = world.draft(), world.draft()
    submit(world, a)
    submit(world, b)
    assert len(world.ai.calls) == 1
    assert GOOD[0] in world.desc(a) and world.desc(b) == ""
    assert world.db.get_listing(b)["status"] == "submitted"


def test_autofill_runs_in_background(world, monkeypatch):
    """The confirm tap must not wait for the AI: submit_listing hands the work to db.rawdesc._spawn."""
    rawdesc = need("db.rawdesc")
    started = []
    monkeypatch.setattr(rawdesc, "_spawn", lambda fn, *a, **k: started.append((fn, a, k)))
    lid = world.draft()
    submit(world, lid)
    assert len(started) == 1 and world.ai.calls == [] and world.desc(lid) == ""
    fn, a, k = started[0]
    fn(*a, **k)
    assert GOOD[0] in world.desc(lid)


def test_saved_text_is_vietnamese_and_short(world):
    world.inline_spawn()
    lid = world.draft()
    submit(world, lid)
    d = world.desc(lid)
    assert has_vi_mark(d) and len(d) <= need("db.rawdesc", "MAX_CHARS")
