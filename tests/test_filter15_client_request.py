"""FILTER15 synthetic regressions; every sentence here is authored, not corpus text.

``F15_IMPL`` (a path to a client_request.py copy) lets the same tests run against an
older copy for the red-before proof; without it the real module is used.
"""
import os
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _load():
    path = os.environ.get("F15_IMPL")
    if not path:
        from broker_clients import client_request
        return client_request
    module = types.ModuleType("client_request_under_test")
    module.__file__ = str(ROOT / "broker_clients/client_request.py")  # data files sit next to the real module
    exec(compile(Path(path).read_text(encoding="utf-8"), path, "exec"), module.__dict__)
    return module


cr = _load()
parse = cr.parse_client_request


def names(got, key="areas"):
    return {a["name"] for a in got.get(key, [])}


# 1. "thoi han" / "trong" name a duration ------------------------------------

@pytest.mark.parametrize("text", [
    "Tìm studio trong 3 tháng",
    "Tìm studio trong 3 tháng (có thể gia hạn 1 năm)",
    "Cần căn hộ, thời hạn 3 tháng trở lên",
    "Thời hạn 3 tháng",
])
def test_filter15_trong_and_thoi_han_give_the_lease(text):
    assert parse(text)["lease_months"] == 3


@pytest.mark.parametrize("text", [
    "Trong 3 ngày tới cần nhà",
    "Cần thuê nhà cách trung tâm trong vòng 3 km",
    "Cần thuê căn hộ trong tháng 11 dọn vào",
    "Tìm studio, trong 2 tháng nữa chuyển vào",
])
def test_filter15_trong_is_not_always_a_lease(text):
    assert "lease_months" not in parse(text)


# 2. A hedge covers the whole list after it ------------------------------------

@pytest.mark.parametrize("text", [
    "Cần thuê căn hộ không quá xa bãi biển hoặc trung tâm",
    "Need an apartment not too far from the beach or the city centre",
    "Need an apartment not too far from the beach, near the city center",
])
def test_filter15_hedge_covers_second_list_item(text):
    got = parse(text)
    assert "areas" not in got and "excluded_areas" not in got


def test_filter15_new_request_after_hedge_keeps_the_centre():
    got = parse("Need an apartment not too far from the beach, but I want the city center")
    assert {a["district"] for a in got["areas"]} == {"Hải Châu"}
