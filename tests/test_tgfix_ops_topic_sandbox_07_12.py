"""TGFIX 07/12 mục 2b: chủ đề «Hỗ trợ» đã có trong ops_topics.json (VPS: /var/lib/truenest/ops/alerts, ho_tro=10370) nhưng
yêu cầu #3 gửi từ truenest-web@staging vẫn vào khung chat gốc.

Gốc (đọc trên VPS 07/12): staging.env không đặt OPS_ALERT_DIR; unit web@/bot@/renter@/wa@ có
TemporaryFileSystem=/var/lib/truenest:ro + chỉ BindPaths=/var/lib/truenest/%i, nên trong tiến trình web
/var/lib/truenest/ops không tồn tại; ops_topics._path() rơi về <thư mục DB>/alerts/ops_topics.json (không có) ->
thread_id() None -> không message_thread_id. Tin «Cần xử lý» trước đây vào đúng chủ đề vì do truenest-ops-act@ gửi
(unit này đặt OPS_ALERT_DIR và mở /var/lib/truenest/ops).
Sửa: OPS_TOPICS_FILE (ops_topics._path đọc trước) + unit bind thư mục cảnh báo CHỈ ĐỌC và đặt biến đó."""
import configparser
from pathlib import Path

from core import config
from tgkit import admin_notify, ops_topics

from test_opsthread_29_11 import chat, THREADS  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]
SENDERS = ("web", "bot", "renter", "wa")


def test_web_sandbox_reads_topics_from_ops_topics_file(chat, tmp_path, monkeypatch):
    ops_dir = tmp_path / "ops_alerts"                  # /var/lib/truenest/ops/alerts (bot ops ghi)
    monkeypatch.setenv("OPS_ALERT_DIR", str(ops_dir))
    chat.enable()                                       # tệp thật có ho_tro
    # tiến trình web staging: không OPS_ALERT_DIR, BOT_DB_PATH trong thư mục env
    monkeypatch.delenv("OPS_ALERT_DIR")
    monkeypatch.setenv("BOT_DB_PATH", str(tmp_path / "staging" / "broker_bot.db"))
    assert ops_topics.thread_id("support") is None      # hiện trạng: rơi vào khung chat gốc
    monkeypatch.setenv("OPS_TOPICS_FILE", str(ops_dir / "ops_topics.json"))
    assert ops_topics.thread_id("support") == THREADS["ho_tro"]
    assert admin_notify.send_ops_sync("O1", [[("Nút", "cb:1")]], topic=ops_topics.HO_TRO) is True
    assert chat.sent()[-1][2]["message_thread_id"] == THREADS["ho_tro"]
    assert admin_notify._alert_dir() == tmp_path / "staging" / "alerts"   # marker vẫn ở thư mục env, không đổi


def _unit(name):
    cp = configparser.ConfigParser(strict=False, interpolation=None)
    cp.optionxform = str
    text = (ROOT / "deploy" / "vps" / f"truenest-{name}@.service").read_text(encoding="utf-8")
    cp.read_string("\n".join(l for l in text.splitlines() if not l.lstrip().startswith("#")))
    return text, cp["Service"]


def test_sender_units_bind_the_alert_dir_read_only_and_set_the_file():
    for name in SENDERS:
        text, svc = _unit(name)
        assert "TemporaryFileSystem=/var/lib/truenest:ro" in text, name
        assert "BindReadOnlyPaths=-/var/lib/truenest/ops/alerts" in text, name
        assert "Environment=OPS_TOPICS_FILE=/var/lib/truenest/ops/alerts/ops_topics.json" in text, name
        assert "ReadWritePaths=/var/lib/truenest/%i" in text and "/var/lib/truenest/ops" not in svc.get("ReadWritePaths", ""), name
        assert "OPS_ALERT_DIR" not in text, name        # marker của env không chuyển sang thư mục chỉ đọc
