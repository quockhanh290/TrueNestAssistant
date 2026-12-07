"""P12 — r2_tool.py thuan Python (chay duoc tren Windows, khong can bash).

Giao dien chot cho Codex:
  r2_tool.py --target DIR prune --env E --keep N [--kind db|db-hourly]
      --kind mac dinh `db` (giu hanh vi cu: tia <E>/db/). `--kind db-hourly` tia <E>/db-hourly/.
      Tia tien to nao chi dung tien to do.
  r2_tool.py --target DIR pick --env E
      khong --date: khoa moi nhat theo dau thoi gian trong ten, xet CA <E>/db/ va <E>/db-hourly/.
Ten khoa: <E>/db/truenest-<E>-YYYYMMDD-HHMMSS.tar.zst.enc va <E>/db-hourly/truenest-<E>-YYYYMMDD-HHMMSS.tar.zst.enc.
"""
from __future__ import annotations

import subprocess
import sys
import os
from pathlib import Path

TOOL = Path(os.environ.get("P12_VPS_DIR") or (Path(__file__).resolve().parents[3] / "deploy" / "vps")) / "r2_tool.py"


def _tool(target: Path, *args: str):
    p = subprocess.run([sys.executable, str(TOOL), "--target", str(target), *args],
                       capture_output=True, text=True, timeout=25)
    return p


def _mk(target: Path, env: str, prefix: str, stamps: list[str]) -> list[str]:
    keys = []
    for st in stamps:
        k = "%s/%s/truenest-%s-%s.tar.zst.enc" % (env, prefix, env, st)
        f = target.joinpath(*k.split("/"))
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes(b"x")
        keys.append(k)
    return keys


def _left(target: Path, env: str, prefix: str) -> list[str]:
    d = target / env / prefix
    return sorted(p.name for p in d.iterdir()) if d.is_dir() else []


def _stamps(n: int, month: str = "202611") -> list[str]:
    # n dau thoi gian tang dan, ten hop le YYYYMMDD-HHMMSS
    return ["%s%02d-%02d1700" % (month, 1 + i // 24, i % 24) for i in range(n)]


def test_tia_db_hourly_giu_48_ban_moi_nhat_va_khong_dong_toi_db(tmp_path):
    hourly = _mk(tmp_path, "prod", "db-hourly", _stamps(52))
    nightly = _mk(tmp_path, "prod", "db", _stamps(35, "202610"))
    assert len(hourly) == 52 and len(nightly) == 35
    p = _tool(tmp_path, "prune", "--env", "prod", "--kind", "db-hourly", "--keep", "48")
    assert p.returncode == 0, p.stderr
    left = _left(tmp_path, "prod", "db-hourly")
    assert len(left) == 48, left
    assert left == sorted(k.rsplit("/", 1)[1] for k in hourly)[-48:], "phai giu 48 ban MOI NHAT"
    assert len(_left(tmp_path, "prod", "db")) == 35, "tia db-hourly khong duoc xoa ban trong db/"


def test_tia_db_mac_dinh_giu_30_va_khong_dong_toi_db_hourly(tmp_path):
    _mk(tmp_path, "prod", "db-hourly", _stamps(52))
    nightly = _mk(tmp_path, "prod", "db", _stamps(35, "202610"))
    p = _tool(tmp_path, "prune", "--env", "prod", "--keep", "30")
    assert p.returncode == 0, p.stderr
    left = _left(tmp_path, "prod", "db")
    assert left == sorted(k.rsplit("/", 1)[1] for k in nightly)[-30:]
    assert len(_left(tmp_path, "prod", "db-hourly")) == 52, "tia db/ khong duoc xoa ban trong db-hourly/"
    # va --kind db tuong minh cung vay
    p = _tool(tmp_path, "prune", "--env", "prod", "--kind", "db", "--keep", "30")
    assert p.returncode == 0, p.stderr
    assert len(_left(tmp_path, "prod", "db-hourly")) == 52


def test_tia_db_hourly_bo_qua_tep_sai_mau_ten(tmp_path):
    _mk(tmp_path, "prod", "db-hourly", _stamps(50))
    stray = tmp_path / "prod" / "db-hourly" / "ghi-chu-tay.txt"
    stray.write_text("khong xoa")
    p = _tool(tmp_path, "prune", "--env", "prod", "--kind", "db-hourly", "--keep", "48")
    assert p.returncode == 0, p.stderr
    assert stray.exists()
    assert len([n for n in _left(tmp_path, "prod", "db-hourly") if n.endswith(".enc")]) == 48


def test_pick_moi_nhat_chon_ban_gio_khi_ban_gio_moi_hon(tmp_path):
    _mk(tmp_path, "prod", "db", ["20261206-033000", "20261207-033000"])
    want = _mk(tmp_path, "prod", "db-hourly", ["20261207-101700", "20261207-111700"])[-1]
    _mk(tmp_path, "staging", "db-hourly", ["20261207-231700"])  # env khac, moi hon: khong duoc chon
    p = _tool(tmp_path, "pick", "--env", "prod")
    assert p.returncode == 0, p.stderr
    assert p.stdout.strip() == want


def test_pick_moi_nhat_chon_ban_dem_khi_ban_dem_moi_hon(tmp_path):
    want = _mk(tmp_path, "prod", "db", ["20261206-033000", "20261207-033500"])[-1]
    _mk(tmp_path, "prod", "db-hourly", ["20261207-021700", "20261207-031700"])
    p = _tool(tmp_path, "pick", "--env", "prod")
    assert p.returncode == 0, p.stderr
    assert p.stdout.strip() == want


def test_pick_chi_co_ban_gio_van_tim_thay(tmp_path):
    want = _mk(tmp_path, "prod", "db-hourly", ["20261207-081700"])[0]
    p = _tool(tmp_path, "pick", "--env", "prod")
    assert p.returncode == 0, p.stderr
    assert p.stdout.strip() == want
