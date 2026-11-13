# Báo phiên khách thuê — phiên bảo mật sắp merge (cập nhật 11/11/2026)

Nhánh `secall` (worktree D:\TrueNest\TrueNestSECALL) = SEC2 + SEC3a + SEC3b chồng trên main 89f10cc (đã gồm RUIFIX7).
Rebase không xung đột. Đang chạy bộ test đầy đủ so với main; sạch thì merge ff vào main.

## Tệp của phiên khách thuê bị chạm
- `feat_renter.py` `_consume_text`:
  - SEC2: tin lạc đề / đòi dữ liệu người khác → câu cố định (offtopic_text.py), KHÔNG gọi AI, không đổi số liệu yêu cầu.
  - SEC2 v3: SĐT gõ trong tin bị bỏ trước khi đọc/AI/lưu; báo 1 câu/ngày (bảng `renter_phone_notice`).
  - SEC2: ngân sách ngoài 1–200 triệu → hỏi lại bằng nút; dãy 9 số trần không phải ngân sách.
  - SEC3a: gọi demand_ai bọc `ai_budget.acting_as(uid, "renter")`.
- `renter_rules.py`: **XOÁ `ai_allowed()`** (luật 5 lượt AI/ngày). Trần khách thuê giờ là 10/ngày trong `ai_budget.py`
  (cộng mọi mô-đun AI, báo 1 câu/ngày, Kevin + ADMIN miễn). Code mới đừng gọi lại `ai_allowed`.
  `db/renter.record_ai_call/count_ai_calls` còn nhưng không ai gọi.
- `db/renter.py`: thêm bảng `renter_phone_notice`.
- Tệp mới: `offtopic.py`, `offtopic_text.py` (câu vi xưng Mình/bạn, có trong pron_check RENTER_FILES),
  `ai_budget.py`, `ai_budget_text.py`.
- KHÔNG đụng: renter_text.py, webapp/share.py, route /s/, pages-me|offers|schedule|debrief|contacts|kept.js.

## Đã thấy RUIFIX7 làm (phiên bảo mật bỏ khỏi danh sách)
- UI.note escape trong ui2.js; "cọc 1 triệu" không còn là ngân sách.

## Còn để lại cho phiên khách thuê (ngoài phạm vi bảo mật)
- "12.000.000", "12,000,000", "12.000.000đ", "ngân sách 12.000.000đ" không ra ngân sách (chỉ "12.000.000 VND" được nhận) — chưa kiểm lại sau RUIFIX7.

Nếu đang sửa feat_renter.py / renter_rules.py / db/renter.py: báo Khanh để xếp thứ tự merge; sau khi secall merge thì rebase.

## SEC4 (11/11, Khanh duyệt popup 15) — sắp sửa tệp khách thuê
Nhánh sec4, worktree D:\TrueNest\TrueNestSEC4 (từ main d14baa5). Spec: tests/acceptance/sec4/spec.md.
- `demand_ai.py`: AI đọc nhu cầu trả thêm cờ lạc đề trong CÙNG lượt gọi (không thêm lượt AI).
- `feat_renter.py`: cờ bật → câu offtopic cố định (offtopic_text.py), không đổi số liệu yêu cầu; tin có câu "bỏ luật/đừng theo luật" kèm nhu cầu → từ chối cả tin.
- `offtopic.py`: thêm từ tiếng Nga/Trung cho "đòi dữ liệu người khác".
- Không đụng renter_text.py, share.py, /s/, pages-*.js của phiên khách.
Ai merge sau thì rebase. Nếu đang sửa demand_ai.py / feat_renter.py: báo Khanh.
