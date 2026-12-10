"""STAGING-DOMAIN 03/12/2026: staging.truenest.vn qua đường hầm Cloudflare có tên thay quick tunnel."""
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from tgkit import admin_notify, public_health

VPS = Path(__file__).resolve().parent.parent / "deploy" / "vps"
DOMAIN_URL = "https://staging.truenest.vn"


def _directives(path):
    out = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith(("#", "[")) and "=" in line:
            k, v = line.split("=", 1)
            out.setdefault(k, []).append(v)
    return out


# ------------------------------------------------------------------ unit hầm có tên
def test_named_tunnel_unit_runs_token_file_as_truenest_and_restarts():
    d = _directives(VPS / "truenest-tunnel-named-staging.service")
    exec_start = d["ExecStart"][0]
    assert exec_start.startswith("/opt/truenest/bin/cloudflared tunnel ")
    assert "run --token-file /etc/truenest/cloudflared-staging.token" in exec_start
    assert "--token " not in exec_start, "token không được nằm trên dòng lệnh (lộ qua ps)"
    assert "--metrics 127.0.0.1:20251" in exec_start, "khác cổng 20250 của quick tunnel"
    assert d["User"] == ["truenest"] and d["Restart"] == ["always"]
    assert d["Slice"] == ["truenest-tunnel-a.slice"]   # TUNNELWATCH vong 3: tunnel co nhom bo nho rieng (A), khong chung voi staging
    assert d["ConditionPathExists"] == ["/etc/truenest/cloudflared-staging.token"]
    assert d["WantedBy"] == ["multi-user.target"]


def test_registry_still_has_no_tunnel_unit():
    text = (VPS / "registry.toml").read_text(encoding="utf-8")
    assert "tunnel" not in text, "deploy không được restart đường hầm"


# ------------------------------------------------------------------ watcher root được cài tự động, ngoài thư mục truenest
SYNC_DST = "/usr/local/sbin/truenest-tunnel-staging-sync"


def test_install_sh_installs_root_watcher_outside_truenest_bin():
    text = (VPS / "install.sh").read_text(encoding="utf-8")
    assert f'run install -o root -g root -m 0755 "$SRC/tunnel_staging_sync.sh" {SYNC_DST}' in text
    step2 = text[text.index('echo "== 2. script"'):text.index('echo "== 3.')]
    assert "tunnel_staging_sync.sh" not in step2.split("\n")[1], "không cài vào /opt/truenest/bin (truenest ghi được)"


def test_sync_unit_runs_root_owned_copy():
    d = _directives(VPS / "truenest-tunnel-staging-sync.service")
    assert d["ExecStart"] == [SYNC_DST]
    assert "User" not in d  # chạy bằng root nên file phải root:root


def test_deploy_staging_reinstalls_when_root_scripts_drift():
    text = (VPS / "deploy-staging.ps1").read_text(encoding="utf-8")
    block = text[text.index("Unit/registry tren VPS"):text.index("install.sh --force-registry")]
    assert "tunnel_staging_sync.sh:truenest-tunnel-staging-sync" in block
    assert "disk_guard.sh:truenest-disk-guard" in block
    assert "/usr/local/sbin/" in block


# ------------------------------------------------------------------ script chuyển
def _cutover():
    return (VPS / "staging_domain_cutover.sh").read_text(encoding="utf-8")


def test_cutover_apply_stops_quick_watcher_before_writing_webapp_url():
    text = _cutover()
    apply = text[text.index("# --apply\n"):]
    i_sync = apply.index('systemctl disable --now "$SYNC"')
    i_sed = apply.index('sed -i -E "s#^WEBAPP_URL=.*#WEBAPP_URL=$NEW#"')
    i_check = apply.index("check ||")
    i_backup = apply.index('.bak-domain-')
    assert i_check < i_sync < i_backup < i_sed, "kiểm trước → tắt watcher → sao lưu → ghi"
    i_quick_off = apply.index('systemctl disable --now "$QUICK" "$WAQ"')
    i_menu = apply.index('bots menu "$NEW"')
    assert i_menu < i_quick_off, "chỉ tắt quick tunnel sau khi Menu 2 bot đã trỏ tên miền"
    assert "rollback; flock -u 8; exit 1" in apply, "hỏng thì tự lùi"


def test_cutover_default_mode_is_read_only_check():
    text = _cutover()
    assert re.search(r"^MODE=check;", text, re.M)
    check_body = text[text.index("check() {"):text.index("rollback() {")]
    for verb in ("sed -i", "systemctl enable", "systemctl disable", "restart_apps", "cp -p"):
        assert verb not in check_body


def test_cutover_never_prints_tokens():
    text = _cutover()
    assert "print(tok" not in text and "echo \"$tok" not in text
    assert "getMe" in text and "has_main_web_app" in text, "kiểm Main Mini App của BotFather"


def test_quick_sync_never_overwrites_fixed_domain():
    text = (VPS / "tunnel_staging_sync.sh").read_text(encoding="utf-8")
    loop = text[text.index("while true; do"):]
    i_guard = loop.index("trycloudflare")
    i_apply = loop.index('apply "$new"')
    assert i_guard < i_apply and "continue" in loop[i_guard:i_apply]


def test_tunnel_fix_restarts_named_tunnel_without_touching_url_on_domain():
    text = (VPS / "staging_tunnel_fix.sh").read_text(encoding="utf-8")
    i_named = text.index("truenest-tunnel-named-staging.service")
    i_sed = text.index("sed -i")
    assert i_named < i_sed
    named_block = text[i_named:text.index("\nfi\n", i_named)]
    assert "sed -i" not in named_block and "exit" in named_block


@pytest.mark.skipif(not shutil.which("bash"), reason="cần bash")
@pytest.mark.parametrize("name", ["staging_domain_cutover.sh", "tunnel_staging_sync.sh", "staging_tunnel_fix.sh"])
def test_shell_scripts_parse(name):
    src = (VPS / name).read_bytes()
    assert b"\r" not in src, "script bash phải xuống dòng LF"
    r = subprocess.run(["bash", "-n"], input=src, capture_output=True, timeout=60)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")


# ------------------------------------------------------------------ set-tunnel-token.ps1
def test_set_token_sends_token_via_stdin_only():
    text = (VPS / "set-tunnel-token.ps1").read_text(encoding="utf-8")
    assert "Read-Host -AsSecureString" in text
    assert '"$token`n" | ssh' in text
    runner = text[text.index("$runner ="):].splitlines()[0]
    assert "$token" not in runner
    assert not re.search(r"Write-Host[^\n]*\$token", text)
    assert "chmod 640" in text and "chown root:truenest" in text


# ------------------------------------------------------------------ public_health câu báo
@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("OPS_ALERT_DIR", str(tmp_path / "alerts"))
    sent = []
    monkeypatch.setattr(admin_notify, "send_sync", lambda text, **kw: sent.append(text) or True)
    monkeypatch.setattr(admin_notify, "_http_status", lambda url, timeout=5: 502)
    return sent


def test_domain_outage_alert_says_address_is_kept(env):
    public_health.check("staging", DOMAIN_URL)
    public_health.check("staging", DOMAIN_URL)
    assert len(env) == 1
    msg = env[0]
    assert DOMAIN_URL in msg and "staging_tunnel_fix.sh" in msg
    assert "giữ nguyên" in msg and "ghi địa chỉ mới" not in msg


def test_quick_tunnel_outage_alert_keeps_old_wording(env):
    url = "https://abc-def.trycloudflare.com"
    public_health.check("staging", url)
    public_health.check("staging", url)
    assert "ghi địa chỉ mới vào WEBAPP_URL" in env[0]


@pytest.mark.parametrize("url,quick", [
    ("https://a-b.trycloudflare.com", True), ("https://a-b.trycloudflare.com/", True),
    (DOMAIN_URL, False), ("https://trycloudflare.com.evil.vn", False)])
def test_is_quick_tunnel(url, quick):
    assert public_health._is_quick_tunnel(url) is quick
