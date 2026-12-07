"""TGFIX 07/12 mục 2: nhóm ops staging có 6 chủ đề, thiếu «Hỗ trợ» -> yêu cầu hỗ trợ rơi vào dòng chung.

Gốc: chủ đề chỉ được tạo bởi `python -m tgkit.ops_topics ensure` chạy tay (deploy/vps/README.md mục chủ đề); khoá
ho_tro thêm vào KEYS ngày 07/12 sau lần chạy đó, nên ops_topics.json không có ho_tro -> thread_id('support') None ->
tin gửi không message_thread_id. Sửa: ensure_missing() (chỉ tạo khoá thiếu khi chủ đề ĐÃ bật, không getMe) + bot ops
gọi `ensure-missing` lúc khởi động (deploy.sh khởi động lại bot ops mỗi lần deploy env của nó)."""
from types import SimpleNamespace

from tgkit import admin_notify, ops_topics

from test_opsthread_29_11 import chat, THREADS, _load_ops_bot  # noqa: F401

SIX = {k: v for k, v in THREADS.items() if k != "ho_tro"}       # trạng thái nhóm staging 07/12


def _made(chat):
    return [a[2]["name"] for a in chat.api if a[1] == "createForumTopic"]


def test_missing_ho_tro_is_made_once_and_support_goes_there(chat):
    chat.enable(SIX)
    assert ops_topics.thread_id("support") is None                     # hiện trạng staging: rơi vào dòng chung
    assert ops_topics.ensure_missing("tok", 5) == ["ho_tro"]
    assert _made(chat) == ["Hỗ trợ"]
    tid = ops_topics.thread_id("support")
    assert isinstance(tid, int) and tid not in SIX.values()
    assert {k: ops_topics.load()["topics"][k] for k in SIX} == SIX     # 6 chủ đề cũ giữ nguyên id
    assert ops_topics.ensure_missing("tok", 5) == [] and _made(chat) == ["Hỗ trợ"]   # chạy lại không tạo trùng
    assert admin_notify.send_ops_sync("O1", [[("Nút", "cb:1")]], topic=ops_topics.HO_TRO) is True
    assert chat.sent()[-1][2]["message_thread_id"] == tid
    assert [a for a in chat.api if a[1] == "getMe"] == []               # không getMe: lỗi mạng không tắt chủ đề


def test_topics_off_or_kill_switch_make_nothing(chat, monkeypatch):
    ops_topics._save({"enabled": False, "topics": dict(SIX)})
    assert ops_topics.ensure_missing("tok", 5) == [] and _made(chat) == []
    chat.enable(SIX)
    monkeypatch.setenv("OPS_TOPICS", "0")
    assert ops_topics.ensure_missing("tok", 5) == [] and _made(chat) == []


def test_cli_ensure_missing(chat, capsys):
    chat.enable(SIX)
    assert ops_topics.main(["ensure-missing"]) == 0
    assert "Hỗ trợ" in capsys.readouterr().out and _made(chat) == ["Hỗ trợ"]


def test_ops_bot_runs_ensure_missing_at_start_and_never_raises():
    ob = _load_ops_bot()
    calls = []

    def run(argv, **kw):
        calls.append((argv, kw))
        return SimpleNamespace(returncode=0, stdout="ok")

    assert ob.ensure_topics(run) == 0
    assert calls[0][0][1:] == ["-m", "tgkit.ops_topics", "ensure-missing"] and calls[0][1]["timeout"] == 60

    def boom(argv, **kw):
        raise OSError("no python")

    assert ob.ensure_topics(boom) is None
    src = (ob.__file__ and open(ob.__file__, encoding="utf-8").read()) or ""
    body = src.split("def main()", 1)[1]
    assert body.index("ensure_topics()") < body.index("run_polling")   # trước khi nhận lệnh
