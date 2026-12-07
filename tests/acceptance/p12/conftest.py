"""Ha tang chung cho test chap nhan P12 (phuc hoi nguoi khi VPS chet).

Nguon chan ly: docs/plan/p12-dac-ta-phuc-hoi-2026-12-07.md.

Cach chay script bash
---------------------
Script deploy/vps/*.sh can bash + flock + openssl + tar + python3 (+ zstd). Git Bash tren Windows
khong co flock/zstd, nen tren Windows test chay trong WSL (``wsl.exe -e bash -s``), tren Linux chay
``bash -s`` truc tiep. Thieu ca hai -> skip co ly do. Neu may khong co zstd that, test dat mot shim
``zstd`` (python3, nen "dong nhat": chep nguyen byte) vao PATH: hanh vi sao luu/khoi phuc khong doi,
chi khong nen that.

Moi test co mot thu muc sandbox rieng trong /tmp cua may chay bash (khong o /mnt/<o dia> vi drvfs
khong giu quyen 600 ma check_key doi hoi). Script trong deploy/vps/ duoc chep vao ``$R/bin`` (bo CR).

Giao dien bien moi truong ma code PHAI ton trong (de chay trong sandbox):
  TN_ETC        thay /etc/truenest  (backup.key, r2.env, *.env; nguon cua goi bi mat host/)
  TN_VAR        thay /var/lib/truenest
  TN_ROOT       thay /opt/truenest
  TN_PYTHON     python dung cho r2_tool.py
  TN_APP_DIR    app hien hanh (o day tro vao thu muc khong ton tai -> snapshot tu lam)
  TMPDIR        thu muc tam
  TN_REBUILD_DIR  (MOI, cho rebuild_host.sh) thay /root/rebuild: noi Khanh dan backup.key + r2.env
--target DIR cua backup_r2.sh / restore_r2.sh: thu muc thay R2 (co che da co).
"""
from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import unicodedata
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
# P12_VPS_DIR: chi de kiem chinh bo test tren ban nguyen mau; binh thuong khong dat.
VPS = Path(os.environ.get("P12_VPS_DIR") or (REPO / "deploy" / "vps"))

ZSTD_SHIM = r'''#!/usr/bin/env python3
# shim zstd cho test P12 (may khong co zstd that): "nen" dong nhat, chep nguyen byte.
import sys
a = sys.argv[1:]
d = False; out = None; to_stdout = False; files = []
i = 0
while i < len(a):
    x = a[i]
    if x in ("-d", "--decompress", "--uncompress"):
        d = True
    elif x in ("-c", "--stdout"):
        to_stdout = True
    elif x == "-o":
        out = a[i + 1]; i += 1
    elif x.startswith("-o") and len(x) > 2 and not x.startswith("--"):
        out = x[2:]
    elif x == "-":
        files.append(x)
    elif x.startswith("--"):
        pass
    elif x.startswith("-"):
        body = x[1:]
        if not body[:1].isdigit() and not body.startswith("T"):
            if "d" in body: d = True
            if "c" in body: to_stdout = True
    else:
        files.append(x)
    i += 1
src = files[0] if files and files[0] != "-" else None
inp = open(src, "rb") if src else sys.stdin.buffer
if out:
    o = open(out, "wb")
elif to_stdout or not src:
    o = sys.stdout.buffer
else:
    o = open(src[:-4] if (d and src.endswith(".zst")) else src + ".zst", "wb")
while True:
    b = inp.read(1 << 16)
    if not b:
        break
    o.write(b)
o.flush()
'''


def norm(s: str) -> str:
    """Bo dau tieng Viet + chu thuong: log co the viet 'bo qua' hoac 'bỏ qua'."""
    s = s.replace("đ", "d").replace("Đ", "D")
    s = unicodedata.normalize("NFD", s)
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()


class Res:
    def __init__(self, rc, out, err):
        self.rc, self.out, self.err = rc, out, err

    @property
    def both(self):
        return self.out + "\n" + self.err

    def __repr__(self):
        return "rc=%s\n--- out ---\n%s\n--- err ---\n%s" % (self.rc, self.out[-3000:], self.err[-3000:])


def _to_posix(p: Path, wsl: bool) -> str:
    s = str(p)
    if wsl and len(s) > 1 and s[1] == ":":
        return "/mnt/" + s[0].lower() + s[2:].replace("\\", "/")
    return s.replace("\\", "/")


class Runner:
    def __init__(self, argv, wsl):
        self.argv, self.wsl = argv, wsl

    def sh(self, script: str, timeout: float = 25) -> Res:
        p = subprocess.run(self.argv, input=script.encode("utf-8"), capture_output=True, timeout=timeout)
        return Res(p.returncode, p.stdout.decode("utf-8", "replace"), p.stderr.decode("utf-8", "replace"))


_RUNNER = None
_RUNNER_WHY = ""


def _find_runner():
    global _RUNNER, _RUNNER_WHY
    if _RUNNER is not None or _RUNNER_WHY:
        return _RUNNER
    probe = "command -v flock && command -v openssl && command -v tar && command -v python3 && command -v sha256sum\n"
    cands = []
    if os.name == "nt":
        w = shutil.which("wsl.exe") or shutil.which("wsl")
        if w:
            cands.append(([w, "-e", "bash", "-s"], True))
    else:
        b = shutil.which("bash")
        if b:
            cands.append(([b, "-s"], False))
    for argv, wsl in cands:
        try:
            r = Runner(argv, wsl).sh(probe, timeout=30)
        except Exception as exc:  # noqa: BLE001
            _RUNNER_WHY = "khong chay duoc %s: %s" % (argv[0], exc)
            continue
        if r.rc == 0:
            _RUNNER = Runner(argv, wsl)
            return _RUNNER
        _RUNNER_WHY = "bash thieu flock/openssl/tar/python3/sha256sum: " + r.both[-300:]
    if not _RUNNER_WHY:
        _RUNNER_WHY = "khong co bash POSIX (Windows can WSL co flock/openssl/tar/python3)"
    return None


class Sandbox:
    """Mot may VPS gia trong /tmp: $R/etc, $R/var/<env>, $R/r2 (thay R2), $R/bin (script)."""

    norm = staticmethod(norm)

    def __init__(self, runner: Runner):
        self.r = runner
        repo = _to_posix(VPS, runner.wsl)
        res = runner.sh(
            "set -e\nR=$(mktemp -d /tmp/p12.XXXXXX)\n"
            "mkdir -p $R/bin $R/etc $R/var $R/r2 $R/tmp $R/shimbin $R/noapp_parent\n"
            "find %s -maxdepth 1 -type f -exec cp {} $R/bin/ \\;\n"
            "sed -i 's/\\r$//' $R/bin/*\n"
            "chmod +x $R/bin/*.sh $R/bin/*.py 2>/dev/null || true\n"
            "echo $R\n" % shlex.quote(repo))
        assert res.rc == 0, res
        self.root = res.out.strip().splitlines()[-1]
        assert self.root.startswith("/tmp/p12."), res
        self.shim_zstd = False
        r = self.sh("command -v zstd || true")
        if not r.out.strip():
            self.write("shimbin/zstd", ZSTD_SHIM, mode="755")
            self.shim_zstd = True

    # ---- shell
    def prefix(self) -> str:
        return (
            "export R=%s\n"
            'export TN_ETC="$R/etc" TN_VAR="$R/var" TN_ROOT="$R/opt" TN_APP_DIR="$R/noapp_parent/noapp"\n'
            'export TN_PYTHON="$(command -v python3)" TMPDIR="$R/tmp" PATH="$R/shimbin:$PATH"\n'
            "unset BOT_DB_PATH TRUENEST_LOG_DIR TN_BACKUP_KEY TN_R2_ENV R2_TOOL TN_REBUILD_DIR\n"
            'cd "$R"\n' % shlex.quote(self.root))

    def sh(self, script: str, timeout: float = 25) -> Res:
        return self.r.sh(self.prefix() + script, timeout=timeout)

    def ok(self, script: str, timeout: float = 25) -> str:
        res = self.sh("set -e\n" + script, timeout=timeout)
        assert res.rc == 0, res
        return res.out

    def write(self, rel: str, text: str, mode: str = "644"):
        self.ok("mkdir -p \"$(dirname %s)\"\ncat > %s <<'P12EOF'\n%s\nP12EOF\nchmod %s %s\n"
                % (shlex.quote(rel), shlex.quote(rel), text, mode, shlex.quote(rel)))

    def files(self, rel: str) -> list[str]:
        """Ten tep (khong de quy) trong $R/<rel>; [] neu thu muc khong co."""
        out = self.ok("[ -d %s ] && find %s -maxdepth 1 -type f -printf '%%f\\n' | sort || true"
                      % (shlex.quote(rel), shlex.quote(rel)))
        return [x for x in out.splitlines() if x.strip()]

    def read(self, rel: str) -> str:
        return self.ok("cat %s" % shlex.quote(rel))

    def exists(self, rel: str) -> bool:
        return self.sh("[ -e %s ]" % shlex.quote(rel)).rc == 0

    # ---- dung may gia
    def make_env(self, env="staging", rows=3, photos=None):
        self.ok(
            "mkdir -p var/{e}/backups var/{e}/logs var/{e}/photos\n"
            "python3 - <<'PY'\n"
            "import sqlite3\n"
            "c = sqlite3.connect('var/{e}/broker_bot.db')\n"
            "c.execute('create table if not exists t (x integer)')\n"
            "c.executemany('insert into t values (?)', [(i,) for i in range({n})])\n"
            "c.commit(); c.close()\n"
            "PY\n".format(e=env, n=rows))
        for name, content in (photos or {}).items():
            self.write("var/%s/photos/%s" % (env, name), content)

    def add_rows(self, env="staging", n=1):
        self.ok("python3 -c \"import sqlite3;c=sqlite3.connect('var/%s/broker_bot.db');"
                "c.executemany('insert into t values (?)',[(9,)]*%d);c.commit()\"" % (env, n))

    def make_etc(self):
        """/etc/truenest gia: gia tri bi mat de nhan ra (FAKEVAL_*), ten bien de nhan ra (TN_FAKE_VARNAME_*)."""
        self.ok(
            "head -c 48 /dev/urandom | base64 | tr -d '\\n=+/' > etc/backup.key\n"
            "chmod 600 etc/backup.key\n"
            "printf 'R2_ACCOUNT_ID=FAKEVAL_ACCT_4R\\nR2_BUCKET=FAKEVAL_BUCKET_8M\\n"
            "R2_ACCESS_KEY_ID=FAKEVAL_AKID_7Q\\nR2_SECRET_ACCESS_KEY=FAKEVAL_R2SECRET_9Z\\n' > etc/r2.env\n"
            "printf 'TN_FAKE_VARNAME_K3=FAKEVAL_TGTOKEN_5X\\nTRUENEST_ENV=prod\\n' > etc/prod.env\n"
            "printf 'TN_FAKE_VARNAME_S1=FAKEVAL_STAGING_2P\\n' > etc/staging.env\n"
            "printf 'TN_FAKE_VARNAME_O2=FAKEVAL_OPS_6W\\n' > etc/ops.env\n"
            "printf 'OLD=FAKEVAL_OLDBAK_1B\\n' > etc/prod.env.bak-20261201\n"
            "printf 'OLD=FAKEVAL_OLDBAK_2B\\n' > etc/r2.env.bak\n"
            "ln -s backup.key etc/link-to-backup.key\n"
            "ln etc/backup.key etc/master.key\n"
            "chmod 640 etc/*.env etc/*.bak* 2>/dev/null || true\n")
        return self.read("etc/backup.key").strip()

    def backup(self, *args, env="staging", extra_env="", timeout=25) -> Res:
        a = " ".join(shlex.quote(x) for x in args)
        return self.sh('%s bash "$R/bin/backup_r2.sh" %s --target "$R/r2" %s\n' % (extra_env, env, a),
                       timeout=timeout)

    def restore(self, *args, env="staging", timeout=25) -> Res:
        a = " ".join(shlex.quote(x) for x in args)
        return self.sh('bash "$R/bin/restore_r2.sh" %s --target "$R/r2" %s\n' % (env, a), timeout=timeout)

    def fake_keys(self, prefix: str, names: list[str]):
        """Tao doi tuong gia tren 'R2' (noi dung khong quan trong voi luat tia)."""
        script = "mkdir -p r2/%s\n" % prefix + "".join(
            "printf x > r2/%s/%s\n" % (prefix, n) for n in names)
        self.ok(script)

    def decrypt_list(self, rel_enc: str, extract_to: str | None = None) -> str:
        """Giai ma goi bang ham dec cua r2_lib.sh, in `tar -tvf`; tuy chon giai ra thu muc."""
        ex = ""
        if extract_to:
            ex = 'mkdir -p %s && tar -C %s -xf "$W/x.tar"\n' % (extract_to, extract_to)
        return self.ok(
            ". \"$R/bin/r2_lib.sh\"\nW=$(mktemp -d)\n"
            'dec %s "$W/x.zst"\nzstd -dq "$W/x.zst" -o "$W/x.tar"\ntar -tvf "$W/x.tar"\n%s'
            % (shlex.quote(rel_enc), ex))

    def cleanup(self):
        if self.root.startswith("/tmp/p12."):
            self.r.sh("rm -rf %s\n" % shlex.quote(self.root), timeout=30)


@pytest.fixture
def sbx():
    runner = _find_runner()
    if runner is None:
        pytest.skip("P12 can bash POSIX co flock/openssl/tar/python3: " + _RUNNER_WHY)
    s = Sandbox(runner)
    try:
        yield s
    finally:
        s.cleanup()
