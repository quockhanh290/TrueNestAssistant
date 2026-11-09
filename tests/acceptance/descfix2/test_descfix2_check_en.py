"""DESCFIX2 §2: the machine check (db.rawdesc.check_features) on non-Vietnamese sources.

With every post on the AI road, the AI returns Vietnamese "vi" with a quote copied from an English (or unaccented)
post. The check must (a) keep the true features a grader counts — measured on main 9988efe: 48/71 kept (68%),
lost to MAX_FEATURES_IN=12 / MAX_FEATURES=10, to "lò nướng" <- "Oven" (vi_unsupported: the BBQ concept wants
bbq/grill) and to "giá nhà nước" read as a price (known_price); (b) drop the over-claims the holdout-5 grader
found, each with a drop reason starting "overclaim_", while a true feature of the same post stays."""
import pytest

from descfix2_harness import KEEP, KNOWN, TODO, F, check, load_holdout5, need

ITEMS = load_holdout5()


def kept_vi(features, raw, known=None):
    kept, drops = check(features, raw, known)
    return [f["vi"] for f in kept], drops


def test_keep_lists_quote_the_filtered_source_verbatim():
    """Data check (green): every KEEP quote really is in the text the AI receives, so a drop is the check's doing."""
    rawdesc = need("db.rawdesc")
    bad = [(n, f["quote"]) for n, feats in KEEP.items() for f in feats
           if not rawdesc.quote_in_source(f["quote"], rawdesc.filtered_source(ITEMS[n]["raw_text"]))]
    assert bad == [], bad


@pytest.mark.xfail(strict=True, reason=TODO)
def test_true_features_of_english_posts_are_kept_90_percent():
    total = kept = 0
    lost, per_post = [], {}
    for n, feats in KEEP.items():
        got, drops = kept_vi(feats, ITEMS[n]["raw_text"], KNOWN[n])
        total += len(feats)
        kept += len(got)
        per_post[n] = f"{len(got)}/{len(feats)}"
        lost += [(n, f["vi"], drops) for f in feats if f["vi"] not in got]
        assert len(got) >= 0.8 * len(feats), (n, per_post[n], lost)
    assert kept >= 0.9 * total, f"kept {kept}/{total}: {per_post}; lost {lost}"


@pytest.mark.xfail(strict=True, reason=TODO)
def test_a_22_feature_post_is_not_cut_by_the_feature_caps():
    rawdesc = need("db.rawdesc")
    assert rawdesc.MAX_FEATURES_IN >= len(KEEP[55]) and rawdesc.MAX_FEATURES >= len(KEEP[55]), (
        rawdesc.MAX_FEATURES_IN, rawdesc.MAX_FEATURES)
    got, drops = kept_vi(KEEP[55], ITEMS[55]["raw_text"], KNOWN[55])
    assert "over_limit" not in drops, drops


@pytest.mark.xfail(strict=True, reason=TODO)
def test_oven_is_a_feature_not_an_unsupported_bbq():
    got, drops = kept_vi([F("lò nướng", "Oven")], ITEMS[43]["raw_text"], KNOWN[43])
    assert got == ["lò nướng"], drops


@pytest.mark.xfail(strict=True, reason=TODO)
def test_utilities_at_state_rates_is_a_rule_not_a_price():
    got, drops = kept_vi([F("điện nước theo giá nhà nước", "Electricity & water at government rates")],
                         ITEMS[43]["raw_text"], KNOWN[43])
    assert got == ["điện nước theo giá nhà nước"], drops


def test_control_real_prices_are_still_dropped():
    """Green now, stays green: the rent and fees the app shows on its own lines never enter the text."""
    got, drops = kept_vi([F("giá 17 triệu/tháng", "17M VND/month"), F("phí quản lý 1,2 triệu/tháng",
                          "Management fee: 1.2M/month")], ITEMS[43]["raw_text"], KNOWN[43])
    assert got == [], (got, drops)


@pytest.mark.xfail(strict=True, reason=TODO)
@pytest.mark.parametrize("vi,quote", [
    ("hồ bơi trên sân thượng", "Co ho boi tren san thuong"),
    ("ban công rộng nhìn ra biển", "ban cong rong nhin ra bien"),
    ("máy giặt riêng", "may giat rieng"),
])
def test_unaccented_vietnamese_quote_supports_its_concept(vi, quote):
    raw = ("Cho thue can ho 2 phong ngu duong Ha Bong, Son Tra. Co ho boi tren san thuong, phong gym, "
           "ban cong rong nhin ra bien, may giat rieng. Gia 12 trieu/thang.")
    got, drops = kept_vi([F(vi, quote)], raw)
    assert got == [vi], drops


# --- over-claims found by the holdout-5 grader: dropped, and a true feature of the same post stays ----------------------
def _pair(n, bad, good):
    rawdesc = need("db.rawdesc")
    raw = ITEMS[n]["raw_text"]
    source = rawdesc.filtered_source(raw)
    for f in (bad, good):
        assert rawdesc.quote_in_source(f["quote"], source), f       # the drop must not be a quote problem
    got, drops = kept_vi([bad, good], raw, KNOWN.get(n, {}))
    assert good["vi"] in got, (got, drops)
    assert bad["vi"] not in got, (got, drops)
    assert any(k.startswith("overclaim_") for k in drops), drops


@pytest.mark.xfail(strict=True, reason=TODO)
def test_52_garden_views_are_not_a_park_view():
    _pair(52, F("view công viên", "Garden views from the bedrooms and balconies"),
          F("view vườn từ phòng ngủ và ban công", "Garden views from the bedrooms and balconies"))


@pytest.mark.xfail(strict=True, reason=TODO)
def test_52_greenery_is_not_a_park_view():
    _pair(52, F("view công viên, cây xanh", "Dining area with large windows overlooking greenery"),
          F("khu ăn có cửa sổ lớn nhìn ra cây xanh", "Dining area with large windows overlooking greenery"))


@pytest.mark.xfail(strict=True, reason=TODO)
def test_55_mountain_views_belong_to_the_nearby_beach():
    _pair(55, F("view núi", "Mountain views"),
          F("5 phút đi bộ tới biển", "5-minute walk to the best beach in Da Nang"))


@pytest.mark.xfail(strict=True, reason=TODO)
def test_55_street_view_belongs_to_one_of_two_priced_rooms():
    _pair(55, F("view phố đi bộ", "Walking Street View Suite"),
          F("tivi thông minh HD", "HD Smart TV with HDMI connection"))


@pytest.mark.xfail(strict=True, reason=TODO)
def test_42_three_to_six_months_is_not_long_term():
    _pair(42, F("nhận thuê dài hạn 3-6 tháng", "nhận khách 3-6 tháng"),
          F("gần biển Mỹ Khê", "gần biển Mỹ Khê"))


# --- controls for the new rules (green now, must stay green) --------------------------------------------------------
def test_control_long_term_said_in_english_is_kept():
    got, drops = kept_vi([F("ưu tiên khách thuê dài hạn", "Long-term tenants preferred")],
                         ITEMS[52]["raw_text"], KNOWN[52])
    assert got == ["ưu tiên khách thuê dài hạn"], drops


def test_control_three_to_six_months_said_plainly_is_kept():
    got, drops = kept_vi([F("nhận khách thuê 3-6 tháng", "nhận khách 3-6 tháng")], ITEMS[42]["raw_text"])
    assert got == ["nhận khách thuê 3-6 tháng"], drops


@pytest.mark.parametrize("vi,quote", [
    ("view biển từ ban công", "sea view from the balcony"),
    ("view núi từ ban công", "mountain view from the balcony"),
    ("view công viên", "overlooking the park"),
    ("view thành phố", "City view apartment"),
])
def test_control_a_view_the_post_names_for_the_unit_is_kept(vi, quote):
    raw = ("City view apartment in Son Tra, 9,500,000 VND/month. 2 minutes walk to My Khe beach, sea view from "
           "the balcony, mountain view from the balcony at the back, bedroom overlooking the park.")
    got, drops = kept_vi([F(vi, quote)], raw)
    assert got == [vi], drops
