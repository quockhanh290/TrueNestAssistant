"""Đo V3LEFT mục 3: thời gian GET /api/send/clients?ids=<2 căn> trên DB tạm có 250 căn + 30 khách.
Không phải test đạt/trượt: chỉ in số đo. Chạy (qua pytest, không chạy thẳng):
  python -m pytest .coord/v3left/test_time_send_clients.py -q -s -p no:cacheprovider
"""
import json
import statistics
import sys
import threading
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BROKER = 790427
N_LISTINGS, N_CLIENTS, RUNS = 250, 30, 7
STREETS = ["Hồ Xuân Hương", "Võ Nguyên Giáp", "Ngô Quyền", "Phạm Văn Đồng", "Nguyễn Văn Linh", "Lê Duẩn", "Trần Phú"]
DISTRICTS = ["Sơn Trà", "Hải Châu", "Ngũ Hành Sơn", "Thanh Khê"]


def test_time_send_clients(tmp_path):
    sys.path.insert(0, str(ROOT / "webapp"))
    sys.path.insert(0, str(ROOT))
    from core import config
    import db
    import server
    old_path, old_dev = config.DB_PATH, server.DEV_MODE
    config.DB_PATH = str(tmp_path / "time.db")
    server.DEV_MODE = True
    try:
        db.init_db()
        db.get_or_create_broker(BROKER, "v3lefttime", "Đo")
        db.update_broker(BROKER, name="Môi giới Đo", phone="0901234567", status="active")
        ids = []
        for i in range(N_LISTINGS):
            bed = 1 + i % 3
            price = (6 + i % 15) * 1_000_000
            lid, _ = db.create_listing(BROKER, raw_text="%dPN %s %dtr #%d" % (bed, STREETS[i % 7], price // 1_000_000, i),
                                       status="submitted", photo_file_ids=["t-%d-%d" % (i, k) for k in range(3)],
                                       parsed={"price_vnd": price, "bedrooms": bed, "district": DISTRICTS[i % 4],
                                               "street": STREETS[i % 7], "property_type": "apartment",
                                               "area_m2": 40 + i % 60, "primary_phone": "0905000111"}, lenient=True)
            ids.append(lid)
        for j in range(N_CLIENTS):
            db.create_client(BROKER, name="Khách %d" % j, phone="09050%05d" % j,
                             requirements={"max_price": (8 + j % 10) * 1_000_000, "bedrooms": 1 + j % 3,
                                           "district": DISTRICTS[j % 4]}, urgency="normal", status="new",
                             requirements_raw="")
        srv = server.Server(("127.0.0.1", 0), server.Handler)
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        url = "http://127.0.0.1:%d/api/send/clients?ids=%s,%s&demo=1&broker_id=%d" % (
            srv.server_address[1], ids[3], ids[7], BROKER)
        times, body = [], None
        for _ in range(RUNS):
            t0 = time.perf_counter()
            with urllib.request.urlopen(urllib.request.Request(url, headers={"X-Telegram-Init-Data": "x"}), timeout=120) as r:
                body = json.loads(r.read().decode("utf-8"))
            times.append((time.perf_counter() - t0) * 1000)
        srv.shutdown()
        srv.server_close()
        print("\nV3LEFT-TIME listings_in_db=%d clients=%d runs=%d median_ms=%.1f min_ms=%.1f max_ms=%.1f "
              "listings_returned=%d clients_returned=%d" % (
                  N_LISTINGS, len(body["clients"]), RUNS, statistics.median(times), min(times), max(times),
                  len(body.get("listings") or []), len(body["clients"])))
    finally:
        config.DB_PATH, server.DEV_MODE = old_path, old_dev
