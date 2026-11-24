"""UX luồng bot môi giới, mục 7 phần còn lại (spec docs/specs/ux-broker-flow-2026-11-24.md, A6).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or xfail these tests.

A4 paged the match list opened from the client card. The other places that show the same list (after saving a new
client -> "Bỏ qua, tìm luôn", after typing an extra requirement, "Để sau" on the stock-update prompt) still cut
5 homes down to 3 send buttons + an app button. They must page 3 at a time like A4.
"""
import pathlib
import sys

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent / "groupb"))

from gb_harness import OWNER, Harness, buttons, labels, to_user  # noqa: E402
from tgkit import keyboard_policy  # noqa: E402


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _five(h):
    for i in range(5):
        h.listing(price_vnd=9_000_000 + i * 300_000, area_m2=40.0 + i * 5)
    return h.client(name="Chị Lan")


def _last_list(out):
    pages = [e for e in to_user(out) if any((b.callback_data or "").startswith("client:send:") for b in buttons(e))]
    assert pages, [labels(e) for e in to_user(out)]
    return pages[-1]


def _sends(page):
    return [b.callback_data for b in buttons(page) if (b.callback_data or "").startswith("client:send:")]


def _more(page):
    return next((b for b in buttons(page) if "Thêm" in (b.text or "") and b.callback_data), None)


def _check_paged(h, page):
    text = page.get("text") or ""
    assert "1-3" in text, text
    assert "\n4. " not in text, "page 1 lists item 4"
    assert len(_sends(page)) == 3, labels(page)
    more = _more(page)
    assert more is not None, labels(page)
    rows = list(page["markup"].inline_keyboard)
    assert sum(len(r) for r in rows) <= keyboard_policy.MAX_BUTTONS
    assert all(len(r) <= keyboard_policy.MAX_PER_ROW for r in rows)
    page2 = _last_list(h.tap(OWNER, more.callback_data))
    assert "\n4. " in (page2.get("text") or "") and "\n5. " in (page2.get("text") or ""), page2.get("text")
    assert len(_sends(page2)) == 2 and not (set(_sends(page)) & set(_sends(page2))), (_sends(page), _sends(page2))


def test_a6_after_new_client_skip_pages(h):                                         # RED
    cid = _five(h)
    h.ctx(OWNER).user_data["client_extra_req"] = {"client_id": cid}
    _check_paged(h, _last_list(h.tap(OWNER, f"clients:extrareq:skip:{cid}")))


def test_a6_after_typed_extra_requirement_pages(h):                                 # RED
    cid = _five(h)
    h.ctx(OWNER).user_data["client_extra_req"] = {"client_id": cid}
    _check_paged(h, _last_list(h.text(OWNER, "gần chợ")))


def test_a6_enrich_later_pages(h):                                                  # RED
    cid = _five(h)
    h.ctx(OWNER).user_data["enrich_ctx"] = {"client_id": cid, "limit": 8}
    _check_paged(h, _last_list(h.tap(OWNER, "enrich:later")))
