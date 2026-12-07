"""P12 — rebuild_host.sh --dry-run (sandbox bash).

Giao dien chot cho Codex:
  rebuild_host.sh --env staging|prod [--dry-run]
  Bien sandbox (mac dinh trong ngoac): TN_ETC (/etc/truenest), TN_VAR (/var/lib/truenest), TN_ROOT (/opt/truenest),
  TN_REBUILD_DIR (/root/rebuild: chua backup.key + r2.env Khanh dan vao), TMPDIR.
  --dry-run: in ke hoach (co nhac install.sh va deploy.sh), KHONG ghi tep nao ngoai TMPDIR, KHONG goi lenh doi may
  (useradd/groupadd/adduser/usermod/apt/apt-get/dpkg/uv/systemctl/chown/cloudflared), KHONG doi quyen root
  (chay duoc bang user thuong), thoat 0. --env khac staging|prod -> thoat khac 0.
"""
from __future__ import annotations

MUTATORS = ("useradd", "groupadd", "adduser", "usermod", "apt", "apt-get", "dpkg", "uv", "systemctl",
            "chown", "cloudflared")

SNAP = ("find \"$R\" -path \"$R/tmp\" -prune -o -path \"$R/calls\" -prune -o "
        "-printf '%p %s %T@ %m\\n' | sort")


def _prep(sbx):
    key = sbx.make_etc()
    sbx.ok("mkdir -p rebuild calls && cp etc/backup.key etc/r2.env rebuild/ && chmod 600 rebuild/*\n")
    for m in MUTATORS:
        sbx.write("shimbin/" + m, '#!/bin/bash\necho "%s $*" >> "$R/calls/log"\nexit 0' % m, mode="755")
    return key


def test_rebuild_dry_run_in_ke_hoach_khong_ghi_tep_khong_goi_lenh_doi_may(sbx):
    _prep(sbx)
    assert sbx.exists("bin/rebuild_host.sh"), "thieu deploy/vps/rebuild_host.sh"
    before = sbx.ok(SNAP)
    assert before.strip()
    r = sbx.sh('export TN_REBUILD_DIR="$R/rebuild" HOME="$R/home_khong_co"\n'
               'bash bin/rebuild_host.sh --env staging --dry-run\n')
    assert r.rc == 0, r
    assert "install.sh" in r.out and "deploy.sh" in r.out and "staging" in r.out, r
    after = sbx.ok(SNAP)
    assert after == before, "dry-run da ghi/doi tep ngoai TMPDIR"
    calls = sbx.ok("cat calls/log 2>/dev/null || true")
    assert calls.strip() == "", "dry-run da goi lenh doi may: " + calls


def test_rebuild_env_sai_bi_tu_choi(sbx):
    _prep(sbx)
    assert sbx.exists("bin/rebuild_host.sh"), "thieu deploy/vps/rebuild_host.sh"
    r = sbx.sh('export TN_REBUILD_DIR="$R/rebuild"\nbash bin/rebuild_host.sh --env dev --dry-run\n')
    assert r.rc != 0, r
    calls = sbx.ok("cat calls/log 2>/dev/null || true")
    assert calls.strip() == ""
