import builtins
import os

import pytest

from account import ops_signals_system as oss

NOW = 1764700000


@pytest.fixture
def cfg(tmp_path, monkeypatch):
    d = tmp_path / "sshd_config.d"
    d.mkdir()
    main = tmp_path / "sshd_config"
    main.write_text("Include sshd_config.d/*.conf\n", encoding="utf-8")
    monkeypatch.setenv("OPS_SSHD_CONFIG", str(main))
    monkeypatch.setattr(oss, "_is_host_env", lambda: True)
    monkeypatch.setattr(oss, "_journal", lambda now: [])
    return d, main


def _block(monkeypatch, name):
    real = builtins.open

    def fake(file, *a, **k):
        if os.path.basename(str(file)) == name:
            raise PermissionError(13, "denied", str(file))
        return real(file, *a, **k)
    monkeypatch.setattr(builtins, "open", fake)


def test_value_before_unreadable_file(cfg, monkeypatch):
    d, main = cfg
    (d / "00-a.conf").write_text("PasswordAuthentication no\n", encoding="utf-8")
    (d / "50-cloud-init.conf").write_text("PasswordAuthentication yes\n", encoding="utf-8")
    _block(monkeypatch, "50-cloud-init.conf")
    assert oss.ssh_password(NOW) == []


def test_unreadable_before_value_is_unknown(cfg, monkeypatch):
    d, main = cfg
    (d / "00-a.conf").write_text("# nothing\n", encoding="utf-8")
    (d / "50-cloud-init.conf").write_text("x\n", encoding="utf-8")
    (d / "99-h.conf").write_text("PasswordAuthentication no\n", encoding="utf-8")
    _block(monkeypatch, "50-cloud-init.conf")
    items = oss.ssh_password(NOW)
    assert len(items) == 1 and items[0]["key"].startswith("ssh_password:")
    assert items[0]["data"]["unknown_file"] == "50-cloud-init.conf"
    assert "50-cloud-init.conf" in oss._text_ssh_password(items[0]["data"])


def test_button_label():
    assert oss.LABELS["ssh_password"]({"probes": 1}) == [("Đã siết, kiểm lại", "recheck")]
    assert oss.LABELS["ssh_password"]({"probes": 1, "unknown_file": "x.conf"}) == [("Kiểm lại", "recheck")]


def test_readable_cases_unchanged(cfg):
    d, main = cfg
    first = oss.ssh_password(NOW)
    assert len(first) == 1 and "unknown_file" not in first[0]["data"]   # absent = default yes
    (d / "99.conf").write_text("PasswordAuthentication yes\n", encoding="utf-8")
    assert len(oss.ssh_password(NOW)) == 1
    (d / "00.conf").write_text("PasswordAuthentication no\n", encoding="utf-8")
    assert oss.ssh_password(NOW) == []
