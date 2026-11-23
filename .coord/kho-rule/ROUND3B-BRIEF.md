# Đề bài lượt 3B: test giá chính theo câu 54 (22/11/2026)

Câu 54 đã chốt, gỡ ranh giới "CHỜ 52" của lượt 3A. Người làm: Opus, tối đa 90 lượt công cụ, đọc theo đoạn.

## Giới hạn
- Chỉ ghi `.coord/kho-rule/**` và `tests/acceptance/kho_rule/**` trong cây nifty-davinci-80c25c, cùng thư mục tạm được giao.
- Không sửa code sản phẩm, không lệnh git ghi, không gửi tin, không tải tệp, không mở agent con, không chạy app ngoài pytest.
- Không đọc bí mật, `*.session`, tệp key/token. RID chỉ đọc, không in số điện thoại, handle, tên thật.
- Bị chặn thì dừng và báo, không đi vòng. Mâu thuẫn thì ghi vào báo cáo, không tự chọn, không thêm luật vá.

## Luật
Nguồn: memory `project-kholabel-scope-decision-22-11.md`, câu 54. Đọc nguyên văn trước.
1. Dưới 5 căn để so: giá thấp nhất, không nhãn.
2. ok = giá không bị ghi (p <= 3m và 3p >= m). ok rỗng: giá thấp nhất trong mọi giá, kèm nhãn.
3. mốc = giá trong ok gần trung vị nhất theo tỉ lệ, so CHÍNH XÁC không qua log số thực; hoà thì lấy thấp hơn.
4. giá chính = min(p trong ok, 5p >= 4*mốc). Đúng 20% vẫn được chọn.
5. Khách xin xem ở giá chính. Mọi giá vẫn hiện. Mọi môi giới đang rao được mời, trừ người dính câu 49.
6. "Giá khách đã thấy" (22/26) là giá chính theo 54.
7. Thứ tự và lọc theo giá dùng chính giá chính. **SUY RA từ 54 (điều phối suy ra, Khanh chưa được hỏi riêng)**: ghi đúng nhãn này trong spec và docstring test.
8. Môi giới bị khoá theo spec 2.0 (điều phối trả lời 22/11): tin của họ vẫn làm cầu nối nhận cùng căn, nhưng không góp giá/ảnh/ô, không nhận yêu cầu, không gây tranh chấp.

**Không lấy `display_price2.py` làm đáp án.** Nó sai câu 54 ở hai chỗ đã đo:
[1.2, 2] khu 12 ra 2 (đúng 1.2, vì mọi giá bị ghi); [4, 9] khu 6 ra 9 (đúng 4, vì hoà).
Kỳ vọng ghi tay trong test:

| Giá | Trung vị | Giá chính |
|---|---|---|
| 11, 12 | 12 | 11 |
| 5, 12 | 12 | 12 |
| 5, 12 | 10 | 12 |
| 19, 25 | 24 | 25 |
| 19, 25 | 20 | 19 |
| 11, 12, 120 | 12 | 11 |
| 1.2, 12 | 10 | 12 |
| 8, 10 | 10 | 8 (đúng 20%) |
| 4, 9 | 6 | 4 (hoà) |
| 9, 16 | 12 | 9 (hoà, log số thực ra 16) |
| 1.2, 2 | 12 | 1.2, kèm nhãn |
| 5, 12 | dưới 5 căn để so | 5, không nhãn |

## Việc
1. Test đỏ cho bảng trên qua đường thật: thẻ /kho, kho bot khách, giá khách xin xem, giá mời môi giới. Bot = web.
   Các ca đầu-cuối này dùng tin và ảnh RID thật, không ảnh hash, không ảnh canvas. Không có sẵn dữ liệu dùng được thì báo.
2. Căn để so chỉ có một giá mỗi căn, để test không phụ thuộc câu hỏi còn mở về bảng giá khu (2.I với mục 5).
3. Viết ca cho luật 7 và 8 (cầu nối: A–khoá–C vẫn là một thẻ, tin khoá không góp gì). Soát từng ca trong `PRICE-HOLD.md`: giữ, sửa kỳ vọng, hoặc bỏ, kèm lý do. Xong thì bỏ tệp đó, đưa bảng vào `ROUND3B-CASES.md`.
4. spec: gỡ CHỜ 52 ở đầu, 2.B, mục 9 và mọi chỗ khác; ghi 54; mục 10 đổi dòng "Mâu thuẫn" về cầu nối thành đã trả lời (luật 8; bản rà dòng 135 đã đính chính). Cập nhật MUTATIONS.md (log thay so chính xác, bỏ nhánh ok rỗng, 4/5 thành <, bỏ tie).
5. KHÔNG ghim: chữ cho người rao thấp hơn và việc họ đồng ý giá nào, môi giới bị khoá có được đếm vào bảng giá khu, giá mỗi căn trong bảng giá khu,
   bộ đệm 60 giây, cách báo job dừng, mốc lúc bấm Đã thuê, giao diện và chữ chưa duyệt.
   TEXTS-DRAFT: `kho.lowest_shown` "Giá thấp nhất đang hiện" sai theo 54, ghi là hết hiệu lực. Câu thay "Giá đang hiện ở trên" chờ Khanh duyệt: không ghim trong test, không cho Codex dùng.
6. Chạy theo tệp, chạy nền chờ thông báo. Cả thư mục một lần ở cuối, trên bản `git archive HEAD` chép đè test.

## Báo cáo (tối đa 40 dòng tiếng Việt)
Tệp, số ca thêm/sửa/bỏ, đỏ/xanh/lỗi và đối chiếu với nền 3A, ca chưa chứng minh xanh được, chỗ cần hỏi, số lượt.
