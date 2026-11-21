"""Shared helpers for the LF2 acceptance tests (Opus, round 0, 21/11/2026).

Spec: .coord/lf2/spec.md.  ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or xfail anything in
this folder; make the tests pass by changing product code only.  If a test looks wrong, stop and report file:line and
the reason.

Every test gets a fresh temporary SQLite file and PHOTO_DIR (photofix2 harness, never broker_bot.db).  Never import
this file outside pytest (importing the app before a test points it at a database; feedback 07/11).
No torch, no DINOv2: the embedder is a fake object with the protocol of spec section 4.2 (model_version + embed(bytes)).
Photos are REAL RentInDanang photos (pf2_common.rid_photos), never flat pictures (feedback 11/11).
"""
import hashlib
import importlib.abc
import io
import math
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PF2 = HERE.parent / "photofix2"
for _p in (str(HERE), str(PF2)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import pf2_common as pf2  # noqa: E402  (sets BOT_DB_PATH default, LISTING_AI=0, R2 off)
from pf2_common import BROKER, PARSED, BOT_TOKEN, fresh_db, rid_photos  # noqa: E402,F401

import db  # noqa: E402
from media import listing_photos  # noqa: E402

DIMS = 384  # spec 3.1: DINOv2 ViT-S/14 CLS = 384 floats (RID semantic_image_matcher.py:27 model id, :270-295)
HEAVY = ("torch", "torchvision", "dinov2")


class FakeEmbedder:
    """Spec 4.2 protocol.  Decodes with PIL like the real one would (bad bytes raise), then turns the sha256 of the
    bytes into a deterministic unit vector, so equal bytes give equal vectors."""

    def __init__(self, model_version=None):
        from db import photo_embeddings as pe
        self.model_version = model_version or pe.MODEL_VERSION
        self.calls = []

    def embed(self, data):
        from PIL import Image
        self.calls.append(hashlib.sha256(data).hexdigest())
        with Image.open(io.BytesIO(data)) as im:
            im.load()
        return unit_vector(data)


def unit_vector(data):
    seed = hashlib.sha256(data).digest()
    raw = []
    block = seed
    while len(raw) < DIMS:
        block = hashlib.sha256(block).digest()
        raw.extend((b - 127.5) for b in block)
    raw = raw[:DIMS]
    norm = math.sqrt(sum(x * x for x in raw))
    return [x / norm for x in raw]


class HeavyImportBlocker(importlib.abc.MetaPathFinder):
    """Records (and refuses) any attempt to import torch / torchvision / dinov2 while installed."""

    def __init__(self):
        self.attempts = []

    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] in HEAVY:
            self.attempts.append(name)
            raise ImportError(f"LF2 test: {name} must not be imported here")
        return None


def block_heavy_imports(monkeypatch):
    blocker = HeavyImportBlocker()
    for name in list(sys.modules):
        if name.split(".")[0] in HEAVY:
            monkeypatch.delitem(sys.modules, name)
    monkeypatch.setattr(sys, "meta_path", [blocker] + list(sys.meta_path))
    return blocker


def media_dir():
    return os.environ["PHOTO_DIR"]


def put_media(pic, name=None):
    """Copy a real photo into PHOTO_DIR as the server stores it; return its /media/ URL."""
    os.makedirs(media_dir(), exist_ok=True)
    name = name or os.path.basename(pic["path"])
    shutil.copyfile(pic["path"], os.path.join(media_dir(), name))
    return "/media/" + name


def put_bytes(data, name):
    os.makedirs(media_dir(), exist_ok=True)
    with open(os.path.join(media_dir(), name), "wb") as f:
        f.write(data)
    return "/media/" + name


def legacy_listing(urls, pics, status="submitted", extra_keys=()):
    """A listing stored BEFORE LF2: photo entries with web_url + hashes written straight into the columns, so no
    LF2 hook ran (this is what backfill must find)."""
    made = []
    for i, url in enumerate(urls):
        made = listing_photos.add_entry(made, telegram_file_id=f"lf2_{os.urandom(4).hex()}_{i}", web_url=url)
    lid = db.create_listing(BROKER, status=status, parsed=dict(PARSED),
                            raw_text="LF2 legacy fixture " + "x" * 40, photos=made)
    hashes = {url: pic["dhash"] for url, pic in zip(urls, pics)}
    phashes = {url: pic["phash"] for url, pic in zip(urls, pics)}
    for key in extra_keys:
        hashes[key] = pics[0]["dhash"]
    db.update_listing(lid, photo_hashes=hashes, photo_phashes=phashes)
    return lid
