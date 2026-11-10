"""DESCFIX3: block invented adjectives and "suitable for long-term living" (holdout-6 grade, notes.md).

Every drop case comes with a true feature of the same post that must stay. Quotes are verbatim from the text the
AI receives (filtered_source); this is asserted first so a drop is never a quote problem.
Not blockable by a rule (reported, no test): #23 "cách biển" — a meaningless fragment, not an over-claim."""
import pytest

from descfix3_harness import TODO, F, kept_vi, load_holdout6, need

ITEMS = load_holdout6()


def _pair(n, bad, good, prefix):
    rawdesc = need("db.rawdesc")
    raw = ITEMS[n]["raw_text"]
    source = rawdesc.filtered_source(raw)
    for f in (bad, good):
        assert rawdesc.quote_in_source(f["quote"], source), f
    got, drops = kept_vi([bad, good], raw)
    assert good["vi"] in got, (got, drops)
    assert bad["vi"] not in got, (got, drops)
    assert any(k.startswith(prefix) for k in drops), drops


# --- 1. invented / stretched adjectives (holdout-6: #31 invented; #54, #28, #22, #7 soft errors) ----------------------
ADJ = [
    ("31_quiet_back_unit", 31, F("căn studio yên tĩnh phía sau", "Back Unit"), F("căn studio ấm cúng", "a cozy studio")),
    ("31_quiet_studio", 31, F("căn studio yên tĩnh", "Studio Apartment | Back Unit"),
     F("nội thất đầy đủ", "Fully furnished")),
    ("54_spacious_living_space", 54, F("không gian sống rộng rãi", "Comfortable and cozy living space"),
     F("phòng ngủ rộng rãi", "1 spacious bedroom")),
    ("28_private_pool", 28, F("bể bơi riêng", "swimming pool"), F("hồ bơi và sân vườn", "swimming pool and garden")),
    ("22_fully_as_in_photos", 22, F("nội thất đầy đủ như hình", "nội thất như hình"),
     F("gần chợ Hoà Khánh", "gần chợ Hoà Khánh")),
    ("7_dry_sauna", 7, F("phòng xông hơi khô", "Sauna"), F("phòng xông hơi", "Sauna")),
]


@pytest.mark.xfail(strict=True, reason=TODO)
@pytest.mark.parametrize("name,n,bad,good", ADJ, ids=[a[0] for a in ADJ])
def test_adjective_not_in_the_quote_is_dropped(name, n, bad, good):
    _pair(n, bad, good, "overclaim_")


# Synthetic table, one row per adjective: the same vi is kept with a supporting quote and dropped without one.
SYN_LINES = ["Studio in An Thuong", "Quiet street", "Spacious bedroom", "Airy living room", "Luxury lobby",
             "Modern kitchen", "Brand new sofa", "Clean bathroom", "Private balcony", "Cozy reading corner",
             "Fully equipped kitchen", "Dry sauna", "Big desk", "Reading corner", "Living room", "Lobby", "Kitchen",
             "Bathroom", "Balcony", "Sofa", "Desk", "Sauna", "Street view"]
SYN_RAW = "\n".join("- " + line for line in SYN_LINES)
SYN = [
    ("phố yên tĩnh", "Quiet street", "Street view"),
    ("phòng ngủ rộng rãi", "Spacious bedroom", "Bathroom"),
    ("phòng khách thoáng mát", "Airy living room", "Living room"),
    ("sảnh sang trọng", "Luxury lobby", "Lobby"),
    ("bếp hiện đại", "Modern kitchen", "Kitchen"),
    ("sofa mới", "Brand new sofa", "Sofa"),
    ("phòng tắm sạch sẽ", "Clean bathroom", "Bathroom"),
    ("ban công riêng", "Private balcony", "Balcony"),
    ("góc đọc sách ấm cúng", "Cozy reading corner", "Reading corner"),
    ("bếp đầy đủ dụng cụ", "Fully equipped kitchen", "Kitchen"),
    ("phòng xông hơi khô", "Dry sauna", "Sauna"),
    ("bàn làm việc rộng", "Big desk", "Desk"),
]


@pytest.mark.parametrize("vi,good_quote,_bad", SYN, ids=[s[0] for s in SYN])
def test_control_adjective_with_its_word_is_kept(vi, good_quote, _bad):
    got, drops = kept_vi([F(vi, good_quote)], SYN_RAW)
    assert got == [vi], drops


@pytest.mark.xfail(strict=True, reason=TODO)
@pytest.mark.parametrize("vi,_good,bad_quote", SYN, ids=[s[0] for s in SYN])
def test_adjective_without_its_word_is_dropped(vi, _good, bad_quote):
    keep = F("ban công riêng", "Private balcony") if vi != "ban công riêng" else F("bếp hiện đại", "Modern kitchen")
    got, drops = kept_vi([F(vi, bad_quote), keep], SYN_RAW)
    assert vi not in got and keep["vi"] in got, (got, drops)
    assert any(k.startswith("overclaim_") for k in drops), drops


@pytest.mark.parametrize("n,good", [
    (50, F("khu rất yên tĩnh", "Super quiet area")),
    (12, F("khu yên tĩnh", "Peaceful neighborhood")),
    (42, F("bố cục rộng rãi, thực tế", "Spacious and practical layout")),
    (55, F("hồ bơi riêng", "Private swimming pool")),
    (54, F("không gian sống thoải mái, ấm cúng", "Comfortable and cozy living space")),
])
def test_control_seen_post_adjective_with_its_word_is_kept(n, good):
    got, drops = kept_vi([good], ITEMS[n]["raw_text"])
    assert got == [good["vi"]], drops


# --- 2. "suitable for long-term living / long stay" repeats the lease line ----------------------------------------
LONG = [
    ("12_long_term_and_remote_work", 12,
     F("phù hợp ở lâu dài và làm việc từ xa", "perfect for long-term living & remote work"),
     F("100m tới biển", "Just 100m to the beach")),
    ("42_suitable_long_term", 42, F("phù hợp ở lâu dài", "Suitable for long-term living"),
     F("phù hợp gia đình và người đi làm", "Suitable for families and professionals")),
    ("42_live_long_term", 42, F("phù hợp để sống lâu dài", "Suitable for long-term living"),
     F("bố cục rộng rãi, thực tế", "Spacious and practical layout")),
    ("50_long_stay", 50, F("phù hợp ở dài hạn", "ideally for long stay"), F("khu rất yên tĩnh", "Super quiet area")),
    ("55_families_and_long_term", 55,
     F("phù hợp gia đình, chuyên gia và ở lâu dài", "Suitable for families, professionals, and long-term living"),
     F("hồ bơi riêng", "Private swimming pool")),
]


@pytest.mark.xfail(strict=True, reason=TODO)
@pytest.mark.parametrize("name,n,bad,good", LONG, ids=[x[0] for x in LONG])
def test_long_term_living_is_the_lease_line(name, n, bad, good):
    _pair(n, bad, good, "own_line_")


def test_control_suitable_for_families_is_kept():
    got, drops = kept_vi([F("phù hợp gia đình và người đi làm", "Suitable for families and professionals")],
                         ITEMS[42]["raw_text"])
    assert got == ["phù hợp gia đình và người đi làm"], drops
