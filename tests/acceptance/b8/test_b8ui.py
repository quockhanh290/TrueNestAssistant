"""B8UI: the one-broker admin review page needs a header (name, average, count) and its own error wording."""
import re
import pathlib

from b8_harness import ADMIN_URL, L, NAMES, admin_call, app, rw  # noqa: F401
from test_b8_admin import seeded_world, seeded  # noqa: F401

V2 = pathlib.Path(__file__).resolve().parents[3] / "webapp" / "static" / "v2"


def test_detail_carries_name_average_and_count(app, rw, seeded):
    seeded_world(app, rw)
    status, body = admin_call(app, f"{ADMIN_URL}/{L}?days=30")
    assert status == 200, body
    assert NAMES[L] in str(body.get("name"))
    assert body.get("n") == 4 and body.get("avg") == 3.5, body
    assert body["reviews"], "old fields stay"


def test_detail_stays_admin_only(app, rw, seeded):
    seeded_world(app, rw)
    status, _ = admin_call(app, f"{ADMIN_URL}/{L}", uid=L)
    assert status in (401, 403)


def test_review_error_wording_is_about_reviews_not_settings():
    src = (V2 / "pages-admin.js").read_text(encoding="utf-8")
    m = re.search(r"function reviewErrorHtml\(e\) \{(.*?)\n  \}", src, re.S)
    assert m, "the review pages have their own error renderer"
    body = m.group(1).lower()
    assert "cấu hình" not in body and "đánh giá" in body
    assert src.count("errorHtml: reviewErrorHtml") == 2
