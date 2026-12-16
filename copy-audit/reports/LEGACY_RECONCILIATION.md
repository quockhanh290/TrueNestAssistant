# Đối chiếu baseline lịch sử

Baseline: đợt audit ngoài repo trên commit `399cda9d`. Hiện tại: snapshot `20261215-18cb10ce-r2` (commit `18cb10ce15`).

## 1. File lịch sử đã nhập

| File | Byte | SHA-256 | Kiểm |
|---|---|---|---|
| TrueNest-approved-content.md | 24691 | fb03e492bc6d7b9b… | (đợt cũ không ghi SHA) |
| TrueNest-bot-ABC-audit-mapping.csv | 4754595 | fff48c3242c1a3a6… | (đợt cũ không ghi SHA) |
| TrueNest-bot-ABC-baseline.md | 1653 | 1e60db81f39bd23f… | (đợt cũ không ghi SHA) |
| TrueNest-bot-ABC-before-after.csv | 2452619 | 17a2418e20a7c32f… | (đợt cũ không ghi SHA) |
| TrueNest-bot-ABC-classification.csv | 2486202 | c26fdbd7cccfd219… | khớp SHA đợt cũ ghi |
| TrueNest-bot-ABC-context-review.csv | 2024354 | 8110c1bb2a39e9bc… | (đợt cũ không ghi SHA) |
| TrueNest-bot-ABC-product-decisions.md | 2946 | b505b7ca74b5e2ab… | (đợt cũ không ghi SHA) |
| TrueNest-bot-ABC-remaining-queue.jsonl | 168881 | 1379d0740bea918d… | (đợt cũ không ghi SHA) |
| TrueNest-bot-ABC-technical-review.csv | 113417 | f2371d348dc70b74… | (đợt cũ không ghi SHA) |
| TrueNest-bot-ABC-verification.md | 2999 | af13075d24e18ba1… | (đợt cũ không ghi SHA) |
| TrueNest-bot-approved-content.md | 55073 | 32ff08dacb86a613… | khớp SHA đợt cũ ghi |
| TrueNest-bot-review-queue.jsonl | 3257374 | c78accad34336383… | khớp SHA đợt cũ ghi |
| TrueNest-bot-source-mapping.csv | 3195221 | 09fe1ef24061835e… | khớp SHA đợt cũ ghi |
| TrueNest-bot-standard-copy.md | 86707 | 6e69e61268de235e… | khớp SHA đợt cũ ghi |

Vấn đề khi nhập: không có

## 2. Tái tạo baseline

Commit `399cda9d` chứa chính công cụ quét đã sinh baseline (`ui/bot-texts-2026-12-14/build.py`). Pipeline chạy lại công cụ đó trên cây nguồn của commit đó (không checkout, đọc qua `git archive`), rồi nối từng mã S..... theo thứ tự + tệp:dòng + nguyên văn.

| Chỉ số | Số |
|---|---|
| bound | 5645 |
| cat_approved_direct | 372 |
| cat_approved_rule_mapped | 434 |
| cat_draft_abc | 157 |
| cat_needs_verification | 8 |
| cat_unaudited | 4674 |
| legacy_rows | 5645 |
| records_bound_by_multiple_legacy_ids | 0 |
| repro_exact | 5387 |
| repro_order_loc | 258 |
| reproduced_items | 5645 |

`repro_order_loc` = cùng thứ tự, cùng tệp:dòng, nhưng chữ trong CSV cũ đã qua định dạng Markdown (`**`, `\n`) nên không so nguyên văn được.

## 3. Thay đổi từ baseline tới hiện tại (toàn bộ inventory, không chỉ 5.645 mục cũ)

| Loại thay đổi | Vị trí |
|---|---|
| ADDED | 400 |
| AMBIGUOUS | 8 |
| DELETED | 41 |
| MODIFIED_CONTEXT | 2 |
| MODIFIED_PLACEHOLDER | 1 |
| MODIFIED_TEXT | 3 |
| MOVED | 63 |
| UNCHANGED | 18532 |

Chi tiết từng thay đổi kèm lý do và bằng chứng: `diffs/legacy-399cda9d-r2__20261215-18cb10ce-r2.jsonl` (bản sao: `reports/copy-diff.jsonl`).

## 4. Phê duyệt mang sang

| Loại phê duyệt cũ | Mục | Kết quả |
|---|---|---|
| approved_direct | 372 | approval_kept 294, approved_text_matches_code 78 |
| approved_rule_mapped | 434 | approval_kept 334, approved_text_matches_code 100 |
| draft_abc | 157 | approval_kept 157 |
| needs_verification | 8 | approval_kept 8 |
| unaudited | 4674 | approval_kept 4666, historic_deleted 6, needs_context_recheck 2 |

Nghĩa các kết quả:
- `approval_kept`: cùng câu, cùng ngữ cảnh (UNCHANGED, hoặc MOVED cùng người nhận). Trạng thái cũ giữ nguyên: câu duyệt vẫn là duyệt, dự thảo vẫn là dự thảo, chưa audit vẫn là chưa audit.
- `approved_text_matches_code`: câu trong code đã đúng bằng câu duyệt (nhóm DONE).
- `needs_context_recheck` / `needs_technical_verification`: ngữ cảnh hoặc biến động đổi. Không giữ phê duyệt tự động.
- `historic_deleted`: câu đã bị xoá khỏi code. Lưu lịch sử, ngoài phạm vi hiện tại.
- `ambiguous_identity`: không nối chắc chắn được. Không gán.

Ghi chú: «4674 unaudited» là các mục đợt cũ chưa duyệt. 157 `draft_abc` là đề xuất A/B/C **chưa duyệt** (gồm câu «dùng lại mẫu đã duyệt» mà đợt cũ chưa duyệt cho vị trí đó), vẫn là dự thảo.

