# Bàn giao TIERSPLIT 06/12 (nhánh claude/tiersplit-0612, chưa push, chưa merge)

## Đã xong (trong commit này)
- Dashboard thống kê → Premium: `db/gate.py` thêm tính năng `dashboard` (premium) + tên «Thống kê Dashboard"; công tắc admin tự sinh `TIER_PREMIUM_DASHBOARD` (mặc định bật).
  `webapp/api.py` get_today: Free → `trends=None`, `month_summary=None`, `dashboard_locked` = lời từ chối gói chung; dữ liệu trang chính giữ nguyên.
  `webapp/static/v3/pages-hub.js` + `v2/pages-hub.js`: màn Dashboard hiện khối nâng cấp sẵn có (UI.tierPrompt) khi `dashboard_locked`.
  Ghi deal / danh sách deal giữ Miễn phí (`commission` = free). Pilot + dùng thử cá nhân vẫn mở.
- Liên MG Free (Khanh chốt): ĐĂNG 3 lần trọn đời (giữ `xbroker_post` = 3); NHẬN không giới hạn: `db/trial.py` TRIAL_TIER["xbroker_match"]="free"
  (check_trial trả (True,-1), không trừ lượt); `db/matching.py` receiver_may_get_lead trả (True, None) → tin báo khách không còn dòng «còn N lượt thử».
- Đã hoàn lại bản 10/10 (db/trial.py, db/xbroker.py, db/match.py, chữ trong webapp/api.py về như cũ).

## Test
- `python -m pytest tests/test_tiersplit_0612.py --timeout=120 -q -p no:cacheprovider` → 14 qua.
- Đột biến (bản Dashboard): bỏ cổng API / dashboard=free / bỏ kiểm JS v3 / không ẩn month_summary → đều đỏ.
- Gate/xbroker/planrules: 159 qua, 14 skip (test giữ luật cũ «Free nhận 3 lượt», đánh dấu skip có lý do).
- Dashboard liên quan: 776 qua; 7 đỏ TestTodayTrends đã sửa (MG trong test thành Premium) → test_v3_n1fix 42 qua;
  2 đỏ tests/acceptance/redesign/test_redesign_r2b2.py (db/broker_page.py import webapp, KeyError building_name) không đụng tệp của lượt này, chưa đối chứng trên main.
- Tầng nhanh: xem báo cáo cho điều phối (chạy song song lúc commit).
- Sửa tệp dùng chung webapp/api.py → điều phối chạy tầng 2.

## Còn lại / chờ Khanh
- Câu chữ landing/Điều khoản + thẻ gói trong app (db/brokers.py plan_cards) chưa sửa, chờ duyệt (đề xuất trong báo cáo điều phối).
- Câu «Đã dùng hết 3 lượt thử liên môi giới» (nhận) giờ không còn đường tới; chưa xoá.
- Lỗi sẵn có: db/match.py consume_first_proposal_trial gửi text_vi = "trial_exhausted" (truyền tên loại thay mẫu câu) — nay không còn chạm vì nhận không giới hạn.
- /matchstats (bot) và thống kê ở Hồ sơ (deals_this_month, share_views) chưa gắn cổng: chờ Khanh quyết có tính là «thống kê» không.
