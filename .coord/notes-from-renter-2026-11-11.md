# Ghi chú từ phiên khách thuê cho các luồng khác — 11/11

Ca đỏ có SẴN trên main, không do luồng khách gây ra (đã chạy lại trên bản main sạch để phân loại):
- tests/test_changed_by_sources.py::test_every_literal_source_reaching_the_rules_is_known — nguồn 't1' (chuỗi hỏi S9B T1) chưa khai
  trong danh sách nguồn. Chủ: phiên khách thuê + phiên môi giới đồng ý tên nguồn; sửa 1 dòng khai.
- 15 tệp test nhập tin (bf2, dupupdate x2, fwdfix x4, intake2 x4, intake3, latephoto, trialfix_r6) lỗi thu thập vì thiếu
  tests/fwdfix/sim/corpus.json (không có trong git) → các test này không chạy trên máy này. Chủ: phiên môi giới.
- test_gate_prep full_cache x2, pregate_clean x2: đỏ khi TEMP dài ("Filename too long"); dùng TEMP ngắn C:\tmp\...
- test_web_photo_upload 2 ca chập chờn (WinError 10053).

BANDHOUR (phiên môi giới) đụng db/share.py: khi merge báo phiên khách; luồng khách gần nhất sửa share.py ở RUIFIX7 (data-pet-note, data-fit-note).
