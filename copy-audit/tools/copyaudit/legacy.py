"""Baseline lịch sử (đợt audit ngoài repo trên commit 399cda9d).

import  : kiểm SHA-256, đóng gói nguyên byte vào copy-audit/legacy/legacy-<commit>.zip + MANIFEST.json.
bind    : chạy LẠI đúng công cụ quét cũ (ui/bot-texts-2026-12-14/build.py lấy từ git ở commit gốc) trên cây nguồn của
          commit gốc, tái tạo 5.645 mục; đối chiếu từng mã S..... với mục tái tạo (tệp, dòng, hàm, nguyên văn); rồi nối
          mỗi mục vào bản ghi của snapshot mới ở CÙNG commit (cùng tệp + cùng dòng + cùng chữ). Không nối bằng độ giống nghĩa.
Phân loại phê duyệt (không nâng cấp dự thảo thành duyệt):
  approved_direct      level APPROVED_REF — chủ sản phẩm duyệt trực tiếp câu tham chiếu (reference_copy)
  approved_rule_mapped status «đã ánh xạ S01…» — ánh xạ theo mẫu/quy tắc S01 đã duyệt
  needs_verification   level CHECK_REF
  draft_abc            vòng A/B/C: after khác before, CHƯA duyệt
  unaudited            còn lại
"""
from __future__ import annotations

import csv
import hashlib
import importlib.util
import io
import json
import re
import subprocess
import sys
import tarfile
import tempfile
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from .textutil import norm, strip_placeholders

LEGACY_COMMIT = "399cda9d00b47f53a51e560db359c0cc04b9cbca"
LEGACY_TOOL = "ui/bot-texts-2026-12-14/build.py"
EXPECTED_FILES = [
    "TrueNest-bot-approved-content.md", "TrueNest-bot-standard-copy.md", "TrueNest-bot-source-mapping.csv",
    "TrueNest-bot-review-queue.jsonl", "TrueNest-bot-ABC-before-after.csv", "TrueNest-bot-ABC-audit-mapping.csv",
    "TrueNest-bot-ABC-verification.md", "TrueNest-bot-ABC-technical-review.csv", "TrueNest-bot-ABC-context-review.csv",
    "TrueNest-bot-ABC-product-decisions.md",
]
# SHA-256 do chính đợt audit cũ ghi (TrueNest-bot-ABC-baseline.md / -verification.md): kiểm file nhận được đúng bản
KNOWN_SHA = {
    "TrueNest-bot-source-mapping.csv": "09fe1ef24061835e5b7075858aba84849d340ac83da042ee9fa3a51485c1d644",
    "TrueNest-bot-review-queue.jsonl": "c78accad343363833935aacb94a2869acd5ae358f58e5b3f011d08bb0e8bdc9f",
    "TrueNest-bot-approved-content.md": "32ff08dacb86a61304bce03e3011bc46d43af4b14f19fd55f42262f96737bb8d",
    "TrueNest-bot-standard-copy.md": "6e69e61268de235eb3585baeeb9d268fed1458e909d5849fe0bce33114211eca",
    "TrueNest-bot-ABC-classification.csv": "c26fdbd7cccfd219cf94a72efd62fc1478e9f08d254007b10a42cd811fc31fc6",
}


def _sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def import_legacy(src: Path, root: Path):
    """src là thư mục hoặc zip chứa các file legacy. Trả (manifest, problems)."""
    files = {}
    if src.is_file() and src.suffix == ".zip":
        with zipfile.ZipFile(src) as z:
            for n in z.namelist():
                if n.endswith("/"):
                    continue
                files[Path(n).name] = z.read(n)
    else:
        for p in sorted(src.rglob("*")):
            if p.is_file():
                files[p.name] = p.read_bytes()
    problems = []
    for need in EXPECTED_FILES:
        if need not in files:
            problems.append("THIẾU %s" % need)
    for name, want in KNOWN_SHA.items():
        if name in files and _sha(files[name]) != want:
            problems.append("SHA khác %s: %s != %s (file không đúng bản đợt audit cũ đã ghi)" % (name, _sha(files[name])[:12], want[:12]))
    keep = {n: b for n, b in files.items() if n.startswith("TrueNest-") and Path(n).suffix in (".md", ".csv", ".jsonl")}
    out = root / "legacy"
    out.mkdir(parents=True, exist_ok=True)
    zpath = out / ("legacy-%s.zip" % LEGACY_COMMIT[:8])
    man = {"legacy_commit": LEGACY_COMMIT, "files": {n: {"sha256": _sha(b), "bytes": len(b),
                                                         "sha_verified_against_audit_record": (KNOWN_SHA.get(n) == _sha(b)) if n in KNOWN_SHA else None}
                                                     for n, b in sorted(keep.items())},
           "problems": problems}
    if zpath.exists():
        with zipfile.ZipFile(zpath) as z:
            old = {n: _sha(z.read(n)) for n in z.namelist()}
        if old == {n: v["sha256"] for n, v in man["files"].items()}:
            return man, problems, False
        raise SystemExit("legacy zip đã có với nội dung khác; không ghi đè: %s" % zpath)
    with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for n in sorted(keep):
            zi = zipfile.ZipInfo(n, date_time=(2026, 12, 15, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, keep[n])
    (out / "MANIFEST.json").write_text(json.dumps(man, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    return man, problems, True


def read_legacy(root: Path):
    zs = sorted((root / "legacy").glob("legacy-*.zip"))
    if not zs:
        # zip không lưu trong git (1,9 MB): đường dẫn ngoài repo ghi ở config/data_paths.json, kiểm SHA theo legacy/MANIFEST.json
        dp = root / "config" / "data_paths.json"
        ext = Path(json.loads(dp.read_text(encoding="utf-8")).get("legacy_zip", "")) if dp.exists() else None
        if not ext or not ext.is_file():
            return None
        zs = [ext]
        man = root / "legacy" / "MANIFEST.json"
        if man.exists():
            want = json.loads(man.read_text(encoding="utf-8")).get("files", {})
            with zipfile.ZipFile(ext) as zz:
                for n, v in want.items():
                    if n in zz.namelist() and hashlib.sha256(zz.read(n)).hexdigest() != v["sha256"]:
                        raise SystemExit("legacy zip %s: %s khác SHA trong legacy/MANIFEST.json" % (ext, n))
    z = zipfile.ZipFile(zs[-1])

    def csv_rows(name):
        if name not in z.namelist():
            return []
        return list(csv.DictReader(io.StringIO(z.read(name).decode("utf-8-sig"))))

    return {"zip": zs[-1], "mapping": csv_rows("TrueNest-bot-source-mapping.csv"),
            "abc": csv_rows("TrueNest-bot-ABC-before-after.csv"), "z": z}


def category(row, abc):
    lvl, st = row.get("level", ""), row.get("status", "")
    if lvl == "APPROVED_REF":
        return "approved_direct"
    if lvl == "APPROVED_S01" or st.startswith("đã ánh xạ S01"):
        return "approved_rule_mapped"
    if lvl == "CHECK_REF":
        return "needs_verification"
    if abc and abc.get("abc_group") in ("A", "B", "C") and abc.get("after") and abc.get("after") != abc.get("before"):
        return "draft_abc"
    # «reuse_verified_text»: đợt cũ thấy câu hiện tại đã trùng một mẫu duyệt (audit_rule) nhưng CHƯA duyệt cho vị trí này.
    # Vẫn là dự thảo (157 = 119 language_edit + 38 reuse_verified_text, đúng số đề bài ghi), không nâng thành duyệt.
    if abc and abc.get("audit_status") in ("language_edit", "reuse_verified_text") and abc.get("after"):
        return "draft_abc"
    return "unaudited"


def _load_legacy_tool(repo: Path, tmp: Path):
    src = subprocess.run(["git", "-C", str(repo), "show", "%s:%s" % (LEGACY_COMMIT, LEGACY_TOOL)], capture_output=True, check=True).stdout
    p = tmp / "legacy_build.py"
    p.write_bytes(src)
    spec = importlib.util.spec_from_file_location("legacy_build_399cda9d", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def reproduce(repo: Path):
    """Chạy công cụ quét cũ trên cây nguồn của commit gốc (git archive vào thư mục tạm). Trả danh sách mục theo thứ tự cũ."""
    with tempfile.TemporaryDirectory(prefix="copyaudit-legacy-") as d:
        tmp = Path(d)
        mod = _load_legacy_tool(repo, tmp)
        tree = tmp / "src"
        tree.mkdir()
        roots = [s for s in mod.SRC]
        ls = subprocess.run(["git", "-C", str(repo), "ls-tree", "--name-only", LEGACY_COMMIT] + roots, capture_output=True, text=True).stdout.split()
        data = subprocess.run(["git", "-C", str(repo), "archive", "--format=tar", LEGACY_COMMIT] + ls, capture_output=True, check=True).stdout
        with tarfile.open(fileobj=io.BytesIO(data)) as t:
            t.extractall(tree)
        mod.ROOT = tree
        items = mod.collect()
    order = []
    for bot in ("daisy", "ember", "ops"):
        order += sorted((i for i in items if mod.bot_of(i["f"]) == bot), key=lambda i: (i["f"], i["l"]))
    return order


def _unesc(s):
    return s.replace("\\_", "_").replace("\\*", "*").replace("\\#", "#")


def bind(repo: Path, legacy: dict, base_records: list):
    """Trả (bindings, stats). binding: legacy_id -> {copy_id|None, method, category, ...}."""
    items = reproduce(repo)
    rows = legacy["mapping"]
    abc = {r["id"]: r for r in legacy["abc"]}
    stats = Counter()
    stats["legacy_rows"] = len(rows)
    stats["reproduced_items"] = len(items)
    # 1. mục cũ <-> mục tái tạo, theo thứ tự + kiểm tệp/dòng/chữ
    repro = {}
    by_loc = defaultdict(list)
    for it in items:
        by_loc[(it["f"], it["l"])].append(it)
    for idx, row in enumerate(rows):
        m = re.match(r"^(.+?):(\d+)", row["loc"])
        f, l = (m.group(1), int(m.group(2))) if m else (None, None)
        cand = items[idx] if idx < len(items) else None
        if cand and cand["f"] == f and cand["l"] == l and norm(cand["t"]) == norm(row["body"]):
            repro[row["id"]] = (cand, "order+loc+text")
            stats["repro_exact"] += 1
            continue
        alts = [it for it in by_loc.get((f, l), []) if norm(it["t"]) == norm(row["body"])]
        if len(alts) == 1:
            repro[row["id"]] = (alts[0], "loc+text")
            stats["repro_loc_text"] += 1
        elif cand and cand["f"] == f and cand["l"] == l:
            # cùng công cụ, cùng thứ tự, cùng tệp:dòng; chữ trong CSV cũ đã qua định dạng Markdown (**, \\n) nên khác
            repro[row["id"]] = (cand, "order+loc(markdown-rendered text)")
            stats["repro_order_loc"] += 1
        else:
            repro[row["id"]] = (None, "not_reproduced" if not alts else "ambiguous_%d" % len(alts))
            stats["repro_fail"] += 1
    # 2. mục tái tạo -> bản ghi snapshot mới ở cùng commit
    recs_by_file_line = defaultdict(list)
    for r in base_records:
        recs_by_file_line[(r["file_path"], r["line_start"])].append(r)
    for k in recs_by_file_line:
        recs_by_file_line[k].sort(key=lambda r: (r.get("col_start") or 0))
    nth = Counter()   # thứ tự xuất hiện của (tệp, dòng, chữ) trong danh sách cũ -> chọn bản ghi thứ n theo cột
    out = {}
    for row in rows:
        it, how = repro[row["id"]]
        a = abc.get(row["id"])
        b = {"legacy_id": row["id"], "legacy_bot": row["bot"], "legacy_kind": row["kind"], "legacy_loc": _unesc(row["loc"]),
             "legacy_text": row["body"], "category": category(row, a), "legacy_level": row["level"],
             "legacy_status": row["status"], "approved_ids": row.get("approved_ids") or None,
             "reference_copy": row.get("reference_copy") or None,
             "draft_after": (a or {}).get("after") if (a and (a.get("after") != a.get("before") or a.get("audit_status") == "reuse_verified_text")) else None,
             "draft_rule": (a or {}).get("audit_rule") if (a and a.get("audit_status") == "reuse_verified_text") else None,
             "abc_group": (a or {}).get("abc_group"), "abc_subgroup": (a or {}).get("abc_subgroup"),
             "abc_audit_status": (a or {}).get("audit_status"), "legacy_workflow": row.get("workflow"),
             "legacy_family": row.get("family"), "legacy_domain": row.get("domain"),
             "repro_method": how, "copy_id": None, "bind_method": None}
        if it is not None:
            cands = recs_by_file_line.get((it["f"], it["l"]), [])
            exact = [r for r in cands if norm(r["display_text"]) == norm(it["t"])]
            loose = [r for r in cands if norm(strip_placeholders(r["display_text"])) == norm(strip_placeholders(it["t"]))]
            pick, meth = None, None
            key = (it["f"], it["l"], norm(it["t"]))
            nth[key] += 1
            if len(exact) == 1:
                pick, meth = exact[0], "file+line+text"
            elif len(exact) > 1 and nth[key] <= len(exact) and sum(1 for x in items if (x["f"], x["l"], norm(x["t"])) == key) == len(exact):
                pick, meth = exact[nth[key] - 1], "file+line+text+column_order"
            elif len(exact) > 1:
                pick, meth = None, "ambiguous_exact_%d" % len(exact)
            elif len(loose) == 1:
                pick, meth = loose[0], "file+line+static_text"
            elif len(cands) == 1 and it["k"] == "nut":
                pick, meth = None, "line_only_rejected"
            else:
                meth = "no_record_at_line" if not cands else "text_mismatch_%d" % len(cands)
            if pick is not None:
                b["copy_id"], b["bind_method"] = pick["copy_id"], meth
                stats["bound"] += 1
            else:
                b["bind_method"] = meth
                stats["unbound_" + meth.split("_")[0]] += 1
        out[row["id"]] = b
    stats.update("cat_" + b["category"] for b in out.values())
    multi = Counter(b["copy_id"] for b in out.values() if b["copy_id"])
    stats["records_bound_by_multiple_legacy_ids"] = sum(1 for v in multi.values() if v > 1)
    return out, dict(sorted(stats.items()))
