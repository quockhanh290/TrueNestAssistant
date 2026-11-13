"""PET-Q7 acceptance: the four owner rules of 23/10 on the shared pet reader.

Written by the gate (round 0). Codex must not edit this file (R21).
Synthetic phrases only (shapes measured on the RentInDanang posts, no post text).

Owner rules (Khanh, 23/10, Q7 of REQSPECS-CLEAN):
  a. a pet fee line ("pet fee", "phí thú cưng", "pets: +300k/month") reads allowed;
  b. "pets considered" reads ask;
  c. the split spelling "pet friend ly" reads allowed;
  d. "accept small" (pets) reads small_only.

Each test holds the must-read phrases of one rule and the guards of that rule (R17).
Every test is red on 2d7f582 (the bare-word fallback at parser.py:316-319 reads most
must-reads allowed, and the guards catch that) and red on the REQSPECS-CLEAN gate
reference (it reads the must-reads empty, see _spec_reqspecs_clean.md Q7).
"""
import pytest

from intake import parser

CODES = {"allowed", "not_allowed", "small_only", "ask"}


def _wrong(table):
    """Return {text: (got, expected)} for every row whose reading differs."""
    out = {}
    for text, expected in table:
        got = parser.parse_pet(text)[0]
        if got != expected:
            out[text] = (got, expected)
    return out


# a. Pet fee. On 2d7f582 the must-reads read allowed only through the bare-word
# fallback (parser.py:316-319), so the guards below make the test red there.
FEE_READ = [
    ("Pet fee: 200,000 VND/pet", "allowed"),
    ("pets: +300k/month", "allowed"),
    ("Pet: +300.000đ/tháng", "allowed"),
    ("note: pet +500.000", "allowed"),
    ("cat friendly option: +200,000 VND/month pet fee", "allowed"),
    ("phí thú cưng 200k/tháng", "allowed"),
    ("phụ thu thú cưng 300k", "allowed"),
    ("thú cưng: +200k/tháng", "allowed"),
    ("Pets: **+300,000 VND/month**", "allowed"),
    ("dog fee 150k", "allowed"),
]
FEE_GUARD = [
    # A negation still wins over a fee line (must-not-happen 1 of REQSPECS-CLEAN).
    ("No pets, so no pet fee", "not_allowed"),
    ("không nhận thú cưng, phí quản lý 200k", "not_allowed"),
    # A phone number after a pet word is not money.
    ("pets +0905123456", None),
    ("pet: +84 905 123 456", None),
    # A fee about something else next to a bare pet word gives no policy.
    ("management fee 300k, pets", None),
    ("pet feeder included", None),
    # The more specific reading keeps its value.
    ("small pets: +200k/month", "small_only"),
    ("pets welcome: +200,000 VND/pet", "allowed"),
]


def test_pq7_pet_fee_reads_allowed():
    assert _wrong(FEE_READ + FEE_GUARD) == {}  # PINNED: red on 2d7f582 and on the REQSPECS reference
    # parser.py:593-597 copies the parse_pet value into fields.pet_policy.
    assert parser.parse_listing("Cho thuê studio Sơn Trà 8tr. Pet fee: 200,000 VND/pet")["fields"].get("pet_policy") == "allowed"


# b. Pets considered.
CONSIDERED_READ = [
    ("pets considered", "ask"),
    ("Pets may be considered for clean tenants", "ask"),
    ("pets can be considered", "ask"),
    ("pets will be considered case by case", "ask"),
]
CONSIDERED_GUARD = [
    # small_only reads today for these (5 RentInDanang posts) and keeps reading so.
    ("small pets considered", "small_only"),
    ("small pets may be considered", "small_only"),
    ("all offers considered", None),
    ("short stays considered, pets", None),
    ("pets on request", "ask"),
]


def test_pq7_pets_considered_reads_ask():
    assert _wrong(CONSIDERED_READ + CONSIDERED_GUARD) == {}  # PINNED: red on 2d7f582 and on the REQSPECS reference
    # A negated "considered" never reads as a yes or a maybe (empty or not_allowed both fine).
    assert parser.parse_pet("pets not considered")[0] in (None, "not_allowed")
    assert parser.parse_listing("Cho thuê 1PN Hải Châu 9tr, pets considered")["fields"].get("pet_policy") == "ask"


# c. Split spelling "pet friend ly" (4 RentInDanang posts). "pet friendl" and
# "pet fr" are NOT covered by the owner rule and are not pinned here.
FRIEND_LY_READ = [
    ("pet friend ly 🐶", "allowed"),
    ("PET FRIEND LY", "allowed"),
    ("pet-friend ly", "allowed"),
    ("pets friend ly apartment", "allowed"),
]
FRIEND_LY_GUARD = [
    ("not pet friend ly", "not_allowed"),
    ("friend ly staff", None),
    ("pet friendly", "allowed"),
]


def test_pq7_pet_friend_ly_reads_allowed():
    assert _wrong(FRIEND_LY_READ + FRIEND_LY_GUARD) == {}  # PINNED: red on 2d7f582 and on the REQSPECS reference
    assert parser.parse_listing("Cho thuê 1PN Hải Châu 18tr - pet friend ly")["fields"].get("pet_policy") == "allowed"


# d. Accept small (pets).
SMALL_READ = [
    ("accept small, clean pets", "small_only"),
    ("accepts small and quiet pets", "small_only"),
    ("accept small dogs", "small_only"),
    # The more specific clause wins, as "pet friendly, small pets ok" does today.
    ("pet-friendly (accepts small, clean pets)", "small_only"),
]
SMALL_GUARD = [
    ("accept small groups, pets ok", "allowed"),
    ("small kitchen, pets allowed", "allowed"),
    ("accept small deposit", None),
    ("accept small families", None),
    ("no pets, accept small families", "not_allowed"),
]


def test_pq7_accept_small_reads_small_only():
    assert _wrong(SMALL_READ + SMALL_GUARD) == {}  # PINNED: red on 2d7f582 and on the REQSPECS reference
    assert parser.parse_listing("Cho thuê 1PN An Thượng 16tr. accept small, clean pets")["fields"].get("pet_policy") == "small_only"


def test_pq7_values_stay_inside_owner_codes():
    # Owner decision 19/10: allowed, not_allowed, small_only, ask; nothing else.
    texts = [t for t, _ in FEE_READ + CONSIDERED_READ + FRIEND_LY_READ + SMALL_READ]
    got = {t: parser.parse_pet(t)[0] for t in texts}
    assert set(got.values()) <= CODES, got  # PINNED: red on the REQSPECS reference (None appears)
    # Red on 2d7f582: those must-reads all read allowed there, never ask or small_only.
    assert {"allowed", "ask", "small_only"} <= set(got.values()), got
