# Cầu WhatsApp (Cloud API chính thức của Meta)

Môi giới nhắn hoặc forward tin căn vào **số WhatsApp doanh nghiệp** của TrueNest. Cầu gom các tin thành
từng đợt rồi giao cho bot Telegram. Bot xử lý đúng như tin forward trong Telegram, và mọi câu hỏi của bot
được chép ngược về WhatsApp, nên môi giới trả lời ngay trong WhatsApp, không phải mở Telegram.

Thiết kế hiện hành: `docs/design/bridgefix-2026-11-25.md` (BRIDGEFIX, Khanh quyết 25/11/2026). Tài liệu
`BRIDGE_V2.md` chỉ còn giá trị lịch sử (luồng "Lưu vào kho / Gộp / Bỏ qua" ngay trong cầu đã bỏ từ 23/11).

## Luồng hiện tại

```
môi giới gửi chữ + ảnh (thứ tự bất kỳ)
  -> Meta gọi webhook /wa-webhook (kiểm chữ ký HMAC bằng App Secret)
  -> bộ gom đợt (batch.py): đóng đợt khi có tin căn thứ hai khác, im 15 s,
     im 3 s nếu đợt đã có ảnh và chữ có giá, hoặc chạm trần 180 s
  -> bridge_save.forward_to_bot -> hàng chờ bridge_forward
  -> bot (intake/feat_bridge.py) đăng lại tin gốc vào chat của môi giới và cho nó đi luồng nhận tin
     sẵn có: đọc tin, hỏi trùng, tách căn, thẻ tóm tắt
  -> phiên hỏi-đáp mở 30 phút: thẻ tóm tắt, câu hỏi trường còn thiếu, Lưu
     được chép về WhatsApp (intake/bridge_relay.py -> db/bridge.py -> vòng tick 1 s của bridge.py)
  -> môi giới trả lời bằng nút, bằng số, hoặc câu ngắn ≤ 300 ký tự -> bridge_save.answer_to_bot -> bot
```

- Lựa chọn luôn bấm được như nút của Telegram (WAUX 27/11): 1–3 mục, mỗi nhãn ≤ 20 ký tự → nút trả lời;
  4–10 mục hoặc nhãn dài → danh sách WhatsApp (nút "Chọn", nhãn dài giữ đủ chữ ở dòng mô tả); trên 10 mục
  → tin chữ. Thân tin vẫn có khối "Gõ số để chọn", nên gõ số vẫn trả lời được.
- Tin đầu của mỗi đợt nhận "⏳ Em đã nhận, đang đọc tin…" trích đúng tin đó, một lần mỗi đợt (như Zalo).
- Câu cầu gửi môi giới đã liên kết xưng theo cách gọi môi giới chọn (anh / chị / bạn), như bot Telegram.
- Mọi tin cầu gửi đều trích dẫn tin gốc của môi giới (`context.message_id` = wamid). Môi giới trả lời
  bằng trích dẫn thì câu trả lời được ghép đúng câu hỏi.
- Ảnh đến muộn: cầu không hỏi "Gộp / Căn mới". Bot tự ghép ảnh vào bài trong 10 phút (luồng của bot).
- Căn chỉ vào kho khi môi giới bấm Lưu (hoặc trả lời Lưu). Cầu không tự lưu.
- Chỉ nhận ảnh. Video/tệp được đếm và báo là bỏ qua.
- Đợt đang mở và hàng gửi lại được lưu trong DB bot (`wa_bridge_state`), nên khởi động lại không mất tin.
  Gửi cho bot lỗi thì tự thử lại sau 60 s / 300 s / 900 s rồi mới báo môi giới.

## Liên kết tài khoản

Môi giới gõ `/linkwhatsapp` trong bot Telegram (lệnh đã gắn sẵn trong `bot.py`). Bot trả mã `WA-XXXXXX`,
dùng một lần, hết hạn 15 phút. Môi giới gửi mã đó vào số WhatsApp doanh nghiệp là xong. Huỷ:
`/unlinkwhatsapp` trong bot, hoặc gửi `HUY LINK` trên WhatsApp. Người chưa liên kết nhắn vào thì nhận
hướng dẫn, tối đa 1 lần mỗi giờ.

## Tệp

| Tệp | Vai trò |
|---|---|
| `bridge.py` | máy chủ webhook, gửi tin Graph API, vòng tick 1 s (chép câu hỏi bot, đóng đợt, gửi lại) |
| `batch.py` | bộ gom đợt dùng chung thiết kế với cầu Zalo |
| `state.py` | lưu SQLite: ảnh chụp bộ gom, hàng gửi lại |
| `tunnel_notify.py` | chạy đường hầm nhanh cloudflared, ghi địa chỉ công khai ra tệp cho bot ops báo |
| `simulate.py` | 49 ca thử bộ gom đợt |
| `db_cli.py` | lệnh tay: đổi mã liên kết, tra số, huỷ liên kết (in một dòng JSON) |
| `../bridge_save.py`, `../intake/bridge_relay.py`, `../intake/feat_bridge.py`, `../db/bridge.py` | phần dùng chung với cầu Zalo |
| `../db/whatsapp.py`, `../intake/feat_whatsapp.py` | mã liên kết và bảng số điện thoại → môi giới |

Test: `tests/test_wavps_23_11.py`, `tests/test_watunnel_23_11.py`, `tests/test_bridges_draft_23_11.py`,
`tests/test_bridge_qa_23_11.py`, `tests/test_bridge_qa2_23_11.py`, `tests/test_bridgereply_24_11.py`,
`tests/test_bridgefix_25_11.py`.

## Chạy

Cần 4 biến môi trường. Hướng dẫn lấy từng khoá trên Meta: `docs/ops/wa-meta-setup-2026-11-27.md`.

| Biến | Là gì |
|---|---|
| `WA_ACCESS_TOKEN` | token vĩnh viễn của system user, quyền `whatsapp_business_messaging` |
| `WA_PHONE_NUMBER_ID` | mã của số doanh nghiệp (dãy số, không phải số điện thoại) |
| `WA_VERIFY_TOKEN` | chuỗi tự đặt, phải trùng ô Verify token ở trang webhook của Meta |
| `WA_APP_SECRET` | App Secret, dùng kiểm chữ ký `X-Hub-Signature-256` của mọi POST |

Thiếu biến nào thì cầu không khởi động và chỉ ghi tên biến thiếu. POST không có chữ ký đúng bị từ chối.

Trên VPS: `systemctl enable --now truenest-wa@staging` (cổng 127.0.0.1:18090, đọc
`/etc/truenest/staging.env`). Chưa có tên miền thì bật thêm `truenest-tunnel-wa@staging` và lấy địa chỉ ở
`/var/lib/truenest/staging/bridge/wa/tunnel_url`. Chi tiết: `deploy/vps/README.md` mục "Cầu WhatsApp".

Chạy tay trên máy: `python whatsapp_bridge/bridge.py` (mặc định 127.0.0.1:8090/wa-webhook).
