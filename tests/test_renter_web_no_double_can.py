"""RENTERCOPY 07/12: the web renter screens drop their own "Căn" when the home title already starts with it
(same rule as renter_text._home_no_double_can on the bot). Runs the real fill() of each file under node."""
import json
import pathlib
import re
import shutil
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
FILES = ["webapp/static/v2/pages-debrief.js", "webapp/static/v2/pages-dealcheck.js", "webapp/static/v3/renter3.js"]
NODE = shutil.which("node")


def _fill_src(rel):
    src = (ROOT / rel).read_text(encoding="utf8")
    start = src.index("function fill(")
    one = src[start:src.index(chr(10), start)]
    if not one.rstrip().endswith("{"):
        return one
    return src[start:src.index(chr(10) + "  }", start) + 4]


@pytest.mark.skipif(NODE is None, reason="node missing")
@pytest.mark.parametrize("rel", FILES)
def test_no_can_can(rel):
    body = _fill_src(rel)
    js = body + """
var T = 'Căn {home}: bạn đang ở bước nào rồi?', E = '{home}: where are you?';
console.log(JSON.stringify([fill(T, {home: 'Căn hộ 3PN Sơn Trà'}), fill(T, {home: 'căn hộ 2PN'}), fill(T, {home: 'Studio An Thượng'}),
  fill(T, {home: 'Căn'}), fill(E, {home: 'Căn hộ 3PN'})]));"""
    out = json.loads(subprocess.run([NODE, "-e", js], capture_output=True, text=True, encoding="utf8", timeout=60, check=True).stdout)
    assert out[0] == "Căn hộ 3PN Sơn Trà: bạn đang ở bước nào rồi?"
    assert out[1] == "Căn hộ 2PN: bạn đang ở bước nào rồi?"
    assert out[2] == "Căn Studio An Thượng: bạn đang ở bước nào rồi?"
    assert out[3] == "Căn: bạn đang ở bước nào rồi?"
    assert out[4] == "Căn hộ 3PN: where are you?"
    assert "Căn Căn" not in "".join(out)


def test_debrief_head_strips_template_before_mark():
    src = (ROOT / "webapp/static/v2/pages-debrief.js").read_text(encoding="utf8")
    assert r"replace(/[Cc]ăn \{home\}/g, '{home}')" in src
