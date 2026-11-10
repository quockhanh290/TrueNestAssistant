# Liên môi giới bản 1 — đặc tả năm việc

Ngày viết: 21/10/2026 (giờ Việt Nam; máy chạy giờ Calgary, lúc viết là tối 20/10 ở Calgary).
Người đọc: anh Khanh duyệt, rồi các lượt code.
Cơ sở: mã nhánh chính tại commit de86d61, chỉ đọc. Tài liệu nền: rà soát luồng
`docs/design/xbroker-flow-review-2026-10-20.md` (gọi tắt là **bản rà soát**) và 10 câu anh đã trả lời
ngày 20/10 (gọi là **câu 1 … câu 10**).

Năm việc, theo thứ tự anh đã đặt:
1. Tiêu chí ghép lấy từ một nguồn duy nhất.
2. Nhu cầu đổi khi đang ghép nhóm.
3. Đóng yêu cầu và báo các bên.
4. Bật lại nút Kết nối, chỉ cho người đã đề xuất.
5. Trừ lượt thử Match liên môi giới khi gửi đề xuất lần đầu.

Mỗi việc có sáu phần: (a) hiện trạng mã, (b) hành vi mong muốn và nguồn quyết định, (c) ca biên,
(d) tin nhắn bot và màn mini app, (e) cổng kiểm, (f) tệp phải sửa. Chỗ chưa có quyết định nằm ở
mục **Câu hỏi cho anh** cuối tài liệu, đánh số H1, H2… Tài liệu không tự quyết thay anh: chỗ nào
phụ thuộc câu hỏi thì ghi "theo H…".

**Nhãn bằng chứng** gắn sau mỗi khẳng định:
- **[đã xác minh – chạy thử]**: dựng dữ liệu trên cơ sở dữ liệu tạm, gọi hàm thật, thấy kết quả.
- **[đã xác minh – đọc mã]**: lần tới nhánh mã thật sự chạy, chưa dựng dữ liệu.
- **[thiếu bằng chứng]**: có dấu hiệu nhưng chưa đo được.
- **[chưa ai kiểm]**: phụ thuộc Telegram hoặc máy thật, repo không có cách thử.

Cách chạy thử: script `scratchpad\xb21\probe.py` (trong thư mục tạm của phiên, không nằm trong repo)
đặt `BOT_DB_PATH` sang một tệp tạm mới, dựng môi giới, căn, khách, yêu cầu, rồi gọi thẳng hàm của bot
và máy chủ mini app. Không mạng, không mở `broker_bot.db`. Số đếm trên bản sao dữ liệu gieo (chế độ chỉ
đọc) nằm ở `scratchpad\xb21\seed_counts.py`. Không có tên hay số điện thoại thật trong tài liệu.

---

## Tóm tắt một trang

**Chạy thử ra năm chỗ hỏng mà bản rà soát chưa ghi:**

1. **Nút Kết nối có bật lại cũng không chạy.** Mã yêu cầu có dạng `mr:` + 12 ký tự, tức là bản thân nó
   chứa dấu hai chấm. Bộ xử lý tách chuỗi bấm nút theo dấu hai chấm rồi đòi đúng 4 mảnh (bấm Kết nối)
   hoặc 3 mảnh (Đồng ý, Từ chối). Với mã thật, chuỗi ra 5 mảnh và 4 mảnh, nên cả ba bộ xử lý lặng lẽ
   thoát. Chạy thử: bấm Kết nối rồi bấm Đồng ý, cả hai cờ đồng ý vẫn là 0, không có tin nào được gửi
   **[đã xác minh – chạy thử]**. Test hiện có của bộ xử lý này dùng mã giả `req` không có dấu hai chấm
   nên vẫn xanh **[đã xác minh – đọc mã]**.
2. **Bộ xử lý Kết nối không kiểm người bấm có phải môi giới chủ không.** Ai gửi được chuỗi
   `mresp:connect:…` thì đặt được cờ "chủ đồng ý" **[đã xác minh – đọc mã]**. Mức rủi ro thật phụ thuộc
   việc ứng dụng Telegram sửa đổi có gửi được chuỗi bấm nút tự chế hay không **[chưa ai kiểm]**.
3. **Hàm "đủ tiêu chí" của R2 có sẵn nhưng không ai gọi, và nó còn thiếu thú cưng.** Màn đề xuất trên
   mini app vẫn tự dựng 5 trường. Chạy thử với khách "2 hoặc 3 phòng, chỉ Hải Châu": luật giữ suất cho
   căn 2PN và 3PN ở Hải Châu; màn đề xuất hiện căn 2PN Hải Châu và **2PN Sơn Trà**, bỏ mất căn 3PN; gửi
   căn 3PN bị từ chối "Không có tin nào đạt tiêu chí cứng của lead" **[đã xác minh – chạy thử]**. Dòng
   tóm tắt đăng nhóm của khách này là "2PN <15tr", mất cả khu Hải Châu lẫn lựa chọn 3 phòng **[đã xác
   minh – chạy thử]**.
4. **Lượt thử không bao giờ bị trừ, và hai nơi hiểu "không giới hạn" khác nhau.** Môi giới gói miễn phí
   gửi đề xuất: số lượt đã dùng 0 trước, 0 sau **[đã xác minh – chạy thử]**. Môi giới gói Pro: tin báo
   lead coi là không giới hạn, nhưng bảng lượt thử chỉ coi gói Max là không giới hạn, nên màn Liên kết
   broker của người Pro ghi "Còn 3 lượt thử" **[đã xác minh – chạy thử]** (hàm đếm trả 3; câu hiển thị
   **[đã xác minh – đọc mã]**). Màn này còn ghi "Đã hết lượt thử… Cần gói Max để trả lời tiếp" khi hết
   lượt, nhưng máy chủ không chặn gì **[đã xác minh – đọc mã]**.
5. **Hàng việc của bot vứt mọi loại việc nó chưa biết.** Loại lạ bị ghi lỗi rồi đánh dấu xong **[đã xác
   minh – đọc mã]**. Vì vậy lượt nào thêm một loại việc mới (ví dụ "nhu cầu đổi", "yêu cầu đóng") thì
   phải thêm luôn chỗ xử lý phía bot trong **cùng lượt**. Nếu không, việc bị mất im lặng.

**Các lỗi cũ của bản rà soát vẫn còn trên de86d61:** khách huỷ thì yêu cầu vẫn mở và người khác vẫn giữ
suất được **[đã xác minh – chạy thử]**; sửa khách 2PN thành 3PN thì tin nhóm vẫn ghi 2PN, người đang
giữ suất không còn căn hợp nhưng suất vẫn bị chiếm **[đã xác minh – chạy thử]**; đóng và hết hạn không
báo ai **[đã xác minh – đọc mã]**.

**Tầm ảnh hưởng (dữ liệu gieo, không phải dữ liệu thật):** 103 trên 1.096 khách gieo có phường mà không
có quận. Nếu những khách này được đăng nhờ tìm, màn đề xuất trên mini app sẽ **không lọc khu nào cả**,
vì nó chỉ đưa quận vào bộ lọc **[đã xác minh – chạy thử]** (ca phường An Khê). Dữ liệu thật hôm 20/10 có
3 môi giới, 0 yêu cầu liên môi giới, nên chưa ai bị ảnh hưởng thật.

**Mười lăm câu hỏi** H1–H15 ở cuối. Anh đã trả lời cả 15 ngày 21/10 (cột "Anh trả lời 21/10"); các mục
(a)–(f) dưới đây đã sửa theo câu trả lời. Khác khuyến nghị ở ba câu: H1 (lần sửa thứ tư thì bot bảo đóng yêu
cầu và mở yêu cầu mới, vẫn lưu bản chụp), H6 (chỉ đổi thú cưng vẫn tính một lần và báo), H12 (đóng thì thôi
chuyển tin ngay, báo hai bên, không Kết nối được nữa). H14 chọn Pro và Max không giới hạn. Còn một câu mới
H16 nảy ra từ H1.

**Gác lượt XB0 ngày 21/10** tìm ra 20 test "phải đỏ" lại xanh. Cả 20 là do test viết yếu hoặc do đặc tả này
xếp nhầm test chặn vào nhóm phải đỏ, không có test nào xanh vì hiện trạng đã đúng. Bài học ghi ở mục **Luật viết
cổng kiểm** trước thứ tự lượt.

**Thứ tự lượt code** ở mục cuối. Một lượt chạy được ngay (chỉ thêm test và hàm tầng dữ liệu, không đụng
tệp đang bận). Mọi lượt còn lại phải chờ, vì đều đụng `feat_match.py`, `webapp/api.py` hoặc
`db/matching.py`.

---

## Việc 1. Tiêu chí ghép lấy từ một nguồn duy nhất

### 1a. Hiện trạng mã

Một yêu cầu liên môi giới đi qua tám chỗ cần biết khách cần gì. Hôm nay mỗi chỗ đọc một thứ khác:

| Chỗ | Đọc gì | Vị trí |
|---|---|---|
| Tin "CẦN TÌM NHÀ" trong nhóm | Một dòng chữ chụp lúc đăng: chỉ in **một** số phòng, **một** quận, ngân sách, loại nhà. Không in phường, không in danh sách phòng, danh sách khu, khu loại trừ | `feat_clients.py:136-156` (`_client_req_summary`), gọi ở `feat_match.py:413` |
| Báo lead chủ động | Hồ sơ khách sống, đủ trường, **không có ngưỡng điểm** | `feat_match.py:620`, `:652-655` |
| Giữ suất (bot và web cùng hàm) | Hồ sơ khách sống, đủ trường, cần một căn **≥ 40 điểm** | `db/match.py:770-784`, `:685` |
| Tin riêng sau khi giữ suất | Hồ sơ khách sống | `feat_match.py:1000-1002` |
| Màn đề xuất (mini app) | **5 trường** dựng tay: ngân sách tối thiểu, tối đa, một số phòng, một quận, loại nhà | `webapp/api.py:823-829`; truy vấn chỉ lấy 5 cột ở `db/match.py:499-513` |
| Lúc gửi đề xuất (máy chủ chấm lại) | Cũng 5 trường đó | `webapp/api.py:1001-1008` |
| Danh sách Liên kết broker (mini app) | 3 cột để hiển thị: số phòng, ngân sách tối đa, quận | `db/match.py:914-916`, `webapp/api.py:936-938` |
| Hồ sơ khách ẩn của bot khách (R3) | Ghi **một** số phòng (số nhỏ nhất), **một** khu, không ghi danh sách | `db/renter.py:80-108` |

Hàm mà R2 thêm để lấy đủ tiêu chí là `client_criteria` (`db/matching.py:70-76`). Tìm khắp repo (trừ thư mục
test và bản sao cũ `TrueNestAssistant\TrueNestAssistant\`): **không có chỗ nào gọi nó**
**[đã xác minh – đọc mã]**. Hàm này lấy 11 trường nhưng **thiếu `pets` và `status`**, trong khi luật xếp
hạng thú cưng (`db/matching.py:140-154`, MATCHFIX A) đọc `pets`, và luật "khách đã đóng thì không ghép"
(`:87-89`) đọc `status`. Lời chú thích của hàm ghi "mọi trường mà luật ghép dùng", điều này sai với mã
hiện tại **[đã xác minh – đọc mã]**.

Hàm xếp căn cho người nhận (`db/matching.py:495-507`) **không kiểm khách đã đóng**, khác với chiều ghép cho
khách của chính mình (`:433-434`). Đây là lý do khách huỷ vẫn giữ suất được **[đã xác minh – chạy thử]**:
huỷ khách, rồi giữ suất, kết quả "held", yêu cầu vẫn "open".

Chạy thử ba khách:

| Khách | Luật giữ suất cho | Màn đề xuất mini app hiện | Dòng tóm tắt nhóm |
|---|---|---|---|
| "2 hoặc 3 phòng, chỉ Hải Châu, dưới 15 triệu" | 2PN Hải Châu, 3PN Hải Châu | 2PN Hải Châu, **2PN Sơn Trà** (thiếu 3PN, thừa Sơn Trà) | "2PN <15tr" |
| "Phường An Khê, dưới 15 triệu", không ghi quận | Căn Cẩm Lệ | **Căn Sơn Trà** và căn Cẩm Lệ | "<15tr" |
| (gửi căn 3PN Hải Châu từ màn đề xuất, khách thứ nhất) | — | Bị từ chối 422 "Không có tin nào đạt tiêu chí cứng của lead" | — |

Cả ba dòng: **[đã xác minh – chạy thử]**.

Trên dữ liệu gieo (1.096 khách, dữ liệu dựng chứ không phải khách thật): 103 khách có phường mà không có
quận, 8 khách có danh sách khu mà không có quận, 2 khách có hơn một lựa chọn số phòng, 5 khách có khu loại
trừ **[đã xác minh – chạy thử]** (đếm bằng truy vấn chỉ đọc).

### 1b. Hành vi mong muốn

Nguồn quyết định: thứ tự anh đặt ngày 20/10 ("R2 → tiêu chí một nguồn → …"); bản rà soát D1, D4, D5;
quyết định parity 18/10 câu 14 ("cổng 40 điểm đưa về hàm chung, bot và web cùng kiểm"); luật bot = mini app.

1. **Một hàm duy nhất trả "yêu cầu này cần gì"**, ở tầng dữ liệu, đặt tên gợi ý `request_criteria(yêu cầu)`.
   Nó trả đủ mọi trường luật ghép dùng: 11 trường của `client_criteria` cộng `pets` và `status`. Mọi chỗ ở
   bảng 1a (trừ hồ sơ ẩn của bot khách, xem ca biên) đọc qua hàm này, không chỗ nào tự dựng.
   - Theo H1 (21/10): đọc **bản chụp** lưu trên yêu cầu. XB1 được đọc sống tạm thời (vẫn là một nguồn);
     bản chụp vào ở XB2 cùng bước đồng bộ.
2. **Một hàm "người nhận này có căn hợp không"** trả danh sách căn đã xếp hạng và câu trả lời có/không theo
   ngưỡng 40 điểm. Giữ suất dùng nó; quét nhanh khi nhu cầu đổi (việc 2) dùng nó (câu 3: "còn căn hợp =
   luật giữ suất"). Báo lead dùng cùng ngưỡng 40 (H2 = A). Màn đề xuất cho chọn mọi căn qua lọc cứng, xếp
   theo điểm; ngưỡng 40 chỉ là cổng để giữ suất (H3 = A).
   - Hàm này **nhận cả người nhận** và xếp **kho của người nhận** (đi đường `responder_candidates`), không xếp
     kho của môi giới chủ. Bản XB0 của `request_matching_listings` gọi `client_matches`, tức hàm xếp kho của
     chính môi giới chủ, và còn truyền tham số `path` mà hàm đó không nhận. Kết quả: mọi lần gọi với khách
     còn mở đều ném lỗi TypeError **[đã xác minh – chạy thử, gác XB0]**.
3. **Khách đã đóng thì yêu cầu không ghép được nữa**, theo luật MATCHFIX ("khách đã thuê hoặc đã huỷ: cả hai
   chiều ghép đều bỏ"). Ở việc 1, hàm có căn hợp trả "không" cho khách đã đóng. Đóng hẳn yêu cầu là việc 3.
4. **Một hàm viết dòng tóm tắt từ tiêu chí**, dùng cho tin nhóm, tin báo lead, tin riêng, màn Liên kết
   broker và tiêu đề màn đề xuất. Dòng tóm tắt in đủ: danh sách số phòng ("2–3PN", "Studio hoặc 1PN"), danh
   sách khu hoặc phường ("Hải Châu, Thanh Khê" / "P. An Khê"), khu loại trừ ("trừ An Hải"), ngân sách, loại
   nhà. Không in tên hay số điện thoại khách (giữ luật hiện tại của tin nhóm).
5. **Màn đề xuất và lúc gửi đề xuất** dùng đúng hàm ở ý 2. Căn hiện trên màn và căn máy chủ nhận khi gửi
   là một tập.

### 1c. Ca biên

1. Khách có danh sách khu, không có quận: lọc theo danh sách, tóm tắt in danh sách. (Hôm nay: web không lọc
   khu **[đã xác minh – chạy thử]**.)
2. Khách chỉ có phường, phường trải trên hai quận cũ (An Khê, Hải Vân, Hòa Khánh, Hòa Xuân, Liên Chiểu theo
   bản rà soát): lọc theo luật khu chung, gồm cả căn chỉ ghi quận cũ. Tóm tắt in phường.
3. Khách có khu loại trừ là phường mới: chỉ loại đúng phường đó, căn chỉ có quận cũ không bị loại (quyết định
   20/10 đêm "Loại trừ phường").
4. Khách "studio hoặc 1PN", hoặc studio mâu thuẫn số phòng: theo luật MATCHFIX hiện có trong
   `db/matching.py`; hàm một nguồn chỉ truyền đủ trường, không tự diễn giải.
5. Khách có thú cưng, căn cấm thú cưng: vẫn hiện, tụt hạng khi chênh dưới 5 điểm, kèm ghi chú để hỏi chủ nhà
   (MATCHFIX câu 3 và câu 7). Hôm nay màn đề xuất mất luật này vì không truyền `pets`
   **[đã xác minh – đọc mã]**. Chạy thử trên f3d444c (gác XB0): khách có thú cưng, trong dữ liệu màn đề xuất
   trả về không căn nào có khoá `pet_note`, và `webapp/api.py` không có chỗ nào đọc khoá đó
   **[đã xác minh – chạy thử]**.
6. Khách không có tiêu chí nào (không khu, không giá, không số phòng): MATCHFIX câu 1 nói "chưa ghép, nhắc bổ
   sung". Với liên môi giới thì nút đăng nhờ tìm phải chặn trước khi đăng. Đó là phần B của MATCHFIX,
   chưa có mã; việc 1 không tự làm, chỉ ghi cổng: khách rỗng thì hàm có căn hợp trả "không".
7. Khách bị xoá hẳn hoặc yêu cầu trỏ tới mã khách không còn: hôm nay luật giữ suất đọc hồ sơ rỗng nên **mọi
   căn đều qua** (`db/match.py:780-782`). Chạy thử trên f3d444c: yêu cầu trỏ tới mã khách không tồn tại vẫn
   giữ suất được, kết quả "held" **[đã xác minh – chạy thử]**. Mới: không có khách thì trả "không có căn
   hợp" và coi yêu cầu như đã đóng (việc 3).
8. Hồ sơ ẩn của bot khách: hôm nay chỉ ghi số phòng nhỏ nhất và khu đầu tiên **[đã xác minh – đọc mã]**.
   Bot khách chưa tạo yêu cầu liên môi giới nào (không chỗ nào gọi `add_match_request`)
   **[đã xác minh – đọc mã]**, nên lượt 1 chưa bị ảnh hưởng. Ghi lại cho R4/R5: hồ sơ ẩn phải ghi đủ danh
   sách qua hàm ghi khách dùng chung.
9. Căn thiếu trường bắt buộc (12 trường REQSPECS): MATCHFIX câu 2 nói không ghép. Việc này thuộc lượt
   REQSPECS/MATCHFIX B trong `db/matching.py`; việc 1 thừa hưởng, không làm lại.
10. Căn quá 60 ngày chưa xác nhận: ẩn trên đường liên môi giới như hiện tại. (Yêu cầu từ bot khách dùng mốc
    7 ngày theo quyết định bot sale; ngoài phạm vi bản 1 này.)

### 1d. Tin nhắn và màn hình

Tin nhóm (chỉ đổi dòng tóm tắt):

```
🔍 CẦN TÌM NHÀ

💰 2–3PN · Hải Châu · trừ P. Hòa Cường · dưới 15tr · căn hộ
⏰ 🟡 Bình thường
👤 Môi giới: @[tên Telegram]

Ai có căn phù hợp thì reply tin này nhé! 🤝
```

Tin báo lead và tin riêng sau khi giữ suất: giữ câu chữ hiện tại, chỉ thay dòng "Cần: …" bằng dòng tóm tắt
mới. Nút giữ nguyên (tối đa 2 nút).

Màn đề xuất (mini app, `/xbroker/<mã>`): thẻ đầu hiện các nhãn tiêu chí lấy từ máy chủ (danh sách phòng, danh
sách khu, khu loại trừ, ngân sách, loại nhà). Thẻ căn có ghi chú thú cưng khi có. Danh sách căn = đúng danh
sách máy chủ sẽ nhận. Bot và web: cùng dòng tóm tắt, cùng danh sách căn, cùng điểm.

### 1e. Cổng kiểm (mỗi test phải đỏ khi gỡ phần sửa)

| Test | Kiểm gì | Đỏ khi |
|---|---|---|
| `test_one_source_lists_reach_web_propose` | Khách "2 hoặc 3 phòng, chỉ Hải Châu": màn đề xuất hiện 2PN và 3PN Hải Châu, không hiện Sơn Trà; gửi 3PN thành công | Màn đề xuất quay lại dựng 5 trường |
| `test_ward_only_client_filters_on_web` | Khách phường An Khê: màn đề xuất không hiện căn Sơn Trà | Như trên |
| `test_bot_hold_lead_and_web_list_are_one_set` | Cùng một yêu cầu: tập căn và điểm của báo lead, giữ suất, màn đề xuất, lúc gửi giống hệt (với khách thường, khách phường, khách danh sách khu, khách có thú cưng) | Bất kỳ chỗ nào đọc nguồn khác |
| `test_pet_rule_survives_on_propose_screen` | Khách có thú cưng: căn cấm đứng sau căn cho nuôi chênh dưới 5 điểm, thẻ có ghi chú | `pets` bị bỏ khỏi hàm tiêu chí |
| `test_closed_client_request_has_no_fit` | Huỷ khách: giữ suất bị từ chối | Bỏ kiểm khách đã đóng ở đường người nhận |
| `test_summary_prints_lists_and_ward` | Dòng tóm tắt của ba khách ở bảng 1a in đủ danh sách phòng, khu, phường | Quay lại hàm tóm tắt cũ |
| `test_missing_client_has_no_fit` | Yêu cầu trỏ tới khách không tồn tại: không giữ suất được | Quay lại đọc hồ sơ rỗng |
| `test_criteria_function_names_every_field_the_policy_reads` | Hàm tiêu chí trả `pets` và `status`, so với danh sách trường mà các hàm lọc, chấm, xếp đọc (lấy từ chính các hàm đó, không ghi cứng) | Ai đó bỏ một trường |

Phá thử trong tiến trình (không sửa tệp): thay hàm tiêu chí bằng bản 5 trường, ba test đầu phải đỏ.

Đường thật cho từng test ở 1e (gác XB0 tìm thấy cả 8 test bản XB0 không đi đường này):

| Test | Phải gọi | Hôm nay ra (chạy thử trên f3d444c) |
|---|---|---|
| hai test màn đề xuất đầu | `webapp.api.get_propose` và `submit_propose` của **người nhận**, có dựng căn của người nhận | Khách phường An Khê: màn hiện cả căn Cẩm Lệ lẫn căn Sơn Trà |
| `test_pet_rule_survives_on_propose_screen` | `get_propose`, kiểm thứ tự và khoá `pet_note` | Không có khoá `pet_note` |
| `test_closed_client_request_has_no_fit` | `db.match.hold_slot` và `webapp.api.hold_xbroker_slot` sau `cancel_client` | "held" |
| `test_missing_client_has_no_fit` | `hold_slot` với yêu cầu trỏ tới mã khách không có, người nhận có căn | "held" |
| `test_summary_prints_lists_and_ward` | Dòng tóm tắt mà bot thật đăng nhóm (`feat_match.match_broadcast_send`, hiện dùng `feat_clients._client_req_summary`) | "2PN <15tr" cho khách "2 hoặc 3 phòng, Hải Châu, Thanh Khê" |
| `test_criteria_function_names_every_field_the_policy_reads` | Bọc hồ sơ khách bằng một từ điển ghi lại các khoá bị đọc khi chạy lọc, chấm, xếp; so tập khoá đó với khoá mà hàm tiêu chí trả | Thiếu `pets`, `status` trong `client_criteria` |

Test gọi thẳng bốn hàm mới XB0 trong `db/match.py` là **test đơn vị của hàm mới**, không phải cổng đỏ. Giữ chúng
như test thường, không đánh dấu xfail.

### 1f. Tệp phải sửa

`db/match.py` (hàm tiêu chí theo yêu cầu, hàm có căn hợp, hàm tóm tắt; `inventory_refusal`,
`get_propose_request`), `db/matching.py` (`client_criteria` thêm `pets`, `status`; đường người nhận kiểm khách
đã đóng), `webapp/api.py` (`get_propose`, `submit_propose`, `get_xbroker_requests` đọc qua tầng dữ liệu),
`feat_match.py` (tin nhóm, báo lead, tin riêng dùng tóm tắt mới), `webapp/static/v2/pages-more.js` (nhãn tiêu
chí, ghi chú thú cưng), test mới `tests/test_xbroker_one_source.py`.

---

## Việc 2. Nhu cầu đổi khi đang ghép nhóm

### 2a. Hiện trạng mã

- Mọi đường sửa khách của bot và mini app đều đi qua **một hàm ghi** `update_client` (`db/clients.py:317-469`):
  sửa nhu cầu trên bot (`feat_clients.py:1379-1383`), đổi mức gấp (`:1337`), sửa trường lẻ (`:1387-1392`),
  bổ sung yêu cầu (`:919`), mini app sửa khách (`webapp/api_clients_deals.py:353`), đổi trạng thái
  (`db/client_rules.py:90`, `:103`, `:115`; `write_core.py:299`, `:437`; `db/send_rules.py:38`;
  `feat_sendclient.py:645`, `:702`; `feat_deals.py:332`) **[đã xác minh – đọc mã]**. Ngoại lệ duy nhất là
  hồ sơ ẩn của bot khách: tạo và đóng bằng câu lệnh ghi thẳng (`db/renter.py:101-107`, `:159`, `:178`).
  Đây là tin tốt: chỉ cần một chỗ móc để bắt mọi lần đổi nhu cầu.
- Hàm ghi đó không chạm tới yêu cầu liên môi giới. Chạy thử: khách 2PN có người giữ suất, sửa thành 3PN. Dòng
  tóm tắt lưu vẫn "2PN Sơn Trà <15tr", dòng tính sống là "3PN Sơn Trà <15tr"; người giữ suất không còn căn
  hợp nhưng suất vẫn còn **[đã xác minh – chạy thử]**.
- Bảng yêu cầu chỉ có các cột: chủ, mã khách, dòng tóm tắt, mức gấp, trạng thái, lý do đóng, mã tin nhóm, mốc
  xem phản hồi, mốc tạo, mốc sửa (`db/core.py:159-171`). Không có bản chụp tiêu chí, không có số lần sửa,
  không có cờ "đang chờ đồng bộ" **[đã xác minh – đọc mã]**.
- Hạn giữ suất 60 phút tính từ **mốc tạo dòng phản hồi** (`db/match.py:749-753`, `:951-977`). Muốn "đặt lại đủ
  60 phút" phải có một cột hạn riêng hoặc ghi lại mốc tạo **[đã xác minh – đọc mã]**.
- Bot có sẵn vòng 30 giây chạy hàng việc (`bot.py:99-107`), trong đó đầu vòng là nhả suất hết giờ
  (`feat_match.py:703-738`). Bước đồng bộ nhu cầu đặt được vào đây mà không cần sửa `bot.py`
  **[đã xác minh – đọc mã]**.
- Đường "suất mở lại" có sẵn: báo người đầu hàng chờ, đăng tin vào nhóm, chạy lại báo lead
  (`feat_match.py:745-778`).

### 2b. Hành vi mong muốn

Nguồn: quyết định gốc 20/10 ("cập nhật cho môi giới giữ suất; quét nhanh không còn căn hợp thì báo và nhả
suất"), câu 1 đến câu 8, và phần "Làm rõ 20/10" (một hàm đồng bộ, một hàm nhả, một hàm đóng dùng chung cho
khách của môi giới và khách từ bot khách).

1. **Phát hiện** ở hàm ghi khách dùng chung: so tiêu chí trước và sau khi ghi. Nếu khác và khách có yêu cầu
   đang mở, ghi lên yêu cầu một cờ "nhu cầu đổi lúc …". Không gửi tin ngay. Đổi tên, số điện thoại, ghi chú,
   ngày dọn vào, thời hạn thuê: không kích hoạt. **Đổi thú cưng có kích hoạt**: tính là một lần cập nhật và
   báo người giữ suất như mọi thay đổi khác, dù không loại căn nào (H6, anh quyết 21/10, khác khuyến nghị).
2. **Gom sửa:** bước đồng bộ chỉ chạy khi lần sửa cuối đã qua 5 phút (H5).
3. **Đồng bộ** trong vòng 30 giây của bot, theo thứ tự:
   - Chụp tiêu chí mới, tăng số lần sửa (H1 = bản chụp, anh đã quyết 21/10).
   - **Sửa tin nhóm** với dòng tóm tắt mới cộng dòng "Đã cập nhật nhu cầu lúc HH:MM (giờ VN)".
   - **Người giữ suất chưa đề xuất:** quét kho của họ bằng hàm có căn hợp của việc 1 (câu 3).
     - Còn căn hợp: giữ suất, **đặt lại đủ 60 phút** (câu 4), báo họ.
     - Hết căn hợp: báo họ. Họ chọn thêm căn của mình vào kho rồi đề xuất, hoặc nhả suất (câu 6). Theo
       H4 = B, họ được 60 phút mới; hết giờ bot tự nhả với câu "không tính là lỗi" (tin N10).
   - **Người đã đề xuất:** chấm lại từng căn đã gửi theo tiêu chí mới. Căn hết hợp thì **ẩn với môi giới chủ,
     gạch với người đề xuất** (câu 5). Mọi căn đều hết hợp thì theo H7 = A: họ về trạng thái giữ suất với 60
     phút mới để chọn lại nếu kho còn căn ≥ 40; không còn thì xử lý như người giữ suất hết căn (N3, N10).
   - **Cặp đã kết nối:** giữ kết nối, báo cả hai bên nhu cầu mới (câu 1). Không đụng tới suất.
   - **Nhu cầu rộng ra:** người giữ suất còn căn hợp thì **không** báo lead thêm ai. Chỉ khi có suất được nhả
     mới chạy đường "suất mở lại" (báo hàng chờ, tin nhóm, báo lead cho người có căn hợp) (câu 6). Không cho
     giữ suất khi kho chưa có căn hợp (câu 6, giữ nguyên luật 40 điểm).
   - **Trạng thái:** số người đề xuất còn căn hợp tụt dưới 3 thì yêu cầu từ "đủ" về "mở".
   - **Báo môi giới chủ** một tin tổng kết.
4. **Giới hạn:** tối đa 3 lần cập nhật có hiệu lực cho mỗi yêu cầu, không tính vào hạn mức đăng (câu 2). Lần
   thứ tư (H1, 21/10):
   - hồ sơ khách vẫn lưu thay đổi;
   - yêu cầu giữ bản chụp lần ba;
   - bot bảo môi giới chủ đóng yêu cầu này và mở yêu cầu mới theo nhu cầu mới (tin N8, có nút).

   Yêu cầu mới mở theo cách này có tính vào hạn mức đăng không: chưa có quyết định (**H16**).
5. **Hạn 7 ngày** vẫn tính từ lúc đăng, sửa không gia hạn (câu 7).
6. **Chỉ đổi mức gấp:** chỉ sửa nhãn trong tin nhóm, không tính vào 3 lần, không báo người giữ suất (câu 8).
   Đổi sang mức "thấp" cũng chỉ sửa nhãn, không đóng (bản rà soát Q8, anh đã chọn khuyến nghị).
7. **Khách từ bot khách** dùng chung đúng các hàm trên. Khác biệt đã quyết: khách đã chọn môi giới thì chỉ báo
   môi giới được chọn; không có mức gấp; không trừ lượt thử. Bot khách chưa có mã ghi yêu cầu liên môi giới
   **[đã xác minh – đọc mã]**, nên bản 1 chỉ cần không làm hỏng đường này: khi R5 làm, hồ sơ ẩn phải được ghi
   qua hàm ghi khách dùng chung.

### 2c. Ca biên

1. Sửa 5 lần trong 2 phút: một lần đồng bộ, một lần sửa tin nhóm, tính là một lần cập nhật (theo H5).
2. Sửa xong rồi sửa ngược về như cũ trước khi đồng bộ chạy: tiêu chí sau gom bằng bản chụp cũ, nên không có
   gì để đồng bộ, không tính lần.
3. Sửa đúng lúc người giữ suất đang bấm gửi đề xuất: máy chủ chấm theo tiêu chí của yêu cầu tại lúc gửi. Có
   bản chụp (H1) thì người đó vẫn gửi được theo tiêu chí cũ cho tới khi đồng bộ chạy, rồi bị chấm lại như
   người đã đề xuất. Căn bị loại lúc gửi phải được nói rõ ("2 căn không còn hợp nên không gửi"), không loại
   im lặng như hôm nay (bản rà soát ca 7).
4. Người giữ suất còn 5 phút thì khách đổi nhu cầu, vẫn còn căn hợp: được 60 phút mới (câu 4).
5. Người giữ suất hết căn hợp, rồi thêm một căn mới đạt 40 điểm trong thời gian được cho (H4): đề xuất bình
   thường.
6. Người giữ suất hết căn hợp và tự bấm nhả: đi đường "suất mở lại" như nhả trên web hôm nay.
7. Người đã đề xuất, một phần căn hết hợp: căn hợp còn lại vẫn hiện với môi giới chủ, kèm dòng "Y căn đã ẩn vì
   không còn hợp".
8. Người đã đề xuất, mọi căn hết hợp: theo H7 = A (về giữ suất, 60 phút mới, hoặc như N3/N10 khi kho không còn
   căn ≥ 40).
9. Đã đủ 3 người đề xuất (trạng thái "đủ"), nhu cầu đổi, một người hết căn hợp: trạng thái về "mở", suất trống
   đi đường "suất mở lại".
10. Nhu cầu hẹp lại tới mức không ai còn căn hợp: mọi người giữ suất được báo (theo H4/H7); không ai được báo
    lead mới; môi giới chủ thấy "0 đề xuất còn hợp".
11. Nhu cầu rộng ra, có người đang trong hàng chờ: không báo ai cho tới khi có suất nhả (câu 6).
12. Có cặp đã kết nối: theo H8 = A, chỉ báo hai bên; căn đã đề xuất của người đó không bị gạch, không bị ẩn.
13. Lần cập nhật thứ tư: tin nhóm không đổi, người giữ suất không được báo, bản chụp của yêu cầu giữ ở lần 3.
    Người giữ suất tiếp tục đề xuất theo tiêu chí lần 3. Môi giới chủ nhận N8: lời bảo đóng yêu cầu này và mở
    yêu cầu mới, kèm nút (H1). Chủ không bấm thì yêu cầu cũ chạy tiếp theo bản chụp lần 3 tới khi hết hạn.
14. Chỉ đổi mức gấp xen giữa các lần sửa nhu cầu: không cộng vào 3 lần.
15. Sửa nhu cầu khi yêu cầu đã đóng hoặc hết hạn: không làm gì với yêu cầu.
16. Khách có hai yêu cầu mở (bản rà soát ca 22, cuộc đua chưa dựng): đồng bộ cả hai **[chưa ai kiểm]** về khả
    năng xảy ra.
17. Bot không sửa được tin nhóm (tin đã xoá, hoặc Telegram từ chối sửa tin cũ): vẫn chạy các bước sau, ghi
    nhật ký, gửi tin mới trả lời tin gốc nếu được. Telegram có cho bot sửa tin của chính nó trong nhóm sau
    nhiều ngày không: **[chưa ai kiểm]**.
18. Người giữ suất đã chặn bot (không nhắn riêng được): suất vẫn được xử lý theo luật; không gửi được thì ghi
    nhật ký, không lặp.
19. Bot khởi động lại giữa lúc gom sửa: cờ "nhu cầu đổi lúc …" nằm trong cơ sở dữ liệu, vòng sau vẫn thấy.
20. Đồng bộ chạy hai lần chồng nhau (hai vòng 30 giây): phải khoá bằng giao dịch ghi như hàm giữ suất đang làm,
    mỗi lần sửa chỉ xử lý một lần.
21. Chỉ đổi thú cưng (H6): tính một lần cập nhật, sửa tin nhóm, báo người giữ suất và người đã đề xuất (N2/N4),
    dù không ai mất căn. Thứ hạng và ghi chú thú cưng trên màn đề xuất đổi theo.
22. Chủ bấm nút "đóng và mở yêu cầu mới" ở N8: yêu cầu cũ đóng qua hàm đóng chung (việc 3, báo mọi bên với lý
    do "chủ mở yêu cầu mới"); yêu cầu mới đăng nhóm như một yêu cầu bình thường, số lần cập nhật bắt đầu từ 0.

### 2d. Tin nhắn và màn hình

Tất cả dưới 6 nút. Giờ là giờ Việt Nam. [tóm tắt] là dòng tóm tắt của việc 1.

| # | Ai nhận | Khi nào | Tin | Nút |
|---|---|---|---|---|
| N1 | Nhóm (sửa tin gốc) | Đồng bộ chạy | Tin CẦN TÌM NHÀ với [tóm tắt mới], thêm dòng "✏️ Đã cập nhật nhu cầu lúc 14:35" | Không |
| N2 | Người giữ suất, còn căn hợp | Đồng bộ | "✏️ Khách vừa đổi nhu cầu: [tóm tắt mới]. Kho của anh còn N căn hợp. Em đặt lại đủ 60 phút cho anh (đến 15:35)." | [📱 Chọn tin đề xuất] mở màn đề xuất |
| N3 | Người giữ suất, hết căn hợp | Đồng bộ | (H4 = B) "✏️ Khách vừa đổi nhu cầu: [tóm tắt mới]. Kho của anh hiện không còn căn hợp. Anh có 60 phút (đến 15:35) để thêm căn hợp rồi đề xuất, hoặc nhả suất cho người khác. Hết giờ em tự nhả, không tính là lỗi của anh." | [➕ Thêm căn] mở form thêm căn · [📱 Mở màn đề xuất] (nút Nhả nằm trong màn) |
| N4 | Người đã đề xuất, một phần căn hết hợp | Đồng bộ | "✏️ Khách đổi nhu cầu: [tóm tắt mới]. Trong 3 căn anh đã đề xuất, 1 căn không còn hợp (em đã gạch, môi giới chủ không thấy căn này nữa). Còn 2 căn hợp." | [📱 Xem đề xuất] |
| N5 | Người đã đề xuất, mọi căn hết hợp | Đồng bộ | (H7 = A) "✏️ Khách đổi nhu cầu: [tóm tắt mới]. Các căn anh đã đề xuất không còn hợp nên em đã gạch. Kho của anh còn N căn hợp, anh có 60 phút (đến 15:35) để chọn lại." Kho không còn căn ≥ 40 thì dùng câu N3 | [📱 Chọn lại tin đề xuất] |
| N6 | Hai bên đã kết nối | Đồng bộ | "✏️ Khách của yêu cầu [tóm tắt cũ] vừa đổi nhu cầu thành [tóm tắt mới]. Hai anh đã kết nối nên em giữ nguyên, anh trao đổi lại với nhau nhé." | Không |
| N7 | Môi giới chủ | Sau đồng bộ | "Em đã cập nhật nhu cầu của <tên khách> lên nhóm (lần 1/3). Đề xuất cũ: 4 căn còn hợp, 2 căn đã ẩn. 1 môi giới đang giữ suất đã được báo, 1 suất đã nhả cho người khác." | [👀 Xem phản hồi] (nút có sẵn) |
| N8 | Môi giới chủ | Lần sửa thứ tư (H1) | "Nhu cầu của <tên khách> đã cập nhật đủ 3 lần cho yêu cầu này. Hồ sơ khách đã lưu thay đổi, nhưng nhóm vẫn thấy nhu cầu lần 3. Anh đóng yêu cầu này và mở yêu cầu mới theo nhu cầu mới nhé." | [🔁 Đóng và mở yêu cầu mới] · [Để sau]. `bot.py` hiện chỉ định tuyến đúng chuỗi `mreq:close:` (`bot.py:1280`) **[đã xác minh – đọc mã]**. Vì vậy có hai cách: (1) một nút mới, phải thêm định tuyến vào `bot.py` và chờ lượt đang sửa tệp đó; (2) dùng lại nút `mreq:close:<mã>` có sẵn, rồi sau xác nhận đóng mới hiện nút đăng yêu cầu mới, khi đó không phải sửa `bot.py` |
| N9 | Nhóm (sửa nhãn) | Chỉ đổi mức gấp | Sửa dòng "⏰ …" trong tin gốc | Không |
| N10 | Người giữ suất hết giờ sau N3 | Hết thời gian của H4 | "Hết giờ mà kho của anh chưa có căn hợp nhu cầu mới, em đã nhả suất cho người khác. Không tính là lỗi của anh." (thay câu "Hết 60 phút mà anh chưa gửi đề xuất" cho trường hợp này) | Không |

Tên khách trong tin cho môi giới chủ phải qua bộ thoát HTML (lỗi tên chưa thoát ở tin trưa/tối đã ghi trong
MORNING2).

Nút mới đều mở mini app hoặc dùng lại lệnh có sẵn (N8 theo cách 2), nên **không cần sửa `bot.py`** để thêm lệnh bấm nút. Nếu
anh muốn nút "Nhả suất" bấm ngay trong bot (không qua mini app), phải thêm một lệnh mới vào `bot.py`.

Màn đề xuất (mini app):
- Dải báo trên đầu: "Khách đã đổi nhu cầu lúc 14:35" khi có lần cập nhật sau lúc người này giữ suất.
- Nhãn tiêu chí theo bản mới.
- Căn đã gửi mà hết hợp: vẫn hiện trong một nhóm riêng "Không còn hợp nhu cầu mới", chữ gạch, không chọn được.
  Hôm nay căn đó biến mất khỏi danh sách trong khi dòng "Đã gửi N căn" vẫn đếm nó
  (`webapp/static/v2/pages-more.js:503-506`, `:525`) **[đã xác minh – đọc mã]**.
- Đồng hồ giữ suất hiện theo hạn mới.
- Bốn trạng thái của màn (đang tải, rỗng, lỗi mạng, hết phiên) giữ như hiện có.

Phía môi giới chủ trên mini app: hiện **không có** màn xem yêu cầu của mình (bản rà soát P5). Theo H9 = A, bản 1
chỉ có trên bot; đây là lệch bot/web có chủ đích, phải ghi lý do vào commit.

### 2e. Cổng kiểm

| Test | Kiểm gì | Đỏ khi |
|---|---|---|
| `test_every_client_write_path_marks_the_request` | Tham số hoá qua bot sửa nhu cầu, bot bổ sung yêu cầu, bot sửa trường lẻ, mini app sửa khách: mỗi đường đặt đúng một cờ "nhu cầu đổi" | Gỡ móc trong hàm ghi khách |
| `test_name_phone_notes_do_not_mark` | **Test chặn, xanh hôm nay.** Trong cùng một test: sửa số phòng thì có cờ (đối chứng dương, đỏ hôm nay), sửa tên, số điện thoại, ghi chú thì không cờ | Móc so sai trường |
| `test_pets_only_change_counts_and_notifies` | Chỉ đổi thú cưng (H6): số lần cập nhật = 1, tin nhóm được sửa, người giữ suất nhận N2 | Bỏ `pets` khỏi phép so tiêu chí |
| `test_five_edits_one_sync` | Sửa 5 lần trong 2 phút: sau khoảng gom, đúng 1 lần sửa tin nhóm, số lần cập nhật = 1 | Bỏ gom |
| `test_holder_with_fit_gets_fresh_60_minutes` | Người giữ suất còn 5 phút, khách đổi, còn căn: hạn mới = lúc báo + 60 phút | Không đặt lại hạn |
| `test_holder_without_fit_is_told_not_blamed` | Dựng như ca 2 bản rà soát: người giữ nhận N3; hết giờ nhận N10, không nhận câu "chưa gửi đề xuất"; một việc "suất mở lại" được xếp | Bỏ bước quét nhanh |
| `test_unfit_proposals_hidden_for_owner_struck_for_proposer` | Dựng như ca 3: bản tóm tắt phản hồi của môi giới chủ không còn dòng căn 2PN; màn đề xuất của người đề xuất có căn đó trong nhóm "Không còn hợp" | Không chấm lại điểm đã lưu |
| `test_widening_does_not_notify_new_brokers_while_holder_fits` | **Test chặn, xanh hôm nay**, vì hôm nay đổi nhu cầu không kích hoạt gì. Nới nhu cầu rồi chạy vòng 30 giây thật: môi giới mới có căn hợp **không** nhận tin nào, trong khi người giữ suất nhận N2 (đối chứng dương, đỏ hôm nay) | Chạy lại báo lead khi nhu cầu rộng ra |
| `test_fourth_change_is_refused_and_request_keeps_third` | Bốn lần sửa qua hàm ghi khách thật, mỗi lần qua khoảng gom: bản chụp = lần 3, tin nhóm không đổi ở lần 4, môi giới chủ nhận N8 có nút đóng và mở mới (H1), hạn mức đăng không đổi. Không được kiểm bằng cách gọi thẳng `update_match_request`: đó là hàm ghi thô, không được tự từ chối | Bỏ giới hạn 3 lần |
| `test_urgency_only_changes_label` | Đổi mức gấp qua đường bot: tin nhóm đổi nhãn (đỏ hôm nay, vì `feat_clients.py` không chạm tới yêu cầu nào **[đã xác minh – đọc mã]**), số lần cập nhật = 0, không tin riêng nào | Mức gấp bị tính là sửa nhu cầu, hoặc nhãn không đổi |
| `test_expiry_not_extended_by_edits` | **Test chặn, xanh hôm nay.** Sửa nhu cầu ở ngày 6 và để đồng bộ chạy: yêu cầu vẫn đóng ở ngày 7 tính từ lúc đăng | Sửa làm dời mốc |
| `test_connected_pair_keeps_connection_and_both_are_told` | Cặp đã kết nối: cả hai nhận N6, cờ kết nối giữ | Đồng bộ đụng vào cặp đã kết nối |
| `test_sync_kind_is_handled_by_the_bot_dispatcher` | Việc đồng bộ được xếp thì vòng bot xử lý, không rơi vào nhánh "loại lạ, vứt" | Lượt sau quên thêm chỗ xử lý |
| `test_bot_equals_web_after_change` | Sau đồng bộ: tập căn và điểm ở giữ suất, màn đề xuất, lúc gửi, báo lead giống hệt | Một phía đọc tiêu chí cũ |

Phá thử: thay bước quét nhanh bằng hàm không làm gì, hai test người giữ suất phải đỏ; thay hàm so tiêu chí
bằng hàm luôn trả "không đổi", test đầu phải đỏ.

Đường thật cho mọi test ở 2e: sửa khách qua hàm bot (`feat_clients`) hoặc API mini app, chạy vòng 30 giây thật
(`feat_match.process_outbox_notifications` cùng bước đồng bộ), đọc tin bot đã gửi. Test có căn hợp phải tự dựng
căn cho người nhận. Bản XB0 của `test_holder_with_fit_gets_fresh_60_minutes` không dựng căn nào, nên đỏ vì
`no_inventory`, không phải vì hạn 60 phút **[đã xác minh – chạy thử]**.

### 2f. Tệp phải sửa

`db/clients.py` (móc so tiêu chí trong `update_client`), `db/core.py` (cột mới trên bảng yêu cầu: bản chụp
tiêu chí, số lần cập nhật, cờ chờ đồng bộ, mốc cập nhật cuối; trên bảng phản hồi: hạn giữ suất riêng, danh
sách căn hết hợp), `db/match.py` (hàm đồng bộ ở tầng dữ liệu, không gửi tin, trả danh sách việc phải gửi),
`feat_match.py` (gọi đồng bộ trong vòng 30 giây, gửi N1–N10, sửa tin nhóm, bản tóm tắt phản hồi ẩn căn hết
hợp), `webapp/api.py` (màn đề xuất trả căn hết hợp, mốc đổi nhu cầu, hạn mới), `webapp/static/v2/pages-more.js`
(dải báo, nhóm căn gạch), test mới `tests/test_xbroker_requirement_change.py`.

---

## Việc 3. Đóng yêu cầu và báo các bên

### 3a. Hiện trạng mã

Có ba cách một yêu cầu đóng, cộng một cách đáng lẽ phải đóng mà không đóng:

| Cách | Làm gì hôm nay | Báo ai | Vị trí |
|---|---|---|---|
| Môi giới chủ bấm "Đóng yêu cầu" trong bot | Trạng thái "đóng", lý do "chủ đóng"; sửa tin nhóm thành "✅ ĐÃ ĐÓNG — …" | Chỉ nhóm. Người giữ suất, người đã đề xuất, hàng chờ: **không ai** | `feat_match.py:524-553` |
| Hết 7 ngày từ lúc đăng | Đóng **lười**: chỉ đóng khi có ai đọc danh sách | Không ai; tin nhóm không sửa | `db/match.py:255-269`, gọi lười ở `:166`, `:178`, `:197`, `:239`, `:912` |
| Đủ 3 người đề xuất | Trạng thái "đủ" (vẫn tính là mở, chưa đóng) | Môi giới chủ nhận bản tóm tắt | `feat_match.py:578-583` |
| Khách huỷ / đã thuê | **Không đóng.** Yêu cầu vẫn mở, người khác vẫn giữ suất | — | Chạy thử: huỷ khách → yêu cầu "open", giữ suất "held" |

Nhãn: dòng 1 và 3 **[đã xác minh – đọc mã]**; dòng 1 phần nhóm **[đã xác minh – chạy thử]** (đóng xong chỉ
có đúng một lệnh sửa tin nhóm); dòng 2 **[đã xác minh – chạy thử]** (lùi mốc tạo 8 ngày, hàm đóng 1 dòng, không
tin nào); dòng 4 **[đã xác minh – chạy thử]**.

Thêm: khi sửa tin nhóm lúc đóng, mã viết lại tin với nhãn môi giới là chữ "môi giới" thay vì tên Telegram gốc
(`feat_match.py:538-539`) **[đã xác minh – đọc mã]**. Mini app không có nút đóng (bản rà soát P5). Bot khách
có hàm đóng riêng cho yêu cầu của khách thuê (`db/renter.py:148-181`) nhưng chưa nối tới yêu cầu liên môi giới.

### 3b. Hành vi mong muốn

Nguồn: thứ tự anh đặt (bước 4 "đóng và báo"); bản rà soát D7 (một hàm đóng cho mọi đường); "Làm rõ 20/10"
(một hàm đóng dùng chung với bot khách; khách tự đóng); bot sale tin 43–45.

1. **Một hàm đóng** ở tầng dữ liệu nhận lý do: chủ đóng, hết hạn, khách đã thuê, khách huỷ, khách mất (hồ sơ
   không còn), và sau này khách bot sale tự đóng. Hàm đặt trạng thái, lý do, mốc đóng, rồi trả danh sách việc
   phải gửi. Bot chỉ gửi.
2. **Mọi đường đóng** đi qua hàm đó: nút đóng của bot; hết hạn; khách chuyển trạng thái đóng (qua móc trong hàm
   ghi khách của việc 2). Theo H10 = B, các trạng thái tự đóng yêu cầu là Đã thuê, Đã huỷ, Đã cọc và Đã ký hợp đồng.
   Lệch có chủ đích phải ghi rõ: luật ghép MATCHFIX chỉ bỏ Đã thuê và Đã huỷ. Một khách Đã cọc vì vậy vẫn ghép
   được với căn của chính môi giới đó, trong khi yêu cầu liên môi giới của khách đã đóng.
3. **Hết hạn chạy chủ động** trong vòng 30 giây của bot, không đợi có người đọc, để báo được đúng lúc.
4. **Báo:** người đang giữ suất, người đã đề xuất, môi giới chủ (khi không phải chính họ bấm), tin nhóm. Người
   trong hàng chờ chưa được báo "suất mở lại" cũng nhận một tin (H11 = A).
5. **Mỗi yêu cầu chỉ báo đóng một lần** (một cột mốc "đã báo đóng").
6. **Sau khi đóng:** giữ suất, đề xuất bị từ chối với câu đóng có lý do; danh sách Liên kết broker không còn yêu
   cầu này.
   - **H12 (anh quyết 21/10, khác khuyến nghị):** đóng thì bot **thôi chuyển tin ngay**, báo hai bên của mỗi cuộc
     nhắn chuyển (tin Đ6), và **không Kết nối được nữa**. Tin nhắn gửi qua bot sau lúc đóng bị từ chối bằng câu
     đóng. Hôm nay đường chuyển tin không kiểm yêu cầu đã đóng **[đã xác minh – đọc mã]**.
   - Cặp đã kết nối trước lúc đóng thì vẫn có số của nhau. H12 chỉ dừng việc chuyển tin qua bot. Đây là suy ra từ
     câu trả lời, chưa hỏi lại anh.
   - "Hai bên" được hiểu là môi giới chủ và người phản hồi trong mỗi cuộc nhắn chuyển. Một yêu cầu có tối đa 3 người
     phản hồi, nên chủ nhận tối đa 3 tin Đ6. Nên gộp thành một tin cho chủ (đề xuất, chưa hỏi anh).
7. **Mở lại khách** không mở lại yêu cầu; muốn tìm tiếp thì đăng mới (theo hạn mức đăng).

### 3c. Ca biên

1. Chủ đóng khi chưa ai giữ suất: chỉ sửa tin nhóm và xác nhận cho chủ.
2. Chủ đóng khi có người đang giữ suất 10 phút: người đó được báo, suất bị xoá, vòng hết giờ sau đó không gửi
   thêm câu "hết 60 phút".
3. Chủ đóng khi đã có 3 người đề xuất: cả ba được báo.
4. Hết hạn đúng lúc một người đang bấm gửi đề xuất: máy chủ từ chối "đã hết hạn" (đã có), người đó nhận tin
   đóng một lần.
5. Hai đường đóng cùng lúc (chủ bấm đóng đúng vòng hết hạn): hàm đóng chỉ đổi dòng đang mở, đường thứ hai
   thấy đã đóng thì không báo lại.
6. Chủ bấm đóng hai lần (bấm nhanh hai lần): lần hai trả "đã đóng rồi", không gửi lại.
7. Khách huỷ rồi mở lại trong 1 phút: yêu cầu đã đóng thì giữ đóng (ý 7).
8. Tin nhóm đã bị xoá hoặc không sửa được: vẫn báo riêng từng người; ghi nhật ký. **[chưa ai kiểm]** về cách
   Telegram từ chối.
9. Người giữ suất đã chặn bot: ghi nhật ký, không thử lại mãi.
10. Đóng khi có việc "suất mở lại" còn trong hàng việc: việc đó đã có nhánh bỏ qua khi yêu cầu không mở
    (`feat_match.py:748-752`) **[đã xác minh – đọc mã]**.
11. Đóng khi có việc "nhu cầu đổi" đang chờ gom: bỏ việc đồng bộ.
12. Yêu cầu đang ở trạng thái "đủ" (3 đề xuất) rồi hết hạn: đóng như thường.
13. Khách bot sale tự đóng (R5): dùng hàm đóng này với lý do riêng; câu chữ theo bot sale tin 44.
14. Bot khởi động lại giữa lúc đóng và báo: mốc "đã báo đóng" ghi trong cùng giao dịch với danh sách việc, việc
    chưa gửi nằm trong hàng việc.
15. Một môi giới trả lời một tin chuyển tiếp sau lúc đóng (H12): bot không chuyển, trả lời người gửi bằng câu Đ6.
16. Chủ bấm nút Kết nối hoặc người nhận bấm Đồng ý sau lúc đóng (H12): không đặt cờ, trả lời "Yêu cầu đã đóng".
    Nếu cả hai đã đồng ý trước lúc đóng thì thẻ liên hệ đã gửi rồi, không thu hồi.
17. Đóng vì chủ mở yêu cầu mới ở lần sửa thứ tư (H1, việc 2 ca 22): lý do riêng, câu Đ1 ghi "môi giới chủ đã mở
    yêu cầu mới theo nhu cầu mới".
18. Đóng khi người giữ suất còn suất mà yêu cầu đóng: hôm nay vòng nhả suất bỏ qua yêu cầu đã đóng
    (`db/match.py:1030`, `request_open`), nên người đó không bao giờ được báo **[đã xác minh – đọc mã]**. Tin Đ1
    là đường báo duy nhất.

### 3d. Tin nhắn và màn hình

| # | Ai nhận | Tin | Nút |
|---|---|---|---|
| Đ1 | Người giữ suất / đã đề xuất | "Yêu cầu [tóm tắt] đã đóng vì [môi giới chủ đã đóng / khách đã thuê / khách dừng tìm / hết hạn 7 ngày]. Suất của anh đã nhả. Cảm ơn anh đã hỗ trợ." | Không (hoặc một nút [🏠 Quản lý căn] nếu anh muốn) |
| Đ2 | Nhóm (sửa tin gốc) | "✅ ĐÃ ĐÓNG ([lý do ngắn]) — " + tin gốc, giữ đúng tên Telegram của môi giới chủ | Không |
| Đ3 | Môi giới chủ, khi chính họ đóng | "Em đã đóng yêu cầu rồi nhé ✓. Em đã báo N môi giới đang giữ suất hoặc đã đề xuất." | [⬅️ Quay lại] (có sẵn) |
| Đ4 | Môi giới chủ, khi tự đóng | "Yêu cầu cho <tên khách> đã tự đóng vì [khách đã thuê / khách đã huỷ / hết hạn 7 ngày]. Cần tìm tiếp thì anh đăng yêu cầu mới nhé." | [👥 Mở khách] (lệnh mở thẻ khách có sẵn) |
| Đ5 | Người trong hàng chờ | (H11 = A) "Yêu cầu [tóm tắt] đã đóng, anh không cần chờ nữa." | Không |
| Đ6 | Hai bên của mỗi cuộc nhắn chuyển (H12) | Lúc đóng: "Yêu cầu [tóm tắt] đã đóng nên em thôi chuyển tin giữa hai anh từ bây giờ." Thêm "Hai anh đã kết nối, cứ liên hệ trực tiếp nhé." nếu đã kết nối. Tin gửi qua bot sau lúc đóng: "Yêu cầu này đã đóng, em không chuyển tin được nữa." | Không |

Mini app:
- Màn đề xuất của yêu cầu đã đóng: khung từ chối có sẵn ("Yêu cầu đã đóng"), câu thêm lý do.
- Danh sách Liên kết broker: yêu cầu đã đóng biến mất như hiện nay (`db/match.py:945-947`).
- Phía chủ: không có màn (H9 = A).

### 3e. Cổng kiểm

| Test | Kiểm gì | Đỏ khi |
|---|---|---|
| `test_owner_close_tells_holders_and_proposers_once` | Một người giữ, một người đề xuất; chủ đóng: mỗi người nhận Đ1 đúng một lần; bấm đóng lần hai không gửi thêm | Bỏ bước báo |
| `test_expiry_runs_on_the_tick_and_tells_everyone` | Lùi mốc đăng 7 ngày + 1 phút; một vòng bot: trạng thái đóng, tin nhóm được sửa, người giữ suất nhận Đ1, chủ nhận Đ4 | Hết hạn còn lười |
| `test_cancelled_client_closes_request` | Huỷ khách: yêu cầu đóng lý do "khách huỷ", giữ suất bị từ chối "đã đóng" | Gỡ móc trạng thái |
| `test_rented_client_closes_request` | Tương tự với "đã thuê" | Như trên |
| `test_reopen_client_does_not_reopen_request` | **Test chặn, xanh hôm nay**, vì hôm nay không có gì mở lại yêu cầu. Trong cùng test: huỷ khách thì yêu cầu đóng (đối chứng dương, đỏ hôm nay), rồi mở lại khách thì yêu cầu vẫn đóng | Mở lại kéo theo yêu cầu |
| `test_closed_request_after_close_no_expiry_notice` | **Test chặn, xanh hôm nay**, vì vòng nhả suất đã bỏ qua yêu cầu đóng (`db/match.py:1030`). Có một người giữ suất, chủ đóng qua bộ xử lý bot thật, rồi lùi 61 phút và chạy `release_expired_slots_tick`: người giữ nhận Đ1 đúng một lần (đỏ hôm nay) và không nhận câu "hết 60 phút" | Vòng hết giờ không bỏ qua yêu cầu đóng |
| `test_relay_stops_after_close_and_both_told` | (H12) Một cuộc nhắn chuyển đang chạy, chủ đóng: hai bên nhận Đ6; tin trả lời sau đó không được chuyển, người gửi nhận câu đóng | Đường chuyển tin không kiểm đóng (đỏ hôm nay) |
| `test_connect_after_close_is_refused` | (H12) Người đã đề xuất, chủ đóng, rồi chủ bấm Kết nối bằng mã thật: cờ không đổi, trả "Yêu cầu đã đóng" | Bỏ kiểm đóng ở bộ xử lý Kết nối |
| `test_fourth_change_close_and_reopen_button_closes_through_shared_function` | (H1) Bấm nút ở N8: yêu cầu cũ đóng qua hàm chung với lý do riêng, mọi bên nhận Đ1 | Nút tự viết lệnh đóng |
| `test_close_edit_keeps_owner_label` | Tin nhóm sau khi đóng vẫn có tên Telegram của chủ | Còn ghi cứng "môi giới" |
| `test_one_close_function_for_every_path` | Thay hàm đóng bằng bản đếm số lần gọi; chạy bốn đường (chủ đóng, hết hạn, huỷ khách, thuê): cả bốn gọi đúng hàm đó | Một đường tự viết câu lệnh đóng |
| `test_close_kind_is_handled_by_the_bot_dispatcher` | Việc báo đóng không rơi vào nhánh "loại lạ, vứt" | Thiếu chỗ xử lý |

### 3f. Tệp phải sửa

`db/match.py` (hàm đóng chung, hết hạn trả danh sách việc), `db/core.py` (cột mốc đóng, mốc đã báo đóng),
`db/clients.py` (móc trạng thái khách, cùng chỗ móc của việc 2), `feat_match.py` (nút đóng dùng hàm chung; vòng
30 giây chạy hết hạn; gửi Đ1–Đ6; sửa tin nhóm giữ tên chủ; đường chuyển tin `feat_match.py:1040-1123` kiểm
yêu cầu đã đóng theo H12), `webapp/api.py` (câu từ chối có lý do, nếu cần), test mới `tests/test_xbroker_close.py`.

Cách viết đúng cho 3e: đóng qua bộ xử lý bot thật (`feat_match.match_request_close` với chuỗi `mreq:close:<mã thật>`),
qua vòng 30 giây thật, hoặc qua hàm ghi khách thật. Không được kiểm bằng cột không tồn tại hay hằng
`MATCH_REQUEST_STATUSES`. Các test kiểu đó đỏ vì cột chưa có, không phải vì hành vi sai, và sẽ đỏ mãi dù lượt
code làm đúng.

---

## Việc 4. Bật lại nút Kết nối, chỉ cho người đã đề xuất

### 4a. Hiện trạng mã

- Bản tóm tắt phản hồi gửi cho môi giới chủ chỉ có nút "💬 Nhắn tin (Môi giới N)" cho mỗi người, kể cả người
  chỉ đang giữ suất (`feat_match.py:327-353`). Chạy thử: hai người phản hồi, các nút là hai nút
  `mresp:msg:…`, không có nút Kết nối **[đã xác minh – chạy thử]**.
- `bot.py:1296-1301` có định tuyến `mresp:connect:`, `mresp:accept:`, `mresp:decline:` tới ba bộ xử lý
  (`feat_match.py:1143-1242`) **[đã xác minh – đọc mã]**.
- **Ba bộ xử lý không chạy với mã thật.** Mã yêu cầu là `mr:` + 12 ký tự (`db/match.py:138`). Chuỗi
  `mresp:connect:mr:xxxxxxxxxxxx:9111` tách theo dấu hai chấm ra 5 mảnh; bộ xử lý đòi 4 (`feat_match.py:1149`)
  nên thoát. `mresp:accept:mr:xxxxxxxxxxxx` ra 4 mảnh; bộ xử lý đòi 3 (`:1197`, `:1220`). Chạy thử: bấm Kết
  nối rồi bấm Đồng ý với mã thật, hai cờ đồng ý vẫn 0/0, không tin nào được gửi **[đã xác minh – chạy thử]**.
  Trong cùng tệp đã có hàm tách đúng cho mã có dấu hai chấm (`_parse_mresp_cb`, `:272-278`) nhưng ba bộ xử lý
  không dùng.
- Test `tests/test_html_escape.py:182` dùng chuỗi `mresp:connect:req:2` (mã giả không có dấu hai chấm) và giả
  luôn hàm ghi cờ, nên không bắt được lỗi trên **[đã xác minh – đọc mã]**.
- Bộ xử lý Kết nối lấy mã người bấm (`:1156`) nhưng **không so với môi giới chủ**. Không kiểm yêu cầu còn mở,
  không kiểm người nhận đã đề xuất **[đã xác minh – đọc mã]**.
- Lời mời gửi người nhận ghi "🔍 Cần tìm listing muốn kết nối với anh!", lời báo từ chối ghi "🏠 Có listing đã từ
  chối kết nối", đều không nói rõ yêu cầu nào **[đã xác minh – đọc mã]**.
- Mở liên hệ: mỗi bên nhận thẻ của bên kia gồm tên hiển thị, tên Telegram, số điện thoại, Zalo nếu có
  (`:1128-1140`, `:1245-1270`). Hồ sơ môi giới thiếu cả tên Telegram lẫn số điện thoại thì thẻ chỉ còn tên.
- Từ chối: đặt lại cả hai cờ về 0 (`:1229-1230`), nên môi giới chủ bấm Kết nối lại được không giới hạn.

### 4b. Hành vi mong muốn

Nguồn: câu 9 ("Bật lại nút Kết nối, chỉ cho người đã đề xuất"); bản rà soát Q9 và bước 7.

1. Bản tóm tắt phản hồi có nút "🤝 Kết nối (Môi giới N)" cho **mỗi người đã đề xuất ít nhất một căn**. Người chỉ
   đang giữ suất không có nút này. Người có mọi căn hết hợp sau khi nhu cầu đổi: theo H7/H8.
2. Chỉ môi giới chủ của yêu cầu bấm được. Người khác bấm: không làm gì, trả lời nhẹ "Nút này không dành cho anh".
3. Người nhận được hỏi Đồng ý / Từ chối. Cả hai đồng ý thì mỗi bên nhận thẻ liên hệ của bên kia (cơ chế có sẵn).
4. Đã kết nối thì nút đổi thành "✅ Đã kết nối (Môi giới N)" (bấm lại gửi lại thẻ liên hệ, không gửi lời mời).
5. Sau khi yêu cầu đóng thì không Kết nối được nữa (H12). Nút Kết nối và Đồng ý trả "Yêu cầu đã đóng"; nút
   Kết nối không còn trong bản tóm tắt của yêu cầu đã đóng. Bị từ chối thì chủ được mời lại một lần nữa
   (H13 = B). Bị từ chối lần thứ hai thì nút trả "Môi giới N đã từ chối kết nối".
6. Nhu cầu đổi sau khi kết nối: giữ kết nối, báo cả hai (câu 1, việc 2 tin N6).
7. Khách bot sale không dùng Kết nối; khách chọn môi giới (đã quyết, ngoài bản 1).

### 4c. Ca biên

1. Ba người đề xuất: 3 hàng × 2 nút ([💬 Nhắn tin N] [🤝 Kết nối N]) = 6 nút, đúng trần 6 nút, mỗi hàng 2 nút
   (dưới trần 3 nút mỗi hàng của BTN6). Không còn chỗ cho nút thứ bảy, nên bản tóm tắt không thêm nút nào khác.
2. Một người chỉ giữ suất, hai người đã đề xuất: 1 + 2 × 2 = 5 nút. Theo bản rà soát ca 18, người chỉ giữ suất
   có nên còn nút Nhắn tin không là chuyện khác (sửa ở D8 bản rà soát), không chặn việc này.
3. Bấm Kết nối hai lần: lần hai không gửi lời mời thứ hai (cờ chủ đã bật, chưa có trả lời).
4. Người nhận đồng ý trước khi chủ bấm (không xảy ra vì người nhận chỉ có nút sau khi được mời; vẫn giữ nhánh
   "bên kia đồng ý trước" đang có).
5. Người nhận đã chặn bot: lời mời không tới; chủ vẫn thấy "Đã gửi yêu cầu kết nối"; ghi nhật ký. Báo lại chủ
   sau bao lâu: không làm ở bản 1.
6. Người nhận bị nhả suất (hết giờ, nhu cầu đổi) sau khi chủ đã mời: dòng phản hồi bị xoá nên bấm Đồng ý ra
   "Yêu cầu này không còn nữa" (có sẵn). Chỉ người đã đề xuất mới có nút, mà người đã đề xuất không bị nhả hết
   giờ, nên ca này chỉ xảy ra qua H7.
7. Chuỗi bấm nút dài nhất: `mresp:connect:mr:` (17 ký tự) + 12 + `:` + mã người dùng Telegram (tới khoảng 13
   chữ số) = khoảng 43 byte, dưới trần 64 byte của Telegram. Chuỗi chạy thử dài 34 byte
   **[đã xác minh – chạy thử]**.
8. Thẻ liên hệ rỗng (không tên Telegram, không số): bên kia nhận "Môi giới này chưa để số điện thoại, anh nhắn
   qua bot nhé" thay vì thẻ trống.
9. Yêu cầu từ bot khách: không có nút Kết nối.
10. Ứng dụng Telegram sửa đổi gửi chuỗi bấm nút tự chế: ý 2 chặn ở máy chủ. Khả năng xảy ra thật
    **[chưa ai kiểm]**.

### 4d. Tin nhắn và màn hình

| # | Ai nhận | Tin | Nút |
|---|---|---|---|
| K1 | Môi giới chủ (bản tóm tắt) | Giữ dòng hiện tại cho từng môi giới | Mỗi người đã đề xuất: [💬 Nhắn tin N] [🤝 Kết nối N]; người chỉ giữ suất: [💬 Nhắn tin N] |
| K2 | Môi giới chủ sau khi bấm | "Em đã gửi lời mời kết nối tới Môi giới N. Em báo anh khi bên kia trả lời nhé ⏳" | Không |
| K3 | Người đề xuất | "🤝 Môi giới đăng yêu cầu [tóm tắt] muốn kết nối với anh về các căn anh đã đề xuất. Đồng ý thì hai bên nhận số liên hệ của nhau." | [✅ Đồng ý] [❌ Từ chối] |
| K4 | Cả hai, khi cùng đồng ý | "🎉 Kết nối thành công! [thẻ liên hệ bên kia]. Hai anh trao đổi tiếp nhé!" (có sẵn) | Không |
| K5 | Môi giới chủ khi bị từ chối | "Môi giới N đã từ chối kết nối cho yêu cầu [tóm tắt]." | Không |
| K6 | Người bấm không phải chủ | Trả lời nút: "Nút này không dành cho anh." | — |
| K7 | Ai bấm Kết nối / Đồng ý sau lúc đóng (H12) | Trả lời nút: "Yêu cầu này đã đóng, không kết nối được nữa." | — |

Câu chữ ở K3 và K5 thay câu hiện tại vốn không nêu yêu cầu nào. Mini app: không có, vì phía chủ chỉ có trên bot
(H9 = A).

Không cần sửa `bot.py`: định tuyến đã có. Chỉ sửa cách tách chuỗi trong bộ xử lý.

### 4e. Cổng kiểm

| Test | Kiểm gì | Đỏ khi |
|---|---|---|
| `test_connect_button_only_for_proposers` | Một người giữ suất, hai người đề xuất: bản tóm tắt có đúng 2 nút Kết nối, cho đúng hai người đề xuất; tổng ≤ 6 nút | Thêm nút cho mọi người, hoặc gỡ nút |
| `test_connect_accept_reveal_with_real_request_id` | Mã yêu cầu thật (có dấu hai chấm): chủ bấm Kết nối, người đề xuất bấm Đồng ý, mỗi bên nhận thẻ của bên kia | Quay lại cách tách chuỗi cũ (hiện test này đỏ trên de86d61) |
| `test_decline_with_real_request_id_tells_owner` | Từ chối với mã thật: chủ nhận K5 | Như trên |
| `test_connect_by_non_owner_is_refused` | Trong cùng test: chủ bấm Kết nối với mã thật thì cờ chủ = 1 (đối chứng dương, đỏ hôm nay); người thứ ba bấm chuỗi Kết nối của một cặp khác thì cờ không đổi, không lời mời nào | Bỏ kiểm chủ |
| `test_connect_on_holder_without_proposal_is_refused` | Cùng kiểu đối chứng dương: chủ kết nối được với người đã đề xuất, nhưng chuỗi Kết nối nhắm vào người chỉ giữ suất thì không có lời mời | Bỏ kiểm đã đề xuất |
| `test_reinvite_once_after_decline` | (H13) Từ chối lần 1: chủ mời lại được; từ chối lần 2: lần mời thứ ba bị chặn | Mời không giới hạn |
| `test_connect_after_close_is_refused` | (H12) Xem 3e | Bỏ kiểm đóng |
| Sửa `test_match_html_requirement_summary_escapes` trong `tests/test_html_escape.py` | Dùng mã yêu cầu thật, không giả hàm ghi cờ | Giữ mã giả |

Lưu ý cho 4e (gác XB0): hai test "bị chặn" ở trên xanh hôm nay vì một lý do sai. Bộ xử lý thoát ở bước tách chuỗi
**với bất kỳ ai bấm**, kể cả chủ. Chạy thử: chủ bấm cũng ra cờ 0 và 0 tin **[đã xác minh – chạy thử]**. Vì vậy
mỗi test chặn phải có đối chứng dương trong cùng test, nếu không nó không bao giờ đỏ được. Test đi qua đúng
`feat_match.match_connect_*` mà `bot.py:1296-1301` định tuyến tới; nên có thêm một test gọi qua bộ định tuyến
của `bot.py` để bắt lỗi định tuyến.

### 4f. Tệp phải sửa

`feat_match.py` (nút trong bản tóm tắt; ba bộ xử lý dùng `_parse_mresp_cb`; kiểm chủ, kiểm đã đề xuất, kiểm
yêu cầu theo H12; câu chữ K2–K6), `db/match.py` (hàm "ai được kết nối" ở tầng dữ liệu để test được không qua
bot), `tests/test_html_escape.py`, test mới `tests/test_xbroker_connect.py`.

---

## Việc 5. Trừ lượt thử khi gửi đề xuất lần đầu

### 5a. Hiện trạng mã

- Hàm trừ lượt an toàn khi bấm cùng lúc (`consume_trial`, `db/trial.py:62-95`) chỉ có một chỗ gọi: đường API
  chung "dùng một lượt thử" (`webapp/api.py:637-666`). Màn đề xuất và đường giữ suất không gọi nó
  **[đã xác minh – đọc mã]**. Chạy thử: môi giới miễn phí giữ suất, gửi đề xuất, máy chủ trả 200, số lượt đã
  dùng 0 trước và 0 sau **[đã xác minh – chạy thử]**.
- Bảng lượt thử coi "Match liên broker" là tính năng của gói **Max**: Max thì không giới hạn, Pro và miễn phí có
  3 lượt (`db/trial.py:7-16`, `:113-128`). Luật báo lead lại coi **Pro** là không giới hạn
  (`db/matching.py:510-523`, dựa trên tính năng `auto_match` là Pro, `db/gate.py:13`). Chạy thử: môi giới Pro
  nhận báo lead không ghi số lượt, nhưng hàm đếm lượt trả "còn 3" **[đã xác minh – chạy thử]**. Màn Liên kết
  broker của người Pro vì vậy ghi "Còn 3 lượt thử trả lời yêu cầu" (`webapp/static/v2/pages-lists.js:604`)
  **[đã xác minh – đọc mã]**.
- Màn Liên kết broker ghi "Đã hết lượt thử trả lời yêu cầu. Cần gói Max để trả lời tiếp" khi hết lượt
  (`pages-lists.js:603`). Máy chủ không chặn giữ suất hay đề xuất theo lượt thử (`db/match.py:815-867`,
  `:870-896`; `webapp/api.py:918-947` chỉ trả số lượt để hiển thị) **[đã xác minh – đọc mã]**. Màn hình đang hứa
  một luật không tồn tại.
- Có sẵn việc báo "sắp hết lượt" khi còn 1 lượt (`webapp/api.py:656-663`) và chỗ xử lý phía bot
  (`feat_match.py:801-811`).
- Dòng phản hồi bị **xoá** khi nhả suất (`db/match.py:588-592`, `:972`). Nếu dựa vào dòng phản hồi để biết "đã
  trừ cho yêu cầu này chưa", người bị nhả rồi giữ lại sẽ bị trừ lần hai **[đã xác minh – đọc mã]**.
- Bot khách: yêu cầu thuộc chủ ảo `PLATFORM_BROKER_ID` (`db/renter.py:15`), chưa có yêu cầu liên môi giới nào
  được tạo từ bot khách **[đã xác minh – đọc mã]**.
- Dữ liệu gieo: 3 môi giới đều gói miễn phí, bảng lượt thử rỗng **[đã xác minh – chạy thử]**.

### 5b. Hành vi mong muốn

Nguồn: câu 10 ("Trừ lượt thử khi gửi đề xuất lần đầu; yêu cầu từ bot khách không trừ"); bản rà soát Q10 (không
trừ khi giữ suất, không trừ khi nhận báo lead); quyết định parity 18/10 câu 10 (miễn phí còn lượt thì được báo
lead, tin ghi số lượt; hết lượt thì thôi báo).

1. **Trừ một lượt** khi một môi giới gửi đề xuất **lần đầu cho một yêu cầu**. Gửi lại, sửa danh sách: không trừ.
2. **Mỗi cặp (yêu cầu, môi giới) trừ tối đa một lần**, ghi vào một bảng riêng không bị xoá khi nhả suất. Bị nhả rồi
   giữ lại, đề xuất lại: không trừ thêm.
3. **Không trừ** với yêu cầu của chủ ảo bot khách.
4. **Không trừ** với gói không giới hạn. Theo H14 (21/10), **Pro và Max** đều không giới hạn. Phải sửa bảng
   lượt thử (`db/trial.py`: hôm nay chỉ Max) theo luật báo lead. Câu "Cần gói Max để trả lời tiếp" trên màn Liên
   kết broker đổi thành gói Pro.
5. **Trừ và lưu đề xuất là một việc**: lưu đề xuất hỏng thì trả lượt (`refund_trial` có sẵn).
6. **Hết lượt (H15 = A):** chặn **giữ suất** khi môi giới đã hết lượt và chưa từng bị trừ cho yêu cầu này. Chặn
   bằng một hàm chung cho bot (trả lời trong nhóm) và web (nút giữ trên màn Liên kết broker), cùng câu từ chối.
   Ngoài ra không báo lead cho người đã hết lượt (luật có sẵn).
   - Lượt trừ vẫn xảy ra ở lần gửi đề xuất đầu (câu 10). Người giữ suất lúc còn lượt mà tới lúc gửi đã hết lượt
     (ca 1, ca 4) thì bị từ chối ở bước gửi bằng câu hết lượt, và suất được nhả. Đây là suy ra, chưa hỏi anh.
   - Câu trên màn Liên kết broker sửa cho khớp: "Đã hết lượt thử trả lời yêu cầu. Cần gói Pro để trả lời tiếp" (H14).
7. Còn 1 lượt sau khi trừ: xếp việc "sắp hết lượt" có sẵn.

### 5c. Ca biên

1. Hai yêu cầu, còn 1 lượt, gửi đề xuất cả hai cùng lúc: hàm trừ một câu lệnh có điều kiện chỉ cho một bên
   thành công; bên kia bị từ chối ở bước gửi bằng câu hết lượt và được nhả suất (ý 6, suy ra từ H15).
2. Bấm gửi đề xuất hai lần nhanh (hai lần "lần đầu"): bảng trừ theo cặp có khoá duy nhất, chỉ trừ một lần.
3. Đang giữ suất thì nâng gói lên gói không giới hạn: lúc gửi không trừ.
4. Đang giữ suất thì gói hết hạn, tụt về miễn phí: lúc gửi trừ (nếu còn lượt), hết lượt thì như ca 1.
5. Đề xuất lần đầu bị từ chối (căn quá cũ, nợ phí, hết giờ, không căn hợp): không trừ.
6. Đề xuất thành công nhưng sau đó nhu cầu đổi và mọi căn hết hợp: không trả lượt (đã dùng).
7. Yêu cầu bị đóng ngay sau khi đề xuất: không trả lượt.
8. Tin báo lead sau khi trừ: ghi số lượt còn lại mới ("còn 2 lượt").
9. Admin cấp lại lượt: ngoài bản 1.
10. Yêu cầu từ bot khách mà môi giới đã hết lượt: vẫn đề xuất được (không trừ, không chặn theo lượt), trừ khi anh
    muốn khác (đã quyết "không trừ"; không chặn là suy ra từ đó, **[thiếu bằng chứng]** về ý anh).

### 5d. Tin nhắn và màn hình

| # | Ở đâu | Câu |
|---|---|---|
| T1 | Tin riêng sau khi giữ suất (bot) | Thêm một dòng khi người đó có lượt thử đếm được: "🎁 Gửi đề xuất lần đầu cho yêu cầu này dùng 1 lượt thử (anh còn 2 lượt)." |
| T2 | Màn đề xuất (mini app), gần nút đáy | Ghi chú cùng ý: "Gửi lần đầu dùng 1 lượt thử. Còn 2 lượt." Không hiện khi không giới hạn hoặc đã trừ cho yêu cầu này |
| T3 | Thông báo sau khi gửi (mini app) | "Đã gửi 3 căn đề xuất · còn 1 lượt thử" |
| T4 | Màn Liên kết broker | Pro và Max: không hiện dòng lượt thử. Miễn phí: "Còn N lượt thử trả lời yêu cầu"; hết lượt: "Đã hết lượt thử trả lời yêu cầu. Cần gói Pro để trả lời tiếp", và nút giữ suất bị chặn đúng như máy chủ chặn |
| T7 | Giữ suất khi hết lượt (bot, trả lời trong nhóm, và web) | "Anh đã dùng hết 3 lượt thử Match liên môi giới. Nâng gói Pro để trả lời tiếp nhé." (cùng một câu ở hai nơi) |
| T5 | Báo lead (bot) | Dòng "Anh còn N lượt dùng thử" có sẵn, số đúng sau khi trừ |
| T6 | Sắp hết lượt (bot) | Việc có sẵn |

Bot = web: số lượt còn lại ở T1, T2, T3, T4, T5 lấy từ cùng một hàm.

### 5e. Cổng kiểm

| Test | Kiểm gì | Đỏ khi |
|---|---|---|
| `test_first_proposal_consumes_one_trial` | Miễn phí, 3 lượt: đề xuất lần đầu → còn 2 | Bỏ lệnh trừ (hôm nay đỏ) |
| `test_resubmit_does_not_consume` | Gửi lại danh sách khác → vẫn còn 2 | Trừ mỗi lần gửi |
| `test_release_and_rehold_does_not_consume_twice` | Đề xuất, rồi bị nhả qua nhu cầu đổi (H7), giữ lại, đề xuất lại → vẫn còn 2 | Đếm lần đầu theo dòng phản hồi |
| `test_renter_bot_request_does_not_consume` | **Test chặn, xanh hôm nay** vì hôm nay không gì trừ lượt. Trong cùng test: đề xuất cho yêu cầu thường → còn 2 (đối chứng dương, đỏ hôm nay); đề xuất cho yêu cầu của chủ ảo `PLATFORM_BROKER_ID` → vẫn còn 2 | Bỏ nhánh bot khách |
| `test_unlimited_tier_does_not_consume` | Pro và Max (H14), đề xuất qua `submit_propose` → không ghi bảng, `check_trial` báo không giới hạn | Bỏ nhánh gói (hôm nay đỏ với Pro) |
| `test_failed_save_refunds` | Gài lỗi vào bước lưu đề xuất bên trong `submit_propose`. Trong cùng test có một bộ đếm số lần gọi hàm trừ: hàm trừ được gọi đúng 1 lần (đỏ hôm nay) và số lượt trở về như cũ | Bỏ trả lượt |
| `test_exhausted_blocks_hold_on_bot_and_web` | (H15 = A) Miễn phí đã dùng 3 lượt cho 3 yêu cầu khác: giữ suất yêu cầu thứ tư bị từ chối bằng câu T7, cả trả lời trong nhóm (bot) lẫn `hold_xbroker_slot` (web). Chạy thử hôm nay: `hold_slot` ra "held", gửi đề xuất ra 200 **[đã xác minh – chạy thử]** | Không chặn |
| `test_parallel_first_proposals_take_one_trial_each_at_most` | 12 lần gửi song song trên 2 yêu cầu, còn 1 lượt → tổng trừ = 1 | Trừ kiểu kiểm-rồi-cộng |
| `test_trial_count_same_on_bot_and_web` | Số lượt còn lại ở tin giữ suất, màn đề xuất, màn Liên kết broker, báo lead bằng nhau, cho miễn phí, Pro, Max | Hai nơi hiểu gói khác nhau (hôm nay đỏ với Pro) |
| `test_exhausted_rule_matches_screen_text` | Theo H15 và H14: máy chủ chặn giữ suất khi hết lượt, và câu trên màn Liên kết broker ghi gói Pro | Màn hứa một luật máy chủ không có (hôm nay đỏ) |

Lưu ý cho 5e (gác XB0): mọi test ở đây phải đi qua `webapp/api.submit_propose` / `hold_xbroker_slot` và đường bot.
**Không được gọi thẳng `trial.consume_trial`.** Hàm đó là bộ đếm chung, dùng cả cho API "dùng một lượt thử".
Test gọi thẳng nó hoặc xanh ngay (vì nó đã trừ đúng), hoặc đỏ mãi: ví dụ "gọi hai lần mà chỉ trừ một" chỉ xanh
được nếu ai đó làm hỏng bộ đếm chung. Luật "mỗi cặp trừ một lần" nằm ở hàm mới của XB5, bọc ngoài `consume_trial`.

### 5f. Tệp phải sửa

`db/core.py` (bảng trừ lượt theo cặp), `db/match.py` hoặc `db/trial.py` (hàm "trừ lượt cho đề xuất đầu" ở tầng dữ
liệu), `webapp/api.py` (`submit_propose` gọi hàm đó; `get_propose` trả số lượt), `db/matching.py`
(`receiver_may_get_lead` dùng cùng luật gói theo H14), `db/trial.py` (Pro không giới hạn cho `xbroker_match`),
`db/match.py` (`hold_slot` chặn khi hết lượt, H15), `feat_match.py` (dòng T1, câu T7 khi giữ suất từ nhóm),
`webapp/static/v2/pages-more.js` (T2, T3), `webapp/static/v2/pages-lists.js` (T4), test mới `tests/test_xbroker_trial.py`.

---

## Câu hỏi cho anh

| # | Câu hỏi | Phương án | Khuyến nghị và lý do | Anh trả lời 21/10 |
|---|---|---|---|---|
| H1 | Tiêu chí của yêu cầu: **lưu bản chụp** trên yêu cầu (đổi khi đồng bộ), hay **đọc sống** từ hồ sơ khách? | A. Bản chụp, kèm số lần cập nhật. B. Đọc sống, chỉ lưu số lần cập nhật | **A.** Câu 2 nói lần sửa thứ tư "hồ sơ khách vẫn lưu, nhóm vẫn thấy lần 3". Đọc sống thì từ lần 4 trở đi, luật giữ suất và màn đề xuất lại dùng nhu cầu lần 4 trong khi tin nhóm ghi lần 3: đúng lỗi "tin nhóm nói một đằng, luật làm một nẻo" của bản rà soát. Lượt 1 vẫn đọc sống được; bản chụp vào ở lượt 2 cùng bước đồng bộ | **Bản chụp** (A). Tối đa 3 lần cập nhật; lần thứ tư bot bảo môi giới chủ đóng yêu cầu này và mở yêu cầu mới. Khác khuyến nghị ở cách xử lý lần 4 (có lời mời đóng và mở mới thay vì chỉ hướng dẫn) |
| H2 | Báo lead chủ động có đòi một căn **≥ 40 điểm** như giữ suất không? | A. Có. B. Không (như hiện tại) | **A.** Bản rà soát ca 23 đã chạy thử: một căn 27,5 điểm được báo lead, bấm giữ suất thì bị từ chối "chưa có tin nào phù hợp". Câu 3 của anh đã đặt "còn căn hợp = luật giữ suất" cho lúc đổi nhu cầu; báo lead dùng chung thì ba câu hỏi "được báo / giữ được / còn giữ được" là một | A: báo lead đòi một căn ≥ 40 điểm (theo khuyến nghị) |
| H3 | Màn đề xuất: cho chọn **mọi căn qua lọc cứng**, hay chỉ căn **≥ 40 điểm**? | A. Mọi căn qua lọc cứng, xếp theo điểm (như hiện tại). B. Chỉ căn ≥ 40 | **A.** Môi giới chủ thấy điểm từng căn và tự chọn; ngưỡng 40 là cổng "có hàng thật" để chiếm suất, không có số đo nào nói căn 30 điểm vô dụng. Chọn B thì môi giới có 1 căn 45 điểm và 2 căn 35 điểm chỉ gửi được 1 căn | A: mọi căn qua lọc cứng, xếp theo điểm (theo khuyến nghị) |
| H4 | Người giữ suất **hết căn hợp** sau khi nhu cầu đổi: nhả ngay, hay giữ suất cho họ thêm căn? | A. Nhả ngay (theo câu gốc "báo và nhả suất"). B. Giữ thêm **60 phút mới** để thêm hoặc chọn căn, hết giờ tự nhả với câu "không tính lỗi" (theo câu 6 và tin 30 của luồng bot sale). C. Giữ phần thời gian còn lại | Câu gốc và câu 6 đọc ra hai hướng. **B** khớp câu 6 ("được báo và chọn thêm căn… hoặc nhả suất") và khớp tin 30 đã duyệt cho bot sale; một luồng chung cho hai nguồn yêu cầu (phần "Làm rõ") thì nên một luật. Nhưng B trái luật "không cho giữ suất khi kho chưa có căn hợp" ở mức tinh thần: người đó đang giữ suất mà kho không hợp. Cần anh chọn | B: giữ thêm 60 phút mới, hết giờ tự nhả với câu "không tính lỗi" (theo khuyến nghị) |
| H5 | Gom sửa: chờ bao lâu sau lần sửa cuối mới đồng bộ? | 2 phút / **5 phút** / 10 phút | **5 phút** (bản rà soát D3). Không có số đo về nhịp sửa thật (0 yêu cầu thật). Đo lại khi có khoảng 30 yêu cầu thật | 5 phút (theo khuyến nghị) |
| H6 | Chỉ đổi **thú cưng** (không đổi lọc cứng, chỉ đổi thứ hạng và ghi chú): có tính là một lần cập nhật và báo người giữ suất không? | A. Có. B. Không: cập nhật im lặng thứ hạng, không tính lần, không báo | **B.** Thú cưng không loại căn nào (MATCHFIX câu 3), không ai mất suất; báo thì tốn một trong 3 lần sửa cho thay đổi không ảnh hưởng ai | **A: chỉ đổi thú cưng VẪN tính một lần cập nhật và báo người giữ suất.** Khác khuyến nghị |
| H7 | Người **đã đề xuất** mà **mọi căn** hết hợp: làm gì? | A. Về trạng thái giữ suất với 60 phút mới để chọn lại (nếu kho còn căn ≥ 40), không còn thì như H4. B. Giữ đề xuất rỗng tới khi yêu cầu đóng. C. Nhả ngay | **A** (bản rà soát D3 bước 4). B lặp lại lỗi ca 3: một suất bị chiếm bởi đề xuất không còn hợp mà không ai có lối ra | A (theo khuyến nghị) |
| H8 | Cặp **đã kết nối** mà khách đổi nhu cầu: căn đã đề xuất của người đó có bị **gạch/ẩn** theo câu 5 không? | A. Không đụng (chỉ báo hai bên). B. Vẫn gạch/ẩn như người khác | **A.** Câu 1 nói "giữ kết nối"; hai bên đang nói chuyện trực tiếp, ẩn căn trên bot không giúp gì | A: không đụng, chỉ báo hai bên (theo khuyến nghị) |
| H9 | Mini app có màn **"Yêu cầu của tôi"** cho môi giới chủ (xem phản hồi, Kết nối, Đóng) trong bản 1 không? Luật bot = web nói tính năng có ở cả hai thì phải giống nhau; hiện phía chủ **chỉ có trên bot** | A. Bản 1 chỉ bot, ghi rõ là lệch có chủ đích. B. Thêm màn trong bản 1 (thêm một lượt giao diện, đụng `webapp/api.py` và một trang mới; phải cập nhật bản đồ trang, ≤ 2 chạm) | **A**, đo lại khi có yêu cầu thật: hôm 20/10 có 0 yêu cầu liên môi giới, đăng yêu cầu cũng chỉ có trên bot. Nếu anh chọn B, phải thêm câu hỏi về vị trí màn trên trang chính | A: bản 1 chỉ có trên bot, lệch có chủ đích (theo khuyến nghị) |
| H10 | Khách chuyển sang trạng thái nào thì **tự đóng** yêu cầu? | A. Đã thuê, Đã huỷ. B. Thêm Đã cọc, Đã ký hợp đồng. C. Không tự đóng, chỉ hỏi môi giới chủ | **B.** Khách đã cọc thì đã tìm được nhà; để yêu cầu mở thì người khác vẫn mất công đề xuất. Luật ghép MATCHFIX hiện chỉ bỏ Đã thuê và Đã huỷ; chọn B thì hai luật lệch nhau ở Đã cọc và Đã ký, cần ghi rõ | B: Đã thuê, Đã huỷ, Đã cọc, Đã ký hợp đồng (theo khuyến nghị) |
| H11 | Yêu cầu đóng: có báo **người trong hàng chờ** không? | A. Có, một tin. B. Không | **A**, chỉ người chưa được báo "suất mở lại". Họ đã bày tỏ muốn tham gia; im lặng thì họ chờ mãi | A (theo khuyến nghị) |
| H12 | Sau khi yêu cầu **đóng**: còn nhắn chuyển qua bot và **Kết nối** được không? | A. Không gì cả. B. Còn nhắn và kết nối trong 7 ngày sau khi đóng. C. Còn nhắn, không kết nối | Hôm nay nhắn chuyển không kiểm đóng **[đã xác minh – đọc mã]**. **B**: lý do đóng phổ biến nhất có lẽ là khách đã chọn được căn, đúng lúc hai môi giới cần liên hệ để chốt. Đây là suy luận, chưa có số đo | **Đóng thì bot thôi chuyển tin ngay, báo hai bên, không Kết nối được nữa.** Khác khuyến nghị (B) |
| H13 | Người đề xuất **từ chối** kết nối: môi giới chủ được mời lại không? | A. Không. B. Một lần nữa. C. Không giới hạn (hiện tại) | **B.** Tránh chủ bấm mời liên tục; vẫn cho một lần nếu bấm nhầm | B: mời lại một lần nữa (theo khuyến nghị) |
| H14 | Lượt thử Match liên môi giới: **gói nào không giới hạn**? Hiện hai nơi trả lời khác nhau | A. Chỉ Max (theo bảng lượt thử và câu "Cần gói Max" trên màn). Khi đó Pro có 3 lượt, sau đó thôi nhận báo lead. B. Pro và Max (theo luật báo lead). Khi đó câu "Cần gói Max" phải sửa thành Pro | Cần anh chọn; mỗi phương án làm sai một trong hai nơi đang chạy. Hôm 20/10 cả 3 môi giới thật đều miễn phí nên chưa ai bị ảnh hưởng | **B: Pro và Max không giới hạn.** Câu "Cần gói Max" trên màn phải sửa thành Pro |
| H15 | **Hết lượt thử** thì chặn ở đâu? | A. Chặn giữ suất khi đã hết lượt và chưa từng bị trừ cho yêu cầu này (không chiếm suất rồi mới bị từ chối). B. Cho giữ, chặn lúc gửi đề xuất. C. Không chặn, chỉ thôi báo lead | **A.** B làm một suất bị chiếm 60 phút rồi mới từ chối; C làm câu "Cần gói Max để trả lời tiếp" trên màn thành sai. Lượt trừ vẫn ở lúc gửi đề xuất lần đầu theo câu 10 | A: chặn giữ suất khi đã hết lượt (theo khuyến nghị) |
| H16 (mới, 21/10) | Yêu cầu mới mà chủ mở từ nút ở lần sửa thứ tư (H1): có **tính vào hạn mức đăng** yêu cầu không? | A. Không tính: đây là bản thay cho yêu cầu cũ. B. Tính như một lần đăng mới | **A**, vì câu 2 đã quyết sửa nhu cầu không tính hạn mức, và lần 4 chỉ là sửa tiếp dưới dạng yêu cầu mới. Rủi ro: chủ dùng cách này để làm mới yêu cầu không giới hạn; mỗi vòng vẫn cần 3 lần sửa thật. Chưa có số đo (0 yêu cầu thật) | Chưa hỏi |

Ba chỗ suy ra từ câu trả lời, chưa hỏi lại anh, đều ghi trong thân bài:
- Cặp đã kết nối thì vẫn giữ số của nhau sau khi đóng (việc 3, ý 6).
- Môi giới chủ nhận một tin Đ6 gộp thay vì tối đa ba tin (việc 3, ý 6).
- Người giữ suất lúc còn lượt mà tới lúc gửi đã hết lượt thì bị từ chối và nhả suất (việc 5, ý 6).

---

## Thứ tự lượt code

Tệp đang bị lượt khác sửa: `bot.py`, `feat_clients.py`, `feat_match.py`, `feat_sendclient.py`, `db/matching.py`,
`feat_intake.py`, `feat_listings.py`, `webapp/api.py`, `pages-forms.js`.

Tin tốt đã kiểm **[đã xác minh – đọc mã]**: không lượt nào trong năm việc **bắt buộc** sửa `bot.py`,
`feat_clients.py`, `feat_sendclient.py`, `feat_intake.py`, `feat_listings.py` hay `pages-forms.js`. Vòng 30 giây,
định tuyến nút Kết nối và nút "Yêu cầu đã đăng" đều có sẵn; mọi đường sửa khách đi qua `db/clients.py`.
`bot.py` chỉ phải sửa trong hai trường hợp: anh muốn nút Nhả suất bấm ngay trong bot (xem việc 2d), hoặc nút N8
"Đóng và mở yêu cầu mới" (H1) làm thành nút riêng thay vì dùng lại `mreq:close:`. Đường chuyển tin (H12) nằm trong
`feat_match.py`, không cần `bot.py`.

Tin xấu: bốn trên năm việc đụng `feat_match.py`, và ba việc đụng `webapp/api.py`, nên hầu hết phải chờ.

| Lượt | Nội dung | Tệp | Chờ |
|---|---|---|---|
| **XB0** | Cổng đỏ trước: viết mọi test ở các mục (e) dưới dạng "phải đỏ trên mã hiện tại" (đánh dấu chờ sửa, chế độ nghiêm: test lỡ xanh thì báo); thêm hàm tiêu chí theo yêu cầu, hàm có căn hợp, hàm tóm tắt ở tầng dữ liệu, chưa nối vào đâu | `tests/test_xbroker_one_source.py`, `tests/test_xbroker_requirement_change.py`, `tests/test_xbroker_close.py`, `tests/test_xbroker_connect.py`, `tests/test_xbroker_trial.py` (mới), `db/match.py` | **Chạy được ngay.** Không đụng tệp đang bận. Hàm tiêu chí tạm thêm `pets` và `status` ngay trong `db/match.py`; XB1 chuyển hai trường này về `client_criteria` |
| **XB1** | Việc 1: tiêu chí một nguồn | `db/matching.py`, `db/match.py`, `webapp/api.py`, `feat_match.py`, `webapp/static/v2/pages-more.js` | Chờ lượt đang sửa `db/matching.py` (MATCHFIX A3), `webapp/api.py`, `feat_match.py`. H2 = A, H3 = A đã có. Sửa luôn `request_matching_listings` của XB0 cho xếp kho người nhận |
| **XB2** | Việc 2: nhu cầu đổi | `db/clients.py`, `db/core.py`, `db/match.py`, `feat_match.py`, `webapp/api.py`, `webapp/static/v2/pages-more.js` | Chờ XB1. H1, H4–H8 đã có (H6: thú cưng tính một lần). H16 chỉ ảnh hưởng nút N8, có thể làm sau |
| **XB3** | Việc 3: đóng và báo | `db/match.py`, `db/core.py`, `db/clients.py`, `feat_match.py` (gồm đường chuyển tin, H12), `webapp/api.py` (nếu thêm lý do vào câu từ chối) | Chờ XB2 (cùng chỗ móc trong `db/clients.py`, cùng vòng 30 giây). H10–H12 đã có |
| **XB4** | Việc 4: Kết nối | `feat_match.py`, `db/match.py`, `tests/test_html_escape.py` | Chờ lượt đang sửa `feat_match.py`; chạy sau XB3 vì cùng tệp. Không phụ thuộc nội dung XB2/XB3 trừ H12. Nếu anh muốn sớm hơn, XB4 có thể chen trước XB2 (chỉ đổi thứ tự trong `feat_match.py`); câu 1 (kết nối rồi đổi nhu cầu) vẫn làm được ở XB2 vì cột đồng ý đã có sẵn. Nếu chen trước XB3 thì phần "không Kết nối sau khi đóng" (H12) vẫn làm ở XB4 được vì trạng thái đóng đã có. H13 = B đã có |
| **XB5** | Việc 5: trừ lượt thử | `db/core.py`, `db/trial.py`, `db/match.py`, `webapp/api.py`, `db/matching.py`, `feat_match.py`, `webapp/static/v2/pages-more.js`, `webapp/static/v2/pages-lists.js` | Chờ `webapp/api.py`, `db/matching.py`, `feat_match.py`; chạy sau XB1. H14 = Pro và Max, H15 = A đã có |

Luật cho mọi lượt:
- Lượt nào xếp một **loại việc mới** vào hàng việc của bot thì thêm chỗ xử lý phía bot **trong cùng lượt**. Hàng
  việc vứt loại lạ (`feat_match.py:911-913`), nên tách đôi sẽ mất việc im lặng. Có test riêng ở 2e và 3e.
- Mỗi lượt kèm test đối chiếu bot = web cho mọi hành vi có ở hai phía; lệch có chủ đích (H9) ghi lý do vào commit.
- Lượt có sửa `pages-more.js` hoặc `pages-lists.js` phải qua cổng giao diện trong `CLAUDE.md`: ảnh 390px bốn trạng
  thái, sáng và tối, không mã màu ngoài `tokens.css`, mở trong Telegram thật trước khi báo xong.
- Tìm mã bằng lệnh tìm phải loại thư mục bản sao cũ `TrueNestAssistant\TrueNestAssistant\`: thư mục này có bản cũ
  của `feat_match.py`, `db.py` và làm kết quả tìm lẫn.
- Việc của bot khách liên quan (ghi chú cho R4/R5, không thuộc năm lượt này): hồ sơ ẩn phải ghi đủ danh sách phòng
  và khu qua hàm ghi khách dùng chung (việc 1, ca biên 8). Hạn mặc định của yêu cầu bot khách: trên de86d61 là 30
  ngày (`db/renter.py:116`). Commit READER f3d444c ghi đã rút về 7 ngày; tài liệu này chưa kiểm lại dòng đó.

## Luật viết cổng kiểm (rút từ gác XB0, 21/10)

Bản XB0 đầu tiên có 47 test: 2 qua, 25 đỏ như dự kiến, 20 xanh trái dự kiến **[đã xác minh – chạy thử trên
D:\TrueNest\TrueNestCodex27]**. Cả 20 test xanh đều do test viết yếu hoặc do đặc tả này xếp nhầm test chặn vào
nhóm phải đỏ; không có test nào xanh vì hiện trạng đã đúng. Phần lớn 25 test đỏ cũng đỏ vì lý do sai: lỗi
TypeError của hàm mới, cột chưa tồn tại, hoặc một hằng trạng thái không liên quan. Các test đó sẽ đỏ mãi dù lượt
code làm đúng. Bảy luật:

1. **Đi đường thật.**
   - Bot: bộ xử lý mà `bot.py` định tuyến tới, với chuỗi bấm nút có mã yêu cầu thật (có dấu hai chấm).
   - Mini app: hàm API trong `webapp/api.py` (`get_propose`, `submit_propose`, `hold_xbroker_slot`,
     `get_xbroker_requests`).
   - Vòng 30 giây: `feat_match.release_expired_slots_tick` và `process_outbox_notifications`.
   - Ghi khách: `db.update_client`, hoặc hàm bot/web gọi tới nó.
   - Không được gọi hàm mới của XB0, `trial.consume_trial` hay `update_match_request` để thay cho đường thật.
2. **Mỗi test chặn phải có đối chứng dương trong cùng test.** Đây là test ghim một điều "không được xảy ra", nên
   nó xanh sẵn hôm nay. Không có đối chứng dương thì nó xanh cả khi chức năng chưa tồn tại. Đối chứng dương là
   một bước chứng minh chức năng có chạy, và bước đó đỏ hôm nay; xem 2e, 3e, 4e, 5e.
3. **Đỏ vì đúng lý do.** Mỗi test xfail ghi trong `reason` câu khẳng định đang sai. Người gác chạy `--runxfail`
   và đối chiếu: lỗi phải là phép so hành vi, không được là TypeError, KeyError hay cột chưa có.
4. **Không kiểm cột hay hằng chưa thiết kế.** Ví dụ `get("close_notifications")`, `"close_notification" in
   MATCH_REQUEST_STATUSES`. Kiểm điều người dùng thấy: tin bot gửi, mã trả về của API, trạng thái yêu cầu.
5. **Dựng đủ dữ liệu cho câu hỏi của test.** Test về người có căn hợp phải tự dựng căn cho người nhận. Bản XB0 có
   test đỏ vì `no_inventory` thay vì vì luật đang kiểm.
6. **Test của hàm mới XB0 là test thường, không đánh xfail.** Hàm mới hỏng thì test thường phải đỏ. Bản XB0 có
   `request_matching_listings` ném TypeError với mọi khách còn mở, nhưng không test thường nào bắt được.
7. **Đo trước khi tin test đỏ.** Với mỗi test xfail, chạy kịch bản bằng đường thật trong một script (như
   `scratchpad\xb21\xpass_probe.py`) và ghi kết quả hôm nay vào cột "Hôm nay ra".

---

## Phụ lục — số đo và vị trí

**Chạy thử** (`scratchpad\xb21\probe.py`, cơ sở dữ liệu tạm mới, không mạng):

| Kịch bản | Kết quả |
|---|---|
| Khách "2 hoặc 3 phòng, chỉ Hải Châu, dưới 15 triệu"; người nhận có 2PN Hải Châu, 3PN Hải Châu, 2PN Sơn Trà | Cột lưu: một số phòng 2, quận rỗng, danh sách phòng [2, 3], danh sách khu [Hải Châu]. Luật giữ suất: 2PN HC, 3PN HC. Màn đề xuất: 2PN HC, 2PN ST. Gửi 3PN: 422. Tóm tắt: "2PN <15tr" |
| Khách "phường An Khê, dưới 15 triệu"; người nhận có căn Cẩm Lệ, căn Sơn Trà | Luật giữ suất: Cẩm Lệ. Màn đề xuất: Sơn Trà, Cẩm Lệ. Tóm tắt: "<15tr" |
| Môi giới Pro và môi giới miễn phí | Hàm đếm lượt: cả hai "còn 3". Luật báo lead: Pro không giới hạn, miễn phí còn 3 |
| Môi giới miễn phí gửi đề xuất | 200; lượt đã dùng 0 → 0 |
| Bấm Kết nối, rồi Đồng ý, với mã yêu cầu thật | Chuỗi 34 byte, 5 mảnh. Cờ đồng ý 0/0 sau cả hai lần bấm, 0 tin gửi. Nút trong bản tóm tắt: chỉ hai nút Nhắn tin |
| Huỷ khách rồi giữ suất | Giữ suất "held", yêu cầu "open" |
| Chủ đóng yêu cầu | Một lệnh sửa tin nhóm, không tin riêng nào; trạng thái "closed", lý do "closed_by_owner" |
| Lùi mốc đăng 8 ngày, gọi hàm hết hạn | Đóng 1 dòng, không tin nào |
| Khách 2PN có người giữ suất, sửa thành 3PN | Người giữ: "chưa có tin nào phù hợp" nếu giữ lại bây giờ; suất vẫn còn. Tóm tắt lưu "2PN Sơn Trà <15tr", sống "3PN Sơn Trà <15tr" |

**Dữ liệu gieo** (`scratchpad\xb21\seed_counts.py`, bản sao chỉ đọc): 3 môi giới (cả 3 miễn phí), 1.096 khách,
103 khách có phường không có quận, 8 khách có danh sách khu không có quận, 2 khách có hơn một lựa chọn số phòng,
5 khách có khu loại trừ, 0 yêu cầu liên môi giới, 0 phản hồi, bảng lượt thử rỗng.

**Vị trí trong mã** (tại de86d61; đường dẫn tính từ repo):
- Bảng yêu cầu, phản hồi: `db/core.py:159-195`.
- Tạo, sửa, đóng, hết hạn: `db/match.py:134-152`, `:212-233`, `:255-269`.
- Truy vấn 5 cột cho màn đề xuất: `db/match.py:499-513`.
- Luật giữ suất, cổng 40 điểm: `db/match.py:685`, `:770-784`, `:815-867`; luật gửi đề xuất `:870-896`.
- Nhả suất: `db/match.py:562-595`, `:951-977`; hàng chờ `:980-1002`.
- Hàm tiêu chí không ai gọi: `db/matching.py:70-76`; thú cưng `:140-154`; khách đã đóng `:87-89`; người nhận
  `:495-507`; luật báo lead theo gói `:510-523`.
- Lượt thử: `db/trial.py:7-16`, `:62-95`, `:113-128`; gọi duy nhất `webapp/api.py:651`.
- Màn đề xuất phía máy chủ: `webapp/api.py:788-889`, gửi `:961-1029`, danh sách `:918-947`, giữ `:950-958`.
- Màn đề xuất phía giao diện: `webapp/static/v2/pages-more.js:443-589`; danh sách và câu lượt thử
  `webapp/static/v2/pages-lists.js:589-634`.
- Bot: tin nhóm `feat_match.py:229-239`; đăng `:380-448`; đóng `:524-553`; báo lead `:600-690`; hết giờ
  `:703-725`; hàng việc `:728-928` (vứt loại lạ `:911-913`); giữ suất từ nhóm `:937-1014`; bản tóm tắt
  `:327-353`; Kết nối `:1143-1270`; tách chuỗi đúng `:272-278`.
- Định tuyến: `bot.py:1280-1303`; vòng 30 giây `bot.py:99-107`.
- Tóm tắt khách: `feat_clients.py:136-156`. Hàm ghi khách duy nhất: `db/clients.py:317-469`.
- Bot khách: `db/renter.py:15-17`, `:80-133`, `:148-181`.
- Test mã giả: `tests/test_html_escape.py:180-192`.
