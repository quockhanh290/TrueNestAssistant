# Nguồn và đối chiếu danh mục phường/xã Đà Nẵng

Ngày tra: 17/10/2026. Mọi trang dưới đây đã được tải về và đọc (bản chữ lưu ở thư mục `raw/`).

## 1. Nguồn đã tải và điều chúng xác nhận

| # | Nguồn | Loại | Xác nhận |
|---|---|---|---|
| A | https://xaydungchinhsach.chinhphu.vn/nghi-quyet-so-1251-nq-ubtvqh-sap-xep-don-vi-hanh-chinh-thanh-pho-da-nang-119241104084800471.htm | chinhphu.vn, toàn văn NQ | **Nghị quyết 1251/NQ-UBTVQH15** (thông qua 24/10/2024, hiệu lực 1/1/2025). Nhập Hòa Khê vào Thanh Khê Đông, Tam Thuận vào Xuân Hà, Vĩnh Trung vào Thạc Gián, Tân Chính vào Chính Gián; Nam Dương + Bình Hiên vào Phước Ninh; Hòa Thuận Đông vào Bình Thuận; lập phường Hải Châu từ Hải Châu I + II; lập An Hải Nam từ An Hải Đông + An Hải Tây. Sau đó: Liên Chiểu 5 phường, Thanh Khê 6, Hải Châu 9, Sơn Trà 6; thành phố 6 quận + 2 huyện, 36 phường + 11 xã. |
| B | https://xaydungchinhsach.chinhphu.vn/toan-van-nghi-quyet-so-1659-nq-ubtvqh15-sap-xep-cac-dvhc-cap-xa-cua-thanh-pho-da-nang-nam-2025-119250616202714604.htm | chinhphu.vn, toàn văn NQ | **Nghị quyết 1659/NQ-UBTVQH15** (16/6/2025), Điều 1: danh sách phường/xã mới và các phường/xã cũ được nhập; hoạt động chính thức từ 1/7/2025. |
| C | https://hoatieu.vn/phap-luat/nghi-quyet-1659-nq-ubtvqh15-2025-233542 | báo pháp luật (không phải trang nhà nước) | Cùng nội dung toàn văn NQ 1659; dùng đối chiếu chữ với B (khớp 12 khoản đầu). Dòng tách theo khoản nên dùng để dựng khoản số trong JSON. |
| D | https://baovanhoa.vn/chinh-tri/da-nang-giam-9-phuong-sap-nhap-con-36-phuong-mang-ten-goi-moi-110310.html | báo | NQ 1251: "giảm 9 phường" còn 36 phường, 47 đơn vị cấp xã. |
| E | https://tapchitoaan.vn/da-nang-sap-nhap-don-vi-hanh-chinh-con-36-phuong-va-11-xa12290.html | báo (TAND) | Cùng nội dung NQ 1251, có số liệu diện tích/dân số. |
| F | https://lsvn.vn/da-nang-dam-bao-quyen-loi-cua-nhan-dan-khi-thuc-hien-sap-xep-don-vi-hanh-chinh-a150769.html | báo | UBND Đà Nẵng họp triển khai NQ 1251 ngày 2/12/2024; ngày ban hành 24/10/2024. |
| G | https://www.citypopulation.de/en/vietnam/danang/admin/ | **thứ cấp**, ghi nguồn "General Statistics Office of Vietnam", điều tra 1/4/2009 | Danh sách phường/xã từng quận/huyện của Đà Nẵng trước sắp xếp. Đây là nguồn duy nhất cho **quận nào chứa phường nào** (NQ 1659 không ghi quận). Không phải trang của Tổng cục Thống kê. |

Các trang thuvienphapluat.vn, moj.gov.vn (tệp DOCX), danang.gov.vn (bài Thanh Khê) đã thử: thuvienphapluat trả về trang rỗng, moj.gov.vn tải về 0 byte, bài danang.gov.vn không chứa danh sách; **không dùng làm nguồn**.

## 2. Số phường/xã trước 1/7/2025, theo quận (danh mục trước 1/1/2025)

Danh sách từ G, tên mới từ A/B. Cột "đối chiếu" là con số mà nguồn văn bản ghi.

| Quận | Số trước 1/1/2025 | Số sau NQ 1251 (1/1/2025) | Đối chiếu |
|---|---|---|---|
| Hải Châu | 13 | 9 | A ghi "09 phường" sau sắp xếp; 13 - 4 = 9 (Nam Dương, Bình Hiên, Hòa Thuận Đông bị nhập; Hải Châu I + II thành 1) khớp |
| Thanh Khê | 10 | 6 | A ghi "06 phường" gồm An Khê, Chính Gián, Thạc Gián, Thanh Khê Đông, Thanh Khê Tây, Xuân Hà; 10 - 4 = 6 khớp |
| Sơn Trà | 7 | 6 | A ghi "06 phường"; An Hải Đông + An Hải Tây thành An Hải Nam: 7 - 1 = 6 khớp |
| Ngũ Hành Sơn | 4 | 4 | NQ 1251 không đụng; B liệt kê đúng 4 (Mỹ An, Khuê Mỹ, Hòa Hải, Hòa Quý) |
| Liên Chiểu | 5 | 5 | A ghi "05 phường" |
| Cẩm Lệ | 6 | 6 | B liệt kê đủ 6 (Hòa An, Hòa Phát, Hòa Thọ Tây, Hòa Thọ Đông, Khuê Trung, Hòa Xuân) |
| Hòa Vang | 11 xã | 11 xã | A: tổng 11 xã sau sắp xếp; G liệt kê 11; B khoản 8-12, 24-26 phủ đủ 11 |
| **Tổng phường** | **45** | **36** | D, E, A: "giảm 9 phường", 36 phường + 11 xã = 47: 13+10+7+4+5+6 = 45; 9+6+6+4+5+6 = 36 khớp |

Kiểm chéo: cả 56 đơn vị cũ (45 phường + 11 xã) đều xuất hiện trong khoản của NQ 1659 hoặc trong NQ 1251 (script `build.py` báo `uncovered old: []`).

## 3. Sắp xếp hiệu lực 1/7/2025

- Nghị quyết **1659/NQ-UBTVQH15** ngày 16/6/2025 (nguồn B, C). Căn cứ Nghị quyết 202/2025/QH15 (12/6/2025, sắp xếp cấp tỉnh, Quảng Nam nhập Đà Nẵng) và Nghị quyết 76/2025/UBTVQH15.
- Kết quả: 94 đơn vị cấp xã = 23 phường + 70 xã + 1 đặc khu (khoản 93); 2 xã không sắp xếp là Tam Hải và Tân Hiệp.
- Cấp huyện: NQ 1659 chỉ sắp xếp cấp xã; việc bỏ cấp huyện đến từ Nghị quyết 202/2025/QH15 và Luật 72/2025/QH15 (được B nêu ở phần căn cứ). Tôi **chưa đọc** toàn văn NQ 202 nên "bỏ cấp huyện" ghi trong JSON dựa vào câu chữ của căn cứ, thuộc nhãn **chưa xác minh trực tiếp**.

### 12 phường mới phủ 7 quận/huyện cũ (NQ 1659 Điều 1, khoản 1-12)

| Phường mới | Khoản | Phường/xã cũ được nhập |
|---|---|---|
| Hải Châu | 1 | Thanh Bình, Thuận Phước, Thạch Thang, Phước Ninh, Hải Châu |
| Hòa Cường | 2 | Bình Thuận, Hòa Thuận Tây, Hòa Cường Bắc, Hòa Cường Nam |
| Thanh Khê | 3 | Xuân Hà, Chính Gián, Thạc Gián, Thanh Khê Tây, Thanh Khê Đông |
| An Khê | 4 | Hòa An, Hòa Phát, An Khê |
| An Hải | 5 | Phước Mỹ, An Hải Bắc, An Hải Nam |
| Sơn Trà | 6 | Thọ Quang, Nại Hiên Đông, Mân Thái |
| Ngũ Hành Sơn | 7 | Mỹ An, Khuê Mỹ, Hòa Hải, Hòa Quý |
| Hòa Khánh | 8 | Hòa Khánh Nam, Hòa Minh, xã Hòa Sơn |
| Hải Vân | 9 | Hòa Hiệp Bắc, Hòa Hiệp Nam, xã Hòa Bắc, một phần xã Hòa Liên |
| Liên Chiểu | 10 | Hòa Khánh Bắc, phần còn lại xã Hòa Liên |
| Cẩm Lệ | 11 | Hòa Thọ Tây, Hòa Thọ Đông, Khuê Trung |
| Hòa Xuân | 12 | Hòa Xuân, xã Hòa Châu, xã Hòa Phước |

3 xã Hòa Vang cũ còn là xã (khoản 24-26): **xã Hòa Vang** (Hòa Phong + Hòa Phú), **xã Hòa Tiến** (Hòa Khương + Hòa Tiến), **xã Bà Nà** (Hòa Ninh + Hòa Nhơn). Đếm: 12 phường + 3 xã phủ đủ 45 + 11 đơn vị cũ.

Lưu ý quan trọng cho nghiệp vụ: phường mới trùng tên phường cũ nhưng khác phạm vi: "Hải Châu", "Thanh Khê", "An Khê", "Sơn Trà", "Hòa Xuân", "Hòa Cường", "Liên Chiểu" (khác quận Liên Chiểu cũ), "Cẩm Lệ". Một tin đăng ghi "phường Hòa Cường" có thể là cũ (Hòa Cường Bắc/Nam hay "Hòa Cường" nói chung) hoặc mới.

### 11 phường còn lại của 23 (Quảng Nam cũ, ngoài 7 quận/huyện)

Khoản 13-23: Tam Kỳ, Quảng Phú, Hương Trà, Bàn Thạch, Điện Bàn, Điện Bàn Đông, An Thắng, Điện Bàn Bắc, Hội An, Hội An Đông, Hội An Tây. 12 + 11 = 23 khớp khoản 93. Không đưa vào JSON ngoài ghi chú; nếu bot cần tin đăng ở Quảng Nam cũ thì phải bổ sung (cùng nguồn B).

## 4. Khác với giả định trong đề bài (đã đo)

- Đề bài viết "Nghị quyết 1251/NQ-UBTVQH14". Mọi nguồn đều ghi **UBTVQH15**.
- **Chưa tìm thấy** đợt sáp nhập phường 2019-2020 nào ở Đà Nẵng. Danh sách 45 phường của G (điều tra 2009) trùng với 45 phường ngay trước NQ 1251 (đối chiếu số ở mục 2), nên bằng chứng cho thấy tập phường ổn định từ 2009 đến 31/12/2024 và đợt đổi gần nhất là NQ 1251. Nhãn: **thiếu bằng chứng** (chưa tìm văn bản chính thức nói thẳng "không có sáp nhập 2019-2020"; ghi tên "Hoà" kiểu cũ trong G đã được chuẩn hóa thành "Hòa").
- Có 8 đơn vị cấp huyện trước 1/7/2025: 7 quận/huyện của bot + huyện Hoàng Sa (nay là đặc khu Hoàng Sa, khoản 92). Catalog 7 mục là hợp lý, nhưng Hoàng Sa vẫn là một địa danh hợp lệ nếu cần.

## 5. Chưa xác minh / lỗ hổng

1. **Quận nào chứa phường nào** chỉ có từ nguồn thứ cấp G (số liệu Tổng cục Thống kê 2009, qua citypopulation.de). Đối chiếu cứng bằng số đếm với NQ 1251 (mục 2) làm tăng độ tin cậy cho Hải Châu, Thanh Khê, Sơn Trà, Liên Chiểu; Cẩm Lệ, Ngũ Hành Sơn, Hòa Vang chỉ có G. Nhãn: **thiếu bằng chứng chính thức**, chưa có văn bản nhà nước liệt kê (ví dụ Nghị định 102/2005/NĐ-CP lập Cẩm Lệ hay Nghị định 2020 của Chính phủ về danh mục hành chính) trong lần tra này.
2. Trang danh mục hành chính của Tổng cục Thống kê (danhmuchanhchinh.gso.gov.vn) **chưa tra**; nên đối chiếu tên có dấu thanh "Hoà/Hòa" từ đó nếu cần khớp mã.
3. NQ 202/2025/QH15 và Luật 72/2025/QH15 chưa đọc toàn văn (xem mục 3).
4. Trong `data/locations.json` có 3 mục không phải phường/xã trong danh mục chính thức: "Bạch Đằng" (Hải Châu), "An Thượng" (Ngũ Hành Sơn), "Bà Nà" (Hòa Vang; là tên **xã mới** 2025, không phải xã cũ), cộng "Hòa Cường" ở Hải Châu (sau 1/1/2025 là Hòa Cường Bắc + Nam, từ 1/7/2025 là phường mới). Bản nháp đưa chúng vào khóa cấp cao nhất `non_ward_areas` (kèm district_code, district, note, streets nguyên bản), chưa xóa; chủ dự án quyết.
5. Danh sách "phường cũ" bao gồm cả các phường đã nhập từ 1/1/2025 (Hòa Khê, Tam Thuận, Vĩnh Trung, Tân Chính, Nam Dương, Bình Hiên, Hòa Thuận Đông, Hải Châu I/II, An Hải Đông/Tây), mỗi mục có `status_2024` ghi rõ: môi giới và tin đăng cũ vẫn dùng các tên này.
6. Chưa kiểm tra ranh giới phường theo đường phố (phường nào chứa đường nào); đó là dữ liệu khác, không nằm trong các nguồn trên.

## 6. Cấu trúc tệp `catalog_draft.json`

- Giữ nguyên `districts[].code/name/areas[]` với `name`, `note`, `streets` của bản gốc. Mỗi area thêm `type` (ward/commune) và `status_2024`. Phường chưa có trong tệp cũ có `note` rỗng và `streets` rỗng.
- Thêm khóa cấp cao nhất `non_ward_areas` (mục 5.4, 4 mục), `new_wards_2025` (15 mục: 12 phường + 3 xã, có `khoan`, `absorbed[]` kèm `district_before` và `partial`), `new_wards_2025_meta`.
