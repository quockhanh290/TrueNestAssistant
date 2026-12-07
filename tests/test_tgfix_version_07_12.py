"""TGFIX 07/12 mục 5: form Hỗ trợ / Báo lỗi ghi «Phiên bản: unknown» trên staging.

Gốc: db/pilot_bugs.app_version() đọc APP_VERSION/GIT_COMMIT (không đặt trên VPS) rồi `git rev-parse` — release VPS giải
nén bằng `git archive` (deploy/vps/deploy.sh bước 1) nên không có .git -> "unknown". deploy.sh ghi hash đầy đủ vào
<release>/.release-commit; nay app_version đọc tệp đó (8 ký tự đầu)."""
import pytest

from db import pilot_bugs


@pytest.fixture
def release(tmp_path, monkeypatch):
    monkeypatch.delenv("APP_VERSION", raising=False)
    monkeypatch.delenv("GIT_COMMIT", raising=False)
    monkeypatch.setattr(pilot_bugs, "_VERSION", None)
    monkeypatch.setattr(pilot_bugs, "_ROOT", str(tmp_path))          # thư mục không có .git, như release VPS
    return tmp_path


def test_release_commit_file_gives_the_short_hash(release):
    (release / ".release-commit").write_text("e3955e4b1234567890abcdef1234567890abcdef\n", encoding="utf-8")
    assert pilot_bugs.app_version() == "e3955e4b"


def test_env_still_wins(release, monkeypatch):
    (release / ".release-commit").write_text("e3955e4b1234567890\n", encoding="utf-8")
    monkeypatch.setenv("APP_VERSION", "v-env")
    assert pilot_bugs.app_version() == "v-env"


def test_no_file_no_git_is_unknown(release, monkeypatch):
    monkeypatch.setattr(pilot_bugs.subprocess, "check_output",
                        lambda *a, **k: (_ for _ in ()).throw(OSError("not a git repository")))
    assert pilot_bugs.app_version() == "unknown"


def test_deploy_sh_still_writes_the_file():
    from pathlib import Path
    src = (Path(__file__).resolve().parents[1] / "deploy" / "vps" / "deploy.sh").read_text(encoding="utf-8")
    assert '"$DEST.partial/.release-commit"' in src
