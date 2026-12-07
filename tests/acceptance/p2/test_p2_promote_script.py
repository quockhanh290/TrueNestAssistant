"""P2 test chap nhan — `deploy/vps/promote_staging_db.sh` (dac ta docs/plan/p2-dac-ta-chep-db-2026-12-07.md muc 2).
Viet truoc khi co code: phai DO cho toi khi Codex viet xong.

GIAO DIEN DA CHOT (Codex viet theo dung the nay):
  bash deploy/vps/promote_staging_db.sh --src staging --dst prod [--into DIR] [--dry-run] [--apply] [--overwrite]
Bien moi truong de chay sandbox (mac dinh la gia tri that tren VPS):
  TN_VAR        thay /var/lib/truenest (nguon = $TN_VAR/staging, dich = $TN_VAR/prod)
  TN_SYSTEMCTL  lenh thay systemctl; script hoi trang thai bang `$TN_SYSTEMCTL is-active [--quiet] <unit>`
                (thoat 0 = active). Test gia bang tep bash ghi o duoi.
  TN_PY         python dung de chay scripts/backup_db.py, promote_fixup.py, `-m db.migrate`
  TN_APP        thu muc code chua db/, scripts/, deploy/ (test dat = chinh repo)
Hanh vi duoc ghim:
  - Mac dinh (khong co co) va --dry-run: thoat 0, in bao cao; khong doi tep nao duoi TN_VAR, tru thu muc
    $TN_VAR/staging/backups/ (buoc 1 dung backup_database() von ghi vao do).
  - --into DIR: ket qua o DIR/broker_bot.db + DIR/photos/; chay duoc ca khi dich vu staging/prod dang active
    (dien tap T-3); khong dung toi $TN_VAR/prod; DB nguon khong doi mot byte.
  - --apply: tu choi (thoat 1, in ten dich vu) khi mot trong truenest-bot@prod, truenest-web@prod,
    truenest-renter@prod, truenest-bot@staging, truenest-renter@staging con active; tu choi khi
    $TN_VAR/prod/broker_bot.db da co va khong rong ma thieu --overwrite. Tu choi thi khong ghi gi vao $TN_VAR/prod.
  - Anh: chep du $TN_VAR/staging/photos (ca .thumb.jpg); khong chep bridge/, bridge_inbox/, backups/, logs/.
  - Script khong tu start/restart dich vu.
  - Khong in gia tri bi mat (vd GROUPGATE_INVITE_LINK) — chi in ten khoa settings.
Moi truong test: can bash (Git Bash tren Windows; khong dung bash cua WSL). Thieu bash -> skip co ly do.
Thieu rsync (Git Bash khong co) -> test dat mot rsync gia (cp -a, bo qua --exclude) vao PATH; tren VPS dung rsync that.
Chua thu thanh cong --apply (can chown truenest, chi lam o dien tap tren VPS).
"""
import os
import pathlib
import shutil
import sqlite3
import stat
import subprocess
import sys

import pytest

import p2_seed as S

SCRIPT = S.ROOT / "deploy" / "vps" / "promote_staging_db.sh"
SERVICES = ["truenest-bot@prod", "truenest-web@prod", "truenest-renter@prod",
            "truenest-bot@staging", "truenest-renter@staging"]
PHOTO_FILES = {"a.jpg": b"A" * 64, "a.thumb.jpg": b"a" * 16, "d.jpg": b"D" * 64, "d.thumb.jpg": b"d" * 16,
               "e.jpg": b"E" * 32}
MARKERS = {"bridge/zalo-session-marker.json": b"{}", "bridge_inbox/inbox-marker.json": b"{}",
           "logs/bot-marker.log": b"log", "backups/backups-marker.txt": b"old"}

FAKE_SYSTEMCTL = r'''#!/usr/bin/env bash
# systemctl gia cho test P2: unit trong $TN_FAKE_ACTIVE la active, con lai inactive.
echo "$*" >> "$TN_FAKE_LOG"
cmd=""; quiet=0; units=()
for a in "$@"; do
  case "$a" in
    --quiet|-q) quiet=1 ;;
    -*) ;;
    *) if [ -z "$cmd" ]; then cmd="$a"; else units+=("$a"); fi ;;
  esac
done
if [ "$cmd" = "is-active" ]; then
  rc=0
  for u in "${units[@]}"; do
    u="${u%.service}"
    if [[ " $TN_FAKE_ACTIVE " == *" $u "* ]]; then [ $quiet = 1 ] || echo active
    else [ $quiet = 1 ] || echo inactive; rc=3; fi
  done
  exit $rc
fi
exit 0
'''

FAKE_RSYNC = r'''#!/usr/bin/env bash
# rsync gia (chi dung khi may test khong co rsync): rsync [-opts] [--exclude X] SRC DST -> cp -a
args=(); skip=0
for a in "$@"; do
  if [ $skip = 1 ]; then skip=0; continue; fi
  case "$a" in
    --exclude|--include|--chown|--chmod|--filter) skip=1 ;;
    -*) ;;
    *) args+=("$a") ;;
  esac
done
n=${#args[@]}; src="${args[$((n-2))]}"; dst="${args[$((n-1))]}"
mkdir -p "$dst"
if [[ "$src" == */ ]]; then cp -a "$src". "$dst"; else cp -a "$src" "$dst"; fi
'''


def _bash():
    if sys.platform == "win32":
        for cand in (r"C:\Program Files\Git\bin\bash.exe", r"C:\Program Files\Git\usr\bin\bash.exe"):
            if os.path.exists(cand):
                return cand
        found = shutil.which("bash")
        if found and "system32" not in found.lower():
            return found
        return None
    return shutil.which("bash")


BASH = _bash()
pytestmark = pytest.mark.skipif(BASH is None, reason="khong tim thay bash (Git Bash tren Windows); test script P2 can bash")


def _fwd(p):
    return str(p).replace("\\", "/")


def _write_exec(path, text):
    path.write_text(text, encoding="utf-8", newline="\n")
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


@pytest.fixture(scope="module")
def template_db(tmp_path_factory):
    path = tmp_path_factory.mktemp("p2tpl_sh") / "broker_bot.db"
    S.build_seeded_db(path)
    return path


def make_sandbox(root, template_db):
    var = root / "var"
    st = var / "staging"
    (st / "photos").mkdir(parents=True)
    (var / "prod").mkdir(parents=True)
    shutil.copyfile(template_db, st / "broker_bot.db")
    for name, data in PHOTO_FILES.items():
        (st / "photos" / name).write_bytes(data)
    for rel, data in MARKERS.items():
        p = st / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    tools = root / "tools"
    tools.mkdir()
    _write_exec(tools / "systemctl-fake", FAKE_SYSTEMCTL)
    if shutil.which("rsync") is None:
        _write_exec(tools / "rsync", FAKE_RSYNC)
    return var, tools


def run(var, tools, args, active=(), timeout=50):
    if not SCRIPT.exists():
        pytest.fail(f"chua co {SCRIPT.relative_to(S.ROOT)} (P2 chua code)")
    log = tools / "systemctl.log"
    env = dict(os.environ)
    env.update({
        "TN_VAR": _fwd(var), "TN_SYSTEMCTL": _fwd(tools / "systemctl-fake"), "TN_PY": _fwd(sys.executable),
        "TN_APP": _fwd(S.ROOT), "TN_FAKE_ACTIVE": " ".join(active), "TN_FAKE_LOG": _fwd(log),
        "BOT_DB_PATH": str(var / "staging" / "broker_bot.db"), "PYTHONIOENCODING": "utf-8",
        "PATH": str(tools) + os.pathsep + env.get("PATH", ""),
    })
    r = subprocess.run([BASH, _fwd(SCRIPT), "--src", "staging", "--dst", "prod", *args], cwd=str(S.ROOT), env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    r.out = (r.stdout or "") + (r.stderr or "")
    r.calls = log.read_text(encoding="utf-8").splitlines() if log.exists() else []
    return r


def tree(var, skip_staging_backups=True):
    out = {}
    for p in sorted(pathlib.Path(var).rglob("*")):
        rel = p.relative_to(var).as_posix()
        if skip_staging_backups and (rel == "staging/backups" or rel.startswith("staging/backups/")):
            continue
        out[rel] = S.sha256(p) if p.is_file() else "<dir>"
    return out


# ---- tu choi --apply ---------------------------------------------------------------------------------------------

@pytest.mark.parametrize("unit", SERVICES)
def test_apply_refuses_while_a_prod_or_staging_service_is_active(tmp_path, template_db, unit):
    var, tools = make_sandbox(tmp_path, template_db)
    before = tree(var)
    r = run(var, tools, ["--apply"], active=[unit])
    assert r.returncode == 1, r.out
    assert unit in r.out, "phai in ten dich vu con chay"
    assert any("is-active" in c for c in r.calls), "phai hoi trang thai dich vu qua TN_SYSTEMCTL"
    assert tree(var) == before
    assert list((var / "prod").iterdir()) == []


def test_apply_refuses_when_prod_db_exists_without_overwrite(tmp_path, template_db):
    var, tools = make_sandbox(tmp_path, template_db)
    existing = var / "prod" / "broker_bot.db"
    c = sqlite3.connect(str(existing))
    c.execute("CREATE TABLE marker (x)")
    c.execute("INSERT INTO marker VALUES (1)")
    c.commit()
    c.close()
    before = tree(var)
    r = run(var, tools, ["--apply"], active=[])
    assert r.returncode == 1, r.out
    assert "--overwrite" in r.out
    assert tree(var) == before, "khong doi ten/ghi de DB prod khi thieu --overwrite"


# ---- dry-run -----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("flags", [[], ["--dry-run"]], ids=["default", "explicit_dry_run"])
def test_dry_run_writes_nothing_outside_tmp_and_prints_report(tmp_path, template_db, flags):
    var, tools = make_sandbox(tmp_path, template_db)
    before = tree(var)
    r = run(var, tools, flags, active=[])
    assert r.returncode == 0, r.out
    assert tree(var) == before
    assert S.ONLY_FILE_ID_LISTING in r.out, "phai in danh sach can co anh chi co file_id"
    assert "GROUPGATE_INVITE_LINK" in r.out, "phai in khoa settings co mat"
    assert S.GROUPGATE_LINK not in r.out, "khong in gia tri bi mat"


# ---- --into DIR (dien tap) ----------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def rehearsal(tmp_path_factory, template_db):
    if not SCRIPT.exists():
        return {"missing": True}
    root = tmp_path_factory.mktemp("p2into")
    var, tools = make_sandbox(root, template_db)
    (var / "scratch").mkdir()
    into = var / "scratch" / "promote-test"
    src_sha = S.sha256(var / "staging" / "broker_bot.db")
    prod_before = tree(var / "prod")
    r = run(var, tools, ["--into", _fwd(into)], active=SERVICES)
    return {"r": r, "var": var, "into": into, "src_sha": src_sha, "prod_before": prod_before}


def _into_ok(reh):
    if reh.get("missing"):
        pytest.fail(f"chua co {SCRIPT.relative_to(S.ROOT)} (P2 chua code)")
    assert reh["r"].returncode == 0, reh["r"].out
    db = reh["into"] / "broker_bot.db"
    assert db.exists(), "--into phai ghi DIR/broker_bot.db"
    return db


def test_into_leaves_source_db_and_prod_dir_untouched(rehearsal):
    _into_ok(rehearsal)
    var = rehearsal["var"]
    assert S.sha256(var / "staging" / "broker_bot.db") == rehearsal["src_sha"], "DB nguon bi sua"
    assert tree(var / "prod") == rehearsal["prod_before"]
    starts = [c for c in rehearsal["r"].calls if c.split()[:1] in (["start"], ["restart"])]
    assert starts == [], "script khong duoc tu start/restart dich vu"


def test_into_result_has_no_pending_queue_and_photo_rules_applied(rehearsal):
    db = _into_ok(rehearsal)
    with sqlite3.connect(str(db)) as c:
        assert c.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        assert c.execute("SELECT COUNT(*) FROM outbox_notifications WHERE sent_at IS NULL").fetchone()[0] == 0
        assert c.execute("SELECT COUNT(*) FROM outbox_notifications").fetchone()[0] == 3
        assert c.execute("SELECT COUNT(*) FROM send_queue WHERE status='queued'").fetchone()[0] == 0
        assert c.execute("SELECT COUNT(*) FROM pending_asks WHERE closed_at IS NULL").fetchone()[0] == 0
        assert c.execute("SELECT COUNT(*) FROM bot_user_state").fetchone()[0] == 0
        assert c.execute("SELECT COUNT(*) FROM broker_bot_blocked").fetchone()[0] == 0
        checked = 0
        for lid in S.LISTING_PHOTOS:
            entries, _ = S.listing_entries(c, lid)
            for e in entries:
                if e.get("web_url"):
                    checked += 1
                    assert not e.get("telegram_file_id"), (lid, e)
        assert checked == 5


def test_into_keeps_reminder_log_version_mark_settings_pilot_and_open_renter_requests(rehearsal):
    db = _into_ok(rehearsal)
    src = rehearsal["var"] / "staging" / "broker_bot.db"
    with sqlite3.connect(str(src)) as a, sqlite3.connect(str(db)) as b:
        for table in ("reminder_log", "ops_counters", "settings", "pilot_mode", "renter_requests"):
            before = S.dump(a, table)
            assert before[1], table
            assert S.dump(b, table) == before, f"{table} phai giu nguyen"


def test_into_row_counts_match_source_except_cleared_tables(rehearsal):
    db = _into_ok(rehearsal)
    src = rehearsal["var"] / "staging" / "broker_bot.db"
    with sqlite3.connect(str(src)) as a, sqlite3.connect(str(db)) as b:
        ca, cb = S.counts(a), S.counts(b)
    assert len(ca) > 100
    missing = sorted(set(ca) - set(cb))
    assert missing == [], missing
    diff = {t: (ca[t], cb[t]) for t in ca if ca[t] != cb[t]}
    assert set(diff) <= S.CLEARED, diff
    assert all(cb[t] < ca[t] for t in diff), diff


def test_into_copies_all_photos_including_thumbs(rehearsal):
    _into_ok(rehearsal)
    photos = rehearsal["into"] / "photos"
    assert photos.is_dir(), "--into phai co DIR/photos"
    got = {p.name: p.read_bytes() for p in photos.iterdir() if p.is_file()}
    assert got == PHOTO_FILES


def test_into_does_not_copy_bridge_inbox_logs_or_backups(rehearsal):
    _into_ok(rehearsal)
    names = {p.name for p in rehearsal["into"].rglob("*")}
    assert names, "DIR khong duoc rong"
    leaked = sorted(pathlib.PurePosixPath(m).name for m in MARKERS if pathlib.PurePosixPath(m).name in names)
    assert leaked == [], leaked
    assert not (rehearsal["into"] / "bridge").exists()
    assert not (rehearsal["into"] / "bridge_inbox").exists()


# ---- khong dung vung sao luu cua nguon (loi phat hien khi dien tap VPS 07/12) -------------------------------------
# Dien tap 07/12 15:34: buoc chup nguon dung backup_database() nen tao broker_bot.daily-<gio>.db trong staging/backups
# va tia theo giu-14 -> moi lan chay day mat 1 ban daily cu nhat. Luat moi: script chi ghi vao thu muc lam viec rieng,
# staging/backups giu nguyen tung byte (ke ca khi da co du 14 ban daily).

def _seed_daily_backups(var, n=14):
    b = var / "staging" / "backups"
    b.mkdir(parents=True, exist_ok=True)
    for i in range(n):
        (b / f"broker_bot.daily-202611{10 + i:02d}-030000.db").write_bytes(b"daily-%d" % i)


@pytest.mark.parametrize("flags", [["--dry-run"], ["--into", "@INTO@"]], ids=["dry_run", "into"])
def test_source_backups_folder_is_byte_identical_after_run(tmp_path, template_db, flags):
    var, tools = make_sandbox(tmp_path, template_db)
    _seed_daily_backups(var)
    into = var / "scratch" / "promote-test"
    args = [_fwd(into) if a == "@INTO@" else a for a in flags]
    before = tree(var / "staging" / "backups", skip_staging_backups=False)
    assert len([k for k in before if "daily-" in k]) == 14
    r = run(var, tools, args, active=SERVICES)
    assert r.returncode == 0, r.out
    after = tree(var / "staging" / "backups", skip_staging_backups=False)
    assert after == before, "script khong duoc tao/xoa/tia tep trong staging/backups (mat ban daily)"
