"""NONUOI (Khanh 18/11): a post saying only "Không nuôi" (no "thú cưng") still made the bot ask the
pet policy after saving.

Measured on the real RID corpus (9,960 posts, rental.db): 17 posts contain "không nuôi" / "k nuôi";
all 17 also say "thú cưng" and parse_pet already reads them as not_allowed. The bare form, "cấm nuôi",
"không cho nuôi" and "no animals" occur 0 times, so the fix is deliberately narrow: "không nuôi" that
ends its clause means no pets; "không nuôi" followed by anything else ("được cây", "gà", "cá") is
not read."""
import pytest

from intake import parser

NOT_ALLOWED = [
    "Phòng 5tr. Không nuôi",
    "Phòng 5tr. Không nuôi.",
    "Cho thuê 2PN full nội thất. Không nuôi\nLiên hệ 0905123456",
    "Không nuôi, không hút thuốc",
    "Giá 7tr/tháng | không nuôi | gần biển",
    "Phòng đẹp, k nuôi",
    "Căn hộ mới - ko nuôi!",
    "Không nuôi thú",
    "Không nuôi thú.",
    "Không cho nuôi.",
]
# "không nuôi" followed by an object that is not a pet word: not a pet statement (false positives
# the coordinator warned about), and the existing wordings that must keep working.
NOT_READ = [
    "Sân vườn rộng, không nuôi được cây",
    "Ban công nhỏ không nuôi cá cảnh được",
    "Nhà không nuôi gà",
    "Không nuôi dưỡng",
    "Phòng 5tr. Có nuôi được",
]
KEEP = [
    ("Không nuôi thú cưng", "not_allowed"),
    ("Không nuôi chó mèo", "not_allowed"),
    ("khong nuoi pet", "not_allowed"),
    ("Cho nuôi thú cưng", "allowed"),
    ("Được nuôi mèo nhỏ", "small_only"),
]


@pytest.mark.parametrize("text", NOT_ALLOWED)
def test_bare_khong_nuoi_means_not_allowed(text):
    assert parser.parse_pet(text)[0] == "not_allowed", text


@pytest.mark.parametrize("text", NOT_READ)
def test_other_objects_are_not_a_pet_statement(text):
    assert parser.parse_pet(text)[0] != "not_allowed", text


@pytest.mark.parametrize("text,expected", KEEP)
def test_existing_wordings_unchanged(text, expected):
    assert parser.parse_pet(text)[0] == expected, text


def test_whole_post_gets_the_pet_policy_so_the_bot_does_not_ask():
    post = ("Cho thuê căn hộ 2PN Sơn Trà, 65m2, full nội thất, giá 12tr/tháng. Không nuôi. "
            "LH 0905123456")
    fields = parser.parse_listing(post)["fields"]
    assert fields.get("pet_policy") == "not_allowed"


def test_typed_answer_to_the_question_also_reads():
    assert parser.parse_pet_answer("Không nuôi") == "not_allowed"
