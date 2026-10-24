"""SENDLINK-CLEAN regression for the real bot reopen path."""
import pytest
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "acceptance" / "send_share_link"))
from sl_harness import Harness


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def test_no_photo_reopens_picker_without_recording(h):
    import db

    broker = 99001
    h.broker(broker)
    client = h.client(broker)
    ids = h.listings(broker, 2, tag="CLEAN")
    h.compose(broker, client, ids, "vi")
    db.update_listing(ids[1], photo_file_ids=[])
    since = h.tap(broker, "send2client:sent")
    assert h.sent_ids(client) == []
    shown = "\n".join(h.texts(broker, since))
    assert "1/4" in shown


def test_no_photo_is_in_the_reopen_group(h):
    import db

    broker = 99002
    h.broker(broker)
    client = h.client(broker)
    ids = h.listings(broker, 2, tag="CLEAN2")
    h.compose(broker, client, ids, "vi")
    db.update_listing(ids[1], photo_file_ids=[])
    since = h.tap(broker, "send2client:sent")
    assert h.sent_ids(client) == []
    shown = "\n".join(h.texts(broker, since))
    assert "1/4" in shown
