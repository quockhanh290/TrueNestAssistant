# OPSACT lượt 3–5: kế hoạch (phiên opsact-3-5, 23/11/2026)

Gốc: nhánh `claude/opsact-3-5-953674` = main `0827e8ef` (đã có lượt 1, 2, 2b, 2c).
Đặc tả: `.coord/opsact/spec.md` mục 4–7. Câu chữ mới: `.coord/opsact/texts-3-5.md` (CHƯA DUYỆT).

## 1. Tín hiệu và lệnh: đã lên main / còn lại

| Mã | Nội dung | Trạng thái |
|---|---|---|
| khung | `db/ops_act.py`, `account/ops_act.py` scan/act, `send_ops_sync`, CLI `act-scan`/`act`, handler `act:` bot ops, timer ops-act | main `c76ec97b` |
| S07a/S07b/S08/S09 | bill chờ, Premium chờ, Premium sắp hết, nợ phí 7/30 ngày | main `c76ec97b`, 2b `ff6f1543`, 2c `0827e8ef` |
| S01 | AI ≥60% trần trước 12:00 VN | còn → lượt 3 |
| S02 | AI chạm trần tổng | còn → lượt 3 |
| S03 | tài khoản mới <3 ngày chạm trần riêng/pool new | còn → lượt 3 |
| S04 | /s/ chạm trần dịch (+ cột token ở `ai_calls`) | còn → lượt 3 |
| S05 | bị khoá/mute tự động | còn → lượt 3 |
| S06 | báo căn ảo, phạt hiệu lực/chờ duyệt | còn → lượt 3 (nút Ẩn căn thêm ở lượt 5) |
| C02 | khoá/gỡ khoá tài khoản | còn → lượt 3 |
| C03 | nâng trần AI hôm nay (+50%, 1 lần/ngày, hết 0:00) | còn → lượt 3 |
| C04 | tắt dịch một link /s/ | còn → lượt 3 |
| — | khoá/gỡ khoá AI một tài khoản tới 0:00 | còn → lượt 3 |
| C07 | hủy phạt (gọi `db.share.revoke_report_penalty`) | hàm có sẵn; nối nút → lượt 3 |
| S12a/S12b | SSH lạ / SSH còn nhận mật khẩu | còn → lượt 4 |
| S13 | WEBAPP_DEV bật | còn → lượt 4 |
| S15 | tin kẹt >10 phút | còn → lượt 4 |
| S16/S17 | web chậm p95 / 5xx | còn → lượt 4 |
| S18 | thử khôi phục trượt | còn → lượt 4 |
| S19b | dịch vụ im | còn → lượt 4 |
| C11 | khởi động lại / xem log / lùi bản / thử khôi phục từ nút OPSACT | còn → lượt 4 |
| S20 | cặp kho chờ chấm >3 ngày | còn → lượt 5 |
| S22/S23/S24/S28 | câu hỏi trùng hết hạn / ảnh lỗi / AI tuần / doanh thu | còn → lượt 5 |
| — | "Việc hôm nay" cuối báo cáo sáng (≤3, có nút) | còn → lượt 5 |
| C08 | ẩn căn / hiện lại (CAS theo trạng thái đã thấy) | còn → lượt 5 |

## 2. Chia lượt theo tệp (không hai lượt cùng sửa một tệp)

Lượt 3 mở rộng `account/ops_act.py` thành sổ đăng ký: mỗi mô-đun tín hiệu khai `READERS`, `TEXTS`, `LABELS`,
`ACTIONS` (hàm làm + có hỏi lại không + nút hoàn tác). `ops_act` nạp danh sách cố định
`ops_signals_money, ops_signals_ai, ops_signals_system, ops_signals_data`, mô-đun chưa có thì bỏ qua.
Nhờ vậy lượt 4 và 5 không phải sửa `account/ops_act.py`.

| Lượt | Tệp |
|---|---|
| 3 | `account/ops_act.py` (sổ đăng ký + nút hoàn tác trên dòng `done`), mới `account/ops_signals_ai.py`, mới `db/ai_budget_overrides.py` (khoá AI theo người, nâng trần hôm nay, tắt dịch theo link), `ai/ai_budget.py` (một hàm trần hiệu lực, đọc khoá AI, cột `share_token`), `ai/translate.py` (`public_visitor(ip, token=None)`), `db/spam.py` (`admin_lock`/`admin_unlock`, kiểm admin trong hàm), `db/settings.py` (chỉ thêm 3 khoá REGISTRY), `webapp/share.py` (1 dòng truyền token), tests |
| 4 | mới `account/ops_signals_system.py`, `deploy/vps/ops_bot/ops_bot.py` (kết quả `act` loại "chạy lệnh opsctl đã có", hỏi lại), `deploy/vps/truenest-ops-act@.service` (`SupplementaryGroups=systemd-journal`), `deploy/vps/README.md`, tests |
| 5 | mới `account/ops_signals_data.py`, `tgkit/ops_report.py` ("Việc hôm nay", S22/S24/S28 trong báo cáo), `db/ops_act.py` (hàm đọc việc mở theo thứ tự mảng), ẩn/hiện căn bằng UPDATE có điều kiện trong `account/ops_signals_data.py` (không sửa `db/listings.py`), tests |

Tệp ngoài danh sách được giao mà lượt 3 cần: `ai/translate.py`, `db/spam.py`, `db/settings.py`, `webapp/share.py`
(đã hỏi điều phối). `db/ai_budget_overrides.py` khớp mẫu `db/ai_budget*`.

## 3. Tín hiệu còn phải ghi thêm dữ liệu (chưa đo được, không làm ở 3–5)

| Mã | Thiếu gì | Cần ghi ở đâu |
|---|---|---|
| S10 người lạ gọi API Quản trị | 403 không ghi người gọi | `webapp/api_admin.py` |
| S11 dò đăng nhập theo IP | log không có IP | `webapp/server.py:_unauthorized` (tệp cấm lúc này) |
| S14 đổi danh sách không giới hạn | không có mốc cũ | băm danh sách trong `OPS_ALERT_DIR` |
| S19 deploy đạt/trượt | chỉ in ra màn hình | cuối `deploy/vps/deploy.sh` |
| S21 AI lùi về bộ đọc luật | `ai_calls.ok` luôn 1 | các module gọi `settle` |
| S25 Google Maps | không có bộ đếm | `geo/map_google.py` |
| S26 R2 | không có bộ đếm | `r2_tool.py` sau khi có khoá R2 |
| S27 giá VPS | không có giá | Khanh nhập |
| chặn IP Cloudflare | [Khanh] để sau | tên miền + token |

## 4. Mặc định đang dùng, Khanh chưa quyết (theo spec)
+50% trần AI trong ngày · S03 = pool new giao tài khoản tạo <3 ngày · S16 p95 >3 s trên ≥20 yêu cầu ·
S17 ≥5 lỗi 5xx/10 phút · S23 ≥5 ảnh lỗi/giờ · S28 doanh thu = phí TrueNest đã thu.

Điều phối giữ 23/11: tắt dịch link dùng nhiều nhất không mở lại dịch cho link khác trong ngày khi trần /s/ đã chạm
(tiền đã tiêu; mai trần mới). Mặc định phiên đặt (điều phối nhận, báo Khanh khi nộp lượt 3): S06 chỉ báo phạt đã áp,
báo cáo căn ảo chờ duyệt sang lượt 5; gỡ khoá tài khoản hỏi lại và đưa số vi phạm về 0. `db/ops_stats.py` (chỉ `_budget`)
được điều phối OK.

## 5. Tiến độ
- lượt 3: code 8af76cf6 (Sonnet, ngoại lệ Khanh duyệt khi Codex hết hạn mức), gộp main 2e10d229; r3 147 đạt + 1 skip (trước 147 đỏ), r2 892, tầng nhanh 1.182, tests -n 4 3.958 + 2 đỏ đã biết. Nộp điều phối 23/11.
- lượt 4: code 0de52c6d (Sonnet, Khanh duyệt), gộp main 345709a1; r4 193 đạt (trước 164 đỏ), r2+r3 1.039 + 1 skip, tầng nhanh 1.182, tests -n 4 4.050 + 2 đỏ đã biết. Nộp điều phối 23/11.
- lượt 5: code bed41827 (Sonnet, Khanh duyệt; phiên sửa 2 test), gộp main e5b02b45 = 51f147a2; r5 50 đạt (trước 47+3 đỏ), cả opsact r2–r5 1.292 + 1 skip, tầng nhanh 1.182 + 5 skip, tests -n 4 4.050 + 2 đỏ đã biết (u1b, u1b2). Test kho tự dựng căn đủ chuẩn thẻ (harness kho_public chưa theo KHO-RULE). Bản thử VPS đặt OPS_HOST_ENV=staging (điều phối), khác mặc định prod đã duyệt. Nộp điều phối 23/11.

## 6. Bổ sung cho người code tiếp lượt 3 (từ test lượt 4, 23/11)
- Lượt 3 thêm luôn `keep` và `run` vào `account/ops_act.py` theo spec-4 mục 6, để lượt 4 khỏi sửa lại tệp này.
- Bỏ dòng xếp `admin_action_notice` payload `{}` khi kết quả hành động không có `notice` (bản WIP e547d41b, quanh dòng 358–360).
- Khanh duyệt 23/11 (popup qua điều phối) 3 mặc định lượt 4: nút Xem log không hỏi lại; OPS_HOST_ENV mặc định prod
  (bản thử không báo SSH trước khi cắt prod); sau khi chạy lệnh tin vẫn mở và giữ nút.
- Khanh duyệt 23/11 (popup qua điều phối) 4 mặc định lượt 5: Việc hôm nay cuối báo cáo + việc có nút thành tin riêng;
  doanh thu theo ngày chốt, bỏ deal miễn phí, CHƯA thêm paid_at ("thu trong 24 giờ" để sau); căn ảo chờ duyệt ≥24 giờ mỗi căn
  một tin + Ẩn căn/Hiện lại; ảnh lỗi ≥5/giờ, tối đa 1 tin/ngày. Lượt 5 chỉ code sau khi lượt 3 nộp và điều phối gộp.
- Điều phối 23/11 (phiên kho đo trên a735c4f0): /api/kho chỉ lấy status='submitted' (db/public_stock.py:72–77), nên căn ẩn
  không lên kho. Việc lượt 5 phải thêm: test chấp nhận "Ẩn căn → biến khỏi /api/kho, link cũ /kho/<id> không lộ dữ liệu"
  (chỉ đọc db/kho*; link cũ lộ dữ liệu thì báo điều phối, không sửa db/kho*). Viết test này trước khi code lượt 5.
- Khanh duyệt 23/11 lượt 3: S06 chỉ phạt đã áp; gỡ khoá hỏi lại + vi phạm về 0; giữ câu "Không hoàn tác được." mọi nút;
  "Sonnet code ngay" lượt 4.
