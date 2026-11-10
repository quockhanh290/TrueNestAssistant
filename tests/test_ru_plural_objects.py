"""Russian 'объект' agrees with the count in the viewing template (Khanh 09/11)."""
import pytest

from db import send_message

CASES = [(1, "объект, который"), (2, "объекта, которые"), (5, "объектов, которые"),
         (11, "объектов, которые"), (12, "объектов, которые"), (21, "объект, который"),
         (22, "объекта, которые"), (25, "объектов, которые")]


def _listings(n):
    return [{"id": str(i), "parsed": {"price_vnd": 9_000_000, "bedrooms": 2,
                                      "district": "Sơn Trà"}} for i in range(n)]


@pytest.mark.parametrize("named", [True, False])
@pytest.mark.parametrize("n,phrase", CASES)
def test_viewing_ru_count_agrees(n, phrase, named):
    client = {"name": "Иван"} if named else None
    text = send_message.fill_template("viewing", "ru", client, _listings(n), "Иван",
                                      {"url": "", "compare_url": ""})
    first = text.splitlines()[0]
    assert f"{n} {phrase}" in first, first
    assert "1 объекта" not in first


@pytest.mark.parametrize("n,phrase", CASES)
def test_build_client_message_matches_fill_template(n, phrase):
    text = send_message.build_client_message({"name": "Иван"}, _listings(n), "Иван", "ru",
                                             template="viewing")
    assert f"{n} {phrase}" in text.splitlines()[0]
