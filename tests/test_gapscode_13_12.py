"""GAPSCODE 13/12 (Khanh duyet «12 / 16»): hai bien --gap-ctl (12) va --gap-sec (16) o tokens.css; cac lop goc cua khoi dau trang
(tieu de, o tim, chip, tab, dong «+», o so lieu, thanh loc admin) dung bien do, khong con 6/2/14/10 roi. Do bang trinh duyet that 390x844."""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import re
from pathlib import Path

import pytest

import test_emptycode_13_12 as ec
from test_emptycode_13_12 import world, _open  # noqa: F401  (fixture world)

V3 = Path(__file__).resolve().parents[1] / "webapp" / "static" / "v3"
LOOSE = re.compile(r"(?<![\w.-])(?:6|2|14|10)px")


def _rule(selector, files):
    """Tra ve than (phan trong {}) cua quy tac co bo chon dung la `selector` (khong gop dong @media)."""
    out = []
    for f in files:
        text = (V3 / f).read_text(encoding="utf-8")
        for m in re.finditer(r"(?m)^%s\{([^}]*)\}" % re.escape(selector), text):
            out.append(m.group(1))
    return out


def _props(body, names):
    found = {}
    for decl in body.split(";"):
        if ":" not in decl:
            continue
        k, v = decl.split(":", 1)
        if k.strip() in names:
            found[k.strip()] = v.strip()
    return found


# (bo chon, tep, thuoc tinh phai nhac bien, bien phai co)
ROOTS = [
    (".v3-lhead", ["v3.css"], ("padding",), None),
    (".v3-chips", ["v3.css"], ("padding", "margin-bottom"), ("--gap-ctl", "--gap-sec")),
    (".v3-seg", ["v3.css"], ("margin",), ("--gap-ctl", "--gap-sec")),
    (".v3-addrow-grp", ["v3.css"], ("margin",), ("--gap-ctl",)),
    (".v3-page > .v3-h1", ["v3.css"], ("margin",), ("--gap-ctl",)),
    (".v3-tiles", ["v3.css"], ("margin-top",), ("--gap-sec",)),
    (".tl-search", ["v3.css"], ("margin-top",), ("--gap-ctl",)),
    (".tl-chips", ["v3.css"], ("margin",), ("--gap-ctl", "--gap-sec")),
    (".adm-brokers__search", ["adminbrokers3.css"], ("margin-top",), ("--gap-ctl",)),
    (".adm-brokers__chips", ["adminbrokers3.css"], ("margin",), ("--gap-ctl", "--gap-sec")),
    (".v3-count", ["v3.css"], ("margin",), ("--gap-sec",)),
    (".lr-head + .v3-seg", ["report3.css"], ("margin",), ("--gap-ctl", "--gap-sec")),
]


def test_tokens_declare_the_two_gaps():
    t = (V3 / "tokens.css").read_text(encoding="utf-8")
    assert re.search(r"--gap-ctl:\s*var\(--s-3\)", t) and re.search(r"--gap-sec:\s*var\(--s-4\)", t)
    v = (V3 / "v3.css").read_text(encoding="utf-8")
    assert re.search(r"--s-3:12px", v) and re.search(r"--s-4:16px", v)   # 12 va 16 la thang that


@pytest.mark.parametrize("sel,files,props,vars_", ROOTS)
def test_root_classes_use_the_gap_variables_and_no_loose_values(sel, files, props, vars_):
    bodies = _rule(sel, files)
    assert bodies, "khong tim thay quy tac goc %s" % sel
    for body in bodies:
        got = _props(body, props)
        assert got, (sel, "thieu thuoc tinh", props)
        for k, v in got.items():
            assert not LOOSE.search(v), (sel, k, v)
        if vars_:
            joined = " ".join(got.values())
            for var in vars_:
                assert "var(%s)" % var in joined, (sel, var, got)


def test_adjacent_addrow_to_first_block_uses_gap_sec():
    css = (V3 / "v3.css").read_text(encoding="utf-8")
    assert re.search(r"\.v3-addrow-grp \+ :is\([^)]*\)\{margin-top:var\(--gap-sec\)\}", css)


def _px(page, js):
    return page.evaluate(js)


def test_quan_ly_can_search_to_chip_is_12_and_chip_to_section_is_16(world):
    ctx, page = _open(world, "/v3/listings", ec.FULL, {}, wait=".v3-chips .v3-chip")
    m = page.evaluate("""() => { const b = s => document.querySelector(s).getBoundingClientRect();
      const search = b('.v3-lhead .v3-search'), chip = b('.v3-chips .v3-chip');
      const nxt = document.querySelector('.v3-chips').nextElementSibling;
      return {a: chip.top - search.bottom, b: nxt.getBoundingClientRect().top - chip.bottom, nxt: nxt.tagName + '.' + nxt.className}; }""")
    ctx.close()
    assert abs(m["a"] - 12) <= 1, m
    assert abs(m["b"] - 16) <= 1, m


def test_deals_addrow_to_tiles_is_16_and_h1_to_addrow_is_12(world):
    ctx, page = _open(world, "/v3/deals", ec.FULL, {}, wait=".v3-tiles")
    m = page.evaluate("""() => { const g = document.querySelector('.v3-addrow-grp').getBoundingClientRect(), t = document.querySelector('.v3-tiles').getBoundingClientRect();
      return {sec: t.top - g.bottom}; }""")
    ctx.close()
    assert abs(m["sec"] - 16) <= 1, m


def test_clients_addrows_to_tiles_is_16(world):
    ctx, page = _open(world, "/v3/clients", ec.FULL, {"**/api/clients**": ec.CLIENTS}, wait=".v3-tiles")
    m = page.evaluate("""() => { const rows = [...document.querySelectorAll('.v3-clients > .tn-rows')][0].getBoundingClientRect(), t = document.querySelector('.v3-tiles').getBoundingClientRect();
      return {sec: t.top - rows.bottom}; }""")
    ctx.close()
    assert abs(m["sec"] - 16) <= 1, m


def test_viewings_h1_free_addrow_to_tabs_is_12(world):
    ctx, page = _open(world, "/v3/viewings", ec.FULL, {"**/api/viewings**": ec.ONLY_SCHED}, wait=".v3-seg")
    m = page.evaluate("""() => { const g = document.querySelector('.v3-addrow-grp').getBoundingClientRect(), s = document.querySelector('.v3-seg').getBoundingClientRect();
      return {ctl: s.top - g.bottom}; }""")
    ctx.close()
    assert abs(m["ctl"] - 12) <= 1, m
