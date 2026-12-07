#!/usr/bin/env python3
"""Cong cu phu cho backup_r2.sh / restore_r2.sh. Chi dung thu vien chuan (khong boto3, khong rclone).

Ly do chon stdlib: VPS khong co aws/rclone/sqlite3 CLI; Python 3.14 co san; SigV4 chi ~40 dong,
kiem duoc bang vector thu cua AWS (lenh selftest); khong them phu thuoc nao can root.

Kho luu (store): R2 qua S3 API (R2_ACCOUNT_ID, R2_BUCKET, R2_ACCESS_KEY_ID, R2_SECRET_ACCESS_KEY,
tuy chon R2_ENDPOINT de thu voi may chu gia) HOAC thu muc cuc bo (--target DIR) de kiem thu khong can khoa.
Bi mat khong bao gio duoc in ra.
"""
import argparse
import contextlib
import datetime
import hashlib
import hmac
import http.client
import json
import os
import re
import shutil
import sqlite3
import sys
import urllib.parse
import xml.etree.ElementTree as ET

APP_DIR = os.environ.get("TN_APP_DIR", "/opt/truenest/app/current")
SAFE_KEY = re.compile(r"^[A-Za-z0-9._/-]+$")
DB_KEY_RE = re.compile(
    r"^(?P<env>[a-z0-9-]+)/(?P<kind>db|db-hourly)/"
    r"truenest-(?P=env)-(?P<d>\d{8})-(?P<t>\d{6})\.tar\.zst\.enc$"
)
HOST_KEY_RE = re.compile(r"^host/etc-truenest-(?P<d>\d{8})-(?P<t>\d{6})\.tar\.zst\.enc$")


# ---------------------------------------------------------------- SigV4
def _hmac(key, msg):
    return hmac.new(key, msg.encode(), hashlib.sha256).digest()


def sigv4_headers(method, host, path, query, headers, payload_hash, access_key, secret_key,
                  region, service, amzdate):
    """Tra ve dict header da ky. path da la dang URI-encoded; query la dict."""
    datestamp = amzdate[:8]
    hdrs = {k.lower(): str(v).strip() for k, v in headers.items()}
    hdrs["host"] = host
    hdrs["x-amz-date"] = amzdate
    if service == "s3":
        hdrs["x-amz-content-sha256"] = payload_hash
    names = sorted(hdrs)
    canon_headers = "".join("%s:%s\n" % (n, hdrs[n]) for n in names)
    signed = ";".join(names)
    canon_query = "&".join(
        "%s=%s" % (urllib.parse.quote(str(k), safe="-_.~"), urllib.parse.quote(str(v), safe="-_.~"))
        for k, v in sorted(query.items()))
    canon = "\n".join([method, path, canon_query, canon_headers, signed, payload_hash])
    scope = "%s/%s/%s/aws4_request" % (datestamp, region, service)
    to_sign = "\n".join(["AWS4-HMAC-SHA256", amzdate, scope, hashlib.sha256(canon.encode()).hexdigest()])
    k = _hmac(("AWS4" + secret_key).encode(), datestamp)
    for part in (region, service, "aws4_request"):
        k = _hmac(k, part)
    sig = hmac.new(k, to_sign.encode(), hashlib.sha256).hexdigest()
    hdrs["authorization"] = "AWS4-HMAC-SHA256 Credential=%s/%s, SignedHeaders=%s, Signature=%s" % (
        access_key, scope, signed, sig)
    return hdrs


def selftest():
    """Vector 'get-vanilla' trong bo thu SigV4 cua AWS."""
    h = sigv4_headers("GET", "example.amazonaws.com", "/", {}, {}, hashlib.sha256(b"").hexdigest(),
                      "AKIDEXAMPLE", "wJalrXUtnFEMI/K7MDENG+bPxRfiCYEXAMPLEKEY",
                      "us-east-1", "service", "20150830T123600Z")
    want = "5fa00fa31553b73ebf1942676e86291e8372ff2a2260956d9b8aae1d763fbf31"
    got = h["authorization"].rsplit("Signature=", 1)[1]
    print("sigv4 selftest:", "OK" if got == want else "FAIL got " + got)
    return 0 if got == want else 1


# ---------------------------------------------------------------- stores
class DirStore:
    def __init__(self, root):
        self.root = os.path.abspath(root)
        os.makedirs(self.root, exist_ok=True)

    def _p(self, key):
        if not SAFE_KEY.match(key) or ".." in key.split("/"):
            raise ValueError("key khong hop le: " + key)
        return os.path.join(self.root, *key.split("/"))

    def put(self, key, path):
        dst = self._p(key)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(path, dst + ".part")
        os.replace(dst + ".part", dst)

    def get(self, key, path):
        shutil.copyfile(self._p(key), path)

    def list(self, prefix):
        out = []
        for dp, _, fs in os.walk(self.root):
            for f in fs:
                if f.endswith(".part"):
                    continue
                full = os.path.join(dp, f)
                k = os.path.relpath(full, self.root).replace(os.sep, "/")
                if k.startswith(prefix):
                    out.append((k, os.path.getsize(full)))
        return sorted(out)

    def delete(self, key):
        with contextlib.suppress(FileNotFoundError):
            os.remove(self._p(key))


class S3Store:
    def __init__(self):
        need = ["R2_BUCKET", "R2_ACCESS_KEY_ID", "R2_SECRET_ACCESS_KEY"]
        miss = [n for n in need if not os.environ.get(n)]
        endpoint = os.environ.get("R2_ENDPOINT")
        if not endpoint:
            if not os.environ.get("R2_ACCOUNT_ID"):
                miss.append("R2_ACCOUNT_ID")
            endpoint = "https://%s.r2.cloudflarestorage.com" % os.environ.get("R2_ACCOUNT_ID", "")
        if miss:
            raise SystemExit("thieu bien R2: " + ", ".join(miss))
        u = urllib.parse.urlparse(endpoint)
        self.https = u.scheme == "https"
        self.host = u.netloc
        self.bucket = os.environ["R2_BUCKET"]
        self.ak = os.environ["R2_ACCESS_KEY_ID"]
        self.sk = os.environ["R2_SECRET_ACCESS_KEY"]

    def _req(self, method, key, query=None, body_path=None, out_path=None):
        query = query or {}
        path = "/" + self.bucket + ("/" + urllib.parse.quote(key, safe="/-_.~") if key else "")
        if body_path:
            h = hashlib.sha256()
            with open(body_path, "rb") as f:
                for chunk in iter(lambda: f.read(1 << 20), b""):
                    h.update(chunk)
            ph = h.hexdigest()
            size = os.path.getsize(body_path)
        else:
            ph, size = hashlib.sha256(b"").hexdigest(), 0
        amz = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        hdrs = sigv4_headers(method, self.host, path, query, {}, ph, self.ak, self.sk, "auto", "s3", amz)
        hdrs["content-length"] = str(size)
        qs = "&".join("%s=%s" % (urllib.parse.quote(k, safe="-_.~"), urllib.parse.quote(str(v), safe="-_.~"))
                      for k, v in sorted(query.items()))
        conn = (http.client.HTTPSConnection if self.https else http.client.HTTPConnection)(self.host, timeout=300)
        try:
            conn.putrequest(method, path + ("?" + qs if qs else ""), skip_host=True, skip_accept_encoding=True)
            for k, v in hdrs.items():
                conn.putheader(k, v)
            conn.endheaders()
            if body_path:
                with open(body_path, "rb") as f:
                    while True:
                        chunk = f.read(1 << 20)
                        if not chunk:
                            break
                        conn.send(chunk)
            resp = conn.getresponse()
            if out_path and resp.status == 200:
                with open(out_path, "wb") as f:
                    shutil.copyfileobj(resp, f)
                return resp.status, b""
            data = resp.read()
            if resp.status >= 300:
                msg = ""
                with contextlib.suppress(Exception):
                    root = ET.fromstring(data)
                    msg = " ".join((e.text or "") for e in root.iter() if e.tag in ("Code", "Message"))
                raise RuntimeError("S3 %s %s -> HTTP %d %s" % (method, key or "/", resp.status, msg))
            return resp.status, data
        finally:
            conn.close()

    def put(self, key, path):
        self._req("PUT", key, body_path=path)

    def get(self, key, path):
        self._req("GET", key, out_path=path)

    def delete(self, key):
        self._req("DELETE", key)

    def list(self, prefix):
        out, token = [], None
        while True:
            q = {"list-type": "2", "prefix": prefix}
            if token:
                q["continuation-token"] = token
            _, data = self._req("GET", "", query=q)
            root = ET.fromstring(data)
            ns = root.tag.split("}")[0] + "}" if root.tag.startswith("{") else ""
            for c in root.findall(ns + "Contents"):
                out.append((c.find(ns + "Key").text, int(c.find(ns + "Size").text)))
            if (root.findtext(ns + "IsTruncated") or "").lower() == "true":
                token = root.findtext(ns + "NextContinuationToken")
            else:
                return sorted(out)


def open_store(args):
    return DirStore(args.target) if args.target else S3Store()


# ---------------------------------------------------------------- snapshot / verify
def table_counts(conn):
    names = [r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")]
    return {n: conn.execute('SELECT COUNT(*) FROM "%s"' % n.replace('"', '""')).fetchone()[0] for n in names}


def verify_file(path, expected=None):
    with contextlib.closing(sqlite3.connect(path)) as c:
        res = c.execute("PRAGMA integrity_check").fetchone()[0]
        if res != "ok":
            raise RuntimeError("integrity_check: " + str(res))
        counts = table_counts(c)
    if expected is not None and counts != expected:
        diff = sorted(k for k in set(counts) | set(expected) if counts.get(k) != expected.get(k))
        raise RuntimeError("so hang lech o bang: " + ", ".join(diff))
    return counts


def _snap_one(src, dst):
    s = sqlite3.connect(src)
    try:
        s.execute("BEGIN")
        counts = table_counts(s)
        d = sqlite3.connect(dst)
        try:
            s.backup(d)
        finally:
            d.close()
    finally:
        s.close()
    verify_file(dst, counts)
    return counts


def cmd_snapshot(a):
    """Lay ban sao luu da verify. Uu tien tai dung scripts/backup_db.py cua bot (da verify + photo mirror)."""
    out = a.out
    os.makedirs(out, exist_ok=True)
    manifest = {"created": a.stamp, "env": a.env, "dbs": {}, "source": "own"}
    done = False
    if os.path.isdir(os.path.join(APP_DIR, "scripts")) and not a.own:
        sys.path.insert(0, APP_DIR)
        try:
            os.environ["BOT_DB_PATH"] = a.db
            from scripts import backup_db  # noqa: E402
            dest, counts, *_ = backup_db.backup_database(a.db, keep=backup_db.DEFAULT_KEEP)
            shutil.copyfile(dest, os.path.join(out, "broker_bot.db"))
            verify_file(os.path.join(out, "broker_bot.db"), counts)
            manifest["dbs"]["broker_bot.db"] = counts
            manifest["source"] = "scripts.backup_db"
            done = True
        except Exception as exc:  # noqa: BLE001
            print("canh bao: khong dung duoc scripts.backup_db (%s), dung ban sao rieng" % exc, file=sys.stderr)
    if not done:
        manifest["dbs"]["broker_bot.db"] = _snap_one(a.db, os.path.join(out, "broker_bot.db"))
    mc = os.path.join(os.path.dirname(os.path.abspath(a.db)), "market_cells.db")
    if os.path.isfile(mc):
        manifest["dbs"]["market_cells.db"] = _snap_one(mc, os.path.join(out, "market_cells.db"))
    with open(os.path.join(out, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1, sort_keys=True)
    rows = sum(sum(v.values()) for v in manifest["dbs"].values())
    print(json.dumps({"source": manifest["source"], "dbs": list(manifest["dbs"]), "rows": rows}))
    return 0


def cmd_verify(a):
    with open(os.path.join(a.dir, "manifest.json")) as f:
        m = json.load(f)
    bad = 0
    for name, exp in sorted(m["dbs"].items()):
        p = os.path.join(a.dir, name)
        try:
            counts = verify_file(p, exp)
            print("OK   %-16s %d bang, %d hang" % (name, len(counts), sum(counts.values())))
            for t, n in sorted(counts.items()):
                print("       %-30s %d" % (t, n))
        except Exception as exc:  # noqa: BLE001
            bad += 1
            print("LOI  %-16s %s" % (name, exc))
    return 1 if bad else 0


# ---------------------------------------------------------------- photos (tang dan)
PHOTO_OK = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,200}$")


def cmd_photos_new(a):
    """In ra (vao --list-out) ten anh chua gui theo tep trang thai; khong sua trang thai."""
    sent = set()
    if os.path.isfile(a.state):
        with open(a.state) as f:
            sent = {ln.rstrip("\n") for ln in f}
    names = []
    if os.path.isdir(a.dir):
        for e in sorted(os.scandir(a.dir), key=lambda e: e.name):
            if e.is_file(follow_symlinks=False) and PHOTO_OK.match(e.name):
                if "%s\t%d" % (e.name, e.stat().st_size) not in sent:
                    names.append(e.name)
    with open(a.list_out, "w") as f:
        f.write("".join(n + "\n" for n in names))
    print(len(names))
    return 0


def cmd_photos_commit(a):
    with open(a.list_in) as f:
        names = [ln.strip() for ln in f if ln.strip()]
    os.makedirs(os.path.dirname(os.path.abspath(a.state)), exist_ok=True)
    with open(a.state, "a") as f:
        for n in names:
            f.write("%s\t%d\n" % (n, os.path.getsize(os.path.join(a.dir, n))))
    return 0


# ---------------------------------------------------------------- store commands
def cmd_put(a):
    open_store(a).put(a.key, a.file)
    size = dict(open_store(a).list(a.key)).get(a.key)
    if size != os.path.getsize(a.file):
        print("LOI: kich thuoc tren kho (%s) khac tep cuc bo" % size, file=sys.stderr)
        return 1
    print("put", a.key, size)
    return 0


def cmd_get(a):
    open_store(a).get(a.key, a.file)
    return 0


def cmd_list(a):
    for k, s in open_store(a).list(a.prefix):
        print("%s\t%d" % (k, s))
    return 0


def cmd_pick(a):
    """Chon khoa ban DB: --date YYYYMMDD hoac moi nhat trong db va db-hourly."""
    st = open_store(a)
    keys = []
    # --date la giao dien cu cho ban dem; chi --latest (khong date) mo rong sang ban gio.
    for kind in (("db",) if a.date else ("db", "db-hourly")):
        keys.extend(k for k, _ in st.list("%s/%s/" % (a.env, kind)) if DB_KEY_RE.match(k))
    if a.date:
        keys = [k for k in keys if DB_KEY_RE.match(k).group("d") == a.date]
    if not keys:
        print("khong co ban sao luu phu hop", file=sys.stderr)
        return 1
    print(max(keys, key=lambda k: (DB_KEY_RE.match(k).group("d"),
                                   DB_KEY_RE.match(k).group("t"), k)))
    return 0


def cmd_prune(a):
    """Giu --keep ban moi nhat cua dung loai; khong cham tien to khac."""
    st = open_store(a)
    if a.kind == "host":
        prefix, pattern = "host/", HOST_KEY_RE
    else:
        prefix, pattern = "%s/%s/" % (a.env, a.kind), DB_KEY_RE
    keys = sorted(k for k, _ in st.list(prefix) if pattern.match(k))
    old = keys[:-a.keep] if a.keep > 0 and len(keys) > a.keep else []
    for k in old:
        if not a.dry_run:
            st.delete(k)
        print(("se xoa " if a.dry_run else "xoa ") + k)
    print("giu %d, xoa %d" % (len(keys) - len(old), len(old)))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--target", help="thu muc cuc bo thay R2 (kiem thu)")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("selftest").set_defaults(f=lambda a: selftest())
    s = sub.add_parser("snapshot")
    s.add_argument("--db", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--env", required=True)
    s.add_argument("--stamp", required=True)
    s.add_argument("--own", action="store_true", help="khong dung scripts.backup_db")
    s.set_defaults(f=cmd_snapshot)
    s = sub.add_parser("verify")
    s.add_argument("--dir", required=True)
    s.set_defaults(f=cmd_verify)
    s = sub.add_parser("photos-new")
    s.add_argument("--dir", required=True)
    s.add_argument("--state", required=True)
    s.add_argument("--list-out", required=True)
    s.set_defaults(f=cmd_photos_new)
    s = sub.add_parser("photos-commit")
    s.add_argument("--dir", required=True)
    s.add_argument("--state", required=True)
    s.add_argument("--list-in", required=True)
    s.set_defaults(f=cmd_photos_commit)
    for nm, fn in (("put", cmd_put), ("get", cmd_get)):
        s = sub.add_parser(nm)
        s.add_argument("--key", required=True)
        s.add_argument("--file", required=True)
        s.set_defaults(f=fn)
    s = sub.add_parser("list")
    s.add_argument("--prefix", default="")
    s.set_defaults(f=cmd_list)
    s = sub.add_parser("pick")
    s.add_argument("--env", required=True)
    s.add_argument("--date")
    s.set_defaults(f=cmd_pick)
    s = sub.add_parser("prune")
    s.add_argument("--env", required=True)
    s.add_argument("--keep", type=int, default=30)
    s.add_argument("--kind", choices=("db", "db-hourly", "host"), default="db")
    s.add_argument("--dry-run", action="store_true")
    s.set_defaults(f=cmd_prune)
    a = p.parse_args(argv)
    try:
        return a.f(a)
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001  (khong in traceback: tranh lo bien moi truong)
        print("LOI %s: %s" % (a.cmd, exc), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
