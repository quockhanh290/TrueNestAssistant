"""SMALLFIX3 (02/12): the 8-day first-block cutoff is derived from DEBT_GRACE_DAYS."""
import inspect

from db import broker_terms, deals


def test_first_block_cutoff_is_grace_plus_one_and_unchanged():
    # ADMINSETTINGS (04/12): the grace is an admin setting (DEBT_GRACE_DAYS, default 7) read through debt_grace_days(path).
    assert deals.debt_grace_days() == 7
    assert deals.debt_grace_days() + 1 == 8  # the old hard-coded value
    src = inspect.getsource(broker_terms.first_block_due)
    assert "8 * 86400" not in src
    assert "debt_grace_days(path)" in src


def test_renter_menu_has_no_shadow_and_keeps_token_border():
    # UIFIX 05/12: /s/ pages cast no shadow; the floating language menu is separated by a token border + surface.
    import re
    from pathlib import Path
    css = (Path(__file__).resolve().parent.parent / "webapp/static/v2/renter.css").read_text(encoding="utf-8")
    assert "box-shadow:none!important" in css
    assert not re.search(r"\.rt-langmenu\{[^}]*box-shadow:(?!none)", css), "menu must not cast a shadow"
    m = re.search(r"\[data-renter\] \.rt-langmenu\{[^}]*\}", css)
    assert m and "border:1px solid var(--c-border)" in m.group(0) and "background:var(--c-surface)" in m.group(0)