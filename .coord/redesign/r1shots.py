import sys, pathlib, tempfile
ROOT = pathlib.Path("D:/TrueNest/TrueNestRD")
sys.path[:0] = [str(ROOT), str(ROOT / "tests/acceptance/multi"), str(ROOT / "webapp")]
import os; os.chdir(ROOT)
from _pytest.monkeypatch import MonkeyPatch
from mt_harness import Harness, Mini
OUT = pathlib.Path(sys.argv[1])
mp = MonkeyPatch(); tmp = pathlib.Path(tempfile.mkdtemp())
h = Harness(mp, tmp)
me = h.broker(9555)
lids = [h.listing(me, "S%d" % i, photos=(i % 3 != 0)) for i in range(8)]
c = h.client(me, name="Lan"); h.client(me, name="Minh"); h.client(me, name="Hoa")
h.move_clock(5 * 86400)
m = Mini(h, me)
try:
    for name, path in [("home", "/v2/"), ("list", "/v2/listings"), ("matches", f"/v2/clients/{c}/matches"), ("detail", f"/v2/listings/{lids[1]}")]:
        m.page.goto(m.base + path + f"?demo=1&broker_id={me}", wait_until="domcontentloaded")
        m.page.wait_for_timeout(1500)
        m.page.screenshot(path=str(OUT / f"{name}.png"))
        m.page.screenshot(path=str(OUT / f"{name}-full.png"), full_page=True)
    m.page.goto(m.base + f"/v2/clients/{c}/matches?demo=1&broker_id={me}", wait_until="domcontentloaded")
    m.page.wait_for_timeout(1500)
    sels = m.page.locator(".tn-sel")
    for i in range(min(2, sels.count())): sels.nth(i).click()
    m.page.wait_for_timeout(500)
    m.page.screenshot(path=str(OUT / "matches-selected.png"))
finally:
    m.close(); mp.undo()
print("ok")
