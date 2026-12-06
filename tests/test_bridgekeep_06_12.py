"""BRIDGEKEEP 06/12: deploy khong dung cau Zalo/WhatsApp khi ma cau khong doi; dong log msgio vao/ra cua hai cau."""
import importlib
import io
import json
import logging
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
DEPLOY = (ROOT / "deploy" / "vps" / "deploy.sh").read_text(encoding="utf-8")
sys.path.insert(0, str(ROOT / "deploy" / "vps"))
import bridge_deps as BD  # noqa: E402

sys.path.remove(str(ROOT / "deploy" / "vps"))


# ------------------------------------------------------------------ bridge_deps: tap tep cau nap
def _release(base: Path, name: str) -> Path:
    r = base / name
    files = {
        "whatsapp_bridge/bridge.py": "import batch\nfrom db import core\nimport bridge_save\n"
                                     "def f():\n    from db.lazy import x\n",
        "whatsapp_bridge/batch.py": "import re\n",
        "zalo_bridge/save_cli.py": "import bridge_save\nfrom db import bridge as b\n",
        "zalo_bridge/db_cli.py": "from db import zalo\n",
        "zalo_bridge/bridge.js": "require('./core.js')\n",
        "zalo_bridge/core.js": "//\n",
        "zalo_bridge/test_core.js": "//\n",
        "zalo_bridge/package.json": "{}\n",
        "zalo_bridge/package-lock.json": "{}\n",
        "bridge_save.py": "import importlib\nm = importlib.import_module('intake.relay')\n",
        "intake/__init__.py": "",
        "intake/relay.py": "from . import helper\n",
        "intake/helper.py": "X = 1\n",
        "db/__init__.py": "",
        "db/core.py": "",
        "db/lazy.py": "x = 1\n",
        "db/bridge.py": "",
        "db/zalo.py": "y = __import__('db.zcache')\n",
        "db/zcache.py": "",
        "db/migrate.py": "",
        "webapp/server.py": "import bot\n",
        "bot.py": "",
        "requirements.txt": "x==1\n",
        "deploy/vps/truenest-zalo@.service": "[Unit]\n",
        "deploy/vps/truenest-wa@.service": "[Unit]\n",
        "docs/x.md": "doc\n",
    }
    for rel, body in files.items():
        p = r / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")
    return r


@pytest.fixture
def two(tmp_path):
    return _release(tmp_path, "aaa"), _release(tmp_path, "bbb")


def _edit(root: Path, rel: str, body: str = "# doi\n"):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(p.read_text(encoding="utf-8") + body if p.exists() else body, encoding="utf-8")


def test_unchanged_release_keeps_both_bridges(two):
    old, new = two
    assert BD.changed(str(old), str(new), "zalo") == []
    assert BD.changed(str(old), str(new), "wa") == []


@pytest.mark.parametrize("rel", ["webapp/server.py", "bot.py", "docs/x.md", "zalo_bridge/test_core.js"])
def test_change_outside_bridge_files_keeps_bridges(two, rel):
    old, new = two
    _edit(new, rel)
    assert BD.changed(str(old), str(new), "zalo") == []
    assert BD.changed(str(old), str(new), "wa") == []


@pytest.mark.parametrize("rel,zalo,wa", [
    ("whatsapp_bridge/batch.py", False, True),          # module ngang hang cua cau WA
    ("db/lazy.py", False, True),                        # import trong ham
    ("db/core.py", False, True),
    ("intake/helper.py", True, True),                   # importlib chuoi hang -> import tuong doi
    ("db/zcache.py", True, False),                      # __import__("db.zcache")
    ("zalo_bridge/core.js", True, False),
    ("zalo_bridge/package-lock.json", True, False),
    ("requirements.txt", True, True),
    ("db/migrate.py", True, True),
    ("deploy/vps/truenest-zalo@.service", True, False),
    ("deploy/vps/truenest-wa@.service", False, True),
])
def test_change_in_bridge_files_restarts_only_that_bridge(two, rel, zalo, wa):
    old, new = two
    _edit(new, rel)
    assert (rel in BD.changed(str(old), str(new), "zalo")) is zalo
    assert (rel in BD.changed(str(old), str(new), "wa")) is wa


def test_new_import_added_in_new_release_is_compared(two):
    old, new = two
    _edit(new, "whatsapp_bridge/batch.py", "import extra_mod\n")
    (new / "extra_mod.py").write_text("z = 1\n", encoding="utf-8")
    ch = BD.changed(str(old), str(new), "wa")
    assert "whatsapp_bridge/batch.py" in ch and "extra_mod.py" in ch


def test_file_removed_in_new_release_counts_as_change(two):
    old, new = two
    (new / "zalo_bridge" / "core.js").unlink()
    assert "zalo_bridge/core.js" in BD.changed(str(old), str(new), "zalo")


def test_cli_missing_release_dir_says_restart(two, tmp_path, capsys):
    old, _new = two
    assert BD.main(["changed", str(old), str(tmp_path / "nope"), "wa"]) == 0
    assert capsys.readouterr().out.strip() != ""          # khong rong -> deploy.sh khoi dong lai
    assert BD.main(["changed", str(old), str(old), "wa"]) == 0
    assert capsys.readouterr().out == ""
    assert BD.main(["changed", str(old), str(old), "xx"]) == 2


def test_real_repo_sets_cover_bridge_entry_points_and_skip_unrelated():
    z = BD.files(str(ROOT), "zalo")
    w = BD.files(str(ROOT), "wa")
    for rel in ("zalo_bridge/bridge.js", "zalo_bridge/msgio.js", "zalo_bridge/save_cli.py",
                "zalo_bridge/db_cli.py", "zalo_bridge/package-lock.json", "bridge_save.py", "db/core.py"):
        assert rel in z, rel
    for rel in ("whatsapp_bridge/bridge.py", "whatsapp_bridge/batch.py", "bridge_save.py",
                "intake/bridge_relay.py", "db/whatsapp.py", "deploy/vps/truenest-wa@.service"):
        assert rel in w, rel
    assert not any(r.startswith(("tests/", "docs/", "webapp/static/")) for r in z | w)
    assert not any(r.startswith("zalo_bridge/test_") for r in z)


# ------------------------------------------------------------------ deploy.sh
def _block(start: str, end: str) -> str:
    i = DEPLOY.index(start)
    return DEPLOY[i:DEPLOY.index(end, i)]


def test_deploy_decides_per_bridge_before_stopping():
    blk = _block("# ---- 4b. BRIDGEKEEP", "flip() {")
    assert DEPLOY.index('step "Cau Zalo/WhatsApp') < DEPLOY.index('step "Dung dich vu cua $ENVN"')
    assert 'truenest-zalo@*) echo zalo' in blk and 'truenest-wa@*) echo wa' in blk
    assert '"$PY" "$DEST/deploy/vps/bridge_deps.py" changed "$rr" "$DEST" "$b"' in blk
    assert 'KEEPU["${UNITS[$i]}"]="$rr"' in blk
    assert 'cau $b: giu (khong doi)' in blk
    assert 'cau $b: khoi dong lai (doi: ' in blk
    # khong xac dinh duoc / loi so sanh / dang tat -> khoi dong lai nhu truoc (an toan)
    for why in ("dang khong chay", "khong xac dinh duoc release dang chay", "loi khi so sanh tep"):
        assert f"cau $b: khoi dong lai ({why})" in blk
    # release dang chay lay tu cwd cua MainPID, chi trong releases/, bo "(deleted)"
    assert 'readlink "/proc/$pid/cwd"' in blk and '*" (deleted)") return 0' in blk


def test_force_flag_restarts_bridges():
    assert "--restart-bridges) TN_BRIDGE_RESTART=1" in DEPLOY
    blk = _block('step "Cau Zalo/WhatsApp', "flip() {")
    assert 'if [ "${TN_BRIDGE_RESTART:-0}" = 1 ]; then bridge_note "cau $b: khoi dong lai (ep --restart-bridges)"' in blk


def test_kept_bridge_is_not_stopped_started_or_restarted_as_old_release():
    assert 'kept "${UNITS[$i]}" && continue   # cau giu nguyen: khong dung' in _block("stop_all() {", "start_all() {")
    assert 'kept "${UNITS[$i]}" && continue' in _block("start_all() {", "wait_healthy() {")
    vr = _block("verify_release() {", "# ---- 5.")
    assert vr.index('if kept "${UNITS[$i]}"') < vr.index('unit_in_release "${UNITS[$i]}" && continue')


def test_release_used_by_kept_bridge_or_any_process_is_not_pruned():
    blk = _block('step "Giu $KEEP release gan nhat"', "RESULT=ok")
    assert 'RUNNING_REL="$(for p in /proc/[0-9]*; do' in blk
    assert 'KEPT_REL="$(for u in "${!KEEPU[@]}"' in blk
    assert blk.index("IN_USE=\"$(printf") < blk.index('if grep -qx -- "$d" <<<"$IN_USE"')
    # quyet dinh cau in lai o cuoi (deploy-staging.ps1 chi hien vai dong cuoi)
    assert '[ -z "$BRIDGE_SUMMARY" ] || printf' in blk


def test_deploy_sh_parses():
    bash = shutil.which("bash")
    if bash and "WindowsApps" not in bash and "System32" not in bash:
        cmd = [bash, "-n", str(ROOT / "deploy" / "vps" / "deploy.sh")]
    elif shutil.which("wsl"):
        cmd = ["wsl", "-e", "bash", "-n", "deploy/vps/deploy.sh"]
    else:
        pytest.skip("khong co bash")
    r = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, timeout=60)
    assert r.returncode == 0, r.stderr


# ------------------------------------------------------------------ cau WA: ghim release + msgio
def test_wa_bridge_pins_its_own_release():
    src = (ROOT / "whatsapp_bridge" / "bridge.py").read_text(encoding="utf-8")
    assert "HERE = os.path.dirname(os.path.realpath(__file__))" in src


@pytest.fixture
def wab():
    sys.path.insert(0, str(ROOT / "whatsapp_bridge"))
    try:
        return importlib.import_module("bridge")
    finally:
        sys.path.remove(str(ROOT / "whatsapp_bridge"))


def test_wa_msgio_line_has_no_content_or_phone(wab):
    import calendar
    t = calendar.timegm((2026, 12, 6, 1, 2, 3, 0, 0, 0))
    line = wab.msgio_line("in", "text", "wamid.HBgLODQ5MDUxMjM0NTYVAgASGBQzQUIx", now=t)
    assert line == "msgio 2026-12-06T01:02:03Z ch=wa dir=in kind=text id=GBQzQUIx"
    assert wab.msgio_line("out", None, "", now=t) == "msgio 2026-12-06T01:02:03Z ch=wa dir=out kind=- id=-"


class _Resp(io.BytesIO):
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_wa_graph_send_logs_one_out_line(wab, monkeypatch, caplog):
    monkeypatch.setattr(wab, "ACCESS_TOKEN", "t")
    monkeypatch.setattr(wab, "PHONE_NUMBER_ID", "p")
    monkeypatch.setattr(wab, "_pace", lambda to: None)
    body = json.dumps({"messages": [{"id": "wamid.ABCDEFGH12345678"}]}).encode()
    monkeypatch.setattr(wab.urllib.request, "urlopen", lambda req, timeout=0: _Resp(body))
    with caplog.at_level(logging.INFO, logger="wa_bridge2"):
        assert wab._graph_post({"to": "84905123456", "type": "text", "text": {"body": "Son Tra"}}) \
            == "wamid.ABCDEFGH12345678"
    lines = [r.getMessage() for r in caplog.records if r.getMessage().startswith("msgio ")]
    assert len(lines) == 1 and " ch=wa dir=out kind=text id=12345678" in lines[0]
    assert "84905123456" not in lines[0] and "Son Tra" not in lines[0]


def test_wa_webhook_logs_in_lines_before_routing():
    src = (ROOT / "whatsapp_bridge" / "bridge.py").read_text(encoding="utf-8")
    i = src.index('log.info("webhook in events=%d buttons=%d"')
    tail = src[i:i + 600]
    assert '_log_msgio("in", ev.kind, ev.msg_id)' in tail and '_log_msgio("in", "button", src_mid)' in tail
    assert tail.index("_log_msgio") < tail.index("route_event(")


# ------------------------------------------------------------------ cau Zalo: msgio
def test_zalo_msgio_line_and_bridge_wiring():
    node = shutil.which("node")
    if not node:
        pytest.skip("khong co node")
    js = ("const m=require('./zalo_bridge/msgio.js');"
          "console.log(m.msgioLine('in','text','7012345678901',Date.UTC(2026,11,6,1,2,3),Date.UTC(2026,11,6,1,1,50)));"
          "console.log(m.msgioLine('out','text',undefined,Date.UTC(2026,11,6,1,2,3)));"
          "let got=[];m.logMsgio('in','Chat.Photo','99',(s)=>got.push(s));console.log(got[0]);"
          "m.logMsgio('in','x','1',()=>{throw new Error('x')});console.log('ok');")
    r = subprocess.run([node, "-e", js], cwd=str(ROOT), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    out = r.stdout.splitlines()
    assert out[0] == "msgio 2026-12-06T01:02:03Z ch=zalo dir=in kind=text id=45678901 lag=13"
    assert out[1] == "msgio 2026-12-06T01:02:03Z ch=zalo dir=out kind=text id=-"
    assert re.fullmatch(r"msgio \S+ ch=zalo dir=in kind=chatphoto id=99", out[2])
    assert out[3] == "ok"
    src = (ROOT / "zalo_bridge" / "bridge.js").read_text(encoding="utf-8")
    assert 'require("./msgio.js")' in src
    assert src.index('logMsgio("in"') > src.index("if (msg.isSelf) return;")
    assert 'logMsgio("out", "text", res && res.message ? res.message.msgId : "")' in src
