"""OPSACT turn 4, spec-4 sections 1-3: when each security / reliability signal fires, and when it does not.

RED on main (reason): account/ops_signals_system.py does not exist, so no reader answers and no alert is raised.
"""
import pytest

from opsact_r4_harness import (DAY, FULL_IP, FULL_IP6, HOUR, KNOWN_FP, KNOWN_FP2, LABELS, ODD_FP, SIGNALS, need4,
                               paragraphs, r4, vn)  # noqa: F401


def count(r4, signal):
    r4.w.scan()
    return len(r4.w.alerts(signal))


# ------------------------------------------------------------------ every signal: four parts, buttons, one alert

@pytest.mark.parametrize("signal", SIGNALS)
def test_each_signal_raises_one_alert_with_four_parts_and_its_buttons(r4, signal):
    aid, text, buttons = r4.ready(signal)
    parts = paragraphs(text.removeprefix("[Bản thử] "))
    assert len(parts) == 3, parts
    assert parts[1].startswith("Nếu bỏ mặc: ") and parts[2].startswith("Nên làm: "), parts
    assert buttons == LABELS[signal] + [("Bỏ qua", "dismiss")]


@pytest.mark.parametrize("signal", SIGNALS)
def test_no_repeat_while_the_condition_stays_true(r4, signal):
    r4.ready(signal)
    sent = len(r4.w.sink.delivered)
    for _ in range(3):
        r4.w.after(60)
        r4.w.scan()
    assert len(r4.w.alerts(signal)) == 1
    assert len(r4.w.sink.delivered) == sent


@pytest.mark.parametrize("signal", SIGNALS)
def test_nothing_on_a_quiet_host(r4, signal):
    need4()
    r4.heartbeat("broker", 10)
    r4.heartbeat("renter", 10)
    r4.access(40, 120)
    r4.login_key(fp=KNOWN_FP)
    assert count(r4, signal) == 0


# ------------------------------------------------------------------ S12a SSH login

def test_s12a_a_known_key_is_silent_whatever_the_ip(r4):
    need4()
    for i, fp in enumerate((KNOWN_FP, KNOWN_FP2, KNOWN_FP, KNOWN_FP2)):
        r4.login_key(fp=fp, ip=f"192.0.2.{10 + i}", ago=100 + i)
    assert count(r4, "ssh_login") == 0


def test_s12a_an_unknown_key_from_a_usual_ip_is_reported(r4):
    need4()
    r4.login_key(fp=KNOWN_FP, ip="192.0.2.10", ago=300)
    r4.login_key(fp=ODD_FP, ip="192.0.2.10", ago=60)
    aid, text, _ = r4.raised("ssh_login")
    assert "khoá lạ SHA256:OddStran" in text and "lúc 00:29" in text


def test_s12a_a_password_login_is_reported(r4):
    need4()
    r4.login_password(user="root", ago=120)
    aid, text, _ = r4.raised("ssh_login")
    assert paragraphs(text.removeprefix("[Bản thử] "))[0] == "🔐 Có đăng nhập root bằng mật khẩu lúc 00:28."


def test_s12a_same_odd_key_many_times_a_day_is_one_alert_next_day_is_new(r4):
    need4()
    for ago in (1500, 900, 60):     # all on 22/11 VN (NOW is 00:30)
        r4.login_key(ago=ago)
    assert count(r4, "ssh_login") == 1
    r4.w.at(vn(23, 9, 0))
    r4.login_key(ago=60)
    assert count(r4, "ssh_login") == 2


def test_s12a_a_failed_probe_is_not_a_login(r4):
    need4()
    r4.probes(50, ago=60)
    assert count(r4, "ssh_login") == 0


def test_s12a_an_old_login_is_out_of_the_window(r4):
    need4()
    r4.login_key(ago=25 * HOUR)
    assert count(r4, "ssh_login") == 0


def test_s12a_goes_stale_after_24_hours(r4):
    aid, _, _ = r4.ready("ssh_login")
    r4.w.after(24 * HOUR + 120)
    r4.w.scan()
    assert r4.w.alert(aid)["status"] == "stale"


def test_s12a_journal_unreadable_is_not_stale_and_not_an_alert(r4):
    aid, _, _ = r4.ready("ssh_login")
    r4.sys.journal_rc = 1
    r4.w.after(300)
    r4.w.scan()
    assert r4.w.alert(aid)["status"] == "open"
    r4.login_key(fp="SHA256:AnotherOddKeyDDDDDDDDDDDDDDDDDDDDDDDDDDDDDDD", ago=10)
    r4.w.scan()
    assert len(r4.w.alerts("ssh_login")) == 1


def test_s12a_journal_is_asked_with_an_argument_list_for_the_ssh_unit(r4):
    r4.ready("ssh_login")
    asked = [c for c in r4.sys.calls if c[0].endswith("journalctl")]
    assert asked, "the reader must read journalctl"
    for argv in asked:
        assert "-u" in argv and argv[argv.index("-u") + 1] in ("ssh", "ssh.service")


@pytest.mark.parametrize("ip", [FULL_IP, FULL_IP6])
def test_s12a_the_full_ip_is_never_stored_or_shown(r4, ip):
    need4()
    r4.login_key(ip=ip)
    aid, text, buttons = r4.raised("ssh_login")
    shown = r4.w.act(aid, "ssh_view")
    r4.w.act(aid, "mine")
    blob = r4.everything() + shown["text"]
    assert ip not in blob
    assert "203.0.113.x" in shown["text"] or ip == FULL_IP6


# ------------------------------------------------------------------ S12b SSH still takes passwords

def test_s12b_reports_the_probe_count_of_24_hours(r4):
    need4()
    r4.password_on()
    r4.probes(12, ago=600)
    r4.probes(30, ago=25 * HOUR)
    _, text, _ = r4.raised("ssh_password")
    assert paragraphs(text.removeprefix("[Bản thử] "))[0] == "🔓 SSH còn nhận mật khẩu, 12 lần dò trong 24 giờ."


@pytest.mark.parametrize("config,fires", [
    ("PasswordAuthentication no\n", False),
    ("PasswordAuthentication yes\n", True),
    ("", True),                                                       # OpenSSH default is yes
    ("passwordauthentication NO\n", False),
    ("PasswordAuthentication no\nPasswordAuthentication yes\n", False),   # the first value wins
    ("Include {d}/*.conf\nPasswordAuthentication no\n", True),        # the include comes first and says yes
])
def test_s12b_reads_the_effective_sshd_setting(r4, tmp_path, config, fires):
    need4()
    d = tmp_path / "sshd_config.d"
    d.mkdir()
    (d / "50-cloud-init.conf").write_text("PasswordAuthentication yes\n", encoding="utf-8")
    r4.sshd.write_text(config.replace("{d}", str(d).replace("\\", "/")), encoding="utf-8")
    assert count(r4, "ssh_password") == (1 if fires else 0)


def test_s12b_at_most_once_a_week(r4):
    need4()
    r4.password_on()
    r4.w.at(vn(23, 9, 0))                 # Monday: ISO week 48 starts
    assert count(r4, "ssh_password") == 1
    for t in (vn(24, 9, 0), vn(26, 21, 0), vn(29, 23, 50)):
        r4.w.at(t)
        r4.w.scan()
    assert len(r4.w.alerts("ssh_password")) == 1
    r4.w.at(vn(30, 0, 10))                # Monday again: week 49
    assert count(r4, "ssh_password") == 2


def test_s12b_dismissed_is_not_asked_again_the_same_week(r4):
    aid, _, _ = r4.ready("ssh_password")
    assert r4.w.act(aid, "dismiss")["kind"] == "dismissed"
    r4.w.after(5 * HOUR)
    r4.w.scan()
    assert len(r4.w.alerts("ssh_password")) == 1


def test_s12b_stale_when_password_login_is_off(r4):
    aid, _, _ = r4.ready("ssh_password")
    r4.password_on(False)
    r4.w.after(300)
    r4.w.scan()
    assert r4.w.alert(aid)["status"] == "stale"


def test_s12b_unreadable_config_is_not_stale(r4):
    aid, _, _ = r4.ready("ssh_password")
    r4.sshd.unlink()
    r4.w.after(300)
    r4.w.scan()
    assert r4.w.alert(aid)["status"] == "open"


# ------------------------------------------------------------------ host-wide signals run in one env only

@pytest.mark.parametrize("signal", ["ssh_login", "ssh_password", "restore_fail"])
def test_host_signals_only_in_the_host_env(r4, signal):
    need4()
    r4.seed(signal)
    r4.mp.setenv("OPS_HOST_ENV", "prod")
    assert count(r4, signal) == 0
    r4.mp.delenv("OPS_HOST_ENV")          # default is prod: staging still silent
    assert count(r4, signal) == 0
    r4.mp.setenv("OPS_HOST_ENV", "staging")
    assert count(r4, signal) == 1


# ------------------------------------------------------------------ S13 WEBAPP_DEV

def test_s13_env_flag_fires_and_names_the_env(r4):
    aid, text, _ = r4.ready("webapp_dev")
    assert paragraphs(text.removeprefix("[Bản thử] "))[0] == "🧪 Chế độ demo đang bị bật ở staging."


def test_s13_the_ignored_warning_in_the_log_fires(r4):
    need4()
    r4.raw("WARNING webapp [4242] WEBAPP_DEV=1 bi bo qua tren VPS: che do demo khong bao gio bat o day", ago=HOUR)
    assert count(r4, "webapp_dev") == 1


@pytest.mark.parametrize("value", ["0", "", "true", "yes"])
def test_s13_other_values_do_not_fire(r4, value):
    need4()
    r4.mp.setenv("WEBAPP_DEV", value)
    assert count(r4, "webapp_dev") == 0


def test_s13_stale_once_set_back(r4):
    aid, _, _ = r4.ready("webapp_dev")
    r4.mp.setenv("WEBAPP_DEV", "0")
    r4.w.after(300)
    r4.w.scan()
    assert r4.w.alert(aid)["status"] == "stale"
