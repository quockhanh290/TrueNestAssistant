# UX luồng bot môi giới (24/11/2026)

Nguồn: bản rà `.coord/btnlock/flow-review.md` (commit e22394c0). Phiên này làm mục 1, 3-8, 12-14, 16-22;
BTNLOCK giữ mục 2, 9, 10, 11, 15 và phần khoá nút. Bot môi giới chỉ tiếng Việt, xưng hô theo `get_pronoun`.
Test chấp nhận: `tests/acceptance/uxflow/` (luật R21: Codex không sửa, không đổi tên, không skip).

## Lượt A: điểm nặng (mục 1, 3, 6, 7; mục 5 chờ BTNLOCK P9 gộp main vì cùng hàm `send2client:chose`)

### A1. Đổi khu vực trên thẻ tóm tắt không còn là ngõ cụt (mục 1)
Hiện trạng (intake/feat_intake.py `change_area_cb`, nhánh `awaiting_area` trong xử lý chữ): tin thẻ bị sửa thành câu
hỏi 0 nút; gõ gì không phải tên quận cũng lặp "Em chưa nhận ra…", kể cả "đúng rồi"; chỉ `/huy` thoát.
Luật mới:
- Câu hỏi giữ chữ cũ ("{Pn} muốn đổi sang quận/khu vực nào ạ? (VD: …)") và có nút: mỗi quận trong
  `cities.button_districts(<thành phố của căn>)` (Đà Nẵng: Hải Châu, Sơn Trà, Ngũ Hành Sơn, Thanh Khê, Cẩm Lệ) +
  "↩ Giữ nguyên". Tổng ≤ 6 nút, ≤ 3 nút một hàng (`tgkit/keyboard_policy.py`). Thành phố có hơn 5 quận nút thì
  cắt còn 5 quận đầu.
- Bấm một quận = như gõ tên quận đó: ghi `location` như nhánh gõ chữ hiện có, rồi hiện lại thẻ tóm tắt đầy đủ nút
  (sửa chính tin câu hỏi thành thẻ, ghi nhận liên kết thẻ như `reply_summary`).
- Bấm "↩ Giữ nguyên": bỏ trạng thái `awaiting_area`, không ghi gì, hiện lại thẻ tóm tắt đầy đủ nút.
- Đang chờ khu vực mà gõ một câu xác nhận (`_CONFIRM_WORDS`, ví dụ "đúng rồi"): coi như Giữ nguyên rồi xử lý câu
  xác nhận như bình thường (lưu tin).
- Gõ chữ không nhận ra quận: câu "Em chưa nhận ra…" giữ nguyên chữ nhưng kèm lại đúng bộ nút ở trên.
- Callback mới giữ dạng `cfm:<động từ>:<mã căn>` để `stale_summary_card_guard` vẫn chặn thẻ của căn đã xử lý
  (thêm tiền tố mới vào `SUMMARY_CARD_PREFIXES` và `bot._INTAKE_CALLBACK_PREFIXES`). Nút quận mang số thứ tự trong
  danh sách quận, không mang tên quận (giới hạn 64 byte).

### A2. Nút "Bỏ qua" ở tin "Đã lưu ✅" (mục 3)
Hiện trạng (listings/feat_listings.py `edit_cancel_cb`, nút tạo ở feat_intake.py "Bỏ qua" = `editcancel:<id>:0:s:a`):
bấm lần một xoá trạng thái rồi im lặng; bấm lần hai thay tin lưu bằng chi tiết căn.
Luật mới:
- Nút "Bỏ qua" của tin lưu có callback riêng (không dùng chung `editcancel:`), để luồng sửa căn không đổi.
- Bấm: xoá `optional_followup` + `awaiting` của căn đó như cũ, rồi sửa chính tin thành
  "Đã lưu ✅ (<tên căn>)\n\nEm bỏ qua phần điện nước nhé." (tên căn = dòng đầu `listing_line`, như tin lưu), giữ
  nút "➕ Nhập tiếp" / "✅ Xong", bỏ nút "Bỏ qua".
- Bấm lại khi không còn gì để bỏ qua: chỉ `q.answer("Em đã bỏ qua phần này rồi ạ.")`, không sửa tin, không gửi tin.

### A3. Sửa deal (mục 6)
Hiện trạng (broker_clients/feat_deals.py): chỉ một khoá `editing_deal`; nút "✅ Lưu" là `deal:save` cho mọi bản xem
trước, nên Lưu ở bản xem trước CŨ lưu giá trị của bản MỚI. Lưu xong chỉ còn "Đã sửa ✓" + nút Hoa hồng.
Luật mới:
- Mỗi bản xem trước có mã riêng trong callback của "✅ Lưu" và "❌ Hủy" (ví dụ `deal:save:<n>`, `deal:nosave:<n>`,
  n tăng dần trong phiên). Chỉ bản xem trước MỚI NHẤT còn hiệu lực.
- Bấm Lưu ở bản cũ (hoặc callback cũ `deal:save` không mã): không ghi gì, sửa tin đó thành
  "Bản xem trước này đã cũ, {pn} bấm Lưu ở bản mới nhất nhé." và bỏ nút; không đụng trạng thái của bản mới.
- Bấm Hủy ở bản cũ: không xoá trạng thái của bản mới; sửa tin cũ thành "Đã hủy thay đổi." như hiện nay.
- Lưu xong: sửa tin thành "Đã sửa ✓" + một dòng trống + nội dung thẻ deal (như `deal_edit_card`: khách — căn,
  Hoa hồng, Phí sàn nếu có, Ngày chốt, Ghi chú) và bàn phím của thẻ deal (sửa hoa hồng / ngày / ghi chú, Xóa,
  Quay lại). Dùng chung hàm dựng thẻ với `deal_edit_card`, không chép.
- Phần bấm 2 lần của `deal:delok` / `deal:st` là của BTNLOCK (P7, P8): không đụng.

### A4. Kết quả khớp quá 3 căn (mục 7)
Hiện trạng (broker_clients/feat_clients.py `_match_hits_content`): mỗi căn một hàng "n. Gửi cho khách"; quá 6 nút thì
`cap_rows` cắt còn 3 căn + nút mở app, căn 4-5 chỉ gửi được qua app.
Luật mới:
- Một trang 3 căn. Chữ: "Em tìm được <b>N</b> tin phù hợp với <b>{tên}</b> (1-3):" rồi chỉ các dòng căn của trang
  (đánh số theo cả danh sách: trang 2 bắt đầu "4."). Cuối: "{Pn} bấm số để gửi cho khách nhé 👇".
- Nút: một hàng "Gửi 1" "Gửi 2" "Gửi 3" (mỗi nút `client:send:<khách>:<căn>` như cũ); còn căn sau thì
  "➡️ Thêm K tin" (K = số căn còn lại sau trang); trang 2 trở đi có "⬅️ Tin 1-3" (hoặc trang trước tương ứng);
  rồi các hàng tin ẩn (nháp/căn cũ) như cũ, "👀 Xem khách", "☰ Trang chính". Quá 6 nút thì bỏ theo thứ tự:
  "☰ Trang chính", rồi các nút tin ẩn (dòng chữ tin ẩn vẫn giữ). Nút Gửi và nút chuyển trang không bao giờ bị cắt.
- Chuyển trang sửa chính tin, giữ chế độ "Hiện cả căn cũ" nếu đang bật. N ≤ 3: không có nút chuyển trang.
- Lời mời cập nhật hàng (`enrich:start` / `enrich:later`) vẫn theo luật cũ, chỉ ở trang 1.

### A5. "Khách chọn căn" chỉ ghi khi có giờ hoặc khi MG bảo lưu (mục 5; làm trên main 01afd585 có BTNLOCK P9)
Hiện trạng (broker_clients/feat_sendclient.py `s2c_chose`): bấm căn là ghi ngay trạng thái khách "Chờ chốt xem"
(`raise_client_status(..., "pending_viewing")`), `record_client_choice`, `link_listing`; nút "❌ Hủy" chỉ mở thẻ khách,
không hoàn lại.
Luật mới:
- Bấm căn: không ghi gì vào DB. Vẫn kiểm khách đã hủy (đọc, không ghi) và trả câu "Khách này đã hủy." như cũ.
  Giữ luật P9: đánh dấu câu hỏi đã trả lời (`followup_answered`), đặt `awaiting_dt`.
  Chữ: "{Tên khách} chọn căn {dòng đầu listing_line} đúng không ạ? {Pn} gõ giờ đi xem (vd: mai 9h)."
  (tên khách và tên căn qua `client_html`). Nút: [🕓 Chưa có giờ, lưu căn đã chọn] [❌ Hủy].
- Gõ giờ hợp lệ: ghi lựa chọn (`record_client_choice`, `link_listing`) rồi đặt lịch như hiện nay (trạng thái
  "scheduled"). Giờ sai / đã qua: hỏi lại như cũ, chưa ghi gì.
- "Chưa có giờ, lưu căn đã chọn": ghi `raise_client_status(..., "pending_viewing")`, `record_client_choice`,
  `link_listing`, `touch_contact`; xoá `awaiting_dt`; sửa tin thành
  "Đã ghi: {Tên khách} chọn căn {tên căn} ✓ Khi có giờ xem {pn} bấm Đặt lịch nhé." + [📅 Đặt lịch xem]
  (callback đặt lịch từ khách đang có, `vw:c:<khách>`) + [👀 Xem khách].
- "❌ Hủy": không ghi gì, xoá phiên `send2client`, sửa tin thành "Đã hủy, chưa ghi gì ạ." + nút mở thẻ khách.
- Bấm lần hai lên tin cũ: theo P9 (đã xử lý rồi), không ghi lần hai. Callback mới ≤ 64 byte.

## Lượt B, C
Viết sau khi lượt A gộp.
