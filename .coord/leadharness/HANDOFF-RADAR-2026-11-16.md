# Bàn giao cho phiên điều phối Radar — bộ lọc "người đang tìm thuê" (16/11/2026)

Gửi từ phiên TrueNest (Da Nang Rental project review). Khanh duyệt giao việc này cho Radar.
Đây là số đo + 3 việc đề xuất; phiên Radar tự đọc code, tự kiểm lại số trước khi sửa. Không sửa thẳng trên VPS khi chưa có bản sao/nhánh và cách lùi.

## Đã đo gì
- Bộ nhãn tay của Khanh: `D:\RentInDanang\_scratch\pulse_eval\labeled_r1r2.json` — 195 bài nhóm FB, 94 "seeker" (đang tìm thuê) / 101 "not".
  Lấy mẫu theo tầng (stratum A–G) → đọc theo tầng; tỉ lệ cộng chung không đại diện ngoài đời.
- Bộ đo (chạy lại được, chỉ đọc, không gọi AI): `D:\TrueNest\TrueNestAssistant\.claude\worktrees\goofy-zhukovsky-6b674c\.coord\leadharness\`
  — `harness.py`, `report.md` (bảng đầy đủ + id bài sai), `results.jsonl` (từng bài), `spec.md`.
  Lệnh: `python -B .coord/leadharness/harness.py` (từ thư mục worktree đó).
- Mã Radar đo là bản chép từ VPS lúc 16/11: `sweep/classifier_ml.py` md5 2b592016a1ef9b0e0cb08954e73fe597,
  `sweep/legacy/demand_pulse_intent.py` md5 f059378068c5d0da3bb9f8a800048fe6 (giống hệt `D:\RentInDanang\rental-leads\demand_pulse_intent.py`).
  Gọi `classify_ml()`; tên tác giả không có trong nhãn nên truyền rỗng.
- Tự kiểm: SC1–SC4 PASS; tái tạo đúng số luật RID đã công bố trên 150 bài vòng 1 (PULSE_PLAN.md: 34/35, 0/25).

## Kết quả (trên 195 bài)
| | Báo là tìm thuê | Đúng | Bắt được /94 |
|---|---|---|---|
| Lớp A (luật RID chép) | 51 | 39 (76%) | 39 (41%) |
| Lớp B | 82 | 71 (87%) | 71 (76%) |
| Radar cuối (A hoặc B) | 92 | 75 (82%) | 75 (80%) |

Theo tầng (Radar cuối):
- B_llm_added_housing (70 bài, 52 seeker): bắt 33, sót 19, nhầm 4.
- C_rules_housing_llm_disagrees (12 bài, Khanh chấm 11 là "not"): Radar nói seeker cả 11 → nhầm 11/12 (gia sư tiếng Nga, mua màn hình, chó cần nhà, quảng cáo dịch vụ tìm nhà…).
- Vòng 2 (45 bài, 24 seeker): bắt 15, sót 9.
- Veto quảng cáo dịch vụ: chặn 0/195, kể cả bài "I'm launching a relocation service…" (id 2614801589021696). CHƯA XÁC MINH là hỏng hay do thiếu tên tác giả/ảnh trong bộ đo.

## 3 việc đề xuất (mỗi việc kèm cổng, đo bằng chính bộ đo trên)
1. **AI đọc cả bài bộ lọc bỏ sót.** Hiện AI (llm_analyzer) chỉ chạy sau khi is_demand=True → 19 seeker sót không bao giờ tới AI. RID cho AI đọc mọi QUESTION + LISTING/SHARING có tín hiệu "tìm/need" (pulse_ai.py SIGNAL_POSITIVE), lần đo cũ AI cứu 28/35 ở tầng B.
   Cổng: bắt được ≥ 90% mà độ đúng không giảm quá 5 điểm; trần chi phí/ngày như RID (140 bài/ngày).
2. **AI được gạt bài bộ lọc nhặt nhầm** (tầng C: 11/12 sai). Radar đã có seeker_type not_demand → kiểm nó có thật sự loại bài khỏi lead không, và đo trên tầng C.
   Cổng: tầng C nhầm ≤ 2/12, tầng A không mất quá 1 bài.
3. **Kiểm veto quảng cáo dịch vụ** — vì sao 0 bài bị chặn; nếu cần tên tác giả/ảnh thì ghi rõ, nếu hỏng thì sửa.
   Cổng: bài id 2614801589021696 bị chặn; tầng A không mất bài nào.

Đo phần AI trên 195 bài: prompt RID ước ~0,25 USD (Sonnet); prompt Radar chưa ước được (model không xác định trong mã). Chạy AI cần Khanh duyệt chi phí.

## Không đụng
TrueNest không phụ thuộc phần này. Không sửa code RentInDanang. Bộ nhãn là của Khanh, không sửa nhãn.
