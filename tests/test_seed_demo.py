"""Bộ dữ liệu demo (scripts/dev/seed_demo.py): gieo vào DB tạm, đếm, và mọi trường màn v3 dùng đều có giá trị.

Gieo trong tiến trình con để biến toàn cục BOT_DB_PATH / config.DB_PATH của script không lọt sang test khác.
"""
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAIN = 900000101

# Trường mọi căn của môi giới chính phải có (thẻ danh sách, chi tiết, lưới thông số, thẻ chủ nhà, /s/).
ALL_FIELDS = ("price_vnd", "area_m2", "bedrooms", "bathrooms", "district", "ward", "street", "furnishing",
              "pet_policy", "deposit_months", "min_lease_months", "available_from", "amenities", "view",
              "description", "highlights", "landlord_phone", "primary_phone", "electricity_unit", "water_unit")
APT_FIELDS = ("building_name", "floor_number")
HOUSE_FIELDS = ("alley_info", "house_floors")


def _seed(tmp_path):
    db_path = tmp_path / "demo.db"
    proc = subprocess.run([sys.executable, str(ROOT / "scripts" / "dev" / "seed_demo.py"), "--db", str(db_path)],
                          cwd=str(ROOT), capture_output=True, timeout=110,
                          env=dict(os.environ, PYTHONIOENCODING="utf-8"))
    assert proc.returncode == 0, proc.stderr.decode("utf-8", "replace")[-2000:]
    return db_path


def test_seed_demo_counts_and_fields(tmp_path):
    db_path = _seed(tmp_path)
    c = sqlite3.connect(str(db_path))
    one = lambda q: c.execute(q).fetchone()[0]
    assert one("SELECT COUNT(*) FROM tg_listings WHERE broker_id=%d" % MAIN) == 25
    assert one("SELECT COUNT(*) FROM tg_listings") == 31
    assert one("SELECT COUNT(*) FROM brokers") == 4
    assert one("SELECT COUNT(*) FROM clients WHERE broker_id=%d" % MAIN) == 12
    assert one("SELECT COUNT(*) FROM viewings") >= 20
    assert one("SELECT COUNT(*) FROM viewings WHERE status='done'") >= 10
    assert one("SELECT COUNT(*) FROM deals") == 9
    assert one("SELECT COUNT(*) FROM deals WHERE client_id IS NULL OR listing_id IS NULL") == 0
    assert one("SELECT COUNT(*) FROM share_pages") == 7
    assert one("SELECT COUNT(*) FROM demo_seed_marker") == 1
    statuses = {r[0] for r in c.execute("SELECT status FROM tg_listings WHERE broker_id=%d" % MAIN)}
    assert {"submitted", "rented", "negotiating", "deposited"} <= statuses

    photo_dir = tmp_path / "photos"
    types = set()
    for lid, parsed, photos, desc_src in c.execute(
            "SELECT id, parsed, photos, description_source FROM tg_listings WHERE broker_id=%d" % MAIN):
        p = json.loads(parsed)
        types.add(p["property_type"])
        need = ALL_FIELDS + (APT_FIELDS if p["property_type"] == "apartment" else ())
        need += HOUSE_FIELDS if p["property_type"] in ("house", "villa") else ()
        empty = [k for k in need if p.get(k) in (None, "", [])]
        assert not empty, (lid, empty)
        assert p.get("management_fee") is not None, lid
        assert p["primary_phone"].startswith("0900000") and p["landlord_phone"].startswith("0900000")
        assert desc_src == "broker", lid
        ph = json.loads(photos)
        assert 4 <= len(ph) <= 8, (lid, len(ph))
        for item in ph:
            name = item["web_url"].rsplit("/", 1)[1]
            assert item["web_url"].startswith("/media/")
            assert (photo_dir / name).is_file() and (photo_dir / (name + ".thumb.jpg")).is_file()
    assert {"apartment", "house", "villa"} <= types

    for name, phone, language, reqs in c.execute(
            "SELECT name, phone, language, requirements_raw FROM clients WHERE broker_id=%d" % MAIN):
        assert name and reqs and language, name
        assert phone.startswith("0900000"), name
    langs = {r[0] for r in c.execute("SELECT language FROM clients")}
    assert {"vi", "en"} <= langs and len(langs) >= 4
    c.close()


def test_demo_images_need_no_attribution():
    """Chủ dự án quyết 30/11: ảnh demo chỉ CC0 / Public domain; mỗi ảnh có tệp, nguồn và cách đã kiểm."""
    img = ROOT / "data" / "demo" / "img"
    rows = [[c.strip() for c in line.strip().strip("|").split("|")]
            for line in (ROOT / "data" / "demo" / "CREDITS.md").read_text(encoding="utf-8").splitlines()]
    rows = [r for r in rows if r and r[0].endswith(".jpg")]
    assert len(rows) == 69
    for r in rows:
        assert r[3] in ("CC0", "Public domain"), r
        assert r[2].startswith("https://") and r[4], r          # nguồn + bằng chứng kiểm giấy phép
        assert (img / r[0]).is_file() and (img / r[0].replace(".jpg", ".400.jpg")).is_file(), r[0]
    jpgs = {p.name for p in img.glob("*.jpg") if not p.name.endswith(".400.jpg")}
    assert jpgs == {r[0] for r in rows}


def test_seed_demo_refuses_real_db(tmp_path):
    sys.path.insert(0, str(ROOT / "scripts" / "dev"))
    try:
        import seed_demo
    finally:
        sys.path.remove(str(ROOT / "scripts" / "dev"))
    assert seed_demo.refuse_reason(str(tmp_path / "broker_bot.db"))
    assert seed_demo.refuse_reason(r"D:\TrueNest\TrueNestAssistant\data\demo.db")
    assert seed_demo.refuse_reason("/opt/truenest/data/demo.db")
    real = tmp_path / "other.db"
    sqlite3.connect(str(real)).execute("CREATE TABLE tg_listings (id INTEGER)").connection.commit()
    assert seed_demo.refuse_reason(str(real))          # DB có sẵn không có dấu demo
    assert not seed_demo.refuse_reason(str(tmp_path / "fresh-demo.db"))
