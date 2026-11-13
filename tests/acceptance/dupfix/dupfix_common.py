"""Shared helpers for the DUPFIX acceptance tests (Opus, round 0, 12/11/2026).

Spec: .coord/dupfix/spec.md. ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or xfail anything in
this folder; make the tests pass in product code. If a test looks wrong, stop and report file:line and the reason.
Every test gets a fresh temporary SQLite file (never broker_bot.db). Never import this file outside pytest.
"""
import itertools
import os

from core import config
import db

BROKER = 7401

# 64-bit photo hashes, every pair >= 16 bits apart (the rule treats <= 5 as the same photo).
H = {
    "a": "0f0f0f0f0f0f0f0f", "b": "00ff00ff00ff00ff", "c": "3c3c3c3c3c3c3c3c",
    "d": "5a5a5a5a5a5a5a5a", "e": "6699669966996699", "f": "a5a5a5a5a5a5a5a5",
    "g": "0ff00ff00ff00ff0", "k": "f00ff00ff00ff00f", "m": "33cc33cc33cc33cc",
    "n": "cc33cc33cc33cc33", "p": "55aa55aa55aa55aa", "q": "aa55aa55aa55aa55",
}
assert all(bin(int(x, 16) ^ int(y, 16)).count("1") >= 16
           for x, y in itertools.combinations(H.values(), 2))

FULL = {"district": "Sơn Trà", "street": "Đường Hồ Nghinh", "bedrooms": 2, "price_vnd": 12_000_000,
        "property_type": "apartment"}

_SEQ = itertools.count(1)


def fresh_db(monkeypatch, tmp_path):
    path = os.path.join(str(tmp_path), "dupfix_acceptance.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setenv("BOT_DB_PATH", path)
    db.init_db()
    return path


def add(photos=(), uid=BROKER, status="submitted", drop=(), **over):
    """One listing with its own text (never the same text as another) and the given photo hashes.
    ``photos`` items are a hash, or a (dHash, pHash) pair."""
    parsed = dict(FULL)
    parsed.update(over)
    for key in drop:
        parsed.pop(key, None)
    parsed = {k: v for k, v in parsed.items() if v is not None}
    n = next(_SEQ)
    lid = db.create_listing(uid, status=status, parsed=parsed,
                            raw_text=f"DUPFIX fixture R{n} " + "x" * 40,  # no street, price or rooms for the parser
                            photo_file_ids=[f"df{n}_{i}" for i in range(max(1, len(photos)))])
    for i, item in enumerate(photos):
        dh, ph = (item if isinstance(item, (tuple, list)) else (item, None))
        db.add_photo_hash(lid, f"https://example.com/dupfix/{n}/{i}.jpg", dh, ph)
    return lid


def groups(lid):
    row = db.get_listing(lid)
    dh = dict(row.get("photo_hashes") or {})
    ph = dict(row.get("photo_phashes") or {})
    out = []
    for key in dict.fromkeys(list(dh) + list(ph)):
        g = tuple(v for v in (dh.get(key), ph.get(key)) if v)
        if g:
            out.append(g)
    return out


def ask(lid, uid=BROKER):
    """The ONE rule, called the way review_queue._find_match calls it (hashes per photo)."""
    row = db.get_listing(lid)
    return db.find_duplicate_listing(uid, parsed=row.get("parsed") or {}, raw_text=row.get("raw_text") or "",
                                     photo_hashes=groups(lid), exclude_id=lid)


def named(result):
    """Every listing id the rule names (the match and, for fields, its candidates)."""
    if not result:
        return set()
    return {result["id"]} | {c["id"] for c in (result.get("candidates") or [])}
