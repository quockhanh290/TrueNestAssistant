"""FEECAP25 12/12 (Khanh duyệt): the rent fee never passes max_share (25%) of one month of rent, whatever the rate."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402

from db.deal_source import rent_fee_vnd  # noqa: E402

MIL = 1_000_000


@pytest.mark.parametrize("rate, rent, lease, want", [
    (0.30, 20 * MIL, 12, 5 * MIL),          # the hole: 30% x 20 tr used to give 6 tr
    (0.30, 20 * MIL, 3, 2_500_000),         # short lease: half of the capped fee
    (0.50, 7_300_000, 12, 1_800_000),       # 25% = 1.825 tr, rounding up to 1.9 tr would pass it: rounded down
    (0.25, 20 * MIL, 12, 5 * MIL),          # at the cap: unchanged
    (0.20, 20 * MIL, 12, 4 * MIL),          # below the cap: unchanged
    (0.30, 200 * MIL, 12, 30 * MIL),        # the 30 tr cap still wins
])
def test_rate_above_max_share_is_held_at_max_share(rate, rent, lease, want):
    fee = rent_fee_vnd(rent, lease, rate, MIL, 30 * MIL, max_share=0.25)
    assert fee == want
    assert fee <= 0.25 * rent


def test_default_fee_rate_is_25_percent(monkeypatch):
    """FEEDEFAULT25 12/12 (Khanh duyet): default referral fee is 25% in both settings and config."""
    import importlib

    from core import config
    from db import settings

    assert settings.REGISTRY["TRUENEST_FEE_RATE"].default == 0.25
    monkeypatch.delenv("PLATFORM_FEE_RATE", raising=False)
    try:
        importlib.reload(config)
        assert config.PLATFORM_FEE_RATE == 0.25
    finally:
        monkeypatch.undo()
        importlib.reload(config)
