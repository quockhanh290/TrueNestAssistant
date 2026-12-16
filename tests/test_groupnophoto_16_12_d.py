"""GROUPNOPHOTO 16/12 no building, no street (ward + price + bedrooms only).  Pins today's behaviour (waiting for Khanh's decision), see test_groupnophoto_16_12.py."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from test_groupnophoto_16_12 import (NoPhotoBase, BLD, BLD_1WORD, BLD_PRICE, NOBLD, NOBLD_PRICE)  # noqa: E402


class GroupNoPhotoNoBuildingTest(NoPhotoBase):
    async def test_d_no_building_no_street(self):
        self.pin_no_question(await self.case(NOBLD, NOBLD_PRICE))
