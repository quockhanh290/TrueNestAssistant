"""RAWDESC in the bot (owner 07/11 + 08/11, code-spec 4.1-4.3).

* One button "Viết lại từ tin gốc" in the description edit prompt, shown when the source has text.
  Callbacks keep the old prefixes postdesc:/postdescok: so bot.py routing (bot.py:1290, 1388-1390) is
  unchanged and an old message's tap lands in the new flow.
* Ask before replacing text that is there.  "Mô tả hiện tại" reads only parsed.description
  (no fallback to raw_text, feat_listings.py:1016-1020 on main).
* The "Dùng làm mô tả căn" button on the post edit screen is gone."""
import pytest
import asyncio
from types import SimpleNamespace

from rawdesc_harness import (BROKER, GOOD, OTHER, RAW_SHORT, Query, buttons, need, world)  # noqa: F401

LABEL = "Viết lại từ tin gốc"


def prompt(w, lid, uid=BROKER):
    from listings import feat_listings
    q = Query(uid, f"editfield:{lid}:description:0:s:a")
    ctx = SimpleNamespace(user_data={})
    asyncio.run(feat_listings._prompt_edit_field(q, lid, "description", "0", "s:a", ctx))
    return q


def press(w, data, uid=BROKER):
    from listings import feat_write
    q = Query(uid, data)
    ctx = SimpleNamespace(user_data={})
    handler = (feat_write.on_post_use_as_description_confirm if data.startswith("postdescok:")
               else feat_write.on_post_use_as_description)
    asyncio.run(handler(SimpleNamespace(callback_query=q, effective_user=q.from_user), ctx))
    return q


def test_button_shown_when_source_has_text(world):
    need("db.rawdesc")
    lid = world.listing()
    assert (LABEL, f"postdesc:{lid}") in buttons(prompt(world, lid).reply_markup)


def test_button_hidden_for_short_source_and_old_label_gone(world):
    need("db.rawdesc")
    short = world.listing(raw=RAW_SHORT)
    labels = [t for t, _ in buttons(prompt(world, short).reply_markup)]
    assert LABEL not in labels and "Lấy từ bài đăng" not in labels, labels
    full = world.listing()
    labels = [t for t, _ in buttons(prompt(world, full).reply_markup)]
    assert "Lấy từ bài đăng" not in labels, labels


def test_button_hidden_when_flag_off(world, monkeypatch):
    need("db.rawdesc")
    monkeypatch.setenv("DESC_AI", "0")
    lid = world.listing()
    assert LABEL not in [t for t, _ in buttons(prompt(world, lid).reply_markup)]


def test_current_description_reads_only_description(world):
    """Empty description + long source: the bot says there is none (app shows an empty box too)."""
    lid = world.listing(description="")
    q = prompt(world, lid)
    assert "Quiet street" not in q.text and "PREMIUM" not in q.text, q.text
    assert "Hiện chưa có mô tả" in q.text, q.text   # feat_listings.py:1020
    lid2 = world.listing(description="Mô tả riêng của môi giới.")
    assert "Mô tả riêng của môi giới." in prompt(world, lid2).text


@pytest.mark.skip(reason="DESCSRC Khanh 08/11: tap now shows a draft (one AI call), Dùng saves (Q3, spec L5)")
def test_press_with_existing_text_asks_first_and_changes_nothing(world):
    need("db.rawdesc")
    lid = world.listing(description="Mô tả cũ.")
    q = press(world, f"postdesc:{lid}")
    assert (f"postdescok:{lid}") in [d for _, d in buttons(q.reply_markup)], buttons(q.reply_markup)
    assert world.desc(lid) == "Mô tả cũ."
    assert world.ai.calls == [], "asking must not spend an AI call"


@pytest.mark.skip(reason="DESCSRC Khanh 08/11: postdescok saves the previewed draft only (spec L5); descsrc test_bot_use_*")
def test_confirm_replaces_with_rewrite(world):
    need("db.rawdesc")
    lid = world.listing(description="Mô tả cũ.")
    q = press(world, f"postdescok:{lid}")
    d = world.desc(lid)
    assert GOOD[0] in d and "Mô tả cũ." not in d, d
    assert GOOD[0] in q.text, q.text
    assert len(world.ai.calls) == 1


@pytest.mark.skip(reason="DESCSRC Khanh 08/11: tap never writes, it shows a draft (Q3)")
def test_press_on_empty_description_writes_without_asking(world):
    need("db.rawdesc")
    lid = world.listing(description="")
    press(world, f"postdesc:{lid}")
    assert GOOD[0] in world.desc(lid)


def test_another_brokers_button_changes_nothing(world):
    need("db.rawdesc")
    lid = world.listing(description="Mô tả cũ.")
    press(world, f"postdescok:{lid}", uid=OTHER)
    assert world.desc(lid) == "Mô tả cũ." and world.ai.calls == []


@pytest.mark.skip(reason="DESCSRC Khanh 08/11: postdescok without a draft writes nothing (spec L5)")
def test_ai_failure_on_rewrite_keeps_old_text_and_says_so(world):
    from rawdesc_harness import http_error
    need("db.rawdesc")
    world.ai.reply = http_error(500)
    lid = world.listing(description="Mô tả cũ.")
    q = press(world, f"postdescok:{lid}")
    assert world.desc(lid) == "Mô tả cũ."
    assert q.text and GOOD[0] not in q.text, q.text   # an error text, never a fake success


@pytest.mark.skip(reason="DESCSRC Khanh 08/11: postdescok without a draft writes nothing (spec L5)")
def test_tap_confirm_twice_never_duplicates_text(world):
    need("db.rawdesc")
    lid = world.listing(description="Mô tả cũ.")
    press(world, f"postdescok:{lid}")
    press(world, f"postdescok:{lid}")
    d = world.desc(lid)
    assert d.count(GOOD[0]) == 1, d


def test_post_edit_screen_has_no_use_as_description_button(world):
    """Owner 08/11: remove "Dùng làm mô tả căn" (feat_write.py:639-644 on main)."""
    from listings import feat_write
    from db import listing_rules
    lid = world.listing(description="")
    assert listing_rules.generate_post_for(BROKER, lid, "vi")["ok"]
    world.db.save_post(lid, world.db.get_saved_post(lid, "vi") + "\n\nBan công rộng, nắng sớm dịu.", "vi")
    q = Query(BROKER, f"writeedit:{lid}:vi")
    ctx = SimpleNamespace(user_data={})
    asyncio.run(feat_write.on_write_edit_prompt(SimpleNamespace(callback_query=q, effective_user=q.from_user), ctx))
    assert "Dùng làm mô tả căn" not in [t for t, _ in buttons(q.reply_markup)], buttons(q.reply_markup)
