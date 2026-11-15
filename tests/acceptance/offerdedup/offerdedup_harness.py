"""OFFERDEDUP acceptance harness (12/11/2026). Spec: .coord/_spec_offerdedup.md

ACCEPTANCE FILE: written by the gate (round 0, Opus). Codex/Sonnet must not edit, rename, skip or xfail anything in this
folder; change product code only.

Owner decision 12/11 (popup via the broker session): the renter's offers page merges one real home listed by several
brokers, LIKE the stock page: rule F/H of db/same_unit.py (same_unit_groups), each home shown once, the copy of the
broker with the lowest price (decision 05/11, memory project-kho-market-decisions-05-11).

Worlds come from the KHO harness (CB3 clock, fake bot, real threaded HTTP server). New here: REAL RentInDanang photos.
A flat test image has dHash 0000000000000000, so every flat photo is "the same photo" (scripts/e2e/fake_telegram.py:383);
the synthetic hex hashes of kho_harness.PHOTO never went through photos.compute_dhash. Here every hash is computed by the
product function photos.compute_dhash on a real RID photo (scripts/e2e/fixtures/rid_photo_manifest.json, folder
E2E_RID_PHOTOS, default D:\\TrueNest\\TrueNestAssistant\\photos) and stored by the product function db.add_photo_hash.
The second broker's copy of a photo is the same file re-encoded (smaller, JPEG quality 70), the way a forward through
Telegram arrives: a near photo, not a byte copy.
"""
import io
import json
import os
import pathlib
import sys

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
_ACC = _HERE.parent
for sub in ("kho", "cb3", "contactlog", "clientbot", "compare", "reqedit", "cb2b"):
    p = str(_ACC / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from kho_harness import (  # noqa: E402,F401
    H, L, M, OFFERS, RENTER_TG, T, app, ask, good, key_of, prices, responses, rw, stock_ok, walk_dicts,
)

MANIFEST = _ACC.parent.parent / "scripts" / "e2e" / "fixtures" / "rid_photo_manifest.json"
HAMMING_MAX = 5          # db/same_unit.py:17
_PICKED = {}


def _folder():
    return os.environ.get("E2E_RID_PHOTOS") or r"D:\TrueNest\TrueNestAssistant\photos"


def _dist(a, b):
    return (int(a, 16) ^ int(b, 16)).bit_count()


def _recompressed(path):
    """The same photo as a second broker sends it: 85% size, JPEG quality 70."""
    from PIL import Image
    with Image.open(path) as im:
        im = im.convert("RGB")
        im = im.resize((max(9, int(im.width * 0.85)), max(8, int(im.height * 0.85))))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=70)
    buf.seek(0)
    return buf


def real_photos(n):
    """n real RID photos, each from a different RID post, pairwise dHash distance > 2 * HAMMING_MAX (two different homes
    never share a photo by accident), and each surviving re-encoding within HAMMING_MAX (the second broker's copy is a
    near photo). Returns [{"file", "dhash", "copy"}]; dhash/copy are photos.compute_dhash outputs."""
    if n in _PICKED:
        return _PICKED[n]
    photos_mod = __import__("media.photos", fromlist=["x"])
    folder = _folder()
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))["photos"]
    out, seen_posts = [], set()
    for item in data:
        if len(out) >= n:
            break
        path = os.path.join(folder, item["file"])
        if item["rid"] in seen_posts or not os.path.exists(path):
            continue
        own = photos_mod.compute_dhash(path)
        copy = photos_mod.compute_dhash(_recompressed(path))
        if not own or not copy or own == "0" * 16 or bin(int(own, 16)).count("1") in (0, 64):
            continue
        if _dist(own, copy) > HAMMING_MAX:
            continue
        if any(_dist(own, other["dhash"]) <= 2 * HAMMING_MAX for other in out):
            continue
        seen_posts.add(item["rid"])
        out.append({"file": item["file"], "dhash": own, "copy": copy})
    if len(out) < n:
        pytest.fail(f"only {len(out)} usable real RID photos in {folder}; set E2E_RID_PHOTOS")
    _PICKED[n] = out
    return out


def give(rw, listing_id, pics, copy=False):
    """Store the photos on the listing through the product writer db.add_photo_hash (tg_listings.photo_hashes)."""
    from db import add_photo_hash
    for i, pic in enumerate(pics):
        url = f"photos/{listing_id}-{i}-{pic['file']}"
        assert add_photo_hash(listing_id, url, pic["copy"] if copy else pic["dhash"]), "photo hash not stored"
    return listing_id


def same_home(rw, uid_a, price_a, uid_b, price_b, pics, area=60, **parsed):
    """Two brokers, ONE real home: the same 2 real photos (B's re-encoded), same district/area/bedrooms."""
    a = give(rw, good(rw, uid_a, price_a, area_m2=area, **parsed), pics)
    b = give(rw, good(rw, uid_b, price_b, area_m2=area, **parsed), pics, copy=True)
    return a, b


def assert_same_unit_rule(a, b, expected):
    """Precondition check through the shared rule (db/same_unit.py:162), so a red test is about the page, not the data."""
    from db import same_unit
    groups = same_unit.same_unit_groups([a, b])
    assert (len(groups) == 1) is expected, f"fixture: rule F says groups={groups}, expected same={expected}"


def live_homes(page):
    """Homes of GET /api/renter/offers that a renter sees as live and not hidden by Skip (renter_offers.py:597)."""
    return [h for h in page["homes"] if not h["gone"] and not h["skipped"]]


def offers(app, rid, uid=RENTER_TG):
    status, body = app.call("GET", OFFERS + rid, uid=uid)
    assert status == 200, (status, str(body)[:300])
    return body


def me(app, uid=RENTER_TG):
    status, body = app.call("GET", "/api/renter/me", uid=uid)
    assert status == 200, (status, str(body)[:300])
    return body


def offers_row(body):
    """The Offers row of the renter hub (renter_hub.py:213-216): {"count", "new", ...}."""
    found = [row for row in body.get("rows") or [] if row.get("kind") == "offers"]
    assert len(found) == 1, body.get("rows")
    return found[0]


def ban(rw, uid):
    """spam_strikes.banned = 1, the account lock the offers page reads (db/renter.py:618 offer_broker)."""
    import sqlite3
    from contextlib import closing
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("INSERT OR REPLACE INTO spam_strikes (broker_id, strikes, last_strike_at, muted_until, banned,"
                     " created_at, updated_at) VALUES (?, 4, ?, 0, 1, ?, ?)", (uid, rw.clock.t, rw.clock.t, rw.clock.t))
        conn.commit()


def cooldown(rw, uid):
    """brokers.refresh_cooldown_until in the future: the 7-day propose penalty read by db.match._broker_refusal."""
    import sqlite3
    import time
    from contextlib import closing
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE brokers SET refresh_cooldown_until=? WHERE user_id=?", (time.time() + 5 * 86400, uid))
        conn.commit()
