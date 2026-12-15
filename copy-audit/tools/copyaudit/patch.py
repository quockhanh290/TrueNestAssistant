"""Bản vá DRY-RUN: không bao giờ ghi vào mã nguồn.

Cho mỗi kết quả đã nhận (accepted) có REWRITE/REUSE_APPROVED:
  1. chặn (blocked) nếu nhóm C1–C4/P/AI, chuỗi bị code so khớp, mảnh lồng, khoá bảng dịch EN chưa có bản EN cập nhật,
     hoặc tệp nguồn đã đổi so với snapshot (băm tệp khác);
  2. làm tay (manual) nếu literal không thay tự động an toàn được (chuỗi nối +, %-format, chuỗi raw, HTML có thực thể...);
  3. còn lại: dựng tệp mới TRONG BỘ NHỚ (chỉ thay đúng literal, giữ nguyên biểu thức), kiểm cú pháp tệp mới, QUÉT LẠI tệp mới
     và đòi câu hiển thị tại vị trí đó đúng bằng câu đề xuất. Lệch là manual.
Xuất: patches/<batch>/copy.patch (unified diff), rollback.patch (diff ngược), before-after.csv, PATCH_REPORT.md.
Áp thật (git apply) là giai đoạn riêng, cần chủ sản phẩm xác nhận.
"""
from __future__ import annotations

import ast
import csv
import difflib
import io
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

from . import classify as CL
from . import doc_extract, js_extract, py_extract
from . import snapshot as S
from .textutil import norm, sha

BLOCK_RISK = ("same_text_matched_in_code", "nested_fragment", "en_bot_key_exact", "en_bot_key_line", "en_app_key", "translation_table_key")


def _py_char_offsets(src, r):
    lines = src.split("\n")
    starts = [0]
    for l in lines[:-1]:
        starts.append(starts[-1] + len(l) + 1)
    ls, le = r["line_start"], r["line_end"]
    a = starts[ls - 1] + len(lines[ls - 1].encode("utf-8")[:r["col_start"]].decode("utf-8", "replace"))
    b = starts[le - 1] + len(lines[le - 1].encode("utf-8")[:r["col_end"]].decode("utf-8", "replace"))
    return a, b


def _py_quote_body(text, q, triple, fstring):
    s = text.replace("\\", "\\\\")
    if not triple:
        s = s.replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t")
        s = s.replace(q, "\\" + q)
    else:
        s = s.replace(q * 3, (q * 2) + "\\" + q)
        if s.endswith(q):
            s = s[:-1] + "\\" + q
    return s


def _py_literal(seg, new_text, node_kind):
    """Literal Python mới cùng kiểu với literal cũ (cùng tiền tố, cùng dấu nháy). None nếu không làm an toàn được."""
    m = re.match(r"^([rRbBuUfF]{0,2})('''|\"\"\"|'|\")", seg)
    if not m:
        return None
    prefix, q = m.group(1), m.group(2)
    if "r" in prefix.lower() or "b" in prefix.lower():
        return None
    triple = len(q) == 3
    if node_kind == "const":
        if "f" in prefix.lower():
            return None
        return prefix + q + _py_quote_body(new_text, q[0], triple, False) + q
    # f-string: phần chữ thoát { } thành {{ }}, phần {biểu thức} giữ nguyên chữ biểu thức
    parts = re.split(r"(\{(?:[^{}]|\{[^{}]*\})*\})", new_text)
    out = []
    for i, p in enumerate(parts):
        if i % 2 == 1:
            inner = p[1:-1]
            if q[0] in inner and not triple:
                return None
            out.append("{" + inner + "}")
        else:
            out.append(_py_quote_body(p, q[0], triple, True).replace("{", "{{").replace("}", "}}"))
    return prefix + q + "".join(out) + q


def _js_literal(seg, new_text):
    q = seg[0]
    if q == "`":
        parts = re.split(r"(\$\{(?:[^{}]|\{[^{}]*\})*\})", new_text)
        out = []
        for i, p in enumerate(parts):
            out.append(p if i % 2 == 1 else p.replace("\\", "\\\\").replace("`", "\\`").replace("${", "\\${"))
        return "`" + "".join(out) + "`"
    s = new_text.replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "\\r").replace(q, "\\" + q)
    return q + s + q


def _check_after(path, lang, new_src, rec, new_text):
    """Quét lại tệp mới: phải parse được và có bản ghi cùng neo mang đúng câu mới."""
    if lang == "py":
        try:
            ast.parse(new_src)
        except SyntaxError as e:
            return "tệp mới không parse được: %s" % e
        occ, _ = py_extract.extract(path, new_src)
    elif lang == "json":
        try:
            json.loads(new_src)
        except Exception as e:  # noqa: BLE001
            return "JSON mới không hợp lệ: %s" % e
        occ, _ = js_extract.json_extract(path, new_src)
    elif lang == "html":
        occ, _ = doc_extract.html_extract(path, new_src)
    else:
        occ, e = js_extract.extract(path, new_src)
        if any(x["kind"] == "lex_error" for x in e):
            return "JS mới không phân tích được"
    want = unicodedata.normalize("NFC", new_text)
    hits = [o for o in occ if unicodedata.normalize("NFC", o["display_text"]) == want and abs(o["line_start"] - rec["line_start"]) <= 3 + new_text.count("\n")]
    if not hits:
        return "quét lại không thấy câu mới tại vị trí cũ (bộ vá không chắc thay đúng chỗ)"
    return None


CRLF, LF = chr(13) + chr(10), chr(10)


def run(root: Path, repo: Path, sid: str, accepted_file: Path, batch: str):
    recs, man, _ = S.load(root, sid)
    by_id = {r["copy_id"]: r for r in recs}
    cls = CL.load(root, sid)
    fh = json.loads((root / "snapshots" / sid / "file_hashes.json").read_text(encoding="utf-8"))
    rows = [json.loads(l) for l in Path(accepted_file).read_text(encoding="utf-8").splitlines() if l.strip()]
    plan = defaultdict(list)
    results = []
    for row in rows:
        cid, act = row["copy_id"], row["editorial_action"]
        r = by_id.get(cid)
        if act not in ("REWRITE", "REUSE_APPROVED") or r is None:
            continue
        new = unicodedata.normalize("NFC", row["proposed_text"])
        if norm(new) == norm(r["display_text"]):
            continue
        c = cls[cid]
        res = {"copy_id": cid, "file": r["file_path"], "line": r["line_start"], "before": r["display_text"], "after": new,
               "status": None, "why": [], "tests_to_update": (r.get("dependencies") or {}).get("tests", [])}
        if c["group"] not in ("A", "B"):
            res["status"], res["why"] = "blocked", ["nhóm %s cần xác minh trước" % c["group"]]
        elif any(x in BLOCK_RISK for x in r.get("technical_risk") or []):
            res["status"], res["why"] = "blocked", ["phụ thuộc: " + ", ".join(x for x in r["technical_risk"] if x in BLOCK_RISK)
                                                    + " (cần cập nhật bảng dịch/so khớp cùng lúc)"]
        elif not r["patchable"] or r["node_kind"] not in ("const", "fstring", "js_string", "js_template", "json_value", "html_text"):
            res["status"], res["why"] = "manual", ["literal %s không thay tự động an toàn được" % r["node_kind"]]
        else:
            plan[r["file_path"]].append((r, new, res))
        results.append(res)
    diffs, rdiffs = [], []
    for path in sorted(plan):
        p = repo / path
        raw = p.read_bytes() if p.exists() else b""
        src = raw.decode("utf-8", "replace")
        if sha(src, 64) != fh.get(path) and CRLF in src:
            # core.autocrlf=true trên Windows: tệp trong working tree là CRLF, snapshot đọc từ git (LF).
            src = src.replace(CRLF, LF)
        if sha(src, 64) != fh.get(path):
            for _, _, res in plan[path]:
                res["status"], res["why"] = "blocked", ["tệp đã đổi so với snapshot: xuất lại gói / nhập lại"]
            continue
        edits = []
        for r, new, res in plan[path]:
            if r["lang"] == "py":
                a, b = _py_char_offsets(src, r)
                lit = _py_literal(src[a:b], new, r["node_kind"])
            elif r["lang"] in ("js", "html_script"):
                a, b = r["offset_start"], r["offset_end"]
                lit = _js_literal(src[a:b], new)
            elif r["lang"] == "json":
                a, b = r["offset_start"], r["offset_end"]
                lit = json.dumps(new, ensure_ascii=False)
            elif r["lang"] == "html":
                a, b = r["offset_start"], r["offset_end"]
                lit = new.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            else:
                lit = None
            if lit is None or a is None:
                res["status"], res["why"] = "manual", ["không dựng được literal mới cùng kiểu"]
                continue
            edits.append((a, b, lit, r, new, res))
        edits.sort(key=lambda e: e[0], reverse=True)
        new_src = src
        ok_edits = []
        for a, b, lit, r, new, res in edits:
            trial = new_src[:a] + lit + new_src[b:]
            err = _check_after(path, r["lang"] if r["lang"] != "html_script" else "js", trial, r, new)
            if err:
                res["status"], res["why"] = "manual", [err]
                continue
            new_src = trial
            res["status"] = "ok"
            ok_edits.append(res)
        if ok_edits:
            diffs.append("".join(difflib.unified_diff(src.splitlines(True), new_src.splitlines(True), "a/" + path, "b/" + path)))
            rdiffs.append("".join(difflib.unified_diff(new_src.splitlines(True), src.splitlines(True), "a/" + path, "b/" + path)))
    out = root / "patches" / batch
    out.mkdir(parents=True, exist_ok=True)
    (out / "copy.patch").write_text("".join(diffs), encoding="utf-8", newline="\n")
    (out / "rollback.patch").write_text("".join(rdiffs), encoding="utf-8", newline="\n")
    with open(out / "before-after.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["copy_id", "status", "file", "line", "before", "after", "why", "tests_to_update"])
        for res in results:
            w.writerow([res["copy_id"], res["status"], res["file"], res["line"], res["before"], res["after"], "; ".join(res["why"]), " ".join(res["tests_to_update"])])
    n = {k: sum(1 for x in results if x["status"] == k) for k in ("ok", "manual", "blocked")}
    lines = ["# Bản vá DRY-RUN — đợt `%s`" % batch, "", "Không tệp mã nguồn nào bị sửa. Áp thật là giai đoạn riêng, cần chủ sản phẩm xác nhận.", "",
             "- Snapshot `%s` · commit `%s`" % (sid, man["source_commit"][:10]),
             "- Vá tự động được: **%d** · Làm tay: **%d** · Bị chặn: **%d**" % (n["ok"], n["manual"], n["blocked"]),
             "- Kiểm thử bản vá trên một nhánh: `git apply --check copy-audit/patches/%s/copy.patch`; lùi: `git apply copy-audit/patches/%s/rollback.patch`." % (batch, batch),
             "- Câu có test khẳng định nguyên văn: kỹ thuật cập nhật test cùng commit (cột tests_to_update).", ""]
    for k in ("blocked", "manual"):
        lines.append("## %s" % ("Bị chặn" if k == "blocked" else "Làm tay"))
        lines.append("")
        for x in results:
            if x["status"] == k:
                lines.append("- `%s` %s:%s — %s" % (x["copy_id"], x["file"], x["line"], "; ".join(x["why"])))
        lines.append("")
    (out / "PATCH_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return {"ok": n["ok"], "manual": n["manual"], "blocked": n["blocked"], "out": str(out)}
