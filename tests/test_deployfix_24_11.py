"""ACCEPTANCE DEPLOYFIX (docs/design/deployfix-2026-11-24.md, D1-D4) — viết trước, Codex không sửa.

Đo 24/11 trên VPS: cầu Zalo/WA bị opsctl bỏ vì thiếu `name`, unit mới không được cài, đường hầm WA chết vì
quyền thư mục bridge/. Không chạm VPS, không mạng.
"""
import importlib
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
VPS = ROOT / "deploy" / "vps"
URL1 = "https://gentle-river-1234.trycloudflare.com"
BANNER = f"2026-11-24T04:44:40Z INF |  {URL1}                                    |"

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover
    tomllib = None


def _opsctl_parser() -> str:
    """Đúng đoạn Python mà opsctl dùng để đọc registry (không chép lại luật)."""
    text = (VPS / "opsctl").read_text(encoding="utf-8")
    start = text.index("<<'PYEOF'\n") + len("<<'PYEOF'\n")
    end = text.index("\nPYEOF", start)
    return text[start:end]


# ------------------------------------------------------------------ D1 registry có tên
@pytest.mark.skipif(tomllib is None, reason="tomllib needs Python 3.11")
def test_d1_every_registry_entry_passes_opsctl_parser():
    reg_path = VPS / "registry.toml"
    blocks = tomllib.loads(reg_path.read_text(encoding="utf-8")).get("service", [])
    assert len(blocks) >= 10
    r = subprocess.run([sys.executable, "-", str(reg_path)], input=_opsctl_parser(),
                       capture_output=True, text=True, timeout=30)
    assert r.returncode == 0, r.stderr
    assert "bo qua" not in r.stderr, r.stderr
    rows = [ln.split("\t") for ln in r.stdout.splitlines() if ln.strip()]
    assert len(rows) == len(blocks), (len(rows), len(blocks))
    by_unit = {row[2]: row for row in rows}
    assert by_unit["truenest-zalo@staging.service"][:2] == ["zalo-staging", "connector"]
    assert by_unit["truenest-wa@staging.service"][:2] == ["wa-staging", "connector"]


@pytest.mark.skipif(tomllib is None, reason="tomllib needs Python 3.11")
def test_d1_tunnel_is_not_in_registry():
    blocks = tomllib.loads((VPS / "registry.toml").read_text(encoding="utf-8")).get("service", [])
    assert not [b for b in blocks if "tunnel" in b.get("unit", "")], "deploy không được restart đường hầm"


# ------------------------------------------------------------------ D2 install.sh tạo thư mục cầu
@pytest.mark.parametrize("sub,mode", [("bridge", "0750"), ("bridge/zalo", "0700"), ("bridge/wa", "0700")])
def test_d2_install_creates_bridge_dirs_owned_by_truenest(sub, mode):
    text = (VPS / "install.sh").read_text(encoding="utf-8")
    pat = re.compile(r'^\s*(for e in prod staging; do\s+)?run install -d -o truenest -g truenest -m '
                     + mode + r'\b[^\n]*"\$TN_VAR/\$e/' + re.escape(sub) + r'"', re.M)
    m = pat.search(text)
    assert m, f"install.sh phải tạo $TN_VAR/$e/{sub} (truenest, {mode})"
    # nằm trong vòng lặp prod + staging
    before = text[:m.end()]
    loop = before.rfind("for e in prod staging")
    assert loop != -1 and "done" not in before[loop:m.start()] or m.group(1), "phải tạo cho cả prod và staging"


# ------------------------------------------------------------------ D3 đường hầm không chết vì lỗi ghi
@pytest.fixture
def tn():
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        return importlib.import_module("tunnel_notify")
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))


def _unwritable_state(tmp_path):
    blocker = tmp_path / "bridge"
    blocker.write_text("not a dir", encoding="utf-8")      # makedirs(bridge/wa) sẽ lỗi
    return str(blocker / "wa" / "tunnel_url")


def test_d3_write_failure_does_not_raise_and_does_not_renotify(tn, tmp_path, capsys):
    state = _unwritable_state(tmp_path)
    texts = []
    notify = lambda t: texts.append(t) or True
    assert tn.handle_line(BANNER, state, notify) == URL1
    assert len(texts) == 1
    assert tn.handle_line(BANNER, state, notify) is None, "cùng địa chỉ, cùng tiến trình: không nhắn lại"
    assert len(texts) == 1
    assert capsys.readouterr().err.strip(), "phải in cảnh báo ra stderr khi không ghi được tệp"


def test_d3_memory_is_per_state_path(tn, tmp_path):
    bad = _unwritable_state(tmp_path)
    good = tmp_path / "ok" / "tunnel_url"
    texts = []
    notify = lambda t: texts.append(t) or True
    tn.handle_line(BANNER, bad, notify)
    assert tn.handle_line(BANNER, str(good), notify) == URL1, "đường dẫn khác thì không dùng chung bộ nhớ"
    assert good.read_text(encoding="utf-8").strip() == URL1
    assert len(texts) == 2


def test_d3_failed_notice_still_retries_after_write_failure_path(tn, tmp_path):
    state = _unwritable_state(tmp_path)
    flaky = {"n": 0}

    def notify(_t):
        flaky["n"] += 1
        return flaky["n"] > 1          # lần đầu hỏng, lần sau được
    assert tn.handle_line(BANNER, state, notify) is None
    assert tn.handle_line(BANNER, state, notify) == URL1
    assert flaky["n"] == 2


# ------------------------------------------------------------------ D4 deploy-staging cài unit/registry khi đổi
def test_d4_deploy_staging_installs_units_and_registry_before_deploy():
    text = (VPS / "deploy-staging.ps1").read_text(encoding="utf-8")
    i_install = text.find("install.sh --force-registry")
    i_deploy = text.find("deploy.sh $short staging")
    assert i_install != -1, "deploy-staging phải gọi install.sh --force-registry khi unit/registry lệch"
    assert i_deploy != -1 and i_install < i_deploy, "cài unit/registry TRƯỚC deploy.sh"
    block = text[text.rfind("==>", 0, i_install):i_deploy]
    assert "git archive" in block and "deploy/vps" in block, "lấy deploy/vps của đúng commit đích"
    assert "registry.toml" in block and "/etc/truenest/registry.toml" in block
    assert "/etc/systemd/system" in block and "sha256sum" in block, "chỉ cài khi sha256 lệch hoặc thiếu"
    assert re.search(r"rm -rf [^\n]*tmp", block), "xoá thư mục tạm"
    assert "da cai lai unit/registry" in block and "unit/registry khop" in block
    assert "enable" not in block.replace("enabled", ""), "không enable gì"
