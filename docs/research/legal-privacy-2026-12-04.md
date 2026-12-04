# Pháp lý dữ liệu người dùng cho TrueNest — 04/12/2026

> **Đây không phải tư vấn pháp lý.** Tài liệu do Claude tổng hợp từ văn bản đọc trên mạng và
> từ đo code, để Khanh biết phải hỏi luật sư điều gì. Mọi mục gắn **[LUẬT SƯ]** cần luật sư
> Việt Nam chốt trước khi dựa vào.
>
> **Ba nhãn:**
> - **ĐÃ XÁC MINH**: đã đọc chính văn (luật) hoặc dòng code (ghi tệp:dòng).
>   Dấu `*` = đọc chính văn qua bản chép (hethongphapluat.com, luatvietnam.vn, ketoananpha.vn) vì
>   thuvienphapluat.vn trả 403 và vbpl.moj.gov.vn không tải được; chưa đối chiếu cổng nhà nước.
> - **THIẾU BẰNG CHỨNG**: chỉ thấy nguồn thứ cấp (báo, bản tóm tắt của công ty luật).
> - **CHƯA KIỂM**: chưa ai đọc.
>
> Lưu ý thước đo: nhiều văn bản dưới đây ban hành sau giữa năm 2026 (Nghị định 248/2026,
> 330/2026), ngoài vốn hiểu biết sẵn có của Claude. Không thể tự kiểm chéo, chỉ dựa vào bản chép.
>
> Bản nháp đi kèm (chưa duyệt, chưa đưa lên trang nào): `docs/legal/drafts-2026-12-04/`
> - `chinh-sach-quyen-rieng-tu.md`: Chính sách quyền riêng tư, vi + en.
> - `dieu-khoan-su-dung-chung.md`: phần bổ sung Điều khoản sử dụng, vi + en; giữ nguyên phần phí.
> - `cau-chu-dong-y.md`: 9 chỗ xin đồng ý trong bot, mini app và trang /s/.

---

## 1. Luật nào áp dụng

| # | Văn bản | Hiệu lực | Áp dụng cho TrueNest | Nhãn |
|---|---|---|---|---|
| L1 | **Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15** | 01/01/2026 (Điều 38 K1) | Có: thu SĐT, tên, Telegram ID, tin nhắn, nhu cầu thuê | ĐÃ XÁC MINH* |
| L2 | **Nghị định 356/2025/NĐ-CP** hướng dẫn L1 | 01/01/2026; Điều 42 K2 **bãi bỏ Nghị định 13/2023** | Có | ĐÃ XÁC MINH* |
| L3 | Nghị định 330/2026/NĐ-CP xử phạt vi phạm dữ liệu cá nhân | 19/8/2026 | Mức phạt cụ thể | THIẾU BẰNG CHỨNG |
| L4 | Luật Bảo vệ quyền lợi người tiêu dùng 19/2023/QH15 | 01/7/2024 | Có với **người thuê** (dùng để ở). Môi giới dùng để kinh doanh nên không phải người tiêu dùng (Điều 3 K1) | ĐÃ XÁC MINH* (hiệu lực: THIẾU BẰNG CHỨNG) |
| L5 | Luật Giao dịch điện tử 20/2023/QH15 | 01/7/2024 | Bấm nút «Tôi đồng ý» có giá trị nếu lưu được nhật ký (Điều 9, 34) | ĐÃ XÁC MINH* |
| L6 | **Luật Thương mại điện tử 122/2025/QH15** + **Nghị định 248/2026/NĐ-CP** | 01/7/2026; NĐ248 Điều 52 K3 **bãi bỏ NĐ 52/2013 và 85/2021** | Có thể có, nếu TrueNest bị coi là «nền tảng trung gian» **[LUẬT SƯ]** | ĐÃ XÁC MINH* (cách áp: THIẾU BẰNG CHỨNG) |
| L7 | Luật Kinh doanh bất động sản 29/2023/QH15 | 2024–2025 (hai nguồn ghi khác nhau) | Có thể có: phí 30% hoa hồng có thể bị coi là kinh doanh dịch vụ môi giới **[LUẬT SƯ]** | ĐÃ XÁC MINH* Điều 61; cách áp: CHƯA KIỂM |
| L8 | Nghị định 91/2020/NĐ-CP chống tin nhắn rác | đang hiệu lực | Tin quảng cáo cần đồng ý trước; chưa rõ có áp cho Telegram/Zalo không | THIẾU BẰNG CHỨNG |
| L9 | Nghị định 147/2024/NĐ-CP (dịch vụ Internet) | 25/12/2024 | Xác thực SĐT chỉ đặt cho mạng xã hội; bot môi giới nhiều khả năng không thuộc diện này | CHƯA KIỂM định nghĩa |
| L10 | GDPR (EU) | — | Không áp dụng: Điều 3(2) chỉ bắt khi nhắm tới người **đang ở EU**; khách nước ngoài đang ở Việt Nam không thuộc diện | kiến thức nền, không tra lại |

Đề bài nêu Nghị định 13/2023 và 52/2013 + 85/2021: cả ba **đã bị thay**. Chính sách và điều
khoản không được dẫn các văn bản này.

### Ràng buộc nền tảng
| Nền tảng | Bắt buộc | Nhãn |
|---|---|---|
| Telegram Bot Developer Terms mục 4 | Bot nào xử lý dữ liệu khác với «Standard Privacy Policy» của Telegram **phải có chính sách riêng và khai trong @BotFather**. Bản chuẩn ghi «không chia sẻ cho bên thứ ba», nên TrueNest (gửi AI, Google, Cloudflare) không dùng được bản chuẩn. Xoá «không chậm trễ vô lý», trả lời yêu cầu ≤ 30 ngày. Mục 4.3 cấm dùng dữ liệu cho mô hình học máy/sản phẩm AI. **[LUẬT SƯ]** đọc câu gốc: gửi tin qua API để xử lý nghiệp vụ có phạm không | ĐÃ XÁC MINH (telegram.org/tos/bot-developers, /privacy-tpa) |
| Telegram Mini Apps mục 4 | Mini App có nút Privacy Policy trỏ về chính sách của nhà phát triển | ĐÃ XÁC MINH |
| WhatsApp Business Policy + Business Platform Terms 4.1, 4.7 | Opt-in trước khi nhắn; ngoài cửa sổ 24 giờ chỉ gửi mẫu tin đã duyệt; công khai chính sách; cấm chia/bán dữ liệu; cấm dùng để huấn luyện AI; cấm bot AI đa năng (TrueNest là AI nghiệp vụ, đánh giá là không thuộc diện cấm, chỉ là suy luận) | ĐÃ XÁC MINH (lệnh cấm AI đa năng: THIẾU BẰNG CHỨNG) |
| Zalo, Thoả thuận sử dụng Điều 4.7 | **Cấm đăng nhập bằng phần mềm bên thứ ba không được phép.** Cầu Zalo dùng `zca-js` đăng nhập nick phụ (`zalo_bridge/README.md:17,54-59`): rủi ro khoá nick (Điều 14.2). Có Zalo Bot Platform chính thức (bot.zaloplatforms.com; gói miễn phí 50 người/bot, 3.000 tin/tháng) | ĐÃ XÁC MINH (điều khoản Zalo Bot: CHƯA KIỂM) |
| Google Maps Platform 9.3, 9.4 | Giữ logo và ghi công; chính sách phải dẫn link Google Privacy Policy; không cache toạ độ quá 30 ngày | THIẾU BẰNG CHỨNG (chỉ đọc được bản ToS 2018) |
| Anthropic API | Mặc định không dùng để huấn luyện; xoá trong 30 ngày | ĐÃ XÁC MINH (privacy.claude.com) |
| Cloudflare | Là bên xử lý dữ liệu; DPA có hiệu lực khi ký hoặc chấp nhận, **không tự động** | ĐÃ XÁC MINH |

## 2. TrueNest thật sự thu gì (đo code 04/12)
Tất cả: ĐÃ XÁC MINH (đo bằng Grep, tệp:dòng).
- **Môi giới**: Telegram id, username, tên, SĐT, Zalo, Facebook (`db/core.py:28-38`); tin gốc + ảnh (`db/core.py:48-53`); liên kết Zalo id / số WhatsApp (`db/zalo.py:14-19`, `db/whatsapp.py:33-38`); giao dịch, hoa hồng (`db/core.py:283-296`); lần đồng ý điều khoản phí (`db/broker_terms.py:26`).
- **Khách của môi giới**: tên, SĐT, ngân sách, nhu cầu, ngày vào, thú cưng, **giới tính**, ngôn ngữ, ghi chú (`db/core.py:224-260`).
- **Người thuê**: Telegram id, tên, SĐT, tin gốc, nhu cầu đã đọc (`db/renter.py:66-80`).
- **Người đặt lịch trên /s/** (không đăng nhập): tên, SĐT, ngày, ghi chú (`db/core.py:313-325`).
- **Chế độ Thư ký** (Telegram Business): đọc chat giữa môi giới và **khách của họ**. Tin không phải nhu cầu thuê bị bỏ ngay; thẻ giữ 3 ngày; tắt Thư ký thì xoá hết (`db/secretary.py:1-12`).
- **Ảnh bill phí**: gửi admin qua Telegram, và gửi **Anthropic** để AI phân loại (`account/fee_bill.py:82-112`, `account/bill_vision.py:22-60`). Không lưu ảnh trong DB.
- **Gửi ra ngoài**:
  - AI: chỉ Anthropic (`api.anthropic.com`, 8 tệp trong `ai/` + `account/bill_vision.py`).
  - Các luồng trả lời, lạc đề, nhu cầu và dịch **có che SĐT** trước khi gửi AI.
  - **Đọc tin đăng thì không che**: `ai/listing_ai.py:475` gửi tối đa 6.000 ký tự tin gốc. Tin gốc thường có SĐT của môi giới hoặc chủ nhà (người thứ ba).
  - Ảnh căn trên **Cloudflare R2**, đường dẫn công khai `pub-…r2.dev` (`media/photos.py:8,34`).
  - Sao lưu DB đã mã hoá lên R2, giữ 30 bản (`deploy/vps/README.md:286`).
  - Google Maps Static, URL ký ở máy chủ (`geo/map_google.py:10`).
  - WhatsApp Cloud API (`whatsapp_bridge/bridge.py:54`).
- **Không thấy**: email, analytics, Sentry, OpenAI/Gemini, GPS, số CCCD.
- **Đồng ý**: `/start` bot môi giới chào rồi hỏi tên, **không có thông báo hay đồng ý nào về dữ liệu** (`bot.py:503-519`). Đồng ý duy nhất đang có là điều khoản phí. Người thuê có mục `/me/privacy` trong hub (`renter/renter_hub.py:233`).
- **Xoá**:
  - Người thuê có nút xoá: ẩn danh hoá, giữ bản ghi đã mở SĐT làm căn cứ phí (`renter/renter_profile.py:98-167`).
  - **Môi giới không có lệnh xoá** (chỉ qua email).
  - **Không có job xoá** cho tin gốc, khách, môi giới, liên kết Zalo/WA, ảnh R2.
- **Máy chủ**: VPS Việt Nam dùng chung với Radar (`deploy/vps/README.md:1,116`). Tên nhà cung cấp chưa thấy trong README.
- Ngoài phạm vi, ghi lại để biết: tỷ lệ phí có hai giá trị mặc định khác nhau, `core/config.py:76` = 0,20 và `db/settings.py:77` = 0,30.

## 3. Nghĩa vụ cụ thể

### Bắt buộc (luật hoặc điều khoản nền tảng ghi rõ)
| # | Nghĩa vụ | Căn cứ | Nhãn |
|---|---|---|---|
| B1 | Thông báo xử lý trước khi thu: loại dữ liệu, mục đích, bên kiểm soát, quyền chủ thể | L1 Điều 9 K2; L4 Điều 17 (thêm phạm vi + thời hạn lưu) | ĐÃ XÁC MINH* |
| B2 | Đồng ý chủ động, kiểm chứng được, riêng từng mục đích; im lặng không tính; cấm ô tích sẵn; lưu bằng chứng | L1 Điều 9; L2 Điều 6 | ĐÃ XÁC MINH* |
| B3 | Đáp ứng quyền chủ thể: biết, xem, sửa, xoá, hạn chế, phản đối, rút đồng ý. Thời hạn: xác nhận 2 ngày làm việc; xem/sửa 10 ngày; rút đồng ý 15 ngày; xoá 20 ngày | L1 Điều 4, 10; L2 | quyền: ĐÃ XÁC MINH*; số ngày: THIẾU BẰNG CHỨNG (bản tóm tắt EY) |
| B4 | Báo vi phạm dữ liệu cho A05 (Bộ Công an) trong **72 giờ**; với người thuê, báo cơ quan quản lý người tiêu dùng trong 24 giờ nếu bị tấn công | L1 Điều 23 K1; L4 Điều 19 K3 | ĐÃ XÁC MINH* |
| B5 | **Hồ sơ đánh giá tác động chuyển dữ liệu ra nước ngoài**, nộp A05 trong 60 ngày từ lần chuyển đầu. Điều 20 K1 tính cả «dùng nền tảng đặt ngoài lãnh thổ để xử lý» (Anthropic, Cloudflare, Telegram). Miễn trừ doanh nghiệp nhỏ ở Điều 38 **không nêu Điều 20** **[LUẬT SƯ]** | L1 Điều 20; L2 Điều 17-18, Mẫu 09 | ĐÃ XÁC MINH* |
| B6 | Hồ sơ đánh giá tác động xử lý, nộp A05 trong 60 ngày. **Doanh nghiệp nhỏ/khởi nghiệp được chọn miễn 5 năm; hộ kinh doanh và doanh nghiệp siêu nhỏ miễn hẳn.** Mất miễn trừ nếu xử lý dữ liệu nhạy cảm, kinh doanh dịch vụ xử lý dữ liệu, hoặc đủ 100.000 chủ thể | L1 Điều 21, 38; L2 Điều 41 | ĐÃ XÁC MINH*; cá nhân chưa đăng ký kinh doanh có được miễn: THIẾU BẰNG CHỨNG |
| B7 | Chính sách riêng, khai trong @BotFather cho cả 4 bot; Mini App có link chính sách | Telegram Bot Terms mục 4; Mini Apps mục 4 | ĐÃ XÁC MINH |
| B8 | WhatsApp: opt-in, chính sách công khai, không chia sẻ dữ liệu | WhatsApp Business Policy | ĐÃ XÁC MINH |
| B9 | Không đặt điều khoản loại trừ trách nhiệm với người tiêu dùng (người thuê) | L4 Điều 25 | ĐÃ XÁC MINH* (hậu quả vô hiệu: THIẾU BẰNG CHỨNG) |
| B10 | Nếu là nền tảng TMĐT trung gian: chủ quản phải là **pháp nhân**, **đăng ký** với Bộ Công Thương trước khi hoạt động, công bố danh tính + chính sách bảo mật + khiếu nại | L6 Điều 14 K2; NĐ248 Điều 25-26, 30 | luật: ĐÃ XÁC MINH*; TrueNest có thuộc diện: **[LUẬT SƯ]** |

### Nên có
- Che SĐT trong tin đăng trước khi gửi AI (thu thập tối thiểu; giảm dữ liệu chuyển ra nước ngoài).
- Hạn xoá tự động: tài khoản không hoạt động, tin gốc, ảnh R2 của căn đã gỡ.
- Ký hoặc chấp nhận DPA với Anthropic và Cloudflare để có giấy tờ cho hồ sơ B5.
- Thay cầu Zalo bằng Zalo Bot Platform chính thức, hoặc ghi rủi ro khoá nick vào quyết định.
- Lệnh `/privacy` ở cả hai bot.
- Bỏ trường «giới tính» khách nếu không dùng để ghép căn (thu thập tối thiểu). CHƯA KIỂM có dùng không.

## 4. Bảng khoảng trống: hiện trạng ↔ yêu cầu
| # | Yêu cầu | Hiện trạng (đo 04/12) | Mức | Rủi ro nếu thiếu |
|---|---|---|---|---|
| G1 | Đồng ý chủ động + thông báo trước khi thu (B1, B2) | **Không có**. `/start` không nói gì về dữ liệu; trang Điều khoản chỉ đọc được trên web, không ai bấm đồng ý | **Lớn nhất** | Toàn bộ việc xử lý không có căn cứ hợp lệ; phạt tới 3 tỷ đồng (L1 Điều 8); Telegram có thể khoá bot (B7) |
| G2 | Dữ liệu nhạy cảm: ảnh bill ngân hàng (NĐ356 Điều 4.1) | Ảnh bill đi qua admin và Anthropic (Hoa Kỳ), không có đồng ý riêng | **Lớn** | Mất miễn trừ doanh nghiệp nhỏ (B6) → phải nộp hồ sơ tác động ngay; chuyển dữ liệu nhạy cảm ra nước ngoài |
| G3 | Hồ sơ chuyển dữ liệu ra nước ngoài (B5) — chỉ tính **dữ liệu cá nhân** | Chưa có; chưa có DPA. Đo 04/12, dữ liệu cá nhân thật sự ra ngoài: (1) `listing_ai`, `line_ai`, `desc_ai` gửi tin gốc **không che SĐT/tên** sang Anthropic; (2) ảnh bill sang Anthropic (Q1 bỏ, code chưa đổi); (3) sao lưu toàn bộ DB đã mã hoá lên R2 (bật trên VPS chưa: CHƯA KIỂM). **Không** phải dữ liệu cá nhân: ảnh căn trên R2, toạ độ bản đồ, các đường AI đã che SĐT (demand, reply, translate, offtopic; không gửi Telegram ID). Vùng xám [LUẬT SƯ]: Telegram và đường hầm Cloudflare chỉ là kênh vận chuyển | **Lớn** | Phạt tới 5% doanh thu năm trước (L1 Điều 8). Sửa (1)(2) và giữ sao lưu ở VN → chỉ còn vùng xám; nếu luật sư nói vận chuyển không tính thì có thể không phải lập hồ sơ |
| G4 | Chính sách quyền riêng tư riêng + khai @BotFather (B1, B7) | Mục 08 trên trang Điều khoản có loại dữ liệu, bên nhận, thời hạn lưu. **Thiếu**: danh tính bên kiểm soát (pháp nhân, MST, địa chỉ), chuyển ra nước ngoài, quyền chủ thể đầy đủ, rút đồng ý, báo vi phạm, Cloudflare R2, Thư ký, Google Privacy link | Lớn | Không đạt điều khoản Telegram; không đạt nội dung tối thiểu của L1 |
| G5 | Tư cách pháp lý (B10 + L7) | Trang ghi «Bên cung cấp: TrueNest»; chưa rõ đã có pháp nhân/MST chưa | **Lớn, chặn prod nếu luật sư nói có** | Nếu là sàn TMĐT trung gian hoặc dịch vụ môi giới BĐS: hoạt động khi chưa đăng ký/chưa có doanh nghiệp là trái luật |
| G6 | Quyền xoá cho môi giới + thời hạn (B3) | Chỉ qua email, hứa 30 ngày (luật có thể là 20); không có job xoá cho môi giới, khách, ảnh R2 | Vừa | Không đáp ứng kịp yêu cầu xoá; dữ liệu giữ vô hạn |
| G7 | Dữ liệu người thứ ba không qua TrueNest | Khách do môi giới nhập, chat khách trong Thư ký, SĐT chủ nhà trong tin gốc gửi AI không che | Vừa **[LUẬT SƯ phân vai]** | TrueNest xử lý dữ liệu của người chưa từng được báo |
| G8 | Quy trình báo vi phạm 72 giờ (B4) | Chưa có quy trình hay người phụ trách | Vừa | Phạt; không kịp báo khi có sự cố |
| G9 | Điều khoản «không chịu trách nhiệm» tuyệt đối (B9) | Câu đã duyệt 03/12 | Nhỏ–vừa | Có thể vô hiệu với người thuê; nháp thêm câu lưới an toàn |
| G10 | Cầu Zalo dùng nick cá nhân | `zca-js` | Vừa (vận hành) | Nick bị khoá → mất kênh Zalo của môi giới |

## 5. Bắt buộc trước khi mở prod (đề xuất thứ tự)
1. **Hỏi luật sư 5 câu** (mục 6). Câu (a) và (b) có thể đổi cả mô hình kinh doanh, nên hỏi trước tiên.
2. **Chốt danh tính bên kiểm soát dữ liệu**: pháp nhân hoặc hộ kinh doanh, MST, địa chỉ. Ghi vào chính sách và trang.
3. **Đăng Chính sách quyền riêng tư** (nháp đã có) và khai URL trong @BotFather cho cả 4 bot.
4. **Code cổng đồng ý** Đ1 (môi giới) và Đ2 (người thuê) + ô tích ở form /s/ (Đ4). Ghi bằng chứng theo phiên bản, dùng lại cơ chế `broker_terms_acceptance`.
5. **Quyết luồng ảnh bill** (Q1): dừng gửi Anthropic, hoặc đổi sang đối soát bằng mã chuyển khoản, hoặc giữ và xin đồng ý riêng.
6. **Lập hồ sơ chuyển dữ liệu ra nước ngoài** (Mẫu 09) và chấp nhận DPA của Anthropic, Cloudflare. Nộp A05 trong 60 ngày từ lần chuyển đầu trên prod.
7. **Quy trình báo vi phạm 72 giờ**: một trang, ai làm gì, mẫu báo A05.
8. Sửa thời hạn xoá trên trang (30 → theo luật) và làm lệnh xoá tài khoản cho môi giới.

## 6. Câu hỏi cho luật sư
- (a) Bot môi giới + bot khách + kho công khai có là «nền tảng TMĐT trung gian» theo Luật 122/2025 Điều 3 K4, Điều 14 không? Nếu có: phải lập pháp nhân và đăng ký Bộ Công Thương trước khi chạy prod?
- (b) Thu 30% hoa hồng khi chốt thuê có biến TrueNest thành bên kinh doanh dịch vụ môi giới BĐS (Luật 29/2023 Điều 61: doanh nghiệp + người có chứng chỉ) không? Cho thuê nhà ở có thuộc «kinh doanh BĐS» không?
- (c) Hồ sơ chuyển dữ liệu ra nước ngoài (Điều 20) có bắt buộc với doanh nghiệp nhỏ/khởi nghiệp không, khi Điều 38 chỉ miễn Điều 21, 22, 33.2?
- (d) Cá nhân chưa đăng ký kinh doanh có hưởng miễn trừ Nghị định 356 Điều 41 không?
- (e) Ảnh bill ngân hàng có biến TrueNest thành «trực tiếp xử lý dữ liệu nhạy cảm» không, và có mất miễn trừ không?
- (f) Phân vai với dữ liệu khách do môi giới nhập và chat trong chế độ Thư ký: TrueNest là bên kiểm soát, bên xử lý, hay cùng kiểm soát?
- (g) Telegram Bot Terms 4.3 (cấm dùng dữ liệu cho «AI products»): gửi tin qua API Anthropic để đọc tin có phạm không?
- (h) Số ngày phản hồi quyền chủ thể trong Nghị định 356 (2/10/15/20 ngày) và mức phạt theo Nghị định 330/2026.

## 7. Khanh đã quyết (popup 04/12/2026)
| # | Câu hỏi | Quyết định | Việc kéo theo |
|---|---|---|---|
| Q1 | Ảnh bill (dữ liệu nhạy cảm) | **Bỏ gửi AI**: ảnh chỉ tới admin qua Telegram; chính sách có đoạn riêng + đồng ý riêng | Code: tắt `account/bill_vision.py` trong luồng bill. Chưa làm |
| Q2 | Pháp nhân | **Chưa có, hỏi luật sư trước**; không đăng chính sách lên prod khi chưa điền danh tính | Hỏi luật sư câu (a), (b), (d) |
| Q3 | Môi giới cũ chưa bấm đồng ý | **Hạn 7 ngày rồi chặn** (bot chỉ trả câu nhắc + nút) | Code cổng Đ1 |
| Q4 | Thời hạn lưu | **Giao dịch/phí 5 năm; tài khoản không hoạt động 24 tháng → báo trước rồi xoá** | Code job xoá 24 tháng; luật sư chốt 5 năm |
| Q5 | Cầu Zalo nick cá nhân | **Giữ nick cá nhân, chấp nhận rủi ro khoá nick** (Zalo Điều 4.7); chính sách nêu tin đi qua tài khoản Zalo của TrueNest | Không |

### 7b. Quyết thay theo ủy quyền (điều phối báo Khanh duyệt hết tới sáng 05/12; nghiêng phương án an toàn pháp lý)
| # | Mục | Quyết định | Lý do |
|---|---|---|---|
| QA | Tên nhà cung cấp máy chủ | **Nêu tên CloudFly (Việt Nam)** trong mục bên nhận dữ liệu | Luật 91/2025 đòi nêu bên nhận; minh bạch an toàn hơn giấu tên; tên đã ghi trong tài liệu VPS 12/11 |
| QB | Xác minh người gửi yêu cầu về dữ liệu | **Nhắn xác nhận qua Telegram đã đăng ký, chỉ làm khi chủ tài khoản xác nhận** | Chặn người khác giả email để xem/xóa dữ liệu của môi giới; Telegram là danh tính đã kiểm chữ ký |
| QC | Câu «sao lưu định kỳ» ở mục bảo vệ dữ liệu | **Bỏ** | Chưa ai kiểm sao lưu đã bật trên VPS (nghiên cứu G3); không cam kết biện pháp chưa chứng minh. Câu nêu Cloudflare giữ bản sao lưu ở mục bên nhận vẫn giữ (nêu thừa an toàn hơn nêu thiếu) |
| QD | Thời hạn khiếu nại (Điều khoản mục 13) | **Xác nhận trong 2 ngày làm việc, trả lời trong 15 ngày** | Khớp mốc 2 ngày của chính sách quyền riêng tư; một văn bản hai mốc khác nhau là rủi ro |
| QE | Hạn xóa dữ liệu (bảng lưu ghi 30, mục quyền ghi 20) | **20 ngày ở cả hai chỗ**, giữ dấu chờ luật sư cho số ngày | Hạn ngắn hơn không vi phạm nếu luật cho dài hơn; ngược lại thì có |
| QF | Bản tiếng Anh thiếu dấu chờ | **Thêm đủ dấu chờ luật sư như bản Việt** | Bản Anh không được trông như đã xong khi bản Việt còn chờ |
| QG | 2 câu màn «đã đồng ý» chưa duyệt | **Giữ**: «Anh/chị đã đồng ý ngày … (bản …).» và «Muốn rút đồng ý hoặc xóa dữ liệu: hotro@truenest.vn» | Luật 91/2025 cho quyền rút đồng ý; chỉ chỗ rút ngay nơi đã đồng ý là an toàn hơn |

**Vẫn chờ luật sư / pháp nhân (không tự quyết):** danh tính bên kiểm soát (Q2); phân vai dữ liệu khách do môi giới nhập; câu nhà cung cấp không huấn luyện mô hình (kiểm hợp đồng); hồ sơ chuyển dữ liệu ra nước ngoài Mẫu 09 + 60 ngày; số ngày xử lý yêu cầu theo Nghị định 356/2025; mốc báo sự cố 72 giờ.
**Chờ code:** ảnh bill còn gửi AI (Q1) — chưa bật cổng đồng ý trên prod khi chưa bỏ.

## 8. Nguồn
- Luật 91/2025: https://hethongphapluat.com/luat-bao-ve-du-lieu-ca-nhan-2025/dieu-9 (thay số điều: /dieu-8, /dieu-20, /dieu-21, /dieu-23, /dieu-38, /dieu-39)
- Nghị định 356/2025: https://ketoananpha.vn/nghi-dinh-356-2025-nd-cp · tóm tắt EY: https://www.ey.com/vi_vn/technical/tax/tax-and-law-updates/nghi-dinh-so-356-2025-nd-cp-quy-dinh-chi-tiet-mot-so-dieu-va-bien-phap-thi-hanh-luat-bao-ve-du-lieu-ca-nhan
- Luật TMĐT 122/2025: https://english.luatvietnam.vn/law-on-e-commerce-no-122-2025-qh15-dated-december-10-2025-of-the-national-assembly-423356-doc1.html
- Nghị định 248/2026: https://english.luatvietnam.vn/decree-no-248-2026-nd-cp-dated-june-30-2026-of-the-government-detailing-a-number-of-articles-of-the-law-on-e-commerce-439480-doc1.html
- Luật 19/2023 Điều 28: https://hethongphapluat.com/luat-bao-ve-quyen-loi-nguoi-tieu-dung-2023/dieu-28
- Luật 29/2023 Điều 61: https://hethongphapluat.com/luat-kinh-doanh-bat-dong-san-2023/dieu-61
- Luật 20/2023 Điều 34: https://hethongphapluat.com/luat-giao-dich-dien-tu-2023/dieu-34
- Nghị định 91/2020: https://www.tilleke.com/insights/vietnams-new-decree-91-sets-out-stricter-anti-spam-regulations/2/
- Telegram: https://telegram.org/tos/bot-developers · https://telegram.org/privacy-tpa · https://telegram.org/tos/mini-apps
- WhatsApp: https://whatsappbusiness.com/policy/ · https://www.facebook.com/legal/Meta-Terms-for-WhatsApp-Business-Platform
- Zalo: http://zalo.vn/dieukhoan/ · https://bot.zaloplatforms.com
- Google Maps (bản 2018): https://developers.google.com/maps/terms-20180207
- Cloudflare DPA: https://www.cloudflare.com/cloudflare-customer-dpa/
- Anthropic: https://privacy.claude.com/en/articles/7996868-is-my-data-used-for-model-training
