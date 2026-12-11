"""FRESHLABEL /kho (Khanh duyệt 11/12/2026): trang kho công khai hiện «Xác nhận còn trống N ngày trước» cho mỗi căn.

Khanh chọn (popup 11/12): tuổi = lần xác nhận MỚI NHẤT của căn (bất kỳ môi giới nào rao căn đó, gồm cả tuổi nhóm
kho_group_fresh), tức đúng con số /kho dùng để ẩn căn; dòng mới THAY ngày «dd/m» cũ; câu chữ y nguyên 5 thứ tiếng đã
duyệt cho /s/ (docs/design/fresh-label-2026-12-11.md). Chỉ khi AVAIL_ENABLED."""
import re
import sqlite3
import time
from contextlib import closing

import pytest

from khoreview_harness import A, ADMIN, B, DAY, ROOT, world  # noqa: F401

PHOTOS = ["P1", "P2", "P3"]
OTHER = ["Q1", "Q2", "Q3"]


@pytest.fixture
def on(monkeypatch):
    monkeypatch.setenv("AVAIL_ENABLED", "1")
    monkeypatch.delenv("TRUENEST_ENV", raising=False)
    for key in ("AVAIL_UNCERTAIN_DAYS", "AVAIL_HIDE_DAYS"):
        monkeypatch.delenv(key, raising=False)


def _age(world, lid, days):
    ts = time.time() - days * DAY
    with closing(sqlite3.connect(world.path)) as conn:
        conn.execute("UPDATE tg_listings SET created_at=?, updated_at=?, confirmed_at=?, last_shared_at=NULL WHERE id=?",
                     (ts, ts, ts, lid))
        conn.commit()


def _entry_of(world, lid):
    stock = world.stock()
    found = [e for e in stock if lid in {e["id"], *(e.get("source_ids") or ())}]
    if not found:
        from db import public_stock
        index = public_stock.stock_index_only(world.path)
        found = [e for e in stock if e["id"] == index.get(lid)]
    assert len(found) == 1, (lid, [e["id"] for e in stock])
    return found[0]


@pytest.mark.parametrize("days,old", [(0, False), (1, False), (6, False), (14, False), (16, True)])
def test_entry_carries_days_and_old_flag(world, on, days, old):
    world.add("ka", A, PHOTOS)
    _age(world, "ka", days + 0.1)
    assert _entry_of(world, "ka")["fresh"] == {"days": days, "old": old}


def test_old_follows_the_uncertain_setting(world, on, monkeypatch):
    monkeypatch.setenv("AVAIL_UNCERTAIN_DAYS", "5")
    world.add("ka", A, PHOTOS)
    _age(world, "ka", 6.1)
    assert _entry_of(world, "ka")["fresh"] == {"days": 6, "old": True}


def test_off_means_no_field_and_the_old_date_stays(world, monkeypatch):
    monkeypatch.setenv("AVAIL_ENABLED", "0")
    world.add("ka", A, PHOTOS)
    _age(world, "ka", 3.1)
    e = _entry_of(world, "ka")
    assert "fresh" not in e and e.get("updated_at")


def test_a_home_takes_its_freshest_copy(world, on):
    """Khanh 11/12: newest confirmation of the home by ANY broker; the other broker's 10-day copy does not age it."""
    world.add("ka", A, PHOTOS)
    world.add("kb", B, PHOTOS, price_vnd=11_000_000)
    _age(world, "ka", 3.1)
    _age(world, "kb", 10.1)
    e = _entry_of(world, "ka")
    assert _entry_of(world, "kb")["id"] == e["id"], "fixture: the two copies must be one home"
    assert e["fresh"] == {"days": 3, "old": False}


def test_group_freshness_counts(world, on):
    """A copy whose own date is old but whose same-home group was confirmed recently (kho_group_fresh) is fresh:
    the same age /kho hides homes by (kho_age.kho_ages)."""
    world.add("ka", A, OTHER)
    _age(world, "ka", 17.1)
    from db import availability
    from db.core import connect
    with closing(connect(world.path)) as conn:
        availability.migrate(conn)
        now = time.time()
        conn.execute("INSERT INTO kho_group_fresh(listing_id, fresh_at, source_listing_id, kind, at) VALUES (?,?,?,?,?)",
                     ("ka", now - 2.1 * DAY, "zz", "test", now))
        conn.commit()
    assert _entry_of(world, "ka")["fresh"] == {"days": 2, "old": False}


def test_web_json_keeps_the_field(world, on):
    from webapp import kho_public
    world.add("ka", A, PHOTOS)
    _age(world, "ka", 6.1)
    kho_public.reset()
    from db import settings
    settings.set("RENTER_STOCK_ENABLED", True, ADMIN, path=world.path)
    body, status = kho_public.list_stock({}, "127.0.0.9", path=world.path)
    assert status == 200 and body["items"] and body["items"][0]["fresh"] == {"days": 6, "old": False}
    detail, status = kho_public.get_entry(body["items"][0]["id"], {}, "127.0.0.9", path=world.path)
    assert status == 200 and detail["fresh"] == {"days": 6, "old": False}


def _js_strings(lang):
    src = (ROOT / "webapp" / "static" / "kho" / "kho-i18n.js").read_text(encoding="utf-8")
    out = {}
    for block in re.findall(r"(?:S\.%s = \{|Object\.assign\(S\.%s, \{)(.*?)\n  \}" % (lang, lang), src, re.S):
        out.update(re.findall(r"'(fresh\.[a-z]+)': '([^']*)'", block))
    assert len(out) == 5, (lang, out)
    return out


@pytest.mark.parametrize("lang", ["vi", "en", "ko", "zh", "ru"])
def test_copy_is_the_approved_text_verbatim(lang):
    from webapp import share_text
    js = _js_strings(lang)
    for key in ("today", "yday", "days", "last", "stale"):
        assert js["fresh." + key] == share_text.TEXT[lang]["fresh_" + key], (lang, key)


def test_ui_replaces_the_date_and_wires_every_view():
    src = (ROOT / "webapp" / "static" / "kho" / "kho-ui.js").read_text(encoding="utf-8")
    assert "function rowDate(e) { if (e && e.fresh) { return ''; }" in src
    assert src.count("freshLine(e, 'fr')") == 1 and src.count("freshLine(e, 'kfr')") == 1
    assert "+ badges + freshDetail(e) +" in src
    css = (ROOT / "webapp" / "static" / "kho" / "kho.css").read_text(encoding="utf-8")
    rules = css[css.index("FRESHLABEL"):css.index(".kfrw")]
    assert not re.search(r"#[0-9a-fA-F]{3,6}", rules)
