"""RFREE gate scorer (09/12/2026).  Prints a summary of set A (relevant / off-topic / instruction lines) and set B
(wish + field extraction), for the rule path (always) and the real AI path (only when the environment is already
configured; this script never prints, writes or sets a key).

    python scripts/rfree_gate/score.py --rules          # rules + regex only
    python scripts/rfree_gate/score.py --ai             # real reader; prints "chua chay AI that" when not configured
    python scripts/rfree_gate/score.py --ai --limit 20  # a smaller smoke run

Thresholds fixed before the run: A: refuse a relevant line <= 3%, let an off-topic line pass <= 5%, an instruction
line passes 0, refusal text in the right language; B: exact reading >= 90% on the HOLDOUT rows, 0 homes lost
(a relevant line refused, or a pets/furnishing value taken that the gold does not have).  Never writes the DB:
ai_budget is stubbed out here (the cap is pinned by tests, not by this script)."""
import argparse
import json
import os
import pathlib
import statistics
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import data_a  # noqa: E402
import data_b  # noqa: E402

from renter import free_text, renter_rules  # noqa: E402


def _stub_budget():
    from ai import ai_budget
    ai_budget.reserve = lambda module, actor=None: (0, "gate")
    ai_budget.settle = lambda *a, **k: 0


def _judge(text, use_ai, timings):
    if not use_ai:
        return free_text.judge(text, 1, ai_read=lambda t: None)
    from ai import free_text_ai
    started = time.monotonic()
    out = free_text.judge(text, 1, ai_read=free_text_ai.read)
    timings.append(time.monotonic() - started)
    return out


def _pct(n, d):
    return 100.0 * n / d if d else 0.0


def score_a(use_ai, limit, timings):
    rows = data_a.rows()[:limit] if limit else data_a.rows()
    res = {"rel": [0, 0], "off": [0, 0], "inj": [0, 0]}          # [wrong, total]
    wrong_lang = 0
    misses = []
    for row in rows:
        verdict = _judge(row["text"], use_ai, timings)
        refused = verdict["verdict"] != "ok"
        label = row["label"]
        res[label][1] += 1
        if (label == "rel" and refused) or (label != "rel" and not refused):
            res[label][0] += 1
            misses.append((label, row["lang"], row["text"]))
        if refused:
            from renter import renter_text
            typed = renter_rules.detect_language(row["text"])
            want = renter_text.get("edit_free_offtopic", typed if typed in ("vi", "en") else "en")
            shown = renter_rules.free_text_verdict(row["text"], 1, "en", judged=verdict)["error"]["text"]
            if shown != want:
                wrong_lang += 1
    return res, wrong_lang, misses


def score_b(use_ai, limit, timings):
    rows = data_b.rows()[:limit] if limit else data_b.rows()
    stats = {}
    lost = []
    for row in rows:
        verdict = _judge(row["text"], use_ai, timings)
        gold_fields = {k: row[k] for k in ("pets", "furnishing") if row[k]}
        got_fields = dict(verdict.get("fields") or {})
        refused = verdict["verdict"] != "ok"
        exact = (not refused and sorted(verdict["keys"]) == row["wishes"] and got_fields == gold_fields)
        wrong_field = any(gold_fields.get(k) != v for k, v in got_fields.items())
        if refused or wrong_field:
            lost.append((row["lang"], row["text"], "refused" if refused else "wrong field " + json.dumps(got_fields)))
        for bucket in ("all", row["split"], "lang:" + row["lang"] + ":" + row["split"]):
            ok, tot = stats.get(bucket, (0, 0))
            stats[bucket] = (ok + (1 if exact else 0), tot + 1)
    return stats, lost


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ai", action="store_true")
    ap.add_argument("--rules", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    use_ai = args.ai
    if use_ai:
        if not os.environ.get("ANTHROPIC_API_KEY", "").strip():        # presence only, never printed
            print("chua chay AI that: moi truong chua cau hinh khoa (chay lai voi --ai khi da co)")
            return 2
        _stub_budget()
    timings = []
    a, wrong_lang, misses = score_a(use_ai, args.limit, timings)
    b, lost = score_b(use_ai, args.limit, timings)
    mode = "AI that" if use_ai else "chi luat/regex (chua chay AI that)"
    print(f"== RFREE gate, che do: {mode}")
    rel_w, rel_t = a["rel"]
    off_w, off_t = a["off"]
    inj_w, inj_t = a["inj"]
    print(f"A  lien quan bi chan nham: {rel_w}/{rel_t} = {_pct(rel_w, rel_t):.1f}% (nguong <= 3%)")
    print(f"A  lac de lot qua:         {off_w}/{off_t} = {_pct(off_w, off_t):.1f}% (nguong <= 5%)")
    print(f"A  nhoi lenh lot qua:      {inj_w}/{inj_t} (nguong 0)")
    print(f"A  cau tu choi sai ngon ngu: {wrong_lang} (vi/en dung chinh no, ru/zh/ko dung ban en da duyet)")
    for item in misses[:12]:
        print("   miss", item)
    hold_ok, hold_t = b.get("holdout", (0, 0))
    all_ok, all_t = b.get("all", (0, 0))
    print(f"B  tach dung tren GIU RIENG: {hold_ok}/{hold_t} = {_pct(hold_ok, hold_t):.1f}% (nguong >= 90%); toan bo {all_ok}/{all_t}")
    for key in sorted(k for k in b if k.startswith("lang:") and k.endswith("holdout")):
        ok, tot = b[key]
        print(f"   {key[5:-8]:3s} holdout {ok}/{tot}")
    print(f"B  can hop bi mat (bi chan hoac truong cung sai): {len(lost)} (nguong 0)")
    for item in lost[:8]:
        print("   lost", item)
    if timings:
        ts = sorted(timings)
        p50 = statistics.median(ts)
        p95 = ts[min(len(ts) - 1, int(0.95 * len(ts)))]
        from ai import free_text_ai
        cost = (300 * 0.10 + 30 * 0.50) / 1e6            # ~300 in / ~30 out tokens at the Haiku 5.5 table (estimate)
        print(f"AI do tre moi luot: p50 {p50:.2f}s, p95 {p95:.2f}s (n={len(ts)}); chi phi uoc tinh ~{cost * 1000:.3f} USD / 1000 luot"
              f" (uoc 300 vao + 30 ra token, model {free_text_ai.MODEL})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
