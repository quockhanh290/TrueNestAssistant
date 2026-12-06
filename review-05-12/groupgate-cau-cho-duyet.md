# GROUPGATE — câu chữ mới chờ Khanh duyệt (05/12)

Nguồn duy nhất trong code: `account/groupgate_text.py` (bảng TEXTS, vi + en). Sửa câu ở đó là đủ.
Luật xưng hô: bot xưng «em»; cách gọi môi giới `{pn}` lấy từ chỗ duy nhất `db.brokers.broker_pronoun` (bộ quét xưng hô cấm viết cứng). Trên origin/main hiện tại MG chưa chọn vẫn ra «bạn»; khi PRONFALLBACK (e00e1285/8fe7cb71, chưa lên origin) gộp vào thì thành «anh/chị». Câu mini app không có từ xưng hô nào.
`{link}` = link mời nhóm trong Cài đặt quản trị. Không có link thì dùng câu «…_NO_LINK».

| Khoá | Ở đâu | Tiếng Việt |
|---|---|---|
| BOT_REFUSE | Bot môi giới, chat riêng (tin, lệnh, ảnh, tin chuyển tiếp); cầu Zalo/WA (gửi về Telegram); bài trong nhóm MG (nhắn riêng). Tối đa 1 lần / 10 phút | Dạ, TrueNest đang mở thử cho môi giới trong nhóm thử nghiệm nên em chưa nhận tin của {pn} được ạ. {Pn} xin vào nhóm tại: {link} ↵ Vào nhóm xong {pn} nhắn lại em là dùng được ạ. |
| BOT_REFUSE_NO_LINK | Như trên, khi chưa nhập link | Dạ, TrueNest đang mở thử cho môi giới trong nhóm thử nghiệm nên em chưa nhận tin của {pn} được ạ. {Pn} liên hệ TrueNest để xin vào nhóm nhé. |
| CALLBACK_REFUSE | Bấm nút trong bot (hộp thông báo của Telegram) | TrueNest đang mở thử cho môi giới trong nhóm thử nghiệm. Xin vào nhóm rồi thử lại ạ. |
| INLINE_BUTTON | Gõ @bot ở chat khác (nút trên danh sách rỗng, ≤64 ký tự) | Chỉ môi giới trong nhóm thử nghiệm dùng được |
| APP_TITLE | Mini app, màn /groupgate | TrueNest đang mở thử |
| APP_REFUSE | Mini app, thân màn | TrueNest đang mở thử cho môi giới trong nhóm thử nghiệm. Xin vào nhóm, vào xong mở lại app là dùng được. |
| APP_REFUSE_NO_LINK | Mini app, chưa có link | TrueNest đang mở thử cho môi giới trong nhóm thử nghiệm. Liên hệ TrueNest để xin vào nhóm, vào xong mở lại app là dùng được. |
| APP_BUTTON | Nút đáy mini app (mở link mời) | Xin vào nhóm thử nghiệm |
| OPS_NO_GROUP | Bot ops, một lần mỗi tiến trình | GROUPGATE: công tắc «Chỉ môi giới trong nhóm thử nghiệm» đang bật nhưng chưa nhập mã nhóm, nên mọi môi giới (trừ admin và tài khoản thử) đang bị chặn. Vào Quản trị › Môi giới để nhập mã nhóm, hoặc tắt công tắc. |
| SET_ENABLED_LABEL / HELP | Quản trị › Môi giới | «Chỉ môi giới trong nhóm thử nghiệm» — Bật: chỉ thành viên nhóm Telegram thử nghiệm (mã nhóm bên dưới) dùng được bot môi giới và mini app. Bật mà chưa nhập mã nhóm thì chặn mọi môi giới. Admin và tài khoản thử luôn dùng được. Khách thuê không bị ảnh hưởng. |
| SET_CHAT_LABEL / HELP | Quản trị › Môi giới | «Mã nhóm thử nghiệm» — Mã chat của nhóm Telegram (số âm, thường bắt đầu bằng -100). Bot môi giới phải là quản trị viên nhóm. |
| SET_LINK_LABEL / HELP | Quản trị › Môi giới | «Link mời nhóm thử nghiệm» — Tuỳ chọn. Link t.me gửi kèm câu báo cho môi giới chưa ở trong nhóm. |

Bản tiếng Anh nằm cùng tệp, cùng khoá.
