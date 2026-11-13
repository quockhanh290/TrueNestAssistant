"""Tiến trình phụ giả webapp: ghi liên tục vào cùng DB (giữ khoá ghi `hold` giây mỗi lần)."""
import sqlite3, sys, time
path, hold, gap = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
c = sqlite3.connect(path, timeout=5.0, isolation_level=None)
c.execute("CREATE TABLE IF NOT EXISTS mb_noise(t REAL, v TEXT)") if False else None
n = errs = 0
while True:
    try:
        c.execute("BEGIN IMMEDIATE"); c.execute("CREATE TABLE IF NOT EXISTS mb_noise(t REAL, v TEXT)")
        c.execute("INSERT INTO mb_noise VALUES(?,?)", (time.time(), "x" * 100)); time.sleep(hold); c.execute("COMMIT"); n += 1
    except sqlite3.OperationalError as e:
        errs += 1
        try: c.execute("ROLLBACK")
        except Exception: pass
    time.sleep(gap)
