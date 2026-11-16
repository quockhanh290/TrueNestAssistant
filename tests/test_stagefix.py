"""STAGEFIX (Khanh 16/11): what staging round 3 on Telegram Web found not passing.

1. "Căn 2PN Tuy Lý Vương của mình cho thuê rồi nhé" was taken as a NEW post (room count
   rejected the notice); without "2PN" the bot offered all 4 homes though the street names one.
2. "Trống từ 31/10" read on 16/11 stored today but the summary and highlights still said 31/10.
3. Numbered one-per-row buttons cut "6,5tr" to "6,5…" with 50px of the button still free.
4. Mini app: hub kept old counts after Back; a deleted home showed "not found" plus its buttons.
"""
import datetime as dt
import pathlib

import pytest

from db import listing_rules, rented_notice
from intake import parser
from tgkit.keyboard_policy import numbered_label

ROOT = pathlib.Path(__file__).resolve().parent.parent
V2 = ROOT / "webapp" / "static" / "v2"


def _home(lid, street, bedrooms, status="submitted"):
    return {"id": lid, "broker_id": 7, "status": status, "raw_text": "",
            "parsed": {"street": street, "bedrooms": bedrooms}}


HOMES = [_home(1, "Tuy Lý Vương", 2), _home(2, "Hà Kỳ Ngộ", 1),
         _home(3, "Khuê Mỹ Đông 7", 2), _home(4, "Phước Trường 9", 1)]


@pytest.fixture
def broker_homes(monkeypatch):
    import db
    monkeypatch.setattr(db, "list_broker_listings", lambda *a, **k: [dict(h) for h in HOMES])


def test_room_count_is_a_hint_not_a_new_post():
    notice = rented_notice.read_notice("Căn 2PN Tuy Lý Vương của mình cho thuê rồi nhé")
    assert notice is not None and notice["status"] == "rented" and notice["bedrooms"] == 2


@pytest.mark.parametrize("text", [
    "Cho thuê căn 2PN The Monarchy tầng 12, 12tr/tháng, full nội thất. LH 0905123456",
    "Cho thuê căn hộ Monarchy 70m2 2PN tầng 12",
    "Đã cho thuê căn 2PN giá 12tr",
])
def test_post_with_price_area_or_phone_is_still_not_a_notice(text):
    assert rented_notice.read_notice(text) is None


def test_street_named_in_notice_offers_only_that_home(broker_homes):
    notice = rented_notice.read_notice("Căn Tuy Lý Vương của mình cho thuê rồi nhé")
    got = rented_notice.find_targets(7, notice)
    assert [r["id"] for r in got["live"]] == [1]


def test_street_and_rooms_together(broker_homes):
    notice = rented_notice.read_notice("Căn 2PN Tuy Lý Vương của mình cho thuê rồi nhé")
    assert [r["id"] for r in rented_notice.find_targets(7, notice)["live"]] == [1]


def test_rooms_alone_narrow_to_matching_homes(broker_homes):
    notice = rented_notice.read_notice("Căn 1PN của mình cho thuê rồi")
    assert sorted(r["id"] for r in rented_notice.find_targets(7, notice)["live"]) == [2, 4]


def test_no_hint_still_offers_every_home(broker_homes):
    notice = rented_notice.read_notice("Căn của mình cho thuê rồi nhé")
    assert len(rented_notice.find_targets(7, notice)["live"]) == 4


def _today(monkeypatch, day):
    from db import vntime
    monkeypatch.setattr(vntime, "today", lambda: day)


def test_passed_date_reads_as_empty_now(monkeypatch):
    _today(monkeypatch, dt.date(2026, 11, 16))
    fields = parser.parse_listing("Cho thuê căn 1PN Vũ Đình Liên giá 6tr. Trống từ 31/10")["fields"]
    assert fields["available_from"] == "2026-11-16"
    assert fields["availability_note"] == "available"


def test_future_date_keeps_its_note(monkeypatch):
    _today(monkeypatch, dt.date(2026, 11, 16))
    fields = parser.parse_listing("Cho thuê căn 1PN Vũ Đình Liên giá 6tr. Trống từ 20/12")["fields"]
    assert fields["available_from"] == "2026-12-20"
    assert fields["availability_note"] == "from 20/12"


def test_ai_highlight_with_a_date_is_dropped_but_move_in_now_kept():
    text = "Căn mới 100%. Trống từ 31/10, vào ở ngay"
    items = [{"vi": "Trống từ 31/10", "quote": "Trống từ 31/10"},
             {"vi": "Vào ở ngay", "quote": "vào ở ngay"}]
    merged = listing_rules.merge_ai_highlights([], items, text)
    assert "Trống từ 31/10" not in merged
    assert "Vào ở ngay" in merged


def test_price_unit_survives_on_a_one_row_button():
    label = numbered_label(2, "Studio · Cồn Dầu 14, Cẩm Lệ · 6,5tr")
    assert label.endswith("6,5tr"), label


def test_hub_repaints_after_back():
    src = (V2 / "pages-hub.js").read_text(encoding="utf-8")
    assert "UI.watch(today, paint)" in src


def test_deleted_home_goes_back_and_drops_buttons():
    src = (V2 / "pages-listings.js").read_text(encoding="utf-8")
    assert "e.status === 404) { App.back(); return; }" in src
    assert "listing = null; App.refreshChrome();" in src


def test_rented_notice_without_home_shows_five_newest_and_list(monkeypatch):
    """Khanh 16/11 (keeps Q2 11/11): 5 newest homes + "Xem tất cả căn" = 6 buttons, no app row."""
    from listings import feat_rented_msg
    from tgkit.keyboard_policy import MAX_BUTTONS
    monkeypatch.setattr(feat_rented_msg, "get_pronoun", lambda uid: "anh")
    live = [{"id": f"tg:{i}", "parsed": {"building_name": f"Toà {i}", "price_vnd": 10_000_000}}
            for i in range(7)]
    text, markup = feat_rented_msg.compose(1, {"status": "rented"}, {"live": live, "already": []})
    buttons = [b for row in markup.inline_keyboard for b in row]
    assert len(buttons) == MAX_BUTTONS
    assert sum(1 for b in buttons if (b.callback_data or "").startswith("rented:")) == 5
    assert "5. " in text and "6. " not in text
