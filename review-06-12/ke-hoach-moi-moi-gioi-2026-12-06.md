# Kế hoạch đợt mời môi giới dùng thử TrueNest trên staging (soạn 06/12/2026)

Viết cho Khanh. Chỉ đọc code và tài liệu có sẵn; chưa nhắn ai, chưa ghi DB, chưa deploy. Đọc ở nhánh `claude/pilot-invite-plan-834586` (HEAD `cd4f7e11`). **Bản sửa lần 4 (06/12 tối): đợt 1 là 15–20 môi giới, lời mời do Khanh tự viết; Khanh đã quyết Q1, Q2, Q6(A), Q8, P1, P3, P4 (xem mục 8); mục 4.6 là phân tích lead Radar; mục 1 (G6) đối chiếu luật đóng /s/.**

Ba nhãn dùng xuyên suốt: **[đã xác minh]** (đọc code thật hoặc tài liệu có số), **[thiếu bằng chứng]** (có lý do tin nhưng chưa ai thấy tận mắt), **[chưa kiểm]** (chưa ai nhìn).

## 0. Tóm tắt một trang (bản sửa 06/12 sau khi Khanh trả lời: đợt 1 = 15–20 môi giới)

1. **Quy mô 15–20 người làm đổi ba thứ:** theo dõi bằng tay không còn đủ; ngân sách AI «tài khoản mới» ($1/ngày dùng chung) sẽ cạn ngay giờ đầu; và Khanh phải duyệt 15–20 yêu cầu vào nhóm. Chi tiết ở mục 2 và 5.
2. **Đã quyết (06/12):** chia đợt 5 người tối nay + 10–15 người sau ≥ 24 giờ; nâng quỹ AI «tài khoản mới» 1→5 USD/ngày và hệ thống 5→10 USD/ngày trong 2 ngày đầu; đền đáp A = Premium 3 tháng; duyệt trình tự dọn DB 8 bước ở mục 9.
3. **Phải làm trước giờ mời:** nâng trần AI «tài khoản mới» (sau khi dọn DB) và đo giá một lượt AI từ bảng gọi AI staging (mục 2.3). **Dòng «vào nhóm / đã mở bot» và trang Quản trị theo dõi môi giới thử (T1–T8) đã giao agent, KHÔNG chặn giờ mời** (Khanh chốt 06/12; mục 5.3).
4. **Điều kiện 29/11 (số đếm Radar, phương án A): ĐẠT.** Code đã gộp main (`c2474e40`) **[đã xác minh]**; điều phối báo (06/12) tệp `demand_counts.json` tạo lúc 15:05 giờ VN, còn tươi (tôi không tự nhìn được tệp trên VPS; lấy theo lời điều phối). Phần «gửi lead cho môi giới từ Radar» là chuyện khác, ở mục 4.6: **chưa có và có rủi ro pháp lý**.
5. **Lời mời Khanh tự viết.** Mục 4 giờ là «Lời mời cần nói được gì», kèm 4 phương án đền đáp có số.
6. **Dữ liệu thử:** `pilot_reset_staging.sh` chạy MỘT lần ngay trước giờ mời; sau đó mọi dữ liệu là của môi giới thật. **Khanh quyết 06/12 (P1): đưa nguyên DB staging (sau dọn) lên prod và trỏ tên miền staging sang web prod, thay quyết định 05/12 «DB prod trống».** Mục 9 mô tả script; mục 10 là kế hoạch chuyển.
7. Hành trình môi giới vẫn 9 bước, 2 bước chờ (mục 3). Các cổng ở mục 1 vẫn áp dụng.

---

## 1. Cổng sẵn sàng — làm xong cả bảng mới gửi lời mời đầu tiên

Cột «Ai» ghi người làm; «Đạt khi» là điều kiện nhìn thấy được, không phải lời tự khai.

| # | Mục | Cách kiểm | Ai | Đạt khi |
|---|---|---|---|---|
| G1 | **Câu từ chối cho người ngoài nhóm gửi được thật** (**ĐẠT 06/12 theo điều phối**: câu từ chối tới tài khoản thử sau deploy `d276bd73`; tôi chưa tự kiểm. Phải thử lại sau khi dọn DB) | Dùng một tài khoản Telegram thứ hai KHÔNG ở trong nhóm, mở @truenest_assistant_stagingbot, bấm Bắt đầu rồi gửi một tin chữ, một ảnh, một lần bấm nút | Khanh (tài khoản phụ) + phiên đang sửa lỗi | Tài khoản phụ nhận đúng một câu «TrueNest đang mở thử cho môi giới trong nhóm thử nghiệm ạ.» kèm nút «Tham gia nhóm thử nghiệm»; **không** có dòng lỗi `rate_limit_args` mới trong `bot.log` sau lần thử |
| G2 | **Người trong nhóm được qua** | Tài khoản phụ xin vào nhóm, Khanh duyệt, rồi mở bot gửi tin | Khanh | Trong 1 phút sau khi được duyệt, bot trả lời bình thường (xem ghi chú dưới bảng về độ trễ) |
| G3 | **Người rời nhóm bị chặn lại, dữ liệu còn** | Tài khoản phụ rời nhóm, đợi 11 phút, gửi tin | Khanh | Nhận lại câu từ chối; vào lại nhóm thì dùng tiếp, căn cũ còn |
| G4 | **Nút «Không có căn hợp»** | Mở màn có nút trên staging, bấm thử | Điều phối + Khanh | Điều phối báo (06/12): đã lên main `852c509e` + staging (ADMINBROKERS lượt 3) **[tôi chưa tự kiểm]**. Còn cần chữ nút do Khanh duyệt nguyên văn (không thấy bằng chứng đã duyệt) |
| G5 | **Landing đọc số từ Quản trị** | Mở truenest.vn bản Việt và Anh ở 390px và máy tính; đổi thử một số ở Quản trị (với số không phải tiền) và xem landing đổi; tắt máy chủ app thử xem landing hiện số in sẵn | Phiên LANDING4 + Khanh | Số trên landing khớp Quản trị; công tắc nhóm bật thì nút «Tham gia nhóm thử nghiệm» hiện ở đáy trang; không còn chữ giá cũ. Lưu ý: truenest.vn đang đọc giá từ staging, **không đổi số tiền trên staging nếu chưa hỏi Khanh** |
| G6 | **Link /s/ của môi giới ngoài nhóm: đóng** (Khanh quyết 06/12) | Sau khi nhánh `claude/remindgate2b-0612` gộp và deploy: cho một tài khoản thử rời nhóm, đợi tới lần làm mới trạng thái nhóm (30 giây một lượt, `bot.py` job `groupgate_refresh`), mở link /s/ cũ của họ bằng trình duyệt ẩn danh; rồi cho vào lại nhóm và mở lại | Khanh/điều phối | Rời nhóm: link hiện màn «không tìm thấy», không đặt lịch được; vào lại nhóm: link mở lại. Hiện **chưa gộp** (xem ghi chú G6) |
| G7 | **Nhóm bật «duyệt từng người»** | Telegram › nhóm › Quản lý › Link mời › link `t.me/+P6x_t1ObSwxhYTg5` › «Request admin approval» đang bật | Khanh | Công tắc bật; tài khoản phụ xin vào thì Khanh thấy yêu cầu chờ |
| G8 | **Bot staging là quản trị viên nhóm** | Telegram › nhóm › Quản trị viên | Khanh | Thấy @truenest_assistant_stagingbot trong danh sách quản trị. Nếu không, kiểm thành viên có thể hỏng và code chỉ cho qua người đã xác nhận trong 24 giờ trước, **chặn mọi người còn lại** (`core/group_gate.py:32`) |
| G9 | **Mã nhóm và link mời đã nhập đúng** | Quản trị › Môi giới (hoặc Cài đặt): «Mã nhóm thử nghiệm» là `-1005734673709`, «Link mời» đúng link trên | Điều phối đọc, Khanh xác nhận | Hai ô khớp; công tắc «Chỉ môi giới trong nhóm thử nghiệm» bật. Công tắc bật mà thiếu mã nhóm thì chặn **cả** môi giới (`core/group_gate.py:112-114`) |
| G10 | **Ảnh và mô tả hai bot** | Mở hồ sơ bot trên điện thoại, ở tài khoản chưa Bắt đầu | Khanh | Mô tả Daisy hiện (tên «Daisy · Trợ lý ảo TrueNest» hoặc phương án B), mô tả ngắn hiện, có ảnh đại diện. Ngày 27/11 Khanh đã `--apply` mô tả; **ảnh đại diện và nhãn Ember «Homes from many agents» (commit 06/12) chưa thấy ai xác nhận đã đặt lên bot** **[chưa kiểm]** |
| G11 | **Bot ops báo lỗi về Khanh** | Xem tin 08:00 hôm qua đã tới chưa; gây một cảnh báo thử không hại (ví dụ lệnh của bot ops xem sức khoẻ) | Khanh + điều phối | Khanh nhận được bản tin sáng; Khanh biết lệnh xem số liệu 7 ngày (`metrics`). Chưa có báo khi **một môi giới gặp lỗi riêng** (xem mục 5.3) |
| G12 | **Sao lưu ngoài VPS** | Đã chạy `set-r2-keys.ps1` chưa | Khanh | Có dòng `last_ok sao luu`. Tài liệu 27/11 nói chưa có bản sao lưu nào ngoài VPS; tôi không đo được hôm nay **[chưa kiểm]**. Dữ liệu thật đầu tiên của môi giới chỉ nằm một máy nếu chưa làm |
| G13 | **Chế độ dùng thử bật** (`/pilotmode on`) | Bot staging, admin gõ lệnh **sau** khi dọn DB (mục 9; reset xoá chế độ này) | Khanh duyệt, admin gõ | Bot trả «đang bật». Không bật thì môi giới mới dính trần 10 căn/giờ ngay giờ đầu (`db/listing_rules.py:897`) |
| G14 | **Dọn dữ liệu giả trước khi mời** | Hỏi Khanh: `pilot_reset_staging.sh --yes` đã chạy chưa | Khanh duyệt, điều phối chạy | DB không còn căn và yêu cầu giả của tài khoản thử; nếu chưa dọn thì môi giới thật sẽ nhận báo «có khách hợp» từ khách giả. Đã có hạn chế là phải nối lại Zalo/WA của Kevin sau khi dọn. **Script xoá luôn mã nhóm, link mời và chế độ dùng thử (nằm trong DB): nhập lại; nâng trần AI làm SAU khi dọn, xem mục 9** |
| G15 | **Tên miền staging sống** | `curl https://staging.truenest.vn/api/health` | Điều phối | Trả 200. Tài liệu 03/12 nói đã chuyển, link /s/ gửi từ lúc chuyển trở đi sống bền |
| G17 | **Trần AI cho 20 người** | Đọc giá một lượt AI từ bảng gọi AI staging (chỉ đọc); nâng `AI_NEW_BROKER_DAILY_USD` | Điều phối + Khanh | Có số giá/lượt; quỹ mới × giá ≥ 20 × 30 lượt, hoặc Khanh chấp nhận cạn quỹ (mục 2.3) |
| G18 | **Số «vào nhóm / đã mở bot»** | Thêm một dòng vào bản tin sáng | Điều phối (code ~2–3 giờ ước lượng) | Bản tin sáng có dòng đó (mục 5.3) |
| G16 | **Điều khoản và chính sách** | Xem cờ `CONSENT_GATE_ENABLED` đang bật hay tắt trên staging | Khanh quyết | Quyết rõ bật hay tắt (Q5). Mặc định trong code là **tắt** (`db/settings.py:80`); văn bản pháp lý đang là bản nháp chưa luật sư duyệt |

**Ghi chú G2 (độ trễ):** kết quả «hợp lệ» nhớ 10 phút, «bị chặn» nhớ 1 phút (`core/group_gate.py:30-31`). Nên người vừa được duyệt có thể phải đợi tối đa 1 phút mới dùng được. Nếu họ thử trong 1 phút đó họ nhận câu từ chối rồi mới qua. Đã thiết kế như vậy; chỉ cần dặn trong tin mời «nếu bot báo chưa mở, đợi 1 phút bấm lại».

**Ghi chú G6 (link /s/ — Khanh quyết 06/12: ĐÓNG LUÔN):**
- Trên bản đang chạy (HEAD `cd4f7e11`), `/s/` **không** gọi cổng nhóm (`core/group_gate.py` phần đầu tệp; `webapp/server.py:221-223` chỉ chặn API môi giới) **[đã xác minh bằng đọc code]**: môi giới rời nhóm vẫn có link /s/ mở được. Tin báo lịch xem cho họ thì bị chặn ở cửa gửi chung (`tgkit/tg_rate_limit.py:134`): khách đặt lịch, môi giới không nhận.
- Đối chiếu nhánh `claude/remindgate2b-0612`, commit `fb928343` (WIP, tự ghi «chưa chạy đủ test») **[đã xác minh bằng đọc diff, chưa chạy]**: `webapp/share.py` và `db/share.py` làm trang `/s/` của môi giới ngoài nhóm trả **404 «không tìm thấy»** (màn đã có) và từ chối đặt lịch (câu «Trang này đã hết hạn», 404); `webapp/broker_page.py` đóng cả trang `/m/` (trang, chi tiết, so sánh, API danh sách/khu vực, danh sách rút gọn, đặt lịch). Công tắc nhóm tắt thì không đóng gì.
- **Khớp với «đóng hẳn, chỉ giữ trạng thái + huỷ lịch cho khách đã đặt»?** Gần như, nhưng ngoại lệ trong WIP **rộng hơn** ý Khanh: với `/s/`, nếu khách **đã có lịch xem đang chờ hoặc đã xác nhận** trên trang đó thì trang **vẫn mở** (`page_has_active_booking`, ghi là «ngoại lệ FEEBLOCK, phương án a»). `/m/` thì đóng hoàn toàn; riêng trạng thái và huỷ lịch đã đặt vẫn gọi được. Nếu «đóng luôn» nghĩa là không ngoại lệ, phải bỏ nhánh `page_has_active_booking` hoặc giữ ngoại lệ có chủ ý: **hỏi Khanh một câu: khách đã đặt lịch thì có cho xem tiếp không?** **Khanh chốt (06/12, lần cuối): đóng hẳn `/s/` và `/m/`, NGOẠI TRỪ khách đã đặt lịch vẫn xem trạng thái và huỷ được lịch của mình.** So với WIP: (1) `/m/` đã đúng (xem/huỷ lịch đã đặt vẫn gọi được, phần còn lại đóng); (2) `/s/` WIP **mở nguyên cả trang** khi khách còn lịch chờ/đã xác nhận (`page_has_active_booking`), tức rộng hơn ý Khanh: phải đổi thành **đóng trang xem và đặt lịch mới, chỉ giữ trạng thái + huỷ lịch** đã đặt; (3) diff không đụng các đường gọi trạng thái/huỷ lịch của `/s/` (chỉ chặn hiển thị trang và đặt lịch mới), nên chúng có thể vẫn chạy bình thường, nhưng **chưa kiểm** có đúng khi trang đóng không. Cần test: rời nhóm → xem trang = 404; đặt mới = 404; trạng thái và huỷ lịch cũ = chạy.
- Còn lưu ý: danh sách «ngoài nhóm» lấy từ bảng trạng thái nhóm (làm mới 30 giây/lượt, mỗi lượt có trần số người) chứ không hỏi Telegram từng lần; môi giới chưa từng chạm bot không có dòng trong bảng nên **không bị đóng** **[đã xác minh bằng đọc code; thiếu bằng chứng về tác động khi rời nhóm giữa hai lượt làm mới]**.
- Nhánh WIP chưa gộp main: **việc phải xong trước giờ mời nếu Khanh muốn luật này có hiệu lực ngay** (thêm vào cổng G6).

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

**Khanh đã quyết 06/12: nâng quỹ «tài khoản mới» 1→5 USD/ngày và hệ thống 5→10 USD/ngày trong 2 ngày đầu (điều phối nhập sau khi dọn DB, mục 9). Đề xuất ban đầu của tôi (nay là quyết định):** nâng `AI_NEW_BROKER_DAILY_USD` từ 1 lên khoảng 5 và `AI_DAILY_BUDGET_USD` lên khoảng 10 cho 2 ngày đầu, theo dõi chi phí ở bản tin sáng (đã có dòng «Chi phí AI hôm qua», «tài khoản chạm trần riêng»). Chi phí tối đa thêm: 10 USD/ngày × 2 ngày; đây là trần, không phải dự báo.

**Tải máy:** số đo ngày 27/11 trên VPS: RAM còn 5,6 GB, đĩa còn 60 GB (22% dùng), p95 mini app 4,55 giây khi chỉ vài tài khoản thử. Chưa đo ở tải 20 người **[chưa kiểm]**. Ước lượng thô của tôi (không đo): 20 người × 10–20 căn × ~5 ảnh = 1.000–2.000 ảnh tải vào trong vài giờ; mỗi ảnh có vector (dịch vụ `embed`) và thu nhỏ. Mong đợi: chậm hơn chứ không sập, nhưng **cần một lần chạy thử tải nhỏ** (điều phối) hoặc ít nhất theo dõi `bot.log`/`webapp.log` mỗi giờ trong 3 giờ đầu. Giới hạn nhắn của bot: bộ pha tốc độ tin gửi đi của bot (`tgkit/tg_rate_limit.py`) tự dàn tin nên 20 người cùng nhận tin chậm vài giây, không bị Telegram chặn **[thiếu bằng chứng]**.

### 2.4 Chia đợt — **Khanh đã quyết 06/12: 5 người tối nay + 10–15 người sau ≥ 24 giờ**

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
- Phía Radar xuất tệp: điều phối đã kiểm 06/12, tệp tạo 15:05 giờ VN, còn tươi **[điều phối báo; tôi không tự nhìn]**.
- **Kết luận: ĐẠT** (code đã gộp + tệp tươi). Còn một nhắc: tệp chỉ là số đếm; nó hết hạn sau 3 giờ không có lần xuất mới, lúc đó bot âm thầm dùng câu cũ; nên bản tin sáng của bot ops có một dòng «tệp Radar tuổi N giờ» nếu Khanh muốn biết (chưa có, ~1–2 giờ ước lượng).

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
4. Làm các việc ở 4.2 (nên bắt đầu bằng `/macdinh`, T15). Nhớ nói trong lời mời: giai đoạn thử mọi tính năng mở sẵn miễn phí; **Premium 3 tháng tính từ ngày tắt chế độ thử** (Khanh chốt 06/12), không phải ngay bây giờ (mục 4.4).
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
| T9 | Mở trang môi giới cá nhân `/m/` và gửi link cho một khách | 1 lần | đo trang có đúng kho của họ, khách mở được, ảnh và bản đồ hiện đúng |
| T10 | Ghi kết quả một buổi xem và ghi một deal (thật hoặc thử) | 1 buổi xem, 1 deal | đo luồng cuối phễu (lịch xem → kết quả → deal); phí đang miễn trong chế độ thử, `db/gate.py:234` |
| T11 | Thêm bot vào nhóm Telegram của họ (nơi họ đăng căn) | 1 nhóm | đo bot trong nhóm: tin của ai vào kho người đó, chỉ nhắn riêng (ghi nhớ 29/11) |
| T12 | Chuyển tiếp lại một căn đã lưu để cập nhật | 1 căn | đo luật «không tạo bản trùng», báo «đã có căn N» |
| T13 | Xem khớp hai chiều: nhập căn mới hợp khách đang chờ; nhập khách mới hợp căn trong kho | 1 mỗi chiều | đo báo ngay có khách/căn hợp; đo tỷ lệ khớp sai |
| T14 | Đọc bản tin sáng và tin nhắc lịch, cho nhận xét (có hữu ích, có phiền không) | đọc 2–3 sáng | đo bản tin và nhắc lịch (chống phiền: 1 tin/ngày, có nút tắt) |
| T15 | **Làm trước T1:** cài mặc định đăng căn bằng `/macdinh` (cọc, thuê tối thiểu, thú cưng, ngày trống) | 1 lần, ~1 phút | bot tự điền khi tin thiếu nên giảm câu hỏi lại khi chuyển tiếp hàng loạt (`account/help_commands.py:28`; ghi nhớ 29/11: có 4 mặc định ở 1/20 bài, trung vị 1) |

Gợi ý: nói rõ «không bắt buộc đủ, làm được cái nào hay cái đó», và cho họ thấy việc tối thiểu 10 phút (T15 + T1 + T3). **Khanh chốt 06/12 thêm T9–T15** (nguồn: `review-06-12\danh-sach-tinh-nang-mg.md`, 70 tính năng, trong cây của điều phối; tôi chưa đọc tệp đó, chỉ ghi theo tin điều phối).

**Mục theo dõi thêm (không phải việc của môi giới):** đo **điểm kẹt đầu vào** ở hai chỗ: cổng nhóm (bao nhiêu người xin vào nhưng chưa mở bot, bao nhiêu nhận câu từ chối) và đồng ý Điều khoản (nếu cờ bật: bao nhiêu người dừng ở màn đồng ý). Đối chiếu 5.3.

**Điều kiện nền ảnh hưởng mọi việc thử:** chế độ dùng thử bật nghĩa là **mọi môi giới có quyền như Premium** (`db/gate.py:155`, đã xác minh). Vì vậy `/m/`, mẫu tin nhắn, bài đăng nhiều thứ tiếng… **mở sẵn cho môi giới thử**; họ không cần Premium để thử T1–T15.

### 4.3 «Mồi» thấy ngay trong ngày đầu (có trong code, đã đọc)
- **Không phải gõ lại:** chuyển tiếp bài đã đăng là có thẻ căn có số phòng, giá, khu (hướng dẫn 27/11 mục 2).
- **Link khách mở có ảnh + bản đồ**, khách tự đặt lịch xem (mục 4 hướng dẫn 27/11). Việc này khác hẳn gửi ảnh qua Zalo.
- **Câu số đếm Radar sau đăng ký:** «7 ngày qua có N người đang tìm thuê ở khu của anh/chị» **chỉ khi tệp số đếm còn mới** (mục 2.5) — là cái «mồi» duy nhất nói về khách thật; đừng hứa nếu điều phối chưa kiểm tệp.
- **Miễn phí đầy đủ trong giai đoạn thử** (`PILOT_MODE`: mọi người tính Premium; phí 30% miễn và ghi lại, `db/gate.py:155`, `mark_deal_fee_waived`).
- Báo ngay khi có khách tìm căn hợp kho họ — chỉ thấy sau khi có khách thật; không hứa ngày đầu.

### 4.4 Đền đáp cho người thử — 4 phương án có số (**Khanh chọn A = Premium 3 tháng, 06/12**; D, C: Khanh quyết không thêm)

> **Quan trọng khi viết lời mời:** trong chế độ dùng thử, **mọi môi giới đã có quyền Premium** (`db/gate.py:155`). Nên «Premium 3 tháng» **chỉ có giá trị SAU khi tắt chế độ thử** (khi đó người thử giữ Premium, người không thử về Free). Lời mời **không được** nói như thể Premium là thứ họ nhận ngay hôm nay; nói đúng: «hôm nay mọi tính năng mở miễn phí trong giai đoạn thử; Premium 3 tháng tính từ ngày kết thúc giai đoạn thử». **Khanh chốt 06/12: Premium 3 tháng tính TỪ NGÀY TẮT CHẾ ĐỘ THỬ.** Còn thiếu: công cụ cấp hàng loạt (chưa có; mục 7).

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

### 4.6 (**Khanh quyết 06/12, P3: mức an toàn; không hứa lead Radar trong lời mời; không thêm D/C**) Khanh hỏi: «Gởi lead cho họ từ Radar? Hoặc cho tham gia vào channel có leads? Forward từ Radar?»

Chỉ đọc code và tài liệu. Radar nằm ở kho riêng (`D:\TrueNest\radar-src`); tôi **không** đọc code Radar, chỉ đọc bản đo của phiên nghiên cứu 29/11 (commit `28d43a36`, tài liệu `docs/research/broker-onboarding-2026-11-29.md`) và hợp đồng dữ liệu của DEMANDHOOK (`.coord/demandhook-2026-11-29/spec.md`).

**Hiện trạng đã xác minh**
- TrueNest **chỉ** đọc một tệp số đếm của Radar (`db/demand_counts.py`); tệp không có tên, SĐT, link, nội dung bài. «Không có một dòng code nào đọc lead Radar» (tài liệu 29/11) và tôi không thấy gì khác bây giờ.
- Bot leads của Radar gửi từng bài tới **một chat riêng của Khanh**, ~114 tin/ngày (đo 21–28/11), tương ứng ~51 người thuê thật/ngày cho cả thành phố; 7 ngày 341 người; khoảng 32% bài có để cách liên hệ (số đo 29/11).
- **Gửi lead cho người khác đang bị khoá có chủ ý** (bản Radar Khanh quyết giữ 20/11); mở khoá cần phiên Radar đồng ý.
- Người đăng **không biết, không đồng ý**; bài quét bằng một tài khoản Facebook phụ trong 21 nhóm; điều khoản Facebook cấm quét tự động (theo tài liệu 29/11, chưa có luật sư xác nhận).
- Quyết định pháp lý 04/12 (Q1–Q5: ảnh bill, pháp nhân, môi giới cũ, thời hạn lưu, nick Zalo) **không nói gì về lead Radar**; Q2 «pháp nhân chưa có, hỏi luật sư trước» còn mở. Quyết định 29/11 «không nói nguồn Facebook» mâu thuẫn với mọi cách chuyển bài hay link bài gốc.

**Ba cách, mỗi cách ba nhãn**

| | 1. Gửi lead riêng từng môi giới (thẻ có link bài gốc, tóm tắt) | 2. Channel/nhóm lead chung cho môi giới thử | 3. Khanh forward bài từ bot leads |
|---|---|---|---|
| **Dữ liệu sẵn có chưa** | Radar **có** các trường (quận, phòng, giá, thời hạn, ngày dọn, link bài) nhưng **chưa xuất từng lead**; chỉ xuất số đếm **[đã xác minh theo tài liệu 29/11]**. Lọc «người thuê thật, không phải môi giới giả, 72 giờ» làm được ở Radar **[thiếu bằng chứng: chưa mở code Radar]** | Có: bot leads đã gửi ~114 tin/ngày vào một chat; đổi đích sang channel là chỉnh phía Radar **[chưa kiểm: không biết tin có kèm tên/SĐT không]** | Có, sẵn trong chat của Khanh |
| **Việc code** | TrueNest: viết hàm khớp lead↔căn, thẻ có nút, trần số môi giới mỗi lead, nhật ký. Tôi ước lượng ~3–5 ngày + test (**không đo**); phía Radar: xuất từng lead và gỡ khoá, cần phiên Radar | Gần như không (phía Radar đổi đích) **[chưa kiểm]**. TrueNest không điều tiết, không đo được ai xem | Không code |
| **Pháp lý dữ liệu cá nhân** | **Cao.** Link bài gốc dẫn tới đúng một người thật; TrueNest gom từ tài khoản phụ rồi chuyển cho bên thứ ba không có đồng ý (Nghị định 13/2023 yêu cầu đồng ý khi xử lý và chuyển, theo tài liệu 29/11; **chưa hỏi luật sư**) | **Cao nhất.** Công bố hàng loạt cho cả nhóm, không thu hồi được, người ngoài có thể lọt vào nếu link bị chuyển tiếp; nếu tin có SĐT thì lộ trực tiếp | **Như cách 2**, chỉ khác là thủ công; ~51 người/ngày thì Khanh không forward nổi cho 20 người đều đặn |
| **Lead trùng giữa nhiều môi giới** | Cần trần (tài liệu đề xuất 3 môi giới/lead; luồng khách của TrueNest đang mời tối đa 5 môi giới mỗi vòng, `LEAD_BROKERS_PER_ROUND`). Người tìm nhà vẫn có thể bị nhiều môi giới nhắn qua Facebook cùng lúc | **Không có điều tiết**: 20 môi giới thấy cùng một lead, người đăng bị nhắn dồn | Như cách 2; ngoài ra Radar chưa gom đúng trùng (lỗi cụm ẩn danh 78 bài, phải sửa trước) |
| **Rủi ro khác** | Gắn cờ «có liên hệ» sai 75 bài do lỗi gom ẩn danh (phải sửa); tài khoản Facebook phụ bị khoá thì Radar ngừng | Môi giới ngoài đợt thử vào channel; mất «mồi» độc quyền | Phụ thuộc Khanh |
| **Ba nhãn** | Khả thi kỹ thuật: **thiếu bằng chứng** (chưa mở Radar). Pháp lý: **chưa kiểm** (cần luật sư) | Khả thi kỹ thuật: **thiếu bằng chứng**. Pháp lý: **rủi ro cao đã nêu trong tài liệu 29/11** | Khả thi: **đã xác minh** nhưng không mở rộng được |

**Đánh giá, không tô hồng**
- Hứa «có lead thật từ Radar» làm đền đáp hoặc «mồi» là hứa thứ **hiện bị khoá và chưa có code**. Không đưa vào lời mời trước khi chạy được.
- Cách 2 và 3 rẻ nhất về công và rủi ro nhất về pháp lý; tôi **không đề xuất**.
- Cách 1 là phương án B của tài liệu 29/11, đo ra hợp lệ về kỹ thuật nhưng cần luật sư, phiên Radar và 3–5 ngày code; chỉ nên thử với 1–2 môi giới và chỉ với lead đã lọc (không môi giới giả, trần 3 môi giới).
- **Mức an toàn đề xuất, làm được ngay trên cái đã có:** (1) giữ câu số đếm Radar sau đăng ký và khối số đếm trong bản tin sáng (đã gộp, tệp tươi); (2) thêm cho bản tin sáng «nhu cầu ẩn danh theo ô» (ví dụ «hôm nay 4 người tìm 1PN Sơn Trà dưới 10 triệu; kho của anh chưa có căn như vậy»), dùng đúng các ô số đếm sẵn có; **đã có hàm** (L4–L5 trong `.coord/demandhook-2026-11-29/spec.md`: «căn hợp nhiều nhất», «người ta tìm mà kho chưa có»); (3) lead thật đi qua **Ember** (phương án C của tài liệu 29/11): người tìm nhà tự đăng ký nên đồng ý hợp lệ, luồng ghép khách tới môi giới đã có trong TrueNest. Công sức (1)+(2) ước lượng ≤ 1 ngày vì phần lớn đã có; (3) phụ thuộc người đưa người tìm nhà vào Ember và tên miền.
- Câu hỏi cho luật sư nên thêm: «TrueNest có được dùng bài đăng công khai trong nhóm Facebook để gửi số đếm ẩn danh / thẻ nhu cầu / link bài gốc cho môi giới không?» (hiện chưa nằm trong danh sách câu hỏi pháp lý 04/12).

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

### 5.3 Ba số còn thiếu — (Khanh chốt 06/12: làm trang Quản trị theo dõi T1–T8 + dòng bản tin sáng, **không chặn giờ mời**; bảng dưới là phân tích ban đầu của tôi)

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
5. **Trang /s/ chưa bị cổng nhóm chặn trên bản đang chạy**; Khanh quyết đóng luôn (06/12) nhưng nhánh `claude/remindgate2b-0612` mới là WIP chưa gộp, và còn ngoại lệ khách đã đặt lịch (mục 1, ghi chú G6).
6. **Không có hàm xử lý yêu cầu vào nhóm**: bot nhận cập nhật `chat_join_request` nhưng bỏ qua (mục 2.2, 3).
7. **`pilot_reset_staging.sh` xoá luôn cài đặt nằm trong DB**: đo staging 06/12 chỉ có 2 dòng (mã nhóm, link mời) + chế độ dùng thử; nếu quên nhập lại mã nhóm, cổng chặn mọi môi giới (mục 9). Nâng trần AI phải làm **sau** khi dọn.
8. **Quỹ AI «tài khoản mới» 1 USD/ngày dùng chung** cho mọi môi giới chưa có căn hoàn chỉnh: 15–20 người cùng bắt đầu sẽ cạn quỹ, bot lặng lẽ đổi sang bộ đọc luật (`ai/ai_budget.py`, mục 2.3).

### [thiếu bằng chứng]

1. Câu từ chối cho người ngoài nhóm **gửi được thật sau bản sửa TypeError.** Chưa ai thử trên Telegram thật sau khi sửa.
2. Nút «Tham gia nhóm thử nghiệm» trong câu từ chối mở đúng link mời, trên iOS và Android.
3. Mini app báo màn «TrueNest đang mở thử» đúng cho tài khoản phụ ngoài nhóm (`webapp/server.py:221-223` trả 403; màn này chưa ai nhìn trên máy thật).
4. Thời gian duyệt vào nhóm: Khanh có kịp duyệt trong vài phút không; Telegram có tự báo người xin khi được duyệt không.
5. p95 mini app (4,55 giây ngày 27/11) hôm nay còn như vậy không.
6. Giá một lượt AI đọc bài: chưa đo; quyết định nâng trần quỹ «mới» phụ thuộc số này (mục 2.3). Với 20 người, quỹ 1 USD có thể cạn trong giờ đầu.

### [chưa kiểm]
0. **Công cụ cấp Premium hàng loạt cho người thử: CHƯA CÓ, phải có TRƯỚC ngày tắt chế độ thử** (Khanh chốt 06/12: Premium 3 tháng tính từ ngày tắt). Hiện chỉ có cấp từng người (`db/brokers.py:241` `set_tier`, lệnh `/approve`); số ngày mặc định của `/approve` chưa kiểm. Ước lượng ~0,5 ngày viết script (không đo) + một lần chạy thử trên bản sao. Nếu không kịp, người thử rớt về Free đúng ngày tắt (giới hạn 10 căn/giờ trở lại).

1. Bản sao lưu R2 đã bật chưa (G12), DB đã dọn chưa (G14).
2. Ảnh đại diện hai bot và nhãn Ember mới (G10).
3. Chữ nút «Không có căn hợp» đã được Khanh duyệt chưa (nút đã lên main + staging theo điều phối, G4); landing 4 bước 1 đã deploy staging chưa (cd4f7e11 chỉ là commit, chưa thấy ghi deploy).
4. Tệp số đếm Radar thật trên VPS (code đã gộp; Khanh nói phía Radar xong; mục 2.5).
5. Cờ `CONSENT_GATE_ENABLED` trên staging đang bật hay tắt; ba văn bản pháp lý đang ở dạng nháp.
6. Danh sách 15–20 môi giới: Khanh có, tôi chưa thấy.
7. Hướng dẫn `huong-dan-moi-gioi.md` chưa đối chiếu lại với HEAD.

---

## 8. Câu quyết định

### Đã quyết (popup 06/12)
- **Q1** chia đợt: 5 người tối nay + 10–15 người sau ≥ 24 giờ.
- **Q2** trần AI: «tài khoản mới» 1→5 USD/ngày, hệ thống 5→10 USD/ngày trong 2 ngày đầu.
- **Q5** điều kiện Radar: đã kiểm, tệp còn tươi (mục 2.5).
- **Q6** đền đáp: A, Premium 3 tháng. Khanh hỏi thêm về lead từ Radar: mục 4.6.
- **Q8** dọn DB: duyệt trình tự 8 bước ở mục 9.

- **P1** giữ dữ liệu: **đưa nguyên DB staging (sau dọn) lên prod và trỏ tên miền staging sang web prod** (thay quyết định 05/12 «DB prod trống»).
- **P3** lead Radar + đền đáp bổ sung: **mức an toàn** (số đếm + nhu cầu ẩn danh theo ô trong bản tin sáng + lead thật qua Ember); không hứa lead Radar trong lời mời; **không thêm D và C**; thêm câu hỏi luật sư.
- **P4** link /s/ của môi giới đã rời nhóm: **đóng hẳn, ngoại trừ khách đã đặt lịch xem trạng thái và huỷ được** (xem dòng P4 bên dưới và mục 1, ghi chú G6).

### Còn mở
- **P2** (Khanh chốt 06/12): (1) **sửa script dọn để TỰ GIỮ cài đặt Quản trị và chế độ thử** (điều phối đã giao agent); (2) **dựng trang Quản trị theo dõi môi giới thử, làm đủ T1–T8 và dòng «vào nhóm / đã mở bot» ở bản tin sáng, KHÔNG chặn giờ mời** (đã giao agent); (3) **chưa làm** chuông báo yêu cầu vào nhóm; nút «Không có căn hợp» đã lên main `852c509e` + staging (theo điều phối).
- **P4 (Khanh chốt lại 06/12, thay lần trước «không ngoại lệ»):** môi giới rời nhóm thì `/s/` và `/m/` **đóng hẳn** (không xem trang, không đặt lịch mới), **NGOẠI TRỪ khách đã đặt lịch vẫn xem trạng thái và huỷ được lịch của mình**. Đối chiếu nhánh `claude/remindgate2b-0612` (`fb928343`) ở mục 1, ghi chú G6.

### Còn mở
- **`CONSENT_GATE_ENABLED`** chưa hỏi: đề xuất giữ tắt trong đợt thử (văn bản pháp lý còn nháp).

## 9. Dọn DB staging và bật chế độ dùng thử (`pilot_reset_staging.sh`) — điều phối chạy, tôi KHÔNG chạy

Đã đọc nguyên script (`deploy/vps/pilot_reset_staging.sh`, viết 27/11). Chạy không tham số chỉ in kế hoạch và số đếm; thêm `--yes` mới làm thật.

**Xoá gì:** **không xoá gì.** Script chuyển (mv) tệp DB (kèm `-wal`, `-shm`) và cả thư mục ảnh sang `…/backups/pre-pilot-<giờ VN>/`, rồi tạo DB mới rỗng bằng `db.migrate` và thư mục ảnh rỗng.
**Giữ gì:** `market_cells.db` (script không chạm; ngày 27/11 tệp này chưa có trên staging), thư mục `bridge/` (phiên đăng nhập Zalo/WhatsApp, khỏi quét QR lại), tệp env, log.
**Sao lưu:** có. Trước khi chuyển, script chụp DB bằng API sao lưu của SQLite rồi kiểm toàn vẹn (`integrity_check`); thất bại thì dừng (`set -e`). Bản cũ nằm nguyên ở thư mục backups; lệnh lùi lại in ở cuối (`mv` ngược, dừng/bật lại 6 dịch vụ).
**Làm gì theo thứ tự:** chụp + kiểm → dừng 6 dịch vụ staging (embed, zalo, wa, renter, broker, web) → chuyển DB và ảnh → `db.migrate` → bật lại → đợi 15 giây → kiểm sức khoẻ → in số đếm sau.
**Thời gian gián đoạn:** chưa đo; chỉ biết có `sleep 15` và các bước dừng/bật. Cả bot và web **tắt vài chục giây đến vài phút** **[chưa kiểm]**; chạy khi chưa có môi giới thật nào đang dùng.

### Phát hiện quan trọng: script này xoá luôn cài đặt nằm trong DB (mã nhóm, link mời, chế độ dùng thử)
Script viết trước GROUPGATE. Các cài đặt Quản trị nằm trong bảng `settings` **bên trong DB** (`db/settings.py:526-537`), chỉ lưu khoá đã đổi khỏi mặc định. Chuyển DB đi = mất các dòng đó. **Số đo của điều phối (chỉ đọc, staging 06/12 ~16:00 VN):** bảng `settings` chỉ có **2 dòng**: `GROUPGATE_CHAT_ID` và `GROUPGATE_INVITE_LINK`; `pilot_mode` đang `enabled=1`; `settings_audit` 3 dòng. Mọi khoá khác (công tắc cổng nhóm, trần AI, giá, phí…) **đang ở mặc định**, không lưu trong DB, nên dọn **không** làm mất thêm gì.
**Thứ mất thật:** (1) mã nhóm, (2) link mời, (3) chế độ dùng thử, (4) liên kết Zalo/WA của Kevin. Dòng nhắc cuối script chỉ nói `/pilotmode` và Zalo của Kevin, không nhắc hai cài đặt nhóm. **[đã xác minh bằng đọc code + số đo của điều phối]**
**Thứ tự quan trọng:** nâng trần AI (5 và 10 USD) phải làm **SAU** khi dọn; làm trước sẽ mất, vì đó là hai dòng mới trong bảng `settings` của DB cũ.

Sau khi reset, công tắc cổng nhóm vẫn ở **mặc định BẬT** (không đổi) nhưng **mã nhóm trống**: theo `core/group_gate.py:112-114`, mọi môi giới (trừ admin và tài khoản thử) bị chặn. Không nguy hiểm nếu chưa ai được mời, nhưng nếu quên nhập lại mã nhóm thì người được mời nhận câu từ chối dù đã vào nhóm.

### Danh sách cần chụp lại TRƯỚC khi dọn (điều phối đọc, chỉ đọc)
Bảng `settings` chỉ lưu khoá đã đổi khỏi mặc định (`db/settings.py:526-537`); đo staging 06/12 chỉ có 2 dòng. Vẫn nên chụp **cả bảng** ngay trước khi dọn (phòng có dòng mới thêm giữa chừng), không chọn khoá:
- `SELECT key, value FROM settings;` và `SELECT * FROM settings_audit ORDER BY id;` (nhật ký ai đổi gì).
- `SELECT * FROM pilot_mode;` (chế độ dùng thử nằm bảng riêng, không phải `settings`) và `SELECT * FROM ai_budget_overrides;` nếu bảng có (nâng trần AI tạm).
Bảng dưới là **danh sách đặt lại** sau khi dọn; cột «Cần đặt» ghi giá trị cần có. Chỉ hai dòng cổng nhóm hiện có trong DB; còn lại là mặc định, chỉ đặt khi Khanh muốn khác mặc định:

| Nhóm | Khoá | Cần đặt sau dọn |
|---|---|---|
| Cổng nhóm (2 dòng mất) | `GROUPGATE_CHAT_ID`, `GROUPGATE_INVITE_LINK`; `GROUPGATE_ENABLED` mặc định **bật** | mã `-1005734673709`; link mời `t.me/+P6x_t1ObSwxhYTg5` (ghi nhớ 05–06/12); công tắc bật sẵn |
| Trần AI (Khanh quyết 06/12; làm SAU khi dọn) | `AI_NEW_BROKER_DAILY_USD` (mặc định 1,0), `AI_DAILY_BUDGET_USD` (mặc định 5,0) | **5,0** và **10,0** trong 2 ngày đầu; sau đó trả về 1,0 và 5,0 hoặc quyết lại. Giữ nguyên `AI_NEW_BROKER_DAILY_CAP` 30 lượt/người trừ khi Khanh đổi |
| Khách thuê | `RENTERGATE_MODE` (mặc định 1), `RENTERGATE_CHAT_ID` | theo giá trị chụp được |
| Tiền và chế độ thử | `PILOT_MODE` (bảng `pilot_mode`), `TRUENEST_FEE_ENABLED/RATE/WINDOW_DAYS`, `PREMIUM_PRICE_VND`, `PAYMENT_BANK`, `PAYMENT_MOMO`, `DEBT_GRACE_DAYS`, `DEBTGATE_ENABLED`, `PERSONAL_TRIAL_DAYS` | theo giá trị chụp; **không đổi số tiền trên staging** nếu chưa hỏi Khanh (landing đang đọc giá từ staging) |
| Cầu và cờ hệ thống | `BRIDGE_ZALO_ENABLED`, `BRIDGE_WA_ENABLED`, `CONSENT_GATE_ENABLED` (mặc định tắt), `LAUNCH_PHASE`, `LISTING_AI`, `DESC_AI`, `REPLY_AI`, `TRANSLATION_ENABLED` | theo giá trị chụp |
| Giới hạn vận hành | `LISTING_RATE_*_PER_HOUR`, `BROADCAST_*`, `SEND_MAX_LISTINGS`, `PHOTO_DAILY_CAP`, `REMIND_DAILY_CAP`, `ADMIN_*` | chỉ nếu bảng chụp cho thấy đã đổi |

Có 80 khoá khai báo trong `db/settings.py`; mọi dòng có trong bảng chụp đều phải nhập lại (hiện: 2). Nên lưu bản chụp thành tệp (ngoài thư mục backups của script) rồi so lại sau khi nhập.

### Trình tự đề xuất (ngay trước giờ mời) — **Khanh đã duyệt 06/12**
(Cập nhật 06/12: Khanh chốt **sửa script dọn để tự giữ cài đặt Quản trị và chế độ thử**, điều phối đã giao agent. Khi script mới xong, bước 3 và 4 dưới đây chỉ còn là **kiểm lại bằng mắt** mã nhóm, link mời, `pilot_mode`; nâng trần AI vẫn làm sau dọn. Nếu script chưa xong giờ mời, dùng trình tự nhập tay như dưới.)
1. Cổng G1–G3 và G7–G9 đã xong **trước** (để biết cổng hoạt động), chụp bảng `settings` (2 dòng: mã nhóm `-1005734673709` và link mời), `pilot_mode`, `settings_audit`.
2. Điều phối chạy script không tham số (xem kế hoạch), rồi `--yes`.
3. **Nhập lại** trong Quản trị: mã nhóm, link mời; rồi **nâng trần AI** (`AI_NEW_BROKER_DAILY_USD` 5, `AI_DAILY_BUDGET_USD` 10; mục 2.3). Công tắc cổng nhóm đã bật sẵn theo mặc định, chỉ cần kiểm.
4. Admin gõ `/pilotmode on` trên bot staging (mất khi reset vì nằm trong bảng `pilot_mode` của DB).
5. Kevin nối lại `/linkzalo`, `/linkwhatsapp`; ba tài khoản thử đặt lại cài đặt cá nhân.
6. Chạy lại cổng G1–G3 (người ngoài nhóm bị chặn, người trong nhóm qua) **sau** reset, vì DB mới.
7. Chỉ khi 6 đạt mới gửi lời mời đầu tiên.
8. Điều phối chụp màn hình số đếm sau (`brokers` 0 hoặc chỉ tài khoản thử, `deals` 0).

Nên đổi script (hoặc làm thành checklist) để dòng nhắc cuối in thêm «nhập lại mã nhóm và link mời». Việc sửa script do điều phối quyết; tôi không sửa.

## 10. Giữ dữ liệu của môi giới thử khi chuyển sang prod

Khanh hỏi: môi giới thử muốn giữ dữ liệu thì làm sao. Hiện quyết định 05/12 (ghi nhớ `project-prod-cutover-05-12`) là **DB prod mới, trống**; lúc đó staging chỉ có dữ liệu thử của tài khoản nội bộ. Sau khi chạy mục 9, DB staging sẽ chỉ chứa dữ liệu thật của môi giới, nên **quyết định cũ nên xét lại** (Khanh quyết, câu Q9).

### 10.1 Cái gì khác nhau giữa staging và prod (đã đọc)
- **Hai bot khác nhau.** Môi giới đang trò chuyện với @truenest_assistant_stagingbot; prod dùng token 2 bot đang chạy trên Windows (tên khác). Môi giới phải **mở bot mới và bấm Bắt đầu**; Telegram không cho bot nhắn trước. Lịch sử chat không chuyển được.
- **Mã định danh môi giới** là mã người dùng Telegram, giống nhau ở mọi bot. Nếu DB prod có sẵn hàng của họ, `cmd_start` coi là người cũ và không hỏi lại xưng hô/SĐT (`bot.py:476` nhánh `existing`), trừ khi thiếu cả SĐT lẫn xưng hô.
- **Tên miền:** mini app staging `staging.truenest.vn`, prod `app.truenest.vn`.
- **Cổng nhóm:** bot prod (token khác) cũng phải là quản trị viên nhóm thì mới kiểm thành viên được (cổng G8 làm lại cho prod).
- **Link /s/ đã gửi khách** là địa chỉ đầy đủ với tên miền ghi sẵn trong tin (`db/send_message.py:206-211`); khách đang cầm link `https://staging.truenest.vn/s/<mã>`. Mã nằm trong bảng `share_pages` (`db/core.py:419`, `db/share.py:113`).

### 10.2 Hai cách chuyển — **Khanh chọn Cách 1 (06/12, P1)**

| | Cách 1: **đưa nguyên DB staging lên prod** | Cách 2: **xuất–nhập từng bảng** (DB prod rỗng) |
|---|---|---|
| Cái gì sang | **Tất cả**: môi giới, căn, ảnh (kèm thư mục ảnh), khách, lịch xem, deal, `share_pages` (mã link giữ nguyên), đặt lịch của khách, đồng ý điều khoản, miễn phí deal | Chỉ phần chọn: thường là môi giới, căn + ảnh, khách, lịch, deal, `share_pages`, đồng ý điều khoản |
| Công cụ có sẵn | Có mẫu: chụp bằng API sao lưu SQLite + kiểm toàn vẹn + `db.migrate` (mục 9 dùng đúng cách đó); sao lưu R2 có sẵn script khôi phục `restore_r2.sh` | **Không có** công cụ xuất–nhập (đã tìm `export`, `import`, `transfer` trong `db/` và `scripts/`: không có) |
| Công sức (ước lượng của tôi) | ~0,5 ngày + 1 buổi tập dượt trên bản sao | 3–5 ngày + test; DB có ~128 bảng (đo 27/11), dễ để dòng mồ côi (vector ảnh, bản dịch, kho) |
| Rủi ro | Mang theo cài đặt Quản trị cũ và tài khoản thử nội bộ (phải xoá/đặt lại); mang theo cả nhật ký lỗi hiếm; cần chắc prod nhận đúng schema | Quên bảng → thiếu dữ liệu âm thầm; lệch khoá ngoại; mã link /s/ lệch thì link khách chết |
| Khi nào hợp | **Khuyến nghị** nếu cắt prod trong vài tuần và dữ liệu staging đã sạch từ mục 9 | Chỉ khi buộc DB prod rỗng (ví dụ yêu cầu pháp lý tách dữ liệu thử khỏi thật) |

### 10.3 Link /s/ đã gửi khách — **Khanh chọn đường 2 (trỏ tên miền staging sang web prod)**
Nếu dùng Cách 1, mã link giữ nguyên trong prod. Nhưng tin khách đã nhận chứa tên miền **staging**. Để link cũ còn sống sau cắt chuyển có hai đường:
1. **Giữ `staging.truenest.vn` chạy** (nguyên dữ liệu cũ) thêm một thời gian. Link cũ vẫn mở, nhưng **đặt lịch xem mới của khách vào DB staging, không vào prod** (bị tách đôi dữ liệu).
2. **Đổi đích đường hầm Cloudflare của `staging.truenest.vn` sang web prod** (hoặc chuyển hướng 301 `/s/*` sang `app.truenest.vn/s/*`) sau khi DB prod đã có cùng mã. Một nơi dữ liệu. Chưa thử: cần kiểm web prod có chấp nhận tên miền cũ không, và redirect có làm hỏng nút «đặt lịch» **[thiếu bằng chứng]**. Ước lượng ~0,5 ngày, thuộc việc hạ tầng/Cloudflare.
Chuyển link kiểu khác (tin gửi lại khách) là không khả thi: bot không nhắn lại khách.

### 10.3b Kế hoạch việc cho quyết định P1 (đề xuất thứ tự; công sức là ước lượng của tôi, chưa đo)
1. **Ngay trước cắt:** dừng staging ghi; chụp DB bằng API sao lưu (cách mục 9) + kiểm toàn vẹn; chép **cả thư mục ảnh**. Gỡ tài khoản thử nội bộ khỏi DB chụp (Kevin, Test Abc, chủ ảo) hoặc để lại có chủ ý.
2. **Đưa lên prod:** đặt vào đường dẫn DB prod, chạy `db.migrate` của bản prod, **không** chạy `pilot_reset_staging.sh` ở prod. ~0,5 ngày + 1 buổi tập dượt trên bản sao.
3. **Cài đặt đi theo DB:** bảng `settings` (mã nhóm, link mời, trần AI nếu đã nâng) và `pilot_mode` sẽ nằm trong DB prod. Kiểm lại bằng mắt: mã nhóm đúng, trần AI về mức Khanh muốn cho prod (không mặc nhiên giữ 5/10 USD sau 2 ngày đầu), `PILOT_MODE` theo quyết định ngày đầu prod (ghi nhớ 05/12: bật, phí tắt).
4. **Bot prod và nhóm:** bot prod (token khác) phải là quản trị viên nhóm thử nghiệm; kiểm lại G1–G3 trên prod trước khi báo môi giới.
5. **Tên miền:** trỏ đích đường hầm Cloudflare của `staging.truenest.vn` sang web prod (hoặc chuyển hướng `/s/*` sang `app.truenest.vn`), ~0,5 ngày; **chưa thử**: kiểm web prod có chấp nhận tên miền cũ không (`Host`), nút «đặt lịch» và ảnh có chạy, và lưu ý bản staging sau cắt không còn nơi nào phục vụ mini app.
6. **Môi giới:** báo trước (mục 10.5): mở bot mới, bấm Bắt đầu; dữ liệu hiện lại; link cũ vẫn mở.
7. **Đối chiếu sau cắt:** số dòng `brokers`, `tg_listings`, `clients`, `share_pages`, số tệp ảnh trước và sau phải **bằng nhau**; thử một link /s/ cũ.
8. **Lùi:** giữ bản chụp DB và staging nguyên vẹn thêm vài ngày; lùi = đổi lại đích tên miền và tắt bot prod.
Rủi ro riêng của lựa chọn này: DB mang theo mọi dữ liệu thử của môi giới (kể cả dữ liệu nhập dở, ảnh lỗi); mã người dùng giống nhau nên không đụng hàng; nhưng bot prod chỉ nhắn được người đã bấm Bắt đầu ở bot prod, nên **nhắc lịch và báo khách hợp sẽ không tới môi giới chưa mở bot prod** cho tới khi họ bấm.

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
