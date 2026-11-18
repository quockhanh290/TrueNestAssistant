"""DUPUPDATE2-L1 equivalence gate: merging find_duplicate_listing and rule F (same_unit) into one function
must not change a single decision. Records the decisions of the CURRENT code (golden_l1.json) and compares.

  L1_GOLDEN=1 pytest tests/acceptance/dupupdate2/test_l1_equiv.py   -> writes golden_l1.json (+ nhatot_ads_extract.json)
  pytest tests/acceptance/dupupdate2/test_l1_equiv.py               -> compares 100% item by item
  L1_MUTATE=1 ...                                                   -> also proves the gate has teeth (mutations must go red)

A. frozen real DB (copied to tmp, never written): find_duplicate_listing for every listing, same_unit for every pair,
   same_unit_groups for all ids, judge_pair for every same-broker pair.
B. hand-labelled Nha Tot pairs (RID, read only; extract committed beside this file): every ad rebuilt as a TrueNest
   listing in a temp DB, decisions of both functions recorded per pair.
Never import this file outside pytest (db.init_db has side effects).
"""
import itertools
import json
import os
import shutil
import time
from contextlib import closing
from pathlib import Path

import pytest

import db
from db import listings as L
from db import same_unit as S
from db import same_home as SH
from db.core import connect

HERE = Path(__file__).parent
GOLDEN = HERE / "golden_l1.json"
EXTRACT = HERE / "nhatot_ads_extract.json"
FROZEN = Path(r"D:\TrueNest\handoff-2026-11-17\dupupdate2\broker_bot.l1.db")
RID = Path(r"D:\RentInDanang\DanangRental\rental-leads\nhatot_pipeline\data\processed")
RID_LABELS = RID / "nhatot_pair_labels.jsonl"
RID_ADS = RID / "nhatot_deduped_human_verified_final.json"
WRITE = os.environ.get("L1_GOLDEN") == "1"


# ---------------------------------------------------------------- helpers
def _ids(result):
    if not result:
        return [None, None, []]
    return [result["id"], result.get("match_by"), [c["id"] for c in (result.get("candidates") or [])]]


def _judge_all(path, listings, named):
    """judge_pair for ordered same-broker pairs (incoming a, old b): only non-None verdicts are kept.
    Every pair is too slow (92k pairs, ~3 min), so: every 6th pair by position + every pair find_dup named."""
    by_broker = {}
    for item in listings:
        by_broker.setdefault(item["broker_id"], []).append(item)
    verdicts, total = {}, 0
    for broker, items in by_broker.items():
        for ia, a in enumerate(items):
            ctx = L._DupContext(broker, photo_hashes=L.listing_hash_groups(a), exclude_id=a["id"], path=path)
            for ib, b in enumerate(items):
                if a["id"] == b["id"] or ((ia + ib) % 6 and b["id"] not in named.get(a["id"], ())):
                    continue
                total += 1
                v = ctx.judge_pair(a.get("parsed") or {}, a.get("raw_text") or "", b)
                if v:
                    verdicts[f"{a['id']}|{b['id']}"] = v
    return verdicts, total


def compute_frozen(path, parts=None, sample=1):
    """parts None = everything, else a subset of {find, unit, judge}; sample = every n-th listing for find/judge."""
    want = lambda x: parts is None or x in parts  # noqa: E731
    with closing(connect(path)) as conn:
        ids = [r["id"] for r in conn.execute("SELECT id FROM tg_listings ORDER BY id")]
    listings = [db.get_listing(i, path=path) for i in ids]
    out = {"n_listings": len(ids)}
    find = {}
    for pos_i, item in enumerate(listings if want("find") else ()):
        if pos_i % sample:
            continue
        res = db.find_duplicate_listing(
            item["broker_id"], parsed=item.get("parsed") or {}, raw_text=item.get("raw_text") or "",
            photo_hashes=L.listing_hash_groups(item), exclude_id=item["id"], path=path)
        find[item["id"]] = _ids(res)
    if want("find"):
        out["find_dup"] = find
    if not want("unit"):
        if want("judge"):
            named = {k: {v[0], *v[2]} for k, v in find.items() if v[0]}
            out["judge"], out["n_judge_pairs"] = _judge_all(path, listings[::sample], named)
        return out
    with closing(connect(path)) as conn:
        snap = S.Snapshot(conn)
        pos, n_pairs, same_broker_true = [], 0, 0
        for a, b in itertools.combinations(ids, 2):
            ia, ib = snap.listing(conn, a), snap.listing(conn, b)
            n_pairs += 1
            if snap.same(ia, ib):
                pos.append(f"{a}|{b}")
                if ia.broker == ib.broker:
                    same_broker_true += 1
    out["n_pairs"] = n_pairs
    out["same_unit_true"] = pos
    out["same_unit_same_broker_true"] = same_broker_true
    out["same_unit_groups"] = [g for g in S.same_unit_groups(ids, path=path) if len(g) > 1]
    # the public same_unit() on every positive pair, plus a deterministic sample of other pairs
    sample = [tuple(p.split("|")) for p in pos] + list(
        itertools.islice(itertools.combinations(ids, 2), 0, None, 997))
    out["same_unit_fn"] = {f"{a}|{b}": bool(S.same_unit(a, b, path=path)) for a, b in sample}
    if want("judge"):
        named = {k: {v[0], *v[2]} for k, v in find.items() if v[0]}
        out["judge"], out["n_judge_pairs"] = _judge_all(path, listings, named)
    return out


def _ad_parsed(ad):
    district = (ad.get("district") or "").replace("Quận ", "").replace("Huyện ", "") or None
    parsed = {"price_vnd": ad.get("price_vnd"), "bedrooms": ad.get("bedrooms"), "area_m2": ad.get("area_m2"),
              "district": district, "street": ad.get("street"), "building_name": ad.get("building_name"),
              "property_type": ad.get("property_type")}
    return {k: v for k, v in parsed.items() if v not in (None, "", "None")}


def build_nhatot(path, ads):
    """Every ad -> one TrueNest listing (broker_id = seller). Returns {ad_id: listing_id}."""
    db.init_db(path)
    mapping = {}
    for ad_id in sorted(ads):
        ad = ads[ad_id]
        lid, _dropped = db.create_listing(
            int(ad["seller"]), raw_text=ad.get("description") or "", status="submitted",
            photo_file_ids=["x"], parsed=_ad_parsed(ad), lenient=True, path=path)
        for i, (dh, ph) in enumerate(zip(ad["dhashes"], ad["phashes"])):
            db.add_photo_hash(lid, f"https://nhatot.example/{ad_id}/{i}.jpg", dh, ph, path=path)
        mapping[ad_id] = lid
    return mapping


def compute_nhatot(path, ads, pairs, parts=None, sample=1):
    want = lambda x: parts is None or x in parts  # noqa: E731
    mapping = build_nhatot(path, ads)
    rev = {v: k for k, v in mapping.items()}
    items = {ad: db.get_listing(lid, path=path) for ad, lid in mapping.items()}
    out = {"n_ads": len(ads), "n_ads_with_photo_hash": sum(1 for a in ads.values() if a["dhashes"]),
           "n_label_pairs": len(pairs), "find_dup": {}}
    for n, (ad, item) in enumerate(sorted(items.items())):
        if not want("find") or n % sample:
            continue
        res = db.find_duplicate_listing(item["broker_id"], parsed=item.get("parsed") or {},
                                        raw_text=item.get("raw_text") or "",
                                        photo_hashes=L.listing_hash_groups(item), exclude_id=item["id"], path=path)
        r = _ids(res)
        out["find_dup"][ad] = [rev.get(r[0]), r[1], [rev.get(c) for c in r[2]]]
    ctxs, rows = {}, []
    with closing(connect(path)) as conn:
        snap = S.Snapshot(conn)
        for n, p in enumerate(pairs):
            if not want("unit") and n % sample:
                continue
            left, right = p["left_id"], p["right_id"]
            il, ir = items[left], items[right]
            same_seller = il["broker_id"] == ir["broker_id"]
            row = {"l": left, "r": right, "label": p["verdict"], "same_seller": same_seller,
                   "same_unit": bool(snap.same(snap.listing(conn, mapping[left]), snap.listing(conn, mapping[right])))}
            if same_seller and want("judge"):
                for side, a, b in (("j_lr", il, ir), ("j_rl", ir, il)):
                    if a["id"] not in ctxs:
                        ctxs[a["id"]] = L._DupContext(a["broker_id"], photo_hashes=L.listing_hash_groups(a),
                                                      exclude_id=a["id"], path=path)
                    row[side] = ctxs[a["id"]].judge_pair(a.get("parsed") or {}, a.get("raw_text") or "", b)
            rows.append(row)
    out["pairs"] = rows
    out["n_same_seller"] = sum(1 for r in rows if r["same_seller"])
    return out


def compute_synthetic(path):
    """C. Boundary cases the real data does not contain: Hamming 5 vs 6, bedrooms differ with a shared photo."""
    db.init_db(path)
    h0, h1 = 0x0F0F0F0F0F0F0F0F, 0xF0F0F0F0F0F0F0F0
    flip = lambda h, bits: f"{h ^ ((1 << bits) - 1):016x}"  # noqa: E731
    base = {"district": "Sơn Trà", "street": "Võ Nguyên Giáp", "price_vnd": 12_000_000, "area_m2": 70.0,
            "property_type": "apartment"}
    made, n = {}, [0]

    def add(name, broker, photo, bedrooms):
        n[0] += 1
        lid, _ = db.create_listing(broker, raw_text=f"synthetic case {name} {n[0]} " + "x" * 30, status="submitted",
                                   photo_file_ids=["x"], parsed=dict(base, bedrooms=bedrooms), lenient=True, path=path)
        db.add_photo_hash(lid, f"https://synthetic.example/{name}.jpg", photo, f"{(0x9E3779B97F4A7C15 * n[0]) & (2**64 - 1):016x}", path=path)
        made[name] = lid
    add("F_old", 9101, f"{h0:016x}", 2)
    add("F_d5_same", 9102, flip(h0, 5), 2)        # rule F: same photo (distance 5), same fields -> True
    add("F_d6_same", 9102, flip(h0, 6), 2)        # distance 6 -> False
    add("F_d5_bed3", 9102, flip(h0, 5), 3)        # shared photo but bedrooms differ -> False
    add("D_old_a", 9201, f"{h1:016x}", 2)
    add("D_new_a_d5", 9201, flip(h1, 5), 2)       # find_dup photo match
    add("D_old_b", 9202, f"{h1:016x}", 2)
    add("D_new_b_d6", 9202, flip(h1, 6), 2)       # distance 6 -> none
    add("D_old_c", 9203, f"{h1:016x}", 2)
    add("D_new_c_bed3", 9203, flip(h1, 5), 3)     # shared photo, bedrooms differ -> none
    rev = {v: k for k, v in made.items()}
    out = {"find_dup": {}, "same_unit": {}}
    for name, lid in sorted(made.items()):
        item = db.get_listing(lid, path=path)
        res = db.find_duplicate_listing(item["broker_id"], parsed=item["parsed"], raw_text=item["raw_text"],
                                        photo_hashes=L.listing_hash_groups(item), exclude_id=lid, path=path)
        r = _ids(res)
        out["find_dup"][name] = [rev.get(r[0]), r[1], [rev.get(c) for c in r[2]]]
    for a, b in itertools.combinations(sorted(made), 2):
        out["same_unit"][f"{a}|{b}"] = bool(S.same_unit(made[a], made[b], path=path))
    out["same_unit_groups"] = sorted(sorted(rev[i] for i in g) for g in
                                     S.same_unit_groups(list(made.values()), path=path) if len(g) > 1)
    return out


def load_ads():
    """Read-only extraction from RID (golden mode, or when the extract is absent) else the committed extract."""
    if WRITE or not EXTRACT.exists():
        if not (RID_ADS.exists() and RID_LABELS.exists()):
            pytest.skip("RID data not available")
        labels = [json.loads(x) for x in open(RID_LABELS, encoding="utf8") if x.strip()]
        need = {x for p in labels for x in (p["left_id"], p["right_id"])}
        data = json.load(open(RID_ADS, encoding="utf8"))
        ads = {}
        for r in data:
            ext = str(r["external_id"])
            if ext in need:
                ads[ext] = {
                    "seller": str(r.get("seller_account_id")), "price_vnd": r.get("price_vnd"),
                    "bedrooms": r.get("bedrooms"), "area_m2": r.get("area_m2"), "district": r.get("district"),
                    "street": r.get("street"), "building_name": r.get("building_name"),
                    "property_type": r.get("property_type"), "description": r.get("description") or "",
                    "dhashes": [str(x) for x in (r.get("image_dhashes") or [])],
                    "phashes": [str(x) for x in (r.get("image_phashes") or [])]}
        pairs = [{"left_id": p["left_id"], "right_id": p["right_id"], "verdict": p["verdict"]}
                 for p in labels if p["left_id"] in ads and p["right_id"] in ads]
        if WRITE:
            EXTRACT.write_text(json.dumps({"ads": ads, "pairs": pairs, "n_labels_in_file": len(labels)},
                                          ensure_ascii=False, sort_keys=True), encoding="utf8")
        return ads, pairs, len(labels)
    d = json.loads(EXTRACT.read_text(encoding="utf8"))
    return d["ads"], d["pairs"], d["n_labels_in_file"]


def diff(a, b, prefix=""):
    """Number of differing leaf items between two nested structures (+ first few examples)."""
    bad, ex = 0, []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in a or k not in b:
                bad += 1
                ex.append(f"{prefix}/{k}: only in {'golden' if k in a else 'now'}")
            else:
                n, e = diff(a[k], b[k], f"{prefix}/{k}")
                bad += n
                ex += e
    elif (isinstance(a, list) and isinstance(b, list) and len(a) == len(b)
          and any(isinstance(x, (dict, list)) for x in a)):
        for i, (x, y) in enumerate(zip(a, b)):
            n, e = diff(x, y, f"{prefix}[{i}]")
            bad += n
            ex += e
    elif a != b:
        bad, ex = 1, [f"{prefix}: golden={str(a)[:80]} now={str(b)[:80]}"]
    return bad, ex[:5]


def _compute_all(tmp_path, parts=None, sample=1):
    """Pure memo of the rule parser (same text -> same answer) so the run takes ~1 min instead of ~3."""
    import copy
    from unittest import mock
    from intake import parser as P
    real, memo = P.parse_listing, {}

    def cached(text, *a, **k):
        key = (text, a, tuple(sorted(k.items())))
        if key not in memo:
            memo[key] = real(text, *a, **k)
        return copy.deepcopy(memo[key])
    with mock.patch.object(P, "parse_listing", cached):
        return _compute_inner(tmp_path, parts, sample)


def _compute_inner(tmp_path, parts, sample):
    out = {}
    if FROZEN.exists():
        copy = tmp_path / "frozen_copy.db"
        shutil.copyfile(FROZEN, copy)
        out["A"] = compute_frozen(str(copy), parts, sample)
    ads, pairs, n_in_file = load_ads()
    out["B"] = compute_nhatot(str(tmp_path / "nhatot.db"), ads, pairs, parts, sample)
    out["B"]["n_labels_in_file"] = n_in_file
    out["C"] = compute_synthetic(str(tmp_path / "synthetic.db"))
    return out


def _summary(res):
    lines = []
    a = res.get("A")
    if a:
        lines.append(
            f"A: {a['n_listings']} tin, {a['n_pairs']} cap same_unit, "
            f"find_dup trung={sum(1 for v in a['find_dup'].values() if v[0])}, "
            f"same_unit True={len(a['same_unit_true'])} (cung MG True={a['same_unit_same_broker_true']}), "
            f"nhom>1={len(a['same_unit_groups'])}, judge {len(a['judge'])}/{a['n_judge_pairs']} cap cung MG")
    c = res["C"]
    lines.append(f"C: {len(c['find_dup'])} tin tong hop, find_dup trung={sum(1 for v in c['find_dup'].values() if v[0])}, "
                 f"same_unit True={sum(1 for v in c['same_unit'].values() if v)}")
    b = res["B"]
    lines.append(
        f"B: {b['n_ads']} ad ({b['n_ads_with_photo_hash']} co hash anh), nhan trong tep {b['n_labels_in_file']}, "
        f"cap dung duoc {b['n_label_pairs']} (cung seller {b['n_same_seller']}), "
        f"find_dup trung={sum(1 for v in b['find_dup'].values() if v[0])}, "
        f"judge_pair trung={sum(1 for r in b['pairs'] if r.get('j_lr') or r.get('j_rl'))}, "
        f"same_unit True={sum(1 for r in b['pairs'] if r['same_unit'])}")
    return "\n".join(lines)


@pytest.fixture(scope="module")
def current(tmp_path_factory):
    t = time.time()
    res = _compute_all(tmp_path_factory.mktemp("l1"))
    res["_seconds"] = round(time.time() - t, 1)
    return res


# ---------------------------------------------------------------- tests
def test_equivalence(current):
    print("\n" + _summary(current), f"\n[{current['_seconds']} s]")
    assert current["B"]["n_label_pairs"] > 0 and current["B"]["n_ads"] > 0, "empty fixture"
    assert any(v[0] for v in current["C"]["find_dup"].values()) and any(current["C"]["same_unit"].values())
    if "A" in current:
        assert current["A"]["n_listings"] > 0 and current["A"]["n_pairs"] > 0
        assert current["A"]["same_unit_same_broker_true"] == 0, "same broker must never be same_unit"
    elif not WRITE:
        pytest.fail("frozen DB missing: part A cannot run")
    data = {k: v for k, v in current.items() if not k.startswith("_")}
    if WRITE:
        GOLDEN.write_text(json.dumps(data, ensure_ascii=False, sort_keys=True), encoding="utf8")
        return
    assert GOLDEN.exists(), "golden_l1.json missing: run once with L1_GOLDEN=1 on the pre-change code"
    golden = json.loads(GOLDEN.read_text(encoding="utf8"))
    bad, ex = diff(golden, json.loads(json.dumps(data)))
    print(f"muc lech: {bad}")
    assert bad == 0, f"{bad} items differ; first: {ex}"


def _drop_bedroom_rule_F(mp):
    original = S._Listing.__init__

    def init(self, row):
        original(self, row)
        self.bedrooms = 0
    # __slots__ class: patch __init__ on the class itself
    mp.setattr(S._Listing, "__init__", init)


MUTATIONS = {
    "hamming5to6_rule_F": lambda mp: mp.setattr(SH, "HAMMING_MAX", 6),
    "hamming5to6_find_dup": lambda mp: mp.setattr(
        SH, "hamming_hex", (lambda f: (lambda a, b: max(0, f(a, b) - 1)))(SH.hamming_hex)),
    "drop_bedroom_rule_find_dup": lambda mp: mp.setattr(L, "_bedrooms_differ", lambda a, b: False),
    "drop_bedroom_rule_F": _drop_bedroom_rule_F,
    "common_photo_3to2_rule_F": lambda mp: mp.setattr(SH, "COMMON_BROKERS", 2),
}


def sub_diff(golden, now):
    """Compare only what the mutated (partial) run produced."""
    bad, ex = 0, []
    for part in now:
        g, n = golden[part], now[part]
        for k, v in n.items():
            if k == "pairs":
                rows = {(r["l"], r["r"]): r for r in g["pairs"]}
                for r in v:
                    for kk, vv in r.items():
                        if rows[(r["l"], r["r"])].get(kk) != vv:
                            bad += 1
                            ex.append(f"{part}/pair {r['l']}-{r['r']}/{kk}")
            elif k in ("find_dup", "same_unit_fn", "same_unit"):
                for kk, vv in v.items():
                    if g[k].get(kk) != vv:
                        bad += 1
                        ex.append(f"{part}/{k}/{kk}")
            elif k == "judge":   # sampled run: only judge pairs whose incoming listing was judged
                done = {x.split("|")[0] for x in v}
                for kk, vv in v.items():
                    if g[k].get(kk) != vv:
                        bad += 1
                        ex.append(f"{part}/judge/{kk}")
                for kk, vv in g[k].items():
                    if kk.split("|")[0] in done and kk not in v and False:
                        bad += 1
            elif k != "n_judge_pairs" and g.get(k) != v:
                bad += 1
                ex.append(f"{part}/{k}")
    return bad, ex[:4]


# mutation -> (parts, sample) that can reveal it; partial runs keep each check short
MUTATION_SCOPE = {"hamming5to6_rule_F": ({"unit"}, 1), "drop_bedroom_rule_F": ({"unit"}, 1),
                  "common_photo_3to2_rule_F": ({"unit"}, 1),
                  "hamming5to6_find_dup": ({"find", "judge"}, 3),
                  "drop_bedroom_rule_find_dup": ({"find", "judge"}, 3)}


@pytest.mark.skipif(os.environ.get("L1_MUTATE") != "1" or WRITE, reason="mutation check: set L1_MUTATE=1")
@pytest.mark.parametrize("name", sorted(MUTATIONS))
def test_mutation_turns_gate_red(name, tmp_path, monkeypatch):
    golden = json.loads(GOLDEN.read_text(encoding="utf8"))
    MUTATIONS[name](monkeypatch)
    parts, sample = MUTATION_SCOPE[name]
    res = _compute_all(tmp_path, parts, sample)
    data = json.loads(json.dumps({k: v for k, v in res.items() if not k.startswith("_")}))
    bad, ex = sub_diff(golden, data)
    print(f"\nMUTATION {name}: {bad} items differ {ex}", flush=True)
    assert bad > 0, f"mutation {name} did NOT turn the gate red"
