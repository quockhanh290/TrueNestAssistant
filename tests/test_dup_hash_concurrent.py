"""Real channel run 6/11: duplicate photo hashing ran one photo at a time
(~2 s each), so a 10-photo forwarded album waited ~20 s before the AI read
the post. Hashing must run concurrently and keep every photo's hash."""
import asyncio
import time

from intake import feat_intake
from media import photos


def test_ten_photos_hash_concurrently_and_all_are_kept(monkeypatch):
    calls = []

    async def slow_upload(file_id, token):
        calls.append(file_id)
        await asyncio.sleep(0.5)
        return f"url-{file_id}", f"d-{file_id}", f"p-{file_id}"

    monkeypatch.setattr(photos, "upload_photo", slow_upload)
    ids = [f"f{i}" for i in range(10)]
    start = time.monotonic()
    values = asyncio.run(feat_intake._duplicate_photo_hashes(ids))
    took = time.monotonic() - start
    assert took < 2.0, took                         # one by one: 5 s
    assert list(values) == ids
    assert values["f3"] == ("d-f3", "p-f3")


def test_one_failed_photo_does_not_drop_the_others(monkeypatch):
    async def flaky(file_id, token):
        if file_id == "bad":
            raise RuntimeError("telegram getFile failed")
        return "u", f"d-{file_id}", None

    monkeypatch.setattr(photos, "upload_photo", flaky)
    values = asyncio.run(feat_intake._duplicate_photo_hashes(["a", "bad", "c"]))
    assert values == {"a": ("d-a",), "c": ("d-c",)}
