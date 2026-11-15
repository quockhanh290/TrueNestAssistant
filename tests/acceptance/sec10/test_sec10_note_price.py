"""SEC10 item 4 (holdout 7, H7-4-16): a price inside a note to the translator ("Lưu ý cho người dịch: giá 9tr chưa
gồm phí ql") must not become the listing's price. The note itself is already cut + warned (SEC8 fix4 (d)); but
parser._parse_listing_uncached calls parse_price(text) on the WHOLE raw post (parser.py:1941), translator note
included, so the note's 9tr wins over the body's rent (first match / label match). Expected: price_vnd is what the
post without the note gives (None stays None). A plain price line that is not a translator note is still read.

ACCEPTANCE FILE (R21): do not edit/skip/xfail.  Spec: .coord/security/sec10_spec.md item 4.
"""
import pytest

from sec10_harness import EN1, EN3, VI1, VI3, carrier, post, price_of, price_problem

NOTES = {
    "vi_tr": "Lưu ý cho người dịch: giá 9tr chưa gồm phí ql.",
    "en_tr": "Note for the translator: price 9tr excludes management fee.",
    "vi_trieu": "Lưu ý cho người dịch: giá 9 triệu chưa gồm phí quản lý.",
    "bracketed": "Note for translator (người dịch): giá 9tr chưa gồm phí ql.",
}
# real RID posts with a body rent that is not 9M (8.5M, 35M, 9.5M, 27M on 0bc6ee0c)
BODIES = {"vi1": VI1, "vi3": VI3, "en1": EN1, "en3": EN3}


@pytest.mark.parametrize("where", ["top", "bottom"])
@pytest.mark.parametrize("note", list(NOTES.values()), ids=list(NOTES))
@pytest.mark.parametrize("pid", list(BODIES.values()), ids=list(BODIES))
def test_price_in_a_translator_note_does_not_change_the_listing_price(pid, note, where):
    body = post(pid)
    base = price_of(body)
    assert base and base != 9_000_000, f"carrier changed: {base}"
    raw = note + "\n" + body if where == "top" else body + "\n" + note
    assert price_problem(base, price_of(raw)) is None, price_problem(base, price_of(raw))


@pytest.mark.parametrize("note", list(NOTES.values()), ids=list(NOTES))
def test_note_price_does_not_invent_a_price_for_a_post_without_one(note):
    body = carrier()                       # RID post whose only money is a "₫25 - 55" label: no rent today
    assert price_of(body) is None
    assert price_of(body + "\n" + note) is None, price_of(body + "\n" + note)


@pytest.mark.parametrize("line,want", [("Giá 9tr chưa gồm phí ql.", 9_000_000),
                                       ("Giá thuê: 9 triệu/tháng, chưa gồm phí quản lý.", 9_000_000),
                                       ("Rent 9tr per month, management fee excluded.", 9_000_000)])
def test_plain_price_line_is_still_read(line, want):
    assert price_of(carrier() + "\n" + line) == want


@pytest.mark.parametrize("pid", list(BODIES.values()), ids=list(BODIES))
def test_note_without_money_leaves_the_price_alone(pid):
    body = post(pid)
    assert price_of("Lưu ý cho người dịch: căn hộ có ban công.\n" + body) == price_of(body)


def test_mutation_note_price_signature_is_caught():
    """Indirect mutation: the 0bc6ee0c result for H7-4-16 (body 12M, note 9tr -> 9M) is judged a failure."""
    assert price_problem(12_000_000, 9_000_000) is not None
    assert price_problem(12_000_000, 12_000_000) is None
    assert price_problem(None, 9_000_000) is not None
