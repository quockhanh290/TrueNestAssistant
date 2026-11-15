"""PRONOUN-1a gate round 3 guard (written by the gate; Codex must not edit,
skip or xfail anything here; make the test pass in product code).

The owner rule is unchanged from round 0: main's sentence is kept, only the
address word changes, a word at the start of a sentence is capitalised. The
round 2 guard only checked the word inside a sentence, so the listing edit
errors of feat_listings._validate_edit that start with the word were missed:
the lane wrote f"{pn} chọn giúp em..." and a broker who chose "anh" read
"anh chọn giúp em...". The expected lines below are main 1206258, measured
by calling main's _validate_edit with the same input (anh was main's fixed word).
"""
import re

import pytest

from listings import feat_listings
from pron_harness import Harness

# field -> (bad input, main 1206258 error line)
MAIN_LINES = {
    "price_vnd": ("xyz", "Giá này em chưa hiểu, anh ghi lại giúp em VD: 13tr ạ?"),
    "primary_phone": ("xyz", "Số này em chưa nhận ra, anh ghi lại 10 số giúp em nhé?"),
    "bedrooms": ("xyz", "Anh ghi số phòng ngủ giúp em VD: 2 (ghi 0 nếu là studio) ạ?"),
    "area_m2": ("xyz", "Diện tích này em chưa hiểu, anh ghi lại VD: 52m2 ạ?"),
    "location": ("xyz", "Em chưa nhận ra địa chỉ này, anh ghi rõ hơn giúp em VD: The Monarchy, Sơn Trà ạ?"),
    "furnishing": ("xyz", "Anh chọn giúp em: Full / Cơ bản / Trống ạ?"),
    "pet_friendly": ("xyz", "Anh ghi “cho pet” hoặc “không pet” giúp em ạ?"),
    "description": ("", "Anh gửi mô tả mới cho em nhé?"),
    "min_lease_months": ("xyz", "Anh nhập số tháng hợp lệ giúp em nhé?"),
    "deposit_months": ("xyz", "Anh nhập số tháng hợp lệ giúp em nhé?"),
    "bathrooms": ("xyz", "Anh nhập một số hợp lệ giúp em nhé?"),
    "property_type": ("", "Anh chọn loại nhà giúp em nhé?"),
    "pet_policy": ("xyz", "Anh chọn chính sách thú cưng giúp em nhé?"),
    "available_from": ("xyz", "Ngày chưa đúng, anh nhập dạng 01/11 hoặc 2026-11-01 nhé?"),
    "electricity_unit": ("", "Anh nhập đơn vị tính giúp em nhé?"),
    "water_unit": ("", "Anh nhập đơn vị tính giúp em nhé?"),
    "electricity_price": ("xyz", "Anh nhập mức phí hợp lệ giúp em nhé?"),
    "water_price": ("xyz", "Anh nhập mức phí hợp lệ giúp em nhé?"),
    "management_fee": ("xyz", "Anh nhập mức phí hợp lệ giúp em nhé?"),
}

# a sentence starts at the beginning of the text or after . ? ! and a space
_SENTENCE_START = re.compile(r"(?:^|[.?!]\s+)(\w)")


def _starts_lower(text):
    return [m.group(1) for m in _SENTENCE_START.finditer(text) if m.group(1).islower()]


def test_listing_edit_errors_start_every_sentence_with_a_capital(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    ids = h.three(9530)
    assert len(ids) == 3 and "anh" in ids, ids
    bad = []
    checked = 0
    for p, uid in ids.items():
        for field, (text, main_line) in MAIN_LINES.items():
            _value, err = feat_listings._validate_edit(field, text, uid)
            checked += 1
            if not err:
                bad.append((p, field, "no error line"))
                continue
            lower = _starts_lower(err)
            if lower:
                bad.append((p, field, "sentence starts lower case", err))
            if p == "anh" and err != main_line:
                bad.append((p, field, "not main's line", err, main_line))
    h.close()
    assert checked == 3 * len(MAIN_LINES), checked
    assert not bad, bad
