"""ZALOKICK 09/12: cau Zalo bi da (3003) hoac noi-roi-rot lien tuc phai bao ops trong <= 3 phut.

Chuoi su co that (staging 09/12): disconnected 3003, roi cu 5 giay mot lan connected -> 1006, 40 phut.
Node chay dong ho gia (zalo_bridge/zalokick_timeline.js) cho ra dong thoi gian status.json; o day phat lai
dong do vao bo quet ops theo nhip hen gio that cua deploy (truenest-ops-act@.timer = 2 phut).
"""
import json
from contextlib import closing
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from db.core import connect

from test_bridgemon_ops import alerts, b, status  # noqa: F401  (fixture b)

ROOT = Path(__file__).resolve().parents[3]
TIMER = ROOT / "deploy" / "vps" / "truenest-ops-act@.timer"


def _node():
    node = shutil.which("node")
    if not node:
        pytest.skip("node khong co")
    return node


def _timeline(scenario, base):
    # subprocess.run is replaced by the fixture b (fake systemctl), so Popen is used here
    p = subprocess.Popen([_node(), str(ROOT / "zalo_bridge" / "zalokick_timeline.js"), scenario, str(int(base))],
                         cwd=str(ROOT), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    out, err = p.communicate(timeout=60)
    assert p.returncode == 0, err
    return json.loads(out)


def _timer_seconds():
    m = re.search(r"OnUnitActiveSec=(\d+)min", TIMER.read_text(encoding="utf-8"))
    assert m, "timer ops-act thieu OnUnitActiveSec"
    return int(m.group(1)) * 60


def _replay(b, tl, scan_every, duration=2400, first_scan_offset=0):
    """Phat lai status.json theo dong thoi gian; quet ops moi scan_every giay. Tra ve (so tin, giay tin dau)."""
    base = tl["base"]
    events = tl["timeline"]
    first = None
    for sec in range(first_scan_offset, duration + 1, scan_every):
        cur = [e for e in events if e["t"] <= sec]
        if cur:
            st = cur[-1]["status"]
            b.at(base + sec)
            status(b, st["state"], st["since"], updated=base + sec, code=st["code"], tag=st["tag"])
            b.scan()
            if first is None and b.sink.delivered:
                first = sec
    return len(b.sink.delivered), first


@pytest.mark.parametrize("scenario", ["incident", "flap"])
def test_kicked_or_flapping_bridge_alerts_ops_within_three_minutes_once(b, scenario):
    base = b.t
    tl = _timeline(scenario, base)
    # 1. trang thai mat phien duoc dat <= 30 giay, 2. vong thu lai dung
    assert tl["deadAt"] is not None and tl["deadAt"] <= 30, tl["deadAt"]
    assert tl["startsAtDead"] == tl["starts"], "listener.start van bi goi sau khi da bo cuoc"
    assert tl["stops"] == 1 and tl["pendingTimers"] == 0
    # 3. tin ops <= 3 phut: nhip quet that la timer; bao toi da = nhip quet + 15 giay (tre trang thai) < 180
    every = _timer_seconds()
    assert every + 30 <= 180, f"nhip quet {every}s qua thua de bao trong 3 phut"
    worst = 0
    for offset in range(0, every, 23):                       # moi pha co the cua nhip quet so voi su co
        b.at(base)
        sent, first = _replay(b, tl, every, first_scan_offset=offset)
        assert sent == 1, f"offset {offset}: {sent} tin trong 40 phut"
        worst = max(worst, first)
        b.sink.delivered.clear()
        with closing(connect(b.path)) as conn:
            conn.execute("DELETE FROM ops_alerts")
            conn.commit()
    assert worst <= 180, f"tin dau tien tre nhat {worst}s"
    b.at(base)
    sent, first = _replay(b, tl, every)
    assert sent == 1 and len(alerts(b, "bridge_session")) == 1
    text = b.sink.delivered[0][0]
    if scenario == "flap":
        assert "Cầu Zalo mất phiên đăng nhập (nối rồi rớt liên tục) ở staging." in text, text
        assert "flapping" not in text
    else:
        assert "bị ngắt" in text, text


def test_one_real_outage_then_stable_connection_is_not_reported_as_lost_session(b):
    base = b.t
    tl = _timeline("blip", base)
    assert tl["deadAt"] is None and tl["stops"] == 0
    sent, _ = _replay(b, tl, _timer_seconds())
    assert sent == 0 and alerts(b, "bridge_session") == []
    # 1006 mot lan khong lam bridge_conn keu (don xong trong < 120 giay)
    assert alerts(b, "bridge_conn") == []
