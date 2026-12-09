"""BRIDGEFIX 09/12: cau Zalo/WA khoi dong lai 93/90 lan trong 7 ngay du co BRIDGEKEEP.

Goc (do 09/12 tren VPS, chay bridge_deps tren cac release that): tap tep cau nap = 357 tep ~ ca bot, vi bridge_deps theo
MOI import ke ca import trong ham o MOI tep (intake/pending_ask.py: `from intake import feat_intake` trong ham handler
Telegram -> bot.py -> webapp/server.py ...). Nen deploy nao doi bot/webapp cung doi tap cau -> cau khoi dong lai.
Sua: import trong ham chi theo o tep cua chinh cau; import muc module van theo o moi tep.
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "deploy" / "vps"))
import bridge_deps as BD  # noqa: E402

sys.path.remove(str(ROOT / "deploy" / "vps"))

FILES = {
    "whatsapp_bridge/bridge.py": "import bridge_save\nfrom db import core\nfrom intake import relay\n"
                                 "def own():\n    from db.lazy_own import x\n",
    "zalo_bridge/save_cli.py": "import bridge_save\n",
    "zalo_bridge/db_cli.py": "from db import zalo\n",
    "zalo_bridge/bridge.js": "//\n",
    "zalo_bridge/package.json": "{}\n",
    "zalo_bridge/package-lock.json": "{}\n",
    "bridge_save.py": "def f():\n    from intake import review\n",
    "intake/__init__.py": "",
    "intake/relay.py": "import topmod\ndef handler():\n    from intake import feat_bot\n    import handler_only\n",
    "intake/review.py": "X = 1\n",
    "intake/feat_bot.py": "import bot\nimport webapp.server\n",
    "topmod.py": "T = 1\n",
    "handler_only.py": "H = 1\n",
    "db/__init__.py": "",
    "db/core.py": "",
    "db/lazy_own.py": "x = 1\n",
    "db/zalo.py": "",
    "db/migrate.py": "",
    "webapp/__init__.py": "",
    "webapp/server.py": "S = 1\n",
    "bot.py": "B = 1\n",
    "requirements.txt": "x==1\n",
    "deploy/vps/truenest-zalo@.service": "[Unit]\n",
    "deploy/vps/truenest-wa@.service": "[Unit]\n",
}


def _release(base: Path, name: str) -> Path:
    r = base / name
    for rel, body in FILES.items():
        p = r / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body, encoding="utf-8")
    return r


def _edit(root: Path, rel: str):
    p = root / rel
    p.write_text(p.read_text(encoding="utf-8") + "# doi\n", encoding="utf-8")


# Cac tep chi duoc nap qua import trong ham cua tep KHONG phai cua cau (handler Telegram): doi chung khong dong den cau.
@pytest.mark.parametrize("rel", ["bot.py", "webapp/server.py", "intake/feat_bot.py", "handler_only.py"])
def test_files_reached_only_through_non_bridge_function_imports_keep_bridges(tmp_path, rel):
    old, new = _release(tmp_path, "a"), _release(tmp_path, "b")
    _edit(new, rel)
    assert BD.changed(str(old), str(new), "wa") == []
    assert BD.changed(str(old), str(new), "zalo") == []


# Import muc module (chay luc nap) o tep khong phai cau van phai theo; import trong ham cua tep cau cung vay.
@pytest.mark.parametrize("rel,zalo,wa", [
    ("topmod.py", False, True),            # intake/relay.py import o muc module, WA nap relay
    ("db/lazy_own.py", False, True),       # import trong ham cua whatsapp_bridge/bridge.py (cau tu goi)
    ("intake/review.py", True, True),      # import trong ham cua bridge_save.py (tep cau, ca hai cau nap)
    ("db/core.py", False, True),
])
def test_module_level_and_bridge_own_function_imports_still_restart(tmp_path, rel, zalo, wa):
    old, new = _release(tmp_path, "a"), _release(tmp_path, "b")
    _edit(new, rel)
    assert (rel in BD.changed(str(old), str(new), "zalo")) is zalo
    assert (rel in BD.changed(str(old), str(new), "wa")) is wa


def test_three_fake_deploys_without_bridge_changes_never_restart_then_a_bridge_change_does(tmp_path):
    """Cong 09/12: 3 lan deploy gia khong doi tep cau -> khong lenh restart cau; doi tep cau -> co.
    deploy.sh khoi dong lai cau <=> bridge_deps.changed khong rong, nen cau chay tiep release dau (lan nao cung so voi no)."""
    running = _release(tmp_path, "r0")
    decisions = []
    for i, rel in enumerate(["bot.py", "webapp/server.py", "intake/feat_bot.py"], 1):
        new = _release(tmp_path, f"r{i}")
        _edit(new, rel)
        decisions.append({b: BD.changed(str(running), str(new), b) for b in ("zalo", "wa")})
    assert decisions == [{"zalo": [], "wa": []}] * 3
    new = _release(tmp_path, "r4")
    _edit(new, "whatsapp_bridge/bridge.py")
    assert BD.changed(str(running), str(new), "wa") == ["whatsapp_bridge/bridge.py"]
    assert BD.changed(str(running), str(new), "zalo") == []
    _edit(new, "zalo_bridge/bridge.js")
    assert BD.changed(str(running), str(new), "zalo") == ["zalo_bridge/bridge.js"]


def test_real_repo_closure_is_small_and_excludes_the_bot():
    """Hoi quy dung nguyen nhan: tap that khong duoc keo ca bot (truoc: 357/343 tep co bot.py, webapp/server.py)."""
    for bridge in ("zalo", "wa"):
        s = BD.files(str(ROOT), bridge)
        for rel in ("bot.py", "webapp/server.py", "webapp/api.py", "broker_clients/feat_viewings.py",
                    "intake/feat_intake.py", "renter/feat_renter_dispatch.py"):
            assert rel not in s, (bridge, rel)
        assert len(s) < 160, (bridge, len(s))
    z, w = BD.files(str(ROOT), "zalo"), BD.files(str(ROOT), "wa")
    assert {"bridge_save.py", "db/core.py", "zalo_bridge/save_cli.py", "intake/review_queue.py"} <= z
    assert {"whatsapp_bridge/bridge.py", "intake/bridge_relay.py", "db/whatsapp.py"} <= w


# ------------------------------------------------------------------ VIEC 2: cau Zalo bi da -> nut khoi dong lai phai hoi truoc
def test_zalo_restart_buttons_ask_with_session_warning_wa_keeps_shared_line():
    from account import ops_signals_bridge as B
    for sig in ("bridge_conn", "bridge_session"):
        a = B.ACTIONS[(sig, "restart")]
        assert a["confirm"] is True and "một phiên web" in a["confirm_tail"]
    assert "confirm_tail" not in B.ACTIONS[("bridge_service", "restart")]   # dung chung voi cau WA
    assert B.ACTIONS[("bridge_session", "logs")]["confirm"] is False


def test_kicked_text_says_no_auto_reconnect():
    from account import ops_signals_bridge as B
    txt = B.TEXTS["bridge_session"]({"state": "kicked", "env": "staging", "code": 3003})
    assert "không tự nối lại" in txt and "mã 3003" in txt
