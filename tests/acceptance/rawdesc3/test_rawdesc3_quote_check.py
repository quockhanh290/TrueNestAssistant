"""RAWDESC3 spec §2: the machine checks every quote against the post. A quote that is not really in the
post drops THAT feature only; the real features next to it stay (R17 pairs: every must-drop probe travels
with must-keep neighbours, so "drop everything" fails as surely as "drop nothing")."""
import pytest

from rawdesc3_harness import (BALCONY, ELEVATOR, GYM, POOL, RAW, SAUNA, need, world)  # noqa: F401


def quote_in_source(quote, source=RAW):
    return need("db.rawdesc", "quote_in_source")(quote, source)


# ----------------------------------------------------------------------------- unit: the matcher

@pytest.mark.parametrize("quote", [
    "rooftop swimming pool",                       # lower case, single space (post: "Rooftop  SWIMMING pool")
    "ROOFTOP SWIMMING POOL WITH CITY VIEW",       # all caps
    "Big balcony facing the Han river, bathtub",  # punctuation inside the quote
    "big balcony facing the han river bathtub",   # punctuation dropped
    "Gym, Sauna",                                  # a run of list items
    "Elevator",                                    # one word, but it is a whole line of the post
    "Sauna",                                       # one word, but it is a whole item of a list line
])
def test_real_quote_passes_despite_case_space_punctuation(world, quote):
    assert quote_in_source(quote) is True, quote


@pytest.mark.parametrize("quote", [
    "private garden",          # not in the post at all (invented)
    "balcony facing river",    # paraphrase: words left out, not verbatim
    "quiet street",            # typical invention seen in holdout-1
    "ming pool",               # not on word boundaries ("swim|ming pool")
    "pool",                    # one word that is not a whole line/item: "pool table" or "swimming pool"?
    "a",                       # trivially "found" anywhere
    "big pool",                # two words but under the minimum letters, and ambiguous ("Big pool table")
    "",
])
def test_fake_or_too_vague_quote_fails(world, quote):
    assert quote_in_source(quote) is False, quote


# ----------------------------------------------------------------------------- end to end (fake AI)

def test_invented_feature_dropped_real_ones_kept(world):
    """Holdout-1 style inventions ('sân vườn kín đáo', 'yên tĩnh') carry a quote that is not in the post."""
    out = world.draft([
        POOL,
        {"vi": "sân vườn riêng kín đáo", "quote": "private garden"},
        BALCONY,
        {"vi": "đường yên tĩnh", "quote": "quiet street"},
    ])
    assert out["ok"] is True and out["kind"] == "ok", out
    text = out["text"]
    assert "hồ bơi" in text and "ban công rộng" in text, text
    assert "sân vườn" not in text and "yên tĩnh" not in text, text


def test_paraphrased_quote_drops_that_feature_only(world):
    out = world.draft([{"vi": "ban công nhìn sông", "quote": "balcony facing river"}, ELEVATOR])
    assert "thang máy" in out["text"], out
    assert "ban công nhìn sông" not in out["text"], out


def test_case_and_spacing_differences_keep_the_feature(world):
    out = world.draft([{"vi": "hồ bơi trên sân thượng", "quote": "  rooftop SWIMMING   pool "}, GYM, SAUNA])
    text = out["text"]
    assert "hồ bơi trên sân thượng" in text, out
    assert "phòng gym" in text and "phòng xông hơi" in text, out


def test_too_short_quote_drops_feature(world):
    """'pool' alone could be the pool table; 'a' is found anywhere. Both go, the balcony stays."""
    out = world.draft([{"vi": "hồ bơi", "quote": "pool"}, {"vi": "rộng rãi", "quote": "a"}, BALCONY])
    text = out["text"]
    assert "ban công rộng" in text, out
    assert "hồ bơi" not in text and "rộng rãi" not in text, out


def test_vi_that_claims_more_than_its_quote_is_dropped(world):
    """A real quote does not license any vi: 'hồ bơi' needs a pool word in the quote (spec §2.4)."""
    out = world.draft([{"vi": "hồ bơi và ban công", "quote": "big balcony facing the Han river"}, ELEVATOR])
    text = out["text"]
    assert "thang máy" in text, out
    assert "hồ bơi" not in text, out


def test_english_vi_is_dropped(world):
    out = world.draft([{"vi": "big balcony facing the river", "quote": "big balcony facing the Han river"},
                       ELEVATOR])
    text = out["text"]
    assert "thang máy" in text, out
    assert "big balcony" not in text.lower(), out
