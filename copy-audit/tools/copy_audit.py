#!/usr/bin/env python3
"""copy-audit: quy trình kiểm câu chữ TrueNest. Chạy `python copy-audit/tools/copy_audit.py -h`.

Mọi lệnh chỉ ĐỌC mã nguồn và chỉ GHI vào thư mục copy-audit/. Không lệnh nào sửa mã sản phẩm (lệnh patch chỉ có --dry-run).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from copyaudit.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
