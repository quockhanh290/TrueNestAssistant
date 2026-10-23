"""E2EFIX1: public reports enqueue one broker notice per VN day/listing."""
import db
from db import share as share_db
import pytest
import datetime as dt
from db import vntime


BROKER = 91021


@pytest.fixture(autouse=True)
def db_ready():
    db.init_db()


def _setup():
    db.get_or_create_broker(BROKER, "reports", "Reports")
    lid = db.create_listing(BROKER, status="submitted",
                            parsed={"district": "Sơn Trà", "bedrooms": 1},
                            photo_file_ids=["p"])
    return lid


def _clear_report_queue():
    with db.connect() as conn:
        conn.execute("DELETE FROM outbox_notifications")
        conn.execute("DELETE FROM listing_reports")
        conn.commit()


def test_reports_enqueue_one_html_escaped_notice_with_listing_target():
    lid = _setup()
    share_db.create_listing_report("token", lid, BROKER, "price_wrong")
    share_db.create_listing_report("token", lid, BROKER, "address_wrong")
    notices = [n for n in db.pop_unsent_notifications()
               if n["ntype"] == "listing_report"]
    assert len(notices) == 1
    payload = notices[0]["payload"]
    assert payload["broker_id"] == BROKER and payload["listing_id"] == lid
    # db/share.py:292 — broker button label is the client-facing Vietnamese label.
    assert payload["button_text"] == "Mở căn"
    assert payload["listing_name"] == "Sơn Trà"
    # db/share.py:278-281 — exact broker template, including escaped listing name.
    assert payload["text_html"] == (
        "⚠️ <b>Khách báo cáo tin</b>\n\n"
        "🏠 Sơn Trà\nLý do: <b>Giá không đúng</b>")


def test_report_formatter_escapes_name_and_uses_vietnamese_button():
    formatted = share_db.format_listing_report_notification(
        {"parsed": {"building_name": "A <B>"}}, "amenity_wrong")
    # db/share.py:268 — public report text is HTML escaped by the pure formatter.
    assert "A &lt;B&gt;" in formatted["text_html"]
    # db/share.py:270 — broker action label is the agreed Vietnamese label.
    assert formatted["button_text"] == "Mở căn"


def test_report_dedup_uses_vietnam_midnight_and_not_host_midnight(monkeypatch):
    _clear_report_queue()
    lid = _setup()
    moments = iter((
        vntime.to_ts(dt.datetime(2026, 10, 21, 23, 59, 59)),
        vntime.to_ts(dt.datetime(2026, 10, 22, 0, 0, 0)),
    ))
    monkeypatch.setattr(share_db, "_now", lambda: next(moments))
    share_db.create_listing_report("token", lid, BROKER, "rented")
    share_db.create_listing_report("token", lid, BROKER, "price_wrong")
    notices = [n for n in db.pop_unsent_notifications()
               if n["ntype"] == "listing_report"]
    assert len(notices) == 2

    _clear_report_queue()
    moments = iter((
        vntime.to_ts(dt.datetime(2026, 10, 23, 8, 0)),
        vntime.to_ts(dt.datetime(2026, 10, 23, 20, 0)),
    ))
    monkeypatch.setattr(share_db, "_now", lambda: next(moments))
    share_db.create_listing_report("token", lid, BROKER, "rented")
    share_db.create_listing_report("token", lid, BROKER, "price_wrong")
    notices = [n for n in db.pop_unsent_notifications()
               if n["ntype"] == "listing_report"]
    assert len(notices) == 1


def test_report_dedup_is_per_listing_and_vietnam_day():
    _clear_report_queue()
    first = _setup()
    second = db.create_listing(BROKER, status="submitted",
                               parsed={"district": "Hai Chau"})
    share_db.create_listing_report("token", first, BROKER, "rented")
    share_db.create_listing_report("token", first, BROKER, "price_wrong")
    share_db.create_listing_report("token", second, BROKER, "rented")
    notices = [n for n in db.pop_unsent_notifications()
               if n["ntype"] == "listing_report"]
    # db/share.py:300-318 — dedupe key includes listing and Vietnam day.
    assert len(notices) == 2
    assert {n["payload"]["listing_id"] for n in notices} == {first, second}
