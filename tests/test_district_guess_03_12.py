"""RENTERINTAKEA 03/12 (Khanh quyết mục 3): AI/luật tự suy quận bừa (holdout 1: h01, h11, h40). Opus viết.

ACCEPTANCE FILE: người code không sửa, đổi tên, skip hay xfail gì ở đây; chỉ sửa code sản phẩm.

Luật có sẵn (giữ): «trung tâm / city centre / downtown» = muốn Hải Châu (chủ dự án quyết 19/10/2026);
«không quá xa / not too far from / không cần ở ...» trước nó = không nói gì về khu (20/10/2026).
Sửa (cùng tinh thần 20/10):
- «ngoài trung tâm», «xa trung tâm», «cách trung tâm X phút», «outside the city centre», «away from / far from
  downtown» là KHÔNG muốn ở trung tâm hoặc chỉ nói khoảng cách: không được ra Hải Châu (h01, h11).
- AI trả mọi quận Đà Nẵng (≥ 6 quận cũ) = «quận nào cũng được»: không giới hạn khu (h40).
- Câu ghi «trung tâm» trơn vẫn ra Hải Châu (h09); AI ghi đúng 1–2 quận vẫn giữ.
"""
import datetime as dt
import json
import os
import tempfile
import urllib.request

import pytest

os.environ.setdefault("BOT_DB_PATH", os.path.join(tempfile.mkdtemp(prefix="district_guess_"), "t.db"))

from ai import ai_budget, ai_health, demand_ai  # noqa: E402

NOW = dt.datetime(2026, 12, 3, 12, 0, tzinfo=dt.timezone(dt.timedelta(hours=7)))
ALL7 = ["Hải Châu", "Thanh Khê", "Sơn Trà", "Ngũ Hành Sơn", "Liên Chiểu", "Cẩm Lệ", "Hòa Vang"]

H01 = ("TÌM CĂN HỘ 1PN CHO NUÔI PET Mình cần tìm thuê gấp 1 căn hộ 1 phòng ngủ đầy đủ nội thất. Tiêu chí cụ thể: "
       "- Khu vực: Ngoài trung tâm cho thoáng mát, rộng rãi. - Thời hạn thuê: Hợp đồng 2 tháng. "
       "- Ngân sách: Dưới 15 triệu/tháng.")
H11 = ("Gia đình tôi chuyển về Đà Nẵng làm việc lâu dài. Cần thuê nhà nguyên căn : - Vị trí cách trung tâm, sân bay "
       "khoảng 15 - 20p xe máy - Nhà 2 phòng ngủ trở lên, sạch sẽ, ko bị ngập ạ - Giá thuê thỏa thuận.")
H40 = "我在找房间或公寓,想和女朋友一起住。预算:每月最多500万越盾。区域要安静,不吵。岘港各区都可以考虑。"
H09 = ("Cần thuê nhà trung tâm Đà Nẵng. Cần tìm 1 căn Studio nhỏ, xe hơi ra vào được, có bàn làm việc và ở khu vực "
       "trung tâm tiện di chuyển. Hợp đồng 6 tháng.")


class _Resp:
    def __init__(self, text):
        self.body = json.dumps({"content": [{"type": "text", "text": text}],
                                "usage": {"input_tokens": 1, "output_tokens": 1}}).encode("utf-8")

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *_a):
        return False


@pytest.fixture
def read(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setattr(ai_budget, "reserve", lambda *a, **k: {"t": 1})
    monkeypatch.setattr(ai_budget, "settle", lambda *a, **k: None)
    monkeypatch.setattr(ai_health, "ok", lambda *a, **k: None)
    monkeypatch.setattr(ai_health, "failed", lambda *a, **k: None)

    def run(text, answer=None):
        def urlopen(req, timeout=None, **_k):
            if answer is None:
                raise OSError("AI down")
            return _Resp(answer)
        monkeypatch.setattr(urllib.request, "urlopen", urlopen)
        return demand_ai.read_demand_ex(text, NOW)["parsed"]
    return run


def _districts(parsed):
    return [a.get("district") for a in (parsed.get("areas") or [])]


# ---- luật: ngoài / cách / xa trung tâm ------------------------------------------------------------------------
@pytest.mark.parametrize("text", [
    H01,
    H11,
    "Cần căn hộ xa trung tâm, yên tĩnh, tối đa 10 triệu",
    "Looking for a 2 bedroom apartment outside the city centre, max 15 million",
    "Apartment away from downtown, quiet street, 2 bedrooms",
    "Studio far from the city center please, budget 7 million",
])
def test_outside_or_distance_from_centre_is_not_hai_chau(read, text):
    assert "Hải Châu" not in _districts(read(text))


@pytest.mark.parametrize("text", [H01, H11])
def test_outside_centre_with_ai_null_districts(read, text):
    got = read(text, '{"bedrooms":[1],"districts":null,"property_type":"apartment"}')
    assert "Hải Châu" not in _districts(got)


@pytest.mark.parametrize("text", [
    H09,
    "Cần căn hộ 1 phòng ngủ ở trung tâm, tối đa 12 triệu",
    "Apartment in the city centre, 1 bedroom",
])
def test_plain_centre_is_still_hai_chau(read, text):
    assert "Hải Châu" in _districts(read(text))


# ---- AI: mọi quận = không giới hạn ----------------------------------------------------------------------------
def test_ai_every_district_means_no_area_limit(read):
    got = read(H40, json.dumps({"max_price_vnd": 5000000, "districts": ALL7, "property_type": "room"},
                               ensure_ascii=False))
    assert not got.get("areas") and not got.get("district")
    assert got.get("max_price") == 5000000


def test_ai_six_old_districts_also_means_no_limit(read):
    got = read(H40, json.dumps({"districts": ALL7[:6]}, ensure_ascii=False))
    assert not got.get("areas")


def test_ai_two_named_districts_kept(read):
    got = read("Cần căn hộ ở Sơn Trà hoặc Ngũ Hành Sơn, 2 phòng ngủ",
               json.dumps({"bedrooms": [2], "districts": ["Sơn Trà", "Ngũ Hành Sơn"]}, ensure_ascii=False))
    assert set(_districts(got)) == {"Sơn Trà", "Ngũ Hành Sơn"}
