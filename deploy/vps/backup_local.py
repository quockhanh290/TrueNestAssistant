#!/usr/bin/env python3
"""Sao luu cuc bo dinh ky cho mot moi truong TrueNest (BACKUP 07/12, Khanh duyet «Bat sao luu ngay + R2»).

    backup_local.py --env staging [--keep 14] [--var DIR] [--etc DIR] [--db PATH] [--no-r2]

Chay boi truenest-backup-local@<env>.timer moi 6 gio (00:15, 06:15, 12:15, 18:15 gio VN), user truenest.
1. DB: API backup cua SQLite trong MOT giao dich doc (nhat quan ke ca khi bot dang ghi, khong chep tho tep
   .db/-wal), integrity_check + so hang tung bang khop nguon, dua ban sao ve journal_mode=DELETE (mot tep),
   nen gzip -> <var>/<env>/backups/periodic/broker_bot.periodic-YYYYMMDD-HHMMSS.db.gz; giai nen lai va kiem
   integrity lan nua tren chinh tep nen; giu <keep> ban moi nhat.
2. Anh: chep tep moi/doi tu <var>/<env>/photos vao <var>/<env>/backups/photos (CUNG thu muc guong ma job
   03:00 cua bot dang dung -> khong nhan doi dung luong; khong bao gio xoa anh trong guong).
3. R2: neu co ca <etc>/r2.env va <etc>/backup.key thi goi backup_r2.sh <env> --own-snapshot (ma hoa, giu 30
   ban tren R2); thieu thi in «chua cau hinh R2» va bo qua.
Nhat ky: <var>/<env>/logs/backup_local.log; dau thanh cong: <var>/<env>/logs/backup_local.last_ok.
Chi dung thu vien chuan. Khong ghi vao DB nguon (mo ?mode=ro). Thu muc bridge/ khong bao gio duoc dong toi.
Ma thoat: 0 xong (ke ca khi chua cau hinh R2); 1 sao luu cuc bo hong; 3 cuc bo xong nhung R2 hong.
"""
import argparse
import contextlib
import datetime
import glob
import gzip
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

VN_TZ = datetime.timezone(datetime.timedelta(hours=7))  # Viet Nam khong co gio mua he
PREFIX = "broker_bot.periodic-"
SUFFIX = ".db.gz"
DEFAULT_KEEP = 14
ENV_RE = re.compile(r"^[a-z][a-z0-9_-]{0,31}$")


class BackupError(RuntimeError):
    pass


def table_counts(conn):
    names = [r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    return {n: conn.execute('SELECT COUNT(*) FROM "%s"' % n.replace('"', '""')).fetchone()[0]
            for n in names}


def check_db(path, expected=None):
    """integrity_check = ok va (neu co) so hang tung bang khop *expected*. Tra ve so hang."""
    with contextlib.closing(sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)) as c:
        res = c.execute("PRAGMA integrity_check").fetchone()[0]
        if res != "ok":
            raise BackupError("integrity_check: %s" % res)
        counts = table_counts(c)
    if expected is not None and counts != expected:
        raise BackupError("so hang lech nguon: %r != %r" % (counts, expected))
    return counts


def snapshot(db, out_path):
    """Ban sao nhat quan cua *db* vao *out_path* (mot tep, journal DELETE). Tra ve so hang nguon."""
    src = sqlite3.connect(Path(db).resolve().as_uri() + "?mode=ro", uri=True)
    try:
        src.execute("BEGIN")  # co dinh mot anh chup cho ca dem hang lan API backup
        counts = table_counts(src)
        dst = sqlite3.connect(out_path)
        try:
            src.backup(dst)
            dst.execute("PRAGMA journal_mode=DELETE")
        finally:
            dst.close()
        src.rollback()
    finally:
        src.close()
    return counts


def gzip_file(src, dst):
    with open(src, "rb") as f, open(dst, "wb") as raw:
        with gzip.GzipFile(filename=os.path.basename(src), mode="wb", fileobj=raw, compresslevel=6, mtime=0) as g:
            shutil.copyfileobj(f, g, 1 << 20)
        raw.flush()
        os.fsync(raw.fileno())


def restore(gz_path, out_db):
    """Giai nen mot ban sao luu ra *out_db* (dung cho kiem va cho khoi phuc tay)."""
    with gzip.open(gz_path, "rb") as g, open(out_db, "wb") as f:
        shutil.copyfileobj(g, f, 1 << 20)
    return out_db


def prune(folder, keep):
    files = sorted(glob.glob(os.path.join(folder, PREFIX + "*" + SUFFIX)))
    old = files[:-keep] if keep else files
    for p in old:
        os.remove(p)
    return len(old)


def mirror_photos(src_dir, dst_dir):
    """Chep tep anh moi/doi (cap 1, tep thuong, khong theo symlink). Khong xoa gi. Tra ve (chep, tong)."""
    src = Path(src_dir)
    if not src.is_dir():
        return 0, 0
    copied = total = 0
    for item in src.iterdir():
        if item.is_symlink() or not item.is_file():
            continue
        total += 1
        tgt = Path(dst_dir) / item.name
        st = item.stat()
        if tgt.is_file():
            ts = tgt.stat()
            if ts.st_size == st.st_size and ts.st_mtime_ns == st.st_mtime_ns:
                continue
        tgt.parent.mkdir(parents=True, exist_ok=True)
        tmp = tgt.with_name("." + tgt.name + ".tmp")
        shutil.copy2(item, tmp)
        os.replace(tmp, tgt)
        copied += 1
    return copied, total


def run_r2(env, etc, r2_script, logf):
    if not (os.path.isfile(os.path.join(etc, "r2.env")) and os.path.isfile(os.path.join(etc, "backup.key"))):
        logf("R2: chua cau hinh R2 (thieu %s/r2.env hoac %s/backup.key) -> bo qua" % (etc, etc))
        return 0
    if not r2_script or not os.path.isfile(r2_script):
        logf("R2: LOI khong thay backup_r2.sh (%s)" % r2_script)
        return 3
    p = subprocess.run(["/bin/bash", r2_script, env, "--own-snapshot"], stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, timeout=1500)
    tail = (p.stdout or "").strip().splitlines()[-3:]
    logf("R2: backup_r2.sh ma=%d %s" % (p.returncode, " | ".join(tail)))
    return 0 if p.returncode == 0 else 3


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--env", required=True)
    ap.add_argument("--keep", type=int, default=DEFAULT_KEEP)
    ap.add_argument("--var", default=os.environ.get("TN_VAR", "/var/lib/truenest"))
    ap.add_argument("--etc", default=os.environ.get("TN_ETC", "/etc/truenest"))
    ap.add_argument("--db", default=None, help="mac dinh <var>/<env>/broker_bot.db")
    ap.add_argument("--r2-script", default=None, help="mac dinh /opt/truenest/bin/backup_r2.sh, roi ban canh tep nay")
    ap.add_argument("--no-r2", action="store_true")
    a = ap.parse_args(argv)
    if not ENV_RE.match(a.env):
        ap.error("ten env sai dang")
    if a.keep < 1:
        ap.error("--keep phai >= 1")

    base = os.path.join(a.var, a.env)
    db = a.db or os.path.join(base, "broker_bot.db")
    bdir = os.path.join(os.path.dirname(os.path.abspath(db)), "backups")
    pdir = os.path.join(bdir, "periodic")
    logdir = os.path.join(base, "logs")
    os.umask(0o027)
    os.makedirs(logdir, exist_ok=True)
    os.makedirs(pdir, exist_ok=True)

    def logf(msg):
        line = "%s %s" % (datetime.datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M:%S"), msg)
        print(line, flush=True)
        with open(os.path.join(logdir, "backup_local.log"), "a", encoding="utf-8") as f:
            f.write(line + "\n")

    lock_f = open(os.path.join(pdir, ".lock"), "w")
    try:
        import fcntl
        fcntl.flock(lock_f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except ImportError:
        pass
    except OSError:
        logf("backup_local %s: dang co lan chay khac -> thoat" % a.env)
        return 1

    stamp = datetime.datetime.now(VN_TZ).strftime("%Y%m%d-%H%M%S")
    final = os.path.join(pdir, PREFIX + stamp + SUFFIX)
    try:
        if not os.path.isfile(db):
            raise BackupError("khong thay DB %s" % db)
        for stale in glob.glob(os.path.join(pdir, ".work-*")):
            shutil.rmtree(stale, ignore_errors=True)
        work = tempfile.mkdtemp(prefix=".work-", dir=pdir)
        try:
            snap = os.path.join(work, "snap.db")
            counts = snapshot(db, snap)
            check_db(snap, counts)
            gz_tmp = os.path.join(work, "snap.db.gz")
            gzip_file(snap, gz_tmp)
            check_db(restore(gz_tmp, os.path.join(work, "verify.db")), counts)
            os.replace(gz_tmp, final)
        finally:
            shutil.rmtree(work, ignore_errors=True)
        removed = prune(pdir, a.keep)
        copied, total = mirror_photos(os.path.join(os.path.dirname(os.path.abspath(db)), "photos"),
                                      os.path.join(bdir, "photos"))
    except (BackupError, OSError, sqlite3.Error) as exc:
        logf("backup_local THAT BAI env=%s: %s" % (a.env, exc))
        return 1

    logf("backup_local OK env=%s %s %d byte; brokers=%s tg_listings=%s bang=%d hang=%d; xoa %d ban cu (giu %d); "
         "anh: chep %d/%d" % (a.env, os.path.basename(final), os.path.getsize(final), counts.get("brokers"),
                              counts.get("tg_listings"), len(counts), sum(counts.values()), removed, a.keep,
                              copied, total))
    ok = os.path.join(logdir, "backup_local.last_ok")
    with open(ok + ".tmp", "w", encoding="utf-8") as f:
        f.write("%s\n%s\n" % (datetime.datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M:%S"), final))
    os.replace(ok + ".tmp", ok)

    if a.no_r2:
        return 0
    r2 = a.r2_script
    if r2 is None:
        r2 = "/opt/truenest/bin/backup_r2.sh"
        if not os.path.isfile(r2):
            r2 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "backup_r2.sh")
    return run_r2(a.env, a.etc, r2, logf)


if __name__ == "__main__":
    sys.exit(main())
