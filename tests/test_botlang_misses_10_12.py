"""BOTLANG 10/12: Vietnamese lines left in an English broker's bot message are logged by shape (no data kept)."""
import pathlib
import sqlite3
import sys
from contextlib import closing

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "consent"))

from consent_harness import NEWB, rw  # noqa: E402,F401

UNKNOWN = "Dòng lạ này chưa có trong bảng dịch, mã {}, gặp {}."


def _set_lang(uid, value):
    from core import config, broker_lang
    from db.core import _migrate_broker_ui_lang
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        _migrate_broker_ui_lang(conn)
        conn.execute("UPDATE brokers SET ui_lang = ? WHERE user_id = ?", (value, uid))
        conn.commit()
    broker_lang.forget(uid)


def _request(chat_id, text=None, markup=None, **extra):
    from telegram.request._requestdata import RequestData
    from telegram.request._requestparameter import RequestParameter as R
    params = [R.from_input("chat_id", chat_id)]
    if text is not None:
        params.append(R.from_input("text", text))
    if markup is not None:
        params.append(R.from_input("reply_markup", markup))
    params += [R.from_input(k, v) for k, v in extra.items()]
    return RequestData(params)


def _approved(n=2):
    """Single-line approved pairs whose English has no Vietnamese letter."""
    from core.bot_text_en import to_en
    from core.bot_text_en_data import PAIRS
    from tgkit.lang_shape import has_vietnamese
    out = [(vi, en) for vi, en in PAIRS if "\n" not in vi and "{" not in vi and not any(c.isdigit() for c in vi)
           and to_en(vi) == en and not has_vietnamese(en) and has_vietnamese(vi)]
    return out[:n]


@pytest.fixture(autouse=True)
def _clean_counter():
    from tgkit import lang_shape
    lang_shape._reset()
    yield
    lang_shape._reset()


def _rows():
    from core import config
    from tgkit import lang_shape
    lang_shape.flush()
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        try:
            return conn.execute("SELECT shape, kind, count FROM bot_lang_misses").fetchall()
        except sqlite3.OperationalError:
            return []


@pytest.fixture
def en_broker(rw):
    rw.named_broker(NEWB)
    _set_lang(NEWB, "en")
    return NEWB


def test_mixed_message_keeps_order_and_the_unknown_line_stays_vietnamese(en_broker):
    from tgkit import lang_request
    (vi1, en1), (vi2, en2) = _approved(2)
    odd = UNKNOWN.format(7, 3)
    new = lang_request.rewrite("sendMessage", _request(en_broker, "\n".join([vi1, odd, vi2])))
    assert new.parameters["text"].split("\n") == [en1, odd, en2]
    assert [r[1] for r in _rows()] == ["text"]


def test_same_unknown_line_three_times_is_one_shape_with_count_three(en_broker):
    from tgkit import lang_request
    for code, who in ((11, "Nguyễn Văn A"), (222, "Trần Thị B"), (3333, "Lê C")):
        lang_request.rewrite("sendMessage", _request(en_broker, f"Dòng lạ này chưa có trong bảng dịch, mã {code}, gặp với {who}"))
    rows = _rows()
    assert len(rows) == 1 and rows[0][2] == 3
    shape = rows[0][0]
    assert "{n}" in shape and "{X}" in shape
    for leak in ("11", "222", "3333", "Nguyễn", "Trần", "Lê"):
        assert leak not in shape


def test_nothing_recorded_for_vi_broker_group_or_business(rw):
    from tgkit import lang_request
    rw.named_broker(NEWB)
    odd = UNKNOWN.format(1, 1)
    assert lang_request.rewrite("sendMessage", _request(NEWB, odd)) is None          # vi broker
    _set_lang(NEWB, "en")
    assert lang_request.rewrite("sendMessage", _request(-1001234567, odd)) is None   # group
    assert lang_request.rewrite("sendMessage", _request(NEWB, odd, business_connection_id="bc1")) is None
    assert _rows() == []


def test_a_failing_log_never_changes_the_translation(en_broker, monkeypatch):
    from db import bot_lang_misses
    from tgkit import lang_request

    def boom(*a, **k):
        raise RuntimeError("disk full")

    monkeypatch.setattr(bot_lang_misses, "record_miss", boom)
    monkeypatch.setattr(bot_lang_misses, "record_many", boom)
    (vi1, en1), = _approved(1)
    new = lang_request.rewrite("sendMessage", _request(en_broker, vi1 + "\n" + UNKNOWN.format(1, 2)))
    assert new.parameters["text"].split("\n") == [en1, UNKNOWN.format(1, 2)]
    from tgkit import lang_shape
    lang_shape.flush()                                  # the failing write is swallowed


def test_shape_of_replaces_the_data():
    from tgkit.lang_shape import shape_of
    assert shape_of("Còn 3 căn, giá 12,5 triệu, tổng 1.234.567") == "Còn {n} căn, giá {n} triệu, tổng {n}"
    assert shape_of("Gọi 0905 123 456 nhé") == "Gọi {n} nhé"
    assert shape_of("Hẹn lúc 10:30 ngày 3/12") == "Hẹn lúc {n} ngày {n}"
    assert shape_of("Xem https://truenest.vn/s/abc nhé") == "Xem {url} nhé"
    assert shape_of("Gửi cho @linh_nguyen ngay") == "Gửi cho {user} ngay"
    assert shape_of("Khách: Nguyễn Văn A") == "Khách: {v}"
    assert shape_of("Đã gửi «Căn 12 Lê Duẩn» cho khách") == "Đã gửi {q} cho khách"
    assert shape_of("Mời Nguyễn Văn A xem căn") == "Mời {X} xem căn"


def test_unknown_button_label_is_kind_button(en_broker):
    from tgkit import lang_request
    markup = {"inline_keyboard": [[{"text": "Nút lạ chưa dịch 5", "callback_data": "x"}]]}
    lang_request.rewrite("sendMessage", _request(en_broker, "Ok", markup))
    assert _rows() == [("Nút lạ chưa dịch {n}", "button", 1)]


def test_caption_kind_and_list_misses_order(en_broker):
    from db import bot_lang_misses
    from tgkit import lang_request
    lang_request.rewrite("sendPhoto", _request(en_broker, None, caption="Chú thích lạ 9"))
    for _ in range(2):
        bot_lang_misses.record_miss("Dòng hay gặp {n}", "text")
    from tgkit import lang_shape
    lang_shape.flush()
    got = bot_lang_misses.list_misses(10)
    assert [g[2] for g in got] == ["Dòng hay gặp {n}", "Chú thích lạ {n}"]
    assert got[1][1] == "caption" and got[0][0] == 2


def test_log_misses_touches_no_database_before_flush_and_is_fast(en_broker, monkeypatch):
    import time
    from db import bot_lang_misses
    from tgkit import lang_shape
    calls = []
    monkeypatch.setattr(bot_lang_misses, "record_many", lambda *a, **k: calls.append(a))
    monkeypatch.setattr(bot_lang_misses, "record_miss", lambda *a, **k: calls.append(a))
    items = [("text", UNKNOWN.format(i, i + 1)) for i in range(5)]
    lang_shape.log_misses(items)                         # warm up (starts the thread)
    t0 = time.perf_counter()
    for _ in range(100):
        lang_shape.log_misses(items)
    ms = (time.perf_counter() - t0) * 10                 # per call = total / 100, in ms
    print("log_misses 5 lines: %.3f ms" % ms)
    assert calls == [] and ms < 1.0
    lang_shape.flush()
    assert len(calls) == 1 and calls[0][0][0][2] == 101


def test_counter_is_capped_at_2000_shapes():
    from tgkit import lang_shape
    for i in range(2100):
        lang_shape.log_misses([("text", "Dòng lạ riêng ă" + chr(0x4e00 + i))])
    assert len(lang_shape._counts) == 2000
