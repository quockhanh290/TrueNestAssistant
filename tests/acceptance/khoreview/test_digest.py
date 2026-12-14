"""KHOREVIEW: when the admin message is sent and what it says (spec 0 D3/D4/D5/D8, 3, 8.1, 8.2).
Red on main: db/kho_review.py does not exist."""
import datetime as dt

from khoreview_harness import (A, B, BUTTON_TEXT, C, D, DAY, NAMES, PHONES, POST_PHONE, START_URL, T0, start_url, Recorder, kr,
                               world)  # noqa: F401


def _groups(world, n, start=0):
    return [world.maybe_pair(i) for i in range(start, start + n)]


def test_four_groups_do_not_send(world):
    _groups(world, 4)
    kr().scan(path=world.path, now=T0)
    rec = Recorder()
    assert kr().run_digest(rec, path=world.path, now=T0 + 60) is False
    assert rec.calls == []


def test_five_groups_send_one_message(world):
    _groups(world, 5)
    kr().scan(path=world.path, now=T0)
    rec = Recorder()
    assert kr().run_digest(rec, path=world.path, now=T0 + 60) is True
    assert len(rec.calls) == 1
    text, button, url = rec.calls[0]
    assert text.splitlines()[0] == "Danh mục: 5 nhóm tin cần chấm cùng căn hay khác căn (5 cặp)."   # spec 8.2 line 1
    assert button == BUTTON_TEXT and url == start_url()                                          # spec 8.2 button; V3CUT 27/11 prefix = WEBAPP_UI
    rows = world.rows("SELECT COUNT(*) AS n FROM kho_review_pairs WHERE notified_at IS NULL")
    assert rows == [{"n": 0}]                                                                    # spec 8.1


def test_no_resend(world):
    _groups(world, 5)
    kr().scan(path=world.path, now=T0)
    rec = Recorder()
    assert kr().run_digest(rec, path=world.path, now=T0 + 60) is True
    assert kr().run_digest(rec, path=world.path, now=T0 + 120) is False
    world.maybe_pair(9)                                       # one new group: 1 < 5 and young
    kr().scan(path=world.path, now=T0 + 3600)
    assert kr().run_digest(rec, path=world.path, now=T0 + 3700) is False
    assert len(rec.calls) == 1


def test_three_day_rule(world):
    world.maybe_pair(0)
    kr().scan(path=world.path, now=T0)
    rec = Recorder()
    assert kr().run_digest(rec, path=world.path, now=T0 + 3 * DAY - 60) is False
    assert kr().run_digest(rec, path=world.path, now=T0 + 3 * DAY + 60) is True
    assert rec.calls[0][0].splitlines()[0] == "Danh mục: 1 nhóm tin cần chấm cùng căn hay khác căn (1 cặp)."


def test_three_day_rule_counts_only_unreported_pairs(world):
    # 5 groups reported at T0; one new group at T0+2d; at T0+3d+60 the OLD reported pairs must not trigger a send.
    _groups(world, 5)
    kr().scan(path=world.path, now=T0)
    rec = Recorder()
    assert kr().run_digest(rec, path=world.path, now=T0 + 60) is True
    world.maybe_pair(9)
    kr().scan(path=world.path, now=T0 + 2 * DAY)
    assert kr().run_digest(rec, path=world.path, now=T0 + 3 * DAY + 60) is False
    assert kr().run_digest(rec, path=world.path, now=T0 + 5 * DAY + 60) is True
    assert rec.calls[1][0].splitlines()[0] == "Danh mục: 1 nhóm tin cần chấm cùng căn hay khác căn (1 cặp)."


def test_count_is_groups_not_pairs(world):
    # 4 disjoint pairs + a 3rd listing joined to pair 0 by another single shared photo = 5 pairs, 4 groups (spec 3).
    _groups(world, 4)
    world.add("k0c", C, ["T0x", "Uc0"], district="Ngũ Hành Sơn")
    world.set_hashes("k0a", ["S0", "Ua0", "T0x"])
    kr().scan(path=world.path, now=T0)
    groups = kr().open_groups(path=world.path)
    assert len(groups) == 4
    assert sorted(len(g["pairs"]) for g in groups) == [1, 1, 1, 2]
    assert [g["listing_ids"] for g in groups if len(g["pairs"]) == 2] == [["k0a", "k0b", "k0c"]]
    rec = Recorder()
    assert kr().run_digest(rec, path=world.path, now=T0 + 60) is False


def test_send_failure_keeps_pairs_unreported(world):
    _groups(world, 5)
    kr().scan(path=world.path, now=T0)
    assert kr().run_digest(Recorder(ok=False), path=world.path, now=T0 + 60) is False
    rows = world.rows("SELECT COUNT(*) AS n FROM kho_review_pairs WHERE notified_at IS NULL")
    assert rows == [{"n": 5}]
    rec = Recorder()
    assert kr().run_digest(rec, path=world.path, now=T0 + 120) is True and len(rec.calls) == 1


def test_labeled_pairs_do_not_count(world):
    pairs = _groups(world, 5)
    kr().scan(path=world.path, now=T0)
    from khoreview_harness import ADMIN
    kr().set_label(ADMIN, pairs[0][0], pairs[0][1], "skip", path=world.path, now=T0 + 10)
    rec = Recorder()
    assert kr().run_digest(rec, path=world.path, now=T0 + 60) is False      # 4 open groups left


def test_vietnam_date_in_text(world):
    # 2026-11-20 18:30 UTC = 21/11 01:30 in Vietnam, still 20/11 on a Calgary host (R12).
    ts = dt.datetime(2026, 11, 20, 18, 30, tzinfo=dt.timezone.utc).timestamp()
    _groups(world, 5)
    kr().scan(path=world.path, now=ts)
    rec = Recorder()
    assert kr().run_digest(rec, path=world.path, now=ts + 60) is True
    assert rec.calls[0][0].splitlines()[1] == "Nhóm cũ nhất chờ từ 21/11."            # spec 8.2 line 2


def test_group_line_format_and_no_house_number_or_phone(world):
    _groups(world, 6)
    kr().scan(path=world.path, now=T0)
    rec = Recorder()
    assert kr().run_digest(rec, path=world.path, now=T0 + 60) is True
    text = rec.calls[0][0]
    lines = text.splitlines()
    assert lines[0] == "Danh mục: 6 nhóm tin cần chấm cùng căn hay khác căn (6 cặp)."
    assert lines[2] == "", lines                                                           # spec 8.2 blank line
    # spec 8.2: "{i}. {bên} ↔ {bên} · {lý do}", bên = "{price_text} · {n}PN · {m²}m² · {quận}", oldest first then id
    assert lines[3] == "1. 12tr · 2PN · 65m² · Hải Châu ↔ 11,5tr · 2PN · 65m² · Sơn Trà · chung 1 ảnh; lệch quận"
    assert sum(1 for line in lines if line[:2] in {"1.", "2.", "3.", "4.", "5.", "6."}) == 5   # at most 5 groups
    assert lines[-1] == "… và 1 nhóm nữa"
    for secret in [POST_PHONE, "12 Bach Dang", "45 Bach", "Bach Dang", "Secret Tower", *PHONES.values(),
                   *NAMES.values()]:
        assert secret not in text, secret


def test_no_admin_no_message(world, monkeypatch):
    from core import config
    monkeypatch.setattr(config, "ADMIN_TELEGRAM_ID", 0)
    _groups(world, 5)
    kr().scan(path=world.path, now=T0)
    assert kr().digest_due(path=world.path, now=T0 + 60) is None


def test_no_https_webapp_url_no_message(world, monkeypatch):
    # spec v2 8: the button is a web_app button, Telegram only opens https; no https WEBAPP_URL -> nothing is due.
    from core import config
    monkeypatch.setattr(config, "WEBAPP_URL", "http://localhost:8080")
    _groups(world, 5)
    kr().scan(path=world.path, now=T0)
    assert kr().digest_due(path=world.path, now=T0 + 60) is None
    monkeypatch.setattr(config, "WEBAPP_URL", "https://truenest.test/")
    due = kr().digest_due(path=world.path, now=T0 + 60)
    assert due is not None and due["url"] == start_url()                                         # trailing / dropped; V3CUT 27/11 prefix = WEBAPP_UI


def test_digest_does_not_need_the_bot_username(world, monkeypatch):
    # spec v2 8: the BOT_USERNAME condition of v1 is gone (the link is no longer t.me/<bot>).
    from core import config
    monkeypatch.setattr(config, "BOT_USERNAME", "")
    _groups(world, 5)
    kr().scan(path=world.path, now=T0)
    assert kr().digest_due(path=world.path, now=T0 + 60) is not None
