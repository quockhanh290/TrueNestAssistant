"""PILOTBUG 06/12 acceptance harness. Spec: docs/design/pilotbug-spec-2026-12-06.md; wording: ui/mock-pilotbug-2026-12-06/cau-chu.md
(commit 1b936de9: T5/T6/T9/T10 new hints, kill button «🔕 Tắt thông báo này»). NOT cho-duyet-huong-dan.md.

ACCEPTANCE FILE: written before the code. The coder must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only.

Every test has its own SQLite file (tmp_path). Web tests reuse the ADMINBROKERS World/Http harness (real webapp.server in a
thread, real initData signature); bot tests reuse the GROUPB harness (bot.on_text / bot.on_callback with fake Telegram objects).
"""
import json
import pathlib
import sys
import time
import uuid
import http.client

import pytest

HERE = pathlib.Path(__file__).resolve().parent
ACC = HERE.parent
ROOT = ACC.parents[1]
for p in (str(ROOT), str(ROOT / "tests"), str(ACC / "adminbrokers"), str(ACC / "groupb")):
    if p not in sys.path:
        sys.path.insert(0, p)

# ---------------------------------------------------------------- wording (cau-chu.md, verbatim)
# 2.1: (key, name, sub) in this order.
CATEGORIES = [
    ("bot_read", "Bot đọc tin sai", "Sai giá, địa chỉ, số phòng, tiện ích…"),
    ("photo", "Ảnh", "Mất ảnh, ghép nhầm căn, ảnh lỗi"),
    ("match", "Khớp khách sai", "Báo căn không phù hợp với khách, hoặc bỏ sót căn phù hợp"),
    ("viewing", "Lịch xem và nhắc", "Sai giờ, nhắc sai, không nhắc"),
    ("app", "Mini app hiển thị sai", "Sai số, sai chữ, màn trống, nút bấm không được"),
    ("silent", "Bot không trả lời", "Gửi tin mà bot im lặng hoặc trả lời rất chậm"),
    ("bridge", "Cầu Zalo / WhatsApp", "Bài từ Zalo hoặc WhatsApp không về bot"),
    ("pay", "Thanh toán và gói", "Phí, hoá đơn, gói Premium"),
    ("other", "Khác", "Lỗi không thuộc các mục trên"),
]
CAT_NAME = {k: n for k, n, _ in CATEGORIES}
STATUSES = [("new", "Mới"), ("doing", "Đang xử lý"), ("fixed", "Đã sửa"), ("notbug", "Không phải lỗi")]

# 1: code -> (broker_label, broker_how, action_label, action). T13 how: lượt D will replace it (cau-chu mục 8), so it is
# not compared word for word (None).
TASKS = {
    "T1": ("Chuyển tiếp bài đăng vào bot", "Chuyển tiếp một bài cho thuê từ Zalo hoặc Telegram vào chat bot.", "Mở bot", "bot"),
    "T2": ("Xác nhận hoặc sửa thẻ căn", "Bấm «Đúng rồi» dưới thẻ căn bot gửi, hoặc sửa một mục của căn.", "Xem căn", "/listings"),
    "T3": ("Nhập một khách đang tìm căn", "Thêm khách và nhu cầu: khu vực, giá, số phòng ngủ.", "Thêm khách", "/clients/new"),
    "T4": ("Gửi link căn cho khách", "Chọn căn rồi bấm Chia sẻ để tạo link gửi khách.", "Chọn căn", "/listings"),
    "T5": ("Đặt một lịch xem", "Ghi lịch xem cho khách. Muốn thử phía khách: mở link căn bằng trình duyệt điện thoại, "
           "không cần Telegram.", "Đặt lịch", "/viewings/new"),
    "T6": ("Đăng tìm căn với môi giới khác", "Gửi nhu cầu của khách để môi giới khác có căn phù hợp báo lại. "
           "Cần một môi giới thử khác cùng làm.", "Đăng tìm", "/xbroker"),
    "T7": ("Liên kết Zalo hoặc WhatsApp", "Liên kết để chuyển tiếp bài từ Zalo hoặc WhatsApp về bot.", "Liên kết",
           "/settings/bridges"),
    "T8": ("Trả lời câu hỏi của TrueNest", "Bot hỏi vào ngày 1, 3 và 7. Bấm nút trả lời hoặc gõ vài chữ.", "Mở bot", "bot"),
    "T9": ("Mở trang môi giới cá nhân", "Trang gom các căn đang cho thuê của bạn. Tự mở link bằng trình duyệt điện thoại "
           "và đặt thử một lịch.", "Mở trang", "/settings/kho"),
    "T10": ("Ghi kết quả buổi xem hoặc giao dịch", "Sau buổi xem, ghi khách thích căn nào, hoặc ghi giao dịch đã chốt. "
            "Ghi «đã xem» được từ 15 phút trước giờ hẹn.", "Ghi kết quả", "/viewings"),
    "T11": ("Thêm bot vào nhóm Telegram của bạn", "Bot đọc bài bạn đăng trong nhóm và tự lưu căn.", "Thêm bot", "startgroup"),
    "T12": ("Gửi lại một căn cũ để cập nhật", "Chuyển tiếp lại bài của căn đã có (ví dụ đổi giá), bot sẽ hỏi có cập nhật "
            "không.", "Mở bot", "bot"),
    "T13": ("Nhận tin căn phù hợp với khách", None, "Xem khách", "/clients"),
    "T14": ("Nhận bản tin sáng và nhắc lịch xem", "Bot gửi bản tin mỗi sáng và nhắc trước giờ xem.", "Bật nhắc",
            "/profile/notifications"),
    "T15": ("Cài mặc định khi đăng căn", "Đặt sẵn cọc, thuê tối thiểu, thú cưng để bot khỏi hỏi lại.", "Cài đặt",
            "/settings/defaults"),
}
Q8 = ["T1", "T2", "T3", "T4", "T5", "T7", "T11", "T6", "T10", "T15", "T9", "T12"]

KILL_BUTTON = "🔕 Tắt thông báo này"
OPEN_TRIAL_BUTTON = "📱 Mở Việc cần thử"
WRITE_BUTTON = "✍️ Gõ câu trả lời"
F_BUTTONS = {
    "F1": ["Đăng được căn", "Gửi được căn cho khách", "Chưa làm được gì", WRITE_BUTTON],
    "F2": ["Bot đọc sai, phải sửa nhiều", "Không biết bắt đầu từ đâu", "Bot trả lời chậm", "Không có chỗ nào", WRITE_BUTTON],
    "F3": ["Dùng tiếp", "Có thể", "Không", WRITE_BUTTON],
    "F4": ["Dưới 100.000 ₫", "100.000–200.000 ₫", "200.000–500.000 ₫", "Trên 500.000 ₫", WRITE_BUTTON],
    "F5": [WRITE_BUTTON, "Bỏ qua"],
    "F6": ["Có", "Chưa", WRITE_BUTTON],
}


def cap(p):
    return p[:1].upper() + p[1:]


def f_text(code, p):
    """F1..F8 with {xưng hô} = p."""
    return {
        "F1": f"{cap(p)} làm được gì với bot rồi?",
        "F2": f"Chỗ nào làm {p} muốn bỏ?",
        "F3": f"Sau đợt thử, {p} có dùng tiếp TrueNest không?",
        "F4": f"Gói này đáng bao nhiêu mỗi tháng với {p}?",
        "F5": f"Một tính năng {p} muốn có nhất là gì?",
        "F6": f"{cap(p)} có thể giới thiệu TrueNest cho ai không?",
        "F7": f"{cap(p)} gõ câu trả lời trong một tin nhé.",
        "F8": f"Em cảm ơn {p}! Gặp lỗi gì cứ gõ /baoloi.",
    }[code]


def need(module, attr=None):
    import importlib
    try:
        mod = importlib.import_module(module)
    except ImportError as exc:
        pytest.fail(f"{module} chưa có (PILOTBUG): {exc}")
    if attr is None:
        return mod
    if not hasattr(mod, attr):
        pytest.fail(f"{module}.{attr} chưa có (PILOTBUG)")
    return getattr(mod, attr)


class OpsSpy:
    """Fake tgkit.admin_notify.send_ops_sync (spec: O1/O4/G1 go to the ops bot through it). The webapp runs in a thread of
    this process, so patching the module attribute reaches it as long as the code calls admin_notify.send_ops_sync(...)."""

    def __init__(self, monkeypatch):
        from tgkit import admin_notify
        self.sent = []
        monkeypatch.setattr(admin_notify, "send_ops_sync", self._send)

    def _send(self, text, buttons=None, topic=None):
        self.sent.append({"text": text, "buttons": buttons or [], "topic": topic})
        return True

    def wait(self, pred, timeout=3.0):
        end = time.time() + timeout
        while time.time() < end:
            hit = [m for m in self.sent if pred(m)]
            if hit:
                return hit
            time.sleep(0.05)
        return [m for m in self.sent if pred(m)]

    @staticmethod
    def labels(msg):
        return [str(label) for row in msg["buttons"] for label, _ in row]

    @staticmethod
    def button(msg, label):
        for row in msg["buttons"]:
            for lab, data in row:
                if lab == label:
                    return data
        return None


def http_call(port, method, path, init=None, body=None):
    """Like adminbrokers Http.call, plus an Idempotency-Key on writes (the server requires it on idempotent routes)."""
    headers = {"Content-Type": "application/json"}
    if init is not None:
        headers["X-Telegram-Init-Data"] = init
    if method in ("POST", "PUT", "DELETE"):
        headers["Idempotency-Key"] = uuid.uuid4().hex
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
    try:
        conn.request(method, path, body=json.dumps(body) if body is not None else None, headers=headers)
        res = conn.getresponse()
        raw = res.read().decode("utf-8", "replace")
        try:
            data = json.loads(raw) if raw else {}
        except ValueError:
            data = {"_raw": raw}
        return res.status, data, raw
    finally:
        conn.close()


def items(data):
    """The list in a list response: the body itself, or its first list value (key names are not fixed by the spec)."""
    if isinstance(data, list):
        return data
    for v in (data or {}).values():
        if isinstance(v, list):
            return v
    return []


def strings(obj):
    """Every string value inside a JSON value (to compare without fixing key names the spec does not name)."""
    if isinstance(obj, str):
        return [obj]
    if isinstance(obj, dict):
        return [s for v in obj.values() for s in strings(v)]
    if isinstance(obj, list):
        return [s for v in obj for s in strings(v)]
    return []


# ---------------------------------------------------------------- fast web fixtures (each file must run < 30 s)
# One schema build and one server per module; every test still gets its OWN copy of the database file (config.DB_PATH
# is pointed at the copy, and the REAL_DB guard of the ADMINBROKERS harness is kept).
import shutil  # noqa: E402


def _clear_caches():
    from db import settings
    for name in ("clear_cache", "_clear_cache"):
        fn = getattr(settings, name, None)
        if fn:
            fn()


@pytest.fixture(scope="module")
def template_db(tmp_path_factory):
    from adminbrokers_harness import World
    path = str(tmp_path_factory.mktemp("pilotbug_tpl") / "template.db")
    with pytest.MonkeyPatch.context() as mp:
        World(mp, path)
    return path


@pytest.fixture
def pworld(monkeypatch, tmp_path, template_db):
    from adminbrokers_harness import World, ADMIN, REAL_DB
    from core import config
    import db
    path = str(tmp_path / "pilotbug.db")
    shutil.copyfile(template_db, path)
    w = World.__new__(World)
    w.path, w.mp, w.config, w.db, w._ids = path, monkeypatch, config, db, 0
    monkeypatch.setattr(config, "DB_PATH", path)
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", ADMIN)
    monkeypatch.setattr(config, "UNLIMITED_TELEGRAM_IDS", frozenset(), raising=False)
    assert str(pathlib.Path(config.DB_PATH).resolve()).lower() != REAL_DB
    _clear_caches()
    yield w
    _clear_caches()


class _Srv:
    pass


@pytest.fixture(scope="module")
def web_server():
    import webapp.server as server
    from adminbrokers_harness import BROKER_TOKEN, Http
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(server, "BOT_TOKEN", BROKER_TOKEN)
        mp.setattr(server, "DEV_MODE", False)
        h = Http(server)
        yield h
        h.close()


@pytest.fixture
def papp(pworld, web_server):
    from adminbrokers_harness import ADMIN, OTHER
    pworld.broker(ADMIN, "Khanh Admin", seen=time.time() - 60)
    pworld.broker(OTHER, "Other Broker", seen=time.time() - 60)
    a = _Srv()
    a.port, a.world = web_server.port, pworld
    return a
