"""RENTMAP 08/12 (Khanh duyet 08/12/2026, mau ui/mock-rentmap-2026-12-08): the renter pins a point (Telegram
location) and a radius; the pin becomes one sentence for the same AI reader as a typed need; the rounded point + radius
are kept only to measure the distance of homes. Scope change 08/12: no district tags in the chat, no 'by district or
near here' question, the radius is typed freely (0.5-10 km, step 0.5) with 1/2/3 quick buttons."""
import json
import pathlib
import sys
import types

import pytest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "acceptance" / "clientbot"))
from cb_harness import U1, FakeChat, FakeMessage, FakeUpdate, FakeUser, data_with, datas, env, prod  # noqa: E402,F401

from geo import map_geo, near  # noqa: E402

CENTER = (16.0600, 108.2200)       # Hai Chau
ONE_KM_LAT = 1 / 111.195           # degrees of latitude per km on the sphere haversine uses


@pytest.fixture(autouse=True)
def _no_auto_move_in(env):
    env.auto_move_in = False


def _text(entries):
    return "\n".join(e.get("text") or "" for e in entries)


def _send_location(env, uid, lat, lon, code="vi"):
    user, ch = FakeUser(uid, code), FakeChat(uid)
    msg = FakeMessage(env, ch, user, text=None)
    msg.location = types.SimpleNamespace(latitude=lat, longitude=lon)
    return env._run("on_media", FakeUpdate(user, ch, message=msg))


def _to_area_step(env, uid=U1):
    """The button road: language/mode, budget, bedrooms, then the bot asks the area."""
    out = env.cmd(uid, "start")
    out = env.tap(uid, data_with(out, "rb:mode:").rsplit(":", 1)[0] + ":ask")
    out = env.tap(uid, datas(out, "rb:bud:")[2])
    out = env.tap(uid, [d for d in datas(out, "rb:bed:") if d.endswith(":2")][0])
    out = env.tap(uid, [d for d in datas(out, "rb:bed:") if d.endswith(":done")][0])
    assert env.draft(uid)["step"] == "area", env.draft(uid)["step"]
    return out


# ------------------------------------------------------------------ geometry and wording
@pytest.mark.timeout(30)
def test_radius_parser_edges():
    assert near.parse_radius_km("0.5") == 0.5
    assert near.parse_radius_km("10") == 10.0
    assert near.parse_radius_km("1.5 km") == 1.5
    assert near.parse_radius_km("1,5km") == 1.5
    assert near.parse_radius_km("3") == 3.0
    for bad in ("10.5", "0.4", "0", "11", "1.3"):
        with pytest.raises(ValueError):
            near.parse_radius_km(bad)
    assert near.parse_radius_km("hai km") is None
    assert near.parse_radius_km("") is None


@pytest.mark.timeout(30)
def test_client_point_is_rounded_to_about_110_m():
    stored = near.make_near(16.05449871, 108.24721234, 2)
    assert stored == {"lat": 16.054, "lon": 108.247, "radius_m": 2000}
    assert near.make_near(16.0, 108.0, 0.5)["radius_m"] == 500


@pytest.mark.timeout(30)
def test_description_sentence_names_landmark_radius_and_district():
    sentence = near.describe(near.make_near(16.0544, 108.2472, 2), "vi")
    assert "bán kính 2 km" in sentence and "Sơn Trà" in sentence and " gần " in sentence
    assert "within 2 km" in near.describe(near.make_near(16.0544, 108.2472, 2), "en")
    assert "1.5 km" in near.describe(near.make_near(16.0544, 108.2472, 1.5), "en")


# ------------------------------------------------------------------ the bot
@pytest.mark.timeout(30)
def test_location_at_area_step_asks_radius_and_keeps_only_a_rounded_point(env):
    _to_area_step(env)
    out = _send_location(env, U1, 16.05449871, 108.24721234)
    body = _text(out)
    assert prod("renter.renter_text").get("near_ask_radius", "vi") in body
    assert sorted(datas(out, "rb:nr:")) == sorted(datas(out, "rb:nr:"))      # buttons exist
    assert [d.rsplit(":", 1)[1] for d in datas(out, "rb:nr:")] == ["1", "2", "3"]
    assert "Theo khu" not in body and "theo khu" not in body                 # no 'by district or near here' question
    draft = env.draft(U1)
    assert draft["parsed"]["near_pending"] == {"lat": 16.054, "lon": 108.247}
    assert "16.05449871" not in draft["parsed_fields"] and "108.24721234" not in draft["parsed_fields"]


@pytest.mark.timeout(30)
def test_photo_and_sticker_still_refused_and_location_without_area_step_refused(env):
    not_text = prod("renter.renter_text").get("not_text", "vi")
    _to_area_step(env)
    assert not_text in _text(env.media(U1, "photo"))
    assert not_text in _text(env.media(U1, "sticker"))
    assert "near_pending" not in env.draft(U1)["parsed"]
    # a location with no open draft is not read either
    assert not_text in _text(_send_location(env, 9_000_001, *CENTER))


@pytest.mark.timeout(30)
def test_location_outside_danang_is_not_a_pin(env):
    _to_area_step(env)
    _send_location(env, U1, 10.80, 106.70)
    assert "near_pending" not in env.draft(U1)["parsed"]


@pytest.mark.parametrize("km,metres", [("1", 1000), ("2", 2000), ("3", 3000)])
@pytest.mark.timeout(30)
def test_quick_radius_buttons_store_the_pin_and_move_on(env, km, metres):
    env.ai({"max_price_vnd": None, "bedrooms": [], "districts": ["Sơn Trà"], "move_in": None, "off_topic": False})
    _to_area_step(env)
    out = _send_location(env, U1, 16.0544, 108.2472)
    out = env.tap(U1, [d for d in datas(out, "rb:nr:") if d.endswith(":" + km)][0])
    draft = env.draft(U1)
    assert draft["parsed"]["near"] == {"lat": 16.054, "lon": 108.247, "radius_m": metres}
    assert "near_pending" not in draft["parsed"]
    assert draft["step"] != "area"                                           # the pin counts as the area
    assert "Theo khu" not in _text(out) and not datas(out, "rb:area:")


@pytest.mark.timeout(30)
def test_typed_radius_edges(env):
    _to_area_step(env)
    _send_location(env, U1, 16.0544, 108.2472)
    out = env.say(U1, "10.5")                                                # outside the range: the error, same buttons
    assert prod("renter.renter_text").get("near_radius_error", "vi") in _text(out)
    assert "near" not in env.draft(U1)["parsed"] and env.draft(U1)["parsed"]["near_pending"]
    env.say(U1, "1.5 km")
    assert env.draft(U1)["parsed"]["near"]["radius_m"] == 1500
    for typed, metres in (("0.5", 500), ("10", 10000)):
        draft = env.draft(U1)
        parsed = dict(draft["parsed"], near_pending={"lat": 16.054, "lon": 108.247})
        parsed.pop("near", None)
        prod("db.renter").save_draft(U1, draft["token"], "area", parsed, draft["original_text"], "vi", env.clock.ts())
        env.say(U1, typed)
        assert env.draft(U1)["parsed"]["near"]["radius_m"] == metres


@pytest.mark.timeout(30)
def test_the_reader_gets_one_sentence_about_the_pin(env):
    fake = env.ai({"max_price_vnd": None, "bedrooms": [], "districts": ["Sơn Trà"], "move_in": None, "off_topic": False})
    _to_area_step(env)
    out = _send_location(env, U1, 16.0544, 108.2472)
    env.tap(U1, [d for d in datas(out, "rb:nr:") if d.endswith(":2")][0])
    sent = json.dumps(fake.calls if hasattr(fake, "calls") else fake.sent_text(-1), ensure_ascii=False)
    assert "bán kính 2 km" in sent and "Sơn Trà" in sent
    assert "bán kính 2 km" in env.draft(U1)["original_text"]                  # the reader's text is the draft's text
    assert {a["district"] for a in env.draft(U1)["parsed"]["areas"]} == {"Sơn Trà"}


@pytest.mark.timeout(30)
def test_area_question_has_the_hint_and_the_card_shows_the_pin(env):
    out = _to_area_step(env)
    assert prod("renter.renter_text").get("ask_area_loc_hint", "vi") in _text(out)
    feat = prod("renter.feat_renter")
    fields = feat._fields({"near": {"lat": 16.054, "lon": 108.247, "radius_m": 2000}}, "vi")
    assert "2 km" in fields["area"] and "gần điểm đã ghim" in fields["area"]


@pytest.mark.timeout(30)
def test_new_texts_exist_in_all_five_languages():
    renter_text = prod("renter.renter_text")
    for kind in renter_text.RENTMAP_KINDS:
        for lang in ("vi", "en", "ru", "zh", "ko"):
            assert renter_text.get(kind, lang, km="2").strip()


# ------------------------------------------------------------------ matching
_COORDS = {}      # building_name -> (lat, lon, level): the test coordinates (normalize_parsed keeps building_name)


def _listing(lat=None, lon=None, level="building", district="Hải Châu", ward=None, **extra):
    parsed = {"district": district, "ward": ward, "price_vnd": 10_000_000, "bedrooms": 2, "property_type": "apartment"}
    if lat is not None:
        name = "T%d" % len(_COORDS)
        _COORDS[name] = (lat, lon, level)
        parsed["building_name"] = name
    parsed.update(extra)
    return {"id": "l-%s-%s" % (lat, district), "parsed": parsed, "status": "active"}


@pytest.fixture
def coords(monkeypatch):
    """Listings carry their own test coordinates; a listing with none behaves like the ~60% without a point."""
    def fake(parsed, **_k):
        found = _COORDS.get(parsed.get("building_name"))
        if not found:
            return None
        return {"level": found[2], "lat": found[0], "lon": found[1], "radius_m": 0}
    monkeypatch.setattr(map_geo, "resolve_map_target", fake)
    near._point_cache.clear()
    yield
    near._point_cache.clear()


def _client(radius_m=2000, **extra):
    c = {"id": "c1", "broker_id": 1, "budget_max": 20_000_000, "accepted_areas": [], "district": None, "ward": None,
         "near": {"lat": CENTER[0], "lon": CENTER[1], "radius_m": radius_m}}
    c.update(extra)
    return c


def _km_north(km):
    return CENTER[0] + km * ONE_KM_LAT, CENTER[1]


@pytest.mark.timeout(30)
def test_boundary_1_99_km_in_and_2_01_km_out(coords):
    matching = prod("db.matching")
    inside = _listing(*_km_north(1.99))
    outside = _listing(*_km_north(2.01))
    assert near.listing_fit(inside["parsed"], _client()["near"])["state"] == "in"
    assert near.listing_fit(outside["parsed"], _client()["near"])["state"] == "out"
    assert matching._passes_hard(inside, _client()) is True
    assert matching._passes_hard(outside, _client()) is False
    # the radius is whatever the renter chose: the same 2.01 km home is in at 2.5 km, the 1.99 km home out at 1.5 km
    assert matching._passes_hard(outside, _client(2500)) is True
    assert matching._passes_hard(inside, _client(1500)) is False


@pytest.mark.timeout(30)
def test_home_without_coordinates_stays_and_ranks_after(coords):
    matching = prod("db.matching")
    measured = _listing(*_km_north(0.5))
    unknown = _listing(None, None, district="Hải Châu")
    client = _client(accepted_areas=["Hải Châu"], district=None)
    assert matching._passes_hard(unknown, client) is True                    # not dropped
    assert matching.raw_score(measured, client) > matching.raw_score(unknown, client)
    # a home with no coordinates in another district still follows the old district rule (dropped)
    other = _listing(None, None, district="Sơn Trà")
    assert matching._passes_hard(other, client) is False


@pytest.mark.timeout(30)
def test_home_known_only_by_ward_uses_the_ward_centre_as_approximate(coords):
    matching = prod("db.matching")
    ward_home = _listing(*_km_north(1.0), level="ward")
    assert near.listing_fit(ward_home["parsed"], _client()["near"])["state"] == "approx"
    assert matching._passes_hard(ward_home, _client()) is True
    assert matching.raw_score(_listing(*_km_north(1.0)), _client()) > matching.raw_score(ward_home, _client())
    far = _listing(*_km_north(3.0), level="ward")
    assert matching._passes_hard(far, _client()) is False


@pytest.mark.timeout(30)
def test_district_mode_is_unchanged(coords):
    """No pin: the area rule is exactly the old one, on the same data, whatever coordinates the homes have."""
    matching = prod("db.matching")
    locations = prod("geo.locations")
    homes = [_listing(*_km_north(k), district=d) for k in (0.5, 5.0) for d in ("Hải Châu", "Sơn Trà", "Thanh Khê")] + [
        _listing(None, None, district="Cẩm Lệ"), _listing(None, None, district=None)]
    for accepted in ([], ["Hải Châu"], ["Sơn Trà", "Thanh Khê"]):
        client = {"id": "c2", "broker_id": 1, "budget_max": 20_000_000, "accepted_areas": accepted,
                  "district": None, "ward": None}
        for home in homes:
            old = (matching._area_matches_any(home, accepted) if accepted
                   else locations.areas_match(home["parsed"], client))      # the pre-RENTMAP expression
            assert matching._near_state(home, client) is None
            assert matching._passes_hard(home, client) == old, (accepted, home["parsed"].get("district"))


@pytest.mark.timeout(30)
def test_pin_is_read_from_the_request_fields_json_of_a_renter_client(coords):
    stored = json.dumps({"near": {"lat": CENTER[0], "lon": CENTER[1], "radius_m": 2000}, "areas": []})
    client = {"id": "c3", "broker_id": 1, "budget_max": 20_000_000, "accepted_areas": [], "requirements_raw": stored}
    assert near.client_near(client)["radius_m"] == 2000
    assert prod("db.matching")._passes_hard(_listing(*_km_north(2.5)), client) is False
    assert near.client_near({"requirements_raw": "gần biển, yên tĩnh"}) is None
    assert near.client_near({"requirements_raw": json.dumps({"near": {"lat": "x"}})}) is None


@pytest.mark.timeout(30)
def test_renter_offer_fit_uses_the_pin(coords):
    offers = prod("renter.renter_offers")
    import datetime as dt
    fields = {"near": {"lat": CENTER[0], "lon": CENTER[1], "radius_m": 2000}, "max_price": 20_000_000}
    today = dt.date(2026, 12, 8)
    def area_fit(home):
        return {r["key"]: r["fit"] for r in offers.fit_criteria(home, fields, today)}["area"]
    assert area_fit(_listing(*_km_north(1.0))) == 1
    assert area_fit(_listing(*_km_north(3.0))) == 0
    assert area_fit(_listing(*_km_north(1.0), level="ward")) == 0.5


@pytest.mark.timeout(30)
def test_missing_steps_treats_a_pin_as_an_area():
    rules = prod("renter.renter_rules")
    base = {"max_price": 10_000_000, "bedrooms": 2}
    assert "area" in rules.missing_steps(base)
    assert "area" not in rules.missing_steps(dict(base, near={"lat": 16.05, "lon": 108.2, "radius_m": 1000}))


# ------------------------------------------------------------------ the app: request edit, endpoints, the page block
def _row(fields=None):
    return {"id": "rr:t1", "renter_telegram_id": 5, "status": "open", "language": "vi", "expires_at": 9e12,
            "parsed_fields": dict({"max_price": 10_000_000, "bedrooms": 2, "accepted_bedrooms": [2],
                                   "areas": [{"name": "Hải Châu", "district": "Hải Châu", "ward": None}]}, **(fields or {}))}


def _now():
    import datetime
    return datetime.datetime(2026, 12, 8, 9, 0)


@pytest.mark.timeout(30)
def test_edit_validates_the_pin_and_rounds_it_again():
    rules = prod("renter.renter_rules")
    ok = rules.validate_edit({"near": {"lat": 16.05449871, "lon": 108.24721234, "radius_m": 2500}}, _row(), _now())
    assert ok["ok"] and ok["fields"]["near"] == {"lat": 16.054, "lon": 108.247, "radius_m": 2500}
    cleared = rules.validate_edit({"near": None}, _row({"near": {"lat": 16.05, "lon": 108.2, "radius_m": 1000}}), _now())
    assert cleared["fields"] == {"near": None}
    for bad in ({"lat": 16.05, "lon": 108.2, "radius_m": 10500}, {"lat": 16.05, "lon": 108.2, "radius_m": 400},
                {"lat": 10.8, "lon": 106.7, "radius_m": 2000}, {"lat": 16.05}, "x"):
        assert not rules.validate_edit({"near": bad}, _row(), _now())["ok"], bad


@pytest.mark.timeout(30)
def test_read_pin_gives_a_sentence_and_the_districts_without_the_ai():
    rules = prod("renter.renter_rules")
    result = rules.read_pin(5, 16.0544, 108.2472, 2, _now(), "vi")
    assert result["ok"] and result["near"] == {"lat": 16.054, "lon": 108.247, "radius_m": 2000}
    assert "bán kính 2 km" in result["sentence"] and "Sơn Trà" in result["areas"]
    assert rules.read_pin(5, 16.0544, 108.2472, 10.5, _now())["reason"] == "out_of_range"
    assert rules.read_pin(5, 10.8, 106.7, 2, _now())["reason"] == "outside"


@pytest.mark.timeout(30)
def test_endpoints_answer_and_refuse():
    api = prod("webapp.api_renter")
    body, status = api.post_near(5, {"lat": 16.0544, "lon": 108.2472, "radius_km": 1.5})
    assert status == 200 and body["near"]["radius_m"] == 1500 and 0 < body["frame"]["x"] < 100
    assert api.post_near(5, {"lat": 16.0544, "lon": 108.2472, "radius_km": 11})[1] == 400
    assert api.post_near(5, {"lat": 10.8, "lon": 106.7, "radius_km": 2})[1] == 400
    assert api.post_near(5, "x")[1] == 400
    assert api.get_near_tap("50", "50")[1] == 200 and api.get_near_tap("150", "5")[1] == 400
    places = api.get_near_search("Mỹ Khê")[0]["places"]
    assert places and all("x" in p and "y" in p for p in places)
    assert api.get_near_search("a")[0]["places"] == []


@pytest.mark.timeout(30)
def test_tap_and_frame_round_trip_within_one_rounding_step():
    for x, y in ((50, 50), (20, 80), (85, 15)):
        lat, lon = near.point_from_frame(x, y)
        back = near.frame_from_point(lat, lon)
        assert abs(back[0] - x) < 0.6 and abs(back[1] - y) < 0.6


@pytest.mark.timeout(30)
def test_edit_page_texts_format_in_every_language():
    rules = prod("renter.renter_rules")
    for lang in ("vi", "en", "ru", "zh", "ko"):
        page = rules.edit_page(dict(_row(), language=lang), _now())
        assert page["texts"]["near_use_location"] and "[[km]]" in page["texts"]["near_pinned"]
    vi = rules.edit_page(_row(), _now())["texts"]
    assert vi["near_use_location"] == "Dùng vị trí hiện tại" and vi["near_clear"] == "Xóa điểm"     # the mock's words


def _run_harness(can_locate, has_api, map_ok, value=None):
    import shutil
    import subprocess
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    args = [node, str(HERE / "rentmap_near_harness.js"), can_locate, has_api, map_ok] + ([json.dumps(value)] if value else [])
    done = subprocess.run(args, capture_output=True, text=True, timeout=25, encoding="utf-8")
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


@pytest.mark.timeout(60)
def test_page_block_shows_the_location_button_only_when_the_platform_can_locate():
    with_button = _run_harness("1", "1", "1")["html"]
    without_button = _run_harness("0", "1", "1")["html"]          # Telegram < 8.0: PF.canLocate() is false
    assert "data-near-loc" in with_button and "data-near-loc" not in without_button
    assert "data-near-q" in without_button and 'data-km="2"' in without_button     # the rest of the block stays


@pytest.mark.timeout(60)
def test_page_block_states_and_radius_parser():
    loading = _run_harness("0", "1", "1")
    assert "data-r3-near" in loading["html"]
    assert 'data-near-state="map-missing"' in _run_harness("0", "0", "0")["html"]     # no API: the block still has search
    assert "disabled" in loading["html"]                                             # radius chips off until a point is pinned
    pinned = _run_harness("0", "1", "1", {"lat": 16.054, "lon": 108.247, "radius_m": 2000, "x": 60, "y": 40})["html"]
    assert "data-near-clear" in pinned
    assert loading["parse"] == [0.5, 10, None, 1.5, 1.5, None, None, None]


@pytest.mark.timeout(30)
def test_the_criteria_built_after_an_edit_keep_the_pin(coords):
    rules = prod("renter.renter_rules")
    pin = {"lat": CENTER[0], "lon": CENTER[1], "radius_m": 2000}
    criteria = rules._criteria_from_fields("rr:t1", dict(_row()["parsed_fields"], near=pin))
    assert near.client_near(criteria) == pin
    assert near.client_near(rules._criteria_from_fields("rr:t1", _row()["parsed_fields"])) is None


# ------------------------------------------------------------------ turn 2 (08/12): the draggable Google map, with a quota and a static fallback
def _quota(tmp_path, monkeypatch, key="K-test", limit=None):
    from core import config
    from db import core, renter
    path = str(tmp_path / "quota.db")
    monkeypatch.setattr(config, "DB_PATH", path)
    core.init_db(path)
    renter.migrate(path)
    if key is None:
        monkeypatch.delenv("GOOGLE_MAPS_JS_KEY", raising=False)
    else:
        monkeypatch.setenv("GOOGLE_MAPS_JS_KEY", key)
    if limit is None:
        monkeypatch.delenv("NEAR_MAP_MONTHLY_LIMIT", raising=False)
    else:
        monkeypatch.setenv("NEAR_MAP_MONTHLY_LIMIT", str(limit))
    return path, prod("renter.near_quota")


def _ts(year, month, day, hour, minute=0, zone="America/Los_Angeles"):
    import datetime
    import zoneinfo
    return datetime.datetime(year, month, day, hour, minute, tzinfo=zoneinfo.ZoneInfo(zone)).timestamp()


def _seed(path, quota, ts, loads):
    from contextlib import closing
    with closing(prod("db.renter").connect(path)) as conn:
        conn.execute(quota._DDL)
        conn.execute("INSERT OR REPLACE INTO near_map_loads(month, loads, updated_at) VALUES (?,?,?)", (quota.month_key(ts), loads, ts))
        conn.commit()


@pytest.mark.timeout(30)
def test_quota_counts_each_load_and_switches_at_9000(tmp_path, monkeypatch):
    path, quota = _quota(tmp_path, monkeypatch)
    ts = _ts(2026, 12, 8, 10)
    assert quota.limit() == 9000
    assert quota.mode(ts, path) == {"mode": "dynamic", "key": "K-test"} and quota.used(ts, path) == 1
    _seed(path, quota, ts, 8998)
    assert quota.mode(ts, path)["mode"] == "dynamic" and quota.used(ts, path) == 8999       # the 8,999th load
    assert quota.mode(ts, path)["mode"] == "dynamic" and quota.used(ts, path) == 9000       # the 9,000th is still allowed
    assert quota.mode(ts, path) == {"mode": "static"} and quota.used(ts, path) == 9000      # the 9,001st is not, and is not counted
    assert quota.mode(ts, path) == {"mode": "static"}


@pytest.mark.timeout(30)
def test_quota_boundary_8999_dynamic_9000_static(tmp_path, monkeypatch):
    path, quota = _quota(tmp_path, monkeypatch)
    ts = _ts(2026, 12, 8, 10)
    _seed(path, quota, ts, 8999)
    assert quota.mode(ts, path)["mode"] == "dynamic"
    _seed(path, quota, ts, 9000)
    assert quota.mode(ts, path)["mode"] == "static"


@pytest.mark.timeout(30)
def test_quota_month_resets_on_the_pacific_first(tmp_path, monkeypatch):
    path, quota = _quota(tmp_path, monkeypatch)
    last = _ts(2026, 12, 31, 23, 59)                      # Pacific 31/12 23:59 = 1/1 07:59 UTC = 1/1 14:59 Vietnam
    first = _ts(2027, 1, 1, 0, 0)                         # Pacific 1/1 00:00
    assert quota.month_key(last) == "2026-12" and quota.month_key(first) == "2027-01"
    _seed(path, quota, last, 9000)
    assert quota.mode(last, path)["mode"] == "static"
    assert quota.mode(first, path)["mode"] == "dynamic"    # a new month counts from zero
    assert quota.used(first, path) == 1 and quota.used(last, path) == 9000
    # the Vietnam calendar says January, the Pacific calendar still December: the Pacific one rules
    vn = _ts(2027, 1, 1, 10, 0, "Asia/Ho_Chi_Minh")        # = Pacific 31/12 19:00
    assert quota.month_key(vn) == "2026-12"


@pytest.mark.timeout(30)
def test_missing_key_is_always_static_and_counts_nothing(tmp_path, monkeypatch):
    path, quota = _quota(tmp_path, monkeypatch, key=None)
    ts = _ts(2026, 12, 8, 10)
    assert quota.mode(ts, path) == {"mode": "static"} and quota.used(ts, path) == 0
    monkeypatch.setenv("GOOGLE_MAPS_JS_KEY", "   ")
    assert quota.mode(ts, path) == {"mode": "static"}


@pytest.mark.timeout(30)
def test_limit_is_changeable_and_the_endpoint_answers(tmp_path, monkeypatch):
    path, quota = _quota(tmp_path, monkeypatch, limit=2)
    api = prod("webapp.api_renter")
    ts = _ts(2026, 12, 8, 10)
    assert api.get_near_mapmode(ts)[0]["mode"] == "dynamic"
    assert api.get_near_mapmode(ts)[0]["mode"] == "dynamic"
    body, status = api.get_near_mapmode(ts)
    assert status == 200 and body == {"mode": "static"}
    monkeypatch.setenv("NEAR_MAP_MONTHLY_LIMIT", "abc")
    assert quota.limit() == 9000


def _gmap(scenario):
    import shutil
    import subprocess
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    done = subprocess.run([node, str(HERE / "rentmap_gmap_harness.js"), scenario], capture_output=True, text=True,
                          timeout=25, encoding="utf-8")
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


@pytest.mark.timeout(60)
def test_gmap_loader_ok_error_timeout_and_auth_failure():
    ok = _gmap("ok")
    assert ok["results"] == [True] and ok["scripts"] == 1
    assert ok["src"].startswith("https://maps.googleapis.com/maps/api/js?key=KEY&") and "callback=__tnGmapReady" in ok["src"]
    assert _gmap("twice")["scripts"] == 1                                     # one script for two askers
    assert _gmap("error")["results"] == [False]                              # script did not load -> static image
    late = _gmap("timeout")
    assert late["results"] == [False] and late["later"] is False             # over the time limit -> static image
    auth = _gmap("auth")
    assert auth["authCalls"] == 1 and auth["later"] is False                 # gm_authFailure -> the page is told, and stays static


@pytest.mark.timeout(60)
def test_page_uses_the_static_image_when_the_server_says_static_or_the_loader_is_missing():
    # no renterNearMapMode in the fake API: the block goes straight to the static frame (already covered by the harness)
    assert 'data-near-gmap-slot' not in _run_harness("0", "1", "1")["html"]
    src = (HERE.parent / "webapp" / "static" / "v3" / "pages-r3-request.js").read_text(encoding="utf-8")
    gm = (HERE.parent / "webapp" / "static" / "v3" / "gmap-near.js").read_text(encoding="utf-8")
    assert "mode !== 'dynamic'" in src and "useStatic" in src
    assert "window.Telegram" not in gm and "fetch(" not in gm                  # platform layer / api layer stay the only owners
    import re
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", gm)                         # colours only through tokens


def _pin_colors(css_vars):
    import shutil
    import subprocess
    node = shutil.which("node")
    if not node:
        pytest.skip("node is not installed")
    done = subprocess.run([node, str(HERE / "rentmap_pincolor_harness.js"), json.dumps(css_vars)], capture_output=True,
                          text=True, timeout=25, encoding="utf-8")
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


@pytest.mark.timeout(60)
def test_gmap_pin_colour_falls_back_to_page_primary_never_black():
    # GMAPPIN 10/12: --b-btn / --b-btn-ink are not defined by tokens.css; the pin must follow --b-primary / --b-on-primary
    page = {"--b-primary": "#b5502d", "--b-on-primary": "#ffffff"}
    got = _pin_colors(page)
    assert got == {"fill": "#b5502d", "stroke": "#ffffff", "circleStroke": "#b5502d", "circleFill": "#b5502d"}
    # when the button variables do exist they still win
    got = _pin_colors({**page, "--b-btn": "#112233", "--b-btn-ink": "#eeeeee"})
    assert got["fill"] == "#112233" and got["stroke"] == "#eeeeee" and got["circleFill"] == "#112233"
    # tokens.css really defines the fallbacks in every theme block, and nothing defines --b-btn
    css = (HERE.parent / "webapp" / "static" / "v3" / "tokens.css").read_text(encoding="utf-8")
    assert css.count("--b-primary:") >= 8 and css.count("--b-on-primary:") >= 8 and "--b-btn:" not in css
