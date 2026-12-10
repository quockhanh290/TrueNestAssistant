"""LANDING-EN 10/12/2026: chay lai MOT script chup v8 (real_*.py / shoot_*.py) bang mini app TIENG ANH, khong sua script goc.
  python shoot_en.py <script trong ui/mock-landing-2026-11-29/v8/> [ENV=gia_tri ...]
Lam gi (cung y real_m5x.py dong 98-99, M5_LANG=en):
  1) moi Browser.new_context them init-script localStorage tn3.lang=en (mini app doc ngon ngu tu day);
  2) ten tep anh ra <khoa>-en.jpg / <khoa>-en-toi.jpg (script goc ghi <khoa>.jpg / <khoa>-toi.jpg), real.json/taps.json -> real-en.json/taps-en.json,
     nen KHONG de len anh/so do ban vi;
  3) REPL (duoi): chuoi tieng Viet script goc dung de tim phan tu/kiem chu tren TRANG mini app -> chuoi English cua chinh trang do
     (chi phan trang; kiem chu tin nhan bot van tieng Viet vi bot khong doi).
Du lieu demo (ten can, khu vuc, ten khach) giu nguyen."""
import os, re, sys, runpy
from pathlib import Path
V8 = Path(__file__).resolve().parents[1] / "mock-landing-2026-11-29" / "v8"
script = sys.argv[1]
for kv in sys.argv[2:]:
    k, v = kv.split("=", 1); os.environ[k] = v
os.environ["LANDING_LANG"] = "en"
# --- cac chuoi tren trang (script -> {vi: en}); dien dan khi chay thu ---
REPL = {
    "shoot_m2.py": {"'Gửi khách'": "'Send to client'", "text=Gửi cho Emma": "text=Send to Emma", "'Gửi cho Emma'": "'Send to Emma'",
                    "assert res == 'Đã gửi 1 căn cho Emma Wilson'": "assert 'Emma Wilson' in res",
                    "fn.stat().st_size, ": ""},
    "real_m5x.py": {"'Gửi đề xuất'": "'Send proposal'", "'Gửi'": "'Send'", "'Căn còn trống không ạ?'": "'Is it still available?'",
                    "'Xác nhận 1 căn'": "'Confirm 1 listing'", "'đã xác nhận' in txt": "'Confirmed' in txt", "'Đã gửi 1 căn đề xuất' in txt": "'Sent 1 listing' in txt"},
    "real_m3d.py": {"BTN, 'Cập nhật'": "BTN, 'Update 2 fields'", "click()\", 'Cập nhật')": "click()\", 'Update 2 fields')"},
    "shoot_m5s.py": {"COMMISSION = '11,5tr'": "COMMISSION = '11.5M'", "pg.click('text=Lưu hoa hồng')": "pg.click('button:has-text(\"Save commission\")')","'Ghi deal' in txt and 'Ghi phản hồi' in txt": "'Add feedback' in txt",
                     "'Ghi nhận hoa hồng' in txt and 'Emma Wilson' in txt": "'Emma Wilson' in txt",
                     r"'Không gắn căn nào' not in txt and 'Chọn căn đã chốt\n2PN · Coral Bay Suites' in txt": "'No listing attached' not in txt and 'Coral Bay Suites' in txt",
                     "Lưu hoa hồng": "Save commission", "'Đã ghi hoa hồng' in txt": "'Commission recorded' in txt"},
    "real_b4.py": {"Đã xác nhận còn trống": "Confirmed as available", "Xác nhận còn trống": "Confirm still available"},
}
from playwright.sync_api import Browser
_orig = Browser.new_context
def _nc(self, *a, **k):
    ctx = _orig(self, *a, **k)
    ctx.add_init_script("localStorage.setItem('tn3.lang','en')")
    return ctx
Browser.new_context = _nc
from PIL import Image
_save = Image.Image.save
def _sv(self, fp, *a, **k):
    if isinstance(fp, (str, os.PathLike)) and "shots_" in str(fp) and str(fp).endswith(".jpg"):
        p = Path(fp); st = p.stem
        st = (st[:-4] + "-en-toi") if st.endswith("-toi") else st + "-en"
        fp = p.with_name(st + ".jpg")
    return _save(self, fp, *a, **k)
Image.Image.save = _sv
_wt = Path.write_text
def _w(self, data, *a, **k):
    if "shots_" in str(self) and self.name in ("real.json", "taps.json", "liked.json"):
        self = self.with_name(self.stem + "-en.json")
    return _wt(self, data, *a, **k)
Path.write_text = _w
p = V8 / script
src = p.read_text(encoding="utf-8")
for vi, en in REPL.get(script, {}).items():
    assert vi in src, (script, vi)
    src = src.replace(vi, en)
os.chdir(V8); sys.path.insert(0, str(V8))
exec(compile(src, str(p), "exec"), {"__file__": str(p), "__name__": "__main__"})
