"""Approved changes to the frozen parse_listing hashes (tests/fixtures/parsea_frozen.json), one post at a time.

Used by test_r1_other_parse_fields_unchanged_on_holdout in test_parsea_acceptance.py and test_parseb_acceptance.py.
Each entry names the decision that changed the post.  Only the named field may differ; every other field, confidence
and the missing list must still hash to the frozen value.  Do not widen this to "any learned field".

STREETGATE (Khanh approved 29/11, memory project-matchfix1-29-11: ON by default, RULE_LEARNED_STREETS=0 turns it off):
a post that names no district takes its street's district from the learned street table
(data/street_district_learned.json).  parse_listing marks such a field in result["learned"].
Measured 29/11 (LO2RED): with RULE_LEARNED_STREETS=0 all 13 posts below hash to the frozen value again.
"""

# post id -> (decision, field, value the learned table gives, street it was read from)
APPROVED = {
    "DaNangRentAFlat:14333835404615493": ("STREETGATE", "district", "Sơn Trà", "Bùi Thị Xuân"),
    "grp:28760427003610834": ("STREETGATE", "district", "Hải Châu", "Lưu Quý Kỳ"),
    "grp:28668783059441896": ("STREETGATE", "district", "Sơn Trà", "Bùi Thị Xuân"),
    "grp:28523153400671530": ("STREETGATE", "district", "Sơn Trà", "Đường Mỹ Khê 1"),
    "grp:28687991907521011": ("STREETGATE", "district", "Thanh Khê", "Huỳnh Ngọc Huệ"),
    "grp:28701417706178431": ("STREETGATE", "district", "Hải Châu", "Bạch Đằng"),
    "grp:28657898843863651": ("STREETGATE", "district", "Sơn Trà", "Phạm Văn Đồng"),
    "grp:28693131953673673": ("STREETGATE", "district", "Thanh Khê", "Huỳnh Ngọc Huệ"),
    "grp:28507108945609309": ("STREETGATE", "district", "Liên Chiểu", "Đường Lê Văn Sĩ"),
    "grp:28687638734222995": ("STREETGATE", "district", "Ngũ Hành Sơn", "Đường Nguyễn Xiển"),
    "grp:28536987469288123": ("STREETGATE", "district", "Ngũ Hành Sơn", "Đường Vũ Mộng Nguyên"),
    "grp:28676733771980158": ("STREETGATE", "district", "Ngũ Hành Sơn", "Hải Triều"),
    "grp:28670546142598921": ("STREETGATE", "district", "Hải Châu", "Trưng Nữ Vương"),
}

# MGFIX(6) dfd04d9d: a written "<Capitalised words> Tower" is read as the building name.  Khanh duyệt 15/12, MGFIX(6) dfd04d9d:
# one post, one field.  Measured 15/12: with the rule off the post hashes to the frozen value again; nothing else changes.
APPROVED_BUILDING = {
    "grp:28585599297760273": ("MGFIX6", "building_name", "Sam Tower"),
}


def frozen_view(pid, result, excluded):
    """(fields, confidence, missing) as the frozen hash saw them.  For an APPROVED post the learned field must be
    exactly the approved value, marked learned, read from the approved street; it is then put back to "not stated"
    (absent from fields and confidence, present in missing) so the rest is still checked against the frozen hash."""
    fields = {k: v for k, v in result["fields"].items() if k not in excluded}
    conf = {k: v for k, v in result.get("confidence", {}).items() if k not in excluded}
    missing = [x for x in result.get("missing", []) if x not in excluded]
    if pid in APPROVED_BUILDING:
        _decision, field, value = APPROVED_BUILDING[pid]
        if fields.get(field) != value:
            return None  # not the approved change: the caller reports the post as changed
        fields.pop(field)
        conf.pop(field, None)
    if pid in APPROVED:
        _decision, field, value, street = APPROVED[pid]
        if (fields.get(field) != value or field not in (result.get("learned") or ())
                or fields.get("street") != street or field in missing):
            return None  # not the approved change: the caller reports the post as changed
        fields.pop(field)
        conf.pop(field, None)
        missing.append(field)
    return fields, conf, sorted(missing)
