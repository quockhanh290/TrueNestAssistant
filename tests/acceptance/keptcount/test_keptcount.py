"""KEPTCOUNT (03/12/2026): the count line over the renter's kept homes said "1 homes you liked" in English because the v3
screen glued the number to the lower-cased title. The server now builds the whole line per language (singular/plural,
Russian three forms) and the screen shows it as is."""
import pathlib
import sys

import pytest

from renter import renter_text

_HERE = pathlib.Path(__file__).resolve().parent
for p in (str(_HERE.parent / "s5s12"), str(_HERE.parents[1])):
    if p not in sys.path:
        sys.path.insert(0, p)

from s5s12_harness import L, T, answer_all, at_ask, booked_at, end_closed, kept_ok  # noqa: E402
from s5s12_harness import app, rw  # noqa: E402,F401  (fixtures)
import test_r3_renter as r3  # noqa: E402

EXPECTED = {
    ("en", 1): "1 home you liked", ("en", 2): "2 homes you liked", ("en", 5): "5 homes you liked",
    ("vi", 1): "1 căn bạn đã ưng", ("vi", 3): "3 căn bạn đã ưng",
    ("ru", 1): "1 понравившийся вариант", ("ru", 3): "3 понравившихся варианта", ("ru", 5): "5 понравившихся вариантов",
    ("ru", 21): "21 понравившийся вариант",
    ("zh", 1): "您喜欢的 1 套房源", ("ko", 2): "마음에 든 집 2곳",
}


@pytest.mark.parametrize("lang,n", sorted(EXPECTED))
def test_the_count_line_has_the_right_number_form(lang, n):
    assert renter_text.kept_count_text(n, lang) == EXPECTED[(lang, n)]


def test_an_unknown_language_falls_back_to_english():
    assert renter_text.kept_count_text(1, "de") == "1 home you liked"


def test_the_kept_api_sends_the_count_line_for_its_homes(app, rw):
    s = booked_at(app, rw, uids=(L, T))
    at_ask(s, L)
    answer_all(app, s, "liked")
    end_closed(rw, s.rid)
    body = kept_ok(app, s.rid)
    assert body["homes"], "fixture: an ended request with kept homes"
    assert body["count_text"] == renter_text.kept_count_text(len(body["homes"]), body["lang"])
    assert str(len(body["homes"])) in body["count_text"]


@r3.needs_node
@pytest.mark.parametrize("count_text", ["1 home you liked", "1 căn bạn đã ưng"])
def test_the_v3_kept_screen_shows_the_server_line(tmp_path, count_text):
    one = dict(r3.KEPT_READY, homes=r3.KEPT_READY["homes"][:1], count_text=count_text)
    html = r3.run(tmp_path, "/kept/" + r3.RID, {"GET /api/renter/kept/" + r3.RID: [200, one]}, name="keptcount")["html"]
    assert html.count("data-kept-home") == 1
    assert count_text in html
    assert "1 homes" not in html
