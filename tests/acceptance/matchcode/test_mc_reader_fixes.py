"""MATCHCODE extra reader fixes (owner 09/11): two bugs found while writing the round.

Written by the coder before the fix (red first)."""
import pytest

from db import client_rules


@pytest.mark.parametrize("text", [
    "Chị Lan cần thuê 2PN Sơn Trà under 15m",
    "Need 2 bedroom in Son Tra, under 15m",
], ids=["vi_mixed", "en"])
def test_under_15m_reads_as_max_budget_15_million(text):
    req = client_rules.read_client_requirements(text)
    assert req.get("max_price") == 15_000_000
    assert not req.get("min_price")


@pytest.mark.parametrize("text", [
    "Chị Lan cần thuê 2PN Sơn Trà dưới 15tr, dọn vào 2026-12-01",
    "Chị Lan cần thuê 2PN Sơn Trà dưới 15tr, dọn vào ngày 2026-12-01",
], ids=["plain", "with_ngay"])
def test_iso_move_in_date_is_read(text):
    req = client_rules.read_client_requirements(text)
    assert req.get("move_in_date") == "2026-12-01"
