"""OPSACT turn 4, spec-4 sections 1-3 (reliability half): S15 stuck messages, S16 slow web, S17 5xx, S18 restore
test, S19b silent service. Split from test_opsact_r4_signals.py to keep each file under 30 s.

RED on main (reason): account/ops_signals_system.py does not exist, so no reader answers and no alert is raised.
"""
import pytest

from opsact_r4_harness import (DAY, FULL_IP, FULL_IP6, HOUR, KNOWN_FP, KNOWN_FP2, LABELS, ODD_FP, SIGNALS, need4,
                               paragraphs, r4, vn)  # noqa: F401


def count(r4, signal):
    r4.w.scan()
    return len(r4.w.alerts(signal))


# ------------------------------------------------------------------ S15 stuck messages

def test_s15_an_outbox_row_older_than_10_minutes_fires(r4):
    need4()
    r4.outbox(age=11 * 60)
    _, text, _ = r4.raised("queue_stuck")
    first = paragraphs(text.removeprefix("[Bản thử] "))[0]
    assert first.startswith("📮 1 tin kẹt, cũ nhất 11 phút ("), first


def test_s15_under_10_minutes_is_not_stuck(r4):
    need4()
    r4.outbox(age=9 * 60)
    assert count(r4, "queue_stuck") == 0


def test_s15_counts_every_queue_and_names_the_oldest(r4):
    need4()
    r4.outbox(age=12 * 60)
    r4.outbox(age=20 * 60)
    r4.table("send_queue")
    r4.w.sql("INSERT INTO send_queue(kind,request_id,broker_id,payload,status,attempts,next_try_at) "
             "VALUES ('x','rq1',?,'{}','queued',0,?)", (100, r4.w.t - 30 * 60))
    _, text, _ = r4.raised("queue_stuck")
    first = paragraphs(text.removeprefix("[Bản thử] "))[0]
    assert first.startswith("📮 3 tin kẹt, cũ nhất 30 phút ("), first


def test_s15_failed_and_scheduled_rows_are_not_stuck(r4):
    need4()
    r4.table("send_queue")
    r4.table("renter_message_queue")
    r4.w.sql("INSERT INTO send_queue(kind,request_id,broker_id,payload,status,attempts,next_try_at) "
             "VALUES ('x','rq2',?,'{}','failed',5,?)", (100, r4.w.t - 5 * HOUR))
    r4.w.sql("INSERT INTO renter_message_queue(id,renter_telegram_id,request_id,kind,payload,created_at,sent_at,"
             "next_try_at) VALUES ('m1',1,'rq',' x','{}',?,NULL,?)", (r4.w.t - 5 * HOUR, r4.w.t + HOUR))
    r4.w.sql("INSERT INTO renter_message_queue(id,renter_telegram_id,request_id,kind,payload,created_at,sent_at,"
             "next_try_at,failed_at) VALUES ('m2',1,'rq','x','{}',?,NULL,0,?)", (r4.w.t - 5 * HOUR, r4.w.t - HOUR))
    assert count(r4, "queue_stuck") == 0


def test_s15_a_renter_message_with_no_retry_time_counts_from_created_at(r4):
    need4()
    r4.table("renter_message_queue")
    r4.w.sql("INSERT INTO renter_message_queue(id,renter_telegram_id,request_id,kind,payload,created_at,sent_at,"
             "next_try_at) VALUES ('m3',1,'rq','x','{}',?,NULL,0)", (r4.w.t - 15 * 60,))
    assert count(r4, "queue_stuck") == 1


def test_s15_stale_once_sent(r4):
    need4()
    nid = r4.outbox()
    aid, _, _ = r4.raised("queue_stuck")
    r4.w.sql("UPDATE outbox_notifications SET sent_at=? WHERE id=?", (r4.w.t, nid))
    r4.w.after(60)
    r4.w.scan()
    assert r4.w.alert(aid)["status"] == "stale"


# ------------------------------------------------------------------ S16 slow web

def test_s16_slow_p95_on_enough_requests_fires_with_the_number(r4):
    aid, text, _ = r4.ready("web_slow")
    assert paragraphs(text.removeprefix("[Bản thử] "))[0] == "🐢 Web chậm: p95 3.500 ms trên 20 yêu cầu."


def test_s16_under_20_requests_is_not_enough(r4):
    need4()
    r4.access(19, 9000)
    assert count(r4, "web_slow") == 0


def test_s16_p95_at_or_under_3_seconds_is_fine(r4):
    need4()
    r4.access(40, 3000)
    r4.access(1, 9000)                 # 41 requests: one slow outlier is under the 95th percentile
    assert count(r4, "web_slow") == 0


def test_s16_lines_that_do_not_match_the_access_pattern_are_not_counted(r4):
    need4()
    r4.access(19, 9000)
    r4.access(10, 9000, level="WARNING")
    r4.access(10, 9000, logger="webapp.api")
    r4.raw("INFO webapp.access [4242] GET /api/x - 9000ms",
           "WARNING webapp.access [4242] 127.0.0.1 - code 400, message Bad request 9000ms",
           "Traceback (most recent call last): GET /x 200 9000ms",
           "  File \"webapp/server.py\", line 1, in x 9000ms")
    r4.access(30, 9000, ago=11 * 60)   # matching but older than 10 minutes
    assert count(r4, "web_slow") == 0


def test_s16_noise_does_not_dilute_the_count(r4):
    need4()
    r4.access(20, 3500)
    r4.access(200, 5, logger="webapp.api")
    r4.access(200, 5, ago=20 * 60)
    _, text, _ = r4.raised("web_slow")
    assert "trên 20 yêu cầu" in text


def test_s16_stale_when_the_window_is_quiet_again(r4):
    aid, _, _ = r4.ready("web_slow")
    r4.w.after(11 * 60)
    r4.access(30, 80)
    r4.w.scan()
    assert r4.w.alert(aid)["status"] == "stale"


def test_s16_missing_log_is_a_read_error_not_stale(r4):
    aid, _, _ = r4.ready("web_slow")
    r4.webapp.unlink()
    r4.w.after(11 * 60)
    r4.w.scan()
    assert r4.w.alert(aid)["status"] == "open"


# ------------------------------------------------------------------ S17 5xx

def test_s17_five_server_errors_in_10_minutes_fire(r4):
    need4()
    r4.access(2, 9, code=500)
    r4.access(2, 9, code=502)
    r4.access(1, 9, code=503)
    _, text, _ = r4.raised("web_5xx")
    assert paragraphs(text.removeprefix("[Bản thử] "))[0] == "💥 Web trả 5 lỗi 5xx trong 10 phút."


def test_s17_four_is_under_the_threshold(r4):
    need4()
    r4.access(4, 9, code=500)
    r4.access(50, 9, code=404)
    assert count(r4, "web_5xx") == 0


def test_s17_head_501_probes_are_dropped(r4):
    need4()
    r4.access(10, 0, code=501, method="HEAD", path="/")
    r4.access(4, 9, code=500)
    assert count(r4, "web_5xx") == 0


def test_s17_old_errors_are_out_of_the_window(r4):
    need4()
    r4.access(20, 9, code=500, ago=15 * 60)
    assert count(r4, "web_5xx") == 0


# ------------------------------------------------------------------ S18 restore test

def test_s18_a_failed_restore_fires_with_its_time(r4):
    need4()
    r4.marker("unit:truenest-restore-test.service", age=2 * HOUR)
    _, text, _ = r4.raised("restore_fail")
    assert paragraphs(text.removeprefix("[Bản thử] "))[0] == "💾 Thử khôi phục trượt lúc 22:30 21/11."


def test_s18_overdue_only_when_the_timer_is_on(r4):
    need4()
    (r4.logs / "restore_r2.last_ok").write_text("2026-10-01\nkey\n", encoding="utf-8")
    assert count(r4, "restore_fail") == 0             # timer disabled: the source is off, nothing to say
    r4.sys.timer = "enabled"
    assert count(r4, "restore_fail") == 1


def test_s18_a_recent_pass_is_not_overdue(r4):
    need4()
    r4.sys.timer = "enabled"
    (r4.logs / "restore_r2.last_ok").write_text("2026-11-01\nkey\n", encoding="utf-8")
    assert count(r4, "restore_fail") == 0


def test_s18_stale_when_the_marker_is_resolved(r4):
    aid, _, _ = r4.ready("restore_fail")
    from tgkit import admin_notify
    admin_notify._marker("unit:truenest-restore-test.service").unlink()
    r4.w.after(300)
    r4.w.scan()
    assert r4.w.alert(aid)["status"] == "stale"


# ------------------------------------------------------------------ S19b silent service

def test_s19b_a_silent_bot_fires_with_minutes_and_env(r4):
    aid, text, _ = r4.ready("service_silent")
    assert paragraphs(text.removeprefix("[Bản thử] "))[0] == "🔇 Bot môi giới im 9 phút ở staging."


def test_s19b_four_minutes_is_not_silent(r4):
    need4()
    r4.heartbeat("broker", 4 * 60)
    r4.heartbeat("renter", 4 * 60)
    assert count(r4, "service_silent") == 0


def test_s19b_web_down_marker_fires(r4):
    need4()
    r4.heartbeat("broker", 10)
    r4.heartbeat("renter", 10)
    r4.marker("web-down:staging", age=6 * 60)
    _, text, _ = r4.raised("service_silent")
    assert paragraphs(text.removeprefix("[Bản thử] "))[0].startswith("🔇 Web im ")


def test_s19b_another_envs_web_marker_is_not_ours(r4):
    need4()
    r4.heartbeat("broker", 10)
    r4.heartbeat("renter", 10)
    r4.marker("web-down:prod", age=6 * 60)
    assert count(r4, "service_silent") == 0


def test_s19b_stale_when_the_bot_talks_again_and_a_new_silence_is_a_new_alert(r4):
    aid, _, _ = r4.ready("service_silent")
    r4.heartbeat("broker", 5)
    r4.w.after(60)
    r4.w.scan()
    assert r4.w.alert(aid)["status"] == "stale"
    r4.w.after(HOUR)
    r4.heartbeat("broker", 8 * 60)
    r4.heartbeat("renter", 10)
    r4.w.scan()
    assert len(r4.w.alerts("service_silent")) == 2


def test_s19b_no_heartbeat_file_is_unknown_not_silent(r4):
    need4()
    assert count(r4, "service_silent") == 0


# ------------------------------------------------------------------ one failing reader

def test_one_failing_system_reader_does_not_stop_the_others(r4, monkeypatch):
    mod = need4()
    r4.seed("webapp_dev")
    r4.seed("service_silent")
    boom = [rd for rd in mod.READERS if rd.__name__ == "web_slow"]
    assert boom, "READERS must hold a reader named web_slow"

    def broken(now, path=None):
        raise RuntimeError("boom")
    broken.__name__ = "web_slow"
    monkeypatch.setattr(mod, "READERS", tuple(broken if rd.__name__ == "web_slow" else rd for rd in mod.READERS))
    r4.w.scan()
    assert len(r4.w.alerts("webapp_dev")) == 1 and len(r4.w.alerts("service_silent")) == 1
