# RentInDanang đã có gì, và TrueNest lấy được gì

Tài liệu kiểm kê, chỉ đọc. Viết ngày 19/10/2026, lúc 10:05 giờ máy (Calgary, −06:00), tức 23:05 giờ Việt Nam.

**Nhãn dùng cho mọi khẳng định:**
- **[XM]**: đã xác minh, bằng đọc mã hoặc lệnh đọc.
- **[NG]**: nghi ngờ có căn cứ, chưa đo được tới đáy.
- **[CK]**: chưa ai kiểm.

**Nguồn số liệu:**
- Số trong tài liệu phần lớn lấy từ đợt đo B0 sáng 19/10 (09:40 giờ máy, 22:40 giờ VN). Chỗ nào dùng số này ghi "đo 19/10".
- Lần này tôi chạy thêm **một** lượt truy vấn chỉ đọc lên cơ sở dữ liệu (giờ đăng nhập, ngày gộp tin trùng, sự kiện trang gợi ý, kiểm AI). Chỗ nào dùng ghi "đo lại 19/10 tối".
- Ngoài ra có 4 lượt GET trang công khai.

**Bốn cái tên dùng trong tài liệu**, để khỏi nhắc tên tệp:
- **Worker quản trị**: API mà dashboard gọi, tên trên Cloudflare là booking-admin-api.
- **Worker đặt lịch**: API nhận form đặt lịch từ web, giữ người dùng, báo cáo, hợp đồng. Tên trên Cloudflare là rental-bookings.
- **Trang quản trị**: dashboard React chạy trên Pages, có hai bản booking-admin và booking-admin-cgq.
- **Web công khai**: danang-rentals.pages.dev.

Đường dẫn tệp và số dòng cụ thể nằm ở Phụ lục B.

---

## 0. Tóm tắt một trang

**RentInDanang là gì.** Một hệ thống cho người nước ngoài thuê nhà ở Đà Nẵng, gồm bốn khâu:
- Máy WSL cào bài đăng từ nhóm Facebook mỗi 10 phút.
- Máy lọc trùng, chấm điểm, rồi đẩy lên Cloudflare.
- Web công khai tiếng Anh cho khách xem căn, chọn danh sách ngắn và đặt lịch đi xem.
- Đội nội bộ (admin, người kiểm căn, người dẫn tour) xử lý lịch xem trên trang quản trị. Sau tour, khách chọn căn, rồi ký hợp đồng đại diện độc quyền.

**Hôm nay còn sống gì:**

| Phần | Tình trạng hôm nay | Nhãn |
|---|---|---|
| Thu lead tìm nhà từ nhóm Facebook | Sống: 988 lead, khoảng 37 lead mỗi ngày (374 lead trong 10 ngày 10–19/10) | [XM] đo 19/10 |
| Kho căn trên Cloudflare | Đứng từ 14/10. Khâu lấy ảnh kẹt từ 16/10 | [XM] đo 19/10 |
| Web công khai | Trả trang bình thường, nhưng dữ liệu đóng băng ở 2.542 căn | [XM] GET hôm nay |
| Trang quản trị, phần lịch xem | Chưa từng có khách thật. 5 lịch, toàn dữ liệu thử, tạo trước 05/10 | [XM] đo 19/10 |
| Trang quản trị, phần gộp tin trùng | Là phần duy nhất được dùng thật: 667 lần xác nhận gộp, ngày cuối 15/10 | [XM] đo lại 19/10 tối |
| Trang gợi ý /for-you | 3 trang, tạo ngày 09/10; sự kiện cuối ngày 11/10 | [XM] |
| Saved search | 1 dòng. Web công khai không có nút lưu tìm kiếm. Không có mã gửi thông báo | [XM] |

**TrueNest lấy gì.** Lấy **ý tưởng và cách đo**. Không lấy mã, không lấy dữ liệu cho khách.

Đáng lấy nhất cho dashboard admin của TrueNest:
1. **Bảng nhu cầu thị trường** (Demand Pulse). Chỉ dùng số gộp, nội bộ, theo quyết định của chủ dự án.
2. **Phễu từ lượt xem đến hợp đồng** (ý tưởng của màn Phase 1). Nhưng tính trên dữ liệu thật của TrueNest.
3. **Hàng chờ nghi trùng có so ảnh cạnh nhau** (ý tưởng của màn Dedup Audit). Chỉ cảnh báo, không gộp.
4. **Đo sự kiện trên trang gửi khách**: mở trang, bấm căn, bấm đặt lịch.

Không lấy:
- đăng nhập bằng mật khẩu (có lỗi bảo mật nặng, xem mục 9);
- quy trình người kiểm căn và người dẫn tour;
- gói upsell và hợp đồng;
- toàn bộ React.

**Năm phát hiện quan trọng về dashboard:**
1. **Hai worker băm mật khẩu theo hai cách khác nhau** [XM].
   - Tài khoản tạo trong trang quản trị được băm theo cách của worker đặt lịch.
   - Màn đăng nhập lại kiểm theo cách của worker quản trị.
   - Nên tài khoản mới tạo từ dashboard không đăng nhập được dashboard. Đổi mật khẩu thì hỏng chiều ngược lại.
2. **Bước "khách chọn căn sau tour" hỏng từ gốc** [XM].
   - Trang follow-up gửi form HTML thường.
   - Worker lại chỉ đọc JSON, và tên trường cũng lệch.
   - Khách bấm gửi sẽ nhận lỗi.
3. **Nhiều thao tác ghi công khai không cần đăng nhập** [XM]: ký hợp đồng, xác nhận báo cáo, chọn căn, đổi ngân sách của lead. Ai biết mã là làm được. Không chỗ nào giới hạn tần suất.
4. **"Bằng chứng giá rẻ hơn" chỉ khoá phía trình duyệt** [XM]. Link bài Facebook gốc nằm sẵn trong API công khai và trong tệp dữ liệu web: GET hôm nay đếm được 58 link facebook.com.
5. **Số liệu dùng thật gần như bằng 0, trừ gộp tin trùng** [XM]:
   - 985/988 lead chưa từng đổi trạng thái;
   - 0/121 lead do AI thêm được kiểm đúng/sai;
   - 0 dòng sửa căn trong lịch, 0 hợp đồng, 0 gói follow-up, 0 đơn CTV;
   - 88/98 lượt "mở trang gợi ý" rơi vào chính ngày tạo trang.

---

## 1. Quyết định chủ dự án đã chốt

Ghi đúng nguyên văn, nhận qua người điều phối ngày 19/10/2026.

1. **Kế hoạch B gồm cả 4 phần**: báo khi có căn khớp, trang gợi ý /for-you, web listing công khai, số liệu giá thị trường. Lời Khanh: *"Dùng được gì thì dùng hết, cần thì refactor nhỏ lại."*
2. **Pipeline RID kẹt ảnh**: để nguyên.
3. **Kho rental-images công khai**: giữ nguyên.
4. **Số lead**: nội bộ + dashboard admin.
5. **Không dùng**: tin và ảnh cào cho khách, đăng nhập admin RID, phần kéo Facebook, 142 toà nhà.

Hệ quả cho tài liệu này:
- Đề xuất ở mục 10 không có mục nào đưa tin cào, ảnh cào, tên hay liên hệ của người đăng Facebook ra cho môi giới thường hay khách.
- Số lead chỉ xuất hiện ở dashboard admin, dưới dạng số gộp.

---

## 2. Hạ tầng Cloudflare và dữ liệu

| Thành phần | Có gì | Hôm nay | Nhãn |
|---|---|---|---|
| D1 rental-db | 293 MB, 49 bảng: căn, lead, gộp trùng, lịch xem, người dùng, cầu nối Facebook | Phần lead ghi tới 19/10. Phần căn dừng 14/10 18:10 giờ máy | [XM] đo 19/10 |
| D1 sale-db | 24 MB, 19.413 tin mua bán | Ghi tới 18/10. Ngoài phạm vi cho thuê | [XM] đo 19/10 |
| R2 rental-images | 53.028 tệp, 5,87 GB, link công khai qua r2.dev | Web còn dùng. Ảnh do người kiểm căn tải lên cũng nằm ở đây, thư mục `booking-images/`, nên cũng công khai | [XM] đo 19/10 + đọc mã |
| R2 truenest-images | 58 tệp: 10 căn thử chép sang ngày 18/10 | Cần xoá khi thử xong | [XM] đo 19/10 |
| R2 rental-private, sale-images | 3 tệp / 98 tệp | Nội dung chưa xem | [CK] |
| Worker quản trị | Bản lên mạng cuối 12/10 07:47 UTC. Commit cuối của tệp trong repo: 11/10 11:24 UTC | Chạy | [XM]. Bản trên mạng có trùng mã trong repo không: [CK] |
| Worker đặt lịch | Bản lên mạng cuối 05/10. Repo không có tệp cấu hình riêng cho worker này | Chạy | [XM]. Gắn với cơ sở dữ liệu nào: [NG] là rental-db, vì các bảng nó ghi (bookings, users, sessions) đều nằm trong rental-db |
| Worker saved-searches | Bản lên mạng 05/10 | Chạy, nhưng mã đọc các cột không có trong bảng thật (xem mục 6) | [XM] mã / [NG] lỗi khi chạy |
| Pages | danang-rentals, booking-admin, booking-admin-cgq, rental-pipeline-dashboard, danang-rentals-map-preview, test-debug-123 | GET hôm nay: web công khai trả 200; trang quản trị trả 200; trang xem thử bản đồ trả 404 | [XM] |
| Máy WSL | rental.db 29.000 tin. Hẹn giờ 10 phút / 30 phút | Vẫn chạy. 15.291 bài chờ ảnh | [XM] đo 19/10 |
| Tên miền riêng | Không có. Chỉ dùng tên miền con miễn phí *.workers.dev và *.pages.dev | — | [XM] |

**Vì sao kho căn đứng** [XM, đo 19/10]:
- Tin mới không có ảnh nên không lên được mức 2, mức mà web hiển thị.
- Bước đồng bộ chỉ chạy khi số tin mức 2 ở máy và trên D1 lệch nhau. Hai bên đều 3.550 tin, nên bước này không bao giờ chạy.
- Theo quyết định 1.2, việc này để nguyên.

---

## 3. Web công khai

**Có gì** [XM, đọc mã + GET hôm nay]:
- Một trang HTML lớn bằng tiếng Anh, cộng tệp dữ liệu `listings-data.js`. GET hôm nay: tệp nặng 4,5 MB, có 2.542 căn. Chú thích trong mã còn ghi "~387KB", nên đã lỗi thời.
- Có bộ lọc, danh sách ngắn (shortlist), chi tiết căn, ảnh, so giá.
- Form đặt lịch gửi tên, SĐT, email, ngày muốn xem, số người, danh sách căn và câu hỏi tới worker đặt lịch.
- Có form ứng tuyển CTV.
- Mở thẳng một căn (`?listing=<id>`) thì gọi API công khai của worker quản trị.

**Không có** [XM, tìm trong mã]:
- nút lưu tìm kiếm hay "báo tôi khi có căn";
- đếm lượt xem trang (không có lời gọi nào tới API đếm lượt xem).

Vì vậy màn Phase 1 không bao giờ có số lượt xem thật (mục 5).

**Rủi ro:**
- Ảnh và tin là dữ liệu cào [XM].
- Tệp dữ liệu công khai chứa 58 link facebook.com và 55 khối "savings" (giá gốc rẻ hơn). Đếm bằng GET hôm nay, không in nội dung [XM].
- Web chỉ cho xem các link này sau khi khách đặt lịch, nhưng chỉ ẩn ở phía trình duyệt [XM]. Ai mở tệp dữ liệu cũng thấy.

**Với TrueNest:**
- Bố cục bộ lọc và cách mở thẳng một căn bằng API nhỏ (~2 KB thay vì tải cả kho) là ý tưởng đáng giữ.
- Mã thì không chép: một tệp hơn 4.000 dòng, màu viết thẳng mã hex, nạp script ngoài.

---

## 4. Trang gợi ý /for-you

**Cách chạy** [XM, đọc mã]:
- Admin bấm "Approve" ở màn Demand Pulse. Worker quản trị sinh một mã trang 12 ký tự và lưu danh sách căn đã ghép.
- Đường dẫn trang là `.../for-you/<mã>/` trên tên miền con của worker quản trị.
- Worker dựng trang ngay trên máy chủ:
  - tiêu đề là "**<tên Facebook của người đăng>**'s Da Nang home shortlist", câu chào "Hi <tên>";
  - tối đa 10 căn, ảnh lấy từ rental-images;
  - lý do chọn: ngân sách, số phòng, khu, thời hạn thuê;
  - có đổi ngôn ngữ phía trình duyệt.
- Nút "Book a tour" **không tạo lịch**. Nó chỉ chép sẵn câu "I'd like to arrange a tour…" để khách dán vào tin trả lời.
- Có form "refine": khách sửa ngân sách và số phòng. Không cần đăng nhập. Worker ghi đè ngân sách và số phòng của lead, rồi chọn lại 5 căn rẻ nhất trong ngân sách +10%.

**Số liệu** [XM]:
- 3 trang, 107 sự kiện (đo 19/10).
- Theo ngày (đo lại 19/10 tối):
  - 09/10: 88 lần mở, 2 lần bấm căn, 3 lần bấm đặt tour, 3 lần bấm xem thêm;
  - 10/10: 2 lần mở, 1 lần bấm căn;
  - 11/10: 8 lần mở.
  - Cộng lại: 98 + 3 + 3 + 3 = 107, khớp.

**Đọc số này thế nào** [NG]:
- 88/98 lần mở rơi vào chính ngày tạo trang. Mỗi lượt GET đều tính là một lần mở, kể cả admin xem thử và máy xem trước link của Messenger. Ngoài ra, khi admin bấm vào căn ngay trong dashboard, cũng ghi một "listing_clicked" vào cùng bảng.
- Cả 3 lead vẫn ở trạng thái "ready_to_send", dù luật tự đổi sang "contacted" hay "tour_booked" có trong mã. Nghĩa là không sự kiện nào đi qua đường tự đổi trạng thái.
- **Không có bằng chứng khách thật đã mở trang.**

**Rủi ro** [XM]:
- Trang công khai theo mã, hiện tên thật lấy từ Facebook của một người chưa đồng ý.
- Mã trang sinh bằng hàm ngẫu nhiên không dùng cho bảo mật (mục 9).

**Với TrueNest:** TrueNest đã có trang `/s/<token>` tương đương và tốt hơn. Có token, có hạn 30 ngày, có form đặt lịch thật tạo lịch "chờ xác nhận" cho môi giới, có giới hạn 3 lần trong 10 phút [XM]. Thứ đáng lấy chỉ là **cách đo sự kiện** (mở, bấm căn, bấm đặt lịch). Phải loại lượt xem trước link và lượt của chính môi giới.

---

## 5. Dashboard admin: review đầy đủ

### 5.1 Cách dashboard vận hành [XM]

- **Một trang React** trên Pages. Mọi nút bấm gọi một địa chỉ duy nhất là `POST /api/actions` của worker quản trị, kèm `{action, args}`. Mã phiên nằm trong `args.authToken` và được lưu ở localStorage của trình duyệt.
- **Worker quản trị** tự xử lý một phần trên D1, phần còn lại chuyển tiếp sang **worker đặt lịch**. Hai worker cùng đọc một bảng người dùng và một bảng phiên đăng nhập [NG, xem mục 2].
- **Ba vai trò**:
  - admin;
  - người kiểm căn (validator, CTV gọi điện xác minh);
  - người dẫn tour (tour_guide).
- **Kiểm quyền nằm ở hai tầng.** Worker quản trị kiểm vai trò. Với lịch xem, nó còn hỏi worker đặt lịch xem lịch đó có thuộc người này không. Danh sách lịch mà worker đặt lịch trả về đã lọc theo người được giao.
- **Giao diện ẩn nút theo vai trò** (chỉ admin thấy Users, Phase 1, Demand Pulse, Dedup Audit, Applications). Đây chỉ là ẩn trên màn hình; quyền thật kiểm ở máy chủ.

### 5.2 Từng màn

Cột "Dùng thật?" dựa trên số dòng trong bảng mà màn đó ghi. Số đo 19/10, cộng số đo lại tối 19/10.

| Màn | Trả lời câu hỏi gì cho admin | Đọc / ghi bảng nào, gọi action nào | Ai dùng | Dữ liệu thật | Dùng thật? |
|---|---|---|---|---|---|
| **Đăng nhập** | Tôi là ai, được làm gì | `login` (đọc users, ghi sessions), `verifySession`, `logout`, `changePassword` (ghi users) | Mọi vai trò | 3 người dùng (1 mỗi vai trò), tạo 05/10; 53 phiên | Có lúc đầu. Không phiên nào được tạo sau 11/10 (giải thích ở dưới bảng) [XM số học] |
| **Hàng đợi lịch xem** | Hôm nay có bao nhiêu yêu cầu xem nhà, đang ở bước nào | `listBookings`: chuyển tiếp lấy bookings, ghép thêm booking_meta và số căn đã xác minh từ listing_ops. Lọc theo 9 trạng thái, tìm theo tên/mã/ngày | Admin thấy tất cả; người khác chỉ thấy lịch được giao | 5 lịch: 2 đã kiểm, 1 khách đã xác nhận, 2 đã đi tour. Tạo trước 05/10 | Không. Toàn dữ liệu thử [XM] |
| **Chi tiết lịch + sửa căn** | Khách là ai, muốn xem căn nào, ai được giao, căn có đúng giá/phòng/thú cưng không | `getBookingWorkspace` (đọc booking_meta, listing_ops), `assignBooking`, `patchBooking`, `archiveBooking`, `saveBookingMeta`, `saveListing`, `removeListing`, `uploadListingImage` (ghi R2 công khai) | Xem: mọi vai trò được giao. Sửa căn: admin và người kiểm căn. Giao việc, đổi trạng thái, lưu trữ: chỉ admin | listing_ops 0 dòng; booking_meta 5 dòng | Không. Chưa lưu một căn nào [XM] |
| **Lịch trình tour** | Đi căn nào trước, bằng gì, mỗi chặng bao lâu | `saveItinerary`: ghi trường itinerary của bookings (chuyển tiếp) + booking_meta + listing_ops | Admin, người dẫn tour | Bảng itineraries 0 dòng. Trường itinerary của 5 lịch: [CK] | Không [XM theo listing_ops = 0] |
| **Báo cáo kiểm căn của CTV** | Người kiểm căn đã gọi chủ nhà chưa, giá/phòng có lệch không, có được thưởng 12 giờ không | `submitValidationReport` (bắt buộc ≥1 lần gọi; không gọi được thì bắt ghi lý do) → validation_reports, đổi lịch sang "validated", báo admin. `getValidationReports` | Gửi: admin, người kiểm căn. Xem: admin | 2 báo cáo, ngày 05/10 | Không. Dữ liệu thử [XM] |
| **Kết quả tour** | Tour có diễn ra không; nếu không thì vì sao | `submitTourOutcome` → tour_outcomes, đổi lịch sang "tour_completed" hoặc "tour_no_show", báo admin | Admin, người dẫn tour | 2 dòng, 05/10 | Không. Dữ liệu thử [XM] |
| **Gói follow-up / upsell / hợp đồng** | Sau tour, khách chọn căn nào, chấm người dẫn bao nhiêu sao, cần dịch vụ gì thêm, người dẫn có gạ làm riêng không | Follow-up: dashboard dựng HTML, `createFollowupPackage` lưu followup_packages và trả link công khai. Khách gửi form tới customer_choices. Upsell: `getUpsellSummary`/`saveUpsell` (upsell_ops). Hợp đồng: chỉ có API ở worker đặt lịch, **không có màn nào** | Admin | followup_packages 0; customer_choices 1 (ngày 03/10, sớm hơn mọi lịch xem); upsell_ops 0; contracts 0 | Không. Bước khách chọn căn **hỏng** (mục 9) [XM] |
| **Demand Pulse và lead** | Mỗi ngày bao nhiêu người tìm nhà trên các nhóm Facebook, ai "nóng", ai đã có căn ghép, ai đã được gửi trang gợi ý | `getDemandPulse` (gộp demand_leads theo ngày), `getDemandLeads` (trả **toàn bộ** lead một lần, kèm nguyên văn bài, tên người đăng, liên hệ, link bài; nối sự kiện trang gợi ý), `updateDemandLead`, `approveDemandLead`, `checkDemandLeadAi`, `trackPersonalizedLeadEvent` | Admin | 988 lead; 128 có liên hệ; 396 có căn ghép; nhóm điểm: 605 chưa xếp, 175 warm, 130 cold, 78 hot. Nguồn: 605 không ghi, 262 theo luật, 121 do AI | **Một nửa.** Lead vào đều mỗi ngày. Admin gần như không thao tác: 985 "new", 3 "ready_to_send"; 0/121 lead AI được kiểm [XM] |
| **Phase 1 Validation** | Mô hình có chạy không: bao nhiêu lịch, bao nhiêu tour, doanh thu, điểm đánh giá, tỉ lệ có nhu cầu thêm. Cổng: đủ 5 tour | `getPhase1Metrics` (chuyển tiếp: đọc bookings, tour_outcomes, customer_choices, pageviews), `updatePhase1Fields` (ghi giá đã trả, nhu cầu thêm) | Admin | 5 lịch, 2 tour, pageviews 1 dòng (05/10) | Không. Phễu "lượt xem → lịch" luôn gần 0, vì web không gửi lượt xem [XM] |
| **Dedup Audit** | Những bài nào là cùng một căn đăng lại; giữ bài nào; giá rẻ nhất là bao nhiêu | `getDedupAudit` (dựng cụm từ listings + image_phashes, có bộ đệm), `getDedupPhoto` (đọc ảnh R2), `confirmDedupMerge`, `mergeAsMultiVariant`, `undoDedupMerge` (có bản chụp để hoàn tác), `markDedupNotDuplicate`, `listConfirmedDedupMerges`, `getDedupMergeHistory`, `refreshDedupAuditCache`. Ghi listings, dedup_merge_confirmations, dedup_merge_snapshots, dedup_savings, dedup_overrides | Admin (kiểm hai lần: ở cổng và trong từng action) | 667 lần gộp: 07/10 5, 08/10 18, 09/10 9, 10/10 12, 11/10 140, 12/10 175, 13/10 174, 14/10 14, 15/10 120. Còn 937 bản chụp, 6 lần đánh dấu "không trùng", 549 tin giữ chờ duyệt, 62 dòng tiết kiệm | **Có.** Màn duy nhất được dùng thật, dày nhất từ 11/10 đến 15/10 [XM]. Gộp từ dashboard hay từ script: [NG] cả hai cùng ghi một bảng |
| **Đơn CTV** | Ai muốn làm người kiểm căn hoặc người dẫn tour, có xe không, nói tiếng gì, rành khu nào | `listCtvApplications`, `updateCtvApplication`. Duyệt xong phải bấm "Create role-based account" để mở form tạo người dùng bằng tay; API duyệt có tạo tài khoản sẵn, nhưng dashboard không dùng | Admin | ctv_applications 0 dòng | Không [XM] |
| **Thông báo** | Có lịch mới, báo cáo mới, tour xong chưa | `listNotifications` (chuyển tiếp: lấy theo **vai trò**, không theo người, 50 dòng gần nhất) | Mọi vai trò | 13 dòng, tất cả ngày 05/10 | Không [XM] |
| **Quản lý người dùng** | Đội có những ai; tạo tài khoản mới | `listUsers`, `createUser` (chuyển tiếp; cho tạo cả admin) | Admin | 3 người dùng | Không sau 05/10. Tài khoản tạo từ đây không đăng nhập được (mục 9) [XM] |

**Vì sao nói "không phiên nào được tạo sau 11/10"** [XM bằng số học, với giả định không ai sửa tay hạn phiên]:
- Hai worker đặt hạn phiên khác nhau:
  - worker quản trị: **7 ngày**;
  - worker đặt lịch: **30 ngày**.
- Hạn của 53 phiên (đo lại 19/10 tối):
  - 46 phiên hết hạn từ 04/11 đến 08/11. Chỉ khớp với hạn 30 ngày, tức tạo từ 05/10 đến 09/10 qua đường đăng nhập của worker đặt lịch.
  - 7 phiên còn lại hết hạn 05/10, 16/10 và 18/10.
- Nếu có ai đăng nhập dashboard từ 12/10 trở đi, phiên đó phải hết hạn từ 19/10 trở đi. Không có phiên nào như vậy.
- Vậy các lần gộp tin trùng 12–15/10 chạy bằng một phiên cũ còn hạn, hoặc chạy bằng script [NG].

### 5.3 Luồng nghiệp vụ từ khách đến hợp đồng

Ký hiệu: **Mã** = có mã chạy được · **Dữ liệu** = có dữ liệu thật (không phải thử) · ✗ = không có / hỏng.

```
 1. Khách xem web công khai, chọn danh sách ngắn
        Mã: có              Dữ liệu: không đo được (web không đếm lượt xem)
        │
 2. Khách gửi form đặt lịch xem  ──► bảng bookings, trạng thái "new", báo admin
        Mã: có (không kiểm đầu vào, không giới hạn tần suất)
        Dữ liệu: ✗ 5 lịch, đều là thử, ≤ 05/10
        │
 3. Admin giao người kiểm căn + người dẫn tour (trang quản trị)
        Mã: có              Dữ liệu: ✗
        │
 4. Người kiểm căn gọi chủ nhà, ghi từng lần gọi, nộp báo cáo   ──► "validated"
        Mã: có (thưởng nếu nộp trong 12 giờ)    Dữ liệu: ✗ 2 báo cáo thử
        │
 5. Admin gửi khách "báo cáo lịch trình" (trang HTML công khai)  ──► "report_sent"
        Mã: chỉ có API, KHÔNG có màn nào trong dashboard     Dữ liệu: ✗ 1 dòng thử
        │
 6. Khách bấm xác nhận trên trang báo cáo   ──► "customer_confirmed", mở SĐT khách cho người dẫn
        Mã: có, không cần đăng nhập     Dữ liệu: ✗ 1 lịch
        │
 7. Đi xem, người dẫn ghi kết quả   ──► "tour_completed" / "tour_no_show"
        Mã: có              Dữ liệu: ✗ 2 dòng thử
        │
 8. Admin tạo gói follow-up, gửi link cho khách
        Mã: có              Dữ liệu: ✗ 0 gói
        │
 9. Khách chọn căn, chấm sao, chọn dịch vụ thêm   ──► "property_chosen"
        Mã: ✗ HỎNG (form HTML gửi kiểu form, worker đọc JSON; tên trường lệch)
        Dữ liệu: ✗ 1 dòng, ngày 03/10, trước mọi lịch xem
        │
10. Ký hợp đồng đại diện độc quyền   ──► "confirmed"
        Mã: chỉ có API (tạo cần admin; ký KHÔNG cần đăng nhập). Không có màn nào.
        Dữ liệu: ✗ 0 hợp đồng
```

Nhánh phụ, chạy song song và là nhánh duy nhất có dữ liệu thật:

```
 Nhóm Facebook ──► lead tìm nhà (988, sống) ──► máy ghép căn (396 lead có căn)
   ──► admin "Approve" ──► trang /for-you (3 trang, 09/10) ──► khách "Copy tour request"
   ──► (không quay lại bước 2: không tạo lịch xem nào)
```

**Hai chỗ lệch trong thiết kế luồng** [XM]:
- **Thứ tự trạng thái lệch nhau.** Thanh tiến trình của dashboard đặt "confirmed" trước "tour_completed". Nhưng worker chỉ đặt "confirmed" khi khách ký hợp đồng, tức sau khi chọn căn.
- **SĐT khách đóng lại sau khi khách chọn căn.** Người dẫn tour thấy SĐT ở các trạng thái "customer_confirmed", "confirmed", "tour_completed". Sang "property_chosen" thì SĐT bị che lại.

Hai chỗ này trông giống tàn dư của lần viết mã, không phải chủ ý thiết kế [NG].

### 5.4 Nhận xét thiết kế (đã tách khỏi lỗi bảo mật)

- **Câu hỏi chính của dashboard là "lịch xem đang ở bước nào".** Mô hình RentInDanang là công ty tự đi dẫn khách. TrueNest là công cụ cho môi giới tự làm. Vì vậy phần lớn màn (giao CTV, báo cáo gọi điện, thưởng 12 giờ, đánh giá người dẫn, "người dẫn có gạ làm riêng không") **không có chỗ trong TrueNest** [XM theo mô hình hai bên].
- **Màn có giá trị nhất lại là màn phụ.** Dedup Audit được dùng thật. Demand Pulse có dữ liệu sống.
- **Demand Pulse ghi "Weekly trend" nhưng số là theo ngày.** Bốn chỉ số khác (nguồn cung, giấy tờ, thú cưng, trường học) luôn là 0. Bảng demand_pulse (3 dòng, tuần 11/10 có 4.769 bài) nằm đó nhưng màn không đọc [XM].
- **Lead tải hết một lần.** 988 dòng, mỗi dòng kèm nguyên văn bài, không phân trang [XM]. Khi lead lên vài nghìn, màn sẽ chậm dần [NG].
- **Luôn có trạng thái đang tải, rỗng và lỗi.** Có khung bọc lỗi cho từng khối. Hết phiên thì tự đăng xuất [XM]. Đây là điểm TrueNest cũng bắt buộc (luật 13 của repo), đã có sẵn.

### 5.5 TrueNest đã có gì tương đương

Đối chiếu repo TrueNestAssistant cộng phần chưa commit ở TrueNestMerge.

| Ở RentInDanang | Ở TrueNest | Nhãn |
|---|---|---|
| Đăng nhập mật khẩu, 3 vai trò | Mini app kiểm chữ ký initData của Telegram ở máy chủ. Admin là một tài khoản Telegram cố định | [XM] |
| Form đặt lịch trên web | Trang `/s/<token>`: tạo lịch "chờ xác nhận" gắn với môi giới, báo qua bot ngay. Kiểm tên và SĐT, chặn lặp, giới hạn 3 lần trong 10 phút theo IP và theo token | [XM] |
| Hàng đợi lịch, lịch trình | Lịch xem trong bot (`/viewings`) và mini app: chọn ngày giờ, chọn nhiều căn, nhắc trước giờ, hỏi phản hồi sau buổi xem, đánh dấu đã xem / không đến | [XM] |
| Kết quả tour | Phản hồi sau buổi xem, đánh dấu không đến | [XM] |
| Khách chọn căn → hợp đồng | Deal: hoa hồng, phí sàn, biên lai, nhật ký sửa/xoá deal cho admin (`/deallog`) | [XM] |
| Phase 1 Validation | `/metrics` trong bot: số môi giới, số tin, ghép khách, deal, hoa hồng, công nợ, deal chờ xác nhận, môi giới vi phạm. Chỉ ở dạng tin nhắn, **chưa có màn web** | [XM] |
| Báo tin sai / duyệt | `/baocao` trong bot. Có route web `GET /api/admin/reports` nhưng **chưa có màn nào gọi** | [XM] |
| Quản lý người dùng / chuyển gói | `/approve` (duyệt nâng cấp sau chuyển khoản), `/testtier` và khối chuyển gói thử cho admin trong Cài đặt của mini app | [XM] |
| Dedup Audit | Có dHash + pHash, cảnh báo trùng khi đăng (ngưỡng 1 ảnh gần giống). **Chưa có hàng chờ cho admin** | [XM] (theo bản rà 18/10, chưa đọc lại hôm nay) |
| Demand Pulse | **Chưa có** | [XM] (tìm trong mã) |
| Đo sự kiện trang gửi khách | `/s/` chỉ đếm tổng lượt xem trang. Chưa đếm bấm căn hay bấm đặt lịch | [XM] |
| Bảng mã chung, ảnh nhỏ | **Đã có trong TrueNestMerge, chưa commit**: tệp mã chung của căn và dữ liệu mã + bí danh; ảnh nhỏ trong phần ảnh, cộng script làm bù ảnh nhỏ và test | [XM] (git status) |

---

## 6. Saved search ("báo khi có căn khớp")

Có **hai bản viết** [XM]:

**1. Bản trong worker đặt lịch.**
- Lưu theo mã trình duyệt: tên, bộ lọc.
- Không giới hạn số lượng, không giới hạn tần suất. Mã sinh bằng hàm ngẫu nhiên thường.
- Bảng thật trên D1 khớp với bản này (cột browser_id, filters_json). Có 1 dòng, ngày 05/10.

**2. Worker riêng rental-saved-searches.**
- Viết cẩn thận hơn: danh sách trường lọc được phép, tối đa 20 tìm kiếm mỗi người, 10 lần lưu mỗi giờ, CORS theo danh sách tên miền, cookie ẩn danh.
- Nhưng mã đọc và ghi các cột `anon_id`, `criteria_json`, `notify_count`, mà bảng saved_searches thật không có. Nếu worker này gắn vào rental-db thì mọi lệnh sẽ lỗi [NG: tệp cấu hình của nó không có trong repo].

**Cả hai bản đều không gửi gì cho ai** [XM]:
- Không có email, Telegram hay đẩy thông báo. Không có lịch chạy định kỳ.
- "Báo căn mới" chỉ là đếm số căn mới khi người dùng tự quay lại hỏi.
- Web công khai không có nút lưu tìm kiếm.

**Với TrueNest** (quyết định 1.1 có phần này):
- Thứ lấy được là **danh sách trường lọc và hai giới hạn** (20 tìm kiếm, 10 lần mỗi giờ).
- Phần gửi phải viết mới trong bot, dùng chung luật ghép bot = web mà TrueNest đã có.

---

## 7. Ảnh, ảnh nhỏ, hash ảnh, gộp trùng

**RentInDanang** [XM, đo 19/10 + đọc mã]:
- Ảnh đặt theo bài: `grp/<mã bài>/<n>.jpg`.
- Ảnh nhỏ chỉ làm cho ảnh đầu, cạnh dài 800 px, trung bình khoảng 121 KB.
- 47.893 mã băm ảnh ở máy WSL, 11.366 trên D1.
- 2.959 cặp ảnh nghi trùng.

**Luật gộp** (theo bản rà 18/10, [XM] lúc đó):
- Cần ít nhất 3 ảnh trùng.
- Không gộp nếu mâu thuẫn số phòng ngủ, hoặc giá lệch quá 15%.
- Không bao giờ tự gộp khi chưa có người duyệt.
- Có bản chụp để hoàn tác.

**Màn Dedup Audit:**
- Cho admin xem ảnh hai bài cạnh nhau và so từng trường.
- Admin chọn bài giữ, chọn trường nào lấy từ bài nào, hoặc gộp thành "một căn nhiều biến thể".
- Hoàn tác được [XM].

**Hai điểm đáng chú ý:**
- Ảnh người kiểm căn chụp làm bằng chứng được tải vào kho công khai rental-images. Đường dẫn công khai viết cứng trong mã [XM].
- Đường dẫn ảnh trả về cho màn chi tiết lịch dựa vào một biến cấu hình mà tệp cấu hình trong repo không có. Ảnh có thể không hiện [NG: cấu hình trên mạng chưa xem].

**Với TrueNest:**
- Ảnh nhỏ đã có trong TrueNestMerge, chưa commit.
- Đáng lấy là ý tưởng của màn Dedup Audit, dưới dạng **hàng chờ nghi trùng chỉ để cảnh báo**. Lý do: nhiều môi giới có thể cùng cầm một căn thật, nên gộp sẽ đụng quyền sở hữu căn và hoa hồng (đã nêu trong bản rà 18/10).

---

## 8. Khu vực: đường, phường, toà nhà

Tóm theo bản rà 18/10. Lần này không đo lại.

- **RentInDanang** chỉ có 7 quận cũ cộng Hội An, cộng 10 phường trong một tệp nhỏ. Không có ranh giới phường [XM 18/10].
  - Danh sách đường có 6.232 khoá, gắn quận cũ và toạ độ.
  - Bảng đường có toạ độ ở máy WSL: 2.230 đường [XM đo 19/10].
  - Danh sách toà nhà có 312 toà; 142 toà chép từ trang của một đơn vị môi giới khác. Theo quyết định 1.5, không dùng.
- **Cách đo độ tin của từ khoá khi đoán quận** đáng học. Ví dụ: một từ khoá bị gán sai quận, đúng 0/89 lần.
- **TrueNest** đã có danh mục riêng, đầy đủ hơn, có nguồn: 94 đơn vị sau sáp nhập, 3.682 đường, 952 dự án/toà, lưu cả quận cũ và phường mới [XM 18/10].
- Bảng đường có toạ độ của RID chỉ có ích cho bản đồ khoanh vùng (đang cuối hàng chờ). Phải ghi nguồn OpenStreetMap theo giấy phép ODbL [NG: nguồn từng dòng chưa kiểm].

---

## 9. Lỗi và rủi ro

Chỗ ghi "worker quản trị, dòng N" là số dòng trong tệp mã ở repo. Bản đang chạy có thể khác, vì bản lên mạng mới hơn commit cuối [CK].

### 9.1 Bảo mật

| # | Lỗi | Ở đâu | Hậu quả | Nhãn |
|---|---|---|---|---|
| 1 | **Mật khẩu băm SHA-256 không muối**, hàm băm nhanh. Không giới hạn số lần thử đăng nhập | Worker quản trị, dòng 448–451, 562 (đăng nhập), 603–606 (đổi mật khẩu) | Lộ bảng người dùng là dò ra mật khẩu yếu rất nhanh. Dò trực tuyến cũng không bị chặn | [XM] |
| 2 | **Hai worker băm khác nhau.** Worker đặt lịch băm `bk$ + mật khẩu + $ + mã người dùng`, vẫn không có muối ngẫu nhiên. Worker quản trị băm thẳng mật khẩu | Worker đặt lịch, dòng 56, 313, 598. Worker quản trị, dòng 562 | Tạo người dùng từ dashboard (đi qua worker đặt lịch) thì không đăng nhập được dashboard. Đổi mật khẩu trong dashboard thì không đăng nhập được worker đặt lịch nữa | [XM] mã / [NG] chưa ai thử trên máy thật |
| 3 | **Mã phiên và mã công khai sinh bằng `Math.random`**, không phải bộ sinh số ngẫu nhiên cho bảo mật | Worker quản trị: mã phiên, dòng 566; mã trang /for-you, dòng 857–861. Worker đặt lịch: mã phiên, mã lịch, mã báo cáo, mã hợp đồng, dòng 12 và 58; mật khẩu tạm 8 ký tự, dòng 597; mã saved search, dòng 411 | Mã của worker đặt lịch gồm thời điểm tạo cộng 6 ký tự ngẫu nhiên, nên dễ đoán hơn nhiều so với độ dài trông thấy. Đoán được mã báo cáo hoặc mã hợp đồng thì làm được thao tác công khai ở mục 5 dưới đây | [XM] mã / [NG] mức dễ đoán thực tế |
| 4 | **API căn công khai trả link bài Facebook** (bài gốc và các bài trùng giá cao hơn). Web chỉ ẩn các link này phía trình duyệt cho tới khi khách đặt lịch | Worker quản trị, dòng 2244, 2250–2258. Web công khai, dòng 3213 | Lộ nguồn cào và tên người đăng. "Bằng chứng rẻ hơn" không còn là thứ chỉ khách đặt lịch mới thấy. Tệp dữ liệu công khai cũng có 58 link facebook.com (GET hôm nay) | [XM] |
| 5 | **Thao tác ghi công khai không cần đăng nhập**: xác nhận báo cáo, ký hợp đồng, gửi lựa chọn căn cho bất kỳ mã lịch nào, đặt lịch, ứng tuyển CTV, đếm lượt xem, ghi sự kiện trang gợi ý, sửa ngân sách và số phòng của lead qua "refine" | Worker đặt lịch, dòng 72–83 (danh sách đường công khai), 250–260, 273–282, 362–376. Worker quản trị, dòng 899–930, 2126–2129, 2270–2357 | Ai có mã là đổi được trạng thái lịch. Xác nhận báo cáo còn **mở SĐT khách cho người dẫn tour**. Chọn căn không kiểm mã lịch có thật hay không | [XM] |
| 6 | **Thiếu kiểm quyền theo người được giao** ở worker đặt lịch: xem báo cáo kiểm căn, xem/ghi lịch trình, xem hợp đồng, xem lựa chọn của khách theo mã lịch, đánh dấu đã đọc mọi thông báo | Worker đặt lịch, dòng 207–212, 215–230, 283–288, 297–301, 377–382 | Mọi người đã đăng nhập, kể cả người kiểm căn hay người dẫn tour không được giao, đọc được dữ liệu của mọi lịch nếu biết mã. Dashboard thì kiểm ở worker quản trị trước nên không lộ qua đường đó, nhưng gọi thẳng worker đặt lịch thì lộ | [XM] |
| 7 | **Thông báo theo vai trò, không theo người.** Thông báo duyệt CTV có ghi tên đăng nhập của người mới | Worker đặt lịch, dòng 291–296, 603 | Mọi người kiểm căn thấy thông báo của nhau | [XM] |
| 8 | **Trang /r/nextsteps/<mã lịch> công khai** in tên khách | Worker đặt lịch, dòng 74 (mẫu đường công khai khớp cả đường này), 513–545 | Đoán được mã lịch là thấy tên khách | [XM] |
| 9 | **Trang /for-you hiện tên Facebook thật** của người đăng tìm nhà, trên trang công khai theo mã | Worker quản trị, dòng 2496–2500, 3253, 3270 | Dữ liệu cá nhân của người chưa đồng ý | [XM] |
| 10 | **CORS mở cho mọi nơi** (`*`) ở cả hai worker. Worker saved-searches thì có danh sách tên miền | Worker quản trị, dòng 2103, 2161. Worker đặt lịch, dòng 5 | Mã phiên đi trong thân yêu cầu, không đi qua cookie, nên CORS mở không tự gây giả mạo yêu cầu. Cái hại thật là các API công khai ở mục 5 gọi được từ bất kỳ trang nào | [XM] |
| 11 | **Không có giới hạn tần suất ở đâu cả**: đăng nhập, đặt lịch, ứng tuyển, đếm lượt xem, refine | Tìm "rate limit / 429" trong hai worker: 0 kết quả | Dò mật khẩu; spam lịch giả; làm sai số Phase 1 | [XM] |
| 12 | **Mã phiên lưu ở localStorage** | Trang quản trị, dòng 86–100 | Một lỗi chèn mã trên cùng tên miền là lấy được phiên | [XM] |
| 13 | **Khoá API lộ trong HTML**: một khoá Google Maps viết thẳng trong thẻ script | Bản thiết kế thử rental-listings-app, dòng 590 (tôi đã che giá trị khi đọc) | Khoá trình duyệt của Maps vốn để công khai, nhưng phải giới hạn theo tên miền. Web công khai đang chạy không chứa khoá nào (GET hôm nay: 0). Bản thử này có đang chạy ở đâu không, và khoá có giới hạn tên miền không | [XM] có khoá / [CK] giới hạn và nơi chạy |
| 14 | **Lỗi nội bộ trả nguyên văn ra ngoài** | Worker quản trị, dòng 574, 2146. Worker đặt lịch, dòng 610 | Lộ cấu trúc bảng khi lỗi | [XM] |
| 15 | **Ảnh bằng chứng của người kiểm căn vào kho công khai** | Worker quản trị, dòng 1126, 1139 | Ảnh trong nhà khách hoặc chủ nhà có thể ai cũng xem được | [XM] |

Đã kiểm, **không** phải lỗi [XM]:
- Bộ lọc điểm lead ghép chuỗi vào câu SQL, nhưng đã chặn chỉ cho "hot" hoặc "warm" (worker quản trị, dòng 716–718).
- Các action của Dedup Audit kiểm admin hai lần.
- Các action ghi lịch đều kiểm vai trò và người được giao trước khi chuyển tiếp.

### 9.2 Thiết kế

| # | Lỗi | Ở đâu | Nhãn |
|---|---|---|---|
| D1 | **Bước khách chọn căn hỏng.** Trang follow-up gửi form HTML thường, kiểu form. Worker chỉ đọc JSON nên sẽ báo lỗi 500. Tên trường cũng lệch: form gửi `star_rating`, worker đọc `review_rating`. Trường `redirect_url` bị bỏ qua | Trang quản trị, dòng 230–241. Worker đặt lịch, dòng 362–369 | [XM] mã / [NG] chưa ai gửi thử |
| D2 | **Không có màn cho báo cáo gửi khách và cho hợp đồng.** Hai bước 5 và 10 trong luồng chỉ có API | Tìm trong trang quản trị: không có action nào cho hai bước này | [XM] |
| D3 | **Hai đường dẫn tới một lịch có hai luật quyền khác nhau.** Worker quản trị kiểm theo người được giao; worker đặt lịch ở mục 9.1 dòng 6 thì không | Như trên | [XM] |
| D4 | **Mỗi lượt xem API căn công khai chạy một lệnh sửa cấu trúc bảng** (thêm cột, bỏ qua nếu đã có) | Worker quản trị, dòng 2199 | [XM] |
| D5 | **Đếm "mở trang gợi ý" ở máy chủ cho mọi lượt GET.** Admin bấm thử trong dashboard cũng ghi "listing_clicked" vào cùng bảng | Worker quản trị, dòng 2436–2440. Trang quản trị, dòng 1520 | [XM] |
| D6 | **Thứ tự trạng thái** và **SĐT bị che lại sau khi khách chọn căn** (mục 5.3) | Trang quản trị, dòng 73–74. Worker đặt lịch, dòng 35 | [XM] |
| D7 | **Demand Pulse**: nhãn "theo tuần" nhưng số theo ngày; 4 chỉ số luôn bằng 0; bảng demand_pulse không được đọc | Worker quản trị, dòng 673–691 | [XM] |
| D8 | **Phase 1 không có số lượt xem thật**, vì web không gọi API đếm lượt xem | Tìm trong web công khai: 0 lời gọi | [XM] |
| D9 | **Hai bản saved search lệch cấu trúc bảng**; không bản nào gửi thông báo | Mục 6 | [XM] mã / [NG] lỗi khi chạy |
| D10 | **Bản đang chạy chưa chắc khớp repo.** Worker quản trị lên mạng 12/10 07:47 UTC, sau commit cuối của tệp (11/10 11:24 UTC). Worker đặt lịch lên mạng 05/10, nhưng tệp có commit ngày 07/10 | Lịch sử git, danh sách bản lên mạng | [XM] ngày / [CK] nội dung |

---

## 10. Bảng tận dụng cho TrueNest, kèm cổng kiểm

**Chuẩn chung cho mọi đề xuất:**
- Viết lại bằng Python thư viện chuẩn trong webapp hiện có, và JS thuần trong v2. Màu qua token, theo luật thiết kế của repo.
- Quyền admin kiểm ở máy chủ bằng chữ ký initData cộng mã admin.
- Luật đặt trong hàm dùng chung để bot và web ra cùng kết quả.
- Không chép React, không chép mã đăng nhập.

**Dashboard admin của TrueNest** đề xuất là **một mục "Quản trị"** chỉ hiện cho admin trong mini app. Trong đó có các trang con dưới đây, tối đa 2 chạm từ trang chính.

| # | Đề xuất | Lấy gì từ RID | Giá trị | Công sức | Cổng kiểm |
|---|---|---|---|---|---|
| A1 | **Trang "Tổng quan" admin** = bản web của `/metrics` (môi giới, tin, ghép khách, deal, hoa hồng, công nợ, cảnh báo) | Ý tưởng chia khối và chọn mốc 7/30/90 ngày của Phase 1 và Demand Pulse | Cao: Khanh hiện chỉ xem được bằng tin nhắn văn bản | Thấp: số đã có sẵn trong hàm tổng hợp của bot | (1) Bot và web gọi cùng một hàm tổng hợp; có test đối chiếu cùng số. (2) Người không phải admin gọi API thì nhận 403; có test. (3) Đối chiếu tay 3 con số với câu SQL chỉ đọc trên bản sao CSDL. (4) Chụp 390 px đủ 4 trạng thái |
| A2 | **Trang "Nhu cầu thị trường"** từ lead Facebook: số lead theo ngày, theo khu, theo khoảng ngân sách, theo số phòng | Phép gộp của Demand Pulse; 988 lead làm dữ liệu khởi đầu | Cao: biết khách đang tìm gì, giá bao nhiêu, để định cỡ bot khách và chọn khu | Vừa: xuất bảng gộp từ D1 (chỉ đọc) về TrueNest định kỳ | (1) Bảng nhập vào TrueNest **không có** cột định danh: không nguyên văn bài, không tên, không liên hệ, không link, không mã bài. Có test ghim danh sách cột. (2) Ô nào có dưới 10 lead thì gộp vào "khác". (3) Tổng theo ngày khớp với câu đếm trên D1 cùng ngày. (4) Chỉ admin thấy; không có đường nào từ bot hay trang của môi giới thường hay khách. (5) Ghi rõ nguồn và ngày cập nhật trên màn |
| A3 | **Trang "Giá thị trường"**: giá trung vị và khoảng p10–p90 theo khu × số phòng | Bảng giá trung vị của RID và cách tính lại từ tin không trùng | Vừa: mốc so giá khi TrueNest chưa đủ 5 căn so sánh | Thấp | (1) Mỗi ô n ≥ 10, kèm số n. (2) Ghi rõ là "giá chào trên Facebook, đến ngày X", không trộn với số của TrueNest. (3) Tạm thời chỉ hiện cho admin. Muốn cho môi giới hoặc trang `/s/` xem thì Khanh quyết riêng (câu hỏi 11.4) |
| A4 | **Phễu gửi khách → đặt lịch → đi xem → deal**, trên dữ liệu thật của TrueNest | Ý tưởng phễu và cổng "đủ N tour" của Phase 1 | Cao: cho biết TrueNest có tạo ra giao dịch không | Vừa: cần thêm đo sự kiện (A5) | (1) Mỗi bước định nghĩa bằng một câu SQL ghi trong mã; tổng từng bước không tăng dần theo phễu. (2) Đối chiếu với `/metrics`. (3) Không lẫn lượt của chính môi giới |
| A5 | **Đo sự kiện trên trang `/s/`**: mở trang, bấm căn, mở ảnh, bấm đặt lịch | Danh sách 4 sự kiện của trang gợi ý | Vừa: phục vụ A4, và cho môi giới biết khách có xem không | Thấp–vừa | (1) Sự kiện chỉ ghi mã trang, mã căn, loại, giờ; không IP, không thông tin người. (2) Bỏ lượt xem trước link: phân biệt GET của máy xem trước với lượt mở thật bằng một lời gọi từ trình duyệt sau khi trang hiện. (3) Có giới hạn tần suất. (4) Test: GET thô không tạo sự kiện "mở" |
| A6 | **Hàng chờ nghi trùng cho admin**, so ảnh hai căn cạnh nhau | Ý tưởng màn Dedup Audit và luật "≥3 ảnh, không mâu thuẫn phòng/giá 15%" | Vừa: bắt căn đăng trùng giữa nhiều môi giới | Vừa | (1) Không có đường nào tự gộp hay tự đặt "bản trùng của". (2) Đếm số cảnh báo theo luật cũ và luật mới trên bản sao CSDL, in cả hai. (3) Mỗi điều kiện có test phá thử. (4) Admin bấm "không trùng" thì cặp đó không hiện lại |
| A7 | **Màn "Báo tin sai"** cho admin (route đã có, chưa có màn) | Bố cục danh sách + chi tiết + quyết định của màn Đơn CTV | Vừa | Thấp | (1) Cùng dữ liệu với `/baocao`; test bot = web. (2) Nút gỡ phạt hỏi lại bằng `showConfirm` |
| A8 | **"Báo khi có căn khớp"** (kế hoạch B, phần 1) | Danh sách trường lọc, giới hạn 20 tìm kiếm và 10 lần mỗi giờ của worker saved-searches | Cao cho bot khách | Vừa: phần gửi phải viết mới | (1) Dùng chung luật ghép bot = web. (2) Test ghim danh sách trường và hai giới hạn. (3) Gửi thử một lần trên Telegram thật. (4) Không đọc D1 của RID |
| A9 | **Trang gợi ý cho khách** (kế hoạch B, phần 2) | Bố cục "vì sao chọn những căn này" và form "refine" | Vừa | Thấp: mở rộng `/s/` | (1) Không có tên người lạ trên trang. (2) Refine chỉ đổi tiêu chí của chính trang đó, có giới hạn tần suất. (3) Theo bốn trạng thái của repo |
| A10 | **Web listing công khai** (kế hoạch B, phần 3) | Bố cục bộ lọc, mở thẳng một căn bằng API nhỏ | Cao | Cao | (1) Chỉ căn đã qua gộp trùng; một căn thật là một mục, môi giới xếp theo chất lượng + giá (quyết định 19/10, câu 11.1); luật xếp là một hàm dùng chung có test. (2) Không có link Facebook, không SĐT chủ nhà, không ảnh từ rental-images: test tìm `facebook.com` và `r2.dev` của kho cũ trong dữ liệu xuất ra phải bằng 0. (3) API công khai không trả trường nào chưa có trên giao diện. (4) Chụp 390 px |

**Không đề xuất** [XM theo mô hình + quyết định 1.5]:
- đăng nhập mật khẩu và 3 vai trò;
- quy trình CTV gọi điện và thưởng 12 giờ;
- đánh giá người dẫn tour;
- gói upsell;
- hợp đồng đại diện độc quyền;
- toàn bộ mã React và JS của worker.

---

## 11. Câu hỏi còn mở

1. ~~Web công khai cần môi giới đồng ý từng căn, hay mặc định cho phép?~~ **Đã quyết 19/10:** căn của môi giới sau khi qua bước gộp trùng thì lên web. Mọi môi giới có căn đó đều đủ điều kiện, xếp theo điểm chất lượng tin cộng yếu tố giá: ưu tiên giá tốt nhất cho người thuê. Còn mở: trọng số giữa giá và chất lượng; hiện một hay nhiều môi giới cho một căn; môi giới có nút tắt không.
2. **Dựng web công khai trên Pages tĩnh (đẩy định kỳ như RID), hay phục vụ thẳng từ webapp hiện tại?**
   - Phục vụ từ webapp thì cần tên miền cố định, vì tunnel tạm đổi địa chỉ mỗi lần khởi động lại.
   - Pages tĩnh thì phải giữ thêm một bản sao dữ liệu.
3. **Lead Facebook nhập vào TrueNest ở mức nào?** Chỉ bảng gộp (đề xuất A2), hay giữ cả bản ghi từng lead trong một CSDL riêng chỉ admin đọc? Bản ghi từng lead có tên và liên hệ người thật.
4. **Giá thị trường (A3) có được hiện cho môi giới thường hay trên `/s/` không?** Quyết định 1.4 chỉ nói về số lead, chưa nói về giá.
5. **Có tắt hai đường ghi công khai nguy hiểm của RID không** (ký hợp đồng và xác nhận báo cáo không cần đăng nhập; API căn trả link Facebook)?
   - Theo quyết định 1.2, pipeline để nguyên. Nhưng hai đường này nằm ở worker, không ở pipeline.
   - Tắt đi là một lần ghi lên Cloudflare, cần Khanh duyệt riêng.
6. **Trang /for-you đang công khai, có tên Facebook thật của 3 người.** Giữ hay gỡ 3 trang đó? Gỡ cũng là thao tác ghi.
7. **Khoá Google Maps trong bản thiết kế thử**: có cần kiểm giới hạn tên miền và gỡ khỏi repo không?
8. **Dữ liệu đầu vào cho A2 lấy từ đâu?** Từ D1 (bản sao đồng bộ), hay thẳng từ rental.db ở máy WSL (nguồn gốc)? Hai bên đang khớp ở phần lead [NG], nhưng ở phần căn thì đã lệch nhau.

---

## 12. Chưa kiểm

- Bản worker đang chạy trên mạng có trùng với mã trong repo không, cho cả hai worker. Bản lên mạng mới hơn commit cuối.
- Worker đặt lịch và worker saved-searches gắn vào cơ sở dữ liệu nào (repo không có tệp cấu hình của hai worker này).
- Bước khách chọn căn (D1) và việc tài khoản mới không đăng nhập được (lỗi 9.1 số 2): mới suy từ mã. Không thử, vì thử là thao tác ghi.
- Các lần gộp tin trùng 12–15/10 chạy từ dashboard hay từ script.
- Trường lịch trình trong 5 lịch xem có nội dung không.
- Nội dung hai kho rental-private và sale-images.
- Khoá Google Maps có giới hạn tên miền không; bản thiết kế chứa nó có đang chạy ở đâu không.
- Trang xem thử bản đồ trả 404: bị gỡ, hay đường dẫn khác.
- Số lượt mở /for-you nào là của khách thật.
- Phía TrueNest:
  - Mức độ dùng thật (số lịch xem từ `/s/`, số deal) chưa đếm lần này, vì không mở CSDL của TrueNest.
  - Ngưỡng cảnh báo trùng ảnh dựa theo bản rà 18/10, chưa đọc lại.
- Màn Dedup Audit: tôi đọc danh sách action và các bảng nó ghi, chưa đọc từng dòng phần chọn trường khi gộp (khoảng 800 dòng).

---

## Phụ lục A. Lệnh đã chạy lần này

Tất cả chỉ đọc. Không sửa gì trong D:\RentInDanang. Không đăng nhập dashboard. Không gọi action ghi nào, không gọi POST tới worker.

1. Đọc hai báo cáo cũ:
   - báo cáo B0 (lấy đoạn bàn giao cuối của tệp hội thoại);
   - báo cáo rà 18/10.
   - Tệp báo cáo thứ hai được giao (a37d118…) rỗng, 0 byte.
2. Đọc mã bằng Read và Grep:
   - worker quản trị (khoảng 3.660 dòng): đọc hết phần đăng nhập, mọi action trừ thân các action gộp trùng, phần định tuyến, API căn công khai, refine, trang /for-you;
   - worker đặt lịch: đọc toàn bộ 613 dòng;
   - worker saved-searches: tìm theo mẫu;
   - trang quản trị: đọc phần định tuyến màn, đăng nhập, quản lý người dùng, đơn CTV, chi tiết lịch, lead; tìm mọi lời gọi `api.*`;
   - web công khai: tìm theo mẫu.
3. Một lượt `wrangler d1 execute rental-db --remote --json` qua script chặn từ khoá ghi, chỉ có 9 câu SELECT. Mỗi câu đếm theo một chiều:
   - phiên đăng nhập theo ngày hết hạn;
   - lần gộp theo ngày;
   - sự kiện /for-you theo ngày;
   - kiểm AI và nguồn lead;
   - thông báo theo ngày;
   - người dùng theo ngày tạo;
   - lần đánh dấu "không trùng" theo ngày;
   - tin giữ chờ duyệt theo ngày;
   - 3 dòng demand_pulse.
4. 4 lượt GET, không in nội dung, chỉ đếm mẫu:
   - danang-rentals.pages.dev;
   - booking-admin.pages.dev;
   - danang-rentals-map-preview.pages.dev (trả 404);
   - tệp dữ liệu `assets/listings-data.js` của web công khai.
   - Tôi **không** GET API căn công khai hay trang /for-you, vì mỗi lượt GET ở đó sẽ ghi lên D1: lệnh sửa cấu trúc bảng, sự kiện "mở trang".
5. Tìm khoá lộ trong 14 tệp HTML/JS của ts-spaces, cộng mã worker và dashboard. Chỉ đếm, giá trị khoá đã che.
6. `git log -1` cho 4 tệp mã; `git status` ở TrueNestMerge.

Tệp kết quả tạm:
- `C:\Users\quock\AppData\Local\Temp\claude\d--TrueNest-TrueNestAssistant\1b5767dc-7e70-451f-a1d5-106e1c723d1a\scratchpad\b0\usage.sql`
- `C:\Users\quock\AppData\Local\Temp\claude\d--TrueNest-TrueNestAssistant\1b5767dc-7e70-451f-a1d5-106e1c723d1a\scratchpad\b0\usage.json`

## Phụ lục B. Đường dẫn mã

**RentInDanang** (worktree `D:\RentInDanang\DanangRental-v2`, nhánh fix/pipeline-hardening):

| Tên trong tài liệu | Tệp |
|---|---|
| Worker quản trị | `dashboard\worker\worker.js` (cấu hình: `dashboard\worker\wrangler.toml`) |
| Worker đặt lịch | `rental-leads\workers\bookings\worker.js` |
| Worker saved-searches | `rental-leads\workers\saved-searches\worker.js` |
| Trang quản trị | `dashboard\app\client\src\App.tsx`, `api.ts`, `contract.ts` |
| Script đưa lên mạng | `dashboard\deploy\worker_version.py`, `dashboard\deploy\pages_deploy.py` |
| Web công khai | `ts-spaces\da-nang-rental-listings-v2\index.html` |
| Bản thiết kế có khoá Maps | `ts-spaces\rental-listings-app\index.html`, dòng 590 |

**Vị trí từng action trong worker quản trị:**

| Dòng | Action |
|---|---|
| 555 | login |
| 577 | verifySession |
| 582 | logout |
| 589 | changePassword |
| 613 | listUsers |
| 622 | createUser |
| 634 | listNotifications |
| 644, 655 | đơn CTV |
| 667 | getDemandPulse |
| 697 | getDemandLeads |
| 799 | updateDemandLead |
| 816 | checkDemandLeadAi |
| 837 | approveDemandLead |
| 880, 899 | sự kiện trang gợi ý |
| 932, 942 | Phase 1 |
| 954 | listBookings |
| 999 | getBookingWorkspace |
| 1025–1066 | metadata, giao việc, sửa, lưu trữ lịch |
| 1070 | saveListing |
| 1102 | removeListing |
| 1115 | uploadListingImage |
| 1143 | saveItinerary |
| 1175, 1199 | báo cáo kiểm căn |
| 1211 | submitTourOutcome |
| 1222 | createFollowupPackage |
| 1237 | getCustomerChoice |
| 1249, 1263 | upsell |
| 1280–2093 | 9 action gộp trùng |
| 2095–2155 | định tuyến |
| 2193 | API căn công khai |
| 2270 | refine |
| 2361 | trang /for-you |

**Vị trí trong trang quản trị:**

| Dòng | Phần |
|---|---|
| 219–242 | dựng HTML follow-up |
| 574 | chi tiết lịch |
| 1279 | danh sách lead |
| 1713 | Demand Pulse |
| 1825 | Phase 1 |
| 2327 | Dedup Audit |
| 2786 | đơn CTV |
| 2885 | đăng nhập |
| 2944–3173 | khung màn và quản lý người dùng |

**TrueNest** (`D:\TrueNest\TrueNestMerge`, phần chưa commit có trong git status):

| Phần | Tệp |
|---|---|
| Trang gửi khách và form đặt lịch | `webapp\share.py` (giới hạn tần suất dòng 28–48, đặt lịch dòng 949–992) |
| Lịch xem | `feat_viewings.py`, `db\viewings.py` |
| Admin | `feat_metrics.py` (`/metrics`, `/deallog`, `/baocao`), `feat_premium.py` (`/approve`, `/testtier`); route `GET /api/admin/reports`, `PUT /api/admin/test-tier` trong `webapp\server.py` |
| Chưa commit | `listing_codes.py`, `data\listing_codes.json`, `data\listing_aliases.json`, `scripts\backfill_thumbs.py`, `scripts\migrate_listing_codes.py`, cùng các test liên quan |
