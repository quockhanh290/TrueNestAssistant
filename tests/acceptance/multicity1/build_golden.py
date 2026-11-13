"""Write golden_multicity1.json from the code at the repository root. Run ONCE, on main.

    python .coord/multicity/tests/build_golden.py

Never rerun it on a tree that has the lane's code: an anchor rebuilt from new code
agrees with itself and proves nothing.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(ROOT), str(HERE)]
os.environ["LISTING_AI"] = "0"
os.environ["BOT_DB_PATH"] = os.path.join(tempfile.mkdtemp(prefix="mc1_golden_"), "x.db")

import golden_common as gc  # noqa: E402
from geo import locations  # noqa: E402

TEMPLATES = ("{}", "phường {}", "quận {}", "căn hộ 2PN {} giá 10tr", "cho thuê nhà ở {}, Đà Nẵng",
             "gần {}", "apartment in {}", "{} hoặc Sơn Trà", "đường {} Hải Châu")
EXTRA = ("", "   ", "Đà Nẵng", "da nang", "Danang", "TP Đà Nẵng", "Hội An", "hội an hoặc đà nẵng",
         "đà nẵng hoặc hội an", "Quận 1", "Quận 1, TP.HCM", "Hà Nội", "Hoàng Sa", "Hoàng Sa Sơn Trà",
         "Thuận Phước Bay", "sông Thu Bồn", "Bà Nà Hills", "Liên Chiểu", "phường Liên Chiểu",
         "quận Liên Chiểu", "Nguyễn Tri Phương", "Đường Đông Giang Sơn Trà", "gần Mỹ Khê",
         "giáp Sơn Trà", "Q.Hải Châu", "Q. Sơn Trà", "district Son Tra", "Ngu Hanh Son district",
         "Hòa Liên", "Thọ Quang", "Hòa Minh", "Phước Mỹ", "Phước Ninh", "Trần Phú", "Võ Nguyên Giáp")


def names():
    data = locations._load()
    out = {}
    out["units"] = sorted(u["name"] for u in data["admin_units"])
    out["legacy"] = sorted(data["legacy_districts"])
    out["old_units"] = sorted(data["old_unit_by_norm"])
    out["aliases"] = sorted(a["alias"] for a in data["alias_by_norm"].values())
    out["neighborhoods"] = sorted(n["name"] for n in data["neighborhoods"])
    out["buildings"] = sorted(b["name"] for b in data["buildings"])
    out["streets"] = sorted(s["name"] for s in data["streets"])
    return out


def main():
    start = time.time()
    commit = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"], text=True).strip()
    n = names()
    short = n["units"] + n["legacy"] + n["old_units"] + n["aliases"]
    texts = list(EXTRA) + [t.format(name) for name in short for t in TEMPLATES]
    texts += [t.format(name) for name in n["neighborhoods"] + n["buildings"] for t in TEMPLATES[:2]]
    texts += ["đường " + name for name in n["streets"]] + n["streets"]
    payloads = [{"district": d, "ward": None} for d in locations.OLD_DISTRICTS]
    payloads += [{"district": None, "ward": w} for w in n["units"] + n["aliases"]]
    payloads += [{"district": d, "ward": w} for d, w in zip(
        locations.OLD_DISTRICTS * 3, n["units"][:21])]
    payloads += [{"district": None, "ward": None}, {"district": "Quận 1", "ward": "Bến Nghé"}]

    outputs = [gc.digest(gc.text_outputs(locations, t)) for t in texts]
    pairs = gc.pair_outputs(locations, payloads)
    levels = gc.level_outputs(locations, payloads)
    rid = gc.rid_rows()
    rid_out = {str(i): [gc.text_key(t), gc.digest(gc.text_outputs(locations, t))] for i, t in rid}
    golden = {"commit": commit,
              "counts": {"texts": len(texts), "payloads": len(payloads), "pairs": len(pairs),
                         "pairs_true": pairs.count("1"), "rid_posts": len(rid)},
              "texts": texts, "text_outputs": outputs,
              "payloads": payloads, "pairs_digest": gc.digest(pairs), "pairs_true": pairs.count("1"),
              "levels_digest": gc.digest(levels),
              "catalogues": gc.catalogue_digests(),
              "rid": rid_out}
    path = HERE / "golden_multicity1.json"
    path.write_text(json.dumps(golden, ensure_ascii=False), encoding="utf-8")
    print(commit[:7], golden["counts"], "seconds", round(time.time() - start, 1),
          "bytes", path.stat().st_size)


if __name__ == "__main__":
    main()
