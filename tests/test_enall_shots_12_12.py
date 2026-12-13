"""ENALL 12/12: ảnh 390x844 tiếng Anh (sáng + tối) của tab Thị trường (Nên làm, Thị trường, Số liệu) và hai màn
Điều khoản, Báo cáo căn; kèm kiểm chữ hiện ra không còn dấu tiếng Việt (trừ địa danh trong dữ liệu thử).

Khuôn của tests/test_market_shots.py (server.py thật, DB tạm, Chromium thật, Telegram giả). Chỉ chạy khi đặt
ENALL_SHOT_DIR (thư mục tuyệt đối ghi ảnh): python -m pytest tests/test_enall_shots_12_12.py -q --timeout=300
"""
import _layout  # noqa: F401
import os
import re
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")
if not os.environ.get("ENALL_SHOT_DIR"):
    pytest.skip("đặt ENALL_SHOT_DIR để chụp", allow_module_level=True)

from test_market_shots import PREMIUM, world  # noqa: E402,F401
from test_v3fix_post import FAKE_TG  # noqa: E402

VI = re.compile(r"[àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ]", re.I)
# Địa danh và tên riêng trong dữ liệu thử (không dịch): tên đường, quận, toà nhà.
PLACES = ("Võ Nguyên Giáp", "Nguyễn Văn Thoại", "Sông Hàn", "Sơn Trà", "Ngũ Hành Sơn", "Hải Châu", "Tiếng Việt", "Liên Chiểu",
          "Cẩm Lệ", "Thanh Khê", "Hòa Vang", "Mỹ Khê", "An Thượng", "Kevin Do")


def _left(text):
    for p in PLACES:
        text = text.replace(p, "")
    text = re.sub(r"(?<=\d)đ|đ(?=/)", "", text)
    return sorted({ln.strip() for ln in text.splitlines() if VI.search(ln)})


def _shot(world, path, name, scheme):
    ctx = world.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                                    device_scale_factor=2, color_scheme=scheme)
    ctx.route("**/telegram-web-app.js", lambda r: r.fulfill(status=200, content_type="application/javascript",
                                                              body=FAKE_TG.replace("colorScheme:'light'", "colorScheme:'%s'" % scheme)))
    ctx.add_init_script("try{localStorage.setItem('tn3.lang','en')}catch(e){}")
    page = ctx.new_page()
    errs = []
    page.on("pageerror", lambda e: errs.append(str(e)[:200]))
    try:
        page.goto("%s/v3%s?demo=1&broker_id=%d#tgWebAppData=x&tgWebAppVersion=8.0" % (world.base, path, PREMIUM),
                  wait_until="domcontentloaded")
        page.wait_for_selector(".mk3-page, .mk3-state, .tn-page", timeout=30000)
        page.wait_for_timeout(2000)
        out = Path(os.environ["ENALL_SHOT_DIR"])
        out.mkdir(parents=True, exist_ok=True)
        page.screenshot(path=str(out / name))
        text = page.evaluate("() => document.body.innerText")
        return text, errs
    finally:
        ctx.close()


@pytest.fixture(scope="module", autouse=True)
def _english_broker(world):
    from db.core import set_broker_ui_lang
    set_broker_ui_lang(PREMIUM, "en")


@pytest.mark.timeout(300)
@pytest.mark.parametrize("scheme", ("light", "dark"))
@pytest.mark.parametrize("path, name", [("/market", "01-nen-lam"), ("/market/thitruong", "02-thi-truong"),
                                        ("/market/solieu", "03-so-lieu"), ("/terms", "04-dieu-khoan"),
                                        ("/listings/1/report", "05-bao-cao-can")])
def test_english_shot(world, path, name, scheme):
    text, errs = _shot(world, path, "%s-%s.png" % (name, "sang" if scheme == "light" else "toi"), scheme)
    assert not errs, errs
    assert not _left(text), _left(text)[:10]
    assert not re.search(r"\d\s?PN\b|\d(?:,\d+)?tr\b", text), "còn số phòng/giá kiểu Việt"
