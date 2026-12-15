"""KHOOFF 14/12 (Khanh «Tắt»): RENTER_STOCK_ENABLED defaults to OFF; the /kho tests here run with the switch on."""
import dataclasses

import pytest


@pytest.fixture(autouse=True)
def _stock_switch_on(request, monkeypatch):
    if "kho" not in request.node.name:
        return
    from db import settings
    monkeypatch.setitem(settings.REGISTRY, "RENTER_STOCK_ENABLED",
                        dataclasses.replace(settings.REGISTRY["RENTER_STOCK_ENABLED"], default=True))
    settings._cache.clear()
