"""DUPUPDATE2-L4b acceptance: "Chỉ thêm ảnh và ô trống" fits ONE line at 390px (Khanh 19/11, L4b item 4).
The words stay; only size / padding through the tokens may change. Harness and data: test_l4b_page.py.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
for p in (HERE, HERE.parent / "dupupdate2_l4"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

import test_l4_page as t  # noqa: E402
from test_l4_page import h, pages  # noqa: E402,F401  (fixtures)

def test_4_fills_only_label_fits_one_line_at_390(h, pages):
    _old, _new, token = t.question(t.PAIR_D)
    p = pages()
    p.m.page.set_viewport_size({"width": 390, "height": 844})
    t.open_screen(p, token)
    p.m.tap("[data-dupu-all]", "untick the changed fields")
    assert p.m.main_button()["text"] == "Chỉ thêm ảnh và ô trống"
    lines = p.m.page.evaluate("""() => {
      const b = document.querySelector('.view:not([hidden]) .actionbar__btn--main');
      const r = document.createRange(); r.selectNodeContents(b);
      const tops = new Set(Array.from(r.getClientRects()).filter(x => x.width > 1).map(x => Math.round(x.top)));
      return tops.size;
    }""")
    assert lines == 1, f"nút xuống {lines} dòng ở 390px"
