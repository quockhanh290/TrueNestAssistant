"""DESCFIX2 acceptance harness (09/11/2026). Owner decision (popup 09/11): EVERY post goes to the AI, the machine road
(RAWDESC4 machine_features/compose of a fixed lexicon for non-Vietnamese posts) is no longer used to write text;
the prompt is tuned so the AI keeps every idea (view, near/far, new condition, house rules, lease terms,
furniture, building amenities). Final gate unchanged and NOT here (holdout-6, blind): 0 contact leak / 180,
keeps >= 90% of features (empty text counts 0), 0 invented, soft errors <= 2 / 60 posts.

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code / data/desc_ai_prompt.txt only (codex_rules R21). The strict xfail
markers (reason "DESCFIX2 chưa code") are removed by the gate once the code lands.

WHAT THE CODER MUST CHANGE (contract)
1. db.rawdesc.draft_from_source: no language branch. Every listing with has_source() goes: off -> no_source ->
   no_key -> cap -> desc_ai.call_model(filtered_source(raw), known) -> check_features -> compose_description,
   one desc_ai_calls row per call, result "route": "ai". machine_features/is_vietnamese may stay as functions
   (their unit tests in rawdesc4/ stay green) but draft_from_source must not call machine_features.
2. db.rawdesc.check_features on an ENGLISH (or any language) source with Vietnamese "vi":
   * keeps true features (lists below): the caps MAX_FEATURES_IN / MAX_FEATURES must let a 22-feature post
     through, and "giá" inside a rule ("điện nước theo giá nhà nước") is not a price;
   * drops new over-claims with a reason starting "overclaim_" (cases in test_descfix2_check_en.py):
     a view/target the quote does not name (view công viên <- "Garden views"), a view taken from the list
     describing a nearby place ("...walk to the best beach in Da Nang: • Mountain views"), a feature of ONE of
     several offered units that carry their own price ("One Walking Street View Suite without Kitchen 9,500,000"),
     a deposit / lease length or minimum stay / pets feature (owner 09/11: these have their own lines).
   * MAX_CHARS = 700 and no 3-sentence limit (owner 09/11).
4. db.rawdesc.filtered_source: words right after "Contact Us:" / "Liên hệ:" with no separator are not all cut;
   only the phone/name/link/handle/contact words go, the description of the unit after them stays.
3. data/desc_ai_prompt.txt: accepts a post in any language, answers "vi" in Vietnamese, names the owner's
   idea list, and its "At most N features" equals rawdesc.MAX_FEATURES_IN.

DATA (both SEEN sets: used to tune, so numbers here are a development check, not the blind gate)
* ../descfix/holdout4_items.jsonl  = holdout-4 with fake phones/handles (made for DESCFIX).
* holdout5_items.jsonl            = .coord/rawdesc/holdout-5/items.jsonl the same way: every phone run of
  9+ digits keeps its first 3 digits and grouping, the rest are random digits; every @handle and t.me/ name is
  replaced letter-for-letter (case and digits kept). Checked when made (09/11, main 9988efe): same has_source
  for all 60 (no post without source), same language split (40 non-Vietnamese), same filtered_source length,
  contact_names identical except the replaced handles.
* KEEP lists below = the features a human grader would count "phải giữ" for holdout-5 posts the machine road
  lost most on (#1, #6, #13, #43, #52, #55; grade/notes.md). Written by the gate from the post text; the grader's
  own per-feature list was not stored, so these are a reconstruction (same posts, similar counts), every quote
  copied verbatim from the post. Owner 09/11 (second popup): the description never repeats what has its own line
  (price, bedrooms, m², deposit, lease length / minimum stay, pets), so lease items are NOT in KEEP: 68 features.
"""
import json
import pathlib
import sys

import pytest

HERE = pathlib.Path(__file__).resolve().parent
DESCFIX = HERE.parent / "descfix"
for p in (str(HERE.parents[2]), str(DESCFIX)):
    if p not in sys.path:
        sys.path.insert(0, p)

from descfix_harness import (FAKE_KEY, PARSED, RAW_EN, RAW_VI_ONE_LINE, World, leaks, letters,  # noqa: E402,F401
                             load_items as load_holdout4, need, vn_phones)

TODO = "DESCFIX2 chưa code"


@pytest.fixture
def world(monkeypatch, tmp_path):
    return World(monkeypatch, str(tmp_path / "descfix2.db"))


def load_holdout5():
    with open(HERE / "holdout5_items.jsonl", encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    assert len(rows) == 60 and [r["n"] for r in rows] == list(range(1, 61))
    return {r["n"]: r for r in rows}


def settings_reset(path):
    try:
        from db import settings
        settings._invalidate(path)
    except Exception:
        pass


def check(features, raw, known=None):
    """check_features exactly as draft_from_source calls it: source = filtered_source(raw)."""
    rawdesc = need("db.rawdesc")
    source = rawdesc.filtered_source(raw)
    return rawdesc.check_features(features, source=source, raw_text=raw, known=known or {})


def F(vi, quote):
    return {"vi": vi, "quote": quote}


# Known fields per post (what the app already shows on its own lines; only the place names matter to the check).
KNOWN = {
    1: {"street": "Nguyễn Lữ", "district": "Hải Châu"},
    6: {"street": "Võ Văn Kiệt", "district": "Sơn Trà"},
    13: {"building_name": "Elysia Complex", "district": "Ngũ Hành Sơn"},
    43: {"building_name": "Hoàng Anh Gia Lai", "district": "Hải Châu"},
    52: {"ward": "Cẩm Hà", "district": "Hội An"},
    55: {"district": "Sơn Trà"},
}

KEEP = {
    1: [
        F("căn hộ mới 100%", "100% brand-new apartment"),
        F("nội thất mới đầy đủ", "Fully furnished with new furniture"),
        F("cửa sổ nhỏ", "Small window"),
        F("thiết kế hiện đại, sạch sẽ", "Modern & clean design"),
        F("khu dân cư yên tĩnh", "Quiet residential area"),
        F("tiện đến quán cà phê, nhà hàng, đường chính",
          "Convenient access to cafés, restaurants, local amenities & main roads"),
    ],
    6: [
        F("nội thất mới, thiết kế hiện đại", "new furnishings and modern design"),
        F("hồ bơi riêng", "Private pool"),
        F("phòng khách và khu sinh hoạt chung rộng", "spacious living room and common area"),
        F("hai giường 1m8, ba giường 1m6, một sofa giường", "two 1.8m beds, three 1.6m beds, and one sofa bed"),
        F("bếp đầy đủ dụng cụ", "Fully equipped kitchen"),
        F("nằm trên đường rộng, dễ đi lại", "located on a wide road for easy access"),
    ],
    13: [
        F("biệt thự mới xây", "Brand-new villa – newly built"),
        F("thiết kế hiện đại", "Modern and contemporary design"),
        F("thang máy giữa các tầng", "Convenient elevator access between floors"),
        F("dọn vào ở ngay", "Move-in ready"),
        F("không gian sống rộng rãi, thoải mái", "Spacious and comfortable living environment"),
        F("phù hợp gia đình, người đi làm, người nước ngoài",
          "Suitable for families, professionals, or expatriates"),
    ],
    43: [
        F("bếp đầy đủ dụng cụ", "Fully equipped kitchen"),
        F("máy rửa bát", "Dishwasher"),
        F("lò nướng", "Oven"),
        F("hồ bơi", "Swimming pool"),
        F("công viên trong khu", "Park"),
        F("khu vui chơi trẻ em", "Kids’ playground"),
        F("siêu thị mini", "Mini supermarket"),
        F("bảo vệ 24/7", "24/7 security"),
        F("cách sân bay và ga tàu khoảng 1km", "Approx. 1km from the airport & train station"),
        F("cách bệnh viện Hoàn Mỹ khoảng 650m", "Hoan My Hospital ~650m"),
        F("gần trường học", "Near schools"),
        F("gần Aeon Mall, chợ và siêu thị", "Near Aeon Mall, local markets & supermarkets"),
        F("điện nước theo giá nhà nước", "Electricity & water at government rates"),
    ],
    52: [
        F("khu vườn riêng bao quanh", "surrounded by a private garden"),
        F("nội thất mới hoàn toàn", "brand-new furniture"),
        F("không gian sống rộng rãi, thoáng", "a spacious, airy living environment"),
        F("phòng ngủ khép kín, đều có điều hoà", "ensuite bedrooms, all with air conditioning"),
        F("view vườn từ phòng ngủ và ban công", "Garden views from the bedrooms and balconies"),
        F("phòng khách rộng có sofa và TV", "Spacious living room with sofa and TV"),
        F("hệ thống camera", "Camera system"),
        F("khu ăn có cửa sổ lớn nhìn ra cây xanh", "Dining area with large windows overlooking greenery"),
        F("bếp đầy đủ với quầy bar hiện đại", "Fully equipped kitchen with modern bar counter"),
        F("khu giặt phơi riêng", "Separate laundry and drying area"),
        F("phòng làm việc riêng ở tầng 2", "Dedicated working room on the second floor"),
        F("ban công rộng", "Spacious balcony"),
        F("wifi tốc độ cao", "High-speed Wi-Fi"),
        F("cách phố cổ khoảng 2,5 km", "Approx. 2.5 km from Hoi An Ancient Town"),
        F("cách biển An Bàng khoảng 3,5 km", "Approx. 3.5 km from An Bang Beach"),
        F("cách hồ Tân An khoảng 300m", "Approx. 300m from Tan An Lake"),
    ],
    55: [
        F("không gian làm việc chung trên sân thượng", "Guest rooftop workspace"),
        F("spa ngay dưới toà nhà", "a full-service spa below"),
        F("cải tạo mới năm 2025", "Fully renovated in 2025"),
        F("không ẩm mốc, không côn trùng", "No mold or bugs"),
        F("đồ mới toàn bộ: giường, nội thất, phòng tắm", "Brand new everything beds, furniture, bathrooms"),
        F("tivi thông minh HD", "HD Smart TV with HDMI connection"),
        F("vòi sen mưa", "rain shower"),
        F("giường queen, ga kiểu khách sạn", "Queen size bed with hotel style sheets"),
        F("điều hoà mới", "Brand new A/C"),
        F("quạt đứng và két an toàn", "Floor fan & safety box"),
        F("thay ga và khăn hằng tuần", "Fresh sheets & towels provided weekly"),
        F("khu phố sôi động, thân thiện người nước ngoài", "a vibrant expat-friendly neighborhood"),
        F("gần nhà hàng chay, phòng gym, quán cà phê", "Vegan restaurants, gyms, juice bars, and coffee shops"),
        F("5 phút đi bộ tới biển", "5-minute walk to the best beach in Da Nang"),
        F("dọn phòng hằng tuần", "1 weekly maid cleaning"),
        F("máy giặt và khu phơi miễn phí", "Free washing machine & drying area for tenants"),
        F("spa tại chỗ", "On-site spa"),
        F("ra vào ban đêm bằng mã PIN riêng", "Night access via personal PIN code"),
        F("wifi riêng tốc độ cao cho phòng và sân thượng", "Dedicated high-speed WiFi for rooms & rooftop workspace"),
        F("chỗ để xe trước nhà", "Bike parking in front"),
        F("không tổ chức tiệc", "No parties"),
    ],
}
