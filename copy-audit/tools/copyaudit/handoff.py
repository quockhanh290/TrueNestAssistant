"""Đóng gói bàn giao cho ChatGPT: chỉ gói biên tập, chuẩn, lược đồ, báo cáo, sự thật đã xác minh. Không mã nguồn.

Trước khi đóng gói quét bí mật / email / số điện thoại; gặp thứ không nằm trong danh sách cho phép thì DỪNG (không đóng gói).
"""
from __future__ import annotations

import hashlib
import json
import re
import zipfile
from pathlib import Path

SECRET = {
    "telegram_token": r"\b\d{8,10}:[A-Za-z0-9_-]{35}\b",
    "api_key_sk": r"\bsk-[A-Za-z0-9_-]{20,}",
    "aws_key": r"AKIA[0-9A-Z]{16}",
    "google_key": r"AIza[0-9A-Za-z_-]{35}",
    "private_key": r"BEGIN (?:RSA |EC )?PRIVATE KEY",
    # bắt đầu sau ký tự thoát JSON (\n \t \r) hoặc sau ký tự không thuộc địa chỉ; không bắt đầu ở chữ của ký tự thoát
    "email": r"(?:(?<=\\[ntr])|(?<![A-Za-z0-9._%+\\-]))[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}",
    "phone_vn": r"(?<![0-9A-Za-z.])(?:\+?84|0)[ .]?(?:3|5|7|8|9)\d(?:[ .]?\d){7}(?![0-9A-Za-z])",
}
# Cho phép: địa chỉ hỗ trợ công khai, số mẫu rõ ràng (dãy 0, 123 456, 1234567, 000111…)
ALLOW = [r"^hotro@truenest\.vn$", r"^(?:\+84 |0)9(?:05|0)[ .]?123[ .]?456$|^0901234567$|^0905123456$",
         r"^09000\d{5}$", r"^0911000\d{3}$"]


def _allowed(s):
    return any(re.match(p, s) for p in ALLOW)


def build(root: Path, sid: str):
    files = ["HANDOFF_TO_CHATGPT.md", "README.md", "schemas/EDITORIAL_RESPONSE_SCHEMA.json", "config/verified_facts.json"]
    for d, pat in (("standards", "*"), ("reports", "*.md"), ("editorial-packs/" + sid, "*")):
        files += [p.relative_to(root).as_posix() for p in sorted((root / d).glob(pat)) if p.is_file()]
    bad = []
    for f in files:
        t = (root / f).read_text(encoding="utf-8")
        for k, p in SECRET.items():
            for m in re.finditer(p, t):
                if not _allowed(m.group(0)):
                    bad.append((f, k, m.group(0)))
    if bad:
        raise SystemExit("DỪNG: có dữ liệu nhạy cảm chưa cho phép:\n" + "\n".join("  %s  %s  %s" % b for b in bad[:30]))
    out = root / "handoff" / ("TrueNest-copy-audit-handoff-%s.zip" % sid)
    out.parent.mkdir(parents=True, exist_ok=True)
    man = {"snapshot_id": sid, "files": {}}
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for f in files:
            b = (root / f).read_bytes()
            man["files"][f] = hashlib.sha256(b).hexdigest()
            zi = zipfile.ZipInfo(f, date_time=(2026, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, b)
        zi = zipfile.ZipInfo("MANIFEST.json", date_time=(2026, 1, 1, 0, 0, 0))
        zi.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(zi, json.dumps(man, ensure_ascii=False, indent=1, sort_keys=True))
    return out, len(files)
