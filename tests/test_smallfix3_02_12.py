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


def test_renter_menu_shadow_survives_flat_reset_and_uses_token():
    import re
    from pathlib import Path
    css = (Path(__file__).resolve().parent.parent / "webapp/static/v2/renter.css").read_text(encoding="utf-8")
    assert "box-shadow:none!important" in css  # the flat reset stays for everything else
    m = re.search(r"\[data-renter\] \.rt-langmenu\{box-shadow:var\(--b-shadow\)!important\}", css)
    assert m, "menu shadow override missing"
    assert css.index("box-shadow:none!important") < m.start()  # later + higher specificity wins
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", m.group(0))
