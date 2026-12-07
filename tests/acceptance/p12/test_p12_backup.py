"""P12 — backup_r2.sh: luot moi gio, khoa flock, goi bi mat host/ (chay trong sandbox bash, xem conftest).

Giao dien chot:
  backup_r2.sh <env> --hourly [--target DIR]
      chi DB -> <env>/db-hourly/truenest-<env>-YYYYMMDD-HHMMSS.tar.zst.enc, giu 48 (chi tia db-hourly/),
      khong gui anh, khong goi bi mat; dau <logs>/backup_r2_hourly.last_ok (khong dung backup_r2.last_ok).
  backup_r2.sh <env> [--target DIR]   (luot dem, nhu cu) + goi bi mat:
      tar $TN_ETC tru backup.key (ke ca symlink/hardlink/ban sao cung noi dung) va tru *.bak*,
      ma hoa nhu DB -> host/etc-truenest-YYYYMMDD-HHMMSS.tar.zst.enc (goc kho, khong co <env>), giu 30 trong host/;
      sha256 tar khong doi so voi lan gui truoc -> khong ghi, log "bi mat khong doi".
  Hai luot dung chung mot khoa flock trong $TN_VAR/<env>/backups/ (ten tep chua "lock");
  luot den sau thay khoa -> thoat 0, log "bo qua: dang co luot khac" (co dau hay khong dau deu duoc).
"""
from __future__ import annotations

import re
import time



HOURLY_RE = re.compile(r"^truenest-staging-\d{8}-\d{6}\.tar\.zst\.enc$")
HOST_RE = re.compile(r"^etc-truenest-\d{8}-\d{6}\.tar\.zst\.enc$")


def _old(prefix_name: str, n: int, month: str = "202601") -> list[str]:
    return ["%s-%s%02d-%02d1700.tar.zst.enc" % (prefix_name, month, 1 + i // 24, i % 24) for i in range(n)]


def _logs(sbx, env="staging") -> str:
    return sbx.ok("cat var/%s/logs/*.log 2>/dev/null || true" % env)


def test_luot_gio_chi_ghi_db_hourly_khong_anh_khong_bi_mat(sbx):
    sbx.make_etc()
    sbx.make_env(photos={"a.jpg": "anh-a"})
    r = sbx.backup("--hourly")
    assert r.rc == 0, r
    hourly = sbx.files("r2/staging/db-hourly")
    assert len(hourly) == 1 and HOURLY_RE.match(hourly[0]), hourly
    assert sbx.files("r2/staging/db") == [], "luot gio khong ghi vao db/"
    assert sbx.files("r2/staging/photos") == [], "luot gio khong gui anh"
    assert sbx.files("r2/host") == [], "luot gio khong gui bi mat"


def test_tia_luot_gio_giu_48_khong_dong_db_va_luot_dem_giu_30_khong_dong_db_hourly(sbx):
    sbx.make_etc()
    sbx.make_env()
    old_h = _old("truenest-staging", 50)
    old_d = _old("truenest-staging", 35, "202602")
    sbx.fake_keys("staging/db-hourly", old_h)
    sbx.fake_keys("staging/db", old_d)
    assert len(sbx.files("r2/staging/db-hourly")) == 50

    r = sbx.backup("--hourly")
    assert r.rc == 0, r
    left_h = sbx.files("r2/staging/db-hourly")
    assert len(left_h) == 48, left_h
    assert set(old_h[:3]).isdisjoint(left_h), "phai xoa 3 ban CU nhat"
    assert [n for n in left_h if n not in old_h], "ban vua ghi phai con"
    assert sorted(sbx.files("r2/staging/db")) == sorted(old_d), "luot gio khong duoc tia db/"

    r = sbx.backup()
    assert r.rc == 0, r
    left_d = sbx.files("r2/staging/db")
    assert len(left_d) == 30, left_d
    assert [n for n in left_d if n not in old_d], "ban dem vua ghi phai con"
    assert sbx.files("r2/staging/db-hourly") == left_h, "luot dem khong duoc tia db-hourly/"


def test_luot_gio_ghi_dau_last_ok_rieng_khong_de_dau_dem(sbx):
    sbx.make_etc()
    sbx.make_env()
    sbx.write("var/staging/logs/backup_r2.last_ok", "SENTINEL-DEM\nstaging/db/cu")
    r = sbx.backup("--hourly")
    assert r.rc == 0, r
    assert sbx.read("var/staging/logs/backup_r2.last_ok").strip() == "SENTINEL-DEM\nstaging/db/cu"
    lines = sbx.read("var/staging/logs/backup_r2_hourly.last_ok").splitlines()
    assert len(lines) >= 2, lines
    assert re.match(r"^\d{4}-\d{2}-\d{2}$", lines[0]), lines
    assert "/db-hourly/" in lines[1], lines


SLOWPY = """#!/bin/bash
# python cham: lenh `put` dau tien ngu 5 s de giu khoa trong luc luot thu hai chay
for a in "$@"; do
  if [ "$a" = put ] && [ -n "${P12_SLOW:-}" ]; then touch "$P12_MARK"; sleep 5; break; fi
done
exec /usr/bin/env python3 "$@"
"""


def test_luot_thu_hai_khi_khoa_dang_giu_thoat_0_va_ghi_bo_qua(sbx):
    sbx.make_etc()
    sbx.make_env(photos={"a.jpg": "anh-a"})
    sbx.write("shimbin/slowpy", SLOWPY, mode="755")
    out = sbx.sh(
        'P12_SLOW=1 P12_MARK="$R/tmp/mark" TN_PYTHON="$R/shimbin/slowpy" '
        'bash bin/backup_r2.sh staging --hourly --target "$R/r2" >"$R/tmp/r1.out" 2>&1 & p=$!\n'
        'for i in $(seq 80); do [ -f "$R/tmp/mark" ] && break; sleep 0.1; done\n'
        '[ -f "$R/tmp/mark" ] && echo MARK=yes || echo MARK=no\n'
        'bash bin/backup_r2.sh staging --target "$R/r2" >"$R/tmp/r2.out" 2>&1; echo "RC2=$?"\n'
        'wait $p; echo "RC1=$?"\n', timeout=28)
    r1, r2 = sbx.read("tmp/r1.out"), sbx.read("tmp/r2.out")
    assert "MARK=yes" in out.out, (out, r1)
    assert "RC2=0" in out.out, (out, r2)
    assert "RC1=0" in out.out, (out, r1)
    assert sbx.files("r2/staging/db") == [], "luot dem den sau phai bo qua, khong ghi gi"
    assert len(sbx.files("r2/staging/db-hourly")) == 1
    log = sbx.norm(_logs(sbx) + r2)
    assert "bo qua" in log and "dang co luot khac" in log, log[-1500:]
    locks = sbx.ok("find var/staging/backups -maxdepth 1 -name '*lock*' -printf '%f\\n'")
    assert locks.strip(), "tep khoa phai nam trong $TN_VAR/<env>/backups/"


def _members(listing: str) -> list[str]:
    out = []
    for ln in listing.splitlines():
        ln = ln.strip()
        if not ln:
            continue
        parts = ln.split(None, 5)
        out.append(parts[5] if len(parts) == 6 else ln)
    return out


def test_luot_dem_ghi_goi_bi_mat_khong_co_backup_key_va_bak(sbx):
    key = sbx.make_etc()
    sbx.make_env()
    r = sbx.backup()
    assert r.rc == 0, r
    host = sbx.files("r2/host")
    assert len(host) == 1 and HOST_RE.match(host[0]), host
    listing = sbx.decrypt_list("r2/host/" + host[0], extract_to="tmp/sec")
    mem = _members(listing)
    assert mem, "goi bi mat rong"
    names = [m.split(" -> ")[0].split(" link to ")[0].rstrip("/").rsplit("/", 1)[-1] for m in mem]
    assert "prod.env" in names and "r2.env" in names, names
    assert "backup.key" not in names, names
    assert not [n for n in names if ".bak" in n], names
    assert not [m for m in mem if "backup.key" in m], "symlink/hardlink toi backup.key khong duoc vao goi: %s" % mem
    same = sbx.ok("find tmp/sec -type f -exec cmp -s {} etc/backup.key \\; -print")
    assert same.strip() == "", "co tep cung noi dung backup.key trong goi: " + same
    leak = sbx.sh("grep -rlF %s tmp/sec" % ("'" + key + "'")).out
    assert leak.strip() == "", leak
    assert sbx.files("tmp/sec") or sbx.ok("find tmp/sec -type f").strip()


def test_bi_mat_khong_doi_thi_khong_ghi_goi_moi_doi_thi_ghi(sbx):
    sbx.make_etc()
    sbx.make_env()
    assert sbx.backup().rc == 0
    assert len(sbx.files("r2/host")) == 1
    time.sleep(1.1)
    r = sbx.backup()
    assert r.rc == 0, r
    assert len(sbx.files("r2/host")) == 1, "noi dung khong doi thi khong ghi goi moi"
    assert "bi mat khong doi" in sbx.norm(_logs(sbx) + r.err), r
    time.sleep(1.1)
    assert sbx.backup("--hourly").rc == 0
    assert len(sbx.files("r2/host")) == 1
    sbx.ok("printf 'TN_FAKE_VARNAME_N9=FAKEVAL_NEW_3N\\n' >> etc/prod.env")
    time.sleep(1.1)
    r = sbx.backup()
    assert r.rc == 0, r
    assert len(sbx.files("r2/host")) == 2, "noi dung doi thi phai ghi goi moi"


def test_log_khong_lo_ten_bien_hay_gia_tri_bi_mat(sbx):
    key = sbx.make_etc()
    sbx.make_env(photos={"a.jpg": "anh-a"})
    runs = [sbx.backup(), sbx.backup("--hourly")]
    time.sleep(1.1)
    runs.append(sbx.backup())
    assert all(r.rc == 0 for r in runs), runs
    assert sbx.files("r2/host"), "luot dem phai co goi bi mat"
    text = _logs(sbx) + "".join(r.both for r in runs)
    assert text.strip()
    for bad in ("FAKEVAL_", "TN_FAKE_VARNAME_", "R2_SECRET_ACCESS_KEY", "R2_ACCESS_KEY_ID", key, key[:16]):
        assert bad not in text, "log lo: " + bad[:20]


def test_goi_bi_mat_giu_30_ban_trong_host_khong_dong_db(sbx):
    sbx.make_etc()
    sbx.make_env()
    old = _old("etc-truenest", 33)
    sbx.fake_keys("host", old)
    sbx.fake_keys("staging/db", _old("truenest-staging", 3, "202602"))
    r = sbx.backup()
    assert r.rc == 0, r
    left = sbx.files("r2/host")
    assert len(left) == 30, left
    assert [n for n in left if n not in old], "goi vua ghi phai con"
    assert set(old[:4]).isdisjoint(left)
    assert len(sbx.files("r2/staging/db")) == 4
