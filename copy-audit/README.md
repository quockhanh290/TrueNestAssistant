# copy-audit — theo dõi và biên tập câu chữ TrueNest

Bộ công cụ dòng lệnh, chỉ dùng tệp, chạy trên máy. Không có cơ sở dữ liệu, không gọi API trả phí. Bộ này **không sửa mã nguồn**: mọi đầu ra nằm trong `copy-audit/`.

```
python copy-audit/tools/copy_audit.py <lệnh> -h
```

## Lệnh

| Lệnh | Làm gì | Đầu ra |
|---|---|---|
| `discover [--commit X] [--write]` | Đếm tệp nguồn theo thành phần/ngôn ngữ | màn hình, `reports/discovery-sources.json` |
| `snapshot` / `extract [--commit X \| --worktree] [--id] [--pointer head]` | Trích mọi câu hiển thị, lưu snapshot bất biến (`extract` xuất thêm inventory jsonl/csv) | `snapshots/<id>/` |
| `legacy-import --src <thư mục>` | Đóng gói các tệp audit cũ, giữ nguyên byte, kiểm SHA | `legacy/legacy-399cda9d.zip`, `legacy/MANIFEST.json` |
| `legacy-bind` | Chạy lại công cụ quét cũ trên commit `399cda9d`, nối mã S….. vào snapshot | `legacy/binding-*.jsonl` |
| `reconcile` / `diff [--base] [--head]` | So hai snapshot, mang phê duyệt cũ sang | `diffs/*.jsonl`, `state/approvals-*.json` |
| `classify` | Chia nhóm A/B/C1–C4/DONE/P/AI/X | `state/classification-*.jsonl` |
| `export [--max-records 220]` | Chia gói biên tập theo luồng nghiệp vụ | `editorial-packs/<snapshot>/` |
| `validate <kết quả.jsonl>` | Kiểm kết quả biên tập, không ghi | màn hình |
| `import <kết quả.jsonl> --batch <tên>` | Kiểm + chia nhận / từ chối | `editorial-results/<batch>/` |
| `patch --dry-run --accepted <tệp> --batch <tên>` | Dựng bản vá trong bộ nhớ, parse lại, quét lại | `patches/<batch>/` |
| `report` | Viết lại các báo cáo | `reports/`, `inventories/` |
| `handoff [--snapshot]` | Quét bí mật/email/số điện thoại rồi đóng gói bàn giao cho ChatGPT (dừng nếu thấy thứ chưa cho phép) | `handoff/*.zip` |
| `check [--base] [--strict]` | Kiểm hồi quy: câu mới/đổi chưa qua biên tập (chỉ cảnh báo) | màn hình, `diffs/` |

Mã thoát: 0 = ổn; 1 = có việc cần xem (dòng bị từ chối, hoặc `check --strict` thấy thay đổi); 2 = dùng lệnh sai.

## Quy trình mỗi đợt

1. Sau khi code đổi: chạy `extract --commit <commit mới> --pointer head`, rồi `reconcile --base <snapshot cũ> --head <snapshot mới>`, `classify`, `export`, `report`.
2. Gửi gói mới (chỉ câu mới hoặc đổi) cho ChatGPT theo `HANDOFF_TO_CHATGPT.md`.
3. Nhận kết quả: `import` → `patch --dry-run` → chủ sản phẩm duyệt → áp thật ở một nhánh riêng (giai đoạn riêng, không làm tự động).
4. Trước khi gộp một nhánh đổi câu chữ: chạy `check` để thấy câu chưa qua biên tập (chỉ cảnh báo).

## Định danh và băm

- Khoá định danh: `tệp::phạm vi cha::cách dùng|đích|đối số|biến|route::số thứ tự`.
- `copy_id` = `C` + 12 ký tự đầu SHA-256 của khoá định danh. Khoá không chứa chữ, nên sửa câu thì id giữ nguyên.
- `content_hash`: băm câu đã chuẩn hoá khoảng trắng.
- `context_hash`: băm thành phần + người nhận + cách dùng + đích + biến + phạm vi + điều kiện + route.
- Phân loại thay đổi:
  - UNCHANGED, MODIFIED_TEXT, MODIFIED_PLACEHOLDER, MODIFIED_CONTEXT;
  - MOVED, SPLIT, MERGED;
  - ADDED, DELETED, AMBIGUOUS.
  - Quy tắc từng bước nằm ở đầu tệp `tools/copyaudit/reconcile.py`.
  - Không khớp theo độ giống nghĩa. Câu trùng chữ ở nhiều nơi thì ghi AMBIGUOUS, không tự gán.

## Cấu hình

- `config/sources.json`: tệp nào được quét, tệp nào loại (kèm lý do), và các bảng phụ thuộc (bảng dịch EN, thư mục test).
- `config/components.json`: gán thành phần, người nhận và mặt hiển thị theo đường dẫn.
- `config/verified_facts.json`: sự thật nghiệp vụ đã xác minh bằng đọc code, gắn vào bản ghi.
- `config/product_decisions.json` (tuỳ chọn): câu hỏi cho chủ sản phẩm đang mở. Câu khớp sẽ vào nhóm C3.

## Lưu trong git và sinh lại

| Lưu trong git | Lý do |
|---|---|
| `tools/`, `config/`, `standards/`, `schemas/`, `tests/`, tài liệu, `reports/*.md` | Nguồn và kết quả đọc được |
| `snapshots/INDEX.json` | Commit + băm nội dung của mỗi snapshot mốc |
| `legacy/MANIFEST.json`, `legacy/binding-*.stats.json` | SHA-256 từng tệp gốc của đợt cũ; số đếm bước nối |
| `state/pointers.json` | Snapshot nào là mốc |

**Không lưu trong git** (điều phối quyết 15/12: mỗi đợt audit sinh snapshot mới, repo sẽ phình):
- **Thư mục snapshot** (`snapshots/<id>/`, ~3,5 MB gzip mỗi cái). Thiếu thì lệnh nào cần nó cũng tự dựng lại từ commit ghi trong `INDEX.json` (~1 phút), rồi so băm nội dung. Lệch thì cảnh báo, vì nghĩa là bộ trích hoặc cấu hình đã đổi.
- **Zip của đợt cũ** (`legacy/legacy-399cda9d.zip`) và `legacy/binding-*.jsonl`. Bản lưu ở `D:/TrueNest/copy-audit-data/`, đường dẫn ghi trong `config/data_paths.json`; khi đọc sẽ kiểm SHA theo `legacy/MANIFEST.json`. Bảng nối sinh lại bằng `legacy-bind`.
- Còn lại sinh lại bằng lệnh: `inventories/` (52 MB), `diffs/`, `state/classification-*`, `state/approvals-*`, `editorial-packs/`, `editorial-results/`, `patches/`, `handoff/`.

Máy mới (chỉ có repo):
1. Chép `D:/TrueNest/copy-audit-data/legacy-399cda9d.zip` sang, hoặc chạy `legacy-import --src <thư mục 14 tệp gốc>`.
2. Chạy lần lượt:

```
legacy-bind
reconcile
classify
export
report
```

Snapshot tự dựng lại trong lúc chạy.

## Test

```
python -m pytest copy-audit/tests -q --timeout 120
```

Test chạy trên một repo git giả lập trong thư mục tạm. Các ca:
- trích Python/JS;
- snapshot bất biến;
- UNCHANGED / MODIFIED_TEXT / MODIFIED_PLACEHOLDER / MOVED / DELETED / ADDED / SPLIT / AMBIGUOUS;
- mang phê duyệt (giữ, mất khi chữ đổi, lịch sử khi xoá, dự thảo không thành duyệt);
- nhập kết quả (biến động, lỗi thời, xung đột, hành động sai, thiếu câu hỏi sản phẩm, không ghi đè câu đã duyệt);
- vá thử không ghi mã nguồn, `git apply` được và lùi được về đúng byte cũ;
- vá bị chặn khi tệp đã đổi.
