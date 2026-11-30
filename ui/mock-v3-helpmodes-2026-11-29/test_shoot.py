"""Chụp MẪU 390x844 mục "Các cách dùng bot" gom theo danh mục của Trợ giúp (v3 /help), bộ màu cl sáng. HELPMODES 29/11.

Máy chủ + trang /help thật (DB tạm, môi giới bịa); mục mới DỰNG TẠM trong trang bằng chính các hàm UI thật.
Câu chữ ở modes.json, dòng lệnh lấy từ account/help_commands.py. Kiểm: mỗi bước và dòng giới hạn vừa 1 dòng (không bị cắt "…"),
khung đầu thấy đủ các danh mục.
Chạy: python -m pytest ui/mock-v3-helpmodes-2026-11-29/test_shoot.py -q -p no:cacheprovider
Ảnh PNG vào thư mục png/ (không vào git).
"""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
_SPEC = importlib.util.spec_from_file_location(
    "v3rest_world_helpmodes", ROOT / "tests" / "acceptance" / "v3rest" / "test_v3rest_fix.py")
R = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(R)
world = R.world

DATA = json.loads((HERE / "modes.json").read_text(encoding="utf-8"))
CSS = (HERE / "helpmodes.css").read_text(encoding="utf-8")

INJECT = """([data, cmds, css]) => {
  var UI = window.TrueNestUI, I = UI.ICON, esc = UI.esc;
  var st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
  function ic(names) { for (var i = 0; i < names.length; i++) if (I[names[i]]) return names[i]; return 'help'; }
  function modeHtml(k) {
    var m = data.modes[k];
    var head = UI.row({ label: m.title, pill: m.soon ? UI.pill('Sắp có', 'soon') : '', btn: 'data-hm-toggle="' + k + '"' });
    var steps = m.steps.map(function (s, i) {
      return '<div class="hm__step">' + UI.numTile(i + 1, m.acc) + '<span class="hm__t">' + esc(s) + '</span></div>';
    }).join('');
    return '<div class="hm" data-hm="' + k + '">' + head + '<div class="hm__body">' + steps +
      '<div class="hm__lim">' + I.help(14) + '<span>' + esc(m.limit) + '</span></div></div></div>';
  }
  function cmdHtml(c) {
    var d = cmds[c]; if (!d) return '';
    return '<div class="hm__cmd"><b>' + esc(c) + '</b><span>' + esc(d.text) + '</span>' + I.clipboard(14) + '</div>';
  }
  var cats = data.categories.map(function (c) {
    var inner = c.items.map(function (it) { return it.mode ? modeHtml(it.mode) : cmdHtml(it.cmd); }).join('');
    var head = UI.row({ icon: ic(c.icon), label: c.title, val: String(c.items.length), btn: 'data-hm-toggle="' + c.k + '"' });
    return '<div class="hm" data-hm="' + c.k + '">' + head + '<div class="hm__sub">' + inner + '</div></div>';
  });
  var all = UI.row({ icon: 'clipboard', label: 'Tất cả lệnh', btn: 'data-hm-all' });
  var page = document.querySelector('.v3-page');
  var four = [].slice.call(page.querySelectorAll('.tn-sec')).filter(function (e) { return e.textContent.indexOf('Bốn việc') >= 0; })[0];
  if (four) { four.nextElementSibling.remove(); four.remove(); }
  var h1 = page.querySelector('.v3-h1');
  h1.insertAdjacentHTML('afterend', '<div class="tn-rows">' + cats.join('') + all + '</div>');
  page.addEventListener('click', function (e) {
    if (e.target.closest('[data-hm-all]')) { page.classList.add('hm-all'); h1.textContent = 'Tất cả lệnh'; window.scrollTo(0, 0); return; }
    var t = e.target.closest('[data-hm-toggle]'); if (!t) return;
    t.closest('.hm').classList.toggle('is-open');
  });
}"""


def _cmds():
    sys.path.insert(0, str(ROOT))
    from account import help_commands
    out = {}
    for g in help_commands.help_payload()["groups"]:
        for it in g["items"]:
            out.setdefault(it["cmd"], it)
    return out


def _open(world, scheme="light"):
    page, ctx = R.open_page(world, "/help", "[data-copy]", scheme=scheme)
    page.evaluate(INJECT, [DATA, _cmds(), CSS])
    page.wait_for_timeout(250)
    return page, ctx


def test_shoot_helpmodes(world):
    out = HERE / "png"
    out.mkdir(exist_ok=True)
    for old in out.glob("*.png"):
        old.unlink()
    page, ctx = _open(world)
    n = [0]

    def shot(label):
        n[0] += 1
        page.screenshot(path=str(out / ("%02d-%s.png" % (n[0], label))))

    try:
        page.evaluate("window.scrollTo(0, 0)")
        # khung đầu: mọi danh mục + dòng Tất cả lệnh nằm trong 844px
        bottom = page.evaluate("document.querySelector('[data-hm-all]').getBoundingClientRect().bottom")
        assert bottom <= 844, bottom
        shot("trang-dau")
        for c in DATA["categories"]:
            page.evaluate("document.querySelectorAll('.hm.is-open').forEach(e => e.classList.remove('is-open'))")
            page.click('.hm[data-hm="%s"]>[data-hm-toggle]' % c["k"])
            first = next((it["mode"] for it in c["items"] if it.get("mode")), None)
            if first:
                page.click('.hm[data-hm="%s"]>[data-hm-toggle]' % first)
            page.wait_for_timeout(150)
            page.evaluate("window.scrollTo(0, 0)")
            shot("danh-muc-%s" % c["k"])
            # không bước/giới hạn nào bị cắt thành "…"
            cut = page.evaluate("""() => [...document.querySelectorAll('.hm.is-open .hm__t, .hm.is-open .hm__lim span')]
                .filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.textContent)""")
            assert not cut, cut
        page.evaluate("document.querySelectorAll('.hm.is-open').forEach(e => e.classList.remove('is-open'))")
        page.click("[data-hm-all]")
        page.wait_for_timeout(200)
        shot("tat-ca-lenh")
    finally:
        ctx.close()
