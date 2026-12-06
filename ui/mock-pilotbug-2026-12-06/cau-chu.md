# PILOTBUG 06/12 — mẫu «Việc cần thử» + «Báo lỗi»: câu chữ chờ Khanh duyệt NGUYÊN VĂN

Ảnh: `ui/mock-pilotbug-2026-12-06/png/` (26 màn × sáng/tối = 52 ảnh 390×844, không vào git). Chụp lại:
`python ui/mock-pilotbug-2026-12-06/shoot.py <thư mục>` (máy chủ thật, DB tạm; màn mới là tuyến mẫu `mock.js`, chưa phải code).
`{xưng hô}` = anh/chị/bạn theo lựa chọn của môi giới (chưa chọn = «bạn»). Bot xưng «em» như các câu hiện có.

## 0. Quyết định cần Khanh chọn (đề xuất ghi trước)

| # | Câu hỏi | Đề xuất | Phương án khác |
|---|---|---|---|
| Q1 | Lối vào «Việc cần thử» ở trang chính | Nhóm riêng «Dùng thử» một dòng, nằm trên nhóm Quản lý, ghi «5/14 việc» (ảnh 01) — 1 chạm | Dòng trong khối Hôm nay; hoặc chỉ trong Cài đặt (2 chạm) |
| Q2 | Việc T8 «Trả lời 3 câu hỏi cuối tuần» (máy không đo được) | Hiện riêng nhóm «Không tự tích», không tính vào x/14 (ảnh 02/03) | Ẩn khỏi màn môi giới |
| Q3 | Đang chờ mô tả `/baoloi` mà môi giới gửi ẢNH vào chat | Không đọc ảnh đó như ảnh căn; trả câu B6, vẫn chờ mô tả. Ảnh chụp màn hình chỉ thêm được trong mini app | Ảnh gửi trong 2 phút được kèm vào báo lỗi (đụng luồng ảnh căn, rủi ro ghép nhầm) |
| Q4 | Đổi sang «Không phải lỗi» có nhắn môi giới không | Có, câu B9, kèm ghi chú nếu Khanh gõ | Không nhắn, chỉ hiện trong «Lỗi đã báo» |
| Q5 | 9 danh mục (mục 2.1) | Như bảng | Thêm/bớt/đổi tên |
| Q6 | Môi giới có thấy khối «Gửi kèm tự động» (mã môi giới, màn, tin bot gần nhất…) | Có, để họ biết máy gửi gì (ảnh 13) | Ẩn, chỉ quản trị thấy |
| Q7 | Chờ mô tả `/baoloi` bao lâu | 10 phút; quá hạn thì bỏ, không nhắn; tin sau đó đọc như bình thường | 30 phút |

## 1. Mini app — «Việc cần thử» (route `/trial`, startapp `viecthu`)

Chỉ hiện khi chế độ dùng thử đang bật (dòng ở trang chính ẩn; mở bằng link khi đã tắt → ảnh 08). Máy chủ chỉ trả tiến độ của chính môi giới đang đăng nhập (initData), dùng lại `core/pilot_progress.py`.

| Chỗ | Câu |
|---|---|
| Dòng trang chính (Q1) | Nhóm «Dùng thử» · dòng «Việc cần thử» · giá trị «{x}/{N} việc» |
| Tiêu đề | Việc cần thử |
| Ô đầu | «{x}/{N}» «việc đã làm» · «Máy tự tích khi bạn làm xong, không cần đánh dấu. Cập nhật lúc {hh:mm}.» |
| Ô đầu khi đủ | «Bạn đã thử đủ {N} việc. Cảm ơn bạn!» |
| Nhóm | «Chưa làm · {n}» · «Đã làm · {n}» · «Không tự tích» |
| Dòng đã làm | nhãn «Đã làm» · «{số} {đơn vị}» · dòng phụ «Lần đầu {dd/mm}» |
| Chân trang | «Đã làm mà chưa được tích? Báo lỗi ›» (mở Báo lỗi, loại Mini app hiển thị sai) |
| Rỗng/hết đợt | «Đợt dùng thử đã kết thúc» · «Cảm ơn bạn đã thử TrueNest. Mọi tính năng vẫn dùng bình thường.» · nút «Về trang chính» |
| Lỗi mạng / 401 | câu chung có sẵn của app: «Không tải được việc cần thử» + câu mạng có sẵn; «Phiên đã hết hạn…» |

Từng việc (tên cho môi giới KHÁC tên ở màn Quản trị — cần thêm trường `broker_label`/`broker_how`/nút vào `pilot_progress.TASKS`):

| Mã | Tên | Dòng phụ khi chưa làm | Nút (chữ bên phải) → nơi mở |
|---|---|---|---|
| T1 | Chuyển tiếp bài đăng vào bot | Chuyển tiếp một bài cho thuê từ Zalo hoặc Telegram vào chat bot. | Mở bot → chat bot |
| T2 | Xác nhận hoặc sửa thẻ căn | Bấm «Đúng rồi» dưới thẻ căn bot gửi, hoặc sửa một mục của căn. | Xem căn → `/listings` |
| T3 | Nhập một khách đang tìm căn | Thêm khách và nhu cầu: khu vực, giá, số phòng ngủ. | Thêm khách → `/clients/new` |
| T4 | Gửi link căn cho khách | Chọn căn rồi bấm Chia sẻ để tạo link gửi khách. | Chọn căn → `/listings` |
| T5 | Đặt một lịch xem | Ghi lịch xem cho khách, hoặc để khách tự đặt từ link. | Đặt lịch → `/viewings/new` |
| T6 | Đăng tìm căn với môi giới khác | Gửi nhu cầu của khách để môi giới khác có căn phù hợp báo lại. | Đăng tìm → `/xbroker` |
| T7 | Liên kết Zalo hoặc WhatsApp | Liên kết để chuyển tiếp bài từ Zalo hoặc WhatsApp về bot. | Liên kết → `/settings/bridges` |
| T8 | Trả lời 3 câu hỏi cuối tuần | TrueNest nhắn hỏi bạn vào cuối tuần. Việc này không tự tích. | (không nút) |
| T9 | Mở trang môi giới cá nhân | Trang gom các căn đang cho thuê của bạn, gửi một link cho khách. | Mở trang → `/settings/kho` |
| T10 | Ghi kết quả buổi xem hoặc giao dịch | Sau buổi xem, ghi khách thích căn nào, hoặc ghi giao dịch đã chốt. | Ghi kết quả → `/viewings` |
| T11 | Thêm bot vào nhóm Telegram của bạn | Bot đọc bài bạn đăng trong nhóm và tự lưu căn. | Thêm bot → link `t.me/<bot>?startgroup` |
| T12 | Gửi lại một căn cũ để cập nhật | Chuyển tiếp lại bài của căn đã có (ví dụ đổi giá), bot sẽ hỏi có cập nhật không. | Mở bot → chat bot |
| T13 | Nhận tin căn phù hợp với khách | Bot tự báo khi có căn mới phù hợp với khách bạn đã nhập. | Xem khách → `/clients` |
| T14 | Nhận bản tin sáng và nhắc lịch xem | Bot gửi bản tin mỗi sáng và nhắc trước giờ xem. | Bật nhắc → `/profile/notifications` |
| T15 | Cài mặc định khi đăng căn | Đặt sẵn cọc, thuê tối thiểu, thú cưng để bot khỏi hỏi lại. | Cài đặt → `/settings/defaults` |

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

### 2.5 Quản trị (route `/admin/bugs`, `/admin/bugs/:id`; Quản trị › «Báo lỗi môi giới» · «{n} mới»)

| Chỗ | Câu |
|---|---|
| Danh sách (ảnh 23) | Tiêu đề «Báo lỗi môi giới» · chip «Mới · n» «Đang xử lý · n» «Đã sửa · n» «Không phải lỗi · n» «Tất cả · n» · dòng «#{số} · {loại}», phụ «{tên} · {mô tả}», bên phải giờ + nhãn |
| Rỗng (ảnh 24) | «Không có báo lỗi mới» · «Môi giới gửi báo lỗi bằng /baoloi hoặc từ mini app; bot ops nhắn bạn ngay khi có.» |
| Chi tiết (ảnh 25–26) | «Mã {id} · gửi {giờ} từ mini app/chat bot» · «Máy tự kèm»: Màn đang mở, Tin bot gần nhất, Phiên bản · «Thao tác gần nhất» (5 dòng từ `intake_events` + mở màn) · «Trạng thái» 4 nút · «Ghi chú gửi môi giới (không bắt buộc)» · «Lưu «Đã sửa» hoặc «Không phải lỗi» thì bot nhắn môi giới, kèm ghi chú nếu có.» · nút đáy «Lưu trạng thái» |

Nối OPSLOG: nhánh `claude/opslog-0612-0320df` (bảng `ops_events`) CHƯA có trên main lúc làm mẫu (main 5cdb1216). Khi code: nếu đã gộp thì mỗi báo lỗi mới + mỗi lần đổi trạng thái ghi một dòng `ops_events`; chưa gộp thì để một hàm nối rỗng.

## 3. Chưa chụp / chưa kiểm
- Bàn phím mở trên ô mô tả (nút đáy ẩn khi ô focus theo luật 30/10) — không giả lập được trên Chromium, kiểm trên máy thật khi code.
- Ảnh trang chính dùng DB trống nên khối Hôm nay là trạng thái rỗng; dòng «Dùng thử» không đổi theo dữ liệu.
- Ảnh 22 (Quản trị) giả API quản trị trả rỗng: chỉ nhìn khối dòng Môi giới.
- Tin bot (mục 2.3, 2.4) chưa dựng ảnh chat.
