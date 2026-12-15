"""Kiểm (validate) và nhập (import) kết quả biên tập của ChatGPT.

Kiểm tự động (máy) — KHÔNG thay kiểm ngữ nghĩa:
  lược đồ, copy_id có thật, băm nội dung/ngữ cảnh còn khớp (phát hiện kết quả lỗi thời), câu gốc khớp, trùng/xung đột,
  hành động hợp lệ với nhóm, không ghi đè câu đã duyệt, gói chỉ rà soát không được viết lại, biến động giữ nguyên
  (multiset), thẻ HTML/URL/lệnh bot/số giữ nguyên, ngoặc nhọn lạ trong f-string/.format, ${ lạ trong template JS,
  giới hạn Telegram (tin 4096, thông báo nổi 200), NFC, tên nút/màn trong «…» có thật trong code.
Mỗi dòng trả: accepted (kèm cảnh báo) hoặc rejected (kèm lỗi).
"""
from __future__ import annotations

import json
import re
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from . import classify as CL
from . import snapshot as S
from .textutil import format_features, norm, placeholders, sha, stable_json

ACTIONS = {"KEEP", "REWRITE", "REUSE_APPROVED", "NEEDS_CONTEXT", "NEEDS_TECHNICAL_VERIFICATION", "NEEDS_PRODUCT_DECISION"}
REQUIRED = ["copy_id", "source_content_hash", "source_context_hash", "original_text", "proposed_text", "editorial_action",
            "applied_standard", "reason", "technical_notes", "product_question", "confidence"]
QUOTED = re.compile(r"«([^«»]{1,40})»")


def _labels(recs):
    """Tập nhãn ngắn có thật trong code (nút, tiêu đề màn, nhãn) để kiểm tham chiếu «…»."""
    out = set()
    for r in recs:
        t = norm(r["display_text"])
        if len(t) <= 40:
            out.add(t.strip(" .:!?").lower())
            out.add(re.sub(r"^[^\w]+", "", t).strip(" .:!?").lower())
    return out


def validate_rows(rows, recs_by_id, cls, labels):
    accepted, rejected = [], []
    seen = defaultdict(list)
    for i, row in enumerate(rows):
        seen[row.get("copy_id")].append(i)
    conflicts = {cid for cid, idx in seen.items() if len({norm(str(rows[j].get("proposed_text") or "")) + "|" + str(rows[j].get("editorial_action")) for j in idx}) > 1}
    dup_done = set()
    for i, row in enumerate(rows):
        errs, warns = [], []
        miss = [k for k in REQUIRED if k not in row]
        if miss:
            errs.append("thiếu trường: " + ", ".join(miss))
        cid = row.get("copy_id")
        act = row.get("editorial_action")
        if act not in ACTIONS:
            errs.append("editorial_action không hợp lệ: %r" % act)
        conf = row.get("confidence")
        if conf is not None and not (isinstance(conf, (int, float)) and 0 <= conf <= 1) and conf not in ("low", "medium", "high"):
            errs.append("confidence phải là số 0–1 hoặc low/medium/high")
        r = recs_by_id.get(cid)
        if r is None:
            errs.append("copy_id không có trong snapshot hiện tại")
        if cid in conflicts:
            errs.append("XUNG ĐỘT: cùng copy_id có nhiều đề xuất khác nhau trong đợt nhập")
        elif len(seen.get(cid, [])) > 1:
            if cid in dup_done:
                warns.append("dòng trùng lặp, bỏ qua")
                rejected.append({"row": i, "copy_id": cid, "errors": ["duplicate"], "warnings": warns, "input": row})
                continue
            dup_done.add(cid)
            warns.append("copy_id lặp lại với cùng đề xuất; giữ một dòng")
        if r is not None and not [e for e in errs if not e.startswith("XUNG")]:
            c = cls[cid]
            if row.get("source_content_hash") != r["content_hash"]:
                errs.append("LỖI THỜI: câu trong code đã đổi kể từ lúc xuất gói (content_hash khác)")
            if row.get("source_context_hash") != r["context_hash"]:
                errs.append("LỖI THỜI: ngữ cảnh đã đổi kể từ lúc xuất gói (context_hash khác)")
            if norm(row.get("original_text") or "") != norm(r["display_text"]):
                errs.append("original_text không khớp câu trong code")
            prop = row.get("proposed_text")
            orig = r["display_text"]
            if act == "KEEP" and prop not in (None, "") and norm(prop) != norm(orig):
                errs.append("KEEP nhưng proposed_text khác câu gốc")
            if act in ("REWRITE", "REUSE_APPROVED"):
                if not prop or not str(prop).strip():
                    errs.append("%s cần proposed_text" % act)
                elif norm(prop) == norm(orig):
                    warns.append("%s nhưng câu đề xuất giống câu gốc: coi như KEEP" % act)
            if act == "REUSE_APPROVED":
                ref = c.get("approved_reference")
                if not ref:
                    errs.append("REUSE_APPROVED nhưng bản ghi không có câu đã duyệt")
                elif prop and norm(prop) != norm(ref):
                    errs.append("REUSE_APPROVED phải dùng NGUYÊN VĂN câu đã duyệt (khác: hãy dùng REWRITE và nêu lý do, hoặc NEEDS_PRODUCT_DECISION)")
            if act == "REWRITE" and prop:
                if c["group"] == "DONE":
                    errs.append("không ghi đè câu đã duyệt đang có trong code (DONE)")
                if c.get("approved_reference") and norm(prop) != norm(c["approved_reference"]):
                    errs.append("bản ghi có câu ĐÃ DUYỆT; REWRITE khác câu duyệt sẽ ghi đè nội dung đã duyệt — dùng REUSE_APPROVED hoặc NEEDS_PRODUCT_DECISION")
                if c["group"] in ("P", "AI"):
                    errs.append("gói chỉ rà soát (nhóm %s): không viết lại tự động" % c["group"])
            if act in ("REWRITE", "REUSE_APPROVED") and prop and norm(prop) != norm(orig):
                errs += _tech(r, prop, warns, labels)
                if c["group"] in ("C1", "C2", "C3", "C4"):
                    warns.append("nhóm %s: nhận đề xuất nhưng bộ vá sẽ chặn cho tới khi xác minh (%s)" % (c["group"], "; ".join(c["reasons"])))
            if act == "NEEDS_PRODUCT_DECISION" and not (row.get("product_question") or "").strip():
                errs.append("NEEDS_PRODUCT_DECISION cần product_question")
        rec = {"row": i, "copy_id": cid, "errors": errs, "warnings": warns, "input": row}
        (rejected if errs else accepted).append(rec)
    return accepted, rejected


def _tech(r, prop, warns, labels):
    errs = []
    orig = r["display_text"]
    if unicodedata.normalize("NFC", prop) != prop:
        warns.append("câu đề xuất chưa ở dạng NFC (dấu tiếng Việt tổ hợp); bộ vá sẽ chuẩn hoá NFC")
        prop = unicodedata.normalize("NFC", prop)
    po, pp = Counter(placeholders(orig)), Counter(placeholders(prop))
    if po != pp:
        lost, extra = po - pp, pp - po
        errs.append("biến động khác: mất %s · thêm %s" % (dict(lost) or "∅", dict(extra) or "∅"))
    fo, fp = format_features(orig), format_features(prop)
    for k, lab in (("tags", "thẻ HTML"), ("urls", "URL"), ("commands", "lệnh bot"), ("numbers", "số/tiền/đơn vị")):
        if fo[k] != fp[k]:
            errs.append("%s khác: %s → %s" % (lab, fo[k], fp[k]))
    if fo["entities"] != fp["entities"]:
        warns.append("ký tự thực thể HTML khác: %s → %s" % (fo["entities"], fp["entities"]))
    if fo["emoji"] != fp["emoji"]:
        warns.append("emoji khác: %s → %s" % ("".join(fo["emoji"]) or "∅", "".join(fp["emoji"]) or "∅"))
    if fo["newlines"] != fp["newlines"]:
        warns.append("số dòng khác: %d → %d (kiểm bố cục tin)" % (fo["newlines"], fp["newlines"]))
    if fo["markdown"] != fp["markdown"]:
        warns.append("ký hiệu markdown khác (* _ `): kiểm parse_mode")
    stray = re.sub(r"\$\{(?:[^{}]|\{[^{}]*\})*\}|\{\{|\}\}|\{(?:[^{}]|\{[^{}]*\})*\}", "", prop)
    if r["lang"] == "py" and r["node_kind"] in ("fstring", "format", "concat") and ("{" in stray or "}" in stray):
        errs.append("ngoặc nhọn lạ trong câu Python có biến (f-string/.format): sẽ thành lỗi hoặc đổi biến")
    if r["lang"] in ("js", "html_script") and r["node_kind"] == "js_template" and "${" in stray:
        errs.append("«${» lạ trong template JS")
    if r["copy_type"] == "toast_or_alert" and len(prop) > 200:
        errs.append("thông báo nổi Telegram tối đa 200 ký tự (đề xuất %d)" % len(prop))
    if r["copy_type"] == "message" and len(prop) > 4096:
        errs.append("tin Telegram tối đa 4096 ký tự")
    if r["copy_type"] == "button" and len(prop) > 40:
        warns.append("nhãn nút dài %d ký tự (dễ bị cắt trên điện thoại)" % len(prop))
    qo = set(QUOTED.findall(orig))
    for q in QUOTED.findall(prop):
        if q not in qo and q.strip(" .:!?").lower() not in labels:
            warns.append("«%s» không khớp nhãn nút/màn nào trong code — kiểm tên nút thật" % q)
    for q in qo - set(QUOTED.findall(prop)):
        warns.append("bỏ tham chiếu «%s» có trong câu gốc — kiểm lại hướng dẫn bấm nút" % q)
    return errs


def run(root: Path, sid: str, files, write=False, batch=None):
    recs, man, _ = S.load(root, sid)
    by_id = {r["copy_id"]: r for r in recs}
    cls = CL.load(root, sid)
    labels = _labels(recs)
    rows, parse_errs = [], []
    for f in files:
        for n, line in enumerate(Path(f).read_text(encoding="utf-8-sig").splitlines(), 1):
            if not line.strip():
                continue
            try:
                o = json.loads(line)
                o["_source"] = "%s:%d" % (Path(f).name, n)
                rows.append(o)
            except json.JSONDecodeError as e:
                parse_errs.append("%s:%d JSON lỗi: %s" % (Path(f).name, n, e))
    acc, rej = validate_rows(rows, by_id, cls, labels)
    rej += [{"row": None, "copy_id": None, "errors": [e], "warnings": [], "input": None} for e in parse_errs]
    res = {"accepted": len(acc), "rejected": len(rej), "warnings": sum(len(a["warnings"]) for a in acc),
           "sample_errors": ["%s: %s" % (x["copy_id"], "; ".join(x["errors"])) for x in rej[:50]], "out": None}
    if write:
        d = root / "editorial-results" / batch
        payload_acc = "".join(json.dumps(dict(a["input"], _warnings=a["warnings"], _snapshot=sid), ensure_ascii=False, sort_keys=True) + "\n" for a in acc)
        payload_rej = "".join(json.dumps(x, ensure_ascii=False, sort_keys=True) + "\n" for x in rej)
        digest = sha(payload_acc + payload_rej, 64)
        if d.exists():
            old = json.loads((d / "import-manifest.json").read_text(encoding="utf-8"))
            if old.get("digest") != digest:
                raise SystemExit("đợt nhập %s đã có với nội dung khác; đặt --batch mới (không ghi đè)" % batch)
        d.mkdir(parents=True, exist_ok=True)
        (d / "accepted.jsonl").write_text(payload_acc, encoding="utf-8", newline="\n")
        (d / "rejected.jsonl").write_text(payload_rej, encoding="utf-8", newline="\n")
        acts = Counter(a["input"]["editorial_action"] for a in acc)
        man_out = {"batch": batch, "snapshot_id": sid, "source_commit": man["source_commit"], "inputs": [str(f) for f in files],
                   "accepted": len(acc), "rejected": len(rej), "actions": dict(acts), "digest": digest}
        (d / "import-manifest.json").write_text(json.dumps(man_out, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
        lines = ["# Báo cáo nhập kết quả biên tập — đợt `%s`" % batch, "",
                 "- Snapshot `%s` · commit `%s`" % (sid, man["source_commit"][:10]),
                 "- Nhận: **%d** · Từ chối: **%d** · Cảnh báo: %d" % (len(acc), len(rej), res["warnings"]),
                 "- Hành động: " + ", ".join("%s %d" % kv for kv in sorted(acts.items())), "",
                 "Kiểm ở đây là kiểm MÁY (biến động, định dạng, hash, phê duyệt). Không thay kiểm ngữ nghĩa.", "",
                 "## Từ chối", ""]
        for x in rej:
            lines.append("- `%s`: %s" % (x["copy_id"], "; ".join(x["errors"])))
        lines += ["", "## Nhận kèm cảnh báo", ""]
        for a in acc:
            if a["warnings"]:
                lines.append("- `%s`: %s" % (a["copy_id"], "; ".join(a["warnings"])))
        (d / "IMPORT_REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        res["out"] = str(d)
    return res
