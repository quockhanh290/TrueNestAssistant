"""Local photo storage for broker listing photos.

When a broker sends photos via Telegram, we store the Telegram file_id
(for sending back through the bot) AND upload to Cloudflare R2 (so the
web app can display them via HTTP URLs).

R2 layout:  broker/<uuid>.jpg
Public URL: https://pub-78af535002834bdab20a530e0a35cf9d.r2.dev/broker/<uuid>.jpg

Uploads run in the background (asyncio.create_task) so the bot responds
fast. Failures are logged but never break the intake flow.
"""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..")))
import _layout  # noqa: E402,F401
import asyncio
import collections
import json
import logging
import mimetypes
import os
import re
import tempfile
import threading
import time
import urllib.request
import urllib.parse
import uuid
from concurrent.futures import ThreadPoolExecutor

import config

log = logging.getLogger(__name__)

R2_BUCKET = os.environ.get("R2_BUCKET", "truenest-images")
R2_PREFIX = "broker/"
R2_PUBLIC_BASE = os.environ.get(
    "R2_PUBLIC_BASE", "https://pub-78af535002834bdab20a530e0a35cf9d.r2.dev")
R2_TOKEN_FILE = os.path.expanduser(
    os.environ.get("R2_TOKEN_FILE", "~/.config/truenest/cloudflare_token"))
_R2_ACCOUNT_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                                "r2_account.txt")
_LEGACY_R2_BUCKET = "rental" + "-images"

# R2 is the primary public store when enabled; a local copy is always kept.
R2_ENABLED = os.environ.get("R2_PHOTOS_ENABLED", "0") == "1"

ALLOWED_EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp")
MAX_PHOTO_BYTES = 10 * 1024 * 1024
MAX_IMAGE_SIDE = 2048
_LOCAL_NAME_RE = re.compile(
    r"^[0-9a-f]{32}\.(?:jpg|jpeg|png|webp)$")

# Cached result of the PIL availability probe.
_PIL_OK = None


def _pil_ok():
    """True if PIL is importable. Cached."""
    global _PIL_OK
    if _PIL_OK is None:
        try:
            from PIL import Image  # noqa: F401
            _PIL_OK = True
        except ImportError:
            _PIL_OK = False
    return _PIL_OK


def compute_dhash(image_path):
    """Compute a 64-bit dHash (16-char hex) for an image file.

    Same algorithm as the rental pipeline (backfill_phashes.py):
    grayscale, resize to 9x8 LANCZOS, compare adjacent pixels.

    Returns None when PIL is unavailable — callers must treat None as
    "no hash", never as a failure. Uploads must still work without PIL.
    """
    if not _pil_ok():
        return None
    try:
        from PIL import Image
        im = Image.open(image_path).convert("L").resize((9, 8),
                                                        Image.LANCZOS)
        px = list(im.getdata())
        bits = 0
        for r in range(8):
            for c in range(8):
                bits = (bits << 1) | (
                    1 if px[r * 9 + c] > px[r * 9 + c + 1] else 0)
        return format(bits, "016x")
    except Exception:
        log.warning("dhash failed for %s", image_path, exc_info=True)
        return None


def hamming_distance(h1, h2):
    """Hamming distance between two 16-char hex dhashes."""
    try:
        return bin(int(h1, 16) ^ int(h2, 16)).count("1")
    except (TypeError, ValueError):
        return 64  # uncomparable → max distance


def _dct_1d(vec):
    """Orthonormal DCT-II of a length-N vector (pure Python).

    No numpy/scipy dependency — 32x32 images need only ~65k
    multiply-adds for the full 2D transform, fast enough in
    pure Python and works on any machine with PIL (e.g. Khanh's
    Windows box).
    """
    import math
    n = len(vec)
    out = [0.0] * n
    for k in range(n):
        s = 0.0
        for i in range(n):
            s += vec[i] * math.cos(math.pi / n * (i + 0.5) * k)
        out[k] = s * (math.sqrt(1.0 / n) if k == 0
                      else math.sqrt(2.0 / n))
    return out


def _dct_2d(matrix):
    """Separable 2D DCT-II: rows then columns."""
    rows = [_dct_1d(r) for r in matrix]
    tcols = [_dct_1d(list(c)) for c in zip(*rows)]
    return [list(r) for r in zip(*tcols)]


def compute_phash(image_path):
    """Compute a 64-bit pHash (16-char hex) for an image file.

    Classic DCT perceptual hash: grayscale, resize to 32x32 LANCZOS,
    2D-DCT, keep top-left 8x8 low-frequency coefficients, median
    threshold -> 64 bits.

    Complements dHash: dHash catches small edits/crops (gradient
    based), pHash catches resizes/recompressions/recolors (frequency
    based). Either one firing suggests a duplicate.

    Returns None when PIL is unavailable — callers must treat None as
    "no hash", never as a failure. Uploads must still work without PIL.
    """
    if not _pil_ok():
        return None
    try:
        from PIL import Image
        im = Image.open(image_path).convert("L").resize((32, 32),
                                                        Image.LANCZOS)
        px = list(im.getdata())
        grid = [px[i * 32:(i + 1) * 32] for i in range(32)]
        dct = _dct_2d(grid)
        coeffs = [dct[r][c] for r in range(8) for c in range(8)]
        median = sorted(coeffs)[len(coeffs) // 2]
        bits = 0
        for v in coeffs:
            bits = (bits << 1) | (1 if v > median else 0)
        return format(bits, "016x")
    except Exception:
        log.warning("phash failed for %s", image_path, exc_info=True)
        return None


GETFILE_TIMEOUT = 6
GETFILE_ATTEMPTS = 3


def _get_file_path(file_id, bot_token, timeout=GETFILE_TIMEOUT,
                   attempts=GETFILE_ATTEMPTS):
    """Call Telegram getFile API, return file_path or None.

    Real runs 06-07/11: under parallel load a getFile now and then hangs and
    hit the old 15 s timeout (8/24 and 10/60 photos lost when measured).  A
    short timeout with retries gets those photos in seconds instead.
    """
    url = f"https://api.telegram.org/bot{bot_token}/getFile?file_id={file_id}"
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(url, timeout=timeout) as resp:
                data = json.loads(resp.read().decode())
            if data.get("ok"):
                return data["result"].get("file_path")
            log.warning("getFile not ok for %s: %s", file_id[:20],
                        data.get("description"))
            return None
        except Exception as exc:
            log.warning("getFile failed for %s (attempt %s/%s): %s",
                        file_id[:20], attempt, attempts, type(exc).__name__)
    return None


def _download_file(file_path, bot_token, timeout=30):
    """Download file bytes from Telegram servers."""
    url = f"https://api.telegram.org/file/bot{bot_token}/{file_path}"
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            return resp.read()
    except Exception:
        log.warning("download failed for %s", file_path, exc_info=True)
    return None


def _r2_bucket():
    """Return the current R2 bucket, allowing runtime environment overrides."""
    return os.environ.get("R2_BUCKET", R2_BUCKET)


def _r2_public_base():
    """Return the current R2 public base, allowing runtime overrides."""
    return os.environ.get("R2_PUBLIC_BASE", R2_PUBLIC_BASE).rstrip("/")


def _r2_public_url(key):
    """Return the public URL for an R2 object key."""
    return f"{_r2_public_base()}/{key}"


def thumb_url(url):
    """Return the deterministic thumbnail URL for a TrueNest R2 photo.

    Storage keys such as Telegram file IDs, server-local ``/media/`` paths,
    and URLs on any other host deliberately have no thumbnail mapping.
    """
    if not isinstance(url, str):
        return None
    if url.startswith("/media/"):
        name = url[len("/media/"):]
        return "/media/" + name + ".thumb.jpg" \
            if is_safe_local_photo_name(name) else None
    base = _r2_public_base() + "/"
    if not url.startswith(base):
        return None
    parsed = urllib.parse.urlsplit(url)
    expected = urllib.parse.urlsplit(base)
    if (parsed.scheme, parsed.netloc) != (expected.scheme, expected.netloc) or \
            parsed.query or parsed.fragment:
        return None
    key = parsed.path[len(expected.path):]
    if not key or key.startswith("/"):
        return None
    return _r2_public_url(key + ".thumb.jpg")


def _r2_account_id():
    """Read a hex-only account ID from the environment or local config file."""
    value = os.environ.get("R2_ACCOUNT_ID", "").strip()
    if not value:
        try:
            with open(_R2_ACCOUNT_FILE, encoding="utf-8") as f:
                value = f.read().strip()
        except OSError:
            return None
    return value if re.fullmatch(r"[0-9a-fA-F]+", value) else None


def _r2_token():
    """Read the R2 API token without exposing it in errors or logs."""
    token_file = os.path.expanduser(os.environ.get("R2_TOKEN_FILE",
                                                     R2_TOKEN_FILE))
    try:
        with open(token_file, encoding="utf-8") as f:
            return f.read().strip() or None
    except OSError:
        return None


# PHOTOFIX2: immediate tries inside one save; later tries are db.photo_retry's job.
R2_PUT_ATTEMPTS = 3
R2_PUT_DELAYS = (1, 4)   # seconds to wait before try 2 and try 3


def _r2_put(key, filepath, timeout=30):
    """Upload a local file to TrueNest R2, R2_PUT_ATTEMPTS tries. Returns True on success."""
    bucket = _r2_bucket()
    if bucket == _LEGACY_R2_BUCKET:
        log.warning("refusing R2 upload: legacy bucket %s is read-only", bucket)
        return False
    account_id = _r2_account_id()
    token = _r2_token()
    if not account_id or not token:
        log.warning("R2 upload unavailable: account ID or token is not configured")
        return False
    content_type = mimetypes.guess_type(filepath)[0] or "application/octet-stream"
    try:
        with open(filepath, "rb") as f:
            data = f.read()
    except OSError:
        log.warning("R2 upload failed for object %s: cannot read local file", key)
        return False
    endpoint = ("https://api.cloudflare.com/client/v4/accounts/" + account_id +
                "/r2/buckets/" + bucket + "/objects/" + key)
    for attempt in range(R2_PUT_ATTEMPTS):
        if attempt:
            time.sleep(R2_PUT_DELAYS[min(attempt - 1, len(R2_PUT_DELAYS) - 1)])
        request = urllib.request.Request(
            endpoint, data=data, method="PUT",
            headers={"Authorization": f"Bearer {token}",
                     "Content-Type": content_type})
        try:
            with urllib.request.urlopen(request, timeout=timeout):
                return True
        except Exception as exc:
            log.warning("R2 upload failed for object %s (attempt %d/%d): %s",
                        key, attempt + 1, R2_PUT_ATTEMPTS, type(exc).__name__)
    return False


def _r2_exists(key, timeout=15):
    """Return whether an R2 object exists, without downloading it."""
    bucket = _r2_bucket()
    if bucket == _LEGACY_R2_BUCKET:
        return False
    account_id = _r2_account_id()
    token = _r2_token()
    if not account_id or not token:
        return False
    endpoint = ("https://api.cloudflare.com/client/v4/accounts/" + account_id +
                "/r2/buckets/" + bucket + "/objects/" + key)
    request = urllib.request.Request(
        endpoint, method="HEAD", headers={"Authorization": f"Bearer {token}"})
    try:
        with urllib.request.urlopen(request, timeout=timeout):
            return True
    except Exception:
        return False


def make_thumb(src_path, dst_path, width=480):
    """Write a stripped, orientation-correct JPEG thumbnail when PIL exists."""
    if not _pil_ok():
        return None
    temporary = os.fspath(dst_path) + ".new"
    try:
        from PIL import Image, ImageOps
        with Image.open(src_path) as source:
            image = ImageOps.exif_transpose(source).convert("RGB")
            if image.width > width:
                height = max(1, round(image.height * width / image.width))
                image = image.resize((width, height), Image.LANCZOS)
            image.save(temporary, "JPEG", quality=80)
        os.replace(temporary, dst_path)
    except Exception:
        log.warning("thumbnail creation failed for %s", src_path, exc_info=True)
        try:
            os.unlink(temporary)
        except OSError:
            pass
    return None


def prepare_photo_bytes(data):
    """Validate and, when needed, recompress uploaded image bytes.

    Returns ``(stored_bytes, compressed, reason_code)``.  Files over 10 MB
    are refused; PIL-less installs retain valid-size data unchanged.  Large
    images become clean, orientation-correct JPEGs capped at 2048 pixels.
    """
    if len(data) > MAX_PHOTO_BYTES:
        log.warning("refusing photo larger than 10 MB (%d bytes)", len(data))
        return None, False, "too_large"
    if not _pil_ok():
        return data, False, None
    try:
        from io import BytesIO
        from PIL import Image, ImageOps
        with Image.open(BytesIO(data)) as source:
            if max(source.size) <= MAX_IMAGE_SIDE:
                return data, False, None
            image = ImageOps.exif_transpose(source).convert("RGB")
            image.thumbnail((MAX_IMAGE_SIDE, MAX_IMAGE_SIDE), Image.LANCZOS)
            output = BytesIO()
            image.save(output, "JPEG", quality=85)
            return output.getvalue(), True, None
    except Exception:
        log.warning("photo compression failed; storing original", exc_info=True)
        return data, False, None


def check_image_bytes(data):
    try:
        from PIL import Image
    except ImportError:
        if data.startswith(b"\xff\xd8\xff") or data.startswith(b"\x89PNG\r\n\x1a\n") or (
                len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"):
            return None
        return "invalid_image"
    try:
        from io import BytesIO
        with Image.open(BytesIO(data)) as image:
            if image.format not in {"JPEG", "PNG", "WEBP"}:
                return "invalid_image"
            image.load()
        return None
    except Exception:
        return "invalid_image"


def _r2_put_with_thumb(key, filepath):
    """Upload the original and, best effort, its deterministic JPEG thumb."""
    if not _r2_put(key, filepath):
        return False
    fd, thumb_path = tempfile.mkstemp(suffix=".thumb.jpg")
    os.close(fd)
    try:
        os.unlink(thumb_path)
        make_thumb(filepath, thumb_path)
        if os.path.exists(thumb_path) and not _r2_put(key + ".thumb.jpg", thumb_path):
            log.warning("R2 thumbnail upload failed for object %s", key)
    except Exception:
        log.warning("R2 thumbnail upload failed for object %s", key, exc_info=True)
    finally:
        try:
            os.unlink(thumb_path)
        except OSError:
            pass
    return True


def get_photo_dir(db_path=None):
    """Return the configured local photo directory.

    The optional database path is for maintenance commands operating on an
    explicitly supplied database; normal web and bot calls use config.DB_PATH.
    """
    configured = os.environ.get("PHOTO_DIR")
    if configured:
        return os.path.abspath(configured)
    return os.path.join(os.path.dirname(os.path.abspath(
        db_path or config.DB_PATH)), "photos")


def is_safe_local_photo_name(name):
    """True when *name* is one of our generated local photo names."""
    return isinstance(name, str) and bool(_LOCAL_NAME_RE.fullmatch(name))


def _store_local_photo(data, ext):
    """Save bytes locally once and return its public path, or None on error."""
    if len(data) > MAX_PHOTO_BYTES:
        log.warning("refusing photo larger than 10 MB (%d bytes)", len(data))
        return None
    name = uuid.uuid4().hex + ext
    folder = get_photo_dir()
    try:
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, name), "xb") as f:
            f.write(data)
    except Exception:
        log.warning("local photo save failed", exc_info=True)
        return None
    path = os.path.join(folder, name)
    try:
        make_thumb(path, path + ".thumb.jpg")
    except Exception:
        log.warning("local thumbnail creation failed for %s", path,
                    exc_info=True)
    return "/media/" + name


def _local_photo_path(url):
    """Resolve a generated /media URL to its local backing file."""
    if not isinstance(url, str) or not url.startswith("/media/"):
        return None
    name = url[len("/media/"):]
    return os.path.join(get_photo_dir(), name) if is_safe_local_photo_name(name) else None


def _r2_url_for_local(local_url):
    """Copy a local photo to R2 and return its public URL on success."""
    local_path = _local_photo_path(local_url)
    if not local_path or not os.path.isfile(local_path):
        return None
    name = os.path.basename(local_path)
    key = R2_PREFIX + name
    return _r2_public_url(key) if _r2_put_with_thumb(key, local_path) else None


def store_photo_bytes(data, content_type="image/jpeg"):
    """Prepare, hash and store browser-uploaded image bytes.

    Returns ``(url, dhash, phash)``; the store makes the thumbnail using the
    existing local/R2 paths.  R2 is selected first when explicitly enabled.
    """
    if len(data) > MAX_PHOTO_BYTES:
        return None
    ext = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}.get(content_type)
    if not ext:
        return None
    if check_image_bytes(data):
        return None
    data, compressed, reason = prepare_photo_bytes(data)
    if reason:
        return None
    if compressed:
        ext = ".jpg"
    fd, tmp = tempfile.mkstemp(suffix=ext)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        dhash, phash = compute_dhash(tmp), compute_phash(tmp)
        local_url = _store_local_photo(data, ext)
        url = (_r2_url_for_local(local_url) if R2_ENABLED else None) or local_url
        if not url and R2_ENABLED:
            key = f"{R2_PREFIX}{uuid.uuid4().hex}{ext}"
            url = _r2_public_url(key) if _r2_put_with_thumb(key, tmp) else None
        return url, dhash, phash
    finally:
        try:
            os.unlink(tmp)
        except OSError:
            pass


_FETCH_CACHE_LIMIT = 64
_fetch_cache = collections.OrderedDict()
_fetch_lock = threading.Lock()
# Photo work gets its own threads so AI reads (asyncio.to_thread, default
# pool) never queue behind a burst of photo downloads and R2 pushes.
PHOTO_WORKERS = 8
_PHOTO_POOL = ThreadPoolExecutor(PHOTO_WORKERS, thread_name_prefix="photo")


def fetch_photo_sync(file_id, bot_token):
    """getFile + download + prepare + hash one Telegram photo, no storing.

    Returns (data, ext, dhash, phash) or None.  The result is cached by
    file_id, so the duplicate check and the later save download it once.
    """
    if not bot_token or not file_id:
        return None
    with _fetch_lock:
        hit = _fetch_cache.get(file_id)
        if hit is not None:
            _fetch_cache.move_to_end(file_id)
            return hit
    file_path = _get_file_path(file_id, bot_token)
    if not file_path:
        return None
    data = _download_file(file_path, bot_token)
    if not data:
        return None
    # Guess extension from Telegram file_path (usually .jpg).
    ext = os.path.splitext(file_path)[1].lower() or ".jpg"
    if ext not in (".jpg", ".jpeg", ".png", ".webp"):
        ext = ".jpg"
    data, compressed, reason = prepare_photo_bytes(data)
    if reason:
        return None
    if compressed:
        ext = ".jpg"
    fd, tmp = tempfile.mkstemp(suffix=ext)
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        dhash = compute_dhash(tmp)
        phash = compute_phash(tmp)
    finally:
        try:
            os.unlink(tmp)
        except OSError:
            pass
    result = (data, ext, dhash, phash)
    with _fetch_lock:
        _fetch_cache[file_id] = result
        while len(_fetch_cache) > _FETCH_CACHE_LIMIT:
            _fetch_cache.popitem(last=False)
    return result


async def photo_hashes(file_id, bot_token):
    """(dhash, phash) of one Telegram photo without storing it anywhere."""
    if upload_photo is not _DEFAULT_UPLOAD_PHOTO:
        # Keep the established test seam: bot tests fake upload_photo.
        _url, dhash, phash = await upload_photo(file_id, bot_token)
        return dhash, phash
    fetched = await asyncio.get_running_loop().run_in_executor(
        _PHOTO_POOL, fetch_photo_sync, file_id, bot_token)
    if not fetched:
        return None, None
    return fetched[2], fetched[3]


def upload_photo_sync(file_id, bot_token):
    """Store one Telegram photo locally. Returns (public_url, dhash, phash).

    dhash/phash are 16-char hex strings, or None when PIL is unavailable /
    hashing failed. Upload is never blocked by a missing hash.

    Synchronous - call from a thread or background task, never from the
    bot's event loop directly.
    """
    fetched = fetch_photo_sync(file_id, bot_token)
    if not fetched:
        return None, None, None
    data, ext, dhash, phash = fetched
    # The server-owned store is the normal path.  Hashes above are kept
    # even if this write fails, so duplicate detection never loses data.
    local_url = _store_local_photo(data, ext)
    url = (_r2_url_for_local(local_url) if R2_ENABLED else None) or local_url
    # If the backup volume is unavailable, retain the previous R2-only
    # last resort rather than losing the photo entirely.
    if not url and R2_ENABLED:
        fd, tmp = tempfile.mkstemp(suffix=ext)
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
            key = f"{R2_PREFIX}{uuid.uuid4().hex}{ext}"
            if _r2_put_with_thumb(key, tmp):
                url = _r2_public_url(key)
        finally:
            try:
                os.unlink(tmp)
            except OSError:
                pass
    if url:
        with _fetch_lock:
            _fetch_cache.pop(file_id, None)
    return url, dhash, phash


async def upload_photo(file_id, bot_token):
    """Async wrapper: runs the blocking upload on the photo threads.

    Returns (public_url, dhash, phash) - see upload_photo_sync.
    """
    return await asyncio.get_running_loop().run_in_executor(
        _PHOTO_POOL, upload_photo_sync, file_id, bot_token)


_DEFAULT_UPLOAD_PHOTO = upload_photo


TELEGRAM_KEY_PREFIX = "telegram:"


def is_public_photo_url(value):
    """True only for an HTTP(S) URL or a safe server-owned media path.

    ``upload_listing_photos`` hands its store callback a *storage key* that
    is either the public URL or ``telegram:<file_id>`` when nothing was
    uploaded. Only the public URL may ever go into ``photo_urls`` (the mini
    app and the public share page put it in an ``<img src>``); the
    ``telegram:`` key is only a stable name for the photo's hashes.
    """
    if not isinstance(value, str):
        return False
    if value.startswith(("https://", "http://")):
        return True
    if value.startswith("/media/"):
        return is_safe_local_photo_name(value[len("/media/"):])
    return False


def photo_absolute_url(value):
    """Make a safe local media path absolute for Telegram-facing messages."""
    if isinstance(value, str) and value.startswith("/media/") and \
            is_safe_local_photo_name(value[len("/media/"):]):
        base = getattr(config, "WEBAPP_URL", "").rstrip("/")
        return base + value if base else value
    return value


async def upload_listing_photos(listing_id, file_ids, bot_token, db_add_fn):
    """Upload all photos for a listing in the background.

    db_add_fn(listing_id, key, dhash, phash) is called for each photo
    (hashes may be None). ``key`` is the public URL when the upload worked,
    else ``telegram:<file_id>``: callers must check
    ``is_public_photo_url(key)`` before storing it as a photo URL. Hashes
    are stored under ``key`` either way, so the duplicate scan by hash still
    sees photos that were never uploaded. Failures are logged and skipped;
    the listing still works via file_id.

    Returns [(key, dhash, phash)] for every stored photo that has a hash,
    so callers can run post-upload dedup checks and count real uploads
    with ``is_public_photo_url``.
    """
    if not file_ids:
        return []
    done = []
    for fid in file_ids:
        try:
            url, dhash, phash = await upload_photo(fid, bot_token)
            storage_key = url or f"{TELEGRAM_KEY_PREFIX}{fid}"
            try:
                db_add_fn(listing_id, storage_key, dhash, phash)
            except Exception:
                log.warning("db_add_fn failed for %s", listing_id,
                            exc_info=True)
            else:
                if dhash or phash:
                    done.append((storage_key, dhash, phash))
            if not url:
                log.warning("R2 upload returned None for listing %s",
                            listing_id)
        except Exception:
            log.warning("upload_listing_photos failed for %s", listing_id,
                        exc_info=True)
    return done
