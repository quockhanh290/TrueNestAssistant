"""MULTICITY2 lượt 2a — cities.py nền (đặc tả .coord/multicity2/spec.md mục 2).

Mỗi khoá mới của Đà Nẵng phải bằng đúng giá trị đang viết cứng trên main 91181d6 (neo trong
mc2_common, chép tay từ code main, không đọc lại từ cities.py). Thành phố giả thứ hai đăng ký
bằng register_city với các khoá mới; thiếu khoá thì có mặc định trung tính.

Trên main 91181d6: các test API mới ĐỎ; test canh (registry quận, golden) XANH.
"""
import hashlib
import os
import subprocess
import sys

import pytest

import mc2_common as mc

from geo import cities  # noqa: E402  (cities.py has no side effect: no DB, no bot)


def need(name):
    fn = getattr(cities, name, None)
    assert callable(fn), f"cities.{name} chưa có (spec mục 2)"
    return fn


@pytest.fixture
def fake(tmp_path):
    mc.register_fake(cities, tmp_path)
    yield mc.FAKE
    mc.unregister_fake(cities)


@pytest.fixture
def bare_fake(tmp_path):
    """The made-up city registered with the OLD signature only (no new keys): defaults apply."""
    mc.register_fake(cities, tmp_path, with_extras=False)
    yield mc.FAKE
    mc.unregister_fake(cities)


# ---------------------------------------------------------------- guards (green on main)

def test_guard_registry_districts_still_the_seven():
    assert cities.DEFAULT_CITY == mc.DN
    assert tuple(cities.city_info()["districts"]) == mc.DN_DISTRICTS
    assert tuple(cities.city_info()["aliases"]) == ("da nang",)


def test_guard_golden_file_untouched():
    digest = hashlib.sha256(mc.GOLDEN.read_bytes()).hexdigest()
    assert digest == mc.GOLDEN_SHA256, "golden_multicity1.json must never be rebuilt"


GOLDEN_GATE_LIMIT_S = 1500


def _own_hang_limit(seconds):
    """The child golden run took 187-600 s (598 s on a busy machine, 11/11), over the suite-wide
    180 s hang guard in tests/conftest.py, which then killed this pytest run with exit 1 and no
    output. Re-arm the guard for this test only; it is still a hang guard."""
    import faulthandler
    import tempfile
    faulthandler.cancel_dump_traceback_later()
    dump = open(os.path.join(tempfile.gettempdir(), "truenest_hang_dump.txt"), "a", encoding="utf-8")
    dump.write(f"HANG > {seconds}s in test_guard_golden_gate_of_multicity1_still_green\n")
    dump.flush()
    faulthandler.dump_traceback_later(seconds, exit=True, file=dump)


def test_guard_golden_gate_of_multicity1_still_green():
    """Re-runs the golden gate that already exists (same node ids), in its own process."""
    _own_hang_limit(GOLDEN_GATE_LIMIT_S)
    gate = mc.ROOT / "tests" / "acceptance" / "multicity1" / "test_multicity1.py"
    keys = ("anchor_is_from_main or text_readers_unchanged or areas_match_unchanged or "
            "area_levels_unchanged or every_catalogue_reads_the_same or rentindanang_posts_read_the_same "
            "or city_catalog_is_the_one_lookup")
    # A child pytest must not inherit this run's xdist/pytest worker variables or its temp DB.
    env = {k: v for k, v in os.environ.items() if not k.startswith(("PYTEST_", "BOT_DB_PATH"))}
    env["PYTHONIOENCODING"] = "utf-8"
    # The child has the same 180 s per-test guard; on a busy machine one golden test passed it and
    # the child died after '..' with rc 1 and no output (11/11). Give it a per-test hang guard
    # below this test's own; the subprocess timeout still bounds the whole child.
    env["TEST_HANG_LIMIT"] = str(GOLDEN_GATE_LIMIT_S - 300)
    run = subprocess.run([sys.executable, "-m", "pytest", str(gate), "-q", "-p", "no:cacheprovider",
                          "-k", keys], cwd=str(mc.ROOT), env=env, capture_output=True, text=True,
                         encoding="utf-8", errors="replace", timeout=GOLDEN_GATE_LIMIT_S)
    tail = (run.stdout or "")[-1500:] + (run.stderr or "")[-500:]
    assert run.returncode == 0, tail
    assert " passed" in tail and "deselected" in tail, tail   # ran something, not everything skipped


# ---------------------------------------------------------------- public fold and slug

@pytest.mark.parametrize("raw,folded", [
    ("Đà Nẵng", "da nang"), ("Ngũ Hành Sơn", "ngu hanh son"), ("HÒA VANG", "hoa vang"),
    ("", ""), (None, ""),
])
def test_fold_is_public(raw, folded):
    assert need("fold")(raw) == folded


def test_district_slug_gives_the_callback_codes_used_today():
    slug = need("district_slug")
    assert tuple(slug(d) for d in mc.DN_BUTTONS) == mc.DN_BUTTON_CODES
    assert slug("Bắc Thử") == "bac_thu"


# ---------------------------------------------------------------- Da Nang values = main

def test_districts_and_fold_map():
    assert need("districts")() == mc.DN_DISTRICTS
    by_fold = need("district_by_fold")()
    assert by_fold == mc.DN_FOLDED
    assert tuple(by_fold.values()) == mc.DN_DISTRICTS      # registry order


def test_district_priority_is_the_parser_order():
    assert tuple(need("district_priority")()) == mc.DN_PRIORITY


def test_adjacency_equals_feat_match_table():
    adj = need("district_adjacency")()
    assert {k: tuple(v) for k, v in adj.items()} == mc.DN_ADJACENCY
    assert list(adj) == list(mc.DN_ADJACENCY)                  # same key order
    assert "Hòa Vang" not in adj                               # no neighbour bonus today


def test_translit_equals_offtopic_table():
    tr = need("district_translit")()
    assert {k: tuple(v) for k, v in tr.items()} == mc.DN_TRANSLIT


def test_abbrev_equals_utils_codes():
    ab = need("district_abbrev")()
    assert dict(ab) == mc.DN_ABBREV and list(ab) == list(mc.DN_ABBREV)


def test_buttons_examples_address():
    assert tuple(need("button_districts")()) == mc.DN_BUTTONS
    assert tuple(need("example_districts")()) == mc.DN_EXAMPLES
    ex = need("example_district")
    assert ex() == "Sơn Trà" and ex(index=1) == "Hải Châu" and ex(index=2) == "Sơn Trà"
    assert need("example_address")() == mc.DN_EXAMPLE_ADDRESS


def test_center_and_beach():
    assert need("city_center_district")() == mc.DN_CENTER
    assert tuple(need("beach_districts")()) == mc.DN_BEACH


def test_ward_origin_and_history():
    assert need("ward_origin")() == mc.DN_WARD_ORIGIN
    assert dict(need("ward_history")()) == mc.DN_WARD_HISTORY
    assert dict(need("ward_history_no_target")()) == mc.DN_WARD_NO_TARGET


def test_neighbour_fixed_places_and_name_forms():
    assert tuple(need("neighbour_places")()) == mc.DN_NEIGHBOURS
    fixed = need("fixed_places")()
    assert {k: dict(v) for k, v in fixed.items()} == mc.DN_FIXED_PLACES
    assert tuple(need("city_name_forms")()) == mc.DN_NAME_FORMS


def test_every_value_of_a_new_key_is_a_da_nang_district():
    """Data sanity: a typo in one name would silently drop a rule."""
    dn = set(mc.DN_DISTRICTS)
    adj = need("district_adjacency")()
    assert all(k in dn and set(v) <= dn for k, v in adj.items())
    assert set(need("district_translit")()) <= dn
    assert set(need("district_abbrev")().values()) <= dn
    assert set(need("button_districts")()) <= dn and set(need("example_districts")()) <= dn
    assert need("city_center_district")() in dn and set(need("beach_districts")()) <= dn


def test_returned_tables_cannot_change_the_registry():
    for name in ("district_adjacency", "district_translit", "district_abbrev", "district_by_fold",
                 "ward_history", "fixed_places"):
        got = need(name)()
        try:
            got["Xx"] = ("Yy",)
        except TypeError:
            pass                                               # read-only mapping is fine too
        assert "Xx" not in need(name)(), name


def test_unknown_city_raises_valueerror():
    for name in ("districts", "district_adjacency", "district_translit", "district_abbrev",
                 "button_districts", "example_districts", "example_address", "ward_origin",
                 "neighbour_places", "city_name_forms"):
        with pytest.raises(ValueError):
            need(name)("nowhere")


# ---------------------------------------------------------------- unions over every city

def test_unions_read_the_registry_at_call_time(fake):
    folded = need("all_folded_districts")()
    assert {"son tra", "hai chau", "bac thu", "nam thu", "tay thu"} <= set(folded)
    places = need("all_folded_place_words")()
    assert {"hoi an", "lang thu", "son tra", "tay thu"} <= set(places)
    translit = need("all_district_translit")()
    assert {"선짜", "박트", "北试"} <= set(translit)
    aliases = need("all_city_aliases")()
    assert {"da nang", "thanh pho thu"} <= set(aliases)


def test_unions_forget_an_unregistered_city(tmp_path):
    mc.register_fake(cities, tmp_path)
    mc.unregister_fake(cities)
    assert "bac thu" not in set(need("all_folded_districts")())
    assert "박트" not in set(need("all_district_translit")())


# ---------------------------------------------------------------- the second city

def test_second_city_reads_back_its_own_values(fake):
    assert need("districts")(fake) == mc.FAKE_DISTRICTS
    assert need("district_by_fold")(fake) == {"bac thu": "Bắc Thử", "nam thu": "Nam Thử", "tay thu": "Tây Thử"}
    assert {k: tuple(v) for k, v in need("district_adjacency")(fake).items()} == mc.FAKE_EXTRAS["district_adjacency"]
    assert dict(need("district_abbrev")(fake)) == mc.FAKE_EXTRAS["district_abbrev"]
    assert tuple(need("button_districts")(fake)) == ("Nam Thử", "Bắc Thử")
    assert need("example_district")(fake) == "Tây Thử"
    assert need("example_address")(fake) == "Tháp Thử, Tây Thử"
    assert need("ward_origin")(fake) == "thuthu_old"
    assert tuple(need("city_name_forms")(fake)) == ("thanh pho thu", "thanh pho thanh pho thu")
    values = [need(n)(fake) for n in ("districts", "district_adjacency", "district_translit",
                                       "district_abbrev", "button_districts", "example_districts",
                                       "example_address", "city_center_district", "beach_districts",
                                       "ward_history", "neighbour_places", "fixed_places")]
    assert mc.leaked(values) == []
    # Da Nang is untouched by the registration.
    assert need("district_adjacency")() and dict(need("district_abbrev")()) == mc.DN_ABBREV


def test_second_city_without_new_keys_gets_neutral_defaults(bare_fake):
    c = bare_fake
    assert dict(need("district_adjacency")(c)) == {}
    assert dict(need("district_translit")(c)) == {}
    assert tuple(need("button_districts")(c)) == mc.FAKE_DISTRICTS
    assert tuple(need("example_districts")(c)) == mc.FAKE_DISTRICTS[:1]
    assert need("example_address")(c) == mc.FAKE_DISTRICTS[0]
    assert need("city_center_district")(c) is None
    assert tuple(need("beach_districts")(c)) == ()
    assert need("ward_origin")(c) == "thuthu_old"
    assert dict(need("ward_history")(c)) == {} and dict(need("fixed_places")(c)) == {}
    assert tuple(need("neighbour_places")(c)) == ()
    assert tuple(need("district_priority")(c)) == mc.FAKE_DISTRICTS
    assert dict(need("district_abbrev")(c)) == {"bt": "Bắc Thử", "nt": "Nam Thử", "tt": "Tây Thử"}
    values = [need(n)(c) for n in ("district_adjacency", "button_districts", "example_districts",
                                    "example_address", "district_abbrev", "district_priority")]
    assert mc.leaked(values) == []


def test_register_city_refuses_an_unknown_key(tmp_path):
    with pytest.raises((ValueError, TypeError)):
        cities.register_city(mc.FAKE, name_vi="X", name_en="X", aliases=("x",),
                             districts=("Bắc Thử",), data_dir=str(tmp_path),
                             files=mc.fake_files(tmp_path), district_neighbours={})
    assert mc.FAKE not in cities.CITIES
    # and the new keys are accepted (red on main: TypeError)
    mc.register_fake(cities, tmp_path)
    try:
        assert mc.FAKE in cities.CITIES
    finally:
        mc.unregister_fake(cities)


def test_register_city_refuses_a_value_outside_its_districts(tmp_path):
    """A key naming a district the city does not have is a data error, refused at registration."""
    need("district_adjacency")
    with pytest.raises(ValueError):
        cities.register_city(mc.FAKE, name_vi="X", name_en="X", aliases=("x",),
                             districts=("Bắc Thử",), data_dir=str(tmp_path),
                             files=mc.fake_files(tmp_path), button_districts=("Sơn Trà",))
    assert mc.FAKE not in cities.CITIES
