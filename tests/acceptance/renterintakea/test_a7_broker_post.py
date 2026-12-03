"""A7: the post brokers / the board get (renter_post.build_broker_post) adds lease, furnishing and "Khách cần thêm"
lines, each hidden when there is no data. Wording approved 03/12: «Thời hạn: {n} tháng» · «Nội thất: {đủ/cơ bản/không
cần}» · «Khách cần thêm: {các ý}», labels = db.softreq.LABEL_VI."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ria_harness import POST_FURN, STORE_KEY, base_fields, prod  # noqa: E402

from db import softreq  # noqa: E402


def _post(fields, original_text=None):
    row = {"parsed_fields": fields}
    if original_text is not None:
        row["original_text"] = original_text
    return prod("renter.renter_post").build_broker_post(row)


def _lines(text):
    return [line.strip() for line in text.splitlines()]


def test_a7_three_lines_with_data():
    for code, word in POST_FURN.items():
        post = _post(base_fields(lease_months=12, furnishing=code, **{STORE_KEY: ["car", "near_beach"]}))
        lines = _lines(post)
        assert "Thời hạn: 12 tháng" in lines, post
        assert "Nội thất: " + word in lines, post
        want = "Khách cần thêm: " + ", ".join([softreq.LABEL_VI["near_beach"], softreq.LABEL_VI["car"]])
        assert want in lines, post


def test_a7_lines_hidden_without_data_and_no_raw_text():
    post = _post(base_fields(**{STORE_KEY: []}), original_text="Cần căn gần biển, gọi 0905123456")
    lines = _lines(post)
    assert post.strip() and not any(x.startswith(("Thời hạn:", "Nội thất:", "Khách cần thêm:")) for x in lines), post
    assert "0905123456" not in post and "gọi" not in post, post
    # the same request with data shows them (so the check above can fail)
    assert any(x.startswith("Thời hạn:") for x in _lines(_post(base_fields(lease_months=6)))), "lease line missing"


def test_a7_old_request_reads_wishes_from_its_text():
    # no saved key (a request from before A1): the shared reader falls back to the text, the post shows labels only
    post = _post(base_fields(), original_text="Cần căn gần biển, có chỗ để ô tô, gọi 0905123456")
    want = "Khách cần thêm: " + ", ".join([softreq.LABEL_VI["near_beach"], softreq.LABEL_VI["car"]])
    assert want in _lines(post), post
    assert "0905123456" not in post
