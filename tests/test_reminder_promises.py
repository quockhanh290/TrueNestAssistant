import _layout  # reorg: topic dirs on sys.path
from pathlib import Path

import bot
from reminders import feat_reminders


ROOT = Path(__file__).resolve().parents[1]
OLD_SCRIPTS = frozenset({
    "viewing_reminder.py",
    "followup_reminder.py",
    "pending_nudges.py",
    "morning_brief.py",
    "midday_summary.py",
    "nudge.py",
    "refresh.py",
    "evening_summary.py",
})

PROMISES = [
    ("Em sẽ nhắc trước giờ hẹn để anh không quên.", "viewing_pre"),
    ("Em tự nhắc khi 3+ ngày chưa liên lạc với khách", "morning_brief"),
    ("Sau buổi xem em hỏi feedback từng căn", "viewing_feedback"),
    ("Sáng 8h: nhắc việc hôm nay | Trưa 12h: tổng kết buổi sáng", "morning_brief"),
    ("Tối 21h: tổng kết ngày + checklist mai", "digest_evening"),
    ("Nhắc feedback sau buổi xem, nhắc tin cũ cần cập nhật", "morning_brief"),
    ("theo dõi, nhắc follow-up, lưu feedback từng căn", "morning_brief"),
    ("Nhắc việc — sáng/trưa/tối em báo cáo, không để sót việc nào", "morning_brief"),
    ("Quản lý khách + nhắc follow-up", "morning_brief"),
    ("mai 8h em nhắc lại nhé", "morning_brief"),
    ("Mai 8h em nhắc tiếp", "morning_brief"),
    ("Ok ạ, em sẽ nhắc lại sau", "morning_brief"),
    ("Nhắc follow-up", "morning_brief"),
]
REMOVED_SNIPPETS = frozenset({
    "Em sẽ nhắc trước giờ hẹn để anh không quên.",
    "Em tự nhắc khi 3+ ngày chưa liên lạc với khách",
    "Sau buổi xem em hỏi feedback từng căn",
    "Sáng 8h: nhắc việc hôm nay | Trưa 12h: tổng kết buổi sáng",
    "Tối 21h: tổng kết ngày + checklist mai",
    "Nhắc feedback sau buổi xem, nhắc tin cũ cần cập nhật",
    "theo dõi, nhắc follow-up, lưu feedback từng căn",
    "Nhắc việc — sáng/trưa/tối em báo cáo, không để sót việc nào",
    "Quản lý khách + nhắc follow-up",
    "mai 8h em nhắc lại nhé",
    "Mai 8h em nhắc tiếp",
    "Ok ạ, em sẽ nhắc lại sau",
})
LIVE_KINDS = frozenset({
    "viewing_pre",
    "viewing_feedback",
    "morning_brief",
    "digest_midday",
    "digest_evening",
})
HANDLER_MODULES = (
    ROOT / "reminders/feat_remind_viewings.py",
    ROOT / "reminders/feat_remind_digests.py",
    ROOT / "reminders/feat_remind_backlog.py",
)


def user_facing_sources():
    return [
        path for path in _layout.root_py(ROOT, "*.py")
        if path.name not in OLD_SCRIPTS
    ]


def reminder_handler_sources():
    return [path for path in HANDLER_MODULES if path.is_file()]


def test_no_user_facing_text_promises_a_reminder_that_has_no_job():
    sources = user_facing_sources()
    assert sources
    source_text = "\n".join(path.read_text(encoding="utf-8") for path in sources)

    for snippet, kind in PROMISES:
        if kind not in LIVE_KINDS:
            assert snippet not in source_text, snippet


def test_promises_list_covers_every_removed_snippet():
    assert REMOVED_SNIPPETS <= {snippet for snippet, _ in PROMISES}


def test_every_live_kind_is_produced_by_a_reminder_handler():
    sources = reminder_handler_sources()
    assert sources
    source_text = "\n".join(path.read_text(encoding="utf-8") for path in sources)

    for kind in LIVE_KINDS:
        assert f'"{kind}"' in source_text, kind


def test_register_jobs_registers_reminder_tick():
    class FakeJobQueue:
        def __init__(self):
            self.repeating = []

        def run_repeating(self, callback, **kwargs):
            self.repeating.append((callback, kwargs))

        def run_daily(self, callback, **kwargs):
            pass

    class FakeApp:
        def __init__(self):
            self.job_queue = FakeJobQueue()

    app = FakeApp()
    bot.register_jobs(app)

    assert any(callback is feat_reminders.reminder_tick
               for callback, _ in app.job_queue.repeating)
