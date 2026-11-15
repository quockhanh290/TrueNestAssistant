"""PET-Q7 acceptance: must-stay-empty probes for the four new pet readings (R17).

Written by the gate (round 0). Codex must not edit this file (R21).
Synthetic phrases only. Each text carries a word the new rules look at (fee, charge,
surcharge, phí, phụ thu, a + before a number, considered, friend ly, accept small)
but no pet policy, so it must read empty. The first line is a must-read so the test is
red until the lane lands (on 2d7f582 and on the REQSPECS-CLEAN reference alike).
"""
import pytest

from intake import parser

MUST_STAY_EMPTY = [
    # fee words with no pet word, or a pet word with no fee for it
    "management fee 300k", "agent fee: none", "cleaning fee 200,000/month",
    "phí quản lý 200k/tháng", "phụ thu điện 3.5k/số", "EV charging fee not included",
    "parking: +100k/month", "phí gửi xe 150k", "fee for cleaning 100k",
    "surcharge for extra person 200k", "pets +0905123456", "thú cưng: 0905123456",
    "pet: +84 905 123 456", "pet feeder included", "management fee 300k, pets",
    "pet shop nearby", "phí thu gom rác 30k",
    # considered with no pet word before it
    "all offers considered", "location considered prime", "short stays considered",
    "short stays considered, pets",
    # friend ly with no pet word
    "friend ly staff", "friend ly neighbours", "student friend ly",
    # accept small with no pet word after it
    "accept small deposit", "accept small groups", "accept small families",
    "small kitchen", "small balcony, clean room",
    # owner answers 23/10 (round 0b): cut-off forms, misspelling, asterisks, deposit,
    # consider / xem xét, with no pet policy
    "fr 1/11", "available fr today", "friendl staff", "đường Thanh Thiện, gần chợ",
    "thanh thien street", "**hot deal**", "**pets**", "**Gym, pool, pets**",
    "deposit 1 month", "deposit 1 month, pets", "gym, pool, pets\nDeposit 1 month",
    "cọc 1 tháng", "cọc 2 tháng, thú cưng", "no deposit fee", "consider this studio",
    "consider long stays", "xem xét hợp đồng 6 tháng", "small, clean room",
]


def test_pq7_no_policy_texts_stay_empty():
    assert parser.parse_pet("pets considered")[0] == "ask"  # PINNED: red on 2d7f582 and on the REQSPECS reference
    wrong = {t: parser.parse_pet(t)[0] for t in MUST_STAY_EMPTY if parser.parse_pet(t)[0] is not None}
    assert wrong == {}
    for t in MUST_STAY_EMPTY:
        # parser.py:593-597 writes pet_policy only when parse_pet returns a value.
        assert "pet_policy" not in parser.parse_listing(t)["fields"], t
