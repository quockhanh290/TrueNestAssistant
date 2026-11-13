"""Mutations of MULTICITY1. Usage, from the root of a tree that has the lane's code:

    python <path>/run_mutations.py <tree root> <test file> [M20 M34 ...]

Each mutation edits one product file, runs the named tests, restores the file. Run it
on a throwaway copy only. Prints KILLED or SURVIVED per mutation; SURVIVED is a hole.
M1 to M23 follow the deleted prototype; M24 to M33 follow the spec's shape for section 6;
M34 to M39 follow the second prototype of 1/11, also deleted.
If the code differs, the mutation prints NOT APPLIED and must be adapted, not skipped.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
TEST = sys.argv[2]

M = [
    ("M1 same-city check removed", "db/matching.py", "    if not same_city(listing, client):\n        return False\n", "",
     "test_client_sees_only or test_listing_sees_only or test_broker_to_broker or test_renter_request"),
    ("M2 filter is a ban on non-default, not equality", "db/matching.py",
     'return ((listing or {}).get("city") or DEFAULT_CITY) == ((client or {}).get("city") or DEFAULT_CITY)',
     'return ((listing or {}).get("city") or DEFAULT_CITY) == DEFAULT_CITY',
     "test_client_sees_only or test_listing_sees_only"),
    ("M3 criteria drop the city", "db/matching.py", '"status", "city")}', '"status")}',
     "test_criteria_carry or test_saved_request_snapshot or test_broker_to_broker"),
    ("M4 missing city refuses instead of defaulting", "db/matching.py",
     'return ((listing or {}).get("city") or DEFAULT_CITY) == ((client or {}).get("city") or DEFAULT_CITY)',
     'return bool((listing or {}).get("city")) and (listing or {}).get("city") == (client or {}).get("city")',
     "test_a_listing_dict_without_city"),
    ("M5 ward and district swapped", "geo/locations.py", 'for source in ("ward", "district", "building", "street"):',
     'for source in ("district", "ward", "building", "street"):', "test_clue_order"),
    ("M6 building and street swapped", "geo/locations.py", 'for source in ("ward", "district", "building", "street"):',
     'for source in ("ward", "district", "street", "building"):', "test_clue_order"),
    ("M7 stated city ignored", "geo/locations.py", "    if len(named) == 1:\n", "    if False and len(named) == 1:\n",
     "test_clue_order or test_danang_clues"),
    ("M8 broker default ignored", "geo/locations.py",
     '    return {"city": default_city, "source": "default", "candidates": []}',
     '    return {"city": DEFAULT_CITY, "source": "default", "candidates": []}',
     "test_broker_default"),
    ("M9 unknown default city accepted", "geo/locations.py", "    default_city = cities.clean_city(default_city)\n", "",
     "test_broker_default_applies"),
    ("M10 listing does not store the city", "db/listings.py",
     'status, content_hash, now, now, now, place["city"], place["source"]),',
     'status, content_hash, now, now, now, "danang", "default"),',
     "test_new_listing_stores or test_broker_default_reaches"),
    ("M11 client ignores broker default", "db/clients.py", "broker_default_city(conn, broker_id)))", '"danang"))',
     "test_broker_default_reaches"),
    ("M12 wrong migration default", "db/core.py", """("tg_listings", "city", "TEXT NOT NULL DEFAULT 'danang'")""",
     """("tg_listings", "city", "TEXT NOT NULL DEFAULT 'hcm'")""", "test_migration"),
    ("M13 migration not idempotent", "db/core.py", "        if cols and column not in cols:\n", "        if cols:\n",
     "test_migration_keeps"),
    ("M14 renter_requests left out", "db/core.py",
     """    ("renter_requests", "city", "TEXT NOT NULL DEFAULT 'danang'"),\n""", "", "test_migration_fills"),
    ("M15 catalogue ignores the city", "geo/locations.py",
     'with open(cities.catalog_path("locations", city), encoding="utf-8") as f:',
     'with open(cities.catalog_path("locations"), encoding="utf-8") as f:', "test_second_city"),
    ("M16 cache shared between cities", "geo/locations.py",
     "    if city in _DATA_BY_CITY:\n        return _DATA_BY_CITY[city]\n",
     "    if _DATA_BY_CITY:\n        return next(iter(_DATA_BY_CITY.values()))\n", "test_second_city"),
    ("M17 unknown city reads Da Nang", "geo/cities.py",
     '        raise ValueError(f"unknown city: {city!r}") from None', '        return CITIES[DEFAULT_CITY]',
     "test_unknown_city"),
    ("M18 loader bypasses the registry", "intake/normalize.py",
     'path = Path(cities.catalog_path("buildings"))', 'path = Path(__file__).resolve().parent / "data" / "buildings.json"',
     "test_every_loader"),
    ("M19 loader bypasses the registry", "broker_clients/client_request.py",
     'path = Path(cities.catalog_path("client_landmarks"))', 'path = Path(__file__).with_name("data") / "client_landmarks.json"',
     "test_every_loader"),
    ("M20 district order changed", "geo/cities.py", '"districts": ("Hải Châu", "Thanh Khê",', '"districts": ("Thanh Khê", "Hải Châu",',
     "test_city_catalog_is_the_one_lookup"),
    ("M21 area rule drifts: ward equality dropped", "geo/locations.py", 'bool(a_districts.intersection(b_districts)) or bool(',
     'bool(a_districts.intersection(b_districts)) and bool(', "test_areas_match"),
    ("M22 reader rule drifts: longest phrase no longer wins", "geo/locations.py",
     "hits.sort(key=lambda x: (x[0], x[1], x[2]))", "hits.sort(key=lambda x: (x[0], -x[1], x[2]))",
     "test_text_readers_unchanged_on_a_sample"),
    ("M23 data file swapped", "geo/cities.py", '"legacy_catalog": "locations.json"', '"legacy_catalog": "buildings.json"',
     "test_every_catalogue"),
    ("M24 an edit never moves the city", "db/listings.py",
     'if place["source"] in ("default", "ambiguous"):\n        return\n',
     'return\n', "test_an_address_clearly or test_a_building_clearly or test_filling_the_address"),
    ("M25 an unclear edit is written anyway", "db/listings.py",
     '    if place["source"] in ("default", "ambiguous"):\n        return\n', '',
     "test_an_address_in_two_cities or test_an_unknown_address"),
    ("M26 every edit reads the city again", "db/listings.py",
     '    if all(old.get(key) == new.get(key) for key in ADDRESS_FIELDS):\n        return\n', '',
     "test_an_edit_outside_the_address"),
    ("M27 the old post text counts on an edit", "db/listings.py",
     'locations.infer_city(new, "", default_city=', 'locations.infer_city(new, conn.execute("SELECT raw_text FROM tg_listings WHERE id=?", (listing_id,)).fetchone()[0], default_city=',
     "test_the_old_post_text"),
    ("M28 update_listing_field forgets the city", "db/listings.py",
     '            _follow_address_edit(conn, listing_id, before, parsed)\n            conn.execute(\n',
     '            conn.execute(\n',
     "test_an_address_clearly or test_a_building_clearly"),
    ("M29 the city goes into parsed", "db/listings.py",
     '             json.dumps(parsed or {}, ensure_ascii=False),\n             json.dumps(missing_fields or []',
     '             json.dumps(dict(parsed or {}, city=place["city"]), ensure_ascii=False),\n             json.dumps(missing_fields or []',
     "test_city_is_a_row_value"),
    ("M30 the public propose page shows the city", "db/match.py",
     '"excluded_areas", "budget_approx", "pets", "status",\n    }',
     '"excluded_areas", "budget_approx", "pets", "status", "city",\n    }',
     "test_public_propose"),
    ("M31 client stores an unknown city", "db/clients.py",
     'cities.clean_city(r.get("city"), broker_default_city(conn, broker_id))',
     '(r.get("city") or broker_default_city(conn, broker_id))',
     "test_client_keeps_a_registered"),
    ("M32 a client summary dumps the row", "webapp/api_clients_deals.py",
     '    out = _client_summary(c)\n    out["requirements_raw"]',
     '    out = dict(c, **_client_summary(c))\n    out["requirements_raw"]',
     "test_mini_app_json"),
    ("M33 infer_city reads a parsed city field", "geo/locations.py",
     '    named = cities.cities_named_in(raw_text)\n',
     '    named = cities.cities_named_in((parsed or {}).get("city") or raw_text)\n',
     "test_the_stated_city"),
    ("M34 the bot's lenient update forgets the city", "db/listings.py",
     '        if stored:\n', '        if stored and not lenient:\n',
     "test_an_address_clearly"),
    ("M35 a city name counts inside a longer word", "geo/cities.py",
     'if any(re.search(r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])", plain)',
     'if any(alias in plain', "test_cities_named_in"),
    ("M36 register_city overwrites a live city", "geo/cities.py",
     '    if code in CITIES:\n        raise ValueError(f"city already registered: {code!r}")\n', '',
     "test_register_city"),
    ("M37 clean_city folds the code", "geo/cities.py",
     'return value if value in CITIES else fallback',
     'folded = str(value or "").strip().lower()\n    return folded if folded in CITIES else fallback',
     "test_clean_city"),
    ("M38 a street of two cities stops a new listing", "geo/locations.py",
     '            return {"city": default_city, "source": "ambiguous", "candidates": found}\n',
     '            raise ValueError("two cities")\n',
     "test_a_new_listing_on_a_street_of_two_cities"),
    ("M39 a ward edit is read as no clue", "geo/locations.py",
     '    for source in ("ward", "district", "building", "street"):',
     '    for source in ("district", "building", "street"):',
     "test_a_ward_edit"),
]
M = [m for m in M if m[4]]
ONLY = set(sys.argv[3:])               # optional: M20 M34 ... runs only these
if ONLY:
    M = [m for m in M if m[0].split()[0] in ONLY]

survived = 0
for name, file, old, new, tests in M:
    path = ROOT / file
    if not path.exists():              # e.g. cities.py before the lane's code
        print("NOT APPLIED", name, "| no file", file, flush=True)
        survived += 1
        continue
    original = path.read_bytes()
    text = original.decode("utf-8")
    crlf = "\r\n" in text
    body = text.replace("\r\n", "\n")
    if old not in body:
        print("NOT APPLIED", name, flush=True)
        survived += 1
        continue
    changed = body.replace(old, new)
    path.write_bytes((changed.replace("\n", "\r\n") if crlf else changed).encode("utf-8"))
    try:
        run = subprocess.run([sys.executable, "-m", "pytest", TEST, "-q", "-x", "--tb=no",
                              "-p", "no:cacheprovider", "-k", tests],
                             cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace",
                             env=dict(os.environ, BOT_DB_PATH=str(Path(tempfile.mkdtemp()) / "mut.db"),
                                      PYTHONIOENCODING="utf-8"))
    finally:
        path.write_bytes(original)
    last = (run.stdout.strip().splitlines() or ["no output, exit " + str(run.returncode)])[-1]
    killed = run.returncode == 1       # 2 or 4 is a mutation that broke the file, not a kill
    survived += 0 if killed else 1
    print("KILLED  " if killed else "SURVIVED", name, "|", last[:80], flush=True)
print("total", len(M), "not killed", survived)
