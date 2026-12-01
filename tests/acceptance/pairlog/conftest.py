"""PAIRLOG: the harness fixture admin_id (config.ADMIN_TELEGRAM_ID -> ADMIN) is autouse but the test modules never import it, so
pytest does not register it; and even when registered it would run BEFORE the cb3 world, which then sets the admin to 990001.
This conftest registers it and makes it run after the world is built (acceptance tests stay untouched)."""
import pytest

import pairlog_harness as h


@pytest.fixture(autouse=True)
def admin_id(request, monkeypatch):
    for name in ("app", "rw"):
        if name in request.fixturenames:
            request.getfixturevalue(name)
            break
    monkeypatch.setattr(h.prod("core.config"), "ADMIN_TELEGRAM_ID", h.ADMIN)
    return h.ADMIN
