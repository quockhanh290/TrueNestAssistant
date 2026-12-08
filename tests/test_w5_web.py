"""W5 web round: real API/public-page paths for the remaining web rules."""
import datetime as dt
import json
from pathlib import Path

from core import config
import db
from db import translations
from webapp import api, share


BROKER = 805501


def _fresh(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "w5.sqlite"))
    db.init_db()
    db.get_or_create_broker(BROKER, "w5", "W5")
    db.update_broker(BROKER, tier="pro")


def _listing(status="submitted", name="Tower", description="Mô tả tiếng Việt", with_url=False):
    photos = ([{"id": "photo", "web_url": "/media/" + ("a" * 31) + str(len(name or "")) + ".jpg"}]
              if with_url else None)
    lid = db.create_listing(BROKER, status=status,
                            photo_file_ids=None if with_url else ["photo"],
                            photos=photos, parsed={
        "building_name": name, "district": "Sơn Trà", "bedrooms": 2,
        "price_vnd": 12_000_000, "description": description,
    })
    from db import rawdesc
    rawdesc.mark_broker(lid)  # DESCSRC Khanh 08/11: this fixture text stands for a broker-typed description (confirmed)
    return lid


def test_s10b_api_orders_latest_sent_listing_and_keeps_other_broker_private(monkeypatch, tmp_path):
    _fresh(monkeypatch, tmp_path)
    first, second = _listing(name="A"), _listing(name="B")
    client = db.create_client(BROKER, name="Lan", requirements={"bedrooms": 2})
    db.clients.record_sent_listings(client, [first], broker_id=BROKER)
    pages = db.share_pages_for_client(BROKER, client_id=client)
    assert pages == []  # db/webreads.py:54-68 — no share page is a send event yet.
    body, status = api.send_listings(BROKER, client)
    assert status == 200
    assert [x["id"] for x in body["items"]][:2] == [first, second]  # db/share.py:prioritize_sent_listings

    other = 805502
    db.get_or_create_broker(other, "other", "Other")
    foreign = db.create_client(other, name="Foreign", requirements={"bedrooms": 2})
    body, status = api.send_listings(BROKER, foreign)
    assert status == 404 and body["error"] == "not_found"  # db/send_rules.py:74-78 ownership gate.


def test_s10b_share_page_timestamp_is_used_for_a_repeat_send(monkeypatch, tmp_path):
    _fresh(monkeypatch, tmp_path)
    old, newest = _listing(name="Old"), _listing(name="Newest")
    client = db.create_client(BROKER, name="Lan", requirements={"bedrooms": 2})
    db.clients.record_sent_listings(client, [old], broker_id=BROKER)
    db.create_share_page(BROKER, [newest], client_id=client)
    body, status = api.send_listings(BROKER, client)
    assert status == 200
    assert [x["id"] for x in body["items"]][:2] == [newest, old]  # db/share.py:prioritize_sent_listings


def test_s10a_same_building_label_is_server_owned(monkeypatch, tmp_path):
    _fresh(monkeypatch, tmp_path)
    first, second = _listing(), _listing()
    body, status = api.send_listings(BROKER)
    assert status == 200
    by_id = {item["id"]: item for item in body["items"]}
    assert by_id[first]["same_building_label"] == "Cùng tòa với căn khác"  # db/share.py:annotate_same_building
    assert by_id[second]["same_building_label"] == "Cùng tòa với căn khác"  # db/share.py:annotate_same_building


def test_r9_public_page_reads_stored_english_translation(monkeypatch, tmp_path):
    _fresh(monkeypatch, tmp_path)
    lid = _listing(description="Mô tả gốc")
    translations.save_translation(lid, "en", "Mô tả gốc", "Stored English description")
    token = db.create_share_page(BROKER, [lid], lang="en")
    page, status = share.render_share_page(token)
    assert status == 200
    assert "Stored English description" in page  # translate.py:478-494 — stored public translation.
    assert "Mô tả gốc" not in page


def test_r7_past_date_uses_same_public_reason(monkeypatch, tmp_path):
    _fresh(monkeypatch, tmp_path)
    lid = _listing()
    token = db.create_share_page(BROKER, [lid])
    past = (db.vntime.today() - dt.timedelta(days=1)).isoformat()
    body, status = share.handle_booking(token, {
        "name": "Lan", "phone": "0901234567", "listing_id": lid,
        "preferred_date": past, "band": "morning", "contact_channel": "call", "consent": True,  # VIEWINGTIME 1a: test kiểm lý do ngày, không kiểm kênh
    })
    # UX-FIX2 §2: bắt chọn buổi (ngày đã qua nay là band_out_of_range, cùng một câu công khai cho cả error_vi và message).
    assert status == 400
    assert body["error"] == "band_out_of_range"
    assert "7 ngày tới" in body["error_vi"] and "7 ngày tới" in body["message"]


def test_r6_rented_single_page_is_a_visible_status_card(monkeypatch, tmp_path):
    _fresh(monkeypatch, tmp_path)
    lid = _listing(status="rented")
    token = db.create_share_page(BROKER, [lid])
    page, status = share.render_share_page(token)
    assert status == 200  # webapp/share.py:1044-1069 — rented listings remain public.
    assert "Đã cho thuê" in page  # webapp/share.py:_status_pill and _compact_card
    assert 'name="phone"' not in page  # no booking form on a rented listing


def test_r10_public_three_listing_page_uses_thumbnails_and_lazy_loading(monkeypatch, tmp_path):
    _fresh(monkeypatch, tmp_path)
    ids = [_listing(name=str(i), with_url=True) for i in range(3)]
    token = db.create_share_page(BROKER, ids)
    page, status = share.render_share_page(token)
    assert status == 200
    assert len(page.encode("utf-8")) <= 1_500_000  # R10 decision: HTML + initial image bytes cap.
    assert page.count('loading="lazy"') >= 3  # webapp/share.py:_compact_card/_detail
    assert '.thumb.jpg' in page  # photos.py:thumb_url, public cards use thumbnails.


def test_w5_deal_picker_declares_and_uses_client_ranking(monkeypatch, tmp_path):
    _fresh(monkeypatch, tmp_path)
    root = Path(__file__).parents[1] / "webapp" / "static" / "v2"
    forms_js = (root / "forms.js").read_text(encoding="utf-8")
    pages_js = (root / "pages-forms.js").read_text(encoding="utf-8")
    assert "rankByClient: 'client_id'" in pages_js  # pages-forms.js:/deals/new config opts in listing ranking.
    assert "API.listings({ q: query, limit: 30, client_id: values[f.rankByClient] })" in forms_js  # forms.js:listings load passes selected client.
    assert "clientViewingListings(clientId)" in forms_js  # forms.js:clientField branch remains for /viewings/new.


def test_w5_listings_api_prioritizes_sent_listing_only_with_client_id(monkeypatch, tmp_path):
    _fresh(monkeypatch, tmp_path)
    first, second = _listing(name="First"), _listing(name="Second")
    client = db.create_client(BROKER, name="Lan", requirements={"bedrooms": 2})
    plain, status = api.get_listings(BROKER, limit=30)
    assert status == 200
    assert [item["id"] for item in plain["items"]][:2] == [second, first]  # api.py:get_listings keeps default server order.
    db.clients.record_sent_listings(client, [first], broker_id=BROKER)
    ranked, status = api.get_listings(BROKER, limit=30, client_id=client)
    assert status == 200
    assert [item["id"] for item in ranked["items"]][:2] == [first, second]  # db/share.py:prioritize_sent_listings puts sent first.
