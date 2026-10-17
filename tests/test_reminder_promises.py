from pathlib import Path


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
    ("Em tự nhắc khi 3+ ngày chưa liên lạc với khách", "client_backlog"),
    ("Sau buổi xem em hỏi feedback từng căn", "viewing_feedback"),
    ("Sáng 8h: nhắc việc hôm nay | Trưa 12h: tổng kết buổi sáng", "digest_morning"),
    ("Tối 21h: tổng kết ngày + checklist mai", "digest_evening"),
    ("Nhắc feedback sau buổi xem, nhắc tin cũ cần cập nhật", "stale_listings"),
    ("theo dõi, nhắc follow-up, lưu feedback từng căn", "client_backlog"),
    ("Nhắc việc — sáng/trưa/tối em báo cáo, không để sót việc nào", "digest_morning"),
    ("Quản lý khách + nhắc follow-up", "client_backlog"),
    ("mai 8h em nhắc lại nhé", "digest_morning"),
    ("Mai 8h em nhắc tiếp", "digest_morning"),
    ("Ok ạ, em sẽ nhắc lại sau", "stale_listings"),
    ("Nhắc follow-up", "client_backlog"),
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
LIVE_KINDS = frozenset()


def user_facing_sources():
    return [
        path for path in ROOT.glob("*.py")
        if path.name not in OLD_SCRIPTS
    ]


def test_no_user_facing_text_promises_a_reminder_that_has_no_job():
    sources = user_facing_sources()
    assert sources
    source_text = "\n".join(path.read_text(encoding="utf-8") for path in sources)

    for snippet, kind in PROMISES:
        if kind not in LIVE_KINDS:
            assert snippet not in source_text, snippet


def test_promises_list_covers_every_removed_snippet():
    assert REMOVED_SNIPPETS <= {snippet for snippet, _ in PROMISES}
