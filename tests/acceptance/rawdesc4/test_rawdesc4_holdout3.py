"""RAWDESC4 spec §6: development check on the 60 holdout-3 posts (a SEEN set since 08/11 — not a blind gate).

Every post the language rule sends to the machine road goes through THE shared function draft_from_source:
* 0 API calls, 0 desc_ai_calls rows (cost 0);
* 0 wrong meaning: every phrase written is in the allowed label table under its own label (spec §3);
* 0 contact leak;
* >= 90% of the posts with salient amenities keep ALL of them (holdout-3 verdict: RAWDESC3 kept 80-85%).
  Salient amenities and the "kept" check are the verdict's own (amen.py rules, stored in the fixture / harness)."""
import re

import pytest

from rawdesc4_harness import KEPT_RX, foreign_phrases, load_holdout3, need, world  # noqa: F401

PHONE_RUN = re.compile(r"\d(?:[\s.\-()]{0,2}\d){7,}")


def _run_machine_road(world):
    rawdesc = need("db.rawdesc")
    rows = []
    for item in load_holdout3():
        if need("db.rawdesc", "is_vietnamese")(item["text"]):
            continue
        listing = world.listing(raw=item["text"], parsed=item["parsed"])
        out = rawdesc.draft_from_source(listing, door="rewrite", path=world.path)
        rows.append((item, out))
    return rows


@pytest.mark.skip(reason="DESCFIX2 Khanh 09/11: mọi tin qua AI, bỏ đường máy (draft_from_source không còn route machine); đường mới kiểm ở descfix2/test_descfix2_route.py")
def test_holdout3_machine_road(world):
    rows = _run_machine_road(world)
    assert len(rows) >= 48, f"spec §2.1 sends >= 48 of 60 holdout-3 posts to the machine, got {len(rows)}"
    assert world.ai.calls == [], f"{len(world.ai.calls)} API calls on the machine road"
    assert world.call_rows() == 0

    bad_kind, wrong, leaks, with_amen, full, missing = [], [], [], 0, 0, []
    for item, out in rows:
        if out["kind"] not in ("ok", "empty"):
            bad_kind.append((item["n"], out["kind"]))
            continue
        text = out["text"]
        if text:
            wrong.extend((item["n"], f) for f in foreign_phrases(text))
            if len(text) > 400:
                wrong.append((item["n"], "over_400"))
        if PHONE_RUN.search(text) or "@" in text or "http" in text.lower():
            leaks.append(item["n"])
        if item["need"]:
            with_amen += 1
            lost = [k for k in item["need"] if not re.search(KEPT_RX[k], text.lower())]
            if lost:
                missing.append((item["n"], lost))
            else:
                full += 1
    assert bad_kind == [], bad_kind
    assert wrong == [], wrong
    assert leaks == [], leaks
    assert with_amen >= 35, with_amen
    share = full / with_amen
    assert share >= 0.90, f"kept all salient amenities in {full}/{with_amen} = {share:.0%}; lost: {missing}"


@pytest.mark.skip(reason="DESCFIX2 Khanh 09/11: mọi tin qua AI, bỏ đường máy (draft_from_source không còn route machine); đường mới kiểm ở descfix2/test_descfix2_route.py")
def test_holdout3_empty_share_is_reported_not_gated(world):
    """Spec §6: empty texts are allowed (no AI to 'find' anything) but must stay a minority (< 1/3)."""
    rows = _run_machine_road(world)
    empty = [item["n"] for item, out in rows if out["kind"] == "empty"]
    assert len(empty) * 3 < len(rows), f"{len(empty)}/{len(rows)} empty: {empty}"
