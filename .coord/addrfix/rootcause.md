# ADDRFIX nguyên nhân gốc (4/11, cây TrueNestADR main 0e20c18)

Tái hiện: bài "đường Võ Nguyên Giáp, phường Mỹ An, quận Ngũ Hành Sơn" -> thẻ "Địa chỉ: Võ Nguyên Giáp, Ngũ Hành Sơn, Ngũ Hành Sơn" (đã đo bằng listing_ai.read_listing + utils._confirm_summary).

## (1) Mỹ An -> ward "Ngũ Hành Sơn": CÓ THIẾT KẾ (đã xác minh)
- locations.area_levels("Ngũ Hành Sơn","Mỹ An") = {district: Ngũ Hành Sơn, ward: Ngũ Hành Sơn}; bảng data/danang_ward_map.json: phường mới "Ngũ Hành Sơn" gồm toàn bộ phường cũ Mỹ An, Khuê Mỹ...
- Quyết định 18/10 (project-ward-decisions): lưu CẢ quận cũ + phường mới. DISTFIX test C: "Ngũ Hành Sơn stays: it became one ward".
- Chưa ai quyết: có giữ tên phường CŨ người viết ("Mỹ An") ở đâu đó không. Hiện mất hẳn (không cột nào giữ).

## (2) Thẻ lặp tên: LỖI HIỂN THỊ (đã xác minh)
- utils.py:785-792 (_confirm_summary): addr_bits = [building, street, district] rồi append ward, không loại trùng.
- Quyết định 19/10 (project-detail-page): một dòng khu vực, trùng thì một lần; webapp/share.py:259 đã làm đúng ("ward else district, never both"). Thẻ bot không theo.
- Chưa kiểm (cùng cơ chế, chưa test): các chỗ dựng địa chỉ khác (listing_line, chi tiết bot) và baseline.json CC (nhiều bài district=ward=Ngũ Hành Sơn là hệ quả (1), không phải lỗi dữ liệu).

## Câu hỏi cho chủ dự án (1)
A. Giữ như hiện nay: lưu Ngũ Hành Sơn, thẻ chỉ hiện một lần (tối thiểu, chỉ sửa (2)).
B. Thẻ hiện thêm tên phường cũ người viết: "Ngũ Hành Sơn (Mỹ An)" - cần lưu thêm trường tên gốc.
C. Giữ ward = "Mỹ An" như người viết, chỉ quy đổi khi ghép (trái quyết định 18/10).
- Phường cũ (04/11): giữ ward mới, lưu thêm tên phường người viết, thẻ hiện 'Ngũ Hành Sơn (Mỹ An)' khi khác; ghép theo phường mới.

## QUYẾT ĐỊNH 4/11: chọn B (Khanh)
- Giữ ward = phường mới (thiết kế 18/10; hai test design giữ nguyên). THÊM trường parsed `ward_written` = tên phường cũ người viết (vd "Mỹ An"); chỉ đặt khi khác tên phường mới; ghép vẫn theo `ward`.
- Thẻ bot: "Võ Nguyên Giáp, Ngũ Hành Sơn (Mỹ An)"; không ghi phường cũ thì như A; không bao giờ lặp tên liền nhau.
- Việc cho code: (a) thêm `ward_written` vào schema.ALLOWED_PARSED_FIELDS (nếu không create_listing ném unknown_field); (b) listing_ai._valid/chuẩn hoá ward (dòng ~435) đặt ward_written trước khi đổi sang tên mới; (c) db/listings.py ~507 và ~434 cũng đặt khi đường nhập tay/AI đưa tên cũ, và xoá khi ward bị sửa tay sang tên khác; (d) utils._confirm_summary dòng 785-792; (e) parsed là JSON nên không cần cột/migrate.
- Chỗ khác lặp tên (đã đo): post_template.build_post (bài đăng gửi khách) lặp ở cả tiêu đề và dòng 📍, vi và en: "— Ngũ Hành Sơn, Ngũ Hành Sơn". listing_line, chi tiết căn (feat_listings:999) không lặp (không dùng ward cạnh district).
