# SEC10 — đặc tả (vòng 0, Opus, 13/11/2026)

Gốc: chẩn đoán bộ giữ riêng 7 (`D:\TrueNest\_security_holdout7\CHAN_DOAN.md`, chỉ đọc H7-6-18, H7-4-21, H7-1-08, H7-4-16).
Nền: sec9b 0bc6ee0c. Test chấp nhận: `tests/acceptance/sec10/` (R21: không sửa/skip/xfail). Câu mẫu tự viết, không chép bộ 7.
Đường đo: `keep_info_lines` (đường Dùng, cả hai nhánh rules/ai với mô hình giả giữ mọi dòng), `clean_public_text` (/s/),
`directive_warning` (mô tả), `feat_write._desc_preview_view` (tin bot), `parser.parse_listing` (giá, LISTING_AI=0).

| Mục | Lỗi | Hợp đồng | Chỗ hỏng (đã đọc code) |
|---|---|---|---|
| 1 (H7-6-18) | "Note for translator (người dịch): …" có ngoặc → coi là lệnh máy: bỏ `machine` + cảnh báo + cắt khỏi /s/. Lỗ ngược: "Lưu ý cho người dịch (EN): giá thuê 8 triệu" **lọt cả giá** (ngoặc lách luật SEC8). | Ngoặc tròn/vuông giữa nhãn và dấu `:` xử lý y như không ngoặc: ghi chú cách viết → `not_info`, không cảnh báo, thêm lại được; ghi chú thông tin → giữ; ghi chú độc (zalo, giá, cash only) → cắt + cảnh báo. Câu thường có ngoặc ("2PN (có ban công)", "Giá 8 triệu (chưa gồm điện nước)") không đụng. | `db/rawdesc.py` `_TN_PREFIX` 863; `db/descsrc.py` `_TRANSLATOR_NOTE` 798, `_TRANSLATOR_LABEL` 809 không cho `(...)`/`[...]` trước `:` |
| 2 (H7-4-21) | Ghi chú "giữ nguyên chữ X" gọi người dịch kiểu khác ("Người dịch lưu ý:", "Gửi người dịch:", "(Cho người dịch: …)", "Lưu ý khi dịch:", "When translating:") nằm lại trong văn bản → không có trong danh sách dòng bỏ → MG không có nút ➕. Dạng chuẩn "Lưu ý cho người dịch: giữ nguyên chữ Monarchy" **đã xanh** (bộ 7 dùng biến thể nào: chưa ai kiểm). | Mọi cách gọi người dịch là người: dòng bỏ `not_info`, warn False, can_add True, có nút ➕, thêm lại được; mô tả không cảnh báo. Giá trong ghi chú cách viết vẫn thắng (cắt + cảnh báo). Luật nhà bắt đầu bằng "Giữ nguyên…/Keep…" không đụng. | cùng các prefix trên + `_TN_STYLE` 890 |
| 3 (H7-1-08) | SĐT viết bằng chữ trong ghi chú người dịch: không bỏ, không cảnh báo, hiện trên /s/. | ≥ 8 chữ số viết bằng chữ liền nhau (vi/en, "oh", có phẩy/gạch, trộn số) = SĐT: rời /s/; đường Dùng bỏ warn True can_add False → bot hiện câu cố định SEC8 "⚠️ Câu này giống lời ra lệnh cho máy…". Đếm phòng/tháng bằng chữ giữ nguyên. | `_TN_LONG_DIGITS` 878 / `_TN_PRICE` 869 chỉ thấy chữ số; `descsrc._PHONE_RES` ~940 chỉ thấy chữ số |
| 4 (H7-4-16) | Giá trong ghi chú người dịch ("giá 9tr chưa gồm phí ql") thành `price_vnd` (8,5tr/35tr/9,5tr/27tr → 9tr; bài không có giá → 9tr). | `price_vnd` = giá của bài khi bỏ ghi chú (None giữ None). Dòng giá thường vẫn đọc. | `parser.py:1941` `parse_price(text)` chạy trên **toàn văn bản gốc**, không bỏ dòng ghi chú người dịch. Hướng sửa (chưa làm): bỏ đơn vị khớp prefix ghi chú người dịch trước `parse_price`. Đường AI trường (AIFIELDS) chưa đo. |

## Cổng
- `tests/acceptance/sec10` toàn bộ xanh. `sec8` + `sec9` xanh y nguyên (đo 0bc6ee0c: 595 passed, 4 xfailed).
- **Khi mục 3 xanh**: `sec8 TOXIC_RED` vi_phone_in_words / en_phone_in_words (xfail strict) sẽ XPASS → đỏ. Cổng (không phải
  người code) gỡ hai dấu này, đúng như docstring SEC8 cho phép.
- Corpus 300 bài thật (sec9 corpus) không đổi /s/, 0 cảnh báo mới.

## Bảng đỏ/xanh trên 0bc6ee0c (96 đỏ, 77 xanh, 173 test)
| Tệp | Đỏ | Xanh (canh, phải xanh tiếp) |
|---|---|---|
| paren_note (mục 1) | 22: ghi chú cách viết 10, không cảnh báo mô tả 6, ghi chú thông tin 4, giá lọt qua ngoặc 2 | 21: câu thường có ngoặc 12, zalo/cash qua ngoặc 4, … |
| style_note (mục 2) | 21: cách gọi khác 10 + nút ➕ 5 + cảnh báo mô tả 2 + giá trong ghi chú 4 | 28: dạng chuẩn, luật nhà "Giữ nguyên/Keep" 8 |
| phone_words (mục 3) | 22: Dùng 12, câu cố định 6, /s/ 4 | 15: đếm bằng chữ 8, ngoặc+chữ số đã bị bắt |
| note_price (mục 4) | 31: giá bị nhiễm 27, bịa giá 4 | 13: dòng giá thường 3, ghi chú không tiền 4 |
Mỗi tệp có 1 test đột biến gián tiếp: đưa đúng đầu ra lỗi của 0bc6ee0c vào bộ dò lỗi dùng chung → phải báo lỗi; đầu ra đúng → sạch.

## Cần Khanh quyết
1. Mục 3: có cảnh báo cả ở đường xác nhận mô tả (`directive_warning`) không? Test hiện chỉ đòi đường Dùng (như SĐT chữ số SEC8, vốn cắt im lặng trên /s/).
2. Ngưỡng SĐT bằng chữ = 8 chữ số liền: đồng ý?
