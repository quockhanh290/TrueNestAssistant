"""GAPLOG 28/11: cầu WhatsApp ghi một dòng INFO mỗi sự kiện ảnh/chữ vào bộ gom, và dòng đóng batch."""
import logging
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
PHONE = "84905123456"


@pytest.fixture
def batch_mod():
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        import batch
        yield batch
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))


def _msgs(caplog):
    return [r.getMessage() for r in caplog.records if r.name == "wa_bridge2"]


def test_gather_event_lines_have_gap_photos_price(batch_mod, caplog):
    clock = {"t": 1000.0}
    b = batch_mod.Batcher(now=lambda: clock["t"])
    with caplog.at_level(logging.INFO, logger="wa_bridge2"):
        b.on_event(batch_mod.Event(sender=PHONE, kind="image", photo_id="p1", msg_id="m1"))
        clock["t"] += 2.5
        b.on_event(batch_mod.Event(sender=PHONE, kind="text",
                                   body="Cho thuê 2PN Sơn Trà 15tr/tháng", msg_id="m2"))
    g = [m for m in _msgs(caplog) if m.startswith("gather event")]
    assert g == [
        "gather event batch=1 kind=photo t_ms=1000000 gap_ms=0 photos_so_far=1 has_price=0",
        "gather event batch=1 kind=text t_ms=1002500 gap_ms=2500 photos_so_far=1 has_price=1",
    ]
    assert PHONE not in " ".join(g) and "Sơn Trà" not in " ".join(g)


def test_gather_end_line_has_reason_and_photos(batch_mod, caplog):
    clock = {"t": 50.0}
    b = batch_mod.Batcher(now=lambda: clock["t"])
    b.on_event(batch_mod.Event(sender=PHONE, kind="image", photo_id="p1", msg_id="m1"))
    b.on_event(batch_mod.Event(sender=PHONE, kind="image", photo_id="p2", msg_id="m2"))
    clock["t"] += 100
    with caplog.at_level(logging.INFO, logger="wa_bridge2"):
        acts = b.tick()
    assert acts and "gather end batch=1 reason=silence photos=2" in _msgs(caplog)


def test_duplicate_event_not_logged_and_batching_unchanged(batch_mod, caplog):
    b = batch_mod.Batcher(now=lambda: 5.0)
    with caplog.at_level(logging.INFO, logger="wa_bridge2"):
        b.on_event(batch_mod.Event(sender=PHONE, kind="image", photo_id="p1", msg_id="m1"))
        acts = b.on_event(batch_mod.Event(sender=PHONE, kind="image", photo_id="p1", msg_id="m1"))
    assert acts[0][0] == "duplicate"
    assert len([m for m in _msgs(caplog) if m.startswith("gather event")]) == 1
