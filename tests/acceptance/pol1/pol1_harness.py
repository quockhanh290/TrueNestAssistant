"""POL1 harness: reuses the RENTERUI3/4/5 worlds (temporary DB, fake bot, real server, Phone at 390x844)."""
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
for sub in ("renterui5", "renterui4", "renterui3", "renterui2", "c2", "viewdone", "s5s12", "s9", "cb3", "contactlog",
            "clientbot", "compare"):
    p = str(_HERE.parent / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

# rui4 first (its names win for booked/schedule), then rui3 and rui5 extras under explicit names.
from rui4_harness import *  # noqa: E402,F401,F403
from rui4_harness import (BOOKED_STATE, app, phone, rw, rect, one_booking_two_waiting, two_bookings, open_booked,  # noqa: E402,F401
                          stage, confirm, vn_ts, L, T, M, NAMES, PHONES, RENTER_TG, prod, rt)
import rui3_harness as r3  # noqa: E402,F401
import rui5_harness as r5  # noqa: E402,F401
