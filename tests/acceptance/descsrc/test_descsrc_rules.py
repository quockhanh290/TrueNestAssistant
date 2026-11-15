"""DESCSRC rules (spec L1-L4): who confirms a description, and nothing fills it by itself any more.

Khanh 08/11: Q1 a description reaches customers only when the broker confirmed it (typed it, or tapped "Dùng"
then saved).  Q3 no auto-fill when a listing is created or updated."""
import pytest

from descsrc_harness import (BROKER, LEGACY, PARSED_FULL, RAW_EN, TYPED, ai_call_rows, confirmed, descsrc,
                             get, legacy, need, set_source, source_of, world)  # noqa: F401


# --- L1/L2: the shared function ---------------------------------------------------------------------------
def test_legacy_description_is_not_public(world):
    lid = legacy(world)
    ds = descsrc()
    assert ds.is_confirmed(get(world, lid)) is False
    assert ds.public_description(get(world, lid)) == ""


@pytest.mark.parametrize("src", [None, "ai"])
def test_only_broker_flag_counts(world, src):
    lid = legacy(world)
    set_source(world, lid, src)
    assert descsrc().public_description(get(world, lid)) == ""
    set_source(world, lid, "broker")
    assert LEGACY in descsrc().public_description(get(world, lid))
    assert descsrc().is_confirmed(get(world, lid)) is True


def test_broker_flag_with_empty_text_is_not_confirmed(world):
    lid = world.listing(description="")
    set_source(world, lid, "broker")
    assert descsrc().is_confirmed(get(world, lid)) is False
    assert descsrc().public_description(get(world, lid)) == ""


# --- L3(a): typing through the shared edit function confirms (bot and web call it) ------------------------
@pytest.mark.parametrize("source", ["bot", "webapp"])
def test_broker_typed_description_is_confirmed(world, source):
    from db import listing_rules
    lid = legacy(world)
    assert listing_rules.edit_listing_field(BROKER, lid, "description", TYPED, source=source)["ok"]
    assert source_of(world, lid) == "broker"
    assert TYPED in descsrc().public_description(get(world, lid))


def test_saving_the_same_text_again_confirms_it(world):
    """Spec L3(a), kept after Khanh 08/11 D4: saving the unchanged text is a confirmation too.
    The web no longer needs a one-character edit: the "Cho khách thấy" button is L9 (test_descsrc_confirm.py)."""
    from db import listing_rules
    lid = legacy(world)
    assert listing_rules.edit_listing_field(BROKER, lid, "description", LEGACY, source="bot")["ok"]
    assert source_of(world, lid) == "broker"
    assert LEGACY in descsrc().public_description(get(world, lid))


# --- L3(b): the web "Thêm căn" form carries a typed description into submit_listing -----------------------
def test_web_create_form_description_is_confirmed(world):
    from listings import write_core
    from media.listing_photos import add_entry
    parsed = dict(PARSED_FULL, description=TYPED)
    res = write_core.submit_listing(BROKER, raw_text="", photos=add_entry([], telegram_file_id="AgADdescsrc1"),
                                    parsed=parsed, source="webapp", duplicate_action="new")
    assert res.get("ok"), res
    lid = res["listing_id"]
    assert source_of(world, lid) == "broker"
    assert TYPED in descsrc().public_description(get(world, lid))


# --- 1.2: the readers never invent a description (measured 08/11; pinned so a change must pass a gate) -----
def test_parser_never_returns_a_description():
    from intake import parser as listing_parser
    out = listing_parser.parse_listing(RAW_EN, photo_count=1)
    parsed = out.get("parsed", out) if isinstance(out, dict) else {}
    assert not (parsed or {}).get("description"), parsed


def test_listing_ai_never_fills_description():
    from ai import listing_ai
    assert "description" not in listing_ai._AI_FIELDS


# --- L4: no auto-fill on create / update --------------------------------------------------------------------
def test_submit_does_not_fill_description_even_with_ai_on(world):
    from listings import write_core
    world.inline_spawn()
    lid = world.draft()
    res = write_core.submit_listing(BROKER, lid, source="bot", duplicate_action="new")
    assert res["ok"] and res["kind"] == "submitted", res
    assert world.desc(lid) == ""
    assert world.ai.calls == [] and ai_call_rows(world) == 0


def test_pending_info_submit_does_not_fill_either(world):
    from listings import write_core
    world.inline_spawn()
    parsed = dict(PARSED_FULL)
    parsed.pop("deposit_months")
    lid = world.draft(parsed=parsed)
    res = write_core.submit_listing(BROKER, lid, source="bot", duplicate_action="new")
    assert res["kind"] == "pending_info", res
    assert world.desc(lid) == "" and world.ai.calls == []


def test_update_from_duplicate_does_not_rewrite_description(world):
    """Old RAWDESC Q2 rewrote an 'ai' description from the longer post; Khanh 08/11 turns that off."""
    from db import listing_dupupdate
    world.inline_spawn()
    lid = legacy(world, text="Bản AI cũ DESCSRC")
    set_source(world, lid, "ai")
    listing_dupupdate.update_listing_from_duplicate(
        BROKER, lid, parsed={}, raw_text="Bài mới dài hơn: sân vườn rộng, có hồ bơi chung, gần chợ Hàn.",
        source="bot")
    assert world.desc(lid) == "Bản AI cũ DESCSRC"
    assert world.ai.calls == []


@pytest.mark.parametrize("name", ["schedule_autofill", "autofill_if_empty", "refresh_if_ai", "backfill"])
def test_old_auto_writers_are_gone_or_write_nothing(world, name):
    rawdesc = need("db.rawdesc")
    world.inline_spawn()
    lid = world.listing(description="")
    fn = getattr(rawdesc, name, None)
    if fn is None:
        return
    try:
        fn() if name == "backfill" else fn(lid)
    except TypeError:
        pass
    assert world.desc(lid) == "" and world.ai.calls == [] and ai_call_rows(world) == 0
