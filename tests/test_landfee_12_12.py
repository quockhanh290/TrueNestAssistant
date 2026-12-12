"""LANDFEE 12/12: landing noi dung cach tinh phi (25% mot thang tien nha, san/tran) o 3 trang, vi + en.
Chay:  python -m pytest tests/test_landfee_12_12.py --timeout=120 -q"""
import json, re, sys, html
from pathlib import Path

LAND = Path(__file__).resolve().parents[1] / "landing"
sys.path.insert(0, str(LAND))
import build as B  # noqa: E402

BAD = ["hoa hồng thực nhận", "không tính trên tiền nhà", "phí tính trên hoa hồng", "25% hoa hồng", "% hoa hồng",
       "introduction fee", "of the commission you receive", "actual commission", "of commission"]
STAGING = {"fee_on_rent": True, "fee_rate_pct": 25.0, "fee_floor_vnd": 1000000, "fee_cap_vnd": 30000000,
           "fee_max_share_pct": 25.0, "fee_short_months": 6, "fee_window_days": 90}


def _pages(tmp_path, numbers):
    B.build(tmp_path, "staging", numbers, "https://t.me/x")
    out = {}
    for n in ("index.html", "TrueNest-hoi-dap.html", "TrueNest-dieu-khoan.html"):
        t = re.sub(r"<(script|style)\b.*?</\1>", " ", (tmp_path / n).read_text(encoding="utf-8"), flags=re.S)
        out[n] = re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t))).lower()
    return out


def test_no_wrong_fee_phrases_with_staging_numbers(tmp_path):
    base = json.loads((LAND / "src" / "numbers.json").read_text(encoding="utf-8"))
    pages = _pages(tmp_path, dict(base, **STAGING))
    for n, t in pages.items():
        for b in BAD:
            assert b not in t, (n, b)
        assert "tiền nhà" in t and "month's rent" in t, n
