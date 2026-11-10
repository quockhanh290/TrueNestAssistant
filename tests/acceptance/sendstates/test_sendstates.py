"""SENDSTATES: /send/clients with no clients, /send/review bottom buttons by state."""
import json

from acceptance.uistates import uis_harness as H

PREVIEW = {"text": "Chào anh", "lang": "vi", "templates": [{"key": "greet", "label": "Chào"}],
           "listings": [{"id": "tg:1", "title": "Căn A"}], "text_limit": 1000}


def _clients(tmp_path, clients, click=None):
    r = {"GET /api/send/clients": [200, json.dumps({"clients": clients})]}
    return H.render(tmp_path, "/send/clients?ids=tg:1", r, click=click, name="sc")


def _review(tmp_path, reply, name):
    r = {"POST /api/send/preview": reply}
    return H.render(tmp_path, "/send/review?ids=tg:1&client=cli:1", r, name=name)


def test_clients_empty_has_empty_block_and_add_client(tmp_path):
    first = _clients(tmp_path, [])["first"]["html"]
    assert "Chưa có khách nào" in first
    assert 'data-go="/clients/new"' in first


def test_clients_empty_none_row_is_tappable_row_with_chevron(tmp_path):
    html = _clients(tmp_path, [])["first"]["html"]
    i = html.index("data-client-none")
    row = html[html.rfind("<button", 0, i): html.index("</button>", i)]
    assert "tn-row" in row and "tn-row__chev" in row and "Gửi không chọn khách" in row


def test_clients_with_clients_no_empty_block(tmp_path):
    html = _clients(tmp_path, [{"id": "cli:1", "name": "An", "selectable": True}])["first"]["html"]
    assert "Chưa có khách nào" not in html and "data-client-none" in html


def _main(res):
    return [b for b in res["buttons"] if "main" in b]


def test_review_no_bottom_button_while_loading(tmp_path):
    res = _review(tmp_path, [200, json.dumps(PREVIEW)], "rl")  # data baseline
    assert _main(res), res["buttons"]
    # loading: reply never resolved is not simulable; the first chrome pass precedes the data
    assert res["buttons"][0] == [], res["buttons"]


def test_review_no_bottom_button_on_network_error(tmp_path):
    res = _review(tmp_path, ["network", ""], "rn")
    assert not _main(res), res["buttons"]


def test_review_no_bottom_button_on_401(tmp_path):
    res = _review(tmp_path, [401, json.dumps({"error": "unauthorized"})], "r4")
    assert not _main(res), res["buttons"]
