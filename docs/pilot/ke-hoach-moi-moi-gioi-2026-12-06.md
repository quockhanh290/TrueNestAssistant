# Kế hoạch đợt mời môi giới dùng thử TrueNest trên staging (soạn 06/12/2026)

Viết cho Khanh. Chỉ đọc code và tài liệu có sẵn; chưa nhắn ai, chưa ghi DB, chưa deploy. Đọc ở nhánh `claude/pilot-invite-plan-834586` (HEAD `cd4f7e11`).

Ba nhãn dùng xuyên suốt: **[đã xác minh]** (đọc code thật hoặc tài liệu có số), **[thiếu bằng chứng]** (có lý do tin nhưng chưa ai thấy tận mắt), **[chưa kiểm]** (chưa ai nhìn).

## 0. Tóm tắt một trang

1. **Chưa nên gửi lời mời đầu tiên khi 3 việc sau chưa xanh:** (a) câu từ chối cho người ngoài nhóm gửi được thật (đang sửa lỗi TypeError), (b) thử thật một người trong nhóm đi hết đường từ Bắt đầu đến thẻ căn đầu tiên, (c) bot staging là quản trị viên của nhóm. Ba việc này kiểm trong vài phút, không cần ai ngoài Khanh và phiên điều phối.
2. **Đợt 1 chỉ 2 người** (tối 06/12), đợt 2 thêm 3–5 người sau 3 ngày nếu số đo ổn. Khanh chưa có tên ai trong tài liệu nào tôi tìm được (xem mục 2): Khanh cần đưa tên.
3. **Hành trình thật của một môi giới mới dài 9 bước, trong đó 2 bước nằm ngoài tay họ** (chờ Khanh duyệt vào nhóm; chờ tự nhận ra phải quay lại bot). Chỗ dễ rớt nhất là bước duyệt: nếu Khanh duyệt chậm, môi giới nguội.
4. **Điều kiện cũ cần Khanh nói rõ là còn hay bỏ:** ngày 29/11 Khanh quyết «làm xong phương án A (số đếm Radar) rồi mới mời». Hôm nay Khanh muốn mời ngay. Tôi không thấy chỗ nào ghi A đã xong hay đã được bỏ điều kiện. **[chưa kiểm]**
5. **Số đo theo dõi:** phần lớn đã có sẵn ở bản tin sáng của bot ops và màn Quản trị › Môi giới; còn thiếu 3 số quan trọng cho đợt thử (xem mục 5.3).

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
| G13 | **Chế độ dùng thử bật** (`/pilotmode on`) | Bot staging, admin gõ lệnh | Khanh (lệnh ghi DB nên Khanh quyết) | Bot trả «đang bật». Không bật thì môi giới mới dính trần 10 căn/giờ ngay giờ đầu khi chuyển tiếp hàng loạt bài cũ (`db/listing_rules.py:897`) |
| G14 | **Dọn dữ liệu giả trước khi mời** | Hỏi Khanh: `pilot_reset_staging.sh --yes` đã chạy chưa | Khanh duyệt, điều phối chạy | DB không còn căn và yêu cầu giả của tài khoản thử; nếu chưa dọn thì môi giới thật sẽ nhận báo «có khách hợp» từ khách giả. Đã có hạn chế là phải nối lại Zalo/WA của Kevin sau khi dọn |
| G15 | **Tên miền staging sống** | `curl https://staging.truenest.vn/api/health` | Điều phối | Trả 200. Tài liệu 03/12 nói đã chuyển, link /s/ gửi từ lúc chuyển trở đi sống bền |
| G16 | **Điều khoản và chính sách** | Xem cờ `CONSENT_GATE_ENABLED` đang bật hay tắt trên staging | Khanh quyết | Quyết rõ bật hay tắt (Q5). Mặc định trong code là **tắt** (`db/settings.py:80`); văn bản pháp lý đang là bản nháp chưa luật sư duyệt |

**Ghi chú G2 (độ trễ):** kết quả «hợp lệ» nhớ 10 phút, «bị chặn» nhớ 1 phút (`core/group_gate.py:30-31`). Nên người vừa được duyệt có thể phải đợi tối đa 1 phút mới dùng được. Nếu họ thử trong 1 phút đó họ nhận câu từ chối rồi mới qua. Đã thiết kế như vậy; chỉ cần dặn trong tin mời «nếu bot báo chưa mở, đợi 1 phút bấm lại».

**Ghi chú G6 (link /s/):** trang khách `/s/` **không** gọi cổng nhóm; phía khách không bao giờ hỏi module này (`core/group_gate.py` phần đầu tệp ghi rõ, và `webapp/server.py:221-223` chỉ chặn đường API của môi giới). **[đã xác minh bằng đọc code]**. Hệ quả: môi giới rời nhóm vẫn có link /s/ cũ mở được cho khách; nhưng khách đặt lịch xem qua link đó rồi thì tin báo về môi giới sẽ bị chặn gửi (cửa gửi chung của bot kiểm nhóm, `tgkit/tg_rate_limit.py:134`). Nghĩa là khách đặt lịch, môi giới ngoài nhóm không nhận được tin. Trường hợp hiếm trong đợt 1 nhưng nên biết. **[thiếu bằng chứng: chưa chạy thật]**

---

## 2. Chọn ai mời

**Điều tôi tìm được:** trong `docs/pilot/`, `.coord/` và hai ghi nhớ 27/11 và 29/11 **không có tên môi giới nào**. Chỉ có nguyên tắc: «mời 2–3 môi giới quen» (27/11) và «khi mời hỏi họ đăng căn ở nhóm Zalo hay Telegram; nếu Zalo thì đường chính là cầu Zalo» (29/11). **Khanh cần đưa 2–3 tên.** Tôi không đoán.

**Tiêu chí chọn (đề xuất)**
1. Đang đăng căn **hằng ngày**, có sẵn ≥10 bài trong tuần để chuyển tiếp; có ít nhất 1 khách đang tìm. Không có dữ liệu thì không thấy được giá trị.
2. **Đã có Telegram và dùng thường xuyên.** Hệ thống nhắn nhắc lịch, phí, khớp liên môi giới chỉ qua Telegram (ghi nhớ 02/12). Người chỉ dùng Zalo sẽ không thấy gì.
3. Chịu nói thẳng khi thấy khó dùng, và Khanh nhắn lại được trong ngày.
4. Khác nhau: người đăng nhóm Zalo (thử cầu Zalo), người đăng nhóm Telegram (thử chuyển tiếp thẳng), người có khách (thử khớp khách).
5. Không chọn môi giới có thể coi TrueNest là đối thủ hay phản ứng mạnh nếu hỏng lần đầu.

**Số người từng đợt**

| Đợt | Khi | Số người | Điều kiện sang đợt kế |
|---|---|---|---|
| 1 | tối 06/12 | **2** (một người đăng nhóm Telegram, một người đăng nhóm Zalo) | Sau 72 giờ: cả 2 đã có ≥ 5 căn lưu và ≥ 1 khách; không có lỗi mất dữ liệu; câu hỏi chưa trả lời ≤ 2 |
| 2 | ~10/12 | thêm 3–5 | Sau tuần đầu: ít nhất 1 lượt khớp khách→căn hoặc 1 trang /s/ khách mở thật |
| 3 | sau khi chốt phí và điều khoản | mở rộng theo nhu cầu | — |

Lý do đợt 1 chỉ 2 người: bản staging thử lần đầu với người ngoài, cầu Zalo dùng giao thức không chính thức (nick phụ có thể bị khoá), mini app đo p95 4,55 giây ngày 27/11 (thiếu số đo hôm nay).

**Việc cần làm cùng lúc khi mời (từ ghi nhớ 29/11):** hỏi mỗi người đăng ở nhóm Zalo hay Telegram và ghi lại. Kết quả cho biết có cần ưu tiên cầu Zalo hay việc «thêm bot vào nhóm» (hiện A-2 để sau).

---

## 3. Hành trình môi giới từ lúc nhận lời mời

Đối chiếu code HEAD `cd4f7e11`. Bước «của họ» là việc họ phải bấm; bước «chờ» là việc ngoài tay họ.

| Bước | Họ làm gì | Bot/Khanh làm gì | Dễ kẹt |
|---|---|---|---|
| 1 | Nhận tin mời, bấm link landing hoặc link nhóm | — | Link nhóm công khai nên ai cũng xin vào được; tốt nhờ bật duyệt |
| 2 | Xin vào nhóm «TrueNest – Môi giới thử nghiệm» | Khanh nhận yêu cầu | **Khanh duyệt chậm là điểm rớt số 1.** Không có chuông riêng: bot không nghe yêu cầu vào nhóm (`chat_join_request` chỉ được liệt kê ở danh sách update của luồng Business, `broker_clients/feat_tg_business.py:20`, không thấy xử lý). **[thiếu bằng chứng: chưa xác nhận Khanh có báo yêu cầu chờ ở điện thoại]** |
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

## 4. Bản nháp lời mời — **CHỜ KHANH DUYỆT NGUYÊN VĂN, CHƯA DÙNG, KHÔNG GỬI AI**

Hai phương án ngắn. Cả hai nói rõ: vào nhóm trước, bản thử, miễn phí, nhắn Khanh khi vướng. Không nói nguồn Facebook; không hứa tính năng chưa có. Số điện thoại/Zalo của Khanh để trống `{…}` cho Khanh điền.

**Phương án 1 — ngắn, kiểu nhắn riêng (Zalo hoặc Telegram)**

> Chào anh/chị [tên], em là Khanh. Em đang thử Daisy, trợ lý ảo trên Telegram cho môi giới cho thuê ở Đà Nẵng: chuyển tiếp bài đăng vào là có thẻ căn, gửi khách một link có ảnh và bản đồ.
> Em mời anh/chị dùng thử, miễn phí trong giai đoạn thử. Anh/chị bấm link này xin vào nhóm thử nghiệm, em duyệt ngay: https://t.me/+P6x_t1ObSwxhYTg5
> Vào nhóm xong, anh/chị mở @truenest_assistant_stagingbot và bấm Bắt đầu nhé. Chỗ nào vướng anh/chị chụp màn hình gửi em, em sửa trong ngày.

**Phương án 2 — kể lợi ích bằng một tình huống**

> Anh/chị [tên] ơi, em có công cụ thử cho môi giới: anh/chị chuyển tiếp bài đăng từ nhóm vào Telegram, bot tự lưu căn và gợi ý căn hợp khi anh/chị nhập khách đang tìm. Đang ở bản thử, miễn phí, chỉ mời vài anh/chị đầu tiên.
> Nếu anh/chị muốn thử: xin vào nhóm tại https://t.me/+P6x_t1ObSwxhYTg5 (em duyệt tay), rồi mở @truenest_assistant_stagingbot. Em nhắn lại ngay khi anh/chị gặp khó.

**Cần Khanh quyết khi duyệt:** xưng hô «anh/chị» (đã có quyết định 05/12 rút ý «anh/chị» trong bot, nhưng tin nhắn người-với-người của Khanh là chuyện khác); có gửi kèm tệp `docs/pilot/huong-dan-moi-gioi.md` không (hướng dẫn đó ghi theo bản `a585f4fe` 27/11, **chưa đối chiếu lại với HEAD**, ví dụ chưa nhắc nhóm thử nghiệm và còn tên «Linh» ở bản cũ `pilot-broker-guide-2026-10-21.md`).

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

### 5.3 Số CHƯA có sẵn cho mục đích «đợt thử» (đề xuất, Khanh quyết có làm không)

1. **Phễu từng môi giới:** vào nhóm → /start → lưu căn đầu → khách đầu → gửi link đầu. Hiện chỉ có «hoạt động 7 ngày» và các dấu cần chú ý; không có cột thời điểm của từng bước. Tôi chưa mở dòng chi tiết để đếm cột có sẵn **[chưa kiểm]**.
2. **Người được duyệt vào nhóm nhưng chưa bao giờ mở bot** (rớt ở bước 4). Cần so thành viên nhóm với bảng môi giới; bảng `broker_group_status` chỉ lưu người đã từng chạm bot (`db/group_status.py`).
3. **Số lần bị câu từ chối và chuyện câu từ chối có gửi được không.** Có log cảnh báo (`groupgate: refusal to … not delivered`) nhưng không có số đếm gom.

Nếu không làm 3 số này, đợt 1 (2 người) vẫn theo dõi tay được bằng cách hỏi họ và đọc Quản trị mỗi sáng.

### 5.4 Cách thu phản hồi

- Hỏi trực tiếp hai câu vào ngày 1 và ngày 3: «Anh/chị làm được gì rồi?» và «Chỗ nào làm anh/chị muốn bỏ?». Ghi nguyên văn vào một tệp ghi chép chung (đề xuất `docs/pilot/phan-hoi-dot-1.md`, nối thêm, mỗi dòng ngày + người + câu).
- Khuyến khích chụp màn hình gửi Khanh (đã ghi trong hướng dẫn 27/11).
- Cuối ngày 7: một cuộc gọi 10 phút mỗi người.

### 5.5 Ngưỡng dừng / lùi (đề xuất, Khanh chỉnh)

| Tình huống | Hành động |
|---|---|
| Mất hoặc sai dữ liệu của môi giới (căn biến mất, lẫn tài khoản) | **Dừng mời ngay**, báo hai người đang dùng, khôi phục từ bản sao lưu (cần G12 xong) |
| Câu từ chối lại không gửi được, hoặc người trong nhóm bị chặn nhầm | Tắt công tắc nhóm (Quản trị › Môi giới) là cách lùi nhanh: tắt thì mọi người qua như trước khi có cổng (`core/group_gate.py` phần đầu). Cân nhắc kỹ vì tắt = bất kỳ ai có link bot dùng được |
| Đường hầm/tên miền chết, link /s/ khách mở không được | Chạy `staging_tunnel_fix.sh` hoặc xem `docs/ops/staging-domain-2026-12-03.md`; báo hai người |
| Cầu Zalo bị khoá nick | Nói thẳng với người dùng Zalo, quay về chuyển tiếp thẳng vào bot |
| 2 người cùng im 3 ngày hoặc cùng nói «khó dùng» ở bước 8 | Không mời đợt 2; sửa trước |

---

## 6. Hỗ trợ

- **Ai trả lời môi giới khi kẹt:** Khanh (người duy nhất họ quen). Đề xuất khung giờ: trả trong 2 giờ ban ngày giờ VN, trong ngày với việc không gấp. Đêm nay Khanh ở VN (giờ máy ở Calgary lệch 14 giờ; không suy giờ bằng đầu, xem đồng hồ). Điều phối đọc lỗi ở log sau khi Khanh chuyển ảnh chụp.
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
6. **Không có bản tin báo yêu cầu vào nhóm**: bot không nghe `chat_join_request` (mục 3, bước 2).

### [thiếu bằng chứng]

1. Câu từ chối cho người ngoài nhóm **gửi được thật sau bản sửa TypeError.** Chưa ai thử trên Telegram thật sau khi sửa.
2. Nút «Tham gia nhóm thử nghiệm» trong câu từ chối mở đúng link mời, trên iOS và Android.
3. Mini app báo màn «TrueNest đang mở thử» đúng cho tài khoản phụ ngoài nhóm (`webapp/server.py:221-223` trả 403; màn này chưa ai nhìn trên máy thật).
4. Thời gian duyệt vào nhóm: Khanh có kịp duyệt trong vài phút không; Telegram có tự báo người xin khi được duyệt không.
5. p95 mini app (4,55 giây ngày 27/11) hôm nay còn như vậy không.
6. Trần AI 30 lượt/ngày cho tài khoản mới có đủ cho giờ đầu chuyển tiếp 10–20 bài không. Chi phí AI staging dưới 0,01 USD/ngày (27/11) cho thấy tiền không phải vấn đề, chỉ là trần lượt; nâng bằng `AI_NEW_BROKER_DAILY_CAP` ở Quản trị.

### [chưa kiểm]

1. Bản sao lưu R2 đã bật chưa (G12), DB đã dọn chưa (G14).
2. Ảnh đại diện hai bot và nhãn Ember mới (G10).
3. Nút «Không có căn hợp» đã gộp chưa (G4); landing 4 bước 1 đã deploy staging chưa (cd4f7e11 chỉ là commit, chưa thấy ghi deploy).
4. Điều kiện cũ «xong phương án A rồi mới mời» (ghi nhớ 29/11) còn hiệu lực hay Khanh đã bỏ.
5. Cờ `CONSENT_GATE_ENABLED` trên staging đang bật hay tắt; ba văn bản pháp lý đang ở dạng nháp.
6. Môi giới nào đáp ứng tiêu chí mục 2: chưa có tên.
7. Hướng dẫn `huong-dan-moi-gioi.md` chưa đối chiếu lại với HEAD.

---

## 8. Câu cần Khanh quyết (gửi qua phiên điều phối)

- **Q1.** Đợt 1 tối nay mời **2 người** (đề xuất) hay 3? Tên là ai, mỗi người đăng ở nhóm Zalo hay Telegram?
- **Q2.** Điều kiện 29/11 «xong phương án A (số đếm Radar) rồi mới mời»: **bỏ** cho đợt 1, hay chờ?
- **Q3.** Nút «Không có căn hợp»: cho phép **mời đợt 1 khi nút chưa có**, hay chờ nút? (Đề xuất: mời, vì đợt 1 chỉ 2 người, Khanh theo dõi tay.)
- **Q4.** Link /s/ của môi giới đã rời nhóm: **giữ mở** cho khách (hiện tại) hay đóng lại?
- **Q5.** Cổng đồng ý pháp lý (`CONSENT_GATE_ENABLED`): **giữ tắt** trong đợt 1 (văn bản chưa có luật sư) hay bật?
- **Q6.** Chọn một trong hai bản nháp lời mời ở mục 4, hoặc sửa; và có gửi kèm hướng dẫn không (nếu có thì cần cập nhật tệp hướng dẫn trước).
- **Q7.** Bật `/pilotmode on` và chạy `pilot_reset_staging.sh --yes` **trước giờ mời**: Khanh duyệt hai việc ghi DB này không?
