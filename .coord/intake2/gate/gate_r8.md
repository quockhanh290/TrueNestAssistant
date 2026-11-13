ĐẠT (vòng giữa r8, INTAKE2, chỉ đọc; chạy lại: intake3 8/8, fwdfix.py 67/67, r7_extra 4/4, matrix_taps 18/18; script phá ở C:/tmp/g8/mut.py)

1. G1a - đã xác minh.
 - Cột duplicate_of TEXT: db/core.py (CREATE TABLE + _migrate_paste_drafts gọi trong init_db), migration kiểm PRAGMA rồi ALTER nên chạy lại không lỗi.
 - Ghi: db.set_paste_draft_duplicate_of (feat_intake.py:2030, 2152); đọc: _complete_kept_photo feat_intake.py:202-205 lấy từ hàng DB, user_data chỉ là bản sao cùng giá trị.
 - "Vẫn tạo" truyền duplicate_of=None (feat_intake.py:2150) nên ghi đè về NULL, không để sót liên kết cũ; test create_new_choice đạt.
 - Phá thử (set_paste_draft_duplicate_of không lưu): test text_merge_then_restart ĐỎ.

2. G2a - đã xác minh.
 - _retarget_materialized_album (feat_intake.py:72) đổi mục album sang target_kind listing + id căn mới; gọi sau mọi chỗ nháp thành căn: 217, 240, 2054.
 - Căn bị xoá: nhánh listing (feat_intake.py:105-111) gọi _tell_album_target_gone, cờ target_gone_told bảo đảm đúng một câu; không ghi vào căn khác (kiểm broker_id + status deleted).
 - Phá thử (retarget thành no-op): test tap_joins_the_listing ĐỎ cả hai tham số dup:save, dup:skip. Phá thử (tắt câu báo): test deleted ĐỎ.
 - Nhận xét nhỏ (không chặn): bỏ retarget thì test deleted vẫn xanh vì nhánh draft cũng báo "gone"; test đó đo được câu báo, không đo retarget, nhưng test tap đã đo retarget.

3. Bỏ nhánh forward_join trong _append_to_album_target - đã xác minh bằng đọc code, không tìm thấy đường mất ảnh.
 - Nhánh cũ (HEAD feat_intake.py:66-75) chỉ chạy khi mục album là "draft" mà nháp đã thành căn, rồi lấy listing_id từ ctx.user_data["forward_join"]. Phụ thuộc user_data (mất khi restart) và có thể trỏ nhầm sang căn lưu trước đó (nguyên nhân G2a).
 - Các đường ảnh sau lưu của bài forward giờ: (a) album forward có caption/đã lưu: target_kind "listing" gán trực tiếp, feat_intake.py:2904-2908 (map open/closed -> listing), 2927, 2993-2994, 3009-3010; (b) ảnh lẻ forward sau lưu: _route_forward_loose feat_intake.py:810-835 (action join_text/add_draft/attach_open, không dùng nhánh đã bỏ); (c) ảnh trễ của album: feat_intake.py:3626-3630 gọi _append_to_album_target; (d) nháp thành căn: retarget ở các điểm trên.
 - Mọi nơi tạo căn từ nháp (_complete_kept_photo, complete_photo_first_text, _materialize_duplicate_held) đều gọi retarget; callers 422/450/820/3107/3698 đi qua các hàm đó.
 - Chạy lại fwdfix.py 67/67 (gồm "late photo gets a one-tap join" 482) và r7_extra, matrix_taps xanh.
 - Còn thiếu bằng chứng (không lỗi): retarget chỉ tác động mục album đang sống trong _media_groups lúc nháp thành căn (TTL 60 giây); album mà mục chỉ tạo sau thời điểm đó lấy trạng thái forward_join mới nên không cần. Không có test riêng cho trường hợp restart giữa nháp-thành-căn và ảnh trễ (mục album mất theo restart, ảnh trễ coi như tin mới - hành vi cũ, ngoài phạm vi r8).

4. Test đỏ khi bỏ bản sửa - đã xác minh: 4 lần phá, 3 đỏ đúng chỗ, 1 xanh có chủ ý (nêu ở mục 2). Dùng 4/6 lượt chạy.

Không thấy lỗi chặn. Ngoài phạm vi: pregate C2/C9 đỏ như Codex báo (đỏ cả ở nền), tôi không chạy lại.
