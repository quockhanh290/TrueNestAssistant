# Kế hoạch đợt mời môi giới dùng thử TrueNest trên staging (soạn 06/12/2026)

Viết cho Khanh. Chỉ đọc code và tài liệu có sẵn; chưa nhắn ai, chưa ghi DB, chưa deploy. Đọc ở nhánh `claude/pilot-invite-plan-834586` (HEAD `cd4f7e11`). **Bản sửa lần 2 (06/12): đợt 1 là 15–20 môi giới; lời mời do Khanh tự viết.**

Ba nhãn dùng xuyên suốt: **[đã xác minh]** (đọc code thật hoặc tài liệu có số), **[thiếu bằng chứng]** (có lý do tin nhưng chưa ai thấy tận mắt), **[chưa kiểm]** (chưa ai nhìn).

## 0. Tóm tắt một trang (bản sửa 06/12 sau khi Khanh trả lời: đợt 1 = 15–20 môi giới)

1. **Quy mô 15–20 người làm đổi ba thứ:** theo dõi bằng tay không còn đủ; ngân sách AI «tài khoản mới» ($1/ngày dùng chung) sẽ cạn ngay giờ đầu; và Khanh phải duyệt 15–20 yêu cầu vào nhóm. Chi tiết ở mục 2 và 5.
2. **Đề xuất chia đợt trong 15–20 người:** 5 người tối nay, 10–15 người sau 24 giờ (mục 2.4). Khanh quyết.
3. **Phải làm trước giờ mời (cổng bắt buộc mới):** nâng trần AI «tài khoản mới», thêm một dòng đếm «vào nhóm / đã mở bot» vào bản tin sáng, đo giá một lượt AI từ bảng gọi AI của staging (mục 2.3, 5.3).
4. **Điều kiện 29/11 (số đếm Radar, phương án A):** code đã gộp vào main (commit `c2474e40`) **[đã xác minh]**. Khanh nói phía Radar xong; tệp số đếm thật trên VPS tôi chưa nhìn được **[chưa kiểm]**, và nếu tệp cũ quá 3 giờ thì câu số đếm tự lặng lẽ đổi về câu điểm uy tín (mục 2.5).
5. **Lời mời Khanh tự viết.** Mục 4 giờ là «Lời mời cần nói được gì», kèm 4 phương án đền đáp có số.
6. **Dữ liệu thử:** `pilot_reset_staging.sh` chạy MỘT lần ngay trước giờ mời; sau đó mọi dữ liệu là của môi giới thật. Mục 9 mô tả script; mục 10 đề xuất cách giữ dữ liệu khi chuyển sang prod (DB prod mới trống, cần một đường chuyển riêng; chưa có công cụ).
7. Hành trình môi giới vẫn 9 bước, 2 bước chờ (mục 3). Các cổng ở mục 1 vẫn áp dụng.

---

## 1. Cổng sẵn sàng — làm xong cả bảng mới gửi lời mời đầu tiên

Cột «Ai» ghi người làm; «Đạt khi» là điều kiện nhìn thấy được, không phải lời tự khai.

| # | Mục | Cách kiểm | Ai | Đạt khi |
|---|---|---|---|---|
| G1 | **Câu từ chối cho người ngoài nhóm gửi được thật** | Dùng một tài khoản Telegram thứ hai KHÔNG ở trong nhóm, mở @truenest_assistant_stagingbot, bấm Bắt đầu rồi gửi một tin chữ, một ảnh, một lần bấm nút | Khanh (tài khoản phụ) + phiên đang sửa lỗi | Tài khoản phụ nhận đúng một câu «TrueNest đang mở thử cho môi giới trong nhóm thử nghiệm ạ.» kèm nút «Tham gia nhóm thử nghiệm»; **không** có dòng lỗi `rate_limit_args` mới trong `bot.log` sau lần thử |
| G2 | **Người trong nhóm được qua** | Tài khoản phụ xin vào nhóm, Khanh duyệt, rồi mở bot gửi tin | Khanh | Trong 1 phút sau khi được duyệt, bot trả lời bình thường (xem ghi chú dưới bảng về độ trễ) |
| G3 | **Người rời nhóm bị chặn lại, dữ liệu còn** | Tài khoản phụ rời nhóm, đợi 11 phút, gửi tin | Khanh | Nhận lại câu từ chối; vào lại nhóm thì dùng tiếp, căn cũ còn |
| G4 | **Nút «Không có căn hợp»** | Xem màn Danh sách môi giới và thẻ gợi ý căn có nút này chưa; bấm thử | Phiên ADMINBROKERS + Khanh duyệt chữ nút | Nút có trong build staging **và** chữ nút do Khanh duyệt nguyên văn. Hiện: chữ nút chưa duyệt, code lượt 3 chưa thấy gộp **[chưa kiểm]**. Có thể **hoãn** nếu Khanh chấp nhận đợt 1 chưa có nút này (xem câu hỏi Q3) |
| G5 | **Landing đọc số từ Quản trị** | Mở truenest.vn bản Việt và Anh ở 390px và máy tính; đổi thử một số ở Quản trị (với số không phải tiền) và xem landing đổi; tắt máy chủ app thử xem landing hiện số in sẵn | Phiên LANDING4 + Khanh | Số trên landing khớp Quản trị; công tắc nhóm bật thì nút «Tham gia nhóm thử nghiệm» hiện ở đáy trang; không còn chữ giá cũ. Lưu ý: truenest.vn đang đọc giá từ staging, **không đổi số tiền trên staging nếu chưa hỏi Khanh** |
| G6 | **Link /s/ của môi giới ngoài nhóm** | Xem mục dưới bảng. Thử: lấy một link /s/ do tài khoản thử đã gửi, cho tài khoản đó rời nhóm, mở link bằng trình duyệt ẩn danh | Khanh/điều phối | Quyết định rõ: link cũ còn mở hay không (xem Q4); khách mở link không thấy trang lỗi lạ |
| G7 | **Nhóm bật «duyệt từng người»** | Telegram › nhóm › Quản lý › Link mời › link `t.me/+P6x_t1ObSwxhYTg5` › «Request admin approval» đang bật | Khanh | Công tắc bật; tài khoản phụ xin vào thì Khanh thấy yêu cầu chờ |
| G8 | **Bot staging là quản trị viên nhóm** | Telegram › nhóm › Quản trị viên | Khanh | Thấy @truenest_assistant_stagingbot trong danh sách quản trị. Nếu không, kiểm thành viên có thể hỏng và code chỉ cho qua người đã xác nhận trong 24 giờ trước, **chặn mọi người còn lại** (`core/group_gate.py:32`) |
| G9 | **Mã nhóm và link mời đã nhập đúng** | Quản trị › Môi giới (hoặc Cài đặt): «Mã nhóm thử nghiệm» là `-1005734673709`, «Link mời» đúng link trên | Điều phối đọc, Khanh xác nhận | Hai ô khớp; công tắc «Chỉ môi giới trong nhóm thử nghiệm» bật. Công tắc bật mà thiếu mã nhóm thì chặn **cả** môi giới (`core/group_gate.py:112-114`) |
| G10 | **Ảnh và mô tả hai bot** | Mở hồ sơ bot trên điện thoại, ở tài khoản chưa Bắt đầu | Khanh | Mô tả Daisy hiện (tên «Daisy · Trợ lý ảo TrueNest» hoặc phương án B), mô tả ngắn hiện, có ảnh đại diện. Ngày 27/11 Khanh đã `--apply` mô tả; **ảnh đại diện và nhãn Ember «Homes from many agents» (commit 06/12) chưa thấy ai xác nhận đã đặt lên bot** **[chưa kiểm]** |
| G11 | **Bot ops báo lỗi về Khanh** | Xem tin 08:00 hôm qua đã tới chưa; gây một cảnh báo thử không hại (ví dụ lệnh của bot ops xem sức khoẻ) | Khanh + điều phối | Khanh nhận được bản tin sáng; Khanh biết lệnh xem số liệu 7 ngày (`metrics`). Chưa có báo khi **một môi giới gặp lỗi riêng** (xem mục 5.3) |
| G12 | **Sao lưu ngoài VPS** | Đã chạy `set-r2-keys.ps1` chưa | Khanh | Có dòng `last_ok sao luu`. Tài liệu 27/11 nói chưa có bản sao lưu nào ngoài VPS; tôi không đo được hôm nay **[chưa kiểm]**. Dữ liệu thật đầu tiên của môi giới chỉ nằm một máy nếu chưa làm |
| G13 | **Chế độ dùng thử bật** (`/pilotmode on`) | Bot staging, admin gõ lệnh **sau** khi dọn DB (mục 9; reset xoá chế độ này) | Khanh duyệt, admin gõ | Bot trả «đang bật». Không bật thì môi giới mới dính trần 10 căn/giờ ngay giờ đầu (`db/listing_rules.py:897`) |
| G14 | **Dọn dữ liệu giả trước khi mời** | Hỏi Khanh: `pilot_reset_staging.sh --yes` đã chạy chưa | Khanh duyệt, điều phối chạy | DB không còn căn và yêu cầu giả của tài khoản thử; nếu chưa dọn thì môi giới thật sẽ nhận báo «có khách hợp» từ khách giả. Đã có hạn chế là phải nối lại Zalo/WA của Kevin sau khi dọn. **Script xoá luôn cài đặt Quản trị (mã nhóm, link mời, trần AI): nhập lại, xem mục 9** |
| G15 | **Tên miền staging sống** | `curl https://staging.truenest.vn/api/health` | Điều phối | Trả 200. Tài liệu 03/12 nói đã chuyển, link /s/ gửi từ lúc chuyển trở đi sống bền |
| G17 | **Trần AI cho 20 người** | Đọc giá một lượt AI từ bảng gọi AI staging (chỉ đọc); nâng `AI_NEW_BROKER_DAILY_USD` | Điều phối + Khanh | Có số giá/lượt; quỹ mới × giá ≥ 20 × 30 lượt, hoặc Khanh chấp nhận cạn quỹ (mục 2.3) |
| G18 | **Số «vào nhóm / đã mở bot»** | Thêm một dòng vào bản tin sáng | Điều phối (code ~2–3 giờ ước lượng) | Bản tin sáng có dòng đó (mục 5.3) |
| G16 | **Điều khoản và chính sách** | Xem cờ `CONSENT_GATE_ENABLED` đang bật hay tắt trên staging | Khanh quyết | Quyết rõ bật hay tắt (Q5). Mặc định trong code là **tắt** (`db/settings.py:80`); văn bản pháp lý đang là bản nháp chưa luật sư duyệt |

**Ghi chú G2 (độ trễ):** kết quả «hợp lệ» nhớ 10 phút, «bị chặn» nhớ 1 phút (`core/group_gate.py:30-31`). Nên người vừa được duyệt có thể phải đợi tối đa 1 phút mới dùng được. Nếu họ thử trong 1 phút đó họ nhận câu từ chối rồi mới qua. Đã thiết kế như vậy; chỉ cần dặn trong tin mời «nếu bot báo chưa mở, đợi 1 phút bấm lại».

**Ghi chú G6 (link /s/):** trang khách `/s/` **không** gọi cổng nhóm; phía khách không bao giờ hỏi module này (`core/group_gate.py` phần đầu tệp ghi rõ, và `webapp/server.py:221-223` chỉ chặn đường API của môi giới). **[đã xác minh bằng đọc code]**. Hệ quả: môi giới rời nhóm vẫn có link /s/ cũ mở được cho khách; nhưng khách đặt lịch xem qua link đó rồi thì tin báo về môi giới sẽ bị chặn gửi (cửa gửi chung của bot kiểm nhóm, `tgkit/tg_rate_limit.py:134`). Nghĩa là khách đặt lịch, môi giới ngoài nhóm không nhận được tin. Trường hợp hiếm trong đợt 1 nhưng nên biết. **[thiếu bằng chứng: chưa chạy thật]**

---

## 2. Quy mô 15–20 môi giới: chọn người, tải, chia đợt

### 2.1 Chọn người

Trong `docs/pilot/`, `.coord/` và các ghi nhớ không có tên môi giới nào; Khanh có danh sách. Tiêu chí (đề xuất):
1. Đang đăng căn hằng ngày, có sẵn ≥ 10 bài trong tuần để chuyển tiếp; có ít nhất một khách đang tìm.
2. Dùng Telegram thường xuyên (nhắc lịch, phí, khớp liên môi giới chỉ qua Telegram).
3. Chịu nói thẳng khi thấy khó dùng; Khanh nhắn lại được trong ngày.
4. Trộn: người đăng nhóm Zalo (thử cầu Zalo) và nhóm Telegram (thử chuyển tiếp thẳng); người có khách và người chỉ có kho.
5. Hỏi mỗi người đăng ở nhóm Zalo hay Telegram và ghi lại (yêu cầu 29/11).

### 2.2 Tải duyệt vào nhóm

- Link mời bật «Request admin approval»: **mỗi người = 1 lần Khanh duyệt tay**, tức 15–20 lần. Telegram cho duyệt hàng loạt ở danh sách yêu cầu chờ, nên công sức là vài phút nếu Khanh ngồi duyệt một lượt, nhưng **độ trễ** mới là vấn đề: người bấm xin lúc Khanh bận sẽ nguội. **[thiếu bằng chứng: chưa ai đo]**
- Code: bot **có nhận** loại cập nhật `chat_join_request` (nằm trong danh sách nhận của bot, `bot.py:2913` qua `broker_clients/feat_tg_business.py:20`) nhưng **không có hàm xử lý nào** cho nó **[đã xác minh bằng tìm kiếm]**. Telegram tự báo cho quản trị viên nhóm khi có yêu cầu mới (thói quen của app); chưa ai xác nhận Khanh nhận được thông báo đó trên điện thoại **[chưa kiểm]**.
- **Đề xuất «chuông báo về bot ops»** (có/không?): khi có yêu cầu vào nhóm, bot ops nhắn Khanh «Có yêu cầu vào nhóm: <tên> (<số> yêu cầu chờ)» kèm nút duyệt/từ chối (Bot API có `approveChatJoinRequest`, bot phải là quản trị viên có quyền mời). Ước lượng của tôi (không đo): ~0,5–1 ngày code + test; rủi ro nhỏ vì chỉ thêm một hàm xử lý. Không làm cũng chấp nhận được **nếu** Khanh chủ động mở danh sách chờ mỗi vài giờ trong 2 ngày đầu. **Khuyến nghị: không làm trước giờ mời**, nhờ thông báo gốc của Telegram; làm sau nếu thấy người chờ > 1 giờ.
- Không nên tự duyệt: link công khai trên landing, nên duyệt tay là lớp lọc duy nhất.

### 2.3 Trần chi phí AI và tải máy cho 20 người chuyển tiếp hàng loạt

Đã đọc `ai/ai_budget.py` (hàm `_check`) và `db/settings.py:192-217`:

| Trần | Giá trị mặc định | Áp cho |
|---|---|---|
| Ngân sách AI toàn hệ thống | **5 USD/ngày** (`AI_DAILY_BUDGET_USD`) | mọi người, kể cả khách |
| Ngân sách «tài khoản mới» | **1 USD/ngày, DÙNG CHUNG** (`AI_NEW_BROKER_DAILY_USD`) | mọi môi giới chưa có căn hoàn chỉnh nào |
| Số lượt AI mỗi người, tài khoản mới | **30/ngày** (`AI_NEW_BROKER_DAILY_CAP`) | từng người |
| Số lượt AI mỗi người, đã có căn hoàn chỉnh | 100/ngày (`AI_BROKER_DAILY_CAP`) | từng người |
| Số căn tạo mỗi giờ | gói Free 10, gói Premium 30 (`db/listing_rules.py:897`); `PILOT_MODE` bật thì mọi người tính Premium (`db/gate.py:155`) | từng người |

**Điểm nghẽn:** 20 người cùng bắt đầu trong vòng vài giờ đều «mới», nên cùng rút một quỹ 1 USD. Trần 30 lượt/người cho tối đa 600 lượt toàn nhóm. Chạm trần quỹ thì bot **lặng lẽ** chuyển sang bộ đọc luật (chất lượng đọc bài giảm), môi giới không được báo. Quỹ này tự hết «mới» khi người đó có căn hoàn chỉnh đầu tiên, nhưng chính căn đầu mới cần AI.

**Số tôi chưa đo được:** giá tiền của một lượt AI đọc bài. Tài liệu 27/11 chỉ ghi chi phí staging 5 ngày dưới 0,01 USD/ngày, quá ít tải để suy ra. Phép tính điều kiện (không phải số đo): nếu một lượt giá G USD thì 600 lượt cần 600×G; cạn quỹ 1 USD khi G > 0,0017. Vì vậy **trước giờ mời, điều phối đọc (chỉ đọc) bảng gọi AI của staging để lấy giá trung bình một lượt đọc bài**, rồi nhân.

**Đề xuất (Khanh quyết, ghi cài đặt):** nâng `AI_NEW_BROKER_DAILY_USD` từ 1 lên khoảng 5 và `AI_DAILY_BUDGET_USD` lên khoảng 10 cho 2 ngày đầu, theo dõi chi phí ở bản tin sáng (đã có dòng «Chi phí AI hôm qua», «tài khoản chạm trần riêng»). Chi phí tối đa thêm: 10 USD/ngày × 2 ngày; đây là trần, không phải dự báo.

**Tải máy:** số đo ngày 27/11 trên VPS: RAM còn 5,6 GB, đĩa còn 60 GB (22% dùng), p95 mini app 4,55 giây khi chỉ vài tài khoản thử. Chưa đo ở tải 20 người **[chưa kiểm]**. Ước lượng thô của tôi (không đo): 20 người × 10–20 căn × ~5 ảnh = 1.000–2.000 ảnh tải vào trong vài giờ; mỗi ảnh có vector (dịch vụ `embed`) và thu nhỏ. Mong đợi: chậm hơn chứ không sập, nhưng **cần một lần chạy thử tải nhỏ** (điều phối) hoặc ít nhất theo dõi `bot.log`/`webapp.log` mỗi giờ trong 3 giờ đầu. Giới hạn nhắn của bot: bộ pha tốc độ tin gửi đi của bot (`tgkit/tg_rate_limit.py`) tự dàn tin nên 20 người cùng nhận tin chậm vài giây, không bị Telegram chặn **[thiếu bằng chứng]**.

### 2.4 Có chia đợt nhỏ không — đề xuất: CÓ

- **Đợt 1a tối nay: 5 người** (chọn người dễ tính, trộn Zalo/Telegram). **Đợt 1b sau ≥ 24 giờ: 10–15 người còn lại.**
- Lý do (từ code và số đo):
  1. Lỗi lần đầu bao giờ cũng có (câu từ chối vừa gặp TypeError ngay hôm nay). 5 người gặp lỗi tốt hơn 20 người gặp lỗi.
  2. Quỹ AI dùng chung bị chia cho ít người hơn; thấy giá thật một lượt rồi mới mở cho đông.
  3. Khanh duyệt vào nhóm và trả lời hỗ trợ theo từng nhóm 5 người, không dồn một đêm.
  4. Hành trình có 2 bước chờ; người đợt 1b có thời gian đọc lại lời mời đã chỉnh theo phản hồi đợt 1a.
- Điều kiện sang 1b (đề xuất): ≥ 3/5 người lưu được ≥ 3 căn; không mất/sai dữ liệu; không còn lỗi chặn đường chính; chi phí AI ngày đầu dưới 40% trần mới đặt.
- Ngược lại, lý do **không** chia: Khanh muốn tạo cảm giác «nhóm thử cùng lúc» để họ trao đổi với nhau. Có thể giữ cảm giác đó bằng cách cho cả 20 người vào nhóm ngay, nhưng chỉ nhắn «mở bot» cho nhóm 5 trước. Khanh quyết.

### 2.5 Điều kiện 29/11 «xong số đếm Radar (phương án A) rồi mới mời»

Bằng chứng tìm được:
- **Code đã gộp vào main** (commit `c2474e40` «Gop DEMANDHOOK fcaef228: cau so nguoi tim thue sau dang ky, khoi so dem trong ban tin sang, ma khu trong link moi…», là tổ tiên của HEAD) **[đã xác minh]**. Sau đăng ký, bot hiện câu «7 ngày qua có N người đang tìm thuê…» thay câu điểm uy tín **khi có tệp số đếm hợp lệ** (`bot.py:620` `_onboard2_finish` gọi `demand_counts.onboarding_text`, `db/demand_counts.py:370`).
- Tệp số đếm do Radar xuất ở `/var/lib/radar-export/demand_counts.json` (`db/demand_counts.py:19`), phải đúng schema 1 và **không cũ hơn 3 giờ** (`MAX_AGE_SECONDS`, dòng 20) nếu không thì bot **âm thầm** dùng câu cũ **[đã xác minh bằng đọc code]**.
- Việc phía Radar xuất tệp mỗi giờ: Khanh nói đã xong; tôi **không** thấy bằng chứng trong repo này (việc ở phiên Radar). **[chưa kiểm]**
- Đánh dấu: **đạt phần code**; **phần dữ liệu cần điều phối kiểm một lần trước giờ mời**: tệp có trên VPS không, `generated_at` trong 3 giờ gần nhất không. Lệnh chỉ-đọc: xem thời gian sửa tệp trên VPS.

---

## 3. Hành trình môi giới từ lúc nhận lời mời

Đối chiếu code HEAD `cd4f7e11`. Bước «của họ» là việc họ phải bấm; bước «chờ» là việc ngoài tay họ.

| Bước | Họ làm gì | Bot/Khanh làm gì | Dễ kẹt |
|---|---|---|---|
| 1 | Nhận tin mời, bấm link landing hoặc link nhóm | — | Link nhóm công khai nên ai cũng xin vào được; tốt nhờ bật duyệt |
| 2 | Xin vào nhóm «TrueNest – Môi giới thử nghiệm» | Khanh nhận yêu cầu | **Khanh duyệt chậm là điểm rớt số 1**; với 15–20 người là 15–20 lần duyệt tay. Bot nhận loại cập nhật `chat_join_request` (`bot.py:2913`) nhưng **không có hàm xử lý** (mục 2.2). **[thiếu bằng chứng: chưa xác nhận Khanh có báo yêu cầu chờ ở điện thoại]** |
| 3 | **Chờ** được duyệt | Khanh duyệt | Telegram thường tự báo người xin khi được duyệt; chưa ai thử trong nhóm này **[chưa kiểm]** |
| 4 | Mở @truenest_assistant_stagingbot, bấm Bắt đầu (`bot.py:476` `cmd_start`) | Nếu chưa vào nhóm: câu từ chối + nút Tham gia (`core/group_gate.py:386`) | Mở bot **trước** khi được duyệt thì nhận câu từ chối, tưởng hỏng. Dặn trong tin mời: «vào nhóm xong mới mở bot» |
| 5 | Chọn Anh hoặc Chị (`bot.py:575` `_onboard2_start`, nút `onboard2:pronoun`) | Bot giới thiệu 3 việc | — |
| 6 | Gõ số điện thoại hoặc Bỏ qua (`bot.py:594`) | Số sai định dạng thì bot hỏi lại (`bot.py:669`) | Gõ số kiểu «0905 123 456» có thể bị từ chối **[thiếu bằng chứng]** |
| 7 | (nếu cờ bật) Tích 2 ô, bấm «Tôi đồng ý» | Mini app mở màn điều khoản | Nếu bật: nhắn tin/ảnh trước khi đồng ý thì **không lưu** (D3 trong spec đồng ý). Cờ mặc định **tắt** nên tôi tính là 0 bước nếu Khanh giữ tắt |
| 8 | Chuyển tiếp bài đăng (có ảnh) vào bot | Bot đọc, gửi thẻ tóm tắt (`bot.py:620` `_onboard2_finish` mời «Gửi tin đầu tiên») | **Giờ đầu chuyển tiếp hàng loạt dính trần 10 căn/giờ** nếu chưa bật `/pilotmode`; trần AI 30 lượt/ngày cho tài khoản mới, quá thì bot im lặng đổi sang bộ đọc luật, chất lượng giảm mà không báo (`ai/ai_budget.py` theo tài liệu 27/11) |
| 9 | Bấm «Đúng rồi, lưu tin» | Căn vào kho | Thiếu giá hoặc ảnh thì căn không bao giờ hiện cho khách; bot hỏi từng câu |

**Đếm:** từ lúc nhận tin mời đến căn đầu tiên được lưu = **9 bước** (8 nếu không có điều khoản; 2 bước chờ). Hướng dẫn 27/11 ước tính «1 phút» cho phần Bắt đầu, đúng cho bước 4–6 nhưng **không tính** thời gian chờ duyệt vào nhóm.

**Việc đầu tiên nên làm sau khi có căn (hướng dẫn theo thứ tự này)**
1. Chuyển tiếp 3–5 bài thật (mất khoảng 3 phút).
2. Nhập 1 khách đang tìm (`/clients` → Thêm khách; cần ít nhất khu, ngân sách hoặc số phòng).
3. Bấm «Tìm tin phù hợp» và «Gửi tin cho khách» chọn tối đa 5 căn, dán link /s/ cho khách như bình thường.
4. Xem lịch xem khi khách đặt (`/viewings`).

**Điểm kẹt cần dặn trước (tổng hợp):** vào nhóm trước rồi mới mở bot; đợi 1 phút nếu bot báo chưa mở; chuyển tiếp cả ảnh lẫn chữ; mở mini app có thể chậm 1–4 giây ở bản thử; khách hiện tại chỉ vào bot khách qua link môi giới gửi (khách tự mở bot Ember nhận câu «sắp mở»).

---

## 4. Lời mời cần nói được gì (Khanh tự viết lời mời; không còn bản nháp của tôi)

Mọi chữ gửi môi giới do Khanh viết và duyệt. Dưới đây chỉ là danh sách ý, để lời mời không thiếu.

### 4.1 Môi giới cần làm gì (các bước cụ thể, theo thứ tự)
1. Bấm link xin vào nhóm «TrueNest – Môi giới thử nghiệm», **đợi Khanh duyệt** (nói rõ sẽ duyệt trong bao lâu).
2. Vào nhóm xong mới mở @truenest_assistant_stagingbot (Daisy), bấm Bắt đầu, chọn anh/chị, gõ số điện thoại hoặc bỏ qua.
3. Nếu bot báo «đang mở thử»: đợi 1 phút rồi gõ lại (bộ nhớ chặn 1 phút, `core/group_gate.py:31`).
4. Làm các việc ở 4.2.
5. Nói cho Khanh biết chỗ vướng bằng chụp màn hình (kênh nào, giờ nào Khanh trả lời).

### 4.2 Thử cái gì trong 3–7 ngày (danh sách việc, mỗi việc có lý do)

| # | Việc | Con số gợi ý | Vì sao muốn họ làm (để đo gì) |
|---|---|---|---|
| T1 | Chuyển tiếp bài đăng thật (cả ảnh lẫn chữ) vào bot | ≥ 5 căn trong ngày đầu, ≥ 15 căn trong tuần | đo bot đọc bài đúng bao nhiêu, bao nhiêu câu hỏi lại, giờ đầu có dính trần không |
| T2 | Bấm «Đúng rồi» hoặc sửa thẻ căn | mỗi thẻ | đo số lần sửa = chất lượng đọc bài |
| T3 | Nhập 1–2 khách đang tìm thật | ≥ 1 khách | để bot khớp khách→căn; không có khách thì không thấy phần giá trị lớn nhất |
| T4 | Gửi 1 link /s/ cho khách thật qua Zalo/WhatsApp | ≥ 1 link | đo khách có mở link, ảnh và bản đồ có hiện đúng, tên miền staging có chạy ổn trên máy khách |
| T5 | Thử một lần đặt lịch xem (tự đóng vai khách, hoặc khách thật nếu có) | 1 lịch | đo luồng lịch xem và tin nhắc |
| T6 | Thử đăng tìm liên môi giới khi chưa có căn khớp | 1 lần nếu có khách | đo phần khớp với môi giới khác (chỉ có ý nghĩa khi nhiều người cùng thử) |
| T7 | Nối Zalo hoặc WhatsApp (nếu họ đăng ở nhóm Zalo/WA) | tuỳ | thử cầu; nhớ số WhatsApp thử của Meta chỉ nhắn được 5 số: Khanh phải thêm số ở Meta trước |
| T8 | Trả lời 3 câu hỏi cuối tuần (mục 5.4) | 1 lần | thu phản hồi |

Gợi ý: nói rõ «không bắt buộc đủ, làm được cái nào hay cái đó», và cho họ thấy việc tối thiểu 10 phút (T1+T3).

### 4.3 «Mồi» thấy ngay trong ngày đầu (có trong code, đã đọc)
- **Không phải gõ lại:** chuyển tiếp bài đã đăng là có thẻ căn có số phòng, giá, khu (hướng dẫn 27/11 mục 2).
- **Link khách mở có ảnh + bản đồ**, khách tự đặt lịch xem (mục 4 hướng dẫn 27/11). Việc này khác hẳn gửi ảnh qua Zalo.
- **Câu số đếm Radar sau đăng ký:** «7 ngày qua có N người đang tìm thuê ở khu của anh/chị» **chỉ khi tệp số đếm còn mới** (mục 2.5) — là cái «mồi» duy nhất nói về khách thật; đừng hứa nếu điều phối chưa kiểm tệp.
- **Miễn phí đầy đủ trong giai đoạn thử** (`PILOT_MODE`: mọi người tính Premium; phí 30% miễn và ghi lại, `db/gate.py:155`, `mark_deal_fee_waived`).
- Báo ngay khi có khách tìm căn hợp kho họ — chỉ thấy sau khi có khách thật; không hứa ngày đầu.

### 4.4 Đền đáp cho người thử — 4 phương án có số (Khanh quyết)

Giá Premium mặc định trong code là **149.000 ₫/tháng** (`db/settings.py:108`); giá thật trên staging tôi chưa đọc **[chưa kiểm]**. «Chi phí» dưới đây là doanh thu bỏ lỡ hoặc tiền chi ra, tính cho 20 người; con số công thức, không phải dự báo.

| PA | Nội dung | Chi phí ước lượng (20 người) | Code đã hỗ trợ? |
|---|---|---|---|
| A | **Premium miễn phí N tháng sau khi ra mắt** (đề xuất N = 3) | N × 149.000 × 20 = **8,94 triệu ₫ doanh thu bỏ lỡ** khi N = 3 | **Có một phần.** Admin cấp gói được (`db/brokers.py:241` `set_tier(..., days=)`; lệnh `/approve <id> <gói>` của admin). Cấp «từ ngày ra mắt» thì phải chạy lúc ra mắt; cấp sớm thì hết hạn sớm. Số ngày mặc định của `/approve` chưa kiểm. Có sẵn `PERSONAL_TRIAL_DAYS` = 14 ngày (khác chuyện này). Cấp hàng loạt: chưa thấy công cụ, ~0,5 ngày viết script (ước lượng) |
| B | **Miễn phí hoa hồng 30% trong N tháng sau ra mắt** (đề xuất N = 3 hoặc 6) | 30% × hoa hồng các deal đến từ khách TrueNest của họ trong N tháng. Chưa có số deal thật nào nên **không tính được**; tối đa bằng mọi phí 30% họ phải trả | **Chưa.** Hiện chỉ có miễn phí **toàn hệ thống** trong `PILOT_MODE` (đóng dấu từng deal lúc pilot bật, `db/gate.py:234`). Miễn theo từng môi giới/nhóm cần thêm cột hoặc danh sách và sửa nơi tính phí (`fee_owed_for_deal`), ước lượng 1–2 ngày + test; chạm vào chỗ tính tiền nên cần rà kỹ. Dễ nhất: giữ `PILOT_MODE` bật tới hết thời hạn cho **mọi** người (không phân biệt người thử) |
| C | **Quà (tiền mặt, thẻ) cho người góp ý đủ** (ví dụ 200.000 ₫/người đạt T1–T4 + trả lời 3 câu) | 200.000 × 20 = **4 triệu ₫** tối đa; thực tế = số người đạt | Không cần code; cần bảng ghi ai đạt (một tệp phản hồi, mục 5.4). Khanh tự chuyển tiền (tôi không làm). Rủi ro: «mua» phản hồi, họ nói điều Khanh muốn nghe |
| D | **Danh hiệu «môi giới sáng lập»** (huy hiệu trong hồ sơ, ưu tiên hiển thị, tên trong trang cảm ơn) | ~0 ₫ tiền; công code | **Chưa.** Không có mã huy hiệu cho môi giới trong code (tôi đã tìm `founder`, `badge`, `sáng lập`; chỉ có huy hiệu ảnh/độ tươi của căn). Hồ sơ: ~1 ngày (ước lượng) cho cột + hiển thị |

Đề xuất của tôi (ý kiến, chưa đo): **A + D** (rẻ nhất về tiền mặt, giữ họ quay lại), và **C** nhỏ cho người nộp phản hồi đủ. **B** chỉ nên hứa khi đã code và kiểm; hứa miễn phí hoa hồng bằng miệng mà phí đã tính trong deal là nguồn tranh cãi. Nhớ: Điều khoản phí 30% đang là bản nháp chưa luật sư duyệt; mọi lời hứa đền đáp cần nhất quán với điều khoản.

### 4.5 Câu hỏi thu phản hồi (đề xuất, hỏi vào ngày 1, 3, 7)
- Ngày 1: «Anh/chị làm được gì rồi? Có bước nào bot không hiểu?»
- Ngày 3: «Cái gì làm anh/chị mất nhiều thời gian nhất?» và «Có lúc nào anh/chị định bỏ không?»
- Ngày 7: «Anh/chị sẽ dùng tiếp không, và trả bao nhiêu cho gói này?»; «Một tính năng anh/chị muốn có nhất»; «Anh/chị giới thiệu cho ai được?» (đo sẵn sàng giới thiệu).

---

## 5. Theo dõi trong 3–7 ngày đầu

### 5.1 Mốc

| Mốc | Xem gì | Quyết |
|---|---|---|
| Giờ 0–2 (ngay sau khi mời) | Người đầu tiên vào nhóm → mở bot → lưu căn đầu có thành công không; có dòng lỗi mới trong `bot.log` và `webapp.log` không | Lỗi chặn đường chính → dừng mời tiếp, sửa |
| Ngày 1 (sáng 07/12 giờ VN, bản tin 08:00) | Ai đã Bắt đầu, ai đã lưu căn, số lỗi, chi phí AI | Hỏi thăm người chưa mở bot |
| Ngày 3 | Số căn, số khách, số lượt gửi, có người im 3 ngày không | Quyết đợt 2 |
| Ngày 7 | Có khớp khách→căn thật chưa, trang /s/ khách mở, lịch xem, phản hồi chữ | Quyết giữ, mở rộng hay lùi |

### 5.2 Số đã có sẵn (đã đọc code)

- **Bản tin 08:00 của bot ops** (`tgkit/ops_report.py:297` `build_report`): môi giới hoạt động và mới; căn chưa xoá; số yêu cầu liên MG, yêu cầu khách, giữ chỗ, gửi căn, khách chọn; deal và hoa hồng; công nợ (`:214`); chi phí AI hôm qua, số tài khoản chạm trần riêng; số dòng lỗi trong log; sao lưu; đĩa; số lần khởi động lại dịch vụ. Lệnh `metrics` in số kinh doanh 7 ngày (`:337`).
- **Quản trị › Môi giới** (`db/admin_brokers.py`): mỗi môi giới một dòng với các dấu «cần chú ý»: ngoài nhóm, yên lặng quá `ADMIN_QUIET_DAYS`, bỏ lỡ khách 24 giờ trong 30 ngày, lịch xem bỏ dở, đánh giá thấp, báo cáo chưa xem, nợ, sắp hết Premium; có biểu đồ theo môi giới và ngày hoạt động gần nhất trong 7 ngày.
- **Bảng timeline cặp khách–môi giới** (`/api/admin/timeline`) để xem một ca cụ thể.

### 5.3 Ba số còn thiếu — số nào BẮT BUỘC có TRƯỚC giờ mời (với 15–20 người)

Ước lượng công sức là của tôi, **chưa đo**, tính cho người đã quen code (không tính test chạy lâu).

| # | Số | Bắt buộc trước giờ mời? | Cách làm rẻ nhất | Công sức |
|---|---|---|---|---|
| 1 | **Vào nhóm mà chưa mở bot** | **CÓ, dạng rẻ**: một dòng trong bản tin sáng «Nhóm: N thành viên · đã mở bot: M» | Bot ops gọi `getChatMemberCount` một lần cho nhóm (một lời gọi Bot API) và đếm môi giới đã bấm Bắt đầu; hiệu N − M − (admin, tài khoản thử) = số chưa mở bot | ~2–3 giờ |
| 2 | **Phễu từng môi giới** (vào nhóm → /start → căn đầu → khách đầu → link đầu) | **KHÔNG bắt buộc** cho đợt 1a (5 người, Khanh nhìn tay màn Quản trị › Môi giới). **Nên có trước đợt 1b** | Màn Quản trị › Môi giới đã có số căn/khách/hoạt động từng người; thêm 4 cột thời điểm hoặc một dòng «bước hiện tại» tính từ bảng có sẵn (môi giới, căn, khách, link chia sẻ). Chưa mở dòng chi tiết để đếm cột đã có **[chưa kiểm]** | ~1 ngày |
| 3 | **Số lần nhận câu từ chối** (và gửi được hay không) | **KHÔNG bắt buộc**; nhưng **phải có trước khi** tin vào kết quả «không ai phàn nàn» | Hiện chỉ có dòng log `groupgate: refusal to … not delivered`. Đếm theo ngày từ log (script đọc log) cho bản tin sáng, hoặc một bảng đếm nhỏ | ~2 giờ (đếm từ log) / ~0,5 ngày (bảng) |

Thêm hai mục đề nghị cho 15–20 người (ngoài 3 mục trên): (a) **chuông báo yêu cầu vào nhóm** (mục 2.2, ~0,5–1 ngày) — không bắt buộc; (b) **dòng «chạm trần AI mới»** đã có sẵn trong bản tin sáng («tài khoản chạm trần riêng: N») nên không cần làm thêm.

**Kết luận:** bắt buộc trước giờ mời chỉ có mục 1 (~2–3 giờ) và việc nâng trần AI (mục 2.3, đổi cài đặt). Còn lại làm trong 24 giờ giữa đợt 1a và 1b.

### 5.4 Cách thu phản hồi

- Hỏi trực tiếp hai câu vào ngày 1 và ngày 3: «Anh/chị làm được gì rồi?» và «Chỗ nào làm anh/chị muốn bỏ?». Ghi nguyên văn vào một tệp ghi chép chung (đề xuất `docs/pilot/phan-hoi-dot-1.md`, nối thêm, mỗi dòng ngày + người + câu).
- Khuyến khích chụp màn hình gửi Khanh (đã ghi trong hướng dẫn 27/11).
- Cuối ngày 7: một cuộc gọi 10 phút mỗi người.

### 5.5 Ngưỡng dừng / lùi (đề xuất, Khanh chỉnh)

| Tình huống | Hành động |
|---|---|
| Mất hoặc sai dữ liệu của môi giới (căn biến mất, lẫn tài khoản) | **Dừng mời ngay**, báo những người đang dùng, khôi phục từ bản sao lưu (cần G12 xong) |
| Câu từ chối lại không gửi được, hoặc người trong nhóm bị chặn nhầm | Tắt công tắc nhóm (Quản trị › Môi giới) là cách lùi nhanh: tắt thì mọi người qua như trước khi có cổng (`core/group_gate.py` phần đầu). Cân nhắc kỹ vì tắt = bất kỳ ai có link bot dùng được |
| Đường hầm/tên miền chết, link /s/ khách mở không được | Chạy `staging_tunnel_fix.sh` hoặc xem `docs/ops/staging-domain-2026-12-03.md`; báo những người đang dùng |
| Cầu Zalo bị khoá nick | Nói thẳng với người dùng Zalo, quay về chuyển tiếp thẳng vào bot |
| Từ 2 trong 5 người đợt 1a cùng im 3 ngày, hoặc cùng nói «khó dùng» ở bước 8 | Không mở đợt 1b; sửa trước |

---

## 6. Hỗ trợ

- **Ai trả lời môi giới khi kẹt:** Khanh (người duy nhất họ quen). Đề xuất khung giờ: trả trong 2 giờ ban ngày giờ VN, trong ngày với việc không gấp. Đêm nay Khanh ở VN (giờ máy ở Calgary lệch 14 giờ; không suy giờ bằng đầu, xem đồng hồ). Điều phối đọc lỗi ở log sau khi Khanh chuyển ảnh chụp.
- **Tải hỗ trợ với 15–20 người:** nếu mỗi người nhắn Khanh 2–4 lần trong ngày đầu (giả định của tôi, chưa đo) thì 30–80 tin/ngày, một mình Khanh khó giữ hạn «trong 2 giờ». Đề xuất: (1) dùng chính nhóm Telegram làm nơi hỏi-đáp chung (câu của một người giúp cả nhóm) và ghim câu hỏi thường gặp; (2) chia 1a/1b (mục 2.4) để tải đến theo nhịp; (3) chỉ báo lỗi riêng tư qua ảnh chụp, không qua nhóm khi có số điện thoại khách; (4) Khanh nhờ một người trực thay vào 2 ngày đầu nếu có. Khanh quyết.
- **Câu hỏi thường gặp (soạn sẵn, chờ Khanh duyệt trước khi dùng):**
  1. *Tôi mở bot mà bot báo đang mở thử.* Chưa vào nhóm, hoặc vừa vào: đợi 1 phút rồi gõ lại.
  2. *Bot hỏi quá nhiều câu.* Gõ ngắn («13tr») hoặc bấm «Mở form bổ sung». Thiếu giá hoặc ảnh thì căn không gửi được cho khách.
  3. *Tại sao căn của tôi không hiện cho khách?* Cần giá và ít nhất 1 ảnh (hướng dẫn 27/11 mục 3b).
  4. *Mở mini app chậm.* Bản thử, 1–4 giây là bình thường.
  5. *Có mất phí không?* Giai đoạn thử miễn phí. Chữ «miễn trong giai đoạn thử» trên landing còn chờ Khanh duyệt.
  6. *Bài của tôi có bị lộ cho môi giới khác không?* Chỉ nhu cầu khách khi đăng tìm liên MG, không lộ tên và số khách (hướng dẫn 27/11 mục 3).
- **Cách báo lỗi:** chụp màn hình gửi Khanh qua Zalo/Telegram, kèm giờ. Bot ops có sẵn đường báo lỗi hạ tầng về Khanh, **không** có nút «báo lỗi» ngay trong bot Daisy cho môi giới **[chưa kiểm: tôi không tìm thấy]**.

---

## 7. Rủi ro và việc còn hở

### [đã xác minh bằng đọc code hoặc tài liệu có số]

1. **Công tắc nhóm bật mà thiếu mã nhóm thì chặn mọi môi giới** kể cả người đúng (`core/group_gate.py:112-114`). Mã nhóm đã nhập ngày 06/12 theo ghi nhớ; cần Khanh nhìn lại một lần (G9).
2. **Bot không phải quản trị viên nhóm** thì kiểm thành viên có thể báo lỗi; code chỉ cho qua người đã được xác nhận trong 24 giờ, mọi người khác bị chặn (`core/group_gate.py:32`, G8).
3. **Câu chữ cổng nhóm chưa có dấu duyệt trong tệp:** tiêu đề `account/groupgate_text.py` vẫn ghi «NOT YET APPROVED… review-05-12/groupgate-cau-cho-duyet.md». Khanh đã duyệt dạng ngắn trong cuộc trao đổi 05/12 theo ghi nhớ, nhưng tôi không thấy văn bản duyệt cuối; **nên Khanh đọc lại 11 câu trong tệp đó** hoặc xác nhận «đã duyệt» để điều phối ghi lại.
4. **Mới chuyển tiếp hàng loạt thì chạm trần 10 căn/giờ** nếu chưa `/pilotmode on` (`db/listing_rules.py:897`).
5. **Trang /s/ không bị cổng nhóm chặn**; tin báo cho môi giới ngoài nhóm thì bị chặn ở cửa gửi chung (mục 1, ghi chú G6).
6. **Không có hàm xử lý yêu cầu vào nhóm**: bot nhận cập nhật `chat_join_request` nhưng bỏ qua (mục 2.2, 3).
7. **`pilot_reset_staging.sh` xoá luôn cài đặt Quản trị** (mã nhóm, link mời, trần AI) vì nằm trong DB; nếu quên nhập lại, cổng chặn mọi môi giới (mục 9).
8. **Quỹ AI «tài khoản mới» 1 USD/ngày dùng chung** cho mọi môi giới chưa có căn hoàn chỉnh: 15–20 người cùng bắt đầu sẽ cạn quỹ, bot lặng lẽ đổi sang bộ đọc luật (`ai/ai_budget.py`, mục 2.3).

### [thiếu bằng chứng]

1. Câu từ chối cho người ngoài nhóm **gửi được thật sau bản sửa TypeError.** Chưa ai thử trên Telegram thật sau khi sửa.
2. Nút «Tham gia nhóm thử nghiệm» trong câu từ chối mở đúng link mời, trên iOS và Android.
3. Mini app báo màn «TrueNest đang mở thử» đúng cho tài khoản phụ ngoài nhóm (`webapp/server.py:221-223` trả 403; màn này chưa ai nhìn trên máy thật).
4. Thời gian duyệt vào nhóm: Khanh có kịp duyệt trong vài phút không; Telegram có tự báo người xin khi được duyệt không.
5. p95 mini app (4,55 giây ngày 27/11) hôm nay còn như vậy không.
6. Giá một lượt AI đọc bài: chưa đo; quyết định nâng trần quỹ «mới» phụ thuộc số này (mục 2.3). Với 20 người, quỹ 1 USD có thể cạn trong giờ đầu.

### [chưa kiểm]

1. Bản sao lưu R2 đã bật chưa (G12), DB đã dọn chưa (G14).
2. Ảnh đại diện hai bot và nhãn Ember mới (G10).
3. Nút «Không có căn hợp» đã gộp chưa (G4); landing 4 bước 1 đã deploy staging chưa (cd4f7e11 chỉ là commit, chưa thấy ghi deploy).
4. Tệp số đếm Radar thật trên VPS (code đã gộp; Khanh nói phía Radar xong; mục 2.5).
5. Cờ `CONSENT_GATE_ENABLED` trên staging đang bật hay tắt; ba văn bản pháp lý đang ở dạng nháp.
6. Danh sách 15–20 môi giới: Khanh có, tôi chưa thấy.
7. Hướng dẫn `huong-dan-moi-gioi.md` chưa đối chiếu lại với HEAD.

---

## 8. Câu cần Khanh quyết (gửi qua phiên điều phối)

**Về quy mô 15–20 người**
- **Q1.** Chia đợt: 5 người tối nay, 10–15 người sau ≥ 24 giờ (đề xuất) hay cả 15–20 cùng lúc? (mục 2.4)
- **Q2.** Nâng trần AI «tài khoản mới» từ 1 USD lên ~5 USD/ngày và toàn hệ thống từ 5 lên ~10 USD/ngày trong 2 ngày đầu (trần tối đa thêm ~10 USD/ngày)? (mục 2.3)
- **Q3.** Chuông báo yêu cầu vào nhóm về bot ops: **không làm trước giờ mời** (đề xuất, dựa thông báo gốc của Telegram) hay làm (~0,5–1 ngày)? (mục 2.2)
- **Q4.** Làm dòng «vào nhóm / đã mở bot» ở bản tin sáng (~2–3 giờ) **trước** giờ mời? (mục 5.3)
- **Q5.** Điều kiện số đếm Radar: Khanh xác nhận phía Radar xuất tệp mỗi giờ đang chạy; điều phối kiểm tệp trên VPS trước giờ mời? (mục 2.5)

**Về đền đáp và lời mời**
- **Q6.** Chọn phương án đền đáp: A (Premium N tháng), B (miễn hoa hồng; cần code 1–2 ngày hoặc giữ `PILOT_MODE`), C (quà tiền nhỏ), D (danh hiệu; cần code ~1 ngày). Đề xuất A + D (+ C nhỏ). N bằng mấy tháng? (mục 4.4)
- **Q7.** Nút «Không có căn hợp»: mời khi chưa có nút hay chờ?

**Về dữ liệu và chuyển prod**
- **Q8.** Duyệt chạy `pilot_reset_staging.sh --yes` và `/pilotmode on` ngay trước giờ mời, theo trình tự mục 9 (kể cả **nhập lại cài đặt cổng nhóm** vì script xoá chúng)?
- **Q9.** Xét lại quyết định 05/12 «DB prod mới trống»: chuyển **nguyên DB staging sau dọn** lên prod (Cách 1, ~0,5 ngày) hay giữ DB prod rỗng (môi giới thử nhập lại, hoặc Cách 2 ~3–5 ngày)? Khanh có cam kết «giữ dữ liệu» với môi giới không? (mục 10)
- **Q10.** Link /s/ đã gửi khách khi cắt prod: giữ staging chạy thêm (tách đôi dữ liệu) hay đổi đích tên miền staging sang web prod (một nơi dữ liệu, cần làm ~0,5 ngày)? (mục 10.3)

**Còn từ bản trước**
- **Q11.** Link /s/ của môi giới đã rời nhóm: giữ mở (hiện tại) hay đóng?
- **Q12.** Cờ `CONSENT_GATE_ENABLED`: giữ tắt trong đợt thử (văn bản pháp lý còn nháp) hay bật?

## 9. Dọn DB staging và bật chế độ dùng thử (`pilot_reset_staging.sh`) — điều phối chạy, tôi KHÔNG chạy

Đã đọc nguyên script (`deploy/vps/pilot_reset_staging.sh`, viết 27/11). Chạy không tham số chỉ in kế hoạch và số đếm; thêm `--yes` mới làm thật.

**Xoá gì:** **không xoá gì.** Script chuyển (mv) tệp DB (kèm `-wal`, `-shm`) và cả thư mục ảnh sang `…/backups/pre-pilot-<giờ VN>/`, rồi tạo DB mới rỗng bằng `db.migrate` và thư mục ảnh rỗng.
**Giữ gì:** `market_cells.db` (script không chạm; ngày 27/11 tệp này chưa có trên staging), thư mục `bridge/` (phiên đăng nhập Zalo/WhatsApp, khỏi quét QR lại), tệp env, log.
**Sao lưu:** có. Trước khi chuyển, script chụp DB bằng API sao lưu của SQLite rồi kiểm toàn vẹn (`integrity_check`); thất bại thì dừng (`set -e`). Bản cũ nằm nguyên ở thư mục backups; lệnh lùi lại in ở cuối (`mv` ngược, dừng/bật lại 6 dịch vụ).
**Làm gì theo thứ tự:** chụp + kiểm → dừng 6 dịch vụ staging (embed, zalo, wa, renter, broker, web) → chuyển DB và ảnh → `db.migrate` → bật lại → đợi 15 giây → kiểm sức khoẻ → in số đếm sau.
**Thời gian gián đoạn:** chưa đo; chỉ biết có `sleep 15` và các bước dừng/bật. Cả bot và web **tắt vài chục giây đến vài phút** **[chưa kiểm]**; chạy khi chưa có môi giới thật nào đang dùng.

### Phát hiện quan trọng: script này xoá luôn cài đặt Quản trị của cổng nhóm
Script viết trước GROUPGATE. Các cài đặt Quản trị (`GROUPGATE_ENABLED`, `GROUPGATE_CHAT_ID`, `GROUPGATE_INVITE_LINK`, trần AI, giá…) nằm trong bảng `settings` **bên trong DB** (`db/settings.py:526-537`). Chuyển DB đi = mất hết. Dòng nhắc cuối script chỉ nói `/pilotmode` và nối Zalo của Kevin, **không nhắc cổng nhóm**. **[đã xác minh bằng đọc code]**

Sau khi reset, DB mới có công tắc cổng nhóm ở **mặc định BẬT** và **mã nhóm trống**: theo `core/group_gate.py:112-114`, mọi môi giới (trừ admin và tài khoản thử) bị chặn. Không nguy hiểm nếu chưa ai được mời, nhưng nếu quên nhập lại mã nhóm thì người được mời nhận câu từ chối dù đã vào nhóm.

### Trình tự đề xuất (ngay trước giờ mời)
1. Cổng G1–G3 và G7–G9 đã xong **trước** (để biết cổng hoạt động), ghi lại giá trị các cài đặt Quản trị (mã nhóm `-1005734673709`, link mời, trần AI nếu đã chỉnh).
2. Điều phối chạy script không tham số (xem kế hoạch), rồi `--yes`.
3. **Nhập lại** trong Quản trị: mã nhóm, link mời, công tắc cổng nhóm (bật), trần AI mới (mục 2.3), và mọi cài đặt đã đổi trước đó.
4. Admin gõ `/pilotmode on` trên bot staging (mất khi reset vì nằm trong bảng `pilot_mode` của DB).
5. Kevin nối lại `/linkzalo`, `/linkwhatsapp`; ba tài khoản thử đặt lại cài đặt cá nhân.
6. Chạy lại cổng G1–G3 (người ngoài nhóm bị chặn, người trong nhóm qua) **sau** reset, vì DB mới.
7. Chỉ khi 6 đạt mới gửi lời mời đầu tiên.
8. Điều phối chụp màn hình số đếm sau (`brokers` 0 hoặc chỉ tài khoản thử, `deals` 0).

Nên đổi script (hoặc làm thành checklist) để dòng nhắc cuối in thêm «nhập lại cài đặt Quản trị (mã nhóm, link mời, trần AI)». Việc sửa script do điều phối quyết; tôi không sửa.

## 10. Giữ dữ liệu của môi giới thử khi chuyển sang prod

Khanh hỏi: môi giới thử muốn giữ dữ liệu thì làm sao. Hiện quyết định 05/12 (ghi nhớ `project-prod-cutover-05-12`) là **DB prod mới, trống**; lúc đó staging chỉ có dữ liệu thử của tài khoản nội bộ. Sau khi chạy mục 9, DB staging sẽ chỉ chứa dữ liệu thật của môi giới, nên **quyết định cũ nên xét lại** (Khanh quyết, câu Q9).

### 10.1 Cái gì khác nhau giữa staging và prod (đã đọc)
- **Hai bot khác nhau.** Môi giới đang trò chuyện với @truenest_assistant_stagingbot; prod dùng token 2 bot đang chạy trên Windows (tên khác). Môi giới phải **mở bot mới và bấm Bắt đầu**; Telegram không cho bot nhắn trước. Lịch sử chat không chuyển được.
- **Mã định danh môi giới** là mã người dùng Telegram, giống nhau ở mọi bot. Nếu DB prod có sẵn hàng của họ, `cmd_start` coi là người cũ và không hỏi lại xưng hô/SĐT (`bot.py:476` nhánh `existing`), trừ khi thiếu cả SĐT lẫn xưng hô.
- **Tên miền:** mini app staging `staging.truenest.vn`, prod `app.truenest.vn`.
- **Cổng nhóm:** bot prod (token khác) cũng phải là quản trị viên nhóm thì mới kiểm thành viên được (cổng G8 làm lại cho prod).
- **Link /s/ đã gửi khách** là địa chỉ đầy đủ với tên miền ghi sẵn trong tin (`db/send_message.py:206-211`); khách đang cầm link `https://staging.truenest.vn/s/<mã>`. Mã nằm trong bảng `share_pages` (`db/core.py:419`, `db/share.py:113`).

### 10.2 Hai cách chuyển

| | Cách 1: **đưa nguyên DB staging lên prod** | Cách 2: **xuất–nhập từng bảng** (DB prod rỗng) |
|---|---|---|
| Cái gì sang | **Tất cả**: môi giới, căn, ảnh (kèm thư mục ảnh), khách, lịch xem, deal, `share_pages` (mã link giữ nguyên), đặt lịch của khách, đồng ý điều khoản, miễn phí deal | Chỉ phần chọn: thường là môi giới, căn + ảnh, khách, lịch, deal, `share_pages`, đồng ý điều khoản |
| Công cụ có sẵn | Có mẫu: chụp bằng API sao lưu SQLite + kiểm toàn vẹn + `db.migrate` (mục 9 dùng đúng cách đó); sao lưu R2 có sẵn script khôi phục `restore_r2.sh` | **Không có** công cụ xuất–nhập (đã tìm `export`, `import`, `transfer` trong `db/` và `scripts/`: không có) |
| Công sức (ước lượng của tôi) | ~0,5 ngày + 1 buổi tập dượt trên bản sao | 3–5 ngày + test; DB có ~128 bảng (đo 27/11), dễ để dòng mồ côi (vector ảnh, bản dịch, kho) |
| Rủi ro | Mang theo cài đặt Quản trị cũ và tài khoản thử nội bộ (phải xoá/đặt lại); mang theo cả nhật ký lỗi hiếm; cần chắc prod nhận đúng schema | Quên bảng → thiếu dữ liệu âm thầm; lệch khoá ngoại; mã link /s/ lệch thì link khách chết |
| Khi nào hợp | **Khuyến nghị** nếu cắt prod trong vài tuần và dữ liệu staging đã sạch từ mục 9 | Chỉ khi buộc DB prod rỗng (ví dụ yêu cầu pháp lý tách dữ liệu thử khỏi thật) |

### 10.3 Link /s/ đã gửi khách
Nếu dùng Cách 1, mã link giữ nguyên trong prod. Nhưng tin khách đã nhận chứa tên miền **staging**. Để link cũ còn sống sau cắt chuyển có hai đường:
1. **Giữ `staging.truenest.vn` chạy** (nguyên dữ liệu cũ) thêm một thời gian. Link cũ vẫn mở, nhưng **đặt lịch xem mới của khách vào DB staging, không vào prod** (bị tách đôi dữ liệu).
2. **Đổi đích đường hầm Cloudflare của `staging.truenest.vn` sang web prod** (hoặc chuyển hướng 301 `/s/*` sang `app.truenest.vn/s/*`) sau khi DB prod đã có cùng mã. Một nơi dữ liệu. Chưa thử: cần kiểm web prod có chấp nhận tên miền cũ không, và redirect có làm hỏng nút «đặt lịch» **[thiếu bằng chứng]**. Ước lượng ~0,5 ngày, thuộc việc hạ tầng/Cloudflare.
Chuyển link kiểu khác (tin gửi lại khách) là không khả thi: bot không nhắn lại khách.

### 10.4 Việc không chuyển được hoặc phải làm lại
- Lịch sử chat bot staging; trạng thái hội thoại đang dở (thẻ chờ xác nhận, bước nhập dở).
- Bot khách (Ember) staging: khách phải mở lại bot khách prod.
- Liên kết Zalo/WhatsApp (cầu): phiên cầu prod khác; môi giới nối lại (cầu prod tắt ngày đầu theo ghi nhớ 05/12).
- Vector ảnh có thể dựng lại (bảng embed) nhưng tốn thời gian máy; lô đầu có thể chậm.
- Số WhatsApp thử của Meta chỉ 5 số: không áp cho prod nếu dùng số thật.

### 10.5 Nói với môi giới ngay từ đầu — các ý cần có (Khanh quyết giữ hay không giữ trước khi nói)
Nếu Khanh chọn **giữ**: «Căn, ảnh, khách, lịch bạn nhập trong đợt thử sẽ được chuyển sang bản chính thức. Khi chuyển, bạn mở một bot mới (em báo trước X ngày), bấm Bắt đầu, dữ liệu hiện lại. Link bạn đã gửi khách vẫn mở được.» — **chỉ nói điều này nếu đã làm được 10.2 (Cách 1) và 10.3**; lời hứa không công cụ chống lưng là nguồn mất uy tín.
Nếu chưa chắc: «Đợt thử là bản thử, dữ liệu có thể phải nhập lại; em sẽ cố gắng giữ và báo trước.» (trung thực; không hứa).
Dù chọn gì, nói rõ 3 điều: (1) đây là bản thử; (2) bot sẽ đổi khi ra bản chính; (3) dữ liệu được sao lưu mỗi đêm (chỉ đúng **sau khi** bật R2, cổng G12).
Liên quan pháp lý: hiện chưa chốt luật sư; ghi nhớ 04/12: lưu 5 năm/24 tháng theo bản nháp; không hứa «xoá hết khi bạn yêu cầu» hay «giữ vĩnh viễn» trước khi có văn bản duyệt.
