"""UIFORM3-24-11: nhãn đơn vị "theo người" của điện và nước thống nhất thành "đ/người/tháng" (kiểu giá như "đ/kWh").

Khanh chọn kiểu ghi giá "/người"; giữ "/tháng" để không mất thông tin (điều phối 24/11).
Bài đăng nước không đổi ("100.000đ/người/tháng"); chỉ điện đổi từ "Theo người".
Chữ ko/zh/ru/en giữ nguyên. Chạy: python -m pytest tests/test_uiform3_per_person_label.py -q
"""
import json
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
LABEL = "đ/người/tháng"
OLD = "Theo đầu người"
UI_FILES = ["webapp/static/v2/pages-canxem.js", "webapp/static/v3/pages-canxem.js", "webapp/static/v3/pages-dupupdate.js"]


def _codes():
    return json.loads((ROOT / "data" / "listing_codes.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("field", ["electricity_unit", "water_unit"])
def test_code_table_per_person_vi_is_the_price_style_label(field):
    assert _codes()[field]["per_person"]["vi"] == LABEL


def test_other_languages_of_per_person_are_unchanged():
    c = _codes()
    assert {k: v for k, v in c["electricity_unit"]["per_person"].items() if k != "vi"} == {
        "en": "per person", "ko": "인당", "zh": "按人计", "ru": "с человека"}
    assert {k: v for k, v in c["water_unit"]["per_person"].items() if k != "vi"} == {
        "en": "per person/month", "ko": "인당/월", "zh": "每人每月", "ru": "с человека в месяц"}


def test_rules_label_table_uses_the_same_label():
    from db.listing_rules import LISTING_VALUE_LABELS_VI as t
    assert t["electricity_unit"]["per_person"] == LABEL
    assert t["water_unit"]["per_person"] == LABEL


@pytest.mark.parametrize("rel", UI_FILES)
def test_ui_label_maps_use_the_same_label(rel):
    text = (ROOT / rel).read_text(encoding="utf-8")
    assert OLD not in text, "%s còn nhãn cũ %r" % (rel, OLD)
    assert len(re.findall(r"per_person:\s*'%s'" % re.escape(LABEL), text)) == 2, "%s thiếu nhãn mới ở điện hoặc nước" % rel


@pytest.mark.parametrize("rel", ["webapp/static/v2/pages-listings.js", "webapp/static/v3/pages-listings.js"])
@pytest.mark.parametrize("field,value,expected", [(3500, LABEL, "3.500đ/người/tháng"), (100000, LABEL, "100.000đ/người/tháng")])
def test_money_joins_unit_without_a_middle_dot(rel, field, value, expected):
    text = (ROOT / rel).read_text(encoding="utf-8")
    m = re.search(r"function money\(v, unit\) \{.*?\n  \}", text, re.S)
    assert m, "không thấy hàm money trong %s" % rel
    out = subprocess.run(["node", "-e", "var T = function (v) { return v; }, EN_ = false; " + m.group(0) + "; process.stdout.write(money(%d, %s))" % (field, json.dumps(value))],
                         check=True, capture_output=True, text=True, encoding="utf-8").stdout
    assert out == expected, out
