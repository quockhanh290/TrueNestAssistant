"""READERFIX acceptance, part C: a client text offering studio OR a bedroom
count with "hay", "đều được", "cũng được", "/" or English "or" keeps both
choices on the bot paste and the web paste alike (gate round 0, G1/G9).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

Not duplicated here: "studio hoặc 1PN" / "1PN hoặc studio" / "studio hoặc
2PN" and "studio cũng được" typed as an edit on a 2PN client belong to
MATCHFIX B2 (tests/acceptance/matchfix_b2_paste/test_sf_a_broker_paste.py,
tests/acceptance/matchfix_b2/test_mf2_studio_input.py). The renter reader
side of "hay ... đều được" / "cũng được" belongs to SMALLFIX
(tests/acceptance/smallfix/test_sf_a_reader_studio.py).
Re-proof rule (spec section 5): MATCHFIX B2 may already make some of these
pass; the gate re-runs this file with --runxfail on the post-B2 main before
READERFIX round 1 and lists each test that already passes.

Real paths (rule R7): bot paste flow (feat_clients.py:437-848) and POST
/api/clients/parse through a real HTTP server, both via parser.parse_query.

Sources (rule R8), measured 23/10 on 2d7f582:
  parser.py:784-790: any "studio" sets bedrooms 0.0 and the NPN is dropped;
    there is no accepted_bedrooms key on 2d7f582, so each ALTERNATIVE text
    reads {studio} only.
  owner 20/10 item 7 (memory project-match-fix-decisions-20-10): "studio hoặc
    1PN" = each choice under its own rule, then merged; owner 23/10 Q5 the
    same for 2PN or more.
  accepted_bedrooms is the key MATCHFIX B2 stores both choices under
    (tests/acceptance/matchfix_b2_paste/test_sf_a_broker_paste.py:61-62).
  RID corpus counts: spec _spec_readerfix.md section 1.
All texts are written for these tests (no real post, no real phone).
"""
import pytest

from rf_harness import Harness, bedroom_choices

# Re-proof 23/10 on main b4c2be1 (MATCHFIX B2 merged): all 6 tests pass, so
# per spec section 7 the strict xfail marker is removed; they stay as
# regression guards and must stay green through READERFIX.

ALTERNATIVE = [
    ("Khách Lan 0905111221 cần studio hay 1PN Hải Châu dưới 7tr", {"studio", "1"}),
    ("Khách Mai 0905111222 1PN hay studio đều được, Hải Châu dưới 7tr", {"studio", "1"}),
    ("Khách Hoa 0905111223 studio cũng được, 1PN Sơn Trà dưới 7tr", {"studio", "1"}),
    ("Khách Tom 0905111224 studio or 1PN, Sơn Trà dưới 7tr", {"studio", "1"}),
    ("Khách Vy 0905111225 cần studio/2PN Hải Châu dưới 12tr", {"studio", "2"}),
]

# must stay one choice (rule R17); all pass on 2d7f582
SINGLE = [
    ("Khách Nga 0905111231 cần 1PN Hải Châu dưới 7tr", {"1"}),
    ("Khách Hạnh 0905111232 cần studio Hải Châu dưới 7tr", {"studio"}),
    ("Khách Phong 0905111233 cần 2PN Sơn Trà dưới 12tr", {"2"}),
    ("Khách Sơn 0905111234 cần studio có ban công, Sơn Trà dưới 7tr", {"studio"}),
    ("Khách Tâm 0905111235 cần 3PN hay nhà nguyên căn, Cẩm Lệ dưới 15tr", {"3"}),
]


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


@pytest.mark.parametrize("text,want", ALTERNATIVE, ids=[f"alt{i}" for i in range(1, 6)])
def test_studio_alternative_keeps_both_choices_bot_equals_web(h, text, want):
    web = h.web_client(text)
    saved = h.paste_client(7401, text)
    assert saved, "paste saved nothing"
    # parser.py:784-790: reads {"studio"} only on both sides
    assert bedroom_choices(web) == want, web
    assert bedroom_choices(saved) == want, saved


def test_single_choice_texts_stay_single_and_the_first_alternative_reads_both(h):
    for text, want in SINGLE:
        assert bedroom_choices(h.web_client(text)) == want, text
        saved = h.paste_client(7401, text)
        assert bedroom_choices(saved) == want, (text, saved)
    text, want = ALTERNATIVE[0]
    assert bedroom_choices(h.web_client(text)) == want, text
