# LF2 — Dịch vụ embedding ảnh DINOv2 (đặc tả cho Codex, Opus viết 21/11/2026)

Nhãn: [XM] đã xác minh (đọc/đo, có tệp:dòng) · [SL] suy luận · [CK] chưa kiểm.
Gốc: nhánh từ origin/main `1211b135`. Kế hoạch: `D:\TrueNest\handoff-2026-11-17\kho-tin-rid-plan.md` mục 1–3, 6;
`kho-tin-luot-code.md` mục "Đường LF"; số đo VPS `lf1-vps-measure.md`.
Test chấp nhận (R21, Codex KHÔNG sửa): `tests/acceptance/lf2/` (5 tệp test + `lf2_common.py`), 34 test, đang đỏ vì thiếu code (đo 21/11: 34 failed, lỗi ImportError mô-đun mới + thiếu tệp unit/registry/env).

## 0. Phạm vi — chỉ thế này
Làm: bảng vector + hàng đợi, móc đánh dấu lúc lưu ảnh, tiến trình worker nạp model một lần, unit systemd, hàm điểm cặp
ảnh thuần. KHÔNG làm: nối vào `judge_same_home` / `ctx.fusion_score` (LF4), đặc trưng + LightGBM (LF3), sửa
`db/same_home.py`, `db/same_unit.py`, `db/listing_dupupdate.py`, giao diện, bot. Không ssh/sửa VPS (điều phối làm mục 9).

## 1. Quyết định đã chốt (R10) và test mã hoá
| Quyết định | Nguồn | Test |
|---|---|---|
| Không nạp model trong tiến trình bot/web (web trần 500 MB) | đề bài LF2 ý 2; `deploy/vps/truenest-web@.service:25` | `test_lf2_hook.py::test_bot_photo_receipt_enqueues_each_stored_photo_without_loading_a_model` |
| Ảnh báo ≤ 2 s, không làm chậm đường nhận ảnh | PHOTOACK 05/11 | cùng test trên (`elapsed < 2.0`, không embed inline) |
| Unit riêng, MemoryMax=600M, CPUQuota=100%, Nice=10, 1 luồng torch | `lf1-vps-measure.md` "Ket luan" | `test_lf2_unit.py::test_unit_limits_from_lf1` |
| Thiếu trọng số/torch → dịch vụ không chạy, mọi chỗ khác chạy; fusion = None | đề bài ý 3 | `test_lf2_disabled.py` (6 test) |
| Điểm cặp như RID: Chamfer hai chiều lấy min, top-3, số cặp ≥ 0,88 | RID `semantic_image_matcher.py:340-377` | `test_lf2_pair_score.py` (7 test) |
| Trọng số không vào git | đề bài ý 3 | `test_lf2_unit.py::test_weights_never_in_git` |
| Mỗi trường VPS: GitHub main là chuẩn, không sửa code trên VPS | CLAUDE.md repo "Quy trình sửa code" | mục 9 (điều phối) |

## 2. Tệp được sửa / tạo (danh sách tường minh — ngoài danh sách này không đụng)
Tạo mới:
- `db/photo_embeddings.py` — bảng + hàng đợi (mục 3). Chỉ stdlib (`array`, `hashlib`, `sqlite3`, `math`).
- `db/photo_similarity.py` — điểm cặp thuần + `listing_image_evidence` (mục 7). Chỉ stdlib, KHÔNG numpy
  (requirements.txt không có numpy [XM]).
- `media/embed_service.py` — worker (mục 4). `import torch` chỉ bên trong hàm nạp model thật.
- `deploy/vps/truenest-embed@.service` — unit (mục 6).
- `requirements-embed.txt` — torch CPU cho venv riêng (mục 6.2).
Sửa:
- `db/listings.py` — `add_photo_hash` (dòng ~814): thêm lời gọi móc (mục 5). Giá trị trả về giữ y hệt.
- `deploy/vps/registry.toml` — thêm 2 khối `[[service]]` `embed-prod`, `embed-staging` (mục 6.3).
- `deploy/vps/env.example` — thêm khối `EMBED_*` (mục 6.4).
- `deploy/vps/deploy.sh` — nhận kind `worker` (mục 6.5).
- `deploy/vps/README.md` — mục mới "Dịch vụ embedding (LF2)": bảng tệp + các bước mục 9.
- `.gitignore` — thêm `*.pth` nếu chưa có.
Không thêm vào `db/__init__.py` (import bằng `from db import photo_embeddings`; tránh nạp lúc `import db`).

## 3. Bảng và hàng đợi — `db/photo_embeddings.py`
### 3.1 Hằng và schema
```
MODEL_VERSION = "dinov2-vits14-cls-pil-v1"   # khác RID "dinov2-vits14-cls-v1" vì tiền xử lý bằng PIL, không cv2
DIMS = 384
LEASE_SECONDS = 120          # một ảnh ~0,5 s; worker chết thì hàng quay lại sau 2 phút
RETRY_DELAYS = (60, 600)     # thử 1 hỏng -> chờ 60 s; thử 2 hỏng -> chờ 600 s; thử 3 hỏng -> 'failed'
MAX_ATTEMPTS = 3
```
Khoá ảnh = `(listing_id, photo_url)`, đúng cách hệ thống đang định danh ảnh: khoá của `photo_hashes`/`photo_phashes`
là URL đã lưu (`db/listings.py:814-840`, `media/photo_store.py:66`) [XM]. Thêm `content_sha256` để dùng lại vector khi
cùng bytes mang khoá khác (ảnh đổi URL sang R2 ở `photo_store.move_entry_url`, ảnh dùng ở hai căn).
```sql
CREATE TABLE IF NOT EXISTS photo_embed_queue (
  listing_id TEXT NOT NULL, photo_url TEXT NOT NULL, model_version TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'pending',      -- pending | done | failed | gone
  attempts INTEGER NOT NULL DEFAULT 0, next_at REAL NOT NULL, last_error TEXT,
  created_at REAL NOT NULL, updated_at REAL NOT NULL,
  PRIMARY KEY (listing_id, photo_url, model_version));
CREATE INDEX IF NOT EXISTS photo_embed_queue_due ON photo_embed_queue(model_version, status, next_at);
CREATE TABLE IF NOT EXISTS photo_embeddings (
  listing_id TEXT NOT NULL, photo_url TEXT NOT NULL, model_version TEXT NOT NULL,
  content_sha256 TEXT NOT NULL, dims INTEGER NOT NULL, vector BLOB NOT NULL, created_at REAL NOT NULL,
  PRIMARY KEY (listing_id, photo_url, model_version));
CREATE INDEX IF NOT EXISTS photo_embeddings_sha ON photo_embeddings(content_sha256, model_version);
```
Vector: float32 little-endian, 384 × 4 = 1536 byte (`array('f')`, đổi byteorder nếu máy big-endian).
Migration theo mẫu `db/photo_retry.py:21-27` [XM]: `_migrate(conn)` gọi ở đầu mỗi hàm công khai, idempotent
(R15: tái dùng mẫu, không thêm vào `db/core.py`). Bảng thiếu → hàm đọc trả mặc định an toàn (R14).

### 3.2 Giao diện hàm (mọi hàm nhận `path=None` chuyển cho `connect(path)`; `now=None` → `time.time()`)
- `is_embeddable_url(url) -> bool`: True cho `http(s)://…` và `/media/<tên an toàn>` (dùng
  `media.photos.is_public_photo_url`, R15). False cho `telegram:…`, rỗng, `/media/../…`.
- `enqueue(listing_id, photo_url, *, model_version=None, now=None, path=None) -> bool`: `INSERT OR IGNORE` một hàng
  pending (`next_at=now`). True khi thêm mới; False khi đã có (mọi trạng thái — không reset `done`/`failed`) hoặc URL
  không nhúng được.
- `backfill(*, model_version=None, now=None, path=None) -> int`: duyệt `tg_listings` có `status != 'deleted'`; khoá ảnh =
  hợp của `web_url` các entry (`media.listing_photos.list_entries`) + khoá `photo_hashes` + khoá `photo_phashes`, lọc
  `is_embeddable_url`; `enqueue` từng khoá; trả số hàng MỚI. Chạy lần hai trả 0.
- `claim(limit, *, now=None, model_version=None, path=None) -> list[dict]`: hàng pending có `next_at <= now`, xếp
  `next_at, rowid`; mỗi hàng được nhận bằng `UPDATE … SET next_at=now+LEASE_SECONDS … WHERE … AND next_at=<cũ>` (mẫu
  `photo_retry.claim_due`, rowcount=1 mới tính). Trả dict đủ cột.
- `save_vector(row, vector, *, content_sha256, now=None, path=None) -> None`: kiểm `len == DIMS`, mọi số hữu hạn,
  |‖v‖ − 1| ≤ 1e-3, sai → `ValueError`. Một giao dịch: `INSERT OR REPLACE` vào `photo_embeddings` +
  `UPDATE` hàng đợi `status='done'`.
- `finish(row, outcome, *, error=None, now=None, path=None) -> str`: outcome `"fail"` → `attempts+1`; `< MAX_ATTEMPTS`
  thì pending với `next_at = now + RETRY_DELAYS[attempts-1]`, ngược lại `failed`; outcome `"gone"` → `gone`. Lưu
  `last_error` (chuỗi `"<TênLớpLỗi>: <thông điệp>"`, cắt 300 ký tự). Trả trạng thái mới.
- `vector_by_sha(content_sha256, *, model_version=None, path=None) -> list[float] | None`.
- `listing_vectors(listing_id, *, model_version=None, max_images=8, path=None) -> list[list[float]]`: thứ tự = thứ tự
  entry ảnh của căn (web_url), rồi các khoá hash còn lại theo thứ tự chữ; chỉ khoá hiện còn trong căn; tối đa 8 (RID
  `max_images_per_listing=8` [XM]). Căn không có/không tồn tại → `[]`.
- `list_queue(*, listing_id=None, model_version=None, path=None) -> list[dict]`;
  `list_embeddings(*, listing_id=None, model_version=None, path=None) -> list[dict]`;
  `queue_counts(*, model_version=None, path=None) -> dict[str,int]` (chỉ trạng thái có số > 0).
- `encode_vector(vec) -> bytes`, `decode_vector(blob) -> list[float]`.
`model_version=None` luôn nghĩa là `MODEL_VERSION`. Không trộn phiên bản: hàng đợi, vector, dùng lại theo sha đều lọc
theo `model_version`.

## 4. Worker — `media/embed_service.py`
### 4.1 Hàm
- `read_photo_bytes(photo_url) -> bytes | None`: `/media/x` → tệp `media.photos._local_photo_path`; `https://…/broker/<tên>`
  mà `<tên>` có trong `get_photo_dir()` → đọc tệp cục bộ (photos.py:42 "a local copy is always kept", khoá R2 =
  `broker/<tên cục bộ>` photos.py:467-473 [XM]); còn lại `urllib.request.urlopen` timeout 10 s, tối đa
  `photos.MAX_PHOTO_BYTES`; `telegram:` / lỗi → None.
- `run_once(embedder, *, limit=8, now=None) -> dict` với khoá `claimed, embedded, reused, failed, gone, errors`.
  Với mỗi hàng `photo_embeddings.claim(limit, now=now, model_version=embedder.model_version)`:
  1. căn không có / `status=='deleted'` / khoá không còn trong căn → `finish(row,"gone")`, không gọi embed;
  2. bytes None → `finish(row,"fail", error="NoBytes: …")`;
  3. sha256 bytes; `vector_by_sha` có → `save_vector` (đếm `reused`), không gọi embed;
  4. `embedder.embed(bytes)`; lỗi → `finish(row,"fail", error=…)` (đếm `failed`); xong → `save_vector` (đếm `embedded`).
  `sqlite3.OperationalError` ở bất kỳ bước ghi nào → đếm `errors`, bỏ qua hàng (lease trả nó về sau), không ném ra.
  Gọi qua thuộc tính mô-đun (`photo_embeddings.save_vector`, `.finish`, `.claim`) để test cắm được.
- `main(argv=None, *, embedder=None) -> int`: tham số `--once` (một lượt backfill + `run_once` tới khi hết hàng đến hạn,
  rồi thoát), `--backfill-only`. Không cờ: vòng lặp — backfill lúc khởi động và mỗi `EMBED_BACKFILL_SECONDS` (3600),
  `run_once` mỗi `EMBED_POLL_SECONDS` (2) khi rỗng, liền khi còn hàng; SIGTERM → xong ảnh đang làm rồi thoát 0.
  `embedder is None` → `load_embedder()`; trả None → log một dòng `embed disabled: <reason>` và **trả 0** (unit
  `Restart=on-failure` không lặp). Log: `db.logsetup.setup("embed")` → `embed.log`.

### 4.2 Embedder và `load_embedder() -> (embedder | None, reason)`
Giao thức: thuộc tính `model_version: str`; `embed(data: bytes) -> list[float]` (384, chuẩn hoá L2), lỗi ảnh → ném.
Thứ tự kiểm (test khoá thứ tự, mỗi bước không đạt trả ngay):
1. `TRUENEST_EMBEDDER="module:callable"` có → import, gọi không đối số, trả `(obj, "")` (đường test; bỏ qua mọi kiểm dưới).
2. `EMBED_WEIGHTS` (mặc định `/opt/truenest/models/dinov2/dinov2_vits14_pretrain.pth`) không phải tệp → `"weights_missing"`.
3. `EMBED_HUB_REPO` (mặc định `/opt/truenest/models/dinov2/repo`) thiếu `dinov2/hub/backbones.py` → `"hub_repo_missing"`.
4. `import torch` lỗi → `"torch_missing"` (torch phải được thử TRƯỚC khi chạy mã dinov2).
5. Nạp: `torch.set_num_threads(int(EMBED_THREADS or 1))`; thêm repo vào `sys.path`;
   `from dinov2.hub.backbones import dinov2_vits14`; `m = dinov2_vits14(pretrained=False)`;
   `m.load_state_dict(torch.load(weights, map_location="cpu", weights_only=True))`; `m.eval()`. Lỗi → `"embedder_error"`.
   KHÔNG dùng `torch.hub.load` (hubconf.py nhập cả cell_dino/xray_dino/dinotxt, giấy phép khác — mục 8) và không bao
   giờ tải mạng (`pretrained=False`).
Tiền xử lý thật (theo RID :287-299, bằng PIL thay cv2): `ImageOps.exif_transpose`, `convert("RGB")`, cạnh ngắn → 256
bằng `Image.BOX`, cắt giữa 224×224, /255, trừ mean (0.485,0.456,0.406) chia std (0.229,0.224,0.225), NCHW,
`torch.inference_mode()`, vector CLS 384, chia norm; norm 0/NaN → `ValueError`. Kiểm khói thật (không phải test chấp
nhận, cần torch): `python -m media.embed_service --selftest <ảnh>` in số chiều, norm, giây/ảnh.

## 5. Móc — `db.listings.add_photo_hash`
Vì sao ở đây, không chỉ ở `photo_store`: mọi cửa lưu ảnh đều kết thúc ở hàm này — `media/photo_store.py:66,164,366`,
`webapp/api.py:749`, `listings/write_core.py:68`, `intake/feat_intake.py:4043`, `db/listing_dupupdate.py:439` [XM grep].
Móc một chỗ phủ hết; `photo_store` đi qua nó (test đi đường `photo_store.store_new_photos`).
Quy tắc (R1: hành vi cũ giữ nguyên, chỉ thêm tác dụng phụ ở bảng mới):
- Sau phần ghi hash hiện có, nếu `url` và căn tồn tại: `photo_embeddings.enqueue(listing_id, url, path=path)` — gọi CẢ
  KHI hash không đổi (trả False) để ảnh cũ ghi lại vẫn vào hàng đợi; idempotent.
- Bọc `try/except Exception` + `log.warning`; không bao giờ ném ra, giá trị trả về không đổi.
- Không import `media.embed_service`, torch, numpy. Một kết nối SQLite, một INSERT.
R1 người gọi + test phải chạy (R26): `tests/test_photo_fetch_parallel.py`, `tests/acceptance/photofix2/`,
`tests/acceptance/dupupdate2/`, `tests/acceptance/cxdraft/`, `tests/acceptance/photoinv/` và mọi tệp test có
`add_photo_hash` (30 tệp, `grep -rl add_photo_hash tests`).

## 6. Triển khai
### 6.1 Đường dẫn trên VPS
`/opt/truenest/models/dinov2/dinov2_vits14_pretrain.pth` (88 283 115 byte, sha256
`b938bf1bc15cd2ec0feacfe3a1bb553fe8ea9ca46a7e1d8d00217f29aef60cd9` [XM đo 21/11 trên bản RID]);
`/opt/truenest/models/dinov2/repo/` = bản sao TỐI THIỂU của `facebookresearch_dinov2_main`: `LICENSE`,
`dinov2/__init__.py`, `dinov2/hub/__init__.py`, `dinov2/hub/backbones.py`, `dinov2/hub/utils.py`, `dinov2/models/`,
`dinov2/layers/` (không chép cell_dino, xray_dino, dinotxt, notebooks). Chủ root:truenest, 0644/0755.
### 6.2 Venv riêng
`/opt/truenest/embed-venv` (venv bot/web `/opt/truenest/venv` không có torch, `deploy.sh:26` [XM]).
`requirements-embed.txt`: dòng `--extra-index-url https://download.pytorch.org/whl/cpu`, `torch==2.12.1+cpu`
(bản đã đo trên Windows [XM]; điều phối kiểm có wheel cho Python của VPS trước khi cài), `numpy` (mã dinov2/layers
nhập numpy [XM grep]). `requirements.txt` KHÔNG thêm torch (test khoá).
### 6.3 Unit `deploy/vps/truenest-embed@.service`
```
[Unit]
Description=TrueNest embedding worker DINOv2 (%i)
After=network-online.target
ConditionPathExists=/etc/truenest/%i.env
ConditionPathExists=/opt/truenest/embed-venv/bin/python
ConditionPathExists=/opt/truenest/models/dinov2/dinov2_vits14_pretrain.pth
ConditionPathExists=/opt/truenest/models/dinov2/repo/dinov2/hub/backbones.py
[Service]
Type=simple
User=truenest
Group=truenest
Slice=truenest-%i.slice
EnvironmentFile=/etc/truenest/%i.env
Environment=PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 TRUENEST_ENV=%i OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
WorkingDirectory=/opt/truenest/app/current/%i
ExecStart=/opt/truenest/embed-venv/bin/python -m media.embed_service
Restart=on-failure
RestartSec=30
TimeoutStopSec=20
MemoryMax=600M
MemoryHigh=550M
CPUQuota=100%
CPUWeight=20
Nice=10
IOSchedulingClass=idle
TasksMax=50
+ khối "Cung co" chép NGUYÊN từ truenest-web@.service (NoNewPrivileges … BindPaths), giá trị y hệt (test so khớp).
[Install]
WantedBy=multi-user.target
```
Thiếu trọng số/venv → systemd "skipped (condition)", không "failed"; DB là `BOT_DB_PATH` trong env, ảnh `PHOTO_DIR`
— cùng giá trị web/bot dùng.
Khối registry (kind `worker` đã có trong chú thích `registry.toml:8` [XM]):
`name="embed-prod"|"embed-staging"`, `kind="worker"`, `unit="truenest-embed@<env>.service"`, `env=<env>`,
`log_file="embed.log"`, không `health`.
### 6.4 `env.example` thêm
```
# --- Embedding anh (LF2) -------------------------------------------------------
EMBED_WEIGHTS=/opt/truenest/models/dinov2/dinov2_vits14_pretrain.pth
EMBED_HUB_REPO=/opt/truenest/models/dinov2/repo
EMBED_THREADS=1
EMBED_POLL_SECONDS=2
EMBED_BACKFILL_SECONDS=3600
```
### 6.5 `deploy.sh`
Bước 4 nhận thêm kind `worker`; `start_all` khởi động worker SAU web và bot; `wait_healthy` KHÔNG tính worker (đơn vị
bị bỏ qua vì điều kiện không được làm deploy lùi bản); in trạng thái worker một dòng. Nếu `requirements-embed.txt`
đổi và `/opt/truenest/embed-venv/bin/python` tồn tại → `uv pip install --python …embed-venv/bin/python
-r requirements-embed.txt`, mốc sha riêng `$TN_ROOT/.requirements-embed.sha256`; venv chưa có → in "bo qua embed-venv".
Kiểm khói import (deploy.sh:103) thêm `media.embed_service` (chạy được bằng venv thường vì không import torch ở đầu).
### 6.6 Bot Windows
Không chạy worker, không đổi `start-all.ps1`. Móc vẫn ghi hàng đợi (vài trăm hàng nhỏ), không lỗi.

## 7. Điểm cặp — `db/photo_similarity.py`
- `PAIR_SIMILARITY = 0.88` (RID `config_nhatot.yaml:34` [XM]).
- `pair_score(left, right, *, pair_similarity=PAIR_SIMILARITY) -> dict` thuần, list[list[float]], không DB. Khoá:
  `best, score, chamfer_ab, chamfer_ba, top3_mean, pairs_above, left_images, right_images` (float).
  sim = tích vô hướng; `chamfer_ab` = trung bình max theo hàng, `chamfer_ba` = theo cột, `score = min`; ghép tham lam
  một-một trên `sorted(((s,i,j)…), reverse=True)` (thứ tự hoà như RID :352-364); `best` = phần tử chọn đầu;
  `top3_mean` = trung bình 3 phần tử chọn đầu, 0.0 nếu < 3; `pairs_above` = số phần tử ĐÃ CHỌN ≥ ngưỡng.
  Một bên rỗng → mọi điểm 0.0, giữ số ảnh. Lệch số chiều → `ValueError`.
- `listing_image_evidence(left_listing_id, right_listing_id, *, model_version=None, path=None) -> dict | None`:
  `listing_vectors` hai bên; một bên rỗng → None (hợp đồng LF4: None giữ "maybe", `db/same_home.py:19`). Chưa ai gọi.

## 8. Giấy phép DINOv2 — ĐÃ XÁC MINH từ bản trong máy
- Nguồn: `D:\RentInDanang\DanangRental\rental-leads\nhatot_pipeline\data\models\torch_hub\facebookresearch_dinov2_main\`.
  `LICENSE` dòng 1 = "Apache License" (Apache 2.0); `README.md:658-660` mục "## License": mã và trọng số DINOv2 phát
  hành theo Apache 2.0. Đầu tệp `hubconf.py`, `dinov2/models/vision_transformer.py` ghi Apache 2.0. [XM 21/11]
- Không áp dụng cho ta nhưng nằm cùng repo: X-Ray DINO (`LICENSE_XRAY_DINO_MODEL`, giấy phép nghiên cứu) và Cell-DINO
  (README:754-757 nói mã CC BY-NC + trọng số FAIR Noncommercial; tệp `LICENSE_CELL_DINO_CODE` thực ghi "Attribution 4.0
  International" — README và tệp lệch nhau [XM], không ảnh hưởng vì không dùng). Vì vậy: không `torch.hub.load`
  (hubconf nhập các mô-đun đó), chỉ chép tập tối thiểu mục 6.1, giữ `LICENSE` Apache cạnh mã (Apache mục 4).
- Tệp trọng số `.pth` không kèm LICENSE riêng; dựa vào README của repo. Trang GitHub chính thức: CHƯA KIỂM trực tiếp
  (không cần mạng; nếu muốn chắc cho prod thương mại, điều phối mở trang LICENSE của facebookresearch/dinov2).

## 9. Bước của điều phối sau khi merge (VPS, cần root; không phải việc Codex)
1. Kiểm Python VPS: `/opt/truenest/venv/bin/python -V`; chọn bản torch CPU có wheel tương ứng (sửa pin nếu cần, qua commit).
2. `uv venv /opt/truenest/embed-venv --python <cùng Python>`; `uv pip install --python /opt/truenest/embed-venv/bin/python
   -r requirements.txt -r requirements-embed.txt`. Đo dung lượng venv (disk-guard cảnh báo tổng TrueNest > 6 GB).
3. scp trọng số + tập mã tối thiểu sang `/opt/truenest/models/dinov2/`; `sha256sum` phải khớp mục 6.1.
4. Thêm khối `EMBED_*` vào `/etc/truenest/staging.env`; thêm 2 khối registry vào `/etc/truenest/registry.toml`; chạy
   lại `install.sh` (unit + sudoers). Prod: cài unit nhưng KHÔNG enable cho tới khi Khanh quyết (câu mở 2).
5. `--selftest` trên 1 ảnh thật; `systemctl enable --now truenest-embed@staging`.
6. Đo (ghi `.coord/lf2/vps-measure.md`): s/ảnh p50/p95 trên ≥ 100 ảnh (log worker in thời gian mỗi ảnh); RSS đỉnh
   (`systemctl show -p MemoryPeak truenest-embed@staging` hoặc `ps -o rss`); thời gian quét Radar tier15 trước/sau
   (tên unit timer Radar [CK], hỏi phiên Radar; 3 lượt trước + 3 lượt trong lúc backfill chạy); `queue_counts()` sau backfill;
   staging_check 0 lỗi mới. Ngưỡng: RSS ≤ 600 MB, p95 ≤ 1 s/ảnh (LF1: > 1 s → cân nhắc +2 vCPU), Radar không chậm
   hơn > 10 %.

## 10. Ca biên (đều có test)
| Ca | Hành vi | Test |
|---|---|---|
| Ảnh hỏng | lỗi riêng ảnh đó, cả lô vẫn chạy; 3 lần → failed | `test_broken_image_fails_alone_and_stops_after_three_tries` |
| Trùng khoá / ghi lại | một hàng; không reset done | `test_hook_is_idempotent_and_skips_telegram_only_keys`, backfill idempotent |
| Cùng bytes khác khoá | chạy model 1 lần, dùng lại sha | `test_same_bytes_under_two_keys_run_the_model_once` |
| Đổi model_version | xếp hàng lại, không trộn vector | `test_model_version_change_requeues_and_never_mixes_vectors` |
| Worker chết giữa chừng | lease 120 s rồi nhận lại | `test_worker_killed_mid_batch_rows_come_back_after_lease` |
| DB khoá | móc nuốt lỗi; worker giữ hàng cho lượt sau | `test_locked_queue_never_breaks_photo_storage`, `test_locked_db_on_save_keeps_the_row_for_later` |
| Căn xoá / ảnh gỡ | `gone`, không embed | `test_deleted_listing_or_removed_photo_is_gone_without_embedding` |
| Thiếu trọng số / mã hub / torch | không chạy, thoát 0, không import torch khi thiếu trọng số | `test_lf2_disabled.py` |
| Vector sai | ValueError, không ghi | `test_save_vector_rejects_wrong_shape_or_unnormalised` |

## 11. Sau LF2 (ghi lại, KHÔNG làm ở lượt này)
- LF3 cổng (Khanh quyết 21/11): bộ giữ riêng = 140 cặp chấm 17/11 (`.coord/dupharness/report_k.md:3` ghi đường dẫn nhãn
  + cặp và sha256); học trên 213 cặp Nhà Tốt. Đạt khi: cặp KHÁC môi giới đúng (precision) ≥ 95 % VÀ bắt thêm (recall)
  ≥ 10 điểm % so với luật F; cặp CÙNG môi giới recall ≥ 85 % ở precision ≥ 85 %. Không đạt → fusion chỉ gợi ý hỏi
  môi giới, không ảnh hưởng /kho. Lưu ý `report_k.md:5`: 140 cặp chọn ở vùng luật chưa chắc, không ngẫu nhiên.
- LF3 cần vector cho ảnh của 140 cặp + 213 cặp (ảnh RID/Nhà Tốt, ngoài DB TrueNest): script ngoại tuyến dùng chung
  embedder của mục 4.2, cùng `MODEL_VERSION`.
- LF4: `ctx.fusion_score` gọi `listing_image_evidence` + mô hình LF3; chỉ khi luật ra "maybe".

## 12. Chạy test (R3, R20, R26)
- `python -m pytest tests/acceptance/lf2 -q` (34 test, mỗi test < 30 s, không cần torch).
- Tầng nhanh: `python -m pytest (Get-Content .coord/test-timing-2026-11-15/fast_tier_files.txt | % { ($_ -split '#')[0].Trim() } | ? { $_ })`.
- Sửa `db/listings.py` (tệp dùng chung) → thêm `python -m pytest tests --ignore=tests/acceptance -n 4` + các tệp mục 5.
- `python scripts/dev/pregate.py --base 1211b135` dán nguyên kết quả.
