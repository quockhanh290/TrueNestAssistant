"""DESCFIX2 §D1 addendum (owner 09/11): the contact filter cut too much when the unit's description follows the
contact heading with no separator ("Contact Us: ½-month deposit required Electricity paid by meter ..." in holdout-5
#55; "Contact: Mr Nam 0905 123 456 Fully furnished, pool, gym"). filtered_source must drop only the contact pieces
(contact word, phone, name, link, @handle, app names) and keep the describing words after them. The no-leak rule
on the 120 seen posts stays (../descfix/test_descfix_d1_filter.py and test_descfix2_prompt_and_leaks.py)."""
import re

import pytest

from descfix2_harness import TODO, leaks, load_holdout5, need

ITEMS = load_holdout5()


def filtered(raw):
    return need("db.rawdesc", "filtered_source")(raw)


CASES = [
    ("contact_mr_phone_then_features", "Contact: Mr Nam 0905 123 456 Fully furnished, pool, gym",
     ["Fully furnished", "pool", "gym"], ["nam"]),
    ("lien_he_chi_phone_then_features",
     "Liên hệ: chị Hoa 0905 123 456 Nội thất đầy đủ, có hồ bơi, gym và ban công rộng",
     ["Nội thất đầy đủ", "hồ bơi", "ban công rộng"], ["hoa", "liên hệ"]),
    ("contact_us_zalo_then_features",
     "Contact us: Zalo 0905 123 456 Brand new studio with a big balcony and a washing machine",
     ["Brand new studio with a big balcony and a washing machine"], ["contact"]),
]


@pytest.mark.xfail(strict=True, reason=TODO)
@pytest.mark.parametrize("name,raw,keep,gone", CASES, ids=[c[0] for c in CASES])
def test_features_after_a_contact_heading_are_kept(name, raw, keep, gone):
    text = filtered(raw)
    missing = [k for k in keep if k not in text]
    assert missing == [], (missing, text)
    assert not leaks(text, raw), leaks(text, raw)
    words = " " + " ".join(re.findall(r"\w+", text.casefold())) + " "
    assert [g for g in gone if f" {g} " in words] == [], text


@pytest.mark.xfail(strict=True, reason=TODO)
def test_55_terms_after_contact_us_are_kept():
    raw = ITEMS[55]["raw_text"]
    text = filtered(raw)
    for k in ("deposit required", "Electricity paid by meter", "1-month minimum stay"):
        assert k in text, (k, text[-500:])
    assert not leaks(text, raw), leaks(text, raw)
