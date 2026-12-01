"""BRIDGELOG 30/11: cau WhatsApp ghi mot dong `bridge gather` khi dong batch; script thong ke doc duoc dong do."""
import logging
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PHONE = "84905123456"
CONTENT = "Son Tra"


@pytest.fixture
def batch_mod():
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        import batch
        yield batch
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))


def _run(batch_mod, caplog, steps, tick_after):
    clock = {"t": 1000.0}
    b = batch_mod.Batcher(now=lambda: clock["t"])
    with caplog.at_level(logging.INFO, logger="wa_bridge2"):
        for dt, kind, body, mid in steps:
            clock["t"] += dt
            b.on_event(batch_mod.Event(sender=PHONE, kind=kind, body=body, photo_id=mid, msg_id=mid))
        clock["t"] += tick_after
        b.tick()
    return [r.getMessage() for r in caplog.records if r.getMessage().startswith("bridge gather")]


def test_bridge_gather_line_fields_and_no_content(batch_mod, caplog):
    lines = _run(batch_mod, caplog, [
        (0, "text", "Cho thue 2PN Son Tra 15tr/thang", "m1"),
        (2.5, "image", "", "p1"),
        (4.0, "image", "", "p2"),
    ], tick_after=9.0)  # photo + price + 9 s silence -> quick_close
    assert len(lines) == 1
    m = re.fullmatch(r"bridge gather channel=whatsapp chat=([0-9a-f]{6}) texts=1 photos=2 has_price=1 "
                     r"photo_after_text=1 reason=quick_close first_last_ms=6500 last_close_ms=9000 "
                     r"gaps_ms=2500,4000", lines[0])
    assert m, lines[0]
    assert PHONE not in lines[0] and CONTENT not in lines[0]


def test_bridge_gather_gaps_capped_and_reason_silence(batch_mod, caplog):
    steps = [(1, "image", "", f"p{i}") for i in range(30)]
    lines = _run(batch_mod, caplog, steps, tick_after=16.0)
    assert " reason=silence " in lines[0] and " photos=30 " in lines[0]
    assert len(lines[0].split("gaps_ms=")[1].split(",")) == 20


def test_stats_script_reads_lines():
    sys.path.insert(0, str(ROOT / "scripts" / "dev"))
    try:
        import bridge_gather_stats as s
    finally:
        sys.path.remove(str(ROOT / "scripts" / "dev"))
    txt = "\n".join([
        "Nov 30 x bridge gather channel=zalo chat=aaaaaa texts=1 photos=2 has_price=1 photo_after_text=1 reason=silence first_last_ms=20000 last_close_ms=15000 gaps_ms=2000,11000",
        "Nov 30 x bridge gather channel=whatsapp chat=bbbbbb texts=1 photos=0 has_price=0 photo_after_text=0 reason=silence first_last_ms=0 last_close_ms=15000 gaps_ms=-",
        "unrelated line",
    ])
    r = s.report(s.parse(txt.splitlines()))
    assert "batches=2" in r and "photo_after_text=50.0%" in r
    assert "cut_early_if_silence_8s=50.0% (1/2)" in r
    assert "cut_early_if_silence_12s=0.0% (0/2)" in r
