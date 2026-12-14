"""PHƯƠNG ÁN C (14/12/2026): gộp HIỂN THỊ các tin cùng một bài nhiều loại căn (SPLIT70) ở Quản lý căn.

Dữ liệu không đổi: bài «1PN 7tr / 2PN 9tr / Studio 5tr» vẫn là N tin trong DB (mỗi tin giá, trạng thái, khách, deal,
phí riêng). Khóa nhóm là `parsed.bundle70.siblings` do `intake/bundle70.py` ghi: tin đầu giữ danh sách anh em, mỗi
anh em ghi danh sách còn lại. Module này CHỈ ĐỌC, không ghi gì, không đụng ghép khách / deal / phí.

Nhóm hợp lệ = các tin ĐANG CÓ TRONG TẬP ĐƯA VÀO (cùng môi giới, chưa xóa, qua bộ lọc hiện tại). Anh em đã xóa, thuộc
môi giới khác hoặc bị bộ lọc loại thì không là thành viên; còn dưới 2 thành viên thì không còn là nhóm, tin hiện như
tin một loại.
"""


def _key(row):
    """Order of the types in the post: fewer bedrooms first (studio = 0), then cheaper, then id (ids are opaque
    hashes, so they say nothing about order)."""
    p = (row or {}).get("parsed") or {}
    try:
        bed = float(p.get("bedrooms") or 0)
    except (TypeError, ValueError):
        bed = 0.0
    return (bed, _price(row) or 0.0, str(row.get("id")))


def sibling_ids(row):
    """Ids named by this listing's bundle70 mark (not including itself); [] for a normal listing."""
    mark = ((row or {}).get("parsed") or {}).get("bundle70")
    sibs = mark.get("siblings") if isinstance(mark, dict) else None
    if not isinstance(sibs, (list, tuple)):
        return []
    return [str(s) for s in sibs if s not in (None, "")]


def collapse(rows):
    """rows (any order, newest first for the list) -> [[row, ...], ...]: one entry per normal listing (a list of one)
    or per bundle group (members in id order, which is the order of the types in the post). An entry sits where its
    first member sat. A listing belongs to at most one group; ids named by siblings that are not in ``rows`` are
    ignored."""
    by_id = {str(r["id"]): r for r in rows}
    entries, seen = [], set()
    for row in rows:
        rid = str(row["id"])
        if rid in seen:
            continue
        ids = {rid} | {s for s in sibling_ids(row) if s in by_id}
        members = sorted((by_id[i] for i in ids if i not in seen), key=_key)
        for m in members:
            seen.add(str(m["id"]))
        entries.append(members)
    return entries


def _price(row):
    try:
        v = ((row.get("parsed") or {}).get("price_vnd"))
        return float(v) if v else None
    except (TypeError, ValueError):
        return None


def describe(members):
    """Facts of a group (2+ rows): which row stands for it, how many are still open, the lowest open price.
    rep = the cheapest open type; else the first waiting (draft) one; else the first member (all rented etc.)."""
    from . import listing_rules
    open_rows = [m for m in members if m.get("status") in listing_rules.AVAILABLE_LISTING_STATUSES]
    priced = [m for m in open_rows if _price(m)]
    if priced:
        rep = min(priced, key=_price)
    elif open_rows:
        rep = open_rows[0]
    else:
        waiting = [m for m in members if m.get("status") in listing_rules.WAITING_LISTING_STATUSES]
        rep = (waiting or members)[0]
    return {"rep": rep, "open_n": len(open_rows), "from_price_vnd": _price(rep) if priced else None}


def spec_min(values):
    """MỘT chỗ giữ luật hàng thông số của dòng gộp (phòng ngủ, WC, m²): (số nhỏ nhất, có «+» không).
    «+» khi các loại có số khác nhau; mọi loại bằng nhau thì không «+»; không loại nào có số thì (None, False).
    Luật chính, Khanh chốt 14/12: Studio tính là 0 phòng ngủ, nên nhóm Studio + 1PN + 2PN ra «Studio+»."""
    nums = [v for v in values if isinstance(v, (int, float)) and not isinstance(v, bool)]
    if not nums:
        return None, False
    return min(nums), len(set(nums)) > 1
