"""Dat anh app that canh anh mau (mau trai, app phai, thu nho 50%) -> thu muc dau ra."""
import sys
from pathlib import Path
from PIL import Image
mock, real, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
PAIRS = [("01-tong-quan-1280-toi", "tongquan-1280x800-dark"), ("02-tong-quan-820-toi", "tongquan-820x1180-dark"), ("03-tong-quan-1280-sang", "tongquan-1280x800-light"),
         ("04-danh-sach-mg-chi-tiet-1280-toi", "mg-1280x800-dark"), ("05-danh-sach-mg-chi-tiet-820-toi", "mg-820x1180-dark"),
         ("06-kho-cham-cap-1280-toi", "kho-1280x800-dark"), ("07-kho-cham-cap-820-toi", "kho-820x1180-dark"),
         ("08-ops-nhat-ky-1280-toi", "ops-1280x800-dark"), ("09-ops-nhat-ky-820-toi", "ops-820x1180-dark"),
         ("10-pilot-1280-toi", "pilot-1280x800-dark"), ("11-pilot-820-toi", "pilot-820x1180-dark"),
         ("12-dong-thoi-gian-1280-toi", "thoigian-1280x800-dark"), ("13-dong-thoi-gian-820-toi", "thoigian-820x1180-dark"),
         ("14-menu2-tong-quan-1280-toi", "tongquan-1280x800-dark"), ("15-menu2-tong-quan-820-toi", "tongquan-820x1180-dark"),
         ("16-menu2-kho-1280-toi", "kho-1280x800-dark"), ("17-menu2-kho-820-toi", "kho-820x1180-dark")]
for m, r in PAIRS:
    a, b = Image.open(mock / (m + ".png")).convert("RGB"), Image.open(real / (r + ".png")).convert("RGB")
    h = max(a.height, b.height)
    c = Image.new("RGB", (a.width + b.width + 12, h), (255, 0, 255))
    c.paste(a, (0, 0)); c.paste(b, (a.width + 12, 0))
    c = c.resize((c.width // 2, c.height // 2), Image.LANCZOS)
    c.save(out / (m + "__app.png"))
print("xong", len(PAIRS))
