"""CXDRAFT: after settling an item in "Cần xem" and saving the form, Back/Xong must land on the
list, not on the stale detail page ("Em không tìm thấy mục này.", Khanh 08/11 on a real phone).

Written by the coder (Sonnet), not the gate; static checks of pages-canxem.js. The coordinator
checks the real behaviour in a browser.
"""
import re
from pathlib import Path

SRC = (Path(__file__).resolve().parents[3] / "webapp" / "static" / "v2" / "pages-canxem.js").read_text(encoding="utf-8")


def test_leaving_the_detail_uses_replace_not_go():
    assert "App.go(" not in SRC, "a route that leaves the detail page with App.go keeps it in history"
    assert SRC.count("App.replace(") >= 3
    # the three exits: open form, openListing (also used by merge / update), stray "Tạo tin mới"
    assert re.search(r"App\.replace\(data\.form", SRC)
    assert re.search(r"function openListing[^}]*App\.replace\(res\.open\)", SRC, re.S)


def test_a_reload_that_finds_the_item_gone_goes_back_without_a_toast():
    m = re.search(r"function loadItem\(\) \{(.*?)\n    \}\n", SRC, re.S)
    assert m, "detail loader wrapper missing"
    body = m.group(1)
    assert "404" in body and "409" in body and "App.back()" in body
    assert "toast" not in body.lower()
    assert "UI.load(body, loadItem" in SRC
    # button errors keep their toast
    assert re.search(r"function fail\(e\)[^}]*UI\.toast", SRC, re.S)
