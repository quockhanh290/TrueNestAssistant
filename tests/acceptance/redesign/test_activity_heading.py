"""ACTHEAD (owner screenshot 08/11, relayed by the broker session): the listing detail shows a
bare "Hoạt động" heading when the listing has no activity (nothing sent, no views, no viewings)
and no share-page bookings.  The heading must show only when there is something under it:
the activity line, or bookings that arrive later from /api/share-bookings.

Written by the coordinator before the code.
"""
import json
import pathlib
import sys

import pytest


def _root():
    p = pathlib.Path(__file__).resolve()
    for parent in p.parents:
        if (parent / "webapp").is_dir() and (parent / "db").is_dir():
            return parent
    raise RuntimeError("repo root not found")


sys.path.insert(0, str(_root() / "tests" / "acceptance" / "multi"))
sys.path.insert(0, str(_root()))
from mt_harness import Harness, Mini, VIEW  # noqa: E402
import db  # noqa: E402


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


@pytest.fixture
def mini(h):
    pytest.importorskip("playwright.sync_api")
    made = []

    def make(b, **kw):
        m = Mini(h, b, **kw)
        made.append(m)
        return m
    yield make
    for m in made:
        m.close()


def _listing(uid):
    return db.create_listing(uid, status="submitted", photo_file_ids=["ph-act"], raw_text="Cho thue ACT",
                             parsed={"district": "Sơn Trà", "street": "Ngô Quyền", "bedrooms": 2.0,
                                     "price_vnd": 9_000_000.0, "building_name": "ACT",
                                     "primary_phone": "0911222333"},
                             missing_fields=[])


def _hook(lid, activity=None, bookings=None):
    def hook(route):
        url = route.request.url.split("?")[0]
        if url.endswith(f"/api/listing/{lid}") and activity is not None:
            resp = route.fetch()
            body = resp.json()
            target = body.get("listing", body) if isinstance(body.get("listing"), dict) else body
            target["activity"] = activity
            route.fulfill(response=resp, body=json.dumps(body), headers={**resp.headers, "content-type": "application/json"})
            return True
        if url.endswith("/api/share-bookings") and bookings is not None:
            route.fulfill(status=200, body=json.dumps({"items": bookings}), headers={"content-type": "application/json"})
            return True
        return False
    return hook


_HEADS = """() => {
  const v = document.querySelector('%s');
  const vis = e => { const r = e.getBoundingClientRect(), s = getComputedStyle(e);
                     return r.width > 2 && r.height > 2 && s.display !== 'none' && s.visibility !== 'hidden'; };
  return Array.from(v.querySelectorAll('.tn-sec')).filter(vis).map(s => s.textContent.replace(/\\s+/g, ' ').trim());
}""" % VIEW


def _open(m, lid):
    m.open(f"/listings/{lid}")
    m.wait(".tn-page", "detail page")
    m.page.wait_for_timeout(900)          # let /api/share-bookings settle
    return m.page.evaluate(_HEADS)


def _has_activity(heads):
    return any(t.startswith("Hoạt động") for t in heads)


ZERO = {"sent_count": 0, "page_views": 0, "viewing_count": 0}


def test_no_activity_no_bookings_hides_the_heading(h, mini):
    me = h.broker(9951)
    lid = _listing(me)
    heads = _open(mini(me, route_hook=_hook(lid, activity=ZERO, bookings=[])), lid)
    assert not _has_activity(heads), f"bare 'Hoạt động' heading with nothing under it: {heads}"


def test_activity_line_shows_the_heading(h, mini):
    me = h.broker(9952)
    lid = _listing(me)
    m = mini(me, route_hook=_hook(lid, activity={"sent_count": 2, "page_views": 5, "viewing_count": 0}, bookings=[]))
    heads = _open(m, lid)
    assert _has_activity(heads), f"activity line present but heading missing: {heads}"
    assert m.page.locator(VIEW + " .tn-activity").first.is_visible()


def test_bookings_alone_bring_the_heading_back(h, mini):
    me = h.broker(9953)
    lid = _listing(me)
    bk = [{"listing_id": lid, "name": "Lan", "phone": "0905000111", "preferred_date": "10/11", "created_at": "2026-11-08T08:00:00"}]
    m = mini(me, route_hook=_hook(lid, activity=ZERO, bookings=bk))
    heads = _open(m, lid)
    assert _has_activity(heads), f"bookings loaded but 'Hoạt động' heading still hidden: {heads}"
    assert any("Khách đặt xem qua link" in t for t in heads), heads


def test_heading_sits_right_above_its_content(h, mini):
    """The heading must not end up above the map card or another block when it shows."""
    me = h.broker(9954)
    lid = _listing(me)
    m = mini(me, route_hook=_hook(lid, activity={"sent_count": 1, "page_views": 0, "viewing_count": 0}, bookings=[]))
    _open(m, lid)
    nxt = m.page.evaluate("""() => {
      const v = document.querySelector('%s');
      const s = Array.from(v.querySelectorAll('.tn-sec')).find(e => e.textContent.trim().startsWith('Hoạt động'));
      if (!s) return null;
      let n = s.nextElementSibling;
      while (n && (n.hidden || getComputedStyle(n).display === 'none')) n = n.nextElementSibling;
      return n ? n.className : null;
    }""" % VIEW)
    assert nxt and "tn-activity" in nxt, f"next visible block after 'Hoạt động' is {nxt!r}"
