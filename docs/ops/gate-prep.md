# Gate preparation

Khi dùng `--full`, baseline của main được cache theo SHA main, danh sách file test và command pytest. Cache mặc định ở `C:\\tmp\\gate_prep_cache`; đổi bằng `--cache-dir`. Dùng `--no-cache` để bắt buộc chạy lại baseline main. Cache thiếu, sai khóa hoặc hỏng luôn được coi là miss.

`gate_prep.py` tạo một cây `merged`, áp dụng thay đổi của lane lên main bằng merge ba chiều, chạy acceptance/related tests, pregate, separation check, static scan và mutation tests. Mọi log thô nằm trong `--out/logs`; summary ngắn nằm trong `PREP_SUMMARY.md`.

Round lean:

```powershell
python scripts/dev/gate_prep.py --lane D:\TrueNest\TrueNestCodex63 --lane-base d8ef632 --accept tests/acceptance/reader_en2 --related tests/test_client_request_reader.py --out C:\tmp\gp_lean
```

Round final:

```powershell
python scripts/dev/gate_prep.py --lane D:\TrueNest\TrueNestCodex63 --lane-base d8ef632 --accept tests/acceptance/reader_en2 --related tests/test_client_request_reader.py --mutations D:\TrueNest\mutations.py --full --out C:\tmp\gp_final
```

`--precheck` chỉ chuẩn bị cây và chạy acceptance. `--out` bị từ chối nếu là repo/worktree; thư mục tồn tại sẽ được tạo lại.
