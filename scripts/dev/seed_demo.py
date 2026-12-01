"""DEMO DATA 30/11: gieo một bộ dữ liệu demo đầy đủ, đẹp, KHÔNG có dữ liệu thật vào một DB SQLite riêng.

Dùng cho ảnh chụp / video của trang giới thiệu (mini app môi giới v3 + trang chia sẻ /s/).
Mọi ảnh là ảnh công khai trên Wikimedia Commons (CC0 / Public domain / CC BY), tự lưu trong
data/demo/img/, nguồn + tác giả + giấy phép trong data/demo/CREDITS.md. Tên, số điện thoại,
tên toà nhà đều bịa (số dạng 0900 000 xxx).

Chạy (PowerShell, trong worktree):
    python scripts/dev/seed_demo.py --db .coord/demo-data-2026-11-30/demo.db
    $env:BOT_DB_PATH = ".coord/demo-data-2026-11-30/demo.db"; $env:WEBAPP_DEV = "1"; $env:WEBAPP_PORT = "8091"
    python webapp/server.py
    # mở http://localhost:8091/v3/?demo=1&broker_id=900000101

Script TỪ CHỐI: tệp tên broker_bot.db, mọi đường dẫn dưới /opt/truenest, thư mục gốc repo chính
D:\\TrueNest\\TrueNestAssistant (ngoài .coord/ và .claude/worktrees/), và DB đã có mà không mang dấu demo.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IMG_DIR = ROOT / "data" / "demo" / "img"
MAIN_BROKER = 900000101
OTHER_BROKERS = (900000102, 900000103, 900000104)
MARKER_TABLE = "demo_seed_marker"
CC0_LICENSES = ("CC0", "Public domain")
VN = dt.timezone(dt.timedelta(hours=7))


# ------------------------------------------------------------------ an toàn đường dẫn
def refuse_reason(db_path):
    """Lý do từ chối (chuỗi) hoặc None nếu được phép gieo vào db_path."""
    p = Path(db_path).resolve()
    norm = str(p).replace("\\", "/").lower()
    if p.name.lower() == "broker_bot.db":
        return "không bao giờ gieo vào broker_bot.db"
    if norm.split(":", 1)[-1].startswith("/opt/truenest") or os.environ.get("TRUENEST_ENV"):
        return "không gieo trên VPS"
    main_repo = "d:/truenest/truenestassistant/"
    if norm.startswith(main_repo):
        rest = norm[len(main_repo):]
        if not (rest.startswith(".coord/") or rest.startswith(".claude/worktrees/")):
            return "trong repo chính chỉ được gieo dưới .coord/ hoặc .claude/worktrees/"
    if p.exists() and p.stat().st_size > 0:
        try:
            conn = sqlite3.connect("file:%s?mode=ro" % p.as_posix(), uri=True)
            try:
                ok = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?",
                                  (MARKER_TABLE,)).fetchone()
            finally:
                conn.close()
        except sqlite3.Error:
            ok = None
        if not ok:
            return "DB đã có và không phải DB demo (thiếu bảng %s)" % MARKER_TABLE
    return None


# ------------------------------------------------------------------ dữ liệu
def credits():
    """{tên ảnh: giấy phép} đọc từ CREDITS.md (bảng markdown)."""
    out = {}
    for line in (ROOT / "data" / "demo" / "CREDITS.md").read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 4 and cells[0].endswith(".jpg"):
            out[cells[0]] = cells[3]
    return out


# Ảnh theo nhóm: living, bedroom, kitchen, bath, pool, exterior, area (xem CREDITS.md).
def pick(seq):
    return ["%s.jpg" % s for s in seq]


B = "Đà Nẵng"
LISTINGS = [
    # (mã, ảnh, trạng thái, ngày tạo cách đây, parsed)
    ("L01", pick(["pool-07", "living-04", "bedroom-01", "kitchen-02", "bath-03", "pool-10", "area-02"]), "submitted", 2, dict(
        property_type="apartment", property_subtype="lux_apt", bedrooms=2, bathrooms=2, area_m2=78, price_vnd=16_500_000,
        district="Sơn Trà", ward="Phước Mỹ", street="Võ Nguyên Giáp", building_name="Sea Breeze Tower", floor_number=18,
        unit_number="B1805", view="sea", balcony_direction="east", furnishing="full",
        amenities=["pool", "gym", "elevator", "security", "parking", "ac", "wifi", "balcony", "washing_machine"],
        highlights=["View biển trực diện", "Hồ bơi vô cực", "Cách biển 2 phút đi bộ"], pet_policy="small_only",
        deposit_months=1, min_lease_months=6, pay_months=1, electricity_price=3500, water_price=100000, water_unit="per_person",
        management_fee=600000, foreigner_ok="yes", lease_type="long_term",
        description="Căn góc tầng 18, hai mặt kính nhìn thẳng biển Mỹ Khê. Nội thất gỗ sáng, bếp đủ đồ, máy giặt riêng. "
                    "Toà nhà có hồ bơi vô cực tầng thượng, gym và bảo vệ 24/7.")),
    ("L02", pick(["living-01", "bedroom-05", "kitchen-05", "bath-02", "exterior-01"]), "submitted", 5, dict(
        property_type="apartment", bedrooms=1, bathrooms=1, area_m2=52, price_vnd=9_500_000,
        district="Ngũ Hành Sơn", ward="Mỹ An", street="An Thượng 2", building_name="An Thượng Loft", floor_number=6,
        unit_number="A603", view="city", balcony_direction="south", furnishing="full",
        amenities=["elevator", "security", "ac", "wifi", "washing_machine", "kitchen", "cleaning"],
        highlights=["Gần biển", "Khu yên tĩnh", "Nhiều ánh sáng tự nhiên"], pet_policy="allowed",
        deposit_months=1, min_lease_months=3, pay_months=1, electricity_price=3800, water_price=30000,
        management_fee=300000, foreigner_ok="yes", lease_type="flexible", area_landmark="an_thuong",
        description="Căn 1 phòng ngủ ngay phố Tây An Thượng, đi bộ 5 phút ra biển. Dọn phòng 2 lần/tuần, "
                    "nhận nuôi mèo nhỏ. Phù hợp khách nước ngoài làm việc từ xa.")),
    ("L03", pick(["living-05", "bedroom-04", "kitchen-08", "bath-04", "area-05"]), "submitted", 9, dict(
        property_type="studio", property_subtype="serviced", bedrooms=0, bathrooms=1, area_m2=35, price_vnd=6_800_000,
        district="Hải Châu", ward="Thạch Thang", street="Bạch Đằng", building_name="Riverside Pearl", floor_number=9,
        unit_number="905", view="river", balcony_direction="east", furnishing="full",
        amenities=["elevator", "security", "ac", "wifi", "cleaning", "laundry_service", "kitchen"],
        highlights=["View sông", "Gần cầu Rồng", "Vị trí trung tâm"], pet_policy="not_allowed",
        deposit_months=1, min_lease_months=1, pay_months=1, electricity_price=4000, water_price=100000, water_unit="flat_month",
        management_fee=0, foreigner_ok="yes", lease_type="flexible",
        description="Studio dịch vụ nhìn sông Hàn, giá đã gồm dọn phòng và giặt ủi mỗi tuần. "
                    "Đi bộ ra cầu Rồng 6 phút, xuống phố cà phê Bạch Đằng ngay dưới nhà.")),
    ("L04", pick(["pool-05", "living-03", "bedroom-03", "bedroom-08", "kitchen-03", "bath-05", "pool-09"]), "submitted", 1, dict(
        property_type="apartment", property_subtype="lux_apt", bedrooms=3, bathrooms=2, area_m2=112, price_vnd=28_000_000,
        district="Sơn Trà", ward="An Hải Bắc", street="Trần Hưng Đạo", building_name="Sông Hàn Residence", floor_number=24,
        unit_number="C2402", view="river", balcony_direction="west", furnishing="full",
        amenities=["pool", "gym", "elevator", "security", "parking", "ac", "wifi", "balcony", "spa_sauna", "washing_machine", "dryer"],
        highlights=["View sông", "Gần cầu Rồng", "Phòng gym", "Chỗ đậu ô tô"], pet_policy="ask",
        deposit_months=2, min_lease_months=12, pay_months=3, electricity_price=3500, water_price=15000,
        management_fee=1_200_000, foreigner_ok="yes", lease_type="long_term",
        description="Căn 3 phòng ngủ tầng 24 nhìn trọn sông Hàn và cầu Rồng. Hai ban công, bếp mở, phòng giặt riêng. "
                    "Hợp gia đình có con nhỏ, gần trường quốc tế và siêu thị.")),
    ("L05", pick(["exterior-07", "living-07", "bedroom-12", "kitchen-09", "bath-01", "exterior-08"]), "submitted", 12, dict(
        property_type="house", property_subtype="street_house", bedrooms=3, bathrooms=3, area_m2=150, price_vnd=18_000_000,
        district="Ngũ Hành Sơn", ward="Khuê Mỹ", street="Lê Quang Đạo", alley_info="Mặt tiền đường 7,5 m", house_floors=3,
        view="street", furnishing="basic",
        amenities=["parking", "ac", "wifi", "kitchen", "balcony", "rooftop_terrace", "washing_machine"],
        highlights=["Sân thượng", "Chỗ đậu ô tô", "Khu yên tĩnh"], pet_policy="allowed",
        deposit_months=2, min_lease_months=12, pay_months=3, electricity_price=3000, water_price=12000,
        foreigner_ok="yes", lease_type="long_term",
        description="Nhà 3 tầng mặt tiền, sân trước để ô tô, sân thượng phơi đồ và trồng cây. "
                    "3 phòng ngủ đều có WC riêng, cách biển Mỹ Khê 800 m.")),
    ("L06", pick(["pool-12", "exterior-02", "living-08", "bedroom-07", "bedroom-09", "kitchen-12", "bath-03", "pool-11"]), "submitted", 3, dict(
        property_type="villa", bedrooms=4, bathrooms=5, area_m2=320, land_area_m2=320, floor_area_m2=420, price_vnd=55_000_000,
        district="Ngũ Hành Sơn", ward="Hòa Hải", street="Trường Sa", house_floors=2, view="sea", furnishing="full",
        amenities=["pool", "garden", "parking", "security", "ac", "wifi", "bbq", "bathtub", "kitchen", "washing_machine", "dryer"],
        highlights=["Hồ bơi", "Khu BBQ", "Nhiều cây xanh", "Gần biển"], pet_policy="allowed",
        deposit_months=2, min_lease_months=6, pay_months=3, electricity_price=3500, water_price=15000,
        foreigner_ok="yes", lease_type="long_term", area_landmark="non_nuoc",
        description="Biệt thự 4 phòng ngủ có hồ bơi riêng 40 m², vườn nhiệt đới và khu BBQ. "
                    "Đi bộ 3 phút ra biển, có người làm vườn và vệ sinh hồ bơi hằng tuần.")),
    ("L07", pick(["living-02", "bedroom-10", "kitchen-04", "bath-04", "area-01"]), "submitted", 7, dict(
        property_type="apartment", bedrooms=2, bathrooms=2, area_m2=70, price_vnd=12_500_000,
        district="Sơn Trà", ward="Phước Mỹ", street="Hồ Xuân Hương", building_name="Coral Bay Suites", floor_number=11,
        unit_number="1108", view="sea", balcony_direction="southeast", furnishing="full",
        amenities=["pool", "elevator", "security", "ac", "wifi", "balcony", "washing_machine"],
        highlights=["Ban công view biển", "Cách biển 3 phút đi bộ"], pet_policy="small_only",
        deposit_months=1, min_lease_months=6, pay_months=1, electricity_price=3500, water_price=100000, water_unit="per_person",
        management_fee=500000, foreigner_ok="yes", lease_type="long_term",
        description="Căn 2 phòng ngủ ban công nhìn biển chéo, bếp kín, máy giặt riêng. Toà nhà có hồ bơi, "
                    "lễ tân 24/7, gần chợ đêm Sơn Trà.")),
    ("L08", pick(["living-09", "bedroom-11", "kitchen-07", "bath-02"]), "submitted", 15, dict(
        property_type="studio", property_subtype="mini_apt", bedrooms=0, bathrooms=1, area_m2=30, price_vnd=5_500_000,
        district="Thanh Khê", ward="Thạc Gián", street="Hàm Nghi", building_name="Lotus Garden", floor_number=4,
        unit_number="402", view="city", furnishing="full",
        amenities=["elevator", "security", "ac", "wifi", "washing_machine", "kitchen"],
        highlights=["Vị trí trung tâm", "Gần chợ", "Gần sân bay"], pet_policy="not_allowed",
        deposit_months=1, min_lease_months=6, pay_months=1, electricity_price=3800, water_price=80000, water_unit="per_person",
        management_fee=150000, foreigner_ok="no", lease_type="long_term",
        description="Studio mới sơn, có cửa sổ lớn, máy giặt riêng trong phòng. 10 phút tới sân bay, "
                    "gần chợ Hàn và nhiều quán ăn.")),
    ("L09", pick(["pool-02", "living-06", "bedroom-02", "kitchen-10", "bath-05", "area-03"]), "rented", 34, dict(
        property_type="apartment", property_subtype="lux_apt", bedrooms=2, bathrooms=2, area_m2=85, price_vnd=20_000_000,
        district="Sơn Trà", ward="Phước Mỹ", street="Võ Nguyên Giáp", building_name="Mỹ Khê Horizon", floor_number=21,
        unit_number="2106", view="sea", balcony_direction="east", furnishing="full",
        amenities=["pool", "gym", "elevator", "security", "parking", "ac", "wifi", "balcony", "spa_sauna"],
        highlights=["View biển trực diện", "Hồ bơi vô cực", "Phòng gym"], pet_policy="not_allowed",
        deposit_months=2, min_lease_months=12, pay_months=3, electricity_price=3500, water_price=15000,
        management_fee=900000, foreigner_ok="yes", lease_type="long_term",
        description="Căn 2 phòng ngủ tầng 21 view biển trực diện, toà nhà có hồ bơi vô cực và spa.")),
    ("L10", pick(["exterior-03", "living-10", "bedroom-06", "kitchen-11", "bath-01"]), "submitted", 20, dict(
        property_type="house", property_subtype="street_house", bedrooms=2, bathrooms=2, area_m2=90, price_vnd=11_000_000,
        district="Hải Châu", ward="Hòa Cường Bắc", street="Nguyễn Tri Phương", alley_info="Kiệt ô tô 4 m", house_floors=2,
        view="street", furnishing="basic",
        amenities=["parking", "ac", "wifi", "kitchen", "balcony"],
        highlights=["Khu yên tĩnh", "Gần trường học", "Thoáng mát"], pet_policy="allowed",
        deposit_months=1, min_lease_months=12, pay_months=3, electricity_price=3000, water_price=10000,
        foreigner_ok="yes", lease_type="long_term",
        description="Nhà 2 tầng trong kiệt ô tô yên tĩnh, có sân để xe, gần trường tiểu học và công viên 29/3.")),
    ("L11", pick(["living-11", "bedroom-13", "kitchen-06", "bath-03", "area-04"]), "submitted", 4, dict(
        property_type="apartment", bedrooms=1, bathrooms=1, area_m2=48, price_vnd=8_500_000,
        district="Ngũ Hành Sơn", ward="Mỹ An", street="Ngô Thì Sĩ", building_name="Sunrise Nest", floor_number=5,
        unit_number="B502", view="pool", balcony_direction="north", furnishing="full",
        amenities=["pool", "elevator", "security", "ac", "wifi", "washing_machine", "kitchen"],
        highlights=["Gần biển", "Mới renovate"], pet_policy="small_only",
        deposit_months=1, min_lease_months=6, pay_months=1, electricity_price=3800, water_price=100000, water_unit="per_person",
        management_fee=250000, foreigner_ok="yes", lease_type="long_term",
        description="Căn 1 phòng ngủ vừa làm lại, cửa sổ nhìn hồ bơi chung. Cách biển 400 m, khu nhiều quán cà phê.")),
    ("L12", pick(["pool-14", "exterior-05", "living-05", "bedroom-08", "kitchen-02", "bath-04", "pool-08"]), "submitted", 2, dict(
        property_type="villa", bedrooms=5, bathrooms=5, area_m2=400, land_area_m2=400, floor_area_m2=520, price_vnd=75_000_000,
        district="Sơn Trà", ward="Thọ Quang", street="Hoàng Sa", house_floors=3, view="mountain", furnishing="full",
        amenities=["pool", "garden", "parking", "security", "ac", "wifi", "bbq", "bathtub", "gym", "kitchen", "rooftop_terrace"],
        highlights=["Hồ bơi vô cực", "View núi", "Nhiều cây xanh", "Sân thượng"], pet_policy="allowed",
        deposit_months=3, min_lease_months=12, pay_months=6, electricity_price=3500, water_price=15000,
        foreigner_ok="yes", lease_type="long_term", area_landmark="son_tra_peninsula",
        description="Biệt thự 5 phòng ngủ dưới chân bán đảo Sơn Trà, hồ bơi vô cực nhìn núi và biển xa. "
                    "Phòng gym, sân thượng, chỗ đậu 3 ô tô.")),
    ("L13", pick(["living-03", "bedroom-01", "kitchen-03", "bath-02", "exterior-04"]), "submitted", 6, dict(
        property_type="apartment", bedrooms=2, bathrooms=1, area_m2=65, price_vnd=10_500_000,
        district="Thanh Khê", ward="Chính Gián", street="Điện Biên Phủ", building_name="Green Leaf Apartment", floor_number=8,
        unit_number="806", view="city", balcony_direction="south", furnishing="full",
        amenities=["elevator", "security", "ac", "wifi", "parking", "washing_machine", "balcony"],
        highlights=["Vị trí trung tâm", "Nhiều ánh sáng tự nhiên"], pet_policy="not_allowed",
        deposit_months=1, min_lease_months=12, pay_months=1, electricity_price=3500, water_price=90000, water_unit="per_person",
        management_fee=350000, foreigner_ok="yes", lease_type="long_term",
        description="Căn 2 phòng ngủ trên trục Điện Biên Phủ, gần siêu thị và bệnh viện. Ban công hướng Nam mát quanh năm.")),
    ("L14", pick(["pool-01", "living-07", "bedroom-10", "kitchen-05", "bath-05"]), "negotiating", 10, dict(
        property_type="apartment", property_subtype="lux_apt", bedrooms=2, bathrooms=2, area_m2=80, price_vnd=17_000_000,
        district="Hải Châu", ward="Bình Hiên", street="Bạch Đằng", building_name="Riverside Pearl", floor_number=15,
        unit_number="1502", view="river", balcony_direction="east", furnishing="full",
        amenities=["pool", "gym", "elevator", "security", "parking", "ac", "wifi", "balcony"],
        highlights=["View sông", "Gần cầu Rồng", "Hồ bơi"], pet_policy="ask",
        deposit_months=2, min_lease_months=12, pay_months=3, electricity_price=3500, water_price=15000,
        management_fee=800000, foreigner_ok="yes", lease_type="long_term",
        description="Căn 2 phòng ngủ tầng 15 nhìn sông Hàn, đang có khách đặt lịch xem lần hai.")),
    ("L15", pick(["living-08", "bedroom-07", "kitchen-01", "bath-01", "pool-06"]), "submitted", 25, dict(
        property_type="apartment", property_subtype="duplex", bedrooms=3, bathrooms=3, area_m2=135, price_vnd=32_000_000,
        district="Sơn Trà", ward="An Hải Tây", street="Phạm Văn Đồng", building_name="Sea Breeze Tower", floor_number=27,
        unit_number="PH2701", view="panorama", balcony_direction="southeast", furnishing="full",
        amenities=["pool", "gym", "elevator", "security", "parking", "ac", "wifi", "balcony", "rooftop_terrace", "bathtub"],
        highlights=["View biển", "View thành phố", "Ban công rộng"], pet_policy="small_only",
        deposit_months=2, min_lease_months=12, pay_months=3, electricity_price=3500, water_price=15000,
        management_fee=1_500_000, foreigner_ok="yes", lease_type="long_term",
        description="Căn duplex tầng 27, phòng khách trần cao hai tầng, ban công dài nhìn cả biển lẫn thành phố.")),
    ("L16", pick(["living-04", "bedroom-05", "kitchen-08", "bath-03"]), "submitted", 8, dict(
        property_type="studio", bedrooms=0, bathrooms=1, area_m2=38, price_vnd=7_200_000,
        district="Ngũ Hành Sơn", ward="Mỹ An", street="An Thượng 26", building_name="An Thượng Loft", floor_number=3,
        unit_number="A305", view="street", furnishing="full",
        amenities=["elevator", "ac", "wifi", "washing_machine", "kitchen", "cleaning"],
        highlights=["Gần biển", "Mới 100%"], pet_policy="allowed",
        deposit_months=1, min_lease_months=3, pay_months=1, electricity_price=3800, water_price=100000, water_unit="per_person",
        management_fee=200000, foreigner_ok="yes", lease_type="flexible",
        description="Studio mới hoàn thiện, bếp nhỏ đủ dùng, cách biển 4 phút đi bộ, nhận thú cưng.")),
    ("L17", pick(["exterior-06", "living-02", "bedroom-06", "kitchen-12", "bath-02"]), "deposited", 28, dict(
        property_type="house", bedrooms=4, bathrooms=3, area_m2=180, price_vnd=22_000_000,
        district="Sơn Trà", ward="An Hải Bắc", street="Lê Văn Hiến", alley_info="Mặt tiền đường 10,5 m", house_floors=3,
        view="street", furnishing="full",
        amenities=["parking", "ac", "wifi", "kitchen", "balcony", "garden", "washing_machine"],
        highlights=["Chỗ đậu ô tô", "Thoáng đãng"], pet_policy="allowed",
        deposit_months=2, min_lease_months=12, pay_months=3, electricity_price=3000, water_price=12000,
        foreigner_ok="yes", lease_type="long_term",
        description="Nhà 3 tầng 4 phòng ngủ, sân vườn trước nhà, khách vừa đặt cọc.")),
    ("L18", pick(["living-06", "bedroom-09", "kitchen-09", "bath-04", "area-06"]), "submitted", 18, dict(
        property_type="apartment", bedrooms=2, bathrooms=2, area_m2=72, price_vnd=13_500_000,
        district="Hải Châu", ward="Phước Ninh", street="Trần Phú", building_name="Sông Hàn Residence", floor_number=12,
        unit_number="A1206", view="city", balcony_direction="west", furnishing="full",
        amenities=["pool", "elevator", "security", "parking", "ac", "wifi", "balcony"],
        highlights=["Vị trí trung tâm", "View thành phố"], pet_policy="not_allowed",
        deposit_months=1, min_lease_months=6, pay_months=1, electricity_price=3500, water_price=15000,
        management_fee=600000, foreigner_ok="yes", lease_type="long_term",
        description="Căn 2 phòng ngủ giữa trung tâm, đi bộ tới chợ Hàn, nhà thờ Con Gà và phố đi bộ.")),
    ("L19", pick(["pool-13", "living-09", "bedroom-04", "kitchen-07", "bath-05", "pool-04"]), "submitted", 11, dict(
        property_type="villa", bedrooms=3, bathrooms=4, area_m2=250, land_area_m2=250, floor_area_m2=300, price_vnd=42_000_000,
        district="Ngũ Hành Sơn", ward="Khuê Mỹ", street="Hà Bổng", house_floors=2, view="pool", furnishing="full",
        amenities=["pool", "garden", "parking", "ac", "wifi", "bbq", "kitchen", "washing_machine"],
        highlights=["Hồ bơi", "Khu BBQ", "Khu yên tĩnh"], pet_policy="allowed",
        deposit_months=2, min_lease_months=6, pay_months=3, electricity_price=3500, water_price=15000,
        foreigner_ok="yes", lease_type="long_term",
        description="Biệt thự 3 phòng ngủ có hồ bơi riêng, vườn cỏ và mái che BBQ, cách biển 5 phút.")),
    ("L20", pick(["living-10", "bedroom-11", "kitchen-04", "bath-01"]), "submitted", 40, dict(
        property_type="apartment", bedrooms=1, bathrooms=1, area_m2=45, price_vnd=7_800_000,
        district="Thanh Khê", ward="Xuân Hà", street="Nguyễn Văn Linh", building_name="Lotus Garden", floor_number=7,
        unit_number="705", view="city", balcony_direction="north", furnishing="basic",
        amenities=["elevator", "security", "ac", "wifi", "parking"],
        highlights=["Gần sân bay", "Gần chợ"], pet_policy="not_allowed",
        deposit_months=1, min_lease_months=12, pay_months=1, electricity_price=3500, water_price=80000, water_unit="per_person",
        management_fee=200000, foreigner_ok="no", lease_type="long_term",
        description="Căn 1 phòng ngủ nội thất cơ bản, giá mềm, gần sân bay và đường Nguyễn Văn Linh.")),
    ("L21", pick(["pool-03", "living-11", "bedroom-12", "kitchen-10", "bath-02", "area-02"]), "submitted", 1, dict(
        property_type="apartment", property_subtype="penthouse", bedrooms=3, bathrooms=3, area_m2=160, price_vnd=45_000_000,
        district="Sơn Trà", ward="Phước Mỹ", street="Võ Nguyên Giáp", building_name="Mỹ Khê Horizon", floor_number=30,
        unit_number="PH3001", view="sea", balcony_direction="east", furnishing="full",
        amenities=["pool", "gym", "elevator", "security", "parking", "ac", "wifi", "balcony", "rooftop_terrace", "bathtub", "spa_sauna"],
        highlights=["View biển trực diện", "Sân thượng", "Ban công rộng"], pet_policy="ask",
        deposit_months=3, min_lease_months=12, pay_months=3, electricity_price=3500, water_price=15000,
        management_fee=2_000_000, foreigner_ok="yes", lease_type="long_term",
        description="Penthouse tầng 30, sân thượng riêng 40 m² nhìn trọn biển Mỹ Khê, bồn tắm nhìn ra biển.")),
    ("L22", pick(["exterior-08", "living-01", "bedroom-13", "kitchen-11", "bath-03"]), "rented", 45, dict(
        property_type="house", property_subtype="street_house", bedrooms=3, bathrooms=2, area_m2=120, price_vnd=14_000_000,
        district="Thanh Khê", ward="Thạc Gián", street="Hoàng Kế Viêm", alley_info="Kiệt 3 m", house_floors=2,
        view="street", furnishing="basic",
        amenities=["ac", "wifi", "kitchen", "parking"],
        highlights=["Khu yên tĩnh"], pet_policy="allowed",
        deposit_months=1, min_lease_months=12, pay_months=3, electricity_price=3000, water_price=10000,
        foreigner_ok="yes", lease_type="long_term",
        description="Nhà 2 tầng trong kiệt yên tĩnh, đã cho thuê.")),
    ("L23", pick(["living-05", "bedroom-02", "kitchen-06", "bath-05", "pool-09"]), "submitted", 3, dict(
        property_type="apartment", bedrooms=2, bathrooms=2, area_m2=75, price_vnd=15_000_000,
        district="Ngũ Hành Sơn", ward="Mỹ An", street="Lê Quang Đạo", building_name="Sunrise Nest", floor_number=14,
        unit_number="C1403", view="sea", balcony_direction="east", furnishing="full",
        amenities=["pool", "gym", "elevator", "security", "ac", "wifi", "balcony", "washing_machine"],
        highlights=["View biển", "Cách biển 3 phút đi bộ", "Phòng gym"], pet_policy="small_only",
        deposit_months=1, min_lease_months=6, pay_months=1, electricity_price=3500, water_price=100000, water_unit="per_person",
        management_fee=450000, foreigner_ok="yes", lease_type="long_term",
        description="Căn 2 phòng ngủ tầng 14 nhìn biển, hồ bơi và gym miễn phí cho cư dân.")),
    ("L24", pick(["living-08", "bedroom-03", "kitchen-01", "bath-04", "area-01"]), "submitted", 6, dict(
        property_type="apartment", bedrooms=2, bathrooms=2, area_m2=68, price_vnd=11_500_000,
        district="Sơn Trà", ward="Mân Thái", street="Hoàng Sa", building_name="Coral Bay Suites", floor_number=9,
        unit_number="905", view="sea", balcony_direction="northeast", furnishing="full",
        amenities=["pool", "elevator", "security", "ac", "wifi", "balcony"],
        highlights=["View biển", "Gần biển"], pet_policy="allowed",
        deposit_months=1, min_lease_months=6, pay_months=1, electricity_price=3500, water_price=100000, water_unit="per_person",
        management_fee=400000, foreigner_ok="yes", lease_type="long_term",
        description="Căn 2 phòng ngủ gần biển Mân Thái, sáng ra ngắm thuyền thúng, chiều đi bộ ra cảng cá.")),
    ("L25", pick(["exterior-01", "living-06", "bedroom-05", "kitchen-03", "bath-01", "pool-07"]), "submitted", 14, dict(
        property_type="apartment", property_subtype="serviced", bedrooms=1, bathrooms=1, area_m2=55, price_vnd=10_000_000,
        district="Sơn Trà", ward="Phước Mỹ", street="Ngô Thì Sĩ", building_name="Ocean Pearl Suites", floor_number=8,
        unit_number="808", view="pool", balcony_direction="south", furnishing="full",
        amenities=["pool", "elevator", "security", "ac", "wifi", "cleaning", "laundry_service", "gym"],
        highlights=["Hồ bơi", "Gần biển", "An ninh 24/7"], pet_policy="not_allowed",
        deposit_months=1, min_lease_months=1, pay_months=1, electricity_price=4000, water_price=100000, water_unit="flat_month",
        management_fee=0, foreigner_ok="yes", lease_type="short_term",
        description="Căn hộ dịch vụ 1 phòng ngủ, giá đã gồm dọn phòng 3 lần/tuần, hồ bơi và gym.")),
]
# Căn sắp trống: available_from trong tương lai (ngày tính lúc gieo). Còn lại trống ngay.
SOON = {"L07": 9, "L13": 16, "L15": 21, "L20": 5}
LANDMARKS = {"L01": "my_khe", "L03": "bach_dang", "L04": "dragon_bridge", "L09": "my_khe", "L14": "han_river",
             "L16": "an_thuong", "L18": "han_river", "L21": "my_khe", "L23": "my_khe", "L25": "my_khe"}

# Môi giới khác (màn liên môi giới): mỗi người 2 căn.
OTHER_LISTINGS = [
    (900000102, "O01", pick(["pool-06", "living-02", "bedroom-09", "kitchen-05", "bath-02"]), dict(
        property_type="apartment", bedrooms=2, bathrooms=2, area_m2=74, price_vnd=14_000_000, district="Sơn Trà", ward="Phước Mỹ",
        street="Hồ Xuân Hương", building_name="Coral Bay Suites", floor_number=16, view="sea", furnishing="full",
        amenities=["pool", "elevator", "security", "ac", "wifi", "balcony"], highlights=["View biển"], pet_policy="small_only",
        deposit_months=1, min_lease_months=6, description="Căn 2 phòng ngủ tầng 16 nhìn biển.")),
    (900000102, "O02", pick(["living-04", "bedroom-06", "kitchen-08", "bath-03"]), dict(
        property_type="studio", bedrooms=0, bathrooms=1, area_m2=33, price_vnd=6_000_000, district="Hải Châu", ward="Thạch Thang",
        street="Bạch Đằng", building_name="Riverside Pearl", floor_number=6, view="river", furnishing="full",
        amenities=["elevator", "ac", "wifi", "cleaning"], highlights=["View sông"], pet_policy="not_allowed",
        deposit_months=1, min_lease_months=3, description="Studio nhìn sông Hàn.")),
    (900000103, "O03", pick(["pool-12", "exterior-02", "living-10", "bedroom-07", "kitchen-12", "bath-05"]), dict(
        property_type="villa", bedrooms=4, bathrooms=4, area_m2=300, price_vnd=50_000_000, district="Ngũ Hành Sơn", ward="Hòa Hải",
        street="Trường Sa", house_floors=2, view="sea", furnishing="full",
        amenities=["pool", "garden", "parking", "ac", "wifi", "bbq"], highlights=["Hồ bơi", "Gần biển"], pet_policy="allowed",
        deposit_months=2, min_lease_months=6, description="Biệt thự hồ bơi gần biển.")),
    (900000103, "O04", pick(["living-07", "bedroom-01", "kitchen-02", "bath-04"]), dict(
        property_type="apartment", bedrooms=1, bathrooms=1, area_m2=50, price_vnd=9_000_000, district="Ngũ Hành Sơn", ward="Mỹ An",
        street="An Thượng 2", building_name="An Thượng Loft", floor_number=4, view="city", furnishing="full",
        amenities=["elevator", "ac", "wifi", "washing_machine"], highlights=["Gần biển"], pet_policy="allowed",
        deposit_months=1, min_lease_months=3, description="Căn 1 phòng ngủ phố Tây An Thượng.")),
    (900000104, "O05", pick(["exterior-07", "living-03", "bedroom-12", "kitchen-09", "bath-01"]), dict(
        property_type="house", bedrooms=3, bathrooms=3, area_m2=140, price_vnd=17_000_000, district="Sơn Trà", ward="An Hải Tây",
        street="Trần Hưng Đạo", house_floors=3, view="river", furnishing="basic",
        amenities=["parking", "ac", "wifi", "kitchen"], highlights=["View sông"], pet_policy="allowed",
        deposit_months=2, min_lease_months=12, description="Nhà 3 tầng ven sông.")),
    (900000104, "O06", pick(["living-11", "bedroom-04", "kitchen-06", "bath-02"]), dict(
        property_type="apartment", bedrooms=2, bathrooms=2, area_m2=69, price_vnd=12_000_000, district="Thanh Khê", ward="Chính Gián",
        street="Điện Biên Phủ", building_name="Green Leaf Apartment", floor_number=10, view="city", furnishing="full",
        amenities=["elevator", "security", "ac", "wifi"], highlights=["Vị trí trung tâm"], pet_policy="not_allowed",
        deposit_months=1, min_lease_months=12, description="Căn 2 phòng ngủ trung tâm.")),
]

BROKERS = [
    (MAIN_BROKER, "demo_mg_yen", "Nguyễn Hải Yến", "0900000101", "chị"),
    (900000102, "demo_mg_bao", "Lê Quốc Bảo", "0900000102", "anh"),
    (900000103, "demo_mg_ha", "Phạm Thu Hà", "0900000103", "chị"),
    (900000104, "demo_mg_long", "Võ Đức Long", "0900000104", "anh"),
]

CLIENTS = [
    # (mã, tên, sđt, ngôn ngữ, giới, gấp, trạng thái, tạo cách đây (ngày), yêu cầu, ghi chú)
    ("K01", "Emma Wilson", "0900000201", "en", "female", "urgent", "sent", 1,
     dict(min_price=12_000_000, max_price=18_000_000, bedrooms=2, district="Sơn Trà", property_type="apartment",
          move_in_date=None, lease_months=12, want_views=["sea"], want_amenities=["pool", "gym"], needs_foreigner_ok=True),
     "Remote worker from Melbourne, wants a sea view and a desk by the window. Moving in early December."),
    ("K02", "Trần Minh Khoa", "0900000202", "vi", "male", "normal", "scheduled", 4,
     dict(min_price=8_000_000, max_price=12_000_000, bedrooms=2, district="Hải Châu", property_type="apartment",
          lease_months=12), "Vợ chồng trẻ, cần chỗ để 2 xe máy, gần chỗ làm ở Bạch Đằng."),
    ("K03", "Kim Ji-woo", "0900000203", "ko", "female", "normal", "new", 0,
     dict(max_price=10_000_000, bedrooms=1, district="Ngũ Hành Sơn", property_type="apartment", lease_months=6,
          needs_foreigner_ok=True), "Korean teacher, prefers An Thượng, walking distance to the beach."),
    ("K04", "Lukas Schneider", "0900000204", "en", "male", "normal", "viewed", 9,
     dict(min_price=35_000_000, max_price=60_000_000, bedrooms=4, district="Ngũ Hành Sơn", property_type="villa",
          lease_months=12, want_amenities=["pool", "garden"], needs_foreigner_ok=True),
     "Family of 5 with a dog, needs a private pool and garden. Kids start at the international school in January."),
    ("K05", "Lê Thị Thu Trang", "0900000205", "vi", "female", "urgent", "new", 0,
     dict(max_price=7_500_000, bedrooms=0, district="Hải Châu", property_type="studio", lease_months=6),
     "Nhân viên văn phòng, cần ở ngay trong tuần này, ưu tiên có dọn phòng."),
    ("K06", "Nguyễn Văn Phúc", "0900000206", "vi", "male", "normal", "negotiating", 12,
     dict(min_price=15_000_000, max_price=20_000_000, bedrooms=2, district="Hải Châu", property_type="apartment",
          lease_months=12, want_views=["river"]), "Đang thương lượng căn Riverside Pearl 1502, muốn giảm 1 triệu nếu ký 12 tháng."),
    ("K07", "Sophie Martin", "0900000207", "en", "female", "low", "sent", 6,
     dict(max_price=9_000_000, bedrooms=1, district="Ngũ Hành Sơn", lease_months=3, needs_foreigner_ok=True),
     "French digital nomad, 3 months first, may extend. Has a small cat."),
    ("K08", "Đặng Quốc Huy", "0900000208", "vi", "male", "normal", "new", 2,
     dict(min_price=15_000_000, max_price=22_000_000, bedrooms=3, district="Ngũ Hành Sơn", property_type="house",
          lease_months=12), "Gia đình 4 người, cần nhà có chỗ đậu ô tô, gần trường tiểu học."),
    ("K09", "Ivan Petrov", "0900000209", "ru", "male", "normal", "sent", 3,
     dict(min_price=25_000_000, max_price=48_000_000, bedrooms=3, district="Sơn Trà", property_type="apartment",
          lease_months=12, want_views=["sea"], needs_foreigner_ok=True),
     "Wants a high floor with a sea view, bathtub preferred."),
    ("K10", "Phạm Ngọc Ánh", "0900000210", "vi", "female", "normal", "rented", 30,
     dict(min_price=18_000_000, max_price=22_000_000, bedrooms=2, district="Sơn Trà", property_type="apartment",
          lease_months=12), "Đã thuê Mỹ Khê Horizon 2106, hợp đồng 12 tháng."),
    ("K11", "Liu Wei", "0900000211", "zh", "male", "urgent", "pending_viewing", 1,
     dict(min_price=10_000_000, max_price=14_000_000, bedrooms=2, district="Sơn Trà", property_type="apartment",
          lease_months=6, needs_foreigner_ok=True), "Engineer on a 6-month project, wants a gym nearby."),
    ("K12", "Hoàng Gia Bảo", "0900000212", "vi", "male", "low", "new", 5,
     dict(max_price=6_500_000, bedrooms=0, district="Thanh Khê", property_type="studio", lease_months=12),
     "Sinh viên năm cuối, cần studio gần trường, ở lâu dài."),
]


def vn_ts(days=0, hour=10, minute=0):
    """Mốc thời gian (epoch) giờ Việt Nam: hôm nay + days, lúc hour:minute."""
    today = dt.datetime.now(VN).date() + dt.timedelta(days=days)
    return int(dt.datetime(today.year, today.month, today.day, hour, minute, tzinfo=VN).timestamp())


# ------------------------------------------------------------------ ảnh
def install_photos(photo_dir, names):
    """Chép ảnh demo vào thư mục ảnh của máy chủ, tên băm cố định; trả {tên: '/media/<hash>.jpg'}."""
    os.makedirs(photo_dir, exist_ok=True)
    out = {}
    for name in names:
        src = IMG_DIR / name
        thumb = IMG_DIR / name.replace(".jpg", ".400.jpg")
        if not src.is_file() or not thumb.is_file():
            raise SystemExit("thiếu ảnh demo: %s" % src)
        h = hashlib.md5(("truenest-demo/" + name).encode()).hexdigest() + ".jpg"
        shutil.copyfile(src, os.path.join(photo_dir, h))
        shutil.copyfile(thumb, os.path.join(photo_dir, h + ".thumb.jpg"))
        out[name] = "/media/" + h
    return out


# ------------------------------------------------------------------ gieo
def seed(db_path, photo_dir=None, cc0_only=False, quiet=False):
    """Gieo DB demo tại db_path. Trả dict số đếm + id."""
    reason = refuse_reason(db_path)
    if reason:
        raise SystemExit("TỪ CHỐI %s: %s" % (db_path, reason))
    db_path = str(Path(db_path).resolve())
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    for suffix in ("", "-wal", "-shm"):
        if os.path.exists(db_path + suffix):
            os.remove(db_path + suffix)
    os.environ["BOT_DB_PATH"] = db_path
    photo_dir = photo_dir or os.path.join(os.path.dirname(db_path), "photos")
    os.environ["PHOTO_DIR"] = os.path.abspath(photo_dir)
    sys.path.insert(0, str(ROOT))
    from core import config
    config.DB_PATH = db_path
    import db
    from db import migrate
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        migrate.main(db_path)
    conn = sqlite3.connect(db_path)
    conn.execute("CREATE TABLE IF NOT EXISTS %s (seeded_at INTEGER, note TEXT)" % MARKER_TABLE)
    conn.execute("INSERT INTO %s VALUES (strftime('%%s','now'), 'TrueNest demo data, khong co du lieu that')" % MARKER_TABLE)
    conn.commit()
    conn.close()

    lic = credits()
    allowed = {n for n, l in lic.items() if (not cc0_only or l in CC0_LICENSES)}
    names = sorted({p for row in LISTINGS for p in row[1]} | {p for row in OTHER_LISTINGS for p in row[2]})
    if cc0_only:
        pool = sorted(allowed)
        names = pool
    media = install_photos(photo_dir, names)

    def photos_for(seq, key):
        if cc0_only:   # chỉ ảnh không cần ghi công: chia vòng theo mã căn
            start = int(hashlib.md5(key.encode()).hexdigest(), 16) % len(names)
            seq = [names[(start + i * 7) % len(names)] for i in range(len(seq))]
        return [{"id": "demo_%s_%d" % (key, i), "telegram_file_id": None, "web_url": media[n]}
                for i, n in enumerate(seq)]

    far = vn_ts(days=3650)
    for uid, username, name, phone, pron in BROKERS:
        db.get_or_create_broker(uid, username, name)
        db.update_broker(uid, name=name, display_name=name, phone=phone, zalo=phone, pronoun=pron, status="active",
                         tier="premium", tier_expires_at=far)

    ids = {}
    now = vn_ts(0, 0, 0)
    sql = sqlite3.connect(db_path, isolation_level=None)  # tự commit: không giữ khoá ghi giữa các lần gọi db.*

    def backdate(table, row_id, days, col="created_at", hour=10):
        ts = vn_ts(-days, hour, 15)
        sql.execute("UPDATE %s SET %s = ? WHERE id = ?" % (table, col), (ts, row_id))

    for key, seq, status, age, parsed in LISTINGS:
        p = dict(parsed, primary_phone="0900000101", landlord_phone="0900000%03d" % (300 + int(key[1:])))
        if p["property_type"] == "villa":
            p.setdefault("alley_info", "Mặt tiền đường 10,5 m")
            p.setdefault("management_fee", 1_500_000)   # vệ sinh hồ bơi + làm vườn
        if p["property_type"] == "house":
            p.setdefault("management_fee", 0)
        p.setdefault("electricity_unit", "per_kwh")
        p.setdefault("water_unit", "per_m3")
        if key in LANDMARKS:
            p.setdefault("area_landmark", LANDMARKS[key])
        p.setdefault("available_from", (dt.datetime.now(VN).date() + dt.timedelta(days=SOON.get(key, -age))).isoformat())
        raw = "%s %s, %s. Giá %s. LH 0900000101" % (key, p.get("building_name") or p.get("street"), p["district"],
                                                   "{:,}".format(p["price_vnd"]).replace(",", "."))
        lid = db.create_listing(MAIN_BROKER, raw_text=raw, photos=photos_for(seq, key), parsed=p,
                                status=status if status in ("submitted", "rented", "negotiating", "deposited") else "submitted")
        ids[key] = lid
        sql.commit()
        for col in ("created_at", "updated_at", "confirmed_at"):
            backdate("tg_listings", lid, min(age, 6) if col == "confirmed_at" else age, col)
    for uid, key, seq, parsed in OTHER_LISTINGS:
        p = dict(parsed, primary_phone="09000001%02d" % (uid % 100))
        p.setdefault("available_from", dt.datetime.now(VN).date().isoformat())
        lid = db.create_listing(uid, raw_text="%s %s" % (key, p["district"]), photos=photos_for(seq, key), parsed=p,
                                status="submitted")
        ids[key] = lid
    # Mô tả căn đã được môi giới xác nhận (db/descsrc.is_confirmed) để màn chi tiết không hiện nhắc "Khách chưa thấy".
    sql.execute("UPDATE tg_listings SET description_source='broker' WHERE broker_id IN (%s)"
                % ",".join(str(b) for b in [MAIN_BROKER] + list(OTHER_BROKERS)))
    sql.commit()

    for key, name, phone, lang, gender, urg, status, age, req, notes in CLIENTS:
        req = dict(req)
        wants = {k: req.pop(k) for k in ("want_views", "want_amenities", "needs_foreigner_ok") if k in req}
        lease = req.pop("lease_months", None)
        req.setdefault("move_in_date", (dt.datetime.now(VN).date() + dt.timedelta(days=7 + age)).isoformat())
        raw = "%s, %s PN, %s, tối đa %s" % (req.get("district"), req.get("bedrooms"), req.get("property_type") or "",
                                           "{:,}".format(req.get("max_price") or 0).replace(",", "."))
        cid = db.create_client(MAIN_BROKER, name=name, phone=phone, requirements=req, requirements_raw=raw,
                               urgency=urg, status=status, gender=gender, language=lang)
        db.update_client(cid, notes=notes, lease_months=lease, **wants)
        ids[key] = cid
        sql.commit()
        backdate("clients", cid, age)
        sql.execute("UPDATE clients SET last_contact_at = ? WHERE id = ?", (vn_ts(-min(age, 2), 9), cid))
    sql.commit()

    # Đề xuất đã gửi (khách ↔ căn) + trang chia sẻ /s/ cho vài khách.
    sends = {"K01": ["L01", "L07", "L23", "L24"], "K06": ["L14", "L18"], "K07": ["L02", "L16", "L11"],
             "K09": ["L04", "L15", "L21"], "K11": ["L07", "L24", "L13"], "K02": ["L13", "L18"], "K04": ["L06", "L19", "L12"]}
    shares = {}
    for ck, lks in sends.items():
        db.record_sent_listings(ids[ck], [ids[k] for k in lks])
        lang = next(c[3] for c in CLIENTS if c[0] == ck)
        tok = db.create_share_page(MAIN_BROKER, [ids[k] for k in lks], title="Căn gợi ý cho " + next(c[1] for c in CLIENTS if c[0] == ck),
                                   client_id=ids[ck], lang=lang if lang in ("vi", "en", "ko", "zh", "ru") else "en")
        shares[ck] = tok
    for ck, lk in (("K06", "L14"), ("K04", "L06")):
        db.record_client_choice(ids[ck], ids[lk])

    # Lịch xem: hôm nay 3 buổi, 7 ngày tới 6 buổi, 30 ngày qua ~16 buổi đã xem.
    V = db.viewings
    plan = [  # (khách, căn, ngày, giờ, phút, trạng thái)
        ("K02", ["L13", "L18"], 0, 9, 30, "scheduled"), ("K11", ["L07"], 0, 14, 0, "scheduled"),
        ("K01", ["L01", "L23"], 0, 16, 30, "pending"), ("K09", ["L21"], 1, 10, 0, "scheduled"),
        ("K07", ["L02", "L16"], 1, 15, 30, "scheduled"), ("K04", ["L19"], 2, 9, 0, "scheduled"),
        ("K06", ["L14"], 3, 17, 0, "scheduled"), ("K08", ["L05"], 4, 10, 30, "pending"),
        ("K03", ["L11"], 6, 11, 0, "scheduled"),
    ]
    past_pairs = [("K10", "L09"), ("K04", "L06"), ("K06", "L14"), ("K09", "L04"), ("K02", "L18"), ("K01", "L07"),
                  ("K08", "L10"), ("K07", "L02"), ("K11", "L24"), ("K04", "L12"), ("K10", "L04"), ("K06", "L18"),
                  ("K09", "L15"), ("K02", "L13"), ("K12", "L08"), ("K05", "L03")]
    for i, (ck, lk) in enumerate(past_pairs):
        plan.append((ck, [lk], -(1 + (i * 29) // len(past_pairs)), 9 + (i % 4) * 2, 0 if i % 2 else 30, "done"))
    for ck, lks, day, h, m, st in plan:
        cname = next(c[1] for c in CLIENTS if c[0] == ck)
        vid = V.create_viewing(MAIN_BROKER, client_id=ids[ck], client_name=cname, listing_ids=[ids[k] for k in lks],
                               scheduled_at=vn_ts(day, h, m), status="pending" if st == "pending" else "scheduled",
                               notes="Hẹn gặp ở sảnh toà nhà" if day >= 0 else "")
        if st == "done":
            V.update_viewing(vid, status="done", feedback="Khách thích ban công, hỏi thêm về phí quản lý.")

    # Deal + hoa hồng: 3 deal trong tháng hiện tại (giờ VN, luôn trước "bây giờ") + 6 deal trong 60 ngày qua.
    now_ts = int(dt.datetime.now(VN).timestamp())
    today_vn = dt.datetime.now(VN).date()
    month_start = int(dt.datetime(today_vn.year, today_vn.month, 1, tzinfo=VN).timestamp())
    # Mọi deal gắn khách + căn thật để dòng Hoa hồng không rơi vào chữ dự phòng. create_deal đổi căn sang "rented":
    # deal tháng này chỉ trên căn thật sự đã thuê/đã cọc; deal cũ là hợp đồng ngắn 1 tháng đã hết, căn đăng lại.
    deals = [("K06", "L17", 22_000_000, 0.85, 12), ("K10", "L09", 20_000_000, 0.55, 12), ("K05", "L22", 14_000_000, 0.25, 12),
             ("K03", "L11", 16_000_000, 34, 1), ("K07", "L08", 8_500_000, 38, 1), ("K02", "L04", 9_000_000, 41, 1),
             ("K09", "L06", 30_000_000, 46, 1), ("K12", "L03", 5_500_000, 50, 1), ("K04", "L12", 45_000_000, 58, 1)]
    for ck, lk, rent, when, months in deals:
        closed = (month_start + int((now_ts - month_start) * when)) if isinstance(when, float) else vn_ts(-when, 15)
        db.deals.create_deal(MAIN_BROKER, client_id=ids[ck], client_name=next(c[1] for c in CLIENTS if c[0] == ck),
                             listing_id=ids[lk], commission_vnd=rent // 2, closed_at=closed,
                             rent_price_vnd=rent, lease_months=months,
                             notes="Hoa hồng nửa tháng tiền nhà" if months > 1 else "Thuê ngắn 1 tháng, hoa hồng 50%")
    for key, _photos, status, _age, _p in LISTINGS:   # trả căn về đúng trạng thái đã định (trống/đang chốt/đã cọc/đã thuê)
        sql.execute("UPDATE tg_listings SET status=? WHERE id=?", (status, ids[key]))
    sql.commit()
    sql.close()

    counts = {}
    c = sqlite3.connect(db_path)
    for table, where in (("tg_listings", "broker_id=%d" % MAIN_BROKER), ("tg_listings", "1"), ("clients", "1"),
                         ("viewings", "1"), ("deals", "1"), ("share_pages", "1"), ("brokers", "1")):
        counts["%s[%s]" % (table, where)] = c.execute("SELECT COUNT(*) FROM %s WHERE %s" % (table, where)).fetchone()[0]
    c.close()
    result = {"db": db_path, "photo_dir": os.path.abspath(photo_dir), "counts": counts, "ids": ids, "shares": shares,
              "photos": len(media)}
    if not quiet:
        print(json.dumps({k: v for k, v in result.items() if k != "ids"}, ensure_ascii=False, indent=1))
    return result


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--db", required=True, help="đường dẫn DB demo (sẽ bị ghi đè nếu là DB demo cũ)")
    ap.add_argument("--photo-dir", help="thư mục ảnh máy chủ (mặc định <thư mục DB>/photos)")
    ap.add_argument("--cc0-only", action="store_true", help="chỉ dùng ảnh CC0/Public domain (không cần ghi công)")
    a = ap.parse_args(argv)
    seed(a.db, a.photo_dir, a.cc0_only)


if __name__ == "__main__":
    main()
