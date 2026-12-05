# So sánh landing V3.3 với landing hiện tại (04/12/2026)

Chỉ đọc và đề xuất. Không sửa code landing. Câu chữ mới bên dưới là **bản nháp**, chờ Khanh duyệt nguyên văn.

Nhãn dùng trong báo cáo:
- **đã xác minh**: đã chụp ảnh, đếm số hoặc đối chiếu với code.
- **thiếu bằng chứng**: có lý do để nghĩ vậy nhưng chưa đo được.
- **chưa kiểm**: chưa ai thử.

## 1. V3.3 là gì

- **Bản hiện tại** là `ui/mock-landing-2026-11-29/v8/TrueNest-landing-v8.html` (10,4 MB). Bản này đang đăng ở link artifact PEAPcouJ…, chuyển giữa hai trang bằng `#moi-gioi` và `#nguoi-thue`.
- **V3.3** là `Downloads/TrueNest-V3.3.html` (10,5 MB).
- **V3.3 không phải một thiết kế khác. Nó là bản v8 viết lại câu chữ và thêm khối** (đã xác minh):
  - Cùng tiêu đề trang, cùng bảng màu `cl`, cùng ba phông, cùng ảnh mock app và demo điện thoại.
  - Không thêm mã màu hex nào ngoài khối token.
  - Không gọi máy chủ ngoài, trừ một link Google Maps có sẵn từ v8.

So từng khối (đã xác minh, chụp bằng Chromium khổ 390×844 và 1280×800, nền sáng):

| | Bản hiện tại | V3.3 |
|---|---|---|
| Trang môi giới | 5 khối: màn đầu, 5 bước, việc nhỏ, số liệu, Ember | 10 khối: thêm **lợi ích**, **riêng tư**, **giá/gói**, **hỏi đáp**, **lời kêu gọi cuối** |
| Trang người thuê | 4 khối | 7 khối: thêm **lợi ích**, **riêng tư**, **hỏi đáp** |
| Chân trang | 1 dòng: TrueNest, Đà Nẵng, 4 link | 3 cột: Sản phẩm, Tìm hiểu, Hỗ trợ & pháp lý, thêm email hotro@truenest.vn |
| Chiều dài trang môi giới trên điện thoại | 11.546 px | 15.900 px (**+38%**) |
| Chiều dài trang người thuê trên điện thoại | 9.484 px | 11.430 px (+21%) |
| Câu dưới tiêu đề lớn | 28 từ | 41 từ (+46%) |
| Mô tả bước 1 / 2 / 3 | 22 / 28 / 22 từ | 39 / 37 / 31 từ (dài hơn 32–77%) |

**Các con số V3.3 mới đưa vào đều khớp điều khoản và code** (đã xác minh), gồm:
- Premium 149.000 ₫ (`db/settings.py`), dùng thử 14 ngày.
- Gói Miễn phí: 10 tin mới mỗi giờ, 500 ảnh mỗi ngày, tối đa 5 căn mỗi lần gửi.
- Phí 30% trên hoa hồng trong 90 ngày, giai đoạn thử chưa thu.
- Link trang căn mở được 30 ngày (`db/share.py` SHARE_TTL_DAYS = 30).
- Kho công khai chỉ hiện bản đồ ở mức phường.
- Số người thuê chỉ mở cho môi giới sau khi đã chốt giờ xem.

Tất cả có trong `v8/build_legal.py`, tức trang Điều khoản và Hỏi đáp đã đăng. V3.3 lấy nội dung từ hai trang đó đưa lên trang chính.

## 2. So từng phần

Ảnh đặt cạnh nhau nằm ở `docs/research/landing-v33-review-2026-12-04/`: bản hiện tại bên trái, V3.3 bên phải.

**Màn đầu (ảnh 01, 09, 12)**
- Bố cục và ảnh giữ nguyên. Thanh đầu của V3.3 tách khỏi nền cam: nền kem, nút "Mở Daisy" màu mực đen.
- Tiêu đề lớn đổi từ cách dùng ("Chuyển tiếp tin. Daisy lo phần còn lại.") sang lợi ích ("Bạn lo chốt khách. Daisy lo việc còn lại.").
  - Câu cũ nói ngay *phải làm gì*. Câu mới nói *được gì*.
  - Câu nào kéo môi giới bấm nhiều hơn: **thiếu bằng chứng**, chưa có số đo lượt bấm.
- V3.3 thêm chữ "Trợ lý AI", một nhãn người đọc hiểu ngay.
- Nút "Bắt đầu trên Telegram" nói rõ hành động hơn "Mở Daisy trên Telegram" với người chưa biết Daisy là gì (thiếu bằng chứng).

**Khối lợi ích ngay dưới màn đầu (ảnh 02, 10)**
- Đây là khối mới. V3.3 có 4 dòng chỉ chữ: Quản lý nguồn căn, Kết nối nhu cầu khách, Vượt qua rào cản ngôn ngữ, Chủ động lịch hẹn.
- Ý tốt: người lướt nhanh nắm được 4 việc trước khi vào 5 bước dài 5.840 px.
- Cách làm kém (đã xác minh): khối cao 794 px, gần trọn một màn điện thoại, cho 4 câu ngắn, không icon, không số, không ảnh.
  - Khối này đẩy demo thật xuống thêm một màn.
  - Khối này cũng nói lại đúng những gì 5 bước bên dưới nói.

**Phần 5 bước (ảnh 03)**
- Bố cục giữ nguyên, chỉ đổi câu chữ, và đổi theo hướng dài và chung chung hơn.
  - Ví dụ: "Năm bước dưới đây là tin và màn hình thật của Daisy" thành "Khám phá cách Daisy hỗ trợ bạn trong từng bước làm việc qua giao diện và hội thoại thực tế".
  - Câu cũ cụ thể và hứa một điều kiểm được ("thật"). Câu mới là văn quảng cáo.
- V3.3 có thêm một ý đáng giữ ở bước 1: "Thiếu thông tin nào, Daisy sẽ hỏi lại."
- Trang người thuê có thêm nhãn "Giai đoạn 1 · Chia sẻ nhu cầu / 2 · Khám phá lựa chọn / 3 · Đặt lịch". Nhãn này giúp người đọc biết mình đang ở đâu trong 6 bước.

**Tính năng phụ (ảnh 04)**
- V3.3 gom thẻ thành 2 nhóm có tiêu đề nhỏ: "Quản lý nguồn căn" và "Kết nối và chăm sóc khách hàng". Dễ quét hơn 5 thẻ rời.
- **V3.3 sửa một chỗ bản hiện tại nói quá** (đã xác minh với điều khoản):
  - Bản hiện tại ghi "Bài đăng 5 ngôn ngữ", nhưng gói Miễn phí chỉ có tiếng Việt và tiếng Anh.
  - V3.3 ghi đúng: "Premium hỗ trợ thêm Trung, Hàn, Nga".
  - V3.3 cũng ghi "Liên môi giới" là tính năng Premium.

**Khối Ember trên trang môi giới (ảnh 05)**
- Tiêu đề "Hai trợ lý. Một kết nối." nói được *vì sao* môi giới nên quan tâm tới Ember: nhu cầu khách tìm tới môi giới.
- Bản hiện tại viết như quảng cáo cho người thuê ("Đang tìm nhà thuê…") nằm giữa trang môi giới.

**Riêng tư (ảnh 06, 11, mới ở V3.3)**
- Trả lời đúng câu môi giới sẽ hỏi: số của tôi có bị lộ trong kho không, link gửi khách sống bao lâu. Trả lời bằng 2 thẻ chữ ngắn và một link sang điều khoản.
- Nội dung đúng (đã xác minh).

**Giá và gói (ảnh 07, 13, mới ở V3.3)**
- Đây là thứ bản hiện tại thiếu rõ nhất. Muốn biết giá, môi giới hiện phải sang trang Hỏi đáp.
- Số đúng. Nhưng trình bày có 4 lỗi (đã xác minh bằng ảnh):
  1. Hai gói không có khung thẻ, chỉ ngăn bằng một đường kẻ. Trên điện thoại khó thấy đâu là gói nào.
  2. "Giới hạn 10 căn mới mỗi giờ" và gạch đầu dòng "10 tin mới mỗi giờ" lặp nhau, lại dùng hai chữ khác nhau (căn / tin).
  3. Không có chữ "/tháng" sau 149.000 ₫. Phải đọc dòng nhỏ "mỗi 30 ngày".
  4. Khối cao 1.394 px trên điện thoại. Đoạn phí 30% dài 62 từ.

**Hỏi đáp (ảnh 08, 11, mới ở V3.3)**
- 3 câu dạng mở/đóng và link "Xem tất cả". Gọn, chọn đúng 3 câu hỏi môi giới hay vướng: cài gì, khách tự tìm có mất phí không, ai được dùng.

**Lời kêu gọi cuối + chân trang (ảnh 08)**
- Bản hiện tại hết trang là hết, không có nút nào ở cuối. V3.3 thêm khối "Bớt việc mỗi ngày. Thêm thời gian chốt khách." kèm nút và dòng "Hiện dành cho môi giới được mời".
- Nút "Bắt đầu với Daisy" bị lệch: chữ sát mép trên của nút (đã xác minh bằng ảnh).
  - Nguyên nhân có thể là `.v2-cta .cta{display:inline-block}` đè lên kiểu căn giữa của nút (thiếu bằng chứng).
- Chân trang 3 cột có email hỗ trợ. Trông giống một sản phẩm có người đứng sau hơn, nhưng dài thêm khoảng 600 px trên điện thoại.
- Chưa kiểm: link "Tính năng", "Gói dịch vụ" ở chân trang khi đang ở trang người thuê. Hai khối đó nằm ở trang môi giới, nên có thể bấm mà không nhảy đi đâu.

**Chưa kiểm ở cả hai bản:** demo điện thoại tự chạy khi cuộn tới. Trong ảnh chụp tự động, màn điện thoại còn trống ở cả hai bản. Đây là do công cụ chụp, không phải khác biệt giữa hai bản.

## 3. Đề xuất, xếp theo đáng làm nhất

Mọi đề xuất giữ đúng luật trong `CLAUDE.md`: màu qua token, ba phông tự lưu, không CDN. Không đề xuất nào phá luật.

### Nhóm A: làm ngay
Ít rủi ro, nội dung đã có trong điều khoản. Chỉ cần Khanh duyệt câu.

1. **Sửa chỗ nói quá "Bài đăng 5 ngôn ngữ".**
   - Ghi Miễn phí: Việt + Anh. Premium thêm Trung, Hàn, Nga. Ghi "Liên môi giới" là Premium.
   - Lý do: hiện trang hứa thứ gói Miễn phí không có (đã xác minh).
   - Công sức: khoảng 15 phút.
2. **Thêm khối hỏi đáp 3 câu + nút kêu gọi ở cuối trang môi giới.**
   - Lấy từ V3.3 nhưng sửa nút lệch.
   - Lý do: hiện người đọc tới cuối trang không có nút nào để bấm (đã xác minh). Câu hỏi về phí và ai được dùng đang nằm ở trang khác.
   - Công sức: khoảng 1 giờ.
3. **Thêm câu "Thiếu thông tin nào, Daisy sẽ hỏi lại" vào bước 1.**
   - Lý do: trả lời nỗi lo "nó đọc sai thì sao" bằng một hành vi thật của bot.
   - Câu này đúng với bot hiện tại: chưa kiểm, cần soát lại với luồng nhập căn trước khi đăng.
   - Công sức: 5 phút.
4. **Thêm email hỗ trợ vào chân trang** (giữ chân trang một dòng như cũ, chưa cần 3 cột).
   - Lý do: email đã có trong điều khoản (Khanh chốt 03/12). Trang chính hiện không có kênh liên hệ nào.
   - Công sức: 10 phút.

### Nhóm B: cần duyệt mẫu
Đổi bố cục hoặc câu chủ đạo. Chụp 390px cho Khanh duyệt trước.

5. **Khối giá/gói, làm lại cho gọn.**
   - Hai thẻ có khung đặt cạnh nhau trên máy tính và chồng nhau trên điện thoại. Ghi "149.000 ₫/tháng". Mỗi gói tối đa 4 dòng.
   - Phí 30% rút còn một câu và link sang Hỏi đáp.
   - Mục tiêu: khối ≤ 900 px trên điện thoại (V3.3 cao 1.394 px).
   - Lý do: giá là câu hỏi lớn nhất trước khi thử, mà hiện phải rời trang mới thấy.
   - Công sức: khoảng 2–3 giờ, cộng chụp duyệt.
6. **Khối riêng tư** cho cả hai trang, dùng đúng 2 thẻ của V3.3 nhưng câu ngắn hơn.
   - Công sức: khoảng 1 giờ.
7. **Viết lại khối Ember trên trang môi giới theo góc nhìn môi giới.**
   - Học ý "Hai trợ lý. Một kết nối." Nháp: *"Khách tìm tới bạn. Khi Ember mở, nhu cầu của người thuê sẽ đến thẳng môi giới có căn hợp."*
   - Công sức: 30 phút.
8. **Gom thẻ tính năng phụ thành 2 nhóm có tiêu đề nhỏ**, như V3.3. Công sức: khoảng 1 giờ.
9. **Trang người thuê: thêm nhãn "Giai đoạn 1/2/3"** cho 6 bước. Công sức: khoảng 30 phút.
10. **Tiêu đề lớn và nút chính: hỏi Khanh chọn**, không tự đổi.
    - (a) Giữ "Chuyển tiếp tin. Daisy lo phần còn lại.", vì nói ngay cách dùng.
    - (b) "Bạn lo chốt khách. Daisy lo việc còn lại.", vì nói lợi ích.
    - Có thể thêm chữ "Trợ lý AI" vào câu phụ ở cả hai phương án.
    - Câu nào hiệu quả hơn: thiếu bằng chứng. Nếu muốn đo, cần đếm lượt bấm nút theo từng bản sau khi mời môi giới.

### Nhóm C: không nên làm
11. **Không chép nguyên câu chữ V3.3.**
    - Câu V3.3 dài hơn 32–77% (đã xác minh) và chung chung hơn: "Khám phá cách Daisy hỗ trợ bạn…", "Toàn cảnh công việc, ngay trong tầm tay".
    - Mất điều cụ thể đang là thế mạnh của bản hiện tại: "tin và màn hình thật", "theo đúng thứ tự".
12. **Không thêm khối lợi ích 4 dòng chữ ngay dưới màn đầu** như V3.3.
    - Khối tốn gần một màn (794 px), nói lại 5 bước, đẩy demo thật xuống.
    - Nếu muốn có tóm tắt, gắn 4 ý đó thành 4 chữ nhỏ ngay trong màn đầu.
13. **Không đổi chân trang sang 3 cột** lúc này. Trang chỉ có 2 trang con và 2 trang pháp lý. Chân trang 3 cột dài thêm khoảng 600 px trên điện thoại mà không thêm thông tin mới ngoài email (đã có ở mục 4).
14. **Không đổi thanh đầu sang nền kem với nút đen.**
    - Thanh này tách khỏi màn đầu cam. Nút đen là màu mực, không phải màu nút của palette `cl`.
    - Chưa có lý do đo được để đổi.

## 4. Đã làm gì để có số liệu trên

- Chụp bằng Playwright Chromium. Mỗi bản chụp hai trang `#moi-gioi` và `#nguoi-thue`, mỗi trang hai khổ 390 và 1280, gồm cả màn đầu và cả trang. Vị trí và chiều cao từng khối đo bằng `getBoundingClientRect`.
- Câu chữ lấy bằng `innerText` từng khối. Số từ đếm theo dấu cách.
- Con số giá, giới hạn, phí đối chiếu với `db/settings.py`, `db/share.py`, `v8/build_legal.py`.
- Script chụp nằm ở thư mục nháp của phiên, không đưa vào repo.

## 5. Khanh chọn (popup 04/12/2026)

Khanh chọn làm cả bốn nhóm:
- Nhóm A làm ngay (mục 1–4).
- Khối giá/gói làm lại (mục 5).
- Riêng tư + Ember + gom tính năng + nhãn giai đoạn (mục 6–9).
- **Đổi tiêu đề lớn sang câu V3.3**: "Bạn lo chốt khách. Daisy lo việc còn lại." và nút "Bắt đầu trên Telegram".

Nhóm C (không nên làm) giữ nguyên, không làm.

Câu chữ mới vẫn cần Khanh duyệt nguyên văn trước khi đăng. Mục 5–9 chụp 390px cho Khanh duyệt trước khi coi là xong.

## 6. Khanh: "duyệt, nhưng coi lại bố cục, có vẻ hơi dài" (04/12)

**Đo (đã xác minh, khổ 390, trang môi giới hiện tại dài 11.546 px ≈ 13,7 màn điện thoại 844 px):**

| Khối | Cao | Trong đó khung điện thoại |
|---|---|---|
| Màn đầu | 855 | (3 ảnh xoè 354) |
| 5 bước | 5.682 (49% trang) | 5 × 692 = 3.460 |
| Việc nhỏ | 1.870 | 766 |
| Số liệu | 1.402 | 710 |
| Ember | 1.369 | 766 |

Khung điện thoại chiếm khoảng 5.700 px, tức một nửa trang. Trang người thuê: 6 bước × 692 px nằm trong 7.242 px.

**Nếu làm đủ 4 nhóm đã duyệt mà không gọn lại** (ước lượng theo chiều cao khối của V3.3): riêng tư 634, giá khoảng 900, hỏi đáp 361, kêu gọi cuối 405. Trang môi giới lên khoảng **13.850 px (+20%)**, khoảng 16,4 màn. Khanh nói đúng: dài.

**Cách gọn lại, xếp theo lợi trên công sức** (số tiết kiệm là ước lượng):

1. **Khối Ember trên trang môi giới bỏ điện thoại**, chỉ giữ chữ và link sang trang người thuê. Giảm khoảng 770 px. Trang người thuê đã có đủ demo Ember.
2. **Riêng tư gộp vào hỏi đáp** thành 2 câu mở/đóng, không đứng thành khối riêng. Giảm khoảng 500 px.
3. **Thu khung điện thoại trên điện thoại từ 692 xuống khoảng 540 px** (8 khung). Giảm khoảng 1.200 px. Cần chụp kiểm chữ trong mock app còn đọc được: chưa kiểm.
4. **Khối giá ≤ 700 px**: hai thẻ, mỗi thẻ 3 dòng, phí 30% một câu.

Làm 1–4: trang khoảng **11.400 px, bằng hoặc ngắn hơn hiện tại** mà vẫn có thêm giá, hỏi đáp và nút cuối trang.

5. (Lớn hơn, tuỳ chọn) **Một điện thoại ghim, chữ 5 bước cuộn qua**: điện thoại đổi màn theo bước đang đọc. Phần 5 bước từ 5.682 còn khoảng 2.200 px, tức giảm thêm khoảng 3.400. Công sức khoảng 1 ngày. Có rủi ro với demo tự chạy, phải chụp duyệt.

Bản máy tính 1280 dài 7.743 px, đã gọn hơn nhiều vì điện thoại đứng cạnh chữ. Các mục trên chủ yếu nhắm khổ điện thoại.

### Khanh chọn cách gọn (popup 04/12)

- **Giữ điện thoại ở khối Ember** trên trang môi giới (không làm mục 1).
- **Riêng tư gộp vào hỏi đáp** (mục 2).
- **Thu khung điện thoại 692 → khoảng 540 px** (mục 3), áp cho các khung không nằm trong phần 5 bước nếu làm mục 5.
- **Khối giá làm gọn hơn nữa, dạng tab** (gợi ý của Khanh):
  - Hai tab "Miễn phí | Premium". Mỗi lúc hiện một gói, tối đa 4 dòng. Giá ghi kèm "/tháng".
  - Phí 30% là một câu dưới tab, kèm link sang Hỏi đáp.
  - Mục tiêu khoảng 450 px trên điện thoại (V3.3 cao 1.394 px).
- **Một điện thoại ghim cho 5 bước** (mục 5), áp cho cả 6 bước ở trang người thuê.
- Các khối mới (hỏi đáp, kêu gọi cuối) làm thật gọn.

**Ước lượng chiều dài trang môi giới khổ 390, chưa đo:** khoảng 8.500 px. Hiện tại là 11.546 px. Nếu thêm đủ khối mà không gọn thì khoảng 13.850 px.

Mọi khối mới và phần 5 bước ghim phải chụp 390px cho Khanh duyệt trước khi coi là xong. Câu chữ mới duyệt nguyên văn.

## 7. Khanh: "có nhiều khoảng trống không cần thiết" (04/12)

**Cách đo (đã xác minh):**
- Quét từng hàng điểm ảnh theo chiều dọc. Hàng nào không có chữ, ảnh, nút hay khung điện thoại là hàng trống.
- Chỉ cộng những dải trống liền nhau từ 40 px trở lên. Đây là mức tối thiểu; khoảng nhỏ hơn 40 px không tính.
- Ảnh 14: dải trống tô đỏ, trang môi giới khổ 390.

| Bản / trang | Khổ 390 | Khổ 1280 |
|---|---|---|
| Hiện tại · môi giới | 1.106 px (9%) | 1.357 px (17%) |
| Hiện tại · người thuê | 913 px (9%) | 1.402 px (20%) |
| V3.3 · môi giới | 2.138 px (13%) | 2.368 px (22%) |
| V3.3 · người thuê | 1.626 px (14%) | 2.049 px (24%) |

**Khoảng trống nằm ở đâu (đã xác minh):**

1. **Khung điện thoại trống lúc mới cuộn tới. Đây là chỗ thấy rõ nhất.**
   - Demo chỉ bắt đầu chạy khi điện thoại vào màn hình, và mất vài giây mới đầy tin.
   - Lúc trang vừa tải xong 1,5 giây, mọi khung điện thoại 692 px đều trống trơn (ảnh 03, 04).
   - Sau khoảng 9 giây khung đầy tin (đã chụp lại kiểm). Người lướt nhanh sẽ thấy các khung trắng lớn.
   - Bảng trên không tính chỗ này, vì khung điện thoại được coi là có nội dung.
2. **Khoảng cách giữa các bước** trong phần 5 bước: 60–70 px trên điện thoại, 85–102 px trên máy tính, lặp khoảng 8 lần.
3. **Lề trên/dưới của khối lớn:**
   - Phần 5 bước: 76/40 px trên điện thoại, 110/60 px trên máy tính.
   - Việc nhỏ: 64/80 px.
   - Số liệu: lề dưới 96 px trên điện thoại, 120 px trên máy tính.
4. **Chân trang**: lề trên 120 px. 59% chiều cao chân trang là khoảng trống.
5. **Khối Ember trang người thuê, khổ máy tính**: 278 / 590 px trống (47%).
6. **Các khối mới của V3.3 trống nhiều nhất:**
   - Lợi ích: 52% chiều cao là khoảng trống.
   - Riêng tư: 42%.
   - Giá: 18%.
   - Khoảng giữa các dòng trong các khối này 59–74 px.

**Đề xuất (một thang khoảng cách chung, giữ token, không phá luật thiết kế):**

- **A. Điện thoại có sẵn màn cuối trước khi demo chạy.**
  - Hiện ngay khung đã đầy tin như ảnh tĩnh. Khi điện thoại vào màn hình mới phát lại từ đầu, hoặc bắt đầu phát sớm hơn khi còn cách khoảng nửa màn.
  - Bỏ được cảm giác khung trắng mà không đổi chiều dài trang.
  - Công sức: khoảng 2–3 giờ. Cần thử cuộn nhanh trên máy thật: chưa kiểm.
- **B. Trần khoảng cách:**
  - Lề khối ≤ 48 px trên điện thoại và ≤ 64 px trên máy tính.
  - Khoảng giữa các bước ≤ 40 px trên điện thoại và ≤ 56 px trên máy tính.
  - Chân trang lề trên 120 → 40 px.
  - Số liệu lề dưới 96 → 48 px.
  - Khoảng giữa các dòng trong khối chữ ≤ 24 px.
  - Ước lượng tiết kiệm (chưa đo sau khi sửa): khoảng 450 px trên điện thoại, khoảng 600 px trên máy tính cho trang môi giới hiện tại.
  - Công sức: khoảng 1 giờ (sửa CSS) + chụp duyệt.
- **C. Các khối mới** (giá dạng tab, hỏi đáp, kêu gọi cuối) dựng theo trần ở mục B ngay từ đầu, không chép khoảng cách của V3.3.

Cộng với mục 6, trang môi giới khổ 390 ước lượng còn khoảng **8.000 px**. Chưa đo, đo lại sau khi dựng.

### Khanh chọn (popup 04/12)
- **Duyệt:** trần khoảng cách (mục B) và khối mới dựng theo trần từ đầu (mục C).
- **Không chọn:** điện thoại hiện sẵn màn cuối trước khi demo chạy (mục A). Giữ demo như hiện tại.

## 8. Đã dựng (04/12) — Khanh duyệt câu chữ nguyên văn

### Khanh đổi ý giữa chừng
- **Bỏ điện thoại ghim.** Khanh: "ko làm điện thoại ghim nữa, phần trống ở dưới điện thoại thì tự co lại theo size màn hình". Các bước giữ nguyên cấu trúc.
- Khoảng dưới điện thoại mỗi bước giờ theo chiều cao màn hình (2,4% chiều cao, trong khoảng 8–20 px mỗi bên).

### Đã làm (trên nhánh Copy Polish đã gộp vào)
- **Đầu trang:** "Bạn lo chốt khách. Daisy lo việc còn lại." + nút "Bắt đầu trên Telegram" (ảnh 15).
- **Tính năng chia nhóm:** "Quản lý nguồn căn" và "Khách và liên môi giới". Điện thoại ở khối này, khối số liệu và khối Ember thu từ 320×692 xuống 252×545 trên điện thoại; máy tính giữ 282×610 (ảnh 16).
- **Khối Ember:** giữ điện thoại, câu mới (ảnh 17).
- **Giá dạng tab** Miễn phí / Premium, dòng phí 30% bên dưới (ảnh 18, 19, 25). Bấm tab đổi đúng gói: đã thử bằng trình duyệt tự động.
- **Hỏi đáp ngắn:**
  - Trang môi giới 5 câu (ảnh 20, 26), trong đó câu riêng tư thay khối riêng tư riêng.
  - Trang người thuê 4 câu (ảnh 23).
  - Câu chữ chép nguyên văn từ trang Hỏi đáp đã duyệt; script dựng tự dừng nếu hai nơi lệch nhau.
- **Kêu gọi cuối trang** (ảnh 21).
- **Nhãn giai đoạn** 1–3 ở trang người thuê (ảnh 22).
- **Email hỗ trợ** ở chân trang (ảnh 24).
- **Trần khoảng cách** theo mục 7B.

### Số đo sau khi dựng (Playwright, đã xác minh)
| | Trước | Sau | Khối mới thêm |
|---|---|---|---|
| Môi giới 390 px | 11.989 | 12.460 | 1.340 (giá 524 + hỏi đáp 487 + kêu gọi 329) |
| Người thuê 390 px | 9.623 | 9.746 | 410 (hỏi đáp) |
| Môi giới 1280 px | 7.798 | 8.711 | 1.331 |
| Người thuê 1280 px | 6.949 | 6.828 | 430 |

- Trần khoảng cách + điện thoại nhỏ lại bớt được khoảng 870 px (môi giới 390), 290 px (người thuê 390), 420 px và 550 px (máy tính). Phần bớt này bù gần hết chiều dài của khối mới.
- **Ước lượng 8.000 px ở mục 7 không đạt.** Ước lượng đó tính cả điện thoại ghim, nay đã bỏ. Không có điện thoại ghim thì 5 điện thoại bước (mỗi cái 692 px) vẫn chiếm khoảng 3.500 px.
- **Khoảng trống:**
  - Điện thoại: 9% → 5% (môi giới), 9% → 3% (người thuê).
  - Máy tính: 17% → 13%, 20% → 14%.
- **Khoảng dưới điện thoại bước:** trước luôn 74 px; nay 32 px ở màn cao 667, 40 px ở màn 844 trở lên.
- **Trên máy tính, chữ bước kế cách điện thoại 236–333 px.** Phần này do bố cục hai cột (chữ đặt cạnh điện thoại), không phải lề. Chưa sửa.
- **Kiểm khác:**
  - Không trùng id ở trang gộp.
  - Không có mã màu ngoài tệp token: script dựng có sẵn bước tự kiểm và đã chạy qua.

### Lưu ý
- Script dựng (`build_v8._gmap`) tự đọc khoá bản đồ Google trong `.env` để ký ảnh bản đồ. Phiên này không mở tệp đó; chỉ chạy script dựng có sẵn.
- **Chưa kiểm:**
  - Telegram thật.
  - Chế độ tối của các khối mới.
  - Bản tiếng Anh của các khối mới.

### Câu chữ mới — Khanh DUYỆT NGUYÊN VĂN (popup 04/12)
| Chỗ | Tiếng Việt | Tiếng Anh |
|---|---|---|
| Nhóm tính năng 1 | Quản lý nguồn căn | Your homes |
| Nhóm tính năng 2 | Khách và liên môi giới | Clients and other agents |
| Ember tiêu đề | Khách tìm tới bạn. | Clients come to you. |
| Ember đoạn | Ember là trợ lý của người thuê. Khi Ember mở, người thuê nói nhu cầu một lần bằng ngôn ngữ của họ, và nhu cầu đó đến thẳng các môi giới có căn phù hợp. | Ember is the renters' assistant. Once it opens, a renter says what they need once, in their own language, and the request goes straight to agents with a matching home. |
| Giá tiêu đề | Bắt đầu miễn phí. Nâng cấp khi cần. | Start free. Upgrade when you need to. |
| Miễn phí | Không giới hạn số tin đăng và số lần gửi khách / Tối đa 10 căn mới mỗi giờ, 500 ảnh mỗi ngày, 5 căn mỗi lần gửi / Bài đăng tiếng Việt và tiếng Anh | No limit on posts or on sending to clients / Up to 10 new homes an hour, 500 photos a day, 5 homes per send / Posts in Vietnamese and English |
| Premium 149.000 ₫/tháng | Báo khi có căn mới hợp khách / Tìm căn bằng câu nói thường / Bài đăng thêm tiếng Trung, Hàn, Nga / Đăng yêu cầu liên môi giới, mẫu tin riêng, 30 căn mới mỗi giờ | Alerts when a new home matches a client / Search in plain words / Posts also in Chinese, Korean, Russian / Cross-agent requests, your own templates, 30 new homes an hour |
| Premium ghi chú | Dùng thử 14 ngày. Trả trước mỗi 30 ngày, không tự gia hạn. | 14-day trial. Paid ahead every 30 days, no auto-renewal. |
| Dòng phí | Khách do TrueNest giới thiệu chốt thuê trong 90 ngày: phí 30% trên hoa hồng, ở mọi gói. Giai đoạn thử nghiệm chưa thu. Chi tiết phí | A client TrueNest introduced who signs within 90 days: a 30% fee on your commission, on every plan. Not charged during the pilot. Fee details |
| Kêu gọi cuối | Bớt việc mỗi ngày. Thêm thời gian chốt khách. / Chỉ cần Telegram, không cài thêm ứng dụng. / Bắt đầu trên Telegram / Hiện dành cho môi giới được mời. | Less busywork. More time to close. / All you need is Telegram. Nothing else to install. / Start on Telegram / Currently for invited agents. |
| Giai đoạn người thuê | Giai đoạn 1 · Chia sẻ nhu cầu / Giai đoạn 2 · Khám phá lựa chọn / Giai đoạn 3 · Đặt lịch và xem nhà | Stage 1 · Share your need / Stage 2 · Explore options / Stage 3 · Book and view |
| Đầu trang (en) | — | You close the deals. Daisy does the rest. / Start on Telegram |

## 9. Khanh: "các phần việc nhỏ nên vuốt ngang thay vì dọc" (04/12)
- **Khanh chọn (popup):** cả hai khối vuốt ngang trên điện thoại.
  - Khối "Daisy còn hỗ trợ": 5 thẻ tính năng và 3 dòng dưới điện thoại.
  - Khối Tổng quan.
  - Máy tính giữ nguyên.
- **Cách làm:**
  - Thẻ rộng 78% khung, thấy mép thẻ kế để biết còn vuốt được; thẻ dừng ngay mép trái.
  - Thẻ tính năng dừng ở mép trái thì được chọn, điện thoại đổi demo theo, trang không bị cuộn. Chạm thẻ vẫn như cũ.
  - Tên nhóm ("Quản lý nguồn căn", "Khách và liên môi giới") nằm phía trên thẻ đầu của nhóm.
  - Khối Tổng quan trang người thuê ("Những điều giúp bạn yên tâm hơn") dùng chung kiểu nên cũng vuốt ngang.
- **Số đo (390×844, Playwright, đã xác minh):**
  - Trang môi giới 12.520 → 11.632 px (−888).
  - Trang người thuê 9.806 → 9.658 px (−148).
  - Máy tính 1280×800 không đổi: 8.771 và 6.888 px.
- **Thử vuốt:** đặt vị trí vuốt tới từng thẻ 1–5, thẻ được chọn và demo khớp đúng 5/5; trang cuộn thêm 0 px.
- **Ảnh:** 27 khối "Daisy còn hỗ trợ", 28 khối Tổng quan môi giới, 29 khối Tổng quan người thuê.
- **Không chạy lại script dựng** (để không đọc `.env`). CSS/JS mới được thay thẳng vào 4 tệp đã dựng: mỗi chỗ thay đúng 1 lần, có kiểm. Kết quả tương đương dựng lại vì chỉ `v8.css` và `v8.js` đổi.
- **Chưa kiểm:** vuốt bằng tay trên máy thật iOS/Android, Telegram thật.

### Khanh: "để full trang, có indicator là được, không cần cắt nửa" (04/12)
- **Đã sửa:**
  - Thẻ rộng hết khung nội dung, không còn lộ mép thẻ kế.
  - Mỗi thẻ là một nấc vuốt.
  - Dưới mỗi dải có chấm chỉ vị trí: chấm đang xem dài hơn và đậm hơn. Màu lấy từ token, chỉ hiện trên điện thoại.
- **Số đo (390×844, Playwright, đã xác minh):**
  - Trang môi giới 11.659 px. Thêm 27 px so với bản lộ mép, do có hàng chấm.
  - Trang người thuê 9.668 px.
  - Máy tính không đổi: 8.771 và 6.888 px.
- **Thử vuốt:** vuốt tới thẻ 1–5 thì thẻ được chọn, demo trên điện thoại và chấm đều khớp 5/5. Trang không cuộn thêm. Trang không bị tràn ngang (rộng đúng 390 px).
- **Sửa lỗi:** chấm của trang đang ẩn từng bật sai thẻ cuối. Nay trang ẩn không bị đo, và khi chuyển trang thì đo lại.
- **Ảnh:**
  - 30: khối "Daisy còn hỗ trợ".
  - 31: Tổng quan người thuê ở chế độ tối.

## 10. Bảng gói đầy đủ — Khanh DUYỆT NGUYÊN VĂN (popup 04/12, nháp lần 2)
Thay các dòng cũ cùng chỗ ở bảng mục 8 (Ember tiêu đề, Miễn phí, Premium, nút kêu gọi). Ảnh 45-*.

| Tiếng Việt | Tiếng Anh |
|---|---|
| Nút kêu gọi: Chat với Daisy | Chat with Daisy |
| Ember tiêu đề: Ember, trợ lý của người thuê. | Ember, the renters' assistant. |
| **Quản lý tin đăng** | **Your listings** |
| Thêm căn bằng cách chuyển tiếp tin, dán bài, hoặc gửi qua nhóm Telegram, Zalo, WhatsApp. Daisy tự đọc giá, vị trí, ảnh | Add homes by forwarding a post, pasting it, or sending it through a Telegram group, Zalo or WhatsApp. Daisy reads the price, location and photos |
| Danh sách căn có bộ lọc, trạng thái còn trống hoặc đã thuê, sửa nhanh | A home list with filters, available or rented status, quick edits |
| Phát hiện căn trùng, chấm điểm tin, nhắc cập nhật tin cũ | Duplicate detection, listing quality score, reminders to refresh old posts |
| Bài đăng soạn sẵn tiếng Việt và tiếng Anh | Ready-made posts in Vietnamese and English |
| Tối đa 10 căn mới mỗi giờ, 500 ảnh mỗi ngày | Up to 10 new homes an hour, 500 photos a day |
| **Khách** | **Clients** |
| Quản lý khách và nhu cầu, gợi ý căn hợp với từng khách | Clients and their needs, matching homes for each client |
| Trang chia sẻ căn chuyên nghiệp: tối đa 5 căn mỗi lần, hiện theo ngôn ngữ của khách (Việt, Anh, Hàn, Trung, Nga), có bảng so sánh, bản đồ, nút gọi và đặt lịch xem | A polished share page: up to 5 homes at a time, in the client's language (Vietnamese, English, Korean, Chinese, Russian), with a comparison table, map, call and booking buttons |
| Báo ngay khi khách đặt lịch xem nhà trên trang chia sẻ | An alert as soon as a client books a viewing on the share page |
| Nhắc theo dõi khách: chưa gửi căn, đã gửi chưa chọn, lâu chưa liên lạc | Follow-up reminders: homes not sent yet, sent but not chosen, no contact for a while |
| **Lịch xem và giao dịch** | **Viewings and deals** |
| Lịch xem nhà, nhắc trước giờ xem, ghi kết quả từng căn | Viewing schedule, reminders before each viewing, an outcome for each home |
| Ghi giao dịch và hoa hồng, Dashboard | Deal and commission log, Dashboard |
| Bản tin việc trong ngày: sáng, trưa, tối | Daily briefings: morning, noon and evening |
| **Liên môi giới** | **Other agents** |
| Thử liên môi giới: 3 lần đăng yêu cầu, 3 lần nhận yêu cầu | Try cross-agent requests: post 3, receive 3 |
| Mọi tính năng của gói Miễn phí, thêm: | Everything in Free, plus: |
| Báo ngay khi có căn mới hợp khách | Alerts when a new home matches a client |
| Tìm căn bằng câu nói thường | Search in plain words |
| Bài đăng thêm tiếng Trung, Hàn, Nga | Posts also in Chinese, Korean, Russian |
| Mẫu tin nhắn gửi khách: mẫu có sẵn và mẫu tự soạn | Message templates for clients: ready-made and your own |
| Liên môi giới không giới hạn: đăng yêu cầu và nhận yêu cầu | Unlimited cross-agent requests, posting and receiving |
| Trang kho căn riêng mang tên bạn | Your own public home list page |
| Tối đa 30 căn mới mỗi giờ | Up to 30 new homes an hour |

- Nguồn chia gói: `db/gate.py` FEATURE_TIER, `db/trial.py` (3+3), `db/settings.py` (10/30 căn mỗi giờ, 500 ảnh), `db/send_rules.py` (5 căn mỗi lần gửi), `webapp/share_text.py` (5 ngôn ngữ trang chia sẻ), `reminders/feat_notify.py` (báo đặt lịch).
- **Chưa kiểm:** Dashboard và ghi kết quả từng căn không khoá gói (chỉ tìm chữ); chế độ thử nghiệm Premium cho mọi MG đang bật/tắt trên staging/bản thật.
- Hỏi đáp và Điều khoản còn câu cũ về gói, chưa sửa.

## 11. Hỏi đáp và Điều khoản khớp bảng gói đã duyệt (04/12 đêm, điều phối chuyển: Khanh duyệt theo đề xuất)
Sửa trong `ui/mock-landing-2026-11-29/v8/build_legal.py`, dựng lại 4 tệp (bản 1 tệp + bản `web/`).

| Chỗ | Câu cũ | Câu mới | Lý do |
|---|---|---|---|
| Điều khoản, mục Gói, Miễn phí | quản lý căn và khách; chọn căn gửi khách; soạn bài đăng tiếng Việt và tiếng Anh. | quản lý tin đăng và khách; gợi ý căn hợp với từng khách; trang chia sẻ căn gửi khách theo ngôn ngữ của khách; lịch xem nhà, ghi giao dịch và hoa hồng; soạn bài đăng tiếng Việt và tiếng Anh; dùng thử liên môi giới 3 lần đăng yêu cầu và 3 lần nhận yêu cầu. | Khớp bảng gói đã duyệt; gợi ý căn, lịch xem, giao dịch là gói Miễn phí (`db/gate.py`); thử liên MG 3+3 (`db/trial.py`) trước không nhắc. |
| Điều khoản, mục Gói, Premium | …đăng yêu cầu liên môi giới, mẫu tin nhắn riêng, giới hạn 30 căn mới mỗi giờ. | …mẫu tin nhắn gửi khách (mẫu có sẵn và mẫu tự soạn), liên môi giới không giới hạn (đăng và nhận yêu cầu), trang kho căn riêng mang tên môi giới, giới hạn 30 căn mới mỗi giờ. | Mẫu tin khoá Premium cả mẫu có sẵn, không chỉ mẫu riêng; liên MG Miễn phí có thử nên Premium là "không giới hạn"; trang kho căn riêng (`s_stock`) là Premium mà trước không nhắc. |
| Hỏi đáp "Gói Miễn phí có những giới hạn nào?" | …Bài đăng tiếng Trung, Hàn, Nga, thông báo…, tìm kiếm…, đăng yêu cầu liên môi giới và mẫu tin nhắn riêng thuộc gói Premium. | …Liên môi giới được dùng thử 3 lần đăng yêu cầu và 3 lần nhận yêu cầu. Bài đăng tiếng Trung, Hàn, Nga, thông báo…, tìm kiếm…, mẫu tin nhắn gửi khách, liên môi giới không giới hạn và trang kho căn riêng thuộc gói Premium. | Cùng lý do hai dòng trên. |
| Hỏi đáp "Gói Premium… có thêm những gì?" | …đăng yêu cầu liên môi giới, mẫu tin nhắn riêng và giới hạn 30 căn mới mỗi giờ. | …mẫu tin nhắn gửi khách (mẫu có sẵn và mẫu tự soạn), liên môi giới không giới hạn (đăng và nhận yêu cầu), trang kho căn riêng mang tên bạn và giới hạn 30 căn mới mỗi giờ. | Cùng lý do; bản tiếng Anh cũ còn ghi sai "posts in 5 languages" (Premium chỉ thêm Trung/Hàn/Nga), nay sửa. |

Bản tiếng Anh đổi song song từng câu (xem diff).
- **Quét cắt chữ:** Điều khoản 0 lỗi ở 360/390/430/1280, sáng/tối, Việt/Anh. Hỏi đáp: máy quét báo 106 chỗ, nhưng bản trước sửa cũng báo 98, đều là câu trả lời đang gập (bị khung ẩn). Mở hết 22 câu trả lời ở 360/390/430/1280 × Việt/Anh: 0 câu tràn khung, trang không tràn ngang.
- Trang landing không đổi (các con số ở bảng gói vẫn khớp Điều khoản, có kiểm tự động trong `landing_extra.py`).
