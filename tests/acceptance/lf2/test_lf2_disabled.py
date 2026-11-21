"""LF2 acceptance: no weights / no torch -> the worker does not run, nothing else breaks, nothing heavy is imported.

Spec .coord/lf2/spec.md section 4.2 (load_embedder reasons) and 4.3 (main).  ACCEPTANCE FILE (R21).
Windows bot (runs beside the VPS until the switch): the service is never started there; the hook still only queues.
"""
import os
import urllib.request

import pytest

import lf2_common as h


T0 = 1_700_000_000.0  # past (2023): main(["--once"]) uses real time, queued rows must already be due


@pytest.fixture
def world(monkeypatch, tmp_path):
    h.fresh_db(monkeypatch, tmp_path)
    monkeypatch.delenv("TRUENEST_EMBEDDER", raising=False)
    monkeypatch.setattr(urllib.request, "urlopen", lambda *a, **k: (_ for _ in ()).throw(AssertionError("net")))
    return tmp_path


def _queued_photo():
    from db import photo_embeddings as pe
    pic = h.rid_photos(1)[0]
    lid = h.legacy_listing([h.put_media(pic)], [pic])
    pe.backfill(now=T0)
    return pe, lid


def test_missing_weights_disables_before_importing_torch(world, monkeypatch, tmp_path):
    from media import embed_service as svc
    blocker = h.block_heavy_imports(monkeypatch)
    monkeypatch.setenv("EMBED_WEIGHTS", str(tmp_path / "nope" / "dinov2_vits14_pretrain.pth"))
    monkeypatch.setenv("EMBED_HUB_REPO", str(tmp_path))

    embedder, reason = svc.load_embedder()

    assert embedder is None and reason == "weights_missing"     # spec 4.2 reason codes, checked in this order
    assert blocker.attempts == []                                # weights checked first: torch never touched


def test_missing_hub_code_disables(world, monkeypatch, tmp_path):
    from media import embed_service as svc
    weights = tmp_path / "w.pth"
    weights.write_bytes(b"0" * 16)
    monkeypatch.setenv("EMBED_WEIGHTS", str(weights))
    monkeypatch.setenv("EMBED_HUB_REPO", str(tmp_path / "no_repo"))
    blocker = h.block_heavy_imports(monkeypatch)
    assert svc.load_embedder() == (None, "hub_repo_missing")
    assert blocker.attempts == []


def test_missing_torch_disables(world, monkeypatch, tmp_path):
    from media import embed_service as svc
    weights = tmp_path / "w.pth"
    weights.write_bytes(b"0" * 16)
    repo = tmp_path / "repo"
    (repo / "dinov2" / "hub").mkdir(parents=True)
    (repo / "dinov2" / "hub" / "backbones.py").write_text("raise RuntimeError('LF2 test: must not run')\n")
    monkeypatch.setenv("EMBED_WEIGHTS", str(weights))
    monkeypatch.setenv("EMBED_HUB_REPO", str(repo))
    blocker = h.block_heavy_imports(monkeypatch)
    assert svc.load_embedder() == (None, "torch_missing")
    assert blocker.attempts and blocker.attempts[0].split(".")[0] == "torch"   # torch tried before dinov2 code


def test_main_once_without_model_exits_zero_and_leaves_queue_pending(world, monkeypatch, tmp_path):
    """Exit 0 = systemd Restart=on-failure does not loop (spec 6); queued rows wait for a later real run."""
    from media import embed_service as svc
    pe, lid = _queued_photo()
    monkeypatch.setenv("EMBED_WEIGHTS", str(tmp_path / "missing.pth"))
    blocker = h.block_heavy_imports(monkeypatch)

    assert svc.main(["--once"]) == 0
    assert pe.queue_counts() == {"pending": 1}
    assert pe.listing_vectors(lid) == []
    assert blocker.attempts == []


def test_main_once_uses_embedder_named_by_env(world, monkeypatch):
    """TRUENEST_EMBEDDER=module:callable is the test seam (spec 4.2); it skips the weights check."""
    from media import embed_service as svc
    pe, lid = _queued_photo()
    monkeypatch.setenv("TRUENEST_EMBEDDER", "lf2_common:FakeEmbedder")
    monkeypatch.setenv("EMBED_WEIGHTS", os.path.join(str(world), "missing.pth"))

    assert svc.main(["--once"]) == 0
    assert pe.queue_counts() == {"done": 1}
    assert len(pe.listing_vectors(lid)) == 1


def test_fusion_evidence_is_none_without_vectors(world):
    """LF4 contract: no vectors on either side -> None, so judge_same_home keeps 'maybe' (same_home.py:19)."""
    from db import photo_similarity as ps
    pe, lid = _queued_photo()
    pic = h.rid_photos(2)[1]
    other = h.legacy_listing([h.put_media(pic)], [pic])
    assert ps.listing_image_evidence(lid, other) is None
    assert pe.backfill(now=T0 + 0.5) == 1
    from media import embed_service as svc
    svc.run_once(h.FakeEmbedder(), limit=8, now=T0 + 1)
    evidence = ps.listing_image_evidence(lid, other)
    assert evidence is not None
    assert evidence["left_images"] == 1.0 and evidence["right_images"] == 1.0
    assert ps.listing_image_evidence(lid, "tg:doesnotexist") is None
