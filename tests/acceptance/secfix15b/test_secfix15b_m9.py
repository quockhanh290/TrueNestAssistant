"""SECFIX15b M9 (REPORT.md 15/11): tien trinh web/bot/bot khach khong doc duoc bi mat va du lieu cua moi truong khac.

Truoc ban sua: moi unit chay bang user truenest, /etc/truenest/{prod,staging}.env, r2.env, backup.key deu doc duoc
bang user do -> chiem duoc tien trinh web la co khoa xoa/ghi de sao luu R2 va token ban that; ban thu doc duoc
DB ban that (/var/lib/truenest/prod).

Ban sua (chi tep unit trong repo, cai len VPS bang install.sh): unit web/bot/renter
  - InaccessiblePaths=/etc/truenest  (bien moi truong van nap duoc: EnvironmentFile do systemd doc bang root
    TRUOC khi dung namespace; ma Python khong doc /etc/truenest -- test duoi kiem)
  - TemporaryFileSystem=/var/lib/truenest:ro + BindPaths=/var/lib/truenest/%i  (chi thay thu muc cua minh)
Chi kiem duoc tren tep; hanh vi that phai thu tren VPS (README muc M9).
"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[3]
VPS = ROOT / "deploy" / "vps"
OPS_SIDE = {"account/ops_signals_bridge.py", "tgkit/ops_report.py", "tgkit/ops_topics.py", "intake/feat_whatsapp.py"}
APP_UNITS = ("truenest-web@.service", "truenest-bot@.service", "truenest-renter@.service")


def _service_lines(name):
    text = (VPS / name).read_text(encoding="utf-8")
    body = text.split("[Service]", 1)[1].split("\n[", 1)[0]
    return [ln.strip() for ln in body.splitlines() if ln.strip() and not ln.strip().startswith("#")]


def _values(lines, key):
    out = []
    for ln in lines:
        if ln.startswith(key + "="):
            out += ln.split("=", 1)[1].split()
    return out


def test_app_units_cannot_see_secrets_dir():
    for unit in APP_UNITS:
        lines = _service_lines(unit)
        hidden = _values(lines, "InaccessiblePaths")
        assert "/etc/truenest" in hidden, f"{unit}: /etc/truenest van doc duoc (r2.env, backup.key, env khac)"
        assert any(ln.startswith("EnvironmentFile=/etc/truenest/%i.env") for ln in lines), unit


def test_app_units_see_only_their_own_state_dir():
    for unit in APP_UNITS:
        lines = _service_lines(unit)
        assert "/var/lib/truenest:ro" in _values(lines, "TemporaryFileSystem"), \
            f"{unit}: moi truong nay doc duoc DB cua moi truong khac"
        assert "/var/lib/truenest/%i" in _values(lines, "BindPaths"), f"{unit}: mat thu muc du lieu cua chinh no"


def test_app_code_never_reads_the_secrets_dir():
    """Dieu kien de an /etc/truenest an toan: ma chay (khong ke deploy/ va tests/) khong doc tep o do."""
    hits = []
    for path in ROOT.rglob("*.py"):
        rel = path.relative_to(ROOT).as_posix()
        if rel.startswith(("deploy/", "tests/", ".coord/", ".claude/", "scripts/")) or "/." in "/" + rel:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        # TESTFIX A: ops-side tools (ops service reads the registry / ops.env, units keep access) and a docstring.
        if rel in OPS_SIDE:
            continue
        if re.search(r"/etc/truenest", text):
            hits.append(rel)
    assert hits == [], hits


def test_ops_and_backup_units_keep_access():
    """Bot dieu hanh va sao luu VAN can doc r2.env/backup.key/env (opsctl, deploy.sh, backup_r2.sh): khong an."""
    for unit in ("truenest-ops.service", "truenest-backup.service", "truenest-restore-test.service"):
        assert "/etc/truenest" not in _values(_service_lines(unit), "InaccessiblePaths"), unit
