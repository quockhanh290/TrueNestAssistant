"""KHO small fix (coordinator OK 23/11): with no renter bot set, the reason the "Xin xem" button is locked sits next to
that button (inside the bottom bar), not at the end of the privacy note; env.example names RENTER_BOT_USERNAME as needed
by /kho. Spec .coord/kho-r2/nobot.md.
ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.
"""
import os

from test_kho_v3 import _card_id, page, web  # noqa: F401
from kho_public_harness import db  # noqa: F401
import kho_public

NOBOT_VI = "Chưa có bot khách để mở"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))


def _detail(page, monkeypatch, bot):
    if bot:
        monkeypatch.setenv("RENTER_BOT_USERNAME", bot)
    else:
        monkeypatch.delenv("RENTER_BOT_USERNAME", raising=False)
    kho_public.reset()
    page.goto(page.base + "/kho/" + _card_id(page))
    page.wait_for_selector(".bar")


def test_without_a_bot_the_reason_sits_next_to_the_locked_button(page, monkeypatch):
    _detail(page, monkeypatch, None)
    assert page.locator(".bar button[disabled]").count() == 1
    assert NOBOT_VI in page.inner_text(".bar")
    assert NOBOT_VI not in page.inner_text(".priv"), "the reason moved out of the privacy note"
    assert page.inner_text("body").count(NOBOT_VI) == 1


def test_with_a_bot_there_is_no_reason_line(page, monkeypatch):
    _detail(page, monkeypatch, "truenest_sale_stagingbot")
    assert page.locator(".bar a.btn").count() == 1
    assert NOBOT_VI not in page.inner_text("body")


def test_env_example_names_the_renter_bot_username_for_kho():
    lines = open(os.path.join(ROOT, "deploy", "vps", "env.example"), encoding="utf-8").read().splitlines()
    at = [i for i, line in enumerate(lines) if line.strip() == "RENTER_BOT_USERNAME="]
    assert len(at) == 1, "an uncommented RENTER_BOT_USERNAME= line"
    assert at[0] > 0 and lines[at[0] - 1].startswith("#") and "/kho" in lines[at[0] - 1], "a note just above: needed by /kho"
