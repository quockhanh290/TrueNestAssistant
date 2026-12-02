"""DUPDIFF 02/12 (r55 case 55c0): the duplicate question's change list and "Cập nhật tất cả"
must not treat an accent-only street change or a re-ordered highlight list as a change.

One shared planner (db.listing_dupupdate._plan_fields) feeds the bot lines, the mini app preview and
the update, so what is not listed is not overwritten. Never import outside pytest: the sec1 world
gives each test its own temporary SQLite."""
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
SEC1 = HERE / "acceptance" / "sec1"
for p in (str(SEC1), str(HERE.parent)):
    if p not in sys.path:
        sys.path.insert(0, p)

from sec1_harness import app, sec, world  # noqa: E402,F401
from rawdesc_harness import BROKER  # noqa: E402


def _old(w, **parsed):
    base = {"price_vnd": 8_000_000, "street": "Vũ Ngọc Nhạ",
            "highlights": ["gần biển", "có ban công", "thang máy", "yên tĩnh"]}
    base.update(parsed)
    return w.db.create_listing(BROKER, raw_text="căn cũ", photo_file_ids=["AgDd1"], parsed=base,
                               status="submitted", path=w.path)


def _preview(w, old_id, new_parsed):
    from db import listing_dupupdate as d
    return d.dup_update_preview(new_parsed, [], old_id)


def _update(w, old_id, new_parsed):
    from db import listing_dupupdate as d
    return d.update_listing_from_duplicate(BROKER, old_id, parsed=new_parsed, source="bot",
                                           accept_fields=d.ALL_CHANGES)


def _fields(pv):
    return {c["field"] for c in pv["change"]} | {f["field"] for f in pv["fill"]}


def test_street_only_accent_not_listed_and_kept(app):
    old = _old(app)
    new = {"street": "Vu Ngoc Nha"}
    pv = _preview(app, old, new)
    assert "street" not in _fields(pv), pv
    from intake import review_queue
    assert not [l for l in review_queue.preview_lines(pv) if l.startswith("Đường")]
    _update(app, old, new)
    assert app.db.get_listing(old)["parsed"]["street"] == "Vũ Ngọc Nhạ"


def test_street_case_spacing_punct_not_listed(app):
    old = _old(app)
    assert "street" not in _fields(_preview(app, old, {"street": "  VU  ngoc, nha. "}))


def test_old_without_accent_new_with_accent_kept(app):
    old = _old(app, street="Vu Ngoc Nha")
    new = {"street": "Vũ Ngọc Nhạ"}
    assert "street" not in _fields(_preview(app, old, new))
    _update(app, old, new)
    assert app.db.get_listing(old)["parsed"]["street"] == "Vu Ngoc Nha"


def test_really_different_street_listed_and_updated(app):
    old = _old(app)
    new = {"street": "Nguyễn Văn Thoại"}
    pv = _preview(app, old, new)
    assert [(c["field"], c["old"], c["new"]) for c in pv["change"]] == [
        ("street", "Vũ Ngọc Nhạ", "Nguyễn Văn Thoại")]
    _update(app, old, new)
    # the field editor stores streets as "Đường <tên>"
    assert app.db.get_listing(old)["parsed"]["street"].endswith("Nguyễn Văn Thoại")


def test_highlights_reorder_not_listed(app):
    old = _old(app)
    new = {"highlights": ["gần biển", "có ban công", "yên tĩnh", "thang máy"]}
    assert "highlights" not in _fields(_preview(app, old, new))
    _update(app, old, new)
    assert app.db.get_listing(old)["parsed"]["highlights"] == ["gần biển", "có ban công", "thang máy", "yên tĩnh"]


def test_highlights_added_item_listed(app):
    old = _old(app)
    new = {"highlights": ["gần biển", "có ban công", "thang máy", "yên tĩnh", "hồ bơi"]}
    pv = _preview(app, old, new)
    assert "highlights" in {c["field"] for c in pv["change"]}, pv
