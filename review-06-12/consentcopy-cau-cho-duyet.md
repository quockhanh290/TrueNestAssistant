# CONSENTCOPY 06/12 — câu chờ Khanh duyệt (chỉ soạn, chưa sửa code)

Bản Anh của 3 câu màn đồng ý (đã vào code ở CONSENTCOPY): «chờ Khanh duyệt sáng».

Ý cần nói rõ ở mọi nơi: phí giới thiệu khách {rate} CHỈ tính cho khách giao dịch với môi giới thông qua hệ thống
TrueNest (khách TrueNest giới thiệu); KHÔNG tính cho khách của cá nhân môi giới mà môi giới tự quản lý trong TrueNest.

## 0. Hệ thống thật sự tính phí thế nào (đã đọc code `db/deal_source.py`, `db/deals.py`)

| Điểm | Code làm gì | Khớp ý trên? |
|---|---|---|
| Khách nào bị tính | `truenest_link()`: chỉ khi môi giới có một lần nhận số khách TrueNest (`renter_contact_intents.contact_released_at`) trong cửa sổ, và giao dịch ghi đúng khách đó (`client_id`) HOẶC căn đã báo «chốt» trên buổi xem của khách đó. Không khớp → `source="own"`, `fee_reason="own_client"`, phí 0. | Khớp: khách tự có của môi giới luôn 0 đồng. |
| Mốc bắt đầu cửa sổ | Tính từ lúc TrueNest **chuyển số khách cho môi giới** (`contact_released_at`), không phải «ngày đầu tiên hệ thống đưa khách tới» như điều 1.2. | Trước FEETEXT 06/12: LỆCH (chữ cũ «đưa khách tới»). Sau FEETEXT: điều 1.2 mini app + dk.034 landing ghi «ngày đầu tiên hệ thống TrueNest chuyển liên hệ của khách cho anh/chị» = đúng `contact_released_at` (lần chuyển số đầu tiên còn trong cửa sổ — code lấy lần chuyển MỚI NHẤT trong cửa sổ, `ORDER BY contact_released_at DESC`, nên nếu một khách được chuyển hai lần thì code tính từ lần sau, chữ nói lần đầu: còn lệch nhỏ). Logic không sửa. |
| Mốc kết thúc | Cửa sổ so với **lúc ghi giao dịch** trong app (`now`), không phải ngày ký hợp đồng. | Lệch nhẹ với «chốt trong vòng N ngày». Ghi giao dịch muộn sau N ngày → không tính phí. |
| Tỉ lệ | Đọc `TRUENEST_FEE_RATE` lúc ghi giao dịch, đóng băng trên deal (`fee_rate`). | Khớp. |
| Chế độ thử / công tắc tắt | `PILOT_MODE` bật → phí 0, chỉ ghi `fee_shadow_vnd`; `TRUENEST_FEE_ENABLED` tắt → phí 0. | Khớp với «giai đoạn thử chưa thu». |
| Khách TrueNest chốt căn bất kỳ | Khớp theo `client_id` thì tính dù căn nào, kể cả căn của chính môi giới. | Khớp điều 1.3, cần giữ trong câu mới. |
| Khách vốn là khách riêng của môi giới, sau đó lại đến qua TrueNest | Chưa kiểm: nếu lần nhận số qua TrueNest gắn vào client cũ thì code sẽ tính phí. | Chưa ai kiểm; cần đo trước khi hứa «khách của cá nhân tôi» không bao giờ bị tính. |

## 1. Bảng câu

| Nơi | Câu cũ nguyên văn | Câu mới đề xuất vi | Câu mới đề xuất en |
|---|---|---|---|
| (a) Mini app, Điều khoản sử dụng › điều phí 1.1 (`db/broker_terms.py` `articles`) | «Khách TrueNest» là khách tìm đến môi giới qua hệ thống TrueNest. | «Khách TrueNest» là khách giao dịch với <<pn>> thông qua hệ thống TrueNest, tức khách do TrueNest giới thiệu. Khách của cá nhân <<pn>> được quản lý thông qua hệ thống TrueNest không phải khách TrueNest. | A "TrueNest client" is a client who deals with you through the TrueNest system, that is, a client TrueNest introduces. Your own clients that you manage in the TrueNest system are not TrueNest clients. |
| (a) điều 1.2 | «Ngày giới thiệu» là ngày đầu tiên hệ thống TrueNest đưa khách tới <<pn>>. | «Ngày giới thiệu» là ngày đầu tiên hệ thống TrueNest chuyển liên hệ của khách cho <<pn>>. (khớp code) | The "introduction date" is the first date TrueNest passes the client's contact to you. |
| (a) điều 2.2 thêm câu mới (sau «Giao dịch chốt sau {win} ngày thì không tính phí.») | — | Khách của cá nhân <<pn>> được quản lý thông qua hệ thống TrueNest không bị tính phí. | Your own clients that you manage in the TrueNest system carry no fee. |
| (b) truenest.vn dk.033 | «Khách TrueNest» là khách tìm đến môi giới qua hệ thống TrueNest. | như (a) 1.1, xưng «anh/chị» | như (a) 1.1 |
| (b) dk.034 | «Ngày giới thiệu» là ngày đầu tiên hệ thống TrueNest đưa khách tới anh/chị. | như (a) 1.2 | như (a) 1.2 |
| (b) dk.037 | Mỗi giao dịch với khách TrueNest chốt trong vòng 90 ngày kể từ Ngày giới thiệu: anh/chị trả TrueNest phí bằng 30% hoa hồng anh/chị nhận được. | Giữ nguyên, thêm câu dk.038b như (a) 2.2 thêm. | Keep; add (a) 2.2 sentence. |
| (b) dk.028 | Gói Premium không miễn phí giới thiệu khách. Phí giới thiệu khách (30% hoa hồng) áp dụng cho mọi gói, kể cả Premium. | Gói Premium không miễn phí giới thiệu khách. Phí giới thiệu khách (30% hoa hồng) chỉ áp dụng cho khách giao dịch với anh/chị thông qua hệ thống TrueNest, ở mọi gói, kể cả Premium; khách của cá nhân anh/chị được quản lý thông qua hệ thống TrueNest không bị tính phí. | Premium does not waive the client introduction fee. The fee (30% of commission) applies only to clients who deal with you through the TrueNest system, on every plan including Premium; your own clients that you manage in the TrueNest system carry no fee. |
| (b) dk.031 | Dưới đây là nguyên văn điều khoản phí mà môi giới đã đồng ý trong mini app (Cài đặt › Điều khoản, phiên bản 2026-12-01). | Bỏ số phiên bản cố định, hoặc đọc phiên bản hiện hành (nếu làm FEEVERSION, số phiên bản sẽ đổi khi đổi phí). | Same. |
| (b) dk.043 / hd.043 | Không. Phí giới thiệu khách áp dụng cho mọi gói, kể cả Premium. | Không. Phí giới thiệu khách áp dụng cho mọi gói, kể cả Premium, nhưng chỉ với khách giao dịch với bạn thông qua hệ thống TrueNest. | No. The fee applies on every plan, including Premium, but only to clients who deal with you through the TrueNest system. |
| (b) idx.109 | Không. Phí giới thiệu chỉ áp dụng đối với khách do TrueNest kết nối theo đúng điều khoản. | Không. Phí giới thiệu chỉ áp dụng cho khách giao dịch với bạn thông qua hệ thống TrueNest. Khách của cá nhân bạn, kể cả khi bạn quản lý họ trong TrueNest, không bị tính phí. | No. The fee only applies to clients who deal with you through the TrueNest system. Your own clients, even when you manage them in TrueNest, carry no fee. |
| (c) account/consent_text.py T-START, T-HOLD, T-HOLD-SHORT, T-GRACE-DM, T-BRIDGE | Không câu nào nhắc phí (đã đọc cả 5). | Không cần sửa. | — |
| (d) Chính sách quyền riêng tư `docs/legal/current/privacy.vi.md` dòng 139 | …số điện thoại và địa chỉ chi tiết không đưa lên trang công khai. | …số điện thoại và địa chỉ chi tiết không đưa lên danh mục cho thuê của hệ thống TrueNest. (đổi văn bản → phải nâng PRIVACY_VERSION + chạy `scripts/legal/stamp_versions.py`) | …phone numbers and detailed addresses never go on the TrueNest rental catalogue. |
| (d) Mini app nút/thông báo ẩn căn (`webapp/static/v3/pages-listings.js`, `broker_text.py`): «Ẩn khỏi trang công khai», «Hiện lại trên trang công khai», «Đã ẩn {n} căn khỏi trang công khai. …» | (nguyên văn như cột trái) | CẦN KHANH QUYẾT: chỗ này nói trang Môi giới cá nhân `/m/` + kho, không phải danh mục chung. Đề xuất: «Ẩn khỏi danh mục cho thuê», «Hiện lại trên danh mục cho thuê», «Đã ẩn {n} căn khỏi danh mục cho thuê. …» | Hide from the rental catalogue / Show on the rental catalogue / Hid {n} listings from the rental catalogue. … |
| (d) `db/copylink.py:45` | Chưa có địa chỉ trang công khai. | Chưa có địa chỉ danh mục cho thuê. (cần xem lỗi này hiện cho ai) | — |
| (d) Đã xong trong CONSENTCOPY: T-SUM màn đồng ý | …không hiện trên trang công khai. | …không hiện trên danh mục cho thuê của hệ thống TrueNest. | …are not shown on the TrueNest rental catalogue. |

Ghi chú: mọi đổi ở (a) là đổi chữ Điều khoản phí → theo điều 6 cần phiên bản phí mới (xem mục FEEVERSION).
Đổi (d) privacy.vi.md cần nâng PRIVACY_VERSION, khiến mọi người đồng ý lại.


## 1b. Bổ sung: trang chủ và Hỏi đáp truenest.vn (`landing/src/strings.json`, khoá idx.* và hd.*)

idx.190 (vi + en) và mọi bản tiếng Anh trong file này: chế độ đêm 06/12 chọn câu ở cột đề xuất, «chờ Khanh duyệt sáng». Bảng này mới soạn, landing chưa sửa.

Đã quét mọi khoá idx.*/hd.* có `fee_rate`, `fee_window`, «30%», «phí giới thiệu». `{{n:fee_rate_pct}}`, `{{n:fee_window_days}}`
là số landing tự đọc từ Quản trị, giữ nguyên.

| Nơi | Câu cũ nguyên văn (vi / en) | Câu mới đề xuất vi | Câu mới đề xuất en |
|---|---|---|---|
| Trang chủ idx.190 (chú thích dấu * dưới bảng gói) | * Phí {{n:fee_rate_pct}}% áp dụng trên hoa hồng thực nhận đối với khách do TrueNest giới thiệu và chốt hợp đồng trong vòng {{n:fee_window_days}} ngày. / * A {{n:fee_rate_pct}}% fee applies to your actual commission for clients TrueNest introduced who sign within {{n:fee_window_days}} days. | * Phí {{n:fee_rate_pct}}% áp dụng trên hoa hồng thực nhận, chỉ với khách giao dịch với bạn thông qua hệ thống TrueNest (khách do TrueNest giới thiệu) và chốt trong vòng {{n:fee_window_days}} ngày. Khách của cá nhân bạn được quản lý trong TrueNest không bị tính phí. | * A {{n:fee_rate_pct}}% fee applies to your actual commission only for clients who deal with you through the TrueNest system (clients TrueNest introduces) and sign within {{n:fee_window_days}} days. Your own clients that you manage in TrueNest carry no fee. |
| Trang chủ idx.108 (câu hỏi) | Khách tôi tự tìm có bị tính phí giới thiệu không? / Do I pay a fee for clients I find myself? | Giữ nguyên. | Keep. |
| Trang chủ idx.109 | Không. Phí giới thiệu chỉ áp dụng đối với khách do TrueNest kết nối theo đúng điều khoản. / (en dài hơn vi, đang lệch nội dung) | xem bảng mục 1 (dòng idx.109) | xem bảng mục 1; en hiện lệch nghĩa với vi, sửa cùng lúc. |
| Hỏi đáp hd.038 | Phí giới thiệu khách {{n:fee_rate_pct}}% được tính như thế nào? | Giữ nguyên. | Keep. |
| Hỏi đáp hd.039 | Khi bạn chốt hợp đồng thuê với khách do TrueNest giới thiệu trong vòng {{n:fee_window_days}} ngày kể từ ngày giới thiệu, bạn trả TrueNest {{n:fee_rate_pct}}% số hoa hồng bạn nhận được. Phí tính trên hoa hồng, … kể cả căn của chính bạn. Giao dịch chốt sau {{n:fee_window_days}} ngày không tính phí.{{when:fee_waived}} … | Khi bạn chốt hợp đồng thuê với khách giao dịch với bạn thông qua hệ thống TrueNest (khách do TrueNest giới thiệu) trong vòng {{n:fee_window_days}} ngày kể từ ngày TrueNest chuyển liên hệ của khách cho bạn, bạn trả TrueNest {{n:fee_rate_pct}}% số hoa hồng bạn nhận được. (phần sau giữ nguyên) Khách của cá nhân bạn được quản lý trong TrueNest không bị tính phí. | When you close a lease with a client who deals with you through the TrueNest system (a client TrueNest introduces) within {{n:fee_window_days}} days of TrueNest passing you the client's contact, you pay TrueNest {{n:fee_rate_pct}}% of the commission you receive. (rest unchanged) Your own clients that you manage in TrueNest carry no fee. |
| Hỏi đáp hd.040 | Tôi có phải trả phí đối với khách do mình tự tìm không? | Tôi có phải trả phí với khách của mình mà tôi quản lý trong TrueNest không? | Do I pay a fee for my own clients that I manage in TrueNest? |
| Hỏi đáp hd.041 | Không. Phí chỉ áp dụng cho khách đến với bạn qua TrueNest. Khách bạn tự tìm và không đến qua TrueNest thì không tính phí, ở mọi gói. Riêng khách do TrueNest giới thiệu thì vẫn tính phí dù chốt căn nào, kể cả căn của bạn. | Không. Phí chỉ áp dụng cho khách giao dịch với bạn thông qua hệ thống TrueNest. Khách của cá nhân bạn, kể cả khi bạn quản lý họ trong TrueNest, không bị tính phí, ở mọi gói. Riêng khách do TrueNest giới thiệu thì vẫn tính phí dù chốt căn nào, kể cả căn của bạn. | No. The fee only applies to clients who deal with you through the TrueNest system. Your own clients, even when you manage them in TrueNest, carry no fee on any plan. A client TrueNest introduces carries the fee whichever home they take, including yours. |
| Hỏi đáp hd.042 / hd.043 | Sử dụng Premium có được miễn phí giới thiệu khách không? / Không. Phí giới thiệu khách áp dụng cho mọi gói, kể cả Premium. | hd.043 như bảng mục 1 (dòng dk.043 / hd.043). | như mục 1. |

Ghi chú: «ngày TrueNest chuyển liên hệ» là theo code hiện tại (`contact_released_at`); nếu Khanh muốn giữ «ngày giới thiệu» thì phải
đổi code, không đổi câu.

## FEEVERSION — câu đề xuất, CHƯA GỬI, chờ Khanh duyệt

Code FEEVERSION không gửi tin nào. Khi Quản trị đổi tỉ lệ hoặc số ngày tính phí, môi giới đã đồng ý bản cũ chỉ biết
khi bị từ chối lúc nhận khách TrueNest mới (câu có sẵn «Để nhận khách TrueNest, <<pn>> xem và đồng ý điều khoản
(1 phút).»). Đề xuất một tin Daisy gửi mỗi môi giới đã đồng ý bản cũ, ngay khi đổi (kèm nút mở /v3/terms):

| Mã | vi | en |
|---|---|---|
| T-FEECHANGE | TrueNest vừa đổi Điều khoản phí giới thiệu khách: phí {rate} hoa hồng, tính trong {days} ngày kể từ ngày giới thiệu. <<Pn>> đồng ý bản mới để tiếp tục nhận khách TrueNest mới. Khách đang dở luồng giữ nguyên. | TrueNest has changed the client introduction fee terms: {rate} of commission, counted for {days} days from the introduction. Please accept the new version to keep receiving new TrueNest clients. Clients already in progress are unaffected. |
| Nút | Xem và đồng ý | Review and accept |

## RECONSENT — câu bot gửi khi phiên bản đổi (chế độ đêm 06/12: code ĐANG DÙNG, «chờ Khanh duyệt sáng»)

| Trường hợp | Câu | Trạng thái |
|---|---|---|
| Nâng TOS_VERSION / PRIVACY_VERSION (Điều khoản sử dụng, Chính sách quyền riêng tư) | T-GRACE-DM, câu đã duyệt 04/12, nguyên văn: «TrueNest vừa có Điều khoản sử dụng và Chính sách quyền riêng tư mới. Anh/chị đọc và đồng ý trước ngày {dd/mm} để tiếp tục dùng Daisy.» | Dùng lại, không cần duyệt. |
| Đổi tỉ lệ hoặc số ngày tính phí (phiên bản phí FEEVERSION) | T-RECONSENT-FEE (= câu đề xuất mục FEEVERSION ở trên; RECONSENTPN 06/12: xưng hô theo môi giới, chưa chọn = «bạn») — vi: «TrueNest vừa đổi Điều khoản phí giới thiệu khách: phí {rate} hoa hồng, tính trong {days} ngày kể từ ngày giới thiệu. <<Pn>> đồng ý bản mới để tiếp tục nhận khách TrueNest mới. Khách đang dở luồng giữ nguyên.» — en: «TrueNest has changed the client introduction fee terms: {rate} of commission, counted for {days} days from the introduction. Please accept the new version to keep receiving new TrueNest clients. Clients already in progress are unaffected.» | «chờ Khanh duyệt sáng»; code `account/consent_text.py` đang dùng đúng câu này. |

Nút kèm cả hai tin: nút sẵn có của cổng (`terms_markup`, chữ «Đọc và đồng ý» / «Read and accept»).
