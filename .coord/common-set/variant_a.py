"""Bien the A (chi de DO, khong vao db/): anh do >= COMMON_BROKERS moi gioi giu KHONG coi la chung khi hai tin khop
truong cung (cung quan, cung so PN, dien tich lech <= 10%, ca hai co). Con lai nhu luat cu (khong co nhanh photo-set).

apply(mode): 'before' (luat cu: tat photo-set), 'after' (code hien tai), 'A'.
"""
from db import same_home
from db.same_home import MAYBE, SURE, Verdict, _NO, near

_ORIG = same_home._judge_cross_broker
_ORIG_SET = getattr(same_home, "_judge_photo_set", None)


def hard_match(a, b):
    if not a.district or a.district != b.district:
        return False
    if a.bedrooms is None or a.bedrooms != b.bedrooms:
        return False
    if not a.area or not b.area or a.area <= 0 or b.area <= 0:
        return False
    return abs(a.area - b.area) * 10 <= min(a.area, b.area)


def judge_a(a, b, ctx):
    if a is None or b is None or a.id == b.id:
        return _NO
    if a.bedrooms is not None and b.bedrooms is not None and a.bedrooms != b.bedrooms:
        return _NO
    if a.broker == b.broker:
        return same_home._judge_kho_same_broker(a, b, ctx)
    if hard_match(a, b):
        ha = [x for x in a.hashes if not same_home.flat_hash("%016x" % x)]
        hb = [x for x in b.hashes if not same_home.flat_hash("%016x" % x)]
    else:
        ha, hb = ctx.counted(a), ctx.counted(b)
    if not ha or not hb:
        return _NO
    shared = min(sum(1 for x in ha if any(near(x, y) for y in hb)),
                 sum(1 for y in hb if any(near(y, x) for x in ha)))
    if shared >= 2:
        return Verdict(SURE, shared, ("photo:%d" % shared,))
    if shared < 1:
        return _NO
    maybe = Verdict(MAYBE, 1, ("photo:1",))
    if hard_match(a, b):
        return Verdict(SURE, 1, ("photo:1", "district", "bedrooms", "area"))
    return maybe


def apply(mode):
    if mode == "before":
        same_home._judge_photo_set = lambda a, b: None
        same_home._judge_cross_broker = _ORIG
    elif mode == "after":
        if _ORIG_SET is not None:
            same_home._judge_photo_set = _ORIG_SET
        same_home._judge_cross_broker = _ORIG
    elif mode == "A":
        same_home._judge_photo_set = lambda a, b: None
        same_home._judge_cross_broker = judge_a
    else:
        raise ValueError(mode)
