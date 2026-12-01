"""DUPUPDATE2-L1: ONE place that judges "are these two listings the same real home?".

Before this module two functions answered the question separately:
- ``find_duplicate_listing`` / ``_DupContext`` (db/listings.py): inside one broker.
- rule F ``same_unit`` (db/same_unit.py): across brokers (kho / renter stock).

``judge_same_home(a, b, *, ctx)`` is the single entry; ``ctx.scope`` picks the scope:
- ``same_broker``  : ctx = ``listings._DupContext``; ``a`` = {"parsed", "raw_text"} of the incoming home,
  ``b`` = the stored listing dict.  Tiers: photo, normalized text, strict fields (UNITREF applies).
  Photo / text -> ``sure``; strict fields only -> ``maybe`` (the broker is always asked, never auto-merged).
- ``cross_broker`` : ctx = ``same_unit.Snapshot``; ``a``, ``b`` = ``same_unit._Listing``.
  >= 2 shared photos, or 1 shared photo + district + bedrooms + area <= 10% -> ``sure``.
  One shared photo that fails the extra rule -> ``maybe`` (stock only merges ``sure``).
  Same broker, same id or no counted photo -> ``different``.

Shared core: ONE bit-distance function (``hamming``), the "common photo" test (same_broker: a photo near a photo
of >= 3 OTHER homes; cross_broker: near photos of >= 3 different BROKERS) and the photo rule with bedrooms.

Late-fusion hook: ``ctx.fusion_score`` (default None).  Only a ``maybe`` verdict could ever consult it; None keeps
``maybe``.  Not implemented in L1 (no behaviour change).

L1 moves code only: every caller decides exactly as before (gate: tests/acceptance/dupupdate2/test_l1_equiv.py).
"""
from typing import NamedTuple

HAMMING_MAX = 5
COMMON_HOMES = 3        # same_broker: a photo on >= 3 other homes is not evidence
COMMON_BROKERS = 3      # cross_broker: a photo held by >= 3 brokers is not evidence
SAME_BROKER = "same_broker"
CROSS_BROKER = "cross_broker"

SURE, MAYBE, DIFFERENT = "sure", "maybe", "different"


class Verdict(NamedTuple):
    label: str
    score: int = 0
    reasons: tuple = ()

    @property
    def match_by(self):
        """"photo" / "text" / "fields" for a same_broker verdict, else None."""
        return self.reasons[0].split(":")[0] if self.reasons else None


_NO = Verdict(DIFFERENT, 0, ())


# ---- shared core: bits -----------------------------------------------------------------------------------------

def hamming(x, y):
    """The ONE bit-distance function (64-bit hashes as ints)."""
    return (x ^ y).bit_count()


def near(x, y):
    return hamming(x, y) <= HAMMING_MAX


def hamming_hex(h1, h2):
    """Hamming distance between two hex dhashes; 64 when either is not hex."""
    try:
        return hamming(int(h1, 16), int(h2, 16))
    except (TypeError, ValueError):
        return 64


def is_hex(code):
    try:
        int(code, 16)
        return True
    except (TypeError, ValueError):
        return False


def flat_hash(code):
    """DUPFIX L3b: a one-colour picture hashes to <= 8 or >= 56 one-bits."""
    try:
        ones = bin(int(code, 16)).count("1")
    except (TypeError, ValueError):
        return False
    return ones <= 8 or ones >= 56


def is_common_same_broker(code, owner_id, flat_codes, same_home=None):
    """Flat picture, or near a photo of >= COMMON_HOMES OTHER homes of the broker.
    ``flat_codes`` = [(owner listing id, int hash)].
    SMALLFIX2: ``same_home(id_a, id_b)`` (optional) says two listing rows are one real home; reposts of the
    owner's own home then do not count, and several rows of one other home count once."""
    result = flat_hash(code)
    if not result and is_hex(code):
        x = int(code, 16)
        owners = {oid for oid, y in flat_codes if oid != owner_id and hamming(x, y) <= HAMMING_MAX}
        if same_home is not None:
            homes = []
            for oid in sorted(owners):
                if same_home(oid, owner_id):
                    continue
                if not any(same_home(oid, other) for other in homes):
                    homes.append(oid)
            owners = homes
        result = len(owners) >= COMMON_HOMES
    return result


def common_cross_broker(brokers_near):
    """``brokers_near`` = the set of brokers holding a photo near this one."""
    return len(brokers_near) >= COMMON_BROKERS


# ---- same_broker -----------------------------------------------------------------------------------------------

def photo_score(ctx, parsed, old):
    """Photos of the incoming home that match a photo of ``old``; 0 = no photo match, or the match is refused by
    the bedrooms / clashing-fields rules (DUPFIX2 L5, real channel run 06/11)."""
    from . import listings as _L
    stored = ctx.stored_codes(old)
    count = sum(1 for group in ctx.usable_groups
                if any(hamming_hex(new, previous) <= HAMMING_MAX
                       and not ctx.is_common(previous, old["id"])
                       for new in group for previous in stored))
    if not count:
        return 0
    if _L._bedrooms_differ(parsed or {}, _L._old_parsed(old)):
        return 0
    # DUPFIX3 (20/11): a clash of places or of building names cancels a single shared photo even when the
    # incoming post has only one photo; two homes in different named buildings never match by photo.
    if _L._buildings_differ((parsed or {}).get("building_name"), _L._old_parsed(old).get("building_name")):
        return 0
    if count == 1 and _L._fields_contradict(parsed or {}, _L._old_parsed(old)):
        return 0
    return count


def _judge_same_broker(a, b, ctx, tiers):
    from . import listings as _L
    from .paste_drafts import _normal_intake_text
    parsed = (a or {}).get("parsed") or {}
    raw_text = (a or {}).get("raw_text") or ""
    old = b
    verdict = _NO
    count = ctx.photo_score(parsed, old) if "photo" in tiers else 0
    if count:
        verdict = Verdict(SURE, count, ("photo:%d" % count,))
    else:
        wanted_text = _normal_intake_text(raw_text) if "text" in tiers else None
        if wanted_text and _normal_intake_text(old.get("raw_text")) == wanted_text:
            verdict = Verdict(SURE, 1, ("text",))
        elif "fields" in tiers:
            # L1: both sides have photo codes and no photo is near -> the fields rule is not used.
            # L2: it only runs when a side has no codes.
            if not (ctx.new_has_codes and ctx.stored_codes(old)) \
                    and _L._strict_fields_match(parsed, old):
                verdict = Verdict(MAYBE, 1, ("fields",))
    # UNITREF: both texts name a different unit code / floor -> not the same home.
    if verdict.label != DIFFERENT and _L._refs_conflict(raw_text, old.get("raw_text")):
        return _NO
    return verdict


# ---- cross_broker ----------------------------------------------------------------------------------------------

def _judge_cross_broker(a, b, ctx):
    if a is None or b is None or a.id == b.id:
        return _NO
    # Decision 72 is pair-local and applies before either photo branch.  A
    # missing value is deliberately left to the caller (the kho candidate
    # filter); studio is already normalised to zero by same_unit._Listing.
    if a.bedrooms is not None and b.bedrooms is not None and a.bedrooms != b.bedrooms:
        return _NO
    if a.broker == b.broker:
        return _judge_kho_same_broker(a, b, ctx)
    ha, hb = ctx.counted(a), ctx.counted(b)
    shared = min(sum(1 for x in ha if any(near(x, y) for y in hb)),
                 sum(1 for y in hb if any(near(y, x) for x in ha))) if ha and hb else 0
    if shared >= 2:
        return Verdict(SURE, shared, ("photo:%d" % shared,))
    whole = _judge_photo_set(a, b)
    if whole is not None:
        return whole
    if shared < 1:
        return _NO
    maybe = Verdict(MAYBE, 1, ("photo:1",))
    if not a.district or a.district != b.district:
        return maybe
    if a.bedrooms is None or a.bedrooms != b.bedrooms:
        return maybe
    if not a.area or not b.area or a.area <= 0 or b.area <= 0:
        return maybe
    if abs(a.area - b.area) * 10 <= min(a.area, b.area):
        return Verdict(SURE, 1, ("photo:1", "district", "bedrooms", "area"))
    return maybe


def _judge_photo_set(a, b):
    """COMMON-SET (23/11): two listings that share nearly their whole photo set are one home even when those
    photos are held by >= COMMON_BROKERS brokers.  Counted over ALL non-flat photos (common ones included).
    Rule: shared >= 3 and 3*shared >= 2*min(set sizes); a different district or an area apart by > 10%
    (both known) vetoes.  Returns a SURE verdict or None."""
    ha = [x for x in a.hashes if not flat_hash("%016x" % x)]
    hb = [x for x in b.hashes if not flat_hash("%016x" % x)]
    if not ha or not hb:
        return None
    shared = min(sum(1 for x in ha if any(near(x, y) for y in hb)),
                 sum(1 for y in hb if any(near(y, x) for x in ha)))
    if shared < 3 or 3 * shared < 2 * min(len(ha), len(hb)):
        return None
    if a.district and b.district and a.district != b.district:
        return None
    if a.area and b.area and a.area > 0 and b.area > 0 and (
            abs(a.area - b.area) * 10 > min(a.area, b.area)):
        return None
    return Verdict(SURE, shared, ("photo-set:%d" % shared, "photos:%d/%d" % (len(ha), len(hb))))


def _judge_kho_same_broker(a, b, ctx):
    """Decisions 66/67/73: the kho-only rule for copies of one broker."""
    from . import listings as _L
    if _L._buildings_differ(a.building_name, b.building_name):
        return _NO
    if _L._refs_conflict(a.raw_text, b.raw_text):
        return _NO

    # From two photos onward COMMON_HOMES is intentionally ignored, while
    # flat/one-colour pictures remain unusable.  The score is the smaller of
    # the two directional match counts.
    ha = [x for x in a.hashes if not flat_hash("%016x" % x)]
    hb = [x for x in b.hashes if not flat_hash("%016x" % x)]
    shared = min(sum(1 for x in ha if any(near(x, y) for y in hb)),
                 sum(1 for y in hb if any(near(y, x) for x in ha)))
    if shared >= 2:
        return Verdict(SURE, shared, ("photo:%d" % shared,))
    if shared != 1:
        return _NO

    # Exactly one photo keeps the old same-broker common-home guard and is an
    # admin question, never an automatic merge.
    ca = ctx.same_broker_counted(a)
    cb = ctx.same_broker_counted(b)
    one = min(sum(1 for x in ca if any(near(x, y) for y in cb)),
              sum(1 for y in cb if any(near(y, x) for x in ca)))
    return Verdict(MAYBE, 1, ("photo:1",)) if one == 1 else _NO


def judge_same_home(a, b, *, ctx, tiers=("photo", "text", "fields")):
    """Are ``a`` and ``b`` the same real home?  See the module docstring for the two scopes.
    ``tiers`` (same_broker only) lets ``find_duplicate_listing`` run one tier at a time; the default is the
    full pair rule.  ``ctx.fusion_score`` is the late-fusion hook (not used in L1: ``maybe`` stays ``maybe``)."""
    if ctx.scope == CROSS_BROKER:
        return _judge_cross_broker(a, b, ctx)
    return _judge_same_broker(a, b, ctx, tiers)
