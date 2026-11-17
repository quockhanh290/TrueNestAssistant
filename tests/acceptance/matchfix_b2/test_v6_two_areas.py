"""V6 muc 1 (Khanh 17/11): khach viet "A hoac B" -> luu CA HAI khu (accepted_areas), ghep khop mot trong hai.
Khu bi loai ("tru ...") va toa nha / diem moc khong tinh. Bot = web."""
import pytest

from mf2_harness import OWNER, Harness

TR = 1_000_000


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _ls(h):
    return {d: h.listing(district=d, ward=None, building_name=f"V6A{i}", price_vnd=10 * TR)
            for i, d in enumerate(["Sơn Trà", "Hải Châu", "Thanh Khê"])}


@pytest.mark.parametrize("tail,want", [
    ("Sơn Trà hoặc Hải Châu", ["Sơn Trà", "Hải Châu"]),
    ("Sơn Trà, Hải Châu", ["Sơn Trà", "Hải Châu"]),
    ("Sơn Trà or Hải Châu", ["Sơn Trà", "Hải Châu"]),
    ("Sơn Trà hoặc Hải Châu hoặc Thanh Khê", ["Sơn Trà", "Hải Châu", "Thanh Khê"])])
def test_bot_and_web_store_every_named_area(h, tail, want):
    text = f"Khách Lan 0905111222 cần 2PN {tail} dưới 15tr"
    saved = h.paste_client(OWNER, text)
    assert saved is not None and saved.get("accepted_areas") == want, saved
    st, parsed = h.web("POST", "/api/clients/parse", {"kind": "client", "text": text})
    assert st == 200, parsed
    req = (parsed.get("fields") or {}).get("requirements") or {}
    assert req.get("accepted_areas") == saved["accepted_areas"], (req, saved)


def test_either_area_matches_and_third_does_not(h):
    ls = _ls(h)
    saved = h.paste_client(OWNER, "Khách Lan 0905111222 cần 2PN Sơn Trà hoặc Hải Châu dưới 15tr")
    text = h.texts(h.tap(OWNER, f"client:match:{saved['id']}"))
    assert "V6A0" in text and "V6A1" in text and "V6A2" not in text, text


@pytest.mark.parametrize("tail", ["Sơn Trà", "Sơn Trà trừ Hải Châu", "Sơn Trà, không ở Hải Châu"])
def test_single_or_excluded_area_stays_single(h, tail):
    saved = h.paste_client(OWNER, f"Khách Lan 0905111222 cần 2PN {tail} dưới 15tr")
    assert saved is not None and not saved.get("accepted_areas"), saved
    assert saved.get("district") == "Sơn Trà", saved
