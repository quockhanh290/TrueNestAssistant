"""BRIDGEGRACE (Khanh 11/12): the grace date of the Zalo/WhatsApp bridge never rolls forward.

db/bridge_tier.tier_status shows «now + BRIDGE_GRACE_DAYS» only while the Premium rules are on but have not
migrated yet (no activated_at row): a preview. The first bridge_refusal / due_notices / block_notice writes
activated_at once, and from then on the date is activated_at + N whatever the clock says.
With the default settings (TIER_PREMIUM_BRIDGE off) no date is shown at all.
"""
import pathlib
import sys
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "acceptance" / "bridgetier"))
from test_bridgetier import ADMIN, DAY, Z, World  # noqa: E402


def _world(monkeypatch, tmp_path):
    return World(monkeypatch, str(tmp_path / "bridgegrace.db"))


def test_default_settings_show_no_grace_date_and_do_not_activate(monkeypatch, tmp_path):
    world = _world(monkeypatch, tmp_path)
    from db import bridge_tier
    for now in (time.time(), time.time() + 40 * DAY):
        assert bridge_tier.tier_status(Z, now=now) == {"locked": False, "grace_until": None, "text": None}
    assert not world.has_table("bridge_tier_meta") or not world.rows(
        "SELECT 1 FROM bridge_tier_meta WHERE key='activated_at'")


def test_grace_date_is_fixed_from_activation_not_from_today(monkeypatch, tmp_path):
    world = _world(monkeypatch, tmp_path)
    from db import bridge_tier, settings
    settings.set("TIER_PREMIUM_BRIDGE", True, ADMIN, path=world.path)
    t0 = time.time()
    preview = bridge_tier.tier_status(Z, now=t0)
    assert preview["locked"] is False and abs(preview["grace_until"] - (t0 + 30 * DAY)) < 1, preview
    activated = t0 + 100
    assert bridge_tier.bridge_refusal(Z, now=activated) is None, "Z was linked when the rules started"
    for later in (t0 + DAY, t0 + 5 * DAY, t0 + 29 * DAY):
        st = bridge_tier.tier_status(Z, now=later)
        assert st["locked"] is False and abs(st["grace_until"] - (activated + 30 * DAY)) < 1, (later - t0, st)
    assert bridge_tier.tier_status(Z, now=activated + 30 * DAY + 1)["locked"] is True
    assert bridge_tier.bridge_refusal(Z, now=activated + 30 * DAY + 1) is not None
