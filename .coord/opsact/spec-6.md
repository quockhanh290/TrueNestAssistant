# OPSACT lượt 6 — hợp đồng (S10, S11, S14, S19, S21, S25; S26 và S27 không làm)

Gốc: `spec.md` mục 0, 2; `spec-3.md` (sổ `MODULES`: `READERS`, `TEXTS`, `LABELS`, `ACTIONS`); `spec-4.md` mục 1, 4 (đọc log, nút `Xem log`).
Nhãn: **[mặc định lượt 6]** = người viết chọn, Khanh chưa quyết. **Không đụng luồng bot môi giới / bot khách**:
chỉ sổ ghi (log, bảng đếm, cờ `ok`), không đổi nhánh chạy.

Tệp: mới `account/ops_signals_gaps.py`; sửa `account/ops_act.py` (thêm vào `MODULES`), `db/ops_act.py` (bảng đếm),
`webapp/server.py` (`log_request`, tối thiểu), `geo/map_google.py` (đếm), 7 mô-đun `ai/*` (truyền `ok`), `deploy/vps/deploy.sh`.

## 1. Nguồn dữ liệu mới

| Mã | Nguồn ghi | Cách ghi |
|---|---|---|
| S10, S11 | `webapp/server.py:log_request` | mã 401/403 trên đường `/api/…` → một dòng riêng logger `webapp.security`, mức WARNING: `sec {mã} ip={IP đã che} tg={id hoặc -} {path}`. Dòng `webapp.access` giữ nguyên chữ (bộ đọc S16/S17 bám vào nó). IP lấy bằng `_client_ip()` (chỉ tin `CF-Connecting-IP` từ proxy tin cậy), **che nhóm cuối** (`203.0.113.x`, như `mask_ip`); IP đầy đủ không vào log (luật 0.10). `tg` = `_auth_user["id"]` nếu có chữ ký hợp lệ |
| S14 | tệp `{OPS_ALERT_DIR}/unlimited-ids.sha` | một dòng: sha256 của danh sách id (số, sắp tăng, nối bằng `,`); **không lưu id**. Mốc tạo lần quét đầu tiên (không báo); đổi mốc chỉ bằng nút `Đúng là tôi` |
| S19 | tệp `{OPS_ALERT_DIR}/deploy-{env}.json` | `deploy.sh` ghi cuối mỗi lần chạy (thành công hoặc hỏng): `{"hash","env","at","result":"ok"\|"fail"}`; ghi tạm rồi `mv` (nguyên tử); lỗi ghi không làm deploy hỏng (`\|\| true`). `OPS_ALERT_DIR` mặc định `$TN_VAR/ops/alerts` |
| S21 | `ai_calls.ok` | 7 nơi gọi `ai_budget.settle` truyền `ok=False` khi lời gọi API **không cho kết quả dùng được** (ngoại lệ, mã HTTP lỗi, JSON hỏng, thiếu `content`); `ok=True` chỉ khi có kết quả. Không đổi giá trị trả về của hàm nào |
| S25 | bảng `ops_counters(name TEXT, day TEXT, n INTEGER, PRIMARY KEY(name,day))` | `geo.map_google.static_url` cộng 1 cho `maps_url` (ngày VN) mỗi URL ký trả được; lỗi ghi bị nuốt, không bao giờ làm hỏng hàm gọi |

## 2. Tín hiệu — `account/ops_signals_gaps.py`

| Mã | `signal` | `key` | Đúng khi | `stale` khi |
|---|---|---|---|---|
| S10 | `admin_stranger` | `admin_stranger:{tg}:{ngày VN}` | trong 24 giờ qua có ≥ 1 dòng `sec 403` đường `/api/admin/…` của tài khoản `tg` (≠ admin) | ra khỏi cửa sổ |
| S11 | `login_probe` | `login_probe:{IP đã che}:{ngày VN}` | trong 10 phút qua ≥ **20** dòng `sec 401` cùng IP đã che **[mặc định lượt 6; đo 26 dòng 401 trong cả 8 ngày staging]** | < 20 |
| S14 | `unlimited_changed` | `unlimited_changed:{8 ký tự đầu của băm mới}` | mốc có sẵn và băm hiện tại ≠ mốc (đọc `os.environ["UNLIMITED_TELEGRAM_IDS"]` lúc quét: chỉ các mục là số nguyên dương, bỏ khoảng trắng, sắp tăng; **không** gộp `ADMIN_TELEGRAM_ID`) | băm = mốc (sau `Đúng là tôi`, hoặc env sửa về cũ) |
| S19 | `deploy_fail` | `deploy_fail:{env}:{hash}` | `deploy-{env}.json` có `result="fail"`, `at` trong 24 giờ qua | tệp đổi sang `ok`, hoặc quá 24 giờ |
| S21 | `ai_fail` | `ai_fail:{ngày VN}` | `ai_calls.ok=0` có `called_at ≥ now−3600`: ≥ **5** dòng **[mặc định lượt 6]** | < 5 |
| S25 | `maps_usage` | `maps_usage:{ngày VN}` | `ops_counters` `maps_url` hôm nay ≥ `OPS_MAPS_DAILY_LIMIT` (mặc định **1000**) **[mặc định lượt 6]** | dưới ngưỡng / sang ngày |

Tín hiệu của cả máy: không có (mỗi env đọc nguồn của env mình). S10/S11 đọc `webapp.log` bằng `_log_lines` của `ops_signals_system`.
`data`: S10 `{"tg","n","path"(đường gần nhất),"ip"(đã che)}`; S11 `{"ip","n"}`; S14 `{"n_now"(số id),"n_was"?}` — **không số id nào, không băm đầy đủ**
(không có `n_was`: mốc chỉ giữ băm); S19 `{"hash","env","at"}`; S21 `{"n","total"(lời gọi 1 giờ qua),"module"(module nhiều lỗi nhất)}`; S25 `{"n","limit"}`.

## 3. Câu chữ tin admin (chữ thuần, ba đoạn nối `\n\n`, đoạn 4 là nút) **[mặc định lượt 6 — CHỜ KHANH DUYỆT]**

| Mã | Đoạn 1 | Đoạn 2 | Đoạn 3 |
|---|---|---|---|
| S10 | `🚷 Có người không phải Khanh gọi API Quản trị: tài khoản {tg}, {n} lần.` | `Nếu bỏ mặc: có thể là người đang dò quyền để vào trang Quản trị.` | `Nên làm: xem log; nếu tài khoản lạ thì khoá tài khoản đó.` |
| S11 | `🔑 IP {ip} bị từ chối đăng nhập {n} lần trong 10 phút.` | `Nếu bỏ mặc: người lạ có thể đang dò chữ ký đăng nhập, làm web chậm.` | `Nên làm: xem log; nếu còn tăng thì chặn IP ở Cloudflare.` |
| S14 | `🔓 Danh sách tài khoản không giới hạn vừa đổi, giờ có {n_now} tài khoản.` | `Nếu bỏ mặc: tài khoản lạ có thể dùng AI không hạn mức, tốn tiền.` | `Nên làm: kiểm lại tệp cấu hình; đúng ý Khanh thì bấm xác nhận.` |
| S19 | `🚢 Deploy {hash} ({env}) hỏng lúc {HH:MM dd/mm}.` | `Nếu bỏ mặc: bản mới không chạy; có thể đã quay lại bản cũ.` | `Nên làm: xem log, sửa rồi deploy lại.` |
| S21 | `🤖 {n}/{total} lời gọi AI hỏng trong 1 giờ qua.` | `Nếu bỏ mặc: bot trả lời bằng bộ luật cũ, hiểu tin kém hơn.` | `Nên làm: xem log; kiểm khoá và hạn mức Anthropic.` |
| S25 | `🗺️ Bản đồ Google đã ký {n} ảnh hôm nay (ngưỡng {limit}).` | `Nếu bỏ mặc: hoá đơn Google có thể tăng.` | `Nên làm: xem hoá đơn Google, tắt bản đồ nếu bất thường.` |

Test so nguyên văn đoạn 1; đoạn 2, 3 chỉ kiểm tiền tố `Nếu bỏ mặc: ` / `Nên làm: `.

## 4. Nút

| Tín hiệu | Chữ | Mã | Hỏi lại | Sau khi bấm |
|---|---|---|---|---|
| S10, S11 | `Xem log` | `logs` | không | `keep`, `run={"op":"logs","target":"web"}` |
| S14 | `Đúng là tôi` | `ack` | không | ghi mốc = băm hiện tại, `done` |
| S19 | `Xem log` | `logs` | không | `keep`, `run={"op":"logs","target":"web"}` |
| S21 | `Xem log` | `logs` | không | `keep`, `run={"op":"logs","target":"broker"}` |
| S25 | `Xem hoá đơn Google` | nút `url`: `("Xem hoá đơn Google", {"url": "https://console.cloud.google.com/billing"})` | — | mở trang (không qua `act`) |

`Bỏ qua` do `ops_act` thêm hàng cuối. Nút `url` đi qua `_buttons` như nút `web_app` (dict giữ nguyên); `send_ops_sync` vẽ `{"text": chữ, **dict}`.

## 5. Không làm, và vì sao

- **S26 (R2)**: cần khoá R2 để hỏi dung lượng; khoá chưa có. Không thêm bộ đếm giả.
- **S27 (giá VPS)**: chờ Khanh. **Chặn IP Cloudflare**: cần token + tên miền; tin S11 chỉ khuyên.
- `Lùi bản`/`Khởi động lại` không thêm vào S19: `deploy.sh` đã tự quay về bản cũ khi hỏng.

## 6. Còn mở

1. **[chưa kiểm]** user chạy `deploy.sh` (truenest) có ghi được `/var/lib/truenest/ops/alerts` không; ghi lỗi thì không có S19 (deploy vẫn chạy).
2. **[chưa kiểm]** `webapp.log` xoay vòng thế nào; S11 chỉ đọc 10 phút, S10 24 giờ (đuôi 8 MB như `_access_rows`).
3. Ngưỡng S11 (20/10 phút), S21 (5/giờ), S25 (1000/ngày) là phỏng đoán của người viết, không có số đo nền đủ (S25 chưa có dữ liệu: bộ đếm mới).
4. `ok=False` ở `ai/*` nghĩa là "không có kết quả dùng được", không phân biệt lỗi API với trả lời rác; đủ cho S21 (lùi về bộ luật).
