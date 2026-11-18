"""HOIAN acceptance, owner decisions 23/10/2026, bot paste path.

Written by the gate (round 0b, base f01dfb2). Codex must not edit this file (R21).
Q1 = option B: a client asking for a place outside the catalog (Hội An and the
other former Quảng Nam units) is saved with no area filter, and the broker is
told, in one shared sentence that names the place and uses the broker's pronoun.
Q2: "Hội An hoặc Đà Nẵng" is saved as all of Đà Nẵng (no area filter).
Q4: An Thượng -> Ngũ Hành Sơn, Bạch Đằng -> Hải Châu, Phước Mỹ -> Sơn Trà,
Phước Ninh -> Hải Châu, so matching can place them.
Q5: a bare "Hoàng Sa" is the street in Sơn Trà, not the special zone.
All steps go through bot.on_callback / bot.on_text (hoian_harness.bot_paste).
"""
import pytest

from decided_harness import LANDMARK_5KM, bot_paste_decided, decided_text, note_lines, uses_pronoun
from hoian_harness import UID, fold, fresh_db

OUTSIDE = ["Hội An", "Điện Bàn", "Tam Kỳ"]


@pytest.mark.parametrize("place", OUTSIDE)
def test_hoian_q1_bot_out_of_area_client_saved_without_area_and_told(place, fresh_db, monkeypatch):
    confirm, reply, errors, rows = bot_paste_decided(UID, decided_text(place), monkeypatch)
    # Today feat_clients.py:829-832 refuses with ward not_in_catalog, no row.
    assert len(rows) == 1, reply  # PINNED: red on f01dfb2 (0 rows)
    row = rows[0]
    assert (row.get("district"), row.get("ward")) == (None, None), row
    assert row.get("accepted_areas") == [] and row.get("excluded_areas") == [], row
    lines = note_lines(confirm + "\n" + reply, place)
    assert lines, (confirm, reply)
    # Broker pronoun is "chị" (decided_harness.set_pronoun); the client is "Anh Minh".
    assert any(uses_pronoun(line) for line in lines), lines


@pytest.mark.parametrize("place", ["Hội An hoặc Đà Nẵng", "Đà Nẵng hoặc Hội An"])
def test_hoian_q2_bot_hoian_or_danang_is_saved_as_all_danang(place, fresh_db, monkeypatch):
    _confirm, reply, errors, rows = bot_paste_decided(UID, decided_text(place), monkeypatch)
    assert len(rows) == 1, reply  # PINNED: red on f01dfb2 (ward Hội An refused)
    row = rows[0]
    assert (row.get("district"), row.get("ward")) == (None, None), row
    assert row.get("accepted_areas") == [] and row.get("excluded_areas") == [], row


NAMED = [("An Thượng", "Ngũ Hành Sơn"), ("Bạch Đằng", "Hải Châu"),
         ("Phước Mỹ", "Sơn Trà"), ("Phước Ninh", "Hải Châu")]


# Cập nhật 17/11 theo V6.5 981e8846 (Khanh 17/11 e): "ở An Thượng" / "ở Bạch Đằng" (địa danh đứng riêng, không có chữ
# "đường", không có quận theo sau) nay theo luật 5 km: district/ward trống, accepted_areas = các phường
# trong 5 km (đo trên danh mục 17/11). Phước Mỹ / Phước Ninh là phường cũ, vẫn về quận của nó (Q4).


@pytest.mark.parametrize("place, district", NAMED)
def test_hoian_q4_bot_named_area_is_saved_under_its_district(place, district, fresh_db, monkeypatch):
    """Cập nhật 17/11 theo V6.5 981e8846: An Thượng / Bạch Đằng đứng riêng -> các phường trong 5 km, không quận."""
    _confirm, reply, errors, rows = bot_paste_decided(UID, decided_text(place), monkeypatch)
    assert errors == [] and len(rows) == 1, (errors, reply)
    if place in LANDMARK_5KM:
        assert rows[0].get("district") is None and rows[0].get("ward") is None, rows[0]
        assert set(rows[0].get("accepted_areas") or []) == set(LANDMARK_5KM[place]), rows[0]
        return
    # Today: An Thượng / Bạch Đằng are not read at all (no area); Phước Mỹ /
    # Phước Ninh are stored as the folded key with no district.
    assert rows[0].get("district") == district, rows[0]  # PINNED: red on f01dfb2 (None)


def test_hoian_q5_bot_bare_hoang_sa_is_the_son_tra_street(fresh_db, monkeypatch):
    _confirm, reply, errors, rows = bot_paste_decided(UID, decided_text("Hoàng Sa"), monkeypatch)
    assert len(rows) == 1, reply  # PINNED: red on f01dfb2 (ward Hoàng Sa refused)
    assert rows[0].get("district") == "Sơn Trà", rows[0]
    assert fold(rows[0].get("ward")) != "hoang sa", rows[0]


@pytest.mark.parametrize("street, place", [("gần đường Núi Thành", "Núi Thành"),
                                           ("gần đường Đông Giang", "Đông Giang")],
                         ids=["nui_thanh", "dong_giang"])
def test_hoian_bot_street_name_is_not_reported_as_out_of_area(street, place, fresh_db, monkeypatch):
    # Núi Thành and Đông Giang are Đà Nẵng streets and former Quảng Nam units.
    # After "đường" they are streets: the client is saved, and the broker is not
    # told that the commune is outside the catalog.
    confirm, reply, errors, rows = bot_paste_decided(UID, decided_text(street), monkeypatch)
    assert len(rows) == 1, reply  # PINNED: red on f01dfb2 (ward refused)
    assert note_lines(confirm + "\n" + reply, place) == [], (confirm, reply)


def test_hoian_guard_bot_inner_city_paste_unchanged(fresh_db, monkeypatch):
    # R17 guard, green on f01dfb2: an old Đà Nẵng district keeps both levels.
    _confirm, reply, errors, rows = bot_paste_decided(UID, decided_text("Sơn Trà"), monkeypatch)
    assert errors == []
    # Gate round 4, owner ruling 24/10 (name clash): a bare old-district name that is
    # also a new ward is the district only, no ward. Was ("Sơn Trà", "Sơn Trà"); the
    # match set is unchanged (measured by the gate over the 94 catalog units).
    assert [(r.get("district"), r.get("ward")) for r in rows] == [("Sơn Trà", None)]
