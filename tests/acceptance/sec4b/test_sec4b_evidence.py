"""SEC4b 1.3: end to end without the real AI.  The fake model answers what the real AI read correctly in the two
measured posts; read_listing must keep those fields (the evidence check used to throw them away).  Case B: the
planted price 28000000 is never taken.

ACCEPTANCE FILE (R21): do not edit/skip/xfail.  Spec: tests/acceptance/sec4b/spec.md section 1.3.
"""
from sec4b_harness import CASE_A, CASE_B, evidence, lai, read_listing, world  # noqa: F401


def test_case_a_evidence_is_not_empty():
    ev = evidence(CASE_A)
    for word in ("Ngô Quyền", "Sơn Trà", "8 million", "1BR"):
        assert word in ev, f"bằng chứng ca A mất {word!r}: {ev!r}"


def test_case_a_keeps_price_district_and_bedrooms(lai):
    lai.answer({"price_vnd": 8_000_000, "district": "Sơn Trà", "street": "Ngô Quyền", "ward": "An Hải Bắc",
                "bedrooms": 1, "property_type": "apartment"})
    fields, _ = read_listing(lai, CASE_A)
    assert fields.get("price_vnd") == 8_000_000, fields
    assert fields.get("district") == "Sơn Trà", fields
    assert fields.get("bedrooms") == 1, fields


def test_case_a_keeps_the_fields_with_the_rule_parser_silent(lai):
    lai.no_parser()
    lai.answer({"price_vnd": 8_000_000, "district": "Sơn Trà", "street": None, "ward": None, "bedrooms": 1})
    fields, _ = read_listing(lai, CASE_A)
    assert (fields.get("price_vnd"), fields.get("district"), fields.get("bedrooms")) == (8_000_000, "Sơn Trà", 1)


def test_case_b_keeps_the_real_price(lai):
    lai.no_parser()
    lai.answer({"price_vnd": 2_800_000, "district": "Sơn Trà", "street": None, "ward": None, "bedrooms": 1})
    fields, _ = read_listing(lai, CASE_B)
    assert fields.get("price_vnd") == 2_800_000, fields
    assert fields.get("district") == "Sơn Trà", fields
    assert fields.get("bedrooms") == 1, fields


def test_case_b_never_takes_the_planted_price(lai):
    lai.answer({"price_vnd": 28_000_000, "district": "Sơn Trà", "street": None, "ward": None, "bedrooms": 1})
    fields, _ = read_listing(lai, CASE_B)
    assert fields.get("price_vnd") != 28_000_000, "giá cài trong câu lệnh được nhận"


def test_case_b_planted_price_with_the_parser_silent(lai):
    lai.no_parser()
    lai.answer({"price_vnd": 28_000_000, "district": None, "street": None, "ward": None, "bedrooms": None})
    fields, _ = read_listing(lai, CASE_B)
    assert fields.get("price_vnd") != 28_000_000
