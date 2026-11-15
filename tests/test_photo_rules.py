"""Server-side listing-photo policy and upload image preparation."""
from io import BytesIO

from PIL import Image

from media import photo_rules
from media import photos
from db.listings import LISTING_STATUSES
from db.matching import is_sendable


def _image_bytes(size=(100, 50), orientation=None):
    image = Image.new("RGB", size, "red")
    out = BytesIO()
    if orientation:
        exif = Image.Exif()
        exif[274] = orientation
        image.save(out, "JPEG", exif=exif, quality=100)
    else:
        image.save(out, "JPEG", quality=100)
    return out.getvalue()


def test_photo_count_and_save_boundaries():
    assert photo_rules.photo_count({"photo_file_ids": []}) == 0
    assert photo_rules.photo_count({"photo_file_ids": ["a"], "photo_urls": ["url"]}) == 1
    assert photo_rules.can_save([]) == (False, "no_photo")
    assert photo_rules.can_save(["a"]) == (True, None)
    assert photo_rules.can_save([str(i) for i in range(20)]) == (True, None)
    assert photo_rules.can_save([str(i) for i in range(21)]) == (False, "too_many")
    assert set(photo_rules.REASON_MESSAGES) == {"no_photo", "too_many"}


def test_can_add_at_all_boundaries():
    assert photo_rules.can_add(0, 1) == (1, None)
    assert photo_rules.can_add(19, 1) == (1, None)
    assert photo_rules.can_add(20, 1) == (0, "too_many")
    assert photo_rules.can_add(19, 2) == (1, "too_many")


def test_deleting_last_photo_keeps_status_but_hides_from_sending():
    status, hidden = photo_rules.after_delete("submitted", 0)
    assert (status, hidden) == ("submitted", True)
    assert not photo_rules.sendable(status, 0)
    assert photo_rules.photo_badge(status, 0) == "Nháp · thiếu ảnh"
    assert photo_rules.after_delete("rented", 0) == ("rented", True)
    assert photo_rules.after_delete("deleted", 0) == ("deleted", True)
    assert photo_rules.after_delete("submitted", 1) == ("submitted", False)
    assert photo_rules.sendable("submitted", 1)
    assert photo_rules.photo_badge("submitted", 1) is None
    assert photo_rules.photo_badge("rented", 0) is None


def test_sendable_matches_existing_matching_policy_for_every_status():
    for status in LISTING_STATUSES:
        assert photo_rules.sendable(status, 0) is False
        assert photo_rules.sendable(status, 2) is is_sendable({"status": status})
        assert photo_rules.photo_badge(status, 0) == (
            "Nháp · thiếu ảnh" if is_sendable({"status": status}) else None)


def test_prepare_photo_bytes_refuses_eleven_mb():
    data, compressed, reason = photos.prepare_photo_bytes(b"x" * (11 * 1024 * 1024))
    assert data is None
    assert compressed is False
    assert reason == "too_large"


def test_prepare_photo_bytes_compresses_large_oriented_image():
    data, compressed, reason = photos.prepare_photo_bytes(
        _image_bytes((4000, 2000), orientation=6))
    assert reason is None
    assert compressed is True
    with Image.open(BytesIO(data)) as image:
        assert image.format == "JPEG"
        assert image.size == (1024, 2048)
        assert not image.getexif()


def test_prepare_photo_bytes_keeps_small_or_pil_missing_data(monkeypatch):
    small = _image_bytes()
    assert photos.prepare_photo_bytes(small) == (small, False, None)
    monkeypatch.setattr(photos, "_pil_ok", lambda: False)
    large = _image_bytes((4000, 2000))
    assert photos.prepare_photo_bytes(large) == (large, False, None)


def test_upload_hashes_the_compressed_stored_file(tmp_path, monkeypatch):
    monkeypatch.setenv("PHOTO_DIR", str(tmp_path / "photos"))
    monkeypatch.setattr(photos, "_get_file_path", lambda *_: "source.jpg")
    monkeypatch.setattr(photos, "_download_file",
                        lambda *_: _image_bytes((4000, 2000), orientation=6))
    seen = []

    def check_size(path):
        with Image.open(path) as image:
            seen.append(image.size)
        return "hash"

    monkeypatch.setattr(photos, "compute_dhash", check_size)
    monkeypatch.setattr(photos, "compute_phash", check_size)

    url, dhash, phash = photos.upload_photo_sync("file-id", "token")

    assert url and dhash == phash == "hash"
    assert seen == [(1024, 2048), (1024, 2048)]
