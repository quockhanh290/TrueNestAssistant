"""CREDPROBE 02/12: dead external credentials are found by a cheap probe every 30 minutes, not by a user.

HTTP is faked (`ops_signals_creds._http_get`), the clock is a number passed to the scan.
Anthropic 401/403 -> the existing `ai_broken` alert; Telegram getMe 401/404 and WhatsApp Graph 401/code 190
-> the new `cred_bad` alert; a kicked / verify Zalo bridge is announced again once an hour.
A missing setting, a timeout or a 5xx stays silent.
"""
import time

import pytest

T0 = 1_796_000_000.0
SECRETS = {"ANTHROPIC_API_KEY": "sk-ant-api03-PROBESECRET0123456789",
           "TELEGRAM_BOT_TOKEN": "111111:TGSECRET0123456789abcdef",
           "RENTER_BOT_TOKEN": "222222:RENTERSECRET0123456789abc",
           "WA_ACCESS_TOKEN": "EAAWASECRET0123456789", "WA_PHONE_NUMBER_ID": "1029384756"}
GRAPH_190 = '{"error":{"message":"Invalid OAuth access token.","type":"OAuthException","code":190}}'


class Net:
    """answers by URL part; records every call (url, headers)."""

    def __init__(self):
        self.answers = {}
        self.calls = []

    def __call__(self, url, headers=None, timeout=8):
        self.calls.append((url, dict(headers or {})))
        for part, answer in self.answers.items():
            if part in url:
                return answer
        return None, ""

    def count(self, part):
        return sum(1 for url, _ in self.calls if part in url)


@pytest.fixture
def world(tmp_path, monkeypatch):
    from account import ops_act, ops_signals_creds, ops_signals_system
    from ai import ai_budget, ai_health
    from db.core import connect
    path = str(tmp_path / "creds.db")
    clock = {"t": T0}
    for key in SECRETS:
        monkeypatch.delenv(key, raising=False)
    net = Net()
    monkeypatch.setattr(ops_signals_creds, "_http_get", net)
    monkeypatch.setattr(ai_health, "_db", lambda p=None: connect(p or path))
    monkeypatch.setattr(ai_health, "_now", lambda: clock["t"])
    monkeypatch.setattr(ai_budget, "reserve", lambda *a, **k: (1, "2026-11-29"))
    monkeypatch.setattr(ops_act, "MODULES", ("account.ops_signals_creds", "account.ops_signals_system"))
    monkeypatch.setattr(ops_signals_system, "READERS", (ops_signals_system.ai_broken,))
    ai_health._reset_for_tests()

    def scan(minutes):
        clock["t"] = T0 + minutes * 60
        sent = []
        ops_act.scan(now=clock["t"], path=path, send=lambda text, buttons: sent.append(text) or True)
        return sent

    def setenv(*names):
        for name in names:
            monkeypatch.setenv(name, SECRETS[name])

    yield {"scan": scan, "net": net, "setenv": setenv, "path": path, "clock": clock, "mp": monkeypatch}
    ai_health._reset_for_tests()


def _hhmm():
    return time.strftime("%H:%M", time.gmtime(T0 + 7 * 3600))


# --------------------------------------------------------------------------- Anthropic
def test_wrong_anthropic_key_alerts_once_within_ten_minutes_repeats_hourly_and_ends_when_fixed(world):
    world["setenv"]("ANTHROPIC_API_KEY")
    net = world["net"]
    net.answers["api.anthropic.com"] = (401, '{"error":{"type":"authentication_error"}}')
    first = world["scan"](0)                                     # the very first scan already finds it
    assert first == [f"⚠️ AI hỏng: khoá Anthropic bị từ chối (401) từ {_hhmm()}. "
                     "Bot đang đọc tin bằng luật. Chạy deploy/vps/set-ai-key.ps1 để đặt khoá mới."]
    url, headers = net.calls[0]
    assert url == "https://api.anthropic.com/v1/models?limit=1"
    assert headers == {"x-api-key": SECRETS["ANTHROPIC_API_KEY"], "anthropic-version": "2023-06-01"}
    assert world["scan"](5) == [] and world["scan"](10) == [] and world["scan"](29) == []
    assert net.count("anthropic") == 1                           # one probe per 30 minutes, kept in the DB
    assert world["scan"](30) == [] and net.count("anthropic") == 2
    assert world["scan"](59) == []
    again = world["scan"](61)                                    # an hour after the first failure: once more
    assert len(again) == 1 and "khoá Anthropic bị từ chối" in again[0]
    assert world["scan"](66) == []

    net.answers["api.anthropic.com"] = (200, '{"data":[]}')      # key fixed
    world["scan"](91)                                            # next probe (30 min after the last one)
    assert world["scan"](96) == [] and world["scan"](125) == []


def test_403_from_the_probe_is_a_key_problem(world):
    world["setenv"]("ANTHROPIC_API_KEY")
    world["net"].answers["api.anthropic.com"] = (403, "{}")
    sent = world["scan"](0)
    assert len(sent) == 1 and "(403)" in sent[0]


@pytest.mark.parametrize("answer", [(None, ""), (500, "{}"), (529, "{}"), (429, "{}")])
def test_anthropic_timeout_5xx_and_429_stay_silent(world, answer):
    world["setenv"]("ANTHROPIC_API_KEY")
    world["net"].answers["api.anthropic.com"] = answer
    assert world["scan"](0) == [] and world["scan"](31) == [] and world["scan"](62) == []


def test_no_anthropic_key_means_no_call_and_no_message(world):
    assert world["scan"](0) == [] and world["scan"](40) == []
    assert world["net"].calls == []


# --------------------------------------------------------------------------- Telegram
def test_wrong_telegram_token_alerts_repeats_hourly_and_reports_the_recovery(world):
    world["setenv"]("TELEGRAM_BOT_TOKEN", "RENTER_BOT_TOKEN")
    net = world["net"]
    net.answers["bot111111"] = (401, '{"ok":false}')
    net.answers["bot222222"] = (200, '{"ok":true}')
    sent = world["scan"](0)
    assert sent == [f"⚠️ Token bot Telegram (môi giới) bị từ chối (401) từ {_hhmm()}. "
                    "Bot này không nhận và không gửi được tin. "
                    "Nên làm: lấy token mới ở BotFather, cập nhật tệp môi trường rồi khởi động lại bot."]
    assert net.calls[0][0] == "https://api.telegram.org/bot111111:TGSECRET0123456789abcdef/getMe"
    assert world["scan"](5) == [] and world["scan"](35) == []
    assert len(world["scan"](61)) == 1                            # hourly repeat
    net.answers["bot111111"] = (200, '{"ok":true}')
    back = world["scan"](95)
    assert back == ["✅ Token bot Telegram (môi giới) dùng lại được."]
    assert world["scan"](100) == []


def test_telegram_404_malformed_token_counts_and_renter_has_its_own_label(world):
    world["setenv"]("RENTER_BOT_TOKEN")
    world["net"].answers["bot222222"] = (404, "{}")
    sent = world["scan"](0)
    assert len(sent) == 1 and "bot Telegram (khách)" in sent[0] and "(404)" in sent[0]


# --------------------------------------------------------------------------- WhatsApp
def test_wrong_whatsapp_token_alerts(world):
    world["setenv"]("WA_ACCESS_TOKEN", "WA_PHONE_NUMBER_ID")
    net = world["net"]
    net.answers["graph.facebook.com"] = (400, GRAPH_190)
    sent = world["scan"](0)
    assert sent == [f"⚠️ Token WhatsApp bị từ chối (400) từ {_hhmm()}. "
                    "Cầu WhatsApp không nhận và không gửi được tin. "
                    "Nên làm: tạo token vĩnh viễn mới ở Meta rồi chạy deploy/vps/set-wa-keys.ps1."]
    url, headers = net.calls[0]
    assert url == "https://graph.facebook.com/v22.0/1029384756?fields=id"
    assert headers == {"Authorization": "Bearer " + SECRETS["WA_ACCESS_TOKEN"]}
    net.answers["graph.facebook.com"] = (200, '{"id":"1029384756"}')
    assert world["scan"](31) == ["✅ Token WhatsApp dùng lại được."]


def test_whatsapp_401_counts_but_other_graph_errors_do_not(world):
    world["setenv"]("WA_ACCESS_TOKEN", "WA_PHONE_NUMBER_ID")
    net = world["net"]
    net.answers["graph.facebook.com"] = (400, '{"error":{"code":100,"message":"Unsupported get request"}}')
    assert world["scan"](0) == []
    net.answers["graph.facebook.com"] = (500, "{}")
    assert world["scan"](31) == []
    net.answers["graph.facebook.com"] = (401, "{}")
    assert len(world["scan"](62)) == 1


def test_whatsapp_needs_both_settings(world):
    world["setenv"]("WA_ACCESS_TOKEN")
    assert world["scan"](0) == [] and world["net"].calls == []


def test_telegram_timeout_stays_silent(world):
    world["setenv"]("TELEGRAM_BOT_TOKEN")
    world["net"].answers["api.telegram.org"] = (None, "")
    assert world["scan"](0) == [] and world["scan"](31) == []


def test_messages_and_logs_never_carry_a_secret(world, caplog):
    world["setenv"](*SECRETS)
    for part in ("anthropic", "bot111111", "bot222222", "graph.facebook"):
        world["net"].answers[part] = (401, "{}")
    with caplog.at_level("DEBUG"):
        sent = world["scan"](0)
    assert len(sent) == 4
    blob = "\n".join(sent) + caplog.text
    for value in SECRETS.values():
        assert value not in blob


def test_ops_act_lists_the_probe_module_before_the_ai_reader():
    from account import ops_act
    assert ops_act.MODULES.index("account.ops_signals_creds") < ops_act.MODULES.index("account.ops_signals_system")


def test_the_new_signal_belongs_to_the_system_topic():
    from tgkit import ops_topics
    assert ops_topics.topic_for_signal("cred_bad", resolved=True) == ops_topics.HE_THONG


# --------------------------------------------------------------------------- Zalo bridge (existing signal, hourly repeat)
@pytest.mark.parametrize("state", ["kicked", "verify"])
def test_zalo_kicked_or_verify_is_reported_and_repeated_hourly(monkeypatch, state):
    from account import ops_signals_bridge as bridge
    since = int(T0)
    monkeypatch.setattr(bridge, "_zalo_measurement",
                        lambda: ("staging", {}, {"state": state, "since": since, "code": 3000, "tag": None}))
    eleven = bridge.bridge_session(T0 + 11 * 60)
    assert len(eleven) == 1 and eleven[0]["signal"] == "bridge_session"
    assert eleven[0]["key"] == f"bridge_session:zalo:{state}:{since}"          # hour 0 keeps the old key
    assert bridge.bridge_session(T0 + 59 * 60)[0]["key"] == eleven[0]["key"]
    assert bridge.bridge_session(T0 + 61 * 60)[0]["key"] == f"bridge_session:zalo:{state}:{since}:1"
    assert bridge.bridge_session(T0 + 125 * 60)[0]["key"].endswith(":2")


def test_zalo_connected_raises_nothing(monkeypatch):
    from account import ops_signals_bridge as bridge
    monkeypatch.setattr(bridge, "_zalo_measurement",
                        lambda: ("staging", {}, {"state": "connected", "since": int(T0), "code": None, "tag": None}))
    assert bridge.bridge_session(T0 + 3600) == []


def test_zalo_lost_is_not_repeated(monkeypatch):
    from account import ops_signals_bridge as bridge
    monkeypatch.setattr(bridge, "_zalo_measurement",
                        lambda: ("staging", {}, {"state": "lost", "since": int(T0), "code": None, "tag": "x"}))
    assert bridge.bridge_session(T0 + 7200)[0]["key"] == f"bridge_session:zalo:lost:{int(T0)}"
