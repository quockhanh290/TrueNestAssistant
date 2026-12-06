"""Kiểm landing sau deploy (luật 05/12: mỗi lần deploy mở web thật ở 390px + máy tính, Việt + Anh, chụp ảnh, ba nhãn).

  python review-06-12/landing5/kiem_sau_deploy.py OUT_DIR [--site https://truenest.vn]

Chụp 3 trang (trang chủ, Hỏi đáp, Điều khoản) x 390/1280 x Việt/Anh x sáng/tối, cả trang. Đo tràn ngang và dò các câu
phải có / phải mất của đợt 06/12 (bảng gói E, khối nổi bật B, phí 30% chỉ khách qua hệ thống, dk.031 bỏ phiên bản).
Ghi OUT_DIR/ket-qua.json; thoát 1 nếu có trang tràn ngang hoặc thiếu câu. Chỉ đọc trang, không gửi gì.
"""
import json
import pathlib
import sys

from playwright.sync_api import sync_playwright

PAGES = {"chu": "/", "hoi-dap": "/TrueNest-hoi-dap", "dieu-khoan": "/TrueNest-dieu-khoan"}
# (trang, ngôn ngữ, câu phải có)
MUST = [
    ("chu", "vi", "Dashboard thống kê: doanh thu, hoa hồng, xu hướng theo tháng"),
    ("chu", "vi", "Chỉ có ở Premium"),
    ("chu", "en", "Cross-agent requests: post 3 → unlimited"),
    ("chu", "vi", "Khách của cá nhân bạn, kể cả khi bạn quản lý họ trong TrueNest, không bị tính phí."),
    ("hoi-dap", "vi", "nhưng chỉ với khách giao dịch với bạn thông qua hệ thống TrueNest."),
    ("dieu-khoan", "vi", "Khách của cá nhân anh/chị được quản lý thông qua hệ thống TrueNest không bị tính phí."),
    ("dieu-khoan", "vi", "đã đồng ý trong mini app (Cài đặt › Điều khoản)."),
    ("dieu-khoan", "en", "Your own clients that you manage in the TrueNest system carry no fee."),
]
MUST_NOT = [
    ("dieu-khoan", "vi", "phiên bản 2026-12-01"),
    ("dieu-khoan", "vi", "khách tìm đến môi giới qua hệ thống TrueNest"),
    ("chu", "vi", "Ghi giao dịch và hoa hồng, Dashboard"),
]


def main():
    out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    site = sys.argv[sys.argv.index("--site") + 1] if "--site" in sys.argv else "https://truenest.vn"
    res = {"site": site, "shots": [], "missing": [], "still_there": [], "overflow": []}
    texts = {}
    with sync_playwright() as p:
        b = p.chromium.launch()
        for name, path in PAGES.items():
            for lang in ("vi", "en"):
                for w in (390, 1280):
                    for sch in (("light", "dark") if w == 390 else ("light",)):
                        pg = b.new_page(viewport={"width": w, "height": 844 if w < 800 else 900},
                                        device_scale_factor=2 if w < 800 else 1, color_scheme=sch)
                        pg.goto(f"{site}{path}?lang={lang}&scheme={sch}", wait_until="networkidle")
                        pg.wait_for_timeout(800)
                        ow = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
                        f = out / f"{name}-{lang}-{sch}-{w}.png"
                        pg.screenshot(path=str(f), full_page=True)
                        res["shots"].append({"file": f.name, "tran_ngang_px": ow})
                        if ow > 0:
                            res["overflow"].append(f.name)
                        texts.setdefault((name, lang), pg.evaluate(
                            "l=>[...document.querySelectorAll('[data-l=\"'+l+'\"]')].map(e=>e.textContent).join(' ')", lang))
                        pg.close()
        b.close()
    for name, lang, s in MUST:
        if s not in texts[(name, lang)]:
            res["missing"].append([name, lang, s])
    for name, lang, s in MUST_NOT:
        if s in texts[(name, lang)]:
            res["still_there"].append([name, lang, s])
    (out / "ket-qua.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    bad = res["missing"] or res["still_there"] or res["overflow"]
    print("ANH:", len(res["shots"]), "| thieu cau:", len(res["missing"]), "| cau cu con:", len(res["still_there"]),
          "| tran ngang:", len(res["overflow"]))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
