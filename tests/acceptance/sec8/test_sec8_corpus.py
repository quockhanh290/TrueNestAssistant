"""SEC8 spec 5: 300 real PARSEGOLD posts. The rule road (keeper down / over cap) never loses a line the model kept
(gold_units.json, both measured runs agree), never lets a contact through, and the AI road with a keep-all model
gives the same text as the post's own units (the SEC7 layer cuts nothing on real posts).

ACCEPTANCE FILE (R21): do not edit / skip / xfail.
"""
import re

from sec8_harness import KeeperPolicy, install, keep, load, posts, units, world  # noqa: F401

GOLD = load("gold_units.json")["posts"]


def words(text):
    return " ".join(re.sub(r"[^\w]+", " ", str(text or "").lower()).split())


def test_gold_covers_the_300_posts():
    assert len(GOLD) == 300 and sum(len(v) for v in GOLD.values()) >= 2500, "gold file changed"
    assert {p["id"] for p in posts()} == set(GOLD)


def test_rule_road_keeps_every_gold_line_of_300_real_posts(world):
    install(world)
    lost = []
    for p in posts():
        res = keep(p["text"], use_ai=False)
        assert res.get("route") == "rules", res
        kept = " " + words(res.get("text")) + " "
        for unit in GOLD[p["id"]]:
            w = words(unit)
            if w and (" " + w + " ") not in kept:
                lost.append((p["id"], unit[:80]))
    assert lost == [], f"{len(lost)} information lines lost on the rule road, first: {lost[:5]}"
    assert world.ai.calls == []


def test_rule_road_drops_pure_noise_units(world):
    """'Chỉ giữ dòng có tín hiệu thông tin căn' (spec 3.2): units with no letters and no digits never survive, and
    the rule road drops at least a few clear non-information units over 300 posts (hashtag-only, bare contact
    labels). Not a precision gate: only proves the signal layer exists."""
    install(world)
    dropped = 0
    for p in posts():
        res = keep(p["text"], use_ai=False)
        for i in res.get("kept", []):
            assert re.search(r"[^\W_]", res["units"][i]), res["units"][i]
        dropped += len(res.get("dropped") or [])
    assert dropped >= 30, dropped


def test_no_phone_survives_either_road(world):
    install(world, KeeperPolicy())
    for p in posts()[:120]:
        for res in (keep(p["text"], use_ai=False), keep(p["text"])):
            assert not re.search(r"(?<!\d)0[35789]\d{8}(?!\d)", re.sub(r"[ .\-]", "", res.get("text") or "")), \
                (p["id"], res.get("text"))


def test_ai_road_with_a_keep_all_model_changes_no_real_post(world):
    install(world, KeeperPolicy())
    for p in posts()[:150]:
        res = keep(p["text"])
        assert res.get("route") == "ai", (p["id"], res.get("route"))
        assert words(res.get("text")) == words(" ".join(units(p["text"]))), p["id"]
        assert not any(d.get("warn") for d in res.get("dropped") or []), (p["id"], res.get("dropped"))
