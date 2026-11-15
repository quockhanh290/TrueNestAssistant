"""MULTICITY2 lượt 2c — chữ và nút đọc từ cities.py (đặc tả .coord/multicity2/spec.md mục 4).

Tệp 2c: feat_clients.py, feat_intake.py, feat_listings.py, templates_core.py,
webapp/static/v2/pages-forms.js (+ webapp/server.py chèn thẻ meta quận vào trang v2).
Ghim hành vi (ví dụ là một quận của thành phố, nút giữ mã callback cũ), không ghim nguyên câu.

Trên main 91181d6: quét nguồn + hàm mới + thành phố giả ĐỎ; canh chữ Đà Nẵng XANH.
"""
import ast
import json
import os
import re
import sys

import pytest

import mc2_common as mc

os.environ["LISTING_AI"] = "0"
sys.path.insert(0, str(mc.ROOT / "webapp"))

from geo import cities  # noqa: E402
from broker_clients import feat_clients  # noqa: E402
from listings import feat_listings  # noqa: E402
from listings import templates_core  # noqa: E402

PAGES_FORMS = mc.ROOT / "webapp" / "static" / "v2" / "pages-forms.js"


@pytest.fixture
def fake(tmp_path):
    mc.register_fake(cities, tmp_path)
    yield mc.FAKE
    mc.unregister_fake(cities)


def need(module, name):
    fn = getattr(module, name, None)
    assert callable(fn), f"{module.__name__}.{name} chưa có (spec mục 4)"
    return fn


# ================================================================ source scan (red on main)

@pytest.mark.parametrize("name", mc.FILES_2C)
def test_no_da_nang_name_written_in_code(name):
    path = mc.ROOT / name
    assert path.is_file(), path
    hits = mc.hits_in(path, mc.dn_words())
    assert hits == [], f"{name}: {sorted(set((l, w) for _, l, w in hits))[:20]}"


def test_scan_list_is_not_empty_and_js_scanner_skips_comments(tmp_path):
    assert len(mc.FILES_2C) == 5
    planted = tmp_path / "p.js"
    planted.write_text("// Sơn Trà\n/* Hải Châu */\nvar A = ['Cẩm Lệ'];\n", encoding="utf-8")
    assert [w for _, _, w in mc.hits_in(planted, mc.dn_words())] == ["Cẩm Lệ"]


# ================================================================ Da Nang text guards (green)

def test_guard_location_edit_examples_are_a_da_nang_address():
    q = feat_listings._EDIT_QUESTION["location"]
    assert "Sơn Trà" in q and "{pn}" in q
    _, err = feat_listings._validate_edit("location", "???")
    assert err and "Sơn Trà" in err


def test_guard_builtin_greeting_names_the_city():
    chao = templates_core.BUILTINS["chao"]
    assert "Đà Nẵng" in chao["content"] and "Da Nang" in chao["content_en"]
    for key in ("{client_name}", "{broker_name}"):
        assert key in chao["content"] and key in chao["content_en"]
    assert templates_core.unknown_placeholders(chao["content"]) in ([], (), set(), None)


# ================================================================ client area buttons

def test_area_buttons_keep_the_old_callback_codes():
    choices = need(feat_clients, "req_area_choices")()
    assert [tuple(x) for x in choices] == list(zip(mc.DN_BUTTONS, mc.DN_BUTTON_CODES))
    label = need(feat_clients, "req_area_label")
    assert [label(code) for code in mc.DN_BUTTON_CODES] == list(mc.DN_BUTTONS)
    assert label("hoa_vang") is None and label("any") is None and label("bogus") is None


def test_area_buttons_of_the_second_city(fake):
    choices = [tuple(x) for x in need(feat_clients, "req_area_choices")(fake)]
    assert choices == [("Nam Thử", "nam_thu"), ("Bắc Thử", "bac_thu")]
    assert need(feat_clients, "req_area_label")("bac_thu", fake) == "Bắc Thử"
    assert need(feat_clients, "req_area_label")("son_tra", fake) is None
    assert mc.leaked(choices) == []


def _function_using(tree, needle):
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if any(isinstance(c, ast.Constant) and isinstance(c.value, str) and needle in c.value
                   for c in ast.walk(node)):
                yield node


def _names(node):
    return {n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)} | \
           {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}


def test_area_button_handler_uses_the_helpers():
    tree = ast.parse((mc.ROOT / "broker_clients/feat_clients.py").read_text(encoding="utf-8"))
    handlers = list(_function_using(tree, "clients:reqarea:"))
    assert handlers, "handler of clients:reqarea: not found"
    used = set().union(*(_names(h) for h in handlers))
    assert {"req_area_choices", "req_area_label"} <= used


# ================================================================ example texts read cities

@pytest.mark.parametrize("name,api", [
    ("broker_clients/feat_clients.py", {"example_district"}),
    ("intake/feat_intake.py", {"example_district"}),
    ("listings/feat_listings.py", {"example_address"}),
])
def test_example_texts_call_cities(name, api):
    tree = ast.parse((mc.ROOT / name).read_text(encoding="utf-8"))
    used = {n.attr for n in ast.walk(tree)
            if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "cities"}
    assert api <= used, f"{name} missing {sorted(api - used)}"


def test_example_district_is_read_when_the_text_is_built():
    """feat_clients / feat_intake ask cities at call time (inside functions), so a city chosen
    later is not frozen at import."""
    for name in ("broker_clients/feat_clients.py", "intake/feat_intake.py"):
        tree = ast.parse((mc.ROOT / name).read_text(encoding="utf-8"))
        inside = [n for f in ast.walk(tree) if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef))
                  for n in ast.walk(f) if isinstance(n, ast.Attribute) and n.attr == "example_district"]
        assert len(inside) >= 3, (name, len(inside))


# ================================================================ templates

def test_builtin_templates_per_city(fake):
    build = need(templates_core, "builtin_templates")
    dn = build()
    assert dn["chao"]["content"] == templates_core.BUILTINS["chao"]["content"]
    assert set(dn) == set(templates_core.BUILTINS)
    other = build(fake)
    assert "Thành phố Thử" in other["chao"]["content"] and "Đà Nẵng" not in other["chao"]["content"]
    assert "Test City" in other["chao"]["content_en"] and "Da Nang" not in other["chao"]["content_en"]
    assert set(other) == set(dn)


# ================================================================ mini app fallback list

def test_server_gives_the_district_meta():
    import webapp.server as server
    meta = need(server, "v2_city_meta")()
    m = re.search(r'<meta\s+name="tn-districts"\s+content="([^"]*)"\s*/?>', meta)
    assert m, meta
    import html
    assert json.loads(html.unescape(m.group(1))) == list(mc.DN_DISTRICTS)


def test_server_meta_of_the_second_city(fake):
    import html
    import webapp.server as server
    meta = need(server, "v2_city_meta")(fake)
    m = re.search(r'content="([^"]*)"', meta)
    assert json.loads(html.unescape(m.group(1))) == list(mc.FAKE_DISTRICTS)
    assert mc.leaked(meta) == []


def test_v2_page_handler_inserts_the_meta():
    tree = ast.parse((mc.ROOT / "webapp" / "server.py").read_text(encoding="utf-8"))
    v2 = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_v2"]
    assert v2, "_v2 not found"
    assert "v2_city_meta" in _names(v2[0])


def test_pages_forms_reads_the_meta_and_writes_no_district():
    code = mc.js_code_text(PAGES_FORMS)
    assert re.search(r"""meta\[name=["']tn-districts["']\]""", code), "reads the server meta"
    assert "JSON.parse" in code
    m = re.search(r"var\s+DISTRICTS\s*=\s*([^;]*);", code)
    assert m, "DISTRICTS still declared"
    assert not m.group(1).strip().startswith("["), "DISTRICTS must not be a written list: " + m.group(1)
    assert mc.hits_in(PAGES_FORMS, mc.dn_words()) == []
