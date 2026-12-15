"""KHOOFF 14/12 (Khanh «Tắt»): RENTER_STOCK_ENABLED now defaults to OFF. These tests are about the stock itself, so they
run with the switch on; the OFF default is pinned in tests/test_khooff_14_12.py."""
import dataclasses

import pytest


@pytest.fixture(autouse=True)
def _stock_switch_on(request, monkeypatch):
    if request.node.name == "test_defaults_of_the_new_numbers":
        return
    from db import settings
    monkeypatch.setitem(settings.REGISTRY, "RENTER_STOCK_ENABLED",
                        dataclasses.replace(settings.REGISTRY["RENTER_STOCK_ENABLED"], default=True))
    settings._cache.clear()
