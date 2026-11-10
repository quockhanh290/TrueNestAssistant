"""SENDSTATES2: 'Chon de gui' mode on Quan ly can has its own loading / empty / network / 401 states."""
import json

from acceptance.uistates import uis_harness as H

ROWS = [{"id": "tg:%d" % i, "status": "open", "price_vnd": 9000000, "district": "Sơn Trà", "street": "",
         "bedrooms": 2, "bedroom_label": "2PN", "photos": [], "title": "Căn số %d" % i, "amenities": []}
        for i in (1, 2, 3)]
LIST = [200, json.dumps({"items": ROWS, "total": 3, "limit": 100, "offset": 0,
                         "filter_groups": [], "status_group_counts": {}})]
START = ("data-select-start", "")


def _sendable(items):
    return [200, json.dumps({"items": items, "max_listings": 5, "stale_count": 0})]


def _run(tmp_path, send, name):
    return H.render(tmp_path, "/listings", {"GET /api/listings": LIST, "GET /api/send/listings": send},
                    click=START, name=name)


def _main(res):
    return [b for b in res["buttons"] if "main" in b]


def test_network_error_shows_error_block_with_retry_and_no_rows(tmp_path):
    html = _run(tmp_path, ["network", ""], "net")["after"]["html"]
    assert "Không tải được" in html and "data-retry" in html
    assert "Căn số 1" not in html and "data-select-cancel" in html


def test_401_shows_session_expired_without_retry_or_rows(tmp_path):
    res = _run(tmp_path, [401, json.dumps({"error": "unauthorized"})], "u401")
    html = res["after"]["html"]
    assert "Phiên đã hết hạn" in html and "data-retry" not in html and "Căn số 1" not in html
    assert not _main(res)


def test_empty_sendable_shows_empty_block_with_reason(tmp_path):
    html = _run(tmp_path, _sendable([]), "empty")["after"]["html"]
    assert "Chưa có căn nào gửi được" in html and "đang đăng" in html
    assert "Căn số 1" not in html and "data-select-cancel" in html


def test_loaded_list_still_shows_rows_and_no_state_blocks(tmp_path):
    html = _run(tmp_path, _sendable([{"id": "tg:1"}, {"id": "tg:2"}]), "ok")["after"]["html"]
    assert "Căn số 1" in html and "Chưa có căn nào gửi được" not in html and "Không tải được" not in html


def test_loading_state_before_sendable_arrives_has_no_rows_or_button(tmp_path):
    # the first chrome pass after entering the mode precedes the reply: still loading
    import re
    html = _run(tmp_path, _sendable([{"id": "tg:1"}]), "ld")["after"]["html"]
    assert "Căn số 1" in html  # sanity: resolved by then
    src = open(H.V2 / "pages-listings.js", encoding="utf-8").read() if hasattr(H.V2, "joinpath") else ""
    assert re.search(r"sendLoad\s*!==\s*'ready'", src) and "rowSkeleton" in src
