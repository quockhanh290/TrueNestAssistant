"""E2EFIX3 part Z8: when the bot asks again for a price it could not read, the
question must carry a way out, and nothing is saved.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Source (rule R8), E2E run C:\\tmp\\e2e_run\\latest-report.json, check Z8
(D:\\TrueNest\\TrueNestE2E\\scripts\\e2e\\scenarios\\z.py:398-441):
  "13", "abc", "tám triệu rưỡi", "mười hai triệu", "0" all get
  "Giá này em chưa hiểu, anh ghi lại giúp em VD: 13tr ạ?" with no button:
  feat_listings._handle_edit_answer (1248-1254) calls reply_text(err) with no
  reply_markup, while the first question of the same step has
  "❌ Giữ nguyên" = editcancel:<lid>:<page>:<filt> (feat_listings.py:1030-1032).
  "-5tr" is saved as 5,000,000: db.money.parse_price_answer falls back to
  parser.parse_price (db/money.py:58-62), which drops the minus sign.
"""
import pytest

from e3_harness import OWNER, RAW_LEAK, Harness, buttons, callback_datas, lines, stored, to_user


UNREADABLE = ["13", "abc", "0", "tám triệu rưỡi", "mười hai triệu"]


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _retry_reply(h, lid, typed):
    h.open_price_edit(lid)
    out = to_user(h.text(OWNER, typed))
    assert out, f"{typed!r}: bot silent"
    return out[-1]


@pytest.mark.parametrize("typed", UNREADABLE)
def test_price_asked_again_offers_keep_button(h, typed):
    lid = h.listing()
    last = _retry_reply(h, lid, typed)
    assert stored(lid)["price_vnd"] == 12_000_000, f"{typed!r} changed the price"
    assert (h.ctx(OWNER).user_data.get("editing") or {}).get("field") == "price_vnd", \
        "the step must stay open after an unreadable price"
    datas = callback_datas(last)
    assert any((d or "").startswith(f"editcancel:{lid}:") for d in datas), \
        f"{typed!r}: ask-again has no 'Giữ nguyên' exit for this listing: {datas} | {last.get('text')!r}"
    text = last.get("text") or ""
    assert len(lines(text)) <= 2 and not RAW_LEAK.search(text), text
    assert "VD" in text or "ví dụ" in text.lower(), f"ask-again lost its example: {text!r}"


def test_keep_button_on_the_retry_leaves_the_step(h):
    lid = h.listing()
    last = _retry_reply(h, lid, "abc")
    exit_data = next((d for d in callback_datas(last) if (d or "").startswith("editcancel:")), None)
    assert exit_data, "no exit button on the ask-again"
    h.tap(OWNER, exit_data)
    assert "editing" not in h.ctx(OWNER).user_data, "tapping the exit must end the edit step"
    assert stored(lid)["price_vnd"] == 12_000_000
    # the next message is no longer read as a price
    h.text(OWNER, "13tr")
    assert stored(lid)["price_vnd"] == 12_000_000, "after leaving, a typed '13tr' still changed the price"


def test_other_field_ask_again_also_offers_keep_button(h):
    # Same class (rule R23): every ask-again of the bot edit step.
    lid = h.listing()
    h.open_field_edit(lid, "bedrooms")
    out = to_user(h.text(OWNER, "abc"))
    assert out, "bot silent"
    datas = callback_datas(out[-1])
    assert any((d or "").startswith(f"editcancel:{lid}:") for d in datas), \
        f"bedrooms ask-again has no exit: {datas} | {out[-1].get('text')!r}"


def test_negative_price_is_not_saved_as_positive(h):
    # Owner question Q4 of the spec (default: refuse and ask again).
    lid = h.listing()
    last = _retry_reply(h, lid, "-5tr")
    assert stored(lid)["price_vnd"] == 12_000_000, \
        f"'-5tr' was saved as {stored(lid)['price_vnd']} (minus sign dropped)"
    assert buttons(last), "ask-again for '-5tr' has no exit"


# ----------------------------------------------------------------- controls
# Not xfail: green on main, must stay green.

@pytest.mark.parametrize("typed,expected", [("13tr", 13_000_000), ("8tr thương lượng", 8_000_000),
                                            ("giá 8tr", 8_000_000), ("14,5tr", 14_500_000)])
def test_control_readable_price_is_saved(h, typed, expected):
    lid = h.listing()
    h.open_price_edit(lid)
    h.text(OWNER, typed)
    assert stored(lid)["price_vnd"] == expected, (typed, stored(lid)["price_vnd"])
    assert "editing" not in h.ctx(OWNER).user_data, "a saved price must close the step"
