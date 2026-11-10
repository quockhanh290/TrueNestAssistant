"""SETCOUNT: in 'Chon de gui' mode the header count and footer follow the sendable list, hidden unless ready."""
import json

from acceptance.uistates import uis_harness as H
from acceptance.sendstates.test_select_mode_states import START, _sendable, _run


def _plain(tmp_path):
    return H.render(tmp_path, "/listings", {"GET /api/listings": __import__(
        "acceptance.sendstates.test_select_mode_states", fromlist=["LIST"]).LIST}, name="plain")["first"]["html"]


def test_plain_list_counts_all(tmp_path):
    html = _plain(tmp_path)
    assert "3 căn" in html and "Hiển thị 3 / 3 căn" in html


def test_not_ready_states_hide_counts(tmp_path):
    for i, send in enumerate((["network", ""], [401, json.dumps({"error": "unauthorized"})], _sendable([]))):
        html = _run(tmp_path, send, "nr%d" % i)["after"]["html"]
        assert "Hiển thị" not in html and "<b>3 căn" not in html, i


def test_ready_counts_sendable_only(tmp_path):
    html = _run(tmp_path, _sendable([{"id": "tg:1"}, {"id": "tg:2"}]), "rdy")["after"]["html"]
    assert "2 căn gửi được" in html and "Hiển thị 2 / 2 căn gửi được" in html
    assert "<b>3 căn" not in html and "Hiển thị 3 / 3" not in html
