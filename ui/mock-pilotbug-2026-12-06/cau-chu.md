# PILOTBUG 06/12 — mẫu «Việc cần thử» + «Báo lỗi»: câu chữ chờ Khanh duyệt NGUYÊN VĂN

Ảnh: `ui/mock-pilotbug-2026-12-06/png/` (27 màn × sáng/tối = 54 ảnh 390×844, không vào git). Viền nét đứt màu cam trong ảnh 21b = phần MỚI chèn vào màn có sẵn. Chụp lại:
`python ui/mock-pilotbug-2026-12-06/shoot.py <thư mục>` (máy chủ thật, DB tạm; màn mới là tuyến mẫu `mock.js`, chưa phải code).
`{xưng hô}` = anh/chị/bạn theo lựa chọn của môi giới (chưa chọn = «bạn»). Bot xưng «em» như các câu hiện có.

## 0. Quyết định cần Khanh chọn (đề xuất ghi trước)

| # | Câu hỏi | Đề xuất | Phương án khác |
|---|---|---|---|
| Q1 | Lối vào «Việc cần thử» ở trang chính | Nhóm riêng «Dùng thử» một dòng, nằm trên nhóm Quản lý, ghi «5/15 việc» (ảnh 01) — 1 chạm | Dòng trong khối Hôm nay; hoặc chỉ trong Cài đặt (2 chạm) |
| Q2 | Việc T8 (trước «không đo được») | Nay đo được: T8 = «Trả lời câu hỏi của TrueNest», tích khi môi giới trả lời ít nhất một câu hỏi phản hồi qua bot (mục 4). Tổng thành 15 việc đo được, khớp «N/15» trong tin nhắc | Giữ T8 không đo, tổng 14 |
| Q3 | Đang chờ mô tả `/baoloi` mà môi giới gửi ẢNH vào chat | Không đọc ảnh đó như ảnh căn; trả câu B6, vẫn chờ mô tả. Ảnh chụp màn hình chỉ thêm được trong mini app | Ảnh gửi trong 2 phút được kèm vào báo lỗi (đụng luồng ảnh căn, rủi ro ghép nhầm) |
| Q4 | Đổi sang «Không phải lỗi» có nhắn môi giới không | Có, câu B8, kèm ghi chú nếu Khanh gõ | Không nhắn, chỉ hiện trong «Lỗi đã báo» |
| Q5 | 9 danh mục (mục 2.1) | Như bảng | Thêm/bớt/đổi tên |
| Q6 | Môi giới có thấy khối «Gửi kèm tự động» (mã môi giới, màn, tin bot gần nhất…) | Có, để họ biết máy gửi gì (ảnh 13) | Ẩn, chỉ quản trị thấy |
| Q7 | Chờ mô tả `/baoloi` bao lâu | 10 phút; quá hạn thì bỏ, không nhắn; tin sau đó đọc như bình thường | 30 phút |

## 0b. Dùng lại gì, mới gì (yêu cầu của Khanh: tận dụng màn theo dõi của Quản trị)

| Phần | Dùng lại (đã có trên main) | Mới |
|---|---|---|
| Số đếm việc | `core/pilot_progress.detail(broker_id)` — route môi giới gọi đúng hàm này với id của chính người đăng nhập, trả bản lọc (bỏ errors/replies, funnel, username) | Trường cho môi giới trong mỗi Task: tên, câu hướng dẫn, chữ nút, nơi mở; T8 đo bằng bảng phản hồi mới |
| Màn «Việc cần thử» (ảnh 02–08) | Ô số liệu, thẻ dòng việc (ô số + tên + dòng phụ + nhãn Đã làm/Chưa), khung xương của `pages-admin-pilot3.js` — tách thành hàm dùng chung cho cả hai màn, một kiểu dòng | Dòng phụ = câu hướng dẫn + chữ nút cam mở đúng màn; chia hai nhóm Chưa làm / Đã làm; ô đã làm có dấu tích |
| `/admin/pilot/:id` (ảnh 21b) | Cả màn, mục «Lỗi gần đây» và «Bot đã trả lời» giữ nguyên | Hai mục chèn trên «Lỗi gần đây»: «Môi giới báo lỗi» (danh mục + trạng thái) và «Phản hồi» (câu hỏi + trả lời) — viền nét đứt |
| Danh sách chung `/admin/bugs` (ảnh 23–24) | Kiểu dòng nhật ký `adm-pilot__log` (giờ/ngày bên trái) | Chip lọc trạng thái, nhãn trạng thái bên phải |
| Chi tiết một báo lỗi `/admin/bugs/:id` (ảnh 25–26) | Khung thẻ, ô dòng | Cả màn (theo từng báo lỗi, không phải theo môi giới — để đổi trạng thái + ghi chú); đầu màn chạm mở `/admin/pilot/:id` |
| Báo lỗi phía môi giới (ảnh 09–21) | Dòng, form, nút đáy, 4 trạng thái chung | Cả luồng |

## 1. Mini app — «Việc cần thử» (route `/trial`, startapp `viecthu`)

Chỉ hiện khi chế độ dùng thử đang bật (dòng ở trang chính ẩn; mở bằng link khi đã tắt → ảnh 08). Máy chủ chỉ trả tiến độ của chính môi giới đang đăng nhập (initData), dùng lại `core/pilot_progress.py`.

| Chỗ | Câu |
|---|---|
| Dòng trang chính (Q1) | Nhóm «Dùng thử» · dòng «Việc cần thử» · giá trị «{x}/{N} việc» |
| Tiêu đề | Việc cần thử |
| Ô số liệu | «Đã làm» «{x} / {N}» «máy tự tích, cập nhật {hh:mm}» · «Còn lại» «{n}» «việc chưa thử» (đủ: «Cảm ơn bạn!») |
| Nhóm | «Chưa làm · {n}» · «Đã làm · {n}» |
| Dòng | nhãn «Chưa» / «Đã làm» · chưa làm: câu hướng dẫn + «{chữ nút} ›» · đã làm: «{số} {đơn vị} · lần đầu {dd/mm}» |
| Chân trang | «Bạn không cần đánh dấu: làm xong là máy tự tích. Đã làm mà chưa được tích? Báo lỗi ›» (mở Báo lỗi, loại Mini app hiển thị sai) |
| Rỗng/hết đợt | «Đợt dùng thử đã kết thúc» · «Cảm ơn bạn đã thử TrueNest. Mọi tính năng vẫn dùng bình thường.» · nút «Về trang chính» |
| Lỗi mạng / 401 | câu chung có sẵn của app: «Không tải được việc cần thử» + câu mạng có sẵn; «Phiên đã hết hạn…» |

Từng việc (tên cho môi giới KHÁC tên ở màn Quản trị — cần thêm trường `broker_label`/`broker_how`/nút vào `pilot_progress.TASKS`):

| Mã | Tên | Dòng phụ khi chưa làm | Nút (chữ bên phải) → nơi mở |
|---|---|---|---|
| T1 | Chuyển tiếp bài đăng vào bot | Chuyển tiếp một bài cho thuê từ Zalo hoặc Telegram vào chat bot. | Mở bot → chat bot |
| T2 | Xác nhận hoặc sửa thẻ căn | Bấm «Đúng rồi» dưới thẻ căn bot gửi, hoặc sửa một mục của căn. | Xem căn → `/listings` |
| T3 | Nhập một khách đang tìm căn | Thêm khách và nhu cầu: khu vực, giá, số phòng ngủ. | Thêm khách → `/clients/new` |
| T4 | Gửi link căn cho khách | Chọn căn rồi bấm Chia sẻ để tạo link gửi khách. | Chọn căn → `/listings` |
| T5 | Đặt một lịch xem | Ghi lịch xem cho khách. Muốn thử phía khách: mở link căn bằng trình duyệt điện thoại, không cần Telegram. | Đặt lịch → `/viewings/new` |
| T6 | Đăng tìm căn với môi giới khác | Gửi nhu cầu của khách để môi giới khác có căn phù hợp báo lại. Cần một môi giới thử khác cùng làm. | Đăng tìm → `/xbroker` |
| T7 | Liên kết Zalo hoặc WhatsApp | Liên kết để chuyển tiếp bài từ Zalo hoặc WhatsApp về bot. | Liên kết → `/settings/bridges` |
| T8 | Trả lời câu hỏi của TrueNest | Bot hỏi vào ngày 1, 3 và 7. Bấm nút trả lời hoặc gõ vài chữ. | Mở bot → chat bot |
| T9 | Mở trang môi giới cá nhân | Trang gom các căn đang cho thuê của bạn. Tự mở link bằng trình duyệt điện thoại và đặt thử một lịch. | Mở trang → `/settings/kho` |
| T10 | Ghi kết quả buổi xem hoặc giao dịch | Sau buổi xem, ghi khách thích căn nào, hoặc ghi giao dịch đã chốt. Ghi «đã xem» được từ 15 phút trước giờ hẹn. | Ghi kết quả → `/viewings` |
| T11 | Thêm bot vào nhóm Telegram của bạn | Bot đọc bài bạn đăng trong nhóm và tự lưu căn. | Thêm bot → link `t.me/<bot>?startgroup` |
| T12 | Gửi lại một căn cũ để cập nhật | Chuyển tiếp lại bài của căn đã có (ví dụ đổi giá), bot sẽ hỏi có cập nhật không. | Mở bot → chat bot |
| T13 | Nhận tin căn phù hợp với khách | Bot tự báo khi có căn mới phù hợp với khách bạn đã nhập. | Xem khách → `/clients` |
| T14 | Nhận bản tin sáng và nhắc lịch xem | Bot gửi bản tin mỗi sáng và nhắc trước giờ xem. | Bật nhắc → `/profile/notifications` |
| T15 | Cài mặc định khi đăng căn | Đặt sẵn cọc, thuê tối thiểu, thú cưng để bot khỏi hỏi lại. | Cài đặt → `/settings/defaults` |

Khanh duyệt 06/12 (sau 8d2ec966): câu T5, T6, T9, T10 ở bảng trên thay bằng bản trong `cho-duyet-huong-dan.md`. T13 giữ câu cũ tới khi lượt D (báo căn sẵn có khi nhập khách, mục 8) lên; lượt D đổi sang câu mới ở mục 8. Q13: không ghép cặp.

## 2. «Báo lỗi» (dùng lâu dài)

### 2.1 Danh mục (Q5) — dùng chung bot và mini app

| Khoá | Tên | Dòng phụ (mini app) |
|---|---|---|
| bot_read | Bot đọc tin sai | Sai giá, địa chỉ, số phòng, tiện ích… |
| photo | Ảnh | Mất ảnh, ghép nhầm căn, ảnh lỗi |
| match | Khớp khách sai | Báo căn không phù hợp với khách, hoặc bỏ sót căn phù hợp |
| viewing | Lịch xem và nhắc | Sai giờ, nhắc sai, không nhắc |
| app | Mini app hiển thị sai | Sai số, sai chữ, màn trống, nút bấm không được |
| silent | Bot không trả lời | Gửi tin mà bot im lặng hoặc trả lời rất chậm |
| bridge | Cầu Zalo / WhatsApp | Bài từ Zalo hoặc WhatsApp không về bot |
| pay | Thanh toán và gói | Phí, hoá đơn, gói Premium |
| other | Khác | Lỗi không thuộc các mục trên |

Trạng thái: **Mới · Đang xử lý · Đã sửa · Không phải lỗi**.

### 2.2 Mini app (route `/report`, startapp `baoloi`; lối vào: Cài đặt › Báo lỗi = 2 chạm, Trợ giúp › Báo lỗi)

| Chỗ | Câu |
|---|---|
| Dòng ở Cài đặt (ảnh 09) | «Báo lỗi» · phụ «Gửi lỗi gặp phải cho TrueNest» |
| Dòng ở Trợ giúp (ảnh 10) | «Báo lỗi» · phụ «Gõ /baoloi trong chat bot, hoặc báo ở đây» |
| Chọn loại (ảnh 11) | Tiêu đề «Báo lỗi» · «Chọn loại lỗi. Bước sau ghi chuyện xảy ra và thêm ảnh chụp nếu có.» · nhóm «Đã báo» · dòng «Lỗi bạn đã báo» |
| Mô tả (ảnh 12–13) | «Loại lỗi» + nút «Đổi» · «Chuyện gì xảy ra?» · gợi ý ô «Ví dụ: gửi bài căn 2PN Hải Châu, bot đọc giá 8 triệu thành 80 triệu» · dưới ô «Ghi bạn đang làm gì và chỗ nào sai.» · «Ảnh chụp màn hình (không bắt buộc, tối đa 3)» · ô «Thêm ảnh» |
| Khối tự kèm (Q6) | «Gửi kèm tự động»: «Mã môi giới» · «Màn đang mở» · «Tin bot gần nhất» · «Thao tác gần nhất» («{n} thao tác trong 30 phút qua») · «Phiên bản» |
| Nút đáy | «Gửi báo lỗi» (mờ khi ô mô tả trống) · lỗi gửi: «Gửi lại» |
| Gửi lỗi (ảnh 14) | «Chưa gửi được báo lỗi vì mất kết nối. Nội dung vẫn giữ nguyên, bạn bấm Gửi lại.» |
| Đã gửi (ảnh 15) | «Đã gửi báo lỗi #{số}» · «TrueNest sẽ xem và nhắn lại qua bot khi sửa xong.» · nút «Xem lỗi đã báo» |
| Lỗi đã báo (ảnh 16) | Tiêu đề «Lỗi đã báo» · dòng «#{số} · {loại}» · phụ «{giờ/ngày} · {mô tả}» · nhãn trạng thái |
| Rỗng (ảnh 17) | «Bạn chưa báo lỗi nào» · «Gặp lỗi thì gõ /baoloi trong chat bot, hoặc bấm Báo lỗi ở Trợ giúp.» |
| Chi tiết (ảnh 21) | «Gửi lúc {hh:mm} ngày {dd/mm} · từ chat bot / từ mini app» · «TrueNest trả lời» (ghi chú quản trị) · «Vẫn còn lỗi? Báo lại ›» |
| Đang tải / lỗi mạng / 401 (ảnh 18–20) | khung xương + câu chung có sẵn («Không tải được lỗi đã báo») |

### 2.3 Bot (lệnh `/baoloi`, có trong menu lệnh + trang Trợ giúp › Tất cả lệnh)

| # | Khi | Câu |
|---|---|---|
| B1 | Mô tả lệnh trong menu và Trợ giúp | Báo lỗi cho TrueNest |
| B2 | Gõ `/baoloi` | {Xưng hô} gặp lỗi gì? Chọn một mục bên dưới. Cần gửi kèm ảnh chụp màn hình thì bấm «📱 Báo lỗi trong app». — nút: 9 danh mục (2 nút/hàng) · «📱 Báo lỗi trong app» · «Huỷ» |
| B3 | Chọn một mục | Mục: {loại}. {Xưng hô} gõ một tin mô tả chuyện xảy ra: đang làm gì, chỗ nào sai. Gõ /huy để bỏ. |
| B4 | Nhận mô tả | Em đã nhận báo lỗi #{số} ({loại}). TrueNest sẽ xem và nhắn lại {xưng hô} khi sửa xong. — nút «📱 Xem lỗi đã báo» |
| B5 | `/huy` hoặc «Huỷ» | Đã huỷ báo lỗi. |
| B6 | Gửi ảnh khi đang chờ mô tả (Q3) | Em chưa kèm ảnh này vào báo lỗi. {Xưng hô} gõ mô tả trước; cần ảnh chụp màn hình thì bấm «📱 Báo lỗi trong app». |
| B7 | Đã sửa (Khanh lưu «Đã sửa») | ✅ Lỗi {xưng hô} báo #{số} ({loại}, ngày {dd/mm}) đã được sửa.{ « » + ghi chú} {Xưng hô} thử lại giúp em nhé. Vẫn còn lỗi thì gõ /baoloi. |
| B8 | (tuỳ Q4) Không phải lỗi | Lỗi {xưng hô} báo #{số} ({loại}): TrueNest kiểm tra thấy đây không phải lỗi hệ thống.{ « » + ghi chú} Cần hỏi thêm thì gõ /baoloi. |

Qua cầu Zalo/WhatsApp: tin hệ thống chỉ Telegram (quyết 02/12), nên `/baoloi` chỉ ở Telegram; B7/B8 chỉ gửi Telegram.

### 2.4 Bot ops (Khanh)

| # | Khi | Câu |
|---|---|---|
| O1 | Có báo lỗi mới | 🐞 Báo lỗi mới #{số} · {loại}<br>{tên môi giới} · mã {id}<br>Từ: mini app, màn {màn} / chat bot<br>«{mô tả, tối đa 300 ký tự}»<br>{n} ảnh chụp — nút «Mở báo lỗi» (mở `/admin/bugs/{số}`) · «Đang xử lý» |
| O2 | Bấm «Đang xử lý» | Đã chuyển #{số} sang «Đang xử lý». |
| O3 | Bản tin sáng ops, thêm một dòng | Báo lỗi: {n} mới · {m} đang xử lý |
| O4 | Không nhắn được môi giới (B7/B8) | Không nhắn được {tên môi giới} về báo lỗi #{số}: {lý do}. |

### 2.5 Quản trị (danh sách chung `/admin/bugs`, chi tiết một báo lỗi `/admin/bugs/:id`, mục mới trong `/admin/pilot/:id`; Quản trị › «Báo lỗi môi giới» · «{n} mới»)

| Chỗ | Câu |
|---|---|
| Danh sách (ảnh 23) | Tiêu đề «Báo lỗi môi giới» · chip «Mới · n» «Đang xử lý · n» «Đã sửa · n» «Không phải lỗi · n» «Tất cả · n» · dòng «#{số} · {loại}», phụ «{tên} · {mô tả}», bên phải giờ + nhãn |
| Rỗng (ảnh 24) | «Không có báo lỗi mới» · «Môi giới gửi báo lỗi bằng /baoloi hoặc từ mini app; bot ops nhắn bạn ngay khi có.» |
| Mục trong `/admin/pilot/:id` (ảnh 21b) | «Môi giới báo lỗi · {n}» (dòng: giờ + #số, danh mục, mô tả, nhãn; chạm mở chi tiết) · rỗng: «Môi giới này chưa báo lỗi nào.» · «Phản hồi · {n}» (dòng: giờ + «Ngày {1/3/7}», câu hỏi, câu trả lời hoặc «Chưa trả lời») · rỗng: «Chưa hỏi câu nào.» |
| Chi tiết (ảnh 25–26) | đầu màn «… · Xem môi giới ›» (mở `/admin/pilot/:id`) · «Mã {id} · gửi {giờ} từ mini app/chat bot» · «Máy tự kèm»: Màn đang mở, Tin bot gần nhất, Phiên bản · «Thao tác gần nhất» (5 dòng từ `intake_events` + mở màn) · «Trạng thái» 4 nút · «Ghi chú gửi môi giới (không bắt buộc)» · «Lưu «Đã sửa» hoặc «Không phải lỗi» thì bot nhắn môi giới, kèm ghi chú nếu có.» · nút đáy «Lưu trạng thái» |

Nối OPSLOG: nhánh `claude/opslog-0612-0320df` (bảng `ops_events`) CHƯA có trên main lúc làm mẫu (main 5cdb1216). Khi code: nếu đã gộp thì mỗi báo lỗi mới + mỗi lần đổi trạng thái ghi một dòng `ops_events`; chưa gộp thì để một hàm nối rỗng.

## 3. Nhắc riêng theo tiến độ ngày 1, 3, 7 (Khanh thêm 06/12)

Luật đề xuất: ngày N = ngày lịch thứ N sau ngày môi giới mở Daisy lần đầu, tính giờ Việt Nam; gửi 10:00 giờ VN (khung ban ngày, tôn trọng giờ yên lặng sẵn có của môi giới). Chỉ khi chế độ dùng thử bật, chỉ Telegram, tối đa 1 tin dùng thử/ngày; câu hỏi phản hồi (mục 4) đi CHUNG tin đó. Đã làm đủ 15 việc: không nêu việc còn thiếu, vẫn hỏi câu phản hồi. Bấm «Tắt thông báo này»: ngừng cả tin nhắc lẫn câu hỏi. Test: giả đồng hồ (thay hàm lấy giờ), kiểm ngày 0/1/2/3/7/8, 09:59/10:00 VN, đã gửi hôm nay thì không gửi lần hai.

| # | Khi | Câu |
|---|---|---|
| N1 | Ngày 1/3/7, còn việc | 📋 {Xưng hô} đã làm {x}/15 việc dùng thử TrueNest. Nên thử tiếp:<br>• {việc 1}<br>• {việc 2}<br>• {việc 3}<br>(rồi câu hỏi phản hồi của ngày, mục 4) — nút «📱 Mở Việc cần thử» (startapp `viecthu`) · «🔕 Tắt thông báo này» |
| N2 | Ngày 1/3/7, đã đủ | 🎉 {Xưng hô} đã thử đủ 15 việc. Cảm ơn {xưng hô}! (rồi câu hỏi phản hồi) — nút «🔕 Tắt thông báo này» |
| N3 | Bấm «Tắt thông báo này» | Đã tắt tin nhắc dùng thử. Bật lại ở Cài đặt thông báo. |
| N4 | Dòng mới ở Cài đặt thông báo | Nhắc việc dùng thử |

Chọn 1–3 việc «đáng làm nhất» (Q8): thứ tự cố định theo lối đi chính, bỏ việc bot tự làm (T13, T14) và T8: T1 → T2 → T3 → T4 → T5 → T7 → T11 → T6 → T10 → T15 → T9 → T12. Tên việc dùng đúng tên ở bảng mục 1.

## 4. Câu hỏi phản hồi qua bot (Khanh thêm 06/12; nguồn: kế hoạch mời mục 4.5 + 5.4)

Mỗi câu một tin; câu đầu đi kèm tin nhắc N1/N2, câu sau gửi ngay khi môi giới trả lời câu trước (là trả lời hội thoại, không tính thêm tin nhắc). Nút trả lời nhanh + nút «✍️ Gõ câu trả lời» (bot chờ chữ 10 phút như Q7). Lưu bảng riêng (mã môi giới, ngày 1/3/7, khoá câu, nút chọn, chữ, giờ), hiện ở `/admin/pilot/:id` mục «Phản hồi».

| # | Ngày | Câu hỏi | Nút |
|---|---|---|---|
| F1 | 1 và 3 | {Xưng hô} làm được gì với bot rồi? | Đăng được căn · Gửi được căn cho khách · Chưa làm được gì · ✍️ Gõ câu trả lời |
| F2 | 1 và 3 | Chỗ nào làm {xưng hô} muốn bỏ? | Bot đọc sai, phải sửa nhiều · Không biết bắt đầu từ đâu · Bot trả lời chậm · Không có chỗ nào · ✍️ Gõ câu trả lời |
| F3 | 7 | Sau đợt thử, {xưng hô} có dùng tiếp TrueNest không? | Dùng tiếp · Có thể · Không · ✍️ Gõ câu trả lời |
| F4 | 7 | Gói này đáng bao nhiêu mỗi tháng với {xưng hô}? | Dưới 100.000 ₫ · 100.000–200.000 ₫ · 200.000–500.000 ₫ · Trên 500.000 ₫ · ✍️ Gõ câu trả lời |
| F5 | 7 | Một tính năng {xưng hô} muốn có nhất là gì? | ✍️ Gõ câu trả lời · Bỏ qua |
| F6 | 7 | {Xưng hô} có thể giới thiệu TrueNest cho ai không? | Có · Chưa · ✍️ Gõ câu trả lời |
| F7 | Sau nút «✍️» | {Xưng hô} gõ câu trả lời trong một tin nhé. | — |
| F8 | Sau câu cuối của ngày | Em cảm ơn {xưng hô}! Gặp lỗi gì cứ gõ /baoloi. | — |

## 5. Tin nhóm thử nghiệm soạn sẵn (Khanh thêm 06/12) — bot KHÔNG tự đăng, bot vẫn không đọc/trả lời trong nhóm

Khanh lưu «Đã sửa» một báo lỗi, hoặc gõ lệnh ops `/thongbao <nội dung>` → bot ops gửi bản nháp cho Khanh. Bấm «Gửi vào nhóm» thì bot môi giới (Daisy, đã ở trong nhóm vì cổng nhóm) đăng đúng chữ đó; luật `_is_gate_group` (không đọc, không trả lời trong nhóm) giữ nguyên.

| # | Khi | Câu |
|---|---|---|
| G1 | Bản nháp sau «Đã sửa» (gửi Khanh qua bot ops) | 📝 Nháp tin cho nhóm thử nghiệm:<br><br>🔧 TrueNest vừa sửa: {tên danh mục} — {một dòng tóm tắt, Khanh sửa được}. Cảm ơn anh chị đã báo lỗi. Gặp lỗi khác cứ gõ /baoloi trong chat với Daisy nhé.<br><br>— nút «Gửi vào nhóm» · «Sửa chữ» · «Bỏ» |
| G2 | Bản nháp từ `/thongbao` | 📝 Nháp tin cho nhóm thử nghiệm:<br><br>{nội dung Khanh gõ} — cùng 3 nút |
| G3 | Bấm «Sửa chữ» | Gõ lại cả tin, em thay bản nháp. |
| G4 | Đã gửi | Đã gửi vào nhóm thử nghiệm lúc {hh:mm}. |
| G5 | Gửi không được | Không gửi được vào nhóm: {lý do}. Bản nháp vẫn giữ. |
| G6 | Bấm «Bỏ» | Đã bỏ bản nháp. |

Tin nhóm KHÔNG nêu tên môi giới đã báo (Q11).

## 6. Quyết định thêm (sau tin 06/12 của điều phối)

| # | Câu hỏi | Đề xuất | Phương án khác |
|---|---|---|---|
| Q8 | Chọn 1–3 việc nêu trong tin nhắc | Thứ tự cố định mục 3, nêu 3 việc | Chỉ 1 việc; hoặc theo việc nhiều môi giới khác đã làm |
| Q9 | Giờ gửi nhắc ngày 1/3/7 | 10:00 giờ VN | 9:00; hoặc ghép vào bản tin sáng |
| Q10 | Câu hỏi ngày 7 về giá (F4) | Hỏi bằng 4 mức tiền + gõ tự do | Bỏ câu giá, để cuộc gọi 10 phút ngày 7 |
| Q11 | Tin nhóm có nêu tên người báo lỗi | Không | Có, khi người đó đồng ý |
| Q12 | Bot nào đăng vào nhóm | Bot môi giới Daisy (đã trong nhóm) | Bot ops (phải thêm vào nhóm) |

Khanh 06/12: mọi nút tắt trong tin nhắc/thông báo dùng chữ «Tắt thông báo này» (thay «Tắt loại này», «Tắt nhắc này»); câu N3 giữ nguyên.

## 8. T13 — báo căn sẵn có khi nhập khách (lượt D; Khanh duyệt NGUYÊN VĂN 06/12)

Luật: môi giới tạo khách hoặc sửa nhu cầu, khách đủ khu vực + giá + số phòng ngủ, danh mục cho thuê của chính họ có ≥ 1 căn phù hợp
(`db/matching.py`, cùng danh sách màn `/clients/:id/matches`) → bot nhắn ngay; không có căn → không nhắn thêm. Mỗi cặp khách–căn
một lần, chung nhật ký với tin «căn mới phù hợp với khách». Theo cờ `notify_match`. Gửi được thì tính T13. Chỉ Telegram.

| # | Khi | Câu |
|---|---|---|
| M1 | Có căn phù hợp | 👥 Khách {tên khách} — {tóm tắt nhu cầu}. Danh mục cho thuê của {xưng hô} có {n} căn phù hợp:<br>1. {tên căn} — {giá}<br>… (tối đa 4 dòng)<br>và {n − 4} căn nữa (khi > 4) — nút «📱 Xem {n} căn phù hợp» (mở `/clients/{id}/matches`) · «Tắt thông báo này» |
| T13 | Câu hướng dẫn ở màn Việc cần thử (thay câu cũ khi lượt D lên) | Nhập khách đủ khu vực, giá, số phòng ngủ: bot báo ngay các căn phù hợp {xưng hô} đang có, và báo tiếp khi có căn mới. |

## 7. Chưa chụp / chưa kiểm
- Bàn phím mở trên ô mô tả (nút đáy ẩn khi ô focus theo luật 30/10) — không giả lập được trên Chromium, kiểm trên máy thật khi code.
- Ảnh trang chính dùng DB trống nên khối Hôm nay là trạng thái rỗng; dòng «Dùng thử» không đổi theo dữ liệu.
- Ảnh 22 (Quản trị) giả API quản trị trả rỗng: chỉ nhìn khối dòng Môi giới.
- Tin bot (mục 2.3, 2.4, 3, 4, 5) chưa dựng ảnh khung chat; duyệt câu theo bảng.
- «Giới hạn tin nhắc sẵn có» mỗi ngày: chưa tìm thấy trần chung trong code (chỉ thấy giờ yên lặng `QUIET_NIGHT` 22:00–07:00 ở `db/core.py`) — thiếu bằng chứng; khi code phải đọc lại đường gửi tin nhắc.
- Dòng «Nhắc việc dùng thử» ở Cài đặt thông báo chưa chụp.
