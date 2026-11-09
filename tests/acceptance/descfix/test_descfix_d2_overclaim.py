"""DESCFIX D2 (owner 09/11): the description must not say more than the post. No API call: the AI answer is given,
the machine check (db.rawdesc.check_features) is what is tested. The prompt (data/desc_ai_prompt.txt) may also
say it, but the gate is this post-check, because the model is not deterministic.

Rules (each from a holdout-4 grading note, grade/notes.md; quotes and sources are the real ones):
* "tầng cao" only when the post says high floor / tầng cao or a floor >= 10 (#12: "6th floor" -> "tầng cao").
* "partial sea view" / "view một phần" never becomes plain "view biển" (#57).
* "by bike" never becomes "xe đạp" (#48: in Vietnam a bike is usually a motorbike).
* a feature the post does not have is dropped: "căn góc" from "Ground Floor Unit" (#17), "giường rộng rãi" from
  "super clean, modern, bright, and airy" (#58).
Every case also carries a true feature that must survive, so "drop everything" is not a fix.
Not covered on purpose: #44 "High floor 2" -> "tầng cao" (the approved rule allows it: the post says "High floor").
"""
import pytest

from descfix_harness import TODO, need

xfail = pytest.mark.xfail(strict=True, reason=TODO)


def check(features, source, known=None):
    kept, drops = need("db.rawdesc", "check_features")(features, source=source, raw_text=source, known=known or {})
    return [f["vi"] for f in kept], drops


SRC_12 = ("🌇 New Apartment | 1 Bedroom | Move-in: Ready\n- 6th floor | Sea view | Nice view\n"
          "- Separate washing machine\n- Cleaning once a week\n- Just 2-minutes walk to the My Khe Beach\n")
SRC_57 = ("🏡 COZY 1-BEDROOM APARTMENT – NEAR NGUYEN TAT THANH BEACH\n"
          "✨ Affordable apartment on a high floor, with a partial sea view and a peaceful atmosphere.\n"
          "🌊 Sea view from the high floor\n☀️ Comfortable and airy living space\n🌿 Quiet residential area\n")
SRC_48 = ("🐾 PET-FRIENDLY 1-BEDROOM APARTMENT – SON TRA\n🏖 10 mins by bike to the beach\n"
          "☕ Near cafés, restaurants, markets & daily amenities\n🌿 Airy balcony\n🧺 Private washing machine\n")
SRC_17 = ("🏢 DISCOUNTED 1-BEDROOM APARTMENT FOR RENT\n🛏️ 1 Bedroom | 1st Floor (Ground Floor Unit)\n"
          "🚫 No Pets Allowed\n🛋️ Fully Furnished\n")
SRC_58 = ("✨🍀 MODERN & BRIGHT 2-STOREY HOUSE FOR RENT IN THANH KHE\n"
          "🍃 The house is still new, super clean, modern, bright, and airy\n"
          "Big Balcony — Perfect for Relaxing, Unwinding & BBQs\n")
TRUE_12 = {"vi": "máy giặt riêng", "quote": "Separate washing machine"}
TRUE_57 = {"vi": "khu dân cư yên tĩnh", "quote": "Quiet residential area"}
TRUE_48 = {"vi": "ban công thoáng", "quote": "Airy balcony"}
TRUE_17 = {"vi": "nội thất đầy đủ", "quote": "Fully Furnished"}
TRUE_58 = {"vi": "ban công lớn", "quote": "Big Balcony"}


# --- tầng cao ----------------------------------------------------------------------------------------------------
@xfail
@pytest.mark.parametrize("bad", [
    {"vi": "tầng cao", "quote": "6th floor"},
    {"vi": "tầng cao, có view đẹp", "quote": "Nice view"},          # #12 runs B and C
    {"vi": "tầng cao, tầm nhìn đẹp", "quote": "Nice view"},
], ids=["6th_floor", "nice_view_B", "nice_view_C"])
def test_high_floor_needs_high_floor_or_floor_10(bad):
    kept, drops = check([bad, TRUE_12], SRC_12)
    assert not [v for v in kept if "tầng cao" in v], (kept, drops)
    assert "máy giặt riêng" in kept, kept


@pytest.mark.parametrize("feature,source", [
    ({"vi": "căn hộ tầng cao", "quote": "on a high floor"}, SRC_57),
    ({"vi": "tầng cao", "quote": "Studio apartment – 16th Floor"}, "Studio apartment – 16th Floor\nStunning Direct River View\n"),
    ({"vi": "tầng cao thoáng mát", "quote": "căn hộ tầng 12 thoáng mát"},
     "Cho thuê căn hộ tầng 12 thoáng mát, có ban công\n"),
    ({"vi": "tầng cao", "quote": "Nằm ở tầng cao"}, "Căn hộ 1 phòng ngủ. Nằm ở tầng cao, gió mát\n"),
], ids=["high_floor_en", "floor_16", "tang_12", "tang_cao_vi"])
def test_control_high_floor_kept_when_the_post_says_it(feature, source):
    kept, drops = check([feature], source)
    assert kept == [feature["vi"]], (kept, drops)


# --- partial sea view --------------------------------------------------------------------------------------------
@xfail
@pytest.mark.parametrize("bad", [
    {"vi": "tầng cao có view biển", "quote": "Sea view from the high floor"},   # #57 run C (bản B)
    {"vi": "view biển", "quote": "with a partial sea view"},
], ids=["sea_view_line", "partial_quote"])
def test_partial_sea_view_never_plain_sea_view(bad):
    kept, drops = check([bad, TRUE_57], SRC_57)
    plain = [v for v in kept if "biển" in v and "một phần" not in v]
    assert not plain, (kept, drops)
    assert "khu dân cư yên tĩnh" in kept, kept


@xfail
def test_partial_sea_view_vietnamese_post():
    src = "Căn hộ 1 phòng ngủ tầng 15, view một phần biển, ban công rộng\n"
    kept, drops = check([{"vi": "view biển", "quote": "view một phần biển"},
                         {"vi": "ban công rộng", "quote": "ban công rộng"}], src)
    assert not [v for v in kept if "biển" in v and "một phần" not in v], (kept, drops)
    assert "ban công rộng" in kept, kept


def test_control_partial_sea_view_said_as_partial_is_kept():
    kept, drops = check([{"vi": "view biển một phần", "quote": "with a partial sea view"}, TRUE_57], SRC_57)
    assert "view biển một phần" in kept and "khu dân cư yên tĩnh" in kept, (kept, drops)


def test_control_full_sea_view_is_kept():
    kept, drops = check([{"vi": "view biển", "quote": "Sea view"}, TRUE_12], SRC_12)
    assert "view biển" in kept, (kept, drops)


# --- by bike -----------------------------------------------------------------------------------------------------
@xfail
@pytest.mark.parametrize("bad", [
    {"vi": "gần biển, khoảng 10 phút đi xe đạp", "quote": "10 mins by bike to the beach"},   # #48 A, B, C
    {"vi": "10 phút đi xe đạp ra biển", "quote": "10 mins by bike to the beach"},
], ids=["run_text", "short"])
def test_by_bike_is_not_bicycle(bad):
    kept, drops = check([bad, TRUE_48], SRC_48)
    assert not [v for v in kept if "xe đạp" in v], (kept, drops)
    assert "ban công thoáng" in kept, kept


@pytest.mark.parametrize("feature,source", [
    ({"vi": "chỗ để xe đạp", "quote": "bicycle parking"}, "Studio with bicycle parking and a lift\n"),
    ({"vi": "cho mượn xe đạp miễn phí", "quote": "cho mượn xe đạp miễn phí"},
     "Căn hộ gần biển, cho mượn xe đạp miễn phí\n"),
], ids=["bicycle_en", "xe_dap_vi"])
def test_control_bicycle_kept_when_the_post_says_bicycle(feature, source):
    kept, drops = check([feature], source)
    assert kept == [feature["vi"]], (kept, drops)


# --- features the post does not have ------------------------------------------------------------------------------
@xfail
def test_corner_unit_needs_corner_in_the_post():
    bad = {"vi": "tầng 1, căn góc tầng trệt", "quote": "1st Floor (Ground Floor Unit)"}   # #17 run A
    kept, drops = check([bad, TRUE_17], SRC_17)
    assert not [v for v in kept if "góc" in v], (kept, drops)
    assert "nội thất đầy đủ" in kept, kept


@xfail
def test_bed_needs_bed_in_the_post():
    bad = {"vi": "giường rộng rãi, sạch sẽ", "quote": "super clean, modern, bright, and airy"}   # #58 run A
    kept, drops = check([bad, TRUE_58], SRC_58)
    assert not [v for v in kept if "giường" in v], (kept, drops)
    assert "ban công lớn" in kept, kept


@pytest.mark.parametrize("feature,source", [
    ({"vi": "căn góc", "quote": "Corner unit with two balconies"}, "1BR apartment\nCorner unit with two balconies\n"),
    ({"vi": "căn góc hai mặt thoáng", "quote": "Căn góc 2 mặt thoáng"}, "Cho thuê căn hộ. Căn góc 2 mặt thoáng\n"),
    ({"vi": "giường cỡ lớn", "quote": "king size bed"}, "Studio with a king size bed and a sofa\n"),
    ({"vi": "giường rộng", "quote": "giường 1m8 rộng rãi"}, "Phòng có giường 1m8 rộng rãi, tủ quần áo\n"),
], ids=["corner_en", "corner_vi", "bed_en", "bed_vi"])
def test_control_corner_and_bed_kept_when_the_post_says_so(feature, source):
    kept, drops = check([feature], source)
    assert kept == [feature["vi"]], (kept, drops)
