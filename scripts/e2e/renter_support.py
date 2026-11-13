"""Hạ tầng e2e cho họ K (bot khách thuê): thế giới môi giới, tick giờ giả, cửa web khách. Chỉ DỰNG và GỌI, không kiểm."""
import os as _lo, sys as _ls  # reorg: topic dirs on sys.path (see _layout.py)
_ls.path.insert(0, _lo.path.abspath(_lo.path.join(_lo.path.dirname(__file__), "..", "..")))
import _layout  # noqa: E402,F401
import json
import os
import sqlite3
import threading
from contextlib import closing, contextmanager

import config
import db
from scripts.e2e import rid_data
from scripts.e2e.fake_telegram import RENTER_TOKEN, FakeCtx

RENTER_A = 9100001           # khách chính của kịch bản
RENTER_B = 9100002           # khách thứ hai
BROKER_TOKEN = "123456:SIMULATION-ONLY"
BROKERS = {77000101: "Linh Trần", 77000102: "Tuấn Võ", 77000103: "Mai Phạm"}
SON_TRA_TEXT = "Cần thuê căn 2 phòng ngủ ở Sơn Trà, giá dưới 15 triệu"
SON_TRA_EN = "Looking for a 2 bedroom apartment in Son Tra under 15 million VND per month"
SON_TRA_RU = "Ищу квартиру с 2 спальнями в Шон Тра до 15 миллионов донгов в месяц"
PHONES = {77000101: "0911000111", 77000102: "0911000222", 77000103: "0911000333"}      # số của MG
LANDLORD = {77000101: "0905111001", 77000102: "0905111002", 77000103: "0905111003"}   # số chủ nhà trong tin (không được lộ cho khách)


_SAVED_ENV = {}


def restore_env():
    """Trả LISTING_AI / ANTHROPIC_API_KEY về như trước setup (runner gọi sau mỗi kịch bản K)."""
    for name, old in _SAVED_ENV.items():
        if old is None:
            os.environ.pop(name, None)
        else:
            os.environ[name] = old
    _SAVED_ENV.clear()


def setup(sim):
    """Gọi đầu mỗi kịch bản K: URL mini app giả, bảng khách thuê, MG khớp khu Sơn Trà (mỗi MG 1-2 căn).
    Bot khách = bộ đọc luật, không gọi AI: tắt LISTING_AI và bỏ khoá AI chỉ cho họ K (trả lại ở restore_env)."""
    restore_env()
    for name in ("LISTING_AI", "ANTHROPIC_API_KEY"):
        _SAVED_ENV[name] = os.environ.get(name)
    os.environ["LISTING_AI"] = "0"
    os.environ.pop("ANTHROPIC_API_KEY", None)
    import db.renter as renter_db
    import webapp.server as server
    config.WEBAPP_URL = "https://app.e2e"
    server.RENTER_BOT_TOKEN = RENTER_TOKEN
    renter_db.migrate(sim.db_path)
    homes = {}
    for uid, name in BROKERS.items():
        db.get_or_create_broker(uid, f"user{uid}", name)
        db.set_broker_phone(uid, PHONES[uid])
        db.update_broker(uid, tier="pro", pronoun="anh")
        homes[uid] = []
    prices = {77000101: [11_000_000, 12_000_000], 77000102: [12_500_000], 77000103: [10_500_000]}
    for uid, plist in prices.items():
        for price in plist:
            homes[uid].append(db.create_listing(
                uid, status="submitted", raw_text=rid_data.text(160 + len(homes[uid]) + 3 * (uid % 77000100)), photo_file_ids=["1", "2", "3"],
                parsed={"price_vnd": price, "bedrooms": 2, "district": "Sơn Trà", "property_type": "apartment",
                        "area_m2": 60, "bathrooms": 2, "min_lease_months": 6, "deposit_months": 1,
                        "electricity_price": 3500, "water_price": 100000, "furnishing": "full",
                        "description": "Căn hộ hai phòng ngủ sáng sủa, gần biển, đi bộ ra chợ và trường học.",
                        "primary_phone": LANDLORD[uid]}))
    sim.homes = homes
    return homes


def rows(sim, sql, *args):
    with closing(sqlite3.connect(sim.db_path)) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(r) for r in conn.execute(sql, args).fetchall()]


def broker_ctx(sim):
    return sim.bot.ctx(0)


def renter_ctx(sim):
    return sim.renter_bot.ctx(0)


def run_ticks(sim, *, dispatch=True, send=True, renter=True):
    """Một vòng của ba job định kỳ: dispatch (khách -> MG), send (hàng gửi MG), renter_tick (tin tới khách)."""
    import feat_renter_dispatch as dispatch_mod
    import feat_renter_outbox as outbox_mod
    if dispatch:
        sim.bot.run(dispatch_mod.dispatch_tick(broker_ctx(sim)))
    if send:
        sim.bot.run(dispatch_mod.send_tick(broker_ctx(sim)))
    if renter:
        sim.renter_bot.run(outbox_mod.renter_tick(renter_ctx(sim)))


def tick_until(sim, seconds, step=None):
    """Nhảy giờ giả tới seconds sau, mỗi step giây chạy đủ vòng job (như run_repeating mỗi 30 giây);
    khoảng dài hơn 1 giờ đi bước 5 phút để chạy nhanh (mốc nhắc tính theo giờ nên không lọt)."""
    step = step or (30 if seconds <= 3600 else 300)
    elapsed = 0
    while elapsed < seconds:
        sim.clock.advance(seconds=step)
        elapsed += step
        run_ticks(sim)


def request_row(sim, tg):
    found = rows(sim, "SELECT * FROM renter_requests WHERE renter_telegram_id=? ORDER BY created_at", tg)
    return found[-1] if found else None


def create_request_via_bot(sim, tg=RENTER_A, text=SON_TRA_TEXT, code="vi"):
    """Đường thật: /start -> gõ câu -> bấm nút xác nhận (rb:ok). Trả id yêu cầu hoặc None."""
    rb = sim.renter_bot
    rb.start(tg, code)
    rb.text(tg, text)
    ok = [d for _l, d, _u in rb.buttons(tg) if d and d.startswith("rb:ok:")]
    if not ok:
        return None
    rb.tap(tg, ok[-1])
    row = request_row(sim, tg)
    return row["id"] if row else None


class Web:
    """Máy chủ web thật trên cổng 0; gọi cửa khách (token khách) và cửa môi giới (token MG)."""

    def __init__(self):
        from scripts.e2e.scenario_support import run_server
        self.srv, self.thread, self.base = run_server()

    def call(self, method, path, body=None, uid=RENTER_A, token=RENTER_TOKEN):
        from scripts.e2e.scenario_support import api_json
        return api_json(self.base, method, path, body, uid, token=token)

    def renter(self, method, path, body=None, uid=RENTER_A):
        return self.call(method, path, body, uid, RENTER_TOKEN)

    def broker(self, method, path, body=None, uid=77000101):
        return self.call(method, path, body, uid, BROKER_TOKEN)

    def close(self):
        from scripts.e2e.scenario_support import stop_server
        stop_server(self.srv, self.thread)


@contextmanager
def web(sim):
    w = Web()
    try:
        yield w
    finally:
        w.close()


def tick_to(sim, vn_dt, step=None):
    """Nhảy tới đúng giờ VN vn_dt (datetime có múi giờ), chạy job dọc đường."""
    seconds = int(vn_dt.timestamp() - sim.clock.epoch())
    if seconds > 0:
        tick_until(sim, seconds, step)


def propose(w, mr, broker, listing_ids):
    """Môi giới bấm Gửi đề xuất (đường web thật)."""
    return w.broker("POST", f"/api/propose/{mr}", {"listing_ids": listing_ids}, uid=broker)


def mr_of(sim, rid):
    found = rows(sim, "SELECT id FROM match_requests WHERE client_id=?", "renter-client:" + rid)
    return found[0]["id"] if found else None


def offers_by_broker(w, rid, tg=RENTER_A):
    """GET trang đề xuất; trả (status, body, {tên môi giới: [khoá căn]})."""
    status, page = w.renter("GET", f"/api/renter/offers/{rid}", uid=tg)
    groups = {}
    for home in (page.get("homes") if isinstance(page, dict) else None) or []:
        groups.setdefault(home["broker_name"], []).append(home["key"])
    return status, page, groups
