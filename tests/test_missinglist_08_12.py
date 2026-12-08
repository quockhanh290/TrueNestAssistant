"""MISSINGLIST 08/12: dong «N can thieu thong tin» o Hom nay.

N=1 mo thang o thieu; N>=2 mo /listings?filter=missing. Danh sach dung chung ham voi Hom nay.
"""
import os
import tempfile

import test_v3_n2 as n2
from core import config
import db
import db.today as today
from parity_helpers import web_call

A = 920001
B = 920002


def _setup(monkeypatch):
    tmp = tempfile.mkdtemp(prefix="tn_missing_")
    monkeypatch.setattr(config, "DB_PATH", os.path.join(tmp, "missing.db"))
    db.init_db()
    for broker in (A, B):
        db.get_or_create_broker(broker, f"broker{broker}", f"Broker {broker}")


def _bare(broker, **parsed):
    # No photo, no phone etc: missing required fields by construction.
    return db.create_listing(broker, status="submitted", parsed=dict(parsed), missing_fields=[])


def _line(broker):
    return [i for i in today.today_items(broker) if i["kind"] == "missing_info"]


def test_one_missing_listing_opens_edit_at_first_missing_field(monkeypatch):
    _setup(monkeypatch)
    lid = _bare(A, district="Sơn Trà")
    line = _line(A)
    assert len(line) == 1 and line[0]["label"].startswith("1 căn")
    assert line[0]["target"] == f"/listings/{lid}/edit?field=price_vnd"


def test_two_missing_listings_open_filtered_list(monkeypatch):
    _setup(monkeypatch)
    _bare(A, district="Sơn Trà")
    _bare(A, district="Hải Châu")
    line = _line(A)
    assert line[0]["label"].startswith("2 căn")
    assert line[0]["target"] == "/listings?filter=missing"


def test_list_count_equals_today_count_and_scope(monkeypatch):
    _setup(monkeypatch)
    ids = [_bare(A, district=d) for d in ("Sơn Trà", "Hải Châu", "Liên Chiểu")]
    _bare(B, district="Cẩm Lệ")                         # another broker: never shown
    st, body = web_call("GET", "/api/listings?filter=missing", None, A)
    assert st == 200, body
    n_today = len(today.incomplete_listings_for(A))
    assert body["total"] == len(body["items"]) == n_today == 3
    assert {i["id"] for i in body["items"]} == set(ids)
    for item in body["items"]:
        fields = [m["field"] for m in item["missing"]]
        assert fields and fields[0] == "price_vnd" and "photos" in fields
    st, hub = web_call("GET", "/api/today", None, A)
    line = [i for i in hub["today_items"] if i["kind"] == "missing_info"][0]
    assert line["label"].startswith(f"{body['total']} căn")


def test_list_is_empty_when_all_fixed_and_pages(monkeypatch):
    _setup(monkeypatch)
    st, body = web_call("GET", "/api/listings?filter=missing", None, A)
    assert st == 200 and body["items"] == [] and body["total"] == 0
    for _ in range(3):
        _bare(A)
    st, body = web_call("GET", "/api/listings?filter=missing&limit=2&offset=2", None, A)
    assert body["total"] == 3 and len(body["items"]) == 1


ITEMS = [dict(n2._listing(i), status="submitted", missing=m) for i, m in
         ((1, [{"field": "price_vnd", "label": "Giá thuê"}, {"field": "photos", "label": "Ảnh"}]),
          (2, [{"field": "bathrooms", "label": "Số phòng tắm"}]),
          (3, [{"field": "deposit_months", "label": "Tiền cọc"}, {"field": "furnishing", "label": "Nội thất"}]))]
REPLY = {"/api/listings": {"items": ITEMS, "total": 3, "filter": "missing"}}


@n2.needs_node
def test_js_filter_sends_param_and_labels_name_missing_items(tmp_path):
    r = n2.v3(tmp_path, "/listings?filter=missing", replies=REPLY)
    urls = [u[1] for u in r["urls"] if u[1].startswith("/api/listings")]
    assert urls and "filter=missing" in urls[0], urls
    html = r["html"]
    assert "Thiếu: giá thuê, ảnh" in html
    assert "Thiếu: số phòng tắm" in html
    assert "Thiếu: tiền cọc, nội thất" in html
    assert 'data-go="/listings/L1/edit?field=price_vnd"' in html
    assert 'data-go="/listings/L3/edit?field=deposit_months"' in html
    chips = [n.text for n in n2.buttonish(html)]
    assert any("Thiếu thông tin" in c for c in chips), chips


@n2.needs_node
def test_js_normal_list_has_no_missing_label_or_filter_param(tmp_path):
    r = n2.v3(tmp_path, "/listings", replies=n2.LIST_REPLY)
    assert "Thiếu:" not in r["html"] and "Thiếu thông tin" not in r["html"]
    urls = [u[1] for u in r["urls"] if u[1].startswith("/api/listings")]
    assert urls and "filter=" not in urls[0], urls
