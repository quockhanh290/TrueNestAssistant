# Bàn giao luồng môi giới — 07/11/2026

## BẮT BUỘC cho phiên mới: báo cáo trước, chưa làm gì
Đọc tệp này xong thì việc đầu tiên là báo cáo Khanh bằng tiếng Việt (ngắn): trạng thái hiện tại,
những gì đang chờ Khanh, và việc định làm tiếp. Không sửa code, không commit, không chạy
start-all hay lượt thử, cho tới khi Khanh trả lời đồng ý.

## Trạng thái
- main = 8d97d0c, đã deploy (start-all: bot dừng êm, 2 bot + 1 webapp).
- Code luồng môi giới: XONG. Thử Telegram thật btn13 + btn15 (có 2 lần khởi động lại giữa lượt): 9/9 ĐẠT, 0 trục trặc, đã dọn.
- Commit hôm nay: 2c89764 TESTFIX, f101005 SOFTSTOP, 05bc961 RESTARTJOIN, 8d97d0c GUIDEDPHOTO + LONEVIDEO + TESTFIX2.
- R26 trên 8d97d0c (112 tệp, chạy riêng từng tệp): chỉ còn c1a/c1b đỏ (26 + 62 ca, đỏ từ trước, không thuộc luồng môi giới).

## Chờ Khanh
1. Thử trên điện thoại.
2. Sau đó: `python cleanup_trial.py --notify-match on` cho Kevin (9119079238). Hiện notify_match đang TẮT.
3. Mời tối đa 5 môi giới.

## Ghi chú cho phiên sau
- Phiên khách thuê dùng chung phiên Telethon tg_trial và tự chạy start-all. Kiểm không ai đang chạy lượt thử trước khi khởi động lại bot.
- Không chạy lớp test bằng script tay sau khi đã import module app (setUp xoá broker_bot.db thật). Đột biến thì chạy qua pytest.
- Lượt thử: `run_trial.py --all --log .coord/tgtrial/btnN.jsonl`; dọn bằng `cleanup_trial.py --since <sinceN> --broker 9119079238 --db broker_bot.db --apply`.
- c1a/c1b đỏ: chưa ai đào, thuộc luồng khách thuê / C1.
