"""Phân nhóm A/B/C cho từng bản ghi của snapshot hiện tại.

  DONE   câu trong code ĐÃ là câu được duyệt (giữ nguyên)
  A      có câu duyệt (trực tiếp hoặc theo quy tắc S01), câu duyệt khác câu trong code, biến động tương thích -> áp câu duyệt
  B      biên tập ngôn ngữ (ChatGPT tự quyết, không cần chủ sản phẩm duyệt từng câu); có thể kèm câu dự thảo A/B/C cũ
  C1     thiếu ngữ cảnh (không rõ người nhận, phê duyệt cần xem lại ngữ cảnh)
  C2     cần xác minh kỹ thuật (chuỗi bị code so khớp, mảnh lồng, câu duyệt khác biến động, cần kiểm tra cũ CHECK_REF)
  C3     cần quyết định sản phẩm (chỉ khi đã đọc code mà vẫn xung đột/chưa có chính sách: config/product_decisions.json)
  C4     xung đột giữa các câu đã duyệt (cùng câu trong code, hai câu duyệt khác nhau)
  P      được bảo vệ: điều khoản có hash phiên bản, nội dung landing đã duyệt — không biên tập tự động
  AI     chỉ dẫn cho AI (prompt): chỉ rà phần hướng dẫn ngôn ngữ, không sửa tự động
  X_*    ngoài phạm vi biên tập (kỹ thuật, tiếng Anh, chỉ ký hiệu, công cụ nội bộ)
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from . import landing_approved as LA

from . import snapshot as S
from .textutil import is_texty, norm, placeholder_signature

BLOCKING = ("same_text_matched_in_code", "nested_fragment")


def _facts(root):
    p = root / "config" / "verified_facts.json"
    return json.loads(p.read_text(encoding="utf-8"))["facts"] if p.exists() else []


def _pdecisions(root):
    p = root / "config" / "product_decisions.json"
    return json.loads(p.read_text(encoding="utf-8"))["decisions"] if p.exists() else []


def _fact_match(f, r):
    m = f.get("match") or {}
    if any(r.get(k) != v for k, v in m.items()):
        return False
    tc = f.get("match_text_contains")
    if tc and not any(t in r["display_text"] for t in tc):
        return False
    sel = [k for k in ("match_symbol_in", "match_files", "match_line_files") if f.get(k)]
    if sel and not (r.get("symbol_name") in (f.get("match_symbol_in") or [])
                    or r["file_path"] in (f.get("match_files") or [])
                    or r["line_start"] in (f.get("match_line_files") or {}).get(r["file_path"], [])):
        return False
    return bool(m or tc or sel)


_VI_PLAIN = {"ghi", "xem", "cho", "trong", "gui", "them", "sua", "xoa", "luu", "mo", "dong", "tim", "chon", "khach", "can", "nha", "cua", "va"}


def _vi_no_diacritics(r):
    """Nút/chữ hiển thị viết tiếng Việt không dấu («Ghi deal», «Xem trong web app»): vẫn là câu cho người dùng."""
    if r["usage"] not in ("display", "button", "toast"):
        return False
    words = re.findall(r"[A-Za-z]+", r["display_text"])
    return len(words) >= 2 and any(w.lower() in _VI_PLAIN for w in words)


def classify_records(recs, approvals, facts, decisions, landing=None):
    by_id = approvals.get("by_copy_id", {}) if approvals else {}
    # C4: cùng câu (chuẩn hoá) trong code nhưng các câu duyệt khác nhau
    refs_by_text = defaultdict(set)
    for r in recs:
        for a in by_id.get(r["copy_id"], []):
            if a["legacy_category"] in ("approved_direct", "approved_rule_mapped") and a.get("reference_copy"):
                refs_by_text[(norm(r["display_text"]), r["audience_effective"])].add(norm(a["reference_copy"]))
    out = []
    for r in recs:
        c = {"copy_id": r["copy_id"], "group": None, "reasons": [], "approval_status": "unaudited", "approved_reference": None,
             "approved_ids": None, "legacy_ids": [], "draft_reference": None, "verified_facts": [], "product_decisions": []}
        ents = by_id.get(r["copy_id"], [])
        c["legacy_ids"] = [e["legacy_id"] for e in ents]
        aud_fact = None
        for f in facts:
            if _fact_match(f, r):
                if f.get("audience"):
                    if aud_fact:      # chỉ lấy sự thật người nhận đầu tiên khớp (cụ thể trước, chung sau)
                        continue
                    aud_fact = f
                c["verified_facts"].append(f["id"])
        if aud_fact and r["audience_effective"] == "unknown":
            c["audience_resolved"] = aud_fact["audience"]
        for d in decisions:
            if any(_fact_match({"match": m.get("match"), "match_text_contains": m.get("match_text_contains")}, r) for m in d.get("applies_to", [])):
                c["product_decisions"].append(d["id"])
        ct, risk = r["copy_type"], r.get("technical_risk") or []
        has_legacy = any(e["legacy_category"] != "unaudited" for e in ents)
        # ngoài phạm vi (trừ khi đợt cũ đã duyệt/dự thảo câu này: khi đó không loại, mà đưa C2 để xác minh cách dùng)
        if has_legacy and (ct.startswith("technical_") or r["language"] != "vi"):
            c["group"], c["reasons"] = "C2", ["đợt cũ có duyệt/dự thảo nhưng chuỗi " + (ct if ct.startswith("technical_") else "không dấu/ký hiệu") + ": xác minh cách dùng trước khi áp"]
            appr0 = [e for e in ents if e["legacy_category"] in ("approved_direct", "approved_rule_mapped")]
            if appr0:
                c["approval_status"], c["approved_reference"], c["approved_ids"] = appr0[0]["legacy_category"], appr0[0].get("reference_copy"), appr0[0].get("approved_ids")
            elif any(e["legacy_category"] == "draft_abc" for e in ents):
                c["approval_status"] = "draft"
                c["draft_reference"] = next(e.get("draft_after") for e in ents if e["legacy_category"] == "draft_abc")
        elif ct.startswith("technical_"):
            c["group"], c["reasons"] = "X_technical", [ct]
        elif "__name__ == '__main__'" in str(r.get("trigger_condition") or ""):
            c["group"], c["reasons"] = "X_technical", ["mẫu chạy thử trong khối __main__, không hiển thị cho người dùng"]
        elif r["audience"] == "internal_tool":
            c["group"], c["reasons"] = "X_internal_tool", ["scripts/ công cụ vận hành"]
        elif r["language"] != "vi" and not is_texty(r["display_text"]):
            c["group"], c["reasons"] = "X_symbol_only", ["chỉ ký hiệu/emoji hoặc biến (vẫn tính trong báo cáo emoji)"]
        elif r["language"] != "vi" and not _vi_no_diacritics(r):
            c["group"], c["reasons"] = "X_en", ["không có chữ tiếng Việt"]
        elif ct == "unused_or_bare_literal":
            c["group"], c["reasons"] = "X_bare", ["chuỗi đứng một mình không gán/không gửi (thường là chú thích)"]
        elif r.get("protected") == "legal_versioned":
            c["group"], c["reasons"] = "P", ["điều khoản có hash phiên bản (docs/legal/current/VERSIONS.json): sửa là phát hành phiên bản mới"]
        elif r.get("protected") == "approved_marketing" and str(r.get("locale_key") or "").startswith("dk."):
            c["group"], c["reasons"] = "P", ["trang Điều khoản trên landing (strings.json dk.*): nội dung pháp lý, chỉ rà soát"]
        elif r.get("protected") == "approved_marketing" and r["file_path"] in LA.DEMO_FILES:
            c["group"], c["reasons"] = "P", ["lời thoại demo / màn hình app dựng lại trên landing: tài liệu duyệt ghi «Không sửa … lời thoại demo, ảnh chụp màn hình» (C02–C03 chưa duyệt)"]
        elif r.get("protected") == "approved_marketing" and landing is not None and LA.match(r, landing):
            ref = LA.match(r, landing)
            c["group"], c["reasons"] = "P", ["nội dung landing đã duyệt (%s): bảo toàn, chỉ báo vấn đề" % ref]
            c["approval_status"], c["approved_ids"] = "approved_current", ref
        elif ct == "ai_instruction":
            c["group"], c["reasons"] = "AI", ["chỉ dẫn cho AI: không sửa tự động"]
        if c["group"]:
            out.append(c)
            continue
        # phê duyệt cũ
        appr = [e for e in ents if e["legacy_category"] in ("approved_direct", "approved_rule_mapped")]
        drafts = [e for e in ents if e["legacy_category"] == "draft_abc"]
        checks = [e for e in ents if e["legacy_category"] == "needs_verification"]
        recheck = [e for e in ents if e["carry"] in ("needs_context_recheck",)]
        techv = [e for e in ents if e["carry"] in ("needs_technical_verification",)]
        if appr:
            a = appr[0]
            c["approval_status"] = a["legacy_category"]
            c["approved_reference"] = a.get("reference_copy")
            c["approved_ids"] = a.get("approved_ids")
            conflicts = refs_by_text.get((norm(r["display_text"]), r["audience_effective"]), set())
            if len(conflicts) > 1:
                c["group"], c["reasons"] = "C4", ["cùng câu trong code có %d câu duyệt khác nhau" % len(conflicts)]
            elif a["carry"] == "approved_text_matches_code":
                c["group"], c["reasons"] = "DONE", ["câu trong code = câu duyệt"]
                c["approval_status"] = "approved_current"
            elif a["carry"] == "approval_kept":
                if placeholder_signature(a.get("reference_copy") or "") == r["placeholder_signature"]:
                    c["group"], c["reasons"] = "A", ["có câu duyệt, biến động khớp"]
                else:
                    c["group"], c["reasons"] = "C2", ["câu duyệt khác biến động so với code: %s ≠ %s" % (
                        placeholder_signature(a.get("reference_copy") or "") or "∅", r["placeholder_signature"] or "∅")]
            elif a["carry"] == "needs_technical_verification":
                c["group"], c["reasons"] = "C2", ["phê duyệt cũ, biến động đã đổi"]
            else:
                c["group"], c["reasons"] = "C1", ["phê duyệt cũ cần xem lại ngữ cảnh: " + a["carry"]]
        elif checks:
            c["group"], c["reasons"] = "C2", ["CHECK_REF ở đợt cũ: cần kiểm tra trước khi dùng câu tham chiếu"]
            c["approval_status"] = "needs_verification"
        elif recheck and any(f["id"] in c["verified_facts"] and f.get("kind") == "context_verified" for f in facts):
            c["group"], c["reasons"] = "B", ["ngữ cảnh đổi so với baseline, đã xác minh bằng đọc code: câu vẫn đúng"]
        elif recheck:
            c["group"], c["reasons"] = "C1", ["vị trí/ngữ cảnh đổi so với baseline"]
        elif techv:
            c["group"], c["reasons"] = "C2", ["biến động đổi so với baseline"]
        if drafts:
            c["draft_reference"] = drafts[0].get("draft_after")
            if c["approval_status"] == "unaudited":
                c["approval_status"] = "draft"
        if c["group"] is None:
            if any(x in risk for x in BLOCKING):
                c["group"], c["reasons"] = "C2", [x for x in risk if x in BLOCKING]
            elif c.get("audience_resolved") == "technical":
                c["group"], c["reasons"] = "X_technical", ["người nhận đã xác minh bằng đọc code: chuỗi kỹ thuật (" + aud_fact["id"] + ")"]
            elif r["audience_effective"] == "unknown" and not c.get("audience_resolved"):
                c["group"], c["reasons"] = "C1", ["chưa xác định người nhận (" + r["component_basis"] + ")"]
            elif c["product_decisions"]:
                c["group"], c["reasons"] = "C3", c["product_decisions"]
            else:
                c["group"] = "B"
                c["reasons"] = ["biên tập ngôn ngữ"] + (["có câu dự thảo A/B/C cũ (CHƯA duyệt)"] if c["draft_reference"] else [])
        out.append(c)
    return out


def run(root: Path, sid: str):
    recs, _, _ = S.load(root, sid)
    ap = root / "state" / ("approvals-%s.json" % sid)
    approvals = json.loads(ap.read_text(encoding="utf-8")) if ap.exists() else None
    res = classify_records(recs, approvals, _facts(root), _pdecisions(root), LA.load(root))
    out = root / "state" / ("classification-%s.jsonl" % sid)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("".join(json.dumps(c, ensure_ascii=False, sort_keys=True) + "\n" for c in res), encoding="utf-8", newline="\n")
    stats = Counter("group:" + c["group"] for c in res)
    stats.update("approval:" + c["approval_status"] for c in res)
    stats["with_verified_facts"] = sum(1 for c in res if c["verified_facts"])
    return out, dict(sorted(stats.items()))


def load(root: Path, sid: str):
    p = root / "state" / ("classification-%s.jsonl" % sid)
    return {json.loads(l)["copy_id"]: json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()}
