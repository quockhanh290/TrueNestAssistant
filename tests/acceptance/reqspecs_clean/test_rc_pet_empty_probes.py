"""REQSPECS-CLEAN acceptance: must-stay-empty probes for the new pet readings (R17).

Written by the gate (round 0). Codex must not edit this file (R21).
Synthetic phrases only. Each text carries a word the new rules look at (no, not,
không, cấm, k, ko, ok, accept, receive, allowed, welcome, small, cho phép, nhận khách,
thân thiện, thương lượng, hỏi chủ nhà) or a word that contains pet / cat / dog
letters, but no pet policy, so it must read empty. All read empty on 4c61fa0.
"""
import pytest

from intake import parser

MUST_STAY_EMPTY = [
    "carpet floor", "trumpet lessons nearby", "competitive price", "petite studio",
    "petrol station 2 min away", "catalogue on request", "category: apartment",
    "hot dog stand nearby", "cathedral view", "no smoking", "no parking", "not furnished",
    "no deposit needed", "allowed 2 people", "ok for couples", "welcome foreigners",
    "accept short term", "small room ok", "kids allowed", "bikes not allowed",
    "do not accept short stays", "not accepted: parties", "cats eye glass door",
    "dogwood street", "receive guests", "get keys at reception",
    "cấm hút thuốc", "không hút thuốc", "không nấu ăn", "cho phép nấu ăn",
    "nhận khách nước ngoài", "không nhận khách ngắn hạn", "gần chợ Hàn", "chỗ để xe rộng",
    "cát trắng gần biển", "thương lượng giá", "hỏi chủ nhà về giờ giấc",
    "được phép đậu ô tô", "không có thang máy", "k nấu ăn", "ko hút thuốc",
    "thân thiện với khách", "nhận khách có xe điện", "không nhận khách có xe điện",
    "cho phép ở ghép", "ok ở ghép", "phòng nhỏ ok", "cấm tiệc tùng",
]


def test_rc_no_policy_texts_stay_empty():
    assert parser.parse_pet("pets") == (None, None)  # PINNED: red on 4c61fa0 (Q6)
    wrong = {t: parser.parse_pet(t)[0] for t in MUST_STAY_EMPTY if parser.parse_pet(t)[0] is not None}
    assert wrong == {}
    for t in MUST_STAY_EMPTY:
        assert "pet_policy" not in parser.parse_listing(t)["fields"], t
