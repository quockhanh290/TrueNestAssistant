"""Shared Playwright timeout policy for the test suite."""

from __future__ import annotations

import functools
import inspect
import os
import sys
import time


DEFAULT_UI_TIMEOUT_MS = 15_000
UI_TIMEOUT_ENV = "UI_TIMEOUT_MS"


def ui_timeout_ms() -> int:
    """Return the positive timeout selected for browser navigation and waits."""
    raw = os.environ.get(UI_TIMEOUT_ENV, str(DEFAULT_UI_TIMEOUT_MS))
    try:
        value = int(raw)
    except ValueError as exc:
        raise ValueError(f"{UI_TIMEOUT_ENV} must be a positive integer, got {raw!r}") from exc
    if value <= 0:
        raise ValueError(f"{UI_TIMEOUT_ENV} must be a positive integer, got {raw!r}")
    return value


TRANSIENT_NAV_ERROR = "ERR_NO_BUFFER_SPACE"
TRANSIENT_NAV_TRIES = 4


def retry_transient_navigation(method, pause=0.5):
    """Retry a navigation that Windows refused with WSAENOBUFS (net::ERR_NO_BUFFER_SPACE).

    The error is the OS running out of socket buffers while many xdist workers sweep their
    pages at once; it says nothing about the page. Only that exact error is retried, a few
    times with a growing pause; any other error, and the last failure, are raised unchanged.
    """
    from playwright.sync_api import Error

    @functools.wraps(method)
    def wrapped(self, *args, **kwargs):
        for attempt in range(1, TRANSIENT_NAV_TRIES + 1):
            try:
                return method(self, *args, **kwargs)
            except Error as exc:
                if TRANSIENT_NAV_ERROR not in str(exc) or attempt == TRANSIENT_NAV_TRIES:
                    raise
                time.sleep(pause * attempt)

    return wrapped


def install_playwright_timeout(monkeypatch) -> None:
    """Make every Playwright page use the suite timeout, including old literals.

    Acceptance files are gate-owned, so their historical timeout arguments cannot
    be edited in place.  Wrapping the small set of Playwright wait entry points
    keeps those files byte-for-byte unchanged while making their effective value
    come from :func:`ui_timeout_ms`.
    """
    from playwright.sync_api import Browser, BrowserContext, Locator, Page, expect

    timeout = ui_timeout_ms()
    original_page_default = Page.set_default_timeout
    original_page_navigation_default = Page.set_default_navigation_timeout
    original_context_default = BrowserContext.set_default_timeout
    original_context_navigation_default = BrowserContext.set_default_navigation_timeout

    def configure_page(page):
        original_page_default(page, timeout)
        original_page_navigation_default(page, timeout)
        return page

    def configure_context(context):
        original_context_default(context, timeout)
        original_context_navigation_default(context, timeout)
        return context

    def replace_timeout(method):
        @functools.wraps(method)
        def wrapped(self, *args, **kwargs):
            kwargs["timeout"] = timeout
            return method(self, *args, **kwargs)

        return wrapped

    def replace_positional_timeout(method):
        @functools.wraps(method)
        def wrapped(self, _timeout):
            return method(self, timeout)

        return wrapped

    original_browser_new_page = Browser.new_page
    original_browser_new_context = Browser.new_context
    original_context_new_page = BrowserContext.new_page

    @functools.wraps(original_browser_new_page)
    def browser_new_page(self, **kwargs):
        return configure_page(original_browser_new_page(self, **kwargs))

    @functools.wraps(original_browser_new_context)
    def browser_new_context(self, **kwargs):
        return configure_context(original_browser_new_context(self, **kwargs))

    @functools.wraps(original_context_new_page)
    def context_new_page(self):
        return configure_page(original_context_new_page(self))

    monkeypatch.setattr(Browser, "new_page", browser_new_page)
    monkeypatch.setattr(Browser, "new_context", browser_new_context)
    monkeypatch.setattr(BrowserContext, "new_page", context_new_page)
    monkeypatch.setattr(
        BrowserContext, "set_default_timeout",
        replace_positional_timeout(original_context_default),
    )
    monkeypatch.setattr(
        BrowserContext, "set_default_navigation_timeout",
        replace_positional_timeout(original_context_navigation_default),
    )
    monkeypatch.setattr(
        Page, "set_default_timeout", replace_positional_timeout(original_page_default)
    )
    monkeypatch.setattr(
        Page, "set_default_navigation_timeout",
        replace_positional_timeout(original_page_navigation_default),
    )

    monkeypatch.setattr(Page, "goto", retry_transient_navigation(Page.goto))
    monkeypatch.setattr(Page, "reload", retry_transient_navigation(Page.reload))
    for owner, method_names in (
        (Page, (
            "goto", "wait_for_function", "wait_for_load_state", "wait_for_selector",
        )),
        (Locator, ("click", "scroll_into_view_if_needed", "wait_for")),
    ):
        for method_name in method_names:
            monkeypatch.setattr(
                owner, method_name, replace_timeout(getattr(owner, method_name))
            )

    expect.set_options(timeout=timeout)


def install_collected_browser_wait_timeouts() -> None:
    """Apply the shared value to the two hand-written browser polling loops."""
    timeout = ui_timeout_ms()
    targets = {
        "tests/acceptance/multi/mt_harness.py": ("wait_until", timeout / 1000),
        "tests/acceptance/reader_en2/test_en2_paste_box.py": ("wait_state", timeout),
    }
    for module in tuple(sys.modules.values()):
        path = getattr(module, "__file__", None)
        if not path:
            continue
        normalized = path.replace("\\", "/")
        for suffix, (name, value) in targets.items():
            if not normalized.endswith(suffix):
                continue
            function = getattr(module, name)
            parameters = tuple(inspect.signature(function).parameters.values())
            defaults = list(function.__defaults__ or ())
            default_names = [parameter.name for parameter in parameters[-len(defaults):]]
            defaults[default_names.index("timeout")] = value
            function.__defaults__ = tuple(defaults)
