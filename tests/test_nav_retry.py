"""The navigation retry of tests/ui_timeout.py (PWUI): only net::ERR_NO_BUFFER_SPACE is retried."""
import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import Error  # noqa: E402

import ui_timeout  # noqa: E402


class FakePage:
    def __init__(self, failures, message="Page.goto: net::ERR_NO_BUFFER_SPACE at http://127.0.0.1/x"):
        self.failures, self.message, self.calls = failures, message, 0

    def goto(self, url):
        self.calls += 1
        if self.calls <= self.failures:
            raise Error(self.message)
        return "ok"


def wrapped():
    return ui_timeout.retry_transient_navigation(FakePage.goto, pause=0)


def test_buffer_space_error_is_retried_until_it_passes():
    page = FakePage(failures=2)
    assert wrapped()(page, "u") == "ok" and page.calls == 3


def test_buffer_space_error_that_never_clears_is_raised_after_the_last_try():
    page = FakePage(failures=99)
    with pytest.raises(Error, match="ERR_NO_BUFFER_SPACE"):
        wrapped()(page, "u")
    assert page.calls == ui_timeout.TRANSIENT_NAV_TRIES


def test_any_other_navigation_error_is_raised_at_once():
    page = FakePage(failures=99, message="Page.goto: net::ERR_CONNECTION_REFUSED at http://x")
    with pytest.raises(Error, match="ERR_CONNECTION_REFUSED"):
        wrapped()(page, "u")
    assert page.calls == 1
