CONCUR r5 tiếp tục đúng điểm dở; không pregate, không commit.

- Đưa lên main: áp 3-way sạch lên cây vật lý `f8cceb4`, không có conflict marker; giữ nguyên TRIALFIX/PHOTOINV-2 và chỉ cộng phần CONCUR. Hiện cây vật lý đã theo main `5bf41fe` + diff CONCUR; metadata HEAD vẫn `2b8a6c3` đúng yêu cầu.
- Tệp CONCUR: `bot.py`, `db/__init__.py`, `db/core.py`, `db/send_queue.py`, `locations.py`, `scripts/e2e/runner.py`, `tests/conftest.py`, `tests/test_deal_edit_web.py`, `tests/test_deal_parity.py`, `tests/test_flows.py`, `tests/test_renter_db.py`, `tests/test_send_parity.py`, mới `concurrency.py`.
- Lớp thay đổi: `concurrency.py`, `db/core.py`, `db/send_queue.py` thuộc hạ tầng/domain; `bot.py` điều phối UI; còn lại là adapter hoặc kiểm thử.
- KIỂM (`-n 12`, gồm mọi test nhắc tệp sửa + trialfix/photoinv): `5628 passed, 11 failed, 31 xfailed, 541 subtests passed` trong 14:06.
- Chạy riêng: `53 passed, 10 failed`; cả 10 lỗi cùng tái hiện trên main `f8cceb4`. Lỗi `test_renter_db` còn lại xanh khi bỏ metadata Git tạm. Không có regression CONCUR mới.
- ĐO: baseline `f8cceb4`; candidate `5bf41fe + CONCUR`.
- Máy bận liên tục quá 20 phút, 08:50–09:12. Mẫu cuối 55 giây: PID 49252 dùng 34,94 giây CPU; PID 29440 dùng 11,22 giây.
- Harness chưa được phép bắt đầu; số lượt hợp lệ: `0`. Vì vậy chưa thể kết luận đạt cổng T_ack/T2_net.

Artifact: [summary.md](D:/TrueNest/TrueNestCC/_mb_gate_v5/summary.md) và [status.json](D:/TrueNest/TrueNestCC/_mb_gate_v5/status.json).