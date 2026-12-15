"""REDFIX 15/12 (KHOOFF 14/12, Khanh «Tắt»): RENTER_STOCK_ENABLED defaults to OFF, so /start k_<code> answers «home no longer
available». These tests are about the /kho flow, so they run with the switch on; the OFF default is pinned in
tests/test_khooff_14_12.py."""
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
