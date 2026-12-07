# Căn tài trợ trả bằng credit mua trước — nghiên cứu và đề xuất (07/12/2026)

Chỉ là đề xuất, chưa có dòng code nào. Đo trên nhánh `claude/sponsored-credit-research-195b01` (gốc `d393652c`).
Nhãn: **[XM]** đã xác minh (đọc code / đếm / đọc nguồn) · **[TBC]** thiếu bằng chứng · **[CK]** chưa ai kiểm.

---

## 0. Trả lời ngắn

> **Khanh đã quyết 07/12 (popup, mục 9) — các chỗ dưới đây ghi «đề xuất» mà khác mục 9 thì mục 9 thắng:** bán
> chuyển khoản trong bot ngay; 1 credit = 1 căn gửi = **5.000 ₫** (đổi từ 2.000 ₫, mục 12); không hết hạn; trừ lúc gửi, hoàn nếu khách
> chưa thấy; căn tài trợ chốt vẫn tính 30%; **không** bắt buộc chi phí hằng tháng; tối đa **3 căn tài trợ mỗi
> yêu cầu, trong một mục riêng** «Căn tài trợ» (không trộn vào 10 căn).
>
> **Khanh bổ sung 07/12 (mục 10) — thay luật trừ/hoàn:** có công tắc bật/tắt căn tài trợ trong Quản trị; credit chỉ bị
> **trừ khi ghi được là khách đã mở căn** (lúc gửi chỉ giữ chỗ 1 credit).

1. **Ba điều cần biết trước khi làm** (thách thức chính đề bài):
   - **Telegram coi credit đẩy tin là hàng số.** Apple 3.1.3(g) ghi đích danh: mua quảng cáo hiện trong chính app
     (ví dụ «boosts» bài đăng) «must use in-app purchase» [XM, developer.apple.com/app-store/review/guidelines].
     Telegram mượn luật Apple/Google và buộc hàng số trong bot/mini app trả bằng Stars (nghiên cứu Stars 04/12,
     commit `6cdb6e62`, mục 0–2) [XM theo chuỗi]. Nghĩa là: **bán credit bằng chuyển khoản trong bot là đúng loại bị
     cấm**, giống Premium. Khanh 04/12 đã chọn giữ chuyển khoản cho Premium tới khi bị flag; credit sẽ là thứ hai
     cùng rủi ro, và rõ hơn Premium vì Apple nêu đích danh «boosts».
   - **Bán credit trả trước khi chưa có pháp nhân là rủi ro pháp lý chưa đo được.** NĐ 52/2024 định nghĩa tiền điện
     tử là giá trị VNĐ trả trước lưu trên phương tiện điện tử [XM qua bài tóm tắt]; chưa tìm thấy điều khoản loại trừ
     cho credit chỉ dùng mua dịch vụ của chính nhà cung cấp [TBC]. Câu Q2 cho luật sư (04/12) còn mở.
   - **Chưa biết có đủ ca «vòng đã đầy» để bán.** Vòng 5 MG chỉ đầy khi ≥5 MG cùng gửi. DB Windows: 12 yêu cầu,
     `match_waitlist` 0 dòng [XM, dữ liệu thử]; staging chưa đo [CK]. Thêm nữa, OFFERBAL (duyệt 07/12) **tự mở vòng
     mới miễn phí** khi khách có < 5 căn sau 2 giờ — nên MG chỉ cần trả tiền khi khách **đã có đủ căn**. Giá trị
     của chỗ tài trợ phụ thuộc vào số ca này.
2. **Đề xuất:** làm theo hai giai đoạn.
   - **Giai đoạn 0 (đợt thử, không có tiền):** credit **tặng** (ví dụ 5 credit/MG thử), đủ luồng gửi + nhãn + trần +
     hoàn + sổ cái, nhưng **không có màn mua**. Đo: số ca vòng đầy, tỉ lệ MG dùng credit, tỉ lệ khách mở/quan tâm
     căn tài trợ so với căn thường.
   - **Giai đoạn 1 (bán):** chỉ sau khi có pháp nhân + luật sư trả lời câu ví điện tử, và chọn đường thu: web
     truenest.vn (ngoài Telegram) hoặc Stars trong bot. Bán qua Stars thì credit **không được hết hạn** (Apple 3.1.1
     «may not expire» [XM]).
3. **Tính phí:** trừ 1 credit lúc gửi (giữ quyết định 14/11 «không tính tiền thì MG mua bừa»); hoàn tự động khi khách
   chưa bao giờ thấy căn (yêu cầu đóng / khách tắt tài trợ / căn bị cổng chặn trước khi báo khách) và khi khách
   không mở trang đề xuất lần nào trong 7 ngày.
4. **Phía khách:** chỉ khách đã bật «nhận căn tài trợ» (mặc định Không); tối đa 2 căn tài trợ mỗi yêu cầu; nằm trong
   10 căn, nhãn «Tài trợ», **không vào 3 vị trí đầu**, không tính vào con số «5 căn» của luật tự mở thêm.
5. **Căn đủ điều kiện:** xem mục 3 (bảng trường + tỉ lệ đầy đủ đo trên dữ liệu thật).

---

## 1. Hiện trạng code (đo)

| Điều | Ở đâu | Nhãn |
|---|---|---|
| Căn tài trợ chưa có code (grep `sponsor`/`tài trợ` trong `db renter webapp core account` = 0 tệp) | đặc tả consent 07/12 dòng 20 | [XM] |
| Chỗ bị chiếm lúc MG bấm gửi; vòng đầy → trả `full` + ghi `match_waitlist` | `db/match.py:1388-1464` `hold_slot`, `:1467` `take_slot_on_submit` | [XM] |
| Cửa gửi cũng chặn `full` | `db/match.py:1478-1500` `propose_refusal` | [XM] |
| Trần 5 căn mỗi MG | `db/match.py:941` `PROPOSE_MAX_LISTINGS = 5` | [XM] |
| Trần 5 MG mỗi vòng, cài đặt `LEAD_BROKERS_PER_ROUND` | `db/settings.py:175`, `db/lead_priority.py:25` | [XM] |
| Premium đi trước Free (báo trước N giây) | `db/lead_priority.py:28-51` | [XM] |
| Căn quá 60 ngày chưa xác nhận là «stale», bị chặn gửi | `db/matching.py:41,457` | [XM] |
| Giá bị nghi (>3× hoặc <⅓ giá vùng) | `db/unit_pick.py:65-99` `price_info` | [XM] |
| Trang đề xuất khách xếp theo điểm hợp, MG nợ phí / ngoài nhóm thử bị loại khỏi trang | `renter/renter_offers.py:494-500, 599-607` | [XM] |
| Mua Premium: bot hiện tài khoản + «Tôi đã chuyển khoản» → admin `/approve` | `account/feat_premium.py:229-345` | [XM] |
| Công tắc «Chế độ an toàn thanh toán» ẩn giá + cách trả trên bot/mini app | `db/gate.py:21`, `db/paysafe_text.py` | [XM] |
| Bill nợ phí: màn `/v3/pay` tải 1 ảnh → bot ops duyệt | `account/feat_payment.py`, memory DEBTGATE 01/12 | [XM] |
| Chưa có sổ cái credit nào (`upgrade_credit_days` chỉ là quy đổi ngày gói) | `db/brokers.py:281` | [XM] |
| Chính sách quyền riêng tư đã có mục đồng ý riêng «nhận căn tài trợ (người thuê)» | `docs/legal/current/privacy.vi.md:99-100` | [XM] |
| Đặc tả đồng ý khách: `renter_consent` doc=`sponsored`, mặc định Không, tắt bất cứ lúc nào | `renter-consent-dac-ta-07-12.md` mục 1.5 | [XM] |

Quyết định cũ còn hiệu lực (memory 13–14/11): hỏi khách **một lần** lúc tạo yêu cầu; MG trả **lúc mua**; chỉ hoàn nếu
yêu cầu đóng trước khi gửi; căn vào thẳng đề xuất có nhãn. Đề xuất cũ chưa chốt: trần 1 chỗ/yêu cầu rồi tăng 2; mỗi MG
1 chỗ/yêu cầu; MG bị khách bỏ qua quá nửa thì tạm khoá.

---

## 2. Luồng

### 2.1 Luồng môi giới
1. **Có credit:** giai đoạn 0 admin tặng (lệnh bot ops hoặc Quản trị › Môi giới); giai đoạn 1 mua (mục 4.1).
   Số dư hiện ở Hồ sơ mini app, dòng «Credit tài trợ: N».
2. **Gặp yêu cầu đã đủ:** chỗ duy nhất MG thấy «đã đủ» là câu trả lời `full` của `hold_slot`/`propose_refusal` và
   tin «đã đủ» (`db/renter_scan.py:449-505`). Thêm vào **đúng những chỗ đó**, chỉ khi cả bốn đúng:
   khách đã bật nhận tài trợ; yêu cầu chưa đủ trần tài trợ (2); MG chưa gửi căn tài trợ cho yêu cầu này;
   MG có ít nhất một căn đủ điều kiện (mục 3) và điểm hợp ≥ ngưỡng. Khi đó câu «đã đủ» thêm nút
   **SC1 «Gửi căn tài trợ (1 credit)»**. Không có credit: nút vẫn hiện, mở màn báo số dư 0 (giai đoạn 0: «Hết credit
   thử»; giai đoạn 1: theo luật thanh toán đang bật, xem 4.1).
3. **Chọn căn:** nút mở mini app, màn chọn gửi sẵn có (`pages-xbroker.js`) ở chế độ «tài trợ»: chỉ hiện căn đủ điều
   kiện, chọn **một** căn. Nút đáy «Gửi căn tài trợ». `showConfirm` «Trừ 1 credit, còn N−1. Gửi?».
4. **Trừ credit:** một giao dịch `BEGIN IMMEDIATE`: kiểm lại 4 điều kiện + số dư → ghi dòng `spend` vào sổ cái
   → ghi đề xuất tài trợ. Hai bấm cùng lúc không trừ hai lần (khoá theo `(request_id, broker_id)` duy nhất).
5. **Báo cáo:** tin kết quả cho MG khi khách xem / quan tâm / đặt lịch (dùng sự kiện sẵn có của căn thường); khi hoàn
   credit thì báo một câu (SC6).

### 2.2 Luồng khách
1. Lúc tạo yêu cầu: câu hỏi Có/Không riêng (đặc tả consent 1.5), mặc định Không. Khách «Không» thì không có gì
   thay đổi và MG không thấy nút SC1.
2. Trang đề xuất (10 căn của OFFERBAL): căn tài trợ **xếp theo điểm hợp như căn thường nhưng không lên trên vị trí
   4** (ba vị trí đầu luôn là căn tự nhiên nếu có ≥ 3 căn tự nhiên). Nhãn **SR1 «Tài trợ»** trên dòng và trên chi
   tiết căn. Màn so sánh: nhãn ở đầu cột.
3. **Trần:** tối đa 2 căn tài trợ mỗi yêu cầu (cài đặt `SPONSOR_MAX_PER_REQUEST`, thử 1 trước nếu Khanh muốn chặt).
4. **Không tính vào «5 căn» của luật tự mở thêm OFFERBAL** — nếu tính, MG trả tiền sẽ chặn khách nhận thêm MG
   miễn phí; tức là tiền mua chỗ của khách.
5. **Căn trùng:** căn đã có trong trang khách (cùng nhóm cùng căn của OFFERBAL 2.2) thì không gửi tài trợ được
   (không trừ credit, câu SC4). Căn tài trợ không bao giờ là «bản hiện» thay bản tự nhiên rẻ hơn.
6. **Tắt tài trợ:** Riêng tư & hồ sơ → tắt. Căn tài trợ khách chưa liên hệ rời trang ngay; MG được hoàn nếu khách
   chưa mở trang kể từ lúc căn tới (luật hoàn 2.3).
7. Tin bot cho khách không tách riêng: căn tài trợ đi vào tin «có N căn mới» theo nhịp sẵn có (15 phút / 180 phút).

### 2.3 Tính phí và hoàn

| Phương án | Ưu | Nhược | Nhãn |
|---|---|---|---|
| **A. Trừ lúc gửi + hoàn khi khách không thấy** (khuyên) | Khớp quyết định 14/11; MG không gửi bừa; không cần đo lượt xem từng căn | MG trả cả khi khách xem mà không thích | đề xuất |
| B. Trừ lúc khách mở chi tiết căn | Gần CPM/CPC | Cần ghi lượt xem từng căn (hiện trang đề xuất **không ghi lượt xem từng căn** [CK]); khách mở nhầm vẫn tính; MG gửi bừa vì không mất gì | — |
| C. Trừ lúc khách quan tâm / đặt lịch | MG thích nhất | Gần như thành phí lead, chồng lên phí 30%; MG không chịu rủi ro nên spam | — |

**Hoàn tự động (phương án A)**, job trong `renter_tick` (30 s), mỗi lần hoàn là một dòng `refund` có lý do:
- yêu cầu đóng / hết hạn / khách đã chọn **trước khi** tin báo khách có căn này được gửi;
- khách tắt tài trợ trước khi mở trang lần nào kể từ lúc căn tới;
- căn bị gỡ vì cổng (MG bị khoá, nợ quá hạn, rời nhóm thử) trước khi khách thấy;
- **khách không mở trang đề xuất lần nào trong 7 ngày** sau khi căn tới (cần ghi mốc «lần mở trang cuối» của yêu cầu
  — [CK] chưa đo có cột này chưa).
Không hoàn: khách đã mở trang; MG tự báo căn đã thuê; khách bỏ qua căn.

### 2.4 Giá (cho giai đoạn 1; giai đoạn 0 không có giá)

Nguồn so sánh (đọc 07/12):
- Nhà Tốt: tin thường 2.000 ₫/ngày (7 ngày 14.000 ₫; 30 ngày 60.000 ₫) [XM, chotot.com/kinh-nghiem/?p=61105];
  giá «Tin ưu tiên»/«Đẩy tin» tuỳ chuyên mục, không có số công khai [XM là không nêu số]; Đồng Tốt hạn dùng/hoàn
  [CK].
- Muaban.net: tin từ 3.000 ₫/tin/ngày, gói từ 1.000 ₫/tin/ngày, nạp tiền thưởng tới 15%, giá gồm VAT
  [XM phần trích, muaban.net/wiki/bang-gia-dich-vu-dang-tin-tren-muaban-net].
- Batdongsan.com.vn: không tìm được bảng giá 2025–26 chính thức [TBC].
- Facebook ở VN: số của blog agency mâu thuẫn (CPM 3.500 ₫ tới ~260.000 ₫) [TBC].

Khác biệt bản chất: các trang trên bán **lượt hiện trong danh sách chung** (nhiều người xem, ít ai đang cần); một
credit TrueNest là **một căn đặt trước mặt một khách đang tìm đúng loại căn đó**. So đúng hơn là giá trị kỳ vọng:

`giá trị 1 lần gửi ≈ tỉ lệ chốt × hoa hồng MG × (1 − 30%)`

Ví dụ minh hoạ (mọi số [TBC], chưa đo): hoa hồng 4 triệu, tỉ lệ chốt căn tài trợ 2% → 56.000 ₫. Đề xuất giá
**20.000 ₫/credit**, gói 10 credit 180.000 ₫ (≈ giá Premium 149.000 ₫ + 20%), để MG còn lời ở tỉ lệ chốt ≥ 1%.
**Giá này chỉ là điểm bắt đầu;** giai đoạn 0 phải đo tỉ lệ khách quan tâm/đặt lịch căn tài trợ rồi mới chốt.

---

## 3. Căn «đầy đủ thông tin» — trường bắt buộc

### 3.1 Code đã có gì [XM]
- Căn nằm ở bảng `tg_listings`; trường nghiệp vụ trong cột JSON `parsed`; ảnh là cột JSON `photos`, đếm bằng
  `media/listing_photos.py:147 photo_count`. Hạn xác nhận còn trống: cột `confirmed_at`.
- Đã có danh sách bắt buộc lúc đăng: `db/listing_rules.py:577 REQUIRED_LISTING_FIELDS` = giá, số điện thoại, quận,
  ảnh ≥ 1, phòng ngủ, WC, loại nhà, nội thất, ngày trống, thời hạn tối thiểu, cọc (tính bằng **tháng**), thú cưng;
  kiểm ở `critical_missing_fields` (`:683`) / `missing_required_fields` (`:655`). **Không** có diện tích, điện, nước,
  phí quản lý, tiện ích, mô tả.
- Có sẵn điểm chất lượng `core/schema.py:256 quality_score` (diện tích 6 điểm, «nên 3 ảnh», điện + nước, phí quản
  lý chỉ với căn hộ) — dùng lại được cho câu SC5 «còn thiếu …».
- Không có trường internet.

### 3.2 Tỉ lệ đầy đủ đo được
`broker_bot.db` Windows, 320 căn đang đăng, **2 MG, dữ liệu thử — không đại diện MG thật** [XM số, TBC tính đại diện]:

| Trường | Có | Trường | Có |
|---|---|---|---|
| ảnh ≥ 3 | 93,1% | diện tích | **32,2%** |
| giá, quận, loại nhà | 100% (cổng đăng bắt buộc) | điện / nước | **4,1% / 4,1%** |
| phòng ngủ / WC | 100% / 98,1% | phí quản lý | **0,6%** |
| nội thất | 97,8% | tiện ích | 3,8% |
| thời hạn tối thiểu / cọc | 96,6% / 96,6% | phường / đường | 48,1% / 67,2% |
| ngày trống | 97,2% | toạ độ bản đồ | 1,2% |

Bộ gộp: **A** (ảnh ≥ 3 + giá + quận + phòng ngủ + diện tích) = 89/320 = **27,8%**; **B** = A + cọc + thời hạn =
87 = **27,2%**; **C** = B + ít nhất một trong điện/nước/phí quản lý = 3 = **0,9%** [XM, đã chia lại].
Nút thắt là **diện tích** và **chi phí hằng tháng**, không phải ảnh.
- `seed_rid.db` (291 tin RID mẫu, chưa qua cổng đăng): diện tích 24,4%, cọc 17,5%, thời hạn 10,7%, điện 3,8%,
  phí QL 0%; ảnh 0% vì seed không chép ảnh (không dùng được cho ảnh) [XM]. Bản `rid.db` 12k tin: không tìm thấy tệp [TBC].
- Cọc/thời hạn ~97% có thể do bot đoán điền (113 căn có `guessed_fields`) — chưa kiểm trường nào bị đoán [CK].
- `confirmed_at` trên DB này cũ 23–51 ngày (DB thử bỏ lâu) — không dùng đo «còn hạn» được [XM].
- Staging/prod chưa đo [CK]; phải đo lại trước khi chốt ngưỡng.

### 3.3 Đề xuất điều kiện căn tài trợ
1. Đạt `REQUIRED_LISTING_FIELDS` (như lúc đăng) — sẵn có.
2. Ảnh ≥ 3.
3. Diện tích.
4. Xác nhận còn trống ≤ 14 ngày (căn thường cho tới 60 ngày; căn trả tiền phải tươi hơn).
5. Giá không bị nghi (`price_info`), không «gần đúng»/vượt ngân sách/thiếu phòng, điểm hợp ≥ 60.
6. **Chi phí hằng tháng (điện, nước; phí quản lý nếu là căn hộ)** — *câu hỏi cho Khanh*: bắt buộc thì chỉ ~1% căn
   hiện đạt, nhưng đây đúng là thông tin khách cần và MG sẽ bổ sung khi muốn tài trợ (SC5 chỉ đúng trường thiếu);
   không bắt buộc thì ~27% căn đạt ngay.

Đề xuất của tôi: **bắt buộc 1–5, chi phí hằng tháng bắt buộc ít nhất điện + nước** — tiền credit là động lực để MG
điền trường mà hiện gần như không ai điền; cổng chỉ chặn căn, không chặn MG. Rủi ro: giai đoạn 0 ít căn đủ điều kiện
→ đo được ít. Gỡ: bật giai đoạn 0 với 1–5, ghi số căn trượt vì điều 6, rồi mới bật điều 6.

---

## 4. Mua credit, sổ cái, quan hệ với gói và phí

### 4.1 Cách nạp (giai đoạn 1)
| Đường | Luật Telegram | Việc code | Khuyên |
|---|---|---|---|
| Chuyển khoản trong bot + bill + bot ops duyệt (như Premium) | Đúng loại bị cấm (3.1.3(g) «boosts») [XM theo chuỗi] | Ít: dùng lại `/v3/pay`, bot ops | Chỉ nếu Khanh chấp nhận cùng rủi ro Premium; phải nằm sau công tắc PAYSAFE |
| **Web truenest.vn (ngoài Telegram), bot chỉ hiện số dư** | Telegram không có câu nào cho/cấm kiểu «chỉ để dùng» [TBC]; Google cho phép kiểu này | Vừa: trang nạp trên web + đăng nhập bằng mã tài khoản | **Khuyên** khi có pháp nhân |
| Stars trong bot | Đúng luật | Vừa–nhiều; Telegram + Apple ăn phí; credit không được hết hạn | Khi web chưa sẵn |

Bill nạp credit: theo Q1 pháp lý 04/12 **không qua AI**, chỉ tới admin. Đối chiếu nội dung chuyển khoản = mã tài khoản.

### 4.2 Sổ cái credit — chỉ thêm dòng
Bảng mới `sponsor_credit_ledger(id, broker_id, delta INTEGER, kind CHECK(kind IN ('grant','topup','spend','refund',
'expire','adjust')), ref TEXT, actor TEXT, note TEXT, created_at REAL)`; trigger cấm UPDATE/DELETE (cùng kiểu
`renter_consent`). Số dư = `SUM(delta)`; mọi lần trừ trong `BEGIN IMMEDIATE`, kiểm số dư ≥ 1 trong khoá.
`spend` có `ref` = `request_id:listing_id` duy nhất; `refund` trỏ về đúng `spend` (UNIQUE) → không hoàn hai lần.
Lưu 5 năm như giao dịch/phí (Q4 04/12).

### 4.3 Hạn dùng, hoàn tiền
- Credit tặng: hết hạn sau 90 ngày (dòng `expire`), để số dư thử không treo mãi.
- Credit mua: **không hết hạn** (bắt buộc nếu bán qua Stars; đơn giản nhất cho mọi đường). Không đổi ra tiền, trừ khi
  TrueNest ngừng tính năng thì hoàn phần chưa dùng. Trừ credit tặng trước, credit mua sau.

### 4.4 Với phí 30%, Premium, chế độ thử
- **Phí 30%:** căn tài trợ chốt **vẫn tính 30%** như mọi khách TrueNest (Điều khoản 01/12: «Giao dịch = mọi căn»,
  khách tìm đến MG qua hệ thống TrueNest). Credit trả cho việc được hiện, không trả cho khách. Phương án khác: trừ
  giá credit vào phí 30% khi chốt — dễ hiểu với MG nhưng phức tạp sổ sách.
- **Premium:** không tặng credit hằng tháng lúc đầu (giữ hai sản phẩm riêng, đo riêng); xét lại sau giai đoạn 0.
  Ưu tiên Premium (đi trước Free vài giây) không áp cho chỗ tài trợ: ai đủ điều kiện bấm trước thì được.
- **MG nợ phí quá hạn:** không gửi tài trợ được (cùng cổng `is_fee_blocked_for_request`), không trừ credit.
- **Chế độ thử (`PILOT_MODE`):** chính là giai đoạn 0: credit tặng, không bán.
- **«Môi giới sáng lập» (hứa 06/12):** không liên quan trực tiếp; nếu muốn có thể tặng thêm credit — chưa đề xuất.

---

## 5. Pháp lý VN

| Câu hỏi | Biết gì | Nhãn |
|---|---|---|
| Credit trả trước có phải ví điện tử / tiền điện tử? | NĐ 52/2024 Điều 3: tiền điện tử = giá trị VNĐ khách trả trước lưu trên phương tiện điện tử, hình thức ví và thẻ trả trước. Không tìm được điều khoản loại trừ credit chỉ dùng cho dịch vụ của chính bên bán (toàn văn bị chặn khi đọc) | [TBC] — hỏi luật sư |
| Hoá đơn | NĐ 70/2025 sửa NĐ 123/2020: dịch vụ lập hoá đơn khi hoàn thành, hoặc khi thu tiền nếu thu trước; chưa thấy quy định riêng cho điểm/thẻ trả trước | [TBC] |
| Thuế người chưa đăng ký kinh doanh | Luật 149/2025 nâng ngưỡng miễn GTGT hộ/cá nhân lên 500 triệu/năm từ 01/01/2026 [XM, EY]; có nguồn nói 1 tỷ từ 04/2026 [TBC] | [TBC] |
| TMĐT | Luật TMĐT 122/2025 hiệu lực 01/07/2026 [XM]; nghĩa vụ đăng ký của nền tảng kiểu này chưa xác định | [CK] |
| Luật KDBĐS 2023 | Điều 6 công khai thông tin BĐS chủ yếu cho doanh nghiệp; chưa thấy luật riêng cho tin cho thuê do môi giới đăng trên nền tảng | [CK] |
| Luật Telegram/Apple | 3.1.3(g): mua «boosts» hiện trong cùng app phải IAP; 3.1.1: credit IAP không được hết hạn. Meta áp phí Apple lên «boost» từ 02/2024, mua trên web thì tránh được [XM, apple.com, techcrunch.com 15/02/2024] | [XM] |

**Kết luận:** trước pháp nhân + luật sư, **không thu tiền cho credit**. Thêm ba câu cho danh sách luật sư: (1) credit
chỉ dùng trong TrueNest, không rút, có thuộc NĐ 52/2024 không; (2) hoá đơn lúc nạp hay lúc dùng; (3) quảng cáo tin
cho thuê trên nền tảng có yêu cầu thông tin bắt buộc nào.

---

## 6. Chống lạm dụng

| Rủi ro | Chặn |
|---|---|
| Spam căn tài trợ | 1 căn/MG/yêu cầu; 2 căn/yêu cầu; MG ≤ 20 lần gửi tài trợ/ngày (cài đặt); trừ credit trước |
| Căn kém chất lượng | cổng đầy đủ (mục 3); điểm hợp ≥ 60 (cao hơn ngưỡng lead 40); không stale (≤ 60 ngày xác nhận); giá không bị nghi; không trùng căn khách đã có |
| Căn lệch nhu cầu (khác quận, vượt ngân sách) | không cho căn «gần đúng», vượt ngân sách hay thiếu phòng (`over_budget`/`bedrooms_miss`/`near`) |
| Khách bị làm phiền | chỉ khách bật; tắt bất cứ lúc nào; không có tin riêng cho căn tài trợ; không lên 3 vị trí đầu |
| MG bị khách bỏ qua nhiều | ≥ 10 lần gửi tài trợ trong 30 ngày mà > 50% bị khách bỏ qua → tạm khoá gửi tài trợ 7 ngày (credit giữ nguyên), bot ops nhận tín hiệu |
| MG nợ phí / ngoài nhóm thử / bị khoá | dùng chung cổng sẵn có, không trừ credit |
| Hai MG tranh chỗ tài trợ cuối | `BEGIN IMMEDIATE`, người sau nhận SC3, không trừ |
| Admin tặng nhầm | dòng `adjust` âm có ghi người làm; không sửa dòng cũ |

---

## 7. Ước công, cổng kiểm, thứ tự

Phải làm **sau** OFFERBAL (cả 2.1–2.3) và cổng đồng ý khách (`renter_consent`) vào main — căn tài trợ chèn vào danh
sách 10 căn và cần bản ghi `sponsored`.

| Phần | Việc | Ước (lượt Codex, chưa đo) |
|---|---|---|
| P1 | `db/sponsor_credit.py`: sổ cái, số dư, trừ/hoàn nguyên tử, tặng/điều chỉnh của admin | 1 |
| P2 | Hàm điều kiện căn (mục 3) dùng chung bot = web | 1 |
| P3 | Câu hỏi đồng ý tài trợ lúc tạo yêu cầu + tắt ở Riêng tư & hồ sơ (5 thứ tiếng) | 1 |
| P4 | Cửa MG: nút SC1 ở câu/tin «đã đủ», màn chọn căn chế độ tài trợ, xác nhận, trừ | 1–2 |
| P5 | Trang khách: chèn, nhãn, vị trí ≥ 4, trần, không tính vào «5 căn», trùng căn | 1 |
| P6 | Job hoàn + mốc «lần mở trang cuối» | 1 |
| P7 | Quản trị: cài đặt trần/ngưỡng, tặng credit, tín hiệu bot ops | 1 |
| P8 (giai đoạn 1) | Nạp credit (web hoặc Stars) | 2–3, sau pháp nhân |

Giai đoạn 0 = P1–P7, khoảng 7–8 lượt. Mẫu màn 390px (nút SC1, màn chọn căn tài trợ, dòng có nhãn, Hồ sơ có số dư)
cho Khanh duyệt **trước** P4/P5.

Test chấp nhận (Opus viết, Codex không tự viết):
1. Khách không bật tài trợ → MG không thấy SC1, API gửi tài trợ trả 403, số dư không đổi.
2. Vòng đầy + khách bật + MG có căn đủ điều kiện → gửi được, số dư −1, đúng 1 dòng `spend`.
3. Hai yêu cầu gửi song song cùng `(request, broker)` → 1 `spend`.
4. Căn thiếu một trường bắt buộc → không hiện trong màn chọn; API từ chối, không trừ.
5. Trần 2: MG thứ ba nhận SC3, không trừ.
6. Trang khách: căn tài trợ có điểm cao nhất vẫn ở vị trí ≥ 4; có nhãn; `offer_stats` «5 căn» không đếm nó.
7. Hoàn: yêu cầu đóng trước tin báo → 1 `refund`; khách mở trang rồi đóng → không hoàn; chạy job hai lần → vẫn 1.
8. Sổ cái: UPDATE/DELETE bị trigger chặn.
9. Bot = web: cùng hàm điều kiện, cùng câu.
10. Cổng giao diện CLAUDE.md (bốn trạng thái, 390px, không hex ngoài tokens, ≤ 2 chạm, máy thật).

---

## 8. Câu chữ mới — CHỜ DUYỆT (nguyên văn)

| Mã | Ở đâu | vi |
|---|---|---|
| SC1 | nút dưới câu «đã đủ» cho MG | Gửi căn tài trợ ({giá} ₫) |
| SC2 | xác nhận trước khi trừ | Gửi căn này cho khách dưới dạng căn tài trợ? Trừ 1 credit ({giá} ₫), còn {n} credit. |
| SC3 | hết chỗ tài trợ | Yêu cầu này đã đủ căn tài trợ rồi ạ. Credit của {đại từ} vẫn giữ nguyên. |
| SC4 | căn khách đã có | Khách đã có căn này trong danh sách nên không cần gửi tài trợ. Credit vẫn giữ nguyên. |
| SC5 | căn thiếu thông tin | Căn này còn thiếu {trường} nên chưa gửi tài trợ được. Bổ sung xong là gửi được ngay. |
| SC6 | hoàn credit | Em đã hoàn 1 credit: khách chưa xem căn tài trợ {tên căn}. Số dư: {n}. |
| SC7 | hết credit | {Đại từ} đã hết credit tài trợ. Nạp thêm để gửi căn này. (ẩn vế sau khi PAYSAFE bật) |
| SC9 | màn nạp | Nạp credit tài trợ: 1 credit = gửi 1 căn tài trợ = {giá} ₫. Credit không hết hạn. |
| SC10 | bot ops | 💳 Yêu cầu nạp credit: {MG} · {số tiền} ₫ = {n} credit. |
| SC11 | sau khi duyệt | Đã cộng {n} credit tài trợ. Số dư: {tổng}. |
| SR4 | tiêu đề mục riêng trang khách | Căn tài trợ |
| SC8 | Hồ sơ mini app | Credit tài trợ: {n} |
| SR1 | nhãn trên trang khách (5 thứ tiếng) | Tài trợ |
| SR2 | câu hỏi khách lúc tạo yêu cầu | Bạn có muốn nhận thêm căn tài trợ không? Căn tài trợ có nhãn riêng, vẫn hợp nhu cầu của bạn, và không thay các căn đề xuất thường. Bạn tắt được bất cứ lúc nào. |
| SR3 | nút | Có, nhận thêm · Không |

en/ru/zh/ko của SR1–SR3 dịch sau khi duyệt bản vi.

---

## 9. Khanh quyết (popup 07/12/2026)

| Câu | Đề xuất | Khanh chọn |
|---|---|---|
| Thu tiền khi chưa có pháp nhân | tặng credit, chưa bán | **Bán chuyển khoản trong bot** (như Premium: bill + bot ops duyệt) |
| Trường bắt buộc | bắt buộc cả điện + nước | **Không bắt buộc chi phí tháng** → điều kiện = mục 3.3 điều 1–5 (~27% căn DB thử đạt) |
| Lúc trừ / hoàn | trừ lúc gửi, hoàn nếu khách chưa thấy | **Như đề xuất** |
| Phí 30% với căn tài trợ chốt | vẫn tính | **Vẫn tính 30%** |
| Giá | 20.000 ₫/credit | **Tính theo căn, 1 căn 2.000 ₫** → sau đổi **5.000 ₫** (mục 12) |
| Hạn dùng | không hết hạn | **Không hết hạn** |
| Trần + vị trí | 2 căn, trong 10 căn, không vào 3 vị trí đầu | **3 căn, một mục riêng cho căn tài trợ** |

### 9.1 Hệ quả cần ghi cho người viết đặc tả
- **Rủi ro đã nói, Khanh chấp nhận:** bán credit bằng chuyển khoản trong bot là đúng loại Telegram cấm (Apple
  3.1.3(g) nêu đích danh «boosts»); NĐ 52/2024 chưa rõ, chưa có pháp nhân. Phải: (a) màn nạp + giá nằm sau công tắc
  PAYSAFE (`db/gate.py:21`) — bật là ẩn hết như Premium; (b) thêm vào sổ tay «khi bị Telegram flag» (nghiên cứu Stars
  mục 11.2) một dòng gỡ màn nạp credit; (c) thêm 3 câu luật sư ở mục 5.
- **Giá 2.000 ₫/căn:** doanh thu nhỏ — ví dụ 100 yêu cầu/tháng × 3 chỗ đầy = 600.000 ₫/tháng (minh hoạ, số yêu cầu
  [TBC]). Mỗi lần nạp tốn một lượt Khanh duyệt bill, nên **đề xuất nạp tối thiểu 50.000 ₫ (25 căn)**, mốc 50k / 100k /
  200k — *chưa hỏi Khanh, cần duyệt cùng câu chữ*. Giá là cài đặt Quản trị (`SPONSOR_PRICE_VND` = 2000).
- **Credit = 1 căn**; MG được gửi bao nhiêu căn tài trợ cho một yêu cầu: đề xuất vẫn 1 căn/MG/yêu cầu để 3 chỗ chia cho
  3 MG — *chưa hỏi*.
- **Mục riêng** thay cho «trộn vào 10 căn, từ vị trí 4»: trang đề xuất có khối «Căn tài trợ» **dưới** danh sách 10 căn
  tự nhiên (đúng ý 13/11 «mục riêng dưới đề xuất»), tối đa 3 dòng cùng kiểu dòng chung, mỗi dòng nhãn «Tài trợ»;
  không tính vào 10 căn, không tính vào «5 căn» của luật tự mở thêm, không vào màn So sánh trừ khi khách tự thêm
  (đề xuất). Khối ẩn khi rỗng. Mẫu 390px cần Khanh duyệt.
- **Bill nạp credit không qua AI** (Q1 04/12), chỉ tới admin qua bot ops; dùng lại màn tải 1 ảnh của `/v3/pay` với loại
  «nạp credit». Khanh duyệt → dòng `topup` trong sổ cái.
- Ước công thêm P8 (nạp trong bot) ~1–2 lượt; tổng ~9–10 lượt, vẫn **sau** OFFERBAL + cổng đồng ý khách.

---

## 10. Bổ sung 07/12: công tắc Quản trị + trừ khi khách mở căn

Lời Khanh: «Bật tắt chế độ gởi căn tài trợ trong trang quản trị, trừ khi track được là khách đã mở căn». Đọc là hai
ý: (1) công tắc bật/tắt; (2) **trừ credit khi** ghi được khách đã mở căn. (Nếu ý Khanh là «trừ khi» = «ngoại trừ khi»
thì báo lại — mục này viết theo cách đọc thứ nhất.)

### 10.1 Ghi được «khách đã mở căn» không? — được, nhưng hiện chưa ghi
- **Chưa có code ghi lượt khách xem từng căn** [XM]: grep `viewed_at/seen_at/opened_at/home_view` trong `db renter
  webapp` chỉ ra cột của phía MG (`match_requests.responses_seen_at`, `brokers.last_seen_at`).
- **Có một cửa máy chủ đúng nghĩa «mở căn»** [XM]: màn chi tiết căn `/offers/:id/home/:key`
  (`webapp/static/v3/pages-r3-offers.js:334`) tải dữ liệu qua `GET /api/renter/offers/{request}/home/{offer}`
  (`webapp/server.py:601` → `webapp/api_renter.py:157 get_offer_home`), đã kiểm người gọi là chủ yêu cầu
  (`renter_rules.owned_request(tg_id, …)`, xác thực bằng `initData`). Grep `/home/` trong `webapp/static/v3` chỉ có
  chỗ mở trang này, không thấy tải trước [XM theo grep].
- **Định nghĩa đề xuất:** «khách đã mở căn» = lần đầu chủ yêu cầu gọi API chi tiết của **chính căn tài trợ đó**. Thấy
  dòng trong mục «Căn tài trợ» mà không chạm vào thì **không tính**. Gọi lại nhiều lần chỉ tính một (khoá duy nhất
  `(request_id, offer_key)`). Admin/tài khoản khác mở → 404 như hiện nay, không tính.
- Ngoài lề: khách bỏ qua căn từ danh sách mà chưa mở → không trừ.

### 10.2 Luật trừ mới (thay mục 2.3 «trừ lúc gửi»)
1. **Lúc MG gửi:** số dư khả dụng phải ≥ 1 → tạo một **chỗ giữ** (bảng `sponsor_holds(request_id, broker_id, listing_id,
   offer_key, held_at, status CHECK(status IN ('held','spent','released')), settled_at)`, UNIQUE `(request_id,
   broker_id)`). Số dư khả dụng = tổng sổ cái − số chỗ đang `held`. Không ghi sổ cái lúc này.
2. **Khách mở căn lần đầu** (10.1): trong một giao dịch, chỗ giữ `held → spent` và ghi đúng một dòng `spend` vào sổ
   cái (`ref` = id chỗ giữ, UNIQUE). Việc ghi không được làm hỏng trang khách: lỗi ghi thì vẫn trả căn, ghi lại lần
   sau.
3. **Nhả chỗ giữ (không trừ)** — job trong `renter_tick`: yêu cầu đóng / hết hạn / khách đã chọn; khách tắt nhận tài
   trợ; căn bị gỡ vì cổng (MG khoá, nợ quá hạn, rời nhóm thử, căn đã thuê); **7 ngày không mở**; Quản trị tắt công
   tắc (10.3). Sổ cái không đổi, chỉ chỗ giữ chuyển `released`.
4. Bỏ dòng `refund` của mục 4.2 cho đường thường (chỉ còn `adjust` của admin).
- **Đổi so với lý do 14/11** («không tính tiền thì MG mua bừa»): MG vẫn phải có số dư mới gửi được, và mỗi yêu cầu
  chỉ 3 chỗ, mỗi MG 1 chỗ, căn phải qua cổng đầy đủ → gửi bừa vẫn bị chặn bởi trần, chỉ không bị phạt tiền. Ai gửi căn
  khách không mở thì giữ một credit trong 7 ngày (đề xuất).
- Khách thấy nhãn «Tài trợ» trước khi mở nên số lần mở là tín hiệu quan tâm thật; đây cũng là số báo cho MG.

### 10.3 Công tắc trong Quản trị
- Cài đặt mới `SPONSOR_ENABLED` (bool, **mặc định TẮT**), nhóm «Tiền & gói» cạnh `PAYMENT_SAFE_MODE`
  (`db/settings.py:106`); đọc ở **một** hàm `db/gate.py sponsor_enabled()`; `showConfirm` khi đổi, như công tắc an toàn
  thanh toán.
- **Tắt:** MG không thấy nút SC1; API gửi tài trợ trả 403; khách **không được hỏi** câu SR2 lúc tạo yêu cầu (câu trả
  lời cũ giữ nguyên trong `renter_consent`); mục «Căn tài trợ» ẩn khỏi trang khách; mọi chỗ giữ `held` nhả ngay
  (không trừ); màn nạp credit ẩn; số dư MG giữ nguyên, Hồ sơ vẫn hiện số dư.
- **Bật lại:** căn đã gửi trước đó **không** hiện lại (chỗ giữ đã nhả); MG gửi mới bình thường.
- Công tắc PAYSAFE bật mà `SPONSOR_ENABLED` bật: vẫn gửi được bằng số dư sẵn có, chỉ ẩn màn nạp và giá.

### 10.4 Đổi ở các mục khác
- Ước công: P6 đổi từ «job hoàn» thành «ghi lượt mở + trừ + job nhả» (~1 lượt, như cũ); P7 thêm công tắc (+0,5).
  Tổng vẫn ~9–10 lượt.
- Test chấp nhận thay số 7 và thêm:
  - chủ yêu cầu mở căn tài trợ → 1 `spend`, chỗ giữ `spent`; mở lần hai → vẫn 1;
  - người khác gọi API → 404, không trừ; khách chỉ tải trang danh sách → không trừ;
  - 7 ngày không mở / yêu cầu đóng → `released`, sổ cái không đổi; job chạy hai lần → không đổi thêm;
  - số dư khả dụng 1, MG có 1 chỗ đang giữ → gửi thêm bị từ chối (SC7);
  - công tắc tắt → SC1 ẩn, API 403, mục tài trợ ẩn, câu SR2 không hỏi, chỗ giữ nhả.
- Câu chữ đổi (CHỜ DUYỆT):

| Mã | vi |
|---|---|
| SC2 (thay) | Gửi căn này cho khách dưới dạng căn tài trợ? Em giữ 1 credit; chỉ trừ khi khách mở xem căn. Số dư khả dụng còn {n}. |
| SC6 (thay) | Khách đã mở xem căn tài trợ {tên căn}, em đã trừ 1 credit. Số dư: {n}. |
| SC12 | Khách chưa mở căn tài trợ {tên căn} sau 7 ngày nên em không trừ credit. Số dư: {n}. |
| SC13 | Hiện TrueNest chưa mở gửi căn tài trợ ạ. (khi MG chạm nút cũ lúc công tắc tắt) |
| SA1 | Quản trị: «Căn tài trợ» — «Bật thì môi giới gửi được căn tài trợ cho khách đã đồng ý nhận; tắt thì ẩn mục tài trợ và không trừ credit của căn chưa được mở.» |

---

## 11. Bổ sung 07/12: ô tích cho khách chọn nhận căn tài trợ (Khanh yêu cầu)

Thay câu hỏi Có/Không (SR2/SR3) bằng **ô tích**, **mặc định trống** (chính sách mục 6: im lặng không phải đồng ý; đặc
tả consent 1.5: mặc định Không). Lưu vào `renter_consent` doc=`sponsored` (thêm dòng mới mỗi lần đổi, dòng mới nhất
thắng), cùng phiên bản + kênh + ngôn ngữ làm bằng chứng. Chỉ hiện khi công tắc `SPONSOR_ENABLED` bật (10.3).

### 11.1 Ô tích đặt ở đâu (đo)
| Chỗ | Code hiện có | Ô tích |
|---|---|---|
| **Thẻ nháp yêu cầu trong bot** (khách xác nhận nhu cầu) | yêu cầu chỉ được tạo ở `renter/renter_rules.py:submit_draft` (`:349-361` → `renter.create_request`), gọi từ nút xác nhận thẻ nháp `renter/feat_renter.py:1869,1882` [XM] | Telegram không có ô tích: thêm **một nút bật/tắt** trên thẻ nháp «☐ Nhận thêm căn tài trợ» ↔ «☑ Nhận thêm căn tài trợ», mặc định ☐, bấm đổi trạng thái tại chỗ (sửa tin), không tạo yêu cầu. Giá trị đi theo nháp và được ghi lúc khách bấm xác nhận |
| **Form sửa nhu cầu trong mini app** `/request/:id` | `webapp/static/v3/pages-r3-request.js:19`, form chung `TrueNestForms` [XM] | ô tích thật (`<input type="checkbox">`) cuối form, cạnh dòng giải thích ngắn + link «Căn tài trợ là gì?» |
| **Riêng tư & hồ sơ** `/me/privacy` | `webapp/static/v3/pages-r3-me.js:142` [XM] | công tắc tắt/bật bất cứ lúc nào (đặc tả consent 1.5) |

- Một lựa chọn **cho mỗi khách**, không theo từng yêu cầu (đơn giản, khớp «tắt bất cứ lúc nào»); ô tích ở thẻ nháp và
  form chỉ là chỗ đổi nhanh cùng một giá trị. *Phương án khác: theo từng yêu cầu — chưa hỏi Khanh.*
- Bỏ tích / tắt: căn tài trợ khách chưa mở rời trang, chỗ giữ nhả, không trừ MG (10.2).
- Khách đã tích từ trước khi Quản trị tắt công tắc: giữ nguyên lựa chọn, bật lại thì có hiệu lực ngay.
- Bot và mini app đọc/ghi cùng một hàm (`db/renter_consent.py`), test bot = web.

### 11.2 Câu chữ (CHỜ DUYỆT, thay SR2/SR3; dịch en/ru/zh/ko sau)
| Mã | Chỗ | vi |
|---|---|---|
| SR2 (thay) | nút trên thẻ nháp / nhãn ô tích | Nhận thêm căn tài trợ |
| SR3 (thay) | dòng giải thích dưới ô tích (mini app) / dòng trên thẻ nháp | Căn tài trợ do môi giới trả phí để giới thiệu, luôn có nhãn «Tài trợ», nằm ở mục riêng, vẫn hợp nhu cầu của bạn. Bạn bỏ chọn được bất cứ lúc nào. |
| SR5 | công tắc ở Riêng tư & hồ sơ | Nhận căn tài trợ |

### 11.3 Test chấp nhận thêm
- Thẻ nháp mới: nút ở trạng thái ☐; xác nhận không bấm → `renter_consent` sponsored = 0 (hoặc không có dòng), MG không thấy SC1.
- Bấm nút 2 lần rồi xác nhận → giá trị cuối đúng, có đúng các dòng ứng với lần đổi đã lưu.
- Mini app: ô tích phản ánh giá trị bot ghi, đổi ở mini app thì bot đọc thấy (bot = web).
- Công tắc Quản trị tắt → nút/ô tích/công tắc không hiện, giá trị cũ không bị xoá.
- Ảnh 390px: thẻ nháp có nút, form có ô tích, Riêng tư & hồ sơ có công tắc (cổng giao diện CLAUDE.md).
- Ước công: P3 giữ ~1 lượt (thay câu hỏi bằng nút/ô tích, cùng cỡ việc).

---

## 12. Bổ sung 07/12: giá 5.000 ₫/căn, mỗi MG 1 căn tài trợ cho mỗi khách (Khanh chốt)

- **Giá: 1 credit = 1 căn tài trợ = 5.000 ₫** (cài đặt `SPONSOR_PRICE_VND` = 5000; câu chữ đọc giá từ cài đặt, không
  ghi cứng). Lý do của Khanh: căn tài trợ đến tay **một khách thật đang chờ** đúng loại căn đó, nên không so được với giá
  đẩy tin của Nhà Tốt/Muaban (2.000–3.000 ₫/ngày, hiện cho người xem chung, không đúng khách thật).
- **Mỗi MG gửi tối đa 1 căn tài trợ cho mỗi yêu cầu của khách** (đã chốt; trước là đề xuất). Trần 3 căn mỗi yêu cầu giữ
  nguyên → tối đa 3 MG khác nhau.
- Đối chiếu số: ví dụ 100 yêu cầu/tháng × 3 chỗ đều được gửi và mở = 1.500.000 ₫/tháng (minh hoạ, số yêu cầu và tỉ lệ
  mở [TBC]). Vì chỉ trừ khi khách mở căn (mục 10), doanh thu thật = số lần mở × 5.000 ₫.
- Mức nạp tối thiểu đề xuất đổi theo: **50.000 ₫ = 10 căn** (mốc 50k / 100k / 200k) — vẫn chưa hỏi Khanh.

---

## 13. Chốt 07/12: ô tích theo khách, hỏi ngay lúc nhập nhu cầu (Khanh)

- **Một lựa chọn cho mỗi khách** (không theo từng yêu cầu) — Khanh duyệt theo đề xuất mục 11.1.
- **Hỏi ngay lúc nhập nhu cầu:** nút ô tích «☐/☑ Nhận thêm căn tài trợ» nằm trên **thẻ nháp nhu cầu** trong bot — thẻ
  khách thấy ngay sau khi gửi nhu cầu, trước khi bấm xác nhận (`renter_rules.submit_draft`). Hiện trên **mọi** thẻ
  nháp, không chỉ lần đầu, để khách luôn thấy và đổi được:
  - lần đầu: trống (☐);
  - các lần sau: điền sẵn lựa chọn hiện tại của khách (đọc dòng mới nhất `renter_consent` sponsored).
  Bấm xác nhận thẻ nháp mà nút khác giá trị cũ → ghi một dòng mới; giống thì không ghi.
- Ô tích trong form mini app và công tắc ở Riêng tư & hồ sơ vẫn giữ (đổi cùng một giá trị).
- Công tắc Quản trị tắt → thẻ nháp không có nút này.
- Test thêm: thẻ nháp thứ hai của khách đã tích → nút hiện ☑; xác nhận không đổi → không thêm dòng.

- **Nạp tối thiểu: 50.000 ₫ = 10 căn** — Khanh duyệt 07/12 (mốc 50k / 100k / 200k vẫn là đề xuất; cài đặt `SPONSOR_MIN_TOPUP_VND` = 50000).

---

## 14. Chốt 07/12: phía môi giới gọi là «quảng cáo», phía khách giữ «Tài trợ» (Khanh duyệt đề xuất)

Lý do: MG quen «quảng cáo/đẩy tin» khi trả tiền; nhưng nút nhắm đúng **một** khách nên phải nói «cho khách này», tránh
MG tưởng 5.000 ₫ mua lượt hiện rộng. Khách vẫn thấy nhãn «Tài trợ». Điều khoản ghi «căn tài trợ (quảng cáo của môi
giới)». Thêm câu cho luật sư: gọi là «quảng cáo» có kéo nghĩa vụ Luật Quảng cáo với BĐS không [CK]. Quản trị giữ tên
«Căn tài trợ».

Câu phía MG thay bảng mục 8/10 (CHỜ DUYỆT nguyên văn; ảnh mẫu `ui/mock-sponsor-2026-12-07/` đã đổi theo):
| Mã | vi |
|---|---|
| SC1 | Quảng cáo căn cho khách này ({giá} ₫) |
| (tiêu đề màn chọn) | Quảng cáo căn cho khách · nút đáy «Quảng cáo căn này» |
| SC2 | Quảng cáo căn này cho khách? Em giữ 1 credit; chỉ trừ khi khách mở xem căn. Số dư khả dụng còn {n}. |
| SC5 | ⚠ Thiếu {trường} (một dòng dưới căn mờ; nhiều trường thì «Thiếu ảnh, diện tích»; ảnh ghi «Thiếu ảnh (cần 3)») — Khanh 07/12: câu cũ dài dòng |
| SC5b | (màn rỗng) Các căn còn thiếu thông tin. Bổ sung là quảng cáo được. |
| SC6 | Khách đã mở xem căn quảng cáo {tên căn}, em đã trừ 1 credit. Số dư: {n}. |
| SC7 | {Đại từ} đã hết credit quảng cáo. Nạp thêm để quảng cáo căn này. |
| SC8 | Credit quảng cáo: {n} (nhóm «Quảng cáo căn» ở Hồ sơ) |
| SC9 | Nạp credit quảng cáo: 1 credit = quảng cáo 1 căn tới 1 khách đang chờ = {giá} ₫. Credit không hết hạn. |
| SC11 | Đã cộng {n} credit quảng cáo. Số dư: {tổng}. |
| SC12 | Khách chưa mở căn quảng cáo {tên căn} sau 7 ngày nên em không trừ credit. Số dư: {n}. |
| SC13 | Hiện TrueNest chưa mở quảng cáo căn ạ. |
| ảnh 04 (mới) | Em đã gửi căn quảng cáo cho khách. {tên căn}. Em đang giữ 1 credit, chỉ trừ khi khách mở xem căn. Số dư khả dụng còn {n}. |

---

## 15. Khanh DUYỆT 07/12: bộ mẫu `ui/mock-sponsor-2026-12-07/` (30 ảnh, bản af4a3503) và câu chữ mục 8 (phía khách SR1, SR4), 11.2, 12, 13, 14 + SC5 ngắn — nguyên văn; «Ok làm đi».
- Chưa có trên main (đo origin/main e3955e4b): OFFERBAL (không có `OFFER_PAGE_SIZE`/`AUTO_MORE_MINUTES`) và cổng đồng ý khách (không có `db/renter_consent.py`) [XM]. Phần P3 (ô tích khách) và P5 (mục riêng trang khách) phụ thuộc hai việc này.
