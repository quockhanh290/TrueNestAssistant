"""Dòng lệnh copy-audit. Mỗi lệnh: có -h, in log rõ, mã thoát (0 ổn, 1 có vấn đề cần xem, 2 lỗi dùng lệnh),
chạy lại an toàn (snapshot/legacy không bao giờ ghi đè nội dung khác), cùng đầu vào cho cùng kết quả."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]          # copy-audit/
REPO = ROOT.parent


def _cfg():
    cfg = json.loads((ROOT / "config" / "sources.json").read_text(encoding="utf-8"))
    rules = json.loads((ROOT / "config" / "components.json").read_text(encoding="utf-8"))["rules"]
    return cfg, rules


def _log(*a):
    print(*a, flush=True)


def _latest(kind="head"):
    p = ROOT / "state" / "pointers.json"
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8")).get(kind)
    return None


def _set_pointer(**kw):
    p = ROOT / "state" / "pointers.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    d.update(kw)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8", newline="\n")


def cmd_discover(a):
    from . import snapshot as S
    cfg, rules = _cfg()
    tree = S.WorkTree(REPO) if not a.commit else S.GitTree(REPO, a.commit)
    srcs = S.select_sources(tree.paths, cfg)
    by = Counter()
    for p, lang in srcs.items():
        by[(S.component_of(p, rules)["component"], lang)] += 1
    _log("commit %s%s — %d tệp nguồn được chọn / %d tệp trong cây" % (tree.commit[:10], " (working tree bẩn)" if tree.dirty else "", len(srcs), len(tree.paths)))
    for (c, l), n in sorted(by.items()):
        _log("  %-16s %-5s %5d" % (c, l, n))
    if a.write:
        out = ROOT / "reports" / "discovery-sources.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps({"commit": tree.commit, "sources": srcs}, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        _log("ghi", out.relative_to(REPO))
    return 0


def cmd_snapshot(a):
    from . import snapshot as S
    cfg, rules = _cfg()
    out, man, reused = S.snapshot(REPO, ROOT, commit=a.commit, worktree=a.worktree, cfg=cfg, rules=rules, snapshot_id=a.id)
    _log("%s snapshot %s: %d bản ghi, %d ngoại lệ, %d tệp, commit %s%s" % (
        "dùng lại" if reused else "tạo", man["snapshot_id"], man["record_count"], man["exception_count"], man["files_scanned"],
        man["source_commit"][:10], " (bẩn)" if man["working_tree_dirty"] else ""))
    if a.pointer:
        _set_pointer(**{a.pointer: man["snapshot_id"]})
    return 0


def cmd_extract(a):
    """snapshot working tree (hoặc --commit) + xuất inventory/csv của snapshot đó."""
    a.pointer = a.pointer or "head"
    cmd_snapshot(a)
    from . import report
    sid = _latest(a.pointer)
    report.write_inventory(ROOT, sid)
    _log("ghi inventories/copy-inventory.jsonl + .csv cho", sid)
    return 0


def cmd_legacy_import(a):
    from . import legacy
    man, problems, wrote = legacy.import_legacy(Path(a.src), ROOT)
    _log("%s legacy: %d file" % ("đã đóng gói" if wrote else "đã có, khớp", len(man["files"])))
    for p in problems:
        _log("  VẤN ĐỀ:", p)
    return 1 if problems else 0


def cmd_legacy_bind(a):
    from . import legacy, snapshot as S
    leg = legacy.read_legacy(ROOT)
    if leg is None:
        _log("chưa có legacy zip. Chạy legacy-import --src <thư mục hoặc zip> trước (xem legacy/README.md).")
        return 1
    sid = a.snapshot or _latest("legacy_base")
    recs, man, _ = S.load(ROOT, sid)
    if man["source_commit"] != legacy.LEGACY_COMMIT:
        _log("snapshot %s ở commit %s, không phải commit gốc %s" % (sid, man["source_commit"][:10], legacy.LEGACY_COMMIT[:10]))
        return 2
    binds, stats = legacy.bind(REPO, leg, recs)
    out = ROOT / "legacy" / ("binding-%s.jsonl" % sid)
    out.write_text("".join(json.dumps(binds[k], ensure_ascii=False, sort_keys=True) + "\n" for k in sorted(binds)), encoding="utf-8", newline="\n")
    (ROOT / "legacy" / ("binding-%s.stats.json" % sid)).write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    _set_pointer(legacy_base=sid)
    for k, v in stats.items():
        _log("  %-44s %d" % (k, v))
    return 0


def cmd_diff(a):
    from . import reconcile
    base, head = a.base or _latest("legacy_base"), a.head or _latest("head")
    out, summary = reconcile.run(ROOT, base, head, carry=not a.no_approvals)
    _log("diff %s -> %s:" % (base, head))
    for k, v in summary["changes"].items():
        _log("  %-22s %d" % (k, v))
    if summary.get("approvals"):
        _log("phê duyệt mang sang:")
        for k, v in summary["approvals"].items():
            _log("  %-34s %d" % (k, v))
    _log("ghi", out.relative_to(REPO))
    return 0


def cmd_classify(a):
    from . import classify
    sid = a.snapshot or _latest("head")
    out, stats = classify.run(ROOT, sid)
    for k, v in stats.items():
        _log("  %-40s %d" % (k, v))
    _log("ghi", out.relative_to(REPO))
    return 0


def cmd_export(a):
    from . import export
    sid = a.snapshot or _latest("head")
    out, n = export.run(ROOT, sid, max_records=a.max_records)
    _log("ghi %d gói biên tập vào %s" % (n, out.relative_to(REPO)))
    return 0


def cmd_validate(a):
    from . import importer
    sid = a.snapshot or _latest("head")
    res = importer.run(ROOT, sid, [Path(p) for p in a.results], write=False)
    _log("hợp lệ %d · từ chối %d · cảnh báo %d" % (res["accepted"], res["rejected"], res["warnings"]))
    for line in res["sample_errors"][:20]:
        _log("  ", line)
    return 1 if res["rejected"] else 0


def cmd_import(a):
    from . import importer
    sid = a.snapshot or _latest("head")
    res = importer.run(ROOT, sid, [Path(p) for p in a.results], write=True, batch=a.batch)
    _log("nhập: hợp lệ %d · từ chối %d · cảnh báo %d -> %s" % (res["accepted"], res["rejected"], res["warnings"], res["out"]))
    return 1 if res["rejected"] else 0


def cmd_patch(a):
    if not a.dry_run:
        _log("Giai đoạn này chỉ cho phép --dry-run. Áp thật cần chủ sản phẩm duyệt ở một giai đoạn riêng.")
        return 2
    from . import patch
    sid = a.snapshot or _latest("head")
    res = patch.run(ROOT, REPO, sid, Path(a.accepted), a.batch)
    _log("dry-run: %d sửa được · %d cần làm tay · %d bị chặn -> %s" % (res["ok"], res["manual"], res["blocked"], res["out"]))
    return 0


def cmd_report(a):
    from . import report
    sid = a.snapshot or _latest("head")
    outs = report.run(ROOT, REPO, sid)
    for o in outs:
        _log("ghi", Path(o).relative_to(REPO))
    return 0


def cmd_check(a):
    """Kiểm hồi quy: snapshot working tree, so với snapshot gốc đã audit, báo câu chưa audit. Chỉ cảnh báo."""
    from . import reconcile, snapshot as S
    cfg, rules = _cfg()
    out, man, _ = S.snapshot(REPO, ROOT, worktree=True, cfg=cfg, rules=rules, snapshot_id=a.id)
    base = a.base or _latest("head")
    o, summary = reconcile.run(ROOT, base, man["snapshot_id"], carry=False, label="check")
    _log("so %s -> %s" % (base, man["snapshot_id"]))
    for k, v in summary["changes"].items():
        _log("  %-22s %d" % (k, v))
    warn = sum(v for k, v in summary["changes"].items() if k not in ("UNCHANGED",))
    _log("CẢNH BÁO: %d thay đổi câu chữ chưa qua biên tập (chỉ cảnh báo, không chặn)." % warn if warn else "không có thay đổi câu chữ.")
    return 1 if (a.strict and warn) else 0


def cmd_handoff(a):
    from . import handoff
    sid = a.snapshot or _latest("head")
    out, n = handoff.build(ROOT, sid)
    _log("đóng gói %d tệp -> %s (%.1f MB)" % (n, out.relative_to(REPO), out.stat().st_size / 1e6))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog="copy-audit", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("discover", help="liệt kê nguồn câu chữ theo thành phần/ngôn ngữ")
    p.add_argument("--commit")
    p.add_argument("--write", action="store_true")
    p.set_defaults(f=cmd_discover)
    for name, fn, h in (("snapshot", cmd_snapshot, "tạo snapshot bất biến"), ("extract", cmd_extract, "snapshot + xuất inventory jsonl/csv")):
        p = sub.add_parser(name, help=h)
        g = p.add_mutually_exclusive_group()
        g.add_argument("--commit", help="commit/nhánh (đọc qua git, không checkout)")
        g.add_argument("--worktree", action="store_true", help="đọc working tree (kể cả tệp chưa commit)")
        p.add_argument("--id", help="đặt tên snapshot (mặc định ngày-commit)")
        p.add_argument("--pointer", help="ghi tên snapshot vào state/pointers.json (head / legacy_base)")
        p.set_defaults(f=fn)
    p = sub.add_parser("legacy-import", help="đóng gói + kiểm SHA các file audit lịch sử")
    p.add_argument("--src", required=True)
    p.set_defaults(f=cmd_legacy_import)
    p = sub.add_parser("legacy-bind", help="nối mã S..... cũ vào snapshot ở commit 399cda9d")
    p.add_argument("--snapshot")
    p.set_defaults(f=cmd_legacy_bind)
    for name in ("reconcile", "diff"):
        p = sub.add_parser(name, help="so hai snapshot + mang phê duyệt cũ sang (reconcile = diff)")
        p.add_argument("--base")
        p.add_argument("--head")
        p.add_argument("--no-approvals", action="store_true")
        p.set_defaults(f=cmd_diff)
    p = sub.add_parser("classify", help="phân nhóm A/B/C cho snapshot")
    p.add_argument("--snapshot")
    p.set_defaults(f=cmd_classify)
    p = sub.add_parser("export", help="tạo gói biên tập theo luồng nghiệp vụ")
    p.add_argument("--snapshot")
    p.add_argument("--max-records", type=int, default=220)
    p.set_defaults(f=cmd_export)
    for name, fn in (("validate", cmd_validate), ("import", cmd_import)):
        p = sub.add_parser(name, help="kiểm (validate) hoặc nhập (import) kết quả biên tập JSONL")
        p.add_argument("results", nargs="+")
        p.add_argument("--snapshot")
        if name == "import":
            p.add_argument("--batch", required=True, help="tên đợt nhập, ví dụ 2026-12-20-daisy-intake")
        p.set_defaults(f=fn)
    p = sub.add_parser("patch", help="tạo bản vá (chỉ --dry-run)")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--accepted", required=True, help="editorial-results/<batch>/accepted.jsonl")
    p.add_argument("--batch", required=True)
    p.add_argument("--snapshot")
    p.set_defaults(f=cmd_patch)
    p = sub.add_parser("report", help="viết lại các báo cáo tổng hợp")
    p.add_argument("--snapshot")
    p.set_defaults(f=cmd_report)
    p = sub.add_parser("handoff", help="đóng gói bàn giao cho ChatGPT (quét bí mật trước)")
    p.add_argument("--snapshot")
    p.set_defaults(f=cmd_handoff)
    p = sub.add_parser("check", help="kiểm hồi quy câu chữ chưa audit (chỉ cảnh báo)")
    p.add_argument("--base")
    p.add_argument("--id")
    p.add_argument("--strict", action="store_true", help="thoát 1 khi có thay đổi (chưa bật trong CI)")
    p.set_defaults(f=cmd_check)
    a = ap.parse_args(argv)
    if sys.stdout.encoding and sys.stdout.encoding.lower() not in ("utf-8", "utf8"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass
    return a.f(a)
