"""ASKQ: source gates of the mini app layer (spec 1.8, T29 T30; CLAUDE.md A.1, B.8). The 390px pictures of the four
states, with the keyboard open, are checked by eye against the approved mock C:/tmp/askq-mock-0707/shots/1-8; this file
only locks what a machine can read. Red on main 180d7e0a: api2.js has no renterAsk / renterAskList."""
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
V2 = os.path.join(ROOT, "webapp", "static", "v2")
V3 = os.path.join(ROOT, "webapp", "static", "v3")


def read(path):
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def offers_page():
    return read(os.path.join(V3, "pages-r3-offers.js"))


def test_the_api_layer_has_the_two_askq_calls():
    src = read(os.path.join(V2, "api2.js"))
    for name in ("renterAsk", "renterAskList"):
        assert re.search(r"\b%s\s*[:(=]" % name, src), f"api2.js has no {name} (spec 1.8)"
    assert "/ask" in src


def test_the_page_asks_through_the_api_layer_only():
    src = offers_page()
    assert "renterAsk(" in src or "renterAsk (" in src, "the detail page does not send questions through api2.js"
    assert "renterAskList" in src, "the detail page does not poll through api2.js (spec 1.6)"
    for banned in ("fetch(", "window.Telegram", "location.search", "XMLHttpRequest"):
        assert banned not in src, banned


def test_no_hex_colour_in_the_page():
    src = offers_page()
    assert not re.findall(r"#[0-9a-fA-F]{3,6}\b", re.sub(r"(?m)//.*$", "", src)), "colours only through v3/tokens.css"


def test_the_send_button_is_in_the_content_not_a_second_bottom_button():
    """The screen keeps exactly one bottom button («Chọn căn này», spec 1.8): no new actionbar/main-button call
    is tied to the question form."""
    src = offers_page()
    block = src[src.find("askq"):] if "askq" in src else ""
    assert block, "the page has no askq block"
    assert "setMainButton" not in block and "MainButton" not in block
