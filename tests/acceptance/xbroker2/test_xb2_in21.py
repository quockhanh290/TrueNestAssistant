"""IN-21 (Khanh 19/11): a post that says "10~12tr" keeps 10tr as the stored price (filters and
matching read the lower bound) but the summary card and the post text must show the whole range.
Measured before the change: the card said "10tr/tháng" and nothing kept the 12."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "canxem"))

from cx_harness import Harness, OWNER  # noqa: E402
import db  # noqa: E402
from db import money  # noqa: E402

POST = ("Cho thuê căn hộ 2PN Sơn Trà, giá {price}/tháng, full nội thất, 1 WC, apartment, "
        "trống ngay, thuê tối thiểu 6 tháng, cọc 1 tháng, cho nuôi thú cưng. LH 0905123456")


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _make(h, price_text, price=10_000_000, **over):
    raw = POST.format(price=price_text)
    lid = db.create_listing(OWNER, status="draft", raw_text=raw, photo_file_ids=["a", "b", "c"],
                            parsed=dict({"price_vnd": price, "primary_phone": "0905123456",
                                         "district": "Sơn Trà", "bedrooms": 2, "bathrooms": 1,
                                         "property_type": "apartment", "furnishing": "full"}, **over))
    return lid


def _card(lid):
    from core import utils
    l = db.get_listing(lid)
    return utils.listing_line(l), "\n".join(
        x for x in utils._confirm_summary(l, "anh")[0].splitlines())


@pytest.mark.parametrize("text", ["10~12tr", "10-12tr", "10 – 12 triệu", "10tr~12tr"])
def test_range_in_post_is_kept_next_to_the_lower_price(h, text):
    p = db.get_listing(_make(h, text))["parsed"]
    assert p["price_vnd"] == 10_000_000
    assert p["price_range"] == [10_000_000, 12_000_000]


@pytest.mark.parametrize("text", ["10tr", "khoảng 10tr", "12-10tr"])
def test_no_range_when_the_post_has_none_or_it_is_not_a_range(h, text):
    assert "price_range" not in db.get_listing(_make(h, text))["parsed"]


def test_range_not_taken_when_its_lower_bound_is_not_the_stored_price(h):
    # the stored price is 8tr (e.g. the broker chose it); a 10~12tr elsewhere in the post is not its range
    assert "price_range" not in db.get_listing(_make(h, "10~12tr", price=8_000_000))["parsed"]


def test_summary_card_shows_the_whole_range(h):
    line, summary = _card(_make(h, "10~12tr"))
    assert "10–12tr" in summary and "10–12tr" in line
    assert "10tr/tháng" not in summary


def test_summary_card_unchanged_without_a_range(h):
    line, summary = _card(_make(h, "10tr"))
    assert "Giá: 10tr/tháng" in summary and "–" not in summary.split("Giá:")[1].splitlines()[0]


def test_range_is_dropped_from_display_when_the_price_is_edited(h):
    lid = _make(h, "10~12tr")
    db.update_listing_field(lid, "price_vnd", 11_000_000)
    line, summary = _card(lid)
    assert "11tr/tháng" in summary and "–12" not in summary


def test_post_text_shows_the_range_in_every_language(h):
    from listings import post_template
    l = db.get_listing(_make(h, "10~12tr"))
    for lang in ("vi", "en", "ko", "zh", "ru"):
        text = post_template.build_post(l["parsed"], lang)
        assert "10.000.000" in text.replace(",", ".") and "12.000.000" in text.replace(",", "."), (lang, text)


def test_matching_and_filters_still_read_the_lower_bound(h):
    p = db.get_listing(_make(h, "10~12tr"))["parsed"]
    assert p["price_vnd"] == 10_000_000


def test_real_post_through_the_parser_keeps_the_range(h):
    from intake import parser
    raw = POST.format(price="10~12tr")
    price, _conf = parser.parse_price(raw)
    assert price == 10_000_000
    lid = db.create_listing(OWNER, status="draft", raw_text=raw, photo_file_ids=["a"],
                            parsed={"price_vnd": price, "district": "Sơn Trà"})
    assert db.get_listing(lid)["parsed"]["price_range"] == [10_000_000, 12_000_000]


def _web_price(h, lid):
    status, body = h.web("GET", f"/api/listing/{lid}", uid=OWNER)
    assert status == 200, body
    return body["price"] if "price" in body else body["listing"]["price"]


def test_bot_card_and_mini_app_print_the_same_price_string(h):
    """Bot = mini app: one shared formatter."""
    lid = _make(h, "10~12tr")
    _line, summary = _card(lid)
    web = _web_price(h, lid)
    assert web == "10–12tr"
    assert f"Giá: {web}/tháng" in summary


def test_bot_and_mini_app_agree_without_a_range_too(h):
    lid = _make(h, "10tr")
    _line, summary = _card(lid)
    assert _web_price(h, lid) == "10tr" and "Giá: 10tr/tháng" in summary


def test_price_edit_on_the_web_drops_the_range_everywhere(h):
    lid = _make(h, "10~12tr")
    status, body = h.web("PUT", f"/api/listing/{lid}", {"fields": {"price_vnd": 11_000_000}}, uid=OWNER)
    assert status == 200, body
    assert _web_price(h, lid) == "11tr"
    assert "–" not in _card(lid)[1].split("Giá:")[1].splitlines()[0]


def test_range_is_filled_on_the_shared_bot_create_path_whoever_read_the_fields(h):
    """AI on or off, the bot creates the listing through write_core / review_queue -> db.create_listing
    with the post text; the range is read from that text, not from whichever reader found the price."""
    from listings import write_core
    raw = POST.format(price="10~12tr")
    res = write_core.submit_listing(
        OWNER, raw_text=raw, photos=["a", "b"], parsed={"price_vnd": 10_000_000, "district": "Sơn Trà"},
        lenient=True, check_missing=False, duplicate_action="new")
    lid = res.get("listing_id") or res.get("id")
    assert db.get_listing(lid)["parsed"]["price_range"] == [10_000_000, 12_000_000]


def test_a_far_apart_pair_is_not_a_range():
    # "10-45tr" (e.g. a phone prefix or two different offers) is not one rent range
    assert money.price_range_in_text("giá 10-45tr", 10_000_000) is None


def test_money_helpers_directly():
    assert money.price_range_in_text("giá 10~12tr", 10_000_000) == [10_000_000, 12_000_000]
    assert money.price_range_in_text("giá 10~12tr", 12_000_000) is None
    assert money.price_range_in_text("", 10_000_000) is None
    assert money.format_price_range(10_000_000, 12_000_000) == "10–12tr"
    assert money.format_price_range(9_500_000, 12_000_000) == "9,5–12tr"
    assert money.shown_range({"price_vnd": 10_000_000, "price_range": [10_000_000, 12_000_000]}) == [10_000_000, 12_000_000]
    assert money.shown_range({"price_vnd": 11_000_000, "price_range": [10_000_000, 12_000_000]}) is None
    assert money.shown_range({"price_vnd": 10_000_000}) is None
