"""So hai snapshot (diff) và mang phê duyệt cũ sang snapshot mới (reconcile).

Thứ tự khớp (mỗi bước chỉ dùng bản ghi chưa khớp ở bước trước, có bằng chứng ghi trong evidence):
 1. cùng copy_id + cùng nội dung               -> UNCHANGED (hoặc MODIFIED_CONTEXT nếu ngữ cảnh khác)
 2. cùng neo (khoá bỏ số thứ tự) + cùng nội dung, duy nhất -> UNCHANGED/MODIFIED_CONTEXT (chỉ lệch thứ tự trong neo)
 3. cùng nội dung, khác vị trí, duy nhất hai phía -> MOVED; nhiều ứng viên -> thu hẹp theo cùng tệp, cùng phạm vi;
    còn nhiều -> AMBIGUOUS (không tự gán)
 4. câu cũ = ghép các câu mới cùng tệp+phạm vi -> SPLIT; ngược lại -> MERGED
 5. cùng copy_id, nội dung khác nhưng còn liên quan (giống chữ ≥ 50% hoặc cùng biến động) -> MODIFIED_PLACEHOLDER / MODIFIED_TEXT;
    chữ không liên quan -> để bước 6 (không coi là sửa câu, không mang phê duyệt)
 6. còn lại -> DELETED / ADDED
Không khớp bằng độ giống nghĩa. Không giữ phê duyệt chỉ vì chữ giống nhau (bước 4 đòi duy nhất + cùng đối tượng nhận).
"""
from __future__ import annotations

import difflib
import json
from collections import Counter, defaultdict
from pathlib import Path

from . import snapshot as S
from .textutil import norm, placeholder_signature


def _anchor(r):
    return r["identity_key"].rsplit("::", 1)[0]


def _loc(r):
    return "%s:%d" % (r["file_path"], r["line_start"])


def diff(base, head):
    B = {r["copy_id"]: r for r in base}
    H = {r["copy_id"]: r for r in head}
    used_b, used_h = set(), set()
    out = []

    def emit(change, b, h, reasons, evidence=None):
        if b is not None:
            used_b.add(b["copy_id"])
        if h is not None:
            used_h.add(h["copy_id"])
        out.append({
            "change": change, "base_copy_id": b and b["copy_id"], "head_copy_id": h and h["copy_id"],
            "base_loc": b and _loc(b), "head_loc": h and _loc(h),
            "base_text": b and b["display_text"], "head_text": h and h["display_text"],
            "component": (h or b)["component"], "audience": (h or b)["audience_effective"],
            "reasons": reasons, "evidence": evidence or {},
        })

    def same_ctx(b, h):
        return b["context_hash"] == h["context_hash"]

    # 1
    for cid in sorted(set(B) & set(H)):
        b, h = B[cid], H[cid]
        if b["content_hash"] == h["content_hash"]:
            if same_ctx(b, h):
                emit("UNCHANGED", b, h, ["same_id", "same_text", "same_context"], {"line_shift": h["line_start"] - b["line_start"]})
            else:
                emit("MODIFIED_CONTEXT", b, h, ["same_id", "same_text", "context_changed"], _ctx_delta(b, h))
    # 2
    rb = defaultdict(list)
    for r in base:
        if r["copy_id"] not in used_b:
            rb[(_anchor(r), r["content_hash"])].append(r)
    rh = defaultdict(list)
    for r in head:
        if r["copy_id"] not in used_h:
            rh[(_anchor(r), r["content_hash"])].append(r)
    for k in sorted(set(rb) & set(rh)):
        bs, hs = rb[k], rh[k]
        if len(bs) == 1 and len(hs) == 1:
            b, h = bs[0], hs[0]
            emit("UNCHANGED" if same_ctx(b, h) else "MODIFIED_CONTEXT", b, h, ["same_anchor", "same_text", "ordinal_shift"],
                 {"base_key": b["identity_key"], "head_key": h["identity_key"]})
    # 4
    bt, ht = defaultdict(list), defaultdict(list)
    for r in base:
        if r["copy_id"] not in used_b:
            bt[r["content_hash"]].append(r)
    for r in head:
        if r["copy_id"] not in used_h:
            ht[r["content_hash"]].append(r)
    for ch in sorted(set(bt) & set(ht)):
        bs, hs = bt[ch], ht[ch]
        pairs = []
        if len(bs) == 1 and len(hs) == 1:
            pairs = [(bs[0], hs[0], "unique_text")]
        else:
            for b in list(bs):
                c = [h for h in hs if h["file_path"] == b["file_path"] and h["parent_symbol"] == b["parent_symbol"]]
                if len(c) != 1:
                    c = [h for h in hs if h["file_path"] == b["file_path"]] if len(c) == 0 else c
                if len(c) == 1 and sum(1 for x in bs if x["file_path"] == b["file_path"]) == 1:
                    pairs.append((b, c[0], "unique_in_file"))
            # cùng tệp có đúng N bản cũ và N bản mới (hàm đổi tên, khối dời chỗ): ghép theo thứ tự dòng
            paired_b = {p[0]["copy_id"] for p in pairs}
            for f in sorted({x["file_path"] for x in bs}):
                fb = sorted((x for x in bs if x["file_path"] == f and x["copy_id"] not in paired_b), key=lambda r: r["line_start"])
                fh = sorted((x for x in hs if x["file_path"] == f and x["copy_id"] not in {p[1]["copy_id"] for p in pairs}), key=lambda r: r["line_start"])
                if len(fb) >= 2 and len(fb) == len(fh) and sum(1 for x in bs if x["file_path"] == f) == len(fb):
                    pairs += [(x, y, "same_file_count_line_order") for x, y in zip(fb, fh)]
            if not pairs:
                for b in bs:
                    if b["copy_id"] not in used_b:
                        emit("AMBIGUOUS", b, None, ["same_text_multiple_candidates"],
                             {"head_candidates": [h["copy_id"] for h in hs][:10], "base_candidates": [x["copy_id"] for x in bs][:10]})
                for h in hs:
                    if h["copy_id"] not in used_h:
                        emit("AMBIGUOUS", None, h, ["same_text_multiple_candidates"],
                             {"head_candidates": [x["copy_id"] for x in hs][:10], "base_candidates": [x["copy_id"] for x in bs][:10]})
                continue
        for b, h, how in pairs:
            if b["copy_id"] in used_b or h["copy_id"] in used_h:
                continue
            reasons = ["same_text", how]
            if b["audience_effective"] != h["audience_effective"] or b["component"] != h["component"]:
                reasons.append("audience_or_component_changed")
            if b["file_path"] != h["file_path"]:
                reasons.append("file_changed")
            emit("MOVED", b, h, reasons, {"base_key": b["identity_key"], "head_key": h["identity_key"], **_ctx_delta(b, h)})
    # 5 SPLIT / MERGED (cùng tệp + phạm vi; mỗi mảnh ≥ 12 ký tự và là đoạn con nguyên văn)
    hb = defaultdict(list)
    for r in head:
        if r["copy_id"] not in used_h:
            hb[(r["file_path"], r["parent_symbol"])].append(r)
    bb = defaultdict(list)
    for r in base:
        if r["copy_id"] not in used_b:
            bb[(r["file_path"], r["parent_symbol"])].append(r)
    for k in sorted(set(hb) & set(bb)):
        for b in bb[k]:
            if b["copy_id"] in used_b:
                continue
            nb = norm(b["display_text"])
            parts = [h for h in hb[k] if h["copy_id"] not in used_h and 12 <= len(norm(h["display_text"])) < len(nb) and norm(h["display_text"]) in nb]
            if len({norm(h["display_text"]) for h in parts}) >= 2 and sum(len(norm(h["display_text"])) for h in parts) >= 0.6 * len(nb):
                for h in parts:
                    emit("SPLIT", b, h, ["head_is_substring_of_base", "same_file_scope"], {"parts": [p["copy_id"] for p in parts]})
                used_b.add(b["copy_id"])
        for h in hb[k]:
            if h["copy_id"] in used_h:
                continue
            nh = norm(h["display_text"])
            parts = [b for b in bb[k] if b["copy_id"] not in used_b and 12 <= len(norm(b["display_text"])) < len(nh) and norm(b["display_text"]) in nh]
            if len({norm(b["display_text"]) for b in parts}) >= 2 and sum(len(norm(b["display_text"])) for b in parts) >= 0.6 * len(nh):
                for b in parts:
                    emit("MERGED", b, h, ["base_is_substring_of_head", "same_file_scope"], {"parts": [p["copy_id"] for p in parts]})
                used_h.add(h["copy_id"])
    # 3 (chạy SAU dời chỗ và tách/gộp: số thứ tự trong khoá có thể bị câu khác chiếm chỗ)
    for cid in sorted(set(B) & set(H)):
        if cid in used_b or cid in used_h:
            continue
        b, h = B[cid], H[cid]
        ratio = difflib.SequenceMatcher(None, norm(b["display_text"]), norm(h["display_text"])).ratio()
        if ratio < 0.5 and not (b["placeholder_signature"] and b["placeholder_signature"] == h["placeholder_signature"]):
            continue   # cùng chỗ nhưng chữ không liên quan: để bước 6 ghi DELETED + ADDED (không mang phê duyệt)
        if b["placeholder_signature"] != h["placeholder_signature"]:
            emit("MODIFIED_PLACEHOLDER", b, h, ["same_id", "placeholders_changed"],
                 {"base_placeholders": b["placeholder_signature"], "head_placeholders": h["placeholder_signature"], "text_ratio": round(ratio, 2)})
        else:
            emit("MODIFIED_TEXT", b, h, ["same_id", "text_changed"] + ([] if same_ctx(b, h) else ["context_changed"]), {"text_ratio": round(ratio, 2)})
    # 6
    for r in base:
        if r["copy_id"] not in used_b:
            emit("DELETED", r, None, ["no_match"])
    for r in head:
        if r["copy_id"] not in used_h:
            emit("ADDED", None, r, ["no_match"])
    return out


def _ctx_delta(b, h):
    keys = ("component", "audience_effective", "usage", "sink", "symbol_name", "parent_symbol", "trigger_condition", "route_hint")
    return {"context_delta": {k: [b.get(k), h.get(k)] for k in keys if b.get(k) != h.get(k)}}


# ---------------------------------------------------------------- phê duyệt
KEEP = "approval_kept"


def carry_approvals_through(changes, bindings, head_by_id):
    """bindings: legacy_id -> binding (copy_id ở snapshot gốc). Trả {head_copy_id: [state...]} và thống kê."""
    by_base = defaultdict(list)
    for b in bindings.values():
        if b.get("copy_id"):
            by_base[b["copy_id"]].append(b)
    state = defaultdict(list)
    stats = Counter()
    historic = []
    for c in changes:
        for lb in by_base.get(c["base_copy_id"], []):
            cat = lb["category"]
            ent = {"legacy_id": lb["legacy_id"], "legacy_category": cat, "approved_ids": lb.get("approved_ids"),
                   "reference_copy": lb.get("reference_copy"), "draft_after": lb.get("draft_after"),
                   "abc_group": lb.get("abc_group"), "abc_subgroup": lb.get("abc_subgroup"),
                   "legacy_workflow": lb.get("legacy_workflow"), "legacy_family": lb.get("legacy_family"),
                   "change": c["change"], "evidence": c["reasons"]}
            h = head_by_id.get(c["head_copy_id"]) if c["head_copy_id"] else None
            ch = c["change"]
            if ch == "DELETED":
                ent["carry"] = "historic_deleted"
                historic.append(ent)
                stats["%s:%s" % (cat, ent["carry"])] += 1
                continue
            if ch == "AMBIGUOUS":
                ent["carry"] = "ambiguous_identity"
                historic.append(ent)
                stats["%s:%s" % (cat, ent["carry"])] += 1
                continue
            cur = norm(h["display_text"]) if h else ""
            # reference_copy chỉ là câu DUYỆT ở nhóm approved_*; ở nhóm khác nó là câu ứng viên gần nghĩa, không phải duyệt
            approved_cat = cat in ("approved_direct", "approved_rule_mapped")
            ref = norm(lb.get("reference_copy") or "") if approved_cat else ""
            cand = norm(lb.get("reference_copy") or "") if not approved_cat else ""
            if ch == "UNCHANGED" or (ch == "MOVED" and "audience_or_component_changed" not in c["reasons"]):
                ent["carry"] = KEEP
            elif ch == "MOVED":
                ent["carry"] = "needs_context_recheck"
            elif ch == "MODIFIED_CONTEXT":
                ent["carry"] = "needs_context_recheck"
            elif ch in ("MODIFIED_TEXT", "MODIFIED_PLACEHOLDER", "SPLIT", "MERGED"):
                if ref and cur == ref:
                    ent["carry"] = "approved_text_now_in_code"
                elif lb.get("draft_after") and cur == norm(lb["draft_after"]):
                    ent["carry"] = "draft_text_now_in_code"
                elif ch == "MODIFIED_PLACEHOLDER":
                    ent["carry"] = "needs_technical_verification"
                elif ch in ("SPLIT", "MERGED"):
                    ent["carry"] = "needs_context_recheck"
                else:
                    ent["carry"] = "invalidated_text_changed"
            else:
                ent["carry"] = "unknown"
            if ent["carry"] == KEEP and ref and cur == ref:
                ent["carry"] = "approved_text_matches_code"
            if cand and cur == cand:
                ent["candidate_reference_matches_code"] = True
            if h is not None and ref and placeholder_signature(h["display_text"]) != placeholder_signature(lb["reference_copy"]) \
                    and ent["carry"] == KEEP:
                ent["placeholder_mismatch_with_reference"] = [placeholder_signature(h["display_text"]), placeholder_signature(lb["reference_copy"])]
            state[c["head_copy_id"]].append(ent)
            stats["%s:%s" % (cat, ent["carry"])] += 1
    return state, dict(sorted(stats.items())), historic


def run(root: Path, base_sid: str, head_sid: str, carry_approvals=True, carry=None, label="diff"):
    if carry is not None:
        carry_approvals = carry
    base, _, _ = S.load(root, base_sid)
    head, _, _ = S.load(root, head_sid)
    changes = diff(base, head)
    d = root / "diffs"
    d.mkdir(parents=True, exist_ok=True)
    out = d / ("%s__%s.jsonl" % (base_sid, head_sid))
    order = {"ADDED": 0, "MODIFIED_PLACEHOLDER": 1, "MODIFIED_TEXT": 2, "SPLIT": 3, "MERGED": 4, "MODIFIED_CONTEXT": 5,
             "MOVED": 6, "AMBIGUOUS": 7, "DELETED": 8, "UNCHANGED": 9}
    changes.sort(key=lambda c: (order[c["change"]], c["head_loc"] or "", c["base_loc"] or ""))
    out.write_text("".join(json.dumps(c, ensure_ascii=False, sort_keys=True) + "\n" for c in changes), encoding="utf-8", newline="\n")
    summary = {"base": base_sid, "head": head_sid, "changes": dict(sorted(Counter(c["change"] for c in changes).items()))}
    if carry_approvals:
        bfile = root / "legacy" / ("binding-%s.jsonl" % base_sid)
        if not bfile.exists() and base_sid.startswith("legacy-"):
            print("CHƯA mang phê duyệt: thiếu %s (không lưu trong git). Chạy `legacy-bind` rồi chạy lại reconcile." % bfile.name, flush=True)
        if bfile.exists():
            binds = {json.loads(l)["legacy_id"]: json.loads(l) for l in bfile.read_text(encoding="utf-8").splitlines() if l.strip()}
            st, stats, hist = carry_approvals_through(changes, binds, {r["copy_id"]: r for r in head})
            sd = root / "state"
            sd.mkdir(parents=True, exist_ok=True)
            (sd / ("approvals-%s.json" % head_sid)).write_text(json.dumps({"base": base_sid, "head": head_sid, "by_copy_id": st, "historic": hist},
                                                                         ensure_ascii=False, sort_keys=True, indent=0), encoding="utf-8", newline="\n")
            summary["approvals"] = stats
    (d / ("%s__%s.summary.json" % (base_sid, head_sid))).write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    return out, summary
