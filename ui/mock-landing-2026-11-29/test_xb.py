"""Chup that man Dang tim lien moi gioi + can qua cu tu an tu CODE v3, du lieu mau tu DB tam. Chay: python -m pytest ui/mock-landing-2026-11-29/test_xb.py -q -p no:cacheprovider"""
import pathlib
import pytest
from harness_v3 import world, open_page, SCREENS  # noqa: F401

OUT = pathlib.Path(__file__).resolve().parent / "xb-shots"
PATH = SCREENS[2][2]


def xb_empty(d):
    d.update(items=[], total=0, empty_state="no_match", empty_title="Chưa có căn khớp", stale_count=0, xbroker={"open_request_id": None})
    return d


def stale(d):
    d.update(stale_count=3, hidden_stale_count=3, xbroker={"open_request_id": None})
    return d


@pytest.mark.parametrize("scheme", ["light", "dark"])
@pytest.mark.parametrize("name,fn", [("dang-tim", xb_empty), ("het-han", stale)])
def test_shoot(world, name, fn, scheme):
    page = open_page(world, scheme, PATH, r"/api/send/listings", fn, "data")
    try:
        OUT.mkdir(exist_ok=True)
        page.screenshot(path=str(OUT / f"{name}-{scheme}.png"))
    finally:
        page._ctx.close()
