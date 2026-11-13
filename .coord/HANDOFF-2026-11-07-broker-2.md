# Bàn giao luồng môi giới — 07/11 17:30 Calgary

Prod = main = 0ab7a90 (1 bot + 1 renter bot + 1 webapp, /v2/ 200).

## Xong hôm nay (đã xác minh)
- GUIDEDPHOTO + LONEVIDEO: Telethon btn17/btn18 ĐẠT, đã dọn.
- Bộ đo tgtrial: card_s neo ở thao tác cuối, thêm scenario_s (eaf12c3).
- Đo tải ảnh thật (f5b540e, scripts/dev/photo_measure): ~6 s/ảnh tuần tự (R2 3,5 s), ~1,2 ảnh/s song song; 8/72 file_id lỗi cố định (dữ liệu, không phải tải). Khoá R2 measure-0711 đã xoá hết.
- SOFTSTOP2 94223d8: dừng êm chờ cả hàng update.
- CONFIRMRESEND c9cdad3: thẻ treo sau khởi động lại gửi lại 1 lần kèm câu nhắc.
- PRICEFIX 0ab7a90: quét mù 247 bài đổi giá trên rental.db: 214 mới đúng, 0 cũ đúng, 3 cả hai sai, 30 không rõ. Sets G/U/L/B/S 112/78/26/28/106 → 40/8/13/12/0. money2 baseline sửa 12 bài (Khanh duyệt popup).

## Bỏ / để sau
- RLPRIO (làn ưu tiên trong bộ hãm 30/s): harness xấu hơn main, không commit (cây TrueNestLAG giữ bản thử).
- Nghẽn 100 người dồn: chờ hàng update (32 khe, ~70% T_ack p95). Đo lúc CPU 79–99% nên số tuyệt đối chưa tin; đo lại khi CPU rảnh trước khi sửa.

## Còn mở (Sonnet code, điều phối kiểm — Khanh 07/11)
1. Album → nháp khi bot khởi động lại giữa album (_media_groups chỉ RAM, feat_intake.py).
2. RID50: DB thử từ RID qua AI + bảng đáp án.
3. Việc nhỏ: ghi sự kiện chờ cho cổng inbox; luật dấu của guess_client_area; test fwdfix OUTSIDE=6 s (tests/acceptance/fwdfix/test_fwdfix.py:38); đột biến G3.
4. PRICEFIX phụ: 3 bài cả hai sai (28583779024608967 "5x,000,000", 28666237363029799 "| 12.5M", 28774242985562569 "💶20") — chưa ai sửa.

## Đỏ có sẵn (không do luồng này)
guessask 6, photoack 3, netfail 1, compare_round4 2, test_small_bot 2, test_web_wiring_19_10:96 (từ 569fa92 REDESIGN). Cây làm việc thiếu .coord/fwdfix/sim/corpus.json thì 11–13 tệp lỗi thu thập; test_intake_matrix.py chạy > 10 phút.

## Chờ Khanh
Thử iPhone, bật notify_match cho Kevin, mời ≤ 5 môi giới, tên miền K2, sao lưu K3.

## Phiên khách thuê
Giữ 19:50–22:15 Calgary 07/11: không start-all, không Telethon.
