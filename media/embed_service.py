"""Standalone DINOv2 embedding worker; safe to import without torch."""
import argparse
import hashlib
import importlib
import io
import logging
import math
import os
import signal
import sqlite3
import sys
import time
import urllib.parse
import urllib.request

from db import photo_embeddings
from db.listings import get_listing
from media import photos


log = logging.getLogger(__name__)
DEFAULT_WEIGHTS = "/opt/truenest/models/dinov2/dinov2_vits14_pretrain.pth"
DEFAULT_HUB_REPO = "/opt/truenest/models/dinov2/repo"


def read_photo_bytes(photo_url):
    try:
        if not isinstance(photo_url, str) or photo_url.startswith("telegram:"):
            return None
        local_path = photos._local_photo_path(photo_url)
        if local_path and os.path.isfile(local_path):
            with open(local_path, "rb") as handle:
                data = handle.read(photos.MAX_PHOTO_BYTES + 1)
            return data if len(data) <= photos.MAX_PHOTO_BYTES else None
        parsed = urllib.parse.urlparse(photo_url)
        name = os.path.basename(parsed.path)
        if parsed.scheme in ("http", "https") and "/broker/" in parsed.path and \
                photos.is_safe_local_photo_name(name):
            candidate = os.path.join(photos.get_photo_dir(), name)
            if os.path.isfile(candidate):
                with open(candidate, "rb") as handle:
                    data = handle.read(photos.MAX_PHOTO_BYTES + 1)
                return data if len(data) <= photos.MAX_PHOTO_BYTES else None
        if parsed.scheme not in ("http", "https"):
            return None
        with urllib.request.urlopen(photo_url, timeout=10) as response:
            data = response.read(photos.MAX_PHOTO_BYTES + 1)
        return data if len(data) <= photos.MAX_PHOTO_BYTES else None
    except Exception:
        return None


def run_once(embedder, *, limit=8, now=None):
    now = time.time() if now is None else now
    counts = {"claimed": 0, "embedded": 0, "reused": 0,
              "failed": 0, "gone": 0, "errors": 0}
    try:
        rows = photo_embeddings.claim(limit, now=now, model_version=embedder.model_version)
    except sqlite3.OperationalError:
        counts["errors"] += 1
        return counts
    counts["claimed"] = len(rows)
    for row in rows:
        try:
            listing = get_listing(row["listing_id"])
            if not listing or listing.get("status") == "deleted" or \
                    row["photo_url"] not in photo_embeddings._listing_keys(listing):
                photo_embeddings.finish(row, "gone", now=now)
                counts["gone"] += 1
                continue
            data = read_photo_bytes(row["photo_url"])
            if data is None:
                photo_embeddings.finish(row, "fail", error="NoBytes: photo unavailable", now=now)
                counts["failed"] += 1
                continue
            digest = hashlib.sha256(data).hexdigest()
            vector = photo_embeddings.vector_by_sha(digest, model_version=embedder.model_version)
            if vector is not None:
                photo_embeddings.save_vector(row, vector, content_sha256=digest, now=now)
                counts["reused"] += 1
                continue
            try:
                vector = embedder.embed(data)
            except Exception as exc:
                photo_embeddings.finish(row, "fail", error=exc, now=now)
                counts["failed"] += 1
                continue
            photo_embeddings.save_vector(row, vector, content_sha256=digest, now=now)
            counts["embedded"] += 1
        except sqlite3.OperationalError:
            counts["errors"] += 1
    return counts


class _DinoEmbedder:
    model_version = photo_embeddings.MODEL_VERSION

    def __init__(self, torch_module, model):
        self.torch = torch_module
        self.model = model

    def embed(self, data):
        from PIL import Image, ImageOps
        with Image.open(io.BytesIO(data)) as source:
            image = ImageOps.exif_transpose(source).convert("RGB")
            width, height = image.size
            scale = 256.0 / min(width, height)
            resized = image.resize((round(width * scale), round(height * scale)), Image.Resampling.BOX)
            left = (resized.width - 224) // 2
            top = (resized.height - 224) // 2
            pixels = list(resized.crop((left, top, left + 224, top + 224)).getdata())
        mean, std = (0.485, 0.456, 0.406), (0.229, 0.224, 0.225)
        channels = [[[((pixels[y * 224 + x][c] / 255.0) - mean[c]) / std[c]
                      for x in range(224)] for y in range(224)] for c in range(3)]
        tensor = self.torch.tensor([channels], dtype=self.torch.float32)
        with self.torch.inference_mode():
            output = self.model(tensor)
        if isinstance(output, dict):
            output = output.get("x_norm_clstoken") or output.get("x_norm_patchtokens")
        vector = output[0].detach().cpu().tolist()
        norm = math.sqrt(sum(value * value for value in vector))
        if not math.isfinite(norm) or norm == 0:
            raise ValueError("invalid embedding norm")
        return [value / norm for value in vector]


def load_embedder():
    custom = (os.environ.get("TRUENEST_EMBEDDER") or "").strip()
    if custom:
        try:
            module_name, callable_name = custom.split(":", 1)
            factory = getattr(importlib.import_module(module_name), callable_name)
            return factory(), ""
        except Exception:
            return None, "embedder_error"
    weights = os.environ.get("EMBED_WEIGHTS", DEFAULT_WEIGHTS)
    if not os.path.isfile(weights):
        return None, "weights_missing"
    repo = os.environ.get("EMBED_HUB_REPO", DEFAULT_HUB_REPO)
    if not os.path.isfile(os.path.join(repo, "dinov2", "hub", "backbones.py")):
        return None, "hub_repo_missing"
    try:
        torch = importlib.import_module("torch")
    except ImportError:
        return None, "torch_missing"
    try:
        torch.set_num_threads(int(os.environ.get("EMBED_THREADS") or "1"))
        if repo not in sys.path:
            sys.path.insert(0, repo)
        from dinov2.hub.backbones import dinov2_vits14
        model = dinov2_vits14(pretrained=False)
        model.load_state_dict(torch.load(weights, map_location="cpu", weights_only=True))
        model.eval()
        return _DinoEmbedder(torch, model), ""
    except Exception:
        return None, "embedder_error"


def _selftest(embedder, path):
    started = time.perf_counter()
    with open(path, "rb") as handle:
        vector = embedder.embed(handle.read())
    elapsed = time.perf_counter() - started
    norm = math.sqrt(sum(value * value for value in vector))
    print(f"dims={len(vector)} norm={norm:.6f} seconds={elapsed:.3f}")


def main(argv=None, *, embedder=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--backfill-only", action="store_true")
    parser.add_argument("--selftest", metavar="IMAGE")
    args = parser.parse_args(argv)
    if args.backfill_only:
        photo_embeddings.backfill()
        return 0
    if embedder is None:
        embedder, reason = load_embedder()
        if embedder is None:
            log.warning("embed disabled: %s", reason)
            return 0
    if args.selftest:
        _selftest(embedder, args.selftest)
        return 0
    stopping = False

    def request_stop(_signum, _frame):
        nonlocal stopping
        stopping = True

    if not args.once:
        signal.signal(signal.SIGTERM, request_stop)
        signal.signal(signal.SIGINT, request_stop)
    poll = float(os.environ.get("EMBED_POLL_SECONDS") or "2")
    backfill_seconds = float(os.environ.get("EMBED_BACKFILL_SECONDS") or "3600")
    last_backfill = 0.0
    while not stopping:
        current = time.time()
        if not last_backfill or current - last_backfill >= backfill_seconds:
            photo_embeddings.backfill(model_version=embedder.model_version, now=current)
            last_backfill = current
        result = run_once(embedder, limit=8, now=current)
        if args.once and result["claimed"] == 0:
            break
        if result["claimed"] == 0:
            time.sleep(poll)
    return 0


if __name__ == "__main__":
    from db import logsetup
    logsetup.setup("embed")
    raise SystemExit(main())
