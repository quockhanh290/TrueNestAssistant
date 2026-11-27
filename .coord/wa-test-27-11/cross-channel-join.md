# Ghép chéo kênh: chữ WhatsApp + ảnh Zalo (staging, 27/11/2026, giờ VN)

Môi giới thử: 9119079238 (Kevin), dùng chung cho phiên thử Zalo và phiên thử WA.
Nguồn: journalctl bot staging + DB staging (đọc chỉ đọc), release 85876962.

| Giờ | Kênh | Dòng log / sự kiện |
|---|---|---|
| 15:24:32 | Zalo | bridge forward (zalo) ... join gap_s=1077 level=review (ảnh Zalo chờ) |
| 15:29:16 | Zalo | intake text uid=9119079238 text_length=86 |
| 15:29:25 | Zalo | bridge join gap_s=2 level=sure -> căn nháp tg:ab663028a99a (86 ký tự, 1 ảnh) |
| 15:30:47 | WA | bridge forward (whatsapp) text=387 chars photos 0 |
| 15:30:48 | WA | intake.feat_bridge fed 1 updates; intake text forward_origin=hidden_user text_length=387 |
| 15:30:49 | WA | tạo căn nháp tg:7b8e316a8936 (387 ký tự) |
| 15:30:50 | ghép chéo | **bridge join gap_s=376 level=sure** -> tg:7b8e316a8936 nhận 1 ảnh lúc 15:30:51 |
| 15:31:26 | WA | bridge join gap_s=36 level=suggest; routed 3 bridge photos (3 ảnh WA chỉ ở mức gợi ý) |

Đọc số: 15:30:50 - 376 s = 15:24:34, khớp đợt ảnh Zalo 15:24:32. Tức là ảnh Zalo đang chờ từ 15:24
được ghép **chắc chắn** (sure, tự gắn không hỏi) vào bài chữ đến từ WhatsApp 6 phút sau, trong khi 3 ảnh
WA thật của bài đó chỉ ở mức "suggest".

Trạng thái: chưa chứng minh là lỗi thiết kế hay do hai phiên thử dùng chung một tài khoản. Câu hỏi cho
Khanh: ảnh chờ từ kênh A có được ghép "sure" vào chữ từ kênh B không, và cửa sổ 376 s có nên là "sure"
khi có ảnh mới cùng kênh đến ngay sau đó.
