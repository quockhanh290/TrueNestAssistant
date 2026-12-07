"""P12 — unit systemd sao luu moi gio (doc tep unit nhu van ban, khong can systemd).

Luat ghim (dac ta 2.1):
- truenest-backup-hourly.service theo mau truenest-backup.service: cung cac dong Condition*, cung User/Group,
  cung han che (NoNewPrivileges, PrivateTmp, ProtectSystem, ProtectHome, ReadWritePaths); ExecStart goi
  backup_r2.sh voi --hourly; KHONG co ExecStartPost unit-ok; giu OnFailure.
- truenest-backup-hourly.timer: phut 17, mui Asia/Ho_Chi_Minh, moi gio TRU gio 03 (bo gio 03 bang lich cua timer,
  vi du `*-*-* 00..02,04..23:17:00 Asia/Ho_Chi_Minh` hoac nhieu dong OnCalendar), Persistent=true.
"""
from __future__ import annotations

import os
from pathlib import Path

VPS = Path(os.environ.get("P12_VPS_DIR") or (Path(__file__).resolve().parents[3] / "deploy" / "vps"))
HOURLY_SVC = VPS / "truenest-backup-hourly.service"
HOURLY_TMR = VPS / "truenest-backup-hourly.timer"
NIGHTLY_SVC = VPS / "truenest-backup.service"


def _lines(p: Path) -> list[tuple[str, str]]:
    assert p.is_file(), "thieu tep %s" % p.name
    out = []
    for ln in p.read_text(encoding="utf-8").splitlines():
        ln = ln.strip()
        if not ln or ln.startswith(("#", ";", "[")) or "=" not in ln:
            continue
        k, v = ln.split("=", 1)
        out.append((k.strip(), v.strip()))
    assert out, "tep %s rong" % p.name
    return out


def _vals(p: Path, key: str) -> list[str]:
    return [v for k, v in _lines(p) if k == key]


def test_unit_gio_khong_gui_unit_ok_moi_gio_nhung_giu_bao_loi():
    lines = _lines(HOURLY_SVC)
    posts = [v for k, v in lines if k == "ExecStartPost"]
    assert not any("unit-ok" in v for v in posts), "unit moi gio khong duoc gui tin unit-ok"
    assert all("unit-ok" not in v for _, v in lines)
    onf = _vals(HOURLY_SVC, "OnFailure")
    assert onf and any("truenest-alert@" in v for v in onf), "phai giu OnFailure bao loi"
    starts = _vals(HOURLY_SVC, "ExecStart")
    assert len(starts) == 1 and "backup_r2.sh" in starts[0] and "--hourly" in starts[0], starts


def test_unit_gio_cung_dieu_kien_va_han_che_nhu_unit_dem():
    night = _lines(NIGHTLY_SVC)
    hour = _lines(HOURLY_SVC)
    cond_n = sorted((k, v) for k, v in night if k.startswith("Condition"))
    cond_h = sorted((k, v) for k, v in hour if k.startswith("Condition"))
    assert cond_n, "unit dem phai co Condition*"
    assert cond_h == cond_n
    for key in ("User", "Group", "NoNewPrivileges", "PrivateTmp", "ProtectSystem", "ProtectHome",
                "ReadWritePaths", "Type"):
        assert _vals(HOURLY_SVC, key) == _vals(NIGHTLY_SVC, key), key


def _hours(spec: str) -> set[int]:
    out: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if part == "*":
            out |= set(range(24))
        elif ".." in part:
            a, b = part.split("..", 1)
            out |= set(range(int(a), int(b) + 1))
        else:
            out.add(int(part))
    return out


def test_timer_gio_chay_phut_17_gio_viet_nam_bo_gio_03():
    cals = _vals(HOURLY_TMR, "OnCalendar")
    assert cals, "timer phai co OnCalendar"
    hours: set[int] = set()
    for c in cals:
        assert "Asia/Ho_Chi_Minh" in c, c
        times =[t for t in c.split() if t.count(":") == 2]
        assert len(times) == 1, c
        h, m, s = times[0].split(":")
        assert int(m) == 17 and int(s) == 0, c
        hours |= _hours(h)
    assert hours == set(range(24)) - {3}, sorted(hours)
    assert [v.lower() for v in _vals(HOURLY_TMR, "Persistent")] == ["true"]
    units = _vals(HOURLY_TMR, "Unit")
    assert units in ([], ["truenest-backup-hourly.service"]), units
