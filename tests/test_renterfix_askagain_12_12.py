"""RENTERFIX 12/12 (lỗi 2, app side): the price-changed question in the renter app v3 shows the two approved labels from
renter_text (RENTERCOPY, sent by the server as changed.yes / changed.no), tells the server «Bỏ căn này» (so the bot stops
asking) and does not swallow a network error. Server side: tests/acceptance/kho_rule/test_renterfix_price_12_12.py."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _ask_again():
    src = (ROOT / "webapp" / "static" / "v3" / "pages-r3-request.js").read_text(encoding="utf-8")
    start = src.index("function askAgain(")
    return src[start:src.index("function send()", start)]


def test_the_question_uses_the_two_approved_labels():
    body = _ask_again()
    assert "PF.choose(changed.question" in body
    assert "text: changed.yes" in body and "text: changed.no" in body


def test_skip_is_told_to_the_server():
    body = _ask_again()
    assert "API.renterStockSkip(ctx.params.id, changed.key, changed.price_vnd)" in body
    api = (ROOT / "webapp" / "static" / "v2" / "api2.js").read_text(encoding="utf-8")
    assert re.search(r"renterStockSkip: function .*'/api/renter/stock/' \+ seg\(id\) \+ '/skip'", api)


def test_a_network_error_is_shown_not_swallowed():
    body = _ask_again()
    assert "function () { load(); }" not in body
    assert "t('kho_error_body')" in body and "state('expired')" in body
