"""P12 — restore_r2.sh: --latest giua hai tien to, --photos --into, host --secrets --into (sandbox bash).

Giao dien chot:
  restore_r2.sh <env> --latest [--into DIR] [--target DIR]   ban moi nhat giua <env>/db/ va <env>/db-hourly/
      (theo dau thoi gian trong ten); ghi khoa da chon vao dong 2 cua <logs>/restore_r2.last_ok nhu cu.
  restore_r2.sh <env> --photos --into DIR [--target DIR]    giai MOI goi <env>/photos/ theo thu tu thoi gian
      (goi sau de len goi truoc khi trung ten).
  restore_r2.sh host --secrets --into DIR [--target DIR]    giai goi host/ moi nhat vao DIR, chmod 700,
      khong cham $TN_ETC.
"""
from __future__ import annotations

import time


def test_restore_latest_chon_ban_gio_khi_moi_hon_ban_dem(sbx):
    sbx.make_etc()
    sbx.make_env(rows=3)
    assert sbx.backup().rc == 0
    sbx.add_rows(n=5)
    time.sleep(1.1)
    assert sbx.backup("--hourly").rc == 0
    hourly = sbx.files("r2/staging/db-hourly")
    assert len(hourly) == 1 and len(sbx.files("r2/staging/db")) == 1
    r = sbx.restore("--latest", "--into", "tmp/out")
    assert r.rc == 0, r
    last = sbx.read("var/staging/logs/restore_r2.last_ok").splitlines()
    assert len(last) >= 2 and last[1] == "staging/db-hourly/" + hourly[0], last
    n = sbx.ok("python3 -c \"import sqlite3;print(sqlite3.connect('tmp/out/broker_bot.db')"
               ".execute('select count(*) from t').fetchone()[0])\"")
    assert n.strip() == "8", "DB khoi phuc phai la ban gio (8 hang), khong phai ban dem (3 hang)"


def test_restore_anh_giai_du_moi_goi_theo_thu_tu_thoi_gian(sbx):
    sbx.make_etc()
    sbx.make_env(photos={"a.jpg": "a-cu", "b.jpg": "b-mot"})
    assert sbx.backup().rc == 0
    time.sleep(1.1)
    sbx.write("var/staging/photos/a.jpg", "a-moi-dai-hon-ban-cu")
    sbx.write("var/staging/photos/c.jpg", "c-ba")
    assert sbx.backup().rc == 0
    packs = sbx.files("r2/staging/photos")
    assert len(packs) == 2, packs
    r = sbx.restore("--photos", "--into", "tmp/ph")
    assert r.rc == 0, r
    got = sbx.files("tmp/ph")
    assert got == ["a.jpg", "b.jpg", "c.jpg"], got
    assert sbx.read("tmp/ph/a.jpg").strip() == "a-moi-dai-hon-ban-cu", "goi moi hon phai giai sau"
    assert sbx.read("tmp/ph/b.jpg").strip() == "b-mot"
    assert sbx.exists("var/staging/photos/a.jpg")


def test_restore_bi_mat_giai_ban_moi_nhat_vao_thu_muc_700_khong_cham_etc(sbx):
    sbx.make_etc()
    sbx.make_env()
    assert sbx.backup().rc == 0
    sbx.ok("printf 'TN_FAKE_VARNAME_N9=FAKEVAL_NEW_3N\\n' >> etc/prod.env")
    time.sleep(1.1)
    assert sbx.backup().rc == 0
    assert len(sbx.files("r2/host")) == 2
    before = sbx.ok("find etc -printf '%p %s %T@ %m\\n' | sort")
    r = sbx.restore("--secrets", "--into", "tmp/sec", env="host")
    assert r.rc == 0, r
    got = sbx.files("tmp/sec")
    assert "prod.env" in got and "r2.env" in got, got
    assert "backup.key" not in got
    assert "FAKEVAL_NEW_3N" in sbx.read("tmp/sec/prod.env"), "phai la ban bi mat moi nhat"
    assert sbx.ok("stat -c %a tmp/sec").strip() == "700"
    assert sbx.ok("find etc -printf '%p %s %T@ %m\\n' | sort") == before, "khong duoc cham $TN_ETC"
