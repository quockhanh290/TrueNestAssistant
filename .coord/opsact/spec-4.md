# OPSACT lượt 4 — hợp đồng (Bảo mật + Tin cậy: S12a, S12b, S13, S15, S16, S17, S18, S19b, C11)

Gốc: `.coord/opsact/spec.md` mục 0, 2, 5, 8 và hợp đồng lượt 3 `.coord/opsact/spec-3.md` (sổ đăng ký `MODULES`,
mỗi mô-đun khai `READERS`, `TEXTS`, `LABELS`, `ACTIONS`). Nhãn: **[mặc định]** = của spec.md, **[mặc định lượt 4]** =
người viết test chọn, Khanh chưa quyết, **[chưa kiểm]** = phải đo trên VPS. Test chấp nhận:
`tests/acceptance/opsact/test_opsact_r4_*.py` + `opsact_r4_harness.py` (không sửa, không bỏ qua).

Tệp lượt 4: mới `account/ops_signals_system.py`; sửa `deploy/vps/ops_bot/ops_bot.py`,
`deploy/vps/truenest-ops-act@.service`, `deploy/vps/README.md`. **Cần thêm ở `account/ops_act.py` (tệp lượt 3), xem mục 6.**

## 1. Nguồn dữ liệu (mọi đường đọc qua env hoặc `subprocess.run` argv, test giả được)

| Nguồn | Cách đọc | Đọc lỗi |
|---|---|---|
| journal sshd | `subprocess.run(["journalctl", "-u", "ssh", "--since", "@<giây>", "-o", "short-unix", "--no-pager", "-q"], capture_output=True, text=True, timeout=…, stdin=DEVNULL)`; gọi qua `subprocess.run` (thuộc tính mô-đun), không shell; dòng `<unix.us> <host> sshd[pid]: <tin>`; tự lọc theo giờ | mã ≠ 0 / không chạy được → reader **ném lỗi** (không phải "không có gì") |
| cấu hình sshd | đọc tệp `OPS_SSHD_CONFIG` (mặc định `/etc/ssh/sshd_config`) + mọi `Include` (glob, tương đối với `/etc/ssh`), giá trị **đầu tiên** thắng như sshd, không phân biệt hoa thường; thiếu khoá = mặc định OpenSSH (`PasswordAuthentication yes`) | không đọc được một tệp → ném lỗi. **[chưa kiểm]** quyền đọc `sshd_config.d/*.conf` của user truenest (cloud-init hay đặt 600) |
| khoá quen | env `OPS_SSH_KNOWN_FP`: các dấu vân `SHA256:…` cách nhau bởi dấu phẩy hoặc khoảng trắng | — |
| WEBAPP_DEV | `os.environ["WEBAPP_DEV"] == "1"` (ops-act nạp cùng `/etc/truenest/%i.env` với web) hoặc dòng chứa `WEBAPP_DEV=1 bi bo qua` trong `webapp.log` 24 giờ qua | log không có tệp → chỉ xét env |
| webapp.log | `$TRUENEST_LOG_DIR/webapp.log` (chỉ tệp này, không đọc `.1`); giờ đầu dòng đọc như `ops_report._count_errors` (`time.mktime(strptime("%Y-%m-%d %H:%M:%S"))`, giờ máy) | không có tệp → S16/S17 ném lỗi |
| hàng chờ | DB: `outbox_notifications`, `send_queue`, `renter_message_queue` (bảng không có = 0 dòng) | lỗi SQL → ném lỗi |
| thử khôi phục | tệp đánh dấu `admin_notify._marker("unit:truenest-restore-test.service")` (truenest-alert@ tạo khi unit trượt, mtime = lúc trượt); `$TRUENEST_LOG_DIR/restore_r2.last_ok` (dòng 1 = ngày VN `YYYY-MM-DD`); `subprocess.run(["systemctl", "is-enabled", "truenest-restore-test.timer"], …)` stdout `enabled` | systemctl lỗi → coi như timer không bật |
| im | `tgkit.bot_health.status(kind, now=now)` cho `broker`, `renter` (thư mục `BOT_HEALTH_DIR`); web: marker `web-down:{env}` của `admin_notify check` | heartbeat không có (`known=False`) → không báo |

Đọc marker bằng `Path.exists()/stat()` trên đúng đường `_marker(key)`, không liệt kê thư mục (tên có dấu `:`).

**Tín hiệu của cả máy** (S12a, S12b, S18) chỉ quét khi `TRUENEST_ENV == (OPS_HOST_ENV or "prod")` **[mặc định lượt 4]**:
ops-act chạy một tiến trình mỗi env trên cùng VPS, không chặn thì báo hai lần. `ops.env` đặt `OPS_HOST_ENV=staging`
tới lúc cắt prod (README ghi việc đổi khi cắt prod).

## 2. Tín hiệu

| Mã | `signal` | `key` (một dòng mãi mãi) | Đúng khi | `stale` khi |
|---|---|---|---|---|
| S12a | `ssh_login` | `ssh_login:{tag}:{ngày VN}`; `tag` = `pw` (mật khẩu) hoặc 12 ký tự đầu sau `SHA256:` của khoá lạ | dòng `Accepted password for …` hoặc `Accepted publickey for … SHA256:X` với `SHA256:X` ∉ `OPS_SSH_KNOWN_FP`, trong 24 giờ qua **[mặc định lượt 4]**; so theo **dấu vân**, không theo IP; nhiều lần cùng `tag` cùng ngày = một dòng | ra khỏi cửa sổ 24 giờ |
| S12b | `ssh_password` | `ssh_password:{năm ISO}-W{tuần ISO, 2 số}` theo ngày VN → **tối đa 1 lần/tuần** | `PasswordAuthentication` hiệu lực ≠ `no` | đã đặt `no` |
| S13 | `webapp_dev` | `webapp_dev:{env}:{ngày VN}` | nguồn mục 1 | env về khác `1` và không còn dòng log trong 24 giờ |
| S15 | `queue_stuck` | `queue_stuck:{bảng}:{id dòng kẹt cũ nhất}` (một tin cho mọi bảng, theo dòng cũ nhất) | còn dòng tới hạn chưa gửi quá 600 giây: outbox `sent_at IS NULL AND created_at < now-600`; send_queue `status='queued' AND next_try_at < now-600`; renter_message_queue `sent_at IS NULL AND failed_at IS NULL AND MAX(created_at, next_try_at) < now-600` (tin hẹn giờ tính từ `next_try_at`; `next_try_at=0` thì từ `created_at`) **[mặc định lượt 4]** | dòng đó đã gửi/hỏng hẳn |
| S16 | `web_slow` | `web_slow:{env}:{ngày VN}` | trong 600 giây qua có **≥ 20** dòng được tính và p95 > 3000 ms **[mặc định]**; p95 = hạng gần nhất: phần tử thứ `ceil(0,95·n)` của dãy tăng dần | p95 ≤ 3000 hoặc n < 20 |
| S17 | `web_5xx` | `web_5xx:{env}:{ngày VN}` | ≥ 5 dòng được tính có mã 500–599 trong 600 giây, **bỏ dòng `HEAD … 501`** **[mặc định]** | < 5 |
| S18 | `restore_fail` | trượt: `restore_fail:{int(mtime marker)}`; quá hạn: `restore_fail:overdue:{YYYY-MM VN}` | marker còn; hoặc timer `enabled` và `last_ok` cũ hơn 35 ngày / chưa có **[mặc định lượt 4]** | marker hết / có `last_ok` mới |
| S19b | `service_silent` | `service_silent:{broker|renter}:{int(mốc im)}` (mốc = `failure_started`, không có thì `last_success`); web: `service_silent:web:{int(mtime marker)}` | `status(...)["delayed"]` (im > 5 phút, ngưỡng có sẵn của `bot_health`); marker `web-down:{env}` còn | hết im / marker hết |

Dòng được tính ở S16/S17 (**đây là mẫu của `webapp/server.py:log_request` qua `db/logsetup.FORMAT`**):
`^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),\d{3} INFO webapp\.access \[\d+\] ([A-Z]+) (/\S*) (\d{3}) (\d+)ms$`.
Không tính: dòng WARNING của `log_message` (`127.0.0.1 - code 400, …`), mã `-` (`GET /x - 5ms`), logger khác, dòng
traceback, dòng ngoài cửa sổ. `tgkit/ops_report.py` và `db/ops_stats.py` **không có** bộ đọc thời gian phản hồi (grep `ms`:
không có), nên đây là bộ đọc đầu tiên. **[chưa kiểm]** vì sao số đo 22/11 chỉ 393/2.926 dòng khớp: trước khi bật tin S16 ở
prod, đo lại trên VPS bằng đúng biểu thức này, đếm dòng `webapp.access` không khớp theo dạng (mã `-`, WARNING, khác).
Không có số đó thì p95 chỉ đúng cho phần khớp.

`data` không chứa IP đầy đủ: chỉ `203.0.113.x` (IPv4 bỏ nhóm cuối) hoặc hai nhóm đầu + `::x` (IPv6). Luật 0.10 áp cho
tin, nút, `ops_alerts.data`, `ops_action_log`, `ops_admin_audit`, log.

## 3. Câu chữ tin admin (chữ thuần, bốn đoạn nối `\n\n`; đoạn 4 là nút)

| Mã | Đoạn 1 | Đoạn 2 `Nếu bỏ mặc: …` | Đoạn 3 `Nên làm: …` |
|---|---|---|---|
| S12a | `🔐 Có đăng nhập {user} bằng {cách} lúc {HH:MM}.` (`cách` = `mật khẩu` / `khoá lạ SHA256:{8 ký tự}…`) | `người lạ có thể nắm cả máy chủ.` | `kiểm ngay, đổi khoá nếu không phải Khanh.` |
| S12b | `🔓 SSH còn nhận mật khẩu, {n} lần dò trong 24 giờ.` (`n` = số dòng `Failed password` 24 giờ qua) | `đoán trúng là mất máy chủ.` | `chạy lệnh siết SSH trên máy Khanh.` |
| S13 | `🧪 Chế độ demo đang bị bật ở {env}.` | `một bản code lỗi có thể mở dữ liệu không cần đăng nhập.` | `đặt về 0 rồi khởi động lại web.` |
| S15 | `📮 {n} tin kẹt, cũ nhất {min} phút ({hàng}).` (`n` tổng mọi bảng; `hàng`: `tin môi giới` / `gửi môi giới` / `tin khách`) | `môi giới hoặc khách không nhận tin.` | `khởi động lại bot rồi xem log.` |
| S16 | `🐢 Web chậm: p95 {ms} ms trên {n} yêu cầu.` (`ms` dấu chấm hàng nghìn: `3.500`) | `mini app treo, người dùng bỏ.` | `xem log, khởi động lại web.` |
| S17 | `💥 Web trả {n} lỗi 5xx trong 10 phút.` | `người dùng không làm việc được.` | `xem log, lùi bản nếu vừa deploy.` |
| S18 | `💾 Thử khôi phục trượt lúc {HH:MM dd/mm}.` / `💾 Thử khôi phục quá hạn, lần đạt cuối {dd/mm/yyyy}.` (chưa có: `chưa đạt lần nào`) | `có sao lưu nhưng không chắc khôi phục được.` | `chạy lại rồi xem log.` |
| S19b | `🔇 {dịch vụ} im {min} phút ở {env}.` (`Bot môi giới` / `Bot khách` / `Web`) | `người dùng nhắn không ai trả lời.` | `khởi động lại.` |

Không có câu nào tới môi giới hay khách ở lượt 4 (không outbox, không `admin_action_notice`).

## 4. Nút

| Tín hiệu | Chữ nút | Mã | Hỏi lại | Sau khi bấm | Lệnh (`run`) |
|---|---|---|---|---|---|
| S12a | `Xem đăng nhập` | `ssh_view` | không | giữ `open` (6.1), thêm tới 5 lần đăng nhập gần nhất: giờ VN, cách, dấu vân 8 ký tự, IP đã che | — |
| S12a | `Đúng là tôi` | `mine` | không | `done`; **không** thêm khoá vào danh sách, không đụng sshd/authorized_keys | — |
| S12b | `Đã siết, kiểm lại` | `recheck` | không | điều kiện còn → `failed` (dòng `open`); hết → `stale` (luật chung 2.4-7) | — |
| S13, S16 | `Khởi động lại web` | `restart` | **có** | giữ `open` | `{"op":"restart","target":"web"}` |
| S15, S19b | `Khởi động lại` | `restart` | **có** | giữ `open` | target = bot của hàng/dịch vụ: outbox→`broker`, send_queue→`renter`, renter_message_queue→`renter` (đọc mã `renter/renter_schedule.py`), S19b→`broker`/`renter`/`web` |
| S15, S16, S17, S19b | `Xem log` | `logs` | không **[mặc định lượt 4]** (chỉ đọc; spec mục 5 chỉ đòi hỏi lại cho khởi động lại/lùi bản/thử khôi phục) | giữ `open` | `{"op":"logs","target":…}` |
| S17 | `Lùi bản` | `rollback` | **có** | giữ `open` | `{"op":"rollback","target":null}` |
| S18 | `Thử lại` | `restore_test` | **có** | giữ `open` | `{"op":"restore_test","target":null}` |

- `Bỏ qua` do `ops_act` thêm hàng cuối. S18 **không có** `Xem log`: `opsctl logs` chỉ nhận tên trong registry, unit thử khôi
  phục không có tên đó → không có lệnh trắng để đọc (luật 0.4) **[mặc định lượt 4]**.
- Danh sách trắng (cả hai phía đều kiểm): `op ∈ {restart, logs, rollback, restore_test}`; `target ∈ {web, broker, renter}`
  cho `restart`/`logs`, `null` cho hai op kia. Mô-đun không bao giờ chép chuỗi từ `data` vào `run`: target lấy từ bảng
  cố định theo tín hiệu/hàng; giá trị lạ trong `data` → không trả `run` (`ok=False, kind="failed"`).
- Câu hỏi lại theo 2.4-5: `Xác nhận «<chữ nút>»? Không hoàn tác được.`

## 5. Bot ops (`deploy/vps/ops_bot/ops_bot.py`)

- Kết quả `act` được có thêm khoá `run`; tập khoá hợp lệ: `{ok, kind, text, buttons}` hoặc thêm `run`.
- Chỉ chạy khi `ok=true`, `kind="run"`, mã vừa bấm (bỏ `.ok`) **bằng** `run.op`, và với `restart`/`rollback`/`restore_test`
  mã vừa bấm **kết thúc bằng `.ok`**. Ngược lại hoặc `run` sai danh sách trắng / có khoá khác `op`,`target` → không chạy gì,
  hộp báo `Nút không hợp lệ.`.
- argv do bot tự dựng từ cấu hình, env lấy từ callback (đã qua `ACT_RE`), không lấy chuỗi nào khác từ JSON:
  `restart` → `cfg().opsctl + ["restart", f"{target}-{env}"]` (qua `valid_unit`); `logs` → `cfg().opsctl + ["logs", f"{target}-{env}", "50"]`;
  `rollback` → `cfg().deploy + [previous_release(env), env]` (không có bản trước → báo, không chạy);
  `restore_test` → `cfg().restore + [env, "--latest"]`. Chạy bằng `run_cmd` (argv, không shell, có timeout; dài: `long_timeout`).
- Trước khi chạy: sửa tin bằng `text` + `buttons` của `act`. Sau khi chạy: `audit(update, f"act-run {env} {id} {op} {target} ma={rc}")`;
  `logs` → trả lời tin mới `clip(redact(out))`; lệnh khác → trả lời `{việc} -> ma {rc}` + đầu ra đã che/cắt.
- Bot **không bao giờ** sửa sshd, authorized_keys hay env; không có op nào làm việc đó. Test đọc mã: `ops_bot.py` không
  chứa các chữ `authorized_keys`, `sshd_config`, `chpasswd`, `usermod` (kể cả trong chú thích).

## 6. Cần ở `account/ops_act.py` (tệp lượt 3, chưa có trong spec-3 — điều phối phải chọn: nhắn Codex lượt 3 thêm, hoặc cho lượt 4 sửa)

1. `ACTIONS[...]` có khoá tuỳ chọn `"keep": True`: `run` báo `ok=True` → dòng về `open` (gỡ `acting`, xoá xác nhận,
   không ghi `decided_at`), tin = `TEXTS(data)` + `\n✓ <text của run> · HH:MM dd/mm`, nút = `LABELS(data)` + `Bỏ qua`;
   `ops_action_log.result` = `kind` của run. Không có `keep` → như lượt 3 (`done`).
2. `run` trả thêm `"run": {...}` thì `act` trả `kind="run"` và chép nguyên khoá `run` ra kết quả; CLI `act` in nguyên.

## 7. Unit

`truenest-ops-act@.service` thêm `SupplementaryGroups=systemd-journal` ở `[Service]` (đọc journal sshd không cần root);
giữ `User=truenest`, không thêm `CAP_*`, không `ExecStartPre` chạy root. **[chưa kiểm]** trên VPS: user truenest với nhóm này
đọc được `journalctl -u ssh` (thử `sudo -u truenest -g systemd-journal journalctl -u ssh -n 1`).

## 8. Chỗ spec.md lệch code / còn ngỏ (báo điều phối)

1. Mục 6 trên: lượt 4 cần `keep` + `run` trong `account/ops_act.py`, trái câu "lượt 4/5 không sửa `ops_act.py`" của spec-3.
2. Spec mục 5 viết S12a "đăng nhập root": tin dùng tên user trong dòng journal (root hay user khác đều báo).
3. S12b `Đã siết, kiểm lại` khi đã siết ra `stale` ("không còn đúng nữa") theo luật chung, không có câu "đã kiểm, ổn".
4. S18 chỉ chạy ở `OPS_HOST_ENV`; unit thử khôi phục hiện chỉ chạy prod (`truenest-restore-test.service` nạp prod.env).
5. S15 chưa xét `reminder_log`, `pending_album_photos`, `photo_embed_queue`, `photo_upload_retries` (đo 22/11 liệt kê):
   lượt 4 chỉ ba hàng tin nhắn **[mặc định lượt 4]**. Outbox bị đánh dấu gửi trước khi gửi (đo 22/11) nên tin gửi hỏng không
   thành "kẹt" — S15 không bắt được loại đó.
6. `Xem log` không hỏi lại (khác đề bài điều phối "hỏi lại trước mọi run"): theo spec 0.3 + mục 5 chỉ thao tác có hậu quả.
