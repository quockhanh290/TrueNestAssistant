"""Do don gian (1 luong) chi phi mot lan connect+SELECT / UPDATE+commit tren DB mau, de doi chieu voi so tu watchdog. python -I microbench.py <db>"""
import sqlite3, sys, time, shutil, os, statistics
src = sys.argv[1]
def bench(label, jm, sync, reuse, write):
    p = r"C:\tmp\bench_%s.db" % label
    shutil.copy(src, p)
    c0 = sqlite3.connect(p); c0.execute(f"PRAGMA journal_mode={jm}"); c0.close()
    xs = []; keep = sqlite3.connect(p) if reuse else None
    for i in range(300):
        t = time.perf_counter()
        c = keep or sqlite3.connect(p)
        if sync: c.execute(f"PRAGMA synchronous={sync}")
        c.execute("SELECT tier FROM brokers LIMIT 1").fetchall()
        if write:
            c.execute("UPDATE brokers SET tier=tier WHERE user_id=-1"); c.execute("INSERT INTO reminder_log(kind,ref_id,window_key,broker_id,status,created_at) VALUES('b',?,?,1,'x',0)", (str(i), str(i)))
            c.commit()
        if not reuse: c.close()
        xs.append((time.perf_counter() - t) * 1000)
    xs.sort()
    print(f"{label:34s} p50 {xs[150]:.2f} ms  p95 {xs[285]:.2f} ms  sum {sum(xs)/1000:.2f}s/300")
for w in (False, True):
    tag = "write" if w else "read"
    bench(f"{tag}_delete_connect_each", "DELETE", None, False, w)
    bench(f"{tag}_wal_connect_each", "WAL", "NORMAL", False, w)
    bench(f"{tag}_wal_reuse_conn", "WAL", "NORMAL", True, w)
