"""RAWDESC3 spec §4-5: the old contact rule still applies to vi AND quote (per feature); a broken answer is an
empty result, never an exception; when nothing survives the description stays empty and the call row says
why (counts only, no text)."""
import json
import re

from rawdesc3_harness import BALCONY, ELEVATOR, POOL, world  # noqa: F401


def test_contact_in_vi_or_quote_drops_that_feature(world):
    out = world.draft([
        BALCONY,
        {"vi": "nhắn PT để hẹn lịch xem nhà", "quote": "Message PT to arrange a viewing"},
        {"vi": "ban công lớn, gọi 0905 123 456", "quote": "big balcony facing the Han river"},
        {"vi": "Chị Lan giữ chìa khoá", "quote": "bathtub in master bedroom"},
        ELEVATOR,
    ])
    text = out["text"]
    assert "ban công rộng" in text and "thang máy" in text, out
    assert re.search(r"\bPT\b", text) is None, text
    assert re.search(r"\bLan\b", text) is None, text
    assert "nhắn" not in text and "hẹn" not in text and "gọi" not in text, text
    assert len(re.sub(r"\D", "", text)) < 8, text


def test_broken_json_is_empty_not_an_error(world):
    out = world.draft('{"features": [{"vi": "hồ bơi", "quote": ')
    assert out == {**out, "ok": False, "kind": "ai_failed", "text": ""}, out
    assert world.last_call_row()["ok"] == 0


def test_malformed_items_are_dropped_one_by_one(world):
    out = world.draft([{"vi": "hồ bơi"}, {"quote": "elevator"}, "thang máy", None, {"vi": 5, "quote": []},
                       BALCONY])
    assert out["ok"] is True, out
    assert "ban công rộng" in out["text"], out
    assert "hồ bơi" not in out["text"] and "thang máy" not in out["text"], out


def test_nothing_survives_means_empty_and_the_row_says_why(world):
    out = world.draft([{"vi": "sân vườn riêng", "quote": "private garden"}, {"vi": "hồ bơi", "quote": "pool"}])
    assert out["ok"] is False and out["kind"] == "empty" and out["text"] == "", out
    row = world.last_call_row()
    assert row["ok"] == 1, row                      # the AI answered; the machine dropped everything
    assert row.get("n_features") == 2 and row.get("n_kept") == 0, row
    reasons = json.loads(row.get("drop_reasons") or "{}")
    assert reasons.get("quote_not_found") == 1 and reasons.get("quote_too_short") == 1, reasons
    assert "private garden" not in json.dumps(row, ensure_ascii=False), "no post text in the call row"


def test_empty_feature_list_is_empty(world):
    out = world.draft([])
    assert out["ok"] is False and out["kind"] == "empty" and out["text"] == "", out
    row = world.last_call_row()
    assert row.get("n_features") == 0 and row.get("n_kept") == 0, row


def test_kept_counts_recorded_on_success(world):
    out = world.draft([POOL, {"vi": "sân vườn riêng", "quote": "private garden"}, BALCONY])
    assert out["ok"] is True, out
    row = world.last_call_row()
    assert row.get("n_features") == 3 and row.get("n_kept") == 2, row
