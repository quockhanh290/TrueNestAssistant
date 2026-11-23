# Đề bài lượt 3C: test câu 55, 57, 58, 62–67 (bản sửa sau 64–67) (22/11/2026)

Người làm: Opus, tối đa 100 lượt công cụ (nhắm ≤80). Đọc theo đoạn, gộp lệnh độc lập vào một lượt.

## Giới hạn
- Cây `nifty-davinci-80c25c`. Chỉ ghi `.coord/kho-rule/**`, `tests/acceptance/kho_rule/**` và thư mục tạm được giao.
- Không sửa code sản phẩm, không đụng 7 tệp db nháp, `debug.log`, `ui/mock-kho-pick-2026-11-22/`. Không lệnh git ghi.
- Không merge, push, start-all, deploy, sửa VPS/DB staging, bật timer, gửi tin, tải tệp, mở agent con.
- Không chạy code app ngoài pytest, không test trên VPS.
- Không mở hay in bí mật, `*.session`, tệp key/token. RID chỉ đọc, không in số điện thoại, handle, tên thật.
- Bị chặn thì dừng và báo, không đi vòng. Mâu thuẫn thì ghi vào báo cáo, không tự chọn, không thêm luật vá.

## Nguồn, theo thứ tự thắng
1. Memory `project-kholabel-scope-decision-22-11.md`, đọc nguyên văn 54–67.
2. `ROUND3C-OPEN.md` (`ROUND3C-TODO.md` hết dùng).
3. `spec.md` mục 2.A, 2.B, 2.M, 4, 5. Không đọc cả tệp.

## Việc
1. Test đỏ cho mọi mục "Ghim" của `ROUND3C-OPEN.md`, qua đường thật: bot môi giới, bot khách, route /pick, /kho. Bot = web.
   Chữ ghim đúng bản vi đã duyệt.
2. Giá nhận theo 64 tính trong giao dịch lúc xác nhận. Giá nhận hạ sau khi mở màn: trả `price_agreement`, không ghi gì, màn tải lại. Nâng từ giá khoá trở lên: không đổi giá nhận, không 409. Hạ rồi nâng lại: không ghim.
   Hai bấm cùng lúc chỉ ghi một giá. Giá khách xin đã lưu không đổi.
3. Không lộ giá xin cho người rao thấp hơn: quét đệ quy cả thân API (khoá lẫn giá trị, cả dạng số lẫn chữ đã định dạng),
   tin, tin nhắc, chữ nút và callback. Chọn bộ số không đụng ngẫu nhiên vào giờ, id, diện tích. Không còn ngoại lệ 59.
4. Ca đầu-cuối dùng tin và ảnh RID thật (`khorule_rid_harness.py`), gồm ca Y có 5 và 12 được hỏi một lần. Không ảnh canvas.
5. Đọc mọi đường gửi trễ, gửi lại, mời lại của tin nhiều căn: giá đã sửa sau lúc xin có làm sai dòng của 65 hoặc dòng
   "có môi giới khác rao {quoted}" không. Báo kèm tệp:dòng. Cần chữ khác thì liệt kê, không viết chữ, không ghim.
   Phần đọc code đã xong ở lượt dừng, không đọc lại: chỉ viết test gửi trễ, mời lại, tin nhắc theo `ROUND3C-OPEN.md`.
6. `test_kr_n_consent.py` (khoảng dòng 224) và `test_kr_n_quote.py` (khoảng dòng 125) có chuỗi dạng số điện thoại:
   thay bằng số giả rõ ràng mà ca vẫn kiểm đúng ý cũ. Không in chuỗi cũ ra báo cáo.
7. Cập nhật `MUTATIONS.md`, spec mục 2.M (cột test) và mục 12. Ghi các ca thêm, sửa, bỏ vào `ROUND3C-CASES.md`.
   Viết lại phần chia lượt Codex ở spec mục 6 nếu danh sách tệp đổi.

## Không ghim
- Ba chỗ chờ ở spec mục 10: từ 4 tin cùng căn; gỡ hết tin trong thẻ; chiều so (fixture phải cùng điểm hai chiều).
  Ca `deleted` đang có của test 49: không sửa, ghi tên vào báo cáo.
- Hạ dưới giá khoá rồi nâng lại; chữ dòng nhiều căn của ca 38 và ca không còn ai rao giá xin.
- Ô trung vị khi các bản của một căn khác quận, phòng ngủ, loại: ca test cho mọi bản cùng ô.
- Giao diện, bố cục, chữ mới của mẫu /pick: câu cắt trên ô giải thích, câu "Giá tin của bạn vừa đổi…", chữ Quản trị.
- Bản dịch 57, 62, 65, câu thay "Giá đang hiện ở trên", môi giới khoá trong bảng giá khu, mốc lúc bấm Đã thuê.
- Tên cột lưu giá nhận nếu spec chưa đặt: đọc qua đường người dùng thấy. Không đọc được thì báo, không đặt tên.

## Đo
- Mốc `3d743d09`: 746 = 572 đỏ + 174 xanh.
- Chạy theo tệp, nền + chờ thông báo, không vòng sleep. Cả thư mục một lần ở cuối, trên `git archive HEAD` chép đè test.
- Chứng minh ca mới xanh được trên một bản tham chiếu trong thư mục tạm. Ca nào chưa chứng minh thì ghi rõ tên.
  Mỗi ca chống lộ giá phải đỏ được khi cố ý chèn giá xin vào thân trả về của bản tham chiếu.

## Báo cáo (tối đa 40 dòng tiếng Việt)
Tệp; số ca thêm/sửa/bỏ; đỏ/xanh/lỗi và đối chiếu mốc; ca chưa chứng minh xanh được; kết quả việc 5; chỗ cần hỏi; số lượt.
