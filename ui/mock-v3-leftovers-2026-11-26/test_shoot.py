"""Chụp 390x844 (sáng) các màn V3LEFT từ code thật, dữ liệu bịa của V3REST. Mỗi màn một PNG.
Chạy: $env:SHOT_TAG='truoc'; python -m pytest ui/mock-v3-leftovers-2026-11-26/test_shoot.py -q -p no:cacheprovider
"""
import importlib.util
import os
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")
HERE = Path(__file__).resolve().parent
_SPEC = importlib.util.spec_from_file_location(
    "v3rest_world_shoot", HERE.parents[1] / "tests" / "acceptance" / "v3rest" / "test_v3rest_fix.py")
R = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(R)
world = R.world

SHOTS = [
    ("03-can-hop-voi-khach", "/clients/{c1}/matches", ".v3-ml[data-id]"),
    ("04-khach-hop-voi-can", "/listings/{l1}/clients", 'a.v3-cl[data-go^="/clients/"]'),
    ("05-chon-khach-de-gui", "/send/clients?ids={l1},{l2}", "[data-client]"),
]


@pytest.mark.parametrize("name,path,ready", SHOTS)
def test_shoot(world, name, path, ready):
    tag = os.environ.get("SHOT_TAG", "sau")
    out = HERE / "png"
    out.mkdir(exist_ok=True)
    page, ctx = R.open_page(world, path, ready)
    try:
        page.screenshot(path=str(out / ("%s-%s-sang.png" % (name, tag))))
    finally:
        ctx.close()


def test_shoot_matches_dark(world):
    """L1 cần ảnh tối để Khanh duyệt (mục 03)."""
    tag = os.environ.get("SHOT_TAG", "sau")
    out = HERE / "png"
    out.mkdir(exist_ok=True)
    page, ctx = R.open_page(world, "/clients/{c1}/matches", ".v3-ml[data-id]", scheme="dark")
    try:
        page.screenshot(path=str(out / ("03-can-hop-voi-khach-%s-toi.png" % tag)))
    finally:
        ctx.close()
