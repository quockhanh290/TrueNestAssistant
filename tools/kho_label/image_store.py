"""LF0c: local copies of Nha Tot photos for the label page. Copies live OUTSIDE the repo (never committed).

Layout: <root>/images/<safe_uid>/<index>.<ext>   (safe_uid = uid with ':' -> '_', e.g. nt_134962467; index = position in
the card's url list, so the label page can map card url i -> file). Only Nha Tot is copied (its CDN dropped ~30% of
the photos since the 12/10 snapshot; Facebook links still work).
"""
import os
import re
import time
import urllib.error
import urllib.request

DATA_ROOT = os.environ.get("KHO_LABEL_DATA", r"D:\TrueNest\kho_label_data")
MIN_OK_IMAGES = 2          # a Nha Tot ad needs >= 2 downloadable photos (of its first 7) to stay in a pair
MAX_PHOTOS = 7
MAX_BYTES = 8 * 1024 * 1024
TIMEOUT = 15
PAUSE = 0.25               # seconds between requests: sequential, never bursts
UA = "Mozilla/5.0 (compatible; truenest-label-tool)"
_SAFE = re.compile(r"^[A-Za-z0-9_\-]{1,64}$")
_MAGIC = ((b"\xff\xd8\xff", "jpg", "image/jpeg"), (b"\x89PNG\r\n\x1a\n", "png", "image/png"),
          (b"RIFF", "webp", "image/webp"))
CTYPE = {ext: ctype for _, ext, ctype in _MAGIC}


def safe_uid(uid):
    return re.sub(r"[^A-Za-z0-9_\-]", "_", str(uid))


def images_dir(root=None):
    return os.path.join(root or DATA_ROOT, "images")


def sniff(data):
    """(ext, content_type) when the bytes are a real jpg/png/webp image, else None."""
    for magic, ext, ctype in _MAGIC:
        if data.startswith(magic) and (ext != "webp" or data[8:12] == b"WEBP"):
            return ext, ctype
    return None


def local_file(uid, index, root=None):
    """Path of the saved copy of photo `index` of ad `uid`, or None."""
    folder = os.path.join(images_dir(root), safe_uid(uid))
    for ext in CTYPE:
        path = os.path.join(folder, f"{int(index)}.{ext}")
        if os.path.isfile(path):
            return path
    return None


def local_indexes(uid, root=None):
    return [i for i in range(MAX_PHOTOS) if local_file(uid, i, root)]


def resolve(rel, root=None):
    """Map a request path 'safe_uid/index.ext' to an existing file inside images_dir, or None (no path traversal)."""
    parts = rel.split("/")
    if len(parts) != 2 or not _SAFE.match(parts[0]):
        return None
    m = re.match(r"^(\d)\.(jpg|png|webp)$", parts[1])
    if not m:
        return None
    base = os.path.realpath(images_dir(root))
    path = os.path.realpath(os.path.join(base, parts[0], parts[1]))
    if os.path.commonpath([base, path]) != base or not os.path.isfile(path):
        return None
    return path


def fetch_one(url, opener=None, timeout=TIMEOUT):
    """Bytes of an image or None. Only https, size capped, content must look like an image."""
    if not isinstance(url, str) or not url.startswith("https://"):
        return None
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with (opener or urllib.request.urlopen)(req, timeout=timeout) as resp:
            data = resp.read(MAX_BYTES + 1)
    except (urllib.error.URLError, OSError, ValueError):
        return None
    if len(data) > MAX_BYTES or not sniff(data):
        return None
    return data


def download_listing(uid, urls, root=None, fetch=fetch_one, pause=PAUSE):
    """Download the first MAX_PHOTOS photos of one ad (sequential). Returns (ok_count, fail_count, bytes)."""
    folder = os.path.join(images_dir(root), safe_uid(uid))
    os.makedirs(folder, exist_ok=True)
    ok = fail = size = 0
    for index, url in enumerate(urls[:MAX_PHOTOS]):
        if local_file(uid, index, root):
            ok += 1
            size += os.path.getsize(local_file(uid, index, root))
            continue
        data = fetch(url)
        if pause:
            time.sleep(pause)
        if data is None:
            fail += 1
            continue
        ext = sniff(data)[0]
        with open(os.path.join(folder, f"{index}.{ext}"), "wb") as fh:
            fh.write(data)
        ok += 1
        size += len(data)
    return ok, fail, size
