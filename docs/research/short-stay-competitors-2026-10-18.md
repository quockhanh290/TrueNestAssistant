# Đối thủ của mảng thuê ngắn ngày (CTV bán phòng) – phân tích trước khi quyết bắt đầu (18/10/2026)

Ngày đọc các trang: **17/10/2026** (mọi dòng dưới đây, trừ khi ghi khác). Bổ sung cho `docs/research/short-stay-market-2026-10-18.md` (mục 7) và `docs/research/short-stay-segments-2026-10-18.md`.

**Nhãn** (mỗi dòng có một nhãn):
- **[đã xác minh]**: đã mở trang và đọc nội dung ghi ở dòng đó. Lưu ý: công cụ mở trang trả về bản tóm tắt do mô hình nhỏ rút ra từ trang, không phải nguyên văn; chỗ nào con số quan trọng tôi ghi "theo bản tóm tắt".
- **[chỉ thấy trích đoạn]**: chỉ thấy tóm tắt trong kết quả tìm kiếm, chưa mở trang gốc.
- **[không tìm được nguồn]**: đã tìm, không có.

Mọi con số về người dùng, số căn, đánh giá là **bên bán tự công bố hoặc số hiển thị trên cửa hàng ứng dụng**, chưa ai kiểm độc lập. Không có số điện thoại hay tên người trong tài liệu (tên nhà phát triển ứng dụng trên App Store cố ý bỏ).

**Giới hạn lượt này:** không mở được nhóm Facebook/Zalo nào (cần đăng nhập); không mở được trang bảng giá của ezCloud, HiStay đã mở được; chưa mở Google Play; không tìm ra số thành viên nhóm Facebook nào.

---

## 1. Từng đối thủ

### 1.1 HiStay (histay.vn) – phần mềm quản lý cho chủ, có sổ hoa hồng CTV
| Câu hỏi | Kết quả | Nguồn | Nhãn |
|---|---|---|---|
| Khách hàng là ai | Chủ/quản lý homestay, villa, căn hộ, khách sạn, nhà nghỉ. CTV không phải người dùng chính; CTV là một đối tượng chủ quản lý | https://histay.vn/ | đã xác minh |
| Giải quyết vấn đề gì | Quản lý booking (có kiểm trùng, cọc, check-in QR), lịch phòng, thanh toán, dọn phòng, nhân sự, khai báo lưu trú, hóa đơn điện tử, hộp thư mạng xã hội có trợ lý AI, dựng website đặt phòng | https://histay.vn/ | đã xác minh |
| CTV tìm phòng, kiểm lịch, giữ/đặt, nhận tiền | Trang chỉ mô tả "mạng CTV bán phòng": hoa hồng theo dõi từ "chờ cọc" đến "duyệt" đến "chi", tỷ lệ đặt theo thỏa thuận từng CTV, theo dõi chuyển khoản cho CTV. **Không mô tả CTV có cổng riêng để xem phòng trống hay đặt phòng** | https://histay.vn/ | đã xác minh (phần không có: không thấy trên trang) |
| Đồng bộ lịch | Google Calendar và Google Sheets, một hoặc hai chiều, hai chiều có hàng chờ duyệt thay đổi. Không nêu iCal/OTA | https://histay.vn/ | đã xác minh |
| Giá (đủ gói) | Không AI: Miễn phí 0 đ (10 tài khoản nhân viên, 50 booking/tháng); Cơ bản 100.000 đ/tháng hoặc 700.000 đ/năm (30 tài khoản, 300 booking/tháng); Cao cấp 500.000 đ/tháng hoặc 5.000.000 đ/năm (10.000 tài khoản, 10.000 booking/tháng). Có AI: Miễn phí AI 0 đ (5 tài khoản, 50 booking, không đồng bộ Google); Cơ bản AI 150.000 đ/tháng hoặc 1.000.000 đ/năm (30 tài khoản, 300 booking); Cao cấp AI 1.000.000 đ/tháng hoặc 10.000.000 đ/năm (10.000 tài khoản, 1.000 booking). Gói trả phí dùng thử 14 ngày. Bản tóm tắt ghi gói Cơ bản không AI có "1.000 token AI", có thể là sai chép, không dùng | https://histay.vn/bang-gia | đã xác minh (theo bản tóm tắt) |
| Ai giữ tiền khách | Phần mềm chỉ ghi nhận chuyển khoản qua PayOS/SePay (tiền về tài khoản chủ). Không nói nền tảng giữ tiền | https://histay.vn/ | đã xác minh |
| Có ở Đà Nẵng/Hội An không | Trang không nhắc. Địa chỉ duy nhất trên trang: một huyện thuộc tỉnh Phú Thọ | https://histay.vn/ | đã xác minh (không thấy) |
| Tín hiệu sức hút | Số người dùng, số căn, ngày thành lập: trang không nêu. Điểm/đánh giá Google Play: chưa mở | https://histay.vn/ | không tìm được nguồn |
| Nền tảng | Web (cài như ứng dụng web), Android qua Google Play (trang ghi liên kết thử nghiệm nội bộ); iOS không nhắc; liên hệ qua Zalo | https://histay.vn/ | đã xác minh |

### 1.2 Travelviet (sàn) và Travelviet Host (ứng dụng cho chủ)
| Câu hỏi | Kết quả | Nguồn | Nhãn |
|---|---|---|---|
| Khách hàng | Ba phía: chủ khách sạn/homestay (đăng, trả 10% mỗi booking thành công theo gói niêm yết); CTV; khách du lịch (gói Premium) | https://travelviet.net/vn/doi-tac-khach-san-homestay | đã xác minh |
| Vấn đề giải quyết | Sàn kèm hướng dẫn du lịch; chủ có "gói dựng CTV" | cùng trang | đã xác minh |
| CTV tìm phòng, nhận tiền | Danh sách khách sạn/homestay đối tác công khai; khuyên chọn chủ ở cùng tỉnh. **Các bước đặt không mô tả.** Hoa hồng phòng = đúng mức đã ký với chủ, Travelviet chuyển đủ cho CTV; trả **cuối tháng**; CTV tạo mã giảm giá cho khách. Giới thiệu chủ: 100 nghìn đến 3 triệu theo gói chủ ký. Viết đánh giá: 10–50 nghìn mỗi bài | https://travelviet.net/vn/ctv-khach-san-homestay-tour-du-lich | đã xác minh |
| Đồng bộ lịch | Trang sàn không mô tả. Ứng dụng Travelviet Host có "Lịch lấp đầy" xem ngày còn/hết, khóa/mở phòng theo ngày hoặc khoảng ngày. Không nhắc iCal/OTA | https://apps.apple.com/us/app/-/id6754507339 | đã xác minh |
| Giá | Đăng danh sách 0 đ nhưng 10% mỗi booking thành công; gói CTV cho chủ (thu một lần): 50 CTV 3.000.000 đ; 100 CTV 5.000.000 đ; không giới hạn 10.000.000 đ; website khách sạn từ 1.000.000 đ; Premium người dùng 15.000 đ/ngày, 50.000 đ/tuần, 150.000 đ/tháng (CTV nhận 50% doanh thu Premium do mình giới thiệu) | https://travelviet.net/vn/doi-tac-khach-san-homestay ; https://travelviet.net/vn/ctv-khach-san-homestay-tour-du-lich | đã xác minh |
| Ai giữ tiền khách | Trang không nêu | cùng trang | đã xác minh (không nêu) |
| Đà Nẵng | "Đà Nẵng" chỉ là một lựa chọn trong ô khu vực của biểu mẫu đăng ký. Không thấy chủ hay căn nào ở Đà Nẵng/Hội An | cùng trang | đã xác minh (không thấy) |
| Sức hút | Ứng dụng Travelviet Host (iOS, miễn phí): **chưa đủ đánh giá để hiện điểm**; bản 1.0 ngày 11/04/2025 (thứ tự ngày/tháng mơ hồ), bản 1.0.3 ngày 12/07/2025. Ứng dụng người dùng "Travelviet - Your Travel Guide": 0 đánh giá; 24 phiên bản từ 1.3.4 (27/12/2023) đến 1.7.2 (20/4, không ghi năm). Chân trang: sao chép bản quyền 2022, số đăng ký kinh doanh cấp lần đầu 05/11/2025. Số CTV, số chủ: không nêu | https://apps.apple.com/us/app/-/id6754507339 ; https://apps.apple.com/us/app/-/id6446904064 | đã xác minh |
| Nền tảng | Web, iOS, Android (sàn); Host chỉ thấy iOS | trang sàn; kết quả tìm kiếm | Host Android: không tìm được nguồn |

### 1.3 Atravel (atravel.vn) – đại lý CTV, CTV ứng tiền
| Câu hỏi | Kết quả | Nguồn | Nhãn |
|---|---|---|---|
| Khách hàng | CTV (người bán); căn do Atravel nắm. Chủ nhà không phải người dùng được nói tới | https://atravel.vn/tro-thanh-ctv-atravel | đã xác minh |
| Quy trình CTV | Đăng nhập, chọn căn, xem **lịch check-in của căn**, nhập thông tin khách và ngày, hệ thống tính số tiền sau chiết khấu, CTV **chuyển khoản số đó rồi tải biên lai lên**, Atravel xác nhận qua email cho CTV và khách. Hoa hồng "lên đến 30%" (quảng cáo), không nêu hạn chi | cùng trang | đã xác minh |
| Đồng bộ lịch | Không mô tả | cùng trang | đã xác minh (không nêu) |
| Giá | Không thu phí đăng ký/dịch vụ CTV (trang không nhắc phí) | cùng trang | đã xác minh |
| Ai giữ tiền khách | **Atravel** (CTV chuyển tiền cho Atravel trước, giữ phần chênh) | cùng trang | đã xác minh |
| Đà Nẵng | Không. Khu vực liệt kê: Sóc Sơn, Đại Lải, Ecopark, Hòa Bình, Ba Vì, Tam Đảo, Hạ Long, Thạch Thất, Sơn Tây | cùng trang | đã xác minh |
| Sức hút | Dòng chữ chờ tải của ô tìm kiếm ghi "640 homestay" (suy ra khoảng 640 căn; tự công bố, không phải số liệu công bố rõ ràng). Số CTV: không nêu | cùng trang | đã xác minh (suy luận từ dòng chữ giao diện) |
| Nền tảng | Web; liên hệ Zalo, Messenger | cùng trang | đã xác minh |

### 1.4 Airagent / Autic (airagent.vn, autic.vn) – hệ thống đặt phòng B2B cho đại lý
| Câu hỏi | Kết quả | Nguồn | Nhãn |
|---|---|---|---|
| Khách hàng | CTV/đại lý (người bán); trang quảng bá của Autic, không có phần cho chủ | https://autic.vn/lam-ctv-booking-homestay/ | đã xác minh |
| Quy trình CTV | CTV tự tìm khách trên Facebook, Zalo, Instagram, Threads, TikTok, gửi 2–3 lựa chọn; nhập thông tin khách và ngày, hệ thống tính tổng và phần chiết khấu của CTV, **phát mã đặt sau khi thanh toán xong**; hoa hồng vào **ví đại lý sau khi khách trả phòng**, rút về ngân hàng. Hoa hồng 5–15% giá trị đơn hoặc số tiền cố định mỗi đêm. Trang nói có kiểm phòng trống thời gian thực và giữ phòng (không mô tả cách làm) | cùng trang | đã xác minh |
| Đồng bộ lịch | Chỉ "kiểm phòng thời gian thực"; đồng bộ lịch với chủ: không mô tả | cùng trang | đã xác minh (không nêu) |
| Giá cho chủ | Không có trên trang | cùng trang | không tìm được nguồn |
| Ai giữ tiền khách | Trang không nói rõ; cơ chế "mã đặt sau khi thanh toán" và "ví đại lý" cho thấy hệ thống nhận thanh toán, nhưng đây là suy luận, chưa kiểm | cùng trang | đã xác minh (không nêu); suy luận |
| Đà Nẵng | Không nhắc; điểm đến nêu: Đà Lạt, Phú Quốc, Sapa | cùng trang | đã xác minh (không thấy) |
| Sức hút | "Hàng nghìn" căn và "hàng nghìn" đối tác (chung chung); tên thương hiệu khách sạn lớn được nêu là đối tác của Autic. Không có số cụ thể, không có xếp hạng ứng dụng | cùng trang | đã xác minh (chỉ lời quảng cáo) |
| Nền tảng | Web; liên hệ Messenger, Zalo | cùng trang | đã xác minh |

### 1.5 Hethongvilla (hethongvilla.com) – lịch tổng villa cho CTV
| Câu hỏi | Kết quả | Nguồn | Nhãn |
|---|---|---|---|
| Khách hàng | CTV bán villa/homestay. Đăng nhập bằng Google | https://hethongvilla.com | đã xác minh (theo bản tóm tắt) |
| Quy trình CTV | Lọc theo khu vực, loại, tiện ích (sát biển, hồ bơi, nướng, lẩu); **lịch tháng ngày trống/đã đặt**, trang chi tiết căn, đăng ký nhận thông báo. **Cách giữ/đặt không mô tả**; có đường dây nóng và Zalo | cùng trang | đã xác minh |
| Đồng bộ lịch | Ghi "cập nhật thời gian thực"; nguồn cập nhật (chủ tự nhập, iCal...) không nêu | cùng trang | đã xác minh (không nêu nguồn) |
| Giá | Không có bảng giá dịch vụ. Hiển thị giá đêm theo thứ (ví dụ một villa 2,8 triệu đầu tuần, 3,2 triệu thứ sáu và Chủ nhật, 3,8 triệu thứ bảy) | cùng trang | đã xác minh |
| Ai giữ tiền khách | Không nêu | cùng trang | đã xác minh (không nêu) |
| Đà Nẵng | Không. Khu vực: Sóc Sơn, Ba Vì, Hòa Bình, Tam Đảo, Thạch Thất, Quốc Oai, Flamingo, Venus | cùng trang | đã xác minh |
| Sức hút | **9 căn** đang quản lý (theo trang). Tìm kiếm không ra bài viết hay xếp hạng nào nhắc tên này | cùng trang; tìm kiếm 17/10/2026 | đã xác minh (9 căn); sức hút ngoài trang: không tìm được nguồn |
| Nền tảng | Web; điện thoại, Zalo | cùng trang | đã xác minh |

**Ý nghĩa:** đây là sản phẩm gần nhất với "lịch tổng cho CTV", nhưng rất nhỏ (9 căn) và tập trung phía Bắc. Chứng tỏ ý tưởng đã có người làm, chưa chứng tỏ có người dùng.

### 1.6 DLD Partner (ứng dụng iOS, DAYLADAU JSC)
| Câu hỏi | Kết quả | Nguồn | Nhãn |
|---|---|---|---|
| Khách hàng | Chủ homestay/căn hộ dịch vụ/villa. Phiên bản 2.5.0 thêm quản lý đồng chủ | https://apps.apple.com/vn/app/id1577359005 | đã xác minh |
| CTV | **Không thấy tính năng CTV** | cùng trang; kết quả tìm kiếm | đã xác minh (không thấy) |
| Đồng bộ lịch | Đồng bộ tự động, miễn phí với Airbnb, Booking.com và kênh bán riêng (Facebook, TikTok); lịch sử bản 1.0.3 (10/08/2021) thêm iCal; bản 2.30 (11/12/2024) cải thiện đồng bộ lịch Airbnb | cùng trang | đã xác minh |
| Giá | Miễn phí, trang không có mua trong ứng dụng | cùng trang | đã xác minh |
| Ai giữ tiền khách | Không liên quan (phần mềm quản lý) | | |
| Đà Nẵng | Không nhắc | cùng trang | đã xác minh (không thấy) |
| Sức hút | **3,9/5 từ 7 lượt** (một kết quả tìm kiếm khác từng ghi 3,3/5 từ 3 lượt, tức số thay đổi theo thời điểm); bản 1.0 ngày 22/07/2021; quảng cáo "1.000.000+ khách trẻ" tự công bố; hai đánh giá khen, hai chê (nhiều lỗi, mã giảm giá tự áp) | cùng trang; kết quả tìm kiếm | đã xác minh |
| Nền tảng | iPhone, iPad, Mac (iOS 16.4 trở lên); Android: không thấy | cùng trang | đã xác minh |

### 1.7 ezCloud / ezCms (ezcloud.vn) – hệ thống quản lý khách sạn, quản lý kênh bán
| Câu hỏi | Kết quả | Nguồn | Nhãn |
|---|---|---|---|
| Khách hàng | Khách sạn, resort, homestay, hostel; ezCloudhotel nhắm chuỗi nhỏ và homestay; ezCms thuộc nhóm "phân phối và doanh thu" cùng ezCmt, OneInventory, ezRms | https://ezcloud.vn | đã xác minh |
| CTV | Trang chủ có mục "Cộng tác viên – Affiliate" (đăng ký làm CTV giới thiệu **phần mềm**, không phải CTV bán phòng); không có chi tiết hoa hồng | https://ezcloud.vn | đã xác minh |
| Đồng bộ lịch | Là sản phẩm quản lý kênh bán (channel manager); có tích hợp PriceLabs và eRevMax được nêu ở tin bên thứ ba | https://hello.pricelabs.co/integrations/ezcloud/ ; https://hospitalitytech.com/erevmax-completes-integration-vietnamese-pms-ezcloud | chỉ thấy trích đoạn |
| Giá | Trang không có giá; dẫn tới trang "Bảng giá" riêng chưa mở được; dùng thử 7 ngày | https://ezcloud.vn | không tìm được nguồn (giá) |
| Đà Nẵng | Trang chủ không nêu khách hàng nào ở Đà Nẵng | https://ezcloud.vn | đã xác minh (không thấy) |
| Sức hút | Trang tự công bố "9.000+ khách hàng", 80 tỉnh thành, 5 nước; một nguồn bên thứ ba ghi "3.000 khách sạn" ở 5 nước (**hai con số mâu thuẫn, chưa phân xử**); nền tảng ra mắt 12/2020 theo tin của một cơ quan tỉnh Bà Rịa – Vũng Tàu | https://ezcloud.vn ; https://bavutex.baria-vungtau.gov.vn/public/index.php/tin-tuc/ra-mat-nen-tang-quan-tri-va-kinh-doanh-du-lich-ezcloud.html | số 9.000: đã xác minh (tự công bố); 3.000 và ngày 12/2020: chỉ thấy trích đoạn |
| Nền tảng | Web | | chỉ thấy trích đoạn |

### 1.8 Violet Sapa (violetsapa.com) – CTV của một cụm homestay
| Câu hỏi | Kết quả | Nguồn | Nhãn |
|---|---|---|---|
| Khách hàng | Một cụm homestay Sa Pa (chủ không nêu tên); CTV là người bán | https://violetsapa.com/vi/tuyen-dung | đã xác minh |
| Quy trình | CTV hỏi khách ngày, số người, sở thích rồi gợi ý phòng; làm 5 bài học và bài kiểm tra (đúng ít nhất 8/10); nhiệm vụ đầu: đăng bài giới thiệu và bình luận ở 3 bài khác. Hoa hồng 6 bậc, 5–15% (các bậc ghi ở `short-stay-market-2026-10-18.md` dòng 1.1); chủ duyệt sau khi khách ở xong, chuyển khoản vào ngân hàng CTV; không thu phí | cùng trang | đã xác minh |
| Lịch/giữ phòng | Không mô tả | cùng trang | đã xác minh (không nêu) |
| Đà Nẵng | Không, chỉ Sa Pa | cùng trang | đã xác minh |
| Sức hút | Số homestay, số CTV: không nêu | cùng trang | không tìm được nguồn |
| Nền tảng | Web; Zalo, đường dây nóng | cùng trang | đã xác minh |

**Ý nghĩa:** đây không phải sản phẩm cạnh tranh mà là **mẫu vận hành**: một chủ tự dựng chương trình CTV bằng trang web và chuyển khoản tay. Cho thấy chủ nhỏ sẵn sàng tự làm (xem mục 4).

### 1.9 Bổ sung: các sản phẩm khác tìm thấy
| Tên | Điều đọc được | Nguồn | Nhãn |
|---|---|---|---|
| GoHost (quản lý khách sạn/homestay vừa và nhỏ, ứng dụng iPhone) | Nói kết nối Booking.com, Airbnb, Agoda, Traveloka, Expedia, Trip.com, đồng bộ lịch và giá; website đặt trực tiếp. **Không thấy CTV, không thấy giá, không thấy Đà Nẵng** | https://apps.apple.com/app/id6733223438 (qua kết quả tìm kiếm); https://docs.gohost.vn/ (mở được, nhưng trang mở ra chỉ nói về website đặt trực tiếp) | chỉ thấy trích đoạn (tính năng); đã xác minh (trang docs không có giá, không có CTV) |
| SHOTEL (quản lý nhà nghỉ/khách sạn/homestay) | Có đặt phòng, kho, thu chi; không thấy CTV | https://apps.apple.com/vn/app/shotel-qu%E1%BA%A3n-l%C3%BD-kh%C3%A1ch-s%E1%BA%A1n/id1444842070 | chỉ thấy trích đoạn |
| ABOGO (hệ thống villa resort ở Ngũ Hành Sơn, Đà Nẵng) | Tự mô tả "hệ thống booking đặt phòng villa resort"; vận hành nhiều villa ven biển ở Ngũ Hành Sơn, đồng thời bán qua OTA (Agoda, Booking, Traveloka, Luxstay...). **Là một chủ/nhà vận hành lớn ở Đà Nẵng, không phải phần mềm cho CTV**; trang đặt phòng riêng của họ không tìm ra, không rõ có chương trình CTV | https://hub.docker.com/u/abogovillascom ; https://mia.vn/cam-nang-du-lich/abogo-resort-villas-luxury-da-nang-chuoi-biet-thu-nghi-duong-ben-bo-bien-xanh-6488 (kết quả tìm kiếm) | chỉ thấy trích đoạn |
| Homestay Đà Nẵng (homestaydanang.com.vn), Đi Đi Ngay Travel | Trang giới thiệu/đại lý đặt phòng tại Đà Nẵng; không rõ có CTV hay không | kết quả tìm kiếm 17/10/2026 | chỉ thấy trích đoạn |
| Mytour, iVIVU, Luxstay, Gotadi | Chưa mở trang nào của họ | | không tìm được nguồn |
| Bot Telegram hoặc Zalo mini app bán phòng cho CTV | Tìm bằng tiếng Việt và tiếng Anh, **không ra sản phẩm nào**. Chỉ có ví dụ chung: ZaloPay – Luxstay thanh toán homestay, mini app đặt xe của Be (không phải CTV) | kết quả tìm kiếm 17/10/2026; https://baophapluat.vn/zalopay-bat-tay-luxstay-trien-khai-dich-vu-dat-va-thanh-toan-homestay-post321303.html | chỉ thấy trích đoạn; "không có": một lần tìm, không phải khảo sát đủ |
| Nhóm Facebook/Zalo CTV villa Đà Nẵng, số thành viên | Không mở được nhóm; tìm ra tin tuyển CTV nhưng không ra tên nhóm hay số thành viên | kết quả tìm kiếm 17/10/2026 | không tìm được nguồn |

---

## 2. Bảng so sánh

Ô trống "–" nghĩa là không có trên trang đã đọc (không khẳng định sản phẩm không có).

| | HiStay | Travelviet + Host | Atravel | Airagent/Autic | Hethongvilla | DLD Partner | ezCloud | Violet Sapa |
|---|---|---|---|---|---|---|---|---|
| Người dùng chính | Chủ | Chủ, CTV, khách | CTV | CTV | CTV | Chủ | Khách sạn/chủ | CTV của một chủ |
| CTV xem phòng trống | – | Danh sách đối tác; lịch ở app chủ | Có (lịch check-in) | Nói có (thời gian thực) | Có (lịch tháng) | – | – | – |
| CTV giữ/đặt trong hệ thống | – | Không mô tả | Có (nhập đơn, tải biên lai) | Có (mã đặt) | Không mô tả | – | – | – (đặt ngoài) |
| Sổ hoa hồng CTV | Có | Có | Chiết khấu tại chỗ | Ví đại lý | – | – | – | Theo bậc, thủ công |
| Đồng bộ lịch | Google | – | – | – | "thời gian thực", không rõ nguồn | Airbnb, Booking, iCal | Channel manager | – |
| Ai giữ tiền khách | Chủ | Không nêu | Atravel | Không nêu (suy luận: hệ thống) | Không nêu | Không liên quan | Không liên quan | Chủ |
| Giá cho chủ | 0 – 1.000.000 đ/tháng | 10% booking; gói CTV 3–10 triệu một lần | Không phí CTV | Không có trên trang | – | Miễn phí | Không rõ | Không phí |
| Có Đà Nẵng/Hội An | Không thấy | Không thấy | Không | Không | Không | Không thấy | Không thấy | Không |
| Sức hút (tự công bố) | Không nêu | App chưa đủ đánh giá | ~640 căn | "hàng nghìn" | 9 căn | 3,9/5 (7 lượt) | 9.000+ khách (một nguồn khác 3.000) | không nêu |
| Nền tảng | Web, Android | Web, iOS, Android | Web | Web | Web | iOS | Web | Web |

**Mẫu hình đã xác minh:** trong 8 sản phẩm đã mở, **không cái nào** có người bán/chủ ở Đà Nẵng hay Hội An hiện trên trang (xem từng dòng); tập trung phía Bắc (Sóc Sơn, Ba Vì, Hòa Bình, Sa Pa...). Đây là điều **chưa tìm thấy**, không phải bằng chứng họ không có khách ở Đà Nẵng (nhiều trang không có danh sách công khai).

---

## 3. Khoảng trống: không ai làm (trong những gì đã đọc)

Mỗi dòng là "chưa thấy trên trang đã mở", không phải "không ai làm".

1. **Ghép yêu cầu của một khách với phòng của nhiều chủ.** Các hệ thống CTV đã thấy (Atravel, Autic, Hethongvilla) cho CTV **tự lọc và tự chọn**. Chưa thấy luồng "CTV dán yêu cầu khách (ngày, số người, ngân sách, hồ bơi...) rồi hệ thống đề xuất căn khớp" hay "chủ trả lời Còn/Hết theo yêu cầu". Nhãn: không thấy trên trang; chưa kiểm sâu bên trong ứng dụng đã đăng nhập.
2. **Mạng môi giới đã có sẵn trong nhóm chat.** Tất cả sản phẩm trên dựng cộng đồng CTV mới từ đầu (đăng ký, bài học, mã giới thiệu). Không sản phẩm nào nói đón môi giới hiện có trong nhóm Zalo/Telegram. Nhưng tôi **không đo được** quy mô nhóm môi giới Đà Nẵng nào (không mở được nhóm).
3. **Luồng trong Telegram.** Một lần tìm tiếng Việt và tiếng Anh không ra bot Telegram nào bán phòng. Tất cả dùng web, ứng dụng, Zalo, Messenger. (Trong khi CTV ở Việt Nam bán chủ yếu qua Zalo/Facebook, theo chính các trang Autic và Violet Sapa: xem 1.4, 1.8. Điều này vừa là khoảng trống vừa là **dấu hỏi lớn**: người dùng của họ ở Zalo, không ở Telegram.)
4. **Thuê dài hạn và ngắn hạn trong một chỗ.** Mọi sản phẩm đã mở chỉ lo ngắn ngày. Chưa thấy cái nào nối môi giới nhà thuê dài hạn với CTV nghỉ dưỡng. Nhãn: không thấy trên trang.
5. **Đà Nẵng/Hội An.** Không sản phẩm nào cho thấy chủ hay căn ở đây (mục 2).
6. **Không giữ tiền khách mà vẫn có đặt chỗ có xác nhận.** Atravel nhận tiền; Autic nhiều khả năng nhận; Violet Sapa, HiStay, Travelviet (không nêu) để tiền về chủ hoặc không nói. Chỗ trống thật sự nằm ở "CTV bán, tiền khách về thẳng chủ, có sổ hoa hồng và xác nhận hai bên" – gần với cách HiStay và Violet Sapa nhưng chưa có sản phẩm nào gom cả CTV lẫn chủ lẫn lịch.

---

## 4. Chi phí chuyển đổi thực sự của một chủ đã dùng sản phẩm khác

Suy luận từ những gì đã đọc; chưa phỏng vấn chủ nào.

| Chủ đang dùng | Phải bỏ gì nếu đổi | Chi phí chuyển | Nhãn |
|---|---|---|---|
| Không dùng gì (Zalo + sổ + lịch giấy) | Không bỏ gì | Gần 0; TrueNest thêm việc đáng kể nếu chủ phải nhập lịch | suy luận; tỷ lệ chủ không dùng gì: không tìm được nguồn |
| HiStay (gói miễn phí hoặc đến 1 triệu/tháng) | Lịch phòng, booking, sổ hoa hồng, cọc | Nhập lại lịch và CTV; TrueNest không cần thay HiStay mà có thể chỉ **thêm** kênh nhận khách. Điều kiện: TrueNest phải đọc được Google Calendar/Sheets (HiStay đồng bộ hai chiều với hai thứ này). Chưa kiểm khả thi | đã xác minh (HiStay có Google sync); khả thi nối: chưa kiểm |
| DLD Partner / PMS có iCal | Lịch đã đồng bộ Airbnb/Booking | Nếu TrueNest không nhận iCal, chủ phải cập nhật hai nơi → tăng nguy cơ đặt trùng. Ở mục 4.1 của `short-stay-market` iCal Airbnb nhập mỗi 3 giờ nên không loại trùng hoàn toàn | đã xác minh (DLD có iCal) |
| Travelviet (đã mua gói CTV 3–10 triệu một lần) | Mạng CTV đã mua | Chi phí chìm; chủ ít có lý do bỏ, trừ khi CTV của chủ thực sự nằm ở nhóm chat khác | đã xác minh (giá gói); hành vi chủ: suy luận |
| ezCloud (khách sạn) | PMS toàn bộ | Rất cao, nhưng TrueNest không cần thay thế nó, chỉ cần không đòi nhập đôi | suy luận |
| Chủ tự dựng như Violet Sapa | Trang và bài học đã làm | Thấp để thêm kênh, cao để bỏ | suy luận |

Kết luận có điều kiện: chi phí chuyển đổi **thấp nếu TrueNest là kênh thêm** (không thay phần mềm của chủ) và **cao nếu đòi chủ nhập lịch hai nơi**. Điều này đẩy Q3 trong `short-stay-segments` (ai là chủ lịch) về hướng "đọc lịch từ nơi chủ đã có hoặc chấp nhận trạng thái Còn/Hết bấm tay". Chưa kiểm có bao nhiêu chủ ở Đà Nẵng dùng gì (xem `short-stay-market` mục 4.4: không có số liệu).

---

## 5. Mối đe dọa: điều gì làm TrueNest vô nghĩa

| # | Mối đe dọa | Bằng chứng hiện có | Nhãn |
|---|---|---|---|
| T1 | Một sản phẩm đã có CTV + lịch + hoa hồng + đặt chỗ (kiểu Autic, Atravel, HiStay) mở sang Đà Nẵng và có chủ ở đây | Họ đã có đủ các mảnh ở phía Bắc; HiStay có giá thấp (miễn phí đến 1 triệu/tháng) và có AI; HiStay và Travelviet có ứng dụng/web đang cập nhật. Không thấy chủ ở Đà Nẵng cho đến nay | đã xác minh (các mảnh); khả năng họ mở sang Đà Nẵng: không có bằng chứng |
| T2 | Môi giới/CTV Đà Nẵng đã làm tốt trong nhóm Zalo/Facebook, không có nhu cầu công cụ | Không đo được: không mở được nhóm nào | không tìm được nguồn |
| T3 | CTV dùng Zalo, không dùng Telegram; rào cản khi bắt họ chuyển | Các trang CTV đã đọc đều dùng Zalo, Facebook, Messenger làm kênh liên hệ; số người dùng Telegram trong nghề này ở Việt Nam: không tìm được nguồn | đã xác minh (kênh họ dùng); tỷ lệ Telegram: không tìm được nguồn |
| T4 | Chủ lớn (như ABOGO) bán thẳng qua OTA và đội riêng, không cần CTV | ABOGO nhiều villa Ngũ Hành Sơn, bán qua nhiều OTA; có chương trình CTV hay không: chưa thấy | chỉ thấy trích đoạn |
| T5 | OTA (Booking, Airbnb, Agoda) đã đủ cho chủ, CTV chỉ là tầng mỏng với hoa hồng 5–15% | Hoa hồng CTV công bố 5–15% (`short-stay-market` mục 1); phí sàn 20% trên hoa hồng 10% là 2% tiền phòng – chưa ai kiểm có đủ nuôi sản phẩm | đã xác minh (tiền đề); kết luận: suy luận |
| T6 | Quy định hoặc nền tảng chặn: không phải đối thủ nhưng có thể làm dự án vô nghĩa | Luật thông báo lưu trú và điều kiện kinh doanh (xem `short-stay-market` mục 6) | không đánh giá lại ở đây |

---

## 6. Hệ quả cho quyết định bắt đầu

Không quyết thay chủ dự án. Mỗi lựa chọn kèm bằng chứng ủng hộ, bằng chứng chống, và điều chưa biết.

### Lựa chọn A – Chạy thử không code (giai đoạn 0)
- **Ủng hộ:**
  - Không có số đo nào về nhu cầu thật ở Đà Nẵng (T2, mục 3 điểm 2). Thử không code là cách duy nhất đo được: tần suất đặt trùng, thời gian chủ trả lời, hoa hồng thật, chủ dùng công cụ gì.
  - Đã có sản phẩm tương tự chạy ở phía Bắc nhưng chưa sản phẩm nào ở Đà Nẵng (mục 2), nên thử nhỏ là cách rẻ để biết khoảng trống này là cơ hội hay là không có cầu.
  - Chi phí chuyển đổi cao nếu đòi nhập đôi (mục 4): thử không code cho thấy chủ chịu nhập bao nhiêu.
- **Chống:** CTV có thể không muốn rời Zalo (T3); thử mà đo sai nhóm (người sẵn lòng tham gia thử thường không đại diện).
- **Chưa biết:** có bao nhiêu chủ và CTV ở Đà Nẵng chịu tham gia; điều này chỉ trả lời được bằng phỏng vấn.

### Lựa chọn B – Dựng giai đoạn 1 (một loại chỗ ở, một khu, lịch nhập tay)
- **Ủng hộ:**
  - Khoảng trống 3 và 4 (Telegram, dài hạn cộng ngắn hạn) là thật theo những gì đã đọc, và hệ thống hiện có sẵn mạng môi giới dài hạn trong Telegram (nhận xét ở `short-stay-market` mục 7).
  - Giá đối thủ thấp (HiStay có gói miễn phí) cho thấy phần mềm quản lý đơn thuần khó thu tiền; lợi thế của TrueNest chỉ có thể là mạng và ghép khách, tức phải dựng mới biết.
- **Chống:**
  - Không có dữ liệu cầu (T2).
  - Chưa rõ CTV có chịu dùng Telegram (T3).
  - Đối thủ có nhiều mảnh đã dựng: Atravel có luồng đặt, Hethongvilla có lịch tổng; dựng giai đoạn 1 có nguy cơ trùng với họ nếu họ mở sang Đà Nẵng (T1).
- **Chưa biết:** mức phí sàn chấp nhận được (T5); khả năng đọc lịch từ Google (HiStay) hoặc iCal.

### Lựa chọn C – Giữ nguyên, chưa làm
- **Ủng hộ:**
  - Không có sản phẩm nào cho thấy thành công rõ ở Đà Nẵng: sức hút các đối thủ đều nhỏ hoặc không công bố (9 căn; ~640 căn; 7 lượt đánh giá; app chưa đủ đánh giá; "hàng nghìn" không số). Không có bằng chứng thị trường này có người trả tiền cho công cụ.
  - Hoa hồng thấp (5–15%) và phí sàn trên hoa hồng ra con số nhỏ (T5).
  - Mảng hiện tại (thuê dài hạn) còn việc cần làm (xem các quyết định đang mở trong memory).
- **Chống:**
  - Chi phí thử không code thấp (A) so với giá trị biết câu trả lời.
  - Nếu một đối thủ mở sang Đà Nẵng (T1), chỗ trống hiện tại biến mất; nhưng không có bằng chứng họ định làm vậy.
- **Chưa biết:** áp lực cơ hội: chưa đo mất bao nhiêu nếu chờ.

**Điều tôi không kết luận được từ nghiên cứu web:** nhu cầu thật của môi giới và chủ Đà Nẵng. Cả ba lựa chọn đều phụ thuộc vào đúng câu hỏi này, mà nguồn mở không trả lời. Lựa chọn A là lựa chọn duy nhất tạo ra dữ liệu để trả lời; B và C dựa vào suy luận.

---

## 7. Những gì chưa kiểm

1. Nội dung bên trong các hệ thống sau đăng nhập (luồng CTV của Autic, Hethongvilla, Travelviet): chưa đăng ký thử.
2. Giá cho chủ của Autic/Airagent, ezCloud/ezCms, GoHost, Hethongvilla.
3. Điểm và số đánh giá trên Google Play (HiStay, mọi ứng dụng Android); số tải xuống.
4. Số thành viên nhóm Facebook/Zalo của bất kỳ nhóm CTV nào; tồn tại của nhóm CTV villa Đà Nẵng cụ thể.
5. Có chủ Đà Nẵng/Hội An nào dùng từng sản phẩm không (nhiều trang không công khai danh sách chủ).
6. Hai con số mâu thuẫn của ezCloud (9.000+ so với 3.000).
7. Bản tóm tắt của công cụ mở trang có thể sai chi tiết (ví dụ giới hạn token ở bảng giá HiStay); số quan trọng nên đối chiếu lại bằng mắt trước khi dùng làm căn cứ.
8. Các trang không ghi ngày đăng; "ngày đọc 17/10/2026" là ngày tôi đọc, không phải ngày trang cập nhật.
