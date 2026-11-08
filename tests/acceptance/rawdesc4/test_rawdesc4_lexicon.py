"""RAWDESC4 spec §3-§4: the machine road reads amenities with the ONE alias table and writes fixed labels.

Unit level: ``rawdesc.machine_features(source)`` -> list of {"vi", "group", ...}; ``compose_description`` (RAWDESC3,
unchanged) turns them into text. No database, no AI."""
import pytest

from rawdesc4_harness import ALLOWED, EXPECTED_EN, RAW_EN, foreign_phrases, need


def labels(text):
    feats = need("db.rawdesc", "machine_features")(text)
    assert isinstance(feats, list), feats
    for f in feats:
        assert isinstance(f, dict) and isinstance(f.get("vi"), str) and f.get("group") in (1, 2, 3), f
    return {f["vi"] for f in feats}


def text_of(source):
    rawdesc = need("db.rawdesc")
    return rawdesc.compose_description(need("db.rawdesc", "machine_features")(source))


# --- §3 every row of the label table is reachable ------------------------------------------------------------
@pytest.mark.parametrize("source,label", [
    ("Swimming pool for residents", "hồ bơi"),
    ("Fitness center on 3rd floor", "gym"),
    ("Sauna and steam room", "xông hơi"),
    ("Private jacuzzi", "jacuzzi"),
    ("Elevator", "thang máy"),
    ("Lift to every floor", "thang máy"),
    ("Car parking in the basement", "chỗ đậu xe"),
    ("Private garage", "chỗ đậu xe"),
    ("BBQ area in the yard", "khu BBQ"),
    ("Rooftop with city lights", "sân thượng"),
    ("Small garden in front", "sân vườn"),
    ("24/7 security guard", "bảo vệ"),
    ("Big balcony", "ban công"),
    ("Bathtub in master bedroom", "bồn tắm"),
    ("Washing machine", "máy giặt"),
    ("Dryer", "máy sấy"),
    ("Fully furnished", "nội thất đầy đủ"),
    ("Pet-friendly", "cho nuôi thú cưng"),
    ("Pets are welcome", "cho nuôi thú cưng"),
    ("Weekly housekeeping", "dọn phòng"),
    ("Beautiful sea view from the bedroom", "view biển"),
    ("Han river view", "view sông"),
])
def test_each_table_row_is_found(source, label):
    found = labels(source)
    assert label in found, (source, found)


# --- §4.1 whole words only -----------------------------------------------------------------------------------
@pytest.mark.parametrize("source,absent", [
    ("Dishwasher in the kitchen", "máy giặt"),
    ("Pool table in the lobby", "hồ bơi"),
    ("Carpool lane outside", "hồ bơi"),
    ("Security deposit: 1 month", "an ninh"),
    ("Cleaning fee 200k per month", "dọn phòng"),
    ("Liftgate parking for trucks only", "thang máy"),
])
def test_whole_words_and_non_amenity_senses(source, absent):
    assert absent not in labels(source), (source, labels(source))


# --- §4.2 negation: a refused amenity is never written as present ---------------------------------------------
@pytest.mark.parametrize("source,absent", [
    ("No elevator, 3rd floor walk-up", "thang máy"),
    ("Stairs only - no lift", "thang máy"),
    ("No pets please", "cho nuôi thú cưng"),
    ("Pets not allowed", "cho nuôi thú cưng"),
    ("Without parking for cars", "chỗ đậu xe"),
    ("Gym: no", "gym"),
    ("❌ Pool", "hồ bơi"),
    ("Không có thang máy", "thang máy"),
    ("Unfurnished", "nội thất đầy đủ"),
])
def test_negated_amenity_is_not_written(source, absent):
    assert absent not in labels(source), (source, labels(source))


def test_negation_stays_in_its_own_clause():
    """'No elevator' must not cancel the pool on the next line, nor an elevator stated elsewhere."""
    assert labels("No elevator.\nSwimming pool on the ground floor") >= {"hồ bơi"}
    assert "thang máy" not in labels("No elevator.\nSwimming pool on the ground floor")
    assert "thang máy" in labels("Building A: no elevator\nBuilding B: elevator access to every floor")


# --- §4.3 proximity: a place nearby is not an amenity of the home ----------------------------------------------
@pytest.mark.parametrize("source,absent", [
    ("Near the gym and the market", "gym"),
    ("5 minutes walk to the public pool", "hồ bơi"),
    ("Close to a spa street", "spa"),
])
def test_nearby_place_is_not_an_amenity(source, absent):
    assert absent not in labels(source), (source, labels(source))


# --- §4.4 rooftop as the pool's place, terrace, noise items ---------------------------------------------------
def test_rooftop_pool_is_one_pool_not_two_amenities():
    found = labels("Rooftop swimming pool with city view")
    assert "hồ bơi" in found and "sân thượng" not in found, found


def test_terrace_alone_is_not_called_rooftop():
    assert "sân thượng" not in labels("Private terrace off the living room")


def test_everyday_items_are_not_listed():
    """§3: điều hoà / wifi / bếp are left out on purpose (nearly every post has them; they stay in Tiện ích field)."""
    assert labels("Air conditioning, wifi, kitchen, TV") == set()


# --- §3.2 groups, order, exact text ---------------------------------------------------------------------------
def test_groups_follow_the_table_not_the_post_order():
    feats = need("db.rawdesc", "machine_features")("Balcony\nPet friendly\nSwimming pool\nElevator")
    groups = {f["vi"]: f["group"] for f in feats}
    assert groups == {"ban công": 2, "cho nuôi thú cưng": 3, "hồ bơi": 1, "thang máy": 1}, groups


def test_exact_text_of_the_synthetic_post():
    assert text_of(RAW_EN) == EXPECTED_EN


def test_same_label_written_once():
    text = text_of("Swimming pool\nOutdoor pool\nPOOL & GYM\nGym")
    assert text == "Tiện ích: hồ bơi, gym.", text


def test_nothing_found_is_empty_text():
    assert text_of("Cozy and bright apartment, quiet area, good for a couple.") == ""


def test_only_allowed_phrases_under_the_right_label():
    big = ("Swimming pool, gym, sauna, jacuzzi, spa, elevator, parking, BBQ, rooftop, garden, security\n"
           "Balcony, bathtub, washing machine, dryer, fully furnished\n"
           "Sea view, river view, pets allowed, weekly cleaning, laundry service")
    text = text_of(big)
    assert text and foreign_phrases(text) == [], (text, foreign_phrases(text))
    assert len(text) <= 400, len(text)


def test_math_bold_post_is_read():
    """Facebook 'fancy font' posts (𝗣𝗢𝗢𝗟) are read after NFKC, like the rest of the app."""
    assert "hồ bơi" in labels("𝗦𝘄𝗶𝗺𝗺𝗶𝗻𝗴 𝗽𝗼𝗼𝗹 & 𝗴𝘆𝗺")


def test_allowed_table_matches_spec():
    """Guard for this folder: every label set is non-empty and disjoint (a phrase belongs to one group)."""
    seen = set()
    for group, phrases in ALLOWED.items():
        assert phrases and not (phrases & seen), group
        seen |= phrases
