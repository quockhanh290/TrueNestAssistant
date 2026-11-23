# Đề bài lượt 3D: test đỏ câu 68, 71–74 và gỡ hết tin (22/11/2026)

Người làm: Opus, tối đa 100 lượt công cụ (nhắm ≤70). Đọc theo đoạn, gộp lệnh độc lập vào một lượt, script chạy test, chỉ đọc tóm tắt.

## Giới hạn
- Cây `nifty-davinci-80c25c`. Chỉ ghi:
  - `tests/acceptance/kho_rule/**`;
  - `.coord/kho-rule/{MUTATIONS.md,ROUND3D-CASES.md,spec.md}` (spec chỉ cột test của 2.M, mục 6 và 12);
  - thư mục tạm `r3d/` được giao.
- Không sửa code sản phẩm, không đụng 7 tệp db nháp (`db/core.py kho_age.py kho_review.py kho_price.py listings.py public_stock.py unit_pick.py`),
  `debug.log`, `ui/mock-kho-pick-2026-11-22/`. Đọc code sản phẩm qua `git show HEAD:<tệp>`. Không lệnh git ghi.
- Không merge, push, start-all, deploy, sửa VPS/DB staging, bật timer, gửi tin, tải tệp, mở agent con.
- Không chạy code app ngoài pytest (kể cả `python -c "import db"`), không test trên VPS.
- Không mở hay in bí mật, `*.session`, tệp key/token. RID chỉ đọc, không in số điện thoại, handle, tên thật.
  Test dùng tin và ảnh RID thật khi cần ảnh, không ảnh canvas. Số điện thoại trong test là số giả rõ ràng.
- Bị chặn thì dừng và báo, không đi vòng. Mâu thuẫn thì ghi vào báo cáo, không tự chọn, không thêm luật vá.

## Nguồn, theo thứ tự thắng
1. Memory `project-kholabel-scope-decision-22-11.md`: chỉ câu 49, 54, 64, 66–68, 71–74.
2. `spec.md` bản `0b37428d`: 2.0, 2.A, 2.B, 2.D (`median`), 2.I, đoạn giá khoá của 2.M, mục 10.
3. `ROUND3C-CASES.md` để biết ca đã có, không viết trùng.

## Việc
1. **68.** Thẻ có tin khác quận, khác loại, thiếu ô: mỗi tin so với m của chính nó. Ba chỗ đã chốt: mức giá mang nhãn chỉ khi
   mọi tin ở mức đó bị ghi; không có mốc thì lấy thấp nhất trong giá không nhãn; bảng giá khu mỗi ô nhận giá thấp nhất của
   các tin ghi ô đó. Đổi thứ tự nhập không đổi kết quả. Đủ mọi đường đang được `b54_table` ghim. Bỏ giả định "cả thẻ một ô"
   ở ca 54 nào chỉ đúng nhờ nó.
2. **71–72.** Hai tin đều ghi số phòng mà khác: không cạnh, không hàng chấm ở mọi nguồn, cùng và khác môi giới, 1 và từ 2 ảnh.
   **74 (thêm 22:25):** ở kho bản trống số phòng không vào căn, không làm cầu kể cả qua nhãn, không giá, không ảnh, không được hỏi;
   link cũ không chạy qua nó. Bot hỏi trùng không đổi. 11 ô còn lại và l, m, n, o: theo spec 2.0. p: bỏ 2.0 mục 5 và một ca.
   Có số phòng = qua `critical_missing_fields`: studio để trống ô là thiếu. Studio = 0 khi so hai tin đã qua cửa.
   Nhãn Cùng căn của Quản trị thắng. Cạnh sure bị nhãn Khác căn chặn vào hàng `conflict` khi chính cặp chưa có nhãn.
   Soát ca 63, 67, A1–B–A2 đang có: ca nào lỡ dùng hai số phòng khác nhau mà đòi gộp thì sửa fixture và ghi tên.
3. **73.** Một môi giới đăng 2, 3, 4, 5, 6 bản trùng từ 2 ảnh: một thẻ ở /kho và kho bot khách, một giá trong bảng giá khu.
   Khác số căn, khác tầng, khác toà có tên, khác phòng, ảnh một màu: không gộp. Đúng 1 ảnh theo chốt cũ: vào hàng chấm,
   ảnh dùng chung nhiều tin không làm hàng nở. Điểm = min hai chiều: có ca mà phá thành so một chiều thì phải đỏ.
   Đối chứng xanh trước và sau: bot nhận tin và app của môi giới không đổi, kể cả từ 4 bản; chốt cũ ở khác môi giới không đổi.
4. **Gỡ hết tin (64, 49).** Hai ca `[deleted]` của `n_changed` (`who_reported_it_rented_cannot_take_the_time`,
   `the_shared_function_refuses`) chuyển sang nhận được ở giá khoá. `rented`, `rented_then_deleted` vẫn từ chối.
   Thử qua bot, /pick và hàm chung: đặt lịch, tin 57/62, tin nhắc không gãy khi tin đã gỡ. Khoá 5, hạ 4, nâng 6: nhận 5
   (nếu 3C chưa có).
5. **REFWD, ba đối chứng xanh:** sửa số phòng rồi gửi lại y nguyên vẫn trỏ căn cũ; gửi lại thêm ảnh mới vẫn được nhận như hôm nay;
   câu cùng bài đang mở không tự đóng.
   **Màn cũ, mời lại:** theo hai dòng "kỹ thuật" cuối của spec 2.M. Đổi chuỗi giống số điện thoại ở `efh_card` thành số giả.
6. Cập nhật `MUTATIONS.md`, cột test của 2.M, mục 6 (số test mỗi lượt Codex, danh sách tệp), mục 12.
   Ghi ca thêm, sửa, bỏ vào `ROUND3D-CASES.md`; ca bỏ phải ghi đúng tên hàm.

## Không ghim
- Lượt kho không đụng bước so chữ, không sửa `_strict_fields_match`: fixture khác phòng của việc 2 phải khác chữ.
- 11 ô còn lại theo 74, tầm rộng của kho_age (spec 2.C) và bản giữa thiếu ô khác: ghi tên ca CHỜ, không giao code theo.
- Câu 70, late fusion và `offer_pairs`, lỗi listing_count của send_queue, chữ A2b, giao diện và chữ /pick chưa duyệt, bản dịch.

## Đo
- Mốc `0b37428d` (test của `3d65c4a8`): 1.003 = 823 đỏ + 180 xanh, 0 lỗi.
- Cả thư mục chỉ chạy một lần ở cuối, bằng script kiểm được giao, chạy nền và chờ thông báo.
- Bản tham chiếu: chép bản 3C trong thư mục tạm sang `r3d/`, không sửa bản cũ. Ca mới phải xanh trên đó; ca nào chưa thì ghi tên.
  Phá có chủ đích trên bản tham chiếu bằng một script, in một bảng: so một chiều; giữ chốt đếm ở ≥2 ảnh; bỏ điều kiện phòng;
  m của bản chính thay m từng tin; bỏ nhận tin đã gỡ. Mỗi phép phá phải đỏ đúng ca.

## Báo cáo (tối đa 40 dòng tiếng Việt)
Tệp; số ca thêm/sửa/bỏ; đỏ/xanh/lỗi và đối chiếu mốc; bảng phá; ca chưa chứng minh xanh được; chỗ cần hỏi; số lượt.
