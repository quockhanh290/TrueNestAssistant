"""Viec 5 (tgweb-run CL-01): nut "Noi tieu chi" o man khong co can hop (bot moi gioi) mo dung buoc nhap nhu cau
moi, khong mo man chung "Sua thong tin gi?". Y dinh thiet ke (GROUPE S7, e2e S7): buoc tiep la "sua nhu cau";
mini app mo /clients/<id>/edit (Sua nhu cau). Bot dung lai callback chung client:edit (tan du), nen nhan sai."""
import pytest

from ge_harness import OWNER, GCHarness, buttons, to_user


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = GCHarness(monkeypatch, tmp_path)
    harness.listing()
    harness.cid = harness.client(name="Khach Khong Hop", bedrooms=6, max_price=2_000_000)
    yield harness
    harness.close()


def test_relax_button_opens_the_need_step(h):
    screen = to_user(h.tap(OWNER, f"client:match:{h.cid}"))[-1]
    relax = next(b for b in buttons(screen) if b.text == "Nới tiêu chí")
    assert relax.callback_data.startswith(f"client:edit:{h.cid}")      # GROUPE S7 van giu
    nxt = to_user(h.tap(OWNER, relax.callback_data))[-1]
    assert nxt["text"].startswith("Nhu cầu hiện tại:"), nxt["text"]
    assert "Sửa thông tin gì?" not in nxt["text"]


def test_plain_edit_picker_unchanged(h):
    nxt = to_user(h.tap(OWNER, f"client:edit:{h.cid}"))[-1]
    assert nxt["text"] == "Sửa thông tin gì?"
