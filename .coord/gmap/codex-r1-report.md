DỪNG THEO R21 — acceptance harness có lỗi, chưa commit.

Blocker:

- `tests/acceptance/multi/mt_harness.py:546-548` gọi `route.abort()` cho mọi URL ngoài localhost trước khi gọi `route_hook`.
- Hook tại `tests/acceptance/gmap/test_gmap.py:379` vì thế không thể trả PNG giả cho Google.
- Ảnh bị abort, `onerror` xóa card; ba test E1–E3 thất bại.
- Proof trên base:
  `git show de0e5ed:tests/acceptance/multi/mt_harness.py | Select-String -Pattern 'def _route' -Context 0,8`
  xác nhận cùng thứ tự trên base.
- Cần điều phối viên chuyển `route_hook` lên trước nhánh abort. Tôi không sửa/lách acceptance.

Kết quả lệnh bắt buộc:

```text
python -m pytest tests/acceptance/gmap tests/acceptance/b12map tests/acceptance/redesign -q
3 failed, 161 passed in 328.18s
```

Ba red duy nhất: `test_gmap.py::test_e1`, `test_e2`, `test_e3`.

Kiểm tra riêng:

- GMAP không-browser: 24 passed, 3 deselected.
- b12map: 20 passed.
- Redesign ba file liên quan: 14 + 16 + 17 = 47 passed.
- Runtime scan: `openstreetmap=[]`; host Google chỉ có `map_google.py`.
- `git diff --check`: sạch.

Hàm thay đổi theo R24:

- Domain: `map_google._encode_value`, `_circle_polyline`, `static_url`.
- Domain: `map_service._payload`, `broker_map_payload`, `public_map_payload`.
- Hạ tầng: `config._load_dotenv`.
- UI: `pages-listings.js::mapImageUrl`, `syncMapImages`, map block trong renderer.
- UI công khai: `share._detail`.
- Orchestration: `bot.register_jobs` bỏ hai map jobs.

`map_render.py` và `feat_maps.py` đã xóa. Worktree còn thay đổi chưa commit.

R26: NOT RUN — dừng theo R21.  
R20 pregate tail: NOT RUN — acceptance đang FAIL nên không được báo done hoặc commit.