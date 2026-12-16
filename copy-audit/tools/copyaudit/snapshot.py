"""Snapshot: quét một cây nguồn (một commit qua git cat-file, hoặc working tree) thành inventory bất biến.

Định danh (copy_id) KHÔNG dựa trên số dòng và KHÔNG dựa trên nội dung chữ:
    khoá = đường dẫn :: phạm vi (hàm/lớp hoặc route) :: neo (cách dùng|hàm nhận|đối số|biến/khoá) :: thứ tự trong cùng neo
Đổi chữ giữ nguyên khoá -> diff thấy MODIFIED_TEXT. Chèn dòng phía trên không đổi khoá. Đổi tên hàm/chuyển tệp thì khoá
đổi, bước reconcile nối lại bằng nội dung + ngữ cảnh và ghi lý do (MOVED), mơ hồ thì AMBIGUOUS.
"""
from __future__ import annotations

import datetime as dt
import fnmatch
import gzip
import json
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

from . import EXTRACTOR_VERSION, SCHEMA_VERSION, deps, doc_extract, js_extract, py_extract
from .textutil import format_signature, has_vi, nfc, norm, placeholder_signature, sha, stable_json

TECH_USAGE = {"compare", "match", "regex", "key", "dict_key", "log", "exception", "sql", "docstring"}


class GitTree:
    def __init__(self, repo: Path, commit: str):
        self.repo = repo
        self.commit = subprocess.run(["git", "-C", str(repo), "rev-parse", commit], capture_output=True, text=True, check=True).stdout.strip()
        out = subprocess.run(["git", "-C", str(repo), "ls-tree", "-r", "--name-only", "-z", self.commit], capture_output=True, check=True).stdout
        self.paths = sorted(p for p in out.decode("utf-8").split("\0") if p)
        self.dirty = False
        self.label = self.commit

    def read_many(self, paths):
        """Đọc nhiều blob trong MỘT tiến trình git cat-file --batch."""
        if not paths:
            return {}
        inp = "".join("%s:%s\n" % (self.commit, p) for p in paths).encode("utf-8")
        out = subprocess.run(["git", "-C", str(self.repo), "cat-file", "--batch"], input=inp, capture_output=True, check=True).stdout
        res, pos = {}, 0
        for p in paths:
            nl = out.index(b"\n", pos)
            header = out[pos:nl].decode()
            pos = nl + 1
            if header.endswith("missing"):
                continue
            size = int(header.split()[-1])
            res[p] = out[pos:pos + size]
            pos += size + 1
        return res


class WorkTree:
    def __init__(self, repo: Path):
        self.repo = repo
        run = lambda *a: subprocess.run(["git", "-C", str(repo), *a], capture_output=True, check=True).stdout  # noqa: E731
        self.commit = run("rev-parse", "HEAD").decode().strip()
        tracked = run("ls-files", "-z").decode("utf-8").split("\0")
        others = run("ls-files", "-z", "--others", "--exclude-standard").decode("utf-8").split("\0")
        self.paths = sorted({p for p in tracked + others if p and (repo / p).is_file()})
        status = run("status", "--porcelain", "-z").decode("utf-8")
        self.dirty_files = sorted({e[3:] for e in status.split("\0") if len(e) > 3})
        self.dirty = bool(self.dirty_files)
        self.label = "worktree@" + self.commit

    def read_many(self, paths):
        return {p: (self.repo / p).read_bytes() for p in paths if (self.repo / p).is_file()}


def _match(path, pats):
    return any(fnmatch.fnmatchcase(path, p) for p in pats)


def select_sources(paths, cfg):
    sel = {}
    for p in paths:
        if _match(p, cfg["exclude"]) and not _match(p, cfg.get("force_include", [])):
            continue
        for lang, pats in cfg["include"].items():
            if _match(p, pats):
                if lang == "py" and not p.endswith(".py"):
                    continue
                sel[p] = lang
                break
    return dict(sorted(sel.items()))


def component_of(path, rules):
    for r in rules:
        if re.search(r["match"], path):
            return r
    return rules[-1]


def _copy_type(rec):
    u, nk, sink = rec["usage"], rec["node_kind"], (rec.get("sink") or "").split(".")[-1]
    if u in TECH_USAGE:
        return "technical_" + u
    if rec["audience"] == "ai_instruction" and u not in ("display", "button", "toast"):
        return "ai_instruction"
    if rec["component"] == "legal":
        return "legal_clause"
    if u == "button":
        return "button"
    if u == "toast":
        return "toast_or_alert"
    if nk.startswith("html_attr"):
        return "html_attribute:" + (rec.get("symbol_name") or "").replace("attr:", "")
    if nk == "html_text":
        return "html_text"
    if nk == "json_value":
        return "locale_string"
    if sink == "route":
        return "page_title"
    if sink in ("emptyState", "empty"):
        return "empty_state"
    if sink in ("failure", "errorState", "showError", "error"):
        return "error_state"
    if sink in ("showConfirm", "confirm"):
        return "confirmation"
    if u == "display" and rec["lang"] == "py":
        return "message"
    if u == "display":
        return "ui_text"
    if u == "fragment":
        return "fragment"
    if u == "bare":
        return "unused_or_bare_literal"
    return "prepared_text"


def build_records(tree, cfg, rules, progress=None):
    srcs = select_sources(tree.paths, cfg)
    blobs = tree.read_many(list(srcs))
    file_hashes, occ_all, exc_all = {}, [], []
    for path, lang in srcs.items():
        raw = blobs.get(path)
        if raw is None:
            continue
        file_hashes[path] = sha(raw.decode("utf-8", "replace"), 64)
        try:
            src = raw.decode("utf-8")
        except UnicodeDecodeError:
            exc_all.append({"path": path, "line": None, "kind": "decode_error", "detail": "không phải UTF-8"})
            continue
        if lang == "py":
            o, e = py_extract.extract(path, src)
        elif lang == "js":
            o, e = js_extract.extract(path, src)
        elif lang == "json":
            o, e = js_extract.json_extract(path, src)
        elif lang == "html":
            o, e = doc_extract.html_extract(path, src)
        else:
            o, e = doc_extract.block_extract(path, src, lang)
        occ_all += o
        exc_all += e
    # khoá định danh + thứ tự trong cùng neo
    occ_all.sort(key=lambda r: (r["path"], r["line_start"], r.get("col_start") or 0, r.get("offset_start") or 0, r["display_text"]))
    seen = Counter()
    records = []
    for r in occ_all:
        rule = component_of(r["path"], rules)
        anchor = "|".join(str(x or "") for x in (r["usage"], r.get("sink"), r.get("sink_arg"), r.get("symbol_name"), r.get("route_hint")))
        base = "%s::%s::%s" % (r["path"], r["parent_symbol"], anchor)
        seen[base] += 1
        key = "%s::%d" % (base, seen[base])
        text = nfc(r["display_text"])
        rec = {
            "copy_id": "C" + sha(key, 12),
            "identity_key": key,
            "component": rule["component"], "surface": rule["surface"], "audience": rule["audience"],
            "component_basis": "path_rule:" + rule["id"],
            "protected": rule.get("protected"),
            "language": "vi" if has_vi(text) else "en",
            "locale_key": r.get("locale_key"),
            "file_path": r["path"], "line_start": r["line_start"], "line_end": r["line_end"],
            "col_start": r.get("col_start"), "col_end": r.get("col_end"),
            "offset_start": r.get("offset_start"), "offset_end": r.get("offset_end"),
            "lang": r["lang"], "node_kind": r["node_kind"], "usage": r["usage"],
            "symbol_name": r.get("symbol_name"), "parent_symbol": r["parent_symbol"],
            "sink": r.get("sink"), "sink_arg": r.get("sink_arg"), "sink_chain": r.get("sink_chain"),
            "route_hint": r.get("route_hint"), "doc_hint": r.get("doc_hint"),
            "original_text": r.get("source_expression"), "display_text": text,
            "dynamic_variables": r.get("dynamic_variables") or [],
            "placeholder_signature": placeholder_signature(text), "format_signature": format_signature(text),
            "source_expression": r.get("source_expression"),
            "context_before": r.get("context_before"), "context_after": r.get("context_after"),
            "trigger_condition": " AND ".join(r.get("conditions") or []) or None,
            "user_action": "bấm nút" if r["usage"] == "button" else None,
            "system_action": (r.get("sink") if r["usage"] in ("display", "toast", "button") else None),
            "next_step": None,
            "patchable": bool(r.get("patchable")),
        }
        if rec["usage"] in TECH_USAGE:
            rec["audience_effective"] = "technical"
        elif rec["audience"] == "ai_instruction" and rec["usage"] in ("display", "button", "toast"):
            rec["audience_effective"] = "unknown"
        else:
            rec["audience_effective"] = rec["audience"]
        rec["copy_type"] = _copy_type(rec)
        rec["workflow_id"] = "%s:%s" % (rec["component"], rec["route_hint"] or Path(r["path"]).with_suffix("").as_posix())
        rec["workflow_step"] = rec["parent_symbol"]
        rec["content_hash"] = sha(norm(text))
        rec["context_hash"] = sha(stable_json([rec["component"], rec["audience_effective"], rec["usage"], rec["sink"],
                                               rec["symbol_name"], rec["parent_symbol"], rec["trigger_condition"], rec["route_hint"]]))
        rec.update({"approval_status": "unaudited", "approved_reference": None, "proposed_text": None,
                    "technical_risk": [], "review_status": "new", "notes": [], "usage_references": [], "fragment_of_line": r.get("fragment_of_line")})
        records.append(rec)
    dup = Counter(r["copy_id"] for r in records)
    for r in records:
        if dup[r["copy_id"]] > 1:
            exc_all.append({"path": r["file_path"], "line": r["line_start"], "kind": "identity_collision", "detail": r["identity_key"]})
    deps.annotate(records, tree, blobs, cfg)
    return records, exc_all, file_hashes, srcs


def snapshot(repo: Path, root: Path, commit=None, worktree=False, cfg=None, rules=None, snapshot_id=None, force=False):
    tree = WorkTree(repo) if worktree else GitTree(repo, commit or "HEAD")
    records, exc, fh, srcs = build_records(tree, cfg, rules)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    sid = snapshot_id or ("%s-%s%s" % (stamp[:8], tree.commit[:8], "-dirty" if tree.dirty else ""))
    out = root / "snapshots" / sid
    content_digest = sha(stable_json([[r["copy_id"], r["content_hash"], r["context_hash"]] for r in records]), 64)
    if out.exists():
        old = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
        if old.get("content_digest") == content_digest:
            _index_update(root, old)
            return out, old, True
        if not force:
            raise SystemExit("snapshot %s đã có với nội dung khác; không ghi đè. Đặt --id mới." % sid)
    out.mkdir(parents=True, exist_ok=True)
    for r in records:
        r["snapshot_id"] = sid
        r["source_commit"] = tree.commit
    by_lang = Counter(l for l in srcs.values())
    manifest = {
        "snapshot_id": sid, "source_commit": tree.commit, "working_tree_dirty": tree.dirty,
        "dirty_files": getattr(tree, "dirty_files", []), "extracted_at_utc": stamp, "extractor_version": EXTRACTOR_VERSION,
        "schema_version": SCHEMA_VERSION, "source_roots": cfg["include"], "excludes": cfg["exclude"],
        "files_scanned": len(fh), "files_by_lang": dict(sorted(by_lang.items())), "record_count": len(records),
        "exception_count": len(exc), "content_digest": content_digest,
        "config_digest": sha(stable_json([cfg, rules]), 64),
    }
    with gzip.open(out / "inventory.jsonl.gz", "wt", encoding="utf-8", newline="\n") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    (out / "exceptions.jsonl").write_text("".join(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n" for e in exc), encoding="utf-8", newline="\n")
    (out / "file_hashes.json").write_text(json.dumps(fh, ensure_ascii=False, indent=0, sort_keys=True), encoding="utf-8", newline="\n")
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    _index_update(root, manifest)
    return out, manifest, False


def _index_update(root: Path, man):
    """snapshots/INDEX.json (lưu trong git): đủ để dựng lại snapshot từ commit khi thư mục snapshot không có trên máy."""
    if man.get("working_tree_dirty") or man["snapshot_id"].startswith("check-"):
        return
    p = root / "snapshots" / "INDEX.json"
    idx = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    idx[man["snapshot_id"]] = {"source_commit": man["source_commit"], "record_count": man["record_count"],
                               "content_digest": man["content_digest"], "extractor_version": man["extractor_version"],
                               "config_digest": man["config_digest"]}
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(idx, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def _rebuild(root: Path, sid: str):
    """Snapshot không lưu trong git: dựng lại từ commit ghi trong INDEX.json, so content_digest với bản đã ghi."""
    p = root / "snapshots" / "INDEX.json"
    idx = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    if sid not in idx:
        raise SystemExit("không có snapshot %s trên máy và INDEX.json không ghi commit của nó; chạy snapshot --commit <commit> --id %s" % (sid, sid))
    e = idx[sid]
    cfg = json.loads((root / "config" / "sources.json").read_text(encoding="utf-8"))
    rules = json.loads((root / "config" / "components.json").read_text(encoding="utf-8"))["rules"]
    print("dựng lại snapshot %s từ commit %s …" % (sid, e["source_commit"][:10]), flush=True)
    _, man, _ = snapshot(root.parent, root, commit=e["source_commit"], cfg=cfg, rules=rules, snapshot_id=sid)
    if man["content_digest"] != e["content_digest"]:
        print("CẢNH BÁO: snapshot dựng lại khác bản đã ghi (bộ trích/cấu hình đổi từ bản %s); băm trong gói cũ có thể không còn khớp."
              % e["extractor_version"], flush=True)


def load(root: Path, sid: str):
    d = root / "snapshots" / sid
    if not (d / "inventory.jsonl.gz").exists():
        _rebuild(root, sid)
    with gzip.open(d / "inventory.jsonl.gz", "rt", encoding="utf-8") as f:
        recs = [json.loads(x) for x in f]
    man = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    exc = [json.loads(x) for x in (d / "exceptions.jsonl").read_text(encoding="utf-8").splitlines() if x.strip()]
    return recs, man, exc


def group_by(recs, key):
    g = defaultdict(list)
    for r in recs:
        g[r[key]].append(r)
    return g
