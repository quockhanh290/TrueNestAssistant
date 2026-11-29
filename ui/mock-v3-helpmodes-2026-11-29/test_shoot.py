"""Chụp MẪU 390x844 mục "Các cách dùng bot" của Trợ giúp (v3 /help), bộ màu cl sáng. HELPMODES 29/11.

Máy chủ + trang /help thật (DB tạm, môi giới bịa); mục mới được DỰNG TẠM trong trang bằng chính các hàm UI thật
(UI.sec, UI.row, UI.numTile, UI.pill). Câu chữ ở modes.json, dòng lệnh lấy từ account/help_commands.py.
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

MODES = json.loads((HERE / "modes.json").read_text(encoding="utf-8"))
CSS = (HERE / "helpmodes.css").read_text(encoding="utf-8")

INJECT = """([modes, cmds, css]) => {
  var UI = window.TrueNestUI, I = UI.ICON, esc = UI.esc;
  var st = document.createElement('style'); st.textContent = css; document.head.appendChild(st);
  function ic(names, n) { for (var i = 0; i < names.length; i++) if (I[names[i]]) return names[i]; return 'help'; }
  function cmdRow(c) {
    var d = cmds[c]; if (!d) return '';
    var copy = d.copy ? '<span class="tn-row__chev v3-help__cp" aria-hidden="true">' + I.clipboard(16) + '</span>' : '';
    return '<div class="tn-row tn-row--plain v3-help__row"><span class="tn-row__lb"><b class="v3-help__cmd">' + esc(c) +
      '</b><span class="tn-row__sub">' + esc(d.text) + '</span></span><span class="tn-row__val v3-help__where">' + esc(d.where_label) + '</span>' + copy + '</div>';
  }
  var items = modes.map(function (m) {
    var head = UI.row({ icon: ic(m.icon), label: m.title, sub: m.sub, pill: m.soon ? UI.pill('Sắp có', 'soon') : '', btn: 'data-hm-toggle="' + m.k + '"' });
    var steps = m.steps.map(function (s, i) {
      return '<div class="hm__step">' + UI.numTile(i + 1, m.acc) + '<span class="tn-row__lb"><b>' + esc(s[0]) + '</b><span class="tn-row__sub">' + esc(s[1]) + '</span></span></div>';
    }).join('');
    var cm = (m.cmds || []).map(cmdRow).join('');
    var body = '<div class="hm__body"><p class="hm__what">' + esc(m.what) + '</p><div class="hm__h">CÁCH LÀM</div>' + steps +
      '<div class="hm__lim">' + I.help(16) + '<span>' + esc(m.limit) + '</span></div>' +
      (cm ? '<div class="hm__h">LỆNH LIÊN QUAN</div>' + cm : '') + '</div>';
    return '<div class="hm" data-hm="' + m.k + '">' + head + body + '</div>';
  });
  var page = document.querySelector('.v3-page');
  var h1 = page.querySelector('.v3-h1');
  h1.insertAdjacentHTML('afterend', UI.sec('Các cách dùng bot') + '<div class="tn-rows">' + items.join('') + '</div>');
  var cmdsBox = page.querySelector('[data-cmds]');
  cmdsBox.insertAdjacentHTML('afterbegin', UI.sec('Tất cả lệnh'));
  page.addEventListener('click', function (e) {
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
    page.evaluate(INJECT, [MODES, _cmds(), CSS])
    page.wait_for_timeout(250)
    return page, ctx


def _scroll_to(page, selector, offset=70):
    page.locator(selector).first.evaluate(
        "(e, o) => window.scrollTo(0, e.getBoundingClientRect().top + window.scrollY - o)", offset)
    page.wait_for_timeout(200)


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
        shot("tro-giup-khung-dau")
        _scroll_to(page, '.tn-sec:has-text("Tất cả lệnh")', 20)
        shot("tat-ca-lenh")
        for m in MODES:
            page.evaluate("document.querySelectorAll('.hm.is-open').forEach(e => e.classList.remove('is-open'))")
            page.click('[data-hm-toggle="%s"]' % m["k"])
            page.wait_for_timeout(150)
            _scroll_to(page, '.hm[data-hm="%s"]' % m["k"], 12)
            shot("%s" % m["k"])
            over = page.evaluate("document.querySelector('.hm.is-open').getBoundingClientRect().bottom - window.innerHeight")
            if over > 10:
                page.evaluate("window.scrollBy(0, %d)" % (over + 24))
                page.wait_for_timeout(150)
                shot("%s-tiep" % m["k"])
    finally:
        ctx.close()
