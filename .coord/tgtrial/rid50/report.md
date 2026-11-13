Đã tạo [rid_pick.py](D:/TrueNest/TrueNestTGT/scripts/dev/tgtrial/rid_pick.py) và [test_rid_pick.py](D:/TrueNest/TrueNestTGT/scripts/dev/tgtrial/test_rid_pick.py); không commit, không sửa mã sản phẩm.
Đã xuất [cases.jsonl](D:/TrueNest/TrueNestAssistant/.coord/tgtrial/rid50/cases.jsonl): 50 RID duy nhất, schema hợp lệ, không chứa URL Facebook.
Kiểu gửi: album→chữ 8; chữ→album 6; chỉ chữ 6; album kèm chú thích 30.
Nhãn: ≥2 giá 8; studio 5; USD 5; phường cũ 5; ngày/đêm 4; trùng 4 cặp/8 bài; không phải cho thuê 4.
Hạn ngạch nhãn thiếu: 0. Chỉ chữ dư 2 vì các bài đặc biệt không có URL ảnh.
Ảnh: tải được 0; lỗi 238 — môi trường bị chặn kết nối tới R2. Không thay bằng ảnh giả.
Test riêng: `BOT_DB_PATH=<temp> python -m unittest scripts.dev.tgtrial.test_rid_pick -v`
Kết quả: `Ran 3 tests ... OK`; toàn bộ `tgtrial`: `Ran 9 tests ... OK`; mutation: 3/3 test chuyển đỏ.
`run_trial.py` hiện chưa hỗ trợ `--cases`, nên chưa có lệnh hợp lệ để chạy JSONL này; parser chỉ nhận `--all`, `--only`, `--cleanup`.
Khi bổ sung chế độ cases, nên giãn tối thiểu 65 giây giữa hai bài để vượt cửa sổ gom tin hiện có.

```text
PASS C1 changed files: .coord_trial_list.md, scripts/dev/tgtrial/rid_pick.py, scripts/dev/tgtrial/test_rid_pick.py [0.62s]
PASS C2 per-file run: {} [0.00s]
PASS C3 clean Git clone ([]) [9.88s]
PASS C4 runxfail [0.00s]
PASS C5 manual merge [0.12s]
PASS C6 fake asserts [0.00s]
SKIP C7 claims: no --claims [0.00s]
PASS C8 separation exit=0: warning: unable to access 'C:\Users\quock/.config/git/ignore': Permission denied
warning: unable to access 'C:\Users\quock/.config/git/ignore': Permission denied
warning: unable to access 'C:\Users\quock/.config/git/ignore': Permission denied [4.03s]
PASS C9 pronoun scanner diff [0.02s]
```