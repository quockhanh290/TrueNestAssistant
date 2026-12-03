"""A1: the AI reader returns min price, lease, furnishing, pets, property type and the 9 SOFTREQ wishes, in 5 languages.

Real path (R7): feat_renter.on_text -> demand_ai.read_demand_ex, the model faked at urllib.request.urlopen. Meaning
checked on the saved draft (renter_drafts.parsed_fields). The real-model quality gate (held-out set) is NOT here.
"""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from ria_harness import (KEYS, STORE_KEY, EXAMPLE_VI, ai_on, ai_reply, env)  # noqa: E402,F401

# One request per language; the rule reader (client_request) reads none of the new fields in ru/zh/ko,
# so a value in the draft can only come from the AI answer.
SAMPLES = {
    "vi": (881101, "Cần căn hộ 2 phòng ngủ Sơn Trà 10-15 triệu, đủ đồ, ở 1 năm, có mèo, gần biển, yên tĩnh"),
    "en": (881102, "2 bedroom apartment in Son Tra, 10 to 15 million, fully furnished, one year, I have a cat, quiet, near the beach"),
    "ru": (881103, "Ищу квартиру с двумя спальнями в Сон Тра, 10-15 млн, с мебелью, на год, есть кошка, тихо, рядом с пляжем"),
    "zh": (881104, "在山茶郡找两居室公寓，1000万到1500万，全家具，租一年，有猫，安静，靠近海滩"),
    "ko": (881105, "선짜에 침실 2개 아파트, 1000만~1500만동, 풀옵션, 1년, 고양이 있어요, 조용하고 해변 근처"),
}


def _draft(env, uid):
    d = env.draft(uid)
    assert d is not None, "no draft saved"
    return d["parsed"]


def test_a1_prompt_names_every_new_key(env, monkeypatch):
    fake = ai_on(env, monkeypatch, ai_reply())
    env.say(881100, SAMPLES["en"][1], "en")
    assert len(fake.calls) == 1, "the AI reader must be used"
    system = fake.calls[0]["body"]["system"]
    # spec A1: the JSON keys the model must return, and the 9 SOFTREQ codes (db/softreq.py:25)
    for key in ("min_price_vnd", "lease_months", "furnishing", "pets", "property_type", STORE_KEY):
        assert key in system, key
    for code in KEYS:
        assert code in system, code
    for furn in ("full", "basic", "empty"):        # db/request_fields.py:13 furnishing codes
        assert furn in system, furn


def test_a1_ai_fields_reach_the_draft_in_five_languages(env, monkeypatch):
    for lang, (uid, sentence) in SAMPLES.items():
        fake = ai_on(env, monkeypatch, ai_reply(
            min_price_vnd=10_000_000, lease_months=12, furnishing="full", pets="allowed", property_type="apartment",
            **{STORE_KEY: ["quiet", "near_beach", "not_a_key", "quiet"]}))
        env.say(uid, sentence, lang)
        assert fake.calls, lang
        p = _draft(env, uid)
        assert p.get("max_price") == 15_000_000, (lang, p)
        assert p.get("min_price") == 10_000_000, (lang, p)
        assert p.get("lease_months") == 12, (lang, p)
        assert p.get("furnishing") == "full", (lang, p)
        assert p.get("pets") == "allowed", (lang, p)
        assert p.get("property_type") == "apartment", (lang, p)
        # unknown code dropped, duplicates dropped, KEYS order (db/softreq.py:25: near_beach before quiet)
        assert p.get(STORE_KEY) == ["near_beach", "quiet"], (lang, p)


def test_a1_bad_ai_values_are_dropped_good_ones_kept(env, monkeypatch):
    uid, sentence = SAMPLES["ko"]
    ai_on(env, monkeypatch, ai_reply(
        min_price_vnd=50_000_000,            # above the maximum 15 M: not a minimum
        lease_months=6, furnishing="luxury", pets="maybe", property_type="castle",
        **{STORE_KEY: ["car"]}))
    env.say(uid, sentence, "ko")
    p = _draft(env, uid)
    assert p.get("lease_months") == 6 and p.get(STORE_KEY) == ["car"], p       # good values kept
    assert p.get("min_price") is None, p
    assert p.get("furnishing") not in ("luxury",), p
    assert p.get("pets") not in ("maybe",), p
    assert p.get("property_type") != "castle", p
    for bad_lease in (0, 500, "12", True):
        ai_on(env, monkeypatch, ai_reply(lease_months=bad_lease, **{STORE_KEY: "car"}))
        env.say(uid + 50, sentence, "ko")
        q = _draft(env, uid + 50)
        assert q.get("lease_months") is None, (bad_lease, q)
        assert q.get(STORE_KEY) in (None, []), q           # a string is not a list of codes


def test_a1_empty_ai_wishes_are_filled_by_the_rules(env, monkeypatch):
    # The AI returns no wishes for a Vietnamese text the SOFTREQ patterns read (db/softreq.py:78-80): rules fill.
    ai_on(env, monkeypatch, ai_reply(**{STORE_KEY: []}))
    env.say(881110, "Cần căn 2 phòng ngủ Sơn Trà dưới 15 triệu, gần biển, có chỗ để ô tô", "vi")
    p = _draft(env, 881110)
    assert p.get(STORE_KEY) == ["near_beach", "car"], p


def test_a1_rule_path_reads_the_approved_example(env):
    # No API key: the rule path (demand_ai._fallback). The A2 example sentence must be understood in full.
    env.say(881120, EXAMPLE_VI, "vi")
    p = _draft(env, 881120)
    assert p.get("max_price") == 15_000_000 and p.get("lease_months") == 12, p
    assert p.get("furnishing") == "full" and p.get("pets") == "allowed", p
    assert p.get(STORE_KEY) == ["near_beach", "quiet"], p
    # R17 must-stay-empty probe: a text with only a wish and nothing else is still not a readable request
    out = env.say(881121, "yên tĩnh", "vi")
    d = env.draft(881121)
    assert d is None or not any(d["parsed"].get(k) for k in ("max_price", "bedrooms", "areas")), (out, d)
