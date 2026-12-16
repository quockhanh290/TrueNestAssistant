"""GROUPNOPHOTO 16/12 price edit 12tr -> 11tr.  Pins today's behaviour (waiting for Khanh's decision), see test_groupnophoto_16_12.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_groupnophoto_16_12 import (NoPhotoBase, BLD, BLD_1WORD, BLD_PRICE, NOBLD, NOBLD_PRICE)  # noqa: E402


class GroupNoPhotoPriceTest(NoPhotoBase):
    async def test_b_price_edit(self):
        self.pin_no_question(await self.case(BLD, BLD_PRICE))
