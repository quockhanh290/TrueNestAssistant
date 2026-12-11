"""FRESH-LABEL 11/12 (Khanh, phuong an A): /s/ and /m/ show «Xac nhan con trong N ngay truoc».
One age source (db.availability._own_age_days), so the line always agrees with the «Chua xac nhan» chip."""
import re
import sqlite3
import pathlib
import sys
import time

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "webapp"))      # webapp.broker_page imports broker_page_copy

from core import config
import db
from webapp import broker_page, share, share_text

BROKER = 991411
DAY = 86400


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "fresh.sqlite"))
    db.init_db()
    db.get_or_create_broker(BROKER, "fresh-label", "Fresh Label")
    monkeypatch.setattr(share.avail_db, "enabled", lambda path=None: True)
    return config.DB_PATH


def _home(env, age_days, status="submitted"):
    lid = db.create_listing(BROKER, parsed={"district": "Sơn Trà", "property_type": "apartment", "bedrooms": 2,
                                            "price_vnd": 12_000_000}, status=status)
    ts = time.time() - age_days * DAY - 600
    with sqlite3.connect(env) as c:
        c.execute("UPDATE tg_listings SET confirmed_at=?, updated_at=?, created_at=?, last_shared_at=NULL WHERE id=?",
                  (ts, ts, ts, lid))
    return lid


def _page(env, age_days, lang="vi", status="submitted"):
    a = _home(env, age_days, status)
    b = _home(env, age_days, "rented")          # companion so the many-homes list is drawn; a rented home has no line
    html, code = share.render_share_page(db.create_share_page(BROKER, [a, b]), requested_lang=lang)
    assert code == 200
    return html


def _lines(html):
    return re.findall(r'<span class="fr(?: fr--old)?">.*?</span>', html)


@pytest.mark.parametrize("n,expect", [(0, "Xác nhận còn trống hôm nay"), (1, "Xác nhận còn trống hôm qua"),
                                      (6, "Xác nhận còn trống 6 ngày trước"), (14, "Xác nhận còn trống 14 ngày trước")])
def test_fresh_lines_within_limit(env, n, expect):
    html = _page(env, n)
    rows = _lines(html)
    assert len(rows) == 1 and expect in rows[0] and "fr--old" not in rows[0]
    assert 'class="frd"' in html and html.count(expect) == 2          # list row + detail
    assert "avail-warn" not in html and "Chưa xác nhận" not in html
    assert "M20 6 9 17l-5-5" in rows[0]


def test_old_home_has_last_confirmed_stale_frame_and_chip(env):
    html = _page(env, 16)
    rows = _lines(html)
    assert len(rows) == 1 and "fr--old" in rows[0] and "Xác nhận lần cuối 16 ngày trước" in rows[0]
    assert "M12 7v5l3 2" in rows[0]
    assert "⚠️ Xác nhận lần cuối 16 ngày trước. Hỏi môi giới trước khi đi xem." in html
    assert "Chưa xác nhận còn trống." not in html                      # the old frame text is replaced
    assert "Chưa xác nhận" in html                                      # chip stays


def test_rented_home_has_no_line(env):
    a = _home(env, 3, "rented")
    html, _ = share.render_share_page(db.create_share_page(BROKER, [a, _home(env, 3, "rented")]), requested_lang="vi")
    assert 'class="fr' not in html and 'class="frd"' not in html


def test_availability_off_draws_nothing(env, monkeypatch):
    monkeypatch.setattr(share.avail_db, "enabled", lambda path=None: False)
    html = _page(env, 6)
    assert 'class="fr' not in html and 'class="frd"' not in html and "Xác nhận còn trống" not in html and "Xác nhận lần cuối" not in html
    assert share._fresh_info({"status": "submitted", "confirmed_at": time.time()}) is None


def test_languages(env):
    assert "Confirmed available 6 days ago" in _page(env, 6, "en")
    assert "6일 전 공실 확인됨" in _page(env, 6, "ko")
    assert "6天前已确认有空房" in _page(env, 6, "zh")
    assert "Наличие подтверждено 6 дн. назад" in _page(env, 6, "ru")
    assert "Last confirmed 20 days ago" in _page(env, 20, "en")
    assert "⚠️ Last confirmed 20 days ago. Check with the agent before visiting." in _page(env, 20, "en")
    for lang in ("vi", "en", "ko", "zh", "ru"):
        for key in ("fresh_today", "fresh_yday", "fresh_days", "fresh_last", "fresh_stale"):
            assert share_text.TEXT[lang][key]


def test_boundary_uses_the_chip_test(monkeypatch):
    monkeypatch.setattr(share.avail_db, "enabled", lambda path=None: True)
    now = 1_800_000_000.0
    row = {"status": "submitted", "confirmed_at": now - 15 * DAY + 60, "created_at": now - 30 * DAY}
    assert share._fresh_info(row, now) == {"days": 14, "old": False}
    row["confirmed_at"] = now - 15 * DAY - 60
    assert share._fresh_info(row, now) == {"days": 15, "old": True}


def test_negotiating_home_carries_the_line_too(monkeypatch):
    """Khanh 11/12 «Thiếu dòng xác nhận n ngày trước»: a home under negotiation shows «Còn trống» on /m/, so it has the line."""
    monkeypatch.setattr(share.avail_db, "enabled", lambda path=None: True)
    now = 1_800_000_000.0
    row = {"status": "negotiating", "confirmed_at": now - 3 * DAY - 60, "created_at": now - 30 * DAY}
    assert share._fresh_info(row, now) == {"days": 3, "old": False}
    assert share._fresh_info(dict(row, status="rented"), now) is None


def test_fresh_info_matches_own_state(env):
    from db import availability as av, listings
    for n in (0, 1, 14, 15, 16, 30):
        row = listings._listing_dict(sqlite3.connect(env).execute("SELECT * FROM tg_listings WHERE id=?", (_home(env, n),)).fetchone()) \
            if False else db.get_listing(_home(env, n))
        info = share._fresh_info(row)
        assert info["days"] == n and info["old"] == (av.own_state(row) != "ok")


def test_m_row_and_detail(env):
    new, old = _home(env, 2), _home(env, 18)
    items = {i["id"]: i for i in broker_page._load_listings(BROKER)}
    row_new = broker_page._row(items[new], "vi", "fresh-label")
    row_old = broker_page._row(items[old], "en", "fresh-label")
    assert "Xác nhận còn trống 2 ngày trước" in row_new and "v3-lr__fr--old" not in row_new
    assert "Last confirmed 18 days ago" in row_old and "v3-lr__fr--old" in row_old
    kw = dict(self_href="/m/x/y", back_href="/m/x")
    d_new = share.render_stock_detail(BROKER, db.get_listing(new), "vi", **kw)
    d_old = share.render_stock_detail(BROKER, db.get_listing(old), "en", **kw)
    assert "Xác nhận còn trống 2 ngày trước" in d_new and 'class="frd"' in d_new
    assert "⚠️ Last confirmed 18 days ago. Check with the agent before visiting." in d_old and "avail-warn" in d_old


def test_m_off_draws_nothing(env, monkeypatch):
    lid = _home(env, 2)
    monkeypatch.setattr(share.avail_db, "enabled", lambda path=None: False)
    item = broker_page._load_listings(BROKER)[0]
    assert item["fresh"] is None and "v3-lr__fr" not in broker_page._row(item, "vi", "x")


def test_kho_public_has_no_line():
    import pathlib
    src = pathlib.Path(__file__).resolve().parent.parent / "webapp" / "kho_public.py"
    assert "_fresh_info" not in src.read_text(encoding="utf-8")


def test_short_confirmation_line_and_featured_card_carry_row_info():
    """Khanh 11/12: grid and featured card use «Xác nhận N ngày trước» (no «còn trống»); the featured card carries the row's
    specs with icons, status · area and the confirmation line."""
    import re
    import broker_page
    item = {"id": "tg:x", "area": "Sơn Trà", "price": 12500000, "soon": True, "ptype": "apartment", "beds": 2, "baths": 1,
            "m2": 70, "photos": ["/a.jpg"], "parsed": {}, "fresh": {"days": 3, "old": False}, "title": "Căn hộ 2PN"}
    row = broker_page._row(item, "vi", "x")
    assert '<span class="m-fr-long">Xác nhận còn trống 3 ngày trước</span><span class="m-fr-short">Xác nhận 3 ngày trước</span>' in row
    en = broker_page._row(item, "en", "x")
    assert '<span class="m-fr-short">Confirmed 3 days ago</span>' in en
    for days, short in ((0, "Xác nhận hôm nay"), (1, "Xác nhận hôm qua")):
        assert short in broker_page._row(dict(item, fresh={"days": days, "old": False}), "vi", "x")
    card = re.search(r'<span class="m-ft__a">.*?</a>', broker_page._featured_html("Căn nổi bật", [item], "vi", "x"), re.S).group(0)
    assert 'class="m-ft__l2"' in card and "70 m²" in card and "1WC" in card and card.count("m-ft__l") == 1
    full = broker_page._featured_html("Căn nổi bật", [item], "vi", "x")
    assert '<span class="m-ft__st m-ft__st--soon">Sắp trống</span>' in full and '<span class="m-ft__w">Sơn Trà</span>' in full
    assert "Xác nhận 3 ngày trước" in card
    css = open("webapp/static/m/m.css", encoding="utf-8").read()
    assert ".m-ft__a .m-fr-long{display:none}" in css and '[data-list="luoi"] body[data-slug] .m-fr-long{display:none}' in css


def test_grid_drops_open_word_when_confirmed():
    """Khanh 11/12: the row marks its status so the grid can drop «Còn trống ·» when the confirmation line is there."""
    import broker_page
    base = {"id": "tg:x", "area": "Sơn Trà", "price": 1, "ptype": "apartment", "beds": 1, "baths": 1, "m2": 30,
            "photos": [], "parsed": {}, "fresh": {"days": 3, "old": False}, "title": "x"}
    assert '<span class="v3-st3" data-st="open">Còn trống</span>' in broker_page._row(dict(base, soon=False), "vi", "x")
    assert '<span class="v3-st3" data-st="soon">Sắp trống</span>' in broker_page._row(dict(base, soon=True), "vi", "x")
    css = open("webapp/static/m/m.css", encoding="utf-8").read()
    assert '.v3-lr:has(.v3-lr__fr:not(.v3-lr__fr--old)) .v3-st3[data-st="open"] + .v3-sep{display:none}' in css
