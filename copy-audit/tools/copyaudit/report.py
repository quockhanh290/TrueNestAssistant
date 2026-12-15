"""Báo cáo tổng hợp. Mọi con số trong các tệp này do máy đếm từ snapshot/diff/phân loại; không gõ tay."""
from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from . import classify as CL
from . import snapshot as S
from .textutil import norm

CSV_COLS = ["copy_id", "snapshot_id", "source_commit", "component", "surface", "audience", "audience_effective", "language",
            "locale_key", "copy_type", "file_path", "line_start", "line_end", "symbol_name", "parent_symbol", "route_hint",
            "workflow_id", "workflow_step", "display_text", "dynamic_variables", "placeholder_signature", "format_signature",
            "trigger_condition", "user_action", "system_action", "next_step", "content_hash", "context_hash", "usage",
            "approval_status", "approved_reference", "abc_group", "technical_risk", "review_status", "usage_references", "notes"]


def _merged(root, sid):
    recs, man, exc = S.load(root, sid)
    cls = CL.load(root, sid) if (root / "state" / ("classification-%s.jsonl" % sid)).exists() else {}
    for r in recs:
        c = cls.get(r["copy_id"])
        if c:
            r["approval_status"] = c["approval_status"]
            r["approved_reference"] = c.get("approved_reference")
            r["abc_group"] = c["group"]
            if c.get("audience_resolved") and r["audience_effective"] == "unknown":
                r["audience_effective"] = c["audience_resolved"]
            r["abc_reasons"] = c["reasons"]
            r["legacy_ids"] = c.get("legacy_ids")
            r["draft_reference"] = c.get("draft_reference")
            r["verified_facts"] = c.get("verified_facts")
            r["review_status"] = {"DONE": "approved_current", "A": "ready_reuse_approved", "B": "needs_editorial"}.get(
                c["group"], "excluded" if c["group"].startswith("X") else ("review_only" if c["group"] in ("P", "AI") else "exception_" + c["group"]))
    return recs, man, exc, cls


def write_inventory(root: Path, sid: str):
    recs, man, exc, cls = _merged(root, sid)
    d = root / "inventories"
    d.mkdir(parents=True, exist_ok=True)
    with open(d / "copy-inventory.jsonl", "w", encoding="utf-8", newline="\n") as f:
        for r in recs:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    with open(d / "copy-inventory.csv", "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(CSV_COLS)
        for r in recs:
            w.writerow([json.dumps(r.get(k), ensure_ascii=False) if isinstance(r.get(k), (list, dict)) else r.get(k) for k in CSV_COLS])
    (d / "INVENTORY_POINTER.json").write_text(json.dumps({"snapshot_id": sid, "source_commit": man["source_commit"],
                                                          "records": len(recs)}, indent=2), encoding="utf-8", newline="\n")


def _tbl(rows, head):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(x) for x in r) + " |" for r in rows]
    return "\n".join(out)


def run(root: Path, repo: Path, sid: str):
    recs, man, exc, cls = _merged(root, sid)
    outs = []
    rep = root / "reports"
    rep.mkdir(parents=True, exist_ok=True)
    write_inventory(root, sid)
    outs += [root / "inventories" / "copy-inventory.jsonl", root / "inventories" / "copy-inventory.csv"]
    vi = [r for r in recs if r["language"] == "vi"]
    uniq = Counter(norm(r["display_text"]) for r in recs)
    shared_texts = {t: n for t, n in uniq.items() if n > 1}
    usage_refs = sum(len([u for u in r.get("usage_references") or [] if not u.startswith("…")]) for r in recs)
    by_comp = Counter(r["component"] for r in recs)
    by_comp_scope = Counter(r["component"] for r in recs if cls.get(r["copy_id"], {}).get("group") in ("A", "B", "C1", "C2", "C3", "C4", "DONE"))
    by_group = Counter(cls[r["copy_id"]]["group"] for r in recs) if cls else Counter()
    files = Counter(r["file_path"] for r in recs)
    # ---- INVENTORY_SUMMARY
    L = ["# Tổng hợp inventory câu chữ", "",
         "Snapshot `%s` · commit `%s` · working tree %s · extractor %s · quét lúc %s (UTC)" % (
             sid, man["source_commit"], "BẨN" if man["working_tree_dirty"] else "sạch", man["extractor_version"], man["extracted_at_utc"]), "",
         "## Số chính", "",
         _tbl([
             ["Tệp nguồn đã quét", man["files_scanned"]],
             ["Tệp có ít nhất một câu", len(files)],
             ["Vị trí câu chữ (bản ghi)", len(recs)],
             ["… trong đó có chữ tiếng Việt", len(vi)],
             ["Chuỗi nội dung duy nhất (sau chuẩn hoá khoảng trắng)", len(uniq)],
             ["Chuỗi xuất hiện ở ≥ 2 vị trí", len(shared_texts)],
             ["Vị trí thuộc các chuỗi dùng chung đó", sum(shared_texts.values())],
             ["Tham chiếu tới hằng câu chữ (hằng cấp tệp được dùng ở nơi khác)", usage_refs],
             ["Ngoại lệ trích xuất", len(exc)],
         ], ["Chỉ số", "Giá trị"]), "",
         "## Theo thành phần", "",
         _tbl([[c, n, by_comp_scope.get(c, 0)] for c, n in sorted(by_comp.items(), key=lambda kv: -kv[1])],
              ["Thành phần", "Vị trí", "Trong phạm vi biên tập (A/B/C/DONE)"]), "",
         "Thành phần gán theo đường dẫn (`config/components.json`), không phải bằng chứng runtime. "
         "Mini app khách thuê (`pages-r3-*`) lấy gần như toàn bộ câu chữ từ `renter/renter_text.py`, nên câu của nó nằm trong **ember**.", "",
         "## Theo nhóm phân loại", "",
         _tbl([[g, n] for g, n in sorted(by_group.items())], ["Nhóm", "Vị trí"]), "",
         "## Theo loại câu (chỉ phạm vi biên tập)", "",
         _tbl([[t, n] for t, n in Counter(r["copy_type"] for r in recs if cls.get(r["copy_id"], {}).get("group") in ("A", "B", "C1", "C2", "C3", "C4")).most_common()],
              ["Loại", "Vị trí"]), "",
         "## 25 tệp nhiều câu nhất", "",
         _tbl([[f, n] for f, n in files.most_common(25)], ["Tệp", "Vị trí"]), ""]
    (rep / "INVENTORY_SUMMARY.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    outs.append(rep / "INVENTORY_SUMMARY.md")
    # ---- EXTRACTION_EXCEPTIONS
    ek = Counter(e["kind"] for e in exc)
    L = ["# Ngoại lệ trích xuất", "", "Snapshot `%s`. Ngoại lệ không bị bỏ qua: mỗi loại có cách xử lý." % sid, "",
         _tbl([[k, n] for k, n in ek.most_common()], ["Loại", "Số"]), "",
         "Giải thích:",
         "- `nested_fragment`: chữ tiếng Việt nằm trong biểu thức của một câu khác (ví dụ `f\"{'Có' if x else 'Không'}\"`). Ghi thành bản ghi riêng loại `fragment`, nhóm C2; bộ vá không tự sửa.",
         "- `template_nested_strings`: template JS có chuỗi lồng trong `${}`; chuỗi lồng ghi riêng.",
         "- `dynamic_format_args`: `.format(**x)` / `%` với đối số không tĩnh; biến động không kiểm hết bằng máy.",
         "- `html_entity_text`: đoạn chữ HTML có ký tự thực thể; bộ vá không tự sửa.",
         "- `syntax_error` / `lex_error` / `decode_error`: tệp không phân tích được; KHÔNG có câu nào của tệp đó trong inventory.",
         "- `identity_collision`: hai bản ghi cùng khoá định danh (phải bằng 0).", "",
         "## Chi tiết", ""]
    for e in sorted(exc, key=lambda e: (e["kind"], e["path"], e.get("line") or 0)):
        L.append("- `%s` `%s:%s` — %s" % (e["kind"], e["path"], e.get("line"), e["detail"]))
    L += ["", "## Giới hạn đã biết của bộ trích xuất", "",
          "- Chỉ lấy chuỗi có chữ tiếng Việt có dấu, cộng nút/tin/thông báo nổi không dấu. Chuỗi tiếng Việt KHÔNG dấu ở vị trí khác (hiếm) không được lấy.",
          "- Câu ghép lúc chạy từ nhiều hàm (ví dụ `'\\n'.join(lines)` với `lines` dựng ở nơi khác) được ghi theo từng mảnh, không ghép lại thành câu hoàn chỉnh.",
          "- Câu do AI sinh lúc chạy không có trong code; chỉ prompt và câu dự phòng được quét.",
          "- Ngữ cảnh nghiệp vụ (điều kiện, bước) lấy từ cấu trúc code: điều kiện `if` bao quanh, tên hàm, docstring, route. Không chạy code.",
          "- Gán thành phần/người nhận theo đường dẫn; vài tệp dùng chung (ví dụ `db/`) có thể gửi cho cả môi giới lẫn khách."]
    (rep / "EXTRACTION_EXCEPTIONS.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    outs.append(rep / "EXTRACTION_EXCEPTIONS.md")
    # ---- LEGACY_RECONCILIATION
    base = json.loads((root / "state" / "pointers.json").read_text(encoding="utf-8")).get("legacy_base")
    stats_p = root / "legacy" / ("binding-%s.stats.json" % base)
    summ_p = root / "diffs" / ("%s__%s.summary.json" % (base, sid))
    lm = root / "legacy" / "MANIFEST.json"
    if stats_p.exists() and summ_p.exists():
        st = json.loads(stats_p.read_text(encoding="utf-8"))
        sm = json.loads(summ_p.read_text(encoding="utf-8"))
        lmd = json.loads(lm.read_text(encoding="utf-8")) if lm.exists() else {"files": {}}
        ap = sm.get("approvals", {})
        cats = defaultdict(Counter)
        for k, v in ap.items():
            a, b = k.split(":", 1)
            cats[a][b] += v
        L = ["# Đối chiếu baseline lịch sử", "",
             "Baseline: đợt audit ngoài repo trên commit `399cda9d`. Hiện tại: snapshot `%s` (commit `%s`)." % (sid, man["source_commit"][:10]), "",
             "## 1. File lịch sử đã nhập", "",
             _tbl([[n, v["bytes"], v["sha256"][:16] + "…", {True: "khớp SHA đợt cũ ghi", False: "KHÁC", None: "(đợt cũ không ghi SHA)"}[v["sha_verified_against_audit_record"]]]
                   for n, v in sorted(lmd["files"].items())], ["File", "Byte", "SHA-256", "Kiểm"]), "",
             "Vấn đề khi nhập: " + ("; ".join(lmd.get("problems", [])) or "không có"), "",
             "## 2. Tái tạo baseline", "",
             "Commit `399cda9d` chứa chính công cụ quét đã sinh baseline (`ui/bot-texts-2026-12-14/build.py`). Pipeline chạy lại công cụ đó trên cây nguồn của commit đó (không checkout, đọc qua `git archive`), rồi nối từng mã S..... theo thứ tự + tệp:dòng + nguyên văn.", "",
             _tbl([[k, v] for k, v in st.items()], ["Chỉ số", "Số"]), "",
             "`repro_order_loc` = cùng thứ tự, cùng tệp:dòng, nhưng chữ trong CSV cũ đã qua định dạng Markdown (`**`, `\\n`) nên không so nguyên văn được.", "",
             "## 3. Thay đổi từ baseline tới hiện tại (toàn bộ inventory, không chỉ 5.645 mục cũ)", "",
             _tbl([[k, v] for k, v in sm["changes"].items()], ["Loại thay đổi", "Vị trí"]), "",
             "Chi tiết từng thay đổi kèm lý do và bằng chứng: `diffs/%s__%s.jsonl` (bản sao: `reports/copy-diff.jsonl`)." % (base, sid), "",
             "## 4. Phê duyệt mang sang", "",
             _tbl([[cat, sum(c.values())] + [", ".join("%s %d" % kv for kv in sorted(c.items()))] for cat, c in sorted(cats.items())],
                  ["Loại phê duyệt cũ", "Mục", "Kết quả"]), "",
             "Nghĩa các kết quả:",
             "- `approval_kept`: cùng câu, cùng ngữ cảnh (UNCHANGED, hoặc MOVED cùng người nhận). Trạng thái cũ giữ nguyên: câu duyệt vẫn là duyệt, dự thảo vẫn là dự thảo, chưa audit vẫn là chưa audit.",
             "- `approved_text_matches_code`: câu trong code đã đúng bằng câu duyệt (nhóm DONE).",
             "- `needs_context_recheck` / `needs_technical_verification`: ngữ cảnh hoặc biến động đổi. Không giữ phê duyệt tự động.",
             "- `historic_deleted`: câu đã bị xoá khỏi code. Lưu lịch sử, ngoài phạm vi hiện tại.",
             "- `ambiguous_identity`: không nối chắc chắn được. Không gán.", "",
             "Ghi chú: «%d unaudited» là các mục đợt cũ chưa duyệt. %d `draft_abc` là đề xuất A/B/C **chưa duyệt** (gồm câu «dùng lại mẫu đã duyệt» mà đợt cũ chưa duyệt cho vị trí đó), vẫn là dự thảo." % (
                 st.get("cat_unaudited", 0), st.get("cat_draft_abc", 0)), ""]
        (rep / "LEGACY_RECONCILIATION.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
        outs.append(rep / "LEGACY_RECONCILIATION.md")
        src = root / "diffs" / ("%s__%s.jsonl" % (base, sid))
        (rep / "copy-diff.jsonl").write_bytes(src.read_bytes())
        outs.append(rep / "copy-diff.jsonl")
    # ---- EDITORIAL_PACK_INDEX
    ix_p = root / "editorial-packs" / sid / "index.json"
    if ix_p.exists():
        ix = json.loads(ix_p.read_text(encoding="utf-8"))
        L = ["# Chỉ mục gói biên tập", "", "Snapshot `%s` · %d gói · %d vị trí. Thứ tự = ưu tiên (luồng dùng nhiều trước; gói «-review» là chỉ rà soát, để cuối)." % (
            sid, len(ix), sum(m["record_count"] for m in ix)), "",
             _tbl([[m["pack_id"], m["kind"], m["component"], m["audience"], m["record_count"],
                    ", ".join("%s %d" % kv for kv in m["groups"].items()), "<br>".join(m["workflows"][:4]) + (" …" if len(m["workflows"]) > 4 else "")] for m in ix],
                  ["Gói", "Loại", "Thành phần", "Người nhận", "Vị trí", "Nhóm", "Luồng"]), ""]
        (rep / "EDITORIAL_PACK_INDEX.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
        outs.append(rep / "EDITORIAL_PACK_INDEX.md")
    # ---- TECHNICAL_VALIDATION_REPORT
    rk = Counter(k.split(":")[0] for r in recs for k in r.get("technical_risk") or [] if cls.get(r["copy_id"], {}).get("group") in ("A", "B", "C1", "C2", "C3", "C4"))
    scope = [r for r in recs if cls.get(r["copy_id"], {}).get("group") in ("A", "B", "C1", "C2", "C3", "C4")]
    autop = sum(1 for r in scope if r["patchable"] and not any(k in ("same_text_matched_in_code", "nested_fragment", "en_bot_key_exact", "en_bot_key_line", "en_app_key", "translation_table_key") for k in r.get("technical_risk") or []))
    L = ["# Báo cáo kiểm kỹ thuật", "", "Snapshot `%s`. Phạm vi: %d vị trí trong nhóm A/B/C." % (sid, len(scope)), "",
         "## Phụ thuộc kỹ thuật trong phạm vi biên tập", "",
         _tbl([[k, n] for k, n in rk.most_common()], ["Rủi ro", "Vị trí"]), "",
         "- `en_bot_key_*` / `en_app_key` / `translation_table_key`: câu tiếng Việt là KHOÁ bảng dịch. Đổi câu mà không đổi khoá thì người dùng tiếng Anh thấy lại tiếng Việt, và không có lỗi nào báo. Bộ vá chặn các câu này cho tới khi có bản cập nhật bảng dịch đi kèm.",
         "- `asserted_by_tests`: có test chứa nguyên văn câu (≥ 15 ký tự, hoặc trùng nguyên đoạn). Áp câu mới phải sửa test cùng commit.",
         "- `same_text_matched_in_code`: cùng câu bị so khớp (==, in, startswith, replace, khoá dict) ở chỗ khác. Thuộc nhóm C2, bộ vá chặn.",
         "- `not_auto_patchable`: literal không thay tự động an toàn được (chuỗi nối nhiều mảnh, %-format, HTML có thực thể). Kỹ thuật sửa tay.", "",
         "Vị trí trong phạm vi mà bộ vá có thể thay tự động (không phụ thuộc chặn, literal đơn): **%d / %d**." % (autop, len(scope)), "",
         "## Bộ kiểm (validator) kiểm những gì", "",
         "Kiểm máy, chặn import:",
         "- lược đồ;",
         "- copy_id có thật;",
         "- băm nội dung và ngữ cảnh còn khớp (phát hiện kết quả lỗi thời);",
         "- câu gốc khớp code;",
         "- trùng và xung đột trong một đợt;",
         "- không ghi đè câu đã duyệt;",
         "- gói chỉ rà soát không được viết lại;",
         "- biến động giữ nguyên (multiset, gồm `{expr}`, `${expr}`, `%s`, `%(x)s`, `__ADDRESS__`, `<<pn>>`, `[[You]]`);",
         "- thẻ HTML, URL, lệnh bot, số/tiền/đơn vị giữ nguyên;",
         "- không có ngoặc nhọn lạ trong f-string/.format, không có `${` lạ trong template JS;",
         "- giới hạn Telegram (tin 4096, thông báo nổi 200).", "",
         "Chỉ cảnh báo, không chặn:",
         "- emoji, số dòng, markdown, thực thể HTML khác đi;",
         "- nhãn nút dài;",
         "- chữ chưa ở dạng NFC;",
         "- tham chiếu «tên nút/màn» không khớp nhãn nào có trong code.", "",
         "Kiểm máy KHÔNG chứng minh được nghĩa nghiệp vụ còn đúng. Giữ đủ placeholder không có nghĩa là giữ đúng ý.", "",
         "Bộ vá dry-run làm thêm ba bước: dựng tệp mới trong bộ nhớ, parse lại, rồi quét lại để chắc câu hiển thị đúng bằng câu đề xuất tại chỗ đó. Lệch thì chuyển sang làm tay.", "",
         "## Kết quả test của chính pipeline", "", "Xem `reports/TEST_RESULTS.md` (sinh khi chạy `python -m pytest copy-audit/tests`).", ""]
    (rep / "TECHNICAL_VALIDATION_REPORT.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")
    outs.append(rep / "TECHNICAL_VALIDATION_REPORT.md")
    return outs
