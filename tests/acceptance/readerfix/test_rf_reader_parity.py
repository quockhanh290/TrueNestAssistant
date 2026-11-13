"""READERFIX acceptance, part D: the three readers of the same words agree on
"is this a studio": the broker client reader (bot paste and web paste, via
parser.parse_query), the listing reader (parser.parse_listing, bot and web
paste) and the renter reader (client_request.parse_client_request, the reader
of the coming renter bot). One wording, one answer (owner rule bot = mini
app, memory feedback-bot-web-parity; gate round 0, G1/G9).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Order (spec section 5): runs after SMALLFIX (client_request.py "không cần"
and "ko cần") and MATCHFIX B2 (parser.parse_query "không cần" and "hoặc").
Those two lanes alone do not make this file pass: the wordings below with
"ko phải", "không muốn", "không thích", "kg cần" and "không thuê căn hộ"
are READERFIX. Owner 23/10 Q4: a bare "k" is not a negation word.

Real paths (rule R7): web = POST /api/clients/parse and POST
/api/listings/parse through a real HTTP server; renter reader =
client_request.parse_client_request, its only entry (no bot or web caller on
2d7f582, callers are tests only).

Sources (rule R8), measured 23/10 on 2d7f582:
  client_request.py:129 studio_negated = (not|no|khong) + optional
    phai|thue; "ko phải studio, 2PN" -> bedroom_options [0, 2], property_type
    studio; "không thuê căn hộ studio, 2PN" -> [0, 2], studio; "không muốn
    studio, 1PN" -> [0, 1], studio; "không thích studio, cần 1PN" ->
    property_type studio.
  parser.py:784-786 / :829-834: see test_rf_client_negation.py.
All texts are written for these tests (no real post, no real phone).
"""
import pytest

from broker_clients import client_request as cr
from rf_harness import Harness, is_studio_choice


# (text, studio?) - the client wording
CLIENT_WORDS = [
    ("Khách cần 2PN, ko phải studio, Hải Châu dưới 12tr", False),
    ("Khách không muốn studio, cần 1PN Sơn Trà dưới 8tr", False),
    ("Khách không thích studio, cần 1PN Hải Châu dưới 8tr", False),
    ("Khách kg cần studio, cần 2PN Sơn Trà dưới 10tr", False),
    ("Khách không thuê căn hộ studio, 2PN Hải Châu dưới 12tr", False),
    ("Khách cần studio Hải Châu dưới 7tr", True),
    ("Khách cần studio, không nuôi pet, Sơn Trà dưới 7tr", True),
    ("Khách không cần cọc nhiều, cần studio Hải Châu dưới 7tr", True),
    ("Khách studio không cần ban công, Sơn Trà dưới 7tr", True),
    ("Khách không phải đi xa, cần studio gần biển dưới 7tr", True),
    # owner 23/10 Q4: a bare k is not a negation word (studio or 2PN, both kept)
    ("Khách k cần studio, cần 2PN Sơn Trà dưới 10tr", True),
]

# (listing text, studio?) - the same negations written by a landlord
LISTING_WORDS = [
    ("Cho thuê studio 30m2, không nuôi pet, Hải Châu 6tr LH 0905123456", True),
    ("Cho thuê studio, không cần cọc, Sơn Trà 5tr LH 0905123456", True),
    ("Cho thuê căn hộ 2PN, ko phải studio, Hải Châu 12tr LH 0905123456", False),
    ("Cho thuê căn hộ 1PN, không phải studio, Sơn Trà 8tr LH 0905123456", False),
]


def _renter_studio(text):
    got = cr.parse_client_request(text)
    opts = got.get("bedroom_options") or []
    return got.get("bedrooms") == 0 or 0 in opts or got.get("property_type") == "studio"


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def test_renter_reader_and_broker_reader_agree_on_each_wording(h):
    rows = []
    for text, want in CLIENT_WORDS:
        rows.append((text, want, is_studio_choice(h.web_client(text)), _renter_studio(text)))
    wrong = [r for r in rows if not (r[1] == r[2] == r[3])]
    # 2d7f582: the first 5 rows are wrong; broker side 4 of 5 (parser.py:785,
    # only 'không thuê căn hộ' is read), renter side 5 of 5 (client_request.py:129);
    # the must-stay rows are right on both sides, except the bare-k row,
    # which the renter reader reads as a refusal on 2d7f582 (options [2])
    assert wrong == [], wrong


def test_renter_reader_ko_phai_studio_is_not_a_studio():
    # must-stay partners (pass on 2d7f582): client_request.py:129 already
    # knows "không phải" and a plain studio is a studio
    assert not _renter_studio("Khách cần 2PN, không phải studio, Hải Châu dưới 12tr")
    assert _renter_studio("Khách cần studio Hải Châu dưới 7tr")
    # client_request.py:129: "ko" is not a negation word -> options [0, 2]
    assert not _renter_studio(CLIENT_WORDS[0][0])
    # client_request.py:129: no words allowed between the verb and studio
    assert not _renter_studio(CLIENT_WORDS[4][0])


def test_listing_reader_agrees_with_the_client_reader_on_the_same_negation(h):
    for text, want in LISTING_WORDS:
        fields = h.web_listing(text)
        got = fields.get("property_type") == "studio" or fields.get("bedrooms") == 0.0
        # parser.py:276-281 + :137-138: both negated listings read studio
        assert got == want, (text, fields)
