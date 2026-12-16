"""STATUSROW 16/12: chi tiet can (v3, broker) co khoi «Tinh trang» 2 chip [Con trong] [Da thue]; cham doi ngay, khong mo sheet."""
import _layout  # noqa: F401
from pathlib import Path

import test_v3_n2 as n2
from test_v3_n2fix import detail

needs_node = n2.needs_node
SRC = (Path(__file__).resolve().parents[1] / "webapp/static/v3/pages-listings.js").read_text(encoding="utf-8")


def _chips(html):
    return [x for x in n2.tree(html).nodes if "data-st-chip" in x.attrs and x.attrs["data-st-chip"] != "refresh"]


def _refresh(html):
    return [x for x in n2.tree(html).nodes if x.attrs.get("data-st-chip") == "refresh"]


def _page(tmp_path, **over):
    over.setdefault("missing_required", [])
    return n2.v3(tmp_path, "/listings/L1", replies=detail(**over))


def _tap(tmp_path, which, **over):
    over.setdefault("missing_required", [])
    r = n2.v3(tmp_path, "/listings/L1", replies=detail(**over), steps=[{"click": '@[data-st-chip="%s"]' % which}])
    assert not r["clickErrors"], r["clickErrors"]
    return [(u[0], u[1].split("?")[0], u[2]) for u in r["afters"][0]["urls"] if u[0] in ("PUT", "POST")]


@needs_node
def test_switch_present_and_current_half_is_checked(tmp_path):
    for status, on in (("submitted", "submitted"), ("rented", "rented")):
        html = _page(tmp_path, status=status)["html"]
        chips = _chips(html)
        assert [c.attrs["data-st-chip"] for c in chips] == ["submitted", "rented"], chips
        assert [c.attrs["data-st-chip"] for c in chips if c.attrs.get("aria-checked") == "true"] == [on], status
        assert all(c.attrs.get("role") == "radio" for c in chips)
        assert [c.text for c in chips] == ["Còn trống", "Đã thuê"]
        grp = [x for x in n2.tree(html).nodes if x.attrs.get("role") == "radiogroup"]
        assert len(grp) == 1 and grp[0].attrs["data-pos"] == ("0" if on == "submitted" else "1")
        assert not _refresh(html)


@needs_node
def test_other_status_has_no_chip_on(tmp_path):
    html = _page(tmp_path, status="uncertain")["html"]
    chips = _chips(html)
    assert len(chips) == 2 and not [c for c in chips if c.attrs.get("aria-checked") == "true"]
    assert [x for x in n2.tree(html).nodes if x.attrs.get("role") == "radiogroup"][0].attrs["data-pos"] == "none"


@needs_node
def test_draft_and_pending_have_no_block(tmp_path):
    for status in ("draft", "pending_info"):
        assert not _chips(_page(tmp_path, status=status)["html"]), status


@needs_node
def test_needs_refresh_no_half_checked_and_no_extra_button(tmp_path):
    html = _page(tmp_path, status="submitted", needs_refresh=True)["html"]
    chips = [x for x in n2.tree(html).nodes if "data-st-chip" in x.attrs]
    assert [c.text for c in chips] == ["Còn trống", "Đã thuê"], [c.text for c in chips]
    assert [c.attrs["data-st-chip"] for c in chips] == ["refresh", "rented"]
    assert not [c for c in chips if c.attrs.get("aria-checked") == "true"]
    assert [x for x in n2.tree(html).nodes if x.attrs.get("role") == "radiogroup"][0].attrs["data-pos"] == "none"
    warn = [x for x in n2.tree(html).nodes if "data-st-warn" in x.attrs]
    assert len(warn) == 1 and warn[0].text == "Cần xác nhận", warn


@needs_node
def test_switch_taps_use_selection_haptic(tmp_path):
    for which, over in (("rented", {}), ("refresh", {"needs_refresh": True})):
        r = n2.v3(tmp_path, "/listings/L1", replies=detail(status="submitted", missing_required=[], **over),
                  steps=[{"click": '@[data-st-chip="%s"]' % which}])
        hp = r["afters"][0]["haptics"]
        assert "select" in hp and "tap" not in hp, (which, hp)


@needs_node
def test_tap_rented_calls_status_without_sheet(tmp_path):
    calls = _tap(tmp_path, "rented", status="submitted")
    assert any(m == "PUT" and p == "/api/listing/L1/status" and '"rented"' in (b or "") for m, p, b in calls), calls


@needs_node
def test_tap_confirm_calls_refresh(tmp_path):
    calls = _tap(tmp_path, "refresh", status="submitted", needs_refresh=True)
    assert any(m == "POST" and p == "/api/listing/L1/refresh" for m, p, b in calls), calls
    assert not any(p.endswith("/status") for m, p, b in calls), calls


def test_wiring_hero_label_kept_and_chip_not_sheet():
    assert SRC.count('data-act="status"') >= 1   # nhan tren anh van mo statusSheet
    i = SRC.index("var sc = e.target.closest('[data-st-chip]')")
    assert "statusChipTap(" in SRC[i:i + 200] and "statusSheet(" not in SRC[i:i + 200]


@needs_node
def test_sub_line_only_when_needs_refresh(tmp_path):
    for status in ("submitted", "rented", "uncertain"):
        html = _page(tmp_path, status=status)["html"]
        assert not [x for x in n2.tree(html).nodes if "data-st-warn" in x.attrs], status
    html = _page(tmp_path, status="submitted", needs_refresh=False)["html"]
    assert "Cần xác nhận" not in html


@needs_node
def test_divider_only_when_no_half_is_selected(tmp_path):
    def divs(**kw):
        return [x for x in n2.tree(_page(tmp_path, **kw)["html"]).nodes if "v3-sw__div" in x.cls]
    assert len(divs(status="submitted", needs_refresh=True)) == 1
    assert not divs(status="submitted") and not divs(status="rented")
