# BRIDGETIER: đặc tả (Khanh chốt 04/12/2026, phương án B của docs/research/tier-premium-2026-12-04.md)

## Quyết định nguồn
- Q3: cầu Zalo/WhatsApp vào Premium. Môi giới Free đang dùng được chuyển tiếp 30 ngày.
- Q4: lead khách → môi giới: Premium xếp trước trong hàng gửi, không chặn hay giữ ai. Ghi trong điều khoản; câu điều khoản do điều phối dán, KHÔNG sửa tệp điều khoản.
- Q1/Q2: không chặn hay làm chậm lead theo gói, không thêm gói thứ ba.

Luật (a)–(e), đề xuất gửi Khanh cùng câu chữ:
- (a) Ai được chuyển tiếp: môi giới có liên kết Zalo hoặc WhatsApp còn hiệu lực (db/bridge_links) **tại lúc bản này chạy lần đầu trên DB đó**. Người nối sau thì áp luật ngay.
- (b) Tin qua cầu sau hạn: bỏ (không đăng, không giữ), báo môi giới trên Telegram.
- (c) bridge_answer (trả lời câu hỏi của bot qua cầu) vẫn cho qua.
- (d) Không gỡ liên kết cũ.
- (e) Gói hiệu lực theo db/gate.effective_tier: dùng thử 14 ngày, PILOT_MODE, tài khoản không giới hạn đều tính là Premium.

Câu chữ C1–C6 đang chờ Khanh duyệt. Đặt tất cả vào **một bảng câu duy nhất** trong db/bridge_tier.py (TEXTS_VI, kèm TEXTS_EN cho sau), để thay nguyên văn sau một chỗ.

## Hành vi

### 1. Quyền mới
- db/gate.py: FEATURE_TIER["bridge"] = "premium"; FEATURE_NAME_VI["bridge"] = "Cầu Zalo/WhatsApp".

### 2. Mô-đun mới db/bridge_tier.py
- **migrate(path)**: tạo bảng
  - bridge_tier_meta(key PK, value): key "activated_at" ghi **một lần**. Lần đầu migrate là now; các lần sau không đổi.
  - bridge_grace(broker_id PK, start_notice_at, reminder_at, last_block_notice_at). Lúc ghi activated_at, chèn mọi telegram_id đang có liên kết Zalo hoặc WhatsApp. Chỉ chèn ở lần kích hoạt đó.
- **Hạn chuyển tiếp** = activated_at + BRIDGE_GRACE_DAYS × 86400.
  - BRIDGE_GRACE_DAYS là cài đặt mới trong db/settings.py: int, mặc định 30, nhóm "money", 0–90. Đọc lúc gọi, nên quản trị nới được.
  - Ngày hiển thị (dd/mm) = ngày cuối còn dùng được, giờ Việt Nam: ngày của (hạn − 1 giây).
- **bridge_refusal(broker_id, now=None)** → None nếu được dùng cầu, ngược lại dict {kind:"tier_required", feature:"bridge", trial_available: bool, text_vi}.
  - Được dùng khi gate.feature_refusal(broker_id,"bridge") là None, HOẶC broker có dòng bridge_grace và now < hạn.
  - text_vi là C4a nếu còn lượt dùng thử cá nhân (theo luật trial hiện có trong db/gate.py), ngược lại C4b.
  - {price} đọc từ db.brokers.tier_price_vnd("premium"), viết kiểu 149.000 ₫.
- **due_notices(now)** → danh sách {broker_id, kind:"start"|"reminder", text_vi}:
  - "start": dòng bridge_grace chưa có start_notice_at, broker KHÔNG phải Premium hiệu lực lúc này, và now < hạn.
  - "reminder": chưa có reminder_at, broker không Premium hiệu lực, hạn − 3 ngày ≤ now < hạn.
  - Gửi xong thì **mark_notice(broker_id, kind, now)** ghi cột tương ứng. Mỗi loại tối đa một lần.
- **block_notice(broker_id, channel, now)** → KHÔNG BAO GIỜ None (Khanh 04/12: báo mọi lần bỏ).
  - Trả {"text": C3, "full": True} nếu last_block_notice_at rỗng hoặc ≥ 24 giờ trước, rồi ghi now.
  - Ngược lại trả {"text": C3b, "full": False}, không đổi mốc.
  - C3 kèm nút «Xem gói Premium»; C3b không nút. Broker không có dòng grace thì tạo dòng chỉ để ghi mốc này; dòng tạo kiểu đó KHÔNG cho hưởng chuyển tiếp. Cần cột/cờ tách: thêm cột eligible INTEGER, dòng của lần kích hoạt = 1.

### 3. Điểm chặn (bot = web)
- intake/feat_bridge.py handle_bridge_forward: ngay sau kiểm payload hợp lệ, TRƯỚC bridge_db.open_session:
  - Nếu bridge_refusal(broker_id) khác None: không đăng gì, không đưa update nào vào hàng.
  - Gửi C3 qua ctx.bot.send_message(chat_id=broker_id, nút «Xem gói Premium» mở mini app trang gói) khi block_notice trả câu. {kenh} = "Zalo" / "WhatsApp" theo source.
  - Log một dòng. Vẫn chạy khối finally dọn spool.
- handle_bridge_answer: KHÔNG chặn (luật c).
- intake/feat_zalo.py cmd_linkzalo, intake/feat_whatsapp.py cmd_linkwhatsapp: refusal ≠ None → trả lời text_vi kèm nút. Nút «Dùng thử 14 ngày» nếu trial_available (dùng đúng callback/luồng dùng thử đang có trong bot, tìm trong feat_premium); luôn có «Xem gói Premium». Không cấp mã. unlink không chặn.
- webapp/api_bridges.py:
  - post_code_api, post_send_api: refusal → 402 {"error":"tier_required","feature":"bridge","text":text_vi,"trial_available":..}, không cấp mã.
  - get_bridges_api: thêm khoá "tier": {"locked": bool, "grace_until": epoch|null, "text": text_vi|null}. Giữ nguyên khoá cũ zalo/whatsapp.
- webapp/static/v3/pages-settings.js màn /settings/bridges: tier.locked thì thay thẻ nối bằng một thẻ khoá (câu do máy chủ trả + nút «Xem gói Premium» tới màn gói đang có). Đang trong chuyển tiếp thì thêm một dòng phụ «Miễn phí tới hết dd/mm». Theo luật v3: chỉ token màu, không hex, không fetch trực tiếp.
- Gửi C1/C2: trong intake/feat_bridge.py paste_expiry_job (đã chạy mỗi 30 phút), cuối hàm gọi một hàm mới send_tier_notices(ctx, now) dùng due_notices + mark_notice. Gắn ở đây vì bot.py đang thuộc phiên khác. Lỗi gửi một người không làm dừng người khác; mark chỉ sau khi gửi được.

### 4. Premium xếp trước trong hàng gửi lead (Q4)
- db/send_queue.py send_due:
  - Lấy các dòng đến hạn như hiện tại nhưng LIMIT lớn hơn (allowance × 4, tối thiểu 100).
  - Sắp lại ổn định trong Python: dòng kind="renter_lead" của broker có gate.tier_allows(broker,"premium") đứng trước mọi dòng renter_lead của broker khác. Các kind khác giữ thứ tự id so với nhau và đứng trước lead Free (khoá: (0 nếu không phải lead Free, 1 nếu lead Free), id).
  - Rồi cắt về allowance.
  - Không đổi tốc độ, không đổi giờ yên lặng, không đổi cửa sổ chất lượng, không đổi số chỗ mỗi vòng.

### 5. Màn gói
- db/brokers.py plan_cards: benefits_vi của premium thêm 2 dòng C6, đặt đầu danh sách.

## Tệp được sửa (Codex chỉ sửa đúng các tệp này)
db/gate.py · db/settings.py · db/bridge_tier.py (mới) · db/brokers.py (chỉ plan_cards) · db/send_queue.py · intake/feat_bridge.py · intake/feat_zalo.py · intake/feat_whatsapp.py · webapp/api_bridges.py · webapp/static/v3/pages-settings.js

**CẤM sửa** (phiên khác đang giữ): intake/bridge_relay.py · db/bridge.py · bridge_save.py · bot.py · webapp/server.py · consent_gate.py · mọi tệp điều khoản.

## Test chấp nhận
tests/acceptance/bridgetier/test_bridgetier.py, do agent riêng viết. Codex không sửa tệp đó.

## Câu chữ nguyên văn
C1–C6 và C3b: **ĐÃ DUYỆT 04/12/2026** (Khanh, popup qua điều phối), vi + en đúng như dưới đây.
Chỗ giữ chỗ:
- {pn} là đại từ thường, {Pn} viết hoa chữ đầu (theo db.brokers.broker_pronoun).
- {price} viết kiểu «149.000 ₫».
- {ngay} = dd/mm.
- {kenh} = Zalo / WhatsApp.

| Mã | vi | en |
|---|---|---|
| C1 | Từ hôm nay, chuyển tin từ Zalo/WhatsApp về bot là quyền của gói Premium ({price}/tháng). {Pn} đang dùng cầu nên vẫn dùng miễn phí tới hết ngày {ngay}. Sau ngày đó, tin gửi qua Zalo/WhatsApp sẽ không vào kho nữa. Chuyển tiếp hoặc dán tin trên Telegram vẫn miễn phí như cũ. | From today, forwarding listings from Zalo/WhatsApp to the bot is a Premium feature ({price}/month). Since you already use it, it stays free for you until the end of {ngay}. After that, posts sent through Zalo/WhatsApp will no longer reach your listings. Forwarding or pasting posts on Telegram stays free. |
| C2 | Còn 3 ngày (tới hết {ngay}) {pn} dùng cầu Zalo/WhatsApp miễn phí. Muốn tiếp tục chuyển tin từ Zalo/WhatsApp về bot, {pn} nâng Premium nhé. Chuyển tiếp trên Telegram vẫn miễn phí. | 3 days left (until the end of {ngay}) of free Zalo/WhatsApp forwarding. To keep forwarding from Zalo/WhatsApp, please upgrade to Premium. Forwarding on Telegram stays free. |
| C3 | Tin {pn} vừa gửi qua {kenh} chưa được đăng: cầu Zalo/WhatsApp là quyền của gói Premium. {Pn} dán hoặc chuyển tiếp tin đó vào bot trên Telegram (miễn phí), hoặc nâng Premium rồi gửi lại qua {kenh}. | The post you just sent via {kenh} was not published: the Zalo/WhatsApp bridge is a Premium feature. Paste or forward it to the bot on Telegram (free), or upgrade to Premium and send it again via {kenh}. |
| C3b | Thêm một tin qua {kenh} chưa được đăng (cầu Zalo/WhatsApp cần gói Premium). | Another post via {kenh} was not published (the Zalo/WhatsApp bridge needs Premium). |
| C4a | Nối Zalo/WhatsApp là quyền của gói Premium ({price}/tháng). {Pn} có thể dùng thử Premium miễn phí 14 ngày. | Linking Zalo/WhatsApp is a Premium feature ({price}/month). You can try Premium free for 14 days. |
| C4b | Nối Zalo/WhatsApp là quyền của gói Premium ({price}/tháng). | Linking Zalo/WhatsApp is a Premium feature ({price}/month). |
| C6 | Chuyển tin từ Zalo/WhatsApp về bot · Được báo khách mới trước (vài giây) | Forward listings from Zalo/WhatsApp to the bot · Get new-renter alerts first (by seconds) |

Nhãn nút:
- «Xem gói Premium» (C1, C2, C3, C4a, C4b).
- «Dùng thử 14 ngày» (chỉ C4a).

C5 (điều khoản) do phiên pháp lý dán, không nằm trong code này.

## Chốt thêm (04/12, sau khi viết test)
1. **Migrate:** mọi hàm công khai của db/bridge_tier.py tự gọi migrate(path) trước. Không sửa bot.py, không sửa init_db. Ngày kích hoạt = lần đầu một hàm nào đó chạy trên DB.
2. **Kiểu dữ liệu:** bridge_tier_meta.value lưu chuỗi số, đọc bằng float().
3. **Đồng hồ:** handler dùng giờ hiện tại của db.core._now(). Mọi hàm của bridge_tier có tham số now=None.
4. **Lúc gửi C1/C2:** send_tier_notices gắn ở cuối paste_expiry_job, nên chỉ gửi trong khung 7–21 giờ VN. Đúng ý: không nhắn ban đêm.
5. **Giá:** «149.000 ₫» dùng khoảng trắng thường.
6. **C6:** benefits_vi[:2] == ["Chuyển tin từ Zalo/WhatsApp về bot", "Được báo khách mới trước (vài giây)"].
7. **GET /api/bridges, khoá tier:**
   - Free không chuyển tiếp: {"locked": True, "grace_until": None, "text": C4a hoặc C4b}.
   - Đang chuyển tiếp: locked False, grace_until = hạn.
   - Premium: locked False.
8. **Nút:**
   - Nhãn chứa «Xem gói Premium» / «Dùng thử 14 ngày», được có emoji đứng trước.
   - Nút dùng thử dùng callback «premium:trial».
   - Nút xem gói mở màn gói đang có của bot.
9. **send_due:** giữ nguyên lời gọi renter_scan.lead_still_due và lead_payload_current.
