"""DUPHASH (chu du an 02/12/2026): bai trung bot dang giu (paste draft) phai dem anh theo ma bam.

Loi that (landing «Can trung», 02/12): moi gioi chuyen tiep lai dung album cu, bot hoi
"+5 anh moi" ca o tin nhan lan man /v3/dupupdate, roi bam Cap nhat thi them 0 anh. Goc: ma bam
tinh luc dinh tuyen bi bo, cau hoi trung cua paste draft khong co ma bam nao.

Du lieu: bai Nha Tot that cua Da Nang (PAIR_A, cung nguoi ban), ma dHash/pHash that cua anh bai do.
Khong import tep nay ngoai pytest (sec1 world cho moi test mot SQLite tam).
"""
import asyncio

from test_l3_preview_accept import ADS, PAIR_A, seed  # noqa: F401
from sec1_harness import app, sec, world  # noqa: F401  (fixtures)
from rawdesc_harness import BROKER


def _held_question(w, ad_id, tag):
    """Mot paste draft giu lai (album chuyen tiep lai voi file_id moi) + cau hoi trung cua no."""
    from db import listing_dupupdate as dupupdate
    from db import paste_drafts
    ad = ADS[ad_id]
    fids = [f"AgFwd{tag}{ad_id}_{i}" for i in range(len(ad["dhashes"]))]
    res = paste_drafts.create_paste_draft(BROKER, BROKER, ad["description"], fids, source="duplicate_hold")
    row = res[0] if isinstance(res, tuple) else res
    assert row and row.get("id"), "phai tao duoc bai giu"
    return row["id"], fids, ad


def test_same_album_held_post_counts_photos_as_already_there(world):
    from db import listing_dupupdate as dupupdate
    from db import paste_drafts
    from intake import review_queue
    old_id = seed(world, PAIR_A[0], "o")
    draft_id, fids, ad = _held_question(world, PAIR_A[0], "x")
    assert len(fids) >= 2, "bai mau phai co it nhat 2 anh"
    hold = dupupdate.create_duplicate_hold(BROKER, draft_id, "paste_draft", [old_id])

    before = review_queue.dup_preview(BROKER, hold["token"], old_id)
    assert before["photos_new"] == len(fids), "chua co ma bam thi moi anh deu la moi (dung loi cu)"

    stored = paste_drafts.add_paste_draft_photo_hashes(
        BROKER, draft_id, {f: (d, p) for f, d, p in zip(fids, ad["dhashes"], ad["phashes"])})
    assert stored is True
    after = review_queue.dup_preview(BROKER, hold["token"], old_id)
    assert after["photos_new"] == 0, after
    assert after["photos_dup"] == len(fids), after
    lines = "\n".join(review_queue.preview_lines(after))
    assert "ảnh mới" not in lines and f"{len(fids)} ảnh đã có" in lines, lines


def test_hashes_of_another_broker_draft_are_not_written(world):
    from db import paste_drafts
    draft_id, fids, ad = _held_question(world, PAIR_A[0], "y")
    assert paste_drafts.add_paste_draft_photo_hashes(
        BROKER + 1, draft_id, {fids[0]: (ad["dhashes"][0], ad["phashes"][0])}) is False
    row = paste_drafts.get_paste_draft(draft_id, broker_id=BROKER)
    assert paste_drafts.paste_draft_photo_hashes(row) == {}


def test_store_held_hashes_reuses_routing_hashes_and_fetches_only_missing(world, monkeypatch):
    from db import paste_drafts
    from intake import feat_intake
    draft_id, fids, ad = _held_question(world, PAIR_A[0], "z")
    asked = []

    async def fake_hashes(file_ids):
        asked.extend(file_ids)
        return {f: (ad["dhashes"][fids.index(f)], ad["phashes"][fids.index(f)]) for f in file_ids}

    monkeypatch.setattr(feat_intake, "_duplicate_photo_hashes", fake_hashes)
    known = {fids[0]: (ad["dhashes"][0], ad["phashes"][0])}
    asyncio.run(feat_intake._store_held_photo_hashes(BROKER, draft_id, fids, known))
    assert asked == fids[1:], "chi tai anh chua co ma bam"
    got = paste_drafts.paste_draft_photo_hashes(paste_drafts.get_paste_draft(draft_id, broker_id=BROKER))
    assert set(got) == set(fids)
    assert got[fids[0]] == (ad["dhashes"][0], ad["phashes"][0])
