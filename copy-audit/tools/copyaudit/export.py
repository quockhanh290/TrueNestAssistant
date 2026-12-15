"""Gói biên tập (editorial pack) cho ChatGPT, tổ chức theo LUỒNG NGHIỆP VỤ chứ không theo số câu cố định.

Đơn vị gom: workflow = thành phần + tệp (bot: mỗi tệp tính năng là một luồng) hoặc + route (mini app: mỗi màn một luồng).
Trong một luồng, câu xếp theo bước = hàm/màn bao quanh, theo thứ tự dòng (tin -> nút -> nhánh lỗi nằm cạnh nhau như trong code).
Luồng lớn tách theo ranh giới hàm; luồng nhỏ cùng thư mục gộp lại tới ngưỡng. Một câu dùng chung trong gói hiện MỘT lần
trong Markdown kèm mọi vị trí; JSONL vẫn một dòng cho mỗi copy_id (bản vá tác động lên từng vị trí).
"""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, OrderedDict, defaultdict
from pathlib import Path

from . import classify as CL
from . import snapshot as S
from .textutil import norm, placeholders

EDITABLE = ("A", "B", "C1", "C2", "C3", "C4")
REVIEW_ONLY = ("P", "AI")
COMPONENT_ORDER = ["daisy", "ember", "miniapp_broker", "miniapp_renter", "miniapp_admin", "ops", "app_backend", "bridge", "public", "legal", "ai"]
# luồng dùng thường xuyên lên trước (khớp chuỗi con trong workflow_id)
PRIORITY = ["consent", "onboarding", "start", "intake", "listing", "feat_listings", "clients", "match", "viewings", "schedule",
            "deals", "payment", "debt", "pay", "menu", "help", "settings", "secretary", "renter_text", "renter_create",
            "renter_offers", "renter_schedule", "pages-hub", "pages-listings", "pages-clients", "pages-matches", "pages-deals",
            "pages-schedule", "pages-settings", "pages-forms"]
VOICE = {
    "broker": "Daisy (bot) xưng «em», gọi môi giới bằng biến xưng hô (anh/chị, theo hồ sơ) — chuyên nghiệp, chủ động, không quá thân mật, không emoji thừa, không hứa điều hệ thống chưa làm. Màn hình app: câu ngắn, không chủ ngữ nếu không cần, không mang xưng hô hội thoại vào mọi nhãn.",
    "renter": "Ember (bot khách thuê) xưng «mình», gọi «bạn» — thân thiện, chuyên nghiệp, dễ hiểu, không gây áp lực, không tạo kỳ vọng sai.",
    "admin": "Vận hành/quản trị: trung tính, ngắn gọn, chính xác, ưu tiên thông tin cần cho vận hành.",
    "public": "Trang công khai: nội dung đã duyệt phải được bảo toàn; chỉ báo vấn đề, không tự viết lại headline/marketing/chính sách.",
    "unknown": "Chưa xác định người nhận: đọc ngữ cảnh code; nếu không chắc thì trả NEEDS_CONTEXT.",
    "ai_instruction": "Chỉ dẫn cho AI: chỉ góp ý phần quy tắc ngôn ngữ/xưng hô; không đổi phần điều khiển hành vi/logic.",
}
RISK_VI = {
    "en_bot_key_exact": "Câu này là KHOÁ của bảng dịch tiếng Anh của bot (core/bot_text_en_data.json). Đổi câu thì kỹ thuật phải đổi khoá cùng lúc; biên tập cứ đề xuất.",
    "en_bot_key_line": "Một dòng của câu là khoá bảng dịch tiếng Anh của bot.",
    "en_app_key": "Câu là KHOÁ bảng dịch tiếng Anh của mini app (webapp/broker_text.py → i18n-en.js).",
    "translation_table_key": "Câu trùng một khoá trong bảng dịch khác (highlight/market/kho).",
    "same_text_matched_in_code": "CÙNG câu này bị code so khớp ở chỗ khác (==, in, startswith, replace, khoá tra). Đổi chữ có thể đổi hành vi — cần xác minh kỹ thuật.",
    "nested_fragment": "Mảnh chữ lồng bên trong một câu khác (ví dụ nhánh if trong f-string): đọc cùng câu cha.",
    "dynamic_concat": "Câu ghép từ nhiều mảnh bằng dấu +.",
    "dynamic_percent": "Câu dùng định dạng %; giữ đúng các %s/%d.",
    "dynamic_format": "Câu dùng .format(); giữ đúng các {tên}.",
    "not_auto_patchable": "Không vá tự động được (nối nhiều chuỗi / HTML có thực thể): kỹ thuật sửa tay.",
}


def _risk_text(r):
    out = []
    for k in r.get("technical_risk") or []:
        base = k.split(":")[0]
        if base.startswith("asserted_by_tests"):
            out.append("Có %s tệp test khẳng định nguyên văn câu này (kỹ thuật sửa test khi áp)." % k.split(":")[1])
        elif base in RISK_VI:
            out.append(RISK_VI[base])
        elif base == "protected":
            out.append("Được bảo vệ: " + k.split(":", 1)[1])
    return out


def _prio(wf):
    for i, p in enumerate(PRIORITY):
        if p in wf:
            return i
    return len(PRIORITY)


def _module_doc(repo_tree, path, cache):
    if path in cache:
        return cache[path]
    cache[path] = None
    return None


def build_packs(recs, cls, max_records=220):
    items = [r for r in recs if cls[r["copy_id"]]["group"] in EDITABLE + REVIEW_ONLY]
    by_kind = defaultdict(lambda: defaultdict(list))   # (kind, component) -> workflow -> recs
    for r in items:
        g = cls[r["copy_id"]]["group"]
        kind = "review" if g in REVIEW_ONLY else "edit"
        comp = r["component"]
        if r.get("surface") == "mini_app_v2":
            comp = "miniapp_broker_v2"
        by_kind[(kind, comp)][r["workflow_id"]].append(r)
    order_c = COMPONENT_ORDER[:3] + ["miniapp_broker_v2"] + COMPONENT_ORDER[3:]
    packs = []
    for (kind, comp) in sorted(by_kind, key=lambda k: (k[0] != "edit", order_c.index(k[1]) if k[1] in order_c else 99, k[1])):
        wfs = by_kind[(kind, comp)]
        cur, cur_n, cur_dir = [], 0, None
        for wf in sorted(wfs, key=lambda w: (_prio(w), w)):
            rs = sorted(wfs[wf], key=lambda r: (r["file_path"], r["line_start"], r.get("col_start") or 0))
            d = str(Path(rs[0]["file_path"]).parent)
            if len(rs) > max_records:
                if cur:
                    packs.append((kind, comp, cur))
                    cur, cur_n = [], 0
                chunk, n = [], 0
                steps = []
                for step, grp in _by_step(rs):
                    # một bước (thường là bảng câu cấp tệp) lớn hơn ngưỡng: cắt theo thứ tự dòng
                    steps += [(step, grp[j:j + max_records]) for j in range(0, len(grp), max_records)]
                for step, grp in steps:
                    if n and n + len(grp) > max_records:
                        packs.append((kind, comp, [(wf, chunk)]))
                        chunk, n = [], 0
                    chunk += grp
                    n += len(grp)
                if chunk:
                    packs.append((kind, comp, [(wf, chunk)]))
                continue
            if cur and (cur_n + len(rs) > max_records or (d != cur_dir and cur_n >= max_records // 3)):
                packs.append((kind, comp, cur))
                cur, cur_n = [], 0
            cur.append((wf, rs))
            cur_n += len(rs)
            cur_dir = d
        if cur:
            packs.append((kind, comp, cur))
    return packs


def _by_step(rs):
    out = OrderedDict()
    for r in rs:
        out.setdefault(r["parent_symbol"], []).append(r)
    return list(out.items())


def _pack_id(i, kind, comp, wfs):
    first = re.sub(r"[^a-z0-9]+", "-", wfs[0][0].split(":", 1)[1].lower()).strip("-")[-40:]
    return "P%03d-%s-%s%s" % (i, comp.replace("_", "-"), first, "" if kind == "edit" else "-review")


def _ph_explain(r):
    ph = placeholders(r["display_text"])
    out = []
    for p in dict.fromkeys(ph):
        if re.fullmatch(r"\{(pn|Pn|p|pronoun|_cap\(pn\)|_cap\(p\)|get_pronoun\(.*\).*)\}|__ADDRESS__|<<pn>>|<<Pn>>", p) or "pronoun" in p or p.startswith("{_cap("):
            out.append("%s = biến xưng hô (anh/chị/bạn…)" % p)
        else:
            out.append(p)
    return out


def write(root: Path, sid: str, max_records=220):
    recs, man, _ = S.load(root, sid)
    cls = CL.load(root, sid)
    for r in recs:     # người nhận đã xác minh bằng đọc code (config/verified_facts.json) thay cho «unknown»
        a = (cls.get(r["copy_id"]) or {}).get("audience_resolved")
        if a and r["audience_effective"] == "unknown":
            r["audience_effective"] = r["audience"] = a
    facts = {f["id"]: f for f in json.loads((root / "config" / "verified_facts.json").read_text(encoding="utf-8"))["facts"]} \
        if (root / "config" / "verified_facts.json").exists() else {}
    packs = build_packs(recs, cls, max_records)
    out = root / "editorial-packs" / sid
    if out.exists():
        for p in sorted(out.glob("*")):
            if p.is_file():
                p.unlink()
    out.mkdir(parents=True, exist_ok=True)
    all_text = defaultdict(list)
    for r in recs:
        all_text[norm(r["display_text"])].append(r["copy_id"])
    index = []
    for i, (kind, comp, wfs) in enumerate(packs, 1):
        pid = _pack_id(i, kind, comp, wfs)
        rs = [r for _, x in wfs for r in x]
        aud = Counter(r["audience_effective"] for r in rs).most_common(1)[0][0]
        md, jl = _render(pid, kind, comp, aud, wfs, cls, facts, all_text, man)
        (out / (pid + ".md")).write_text(md, encoding="utf-8", newline="\n")
        (out / (pid + ".jsonl")).write_text(jl, encoding="utf-8", newline="\n")
        groups = Counter(cls[r["copy_id"]]["group"] for r in rs)
        manifest = {
            "pack_id": pid, "kind": kind, "snapshot_id": sid, "source_commit": man["source_commit"], "component": comp,
            "audience": aud, "workflows": [w for w, _ in wfs], "record_count": len(rs), "copy_ids": [r["copy_id"] for r in rs],
            "groups": dict(sorted(groups.items())),
            "files": {pid + ".md": hashlib.sha256(md.encode("utf-8")).hexdigest(), pid + ".jsonl": hashlib.sha256(jl.encode("utf-8")).hexdigest()},
            "dependencies": ["standards/voice-and-tone.md", "standards/terminology.md", "standards/standard-copy.md",
                             "standards/approved-content-bot.md", "schemas/EDITORIAL_RESPONSE_SCHEMA.json"],
            "related_approved_ids": sorted({x for r in rs for x in (cls[r["copy_id"]].get("approved_ids") or "").replace(";", ",").split(",") if x.strip()}),
            "response_file": "editorial-results/%s.response.jsonl" % pid,
        }
        (out / (pid + ".manifest.json")).write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
        index.append(manifest)
    (out / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    return out, index


def _render(pid, kind, comp, aud, wfs, cls, facts, all_text, man):
    L = []
    jl = []
    n = sum(len(x) for _, x in wfs)
    L.append("# Gói biên tập %s" % pid)
    L.append("")
    L.append("- Snapshot: `%s` · commit `%s`" % (man["snapshot_id"], man["source_commit"][:10]))
    L.append("- Thành phần: **%s** · người nhận chính: **%s** · %d vị trí câu chữ · %s" % (
        comp, aud, n, "GÓI CHỈ RÀ SOÁT (không viết lại; chỉ KEEP hoặc báo vấn đề)" if kind == "review" else "gói biên tập"))
    L.append("- Giọng: %s" % VOICE.get(aud, VOICE["unknown"]))
    L.append("- Trả kết quả: mỗi copy_id một dòng JSONL theo `schemas/EDITORIAL_RESPONSE_SCHEMA.json`; giữ nguyên `source_content_hash` và `source_context_hash` lấy từ tệp `.jsonl` của gói.")
    L.append("- Nhóm: A = có câu đã duyệt (dùng lại, REUSE_APPROVED); B = biên tập ngôn ngữ; C1 thiếu ngữ cảnh; C2 cần xác minh kỹ thuật; C3 cần quyết định sản phẩm; C4 xung đột câu duyệt. «Câu dự thảo cũ» CHƯA được duyệt.")
    L.append("")
    seen_text = {}
    for wf, rs in wfs:
        files = sorted({r["file_path"] for r in rs})
        L.append("## Luồng `%s`" % wf)
        L.append("")
        L.append("Tệp: " + ", ".join("`%s`" % f for f in files))
        routes = sorted({r["route_hint"] for r in rs if r.get("route_hint")})
        if routes:
            L.append("Màn (route): " + ", ".join("`%s`" % x for x in routes))
        L.append("")
        for step, grp in _by_step(rs):
            hint = next((r["doc_hint"] for r in grp if r.get("doc_hint")), None)
            L.append("### Bước `%s`" % step)
            if hint:
                L.append("> Mô tả trong code: %s" % hint)
            L.append("")
            for r in grp:
                c = cls[r["copy_id"]]
                key = (norm(r["display_text"]), r["copy_type"], r["audience_effective"])
                shared = [x for x in all_text[norm(r["display_text"])] if x != r["copy_id"]]
                head = "- **%s** · %s · nhóm **%s** · `%s:%d`" % (r["copy_id"], r["copy_type"], c["group"], r["file_path"], r["line_start"])
                if key in seen_text:
                    L.append(head + " — **cùng câu với %s ở trên** (trả kết quả riêng cho id này; nếu cùng nghĩa thì dùng cùng đề xuất)" % seen_text[key])
                    if r.get("trigger_condition"):
                        L.append("  - Điều kiện: `%s`" % r["trigger_condition"][:200])
                else:
                    seen_text[key] = r["copy_id"]
                    L.append(head)
                    meta = []
                    if r.get("sink"):
                        meta.append("gửi qua `%s`" % r["sink"])
                    if r.get("symbol_name"):
                        meta.append("biến/khoá `%s`" % r["symbol_name"])
                    if r.get("trigger_condition"):
                        meta.append("điều kiện `%s`" % r["trigger_condition"][:200])
                    if meta:
                        L.append("  - " + " · ".join(meta))
                    L.append("  - Câu hiện tại:")
                    L.append("")
                    L.append("    ```text")
                    for line in r["display_text"].split("\n"):
                        L.append("    " + line)
                    L.append("    ```")
                    ph = _ph_explain(r)
                    if ph:
                        L.append("  - Biến động (phải giữ nguyên): " + ", ".join("`%s`" % p for p in ph))
                    if c.get("approved_reference"):
                        L.append("  - **Câu ĐÃ DUYỆT** (%s, %s): «%s»" % (c["approval_status"], c.get("approved_ids") or "", c["approved_reference"].replace("\n", " ⏎ ")))
                    if c.get("draft_reference"):
                        L.append("  - Câu dự thảo cũ (CHƯA duyệt, chỉ tham khảo): «%s»" % c["draft_reference"].replace("\n", " ⏎ "))
                    for fid in c.get("verified_facts") or []:
                        if fid in facts:
                            L.append("  - **Sự thật đã xác minh từ code [%s]:** %s" % (fid, facts[fid]["fact"]))
                    for t in _risk_text(r):
                        L.append("  - Lưu ý kỹ thuật: " + t)
                    if c["group"] in ("C1", "C2", "C3", "C4"):
                        L.append("  - Vì sao nhóm %s: %s" % (c["group"], "; ".join(c["reasons"])))
                    if len(shared) > 0:
                        L.append("  - Câu này còn xuất hiện ở %d vị trí khác trong repo (%s%s)" % (len(shared), ", ".join(shared[:5]), "…" if len(shared) > 5 else ""))
                    if r.get("usage_references"):
                        L.append("  - Hằng này được dùng ở: " + ", ".join(r["usage_references"][:6]) + (" …" if len(r["usage_references"]) > 6 else ""))
                L.append("")
                jl.append(json.dumps({
                    "pack_id": pid, "copy_id": r["copy_id"], "source_content_hash": r["content_hash"], "source_context_hash": r["context_hash"],
                    "group": c["group"], "group_reasons": c["reasons"], "component": r["component"], "surface": r["surface"],
                    "audience": r["audience_effective"], "copy_type": r["copy_type"], "workflow_id": wf, "workflow_step": r["parent_symbol"],
                    "file_path": r["file_path"], "line_start": r["line_start"], "route_hint": r.get("route_hint"),
                    "original_text": r["display_text"], "placeholders": placeholders(r["display_text"]),
                    "placeholder_signature": r["placeholder_signature"], "format_signature": r["format_signature"],
                    "trigger_condition": r.get("trigger_condition"), "sink": r.get("sink"), "symbol_name": r.get("symbol_name"),
                    "doc_hint": r.get("doc_hint"), "code_context_before": r.get("context_before"), "code_context_after": r.get("context_after"),
                    "approval_status": c["approval_status"], "approved_reference": c.get("approved_reference"), "approved_ids": c.get("approved_ids"),
                    "draft_reference_not_approved": c.get("draft_reference"),
                    "verified_facts": [facts[f]["fact"] for f in c.get("verified_facts") or [] if f in facts],
                    "technical_notes": _risk_text(r), "shared_with": shared[:20], "legacy_ids": c.get("legacy_ids"),
                    "review_only": kind == "review",
                }, ensure_ascii=False, sort_keys=True))
    return "\n".join(L) + "\n", "\n".join(jl) + "\n"


def run(root: Path, sid: str, max_records=220):
    out, index = write(root, sid, max_records)
    return out, len(index)
