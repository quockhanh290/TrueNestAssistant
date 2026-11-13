"""MULTICITY2 lượt 2b — bảng tra đọc từ cities.py (đặc tả .coord/multicity2/spec.md mục 3).

Tệp 2b: parser.py, market_cells.py, utils.py, locations.py, feat_match.py, offtopic.py,
listing_codes.py. Sau lượt: không còn tên quận / tên thành phố Đà Nẵng viết trong code (ngoài
chú thích, docstring, khối __main__); hằng cũ giữ tên và giá trị cho Đà Nẵng; hàm nhận city
thì thành phố giả đi qua không lòi tên quận Đà Nẵng.

Trên main 91181d6: quét nguồn + thành phố giả ĐỎ; canh hằng + hành vi Đà Nẵng XANH.
"""
import os

import pytest

import mc2_common as mc

os.environ["LISTING_AI"] = "0"

from geo import cities  # noqa: E402
from broker_clients import feat_match  # noqa: E402
from listings import listing_codes  # noqa: E402
from geo import locations  # noqa: E402
from geo import market_cells  # noqa: E402
from moderation import offtopic  # noqa: E402
from intake import parser as post_reader  # noqa: E402
from core import utils  # noqa: E402


@pytest.fixture
def fake(tmp_path):
    mc.register_fake(cities, tmp_path)
    locations.reload()
    yield mc.FAKE
    mc.unregister_fake(cities)


# ================================================================ source scan (red on main)

@pytest.mark.parametrize("name", mc.FILES_2B)
def test_no_da_nang_name_written_in_code(name):
    path = mc.ROOT / name
    assert path.is_file(), path
    hits = mc.hits_in(path, mc.dn_words())
    assert hits == [], f"{name}: {sorted(set((l, w) for _, l, w in hits))[:20]}"


def test_scan_list_is_not_empty_and_scanner_sees_a_planted_name(tmp_path):
    assert len(mc.FILES_2B) == 7
    words = mc.dn_words()
    assert {"Sơn Trà", "son tra", "son_tra", "sontra", "Hòa Vang", "hoi an", "da nang",
            "danang_old"} <= words
    planted = tmp_path / "planted.py"
    planted.write_text('"""Sơn Trà in a docstring is fine."""\n# Hải Châu in a comment is fine\n'
                       'X = "nha o hai chau"\n', encoding="utf-8")
    assert [(l, w) for _, l, w in mc.hits_in(planted, words)] == [(3, "hai chau")]


# ================================================================ constants keep name + value (green)

def test_guard_module_constants_keep_their_da_nang_values():
    assert list(post_reader.DISTRICTS) == list(mc.DN_PRIORITY)
    assert dict(post_reader.DISTRICT_ALIASES) == {mc.fold(d): d for d in mc.DN_PRIORITY}
    assert list(post_reader.DISTRICT_ALIASES) == [mc.fold(d) for d in mc.DN_PRIORITY]
    assert dict(market_cells.DISTRICT_KEYS) == mc.DN_FOLDED
    assert dict(utils.DISTRICT_CODES) == mc.DN_ABBREV and list(utils.DISTRICT_CODES) == list(mc.DN_ABBREV)
    assert tuple(locations.OLD_DISTRICTS) == mc.DN_DISTRICTS
    assert {k: tuple(v) for k, v in feat_match.ADJACENT_DISTRICTS.items()} == mc.DN_ADJACENCY
    assert {k: tuple(v) for k, v in offtopic.LOCAL_DISTRICTS.items()} == mc.DN_TRANSLIT


# ================================================================ Da Nang behaviour pinned (green)

@pytest.mark.parametrize("text,expected", [
    ("Cho thuê căn hộ 2PN ở Sơn Trà", "Sơn Trà"),
    ("nha hai chau 10tr", "Hải Châu"),
    ("Son Tra District apartment", "Sơn Trà"),
    ("can ho ngu hanh son", "Ngũ Hành Sơn"),
    ("nhà Hòa Vang", "Hòa Vang"),
    ("Hoi An apartment", None),
    ("2PN Sơn Trà gần Hải Châu", "Sơn Trà"),
    ("lien chieu dist", "Liên Chiểu"),
])
def test_guard_parse_district_da_nang(text, expected):
    assert post_reader.parse_district(text)[0] == expected


def test_guard_locations_da_nang_rules():
    assert locations._district_name("Quận Hải Châu, Đà Nẵng") == "Hải Châu"
    assert locations._district_name("hai chau, thanh pho da nang") == "Hải Châu"
    assert locations.area_levels(ward="hoa minh")["ward"] == "Hòa Khánh"
    assert locations.area_levels(ward="thuan phuoc") == {"district": "Hải Châu", "ward": "Hải Châu"}
    assert locations.area_levels(ward="tho quang") == {"district": "Sơn Trà", "ward": "Sơn Trà"}
    assert locations.area_levels(ward="hoa lien") == {"district": "Hòa Vang", "ward": None}
    assert locations.guess_client_area("hoang sa") == {"district": "Sơn Trà", "ward": "Sơn Trà"}
    assert locations.guess_client_area("nhà ở Hoàng Sa Sơn Trà")["district"] == "Sơn Trà"
    assert locations.guess_client_area("hoi an hoac da nang") == {"district": None, "ward": None}
    assert locations.guess_client_area("Hội An or Đà Nẵng") == {"district": None, "ward": None}
    options = locations.client_area_options()
    assert options["districts"] == list(mc.DN_DISTRICTS)
    assert len(options["wards"]) == 15                         # measured on main 91181d6
    assert all(set(w["districts"]) <= set(mc.DN_DISTRICTS) for w in options["wards"])


def test_guard_market_cells_district_key():
    assert [market_cells._district_key(x) for x in ("Quận Sơn Trà", "huyen hoa vang", "Hội An")] \
        == ["son tra", "hoa vang", None]


def _score(listing_district, client_district="Hải Châu", city=None):
    lst = {"parsed": {"district": listing_district}}
    if city:
        lst["city"] = city
    return feat_match.score_match(lst, {"district": client_district})


def test_guard_neighbour_bonus_da_nang():
    same, near, far = _score("Hải Châu"), _score("Sơn Trà"), _score("Hòa Vang")
    assert same > near > far                                   # 36 > 27 > 18 on main
    assert _score("Liên Chiểu") == near                        # Hải Châu lists Liên Chiểu
    assert _score("Hải Châu", "Hòa Vang") < _score("Hòa Vang", "Hòa Vang")


@pytest.mark.parametrize("text,expected", [
    ("thời tiết hôm nay thế nào", "offtopic"),
    ("thời tiết Sơn Trà hôm nay", None),
    ("thời tiết hai chau", None),
    ("thời tiết Hội An", None),
    ("thời tiết 선짜", None),
    ("thời tiết Bắc Thử", "offtopic"),          # not a registered place
])
def test_guard_offtopic_da_nang(text, expected):
    assert offtopic.classify(text) == expected


@pytest.mark.parametrize("text,codes", [
    ("view núi Sơn Trà", ["mountain"]),
    ("view Ngũ Hành Sơn", []),                  # a district name is an address, not a view
    ("căn hộ Sơn Trà view biển", ["sea"]),
    ("view núi", ["mountain"]),
])
def test_guard_view_mountain_rule_da_nang(text, codes):
    assert [h["code"] for h in listing_codes.match_field("view", text)] == codes


# ================================================================ the second city (red on main)

def test_parse_district_reads_the_city(fake):
    assert post_reader.parse_district("cho thuê nhà ở Nam Thử", city=fake)[0] == "Nam Thử"
    assert post_reader.parse_district("can ho tay thu 2PN", city=fake)[0] == "Tây Thử"
    got = [post_reader.parse_district(t, city=fake) for t in
           ("2PN Sơn Trà 10tr", "nha hai chau", "Son Tra District", "Hòa Vang")]
    assert mc.leaked(got) == [], got
    # Da Nang still answers for its own city
    assert post_reader.parse_district("2PN Sơn Trà 10tr")[0] == "Sơn Trà"


def test_locations_district_name_strips_the_citys_own_name(fake):
    assert locations._district_name("Quận Bắc Thử, Thành phố Thử", fake) == "Bắc Thử"
    assert locations._district_name("quan nam thu, thanh pho thu", fake) == "Nam Thử"
    assert locations._district_name("Quận Hải Châu, Đà Nẵng", fake) is None


def test_client_area_options_per_city(fake):
    options = locations.client_area_options(city=fake)
    assert options["districts"] == list(mc.FAKE_DISTRICTS)
    assert [w["name"] for w in options["wards"]] == [mc.FAKE_WARD]
    assert options["wards"][0]["districts"] == ["Bắc Thử"]
    assert mc.leaked(options) == []
    assert locations.client_area_options()["districts"] == list(mc.DN_DISTRICTS)


def test_market_cells_district_key_per_city(fake):
    assert market_cells._district_key("Quận Tây Thử", city=fake) == "tay thu"
    assert market_cells._district_key("Quận Sơn Trà", city=fake) is None
    assert market_cells._district_key("Quận Sơn Trà") == "son tra"


def test_neighbour_bonus_follows_the_listing_city(fake):
    near = _score("Nam Thử", "Bắc Thử", city=fake)
    far = _score("Tây Thử", "Bắc Thử", city=fake)
    assert near > far
    # Da Nang neighbours give nothing inside the made-up city
    assert _score("Sơn Trà", "Hải Châu", city=fake) == _score("Hòa Vang", "Hải Châu", city=fake)
    assert _score("Sơn Trà", "Hải Châu") > _score("Hòa Vang", "Hải Châu")


def test_offtopic_knows_every_registered_city(fake):
    assert offtopic.classify("thời tiết Bắc Thử") is None          # district word of a city
    assert offtopic.classify("thời tiết 박트") is None              # its ko spelling
    assert offtopic.classify("thời tiết Làng Thử") is None         # its neighbour place
    assert offtopic.classify("thời tiết hôm nay thế nào") == "offtopic"
    assert offtopic.classify("thời tiết Sơn Trà hôm nay") is None   # Da Nang still counts


def test_offtopic_forgets_an_unregistered_city(tmp_path):
    mc.register_fake(cities, tmp_path)
    assert offtopic.classify("thời tiết Bắc Thử") is None
    mc.unregister_fake(cities)
    assert offtopic.classify("thời tiết Bắc Thử") == "offtopic"


def test_call_sites_read_cities():
    """The constants are derived, not retyped: each 2b file names the cities API it needs."""
    import ast
    expected = {
        "intake/parser.py": {"district_priority", "all_city_aliases"},
        "geo/market_cells.py": {"district_by_fold"},
        "core/utils.py": {"district_abbrev"},
        "geo/locations.py": {"ward_origin", "ward_history", "ward_history_no_target",
                         "neighbour_places", "fixed_places", "city_name_forms"},
        "broker_clients/feat_match.py": {"district_adjacency"},
        "moderation/offtopic.py": {"district_translit", "all_folded_place_words", "all_district_translit"},
        "listings/listing_codes.py": {"all_folded_districts"},
    }
    for name, attrs in expected.items():
        tree = ast.parse((mc.ROOT / name).read_text(encoding="utf-8"))
        used = {n.attr for n in ast.walk(tree)
                if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "cities"}
        assert attrs <= used, f"{name} missing {sorted(attrs - used)}"
