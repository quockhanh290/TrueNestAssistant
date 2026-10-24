"""HOIAN known gaps left for after A+B (gate round 4, 24/10/2026). Codex must not
edit this file (R21). Synthetic texts only. Strict xfail: each turns red by
AssertionError on the code merged by HOIAN; fix them in a later lane.

G-HS: the street "Hóa Sơn <n>" is read as the commune Hòa Sơn, now part of the
      new ward Hòa Khánh (Liên Chiểu); a street is not a commune. Already wrong
      on main 47242fa; 3 RID posts.
G-BN: a view of Bà Nà Hills is not a wanted area: "view biển hoặc Bà Nà Hills" is
      read as Hòa Vang by locations.guess_client_area (main: no area); 1 RID post.
G-P:  "P. <name>" is the usual short form of "phường <name>"; the clash rule of
      24/10 keeps the ward only for the full word, so "P. Thanh Khê" is stored
      without the ward. 5 RID posts; the match set is the same (inner city).
"""
import pytest

import db
from decided_harness import set_pronoun, web_paste_decided
from hoian_harness import PHONE, UID, bot_paste, fresh_db

WEB = UID + 1700


def _stored(path, text, monkeypatch):
    if path == "bot":
        set_pronoun(UID)
        _c, reply, errors, rows = bot_paste(UID, text, monkeypatch)
        assert rows, (reply, errors)
        row = db.get_client(rows[0]["id"])
    else:
        _p, status, created = web_paste_decided(WEB, text)
        assert status == 201, created
        row = db.get_client(created["id"])
    return row.get("district"), row.get("ward")


@pytest.mark.xfail(strict=True, reason="HOIAN-AFTER-AB: the street Hóa Sơn is read as the commune Hòa Sơn")
@pytest.mark.parametrize("path", ["bot", "web"])
def test_hoian_after_ab_hoa_son_street_is_not_hoa_khanh(path, fresh_db, monkeypatch):
    got = _stored(path, f"Chị Lan {PHONE} cần thuê 2PN đường Hóa Sơn 7 dưới 10tr", monkeypatch)
    assert got[1] != "Hòa Khánh" and got[0] != "Liên Chiểu", got


@pytest.mark.xfail(strict=True, reason="HOIAN-AFTER-AB: a Bà Nà view is read as the area Hòa Vang")
@pytest.mark.parametrize("path", ["bot", "web"])
def test_hoian_after_ab_ba_na_view_is_not_an_area(path, fresh_db, monkeypatch):
    got = _stored(path, f"Chị Lan {PHONE} cần thuê 2PN có ban công view biển hoặc Bà Nà Hills dưới 10tr",
                  monkeypatch)
    assert got == (None, None), got


@pytest.mark.xfail(strict=True, reason="HOIAN-AFTER-AB: P. <name> is not read as phường <name>")
@pytest.mark.parametrize("path", ["bot", "web"])
def test_hoian_after_ab_p_dot_is_phuong(path, fresh_db, monkeypatch):
    got = _stored(path, f"Chị Lan {PHONE} cần thuê 2PN kiệt Hà Huy Tập - P. Thanh Khê dưới 10tr", monkeypatch)
    assert got[1] == "Thanh Khê", got
