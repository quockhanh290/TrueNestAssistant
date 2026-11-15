"""BF1 acceptance: photo label, one source for required flags, deterministic
street lookup, Q30 without the forward-source check.

Run from the tree root:  python -m pytest <path>/test_bf1.py -q
Tree root = $BF_ROOT or the current directory.  No real DB is written.
"""
import ast, collections, json, os, subprocess, sys, tempfile

ROOT = os.path.abspath(os.environ.get("BF_ROOT") or os.getcwd())
_TMP = tempfile.mkdtemp(prefix="bf1_")
sys.path.insert(0, ROOT)

import pytest  # noqa: E402

ENV = dict(
    os.environ,
    BOT_DB_PATH=os.path.join(_TMP, "scratch.db"),
    LISTING_AI=os.environ.get("LISTING_AI", "0"),
    PYTHONIOENCODING="utf-8",
)


def _py(code, *args, seed=None):
    env = dict(ENV)
    if seed is not None:
        env["PYTHONHASHSEED"] = str(seed)
    r = subprocess.run([sys.executable, "-c", code, ROOT, *args], env=env, cwd=ROOT,
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr[-1500:]
    return r.stdout


# ---------------------------------------------------------------- 1. photos
def _photos_row(count):
    from core import schema
    rows = schema.quality_rows({}, count)
    return next(r for r in rows if r["label"] == schema.COMMON_SCHEMA["photos"][3])


def test_photo_label_says_should_have_three_not_minimum():
    from core import schema
    label = schema.COMMON_SCHEMA["photos"][3].lower()
    assert "tối thiểu" not in label and "ít nhất" not in label
    assert "3" in label and "ảnh" in label and "nên" in label


def test_missing_photo_reason_does_not_demand_three():
    reason = _photos_row(1)["reason"].lower()
    assert reason, "a listing with 1 photo must still say what to improve"
    assert "ít nhất" not in reason and "tối thiểu" not in reason and "3" in reason


def test_one_photo_still_loses_the_quality_points_three_earn():
    from core import schema
    one, three = _photos_row(1), _photos_row(3)
    assert one["ok"] is False and one["earned"] == 0
    assert three["ok"] is True and three["earned"] == schema.COMMON_SCHEMA["photos"][2] == 7
    assert _photos_row(2)["earned"] == 0


def test_completeness_label_in_utils_does_not_call_three_a_minimum():
    # utils.py shows the same wording in the completeness list.
    from core import utils
    label = utils.COMPLETENESS_FIELDS["photos"][1].lower()
    assert "tối thiểu" not in label and "ít nhất" not in label


# --------------------------------------------------------- 2. required flags
EXPECTED_REQUIRED = {"price_vnd", "primary_phone", "district", "photos", "bedrooms",
                     "bathrooms", "property_type", "furnishing", "available_from",
                     "min_lease_months", "deposit_months", "pet_friendly"}


def test_required_flags_cover_exactly_the_twelve_publication_fields():
    from core import schema
    from db.listing_rules import REQUIRED_LISTING_FIELDS
    flagged = {k for k, v in schema.COMMON_SCHEMA.items() if v[1]}
    assert len(REQUIRED_LISTING_FIELDS) == 12
    # pet_policy is the rule's name; the schema row for it is pet_friendly.
    assert flagged == EXPECTED_REQUIRED
    assert (set(REQUIRED_LISTING_FIELDS) - {"pet_policy"}) | {"pet_friendly"} == flagged


def test_schema_rows_keep_their_shape_and_weights():
    from core import schema
    assert sum(v[2] for v in schema.COMMON_SCHEMA.values()) == 75
    for k, v in schema.COMMON_SCHEMA.items():
        assert len(v) == 4 and isinstance(v[1], bool), k


def test_required_flags_follow_the_rule_not_a_copy():
    # Drop one field from the rule, reload schema: the flag must follow it.
    code = (
        "import sys, importlib; sys.path.insert(0, sys.argv[1])\n"
        "from db import listing_rules as lr\n"
        "from core import schema\n"
        "lr.REQUIRED_LISTING_FIELDS = tuple(f for f in lr.REQUIRED_LISTING_FIELDS if f != 'bathrooms')\n"
        "importlib.reload(schema)\n"
        "print(schema.COMMON_SCHEMA['bathrooms'][1], schema.COMMON_SCHEMA['district'][1])\n")
    assert _py(code).split() == ["False", "True"]


@pytest.mark.parametrize("first", ["core.schema", "db", "db.listing_rules", "db.referral",
                                   "webapp.api", "db.listings"])
def test_no_import_cycle_whatever_loads_first(first):
    code = ("import sys, importlib; sys.path.insert(0, sys.argv[1])\n"
            f"importlib.import_module({first!r}); from core import schema\n"
            "print(len(schema.COMMON_SCHEMA))\n")
    assert int(_py(code).strip()) == 18


# ---------------------------------------------------- 3. street determinism
def _tie_texts():
    """Texts naming two catalog streets whose normalised names have equal length."""
    from geo import locations
    by = collections.defaultdict(list)
    for key, shown in sorted(locations._load()["street_by_norm"].items()):
        by[len(key)].append(shown)
    texts = []
    for length, names in sorted(by.items()):
        if length < 6:
            continue
        for i in range(0, min(len(names) - 1, 6), 2):
            texts.append(f"Cho thuê nhà {names[i]}, gần {names[i + 1]}")
    return texts


STREET_CHILD = (
    "import sys, json; sys.path.insert(0, sys.argv[1])\n"
    "from geo import locations\n"
    "texts = json.load(open(sys.argv[2], encoding='utf-8'))\n"
    "print(json.dumps([locations.find_street_in_text(t) for t in texts], ensure_ascii=False))\n")


def _street_results(texts_path, seed):
    return json.loads(_py(STREET_CHILD, texts_path, seed=seed))


def test_street_lookup_is_the_same_under_different_hash_seeds():
    texts = _tie_texts()
    assert len(texts) >= 30, "sample must hold many equal-length candidate pairs"
    path = os.path.join(_TMP, "texts.json")
    json.dump(texts, open(path, "w", encoding="utf-8"), ensure_ascii=False)
    res = {s: _street_results(path, s) for s in (1, 2, 3, 4)}
    assert sum(1 for x in res[1] if x) >= 20, "sample must mostly name a catalog street"
    for s in (2, 3, 4):
        diffs = [(t, res[1][i], res[s][i]) for i, t in enumerate(texts) if res[1][i] != res[s][i]]
        assert not diffs, f"seed 1 vs {s}: {len(diffs)} texts differ, e.g. {diffs[:2]}"


def test_street_lookup_still_finds_a_street_in_plain_text():
    text = "Cho thuê nhà Đường Mỹ Khê 1 gần biển"
    path = os.path.join(_TMP, "one.json")
    json.dump([text], open(path, "w", encoding="utf-8"), ensure_ascii=False)
    got = {s: _street_results(path, s)[0] for s in (1, 2, 3)}
    assert len(set(got.values())) == 1 and got[1], got


# ---------------------------------------------------------------- 4. Q30 sim
def _q_source():
    p = os.path.join(ROOT, "scripts", "e2e", "scenarios", "q.py")
    src = open(p, encoding="utf-8").read()
    tree = ast.parse(src)
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "Q30")
    seg = ast.get_source_segment(src, fn)
    return src, seg, seg.count("ck.hard(")


def test_q30_no_longer_asks_for_the_forward_source():
    _, q30, _ = _q_source()
    assert "forward_source" not in q30
    assert "ck.missing(" not in q30
    assert "in str(it)" not in q30


def test_q30_keeps_every_other_check():
    _, q30, hard = _q_source()
    assert hard >= 5, hard
    flat = q30.replace("'", '"')
    for needle in ("status == 200", "price_vnd", "photo_count", 'it.get("status")', "len(mine) == 1"):
        assert needle in flat, needle


def test_other_scenarios_keep_their_missing_checks():
    src, _, _ = _q_source()
    assert src.count("ck.missing(") >= 2


def test_q_module_still_imports():
    code = ("import sys; sys.path.insert(0, sys.argv[1]); "
            "import scripts.e2e.scenarios.q as q; print(callable(q.Q30))")
    assert _py(code).strip() == "True"
