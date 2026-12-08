# TrueNest — mô tả hệ thống và câu hỏi pháp lý cho luật sư (07/12/2026)

> Không phải tư vấn pháp lý. Tài liệu do Claude tổng hợp để chuẩn bị buổi làm việc với luật sư.
> **Nhãn nguồn:**
> - **[CV]**: đã đọc chính văn. Phần lớn qua bản chép lại luatvietnam.vn hoặc hethongphapluat.com,
>   vì cổng nhà nước chặn tải.
> - **[BÁO]**: chỉ thấy qua báo hoặc bài của công ty luật.
> - **[CHƯA KIỂM]**: chưa ai đọc.

## 1. TrueNest vận hành thế nào

**Chủ thể.**
- Đang thành lập công ty; chưa có mã số thuế.
- Hoạt động tại Đà Nẵng, mảng cho thuê nhà ở và căn hộ.
- Đang chạy thử, chỉ mở cho môi giới được mời. Dự kiến mở chính thức cho nhóm đầu khoảng 17–18/12/2026.

**Môi giới.**
- Dùng tài khoản Telegram của chính họ để nhắn cho trợ lý Daisy (bot và mini app trong Telegram).
  Không tạo tài khoản, mật khẩu hay hồ sơ đăng nhập riêng trên TrueNest.
- Có thể liên kết Zalo hoặc WhatsApp để gửi tin qua đó.
- Gửi tin cho thuê (chữ và ảnh); AI đọc tin thành dữ liệu có cấu trúc.
- Khi dùng dịch vụ, môi giới đồng ý với điều khoản. Trong đó môi giới cho TrueNest dùng thông tin,
  hình ảnh tin cho thuê và thông tin cá nhân của mình để đăng lên kho.

**Kho căn công khai** là kho của TrueNest. **TrueNest chọn căn nào được lên kho**; môi giới không tự đăng.
- Căn được lên kho khi đủ thông tin, đủ ảnh và đạt điểm chất lượng.
- Một căn nhiều môi giới đăng thì chỉ hiện một bản có giá thấp nhất.
- Kho hiện giá, ảnh, thông số, bản đồ mức phường, tên công khai của môi giới.
  Không hiện số điện thoại, số nhà, tên đường.

**Người thuê** dùng trợ lý Ember (Telegram) hoặc xem kho. Ember chưa mở rộng rãi.
1. Người thuê nêu nhu cầu, hoặc bấm "Xin xem" một căn trên kho.
2. Hệ thống tìm căn hợp và báo cho môi giới có căn đó.
3. Hai bên hẹn lịch xem qua hệ thống: người thuê chọn ngày và buổi, môi giới chọn giờ.
4. Số điện thoại người thuê chỉ chuyển cho môi giới sau khi chốt giờ.
5. Người thuê có thể gửi câu hỏi về căn; hệ thống chuyển cho môi giới.

Hợp đồng, tiền cọc, tiền thuê do người thuê, môi giới, chủ nhà tự thoả thuận. TrueNest không là một
bên, không ký gì với chủ nhà hay người thuê, không cầm tiền của họ. Người thuê dùng miễn phí.

**Thu tiền: chỉ từ môi giới, chuyển khoản, chưa có hoá đơn điện tử.**

| Khoản | Cách tính | Trạng thái |
|---|---|---|
| Premium | 149.000 ₫ / 30 ngày, trả trước | Đang có |
| Phí giới thiệu khách | Môi giới chốt hợp đồng thuê với người thuê do hệ thống chuyển tới, trong 90 ngày, thì trả **30% hoa hồng** môi giới nhận được. Khách riêng của môi giới không tính phí | Đã có trong điều khoản, **đang miễn** |
| Căn tài trợ | 5.000 ₫/căn để được ưu tiên đề xuất cho người thuê | **Đang tắt** |

**Dữ liệu cá nhân.**
- **Thu:**
  - Môi giới: tên, số điện thoại, mã Telegram.
  - Khách do môi giới nhập: tên, số điện thoại, nhu cầu.
  - Người thuê: tên, mã Telegram, nhu cầu, số điện thoại nếu gửi.
  - Người đặt lịch trên trang giới thiệu căn: tên, số điện thoại.
- **Máy chủ và cơ sở dữ liệu:** tại Việt Nam (CloudFly).
- **Ra nước ngoài:**
  - Anthropic (AI, Hoa Kỳ). Một luồng đọc tin đăng gửi nguyên văn, có thể chứa số điện thoại;
    sẽ che trước khi mở chính thức.
  - Cloudflare: ảnh căn và bản sao lưu đã mã hoá.
  - Telegram, WhatsApp, Google Maps.
- **Ảnh chứng từ chuyển khoản phí:** chỉ chuyển cho người vận hành qua Telegram, không lưu, không gửi AI.
- **Chế độ Thư ký** (môi giới tự bật): đọc chat giữa môi giới và khách để nhận nhu cầu thuê, giữ 3 ngày.
- **Đồng ý:** môi giới đã có màn đồng ý, lưu phiên bản và thời điểm. Người thuê và người đặt lịch:
  đang làm.

## 2. Câu hỏi cho luật sư

### Nhóm ưu tiên: trả lời trước khi đăng ký ngành nghề công ty và trước khi thu phí giới thiệu

**Câu 1. Phí giới thiệu khách có làm TrueNest thành bên kinh doanh dịch vụ môi giới bất động sản không?**
- Căn cứ, Luật Kinh doanh bất động sản 29/2023/QH15 [CV]:
  - Điều 3 khoản 11: "Môi giới bất động sản là việc làm trung gian cho các bên trong mua bán,
    chuyển nhượng, cho thuê, cho thuê lại, cho thuê mua bất động sản."
  - Điều 62 khoản 1: "Tìm kiếm đối tác đáp ứng các điều kiện của khách hàng để tham gia đàm phán,
    ký kết hợp đồng."
  - Điều 62 khoản 3: "Cung cấp thông tin, hỗ trợ cho các bên trong việc đàm phán, ký kết hợp đồng…"
  - Điều 9 khoản 5: kinh doanh dịch vụ bất động sản phải lập doanh nghiệp.
  - Điều 61: doanh nghiệp môi giới cần ít nhất 1 người có chứng chỉ và phải báo Sở trước khi hoạt động.
- Lập luận của TrueNest:
  - Không có hợp đồng môi giới với chủ nhà hay người thuê, không thu tiền của họ.
  - Chỉ thu của môi giới một khoản phí giới thiệu giữa hai bên kinh doanh.
  - Luật Thương mại 2005 Điều 150 gắn môi giới thương mại với "hợp đồng môi giới" [CV].
- Điểm có thể bị viện dẫn ngược lại:
  - Phí chỉ phát sinh khi hợp đồng thuê được chốt và tính theo phần trăm hoa hồng; giống cách các
    môi giới chia hoa hồng "bên có khách, bên có hàng".
  - Hệ thống tự ghép căn với nhu cầu và hỗ trợ hẹn lịch xem.
- Xin luật sư so ba cách thu, và với mỗi cách thì luồng nào ở mục 1 cần đổi:
  - (a) 30% hoa hồng khi chốt (hiện tại);
  - (b) phí cố định cho mỗi khách được chuyển, không phụ thuộc kết quả;
  - (c) chỉ thu phí phần mềm theo tháng.

**Câu 2.** Nếu câu 1 là "có": nên làm môi giới đúng luật (đăng ký ngành, có người có chứng chỉ, báo
Sở) hay đổi mô hình? Các môi giới tự do dùng TrueNest có vi phạm Điều 61 khoản 2 ("hành nghề trong một
doanh nghiệp") không, và TrueNest có liên đới không?

**Câu 3.** Nếu chọn cách (b), có bị coi là mua bán dữ liệu cá nhân không?
- Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 Điều 7 khoản 6: cấm "Mua, bán dữ liệu cá nhân, trừ
  trường hợp luật có quy định khác".
- Điều 8 khoản 3: phạt tối đa 10 lần khoản thu có được. [CV]

**Câu 4. TrueNest có là "nền tảng thương mại điện tử trung gian" không?**
- Luật Thương mại điện tử 122/2025/QH15, hiệu lực 01/07/2026 [CV]:
  - Điều 3 khoản 4: nền tảng "cho phép tổ chức, cá nhân khác đăng ký tài khoản để thực hiện hoạt
    động giới thiệu, bán hàng hóa hoặc cung ứng dịch vụ … trên chính nền tảng đó".
  - Điều 14 khoản 2: chủ quản phải là pháp nhân và đăng ký trước khi vận hành.
- Nghị định 248/2026/NĐ-CP Điều 25: Bộ Công Thương xác nhận đăng ký. [BÁO]
- Dữ kiện cho luật sư cân:
  - Môi giới không mở tài khoản trên TrueNest, chỉ dùng tài khoản Telegram.
  - TrueNest tự chọn căn lên kho.
  - Không có đặt hàng hay thanh toán giữa các bên trên nền tảng.
- Nếu không phải nền tảng trung gian: kho có phải thông báo như "website/nền tảng kinh doanh trực tiếp"
  (Điều 14 khoản 1) không?

**Câu 5.** Giai đoạn chạy thử (chỉ môi giới được mời, chưa thu phí giới thiệu) đã phải đăng ký hay
xin phép gì chưa?

**Câu 6.** Công ty nên đăng ký mã ngành và mô tả hoạt động thế nào để khớp với cách thu tiền ở mục 1?

**Câu 7.** Có nên gửi công văn hỏi Sở Xây dựng Đà Nẵng về mô hình phí giới thiệu không?
- Chưa tìm được văn bản chính thức hay vụ xử phạt nào về "phí giới thiệu khách thu từ môi giới".
- Các trang tin bất động sản (Muaban, Mogi, batdongsan) thu phí đăng tin trả trước; các bên thu theo
  giao dịch (Rever, Propzy trước đây) tự làm môi giới. [BÁO]

### Quảng cáo và người tiêu dùng

**Câu 8.** Căn tài trợ có là quảng cáo theo Luật Quảng cáo sửa đổi 75/2025/QH15 (hiệu lực 01/01/2026)
không? [BÁO]
- Nếu có: phải gắn dấu hiệu phân biệt (Điều 23 khoản 2a), xác minh người quảng cáo, có đăng ký gì không?
- Nghị định 248/2026 Điều 11 yêu cầu công khai tiêu chí xếp hạng, kể cả "trả tiền để hiển thị".

**Câu 9.** Với người thuê, TrueNest có là "nền tảng số trung gian" theo Luật Bảo vệ quyền lợi người
tiêu dùng 19/2023/QH15 Điều 39 không? Nếu có thì phải có đầu mối, quy chế, xác thực môi giới. [BÁO]

### Dữ liệu cá nhân

**Câu 10.** Gửi dữ liệu sang Anthropic và Cloudflare có bắt buộc lập hồ sơ đánh giá tác động chuyển
dữ liệu ra nước ngoài không?
- Căn cứ: Luật 91/2025 Điều 20; Nghị định 356/2025/NĐ-CP Điều 17–18, nộp Bộ Công an trong 60 ngày
  từ lần chuyển đầu [CV].
- Miễn trừ doanh nghiệp nhỏ (Nghị định 356 Điều 41) không nhắc Điều 20.
- Nếu không lập hồ sơ: phạt 30–50 triệu (Nghị định 330/2026 Điều 56) [BÁO].

**Câu 11.** Ảnh chứng từ chuyển khoản có là dữ liệu nhạy cảm (Nghị định 356 Điều 4 khoản 1 điểm k)
không? Nếu có, TrueNest có mất miễn trừ doanh nghiệp nhỏ (Điều 41) không? [CV]

**Câu 12.** Dữ liệu khách do môi giới nhập, và chat đọc trong chế độ Thư ký: TrueNest là bên kiểm soát,
bên xử lý, hay cùng kiểm soát?

**Câu 13.** Đồng ý bằng nút bấm trong Telegram, có lưu phiên bản, thời điểm, nguyên văn: đã đủ bằng chứng
chưa? Căn cứ: Nghị định 356 [CV]; Nghị định 330/2026 Điều 43, phạt 30–50 triệu nếu thiếu đồng ý [BÁO].

**Câu 14.** Có phải lưu dữ liệu tại Việt Nam, tối thiểu 24 tháng (Luật An ninh mạng 116/2025/QH15,
hiệu lực 01/07/2026; Nghị định 53/2022) không? Có vênh với việc xoá nhật ký sau 7 ngày không? [BÁO]

### AI và thuế

**Câu 15.** Luật Trí tuệ nhân tạo 134/2025/QH15 (hiệu lực 01/03/2026) [BÁO]:
- TrueNest là nhà cung cấp hay bên triển khai?
- Trợ lý thuê nhà thuộc mức rủi ro nào?
- Ngoài việc báo người dùng đang nói chuyện với AI (Điều 11), TrueNest còn phải làm gì?

**Câu 16.** Công ty mới, doanh thu nhỏ: có cần hoá đơn điện tử và kê khai từ khoản thu đầu tiên không?
Có phải khấu trừ thuế thay môi giới (Nghị định 117/2025) không, khi TrueNest không giữ tiền của họ? [BÁO]

## 3. Rủi ro chính (đánh giá sơ bộ của Claude, chưa qua luật sư)

| # | Rủi ro | Mức | Hiện trạng / việc cần làm |
|---|---|---|---|
| 1 | Bị coi là môi giới bất động sản (câu 1–2). Phạt 120–160 triệu nếu làm môi giới không lập đúng doanh nghiệp (Nghị định 339/2026 Điều 73) [BÁO] | **Cao** khi thu phí 30% | Phí đang miễn; giữ miễn tới khi có ý kiến luật sư |
| 2 | Chưa có đồng ý dữ liệu của người thuê (câu 13) | **Cao** | Đang làm; phải xong trước khi mở chính thức |
| 3 | Gửi tin có số điện thoại sang Hoa Kỳ, chưa có hồ sơ chuyển dữ liệu (câu 10) | **Cao–vừa** | Che số trước khi gửi; lập hồ sơ trong 60 ngày từ ngày chạy chính thức |
| 4 | Nền tảng thương mại điện tử trung gian (câu 4) | Vừa | Tuỳ luật sư; có công ty rồi mới đăng ký được |
| 5 | Chưa có quy trình báo sự cố lộ dữ liệu trong 72 giờ. Phạt 40–60 triệu (Nghị định 330 Điều 54) [BÁO] | Vừa | Viết một trang quy trình trước khi mở chính thức |
| 6 | Người thuê chưa được báo đang nói chuyện với AI (câu 15) | Vừa | Thêm một câu vào lời chào |
| 7 | Căn tài trợ không có nhãn (câu 8) | Vừa | Chỉ khi bật |
| 8 | Thu tiền chưa có mã số thuế, hoá đơn (câu 16) | Vừa | Xong khi có công ty |
| 9 | Ảnh chứng từ là dữ liệu nhạy cảm (câu 11) | Vừa | Về lâu dài: đối soát bằng mã chuyển khoản thay ảnh |
| 10 | Lưu dữ liệu trong nước, dữ liệu quan trọng, tin rác, xác thực tài khoản | Thấp | Máy chủ ở Việt Nam; tin chủ động chỉ là tin nghiệp vụ cho môi giới |

## 4. Giới hạn

- Văn bản ban hành 2025–2026 phần lớn chỉ đọc qua bản chép lại hoặc báo, chưa đối chiếu Công báo:
  Nghị định 248, 330, 339/2026, Luật 75, 116, 134/2025.
- Chưa đọc toàn văn Nghị định 330 và 339/2026.
- Bộ Xây dựng đang lấy ý kiến dự thảo sửa Luật Kinh doanh bất động sản năm 2026; dự thảo có thể đổi
  câu trả lời cho câu 1–2.
- Điều khoản sử dụng hiện có mục "Tài khoản" ("Tài khoản TrueNest gắn với tài khoản Telegram của bạn").
  Luật sư nên xem cách gọi này có khớp với mô tả "không mở tài khoản" ở mục 1 không.
