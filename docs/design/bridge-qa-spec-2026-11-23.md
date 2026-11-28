# Cầu Zalo/WhatsApp — hỏi-đáp ngay trong app nguồn (đặc tả 23/11/2026)

Khanh quyết 23/11/2026: môi giới forward tin qua cầu Zalo/WhatsApp thì làm trọn việc đăng căn
ngay trong Zalo/WhatsApp, không phải sang Telegram. Bot giữ nguyên logic; cầu chỉ chuyển lời.

Số đo nền (50 tin RID, parser, chưa AI): 0/50 tin đủ 12 trường bắt buộc, thường thiếu 4–6.
Có 4 mức mặc định (cọc, thời hạn thuê, thú cưng, ngày trống): 8 tin đủ, 16 thiếu 1, 12 thiếu 2.

| Lượt | Nội dung | Trạng thái |
|---|---|---|
| v1 | Cầu gom tin → bot đăng lại tin gốc vào chat Telegram → luồng forward sẵn có | commit 681f4744 |
| 1 | Hỏi-đáp chuyển sang Zalo/WA (mục 1) | commit 0d93f83f, 6 test chấp nhận + 15 test Zalo xanh |
| 2 | Mức mặc định, chờ gom thông minh, bản sao Telegram im lặng (M1–M6, G1, S1) | đặc tả này, test `tests/test_bridge_qa2_23_11.py` |
| 3 | Màn "Mặc định khi đăng căn" trong Cài đặt mini app v3 | cần mẫu 390px Khanh duyệt trước |

## 1. Lượt 1 — đã làm (tóm tắt để đọc một chỗ)

- **Phiên cầu:** mở khi bot nhận một tin qua cầu, sống 30 phút kể từ lần cuối môi giới trả lời qua cầu.
  Hết phiên thì không chép gì nữa.
- **Chép lời bot:** mọi tin bot gửi môi giới có chữ (gửi mới, sửa tin, chú thích ảnh) được chép sang
  cầu ở **một chỗ chặn duy nhất** (lớp gửi tin của bot). Bỏ thẻ HTML. Không chép album ảnh, dòng tiêu đề
  "📥 Tin chuyển từ…" và bản đăng lại tin gốc (môi giới đã có tin đó).
- **Ánh xạ từng loại câu hỏi của bot:**

| Bot gửi gì | Zalo nhận | WhatsApp nhận | Môi giới trả lời | Bot nhận |
|---|---|---|---|---|
| Tin có 1–3 nút, nhãn ≤ 20 ký tự (thẻ tóm tắt, xác nhận Lưu/Sửa) | chữ + dòng `1. Lưu tin` `2. Sửa giá`… | nút gốc của WhatsApp | gõ `2` / bấm nút | bấm nút `callback_data` của tin đó |
| Tin có > 3 nút hoặc nhãn dài (chọn quận, loại nhà, nhiều lựa chọn) | chữ + danh sách đánh số | chữ + danh sách đánh số | gõ số | như trên |
| Câu hỏi chữ tự do (giá điện, mô tả…) | chữ | chữ | gõ chữ ≤ 300 ký tự, không kèm ảnh | tin chữ thường, như gõ trong Telegram |
| Nút mở mini app / đường link | nối vào chữ: `Mở app: <url>` | như Zalo | bấm link | — (không đánh số) |
| Xin ảnh | chữ | chữ | gửi ảnh | ảnh đi đường gom đợt như tin mới; bot tự ghép ảnh muộn ≤ 10 phút (luật LATEPHOTO 5/11) |

- **Luật đánh số:** số `n` khớp lựa chọn của **tin mới nhất có lựa chọn** của môi giới đó. Cho phép khoảng
  trắng và dấu chấm cuối (` 2. `). Số ngoài khoảng → coi là chữ thường, bot trả lời như khi gõ bậy.
- **Tốc độ:** hàng cầu được bot nhặt mỗi 0,25 s; từ lúc môi giới trả lời tới lúc có câu kế tiếp ≤ 2 s
  (đo trong bộ chạy thử, mạng giả). Zalo dùng một tiến trình Python chạy sẵn, không mở mới mỗi câu.
- **Không đổi:** không có gì vào kho khi môi giới chưa chọn "Lưu" (ở Telegram hay bằng số trong Zalo/WA).

## 2. Trả lời ở cả Telegram lẫn Zalo/WA

Khanh chọn 23/11: Telegram vẫn nhận bản sao (để mở mini app), nhưng **gửi im lặng** khi phiên cầu mở (S1).
- Nơi nào trả lời trước thì nơi đó thắng: đó là một lần bấm thật vào bot. Câu hỏi kế tiếp của bot được chép
  sang cầu như mọi tin khác, nên Zalo/WA luôn thấy câu mới nhất.
- Bấm lại một nút đã dùng (ví dụ "Lưu" ở Telegram sau khi đã gõ `1` trong Zalo): bot xử lý như hai lần
  bấm cùng nút trong Telegram — luật chống bấm đôi sẵn có (test fwdfix "bấm Gộp hai lần ra một căn").
- Rủi ro đã biết, chưa chặn: môi giới gõ số trong Zalo **đúng lúc** câu hỏi mới vừa sinh ra do bấm ở
  Telegram mà Zalo chưa kịp hiện → số đó áp vào câu mới. Cửa sổ ≤ 1 s (chu kỳ lấy tin của cầu). Chưa đo
  trên máy thật.

## 3. Lượt 2 — mức mặc định của môi giới (Khanh chọn 23/11)

**M1 Bốn trường, một nguồn lựa chọn.** `db/listing_defaults.py` giữ `FIELDS = ("deposit_months",
"min_lease_months", "pet_policy", "available_from")` và `choices(field) -> [(value, label)]`. Đây là
**nguồn duy nhất** của lựa chọn bốn trường này; bàn phím câu hỏi thiếu trường của bot
(`_missing_choices` trong `intake/feat_intake.py`) đọc từ đây, không giữ bản riêng.
Giá trị hợp lệ (chuỗi): cọc `0 1 2 3`; thuê tối thiểu `1 3 6 12`; thú cưng = mã trong
`listings.listing_codes.options("pet_policy")`; ngày trống chỉ `now` ("Trống ngay").

**M2 Lưu.** Bảng `broker_listing_defaults(broker_id, field, value, updated_at, PRIMARY KEY(broker_id, field))`
tạo trong `db.init_db()`. Hàm: `get_defaults(broker_id) -> {field: value}` (chỉ trường đã đặt);
`set_default(broker_id, field, value)` (trường lạ → `db.FieldError(field, "bad_field")`, giá trị lạ →
`db.FieldError(field, "bad_value")`, không ghi gì); `clear_default(broker_id, field)`.

**M3 Điền khi đăng.** `apply_defaults(broker_id, parsed) -> list[str]`: điền trường **còn trống** bằng mặc
định, **không bao giờ** ghi đè giá trị đọc được từ tin; ghi danh sách trường đã điền vào
`parsed["defaulted_fields"]`; trả về danh sách đó. Giá trị điền giống hệt giá trị bot ghi khi môi giới bấm
nút trả lời trường đó. Gọi ở **một chỗ** mà mọi đường nhận tin (forward Telegram, dán tin, cầu Zalo/WA) đều
đi qua, trước bước kiểm trường thiếu → trường đã điền không bị hỏi nữa.

**M4 Ghi rõ trên thẻ.** Thẻ tóm tắt có một dòng `Điền theo mặc định: Cọc 1 tháng · Thuê tối thiểu 6 tháng
· …` (nhãn lấy từ `choices`). Môi giới sửa trên thẻ như mọi trường khác. Dòng này tự chép sang cầu.

**M5 Hỏi một lần sau câu trả lời.** `offer_after_answer(broker_id, field, value) -> dict | None`: lần đầu
môi giới trả lời một trong bốn trường (bấm nút câu hỏi thiếu trường, ở Telegram hay bằng số qua cầu) mà
trường đó chưa có mặc định → trả `{"text": "Dùng «Cọc 1 tháng» làm mặc định cho các tin sau? …",
"options": [("Dùng làm mặc định", "ldef:set:<field>:<value>"), ("Không", "ldef:no:<field>")]}`.
Mỗi trường hỏi **tối đa một lần** mỗi môi giới (kể cả đã trả lời "Không"); đã có mặc định hoặc trường
ngoài bốn trường → `None`. `ldef:set` lưu mặc định và báo "Đã lưu mặc định…"; `ldef:no` chỉ ghi nhận.
**Thời điểm gửi (sửa 23/11 sau khi đo):** qua cầu, câu trả lời bằng số luôn đi vào câu hỏi **mới nhất có lựa
chọn**. Gửi lời mời ngay sau câu trả lời rồi bot hỏi tiếp trường kế → hai bộ lựa chọn cùng mở, số "1" của môi
giới rơi vào câu hỏi trường kế chứ không vào lời mời (đo: test M5 đỏ ổn định khi chờ bot im hẳn). Luật: lời mời
**để dành tới khi chuỗi câu hỏi thiếu xong** (không còn trường nào để hỏi); có nhiều lời mời thì gửi **lần lượt
từng cái**, cái sau chỉ gửi khi cái trước đã được trả lời (`ldef:set`/`ldef:no`). Mọi lúc chỉ một bộ lựa chọn
đang mở. Áp dụng như nhau ở Telegram và qua cầu.

**M6 Bot = web.** Một bộ hàm M1–M5 cho cả hai bề mặt.
- Web: `GET /api/listing-defaults` → `{"fields": [{"field", "label", "value" | null, "choices":
  [{"value", "label"}]}]}` đúng thứ tự `FIELDS`; `PUT /api/listing-defaults` thân `{"field", "value"}`
  (`value: null` = bỏ mặc định) → `{"ok": true}` hoặc 400 `{"error": "bad_field", "field", "reason"}`.
  Chủ = người gọi (initData), không nhận `broker_id` từ thân.
- Bot: lệnh `/macdinh` liệt kê bốn trường + giá trị hiện tại, chạm trường → các lựa chọn → lưu bằng
  `ldef:set:<field>:<value>`; có lựa chọn "Bỏ mặc định" (`ldef:clear:<field>`).
- Test đối chiếu: đặt bằng bot đọc thấy ở web và ngược lại.

**M8 Hỏi từng trường khi phiên cầu mở.** Đo 23/11 (tin RID một căn, bấm "1. Đúng rồi, lưu tin" qua cầu):
bot lưu nháp rồi gửi "Căn còn thiếu: quận/khu vực, số phòng tắm, ngày trống, thời hạn thuê tối thiểu,
tiền cọc, chính sách thú cưng. Mở form bổ sung: <link mini app>" — vì luật hiện tại chỉ hỏi bằng nút khi
thiếu **đúng một** trường, thiếu ≥ 2 thì đưa link form. Qua cầu, link đó bắt môi giới sang Telegram.
Luật mới: khi phiên cầu của môi giới đang mở, thiếu ≥ 1 trường thì bot hỏi **lần lượt từng trường** bằng
chuỗi câu hỏi sẵn có (`_ask_missing(..., remaining=...)`, cùng bàn phím, cùng thứ tự `REQUIRED_LISTING_FIELDS`),
không gửi link form. Ngoài phiên cầu (forward Telegram thường) giữ nguyên link form. Ảnh thiếu vẫn là câu
xin ảnh (môi giới gửi ảnh trong Zalo/WA).

**M7 Màn mini app (lượt 3).** Cài đặt v3 thêm nhóm "Mặc định khi đăng căn" (bốn dòng, chạm mở bảng chọn).
Màn mới → mẫu 390px Khanh duyệt trước khi code (luật `CLAUDE.md`). Lượt 2 chỉ làm API.
Ngoài phạm vi lượt 2: form Đăng căn F1 điền sẵn mặc định (đề xuất làm cùng lượt 3).

## 4. Lượt 2 — chờ gom thông minh (Khanh chọn 23/11)

Hiện cầu đóng một đợt sau **15 s im lặng** (trần 180 s), nên môi giới chờ ≥ 15 s mới thấy thẻ.
Ở Telegram, tin forward đi chung ảnh + chú thích trong một tin nên không có ca tách; ca "ảnh trước, chữ
sau 8 s" ở Telegram đã có nút ghép một chạm (`paste:merge:`, test fwdfix
`test_late_text_gets_a_one_tap_join_with_kept_photos`) — là thiết kế, không phải lỗi im lặng. Qua cầu,
nút đó tự thành lựa chọn đánh số nhờ lượt 1.

**G1** Bộ gom (`whatsapp_bridge/batch.py` và `zalo_bridge/batch.js`, lớp `Batcher`) thêm tham số
`quick_close` (Python) / `quickClose` (JS), mặc định 3,0 s: đợt đã có **≥ 1 ảnh và chữ đọc ra giá**
(`parsed` có `price_vnd`) thì đóng sau `quick_close` giây im lặng, lý do `"complete"`. Đợt chỉ có ảnh hoặc
chỉ có chữ vẫn chờ `silence` (15 s). Trần 180 s và các luật tách/LƯU/HUỶ giữ nguyên. Hai cầu cho cùng kết
quả trên cùng chuỗi sự kiện.

28/11 Khanh: 8 s cho đợt mời (mặc định `quick_close` = 8,0 thay 3,0); chỉnh lại sau khi có log gap thật.

Chưa đo: khoảng cách thật giữa ảnh và chữ khi môi giới gửi trên Zalo. Đo trên nick phụ của Khanh trước
khi chốt 3 s (ghi số vào mục này).

## 5. Lượt 2 — bản sao Telegram im lặng

**S1** Khi phiên cầu của môi giới đang mở, mọi tin bot gửi tới chat Telegram của môi giới đó mang
`disable_notification=True`. Làm ở cùng chỗ chặn của lượt 1, không rải ở từng handler. Hết phiên thì gửi
có chuông như cũ.

## 6. Thử máy thật

Chỉ trên nick phụ của Khanh, chỉ sau khi Khanh nói OK. Không nhắn môi giới thật. Đo: thời gian từ lúc gửi
tin cuối tới lúc thấy thẻ trên Zalo/WA; khoảng cách ảnh–chữ (G1).

## 7. Sau (chưa làm) — link form ký một lần (Khanh chọn "A rồi B sau", 23/11)
Lượt này làm M8 (hỏi từng trường bằng số trong Zalo/WA). Lượt riêng sau, phải qua cổng bảo mật trước prod:
máy chủ ký mã {môi giới, căn, hạn 30 phút}; `_auth` (webapp/server.py) thêm nhánh chỉ cho xem/sửa đúng căn đó,
chủ căn vẫn kiểm ở máy chủ; chỉ tính "đã dùng" ở lần lưu (Zalo/WA tự mở link làm ảnh xem trước);
platform.js thêm chế độ "link"; màn sửa chạy ngoài Telegram. Lệch chữ luật A.5 (cách đăng nhập thứ hai) —
Khanh đã đồng ý hướng, chi tiết duyệt lại khi đặc tả lượt đó. Test tối thiểu: hết hạn, căn khác, môi giới khác,
lần mở xem trước không tiêu mã, thu hồi.
