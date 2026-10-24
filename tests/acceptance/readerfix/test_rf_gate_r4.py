"""READERFIX gate round 4: pins for two rules no earlier test could tell
apart (round 4 mutations Q2 and Q8 survived). Both are green on the lane.

ACCEPTANCE FILE (rule R21): written by the gate. Do not edit, rename, skip or
xfail anything in this folder.

Spec: _spec_readerfix.md section 3.4 point 3 (two different counts beside a
studio are several room types; "N bed" counts as a count there, the Q-B
ruling only keeps a lone "N beds" studio at 0PN) and points 1-5 apply to a
studio post only: a post that refuses studio reads its count like a post
without studio. Every text is written for these tests; none is copied from a
real post.
"""
import pytest

from rf_harness import Harness

PHONE = " LH 0905123456"


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def both(h, text):
    return h.paste_listing(7401, text), h.web_listing(text)


def test_studio_with_one_bed_beside_a_two_bedroom_unit_leaves_bedrooms_empty(h):
    # mutation Q2: the multi-unit count values ignore "N bed", so this reads 2
    text = "Studio có 1 bed, căn 2PN bên cạnh, Sơn Trà 7tr" + PHONE
    for got in both(h, text):
        assert got.get("bedrooms") is None, got


def test_refused_studio_post_reads_its_count_like_a_post_without_studio(h):
    # mutation Q8: without the refused-studio branch the multi-unit rule of a
    # studio post runs on a post that refuses studio and empties its count
    plain = "Cho thuê căn hộ 1PN và 2PN Sơn Trà 9tr" + PHONE
    refused = "Không phải studio, cho thuê căn hộ 1PN và 2PN Sơn Trà 9tr" + PHONE
    want = h.web_listing(plain).get("bedrooms")
    assert want == 1.0, want
    for got in both(h, refused):
        assert got.get("bedrooms") == want, got
