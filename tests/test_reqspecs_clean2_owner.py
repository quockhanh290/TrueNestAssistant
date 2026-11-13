from intake import parser


def test_owner_q1_split_not_before_cutoff_is_not_allowed():
    assert parser.parse_pet("not\npet friend ly")[0] == "not_allowed"
    assert parser.parse_pet("not\npet fr")[0] == "not_allowed"
    assert parser.parse_pet("not\npet friendl")[0] == "not_allowed"


def test_owner_q2_nbsp_is_a_space_and_negation_wins():
    assert parser.parse_pet("not\u00a0pet friend ly")[0] == "not_allowed"
    assert parser.parse_pet("pet\u00a0friend ly")[0] == "allowed"
    assert parser.parse_pet("pet\u00a0fr")[0] == "allowed"
