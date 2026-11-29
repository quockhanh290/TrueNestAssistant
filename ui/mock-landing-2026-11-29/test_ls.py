"""Chup that man Quan ly can (/listings) tu CODE v3, du lieu mau DB tam."""
import pathlib
import pytest
from harness_v3 import world, open_page  # noqa: F401

OUT = pathlib.Path(__file__).resolve().parent / "xb-shots"


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_listings(world, scheme):
    page = open_page(world, scheme, "/listings", r"/api/never$", None, "data")
    try:
        OUT.mkdir(exist_ok=True)
        page.wait_for_timeout(1500)
        page.screenshot(path=str(OUT / f"quan-ly-can-{scheme}.png"))
    finally:
        page._ctx.close()
