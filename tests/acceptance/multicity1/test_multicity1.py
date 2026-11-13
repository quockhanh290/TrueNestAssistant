"""MULTICITY1 acceptance tests (gate rule G1). Spec: .coord/multicity/_task_multicity1.md.

Level 1: a city exists in the data and in matching, and nobody sees any difference.
Run from the repository root:
    python -m pytest .coord/multicity/tests/test_multicity1.py -q

Group A is the anchor: green on main dcc232c and still green on 21604db (no data file and
no reader changed between them), must stay green. Its expected values are in
golden_multicity1.json, built once on main by build_golden.py; never rebuild it on a tree
with the lane's code. Every other group is red on main by AssertionError, except the few
marked "green today": they guard a fixture or a thing that must stay absent.

Second-city tests use a made-up city with made-up names, written to tmp_path, so they
prove the lookup is really per city without any real data for a second city. A ward or
district of a second city cannot be saved at level 1 (db/validate.py catalog_location reads
the default city), so the edit tests move a listing by street and building name.

Owner decision 31/10 number 2 is tested: an edited address moves the city only when it
points clearly to one city. Which city a NEW listing gets when two cities match is still
open for level 3; nothing here pins it beyond "no error".
"""
import hashlib
import importlib.util
import json
import os
import re
import sqlite3
import sys
from pathlib import Path

import pytest

_HERE = Path(__file__).resolve().parent
_ROOT = _HERE.parents[2]   # same depth in .coord/multicity/tests and tests/acceptance/multicity1
for _p in (str(_ROOT), str(_ROOT / "tests"), str(_HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

os.environ["LISTING_AI"] = "0"

import test_flows as tf  # noqa: E402,F401  (sets a temp BOT_DB_PATH before config is read)
sys.path.insert(0, str(_ROOT / "webapp"))
import api  # noqa: E402
import api_clients_deals as api_clients  # noqa: E402
import db  # noqa: E402
import golden_common as gc  # noqa: E402
from geo import locations  # noqa: E402
from intake import parser as post_reader  # noqa: E402
from core import schema  # noqa: E402
from db import gate, listings as db_listings, match, matching, renter, renter_scan  # noqa: E402
from db import migrate as db_migrate  # noqa: E402

GOLDEN = json.loads((_HERE / "golden_multicity1.json").read_text(encoding="utf-8"))
OLD_SCHEMA = (_HERE / "old_schema_dcc232c.sql").read_text(encoding="utf-8")
FROZEN_DB = (_HERE / "frozen_db_2026-11-01.sql").read_text(encoding="utf-8")
# Rows in the real DB on 1/11/2026, frozen by build_frozen_db.py. The columns fill 18 of the
# owner's 19 rows: the 19th is the share page, which needs no column (spec, Measured).
FROZEN_ROWS = {"tg_listings": 14, "clients": 1, "brokers": 3, "renter_requests": 0,
               "renter_drafts": 0, "share_pages": 1, "match_requests": 0}
FAKE = "testcity"
OTHER = "othercity"     # a value in a city column, never registered, for filter tests
PARSED = {"price_vnd": 10_000_000, "bedrooms": 2, "district": "Hải Châu",
          "property_type": "apartment"}
NEED = {"min_price": 5_000_000, "max_price": 12_000_000, "bedrooms": 2, "district": "Hải Châu"}


def cities_module():
    try:
        from geo import cities
    except ImportError as exc:
        raise AssertionError("cities.py is missing (spec section 2)") from exc
    return cities


def needs(obj, name):
    assert hasattr(obj, name), f"{getattr(obj, '__name__', obj)}.{name} is missing"
    return getattr(obj, name)


@pytest.fixture
def fresh():
    path = os.environ["BOT_DB_PATH"]
    if os.path.exists(path):
        os.remove(path)
    db.init_db()
    renter.migrate(None)
    return path


def sql(query, args=()):
    conn = sqlite3.connect(os.environ["BOT_DB_PATH"])
    try:
        cursor = conn.execute(query, args)
        rows = cursor.fetchall()
        conn.commit()
        return rows
    finally:
        conn.close()


def columns(path, table):
    conn = sqlite3.connect(path)
    try:
        return {row[1] for row in conn.execute(f"PRAGMA table_info({table})")}
    finally:
        conn.close()


def has_city_columns():
    path = os.environ["BOT_DB_PATH"]
    assert "city" in columns(path, "tg_listings"), "tg_listings.city is missing"
    assert "city" in columns(path, "clients"), "clients.city is missing"


def put_listing_in(listing_id, city):
    has_city_columns()
    sql("UPDATE tg_listings SET city=? WHERE id=?", (city, listing_id))


def put_client_in(client_id, city):
    has_city_columns()
    sql("UPDATE clients SET city=? WHERE id=?", (city, client_id))


# ---------------------------------------------------------------- A: anchor, green on main

def test_anchor_is_from_main_and_not_trivial():
    assert GOLDEN["commit"].startswith("dcc232c")
    counts = GOLDEN["counts"]
    assert counts["texts"] > 5000 and counts["payloads"] > 100 and counts["rid_posts"] > 9000
    assert 0 < GOLDEN["pairs_true"] < counts["pairs"]
    assert len(set(GOLDEN["text_outputs"])) > 100, "outputs all alike: the digest proves nothing"


def test_text_readers_unchanged_on_a_sample():
    """First 400 stable inputs: a cheap early red, so a mutation does not wait for all 13,323."""
    unstable = set(GOLDEN["hash_order_texts"])
    sample = [i for i in range(len(GOLDEN["texts"])) if i not in unstable][:400]
    assert len(sample) == 400
    wrong = [GOLDEN["texts"][i] for i in sample
             if gc.digest(gc.text_outputs(locations, GOLDEN["texts"][i])) != GOLDEN["text_outputs"][i]]
    assert not wrong, f"{len(wrong)} of 400 changed, first: {wrong[:5]}"


def test_text_readers_unchanged_on_frozen_inputs():
    # find_street_in_text breaks a tie of equal length by set order, so a few inputs change
    # with the hash seed on main itself. Those were listed on main and are left out.
    unstable = set(GOLDEN["hash_order_texts"])
    wrong = [text for i, (text, want) in enumerate(zip(GOLDEN["texts"], GOLDEN["text_outputs"]))
             if i not in unstable and gc.digest(gc.text_outputs(locations, text)) != want]
    assert not wrong, f"{len(wrong)} of {len(GOLDEN['texts'])} changed, first: {wrong[:5]}"


def test_areas_match_unchanged_on_every_pair():
    result = gc.pair_outputs(locations, GOLDEN["payloads"])
    assert result.count("1") == GOLDEN["pairs_true"]
    assert gc.digest(result) == GOLDEN["pairs_digest"]


def test_area_levels_unchanged():
    assert gc.digest(gc.level_outputs(locations, GOLDEN["payloads"])) == GOLDEN["levels_digest"]


def test_every_catalogue_reads_the_same():
    now = gc.catalogue_digests()
    changed = [key for key, want in GOLDEN["catalogues"].items() if now.get(key) != want]
    assert not changed, changed


def _own_hang_limit(seconds):
    """This test reads 9,960 posts x 4 readers: 242 s measured on 9/11 (idle machine), over the
    suite-wide 180 s hang guard in tests/conftest.py, which then killed the whole pytest run with
    exit 1 and no output. Re-arm the guard for this test only; it is still a hang guard."""
    import faulthandler
    import tempfile
    faulthandler.cancel_dump_traceback_later()
    dump = open(os.path.join(tempfile.gettempdir(), "truenest_hang_dump.txt"), "a", encoding="utf-8")
    dump.write(f"HANG > {seconds}s in test_rentindanang_posts_read_the_same\n")
    dump.flush()
    faulthandler.dump_traceback_later(seconds, exit=True, file=dump)


def test_rentindanang_posts_read_the_same():
    """9,960 real posts, read-only. A missing corpus fails: it must not pass silently."""
    assert os.path.exists(gc.RID_DB), "corpus missing: " + gc.RID_DB
    _own_hang_limit(1200)
    rows = gc.rid_rows()
    assert len(rows) == GOLDEN["counts"]["rid_posts"]
    drifted, wrong = [], []
    unstable = set(GOLDEN["hash_order_rid"])       # same tie as above, listed on main
    for row_id, text in rows:
        key, want = GOLDEN["rid"][str(row_id)]
        if key != gc.text_key(text):
            drifted.append(row_id)
        elif row_id not in unstable and gc.digest(gc.text_outputs(locations, text)) != want:
            wrong.append(row_id)
    assert not drifted, f"corpus itself changed, {len(drifted)} rows"
    assert not wrong, f"{len(wrong)} posts read differently, ids {wrong[:10]}"


def test_a_listing_dict_without_city_still_matches():
    """Old dicts and test rows have no city: both sides count as the default."""
    listing = {"parsed": dict(PARSED)}
    client = {"district": "Hải Châu", "bedrooms": 2}
    assert matching._passes_hard(listing, client) is True


def _keys(value):
    if isinstance(value, dict):
        for key, item in value.items():
            yield key
            yield from _keys(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _keys(item)


def test_mini_app_json_gains_no_city_key(fresh):
    """Decision 1 at the API layer. Green today, and it can fail today: the columns are added
    here when the lane has not added them, so a handler that dumps a whole row shows the key.
    Exact key names: "electricity_price" must not count."""
    for table, column in (("tg_listings", "city"), ("tg_listings", "city_source"),
                          ("clients", "city"), ("brokers", "default_city")):
        if column not in columns(fresh, table):
            sql(f"ALTER TABLE {table} ADD COLUMN {column} TEXT NOT NULL DEFAULT 'danang'")
    listing, client = world()
    bodies = {"listings": api.get_listings(1001), "listing": api.get_listing(1001, listing),
              "matches": api.get_client_matches(1001, client),
              "listing_clients": api.get_listing_clients(1001, listing),
              "send_listings": api.send_listings(1001, client),
              "send_clients": api.send_clients(1001), "today": api.get_today(1001),
              "clients": api_clients.list_clients_api(1001),
              "client": api_clients.get_client_api(1001, client),
              "profile": api_clients.get_profile_api(1001)}
    leaked = {}
    for name, body in bodies.items():
        keys = set(_keys(body))
        assert keys, f"{name}: empty body proves nothing"
        leaked[name] = keys & {"city", "city_source", "default_city"}
    assert not any(leaked.values()), leaked


def test_public_propose_page_gets_no_city():
    """Green today. The hold-on-submit page shows only the allowed list (webapp/api.py:1240)."""
    criteria = match.public_request_criteria(
        {"requirements_snapshot": {"budget_max": 9, "city": OTHER}})
    assert criteria == {"budget_max": 9}


# ---------------------------------------------------------------- B: schema and migration

def old_db(tmp_path):
    """A DB as main dcc232c leaves it, with rows in every table that gets a column."""
    path = str(tmp_path / "old.db")
    conn = sqlite3.connect(path)
    conn.executescript(OLD_SCHEMA)
    conn.execute("INSERT INTO brokers (user_id, username, status, created_at, updated_at)"
                 " VALUES (1001,'a','active',1,1), (-900000001,NULL,'virtual',1,1)")
    conn.executemany(
        "INSERT INTO tg_listings (id, broker_id, parsed, status, confirmed_at, created_at, updated_at)"
        " VALUES (?,1001,?,'submitted',1,1,1)",
        [(f"tg:{i}", json.dumps(dict(PARSED), ensure_ascii=False)) for i in range(5)])
    conn.execute("INSERT INTO clients (id, broker_id, name, status, created_at, updated_at)"
                 " VALUES ('cli:1',1001,'K','new',1,1)")
    conn.execute("INSERT INTO renter_requests (id, renter_telegram_id, status, created_at, expires_at)"
                 " VALUES ('rr:1',5,'open',1,2)")
    conn.commit()
    conn.close()
    return path


SNAPSHOT_TABLES = ("tg_listings", "clients", "brokers", "renter_requests",
                   "renter_drafts", "share_pages", "match_requests")
CITY_KEYS = {"city", "city_source", "default_city"}


def old_columns(path):
    """Columns of each table before the migration, read once from the DB under test. db.migrate
    also runs renter.migrate, which adds columns of its own (renter_requests.board_text_hash on
    the dcc232c schema); a digest over SELECT * would change for that reason alone."""
    out = {table: sorted(columns(path, table) - CITY_KEYS) for table in SNAPSHOT_TABLES}
    assert all(out.values()), out      # an empty list would make every digest equal
    return out


def snapshot(path, keep):
    """Digest of every row of every table, over the given columns only."""
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    out = {}
    try:
        for table, names in keep.items():
            listed = ", ".join(f'"{name}"' for name in names)
            rows = [dict(row) for row in conn.execute(f"SELECT {listed} FROM {table} ORDER BY {listed}")]
            out[table] = (len(rows), hashlib.sha256(
                json.dumps(rows, sort_keys=True, default=str).encode()).hexdigest())
    finally:
        conn.close()
    return out


def test_snapshot_sees_an_old_value_change_and_ignores_a_new_column(tmp_path):
    """Green today. Guards the helper: a digest that cannot change proves nothing."""
    path = old_db(tmp_path)
    keep = old_columns(path)
    before = snapshot(path, keep)
    conn = sqlite3.connect(path)
    conn.execute("ALTER TABLE renter_requests ADD COLUMN added_later TEXT DEFAULT 'x'")
    conn.commit()
    assert snapshot(path, keep) == before          # a new column does not count
    conn.execute("UPDATE clients SET name='changed'")
    conn.commit()
    conn.close()
    after = snapshot(path, keep)
    assert after["clients"] != before["clients"]   # an old value does


def test_old_schema_has_no_city():
    # Guards the fixture: a schema file taken from new code would make the migration tests empty.
    assert not re.search(r"(default_)?city", OLD_SCHEMA)


@pytest.mark.parametrize("table,column,expected", [
    ("tg_listings", "city", "danang"), ("tg_listings", "city_source", "migrated"),
    ("clients", "city", "danang"),
    ("brokers", "default_city", "danang"), ("renter_requests", "city", "danang")])
def test_migration_fills_the_default(tmp_path, table, column, expected):
    path = old_db(tmp_path)
    db_migrate.main(path)
    assert column in columns(path, table), f"{table}.{column} is missing"
    conn = sqlite3.connect(path)
    values = {row[0] for row in conn.execute(f"SELECT {column} FROM {table}")}
    conn.close()
    assert values == {expected}


def test_migration_keeps_every_old_value_and_can_run_twice(tmp_path):
    path = old_db(tmp_path)
    keep = old_columns(path)
    before = snapshot(path, keep)
    db_migrate.main(path)
    assert "city" in columns(path, "tg_listings"), "tg_listings.city is missing"
    assert snapshot(path, keep) == before
    first = sqlite3.connect(path).execute(
        "SELECT type, name, sql FROM sqlite_master ORDER BY 1, 2").fetchall()
    db_migrate.main(path)
    assert snapshot(path, keep) == before
    second = sqlite3.connect(path).execute(
        "SELECT type, name, sql FROM sqlite_master ORDER BY 1, 2").fetchall()
    assert first == second


def test_migration_on_a_frozen_copy_of_the_real_db(tmp_path):
    """Frozen shape of the real DB, personal text removed: the count cannot drift."""
    path = str(tmp_path / "copy.db")
    conn = sqlite3.connect(path)
    conn.executescript(FROZEN_DB)
    conn.close()
    keep = old_columns(path)
    before = snapshot(path, keep)
    assert {table: count for table, (count, _digest) in before.items()} == FROZEN_ROWS
    db_migrate.main(path)
    assert "city" in columns(path, "tg_listings"), "tg_listings.city is missing"
    assert snapshot(path, keep) == before
    assert not {"city"} & columns(path, "share_pages")
    conn = sqlite3.connect(path)
    filled = 0
    for table, column, want in (("tg_listings", "city", "danang"),
                                ("tg_listings", "city_source", "migrated"),
                                ("clients", "city", "danang"),
                                ("brokers", "default_city", "danang")):
        rows = [row[0] for row in conn.execute(f"SELECT {column} FROM {table}")]
        assert set(rows) == {want}, (table, column)
        filled += len(rows) if column != "city_source" else 0
    conn.close()
    assert filled == 18


def test_fresh_db_has_the_columns(fresh):
    assert "city" in columns(fresh, "tg_listings")
    assert "city_source" in columns(fresh, "tg_listings")
    assert "city" in columns(fresh, "clients")
    assert "default_city" in columns(fresh, "brokers")


# ---------------------------------------------------------------- C: one lookup, per city

FAKE_WARD, FAKE_DISTRICT, FAKE_BUILDING, FAKE_STREET = "Thử Hai", "Thử Một", "Thử Ba Tower", "Thử Chín"


SHARED_STREET = "Trần Phú"     # a real Da Nang street that the made-up city also has


def register_fake_city(tmp_path, streets):
    cities = cities_module()
    register = needs(cities, "register_city")
    files = {"locations": "l.json", "ward_map": "w.json", "ward_aliases": "a.json",
             "legacy_catalog": "c.json", "street_conflicts": "s.json",
             "building_catalog": "b.json", "buildings": "bs.json", "client_landmarks": "m.json",
             "street_district_learned": "d.json", "street_ward_learned": "e.json",
             "street_district_counts": "f.json"}
    payload = {
        "locations": {"admin_units": [{"name": FAKE_WARD, "type": "ward"}],
                      "legacy_districts": [{"name": FAKE_DISTRICT}],
                      "streets": [{"name": name} for name in streets],
                      "projects_buildings": [{"name": FAKE_BUILDING}],
                      "neighborhoods": [], "alleys": []},
        "ward_map": [{"new_unit": FAKE_WARD, "old_units": [], "old_districts": [FAKE_DISTRICT],
                      "origin": "test"}],
        "ward_aliases": [], "buildings": [], "client_landmarks": {},
        "building_catalog": {"buildings": []},
    }
    for name, filename in files.items():
        (tmp_path / filename).write_text(json.dumps(payload.get(name, {}), ensure_ascii=False),
                                         encoding="utf-8")
    register(FAKE, name_vi="Thành phố Thử", name_en="Test City", aliases=("thanh pho thu",),
             districts=(FAKE_DISTRICT,), data_dir=str(tmp_path), files=files)
    return cities


@pytest.fixture
def fake_city(tmp_path):
    cities = register_fake_city(tmp_path, [FAKE_STREET])
    yield FAKE
    cities.CITIES.pop(FAKE, None)
    locations.reload()


@pytest.fixture
def two_city_street(tmp_path):
    cities = register_fake_city(tmp_path, [FAKE_STREET, SHARED_STREET])
    yield FAKE
    cities.CITIES.pop(FAKE, None)
    locations.reload()


def admin_units_in_the_file():
    """Counted from the file itself, not through the reader under test (94 on 1/11/2026)."""
    raw = json.loads((_ROOT / "data" / "danang_locations.json").read_text(encoding="utf-8"))
    assert raw["admin_units"], "empty catalogue proves nothing"
    return len(raw["admin_units"])


def test_city_catalog_is_the_one_lookup():
    cities = cities_module()
    catalog = needs(locations, "city_catalog")(cities.DEFAULT_CITY)
    assert cities.DEFAULT_CITY == "danang"
    assert cities.known_cities() == ("danang",)
    assert len(catalog["admin_units"]) == admin_units_in_the_file()
    districts = tuple(needs(locations, "districts")("danang"))
    assert districts == tuple(locations.OLD_DISTRICTS)
    # Anchored on main as well: OLD_DISTRICTS may be derived from the registry, and then the
    # line above compares the registry with itself. M20 needs this line.
    assert gc.digest(list(districts)) == GOLDEN["catalogues"]["locations.OLD_DISTRICTS"]


def test_cities_module_contract_on_city_info_and_catalog_path():
    cities = cities_module()
    info = cities.city_info()
    assert info["code"] == "danang" and "da nang" in info["aliases"]
    assert os.path.exists(cities.catalog_path("locations"))
    with pytest.raises(ValueError):
        cities.city_info("nowhere")


@pytest.mark.parametrize("text,named", [
    ("căn hộ tại Đà Nẵng", ["danang"]),
    ("ĐÀ NẴNG, gần biển", ["danang"]),
    ("cho thue o da nang.", ["danang"]),
    ("xda nang", []),                  # inside a longer word on the left
    ("da nangx", []),                  # and on the right
    ("da nang2", []),
    ("da, nang", []),                  # the words are there, the phrase is not
    ("Hà Nội", []),
    ("", []),
    (None, []),
])
def test_cities_named_in_needs_the_whole_phrase(text, named):
    cities = cities_module()
    assert list(needs(cities, "cities_named_in")(text)) == named


def test_cities_named_in_with_two_cities_is_sorted_and_keeps_the_phrase_whole(fake_city):
    cities = cities_module()
    assert list(cities.cities_named_in("thành phố thử hoặc Đà Nẵng")) == sorted(["danang", fake_city])
    assert list(cities.cities_named_in("thanh pho thuan an")) == []   # "thu" inside "thuan"


@pytest.mark.parametrize("value,want", [
    ("danang", "danang"),
    ("", "fallback"),
    (None, "fallback"),
    ("nowhere", "fallback"),
    ("DANANG", "fallback"),            # a code is matched exactly: no folding here
    ("Danang", "fallback"),
    (" danang", "fallback"),           # and no trimming
    ("danang ", "fallback"),
])
def test_clean_city_takes_only_an_exact_registered_code(value, want):
    cities = cities_module()
    assert needs(cities, "clean_city")(value, "fallback") == want


def test_clean_city_falls_back_to_the_default_city():
    cities = cities_module()
    assert cities.clean_city(None) == "danang"
    assert cities.clean_city("nowhere") == "danang"


def test_register_city_refuses_a_code_already_taken(fake_city):
    """Decided for this lane on 1/11 (spec section 1): a silent overwrite would swap the
    catalogue of a live city with no error."""
    cities = cities_module()
    danang = dict(cities.city_info("danang"))
    theirs = dict(cities.city_info(fake_city))
    for code in (fake_city, "danang"):
        with pytest.raises(ValueError):
            cities.register_city(code, name_vi="Khác", name_en="Other", aliases=("khac",),
                                 districts=(), data_dir=".", files={})
    assert cities.city_info("danang") == danang
    assert cities.city_info(fake_city) == theirs


def test_unknown_city_is_refused_not_read_as_danang():
    cities_module()
    with pytest.raises(ValueError):
        needs(locations, "city_catalog")("nowhere")


def test_second_city_reads_only_its_own_catalogue(fake_city):
    locations.reload()                 # default city cached first: the two caches must not mix
    guess = locations.guess_area
    assert guess("phường " + FAKE_WARD, city=fake_city)["ward"] == FAKE_WARD
    assert guess("phường Hải Châu", city=fake_city) == {"district": None, "ward": None}
    assert locations.area_levels(FAKE_DISTRICT, None, city=fake_city)["district"] == FAKE_DISTRICT
    assert locations.find_street_in_text("12 " + FAKE_STREET, city=fake_city) == FAKE_STREET
    assert locations.areas_match({"ward": FAKE_WARD}, {"district": FAKE_DISTRICT}, city=fake_city)


def test_second_city_leaves_the_default_alone(fake_city):
    needs(locations, "city_catalog")(fake_city)
    assert locations.guess_area("phường " + FAKE_WARD) == {"district": None, "ward": None}
    assert locations.guess_area("phường Hải Châu")["ward"] == "Hải Châu"
    assert locations.areas_match({"ward": FAKE_WARD}, {"district": FAKE_DISTRICT}) is False
    assert tuple(locations.districts()) == tuple(locations.OLD_DISTRICTS)
    assert len(locations._load()["admin_units"]) == admin_units_in_the_file()


def _load_street_files():
    from ai import listing_ai
    listing_ai._LEARNED_STREET_DISTRICTS = None
    listing_ai._load_learned_streets()


def _load_map():
    from geo import map_geo
    map_geo._CATALOG = None
    map_geo.load_catalog()


def _load_buildings():
    # buildings._CATALOG_PATH is set once at import and is also the write path. A private copy
    # of the module runs that import under the spy and leaves the real module and its cache alone.
    spec = importlib.util.spec_from_file_location("_buildings_probe", _ROOT / "geo/buildings.py")
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
    probe.load_catalog()


def _load_landmarks():
    from broker_clients import client_request
    client_request._load_landmark_areas()
    client_request._load_building_areas()


def _load_normalize():
    from intake import normalize
    normalize._load_buildings()


def _load_locations():
    locations.reload()


def _load_validate():
    from db import validate
    validate.catalog_location("Hải Châu", "district")


@pytest.mark.parametrize("loader,names", [
    (_load_locations, {"locations", "ward_map", "ward_aliases", "legacy_catalog",
                       "street_conflicts", "building_catalog"}),
    (_load_street_files, {"street_district_learned", "street_ward_learned", "street_district_counts"}),
    (_load_map, {"locations", "ward_map"}),
    (_load_buildings, {"building_catalog"}),
    (_load_landmarks, {"client_landmarks", "building_catalog"}),
    (_load_normalize, {"buildings"}),
    (_load_validate, {"legacy_catalog"}),
])
def test_every_loader_asks_the_registry_for_its_file(monkeypatch, loader, names):
    cities = cities_module()
    real = needs(cities, "catalog_path")
    asked = set()

    def spy(name, city="danang"):
        asked.add(name)
        return real(name, city)

    monkeypatch.setattr(cities, "catalog_path", spy)
    loader()
    assert names <= asked, f"read without the registry: {sorted(names - asked)}"


# ---------------------------------------------------------------- D: city of a listing

@pytest.mark.parametrize("parsed,text,source", [
    ({}, "cho thuê căn hộ tại Đà Nẵng", "explicit"),
    ({}, "cho thue can ho o da nang", "explicit"),
    ({"ward": "An Hải"}, "", "ward"),
    ({"ward": "Hội An Tây"}, "", "ward"),
    ({"district": "Hải Châu"}, "", "district"),
    ({"district": "Quận Sơn Trà"}, "", "district"),
    ({"building_name": "Danang Golden Bay"}, "", "building"),
    ({"street": "12 Trần Phú"}, "", "street"),
])
def test_danang_clues(parsed, text, source):
    infer = needs(locations, "infer_city")
    result = infer(parsed, text)
    assert (result["city"], result["source"]) == ("danang", source)


@pytest.mark.parametrize("parsed,text", [
    ({}, ""), ({"district": "Quận 1"}, ""), ({"ward": "Bến Nghé"}, ""), ({}, "căn hộ 2PN giá 10tr"),
    ({"ward": None, "district": None, "building_name": "", "street": None}, "")])
def test_no_clue_with_one_city_stays_on_the_default(parsed, text):
    result = needs(locations, "infer_city")(parsed, text)
    assert (result["city"], result["source"]) == ("danang", "default")


def test_infer_city_works_with_no_parsed_at_all():
    infer = needs(locations, "infer_city")
    result = infer()
    assert (result["city"], result["source"], list(result["candidates"])) == ("danang", "default", [])
    assert infer(None)["source"] == "default"
    result = infer(None, "cho thuê tại Đà Nẵng")
    assert (result["city"], result["source"]) == ("danang", "explicit")


@pytest.mark.parametrize("parsed,text,city,source", [
    ({"ward": FAKE_WARD}, "tại Đà Nẵng", "danang", "explicit"),
    ({"ward": "An Hải"}, "ở thành phố thử", FAKE, "explicit"),
    ({"ward": "An Hải", "district": FAKE_DISTRICT}, "", "danang", "ward"),
    ({"ward": FAKE_WARD, "district": "Hải Châu"}, "", FAKE, "ward"),
    ({"district": FAKE_DISTRICT, "building_name": "Danang Golden Bay"}, "", FAKE, "district"),
    ({"district": "Hải Châu", "building_name": FAKE_BUILDING}, "", "danang", "district"),
    ({"building_name": FAKE_BUILDING, "street": "12 Trần Phú"}, "", FAKE, "building"),
    ({"building_name": "Danang Golden Bay", "street": "12 " + FAKE_STREET}, "", "danang", "building"),
    ({"street": "12 " + FAKE_STREET}, "", FAKE, "street"),
])
def test_clue_order_is_stated_city_ward_district_building_street(fake_city, parsed, text, city, source):
    result = locations.infer_city(parsed, text)
    assert (result["city"], result["source"]) == (city, source)


def test_broker_default_applies_only_when_there_is_no_clue(fake_city):
    assert locations.infer_city({}, "", default_city=fake_city)["city"] == fake_city
    assert locations.infer_city({"ward": "An Hải"}, "", default_city=fake_city)["city"] == "danang"
    assert locations.infer_city({}, "", default_city="nowhere")["city"] == "danang"


def test_the_stated_city_comes_from_the_post_text_only(fake_city):
    """No reader writes parsed city (spec section 4), so infer_city must not depend on it."""
    result = locations.infer_city({"city": "thành phố thử"}, "")
    assert (result["city"], result["source"]) == ("danang", "default")


# ---------------------------------------------------------------- E: real write paths

def test_new_listing_stores_its_city_and_where_it_came_from(fresh):
    has_city_columns()
    db.get_or_create_broker(1001, "a", "A")
    with_ward = db.create_listing(1001, parsed={"ward": "An Hải", "price_vnd": 9_000_000},
                                  status="submitted")
    no_clue = db.create_listing(1001, raw_text="căn hộ", parsed={"price_vnd": 9_000_000},
                                status="submitted")
    assert sql("SELECT city, city_source FROM tg_listings WHERE id=?", (with_ward,)) == [("danang", "ward")]
    assert sql("SELECT city, city_source FROM tg_listings WHERE id=?", (no_clue,)) == [("danang", "default")]
    assert db.get_listing(with_ward)["city"] == "danang"


def test_broker_default_reaches_new_listing_and_new_client(fresh, fake_city):
    has_city_columns()
    db.get_or_create_broker(1001, "a", "A")
    sql("UPDATE brokers SET default_city=? WHERE user_id=1001", (fake_city,))
    listing = db.create_listing(1001, raw_text="căn hộ", parsed={"price_vnd": 9_000_000}, status="submitted")
    listed = db.create_listing(1001, parsed={"ward": "An Hải", "price_vnd": 9_000_000}, status="submitted")
    client = db.create_client(1001, "Khách", requirements=dict(NEED))
    assert sql("SELECT city FROM tg_listings WHERE id=?", (listing,)) == [(fake_city,)]
    assert sql("SELECT city FROM tg_listings WHERE id=?", (listed,)) == [("danang",)]
    assert db.get_client(client)["city"] == fake_city


def test_a_new_listing_on_a_street_of_two_cities_is_saved_in_a_registered_city(fresh, two_city_street):
    """Which of the two is open for level 3 (spec Open points): only "no error" is pinned."""
    has_city_columns()
    db.get_or_create_broker(1001, "a", "A")
    assert locations.infer_city({"street": SHARED_STREET}, "")["source"] == "ambiguous"   # control
    listing = db.create_listing(1001, parsed={"street": "12 " + SHARED_STREET, "price_vnd": 9_000_000},
                                status="submitted")
    assert db.get_listing(listing)["parsed"]["street"] == "12 " + SHARED_STREET
    assert place_of(listing)[0] in {"danang", two_city_street}


def test_new_broker_and_client_default_to_danang(fresh):
    has_city_columns()
    db.get_or_create_broker(1001, "a", "A")
    assert db.get_broker(1001)["default_city"] == "danang"
    assert db.get_client(db.create_client(1001, "Khách", requirements=dict(NEED)))["city"] == "danang"


def test_client_keeps_a_registered_city_and_drops_an_unknown_one(fresh, fake_city):
    has_city_columns()
    db.get_or_create_broker(1001, "a", "A")
    known = db.create_client(1001, "K", requirements=dict(NEED, city=fake_city))
    assert db.get_client(known)["city"] == fake_city
    sql("UPDATE brokers SET default_city=? WHERE user_id=1001", (fake_city,))
    unknown = db.create_client(1001, "K", requirements=dict(NEED, city="nowhere"))
    assert db.get_client(unknown)["city"] == fake_city     # the broker's default, not "nowhere"
    danang = db.create_client(1001, "K", requirements=dict(NEED, city="danang"))
    assert db.get_client(danang)["city"] == "danang"


POST = "Cho thuê căn hộ 2PN tại Đà Nẵng, quận Hải Châu, đường Trần Phú, giá 10 triệu/tháng"


def test_city_is_a_row_value_never_a_parsed_field(fresh):
    """A real post through the real reader: the city lands on the row, not in parsed."""
    has_city_columns()
    db.get_or_create_broker(1001, "a", "A")
    fields = post_reader.parse_listing(POST)["fields"]
    assert fields.get("district") == "Hải Châu"        # control: the reader read the post
    listing = db.get_listing(db.create_listing(1001, raw_text=POST, parsed=fields, status="submitted"))
    assert (listing["city"], listing["city_source"]) == ("danang", "explicit")
    assert "city" not in listing["parsed"] and "city_source" not in listing["parsed"]
    assert "city" not in schema.MASTER_SCHEMA and "city" not in schema.FIELD_ALIASES


def test_every_row_reader_returns_the_city(fresh):
    """Matching needs the column on the row; a reader that picks columns would default silently."""
    listing, client = world()
    put_listing_in(listing, OTHER)
    put_client_in(client, OTHER)
    readers = {"get_listing": db.get_listing(listing),
               "broker_list": db.list_broker_listings(1001, limit=10)[0],
               "map_list": db_listings.list_listings_for_map()[0],
               "usable": gate.usable_listing(1001, listing),
               "get_client": db.get_client(client),
               "list_clients": db.list_clients(1001)[0]}
    assert {name: row.get("city") for name, row in readers.items()} == dict.fromkeys(readers, OTHER)


@pytest.mark.parametrize("text", [
    "Cho thuê căn hộ Quận 1, TP.HCM, giá 10 triệu",
    "cho thue can ho o tp ho chi minh",
    "Căn hộ ở Hà Nội, Cầu Giấy"])
def test_a_post_naming_an_unsupported_city_is_saved_as_today(fresh, text):
    """Owner 31/10 number 3: not blocked, no error, the broker default."""
    has_city_columns()
    db.get_or_create_broker(1001, "a", "A")
    listing = db.create_listing(1001, raw_text=text, parsed={"price_vnd": 9_000_000}, status="submitted")
    assert sql("SELECT city, city_source, status FROM tg_listings WHERE id=?", (listing,)) == [
        ("danang", "default", "submitted")]


# ---------------------------------------------------------------- E2: an edited address (31/10 no. 2)

def bare_listing(raw_text="căn hộ", city=None):
    """A listing with no address at all, so only the edit under test gives a clue."""
    has_city_columns()
    db.get_or_create_broker(1001, "a", "A")
    listing = db.create_listing(1001, raw_text=raw_text, parsed={"price_vnd": 9_000_000},
                                status="submitted")
    if city:
        put_listing_in(listing, city)
    return listing


def place_of(listing):
    return sql("SELECT city, city_source FROM tg_listings WHERE id=?", (listing,))[0]


def edit_street(listing, value):
    db.update_listing_field(listing, "street", value)


def edit_location(listing, value):
    db.update_listing_field(listing, "location", {"street": value})


def edit_whole_parsed(listing, value):
    parsed = dict(db.get_listing(listing)["parsed"], street=value)
    db.update_listing(listing, parsed=parsed)


def edit_whole_parsed_lenient(listing, value):
    """The bot's bulk path (feat_intake.py, feat_clients.py); it returns the dropped names."""
    parsed = dict(db.get_listing(listing)["parsed"], street=value)
    assert db.update_listing(listing, parsed=parsed, lenient=True) == []


EDITS = [edit_street, edit_location, edit_whole_parsed, edit_whole_parsed_lenient]


@pytest.mark.parametrize("edit", EDITS)
def test_an_address_clearly_in_one_city_moves_the_listing(fresh, fake_city, edit):
    listing = bare_listing()
    assert place_of(listing) == ("danang", "default")
    edit(listing, "12 " + FAKE_STREET)
    assert place_of(listing) == (fake_city, "street")


def test_a_building_clearly_in_one_city_moves_the_listing(fresh, fake_city):
    listing = bare_listing()
    db.update_listing_field(listing, "location", {"building_name": FAKE_BUILDING})
    assert place_of(listing) == (fake_city, "building")


@pytest.mark.parametrize("field,value", [("ward", "An Hải"), ("location", {"ward": "An Hải"})])
def test_a_ward_edit_moves_the_listing(fresh, fake_city, field, value):
    """A ward of the second city cannot be saved at level 1, so the move is back to Da Nang."""
    listing = bare_listing(city=fake_city)
    db.update_listing_field(listing, field, value)
    assert db.get_listing(listing)["parsed"]["ward"] == "An Hải"       # control: the edit landed
    assert place_of(listing) == ("danang", "ward")


def test_the_old_post_text_does_not_hold_the_listing_back(fresh, fake_city):
    """The edit is the new truth: "tại Đà Nẵng" in the first post must not win over it."""
    listing = bare_listing(raw_text="căn hộ tại Đà Nẵng")
    assert place_of(listing) == ("danang", "explicit")
    edit_street(listing, "12 " + FAKE_STREET)
    assert place_of(listing) == (fake_city, "street")


@pytest.mark.parametrize("edit", EDITS)
def test_an_address_in_two_cities_keeps_the_old_city(fresh, two_city_street, edit):
    listing = bare_listing(city=two_city_street)
    before = place_of(listing)
    assert locations.infer_city({"street": SHARED_STREET}, "")["source"] == "ambiguous"   # control
    edit(listing, "12 " + SHARED_STREET)
    assert place_of(listing) == before


@pytest.mark.parametrize("edit", EDITS)
def test_an_unknown_address_keeps_the_old_city(fresh, fake_city, edit):
    """The old city stays even though the broker's default is another one."""
    listing = bare_listing(city=fake_city)
    before = place_of(listing)
    edit(listing, "99 Đường Không Có Thật")
    assert db.get_listing(listing)["parsed"]["street"]             # control: the edit landed
    assert place_of(listing) == before


def test_an_edit_outside_the_address_changes_nothing(fresh, fake_city):
    has_city_columns()
    db.get_or_create_broker(1001, "a", "A")
    listing = db.create_listing(1001, parsed={"ward": "An Hải", "price_vnd": 9_000_000}, status="submitted")
    put_listing_in(listing, fake_city)         # the ward points to danang: a new reading would move it
    before = place_of(listing)
    db.update_listing_field(listing, "price_vnd", 8_000_000)
    db.update_listing(listing, parsed=dict(db.get_listing(listing)["parsed"], price_vnd=7_000_000))
    assert db.get_listing(listing)["parsed"]["price_vnd"] == 7_000_000     # control
    assert place_of(listing) == before


def test_filling_the_address_of_a_draft_records_where_the_city_came_from(fresh):
    """With one city the value stays, the source stops saying "default"."""
    listing = bare_listing()
    db.update_listing_field(listing, "district", "Hải Châu")
    assert place_of(listing) == ("danang", "district")


# ---------------------------------------------------------------- F: matching is always same city

def world():
    db.get_or_create_broker(1001, "a", "A")
    listing = db.create_listing(1001, photo_file_ids=["photo1"], parsed=dict(PARSED),
                                status="submitted")
    client = db.create_client(1001, "Khách", requirements=dict(NEED))
    return listing, client


def listed(client_id):
    result = matching.client_matches(1001, db.get_client(client_id))
    return [item["listing"]["id"] for item in result["items"]]


def clients_of(listing_id):
    result = matching.listing_clients(1001, {"id": listing_id})
    return [item["client"]["id"] for item in result["items"]]


def test_criteria_carry_the_city():
    assert matching.client_criteria({"city": OTHER}).get("city") == OTHER


def test_client_sees_only_listings_of_their_city(fresh):
    listing, client = world()
    assert listed(client) == [listing]             # control: same city, same area, matches
    put_listing_in(listing, OTHER)
    assert listed(client) == []
    put_client_in(client, OTHER)
    assert listed(client) == [listing]             # both moved: the filter is equality, not a ban


def test_listing_sees_only_clients_of_its_city(fresh):
    listing, client = world()
    assert clients_of(listing) == [client]
    put_client_in(client, OTHER)
    assert clients_of(listing) == []
    put_listing_in(listing, OTHER)
    assert clients_of(listing) == [client]


def test_broker_to_broker_candidates_stay_in_city(fresh):
    listing, _own_client = world()
    db.get_or_create_broker(2002, "b", "B")
    asker = db.create_client(2002, "Khách B", requirements=dict(NEED))
    request_id = match.create_match_request(2002, asker, "yêu cầu")
    request = match.get_match_request(request_id)
    found = match.request_matching_listings(request, responder_broker_id=1001)
    assert [i["listing"]["id"] for i in found["items"]] == [listing]
    put_listing_in(listing, OTHER)
    found = match.request_matching_listings(request, responder_broker_id=1001)
    assert found["items"] == []


def test_responder_candidates_read_a_missing_city_as_the_default(fresh):
    """A propose-request row has no city key: it is a Da Nang request, not a request of no city."""
    listing, _own_client = world()
    request = {"budget_min": 5_000_000, "budget_max": 12_000_000, "bedrooms": 2, "district": "Hải Châu"}
    found = matching.responder_candidates(1001, request)
    assert [item["listing"]["id"] for item in found["items"]] == [listing]
    put_listing_in(listing, OTHER)
    assert matching.responder_candidates(1001, request)["items"] == []


def body_of(result):
    """Handlers return a body, or (body, status)."""
    return result[0] if isinstance(result, tuple) else result


def test_mini_app_screens_follow_the_same_city_rule(fresh):
    listing, client = world()
    assert [i["id"] for i in body_of(api.get_client_matches(1001, client))["items"]] == [listing]
    assert [i["id"] for i in body_of(api.get_listing_clients(1001, listing))["items"]] == [client]
    put_listing_in(listing, OTHER)
    assert body_of(api.get_client_matches(1001, client))["items"] == []
    assert body_of(api.get_listing_clients(1001, listing))["items"] == []


def test_send_list_counts_only_listings_of_the_client_city(fresh):
    """Manual choice stays open (spec Open points): the list keeps the listing, the match does not."""
    from db import send_rules
    listing, client = world()
    assert send_rules.send_listing_options(1001, client)["matched_count"] == 1
    put_listing_in(listing, OTHER)
    options = send_rules.send_listing_options(1001, client)
    assert options["matched_count"] == 0
    assert listing not in options["suggested_ids"]


def test_saved_request_snapshot_keeps_the_city(fresh):
    listing, _own_client = world()
    db.get_or_create_broker(2002, "b", "B")
    asker = db.create_client(2002, "Khách B", requirements=dict(NEED))
    put_client_in(asker, OTHER)
    request_id = match.create_match_request(2002, asker, "yêu cầu")
    live = match.get_match_request(request_id)
    saved = json.dumps(match.request_criteria(live), ensure_ascii=False)
    sql("UPDATE match_requests SET requirements_snapshot=? WHERE id=?", (saved, request_id))
    assert match.request_criteria(match.get_match_request(request_id)).get("city") == OTHER
    found = match.request_matching_listings(match.get_match_request(request_id),
                                            responder_broker_id=1001)
    assert found["items"] == []                   # listing stays on danang, snapshot says other


def renter_request(fresh_path):
    fields = {"budget_min": 5_000_000, "budget_max": 12_000_000, "bedrooms": 2,
              "areas": [{"district": "Hải Châu"}], "property_type": "apartment"}
    rid = renter.create_request(5555, "Renter", fields, "2PN Hải Châu", path=None)
    return renter_scan.bridge_request(rid)


def test_renter_request_reaches_only_brokers_in_city_without_touching_renter_code(fresh):
    """db/renter_scan.py stays as it is: its prefilter and ranking both use the shared filter."""
    listing, _client = world()
    mr_id = renter_request(fresh)
    assert renter_scan.prefilter_broker_ids(mr_id) == [1001]
    put_listing_in(listing, OTHER)
    assert renter_scan.prefilter_broker_ids(mr_id) == []
    assert renter_scan.scan_request(mr_id)["enqueued"] == 0
    put_listing_in(listing, "danang")
    assert renter_scan.scan_request(mr_id)["enqueued"] == 1
