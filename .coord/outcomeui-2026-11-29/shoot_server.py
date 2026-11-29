import json
import os
import pathlib
import sys
import time

_ACC = pathlib.Path(__file__).resolve().parent / "acceptance"
for _d in (_ACC / "deal30", _ACC / "groupb"):
    sys.path.insert(0, str(_d))
from deal30_harness import OWNER, at, h, truenest_renter  # noqa: E402,F401

OUT = pathlib.Path(os.environ["SHOOT_DIR"])


def test_serve(h):
    lids = [h.listing(building_name=n, district=d, price_vnd=p) for n, d, p in
            (("The Monarchy 1PN", "Sơn Trà", 11_000_000), ("2PN Phạm Văn Đồng", "Sơn Trà", 12_500_000), ("2PN An Thượng 4", "Ngũ Hành Sơn", 12_000_000))]
    info = {}
    for i, scheme in enumerate(("light", "dark")):
        for j, key in enumerate(("fresh", "saved", "noshow", "nosave")):
            names = {"fresh": "Nguyễn Thị Lan", "saved": "Nguyễn Thị Lan", "noshow": "Nguyễn Thị Lan", "nosave": "Lê Hoàng Anh"}
            info[key + "_" + scheme] = truenest_renter(h, lids, viewing_at=at(15, 0), tg=88002010 + i * 10 + j, name=names[key])["viewing_id"]
    done = truenest_renter(h, lids, viewing_at=at(10, 0), tg=88002004, name="Phạm Thu Hà")
    for lid, code in zip(lids, ("closed", "considering", "dropped")):
        h.web("POST", f"/api/viewing/{done['viewing_id']}/outcome", {"listing_id": lid, "outcome": code})
    h.clock.set(at(18, 0, plus_days=1))
    port = h._port()
    OUT.mkdir(parents=True, exist_ok=True)
    info["done"] = done["viewing_id"]; info["port"] = port; info["owner"] = OWNER
    (OUT / "info.json").write_text(json.dumps(info), encoding="utf-8")
    for _ in range(3600):
        if (OUT / "stop").exists():
            break
        time.sleep(1)
