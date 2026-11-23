# Đề bài lượt 2: đặc tả + test chấp nhận luật kho (22/11/2026)

Người làm: Opus, tối đa 100 lượt công cụ, báo cáo tối đa 40 dòng tiếng Việt kèm dòng token.

## Cây và giới hạn
- Chỉ ghi trong `D:\TrueNest\TrueNestAssistant\.claude\worktrees\nifty-davinci-80c25c` (nhánh `feat/kho-rule-22-11`, nền `6af238e0`)
  và chỉ ở `.coord/kho-rule/**`, `tests/acceptance/kho_rule/**`. Bị chặn thì dừng và báo, không đi vòng.
- Không sửa code sản phẩm, không commit, push, merge, deploy, gửi tin, tải tệp, `git stash`.
- Không chạy code app ngoài pytest. Không mở bí mật, `*.session`, key/token. RID chỉ đọc, không in số điện thoại, handle, tên thật.
- Cần ảnh/tin thì dùng dữ liệu RID thật, không ảnh canvas. Test luật thuần dùng hash như harness hiện có thì được.
- Đọc theo đoạn (Grep, offset/limit), gộp lệnh, việc dài chạy nền.

## Đọc trước
1. `C:\Users\quock\.claude\projects\D--TrueNest-TrueNestAssistant\memory\project-kholabel-scope-decision-22-11.md`: 25 quyết định của Khanh, nguồn chuẩn.
2. `.coord/kho-rule/spec.md`: mục 2.B, 2.D, 2.I, 2.M, 4.2, 4.5, 5, 6, 10, 11, 12.

## Việc
1. Đặc tả và test cho ba quyết định:
   - 22: giá B được mời là giá khách thấy lúc bấm Xin xem. A đổi 10,5 / 11,5 hoặc cho thuê mất thì vẫn 11. B chỉ bị hỏi một lần.
   - 23: khách xin X và Y của cùng B thì B chọn từng căn; bỏ X vẫn nhận khách xem Y. Kiểm cả chọn không căn nào, bấm lặp, người khác bấm.
   - 24: "Giữ giá 25tr" thì tin 19 không góp giá, ảnh, thông tin và không nhận Xin xem của căn tới khi đổi giá; đổi giá thì xét lại.
     Sửa trường khác hoặc gửi lại cùng giá không được mở lại.
2. Test còn thiếu:
   - nhóm giá (quyết định 15) đếm theo môi giới khác nhau, không theo số tin;
   - căn đang giữ giá trong bảng giá thị trường (quyết định 16, 17).
3. Giữ và kiểm test của lỗi `renter/renter_offers.py:save_shortlist`: khách lưu lại đề xuất không được huỷ lời mời của môi giới giá cao.
4. Đặc tả mục 10: chuyển câu 17, 18, 2 sang ĐÃ QUYẾT 22, 23, 24. Câu 19 ghi "SUY RA từ mẫu đã duyệt (gom 5 căn hoặc quá 3 ngày), Khanh chưa quyết".
   Mặc định kỹ thuật khác giữ nhãn "Khanh chưa quyết".
5. Câu chữ/màn phát sinh từ 14–18, 22–24 không có trong bốn tờ mẫu là CHƯA duyệt: test chỉ ghim hành vi, không ghim câu chữ.
   Ghi nháp en trước kèm vi vào `.coord/kho-rule/TEXTS-DRAFT.md`, mỗi câu có ví dụ bằng số. Cần nhất: tin hỏi môi giới giá cao kèm
   chọn từng căn, nhãn nhiều môi giới cùng nhận khách, tin ops giữ giá.
6. Chia lại mục 6 thành: phần Codex code được ngay / phần bị chặn bởi câu chữ, ghi test của từng phần. Lượt 1–3 phải deploy cùng nhau.
7. Mục 8 (28 tệp test cũ): chỉ ghi kế hoạch lượt sửa fixture riêng, không nới luật, không sửa các tệp đó.
8. Bổ sung `MUTATIONS.md` cho test mới. Chạy lại `tests/acceptance/kho_rule`, cập nhật mục 12 bằng số đo: tổng / đỏ / xanh / lỗi fixture.
   Mỗi test mới phải đỏ vì thiếu hành vi, không vì fixture hỏng; test nào xanh sẵn thì nêu tên và lý do.

## Báo cáo
Tệp đã sửa, số test trước/sau, test xanh sẵn, phần chưa kiểm, câu cần Khanh quyết (kèm ví dụ bằng số), danh sách câu chữ chờ duyệt.
