# Bàn giao luồng môi giới, 31/10 khoảng 11:50 Calgary

Ưu tiên chủ dự án: giải quyết kết quả giả lập trước.

## Xong
- DUPWEB: b3ab90b + đính chính 652d98c trên main, CHƯA deploy. Sim đủ đo được 113/114 trước khi sửa L14; L14 đạt riêng; chưa chạy lại sim đủ trên 652d98c. Lời commit b3ab90b ghi sai 114/114, đính chính ở 652d98c.
- Luật nhận tin v6 sha b2a6d33c3e91 đạt bộ mù 5, 9/9 (.coord/intake2/measure). _task_intake2.md đã đổi sang v6. Tin mù do Sonnet tự viết, không phải tin thật.

## Đang chạy
- FWDFIX vòng 4, vòng cuối: Codex, PID 23032, log scratchpad codex_fwd_r4.log, đề codex_fwd_r4.md, cây D:\TrueNest\TrueNestNAME trên 652d98c, chưa commit. Sao lưu diff C:\tmp\fwd_r3_backup2.patch.
- Test: tests/acceptance/fwdfix/test_fwdfix_r4.py 30 test, 22 đỏ. Tổng 127 trong thư mục.
- Cổng vòng 3 KHÔNG ĐẠT, 10 mục. Điều phối chốt: bán là từ nguyên; giá tháng kèm chữ nhà là tín hiệu thuê; đường ảnh chỉ từ chối khi có dấu hiệu bán/rác rõ.

## Khi Codex xong
1. Đo: chạy tests/acceptance/fwdfix, đối chiếu tệp đổi. Đếm sim bằng dòng đầu mã kịch bản; CHƯA ĐẠT là đỏ (grep ' ĐẠT ' đếm sai).
2. Chạy toàn bộ test + sim + bài giả lập: `python .coord/brokersim/run.py D:/TrueNest/TrueNestNAME --out .coord/brokersim/out_fwd4`.
3. Opus cổng hẹp đúng 10 mục, dùng scratchpad test_probe_gate.py. Không đạt: dừng, hỏi chủ dự án (luật 4 vòng).
4. Đạt: commit tệp tường minh gồm q.py, r3, r4, không _e2e_run; ff main; deploy; thử Telegram thật.

## Sau đó
- INTAKE2: Sonnet soi test (G12), cập nhật số dòng, giao Codex.
- UIPOLISH7, Multicity (10 mục g12_review), rà tổng flow broker trên main mới.
- Q30 cần quyết. Hai test_anthropic_workspace đỏ lặp khi chạy song song toàn bộ, xanh riêng, chưa rõ nguyên nhân.
- Chờ chủ dự án: thử máy thật, tên miền, sao lưu DB, token bot sale + channel, PAYMENT_*, --apply ảnh.


## Cập nhật 31/10 16:40 Calgary
- Đã deploy aa758db (DUPWEB + màn sửa yêu cầu khách). Sao lưu DB D:\TrueNest\db_backupsroker_bot-*-before-aa758db.db. Chưa thử Telegram thật.
- Cổng FWDFIX vòng 4 KHÔNG ĐẠT 5 lỗi; chủ dự án cho vòng 5 bỏ bớt. Cây NAME đã lên aa758db. Test r5 16 test (13 đỏ). Đề: scratchpad codex_fwd_r5.md. Sao lưu C:	mpwd_r5_prebackup.patch + fwd_r5_untracked.tar.
- Vòng 5 port luật bán v6: INTAKE2 mục A phải bỏ phần port looks_like_sale (khỏi hai bản).
- Sau Codex: toàn bộ test + sim + pregate + brokersim ngoài sandbox; một cổng ngắn; không đạt thì dừng hỏi chủ dự án.
- Việc phụ: test_deal_edit_bot (ghim fake_now) và test_api_reads (ngày 10) đỏ theo ngày, giao Codex sửa, không đụng tệp FWDFIX.

## Cập nhật tối 31/10
- df45526 trên main: hai test đỏ theo ngày đã sửa.
- Cổng vòng 5 KHÔNG ĐẠT 1 hồi quy (ghi chú sau cửa sổ); chủ dự án chọn: sửa + một cổng ngắn nữa, sửa ảnh A nhập câu hỏi B ngay trước commit (stray_photos theo tin, nút stray:yes:<id>), dấu & để INTAKE2 + bộ mù 6.
- Test r5 đã sửa: tin bán gõ tay CÓ tính spam event (đề trước của điều phối sai). r4 H2: ghi chú tay có thể ra căn như HEAD.
- Đề Codex: scratchpad codex_fwd_r5d.md. Sau đó cổng ngắn soi: feat_intake dòng 198 + stray.

## FWDFIX XONG 30cbdaa trên main, CHƯA deploy (31/10 tối)
- Prod vẫn aa758db. Sao lưu DB: D:\TrueNest\db_backupsroker_bot-*-before-fwdfix.db (14 căn, integrity ok). Deploy bị bộ kiểm quyền chặn, chờ chủ dự án.
- Số: fwdfix 150; toàn bộ 6465 đạt, 4 đỏ song song, xanh riêng; sim 148/149 chỉ Q30; bài giả lập .coord/brokersim/out_fwd5f. Pregate chưa chạy xong trên bản cuối. Sửa cuối (đảo thứ tự Tin mới) chưa qua cổng, chỉ có 2 test từ bài soát.
- Để lại: Đúng rồi bỏ chú thích; tin xoá mềm vẫn nhận ảnh; guided/web buffer bị Tin mới đè; câu hỏi không ai trả lời ở trong bộ nhớ.
- Kế tiếp: INTAKE2 (Sonnet soi test G12, thêm dạng BÁN & CHO THUÊ + bộ mù 6), UIPOLISH7, Multicity, rà tổng, Q30.

- 31/10 22:06 Calgary: đã deploy 30cbdaa, Prod khớp main, 0 lỗi log sau khởi động (8 giây đầu), 14 căn. Chờ chủ dự án thử Telegram thật.
