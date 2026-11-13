Hoàn tất PHOTOINV-2, không commit và không chạy pregate.

Tệp thay đổi:

- `renter_offers.py`: ký/kiểm link ảnh 1 giờ, kiểm lại quyền đề xuất.
- `webapp/api_renter.py`, `webapp/server.py`: cấp và phục vụ ảnh Telegram cho khách thuê.
- `photos.py`: lưu local dự phòng, ưu tiên R2, fallback `/media`.
- `scripts/push_photos_r2.py`: dry-run, backup DB, migrate URL/hash khi `--apply`.
- `start-all.ps1`: bật `R2_PHOTOS_ENABLED=1`.
- Không sửa tệp cấm hoặc acceptance tests.

Kiểm thử:

- PHOTOINV-2: **11 passed** (`-n 8`).
- R26, 132 tệp: **2390 passed, 12 failed, 80 errors, 1 skipped, 6 xfailed**.
- 12 failed là PHOTOINV-1: baseline `0750939` cũng **12 failed, 4 passed**.
- 80 errors do thiếu `fwdfix/sim/corpus.json`; tệp này cũng không tồn tại tại baseline.
- Trượt mới so với `0750939`: **0**.
- `git diff --check` và `py_compile`: đạt.