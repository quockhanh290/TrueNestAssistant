# Bàn giao luồng môi giới — 09/11 ~01:00 Calgary

main = Prod = 355b811 (health ok). Đêm 8→9/11 lên 5 lượt:
- c703757 FREESEND: Free không giới hạn gửi (gỡ đếm, câu hết lượt, 402, dòng admin, 💎 nút gửi).
- 1330b9d LOCCREATE: một chốt vị trí ở db.create_listing (đường/toà theo danh mục, phường lệch bỏ giữ quận, hẻm parser chữ rõ).
- b9f6af1 + 9e0db3f COPYLINK: dòng "Sao chép link" ở chi tiết căn (dùng lại /s/ còn hạn ≥7 ngày). Đã khôi phục đoạn đổi ảnh bản đồ sáng/tối mà Codex xoá.
- 3d7a78b DOANFIX: tên đường chỉ khác dấu giữ đúng dấu (14 cặp), không đủ dấu thì gần nhất 6 km hoặc giữ chữ.
- 355b811 TPLEN (i): 8 mẫu tin bản en, mở theo ngôn ngữ khách (ko/zh/ru→en), giá "VND 12M/month".

## Chờ Khanh thử iPhone/Telegram
Free gửi >10 lần; nút gửi không 💎; tạo căn gõ "ha bong"/"Lí Thái Tổ"; phường lệch quận; Sao chép link (2 lần cùng link, căn thiếu giá báo lý do); bot chọn đường gõ "Doan Khue" hiện cả hai; mẫu tin khách en.

## Việc kế (thứ tự đề xuất)
1. Lượt gộp (Sonnet code, Opus test): xưng hô cứng ở db/today.py:227 + pages-canxem.js; sửa 19 test cũ lạc luật (C:/tmp/redtriage/report.md: uifix 6, fastload 2, deal_edit 4, small_bot 2, xbroker 1, db_conn 1, write_core 1, hubmap 1, mutation_observer 1); lặt vặt nhận tin (dup:save không token, tin cũ còn nút sau hết hạn, tên rác King Bedrooms/Nhà 2/3).
2. Dựng lại golden multicity1: 28 đổi do DOANFIX (đúng ý) + 2 "Trạm hải văn Sơn Trà" đổi từ trước chưa rõ commit (script C:/tmp/doan_gold.py).
3. TPLEN (ii): nút VI/EN mini app — cần mẫu Khanh duyệt.
4. Sửa sau: câu en ghi "Đường X"; toast thiếu giá 3 dòng; ô link sheet dự phòng cắt chữ; tên lỗi danh mục ("ĐƯỜNG AN HẢl 9", hai dấu cách); matchfix_b2 setTimeout đỏ sẵn; err1_clean pages-forms.js:495 đỏ sẵn.
5. Báo phiên khách: /s/ một căn mất "Xem thêm" (share.py).

## Bài học
- Bộ đầy đủ ~10.000 ca mất ~2 giờ/cây khi 3 cây chạy cùng lúc; mốc main đo một lần, mỗi lần một cây, vòng giữa chỉ tệp liên quan (~10 phút).
- Nhiều test chập chờn khi máy tải (multicity1, ảnh): chạy lại riêng trên cây + main trước khi kết luận.
- Codex/Sonnet có thể xoá code đúng để xanh test cũ (COPYLINK xoá MutationObserver GMAP) — soát diff dòng "-".
- Tệp chưa track trùng tên trong cây chính chặn ff-merge (.coord/tplen/approved-en.md, đã dời C:/tmp/approved-en.md.bak, giống hệt bản commit).
- Codex hết hạn mức tới 01:14 9/11; Khanh cho Sonnet code tiếp.
