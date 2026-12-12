"""Khanh 04/12, 25% since 12/12: the fee is 25%, and the consent checkbox says so. The two code defaults must agree."""
import re
from pathlib import Path

from db import settings

ROOT = Path(__file__).resolve().parent.parent


def test_old_and_new_fee_defaults_are_equal_and_25_percent():
    src = (ROOT / "core" / "config.py").read_text(encoding="utf-8")
    m = re.search(r'PLATFORM_FEE_RATE\s*=\s*float\(os\.getenv\("PLATFORM_FEE_RATE",\s*"([0-9.]+)"\)\)', src)
    assert m, "core/config.py no longer declares PLATFORM_FEE_RATE the expected way"
    assert float(m.group(1)) == settings.REGISTRY["TRUENEST_FEE_RATE"].default == 0.25
